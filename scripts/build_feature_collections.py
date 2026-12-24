#!/usr/bin/env python3
"""Build source-title-matched, crawlable PUBG collections from the existing catalog."""
from pathlib import Path
import html
import json
import re
import unicodedata
from shop_product_cards import shop_card, shop_pagination

SITE = "https://www.digitalracer.store"
PARENT = "/shop/pubg-mobile-accounts/"
PAGE_SIZE = 100
VISUAL_COUNT = 12
INTERNATIONAL_COPY = (
    "Ordering from the USA, UK, Europe, Australia, or New Zealand? All prices are listed in USD. "
    "Message us on WhatsApp with your country and PUBG Mobile server/region (Global, NA, Europe, or Asia), "
    "and we'll confirm listing compatibility, delivery steps, and accepted payment options before you pay."
)

# Title-matched collections only. Patterns never invent inventory.
COLLECTIONS = [
    {
        "slug": "m416-glacier",
        "feature": "M416 Glacier",
        "pattern": r"\b(?:m416|m4)[\s-]+glacier\b|\bglacier[\s-]+(?:m416|m4)\b",
        "advice": "Compare the listed Glacier upgrade stage and other Gun Lab weapons.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile M416 Glacier Accounts for Sale | Digital Racer",
        "description": "Compare PUBG Mobile M416 Glacier accounts by listed stage, Gun Lab details, photos and USD prices. Confirm region on WhatsApp before you pay.",
        "intro": (
            "These PUBG Mobile account listings mention M416 Glacier or Glacier M4 in the original seller title. "
            "Use this collection to compare named Glacier finishes, listed upgrade stages and the other inventory described on each product page. "
            "A title that says Glacier does not by itself prove a Level 7 or Max stage, a kill message, or that every pictured attachment is still on the account. "
            "Open the listing, review the photos, and treat any missing level as unknown. "
            "PUBG Mobile publisher rules restrict account gifting, lending and transfer, so a rare Glacier collection is not an official or risk-free transfer offer. "
            "Digital Racer lists prices in USD and confirms server compatibility, delivery steps and accepted payment options on WhatsApp before payment. "
            "If you are ordering from the USA, UK, Europe, Australia or New Zealand, include your country and PUBG Mobile server when you enquire. "
            "Sibling collections cover X-Suits, Mummy outfits, Conqueror titles, sports-car inventories and other named features when those words appear in the seller title."
        ),
        "faqs": [
            {
                "question": "What should I compare on an M416 Glacier account listing?",
                "answer": "Compare the named Glacier finish, the listed upgrade stage, other Gun Lab weapons, account level and the photos. A Glacier name without a stated level should be treated as unknown rather than assumed to be Max or Level 7.",
            },
            {
                "question": "Does an M416 Glacier title mean the account can be transferred?",
                "answer": "No. PUBG Mobile publisher rules restrict gifting, lending and transferring accounts. A Glacier headline, screenshot or price does not establish publisher permission or remove recovery risk.",
            },
            {
                "question": "How do international buyers enquire about a Glacier account?",
                "answer": "Open the product page, review the USD price and photos, then message Digital Racer on WhatsApp with your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before you pay.",
            },
        ],
    },
    {
        "slug": "x-suits",
        "feature": "X-Suit",
        "pattern": r"\bx[\s-]*suits?\b",
        "advice": "Compare named X-Suits, their listed upgrade stages and accompanying cosmetics.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile X-Suit Accounts for Sale: Pharaoh & More | Digital Racer",
        "description": "Compare PUBG Mobile X-Suit accounts with Pharaoh, Blood Raven, Anukhra or other named suits. See listed stages, photos, USD prices and transfer limits.",
        "intro": (
            "This collection gathers PUBG Mobile account listings whose original titles mention an X-Suit. "
            "Named suits such as Pharaoh, Blood Raven, Anukhra, Dravion or Galadria are not interchangeable, and a star or level claim should be checked against the photos. "
            "An X-Suit mention does not prove the current stage, remaining materials, or that every matching cosmetic in a collage is included. "
            "Compare the exact suit name, stated stage and the rest of the inventory on the product page before you enquire. "
            "PUBG Mobile publisher rules restrict account transfer, so these pages are independent marketplace listings rather than official publisher offers. "
            "Prices are shown in USD. Server compatibility, delivery steps and accepted payment options are confirmed on WhatsApp before payment. "
            "International buyers in the USA, UK, Europe, Australia or New Zealand should include country and PUBG Mobile server details with the enquiry. "
            "Use the sibling links to compare Glacier, Pharaoh, Mummy, Conqueror and other title-matched account collections."
        ),
        "faqs": [
            {
                "question": "How should I read an X-Suit claim on an account listing?",
                "answer": "Match the named suit to the stage shown in the listing and photos. A suit name without a stated star or level should be treated as unknown rather than assumed to be maxed.",
            },
            {
                "question": "Are Pharaoh and other named X-Suits the same collection?",
                "answer": "No. This page includes any account title that mentions an X-Suit. Use the Pharaoh collection when you specifically want titles that name Pharaoh or Pharoah.",
            },
            {
                "question": "Can Digital Racer confirm an X-Suit account for my server?",
                "answer": "Message Digital Racer on WhatsApp with the listing link, your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before payment.",
            },
        ],
    },
    {
        "slug": "mummy",
        "feature": "Mummy",
        "pattern": r"\bmummy\b",
        "advice": "Compare named Mummy outfit variants and accompanying skins.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile Mummy Set Accounts for Sale | Digital Racer",
        "description": "Browse PUBG Mobile Mummy set accounts by named outfit, accompanying skins, listing photos and USD prices. Confirm region and delivery on WhatsApp first.",
        "intro": (
            "These PUBG Mobile account listings mention a Mummy outfit in the original seller title. "
            "Mummy sets appear in several colours and combinations, so compare the exact named variant, accompanying helmets or gun skins, and the photos on each product page. "
            "A Mummy mention does not prove that the full set, a matching mythic finish, or every pictured extra is included. "
            "If the title lists Glacier, Fool, X-Suits or sports cars beside the Mummy set, check those claims separately rather than treating the headline as a complete inventory. "
            "PUBG Mobile publisher rules restrict account transfer. Digital Racer presents listing information and USD prices so buyers can review what the seller described. "
            "Availability, server compatibility, delivery steps and accepted payment options are confirmed on WhatsApp before payment. "
            "Buyers in the USA, UK, Europe, Australia or New Zealand should share country and PUBG Mobile server details when they enquire. "
            "Sibling collections help you compare Glacier, X-Suit, Conqueror and other named account features."
        ),
        "faqs": [
            {
                "question": "What should I check on a Mummy set account listing?",
                "answer": "Check the named Mummy variant, whether the listing describes a full set or a single piece, the accompanying inventory and the photos. Treat missing colour or stage details as unknown.",
            },
            {
                "question": "Does a Mummy outfit listing confirm account transfer is allowed?",
                "answer": "No. PUBG Mobile publisher rules restrict gifting, lending and transferring accounts. Outfit rarity does not change those restrictions or recovery risks.",
            },
            {
                "question": "How do I ask about a Mummy account from another country?",
                "answer": "Send the product link, your country and PUBG Mobile server to Digital Racer on WhatsApp. Listing compatibility, delivery steps and accepted payment options are confirmed before you pay.",
            },
        ],
    },
    {
        "slug": "m416-fool",
        "feature": "M416 Fool",
        "pattern": r"\b(?:m416|m4)[\s-]+(?:the[\s-]+)?fool\b|\b(?:the[\s-]+)?fool[\s-]+(?:m416|m4)\b",
        "advice": "Compare the listed Fool upgrade stage and other inventory.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile M416 Fool Accounts for Sale | Digital Racer",
        "description": "Compare PUBG Mobile M416 Fool accounts by listed upgrade stage, accompanying inventory, photos and USD prices. Confirm region on WhatsApp before you pay.",
        "intro": (
            "This collection lists PUBG Mobile accounts whose original titles mention M416 Fool or Fool M416. "
            "Compare the stated Fool upgrade stage, kill-message claims and the other weapons or cosmetics named on the product page. "
            "A Fool title does not prove a Max stage, and a Glacier or X-Suit mention on the same listing should be checked separately. "
            "Use the photos to see whether the described finish is visible, and treat any missing level as unknown. "
            "These are independent marketplace listings, not official publisher offers. PUBG Mobile publisher rules still restrict account gifting, lending and transfer. "
            "Digital Racer shows USD prices and confirms server compatibility, delivery steps and accepted payment options on WhatsApp before payment. "
            "International buyers in the USA, UK, Europe, Australia or New Zealand should include country and PUBG Mobile server details with the enquiry. "
            "Sibling collections cover Glacier, X-Suits, Mummy sets, Conqueror titles and other named account features."
        ),
        "faqs": [
            {
                "question": "What should I compare on an M416 Fool account?",
                "answer": "Compare the named Fool finish, the listed upgrade stage, other Gun Lab weapons, account level and the photos. Do not assume Max or a kill message unless the listing states it.",
            },
            {
                "question": "Is an M416 Fool account the same as an M416 Glacier account?",
                "answer": "No. Fool and Glacier are different named finishes. Some listings mention both; check each claim and the photos separately.",
            },
            {
                "question": "How do I enquire about an M416 Fool listing?",
                "answer": "Open the product page, then message Digital Racer on WhatsApp with your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before payment.",
            },
        ],
    },
    {
        "slug": "conqueror",
        "feature": "Conqueror",
        "pattern": r"\bconqueror\b",
        "advice": "Compare historic Conqueror achievements alongside the listed inventory.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile Conqueror Accounts for Sale | Digital Racer",
        "description": "Browse PUBG Mobile Conqueror accounts by listed season titles, inventory photos and USD prices. Confirm server, transfer limits and delivery on WhatsApp.",
        "intro": (
            "These PUBG Mobile account listings mention Conqueror in the original seller title. "
            "A Conqueror title or frame is a historical rank achievement described by the seller; it is not proof of current rank, current season standing, or transfer permission. "
            "Compare the named season or cycle when the title includes one, then review account level, cosmetics and photos on the product page. "
            "Some listings also mention Glacier, X-Suits, old-account history or sports cars. Check each of those claims separately. "
            "PUBG Mobile publisher rules restrict account gifting, lending and transfer, so a Conqueror headline does not make an account an official or risk-free offer. "
            "Digital Racer lists prices in USD. Server compatibility, delivery steps and accepted payment options are confirmed on WhatsApp before payment. "
            "If you are buying from the USA, UK, Europe, Australia or New Zealand, include your country and PUBG Mobile server in the enquiry. "
            "Use sibling collections when you want Glacier, X-Suit, Ace or old-account titles instead of, or in addition to, a Conqueror mention."
        ),
        "faqs": [
            {
                "question": "What does a Conqueror mention mean on these listings?",
                "answer": "It means the original seller title mentions Conqueror. Treat it as a described historical achievement and verify the season, frames and inventory on the product page and photos.",
            },
            {
                "question": "Does a Conqueror title prove the account can be transferred?",
                "answer": "No. PUBG Mobile publisher rules restrict gifting, lending and transferring accounts. Rank history does not establish publisher permission or remove recovery risk.",
            },
            {
                "question": "How should international buyers enquire about a Conqueror account?",
                "answer": "Message Digital Racer on WhatsApp with the listing link, your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before you pay.",
            },
        ],
    },
    {
        "slug": "sports-car",
        "feature": "Sports Car",
        "pattern": r"\b(?:sports?[\s-]*cars?|supercars?|ferrari|lamborghini|lambo|porsche|bugatti)\b",
        "advice": "Compare named sports-car or supercar claims with the listing photos.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile Sports Car Accounts for Sale | Digital Racer",
        "description": "Compare PUBG Mobile sports car accounts naming Ferrari, Lamborghini, Porsche or Bugatti. Review photos and USD prices, then confirm region on WhatsApp.",
        "intro": (
            "This collection gathers PUBG Mobile account listings whose original titles mention a sports car, supercar, Ferrari, Lamborghini, Lambo, Porsche or Bugatti. "
            "A vehicle brand in an account title is not the same as a transferable car card. These pages are account listings, so confirm whether the seller is describing an owned lobby vehicle, a crate drop or another cosmetic. "
            "Compare the named model or finish, the rest of the inventory and the photos. Do not assume every pictured car is included if the title only mentions a brand. "
            "If you need a standalone Ferrari car card rather than an account, use the Ferrari car-card collection. "
            "PUBG Mobile publisher rules restrict account transfer. Digital Racer shows USD prices and confirms server compatibility, delivery steps and accepted payment options on WhatsApp before payment. "
            "Buyers in the USA, UK, Europe, Australia or New Zealand should include country and PUBG Mobile server details when they enquire. "
            "Sibling account collections cover Glacier, X-Suits, Conqueror and other named inventory features."
        ),
        "faqs": [
            {
                "question": "Is a sports-car account the same as a Ferrari car card?",
                "answer": "No. This page lists accounts whose titles mention sports cars or named supercar brands. Standalone Ferrari car cards are listed in the car-card collection.",
            },
            {
                "question": "What should I verify on a sports-car account listing?",
                "answer": "Verify the named vehicle or brand, whether the listing describes one car or several, the rest of the inventory and the photos. Treat missing model or finish details as unknown.",
            },
            {
                "question": "How do I check server compatibility for a sports-car account?",
                "answer": "Message Digital Racer on WhatsApp with the listing link, your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before payment.",
            },
        ],
    },
    {
        "slug": "m762",
        "feature": "M762",
        "pattern": r"\bm762\b",
        "advice": "Compare named M762 finishes, listed stages and accompanying inventory.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile M762 Accounts for Sale | Digital Racer",
        "description": "Browse PUBG Mobile M762 accounts by named finish, listed Gun Lab stage, photos and USD prices. Confirm server compatibility on WhatsApp before you pay.",
        "intro": (
            "These PUBG Mobile account listings mention M762 in the original seller title. "
            "M762 finishes and Gun Lab stages vary widely, so compare the named skin, any stated level or kill message, and the photos on the product page. "
            "An M762 mention does not prove a Max stage, and other weapons named in the same title should be checked separately. "
            "If the listing also mentions Glacier, Fool, X-Suits or mythic counts, treat those as additional claims rather than a substitute for the M762 details. "
            "PUBG Mobile publisher rules restrict account gifting, lending and transfer. These pages are independent marketplace listings. "
            "Digital Racer shows USD prices and confirms server compatibility, delivery steps and accepted payment options on WhatsApp before payment. "
            "International buyers in the USA, UK, Europe, Australia or New Zealand should include country and PUBG Mobile server details with the enquiry. "
            "Sibling collections help you compare Glacier, Fool, X-Suit and other named account features."
        ),
        "faqs": [
            {
                "question": "What should I compare on an M762 account listing?",
                "answer": "Compare the named M762 finish, any listed upgrade stage or kill message, other Gun Lab weapons, account level and the photos. Treat a missing level as unknown.",
            },
            {
                "question": "Does an M762 title mean the account can be transferred?",
                "answer": "No. PUBG Mobile publisher rules restrict gifting, lending and transferring accounts. Weapon rarity does not change those restrictions.",
            },
            {
                "question": "How do international buyers enquire about an M762 account?",
                "answer": "Open the product page, then message Digital Racer on WhatsApp with your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before you pay.",
            },
        ],
    },
    {
        "slug": "pharaoh",
        "feature": "Pharaoh",
        "pattern": r"\b(?:pharaoh|pharoah)\b",
        "advice": "Compare named Pharaoh or Pharoah claims with the listed X-Suit stage and photos.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile Pharaoh X-Suit Accounts for Sale | Digital Racer",
        "description": "Compare PUBG Mobile Pharaoh X-Suit accounts by listed stage, accompanying inventory, photos and USD prices. Confirm region and delivery on WhatsApp first.",
        "intro": (
            "This collection lists PUBG Mobile accounts whose original titles mention Pharaoh or the alternate spelling Pharoah. "
            "Pharaoh is commonly discussed as an X-Suit, but the title alone does not prove the current star level, remaining materials, or that every pictured piece is unlocked. "
            "Compare the stated stage, other named suits or weapons, and the photos on each product page. "
            "Some listings also mention Glacier, sports cars or mythic counts. Check those claims separately. "
            "PUBG Mobile publisher rules restrict account transfer, so a Pharaoh headline is not an official or risk-free offer. "
            "Digital Racer lists prices in USD and confirms server compatibility, delivery steps and accepted payment options on WhatsApp before payment. "
            "Buyers in the USA, UK, Europe, Australia or New Zealand should include country and PUBG Mobile server details when they enquire. "
            "The broader X-Suit collection includes other named suits; use this page when the seller title specifically names Pharaoh."
        ),
        "faqs": [
            {
                "question": "Why does this collection include the spelling Pharoah?",
                "answer": "Some original seller titles use Pharoah instead of Pharaoh. Both spellings are matched so those listings remain findable without rewriting the seller title.",
            },
            {
                "question": "What should I verify on a Pharaoh account listing?",
                "answer": "Verify the named suit, any stated star or level, accompanying inventory and the photos. Treat a missing stage as unknown rather than assumed to be maxed.",
            },
            {
                "question": "How do I ask whether a Pharaoh account matches my server?",
                "answer": "Message Digital Racer on WhatsApp with the listing link, your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before payment.",
            },
        ],
    },
    {
        "slug": "ace",
        "feature": "Ace",
        "pattern": r"\bace\b",
        "advice": "Compare listed Ace rank claims with account level, inventory and photos.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile Ace Rank Accounts for Sale | Digital Racer",
        "description": "Browse PUBG Mobile Ace rank accounts by listed tier, inventory photos and USD prices. Confirm server compatibility and delivery on WhatsApp before paying.",
        "intro": (
            "These PUBG Mobile account listings mention Ace in the original seller title, often as Ace Rank, Ace Master or Ace Dominator. "
            "A rank mention is a seller-described achievement. It is not proof of current season rank, current skill, or permission to transfer the account. "
            "Compare the named Ace tier when the title includes one, then review account level, cosmetics and photos on the product page. "
            "Some Ace listings also mention Glacier, M762, mythic counts or other inventory. Check each claim separately. "
            "PUBG Mobile publisher rules restrict account gifting, lending and transfer. Digital Racer presents listing information and USD prices only, without rewriting seller titles. "
            "Server compatibility, delivery steps and accepted payment options are confirmed on WhatsApp before payment. "
            "If you are ordering from the USA, UK, Europe, Australia or New Zealand, include your country and PUBG Mobile server in the enquiry. "
            "Sibling collections cover Conqueror titles, old accounts and named cosmetic features."
        ),
        "faqs": [
            {
                "question": "What does an Ace mention mean on these account listings?",
                "answer": "It means the original seller title mentions Ace. Verify the named tier, season context and inventory on the product page rather than treating the rank word as a current guarantee.",
            },
            {
                "question": "Is an Ace account the same as a Conqueror account?",
                "answer": "No. Ace and Conqueror are different rank mentions. Some titles include both; check each claim and the photos separately.",
            },
            {
                "question": "How do international buyers enquire about an Ace account?",
                "answer": "Message Digital Racer on WhatsApp with the listing link, your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before you pay.",
            },
        ],
    },
    {
        "slug": "old-accounts",
        "feature": "Old Account",
        "pattern": r"\bold[\s-]+(?:accounts?|acc(?:ount)?s?|ids?|conquerors?)\b",
        "advice": "Compare seller-described old-account history with inventory photos and current listing details.",
        "parent": PARENT,
        "parent_label": "PUBG Mobile accounts",
        "category": "Account",
        "seo_title": "PUBG Mobile Old Accounts for Sale | Digital Racer",
        "description": "Compare PUBG Mobile old accounts by listed history, photos and USD prices. Confirm server, transfer limits and delivery on WhatsApp before paying.",
        "intro": (
            "This collection gathers PUBG Mobile listings whose original titles describe an old account, old acc, old ID or old Conqueror history. "
            "An old-account claim usually refers to account age, earlier seasons or long-held cosmetics. It does not prove current security, linked-login status, or that every vintage item is still present. "
            "Compare the described history, account level, named cosmetics and photos on each product page. "
            "Older season items and Conqueror titles should be checked against the listing rather than assumed from the word old alone. "
            "PUBG Mobile publisher rules restrict account gifting, lending and transfer. Recovery risk can be higher when a listing emphasises age or previous ownership, so never share passwords or recovery codes. "
            "Digital Racer lists prices in USD and confirms server compatibility, delivery steps and accepted payment options on WhatsApp before payment. "
            "Buyers in the USA, UK, Europe, Australia or New Zealand should include country and PUBG Mobile server details when they enquire. "
            "Sibling collections cover Conqueror, Ace, Glacier and other named account features."
        ),
        "faqs": [
            {
                "question": "What listings appear in the old-accounts collection?",
                "answer": "Account titles that mention an old account, old acc, old ID or old Conqueror. The match uses the original seller title and does not rewrite inventory names.",
            },
            {
                "question": "Does an old-account title prove the login is safe to transfer?",
                "answer": "No. PUBG Mobile publisher rules restrict account transfer, and older accounts can carry extra recovery risk. Never share passwords, email access or one-time codes.",
            },
            {
                "question": "How should I enquire about an old account from another country?",
                "answer": "Message Digital Racer on WhatsApp with the listing link, your country and PUBG Mobile server. Compatibility, delivery steps and accepted payment options are confirmed before payment.",
            },
        ],
    },
    {
        "slug": "ferrari",
        "feature": "Ferrari",
        "pattern": r"\bferrari\b",
        "advice": "Compare the named Ferrari model, card count and gifting terms on each listing.",
        "parent": "/shop/pubg-mobile-car-cards/",
        "parent_label": "PUBG Mobile car cards",
        "category": "Car Card",
        "seo_title": "PUBG Mobile Ferrari Car Cards for Sale | Digital Racer",
        "description": "Compare PUBG Mobile Ferrari car cards by named model, card count, photos and USD prices. Confirm gifting eligibility and region on WhatsApp before paying.",
        "intro": (
            "These PUBG Mobile car-card listings mention Ferrari in the original seller title. "
            "Ferrari offers can describe a single card, a multi-card bundle, a named model such as SF90, or a finish that still needs to be confirmed against the photos. "
            "A brand name alone does not identify the exact vehicle, colour or card count. Open the product page and compare the title, description and images before you enquire. "
            "Car cards are different from account listings that mention a Ferrari sports car in a lobby inventory. Use the sports-car account collection if you are comparing accounts rather than cards. "
            "Gifting windows, friendship requirements and regional eligibility can differ by offer. Digital Racer lists prices in USD and confirms compatibility, delivery steps and accepted payment options on WhatsApp before payment. "
            "If you are ordering from the USA, UK, Europe, Australia or New Zealand, include your country and PUBG Mobile server with the enquiry. "
            "Never share passwords or one-time codes. Ask for the exact Ferrari model, finish and gifting steps before you pay."
        ),
        "faqs": [
            {
                "question": "What should I compare on a Ferrari car-card listing?",
                "answer": "Compare the named Ferrari model, finish, card count, photos and USD price. A single card and a multi-card offer are different products even when both titles mention Ferrari.",
            },
            {
                "question": "Is a Ferrari car card the same as a Ferrari account listing?",
                "answer": "No. This page lists car-card offers. Account listings that mention a Ferrari sports car are grouped in the sports-car account collection.",
            },
            {
                "question": "How do international buyers enquire about a Ferrari card?",
                "answer": "Message Digital Racer on WhatsApp with the listing link, your country and PUBG Mobile server. Gifting eligibility, delivery steps and accepted payment options are confirmed before you pay.",
            },
        ],
    },
]


