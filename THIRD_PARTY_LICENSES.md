# Third-party inventory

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

## Separate lab

* [Gitleaks](https://github.com/gitleaks/gitleaks) 8.30.1 and [Presidio](https://github.com/microsoft/presidio) Analyzer 2.2.366 are MIT-licensed projects. The lab downloader retains the Gitleaks license next to the executable.
* [Bandit](https://github.com/PyCQA/bandit) 1.9.4 and [pip-audit](https://github.com/pypa/pip-audit) 2.10.1 are Apache-2.0. [uv](https://github.com/astral-sh/uv) 0.13.15 offers Apache-2.0 or MIT. The lab interpreter is CPython 3.12.16.
* The [lab environment list](research/lab-requirements.txt) records all 72 resolved Python distributions. Their individual license files control each package. No blanket license or redistribution clearance is asserted for the environment.
* [Technology review](RESEARCH.md) records licenses and concerns for evaluated alternatives, including copyleft PDF tooling and separately licensed analysis rules. OWASP guidance is linked as reference material. No vendor rule collection is bundled.

No license for AIRLOCK itself is selected by this inventory.
