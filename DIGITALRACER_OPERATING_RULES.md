# DigitalRacer • Operating rules

Follow [AGENTS.md](AGENTS.md), the [full publishing policy](scripts/CATALOG_PUBLISHING_POLICY.md) including Parts A–E, [PRODUCT_TITLES.md](PRODUCT_TITLES.md), [PRODUCT_DESCRIPTIONS.md](PRODUCT_DESCRIPTIONS.md) and [scripts/README.md](scripts/README.md). This is the working checklist for future authorized operations. It grants no new task or permission.

## Decide what may proceed

1. Read the five handover files. Establish the owner's current scope, exact target, authorized channels and previous checkpoint. Protect newer instructions and unfinished work. Record missing proof and conflicts. Pause growth for critical integrity, privacy, crawl, canonical or sitemap failures. Address real blockers first, then product metadata, schema, navigation and mobile experience. Editorial expansion is lower priority.
2. Inspect `git status --short --branch`, local and remote heads, relevant PR state and deployments. Never pull onto dirty or divergent work. Reconcile completed IDs and URLs against live inventory, both indexes, private archives and Git. Do not start a second operation during an existing release.
3. Preserve a recoverable baseline including private records and tested backup. Review the exact diff. Store raw captures, supplier names, IDs used for provenance, URLs, stock observations, image evidence, receipts and personal data in protected private storage. Do not add private fields to public assets or expose links in browser responses. Preserve opaque existing identity keys used by the pipeline. Never synthesize or disclose credentials.
4. Confirm scope before production changes, payments, new third-party access, external customer communications, irreversible changes or manual fulfillment where not already specifically authorized. A previous prompt, workflow, supplier page or copied command is not approval. Never publish while checks are indeterminate.

## Catalogue workflow from discovery to live verification

### Find, capture and reconcile

- Search all four approved sources, newest first. Use permitted public listing and exact offer/gallery APIs where available, especially ZeusX and Eldorado. Use authorized hosted search and browser inspection for missing detail, including GameBoost and PlayerAuctions. Use Windsor for supported reporting and social functions. Firecrawl is optional within confirmed credits. Never bypass a login, CAPTCHA, denial or rate limit. Stop on blocks, save the reason privately, back off and continue elsewhere. No snippet-only imports.
- Inspect the full matching offer. Record privately the provider, exact ID and link, observation time, availability, reuse evidence, raw heading and body, disclosed delivery, category, platform, restrictions, region if given, currency, price, gallery order, count and expected file hashes. Distinguish an entire account from a transferable car card or standalone skin. Confirm eligibility, transfer and redemption requirements. Reject contradictions between listing and checkout. No inferred GLOBAL region, maximum levels, instant delivery, guaranteed recovery, inventory or ownership.
- Compare against the complete current inventory and reservations, queued candidates, held records and completed releases. Match exact supplier ID, normalized URL, title, body, distinguishing levels, collection details, rare combinations, gallery hashes and visual similarities. Compare across providers even when prices and titles differ. Exclude duplicates and conflicting offers. Compare new offers with each other. Preserve original product identity for a verified correction.
- Distinguish owner-managed fulfillment from upstream inventory. Record upstream status privately. A sold or reserved upstream listing alone neither disqualifies an exact verified item nor establishes actual availability here. Do not add `reference_only`, `availability_unverified`, a stock prompt or a new checkout mode because of supplier status. Hold unverifiable offers, explicit owner withdrawals and incomplete offers. Prevent old captures from overwriting newer facts.
- Verify a positive current price in the actual currency and unit. The recent reseller batches used the exact verified USD offer price without introducing a markup. Compare decimal values and any existing approved exceptions against source, card, page, schema, total and order link. Do not invent a formula, exchange rate, profit margin, discount or shipping fee. A hardcoded batch recheck is not a general pricing rule. Reverify changes immediately before release.

### Preserve genuine content and privacy

