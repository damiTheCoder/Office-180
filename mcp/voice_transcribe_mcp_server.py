#!/usr/bin/env python3
"""
Voice-to-text MCP server backed by the transcribe skill CLI.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

try:
    from mcp.server.fastmcp import FastMCP
except ModuleNotFoundError as exc:
    raise SystemExit(
        "Missing dependency: mcp. Install requirements.txt and rerun."
    ) from exc

mcp = FastMCP("voice-transcribe")


def _resolve_transcribe_cli() -> Path:
    configured = os.getenv("TRANSCRIBE_CLI", "").strip()
    if configured:
        path = Path(configured).expanduser()
    else:
        codex_home = Path(os.getenv("CODEX_HOME", str(Path.home() / ".codex")))
        path = codex_home / "skills" / "transcribe" / "scripts" / "transcribe_diarize.py"
    if not path.exists():
        raise FileNotFoundError(
            f"Transcribe CLI not found at {path}. Set TRANSCRIBE_CLI to the script path."
        )
    return path


def _parse_known_speakers(known_speakers_csv: str) -> list[str]:
    items: list[str] = []
    for part in known_speakers_csv.split(","):
        entry = part.strip()
        if entry:
            items.append(entry)
    return items


@mcp.tool()
def transcribe_file(
    audio_path: str,
    model: str = "gpt-4o-mini-transcribe",
    response_format: str = "text",
    language: str = "",
    prompt: str = "",
    known_speakers_csv: str = "",
    out_dir: str = ".tmp/voice_transcripts",
) -> dict:
    """
    Transcribe an audio file to text/json/diarized_json.

    known_speakers_csv format:
    "Alice=/path/alice.wav,Bob=/path/bob.wav"
    """
    source = Path(audio_path).expanduser()
    if not source.exists():
        return {"status": "error", "error": f"Audio file not found: {source}"}

    target_dir = Path(out_dir).expanduser()
    target_dir.mkdir(parents=True, exist_ok=True)
    suffix = "txt" if response_format == "text" else "json"
    output_file = target_dir / f"{source.stem}.{int(time.time())}.{suffix}"

    try:
        transcribe_cli = _resolve_transcribe_cli()
    except FileNotFoundError as exc:
        return {"status": "error", "error": str(exc)}

    cmd = [
        "python3",
        str(transcribe_cli),
        str(source),
        "--model",
        model,
        "--response-format",
        response_format,
        "--out",
        str(output_file),
    ]
    if language.strip():
        cmd.extend(["--language", language.strip()])
    if prompt.strip():
        cmd.extend(["--prompt", prompt.strip()])
    for known in _parse_known_speakers(known_speakers_csv):
        cmd.extend(["--known-speaker", known])

    proc = subprocess.run(
        cmd,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return {
            "status": "error",
            "exit_code": proc.returncode,
            "stderr": proc.stderr.strip(),
            "stdout": proc.stdout.strip(),
            "command": cmd,
        }

    if not output_file.exists():
        return {
            "status": "error",
            "error": "Transcription completed but output file was not created.",
            "stdout": proc.stdout.strip(),
        }

    output_text = output_file.read_text(encoding="utf-8")
    parsed_json = None
    if response_format in {"json", "diarized_json"}:
        try:
            parsed_json = json.loads(output_text)
        except json.JSONDecodeError:
            parsed_json = None

    return {
        "status": "ok",
        "audio_path": str(source),
        "output_path": str(output_file),
        "model": model,
        "response_format": response_format,
        "transcript_text": output_text if response_format == "text" else "",
        "transcript_json": parsed_json,
        "stdout": proc.stdout.strip(),
    }


if __name__ == "__main__":
    mcp.run()

