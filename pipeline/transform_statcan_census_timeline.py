"""Statistics Canada, older censuses by census division (2016, 2011 Census + 2011 NHS, 2006, 2001, 1996) -> common
format, for the timeline (QUESTIONS.md Q84; 1996 = the newest census before 2001, shown at the timeline's first year,
2000: Q125). The newest figures (2021) stay in transform_statcan_profile2021.py.

Reads   data/raw/canada/census_timeline/ (download_statcan_census_timeline.py; see SOURCE.md there)
          98-401-X2016060_eng_CSV.zip     Census Profile 2016, census divisions (CSV; hierarchy from *_meta.txt)
          98-316-XWE2011001-701_CSV.zip   Census Profile 2011, census divisions (CSV; hierarchy = indentation)
          99-004-XWE2011001-701_CSV.zip   NHS Profile 2011 (National Household Survey), census divisions (CSV)
          94-581-XCB2006001.ZIP           2006 Census profile, Canada/PR/CD/CSD (SDMX 2.0 generic XML, 3.6 GB unpacked;
                                          streamed from the zip, only the census divisions are kept)
          95F0495XCB2001001.ZIP           2001 Census profile, Canada/PR/CD/CSD (SDMX 2.0 generic XML, 3.0 GB unpacked)
          95F0181XDB96001.ZIP             1996 Census profile, Canada/PR/CD/CSD (SDMX 2.0 generic XML, 3.2 GB unpacked;
                                          Canada has the code 00 there, written as 01 like the other years)
          98-401-X2016059_eng_CSV.zip     Census Profile 2016, Canada, provinces and territories (same layout as 060)
          98-316-XWE2011001-101_CSV.zip   Census Profile 2011, Canada, provinces and territories
          99-004-XWE2011001-101_CSV.zip   NHS Profile 2011, Canada, provinces and territories
        data/raw/canada/census2021_profile/98-401-X2021004_eng_CSV.zip and 98-401-X2021001_eng_CSV.zip
          (only "Population, 2016", for the geography check)
Writes  data/processed/canada_statcan_census_timeline.parquet (as CSV ~23 MB) and the .labels_en.json sidecar

Map modes = the variables of the 2021 source (transform_statcan_profile2021.py), same partition rules:
  culture/ethnic_origin               2016, 2011 (NHS), 2006, 2001, 1996 - multiple responses (see below)
  culture/visible_minority            2016, 2011 (NHS), 2006, 2001, 1996 - leaves (2001 and 1996 call the rest
                                      "All others")
  language/mother_tongue              2016, 2011 (census), 2006, 2001, 1996 - leaves (single languages + the published
                                      multiple-response groups such as "English and French")
  religion/religion                   2011 (NHS), 2001 - leaves (2011: Christian replaced by its denominations);
                                      the 1996 census did not ask religion (asked every ten years: 1991, 2001)
  culture/citizenship                 2016, 2011 (NHS), 2006, 2001, 1996 - first level of the block (status)
  culture/immigrant_place_of_birth    2016, 2011 (NHS), 2006, 2001, 1996 - leaves of the immigrants' places of birth
  culture/immigrant_status_place_of_birth  non-immigrants + non-permanent residents (the published items) +
                                      the immigrants' places of birth (leaves), as the 2021 COMBINED mode
Language spoken most often at home is published every year but not used: the 2021 source has no such mode.

Universes and samples differ by year and are named in the panel note: 2016 and 2011 mother tongue are 100% data
(population excluding institutional residents); 2016 sample variables are a 25% sample of private households; 2011
ethnicity, visible minority, religion, citizenship and place of birth come from the voluntary National Household Survey
(about 1 in 3 households, population in private households), not from the census; 2006, 2001 and 1996 are a 20%
sample.

Ethnic origin is a multiple-response variable, as in 2021: value = published responses, share = responses / sum of
the published responses in the division. 2016, 2011 and 2006 publish a hierarchical list (leaves used). 2001 and 1996
publish only the origins most often reported in Canada (2001: 60), each as "<origin> - Total responses" / "- Single responses" /
"- Multiple responses"; the "Total responses" items are used (category = the published label; the English label
in the sidecar drops the " - Total responses" suffix). Where the listed responses fall below 70% of the population
the division keeps its data (the 2001 and 1996 lists are short) but is reported by transform() in `low_coverage`.

2001 religion is a list of "selected religions" with no residual; the published total minus the listed religions is
written as the residual category RELIGION_REST_2001 (a subtraction of two published figures, never an estimate).

Counts are randomly rounded by StatCan (multiples of 5), so the leaves of single-response variables may differ from
the published total by a few people: checked as in 2021 (within 1% or 4 people per leaf), share = value / sum of
the leaves. Cells published with a symbol ('x', 'F', '..', '...', SDMX OBS_STATUS) are never estimated: a division
with any such cell in a block gets 'no data' for that mode and year. So does a division whose published total is 0
(2016 publishes 0 for the whole citizenship and immigration blocks of 4622, 4623, 4718 and 5945, northern divisions
with many reserves, while their other sample variables are published), and so does a division whose published items
are all 0 (a small total rounded away, e.g. 35 immigrants in Division No. 3,
NL, 2011 NHS): both listed in `zero_total`.

Levels: census_division (4-digit CDUID), province (2-digit PRUID, provinces and territories) and country (Canada,
code 01). Each geography carries the figures StatCan published for it: the provinces and Canada come from the
Canada/provinces/territories profiles (2016, 2011) or from the Canada/PR/CD/CSD SDMX files (2006, 2001), never from
sums of census divisions. Their characteristics are checked to be identical to the census-division files.

Geography: data are published on the census divisions of each census. A division is used for an older year only if
its 4-digit code exists in every later census up to 2021 AND, at each step, the next census republished the earlier
census population on its own boundaries with exactly the same figure ("Population, 2016" in the 2021 profile =
"Population, 2016" in the 2016 profile; "Population, 2011" of 2016 = 2011's own; "Population in 2006" of 2011 = 2006's
own; "Population, 2001" of 2006 = 2001's own; "Population, 1996" of 2001 = 1996's own). StatCan adjusts those prior counts for every boundary change, so an
identical count means no population moved between divisions. Every other division of CA2021 gets 'no data' for that
year (the list is returned in `changed`). Land areas are not compared: StatCan recomputes them every census (e.g.
Division No. 1, NL: 9,218.54 km2 in 2011, 9,104.58 km2 in 2021, with an identical population). The same check is
applied to the provinces, territories and Canada (their boundaries have not changed since Nunavut was created in 1999,
and every republished count from 2001 on matches). 1996: the Northwest Territories (61) still included Nunavut, so
their 1996 count differs from the one republished in 2001 and they get 'no data', as does Nunavut (62, not in the
1996 census) and its divisions; Canada and the other provinces are checked the same way.
"""
from __future__ import annotations

