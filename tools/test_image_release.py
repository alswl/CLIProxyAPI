import io
import unittest
from urllib.error import HTTPError, URLError

import image_release as release


class Response(io.BytesIO):
    def __init__(self, body=b"{}", status=200):
        super().__init__(body)
        self.status = status


class ImageReleaseTests(unittest.TestCase):
    def test_metadata_uses_selected_sources(self):
        lock = {"baseline": {"tag": "v8.1.7"}, "project_releases": {"panel": {"tag": "v1.29.2"}},
                "build_assets": {"go-linux-amd64": {"version": "go1.26.12"}}}
        self.assertEqual(release.release_metadata(lock, "1"),
                         {"version": "8.1.7-alswl.1", "backend": "v8.1.7", "panel": "v1.29.2", "compiler": "go1.26.12"})
        for revision in ("0", "01", "-1", "1\nversion=evil", "$(echo bad)", "latest"):
            with self.subTest(revision=revision), self.assertRaises(ValueError):
                release.release_metadata(lock, revision)

    def lookup(self, status):
        requests = []
        def open_url(request, **kwargs):
            requests.append(request)
            if len(requests) == 1:
                return Response(b'{"token":"synthetic-bearer"}')
            if status != 200:
                raise HTTPError(request.full_url, status, "synthetic", {}, None)
            return Response()
        return requests, open_url

    def test_only_explicit_not_found_permits_creation(self):
        requests, opener = self.lookup(404)
        release.assert_unused_tag("ghcr.io/alswl/cliproxyapi", "8.1.7-alswl.1", "synthetic-token", "alswl", opener)
        self.assertEqual(requests[1].method, "HEAD")
        self.assertEqual(requests[1].get_header("Authorization"), "Bearer synthetic-bearer")
        self.assertIn("Basic ", requests[0].get_header("Authorization"))

    def test_existing_tag_is_rejected(self):
        _, opener = self.lookup(200)
        with self.assertRaisesRegex(ValueError, "already exists"):
            release.assert_unused_tag("ghcr.io/alswl/cliproxyapi", "8.1.7-alswl.1", open_url=opener)

    def test_auth_rate_limit_and_server_errors_fail_closed(self):
        for status in (401, 403, 429, 500, 503):
            _, opener = self.lookup(status)
            with self.subTest(status=status), self.assertRaises(ValueError):
                release.assert_unused_tag("ghcr.io/alswl/cliproxyapi", "8.1.7-alswl.1", open_url=opener)

    def test_network_failure_is_not_absence(self):
        def broken(*args, **kwargs):
            raise URLError("synthetic network outage")
        with self.assertRaises(URLError):
            release.assert_unused_tag("ghcr.io/alswl/cliproxyapi", "8.1.7-alswl.1", open_url=broken)

    def test_missing_token_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "no bearer"):
            release.assert_unused_tag("ghcr.io/alswl/cliproxyapi", "8.1.7-alswl.1", open_url=lambda *a, **k: Response())

    def test_untrusted_registry_or_tag_is_rejected_before_requests(self):
        for image, tag in (("evil.example/a/b", "8.1.7-alswl.1"), ("ghcr.io/a/b", "latest"),
                           ("ghcr.io/a/b/../../c", "8.1.7-alswl.1")):
            with self.subTest(image=image, tag=tag), self.assertRaises(ValueError):
                release.assert_unused_tag(image, tag, open_url=lambda *a, **k: self.fail("unexpected request"))

    def test_redirects_are_rejected(self):
        with self.assertRaises(ValueError):
            release.NoRedirects().redirect_request(None, None, 302, "redirect", {}, "https://elsewhere.invalid/")


if __name__ == "__main__":
    unittest.main()
