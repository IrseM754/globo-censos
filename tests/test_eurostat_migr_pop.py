"""Eurostat annual population by citizenship / country of birth (transform_eurostat_migr_pop.py) on the versioned raw files."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_eurostat_migr_pop as tm  # noqa: E402


@pytest.mark.parametrize("dataset,variable", [("migr_pop1ctz", "citizenship_country"),
                                              ("migr_pop3ctb", "country_of_birth")])
def test_whole_population_national_level(dataset, variable):
    if not tm.raw_path(dataset).is_file():
        pytest.skip("raw Eurostat file not downloaded")
    df = tm.transform(dataset)
    countries = {"HU": "Hungary", "RO": "Romania", "BG": "Bulgaria", "SI": "Slovenia", "LU": "Luxembourg",
                 "BE": "Belgium", "IT": "Italy", "NO": "Norway", "CZ": "Czechia", "LV": "Latvia"}
    countries = {k: v for k, v in countries.items() if k not in tm.SKIP.get(dataset, ())}
    for geo, name in countries.items():
        c = df[(df["region_id"] == geo) & (df["category"] != schema.NO_DATA_CATEGORY)]
        assert set(c["level"]) == {"NUTS0"} and set(c["variable"]) == {variable}
        assert c["year"].nunique() == 1 and c["year"].iloc[0] >= 2025
        # The partition adds up exactly to the published TOTAL: shares sum to 1, nationals included once.
        assert abs(c["share"].sum() - 1) < 1e-9 and c["category"].is_unique
        assert "Reporting country" in set(c["category"]) and name not in set(c["category"])
        assert not {"Total", "Europe*", "Asia", "Foreign country"} & set(c["category"])
    assert set(df.loc[~df["region_id"].isin(list(countries)), "category"]) == {schema.NO_DATA_CATEGORY}


def test_skipped_country_is_no_data():
    if not tm.raw_path("migr_pop1ctz").is_file():
        pytest.skip("raw Eurostat file not downloaded")
    df = tm.transform("migr_pop1ctz")
    for geo in tm.SKIP["migr_pop1ctz"]:
        assert set(df.loc[df["region_id"] == geo, "category"]) == {schema.NO_DATA_CATEGORY}
