# Directive: Email Operations

## Goal
Read and send email reliably through Gmail API.

## Inputs
- Read flow:
  - query string
  - max results
  - unread-only flag
- Send flow:
  - recipient(s)
  - subject
  - body text
  - optional cc/bcc

## Tools/Scripts
- `execution/assistant_cli.py email-read`
- `execution/assistant_cli.py email-send`

## Process
1. Validate request type (`read` or `send`).
2. For read requests, run `email-read` with query constraints.
3. For send requests, confirm recipient + subject + body.
4. Execute command and inspect JSON result.
5. If API auth fails, require OAuth setup and retry.

## Outputs
- Read: message summaries (sender, subject, date, snippet)
- Send: message id/thread id

## Edge Cases
- Large inbox: narrow query window (e.g. `newer_than:3d`).
- Sensitive outbound email: request explicit final confirmation before send.
- Auth token expired: refresh/re-auth through OAuth flow.
