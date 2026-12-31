#!/usr/bin/env python3
"""Read KPI rows from CSV and write a short plain-English digest."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from shared.io import read_csv_rows
from shared.llm import complete, parse_json_object

SYSTEM = """Write a short weekly KPI digest in plain English.
Return JSON only with keys: headline (one sentence), summary (3-5 sentences),
watchouts (array of short strings), wins (array of short strings).
Use only the numbers provided. No hype."""


def format_table(rows: list[dict[str, str]]) -> str:
    if not rows:
        raise ValueError("No KPI rows found")
    lines = []
    for row in rows:
        metric = row.get("metric") or row.get("Metric") or ""
        value = row.get("value") or row.get("Value") or ""
        previous = row.get("previous_value") or row.get("previous") or ""
        unit = row.get("unit") or ""
        week = row.get("week") or ""
        lines.append(f"{week} | {metric}: {value}{unit} (previous {previous}{unit})")
    return "\n".join(lines)


def build_digest(rows: list[dict[str, str]], *, mock_response: str | None = None) -> dict:
    table = format_table(rows)
    parsed = parse_json_object(
        complete(SYSTEM, f"KPI table:\n{table}", mock_response=mock_response)
    )
    watchouts = parsed.get("watchouts") or []
    wins = parsed.get("wins") or []
    slack_text = (
        f"*{parsed.get('headline') or 'Weekly KPI digest'}*\n"
        f"{parsed.get('summary') or ''}\n\n*Wins*\n"
        + ("\n".join(f"• {item}" for item in wins) or "• none")
        + "\n\n*Watchouts*\n"
        + ("\n".join(f"• {item}" for item in watchouts) or "• none")
    )
    return {**parsed, "table": table, "slack_text": slack_text, "row_count": len(rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a weekly KPI digest")
    parser.add_argument(
        "input",
        nargs="?",
        default=str(Path(__file__).parent / "samples" / "kpis.csv"),
    )
    parser.add_argument("--mock", action="store_true", help="Use the sample model response")
    args = parser.parse_args()
    mock = None
    if args.mock:
        mock = (Path(__file__).parent / "samples" / "mock-llm-response.json").read_text(encoding="utf-8")
    print(json.dumps(build_digest(read_csv_rows(args.input), mock_response=mock), indent=2))


if __name__ == "__main__":
    main()