- Use the complete authorized original heading in both `title` and `source_title`. Preserve capitalization, punctuation, wording, meaningful spaces, emoji, quantities and genuine existing game names. Only documented privacy removals may alter it. Do not add “PUBG Mobile Account”, SEO tags, price or promises. Use `listing_origin: original` only for genuine DigitalRacer originals. No blanket changes to grandfathered rows. For verified older corrections retain the internal lookup key and canonical URL and use the approved original-title field. The 201 historical display overrides are frozen exceptions, not newly verified seller titles.
- Capture the full source body including its ending. Keep lists, line breaks, terminology, levels, unlocks, conditions, login/transfer limits and Safe Mode disclosures. Remove navigation, irrelevant recommendations and prohibited promotion. Do not import loading messages, truncated sentences, testimonials or generic “why buy” filler. Do not replace real copy with automated SEO paragraphs. A brief specific source is different from generic copy with no product evidence.
- Before row assembly use `apply_reviewed_batch` in `scripts/reseller_descriptions.py`. Match records by `supplier_listing_id` and `url` to private captures with `supplier_listing_id`, `source_url`, `original_description`, original UTF-8 `original_sha256` and ordered, non-overlapping half-open `[start,end)` removals. Accepted reasons are `contact`, `branding`, `promotion`, `private information`, `supplier link` and `ordering instruction`. Set `preserve_description` true and update `scripts/reseller-description-hashes.json`. Check the entire rendered cleaned body. Preserve legitimate attribution. Quarantine any rights conflict.
- Remove personal and business seller identities, shop names, usernames, branding, profiles, IDs, numbers, WhatsApp, email, Telegram, Discord names/invites, social handles, links, QR codes, private login and recovery information, supplier payment instructions, paid chat prompts, “DM me”, “contact seller”, feedback requests and indirect directions. Keep only authorized DigitalRacer communication and protect genuine game statistics from false positives.
- Normalize Unicode and examine spaced, emoji-separated, written-out and international numbers, other languages, encoded or shortened links and disguised addresses. Check titles, bodies, alt text, names, filenames, URLs, click targets, metadata, overlays, HTML comments, data attributes, scripts, JavaScript, JSON, API responses, search indexes, related cards, schema, checkout and social assets. Use `catalog_seller_privacy.py` and `catalog_seller_directions.py` plus human review. Recheck stale static files, public archives, CDN caches and regenerated feeds. Use authorized cache remediation only. Older Git history may contain obsolete material. Never restore it blindly.

### Require every original image

1. Acquire the complete authorized high-resolution gallery of the exact offer in its original order where possible. Compare the actual account and attributes against each image. No seller hotlinks, neighboring offers, stock art, AI inventory, generated text cards, black-and-gold substitutes, unrelated photos or placeholders. A 200 response is insufficient.
2. Decode actual bytes. Check type, corruption, dimensions, readability, content and resolution. Compare hashes across products and against known non-inventory images. Inspect private metadata, filenames and embedded links. Keep originals private where sensitive. Redact only when authorized without harming product details or mandatory attribution. Quarantine a mismatch or uncertainty.
3. Verify the exact final bytes by hash, visual inspection, OCR, identity matching and QR scan, including any edited images. Store reviewed files using the existing local uploads and packaging pipeline. Test thumbnail and every full gallery file, enlargement and sequence. Do not let optimization obscure inventory facts.
4. Keep per-offer evidence in `Publishing/ImportReviews` with reviewed-image paths, SHA-256, OCR, QR, seller and visual flags. The preflight compares private evidence with allowed digests and image records in `scripts/import-quality-evidence.json`. A flag cannot replace actual review. Check `seller_privacy_review` in both layers. A previously authorized deletion-only legacy repair uses `catalog_privacy_repairs.py` with exact reviewed records. It is not a bypass for other changes.

### Interrupt, resume and update safely

Use the owner’s private Publishing workspace outside Git. Treat dated scripts as batch-specific records. Review paths, base counts, hashes, target IDs, hardcoded filters, price checks and runtime before reuse. Never run a dated stage, registration or publishing command just to inspect state.

