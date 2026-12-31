"""Regression checks for the scoped car-card image SEO pilot."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib, json, re
from urllib.parse import quote, unquote
import xml.etree.ElementTree as ET
from car_image_seo import REVIEWED_LABELS, car_image_alt, car_card_subject

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://www.digitalracer.store"
ROUTE = "/shop/pubg-mobile-car-cards/"

class Images(HTMLParser):
    def __init__(self):
        super().__init__(); self.images = []
    def handle_starttag(self, tag, attrs):
        if tag == "img": self.images.append(dict(attrs))

def test():
    from priority_sitemap_images import priority_images
    items = json.loads((ROOT / "inventory.json").read_text())["items"]
    manifest = json.loads((ROOT / "p/index.json").read_text())
    sitemap = {e.find("{*}loc").text: [i.find("{*}loc").text for i in e.findall("{*}image")]
               for e in ET.parse(ROOT / "sitemap.xml").getroot()}
    markup = (ROOT / "shop/pubg-mobile-car-cards/index.html").read_text()
    category_images = sitemap[HOST + ROUTE]
    assert category_images == priority_images(ROUTE, markup, HOST)
    assert 4 < len(category_images) <= 16 and len(category_images) == len(set(category_images))
    page_images = Images(); page_images.feed(markup)
    assert set(category_images) <= {HOST + x["src"] for x in page_images.images if x.get("src","").startswith("/images/")}
    assert any("Ferrari" in x.get("alt","") for x in page_images.images if HOST + x.get("src","") in category_images)
    assert any("Bentley" in x.get("alt","") for x in page_images.images if HOST + x.get("src","") in category_images)
    assert "PUBG Mobile Car Skins" in markup and "Ferrari" in markup
    count = 0
    for item, entry in zip(items, manifest):
        if not car_card_subject(item): continue
        count += 1
        url = entry["url"]
        page = (ROOT / url.strip("/") / "index.html").read_text()
        parser = Images(); parser.feed(page)
        hero = next(x for x in parser.images if x.get("id") == "main-display-img")
        file = unquote(hero["src"])
        reviewed = REVIEWED_LABELS.get(file)
        if reviewed:
            assert hero["alt"] == reviewed["alt"], url
            assert int(hero["width"]) == reviewed["width"] and int(hero["height"]) == reviewed["height"]
        assert HOST + hero["src"] in sitemap[HOST + url], url
        assert "window.drCarImageAlts" in page, url
        for image in parser.images:
            if "gal-thumb" in image.get("class",""):
                data = REVIEWED_LABELS.get(unquote(image.get("src","")))
                if data: assert data["alt"] == image["alt"], url
        assert '<link rel="canonical" href="' + HOST + url + '">' in page
    for url, record in REVIEWED_LABELS.items():
        source = ROOT / url.lstrip("/")
        assert source.is_file(), url
        assert hashlib.sha256(source.read_bytes()).hexdigest() == record["sha256"], "Review changed image: " + url
    assert car_image_alt({"title":"Karambit knife skin", "category":"Car Card"}) is None
    assert car_image_alt({"title":"Bentley account", "category":"Account"}) is None
    print(f"Passed car image SEO pilot: {count} eligible products, {len(REVIEWED_LABELS)} reviewed images, {len(category_images)} category sitemap images.")

if __name__ == "__main__":
    test()
