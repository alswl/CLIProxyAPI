#!/usr/bin/env python3
"""Derive fork release metadata and fail closed before reusing a GHCR tag."""
import argparse
import base64
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
ACCEPT = ", ".join(("application/vnd.oci.image.index.v1+json",
                    "application/vnd.docker.distribution.manifest.list.v2+json",
                    "application/vnd.oci.image.manifest.v1+json",
                    "application/vnd.docker.distribution.manifest.v2+json"))


def release_metadata(lock, revision):
    if not re.fullmatch(r"[1-9][0-9]{0,8}", revision):
        raise ValueError("fork_revision must be a positive integer without leading zeros")
    backend = lock["baseline"]["tag"]
    panel = lock["project_releases"]["panel"]["tag"]
    compiler = lock["build_assets"]["go-linux-amd64"]["version"]
    if not all(re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", v) for v in (backend, panel)):
        raise ValueError("backend and panel require stable version tags")
    if not re.fullmatch(r"go[0-9]+\.[0-9]+\.[0-9]+", compiler):
        raise ValueError("compiler requires a fixed release version")
    return {"version": backend[1:] + "-alswl." + revision,
            "backend": backend, "panel": panel, "compiler": compiler}


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("registry checks do not follow redirects")


def assert_unused_tag(image, tag, token="", actor="", open_url=None):
    if not re.fullmatch(r"ghcr\.io/[a-z0-9]+(?:[._-][a-z0-9]+)*/[a-z0-9]+(?:[._-][a-z0-9]+)*", image):
        raise ValueError("expected a canonical GHCR owner/repository image")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-alswl\.[1-9][0-9]{0,8}", tag):
        raise ValueError("expected an exact fork release tag")
    open_url = open_url or build_opener(NoRedirects()).open
    repository = image.removeprefix("ghcr.io/")
    headers = {}
    if token:
        if not actor or ":" in actor or "\n" in actor:
            raise ValueError("registry authentication requires a valid actor")
        credentials = base64.b64encode((actor + ":" + token).encode()).decode()
        headers["Authorization"] = "Basic " + credentials
    url = "https://ghcr.io/token?service=ghcr.io&scope=repository:" + repository + ":pull"
    with open_url(Request(url, headers=headers), timeout=30) as response:
        if response.status != 200:
            raise ValueError("registry token request did not return HTTP 200")
        bearer = json.load(response).get("token")
    if not isinstance(bearer, str) or not bearer:
        raise ValueError("registry returned no bearer token")
    request = Request("https://ghcr.io/v2/" + repository + "/manifests/" + tag,
                      headers={"Authorization": "Bearer " + bearer, "Accept": ACCEPT}, method="HEAD")
    try:
        with open_url(request, timeout=30) as response:
            if response.status != 200:
                raise ValueError("unexpected registry manifest status; refusing publication")
    except HTTPError as error:
        code = error.code
        error.close()
        if code == 404:
            return
        raise ValueError("registry lookup failed with HTTP " + str(code) + "; refusing publication") from None
    raise ValueError("release tag already exists; choose the next fork_revision")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    metadata = commands.add_parser("metadata")
    metadata.add_argument("--fork-revision", required=True)
    metadata.add_argument("--output", type=Path, required=True)
    check = commands.add_parser("check-unused")
    check.add_argument("--image", required=True)
    check.add_argument("--tag", required=True)
    args = parser.parse_args()
    if args.command == "metadata":
        values = release_metadata(json.loads((ROOT / "supply.lock.json").read_text()), args.fork_revision)
        with args.output.open("a") as output:
            output.write("".join(key + "=" + value + "\n" for key, value in values.items()))
    else:
        assert_unused_tag(args.image, args.tag, os.environ.get("GHCR_TOKEN", ""), os.environ.get("GHCR_USER", ""))
        print("Release tag is absent; publication may proceed")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, URLError) as error:
        raise SystemExit("image release blocked: " + str(error)) from None
