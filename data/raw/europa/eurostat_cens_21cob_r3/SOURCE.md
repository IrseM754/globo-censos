# Eurostat — cens_21cob_r3: Population by country of birth, age groups and NUTS 3 region (Censo 2021)

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/cens_21cob_r3?format=JSON&lang=EN&age=TOTAL&sex=T
- **Fecha de descarga**: 2026-11-17 (dataset actualizado por Eurostat el 2025-05-21)
- **Licencia**: Eurostat, reutilización libre con atribución (Decisión 2011/833/UE de la Comisión).
- **Año de referencia**: 2021 (ronda de censos 2021).
- **Variable**: `country_of_birth` (c_birth). Filtros: edad = total, sexo = total.
- **Cobertura**: países de la UE + IS, LI, NO, CH según disponibilidad; NO incluye Reino Unido ni Balcanes no UE.
- **Clasificación**: los códigos son NUTS 2021; solo se usan los que coinciden con NUTS2024 (GISCO). Las regiones NUTS2024 sin dato se marcan `sin datos` (no se estima ni se traducen códigos).
- **Nota**: las cifras llevan perturbación estadística y no suman exactamente el TOTAL; `share` = valor / suma de categorías de la partición usada (ver `pipeline/transform_eurostat_cob.py`).
- **Fichero**: `cens_21cob_r3.json` (JSON-stat) (5 MB, versionado). Reproducir: `pipeline/download_eurostat.py` + `pipeline/transform_eurostat_cob.py`.
