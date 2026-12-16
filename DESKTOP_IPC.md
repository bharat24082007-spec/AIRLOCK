# Phase 12 IPC review

The fixed desktop command set includes a read-only `browser` query for registration and volatile port status. It accepts no payload fields. A serialization failure now returns a fixed error and retires the connection so a later command cannot skip a sequence number. The controller continues to own policy, operation identities, candidate approval and release state. The Tk process remains trusted to obtain human input and apply the authorized Windows clipboard write.

The Windows IPC harness covers malformed and duplicate fields, bounds, version, replay, cancellation, same-session reuse, database contention, one-use handoffs and controller recovery. See [run outcomes](RELIABILITY_REPORT.md). The same-user inherited-pipe boundary assumes a trusted desktop process and installation.

# Private desktop IPC

The trusted desktop invokes its fixed managed `python.exe -I -B desktop/backend.py` by absolute paths. Standard input and output are the only protocol transports. No socket, path-discovery service or browser-facing command is registered. Stderr is discarded in the release entry point. The two same-user processes and their local installations are trusted. The transport does not isolate either process from another process running with that user's authority.

Version 1 uses a four-byte little-endian length and a UTF-8 JSON object. Requests are capped at 256 KiB, responses at 8 MiB. The first request checks the build version. Subsequent messages use strictly increasing integer IDs per child. The desktop rejects replies with a mismatched ID or protocol. The server rejects unknown fields, unknown commands, duplicate keys, malformed JSON, nonfinite constants and missing or extra framing data.

| Operations | Authorization |
| --- | --- |
| Health, diagnostics and synthetic controls | Fixed probes and fixed-format local diagnostics. Export requires a deliberate native save selection. |
| Activity, policy and retention | Read-only filters on a fixed ledger. Retention accepts three predefined caps. Policy updates bind the loaded revision. Both require affirmative confirmation. |
| Inspect | A path from the trusted native picker or a file drop. The controller rejects remote, redirected and AIRLOCK-owned paths within the documented scope. |
| PURIFY | Controller-held report ID, operation ID, plan validation and independent verification. Export also requires the reviewed digest and a new destination. |
| VAULT | Existing session schema and policy fingerprint. Copy, save and receipt consume the current verified, approved output exactly once. |

The native UI's picker boundary is trusted. A path field alone carries no cryptographic proof of a gesture. The controller accepts paths only in limited file operations. There is no raw read, byte writer, library load or shell command. Operation budgets and frame limits are independent. A cancel message is scoped to the active ID, with a bounded graceful wait before stopping the owned backend. A timed-out handoff has an unknown outcome and must be inspected before starting another handoff. [Lifecycle](RUNTIME_LIFECYCLE.md)
