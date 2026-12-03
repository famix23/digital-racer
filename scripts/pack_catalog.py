"""Bundle selected public catalog pages and images under the static asset count limit."""
import gzip
import hashlib
import json
import zlib
from pathlib import Path

PACK_DIR = "assets/catalog-packs"
MAX_PACK_BYTES = 4_000_000
START = "# Catalog pages and images served from bundled assets"

MODULE_PREFIX = "export default "


def read_published_index(path):
    try:
        source = path.read_text(encoding="utf-8").strip()
        if source.startswith(MODULE_PREFIX) and source.endswith(";"):
            value = json.loads(source[len(MODULE_PREFIX):-1])
            if isinstance(value, dict):
                return value
    except (OSError, ValueError):
        pass
    return {}


def previous_gzip_entry(entries, packs, url, raw):
    entry = entries.get(url)
    if (not isinstance(entry, list) or len(entry) != 5
            or any(type(value) is not int or value < 0 for value in entry[:4])):
        return None
    pack_number, offset, size, original_length, original_digest = entry
    pack = packs.get(f"catalog-{pack_number}.bin", b"")
    if not size or offset + size > len(pack):
        return None
    data = pack[offset:offset + size]
    try:
        decoded = gzip.decompress(data)
        if (len(decoded) == original_length
                and hashlib.sha256(decoded).hexdigest() == original_digest
                and decoded.replace(b"\r\n", b"\n") == raw):
            return data, original_length, original_digest
    except (OSError, EOFError, zlib.error):
        pass
    return None


def build_catalog_packs(root, products, feature_routes, check_only, changed):
    root = Path(root)
    entries = {}
    pack = bytearray()
    pack_number = 0
    index_path = root / "src/catalog-bundle-index.mjs"
    previous = {p.name: p.read_bytes() for p in (root / PACK_DIR).glob("catalog-*.bin")}
    previous_entries = read_published_index(index_path)
    active = set()

    def flush():
        nonlocal pack_number
        if not pack:
            return
        name = f"catalog-{pack_number}.bin"
        path = root / PACK_DIR / name
        active.add(name)
        if previous.get(name) != pack:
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
        if compress:
            raw = raw.replace(b"\r\n", b"\n")
        length = len(raw)
        digest = hashlib.sha256(raw).hexdigest()
        data = raw
        if compress:
            # Reuse verified pages across Git line-ending settings and zlib versions.
            current = previous_gzip_entry(previous_entries, previous, url, raw)
            if current is None:
                data = gzip.compress(raw, compresslevel=6, mtime=0)
            else:
                data, length, digest = current
        if pack and len(pack) + len(data) > MAX_PACK_BYTES:
            flush()
        entries[url] = [pack_number, len(pack), len(data), length, digest]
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

    for name in sorted(previous.keys() - active):
        changed.append(f"{PACK_DIR}/{name}")
        if not check_only:
            (root / PACK_DIR / name).unlink()
    module = MODULE_PREFIX + json.dumps(entries, ensure_ascii=True, separators=(",", ":")) + ";\n"
    if not index_path.is_file() or index_path.read_text(encoding="utf8") != module:
        changed.append("src/catalog-bundle-index.mjs")
        if not check_only:
            index_path.write_text(module, encoding="utf8", newline="\n")
    ignore = root / ".assetsignore"
    before = ignore.read_text(encoding="utf8").split(START, 1)[0].rstrip()
    content = before + "\n\n" + START + "\n" + "\n".join(sorted(ignored)) + "\n"
    if ignore.read_text(encoding="utf8") != content:
        changed.append(".assetsignore")
        if not check_only:
            ignore.write_text(content, encoding="utf8", newline="\n")
