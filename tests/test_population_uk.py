"""Total population of UK regions (Phase 0c F2): parsing of the ONS mid-2025 estimates."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_ons_mye_population as mye  # noqa: E402


def _sheet(london: int = 30) -> pd.DataFrame:
    rows = [("K02000001", "UNITED KINGDOM", "Country", 999),
            ("E12000007", "LONDON", "Region", london), ("E09000001", "City of London", "London Borough", 10),
            ("E09000033", "Westminster", "London Borough", 20), ("E10000006", "Cumbria", "County", 5),
            ("E92000001", "ENGLAND", "Country", 7)]
    rows += [(c, c, "Region", 0) for c in mye.ITL1 if c != "E12000007"]
    return pd.DataFrame(rows, columns=["code", "name", "geography", "all_ages"])


LOOKUP = {"E09000001": "TLI", "E09000033": "TLI"}


def test_parse_local_authorities_and_itl1():
    df = mye.parse(_sheet(), {"E09000001", "E09000033"}, LOOKUP)
    got = {(r.boundary_version, r.region_id): r.population for r in df.itertuples()}
    assert got[("UKLAD2023", "E09000033")] == 20 and got[("UKITL2021", "TLI")] == 30
    # counties (E10) and the UK total are not regions of the map; the 4 countries are the nation level
    assert len(df) == 2 + len(mye.ITL1) + 4
    assert got[("UKCTRY2023", "E92000001")] == 7 and got[("UKCTRY2023", "S92000003")] == 0
    assert set(df["year"]) == {2025}


def test_itl1_must_equal_the_sum_of_its_local_authorities():
    with pytest.raises(SystemExit):
        mye.parse(_sheet(london=31), {"E09000001", "E09000033"}, LOOKUP)


def test_missing_catalogue_authority_fails():
    with pytest.raises(SystemExit):
        mye.parse(_sheet(), {"E09000001", "E09000033", "S12000049"}, LOOKUP)
