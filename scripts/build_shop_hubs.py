#!/usr/bin/env python3
"""Generate six useful, canonical, crawlable shop category hubs from inventory.

The editorial descriptions live in content/shop-hubs.json. Inventory-driven
cards and counts stay in sync when scripts/build_seo.py runs after catalog edits.
"""
from pathlib import Path
from urllib.parse import quote
import html
import json
import re
import unicodedata
from shop_product_cards import shop_card, shop_pagination

SITE = "https://www.digitalracer.store"

# Real listing-title matches only; no doorway pages or invented inventory.
FEATURE_GROUPS = {
    "pubg-mobile-accounts": [
        ("glacier-m416", "Glacier M416 accounts",
         "Compare the listed M416 Glacier weapon stage and Gun Lab details on each account page.",
         lambda t: "m416" in t and "glacier" in t),
        ("inferno-helmet", "Inferno Helmet accounts",
         "These account titles name the Inferno Helmet. Compare the pictured helmet, other stated cosmetics and the account price; the listing is for an account, not a standalone helmet.",
         lambda t: "inferno helmet" in t),
        ("x-suits", "X-Suit collections",
         "Compare named X-Suits, their stated stages and other listed items.",
         lambda t: "xsuit" in t.replace("-", "").replace(" ", "")),
        ("conqueror", "Conqueror account collections",
         "Compare historic Conqueror achievements alongside the listed inventory.",
         lambda t: "conqueror" in t),
        ("mummy-sets", "Mummy outfit collections",
         "Check the named Mummy outfit and accompanying items in each listing.",
         lambda t: "mummy" in t),
    ],
    "pubg-mobile-car-cards": [
        ("bentley-bentayga", "Bentley Bentayga Azure cards",
         "Browse Bentayga vehicle finishes and confirm the exact car card before ordering.",
         lambda t: "bentayga" in t),
        ("bentley-continental", "Bentley Continental GTC Mulliner cards",
         "For the Continental GTC, check whether the listing names Holocrystal or Silver Flash. A model name alone does not specify the finish.",
         lambda t: "gtc" in t or "continental" in t),
        ("bentley-flying-spur", "Bentley Flying Spur cards",
         "Match the Flying Spur finish in the screenshot to the listing title. Check whether the quoted price covers that finish or a choice of models.",
         lambda t: "flying spur" in t),
        ("bentley-batur", "Bentley Batur car cards",
         "Compare the listed Batur variants, including named finishes, and confirm in-game gifting eligibility.",
         lambda t: "batur" in t),
        ("ferrari-car-cards", "Ferrari car cards",
         "Check the Ferrari model and card count. A single card and a three-card offer have different totals. Confirm the gifting window before paying.",
         lambda t: "ferrari" in t),
    ],
    "pubg-mobile-in-game-items": [
        ("frostwave-packs", "Frostwave Dance Good Fortune packs",
         "Compare the exact pack quantity and listed total price. These are crate or lucky-draw offers, not a guarantee of the M416 Glacier skin or another reward.",
         lambda t: "frostwave" in t),
        ("karambit-cards", "Karambit skin and gift cards",
         "Compare exact Karambit card names, listed prices and transfer requirements.",
         lambda t: "karambit" in t),
        ("sixtino-seventino", "Sixtino Seventino cards",
         "Compare Sixtino Seventino offers and verify the exact quantity and gifting terms.",
         lambda t: "sixtino" in t and "seventino" in t),
        ("taurino-assassino", "Taurino Assassino collectibles",
         "Explore Taurino Assassino variants and inspect the listed rarity or upgrade level.",
         lambda t: "taurino" in t and ("assassino" in t or "assasino" in t)),
        ("gingy-crunchy", "Gingy Crunchy collectibles",
         "Check whether the listed Gingy Crunchy offer is for one item, multiple items or a named Prestige or star variant. Compare the listed price and in-game transfer details.",
         lambda t: "gingy" in t and "crunchy" in t),
        ("brainrot-items", "Brainrot Battle and Royale items",
         "Compare the exact Brainrot Battle or Royale collectible, stated stars, variant and price. Confirm the requested item and gifting eligibility before payment.",
         lambda t: "brainrot" in unicodedata.normalize("NFKC", t).casefold()),
    ],
}

