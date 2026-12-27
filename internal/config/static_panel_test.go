package config

import (
	"testing"

	"gopkg.in/yaml.v3"
)

func TestStaticPanelRequiresExplicitEnable(t *testing.T) {
	for _, tc := range []struct {
		name     string
		input    string
		disabled bool
	}{
		{"empty", "{}", true},
		{"v8 omitted", "config-version: 8\nserver:\n  port: 8317\n", true},
		{"v8 enabled", "management:\n  disable-control-panel: false\n", false},
		{"legacy enabled", "remote-management:\n  disable-control-panel: false\n", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			var cfg Config
			if err := yaml.Unmarshal([]byte(tc.input), &cfg); err != nil {
				t.Fatal(err)
			}
			if cfg.RemoteManagement.DisableControlPanel != tc.disabled {
				t.Fatalf("panel disabled = %v, want %v", cfg.RemoteManagement.DisableControlPanel, tc.disabled)
			}
		})
	}
}
