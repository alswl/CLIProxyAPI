"""Offline tests of the fork-authored downloader, using synthetic bytes only."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest

import build_inputs as supply


class Response(io.BytesIO):
    status = 200

    def geturl(self):
        return "https://assets.example.test/fixed/data"


class LockedSupplyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.payload = b"synthetic reviewed asset\n"
        self.entry = {"file": "catalogs/models.json", "url": "https://assets.example.test/fixed/data",
                      "allowed_hosts": ["assets.example.test"], "size": len(self.payload),
                      "sha256": hashlib.sha256(self.payload).hexdigest()}

    def fetch(self, payload):
        return supply.fetch(self.entry, self.root, lambda *args, **kwargs: Response(payload))

    def test_matching_content_and_cache(self):
        result = self.fetch(self.payload)
        self.assertEqual(result.read_bytes(), self.payload)
        self.assertEqual(result.stat().st_mode & 0o777, 0o600)
        def forbidden(*args, **kwargs):
            self.fail("valid cache must not perform network requests")
        self.assertEqual(supply.fetch(self.entry, self.root, forbidden), result)

    def test_mismatch_preserves_existing_file_and_cleans_temporary(self):
        target = self.root / self.entry["file"]
        target.parent.mkdir()
        target.write_bytes(b"previous local asset")
        with self.assertRaises(ValueError):
            self.fetch(b"x" * len(self.payload))
        self.assertEqual(target.read_bytes(), b"previous local asset")
        self.assertEqual(list(target.parent.glob(".locked-*")), [])

    def test_oversize_and_truncation_are_rejected(self):
        for payload in (self.payload + b"x", self.payload[:-1]):
            with self.subTest(length=len(payload)), self.assertRaises(ValueError):
                self.fetch(payload)
        self.assertFalse((self.root / self.entry["file"]).exists())

    def test_unsafe_paths_and_symlinks_are_rejected(self):
        for filename in ("../escape", "/absolute", "a/../../escape", "a\\escape"):
            entry = dict(self.entry, file=filename)
            with self.subTest(file=filename), self.assertRaises(ValueError):
                supply.fetch(entry, self.root)
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / "catalogs").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.fetch(self.payload)

    def test_redirect_policy_rejects_downgrade_and_other_hosts(self):
        for url in ("http://assets.example.test/data", "https://other.example.test/data",
                    "https://user@assets.example.test/data", "https://assets.example.test:444/data"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                supply.validate_url(url, self.entry["allowed_hosts"])

    def test_committed_input_drift_is_rejected(self):
        filename = "go.sum"
        (self.root / filename).write_bytes(self.payload)
        data = {"build_assets": {}, "committed_files": {filename: self.entry}}
        supply.check_committed(data, self.root)
        (self.root / filename).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            supply.check_committed(data, self.root)

    def test_static_resource_requires_a_committed_content_lock(self):
        data = {"resources": {"panel": {"path": "static/management.html"}},
                "committed_files": {}, "build_assets": {}}
        with self.assertRaises(ValueError):
            supply.check_committed(data, self.root)

    def test_final_response_host_and_status_are_checked(self):
        class WrongHost(Response):
            def geturl(self):
                return "https://other.example.test/data"
        class WrongStatus(Response):
            status = 206
        for response_type in (WrongHost, WrongStatus):
            with self.subTest(response=response_type), self.assertRaises(ValueError):
                supply.fetch(self.entry, self.root,
                             lambda *args, response_type=response_type, **kwargs: response_type(self.payload))
        self.assertFalse((self.root / self.entry["file"]).exists())

    def test_redirect_is_rejected_before_following_it(self):
        request = supply.Request(self.entry["url"])
        redirects = supply.LockedRedirects(self.entry["allowed_hosts"])
        with self.assertRaises(ValueError):
            redirects.redirect_request(request, None, 302, "Found", {}, "https://other.example.test/data")


if __name__ == "__main__":
    unittest.main()
