# Directive: Personal Assistant Orchestrator

## Goal
Route personal assistant requests to deterministic execution tools for email, meetings, docs, and task management.

## Inputs
- User request in natural language
- Optional details:
  - recipients
  - times/date windows
  - document purpose/audience
  - task due date/priority

## Tools/Scripts
- `execution/assistant_cli.py`
- `directives/email_operations.md`
- `directives/meeting_operations.md`
- `directives/document_operations.md`
- `directives/task_operations.md`
- `directives/mcp_and_skills_integration.md`

## Process
1. Classify intent: email, meeting, docs, task, daily brief, or mixed.
2. Load matching directive and confirm required inputs.
3. If input is missing, ask for concise clarification.
4. Execute deterministic script via `execution/assistant_cli.py`.
5. Validate JSON output for `status: ok`.
6. Return the result and next actions.
7. If command fails, follow self-annealing loop:
   - inspect error
   - patch script
   - rerun
   - update directive with learning

## Command Routing
- Link a Google account (one-time OAuth per account):
  - `python3 execution/assistant_cli.py account-link --account "name@gmail.com"`
- Read email:
  - `python3 execution/assistant_cli.py email-read --account "name@gmail.com" --query "in:inbox" --unread-only --max-results 10`
- Send email:
  - `python3 execution/assistant_cli.py email-send --account "name@gmail.com" --to "x@example.com" --subject "Subject" --body "Content"`
- Schedule meeting:
  - `python3 execution/assistant_cli.py meeting-schedule --account "name@gmail.com" --title "Sync" --start "2026-03-10T10:00:00-07:00" --end "2026-03-10T10:30:00-07:00" --attendee "x@example.com"`
- Write doc:
  - `python3 execution/assistant_cli.py doc-write --account "name@gmail.com" --title "Brief" --body-file ".tmp/body.txt" --create-google-doc`
- Daily brief:
  - `python3 execution/assistant_cli.py daily-brief --account "name@gmail.com" --output ".tmp/daily_brief.md"`
- Tasks:
  - `task-add`, `task-list`, `task-done`

## Edge Cases
- Missing Google OAuth credentials:
  - ask user to add `credentials.json` and rerun
- Missing dependencies:
  - run `pip install -r requirements.txt`
- Ambiguous meeting time:
  - request timezone + exact start/end ISO datetime
- Missing recipients:
  - ask before send/schedule

## Outputs
- Structured JSON response from deterministic scripts
- Cloud outputs when enabled (Gmail, Google Calendar, Google Docs)
- `.tmp/` intermediate artifacts
