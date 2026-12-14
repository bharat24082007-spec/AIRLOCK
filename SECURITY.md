# Security posture

Version 0.0.1-dev is an unsigned development build. Use synthetic input in a dedicated profile. The [threat model](THREAT_MODEL.md) and [observed integrations](INTEGRATION_MATRIX.md) define its scope.

## Controls to preserve

* Enforce exact origin, trusted event, allowed active element and top-frame checks. Never accept a page-supplied destination or expose a general extension-to-native command bridge.
* Cancel the original before any asynchronous work. Allow only after a correlated, committed allow. On error, surface a visible failure without retrying the paste. Treat timeouts as unknown.
* Bound request, message, field and candidate sizes. Restrict outcomes and persist only fixed labels. Never write a raw payload to diagnostic output, SQL, crash reporting, analytics or a temporary file.
* Register only in HKCU. Keep the native host manifest bound to the expected extension. Protect the interpreter, application files, browser profile, registry and build directory from untrusted writers. The public ID key is not a secret or a signature.
* Keep the scanner offline. Never add TLS interception, a root certificate, unauthenticated scanner endpoints, password collection or background clipboard access.

## Review on 14 December 2026

[Tool output](evidence/audit.txt) and [commands](TESTING.md) are included. The production Python path uses the standard library. The browser bundle has no third-party runtime JavaScript. npm audit found zero reported vulnerabilities in the locked build/test tree. Bandit reported zero findings across 251 lines of engine and installer Python. pip-audit found no known vulnerabilities among 72 pinned lab packages. The lab file lacks wheel hashes and the tool explicitly warned about this. The Gitleaks ZIP was checked against the release SHA-256 in [the downloader](research/fetch_gitleaks.py).

Gitleaks 8.30.1 reported one `generic-api-key` finding on line 7 of [the extension manifest](extension/manifest.json). This is the public SubjectPublicKeyInfo value used for [Chrome's unpacked extension ID](https://developer.chrome.com/docs/extensions/reference/manifest/key). The build parses it as a public key, verifies a byte-identical public-only encoding and checks its derived ID against the native registration. No private key was saved. This finding is a false positive. No scanner rule or path has been suppressed.

These checks do not audit the interpreter, system libraries, browser binaries, the Go binary's embedded modules, lab bootstrap or every future advisory. Neither Semgrep nor OSV-Scanner was run. Advisory matching and static checks cannot certify an application.

| Open finding | Consequence | Disposition |
| --- | --- | --- |
| Unpacked extension and mutable native host files | Same-account tampering is possible. The Windows launcher uses cmd.exe with fixed application paths and browser origin, never scan text. | Development only. Replace with a signed, direct executable and verify installer provenance before distribution. |
| Listener and UI depend on page and browser lifecycle | A disabled listener cannot stop paste. A site can obscure a warning or retain state outside the DOM. | Require a coverage indicator, live editor verification and negative tests before wider use. |
| Audit sink availability | A missing host cannot persist an event. A lost acknowledgement leaves incomplete evidence. | Fail closed where interception occurred. Design recovery with metadata only. |
| Heuristic detector and same-rule rescan | Encoded or unfamiliar credentials can escape both checks. | Add independent evaluation, labeled holdouts and reviewed detector updates. |
| Plaintext activity metadata and lab supply chain | Local readers may infer activity. Version-only Python pins do not authenticate downloaded artifacts. | Limit retention, provide deletion, pin hashes before redistributing lab environments. |

## Reporting and response

Report privately to the project owner using an established private channel. No dedicated mailbox or public disclosure service is configured in this repository. Include version, browser, affected action, anonymized category, expected and observed outcome, and a minimal synthetic reproducer. Never attach a secret, real conversation, event database, cookies or a browser profile.

If an actual credential may have reached a destination, stop further sharing and use the issuing service's authorized revocation or rotation process. Remove accidentally shared copies where possible. A later AIRLOCK warning cannot undo earlier disclosure.
