# Build LAUNCHPAD

Use Windows 11 x64 and PowerShell in the repository. Prepare the development tools with the existing setup scripts and install the locked Node dependencies with `npm.cmd ci --ignore-scripts`. Run `installer\build.ps1 -Build launchpad`. Each build uses a new ignored output directory under `.local`.

Assembly uses the pinned Python Build Standalone install-only archive, the local rebuilds from the verified Go dependency graph, hash-locked Windows wheels, the pinned spaCy model and pinned Tesseract English data. The build verifies the Inno Setup download and its Authenticode identity. Node and the Windows Framework compiler run only during the build. The installer includes the compiled extension with its fixed production origin configuration and the desktop's synthetic Expo fixture generator. The installation requires no download.

The build directory contains the installer, Windows launcher, exact payload inventory, CycloneDX SBOM and `SHA256SUMS.txt`. It also contains intermediate packaging inputs. Distribute only specifically cleared artifacts. Keep installer logs, runtime data, private paths and build caches outside Git.

For installed acceptance, use the private Python from the active release to run `tests/desktop_e2e.py` and `tests/prism_e2e.py` with distinct output directories. Use the same private Python for the generated X-RAY and PURIFY benchmark runners. Use the independent benchmark interpreter to reopen the exports. Run setup, repairs and uninstall from a runner outside the program directory so the runner cannot lock installed binaries.
