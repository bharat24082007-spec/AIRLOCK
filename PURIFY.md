# PURIFY · 0.6.0-dev

Use [installation instructions](README.md#install-and-launch). Launch with `.\scripts\xray.ps1`. Choose only files you own or have permission to transform. Do not use identity documents, authentication features, signed records or actively hostile files.

1. **Inspect** a local file in X-Ray. Review masked findings, locations, structural clues, inspection status and integrity. Files above 4 MiB can be inspection-only. If the original changes, start a fresh inspection.
2. **Select** the row and open **PURIFY selected**. The mandatory changes for that output format appear above the preview. Cancel if you need any of those components preserved. Structural removals are bundled. There is no field-by-field EXIF or PDF preservation mode.
3. **Choose removals**. Use the list for supported text spans, ZIP entries and eligible Word comments. Draw rectangles on original pixels or enter bounds and press Enter. Select a region to adjust or remove it. Ctrl+Z undoes changes. OCR suggestions are word positions. Select individual boxes and inspect their alignment. Check every PDF page. Enter an optional exact target for a local normalized content check. It is masked in the control and excluded from receipts.
4. **Review plan & verify** or use Ctrl+Enter. Review exclusions, counts, pages, required groups, output type, cap and losses before approving. Processing is asynchronous. Cancel stops active work at checkpoints. Close and reopen the workspace to change an approved plan.
5. **Compare** the actual candidate and original. Extracted excerpts for nonvisual formats are limited and can reveal private text. Choose Reveal local excerpts to compare them privately before exporting. Check both summaries, remaining hits, size and any omissions. Archive numbers follow central-directory order and may change after removal.
6. **Export verified copy** only after visual review. Choose a new local path with the displayed suffix. If export fails, recheck the source and start again. **Save receipt** creates a separate local JSON or readable text file. See [receipt fields](VERIFICATION_RECEIPTS.md).

| Family | Approved changes | Important exclusions |
| --- | --- | --- |
| JPEG, PNG, WebP, TIFF | Rebuild as PNG without metadata. Optional region replacement | Single frame and supported color modes only |
| PDF | Rebuild all pages from rendered pixels. Optional selected rectangles | Search and interactivity lost. Signatures, encryption and certain complex structures refused |
| DOCX, XLSX, PPTX | Remove core and custom property values and package thumbnails. Optional supported Word comments | No worksheet, cell, formula, tracked change, notes or slide editing |
| Text | Selected source offsets become `AIRLOCK_REMOVED` | No multiline selections or arbitrary source execution |
| ZIP | Exclude selected top-level entries or sanitize detected text inside a top-level member | Retained members limited to supported text and bounded nested ZIP |

## Text constraints

[Text transformer](xray/clean_text.py) preserves UTF-8, UTF-8 BOM or BOM-marked UTF-16, including byte order and unchanged line breaks. It checks JSON with duplicate-key rejection, TOML via [tomllib](https://docs.python.org/3/library/tomllib.html), INI via ConfigParser, safe XML and Python via AST parsing. YAML and ENV support a narrow flat mapping grammar. TXT and LOG have no general syntax validator. Other programming languages remain inspection-only. Syntax validation cannot prove application behavior. Replacing secrets can disable access until legitimate configuration is restored.

Only physical source offsets are eligible. Some detectors select an entire phrase or URI. Review output carefully. Multiple overlapping selections are rejected. A value repeated elsewhere can prevent a selected edit from passing. Placeholders can still trigger warnings. Only the new copy is intended for further review.
