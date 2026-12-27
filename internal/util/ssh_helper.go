package util

import "fmt"

// GetIPAddress no longer probes public IP services or opens an outbound socket.
// Callers must supply the SSH server address explicitly.
func GetIPAddress() string { return "<server-address>" }

// PrintSSHTunnelInstructions prints a local OAuth tunnel without network discovery.
func PrintSSHTunnelInstructions(port int) {
	fmt.Println("To authenticate from a remote machine, replace <server-address> with your SSH host:")
	fmt.Printf("  ssh -L %d:127.0.0.1:%d <user>@%s\n", port, port, GetIPAddress())
}
