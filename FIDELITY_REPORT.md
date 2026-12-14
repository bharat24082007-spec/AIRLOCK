# Fidelity and independent checks

[Independent lab results](evidence/phase6/fidelity.json) cover all 242 exported copies from the [258-file run](evidence/phase6/final.json). [Reproduction](SANITIZATION_BENCHMARK.md) uses separate test dependencies. Source and output digests matched all 242 receipts. No assertion failed and no tested residual marker yielded a known false pass. These are checks against a limited corpus.

| Group | Observed preservation and change |
| --- | --- |
| 100 text files | Decoded content matched the original with only the intended value replaced. Runtime verification also compares encoding and BOM. Line breaks were preserved. |
| 40 images | 9,504,000 decoded pixels matched the expected orientation-normalized and redacted rasters, including all outside-region pixels. Two originals changed orientation. ExifTool 13.64 reported none of the requested private fields in any output. |
| 36 PDFs | Each reopened as one page with a 620 × 240 point media box. Poppler 26.11.0 produced 1240 × 480 renders with black region interiors and visible retained content. Maximum mean absolute channel error across the retained footer strips was 2.4632 on a 0–255 scale. Six originals contained incremental revisions. |
| 10 DOCX | python-docx reopened all copies. Main, header and footer paragraph text matched. Both selected standard comment parts were absent. |
| 10 XLSX | openpyxl reopened all copies. Sheet names, hidden states, cell values and defined-name formulas matched. This does not test recalculation or every dependency. |
| 10 PPTX | python-pptx reopened all copies. Slide text, visibility and notes matched. Test packages omitted unsupported binary printer settings. |
| 36 ZIP | Expected member counts and unaffected bytes matched, including 18 intact nested archives. Twelve packages replaced an assignment and 24 excluded its member. |

The image generator's PNG indexes were even, so the main sample had zero alpha images. An additional [RGBA safety test](tests/purify_checks.py) verified preservation of a partially transparent pixel and replacement with opaque black. The same test intentionally redacted the wrong area first. The target survived OCR and the verifier refused it. A second control left a repeated text secret elsewhere. That candidate was also refused. [Execution evidence](evidence/phase6/safety.txt) includes both.

The PDF lab comparison uses [Poppler](https://poppler.freedesktop.org/) for a reader separate from the production PDFium and QPDF stack. It checks selected strips and an interior area. The product also checks every decoded raster sample against its expected PDFium rendering. These results do not establish identical output from all viewers. The PDF copies are image-only and cannot preserve search, accessibility, signatures, selectable text or form behavior.

The additional reader checks run on generated outputs after publication to the private lab directory. They do not run on users' documents. Human review is still necessary for retained values, semantics and layout.
