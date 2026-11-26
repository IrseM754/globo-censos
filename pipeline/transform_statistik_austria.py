"""Austria, Statistik Austria population by citizenship and by country of birth on 1 January -> common format.

Reads   data/raw/osterreich/statistik_austria_bevstand/Bev_Staatsangeh_Geburtsland_Gebietseinheiten_<year>.ods
        (download_statistik_austria.py)
Writes  data/processed/osterreich_statistik_austria.parquet and the .labels_en.json sidecar

Newest official figures (QUESTIONS.md Q58), from the population register statistics (Statistik des
Bevölkerungsstandes, ZMR): the whole population, not only foreigners. Two variables, never merged with the Eurostat
2021 census hub (build_dev_geojson.py gives them the "__national" keys): citizenship_country (sheet
"Staatsangehörigkeit") and country_of_birth (sheet "Geburtsland").

Categories: Statistik Austria publishes groups of countries with selected single countries inside them ("darunter:
Deutschland" inside "EU-Staaten vor 2004 (13)"...). Every published leaf is kept with its published name (line
breaks of the layout joined); a group with single countries inside it becomes "<group> without <those countries>"
= the group total minus its listed countries, two figures of the same table (never estimated). The categories are
an exact partition of the published total, which is checked for every region.

Levels: Austria (NUTS 0), the Bundesländer (NUTS 2), the NUTS 3 regions and the municipalities (LAU 2024 codes
AT_<Gemeindekennziffer>; Vienna is one municipality, 90001). The NUTS 1 groups and the political districts are not
drawn (no NUTS 1 mode; no district geometry). Municipalities merged after LAU 2024 (Fürstenfeld + Söchau =
Fürstenfeld 62280 in the 2026 table) go to the derived boundary ATMERGE2026 (transform_boundaries_austria_mergers.py,
criterion of QUESTIONS.md Q26.1/Q27 = A); their LAU 2024 components get 'no data'. Every other region of the NUTS 2024 and LAU 2024 catalogues gets an
explicit 'no data' row, as do Austrian municipalities of LAU 2024 that the table does not list (none expected).

English names: the countries as Eurostat names them (CITIZEN code list, as in the Germany transform) and the
groups translated word for word from the published German headings.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "osterreich/statistik_austria_bevstand"
RAW = schema.RAW_DIR / "osterreich" / "statistik_austria_bevstand"
OUT = schema.PROCESSED_DIR / "osterreich_statistik_austria.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "osterreich_statistik_austria.labels_en.json"
LAYER = "culture"
DERIVED_VERSION = "ATMERGE2026"   # transform_boundaries_austria_mergers.py
SHEETS = {"citizenship_country": "Staatsangehörigkeit", "country_of_birth": "Geburtsland"}

# Published column headings (0-based column of the sheet -> heading, line breaks joined). Checked against the file
# after removing spaces and hyphens, so a changed layout stops the transform instead of shifting the columns.
TOTAL, AUSTRIA = 2, 3
HEADINGS = {
    2: "Bevölkerung zusammen", 3: "Österreich", 4: "Nicht-Österreich",
    8: "EU-Staaten vor 2004 (13)", 9: "darunter: Deutschland",
    10: "EU-Beitrittsstaaten ab 2004 (13)", 11: "darunter: Kroatien", 12: "darunter: Rumänien",
    13: "darunter: Ungarn", 14: {"citizenship_country": "EFTA-Staaten, assoziierte Kleinstaaten, UK",
                                 "country_of_birth": "EFTA-Staaten, assoziierte Kleinstaaten, UK, sonstige1"},
    15: {"citizenship_country": "Drittstaatsangehörige", "country_of_birth": "Drittländer"},
    16: "Europa (inkl. Türkei)", 17: "darunter: Bosnien und Herzegowina", 18: "darunter: Serbien",
    19: "darunter: Türkei", 20: "darunter: Ukraine", 21: "Afrika", 22: "Amerika", 23: "Nordamerika",
    24: "Lateinamerika", 25: "Asien (ohne Türkei und Zypern)", 26: "darunter: Syrien", 27: "Ozeanien",
    28: {"citizenship_country": "unbekannt, ungeklärt, staatenlos", "country_of_birth": "unbekannt"},
}
# Published leaves: column -> (category as published, English).
LEAVES = {
    3: ("Österreich", "Austria"), 9: ("Deutschland", "Germany"), 11: ("Kroatien", "Croatia"),
    12: ("Rumänien", "Romania"), 13: ("Ungarn", "Hungary"),
    17: ("Bosnien und Herzegowina", "Bosnia and Herzegovina"), 18: ("Serbien", "Serbia"),
    19: ("Türkei", "Türkiye"), 20: ("Ukraine", "Ukraine"), 21: ("Afrika", "Africa"),
    23: ("Nordamerika", "North America"), 24: ("Lateinamerika", "Latin America"), 26: ("Syrien", "Syria"),
    27: ("Ozeanien", "Oceania"),
}
LEAVES_BY_VAR = {
    "citizenship_country": {
        14: ("EFTA-Staaten, assoziierte Kleinstaaten, UK", "EFTA states, associated small states, UK"),
        28: ("unbekannt, ungeklärt, staatenlos", "Unknown, unclear, stateless"),
    },
    "country_of_birth": {
        # footnote 1 of the sheet: "Inkl. den von EU-Ländern abhängigen Gebieten in Europa."
        14: ("EFTA-Staaten, assoziierte Kleinstaaten, UK, sonstige (inkl. der von EU-Ländern abhängigen Gebiete in "
             "Europa)", "EFTA states, associated small states, UK, other (incl. territories in Europe dependent on "
             "EU countries)"),
        28: ("unbekannt", "Unknown"),
    },
}
# Groups with single countries inside: group column -> (columns listed inside it, category, English).
RESTS = {
    8: ((9,), "EU-Staaten vor 2004 (13) ohne Deutschland", "EU states before 2004 (13) excluding Germany"),
    10: ((11, 12, 13), "EU-Beitrittsstaaten ab 2004 (13) ohne Kroatien, Rumänien, Ungarn",
         "EU accession states from 2004 (13) excluding Croatia, Romania, Hungary"),
    16: ((17, 18, 19, 20), "Europa (inkl. Türkei, ohne EU/EFTA/UK) ohne Bosnien und Herzegowina, Serbien, Türkei, "
         "Ukraine", "Europe (incl. Türkiye, outside the EU/EFTA/UK) excluding Bosnia and Herzegovina, Serbia, "
         "Türkiye, Ukraine"),
    25: ((26,), "Asien (ohne Türkei und Zypern) ohne Syrien", "Asia (excluding Türkiye and Cyprus) excluding Syria"),
}


def _norm(s: str) -> str:
    return re.sub(r"[\s\-]", "", str(s))


def workbook() -> tuple[Path, int]:
    files = sorted(RAW.glob("Bev_Staatsangeh_Geburtsland_Gebietseinheiten_*.ods"))
    if not files:
        raise FileNotFoundError(f"no workbook in {RAW}: run download_statistik_austria.py")
    f = files[-1]
    return f, int(f.stem.rsplit("_", 1)[1])


def check_headings(df: pd.DataFrame, var: str) -> None:
    head = df.iloc[1:5]
    for col, expected in HEADINGS.items():
        exp = expected[var] if isinstance(expected, dict) else expected
        got = " ".join(str(v) for v in head[col] if pd.notna(v) and str(v) not in ("zusammen", "abs.", "in %"))
        if _norm(got) != _norm(exp):
            raise ValueError(f"{var}: column {col} heading {got!r}, expected {exp!r}")


def partition(row: pd.Series, var: str) -> dict[str, float]:
    """Published row -> {category: count}, an exact partition of the published total."""
    v = {c: float(row[c]) for c in range(2, 29) if c != 5}
    out = {LEAVES[c][0]: v[c] for c in LEAVES}
    out.update({name: v[c] for c, (name, _) in LEAVES_BY_VAR[var].items()})
    for group, (inside, name, _) in RESTS.items():
        rest = v[group] - sum(v[c] for c in inside)
        if rest < 0:
            raise ValueError(f"{var}: listed countries exceed group {group} in {row[0]}")
        out[name] = rest
    if abs(sum(out.values()) - v[TOTAL]) > 0.5:
        raise ValueError(f"{var}: categories ({sum(out.values())}) != total ({v[TOTAL]}) in {row[0]} {row[1]}")
    if abs(v[AUSTRIA] + v[4] - v[TOTAL]) > 0.5:
        raise ValueError(f"{var}: Austria + non-Austria != total in {row[0]}")
    return out


def labels_en(var: str) -> dict[str, str]:
    lab = {o: e for o, e in LEAVES.values()}
    lab.update({o: e for o, e in LEAVES_BY_VAR[var].values()})
    lab.update({o: e for _, o, e in RESTS.values()})
    return lab


def transform() -> tuple[pd.DataFrame, dict]:
    path, year = workbook()
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv", f"{DERIVED_VERSION}.regions.csv")
                     if (schema.BOUNDARIES_DIR / f).is_file()])
    derived = set(cat.loc[cat["boundary_version"] == DERIVED_VERSION, "region_id"])
    rows, labels = [], {}
    for var, sheet in SHEETS.items():
        df = pd.read_excel(path, sheet_name=sheet, header=None, engine="odf")
        check_headings(df, var)
        code = df[0].astype(str).str.strip()
        data = df[code.str.fullmatch(r"AT\d{0,3}|\d{5}")].copy()
        data[0] = data[0].astype(str).str.strip()
        series: dict[tuple[str, str], dict[str, dict[str, float]]] = {}
        for _, r in data.iterrows():
            c = r[0]
            if c.startswith("AT"):
                level = {2: "NUTS0", 4: "NUTS2", 5: "NUTS3"}.get(len(c))
                if level is None:          # NUTS 1 groups of Bundesländer: not drawn
                    continue
                key, rid = (level, "NUTS2024"), c
            else:
                rid = f"AT_{c}"
                key = ("LAU", DERIVED_VERSION if rid in derived else "LAU2024")
            series.setdefault(key, {})[rid] = partition(r, var)
        for (level, bv), regions in series.items():
            known = set(cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"])
            unknown = set(regions) - known
            if unknown:
                raise ValueError(f"{var}: {level} codes not in {bv}: {sorted(unknown)[:10]}")
            if level == "NUTS2" and len(regions) != 9 or level == "NUTS3" and len(regions) != 35:
                raise ValueError(f"{var}: {len(regions)} {level} regions")
            for rid, counts in regions.items():
                tot = sum(counts.values())
                for name, value in counts.items():
                    if value > 0:
                        rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                                         variable=var, category=name, value=value, share=value / tot,
                                         source_id=SOURCE_ID))
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=var,
                          category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                     for rid in sorted(known - set(regions))]
        labels[var] = labels_en(var)
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict(),
          "; categories", d["category"].nunique())
    at_lau = d[(d["level"] == "LAU")]["region_id"].nunique()
    print("Austrian municipalities with data:", at_lau)
    return 0


if __name__ == "__main__":
    sys.exit(main())
