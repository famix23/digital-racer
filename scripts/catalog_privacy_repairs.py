"""Verify explicitly reviewed, deletion-only repairs to existing public listings."""
from collections import Counter

from catalog_seller_privacy import findings

PUBLIC_TEXT_FIELDS = {"description", "title", "source_title", "seo_description"}


def remove_spans(value, spans):
    if not isinstance(value, str) or not spans:
        raise ValueError("a text redaction requires existing text and exact offsets")
    pieces = []
    offset = 0
    for start, stop in spans:
        if type(start) is not int or type(stop) is not int or not 0 <= offset <= start < stop <= len(value):
            raise ValueError("invalid or overlapping privacy redaction")
        pieces.append(value[offset:start])
        offset = stop
    pieces.append(value[offset:])
    return "".join(pieces).strip()


def repaired_row(previous, record):
    spans = record.get("fields")
    if not isinstance(spans, dict) or not spans or set(spans) - PUBLIC_TEXT_FIELDS:
        raise ValueError("privacy repair may only remove text from reviewed public fields")
    if previous.get("description_formatting") and "description" in spans:
        raise ValueError("formatted copy needs a separately reviewed repair")
    if not any(list(findings(previous[field])) for field in spans):
        raise ValueError("privacy repair must target an actual disclosure")
    updated = dict(previous)
    for field, cuts in spans.items():
        result = remove_spans(previous[field], cuts)
        if len(result) < (12 if field == "description" else 1):
            raise ValueError("privacy redaction leaves an incomplete published field")
        updated[field] = result
    for field in ("description", "title", "source_title", "seo_description", "seo_title"):
        if list(findings(updated.get(field, ""))):
            raise ValueError("seller contact or promotion remains after privacy redaction")
    if ("title" in spans or "source_title" in spans) and previous.get("source_title"):
        if updated["title"] != updated.get("source_title"):
            raise ValueError("public source title must equal the sanitized listing title")
    return updated


def verified_repairs(before, old_routes, after, routes, records, hash_product):
    """Return exact outgoing row fingerprints for valid in-place repairs."""
    remaining = Counter(hash_product(row) for row in before)
    previous = {route["url"]: row for row, route in zip(before, old_routes, strict=True)}
    approved = set()
    for row, route in zip(after, routes, strict=True):
        fingerprint = hash_product(row)
        if remaining[fingerprint]:
            remaining[fingerprint] -= 1
            continue
        record = records.get(fingerprint)
        path = route["url"]
        if record is None or record.get("canonical_path") != path or path not in previous:
            continue
        original = previous[path]
        if record.get("previous_sha256") != hash_product(original):
            continue
        if repaired_row(original, record) == row:
            approved.add(fingerprint)
    return approved
