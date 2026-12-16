# Phase 13 offline review

Open [annotate13.html](research/annotate13.html) as a local file in a current Chromium browser. Load the assigned single-language JSONL packet, using exact records with `id`, `language` and `text` only. Use LF line breaks and preserve the source characters exactly. The form runs without a network connection. It binds the response to the packet's byte digest and uses zero-based, end-exclusive Unicode code points.

Record whether a credential is present, absent, ambiguous or impossible to judge. Use the evidence and confidence fields to explain the contextual cue or the source of uncertainty. Select each value occurrence, using disjoint exact boundaries. Exclude label words and surrounding syntax unless part of the value. For presence without a literal, record the evidence and leave the span list empty. Record personal information and deliberate local selections under their separate categories. In the study taxonomy, multilingual is a reporting dimension for all categories. Mark insufficient context as ambiguous or uncertain.

Complete offline without discussing answers or seeing predictions. Export under a study code, send the file privately to the custodian, and keep answers unpublished. To practice, generate packets with `python -I -B research/practice13.py .local/practice13` or use the 18-case [English practice set](research/annotation13-practice.jsonl). Both are public synthetic practice. The older [blank form](research/annotation9.json) remains available for prior studies.

Run `python -I -B research/agreement13.py <packet.jsonl> <review-a.json> <review-b.json>` after locking both reviews. Adjudicate with a separate export using the same packet and preserve the independent submissions. [Study protocol](HUMAN_VALIDATION_PROTOCOL.md)

## Historical documentation

# Phase 10 preparation

Use the [56-example pilot and schema](research/ANNOTATION10_PILOT.md) to test reviewer instructions. Hide group relationships, known ranges and detector output from the second annotator. Have reviewers slice the original decoded UTF-8 text before normalizing. Include decimal digits across scripts, digit-free multiword values and benign technical references with the same surface shape as positives. Keep the paired families intact across splits. Ask an adjudicator who did not score the detector to record boundary, language and explicitness disagreements. First authorship and first annotation came from one separate model session. Second annotation and consenting human review remain pending.

## Earlier instructions

# Independent annotation packet

Run locally. Give authors only this guide, a blank record and a language assignment. Hide implementation, earlier datasets, model predictions and performance. Use invented people, reserved domains and deliberately nonfunctional values. Do not copy real strings or upload drafts. Recruit two fluent speakers per language and a developer for syntax-dependent cases. Human review remains pending.

1. Write a disclosure and a difficult contrast in a plausible situation. Balance digit-free and digit-bearing values across labels. Include multiword, repeated, switched-language and multi-value inputs, ordinary IDs, placeholders and support dialogue. Give all related templates, translations and paraphrases one family ID. Record shared vocabulary and generation source separately.
2. Give two reviewers the **unmarked** text in random order. Mark an exact value only when observable evidence supplies its role. Exclude surrounding syntax and quotes unless part of the literal. Mark every occurrence separately. Do not normalize, decode escapes, or infer validity. Distinguish credential, PII, user-designated material, partial hint and ordinary text. Use ambiguity codes clear, ambiguous or insufficient. Record uncertain translations. An uncertain row stays in the denominator.
3. Store one offline JSON record per reviewer following [the blank form](research/annotation9.json). Compute offsets on the original Unicode string with inclusive start and exclusive end. Reject overlapping marks, offsets outside the string and failed exact slice comparisons. Convert to marked format only after adjudication.
4. Compare positive/negative status, category, exact interval sets, ambiguity and fluency independently. Report counts, percentage agreement, span precision/recall in both directions, and unresolved rows by language and family. A third reviewer records a written rationale for each disagreement while blind to model outputs. Freeze versioned raw labels, adjudications, family membership and hashes. Do not silently discard a disputed item. Report alternate conclusions separately.

**Pending register.** Independent human annotations 0. Adjudications 0. Human agreement undefined. Separate model-session authorship and subsequent model review do not count toward those totals.
