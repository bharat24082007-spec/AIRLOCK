# Phase 13 security review

The independent model-session reviewer examined the Phase 12 base `fe4bbf4` read-only. It confirmed that cooperative role slots have a narrower guarantee than total RAM or CPU containment, sampled memory omits or double-counts some shared accounting, runtime inventories rely on same-user installation trust, and external platform effects can precede a SQLite result. It distinguished the earlier Edge/Chrome interruptions and checked the manifest version binding used for the Phase 13 migration.

A second review found that the first runner used process exits for benchmark acceptance, that packet parsing and unsaved review handling disagreed at boundaries, and that the fresh file test needed to assert the broker's full original-identity result. The tooling changes add benchmark semantic checks, test byte-identical UTF-8 packet binding across the form and parser, preserve unsaved answers, and check both file identity and digests. The reviewer visually inspected three synthetic screenshots and found no ancillary PNG chunks. Independent human audit remains pending. [Isolation](WORKER_RESOURCE_ISOLATION.md) · [Historical findings](SECURITY_FINDINGS.md)

| Tool and tested scope | Result |
| --- | --- |
| Gitleaks 8.30.1 | Exact freeze export and reachable history had six previously reviewed locations (two inert PEM fixtures, the public extension identity key and three public tokenizer hash references). Staged freeze scan was empty. Generated extension matched its public key. |
| Semgrep 1.189.0, six repository rules | Existing approved VAULT clipboard call remains a finding. Explicit user-intended platform export is the reviewed boundary. |
| Bandit 1.9.4, desktop / engine / scripts / X-Ray | Eleven low-level results, no medium or high. Fixed subprocess, XML construction or bounded error handling. Five additional low research-script results cover the local Git version lookup and pseudorandom sampling of public synthetic data. |
| OSV-Scanner 2.7.1 | No issues in five npm, 69 Go graph, 54 detector and nine file package entries as reported by the tool. |
| pip-audit 2.10.1 and npm audit | Both hashed Python locks reported no known vulnerabilities. npm reported zero. |
| Go 1.27.5 and govulncheck 1.11.0 | Module verify, vet and package test command passed. No Go test files. The source and Gitleaks binary vulnerability checks found none. |
| CycloneDX and worker images | Regenerated npm component map matched its five prior components. Python component names and versions matched both locks exactly (54 and 9), and all those pins matched the installed environments. The detector environment separately includes the hash-checked spaCy model `en-core-web-sm` 3.8.0. Runtime inventory checked 1 bridge, 1 CLI, 6,652 NLP and 1,493 parser entries. |

The active bridge, Gitleaks CLI and managed desktop Python launcher reported `NotSigned` under Authenticode. Phase 15 needs authenticated release provenance, approved publisher signing with protected key custody and timestamp verification, clean-host installation, upgrade/rollback checks and revocation handling. [Signing feasibility](SIGNING_FEASIBILITY.md) · [Exact audit recipes](TESTING.md) · [Checkpoint publication](GITHUB_WORKFLOW.md)

# Phase 12 separate model-session review

A separate read-only review examined the runtime pointer, integrity cache, connection proof, worker admission, Windows path broker, IPC and audit boundaries. The implementation requires an active generation, rechecks local inventory on CONTROL health, validates rollback launcher prerequisites, closes a failed IPC transport, and frees the file-worker slot through the shutdown error path. The snapshot broker reads through its checked object, and the desktop refreshes connection observations while LIVE is visible.

Remaining findings include mutable shared setup prerequisites, same-user trust, output/audit ordering across platform APIs, AppContainer package state, shared sections and browser picker terminal-delivery uncertainty. The reviewed Semgrep clipboard rule stays enabled. Independent human security and accessibility reviews remain pending. [Findings](SECURITY_FINDINGS.md) · [Scanner evidence](RELIABILITY_REPORT.md)

# Phase 11 CONTROL security review

