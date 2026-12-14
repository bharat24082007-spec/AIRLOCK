# False positives and policy decisions

## Phase 3 · Accuracy and usability

On the [independent set](evidence/phase3/independent-3.json), 81/85 benign pastes were uninterrupted. The generic bearer-header rule read a discussion about bearer authentication as a token. This was the only hard block. A masked example, a required password field in documentation and an issue number produced warnings. Only the first two warnings were credential flags. All 16 benign code/reference examples passed. Total interruption was 4.71%. Changing only the policy of an existing finding would not improve detection precision.

The two misses are significant. A multiword passphrase started with a word used to characterize invalid credentials, so the discussion guard discarded a true statement. A separate sentence placed the value before the password label, which the forward attribution pattern cannot extract. Retain these cases and labels. The test remains evidence on the frozen implementation. Future tuning requires a separate holdout.

On the earlier regression challenge 156 benign pastes now pass, 21 warn and 3 block. The remaining hard blocks are quoted example password assignments. Relaxing the rule for a literal default could silently release a genuine weak password. The matching heuristic still needs work. [Ranked diagnosis](DETECTION_FAILURE_ANALYSIS.md).

## Archived Phase 2 results

**The independent hard-block target was missed.** On 180 difficult synthetic negatives, Phase 2 blocked 9 (5.00%), warned on 42 (23.33%) and left 129 uninterrupted. The nominal 95% Wilson interval for hard blocks is 2.65–9.23%. Treating the 60 repeated base samples as units gives 1.71–13.70%. This is a deliberately enriched challenge, with no estimate of user traffic.

| Same frozen samples | Phase 1 | Phase 2 |
| --- | ---: | ---: |
| Original development hard blocks / benign | 40/600 | 0/600 |
| Original development benign warnings | 5 | 45 |
| Original held hard blocks / benign | 24/360 | 0/360 |
| Original held benign warnings | 3 | 27 |
| Challenge hard blocks / benign | 51/180 | 9/180 |
| Challenge benign warnings | 0 | 42 |
| Challenge total interruptions / benign | 51/180 | 51/180 |
| Challenge positive block / warn / missed | 96 / 6 / 3 | 96 / 6 / 3 |

Sources include the Phase 1 [dev](evidence/phase1/dev.json), [held](evidence/phase1/held.json) and [challenge](evidence/phase2/challenge-before.json) results, plus Phase 2 [dev](evidence/phase2/dev.json), [held](evidence/phase2/held.json) and [challenge](evidence/phase2/challenge.json) results.

## What changed

An unquoted, narrowly recognized placeholder or certain expression-like assignments receive ambiguous evidence with reduced confidence. An isolated domestic phone-like number just after a recognized order, parcel, invoice, tracking, build, issue, receipt or shipment label can warn. All overlapping signals must qualify. Quoted placeholder-looking values keep their force. Provider token structure, authorization headers, database credentials, private keys and strong co-occurring hits remain protected. No live credential verification occurs. Generic identifiers and digests are never grounds to waive a specific credential match. Basic environment references and bare null or Boolean config values already had specific handling. Unknown or incomplete work cannot unlock an original.

Warnings interrupt by default and enable deliberate override after masked review. A real password could look like a placeholder or expression. These heuristics therefore shift responsibility to a user for some genuine data. They do not improve aggregate precision. Thresholds can make the ambiguous assignment rule stricter. Detection scores are heuristic evidence strengths.

## Error inventory

Each family contributed 18 negative pastes. Quoted example passwords, a digest assigned to a cache key and a source equality expression each account for three remaining hard blocks. API documentation caused six warnings, password documentation 15, public identifiers nine and ordinary source 12. Configuration references, UUIDs, multilingual questions, conversations and everyday snippets were uninterrupted in this small sample. The original held set still flags 15 order numbers, nine placeholder forms and three invalid SSN-like values.

**Missed disclosure.** One free-form sentence describing a password without assignment syntax passed in all three carriers. This is an unsafe allow for the benchmark label. The [challenge report](evidence/phase2/challenge.json) retains those cases. Both releases have the same miss. No challenge-specific fix was applied after evaluation. Develop future sentence and code-context rules on new development text and evaluate on another independently held set.
