package config

import (
	"fmt"
	"path/filepath"
)

// ValidateLocalSupply rejects configuration that provisions code or configuration remotely.
// Provider requests and OAuth token refreshes are business traffic and remain supported.
func (c *Config) ValidateLocalSupply() error {
	if c == nil {
		return nil
	}
	if c.Home.Enabled {
		return fmt.Errorf("Home control-plane provisioning is disabled in this fork")
	}
	if c.Plugins.Enabled {
		return fmt.Errorf("dynamic plugins are disabled in this fork")
	}
	return ValidateLocalCatalogs(c.Models)
}

// ValidateLocalCatalogs also protects configuration reads and management writes.
func ValidateLocalCatalogs(models ModelCatalogs) error {
	for name, source := range map[string]string{
		"catalog": models.Catalog, "codex-catalog": models.CodexCatalog, "devin-catalog": models.DevinCatalog,
	} {
		if source != "" && !filepath.IsAbs(source) {
			return fmt.Errorf("models.%s must be empty or an absolute local file path in this fork", name)
		}
	}
	return nil
}
