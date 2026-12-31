"""Keep storefront image URLs on the canonical catalog files.

Cloudflare Workers Free allows 20,000 static asset files. Extra 480px and 960px
copies would push the catalog over that limit, so cards and product pages use
the original inventory image. This script never changes those originals.
"""
import json
import shutil
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
inventory = json.loads((ROOT / "inventory.json").read_text(encoding="utf-8"))
items = inventory if isinstance(inventory, list) else inventory["items"]
mapping = {}
for item in items:
    raw = item.get("thumbnail") or item.get("image")
    if not raw or str(raw).startswith("https://"):
        continue
    url = "/" + str(raw).lstrip("/")
    source = (ROOT / unquote(url.lstrip("/"))).resolve()
    if not source.is_relative_to(ROOT) or not source.is_file():
        raise ValueError(f"Invalid thumbnail path: {raw}")
    mapping[url] = {"480": url, "960": url}

assets = ROOT / "assets"
assets.mkdir(exist_ok=True)
text = json.dumps(mapping, ensure_ascii=False, separators=(",", ":"))
(assets / "image-map.json").write_text(text + "\n", encoding="utf-8")
# displayImage() already falls back to the canonical source. Ship only
# real derivatives to browsers, keeping the full map for build-time consumers.
overrides = {url: sizes for url, sizes in mapping.items() if any(src != url for src in sizes.values())}
(assets / "image-map.js").write_text("window.DR_IMAGES = " + json.dumps(
    overrides, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

optimized = ROOT / "images" / "optimized"
removed = 0
if optimized.is_dir():
    removed = sum(1 for path in optimized.rglob("*") if path.is_file())
    shutil.rmtree(optimized)
print(f"{len(mapping)} thumbnails mapped to canonical images; removed {removed} optimized copies.")
