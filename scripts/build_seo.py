#!/usr/bin/env python3
"""
Digital Racer SEO build script (Python 3 standard library only).

Run from anywhere after inventory.json changes:

    python3 scripts/build_seo.py

It reads inventory.json and (re)writes:
  * p/<slug>/index.html  - one pre-rendered page per product (copied from product.html,
                           so it keeps the exact same look and JavaScript)
  * p/index.json         - title/price -> clean URL map used by the site's JavaScript
  * the <!-- SEO:HEAD --> block in index.html, catalog.html and product.html
  * the <!-- SEO:GRID --> pre-rendered product cards in index.html and catalog.html
  * sitemap.xml and robots.txt

The output is deterministic: running it twice without changing inventory.json produces
no diff. Everything inside p/ is owned by this script and is deleted and rebuilt on
every run. Use `--check` to exit non-zero if any file would change (handy in CI).
"""
from collections import Counter, defaultdict
from reseller_descriptions import HASH_FILE, render_source, verify_description
import html
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata
from urllib.parse import quote, urlsplit

# ---------------------------------------------------------------- site settings
SITE_URL = "https://www.digitalracer.store"  # canonical host (no trailing slash)
SITE_NAME = "Digital Racer"
WHATSAPP = "923454342911"
HOME_TITLE = "PUBG Mobile Accounts, Car Cards & UC | Digital Racer"
HOME_DESC = ("Browse PUBG Mobile accounts, car cards, UC top-ups, in-game items and "
             "rank boosting. See USD prices and product photos. Buy directly on WhatsApp.")
CATALOG_TITLE = "PUBG Mobile Catalog: Car Cards & Accounts | Digital Racer"
CATALOG_DESC = ("Compare PUBG Mobile car cards, M416 Glacier and Inferno Helmet accounts, UC top-ups, "
                "Frostwave packs and Karambit listings. View photos and USD prices.")
LOGO_PATH = "/images/icons/icon-512.png"
CATEGORY_LABELS = {"Account": "PUBG Mobile Account", "Car Card": "PUBG Mobile Car Skin Card",
                   "UC Top-Up": "PUBG Mobile UC Top-Up", "In-Game Items": "PUBG Mobile In-Game Item",
                   "Rank Boosting": "PUBG Mobile Rank Boosting Service", "Popularity": "PUBG Mobile Popularity"}
CATEGORY_HUBS = {
    "Account": "/shop/pubg-mobile-accounts/",
    "Car Card": "/shop/pubg-mobile-car-cards/",
    "UC Top-Up": "/shop/pubg-mobile-uc-top-ups/",
    "In-Game Items": "/shop/pubg-mobile-in-game-items/",
    "Popularity": "/shop/pubg-mobile-popularity/",
    "Rank Boosting": "/shop/pubg-mobile-rank-boosting/",
}


def category_hub_path(category):
    return CATEGORY_HUBS.get(category) or "/catalog"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = "p"  # pre-rendered product pages live at /p/<slug>/

CHECK_ONLY = "--check" in sys.argv
changed = []


# ---------------------------------------------------------------- helpers
def path(*parts):
    return os.path.join(ROOT, *parts)


def read(rel):
    with open(path(rel), encoding="utf-8") as f:
        return f.read()


ADSENSE_SCRIPT = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3636750354534911" crossorigin="anonymous"></script>'
ADSENSE_AUTHORIZATION = "google.com, pub-3636750354534911, DIRECT, f08c47fec0942fa0\n"


THEME_HEAD = (
    '<script>(function(){var theme="dark";try{if(localStorage.getItem("digitalracer-theme")==="light")theme="light";}catch(e){}'
    'document.documentElement.setAttribute("data-dr-theme",theme);document.documentElement.style.colorScheme=theme;})();</script>\n'
    '<link rel="stylesheet" href="/assets/theme.css">\n'
    '<script src="/assets/theme.js" defer></script>\n'
)


def with_adsense(content):
    """Provide one AdSense loader and consistent accessible themes on every HTML page.

    Applied by the generator to home, catalog, all products, editorial articles,
    shop hubs and standalone information pages. Idempotent for --check rebuilds.
    """
    if "<head>" not in content or "</head>" not in content:
        raise ValueError("HTML page is missing its head")
    if ADSENSE_SCRIPT not in content:
        content = content.replace("<head>", "<head>\n" + ADSENSE_SCRIPT, 1)
    if '<link rel="stylesheet" href="/assets/theme.css">' not in content:
        content = content.replace("</head>", THEME_HEAD + "</head>", 1)
    return content


def write(rel, content):
    if rel.endswith(".html"):
        content = with_adsense(content)
    full = path(rel)
    old = None
    if os.path.exists(full):
        with open(full, encoding="utf-8") as f:
            old = f.read()
    if old == content:
        return
    changed.append(rel)
    if CHECK_ONLY:
        return
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def esc(s):
    return html.escape(str(s), quote=True)


def strip_symbols(s):
    """Drop emoji / decorative symbols and supplier separators, collapse whitespace."""
    out = []
    for ch in str(s):
        cat = unicodedata.category(ch)
        if cat in ("So", "Sk", "Cs", "Co", "Cn") or cat.startswith("C") and ch not in "\n\t":
            out.append(" ")
        elif ch in "\u200d\ufe0f\ufe0e":
            continue
        else:
            out.append(ch)
    s = "".join(out)
    s = s.replace("*", " ").replace('"', ", ").replace("\u2e31", " ")
    s = re.sub(r"\s*,\s*(,\s*)+", ", ", s)
    s = re.sub(r"\(\s*\)", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" ,|-")
    return s


def truncate(s, limit):
    if len(s) <= limit:
        return s
    cut = s[: limit - 1]
    if " " in cut[limit // 2:]:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,|-·") + "…"


def slugify(s):
    s = unicodedata.normalize("NFKD", strip_symbols(s)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    if len(s) > 70:
        s = s[:70]
        s = s[: s.rfind("-")] if "-" in s[35:] else s
    return s.strip("-") or "item"


def img_path(raw):
    """Mirror formatImagePath() in the site JS, and URL-encode it."""
    if not raw or not str(raw).strip():
        return ""
    p = str(raw).strip()
    if "\\" in p or p.startswith("//") or any(ord(c) < 32 for c in p):
        return ""
    if re.match(r"^[a-z][a-z0-9+.-]*:", p, re.I):
        u = urlsplit(p)
        return p if u.scheme == "https" and u.netloc and not u.username and not u.password else ""
    if not p.startswith("/"):
        p = "/" + p
    return quote(p, safe="/()@!$&'*+,;=:-._~")


def abs_url(p):
    return p if p.startswith("http") else SITE_URL + p


def fmt_price(price):
    try:
        return f"{float(str(price).replace('$', '').replace(',', '').strip()):.2f}"
    except ValueError:
        return None


def jsonld(obj):
    s = json.dumps(obj, ensure_ascii=False, indent=1)
    return '<script type="application/ld+json">\n' + s.replace("</", "<\\/") + "\n</script>"


def replace_block(text, begin, end, content, fname):
    pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end), re.S)
    matches = pattern.findall(text)
    if len(matches) != 1:
        sys.exit(f"build_seo: expected exactly one '{begin}' ... '{end}' block in {fname}, found {len(matches)}")
    return pattern.sub(lambda m: begin + content + end, text)


def replace_one(text, regex, repl, fname, what):
    new, n = re.subn(regex, repl, text, count=1, flags=re.S)
    if n != 1:
        sys.exit(f"build_seo: could not find {what} in {fname} (product.html markup changed?)")
    return new


def parse_description(text):
    """Python port of parseDescription() in product.html (with HTML escaping)."""
    out, in_list = [], False
    for line in (text or "").split("\n"):
        t = line.strip()
        if t.startswith("-"):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{esc(t[1:].strip())}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            if t:
                out.append(f"<p>{esc(t)}</p>")
    if in_list:
        out.append("</ul>")
    return "".join(out)


# ---------------------------------------------------------------- data
TITLE_OVERRIDES = json.loads(read("content/product-title-overrides.json"))
# Keep verified title corrections synchronized with the browser's original-title renderer.
js = read("assets/storefront.js")
js_overrides = json.dumps(TITLE_OVERRIDES, ensure_ascii=False, indent=2)
js = replace_block(js, "/* PRODUCT_TITLE_OVERRIDES:BEGIN */",
                   "/* PRODUCT_TITLE_OVERRIDES:END */",
                   "\nconst DR_TITLE_OVERRIDES = Object.freeze(" + js_overrides + ");\n",
                   "assets/storefront.js")