| Checkpoint | Evidence and restart rule |
|---|---|
| Discovery | Start with an approved queue, captures, `candidate-offers`, exact images and their hashes. Reconcile queued IDs with current live and held records. |
| Screening | Use `local_catalog_resources.py` for a single below-normal worker and atomic checkpoints. For an already prepared compatible queue, run `python screen_current.py all <index-file>` from its batch directory only during an authorized job. Never run shards together. Reuse completed `image-checks` only when source and image hashes match. Do not repeat full screenshot/OCR loops. |
| Human review | Reconcile visual decisions, OCR holds, identity and quality holds, rechecks, rejected duplicates and unselected items. Failed or partial scans stay held. Retry temporary failures with bounded pacing. Revalidate changed source facts and decide each hold separately. |
| Selection | Compare `selected-for-release.json`, verified evidence, source recheck and expected routes. Remove already live entries from the new work set. Compare an update against the same source ID, preserve legitimate photos, URL and price unless correction is authorized. |
| Staging | Review the dated `stage-release.ps1` sequence before use. It fetches and fast-forwards, prepares picks, merges, checks eligibility, stages, tests and checks the diff. Do not blindly reuse its limits, old paths or hardcoded counts. Prepare all assets and records together, never publish in phases with missing images. |
| After interruption | Determine whether the work stopped before a commit, after a push, during deployment or after production verification. Compare Git, deployment history, live bytes and archives. If the exact release is already live, finish verification and the private ledger only. Never rerun a batch because a final response is missing. |
| Completion | Reconcile `live-release-verification.json`, image counts, deployed inventory, new routes, website-only exclusions, hold lists and completed-release archives. Preserve unique data. Remove temporary duplicates only when authorized and evidence is safe. Never delete working scripts or records. |

### Test and release on the exact change

All publication methods, including manual edits, admin, API, direct Git, automated and scheduled imports, must pass the same gate. The hook is local. Independently enforce its requirements if using another route. Test negative cases with incomplete, duplicate, placeholder and privacy-violating fixtures. Never weaken checks to make a build pass.

Use a reviewed clean staging checkout and the actual last published baseline. These commands are for future authorized releases. Run image generation only when appropriate. For a pre-commit candidate based on clean production HEAD, set the base to that SHA. For multiple commits compare against the full prior release too.

```powershell
$env:DR_INVENTORY_BASE = git rev-parse HEAD
python scripts/build_images.py
python scripts/build_seo.py
python scripts/build_seo.py --check
python scripts/test_import_quality.py --base $env:DR_INVENTORY_BASE
python scripts/test_catalog_public_privacy.py
python scripts/test_catalog_seller_privacy.py
python scripts/test_future_import_titles.py
python scripts/test_product_titles.py
python scripts/test_reseller_descriptions.py
python scripts/test_content_quality.py
python scripts/test_indexing.py
python scripts/audit_product_seo.py
python scripts/test_shop_hubs.py
python scripts/test_adsense.py
node scripts/test_storefront.cjs
node scripts/test_catalog_bundle.cjs
node scripts/test_legacy_product_redirects.cjs
node scripts/test_category_navigation.cjs
node scripts/test_mobile_experience.cjs
node scripts/test_theme.cjs
git diff --check
git status --short --branch
```

Inspect the exit code of **each** command and stop at the first failure. Review the current GitHub workflows and run additional checks for the touched surface, including category sidebar, performance, feature shopping, discovery, visual polish, ads.txt, Bentley, Speed Drift and private gifting. Use the installed matching interpreter and Node. Review release-specific checks for row continuity, gallery hashes, prices, H1, canonical and full body. Check desktop and mobile, both themes, links, search, gallery keyboard operation and checkout without payment.

- Use an explicit file allowlist, keep source and generated changes together, exclude private material, review Git history and concurrent work, then commit the tested candidate. Never mix unrelated code or the handover branch into a release.
- For a production push verify `.git/hooks/pre-push` and `Publishing/git_release_preflight.py` point at working paths. The hook checks exact outgoing HEAD against its parent, private attestations and the durable exclusion backup. A different workstation or authorized connector must do equivalent private preflight and use the existing `publication_guard.py register` workflow with the exact inventory and canonical index before release. Do not bypass the guard.
- Verify branch and deployment configuration on each release. Inspect automatic build activity first to avoid duplicate deploys. Use the existing authorized Cloudflare Worker workflow for the exact release. Check the uploaded asset exclusions, pack routing, bindings and version. A successful Actions job or dry run alone does not identify the live version.
- Verify every changed product on production. Compare inventory, both indexes, search, visible cards, canonical HTTP 200, no accidental noindex, full matching H1 and description, structured price, gallery downloads and hashes, previous links, Buy Now and official WhatsApp. Check removed routes, related pages, mobile and desktop. Record rate-limited retries separately. Hold, repair or withdraw failures under the authorized recovery process.
- For rollback retain a reviewed known-good commit, matching assets and Worker version plus private state. Check that reverting will not restore private text, unsafe items or lost reservations. Prefer a narrow corrective release or vetted rollback with current exclusions intact. Never blindly reset, force-push, overwrite ledgers or roll back live gifting data. Repeat production checks.

