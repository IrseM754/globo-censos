"""Cyprus 2001 census (CYSTAT, Volumes I and IV) for the timeline (QUESTIONS.md Q84)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_cystat_cyprus_census2001_timeline as cy  # noqa: E402
import validate  # noqa: E402


def test_parse_row_english_label():
    assert cy.parse_row("| ΈΑ - Greek | 632.540| 427.590|") == ("Greek", [632540, 427590])
    assert cy.parse_row("| ǽimbabwe | 28| 23| 5|") == ("Zimbabwe", [28, 23, 5])
    assert cy.parse_row("|4248 ǽȚ | | |") is None
    with pytest.raises(ValueError):
        cy.parse_row("| Ȣabc | 1|")


def _value(d, rid, variable, category):
    (v,) = d.loc[(d["region_id"] == rid) & (d["variable"] == variable) & (d["category"] == category), "value"]
    return v


@pytest.mark.skipif(not cy.have_raw(), reason="run download_cystat_cyprus_census2001_timeline.py")
def test_cyprus_census2001():
    df, labels = cy.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    country, d = d[d["level"] == "NUTS0"], d[d["level"] != "NUTS0"]
    # Cyprus as a whole: the published all-districts figures
    assert set(country["region_id"]) == {"CY"}
    assert country.groupby("variable")["value"].sum().eq(689565).all()
    assert _value(country, "CY", "religion", "Orthodox") == d.loc[
        (d["variable"] == "religion") & (d["category"] == "Orthodox"), "value"].sum()
    # country of birth: Volume IV table 2, whole country only
    birth = country[country["variable"] == "country_of_birth"]
    assert len(birth) == 52 and _value(birth, "CY", "country_of_birth", "Cyprus") == 600925
    assert _value(birth, "CY", "country_of_birth", "Georgia") == 7690
    assert _value(birth, "CY", "country_of_birth", "NOT STATED") == 735
    assert "country_of_birth" not in set(d["variable"])
    assert labels["country_of_birth"]["NOT STATED"] == "Not stated"
    assert set(d["year"]) == {2001} and (df["source_id"] == "cyprus/cystat_census2001_timeline").all()
    assert set(d["variable"]) == {"citizenship_country", "religion", "main_language"}
    total = d.groupby(["variable", "region_id"])["value"].sum()
    for var in ("citizenship_country", "religion", "main_language"):
        assert total[var].sum() == 689565                        # enumerated population, 1 October 2001
        assert total[var, "CY_D1"] == 273642 and total[var, "CY_D3"] == 37738
    assert set(df.loc[(df["category"] == schema.NO_DATA_CATEGORY) & (df["level"] != "NUTS0"), "region_id"]) == {"CY_DX"}
    assert _value(d, "CY_D6", "citizenship_country", "United Kingdom") == 3374
    assert _value(d, "CY_D1", "citizenship_country", "Zimbabwe") == 22
    assert _value(d, "CY_D5", "religion", "Orthodox") == 185360
    assert _value(d, "CY_D4", "main_language", "Russian") == 1416
    assert d.loc[d["variable"] == "citizenship_country", "category"].nunique() == 133
    assert labels["main_language"]["Yungoslavian"] == "Yugoslavian"
    assert labels["citizenship_country"]["NOT STATED"] == "Not stated"


def test_code_tree():
    nodes = [("1", "EUROPE", 7), ("11", "EU", 5), ("1101", "Austria", 2), ("1102", "Belgium", 3), ("13", "Other", 2),
             ("6", "NOT STATED", 1)]
    assert cy.code_tree(nodes, 8, "t") == [("Austria", 2), ("Belgium", 3), ("Other", 2), ("NOT STATED", 1)]
    with pytest.raises(ValueError):
        cy.code_tree(nodes, 9, "t")