import io
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "canada/census_timeline"
RAW = schema.RAW_DIR / "canada" / "census_timeline"
RAW_2021 = schema.RAW_DIR / "canada" / "census2021_profile" / "98-401-X2021004_eng_CSV.zip"
OUT = schema.PROCESSED_DIR / "canada_statcan_census_timeline.parquet"   # parquet: as CSV it would be ~23 MB
LABELS_OUT = schema.PROCESSED_DIR / "canada_statcan_census_timeline.labels_en.json"
VERSION = "CA2021"
LEVEL = "census_division"
LEVELS = ("census_division", "province", "country")
COUNTRY_ID = "01"   # Canada in the profiles (ALT_GEO_CODE / GEO_CODE); CA2021_country.regions.csv
FILES = {
    "2016": "98-401-X2016060_eng_CSV.zip",
    "2011c": "98-316-XWE2011001-701_CSV.zip",
    "2011n": "99-004-XWE2011001-701_CSV.zip",
    "2006": "94-581-XCB2006001.ZIP",
    "2001": "95F0495XCB2001001.ZIP",
    "1996": "95F0181XDB96001.ZIP",
}
COUNTRY_ID_1996 = "00"   # Canada in the 1996 profile
# Canada, provinces and territories (levels country and province); 2006 and 2001 are in the SDMX files above.
FILES_PR = {
    "2016": "98-401-X2016059_eng_CSV.zip",
    "2011c": "98-316-XWE2011001-101_CSV.zip",
    "2011n": "99-004-XWE2011001-101_CSV.zip",
}
RAW_2021_PR = schema.RAW_DIR / "canada" / "census2021_profile" / "98-401-X2021001_eng_CSV.zip"
RELIGION_REST_2001 = "Other religions (total minus the selected religions published)"
# 2011 NHS: small estimates are published as 0, so the items can fall well short of the published total (e.g. 1,565
# of 1,790 immigrants in Antigonish, 1217). The shortfall is shown as this residual (a difference of two published
# figures, never an estimate; Q16 = B), which the web never paints. Single-response variables of NHS_KEYS only.
NHS_REST = "Not published (total minus the published items)"
NHS_KEYS = {"2011n"}
TOTAL_SUFFIX_2001 = " - Total responses"
SUPPRESSED = {"x", "X", "F", "..", "...", ""}

