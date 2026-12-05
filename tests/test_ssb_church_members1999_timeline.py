"""Norway, members of the Church of Norway at 1 July 1999 (SSB release of 4 October 2000), timeline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_ssb_church_members1999_timeline as no  # noqa: E402
import validate  # noqa: E402

PAGE = """<table><tr><th>1998</th><td>48 462</td></tr>
<tr><th>1999</th><td></td></tr>
<tr><th>I alt<sup>1</sup></th><td>1</td><td>1</td><td>1</td><td>1</td><td>1</td><td>1</td><td>30</td><td>75,0</td></tr>
{dioceses}
<tr><td>Medlemmer i Den norske kyrkja per 1. juli 1999</td></tr></table>"""
ROW = "<tr><th>D{i}</th><td>1</td><td>1</td><td>1</td><td>1</td><td>1</td><td>1</td><td>{n}</td><td>80,0</td></tr>"


def page(last: int) -> str:
    return PAGE.format(dioceses="\n".join(ROW.format(i=i, n=2 if i else last) for i in range(no.DIOCESES)))


def test_members():
    assert no.members(page(10)) == (30, 75.0)
    with pytest.raises(ValueError, match="do not add up"):
        no.members(page(11))


@pytest.mark.skipif(not (no.RAW / "07459_1999.json").is_file(),
                    reason="run download_ssb_church_members1999_timeline.py")
def test_norway_church_members1999():
    df, labels = no.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY].set_index("category")
    assert set(d["region_id"]) == {"NO"} and set(d["year"]) == {1999}
    assert d.loc[no.MEMBER, "value"] == 3832666 and round(d.loc[no.MEMBER, "share"], 3) == 0.862
    assert d["value"].sum() == 4445329                                   # population, 1 January 1999
    assert all(labels[no.VARIABLE].get(c) for c in d.index)
