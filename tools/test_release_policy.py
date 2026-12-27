from datetime import datetime, timezone
import unittest

import check_release_policy as policy


class ReleasePolicyTests(unittest.TestCase):
    def release(self, published="2026-11-26T17:02:37Z"):
        return {"tag": "v8.1.7", "commit": "a" * 40, "published_at": published,
                "draft": False, "prerelease": False}

    def test_exact_month_boundary(self):
        record = self.release()
        with self.assertRaises(ValueError):
            policy.validate_release(record, policy.timestamp("2026-12-26T17:02:36Z"))
        policy.validate_release(record, policy.timestamp("2026-12-26T17:02:37Z"))

    def test_same_date_does_not_mean_same_instant(self):
        with self.assertRaises(ValueError):
            policy.validate_release(self.release("2026-11-27T14:57:22Z"),
                                    policy.timestamp("2026-12-27T07:32:11Z"))

    def test_month_end_and_year_rollover(self):
        for start, expected in (("2025-01-31T12:00:00Z", "2025-02-28T12:00:00Z"),
                                ("2024-01-31T12:00:00Z", "2024-02-29T12:00:00Z"),
                                ("2026-12-27T12:00:00Z", "2027-01-27T12:00:00Z")):
            self.assertEqual(policy.add_calendar_month(policy.timestamp(start)), policy.timestamp(expected))

    def test_release_flags_and_complete_commit(self):
        for field, value in (("draft", True), ("prerelease", True),
                             ("tag", "v8.1.7-rc1"), ("commit", "abc123")):
            record = dict(self.release(), **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                policy.validate_release(record, policy.timestamp("2026-12-27T07:32:11Z"))

    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            policy.timestamp("2026-11-26T17:02:37")

    def selection(self):
        backend = dict(self.release(), repository="backend/repo")
        panel = dict(self.release(), repository="panel/repo", commit="b" * 40)
        settings = {"minimum_age": "one-calendar-month", "projects": {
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
