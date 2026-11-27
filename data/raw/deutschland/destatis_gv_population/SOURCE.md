# Destatis — Gemeindeverzeichnis, municipalities by area and population on 31 December 2025

- **URL**: https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Administrativ/Archiv/GVAuszugJ/31122025_Auszug_GV.xlsx
- **Publisher**: Statistisches Bundesamt (Destatis), on behalf of the statistical offices of the Federation and the
  Länder; GV-ISys yearly edition "Gemeinden in Deutschland nach Fläche, Bevölkerung und Postleitzahl am
  31.12.2025 (Jahr)" (sheet "Inhalt": publication month and terms).
- **Download date**: 2026-11-27
- **Licence / terms**: "Vervielfältigung und Verbreitung, auch auszugsweise, mit Quellenangabe gestattet"
  (reproduction and distribution allowed with the source cited); source: Statistisches Bundesamt (Destatis).
- **Reference date**: 31 December 2025; population on the basis of the 2022 census (Zensus 2022).
- **Use**: total population of Germany, its NUTS 2 and NUTS 3 regions (sums of the municipalities, record type 60,
  by district; districts matched to NUTS 2024 through the GISCO LAU 2024 table). Shown as the region's
  population and as the denominator of the shares of sources that count only foreign residents (user request
  2026-11-26), never mixed into the published breakdowns.
- **File**: `31122025_Auszug_GV.xlsx` (1867597 bytes, SHA-256 5bfb8b7a5ce0dc65988ff30b28146ec2f08dd0b29756c9c8c427cbd7baa00e79).
- **Reference edition** (territorial changes since LAU 2024 only, never shown): `31122023_Auszug_GV.xlsx` (1591402 bytes,
  SHA-256 0ced8a6431307efa64c1576a072781dee24382acfc5abf26f16dbabbe90f2be8), same publication for 31 December 2023.
- **Reproduce**: `pipeline/download_destatis_population.py` -> `data/processed/population/deutschland_destatis_gv.csv`.
