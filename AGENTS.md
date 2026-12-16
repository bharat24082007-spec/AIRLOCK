# AIRLOCK engineering guide

Work inside the AIRLOCK repository. Keep personal browser profiles, unrelated projects and user data untouched. Use version `0.16.0-dev` on APEX. Preserve LAUNCHPAD, PRISM, PROVING GROUND, FORTRESS and CONTROL development history at `0.15.0-dev`, `0.14.0-dev`, `0.13.0-dev`, `0.12.0-dev` and `0.11.0-dev`.

## Development

* Keep Python detection code independent of the browser and storage. Use typed functions, parameterized SQL, fixed event fields and deterministic offline fixtures.
* Use strict TypeScript and local scripts for Manifest V3. Keep origin configuration consistent across the manifest, worker, listener and native registration. Avoid adding permissions without a specific tested need.
* Never move a paste cancellation after an await. Validate focus, field, selection, operation identity and final result. Preserve failure reporting when the scanner or audit store fails.
* Do not add raw payload logging, provider validation, global input monitoring, scanner networking or production test events. Keep test-only fixtures and dependency experiments separate from the deployed path.
* Describe a new adapter's stopping point and failure modes before claiming coverage. Reproduce on a controlled receiver and report any real application test separately.
* Update the threat model, privacy notes, known limitations and change log when their claims change. Use synthetic samples in issue reports, screenshots and traces.

## SENTINEL

Keep text proposals separate from eligibility. Require independent full-mask replay and a complete rescan. Do not infer that the output contains no secrets. Keep synthetic model experiments outside the deployed host. Phase 9 data is retired to regression. Keep human review and release gates explicit.

## VAULT

Keep drafts and confidential values in the extension-owned editor and dedicated local port memory. Bind full-mask verification and one-use approval to the current draft, policy, selections and output bytes. Persist fixed activity stages only. Require explicit local export or clipboard copy. Keep website handoff outside the composer.

## PURIFY

Keep transformations opt-in, snapshot-based and separate from verification. Do not expose output paths to workers. Require explicit plan approval, independent checks, original identity revalidation, exclusive publication to a new name and a second user decision. Never release partial, unsupported, failed or cancelled results. Keep receipts private by default. Test disk reopens, races, altered candidates and cancellation before claiming verified removal. Low Integrity and jobs do not guarantee read or network isolation.

## GATEKEEPER

Keep selected originals inside the extension-owned document until the exact approved snapshot is released. Pin the origin, browser tab, document, policy revision, membership, digests and valid operation state. Treat attachment and network delivery as distinct events. Qualify each adapter on a real controlled receiver before claiming coverage. Deploy real-site release only within the independently tested scope. Require specific authorization for live transfer. Keep v3 file traffic separate from the v2 clipboard connection. Persist stage labels and opaque IDs only.

## Acceptance

For APEX, qualify the actual installed package with synthetic inputs and distinguish installed, source-fixture and independent clean-host evidence. Preserve the previous compatible release and user data through updates and failed readiness. Coordinate maintenance through AIRLOCK's own process and file records. Report exact locked resources and refuse unowned cleanup. Keep unsigned binaries private while publisher authentication or redistribution obligations remain unresolved. Report the college demonstration, binary distribution and production dispositions independently. [APEX scope](APEX.md)

For LAUNCHPAD, build and exercise the per-user installer and installed entry points with synthetic data. Verify the full candidate inventory and worker readiness before selecting the release. Preserve policy, activity and exports across upgrades. Keep browser registration optional and scoped to AIRLOCK-owned entries. Record workstation installation, independent clean-host evidence, offline operation, accessibility and publisher authentication as separate gates. [LAUNCHPAD scope](LAUNCHPAD.md)

For PRISM, exercise the actual desktop shell and all five Expo steps with the managed Windows runtime. Keep Expo in its dedicated temporary controller and ledger, fixed synthetic fixture and fixed output names. Keep transformation approval and export approval separate. Review real, synthetic-only captures before publication. Report keyboard, contrast, display scaling, UI Automation and human screen-reader results independently. [PRISM scope](PRISM.md)

For CONTROL, run the Windows desktop and IPC checks in [DESKTOP_TEST_REPORT.md](DESKTOP_TEST_REPORT.md). Keep desktop-selected originals and drafts in operation memory. Use only the fixed local controller, preserve independent verification and exclusive publication, and report browser registration, live connection and receiver qualification independently.

For FORTRESS, use a complete compatible worker generation. Report local inventory checks separately from publisher authentication. Retain first-pass and retry evidence separately. Keep high-commit and package-state qualification bounded to approved disposable environments. [FORTRESS scope](FORTRESS.md)

Prepare tools with `.\scripts\setup.ps1` and `.\scripts\setup-xray.ps1`. For PURIFY run [the benchmark](SANITIZATION_BENCHMARK.md), verification, isolation and UI checks. For file changes run the parser, UI and generated file checks in [TESTING.md](TESTING.md) and [FILE_BENCHMARK_REPORT.md](FILE_BENCHMARK_REPORT.md). Run `npm.cmd ci --ignore-scripts`, `npm.cmd run build`, `npm.cmd test`, `npm.cmd run test:browser`, `npm.cmd run bench`, `npm.cmd audit` and `git diff --check`. See [TESTING.md](TESTING.md) for prerequisites and optional lab checks. Inspect redacted scanner findings. Never suppress a category to obtain a green check.

Pin detector versions, verify hashes and review all build and runtime dependency changes. Preserve the Phase 0 matcher as a baseline. Report the effect of rule changes using the development set. Reserve new held-out cases for independent evaluation and record performance and category misses.

For enforcement changes, require a trusted paste through the real extension and host, a committed decision, correct final field state, a positive receiver control, absence of blocked canaries in received requests and tested storage, and an explicit failure-path result. Record versions and measurements from the actual run. If a gate fails, retain the failure and state the scope that remains unverified.

## Mandatory GitHub publication from Phase 5 onward

For each tested stage, record its scope, inspect the exact tree, index and reachable history with the actual Gitleaks CLI and verify the resulting branch reference on GitHub. Record first-pass and retry outcomes separately. Use only the existing public AIRLOCK repository and a repository- or invocation-scoped GitHub CLI credential. Never force-push, rewrite checkpoints or bypass secret scanning. Keep external evaluation and production release dispositions explicit in any experimental checkpoint annotation.

For every completed phase verify the local history and earlier tags, GitHub CLI version, user-controlled authentication, permissions and the existing public repository `bharat24082007-spec/AIRLOCK`. Check remotes, fetch before publishing and reconcile divergence without rewriting history. Scope credential setup to this repository or invocation. Run the full acceptance suite, security review and redacted Gitleaks scans on the tree, index and all history to publish. Review all findings, metadata, binary rights, evidence, logs and screenshots for privacy. Never publish sensitive history or bypass push protection. Stop publication and report blockers if anything is unresolved.

Review the diff, update documentation, CHANGELOG.md and ROADMAP.md. Commit locally and annotate the phase tag after controlled acceptance. Push only the verified branch and checkpoint tags to the verified repository. Never force push. Verify the remote branch SHA, tag object and peeled commit with Git and GitHub CLI and confirm a clean working tree. Report local and published status independently. See [workflow](GITHUB_WORKFLOW.md).
