# Local-supply fork

This branch starts at upstream stable tag v8.1.38, commit
41c5a700726273757b3b754fea054f6ebc31e68d. It does not track main.

The gateway uses committed embedded model catalogs by default. Explicit absolute
local files remain supported. The executable rejects remote catalog URLs,
Home provisioning, dynamic plugins, and remote configuration/token-store startup
modes. Service reloads reject those supply settings before activating them.
Low-level SDK transport helpers and explicit upstream maintenance utilities are
retained; they are not an outbound sandbox for arbitrary embedding applications.

Management HTML is never downloaded or updated. Missing local assets remain
missing; an operator may provision a reviewed local file and deliberately enable
its route. Management version lookup and remote plugin-store routes return 410
after authentication in both v8 and legacy route layouts. The retired v0 layout
is touched only to apply the same supply boundary, without adding features.

Service startup no longer starts Grok npm or Antigravity manifest refresh jobs.
Provider client versions use their compiled-in fallback values. OAuth SSH tunnel
instructions use an explicit server-address placeholder without public-IP probes.
Normal upstream API traffic and OAuth token exchange/refresh are preserved.

The former model-refresh script validates the committed Codex catalog only.
`supply.lock.json` records exact content sizes and SHA256 values for the three
catalogs at the stable source commit, Go 1.26.12 Linux toolchains, and an optional
management HTML release. The checked-in catalogs, go.mod, and go.sum must match
the lock. Changing those inputs requires an explicit lock update and review.

Verify committed inputs without network access:

```sh
python3 tools/locked_supply.py --check
```

Stage only a named locked asset in an operator-selected directory:

```sh
python3 tools/locked_supply.py --asset catalog-models --output-dir /tmp/cliproxy-locked
python3 tools/locked_supply.py --asset management-panel --output-dir /tmp/cliproxy-locked
```

The downloader requires exact size and hash matches, permits HTTPS redirects only
to the asset's locked hosts, and atomically publishes verified files. A failed
download leaves an existing local file unchanged; there is no fallback source or
latest-release query. No asset is fetched without an explicit asset ID. Downloads
are not extracted, executed, copied into runtime paths, or enabled by this tool.
The panel is pinned to v1.29.9 but its JavaScript has not been audited; this PR does
not enable or serve it. Inspect it before deliberately provisioning a local panel.

The manual release workflow builds portable Linux binaries with CGO disabled,
Go 1.26.12 downloaded through the committed hash lock, full-SHA GitHub Actions
references, and no model-repository fetch. It checks locked inputs both before
and after module acquisition. It explicitly extracts and uses the verified Go
archive; the general staging tool never installs downloaded content.
Automatic DockerHub publication and inherited upstream PR/issue automation are
removed. Only the manually invoked, pinned release workflow remains.
Go modules/toolchains and hosted runners still require trust; checksums do not
prove source safety or binary provenance. Ordinary go build commands do not run
go:generate. Do not run dependency generators during release preparation.

Use a dedicated account, pre-create the auth directory with mode 0700, use umask
0077, bind to loopback, configure nonempty device keys, disable management/pprof/
discovery, and restrict outbound traffic independently. A malicious credential-
holding process can still read OAuth tokens and misuse permitted upstream traffic.

This change removes identified dynamic supply paths; it does not fix all security
records in v8.1.38 dependencies. In particular brotli/compress and toolchain
findings must be resolved before treating a build as deployment-ready.
