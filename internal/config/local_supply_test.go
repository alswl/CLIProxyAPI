package config

import (
	"path/filepath"
	"testing"
)

func TestValidateLocalSupply(t *testing.T) {
	local := filepath.Join(t.TempDir(), "models.json")
	for _, tc := range []struct {
		name  string
		cfg   *Config
		valid bool
	}{
		{"nil", nil, true},
		{"embedded", &Config{}, true},
		{"local", &Config{Models: ModelCatalogs{Catalog: local, CodexCatalog: local, DevinCatalog: local}}, true},
		{"https", &Config{Models: ModelCatalogs{Catalog: "https://example.invalid/models.json"}}, false},
		{"http", &Config{Models: ModelCatalogs{CodexCatalog: "http://127.0.0.1/models.json"}}, false},
		{"relative", &Config{Models: ModelCatalogs{DevinCatalog: "models.json"}}, false},
		{"home", &Config{Home: HomeConfig{Enabled: true}}, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			if err := tc.cfg.ValidateLocalSupply(); (err == nil) != tc.valid {
				t.Fatalf("ValidateLocalSupply() = %v, valid=%v", err, tc.valid)
			}
		})
	}
	cfg := &Config{}
	cfg.Plugins.Enabled = true
	if cfg.ValidateLocalSupply() == nil {
		t.Fatal("dynamic plugins accepted")
	}
}
