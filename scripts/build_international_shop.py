"""Generate two localized, inventory-backed shopping directories (not country doorway pages)."""
from html import escape
from collections import Counter
import json
import re
from urllib.parse import quote

SITE = "https://www.digitalracer.store"
ROUTES = {"de": "/de/shop/", "fr": "/fr/shop/"}
CATEGORIES = [
    ("Account", "/shop/pubg-mobile-accounts/", "PUBG Mobile Accounts", "Comptes PUBG Mobile"),
    ("Car Card", "/shop/pubg-mobile-car-cards/", "Auto-Skins & Fahrzeugkarten", "Skins de voitures et cartes de véhicules"),
    ("In-Game Items", "/shop/pubg-mobile-in-game-items/", "Ingame-Items & Geschenkartikel", "Objets en jeu et cadeaux"),
    ("UC Top-Up", "/shop/pubg-mobile-uc-top-ups/", "UC aufladen", "Recharges UC"),
    ("Rank Boosting", "/shop/pubg-mobile-rank-boosting/", "Rang-Boosting", "Services de progression de rang"),
    ("Popularity", "/shop/pubg-mobile-popularity/", "Popularität", "Popularité"),
]
COPY = {
    "de": {
        "title": "PUBG Mobile Accounts, Auto-Skins & UC kaufen | Digital Racer",
        "desc": "PUBG Mobile Angebote auf Deutsch entdecken: Accounts, Bentley-Auto-Skins, Fahrzeugkarten, Ingame-Items und UC. Preise in USD vergleichen.",
        "heading": "PUBG Mobile Shop auf Deutsch",
        "intro": "Vergleiche digitale PUBG Mobile Angebote nach Spielinhalt, Preis und Bildern. Die Originaltitel und die einzelnen Angebotsseiten bleiben in englischer Sprache. Es handelt sich um einen unabhängigen Shop, nicht um den offiziellen Spiele-Shop.",
        "catalog": "Gesamter Katalog (Englisch)", "contact": "Kontakt (Englisch)", "terms": "Geschäftsbedingungen (Englisch)",
        "browse": "Alle Angebote dieser Kategorie (Englisch)", "count": "Einträge im Katalog", "details": "Angebot ansehen (Englisch)",
        "featured": "Aktuelle Katalogbeispiele", "price": "Angezeigter Preis", "image": "Angebotsbild: ",
        "buy_heading": "Einkauf aus Deutschland",
        "buy": "Alle angezeigten Preise sind in US-Dollar (USD). Frage vor dem Bezahlen nach dem endgültigen Betrag in Euro (EUR), dem Wechselkurs, möglichen Gebühren, der akzeptierten Zahlungsmethode und der Verfügbarkeit für deinen Spielserver. Die Auflistung ist keine Zusage der Lieferbarkeit oder einer lokalen Zahlungsmethode.",
        "checks_heading": "So vergleichst du Accounts, Skins und UC",
        "checks": ["Bei Accounts: vergleiche die genaue M416-Glacier-Stufe, X-Suit-Stufen und Mythic-Angaben. Die Regeln des Spieleherausgebers schränken die Übertragung von Accounts ein.",
                   "Bei Fahrzeugkarten: prüfe Modell, etwa Bentley Bentayga oder Continental GTC, genaue Ausführung und Kartenanzahl. Kläre, ob der Artikel im Spiel tatsächlich verschenkt oder eingelöst werden kann.",
                   "Bei UC und anderen Gegenständen: bestätige Menge, Spielserver, Empfängerberechtigung und Lieferbedingungen. Teile niemals Passwörter, Wiederherstellungs- oder Einmalcodes."],
        "cta": "Angebot per WhatsApp anfragen",
    },
    "fr": {
        "title": "Acheter comptes, skins et UC PUBG Mobile | Digital Racer",
        "desc": "Découvrez les offres PUBG Mobile : comptes, skins Bentley, cartes de véhicules, objets en jeu et UC. Comparez les photos et les prix en USD.",
        "heading": "Boutique PUBG Mobile en français",
        "intro": "Comparez les offres numériques PUBG Mobile selon leur contenu, leurs photos et leur prix. Les titres d'origine et les fiches individuelles restent en anglais. Digital Racer est une boutique indépendante, non affiliée à la boutique officielle du jeu.",
        "catalog": "Catalogue complet (anglais)", "contact": "Contact (anglais)", "terms": "Conditions de vente (anglais)",
        "browse": "Toutes les offres de cette catégorie (anglais)", "count": "offres au catalogue", "details": "Voir l'offre (anglais)",
        "featured": "Exemples du catalogue actuel", "price": "Prix affiché", "image": "Photo de l'offre : ",
        "buy_heading": "Acheter depuis la France ou le Canada",
        "buy": "Tous les prix affichés sont en dollars américains (USD). Avant de payer, confirmez le montant final dans votre devise (EUR en France ou CAD au Canada), le taux de change, les frais éventuels, le moyen de paiement accepté et l'éligibilité de votre serveur de jeu. Une offre affichée ne garantit ni la disponibilité ni un paiement local.",
        "checks_heading": "Comment comparer comptes, skins et UC",
        "checks": ["Pour les comptes : comparez le niveau exact du M416 Glacier, les niveaux des X-Suits et les objets mythiques annoncés. Les règles de l'éditeur limitent le transfert de comptes.",
                   "Pour les cartes de véhicules : vérifiez le modèle, par exemple Bentley Bentayga ou Continental GTC, la finition exacte et le nombre de cartes. Confirmez que le cadeau ou l'échange est possible dans le jeu.",
                   "Pour les UC et les autres objets : confirmez la quantité, le serveur, l'éligibilité du destinataire et les conditions de livraison. Ne communiquez jamais de mot de passe, de code de récupération ou de code à usage unique."],
        "cta": "Demander des détails sur WhatsApp",
    },
}

