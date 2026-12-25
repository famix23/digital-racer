#!/usr/bin/env python3
"""Fast discovery invariants; no OCR/QR dependencies required for these unit checks."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fast_screen_batch as fs


def row(key, **kw):
    return {"supplier_listing_id": key, "url": "https://www.eldorado.gg/offer/" + key,
            "marketplace": "Eldorado", **kw}


class DiscoveryTests(unittest.TestCase):
    def test_provisional_partial_rows_and_duplicate_ids_urls(self):
        existing = row("old", title="Old account", description="Old authentic body")
        fresh = row("new")
        result = fs.discover_candidates(
            [row("old"), row("alias", url=existing["url"]), fresh, fresh,
             row("bad", marketplace="unknown"), row("title", title="Old account")],
            [existing])
        self.assertEqual(result["discovery_candidates"], [fresh])
        self.assertEqual(len(result["rejected"]), 5)
        self.assertNotIn("clean", result)
        self.assertNotIn("evidence", result)
        self.assertFalse(fs.screen_batch([fresh], [], dedupe_only=True)["clean"]["products"])

    def test_explicit_messaging_identity(self):
        for text in ("Skype: live:original-seller", "Skype username: private_seller", "Signal handle: seller123", "WeChat ID: seller123", "join.skype.com/example"):
            self.assertTrue(fs.privacy_labels(text), text)
        self.assertFalse(fs.privacy_labels("Buy now on WhatsApp number +923454342911"))
        self.assertFalse(fs.privacy_labels("Account linked to email; login change after six days."))

    def test_cli_does_not_write_publishable_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inv, batch = root / "inventory.json", root / "batch.json"
            inv.write_text("[]")
            batch.write_text(json.dumps([row("fresh")]))
            self.assertEqual(fs.main(["--inventory", str(inv), "--batch", str(batch),
                                      "--out-dir", str(root), "--discovery-only"]), 0)
            self.assertTrue((root / "discovery-candidates.json").is_file())
            self.assertFalse((root / "clean-batch.json").exists())
            self.assertGreaterEqual(json.loads((root / "discovery-summary.json").read_text())["elapsed_seconds"], 0)

    def test_shared_paths_still_quarantine_duplicate_and_privacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "same.webp"
            path.write_bytes(b"same exact image")
            candidates = [row("a", title="A", description="Body A", images=[str(path)]),
                          row("b", title="B", description="Body B", images=[str(path)])]
            report = {"sha256": fs.sha256_file(path), "flagged": True,
                      "reasons": ["image privacy finding: phone"]}
            with patch.object(fs, "inspect_image", return_value=report) as inspect:
                result = fs.screen_batch(candidates, [], require_images=True)
            inspect.assert_called_once_with(path.resolve(), True, True)
            self.assertEqual(len(result["clean"]["products"]), 0)
            self.assertIn("image privacy finding: phone", result["quarantine"]["items"][0]["reasons"])
            self.assertIn("duplicate image hash in batch", result["quarantine"]["items"][1]["reasons"])
            with patch.object(fs, "sha256_file", wraps=fs.sha256_file) as hash_file:
                index = fs.InventoryIndex(candidates, hash_images=True)
            hash_file.assert_called_once_with(path.resolve())
            self.assertEqual(index.match(row("c"), [report["sha256"]]), "duplicate image hash")


if __name__ == "__main__":
    unittest.main()
