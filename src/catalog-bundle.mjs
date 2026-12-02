import entries from "./catalog-bundle-index.mjs";

export async function serveCatalogBundle(request, assets) {
  const url = new URL(request.url);
  const path = url.pathname;
  if (path.startsWith("/assets/catalog-packs/")) return new Response(null, { status: 404 });
  if (request.method !== "GET" && request.method !== "HEAD") return null;

  const isCatalogPagePath = path.startsWith("/p/") || path.startsWith("/shop/pubg-mobile-accounts/");
  const canonical = isCatalogPagePath && !path.endsWith("/")
    ? path.replace(/\/index\.html$/, "") + "/" : path;
  if (!Object.hasOwn(entries, canonical)) return null;
  if (path !== canonical) return Response.redirect(new URL(canonical + url.search, url.origin), 301);

  const [pack, offset, size, length, digest] = entries[canonical];
  const isPage = canonical.endsWith("/");
  const etag = '"' + digest + '"';
  const headers = {
    "Content-Type": isPage ? "text/html; charset=utf-8" : "image/webp",
    "Cache-Control": isPage ? "public, max-age=300" : "public, max-age=31536000, immutable",
    "X-Content-Type-Options": "nosniff",
    "Strict-Transport-Security": "max-age=86400",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; upgrade-insecure-requests",
    "Content-Length": String(length),
    ETag: etag,
  };
  if (request.headers.get("If-None-Match") === etag) {
    delete headers["Content-Length"];
    return new Response(null, { status: 304, headers });
  }
  if (request.method === "HEAD") return new Response(null, { headers });
  const packUrl = new URL("/assets/catalog-packs/catalog-" + pack + ".bin", url.origin);
  const response = await assets.fetch(new Request(packUrl, {
    headers: { Range: "bytes=" + offset + "-" + (offset + size - 1) },
  }));
  if (!response.ok) return new Response(null, { status: 503 });
  const buffer = await response.arrayBuffer();
  const entry = response.status === 206 ? buffer : buffer.slice(offset, offset + size);
  if (entry.byteLength !== size) return new Response(null, { status: 503 });
  const body = isPage
    ? new Blob([entry]).stream().pipeThrough(new DecompressionStream("gzip"))
    : entry;
  return new Response(body, { headers });
}
