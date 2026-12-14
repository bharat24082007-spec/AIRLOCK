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
