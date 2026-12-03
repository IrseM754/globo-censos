"""Shared helpers of the "data at year 2000" timeline sources of central and eastern Europe (QUESTIONS.md Q125,
batch 5): the last census up to 2000 of each country (1989-1994), shown by the timeline at its first position.

Nothing here knows any figure: the helpers only download files, check partitions against the published totals and
write the common long format.

  get(url)                 -> bytes, with retries and the project's generic User-Agent
  file_line(name, content) -> "  - `name` (N bytes) — SHA-256" line for a SOURCE.md
  Partitions               -> collects one published partition per (region, layer, variable, year), checks that the
                              categories add up exactly to the published total, and builds the DataFrame with a
                              'no data' row for every other region of each (boundary version, level) used
  write(df, labels, stem)  -> data/processed/<stem>.csv (or .parquet) + <stem>.labels_en.json
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import pandas as pd
import requests

import schema

USER_AGENT = "Mozilla/5.0 (globo-censos data pipeline)"


def get(url: str, *, retries: int = 3, timeout: int = 120, **kwargs) -> bytes:
    for attempt in range(retries):
        try:
            r = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT}, **kwargs)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(10)
    raise AssertionError


def file_line(name: str, content: bytes) -> str:
    return f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}"


def regions(boundary_version: str) -> pd.DataFrame:
    return pd.read_csv(schema.BOUNDARIES_DIR / f"{boundary_version}.regions.csv", dtype=str, keep_default_na=False)


class Partitions:
    """Published partitions of one source. `add` refuses a partition that does not add up to its published total."""

    def __init__(self, source_id: str):
        self.source_id = source_id
        self.rows: list[dict] = []
        self.keys: set[tuple] = set()
        self.used: dict[tuple, set[tuple]] = {}      # (layer, variable, year) -> {(boundary version, level)}

    def add(self, region_id: str, level: str, boundary_version: str, year: int, layer: str, variable: str,
            total: int, values: dict[str, int], *, where: str = "") -> None:
        key = (region_id, level, boundary_version, year, layer, variable)
        if key in self.keys:
            raise ValueError(f"{where}: partition {key} twice")
        if any((not isinstance(v, int)) or isinstance(v, bool) or v < 0 for v in values.values()):
            raise ValueError(f"{where} {key}: values must be non-negative integers: {values}")
        if sum(values.values()) != total or total <= 0:
            raise ValueError(f"{where} {key}: categories add up to {sum(values.values())}, published total {total}")
        self.keys.add(key)
        self.used.setdefault((layer, variable, year), set()).add((boundary_version, level))
        self.rows += [dict(region_id=region_id, level=level, boundary_version=boundary_version, year=year, layer=layer,
                           variable=variable, category=c, value=v, share=v / total, source_id=self.source_id)
                      for c, v in values.items() if v]

    def frame(self) -> pd.DataFrame:
        gaps = []
        catalogs: dict[str, pd.DataFrame] = {}
        for (layer, variable, year), levels in sorted(self.used.items()):
            for bv, level in sorted(levels):
                reg = catalogs.setdefault(bv, regions(bv))
                valid = set(reg.loc[reg["level"] == level, "region_id"])
                have = {k[0] for k in self.keys if k[1:] == (level, bv, year, layer, variable)}
                if have - valid:
                    raise ValueError(f"{self.source_id}: regions not in {bv}/{level}: {sorted(have - valid)[:5]}")
                gaps += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=self.source_id) for rid in sorted(valid - have)]
        return schema.coerce(pd.DataFrame(self.rows + gaps, columns=schema.COLUMNS))


def check_labels(df: pd.DataFrame, labels: dict[str, dict[str, str]]) -> None:
    """Every published category must have a non-empty English label in the sidecar."""
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    for variable, g in data.groupby("variable"):
        missing = sorted(c for c in set(g["category"]) if not labels.get(variable, {}).get(c))
        if missing:
            raise ValueError(f"{variable}: categories without an English label: {missing}")


def write(df: pd.DataFrame, labels: dict[str, dict[str, str]], stem: str, *, out_dir: Path | None = None,
          parquet: bool = False) -> Path:
    check_labels(df, labels)
    out_dir = out_dir or schema.PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / (stem + (".parquet" if parquet else ".csv"))
    if parquet:
        df.to_parquet(out, index=False)
    else:
        df.to_csv(out, index=False)
    (out_dir / f"{stem}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(out, len(df), "rows")
    return out


MAGIC = {".xls": b"\xd0\xcf\x11\xe0", ".pdf": b"%PDF", ".xlsx": b"PK", ".zip": b"PK"}


def download(out_dir: Path, files: dict[str, str], source_md: str, *, pause: float = 1.0,
             fetch=get) -> dict[str, bytes]:
    """Save every {name: url} under out_dir and write SOURCE.md from `source_md`, a text with the placeholders
    {date} (download date) and {files} (one line per file: URL, size, SHA-256). The file type is checked by its
    magic number (.xls, .xlsx, .zip, .pdf) so that an error page is never saved as data."""
    import datetime as dt

    out_dir.mkdir(parents=True, exist_ok=True)
    lines, got = [], {}
    for name, url in files.items():
        content = fetch(url)
        magic = MAGIC.get(Path(name).suffix.lower())
        if magic and not content.startswith(magic):
            raise ValueError(f"{url}: not a {Path(name).suffix} file")
        if not content:
            raise ValueError(f"{url}: empty")
        (out_dir / name).write_bytes(content)
        got[name] = content
        lines.append(f"{file_line(name, content)} — {url}")
        print(name, len(content), "bytes")
        time.sleep(pause)
    (out_dir / "SOURCE.md").write_text(
        source_md.format(date=dt.date.today().isoformat(), files="\n".join(lines)), encoding="utf-8")
    return got