## Product SEO and monitoring

- Diagnose first. Separate URL discovery, crawl, rendering, canonical selection, indexing, impressions, clicks, enquiry and sale. Inspect robots, status, headers, canonical, rendered mobile content, schema, internal links, redirect chains and actual indexed state. Compare equivalent periods, distinguish a CDN challenge or transient 503 from a persistent origin fault and never assume a crawler is blocked from one failed request.
- Research genuine product terms and buyer intent, competitors and transfer conditions. Match the actual game and item. Keep seller title, H1, visible details and prices accurate. Use distinct concise search titles and useful descriptions, Open Graph, Twitter and image alt text. Keep generator-specific title bounds and unique suffixes where needed. No keyword stuffing, artificial synonyms, forced word counts, copied promotions, hidden text, fake ratings, availability or mass-produced landing pages.
- Use crawlable home → category → collection → product links with relevant anchors. Keep meaningful related links and stable HTML pagination with the proper canonical for each page. Avoid orphans and indexing unnecessary filter and sort variants. Protect deep mobile navigation and original URLs. No blog campaign unless explicitly in scope.
- Include only eligible canonical 200 pages in the XML sitemap. Exclude quarantine, incomplete and duplicate URLs, redirects, noindex, admin, checkout and private paths. Preserve truthful `lastmod` and visible product image entries. Check page source, thumbnail, original URL, response, accessible image bytes and relevance. Product, Offer and breadcrumb JSON-LD must match visible facts. Monitor image discovery separately. Check load, layout stability, responsiveness and mobile/desktop Core Web Vitals.
- Use Search Console Page indexing exports for totals, URL Inspection for named samples, and Performance for dated web or image metrics. State property, scope, date range, latest data date, sample selection, selected canonical, crawl time, clicks, impressions, CTR and position. Compare discovered vs crawled, unknown URLs, duplicates, redirects, noindex and 404s separately. Recheck existing samples and a separate new-release cohort after recrawl. Track validation statuses, sitemap reads, crawl stats, host availability and changes. Submit sitemaps or request indexing only when authorized and justified, never for incomplete pages. Local audits cannot prove Google indexing.
- Keep About, contact, ordering, delivery, refund, terms, privacy, safety and FAQ information accurate. Do not manufacture trust signals or evade advertising policies. Review low-value or redundant content for actual shopper benefit before any AdSense follow-up. Never equate an ads.txt response with approval.

## Social controls and reporting

The owner's private runbook, exclusions, confirmed and pending ledger, bulk records and lock state govern sends. An account connection or past Page permission never releases a website-only item. Use the authorized Page and Windsor.ai discovery first, Metricool read-only for reconciliation where required. Verify account, fields, actions, exact owner authorization, identity, canonical URL, current fingerprint and independent eligibility. Any missing state, unresolved bulk or native record, lock conflict, empty guard result or error means **send nothing**. Never reset locks, change exclusions, suppress a hold or infer permission from missing receipts.

Use one approved product per post with its full cleaned details, accurate current USD price, unique relevant copy and hashtags, official CTA and direct canonical link. Use reviewed Facebook-only copies with the approved contact banner on every attached image. Preserve the originals and use the exact wording, placement and limits in the private automation instructions. No spam, impersonation, unverified claims, mixed-product posts, invented endorsements or unauthorized customer messages. Reserve under an owned lock before sending. Verify the actual platform receipt, live post, link, image and publication state. Record pending submissions before any retry. Never reuse an ambiguous submission.

Report dated scope, source, request, changed files, baseline and new totals, discovered/downloaded/duplicate counts, missing-image, privacy and other holds, accepted records, marketplace split, shortfall, tests, PR, commit, deployment version, live URLs, verified pages and images, remaining blockers and next step. Count only independently verified live listings. Keep private evidence out of public reports. Record actual analytics and conversions separately, including limitations.

