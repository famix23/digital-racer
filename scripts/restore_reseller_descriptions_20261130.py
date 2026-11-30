#!/usr/bin/env python3
"""Apply source-verified description-only recovery manifests, fail closed on identity or old-value mismatch."""
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
inventory = ROOT / "inventory.json"
raw = inventory.read_bytes()
original = json.loads(raw)
items = original["items"]
by_id = {}
for item in items:
    sid = item.get("supplier_listing_id")
    if sid:
        by_id.setdefault(sid, []).append(item)
records = []
for p in sorted((ROOT / "content").glob("reseller-description-recovery-20261130-batch-*.json")):
    records.extend(json.loads(p.read_text(encoding="utf-8"))["restored"])
if not records:
    raise SystemExit("No verified recovery records")
seen = set()
expected = json.loads(raw)
expected_map = {i.get("supplier_listing_id"): i for i in expected["items"] if i.get("supplier_listing_id")}
text = raw.decode("utf-8")
applied = 0
for record in records:
    sid = record["id"]
    if sid in seen or len(by_id.get(sid, [])) != 1:
        raise SystemExit(f"Duplicate or missing source ID: {sid}")
    seen.add(sid)
    item = by_id[sid][0]
    if item.get("title") != record["title"]:
        raise SystemExit(f"Title mismatch: {sid}")
    desc = record["description"]
    if not isinstance(desc, str) or not desc.strip() or desc == record["old"]:
        raise SystemExit(f"Invalid source description: {sid}")
    if re.search(r'https?://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b(?:wa\.me|t\.me)\b', desc, re.I):
        raise SystemExit(f"External contact/link needs review: {sid}")
    if item.get("description") == desc:
        continue
    if item.get("description") != record["old"]:
        raise SystemExit(f"Old description changed: {sid}")
    needle = '"supplier_listing_id": ' + json.dumps(sid, ensure_ascii=False)
    at = text.find(needle)
    prefix = '"description": '
    start = text.rfind(prefix, 0, at)
    old = prefix + json.dumps(record["old"], ensure_ascii=False)
    if at < 0 or text.find(needle, at + 1) != -1 or start < 0 or text[start:start + len(old)] != old:
        raise SystemExit(f"Exact text guard failed: {sid}")
    text = text[:start] + prefix + json.dumps(desc, ensure_ascii=False) + text[start + len(old):]
    expected_map[sid]["description"] = desc
    applied += 1
if json.loads(text) != expected:
    raise SystemExit("Description-only equality check failed")
inventory.write_bytes(text.encode("utf-8"))
print(f"Verified {len(records)} records; restored {applied} descriptions; no unrelated inventory fields changed.")
