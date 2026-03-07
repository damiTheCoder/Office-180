# Personal Assistant Skill Map

Use this map to choose the right skill for non-core assistant work.

## Core First

Always run deterministic tools in `execution/` first for:
- Email read/send
- Meeting scheduling
- Document drafting
- Task management

## Specialized Skills

- `notion-meeting-intelligence`
  - Use for agenda prep and participant-specific meeting context.
- `notion-knowledge-capture`
  - Use to convert notes and decisions into structured Notion pages.
- `notion-research-documentation`
  - Use for multi-source knowledge synthesis into reports/briefs.
- `doc`
  - Use for high-fidelity `.docx` creation and editing.
- `slides`
  - Use for presentation decks.
- `spreadsheet`
  - Use for trackers, models, and formula-heavy analysis.
- `transcribe`
  - Use for audio/video transcription and diarization.
- `playwright` or `playwright-interactive`
  - Use for browser workflows when direct API/MCP integration is unavailable.
- `openai-docs`
  - Use for up-to-date OpenAI API guidance.

## Rule

If a task clearly matches a listed skill, invoke that skill and keep deterministic scripts as the execution backbone.

