"""Regression checks for privacy validation on the public catalog payload."""
from catalog_seller_privacy import findings

for value in (
    {"description": "WhatsApp: +44 7700 900123"},
    {"description": "Telegram @ExampleMerchant"},
    {"description": "Email account [at] example [dot] test"},
    {"description": "Message https%3A%2F%2Fwa.me%2F447700900123"},
    {"description": "text <!-- seller@example.test -->"},
    {"thumbnail": "/images/uploads/store-merchant@sample.test.webp"},
    {"arbitrary_public_field": {"source_url": "https://supplier.test/offer"}},
    {"description": "password: abc123"},
):
    assert list(findings(value)), "Expected seller disclosure to be rejected"

assert not list(findings({
    "title": "M416 Glacier level 7 with PUBG Mobile account level 85",
    "price": "179.99",
    "description": "70 mythics, 12 X-Suits, 42000 popularity. Buy now on whatsapp number +923454342911",
    "product_page": "https://www.digitalracer.store/p/product/",
    "checkout": "https://wa.me/923454342911",
}))
print("Seller disclosure regression checks passed")
from catalog_seller_directions import seller_directions
from catalog_privacy_repairs import repaired_row
for source in (
    "D. M. — me", "𝙋𝙈 ✉️ US", "MESSAGE\nTHE SELLER", "Open a private chat for $5",
    "Click my logo", "Visit my profile", "Check the items tab on my profile", "Browse my other listings",
    "Contact seller first before leaving feedback", "Don't open a dispute", "Escríbeme",
    "Напишите мне", "تواصل مع البائع", "Thank you for choosing my store",
):
    assert list(seller_directions(source)), source
for safe in (
    "Buy now on WhatsApp number +923454342911", "Contact DigitalRacer for delivery questions",
    "Review the attached screenshots", "Account profile level 85, phone number empty",
    "Safe Mode may apply when changing region. No dispute regarding Safe Mode will be accepted.",
    "Delivery is automatic. The original linked email is changeable.",
):
    assert not list(seller_directions(safe)), safe
sample={"title":"M416 Glacier","source_title":"M416 Glacier","price":"159.99","description":"M416 Glacier level 7. DM me for details."}
start=sample["description"].index(" DM")
record={"fields":{"description":[[start,len(sample["description"])]]}}
updated=repaired_row(sample,record)
assert updated["description"]=="M416 Glacier level 7." and updated["price"]==sample["price"]
for invalid in ({"fields":{"price":[[0,1]]}}, {"fields":{"description":[[0,3]]}}):
    try:
        repaired_row(sample,invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("Unsafe catalog repair was accepted")
print("Contextual seller instructions, official support and deletion-only catalog repair tests passed")