write("assets/storefront.js", js)
data = json.loads(read("inventory.json"))
items = data if isinstance(data, list) else (data.get("items") or data.get("products") or data.get("inventory") or [])
reviewed_descriptions = json.loads(HASH_FILE.read_text(encoding="utf-8"))
for item in items:
    verify_description(item, reviewed_descriptions)

# Display-only legacy-prefix corrections use a frozen, explicit mapping rather than
# changing inventory identities or stripping titles from future imports.
# Verified original_title/source_title/seller_title always wins, including when
# the seller genuinely included 'PUBG Mobile Account'.
reserved_routes = json.loads(read("content/catalog-reserved-routes.json"))
if len(reserved_routes) != len(set(reserved_routes)) or any(
    not re.fullmatch(r"/p/[a-z0-9-]+/", route) for route in reserved_routes
):
    raise ValueError("Invalid reserved catalog routes")
products, used = [], {route.strip("/").rsplit("/", 1)[-1] for route in reserved_routes}
for it in items:
    title = str(it.get("title") or "")
    if not title.strip():
        continue
    slug = slugify(title)
    if it.get("asset_bundle") is True:
        slug = "pubg-mobile-listing-" + slug
    if slug in used:
        price_slug = re.sub(r"[^0-9]+", "-", str(it.get("price", ""))).strip("-")
        slug = f"{slug}-{price_slug}" if price_slug else slug
        n = 2
        base = slug
        while slug in used:
            slug = f"{base}-{n}"
            n += 1
    used.add(slug)
    images = []
    for raw in [it.get("thumbnail") or it.get("image") or it.get("img") or ""] + list(it.get("gallery") or []):
        p = img_path(raw)
        if p and p != "/" and p not in images:
            images.append(p)
    category = it.get("category") or "Product"
    desc_raw = it.get("description") or ""
    # Do not incorrectly label unrelated game merchandise as PUBG Mobile.
    # Use an explicitly supported game attribution from the listing itself.
    category_label = CATEGORY_LABELS.get(category, f"PUBG Mobile {category}")
    category_context = (it.get("source_game") or "") + " " + desc_raw
    if category == "In-Game Items" and "pubg mobile" not in (title + " " + category_context).casefold():
        category_label = "In-Game Item"
    # Prefer the exact, supplied reseller title for all categories. The original
    # inventory title remains the immutable listing identity and URL slug source.
    supplied = next((it.get(key) for key in ("original_title", "source_title", "seller_title")
                     if isinstance(it.get(key), str) and it.get(key).strip()), None)
    display_title = supplied if supplied is not None else TITLE_OVERRIDES.get(title, title)
    clean_title = strip_symbols(title)
    products.append({
        "raw": it,
        "title": title,
        "display_title": display_title,
        "clean_display_title": strip_symbols(display_title),
        "clean_title": clean_title,
        "slug": slug,
        "url": f"/{OUT_DIR}/{slug}/",
        "price": it.get("price", ""),
        "price_num": fmt_price(it.get("price", "")),
        "category": category,
        "cat_label": category_label,
        "images": images,
        "desc_raw": desc_raw,
        "desc_clean": strip_symbols(desc_raw),
    })



def keyword_safe_description(p):
    """Add genuine game/category context to metadata only when source text omits it.

    The generic In-Game Items category may cover unrelated games, so never
    infer PUBG Mobile for those items without explicit source attribution.
    Seller-provided text is never rewritten or padded in inventory.json.
    """
    source = p["desc_clean"] or p["clean_display_title"]
    safe = {"Account", "Car Card", "UC Top-Up", "Rank Boosting", "Popularity"}
    if p["category"] in safe and "pubg mobile" not in source.casefold():
        return f"{p['cat_label']}. {source}"
    return source


def _privacy_clean_meta(text):
    """Keep generated snippets free of seller contact details."""
    from catalog_seller_privacy import findings
    cleaned = strip_symbols(text)
    if any(True for _ in findings(cleaned)):
        return ""
    return cleaned


def _listing_specs(p):
    blob = " ".join([
        p.get("clean_display_title") or "",
        p.get("desc_clean") or "",
        str(p["raw"].get("account_level") or ""),
        str(p["raw"].get("highest_tier") or ""),
    ])
    specs = []
    level = p["raw"].get("account_level")
    if not level:
        match = re.search(r"\b(?:account\s+)?(?:lv|lvl|level)\.?\s*(\d{1,3})\b", blob, re.I)
        if match:
            level = match.group(1)
    if level:
        specs.append("Lv " + str(level).strip())
    labs = re.search(r"\b(\d+)\s*(?:x\s*)?(?:gun[\s-]*labs?|gunlabs?)\b", blob, re.I)
    if labs:
        specs.append(labs.group(1) + " Gun Labs")
    mythics = re.search(r"\b(\d+)\s*(?:x\s*)?mythics?\b", blob, re.I)
    if mythics:
        specs.append(mythics.group(1) + " Mythics")
    return specs


def original_product_meta(p):
    """Write factual 120-155 character snippets from real listing facts only."""
    price_text = f"${p['price']} USD"
    delivery = "Last listed price" if p["raw"].get("reference_only") is True else "Order on WhatsApp"
    specs = _listing_specs(p)
    lead = f"{p['cat_label']} · {price_text}"
    if specs:
        lead += " · " + ", ".join(specs)
    lead += f" · {delivery}."
    summary = _privacy_clean_meta(p["desc_clean"] or p["clean_display_title"])
    title = _privacy_clean_meta(p["clean_display_title"]) or p["cat_label"]
    if summary and title.casefold() not in summary.casefold():
        summary = f"{title}. {summary}"
    elif not summary:
        summary = title
    text = (lead + " " + summary).strip()
    if len(text) < 120:
        extra = " Confirm server and delivery on WhatsApp before payment."
        text = (text + extra).strip()
    if len(text) < 120:
        text = (text + " " + title).strip()
    if len(text) > 155:
        text = truncate(text, 155)
    return fit_meta_length(text)


def fit_meta_length(text):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) > 155:
        text = truncate(text, 155)
    pad = " Confirm region and delivery on WhatsApp."
    guard = 0
    while len(text) < 120 and guard < 4:
        text = (text.rstrip("… ") + pad).strip()
        if len(text) > 155:
            text = truncate(text, 155)
        guard += 1
    if len(text) < 120:
        text = (text + " USD listing details.").strip()
    return text[:155]


RECOVERY_SNIPPETS = json.loads(read("content/product-search-recovery.json"))


def reviewed_recovery_snippet(p):
    """Use a reviewed search snippet only while its exact listing source is unchanged."""
    entry = RECOVERY_SNIPPETS.get(p["url"])
    if not entry or p["title"] != entry["source_title"]:
        return None
    if hashlib.sha256(p["desc_raw"].encode("utf-8")).hexdigest() != entry["source_description_sha256"]:
        return None
    return entry


def product_meta_base(p):
    recovery = reviewed_recovery_snippet(p)
    if recovery:
        text = (f"{recovery['facts']} Listed price: ${p['price']} USD.")
        if p["raw"].get("reference_only") is True:
            text = text.replace("Listed price:", "Last listed price:")
        safe = _privacy_clean_meta(text)
        if safe:
            return fit_meta_length(safe)
    supplied = p["raw"].get("seo_description")
    if isinstance(supplied, str) and supplied.strip():
        cleaned = _privacy_clean_meta(supplied)
        if cleaned:
            fitted = fit_meta_length(cleaned)
            if 120 <= len(fitted) <= 155:
                return fitted
    return original_product_meta(p)


META_BASES = {p["url"]: product_meta_base(p) for p in products}
# Keep every generated snippet unique and inside the 120-155 character window.
_used_meta = {}
for _index, _product in enumerate(products):
    _text = fit_meta_length(META_BASES[_product["url"]])
    if _text in _used_meta:
        _suffix = f" · Listing {_index + 1}"
        _text = fit_meta_length(truncate(_text, 155 - len(_suffix)) + _suffix)
        _n = 2
        _base = _text
        while _text in _used_meta:
            _extra = f" · {_n}"
            _text = fit_meta_length(truncate(_base, 155 - len(_extra)) + _extra)
            _n += 1
    _used_meta[_text] = _product["url"]
    META_BASES[_product["url"]] = _text
META_COUNTS = Counter(META_BASES.values())

IMAGE_MAP = json.loads(read("assets/image-map.json")) if os.path.exists(path("assets/image-map.json")) else {}

def display_image(image, size=480):
    return IMAGE_MAP.get(image, {}).get(str(size), image)

def sitemap_product_images(images):
    """List the rendered hero image first, retaining existing original image URLs."""
    originals = [abs_url(image) for image in images]
    if not originals:
        return []
    hero = abs_url(display_image(images[0], 960))
    return list(dict.fromkeys([hero, *originals]))[:1000]  # Google image sitemap limit per URL


