#!/usr/bin/env bash
set -euo pipefail

# Keep the historical entrypoint, but validate only files committed in this tree.
# Never fetch models/main or replace reviewed build inputs during a release.
go run ./cmd/validate_codex_models --file internal/registry/models/codex_client_models.json
