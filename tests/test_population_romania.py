"""Romania's population by region and county (pipeline/download_ins_population.py)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import download_ins_population as ins  # noqa: E402
import schema  # noqa: E402

CSV = """Varste si grupe de varsta, Sexe, Medii de rezidenta, Macroregiuni  regiuni de dezvoltare si judete, Ani, UM: Numar persoane, Valoare
Total, Total, Total, TOTAL, Anul 2026, Numar persoane, 60
Total, Total, Total, MACROREGIUNEA TREI, Anul 2026, Numar persoane, 60
Total, Total, Total, Regiunea BUCURESTI - ILFOV, Anul 2026, Numar persoane, 60
Total, Total, Total, Ilfov, Anul 2026, Numar persoane, 20
Total, Total, Total, Municipiul Bucuresti, Anul 2026, Numar persoane, 40
"""
NUTS = pd.DataFrame({"region_id": ["RO32", "RO321", "RO322"], "level": ["NUTS2", "NUTS3", "NUTS3"],
                     "name": ["Bucureşti-Ilfov", "Bucureşti", "Ilfov"]})


def test_territories_matched_by_name_and_summed_exactly():
    year, vals = ins.values(CSV)
    out = ins.build(year, vals, NUTS).set_index("region_id")["population"]
    assert year == 2026 and out["RO"] == 60 and out["RO32"] == 60 and out["RO321"] == 40 and out["RO322"] == 20


def test_region_must_equal_its_counties():
    year, vals = ins.values(CSV.replace("Ilfov, Anul 2026, Numar persoane, 20", "Ilfov, Anul 2026, Numar persoane, 21"))
    with pytest.raises(ValueError):
        ins.build(year, vals, NUTS)


def test_processed_romania_population_adds_up():
    f = schema.PROCESSED_DIR / "population" / "romania_ins_pop105a.csv"
    if not f.exists():
        return
    df = pd.read_csv(f)
    assert df.groupby("level").size().to_dict() == {"NUTS0": 1, "NUTS2": 8, "NUTS3": 42}
    ro = df.loc[df["level"] == "NUTS0", "population"].iat[0]
    for level in ("NUTS2", "NUTS3"):
        assert df.loc[df["level"] == level, "population"].sum() == ro
