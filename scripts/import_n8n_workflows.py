#!/usr/bin/env python3
"""Import each workflow into a local n8n CLI if n8n is available."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def find_n8n() -> str | None:
    env_bin = os.environ.get("N8N_BIN")
    if env_bin and Path(env_bin).exists():
        return env_bin
    found = shutil.which("n8n")
    if found:
        return found
    local = Path("/tmp/n8n-install/node_modules/.bin/n8n")
    if local.exists():
        return str(local)
    return None


def main() -> None:
    n8n = find_n8n()
    if not n8n:
        print("n8n CLI not found; skip import check")
        return

    user_folder = Path("/tmp/n8n-validate-home")
    user_folder.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["N8N_USER_FOLDER"] = str(user_folder)
    env["N8N_DIAGNOSTICS_ENABLED"] = "false"
    env["N8N_PERSONALIZATION_ENABLED"] = "false"

    workflows = sorted((ROOT / "automations").glob("*/workflow.json"))
    for path in workflows:
        print(f"Importing {path.relative_to(ROOT)}")
        result = subprocess.run(
            [n8n, "import:workflow", f"--input={path}"],
            env=env,
            capture_output=True,
            text=True,
        )
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        if result.returncode != 0:
            raise SystemExit(f"Import failed for {path}")
    print(f"Imported {len(workflows)} workflows")


if __name__ == "__main__":
    main()
