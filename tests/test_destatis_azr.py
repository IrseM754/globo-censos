"""Germany, Central Register of Foreigners 2025 (transform_destatis_azr.py)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import schema  # noqa: E402
import transform_destatis_azr as t  # noqa: E402


def test_levels_and_categories():
    df, labels = t.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"foreign_citizenship_country"}
    per = d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict()
    assert per == {"NUTS0": 1, "NUTS2": 38, "NUTS3": 393}   # 390 Kreise + 3 derived groups (Q65 = B)
    de = d[d["region_id"] == "DE"]
    assert len(de) > 180 and "Türkei" in set(de["category"])
    assert t.OTHER not in set(de["category"])
    # regions: 5 published citizenships plus the rest of the total
    assert d[d["level"] == "NUTS3"].groupby("region_id").size().max() == 6
    assert abs(d.groupby("region_id")["share"].sum() - 1).max() < 1e-9
    # Kreise only published together and the Saarland Kreise: no data at NUTS 3, never split
    nd = set(df.loc[(df["category"] == schema.NO_DATA_CATEGORY) & (df["level"] == "NUTS3")
                    & df["region_id"].str.startswith("DE"), "region_id"])
    assert nd == {"DE731", "DE734", "DE402", "DE40G"} | {f"DEC0{i}" for i in range(1, 7)}
    assert "DEC0" in set(d["region_id"])
    # Q65 = B: each group's published row on the derived union of its Kreise (DEAZR2025)
    derived = d[d["boundary_version"] == t.DERIVED_VERSION]
    assert set(derived["region_id"]) == {"DEAZR-DE731-DE734", "DEAZR-DE402-DE40G",
                                         "DEAZR-" + "-".join(f"DEC0{i}" for i in range(1, 7))}
    saar = d[d["region_id"].str.startswith("DEAZR-DEC0")].set_index("category")["value"]
    assert saar.equals(d[d["region_id"] == "DEC0"].set_index("category")["value"])
    en = labels["foreign_citizenship_country"]
    assert en["Türkei"] == "Türkiye" and en["Syrien"] == "Syria" and en[t.OTHER] == t.OTHER_EN