def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def collection_by_slug(slug):
    return next(item for item in COLLECTIONS if item["slug"] == slug)


def compiled_pattern(config):
    return re.compile(config["pattern"], re.I | re.ASCII)


def title_matches(config, title):
    text = unicodedata.normalize("NFKC", title or "")
    return bool(compiled_pattern(config).search(text))


def matching_collections(product):
    title = product.get("display_title") or product.get("title") or ""
    category = product.get("category")
    return [config for config in COLLECTIONS
            if config["category"] == category and title_matches(config, title)]


def groups_for(products):
    groups = []
    for config in COLLECTIONS:
        pattern = compiled_pattern(config)
        matches = [p for p in reversed(products) if p["category"] == config["category"]
                   and pattern.search(unicodedata.normalize("NFKC", p["display_title"]))]
        if matches:
            groups.append((config, matches))
    return groups


def route(slug, number, parent=None):
    base = parent or collection_by_slug(slug)["parent"]
    return base + slug + "/" + ("" if number == 1 else "page/" + str(number) + "/")


def collection_navigation(products, parent=PARENT):
    groups = [(config, matches) for config, matches in groups_for(products) if config["parent"] == parent]
    if not groups:
        return ""
    label = "Account collections" if parent == PARENT else "Car card collections"
    heading = ("Shop PUBG Mobile accounts by feature" if parent == PARENT
               else "Shop PUBG Mobile car cards by feature")
    return ('<nav class="directory" aria-label="' + label + '"><h2>' + heading + '</h2>' +
            " ".join('<a href="' + route(c["slug"], 1) + '">' + esc(c["feature"]) +
                     " (" + str(len(matches)) + ")</a>" for c, matches in groups) + '</nav>')


