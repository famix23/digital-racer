"""Exercise the source-capture path, full-body check and escaped canonical rendering."""
import json
import tempfile
from pathlib import Path
from reseller_descriptions import apply_reviewed_batch, digest, render_source, verify_description


def must_reject(function):
    try:
        function()
    except ValueError:
        return
    raise AssertionError("Expected invalid evidence or inventory to be rejected")


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    original = "🎮 M416 Lv 6\n\nSeller contact\nWait 72 hours <after adding>."
    contact = original.index("Seller contact")
    url = "https://example.test/listings/42"
    record = dict(supplier_listing_id="42", source_url=url, original_description=original,
                  original_sha256=digest(original), removals=[
                      dict(start=contact, end=contact+len("Seller contact\n"), reason="contact")])
    evidence = folder / "evidence.json"
    evidence.write_text(json.dumps([record]), encoding="utf-8")
    hashes = folder / "hashes.json"
    hashes.write_text("{}", encoding="utf-8")
    row = dict(supplier_listing_id="42", url=url)
    apply_reviewed_batch([row], evidence, hashes)
    expected = "🎮 M416 Lv 6\n\nWait 72 hours <after adding>."
    assert row["description"] == expected
    receipts = json.loads(hashes.read_text(encoding="utf-8"))
    verify_description(row, receipts, required=True)
    must_reject(lambda: verify_description({**row, "description": expected[:-1]}, receipts))
    must_reject(lambda: verify_description({**row, "supplier_listing_id": "43"}, receipts, required=True))
    must_reject(lambda: apply_reviewed_batch([{**row, "url": url+"9"}], evidence, hashes))
    assert "<strong>M416</strong>" in render_source(expected, [(2, 6, "strong")])
    assert "&lt;after adding&gt;" in render_source(expected)
    must_reject(lambda: render_source(expected, [(0, 1, "script")]))
print("Full source preservation, listing identity, ending and safe formatting passed.")

