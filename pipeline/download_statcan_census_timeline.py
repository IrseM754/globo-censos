r"""Download the older Statistics Canada census profiles by census division (2016, 2011 Census, 2011 NHS, 2006,
2001, 1996), for the timeline (QUESTIONS.md Q84), and the profiles for Canada, provinces and territories (2021, 2016, 2011
Census, 2011 NHS) that give the `country` and `province` levels (the 2006, 2001 and 1996 files already include them). The 1996 Census profile
is the newest census before 2001: what the timeline shows at its first year, 2000 (QUESTIONS.md Q125).

The files are the official StatCan downloads, but www12.statcan.gc.ca sits behind a Cloudflare challenge that rejects
automated clients (QUESTIONS.md Q6). They are therefore fetched from the Internet Archive's Wayback Machine captures
of those exact StatCan URLs (`id_` mode = the original bytes as StatCan served them). Each capture is pinned by its
timestamp and checked against the SHA-1 digest that the Wayback CDX index recorded at crawl time and against the
SHA-256 written in SOURCE.md, so a different or damaged file fails loudly. The 2016 file is the one StatCan still
served in March 2026 (the same digest in every capture from 2019-06 to 2026-03).

Usage:  .venv\Scripts\python.exe pipeline/download_statcan_census_timeline.py
Writes  data/raw/canada/census_timeline/<file> and, for the 2021 Canada/provinces profile,
        data/raw/canada/census2021_profile/<file> (SOURCE.md is maintained by hand next to them).
"""
from __future__ import annotations

