#!/usr/bin/env python3
"""Simple onboarding pack generator.

This script creates employee onboarding documents from reusable markdown templates
and appends the employee to a CSV tracker.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path
import re
from typing import Dict

ROOT_DIR = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = ROOT_DIR / "templates" / "onboarding"
EMPLOYEES_DIR = ROOT_DIR / "hr" / "onboarding" / "employees"
TRACKER_DIR = ROOT_DIR / "hr" / "onboarding" / "tracker"
TRACKER_FILE = TRACKER_DIR / "onboarding-tracker.csv"

# Template file names that become generated onboarding documents.
TEMPLATE_FILES = [
    "welcome-note.md",
    "onboarding-checklist.md",
    "first-30-days-plan.md",
    "tools-and-access-checklist.md",
    "role-responsibilities.md",
    "probation-review-template.md",
]

TRACKER_COLUMNS = [
    "full_name",
    "role",
    "department",
    "start_date",
    "work_email",
    "manager_name",
    "employment_type",
    "location",
    "employee_folder",
    "created_at",
]


def slugify_name(full_name: str) -> str:
    """Convert a full name into a clean lowercase slug for folder naming."""
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", "", full_name).strip().lower()
    return re.sub(r"[\s_-]+", "-", cleaned)


def render_template(content: str, context: Dict[str, str]) -> str:
    """Replace {{field}} placeholders in template content."""
    rendered = content
    for key, value in context.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", value)
    return rendered


def ensure_tracker_exists() -> None:
    """Create tracker directory/file with a CSV header if missing."""
    TRACKER_DIR.mkdir(parents=True, exist_ok=True)
    if not TRACKER_FILE.exists():
        with TRACKER_FILE.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=TRACKER_COLUMNS)
            writer.writeheader()


def append_to_tracker(record: Dict[str, str]) -> None:
    """Append one employee record to the master onboarding CSV tracker."""
    ensure_tracker_exists()
    with TRACKER_FILE.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=TRACKER_COLUMNS)
        writer.writerow(record)


def generate_documents(context: Dict[str, str]) -> Path:
    """Generate onboarding markdown documents for one employee."""
    folder_name = f"{context['start_date']}_{slugify_name(context['full_name'])}"
    employee_dir = EMPLOYEES_DIR / folder_name
    employee_dir.mkdir(parents=True, exist_ok=False)

    for template_name in TEMPLATE_FILES:
        template_path = TEMPLATES_DIR / template_name
        template_text = template_path.read_text(encoding="utf-8")
        output_text = render_template(template_text, context)
        (employee_dir / template_name).write_text(output_text, encoding="utf-8")

    tracker_record = {
        **context,
        "employee_folder": str(employee_dir.relative_to(ROOT_DIR)),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    append_to_tracker(tracker_record)

    return employee_dir


def build_parser() -> argparse.ArgumentParser:
    """Define CLI arguments for required onboarding fields."""
    parser = argparse.ArgumentParser(description="Generate onboarding pack for a new employee")
    parser.add_argument("--full-name", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--department", required=True)
    parser.add_argument("--start-date", required=True, help="Format: YYYY-MM-DD")
    parser.add_argument("--work-email", required=True)
    parser.add_argument("--manager-name", required=True)
    parser.add_argument("--employment-type", required=True)
    parser.add_argument("--location", required=True)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Keep all user-provided values as simple string fields for templating.
    context = {
        "full_name": args.full_name,
        "role": args.role,
        "department": args.department,
        "start_date": args.start_date,
        "work_email": args.work_email,
        "manager_name": args.manager_name,
        "employment_type": args.employment_type,
        "location": args.location,
    }

    EMPLOYEES_DIR.mkdir(parents=True, exist_ok=True)
    output_dir = generate_documents(context)
    print(f"Onboarding pack generated: {output_dir}")
    print(f"Tracker updated: {TRACKER_FILE}")


if __name__ == "__main__":
    main()
