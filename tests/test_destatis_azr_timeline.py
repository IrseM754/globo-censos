"""Tests for the Germany AZR timeline transform (Fachserie 1 Reihe 2, 31 Dec 2005/2010/2015/2020)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_destatis_azr_timeline as azr  # noqa: E402
import validate  # noqa: E402

pytestmark = pytest.mark.skipif(not azr.have_raw() or not (schema.BOUNDARIES_DIR / "DEAZR2025.regions.csv").exists(),
                                reason="AZR timeline workbooks or German boundaries missing")


@pytest.fixture(scope="module")
def result():
    return azr.transform()


def test_clean_names():
    assert azr.clean("Serbien ¹ (mit und ohne Kosovo)") == "Serbien (mit und ohne Kosovo)"
    assert azr.clean("Cottbus, Stadt 4") == "Cottbus, Stadt"
    assert azr.land_header("Nieder-\nsachsen") == "Niedersachsen"
    assert azr.land_header("Mecklenburg-Vorpommern") == "Mecklenburg-Vorpommern"
    assert azr.base("Weiden i. d. Opf, Kreisfreie Stadt") == azr.base("Weiden in der Oberpfalz")


def test_national_total_matches_published_total(result):
    df, _ = result
    totals = azr.azr_totals()     # table 1 of the 2020 edition: foreign population according to the AZR
    d = df[(df["region_id"] == "DE") & (df["category"] != schema.NO_DATA_CATEGORY)]
    by_year = d.groupby("year")["value"].sum()
    assert sorted(by_year.index) == [2005, 2010, 2015, 2020]
    for year, total in by_year.items():
        assert total == pytest.approx(totals[year], abs=0.5), year


def test_regions_add_up_and_changed_kreise_are_no_data(result):
    df, labels = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for year in (2015, 2020):
        y = d[d["year"] == year]
        # the Kreise (and the units published together) add up to Germany, but for the Kreise changed since
        changed = {2015: ("Göttingen", "Osterode am Harz", "Eisenach", "Wartburgkreis"),
                   2020: ("Eisenach", "Wartburgkreis")}[year]
        left_out = sum(sum(c.values()) for n, c in azr.table18(year) if azr.base(n) in {azr.base(x) for x in changed})
        assert y.loc[y["level"] == "NUTS3", "value"].sum() + left_out == pytest.approx(
            y.loc[y["level"] == "NUTS0", "value"].sum(), abs=50)   # 2020: every figure rounded to a multiple of 5
        # every NUTS 2 unit of Germany has data (Länder from table 10, Regierungsbezirke from table 18)
        assert y.loc[(y["level"] == "NUTS2") & y["region_id"].str.startswith("DE"), "region_id"].nunique() == 38
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    gottingen = df[(df["region_id"] == "DE91C")]
    assert set(gottingen.loc[gottingen["year"] == 2015, "category"]) == {schema.NO_DATA_CATEGORY}
    assert (gottingen.loc[gottingen["year"] == 2020, "category"] != schema.NO_DATA_CATEGORY).all()
    for year in (2015, 2020):   # Eisenach merged into the Wartburgkreis in 2021
        assert {"DEG0R", "DE402", "DE40G", "DEC01"} <= set(nd.loc[nd["year"] == year, "region_id"])
    assert set(d["category"]) <= set(labels[azr.VARIABLE])


def test_validator(result):
    df, _ = result
    assert validate.validate(df, validate.load_region_catalog()) == []
