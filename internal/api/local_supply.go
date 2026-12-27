package api

import (
	"net/http"
	"strings"

	"github.com/gin-gonic/gin"
)

// localSupplyMiddleware disables remote artifact discovery and installation routes.
// It runs after management authentication on both supported route layouts.
func localSupplyMiddleware(c *gin.Context) {
	path := strings.TrimRight(c.Request.URL.Path, "/")
	if path == "/v0/management/latest-version" || path == "/v8/management/server/latest-version" ||
		path == "/v0/management/plugin-store" || strings.HasPrefix(path, "/v0/management/plugin-store/") ||
		path == "/v8/management/plugins/store" || strings.HasPrefix(path, "/v8/management/plugins/store/") {
		c.AbortWithStatusJSON(http.StatusGone, gin.H{"error": "remote supply is disabled in this fork"})
		return
	}
	c.Next()
}
