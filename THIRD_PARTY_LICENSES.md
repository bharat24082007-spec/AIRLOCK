# Phase 16 APEX package

The local package retains the Phase 15 hash-locked distributions and packaged notices. The CycloneDX inventory adds individually hashed native payload files, with a wheel owner or Windows FileVersion resource where available. Wheel ownership identifies the package carrying a binary. Statically linked components still require their upstream build provenance and terms. Keep the setup program, launcher and payload private until [distribution clearance](DISTRIBUTION_CLEARANCE.md) is resolved.

# Phase 11 desktop

CONTROL adds no packages to the deployment locks. It uses the existing CPython and Tcl/Tk runtime, tkinterdnd2 and tkdnd integration, pywin32, Pillow and installed parser runtimes. The existing package rights and notices apply. Tauri, React, Rust and WebView2 are framework candidates only. See [framework comparison](FRAMEWORK_SELECTION.md) and the file runtime inventory below.

## Earlier notices

# Phase 9 · research only

No build or deployed dependency changes. Package metadata moved to 0.9.0-dev. The lab reuses NumPy 2.5.5, psutil 7.2.2 and ONNX Runtime 1.32.0 from the file benchmark environment. The extra Windows Tokenizers 0.23.3 wheel was checked against its PyPI hash and extracted into an ignored, dedicated lab directory with no dependencies. The online Hub helper dependency was omitted for the local from-buffer experiment. This is not a general installation. [Model and license inventory](SEMANTIC_MODEL_RESEARCH.md) and [artifact hashes](MODEL_CARD.md) identify the exact graphs and tokenizers. Apache-2.0 model and tokenizer assets and MIT runtime binaries were not added to the repository. No redistribution clearance for third-party training data is implied.

## Historical notices

# Third-party inventory

## Phase 8

No change to shipped third-party package versions. [Rule names](engine/vendor_ids.py) derive from the pinned Gitleaks 8.30.1 configuration. Preserve the [MIT notice](GITLEAKS_LICENSE.txt). Go builds use verified modules, with the existing license copied at setup. Windows system APIs come from the host. [ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) 1.32.0 was imported only in a disposable benchmark environment. No model weights, additional grammars, binaries or third-party screenshots are distributed in this checkpoint. Redistributing assembled Python images would require an additional dependency and notice review.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Third-party inventory

## Phase 7

No dependency or lock change beyond the project version. GATEKEEPER uses Manifest V3, standard browser File and Web Crypto APIs, Windows job and token APIs and the existing pinned X-Ray and detection stacks. No third-party service scans document contents. The controlled tests retain the phase-specific ExifTool and Poppler comparisons where the existing benchmark needs them.

## Phase 6

No new runtime or npm dependency was added. The existing [nine-package lock](files.lock) supplies pikepdf, pypdfium2, Pillow, tesserocr, lxml, defusedxml, Tk drag and drop and Windows APIs. Low Integrity and handle-based publication also use standard-library ctypes. The input and output readers do not include PyMuPDF. Its AGPL or commercial licensing remains under review.

