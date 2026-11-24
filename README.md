# Orbis Gentium

An interactive flat world map (Mercator), in the style of Paradox grand-strategy map modes, that shows official census
data for Europe, the United States and Canada. The user switches between **map modes** with buttons;
there is no automatic hierarchy or hidden fallback between variables.

Planned variables: place of birth, ethnicity, nationality/citizenship, language, religion. A mode is shown
only where an official source publishes that exact variable; elsewhere the region is drawn hatched grey.
If a country publishes several variables of the same kind (for example U.S. race/ethnicity *and* ancestry),
each one is its own independent mode. Where a country has several geographic levels (for example U.S.
counties and states) they can be switched manually, with one marked as the default.

Each region is coloured by its largest category and hatched with the colour of the second one once it passes
an activation threshold (10 % by default), with hatching that grows progressively with its share. Clicking a
region opens a panel with the full breakdown exactly as published, the reference year and the source.

> Status: work in progress. The data pipeline, the world map and the map-mode interface exist; vector tiles (PMTiles) and deployment are pending.

## Core rule: no hand-typed numbers

Every figure comes from a file downloaded from an official source, stored under `data/raw/<country>/<source>/`
next to a `SOURCE.md` (URL, download date, licence, reference year), and is produced by a reproducible script.
Category names are kept exactly as the census publishes them; gaps are marked with the category `no data` and
are never estimated.

## Repository layout

```
data/raw/<country>/<source>/   downloaded files as published + SOURCE.md
data/processed/                common long format (Parquet/CSV)
data/boundaries/               geometries and region catalogues (NUTS, counties, census divisions)
config/categories.yaml         original and English names of every category
pipeline/                      download_*.py, transform_*.py, validate.py, build_tiles.py
tests/                         pytest suite
tiles/                         generated PMTiles (not versioned)
web/                           Vite + TypeScript + MapLibre GL (Mercator projection)
scripts/                       Windows helper scripts
```

### Common data format

One row per region × layer × category, with columns `region_id`, `level`, `boundary_version`, `year`, `layer`,
`variable`, `category`, `value`, `share`, `source_id`. Each `(layer, variable)` pair is an independent map mode.
See `pipeline/schema.py`.

## Running

Python 3.12 in a virtual environment (Windows shown; adapt paths elsewhere):

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# validate all processed data (shares sum to 1, region codes, duplicates, source files, categories)
.venv\Scripts\python.exe pipeline\validate.py

# tests
.venv\Scripts\python.exe -m pytest
```

Typical flow for a source: `pipeline/download_*.py` → `pipeline/transform_*.py` → `pipeline/validate.py` →
`pipeline/build_tiles.py`. Building PMTiles needs [tippecanoe](https://github.com/felt/tippecanoe)
(on Windows via Docker); `build_tiles.py --geojson-only` produces GeoJSON without it.

New releases of the sources are detected with `pipeline/check_updates.py`: cheap probes per source
(`config/update_checks.yaml`: PxWeb "updated" dates, Eurostat/Nomis/FSO update fields, HTTP ETag/Last-Modified,
the set of data-file links on a release page) compared with the fingerprints recorded in `data/update_state.json`.
`--record` stores the new fingerprints; `--exit-code` exits with 3 when a source changed (for automation). A change
means "re-run that source's download and transform scripts and review the release"; nothing is applied automatically.

Web app (Node.js and npm):

```
cd web
npm install
npm run dev      # development server
npm run build    # type-check and production build
```

All interface text lives in `web/src/i18n/en.json`.

## Sources and licences

Each source has its own `SOURCE.md` with the exact URL, download date, licence and reference year:

- U.S. Census Bureau, ACS 5-year Table-Based Summary File: [`data/raw/eeuu/acs5_2024`](data/raw/eeuu/acs5_2024/SOURCE.md)
- ASARB, 2020 U.S. Religion Census (figures shown citing ASARB; raw workbooks not redistributed): [`data/raw/eeuu/asarb_usrc2020`](data/raw/eeuu/asarb_usrc2020/SOURCE.md)
- U.S. Census Bureau, cartographic boundary files: [`data/raw/eeuu/census_cb`](data/raw/eeuu/census_cb/SOURCE.md)
- Statistics Canada, 2021 cartographic boundary files: [`data/raw/canada/statcan_cbf2021`](data/raw/canada/statcan_cbf2021/SOURCE.md)
- Eurostat, 2021 Census country of birth (`cens_21cob_r3`): [`data/raw/europa/eurostat_cens_21cob_r3`](data/raw/europa/eurostat_cens_21cob_r3/SOURCE.md)
- Eurostat, 2021 Census citizenship (`cens_21ctz_r3`): [`data/raw/europa/eurostat_cens_21ctz_r3`](data/raw/europa/eurostat_cens_21ctz_r3/SOURCE.md)
- GISCO, NUTS boundaries: [`data/raw/europa/gisco`](data/raw/europa/gisco/SOURCE.md)
- Wikidata, English region labels: [`data/raw/wikidata/nuts_labels`](data/raw/wikidata/nuts_labels/SOURCE.md)
