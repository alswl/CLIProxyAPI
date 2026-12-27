// Command mock is a synthetic upstream for isolated local container verification.
package main

import (
	"fmt"
	"io"
	"net"
	"net/http"
	"os"
	"sync"

	"github.com/MoeForge/moego/json"
)

func main() {
	if len(os.Args) == 3 && os.Args[1] == "dial" {
		conn, err := net.DialTimeout("tcp", os.Args[2], 5e9)
		if err != nil {
			panic(err)
		}
		defer conn.Close()
		go func() { _, _ = io.Copy(conn, os.Stdin); _ = conn.(*net.TCPConn).CloseWrite() }()
		_, _ = io.Copy(os.Stdout, conn)
		return
	}

	var mu sync.Mutex
	requests, unexpected, authFailures := 0, 0, 0
	release := make(chan struct{})
	var releaseOnce sync.Once
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/__release" {
			releaseOnce.Do(func() { close(release) })
			w.WriteHeader(http.StatusNoContent)
			return
		}
		if r.URL.Path == "/__stats" {
			mu.Lock()
			defer mu.Unlock()
			w.Header().Set("Content-Type", "application/json")
			_, _ = fmt.Fprintf(w, `{"requests":%d,"unexpected":%d,"auth_failures":%d}`, requests, unexpected, authFailures)
			return
		}
		mu.Lock()
		if r.Method != http.MethodPost || r.URL.Path != "/v1/chat/completions" {
			unexpected++
			mu.Unlock()
			w.WriteHeader(http.StatusForbidden)
			return
		}
		requests++
		if r.Header.Get("Authorization") != "Bearer verify-upstream-6d984574e84c41b2" {
			authFailures++
		}
		mu.Unlock()
		var body struct {
			Stream bool `json:"stream"`
		}
		data, errRead := io.ReadAll(io.LimitReader(r.Body, 1<<20))
		if errRead != nil || json.Unmarshal(data, &body) != nil {
			w.WriteHeader(http.StatusBadRequest)
			return
		}
		if !body.Stream {
			w.Header().Set("Content-Type", "application/json")
			_, _ = io.WriteString(w, `{"id":"chatcmpl-verify","object":"chat.completion","created":1,"model":"mock-model","choices":[{"index":0,"message":{"role":"assistant","content":"synthetic-verified"},"finish_reason":"stop"}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}`)
			return
		}
		w.Header().Set("Content-Type", "text/event-stream")
		_, _ = io.WriteString(w, "data: {\"id\":\"chatcmpl-verify\",\"object\":\"chat.completion.chunk\",\"created\":1,\"model\":\"mock-model\",\"choices\":[{\"index\":0,\"delta\":{\"role\":\"assistant\",\"content\":\"synthetic-verified\"},\"finish_reason\":null}]}\n\n")
		w.(http.Flusher).Flush()
		// The client must observe the first delta before releasing completion.
		select {
		case <-release:
		case <-r.Context().Done():
			return
		}
		_, _ = io.WriteString(w, "data: {\"id\":\"chatcmpl-verify\",\"object\":\"chat.completion.chunk\",\"created\":1,\"model\":\"mock-model\",\"choices\":[{\"index\":0,\"delta\":{},\"finish_reason\":\"stop\"}]}\n\ndata: [DONE]\n\n")
	})
	if err := http.ListenAndServe(":8080", nil); err != nil {
		panic(err)
	}
}
