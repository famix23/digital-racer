"""Select already-rendered product images for five priority search landing pages."""
from html.parser import HTMLParser
import re
import unicodedata
from urllib.parse import urlsplit

PRIORITY = {
    "/shop/pubg-mobile-accounts/m416-glacier/": r"glacier",
    "/shop/pubg-mobile-accounts/x-suits/": r"x[ -]?suits?|blood raven|pharaoh",
    "/shop/pubg-mobile-car-cards/": r"bentley|bentayga|continental gtc|flying spur",
    "/shop/pubg-mobile-popularity/": r"popularity|\bpop\b",
    "/shop/pubg-mobile-in-game-items/": r"brain[ -]?rot",
}
PRIORITY_FILES = {route.strip("/") + "/index.html": route for route in PRIORITY}


class VisibleProductImages(HTMLParser):
    def __init__(self, route, site):
        super().__init__()
        self.site = site
        self.pattern = re.compile(PRIORITY[route], re.I)
        self.image_class = ("collection-product" if route.startswith("/shop/pubg-mobile-accounts/") else "product-card")
        self.product_link = ""
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            href = attrs.get("href", "") or ""
            classes = (attrs.get("class", "") or "").split()
            self.product_link = href if href.startswith("/p/") and self.image_class in classes else ""
        if tag != "img" or not self.product_link or len(self.urls) >= 4:
            return
        src = attrs.get("src", "") or ""
        parsed = urlsplit(src)
        if not re.fullmatch(r"/images/(?:optimized|uploads)/[^/]+\.(?:webp|png|jpe?g)", parsed.path, re.I):
            return
        if parsed.netloc or parsed.scheme or parsed.query or parsed.fragment:
            return
        alt = unicodedata.normalize("NFKC", attrs.get("alt", "") or "")
        if not alt.strip() or not self.pattern.search(alt + " " + self.product_link):
            return
        url = self.site + src
        if url not in self.urls:
            self.urls.append(url)

    def handle_endtag(self, tag):
        if tag == "a":
            self.product_link = ""


def priority_images(route, markup, site):
    parser = VisibleProductImages(route, site)
    parser.feed(markup)
    return parser.urls
