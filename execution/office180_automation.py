#!/usr/bin/env python3
"""
Office 180 recurring inbox + scheduling automation.

This script is deterministic and read-only for inbox/calendar operations.
It drafts proposed replies and meeting slots but does not send or schedule.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from email.utils import parseaddr
from pathlib import Path
from typing import Any

from google_workspace import CALENDAR_SCOPE, GMAIL_READ_SCOPE, _build_service

URGENT_PATTERN = re.compile(
    r"\b(urgent|asap|immediately|today|tonight|tomorrow|deadline|eod|end of day|time[- ]sensitive)\b",
    re.IGNORECASE,
)

MEETING_PATTERN = re.compile(
    r"\b(meeting|call|zoom|google meet|hangout|schedule|availability|available time|calendar)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ThreadItem:
    thread_id: str
    message_id: str
    subject: str
    sender_name: str
    sender_email: str
    date: str
    snippet: str
    unread: bool
    unanswered: bool
    urgent: bool
    meeting_related: bool


def _header(headers: list[dict[str, str]], name: str) -> str:
    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")
    return ""


def _extract_sender_info(from_header: str) -> tuple[str, str]:
    name, email = parseaddr(from_header or "")
    return name.strip(), email.strip().lower()


def _thread_last_sender_not_me(gmail: Any, thread_id: str, my_email: str) -> bool:
    thread = (
        gmail.users()
        .threads()
        .get(
            userId="me",
            id=thread_id,
            format="metadata",
            metadataHeaders=["From", "Date"],
        )
        .execute()
    )
    messages = thread.get("messages", [])
    if not messages:
        return False
    last = messages[-1]
    headers = last.get("payload", {}).get("headers", [])
    _, sender_email = _extract_sender_info(_header(headers, "From"))
    return bool(sender_email and sender_email != my_email)


def _overlaps(start: datetime, end: datetime, busy: list[tuple[datetime, datetime]]) -> bool:
    for busy_start, busy_end in busy:
        if start < busy_end and end > busy_start:
            return True
    return False


def _format_slot(start: datetime, end: datetime) -> str:
    return f"{start.strftime('%a %b %d, %I:%M %p')} - {end.strftime('%I:%M %p %Z')}"


def _suggest_slots(
    calendar: Any,
    tz_name: str,
    days_ahead: int,
    max_suggestions: int = 3,
) -> list[str]:
    try:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(tz_name)
    except Exception:
        tz = timezone.utc

    now_local = datetime.now(tz)
    horizon_local = now_local + timedelta(days=days_ahead)

    events = (
        calendar.events()
        .list(
            calendarId="primary",
            timeMin=now_local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            timeMax=horizon_local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            singleEvents=True,
            orderBy="startTime",
            maxResults=250,
        )
        .execute()
        .get("items", [])
    )

    busy: list[tuple[datetime, datetime]] = []
    for event in events:
        start_raw = event.get("start", {}).get("dateTime")
        end_raw = event.get("end", {}).get("dateTime")
        if not start_raw or not end_raw:
            continue
        start = datetime.fromisoformat(start_raw.replace("Z", "+00:00")).astimezone(tz)
        end = datetime.fromisoformat(end_raw.replace("Z", "+00:00")).astimezone(tz)
        busy.append((start, end))

    busy.sort(key=lambda pair: pair[0])

    candidates: list[str] = []
    cursor = (now_local + timedelta(minutes=30)).replace(second=0, microsecond=0)
    minute = cursor.minute
    rounded_minute = 30 if minute > 0 and minute <= 30 else 0
    hour_bump = 1 if minute > 30 else 0
    cursor = cursor.replace(minute=rounded_minute) + timedelta(hours=hour_bump)

    work_start = time(10, 0)
    work_end = time(18, 0)

    while cursor < horizon_local and len(candidates) < max_suggestions:
        if cursor.weekday() >= 5:
            cursor = (cursor + timedelta(days=1)).replace(hour=10, minute=0)
            continue

        if cursor.time() < work_start:
            cursor = cursor.replace(hour=10, minute=0)
        if cursor.time() >= work_end:
            cursor = (cursor + timedelta(days=1)).replace(hour=10, minute=0)
            continue

        slot_end = cursor + timedelta(minutes=30)
        if slot_end.time() <= work_end and not _overlaps(cursor, slot_end, busy):
            candidates.append(_format_slot(cursor, slot_end))

        cursor += timedelta(minutes=30)

    return candidates


def _build_reply_draft(item: ThreadItem, meeting_slots: list[str]) -> str:
    greeting = f"Hi {item.sender_name}," if item.sender_name else "Hi,"
    if item.meeting_related and meeting_slots:
        slots_text = "\n".join(f"- {slot}" for slot in meeting_slots)
        body = (
            f"{greeting}\n\n"
            "Thanks for your message.\n\n"
            "I can make time for a call at any of these options:\n"
            f"{slots_text}\n\n"
            "Please confirm what works best for you.\n\n"
            "Best,\n"
            "Dami"
        )
    else:
        body = (
            f"{greeting}\n\n"
            "Thanks for your message. I have received this and will follow up shortly.\n\n"
            "Best,\n"
            "Dami"
        )
    return body


def run(
    max_threads: int,
    days_ahead: int,
    timezone_name: str,
    account: str | None = None,
) -> dict[str, Any]:
    gmail = _build_service("gmail", "v1", [GMAIL_READ_SCOPE], account=account)
    calendar = _build_service("calendar", "v3", [CALENDAR_SCOPE], account=account)
    my_email = gmail.users().getProfile(userId="me").execute().get("emailAddress", "").lower()

    query = (
        "in:inbox newer_than:14d "
        "-category:promotions -category:social -category:forums -category:updates"
    )
    listing = gmail.users().messages().list(userId="me", q=query, maxResults=max_threads).execute()
    messages = listing.get("messages", [])

    items: list[ThreadItem] = []
    for msg in messages:
        details = (
            gmail.users()
            .messages()
            .get(
                userId="me",
                id=msg["id"],
                format="metadata",
                metadataHeaders=["Subject", "From", "Date"],
            )
            .execute()
        )
        headers = details.get("payload", {}).get("headers", [])
        subject = _header(headers, "Subject")
        from_header = _header(headers, "From")
        sender_name, sender_email = _extract_sender_info(from_header)
        snippet = details.get("snippet", "")
        labels = details.get("labelIds", [])
        unread = "UNREAD" in labels
        unanswered = _thread_last_sender_not_me(gmail, details.get("threadId", ""), my_email)
        urgent = bool(URGENT_PATTERN.search(subject) or URGENT_PATTERN.search(snippet))
        meeting_related = bool(MEETING_PATTERN.search(subject) or MEETING_PATTERN.search(snippet))

        if unread or unanswered or urgent or meeting_related:
            items.append(
                ThreadItem(
                    thread_id=details.get("threadId", ""),
                    message_id=details.get("id", ""),
                    subject=subject,
                    sender_name=sender_name,
                    sender_email=sender_email,
                    date=_header(headers, "Date"),
                    snippet=snippet,
                    unread=unread,
                    unanswered=unanswered,
                    urgent=urgent,
                    meeting_related=meeting_related,
                )
            )

    urgent_items = [item for item in items if item.urgent]
    response_items = [item for item in items if item.unread or item.unanswered]
    meeting_items = [item for item in response_items if item.meeting_related]

    actionable = bool(urgent_items or response_items or meeting_items)
    if not actionable:
        return {
            "actionable": False,
            "message": "No important updates. No action needed.",
        }

    slots = _suggest_slots(calendar=calendar, tz_name=timezone_name, days_ahead=days_ahead)

    drafts: list[dict[str, str]] = []
    for item in response_items[:8]:
        drafts.append(
            {
                "thread_id": item.thread_id,
                "subject": f"Re: {item.subject}" if item.subject else "Re:",
                "to": item.sender_email,
                "draft_body": _build_reply_draft(item, slots),
            }
        )

    summary = {
        "actionable": True,
        "account": my_email,
        "counts": {
            "unread_or_unanswered": len(response_items),
            "urgent": len(urgent_items),
            "meeting_related": len(meeting_items),
        },
        "urgent_items": [
            {
                "thread_id": item.thread_id,
                "from": item.sender_email or item.sender_name,
                "subject": item.subject,
                "date": item.date,
            }
            for item in urgent_items[:10]
        ],
        "meeting_requests": [
            {
                "thread_id": item.thread_id,
                "from": item.sender_email or item.sender_name,
                "subject": item.subject,
                "suggested_slots": slots,
            }
            for item in meeting_items[:10]
        ],
        "draft_replies": drafts,
        "important_updates": [
            {
                "thread_id": item.thread_id,
                "from": item.sender_email or item.sender_name,
                "subject": item.subject,
                "snippet": item.snippet,
            }
            for item in response_items[:12]
        ],
        "approval_required": {
            "before_sending": [draft["thread_id"] for draft in drafts],
            "before_scheduling": [item.thread_id for item in meeting_items[:10]],
        },
    }
    return summary


def _render_report(result: dict[str, Any]) -> str:
    if not result.get("actionable"):
        return "No important updates. No action needed."

    counts = result["counts"]
    lines = [
        "# Office 180 Automation Report",
        "",
        "## Summary",
        f"- Account: {result.get('account', '(unknown)')}",
        f"- Unread/Unanswered: {counts['unread_or_unanswered']}",
        f"- Urgent: {counts['urgent']}",
        f"- Meeting Requests: {counts['meeting_related']}",
        "",
        "## Urgent or Time-Sensitive",
    ]

    urgent_items = result.get("urgent_items", [])
    if not urgent_items:
        lines.append("- None")
    else:
        for item in urgent_items:
            lines.append(f"- [{item['thread_id']}] {item['subject']} ({item['from']})")

    lines.extend(["", "## Meeting Requests + Suggested Slots"])
    meeting_requests = result.get("meeting_requests", [])
    if not meeting_requests:
        lines.append("- None")
    else:
        for item in meeting_requests:
            lines.append(f"- [{item['thread_id']}] {item['subject']} ({item['from']})")
            for slot in item.get("suggested_slots", []):
                lines.append(f"  - {slot}")

    lines.extend(["", "## Draft Replies (Not Sent)"])
    drafts = result.get("draft_replies", [])
    if not drafts:
        lines.append("- None")
    else:
        for draft in drafts:
            lines.append(f"- Thread: {draft['thread_id']}")
            lines.append(f"  To: {draft['to']}")
            lines.append(f"  Subject: {draft['subject']}")
            lines.append("  Draft:")
            for draft_line in draft["draft_body"].splitlines():
                lines.append(f"    {draft_line}")

    lines.extend(["", "## Approval Required Before Any Action"])
    approvals = result.get("approval_required", {})
    lines.append(f"- Approve sending drafts for thread IDs: {approvals.get('before_sending', [])}")
    lines.append(
        f"- Approve scheduling meetings for thread IDs: {approvals.get('before_scheduling', [])}"
    )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Office 180 recurring automation")
    parser.add_argument("--max-threads", type=int, default=25)
    parser.add_argument("--days-ahead", type=int, default=5)
    parser.add_argument(
        "--timezone",
        default=os.getenv("DEFAULT_TIMEZONE", "UTC"),
        help="Timezone for suggested meeting slots",
    )
    parser.add_argument(
        "--account",
        help="Google account email to use (token file: .tmp/google_tokens/<account>.json)",
    )
    parser.add_argument(
        "--output",
        help="Optional markdown output path (e.g. .tmp/office180_report.md)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON output instead of markdown report",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = run(
        max_threads=args.max_threads,
        days_ahead=args.days_ahead,
        timezone_name=args.timezone,
        account=args.account,
    )

    if args.json:
        text = json.dumps(result, indent=2)
    else:
        text = _render_report(result)

    print(text)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(text + "\n", encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
