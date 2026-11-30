"""Total population of the regions (Phase 0c F2): Eurostat download parsing and the dev GeoJSON join."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_dev_geojson as bdg  # noqa: E402
import download_eurostat_population as dep  # noqa: E402
import schema  # noqa: E402


def _stat(values: dict[tuple[str, str], int]) -> dict:
    geos = sorted({g for g, _ in values})
    times = sorted({t for _, t in values})
    gi = {g: i for i, g in enumerate(geos)}
    ti = {t: i for i, t in enumerate(times)}
    one = {"category": {"index": {"X": 0}}}
    return {
        "id": ["freq", "unit", "sex", "age", "geo", "time"],
        "size": [1, 1, 1, 1, len(geos), len(times)],
        "dimension": {"freq": one, "unit": one, "sex": one, "age": one,
                      "geo": {"category": {"index": gi}}, "time": {"category": {"index": ti}}},
        "value": {str(gi[g] * len(times) + ti[t]): v for (g, t), v in values.items()},
    }


def test_parse_keeps_latest_year_per_catalogue_region():
    stat = _stat({("ES300", "2024"): 10, ("ES300", "2025"): 11, ("ES30", "2025"): 20, ("ES3", "2025"): 30,
                  ("ES", "2025"): 40, ("EU27_2020", "2025"): 99, ("ESZZZ", "2025"): 1, ("FR101", "2024"): 5})
    df = dep.parse(stat, {"ES300", "ES30", "ES", "FR101", "ES3"})
    got = {r.region_id: (r.level, r.year, r.population) for r in df.itertuples()}
    # NUTS 1 (ES3), aggregates and codes outside the catalogue are dropped; each region keeps its latest year.
    assert got == {"ES": ("NUTS0", 2025, 40), "ES30": ("NUTS2", 2025, 20), "ES300": ("NUTS3", 2025, 11),
                   "FR101": ("NUTS3", 2024, 5)}
    assert set(df["boundary_version"]) == {"NUTS2024"}


def test_attach_population_needs_the_same_boundary_version():
    feats = [{"properties": {"region_id": "ES300", "boundary_version": "NUTS2024"}},
             {"properties": {"region_id": "ES300", "boundary_version": "NUTS2021"}},
             {"properties": {"region_id": "06037"}}]
    pop = {("NUTS2024", "ES300"): [7113886, 2025, "europa/eurostat_demo_r_pjanaggr3"]}
    assert bdg.attach_population(feats, pop) == 1
    assert feats[0]["properties"]["population"] == [7113886, 2025, "europa/eurostat_demo_r_pjanaggr3"]
    # A total of another classification is never carried over, even under the same code.
    assert "population" not in feats[1]["properties"] and "population" not in feats[2]["properties"]


def test_derived_units_get_the_sum_of_their_components(tmp_path):
    feats = [{"type": "Feature", "geometry": None, "properties": {"region_id": "DEAZR-DE731-DE734", "components": ["DE731", "DE734"]}},
             {"type": "Feature", "geometry": None, "properties": {"region_id": "DEAZR-DE402-DE40G", "components": ["DE402", "DE40G"]}},
             {"type": "Feature", "geometry": None, "properties": {"region_id": "DEAZR-DEC01-DEC02", "components": ["DEC01", "DEC02"]}}]
    (tmp_path / "DEAZR2025.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    src = "deutschland/destatis_gv_population"
    pop = {("NUTS2024", "DE731"): [196799, 2025, src], ("NUTS2024", "DE734"): [230063, 2025, src],
           ("NUTS2024", "DE402"): [95140, 2025, src], ("NUTS2024", "DE40G"): [1, 2024, src],  # mixed years: none
           ("NUTS2024", "DEC01"): [331994, 2025, src]}  # a component without population: none
    out = bdg.add_derived_sums(pop, tmp_path)
    assert out[("DEAZR2025", "DEAZR-DE731-DE734")] == [426862, 2025, src, "sum"]
    assert ("DEAZR2025", "DEAZR-DE402-DE40G") not in out and ("DEAZR2025", "DEAZR-DEC01-DEC02") not in out


def test_every_german_azr_unit_has_a_population():
    """Regression (user correction 2026-11-30): a foreign-only source needs the total population of every region."""
    pop = bdg.load_population()
    derived = pd.read_csv(schema.BOUNDARIES_DIR / "DEAZR2025.regions.csv", dtype=str)
    missing = [r for r in derived["region_id"] if ("DEAZR2025", r) not in pop]
    assert not missing, missing


def test_processed_population_tables():
    folder = schema.PROCESSED_DIR / "population"
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    known = set(zip(cat["boundary_version"], cat["region_id"]))
    for f in folder.glob("*.csv"):
        df = pd.read_csv(f, dtype={"region_id": str})
        assert list(df.columns) == dep.POP_COLUMNS
        assert not df.duplicated(["boundary_version", "region_id"]).any()
        assert (df["population"] >= 0).all()
        for sid in set(df["source_id"]):
            assert (schema.RAW_DIR / sid / "SOURCE.md").exists(), sid
        if f.name.startswith("europa_eurostat"):
            assert set(zip(df["boundary_version"], df["region_id"])) <= known


def test_national_population_files_win_over_eurostat(tmp_path):
    cols = ",".join(dep.POP_COLUMNS)
    (tmp_path / "europa_eurostat_x.csv").write_text(f"{cols}\nDE,NUTS0,NUTS2024,2025,100,e\nFR,NUTS0,NUTS2024,2025,50,e\n")
    (tmp_path / "deutschland_x.csv").write_text(f"{cols}\nDE,NUTS0,NUTS2024,2025,90,d\n")
    pop = bdg.load_population(tmp_path)
    assert pop[("NUTS2024", "DE")] == [90, 2025, "d"] and pop[("NUTS2024", "FR")] == [50, 2025, "e"]
    (tmp_path / "deutschland_y.csv").write_text(f"{cols}\nDE,NUTS0,NUTS2024,2025,80,d\n")
    try:
        bdg.load_population(tmp_path)
    except SystemExit:
        pass
    else:
        raise AssertionError("two national files for one region must fail")


def test_destatis_population_adds_up():
    f = schema.PROCESSED_DIR / "population" / "deutschland_destatis_gv.csv"
    if not f.exists():
        return
    df = pd.read_csv(f, dtype={"region_id": str})
    n = df.groupby("level").size().to_dict()
    assert {k: v for k, v in n.items() if k != "LAU"} == {"NUTS0": 1, "NUTS2": 38, "NUTS3": 400}
    de = df.loc[df["level"] == "NUTS0", "population"].iat[0]
    assert df.loc[df["level"] == "NUTS3", "population"].sum() == de == df.loc[df["level"] == "NUTS2", "population"].sum()
    lau = df[df["level"] == "LAU"]
    assert lau["boundary_version"].eq("LAU2024").all() and lau["region_id"].str.fullmatch(r"DE_\d{8}").all()
    assert len(lau) > 10_500 and lau["population"].sum() <= de


def test_destatis_municipalities_with_changed_area_get_no_population():
    import download_destatis_population as ddp
    new = pd.DataFrame({"ags": ["01001000", "01002000", "01003000"], "population": [100, 200, 300],
                        "area": [10.0, 20.0, 30.0]})
    old = pd.DataFrame({"ags": ["01001000", "01002000"], "population": [90, 150], "area": [10.05, 15.0]})
    rows, notes = ddp.lau_rows(2025, new, old, {"DE_01001000", "DE_01002000", "DE_01003000"})
    # Population change alone is not a territorial change (the reference edition has another census basis).
    assert rows["region_id"].tolist() == ["DE_01001000"] and rows["population"].tolist() == [100]
    assert len(notes) == 2


def test_same_boundary_copies_nuts2024_population_to_nuts2021(tmp_path):
    """Q59 = A: only codes listed as the same territory, marked with their source version, never overriding."""
    same = tmp_path / "same.csv"
    same.write_text("level,region_id,overlap\nNUTS2,DE11,0.9987\nNUTS2,FR10,0.9993\n", encoding="utf-8")
    pop = {("NUTS2024", "DE11"): [4_200_000, 2025, "x"], ("NUTS2024", "DEG0"): [2_100_000, 2025, "x"],
           ("NUTS2024", "FR10"): [12_000_000, 2025, "x"], ("NUTS2021", "FR10"): [11_000_000, 2021, "y"]}
    out = bdg.add_same_boundary(pop, same)
    assert out[("NUTS2021", "DE11")] == [4_200_000, 2025, "x", "NUTS2024"]
    assert ("NUTS2021", "DEG0") not in out
    assert out[("NUTS2021", "FR10")] == [11_000_000, 2021, "y"]


def test_same_boundary_list_follows_eurostat_changes():
    import nuts_same_boundary as nsb
    if not nsb.CHANGES.is_file():
        return
    codes = nsb.unchanged_codes()
    assert {"DE11", "DE111", "DEG0", "FR10"} <= codes
    assert not {"DEG04", "NL33", "ITH5", "AT224", "LV003"} & codes
