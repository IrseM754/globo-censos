"""Total population of Moldova's raions (Phase 0c F2): parsing of BNS POP010400rclreg."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import download_bns_moldova_population as md  # noqa: E402

UNITS = {md.norm("Mun. Chişinău"): "MD-CU", md.norm("Hânceşti"): "MD-HI", md.norm("U.T.A. Găgăuzia"): "MD-GA"}


def _ds(chisinau: int = 10, extra: str | None = None) -> dict:
    labels = {"0": "Whole country", "01": "Mun.Chisinau", "MD012": "Centru", "53": "..Hincesti",
              "96": "U.T.A. Gagauzia"}
    values = [16, chisinau, 2, 2, 4]
    if extra:
        labels["99"] = extra
        values.append(0)
    one = lambda code, label: {"category": {"index": {code: 0}, "label": {code: label}}}  # noqa: E731
    return {"id": ["Raioane", "Grupe de varsta", "Ani", "Medii", "Sexe"], "size": [len(labels), 1, 1, 1, 1],
            "dimension": {"Grupe de varsta": one("0", "Age groups - total"), "Ani": one("2026", "2026"),
                          "Medii": one("0", "Whole country"), "Sexe": one("0", "Total"),
                          "Raioane": {"category": {"index": {c: i for i, c in enumerate(labels)}, "label": labels}}},
            "value": values}


def test_parse_matches_statbank_spellings_and_drops_development_regions():
    df = md.parse(_ds(), UNITS)
    got = {(r.boundary_version, r.region_id): r.population for r in df.itertuples()}
    assert got == {("MDADM2024", "MD"): 16, ("MDRAI2020", "MD-CU"): 10, ("MDRAI2020", "MD-HI"): 2,
                   ("MDRAI2020", "MD-GA"): 4}


def test_districts_must_add_up_to_the_whole_country():
    with pytest.raises(SystemExit):
        md.parse(_ds(chisinau=11), UNITS)


def test_unknown_district_fails():
    with pytest.raises(SystemExit):
        md.parse(_ds(extra="..Nowhere"), UNITS)