def card_html(p, indent, eager=False):
    """Same markup as createCardHTML() in index.html / catalog.html."""
    img = display_image(p["images"][0]) if p["images"] else ""
    badge = f'<div class="prod-badge">{esc(p["raw"].get("badge"))}</div>' if p["raw"].get("badge") else ""
    extra = f' item-card" data-category="{esc(p["category"])}' if indent == "catalog" else ""
    image_html = (f'<img src="{esc(img)}" class="prod-img" alt="{esc(p["display_title"])}" {'fetchpriority="high"' if eager else 'loading="lazy"'} decoding="async" onerror="this.style.display=\'none\'">' if img else '<span style="color: var(--muted); padding: 1rem; display: block;">No image available</span>')
    message = (f"Hello Digital Racer! I want to buy {p['display_title']} "
               f"(listed ${p['price']} USD). Please confirm availability and delivery. "
               f"Product: {SITE_URL}{p['url']}")
    whatsapp = "https://wa.me/" + WHATSAPP + "?text=" + quote(message, safe="")
    return ('<div class="dr-product-tile">'
            + f'<a href="{p["url"]}" class="product-card{extra}">'
            f'<div class="prod-img-wrap">{image_html} {badge}</div>'
            f'<div class="prod-content"><div class="prod-category">{esc(p["category"])}</div>'
            f'<div class="prod-title">{esc(p["display_title"])}</div>'
            f'<div class="prod-footer"><div class="prod-price">${esc(p["price"])} USD</div><div class="prod-btn">View</div></div></div></a>'
            + f'<a class="dr-card-whatsapp" href="{esc(whatsapp)}" target="_blank" rel="noopener noreferrer" '
              'aria-label="Chat about this product on WhatsApp">Chat to Buy on WhatsApp ↗</a></div>')


def head_tags(title, desc, canonical, image=None, og_type="website", extra_meta="", ld=(), image_alt=None):
    lines = [
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
    ]
    if canonical:
        lines.append(f'<link rel="canonical" href="{esc(canonical)}">')
    lines += [
        '<meta name="theme-color" content="#050505">',
        '<link rel="icon" href="/favicon.ico" sizes="32x32">',
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        '<link rel="apple-touch-icon" href="/images/icons/apple-touch-icon.png">',
        f'<meta property="og:site_name" content="{SITE_NAME}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
    ]
    if canonical:
        lines.append(f'<meta property="og:url" content="{esc(canonical)}">')
    if image:
        lines.append(f'<meta property="og:image" content="{esc(abs_url(image))}">')
        if image_alt:
            lines.append(f'<meta property="og:image:alt" content="{esc(image_alt)}">')
    lines += [
        f'<meta name="twitter:card" content="{"summary_large_image" if image else "summary"}">',
        f'<meta name="twitter:title" content="{esc(title)}">',
        f'<meta name="twitter:description" content="{esc(desc)}">',
    ]
    if image:
        lines.append(f'<meta name="twitter:image" content="{esc(abs_url(image))}">')
    if extra_meta:
        lines.append(extra_meta)
    lines += [jsonld(x) for x in ld]
    return "\n" + "\n".join(lines) + "\n"


ORG = {
    "@type": "Organization",
    "@id": SITE_URL + "/#organization",
    "name": SITE_NAME,
    "sameAs": ["https://www.facebook.com/digitalracerstore"],
    "url": SITE_URL + "/",
    "logo": SITE_URL + LOGO_PATH,
    "contactPoint": {"@type": "ContactPoint", "telephone": "+" + WHATSAPP,
                     "contactType": "customer service", "availableLanguage": ["English"]},
    "areaServed": ["US", "GB", "EU", "AU", "NZ"],
}
WEBSITE = {"@type": "WebSite", "@id": SITE_URL + "/#website", "name": SITE_NAME,
           "url": SITE_URL + "/", "inLanguage": "en",
           "publisher": {"@id": SITE_URL + "/#organization"}}
default_image = next((p["images"][0] for p in products if p["images"]), None)


def crumbs(*pairs):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, **({"item": u} if u else {})}
        for i, (n, u) in enumerate(pairs)]}


# ---------------------------------------------------------------- index.html
def cat_filter(key):
    def f(p):
        c = (p["category"] or "").lower()
        if key == "accounts":
            return "account" in c
        if key == "skins":
            return "car" in c or "skin" in c or "card" in c
        if key == "items":
            return "item" in c
        if key == "boosting":
            return "boost" in c or "rank" in c
        return "uc" in c
    return f


s = read("index.html")
s = replace_block(s, "<!-- SEO:HEAD:BEGIN (generated by scripts/build_seo.py; do not edit by hand) -->",
                  "<!-- SEO:HEAD:END -->",
                  head_tags(HOME_TITLE, HOME_DESC, SITE_URL + "/", default_image,
                            ld=[{"@context": "https://schema.org", "@graph": [ORG, WEBSITE]}]), "index.html")
for key, label in [("accounts", "Account"), ("skins", "Skin"), ("uc", "UC Pack"),
                   ("items", "In-Game Item"), ("boosting", "Rank Boosting Service")]:
    sel = [p for p in products if cat_filter(key)(p)][-4:][::-1]  # newest first (new items are appended)
    inner = ("\n      " + "\n      ".join(card_html(p, "home", eager=(key == "accounts" and i < 2)) for i, p in enumerate(sel)) + "\n      ") if sel else \
        f'\n      <p style="color: var(--muted);">No {label}s available right now.</p>\n      '
    s = replace_block(s, f"<!-- SEO:GRID:{key}:BEGIN -->", f"<!-- SEO:GRID:{key}:END -->", inner, "index.html")
write("index.html", s)

# ---------------------------------------------------------------- catalog.html
# The old catalog duplicated every listing in ~1 MB of HTML/JSON-LD, then fetched
# inventory.json (another ~1.3 MB) and re-rendered it all. Keep an immediately
# usable, crawlable 24-product preview and load a lean feed for interactions.
# Every other product remains linked in the six canonical /shop/ directories,
# in the XML sitemap and in its category-specific related-product graph.
CATALOG_PREVIEW_COUNT = 24
catalog_products = list(reversed(products))  # Current products first.
catalog_preview = catalog_products[:CATALOG_PREVIEW_COUNT]
item_list = {"@context": "https://schema.org", "@type": "ItemList", "name": "Latest Digital Racer catalog products",
             "numberOfItems": len(catalog_preview),
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": SITE_URL + p["url"],
                                  "name": p["clean_display_title"]} for i, p in enumerate(catalog_preview)]}
# Only the fields needed by cards/filters/sorting cross the network initially.
# Title is the verified display title, not a generated SEO rewrite.
catalog_feed = [
    {"title": p["display_title"], "category": p["category"], "price": p["price"],
     "thumbnail": display_image(p["images"][0]) if p["images"] else "",
     "url": p["url"], **({"badge": p["raw"]["badge"]} if p["raw"].get("badge") else {})}
    for p in catalog_products
]
write("assets/catalog-index.json", json.dumps(catalog_feed, ensure_ascii=False, separators=(",", ":")) + "\n")
# Full description searching remains available, but is fetched only when a
# visitor searches: positional alignment with catalog-index.json is checked.
write("assets/catalog-search.json",
      json.dumps([p["desc_raw"] for p in catalog_products], ensure_ascii=False, separators=(",", ":")) + "\n")
s = read("catalog.html")
s = replace_block(s, "<!-- SEO:HEAD:BEGIN (generated by scripts/build_seo.py; do not edit by hand) -->",
                  "<!-- SEO:HEAD:END -->",
                  head_tags(CATALOG_TITLE, CATALOG_DESC, SITE_URL + "/catalog", default_image,
                            ld=[crumbs(("Home", SITE_URL + "/"), ("Catalog", None)), item_list]), "catalog.html")
inner = ("\n    " + "\n    ".join(card_html(p, "catalog", eager=i < 2) for i, p in enumerate(catalog_preview)) + "\n    ") if products else \
    '\n    <p style="color: var(--muted);">No products found matching your search.</p>\n    '
s = replace_block(s, "<!-- SEO:GRID:catalog:BEGIN -->", "<!-- SEO:GRID:catalog:END -->", inner, "catalog.html")
s = re.sub(r'(<p id="catalog-count"[^>]*>).*?(</p>)',
           lambda m: m.group(1) + f"Showing {len(catalog_preview)} of {len(products)} products" + m.group(2), s)
from build_shop_hubs import catalog_feature_links
s = replace_block(s, "<!-- SEO:CATALOG_FEATURE_LINKS:BEGIN -->",
                  "<!-- SEO:CATALOG_FEATURE_LINKS:END -->",
                  catalog_feature_links(products), "catalog.html")
write("catalog.html", s)

