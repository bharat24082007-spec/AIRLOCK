# Independent verification

The [controller](xray/purify.py) drives separate build, verification and inspection processes. Each job request carries an operation ID in the envelope body for PURIFY and a fresh nonce in the transport. [Response validation](xray/wire.py) checks role, nonce, SHA-256 of request bytes, frame length, duplicate JSON keys, expected result shape, size, selection count and output digest. File detection messages are checked for known formats and statuses, locations, bounded lists and supported detector names. The publisher never accepts a worker-supplied destination, decision to release or file handle.

## Status meanings

| Status | Conditions | Export |
| --- | --- | --- |
| VERIFIED_FOR_SELECTED_REMOVALS | Required transformation checks, source recheck and complete output inspection succeeded | Requires separate approval and disk verification |
| PARTIALLY_VERIFIED | Required coverage incomplete, for example OCR confidence below 65 | Disabled |
| FAILED | Residual target, worker failure, contradictory reply, stale plan or failed disk checks | Disabled |
| UNSUPPORTED | Refused feature, incompatible selections, changed source or invalid destination | Disabled |
| CANCELLED | Cancellation observed before publication | Disabled |

Input eligibility can also stop the workflow before candidate generation. Restart from inspection after a changed original. Some inaccessible inputs have no operation ID.

## Check boundaries

* [Images and PDFs](xray/verify_visual.py) are parsed again. The verifier independently paints the expected pixels, compares complete rasters and checks structural allowlists. PDF object inspection uses pikepdf and rendering uses PDFium. English OCR compares explicit target strings after normalization. A region without a supplied target is verified as replacement of that exact rectangle only.
* [Source replacement](xray/clean_text.py) compares every retained segment with the original, checks placeholders, encoding and syntax, and searches the result for the original selected strings.
* [Office and ZIP](xray/clean_package.py) verification evaluates member sets, preserved data, relationships and expected removals. ZIP replacement targets are checked in supported retained text. A removed member or property is a scoped structural claim. Optional Office target search scans package bytes interpreted as UTF-8 and can miss alternate representations.
* Target normalization uses NFKC, case folding and alphanumeric filtering. This can conflate punctuation, does not understand every serialization and cannot correct OCR substitutions. Very short targets may cause conservative refusals. X-Ray still reports remaining findings. A placeholder may match a credential pattern.
* The disk copy is reopened by the controller before rename. SHA-256 and bytes must match the already inspected candidate. The independent format verifier runs again on the reopened copy. A target failure cannot be overridden in the UI.

The workers share some input readers and installed libraries. Common parsing defects, a malicious same-account process and forged yet schema-valid analysis remain threats. [Independent lab readers](FIDELITY_REPORT.md) give additional evidence for generated cases. No cryptographic attestation or universal safety verdict is provided.
