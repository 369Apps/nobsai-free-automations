#!/usr/bin/env python3
"""Simple RAG over a folder of markdown and text files."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass
class Chunk:
    source: str
    text: str
    tokens: list[str]


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def load_chunks(docs_dir: str | Path, *, max_chars: int = 700) -> list[Chunk]:
    root = Path(docs_dir)
    if not root.exists():
        raise FileNotFoundError(f"Docs folder not found: {root}")

    chunks: list[Chunk] = []
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in {".md", ".txt"} or not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            continue
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", raw) if part.strip()]
        buf = ""
        for paragraph in paragraphs:
            candidate = f"{buf}\n\n{paragraph}".strip() if buf else paragraph
            if len(candidate) <= max_chars:
                buf = candidate
                continue
            if buf:
                chunks.append(Chunk(str(path.relative_to(root)), buf, tokenize(buf)))
            buf = paragraph
        if buf:
            chunks.append(Chunk(str(path.relative_to(root)), buf, tokenize(buf)))
    if not chunks:
        raise ValueError(f"No .md or .txt files found in {root}")
    return chunks


def _idf(chunks: list[Chunk]) -> dict[str, float]:
    df: Counter[str] = Counter()
    for chunk in chunks:
        df.update(set(chunk.tokens))
    total = len(chunks)
    return {term: math.log((1 + total) / (1 + count)) + 1.0 for term, count in df.items()}


def _tfidf(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    counts = Counter(tokens)
    if not counts:
        return {}
    max_tf = max(counts.values())
    return {term: (count / max_tf) * idf.get(term, 0.0) for term, count in counts.items()}


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    dot = sum(weight * right.get(term, 0.0) for term, weight in left.items())
    left_norm = math.sqrt(sum(weight * weight for weight in left.values()))
    right_norm = math.sqrt(sum(weight * weight for weight in right.values()))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def retrieve(question: str, chunks: list[Chunk], *, k: int = 3) -> list[tuple[Chunk, float]]:
    idf = _idf(chunks)
    query_vec = _tfidf(tokenize(question), idf)
    scored = []
    for chunk in chunks:
        score = _cosine(query_vec, _tfidf(chunk.tokens, idf))
        scored.append((chunk, score))
    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:k]


SYSTEM = """Answer using only the provided docs.
If the docs do not contain the answer, say you do not know and name what is missing.
Return JSON only with keys: answer (string), sources (array of filenames), unknown (boolean).
Keep the answer short and plain."""


def build_prompt(question: str, hits: list[tuple[Chunk, float]]) -> str:
    blocks = []
    for chunk, score in hits:
        blocks.append(f"[{chunk.source} | score={score:.3f}]\n{chunk.text}")
    context = "\n\n".join(blocks) if blocks else "(no matching docs)"
    return f"Question: {question}\n\nDocs:\n{context}"
