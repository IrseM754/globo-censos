"""Tests for the GUS Poland census 2021 transform (national-ethnic identity, language at home, religion)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_gus_poland as pl  # noqa: E402

BOOKS = [pl.RAW / pl.MULTI[v]["book"] for v in pl.MULTI] + [pl.RAW / pl.REL["book"]]
needs_raw = pytest.mark.skipif(not all(p.exists() for p in BOOKS), reason="GUS workbooks missing")


def test_clean_and_indent():
    assert pl.clean("Inna niż polska\n       w tym:") == "Inna niż polska"
    assert pl.clean("Ogółem1") == "Ogółem"
    assert pl.indent("       śląska") == 7
    assert pl.GMINA_PREFIX.sub("", "gm. m-w. Nowogrodziec") == "Nowogrodziec"
    assert pl.GMINA_PREFIX.sub("", "gm. m. Bolesławiec") == "Bolesławiec"


def test_religion_partition_residual_and_leaves():
    e = [("Ogółem", 100, 1), ("Udzielający odpowiedzi na pytanie o wyznanie", 80, 2),
         ("należący do wyznania", 70, 3), ("chrześcijaństwo", 65, 4), ("A", 60, 7), ("B", 4, 7),
         ("islam", 2, 4), ("nienależący do żadnego wyznania", 10, 3),
         ("Odmawiający odpowiedzi na pytanie o wyznanie", 20, 2)]
    p = pl.religion_partition("X", e)
    assert p["items"]["A"] == 60 and p["items"]["islam"] == 2 and "chrześcijaństwo" not in p["items"]
    assert p["items"][pl.NOT_PUBLISHED_THRESHOLD] == 4       # 70 - (60 + 4 + 2)
    assert p["items"]["Nie ustalono"] == 0
    with pytest.raises(ValueError):                          # head rows that do not add up
        pl.religion_partition("X", e[:-1])


def test_multi_rows_share_of_responses():
    b = dict(major=90, items={"śląska": 30}, undet=0)
    rows = pl.multi_rows("ethnicity", b, ("PL", "NUTS0", "NUTS2024"))
    assert {r["category"]: r["share"] for r in rows} == {"Polska": 0.75, "śląska": 0.25}


@needs_raw
def test_transform_levels_and_partitions():
    df = pl.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var in ("ethnicity", "language_at_home", "religion"):
        v = d[d["variable"] == var]
        assert v.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 15, "LAU": 2477}
        assert ((v.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
        assert not set(v["region_id"]) & {"PL91", "PL92"}    # Mazowieckie spans two NUTS2 regions
    eth = d[d["variable"] == "ethnicity"].set_index(["region_id", "category"])["value"]
    assert eth[("PL", "śląska")] == 596224 and eth[("PL", "Polska")] == 37595069   # GUS TABL. 1
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "PL")].set_index("category")["value"]
    assert rel.sum() == 38036118 and pl.NOT_PUBLISHED_THRESHOLD not in rel.index
