#!/usr/bin/env python3
"""Score an inbound lead from JSON. Python alternative to the n8n workflow."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from shared.io import read_json
from shared.llm import complete, parse_json_object

SYSTEM = """You qualify inbound leads for a small AI automation studio.
Return JSON only with keys: score (0-100 integer), fit (hot|warm|cold),
summary (one sentence), next_step (one sentence), reasons (array of short strings).
Score higher when budget, timeline, and a concrete problem are present.
Do not invent facts."""


def normalize_lead(payload: dict) -> dict:
    lead = {
        "name": str(payload.get("name") or "").strip(),
        "email": str(payload.get("email") or "").strip(),
        "company": str(payload.get("company") or "").strip(),
        "role": str(payload.get("role") or "").strip(),
        "budget": str(payload.get("budget") or "").strip(),
        "timeline": str(payload.get("timeline") or "").strip(),
        "message": str(payload.get("message") or payload.get("notes") or "").strip(),
        "source": str(payload.get("source") or "cli").strip(),
    }
    if not lead["email"] or not lead["message"]:
        raise ValueError("Lead needs at least email and message")
    return lead


def qualify_lead(payload: dict, *, mock_response: str | None = None) -> dict:
    lead = normalize_lead(payload)
    user = (
        f"Name: {lead['name']}\nEmail: {lead['email']}\nCompany: {lead['company']}\n"
        f"Role: {lead['role']}\nBudget: {lead['budget']}\nTimeline: {lead['timeline']}\n"
        f"Message: {lead['message']}"
    )
    scored = parse_json_object(complete(SYSTEM, user, mock_response=mock_response))
    scored["score"] = int(scored.get("score") or 0)
    return {**lead, **scored}


def main() -> None:
    parser = argparse.ArgumentParser(description="Qualify an inbound lead")
    parser.add_argument(
        "input",
        nargs="?",
        default=str(Path(__file__).parent / "samples" / "lead.json"),
        help="Path to a lead JSON file",
    )
    parser.add_argument("--mock", action="store_true", help="Use the sample model response")
    args = parser.parse_args()
    mock = None
    if args.mock:
        mock = (Path(__file__).parent / "samples" / "mock-llm-response.json").read_text(encoding="utf-8")
    result = qualify_lead(read_json(args.input), mock_response=mock)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