import base64
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT_DIR = schema.RAW_DIR / "canada" / "census_timeline"
OUT_DIR_2021 = schema.RAW_DIR / "canada" / "census2021_profile"
HEADERS = {"User-Agent": "census-globe-pipeline"}
WAYBACK = "https://web.archive.org/web/{ts}id_/{url}"
# file -> (capture timestamp, original StatCan URL, Wayback SHA-1 (base32), SHA-256)
FILES = {
    "98-401-X2016060_eng_CSV.zip": (
        "20190626194758",
        "https://www12.statcan.gc.ca/census-recensement/2016/dp-pd/prof/details/download-telecharger/comp/"
        "GetFile.cfm?Lang=E&FILETYPE=CSV&GEONO=060",
        "Y4GTJK4LX2PF4FLZ53MCAHTXDWSL7DHC",
        "23068cda624a9eabe4db950768c442e2568a4920a7d71b772d0422a87eb5adbe"),
    "98-316-XWE2011001-701_CSV.zip": (
        "20170721153342",
        "http://www12.statcan.gc.ca/census-recensement/2011/dp-pd/prof/details/download-telecharger/comprehensive/"
        "comp_download.cfm?LANG=E&CTLG=98-316-XWE2011001&FMT=CSV701",
        "GA7L6ILD7UVJ7OAU5S3VVDIWWGLZN5BA",
        "240ea5a1c66402ab6e6686eb6fc84185881f40f69e44b8bf9cef1a9af626f169"),
    "99-004-XWE2011001-701_CSV.zip": (
        "20170721110219",
        "http://www12.statcan.gc.ca/nhs-enm/2011/dp-pd/prof/details/download-telecharger/comprehensive/"
        "comp_download.cfm?LANG=E&CTLG=99-004-XWE2011001&FMT=CSV701",
        "US33LXS6EOYVFJ6N5MZIKWW74IHGNPDX",
        "a821eba0fd74a933ce208f9e5326077d25e7998751f46165972614a9b3d22578"),
    "94-581-XCB2006001.ZIP": (
        "20160428210939",
        "http://www12.statcan.gc.ca/open-gc-ouvert/2006/94-581-XCB2006001.ZIP",
        "OGNAJTP4RB2OOKIUTGURQL3UUW46JGZB",
        "1c0c52016b213c0cd6868058ab2496bd5afbeefa87cf3143e406723fa2b93e65"),
    "95F0495XCB2001001.ZIP": (
        "20170720081855",
        "http://www12.statcan.gc.ca/open-gc-ouvert/2001/95F0495XCB2001001.ZIP",
        "AKRQNRO7RQFV4ZFJ74V6TLIGXL2FDXYX",
        "ddc969c67bc460daac841a9a12944496c9e913038132b97ff893bcf6cda7bf6e"),
    # Profile of Census Divisions and Subdivisions, 1996 Census (also Canada, provinces and territories). Same digest
    # in the captures of 2020-06, 2021-02, 2022-01 and 2026-02.
    "95F0181XDB96001.ZIP": (
        "20200605063032",
        "https://www12.statcan.gc.ca/open-gc-ouvert/1996/95F0181XDB96001.ZIP",
        "4MMHQCFUIUUTO2NTVRM5QECIBSNQRVXA",
        "dc3c41093a725a2de1bf1cac7a2ba6af636c87c9a23e9ce9170bd20cd1af0543"),
    # Canada, provinces and territories (levels `country` and `province`)
    "98-401-X2016059_eng_CSV.zip": (
        "20190626192654",
        "https://www12.statcan.gc.ca/census-recensement/2016/dp-pd/prof/details/download-telecharger/comp/"
        "GetFile.cfm?Lang=E&FILETYPE=CSV&GEONO=059",
        "LODYSXAUPKAF6QM25PFKLZQ5LMHAYYPG",
        "e4735a710cfdffdea8b844c06ddf1a85d338ed51d943d31a210718dbd0b2e7c4"),
    "98-316-XWE2011001-101_CSV.zip": (
        "20171017041132",
        "http://www12.statcan.gc.ca/census-recensement/2011/dp-pd/prof/details/download-telecharger/comprehensive/"
        "comp_download.cfm?LANG=E&CTLG=98-316-XWE2011001&FMT=CSV101",
        "7UJTA4ATUXEA3JYN6P22T4TZ2OZ25F6A",
        "ce5cac861ad1a2c8c091f127d991ddd57ec76d3f1be83045c559f02fb5e3c2c2"),
    "99-004-XWE2011001-101_CSV.zip": (
        "20170720080948",
        "http://www12.statcan.gc.ca/nhs-enm/2011/dp-pd/prof/details/download-telecharger/comprehensive/"
        "comp_download.cfm?LANG=E&CTLG=99-004-XWE2011001&FMT=CSV101",
        "QHPZBDOHIM54O2XWKVRUTBOONO4NVCAR",
        "4bbc9844cdca7d925e6691f38cf2de628b49cdabe5c40e4cd42a009735a4adbb"),
}
# Census Profile 2021 for Canada, provinces and territories: stored with the 2021 census-division profile (same
# source_id canada/census2021_profile). Same digest in the January and June 2023 captures.
FILES_2021 = {
    "98-401-X2021001_eng_CSV.zip": (
        "20230107203058",
        "https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/download-telecharger/comp/"
        "GetFile.cfm?Lang=E&FILETYPE=CSV&GEONO=001",
        "J46ZJ44CHRDB4GKAGTCP7JATSHHY5A7Z",
        "6cfd0268e768ea1177f4d95fe08dc617cd552b44eee907a3eda69ee24abd078b"),
}


def check(data: bytes, sha1_b32: str, sha256: str) -> None:
    if base64.b32encode(hashlib.sha1(data).digest()).decode() != sha1_b32:
        raise ValueError("SHA-1 differs from the Wayback CDX digest")
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError("SHA-256 differs from SOURCE.md")


def main() -> int:
    jobs = [(OUT_DIR, n, spec) for n, spec in FILES.items()] + [(OUT_DIR_2021, n, spec) for n, spec in FILES_2021.items()]
    for out_dir, name, (ts, url, sha1_b32, sha256) in jobs:
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / name
        if path.is_file():
            check(path.read_bytes(), sha1_b32, sha256)
            print("ok (present)", name)
            continue
        r = requests.get(WAYBACK.format(ts=ts, url=url), headers=HEADERS, timeout=600)
        r.raise_for_status()
        check(r.content, sha1_b32, sha256)
        path.write_bytes(r.content)
        print("downloaded", name, len(r.content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
