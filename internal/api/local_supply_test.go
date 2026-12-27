package api

import (
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
)

func TestLocalSupplyManagementBoundary(t *testing.T) {
	for _, path := range []string{
		"/v0/management/latest-version", "/v0/management/plugin-store",
		"/v0/management/plugin-store/test/install", "/v8/management/server/latest-version",
		"/v8/management/plugins/store", "/v8/management/plugins/store/test/install",
	} {
		t.Run(path, func(t *testing.T) {
			router := gin.New()
			reached := false
			router.Use(func(c *gin.Context) {
				if c.GetHeader("Authorization") == "" {
					c.AbortWithStatus(http.StatusUnauthorized)
					return
				}
				c.Next()
			}, localSupplyMiddleware)
			router.Any(path, func(c *gin.Context) { reached = true; c.Status(http.StatusOK) })
			for _, authorized := range []bool{false, true} {
				req := httptest.NewRequest(http.MethodGet, path, nil)
				want := http.StatusUnauthorized
				if authorized {
					req.Header.Set("Authorization", "synthetic-management-key")
					want = http.StatusGone
				}
				rec := httptest.NewRecorder()
				router.ServeHTTP(rec, req)
				if rec.Code != want || reached {
					t.Fatalf("status=%d want=%d reached=%v", rec.Code, want, reached)
				}
			}
		})
	}
}
