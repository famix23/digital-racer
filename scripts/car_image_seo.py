"""Conservative image labels for PUBG Mobile vehicle-card listings only.

Use known model/finish terms from the listing title; do not repeat vendor
marketing, delivery promises, contact details, or invent image contents.
Shared assets get a generic collection label unless an exact reviewed label
is available. Existing image URLs and product titles remain untouched.
"""
import re
import json
from pathlib import Path
from urllib.parse import unquote
import unicodedata

REVIEWED_LABELS = json.loads(Path(__file__).with_name("car_image_labels.json").read_text(encoding="utf-8"))

MODELS = (
    ("Bentley Bentayga Azure", r"\bbentayga(?:\s+azure)?\b"),
    ("Bentley Continental GTC", r"\b(?:continental(?:\s+gtc)?|gtc)\b"),
    ("Bentley Flying Spur", r"\bflying\s+spur\b"),
    ("Bentley Batur", r"\bbatur\b"),
    ("Ferrari SF90 XX Spider", r"\bsf90\s+xx\s+spider\b"),
    ("Ferrari LaFerrari", r"\blaferrari\b"),
)
BRANDS = (("Bentley", r"\bbentl[ea]y\b"), ("Ferrari", r"\bferr(?:ari|eri)\b"),
          ("Apollo", r"\bapollo\b"), ("Bugatti", r"\bbugatti\b"),
          ("Porsche", r"\bporsche\b"), ("McLaren", r"\bmclaren\b"),
          ("Lamborghini", r"\blamborghini\b"))
FINISHES = (
    "Bonneville Pearlescent Silver", "Pearlescent Silver", "Damson over Silver Storm",
    "Tanzanite Purple", "Galaxy Glitter", "Silver Flash", "Snow Quartz",
    "Golden Glimmer", "Holocrystal", "Holoprism", "Prismatic", "Magnetic",
    "Verdant", "Nebula", "Kingfisher", "Solar Pulse", "Arctic Silver",
    "Metallic White", "Speed Drift", "Masterpiece", "Green Convertible",
)

def car_card_subject(product):
    if product.get("category") != "Car Card":
        return None
    t = unicodedata.normalize("NFKC", str(product.get("display_title") or product.get("title") or ""))
    if re.search(r"\b(?:karambit|knife|nine.tails)\b", t, re.I):
        return None
    models = [name for name, pattern in MODELS if re.search(pattern, t, re.I)]
    if len(models) == 1:
        subject = models[0]
    else:
        brands = [name for name, pattern in BRANDS if re.search(pattern, t, re.I)]
        subject = " and ".join(brands) if len(brands) <= 2 else "supercar"
        subject = subject or "supercar"
    finishes = [finish for finish in FINISHES if re.search(r"\b" + re.escape(finish) + r"\b", t, re.I)]
    if finishes:
        subject += " " + finishes[0]
    return subject

def car_image_alt(product, image=None, index=0):
    subject = car_card_subject(product)
    if subject is None:
        return None
    reviewed = REVIEWED_LABELS.get(unquote(image or ""))
    if reviewed:
        return reviewed["alt"]
    # These existing shared gallery files are collection material, not a
    # product-specific model photograph. Do not assign one variant to all.
    if image and "bentley-owner-20261118-" in image:
        return "PUBG Mobile Bentley car card collection image"
    if index:
        # Without individual visual review, a listing-context label is more
        # honest than a guessed viewpoint, colour or vehicle model.
        return f"PUBG Mobile {subject.split(' ')[0] if subject.startswith(('Bentley', 'Ferrari')) else 'supercar'} car card listing — additional image {index + 1}"
    return f"PUBG Mobile {subject} car skin card listing image"

def car_image_dimensions(image):
    reviewed = REVIEWED_LABELS.get(unquote(image or ""))
    return (reviewed["width"], reviewed["height"]) if reviewed else None
