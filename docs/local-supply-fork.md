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
The manual release workflow builds portable Linux binaries with CGO disabled,
fixed Go 1.26.12, full-SHA GitHub Actions references, and no model-repository fetch.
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