# ---------------------------------------------------------------- product.html (generic, ?item= links)
template = read("product.html")
generic = replace_block(template, "<!-- SEO:HEAD:BEGIN (generated by scripts/build_seo.py; do not edit by hand) -->",
                        "<!-- SEO:HEAD:END -->",
                        head_tags("Product Details | Digital Racer",
                                  "Browse PUBG Mobile product details, photos and USD prices. Order directly from Digital Racer on WhatsApp.",
                                  None, default_image, extra_meta='<meta name="robots" content="noindex, follow">'), "product.html")
write("product.html", generic)
template = generic


# These immutable-in-build indexes preserve inventory order and exact matching.
# Previously, the related links and metadata helpers rescanned all products for
# each page. Build the lookup tables once, without changing any rendered output.
CATEGORY_PEERS = defaultdict(list)
CATEGORY_POSITION = {}
TITLE_PEERS = defaultdict(list)
TITLE_POSITION = {}
PRODUCT_BY_URL = {}
GLOBAL_POSITION = {}
for _position, _product in enumerate(products):
    _url = _product["url"]
    _category = _product["category"]
    _title = _product["clean_title"]
    CATEGORY_POSITION[_url] = len(CATEGORY_PEERS[_category])
    CATEGORY_PEERS[_category].append(_product)
    TITLE_POSITION[_url] = len(TITLE_PEERS[_title])
    TITLE_PEERS[_title].append(_product)
    PRODUCT_BY_URL[_url] = _product
    GLOBAL_POSITION[_url] = _position


def related_choices(product, all_products, limit=4):
    """Spread crawlable related-product links across real, same-category items.

    Older pages always picked the first four catalog rows in a category,
    leaving nearly all products without incoming links from product pages.
    Neighbors wrap around each category; small categories use nearby global
    listings as a fallback. No random ordering, invented URLs or paid ranking.
    """
    if len(all_products) < 2:
        return []
    if all_products is products and PRODUCT_BY_URL.get(product["url"]) is product:
        peers = CATEGORY_PEERS[product["category"]]
        idx = CATEGORY_POSITION[product["url"]]
    else:
        peers = [p for p in all_products if p["category"] == product["category"]]
        idx = next(i for i, item in enumerate(peers) if item is product)
    chosen = [peers[(idx + step) % len(peers)]
              for step in range(1, min(len(peers), limit + 1))]
    if len(chosen) < limit:
        global_idx = (GLOBAL_POSITION[product["url"]]
                      if all_products is products and PRODUCT_BY_URL.get(product["url"]) is product
                      else next(i for i, item in enumerate(all_products) if item is product))
        for step in range(1, len(all_products)):
            other = all_products[(global_idx + step) % len(all_products)]
            if other["category"] != product["category"]:
                chosen.append(other)
                if len(chosen) == limit:
                    break
    return chosen


# Preserve the seller's verbatim visible title (H1 and cards). Only the
# HTML title/OG/Twitter titles are shortened to avoid overlong search snippets.
MAX_SEARCH_TITLE_LENGTH = 65


def _short_product_title(p):
    short = truncate(p["clean_display_title"], 60)
    peers = TITLE_PEERS[p["clean_title"]]
    if len(peers) > 1:
        short = (f"{truncate(p['clean_title'], 42)} · Listing "
                 f"{1 + TITLE_POSITION[p['url']]} (${p['price']})")
    return short


def _strip_brand_suffix(text):
    return re.sub(r"\s*\|\s*Digital Racer\s*$", "", str(text or ""), flags=re.I).strip()


def _search_context_label(p):
    if p["category"] == "In-Game Items":
        blob = " ".join([
            p["display_title"], p["desc_raw"],
            str(p["raw"].get("source_game") or ""),
            str(p["raw"].get("seo_title") or ""),
        ]).casefold()
        return "PUBG Mobile Item" if "pubg" in blob else "In-Game Item"
    return {
        "Account": "PUBG Mobile Account",
        "Car Card": "PUBG Mobile Car Card",
        "UC Top-Up": "PUBG Mobile UC",
        "Popularity": "PUBG Mobile Popularity",
        "Rank Boosting": "PUBG Mobile Rank Boost",
    }.get(p["category"], p["cat_label"])


def _has_search_context(text, p):
    folded = str(text or "").casefold()
    if "pubg mobile" in folded:
        return True
    return _search_context_label(p).casefold() in folded


def compose_search_title(p, listing_number=None, source=None):
    """Build a unique ~60-65 character HTML title without changing the H1."""
    body = strip_symbols(_strip_brand_suffix(source if source is not None else (
        p["raw"].get("seo_title") or p["clean_display_title"] or p["display_title"]
    ))) or p["clean_display_title"]
    context = _search_context_label(p)
    extra = " | " + context
    suffix = f" · {listing_number}" if listing_number else ""
    title = truncate(body, MAX_SEARCH_TITLE_LENGTH - len(suffix)) + suffix
    # Truncation can drop a trailing PUBG Mobile phrase, and a bare PUBG label
    # is not enough category context for search snippets.
    if (not _has_search_context(title, p)) or len(title) < 20:
        budget = MAX_SEARCH_TITLE_LENGTH - len(extra) - len(suffix)
        title = truncate(body, max(12, budget)) + extra + suffix
    if len(title) > MAX_SEARCH_TITLE_LENGTH:
        title = truncate(title, MAX_SEARCH_TITLE_LENGTH)
    return title