def e(x):
    return escape(str(x), quote=True)


def eligible(p):
    return (not p.get("raw", {}).get("reference_only")
            and re.fullmatch(r"/p/[a-z0-9-]+/", p["url"])
            and p.get("images")
            and re.fullmatch(r"/images/uploads/[A-Za-z0-9._%/-]+\.(?:webp|png|jpe?g)", p["images"][0], re.I))


def select(products):
    # Stable real examples, spread across the entire catalog. Never create an
    # offer or invent a title, price, local payment method or stock status.
    groups = {}
    for category, *_ in CATEGORIES:
        group = [p for p in products if p["category"] == category and eligible(p)
                 and (category != "In-Game Items" or "pubg mobile" in
                      (p["display_title"] + " " + str(p["raw"].get("source_game") or "") + " " +
                       str(p["raw"].get("description") or "")).casefold())]
        groups[category] = list(reversed(group))[:3]
    return groups


def render(lang, products):
    c = COPY[lang]
    canonical = SITE + ROUTES[lang]
    counts = Counter(p["category"] for p in products)
    groups = select(products)
    links = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{route}">\n' for l, route in ROUTES.items())
    other = "fr" if lang == "de" else "de"
    sections = []
    listed = []
    for category, route, german, french in CATEGORIES:
        label = german if lang == "de" else french
        tiles = []
        for p in groups[category]:
            listed.append(p)
            tiles.append(f'<li><a class="tile" href="{e(p["url"])}" hreflang="en"><img src="{e(p["images"][0])}" alt="{e(c["image"] + p["display_title"])}" width="360" height="225" loading="lazy" decoding="async"><strong lang="en">{e(p["display_title"])}</strong><span>{e(c["price"])}: {e(p["price"])} USD</span><span>{e(c["details"])}</span></a></li>')
        sections.append(f'<section><h2>{e(label)}</h2><p>{counts[category]} {e(c["count"])} · <a href="{route}" hreflang="en">{e(c["browse"])}</a></p><ul class="items">{"".join(tiles)}</ul></section>')
    schema = {"@context":"https://schema.org","@type":"CollectionPage","name":c["heading"],"description":c["desc"],"url":canonical,"inLanguage":lang,
              "mainEntity":{"@type":"ItemList","numberOfItems":len(listed),"itemListElement":[{"@type":"ListItem","position":i+1,"name":p["display_title"],"url":SITE+p["url"]} for i,p in enumerate(listed)]}}
    ld = json.dumps(schema, ensure_ascii=False, separators=(",",":")).replace("</","<\\/")
    wa = "https://wa.me/923454342911?text=" + quote("Hello Digital Racer. Please confirm the listing, my country and game server eligibility, final USD price, payment method and delivery conditions.", safe="")
    checks = "".join(f"<li>{e(x)}</li>" for x in c["checks"])
    return f"""<!DOCTYPE html>
<!-- Generated by scripts/build_international_shop.py -->
<html lang="{lang}"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(c["title"])}</title><meta name="description" content="{e(c["desc"])}">
<link rel="canonical" href="{canonical}"><meta name="robots" content="index,follow">
{links}<meta property="og:type" content="website"><meta property="og:title" content="{e(c["title"])}"><meta property="og:description" content="{e(c["desc"])}"><meta property="og:url" content="{canonical}"><link rel="icon" href="/favicon.ico">
<script type="application/ld+json">{ld}</script>
<style>
:root{{--local-bg:#050505;--local-panel:#151515;--local-text:#f4f4f4;--local-muted:#d1d1d1;--local-accent:#e5c575;--local-line:#514731}}html[data-dr-theme="light"]{{--local-bg:#fffefa;--local-panel:#fff;--local-text:#171717;--local-muted:#454545;--local-accent:#76520b;--local-line:#d5c5a6}}*{{box-sizing:border-box}}body{{margin:0;background:var(--local-bg);color:var(--local-text);font:16px/1.65 system-ui,Arial,sans-serif}}header,footer{{background:var(--local-panel);border-block:1px solid var(--local-line);padding:16px 5vw}}nav{{display:flex;gap:12px 24px;flex-wrap:wrap}}main{{max-width:1120px;margin:auto;padding:24px 5vw 48px}}h1{{font-size:clamp(1.7rem,4vw,2.4rem);line-height:1.2}}h2{{font-size:1.35rem;line-height:1.3;margin:30px 0 8px}}p{{color:var(--local-muted)}}a{{color:var(--local-accent);text-underline-offset:3px}}a:focus-visible{{outline:3px solid var(--local-accent);outline-offset:3px}}.items{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}.tile{{display:flex;flex-direction:column;gap:8px;min-height:100%;border:1px solid var(--local-line);border-radius:9px;padding:10px;background:var(--local-panel);color:var(--local-text);text-decoration:none;overflow-wrap:anywhere}}.tile img{{display:block;width:100%;height:auto;aspect-ratio:8/5;object-fit:contain;background:#161616;border-radius:6px}}.tile span{{color:var(--local-accent)}}.cta{{display:inline-block;background:#166a43;color:#fff;border-radius:6px;padding:12px 18px;font-weight:700}}@media(max-width:640px){{.items{{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}}.tile{{padding:8px}}}}@media(max-width:360px){{.items{{grid-template-columns:1fr}}}}
</style></head><body>
<header><nav><a href="/" lang="en">Digital Racer</a><a href="/catalog" hreflang="en">{e(c["catalog"])}</a><a href="{ROUTES[other]}" lang="{other}" hreflang="{other}">{"Français" if other=="fr" else "Deutsch"}</a><a href="/contact/" hreflang="en">{e(c["contact"])}</a></nav></header>
<main><h1>{e(c["heading"])}</h1><p>{e(c["intro"])}</p>
{"".join(sections)}
<h2>{e(c["buy_heading"])}</h2><p>{e(c["buy"])}</p>
<h2>{e(c["checks_heading"])}</h2><ul>{checks}</ul>
<a class="cta" href="{e(wa)}" target="_blank" rel="noopener noreferrer">{e(c["cta"])}</a>
<p><a href="/terms/" hreflang="en">{e(c["terms"])}</a></p></main><footer>Digital Racer</footer></body></html>
"""


def build_international_shop(products, write):
    for lang, route in ROUTES.items():
        write(route.strip("/") + "/index.html", render(lang, products))
    urls = "".join(f"  <url><loc>{SITE}{route}</loc></url>\n" for route in ROUTES.values())
    write("sitemap-international.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
