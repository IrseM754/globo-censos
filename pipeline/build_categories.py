"""Build/extend config/categories.yaml from data/processed/.

For each (source_id, variable) it lists every category exactly as published
by the census (`original`) and its English display name (`en`).
Sources that already publish in English (checked against their raw files)
get en = original; anything else gets en empty + status needs_review
(translations of ethnonyms/religions are never invented, see QUESTIONS.md).
Existing entries are never overwritten.

Usage:  .venv\\Scripts\\python.exe pipeline/build_categories.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

CATEGORIES_FILE = schema.ROOT / "config" / "categories.yaml"

# Sources whose published labels are already English.
ENGLISH_SOURCES = {
    "eeuu/acs5_2024",                       # US Census Bureau ACS: English labels
    "europa/eurostat_cens_21cob_r3",        # Eurostat API requested with lang=EN
    "europa/eurostat_cens_21ctz_r3",        # Eurostat API requested with lang=EN
}


def load(path: Path = CATEGORIES_FILE) -> dict:
    if path.is_file():
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {}


def update(cfg: dict, df) -> int:
    """Add missing categories from df to cfg. Return the number added."""
    added = 0
    df = df[df["category"] != schema.NO_DATA_CATEGORY]
    for (sid, var), g in df.groupby(["source_id", "variable"]):
        entries = cfg.setdefault(str(sid), {}).setdefault(str(var), [])
        known = {e["original"] for e in entries}
        for cat in sorted(set(g["category"].astype(str)) - known):
            if sid in ENGLISH_SOURCES:
                entries.append({"original": cat, "en": cat, "status": "ok"})
            else:
                entries.append({"original": cat, "en": "", "status": "needs_review"})
            added += 1
    return added


def main() -> int:
    cfg = load()
    added = 0
    for f in sorted(schema.PROCESSED_DIR.glob("*")):
        if f.suffix in (".csv", ".parquet"):
            added += update(cfg, schema.read_table(f))
    CATEGORIES_FILE.parent.mkdir(parents=True, exist_ok=True)
    CATEGORIES_FILE.write_text(
        yaml.safe_dump(cfg, allow_unicode=True, sort_keys=True, width=1000),
        encoding="utf-8")
    print(f"categories.yaml: {added} categories added")
    return 0


if __name__ == "__main__":
    sys.exit(main())
