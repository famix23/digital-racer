# Catalog maintenance

The storefront is a static website. The admin edits `inventory.json` through GitHub; it is not an order, payment or stock database.

Preserve full reseller-written descriptions with `preserve_description: true`; do not replace them with short summaries. `PRODUCT_DESCRIPTIONS.md` defines required source-body preservation, privacy removals and live verification.

## Required exact supplier titles on new imports

For every **new reseller listing**, save the exact source heading in **both** `title` and `source_title` in `inventory.json`. Do not add a `PUBG Mobile Account` prefix unless it actually exists in the seller's title, and never trim away original game wording, emojis, punctuation, capitalization or item details. The admin editor now exposes a "Supplier Title Proof" field for this. For an original DigitalRacer-created product, use `listing_origin: original`; otherwise `reseller` is assumed.

Pull-request and main-branch checks run `scripts/test_future_import_titles.py` against the previous inventory; newly imported reseller titles that do not exactly equal `source_title` fail validation. The check verifies preservation of the recorded source title; a human or importer must still verify that text against the actual reseller page. Existing listings are grandfathered and never bulk-renamed. `PRODUCT_TITLES.md` has the full policy. After updating inventory, regenerate static pages as noted below.

After assembling the outgoing inventory or template changes, run the required generation and release checks from the repository root for the release candidate, rather than for each individual listing. Routine imports follow the Fast Routine Import Checklist in `AGENTS.md`. Local core gates for a routine release candidate:

```sh
# Optional if discovery only returned IDs/URLs; output is private and NOT publishable.
python3 scripts/fast_screen_batch.py --batch /tmp/digitalracer-batch/discovered.json --discovery-only --out-dir /tmp/digitalracer-batch
# Fetch exact full offer details for survivors before this required text gate.
python3 scripts/fast_screen_batch.py --batch /tmp/digitalracer-batch/candidates.json --dedupe-only
python3 scripts/fast_screen_batch.py --batch /tmp/digitalracer-batch/staged.json --image-root /tmp/digitalracer-batch/images --require-images
DR_INVENTORY_BASE=<published-sha> python3 scripts/test_future_import_titles.py
python3 scripts/test_reseller_descriptions.py
python3 scripts/test_catalog_seller_privacy.py
DR_INVENTORY_BASE=<published-sha> python3 scripts/test_import_quality.py
python3 scripts/build_images.py
python3 scripts/build_seo.py
python3 scripts/build_seo.py --check
 # Run screener regression fixture for screener changes or as required by CI; not an additional routine local gate.
```

GitHub Actions CI then runs the full storefront, SEO, indexing, mobile, privacy and deterministic rebuild suite on the pull request. Do not locally duplicate that entire CI suite during a routine import unless a core gate or CI failure requires it.

The image step maps each catalog thumbnail to its canonical inventory file and removes generated `images/optimized/` copies so the Workers Free asset count stays under 20,000 files. It never overwrites originals. The SEO step uses only Python's standard library (Python 3.12 or later), preserves existing product routes, and generates product pages, homepage/catalog cards, metadata, structured data and the sitemap. Commit generated files with source changes.

CMS-only additions render in the browser, but their canonical pages and image map need this build before deployment. The checked-in output remains deployable without a separate image runtime.

`test_storefront.cjs` uses only Node built-ins. It checks malicious text/image inputs, JavaScript syntax, unique product lookup, price agreement and canonical-page indexability. Also verify search, filters, gallery keyboard controls and Buy Now links in a browser before publishing template changes.

The CMS dependency is version-pinned with an SRI hash in `admin/index.html`. Update its version and integrity together, then verify the sign-in screen and normal editing workflow. Never commit access tokens. `_headers` supplies baseline Cloudflare security headers and admin noindex directives; it does not replace authentication or a complete CSP that restricts script sources.

## Efficient routine catalog releases

Follow the Fast Routine Import Checklist in `AGENTS.md`. Use `scripts/fast_screen_batch.py` on the staged private batch: first `--dedupe-only` before image download, then full OCR/QR/privacy screening after images exist. The script writes a private `apply_reviewed_batch`-ready JSON and a quarantine report under `/tmp/digitalracer-fast-screen` by default. Flagged images need quarantine or targeted contact-sheet review; clean images do not need one-by-one manual inspection. Reuse the full screen result for identical staged bytes/baseline/inputs/version/environment at the same prescribed stage; do not OCR the same unchanged batch twice. Summary JSON includes elapsed screening seconds; follow the 30-minute target and record actual stage times as described in AGENTS.md.

Maintain a private source/review and candidate/test-result checkpoint, and resume from the first incomplete or invalidated step. A test mentioned in multiple sections is one obligation per exact candidate and prescribed stage, not multiple manual executions. Reuse only a verified pass with identical relevant inputs, baseline, artifacts, test version and environment. Preserve required CI and fresh live checks. Inspect compact results; retain full logs privately. On failure, resolve the blocker or quarantine invalid products, rerun failed/invalidated checks and hold the affected release until mandatory gates pass.

Do not conduct unrelated audits, repairs, SEO research, redesigns or additional test development before publishing compliant routine imports. Preserve all mandatory quality, source, title/body, image/OCR/QR, seller privacy, technical and deployment safeguards. After CI passes and the change is merged, deploy and verify the entire new batch in production.

