# Directive: MCP and Skill Integration

## Goal
Expose assistant tools through MCP and choose the right specialized skill per task.

## MCP Integration
- Local MCP server:
  - `python3 mcp/assistant_mcp_server.py`
- Client template:
  - `mcp/mcp_servers.example.json`

## Skill Routing
Reference `skills/assistant_skill_map.md` and use these when applicable:
- `notion-meeting-intelligence`: meeting prep + agendas
- `notion-knowledge-capture`: post-meeting capture and decisions
- `doc`: `.docx` generation/editing
- `slides`: presentation creation
- `spreadsheet`: trackers and analysis
- `transcribe`: meeting transcript extraction
- `playwright`: browser workflows when no API exists
- `openai-docs`: OpenAI API implementation details

## Process
1. Prefer deterministic `execution/` tools first.
2. Use MCP tools where API operations should be callable by external clients.
3. Use specialized skills only when task matches skill scope.
4. Record learnings back into directives after failures or new constraints.