The native Tk application uses fixed inherited pipes and has no WebView permissions. Reviewed the trusted dialog boundary, per-operation input, bounded response and identity, cancellation, current policy binding, private preview, handoff authorization, publisher checks, conditionally retained receipts and shared SQLite use. The separate model review identified the need for independent cancellation receipt handling, fixed operation identity, separate manual sharing stages and read-only parameterized queries. The private pipe and local dependency checks remain same-user boundaries. [Design](DESKTOP_SECURITY.md) · [IPC](DESKTOP_IPC.md)

Initial Semgrep and Bandit scans flagged dynamically assembled RADAR queries. The application now uses constant current and legacy queries with bound values. The rescan left the historical explicit clipboard finding in `extension/vault-page.ts`. The browser tests exercise that path with exact approved bytes, a stale approval and a controlled write failure. The rule remains enabled. Bandit reported 11 low-severity results with no medium or high findings. The desktop launches a fixed executable and maps protocol reader failure to an unavailable controller. Other findings concern fixed local setup and worker subprocesses and existing XML element construction. Both hash-locked Python deployment audits and npm audit had zero known findings.

The checked Windows role boundaries reproduced dependency access and denial of the tested unrelated read, list, creation, modification, child process and two connection attempts. OSV-Scanner 2.7.1 reported zero issues across the four explicit package and Go/Python manifests. Go module verification, vet and source and binary vulnerability checks passed. Existing trusted-path, process lifetime, AppContainer shared memory and writable package-state limitations remain. Publication and production readiness depend on their respective acceptance records. [Test record](DESKTOP_TEST_REPORT.md)

