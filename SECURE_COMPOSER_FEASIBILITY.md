# Phase 10 implementation

[VAULT](SECURE_COMPOSER.md) implements the extension-owned composition boundary and manual local output. Direct site injection remains outside the scope. Controlled autosave evidence compares website entry with a separate extension document. [Receiver evidence](AUTOSAVE_RECEIVER_EVIDENCE.md)

## Earlier feasibility notes

# Secure Composer feasibility

## Phase 8 · design only

The [controlled autosave result](evidence/phase8/shield.txt) confirms that typing directly into a website can transmit a draft before a Send hook acts. Keep draft text in an extension-owned document with no page bridge until explicit release. Bind the reviewed revision and exact text to a fresh detector result, destination tab, document, editor and policy. Revoke on edits, worker loss, timeout or navigation. Require a second intentional action before insertion. Treat insertion itself as possible disclosure and measure page inputs, autosave, submission, clipboard and history separately with a controlled receiver. No composer was deployed. Detection and isolation remain prerequisites.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Secure Composer feasibility · design only

Phase 6 retained the controlled autosave observation. PURIFY demonstrates local comparison, explicit approval and per-operation binding. A composer would still require a separate, destination-bound, one-use browser protocol. File approval and receipt hashes must never authorize browser submission. No implementation or live data transfer was added.

The controlled [submission test](evidence/phase5/shield.txt) observed a typed value at an autosave endpoint before submission review. Once text enters the website, Send interception cannot retract earlier reads. A separate local editor can postpone the first disclosure.

## Proposed boundary

1. Use a native local plain-text editor with network features, cloud spellcheck, automatic recovery files and telemetry disabled. Avoid the system clipboard by default. Keep a version counter and invalidate review on every edit.
2. Scan the exact UTF-8 draft locally with the existing engines and destination policy. Show masked findings and a precise edit preview inside trusted UI. Rescan the transformed draft. Withhold transfer on incomplete analysis, stale versions or an unavailable ledger.
3. Require explicit approval of the final text, application origin and target field. Bind a short-lived single-use grant to the document, frame, selection, draft digest and version. A browser-initiated native connection could transport the approved bytes. Prototype and review that new protocol separately.
4. Confirm target identity and focus immediately before insertion. Reject navigation, duplicate grants and ambiguous rich editors. Check the resulting value and record metadata only. Never automatically send. A failed verification after insertion must warn that exposure may have occurred.

The local editor is feasible with existing detector and native messaging primitives. Memory, IMEs, accessibility providers, same-user malware, clipboard history and screenshots remain risks. A receiving application can read, autosave or transmit approved content immediately. A malicious receiver may defeat verification.

Before qualification test an instrumented receiver, an explicit positive control, autosave before and after approval, raw canary absence before release, cancellation, stale tabs, interrupted IPC, undo, Unicode composition and destination substitution. No live transfer, editor implementation or prevention claim is part of Phase 5.
