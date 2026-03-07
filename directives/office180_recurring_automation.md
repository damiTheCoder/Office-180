# Directive: Office 180 Recurring Inbox + Scheduling Automation

## Goal
Run a recurring assistant workflow that:
- checks unread/unanswered inbox items
- flags urgent/time-sensitive messages
- drafts replies for items needing response
- identifies meeting requests and proposes next available times
- summarizes important updates
- lists approval-required actions before any send/schedule step

## Inputs
- Optional `max_threads` (default: 25)
- Optional `days_ahead` for schedule suggestions (default: 5)
- Optional `timezone` (default from `DEFAULT_TIMEZONE`, fallback `UTC`)

## Tools/Scripts
- `execution/office180_automation.py`

## Process
1. Pull latest inbox threads likely requiring action.
2. Determine unread and unanswered threads.
3. Detect urgent/time-sensitive content from deterministic keyword rules.
4. Detect meeting-related messages.
5. Compute next available 30-minute slots from calendar availability.
6. Draft reply templates (do not send).
7. Output summary + explicit approval-needed list.
8. If no actionable update exists, return exactly:
   - `No important updates. No action needed.`

## Constraints
- Never send email automatically.
- Never schedule meetings automatically unless explicitly authorized.
- Do not modify unrelated files.
- Do not emit noisy output when there is no meaningful update.

## Outputs
- Console report with actionable items and draft text.
- Optional markdown artifact under `.tmp/` when `--output` is passed.

