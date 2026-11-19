"""Czech census 2021 open data (ČSÚ CSVs) -> common format.

Files: see data/raw/cesko/czso_census2021/SOURCE.md.
  sldb2021_narodnost.csv -> culture/ethnicity        (nationality, národnost)
  sldb2021_jazyk1.csv    -> language/mother_tongue   (mother tongue)
  sldb2021_vira.csv      -> religion/religion        (religious belief)

Nationality is MULTIPLE-RESPONSE ("<X> celkem" = declared alone or with a second nationality) and the file
does not contain the persons who did not declare one (voluntary question). As for US ancestry, the Canadian
ethnic origin and Polish identity, `share` = count / sum of the published responses of the region (adds up to 1);
the panel note says so.

Mother tongue: the persons with one mother tongue by language, "Osoby se dvěma mateřskými jazyky" and
"Nezjištěno" partition the total exactly in the country, cohesion regions and kraje (checked). Municipalities only
list a selection of languages and not the persons with two mother tongues: the difference to the published total
is the explicit residual "Not published (other or two mother tongues)" (QUESTIONS.md Q16 = B; never paints).

Religion: exact partition in every territory (checked); categories as published.

`category` = Czech label as published (ČSÚ publishes no English labels in these files -> needs_review).

Geography (uzemi_cis):
  97  state            -> NUTS0 CZ
  99  cohesion region  -> NUTS2, by identical name (checked against the sum of its municipalities' totals)
  100 kraj             -> NUTS3, by identical name (same check)
  43  obec             -> LAU 2024 `CZ_<code>` (name checked)
Regions of those levels without data get 'no data' (validator coverage).

Writes data/processed/cesko_czso_census2021.parquet.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "cesko/czso_census2021"
RAW = schema.RAW_DIR / "cesko" / "czso_census2021"
OUT = schema.PROCESSED_DIR / "cesko_czso_census2021.parquet"
YEAR = 2021
INDICATOR = "3162"
RESIDUAL_LANGUAGE = "Not published (other or two mother tongues)"
# file, column prefix, layer, variable, kind
VARIABLES = [
    ("sldb2021_narodnost.csv", "narodnost", "culture", "ethnicity", "multi"),
    ("sldb2021_jazyk1.csv", "jazyk", "language", "mother_tongue", "residual"),
    ("sldb2021_vira.csv", "vira", "religion", "religion", "exact"),
]
LEVELS = {"97": "NUTS0", "99": "NUTS2", "100": "NUTS3", "43": "LAU"}
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}


def read(fname: str, prefix: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / fname, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if set(df["ukaz_kod"]) != {INDICATOR} or set(df["sldb_rok"]) != {str(YEAR)}:
        raise ValueError(f"{fname}: unexpected indicator/year")
    df = df[df["uzemi_cis"].isin(LEVELS)].copy()
    df["value"] = pd.to_numeric(df["hodnota"], errors="raise")
    if (df["value"] % 1 != 0).any() or (df["value"] < 0).any():
        raise ValueError(f"{fname}: non-integer or negative values")
    df["is_total"] = df[f"{prefix}_kod"] == ""
    df["category"] = df[f"{prefix}_txt"].str.strip()
    if df.duplicated(["uzemi_cis", "uzemi_kod", "category"]).any():
        raise ValueError(f"{fname}: duplicated category")
    return df


def targets(totals: pd.DataFrame) -> dict[tuple[str, str], tuple[str, str, str]]:
    """{(uzemi_cis, uzemi_kod): (region_id, level, boundary_version)} from the rows of the totals."""
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    lau_to_nuts3 = dict(zip(corr.iloc[:, 0], corr.iloc[:, 1]))
    lau_name = {r: n for bv, r, n in zip(reg["boundary_version"], reg["region_id"], reg["name"]) if bv == "LAU2024"}
    nuts = reg[(reg["boundary_version"] == "NUTS2024") & reg["region_id"].str.startswith("CZ")]
    nuts_by = {(lv, n): r for lv, n, r in zip(nuts["level"], nuts["name"], nuts["region_id"])}
    out, bad = {}, []
    sums: dict[str, int] = {}
    for cis, kod, txt, v in zip(totals["uzemi_cis"], totals["uzemi_kod"], totals["uzemi_txt"], totals["value"]):
        if cis == "43":
            rid = f"CZ_{kod}"
            if lau_name.get(rid) != txt:
                bad.append(f"obec {kod} {txt!r} != LAU {lau_name.get(rid)!r}")
                continue
            out[(cis, kod)] = (rid, "LAU", "LAU2024")
            n3 = lau_to_nuts3[rid]
            for n in (n3, n3[:4]):
                sums[n] = sums.get(n, 0) + int(v)
        elif cis == "97":
            out[(cis, kod)] = ("CZ", "NUTS0", "NUTS2024")
        else:
            lv = LEVELS[cis]
            if (lv, txt) not in nuts_by:
                bad.append(f"{lv} {kod} {txt!r}: no NUTS region with that name")
                continue
            out[(cis, kod)] = (nuts_by[(lv, txt)], lv, "NUTS2024")
    if bad:
        raise ValueError("unmatched territories:\n" + "\n".join(bad))
    tot = {out[(c, k)][0]: int(v) for c, k, v in zip(totals["uzemi_cis"], totals["uzemi_kod"], totals["value"])}
    for rid, (lv) in ((r, l) for r, l, _ in out.values() if l in ("NUTS2", "NUTS3")):
        if sums.get(rid) != tot[rid]:
            raise ValueError(f"{rid}: total {tot[rid]} != sum of its municipalities {sums.get(rid)}")
    if sum(v for r, v in tot.items() if r.startswith("CZ_")) != tot["CZ"]:
        raise ValueError("municipalities do not add up to the country")
    return out


def transform() -> pd.DataFrame:
    rows = []
    tg = None
    for fname, prefix, layer, variable, kind in VARIABLES:
        df = read(fname, prefix)
        totals = df[df["is_total"]]
        if tg is None:
            tg = targets(totals)
        if set(zip(totals["uzemi_cis"], totals["uzemi_kod"])) != set(tg):
            raise ValueError(f"{fname}: territories differ from the first file")
        tot = dict(zip(zip(totals["uzemi_cis"], totals["uzemi_kod"]), totals["value"]))
        items = df[~df["is_total"]]
        for key, g in items.groupby(["uzemi_cis", "uzemi_kod"]):
            rid, lvl, bv = tg[key]
            cats = dict(zip(g["category"], g["value"].astype(int)))
            t = int(tot[key])
            s = sum(cats.values())
            if kind == "exact" and s != t:
                raise ValueError(f"{variable} {rid}: partition {s} != total {t}")
            if kind == "residual":
                if s > t:
                    raise ValueError(f"{variable} {rid}: items {s} exceed total {t}")
                if lvl != "LAU" and s != t:
                    raise ValueError(f"{variable} {rid}: partition {s} != total {t} above municipality level")
                if s < t:
                    cats[RESIDUAL_LANGUAGE] = t - s
            if kind == "multi" and lvl != "LAU" and not s >= 0.5 * t:
                raise ValueError(f"{variable} {rid}: implausibly few responses {s} for {t}")
            denom = sum(cats.values())
            if denom <= 0:
                raise ValueError(f"{variable} {rid}: no published values")
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                          category=c, value=v, share=v / denom, source_id=SOURCE_ID)
                     for c, v in cats.items() if v]
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for _, _, layer, variable, _ in VARIABLES:
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    cz_lau = set(df.loc[(df["level"] == "LAU") & df["region_id"].str.startswith("CZ_"), "region_id"])
    print("CZ LAU without data:", sorted(cz_lau - set(d["region_id"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
