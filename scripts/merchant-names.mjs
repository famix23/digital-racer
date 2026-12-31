// Package generated static and bundled product pages together for Workers.
// Matches truncate(title, 150) in build_seo.py. Count Unicode code points.
import { readFileSync, writeFileSync } from "node:fs";
import { gzipSync, gunzipSync } from "node:zlib";
import { createHash } from "node:crypto";
import { useRenderedProduct, omitLongSlugSku } from "./static-product.mjs";
import { thumbnailTargets } from "./legacy-thumbnails.mjs";
import entries from "../src/catalog-bundle-index.mjs";

function merchantName(title) {
  const chars = Array.from(title);
  if (chars.length <= 150) return title;
  const cut = chars.slice(0, 149);
  const space = cut.lastIndexOf(" ");
  if (space >= 75) cut.length = space;
  return cut.join("").replace(/[ ,|·-]+$/u, "") + "…";
}

function update(html, url) {
  let found = false;
  const result = html.replace(/<script type="application\/ld\+json">([^]*?)<\/script>/g, (script, body) => {
    const item = JSON.parse(body);
    if (item["@type"] !== "Product") return script;
    if (found || !item.name?.trim()) throw Error("Invalid Product: " + url);
    found = true;
    const name = merchantName(item.name);
    if (name === item.name) return script;
    const updated = script.replace(/("name"\s*:\s*)"(?:[^"\\]|\\.)*"/u,
      (_, key) => key + JSON.stringify(name).replaceAll("</", "<\\/"));
    if (JSON.parse(updated.slice(updated.indexOf(">") + 1, -9)).name !== name)
      throw Error("Unexpected Product format: " + url);
    return updated;
  });
  if (!found) throw Error("Missing Product: " + url);
  return useRenderedProduct(omitLongSlugSku(result, url));
}

const catalog = JSON.parse(readFileSync("assets/catalog-index.json", "utf8"));
const packs = new Set();
let changed = 0;
for (const {url} of catalog) {
  if (!/^\/p\/[\w-]+\/$/.test(url)) throw Error("Invalid product route");
  // Packed pages are served solely from the compressed entry.
  if (entries[url]) {
    packs.add(entries[url][0]);
    continue;
  }
  const file = "." + url + "index.html";
  const html = readFileSync(file, "utf8");
  const fixed = update(html, url);
  if (fixed !== html) {
    writeFileSync(file, fixed);
    changed++;
  }
}

// Preserve every unrelated compressed page and image byte-for-byte.
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
// Keep the same per-file budget as pack_catalog.py. If a compressed page
// grows past the remaining headroom, keep the media in its original pack
// and put the page in a shared overflow pack.
const maxPackBytes = 4_000_000;
let nextPack = Math.max(...Object.values(entries).map(row => row[0])) + 1;
let overflow = [], overflowSize = 0;
function flushOverflow() {
  if (!overflowSize) return;
  writeFileSync("assets/catalog-packs/catalog-" + nextPack + ".bin", Buffer.concat(overflow));
  nextPack++;
  overflow = [];
  overflowSize = 0;
}
let bundled = 0;
for (const number of packs) {
  const path = "assets/catalog-packs/catalog-" + number + ".bin";
  const original = readFileSync(path);
  const parts = [];
  let projected = original.length;
  let offset = 0;
  const rows = Object.entries(entries).filter(([, row]) => row[0] === number)
    .sort((a, b) => a[1][1] - b[1][1]);
  for (const [url, row] of rows) {
    let bytes = original.subarray(row[1], row[1] + row[2]);
    if (url.startsWith("/p/")) {
      const raw = gunzipSync(bytes);
      if (digest(raw) !== row[4]) throw Error("Bundle integrity: " + url);
      const html = raw.toString("utf8");
      const fixed = update(html, url);
      if (fixed !== html) {
        bytes = gzipSync(fixed, {level: 6});
        row[3] = Buffer.byteLength(fixed);
        row[4] = digest(fixed);
        bundled++;
        if (bytes.length > maxPackBytes) throw Error("Oversized product: " + url);
        if (projected + bytes.length - row[2] > maxPackBytes) {
          if (overflowSize + bytes.length > maxPackBytes) flushOverflow();
          projected -= row[2];
          row[0] = nextPack;
          row[1] = overflowSize;
          row[2] = bytes.length;
          overflow.push(bytes);
          overflowSize += bytes.length;
          continue;
        }
        projected += bytes.length - row[2];
      }
    }
    row[1] = offset;
    row[2] = bytes.length;
    parts.push(bytes);
    offset += bytes.length;
  }
  const output = Buffer.concat(parts);
  if (!output.equals(original)) writeFileSync(path, output);
}
flushOverflow();
if (bundled) writeFileSync("src/catalog-bundle-index.mjs", "export default " + JSON.stringify(entries) + ";\n");
console.log("Static product pages optimized:", changed, "pages,", bundled, "packed copies");

// Recreate the lookup on each deployment so withdrawn and replaced files drop out.
const targets = thumbnailTargets(catalog, entries);
writeFileSync("src/legacy-thumbnail-targets.mjs", "export default " + JSON.stringify(targets) + ";\n");
console.log("Legacy image redirects:", Object.values(targets).reduce((n, [sizes]) => n + sizes.length, 0));
