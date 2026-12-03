"""Bundle selected public catalog pages and images under the static asset count limit."""
import gzip
import hashlib
import json
from pathlib import Path

PACK_DIR = "assets/catalog-packs"
MAX_PACK_BYTES = 20_000_000
START = "# Catalog pages and images served from bundled assets"


def build_catalog_packs(root, products, feature_routes, check_only, changed):
    root = Path(root)
    entries = {}
    pack = bytearray()
    pack_number = 0
    previous = {p.name for p in (root / PACK_DIR).glob("catalog-*.bin")}
    active = set()

    def flush():
        nonlocal pack_number
        if not pack:
            return
        name = f"catalog-{pack_number}.bin"
        path = root / PACK_DIR / name
        active.add(name)
        if not path.is_file() or path.read_bytes() != pack:
            changed.append(f"{PACK_DIR}/{name}")
            if not check_only:
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(pack)
        pack.clear()
        pack_number += 1

    def add(url, filename, compress):
        if url in entries:
            return
        raw = (root / filename).read_bytes()
        data = gzip.compress(raw, compresslevel=6, mtime=0) if compress else raw
        if pack and len(pack) + len(data) > MAX_PACK_BYTES:
            flush()
        entries[url] = [pack_number, len(pack), len(data), len(raw), hashlib.sha256(raw).hexdigest()]
        pack.extend(data)

    ignored = set()
    for product in products:
        if product["raw"].get("asset_bundle") is not True:
            continue
        route = product["url"]
        page = route.strip("/") + "/index.html"
        photo = product["raw"]["thumbnail"]
        add(route, page, True)
        add(photo, photo.lstrip("/"), False)
        ignored.update(("/" + page, photo))
        for image in product["raw"].get("gallery", []):
            if image.startswith("/images/uploads/catalog-bundle-pubg-mobile-verified-"):
                add(image, image.lstrip("/"), False)
                ignored.add(image)
    for route in feature_routes:
        if "/page/" not in route:
            continue
        page = route.strip("/") + "/index.html"
        add(route, page, True)
        ignored.add("/" + page)
    flush()

    for name in sorted(previous - active):
        changed.append(f"{PACK_DIR}/{name}")
        if not check_only:
            (root / PACK_DIR / name).unlink()
    module = "export default " + json.dumps(entries, ensure_ascii=True, separators=(",", ":")) + ";\n"
    if (root / "src/catalog-bundle-index.mjs").is_file() is False or (root / "src/catalog-bundle-index.mjs").read_text(encoding="utf8") != module:
        changed.append("src/catalog-bundle-index.mjs")
        if not check_only:
            (root / "src/catalog-bundle-index.mjs").write_text(module, encoding="utf8", newline="\n")
    ignore = root / ".assetsignore"
    before = ignore.read_text(encoding="utf8").split(START, 1)[0].rstrip()
    content = before + "\n\n" + START + "\n" + "\n".join(sorted(ignored)) + "\n"
    if ignore.read_text(encoding="utf8") != content:
        changed.append(".assetsignore")
        if not check_only:
            ignore.write_text(content, encoding="utf8", newline="\n")
