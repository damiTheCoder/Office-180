#!/usr/bin/env python3
"""
Deterministic Google Workspace operations for personal assistant tasks.
"""

from __future__ import annotations

import base64
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any

GMAIL_READ_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
GMAIL_SEND_SCOPE = "https://www.googleapis.com/auth/gmail.send"
CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar"
DOCS_SCOPE = "https://www.googleapis.com/auth/documents"
DRIVE_FILE_SCOPE = "https://www.googleapis.com/auth/drive.file"

DEFAULT_CREDENTIALS_PATH = Path(os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json"))
DEFAULT_TOKEN_PATH = Path(os.getenv("GOOGLE_TOKEN_PATH", "token.json"))
DEFAULT_TOKEN_DIR = Path(os.getenv("GOOGLE_TOKEN_DIR", ".tmp/google_tokens"))

ALL_GOOGLE_SCOPES = [
    GMAIL_READ_SCOPE,
    GMAIL_SEND_SCOPE,
    CALENDAR_SCOPE,
    DOCS_SCOPE,
    DRIVE_FILE_SCOPE,
]


class GoogleWorkspaceError(RuntimeError):
    pass


@dataclass(frozen=True)
class MessageSummary:
    message_id: str
    thread_id: str
    subject: str
    sender: str
    date: str
    snippet: str

    def as_dict(self) -> dict[str, str]:
        return {
            "id": self.message_id,
            "thread_id": self.thread_id,
            "subject": self.subject,
            "from": self.sender,
            "date": self.date,
            "snippet": self.snippet,
        }


def _sanitize_account_label(account: str) -> str:
    label = account.strip().lower()
    label = re.sub(r"[^a-z0-9@._-]+", "-", label)
    if not label:
        raise GoogleWorkspaceError("Account label cannot be empty.")
    return label


def _resolve_token_path(account: str | None) -> Path:
    if not account:
        return DEFAULT_TOKEN_PATH
    safe_label = _sanitize_account_label(account)
    return DEFAULT_TOKEN_DIR / f"{safe_label}.json"


def _load_google_modules() -> tuple[Any, Any, Any, Any]:
    try:
        from google.auth.transport.requests import Request  # type: ignore
        from google.oauth2.credentials import Credentials  # type: ignore
        from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
        from googleapiclient.discovery import build  # type: ignore
    except ModuleNotFoundError as exc:
        raise GoogleWorkspaceError(
            "Missing Google API dependencies. Run: pip install -r requirements.txt"
        ) from exc
    return Credentials, InstalledAppFlow, Request, build


def _load_credentials(scopes: list[str], account: str | None = None):
    Credentials, InstalledAppFlow, Request, _ = _load_google_modules()
    token_path = _resolve_token_path(account)

    creds = None
    stored_scopes: set[str] = set()
    requested_scopes = set(scopes)
    effective_scopes = list(scopes)
    if token_path.exists():
        try:
            raw = json.loads(token_path.read_text(encoding="utf-8"))
            token_scopes = raw.get("scopes")
            if isinstance(token_scopes, list):
                stored_scopes = {scope for scope in token_scopes if isinstance(scope, str)}
            elif isinstance(raw.get("scope"), str):
                stored_scopes = {scope.strip() for scope in raw["scope"].split() if scope.strip()}
        except (OSError, json.JSONDecodeError):
            stored_scopes = set()

        # Preserve previously granted scopes so refresh/login does not narrow token permissions.
        effective_scopes = sorted(stored_scopes or requested_scopes)
        creds = Credentials.from_authorized_user_file(
            str(token_path),
            scopes=effective_scopes,
        )

    missing_scopes = bool(stored_scopes) and not requested_scopes.issubset(stored_scopes)
    if not stored_scopes and creds:
        missing_scopes = not creds.has_scopes(scopes)
    needs_login = not creds or not creds.valid or missing_scopes

    if needs_login:
        # Request union of current + required scopes so we never regress capabilities.
        login_scopes = sorted(stored_scopes.union(requested_scopes) or requested_scopes)
        if creds and creds.expired and creds.refresh_token and not missing_scopes:
            creds.refresh(Request())
        else:
            if not DEFAULT_CREDENTIALS_PATH.exists():
                raise GoogleWorkspaceError(
                    f"Missing {DEFAULT_CREDENTIALS_PATH}. Add Google OAuth desktop credentials."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(DEFAULT_CREDENTIALS_PATH),
                scopes=login_scopes,
            )
            auth_kwargs: dict[str, str] = {}
            if account:
                auth_kwargs["prompt"] = "select_account"
                auth_kwargs["login_hint"] = account.strip().lower()
            creds = flow.run_local_server(port=0, **auth_kwargs)

        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return creds


def _build_service(api_name: str, version: str, scopes: list[str], account: str | None = None):
    _, _, _, build = _load_google_modules()
    creds = _load_credentials(scopes, account=account)
    return build(api_name, version, credentials=creds, cache_discovery=False)


def _get_header(headers: list[dict[str, str]], name: str) -> str:
    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")
    return ""


def read_emails(
    query: str,
    max_results: int,
    unread_only: bool = False,
    account: str | None = None,
) -> list[dict[str, str]]:
    gmail = _build_service("gmail", "v1", [GMAIL_READ_SCOPE], account=account)
    effective_query = f"{query} is:unread" if unread_only else query

    listing = (
        gmail.users()
        .messages()
        .list(userId="me", q=effective_query.strip(), maxResults=max_results)
        .execute()
    )
    messages = listing.get("messages", [])

    output: list[dict[str, str]] = []
    for item in messages:
        details = (
            gmail.users()
            .messages()
            .get(
                userId="me",
                id=item["id"],
                format="metadata",
                metadataHeaders=["Subject", "From", "Date"],
            )
            .execute()
        )
        payload = details.get("payload", {})
        headers = payload.get("headers", [])
        summary = MessageSummary(
            message_id=details.get("id", ""),
            thread_id=details.get("threadId", ""),
            subject=_get_header(headers, "Subject"),
            sender=_get_header(headers, "From"),
            date=_get_header(headers, "Date"),
            snippet=details.get("snippet", ""),
        )
        output.append(summary.as_dict())

    return output


def send_email(
    to: str,
    subject: str,
    body: str,
    cc: list[str] | None = None,
    bcc: list[str] | None = None,
    account: str | None = None,
) -> dict[str, Any]:
    gmail = _build_service("gmail", "v1", [GMAIL_SEND_SCOPE], account=account)

    message = EmailMessage()
    message["To"] = to
    if cc:
        message["Cc"] = ", ".join(cc)
    if bcc:
        message["Bcc"] = ", ".join(bcc)
    message["Subject"] = subject
    message.set_content(body)

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
    sent = gmail.users().messages().send(userId="me", body={"raw": raw}).execute()
    return {
        "id": sent.get("id"),
        "thread_id": sent.get("threadId"),
        "label_ids": sent.get("labelIds", []),
    }


def schedule_meeting(
    title: str,
    start_iso: str,
    end_iso: str,
    timezone_name: str = "UTC",
    attendees: list[str] | None = None,
    description: str | None = None,
    location: str | None = None,
    calendar_id: str = "primary",
    account: str | None = None,
) -> dict[str, Any]:
    calendar = _build_service("calendar", "v3", [CALENDAR_SCOPE], account=account)
    event = {
        "summary": title,
        "start": {"dateTime": start_iso, "timeZone": timezone_name},
        "end": {"dateTime": end_iso, "timeZone": timezone_name},
    }
    if attendees:
        event["attendees"] = [{"email": email} for email in attendees]
    if description:
        event["description"] = description
    if location:
        event["location"] = location

    created = (
        calendar.events()
        .insert(calendarId=calendar_id, body=event, sendUpdates="all")
        .execute()
    )

    return {
        "id": created.get("id"),
        "html_link": created.get("htmlLink"),
        "status": created.get("status"),
        "start": created.get("start", {}),
        "end": created.get("end", {}),
    }


def list_upcoming_events(
    days_ahead: int = 2,
    max_results: int = 10,
    calendar_id: str = "primary",
    account: str | None = None,
) -> list[dict[str, Any]]:
    calendar = _build_service("calendar", "v3", [CALENDAR_SCOPE], account=account)
    now = datetime.now(timezone.utc)
    horizon = now + timedelta(days=days_ahead)

    events = (
        calendar.events()
        .list(
            calendarId=calendar_id,
            timeMin=now.isoformat().replace("+00:00", "Z"),
            timeMax=horizon.isoformat().replace("+00:00", "Z"),
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
        .get("items", [])
    )
    return events


def create_google_doc(
    title: str,
    content: str,
    share_with: list[str] | None = None,
    account: str | None = None,
) -> dict[str, str]:
    docs = _build_service("docs", "v1", [DOCS_SCOPE, DRIVE_FILE_SCOPE], account=account)
    document = docs.documents().create(body={"title": title}).execute()
    document_id = document["documentId"]

    if content.strip():
        docs.documents().batchUpdate(
            documentId=document_id,
            body={
                "requests": [
                    {
                        "insertText": {
                            "location": {"index": 1},
                            "text": content,
                        }
                    }
                ]
            },
        ).execute()

    if share_with:
        drive = _build_service("drive", "v3", [DRIVE_FILE_SCOPE, DOCS_SCOPE], account=account)
        for email in share_with:
            drive.permissions().create(
                fileId=document_id,
                body={
                    "type": "user",
                    "role": "writer",
                    "emailAddress": email,
                },
                sendNotificationEmail=False,
            ).execute()

    return {
        "document_id": document_id,
        "url": f"https://docs.google.com/document/d/{document_id}/edit",
    }


def write_daily_brief(
    output_path: Path,
    email_query: str = "in:inbox newer_than:3d",
    email_max: int = 8,
    calendar_days: int = 2,
    calendar_max: int = 8,
    account: str | None = None,
) -> dict[str, Any]:
    emails = read_emails(
        query=email_query,
        max_results=email_max,
        unread_only=False,
        account=account,
    )
    events = list_upcoming_events(
        days_ahead=calendar_days,
        max_results=calendar_max,
        account=account,
    )

    lines = [
        "# Daily Brief",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "## Inbox",
    ]
    if not emails:
        lines.append("- No matching emails.")
    else:
        for email in emails:
            lines.append(
                f"- {email['date']} | {email['from']} | {email['subject']} | {email['snippet']}"
            )

    lines.extend(["", "## Calendar"])
    if not events:
        lines.append("- No upcoming events.")
    else:
        for event in events:
            start = event.get("start", {}).get("dateTime") or event.get("start", {}).get("date")
            summary = event.get("summary", "(untitled)")
            link = event.get("htmlLink", "")
            lines.append(f"- {start} | {summary} | {link}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "output_path": str(output_path),
        "emails_count": len(emails),
        "events_count": len(events),
    }


def link_google_account(
    account: str,
    scopes: list[str] | None = None,
) -> dict[str, Any]:
    selected_scopes = scopes or ALL_GOOGLE_SCOPES
    _load_credentials(selected_scopes, account=account)

    gmail = _build_service("gmail", "v1", [GMAIL_READ_SCOPE], account=account)
    profile = gmail.users().getProfile(userId="me").execute()
    authenticated_email = profile.get("emailAddress", "").lower()
    requested_email = account.strip().lower()
    token_path = _resolve_token_path(account)
    if requested_email and authenticated_email and requested_email != authenticated_email:
        try:
            token_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise GoogleWorkspaceError(
            "Authenticated account does not match requested account. "
            f"Requested={requested_email}, Authenticated={authenticated_email}"
        )

    return {
        "linked_account": authenticated_email or requested_email,
        "token_path": str(token_path),
        "scopes": selected_scopes,
    }


def dump_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, sort_keys=True)
