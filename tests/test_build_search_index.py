"""Place-search index of the development levels (pipeline/build_search_index.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import build_search_index as bsi  # noqa: E402


class FakeContext(bsi.Context):
    def __init__(self):
        self.countries = {"DE": "Germany", "XK": "Kosovo"}
        self.nuts = {"DE212": "Munich", "XK0": "Kosovo"}
        self.states = {"06": "California"}
        self.provinces = {}
        self.itl = {}


SQUARE = {"type": "Polygon", "coordinates": [[[11.0, 48.0], [11.5, 48.0], [11.5, 48.25], [11.0, 48.0]]]}


def test_rows_names_context_and_bbox():
    gj = {"features": [
        {"properties": {"region_id": "DE_09162000", "level": "LAU", "name": "München, Landeshauptstadt",
                        "country": "DE", "nuts3": "DE212"}, "geometry": SQUARE},
        {"properties": {"region_id": "06037", "level": "county", "name": "Los Angeles", "state_fp": "06"},
         "geometry": SQUARE},
        {"properties": {"region_id": "XK0", "level": "NUTS2", "name": "Kosovo"}, "geometry": SQUARE},
        {"properties": {"region_id": "x", "level": "LAU", "name": ""}, "geometry": SQUARE},   # no name: skipped
        {"properties": {"region_id": "y", "level": "LAU", "name": "Nowhere"}, "geometry": None},  # no geometry
    ]}
    ctx = FakeContext()
    eu = bsi.entries("europe_LAU", gj, ctx)
    assert eu[0] == [0, "München, Landeshauptstadt", "", "Munich, Germany", 11.0, 48.0, 11.5, 48.25]
    assert eu[2][3] == ""            # a region named like its country gets no "Kosovo, Kosovo"
    assert len(eu) == 3
    assert bsi.entries("us_county", gj, ctx)[1][3] == "California, United States"


def test_english_name_first_official_name_kept():
    gj = {"features": [{"properties": {"region_id": "DE21", "level": "NUTS2", "name": "Oberbayern",
                                       "name_en": "Upper Bavaria"}, "geometry": SQUARE}]}
    assert bsi.entries("europe_NUTS2", gj, FakeContext())[0][1:4] == ["Upper Bavaria", "Oberbayern", "Germany"]
