"""Tests for pipeline/build_sources_page.py (SOURCE.md parsing for the Sources & methodology page)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_sources_page as bsp  # noqa: E402


def test_parse_source_md_fields_and_continuations(tmp_path: Path):
    md = tmp_path / "SOURCE.md"
    md.write_text(
        "# Office — Census 2021 (Example)\n\n"
        "- **API**: https://example.org/api/{en|xx}/<table>\n"
        "- **URL**: https://example.org/data.csv\n"
        "- **Download date**: 2026-11-19\n"
        "- **Licence**: CC BY 4.0 — cite the `Office`\n"
        "  and the licence.\n"
        "- **Reference year**: 2021 (census day).\n"
        "- **Tables**:\n"
        "  - `t1.json` — nested bullet, ignored\n",
        encoding="utf-8",
    )
    out = bsp.parse_source_md(md)
    assert out["title"] == "Office — Census 2021 (Example)"
    assert out["downloaded"] == "2026-11-19"
    assert out["licence"] == "CC BY 4.0 — cite the Office and the licence."
    assert out["reference"] == "2021 (census day)."
    assert out["url"] == "https://example.org/data.csv"  # template URL skipped


def test_build_covers_every_processed_source():
    result = bsp.build()
    ids = {e["source_id"] for e in result["data_sources"]}
    assert ids == set(bsp.usage_by_source())
    assert all(e["title"] for e in result["data_sources"] + result["reference_sources"])
