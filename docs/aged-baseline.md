# Aged baseline and retained security overlay

## Fixed sources and publication evidence

| Component | Stable tag / exact source commit | GitHub published_at (UTC) | Eligible UTC (168 hours) |
| --- | --- | --- | --- |
| Backend | [v8.1.32](https://github.com/router-for-me/CLIProxyAPI/releases/tag/v8.1.32) / `bdfbde680ea9ab11d8d8565cf4dc451234caea05` | 2026-12-19T20:34:44Z | 2026-12-26T20:34:44Z |
| Panel | [v1.29.2](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/releases/tag/v1.29.2) / `3866a16878b04c19627ef0db06a33f5cd79878cf` | 2026-11-24T10:58:35Z | 2026-12-01T10:58:35Z |

Both releases were checked against the GitHub API during execution on 2026-12-27:
neither is a draft or prerelease, and tag refs resolve to the recorded complete
commits. Age is exactly 168 elapsed hours from actual `published_at`, normalized
to UTC. Date-only comparisons, commit dates and tag names do not determine age.
Release CI repeats the live lookup before registry access and fails on metadata
or commit mismatch. Offline checks remain available for local development.

The actual v8.1.32 application tree and all three catalogs were adopted, rather
than relabelling the previous backend. All 3,345 upstream blobs were independently
verified against the fixed recursive Git tree before materialization. Interrupted
archive transfers were not treated as complete source evidence. Existing fork
overlays and Git ignore blobs were preserved; upstream Actions triggers were not
reintroduced. `supply.lock.json` records source commits and exact embedded bytes.

The embedded catalog contains `gpt-6.3-astra` for Codex Team, Plus and Pro. The
upstream `TestCodexConfigurationUpdateCapability` covers these entries and now
runs in the release workflow. This is local catalog evidence, not a claim that
every account is entitled to the model or that a real OAuth call was performed.

## Preserved security and supply boundaries

The selected upstream already contains the atomic credential writer originally
backported as `6021aba94ea110946747d88bebf0b2fc86c501bb`, plus a fixed temporary
filename that supports maximum-length target names. Same-directory temporary
files, restrictive permissions, sync/close, atomic rename and failure cleanup
remain covered by synthetic tests. No duplicate cherry-pick is claimed.

The candidate weakens the prior baseline's handling of plaintext management-key
copies in YAML aliases, comments and archived configuration sections. The fork
therefore retains its existing upload/save/archive protections and synthetic
regressions from `7dc4d47f3ca7c921f9895d2672ac36b30c922521`. New provider and KV
validation, exported credential-path APIs and raw-YAML reads remain available.
Ambiguous uploads that preserve plaintext copies continue to fail. This is a
reviewed retained overlay, not an age waiver for another upstream release.

Embedded-only defaults, rejection of remote catalogs/config/token stores and
Home, disabled dynamic plugins, default-off management panel, no first-access
panel download, static client versions and SSH hints without public-IP lookups
remain in place. Explicit absolute local catalog files remain supported.

Dependency security selections are retained: brotli 1.2.7, compress 1.20.2,
dtls/v3 3.1.14, x/net 0.64.0, x/crypto 0.60.0, transport/v5 5.0.0,
x/sync 0.25.0, x/sys 0.50.0 and x/text 0.44.0. The backend requires moego
0.1.0-alpha.6; module checksums are verified. The fixed release compiler remains
Go 1.26.12. The two public project GHSAs still identify 8.0.45 as their fix;
no attack reproduction or external running service scan was performed.

A fresh OSV query covered 162 resolved modules plus the release Go 1.26.12
stdlib. Its only version hit is `rsc.io/pdf` 0.1.1 / GO-2026-5781; that package
is absent from the actual CGO=0 Linux amd64 and arm64 server dependency lists.
This is scoped package-absence evidence, not an ecosystem-wide safety claim.

## Unchanged panel and build inputs

The v1.29.2 panel remains unchanged because no reviewed compatibility or age
requirement requires an update. It is opt-in, and its configurable API origin,
optional remembered management key and privileged configuration/export/relay
capabilities remain relevant boundaries. No browser JavaScript was executed.

Its original asset SHA256 is
`b1b2785807c91cfea418fb0ae36607405140c639deef993174d62ba6cd6bcd74`;
the embedded asset including the upstream MIT notice remains
`132670f94a2652e0d7b138a6421f79d00fcf2e0e253feb86ac3a1a968205d5f9`.
The production Dockerfile, pinned Distroless index, compiler archive hashes,
module integrity checks and fixed Action SHAs remain intact. Base-image upstream
cosign signatures and complete source-to-panel-bundle reproducibility remain
unverified, as previously documented.

## Validation and limits

The 28 offline Python tests pass, including 11 release-policy tests: the instant
before, at and after the 168-hour boundary, UTC offsets, month/year/leap-day
rollovers, future dates, publication flags, fixed commits and live metadata
mismatches. Committed-input checks and live GitHub policy verification pass.

Executed Go tests pass for misc, auth storage, Claude/Kimi/xAI/Vertex storage,
managementasset, config, internal/api and management handlers; scoped registry
Astra and SDK catalog/remote-supply tests also pass. The retained protections
include the previous config-load/upload/stream regression expectations. These
are scoped tests, not a claim that the full Home/plugin-oriented suite passes.
Local verification uses Go 1.26.11; release CI must use the locked Go 1.26.12.
Both Linux amd64 and arm64 CGO=0 builds completed successfully with module
updates disabled. These local binaries are not substituted for same-run release
artifacts produced by the pinned compiler.

The prior 21-check container report applies to the previous backend, not this
new revision. No new local image behavior test was claimed: the local Docker
daemon is unavailable. No real OAuth was read, acquired or refreshed; no n7k4
deployment was performed. Publication requires successful age/content gates,
same-run builds, unused release tags, both architectures, index provenance and
the final readable alias verification. A started workflow is not a published image.
