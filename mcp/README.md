# MCP Setup

This folder provides a local MCP server for personal assistant operations.

## Files

- `assistant_mcp_server.py`: exposes tools for inbox read/send, meeting scheduling, and doc creation.
- `mcp_servers.example.json`: client config template.

## Start Server

1. Install dependencies:
   - `pip install -r requirements.txt`
2. Ensure Google OAuth files exist:
   - `credentials.json`
   - `token.json` (generated after first auth flow)
3. Run:
   - `python3 mcp/assistant_mcp_server.py`

## Client Integration

Copy `mcp_servers.example.json` into your MCP client configuration and adjust command paths as needed.

