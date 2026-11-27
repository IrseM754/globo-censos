"""Total population of Poland and its gminas (Phase 0c F2) from GUS BDL variable 60641."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_gus_poland as pp  # noqa: E402


def unit(uid: str, name: str, **vals: int) -> dict:
    return {"id": uid, "name": name, "values": [{"year": y[1:], "val": v} for y, v in vals.items()]}


# Bochnia (urban), Kamienica (rural, gives territory to the new Szczawa), Zaniemyśl (rural -> urban-rural)
UNITS = [unit("011212001011", "Bochnia", y2024=100, y2025=100),
         unit("011212001014", "Bochnia - miasto", y2025=100),          # sub-unit, skipped
         unit("011212207052", "Kamienica", y2024=80, y2025=60),
         unit("011212207132", "Szczawa", y2025=20),
         unit("023016125052", "Zaniemyśl", y2024=50),
         unit("023016125053", "Zaniemyśl", y2025=50)]
LAU = {"PL_1001121200101": "Bochnia", "PL_1001121220705": "Kamienica", "PL_1002301612505": "Zaniemyśl"}


def test_gminas_and_territorial_changes():
    df, notes = pp.build(2025, 230, UNITS, LAU)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["PL_1001121200101", "LAU", 100], ["PL_1002301612505", "LAU", 50], ["PL", "NUTS0", 230]]
    assert set(df["year"]) == {2025}
    assert len(notes) == 2   # Szczawa new, Kamienica skipped


def test_checks():
    with pytest.raises(SystemExit):   # gminas do not add up
        pp.build(2025, 231, UNITS, LAU)
    with pytest.raises(SystemExit):   # name mismatch
        pp.build(2025, 230, UNITS, {**LAU, "PL_1001121200101": "Kraków"})
    with pytest.raises(SystemExit):   # new gmina with no changed gmina in its powiat
        pp.build(2025, 230, [u for u in UNITS if u["name"] != "Kamienica"]
                 + [unit("011212207052", "Kamienica", y2024=60, y2025=60)], LAU)


def test_bdl_regions_and_subregions_matched_to_nuts_by_name_and_summed():
    nuts = pd.DataFrame({"region_id": ["PL91", "PL92", "PL911", "PL912", "PL921"],
                         "level": ["NUTS2", "NUTS2", "NUTS3", "NUTS3", "NUTS3"],
                         "name": ["Warszawski stołeczny", "Mazowiecki regionalny", "Miasto Warszawa",
                                  "Warszawski wschodni", "Radomski"]})
    unit = lambda name, v: {"name": name, "values": [{"year": "2025", "val": v}]}   # noqa: E731
    regions = [unit("REGION WARSZAWSKI STOŁECZNY", 30), unit("REGION MAZOWIECKI REGIONALNY", 5)]
    subs = [unit("PODREGION MIASTO WARSZAWA", 20), unit("PODREGION WARSZAWSKI WSCHODNI", 10),
            unit("PODREGION RADOMSKI", 5)]
    rows = {r[0]: r[3] for r in pp.nuts_rows(2025, 35, regions, subs, nuts)}
    assert rows == {"PL91": 30, "PL92": 5, "PL911": 20, "PL912": 10, "PL921": 5}
    with pytest.raises(SystemExit):
        pp.nuts_rows(2025, 35, regions, subs[:2] + [unit("PODREGION RADOMSKI", 6)], nuts)