# Partition specs: (layer, variable, kind, total label, extra). kind:
#   leaves   - the leaves of the block (items with no deeper-indented children)
#   depth1   - the first level under the total row
#   combined - extra = (published items at the first level, label of the node whose leaves are added)
#   suffix   - first-level items whose label ends with extra (2001 ethnic origin)
#   depth1_rest - first level + residual "published total - listed items" named extra (2001 religion)
# The total label is matched exactly (after stripping), so a reissued file with other labels fails loudly.
SPECS = {
    "2016": [
        ("culture", "ethnic_origin", "leaves", "Total - Ethnic origin for the population in private households - 25% sample data", None),
        ("culture", "visible_minority", "leaves", "Total - Visible minority for the population in private households - 25% sample data", None),
        ("language", "mother_tongue", "leaves", "Total - Mother tongue for the total population excluding institutional residents - 100% data", None),
        ("culture", "citizenship", "depth1", "Total - Citizenship for the population in private households - 25% sample data", None),
        ("culture", "immigrant_place_of_birth", "leaves", "Total - Selected places of birth for the immigrant population in private households - 25% sample data", None),
        ("culture", "immigrant_status_place_of_birth", "combined2016", None, None),
    ],
    "2011c": [
        ("language", "mother_tongue", "leaves", "Detailed mother tongue - Total population excluding institutional residents", None),
    ],
    "2011n": [
        ("culture", "ethnic_origin", "leaves", "Total population in private households by ethnic origins", None),
        ("culture", "visible_minority", "leaves", "Total population in private households by visible minority", None),
        ("religion", "religion", "leaves", "Total population in private households by religion", None),
        ("culture", "citizenship", "depth1", "Total population in private households by citizenship", None),
        ("culture", "immigrant_place_of_birth", "node_leaves",
         "Total population in private households by immigrant status and selected places of birth", "Immigrants"),
        ("culture", "immigrant_status_place_of_birth", "combined",
         "Total population in private households by immigrant status and selected places of birth",
         (["Non-immigrants", "Non-permanent residents"], "Immigrants")),
    ],
    "2006": [
        ("culture", "ethnic_origin", "leaves", "Total population by ethnic origin - 20% sample data", None),
        ("culture", "visible_minority", "leaves", "Total population by visible minority groups - 20% sample data", None),
        ("language", "mother_tongue", "leaves", "Total population by mother tongue - 20% sample data", None),
        ("culture", "citizenship", "depth1", "Total population by citizenship - 20% sample data", None),
        # The profile has the block twice: by world region (DIM 477) and by country (DIM 2067); the country one is used.
        ("culture", "immigrant_place_of_birth", "node_leaves",
         ("Total population by immigrant status and place of birth - 20% sample data", "Non-immigrant population"),
         "Total immigrants by selected places of birth"),
        ("culture", "immigrant_status_place_of_birth", "combined",
         ("Total population by immigrant status and place of birth - 20% sample data", "Non-immigrant population"),
         (["Non-immigrant population", "Non-permanent residents"], "Total immigrants by selected places of birth")),
    ],
    "2001": [
        ("culture", "ethnic_origin", "suffix", "Total population by ethnic origin (single and multiple responses) - 20% Sample Data", TOTAL_SUFFIX_2001),
        ("culture", "visible_minority", "leaves", "Total population by visible minority groups - 20% Sample Data", None),
        ("language", "mother_tongue", "leaves", "Total population by mother tongue - 20% Sample Data", None),
        ("religion", "religion", "depth1_rest", "Total population by selected religions - 20% Sample Data", RELIGION_REST_2001),
        ("culture", "citizenship", "depth1", "Total population by citizenship - 20% Sample Data", None),
        ("culture", "immigrant_place_of_birth", "node_leaves",
         "Total population by immigrant status and place of birth - 20% Sample Data",
         "Total immigrants by selected places of birth"),
        ("culture", "immigrant_status_place_of_birth", "combined",
         "Total population by immigrant status and place of birth - 20% Sample Data",
         (["Non-immigrant population", "Non-permanent residents"], "Total immigrants by selected places of birth")),
    ],
    "1996": [
        ("culture", "ethnic_origin", "suffix", "Total population by ethnic origin (single and multiple responses) (20% sample data)", TOTAL_SUFFIX_2001),
        ("culture", "visible_minority", "leaves", "Total - Total population by visible minority population", None),
        ("language", "mother_tongue", "leaves", "Total population by mother tongue (20% sample data)", None),
        ("culture", "citizenship", "depth1", "Total population by citizenship (20% sample data)", None),
        ("culture", "immigrant_place_of_birth", "node_leaves",
         "Total population by place of birth (20% sample data)", "Total immigrants by selected countries of birth"),
        ("culture", "immigrant_status_place_of_birth", "combined",
         "Total population by place of birth (20% sample data)",
         (["Non-immigrant population", "Non-permanent residents"], "Total immigrants by selected countries of birth")),
    ],
}
MULTIPLE = {"ethnic_origin"}
YEAR_OF = {"2016": 2016, "2011c": 2011, "2011n": 2011, "2006": 2006, "2001": 2001, "1996": 1996}
# (population of the census itself, population of the previous census on these boundaries): exact labels
POP_LABELS = {
    "2016": ("Population, 2016", "Population, 2011"),
    "2011c": ("Population in 2011", "Population in 2006"),
    "2006": ("Population, 2006 - 100% data", "Population, 2001 - 100% data"),
    "2001": ("Population, 2001 - 100% Data", "Population, 1996 - 100% Data"),
    "1996": ("Population, 1996 (100% data)", "Population, 1991 (100% data)"),
}
NEXT = {"2016": "2021", "2011c": "2016", "2006": "2011c", "2001": "2006", "1996": "2001"}