def sibling_navigation(config):
    siblings = [item for item in COLLECTIONS if item["parent"] == config["parent"] and item["slug"] != config["slug"]]
    links = ['<a href="' + config["parent"] + '">' + esc(config["parent_label"]) + "</a>"]
    links.extend('<a href="' + route(item["slug"], 1) + '">' + esc(item["feature"]) + "</a>" for item in siblings)
    return ('<nav class="directory" aria-label="Related collections"><h2>Related collections</h2>' +
            " ".join(links) + "</nav>")


def live_prices(matches):
    prices = []
    for product in matches:
        raw = product.get("raw") or {}
        if raw.get("reference_only") is True:
            continue
        value = product.get("price_num")
        if value is None:
            try:
                value = f"{float(str(product.get('price', '')).replace('$', '').replace(',', '').strip()):.2f}"
            except ValueError:
                continue
        try:
            amount = float(value)
        except (TypeError, ValueError):
            continue
        if amount > 0:
            prices.append(amount)
    return prices


def aggregate_offer(matches):
    prices = live_prices(matches)
    if not prices:
        return None
    return {
        "@type": "AggregateOffer",
        "priceCurrency": "USD",
        "lowPrice": f"{min(prices):.2f}",
        "highPrice": f"{max(prices):.2f}",
        "offerCount": len(prices),
        "seller": {"@type": "Organization", "@id": SITE + "/#organization", "name": "Digital Racer"},
    }


