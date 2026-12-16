# Desktop architecture

```mermaid
flowchart LR
    A[Native Tk window] -->|Inherited pipes| B[Desktop controller]
    B --> I[X-Ray Inspector]
    B --> P[PURIFY Operation]
    B --> V[VAULT Session]
    P --> G[GATEKEEPER decision]
    I --> W[Existing AppContainer roles]
    P --> W
    V --> W
    B --> S[Shared SQLite ledger]
    N[Browser native hosts] --> S
```

The controller owns reports, file operation state and private verification. The Tk presentation reuses the trusted X-Ray and PURIFY widgets and translates explicit picker, drop, approval and save gestures into bounded operation calls. The authoritative file, detector and composer logic remains in the original modules. The presentation decodes only the existing verifier-controlled preview pixels and displays plain text, including excerpts only when deliberately revealed.

GATEKEEPER in the desktop uses the same verified-copy report review and strict decision function before allowing a manual copy. Independent verification, source identity checks, exact digest and the normal PURIFY publication step still apply. The desktop controller has no tab or origin transfer privileges. See [browser coexistence](BROWSER_DESKTOP_INTEGRATION.md).

The separate model-session review identified cancellation, report identity, policy drift, stale approvals, publication ambiguity and shared ledger semantics. Changes made in response include concurrent cancellation input, authoritative controller-held reports, policy invalidation, one-attempt desktop file publication and read-only history. Human security auditing is pending.