class Profile:
    """One release: chars = [(cid, label, indent)] in profile order; values = {cd: {cid: float | None}}."""

    def __init__(self, chars: list[tuple[int, str, int]], values: dict[str, dict[int, float | None]]):
        self.chars = chars
        self.values = values
        self.label = {cid: lab for cid, lab, _ in chars}
        self.indent = {cid: ind for cid, _, ind in chars}
        self.order = [cid for cid, _, _ in chars]

    def find(self, label: str, after: int | None = None) -> int:
        hits = [cid for cid in self.order if self.label[cid] == label and (after is None or cid > after)]
        if after is not None:
            hits = hits[:1]
        if len(hits) != 1:
            raise ValueError(f"characteristic '{label}': {len(hits)} matches")
        return hits[0]

    def children(self, total: int) -> list[int]:
        """Characteristics under `total` (deeper indent), in order."""
        k = self.order.index(total)
        out = []
        for cid in self.order[k + 1:]:
            if self.indent[cid] <= self.indent[total]:
                break
            out.append(cid)
        return out

    def leaves(self, total: int) -> list[int]:
        items = self.children(total)
        return [cid for k, cid in enumerate(items)
                if k + 1 == len(items) or self.indent[items[k + 1]] <= self.indent[cid]]

    def depth1(self, total: int) -> list[int]:
        items = self.children(total)
        top = min(self.indent[c] for c in items)
        return [c for c in items if self.indent[c] == top]


