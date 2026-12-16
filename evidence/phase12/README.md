# FORTRESS development evidence

The [reliability report](../../RELIABILITY_REPORT.md) identifies the workstation, run order, denominators, measured timings and first-pass failures. Raw lab output includes disposable machine paths, opaque local identifiers, scratch database paths and diagnostic metadata. The tracked evidence consists of results reviewed for publication and the three locked dependency inventories.

| Inventory | Scope |
| --- | --- |
| [npm CycloneDX](npm.cdx.json) | Five locked JavaScript build and test packages |
| [detector CycloneDX](detectors.cdx.json) | 54 hash-locked Python detector dependencies |
| [file CycloneDX](files.cdx.json) | Nine hash-locked document and desktop dependencies |

Phase 12 exact-index export, staged diff, generated extension and parent history were examined with Gitleaks 8.30.1, default rules and full redaction. Metadata review found only the six previously reviewed locations for the tracked export and prior history. They are two intentionally invalid benchmark PEM fixtures, the extension's public identity key and three uses of a public tokenizer SHA-256. The generated extension had the same public key match. The staged scan reported no findings. [Earlier scanner dispositions](../phase10/gitleaks.txt)

The full final history scan and remote reference comparison are publication checks. Per-phase acceptance and residual containment limits are tracked in [FORTRESS](../../FORTRESS.md).
