# Security posture

Version 0.1.0-dev is an unsigned development build. Use synthetic input in a dedicated profile. The [threat model](THREAT_MODEL.md) and [observed integrations](INTEGRATION_MATRIX.md) define its scope.

## Controls to preserve

* Enforce exact origin, trusted event, allowed active element and top-frame checks. Never accept a page-supplied destination or expose a general extension-to-native command bridge.
* Cancel the original before any asynchronous work. Allow only after a correlated, committed allow. On error, surface a visible failure without retrying the paste. Treat timeouts as unknown.
* Bound request, message, field and candidate sizes. Restrict outcomes and persist only fixed labels. Never write a raw payload to diagnostic output, SQL, crash reporting, analytics or a temporary file.
* Register only in HKCU. Keep the native host manifest bound to the expected extension. Protect the interpreter, application files, browser profile, registry and build directory from untrusted writers. The public ID key is not a secret or a signature.
* Keep the scanner offline. Never add TLS interception, a root certificate, unauthenticated scanner endpoints, password collection or background clipboard access.

## Review on 14 December 2026

[Phase 1 dependency checks](evidence/phase1/dependencies.txt) found no known vulnerabilities in the npm tree or the hash-locked Python runtime list. The separate language model wheel is SHA-256 pinned. [Semgrep](evidence/phase1/semgrep.txt) ran five local rules on 13 targets with zero findings. These are narrow checks for shell execution, network access, logging, SQL construction and command invocation. They do not analyze every data flow or the PowerShell installer.

[Bandit](evidence/phase1/bandit.txt) reported four low-severity issues. B404 marks the subprocess import. Three B603 findings cover the version probe, CLI scan and private worker process. All four remain visible. Code review found fixed local program paths, digest checks for both Go executables, controlled arguments, no shell, no inherited secret environment, stdin input and discarded stderr. The Python interpreter and installed source still depend on local account integrity. The CLI test also rejects an unexpected executable and exercises an actual timeout.

### Go remediation

The [initial source scan](evidence/phase1/go-audit.txt) flagged [Brotli](https://pkg.go.dev/vuln/GO-2026-6888), [compress](https://pkg.go.dev/vuln/GO-2026-6865) and [xz](https://pkg.go.dev/vuln/GO-2025-3922). The [original Windows release CLI binary scan](evidence/phase1/cli-binary.txt) reported 78 advisories across six modules and the standard library. Binary symbol presence does not establish that a clipboard paste can reach those code paths.

The first patch left [an imported RAR package advisory](evidence/phase1/go-verbose.txt). Upgrading that decoder alone broke the old archive library interface. The final [module graph](native/go.mod) upgrades archives to 0.1.5, rardecode to 2.4.6, Brotli to 1.2.7, compress to 1.20.2, xz to 0.5.15 and the affected Go submodules. Both executables use Go 1.27.5 and Gitleaks 8.30.1. The final [bridge source](evidence/phase1/go-fixed.txt) and [rebuilt command binary](evidence/phase1/cli-fixed.txt) checks reported no vulnerabilities. Phase 0's release ZIP downloader is historical lab code. The new setup does not use that executable.

### Manifest key

At Phase 0, Gitleaks 8.30.1 reported one `generic-api-key` finding on line 7 of [the extension manifest](extension/manifest.json). This is the public SubjectPublicKeyInfo value used for [Chrome's unpacked extension ID](https://developer.chrome.com/docs/extensions/reference/manifest/key). The build parses it as a public key, verifies a byte-identical public-only encoding and checks its derived ID against the native registration. No private key was saved. This finding is a false positive. No scanner rule or path has been suppressed.

The checks do not attest the OS, browser, interpreter, model semantics, bootstrap tools or future advisories. The standalone OSV-Scanner CLI was not run. Advisory checks and static analysis cannot certify an application.

| Open finding | Consequence | Disposition |
| --- | --- | --- |
| Unpacked extension and mutable native host files | Same-account tampering is possible. The Windows launcher uses cmd.exe with fixed application paths and browser origin, never scan text. | Development only. Replace with a signed, direct executable and verify installer provenance before distribution. |
| Listener and UI depend on page and browser lifecycle | A disabled listener cannot stop paste. A site can obscure a warning or retain state outside the DOM. | Require a coverage indicator, live editor verification and negative tests before wider use. |
| Audit sink availability | A missing host cannot persist an event. A lost acknowledgement leaves incomplete evidence. | Fail closed where interception occurred. Design recovery with metadata only. |
| Heuristic detectors and correlated misses | Encoded or unfamiliar credentials can escape both checks. | Add independent evaluation, labeled holdouts and reviewed detector updates. |
| Plaintext activity metadata and lab supply chain | Local readers may infer activity. Lab environments and the bootstrap need separate integrity review. | Limit retention, provide deletion, pin hashes before redistributing lab environments. |

## Reporting and response

Report privately to the project owner using an established private channel. No dedicated mailbox or public disclosure service is configured in this repository. Include version, browser, affected action, anonymized category, expected and observed outcome, and a minimal synthetic reproducer. Never attach a secret, real conversation, event database, cookies or a browser profile.

If an actual credential may have reached a destination, stop further sharing and use the issuing service's authorized revocation or rotation process. Remove accidentally shared copies where possible. A later AIRLOCK warning cannot undo earlier disclosure.
