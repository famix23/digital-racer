# DigitalRacer • Current status

**Snapshot for 16 December 2026, Asia/Karachi.** Recheck before action. This is the preservation checkpoint. The next session should report drift and unresolved items before doing new work. Private measurements, release IDs, local paths, recovery instructions and the list of sources are in the owner's local backup.

| Classification | Meaning |
|---|---|
| VERIFIED COMPLETE | Specific check or deliverable has supporting evidence at this snapshot. |
| IN PROGRESS | Partial result, unresolved validation or monitoring remains. |
| PENDING | No authorized action taken yet, including work deliberately deferred. |
| BLOCKED | Known dependency or failure prevents progress. |
| UNVERIFIED | Evidence is insufficient to conclude that it works or was completed. |

## Source control, release and inventory

| Status | Item and evidence |
|---|---|
| VERIFIED COMPLETE | [Public repository](https://github.com/famix23/digital-racer) default `main` and primary working branch `catalog-dec5-reseller90` tracking `origin/main` both pointed at [449f57623adaee30024fd23defe8201c42cc1997](https://github.com/famix23/digital-racer/commit/449f57623adaee30024fd23defe8201c42cc1997), 15 Dec 21:45 PKT, “Publish 100 reviewed PUBG Mobile listings”. Worktree clean, shallow history. This is the production baseline, separate from the documentation commit. |
| PENDING | The local branch named `main` is **one ahead and 38 behind** at `2235fdb115b31441d7fe3a09a05ca6ce1ee073d3`. Its subject resembles an upstream release but the commits differ. Preserve its recovery bundle. `catalog-reseller90-followup` at `9cb2c41a` was 32 behind. Never force-sync either branch. |
| VERIFIED COMPLETE | Pre-handover GitHub inventory found 151 branches and 147 PRs, with 131 merged, 10 open and 6 closed unmerged. The documentation branch `docs/digitalracer-continuity-2026-12-16` is separate. No PR or merge is required to read it. Use `git log -1 origin/docs/digitalracer-continuity-2026-12-16` for its exact tip. |
| VERIFIED COMPLETE | [Home](https://www.digitalracer.store/), [catalogue](https://www.digitalracer.store/catalog), [inventory](https://www.digitalracer.store/inventory.json) and [canonical index](https://www.digitalracer.store/p/index.json) returned 200. Inventory and index matched the release files and contain **7,624 items and 7,624 unique product routes**. Accounts 6,643, Car Cards 108, UC Top-Ups 11, In-Game Items 796, Rank Boosting 11, Popularity 55. |
| VERIFIED COMPLETE | 15 Dec release added **100 accounts** from 91 Eldorado, 8 ZeusX, 1 GameBoost and 0 PlayerAuctions. Saved live verification covers 100 pages and 408 images. On 16 Dec all 100 paths, titles and prices matched the current live index, all 100 private evidence digests matched public attestations and all 408 local final image hashes and recorded review flags matched. No new import or fresh manual review. |
| IN PROGRESS | There are 628 reserved routes. Keep holds private and recover only with complete, lawful evidence. Reserved routes are not a count of new qualifying offers. Do not assume all historical rows have the same private proof as the latest batch. |
| VERIFIED COMPLETE | Cloudflare Worker build check succeeded on the production SHA. The latest deployment log records successful upload and trigger deployment. Live inventory, canonical index, sitemap and payment configuration agreed with local files after newline normalization. The private companion records exact Worker receipts. |
| UNVERIFIED | Separate Cloudflare Pages check failed. The latest active traffic split, full dashboard release timeline, Pages failure cause and any other external integration settings were not independently established. Do not treat a Pages failure alone as proof that the Workers storefront is down. |
| VERIFIED COMPLETE | [Push diagnostics](https://github.com/famix23/digital-racer/actions/runs/49594012451) and [16 Dec diagnostics](https://github.com/famix23/digital-racer/actions/runs/49841770369) succeeded, including the configured live sitemap audit. The [AdSense workflow](https://github.com/famix23/digital-racer/actions/runs/49594012217) validation job succeeded. |
| UNVERIFIED | Production verification in that AdSense run was cancelled. This does not establish ad serving, account approval or failure. |

## Product discoverability

| Status | Observed evidence and next check |
|---|---|
| VERIFIED COMPLETE | [robots.txt](https://www.digitalracer.store/robots.txt) has an edge-managed block followed by general allow, admin exclusion and the sitemap reference. Raw inventory and indexes returned noindex. [sitemap.xml](https://www.digitalracer.store/sitemap.xml) returned 200 with 7,824 unique URLs, 7,624 product entries, 54 shop entries and 18,026 image entries in the same XML. All current product paths were present. Every product had at least one image entry. Entries are not necessarily unique assets or indexed images. |
| VERIFIED COMPLETE | Five priority shop pages contribute four visible product image references apiece. They cover Glacier, X-Suits, Bentley on Car Cards, Popularity and Brainrot on In-Game Items. Preserve the selection logic in `scripts/priority_sitemap_images.py`. |
| VERIFIED COMPLETE | Live HTML checks for all **90** current shop routes found HTTP 200, matching canonical and visual cards with names and USD prices. All 7,624 distinct product paths were linked. All 32 category and 36 collection pages modified in PR #146 still returned 200 with cards. The current split is 42 category and 48 feature routes. The current count includes pagination. Do not compare all served routes directly to the sitemap count. |
| IN PROGRESS | Among 12,387 card appearances, 12,385 included an image element. Two displayed “Photo not available” in the Accounts and UC Top-Ups hubs. See [account](https://www.digitalracer.store/p/pubg-mobile-account-lv74-55-mythic-skins-19-gun-lab-m416-tidal-lvl-5/) and [UC](https://www.digitalracer.store/p/pubg-mobile-660-uc-top-up-fast-secure-global-delivery/). Inspect image format and authorization before any repair. This HTML check did not decode every remote photo. |
| VERIFIED COMPLETE | Rendered category searches returned Bentley in Car skins (81 results), Glacier in Accounts (3,428) and Brainrot in In-game items (481). First 48 shown in each. The full category set remains intact. These are search results at test time. |
| VERIFIED COMPLETE | Saved release audit recorded 7,624 meta titles, 7,624 unique descriptions, priced structured offers, Product image references and WhatsApp links for all items. Index checks recorded 52 redirect rules, 7,895 HTML files and 118,639 internal links. Bundle tests covered 10,677 routes. |
| IN PROGRESS | The product audit reported 352 warnings, comprising 305 brief source descriptions and 47 long search titles, with zero errors. Review specificity and snippet quality by product. Do not pad short genuine copy. Review seller-directed wording in legacy recommendation cards. Automated checks alone cannot clear all old images and text. |
| VERIFIED COMPLETE | Search Console domain connection worked. Dec 16 inspections of the homepage, six category roots and three collection roots (Glacier, X-Suits, Mummy) returned submitted and indexed with matching Google canonicals. |
| IN PROGRESS | Ten fixed product checks returned 5 submitted and indexed, 1 discovered but not indexed and 4 unknown to Google. Ten separate products from the 15 Dec batch were all unknown. Monitor these same cohorts separately after recrawl. These samples do not establish an overall rate, rejection or delisting. |
| UNVERIFIED | Current *sitewide* and *product-only* index totals and full live Core Web Vitals. The older saved export ends on Dec 7. The owner’s private evidence contains the exports, sampled URLs, selected canonical comparisons and dated performance. A feed count, sitemap, search result or successful HTTP check is insufficient. |

## Checkout, gifting, design and growth

| Status | Evidence and boundary |
|---|---|
| VERIFIED COMPLETE | A live Bentley product rendered Buy Now and Chat with Seller. Buy Now reached the correct product in [checkout](https://www.digitalracer.store/checkout-preview/), showing USD 268.00 and 268.00 USDT, manual verification, optional transaction ID and a WhatsApp notification link. A screenshot can be attached privately in WhatsApp. No direct web upload appeared. |
| UNVERIFIED | No payment, screenshot transfer, seller notification, order fulfillment or transfer was attempted. Active alternative payment controls and any separate upload backend were not established. Do not implement them from an old proposal. |
| VERIFIED COMPLETE | Ferrari, Bentley Holocrystal and Brainrot recipient routes, Speed Drift and DropZone returned 200 with noindex headers. The three standalone files contain recipient review and sharing controls. |
| UNVERIFIED | End-to-end sends, recipient identification, real game delivery and the full interaction matrix for the legacy gift pages remain untested here. |
| BLOCKED | Private gifting administration returned HTTP 503 on Dec 15 and 16. A browser showed “Gifting studio is not configured.” Review the authorized Worker binding and private configuration separately. Do not infer the missing value, expose it or recreate pages. |
| VERIFIED COMPLETE | [Gift Link Studio V2](https://www.digitalracer.store/gifting-studio-v2/) is live. HTTP 200, noindex, matching inline script and 7,624 searchable items. Changed the Bentley selection, chose quantity 2, generated an unpersonalized link, opened it in a second tab, verified the item and quantity and used synthetic recipient details to check the prefilled WhatsApp target. |
| UNVERIFIED | The historical deployment check reported opening WhatsApp. No actual message delivery was verified then or during this audit. The public utility does not depend on functioning private administration. |
| PENDING | Mobile redesign deliberately deferred 14 Dec. No prototypes, resumption or deployment without a new explicit request. Preserve the existing design. |
| IN PROGRESS | `assets/theme.js` prepares `whatsapp_click` only when `window.gtag` exists. No active measurement initializer was found in the checked templates and scripts. OpenSEO reported no linked GA4 property. Cloudflare telemetry is separate. |
| UNVERIFIED | GA4 acquisition, event receipt, key-event setup and enquiry or sales attribution. Verify the correct property, real event collection and privacy-safe parameters before claiming conversions. |
| VERIFIED COMPLETE | [ads.txt](https://www.digitalracer.store/ads.txt) returned the expected content. The file-delivery issue was repaired. |
| UNVERIFIED | AdSense approval and resolution of the historical low-value-content rejection. Check the current account decision before any claim. |
| BLOCKED | Facebook sends remain on reconciliation hold even though the Page connector was available. Do not start a second automation. Instagram needs reconnection. X posting access has no usable confirmation. Firecrawl showed no remaining credits. |
| PENDING | Resume evidence reconciliation, technical triage and monitoring only under the owner’s next instruction. Marketing, public submissions and production changes are separate scopes. |

## Outstanding pull requests

Each is **PENDING** review, not a publishing queue. Compare with current main for superseded changes. Recheck exact files, tests and live behavior before reviving any work.

| PR | Scope | Decision for next session |
|---|---|---|
| [#148](https://github.com/famix23/digital-racer/pull/148) | Ten search refinements and one generic offer hold | Head `c003a80f` was four ahead and 19 behind. Latest validation passed after earlier failures. Worker build succeeded, Pages failed. The old listing hold overlaps a later release. Compare individual paths and generator changes. Never merge the old inventory wholesale. |
| [#141](https://github.com/famix23/digital-racer/pull/141) | Six account search titles | Check verified features and current output first. |
| [#137](https://github.com/famix23/digital-racer/pull/137) | Guide discovery | Leave aside under current product priority. |
| [#136](https://github.com/famix23/digital-racer/pull/136) | CSS motion | No redesign authority. |
| [#129](https://github.com/famix23/digital-racer/pull/129) | Mobile load and vehicle discovery | Reconcile later responsive and discovery changes. |
| [#117](https://github.com/famix23/digital-racer/pull/117) | Two guide titles | Lower priority. |
| [#109](https://github.com/famix23/digital-racer/pull/109) | GameBoost import preparation | Do not replay stale candidates. |
| [#54](https://github.com/famix23/digital-racer/pull/54) | Historic 510-product shopping hubs | Subsequent hubs and cards exist. Preserve current inventory. |
| [#51](https://github.com/famix23/digital-racer/pull/51) | Instagram drafts and export | Reauthorize and reconcile. Drafts are not receipts. |
| [#44](https://github.com/famix23/digital-racer/pull/44) | Articles and category discovery | Leave editorial work alone. |

**PENDING** review only if relevant. PRs #49, #82, #84, #86, #93 and #111 were closed without merging. A similar feature can have arrived elsewhere. Read the [work log](DIGITALRACER_WORK_LOG.md) before proposing work.

