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
	const want = "132670f94a2652e0d7b138a6421f79d00fcf2e0e253feb86ac3a1a968205d5f9"
	if got := fmt.Sprintf("%x", sha256.Sum256(data)); got != want {
		t.Fatalf("embedded panel hash = %s, want %s", got, want)
	}
	if _, err := panel.Seek(0, io.SeekStart); err != nil {
		t.Fatal(err)
	}
}
