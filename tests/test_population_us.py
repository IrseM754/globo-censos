"""Total population of U.S. regions (Phase 0c F2): parsing of the Census PEP Vintage 2025 files."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_census_pep_population as pep  # noqa: E402


def _frames(pr_state_total: int = 30):
    state = pd.DataFrame({"SUMLEV": ["010", "040", "040"], "STATE": ["00", "06", "72"],
                          "POPESTIMATE2025": ["999", "100", str(pr_state_total)]})
    county = pd.DataFrame({"SUMLEV": ["040", "050"], "STATE": ["06", "06"], "COUNTY": ["000", "037"],
                           "POPESTIMATE2025": ["100", "60"]})
    pr = pd.DataFrame({"SUMLEV": ["050"] * 4, "MUNICIPIO": ["001", "001", "003", "003"],
                       "YEAR": ["6", "7", "6", "7"], "POPESTIMATE": ["11", "12", "19", "18"]})
    return state, county, pr


def test_parse_takes_2025_estimates_and_puerto_rico_year_code():
    df = pep.parse(*_frames())
    got = {(r.level, r.region_id): r.population for r in df.itertuples()}
    assert got == {("nation", "US"): 999, ("state", "06"): 100, ("state", "72"): 30, ("county", "06037"): 60,
                   ("county", "72001"): 12, ("county", "72003"): 18}
    assert set(df["year"]) == {2025} and set(df["boundary_version"]) == {"CB2024"}


def test_parse_fails_if_municipios_do_not_add_up():
    with pytest.raises(SystemExit):
        pep.parse(*_frames(pr_state_total=31))


def test_catalog_restriction_allows_only_island_areas_to_be_missing():
    df = pep.parse(*_frames())
    cat = {"state": {"06", "72", "66"}, "county": {"06037", "72001", "72003"}}
    out = pep.restrict_to_catalog(df, cat)
    assert len(out) == 5
    with pytest.raises(SystemExit):
        pep.restrict_to_catalog(df, {"state": {"06", "72", "48"}, "county": set()})