FEATURE_BROWSE = {
  "inferno-helmet": ["", "Inferno Helmet"],
  "frostwave-packs": ["", "Frostwave"],
  "gingy-crunchy": ["", "Gingy Crunchy"],
  "glacier-m416": [
    "/shop/pubg-mobile-accounts/m416-glacier/",
    "M416 Glacier"
  ],
  "x-suits": [
    "/shop/pubg-mobile-accounts/x-suits/",
    "X-Suit"
  ],
  "conqueror": [
    "/shop/pubg-mobile-accounts/conqueror/",
    "Conqueror"
  ],
  "mummy-sets": [
    "/shop/pubg-mobile-accounts/mummy/",
    "Mummy"
  ],
  "bentley-bentayga": [
    "",
    "Bentayga"
  ],
  "bentley-continental": [
    "",
    "Continental"
  ],
  "bentley-flying-spur": [
    "",
    "Flying Spur"
  ],
  "bentley-batur": [
    "",
    "Batur"
  ],
  "ferrari-car-cards": [
    "/shop/pubg-mobile-car-cards/ferrari/",
    "Ferrari"
  ],
  "karambit-cards": [
    "",
    "Karambit"
  ],
  "sixtino-seventino": [
    "",
    "Sixtino Seventino"
  ],
  "taurino-assassino": [
    "",
    "Taurino"
  ],
  "brainrot-items": [
    "",
    "Brainrot"
  ]
}


# Reviewed buyer-intent entry points: exact current inventory URLs only.
# If a listing disappears or no longer matches the title/category, fall back
# to real current examples rather than leaving stale links or cached prices.
FEATURE_PRIORITY = {
    "glacier-m416": [
        "/p/pubg-mobile-listing-high-end-pubg-mobile-account-102-mythics-m416-glacier-max-conqueror/",
        "/p/pubg-mobile-listing-pgm611-collection-58-s3-western-cap-m416-glacier-lv-6-vampire-set/",
        "/p/pubg-mobile-listing-rare-ghidorah-set-blood-raven-x-suit-m416-glacier-lv-4-m24-lv-4-s5/",
        "/p/pubg-mobile-listing-pgm655-m416-joker-lvl7-m416-glacier-lvl6-akm-pirate-lvl6-scar-l-thorn/"
    ],
    "inferno-helmet": [
        "/p/inferno-helmet/",
        "/p/pubg-mobile-listing-quadra-m416-inferno-helmet-5-x-suits-134-mythics-3-sports-cars-47/",
        "/p/pubg-mobile-listing-81-mythics-59-collection-28-gun-lab-2-max-guns-blood-raven-galadria-x/",
        "/p/pubg-mobile-listing-lv83-collection-73-mythic-fashion-v-inferno-helmet-white-commander/"
    ],
    "x-suits": [
        "/p/pubg-mobile-listing-dual-ultimate-mummy-4x-x-suit-dual-sports-car-halloween-bag-7k-uc/",
        "/p/pubg-mobile-listing-cheapest-drop-car-all-face-hair-beard-inferno-74-collection-6x-x-suit/",
        "/p/pubg-mobile-listing-69-collection-dravion-x-suit-4-5-max-guns-golden-claw-set-lv-83/",
        "/p/pubg-mobile-listing-121-mythics-68-collection-38-gun-lab-1-max-gun-phoenixtra-2-x-suit/"
    ],
    "frostwave-packs": [
        "/p/pubg-mobile-100-frostwave-dance-good-fortune-packs-33-07-offer/",
        "/p/pubg-mobile-10-frostwave-dance-good-fortune-packs-3-86-offer/",
        "/p/50x-new-glacier-crates-frostwave-dance-crates-chance-to-get-m416/",
        "/p/1000x-frostwave-dance-good-fortune-pack-box-m416-glacier-box-chance/"
    ],
    "karambit-cards": [
        "/p/karambit-knife-metro-royal/",
        "/p/pubg-mobile-karambit-blazing-sun-knife-skin-card-21-94-offer/",
        "/p/pubg-mobile-metro-royale-blazing-sun-karambit-100-00-offer/",
        "/p/pubg-mobile-listing-pubgm-karambit-card-instant-delivery/"
    ],
    "taurino-assassino": [
        "/p/taurino-assassino/",
        "/p/new-max-prestige-taurino-assassino-6-stars-47-95-m-s-royal-mode/",
        "/p/pubg-mobile-prestige-taurino-assassino-max-level-35-00-offer/"
    ],
    "gingy-crunchy": [
        "/p/gingy-crunchy-candragoni/",
        "/p/pubg-mobile-gingy-crunchy-candragoni-zero-star-5-51-offer/",
        "/p/gingy-crunchy-chadragoni-prestige-new-brainrot-battle-8-30m-s-dragoni/",
        "/p/x10-gingy-crunchy-candragoni-royal-mode/"
    ]
}


