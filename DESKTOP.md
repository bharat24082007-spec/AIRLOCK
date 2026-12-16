# AIRLOCK PRISM for Windows

AIRLOCK 0.14.0-dev runs as an experimental Windows x64 desktop application with a native Tk window and a separate local controller. Use a standard Windows account and synthetic data. Production deployment remains blocked. [PRISM](PRISM.md) · [FORTRESS history](FORTRESS.md)

From a reviewed checkout, use PowerShell 7 and 64-bit Python with SQLite. Install the existing locked runtimes and launch the desktop application. Browser build and registration are optional for desktop use.

```powershell
.\scripts\setup.ps1
.\scripts\setup-xray.ps1
.\scripts\control.ps1
```

For foreground development, launch `$env:LOCALAPPDATA\AIRLOCK-Tools-v1\xray\Scripts\python.exe` with `-I -B desktop/main.py`. The running build uses managed CPython 3.12.16, the locked file runtime and one compatible worker generation. The development binaries are unsigned. [Runtime update and rollback](ATOMIC_RUNTIME_UPDATES.md) · [Third-party notices](THIRD_PARTY_LICENSES.md)

Use the workspace buttons, Ctrl+K or Alt+Left and Alt+Right. The file routes share the current inspection batch. Choose or drop local files, select a report, and review its status, findings, metadata and provenance. PURIFY and GATEKEEPER open a local modal workspace for review and require a new filename on export. VAULT keeps drafts in memory and uses a separate single-use handoff for each copy, save or receipt. [Workspace guide](WORKSPACE_GUIDE.md)

See [actual results](DESKTOP_TEST_REPORT.md) and [release limits](LIMITATIONS.md) before using the development build.
