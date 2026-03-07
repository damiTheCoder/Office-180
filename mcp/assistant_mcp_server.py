#!/usr/bin/env python3
"""
Local MCP server that exposes personal assistant actions.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "execution") not in sys.path:
    sys.path.insert(0, str(ROOT / "execution"))

from google_workspace import (  # noqa: E402
    GoogleWorkspaceError,
    create_google_doc,
    link_google_account,
    read_emails,
    schedule_meeting,
    send_email,
)

try:
    from mcp.server.fastmcp import FastMCP
except ModuleNotFoundError as exc:
    raise SystemExit(
        "Missing dependency: mcp. Install requirements.txt and rerun."
    ) from exc

mcp = FastMCP("personal-assistant")


@mcp.tool()
def read_inbox(
    query: str = "in:inbox newer_than:7d",
    max_results: int = 10,
    account: str = "",
) -> dict:
    """Read inbox messages through Gmail API."""
    try:
        return {
            "status": "ok",
            "emails": read_emails(
                query=query,
                max_results=max_results,
                account=account.strip() or None,
            ),
        }
    except GoogleWorkspaceError as exc:
        return {"status": "error", "error": str(exc)}


@mcp.tool()
def send_mail(to: str, subject: str, body: str, account: str = "") -> dict:
    """Send an email through Gmail API."""
    try:
        return {
            "status": "ok",
            "message": send_email(
                to=to,
                subject=subject,
                body=body,
                account=account.strip() or None,
            ),
        }
    except GoogleWorkspaceError as exc:
        return {"status": "error", "error": str(exc)}


@mcp.tool()
def schedule_event(
    title: str,
    start_iso: str,
    end_iso: str,
    timezone_name: str = "UTC",
    attendees_csv: str = "",
    description: str = "",
    account: str = "",
) -> dict:
    """Schedule a calendar event."""
    attendees = [item.strip() for item in attendees_csv.split(",") if item.strip()]
    try:
        return {
            "status": "ok",
            "event": schedule_meeting(
                title=title,
                start_iso=start_iso,
                end_iso=end_iso,
                timezone_name=timezone_name,
                attendees=attendees,
                description=description or None,
                account=account.strip() or None,
            ),
        }
    except GoogleWorkspaceError as exc:
        return {"status": "error", "error": str(exc)}


@mcp.tool()
def write_doc(
    title: str,
    content: str,
    share_with_csv: str = "",
    account: str = "",
) -> dict:
    """Create a Google Doc and optionally share it."""
    share_with = [item.strip() for item in share_with_csv.split(",") if item.strip()]
    try:
        return {
            "status": "ok",
            "doc": create_google_doc(
                title=title,
                content=content,
                share_with=share_with,
                account=account.strip() or None,
            ),
        }
    except GoogleWorkspaceError as exc:
        return {"status": "error", "error": str(exc)}


@mcp.tool()
def link_account(account: str) -> dict:
    """Link a Google account via OAuth and store token under .tmp/google_tokens/."""
    try:
        return {"status": "ok", "linked": link_google_account(account=account)}
    except GoogleWorkspaceError as exc:
        return {"status": "error", "error": str(exc)}


if __name__ == "__main__":
    mcp.run()
