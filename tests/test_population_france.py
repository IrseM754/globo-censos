"""France's population by department and commune (pipeline/download_insee_population.py)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import download_insee_population as insee  # noqa: E402
import schema  # noqa: E402

EST = pd.DataFrame({"GEO": ["F", "01", "971"], "GEO_OBJECT": ["FRANCE", "DEP", "DEP"], "population": [30, 20, 10]})
COM = pd.DataFrame({"GEO": ["01001", "01002", "97101"], "population": [5, 7, 10]})
MVT = pd.DataFrame({"MOD": ["32", "10", "32"], "DATE_EFF": ["2025-01-01", "2025-01-01", "2023-01-01"],
                    "COM_AV": ["01002", "97101", "01001"], "COM_AP": ["01002", "97101", "01001"]})
LAU_NUTS = {"FR_01001": "FRK21", "FR_01002": "FRK21", "FR_97101": "FRY10"}


def test_departments_mapped_and_merged_communes_get_no_population():
    out, notes = insee.build(2026, EST, 2023, COM, MVT, set(LAU_NUTS), LAU_NUTS)
    pop = out.set_index("region_id")["population"]
    assert pop["FR"] == 30 and pop["FRK21"] == 20 and pop["FRK2"] == 20 and pop["FRY10"] == 10
    assert pop["FR_01001"] == 5 and pop["FR_97101"] == 10          # older merge and a renaming keep theirs
    assert "FR_01002" not in pop.index and notes == ["FR_01002: commune changed after 2024-01-01"]


def test_departments_must_add_up_to_france():
    with pytest.raises(ValueError):
        insee.build(2026, EST.assign(population=[31, 20, 10]), 2023, COM, MVT, set(LAU_NUTS), LAU_NUTS)


def test_processed_france_population_adds_up():
    f = schema.PROCESSED_DIR / "population" / "france_insee_population.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    sizes = df.groupby("level").size().to_dict()
    assert sizes["NUTS0"] == 1 and sizes["NUTS3"] == 101 and sizes["LAU"] > 34000
    fr = df.loc[df["level"] == "NUTS0", "population"].iat[0]
    for level in ("NUTS2", "NUTS3"):
        assert df.loc[df["level"] == level, "population"].sum() == fr


def test_merger_on_the_lau_date_counts_when_lau_still_draws_the_absorbed_commune():
    mvt = pd.DataFrame({"MOD": ["32", "32", "32", "32"],
                        "DATE_EFF": ["2024-01-01", "2024-01-01", "2024-01-01", "2024-01-01"],
                        "COM_AV": ["08053", "08294", "11111", "22222"],
                        "COM_AP": ["08053", "08053", "11111", "11111"]})
    # Bazeilles absorbed La Moncelle, but LAU 2024 still has La Moncelle: both excluded.
    # 11111 absorbed 22222 and LAU 2024 already shows the merged commune: 11111 keeps its figure.
    assert insee.changed_communes(mvt, {"08053", "08294", "11111"}) == {"08053", "08294"}
