"""Check the Arabic pilot stays synchronized with the canonical car directory."""
from html.parser import HTMLParser
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from build_arabic_shop import AR, EN, SITE, LANGUAGES

class Doc(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.lang = None
        self.direction = None
        self.canonicals = []
        self.alternates = {}
        self.links = []
        self.images = []
        self.robots = []
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang, self.direction = a.get("lang"), a.get("dir")
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a["href"])
        if tag == "link" and a.get("rel") == "alternate":
            code = a["hreflang"]
            assert code not in self.alternates
            self.alternates[code] = a["href"]
        if tag == "img":
            self.images.append(a)
        if tag == "meta" and a.get("name") == "robots":
            self.robots.append(a.get("content", ""))

def validate(root):
    root = Path(root)
    ar = Doc((root / AR.lstrip("/") / "index.html").read_text(encoding="utf-8"))
    en = Doc((root / EN.lstrip("/") / "index.html").read_text(encoding="utf-8"))
    expected = {lang: SITE + route for lang, route in LANGUAGES.items()}
    assert ar.lang == "ar" and ar.direction == "rtl" and en.lang == "en"
    assert ar.alternates == en.alternates == expected
    assert ar.canonicals == [SITE + AR] and en.canonicals == [SITE + EN]
    assert AR in en.links and EN in ar.links
    assert ar.robots == ["index,follow"]
    inventory = json.loads((root / "inventory.json").read_text(encoding="utf-8"))
    inventory = inventory if isinstance(inventory, list) else inventory["items"]
    manifest = json.loads((root / "p/index.json").read_text(encoding="utf-8"))
    assert len(inventory) == len(manifest)
    car_routes = {m["url"] for item, m in zip(inventory, manifest)
                  if item["category"] == "Car Card"}
    ar_routes = [p for p in ar.links if p.startswith("/p/")]
    assert len(ar_routes) == len(set(ar_routes)) and set(ar_routes) == car_routes
    assert all(img["src"].startswith("/images/uploads/") and img["alt"] and
               img.get("width") and img.get("height") for img in ar.images)
    assert any(p.startswith("https://wa.me/923454342911?") for p in ar.links)
    sitemap = ET.parse(root / "sitemap-ar.xml")
    assert [e.find("{*}loc").text for e in sitemap.findall("{*}url")] == [SITE + AR]
    assert {e.text for e in sitemap.findall(".//{http://www.google.com/schemas/sitemap-image/1.1}loc")} == {SITE + a["src"] for a in ar.images}
    robots = (root / "robots.txt").read_text(encoding="utf-8")
    assert "Sitemap: " + SITE + "/sitemap-ar.xml" in robots
    assert "Sitemap: " + SITE + "/sitemap.xml" in robots
    print(f"Passed international SEO pilot: {len(car_routes)} distinct listing routes, {len(ar.images)} images, reciprocal language links and localized sitemap.")

if __name__ == "__main__":
    validate(Path(__file__).resolve().parents[1])