SEO_SHORT_TITLES = {p["url"]: _short_product_title(p) for p in products}
# Narrow, source-verified search-title pilot. Never changes seller titles or copy.
# Each entry is guarded by the original metadata value; stale overrides are ignored.
FEATURE_FIRST_TITLE_PILOT = {
    "/p/rare-acc-mission-impossible-b-m416-glacier-max-x-suit-ultimate-sets/": ("PUBG Mobile account - RARE ACC MISSION IMPOSSIBLE B + M416 | Digital Racer", "M416 Glacier MAX | Mission Impossible B | X-Suit | PUBG Mobile"),
    "/p/lv74-loaded-id-4-x-suits-pharaoh-igni-gala-anu-macabre-ultimate-32/": ("PUBG Mobile account - Lv74 Loaded ID 4 X-Suits | Digital Racer", "M416 Glacier Lv6 | 4 X-Suits | 32 GunLabs | PUBG Mobile Lv74"),
    "/p/gc-max-account-34-mythics-17-gunlabs-max-glacier-m416-max-scar-l-max/": ("PUBG Mobile account - GC MAX ACCOUNT 34 MYTHICS 17 GUNLABS MAX | Digital Racer", "M416 Glacier MAX | 34 Mythics | 17 GunLabs | PUBG Mobile Lv63"),
    "/p/dc68-lv-71-amf-7-rpmax-109-set-21-mythic-105-weapon-11-lab-m416/": ("PUBG Mobile account - DC68 Lv 71/AMF/7 RPMAX/109 SET 21 MYTHIC | Digital Racer", "M416 Glacier Lv7 MAX | 21 Mythics | PUBG Mobile Lv71 | DC68"),
    "/p/foxy-flare-multiverse-detective-ultimate-m416-glacier-max-pyre/": ("PUBG Mobile account - Foxy Flare + Multiverse Detective | Digital Racer", "M416 Glacier MAX | Pyre Druvaen X-Suit 5★ | PUBG Mobile Account"),
    "/p/l608-lvl-72-amf-v-conqueror-c4s12-207-set-31-mythic-glacier-set-170/": ("PUBG Mobile account - L608 Lvl 72 AMF V Conqueror C4S12 207 | Digital Racer", "M416 Glacier Lv1 | 31 Mythics | 13 Gun Labs | PUBG Mobile Lv72"),
    "/p/l623-lvl-56-id-card-amf-iv-64-set-13-mythic-kakashi-naruto-mythic-59/": ("PUBG Mobile account - L623 Lvl 56 ID CARD AMF IV 64 SET 13 | Digital Racer", "M416 Glacier Ice Lv2 | Kakashi + Naruto Mythic | PUBG Mobile Lv56"),
    "/p/l624-lvl-67-mf-iii-id-card-125-set-9-mythic-18-helmet-1-mythic/": ("PUBG Mobile account - L624 Lvl 67 MF III ID CARD 125 SET 9 | Digital Racer", "M416 Glacier Ice Lv2 | 9 Mythics | Galadria Helmet | PUBG Mobile Lv67"),
    "/p/lvl-74-69-300-mythics-15-gunlabs-m416-glacier-ump-max-majesty/": ("PUBG Mobile account - Lvl 74 69/300 Mythics 15 Gunlabs M416 | Digital Racer", "M416 Glacier | UMP Max | 15 Gun Labs | PUBG Mobile Lv74"),
    "/p/rare-queen-of-riches-chair-emote-set-vigilant-city-forest-elf-m416/": ("PUBG Mobile account - RARE QUEEN OF RICHES CHAIR EMOTE + SET | Digital Racer", "M416 Glacier MAX | Queen of Riches Chair & Set | PUBG Mobile"),
    "/p/dc69-lv-69-since-s19-amf-8-rpmax-122-set-19-mythic-galadria-x-suit/": ("PUBG Mobile account - DC69 Lv 69 SINCE S19/AMF/8 RPMAX/122 SET | Digital Racer", "M416 Glacier MAX | Galadria X-Suit | 15 Labs | PUBG Mobile DC69"),
    "/p/trio-m416-with-b-raven-x-suit-4-star-s19-conqueror-city-defender/": ("PUBG Mobile account - TRIO M416 WITH B-RAVEN X-SUIT 4 STAR S19 | Digital Racer", "M416 Glacier Lv5 | B-Raven X-Suit 4★ | S19 Conqueror | PUBG Mobile"),
    "/p/l340-lvl-65-mf-iii-11-title-86-set-7-mythic-10-backpack-11-helmet-58/": ("PUBG Mobile account - L340 Lvl 65 MF III 11 TITLE 86 SET 7 | Digital Racer", "M416 Glacier Lv3 | 7 Mythics | 5 Lab Weapons | PUBG Mobile Lv65"),
    "/p/l276-lvl-62-mf-iii-11-title-64-set-3-mythic-arthur-shelby-set-51/": ("PUBG Mobile account - L276 Lvl 62 MF III 11 TITLE 64 SET 3 | Digital Racer", "M416 Glacier Lv1 | Arthur Shelby Set | PUBG Mobile Lv62"),
    "/p/68-8-col-green-lambo-duo-xsuit-kill-msg-4-ult-white-mummy-m416/": ("PUBG Mobile account - 68.8+ COL GREEN LAMBO DUO XSUIT KILL MSG | Digital Racer", "M416 Glacier MAX | Green Lambo | White Mummy | 44 Gun Labs | PUBG Mobile"),
    "/p/8-ultimates-pharaoh-x-suit-3-trio-mummy-sets-shelby-super-car-m416/": ("PUBG Mobile account - 8 ULTIMATES PHARAOH X-SUIT 3 TRIO MUMMY | Digital Racer", "M416 Glacier + Sealed | Pharaoh X-Suit 3★ | 8 Ultimates | PUBG Mobile"),
    "/p/63-6-col-inferno-helmet-raven-3-trio-m416-glacier-max-guru-imperial-3/": ("PUBG Mobile account - 63.6 COL INFERNO HELMET RAVEN 3 TRIO | Digital Racer", "M416 Glacier MAX | Inferno Helmet | Raven 3★ | 32 Gun Labs | PUBG Mobile"),
    "/p/anukhara-x-suit-6-almost-max-3-super-cars-m416-glacier-max-4/": ("PUBG Mobile account - ANUKHARA X-SUIT 6 ALMOST MAX 3 SUPER | Digital Racer", "M416 Glacier MAX | Anukhara X-Suit 6★ | 3 Super Cars | PUBG Mobile"),
    "/p/castor-luminous-muse-ultimate-m416-glacier-lv5-goku-gohan-harley-cvo/": ("PUBG Mobile account - Castor + Luminous Muse Ultimate M416 | Digital Racer", "M416 Glacier Lv5 | Galadria X-Suit | Goku + Gohan | PUBG Mobile"),
    "/p/2-xsuits-frost-druvaen-3-duo-m416-glacier-tidal-embrace-lv4-dark/": ("PUBG Mobile account - 2 XSUITS FROST DRUVAEN 3 DUO M416 | Digital Racer", "M416 Glacier | Frost Druvaen 3★ | 18 Gun Labs | PUBG Mobile"),
    "/p/mission-impossible-b-black-light-blue-jersey-s5-s6-rp-outfits-silver-259-99/": ("PUBG Mobile account - Mission Impossible B Black + Light Blue | Digital Racer", "M416 Glacier | Mission Impossible B | Black & Blue Jersey | PUBG Mobile"),
    "/p/76-acc-lvl-95-mythic-artic-wicth-set-gun-slinger-set-21-lab-m416/": ("PUBG Mobile Account - 76 ACC LVL 95 MYTHIC ARTIC WICTH SET GUN | Digital Racer", "M416 Glacier Lv6 | 95 Mythics | 21 Labs | PUBG Mobile Lv76"),
    "/p/143-rare-mythic-s19-conqueror-m416-glacier-max-m416-fool-level-4-bape/": ("PUBG Mobile Account - 143 RARE MYTHIC S19 CONQUEROR M416 | Digital Racer", "M416 Glacier MAX | M416 Fool Lv4 | 143 Rare Mythics | PUBG Mobile"),
    "/p/level-74-kazuya-mishima-set-mythics-44-m416-glacier-lv-2-mythic-lobby/": ("PUBG Mobile Account - Level 74 Kazuya Mishima Set Mythics 44 | Digital Racer", "M416 Glacier Lv2 | Kazuya Mishima Set | 44 Mythics | PUBG Mobile Lv74"),
    "/p/level-74-with-61-mythics-mythic-lobby-4-mythic-sets-21-gun-labs-m416/": ("PUBG Mobile Account - Level 74 With 61 Mythics / Mythic Lobby | Digital Racer", "M416 Glacier Lv6 | 61 Mythics | 21 Gun Labs | PUBG Mobile Lv74"),
    "/p/level-73-with-29-mythics-mythic-lobby-glacier-helmet-11-gun-labs-m416/": ("PUBG Mobile Account - Level 73 With 29 Mythics / Mythic Lobby | Digital Racer", "M416 Glacier Lv2 | 29 Mythics | 11 Gun Labs | PUBG Mobile Lv73"),
    "/p/pubg-s4-s5-conqueror-113-mythics-26-gunlabs-m416-glacier-lv6-level-85/": ("PUBG Mobile Account - S4+S5 Conqueror 113 Mythics 26 Gunlabs | Digital Racer", "M416 Glacier Lv6 | S4+S5 Conqueror | 113 Mythics | PUBG Mobile Lv85"),
    "/p/2x-sports-car-2x-ultimae-mummy-suit-sealed-nether-m416-lvl-5-glacier/": ("PUBG Mobile Account - 2x sports car 2x ultimae mummy suit | Digital Racer", "M416 Glacier Lv4 | Sealed Nether Lv5 | 32 Gun Labs | PUBG Mobile"),
    "/p/galardia-x-suit-4-xsuit-kill-msg-4x-loot-crate-m416-glacier-m416/": ("PUBG Mobile Account - GALARDIA X-SUIT 4 XSUIT KILL MSG 4X LOOT | Digital Racer", "M416 Glacier | Galardia X-Suit 4★ | 55 Gun Labs | PUBG Mobile"),
    "/p/lv77-old-conqueror-s28-c3s7-c6s18-m416-glacier-lv6-ump-8bit-lv4/": ("PUBG Mobile Account - Lv77 OLD Conqueror S28/C3S7/C6S18 M416 | Digital Racer", "M416 Glacier Lv6 | UMP 8bit Lv4 | Conqueror | PUBG Mobile Lv77"),
    "/p/level-68-mythic-14-20-m416-roaring-immolation-lv3-m416-glacier-lv1-63/": ("PUBG Mobile Account - Level 68 Mythic 14/20 M416 Roaring | Digital Racer", "M416 Glacier Lv1 | Roaring Immolation Lv3 | PUBG Mobile Lv68"),
    "/p/lv80-old-conqueror-s29-c8s24-m416-glacier-lv3-avatar-mythic-30-50-131/": ("PUBG Mobile Account - Lv80 OLD Conqueror S29/C8S24 M416 | Digital Racer", "M416 Glacier Lv3 | Conqueror S29 | 131 Gun Skins | PUBG Mobile Lv80"),
    "/p/cheap-foolxglacier-3x-x-suit-pharoah-x-suit-2-star-62-mythic-fashion/": ("PUBG Mobile Account - CHEAP FOOLxGLACIER - 3x X SUIT - PHAROAH | Digital Racer", "M416 Glacier Kill Msg | M416 Fool MAX | 3 X-Suits | PUBG Mobile"),
    "/p/lvl-66-set-81-s-14-max-helm-6-bags-10-m416-glacier-level-1-material-1/": ("PUBG Mobile Account - LVL 66 SET 81 S 14 MAX HELM 6 BAGS 10 | Digital Racer", "M416 Glacier Lv1 | 81 Sets | PUBG Mobile Lv66"),
}
SEO_META_TITLES = {}
for p in products:
    url = p["url"]
    recovery = reviewed_recovery_snippet(p)
    if recovery:
        SEO_META_TITLES[url] = compose_search_title(p, source=recovery["title"])
        continue
    pilot = FEATURE_FIRST_TITLE_PILOT.get(url)
    if (pilot and p["raw"].get("seo_title") == pilot[0]
            and re.search(r"\b(?:m416\s+glacier|glacier\s+m416)\b", p["clean_display_title"], re.I)):
        SEO_META_TITLES[url] = compose_search_title(p, source=pilot[1])
        continue
    SEO_META_TITLES[url] = compose_search_title(p)

