# Directive: Document Operations

## Goal
Create written deliverables as local markdown and optionally Google Docs.

## Inputs
- title
- body text or body file
- local output path
- optional share list for Google Doc

## Tools/Scripts
- `execution/assistant_cli.py doc-write`

## Process
1. Gather the objective, audience, and required format.
2. Produce content body.
3. Run `doc-write` with local output always.
4. If cloud deliverable is required, enable `--create-google-doc`.
5. Share with requested stakeholders when emails are provided.

## Outputs
- Local markdown file under `.tmp/`
- Optional Google Doc URL

## Edge Cases
- Very long content: write to file and pass `--body-file`.
- Missing Google auth: still produce local doc and flag cloud delivery as blocked.
