# APEX synthetic evidence

The two reviewed screenshots show the installed APEX Overview and the Expo PURIFY comparison. They show fictional material in a dedicated session. Raw installer and browser profiles, SQLite databases, local paths, working captures and executable artifacts remain private.

| Evidence | Scope |
| --- | --- |
| [Overview](overview.png) and [Expo PURIFY](expo-purify.png) | Actual installed Tk windows with the local runtime ready and a separate reviewed candidate. |
| [Test reports](../../FINAL_TEST_REPORT.md) and [performance](../../FINAL_PERFORMANCE_REPORT.md) | First attempts, corrected attempts and measurements from the source and installed test runs. |
| [Installer results](../../FINAL_INSTALLER_REPORT.md) | Per-user setup, actual installed path, rollback, repair, locked-file refusal and removal. |
| [Audit and blockers](../../FINAL_SECURITY_AUDIT.md) | Source findings, observed outcomes and remaining qualification. |

For source controls use the locked setup and [test guide](../../TESTING.md). For installed checks use the selected private interpreter with `tests/prism_e2e.py` and `tests/desktop_e2e.py`, a distinct private output path for each attempt, and a separate working directory. The stock-extension browser test accepts the selected release root, an existing private output root and `chromium` or `msedge`. Opt in to that browser's installed native registration for the disposable profile. It relies on Playwright's browser binaries and routes its controlled synthetic origin to a local receiver without external website traffic. [Installed browser harness](../../tests/installed-package.mjs)

Publication review used Gitleaks 8.30.1 with full redaction and no disabled rules. The first and reviewed source-index exports each had six previously reviewed digest, public-key and synthetic stubs. Both staged scans were clear. Reachable history after the implementation commit retained those same six findings. The delivery payload had 131 scoped matches from digests, public key material and fixed upstream constants. Bandit reported 13 low results and Semgrep retained the intentional VAULT clipboard handoff on explicit action. The delivery SBOM passed CycloneDX schema validation. [Checkpoint verification](../../CHECKPOINT_RECONCILIATION.md)