def feature_examples(feature_id, found):
    by_url = {p["url"]: p for p in found}
    preferred = [by_url[url] for url in FEATURE_PRIORITY.get(feature_id, ()) if url in by_url]
    used = {p["url"] for p in preferred}
    return (preferred + [p for p in found if p["url"] not in used])[:4]


# Anchor destinations are generated only where matching products exist, so
# the catalog gets crawlable links without adding competing indexable routes.
CATALOG_FEATURES = (
    ("pubg-mobile-accounts", "Account", "glacier-m416", "M416 Glacier accounts"),
    ("pubg-mobile-accounts", "Account", "inferno-helmet", "Inferno Helmet accounts"),
    ("pubg-mobile-accounts", "Account", "x-suits", "X-Suit accounts"),
    ("pubg-mobile-car-cards", "Car Card", "bentley-batur", "Bentley Batur cards"),
    ("pubg-mobile-car-cards", "Car Card", "ferrari-car-cards", "Ferrari cards"),
    ("pubg-mobile-in-game-items", "In-Game Items", "frostwave-packs", "Frostwave packs"),
    ("pubg-mobile-in-game-items", "In-Game Items", "karambit-cards", "Karambit cards"),
    ("pubg-mobile-in-game-items", "In-Game Items", "taurino-assassino", "Taurino Assassino"),
    ("pubg-mobile-in-game-items", "In-Game Items", "gingy-crunchy", "Gingy Crunchy"),
)


def catalog_feature_links(products):
    from build_feature_collections import groups_for, route
    collections = {config["slug"]: route(config["slug"], 1) for config, _ in groups_for(products)}
    direct = {"glacier-m416": "m416-glacier", "x-suits": "x-suits", "ferrari-car-cards": "ferrari"}
    links = []
    for hub, category, feature_id, label in CATALOG_FEATURES:
        predicate = next(group[3] for group in FEATURE_GROUPS[hub] if group[0] == feature_id)
        if any(p["category"] == category and predicate(p["display_title"].casefold()) for p in products):
            target = collections.get(direct.get(feature_id)) or "/shop/" + hub + "/#" + feature_id
            links.append('<a href="' + esc(target) + '">' + esc(label) + '</a>')
    for slug, label in (("pharaoh", "Pharaoh accounts"), ("m416-fool", "M416 The Fool accounts")):
        if slug in collections:
            links.append('<a href="' + esc(collections[slug]) + '">' + esc(label) + '</a>')
    if not links:
        return ""
    return ('\n      <nav class="catalog-item-shortcuts" aria-label="Browse by featured item">'
            '<span>Shop by item:</span>' + "".join(links) + '</nav>\n      ')


def esc(value):
    return html.escape(str(value), quote=True)

def load_hubs(root):
    root = Path(root)
    data = json.loads((root / "content" / "shop-hubs.json").read_text(encoding="utf-8"))
    assert len(data) == 6 and len({x["slug"] for x in data}) == 6, "Expected six unique shop hubs"
    return data


DIRECTORY_PAGE_SIZE = 200

def directory_nav(slug, total, current):
    return shop_pagination("/shop/" + slug + "/", total, current)


