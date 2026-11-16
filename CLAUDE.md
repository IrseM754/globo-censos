# globo-censos

## Objetivo
Web con un globo interactivo (estilo Zoom Earth) que muestra por región tres capas en Europa, EE. UU. y Canadá:

- **Cultura**: origen étnico donde el censo lo publique; si no, nacionalidad o país de nacimiento. El panel indica siempre qué variable es.
- **Religión**.
- **Lengua**: materna o hablada en casa, la que exista (el panel indica cuál).

Cada capa aparece solo donde haya datos oficiales. **Nada de riqueza ni economía** por ahora.

Estilo de mapa tipo gran estrategia: cada región con el color de su categoría mayoritaria, rayada con el color de la secundaria si esta supera un umbral (**15 % por defecto, configurable**). Al hacer clic, un panel con el desglose completo, el año y la fuente. Zonas sin datos en **gris rayado**. Los datos se actualizan solos cuando las fuentes oficiales publican versiones nuevas.

## Arquitectura
```
data/raw/<pais>/<fuente>/        ficheros descargados tal cual + SOURCE.md
data/processed/                  formato común (Parquet/CSV largo)
data/boundaries/                 geometrías (NUTS, condados, divisiones censales)
pipeline/                        Python: download_*.py, transform_*.py, validate.py, build_tiles.py
tiles/                           PMTiles generados (no versionar si pesan > 50 MB)
web/                             Vite + TypeScript + MapLibre GL (projection: globe)
scripts/                         notify.ps1, night-shift.ps1, utilidades de Windows
.github/workflows/               actualización automática (fase 6)
```
- Pipeline: Python 3.12 en `.venv` (pandas, geopandas, pyarrow, requests).
- Teselas: tippecanoe → PMTiles. En Windows no hay binario nativo: usar Docker (Docker Desktop está instalado) o WSL; si no es posible, anotarlo en QUESTIONS.md.
- Frontend: Vite + TypeScript + MapLibre GL en modo globo, leyendo PMTiles con el protocolo `pmtiles://`.
- Sistema: Windows 11, PowerShell 5.1. Node.js **no está instalado** (ver QUESTIONS.md).

### Formato común de datos (largo)
Una fila por región × capa × categoría:

| columna | descripción |
|---|---|
| `region_id` | código oficial (FIPS de condado, DGUID/CDUID, código NUTS…) |
| `level` | nivel (`county`, `census_division`, `NUTS2`, `NUTS3`, `LAU`…) |
| `boundary_version` | versión de fronteras (`NUTS2021`, `TIGER2020`, `CD2021`…) |
| `year` | año de referencia del dato |
| `layer` | `culture` \| `religion` \| `language` |
| `variable` | variable exacta del censo (`ethnic_origin`, `citizenship`, `country_of_birth`, `mother_tongue`, `language_at_home`, `religion`…) |
| `category` | nombre de la categoría **tal como lo publica el censo** |
| `value` | recuento |
| `share` | proporción (0–1) sobre el total de la región para esa variable |
| `source_id` | identificador que apunta a un SOURCE.md |

### Validador (`pipeline/validate.py`) — obligatorio antes de cada commit con datos
- Las proporciones de cada (región, capa, variable, año) suman 1 (tolerancia 0,005), incluida la categoría residual publicada.
- Códigos de región válidos para su `boundary_version`.
- Ninguna región de la geometría falta en los datos (o está marcada explícitamente "sin datos").
- Sin duplicados de (region_id, layer, variable, year, category).
- Cada `source_id` tiene su SOURCE.md.

## Reglas (obligatorias)
1. **Ninguna cifra se escribe a mano ni sale de la memoria del modelo.** Todo dato viene de un fichero descargado de una fuente oficial, con un `SOURCE.md` junto al fichero (URL, fecha de descarga, licencia, año de referencia) y un script reproducible que lo transforma.
2. Formato común largo y validador verde antes de cada commit que toque datos.
3. **Nombres de categorías tal como los publica cada censo.** Cualquier agrupación de categorías étnicas, religiosas o lingüísticas requiere aprobación del usuario → pregunta en QUESTIONS.md. Los huecos se marcan "sin datos", **nunca se estiman**.
4. **Una tarea cada vez, un commit por tarea, en la rama `night`.** Nunca `git push --force`, nunca commit en `main`, nunca `sudo`/elevación, **nunca tocar nada fuera de esta carpeta** (en particular, el proyecto del gemelo digital VRVC: `C:\Users\VJ\Documents\VRVC.project`, `src\`, `VRVC_ST\`). Python siempre desde `.venv\Scripts\python.exe`; nunca `pip install` en el Python global.
5. Si algo falla 3 veces → marcar la tarea como **ATASCADA** en PROGRESS.md (con el motivo) y seguir con otra. Máximo unas 2 horas por país; si un portal es imposible, preguntar en QUESTIONS.md y pasar al siguiente.
6. Si hace falta una decisión del usuario: escribirla en **QUESTIONS.md** (contexto, opciones, recomendación), marcar la tarea **BLOQUEADA**, avisar con `scripts/notify.ps1` y seguir con otra tarea. No esperar.
7. Al terminar cada sesión, añadir una entrada al registro de sesiones de PROGRESS.md (fecha, tareas hechas, commits, problemas).
8. Leer las respuestas del usuario en QUESTIONS.md al empezar cada sesión y aplicarlas.

## Avisos
`powershell -NoProfile -ExecutionPolicy Bypass -File scripts/notify.ps1 -Title "..." -Message "..."` → notificación al móvil (ntfy) y, entre 08:00 y 23:00, lectura en voz alta.
