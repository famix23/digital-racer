#!/usr/bin/env python3
"""Wait until production serves the sitemap URLs from this checkout.

Catalog publishes can land in GitHub before Cloudflare finishes uploading the
new static assets and catalog packs. A fixed short sleep is not enough for a
large inventory, and a premature live audit then reports 404 pages and missing
related-product inbound links.
"""
from __future__ import annotations

from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://www.digitalracer.store"
UA = "DigitalRacer-DeployWait/1.0 (public HTTP health check)"
TIMEOUT = 12
MAX_WAIT_SECONDS = 12 * 60
POLL_SECONDS = 15
# HTML probes only need the status and a short body. The live sitemap is ~3.7 MB,
# so a 200 KB cap hid newer URLs near the end of sitemap.xml and made the wait loop
# until the 12-minute timeout.
HTML_FETCH_LIMIT = 200_000
SITEMAP_FETCH_LIMIT = 20_000_000


def fetch_limit_for(url: str) -> int:
    return SITEMAP_FETCH_LIMIT if url.rstrip("/").rsplit("/", 1)[-1] in ("sitemap.xml", "sitemap-ar.xml") else HTML_FETCH_LIMIT


def fetch(url: str, limit: int | None = None) -> tuple[int | None, str]:
    request = Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    max_bytes = fetch_limit_for(url) if limit is None else limit
    try:
        with urlopen(request, timeout=TIMEOUT) as response:
            return response.status, response.read(max_bytes).decode("utf-8", "replace")
    except HTTPError as exc:
        return exc.code, exc.read(2000).decode("utf-8", "replace")
    except (URLError, TimeoutError, OSError):
        return None, ""


def supplemental_sitemap_urls() -> dict[str, set[str]]:
    """Only consider localization sitemap files that exist in this checkout."""
    result = {}
    for name in ("sitemap-ar.xml",):
        path = ROOT / name
        if path.is_file():
            urls = {item.find("{*}loc").text for item in ET.parse(path).findall("{*}url")}
            if not urls:
                raise ValueError(f"Empty supplemental sitemap: {name}")
            result[HOST + "/" + name] = urls
    return result


def expected_probe_urls() -> list[str]:
    sitemap = ET.parse(ROOT / "sitemap.xml")
    urls = [item.find("{*}loc").text for item in sitemap.findall("{*}url")]
    manifest = json.loads((ROOT / "p/index.json").read_text(encoding="utf-8"))
    probes = [HOST + "/sitemap.xml", HOST + "/"]
    probes.extend(HOST + entry["url"] for entry in manifest[-8:])
    shop_pages = [url for url in urls if "/shop/" in url][-4:]
    probes.extend(shop_pages)
    # Keep order while dropping duplicates.
    seen = set()
    ordered = []
    for url in probes:
        if url and url not in seen:
            seen.add(url)
            ordered.append(url)
    return ordered


def production_ready(local_urls: set[str], probes: list[str],
                     supplemental: dict[str, set[str]] | None = None) -> tuple[bool, str]:
    status, body = fetch(HOST + "/sitemap.xml")
    if status != 200:
        return False, f"live sitemap HTTP {status}"
    missing = [url for url in probes if url.startswith(HOST + "/p/") or "/shop/" in url]
    live_has_all = all(url in body for url in missing)
    if not live_has_all:
        absent = [url for url in missing if url not in body]
        return False, "live sitemap missing " + ", ".join(absent[:4])
    for url in probes:
        code, _ = fetch(url)
        if code != 200:
            return False, f"{url} HTTP {code}"
    # A larger but stale sitemap is not sufficient: require each expected URL.
    # Permit additional inventory published concurrently on a newer main commit.
    try:
        nodes = ET.fromstring(body).findall("{*}url")
        live_urls = {item.find("{*}loc").text for item in nodes}
    except (ET.ParseError, AttributeError):
        return False, "malformed live main sitemap"
    if len(live_urls) != len(nodes) or None in live_urls:
        return False, "live main sitemap has duplicate or missing URLs"
    live_count = len(live_urls)
    missing_urls = local_urls - live_urls
    if missing_urls:
        return False, "live main sitemap missing checkout URLs: " + ", ".join(sorted(missing_urls)[:4])
    # Main sitemap may remain byte-identical during a localized release. Require
    # the additional sitemap, its discovery signal, and each localized URL.
    supplemental = supplemental or {}
    if supplemental:
        robots_status, robots = fetch(HOST + "/robots.txt")
        if robots_status != 200:
            return False, f"live robots.txt HTTP {robots_status}"
        advertised = {line.strip() for line in robots.splitlines()}
        for sitemap_url, expected in supplemental.items():
            if "Sitemap: " + sitemap_url not in advertised:
                return False, "live robots.txt missing " + sitemap_url
            code, xml = fetch(sitemap_url)
            if code != 200:
                return False, f"{sitemap_url} HTTP {code}"
            try:
                actual = {item.find("{*}loc").text for item in ET.fromstring(xml).findall("{*}url")}
            except (ET.ParseError, AttributeError):
                return False, "malformed live supplemental sitemap: " + sitemap_url
            if not expected.issubset(actual):
                return False, "live supplemental sitemap missing checkout URLs: " + sitemap_url
            for url in sorted(expected):
                code, _ = fetch(url)
                if code != 200:
                    return False, f"{url} HTTP {code}"
    return True, f"live sitemap {live_count} URLs and {len(probes)} probes returned 200; {len(supplemental)} supplemental sitemap(s) verified"


def main() -> None:
    sitemap = ET.parse(ROOT / "sitemap.xml")
    local_urls = {item.find("{*}loc").text for item in sitemap.findall("{*}url")}
    probes = expected_probe_urls()
    supplemental = supplemental_sitemap_urls()
    deadline = time.time() + MAX_WAIT_SECONDS
    last = "not checked"
    while time.time() < deadline:
        ready, last = production_ready(local_urls, probes, supplemental)
        print(last, flush=True)
        if ready:
            print("Production deploy is serving the current sitemap probes.", flush=True)
            return
        time.sleep(POLL_SECONDS)
    raise SystemExit("Production did not serve the current sitemap before the wait expired: " + last)


if __name__ == "__main__":
    main()
