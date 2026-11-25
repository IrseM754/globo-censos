"""config/palette.yaml + config/categories.yaml -> web/src/palette.json.

Resolves, for every configured map mode, the colour of each category published by the mode's
sources (see the comments in config/palette.yaml). Colours only: no data is aggregated.
Rules and residual patterns are tried on both the census name and its English name from
config/categories.yaml. Fails (exit 1) if a category matches no rule and the mode has no default, or if a rule points
to an unknown family.

Output: {"families": {id: {color, label}},
         "modes": {mode_key: {"colors": {category: "#rrggbb"},
                              "family": {category: family_id},
                              "residual": [category, ...]}},
         "non_native": {...}}   (copied from palette.yaml)

Also writes config/natives.yaml to web/src/natives.json
({source_id: {variable: {native, neutral, foreign_only, partly_native}}}) for the non-native view of the
place-of-birth and citizenship modes (R2).

Usage:  .venv\\Scripts\\python.exe pipeline/build_palette.py
"""
from __future__ import annotations

import colorsys
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PALETTE_FILE = schema.ROOT / "config" / "palette.yaml"
CATEGORIES_FILE = schema.ROOT / "config" / "categories.yaml"
OUT = schema.ROOT / "web" / "src" / "palette.json"
NATIVES_FILE = schema.ROOT / "config" / "natives.yaml"
NATIVES_OUT = schema.ROOT / "web" / "src" / "natives.json"
HEX = re.compile(r"#[0-9a-fA-F]{6}")


def shade(color: str, offset: float) -> str:
    """Shift the HLS lightness of a hex colour by offset (clamped to 0.18..0.85)."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, lum, s = colorsys.rgb_to_hls(r, g, b)
    lum = min(0.85, max(0.18, lum + offset))
    r, g, b = colorsys.hls_to_rgb(h, lum, s)
    return "#" + "".join(f"{round(c * 255):02x}" for c in (r, g, b))


NATIONAL_SUFFIX = "__national"   # Eurostat-clashing national modes (build_dev_geojson.py)


def categories_of(cats_cfg: dict, sources: list[str], variable: str) -> dict[str, str]:
    """{original category: English name ("" if none)} of a variable over several sources."""
    out: dict[str, str] = {}
    for sid in sources:
        for e in cats_cfg.get(sid, {}).get(variable, []):
            out.setdefault(e["original"], e.get("en") or "")
    return dict(sorted(out.items()))


def flatten(items: list, pairs: bool = False) -> list:
    """Rule lists may nest other lists (YAML anchors of shared rule sets): flatten them.
    With pairs=True the leaves are [regex, target] pairs, otherwise regex strings."""
    out: list = []
    for it in items:
        leaf = (isinstance(it, list) and len(it) == 2 and all(isinstance(x, str) for x in it)) if pairs             else isinstance(it, str)
        out.extend([it] if leaf else flatten(it, pairs))
    return out


def variable_of(key: str) -> str:
    variable = key.split("__", 1)[1]
    return variable[: -len(NATIONAL_SUFFIX)] if variable.endswith(NATIONAL_SUFFIX) else variable


def resolve_mode(key: str, mode: dict, cfg: dict, cats_cfg: dict) -> tuple[dict, list[str]]:
    families = cfg["families"]
    variable = variable_of(key)
    cats = categories_of(cats_cfg, mode["sources"], variable)
    if not cats:
        raise ValueError(f"{key}: no categories found for sources {mode['sources']}")
    residual_rx = [re.compile(p, re.I) for p in flatten(cfg.get("residual", []) + mode.get("residual", []))]
    rules = [(re.compile(p, re.I), t) for p, t in flatten(mode.get("rules", []), pairs=True)]
    search = mode.get("match", "full") == "search"

    def hit(rx: re.Pattern, names: tuple[str, ...], use_search: bool) -> bool:
        return any((rx.search(n) if use_search else rx.fullmatch(n)) for n in names if n)

    errors, residual, assigned = [], [], {}
    for cat, en in cats.items():
        # Residual patterns see both names; rules see the English name when there is one
        # (stems such as "\bPol" must not hit words of the census language by chance).
        if any(hit(rx, (cat, en), False) for rx in residual_rx):
            residual.append(cat)
            continue
        names = (en or cat,)
        target = next((t for rx, t in rules if hit(rx, names, search)), mode.get("default"))
        if target is None:
            errors.append(f"{key}: no rule for category {cat!r}")
        elif not HEX.fullmatch(target) and target not in families:
            errors.append(f"{key}: unknown family {target!r}")
        else:
            assigned[cat] = target
    colors, family = {}, {}
    spread = float(cfg.get("lightness_spread", 0.3))
    for fam in sorted(set(assigned.values())):
        members = sorted(c for c, t in assigned.items() if t == fam)
        if HEX.fullmatch(fam):
            for c in members:
                colors[c] = fam.lower()
            continue
        base = families[fam]["color"]
        n = len(members)
        for i, c in enumerate(members):
            colors[c] = base.lower() if n == 1 else shade(base, spread * (i / (n - 1) - 0.5))
            family[c] = fam
    return {"colors": colors, "family": family, "residual": residual}, errors


def build(cfg: dict, cats_cfg: dict) -> tuple[dict, list[str]]:
    out = {"families": cfg["families"], "modes": {}, "non_native": cfg.get("non_native", {})}
    errors: list[str] = []
    for key, mode in cfg["modes"].items():
        out["modes"][key], errs = resolve_mode(key, mode, cfg, cats_cfg)
        errors += errs
    return out, errors


def build_natives(cfg: dict) -> dict:
    """{source_id: {variable: {"native": [...], "neutral": [...], "foreign_only": bool, "partly_native": [...]}}}."""
    out: dict = {}
    for sid, variables in (cfg.get("sources") or {}).items():
        for var, spec in variables.items():
            spec = spec or {}
            out.setdefault(sid, {})[var] = {
                "native": list(spec.get("native", [])),
                "neutral": list(spec.get("neutral", [])),
                "foreign_only": bool(spec.get("foreign_only", False)),
                "partly_native": list(spec.get("partly_native", [])),
            }
    return out


def main() -> int:
    cfg = yaml.safe_load(PALETTE_FILE.read_text(encoding="utf-8"))
    cats_cfg = yaml.safe_load(CATEGORIES_FILE.read_text(encoding="utf-8"))
    out, errors = build(cfg, cats_cfg)
    if errors:
        print("\n".join(errors))
        return 1
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for key, m in out["modes"].items():
        print(f"{key}: {len(m['colors'])} coloured, {len(m['residual'])} residual")
    natives = build_natives(yaml.safe_load(NATIVES_FILE.read_text(encoding="utf-8")))
    NATIVES_OUT.write_text(json.dumps(natives, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{NATIVES_OUT}: {sum(len(v) for v in natives.values())} source variables")
    return 0


if __name__ == "__main__":
    sys.exit(main())
