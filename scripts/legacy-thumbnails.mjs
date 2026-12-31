// The last pre-migration assets/image-map.json (6b620bf84e27) recorded which
// 480/960 WebP variants were actually used. Their names included the first 20
// hex characters of the original upload's SHA-256. Keep only that allowlist.
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

const historical = JSON.parse(readFileSync(new URL("./legacy-thumbnail-sizes.json", import.meta.url), "utf8"));

export function thumbnailTargets(catalog, packed) {
  const targets = {};
  const seen = new Set();
  for (const {thumbnail} of catalog) {
    if (!thumbnail || seen.has(thumbnail)) continue;
    seen.add(thumbnail);
    const file = decodeURIComponent(thumbnail);
    if (!/^\/images\/uploads\/[-a-zA-Z0-9_ .()…]+\.(?:webp|png|jpe?g|avif)$/i.test(file)) continue;
    const digest = packed[file]?.[4] ??
      createHash("sha256").update(readFileSync(new URL(".." + file, import.meta.url))).digest("hex");
    const key = digest.slice(0, 20);
    if (historical[key] && !targets[key]) targets[key] = [historical[key], encodeURI(file)];
  }
  return targets;
}