# Never introduce duplicate search titles when two supplier titles begin alike.
for _ in range(len(products)):
    counts = Counter(SEO_META_TITLES.values())
    colliding = [url for url, title in SEO_META_TITLES.items() if counts[title] > 1]
    if not colliding:
        break
    before = tuple(SEO_META_TITLES[url] for url in colliding)
    for url in colliding:
        item = PRODUCT_BY_URL[url]
        # Keep the supplier-written H1 unchanged; distinguish the snippet only.
        number = 1 + GLOBAL_POSITION[url]
        SEO_META_TITLES[url] = compose_search_title(item, listing_number=number)
    if before == tuple(SEO_META_TITLES[url] for url in colliding):
        raise ValueError("Product SEO titles are not unique even before shortening")
else:
    raise ValueError("Cannot resolve SEO title collisions")


# Human-useful on-page buyer checks for very brief reseller descriptions.
# Keep the original supplier description and title exactly as provided.
def buyer_verification_notes(p):
    source = re.sub(r"\s+", " ", html.unescape(p["desc_raw"])).strip()
    if len(source) >= 100:
        return ""
    category = p["category"]
    name = p["display_title"].casefold()
    questions = {
        "Account": [
            "Request current inventory screenshots showing the named cosmetics, weapon stages and account level.",
            "Review linked-login, recovery and publisher account-transfer restrictions before paying.",
        ],
        "Car Card": [
            "Confirm the exact vehicle model and finish shown on the card, not just its brand.",
            "Check current stock, supported game region and gifting or friend-waiting conditions.",
        ],
        "In-Game Items": [
            "Confirm the exact item name, quantity, game mode and supported transfer method.",
            "Check player ID, gift eligibility and any active event requirements for this item.",
        ],
        "Popularity": [
            "Confirm the number of points or cards and the exact sending method.",
            "Check the event eligibility, player ID requirements and fulfillment timeframe.",
        ],
        "UC Top-Up": [
            "Verify the stated UC amount, supported version and target account region.",
            "Double-check the player ID; never share passwords or one-time login codes.",
        ],
        "Rank Boosting": [
            "Confirm the target rank, server and season and proposed timeframe.",
            "Review publisher rules and account-access risks before agreeing to the service.",
        ],
    }.get(category, [
        "Confirm the exact item and delivery conditions before ordering.",
        "Compare the current photos and check any publisher restrictions.",
    ])
    if category == "Account":
        if "glacier" in name and "m416" in name:
            questions.append("The title names M416 Glacier; verify its actual upgrade stage in the gallery.")
        if "x-suit" in name or "xsuit" in name or "x suit" in name:
            questions.append("The title mentions an X-Suit; confirm its exact name and stage.")
    elif category == "Car Card" and "bentley" in name:
        questions.append("For the Bentley finish, compare the named vehicle model with the card image.")
    elif category == "In-Game Items":
        if "karambit" in name:
            questions.append("For Karambit offers, confirm the exact knife or gift-card variant.")
        if "sixtino" in name or "taurino" in name:
            questions.append("For this named collectible, verify its variant and upgrade level.")
    entries = "".join("<li>" + esc(q) + "</li>" for q in questions)
    return ('<details class="dr-buyer-checklist">'
            '<summary>Checklist for this listing</summary>'
            '<p><strong>Listed item:</strong> ' + esc(p["display_title"]) +
            ' · <strong>Listed price:</strong> $' + esc(p["price"]) +
            ' USD. This is supplier-provided listing information, not verified current stock.</p>'
            '<ul>' + entries + '</ul>'
            '<p>Review product photographs and confirm availability, region and delivery terms '
            'with Digital Racer before payment.</p></details>')


def listing_region_tag(item):
    for key in ("region", "tag"):
        value = str(item.get(key) or "").strip()
        if value and value.casefold() not in {"not specified", "n/a", "na", "-", "unknown"}:
            return value
    return "Confirm region"


def before_you_order_html(p):
    region = listing_region_tag(p["raw"])
    extra = ""
    if p["category"] == "Car Card":
        extra = (" Ask whether the listed USD price covers your chosen finish, "
                 "and include your game version and region to check gifting eligibility.")
    checklist = buyer_verification_notes(p)
    return (
        "<h2>Buyer / order info</h2>"
        "<p>Confirm the PUBG Mobile server/region for this listing"
        + (" (currently listed as " + esc(region) + ")" if region != "Confirm region" else "")
        + ". Prices are listed in USD. Order on WhatsApp and ask Digital Racer to confirm "
        "listing compatibility, delivery steps and accepted payment options before you pay."
        + extra
        + ' See the <a href="/contact/">international buyer checklist</a>.</p>'
        + checklist
    )


def browse_similar_html(matched):
    if not matched:
        return "<h2>Browse similar</h2><p>Compare more listings in the matching shop category.</p>"
    links = "".join(
        '<a href="' + esc(collection_route_safe(item["slug"])) + '">' + esc(item["feature"]) + "</a>"
        for item in matched
    )
    return "<h2>Browse similar</h2><p>" + links + "</p>"


def collection_route_safe(slug):
    from build_feature_collections import route as collection_route
    return collection_route(slug, 1)


# ---------------------------------------------------------------- product pages
from car_image_seo import car_image_alt, car_card_subject, car_image_dimensions