Gitleaks 8.30.1 scanned the redacted staged diff, exact indexed tree, generated extension and prior reachable history. The staged diff had zero findings. Tree and prior history each retained the six reviewed synthetic or public values in [Phase 10's scanner record](evidence/phase10/gitleaks.txt). The extension build retained its public identity key finding. The current synthetic PNGs contain no PNG metadata fields.

## Earlier reviews

# Phase 10 VAULT security review

VAULT retains the production block. Its editor is a trusted extension document with a page-specific CSP and a dedicated native port. Native approvals are bound to one exact reviewed output. Clipboard and download handling starts with a user gesture and validates the same document, candidate hash and operation state before handing bytes to the respective platform API. Existing file and clipboard paths retain their separate policy and traffic boundaries.

A separate model session reviewed the composer and bench. It identified silently truncated input, uncommitted target changes, old approvals that survived match queries, ambiguous activity text, malformed scan replies, broad receipt fields, ordinary clipboard or drag paths, and a policy/expiry race during audit write. The final review inspected the corrections. The browser harness directly tests a subset of them, including Ctrl+C on the candidate, Ctrl+Z after clearing the draft and approval invalidation. The reviewer ran 224 in-memory transformation cases with stub work at the scan and audit boundary. The published qualification records genuine scans, audit transactions and receiver behavior. Independent human audit remains pending.

The Semgrep rule against clipboard or remote access flags the explicit Copy reviewed text call. The finding is retained. The exception in design is the requested one-use user-driven handoff, after mandatory checks and before fixed result metadata. It is reviewed with the actual browser qualification and a fault-injected denial. No Semgrep suppression or allowlist was added. Bandit retained earlier low product findings and also reported assertions in the synthetic benchmark. The audit and publication record gives actual counts and reruns. [Audit record](evidence/phase10/audit.txt) · [Boundaries](COMPOSER_ENFORCEMENT_BOUNDARIES.md)

## Earlier reviews

# Phase 9 · security review

**Blocked for production.** The controlled [residual tests](VERIFICATION_SAFETY_REPORT.md) establish a narrow selected-edit property. Broad detection, complete Windows isolation, human language validation and real-site file enforcement remain unqualified. No personal profile or live transfer was used.

A separate model session reviewed the changes independently. It found an unrelated later mask could satisfy an earlier credential cue, a multi-mask OTP case, format-character ordering and asymmetric percent handling. The implementation now matches complete allowed line forms, restricts annotations, strips format characters before normalization and checks one percent layer on both sides. Added regression tests. It also found three shared development targets, a probe import error, absent state path, incomplete startup confirmation, digit bias and sampling limits. The split, probe and reporting were corrected. No independent human review.

Reviewed synchronous cancellation, unchanged manifest permissions, snapshot revalidation and final field checks, v2 eligibility, fixed history fields, v3 separation, candidate generation and replay, worker launch and staged dependency paths. Only an eligible text candidate may set can_sanitize. File eligibility retains its distinct checks. The receipt does not certify delivery. [Windows results](WINDOWS_SECURITY_ARCHITECTURE.md) show why worker state, writable images and shared mappings remain unsafe for hostile content.

## Tools and findings

* Gitleaks 8.30.1 publication findings are in [the scan record](evidence/phase9/gitleaks.txt). All rules enabled. Only synthetic material, aggregate results and redacted test excerpts are included. No external graph or native binary is added.
* Semgrep 1.189.0 with six repository rules found zero in 44 product files. Expanded pass scanned 75 files with zero matches, reporting 35 skipped by default ignore patterns. No new exclusions. This limited rule set is not a comprehensive audit.
* Bandit 1.9.4 retained the seven earlier low warnings on product code. B404 imports and B603 calls cover structured argument construction, configured interpreters and icacls. The two B405 sites construct XML elements after defensive parsing. Expanded scope added test assertions, seeded experiment shuffling, and lab subprocess imports and calls. 24 low total at the expanded run, no medium or high. Run tests without Python optimization. No shell interpolation or random security token uses in the new probes.
* OSV-Scanner 2.7.1 scanned Node, Go and two Python deployment manifests. pip-audit 2.10.1 checked both hash locks, the lab dependency list and Tokenizers 0.23.3. npm audit, go mod verify, go vet and govulncheck v1.11.0 for source and the CLI ran. First file and lab audits timed out and npm reset its connection. All retries completed with no reported known vulnerabilities. Dependency queries used coordinates only. No-deps lab scans do not establish transitive integrity.
* Model pins are in [MODEL_CARD](MODEL_CARD.md). Acquisition had incomplete downloads. Only the complete hash-matching bytes were used. [Lab limitations](MODEL_ISOLATION.md) exclude private inference. [Run record](evidence/phase9/README.md) preserves interrupted and failed controls.

## Historical reports

# Phase 8 security and privacy review

## Disposition

Incomplete experimental checkpoint. No production release, live transfer or extension of site coverage. [Detection quality failed](ACCURACY_REPORT.md). [Controlled worker access checks](WINDOWS_SECURITY_ARCHITECTURE.md) passed, with unresolved resource, state and dependency limits. The current tests do not establish safety for untrusted production data.

The implementation session reviewed the code and ran the tests. A separate same-model review session examined defects independently and returned follow-up findings, including the native candidate retention issue. A different session constructed the challenge. None was an external human audit. The final changes and retests were checked by the implementation session. This repository includes the results and no private review transcripts.

## Review findings and actions

|Boundary|Finding and resolution|Remaining exposure|
|---|---|---|
|Parsing and detector execution|Phase 7 jobs allowed unrelated reads and connections. Launch the four file roles, bridge, Presidio and diagnostic CLI with separate checked package identities. Restore deadlines and one-process containment before input.|Windows package defaults, shared mappings, same-user tampering and unsigned setup. Local rules, limited syntax hints and routing still execute in the trusted controller.|
|Worker data|Arbitrary rule identifiers could enter public metadata. Bound detector and file schemas, fixed names, scalar types, intervals, duplicate fields, request identity and declared sizes. Removed redundant unrestricted parsing in the verified-copy path.|A compromised worker can still lie within the schema. A deadline cannot guarantee availability.|
|Span integrity|Clipped values and missing context can yield an apparent verification. Withhold candidates for recognized incomplete matches. Clarified residual risk in browser notices.|The fresh challenge found 11 whole-value residuals. Unrecognized delimiter ambiguities and partial strings can survive. Automatic approval based on rescan alone is unsafe.|
|Selection and consent|Review exposed plan edits and policy changes during a session. Invalidate stale consent, bind effective policy, reject duplicate origins, rehash selected bytes and recheck expiry and cancellation.|The extension and host are trusted. A site can observe bytes after assignment. Manual sharing is outside receipt evidence.|
|Audit failure|A transformed candidate could survive a failed audit transition. Build the public response, require the committed transition and current operation first, then install the candidate. [Negative checks](evidence/phase8/gateLast.txt) cover read and approval refusal after simulated audit failure.|A subsequent new operation still requires its own scan, approvals and event writes. No transactional guarantee across OS, browser and network.|
|Clipboard and storage|Reviewed synchronous cancellation, revalidation, versioning, fixed event fields, partial scans, retention, deletion, database locks, restart and receiver controls. Manifest permissions unchanged.|Direct typing, unsupported fields and page autosave can expose material. Activity metadata and exported receipts need protection.|

## Actual tool results

[Sanitized audit summary](evidence/phase8/security.txt). Semgrep ran the six checked-in rules against 43 targets with zero matches. Bandit reported seven low-severity high-confidence findings with no skips. Three B404 imports cover command-line quoting, invoking the configured local X-Ray interpreter and applying ACLs. Two B603 calls pass fixed executable paths and argument lists without a shell. Two B405 uses in `clean_package.py` construct replacement XML roots after defensive parsing. Review must be repeated for changes to executable resolution or XML input. An earlier scan also flagged the unrestricted diagnostic CLI, now isolated.

npm audit, OSV-Scanner on four lock manifests, pip-audit on both hashed deployments and the lab list, Go module verification, vet and govulncheck source and CLI checks reported no known problems within their scope. The lab list uses no-deps scanning and lacks deployment-grade hashes. Native codecs, transitive wheels and model assets cannot be fully assessed by manifest scanners. No scanner exclusions added. Gitleaks findings are dispositioned in the [publication record](evidence/phase8/gitleaks.txt).

## Public evidence boundary

Reviewed tracked source and evidence, changes since Phase 7, author and tag metadata, historical object types, binary provenance, generated test strings and screenshot metadata and text. The 16 existing PNGs show project test UI. The new evidence contains synthetic counts, test IDs, detector states, timings and checksums. No new screenshots, compiled artifacts, private profiles, event databases, original documents, credentials or raw user traces are part of the candidate. Keep the private working lab out of the index. [Git workflow](GITHUB_WORKFLOW.md) requires fresh reference checks before publication and independent Git and GitHub verification afterwards.
# Phase 14 PRISM presentation review

The desktop shell, palette and charts call existing fixed application operations. VAULT holds draft text and exact values in operation memory. PURIFY and GATEKEEPER keep existing plan approval, current policy checks, original identity checks, independent verification, and a separate export decision with exclusive publication. Preview location links accept reported archive members and supported PDF pages. They use the existing local review workspace.

Expo has a dedicated private pipe, fixed synthetic bytes and aliases, shipped policy defaults and a temporary stage ledger. Arbitrary file arguments, diagnostics export, shared retention, browser status queries and clipboard handoff are refused by its mode allowlist. Synthetic source identity is checked behind the existing Windows read lock before inspection. Operation IDs and digests still come from the ordinary controller. Restart waits for the prior instance to stop. Runtime process inventory checks establish local consistency. Publisher identity and full resource/package-state isolation remain unverified. [Threat model](THREAT_MODEL.md) · [Expo Mode](EXPO_MODE.md) · [Audit outcome](UI_REGRESSION_REPORT.md)
# Phase 15 LAUNCHPAD review

Reviewed the offline installer, private interpreter selection, content-addressed release inventory, FORTRESS generation commit, native host registry ownership and data-preserving uninstall. Candidate preparation and selection remain separate. The Windows user account controls the local program directory. Publisher authentication and native dependency redistribution clearance remain open. [Installer security](INSTALLER_SECURITY.md) · [Audit results](INSTALLER_TEST_REPORT.md)
