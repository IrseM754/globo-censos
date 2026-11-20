"""Detect new versions of the official sources (Phase 6).

Each source in `config/update_checks.yaml` (key = source_id = data/raw/<country>/<source>) has one or more
*probes*: cheap requests that return a short fingerprint of what the publisher currently serves, without
downloading the data. The fingerprints are compared with the last recorded ones in `data/update_state.json`.

Probe kinds
  pxweb   PxWeb v1 folder listing (`url`) -> "updated" timestamp of the table `table` (id with or without .px).
  json    GET `url` (optional `params`), JSON -> values at `fields` (dotted paths; a step `[key=value]` picks
          the first list element whose `key` equals `value`, a numeric step indexes a list).
  http    HEAD `url` (GET without reading the body if HEAD is refused) -> ETag, Last-Modified, Content-Length.
  links   GET the page `url` -> sorted set of href/src values matching the regex `pattern` (new or renamed
          files show up as a new link set). Stored as a SHA-256 plus the number of links.
  hash    GET `url` -> SHA-256 of the body (small metadata documents only).
  text    GET `url` -> sorted set of the matches of the regex `pattern` in the body (e.g. an update date inside a
          metadata document whose header changes on every request). Stored as a SHA-256 plus the number of matches.
  manual  no automatic probe (portal blocked, no version metadata...); `reason` is printed in the report.

A probe that fails (network error, HTTP error, missing field) is reported as an error and never counts as a
change, and its previous fingerprint is kept.

Usage
  python pipeline/check_updates.py                  check every source, print the report, update nothing
  python pipeline/check_updates.py --record         check and write the new fingerprints to the state file
  python pipeline/check_updates.py us/acs5_2024 ... only these sources
  options: --report out.json (machine-readable report), --exit-code (exit 3 if any source changed)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

CONFIG = schema.ROOT / "config" / "update_checks.yaml"
STATE = schema.ROOT / "data" / "update_state.json"
HEADERS = {"User-Agent": "census-globe-pipeline (update check)"}
TIMEOUT = 60
KINDS = ("pxweb", "json", "http", "links", "hash", "text", "manual")
CHANGED_EXIT = 3


class ProbeError(Exception):
    pass


# ---------------------------------------------------------------- probes (pure parts are unit-tested)

def pxweb_updated(listing: Any, table: str) -> str:
    """'updated' of `table` in a PxWeb v1 folder listing or search result."""
    want = {table, table + ".px", table.removesuffix(".px")}
    if not isinstance(listing, list):
        raise ProbeError("PxWeb listing is not a list")
    for entry in listing:
        if isinstance(entry, dict) and entry.get("id") in want:
            if not entry.get("updated"):
                raise ProbeError(f"table {table}: no 'updated' field")
            return str(entry["updated"])
    raise ProbeError(f"table {table} not in the listing")


_SELECTOR = re.compile(r"^\[(?P<key>[^=\]]+)=(?P<value>[^\]]*)\]$")


def split_path(path: str) -> list[str]:
    """'a.b.[k=v.w].c' -> ['a', 'b', '[k=v.w]', 'c'] (dots inside a selector are kept)."""
    return re.findall(r"\[[^\]]*\]|[^.\[\]]+", path)


def json_get(doc: Any, path: str) -> Any:
    cur = doc
    for step in split_path(path):
        m = _SELECTOR.match(step)
        if m:
            if not isinstance(cur, list):
                raise ProbeError(f"{path}: {step} applied to a non-list")
            hit = [e for e in cur if isinstance(e, dict) and str(e.get(m["key"])) == m["value"]]
            if not hit:
                raise ProbeError(f"{path}: no element with {m['key']}={m['value']}")
            cur = hit[0]
        elif isinstance(cur, list) and step.isdigit():
            if int(step) >= len(cur):
                raise ProbeError(f"{path}: index {step} out of range")
            cur = cur[int(step)]
        elif isinstance(cur, dict) and step in cur:
            cur = cur[step]
        else:
            raise ProbeError(f"{path}: '{step}' not found")
    return cur


def json_fingerprint(doc: Any, fields: list[str]) -> str:
    vals = [json_get(doc, f) for f in fields]
    return " | ".join(v if isinstance(v, str) else json.dumps(v, sort_keys=True, ensure_ascii=False) for v in vals)


def http_fingerprint(headers: Any) -> str:
    h = {k.lower(): v for k, v in headers.items()}
    parts = [f"{k}={h[k]}" for k in ("etag", "last-modified", "content-length") if h.get(k)]
    if not parts:
        raise ProbeError("no ETag, Last-Modified or Content-Length header")
    return "; ".join(parts)


_HREF = re.compile(r"""(?:href|src)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)


