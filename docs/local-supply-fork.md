# Static-supply fork

This branch starts at upstream stable tag v8.1.38, commit
41c5a700726273757b3b754fea054f6ebc31e68d. It does not track main.

## Adoption policy and current blocker

The backend and panel project tags must be published for one full calendar month
before adoption, measured at the exact UTC instant. Drafts and prereleases are
excluded. Commit dates and date-only comparisons do not establish eligibility.
Urgent security fixes are minimal reviewed cherry-picks onto an aged baseline,
with advisory, original commit, rationale, conflicts and validation recorded;
they do not waive the age requirement for an entire new release.

`release-policy.json` and `tools/check_release_policy.py` implement this gate.
As recorded on 2026-12-27T07:32:11Z, the currently selected v8.1.38 backend and
v1.29.9 panel are too young. The PR is draft pending a compliant baseline migration;
do not treat its current code as policy-approved. Eligible candidates at that
instant are backend v8.1.7 and panel v1.29.2; these still need compatibility and
security review. The manual release workflow rejects the current selection.

Use [.agents/skills/maintain-trusted-supply/SKILL.md](../.agents/skills/maintain-trusted-supply/SKILL.md)
for the reusable maintenance workflow. The age rule applies to these project tags;
trusted public libraries remain version/integrity locked rather than being removed
because their maintainers are individuals or small organizations.

## Business resources are part of the source tree

The three model catalogs are committed under `internal/registry/models/` and
already compiled with go:embed. Gateway services use those embedded catalogs by
default. Explicit absolute local catalog files remain supported; URL configuration
is rejected on load, management writes, startup, and service reload.

The management panel is committed as
`internal/managementasset/static/management.html` and compiled with go:embed.
When deliberately enabled, its route serves this compiled-in resource directly:
no download, missing-file bootstrap, writable asset directory, or filesystem
override is consulted. The existing MANAGEMENT_STATIC_PATH setting no longer
replaces the served panel. The panel remains disabled in config.example.yaml.

The fixed panel is from Management Center v1.29.9, source commit
98adea3111c90721ad458d7c9b547376e2829b9e. Its upstream SHA256 is
63930daf9177d0796772922d5192db6db75cada7b6415b529a4a21c0fb5e675a.
The upstream MIT license is preserved in static/LICENSE and appended to the HTML
as a comment so binary distributions retain the notice. JavaScript is otherwise
unchanged and has not been audited. Vendoring makes it reviewable and stable;
it does not prove safety or that browser-side networking is absent.

`supply.lock.json` records resource provenance and exact size/SHA256 for all
committed resources, the panel license, go.mod, and go.sum. Updates require a
reviewed source change, not a runtime latest-release check. There is no business
resource download command in this fork.

## Build inputs are separate

The Go compiler is not vendored into Git. Go 1.26.12 Linux archives remain fixed
by exact SHA256, size, version, and HTTPS download hosts under build_assets.
Go modules remain pinned through go.mod/go.sum; this is not an offline vendor
module tree or a complete dependency security remediation.

Verify committed inputs without network access:

```sh
python3 tools/build_inputs.py --check
```

Only build toolchains can be staged explicitly:

```sh
python3 tools/build_inputs.py --toolchain go-linux-amd64 --output-dir /tmp/cliproxy-build-inputs
```

The tool rejects mismatches, truncation, oversize data, unsafe destination paths,
and redirects outside the fixed HTTPS hosts. It never executes or extracts the
archive. The manual Linux release workflow checks the lock, explicitly extracts
the verified compiler archive, and verifies the lock again after module download.
Actions references are fixed commits. No automatic DockerHub, upstream PR/issue
automation, model refresh, or panel provisioning is performed.

## Runtime boundary

Service startup does not launch Grok npm or Antigravity manifest version jobs.
Client versions use compiled-in fallbacks. OAuth tunnel instructions do not probe
public-IP services. Home/configuration/token-store remote startup modes and dynamic
plugins are rejected. Management version lookup and plugin-store routes return
410 after authentication in both route layouts. Normal upstream requests and OAuth
token exchange/refresh remain supported.

Low-level SDK transport helpers and explicit upstream maintenance utilities are
retained; this is not a network sandbox for arbitrary embedding applications.
Use a dedicated user, a pre-created 0700 auth directory, umask 0077, loopback binding,
nonempty device keys, disabled management/pprof/discovery, and outbound restrictions.
A malicious credential-holding process can still misuse permitted upstream traffic.
Existing brotli/compress and other dependency security findings remain separate
work before a build can be considered deployment-ready.

## Manual image publication

The manual release workflow now has an opt-in `publish_image` input. After the
age/content gates, it packages the same-run binaries with a digest-pinned
Distroless runtime and publishes full-commit amd64/arm64 tags, a multi-platform
index and build provenance to GHCR. It does not run automatically. See
[the procedure and unverified parts](manual-image-release.zh-CN.md). The production
Dockerfile is content-locked; it does not use the inherited mutable Dockerfile
or the synthetic verification fixtures. No image publication was triggered.
