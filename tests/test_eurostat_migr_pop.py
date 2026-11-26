"""Eurostat annual population by citizenship / country of birth (transform_eurostat_migr_pop.py) on the versioned raw files."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_eurostat_migr_pop as tm  # noqa: E402


@pytest.mark.parametrize("dataset,variable", [("migr_pop1ctz", "citizenship_country"),
                                              ("migr_pop3ctb", "country_of_birth")])
def test_hungary_whole_population_national_level(dataset, variable):
    if not tm.raw_path(dataset).is_file():
        pytest.skip("raw Eurostat file not downloaded")
    df = tm.transform(dataset)
    hu = df[(df["region_id"] == "HU") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(hu["level"]) == {"NUTS0"} and set(hu["variable"]) == {variable}
    assert hu["year"].nunique() == 1 and hu["year"].iloc[0] >= 2025
    # The partition adds up exactly to the published TOTAL: shares sum to 1, nationals included once.
    assert abs(hu["share"].sum() - 1) < 1e-9 and hu["category"].is_unique
    assert "Reporting country" in set(hu["category"]) and "Hungary" not in set(hu["category"])
    assert not {"Total", "Europe*", "Asia", "Foreign country"} & set(hu["category"])
    assert set(df.loc[df["region_id"] != "HU", "category"]) == {schema.NO_DATA_CATEGORY}
