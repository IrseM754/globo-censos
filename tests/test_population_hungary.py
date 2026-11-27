"""Hungary's population by settlement (pipeline/download_ksh_population.py)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import download_ksh_population as ksh  # noqa: E402
import schema  # noqa: E402


def _df(rows):
    return pd.DataFrame(rows, columns=["name", "code", "status", "county", "population", "area"])


NEW = _df([("Budapest", "13578", "főváros", None, 100, 50000),
           ("Budapest 01. ker.", "09566", "fővárosi kerület", "főváros", 40, 300),
           ("Aba", "17376", "város", "Fejér", 30, 8805),
           ("Zsira", "04622", "község", "Győr-Moson-Sopron", 20, 1467),
           ("Új", "99999", "község", "Fejér", 5, 1000)])
OLD = _df([("Budapest", "13578", "főváros", None, 101, 50000),
           ("Aba", "17376", "város", "Fejér", 31, 8805),
           ("Zsira", "04622", "község", "Győr-Moson-Sopron", 21, 1300)])
LAU_NUTS = {"HU_13578": "HU110", "HU_17376": "HU211", "HU_04622": "HU221"}


def test_districts_left_out_counties_summed_and_changed_settlements_get_no_population():
    out, notes = ksh.build(2026, NEW, 155, OLD, set(LAU_NUTS), LAU_NUTS)
    pop = out.set_index("region_id")["population"]
    assert pop["HU"] == 155 and pop["HU110"] == 100 and pop["HU211"] == 35 and pop["HU21"] == 35
    assert pop["HU_13578"] == 100 and pop["HU_17376"] == 30
    assert "HU_04622" not in pop.index and any("HU_04622" in n for n in notes)   # area 1300 -> 1467 ha


def test_settlements_must_add_up_to_the_published_total():
    with pytest.raises(ValueError):
        ksh.build(2026, NEW, 160, OLD, set(LAU_NUTS), LAU_NUTS)


def test_processed_hungary_population_adds_up():
    f = schema.PROCESSED_DIR / "population" / "magyarorszag_ksh_population.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    sizes = df.groupby("level").size().to_dict()
    assert sizes["NUTS0"] == 1 and sizes["NUTS2"] == 8 and sizes["NUTS3"] == 20 and sizes["LAU"] > 3100
    hu = df.loc[df["level"] == "NUTS0", "population"].iat[0]
    for level in ("NUTS2", "NUTS3"):
        assert df.loc[df["level"] == level, "population"].sum() == hu
