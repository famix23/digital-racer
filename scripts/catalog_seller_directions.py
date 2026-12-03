"""Recognize buyer directions tied to another seller, without changing game details."""
import html
import re
import unicodedata

# Interpret the actor and destination together. Mentions of account profiles,
# phone bindings, gameplay, reviews of screenshots and Safe Mode are separate.
CONTACT = re.compile(
    r"\b(?:d\s*m|p\s*m|inbox|message|msg|text|contact|ping|write to|reach out to|ask)\s+"
    r"(?:(?:directly|the|original)\s+)*(?:me|us|seller|vendor)\b"
    r"|\b(?:message|contact|chat with|ask)\s+(?:the\s+)?(?:seller|vendor)\b"
    r"|\b(?:shoot|send|drop)\s+(?:me|us)\s+(?:a\s+)?(?:private\s+|direct\s+)?(?:message|dm|pm)\b"
    r"|\b(?:send|drop)\s+(?:a\s+)?(?:private|direct)\s+message\b"
    r"|\b(?:send|shoot|drop)\s+(?:me|us)\s+(?:a\s+)?(?:dm|pm)\b|\b(?:d\s*m|p\s*m|inbox)\s+(?:now|anytime|for)\b|\bfor any other info dm\b|\bconditions in pm\b|\bcontact before purchase\b|\bfeel free to contact in case\b|\bfeel free to message\b|\bmessage now to make a deal\b"
    r"|\b(?:enviame (?:un )?mensaje|mandame (?:un )?mensaje|escribeme|contacta (?:al|con el) vendedor|"
    r"напиши(?:те)? мне|свяжитесь с продавцом|راسلني|تواصل مع البائع|mesaj at|hubungi penjual|"
    r"chat penjual|me chame no privado|fale com o vendedor|privat yaz)\b"
)
DESTINATION = re.compile(
    r"\b(?:my|our|the seller s|original seller s)\s+(?:profile|logo|items tab|items section|storefront|other listings|other offers|"
    r"store\b|shop\b)|\b(?:open|start)\s+(?:a\s+)?private chat\b"
    r"|\b(?:in|via|through)\s+(?:the\s+)?order chat\b|\bprivate chat\s+(?:with|for|opens)|\b(?:i stay with you|reach out to us).*\border chat\b"
    r"|\b(?:visit|browse|check|tap|click)\s+(?:the\s+)?(?:seller|reseller)\s+(?:profile|store|logo|offers)\b"
    r"|\b(?:order|open|buy|purchase|grab|pick|select)\b.*\b(?:lowest priced item|have a question)\b"
    r"|\b(?:go to|opening)\s+(?:your purchases|the order page)\b.*\b(?:feedback|review|dispute)\b"
)
PROMOTION = re.compile(
    r"\b(?:leave|give|write)\s+(?:(?:a|us|me|positive|good|negative|five star|5 star)\s+)*(?:feedback|review)\b"
    r"|\bleaving\s+(?:a\s+)?(?:positive\s+|negative\s+)?feedback\b"
    r"|\b(?:trusted seller since|seller replies within|seller has \d+ satisfied customers|seller support is available|seller has a strong reputation|seller has over \d+ years of trading experience)\b"
    r"|\b(?:the )?seller\b.{0,100}\b(?:\d+ reviews|positive rating|years of trading experience|respond to silly questions)\b"
    r"|\bdo not dispute right after buying\b|\b(?:before|without|prior to) opening a dispute\b"
    r"|\b(?:original marketplace|seller)\s+dispute instructions\b"
    r"|\b(?:thank you for visiting and enjoy your shopping|your feedback means a lot)\b"
    r"|\b(?:send (?:me|us) your requirements|purchase my item|select offer and wait for me)\b"
    r"|\b(?:thanks|thank you) for choosing (?:my|our) store\b"
    r"|\b(?:my|our) profile\s+s?\s*items\b|\bthe seller will not respond\b"
    r"|\b(?:do not|don t)\s+(?:open|raise|file)\s+(?:a\s+)?dispute\b"
)
SELLER_LABEL = re.compile(
    r"^\W*(?:(?:original\s+)?seller\s+(?:name|id|username)|(?:store|shop)(?:\s+name)?)"
    r"[ \t]*:[ \t]*(.+)$", re.I
)
AUTHORIZED = re.compile(
    r"\b(?:contact|message|reach out to|ask|confirm with)\s+(?:the\s+)?digital\s*racer\b"
    r"|\b(?:buy now on whatsapp number|whatsapp)\s+(?:923454342911|wa me 923454342911)\b"
)


def normalized(text):
    text = unicodedata.normalize("NFKC", html.unescape(text)).casefold()
    text = "".join(char for char in text if unicodedata.category(char) != "Cf")
    text = re.sub(r"[\u0300-\u036f]+", "", unicodedata.normalize("NFKD", text))
    text = unicodedata.normalize("NFC", text)
    return " ".join(re.sub(r"[^\w]+|_", " ", text).split())


def seller_directions(text):
    for line in unicodedata.normalize("NFKC", html.unescape(text)).splitlines():
        label = SELLER_LABEL.match(line)
        if label and normalized(label[1]) not in {"digitalracer", "digital racer", "digitalracer store", "digital racer store"}:
            yield "original seller identity"
    visible = AUTHORIZED.sub("", normalized(text))
    if CONTACT.search(visible):
        yield "seller-directed contact"
    if DESTINATION.search(visible):
        yield "seller profile, storefront or private chat"
    if PROMOTION.search(visible):
        yield "external seller promotion, feedback or dispute instruction"