def breadcrumb_schema(config, target, heading):
    items = [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": config["parent_label"], "item": SITE + config["parent"]},
        {"@type": "ListItem", "position": 3, "name": heading, "item": SITE + target},
    ]
    return {"@type": "BreadcrumbList", "itemListElement": items}


def faq_schema(faqs, canonical):
    return {
        "@type": "FAQPage",
        "url": canonical,
        "mainEntity": [
            {"@type": "Question", "name": item["question"],
             "acceptedAnswer": {"@type": "Answer", "text": item["answer"]}}
            for item in faqs
        ],
    }


def faq_html(faqs):
    return (
        '<section class="dr-shop-faq" aria-labelledby="dr-shop-faq-title">'
        '<h2 id="dr-shop-faq-title">Frequently asked questions</h2>'
        + "".join(
            "<details><summary>" + esc(item["question"]) + "</summary><p>"
            + esc(item["answer"]) + "</p></details>"
            for item in faqs
        )
        + "</section>"
    )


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
    routes = []
    expected = set()
    for config, matches in groups_for(products):
        slug = config["slug"]
        feature = config["feature"]
        advice = config["advice"]
        if slug == "m416-glacier":
            # Rank the whole first page before choosing featured cards. Keep the
            # original pagination membership and stable order for tied levels.
            matches = sorted(matches[:PAGE_SIZE], key=lambda p: -glacier_level(p["display_title"])) + matches[PAGE_SIZE:]
        total = (len(matches) + PAGE_SIZE - 1) // PAGE_SIZE
        navigation = collection_navigation(products, config["parent"])
        for number in range(1, total + 1):
            target = route(slug, number)
            chunk = matches[(number-1)*PAGE_SIZE:number*PAGE_SIZE]
            heading = "PUBG Mobile " + feature + (" Car Cards" if config["category"] == "Car Card" else " Accounts") + " for Sale" + ("" if number == 1 else " — Page " + str(number))
            title = config["seo_title"] if number == 1 else (
                "PUBG Mobile " + feature + (" Car Cards" if config["category"] == "Car Card" else " Accounts")
                + " for Sale | Page " + str(number) + " | Digital Racer"
            )
            desc = config["description"] if number == 1 else (
                config["description"].rstrip(".") + ". Page " + str(number) + " of " + str(total) + "."
            )
            pagination = shop_pagination(route(slug, 1), total, number, "Collection pages")
            cards = [
                shop_card(p, image_map, "collection", preferred=p["raw"].get("thumbnail"))
                for p in chunk[:VISUAL_COUNT]
            ]
            directory = ""
            if len(chunk) > VISUAL_COUNT:
                more_label = "More matching car cards" if config["category"] == "Car Card" else "More matching accounts"
                directory = ('<h2>' + more_label + '</h2><div class="dr-shop-grid">' +
                             "".join(shop_card(p, image_map, "collection-more") for p in chunk[VISUAL_COUNT:]) + '</div>')
            canonical = SITE + target
            collection = {
                "@type": "CollectionPage",
                "name": heading, "url": canonical, "description": desc, "inLanguage": "en",
                "mainEntity": {"@type": "ItemList", "numberOfItems": len(chunk),
                               "itemListElement": [{"@type": "ListItem", "position": i+1, "url": SITE + p["url"]} for i, p in enumerate(chunk)]},
            }
            offer = aggregate_offer(matches)
            if offer:
                collection["offers"] = offer
            graph = [collection, breadcrumb_schema(config, target, feature)]
            if number == 1:
                graph.append(faq_schema(config["faqs"], canonical))
            schema = {"@context": "https://schema.org", "@graph": graph}
            intro = config["intro"] if number == 1 else (
                "This page continues the " + feature + " collection. Compare original seller titles, photos and listed USD prices, then confirm server compatibility and delivery on WhatsApp before payment."
            )
            tokens = {
                "TITLE": esc(title), "DESCRIPTION": esc(desc), "CANONICAL": canonical,
                "FEATURE": esc(feature), "HEADING": esc(heading),
                "ADVICE": esc(_GLACIER_FIRST_PAGE_ADVICE if slug == "m416-glacier" and number == 1 else advice),
                "INTRO": esc(intro),
                "COUNT": str(len(matches)), "NUMBER": str(number), "TOTAL": str(total),
                "SCHEMA": json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
                "PAGINATION": pagination, "CARDS": (
                    glacier_group_cards(cards, [p["display_title"] for p in chunk[:VISUAL_COUNT]])
                    if slug == "m416-glacier" and number == 1 else "".join(cards)
                ), "DIRECTORY": directory,
                "COLLECTIONS": navigation,
                "SIBLINGS": sibling_navigation(config),
                "FAQS": faq_html(config["faqs"]) if number == 1 else "",
                "PARENT_URL": config["parent"],
                "PARENT_LABEL": esc(config["parent_label"]),
                "CATEGORY": esc(config["category"]),
                "SEARCH_LABEL": esc("Search all PUBG Mobile car cards" if config["category"] == "Car Card" else "Search all PUBG Mobile accounts"),
                "SEARCH_PLACEHOLDER": esc("Ferrari model or card..." if config["category"] == "Car Card" else "Weapon, skin or account..."),
                "SAFETY_URL": "/guides/pubg-mobile-skins-explained/" if config["category"] == "Car Card" else "/guides/pubg-mobile-account-safety/",
                "SAFETY_LABEL": "Car skin guide" if config["category"] == "Car Card" else "Account safety and transfer rules",
                "INTERNATIONAL": esc(INTERNATIONAL_COPY),
            }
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
        folder = root / config["parent"].lstrip("/") / config["slug"]
        for old in [folder / "index.html"] + list((folder / "page").glob("*/index.html")):
            rel = old.relative_to(root).as_posix()
            if rel not in expected and old.is_file() and "SHOP:FEATURE-COLLECTION;" in old.read_text(encoding="utf-8"):
                if changed is not None:
                    changed.append(rel + " (deleted)")
                if not check_only:
                    old.unlink()
    return routes
