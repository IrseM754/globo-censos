"""UK "nation" level (England, Wales, Scotland, Northern Ireland; QUESTIONS.md Q122, interim option A).

The UK has no single census (England and Wales: ONS 2021; Scotland: NRS 2022; Northern Ireland: NISRA 2021), so the
"Countries" view shows the four nations, each with its own source; no UK-wide figure is built by summing censuses.

Region ids are the official ONS GSS country codes; geometry: ONS Countries (December 2023) Boundaries UK BGC
(pipeline/download_boundaries_uk.py -> data/boundaries/UKCTRY2023.*).

Wales, Scotland and Northern Ireland are each exactly one ITL1 unit (TLL, TLM, TLN; the ITL1 rows of every UK source
are already the published whole-nation figures, e.g. W92000004 in the Nomis "regions" geography), so their nation rows
are the same published figures re-coded (`nation_rows`). England is NOT an ITL1 unit: its rows come only from an
England total as published by the source (e.g. Nomis "countries" geography E92000001); the regions or local
authorities are never summed. A source without a published England figure leaves England as 'no data'.
"""
from __future__ import annotations

import pandas as pd

import schema

VERSION, LEVEL = "UKCTRY2023", "nation"
ENGLAND, WALES, SCOTLAND, NORTHERN_IRELAND = "E92000001", "W92000004", "S92000003", "N92000002"
NATIONS = (ENGLAND, WALES, SCOTLAND, NORTHERN_IRELAND)
# ITL1 unit that is a whole nation -> nation code (England = 9 ITL1 regions, never derived from them)
ITL1_NATION = {"TLL": WALES, "TLM": SCOTLAND, "TLN": NORTHERN_IRELAND}


def nation_rows(df: pd.DataFrame, england: pd.DataFrame | None = None) -> pd.DataFrame:
    """Nation-level rows of a source (common format), to be appended to its rows `df`:

    - Wales, Scotland, Northern Ireland: the source's ITL1 rows of TLL/TLM/TLN re-coded (including their 'no data');
    - England: `england` (rows already coded E92000001 / nation / UKCTRY2023, from the published England total) or,
      for each (layer, variable, year) of the ITL1 rows not in it, 'no data'."""
    keys = ["layer", "variable", "year", "source_id"]
    itl = df[df["level"] == "ITL1"]
    rec = itl[itl["region_id"].isin(ITL1_NATION)]
    rec = rec.assign(region_id=rec["region_id"].map(ITL1_NATION), level=LEVEL, boundary_version=VERSION)
    eng = england if england is not None else pd.DataFrame(columns=schema.COLUMNS)
    if len(eng) and (set(eng["region_id"]) != {ENGLAND} or set(eng["level"]) != {LEVEL}
                     or set(eng["boundary_version"]) != {VERSION}):
        raise ValueError("england rows must be E92000001 at the nation level")
    done = set(map(tuple, eng[keys].drop_duplicates().values))
    nod = [dict(region_id=ENGLAND, level=LEVEL, boundary_version=VERSION, year=year, layer=layer, variable=variable,
                category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=sid)
           for layer, variable, year, sid in itl[keys].drop_duplicates().itertuples(index=False)
           if (layer, variable, year, sid) not in done]
    parts = [schema.coerce(x) for x in (rec, eng, pd.DataFrame(nod, columns=schema.COLUMNS)) if len(x)]
    return pd.concat(parts, ignore_index=True) if parts else schema.coerce(pd.DataFrame(columns=schema.COLUMNS))


def england_rows(total: int, values: dict[str, int], layer: str, variable: str, year: int,
                 source_id: str) -> list[dict]:
    """Common-format rows (non-zero categories) of England from its published total and category counts."""
    return [dict(region_id=ENGLAND, level=LEVEL, boundary_version=VERSION, year=year, layer=layer, variable=variable,
                 category=c, value=v, share=v / total, source_id=source_id) for c, v in values.items() if v]