def directory_markup(entries, category, slug, number, total):
    if not entries:
        return ""
    summary = ('Browse the remaining ' + str(len(entries)) + ' ' + esc(category) + ' listings'
               if total == 1 else 'Browse ' + esc(category) + ' listings — page ' + str(number) + ' of ' + str(total))
    return ('<details class="listing-directory" open' +
            ' data-dr-photos-loading="1"><summary>' + summary + '</summary><ul class="directory-list dr-shop-grid">' +
            "".join(entries) + '</ul></details>')

def directory_page(hub, entries, number, total):
    slug = hub["slug"]
    category = hub["category"]
    base = "/shop/" + slug + "/"
    canonical = SITE + base + "page/" + str(number) + "/"
    title = "PUBG Mobile " + category + " Listings – Page " + str(number) + " | Digital Racer"
    description = "Browse " + category + " listings with individual product links and USD prices. Page " + str(number) + " of " + str(total) + "."
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        '<title>' + esc(title) + '</title>\n<meta name="description" content="' + esc(description) + '">\n'
        '<meta name="robots" content="index,follow">\n<link rel="canonical" href="' + canonical + '">\n'
        '<style>body{background:#101010;color:#eee;font:16px/1.55 system-ui;margin:0}main{max-width:1080px;margin:auto;padding:24px}a{color:#e7c661}li{padding:8px;overflow-wrap:anywhere}small{display:block;color:inherit}.directory-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:8px;list-style:none;padding:0}html[data-dr-theme="light"] body{background:#fff;color:#222}html[data-dr-theme="light"] a{color:#795600}</style>\n'
        '<script>(function(){var t="dark";try{if(localStorage.getItem("digitalracer-theme")==="light")t="light";}catch(e){}document.documentElement.setAttribute("data-dr-theme",t);document.documentElement.style.colorScheme=t;})();</script>\n'
        '<link rel="stylesheet" href="/assets/directory-cards.css">\n'
        '</head><body class="dr-category-page"><main><p><a href="/">Digital Racer</a> / <a href="' + base + '">' + esc(hub["title"]) + '</a></p>'
        '<h1>' + esc(hub["title"]) + ' — Page ' + str(number) + '</h1><p>' + esc(description) + ' Confirm item details and availability before paying.</p>'
        + directory_nav(slug, total, number) + directory_markup(entries, category, slug, number, total) +
        '</main></body></html>\n'
    )

