#!/usr/bin/env python3
"""
Unified deterministic assistant CLI.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from google_workspace import (
    GoogleWorkspaceError,
    create_google_doc,
    link_google_account,
    read_emails,
    schedule_meeting,
    send_email,
    write_daily_brief,
)

DEFAULT_TASKS_PATH = Path(".tmp/tasks.json")


def _read_text_arg(body: str | None, body_file: str | None) -> str:
    if body and body_file:
        raise ValueError("Pass only one of --body or --body-file.")
    if body:
        return body
    if body_file:
        return Path(body_file).read_text(encoding="utf-8")
    raise ValueError("Provide one of --body or --body-file.")


def _split_csv_list(values: list[str] | None) -> list[str]:
    if not values:
        return []
    output: list[str] = []
    for value in values:
        parts = [part.strip() for part in value.split(",") if part.strip()]
        output.extend(parts)
    return output


def _add_account_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--account",
        help="Google account email to use (stores token in .tmp/google_tokens/<account>.json)",
    )


def _load_tasks(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _save_tasks(path: Path, tasks: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(tasks, indent=2) + "\n", encoding="utf-8")


def _task_add(path: Path, title: str, due: str | None, priority: str) -> dict[str, Any]:
    tasks = _load_tasks(path)
    task = {
        "id": str(uuid4()),
        "title": title,
        "status": "open",
        "priority": priority,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "due": due or "",
    }
    tasks.append(task)
    _save_tasks(path, tasks)
    return task


def _task_list(path: Path, status: str) -> list[dict[str, Any]]:
    tasks = _load_tasks(path)
    if status == "all":
        return tasks
    return [task for task in tasks if task.get("status") == status]


def _task_done(path: Path, task_id: str) -> dict[str, Any]:
    tasks = _load_tasks(path)
    for task in tasks:
        if task.get("id") == task_id:
            task["status"] = "done"
            task["done_at"] = datetime.now().isoformat(timespec="seconds")
            _save_tasks(path, tasks)
            return task
    raise ValueError(f"Task not found: {task_id}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Personal assistant deterministic CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    read_parser = subparsers.add_parser("email-read", help="Read inbox emails")
    read_parser.add_argument("--query", default="in:inbox newer_than:7d")
    read_parser.add_argument("--max-results", type=int, default=10)
    read_parser.add_argument("--unread-only", action="store_true")
    _add_account_arg(read_parser)

    send_parser = subparsers.add_parser("email-send", help="Send email")
    send_parser.add_argument("--to", required=True)
    send_parser.add_argument("--subject", required=True)
    send_parser.add_argument("--body")
    send_parser.add_argument("--body-file")
    send_parser.add_argument("--cc", action="append")
    send_parser.add_argument("--bcc", action="append")
    _add_account_arg(send_parser)

    meet_parser = subparsers.add_parser("meeting-schedule", help="Schedule a meeting")
    meet_parser.add_argument("--title", required=True)
    meet_parser.add_argument("--start", required=True, help="ISO datetime, e.g. 2026-03-10T10:00:00-07:00")
    meet_parser.add_argument("--end", required=True, help="ISO datetime, e.g. 2026-03-10T10:30:00-07:00")
    meet_parser.add_argument("--timezone", default="UTC")
    meet_parser.add_argument("--attendee", action="append")
    meet_parser.add_argument("--description", default="")
    meet_parser.add_argument("--location", default="")
    meet_parser.add_argument("--calendar-id", default="primary")
    _add_account_arg(meet_parser)

    doc_parser = subparsers.add_parser("doc-write", help="Write a document")
    doc_parser.add_argument("--title", required=True)
    doc_parser.add_argument("--body")
    doc_parser.add_argument("--body-file")
    doc_parser.add_argument("--local-output", default=".tmp/document.md")
    doc_parser.add_argument("--create-google-doc", action="store_true")
    doc_parser.add_argument("--share-with", action="append")
    _add_account_arg(doc_parser)

    brief_parser = subparsers.add_parser("daily-brief", help="Generate daily brief")
    brief_parser.add_argument("--output", default=".tmp/daily_brief.md")
    brief_parser.add_argument("--email-query", default="in:inbox newer_than:3d")
    brief_parser.add_argument("--email-max", type=int, default=8)
    brief_parser.add_argument("--calendar-days", type=int, default=2)
    brief_parser.add_argument("--calendar-max", type=int, default=8)
    _add_account_arg(brief_parser)

    link_parser = subparsers.add_parser("account-link", help="Link a Google account via OAuth")
    link_parser.add_argument("--account", required=True, help="Gmail account to link")

    task_add = subparsers.add_parser("task-add", help="Add a task")
    task_add.add_argument("--title", required=True)
    task_add.add_argument("--due")
    task_add.add_argument("--priority", choices=["low", "medium", "high"], default="medium")
    task_add.add_argument("--tasks-path", default=str(DEFAULT_TASKS_PATH))

    task_list = subparsers.add_parser("task-list", help="List tasks")
    task_list.add_argument("--status", choices=["open", "done", "all"], default="open")
    task_list.add_argument("--tasks-path", default=str(DEFAULT_TASKS_PATH))

    task_done = subparsers.add_parser("task-done", help="Complete a task")
    task_done.add_argument("--id", required=True)
    task_done.add_argument("--tasks-path", default=str(DEFAULT_TASKS_PATH))

    return parser


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    try:
        if args.command == "email-read":
            result = {
                "status": "ok",
                "command": args.command,
                "emails": read_emails(
                    query=args.query,
                    max_results=args.max_results,
                    unread_only=args.unread_only,
                    account=args.account,
                ),
            }
        elif args.command == "email-send":
            body = _read_text_arg(args.body, args.body_file)
            result = {
                "status": "ok",
                "command": args.command,
                "message": send_email(
                    to=args.to,
                    subject=args.subject,
                    body=body,
                    cc=_split_csv_list(args.cc),
                    bcc=_split_csv_list(args.bcc),
                    account=args.account,
                ),
            }
        elif args.command == "meeting-schedule":
            result = {
                "status": "ok",
                "command": args.command,
                "event": schedule_meeting(
                    title=args.title,
                    start_iso=args.start,
                    end_iso=args.end,
                    timezone_name=args.timezone,
                    attendees=_split_csv_list(args.attendee),
                    description=args.description.strip() or None,
                    location=args.location.strip() or None,
                    calendar_id=args.calendar_id,
                    account=args.account,
                ),
            }
        elif args.command == "doc-write":
            body = _read_text_arg(args.body, args.body_file)
            local_path = Path(args.local_output)
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_text(f"# {args.title}\n\n{body}\n", encoding="utf-8")
            result: dict[str, Any] = {
                "status": "ok",
                "command": args.command,
                "local_output": str(local_path),
            }
            if args.create_google_doc:
                result["google_doc"] = create_google_doc(
                    title=args.title,
                    content=body,
                    share_with=_split_csv_list(args.share_with),
                    account=args.account,
                )
        elif args.command == "daily-brief":
            result = {
                "status": "ok",
                "command": args.command,
                "brief": write_daily_brief(
                    output_path=Path(args.output),
                    email_query=args.email_query,
                    email_max=args.email_max,
                    calendar_days=args.calendar_days,
                    calendar_max=args.calendar_max,
                    account=args.account,
                ),
            }
        elif args.command == "account-link":
            result = {
                "status": "ok",
                "command": args.command,
                "linked": link_google_account(account=args.account),
            }
        elif args.command == "task-add":
            result = {
                "status": "ok",
                "command": args.command,
                "task": _task_add(
                    path=Path(args.tasks_path),
                    title=args.title,
                    due=args.due,
                    priority=args.priority,
                ),
            }
        elif args.command == "task-list":
            result = {
                "status": "ok",
                "command": args.command,
                "tasks": _task_list(path=Path(args.tasks_path), status=args.status),
            }
        elif args.command == "task-done":
            result = {
                "status": "ok",
                "command": args.command,
                "task": _task_done(path=Path(args.tasks_path), task_id=args.id),
            }
        else:
            parser.error(f"Unhandled command: {args.command}")
            return 2

        print(json.dumps(result, indent=2))
        return 0
    except (GoogleWorkspaceError, ValueError, OSError) as exc:
        print(
            json.dumps(
                {
                    "status": "error",
                    "command": args.command,
                    "error": str(exc),
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
