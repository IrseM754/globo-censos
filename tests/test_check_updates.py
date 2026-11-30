import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import check_updates as cu  # noqa: E402
import schema  # noqa: E402


def test_pxweb_updated_with_and_without_px_suffix():
    listing = [{"id": "11rm.px", "type": "t", "updated": "2026-07-01T18:34:34"},
               {"id": "IRE031", "type": "t", "updated": "2026-06-02T13:14:00"}]
    assert cu.pxweb_updated(listing, "11rm") == "2026-07-01T18:34:34"
    assert cu.pxweb_updated(listing, "IRE031") == "2026-06-02T13:14:00"
    with pytest.raises(cu.ProbeError):
        cu.pxweb_updated(listing, "11rx")
    with pytest.raises(cu.ProbeError):
        cu.pxweb_updated([{"id": "A.px"}], "A")  # no 'updated'


def test_json_get_paths_and_selectors():
    doc = {"structure": {"keyfamilies": {"keyfamily": [{"annotations": {"annotation": [
        {"annotationtitle": "FirstReleased", "annotationtext": "2022-11-29 09:30:00"},
        {"annotationtitle": "LastUpdated", "annotationtext": "2022-11-29 11:30:00"}]}}]}},
        "data": [{"ids": {"damId": 7}, "bfs": {"embargo": "x.y"}}]}
    path = "structure.keyfamilies.keyfamily.0.annotations.annotation.[annotationtitle=LastUpdated].annotationtext"
    assert cu.json_get(doc, path) == "2022-11-29 11:30:00"
    assert cu.json_fingerprint(doc, ["data.0.ids.damId", "data.0.bfs.embargo"]) == "7 | x.y"
    assert cu.split_path("a.[k=v.w].b") == ["a", "[k=v.w]", "b"]
    for bad in ("data.3.ids", "data.0.nope", "structure.[a=b]"):
        with pytest.raises(cu.ProbeError):
            cu.json_get(doc, bad)


def test_http_fingerprint_case_insensitive():
    fp = cu.http_fingerprint({"ETag": '"abc"', "last-modified": "Fri, 25 Sep 2026", "Content-Length": "10",
                              "Server": "x"})
    assert fp == 'etag="abc"; last-modified=Fri, 25 Sep 2026; content-length=10'
    with pytest.raises(cu.ProbeError):
        cu.http_fingerprint({"Server": "x"})


def test_links_fingerprint_order_and_duplicates_do_not_matter():
    a = '<a href="b.xlsx">B</a> <a href="a.xlsx">A</a> <a href="page.html">x</a>'
    b = "<a href='a.xlsx'>A</a><a href='b.xlsx'>B</a><a href='a.xlsx'>again</a>"
    assert cu.links_fingerprint(a, r"\.xlsx$") == cu.links_fingerprint(b, r"\.xlsx$")
    assert cu.links_fingerprint(a, r"\.xlsx$").startswith("2 links ")
    assert cu.links_fingerprint(a, r"\.xlsx$") != cu.links_fingerprint(a + '<a href="c.xlsx">', r"\.xlsx$")
    with pytest.raises(cu.ProbeError):
        cu.links_fingerprint(a, r"\.csv$")


def test_probe_key_includes_params():
    p1 = {"kind": "json", "url": "u", "params": {"orderNr": "a", "limit": 5}}
    p2 = {"kind": "json", "url": "u", "params": {"limit": 5, "orderNr": "b"}}
    assert cu.probe_key(p1) == "json:u?limit=5&orderNr=a"
    assert cu.probe_key(p1) != cu.probe_key(p2)
    assert cu.probe_key({"kind": "pxweb", "url": "u", "table": "T1"}) == "pxweb:T1"


def test_check_statuses_and_state_update():
    sources = {"x/a": [{"kind": "http", "url": "u1"}, {"kind": "http", "url": "u2"}, {"kind": "http", "url": "u3"}],
               "x/b": [{"kind": "manual", "reason": "blocked"}],
               "x/c": [{"kind": "http", "url": "u4"}]}
    state = {"x/a": {"http:u1": {"fingerprint": "v1", "since": "t0", "checked": "t0"},
                     "http:u2": {"fingerprint": "v2", "since": "t0", "checked": "t0"},
                     "http:u3": {"fingerprint": "v3", "since": "t0", "checked": "t0"}}}
    answers = {"u1": "v1", "u2": "v2-new", "u4": "w"}

    def fake(p):
        if p["url"] not in answers:
            raise cu.ProbeError("HTTP 503")
        return answers[p["url"]]

    res = cu.check(sources, state, fake)
    status = {(r["source_id"], r["probe"]): r["status"] for r in res}
    assert status == {("x/a", "http:u1"): "unchanged", ("x/a", "http:u2"): "changed",
                      ("x/a", "http:u3"): "error", ("x/b", "manual:"): "manual", ("x/c", "http:u4"): "new"}
    assert cu.changed_sources(res) == ["x/a"]
    new = cu.updated_state(state, res, "t1")
    assert new["x/a"]["http:u1"] == {"fingerprint": "v1", "since": "t0", "checked": "t1"}
    assert new["x/a"]["http:u2"] == {"fingerprint": "v2-new", "since": "t1", "checked": "t1"}
    assert new["x/a"]["http:u3"] == state["x/a"]["http:u3"]  # errors keep the previous fingerprint
    assert new["x/c"]["http:u4"]["fingerprint"] == "w"
    assert "x/b" not in new
    assert state["x/a"]["http:u2"]["fingerprint"] == "v2"  # input not mutated
    report = cu.format_report(res)
    assert "sources with a new version: x/a" in report and "HTTP 503" in report


def test_load_config_rejects_incomplete_probes(tmp_path):
    bad = tmp_path / "c.yaml"
    bad.write_text("sources:\n  a/b:\n    - {kind: pxweb, url: u}\n    - {kind: manual}\n    - {kind: ftp, url: u}\n",
                   encoding="utf-8")
    with pytest.raises(ValueError) as e:
        cu.load_config(bad)
    msg = str(e.value)
    assert "without table" in msg and "without reason" in msg and "unknown kind" in msg


def test_real_config_covers_every_source():
    sources = cu.load_config()
    # Older years for the timeline (Q84, "<source>_timeline") are fixed past figures: nothing to watch.
    on_disk = {f"{p.parent.parent.name}/{p.parent.name}" for p in schema.RAW_DIR.glob("*/*/SOURCE.md")
               if not p.parent.name.endswith("_timeline")}
    assert set(sources) == on_disk


def test_text_fingerprint():
    a = cu.text_fingerprint("<x>(Was renewed: 2022-12-19)</x><y>(Was renewed: 2022-12-19)</y>", r"Was renewed: [0-9-]+")
    b = cu.text_fingerprint("<x>(Was renewed: 2023-01-02)</x>", r"Was renewed: [0-9-]+")
    assert a.startswith("1 matches") and a != b
    with pytest.raises(cu.ProbeError):
        cu.text_fingerprint("nothing", r"Was renewed: [0-9-]+")
