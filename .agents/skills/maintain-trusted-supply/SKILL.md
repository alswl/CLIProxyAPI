---
name: maintain-trusted-supply
description: Review and maintain this fork's trusted supply chain, static resources, aged stable baselines, and minimal security backports. Use for upstream adoption, panel/resource updates, supply-chain audits, or related PRs.
---

# Maintain trusted supply

Use this workflow for the CLIProxyAPI fork. Preserve the user's chosen gateway
architecture and distinguish an audit, a code change, a PR, and a deployment:
authorization for one does not automatically authorize the others.

## Establish the baseline

- Read repository instructions, `release-policy.json`, `supply.lock.json`, and
  [the maintained fork boundaries](../../../docs/local-supply-fork.md).
- Adopt a published stable project tag only after **168 hours (7 days)**.
  Compare exact timezone-aware publication timestamps, not commit dates, tag names,
  or date-only strings. The threshold is exactly 168 elapsed hours in UTC,
  including across month/year boundaries. Exclude drafts and prereleases.
  Verify the full commit.
- When replacing a too-young baseline, export the actual eligible backend tree,
  catalogs and module files; replace the panel with the actual eligible asset.
  Reapply only the reviewed fork overlay and minimal security commits. Never
  satisfy age checks by relabelling the newer source in metadata. Recheck
  advisories, dependency fixes, APIs and tests against the older source, and
  disclose unsupported-mode test failures rather than calling a scoped run full.
- Use fixed tags/commits; do not follow upstream main. Repository defaults are
  not proof that a tag meets the age policy. Keep a noncompliant PR draft and
  report the blocker; do not label it deployment-ready.
- For an urgent security fix, retain the aged baseline and cherry-pick the
  smallest reviewed upstream fix. Record the original SHA, repository, advisory,
  reason, conflicts, validation, and reviewer in `security_cherry_picks`. A security
  label does not authorize a whole young release or unrelated feature commits.
  Policy metadata checks do not replace review of the actual patch.

## Review suppliers and authority

Retain public libraries the user recognizes as trustworthy. Do not equate company
size with maliciousness, or treat every package on npm/GitHub as approved. Review
unknown suppliers, project-owned code, build plugins, and dependency changes by
their actual authority, origin, maintainers, content, and integrity values.

Inspect these paths before drawing a conclusion:

- First startup, periodic tasks, first panel access, OAuth login helpers, runtime
  downloads, and release/build scripts. A disabled timer can leave a first-access
  downloader active. Disabled plugin execution need not disable store browsing.
- Browser management-key handling, configurable API origins, remember-password
  storage, credential exports, backend API-call relays, and configuration writes.
  A management key is privileged even when the page uses trusted React/Axios.
- Source commit, source archive, package manifest, dependency lock, build tools,
  artifact hashes, signatures, and source-to-artifact evidence. Matching a release
  checksum is not proof that the binary/bundle came from the audited source.
- For the panel, use [the scoped review and lock plan](../../../docs/panel-security-review.zh-CN.md).

Separate confirmed behavior, potential risk, and unverified areas. Cite fixed
source links. Do not call legitimate export, proxy, or sponsor features proof of
malice without tracing their actual trigger and data flow.

## Keep business resources static

Commit model catalogs and fixed panel assets to the repository and compile them
with go:embed. Record exact hashes, sizes, source commits, provenance and licenses.
Preserve required third-party notices in distributed assets. Do not replace this
with deployment-time downloads, latest lookups, silent fallback sources, or a
writable runtime override. Keep the panel opt-in until its intended permissions
and behavior have been validated.

Build tools/modules are separate from business resources: pin compiler content,
Actions commits, module checksums and frontend lock integrity. Do not silently
vendor compiler binaries or install a new toolchain merely to simplify an audit.
For a future frontend rebuild, complete missing transitive integrities, approve
supplier changes, and use a frozen lock in an isolated builder without secrets.
Do not run install scripts or build project code outside the session's authority.

## Lock behavior as well as bytes

Consider same-origin API use, hash-based CSP, no remembered admin key, and a
least-privilege/read-only management facade for this home gateway. Explain tradeoffs
before changing those contracts. Browser connect-src cannot prevent exfiltration
through an allowed backend relay or a configuration-write API. A CSP hash also
does not make the approved script trustworthy. Do not silently add restrictive
headers and claim browser compatibility without checking the actual panel.

## Validate and deliver

- Run the fork-authored offline Python checks for changed lock/policy tools.
  `tools/build_inputs.py --check` verifies static inputs;
  `tools/check_release_policy.py` checks recorded tag age offline; release CI
  additionally uses `--verify-github` to bind actual GitHub published_at,
  stable flags and the fixed tag commit.
  A quarantine rejection is an expected blocker, not a passing release check.
- Respect a static-only session: do not execute upstream scripts, binaries,
  browser JS, package lifecycle scripts, or real credentials. Compile with CGO=0
  where authorized. `go test -exec=/usr/bin/true` only compiles tests; never report
  it as executed behavioral tests. Do not scan external running services.
- Never create/change/delete Git ignore rules without explicit authorization.
  When inspecting source archives, do not activate archived .gitignore files as
  new rules. Preserve tracked ignore blobs; do not stage their deletion merely
  because a constrained export omitted them. Disclose untracked artifacts rather
  than hiding them.
- Put authorized changes on a branch from the verified tag or established fork
  baseline. Preserve existing work. Do not delete branches, change defaults,
  publish, merge, or deploy without task authorization; reuse authorization
  already given rather than repeatedly asking.
- Update the PR around its final scope and actual comparison range. Report what
  changed, what was checked, what remains blocked, and whether CI/behavioral tests
  actually ran. Do not merge just because the user requested a PR.

## Authorized local runtime verification

When the user authorizes a local image test, follow
[the isolated container procedure](../../../docs/local-container-verification.md).
Use synthetic credentials, an internal mock, no host mounts and no browser JS.
Do not infer permission to import OAuth credentials, publish images or deploy.
Record the application revision, compiler, CA and binary hashes, actual checks,
cleanup and limits. A successful local test does not override tag-age policy.

## Manual image publication

Follow [the GHCR release procedure](../../../docs/manual-image-release.zh-CN.md).
Keep workflow_dispatch as the only trigger and publishing opt-in. Preserve age
and content gates before registry login. Package only the verified same-run
artifacts, pin runtime image digests and Actions SHAs, retain notices, and do
not include synthetic fixtures or credentials in the production image. Use
full-commit tags and report the final multi-platform digest and provenance.
A partially uploaded tag or missing attestation is not a successful release.
Adding a workflow does not authorize triggering it or deploying its output.

Use `<backend-version>-alswl.<fork_revision>` for a readable release, retain the
full SHA tag, and pin deployments by digest. Derive binary version, archive names
and version labels from the same locked metadata. Use a new positive revision
for each publication; do not reuse an existing readable tag. Check absence before
build and again after successful provenance, treating only explicit registry 404
as absence. Serialize runs across refs and disclose that other registry writers
are outside this CI lock. Publish the readable alias only after attestation and
verify its digest equals the SHA index.
