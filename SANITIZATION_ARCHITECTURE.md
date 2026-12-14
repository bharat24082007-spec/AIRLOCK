# Sanitization architecture

The [X-Ray viewer](xray/app.py) keeps selected paths in its local session. [Workspace](xray/purify_ui.py) connects one selected report to an [operation](xray/purify.py). [Plan constraints](xray/clean_types.py) bind format, suffix, mandatory loss groups, selected text ranges, member indexes, numeric pixel rectangles and optional target checks. No worker receives an output path.

1. Require a verified previous snapshot and supported family. Reports carry the file ID, size, timestamp and digest in memory. Confirmation creates a deep copy of the plan. Hash it before transformation. Reject ranges absent from the latest inspection, stale identities, conflicting replacements and unsupported group combinations.
2. Read a bounded snapshot. Run a fresh build worker with [visual](xray/clean_visual.py), [text](xray/clean_text.py) or [package](xray/clean_package.py) functions. Receive bytes and evidence tied to a per-request nonce, role and digest. The controller computes the output digest itself.
3. Run a different verification process on the source and candidate bytes. Run File X-Ray on the actual output bytes with the existing local detection pipeline. Recheck the original. Keep only a verified candidate eligible for preview and export. A partial or failed operation has no exportable blob.
4. After user approval, pin source and directory handles. [Publisher](xray/publish.py) stages the candidate, flushes, reopens and compares bytes, repeats verification and checks the original again. Only the controller can rename the staged file to a new output path. A separate opt-in receipt uses the same non-replacing writer.

## Bounded execution

One active operation per modal viewer. The 4 MiB input and output caps fit within 17 MiB request and 6 MiB reply limits, allowing two snapshots and base64 output. A plan permits up to 128 entries per selection list. Image and document raster limits total 12 million pixels. PDF page count is at most 12. A fresh build, preview or verification job has a 30 second wall budget, 20 user CPU seconds, one process and 640 MiB committed memory. Reinspection has its own 60 second deadline and a separate detector job. Multiple application instances can consume additional resources. See [isolation](PARSER_ISOLATION.md).

## Activity

Each stage uses a fixed event label and opaque operation ID with a stage suffix. Events share the existing SQLite retention and clear controls. The normal path records requested, approved, transformation started, candidate generated, verification started, original verified, verification passed, export requested and output exported. Failures, partial results, cancellation and refusals have separate labels. No completion label precedes a successful rename. History can be cleared between stages. A process crash can leave an unfinished event sequence. If the terminal write fails after publication the UI reports the gap. The ledger contains no source text, output bytes, paths or target strings.
