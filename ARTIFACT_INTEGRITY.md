# Artifact integrity

`SHA256SUMS.txt` identifies the final installer, launcher, payload manifest and CycloneDX SBOM. Use PowerShell `Get-FileHash -Algorithm SHA256` to compare each delivered file. The package embeds the expected payload manifest digest. Its inventory includes each staged file and required directory. FORTRESS maintains independent generated worker inventories and checks pinned executable, model, code and launcher sidecars before selecting them.

A digest comparison establishes consistency with the supplied list. Publisher identity depends on an independently trusted signature and channel. [Signing status](SIGNING_STATUS.md)
