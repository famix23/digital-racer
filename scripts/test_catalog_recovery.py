#!/usr/bin/env python3
"""Protect product-first catalog discovery and reviewed search snippets."""
from collections import Counter
from hashlib import sha256
from html import unescape
from pathlib import Path
import json
import re

from build_feature_collections import groups_for, route
from build_shop_hubs import CATALOG_FEATURES, FEATURE_GROUPS, FEATURE_PRIORITY, catalog_feature_links, feature_examples

ROOT = Path(__file__).resolve().parents[1]

def main():
    raw = json.loads((ROOT / "inventory.json").read_text(encoding="utf-8"))
    inventory = raw if isinstance(raw, list) else raw["items"]
    manifest = json.loads((ROOT / "p/index.json").read_text(encoding="utf-8"))
    overrides = json.loads((ROOT / "content/product-title-overrides.json").read_text(encoding="utf-8"))
    assert len(inventory) == len(manifest)
    products = []
    for item, entry in zip(inventory, manifest):
        assert entry["title"] == item["title"]
        title = next((item[k] for k in ("original_title", "source_title", "seller_title")
                      if isinstance(item.get(k), str) and item[k].strip()),
                     overrides.get(item["title"], item["title"]))
        products.append({"url": entry["url"], "display_title": title,
                         "category": item["category"], "raw": item})

    catalog = (ROOT / "catalog.html").read_text(encoding="utf-8")
    start, end = "<!-- SEO:CATALOG_FEATURE_LINKS:BEGIN -->", "<!-- SEO:CATALOG_FEATURE_LINKS:END -->"
    assert catalog.count(start) == catalog.count(end) == 1
    assert catalog.split(start, 1)[1].split(end, 1)[0] == catalog_feature_links(products)
    all_links = re.findall(r'href="(/shop/[^"]+)"', catalog.split(start, 1)[1].split(end, 1)[0])
    assert len(set(all_links)) == len(all_links)
    collections = {c["slug"]: route(c["slug"], 1) for c, _ in groups_for(products)}
    for slug in ("pharaoh", "m416-fool"):
        assert (route(slug, 1) in all_links) == (slug in collections)
    for dest in all_links:
        if "#" not in dest:
            target = (ROOT / dest.strip("/") / "index.html").read_text(encoding="utf-8")
            assert 'rel="canonical" href="https://www.digitalracer.store' + dest + '"' in target
            assert 'class="product-card collection-product"' in target
    assert catalog_feature_links([]) == ""
    for hub, category, anchor, _ in CATALOG_FEATURES:
        predicate = next(g[3] for g in FEATURE_GROUPS[hub] if g[0] == anchor)
        found = [p for p in reversed(products) if p["category"] == category and predicate(p["display_title"].casefold())]
        direct = {"glacier-m416": "m416-glacier", "x-suits": "x-suits", "ferrari-car-cards": "ferrari"}
        href = collections.get(direct.get(anchor)) or f"/shop/{hub}/#{anchor}"
        assert (href in all_links) == bool(found), (href, "stale or missing catalog shortcut")
        if not found:
            continue
        page = (ROOT / "shop" / hub / "index.html").read_text(encoding="utf-8")
        marker = f'<section class="dr-feature-card" id="{anchor}">'
        assert page.count(marker) == 1, (href, "missing feature anchor")
        section = page.split(marker, 1)[1].split("</section>", 1)[0]
        links = re.findall(r'href="(/p/[^"]+/)"', section)
        expected = [p["url"] for p in feature_examples(anchor, found)]
        assert links == expected, (href, "wrong featured product links")
        assert len(links) == len(set(links)) <= 4
        # Removal/reclassification of a reviewed product must fall back to
        # real current products in the same matching group.
        removed = set(FEATURE_PRIORITY.get(anchor, ()))
        fallback = [p for p in found if p["url"] not in removed]
        assert feature_examples(anchor, fallback) == fallback[:4]

    snippets = json.loads((ROOT / "content/product-search-recovery.json").read_text(encoding="utf-8"))
    assert all(re.fullmatch(r"/p/[a-z0-9-]+/", url) for url in snippets)
    assert all(re.fullmatch("[a-f0-9]{64}", entry["source_description_sha256"])
               and 20 <= len(entry["title"]) <= 65 for entry in snippets.values())
    assert max(Counter(entry["title"] for entry in snippets.values()).values(), default=0) <= 1
    reviewed = 0
    for p in products:
        entry = snippets.get(p["url"])
        item = p["raw"]
        if not entry or item["title"] != entry["source_title"] or sha256(item["description"].encode()).hexdigest() != entry["source_description_sha256"]:
            continue
        html = (ROOT / p["url"].strip("/") / "index.html").read_text(encoding="utf-8")
        title = unescape(re.search(r"<title>(.*?)</title>", html).group(1))
        description = unescape(re.search(r'<meta name="description" content="([^"]+)"', html).group(1))
        # A collision-safe listing suffix is permissible. The selected buyer
        # term must still be the main title and the actual current price visible.
        assert title.startswith(entry["title"]), (p["url"], title)
        assert description.startswith(entry["facts"]), (p["url"], description)
        assert f'${item["price"]} USD' in description, (p["url"], "current USD listing price missing")
        assert 120 <= len(description) <= 155
        assert f'<link rel="canonical" href="https://www.digitalracer.store{p["url"]}">' in html
        reviewed += 1
    print(f"Passed: {len(all_links)} catalog item shortcuts and {reviewed} active source-guarded product search snippets.")

if __name__ == "__main__":
    main()
