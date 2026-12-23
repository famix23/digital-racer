// Bridge existing generated pages until the next full build_seo.py run.
// Matches truncate(title, 150) in build_seo.py. Count Unicode code points.
import { readFileSync, writeFileSync } from "node:fs";
import { gzipSync, gunzipSync } from "node:zlib";
import { createHash } from "node:crypto";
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
  return result;
}

const catalog = JSON.parse(readFileSync("assets/catalog-index.json", "utf8"));
const packs = new Set();
let changed = 0;
for (const {url, title} of catalog) {
  if (Array.from(title).length <= 150) continue;
  if (!/^\/p\/[\w-]+\/$/.test(url)) throw Error("Invalid product route");
  const file = "." + url + "index.html";
  const html = readFileSync(file, "utf8");
  const fixed = update(html, url);
  if (fixed !== html) {
    writeFileSync(file, fixed);
    changed++;
  }
  if (entries[url]) packs.add(entries[url][0]);
}

// Preserve every unrelated compressed page and image byte-for-byte.
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
let bundled = 0;
for (const number of packs) {
  const path = "assets/catalog-packs/catalog-" + number + ".bin";
  const original = readFileSync(path);
  const parts = [];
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
if (bundled) writeFileSync("src/catalog-bundle-index.mjs", "export default " + JSON.stringify(entries) + ";\n");
console.log("Merchant names updated:", changed, "pages,", bundled, "packed copies");
