#!/usr/bin/env python3
"""Ask a question against the sample docs folder."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from rag import SYSTEM, build_prompt, load_chunks, retrieve
from shared.llm import complete, parse_json_object

DEFAULT_DOCS = HERE / "samples" / "docs"


def answer_question(
    question: str,
    docs_dir: Path = DEFAULT_DOCS,
    *,
    mock_response: str | None = None,
    min_score: float = 0.05,
) -> dict:
    question = question.strip()
    if not question:
        raise ValueError("Question is empty")
    chunks = load_chunks(docs_dir)
    hits = retrieve(question, chunks, k=3)
    useful = [(chunk, score) for chunk, score in hits if score >= min_score]
    if not useful:
        return {
            "question": question,
            "answer": "I could not find that in the docs folder.",
            "sources": [],
            "unknown": True,
            "matches": [],
        }
    raw = complete(SYSTEM, build_prompt(question, useful), mock_response=mock_response)
    parsed = parse_json_object(raw)
    return {
        "question": question,
        "answer": parsed.get("answer") or "",
        "sources": parsed.get("sources") or [chunk.source for chunk, _ in useful],
        "unknown": bool(parsed.get("unknown")),
        "matches": [
            {"source": chunk.source, "score": round(score, 3), "text": chunk.text}
            for chunk, score in useful
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask your docs")
    parser.add_argument("question", nargs="?", default="How do I reset a workspace password?")
    parser.add_argument("--docs", default=str(DEFAULT_DOCS))
    parser.add_argument("--mock", action="store_true", help="Use the sample model response")
    args = parser.parse_args()
    mock = None
    if args.mock:
        mock = (HERE / "samples" / "mock-llm-response.json").read_text(encoding="utf-8")
    print(json.dumps(answer_question(args.question, Path(args.docs), mock_response=mock), indent=2))


if __name__ == "__main__":
    main()
