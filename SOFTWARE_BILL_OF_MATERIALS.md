# Packaged software bill of materials

APEX retains 136 package and tool records and adds 261 native payload-file records to the delivery SBOM. Each native record carries a payload-relative name and SHA-256. Wheel ownership and Windows FileVersion resources are included when present. The private import review complements that inventory with PE imports. Static and runtime-loaded dependencies require further provenance. [Distribution clearance](DISTRIBUTION_CLEARANCE.md)

The build emits `airlock.cdx.json` from the actual Python distribution metadata, the exact hash-verified wheel archives used, the Go modules observed in the built executables and the pinned runtime inputs. It emits `payload.json` for the full installed file inventory. Windows and the .NET Framework provide host services. The TypeScript compiler, Node, Git, uv and the Go compiler are development tools.

The local delivery records 136 CycloneDX 1.6 components. The installer is 123,479,516 bytes and its launcher is 24,576 bytes. [Artifact checksums](evidence/phase15/SHA256SUMS.txt)

The SBOM and payload inventory support component review. Native code embedded in wheels and static libraries still needs complete upstream provenance, vulnerability and redistribution mapping before public distribution. Review bundled notices alongside [third-party license notes](THIRD_PARTY_LICENSES.md) and [the audit](INSTALLER_TEST_REPORT.md).
