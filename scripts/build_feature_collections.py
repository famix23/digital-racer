#!/usr/bin/env python3
"""Build source-title-matched, crawlable PUBG account collections from the existing catalog."""
from pathlib import Path
import html
import json
import re
import unicodedata
SITE = "https://www.digitalracer.store"
PARENT = "/shop/pubg-mobile-accounts/"
PAGE_SIZE = 100
VISUAL_COUNT = 12
COLLECTIONS = [
  [
    "m416-glacier",
    "M416 Glacier",
    "\\b(?:m416|m4)[\\s-]+glacier\\b|\\bglacier[\\s-]+(?:m416|m4)\\b",
    "Compare the listed Glacier upgrade stage and other Gun Lab weapons."
  ],
  [
    "x-suits",
    "X-Suit",
    "\\bx[\\s-]*suits?\\b",
    "Compare named X-Suits, their listed upgrade stages and accompanying cosmetics."
  ],
  [
    "mummy",
    "Mummy",
    "\\bmummy\\b",
    "Compare named Mummy outfit variants and accompanying skins."
  ],
  [
    "m416-fool",
    "M416 Fool",
    "\\b(?:m416|m4)[\\s-]+(?:the[\\s-]+)?fool\\b|\\b(?:the[\\s-]+)?fool[\\s-]+(?:m416|m4)\\b",
    "Compare the listed Fool upgrade stage and other inventory."
  ]
]

def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)

def groups_for(products):
    groups = []
    for config in COLLECTIONS:
        pattern = re.compile(config[2], re.I | re.ASCII)
        matches = [p for p in reversed(products) if p["category"] == "Account"
                   and pattern.search(unicodedata.normalize("NFKC", p["display_title"]))]
        if matches:
            groups.append((config, matches))
    return groups

def route(slug, number):
    return PARENT + slug + "/" + ("" if number == 1 else "page/" + str(number) + "/")

def collection_navigation(products):
    groups = groups_for(products)
    if not groups:
        return ""
    return ('<nav class="directory" aria-label="Account collections"><h2>Shop PUBG Mobile accounts by feature</h2>' +
            " ".join('<a href="' + route(c[0], 1) + '">' + esc(c[1]) +
                     " accounts (" + str(len(matches)) + ")</a>" for c, matches in groups) + '</nav>')


# Do not borrow "Max" or a level from a different weapon in the seller title.
_GLACIER_LEVEL = re.compile(
    r"\b(?:(?:m416|m4)[\s-]+glacier|glacier[\s-]+(?:m416|m4))\b"
    r"\s*(?:(?:lvl?|level)\.?\s*)?(max(?:ed)?|[1-7])\b",
    re.I | re.ASCII,
)
_GLACIER_FIRST_PAGE_ADVICE = (
    "Start with accounts listed as Max or Level 7, then compare lower listed Glacier levels and other options."
)


def glacier_level(title):
    text = re.sub(r"[^A-Za-z0-9. -]+", " ", unicodedata.normalize("NFKC", title))
    match = _GLACIER_LEVEL.search(text)
    if not match:
        return 0
    value = match.group(1).lower()
    return 7 if value.startswith("max") else int(value)


def glacier_group_cards(cards, titles):
    """Reorder the existing visible cards without rewriting seller copy."""
    levels = [(glacier_level(t), card) for t, card in zip(titles, cards, strict=True)]
    rank = sorted(levels, key=lambda pair: -pair[0])
    groups = [
        ("listed-max", "Glacier listed as Max or Level 7", [card for level, card in rank if level == 7]),
        ("related-glacier", "Other M416 Glacier accounts", [card for level, card in rank if level < 7]),
    ]
    return "".join(
        '<h2 id="' + name + '" style="grid-column:1/-1;margin:12px 0 0">' + label + '</h2>' + "".join(c)
        for name, label, c in groups if c
    )


