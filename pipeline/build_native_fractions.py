"""Native part of the "partly native" categories of config/natives.yaml -> web/src/generated/native_fractions.json.

Colouring only (non-native view, task R2): nothing is estimated and the detail panel still lists every category as
published. Some categories are native only for part of the people in them, and a published cross-table says which
part. Today there is one case (QUESTIONS.md Q31):

  uk/nisra_census2021, passports_held: "Ireland only" and "Ireland and other (not United Kingdom)" count as national
  only for people born in Northern Ireland. NISRA table DT-0021 (country of birth x passports held, by LGD and for
  Northern Ireland; data/raw/uk/nisra_dt0021/) gives, per region, the share of each of these categories held by
  people born in Northern Ireland. The ratio is taken within DT-0021 (whose counts carry the Flexible Table Builder's
  disclosure control) and applied to the published category share by web/src/nonnative.ts.

Output: {source_id: {variable: {region_id: {category: fraction 0..1}}}}

Usage:  .venv\\Scripts\\python.exe pipeline/build_native_fractions.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

NATIVES_FILE = schema.ROOT / "config" / "natives.yaml"
OUT = schema.ROOT / "web" / "src" / "generated" / "native_fractions.json"
RAW = schema.RAW_DIR / "uk" / "nisra_dt0021"
NI_BORN = "Europe: United Kingdom: Northern Ireland"
NI_ITL1 = "TLN"   # Northern Ireland as an ITL1 region (uk/nisra_census2021)
NI_NATION = "N92000002"   # the same whole-nation figures at the UK nation level (QUESTIONS.md Q122)
COB = "Country of Birth - 12 Categories Label"
PASSPORT = "Passports Held - 18 Categories Label"


def fractions(df: pd.DataFrame, categories: list[str]) -> dict[str, float]:
    out = {}
    for cat in categories:
        rows = df[df[PASSPORT] == cat]
        if rows.empty:
            raise ValueError(f"DT-0021: no rows for {cat!r}")
        total = rows["Count"].sum()
        born = rows.loc[rows[COB] == NI_BORN, "Count"].sum()
        out[cat] = round(float(born / total), 6) if total > 0 else 0.0
    return out


def nisra_passports(categories: list[str]) -> dict[str, dict[str, float]]:
    lgd = pd.read_csv(RAW / "dt0021_lgd14.csv")
    ni = pd.read_csv(RAW / "dt0021_ni.csv")
    out = {code: fractions(g, categories) for code, g in lgd.groupby("Local Government District 2014 Code")}
    if len(out) != 11:
        raise ValueError(f"DT-0021: expected 11 LGDs, got {len(out)}")
    out[NI_ITL1] = out[NI_NATION] = fractions(ni, categories)
    return out


BUILDERS = {("uk/nisra_census2021", "passports_held"): nisra_passports}


def build() -> dict:
    cfg = yaml.safe_load(NATIVES_FILE.read_text(encoding="utf-8"))["sources"]
    out: dict = {}
    for sid, variables in cfg.items():
        for var, spec in (variables or {}).items():
            cats = (spec or {}).get("partly_native")
            if not cats:
                continue
            builder = BUILDERS.get((sid, var))
            if builder is None:
                raise ValueError(f"{sid} {var}: partly_native categories but no cross-table builder")
            out.setdefault(sid, {})[var] = builder(list(cats))
    return out


def main() -> int:
    out = build()
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for sid, vs in out.items():
        for var, regions in vs.items():
            print(f"{sid} {var}: {len(regions)} regions")
    print(f"Saved: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
