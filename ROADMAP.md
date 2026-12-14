# Roadmap

## Phase 0 · 0.0.1-dev

The controlled paste gate passed. See [evidence](TESTING.md). A live ChatGPT session, separate installed-browser qualification and distribution remain outstanding. No endpoint-wide protection claim follows from the local result.

## Recommended Phase 1 order

| Priority | Deliverable | Acceptance criteria |
| --- | --- | --- |
| 1 | Qualify the ChatGPT composer and supported browser versions | Follow the manual protocol with authorized synthetic sessions on Chrome and Edge. Verify selection, model consistency, clearing, redaction, cancellation, undo, lifecycle and visible failure. Publish independent results by version. Leave failed targets unsupported. |
| 2 | Make coverage and failure observable | Add user-controlled site grants, extension action health, stale-tab detection, accessible warning controls and recovery guidance. Exercise disabled, suspended, reloaded, missing and incompatible components. Never display healthy without recent evidence. |
| 3 | Improve real-time performance and outcome reliability | Compare single calls with a bounded persistent port under cold start, idle expiry, lock contention and concurrent tabs. Report at least 100 samples per path with median and p95. Require zero stale insertion or duplicate decision across the regression suite. Design metadata-only recovery for interrupted final receipts. |
| 4 | Expand detection quality | Build a synthetic held-out corpus with labeled false positives and negatives per format and locale. Measure precision, recall, CPU and memory before enabling new rules. Test independent candidate verification and safe display of what redaction will remove. |
| 5 | Package and secure the product | Prototype Tauri and React for health and event controls only. Replace the script launcher with a signed executable. Test least-privilege installation, updates, rollback, clean removal, integrity checks, dependency hashes, licenses and data deletion in clean Windows VMs. |
| 6 | Add one new workflow at a time | Start with opt-in Gitleaks evaluation on staged content in disposable repositories. Require accurate handling of partial staging, binary limits, cancellation and index races. Never rewrite a user's history or silently install hooks. |

## Later work

Design file inspection behind an isolated worker boundary. Begin with explicit local file selection and a sanitized copy. Add metadata inspection and separate verification before considering uploads. PDF redaction requires licensing review, independent extraction and rendering, revision and attachment checks, and residual-risk reporting. A browser upload integration must demonstrate prevention at a controlled receiving endpoint for each transfer mechanism. Keep malware analysis optional and separate from privacy decisions.
