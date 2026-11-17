# Eurostat — cens_21ctz_r3: Population by country of citizenship, age groups and NUTS 3 region (Censo 2021)

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/cens_21ctz_r3?format=JSON&lang=EN&age=TOTAL&sex=T
- **Fecha de descarga**: 2026-11-17 (dataset publicado por Eurostat el 2025-05-21)
- **Licencia**: Eurostat, reutilización libre con atribución (Decisión 2011/833/UE de la Comisión).
- **Año de referencia**: 2021 (ronda de censos 2021).
- **Variable**: `citizenship_country` (dimensión `citizen`: nacionalidad por país). Filtros: edad = total, sexo = total.
- **Clasificación**: códigos NUTS 2021; solo se usan los que coinciden con NUTS2024. Resto → `sin datos` (no se estima).
- **Nota**: perturbación estadística; `share` = valor / suma de la partición (NAT + países + residuales RNC/STLS/UNK/*_OTH). Ver `pipeline/transform_eurostat_cob.py cens_21ctz_r3`.
- **Reproducir**: `pipeline/download_eurostat.py cens_21ctz_r3` + `pipeline/transform_eurostat_cob.py cens_21ctz_r3`.
