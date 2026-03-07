# MCP Setup

This folder provides a local MCP server for personal assistant operations.

## Files

- `assistant_mcp_server.py`: exposes tools for inbox read/send, meeting scheduling, and doc creation.
- `voice_transcribe_mcp_server.py`: exposes voice-to-text transcription via OpenAI transcribe models.
- `mcp_servers.example.json`: client config template.

## Multi-Account Notes

- Use the `link_account` MCP tool once per Gmail account.
- For inbox/send/schedule/doc tools, pass `account` (email) to use a specific token.
- Tokens are stored at `.tmp/google_tokens/<account>.json`.

## Start Server

1. Install dependencies:
   - `pip install -r requirements.txt`
2. Ensure Google OAuth files exist:
   - `credentials.json`
   - `token.json` (generated after first auth flow)
3. Run:
   - `python3 mcp/assistant_mcp_server.py`
   - `python3 mcp/voice_transcribe_mcp_server.py` (voice-to-text MCP)

## Voice-to-Text Notes

- Ensure `OPENAI_API_KEY` is set.
- The server uses the transcribe skill CLI:
  - `/Users/admin/.codex/skills/transcribe/scripts/transcribe_diarize.py`
- MCP tool:
  - `transcribe_file(audio_path=..., response_format=text|json|diarized_json, model=...)`

## Client Integration

Copy `mcp_servers.example.json` into your MCP client configuration and adjust command paths as needed.