def links_fingerprint(html: str, pattern: str) -> str:
    rx = re.compile(pattern)
    links = sorted({h.strip() for h in _HREF.findall(html) if rx.search(h)})
    if not links:
        raise ProbeError(f"no link matches {pattern!r}")
    digest = hashlib.sha256("\n".join(links).encode("utf-8")).hexdigest()[:16]
    return f"{len(links)} links sha256:{digest}"


def text_fingerprint(body: str, pattern: str) -> str:
    matches = sorted(set(re.findall(pattern, body)))
    if not matches:
        raise ProbeError(f"no match for {pattern!r}")
    digest = hashlib.sha256("\n".join(matches).encode("utf-8")).hexdigest()[:16]
    return f"{len(matches)} matches sha256:{digest}"


def body_fingerprint(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()[:16]


# ---------------------------------------------------------------- network

def _get(url: str, params: dict | None = None, stream: bool = False) -> requests.Response:
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT, stream=stream)
    except requests.RequestException as e:
        raise ProbeError(f"{type(e).__name__}: {e}") from None
    if r.status_code >= 400:
        raise ProbeError(f"HTTP {r.status_code}")
    return r


def _json(r: requests.Response) -> Any:
    try:
        return r.json()
    except ValueError:
        raise ProbeError("response is not JSON") from None


