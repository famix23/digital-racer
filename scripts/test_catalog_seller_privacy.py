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
