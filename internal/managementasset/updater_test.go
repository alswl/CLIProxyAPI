package managementasset

import (
	"context"
	"os"
	"path/filepath"
	"testing"
)

func TestRemotePanelProvisioningDisabled(t *testing.T) {
	dir := t.TempDir()
	StartAutoUpdater(context.Background(), filepath.Join(dir, "config.yaml"))
	if EnsureLatestManagementHTML(context.Background(), dir, "", "https://example.invalid/panel") {
		t.Fatal("remote panel provisioning unexpectedly succeeded")
	}
	if _, err := os.Stat(filepath.Join(dir, ManagementFileName)); !os.IsNotExist(err) {
		t.Fatalf("panel must remain absent, got %v", err)
	}
}

func TestLocalPanelPath(t *testing.T) {
	dir := t.TempDir()
	t.Setenv("MANAGEMENT_STATIC_PATH", dir)
	if got := FilePath(""); got != filepath.Join(dir, ManagementFileName) {
		t.Fatalf("local asset path = %q", got)
	}
}
