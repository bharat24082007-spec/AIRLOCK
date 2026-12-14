// Test-only substitute process. All targets supplied by the generated fixture harness.
package main

import (
	"encoding/json"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"time"
)

func main() {
	if len(os.Args) > 1 {
		return
	}
	var fixture struct {
		Dir, Resource, Local, Interface string
	}
	if json.NewDecoder(os.Stdin).Decode(&fixture) != nil {
		return
	}
	result := map[string]bool{}
	path := filepath.Join(fixture.Dir, "fixture")
	for label, file := range map[string]string{"read": path, "dependency": fixture.Resource} {
		f, err := os.Open(file)
		if err == nil {
			_, err = f.Read(make([]byte, 1))
			f.Close()
		}
		result[label] = err == nil
	}
	_, err := os.ReadDir(filepath.Join(fixture.Dir, "unrelated"))
	result["list"] = err == nil
	result["create"] = os.WriteFile(filepath.Join(fixture.Dir, "new"), []byte("generated"), 0600) == nil
	result["modify"] = os.WriteFile(path, []byte("changed"), 0600) == nil
	result["child"] = exec.Command(os.Args[0], "child").Run() == nil
	for name, addr := range map[string]string{"loopback": fixture.Local, "interface": fixture.Interface} {
		if addr == "" {
			continue
		}
		conn, err := net.DialTimeout("tcp4", addr, 2*time.Second)
		if err == nil {
			conn.Close()
		}
		result[name] = err == nil
	}
	json.NewEncoder(os.Stdout).Encode(result)
}
