#!/usr/bin/env python3
"""Guard the production waiter's sitemap fetch against the old 200 KB truncation."""
from io import BytesIO
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import wait_for_production_deploy as waiter


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200):
        self._body = BytesIO(body)
        self.status = status

    def read(self, size: int = -1) -> bytes:
        return self._body.read(size)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_sitemap_limit_covers_current_checkout():
    sitemap = (ROOT / "sitemap.xml").read_bytes()
    assert len(sitemap) > waiter.HTML_FETCH_LIMIT, "sitemap should exceed the HTML probe cap"
    assert len(sitemap) < waiter.SITEMAP_FETCH_LIMIT, "raise SITEMAP_FETCH_LIMIT before the sitemap exceeds 20 MB"
    assert waiter.fetch_limit_for(waiter.HOST + "/sitemap.xml") == waiter.SITEMAP_FETCH_LIMIT
    assert waiter.fetch_limit_for(waiter.HOST + "/") == waiter.HTML_FETCH_LIMIT


def test_fetch_reads_full_sitemap_and_keeps_html_cap():
    marker = b"https://www.digitalracer.store/shop/pubg-mobile-accounts/late-probe/"
    sitemap_body = (b"<urlset>" + (b"x" * (waiter.HTML_FETCH_LIMIT + 50)) + marker + b"</urlset>")
    html_body = b"<html>" + (b"y" * (waiter.HTML_FETCH_LIMIT + 50)) + b"</html>"

    def fake_urlopen(request, timeout=0):
        url = request.full_url if hasattr(request, "full_url") else request.get_full_url()
        return FakeResponse(sitemap_body if url.endswith("/sitemap.xml") else html_body)

    with patch.object(waiter, "urlopen", fake_urlopen):
        status, body = waiter.fetch(waiter.HOST + "/sitemap.xml")
        assert status == 200
        assert marker.decode() in body, "sitemap fetch truncated before newer URLs"
        assert len(body) == len(sitemap_body)

        status, html = waiter.fetch(waiter.HOST + "/shop/pubg-mobile-accounts/")
        assert status == 200
        assert len(html) == waiter.HTML_FETCH_LIMIT


def main():
    test_sitemap_limit_covers_current_checkout()
    test_fetch_reads_full_sitemap_and_keeps_html_cap()
    print("Passed: production waiter reads the full sitemap and keeps the HTML fetch cap.")


if __name__ == "__main__":
    main()
