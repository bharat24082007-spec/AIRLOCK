// Package main is a private, stdin-only, persistent Gitleaks adapter.
// No file scanner, remote endpoints, command interpretation or diagnostic data.
package main

import (
	"bufio"
	"encoding/json"
	"os"
	"runtime/debug"
	"strings"
	"unicode/utf8"

	"github.com/zricethezav/gitleaks/v8/detect"
)

type Span struct {
	Rule       string
	Start, End int
}

func scan(d *detect.Detector, text string) ([]Span, bool) {
	if len(text) == 0 || len(text) > 16384 {
		return nil, false
	}
	out := []Span{}
	// Library columns are byte based and newline-dependent. Locate exact
	// returned values in memory, protecting all copies of a repeated value.
	seen := map[[2]string]bool{}
	for _, f := range d.DetectString(text) {
		key := [2]string{f.RuleID, f.Secret}
		if seen[key] {
			continue
		}
		seen[key] = true
		if f.Secret == "" || !strings.Contains(text, f.Secret) {
			return nil, false
		}
		for pos := 0; pos < len(text); {
			index := strings.Index(text[pos:], f.Secret)
			if index < 0 {
				break
			}
			start := pos + index
			pos = start + len(f.Secret)
			if len(out) >= 256 {
				return nil, false
			}
			out = append(out, Span{f.RuleID, utf8.RuneCountInString(text[:start]), utf8.RuneCountInString(text[:pos])})
		}
	}
	return out, true
}

func main() {
	info, ok := debug.ReadBuildInfo()
	if !ok {
		return
	}
	version := ""
	for _, dep := range info.Deps {
		if dep.Path == "github.com/zricethezav/gitleaks/v8" && dep.Replace == nil {
			version = dep.Version
		}
	}
	if version != "v8.30.1" {
		return
	}
	d, err := detect.NewDetectorDefaultConfig()
	if err != nil {
		return
	}
	d.IgnoreGitleaksAllow = true
	d.MaxDecodeDepth = 0
	encoder := json.NewEncoder(os.Stdout)
	if encoder.Encode(version) != nil {
		return
	}
	input := bufio.NewScanner(os.Stdin)
	input.Buffer(make([]byte, 4096), 131072)
	for input.Scan() {
		var request struct {
			ID   string
			Text string
		}
		if json.Unmarshal(input.Bytes(), &request) != nil || len(request.ID) != 32 {
			return
		}
		spans, ok := scan(d, request.Text)
		if !ok || encoder.Encode(struct {
			ID   string
			Hits []Span
		}{request.ID, spans}) != nil {
			return
		}
	}
}
