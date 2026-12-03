"""1991 census of Bosnia and Herzegovina, bulletin 233 republished by FZS
(download_fzs_bih_census1991_timeline.py) -> common format: what Bosnia and Herzegovina shows at the first position
of the timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/bih/fzs_census1991_timeline/bilten-233.txt (`pdftotext -raw` of the bulletin)
Writes  <out-dir>/bih_fzs_census1991_timeline.csv and the .labels_en.json sidecar

Tables 1-3 of the bulletin, Republic of Bosnia and Herzegovina (NUTS0 BA), census of 31 March 1991:
  "STANOVNIŠTVO R BIH PREMA IZJAŠNJENJU O NACIONALNOJ PRIPADNOSTI"   -> culture/ethnicity
  "STANOVNIŠTVO R BIH PREMA IZJAŠNJENJU O MATERNJEM JEZIKU"          -> language/mother_tongue
  "STANOVNIŠTVO R BIH PREMA IZJAŠNJENJU O VJERSKOJ PRIPADNOSTI"      -> religion/religion
Every row is one line "LABEL  persons  share in %"; the first row "UKUPNO" is the total (4 377 033 in the three
tables). Checks: the rows add up exactly to the total, and every published share equals 100 * persons / total
rounded to 4 decimals. The tables by municipality (109 municipalities of 1991) are not used: they are not today's
regions and nothing is summed. Their "Muslimani/Srbi/Hrvati" columns come from a different tabulation and are not
mixed with table 1.

`category` = the row label as published (capitals), every declared answer on its own row, including the answers
that do not fit the question (e.g. "KATOLIČKA" in the ethnicity table): nothing is grouped.

Shifted labels. Labels containing Č, Ć or Đ are set in a second font whose text layer is shifted by 29 code points
("0$Ĉ$5," = "MAĐARI", "ý(6," = "ČESI"). `decode` undoes it: "$".."=" -> "A".."Z", and the fixed table SHIFTED for
the five letters with diacritics; a space stays a space. A decoded label must consist of capital letters and spaces
only, otherwise the transform stops. Limit of this reading: a hyphen inside such a label would not survive the text
layer (checked on the PDF content stream for the mother-tongue table on 2026-12-03: no glyph is lost there; the
ethnicity and religion tables could not be checked the same way).

English labels: the bulletin has no English edition; ENGLISH holds plain translations made for this project
(composite answers are translated part by part). They are a proposal: see QUESTIONS.md.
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

SOURCE_ID = "bih/fzs_census1991_timeline"
STEM = "bih_fzs_census1991_timeline"
FILE = schema.RAW_DIR / "bih" / "fzs_census1991_timeline" / "bilten-233.txt"
YEAR = 1991
TABLES = {
    "STANOVNIŠTVO R BIH PREMA IZJAŠNJENJU O NACIONALNOJ PRIPADNOSTI": ("culture", "ethnicity"),
    "STANOVNIŠTVO R BIH PREMA IZJAŠNJENJU O MATERNJEM JEZIKU": ("language", "mother_tongue"),
    "STANOVNIŠTVO R BIH PREMA IZJAŠNJENJU O VJERSKOJ PRIPADNOSTI": ("religion", "religion"),
}
SUBTITLE, HEADER, TOTAL = "PO POPISU 1991. GODINE", "UKUPNO STRUKTURA, U %", "UKUPNO"
ROW = re.compile(r"(.+) (\d+) (\d+),(\d{4})")
PLAIN = re.compile(r"[A-ZŠŽ]+(?:(?: - | |-)[A-ZŠŽ]+)*")
SHIFT = 29
SHIFTED = {"â": "Š", "ä": "Ž", "ý": "Č", "Ĉ": "Đ", "û": "Ć"}
DECODED = re.compile(r"[A-ZŠŽČĆĐ]+(?: [A-ZŠŽČĆĐ]+)*")

# Plain English translations (no official English edition). Ethnicity: word by word; the others: whole label.
ETHNIC_WORDS = {
    "MUSLIMANI": "Muslims", "SRBI": "Serbs", "HRVATI": "Croats", "JUGOSLOVENI": "Yugoslavs", "BOSANCI": "Bosnians",
    "CRNOGORCI": "Montenegrins", "ROMI": "Roma", "ALBANCI": "Albanians", "UKRAJINCI": "Ukrainians",
    "SLOVENCI": "Slovenes", "MAKEDONCI": "Macedonians", "BOŠNJACI": "Bosniaks", "MAĐARI": "Hungarians",
    "ITALIJANI": "Italians", "ČESI": "Czechs", "POLJACI": "Poles", "NIJEMCI": "Germans",
    "HERCEGOVCI": "Herzegovinians", "JEVREJI": "Jews", "RUSI": "Russians", "SLOVACI": "Slovaks", "TURCI": "Turks",
    "RUMUNI": "Romanians", "BUGARI": "Bulgarians", "RUSINI": "Ruthenians", "GRCI": "Greeks",
    "AUSTRIJANCI": "Austrians", "GORANCI": "Gorani", "KATOLICI": "Catholics", "VLASI": "Vlachs",
    "KRAJIŠNICI": "Krajina people",
}
ENGLISH = {
    "ethnicity": {
        "KATOLIČKA": "Catholic (answer given as ethnic affiliation)",
        "PRAVOSLAVNA": "Orthodox (answer given as ethnic affiliation)",
        "ISLAMSKA": "Islamic (answer given as ethnic affiliation)",
        "OSTALE REGIONALNE PRIPADNOSTI": "Other regional affiliations",
        "OSTALI": "Others", "NISU SE IZJASNILI": "Did not declare", "NEPOZNATO": "Unknown",
    },
    "mother_tongue": {
        "BOSANSKI": "Bosnian", "SRPSKOHRVATSKI": "Serbo-Croatian", "SRPSKI": "Serbian", "HRVATSKI": "Croatian",
        "HRVATSKOSRPSKI": "Croato-Serbian", "JUGOSLOVENSKI": "Yugoslav", "ROMSKI": "Romani",
        "KRAJIŠKI": "Krajina speech", "ALBANSKI": "Albanian", "BOŠNJAČKI": "Bosniak",
        "SRPSKOHRVATSKI I HRVATSKOSRPSKI": "Serbo-Croatian and Croato-Serbian", "UKRAJINSKI": "Ukrainian",
        "MUSLIMANSKI": "Muslim (answer given as language)", "BOSANSKOHERCEGOVAČKI": "Bosnian-Herzegovinian",
        "SLOVENAČKI": "Slovenian", "MAKEDONSKI": "Macedonian", "RUMUNSKI": "Romanian", "NJEMAČKI": "German",
        "MAĐARSKI": "Hungarian", "RUSINSKI": "Ruthenian", "ITALIJANSKI": "Italian",
        "ISLAMSKI": "Islamic (answer given as language)", "ČEŠKI": "Czech",
        "HRVATSKOSRPSKI I SRPSKOHRVATSKI": "Croato-Serbian and Serbo-Croatian", "TURSKI": "Turkish",
        "RUSKI": "Russian", "POLJSKI": "Polish", "SLOVAČKI": "Slovak", "CRNOGORSKI": "Montenegrin",
        "PRAVOSLAVNI": "Orthodox (answer given as language)",
        "BOSANSKOSRPSKOHRVATSKI": "Bosnian-Serbo-Croatian", "BUGARSKI": "Bulgarian",
        "BOSANSKOHRVATSKI": "Bosnian-Croatian", "KATOLIČKI": "Catholic (answer given as language)",
        "HRVATSKOBOSANSKI": "Croatian-Bosnian", "HERCEGOVAČKOBOSANSKI": "Herzegovinian-Bosnian",
        "BOSANSKOMUSLIMANSKI": "Bosnian-Muslim", "BOSANSKOSRPSKI": "Bosnian-Serbian", "GRČKI": "Greek",
        "HERCEGBOSANSKI - HRVATSKOSRPSKI": "Herzeg-Bosnian - Croato-Serbian", "JEVREJSKI": "Jewish",
        "SRPSKOHRVATSKI-HRVATSKOSRPSKI-BOSANSKI": "Serbo-Croatian - Croato-Serbian - Bosnian",
        "BOSANSKOROMSKI": "Bosnian-Romani", "SANDŽAČKI": "Sandžak speech",
        "BOSANSKOJUGOSLOVENSKI": "Bosnian-Yugoslav", "DALMATINSKI": "Dalmatian",
        "BOŠNJAČKOSRPSKOHRVATSKI": "Bosniak-Serbo-Croatian", "BOSANSKOHRVATSKOSRPSKI": "Bosnian-Croato-Serbian",
        "ROMSKI BOSANSKI": "Romani Bosnian", "HRVATSKOBOSANSKI-SRPSKI": "Croatian-Bosnian - Serbian",
        "SRPSKOHERCEGOVAČKI": "Serbian-Herzegovinian", "SLOVENSKOHRVATSKI": "Slovenian-Croatian",
        "OSTALI": "Others", "NEPOZNATO": "Unknown", "NEODREĐENO": "Undetermined",
    },
    "religion": {
        "ISLAMSKA": "Islamic", "PRAVOSLAVNA": "Orthodox", "RIMOKATOLIČKA": "Roman Catholic",
        "KATOLIČKA": "Catholic", "SRPSKA": "Serbian (answer given as religion)",
        "GRKOKATOLIČKA": "Greek Catholic", "HRVATSKA": "Croatian (answer given as religion)",
        "PROTESTANTSKA": "Protestant", "ISLAMSKOKATOLIČKA": "Islamic-Catholic",
        "PRIPADNICI PROORIJENTALNIH KULTOVA": "Members of pro-oriental cults", "JUDAISTIČKA": "Judaic",
        "STAROKATOLIČKA": "Old Catholic", "BOSANSKI KATOLICI": "Bosnian Catholics",
        "PRAVOSLAVCI SRBI": "Orthodox Serbs", "SLOBODNA KATOLIČKA": "Free Catholic",
        "PRAVOSLAVNOKATOLIČKA": "Orthodox-Catholic", "KATOLIČKOPRAVOSLAVNA": "Catholic-Orthodox",
        "PRAVOSLAVNOISLAMSKA": "Orthodox-Islamic", "MAKEDONSKA": "Macedonian (answer given as religion)",
        "ISLAMSKA ZAJEDNICA": "Islamic Community", "RUMUNSKA": "Romanian (answer given as religion)",
        "ZIDRA": "Zidra", "KATOLICI MUSLIMANI": "Catholics Muslims", "KATOLICI HRVATI": "Catholics Croats",
        "OSTALE VJEROISPOVIJESTI": "Other religions",
        "VJERNICI KOJI NE PRIPADAJU NIJEDNOJ VJEROISPOVIJESTI": "Believers who belong to no religion",
        "ATEISTI": "Atheists", "NEOPREDIJELJENI": "Undeclared", "NEPOZNATO": "Unknown",
    },
}


def have_raw() -> bool:
    return FILE.exists()


def decode(label: str) -> str:
    """The label as printed: unchanged, or with the shift of the second font undone (see the module docstring)."""
    if PLAIN.fullmatch(label):
        return label
    out = "".join(SHIFTED.get(c) or (c if c == " " else chr(ord(c) + SHIFT)) for c in label)
    if not DECODED.fullmatch(out):
        raise ValueError(f"label {label!r} does not decode to capital letters: {out!r}")
    return out


def english(variable: str, label: str) -> str:
    if label in ENGLISH[variable]:
        return ENGLISH[variable][label]
    if variable == "ethnicity":                                # "SRBI - JUGOSLOVENI", "SRBI CRNOGORCI"
        words = [w if w == "-" else ETHNIC_WORDS[w] for w in label.split(" ")]
        return " ".join(words)
    raise KeyError(f"{variable}: no English label for {label!r}")


def read() -> dict[str, tuple[int, dict[str, int]]]:
    """{table title: (total, {label: persons})}; a table continues on the following pages under the same title."""
    lines = [ln.strip() for ln in FILE.read_text(encoding="utf-8").split("\n")]
    out: dict[str, tuple[int, dict[str, int]]] = {}
    for title in TABLES:
        starts = [i for i, ln in enumerate(lines)
                  if ln == title and lines[i + 1:i + 3] == [SUBTITLE, HEADER]]
        if not starts:
            raise ValueError(f"table {title!r} not found")
        total, values, shares = None, {}, {}
        for start in starts:
            for ln in lines[start + 3:]:
                m = ROW.fullmatch(ln)
                if not m:
                    break                                      # page number: end of this page of the table
                label, v = decode(m[1]), int(m[2])
                if label == TOTAL:
                    if total is not None:
                        raise ValueError(f"{title}: two total rows")
                    total = v
                    continue
                if label in values:
                    raise ValueError(f"{title}: row {label!r} twice")
                values[label], shares[label] = v, int(m[3] + m[4])
        if total is None:
            raise ValueError(f"{title}: no total row")
        for label, v in values.items():                        # published share = 100 * persons / total, 4 decimals
            if abs(v * 1_000_000 / total - shares[label]) > 0.5 + 1e-6:
                raise ValueError(f"{title} {label!r}: {v} of {total} is not {shares[label] / 10000} %")
        out[title] = (total, values)
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    parts = tl.Partitions(SOURCE_ID)
    labels = {}
    tables = read()
    if len({t for t, _ in tables.values()}) != 1:
        raise ValueError(f"totals differ: { {k: t for k, (t, _) in tables.items()} }")
    for title, (layer, variable) in TABLES.items():
        total, values = tables[title]
        parts.add("BA", "NUTS0", "NUTS2024", YEAR, layer, variable, total, values, where=title)
        labels[variable] = {k: english(variable, k) for k, v in values.items() if v}
    return parts.frame(), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