def run_probe(probe: dict) -> str:
    kind = probe["kind"]
    if kind == "pxweb":
        return pxweb_updated(_json(_get(probe["url"])), probe["table"])
    if kind == "json":
        return json_fingerprint(_json(_get(probe["url"], probe.get("params"))), probe["fields"])
    if kind == "http":
        try:
            r = requests.head(probe["url"], headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        except requests.RequestException as e:
            raise ProbeError(f"{type(e).__name__}: {e}") from None
        if r.status_code >= 400:  # some servers refuse HEAD: GET the headers only
            r = _get(probe["url"], stream=True)
            r.close()
        return http_fingerprint(r.headers)
    if kind == "links":
        return links_fingerprint(_get(probe["url"]).text, probe["pattern"])
    if kind == "text":
        return text_fingerprint(_get(probe["url"]).text, probe["pattern"])
    if kind == "hash":
        return body_fingerprint(_get(probe["url"], probe.get("params")).content)
    raise ProbeError(f"unknown probe kind {kind!r}")


# ---------------------------------------------------------------- config and comparison

def probe_key(probe: dict) -> str:
    """Stable identifier of a probe inside its source (kind + target)."""
    target = probe.get("table") or probe.get("url", "")
    if probe.get("params"):
        target += "?" + "&".join(f"{k}={v}" for k, v in sorted(probe["params"].items()))
    return f"{probe['kind']}:{target}" + (f"#{probe['pattern']}" if probe.get("pattern") else "")


def load_config(path: Path = CONFIG) -> dict[str, list[dict]]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    sources = raw["sources"]
    errors = []
    for sid, probes in sources.items():
        if not isinstance(probes, list) or not probes:
            errors.append(f"{sid}: needs a non-empty list of probes")
            continue
        for p in probes:
            kind = p.get("kind")
            if kind not in KINDS:
                errors.append(f"{sid}: unknown kind {kind!r}")
            elif kind == "manual" and not p.get("reason"):
                errors.append(f"{sid}: manual probe without reason")
            elif kind != "manual" and not p.get("url"):
                errors.append(f"{sid}: {kind} probe without url")
            elif kind == "pxweb" and not p.get("table"):
                errors.append(f"{sid}: pxweb probe without table")
            elif kind == "json" and not p.get("fields"):
                errors.append(f"{sid}: json probe without fields")
            elif kind in ("links", "text") and not p.get("pattern"):
                errors.append(f"{sid}: {kind} probe without pattern")
        keys = [probe_key(p) for p in probes if p.get("kind") in KINDS]
        if len(keys) != len(set(keys)):
            errors.append(f"{sid}: duplicate probes")
    if errors:
        raise ValueError("invalid update config:\n  " + "\n  ".join(errors))
    return sources


def check(sources: dict[str, list[dict]], state: dict, probe_fn: Callable[[dict], str] = run_probe) -> list[dict]:
    """One result per probe: status new | unchanged | changed | error | manual."""
    results = []
    for sid, probes in sources.items():
        known = state.get(sid, {})
        for p in probes:
            key = probe_key(p)
            res = {"source_id": sid, "probe": key, "kind": p["kind"], "note": p.get("note", "")}
            if p["kind"] == "manual":
                res.update(status="manual", detail=p["reason"])
            else:
                old = known.get(key, {}).get("fingerprint")
                try:
                    fp = probe_fn(p)
                except ProbeError as e:
                    res.update(status="error", detail=str(e), previous=old)
                else:
                    status = "new" if old is None else ("unchanged" if fp == old else "changed")
                    res.update(status=status, fingerprint=fp, previous=old)
            results.append(res)
    return results


def updated_state(state: dict, results: list[dict], now: str) -> dict:
    """State with the fingerprints of successful probes (errors keep the old value)."""
    new = json.loads(json.dumps(state))
    for r in results:
        if r["status"] in ("new", "unchanged", "changed"):
            entry = new.setdefault(r["source_id"], {}).setdefault(r["probe"], {})
            if r["status"] != "unchanged" or "fingerprint" not in entry:
                entry["fingerprint"] = r["fingerprint"]
                entry["since"] = now
            entry["checked"] = now
    return new


def changed_sources(results: list[dict]) -> list[str]:
    return sorted({r["source_id"] for r in results if r["status"] == "changed"})


def format_report(results: list[dict]) -> str:
    order = {"changed": 0, "new": 1, "error": 2, "manual": 3, "unchanged": 4}
    lines = []
    for r in sorted(results, key=lambda r: (order[r["status"]], r["source_id"], r["probe"])):
        line = f"{r['status'].upper():9} {r['source_id']:40} {r['probe']}"
        if r["status"] == "changed":
            line += f"\n          was: {r['previous']}\n          now: {r['fingerprint']}"
        elif r["status"] == "new":
            line += f"\n          {r['fingerprint']}"
        elif r["status"] in ("error", "manual"):
            line += f"\n          {r['detail']}"
        lines.append(line)
    counts = {s: sum(r["status"] == s for r in results) for s in order}
    lines.append("summary: " + ", ".join(f"{n} {s}" for s, n in counts.items() if n))
    ch = changed_sources(results)
    lines.append("sources with a new version: " + (", ".join(ch) if ch else "none"))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sources", nargs="*", help="source_ids to check (default: all)")
    ap.add_argument("--record", action="store_true", help="write the new fingerprints to the state file")
    ap.add_argument("--report", type=Path, help="write the results as JSON")
    ap.add_argument("--exit-code", action="store_true", help=f"exit {CHANGED_EXIT} if any source changed")
    args = ap.parse_args(argv)

    sources = load_config()
    missing = [s for s in sources if not (schema.RAW_DIR / s / "SOURCE.md").is_file()]
    if missing:
        print("warning: no SOURCE.md for " + ", ".join(missing), file=sys.stderr)
    if args.sources:
        unknown = [s for s in args.sources if s not in sources]
        if unknown:
            print("unknown source_id: " + ", ".join(unknown), file=sys.stderr)
            return 2
        sources = {s: sources[s] for s in args.sources}

    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.is_file() else {}
    results = check(sources, state)
    print(format_report(results))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if args.report:
        args.report.write_text(json.dumps({"checked": now, "results": results}, indent=2, ensure_ascii=False),
                               encoding="utf-8")
    if args.record:
        STATE.write_text(json.dumps(updated_state(state, results, now), indent=2, ensure_ascii=False,
                                    sort_keys=True) + "\n", encoding="utf-8")
    return CHANGED_EXIT if args.exit_code and changed_sources(results) else 0


if __name__ == "__main__":
    sys.exit(main())
