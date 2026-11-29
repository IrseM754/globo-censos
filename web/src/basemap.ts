/**
 * Reference basemap drawn over the census colours (user request 2026-11-29: "replicate Zoom Earth's temperature
 * view... topography, cities, rivers, lagoons, lakes and roads, in every map mode"): a discreet monochrome layer on
 * top of the region fills, as Zoom Earth lays its relief, water, roads and place names over the temperature field.
 *
 *   below the region outlines   relief shading (hillshade), built-up areas
 *   above the lakes             water bodies, rivers, roads
 *   on top of everything        country and place names
 *
 * Sources (no API key; attributions shown by MapLibre and on the sources page):
 *   - OpenFreeMap vector tiles (OpenMapTiles schema, OpenStreetMap data, ODbL): water, waterways, roads, land use,
 *     place names; also its fonts for the labels.
 *   - Terrain Tiles on AWS Open Data (Mapzen terrarium encoding: SRTM, GMTED2010, ETOPO1 and others): elevation for
 *     the relief shading.
 * They are only a visual reference: no figure of the map comes from them. Every colour, width and zoom range is a
 * design decision (CLAUDE.md, Q8), gathered here to be easy to change.
 */
import type { ExpressionSpecification, Map as MapLibreMap } from "maplibre-gl";
import { t } from "./i18n.ts";

export const BASEMAP = {
  glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
  vectorTileJson: "https://tiles.openfreemap.org/planet",
  demTiles: "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",
  demMaxZoom: 12,
  fontRegular: ["Noto Sans Regular"],
  fontBold: ["Noto Sans Bold"],
  fontItalic: ["Noto Sans Italic"],
  relief: {
    exaggeration: 0.5,
    shadow: "rgba(0, 0, 0, 0.6)",
    highlight: "rgba(255, 255, 255, 0.22)",
    accent: "rgba(0, 0, 0, 0.3)",
  },
  urban: { color: "#0b1118", opacity: [[8, 0.05], [11, 0.12], [14, 0.16]] as [number, number][] },
  /** Open sea over the relief (the elevation tiles also shade the sea floor): the map's water colour (main.ts). */
  sea: "#1d3f62",
  water: "#28537c",
  river: "#2f5f8d",
  road: "rgba(12, 17, 24, 0.27)",
  label: { color: "#ffffff", halo: "rgba(8, 12, 18, 0.8)", countryColor: "rgba(255, 255, 255, 0.8)" },
};

const VECTOR = "basemap";
const DEM = "basemap-dem";
/** First basemap layer: every region fill and hatch goes below it (main.ts addRegionLayers). */
export const RELIEF_LAYER = "basemap-relief";
const UNDER = [RELIEF_LAYER, "basemap-sea", "basemap-urban"];
const OVER = ["basemap-water", "basemap-rivers", "basemap-roads"];
const LABELS = ["basemap-countries", "basemap-places"];
export const BASEMAP_LAYERS = [...UNDER, ...OVER, ...LABELS];

const zoomRamp = (stops: [number, number][]): ExpressionSpecification =>
  ["interpolate", ["linear"], ["zoom"], ...stops.flat()] as unknown as ExpressionSpecification;
const name: ExpressionSpecification = ["coalesce", ["get", "name:en"], ["get", "name_en"], ["get", "name"]];
const classIn = (...classes: string[]): ExpressionSpecification => ["in", ["get", "class"], ["literal", classes]];

function addSources(map: MapLibreMap): void {
  if (map.getSource(VECTOR)) return;
  map.addSource(VECTOR, { type: "vector", url: BASEMAP.vectorTileJson, attribution: t("attribution.basemap") });
  map.addSource(DEM, {
    type: "raster-dem",
    tiles: [BASEMAP.demTiles],
    tileSize: 256,
    encoding: "terrarium",
    maxzoom: BASEMAP.demMaxZoom,
    attribution: t("attribution.terrain"),
  });
}

/** Relief and built-up areas: call before the region layers' anchor (lakes) exists, right above the world layers. */
export function addBasemapUnder(map: MapLibreMap, before?: string): void {
  addSources(map);
  const r = BASEMAP.relief;
  map.addLayer({
    id: RELIEF_LAYER,
    type: "hillshade",
    source: DEM,
    minzoom: 3,
    paint: {
      "hillshade-exaggeration": r.exaggeration,
      "hillshade-shadow-color": r.shadow,
      "hillshade-highlight-color": r.highlight,
      "hillshade-accent-color": r.accent,
      "hillshade-illumination-anchor": "map",
    },
  }, before);
  map.addLayer({
    id: "basemap-sea",
    type: "fill",
    source: VECTOR,
    "source-layer": "water",
    minzoom: 3,
    filter: ["==", ["get", "class"], "ocean"],
    paint: { "fill-color": BASEMAP.sea },
  }, before);
  map.addLayer({
    id: "basemap-urban",
    type: "fill",
    source: VECTOR,
    "source-layer": "landuse",
    minzoom: 8,
    filter: classIn("residential", "suburb", "neighbourhood", "commercial", "industrial", "retail"),
    paint: { "fill-color": BASEMAP.urban.color, "fill-opacity": zoomRamp(BASEMAP.urban.opacity), "fill-antialias": false },
  }, before);
}

