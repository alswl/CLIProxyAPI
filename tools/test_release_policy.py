from datetime import datetime, timezone
import unittest

import check_release_policy as policy


class ReleasePolicyTests(unittest.TestCase):
    def release(self, published="2026-11-26T17:02:37Z"):
        return {"tag": "v8.1.7", "commit": "a" * 40, "published_at": published,
                "draft": False, "prerelease": False}

    def test_exact_168_hour_boundary(self):
        record = self.release()
        with self.assertRaises(ValueError):
            policy.validate_release(record, policy.timestamp("2026-12-03T17:02:36.999999Z"))
        policy.validate_release(record, policy.timestamp("2026-12-03T17:02:37Z"))
        policy.validate_release(record, policy.timestamp("2026-12-03T17:02:37.000001Z"))

    def test_same_date_does_not_mean_same_instant(self):
        with self.assertRaises(ValueError):
            policy.validate_release(self.release("2026-12-20T14:57:22Z"),
                                    policy.timestamp("2026-12-27T07:32:11Z"))

    def test_month_end_leap_day_and_year_rollover(self):
        for start, expected in (("2025-01-31T12:00:00Z", "2025-02-07T12:00:00Z"),
                                ("2024-02-23T12:00:00Z", "2024-03-01T12:00:00Z"),
                                ("2026-12-27T12:00:00Z", "2027-01-03T12:00:00Z")):
            self.assertEqual(policy.timestamp(start) + policy.MINIMUM_AGE, policy.timestamp(expected))

    def test_offsets_compare_as_utc_instants(self):
        record = self.release("2026-12-19T23:34:44+03:00")
        with self.assertRaises(ValueError):
            policy.validate_release(record, policy.timestamp("2026-12-26T20:34:43Z"))
        policy.validate_release(record, policy.timestamp("2026-12-27T04:34:44+08:00"))

    def test_future_publication_is_quarantined(self):
        with self.assertRaises(ValueError):
            policy.validate_release(self.release("2027-01-01T00:00:00Z"),
                                    policy.timestamp("2026-12-27T00:00:00Z"))

    def test_release_flags_and_complete_commit(self):
        for field, value in (("draft", True), ("prerelease", True),
                             ("tag", "v8.1.7-rc1"), ("commit", "abc123")):
            record = dict(self.release(), **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                policy.validate_release(record, policy.timestamp("2026-12-27T07:32:11Z"))

    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            policy.timestamp("2026-11-26T17:02:37")

    def test_live_publication_metadata_and_commit_are_bound(self):
        record = dict(self.release(), repository="backend/repo")
        release = dict(record, tag_name=record["tag"])
        obj = {"object": {"type": "commit", "sha": record["commit"]}}
        def lookup(path):
            return release if "/releases/" in path else obj
        now = policy.timestamp("2026-12-27T07:32:11Z")
        policy.verify_github_release(record, now, lookup)
        for field, value in (("published_at", "2026-11-27T17:02:37Z"),
                             ("draft", True), ("prerelease", True), ("tag_name", "v8.1.8")):
            original = release[field]
            release[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                policy.verify_github_release(record, now, lookup)
            release[field] = original
        obj["object"]["sha"] = "b" * 40
        with self.assertRaises(ValueError):
            policy.verify_github_release(record, now, lookup)

    def test_live_annotated_tag_resolves_to_fixed_commit(self):
        record = dict(self.release(), repository="backend/repo")
        release = dict(record, tag_name=record["tag"])
        def lookup(path):
            if "/releases/" in path:
                return release
            return {"object": {"type": "tag", "sha": "b" * 40}} if "/git/ref/" in path else {
                "object": {"type": "commit", "sha": record["commit"]}}
        policy.verify_github_release(record, policy.timestamp("2026-12-27T07:32:11Z"), lookup)

    def selection(self):
        backend = dict(self.release(), repository="backend/repo")
        panel = dict(self.release(), repository="panel/repo", commit="b" * 40)
        settings = {"minimum_age": "168-hours", "projects": {
            "backend": "backend/repo", "panel": "panel/repo"}, "security_cherry_picks": []}
        lock = {"project_releases": {"backend": backend, "panel": panel},
                "baseline": {"tag": backend["tag"], "commit": backend["commit"]},
                "resources": {"management-panel": {"source_commit": panel["commit"]}}}
        return settings, lock

    def test_security_exception_does_not_admit_a_young_whole_release(self):
        settings, lock = self.selection()
        settings["security_cherry_picks"] = [{"security_only": True, "upstream_commit": "c" * 40,
            "advisory_url": "https://example.test/advisory", "upstream_repository": "backend/repo",
            "reason": "synthetic fix", "validation": "synthetic regression", "reviewed_by": "test-reviewer"}]
        now = policy.timestamp("2026-12-27T07:32:11Z")
        policy.check_selection(settings, lock, now)
        lock["project_releases"]["backend"]["published_at"] = "2026-12-25T12:49:10Z"
        with self.assertRaises(ValueError):
            policy.check_selection(settings, lock, now)

    def test_metadata_binding_and_feature_backport_are_rejected(self):
        settings, lock = self.selection()
        now = policy.timestamp("2026-12-27T07:32:11Z")
        lock["baseline"]["commit"] = "d" * 40
        with self.assertRaises(ValueError):
            policy.check_selection(settings, lock, now)
        settings, lock = self.selection()
        settings["security_cherry_picks"] = [{"security_only": False}]
        with self.assertRaises(ValueError):
            policy.check_selection(settings, lock, now)


if __name__ == "__main__":
    unittest.main()