def product_page(p, others):
    it = p["raw"]
    short = SEO_SHORT_TITLES[p["url"]]
    page_title = SEO_META_TITLES[p["url"]]
    price_txt = f"${p['price']} USD"
    reference_only = it.get("reference_only") is True
    delivery = "Last listed price" if reference_only else "Order on WhatsApp"
    lead = f"{p['cat_label']} · {price_txt} · {delivery}. "
    meta_desc = META_BASES[p["url"]]
    canonical = SITE_URL + p["url"]
    image = p["images"][0] if p["images"] else None
    car_alts = [car_image_alt(p, im, i) for i, im in enumerate(p["images"])] if car_card_subject(p) else []
    car_size = car_image_dimensions(image) if car_alts else None
    car_dimensions = f' width="{car_size[0]}" height="{car_size[1]}"' if car_size else ""

    offer = {"@type": "Offer", "url": canonical, "priceCurrency": "USD",
             "availability": "https://schema.org/OutOfStock" if reference_only else "https://schema.org/InStock", "seller": {"@id": SITE_URL + "/#organization"}}
    if not reference_only and it.get("availability_unverified") is True:
        del offer["availability"]
    if p["price_num"]:
        offer["price"] = p["price_num"]
    product_ld = {"@context": "https://schema.org", "@type": "Product", "@id": canonical + "#product",
                  "name": truncate(p["display_title"], 150), "sku": p["slug"], "category": p["cat_label"],
                  "description": truncate(keyword_safe_description(p), 4900),
                  "image": [abs_url(i) for i in p["images"]], "url": canonical, "offers": offer}
    if not product_ld["image"]:
        del product_ld["image"]
    org_ld = {"@context": "https://schema.org", **ORG}
    hub = category_hub_path(p["category"])
    from build_feature_collections import matching_collections, route as collection_route
    matched = matching_collections(p)
    crumb_pairs = [("Home", SITE_URL + "/"), (p["category"], SITE_URL + hub)]
    if matched:
        primary = matched[0]
        crumb_pairs.append((primary["feature"], SITE_URL + collection_route(primary["slug"], 1)))
    crumb_pairs.append((short, None))
    bc = crumbs(*crumb_pairs)
    extra = ""
    if p["price_num"]:
        extra = (f'<meta property="product:price:amount" content="{p["price_num"]}">\n'
                 f'<meta property="product:price:currency" content="USD">')
    s = replace_block(template, "<!-- SEO:HEAD:BEGIN (generated by scripts/build_seo.py; do not edit by hand) -->",
                      "<!-- SEO:HEAD:END -->",
                      head_tags(page_title, meta_desc, canonical, image, "product", extra,
                                [product_ld, bc, org_ld], image_alt=car_alts[0] if car_alts else p["display_title"]), p["url"])
    f = p["url"]
    # --- body: same elements the page's JavaScript fills in, so it looks identical before/after JS
    crumb_html = '<a href="/">Home</a> / <a href="' + esc(hub) + '" id="bread-cat">' + esc(p["category"]) + "</a>"
    if matched:
        primary = matched[0]
        crumb_html += (' / <a href="' + esc(collection_route(primary["slug"], 1)) + '">'
                       + esc(primary["feature"]) + "</a>")
    crumb_html += " / <span>" + esc(short) + "</span>"
    s = replace_one(s, r'(<div class="breadcrumb">).*?(</div>)',
                    lambda m: m.group(1) + crumb_html + m.group(2), f, "breadcrumb")
    s = replace_one(s, r'(<h1 class="main-title" id="prod-title">).*?(</h1>)',
                    lambda m: m.group(1) + esc(p["display_title"]) + m.group(2), f, "title h1")
    s = replace_one(s, r'(<div class="buy-price" id="prod-price">).*?(</div>)',
                    lambda m: m.group(1) + esc(price_txt) + m.group(2), f, "price")
    s = replace_one(s, r'(<span id="prod-tag">).*?(</span>)',
                    lambda m: m.group(1) + esc(listing_region_tag(it)) + m.group(2), f, "tag")
    specs = ""
    if it.get("account_level"):
        specs += f'\n          <div class="mini-spec" data-extra><span>Account Level</span><span>{esc(it["account_level"])}</span></div>'
    if it.get("highest_tier"):
        specs += f'\n          <div class="mini-spec" data-extra><span>Highest Tier</span><span>{esc(it["highest_tier"])}</span></div>'
    s = replace_one(s, r'(<div class="mini-spec"><span>Delivery</span><span style="color: var\(--accent\);">Instant</span></div>)',
                    lambda m: m.group(1) + specs, f, "specs grid")
    # Unverified pre-launch offers and manually fulfilled services must not promise instant delivery.
    if p["category"] == "Rank Boosting" or it.get("availability_unverified") is True:
        s = s.replace(
            '<div class="mini-spec"><span>Delivery</span><span style="color: var(--accent);">Instant</span></div>',
            '<div class="mini-spec"><span>Delivery</span><span style="color: var(--accent);">Confirm timeframe</span></div>',
            1)
    desc_prefix = ("<p><strong>Pre-launch enquiry: confirm Bentley card stock, final price and gifting "
                   "method via WhatsApp +923454342911 before payment.</strong></p><br>"
                   if it.get("availability_unverified") is True
                   else "<p><strong>Buy now on whatsapp number +923454342911</strong></p><br>")
    if it.get("supplier_listing_id") in reviewed_descriptions:
        body_html = render_source(p["desc_raw"], it.get("description_formatting", []))
        # Canonical pages already contain the complete formatted listing. The
        # legacy item query still renders the product selected by that query.
        assignment = "document.getElementById('prod-desc').innerHTML = mandatoryLine + parseDescription(descText);"
        s = s.replace(assignment, "if (urlParams.has('item')) " + assignment, 1)
    else:
        body_html = parse_description(p["desc_raw"])
    desc_html = ("" if reference_only else desc_prefix) + body_html
    s = replace_one(s, r'(<div class="desc-content" id="prod-desc">)(</div>)',
                    lambda m: m.group(1) + desc_html + m.group(2), f, "description")
    if image:
        multi = len(p["images"]) > 1
        disp = "block" if multi else "none"
        s = replace_one(s, r'<div class="main-nav-btn main-prev" id="main-prev"', f'<div class="main-nav-btn main-prev" id="main-prev" style="display: {disp};"', f, "prev btn")
        s = replace_one(s, r'<div class="main-nav-btn main-next" id="main-next"', f'<div class="main-nav-btn main-next" id="main-next" style="display: {disp};"', f, "next btn")
        s = replace_one(s, r'<img src="" alt="" id="main-display-img"[^>]*>',
                        lambda m: f'<img src="{esc(display_image(image, 960))}" alt="{esc(car_alts[0] if car_alts else p["display_title"])}"{car_dimensions} role="button" tabindex="0" aria-label="Enlarge product image" onkeydown="if(event.key===&quot;Enter&quot;||event.key===&quot; &quot;){{event.preventDefault();this.click()}}" id="main-display-img" data-index="0" fetchpriority="high" onclick="openLightbox(this.getAttribute(\'data-index\'))" style="display: block;">', f, "main image")
        if multi:
            thumbs = "".join(
                f'<img src="{esc(display_image(im))}" alt="{esc(car_alts[i] if car_alts else p["display_title"] + " — image " + str(i + 1))}" role="button" tabindex="0" aria-label="Show {esc(car_alts[i] if car_alts else p["display_title"] + " image " + str(i + 1))}" onkeydown="if(event.key===&quot;Enter&quot;||event.key===&quot; &quot;){{event.preventDefault();this.click()}}" class="gal-thumb {"active" if i == 0 else ""}" loading="lazy" decoding="async" onclick="changeMainImage({i})">'
                for i, im in enumerate(p["images"]))
            s = replace_one(s, r'(<div id="gallery-container" class="gallery-wrap">)(</div>)', lambda m: m.group(1) + thumbs + m.group(2), f, "gallery")
        else:
            s = replace_one(s, r'<div id="gallery-container" class="gallery-wrap"></div>', '<div id="gallery-container" class="gallery-wrap" style="display: none;"></div>', f, "gallery")
    if it.get("availability_unverified") is True:
        msg = (f"Hello Digital Racer! Please confirm the exact item, availability, region, "
               f"gifting method and final price for: {p['display_title']} (listed ${p['price']} USD).")
    else:
        msg = f"Hello Digital Racer! I want to acquire: {p['display_title']} for ${p['price']} USD."
    s = replace_one(s, r'<a href="#" class="whatsapp-btn" id="buy-btn">',
                    lambda m: f'<a href="https://wa.me/{WHATSAPP}?text={esc(quote(msg, safe=""))}" class="whatsapp-btn" id="buy-btn">', f, "buy button")
    if it.get("availability_unverified") is True:
        s = s.replace("\n          Buy Now\n        </a>", "\n          Check Availability\n        </a>", 1)
        s = s.replace("Order directly from Digital Racer using Buy Now.",
                      "Pre-launch enquiry: confirm exact item and delivery before payment.", 1)
    rel = "".join(
        f'<a href="{o["url"]}" class="rel-card"><img src="{esc(display_image(o["images"][0])) if o["images"] else ""}" class="rel-img" alt="{esc(o["display_title"])}" loading="lazy" onerror="this.style.display=\'none\'">'
        f'<div class="rel-content"><div class="rel-title">{esc(o["display_title"])}</div><div class="rel-price">${esc(o["price"])} USD</div></div></a>'
        for o in others) or '<p style="color: var(--muted);">No other products available.</p>'
    s = replace_one(s, r'(<div class="related-grid" id="related-grid">).*?(</div>\n</div>)',
                    lambda m: m.group(1) + rel + m.group(2), f, "related grid")
    similar = browse_similar_html(matched)
    if 'id="browse-similar"' in s:
        s = replace_one(s, r'(<nav class="dr-browse-similar" id="browse-similar"[^>]*>).*?(</nav>)',
                        lambda m: m.group(1) + similar + m.group(2), f, "browse similar")
    buyer = before_you_order_html(p)
    if 'id="before-order"' in s:
        brief = len(re.sub(r"\s+", " ", html.unescape(p["desc_raw"])).strip()) < 100
        section_open = (
            '<section class="dr-buyer-info dr-before-order dr-buyer-verification" id="before-order" '
            'aria-label="Buyer and order info">'
            if brief else
            '<section class="dr-buyer-info dr-before-order" id="before-order" aria-label="Buyer and order info">'
        )
        s = replace_one(s, r'<section class="[^"]*" id="before-order"[^>]*>.*?</section>',
                        lambda m: section_open + buyer + "</section>", f, "before you order")
    preset = json.dumps({"title": p["title"], "price": p["price"], "thumbnail": it.get("thumbnail")}, ensure_ascii=False).replace("</", "<\\/")
    s = replace_one(s, r'\n<script>\n  const urlParams', lambda m: f"\n<script>window.DR_PRESET = {preset};</script>" + m.group(0), f, "main script")
    if it.get("supplier_listing_id"):
        s = s.replace("\n        Instant Delivery\n", "\n        Digital Delivery\n")
        if it.get("asset_bundle") is not True:
            s = s.replace("Verified Account", "Account Details" if "account" in p["category"].lower() else "Item Details")
        if not (it.get("listing_origin") == "original" and it.get("preserve_instant_delivery") is True):
            s = s.replace('>Instant</span>', '>Digital delivery</span>')
        s = s.replace('<span>SECURE GUARANTEE:</span> All transactions and asset transfers are verified and protected for smooth delivery.',
                      '<span>ORDER DETAILS:</span> Order directly from Digital Racer using Buy Now.')
    if reference_only:
        s = s.replace('>Total Price</div>', '>Last listed price</div>', 1)
        s = re.sub(r'<a [^>]*id="buy-btn"[^>]*>.*?</a>', '', s, count=1, flags=re.S)
        s = re.sub(r'<div class="guarantee-box"><div>.*?</div></div>', '', s, count=1, flags=re.S)
        s = re.sub(r'<div class="mini-spec"><span>Delivery</span>.*?</div>', '', s, count=1, flags=re.S)
    if not image:
        s = replace_one(s, r'<img src="" alt="" id="main-display-img"[^>]*>',
                        '<div style="color: var(--muted);">No image available</div>', f, "no image")
    if car_alts:
        labels = json.dumps(dict(zip(p["images"], car_alts)), ensure_ascii=False).replace("</", "<\\/")
        s = s.replace("window.galleryImages = [];", "window.drCarImageAlts = " + labels + "; window.galleryImages = [];", 1)
        s = s.replace("mainImgEl.alt = productDisplayTitle(product);", "mainImgEl.alt = window.drCarImageAlts[currentImages[0]] || productDisplayTitle(product);", 1)
        s = s.replace("const galleryAlt = `", "const galleryAlt = window.drCarImageAlts[img] || `", 1)
        s = s.replace("imgEl.alt = (document.getElementById", "imgEl.alt = window.drCarImageAlts[window.galleryImages[window.currentMainIndex]] || (document.getElementById", 1)
        s = s.replace("document.getElementById('lightbox-img').alt = document.getElementById", "document.getElementById('lightbox-img').alt = window.drCarImageAlts[window.galleryImages[window.currentLightBoxIndex]] || document.getElementById", 1)
    return s


