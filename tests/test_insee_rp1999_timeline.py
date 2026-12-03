"""France, population census 1999 by region (INSEE) for the first step of the timeline (QUESTIONS.md Q125)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_insee_rp1999_timeline as fr  # noqa: E402
import validate  # noqa: E402

pytestmark = pytest.mark.skipif(not fr.have_raw(), reason="run download_insee_rp1999_timeline.py")


def _value(d, rid, variable, category):
    (v,) = d.loc[(d["region_id"] == rid) & (d["variable"] == variable) & (d["category"] == category), "value"]
    return v


def test_france_rp1999():
    df, labels = fr.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["year"]) == {1999} and (d["source_id"] == "france/insee_rp1999_timeline").all()
    assert set(d["variable"]) == {"citizenship_country", "country_of_birth"}
    regions = d.groupby("level")["region_id"].nunique()
    assert regions["NUTS0"] == 1 and regions["NUTS2"] == 22          # metropolitan France and its 22 regions
    totals = d.groupby(["variable", "level"])["value"].sum()
    assert (totals == 58513700).all()                                 # metropolitan France, 8 March 1999
    assert _value(d, "FR", "citizenship_country", "Français de naissance") == 52898680
    assert _value(d, "FR", "citizenship_country", "Portugais") == 555383
    assert _value(d, "FR", "country_of_birth", "Nés en France") == 52649130
    assert _value(d, "FR", "country_of_birth", "Algérie") == 574208
    assert _value(d, "FR10", "citizenship_country", "Algériens") == 189235       # Île-de-France
    assert _value(d, "FRB0", "country_of_birth", "Portugal") == 31147            # "Centre" = Centre — Val de Loire
    assert _value(d, "FR", "citizenship_country", "Autres UE") == 1194135 - 1160787   # Total UE - the seven listed
    assert not {c for c in d["category"] if c.startswith("Total")}
    assert not d["region_id"].str.startswith("FRY").any()            # no overseas departments in the publication
    assert labels["citizenship_country"]["Zaïrois"] == "Democratic Republic of the Congo"
    assert all(c in labels[v] for v, c in zip(d["variable"], d["category"]))
