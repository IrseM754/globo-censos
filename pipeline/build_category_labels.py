r"""config/categories.yaml -> web/src/generated/category_labels.json (display names).

The processed data keep every category exactly as the census publishes it (rule 3); the
web shows the English name from config/categories.yaml. This writes, per source and
variable, only the categories whose English name differs from the original and whose
status is "ok" (anything else is shown as published), plus hierarchical names ("White: Other")
even when unchanged: the web shortens paths to their last part and needs every sibling to keep
the parent in front of a repeated last part ("Asian: Other" next to "White: Other"):

  {"<source_id>": {"<variable>": {"<original>": "<English>"}}}

Usage:  .venv\Scripts\python.exe pipeline/build_category_labels.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES_FILE = ROOT / "config" / "categories.yaml"
OUT = ROOT / "web" / "src" / "generated" / "category_labels.json"


def build(categories: dict) -> dict[str, dict[str, dict[str, str]]]:
    out: dict[str, dict[str, dict[str, str]]] = {}
    for source, variables in sorted((categories or {}).items()):
        for variable, entries in sorted((variables or {}).items()):
            labels = {
                str(e["original"]): str(e["en"])
                for e in entries or []
                if e.get("status") == "ok" and e.get("en") and (str(e["en"]) != str(e["original"]) or ": " in str(e["en"]))
            }
            if labels:
                out.setdefault(source, {})[variable] = dict(sorted(labels.items()))
    return out


def main() -> int:
    labels = build(yaml.safe_load(CATEGORIES_FILE.read_text(encoding="utf-8")))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    n = sum(len(v) for s in labels.values() for v in s.values())
    print(f"{OUT} ({len(labels)} sources, {n} translated categories)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
