# Wikidata — English labels of NUTS regions

- **URL**: https://query.wikidata.org/sparql (SPARQL endpoint; query below)
- **Download date**: 2026-11-17
- **Licence**: CC0 1.0 (Wikidata structured data, https://www.wikidata.org/wiki/Wikidata:Licensing)
- **Reference year**: current Wikidata state at download date; codes are NUTS identifiers (P605)
  and are matched against `NUTS_ID` of the NUTS2024 boundaries.
- **Use**: English exonyms (`name_en`) for regions; the official name stays in `name`.

```sparql
SELECT ?code ?label WHERE {
  ?item wdt:P605 ?code .
  ?item rdfs:label ?label .
  FILTER(LANG(?label) = "en")
}
```
