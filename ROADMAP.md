# Roadmap

## Phase 1 · 0.1.0-dev

The Phase 0 gate passed again. A real multi-engine paste path, bounded persistent port, deterministic masking, detector status and synthetic evaluation are now implemented. ChatGPT and separate installed-browser qualification remain open. See [limitations](LIMITATIONS.md).

## Recommended Phase 2 order

| Priority | Deliverable | Acceptance criteria |
| --- | --- | --- |
| 1 | Qualify the ChatGPT composer and supported browser versions | Follow the manual protocol with authorized synthetic sessions on Chrome and Edge. Verify selection, model consistency, clearing, redaction, cancellation, undo, lifecycle and visible failure. Publish independent results by version. Leave failed targets unsupported. |
| 2 | Make coverage and failure observable | Add user-controlled site grants, extension action health, stale-tab detection, accessible warning controls and recovery guidance. Exercise disabled, suspended, reloaded, missing and incompatible components. Never display healthy without recent evidence. |
| 3 | Reduce cold cost and improve outcome reliability | Measure standby options against the 3.4 s first visible block and 247 MiB sampled process-tree usage. Test multi-tab bursts and metadata-only recovery for interrupted receipts. Preserve all current enforcement and timeout gates. |
| 4 | Improve precision | Independently author new hard negatives and provider-specific cases. Separate database and email labels, refine order-number context and configuration placeholders, then repeat measurements on a fresh holdout. |
| 5 | Package and secure the product | Prototype Tauri and React for health and event controls only. Replace the script launcher with a signed executable. Test least-privilege installation, updates, rollback, clean removal, integrity checks, dependency hashes, licenses and data deletion in clean Windows VMs. |
| 6 | Add one new workflow at a time | Start with opt-in Gitleaks evaluation on staged content in disposable repositories. Require accurate handling of partial staging, binary limits, cancellation and index races. Never rewrite a user's history or silently install hooks. |

## Later work

Design file inspection behind an isolated worker boundary. Begin with explicit local file selection and a sanitized copy. Add metadata inspection and separate verification before considering uploads. PDF redaction requires licensing review, independent extraction and rendering, revision and attachment checks, and residual-risk reporting. A browser upload integration must demonstrate prevention at a controlled receiving endpoint for each transfer mechanism. Keep malware analysis optional and separate from privacy decisions.
