"""Czech results of the census of 3 March 1991 (ČSÚ source-work tables; download_czso_czechia_census1991_timeline.py)
-> common format: what Czechia shows at the first position of the timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/cesko/czso_census1991_timeline/tab06.xls, tab07.xls, tab08_1.xls, tab09.xls, tab81.xls, tab84_1.xls
Writes  <out-dir>/cesko_czso_census1991_timeline.csv and the .labels_en.json sidecar

Czech Republic (NUTS0 CZ), from the national tables, block of both sexes:
  Tab. 7   row "celkem" of "OBYVATELSTVO ÚHRNEM": 19 nationalities + "nezjištěná"     -> culture/ethnicity
  Tab. 7   rows "Státní občanství ČR", "Státní občanství SR", "Cizí státní příslušnost a bez stát. příslušnosti"
           (label on two lines), column "Obyvatelstvo celkem"                           -> culture/citizenship
  Tab. 6   rows "C" (both sexes) of each mother tongue, column "Obyvatelstvo celkem"    -> language/mother_tongue
  Tab. 9   block "OBYVATELSTVO ÚHRNEM", column "Obyvatelstvo celkem": 24 rows           -> religion/religion
  Tab. 8/1 block "OBYVATELSTVO ÚHRNEM": "Narození v ČR celkem", "Narození v SR celkem", "Narození v cizině",
           "Místo narození nezjištěno" (the "z toho" rows under the first are not categories)
                                                                                        -> culture/country_of_birth
           (the census asked for the mother's place of permanent residence at the time of the birth; ČSÚ labels the
           rows "born in ...")
Prague (row "Hl. m. Praha" of the okres tables; the capital has had the same boundary since 1974, and it is both the
kraj CZ010 and the NUTS 2 region CZ01, as in transform_czso_czechia_census2001_timeline.py):
  Tab. 84/1  12 groups (shorter list than Tab. 7, with "česko-slovens." and "ostatní a nezj.") -> culture/ethnicity
  Tab. 81    6 groups                                                                           -> religion/religion
The row "ČR celkem" of both okres tables is checked against the national tables (same population; same counts for
the nationalities both list). The other 75 okresy of 1991 are not used: the kraje of 2000 are not published for 1991
and many municipalities have changed okres since, so every other region stays 'no data' (nothing is summed).

Every partition must add up exactly to the published population (10 302 215 for the country in every table).
"-" = zero. `category` = the Czech label as published (line breaks and hyphenation of the okres table headers
joined: "němec-\\nká" -> "německá"). ČSÚ publishes no English edition of these tables: English labels are those of
the 2001 census source for the same wording, otherwise the plain translations in ENGLISH.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "cesko/czso_census1991_timeline"
STEM = "cesko_czso_census1991_timeline"
RAW = schema.RAW_DIR / "cesko" / "czso_census1991_timeline"
YEAR = 1991
BV = "NUTS2024"
TITLES = {
    "tab06": "Tab. 6. Obyvatelstvo podle národnosti, podle mateřského jazyka a podle pohlaví",
    "tab07": "Tab. 7. Obyvatelstvo podle národnosti a pohlaví, pětiletých věkových skupin a státní příslušnosti",
    "tab08_1": "Tab. 8/1. Obyvatelstvo podle pohlaví, věkových skupin a podle místa trvalého bydliště matky v době "
               "narození",
    "tab09": "Tab. 9. Obyvatelstvo podle náboženského vyznání, pětiletých věkových skupin a podle pohlaví",
    "tab81": "Tab. 81. Obyvatelstvo podle náboženského vyznání",
    "tab84_1": "Tab. 84/1. Obyvatelstvo podle národnosti",
}
BOTH = "OBYVATELSTVO ÚHRNEM"
PRAGUE, COUNTRY_ROW = "Hl. m. Praha", "ČR celkem"
PRAGUE_UNITS = (("CZ010", "NUTS3"), ("CZ01", "NUTS2"))
BIRTH_ROWS = ("Narození v ČR celkem", "Narození v SR celkem", "Narození v cizině", "Místo narození nezjištěno")
CITIZENSHIP_ROWS = ("Státní občanství ČR", "Státní občanství SR", "Cizí státní příslušnost a bez stát. příslušnosti")
ENGLISH = {
    "ethnicity": {
        "česká": "Czech", "slovenská": "Slovak", "moravská": "Moravian", "slezská": "Silesian",
        "maďarská": "Hungarian", "romská": "Roma", "polská": "Polish", "německá": "German", "rusínská": "Ruthenian",
        "ukrajinská": "Ukrainian", "ruská": "Russian", "židovská": "Jewish", "řecká": "Greek",
        "bulharská": "Bulgarian", "rumunská": "Romanian", "rakouská": "Austrian", "vietnamská": "Vietnamese",
        "ostatní": "Other", "nezjištěná": "Not identified", "česko-slovens.": "Czechoslovak",
        "ostatní a nezj.": "Other and not identified"},
    "citizenship": {
        "Státní občanství ČR": "Citizenship of the Czech Republic",
        "Státní občanství SR": "Citizenship of the Slovak Republic",
        "Cizí státní příslušnost a bez stát. příslušnosti": "Foreign citizenship and stateless"},
    "mother_tongue": {
        "český": "Czech", "slovenský": "Slovak", "maďarský": "Hungarian", "romský": "Romani", "polský": "Polish",
        "německý": "German", "ostatní a nezj.": "Other and not identified"},
    "religion": {
        "bez vyznání": "Nondenominational", "římskokatolická": "Roman Catholic", "starokatolická": "Old Catholic",
        "řeckokatolická": "Greek Catholic", "pravoslavná": "Orthodox",
        "československá husitská": "Czechoslovak Hussite", "českobratrská evangelická": "Evangelical of Czech Brethren",
        "slezská evangelická": "Silesian Evangelical", "slovenská evangelická": "Slovak Evangelical",
        "reformovaná křesťanská v SR": "Reformed Christian in the Slovak Republic",
        "apoštolská v ČR a v SR": "Apostolic in the Czech and Slovak Republics", "novoapoštolská": "New Apostolic",
        "evangelická metodistická": "Evangelical Methodist", "bratrská jednota baptistů": "Baptist Union of Brethren",
        "církev bratrská": "Church of Brethren", "jednota bratrská": "Unity of Brethren (Moravian Church)",
        "církev advent. sedmého dne": "Seventh-Day Adventist Church",
        "nábož. společnost čs. unitářů": "Religious Society of Czechoslovak Unitarians",
        "křesťanské sbory v ČR": "Christian Congregations in the Czech Republic",
        "ostatní křesťanské církve": "Other Christian churches", "svědkové Jehovovi": "Jehovah's Witnesses",
        "židovské náboženské obce": "Jewish religious communities",
        "ost. církve a nábož. společnosti": "Other churches and religious societies", "nezjištěno": "Not identified",
        "římskokatolické": "Roman Catholic", "českoslov. husitské": "Czechoslovak Hussite",
        "evangel. církve": "Evangelical churches", "ostatní": "Other", "nezj.": "Not identified"},
    "country_of_birth": {
        "Narození v ČR celkem": "Born in the Czech Republic", "Narození v SR celkem": "Born in the Slovak Republic",
        "Narození v cizině": "Born abroad", "Místo narození nezjištěno": "Place of birth not identified"},
}


def have_raw() -> bool:
    return all((RAW / f"{t}.xls").exists() for t in TITLES)


def text(v) -> str:
    return re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else ""


def header(v) -> str:
    """Column header of the okres tables: hyphenated line breaks joined, except the real hyphen of 'česko-slovens.'."""
    s = v if isinstance(v, str) else ""
    s = s.replace("česko-\n", "česko-").replace("-\n", "").replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip()


def count(v) -> int:
    if isinstance(v, str) and v.strip() == "-":
        return 0
    if isinstance(v, (int, float)) and not isinstance(v, bool) and not pd.isna(v) and v == int(v) and v >= 0:
        return int(v)
    raise ValueError(f"unexpected cell {v!r}")


def load(table: str) -> pd.DataFrame:
    d = pd.read_excel(RAW / f"{table}.xls", sheet_name=0, header=None, dtype=object)
    if text(d.iat[0, 0]) != TITLES[table]:
        raise ValueError(f"{table}: title {d.iat[0, 0]!r}")
    return d


def block(d: pd.DataFrame, table: str) -> pd.DataFrame:
    """Rows after the header row of the block of both sexes (the header may sit in column 0 or 1)."""
    starts = [i for i in range(len(d)) if any(text(d.iat[i, c]).startswith(BOTH) for c in (0, 1))]
    if len(starts) != 1:
        raise ValueError(f"{table}: block {BOTH!r} found {len(starts)} times")
    return d.iloc[starts[0] + 1:]


def nationality() -> tuple[int, dict[str, int], dict[str, int]]:
    """Tab. 7: (population, {nationality: persons}, {citizenship group: persons})."""
    d = load("tab07")
    names = [text(v) for v in d.iloc[3, 2:]]
    b = block(d, "tab07")
    labels = [text(v) for v in b.iloc[:, 0]]
    row = b.iloc[labels.index("celkem")]
    total = count(row[1])
    nat = dict(zip(names, (count(v) for v in row[2:])))
    if len(nat) != len(names) or "" in nat:
        raise ValueError(f"tab07: nationality header {names}")
    cit = {}
    i = 0
    while i < len(labels):
        lab = labels[i]
        if lab.startswith("Státní občanství"):
            cit[lab] = count(b.iat[i, 1])
        elif lab.startswith("Cizí státní příslušnost"):        # label continued on the next row, which has the number
            cit[f"{lab} {labels[i + 1]}"] = count(b.iat[i + 1, 1])
            i += 1
        i += 1
    if tuple(cit) != CITIZENSHIP_ROWS:
        raise ValueError(f"tab07: citizenship rows {list(cit)}")
    return total, nat, cit


def mother_tongue() -> tuple[int, dict[str, int]]:
    """Tab. 6: rows M / Ž / C per mother tongue; the label is on the M row. ('úhrn' = total.)"""
    d = load("tab06")
    out, name, total = {}, None, None
    for lab, sex, v in zip(d.iloc[5:, 0], d.iloc[5:, 1], d.iloc[5:, 2]):
        if text(lab):
            name = text(lab)
        if text(sex) != "C":
            continue
        if name is None:
            raise ValueError("tab06: row without a label")
        if name == "úhrn":
            total = count(v)
        else:
            out[name] = count(v)
        name = None
    if total is None:
        raise ValueError("tab06: no total")
    return total, out


def religion() -> tuple[int, dict[str, int]]:
    b = block(load("tab09"), "tab09")
    out, total = {}, None
    for lab, v in zip(b.iloc[:, 0], b.iloc[:, 1]):
        if text(lab) == "celkem":
            total = count(v)
            break
        if text(lab):
            out[text(lab)] = count(v)
    if total is None:
        raise ValueError("tab09: no total")
    return total, out


def birthplace() -> tuple[int, dict[str, int]]:
    b = block(load("tab08_1"), "tab08_1")
    rows = {text(lab): v for lab, v in zip(b.iloc[:, 0], b.iloc[:, 1]) if text(lab)}
    return count(rows["Obyvatelstvo celkem"]), {k: count(rows[k]) for k in BIRTH_ROWS}


def okres_table(table: str) -> tuple[list[str], dict[str, tuple[int, list[int]]]]:
    """(category headers, {row name: (population, values)}) for the rows 'Hl. m. Praha' and 'ČR celkem'."""
    d = load(table)
    names = [header(v) for v in d.iloc[3, 2:]]
    if "" in names:
        raise ValueError(f"{table}: header {names}")
    out = {}
    for _, r in d.iloc[5:].iterrows():
        if text(r[0]) in (PRAGUE, COUNTRY_ROW):
            out[text(r[0])] = (count(r[1]), [count(v) for v in r[2:]])
    if set(out) != {PRAGUE, COUNTRY_ROW}:
        raise ValueError(f"{table}: rows {list(out)}")
    return names, out


def transform() -> tuple[pd.DataFrame, dict]:
    parts = tl.Partitions(SOURCE_ID)
    population, nat, cit = nationality()
    tongue_total, tongue = mother_tongue()
    religion_total, rel = religion()
    birth_total, birth = birthplace()
    if not population == tongue_total == religion_total == birth_total:
        raise ValueError(f"national totals differ: {population}, {tongue_total}, {religion_total}, {birth_total}")
    national = {("culture", "ethnicity"): nat, ("culture", "citizenship"): cit,
                ("language", "mother_tongue"): tongue, ("religion", "religion"): rel,
                ("culture", "country_of_birth"): birth}
    for (layer, variable), values in national.items():
        parts.add("CZ", "NUTS0", BV, YEAR, layer, variable, population, values, where=variable)
    for table, layer, variable, reference in (("tab84_1", "culture", "ethnicity", nat),
                                              ("tab81", "religion", "religion", rel)):
        names, rows = okres_table(table)
        total, values = rows[COUNTRY_ROW]
        if total != population or sum(values) != population:
            raise ValueError(f"{table}: row {COUNTRY_ROW!r} does not match the national tables")
        for name, v in zip(names, values):                    # same count wherever both tables list the category
            if name in reference and reference[name] != v:
                raise ValueError(f"{table} {name}: {v} != {reference[name]} in the national table")
        total, values = rows[PRAGUE]
        for rid, level in PRAGUE_UNITS:
            parts.add(rid, level, BV, YEAR, layer, variable, total, dict(zip(names, values)), where=f"{table} Praha")
    df = parts.frame()
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    labels = {v: {c: ENGLISH[v].get(c, "") for c in sorted(set(g["category"]))} for v, g in data.groupby("variable")}
    return df, labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
