"""R2: config/natives.yaml lists, for every source of the place-of-birth and citizenship variables,
categories that exist in the processed data exactly as published."""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import schema  # noqa: E402

VARIABLES = {"country_of_birth", "place_of_birth", "citizenship_country", "citizenship", "passports_held",
             "foreign_born_place_of_birth", "immigrant_place_of_birth"}


def _published() -> dict[tuple[str, str], set[str]]:
    out: dict[tuple[str, str], set[str]] = {}
    for path in sorted(schema.PROCESSED_DIR.glob("*")):
        if path.suffix not in (".csv", ".parquet"):
            continue
        df = schema.read_table(path)
        df = df[df["variable"].isin(VARIABLES)]
        for (sid, var), g in df.groupby(["source_id", "variable"]):
            out.setdefault((str(sid), str(var)), set()).update(g["category"].astype(str))
    return out


def test_natives_cover_every_source_and_exist():
    cfg = yaml.safe_load((ROOT / "config" / "natives.yaml").read_text(encoding="utf-8"))["sources"]
    published = _published()
    listed = {(sid, var) for sid, vs in cfg.items() for var in vs}
    assert set(published) - listed == set(), "sources missing from config/natives.yaml"
    assert listed - set(published) == set(), "config/natives.yaml lists unknown source variables"
    for (sid, var), cats in published.items():
        spec = cfg[sid][var] or {}
        native, neutral = spec.get("native", []), spec.get("neutral", [])
        assert spec.get("foreign_only") or native, (sid, var)
        missing = (set(native) | set(neutral)) - cats
        assert not missing, f"{sid} {var}: not published {missing}"
