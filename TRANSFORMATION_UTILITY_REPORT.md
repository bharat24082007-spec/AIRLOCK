# Selected transformation utility

## Phase 13 Windows replay

VAULT reproduced all 224 scenarios on `50307972d59efad65254d313c9011ddff44b163f`. All 96 eligible edits removed selected targets and preserved unaffected content. All 128 intended refusals and 256 unauthorized attempts refused. There were zero unauthorized approvals. Of the 96 eligible edited texts, 32 removed all labeled values and 64 retained deliberately undesignated values. The additional automatic findings count was zero for those 64. Unit replay included all 11 historical residual failures. Warm verification P50/P95/P99 was 13.711/21.576/28.799 ms. Human effort to find those values remains unmeasured. [Aggregate evidence](evidence/phase13/vault.json) · [Usability study](USABILITY_STUDY_PROTOCOL.md)

PURIFY judges selected transformations. Metadata cleanup and removal of visible document content are different plans and endpoints. Review output content separately; flattened PDFs lose searchability and interactivity. [Current file evidence](FILE_QUALIFICATION_REPORT.md)

Phase 9 refused all 37 sensitive proposals on its fresh challenge. Those historical results and all 11 known residual regressions remain intact. VAULT moves user-selected editing into an independent flow. It requires a check of every selected span, all required values and every unaffected character. It uses a complete detector rescan for review.

In [224 VAULT cases](COMPOSER_BENCHMARK_REPORT.md), 96 passed selected verification and approval. All 96 had exact unaffected-content preservation against benchmark ground truth. Thirty-two removed every labeled value and 64 retained deliberately unselected synthetic values. The additional detector finding count was zero in these eligible trials despite those known retained values. The benchmark therefore demonstrates targeted editing and the limits of detector-assisted review.

Of 128 correct refusals, 48 were caused by a whole required value remaining, 48 involved cancellation, expiry or stale identity, and 32 involved invalid or overlapping ranges. These refusals are safety outcomes. They count separately from the 96 verified edits. The application requires explicit marking or designation, selected ranges, candidate generation, verification, approval and one final handoff decision. No observed time-to-edit distribution or human success rate. [Browser handoff evidence](AUTOSAVE_RECEIVER_EVIDENCE.md)
