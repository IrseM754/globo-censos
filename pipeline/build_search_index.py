r"""Region search index of each development level, for the map's place search (find "my town" by name).

Reads   web/public/dev/<file>.geojson   (pipeline/build_dev_geojson.py)
Writes  web/public/dev/<file>.search.json, fetched by the web only when the viewer first uses the search box

One row per named feature: [feature index, name, other name, context, west, south, east, north]; the context is
an index into the file's list of distinct contexts (`contexts`), which keeps the largest index (LAU) small.
  - feature index = the tile feature id and the index in <file>.props.json (build_dev_tiles.py), so the web can
    select the region it found;
  - name = the display name the panel uses (`name_en`, else `name`); other name = the official name when it
    differs, so a search for "München" or "Munich" finds the same region;
  - context = where the region lies, to tell apart regions with the same name ("Springfield"): its parent unit
    (NUTS 3 or NUTS 2 region, U.S. state, Canadian province, UK ITL 1 region) and its country, from the boundary
    catalogues in data/boundaries/ and the English country names of the Eurostat file already used by the pipeline
    (eurostat_migr_pop1ctz, `citizen` labels);
  - bounding box in degrees, rounded to 0.001 (about 100 m), to fly to the region.
No figure of any map mode is in the index; it is navigation only.

Usage:
  .venv\Scripts\python.exe pipeline/build_search_index.py [file stem ...]   (default: every level GeoJSON)
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "web" / "public" / "dev"
SKIP = {"world_admin0", "world_lakes", "world_borders", "us_states"}
COUNTRY_LABELS = schema.RAW_DIR / "europa" / "eurostat_migr_pop1ctz" / "migr_pop1ctz.json"
EUROSTAT_CODE = {"GR": "EL", "GB": "UK"}
# Area of a file stem -> the country shown when the features carry none.
AREA_COUNTRY = {"us": "United States", "canada": "Canada", "uk": "United Kingdom"}


def catalog(name: str, level: str | None = None) -> dict[str, str]:
    """region_id -> display name (name_en, else name) of a boundary catalogue."""
    path = schema.BOUNDARIES_DIR / f"{name}.regions.csv"
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as f:
        return {r["region_id"]: (r.get("name_en") or r["name"]).strip()
                for r in csv.DictReader(f) if level is None or r["level"] == level}


def country_names() -> dict[str, str]:
    if not COUNTRY_LABELS.is_file():
        return {}
    j = json.loads(COUNTRY_LABELS.read_text(encoding="utf-8"))
    return {k: v.rstrip("*").strip() for k, v in j["dimension"]["citizen"]["category"]["label"].items()}


class Context:
    """Parent unit and country of a feature, from the catalogues (loaded once)."""

    def __init__(self) -> None:
        self.countries = country_names()
        self.nuts = catalog("NUTS2024")
        self.nuts.update({k: v for k, v in catalog("NUTS2021").items() if k not in self.nuts})
        self.states = catalog("CB2024_state")
        self.provinces = catalog("CA2021_province")
        self.itl = catalog("UKITL2021")

    def country(self, code: str | None) -> str:
        if not code:
            return ""
        return self.countries.get(EUROSTAT_CODE.get(code, code)) or self.nuts.get(code) or code

    def of(self, stem: str, p: dict) -> str:
        area = stem.split("_", 1)[0]
        parent = ""
        if area == "us":
            parent = self.states.get(str(p.get("state_fp") or ""), "")
        elif area == "canada":
            parent = self.provinces.get(str(p.get("pruid") or ""), "")
        elif area == "uk":
            parent = self.itl.get(str(p.get("itl1") or ""), "")
        else:
            rid, level = str(p.get("region_id") or ""), p.get("level")
            if p.get("nuts3"):
                parent = self.nuts.get(str(p["nuts3"]), "")
            elif level == "NUTS3":
                parent = self.nuts.get(rid[:4], "")
        country = AREA_COUNTRY.get(area) or self.country(p.get("country") or self._nuts_country(p))
        if p.get("level") == "NUTS0":
            country = ""
        if parent == country:
            parent = ""
        return ", ".join(x for x in (parent, country) if x and x != display_name(p))

    @staticmethod
    def _nuts_country(p: dict) -> str | None:
        rid = str(p.get("region_id") or "")
        return rid[:2] if str(p.get("level", "")).startswith("NUTS") else None


def display_name(p: dict) -> str:
    return str(p.get("name_en") or p.get("name") or "").strip()


def bbox(geometry: dict | None) -> list[float] | None:
    if not geometry:
        return None
    xs, ys = [], []

    def walk(c):
        if c and isinstance(c[0], (int, float)):
            xs.append(c[0])
            ys.append(c[1])
        else:
            for x in c:
                walk(x)

    walk(geometry.get("coordinates") or [])
    if not xs:
        return None
    return [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)]


def entries(stem: str, gj: dict, ctx: Context) -> list[list]:
    rows = []
    for i, f in enumerate(gj["features"]):
        p = f.get("properties") or {}
        name = display_name(p)
        box = bbox(f.get("geometry"))
        if not name or box is None:
            continue
        other = str(p.get("name") or "").strip()
        rows.append([i, name, other if other and other != name else "", ctx.of(stem, p), *box])
    return rows


def write(stem: str, gj: dict, ctx: Context | None = None) -> int:
    rows = entries(stem, gj, ctx or Context())
    contexts: dict[str, int] = {}
    for r in rows:
        r[3] = contexts.setdefault(r[3], len(contexts))
    (DEV / f"{stem}.search.json").write_text(json.dumps({"v": 2, "contexts": list(contexts), "rows": rows},
                                                        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(rows)


def main(argv: list[str]) -> int:
    stems = argv or sorted(p.stem for p in DEV.glob("*.geojson") if p.stem not in SKIP)
    ctx = Context()
    for stem in stems:
        gj = json.loads((DEV / f"{stem}.geojson").read_text(encoding="utf-8"))
        n = write(stem, gj, ctx)
        print(f"{stem}: {n} regions, {(DEV / f'{stem}.search.json').stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
