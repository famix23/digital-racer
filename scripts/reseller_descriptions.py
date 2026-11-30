"""Apply reviewed deletions to the exact supplier listing body before catalog rendering."""
import hashlib
import html
import json
from pathlib import Path

HASH_FILE = Path(__file__).with_name("reseller-description-hashes.json")
REASONS = {"contact", "branding", "promotion", "private information", "supplier link", "ordering instruction"}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def render_source(text, spans=()):
    """Escape all seller text. Only trusted presentation tags can become markup."""
    allowed = {"strong", "em", "u", "table", "thead", "tbody", "tr", "th", "td"}
    events = []
    for order, (start, end, tag) in enumerate(spans):
        if tag not in allowed or not 0 <= start < end <= len(text):
            raise ValueError("Invalid source formatting")
        events.append((start, 1, order, tag))
        events.append((end, 0, -order, tag))
    parts = []
    stack = []
    previous = 0
    for offset, opening, _, tag in sorted(events):
        parts.append(html.escape(text[previous:offset]))
        if opening:
            stack.append(tag)
            parts.append(f"<{tag}>")
        elif not stack or stack.pop() != tag:
            raise ValueError("Source formatting overlaps")
        else:
            parts.append(f"</{tag}>")
        previous = offset
    parts.append(html.escape(text[previous:]))
    return '<div data-reseller-body style="white-space:pre-wrap">' + "".join(parts) + "</div>"


def source_body(record):
    source = record["original_description"]
    if not isinstance(source, str) or not source.strip() or not record.get("source_url"):
        raise ValueError("Missing original description or source URL")
    if digest(source) != record["original_sha256"]:
        raise ValueError("Source capture differs from the reviewed original")
    parts = []
    offset = 0
    for removal in record.get("removals", []):
        start, end = removal["start"], removal["end"]
        if removal["reason"] not in REASONS or not 0 <= offset <= start < end <= len(source):
            raise ValueError("Invalid or overlapping source redaction")
        parts.append(source[offset:start])
        offset = end
    parts.append(source[offset:])
    result = "".join(parts).strip()
    if not result:
        raise ValueError("No publishable original description remains")
    return result


def apply_reviewed_batch(products, evidence_file, hash_file=HASH_FILE):
    """The evidence file is private and must be kept outside the storefront."""
    records = json.loads(Path(evidence_file).read_text(encoding="utf-8"))
    by_id = {row["supplier_listing_id"]: row for row in records}
    ids = [row["supplier_listing_id"] for row in products]
    if len(by_id) != len(records) or len(set(ids)) != len(ids) or set(ids) != set(by_id):
        raise ValueError("Each product requires a unique matching supplier evidence record")
    if any(row["url"] != by_id[row["supplier_listing_id"]]["source_url"] for row in products):
        raise ValueError("Reviewed source URL differs from the selected supplier listing")
    descriptions = {key: source_body(by_id[key]) for key in ids}
    hashes = json.loads(hash_file.read_text(encoding="utf-8"))
    for product in products:
        key = product["supplier_listing_id"]
        product["description"] = descriptions[key]
        product["preserve_description"] = True
        hashes[key] = digest(descriptions[key])
    temp = hash_file.with_suffix(".tmp")
    temp.write_text(json.dumps(hashes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(hash_file)


def verify_description(product, hashes, required=False):
    key = product.get("supplier_listing_id")
    if key not in hashes:
        if required:
            raise ValueError(f"Missing reviewed source description for {key!r}")
        return
    body = product.get("description")
    if not isinstance(body, str) or not body.strip() or product.get("preserve_description") is not True or digest(body) != hashes[key]:
        raise ValueError(f"Inventory description differs from the full cleaned source for {key!r}")