def _num(s: str) -> float | None:
    s = str(s).strip()
    if s in SUPPRESSED:
        return None
    return float(s.replace(",", ""))


def _indent(raw: str) -> tuple[str, int]:
    t = raw.replace("\xa0", " ").rstrip()
    return t.strip(), len(t) - len(t.lstrip(" "))


def read_2016(path: Path) -> Profile:
    with zipfile.ZipFile(path) as z:
        names_ = z.namelist()
        meta_name = [n for n in names_ if n.endswith("_English_meta.txt")][0]
        data_name = [n for n in names_ if n.endswith("_English_CSV_data.csv")][0]
        # 2016 files are UTF-8 with a byte-order mark (2011 and 2021 are Latin-1)
        meta = z.read(meta_name).decode("utf-8-sig")
        with z.open(data_name) as f:
            df = pd.read_csv(f, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    # "... Profile of Census Divisions (2247)" or "... Profile of Canada, Provinces and Territories (2247)"
    mid = [c for c in df.columns if c.startswith("Member ID: Profile of ")][0]
    name = [c for c in df.columns if c.startswith("DIM: Profile of ")][0]
    total = "Dim: Sex (3): Member ID: [1]: Total - Sex"
    # Hierarchy: the metadata lists every characteristic as "<id>. <indent><name> (<footnotes>)".
    chars, seen = [], set()
    names = dict(zip(df[mid].astype(int), df[name]))
    for line in meta.splitlines():
        m = re.match(r"^\s*(\d+)\. ( *)(.*?)\s*(\(\d+(, ?\d+)*\))?\s*$", line)
        if not m:
            continue
        cid = int(m.group(1))
        if cid in seen or cid not in names or names[cid].strip() != m.group(3).strip():
            continue
        seen.add(cid)
        chars.append((cid, names[cid].strip(), len(m.group(2))))
    if len(chars) != len(names):
        raise ValueError(f"2016 metadata gives the hierarchy of {len(chars)} of {len(names)} characteristics")
    chars.sort()
    values: dict = {}
    for cd, cid, v in zip(df["ALT_GEO_CODE"], df[mid].astype(int), df[total]):
        values.setdefault(cd, {})[cid] = _num(v)
    return Profile(chars, values)


def read_2011(path: Path, level_code: str = "701", geo_digits: int = 4) -> Profile:
    """level_code 701 = census divisions (4-digit codes), 101 = Canada, provinces and territories (2 digits)."""
    with zipfile.ZipFile(path) as z:
        member = [n for n in z.namelist() if re.search(rf"-{level_code}\.csv$", n, re.I)][0]
        with z.open(member) as f:
            df = pd.read_csv(f, encoding="latin-1", dtype=str, keep_default_na=False, skiprows=1)
    geo = df.columns[0]
    df = df[df[geo].str.fullmatch(rf"\d{{{geo_digits}}}")]
    # The 2011 NHS Canada/provinces file has one empty row (no topic, no characteristic) after Newfoundland's block.
    df = df[(df["Topic"].str.strip() != "") | (df["Characteristic"].str.strip() != "")]
    chars, values, ref = None, {}, None
    for cd, g in df.groupby(geo, sort=False):
        labs = [(t, *_indent(c)) for t, c in zip(g["Topic"], g["Characteristic"])]
        if ref is None:
            ref = labs
            chars = [(k, lab, ind) for k, (_, lab, ind) in enumerate(labs)]
        elif labs != ref:
            raise ValueError(f"{path.name}: characteristics of {cd} differ from the first division")
        values[cd] = {k: (None if fl.strip() == "x" else _num(v))
                      for k, (v, fl) in enumerate(zip(g["Total"], g["Flag_Total"]))}
    return Profile(chars, values)


def read_sdmx(path: Path) -> Profile:
    """SDMX 2.0 generic XML (2006, 2001, 1996), streamed; only Canada (01), the provinces/territories (2-digit codes) and the
    census divisions (4 digits) are kept, not the census subdivisions."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        struct = [n for n in names if n.startswith("Structure_")][0]
        data = [n for n in names if n.startswith("Generic_")][0]
        root = ET.fromstring(z.read(struct))
        ns = {"s": "http://www.SDMX.org/resources/SDMXML/schemas/v2_0/structure"}
        cl = [c for c in root.iter(f"{{{ns['s']}}}CodeList") if c.get("id") == "CL_DIM"][0]
        chars = []
        for c in cl.findall("s:Code", ns):
            lab, ind = _indent(c.find("s:Description", ns).text)
            chars.append((int(c.get("value")), lab, ind))
        rx = re.compile(r'concept="(GEO|DIM0|OBS_STATUS)" value="([^"]*)"|<generic:ObsValue value="([^"]*)"')
        values: dict = {}
        geo = dim = val = None
        status = False
        with z.open(data) as f:
            for line in io.TextIOWrapper(f, encoding="utf-8-sig"):
                if "</generic:Series>" in line:
                    if geo is not None and len(geo) in (2, 4):
                        values.setdefault(geo, {})[int(dim)] = None if status else float(val)
                    geo = dim = val = None
                    status = False
                    continue
                m = rx.search(line)
                if not m:
                    continue
                if m.group(3) is not None:
                    val = m.group(3)
                elif m.group(1) == "GEO":
                    geo = m.group(2)
                elif m.group(1) == "DIM0":
                    dim = m.group(2)
                else:
                    status = True
    return Profile(sorted(chars), values)


def read_2021_pop2016(paths: tuple[Path, ...] = (RAW_2021, RAW_2021_PR)) -> dict[str, float]:
    out: dict[str, float] = {}
    for path in paths:
        with zipfile.ZipFile(path) as z:
            member = [n for n in z.namelist() if n.endswith("_English_CSV_data.csv")][0]
            with z.open(member) as f:
                df = pd.read_csv(f, encoding="latin-1", dtype=str, keep_default_na=False,
                                 usecols=["ALT_GEO_CODE", "CHARACTERISTIC_ID", "CHARACTERISTIC_NAME", "C1_COUNT_TOTAL"])
        d = df[df["CHARACTERISTIC_ID"] == "2"]
        if set(d["CHARACTERISTIC_NAME"]) != {"Population, 2016"}:
            raise ValueError(f"{path.name}: characteristic 2 is not 'Population, 2016'")
        out.update({cd: float(v) for cd, v in zip(d["ALT_GEO_CODE"], d["C1_COUNT_TOTAL"])})
    return out


def merge_profiles(cd: Profile, pr: Profile, what: str) -> Profile:
    """The census-division profile with the Canada/provinces values added (same characteristics required)."""
    if [(lab, ind) for _, lab, ind in cd.chars] != [(lab, ind) for _, lab, ind in pr.chars]:
        raise ValueError(f"{what}: the Canada/provinces profile has other characteristics than the census-division one")
    if set(cd.values) & set(pr.values):
        raise ValueError(f"{what}: geographic codes in both profiles")
    by_label = {cid_pr: cid_cd for (cid_cd, _, _), (cid_pr, _, _) in zip(cd.chars, pr.chars)}
    values = dict(cd.values)
    for geo, v in pr.values.items():
        values[geo] = {by_label[c]: x for c, x in v.items()}
    return Profile(cd.chars, values)


def read(key: str) -> Profile:
    path = RAW / FILES[key]
    if key == "2016":
        return merge_profiles(read_2016(path), read_2016(RAW / FILES_PR[key]), key)
    if key in ("2011c", "2011n"):
        return merge_profiles(read_2011(path), read_2011(RAW / FILES_PR[key], "101", 2), key)
    p = read_sdmx(path)
    if key == "1996":
        if COUNTRY_ID in p.values:
            raise ValueError("1996: unexpected geography 01")
        p.values[COUNTRY_ID] = p.values.pop(COUNTRY_ID_1996)
    return p


def have_raw() -> bool:
    return (RAW_2021.is_file() and RAW_2021_PR.is_file()
            and all((RAW / f).is_file() for f in list(FILES.values()) + list(FILES_PR.values())))


def catalog() -> dict[str, str]:
    """{region_id: level} of the CA2021 geometry (census divisions, provinces and territories, Canada)."""
    out: dict[str, str] = {}
    for level in LEVELS:
        reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}_{level}.regions.csv", dtype=str)
        for rid in reg.loc[reg["level"] == level, "region_id"]:
            if rid in out:
                raise ValueError(f"region_id {rid} in two levels")
            out[rid] = level
    return out


def unchanged_divisions(profiles: dict[str, Profile], regions: list[str]) -> tuple[dict, dict]:
    """{key: set of CA2021 divisions usable for that release} and {key: {cd: reason}} for the others."""
    prev_on_next = {"2021": read_2021_pop2016()}
    own = {}
    for key, (lab_own, lab_prev) in POP_LABELS.items():
        p = profiles[key]
        c_own, c_prev = p.find(lab_own), p.find(lab_prev)
        own[key] = {cd: v[c_own] for cd, v in p.values.items()}
        prev_on_next[key] = {cd: v[c_prev] for cd, v in p.values.items()}
    ok, why = {}, {}
    for key in ("2016", "2011c", "2006", "2001", "1996"):
        good, bad = set(), {}
        for cd in regions:
            k, reason = key, None
            while k != "2021":
                nxt = NEXT[k]
                a, b = own[k].get(cd), prev_on_next[nxt].get(cd)
                if a is None:
                    reason = f"no division {cd} in the {YEAR_OF[k]} census"
                elif b is None:
                    reason = f"no division {cd} in the {2021 if nxt == '2021' else YEAR_OF[nxt]} census"
                elif a != b:
                    reason = (f"{YEAR_OF[k]} population {a:.0f} republished as {b:.0f} on the "
                              f"{2021 if nxt == '2021' else YEAR_OF[nxt]} boundaries")
                if reason:
                    break
                k = nxt
            if reason:
                bad[cd] = reason
            else:
                good.add(cd)
        ok[key], why[key] = good, bad
    ok["2011n"], why["2011n"] = ok["2011c"], why["2011c"]
    return ok, why


def partition(p: Profile, kind: str, total_label, extra) -> tuple[int, list[tuple[int, str]], str | None]:
    """(total cid, [(cid, category)], residual name or None)."""
    if isinstance(total_label, tuple):          # (label, label of the first child): picks one of repeated blocks
        cands = [c for c in p.order if p.label[c] == total_label[0]]
        cands = [c for c in cands if p.children(c) and p.label[p.children(c)[0]] == total_label[1]]
        if len(cands) != 1:
            raise ValueError(f"block '{total_label}': {len(cands)} matches")
        total = cands[0]
    elif total_label is not None:
        total = p.find(total_label)
    if kind == "leaves":
        items = p.leaves(total)
    elif kind == "depth1":
        items = p.depth1(total)
    elif kind == "node_leaves":
        node = [c for c in p.depth1(total) if p.label[c] == extra]
        if len(node) != 1:
            raise ValueError(f"node '{extra}' not found under '{p.label[total]}'")
        items = p.leaves(node[0])
        total = node[0]
    elif kind == "combined":
        first, node_label = extra
        d1 = {p.label[c]: c for c in p.depth1(total)}
        if not set(first) | {node_label} <= set(d1):
            raise ValueError(f"'{p.label[total]}': first level {sorted(d1)}")
        items = [d1[first[0]]] + p.leaves(d1[node_label]) + [d1[x] for x in first[1:]]
    elif kind == "suffix":
        # 2001: the origins are not indented under the total; the block is the run of rows after it named
        # "<origin> - Total/Single/Multiple responses" (some published with a missing space, e.g. "Slovak- Single").
        items = []
        for c in p.order[p.order.index(total) + 1:]:
            if not re.search(r"\s?- (Total|Single|Multiple) responses$", p.label[c]):
                break
            if p.label[c].endswith(extra) and not p.label[c].startswith("Total population"):
                items.append(c)
    elif kind == "depth1_rest":
        return total, [(c, p.label[c]) for c in p.depth1(total)], extra
    else:
        raise ValueError(kind)
    return total, [(c, p.label[c]) for c in items], None


def combined_2016(p: Profile) -> tuple[int, list[tuple[int, str]]]:
    """2016 as the 2021 COMBINED mode: immigrant status block items + leaves of the place-of-birth block."""
    status = p.find("Total - Immigrant status and period of immigration for the population in private households - 25% sample data")
    pob = p.find("Total - Selected places of birth for the immigrant population in private households - 25% sample data")
    d1 = {p.label[c]: c for c in p.depth1(status)}
    items = [d1["Non-immigrants"]] + p.leaves(pob) + [d1["Non-permanent residents"]]
    return status, [(c, p.label[c]) for c in items]


def transform(profiles: dict[str, Profile] | None = None) -> tuple[pd.DataFrame, dict]:
    """(df, labels). Extra diagnostics in transform.changed / transform.low_coverage after the call."""
    profiles = profiles or {k: read(k) for k in FILES}
    level_of = catalog()
    regions = list(level_of)
    ok, why = unchanged_divisions(profiles, regions)
    rows, labels, low, zero, nhs_rest = [], {}, [], [], []
    for key, specs in SPECS.items():
        p, year = profiles[key], YEAR_OF[key]
        for layer, variable, kind, total_label, extra in specs:
            if kind == "combined2016":
                total, items, rest = *combined_2016(p), None
            else:
                total, items, rest = partition(p, kind, total_label, extra)
            cats = [lab for _, lab in items] + ([rest] if rest else [])
            if len(set(cats)) != len(cats):
                raise ValueError(f"{year} {variable}: duplicate categories")
            for cat in cats:
                en = cat[:-len(TOTAL_SUFFIX_2001)] if kind == "suffix" else cat
                labels.setdefault(variable, {})[cat] = en
            multiple = variable in MULTIPLE
            for rid in regions:
                v = p.values.get(rid)
                base = dict(region_id=rid, level=level_of[rid], boundary_version=VERSION, year=year, layer=layer,
                            variable=variable, source_id=SOURCE_ID)
                cells = None if v is None or rid not in ok[key] else [v.get(c) for c, _ in items]
                tot = None if cells is None else v.get(total)
                if cells is None or tot is None or any(x is None for x in cells) or tot <= 0 or sum(cells) <= 0:
                    if cells is not None and tot is not None and None not in cells:
                        zero.append((year, variable, rid))      # published total 0, or every item rounded to 0
                    rows.append(dict(base, category=schema.NO_DATA_CATEGORY, value=None, share=None))
                    continue
                vals = dict(zip([lab for _, lab in items], cells))
                if rest:
                    r = tot - sum(cells)
                    if r < -max(0.01 * tot, 4 * (len(cells) + 1)):
                        raise ValueError(f"{year} {variable} {rid}: listed {sum(cells)} > total {tot}")
                    vals[rest] = max(r, 0.0)
                elif key in NHS_KEYS and not multiple and tot - sum(cells) > 0:
                    vals[NHS_REST] = tot - sum(cells)
                    labels.setdefault(variable, {})[NHS_REST] = NHS_REST
                    nhs_rest.append((variable, rid, (tot - sum(cells)) / tot))
                denom = sum(vals.values())
                nonzero = sum(1 for x in vals.values() if x)
                if not multiple and abs(denom - tot) > max(0.01 * tot, 4 * (nonzero + 1), 4 * (len(vals) + 1)):
                    raise ValueError(f"{year} {variable} {rid}: leaves {denom} vs total {tot}")
                if multiple and denom < 0.7 * tot:
                    low.append((year, rid, round(denom / tot, 3)))
                rows += [dict(base, category=c, value=x, share=x / denom) for c, x in vals.items() if x]
    transform.changed = why
    transform.low_coverage = low
    transform.zero_total = zero
    transform.nhs_rest = nhs_rest
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return df, labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows")
    print(d.groupby(["year", "variable"])["region_id"].nunique().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
