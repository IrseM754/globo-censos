r"""Total population of Denmark's municipalities (Statistics Denmark, newest quarter) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` (pipeline/download_eurostat_population.py) covers Denmark's NUTS regions; the 99 municipalities
(LAU 2024) had no population.

Source: StatBank table FOLK1B "Population at the first day of the quarter by region, sex, age and citizenship"
(Central Person Register), already downloaded and versioned by pipeline/download_dst_denmark.py
(data/raw/danmark/dst_folk1b/, SOURCE.md). Its citizenship item "0000 Total" (sex and age totals) is the total
population of each municipality. Nothing new is downloaded: re-run download_dst_denmark.py first to refresh the
quarter. The tooltip text (popsource.danmark/dst_folk1b in web/src/i18n/en.json) names the quarter's first day, so
this script, like transform_dst_denmark.py, stops when the quarter is not transform_dst_denmark.EXPECTED_QUARTER.

Geography: municipality code xxx -> LAU 2024 DK_xxx (checked one to one). Check: the municipalities add up exactly
to the published "All Denmark".

Writes:
  data/processed/population/danmark_dst_folk1b.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_dst_denmark.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_dst_denmark as dk  # noqa: E402

SOURCE_ID = "danmark/dst_folk1b"
OUT = schema.PROCESSED_DIR / "population" / "danmark_dst_folk1b.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(quarter: str, totals: dict[str, float], lau_ids: set[str]) -> pd.DataFrame:
    """totals: {region code: published total} ("000" = Denmark, 08x = regions, >= "100" = municipalities)."""
    if quarter != dk.EXPECTED_QUARTER:
        raise SystemExit(f"FOLK1B quarter {quarter}: update EXPECTED_QUARTER and the popsource/sourcekind texts")
    munis = {k: v for k, v in totals.items() if k >= "100"}
    ids = {f"DK_{k}" for k in munis}
    if ids != lau_ids:
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(ids ^ lau_ids)}")
    if abs(sum(munis.values()) - totals["000"]) > 0.5:
        raise SystemExit(f"municipalities {sum(munis.values())} != All Denmark {totals['000']}")
    rows = [{"region_id": f"DK_{k}", "level": "LAU", "boundary_version": "LAU2024", "year": int(quarter[:4]),
             "population": int(v), "source_id": SOURCE_ID} for k, v in munis.items()]
    return pd.DataFrame(rows, columns=POP_COLUMNS).sort_values("region_id").reset_index(drop=True)


def main() -> int:
    folk = dk.read("FOLK1B")
    (quarter,) = folk["TID_code"].unique()
    t = folk[(folk["KØN_code"] == "TOT") & (folk["ALDER_code"] == "IALT") & (folk["STATSB_code"] == "0000")]
    if t["OMRÅDE_code"].duplicated().any():
        raise SystemExit("FOLK1B: a region has two totals")
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    out = build(quarter, dict(zip(t["OMRÅDE_code"], t["INDHOLD"])),
                set(lau.loc[lau["region_id"].str.startswith("DK_"), "region_id"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} municipalities, quarter {quarter}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
