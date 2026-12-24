#!/usr/bin/env python3
"""Build descriptive filenames for future catalog image uploads.

Existing inventory image paths are left unchanged so published URLs keep working.
Use this helper only when saving a new authorized image into images/uploads/.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import unicodedata
from pathlib import Path

CATEGORY_SLUGS = {
    "Account": "account",
    "Car Card": "car-card",
    "UC Top-Up": "uc-top-up",
    "In-Game Items": "in-game-item",
    "Popularity": "popularity",
    "Rank Boosting": "rank-boosting",
}


def slugify(value: str, limit: int = 60) -> str:
    text = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(text) > limit:
        cut = text[:limit]
        text = cut[: cut.rfind("-")] if "-" in cut[20:] else cut
    return text.strip("-") or "item"


def seo_image_filename(title: str, category: str, index: int, digest: str, extension: str) -> str:
    ext = extension.lower().lstrip(".")
    if ext == "jpeg":
        ext = "jpg"
    if ext not in {"jpg", "png", "webp", "gif"}:
        raise ValueError(f"Unsupported image extension: {extension}")
    category_slug = CATEGORY_SLUGS.get(category, slugify(category, 24))
    title_slug = slugify(title, 48)
    hash_part = re.sub(r"[^a-f0-9]", "", digest.lower())[:12] or "image"
    number = max(1, int(index))
    return f"pubg-mobile-{category_slug}-{title_slug}-{number:02d}-{hash_part}.{ext}"


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument("--category", required=True)
    parser.add_argument("--index", type=int, default=1)
    parser.add_argument("--source", required=True, help="Existing local image to name; the source file is not renamed.")
    args = parser.parse_args()
    source = Path(args.source)
    data = source.read_bytes()
    print(seo_image_filename(args.title, args.category, args.index, digest_bytes(data), source.suffix))


if __name__ == "__main__":
    main()
