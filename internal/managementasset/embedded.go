package managementasset

import (
	"bytes"
	_ "embed"
	"io"
)

// controlPanelHTML is the fixed-version resource committed with this source tree.
// Its version, provenance, and content hash are recorded in supply.lock.json.
//
//go:embed static/management.html
var controlPanelHTML []byte

// OpenControlPanel provides read-only access to the compiled-in panel.
// No filesystem override or external supplier is consulted.
func OpenControlPanel() io.ReadSeeker {
	return bytes.NewReader(controlPanelHTML)
}
