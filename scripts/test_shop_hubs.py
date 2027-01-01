#!/usr/bin/env python3
"""Guard canonical shop pages, current inventory links, category content, and sitemap inclusion."""
from html import unescape
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://www.digitalracer.store"

def main():
    config = json.loads((ROOT / "content/shop-hubs.json").read_text(encoding="utf-8"))
    raw = json.loads((ROOT / "inventory.json").read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw["items"]
    manifest = json.loads((ROOT / "p/index.json").read_text(encoding="utf-8"))
    assert len(items) == len(manifest), "Inventory and product manifest must match"
    sitemap = ET.parse(ROOT / "sitemap.xml")
    urls = {node.find("{*}loc").text for node in sitemap.findall("{*}url")}
    assert len(config) == 6 and len({h["slug"] for h in config}) == 6
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    catalog = (ROOT / "catalog.html").read_text(encoding="utf-8")
    # Keep the two principal search snippets readable without touching supplier titles.
    for page_name, markup in (("home", home), ("catalog", catalog)):
        title = re.search(r"<title>(.*?)</title>", markup, flags=re.S)
        summary = re.search(r'<meta name="description" content="([^"]+)"', markup)
        assert title and summary, (page_name, "missing SEO snippet")
        assert len(unescape(title.group(1))) <= 60, (page_name, "long browser title")
        assert 70 <= len(unescape(summary.group(1))) <= 160, (page_name, "meta description length")

    for hub in config:
        slug = hub["slug"]
        target = "/shop/" + slug + "/"
        canonical = HOST + target
        page = (ROOT / "shop" / slug / "index.html").read_text(encoding="utf-8")
        assert canonical in urls, (slug, "sitemap")
        assert '<link rel="canonical" href="' + canonical + '">' in page, (slug, "canonical")
        assert '<meta name="robots" content="index,follow">' in page, (slug, "indexability")
        assert 'name="description"' in page and hub["description"] in page, (slug, "summary")
        assert page.count("<h1>") == 1, (slug, "one h1")
        assert page.count("adsbygoogle.js") == 1, (slug, "one ad client")
        if slug == "pubg-mobile-car-cards":
            assert "Bentley" in hub["seo_title"] and "November 20, 2026" in page, "Bentley event metadata missing"
            assert 'href="/shop/pubg-mobile-car-cards/"' in home, "Homepage Bentley shopping link missing"
            assert '<meta property="og:image" content="https://www.digitalracer.store/images/' in page, "Bentley social image missing"
            assert '<meta name="twitter:card" content="summary_large_image">' in page, "Bentley Twitter preview missing"

        # Homepage shopping categories must open the matching canonical /shop/ hub.
        assert 'href="' + target + '"' in home, (slug, "category link should open shop hub")
        assert 'data-filter="' + hub["category"] + '"' in catalog, (slug, "catalog filter missing")
        scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, flags=re.S)
        assert len(scripts) == 1, (slug, "schema")
        payload = json.loads(scripts[0])
        graph = payload.get("@graph") or [payload]
        schema = next(item for item in graph if item.get("@type") == "CollectionPage")
        faq = next(item for item in graph if item.get("@type") == "FAQPage")
        assert schema["url"] == canonical
        breadcrumb = schema.get("breadcrumb", {}).get("itemListElement", [])
        assert [part.get("name") for part in breadcrumb] == ["Home", hub["category"]], (slug, "breadcrumb schema")
        assert breadcrumb[0].get("item") == HOST + "/", (slug, "breadcrumb URLs")
        assert breadcrumb[1].get("item") == canonical, (slug, "hub breadcrumb URL")
        assert schema.get("inLanguage") == "en", (slug, "inLanguage")
        offer = schema.get("offers") or {}
        assert offer.get("@type") == "AggregateOffer", (slug, "AggregateOffer")
        assert offer.get("priceCurrency") == "USD" and offer.get("offerCount", 0) > 0, (slug, "offer counts")
        assert "AggregateRating" not in page and '"Review"' not in page, (slug, "no fabricated ratings")
        if slug == "pubg-mobile-car-cards":
            assert "Ordering from Saudi Arabia, the UAE, Kuwait, Qatar, the USA or elsewhere?" in page, (slug, "primary international markets")
            assert "final amount, exchange rate and payment fees in your currency before paying" in page, (slug, "international price clarity")
        else:
            assert "Ordering from the USA, UK, Europe, Australia, or New Zealand?" in page, (slug, "international buyers")
        faqs = hub.get("faqs") or []
        assert len(faqs) >= 3, (slug, "faq count")
        assert 'class="dr-shop-faq"' in page and "Frequently asked questions" in page, (slug, "visible FAQ")
        questions = [item.get("name") for item in faq.get("mainEntity", [])]
        assert questions == [item["question"] for item in faqs], (slug, "FAQ schema questions")
        for item in faqs:
            assert item["question"] in page and item["answer"] in page, (slug, "FAQ copy missing", item["question"])
        featured = [(manifest[i], item) for i, item in enumerate(items)
                    if item["category"] == hub["category"]][::-1]
        if slug == "pubg-mobile-car-cards":
            # The existing Bentley event policy pins Bentley offers, while
            # other car-card offers remain available in the full directory.
            bentley = [(entry, item) for entry, item in featured
                       if "bentley" in (item.get("original_title") or
                           item.get("source_title") or item["title"]).casefold()]
            if bentley:
                featured = bentley
        expected = [entry["url"] for entry, _ in featured[:12]]
        # All current category products have direct HTML links from the hub.
        all_category = [manifest[i] for i, item in enumerate(items) if item["category"] == hub["category"]]
        featured_set = set(expected)
        remaining = [x for x in all_category if x["url"] not in featured_set]
        directory_urls = re.findall(r'<a class="product-card directory-product" href="([^"]+)"', page)
        from build_shop_hubs import DIRECTORY_PAGE_SIZE
        total_pages = max(1, (len(remaining) + DIRECTORY_PAGE_SIZE - 1) // DIRECTORY_PAGE_SIZE)
        assert len(directory_urls) <= DIRECTORY_PAGE_SIZE, (slug, "oversized first directory")
        for number in range(2, total_pages + 1):
            route = target + "page/" + str(number) + "/"
            assert 'href="' + route + '"' in page, (slug, "pagination link missing", number)
            subpage = (ROOT / "shop" / slug / "page" / str(number) / "index.html").read_text(encoding="utf-8")
            assert '<link rel="canonical" href="' + HOST + route + '">' in subpage
            assert '<meta name="robots" content="index,follow">' in subpage
            assert 'href="' + target + '"' in subpage
            sublinks = re.findall(r'<a class="product-card directory-product" href="([^"]+)"', subpage)
            assert 0 < len(sublinks) <= DIRECTORY_PAGE_SIZE, (slug, number, "invalid page size")
            directory_urls.extend(sublinks)
        assert directory_urls == [x["url"] for x in remaining], (slug, "paginated directory out of date")
        assert len(set(expected + directory_urls)) == len(all_category), (slug, "directory missing product")
        actual = re.findall(r'<a class="product-card" href="([^"]+)"', page)
        assert expected == actual, (slug, "stale product list", expected, actual)
        featured_section = page.split('<div class="cards dr-shop-grid">', 1)[1].split('<details class="listing-directory"', 1)[0].split('class="dr-feature-groups"', 1)[0]
        thumbnails = re.findall(r'<img class="category-thumb prod-img" src="([^"]+)" alt="([^"]+)" loading="lazy"', featured_section)
        assert thumbnails and len(thumbnails) <= len(expected), (slug, "visible product images")
        assert all(source.startswith(("/images/", "https://")) and label.strip() for source, label in thumbnails), (slug, "image URL and alt")
        assert page.count('class="dr-product-tile dr-shop-tile"') >= len(expected), (slug, "catalog card contract")
        schema_urls = [x["url"] for x in schema["mainEntity"]["itemListElement"]]
        assert schema_urls == [HOST + route for route in expected], (slug, "structured links")
        body = page.split("<main", 1)[1].split("</main>", 1)[0]
        plain = unescape(re.sub(r"<[^>]+>", " ", body))
        assert len(plain.split()) >= 300, (slug, "thin hub page")
        assert "noindex" not in page.lower(), (slug, "unexpected noindex")
        for linked in config:
            if linked["slug"] != slug:
                assert 'href="/shop/' + linked["slug"] + '/">' in page, (slug, "missing canonical category link")
    # Check every collection page against the unchanged seller-title inventory.
    from build_feature_collections import groups_for, route, PAGE_SIZE, VISUAL_COUNT, glacier_level, COLLECTIONS
    assert glacier_level("M416 Glacier Lv4 + UMP Max") == 4
    assert glacier_level("M416 Glacier + UMP Max") == 0
    assert glacier_level("M4 Glacier Lv.7") == 7
    overrides = json.loads((ROOT / "content/product-title-overrides.json").read_text(encoding="utf-8"))
    products = []
    for item, entry in zip(items, manifest):
        supplied = next((item.get(key) for key in ("original_title", "source_title", "seller_title")
                         if isinstance(item.get(key), str) and item.get(key).strip()), None)
        products.append({"category": item["category"], "display_title": supplied if supplied is not None else overrides.get(item["title"], item["title"]), "url": entry["url"], "price": item.get("price"), "raw": item})
    checked = 0
    expected_slugs = {item["slug"] for item in COLLECTIONS}
    assert expected_slugs >= {"m416-glacier", "x-suits", "mummy", "m416-fool", "conqueror", "sports-car", "m762", "pharaoh", "ace", "old-accounts", "ferrari"}
    for collection, matches in groups_for(products):
        slug = collection["slug"]
        parent = collection["parent"]
        parent_page = (ROOT / parent.lstrip("/") / "index.html").read_text(encoding="utf-8")
        if slug == "m416-glacier":
            matches = sorted(matches[:PAGE_SIZE], key=lambda p: -glacier_level(p["display_title"])) + matches[PAGE_SIZE:]
        assert 'href="' + route(slug, 1) + '"' in parent_page
        total = (len(matches) + PAGE_SIZE - 1) // PAGE_SIZE
        all_links = []
        for number in range(1, total + 1):
            target = route(slug, number)
            page = (ROOT / target.lstrip("/") / "index.html").read_text(encoding="utf-8")
            assert HOST + target in urls, (target, "missing from sitemap")
            assert '<link rel="canonical" href="' + HOST + target + '">' in page
            assert '<meta name="robots" content="index,follow">' in page
            assert page.count("<h1>") == 1
            assert 'href="' + parent + '"' in page
            if number == 1:
                title = re.search(r"<title>(.*?)</title>", page, flags=re.S)
                summary = re.search(r'<meta name="description" content="([^"]+)"', page)
                assert title and collection["seo_title"].replace("&", "&amp;") in title.group(1), (target, "buyer-intent title")
                assert summary and 140 <= len(unescape(summary.group(1))) <= 170, (target, "meta description length")
                assert 'FAQPage' in page and 'BreadcrumbList' in page and 'AggregateOffer' in page, (target, "collection schema")
                assert "AggregateRating" not in page, (target, "no fabricated ratings")
            for other_number in range(1, total + 1):
                assert 'href="' + route(slug, other_number) + '"' in page
            links = re.findall(r'<a class="product-card collection-(?:product|link)" href="([^"]+)"', page)
            chunk = matches[(number-1)*PAGE_SIZE:number*PAGE_SIZE]
            assert links == [p["url"] for p in chunk], (target, "wrong or missing listing links")
            if slug == "m416-glacier" and number == 1:
                featured = re.findall(r'<a class="product-card collection-product" href="([^"]+)"', page)
                level_by_url = {p["url"]: glacier_level(p["display_title"]) for p in chunk}
                featured_max = sum(level_by_url[url] == 7 for url in featured)
                assert featured_max == min(VISUAL_COUNT, sum(level == 7 for level in level_by_url.values()))
            assert len(set(links)) == len(links)
            assert page.count('class="dr-product-tile dr-shop-tile"') == len(links), (target, "all listings must be tiles")
            assert page.count('class="prod-img-wrap"') == len(links), (target, "photo or honest missing-photo state")
            assert page.count('class="prod-price"') == len(links), (target, "all cards expose price")
            if total > 1:
                assert "<summary>All pages</summary>" in page, (target, "compact navigation")

            payload = json.loads(re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, flags=re.S)[0])
            graph = payload.get("@graph") or [payload]
            schema = next(item for item in graph if item.get("@type") == "CollectionPage")
            crumbs = next(item for item in graph if item.get("@type") == "BreadcrumbList")
            assert schema["url"] == HOST + target and schema["mainEntity"]["numberOfItems"] == len(links)
            assert [item["url"] for item in schema["mainEntity"]["itemListElement"]] == [HOST + link for link in links]
            assert crumbs["itemListElement"][0]["item"] == HOST + "/"
            assert crumbs["itemListElement"][1]["item"] == HOST + parent
            offer = schema.get("offers") or {}
            assert offer.get("@type") == "AggregateOffer" and offer.get("priceCurrency") == "USD"
            all_links.extend(links)
            checked += 1
        assert all_links == [p["url"] for p in matches]
    print(f"Passed {checked} feature collection pages with complete source-backed product links and sitemap.")
    print(f"Passed: {len(config)} canonical category hubs, metadata, internal navigation, real products and sitemap links.")

if __name__ == "__main__":
    main()
    from test_catalog_recovery import main as recovery_checks
    recovery_checks()
    from test_car_image_seo import test as car_image_checks
    car_image_checks()
    from test_arabic_shop import validate as arabic_checks
    arabic_checks(ROOT)
