"""Georgia 2002 census (State Department of Statistics, today Geostat) -> common format, older year for the timeline
(QUESTIONS.md Q84).

Files: data/raw/georgia/geostat_census2002_timeline/ (see its SOURCE.md): volume I of the census results as PDF and
its `pdftotext -table` text. The text layer uses the legacy AcadNusx font encoding (Georgian letters drawn from Latin
codes); `decode()` turns it into Unicode Georgian, so `category` holds the Georgian label as printed.

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity   table #22: total and 10 ethnic groups shown "of which" (Georgians, Abkhazians, Ossetians,
                        Armenians, Russians, Azerbaijanis, Greeks, Ukrainians, Kists, Yezidis) by region and district;
                        the rest of the total is shown as the explicit residual "Other ethnicities (not listed
                        separately)" (total − listed groups; never split).
  - religion/religion   table #29: total and 6 columns by region. "სხვა სარწმუნოება" (other religion) is kept as
                        printed: at country level it equals "other" + "none" of table #28.
  - culture/citizenship_country and culture/country_of_birth   table #27 (population by country of citizenship and
                        place of birth), printed for Georgia as a whole only -> country level only.
                        Citizenship = column "sul" (total) of the rows: citizens of Georgia, the 11 countries of the
                        "near abroad" and the 5 of the "far abroad" listed, the other countries, stateless, not
                        stated (the subtotals "citizens of other countries", near abroad and far abroad are checked
                        and not written). Country of birth = the columns of the first row (whole population): born
                        in Georgia, Azerbaijan, Armenia, Russia, Ukraine, other countries of the near abroad,
                        countries of the far abroad, place of birth not stated (the subtotal "other countries" is
                        checked and not written). Labels: the printed row and column headers (line breaks joined).
Not used: table #23 (native language "of own ethnicity" vs other languages, not a distribution by mother tongue).
Zero cells ("-") are left out, as for the other censuses.

Geography (only units identical to today's, never split):
  - Regions (GEADM2019): Adjara, Guria, Imereti, Kakheti, Racha-Lechkhumi and Kvemo Svaneti, Samegrelo-Zemo Svaneti
    and Samtskhe-Javakheti carry data. "no data":
      Tbilisi, Kvemo Kartli, Mtskheta-Mtianeti  - Tbilisi took rural areas of the Mtskheta and Gardabani districts
                                                  after 2002 (Parliament resolution of 27 Dec 2006; Geostat 2014 census
                                                  release); Mtskheta-Mtianeti also held Akhalgori district in 2002;
      Shida Kartli                              - the 2002 Gori and Kareli districts included villages of the former
                                                  South Ossetian autonomous oblast (Tskhinvali region today), some of
                                                  them enumerated (Didi and Patara Liakhvi);
      Abkhazia, Tskhinvali region               - only partly enumerated in 2002 (Kodori gorge; Liakhvi villages and
                                                  Akhalgori district), as in the 2014 rule.
  - Municipalities (GEMUN2019): each 2002 district / city of republican subordination with the same name carries
    data, except (no data) Batumi, Khelvachauri and Kobuleti (Batumi grew in 2011 at the expense of the other two,
    Parliament resolution 4757-Is of 14 June 2011), Mtskheta and Gardabani (Tbilisi, 2006), Gori and Kareli (former
    South Ossetian oblast villages). Today's municipalities with a former town merged in 2017 match the 2002 districts,
    which already included their towns. Akhalgori district (in today's Tskhinvali region) has no municipal unit.
Checks: every region row is the sum of its district rows (all columns), Georgia is the sum of the regions and of
the Kodori gorge, and the religion table gives the same region totals as the ethnicity table.

Country: the printed row of Georgia of tables #22 and #29 -> "GE" at level NUTS0 on GEADM2024 (drawn at the
Countries level), as for the 2014 census. It is the whole territory enumerated in 2002: besides the eleven regions
drawn as "GE" today it includes the parts of Abkhazia and of the former South Ossetian oblast that were enumerated
(Kodori gorge, Akhalgori district, the Liakhvi villages); the figure is shown as published and the panel says so
(note.geostat2002). Abkhazia and the Tskhinvali region stay "no data" at that level. These rows go to
georgia_geostat_census2002_timeline_country.csv (their "no data" rows would repeat the keys of the region level).

Year 2002 (census of 17-24 January 2002).

Writes <out-dir>/georgia_geostat_census2002_timeline.csv, georgia_geostat_census2002_timeline_country.csv and the
.labels_en.json sidecar of each
(default out-dir: data/processed).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_geostat_georgia_census2002_timeline.py [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_boundaries_georgia_municipalities as tbm  # noqa: E402
import transform_boundaries_georgia_regions as tbr  # noqa: E402

RAW = schema.RAW_DIR / "georgia" / "geostat_census2002_timeline"
TEXT = RAW / "vol1.txt"
NAME = "georgia_geostat_census2002_timeline"
SOURCE_ID = "georgia/geostat_census2002_timeline"
YEAR = 2002
GEORGIA_TOTAL = 4371535  # printed in the country rows of tables #22, #23, #28 and #29 (checked below)
OTHER_RESIDUAL = "Other ethnicities (not listed separately)"

# AcadNusx (Latin code -> Georgian letter)
ACADNUSX = dict(zip("abgdevzTiklmnopJrstufqRySCcZwWxjh", "აბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ"))


def decode(s: str) -> str:
    return "".join(ACADNUSX.get(ch, ch) for ch in s)


# Column headers as printed (AcadNusx), hyphenation at line breaks joined; English labels for the sidecar.
ETHNICITY = [("qarTveli", "Georgians"), ("afxazi", "Abkhazians"), ("osi", "Ossetians"), ("somexi", "Armenians"),
             ("rusi", "Russians"), ("azerbaijaneli", "Azerbaijanis"), ("berZeni", "Greeks"),
             ("ukraineli", "Ukrainians"), ("qisti", "Kists"), ("iezidi", "Yezidis")]
RELIGION = [("marTlmadidebeli", "Orthodox"), ("kaTolikuri", "Catholic"),
            ("somxur-grigorianuli", "Armenian Gregorian"), ("iudeuri", "Judaism"), ("mahmadianuri", "Muslim"),
            ("sxva sarwmunoeba", "Other religion")]
# Table #27. Citizenship rows: label on the line with the figures -> (category as printed, English); None = subtotal.
CIT_HOME, CIT_STATELESS, CIT_UNKNOWN = "saqarTvelos moqalaqeobis mqone", "moqalaqeobis gareSe", "moqalaqeoba araa miTiTebuli"
CIT_ROWS = [
    ("mosaxleoba sul", None), ("saqarTvelos moqalaqeobis", (CIT_HOME, "Georgia")),
    ("sxva qveynebis moqalaqeebi", None), ("sul", None),
    ("azerbaijani", ("azerbaijani", "Azerbaijan")), ("somxeTi", ("somxeTi", "Armenia")),
    ("belorusia", ("belorusia", "Belarus")), ("yazaxeTi", ("yazaxeTi", "Kazakhstan")),
    ("yirgizeTi", ("yirgizeTi", "Kyrgyzstan")), ("moldovis respublika", ("moldovis respublika", "Moldova")),
    ("ruseTis federacia", ("ruseTis federacia", "Russia")), ("tajikeTi", ("tajikeTi", "Tajikistan")),
    ("TurqmeneTi", ("TurqmeneTi", "Turkmenistan")), ("uzbekeTi", ("uzbekeTi", "Uzbekistan")),
    ("ukraina", ("ukraina", "Ukraine")), ("mqone", None),
    ("germania", ("germania", "Germany")), ("saberZneTi", ("saberZneTi", "Greece")),
    ("pakistani", ("pakistani", "Pakistan")), ("aSS", ("aSS", "USA")), ("TurqeTi", ("TurqeTi", "Turkey")),
    ("sxva qveynebis - sul", ("sxva qveynebis", "Other countries")),
    ("moqalaqeobis gareSe -", (CIT_STATELESS, "Stateless")), ("miTiTebuli", (CIT_UNKNOWN, "Not stated")),
]
CIT_NEAR, CIT_FAR = slice(4, 15), slice(16, 22)      # rows under the subtotals "sul" (near abroad) and "mqone" (far)
# Country of birth: columns after "sul" (total); None = the subtotal "sxva qveynebSi" (in other countries)
BIRTH_HOME = "saqarTveloSi"
BIRTH_COLS = [(BIRTH_HOME, "Georgia"), None, ("azerbaijanSi", "Azerbaijan"), ("somxeTSi", "Armenia"),
              ("ruseTSi", "Russia"), ("ukrainaSi", "Ukraine"),
              ("axlo sazRvargareTis sxva qveynebSi", "Other countries of the near abroad"),
              ("Soreuli sazRvargareTis qveynebSi", "Countries of the far abroad"),
              ("araa miTiTebuli dabadebis adgili", "Place of birth not stated")]
MIG_HEADER = ["saqarTve-", "loSi", "azerbai-", "janSi", "som-", "xeTSi", "ruseTSi", "ukrai-", "naSi", "axlo", "sazR-",
              "vargareTis", "sxva", "qveynebSi", "Soreuli", "sazRvar-", "gareTis", "araa", "mi-", "TiTebuli",
              "dabadebis", "adgili"]
# header fragments that must be printed in each table (checks that the columns are the ones above)
ETH_HEADER = ["qarTveli", "afxazi", "osi", "somexi", "rusi", "azerbai-", "janeli", "berZeni", "ukrai-", "neli",
              "qisti", "iezidi"]
REL_HEADER = ["marTlma-", "didebeli", "kaTo-", "likuri", "somxur-", "grigo-", "rianuli", "iudeu", "mahmadian",
              "sxva", "sarwmu-", "noeba"]

# Table #22 rows in printed order: label on the line with the figures -> (level, code); level None = check only.
COUNTRY = "saqarTvelo - sul"
KODORI = "(kodoris xeoba)"
REG, MUN = tbr.LEVEL, tbm.LEVEL
ETH_ROWS: list[tuple[str, str | None, str | None]] = [
    (COUNTRY, None, None),
    ("q. Tbilisis meria", REG, "GE11"),
    (KODORI, REG, "GE12"),
    ("aWaris ar", REG, "GE15"),
    ("q. baTumi", MUN, "GE1511"), ("qedis raioni", MUN, "GE1523"), ("qobuleTis raioni", MUN, "GE1525"),
    ("Suaxevis raioni", MUN, "GE1529"), ("xelvaCauris raioni", MUN, "GE1532"), ("xulos raioni", MUN, "GE1535"),
    ("guria", REG, "GE23"),
    ("lanCxuTis raioni", MUN, "GE2323"), ("ozurgeTis raioni", MUN, "GE2325"), ("Coxatauris raioni", MUN, "GE2327"),
    ("imereTi", REG, "GE26"),
    ("q. quTaisi", MUN, "GE2611"), ("tyibulis raioni", MUN, "GE2636"), ("wyaltubos raioni", MUN, "GE2638"),
    ("WiaTuris raioni", MUN, "GE2640"), ("baRdaTis raioni", MUN, "GE2623"), ("vanis raioni", MUN, "GE2627"),
    ("zestafonis raioni", MUN, "GE2629"), ("Terjolis raioni", MUN, "GE2631"), ("samtrediis raioni", MUN, "GE2633"),
    ("saCxeris raioni", MUN, "GE2635"), ("xaragaulis raioni", MUN, "GE2642"), ("xonis raioni", MUN, "GE2644"),
    ("kaxeTi", REG, "GE29"),
    ("axmetis raioni", MUN, "GE2924"), ("gurjaanis raioni", MUN, "GE2926"), ("dedofliswyaros", MUN, "GE2928"),
    ("Telavis raioni", MUN, "GE2930"), ("lagodexis raioni", MUN, "GE2932"), ("sagarejos raioni", MUN, "GE2934"),
    ("siRnaRis raioni", MUN, "GE2936"), ("yvarelis raioni", MUN, "GE2938"),
    ("mcxeTa-mTianeTi", REG, "GE32"),
    ("axalgoris raioni", MUN, None), ("duSeTis raioni", MUN, "GE3225"), ("TianeTis raioni", MUN, "GE3227"),
    ("mcxeTis raioni", MUN, "GE3229"), ("yazbegis raioni", MUN, "GE3231"),
    ("qvemo svaneTi", REG, "GE35"),
    ("ambrolauris raioni", MUN, "GE3523"), ("onis raioni", MUN, "GE3529"), ("cageris raioni", MUN, "GE3531"),
    ("lentexis raioni", MUN, "GE3526"),
    ("svaneTi", REG, "GE38"),
    ("zugdidis raioni", MUN, "GE3825"), ("abaSis raioni", MUN, "GE3823"), ("martvilis raioni", MUN, "GE3828"),
    ("senakis raioni", MUN, "GE3832"), ("Cxorowyus raioni", MUN, "GE3834"), ("walenjixis raioni", MUN, "GE3836"),
    ("xobis raioni", MUN, "GE3838"), ("mestiis raioni", MUN, "GE3830"), ("q. foTi", MUN, "GE3814"),
    ("samcxe-javaxeTi", REG, "GE41"),
    ("adigenis raioni", MUN, "GE4123"), ("aspinZis raioni", MUN, "GE4125"), ("axalqalaqis raioni", MUN, "GE4127"),
    ("axalcixis raioni", MUN, "GE4129"), ("borjomis raioni", MUN, "GE4131"), ("ninowmindis raioni", MUN, "GE4133"),
    ("qvemo qarTli", REG, "GE44"),
    ("q. rusTavi", MUN, "GE4411"), ("bolnisis raioni", MUN, "GE4424"), ("gardabnis raioni", MUN, "GE4426"),
    ("dmanisis raioni", MUN, "GE4428"), ("marneulis raioni", MUN, "GE4432"), ("TeTri wyaros", MUN, "GE4430"),
    ("walkis raioni", MUN, "GE4434"),
    ("Sida qarTli", REG, "GE47"),
    ("goris raioni", MUN, "GE4724"), ("kaspis raioni", MUN, "GE4726"), ("qarelis raioni", MUN, "GE4728"),
    ("xaSuris raioni", MUN, "GE4731"),
]
# Table #29 rows in printed order (wrapped labels: the part on the line with the figures)
REL_ROWS: list[tuple[str, str | None]] = [
    ("saqarTvelo sul", None), ("q. Tbilisis meria", "GE11"), ("afxazeTis ar", "GE12"), ("aWaris ar", "GE15"),
    ("guriis mxare", "GE23"), ("imereTis mxare", "GE26"), ("kaxeTis mxare", "GE29"),
    ("mcxeTa-mTianeTis mxare", "GE32"), ("svaneTis mxare", "GE35"), ("svaneTis mxare", "GE38"),
    ("samcxe - javaxeTis mxare", "GE41"), ("qvemo qarTlis mxare", "GE44"), ("Sida qarTlis mxare", "GE47"),
]
# Units of 2002 not identical to today's unit (see the module docstring): shown as "no data"
NO_DATA_REGIONS = {"GE11", "GE44", "GE32", "GE47"} | tbr.NOT_ENUMERATED
NO_DATA_MUNIS = {"GE1511", "GE1532", "GE1525", "GE3229", "GE4426", "GE4724", "GE4728"}

ROW_RE = r"^\s*(?P<label>\S.*?)\s+(?P<nums>(?:\d+|-)(?:\s+(?:\d+|-)){%d})\s*$"


def norm(s: str) -> str:
    return " ".join(s.split())


def block(lines: list[str], start: str, end: str) -> list[str]:
    i = next(k for k, ln in enumerate(lines) if norm(ln) == start)
    j = next(k for k in range(i + 1, len(lines)) if norm(lines[k]) == end)
    return lines[i:j]


def rows(lines: list[str], ncols: int, first: str) -> list[tuple[str, list[int]]]:
    """(label, values) of every line ending in `ncols` figures, from the line labelled `first` on."""
    rx = re.compile(ROW_RE % (ncols - 1))
    out = []
    for ln in lines:
        m = rx.match(ln)
        if m:
            out.append((norm(m["label"]), [0 if t == "-" else int(t) for t in m["nums"].split()]))
    k = next(i for i, (lab, _) in enumerate(out) if lab == first)
    return out[k:]


def check_header(lines: list[str], fragments: list[str], table: str) -> None:
    words = set(" ".join(lines).split())
    missing = [f for f in fragments if f not in words]
    if missing:
        raise ValueError(f"table {table}: header words {missing} not found")


def row(rid: str, level: str, bv: str, layer: str, variable: str, category: str, value, share) -> dict:
    return {"region_id": rid, "level": level, "boundary_version": bv, "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def emit(out: list[dict], rid: str, level: str, layer: str, variable: str, cats: list[str], vals: list[int]) -> None:
    bv = tbr.BOUNDARY_VERSION if level == REG else tbm.BOUNDARY_VERSION
    total, items = vals[0], [(c, v) for c, v in zip(cats, vals[1:]) if v > 0]
    out += [row(rid, level, bv, layer, variable, c, float(v), v / total) for c, v in items]


def emit_country(out: list[dict], layer: str, variable: str, cats: list[str], vals: list[int]) -> None:
    """The printed row of Georgia -> "GE" (NUTS0, GEADM2024); the regions not drawn there stay "no data"."""
    out += [row(tbr.COUNTRY_ID, tbr.COUNTRY_LEVEL, tbr.COUNTRY_VERSION, layer, variable, c, float(v), v / vals[0])
            for c, v in zip(cats, vals[1:]) if v > 0]
    out += [row(code, tbr.COUNTRY_LEVEL, tbr.COUNTRY_VERSION, layer, variable, schema.NO_DATA_CATEGORY, None, None)
            for code in sorted(tbr.NOT_ENUMERATED)]


def no_data(out: list[dict], rid: str, level: str, layer: str, variable: str) -> None:
    bv = tbr.BOUNDARY_VERSION if level == REG else tbm.BOUNDARY_VERSION
    out.append(row(rid, level, bv, layer, variable, schema.NO_DATA_CATEGORY, None, None))


def ethnicity(lines: list[str]) -> tuple[list[dict], dict[str, int]]:
    tab = block(lines, "cxrili #22", "cxrili #23")
    check_header(tab, ETH_HEADER, "#22")
    found = rows(tab, 11, COUNTRY)
    if [lab for lab, _ in found] != [lab for lab, _, _ in ETH_ROWS]:
        raise ValueError(f"table #22: unexpected rows {[lab for lab, _ in found]}")
    cats = [decode(c) for c, _ in ETHNICITY] + [OTHER_RESIDUAL]
    out: list[dict] = []
    region_totals: dict[str, int] = {}
    country = found[0][1]
    region_sum = [0] * 11
    current, children = None, [0] * 11

    def close() -> None:
        if current is not None and current[1] != "GE11" and current[1] != "GE12" and children != current[2]:
            raise ValueError(f"table #22, {current[0]}: districts {children} != region {current[2]}")

    for (lab, vals), (_, level, code) in zip(found[1:], ETH_ROWS[1:]):
        if sum(vals[1:]) > vals[0]:
            raise ValueError(f"table #22, {lab}: groups exceed the total")
        full = vals + [vals[0] - sum(vals[1:])]
        if level == REG:
            close()
            current, children = (lab, code, vals), [0] * 11
            region_sum = [a + b for a, b in zip(region_sum, vals)]
            region_totals[code] = vals[0]
            if code in NO_DATA_REGIONS:
                no_data(out, code, REG, "culture", "ethnicity")
            else:
                emit(out, code, REG, "culture", "ethnicity", cats, full)
        else:
            children = [a + b for a, b in zip(children, vals)]
            if code is None:
                continue
            if code in NO_DATA_MUNIS:
                no_data(out, code, MUN, "culture", "ethnicity")
            else:
                emit(out, code, MUN, "culture", "ethnicity", cats, full)
    close()
    if region_sum != country or country[0] != GEORGIA_TOTAL:
        raise ValueError(f"table #22: regions add up to {region_sum}, Georgia {country}")
    if sum(country[1:]) > country[0]:
        raise ValueError("table #22, Georgia: groups exceed the total")
    emit_country(out, "culture", "ethnicity", cats, country + [country[0] - sum(country[1:])])
    print(f"table #22 (ethnicity): Georgia {country[0]}, {len(cats)} categories")
    return out, region_totals


def religion(lines: list[str], region_totals: dict[str, int]) -> list[dict]:
    tab = block(lines, "cxrili #29", "cxrili #30")
    check_header(tab, REL_HEADER, "#29")
    found = rows(tab, 7, "saqarTvelo sul")
    if [lab for lab, _ in found] != [lab for lab, _ in REL_ROWS]:
        raise ValueError(f"table #29: unexpected rows {[lab for lab, _ in found]}")
    cats = [decode(c) for c, _ in RELIGION]
    out: list[dict] = []
    country = found[0][1]
    if country[0] != GEORGIA_TOTAL or [sum(v[i] for _, v in found[1:]) for i in range(7)] != country:
        raise ValueError("table #29: regions do not add up to Georgia")
    if sum(country[1:]) != country[0]:
        raise ValueError("table #29, Georgia: religions do not add up to the total")
    emit_country(out, "religion", "religion", cats, country)
    for (lab, vals), (_, code) in zip(found[1:], REL_ROWS[1:]):
        if sum(vals[1:]) != vals[0] or vals[0] != region_totals[code]:
            raise ValueError(f"table #29, {lab}: religions or total do not match ({vals})")
        if code in NO_DATA_REGIONS:
            no_data(out, code, REG, "religion", "religion")
        else:
            emit(out, code, REG, "religion", "religion", cats, vals)
    print(f"table #29 (religion): Georgia {country[0]}, {len(cats)} categories")
    return out


def migration(lines: list[str]) -> list[dict]:
    """Table #27 -> citizenship and country of birth of Georgia as a whole ("GE", country level)."""
    tab = block(lines, "cxrili #27", "cxrili #28")
    check_header(tab, MIG_HEADER, "#27")
    rx = re.compile(ROW_RE % 9)
    found = []
    for ln in tab:
        m = rx.match(ln)
        if m and norm(m["label"]) not in ("kaci", "qali"):      # the rows by sex are not used
            found.append((norm(m["label"]), [0 if x == "-" else int(x) for x in m["nums"].split()]))
    if [lab for lab, _ in found] != [lab for lab, _ in CIT_ROWS]:
        raise ValueError(f"table #27: unexpected rows {[lab for lab, _ in found]}")
    total = found[0][1]
    for lab, v in found:                 # every row: Georgia + other countries + not stated, and the countries
        if v[0] != v[1] + v[2] + v[9] or v[2] != sum(v[3:9]):
            raise ValueError(f"table #27, {lab}: the places of birth do not add up ({v})")
    if total[0] != GEORGIA_TOTAL:
        raise ValueError(f"table #27: Georgia {total[0]}")
    first = [v[0] for _, v in found]
    if first[3] != sum(first[CIT_NEAR]) or first[15] != sum(first[CIT_FAR]) or first[2] != first[3] + first[15]:
        raise ValueError("table #27: the countries of citizenship do not add up to their subtotals")
    cit = [(spec[0], v[0]) for (_, spec), (_, v) in zip(CIT_ROWS, found) if spec]
    if sum(n for _, n in cit) != total[0]:
        raise ValueError("table #27: the citizenships do not add up to the population")
    birth = [(spec[0], n) for spec, n in zip(BIRTH_COLS, total[1:]) if spec]
    out: list[dict] = []
    for variable, items in (("citizenship_country", cit), ("country_of_birth", birth)):
        emit_country(out, "culture", variable, [decode(c) for c, _ in items], [total[0]] + [n for _, n in items])
    print(f"table #27 (citizenship, country of birth): Georgia {total[0]}, {len(cit)} and {len(birth)} categories")
    return out


