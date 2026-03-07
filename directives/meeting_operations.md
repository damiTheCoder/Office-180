# Directive: Meeting Operations

## Goal
Schedule meetings deterministically through Google Calendar API.

## Inputs
- title
- start datetime ISO format
- end datetime ISO format
- timezone
- attendees list
- optional location/description

## Tools/Scripts
- `execution/assistant_cli.py meeting-schedule`

## Process
1. Ensure start and end datetimes are explicit and timezone-correct.
2. Ensure attendee emails are valid and deduplicated.
3. Execute schedule command with `sendUpdates=all` behavior in script.
4. Return event link and ID.

## Outputs
- Calendar event URL
- Event ID
- Confirmed start/end metadata

## Edge Cases
- If times are ambiguous, ask for exact ISO datetime.
- If end <= start, stop and request correction.
- If attendee list is empty, allow but confirm this is intentional.
