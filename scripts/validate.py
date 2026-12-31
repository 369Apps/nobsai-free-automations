#!/usr/bin/env python3
"""Structure-check every n8n workflow JSON in automations/."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTOMATIONS = ROOT / "automations"

REQUIRED_TOP = {"name", "nodes", "connections"}
REQUIRED_NODE = {"id", "name", "type", "typeVersion", "position", "parameters"}
SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9]{10,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"AIza[A-Za-z0-9_\-]{20,}"),
)


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)


def check_workflow(path: Path) -> None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"{path} is not valid JSON: {exc}")

    missing = REQUIRED_TOP - set(data)
    if missing:
        fail(f"{path} missing top-level keys: {sorted(missing)}")
    if not isinstance(data["nodes"], list) or not data["nodes"]:
        fail(f"{path} has no nodes")
    if not isinstance(data["connections"], dict):
        fail(f"{path} connections must be an object")

    names = []
    ids = []
    for node in data["nodes"]:
        missing_node = REQUIRED_NODE - set(node)
        if missing_node:
            fail(f"{path} node missing {sorted(missing_node)}: {node.get('name')}")
        if not isinstance(node["position"], list) or len(node["position"]) != 2:
            fail(f"{path} node {node['name']} has a bad position")
        names.append(node["name"])
        ids.append(node["id"])
        blob = json.dumps(node)
        for pattern in SECRET_PATTERNS:
            if pattern.search(blob):
                fail(f"{path} looks like it contains a secret matching {pattern.pattern}")

    if len(names) != len(set(names)):
        fail(f"{path} has duplicate node names")
    if len(ids) != len(set(ids)):
        fail(f"{path} has duplicate node ids")

    name_set = set(names)
    for source, outputs in data["connections"].items():
        if source not in name_set:
            fail(f"{path} connection source '{source}' is not a node")
        for output_groups in outputs.values():
            for group in output_groups:
                for target in group:
                    if target.get("node") not in name_set:
                        fail(f"{path} connection target '{target.get('node')}' is not a node")
                    if "type" not in target or "index" not in target:
                        fail(f"{path} connection from '{source}' is missing type/index")

    raw = path.read_text(encoding="utf-8")
    if "n8n Inc" in raw or "n8n.io internals" in raw:
        fail(f"{path} mentions forbidden internal references")

    print(f"OK  {path.relative_to(ROOT)} ({len(data['nodes'])} nodes)")


def main() -> None:
    workflows = sorted(AUTOMATIONS.glob("*/workflow.json"))
    if len(workflows) < 5:
        fail(f"expected at least 5 workflows, found {len(workflows)}")
    for path in workflows:
        check_workflow(path)
    folders = sorted(p.name for p in AUTOMATIONS.iterdir() if p.is_dir())
    for folder in folders:
        readme = AUTOMATIONS / folder / "README.md"
        samples = AUTOMATIONS / folder / "samples"
        if not readme.exists():
            fail(f"{folder} is missing README.md")
        if not samples.exists():
            fail(f"{folder} is missing samples/")
        if not folder[:2].isdigit() or folder[2] != "-":
            fail(f"{folder} does not match NN-short-name")
    print(f"Validated {len(workflows)} workflows")


if __name__ == "__main__":
    main()