def have_raw() -> bool:
    return TEXT.is_file()


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    lines = TEXT.read_text(encoding="utf-8").splitlines()
    eth, totals = ethnicity(lines)
    rel = religion(lines, totals)
    extra: list[dict] = []
    for code in sorted(tbr.NOT_ENUMERATED - set(totals)):  # Tskhinvali region: no row in the tables
        no_data(extra, code, REG, "culture", "ethnicity")
        no_data(extra, code, REG, "religion", "religion")
    df = pd.DataFrame(eth + rel + extra + migration(lines), columns=schema.COLUMNS)
    if set(df.loc[df["level"] == MUN, "region_id"]) != set(
            pd.read_csv(schema.BOUNDARIES_DIR / f"{tbm.BOUNDARY_VERSION}.regions.csv", dtype=str)["region_id"]):
        raise ValueError("the municipal rows do not cover the 63 units of GEMUN2019")
    sidecar = {"ethnicity": {decode(c): e for c, e in ETHNICITY} | {OTHER_RESIDUAL: OTHER_RESIDUAL},
               "religion": {decode(c): e for c, e in RELIGION},
               "citizenship_country": {decode(s[0]): s[1] for _, s in CIT_ROWS if s},
               "country_of_birth": {decode(s[0]): s[1] for s in BIRTH_COLS if s}}
    return df, sidecar


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args()
    if not have_raw():
        print(f"Missing {TEXT}; run pipeline/download_geostat_georgia_census2002_timeline.py first")
        return 1
    df, sidecar = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    country = df["level"] == tbr.COUNTRY_LEVEL
    out, out_country = args.out_dir / f"{NAME}.csv", args.out_dir / f"{NAME}_country.csv"
    df[~country].to_csv(out, index=False)
    df[country].to_csv(out_country, index=False)
    for path in (out, out_country):          # build_categories.py looks for the sidecar by the file name
        path.with_suffix(".labels_en.json").write_text(
            json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {out} ({int((~country).sum())} rows, {df.loc[~country, 'region_id'].nunique()} units)")
    print(f"Saved: {out_country} ({int(country.sum())} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
