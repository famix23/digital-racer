"""Fail-closed checks for new or materially changed catalog offers."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path
from catalog_seller_privacy import findings as privacy_findings
from catalog_privacy_repairs import verified_repairs

ROOT = Path(__file__).resolve().parents[1]
ATTESTATIONS = ROOT / "scripts" / "import-quality-evidence.json"
PRIVACY_REPAIRS = ROOT / "scripts" / "catalog-privacy-repairs.json"
GENERIC_DESCRIPTION = re.compile(
    r"(?:[0-9]{1,8}|see (?:product )?title|details (?:coming soon|available on request)|"
    r"contact (?:us|seller) for details|check picture.*|don.t miss this great account|"
    r".+\.jpe?g\s+\+\s*\d+|send (?:your )?(?:ign #|uid after purchase)|"
    r"instant delivery|all available|uid and come to game|24/7 service\s+ask time active|"
    r"N/?A|PUBG Mobile Account)[.!]?",
    re.IGNORECASE,
)
MARKERS = re.compile(r"(?:placeholder|no-image|generic-image|category-illustration|summary-card|coming-soon)", re.I)


def object_hash(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def product_hash(row):
    return object_hash(row)


def products(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data["items"]


def local_images(root, row):
    values = [row.get("thumbnail"), *(row.get("gallery") or [])]
    if not isinstance(row.get("gallery"), list) or not row["gallery"]:
        raise ValueError("a reviewed source gallery is required")
    for image in dict.fromkeys(values):
        if not isinstance(image, str) or not image.startswith("/images/") or MARKERS.search(image):
            raise ValueError("missing, external, or placeholder image path")
        relative = Path(image.lstrip("/"))
        path = (root / relative).resolve()
        if not path.is_relative_to((root / "images").resolve()) or not path.is_file():
            raise ValueError("image asset is missing")
        yield image, path


def image_hashes(root, row):
    from PIL import Image

    result = {}
    for uri, path in local_images(root, row):
        with Image.open(path) as image:
            image.load()
            if any(key.lower() in {"exif", "xmp", "xml:com.adobe.xmp", "comment", "photoshop", "iptc"}
                   or isinstance(value, str) for key, value in image.info.items()):
                raise ValueError("remove identifying and textual image metadata before review")
            if min(image.size) < 180:
                raise ValueError("image is too small to review")
            sample = image.convert("RGB").resize((64, 64))
            values = list(sample.getdata())
            dark = sum(max(pixel) < 75 for pixel in values) / len(values)
            neutral = sum(max(pixel) - min(pixel) < 10 for pixel in values) / len(values)
            size_matches = abs(image.width / image.height - 800 / 560) < 0.015
            if size_matches and dark > 0.8 and neutral > 0.55:
                raise ValueError("image resembles a generated catalog summary card")
        digest = file_hash(path)
        if digest == "31a1edb2ca3cfee325942e0e98cb5fdea32b0c4d19eec9978107668bb704971c":
            raise ValueError("image is the retired shared category illustration")
        result[uri] = digest
    return result


def issues(root, before, after, evidence, routes, approved_repairs=()):
    older = Counter(product_hash(row) for row in before)
    ids = Counter(row.get("supplier_listing_id") for row in after if row.get("supplier_listing_id"))
    paths = Counter(uri for row in after for uri in set([row.get("thumbnail"), *(row.get("gallery") or [])]))
    hashes = {}
    for index, row in enumerate(after):
        fingerprint = product_hash(row)
        if older[fingerprint]:
            older[fingerprint] -= 1
            continue
        if fingerprint in approved_repairs:
            continue
        key = row.get("supplier_listing_id")
        try:
            proof = evidence.get(key, {})
            if not key or ids[key] != 1:
                raise ValueError("supplier identity is missing or duplicated")
            if not proof.get("source_verified") or not re.fullmatch(r"[a-f0-9]{64}", proof.get("private_review_sha256", "")):
                raise ValueError("verified source and private evidence digest required")
            if proof.get("seller_privacy_review") is not True:
                raise ValueError("private seller-identity and image privacy review required")
            problems = sorted(set(privacy_findings(row)))
            if problems:
                raise ValueError("public listing contains a potential seller disclosure: " + ", ".join(problems))
            if not row.get("title") or row["title"] != row.get("source_title"):
                raise ValueError("original source title required")
            description = str(row.get("description") or "").strip()
            if (not row.get("preserve_description") or len(description) < 12
                    or GENERIC_DESCRIPTION.fullmatch(description)):
                raise ValueError("original detailed description required")
            if not row.get("category") or not re.fullmatch(r"\d+(?:\.\d{1,2})?", str(row.get("price"))) or float(row["price"]) <= 0:
                raise ValueError("positive verified USD price and category required")
            if not row.get("seo_title") or not row.get("seo_description"):
                raise ValueError("product SEO fields required")
            if not proof.get("genuine_image_review") or proof.get("product_sha256") != fingerprint:
                raise ValueError("visual review must match the exact product")
            actual = image_hashes(root, row)
            if actual != proof.get("images") or any(paths[uri] != 1 for uri in actual):
                raise ValueError("an image was changed or reused between products")
            for uri, digest in actual.items():
                if digest in hashes and hashes[digest] != key:
                    raise ValueError("the same image content appears in multiple changed products")
                hashes[digest] = key
            route = routes[index]
            if list(privacy_findings(route["url"])):
                raise ValueError("canonical route contains potential seller information")
            if (route["title"], str(route["price"]), route["thumbnail"], route["url"]) != (
                row["title"], str(row["price"]), row["thumbnail"], proof.get("canonical_path")
            ) or not re.fullmatch(r"/p/[a-z0-9-]+/", route["url"]):
                raise ValueError("canonical product index does not match the evidence")
            page = root / route["url"].lstrip("/") / "index.html"
            if not page.is_file() or f'https://www.digitalracer.store{route["url"]}' not in page.read_text(encoding="utf-8"):
                raise ValueError("canonical product page is missing or invalid")
        except (ValueError, TypeError, OSError, KeyError, IndexError) as exc:
            yield f"{key or 'unknown product'}: {exc}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=os.environ.get("DR_INVENTORY_BASE"), required=not os.environ.get("DR_INVENTORY_BASE"))
    args = parser.parse_args()
    baseline = json.loads(subprocess.check_output(["git", "-C", str(ROOT), "show", args.base + ":inventory.json"]))
    before = baseline if isinstance(baseline, list) else baseline["items"]
    after = products(ROOT / "inventory.json")
    routes = json.loads((ROOT / "p/index.json").read_text(encoding="utf-8"))
    evidence = json.loads(ATTESTATIONS.read_text(encoding="utf-8"))
    if len(after) != len(routes):
        raise SystemExit("Inventory and canonical index have different counts")
    records = json.loads(PRIVACY_REPAIRS.read_text(encoding="utf-8"))
    old_routes = json.loads(subprocess.check_output(
        ["git", "-C", str(ROOT), "show", args.base + ":p/index.json"]))
    approved = verified_repairs(before, old_routes, after, routes, records, product_hash)
    errors = list(issues(ROOT, before, after, evidence, routes, approved))
    if errors:
        raise SystemExit("\n".join(errors))
    print("Catalog quality gate passed")


if __name__ == "__main__":
    main()

