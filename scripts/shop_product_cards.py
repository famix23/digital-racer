"""Shared static catalog-style product tile for shop and collection generators.

The link, photo and price are crawlable HTML. theme.js supplies the same
View/Buy Now/WhatsApp actions used by the main catalog, without a second feed.
"""
from html import escape
import re
from car_image_seo import car_image_alt


def esc(value):
    return escape(str(value), quote=True)


def shop_card(product, image_map, slot, preferred=None):
    path = product["url"]
    if not re.fullmatch(r"/p/[a-z0-9-]+/", path):
        raise ValueError(f"Noncanonical shop card URL: {path}")
    title = product["display_title"]
    source = preferred or next(iter(product.get("images") or []), "")
    image = image_map.get(source, {}).get("480") or source
    styling = {
        "featured": ("product-card", "category-thumb"),
        "directory": ("product-card directory-product", "directory-thumb"),
        "collection": ("product-card collection-product", "collection-thumb"),
        "collection-more": ("product-card collection-link", "collection-thumb"),
        "feature": ("product-card dr-feature-product", "category-thumb"),
        "campaign": ("product-card dr-campaign-product", "category-thumb"),
    }
    cls, image_class = styling[slot]
    if isinstance(image, str) and re.fullmatch(r"/images/(?:uploads|optimized)/[A-Za-z0-9._%/-]+\.(?:webp|png|jpe?g)", image, re.I):
        photo = (f'<img class="{image_class} prod-img" src="{esc(image)}" alt="{esc(car_image_alt(product, source) or title)}"'
                 ' loading="lazy" decoding="async" width="360" height="225">')
    else:
        photo = '<span class="dr-shop-image-missing">Photo not available</span>'
    badge = product.get("raw", {}).get("badge")
    badge_html = f'<div class="prod-badge">{esc(badge)}</div>' if badge else ""
    reference = ' data-dr-reference-only="1"' if product.get("raw", {}).get("reference_only") is True else ""
    price = f'${esc(product["price"])} USD'
    return (f'<div class="dr-product-tile dr-shop-tile"{reference}>'
            f'<a class="{cls}" href="{esc(path)}">'
            f'<div class="prod-img-wrap">{photo}{badge_html}</div>'
            f'<div class="prod-content"><div class="prod-category">{esc(product["category"])}</div>'
            f'<strong class="prod-title">{esc(title)}</strong>'
            f'<div class="prod-footer"><span class="prod-price">{price}</span>'
            '<span class="prod-btn">View</span></div></div></a></div>')


def shop_pagination(base, total, current, label="Listing pages"):
    if total <= 1:
        return ""

    def link(number, text, relation=""):
        url = base if number == 1 else base + "page/" + str(number) + "/"
        active = ' aria-current="page"' if number == current else ""
        rel = ' rel="' + relation + '"' if relation else ""
        return '<a href="' + url + '"' + active + rel + ">" + text + "</a>"

    prev = link(current - 1, "Previous page", "prev") if current > 1 else ""
    nxt = link(current + 1, "Next page", "next") if current < total else ""
    links = "".join(link(i, "Page " + str(i)) for i in range(1, total + 1))
    return (f'<nav class="directory-pagination" aria-label="{esc(label)}">{prev}'
            f'<span>Page {current} of {total}</span>{nxt}'
            f'<details><summary>All pages</summary><div>{links}</div></details></nav>')
