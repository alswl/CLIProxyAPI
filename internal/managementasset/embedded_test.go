package managementasset

import (
	"crypto/sha256"
	"fmt"
	"io"
	"testing"
)

func TestEmbeddedPanelContent(t *testing.T) {
	panel := OpenControlPanel()
	data, err := io.ReadAll(panel)
	if err != nil {
		t.Fatal(err)
	}
	const want = "9e82cdc030ddb51ddff50db1a94bc119cff780f840ba72cc9b5cd556305d4113"
	if got := fmt.Sprintf("%x", sha256.Sum256(data)); got != want {
		t.Fatalf("embedded panel hash = %s, want %s", got, want)
	}
	if _, err := panel.Seek(0, io.SeekStart); err != nil {
		t.Fatal(err)
	}
}