Use the existing repository workspace and an exact published comparison revision; do not fetch full history when only the current candidate and exact baseline are required. The CI checkout fetches the event baseline on demand and still runs every required check. The post-deployment AdSense job only checks out its three input files, then verifies every required live URL. The redirect regression test reuses the immutable parsed fixture for the exhaustive loop and performs real JSON-response tests for the critical paths; the per-title redirect assertions and production behavior are unchanged.

## SEO-only product metadata policy

Keep the public catalog layout, category controls, supplier titles, prices and purchase flow unchanged when adjusting search visibility. `scripts/build_seo.py` now bounds HTML `<title>` (and the matching Open Graph/Twitter title) to about 65 characters for search snippets, while keeping the full verified seller name in visible H1s and cards. Future catalog images should use `scripts/seo_image_filename.py` so new uploads keep descriptive filenames; existing image URLs are never renamed. Product JSON-LD names are limited to 150 Unicode characters. Wrangler applies the same rule to legacy pages and compressed copies at build time. Listings with otherwise identical shortened search titles retain unique listing numbers. This is **not** permission to shorten or rewrite supplier titles in `inventory.json`.

The public JSON feeds `/inventory.json` and `/p/index.json` are still served for the storefront but carry `X-Robots-Tag: noindex`, so their raw data is not presented as a substitute for canonical HTML product pages. When editing this metadata, regenerate canonical pages and validate `scripts/test_indexing.py`, `scripts/audit_product_seo.py`, and `scripts/build_seo.py --check`. Never add hidden keyword text or invent product attributes for indexing.

## Legacy product query URLs and Google canonicalization

The canonical product URL is `/p/<slug>/`. Cloudflare Workers runs `src/worker.mjs` **only** before `/product` and `/product.html` requests, where it permanently redirects exact, unambiguous `?item=<title>` matches to the current canonical `/p/` URL found in `p/index.json`. Three known legacy title aliases are handled explicitly. Unknown, ambiguous or title-less URLs continue using the existing generic noindex fallback. The script never redirects unrelated routes, edits product titles or accepts arbitrary external destinations.

Keep `src` excluded from the public static asset upload via `.assetsignore`. The `assets.binding`/`run_worker_first` Cloudflare configuration is required for server-side redirects. If the site uses a different deploy backend, these redirects must be implemented there separately; a Netlify static preview does not execute the Cloudflare Worker. Verify a real 301 on the production domain after deployment. The Google Search Console `noindex` example count may take time to update because Google must recrawl the old URLs.

## Catalog import quality gate

New or materially changed supplier offers require an exact original title, a reviewed
source description, positive verified USD price, category, region when supplied,
canonical product page, SEO fields, and product-specific original images.
Copy reviewed images to local catalog assets. The thumbnail and gallery must use
verified images of the same offer. A working URL alone is insufficient.
Reject placeholders, unrelated images, duplicate offers, and missing source evidence.
Record reseller stock status privately. Publish otherwise fully verified sold,
reserved, inactive or unavailable reseller offers as regular website listings with
the standard Buy Now action and pricing rules. The owner handles fulfillment.
Verify purchase behavior on both the live catalog card and product page.
Keep the full source capture and image review private. Record the public-safe
evidence digest, reviewed asset hashes, product fingerprint and canonical path
in the import evidence file. Run the quality gate against the previous published
commit before pushing or deploying. Failed offers stay in private quarantine.
Reserve a quarantined product's route so another offer cannot inherit it.
After deploying, check the live catalog card and the individual product page.


## Permanent publishing policy and privacy evidence

Follow the Fast Routine Import Checklist in `AGENTS.md`. Use
[CATALOG_PUBLISHING_POLICY.md](CATALOG_PUBLISHING_POLICY.md) for edge cases.
Run `test_import_quality.py` against the last published inventory. Capture source
availability, reuse rights, seller-identity matching, OCR, QR and visual review
in protected private records. `scripts/fast_screen_batch.py` performs the
automated OCR, QR and regex screen. Save only the review digest and permitted flags
in the public attestation. Record `seller_privacy_review` as true publicly and
privately after review. The private evidence must attest OCR and QR screening for
each exact published image. Quarantine any product with unresolved findings.
Verify actual live content after deployment.


Run `test_catalog_public_privacy.py` on regenerated inventory, catalog feeds,
search data and canonical HTML. Contextual checks flag directions to reseller
profiles, external chats, review requests and disguised contacts. Validate
ambiguous context before approving the exact deletion; preserve game facts and
official DigitalRacer support. Legacy cleanup can use a deletion-only reviewed
record for the same canonical URL. All other production changes continue to
require full source and original image review.

### PUBG Mobile car-card image SEO pilot

Only eligible Car Card listings use the reviewed image labels in
`scripts/car_image_labels.json`. Existing image and product URLs are immutable
for this pilot. For a newly approved car-card upload, generate the filename
using `python3 scripts/seo_image_filename.py --title '<verified title>' --category 'Car Card' --index 1 --source '<reviewed image file>'`
before saving it, using sanitized public title terms and the content digest,
not any reseller ID. Keep the original bytes and provenance evidence private;
record a concise visual description, SHA-256, width and height of each approved
public image in the label map. Labels must describe the actual image (including
promotional artwork or collection grids), not unverified item claims. Keep
shared-image labels generic and never add private contact information.
