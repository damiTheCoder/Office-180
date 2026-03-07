# Directive: Daily Brief

## Goal
Create a concise daily brief from inbox and calendar data.

## Inputs
- email query
- email max count
- calendar day horizon
- calendar max count
- output path

## Tools/Scripts
- `execution/assistant_cli.py daily-brief`

## Process
1. Pull latest inbox summaries.
2. Pull upcoming events.
3. Write markdown brief to `.tmp/`.
4. Share with user or paste into destination doc.

## Outputs
- Markdown brief file with inbox + calendar sections

## Edge Cases
- API unavailable: report partial failure and preserve any available section.
