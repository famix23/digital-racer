#!/usr/bin/env python3
"""Fast staged-batch screener for routine catalog imports.

Deduplicate candidates against the full inventory, scan public text for seller
contact disclosures, and OCR/QR-screen downloaded images. Writes a private
apply_reviewed_batch-ready JSON plus a quarantine report outside the repository.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from catalog_seller_privacy import findings as privacy_findings
from reseller_descriptions import digest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INVENTORY = ROOT / "inventory.json"
PUBLIC_TEXT_FIELDS = (
    "title",
    "source_title",
    "description",
    "seo_title",
    "seo_description",
    "alt",
    "alt_text",
    "thumbnail",
    "image",
)
PLACEHOLDER = re.compile(
    r"(?:placeholder|no-image|generic-image|category-illustration|summary-card|coming-soon)",
    re.I,
)
APPROVED_MARKETPLACES = {"zeusx", "gameboost", "eldorado", "playerauctions"}


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def normalize_title(value: str) -> str:
    text = unicodedata.normalize("NFKC", value or "")
    text = "".join(char for char in text if unicodedata.category(char) != "Cf")
    return " ".join(text.casefold().split())


def normalize_url(value: str) -> str:
    text = (value or "").strip()
    if not text:
        return ""
    text = text.split("#", 1)[0].rstrip("/")
    return text.casefold()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def inventory_rows(data):
    if isinstance(data, dict):
        return list(data.get("items") or [])
    if isinstance(data, list):
        return data
    raise ValueError("inventory must be a list or an object with items")


def candidate_rows(data):
    if isinstance(data, dict):
        for key in ("items", "products", "candidates", "listings"):
            if isinstance(data.get(key), list):
                return list(data[key])
        raise ValueError("batch JSON must be a list or contain items/products/candidates")
    if isinstance(data, list):
        return data
    raise ValueError("batch JSON must be a list or object")


def listing_id(row) -> str:
    return str(row.get("supplier_listing_id") or row.get("listing_id") or "").strip()


def listing_url(row) -> str:
    return str(row.get("url") or row.get("source_url") or row.get("reseller_url") or "").strip()


def listing_description(row) -> str:
    for key in ("description", "original_description", "source_description"):
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def image_values(row):
    values = []
    for key in ("images", "local_images", "gallery"):
        content = row.get(key)
        if isinstance(content, list):
            values.extend(content)
        elif isinstance(content, str) and content:
            values.append(content)
    thumbnail = row.get("thumbnail") or row.get("image")
    if thumbnail:
        values.append(thumbnail)
    seen = []
    for value in values:
        if isinstance(value, dict):
            value = value.get("path") or value.get("file") or value.get("src") or ""
        if isinstance(value, str) and value and value not in seen:
            seen.append(value)
    return seen


def resolve_image(value: str, image_root: Path | None, batch_dir: Path) -> Path | None:
    raw = Path(value)
    candidates = []
    if raw.is_absolute():
        candidates.append(raw)
    else:
        if image_root:
            candidates.append(image_root / raw)
        candidates.append(batch_dir / raw)
        if value.startswith("/images/"):
            candidates.append(ROOT / value.lstrip("/"))
        candidates.append(ROOT / value.lstrip("/"))
    for path in candidates:
        if path.is_file():
            return path.resolve()
    return None


def public_scan_payload(row):
    payload = {}
    for key in PUBLIC_TEXT_FIELDS:
        if key in row:
            payload[key] = row[key]
    gallery = row.get("gallery")
    if isinstance(gallery, list):
        payload["gallery"] = [
            item if isinstance(item, str) else (item.get("path") or item.get("src") or "")
            for item in gallery
        ]
    return payload


def privacy_labels(value):
    return sorted(set(privacy_findings(value)))


class InventoryIndex:
    def __init__(self, rows, source_index=None, hash_images=False, workers=4):
        self.ids = {}
        self.urls = {}
        self.titles = {}
        self.descriptions = {}
        self.images = {}
        source_index = source_index or {}
        image_paths = {}
        for row in rows:
            key = listing_id(row) or normalize_title(str(row.get("title") or ""))
            sid = listing_id(row)
            if sid:
                self.ids.setdefault(sid.casefold(), key)
            url = listing_url(row) or str(source_index.get(sid) or source_index.get(key) or "")
            if url:
                self.urls.setdefault(normalize_url(url), key)
            title = normalize_title(str(row.get("title") or row.get("source_title") or ""))
            if title:
                self.titles.setdefault(title, key)
            description = listing_description(row)
            if description:
                self.descriptions.setdefault(digest(description), key)
            if hash_images:
                for value in image_values(row):
                    path = resolve_image(value, ROOT, ROOT)
                    if path:
                        image_paths.setdefault(path, key)
        if hash_images and image_paths:
            with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
                futures = {pool.submit(sha256_file, path): key for path, key in image_paths.items()}
                for future in as_completed(futures):
                    self.images.setdefault(future.result(), futures[future])

    def match(self, row, image_hashes=()):
        sid = listing_id(row)
        if sid and sid.casefold() in self.ids:
            return "duplicate supplier listing id"
        url = listing_url(row)
        if url and normalize_url(url) in self.urls:
            return "duplicate source URL"
        title = normalize_title(str(row.get("title") or row.get("source_title") or ""))
        if title and title in self.titles:
            return "duplicate normalized title"
        description = listing_description(row)
        if description and digest(description) in self.descriptions:
            return "duplicate description hash"
        for digest_value in image_hashes:
            if digest_value in self.images:
                return "duplicate image hash"
        return None


def ocr_available():
    if shutil.which("tesseract"):
        return True
    try:
        import pytesseract  # noqa: F401
        return True
    except Exception:
        return False


def qr_available():
    try:
        import pyzbar.pyzbar  # noqa: F401
        return True
    except Exception:
        pass
    try:
        import cv2  # noqa: F401
        return True
    except Exception:
        return False


def prepared_ocr_image(path: Path):
    from PIL import Image, ImageOps

    with Image.open(path) as image:
        prepared = ImageOps.exif_transpose(image).convert("L")
        width, height = prepared.size
        scale = 2 if min(width, height) < 900 else 1
        if scale > 1:
            prepared = prepared.resize((width * scale, height * scale))
        return ImageOps.autocontrast(prepared)


def ocr_image(path: Path) -> str:
    try:
        import pytesseract

        return pytesseract.image_to_string(prepared_ocr_image(path), config="--psm 6") or ""
    except Exception:
        pass
    tesseract = shutil.which("tesseract")
    if not tesseract:
        raise RuntimeError("OCR is unavailable")
    result = subprocess.run(
        [tesseract, str(path), "stdout", "--psm", "6"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError("OCR failed")
    return result.stdout or ""


def qr_payloads(path: Path):
    payloads = []
    try:
        from PIL import Image
        from pyzbar.pyzbar import decode

        with Image.open(path) as image:
            for item in decode(image):
                payloads.append(item.data.decode("utf-8", "replace") if item.data else "qr")
        if payloads:
            return payloads
    except Exception:
        pass
    try:
        import cv2

        image = cv2.imread(str(path))
        if image is None:
            return payloads
        detector = cv2.QRCodeDetector()
        ok, decoded, *_ = detector.detectAndDecodeMulti(image)
        if ok and decoded is not None:
            payloads.extend(text for text in decoded if text)
        elif not payloads:
            text, *_ = detector.detectAndDecode(image)
            if text:
                payloads.append(text)
    except Exception:
        pass
    return payloads


def inspect_image(path: Path, require_ocr: bool, require_qr: bool):
    reasons = []
    digest_value = sha256_file(path)
    if PLACEHOLDER.search(path.name):
        reasons.append("placeholder or generic image filename")
    try:
        from PIL import Image

        with Image.open(path) as image:
            image.load()
            if min(image.size) < 180:
                reasons.append("image is too small to review")
    except Exception:
        if path.stat().st_size < 32:
            reasons.append("image file is missing or unreadable")
    ocr_text = ""
    if require_ocr:
        if not ocr_available():
            reasons.append("OCR screening unavailable")
        else:
            try:
                ocr_text = ocr_image(path)
            except Exception:
                reasons.append("OCR screening failed")
    qr_hits = []
    if require_qr:
        if not qr_available():
            reasons.append("QR screening unavailable")
        else:
            qr_hits = qr_payloads(path)
            if qr_hits:
                reasons.append("QR code detected")
    labels = privacy_labels(ocr_text) if ocr_text else []
    labels.extend(privacy_labels(path.name))
    for payload in qr_hits:
        labels.extend(privacy_labels(payload))
    labels = sorted(set(labels))
    if labels:
        reasons.append("image privacy finding: " + ", ".join(labels))
    return {
        "path": str(path),
        "sha256": digest_value,
        "ocr_chars": len(ocr_text),
        "qr_count": len(qr_hits),
        "reasons": reasons,
        "flagged": bool(reasons),
    }


def marketplace_ok(row) -> bool:
    value = str(row.get("marketplace") or row.get("source") or "").strip()
    if not value:
        return True
    compact = re.sub(r"[^a-z]", "", value.casefold())
    return compact in APPROVED_MARKETPLACES


def reviewed_product(row):
    product = {
        "supplier_listing_id": listing_id(row),
        "url": listing_url(row),
        "title": row.get("title") or row.get("source_title"),
        "source_title": row.get("source_title") or row.get("title"),
        "price": row.get("price"),
        "category": row.get("category"),
        "listing_origin": row.get("listing_origin") or "reseller",
        "preserve_description": True,
    }
    for key in ("description", "region", "thumbnail", "gallery", "seo_title", "seo_description"):
        if key in row:
            product[key] = row[key]
    return product


def evidence_record(row):
    original = row.get("original_description") or listing_description(row)
    record = {
        "supplier_listing_id": listing_id(row),
        "source_url": listing_url(row),
        "original_description": original,
        "original_sha256": row.get("original_sha256") or (digest(original) if original else ""),
        "removals": row.get("removals") or [],
    }
    return record


def discover_candidates(candidates, inventory, source_index=None):
    """Private, provisional ID/URL dedupe before fetching offer details.
    This output is never publishable; the existing two full gates still apply.
    """
    index = InventoryIndex(inventory, source_index=source_index)
    seen_ids, seen_urls = set(), set()
    survivors, rejected = [], []
    for row in candidates:
        sid, url = listing_id(row), listing_url(row)
        reasons = []
        if not sid or not url:
            reasons.append("discovery requires supplier listing ID and URL")
        if not marketplace_ok(row):
            reasons.append("marketplace is not approved")
        duplicate = index.match(row)
        if duplicate:
            reasons.append(duplicate)
        if sid.casefold() in seen_ids or normalize_url(url) in seen_urls:
            reasons.append("duplicate candidate ID or URL")
        if reasons:
            rejected.append({"supplier_listing_id": sid, "reasons": sorted(set(reasons))})
        else:
            seen_ids.add(sid.casefold())
            seen_urls.add(normalize_url(url))
            survivors.append(row)
    return {
        "discovery_candidates": survivors,
        "rejected": rejected,
        "summary": {"stage": "discovery-only; not publishable",
                    "candidates": len(candidates), "survivors": len(survivors),
                    "rejected": len(rejected)},
    }


def screen_batch(
    candidates,
    inventory,
    *,
    source_index=None,
    image_root=None,
    batch_dir=None,
    dedupe_only=False,
    workers=4,
    require_images=False,
):
    batch_dir = Path(batch_dir or ".")
    image_root = Path(image_root) if image_root else None
    index = InventoryIndex(
        inventory,
        source_index=source_index,
        hash_images=not dedupe_only,
        workers=workers,
    )
    clean = []
    evidence = []
    quarantine = []
    seen_ids = {}
    seen_urls = {}
    seen_titles = {}
    seen_descriptions = {}
    seen_images = {}
    image_jobs = []

    prepared = []
    for offset, row in enumerate(candidates):
        reasons = []
        sid = listing_id(row)
        url = listing_url(row)
        title = str(row.get("title") or row.get("source_title") or "")
        description = listing_description(row)
        if not sid:
            reasons.append("missing supplier listing id")
        if not url:
            reasons.append("missing source URL")
        if not title.strip():
            reasons.append("missing original title")
        if row.get("source_title") and row.get("title") and row["source_title"] != row["title"]:
            reasons.append("title must match source_title exactly")
        if not description.strip():
            reasons.append("missing original description")
        if not marketplace_ok(row):
            reasons.append("marketplace is not approved")
        labels = privacy_labels(public_scan_payload(row))
        if labels:
            reasons.append("text privacy finding: " + ", ".join(labels))
        duplicate = index.match(row)
        if duplicate:
            reasons.append(duplicate)
        title_key = normalize_title(title)
        desc_key = digest(description) if description else ""
        if sid and sid.casefold() in seen_ids:
            reasons.append("duplicate supplier listing id in batch")
        if url and normalize_url(url) in seen_urls:
            reasons.append("duplicate source URL in batch")
        if title_key and title_key in seen_titles:
            reasons.append("duplicate normalized title in batch")
        if desc_key and desc_key in seen_descriptions:
            reasons.append("duplicate description hash in batch")
        if sid:
            seen_ids[sid.casefold()] = offset
        if url:
            seen_urls[normalize_url(url)] = offset
        if title_key:
            seen_titles[title_key] = offset
        if desc_key:
            seen_descriptions[desc_key] = offset
        prepared.append({"row": row, "reasons": reasons, "images": []})

    if not dedupe_only:
        for item in prepared:
            paths = []
            missing = []
            for value in image_values(item["row"]):
                path = resolve_image(value, image_root, batch_dir)
                if path:
                    paths.append(path)
                else:
                    missing.append(value)
            if require_images and not paths:
                item["reasons"].append("genuine product images are required")
            if missing and (require_images or image_values(item["row"])):
                item["reasons"].append("one or more image files are missing")
            item["image_paths"] = paths
            for path in paths:
                image_jobs.append((item, path))

        require_ocr = True
        require_qr = True
        inspections = {}
        if image_jobs:
            # Identical resolved paths share one inspection within this unchanged
            # batch. Every occurrence still participates in duplicate and privacy checks.
            unique_paths = dict.fromkeys(path for _, path in image_jobs)
            with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
                futures = {
                    pool.submit(inspect_image, path, require_ocr, require_qr): path
                    for path in unique_paths
                }
                for future in as_completed(futures):
                    inspections[futures[future]] = future.result()

        for item in prepared:
            hashes = []
            flagged = []
            for path in item.get("image_paths") or []:
                report = inspections[path]
                hashes.append(report["sha256"])
                item["images"].append(
                    {
                        "sha256": report["sha256"],
                        "flagged": report["flagged"],
                        "reasons": report["reasons"],
                    }
                )
                if report["flagged"]:
                    flagged.append(report)
                    item["reasons"].extend(report["reasons"])
            duplicate = index.match(item["row"], hashes)
            if duplicate:
                item["reasons"].append(duplicate)
            for digest_value in hashes:
                if digest_value in seen_images:
                    item["reasons"].append("duplicate image hash in batch")
                else:
                    seen_images[digest_value] = True
                if digest_value in index.images:
                    item["reasons"].append("duplicate image hash")
            if flagged:
                item["reasons"].append("targeted image review required")

    for item in prepared:
        reasons = sorted(set(item["reasons"]))
        row = item["row"]
        if reasons:
            quarantine.append(
                {
                    "supplier_listing_id": listing_id(row),
                    "reasons": reasons,
                    "images": item.get("images") or [],
                }
            )
            continue
        clean.append(reviewed_product(row))
        evidence.append(evidence_record(row))

    return {
        "clean": {
            "products": clean,
            "evidence": evidence,
        },
        "quarantine": {
            "count": len(quarantine),
            "items": quarantine,
        },
        "summary": {
            "candidates": len(candidates),
            "clean": len(clean),
            "quarantine": len(quarantine),
            "dedupe_only": dedupe_only,
            "ocr_available": ocr_available(),
            "qr_available": qr_available(),
        },
    }


def default_out_dir():
    path = Path(os.environ.get("DR_SCREEN_OUT") or "/tmp/digitalracer-fast-screen")
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", required=True, help="Private staged candidate JSON")
    parser.add_argument("--inventory", default=str(DEFAULT_INVENTORY))
    parser.add_argument("--source-index", help="Optional private supplier-id to source-URL map")
    parser.add_argument("--image-root", help="Directory containing downloaded candidate images")
    parser.add_argument("--out-dir", default=str(default_out_dir()))
    parser.add_argument("--out-clean", help="Clean apply_reviewed_batch-ready JSON path")
    parser.add_argument("--out-quarantine", help="Quarantine report path")
    stages = parser.add_mutually_exclusive_group()
    stages.add_argument("--dedupe-only", action="store_true", help="Full text screening before image download")
    stages.add_argument("--discovery-only", action="store_true", help="Private provisional ID/URL discovery; no publishable output")
    parser.add_argument("--require-images", action="store_true")
    parser.add_argument("--workers", type=int, default=max(2, min(8, os.cpu_count() or 4)))
    return parser.parse_args(argv)


def main(argv=None):
    started = time.perf_counter()
    args = parse_args(argv)
    batch_path = Path(args.batch)
    inventory = inventory_rows(load_json(Path(args.inventory)))
    candidates = candidate_rows(load_json(batch_path))
    source_index = load_json(Path(args.source_index)) if args.source_index else None
    if args.discovery_only:
        if args.out_clean or args.out_quarantine or args.require_images:
            raise ValueError("Discovery-only does not generate reviewed products or publishable evidence")
        out_dir = Path(args.out_dir).resolve()
        if out_dir == ROOT or ROOT in out_dir.parents:
            raise ValueError("Discovery evidence must stay outside the repository")
        result = discover_candidates(candidates, inventory, source_index)
        result["summary"]["elapsed_seconds"] = round(time.perf_counter() - started, 3)
        # Distinct filename/schema: never overwrite the release gate's clean-batch file.
        write_json(out_dir / "discovery-candidates.json", {"candidates": result["discovery_candidates"]})
        write_json(out_dir / "discovery-rejected.json", result["rejected"])
        write_json(out_dir / "discovery-summary.json", result["summary"])
        print(json.dumps(result["summary"]))
        return 0
    result = screen_batch(
        candidates,
        inventory,
        source_index=source_index,
        image_root=args.image_root,
        batch_dir=batch_path.parent,
        dedupe_only=args.dedupe_only,
        workers=args.workers,
        require_images=args.require_images or not args.dedupe_only,
    )
    result["summary"]["elapsed_seconds"] = round(time.perf_counter() - started, 3)
    out_dir = Path(args.out_dir)
    clean_path = Path(args.out_clean) if args.out_clean else out_dir / "clean-batch.json"
    quarantine_path = Path(args.out_quarantine) if args.out_quarantine else out_dir / "quarantine.json"
    write_json(clean_path, result["clean"])
    write_json(quarantine_path, result["quarantine"])
    write_json(out_dir / "summary.json", result["summary"])
    print(
        "Fast screen: {candidates} candidates, {clean} clean, {quarantine} quarantined".format(
            **result["summary"]
        )
    )
    print(f"Clean batch: {clean_path}")
    print(f"Quarantine: {quarantine_path}")
    return 0 if result["summary"]["clean"] or not candidates else 1


if __name__ == "__main__":
    sys.exit(main())
