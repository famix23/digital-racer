"""Reject common seller contact disclosures without echoing the discovered data."""
import html
import re
import unicodedata
from urllib.parse import unquote

from catalog_seller_directions import seller_directions

EMAIL = re.compile(r"\b[\w.+-]+(?:@|\s*\[at\]\s*|\s+at\s+)[\w-]+(?:\.|\s*\[dot\]\s*|\s+dot\s+)[a-z]{2,}\b", re.I)
EXTERNAL_LINK = re.compile(
    r"(?:https?://|www\.|(?:wa\.me|t\.me|discord\.gg|bit\.ly|tinyurl\.com|"
    r"telegram\.me|instagram\.com|facebook\.com|messenger\.com|join\.skype\.com|signal\.me|line\.me)/|skype:[^\s]+)", re.I
)
HANDLE = re.compile(r"(?<![\w@])@[\w][\w.-]{2,}|\b(?:telegram|discord|instagram|skype|signal|wechat|whatsapp)[ \t]*(?:(?:username|handle|id)[ \t]*:?|:)[ \t]*@?[\w.-]+", re.I)
PHONE = re.compile(r"(?<![\w.])(?:\+|00)(?:[\s().\-–]*\d){7,15}(?!\d)", re.I)
CONTACT_LINE = re.compile(r"\b(?:contact|phone|mobile number|whats\s*app|telegram)\b[^.?!\n]{0,40}?(?:\d[\s\W_]*){7,}", re.I)
CREDENTIALS = re.compile(r"\b(?:password|recovery email|login credentials)\s*[:=]\s*\S+", re.I)
OFFICIAL_LINK = re.compile(r"https://(?:www\.)?digitalracer\.store(?:/[\w./-]*)?(?=$|[\s'\"<>])|https://wa\.me/923454342911(?=$|[\s'\"<>])", re.I)
OFFICIAL_CONTACT = re.compile(r"(?<![\d+])(?:\+92[ -]?345[ -]?4342911|923454342911)(?!\d)")
PRIVATE_KEYS = {"source_url", "reseller_url", "seller_id", "seller_name", "seller_username", "contact_email", "contact_phone", "credentials"}


def findings(value):
    if isinstance(value, dict):
        for key, content in value.items():
            if key.lower() in PRIVATE_KEYS:
                yield "private supplier or credential field"
            else:
                yield from findings(key)
            yield from findings(content)
    elif isinstance(value, list):
        for content in value:
            yield from findings(content)
    elif isinstance(value, str):
        value = unicodedata.normalize("NFKC", html.unescape(unquote(value)))
        value = "".join(char for char in value if unicodedata.category(char) != "Cf")
        yield from seller_directions(value)
        value = OFFICIAL_CONTACT.sub("", OFFICIAL_LINK.sub("", value))
        for pattern, label in (
            (EMAIL, "email address"), (EXTERNAL_LINK, "external link"),
            (HANDLE, "social handle"), (PHONE, "international number"),
            (CONTACT_LINE, "contact number"), (CREDENTIALS, "credentials"),
        ):
            if label == "international number" and value.startswith("/images/"):
                continue
            if pattern.search(value):
                yield label
