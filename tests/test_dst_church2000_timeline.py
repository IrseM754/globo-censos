"""Denmark, members of the National Church at 1 January 2000 (Nyt fra Danmarks Statistik no. 225, 2000), timeline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_dst_church2000_timeline as dk  # noqa: E402
import validate  # noqa: E402

TEXT = """Antal
Folkekirkemedlemmer i pct. af hele befolkningen
1. januar 1999 4 539 857 69,3 77,3 88,5 90,0 85,4
1. januar 2000 1 234 567 68,5 76,9 88,2 89,8 85,1
Nettoudmeldelser1 pr. 10 000 personer
"""


def test_members():
    assert dk.members(TEXT) == (1234567, 85.1)
    with pytest.raises(ValueError, match="not found once"):
        dk.members(TEXT.replace("1. januar 2000", "1. januar 2001"))


@pytest.mark.skipif(not (dk.RAW / "NR225.pdf").is_file(), reason="run download_dst_church2000_timeline.py")
def test_denmark_church2000():
    df, labels = dk.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY].set_index("category")
    assert set(d["region_id"]) == {"DK"} and set(d["year"]) == {2000}
    assert d.loc[dk.MEMBER, "value"] == 4536422 and round(d.loc[dk.MEMBER, "share"], 3) == 0.851
    assert d["value"].sum() == 5330020                                   # population, 1 January 2000
    assert all(labels[dk.VARIABLE].get(c) for c in d.index)
