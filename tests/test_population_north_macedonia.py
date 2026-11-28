"""Total population of North Macedonia (Phase 0c F2) from MakStat estimates at 31 December."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_makstat_north_macedonia as pm  # noqa: E402

NAMES = {nuts: f"{word} Statistical Region" for nuts, word in pm.REGIONS.values()}


def _inputs(shift: int = 0):
    regions = {code: (word, 10) for code, (_, word) in pm.REGIONS.items()}
    lau_ids = {f"M{code}": f"MK_{nuts}01" for code, (nuts, _) in pm.REGIONS.items()}
    lau_nuts3 = {lau: lau[3:8] for lau in lau_ids.values()}
    municipalities = {code: (f"M{code}", 10 + (shift if code == "001" else 0)) for code in pm.REGIONS}
    return regions, municipalities, lau_ids, lau_nuts3


def test_levels():
    regions, municipalities, lau_ids, lau_nuts3 = _inputs()
    df = pm.build(2025, 80, regions, municipalities, NAMES, lau_ids, lau_nuts3)
    by = dict(zip(df["region_id"], zip(df["level"], df["population"])))
    assert by["MK"] == ("NUTS0", 80) and by["MK00"] == ("NUTS2", 80)
    assert by["MK008"] == ("NUTS3", 10) and by["MK_MK00101"] == ("LAU", 10)
    assert set(df.loc[df["level"] == "LAU", "boundary_version"]) == {"LAU2024"}


def test_municipal_sums_must_match_regions():
    regions, municipalities, lau_ids, lau_nuts3 = _inputs(shift=1)
    with pytest.raises(SystemExit):
        pm.build(2025, 80, regions, municipalities, NAMES, lau_ids, lau_nuts3)


def test_region_name_check():
    regions, municipalities, lau_ids, lau_nuts3 = _inputs()
    bad = dict(NAMES, MK002="Polog Statistical Region")
    with pytest.raises(SystemExit):
        pm.build(2025, 80, regions, municipalities, bad, lau_ids, lau_nuts3)


@pytest.mark.skipif(not (pm.RAW / "Ops.mk.json").exists(), reason="MakStat extracts not downloaded")
def test_real_files():
    year, rep = pm.extract(pm.RAW / "MKD.en.json")
    _, regions = pm.extract(pm.RAW / "Reg.en.json")
    _, municipalities = pm.extract(pm.RAW / "Ops.mk.json")
    lau_ids, lau_nuts3 = pm.lau_catalogue()
    df = pm.build(year, rep[""][1], regions, municipalities, pm.nuts3_names(), lau_ids, lau_nuts3)
    assert len(df) == 2 + 8 + 80
