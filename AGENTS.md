# AIRLOCK engineering guide

Work inside the AIRLOCK repository. Keep personal browser profiles, unrelated projects and user data untouched. Use version `0.2.0-dev` for this checkpoint.

## Development

* Keep Python detection code independent of the browser and storage. Use typed functions, parameterized SQL, fixed event fields and deterministic offline fixtures.
* Use strict TypeScript and local scripts for Manifest V3. Keep origin configuration consistent across the manifest, worker, listener and native registration. Avoid adding permissions without a specific tested need.
* Never move a paste cancellation after an await. Validate focus, field, selection, operation identity and final result. Preserve failure reporting when the scanner or audit store fails.
* Do not add raw payload logging, provider validation, global input monitoring, scanner networking or production test events. Keep test-only fixtures and dependency experiments separate from the deployed path.
* Describe a new adapter's stopping point and failure modes before claiming coverage. Reproduce on a controlled receiver and report any real application test separately.
* Update the threat model, privacy notes, known limitations and change log when their claims change. Use synthetic samples in issue reports, screenshots and traces.

## Acceptance

Prepare tools with `.\scripts\setup.ps1`. Run `npm.cmd ci --ignore-scripts`, `npm.cmd run build`, `npm.cmd test`, `npm.cmd run test:browser`, `npm.cmd run bench`, `npm.cmd audit` and `git diff --check`. See [TESTING.md](TESTING.md) for prerequisites and optional lab checks. Inspect redacted scanner findings. Never suppress a category to obtain a green check.

Pin detector versions, verify hashes and review all build and runtime dependency changes. Preserve the Phase 0 matcher as a baseline. Report the effect of rule changes using the development set. Reserve new held-out cases for independent evaluation and record performance and category misses.

For enforcement changes, require a trusted paste through the real extension and host, a committed decision, correct final field state, a positive receiver control, absence of blocked canaries in received requests and tested storage, and an explicit failure-path result. Record versions and measurements from the actual run. If a gate fails, retain the failure and state the scope that remains unverified.