Lab-only checks used the existing [evaluation pins](benchmarks/file-requirements.txt) including reportlab 5.1.3, piexif 1.1.3, openpyxl 3.1.5, python-docx 1.2.0, python-pptx 1.0.2, XlsxWriter 3.3.6 and psutil 7.2.2. ExifTool 13.64 and [Poppler](https://poppler.freedesktop.org/) pdftoppm 26.11.0 are separately installed command-line tools. Poppler is GPL software. Neither these tools nor their runtime files, fonts, generated corpora or model data are distributed through this repository. Review their actual licenses and notices before any installer bundling.

## Phase 5 · Windows file environment

[Hash lock](files.lock) pins nine Windows-compatible packages for managed CPython 3.12.16. [Setup](scripts/setup-xray.ps1) obtains wheels and the model separately. This source tree does not redistribute those binaries. Preserve the exact license texts and attribution for the shipped build, including transitive native libraries, before packaging.

| Dependency | Role and distribution considerations |
| --- | --- |
| [pikepdf 10.18.4](https://pikepdf.readthedocs.io/en/latest/) | MPL-2.0. Preserve notices and make covered source, including modifications, available when distributing. Review bundled QPDF 12.4.2 and its dependencies. |
| [pypdfium2 5.15.2](https://pypdfium2.readthedocs.io/en/stable/readme.html) | Wrapper Apache-2.0 or BSD-3-Clause. Include PDFium and all bundled third-party notices separately. |
| [Pillow 13.0.0](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | MIT-CMU. Preserve license and review bundled image codecs. |
| [tesserocr 2.13.0](https://github.com/sirfz/tesserocr) | MIT binding, Apache-2.0 [Tesseract](https://github.com/tesseract-ocr/tesseract) 5.5.4 and [English data](https://github.com/tesseract-ocr/tessdata_fast) from 4.1.0. Retain notices including Leptonica 1.87.0 and codec terms. |
| [defusedxml 0.7.1](https://pypi.org/project/defusedxml/) | PSF license. Preserve license and copyright. |
| [tkinterdnd2 0.7.0](https://github.com/Eliav2/tkinterdnd2) | MIT wrapper. Include the bundled TkDND 2.10.3 and Tcl/Tk notices. |
| [pywin32 312](https://github.com/mhammond/pywin32) | PSF terms. Windows process and directory controls. |
| [lxml 6.2.1](https://lxml.de/), [packaging 26.4](https://github.com/pypa/packaging) | BSD-style lxml plus XML dependencies and Apache-2.0 or BSD terms for packaging. Retain applicable notices. |

[RapidOCR](https://github.com/RapidAI/RapidOCR) is Apache-2.0. Its [benchmark environment](benchmarks/file-requirements.txt) uses rapidocr-onnxruntime 1.4.4 with ONNX Runtime 1.32.0, OpenCV 5.1.0.95, fixture writers and psutil. These are separate evaluation dependencies. Review model, codec and font rights before any redistribution. Windows fonts are used locally. Images of private files and the generated corpus are excluded from publication.

[ExifTool](https://github.com/exiftool/exiftool) 13.64 ran separately for the image audit. Check Perl terms and bundled runtime licenses before redistribution. [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) requires an AGPL-compatible distribution or commercial terms. [libmagic](https://github.com/file/file) and [YARA](https://github.com/VirusTotal/yara) have BSD-style terms with separate database or rule review. [ClamAV](https://www.clamav.net/) adds GPL and signature distribution considerations. None is included in the deployed path. This inventory is preliminary. Binary redistribution remains unqualified.

## Phase 3 additions

Context analysis uses Python standard-library modules including tokenize, tomllib and json. No new production package or browser permission. The audit used Google OSV-Scanner 2.7.1 under [Apache-2.0](https://raw.githubusercontent.com/google/osv-scanner/v2.7.1/LICENSE) separately. Its executable is outside this repository.

This source checkpoint contains AIRLOCK code, synthetic examples and lockfiles. It does not redistribute browsers, Python, npm packages, downloaded executables, NLP models or document parsers. This inventory records relevant terms for the evaluated components. Review the exact distributions and include their required notices before shipping any binary bundle.

## Local runtime and build

| Component | Observed version | Terms and role |
| --- | --- | --- |
| [CPython](https://docs.python.org/3/license.html) | 3.15.1 | PSF License Version 2 and component notices. User-installed native host interpreter. |
| [SQLite](https://www.sqlite.org/copyright.html) | Via Python sqlite3 | Deliverable SQLite code is public domain. Local event store. |
| [TypeScript](https://github.com/microsoft/TypeScript) | 6.0.3 | Apache-2.0. Compiler. |
| [DefinitelyTyped](https://github.com/DefinitelyTyped/DefinitelyTyped) | @types/chrome 0.3.10 and @types/har-format 1.2.16 | MIT. Compile-time definitions. |
| [Playwright](https://github.com/microsoft/playwright) and playwright-core | 1.66.0 | Apache-2.0. Browser automation. |
| [Node.js](https://github.com/nodejs/node/blob/main/LICENSE) | 24.22.1 | MIT and bundled component notices. Local build/test runtime. |
| Chrome for Testing, Chrome and Edge | See [test environment](TESTING.md) | Installed or separately downloaded vendor products, subject to their applicable browser terms and third-party notices. Browser APIs do not transfer redistribution rights. |

See [package-lock.json](package-lock.json) for the npm dependency graph and integrity digests. Developer tools are not embedded in the emitted browser scripts.

## Phase 1 runtime additions

| Project | Version and terms | Distribution implications |
| --- | --- | --- |
| [Gitleaks](https://github.com/gitleaks/gitleaks/blob/v8.30.1/LICENSE) | 8.30.1, MIT | Both native programs compile this module. Preserve copyright and permission notices. Setup copies the upstream license. Include notices for all linked dependencies before redistributing locally rebuilt binaries. |
| [Go](https://go.dev/LICENSE) | 1.27.5, BSD-style | Toolchain and standard library terms apply. The complete compiler-selected dependency graph is recorded in [go.mod](native/go.mod) and [go.sum](native/go.sum). |
| [Presidio Analyzer](https://github.com/microsoft/presidio) | 2.2.366, MIT | Preserve license and copyright. Local Python worker. |
| [spaCy](https://github.com/explosion/spaCy) and [English model](https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0) | 3.8.21 and en_core_web_sm 3.8.0, MIT | Retain the framework and model notices and inspect any training-data terms before redistribution. |
| [psutil](https://github.com/giampaolo/psutil) | 7.2.2, BSD-3-Clause | Local resource measurements only. |
| [detect-secrets](https://github.com/Yelp/detect-secrets) and [unidiff](https://github.com/matiasb/python-unidiff) | 1.5.0 Apache-2.0 and 0.7.5 MIT | Optional evaluation environment only. |
| [Semgrep CE](https://semgrep.dev/docs/licensing) and [govulncheck](https://pkg.go.dev/golang.org/x/vuln/cmd/govulncheck) | 1.189.0 LGPL-2.1 and 1.11.0 BSD-style | Developer checks. The rules used here are in the repository. |

The [Python runtime lock](requirements.lock) contains artifact hashes for 54 resolved packages. The pinned English wheel is installed separately. Third-party distributions, including scientific libraries and any bundled native components, require review of their individual notices. This checkpoint builds locally and does not include a redistributable binary bundle or a complete packaging notice set.

## Separate Phase 0 lab

* [Gitleaks](https://github.com/gitleaks/gitleaks) 8.30.1 and [Presidio](https://github.com/microsoft/presidio) Analyzer 2.2.366 are MIT-licensed projects. The lab downloader retains the Gitleaks license next to the executable.
* [Bandit](https://github.com/PyCQA/bandit) 1.9.4 and [pip-audit](https://github.com/pypa/pip-audit) 2.10.1 are Apache-2.0. [uv](https://github.com/astral-sh/uv) 0.13.15 offers Apache-2.0 or MIT. The lab interpreter is CPython 3.12.16.
* The [lab environment list](research/lab-requirements.txt) records all 72 resolved Python distributions. Their individual license files control each package. No blanket license or redistribution clearance is asserted for the environment.
* [Technology review](RESEARCH.md) records licenses and concerns for evaluated alternatives, including copyleft PDF tooling and separately licensed analysis rules. OWASP guidance is linked as reference material. No vendor rule collection is bundled.

No license for AIRLOCK itself is selected by this inventory.
# Phase 15 LAUNCHPAD package

The local package includes the CPython and Tcl/Tk distribution notices, pinned wheel metadata and license files, upstream Go module notices where provided, and the Inno Setup and Gitleaks notices. The packaged SBOM records actual wheel archives and Go build inputs. The compiled native libraries inside wheels, upstream support binaries and redistribution terms still need artifact-by-artifact review before a public binary release. [Runtime distribution](RUNTIME_DISTRIBUTION.md) · [Packaged SBOM](SOFTWARE_BILL_OF_MATERIALS.md)
