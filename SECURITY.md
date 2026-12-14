# Security posture

Version 0.3.0-dev is an unsigned development build. Use synthetic input in a dedicated profile. The [threat model](THREAT_MODEL.md) and [observed integrations](INTEGRATION_MATRIX.md) define its scope.

## Controls to preserve

* Enforce exact origin, trusted event, allowed active element and top-frame checks. Never accept a page-supplied destination or expose a general extension-to-native command bridge.
* Cancel the original before any asynchronous work. Allow only after a correlated, committed allow. On error, surface a visible failure without retrying the paste. Treat timeouts as unknown.
* Bound request, message, field and candidate sizes. Restrict outcomes and persist only fixed labels. Never write a raw payload to diagnostic output, SQL, crash reporting, analytics or a temporary file.
* Register only in HKCU. Keep the native host manifest bound to the expected extension. Protect the interpreter, application files, browser profile, registry and build directory from untrusted writers. The public ID key is not a secret or a signature.
* Keep the scanner offline. Never add TLS interception, a root certificate, unauthenticated scanner endpoints, password collection or background clipboard access.

## Phase 3 audit · 14 December 2026

[Native review](NATIVE_SECURITY.md) and [protocol evidence](PROTOCOL_TEST_REPORT.md) cover duplicate requests, bursts, schema rejection, caller limitations, scanner failures and delayed responses. No new permissions. The same exact-origin grant and native host allowlist apply. UI explanations are built from fixed categories and origin metadata and assigned through textContent. Context parsing has no eval, execution, remote lookup or provider verification. New code uses only standard-library modules. The earlier private-folder requirement is retained. The [browser runs](RELIABILITY_REPORT.md) checked selected marker absence, including the new free-form disclosure. They do not cover OS clipboard history, memory dumps or backups.

[Semgrep](evidence/phase3/semgrep.txt) ran six project rules on 15 targets, zero findings. [Bandit](evidence/phase3/bandit.txt) reported the same four low-severity subprocess findings. Review of each unchanged call and justification appears below. No finding was suppressed. [npm](evidence/phase3/npm.txt), [pip-audit](evidence/phase3/python-deps.txt), [Go modules, vet and source](evidence/phase3/go.txt) and [Gitleaks CLI binary](evidence/phase3/cli.txt) reported no known vulnerabilities. [OSV-Scanner 2.7.1](https://github.com/google/osv-scanner/releases/tag/v2.7.1) reported [no issues](evidence/phase3/osv.txt) across the recognized five npm, 69 Go and 54 Python package entries. Only dependency manifests and lock metadata were used for advisory checks. The separate model wheel is pinned and outside these manifests.

The [staged secret scan](evidence/phase3/staged.txt) marked the deliberately malformed PEM fixture in [independent.py](benchmarks/independent.py). It contains no usable key. Historical findings and controls remain below. [Two independent misses](FALSE_POSITIVE_ANALYSIS.md) are an explicit release blocker, irrespective of static analysis results.

## Phase 2 review · 14 December 2026

**Surface and consent.** The current manifest adds [activeTab](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab) for the user-invoked origin view and [storage](https://developer.chrome.com/docs/extensions/reference/api/storage) for pause state and session metrics. No tabs, clipboardRead, webRequest, all-sites match, debugger, remote code or externally connectable page interface. Only the exact selected HTTPS origin is listed. The isolated monitor uses extension-local scripts, static markup and text nodes. No scanner data is interpreted as markup. Literal markup insertion was checked in an editable DIV. Host pages can still mislead users through overlays. Raw WARN overrides would be safer on a trusted extension surface.

**Transport.** The [negative tests](evidence/phase2/unit.txt) and [isolated worker tests](evidence/phase2/transport.txt) cover identity, frame size, duplicate fields, invalid protocol and administrative requests, malformed outcomes, wrong sender and tab, overflow and duplicate or stale replies. Database errors stop the paste. Confirmation and retention operations originate only in extension UI. See the [wire limits](NATIVE_PROTOCOL.md). A native host identity check assumes the browser and installed files are trusted. Same-user compromise defeats this boundary.

**Four Bandit findings reviewed individually.** [Bandit](evidence/phase2/bandit.txt) again reports B404 for importing subprocess and B603 at each of three calls in [adapters.py](engine/adapters.py). The version check uses a pinned executable with fixed arguments and empty stdin. The second call runs that same hash-checked CLI with a fixed redacted stdin scan and a timeout. The persistent launch uses the pinned bridge or the dedicated interpreter with isolated flags, a local script and validated region and threshold arguments. No shell is used for these calls. Contents enter via stdin. The launch environment is restricted, stderr discarded, worker messages bounded and timeout tested. No exploitable command interpolation was identified. The subprocess API remains necessary and all warnings remain enabled. Hash checks cannot prevent same-user replacement between check and execution. Windows invokes a separate fixed .cmd launcher for the host. It never receives the paste as a command argument.

**Local permissions.** A [fresh ordinary directory](evidence/phase2/permissions.txt) inherited an additional read grant in this environment. Registration now requests mode 0700 for new folders, rejects a redirected host root and uses a [Python version with Windows private directory support](https://docs.python.org/3/library/os.html#os.mkdir). The [repeat ACL inspection](evidence/phase2/permissions-fixed.txt) observed owner rights, SYSTEM and Administrators only on the new directory and database. Older interpreters and pre-existing installations can retain inherited ACLs. Prefer Python 3.13+ and inspect with `Get-Acl -LiteralPath "$env:LOCALAPPDATA\AIRLOCK"`. No existing ACL was reset. The database is unencrypted. Confirmed clearing uses secure_delete and foreign keys. Sidecars, backups, profile sync and disk recovery remain outside the guarantee.

**Abuse and privacy.** Fixed patterns, literal organization prefixes, a 16 KiB byte cap, hit limits, adversarial regex tests and external detector deadlines bound common exhaustion paths. Custom Python recognition runs in-process without its own hard CPU quota. The progress card can cancel a pending edit. Startup and abort do not guarantee immediate memory erasure. No production plaintext staging files or raw application logs are created. Test-only pages submit synthetic data to a controlled loopback receiver. Temporary profiles and registrations use random names with cleanup. The test suite writes the system clipboard. [Receiver and storage canary checks](RELIABILITY_REPORT.md) cover specified samples only.

**Tool results.** [Semgrep](evidence/phase2/semgrep.txt) ran six project rules on 14 files, including a DOM sink check, with zero findings. [Python](evidence/phase2/python-deps.txt), [npm](evidence/phase2/npm.txt), [Go source](evidence/phase2/go.txt) and [rebuilt CLI](evidence/phase2/cli.txt) checks reported no known vulnerabilities. Go module verification and vet passed. Coverage excludes the separate model wheel, OS, compiler trust, test automation and unlisted package sources. The wheel is pinned by hash. See [reproduction](TESTING.md). No rule was disabled.

The [staged Gitleaks review](evidence/phase2/staged.txt) reported one private-key match in [the independent dataset](benchmarks/challenge.py). The PEM-shaped sample has only the literal word INVALID as its body. It cannot encode a private key. It remains in the frozen benchmark and the finding remains visible. The historical public extension key is discussed below.

## Earlier Phase 1 review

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
