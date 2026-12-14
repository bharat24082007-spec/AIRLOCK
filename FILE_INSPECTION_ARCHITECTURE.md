# File inspection architecture

[PURIFY](SANITIZATION_ARCHITECTURE.md) uses inspection reports, snapshot identity and exact source offsets. Parser, preview, build and verification jobs now drop to [Low Integrity](PARSER_ISOLATION.md).

[Viewer](xray/app.py) → [controller](xray/controller.py) → disposable [parser](xray/extract.py) → local [detector worker](xray/worker.py) → integrity recheck → masked report and activity update.

The viewer processes one item at a time off the Tk thread. The controller validates a path, opens read-only, hashes the snapshot and starts a SQLite event before parsing. It sends bytes and a restricted suffix hint through anonymous pipes. The parser receives no selected path. Failures kill or discard that job. The separate reusable detector job invokes the same `Pipeline.scan` with `local://file` and `inspect`. It does not use a browser port, clipboard or user destination. Its lifetime ends on failure or application close.

## Identification and extraction

Signature checks cover PDF, JPEG, PNG, TIFF, WebP, ZIP and compound Office. ZIP directory checks and parser validation refine recognition. Known binary families and unexpected NULs are refused. The parser compares known suffixes with observed types. It cannot disambiguate all polyglots, encodings or damaged headers. The [file/libmagic project](https://github.com/file/file) offers broader identification. A native Windows port, a maintained magic database and another untrusted-input parser would still require format-specific validation. This build uses a small local classifier.

TXT, JSON, YAML, TOML, INI, ENV, Python, JS, TS, Java, C/C++, shell, SQL and logs use plain text. No interpreter is invoked. UTF-8, UTF-8 BOM and BOM-marked UTF-16 are supported. Replacement decoding marks partial coverage. Standalone XML uses DTD-free parsing plus source, text and attribute passes. Only source lines represent physical XML lines. Lines in OCR and structured fragments are relative to extracted text.

Gitleaks 8.30.1, Presidio Analyzer 2.2.366 with spaCy 3.8.21 and en_core_web_sm 3.8.0, and AIRLOCK contextual rules receive nonempty fragments. Chunks use at most 12,000 characters and 16,000 UTF-8 bytes with 256 characters of overlap. Segmentation marks partial coverage. Duplicates across distinct representations are possible. Detection stops at 400 chunks or 500 hits. [Resource boundaries](PARSER_SECURITY.md) also apply.

## Report and persistence

A random scan ID links status, size, format, SHA-256, integrity, elapsed time, engine observations, issues, tree and OCR records. Each finding carries scan ID, format, original digest, completeness, category, detector, version, rule, severity, confidence basis, hidden evidence, location, remediation and duration. Detection times cover the relevant chunk. Structural times cover the parse. Locations can include page, object, member ordinal, field, frame, sheet, cell, node or line. OCR confidence is a separate measurement.

SQLite stores one event per started inspection with origin `local://file` and action `inspect`. The terminal update replaces started with status, risk, category and detector labels, health and latency. The checks row carries integrity. Hidden metadata is a summary label for selected fields. Failure before hashing or event creation may leave no row. A failed terminal write can leave started. Deletion during a scan does not recreate the row. The ledger is shared with browser activity and uses its retention setting. No selected path, document hash, text, member name or report is persisted by this code.
