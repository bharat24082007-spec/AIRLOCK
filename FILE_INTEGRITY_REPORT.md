# Original file integrity

[Controller](xray/controller.py) opens the selected local file for binary reading. It captures size, SHA-256, device, file ID and modification time. The disposable worker gets snapshot bytes. Decoded images, OCR buffers, rendered pages and archive members are working copies in process memory. The UI report is separate, and the ledger retains only an integrity label. There is no file output, automatic repair, in-place removal or sanitized copy.

After inspection, a second read recomputes the digest and identity. A mismatch yields changed. Failure to reread yields unverified. Either downgrades an otherwise complete report. Cancellation can skip this pass. Oversized sources can be hashed without parsing if the deadline permits. A denied input may have no digest. A changed source invalidates decisions about its current contents.

[Scorer](benchmarks/files.py) independently hashed each input before invoking the controller and checked both returned digests and its verified result.

| [Final run](evidence/phase5/final.json) | Unchanged |
| --- | ---: |
| Text | 80/80 |
| Images | 32/32 |
| PDF | 25/25 |
| DOCX / XLSX / PPTX | 10/10 each |
| ZIP | 24/24 |
| Guard cases | 20/20 |

**211/211** matched, including unreadable and limited files. A separate [external edit test](tests/xray_checks.py) changed its own generated input after hashing. AIRLOCK returned changed and partial, with different digests. [Test results](evidence/phase5/parser.txt) also cover cancellation.

This is evidence of byte identity at two observations. It cannot detect every change followed by restoration, lock the file against later edits, prevent changes to access time or attest to independent filesystem metadata. No permanent redaction has been verified.
