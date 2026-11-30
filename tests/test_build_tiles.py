import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_tiles as bt  # noqa: E402
import schema  # noqa: E402


def row(region, cat, value, share, year=2022, var="ethnic_origin"):
    return dict(region_id=region, level="county", boundary_version="T", year=year,
                layer="culture", variable=var, category=cat, value=value, share=share,
                source_id="us/acs")


def test_full_breakdown_sorted_and_latest_year():
    df = pd.DataFrame([row("1", "A", 30, 0.3), row("1", "B", 70, 0.7),
                       row("1", "OLD", 100, 1.0, year=2010)])
    p = bt.mode_properties(df)["1"]["culture__ethnic_origin"]
    assert p["year"] == 2022
    assert [c[0] for c in p["cats"]] == ["B", "A"]
    assert [h["year"] for h in p["history"]] == [2010]            # older years kept for the timeline (Q84)
    assert p["history"][0]["cats"][0][0] == "OLD"


def test_latest_year_with_data_wins_over_newer_no_data():
    df = pd.DataFrame([row("1", "A", 1, 1.0, year=2021), row("1", schema.NO_DATA_CATEGORY, None, None, year=2026)])
    p = bt.mode_properties(df)["1"]["culture__ethnic_origin"]
    assert p["year"] == 2021 and "history" not in p


def test_nodata_and_geojson_join():
    nd = row("2", schema.NO_DATA_CATEGORY, None, None)
    df = pd.DataFrame([row("1", "A", 1, 1.0), nd])
    geom = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": None, "properties": {"region_id": "1"}},
        {"type": "Feature", "geometry": None, "properties": {"region_id": "2"}},
        {"type": "Feature", "geometry": None, "properties": {"region_id": "3"}}]}
    out = bt.build_geojson(geom, df)["features"]
    k = "culture__ethnic_origin"
    assert json.loads(out[0]["properties"][k])["cats"][0][0] == "A"
    assert json.loads(out[1]["properties"][k])["nodata"] is True
    assert k not in out[2]["properties"]


def test_region_names_propagate():
    props = dict(region_id="1", name="Bayern", name_en="Bavaria")
    geom = dict(type="FeatureCollection",
                features=[dict(type="Feature", geometry=None, properties=props)])
    out = bt.build_geojson(geom, pd.DataFrame([row("1", "A", 1, 1.0)]))["features"][0]
    assert out["properties"]["name"] == "Bayern"
    assert out["properties"]["name_en"] == "Bavaria"
