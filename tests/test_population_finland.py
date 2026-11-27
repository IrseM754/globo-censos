"""Total population of Finland's municipalities (Phase 0c F2) from StatFin 11rh 'SSS'."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_statfi_finland as pf  # noqa: E402

LAU = {"FI_091": "Helsinki / Helsingfors", "FI_507": "Mäntyharju", "FI_049": "Espoo / Esbo", "FI_999": "X"}


def test_mapping_lau_and_derived_unit():
    df = pf.build(2025, {"091": 700, "507": 7, "049": 300, "999": 5}, {"091": "Helsinki", "507": "Mäntyharju",
                  "049": "Espoo", "999": "X"}, LAU, merged={"507", "999"}, derived={"507": "FI_507M"})
    assert df[["region_id", "boundary_version", "population"]].values.tolist() == [
        ["FI_507M", "FIMERGE2026", 7], ["FI_049", "LAU2024", 300], ["FI_091", "LAU2024", 700]]
    assert set(df["year"]) == {2025} and set(df["source_id"]) == {"suomi/statfi_vaerak"}


def test_name_must_match_lau():
    with pytest.raises(SystemExit):
        pf.build(2025, {"091": 700}, {"091": "Espoo"}, LAU, merged=set(), derived={})


def test_nuts_levels():
    names = {"091": "Helsinki", "507": "Mäntyharju", "049": "Espoo", "999": "X"}
    totals = {"091": 700, "507": 7, "049": 300, "999": 5}
    links = {"FI_091": "FI1B1", "FI_049": "FI1B1", "FI_507": "FI1DA", "FI_999": "FI1DA"}
    df = pf.build(2025, totals, names, LAU, merged={"507", "999"}, derived={"507": "FI_507M"},
                  country=1012, links=links)
    nuts = df[df["boundary_version"] == "NUTS2024"]
    assert nuts[["region_id", "level", "population"]].values.tolist() == [
        ["FI", "NUTS0", 1012], ["FI1B", "NUTS2", 1000], ["FI1B1", "NUTS3", 1000], ["FI1D", "NUTS2", 12],
        ["FI1DA", "NUTS3", 12]]
    with pytest.raises(SystemExit):   # territory change across NUTS 3 borders
        pf.build(2025, totals, names, LAU, merged={"507", "999"}, derived={"507": "FI_507M"}, country=1012,
                 links={**links, "FI_999": "FI1B1"})
    with pytest.raises(SystemExit):   # does not add up to the country
        pf.build(2025, totals, names, LAU, merged={"507", "999"}, derived={"507": "FI_507M"}, country=1013,
                 links=links)
