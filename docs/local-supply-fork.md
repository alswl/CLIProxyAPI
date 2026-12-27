# Static-supply fork

The active backend baseline is upstream stable **v8.1.32**, commit
`bdfbde680ea9ab11d8d8565cf4dc451234caea05`, including the embedded
`gpt-6.3-astra` catalog entries. The embedded panel remains stable
**v1.29.2**, commit `3866a16878b04c19627ef0db06a33f5cd79878cf`.
Stable backend and panel releases require at least 168 hours (7 days) since actual GitHub published_at, compared as UTC instants. The historical default
branch name `local-supply-v8.1.38` does not identify the active source baseline;
use `supply.lock.json` and the image's full commit/digest instead. This fork does
not follow upstream main.

## Adoption and security fixes

`release-policy.json` and `tools/check_release_policy.py` enforce at least 168 elapsed hours (7 days) for published stable backend/panel tags, at the exact UTC instant. Urgent
credential/security fixes are reviewed minimal upstream commits on that baseline,
not a waiver for an entire new release. The backend already includes the atomic
credential writer and its long-filename fix. The fork retains its config
plaintext-copy/archive protections and narrowly selected dependency security
updates. See [the baseline and validation record](aged-baseline.md).
The earlier v8.1.38/v1.29.9 selection and its blocked release are historical.

## Static resources and runtime boundary

The three model catalogs and fixed panel are committed and compiled with go:embed.
Services use embedded catalogs by default; explicit absolute local catalog files
remain supported, while URL sources fail configuration load, write and reload.
The panel route reads only the embedded asset, without a first-access download,
writable override or fallback supplier. Required MIT notices are retained in HTML
and binary distributions. Missing panel settings default to disabled; enabling it
still exposes privileged browser code and management capabilities.

Startup does not start Grok/npm or Antigravity manifest jobs. Client versions use
compiled-in fallbacks. OAuth SSH hints make no public-IP requests. Home control
plane, remote configuration/token stores and dynamic plugins are rejected.
Authenticated version/store routes return 410. Normal upstream requests and OAuth
exchange/refresh remain supported, so this is not an outbound network sandbox.

Use a dedicated user, a pre-created 0700 authentication directory, umask 0077,
loopback-only exposure, nonempty client keys, and disabled management/pprof/discovery.
Keep the existing reverse-proxy architecture and outbound restrictions. OAuth data
remains plaintext to the credential-holding process; no storage encryption or
complete malicious-code audit is claimed. No production deployment is changed.

## Locked build and manual publication

`supply.lock.json` locks committed resources, licenses, Go module files and the
production Dockerfile. Go 1.26.12 compiler archives have exact size/hash/HTTPS-host
checks. Modules are checksum locked, not fully vendored. Direct Actions use fixed
SHAs and the production Distroless base uses a fixed image index digest.

```sh
python3 tools/build_inputs.py --check
python3 tools/check_release_policy.py
python3 tools/build_inputs.py --toolchain go-linux-amd64 --output-dir /tmp/cliproxy-build-inputs
```

The release workflow is manual only; `publish_image` is opt-in. It packages the
same-run binaries as amd64/arm64 images, publishes a full-commit GHCR index and
attests its provenance. It does not use the inherited mutable Dockerfile or include
synthetic fixtures/real credentials. Follow [the publication procedure](manual-image-release.zh-CN.md)
and [the maintenance Skill](../.agents/skills/maintain-trusted-supply/SKILL.md).
