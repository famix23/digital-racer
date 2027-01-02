"""Check the localized shop directory is truthful, crawlable and current."""
from html.parser import HTMLParser
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from build_international_shop import ROUTES, SITE, CATEGORIES

ROOT = Path(__file__).resolve().parents[1]

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links, self.alt, self.canonical, self.images = [], {}, [], []
        self.lang = None
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a["lang"]
        if tag == "link" and a.get("rel") == "alternate":
            self.alt[a["hreflang"]] = a["href"]
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a["href"])
        if tag == "a":
            self.links.append(a.get("href", ""))
        if tag == "img":
            self.images.append(a)

def main():
    manifest = {p["url"]: p for p in json.loads((ROOT / "p/index.json").read_text())}
    catalog = Page((ROOT / "catalog.html").read_text())
    robots = (ROOT / "robots.txt").read_text()
    assert SITE + "/sitemap-international.xml" in robots
    assert SITE + "/sitemap.xml" in robots
    sitemap = ET.parse(ROOT / "sitemap-international.xml")
    assert [x.find("{*}loc").text for x in sitemap.findall("{*}url")] == [SITE + x for x in ROUTES.values()]
    sets = []
    for lang, route in ROUTES.items():
        raw = (ROOT / route.strip("/") / "index.html").read_text()
        page = Page(raw)
        assert page.lang == lang and page.canonical == [SITE + route]
        assert page.alt == {l: SITE + r for l, r in ROUTES.items()}
        assert route in catalog.links and 'content="index,follow"' in raw
        assert "/catalog" in page.links
        for _, category_route, *_ in CATEGORIES:
            assert category_route in page.links
        product_links = [link for link in page.links if link.startswith("/p/")]
        assert len(product_links) == len(set(product_links)) == len(page.images)
        assert len(product_links) >= 6 and set(product_links) <= manifest.keys()
        assert all(i.get("alt") and i.get("src", "").startswith("/images/uploads/") for i in page.images)
        assert "USD" in raw and "wa.me/923454342911" in raw
        assert "noindex" not in raw
        sets.append(product_links)
    assert sets[0] == sets[1]
    print(f"Passed two localized shop directories, {len(sets[0])} actual product links each, reciprocal alternates and sitemap discovery.")
if __name__ == "__main__":
    main()
