# Model selection decision

Retain the existing deployed detector. Keep the learned experiments as offline research. None reached the joint precision, recall, coverage and benign-interruption goals. Preserve the low-cost sparse document filter as a reference for future human evaluation. Avoid further tuning on these rows.

On [grouped validation](ABLATION_REPORT.md), the sparse document filter gave 108 hits in 122 predictions, against 79 in 94 for the local transformer filter. The token labeler identified 84 of 160 positives and interrupted 44 of 160 negatives. The structural increment gained only three hits. One initial validation run stopped on incomplete baseline detection. The reported run checked all 320 decisions for completeness.

## Secondary fresh comparison

[Shadow inference](evidence/phase9/shadow.json) held the original policy fixed. For each arm, union the base findings with digit-bearing candidates when the document classifier votes positive. This differs from the standalone filters and intersected token arms in development. Count added review only on a previously allowed case with new evidence. No alterations or real releases.

|Arm|Precision|Recall|Covered|Exact|All values|Multi full|Added positive / negative reviews|
|---|---:|---:|---:|---:|---:|---:|---:|
|Deployed|33/41|33/98|37/108|31/108|30/98|4/10|0 / 0|
|Sparse plus base|82/105|82/98|85/108|81/108|75/98|9/10|48 / 15|
|MiniLM plus base|76/100|76/98|79/108|75/108|69/98|9/10|42 / 16|

Operationally those arms would interrupt 85/98 or 79/98 positives, and 23/98 or 24/98 negatives including eight existing blocks. Interruptions include incidental matches. Their added benign review rates of 15.31% and 16.33% make both costly. They cannot establish that a specific span is safe to replace.

The reviewer identified a powerful confound. The [post hoc candidate-only control](evidence/phase9/recheck.json) had precision 92/119, recall 92/98, coverage 95/108, exact 91/108, all values 85/98 and 27/98 negative interruptions. It used no contextual prediction. Filtering reduces some review burden at substantial cost to sensitivity. General semantic improvement remains unproven. Freeze these results and seek blinded examples with counterbalanced digit distribution and support for arbitrary passphrases.
