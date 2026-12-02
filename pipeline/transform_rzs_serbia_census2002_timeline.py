"""Serbian 2002 census (SORS census books; download_rzs_serbia_census2002_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/srbija/rzs_census2002_timeline/{G20024001,G20024003}.pdf and nstj_territories_2011.json
Writes  data/processed/srbija_rzs_census2002_timeline.csv and the .labels_en.json sidecar

  book 1 (G20024001) ethnicity, parts 1 and 2 of each table  -> culture/ethnicity
  book 3 (G20024003) table 1 religion                         -> religion/religion
  book 3 (G20024003) table 2 mother tongue                    -> language/mother_tongue
Country of birth and citizenship by area were not published for 2002 (book 8 "Миграциона обележја" classifies
migrants by previous residence, a different variable), so they are not produced.

Text is extracted with Xpdf `pdftotext -table -enc UTF-8` (xpdf-tools 4.x; Git for Windows ships it as
/mingw64/bin/pdftotext; poppler's pdftotext has no -table mode and is rejected). A data row is a name followed only
by whole numbers or "–"/"-" (no occurrence = 0); percentage rows (decimals) are ignored. Only the rows of the
Republic (РЕПУБЛИКА СРБИЈА), the City of Belgrade (Град Београд) and the 24 districts (… округ) are used; a row that
appears again (overview tables, repeated headers) must carry the same figures. `category` = the column label as
published (Serbian Cyrillic; words split by line-break hyphens joined; each label's header fragments are checked in
the table header). Every partition must add up exactly to the published total (book 1: part 1 + part 2), the districts
to the Republic, and the three tables must give the same total for each area.

Geography: the Republic without Kosovo and Metohija = NUTS0 RS; the City of Belgrade and the 24 districts of 2002 =
the 25 NUTS 2024 areas (NUTS3, NSTJ codes, DISTRICTS below); the four regions (NUTS2) are sums of their areas. Each
district is checked against the 2011 NSTJ territory tree: the municipalities listed under it in book 3 (city
municipalities of a "Град …" subtotal counted as that city) must be the top-level units of the area of the same code,
except units created later inside the same area (NEW_SINCE_2002: Surčin, split from Zemun in 2004), and must add up to
the district. The other NUTS 2024 regions of the same levels get 'no data' for 2002.
English labels: those of the 2011 timeline sidecar / 2022 census for the same wording, otherwise ENGLISH below
(translations of the published labels; SORS published these books in Serbian only).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "srbija/rzs_census2002_timeline"
RAW = schema.RAW_DIR / "srbija" / "rzs_census2002_timeline"
BOOK1, BOOK3, TREE = RAW / "G20024001.pdf", RAW / "G20024003.pdf", RAW / "nstj_territories_2011.json"
OUT = schema.PROCESSED_DIR / "srbija_rzs_census2002_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "srbija_rzs_census2002_timeline.labels_en.json"
YEAR = 2002
LEVELS = ("NUTS0", "NUTS2", "NUTS3")
REPUBLIC, BELGRADE = "РЕПУБЛИКА СРБИЈА", "Град Београд"
DISTRICTS = {   # 2002 district (as printed) -> NSTJ / NUTS 2024 area
    "Град Београд": "RS110", "Западно-бачки округ": "RS121", "Јужно-банатски округ": "RS122",
    "Јужно-бачки округ": "RS123", "Северно-банатски округ": "RS124", "Северно-бачки округ": "RS125",
    "Средње-банатски округ": "RS126", "Сремски округ": "RS127", "Златиборски округ": "RS211",
    "Колубарски округ": "RS212", "Мачвански округ": "RS213", "Моравички округ": "RS214", "Поморавски округ": "RS215",
    "Расински округ": "RS216", "Рашки округ": "RS217", "Шумадијски округ": "RS218", "Борски округ": "RS221",
    "Браничевски округ": "RS222", "Зајечарски округ": "RS223", "Јабланички округ": "RS224", "Нишавски округ": "RS225",
    "Пиротски округ": "RS226", "Подунавски округ": "RS227", "Пчињски округ": "RS228", "Топлички округ": "RS229",
}
NEW_SINCE_2002 = {"RS110": {"сурчин"}}
# (label as published, header fragments as printed in the table header)
ETHNICITY_1 = [("Срби", ("Срби",)), ("Црногорци", ("Црно-", "горци")), ("Југословени", ("Југо-", "слове-")),
               ("Албанци", ("Албан-",)), ("Бошњаци", ("Бош-", "њаци")), ("Бугари", ("Бугари",)),
               ("Буњевци", ("Буњ-", "евци")), ("Власи", ("Власи",)), ("Горанци", ("Горан-",)), ("Мађари", ("Мађа-",)),
               ("Македонци", ("Маке-", "донци")), ("Муслимани", ("Мусли-", "мани"))]
ETHNICITY_2 = [("Немци", ("Нем-",)), ("Роми", ("Роми",)), ("Румуни", ("Руму-",)), ("Руси", ("Руси",)),
               ("Русини", ("Руси-",)), ("Словаци", ("Сло-", "ваци")), ("Словенци", ("венци",)),
               ("Украјинци", ("Укра-", "јинци")), ("Хрвати", ("Хрва-",)), ("Чеси", ("Чеси",)), ("Остали", ("Оста-",)),
               ("Неизјашњени и неопредељени", ("Неизја-", "шњени", "и нео-", "преде-", "љени")),
               ("Регионална припадност", ("Регио-", "нална", "припа-", "дност")), ("Непознато", ("Непо-", "знато"))]
RELIGION = [("Исламска", ("Ислам-",)), ("Јудаистичка", ("Јуда-", "исти-")), ("Католичка", ("Като-", "личка")),
            ("Православна", ("Право-", "славна")), ("Протестантска", ("Проте-", "стант-")),
            ("Прооријенталних култова", ("Про-", "ори-", "јентал-", "них", "кул-", "това")),
            ("Припада вероисповести која није наведена", ("Припада", "веро-", "испове-", "сти која", "наведена")),
            ("Верник је, али не припада ниједној вероисповести", ("Верник", "је, али", "припада", "ниједној")),
            ("Неизјашњен", ("Неизја-", "шњен")), ("Није верник", ("Није", "верник")), ("Непознато", ("Непо-", "знато"))]
MOTHER_TONGUE = [("Српски", ("Српски",)), ("Албански", ("Албан-",)), ("Босански", ("Босан-",)),
                 ("Бугарски", ("Бугар-",)), ("Влашки", ("Вла-", "шки")), ("Мађарски", ("Мађар-",)),
                 ("Македонски", ("Маке-", "донски")), ("Ромски", ("Ром-",)), ("Румунски", ("Румун-",)),
                 ("Словачки", ("Сло-", "вачки")), ("Хрватски", ("Хрват-",)), ("Остали језици", ("Оста-", "језици")),
                 ("Није се изјаснио и непознато", ("Није", "изја-", "снио и", "непо-", "знато"))]
ENGLISH = {   # wordings not in the 2011/2022 tables (translations of the published labels)
    "ethnicity": {"Чеси": "Czechs", "Неизјашњени и неопредељени": "Undeclared and undecided",
                  "Регионална припадност": "Regional affiliation"},
    "religion": {"Прооријенталних култова": "Pro-oriental cults",
                 "Припада вероисповести која није наведена": "Belongs to a religion not listed",
                 "Верник је, али не припада ниједној вероисповести": "Believer, but does not belong to any religion",
                 "Неизјашњен": "Undeclared", "Није верник": "Not a believer"},
    "mother_tongue": {"Није се изјаснио и непознато": "Did not declare and unknown"},
}
ROW = re.compile(r"^\s*(\S.*?\S)\s+((?:(?:\d+|[–-])\s+)*(?:\d+|[–-]))\s*$")


def have_raw() -> bool:
    return BOOK1.exists() and BOOK3.exists() and TREE.exists()


def pdftext(pdf: Path) -> list[str]:
    exe = shutil.which("pdftotext") or r"C:\Program Files\Git\mingw64\bin\pdftotext.exe"
    probe = subprocess.run([exe, "-h"], capture_output=True, text=True)
    if "-table" not in (probe.stdout + probe.stderr):
        raise RuntimeError(f"{exe} has no -table mode: install xpdf-tools 4.x (not poppler)")
    res = subprocess.run([exe, "-table", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True)
    return unicodedata.normalize("NFC", res.stdout.decode("utf-8")).splitlines()


def spaced(s: str) -> str:
    return " ".join(s.split())


def parse_row(line: str) -> tuple[str, list[int]] | None:
    m = ROW.match(line)
    if not m or not re.search(r"[А-Яа-яЂ-џ]", m.group(1)):
        return None
    name = re.sub(r"\s*1\)$", "", spaced(m.group(1)))
    return name, [0 if t in "–-" else int(t) for t in m.group(2).split()]


def check_header(lines: list[str], labels: list[tuple[str, tuple[str, ...]]], what: str) -> None:
    text = "\n".join(lines)
    missing = [f for _, frags in labels for f in frags if f not in text]
    if missing:
        raise ValueError(f"{what}: header fragments not found {missing}")


def sections(lines: list[str], start: str, stop: str | None) -> list[str]:
    """Lines from the first line containing `start` to the first later one containing `stop`."""
    i = next(k for k, s in enumerate(lines) if start in spaced(s))
    j = next((k for k in range(i + 1, len(lines)) if stop and stop in spaced(lines[k])), len(lines))
    return lines[i:j]


def collect(lines: list[str], n: int, what: str, keep) -> dict[str, list[int]]:
    """{row name: [total, categories…]} for the rows with exactly n figures whose name passes `keep`."""
    out: dict[str, list[int]] = {}
    for line in lines:
        row = parse_row(line)
        if row is None or not keep(row[0]):
            continue
        name, vals = row
        if len(vals) != n:
            raise ValueError(f"{what}: {name}: {len(vals)} figures, expected {n}: {line.strip()!r}")
        if name in out and out[name] != vals:
            raise ValueError(f"{what}: {name} printed twice with different figures")
        out[name] = vals
    return out


def area_row(name: str) -> bool:
    return name == REPUBLIC or name in DISTRICTS


def ethnicity(lines: list[str]) -> dict[str, dict[str, int]]:
    """Book 1: part 1 (total + 12 groups) and part 2 (14 groups) of the area rows, joined and checked."""
    parts: dict[int, list[str]] = {1: [], 2: []}
    part = None
    for s in lines:
        m = re.match(r"^\s*Д[eе]o\s+([12])\s*$", s)
        if m:
            part = int(m.group(1))
        elif part:
            parts[part].append(s)
    first_table = sections(lines, "Дeo 1", REPUBLIC)
    check_header(first_table, ETHNICITY_1, "book 1 part 1")
    check_header(sections(lines, "Дeo 2", REPUBLIC), ETHNICITY_2, "book 1 part 2")
    p1 = collect(parts[1], 1 + len(ETHNICITY_1), "book 1 part 1", area_row)
    p2 = collect(parts[2], len(ETHNICITY_2), "book 1 part 2", area_row)
    out = {}
    for name in sorted(set(p1) | set(p2)):
        if name not in p1 or name not in p2:
            raise ValueError(f"book 1: {name} only in one part")
        total, *v1 = p1[name]
        values = v1 + p2[name]
        if sum(values) != total:
            raise ValueError(f"book 1 {name}: groups {sum(values)} vs total {total}")
        out[name] = {"total": total} | {c: v for (c, _), v in zip(ETHNICITY_1 + ETHNICITY_2, values)}
    return out


def book3(lines: list[str], title: str, stop: str, labels, what: str):
    """Book 3 table: ({area: {total, categories}}, [(row name, total) in order]) for every row with a full set."""
    block = sections(lines, title, stop)
    check_header(block[:40], labels, what)
    n = 1 + len(labels)
    rows = []
    for line in block:
        row = parse_row(line)
        if row and len(row[1]) == n and not any(ch.isdigit() for ch in row[0]):
            rows.append(row)
    out = {}
    for name, vals in rows:
        if not area_row(name):
            continue
        if name in out and out[name]["total"] != vals[0]:
            raise ValueError(f"{what}: {name} printed twice with different figures")
        if sum(vals[1:]) != vals[0]:
            raise ValueError(f"{what} {name}: categories {sum(vals[1:])} vs total {vals[0]}")
        out[name] = {"total": vals[0]} | {c: v for (c, _), v in zip(labels, vals[1:])}
    return out, [(name, vals[0]) for name, vals in rows]


def norm_unit(s: str) -> str:
    s = spaced(s).lower()
    s = re.sub(r"\s*\(.*\)$", "", s)
    s = re.sub(r"^град\s+|\s*-\s*град$|\s+на\s+млави$", "", s)
    return s


def check_districts(order: list[tuple[str, int]]) -> None:
    """Book 3 row order: each district row followed by its municipalities (a "Град …" row followed by its city
    municipalities counts as one unit). Compare with the 2011 NSTJ tree and check the sums."""
    nodes = json.loads(TREE.read_text(encoding="utf-8"))["nodes"]
    units = {code: {norm_unit(n["text"]) for n in nodes if n["parent"] == code} for code in DISTRICTS.values()}
    start = next(k for k, (name, _) in enumerate(order) if name == BELGRADE)
    groups: dict[str, list[tuple[str, int]]] = {}
    current = None
    for name, total in order[start:]:
        if name in DISTRICTS:
            if name in groups:
                break                                   # the table is printed once; stop at a repeat
            current = name
            groups[name] = []
        elif current:
            groups[current].append((name, total))
    if set(groups) != set(DISTRICTS):
        raise ValueError(f"book 3: districts {sorted(set(DISTRICTS) - set(groups))} not found")
    totals = dict(order[start:])
    for district, members in groups.items():
        got, k, s = set(), 0, 0
        while k < len(members):
            name, total = members[k]
            k += 1
            if name.startswith("Град "):                # city subtotal: its parts follow and add up to it
                part = 0
                while part < total:
                    part += members[k][1]
                    k += 1
                if part != total:
                    raise ValueError(f"book 3 {district}: parts of {name} do not add up")
            got.add(norm_unit(name))
            s += total
        if s != totals[district]:
            raise ValueError(f"book 3 {district}: municipalities {s} vs district {totals[district]}")
        code = DISTRICTS[district]
        want = units[code] - NEW_SINCE_2002.get(code, set())
        if got != want:
            raise ValueError(f"{district} ({code}): 2002 {sorted(got - want)} vs 2011 {sorted(want - got)}")


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rs = reg[reg["region_id"].str.startswith("RS") & reg["level"].isin(LEVELS)]
    level_of = dict(zip(rs["region_id"], rs["level"]))
    if set(DISTRICTS.values()) != {r for r, lv in level_of.items() if lv == "NUTS3"}:
        raise ValueError("DISTRICTS do not match the NUTS 3 areas of RS")
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    known: dict[str, dict[str, str]] = {}
    for sid in ("srbija/rzs_census2011_timeline", "srbija/rzs_census2022"):
        for var, entries in (cats.get(sid) or {}).items():
            for e in entries:
                if e.get("en"):
                    known.setdefault(var, {}).setdefault(e["original"], e["en"])
    sidecar = schema.PROCESSED_DIR / "srbija_rzs_census2011_timeline.labels_en.json"
    if sidecar.exists():
        for var, d in json.loads(sidecar.read_text(encoding="utf-8")).items():
            for k, v in d.items():
                known.setdefault(var, {}).setdefault(k, v)
    b1, b3 = pdftext(BOOK1), pdftext(BOOK3)
    rel, order = book3(b3, "1. СТАНОВНИШТВО ПРЕМА ВЕРОИСПОВЕСТИ", "2. СТАНОВНИШТВО ПРЕМА МАТЕРЊЕМ ЈЕЗИКУ",
                       RELIGION, "book 3 table 1")
    lang, _ = book3(b3, "2. СТАНОВНИШТВО ПРЕМА МАТЕРЊЕМ ЈЕЗИКУ", "3. СТАНОВНИШТВО ПРЕМА", MOTHER_TONGUE,
                    "book 3 table 2")
    check_districts(order)
    tables = {"ethnicity": ("culture", ethnicity(b1), ETHNICITY_1 + ETHNICITY_2),
              "religion": ("religion", rel, RELIGION), "mother_tongue": ("language", lang, MOTHER_TONGUE)}
    rows, labels_en = [], {}
    for variable, (layer, data, labels) in tables.items():
        if set(data) != {REPUBLIC} | set(DISTRICTS):
            raise ValueError(f"{variable}: areas {sorted(set(data) ^ ({REPUBLIC} | set(DISTRICTS)))}")
        if sum(data[d]["total"] for d in DISTRICTS) != data[REPUBLIC]["total"]:
            raise ValueError(f"{variable}: districts do not add up to the Republic")
        values = {"RS": data[REPUBLIC]} | {DISTRICTS[d]: data[d] for d in DISTRICTS}
        for r in [r for r in values if len(r) == 5]:            # NUTS 2 = sums of their areas
            acc = values.setdefault(r[:4], {})
            for c, v in values[r].items():
                acc[c] = acc.get(c, 0) + v
        if sorted(values) != sorted(level_of):
            raise ValueError(f"{variable}: regions {sorted(set(values) ^ set(level_of))}")
        for rid, d in values.items():
            total = d["total"]
            rows += [dict(region_id=rid, level=level_of[rid], boundary_version="NUTS2024", year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in d.items() if c != "total" and v]
        labels_en[variable] = {c: known.get(variable, {}).get(c) or ENGLISH.get(variable, {}).get(c) or ""
                               for c, _ in labels}
        print(variable, len(values), "regions,", len(labels), "categories, Republic total", data[REPUBLIC]["total"])
    for d in DISTRICTS:
        if len({tables[v][1][d]["total"] for v in tables}) != 1:
            raise ValueError(f"{d}: totals differ between the tables")
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, (layer, *_r) in tables.items()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in LEVELS and rid not in level_of]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels = transform()
    missing = {v: [c for c, e in d.items() if not e] for v, d in labels.items()}
    if any(missing.values()):
        raise ValueError(f"categories without an English label: {missing}")
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
