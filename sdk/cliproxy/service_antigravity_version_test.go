package cliproxy

import (
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/config"
	"testing"
)

func TestServiceRejectsRemoteSupplyReload(t *testing.T) {
	original := &config.Config{}
	s := &Service{cfg: original}
	incoming := &config.Config{Models: config.ModelCatalogs{Catalog: "https://example.invalid/models.json"}}
	if commit := s.commitConfigUpdate(incoming); commit.cfg != nil {
		t.Fatal("remote catalog update accepted")
	}
	if s.currentConfig() != original {
		t.Fatal("rejected update changed active configuration")
	}
}
