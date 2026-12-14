# Windows isolation and deployment

## Scope and decision

On Windows 11 x64 build 26300 the Phase 7 low-integrity parser, build, preview and verifier probes could read an unrelated generated file and reach loopback. Each denied writes and child creation. The detector allowed reads, writes, children and loopback. UI flags were 7 for the four restricted jobs and 0 for detection. Dependency reads succeeded. Job limits and low integrity alone did not address these observations.

Use Windows [AppContainer profiles](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer) and [process creation attributes](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute) for a package identity with zero requested capabilities. A separate local account would require credential and service management. A VM would add startup and transfer overhead. Neither alternative was benchmarked. No elevation, loopback exemptions, shared home-directory grant or firewall modifications are required.

1. [Setup](scripts/stage.py) copies new versioned images under `%LOCALAPPDATA%\AIRLOCK-Tools-v1`. There are separate images for the Go bridge, CLI, NLP and file runtime. Four file SIDs share read/execute permission on the file image. Other profile grants are image-specific. Copies are hash-compared and reparse sources rejected. A small current marker is replaced per image after copying.
2. [Launcher](engine/container_win.py) fixes the executable, working directory and minimal environment. The only inherited child handles on its explicit list are input, output and null stderr. It creates the process suspended with the package SID, assigns a kill-on-close one-process job, checks TokenIsAppContainer, package SID and zero capability entries, then resumes. Failure closes resources and refuses the operation. Python starts isolated with `-I -B -S` and explicit local packages.
3. Input is sent only after launch checks. File workers receive bounded bytes without original paths. The controller owns identity and publication. Runtime nonce checks reject stale replies. Model and binary launch failure cannot fall back to an unrestricted detector.

## Observed access and resource limits

[Actual results](evidence/phase8/budget.txt) from [isolation.py](tests/isolation.py) and a [test-only substitute](tests/probe_windows.go) use the same token and job launch configurations. Seven unrestricted controls succeeded on every operation, including a byte read from the role dependency, generated file read, new file creation, modification, unrelated directory enumeration, child process, loopback and private-interface TCP. Each isolated run could read the dependency and failed every other operation. Both ephemeral servers were on this computer. These are connection attempts with no application payload. No third-party destination, internet routing, IPv6 or remote LAN host was tested.

|Role|Dependency probed|Denied checks|Private commit over limit|
|---|---|---:|---|
|Parse|English OCR data|7/7|Refused|
|Preview|English OCR data|7/7|Refused|
|Build|English OCR data|7/7|Refused|
|Verify|English OCR data|7/7|Refused|
|Presidio|NLP entry point|7/7|Refused|
|Gitleaks bridge|Bridge executable|7/7|Shared detector job configuration only|
|CLI|CLI executable|7/7|Shared detector job configuration only|

A first Go memory-test build returned access denied and produced no valid result. A separate Python control tested small and 1,537 MiB private allocations without writing those pages. The unrestricted control succeeded and the five tested profiles refused the large request with Windows error 1455. A pagefile-backed shared section of the same size **mapped successfully** in each. This is a resource-exhaustion risk. Private commit limits are not a bound on all mappings. The two Go identities were not separately exhausted. No per-role CPU saturation test. File decoder and detector framing tests, forced deadline and fresh parser recovery in 522 ms passed. The substitute adds read/execute permission only to its disposable binary. Functional tests load the actual dependencies separately.

The tested access properties passed. Gate C remains incomplete for the full requested isolation qualification. These probes cannot certify every path or prevent a worker from returning plausible but false results. Standard [AppContainer isolation](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation) still permits package state, Windows resources and ACLs granting broad app-package access. No LPAC, process mitigation policy, encrypted memory, read-only package state, hostile kernel defense or exhaustive egress test. An adversary with the user's authority can replace the controller, dependencies, markers or policy.

## Lifecycle

Run both setup scripts with workers stopped. Never rotate images during a benchmark or scan. Updates require rebuilding and reopening the extension, native hosts and file UI. The marker switch is per image, with no cross-component transaction. A loader checks bridge and CLI hashes, the Python executable and core DLL against local digests and selected modules against source. The dependency locks and setup checks matter. Transitive DLLs, standard library, OCR data and models are not all rehashed on every launch. The runtime search path and the installation owner remain trusted.

Updates can leave older images, Windows package profiles and private package data. Unregister hosts and close processes before removal. Inventory only the exact installation's recorded GUID names. Retire verified obsolete profiles through Windows DeleteAppContainerProfile and remove only their corresponding images and markers. Deleting the checkout does not remove profiles. There is no automatic garbage collection or complete uninstaller. No AIRLOCK signing identity or signed release. A future package should verify a signed immutable manifest, versioned ACLs, native DLL dependencies and rollback before switching the entire installation together.
