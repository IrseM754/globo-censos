"""Total population of Italy (Phase 0c F2) from ISTAT POSAS at 1 January."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import population_istat_italy as pi  # noqa: E402

# Province 058 (one NUTS 3) and 015 (one NUTS 3); 015300 is a merger of the LAU 2024 units 015100 and 015200.
COMUNI = {"058091": 25, "058001": 5, "015146": 20, "015300": 10}
PROVS = {"058": 30, "015": 30}
REGIONS = {"12": 30, "03": 30}
LAU = {"IT_058091", "IT_058001", "IT_015146", "IT_015100", "IT_015200"}
NUTS3 = {"IT_058091": "ITI43", "IT_058001": "ITI43", "IT_015146": "ITC4C", "IT_015100": "ITC4C",
         "IT_015200": "ITC4C"}

CSV = ('﻿"Popolazione residente per età e sesso al 1° gennaio 2026 (stima)"\n'
       '"Codice comune";"Comune";"Età";"Totale maschi";"Totale femmine";"Totale"\n'
       '"058091";"Roma";0;1;2;3\n"058091";"Roma";1;2;2;4\n"058091";"Roma";999;3;4;7\n'
       '"Nota: lo stato civile è in corso di validazione."\n')


def test_read_totals():
    assert pi.read_totals(CSV.lstrip("﻿"), "Codice comune", 6) == {"058091": 7}
    with pytest.raises(SystemExit):   # single ages do not add up
        pi.read_totals(CSV.lstrip("﻿").replace(";999;3;4;7", ";999;3;4;8"), "Codice comune", 6)


def test_municipalities_and_mergers():
    df = pi.build(2026, COMUNI, PROVS, REGIONS, LAU)
    assert df[["region_id", "level", "population"]].values.tolist() == [
        ["IT_015146", "LAU", 20], ["IT_058001", "LAU", 5], ["IT_058091", "LAU", 25]]   # merged 015300: no LAU row
    assert set(df["year"]) == {2026} and set(df["source_id"]) == {"italia/istat_posas"}


def test_nuts_levels():
    df = pi.build(2026, COMUNI, PROVS, REGIONS, LAU, NUTS3)
    nuts = df[df["boundary_version"] == "NUTS2024"]
    assert nuts[["region_id", "level", "population"]].values.tolist() == [
        ["IT", "NUTS0", 60], ["ITC4", "NUTS2", 30], ["ITC4C", "NUTS3", 30], ["ITI4", "NUTS2", 30],
        ["ITI43", "NUTS3", 30]]


def test_checks():
    with pytest.raises(SystemExit):   # province does not add up
        pi.build(2026, COMUNI, {**PROVS, "058": 31}, REGIONS, LAU)
    with pytest.raises(SystemExit):   # regions do not add up to the provinces
        pi.build(2026, COMUNI, PROVS, {**REGIONS, "12": 31}, LAU)
    with pytest.raises(SystemExit):   # a LAU unit gone without a merger in its province
        pi.build(2026, COMUNI, PROVS, REGIONS, LAU | {"IT_001001"})
    with pytest.raises(SystemExit):   # former units of a merger in two NUTS 3
        pi.build(2026, COMUNI, PROVS, REGIONS, LAU, {**NUTS3, "IT_015200": "ITC4D"})
    with pytest.raises(SystemExit):   # a NUTS 3 across two provinces
        pi.build(2026, COMUNI, PROVS, REGIONS, LAU, {**NUTS3, "IT_058001": "ITC4C"})


def test_former_units_get_their_older_population(tmp_path):
    """LAU 2024 units merged since (015100, 015200) get their own total from the older POSAS file, never a share."""
    import zipfile
    older = (CSV.replace("2026 (stima)", "2021").replace('"058091";"Roma";0;1;2;3\n"058091";"Roma";1;2;2;4\n'
                                                          '"058091";"Roma";999;3;4;7\n',
             '"015100";"A";0;1;1;2\n"015100";"A";999;1;1;2\n"015200";"B";0;2;2;4\n"015200";"B";999;2;2;4\n'))
    with zipfile.ZipFile(tmp_path / "POSAS_2021_it_Comuni.zip", "w") as z:
        z.writestr("POSAS_2021_it_Comuni.csv", older.encode("utf-8"))
    df = pi.former_rows(pi.build(2026, COMUNI, PROVS, REGIONS, LAU), LAU, tmp_path)
    lau = df[df["level"] == "LAU"].set_index("region_id")
    assert lau.loc["IT_015100", ["population", "year"]].tolist() == [2, 2021]
    assert lau.loc["IT_015200", ["population", "year"]].tolist() == [4, 2021]
    assert lau.loc["IT_058091", "year"] == 2026
    assert pi.former_rows(df.iloc[:0], set(), tmp_path / "none").empty   # no older file: unchanged
