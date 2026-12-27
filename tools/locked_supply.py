#!/usr/bin/env python3
"""Fetch explicitly selected, hash-locked assets; never execute downloaded content."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "supply.lock.json"


def validate_url(url, hosts):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in hosts
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443) or parsed.fragment):
        raise ValueError("download URL is outside the locked HTTPS hosts")


class LockedRedirects(HTTPRedirectHandler):
    def __init__(self, hosts):
        super().__init__()
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl, self.hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def validate_entry(entry):
    if not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
        raise ValueError("asset must have a complete SHA256")
    if type(entry["size"]) is not int or entry["size"] <= 0:
        raise ValueError("asset must have a positive exact size")
    name = PurePosixPath(entry["file"])
    if name.is_absolute() or not name.parts or any(p in ("..", ".") for p in name.parts) or "\\" in entry["file"]:
        raise ValueError("asset file must be a safe relative path")
    hosts = entry["allowed_hosts"]
    if not isinstance(hosts, list) or not hosts or any(not isinstance(h, str) for h in hosts):
        raise ValueError("asset must have locked download hosts")
    validate_url(entry["url"], hosts)


def load_lock():
    data = json.loads(LOCK.read_text())
    if data.get("schema_version") != 1:
        raise ValueError("unsupported supply lock schema")
    for entry in data["assets"].values():
        validate_entry(entry)
    return data


def matches(path, entry):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != entry["size"]:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(128 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == entry["sha256"]


def check_committed(data, root=ROOT):
    for filename, expected in data["committed_files"].items():
        path = (root / filename).resolve()
        if not path.is_relative_to(root.resolve()) or not matches(path, expected):
            raise ValueError("committed input differs from supply lock: " + filename)
    for entry in data["assets"].values():
        if "embedded_file" in entry:
            embedded = (root / entry["embedded_file"]).resolve()
            if not embedded.is_relative_to(root.resolve()) or not matches(embedded, entry):
                raise ValueError("embedded catalog differs from locked download")


def fetch(entry, output_dir, open_url=None):
    validate_entry(entry)
    root = Path(output_dir).resolve()
    destination = root / entry["file"]
    # Reject existing symlinks before making any directory or file changes.
    cursor = destination
    while cursor != root:
        if cursor.is_symlink():
            raise ValueError("asset destination must not contain symlinks")
        cursor = cursor.parent
    if not destination.resolve().is_relative_to(root):
        raise ValueError("asset destination escapes output directory")
    if matches(destination, entry):
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    opener = build_opener(LockedRedirects(entry["allowed_hosts"]))
    request = Request(entry["url"], headers={"User-Agent": "CLIProxyAPI-locked-supply/1"})
    open_url = open_url or opener.open
    temporary = None
    try:
        with open_url(request, timeout=30) as response:
            validate_url(response.geturl(), entry["allowed_hosts"])
            if response.status != 200:
                raise ValueError("locked download requires HTTP 200")
            with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".locked-", delete=False) as stream:
                temporary = Path(stream.name)
                digest, size = hashlib.sha256(), 0
                while True:
                    chunk = response.read(128 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > entry["size"]:
                        raise ValueError("download exceeds locked size")
                    digest.update(chunk)
                    stream.write(chunk)
                if size != entry["size"] or digest.hexdigest() != entry["sha256"]:
                    raise ValueError("download does not match locked size/SHA256")
                stream.flush()
                os.fsync(stream.fileno())
        os.replace(temporary, destination)
        temporary = None
        return destination
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check committed inputs without network access")
    parser.add_argument("--asset", action="append", default=[], help="exact asset ID from supply.lock.json")
    parser.add_argument("--output-dir", type=Path, help="operator-selected staging directory")
    args = parser.parse_args()
    data = load_lock()
    if not args.check and not args.asset:
        parser.error("select --check and/or explicit --asset IDs; nothing is downloaded by default")
    if args.asset and args.output_dir is None:
        parser.error("downloads require --output-dir")
    # Validate all requested IDs before performing any downloads.
    if any(name not in data["assets"] for name in args.asset):
        parser.error("unknown locked asset ID")
    check_committed(data)
    if args.check:
        print("Committed supply inputs match the lock")
    for name in args.asset:
        print(fetch(data["assets"][name], args.output_dir))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit("locked supply failed: " + str(error)) from error