expected = set()
for p in products:
    others = related_choices(p, products)  # Same stable rotation as the page JavaScript.
    rel = f"{OUT_DIR}/{p['slug']}/index.html"
    expected.add(rel)
    write(rel, product_page(p, others))

manifest = [{"title": p["title"], "price": p["price"], "thumbnail": p["raw"].get("thumbnail"), "url": p["url"]} for p in products]
expected.add(f"{OUT_DIR}/index.json")
write(f"{OUT_DIR}/index.json", json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")

# ---------------------------------------------------------------- old URLs of renamed products
# scripts/redirects.json maps an old product slug to its current slug: {"old-slug": "new-slug"}.
# For each entry we keep /p/<old-slug>/ alive as a tiny redirect page (canonical + meta refresh)
# and add a real 301 rule to /_redirects (Cloudflare static assets), so URLs Google already knows keep working.
redirects = {}
if os.path.exists(path("scripts", "redirects.json")):
    with open(path("scripts", "redirects.json"), encoding="utf-8") as f:
        redirects = json.load(f)
live_slugs = {p["slug"]: p for p in products}
rules = []
for old, new in sorted(redirects.items()):
    while new in redirects and new not in live_slugs:  # follow chains of renames
        new = redirects[new]
    if old in live_slugs or new not in live_slugs:
        print(f"build_seo: skipping redirect {old} -> {new} (old slug is live or target missing)")
        continue
    target = f"/{OUT_DIR}/{new}/"
    tp = live_slugs[new]
    page = ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n'
            f'<title>{esc(truncate(tp["clean_title"], 60))} | {SITE_NAME}</title>\n'
            f'<link rel="canonical" href="{esc(SITE_URL + target)}">\n'
            f'<meta http-equiv="refresh" content="0; url={esc(target)}">\n'
            '<meta name="robots" content="noindex, follow">\n'
            f'<script>location.replace({json.dumps(target)});</script>\n</head>\n<body>\n'
            f'<p>This product has moved: <a href="{esc(target)}">{esc(tp["clean_title"])}</a></p>\n</body>\n</html>\n')
    rel = f"{OUT_DIR}/{old}/index.html"
    expected.add(rel)
    write(rel, page)
    rules.append(f"/{OUT_DIR}/{old}/ {target} 301")
    rules.append(f"/{OUT_DIR}/{old} {target} 301")
if rules or os.path.exists(path("_redirects")):
    write("_redirects", "# generated by scripts/build_seo.py from scripts/redirects.json; do not edit by hand\n"
          + "\n".join(rules) + "\n")

# remove pages for products that no longer exist
if os.path.isdir(path(OUT_DIR)):
    for dirpath, _, files in os.walk(path(OUT_DIR)):
        for fn in files:
            rel = os.path.relpath(os.path.join(dirpath, fn), ROOT).replace(os.sep, "/")
            if rel not in expected:
                changed.append(rel + " (deleted)")
                if not CHECK_ONLY:
                    os.remove(os.path.join(dirpath, fn))
    if not CHECK_ONLY:
        for dirpath, dirs, files in sorted(os.walk(path(OUT_DIR)), reverse=True):
            if not os.listdir(dirpath):
                os.rmdir(dirpath)

# ---------------------------------------------------------------- sitemap.xml + robots.txt
x = ['<?xml version="1.0" encoding="UTF-8"?>',
     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
x += [f"  <url><loc>{SITE_URL}/</loc></url>", f"  <url><loc>{SITE_URL}/catalog</loc></url>"]
x += [f"  <url><loc>{SITE_URL}/{page}/</loc></url>" for page in ("about", "contact", "terms", "privacy",
                                                     "guides", "guides/pubg-mobile-account-safety",
                                                     "guides/pubg-mobile-uc-top-up-safety",
                                                     "guides/pubg-mobile-skins-explained", "blog")]
from build_blog import build_blog, load_posts
from build_related_guides import build_related_guides
from build_shop_hubs import build_shop_hubs
from build_feature_collections import build_feature_collections
from priority_sitemap_images import PRIORITY_FILES, priority_images

priority_markup = {}


def write_shop(rel, content):
    if rel in PRIORITY_FILES:
        priority_markup[PRIORITY_FILES[rel]] = content
    write(rel, content)


def shop_sitemap_entry(route):
    images = priority_images(route, priority_markup[route], SITE_URL) if route in priority_markup else []
    tags = "".join(f"<image:image><image:loc>{esc(url)}</image:loc></image:image>" for url in images)
    return f"  <url><loc>{SITE_URL}{route}</loc>{tags}</url>"


shop_slugs = build_shop_hubs(ROOT, products, write_shop, CHECK_ONLY, changed)
feature_routes = build_feature_collections(ROOT, products, write_shop, CHECK_ONLY, changed)
blog_slugs = build_blog(ROOT, write, CHECK_ONLY, changed)
blog_posts = {p["slug"]: p for p in load_posts(ROOT)}
build_related_guides(ROOT, write, list(blog_posts.values()))
for slug in shop_slugs:
    x.append(shop_sitemap_entry(f"/shop/{slug}/"))
for route in feature_routes:
    x.append(shop_sitemap_entry(route))
for slug in blog_slugs:
    post = blog_posts[slug]
    # Only editorial posts have verified date metadata; don't invent product dates.
    lastmod = post.get("modified", post["published"])
    x.append(f"  <url><loc>{SITE_URL}/blog/{slug}/</loc><lastmod>{lastmod}</lastmod></url>")
for p in products:
    imgs = "".join(f"<image:image><image:loc>{esc(i)}</image:loc></image:image>" for i in sitemap_product_images(p["images"]))
    x.append(f"  <url><loc>{esc(SITE_URL + p['url'])}</loc>{imgs}</url>")
x.append("</urlset>")
write("sitemap.xml", "\n".join(x) + "\n")

from build_international_shop import build_international_shop
build_international_shop(products, write)

write("robots.txt", "User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: " + SITE_URL + "/sitemap.xml\nSitemap: " + SITE_URL + "/sitemap-international.xml\n")

# Keep standalone site heads and the publisher authorization in sync, too.
for rel in ("404.html", "admin/index.html", "about/index.html",
            "contact/index.html", "privacy/index.html", "terms/index.html",
            "guides/index.html", "guides/pubg-mobile-account-safety/index.html",
            "guides/pubg-mobile-uc-top-up-safety/index.html",
            "guides/pubg-mobile-skins-explained/index.html", "blog/index.html"):
    write(rel, read(rel))
write("ads.txt", ADSENSE_AUTHORIZATION)

from pack_catalog import build_catalog_packs
build_catalog_packs(ROOT, products, feature_routes, CHECK_ONLY, changed)

if CHECK_ONLY:
    if changed:
        print("build_seo: out of date:\n  " + "\n  ".join(changed))
        sys.exit(1)
    print("build_seo: up to date")
else:
    print(f"build_seo: {len(products)} products, {len(changed)} file(s) updated")
    for c in changed:
        print("  " + c)
