#!/usr/bin/env python3
"""Enforce 168-hour stable release age, with optional live GitHub verification."""
from datetime import datetime, timedelta, timezone
import argparse
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("release timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


MINIMUM_AGE = timedelta(hours=168)


def github_metadata(path):
    request = Request("https://api.github.com/repos/" + path,
                      headers={"Accept": "application/vnd.github+json",
                               "User-Agent": "CLIProxyAPI-release-policy"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def verify_github_release(record, now, lookup=github_metadata):
    repository, tag = record["repository"], record["tag"]
    release = lookup(repository + "/releases/tags/" + tag)
    if (release["tag_name"] != tag
            or timestamp(release["published_at"]) != timestamp(record["published_at"])
            or release["draft"] is not False or release["prerelease"] is not False):
        raise ValueError("locked release differs from GitHub publication metadata")
    obj = lookup(repository + "/git/ref/tags/" + tag)["object"]
    for _ in range(8):
        if obj["type"] != "tag":
            break
        obj = lookup(repository + "/git/tags/" + obj["sha"])["object"]
    if obj["type"] != "commit" or obj["sha"] != record["commit"]:
        raise ValueError("locked release differs from GitHub tag commit")
    validate_release(dict(record, published_at=release["published_at"]), now)


def validate_release(record, now):
    if record.get("draft") is not False or record.get("prerelease") is not False:
        raise ValueError("only published, non-prerelease tags are allowed")
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", record["tag"]):
        raise ValueError("a stable version tag is required")
    if not re.fullmatch(r"[0-9a-f]{40}", record["commit"]):
        raise ValueError("a complete fixed commit is required")
    eligible = timestamp(record["published_at"]) + MINIMUM_AGE
    if now < eligible:
        raise ValueError(f"{record['tag']} is quarantined until {eligible.isoformat()}")


def check_selection(policy, lock, now):
    if policy["minimum_age"] != "168-hours":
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-github", action="store_true",
                        help="also verify actual published_at, stable flags and fixed tag commit on GitHub")
    args = parser.parse_args()
    policy = json.loads((ROOT / "release-policy.json").read_text())
    lock = json.loads((ROOT / "supply.lock.json").read_text())
    now = datetime.now(timezone.utc)
    check_selection(policy, lock, now)
    if args.verify_github:
        for record in lock["project_releases"].values():
            verify_github_release(record, now)
    print("Selected project tags meet the 168-hour (7-day) release policy")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit("release policy blocked: " + str(error)) from error
