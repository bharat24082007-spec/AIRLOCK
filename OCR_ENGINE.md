# Local OCR evaluation

[Production code](xray/media.py) uses [tesserocr](https://github.com/sirfz/tesserocr) 2.13.0 with [Tesseract](https://tesseract-ocr.github.io/tessdoc/) 5.5.4 and Leptonica 1.87.0. The Windows binding loads a SHA-256 checked English [fast model](https://github.com/tesseract-ocr/tessdata_fast) from tag 4.1.0. No online model lookup or external OCR API occurs during inspection.

Each parser initializes the model on first use. Automatic segmentation is retried as one block for an empty result below 500 pixels in height. A missing transcript or mean word confidence below 65 marks partial coverage. This threshold is a review policy, without probability calibration. The UI gives counts, times and mean confidence from 0 to 100. Extracted text goes to the detector worker with frame or page, member if applicable, OCR confidence and relative lines. Detector confidence labels have their own meaning. No bounding-box or character-level confidence claim.

## Measured comparison

[Harness](benchmarks/ocr_compare.py) and [results](evidence/phase5/ocr.json) use the same 32 generated rasters, CPU inference, separate initialization and an already decoded RGB input. Similarity is the mean SequenceMatcher ratio.

| Engine | Exact strings | Similarity | Init ms | P50 / P95 / P99 ms |
| --- | ---: | ---: | ---: | ---: |
| Tesseract | 27/32 | 0.9970 | 41.47 | 20.26 / 29.92 / 45.00 |
| [RapidOCR](https://github.com/RapidAI/RapidOCR) ONNX Runtime binding 1.4.4 | 23/32 | 0.9114 | 295.64 | 766.87 / 1041 / 1548.77 |

Tesseract won on exactness and speed here. RapidOCR also requires separate inference and vision libraries including ONNX Runtime, NumPy and OpenCV on this Windows setup. That stack remains benchmark-only. These timings exclude parser startup and detector time. The [whole file run](FILE_BENCHMARK_REPORT.md) includes both.

This is a small, clean, repeated-template sample. Recognizing a password category can succeed while copying a character incorrectly. Skewed photographs, handwritten text, small UI fonts, unusual scripts, low contrast and multilingual content require independent testing.
