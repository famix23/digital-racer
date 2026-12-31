"""Select already-rendered product images for priority search landing pages."""
from html.parser import HTMLParser
import re
import unicodedata
from urllib.parse import urlsplit

PRIORITY = {
    "/shop/pubg-mobile-accounts/": r"account|mythic|glacier|x[ -]?suit|gun[ -]?lab|level",
    "/shop/pubg-mobile-accounts/pharaoh/": r"pharaoh|pharoah",
    "/shop/pubg-mobile-accounts/m416-fool/": r"fool",
    "/shop/pubg-mobile-car-cards/ferrari/": r"ferrari",
    "/shop/pubg-mobile-accounts/m416-glacier/": r"glacier",
    "/shop/pubg-mobile-accounts/x-suits/": r"x[ -]?suits?|blood raven|pharaoh",
    "/shop/pubg-mobile-car-cards/": r"bentley|bentayga|continental gtc|flying spur|batur|ferrari|laferrari|supercar|car skin|car card",
    "/shop/pubg-mobile-popularity/": r"popularity|\bpop\b",
    "/shop/pubg-mobile-in-game-items/": r"brain[ -]?rot",
}
PRIORITY_FILES = {route.strip("/") + "/index.html": route for route in PRIORITY}


class VisibleProductImages(HTMLParser):
    def __init__(self, route, site):
        super().__init__()
        self.site = site
        self.pattern = re.compile(PRIORITY[route], re.I)
        self.car_hub = route == "/shop/pubg-mobile-car-cards/"
        self.limit = 16 if self.car_hub else 4
        self.image_class = ("collection-product" if route.count("/") == 4 else "product-card")
        self.product_link = ""
        self.urls = []
        self.ferrari_urls = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            href = attrs.get("href", "") or ""
            classes = (attrs.get("class", "") or "").split()
            self.product_link = href if href.startswith("/p/") and self.image_class in classes else ""
        if tag != "img" or not self.product_link or len(self.urls) >= self.limit and not self.car_hub:
            return
        src = attrs.get("src", "") or ""
        parsed = urlsplit(src)
        if not re.fullmatch(r"/images/(?:optimized|uploads)/[^/]+\.(?:webp|png|jpe?g|avif)", parsed.path, re.I):
            return
        if parsed.netloc or parsed.scheme or parsed.query or parsed.fragment:
            return
        alt = unicodedata.normalize("NFKC", attrs.get("alt", "") or "")
        if not alt.strip() or not self.pattern.search(alt + " " + self.product_link):
            return
        url = self.site + src
        if self.car_hub and re.search(r"karambit|knife|nine.tails", alt + " " + self.product_link, re.I):
            return
        if self.car_hub and re.search(r"ferrari|laferrari", alt + " " + self.product_link, re.I):
            self.ferrari_urls.add(url)
        if url not in self.urls:
            self.urls.append(url)

    def handle_endtag(self, tag):
        if tag == "a":
            self.product_link = ""


def priority_images(route, markup, site):
    parser = VisibleProductImages(route, site)
    parser.feed(markup)
    if parser.car_hub:
        # Include the current Ferrari images as well as Bentley; do not let the
        # featured Bentley event slots monopolize all sitemap entries.
        ferrari = [url for url in parser.urls if url in parser.ferrari_urls]
        other = [url for url in parser.urls if url not in ferrari]
        return (other[:max(0, parser.limit - min(4, len(ferrari)))] + ferrari[:4])[:parser.limit]
    return parser.urls
