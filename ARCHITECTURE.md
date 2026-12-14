# Architecture decisions

AIRLOCK 0.1.0-dev has one enforcement adapter. It cancels a trusted plain-text paste on an authorized top-level page, then decides whether to perform a new edit. The design keeps clipboard content off network interfaces and durable event records.

## One operation

```mermaid
sequenceDiagram
    actor User
    participant C as MV3 content script
    participant W as Extension worker
    participant H as Python native host
    participant D as Local SQLite
    User->>C: Trusted paste on supported field
    C->>C: Cancel default and stop propagation synchronously
    C->>W: UUID and text or size refusal
    W->>W: Validate sender, frame, origin and schema
    W->>H: Native Messaging request
    H->>H: Scan and rescan any replacement
    H->>D: Commit decision and initial enforcement
    H-->>W: Decision and optional replacement
    W-->>C: Correlated reply
    alt Allowed and unchanged target
        C->>C: Insert original plain text
    else Blocked
        C-->>User: Warn and offer cancel or redaction
        User->>C: Choose action
        C->>C: Recheck target before any sanitized edit
    else Unknown or failed
        C-->>User: Stop and show failure
    end
    C->>W: Outcome for the same UUID when possible
    W->>H: Metadata only
    H->>D: Update the same event
```

### 1. Browser boundary

Use TypeScript compiled to local Manifest V3 scripts. The only declared API permission is `nativeMessaging`. No clipboard-read grant, HTTP server, external extension messaging, page injection into the main world or continuous keyboard observation is needed. A declarative site match, exact runtime origin comparison in both scripts and a pinned host origin restrict authority. The fixture build gets a different origin and random native host name. Its test port is checked in code because Chrome match patterns cover the host.

A window capture listener at `document_start` handles trusted, cancelable paste on the supported active field. It calls `preventDefault` and `stopImmediatePropagation` before asynchronous work. No default paste is replayed. Files, empty plain text, unsuitable selection and over-limit input on supported targets are stopped. The content script normalizes line endings to the destination control. An operation counter invalidates prior work on another supported paste or page departure.

Text fields use `setRangeText` with a saved selection. The specific editable div uses a DOM Range and a literal text node. Both notify the page with an input event. Before insertion the field must still be connected, focused, supported and unchanged at the saved selection. Post-edit checks observe the immediate DOM. They cannot prove the page's internal model accepted the edit. The warning uses a closed shadow root, text-only labels, trusted button clicks and a 30-second cancellation timer. A site can still remove or obscure that UI.

### 2. Transport and engine

Use the browser's Native Messaging interface and a standard-library Python host. There is no scanning socket or token in a web page. The browser checks the native manifest's sole extension origin. The worker checks the extension sender, tab, top frame, URL, origin, allowed fields, input length and a limit of eight simultaneous requests per worker instance. The host checks the caller argument, exact configured destination, UUIDv4, operation and permitted field set.

One `connectNative` port carries serial length-prefixed JSON messages on standard streams. The worker queues at most eight pending replies in FIFO order. It releases the port after 45 seconds idle and resets it on transport errors or a 28-second request deadline. The content script has a 30-second outer limit. The persistent Python host uses isolated mode without site initialization. It rejects truncated, duplicate-key, malformed, empty and over-128-KiB frames. Static paths launch two restricted-environment workers over private stdin pipes. Each worker has a startup and an execution deadline. No stdout diagnostics enter these channels.

The [pipeline](DETECTION_ENGINE.md) runs deterministic rules while Gitleaks and Presidio work concurrently. The Gitleaks worker embeds the upstream library. Presidio reuses a locally installed spaCy model. The host independently verifies the configured tool digests and version handshakes. The official-source CLI is a separate check. Scope and scheduling are documented in [tool integration](TOOL_INTEGRATION.md).

| Operation | Data beyond UUID and pinned origin | Result |
| --- | --- | --- |
| `scan` | Normalized plain text up to 16,384 UTF-16 units in the browser and 16,384 UTF-8 bytes in the engine | `allow`, `block`, `warn`, `sanitize`, `unable_to_verify` or a protocol/scan `error` |
| `reject` | None | An unsupported-input record and an error decision |
| `finish` | One enumerated outcome | Acknowledgement for a valid transition, otherwise error |

The original stays local to the content script while awaiting authorization. Only the requested text crosses the native pipe. No complete field, URL path, file, cookie or clipboard history is sent. The host returns labels and a candidate only after a complete rescan. Warnings permit cancellation and verified replacement. No raw bypass is offered.

### 3. Durable outcomes

SQLite is local, transactional and available in the Python standard library. [The host](engine/host.py) completes analysis before taking the database lock, then acquires a write transaction with a 400 ms busy timeout. Failure to commit prevents an allow reply. A primary key and serialized duplicate check reject replayed scans, including reuse with different text. Updates restrict transitions and tolerate duplicate final receipts. Retention is the latest 10,000 inserted rows. An evicted UUID no longer has replay state.

| Initial decision | Initial enforcement | Possible updates |
| --- | --- | --- |
| allow | intercepted | inserted, cancelled, stale or insert_failed |
| block, warn, sanitize | blocked | cancelled, stale, insert_failed or sanitized when a replacement was offered |
| error, unable_to_verify | blocked | No allow or insertion transition |

`warned` is an independent flag for block and scanner-error UI. Cancellation and redaction still preserve the original decision. Latency in a row measures host handling through decision creation, including opening the database and acquiring the lock, excluding commit, interpreter startup, transport and user time. The timestamp is UTC from the host. The checks table stores the verification outcome by operation ID with cascading deletion. Earliest durable state and final DOM edit are separate operations. A crash can leave an initial row. A host outage may leave none. Counts describe stored events only.

### 4. Deployment choices and deferred components

| Decision | Rationale and next gate |
| --- | --- |
| Standard-library host and isolated workers | Keep the privileged browser bridge small. External packages stay in a separate Python environment and reviewed Go builds. The decision requires all three engines. |
| Per-user Windows development installer | HKCU registration and a pinned extension ID avoid elevation. The script requires a local Python installation and writable user profile. Signed distribution, rollback, executable provenance and managed deployment remain open. |
| Desktop candidate — [Tauri 2 prerequisites](https://v2.tauri.app/start/prerequisites/), [security model](https://v2.tauri.app/security/) and [Windows packaging](https://v2.tauri.app/distribute/windows-installer/) | Tauri plus React could present counts, site grants and health through a narrow command interface using WebView2. Rust and Windows build dependencies, sidecar integrity, capability policy and signing increase release work. No Rust toolchain was found on PATH. Defer the UI and evaluate signed MSI or NSIS packaging in a clean VM. Never put enforcement in a renderer. |
| Application adapters | Require an authorized target, a synchronous stop point, bounded input, a way to validate the final edit and destination-specific evidence. New adapters own their semantics. A Git adapter should inspect a staged snapshot and verify the index has not changed. |
| File processing | No untrusted document parsing in this build. Future workers should run at low privilege with no network, read-only input handles, disposable output, Job Object limits, recursion and decompression bounds, and hard timeouts. Fail closed on unsupported or encrypted content. |
| Sanitization and independent verification | Future file operations should create a separate copy, preserve the original and use distinct structural readers, text extraction and rendered/OCR inspection. Review the license of each implementation. Reject ambiguous output. Current text verification checks literal survival and repeats all three detectors. Shared blind spots can remain. |
| Verification | Python unittest for policy and framing, Playwright with a real unpacked extension and controlled HTTP receiver for enforcement, separate manual checks per third-party editor. Evidence lives under [evidence](evidence/). |
