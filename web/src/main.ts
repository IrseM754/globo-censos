import { Map as MapLibreMap, addProtocol, setWorkerUrl, type StyleSpecification } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
// Vite no sabe por si solo donde queda el worker de MapLibre tras el build (la
// URL que calcula MapLibre en tiempo de ejecucion apunta al chunk equivocado y
// el navegador recibe index.html en su lugar -> "Worker failed to load"). Importarlo
// con `?url` hace que Vite lo empaquete como asset propio con una URL real.
import maplibreWorkerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import { Protocol } from "pmtiles";
import "./style.css";

setWorkerUrl(maplibreWorkerUrl);

// Protocolo pmtiles:// para que MapLibre pueda leer directamente los ficheros
// .pmtiles generados por pipeline/build_tiles.py (sin servidor de teselas).
const protocol = new Protocol();
addProtocol("pmtiles", protocol.tile);

// TODO(Fase 1 fin / Fase 3): cuando pipeline/build_tiles.py pueda generar un
// .pmtiles real (pendiente de que Docker/tippecanoe arranque, ver PROGRESS.md),
// añadir aquí la fuente vectorial pmtiles://<ruta> y las capas de relleno +
// rayado por modo de mapa. De momento solo se comprueba que el globo renderiza.
const style: StyleSpecification = {
  version: 8,
  projection: { type: "globe" },
  sources: {},
  layers: [
    {
      id: "background",
      type: "background",
      paint: { "background-color": "#0a1a2a" },
    },
  ],
};

new MapLibreMap({
  container: "map",
  style,
  center: [10, 35],
  zoom: 0,
  minZoom: 0,
});