def build_feature_collections(root, products, write, check_only=False, changed=None):
    root = Path(root)
    template = (root / "scripts/feature_collection_template.html.txt").read_text(encoding="utf-8")
    image_path = root / "assets/image-map.json"
    image_map = json.loads(image_path.read_text(encoding="utf-8")) if image_path.is_file() else {}
    navigation = collection_navigation(products)
    routes = []
    expected = set()
    for config, matches in groups_for(products):
        slug, feature, pattern, advice = config
        if slug == "m416-glacier":
            matches = sorted(matches[:VISUAL_COUNT], key=lambda p: -glacier_level(p["display_title"])) + matches[VISUAL_COUNT:]
        total = (len(matches) + PAGE_SIZE - 1) // PAGE_SIZE
        for number in range(1, total + 1):
            target = route(slug, number)
            chunk = matches[(number-1)*PAGE_SIZE:number*PAGE_SIZE]
            heading = "PUBG Mobile " + feature + " Accounts for Sale" + ("" if number == 1 else " — Page " + str(number))
            title = "PUBG Mobile " + feature + " Accounts for Sale" + ("" if number == 1 else " | Page " + str(number)) + " | Digital Racer"
            desc = "Browse " + feature + " PUBG Mobile account listings. Compare original seller titles, listed USD prices and item details." + ("" if number == 1 else " Page " + str(number) + " of " + str(total) + ".")
            if slug == "x-suits" and number == 1:
                title = "PUBG Mobile X-Suit Accounts for Sale: Pharaoh & More | Digital Racer"
                desc = "Compare PUBG Mobile X-Suit accounts with Pharaoh, Blood Raven, Anukhra or Dravion. See listed star levels, screenshots, USD prices and transfer risks."
            pagination = '<nav class="pages" aria-label="Collection pages">' + " ".join(
                '<a href="' + route(slug, i) + '"' + (' aria-current="page"' if i == number else '') + '>Page ' + str(i) + '</a>'
                for i in range(1, total + 1)) + '</nav>'
            cards = []
            for p in chunk[:VISUAL_COUNT]:
                raw = p["raw"].get("thumbnail") or ""
                image = image_map.get(raw, {}).get("480") or raw
                safe = isinstance(image, str) and image.startswith("/images/") and not any(ord(ch) < 32 or ch == "\\" for ch in image)
                photo = '<img src="' + esc(image) + '" alt="' + esc(p["display_title"]) + '" loading="lazy" decoding="async" width="360" height="225">' if safe else ""
                cards.append('<a class="collection-product" href="' + esc(p["url"]) + '">' + photo +
                             '<strong>' + esc(p["display_title"]) + '</strong><span>$' + esc(p["price"]) + ' USD</span></a>')
            directory = ""
            if len(chunk) > VISUAL_COUNT:
                directory = '<h2>More matching accounts</h2><ul class="compact">' + "".join(
                    '<li><a class="collection-link" href="' + esc(p["url"]) + '">' + esc(p["display_title"]) +
                    '</a><small>$' + esc(p["price"]) + ' USD</small></li>' for p in chunk[VISUAL_COUNT:]) + '</ul>'
            schema = {"@context": "https://schema.org", "@type": "CollectionPage",
                      "name": heading, "url": SITE + target, "description": desc,
                      "mainEntity": {"@type": "ItemList", "numberOfItems": len(chunk),
                                     "itemListElement": [{"@type": "ListItem", "position": i+1, "url": SITE + p["url"]} for i, p in enumerate(chunk)]}}
            tokens = {"TITLE": esc(title), "DESCRIPTION": esc(desc), "CANONICAL": SITE + target,
                      "FEATURE": esc(feature), "HEADING": esc(heading),
                      "ADVICE": esc(_GLACIER_FIRST_PAGE_ADVICE if slug == "m416-glacier" and number == 1 else advice),
                      "COUNT": str(len(matches)), "NUMBER": str(number), "TOTAL": str(total),
                      "SCHEMA": json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
                      "PAGINATION": pagination, "CARDS": (
                          glacier_group_cards(cards, [p["display_title"] for p in chunk[:VISUAL_COUNT]])
                          if slug == "m416-glacier" and number == 1 else "".join(cards)
                      ), "DIRECTORY": directory,
                      "COLLECTIONS": navigation}
            page = template
            for key, value in tokens.items():
                page = page.replace("%%" + key + "%%", value)
            if "%%" in page:
                raise ValueError("Unresolved collection template token: " + target)
            rel = target.lstrip("/") + "index.html"
            write(rel, page)
            routes.append(target)
            expected.add(rel)
    for config in COLLECTIONS:
        folder = root / PARENT.lstrip("/") / config[0]
        for old in [folder / "index.html"] + list((folder / "page").glob("*/index.html")):
            rel = old.relative_to(root).as_posix()
            if rel not in expected and old.is_file() and "SHOP:FEATURE-COLLECTION;" in old.read_text(encoding="utf-8"):
                if changed is not None:
                    changed.append(rel + " (deleted)")
                if not check_only:
                    old.unlink()
    return routes
