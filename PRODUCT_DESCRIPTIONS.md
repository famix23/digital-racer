# Full reseller descriptions

The owner requires the full reseller-written product description on catalog pages. This applies to GameBoost, ZeusX, Eldorado, U7BUY, PlayerAuctions and future authorized reseller sources.

Copy the complete source description into `description`; set `preserve_description: true`. Preserve item lists, levels, counts, formatting, login/transfer conditions, compatibility, restrictions and limitations. Do not replace the description with a title-based summary or account-level/tier fields. Extra factual attributes may accompany the source body, but must not replace it. A short source description can remain short; never invent missing details.

Remove supplier personal/contact information, private account IDs, credentials, marketplace branding and supplier links. Retain legitimate license attribution. Use only Digital Racer's WhatsApp +923454342911 for ordering. Keep a private import report recording the source URL, full-description comparison and required removals.

Publish the product title and product description without reseller names, source labels, seller-specific ordering instructions or merchant self-promotion such as "WHY BUY FROM US?" sections. Preserve all actual product details and transfer limitations when removing these sections; do not replace them with new Digital Racer service promises.

When restoring a shortened existing description, verify the same supplier listing ID on the actual source page. Preserve its catalog identity, title, price, photos and canonical URL. Preserve useful existing factual detail alongside the full source description. Do not replace unrelated existing descriptions or remove disclosed transfer limitations.

Regenerate product pages after inventory changes and verify that the live description contains the entire cleaned source body, including its ending. Check the full body, not just a prefix or length.

Before assembling catalog rows, call `apply_reviewed_batch` in `scripts/reseller_descriptions.py` on the selected supplier records. Supply their exact `supplier_listing_id` and `url`, and a private JSON array of source captures. Each capture records `supplier_listing_id`, `source_url`, `original_description`, its UTF-8 `original_sha256`, and any reviewed `removals`. Each removal specifies a half-open character range (`start`, `end`) and a reason accepted by the helper. Keep raw captures and private data outside the repository.

Use the resulting `description` and `preserve_description` fields for the inventory. Commit the updated `scripts/reseller-description-hashes.json` alongside it. The import check requires a matching hash for each new reseller listing. The page builder checks the entire reviewed body before rendering.

## Efficient execution of description checks

Follow the [release-efficiency policy](scripts/CATALOG_PUBLISHING_POLICY.md). Batch the existing reviewed-description helper; preserve complete source comparisons, privacy redactions and hashes. Reuse only matching current evidence for unchanged inputs within the required stage. Reverify changed, stale, missing or uncertain evidence. Do not individually rebuild each product or repeat passing checks on identical inputs. Keep all required release and fresh live full-body checks intact.