/** Water bodies, rivers and roads, above the region outlines and the lakes. */
export function addBasemapOver(map: MapLibreMap, before?: string): void {
  addSources(map);
  map.addLayer({
    id: "basemap-water",
    type: "fill",
    source: VECTOR,
    "source-layer": "water",
    minzoom: 5,
    // The open sea is the map background; OpenStreetMap's lakes, reservoirs, lagoons and wide rivers go over the regions.
    filter: ["!=", ["get", "class"], "ocean"],
    paint: { "fill-color": BASEMAP.water },
  }, before);
  map.addLayer({
    id: "basemap-rivers",
    type: "line",
    source: VECTOR,
    "source-layer": "waterway",
    minzoom: 5,
    filter: ["all", ["!=", ["get", "brunnel"], "tunnel"],
      ["any", ["==", ["get", "class"], "river"],
        ["all", ["==", ["get", "class"], "canal"], [">=", ["zoom"], 9]],
        ["all", ["==", ["get", "class"], "stream"], [">=", ["zoom"], 11]]]],
    layout: { "line-join": "round", "line-cap": "round" },
    paint: {
      "line-color": BASEMAP.river,
      "line-width": ["interpolate", ["linear"], ["zoom"],
        5, ["match", ["get", "class"], "river", 0.6, 0.3],
        10, ["match", ["get", "class"], "river", 1.4, 0.6],
        14, ["match", ["get", "class"], "river", 3, 1.2]],
    },
  }, before);
  map.addLayer({
    id: "basemap-roads",
    type: "line",
    source: VECTOR,
    "source-layer": "transportation",
    minzoom: 5,
    filter: ["any",
      classIn("motorway", "trunk"),
      ["all", ["==", ["get", "class"], "primary"], [">=", ["zoom"], 7]],
      ["all", ["==", ["get", "class"], "secondary"], [">=", ["zoom"], 9]],
      ["all", ["==", ["get", "class"], "tertiary"], [">=", ["zoom"], 10]],
      ["all", classIn("minor", "service"), [">=", ["zoom"], 12]]],
    layout: { "line-join": "round", "line-cap": "round" },
    paint: {
      "line-color": BASEMAP.road,
      "line-width": ["interpolate", ["linear"], ["zoom"],
        5, ["match", ["get", "class"], ["motorway", "trunk"], 0.4, 0.25],
        10, ["match", ["get", "class"], ["motorway", "trunk"], 1, "primary", 0.8, 0.5],
        14, ["match", ["get", "class"], ["motorway", "trunk"], 2.2, "primary", 1.8, ["secondary", "tertiary"], 1.2, 0.6]],
    },
  }, before);
}

/** Country and place names, on top of every layer. */
export function addBasemapLabels(map: MapLibreMap): void {
  addSources(map);
  const l = BASEMAP.label;
  map.addLayer({
    id: "basemap-countries",
    type: "symbol",
    source: VECTOR,
    "source-layer": "place",
    minzoom: 2.5,
    maxzoom: 6.5,
    filter: ["==", ["get", "class"], "country"],
    layout: {
      "text-field": name,
      "text-font": BASEMAP.fontBold,
      "text-transform": "uppercase",
      "text-letter-spacing": 0.14,
      "text-size": zoomRamp([[3, 10], [6, 13]]),
      "text-max-width": 7,
    },
    paint: { "text-color": l.countryColor, "text-halo-color": l.halo, "text-halo-width": 1.2 },
  });
  map.addLayer({
    id: "basemap-places",
    type: "symbol",
    source: VECTOR,
    "source-layer": "place",
    minzoom: 4,
    filter: ["any",
      ["==", ["get", "class"], "city"],
      ["all", ["==", ["get", "class"], "town"], [">=", ["zoom"], 7]],
      ["all", ["==", ["get", "class"], "village"], [">=", ["zoom"], 10]]],
    layout: {
      "text-field": name,
      "text-font": ["case", ["==", ["get", "capital"], 2], ["literal", BASEMAP.fontBold], ["literal", BASEMAP.fontRegular]],
      "text-size": ["interpolate", ["linear"], ["zoom"],
        4, ["match", ["get", "class"], "city", 10, 9],
        8, ["match", ["get", "class"], "city", 13, "town", 11, 10],
        12, ["match", ["get", "class"], "city", 16, "town", 13, 11]],
      "symbol-sort-key": ["coalesce", ["get", "rank"], 99],
      "text-max-width": 8,
      "text-padding": 3,
    },
    paint: { "text-color": l.color, "text-halo-color": l.halo, "text-halo-width": 1.3 },
  });
}

export function setBasemapVisible(map: MapLibreMap, visible: boolean): void {
  for (const id of BASEMAP_LAYERS) {
    if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
  }
}
