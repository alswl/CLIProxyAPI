# Aged baseline and security overlay

## Fixed sources

| Component | Stable tag / exact source commit | Published UTC | Eligible UTC |
| --- | --- | --- | --- |
| Backend | [v8.1.7](https://github.com/router-for-me/CLIProxyAPI/releases/tag/v8.1.7) / `47f18e4d82bd72f7d2b5ecf5ede93e4837a4625e` | 2026-11-26 17:02:37 | 2026-12-26 17:02:37 |
| Panel | [v1.29.2](https://github.com/router-for-me/Cli-Proxy-API-Management-Center/releases/tag/v1.29.2) / `3866a16878b04c19627ef0db06a33f5cd79878cf` | 2026-11-24 10:58:35 | 2026-12-24 10:58:35 |

The application tree was exported from the actual backend tag, with the fork's
supply hardening adapted to its older APIs. Model catalogs and go.mod/go.sum start
from that tag. This is not v8.1.38 relabelled as v8.1.7. The previous merged commit
remains the parent for normal PR/history continuity; source provenance is the
fixed snapshot plus the reviewed overlay. Tracked ignore rules are preserved
from the previous fork, because the user did not authorize changing them.

The panel release asset's original SHA256 is
`b1b2785807c91cfea418fb0ae36607405140c639deef993174d62ba6cd6bcd74`.
Appending its source-version MIT notice gives committed SHA256
`132670f94a2652e0d7b138a6421f79d00fcf2e0e253feb86ac3a1a968205d5f9`.
The release asset, fixed source tar and metadata were checked as inert data.
No source-to-bundle build proof or browser execution was performed.

## Minimal credential hardening backport

Apply only upstream commit
[6021aba94ea110946747d88bebf0b2fc86c501bb](https://github.com/router-for-me/CLIProxyAPI/commit/6021aba94ea110946747d88bebf0b2fc86c501bb),
linked to [credential-write issue #8539](https://github.com/router-for-me/CLIProxyAPI/issues/8539).
It replaces in-place file truncation with a same-directory temporary file,
0600 permissions, Sync/Close and atomic rename, cleaning up failed writes.
The complete focused patch and regression tests apply cleanly to v8.1.7; no
unrelated later features are adopted. This is credential integrity/permission
hardening, not a new GHSA claim. Codex's own existing refresh journal and atomic
storage are retained; plaintext access by the running process is unchanged.

The two published project GHSAs identify 8.0.45 as the fixed version. Their bounded
log decoder and retry/timeout changes are also statically present in v8.1.7.
No attack reproduction or external service scanning was performed. All 469
intervening commit subjects were screened and selected credential/security paths
reviewed; this is not a full audit of those commits or a claim of no other bugs.
Management APICall remains privileged and has no general destination allowlist;
management stays disabled unless deliberately configured, and must not be exposed.

## Dependency security updates

Trusted public dependency releases are exact/checksum pinned; the project's tag-age
rule does not require keeping known vulnerable library versions.

| Module | Baseline → selected | Reason |
| --- | --- | --- |
| andybalholm/brotli | 1.0.6 → 1.2.7 | GO-2026-6888 |
| klauspost/compress | 1.17.4 → 1.20.2 | GO-2026-5841, GO-2026-6865 |
| pion/dtls/v3 | 3.1.5 → 3.1.14 | GO-2026-7040/7056/7057/7066/7068/7069 |
| golang.org/x/net | 0.62.0 → 0.64.0 | GO-2026-7051, GO-2026-7052 |
| golang.org/x/crypto | 0.58.0 → 0.60.0 | Required by x/net 0.64.0; includes earlier OpenPGP package removal |

The resolver additionally requires pion/transport/v5 5.0.0, x/sync 0.25.0,
x/sys 0.50.0 and x/text 0.44.0. These changes and sums are explicit; other application
dependencies remain the old tag's versions. The release compiler remains locked
Go 1.26.12, covering the recorded stdlib fixes. Local verification used 1.26.11
and cannot substitute for that release compiler.

A fresh OSV module/version query covered 162 resolved modules plus Go 1.26.12.
One remaining hit is rsc.io/pdf 0.1.1 / GO-2026-5781, present only in the module
graph: `go list -deps ./cmd/server` for CGO=0 Linux amd64 and arm64 excludes that
package (788/786 packages respectively). This is package-level absence evidence,
not a claim that an entire dependency ecosystem is vulnerability-free.

## Panel scope and validation

For v1.29.2, all 13 direct runtime dependency integrities match the fixed npm
version metadata. Bun's 279 entries still include 72 empty integrity fields.
A controlled frontend rebuild requires completing that lock and auditing the
build inputs. The panel sends the management key to a configurable API base,
allows a missing URL scheme to default to HTTP, and optionally persists the key
when remember-password is enabled (default false). The privileged export, config
write and backend relay boundaries remain relevant. No confirmed automatic
credential theft is claimed; the panel remains default-off.

21 isolated synthetic container checks pass with this older backend/panel and
security overlay. Atomic-writer, filestore, Claude/Kimi/xAI/Vertex storage,
managementasset and config package tests pass. The complete internal/api package
passes after its disabled plugin-store body-limit expectation is updated to 410;
config writes still enforce 413. Scoped SDK catalog startup/reload and remote
supply rejection tests pass. The full SDK suite was attempted, but Home-specific
expectations conflict with this fork's deliberate Home rejection; it failed and
was stopped, not reported as passing. Other unsupported-mode tests are not a
release guarantee. See [the synthetic report](aged-container-verification.json).

No real OAuth acquisition/refresh, browser JavaScript, production nginx/TLS or
credential import is verified by these tests. A successful image publication is
not authorization to deploy or import real credentials.
