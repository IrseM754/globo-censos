"""config/palette.yaml + config/categories.yaml -> web/src/palette.json.

Resolves, for every configured map mode, the colour of each category published by the mode's
sources (see the comments in config/palette.yaml). Colours only: no data is aggregated.
Fails (exit 1) if a category matches no rule and the mode has no default, or if a rule points
to an unknown family.

Output: {"families": {id: {color, label}},
         "modes": {mode_key: {"colors": {category: "#rrggbb"},
                              "family": {category: family_id},
                              "residual": [category, ...]}}}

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
HEX = re.compile(r"#[0-9a-fA-F]{6}")


def shade(color: str, offset: float) -> str:
    """Shift the HLS lightness of a hex colour by offset (clamped to 0.18..0.85)."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, lum, s = colorsys.rgb_to_hls(r, g, b)
    lum = min(0.85, max(0.18, lum + offset))
    r, g, b = colorsys.hls_to_rgb(h, lum, s)
    return "#" + "".join(f"{round(c * 255):02x}" for c in (r, g, b))


def categories_of(cats_cfg: dict, sources: list[str], variable: str) -> list[str]:
    out: set[str] = set()
    for sid in sources:
        for e in cats_cfg.get(sid, {}).get(variable, []):
            out.add(e["original"])
    return sorted(out)


def resolve_mode(key: str, mode: dict, cfg: dict, cats_cfg: dict) -> tuple[dict, list[str]]:
    families = cfg["families"]
    variable = key.split("__", 1)[1]
    cats = categories_of(cats_cfg, mode["sources"], variable)
    if not cats:
        raise ValueError(f"{key}: no categories found for sources {mode['sources']}")
    residual_rx = [re.compile(p, re.I) for p in cfg.get("residual", []) + mode.get("residual", [])]
    rules = [(re.compile(p, re.I), t) for p, t in mode.get("rules", [])]
    errors, residual, assigned = [], [], {}
    for cat in cats:
        if any(rx.fullmatch(cat) for rx in residual_rx):
            residual.append(cat)
            continue
        target = next((t for rx, t in rules if rx.fullmatch(cat)), mode.get("default"))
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
    out = {"families": cfg["families"], "modes": {}}
    errors: list[str] = []
    for key, mode in cfg["modes"].items():
        out["modes"][key], errs = resolve_mode(key, mode, cfg, cats_cfg)
        errors += errs
    return out, errors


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
    return 0


if __name__ == "__main__":
    sys.exit(main())
