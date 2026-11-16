# PROGRESS

Estados: `[ ]` pendiente · `[x]` hecha · `[~]` en curso · **BLOQUEADA** (ver QUESTIONS.md) · **ATASCADA** (falló 3 veces; motivo al lado).
Elige siempre la primera tarea pendiente que no esté bloqueada ni atascada, respetando el orden de fases salvo que una fase esté bloqueada entera.

## Fase 0 — Preparación
- [x] Estructura del repositorio, CLAUDE.md, PROGRESS.md, QUESTIONS.md, avisos, permisos y turno nocturno (configuración inicial)
- [ ] Crear `.venv` con pandas, geopandas, pyarrow, requests, pytest; `requirements.txt`
- [x] `.gitignore` básico (.venv, node_modules, tiles/*.pmtiles, logs/); ampliar con data/raw grandes cuando existan
- [x] Hook pre-commit: bloquea commits en main y ejecuta `pipeline/validate.py` cuando exista
- [ ] Comprobar la ruta de tippecanoe (Docker o WSL) y documentarla en CLAUDE.md
- [ ] Node.js disponible (BLOQUEADA hasta respuesta Q1)

## Fase 1 — Esqueleto técnico
- [ ] Esquema del formato común (`pipeline/schema.py`) y `pipeline/validate.py` con tests
- [ ] Hook de git pre-commit que ejecuta el validador
- [ ] `pipeline/build_tiles.py`: geometría + datos → GeoJSON → PMTiles
- [ ] `web/`: Vite + TS + MapLibre en modo globo cargando un PMTiles de prueba
- [ ] Prueba de punta a punta con un único país pequeño

## Fase 2 — Norteamérica
- [ ] EE. UU.: fronteras de condados (Census TIGER/cartographic boundary) + SOURCE.md
- [ ] EE. UU.: ACS 5 años por condado — raza/etnia (B03002)
- [ ] EE. UU.: ACS — ascendencia (B04006)
- [ ] EE. UU.: ACS — lengua hablada en casa (C16001/B16001)
- [ ] EE. UU.: U.S. Religion Census 2020 por condado (comprobar licencia de descarga)
- [ ] Canadá: fronteras de divisiones censales 2021
- [ ] Canadá: censo 2021 — origen étnico por CD
- [ ] Canadá: censo 2021 — lengua materna por CD
- [ ] Canadá: censo 2021 — religión por CD

## Fase 3 — Interfaz estilo mapa de estrategia
- [ ] Paleta de colores por categoría (estable entre regiones)
- [ ] Relleno por mayoritaria + rayado de la secundaria si supera el umbral (15 % configurable)
- [ ] Gris rayado para "sin datos"
- [ ] Selector de capa (Cultura / Religión / Lengua) y de variable cuando haya varias
- [ ] Panel al hacer clic: desglose completo, variable, año, fuente (enlace)
- [ ] Leyenda y control del umbral

## Fase 4 — Europa: fronteras y Eurostat
- [ ] Fronteras NUTS (GISCO), versión vigente + SOURCE.md
- [ ] Eurostat: población por nacionalidad (NUTS2/3 donde exista)
- [ ] Eurostat: población por país de nacimiento
- [ ] Integrar en las teselas y la interfaz (capa Cultura, variable indicada)

## Fase 5 — Europa censo por censo (máx. ~2 h por país)
Orden: Balcanes, bálticos, Europa central y del este, Reino Unido, Irlanda, Suiza, Finlandia; después el resto.
- [ ] Estonia · [ ] Letonia · [ ] Lituania
- [ ] Eslovenia · [ ] Croacia · [ ] Bosnia y Herzegovina · [ ] Serbia · [ ] Montenegro · [ ] Macedonia del Norte · [ ] Albania · [ ] Kosovo · [ ] Bulgaria · [ ] Rumanía
- [ ] Polonia · [ ] Chequia · [ ] Eslovaquia · [ ] Hungría
- [ ] Reino Unido (Inglaterra y Gales / Escocia / Irlanda del Norte) · [ ] Irlanda
- [ ] Suiza · [ ] Finlandia

## Fase 6 — Automatización de actualizaciones
- [ ] Detección de versiones nuevas por fuente (ETag/fecha/versión de API)
- [ ] GitHub Actions programado: descargar → transformar → validar → teselas → PR (requiere remoto: preguntar)

## Fase 7 — Pulido y lanzamiento
- [ ] Rendimiento, accesibilidad, móvil
- [ ] Página "Fuentes y metodología"
- [ ] Despliegue (preguntar plataforma)

---

## Registro de sesiones
<!-- Añadir al final: ### AAAA-MM-DD HH:MM — sesión N · tareas · commits · problemas -->
### 2026-11-16 — configuración inicial (interactiva)
- Creado el repositorio, documentos de trabajo, avisos ntfy, permisos y turno nocturno.
