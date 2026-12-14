# Architecture decisions

[File X-Ray](FILE_INSPECTION_ARCHITECTURE.md) adds an explicit local selection path with its own worker processes. It reuses the detector pipeline and activity store. The browser does not provide files to this path.

The [context engine](CONTEXTUAL_INTELLIGENCE.md) examines transient input and classifies evidence before correlation. [Origin-specific policy](POLICY_ENGINE.md) uses the browser's pinned sender and a local configuration. [Connection controls](NATIVE_SECURITY.md) bound replay memory and request bursts without changing the protocol version.

AIRLOCK 0.5.0-dev checks eligible paste and experimental submission gestures on one selected origin. [Application adapters](APPLICATION_ADAPTERS.md) identify the composer. [The submission shield](PRE_SUBMISSION_SHIELD.md) holds a draft for explicit confirmation. The sequence below describes the paste flow. Enforcement runs in the browser. Detection and SQLite storage run in a per-user Windows native host. The browser never connects to a local HTTP scanner.

```mermaid
sequenceDiagram
    participant P as Paste listener
    participant W as Extension worker
    participant H as Native host
    participant D as Three detectors
    participant E as SQLite
    participant U as Extension UI
    P->>P: Stop browser paste, bind original target
    P->>W: Action ID and bounded text or reject
    W->>H: Protocol v2, request UUID, pinned origin
    H->>D: Run required checks
    D-->>H: Ranges, provenance, completeness
    opt Potential redaction
        H->>D: Rescan replacement
        D-->>H: Verification
    end
    H->>E: Commit decision before reply
    H-->>W: Correlated result
    W-->>P: Validated response
    P->>P: Review if needed, revalidate before insertion
    P->>W: Outcome receipt
    W->>H: New request ID, same action
    H->>E: Conditional transition
    U->>W: Check or read history
    W->>H: Authorized extension-only request
    H-->>U: Via worker, labels and status only
```

### 1. Browser and trust boundaries

[The MV3 manifest](extension/manifest.json) uses nativeMessaging, storage and activeTab. The [build](scripts/build.mjs) verifies the public ID and pins one matching site. The [listener](extension/content.ts) holds operation-local state, stops qualifying pastes immediately and performs guarded text edits. The [worker](extension/worker.ts) trusts browser-supplied sender metadata, bounds outstanding work and separates UI commands from page-side decisions. See [coverage](BROWSER_PROTECTION.md) and [event transitions](EVENT_LIFECYCLE.md).

### 2. Local scanner

The [versioned transport](NATIVE_PROTOCOL.md) uses distinct message and operation IDs. The Python host loads a strict policy, runs [custom, Gitleaks and Presidio checks](DETECTION_ENGINE.md) and commits an audit row before returning the decision. Persistent children receive input via private local pipes. No decision or source cache is maintained. Detector health is tested with real matches and a clean rescan. An incomplete scan supplies no candidate. The port disconnects after 45 seconds idle.

### 3. Integration and storage

[The popup and activity page](extension/panel.ts) request runtime evidence. Ready requires successful registration, version, database, policy and detector checks. In the popup it also requires a response from the pinned site listener. Starting and Recovering distinguish initial and subsequent probes. Disabled tracks the user's setting. Unavailable reflects missing connection or scope. Degraded means a dependency check is incomplete. See [matrix](INTEGRATION_MATRIX.md) for qualification distinct from connectivity.

SQLite has one events row per action ID, a cascading checks record for verification and a settings table for retention. Shared history is capped at 100, 1,000 or 10,000 records. Session counters are local to the extension session. Row latency excludes commit, transport and user think time. No raw value, preview fragment or arbitrary scanner error enters a row. See [privacy](PRIVACY.md) and [security](SECURITY.md).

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
