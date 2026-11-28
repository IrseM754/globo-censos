"""Total population of the Cyprus districts (Phase 0c F2): parsing of CYSTAT table 1820055E."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_cystat_population as cy  # noqa: E402

UNITS = {"Lefkosia": "CY_D1", "Pafos": "CY_D6"}


def _ds(lefkosia: float = 369.4, measure: str = "Number (000's)",
        labels: tuple[str, ...] = ("Total", "Lefkosia", "Pafos"), values: tuple | None = None) -> dict:
    one = lambda label: {"category": {"index": {"0": 0}, "label": {"0": label}}}  # noqa: E731
    return {"id": ["URBAN/RURAL AREAS", "DISTRICT", "YEAR", "NUMBER, PERCENTAGE"], "size": [1, len(labels), 1, 1],
            "dimension": {"URBAN/RURAL AREAS": one("Total"), "YEAR": one("2024"), "NUMBER, PERCENTAGE": one(measure),
                          "DISTRICT": {"category": {"index": {str(i): i for i in range(len(labels))},
                                                    "label": {str(i): t for i, t in enumerate(labels)}}}},
            "value": list(values) if values else [478.3, lefkosia, 108.9]}


def test_parse_thousands_to_persons_without_total_row():
    df = cy.parse(_ds(), UNITS)
    got = {r.region_id: r.population for r in df.itertuples()}
    assert got == {"CY_D1": 369400, "CY_D6": 108900}
    assert set(df["boundary_version"]) == {"CYDIST2021"} and set(df["year"]) == {2024}


def test_districts_must_add_up_within_rounding():
    cy.parse(_ds(lefkosia=369.6), UNITS)      # 0.2 thousand off: rounding, as CYSTAT notes
    with pytest.raises(SystemExit):
        cy.parse(_ds(lefkosia=372.0), UNITS)


def test_wrong_measure_or_unknown_district_fails():
    with pytest.raises(SystemExit):
        cy.parse(_ds(measure="Percentage (%)"), UNITS)
    with pytest.raises(SystemExit):
        cy.parse(_ds(labels=("Total", "Lefkosia", "Keryneia")), UNITS)


def test_real_catalog_has_the_five_districts_and_not_the_area_without_figures():
    units = cy.catalog()
    assert set(units) == {"Lefkosia", "Ammochostos", "Larnaka", "Lemesos", "Pafos"}
    assert cy.NO_FIGURES not in units.values()
