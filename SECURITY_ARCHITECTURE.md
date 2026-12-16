# FORTRESS security architecture

| Component | Boundary and sensitive data |
| --- | --- |
| Manifest V3 | The content script handles supported trusted paste and submission gestures. The service worker validates sender origin, frame, document, operation and replies. Browser v2 clipboard, v3 file and v4 composer protocols have separate lanes. |
| Native Messaging | The registered fixed host checks the extension caller, pinned origin and frame limits. Scans require the audit decision to commit before eligible release. A port observation carries a browser label, ephemeral request IDs and proof fields. |
| Desktop | Tk and the private inherited-pipe controller run in the same user account. Tk owns focus and native dialogs. The controller owns operations and audit decisions, reads selected files using the broker, and releases reviewed outputs through fixed commands. |
| Local workers | Fixed Python, Go, OCR and parser images process hostile bytes. AppContainer SID and capability checks, explicit inherited handles, Jobs, deadlines and byte limits reduce access and resource use. Worker replies are untrusted. |
| PURIFY and VAULT | A candidate is independently checked against selected removals. Policy and operation identity bind approval. Windows clipboard and file publication have distinct commit and failure boundaries. |
| GATEKEEPER | The extension owns selected originals until approval. Exact-byte attachment and receiver delivery are distinct. Desktop manual export has no website identity. |
| Store | SQLite stores retained activity stages, opaque IDs and fixed fields. Audit availability can prevent actions or yield an explicit failure stage. |
| Setup and release | Hash locks and image inventories check local dependency consistency. The checkout, trust roots, same-user runtime installers and GitHub account remain in the trust base. |

See [worker limits](WORKER_RESOURCE_ISOLATION.md), [file publication](TRUSTED_FILE_BROKER.md), [runtime integrity](RUNTIME_INTEGRITY.md) and [release workflow](GITHUB_WORKFLOW.md).
