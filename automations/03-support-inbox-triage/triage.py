#!/usr/bin/env python3
"""Label and draft a support reply. Never sends email."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from shared.io import read_json
from shared.llm import complete, parse_json_object

SYSTEM = """You triage support email.
Return JSON only with keys: category (billing|bug|how_to|account|other),
priority (urgent|normal|low), sentiment (frustrated|neutral|positive),
needs_human (boolean), summary (one sentence),
draft_reply (plain text, helpful, no promises about refunds or timelines you cannot keep).
Never claim the reply was sent."""


def reply_address(from_header: str) -> str:
    match = re.search(r"<([^>]+)>", from_header)
    return match.group(1) if match else from_header.strip()


def normalize_email(payload: dict) -> dict:
    text = str(
        payload.get("text")
        or payload.get("snippet")
        or payload.get("body")
        or ""
    ).strip()
    if not text:
        raise ValueError("Email body is empty")
    subject = str(payload.get("subject") or "(no subject)")
    from_header = str(payload.get("from") or "")
    return {
        "id": str(payload.get("id") or ""),
        "threadId": str(payload.get("threadId") or ""),
        "from": from_header,
        "subject": subject,
        "text": text,
        "reply_to": reply_address(from_header),
        "draft_subject": subject if subject.lower().startswith("re:") else f"Re: {subject}",
        "send": False,
    }


def triage_email(payload: dict, *, mock_response: str | None = None) -> dict:
    email = normalize_email(payload)
    user = f"From: {email['from']}\nSubject: {email['subject']}\n\n{email['text']}"
    triage = parse_json_object(complete(SYSTEM, user, mock_response=mock_response))
    return {**email, **triage, "send": False}


def main() -> None:
    parser = argparse.ArgumentParser(description="Triage a support email and draft a reply")
    parser.add_argument(
        "input",
        nargs="?",
        default=str(Path(__file__).parent / "samples" / "email.json"),
    )
    parser.add_argument("--mock", action="store_true", help="Use the sample model response")
    args = parser.parse_args()
    mock = None
    if args.mock:
        mock = (Path(__file__).parent / "samples" / "mock-llm-response.json").read_text(encoding="utf-8")
    result = triage_email(read_json(args.input), mock_response=mock)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
