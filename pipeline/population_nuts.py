"""Shared helper for the F2 population files: NUTS 3 and NUTS 2 totals as sums of LAU 2024 units.

LAU units nest exactly in NUTS 3 regions (GISCO LAU 2024 -> NUTS 2024 table,
data/boundaries/LAU2024.nuts2024.csv), and NUTS 3 regions in NUTS 2, so a sum of published municipal totals is the
exact total of the larger region: nothing is split or estimated. Used only when every LAU unit of the country has a
published total (the callers check that first), so no NUTS region is a partial sum.
"""
from __future__ import annotations

import pandas as pd

import schema


def lau_nuts3(prefix: str) -> dict[str, str]:
    """{LAU 2024 id: NUTS 3 code} for the LAU units whose id starts with `prefix` (e.g. "NL_")."""
    links = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    links = links[links["lau_id"].str.startswith(prefix)]
    return dict(zip(links["lau_id"], links["nuts3"]))


def nuts_sums(lau_values: dict[str, float], links: dict[str, str]) -> list[tuple[str, str, float]]:
    """[(region_id, level, total)] for every NUTS 3 and NUTS 2 region holding the given LAU units."""
    missing = sorted(set(lau_values) - set(links))
    if missing:
        raise SystemExit(f"LAU units without a NUTS 3 region: {missing[:10]}")
    n3: dict[str, float] = {}
    for lau_id, v in lau_values.items():
        n3[links[lau_id]] = n3.get(links[lau_id], 0.0) + v
    n2: dict[str, float] = {}
    for nid, v in n3.items():
        n2[nid[:4]] = n2.get(nid[:4], 0.0) + v
    return ([(r, "NUTS3", v) for r, v in sorted(n3.items())]
            + [(r, "NUTS2", v) for r, v in sorted(n2.items())])
