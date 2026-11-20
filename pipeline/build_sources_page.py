"""Build the data behind the web "Sources & methodology" page.

Everything on that page about sources comes from files, never typed by hand (rule 1):
  * every ``data/raw/**/SOURCE.md``: title, download date, licence, reference year/date, first URL;
  * every processed table in ``data/processed``: which variables, levels, years and boundary versions
    each ``source_id`` feeds;
  * git: whether the raw files of a source are versioned in this repository (sources with a
    restrictive or unclear licence are cited but their raw files are not redistributed).

Output: ``web/src/generated/sources.json`` (small, versioned; regenerate after adding a source).

Usage: .venv\\Scripts\\python.exe pipeline/build_sources_page.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
OUT = ROOT / "web" / "src" / "generated" / "sources.json"

# SOURCE.md field labels (lower case, as written in the files) -> output key.
FIELD_ALIASES = {
    "download date": "downloaded",
    "downloaded": "downloaded",
    "licence": "licence",
    "license": "licence",
    "licence / terms": "licence",
    "reference year": "reference",
    "reference date": "reference",
    "reference": "reference",
}
BULLET = re.compile(r"^- \*\*(?P<key>[^*]+)\*\*:?\s*(?P<value>.*)$")
URL = re.compile(r"https?://\S+")
TEMPLATE_CHARS = set("<>{}|")
# Bullets whose URLs point at the data itself (preferred as the source link).
URL_FIELDS = {"url", "urls", "source page", "source pages", "download page", "api", "portal", "publisher",
              "dataset", "data", "tables"}


def _clean(text: str) -> str:
    """Drop Markdown emphasis/code marks and collapse whitespace."""
    text = text.replace("**", "").replace("`", "")
    return re.sub(r"\s+", " ", text).strip()


def _main_url(lines: list[str]) -> str | None:
    """Link of the source: first usable URL under a URL/source-page/API bullet (None if there is
    none: no guessing from other bullets). API templates such as .../{en|et}/<table> are skipped."""
    key = ""
    for ln in lines[1:]:
        m = BULLET.match(ln)
        if m:
            key = m.group("key").strip().rstrip(":").lower()
        elif not ln.startswith(" "):
            key = ""
        for u in URL.finditer(ln):
            url = u.group(0).rstrip(".,;:)`\"'")
            if TEMPLATE_CHARS & set(url):
                continue
            if key in URL_FIELDS:
                return url
    return None


def parse_source_md(path: Path) -> dict:
    """Return the title and the known top-level fields of one SOURCE.md."""
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next((ln[2:].strip() for ln in lines if ln.startswith("# ")), path.parent.name)
    fields: dict[str, str] = {}
    current: str | None = None
    for ln in lines:
        m = BULLET.match(ln)
        if m:
            key = FIELD_ALIASES.get(m.group("key").strip().rstrip(":").lower())
            current = key if key and key not in fields else None
            if current:
                fields[current] = m.group("value")
            continue
        if current and ln.startswith("  ") and not ln.lstrip().startswith("- "):
            fields[current] += " " + ln.strip()  # continuation line of the same bullet
        else:
            current = None
    first_url = _main_url(lines)
    out = {"title": _clean(title)}
    out.update({k: _clean(v) for k, v in fields.items()})
    if first_url:
        out["url"] = first_url
    return out


def usage_by_source() -> dict[str, dict[str, list[str]]]:
    """Variables, levels, years and boundary versions per source_id, read from the processed tables."""
    cols = ["source_id", "layer", "variable", "level", "year", "boundary_version"]
    frames = []
    for f in sorted(PROCESSED_DIR.iterdir()):
        if f.suffix == ".parquet":
            frames.append(pd.read_parquet(f, columns=cols))
        elif f.suffix == ".csv":
            frames.append(pd.read_csv(f, usecols=cols, dtype=str))
    if not frames:
        return {}
    df = pd.concat(frames).astype(str).drop_duplicates()
    usage: dict[str, dict[str, list[str]]] = {}
    for sid, g in df.groupby("source_id"):
        usage[str(sid)] = {
            "variables": sorted({f"{l}/{v}" for l, v in zip(g["layer"], g["variable"])}),
            "levels": sorted(set(g["level"])),
            "years": sorted(set(g["year"])),
            "boundary_versions": sorted(set(g["boundary_version"])),
        }
    return usage


def versioned_raw_files() -> set[str] | None:
    """source_ids (relative raw dirs) with at least one versioned raw file besides SOURCE.md."""
    try:
        res = subprocess.run(["git", "ls-files", "data/raw"], cwd=ROOT, capture_output=True,
                             text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    dirs = set()
    for p in res.stdout.splitlines():
        parts = p.split("/")
        if len(parts) >= 5 and parts[-1] != "SOURCE.md":
            dirs.add("/".join(parts[2:4]))
    return dirs


def build() -> dict:
    usage = usage_by_source()
    versioned = versioned_raw_files()
    data_sources, reference_sources = [], []
    for md in sorted(RAW_DIR.glob("*/*/SOURCE.md")):
        sid = md.parent.relative_to(RAW_DIR).as_posix()
        entry = {"source_id": sid, **parse_source_md(md)}
        if versioned is not None:
            entry["raw_versioned"] = sid in versioned
        if sid in usage:
            entry.update(usage[sid])
            data_sources.append(entry)
        else:
            reference_sources.append(entry)
    missing = sorted(set(usage) - {e["source_id"] for e in data_sources})
    if missing:
        raise SystemExit(f"source_id without SOURCE.md: {missing}")
    return {"data_sources": data_sources, "reference_sources": reference_sources}


def main() -> int:
    result = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(result['data_sources'])} data sources, "
          f"{len(result['reference_sources'])} boundary/reference sources")
    return 0


if __name__ == "__main__":
    sys.exit(main())
