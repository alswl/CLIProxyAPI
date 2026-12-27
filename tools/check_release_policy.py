#!/usr/bin/env python3
"""Check the age of fixed project tags without querying remote release metadata."""
import calendar
from datetime import datetime, timezone
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("release timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


def add_calendar_month(value):
    year, month = value.year + value.month // 12, value.month % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def validate_release(record, now):
    if record.get("draft") is not False or record.get("prerelease") is not False:
        raise ValueError("only published, non-prerelease tags are allowed")
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", record["tag"]):
        raise ValueError("a stable version tag is required")
    if not re.fullmatch(r"[0-9a-f]{40}", record["commit"]):
        raise ValueError("a complete fixed commit is required")
    eligible = add_calendar_month(timestamp(record["published_at"]))
    if now < eligible:
        raise ValueError(f"{record['tag']} is quarantined until {eligible.isoformat()}")


def check_selection(policy, lock, now):
    if policy["minimum_age"] != "one-calendar-month":
        raise ValueError("unsupported release-age policy")
    for name, repository in policy["projects"].items():
        record = lock["project_releases"][name]
        if record["repository"] != repository:
            raise ValueError("project repository is outside the policy")
        validate_release(record, now)
    backend = lock["project_releases"]["backend"]
    if (backend["tag"], backend["commit"]) != (lock["baseline"]["tag"], lock["baseline"]["commit"]):
        raise ValueError("backend release metadata does not match the selected baseline")
    panel = lock["project_releases"]["panel"]
    if panel["commit"] != lock["resources"]["management-panel"]["source_commit"]:
        raise ValueError("panel release metadata does not match the embedded source")
    for patch in policy["security_cherry_picks"]:
        if (patch.get("security_only") is not True
                or not re.fullmatch(r"[0-9a-f]{40}", patch.get("upstream_commit", ""))
                or not patch.get("advisory_url", "").startswith("https://")
                or any(not patch.get(field) for field in ("upstream_repository", "reason", "validation", "reviewed_by"))):
            raise ValueError("security backports require a minimal reviewed fix and complete provenance")


def main():
    policy = json.loads((ROOT / "release-policy.json").read_text())
    lock = json.loads((ROOT / "supply.lock.json").read_text())
    check_selection(policy, lock, datetime.now(timezone.utc))
    print("Selected project tags meet the one-calendar-month release policy")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit("release policy blocked: " + str(error)) from error
