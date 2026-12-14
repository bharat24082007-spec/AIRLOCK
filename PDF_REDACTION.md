# PDF removal and review

## Design choice

[PyMuPDF redaction APIs](https://pymupdf.readthedocs.io/en/latest/classes/page/redaction.html) can remove selected text, image pixels and overlapping graphics using different policies. [Licensing](https://pymupdf.readthedocs.io/en/latest/about.html) and the need for reliable validation of clipped or rotated glyphs, Unicode, vector geometry, optional layers, reused objects, forms and annotations led to deferring layout-preserving editing. No PyMuPDF code is shipped. [pikepdf sanitizers](https://pikepdf.readthedocs.io/en/latest/api/sanitize.html) can remove particular actions and attachments. Such operations alone cannot erase visible text or reliably address past revisions.

PURIFY provides **one flattened privacy export**. The user approves the full structural loss group, with or without selected visible rectangles. There is no selective preservation of links or selectable text. Ordinary PDF inspection is separate.

## Supported subset and losses

Strict pikepdf open, unencrypted document, 1–12 pages, up to 8,000 objects, at most 12 million total rendered pixels and at most 10,000 per side. Detected signature indicators, permissions dictionaries, optional content groups, portfolios and XFA are refused. There is no authenticity validation. Exclude official identity and signed documents regardless of detection.

PDFium renders pages at double point dimensions with annotations disabled. No JavaScript environment is initialized. Only RGB samples after selected rectangle replacement enter a brand-new pikepdf document. Each page references a single Flate-compressed image and a short drawing stream. Source dictionaries, text layers, metadata, thumbnails, private data, actions, bookmarks, attachments, annotations, source streams and earlier revisions are discarded. The output loses search, copyable text, links, forms, semantic accessibility and original resolution. Rasterization can change colors and size. Content already painted into the visible source remains unless explicitly removed.

## Covered-text workflow

For a user-owned document, an X-Ray render discrepancy is a reason to review the corresponding page. Select the intended region including padding, provide a known target if available, approve flattening and compare the actual output. Hidden strings are not displayed automatically. The writer never edits a source revision or adds a removable overlay.

[Verification](xray/verify_visual.py) checks a single revision, strict catalog and page resource keys, object count, stream instructions, exact decompressed RGB bytes, absence of extracted text and attachments, page geometry, a second PDFium render and local OCR. The reader compares decoded and rendered pixels to an independently constructed expected raster. [Poppler](https://poppler.freedesktop.org/) adds a separate rendering check in the lab. Missing OCR confidence or unresolved required checks prevent export. Failure to detect an unknown string is no evidence of its absence. No arbitrary PDF or hidden-object recovery guarantee is made.
