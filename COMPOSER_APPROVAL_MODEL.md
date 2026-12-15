# Composer approval and release

|State|Permitted transition|
|---|---|
|Editing|Scan, update required values or edit selection|
|Candidate|Inspect and compare, independently verify, discard|
|Verified selected removals|Review remaining detector findings and approve or discard|
|Approved|Authorize one matching copy, save request or receipt request|
|Authorized|Report one handoff outcome, clear, cancel or close|
|Failed, stale or cancelled|Create a new candidate|

A separate native v4 connection pins the operation to one port. The first framed request fixes the connection protocol. The existing v2 clipboard and v3 file traffic continue on their respective connections. The host stores an immutable in-memory snapshot of source text, sorted validated ranges, designated values, exact candidate bytes, candidate SHA-256, policy digest, opaque review UUID and expiry. The UI binds that UUID and digest to its own snapshot and document. Browser-level extension identity is the native caller boundary. The page has no website messaging bridge.

Verification consumes independent suffix segments and compares every unaffected character and mask. Literal and NFC checks cover mandatory targets. All three real detectors must return complete responses. A complete rescan can still report automatic findings, which require explicit acknowledgement. Approval requires the current policy and review identifiers. Before authorization the host independently rechecks the edit and selected-value tests and confirms policy and expiry again after recording the handoff request. The document recomputes the exact UTF-8 candidate digest and compares its current state before handoff.

Content, target or selected-range changes invalidate the review. Checking occurrences or rescanning starts a fresh review. Native requests use bounded frames, a replay limit and a client deadline. Reviews expire after five minutes. A changed policy or failed audit write withholds authorization. Verification requires a complete scanner result. Subsequent approval and release rely on that completed rescan for the exact candidate. Policy, storage and OS/browser side effects have no shared atomic commit. A failure recording the result can occur after the clipboard changed or the browser accepted a download request. Activity distinguishes approval, handoff request, reported copy, save request and failed handoff. [Controlled tests](AUTOSAVE_RECEIVER_EVIDENCE.md)
