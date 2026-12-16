# Supply chain security

Python packages use the hashed detection and file locks. The spaCy and OCR assets have pinned release hashes. The local Go toolchain and archive are pinned. Setup verifies Go modules and builds the bridge and Gitleaks from locked sources. Node tooling uses the npm lock and `npm ci --ignore-scripts`. Phase 12 changes the AIRLOCK version and introduces no new product dependencies. [Third-party licenses](THIRD_PARTY_LICENSES.md)

The development [npm CycloneDX SBOM](evidence/phase12/npm.cdx.json) uses npm 11.19.1 and models five locked build/test dependencies. pip-audit 2.10.1 generated the [detection SBOM](evidence/phase12/detectors.cdx.json) with 54 components and the [file SBOM](evidence/phase12/files.cdx.json) with nine components. Go source dependencies have separate module locks. A release artifact also needs product-level component inventories for interpreters, native libraries, OCR data and models, signed provenance and redistribution review.

Supply-chain tests, versions, retained scanner results and unavailable advisories are recorded in [reliability evidence](RELIABILITY_REPORT.md). A local digest file shares the local write boundary of the installation. [Runtime integrity](RUNTIME_INTEGRITY.md) · [npm SBOM documentation](https://docs.npmjs.com/cli/v11/commands/npm-sbom)