def paginated_directory(root, hub, remaining, write, check_only=False, changed=None, image_map=None):
    slug = hub["slug"]
    category = hub["category"]
    entries = ["<li>" + shop_card(p, image_map or {}, "directory") + "</li>" for p in remaining]
    total = max(1, (len(entries) + DIRECTORY_PAGE_SIZE - 1) // DIRECTORY_PAGE_SIZE)
    for number in range(2, total + 1):
        subset = entries[(number - 1) * DIRECTORY_PAGE_SIZE:number * DIRECTORY_PAGE_SIZE]
        write("shop/" + slug + "/page/" + str(number) + "/index.html",
              directory_page(hub, subset, number, total))
    # Remove only stale files owned by this generated pagination directory.
    for old in (root / "shop" / slug / "page").glob("*/index.html"):
        if old.parent.name.isdigit() and int(old.parent.name) > total:
            if changed is not None:
                changed.append(str(old.relative_to(root)) + " (deleted)")
            if not check_only:
                old.unlink()
    return directory_markup(entries[:DIRECTORY_PAGE_SIZE], category, slug, 1, total) + directory_nav(slug, total, 1)

def build_shop_hubs(root, products, write, check_only=False, changed=None):
    root = Path(root)
    template = (root / "scripts" / "shop_template.html.txt").read_text(encoding="utf-8")
    hubs = load_hubs(root)
    image_map_path = root / "assets" / "image-map.json"
    image_map = json.loads(image_map_path.read_text(encoding="utf-8")) if image_map_path.is_file() else {}
    slugs = []
    for hub in hubs:
        slug = hub["slug"]
        matches = [p for p in products if p["category"] == hub["category"]]
        chosen = list(reversed(matches))[:12]
        # During the Bentley event, ensure the Car Card hub always gives the
        # 12 featured slots to real Bentley listings, even after new imports
        # append unrelated Ferrari/Lamborghini/Porsche products.
        if slug == "pubg-mobile-car-cards":
            bentley = [p for p in reversed(matches)
                       if "bentley" in p["display_title"].casefold()]
            if bentley:
                chosen = bentley[:12]
        assert matches, f"Shop category is empty: {slug}"
        featured_urls = {p["url"] for p in chosen}
        remaining = [p for p in matches if p["url"] not in featured_urls]
        directory = paginated_directory(root, hub, remaining, write, check_only, changed, image_map=image_map)
        canonical = SITE + "/shop/" + slug + "/"
        faqs = hub.get("faqs") or []
        if len(faqs) < 3:
            raise ValueError(f"Shop hub needs at least three FAQs: {slug}")
        from build_feature_collections import aggregate_offer, collection_navigation
        collection = {
            "@type": "CollectionPage",
            "name": hub.get("heading", hub["title"]), "url": canonical, "description": hub["description"],
            "inLanguage": "en",
            "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2, "name": hub["category"], "item": canonical}]},
            "mainEntity": {"@type": "ItemList", "numberOfItems": len(chosen),
                "itemListElement": [
                    {"@type": "ListItem", "position": i + 1,
                     "name": p["display_title"], "url": SITE + p["url"]}
                    for i, p in enumerate(chosen)]}
        }
        offer = aggregate_offer(matches)
        if offer:
            collection["offers"] = offer
        faq_schema = {
            "@type": "FAQPage",
            "url": canonical,
            "mainEntity": [
                {"@type": "Question", "name": item["question"],
                 "acceptedAnswer": {"@type": "Answer", "text": item["answer"]}}
                for item in faqs
            ],
        }
        schema = {"@context": "https://schema.org", "@graph": [collection, faq_schema]}
        faq_html = (
            '<section class="dr-shop-faq" aria-labelledby="dr-shop-faq-title">'
            '<h2 id="dr-shop-faq-title">Frequently asked questions</h2>'
            + "".join(
                "<details><summary>" + esc(item["question"]) + "</summary><p>"
                + esc(item["answer"]) + "</p></details>"
                for item in faqs
            )
            + "</section>"
        )
        sections = "\n".join(
            "<section><h2>" + esc(section["heading"]) + "</h2>" +
            "".join("<p>" + esc(para) + "</p>" for para in section["paragraphs"]) +
            "</section>" for section in hub["sections"]
        )
        cards = "\n".join(shop_card(p, image_map, "featured") for p in chosen)
        features = ""
        if slug in FEATURE_GROUPS:
            groups = []
            shortcuts = []
            for feature_id, name, advice, title_matches in FEATURE_GROUPS[slug]:
                found = [p for p in reversed(matches)
                         if title_matches(p["display_title"].casefold())]
                if not found:
                    continue
                shortcuts.append('<a href="#' + feature_id + '">' + esc(name) + '</a>')
                # Price ranges describe exactly the pictured examples, never
                # a promised minimum or stock status for the whole collection.
                examples = feature_examples(feature_id, found)
                prices = [p.get("price_num") for p in examples
                          if not p["raw"].get("reference_only") and not p["raw"].get("availability_unverified")]
                price_note = ""
                if len(prices) == len(examples) and all(v and float(v) > 0 for v in prices):
                    low, high = min(prices, key=float), max(prices, key=float)
                    span = "$" + low + ("–$" + high if low != high else "")
                    price_note = " · Pictured listings " + esc(span) + " USD"
                items = "".join("<li>" + shop_card(p, image_map, "feature") + "</li>" for p in examples)
                target, query = FEATURE_BROWSE[feature_id]
                browse = target or ("/catalog?category=" + quote(hub["category"], safe="") +
                                    "&search=" + quote(query, safe=""))
                groups.append(
                    '<section class="dr-feature-card" id="' + feature_id + '">'
                    '<h3>' + esc(name) + '</h3><p>' + esc(advice) + '</p>'
                    '<p class="dr-feature-count">' + str(len(found)) +
                    ' matching catalog titles' + price_note + '</p><ul class="dr-shop-grid">' + items +
                    '</ul><a class="dr-feature-browse" href="' + esc(browse) + '">Browse collection</a></section>'
                )
            if groups:
                features = (
                    '<section class="dr-feature-groups" aria-labelledby="dr-feature-title">'
                    '<h2 id="dr-feature-title">Browse by named PUBG Mobile collectible</h2>'
                    '<p>These links lead to product pages whose listing titles mention '
                    'the named feature. Check screenshots, levels, price and current availability '
                    'before ordering.</p><div class="dr-feature-grid">' +
                    "".join(groups) + '</div></section>'
                )
        if slug in ("pubg-mobile-accounts", "pubg-mobile-car-cards"):
            features += collection_navigation(products, "/shop/" + slug + "/")
        # The canonical category hubs are independently indexable; a filter
        # query on /catalog is not a distinct indexable category landing page.
        links = " ".join(
            '<a href="/shop/' + esc(other["slug"]) + '/">' +
            esc(other["title"]) + '</a>' for other in hubs if other["slug"] != slug
        )
        tokens = {
            "TITLE": esc(hub["seo_title"] + " | Digital Racer"),
            "DESCRIPTION": esc(hub["description"]),
            "CANONICAL": esc(canonical), "SCHEMA": json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
            "CATEGORY": esc(hub["category"]), "HEADING": esc(hub.get("heading", hub["title"])),
            "INTRO": esc(hub["intro"]), "SECTIONS": sections, "CARDS": cards,
            "FEATURES": features, "FAQ": faq_html,
            "COUNT": str(len(matches)), "DIRECTORY": directory, "HUBLINKS": links,
            "QUERY": esc(quote(hub["category"], safe="")),
            "WHATSAPP_URL": esc("https://wa.me/923454342911?text=" + quote(
                ("Hello Digital Racer. I am interested in a PUBG Mobile Bentley 4.7 car-skin card from " +
                 canonical + ". Please confirm the exact Bentley model, finish, USD price, region and gifting eligibility.")
                if slug == "pubg-mobile-car-cards" else
                ("Hello Digital Racer. I want to buy " + hub["category"] +
                 " products from " + canonical +
                 ". Please confirm available listings, the USD price and delivery."), safe=""))
        }
        page = template
        if slug in FEATURE_GROUPS and shortcuts:
            jump = ('<div class="collection-jumps" role="navigation" aria-label="Compare by item">' +
                    "".join(shortcuts) + '</div>')
            page = page.replace('<section class="listing-head">', jump + '\n<section class="listing-head">', 1)
            page = page.replace('</style>', """
.collection-jumps{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}
.collection-jumps a{display:inline-flex;align-items:center;min-height:40px;padding:5px 10px;border:1px solid var(--line);border-radius:8px;font-size:.86rem;color:var(--text);text-decoration:underline;text-underline-offset:3px}
.collection-jumps a:hover,.collection-jumps a:focus-visible{border-color:currentColor}
@media(max-width:640px){.collection-jumps{flex-wrap:nowrap;overflow-x:auto;padding-bottom:5px}.collection-jumps a{flex:none}}
</style>""", 1)
        for key, value in tokens.items():
            page = page.replace("%%" + key + "%%", value)
        if "%%" in page:
            raise ValueError(f"Unresolved shop token: {slug}")
        # Use the current real Car Card product photo for social link previews.
        # The preview updates automatically when catalog items change.
        if slug == "pubg-mobile-car-cards" and chosen[0]["images"]:
            raw_image = chosen[0]["images"][0]
            social_image = image_map.get(raw_image, {}).get("960", raw_image)
            social_url = social_image if social_image.startswith("https://") else SITE + social_image
            from car_image_seo import car_image_alt
            social_meta = ('<meta property="og:image" content="' + esc(social_url) + '">\n'
                           '<meta property="og:image:alt" content="' + esc(car_image_alt(chosen[0], raw_image) or chosen[0]["display_title"]) + '">\n'
                           '<meta name="twitter:card" content="summary_large_image">\n'
                           '<meta name="twitter:image" content="' + esc(social_url) + '">\n')
            page = page.replace('<meta name="theme-color"', social_meta + '<meta name="theme-color"', 1)
        # Direct links to real Bentley models with demonstrated buyer search interest.
        # Keep titles and prices inventory-backed; removed listings disappear on rebuild.
        if slug == "pubg-mobile-car-cards":
            preferred_urls = (
                "/p/pubg-mobile-v4-7-bentley-car-card-flying-spur-nebula-showcase/",
                "/p/pubg-mobile-v4-7-bentley-car-card-batur-holoprism-collection/",
                "/p/pubg-mobile-v4-7-bentley-car-card-black-gold-luxury-showcase/",
                "/p/pubg-mobile-bentley-2026-car-card-for-sale-model-selection/",
                "/p/pubg-mobile-v4-7-bentley-car-skin-card-flying-spur-luxury-sedan/",
                "/p/bentley-prismatic-suv-car-card-pubg-mobile-bentayga-azure/",
            )
            by_url = {p["url"]: p for p in matches}
            fast_cards = []
            for target in preferred_urls:
                entry = by_url.get(target)
                if not entry:
                    continue
                fast_cards.append(shop_card(entry, image_map, "campaign"))
            if fast_cards:
                fast_section = (
                    '<section class="dr-bentley-fast" aria-labelledby="dr-bentley-fast-heading">'
                    '<h2 id="dr-bentley-fast-heading">Explore Bentley 4.7 car cards by model</h2>'
                    '<p>Compare exact vehicle finishes and USD listing prices, or ask about a specific '
                    'card directly on WhatsApp. Confirm gifting and regional eligibility before paying.</p>'
                    '<div class="dr-bentley-fast-grid dr-shop-grid">' + "".join(fast_cards) +
                    '</div></section>'
                )
                page = page.replace('<details class="detail dr-buying-advice">',
                                    fast_section + '<details class="detail dr-buying-advice">', 1)
                page = page.replace('</style>', ".dr-bentley-fast{margin:24px 0 14px;padding:17px;border:1px solid #65512d;border-radius:11px;background:#12100c}.dr-bentley-fast h2{margin:0 0 7px;font-size:1.19rem}.dr-bentley-fast>p{font-size:.9rem;margin-bottom:12px}.dr-bentley-fast-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.dr-bentley-fast-card{display:flex;flex-direction:column;justify-content:space-between;gap:9px;min-width:0;background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:13px}.dr-bentley-fast-title{color:#f0d797;text-decoration:underline;text-underline-offset:3px;font-weight:700;font-size:.88rem;line-height:1.4;overflow-wrap:anywhere}.dr-bentley-fast-details{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}.dr-bentley-fast-details span{font-size:.9rem;color:var(--gold);font-weight:750}.dr-bentley-fast-details a{display:inline-flex;min-height:42px;align-items:center;justify-content:center;border-radius:5px;background:#166a43;color:#fff;text-decoration:none;font-size:.83rem;font-weight:750;padding:7px 10px}.dr-bentley-fast-details a:hover,.dr-bentley-fast-details a:focus-visible{background:#228b57;color:#fff;outline:2px solid var(--gold);outline-offset:2px}@media(max-width:800px){.dr-bentley-fast-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.dr-bentley-fast{padding:12px;margin:16px 0 10px}.dr-bentley-fast-card{padding:11px}}@media(max-width:370px){.dr-bentley-fast-grid{grid-template-columns:1fr}}" + '</style>', 1)
        if slug == "pubg-mobile-car-cards":
            from build_arabic_shop import AR, english_alternate, render_arabic, localized_sitemap
            page = english_alternate(page)
            write(AR.lstrip("/") + "index.html", render_arabic(matches, chosen))
            write("sitemap-ar.xml", localized_sitemap(chosen))
        write("shop/" + slug + "/index.html", page)
        slugs.append(slug)
    return slugs
