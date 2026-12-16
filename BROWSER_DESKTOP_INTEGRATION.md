# Browser and desktop integration

## Phase 12 observation

LIVE samples the Native Messaging v2 port through a version-bound, volatile proof. Browser installation and registry inspection still report configuration. Controlled receiver and historical application results retain their own scope. [Connection protocol](BROWSER_CONNECTION_PROTOCOL.md)

## Phase 11 integration

Chrome, Edge and the desktop have independent processes. The existing native hosts continue to enforce within their configured browser scope when the desktop window closes. The desktop reads installed binary and native registrations without opening profiles, starting a browser or modifying extension state. A configured registration and matching installed build number do not show that an extension port is connected. Service-worker suspension and browser restart can change connectivity without changing registration. Use the popup for that browser's observed status.

The processes share the per-user SQLite ledger and row retention. The desktop uses short read-only connections for activity and existing write paths for stage receipts. A locked database can prevent a new action or its activity write. Existing browser registration, origins and native messaging v2, v3 and v4 remain separate from the desktop protocol. The desktop reads the installed browser policy when present, with a validated checkout default for a desktop-only installation. The browser requires its usual restart after policy edits. See [browser matrix](INTEGRATION_MATRIX.md) and [protocol evidence](PROTOCOL_TEST_REPORT.md).

GATEKEEPER's desktop manual exports have no destination identity or delivery event. The extension continues independent origin, document and snapshot binding for its qualified attachment path. No Phase 11 real-site transfer is authorized or assumed. [Controlled receiver](UPLOAD_RECEIVER_EVIDENCE.md)
