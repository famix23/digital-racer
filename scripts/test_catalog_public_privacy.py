"""Audit each published catalog record and generated product content surface."""
import html
import json
import re
from pathlib import Path

from catalog_seller_privacy import findings

ROOT = Path(__file__).resolve().parents[1]
DATA_FILES = ("inventory.json", "assets/catalog-index.json", "assets/catalog-search.json", "p/index.json")
STRUCTURED = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
META = re.compile(r'<meta (?:name|property)="(?:description|og:description|twitter:description|og:title|twitter:title)" content="([^"]*)"')
HEADINGS = re.compile(r'<h1\b[^>]*>(.*?)</h1>', re.S)
RESELLER_BODY = re.compile(r'<div data-reseller-body[^>]*>(.*?)</div>', re.S)
TAGS = re.compile(r'</?(?:strong|em|u|table|thead|tbody|tr|th|td)(?:\s[^>]*)?>')


def rows(data):
    return data["items"] if isinstance(data, dict) else data


def scan_page(text):
    for pattern in (META, HEADINGS, RESELLER_BODY):
        for value in pattern.findall(text):
            yield from findings(html.unescape(TAGS.sub("", value)))
    for raw in STRUCTURED.findall(text):
        item = json.loads(raw)
        if isinstance(item, dict) and item.get("@type") == "Product":
            yield from findings({k: item.get(k) for k in ("name", "description", "image", "url")})


def main():
    errors = []
    indexes = {}
    for filename in DATA_FILES:
        records = rows(json.loads((ROOT / filename).read_bytes()))
        indexes[filename] = records
        for number, record in enumerate(records, start=1):
            if problems := sorted(set(findings(record))):
                errors.append(f"{filename} record {number}: {', '.join(problems)}")
    routes = indexes["p/index.json"]
    for route in routes:
        url = route["url"]
        page = (ROOT / url.strip("/") / "index.html").read_text(encoding="utf-8")
        if problems := sorted(set(scan_page(page))):
            errors.append(f"{url}: {', '.join(problems)}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Seller privacy scan passed for {len(routes)} product pages and all four public catalog data files.")


if __name__ == "__main__":
    main()
