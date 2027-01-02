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
    assert waiter.fetch_limit_for(waiter.HOST + "/sitemap-ar.xml") == waiter.SITEMAP_FETCH_LIMIT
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


def test_localized_release_does_not_pass_before_sitemap_is_live():
    host = waiter.HOST
    main = host + "/sitemap.xml"
    arabic = host + "/sitemap-ar.xml"
    route = host + "/ar/shop/pubg-mobile-car-cards/"
    def xml(url):
        return "<urlset><url><loc>" + url + "</loc></url></urlset>"
    responses = {
        main: (200, xml(host + "/")),
        host + "/": (200, "home"),
        host + "/robots.txt": (200, "Sitemap: " + main),
        arabic: (404, ""),
        route: (404, ""),
    }
    with patch.object(waiter, "fetch", lambda url: responses[url]):
        assert waiter.production_ready({host + "/"}, [host + "/"])[0]
        assert not waiter.production_ready({host + "/"}, [host + "/"], {arabic: {route}})[0]
        responses[host + "/robots.txt"] = (200, "Sitemap: " + main + "\nSitemap: " + arabic)
        assert not waiter.production_ready({host + "/"}, [host + "/"], {arabic: {route}})[0]
        responses[arabic] = (200, xml(route))
        assert not waiter.production_ready({host + "/"}, [host + "/"], {arabic: {route}})[0]
        responses[route] = (200, "Arabic")
        assert waiter.production_ready({host + "/"}, [host + "/"], {arabic: {route}})[0]


def test_same_size_stale_main_sitemap_is_not_a_deployment():
    host = waiter.HOST
    expected = {host + "/", host + "/p/new-product/"}
    def response(url):
        if url == host + "/sitemap.xml":
            return 200, "<urlset><url><loc>" + host + "/</loc></url><url><loc>" + host + "/p/stale-product/</loc></url></urlset>"
        return 200, "home"
    with patch.object(waiter, "fetch", response):
        ready, message = waiter.production_ready(expected, [host + "/"])
        assert not ready and "new-product" in message


def main():
    test_sitemap_limit_covers_current_checkout()
    test_fetch_reads_full_sitemap_and_keeps_html_cap()
    test_localized_release_does_not_pass_before_sitemap_is_live()
    test_same_size_stale_main_sitemap_is_not_a_deployment()
    print("Passed: full sitemap fetch, HTML cap, exact main sitemap membership and localized deployment gate.")


if __name__ == "__main__":
    main()
