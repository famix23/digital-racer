import { serveCatalogBundle } from "./catalog-bundle.mjs";
import thumbnailTargets from "./legacy-thumbnail-targets.mjs";
import { giftRoute } from "./gifting.mjs";
import { serveFeatureCollection } from "./feature-shopping.mjs";
export { GiftStore } from "./gifting.mjs";
/**
 * Canonicalize legacy /product?item= and /product.html?item= links.
 *
 * The public storefront already has an indexable /p/<slug>/ page for each
 * catalog item. Keep its generic product template noindex as a safe fallback
 * for unknown or ambiguous titles. Redirect ONLY recognized GET/HEAD titles.
 */
const CANONICAL_ORIGIN = "https://www.digitalracer.store";
// Explicit ads.txt response: no dependency on static asset availability or fallback HTML.
const ADS_TXT_CONTENT = "google.com, pub-3636750354534911, DIRECT, f08c47fec0942fa0\n";
const LEGACY_TITLES = new Map([
  [
    "X ULTIMATES 👑 ANUKHARA X-SUIT (⭐⭐⭐) ❄️ M416 ROARING IMMOLATION MAXX + UMP ANIVERSARRY COMBO (2x LOOT CRATE) 🏎️ LOTUS EMIRA SPORTS",
    "/p/pubg-mobile-account-anukhara-x-suit-3-m416-roaring-immolation-max/",
  ],
  [
    "( Karambit ) And ( Nine-Tails ) 2 In One Deal 🔥pubg mobile card collection",
    "/p/pubg-mobile-karambit-nine-tails-card-bundle-2-in-1-deal-instant/",
  ],
  [
    "Near to 98 Collection Account World Top 100 Account | Most Rarest Inventory every ||",
    "/p/pubg-mobile-world-top-100-account-near-98-collection-13-maxed-x-suits/",
  ],
]);

const SAFE_PRODUCT_ROUTE = /^\/p\/[a-z0-9]+(?:-[a-z0-9]+)*\/$/;

export function canonicalProductRoute(title, manifest) {
  if (typeof title !== "string" || !title || title.length > 2048 || !Array.isArray(manifest)) {
    return null;
  }
  const matches = manifest.filter(row => row && row.title === title && SAFE_PRODUCT_ROUTE.test(row.url));
  if (matches.length === 1) return matches[0].url;
  if (matches.length > 1) return null; // Multiple listings: do not guess which to send buyers to.
  const alias = LEGACY_TITLES.get(title);
  // Avoid stale aliases when the original listing has been removed.
  if (alias && manifest.some(row => row.url === alias)) return alias;
  // Historical search links may carry collapsed display whitespace. Match
  // spacing only, never spelling, case, punctuation or a guessed product.
  // Keep the noindex fallback if more than one listing could match.
  const normalized = title.trim().replace(/\s+/g, " ");
  if (!normalized) return null;
  const spacingMatches = manifest.filter(row => row && typeof row.title === "string" &&
    row.title.trim().replace(/\s+/g, " ") === normalized && SAFE_PRODUCT_ROUTE.test(row.url));
  return spacingMatches.length === 1 ? spacingMatches[0].url : null;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/images/optimized/") &&
        (request.method === "GET" || request.method === "HEAD")) {
      const match = /^\/images\/optimized\/([a-f0-9]{20})-(480|960)\.webp$/.exec(url.pathname);
      const target = match && thumbnailTargets[match[1]];
      if (target && target[0].includes(Number(match[2]))) {
        return Response.redirect(CANONICAL_ORIGIN + target[1], 301);
      }
    }
    if (url.pathname === '/gift' || url.pathname.startsWith('/gift/') || url.pathname === '/admin/gifting' || url.pathname.startsWith('/admin/gifting/')) {
      return giftRoute(request, env);
    }
    // Checkout prototype: handle the directory route explicitly; never cache it.
    if (["/checkout-preview", "/checkout-preview/", "/checkout-preview/index.html"].includes(url.pathname) &&
        (request.method === "GET" || request.method === "HEAD")) {
      const asset = await env.ASSETS.fetch(new Request(new URL("/checkout-preview/", url.origin), {method: request.method}));
      const headers = new Headers(asset.headers);
      headers.set("Cache-Control", "no-store");
      headers.set("X-Robots-Tag", "noindex, nofollow, noarchive");
      headers.set("Referrer-Policy", "no-referrer");
      return new Response(request.method === "HEAD" ? null : asset.body, {status: asset.status, headers});
    }
    // The Google ads.txt crawler must see a plain-text 200 response at either host.
    // HEAD uses identical headers without a body.
    if (url.pathname === "/ads.txt" && (request.method === "GET" || request.method === "HEAD")) {
      return new Response(request.method === "HEAD" ? null : ADS_TXT_CONTENT, {
        status: 200,
        headers: {
          "Content-Type": "text/plain; charset=utf-8",
          "Cache-Control": "public, max-age=300",
          "X-Content-Type-Options": "nosniff",
        },
      });
    }
    // Route both landing-page aliases to the canonical asset URL. Cloudflare
    // redirects direct /index.html requests back to /dropzone/; do not fetch
    // /dropzone/index.html from here or it would create a redirect loop.
    // Query strings (including UTM parameters) do not affect the asset lookup.
    if ((request.method === "GET" || request.method === "HEAD") &&
        (url.pathname === "/dropzone" || url.pathname === "/dropzone/" ||
         url.pathname === "/speed-drift" || url.pathname === "/speed-drift/")) {
      const assetURL = new URL("/dropzone/", url.origin);
      return env.ASSETS.fetch(new Request(assetURL, {method: request.method, headers: request.headers}));
    }
    if (
      (request.method === "GET" || request.method === "HEAD") &&
      (url.pathname === "/product" || url.pathname === "/product.html")
    ) {
      const title = url.searchParams.get("item");
      if (title && title.length <= 2048) {
        try {
          const manifestURL = new URL("/p/index.json", url.origin);
          const response = await env.ASSETS.fetch(new Request(manifestURL));
          if (response.ok) {
            const route = canonicalProductRoute(title, await response.json());
            if (route) {
              return new Response(null, {
                status: 301,
                headers: {
                  Location: CANONICAL_ORIGIN + route,
                  "Cache-Control": "public, max-age=300",
                },
              });
            }
          }
        } catch {
          // A temporary asset read failure must not break normal product browsing.
        }
      }
    }
    const feature = await serveFeatureCollection(request, env.ASSETS, serveCatalogBundle);
    if (feature) return feature;
    return (await serveCatalogBundle(request, env.ASSETS)) ?? env.ASSETS.fetch(request);
  },
};
