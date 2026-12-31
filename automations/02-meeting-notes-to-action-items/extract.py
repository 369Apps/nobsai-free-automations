#!/usr/bin/env python3
"""Turn meeting transcript text into decisions, owners, and dates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from shared.io import read_json, read_text
from shared.llm import complete, parse_json_object

SYSTEM = """Extract meeting outcomes.
Return JSON only with keys: summary (2-3 sentences), decisions (array of strings),
action_items (array of {task, owner, due}), open_questions (array of strings).
Use empty string when owner or due date is missing. Do not invent people or dates."""


def load_notes(path: Path) -> dict:
    if path.suffix.lower() == ".json":
        payload = read_json(path)
        transcript = str(payload.get("transcript") or payload.get("text") or "").strip()
        title = str(payload.get("title") or "Meeting notes").strip()
        recap_to = str(payload.get("recap_to") or "you@example.com").strip()
    else:
        payload = {}
        transcript = read_text(path).strip()
        title = "Meeting notes"
        recap_to = "you@example.com"
    if not transcript:
        raise ValueError("Transcript is empty")
    return {"title": title, "transcript": transcript, "recap_to": recap_to, **payload}


def extract_actions(notes: dict, *, mock_response: str | None = None) -> dict:
    user = f"Title: {notes['title']}\n\nTranscript:\n{notes['transcript']}"
    extracted = parse_json_object(complete(SYSTEM, user, mock_response=mock_response))
    actions = extracted.get("action_items") or []
    lines = []
    for index, item in enumerate(actions, start=1):
        owner = item.get("owner") or "unassigned"
        due = item.get("due") or "no date"
        lines.append(f"{index}. {item.get('task', '').strip()} ({owner}, {due})")
    recap_lines = [
        notes["title"],
        "",
        extracted.get("summary") or "",
        "",
        "Decisions:",
        *[f"- {item}" for item in extracted.get("decisions") or ["none"]],
        "",
        "Action items:",
        *(lines or ["- none"]),
        "",
        "Open questions:",
        *[f"- {item}" for item in extracted.get("open_questions") or ["none"]],
    ]
    return {
        **notes,
        **extracted,
        "slack_text": f"*{notes['title']}*\n{extracted.get('summary') or ''}\n\n*Actions*\n"
        + ("\n".join(lines) if lines else "None"),
        "recap_subject": f"Recap: {notes['title']}",
        "recap_body": "\n".join(recap_lines),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract action items from meeting notes")
    parser.add_argument(
        "input",
        nargs="?",
        default=str(Path(__file__).parent / "samples" / "transcript.json"),
    )
    parser.add_argument("--mock", action="store_true", help="Use the sample model response")
    args = parser.parse_args()
    mock = None
    if args.mock:
        mock = (Path(__file__).parent / "samples" / "mock-llm-response.json").read_text(encoding="utf-8")
    result = extract_actions(load_notes(Path(args.input)), mock_response=mock)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
