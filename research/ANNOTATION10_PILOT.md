# Phase 10 annotation pilot

[annotation10-pilot.jsonl](annotation10-pilot.jsonl) contains 56 synthetic clipboard-text examples. A separate model session authored the examples and annotated the spans without reading the detector code, historical evaluation data, or scores. The values were invented for these examples. The author and annotator were the same model session, and the pilot has had no independent second annotation or human review. Its purpose is to exercise the annotation schema and illustrate the review needed before admitting examples to a held-out evaluation set.

Each of the seven language varieties has two groups. The groups cover English (`en`), Hindi in Devanagari (`hi`), Telugu in Telugu script (`te`), Roman-script Hinglish and Tenglish, French (`fr`), and Spanish (`es`). One group per variety repeats a multiword passphrase with no digits and the other repeats an access code containing digits. The same candidate occurs in all four texts in its group. Each group includes a positive with a named credential cue, a positive where use establishes that the candidate is secret, a benign example that mentions credential vocabulary, and a benign example without that vocabulary.

| Candidate and text | Positive, explicit | Positive, implicit | Benign, explicit | Benign, implicit |
| --- | ---: | ---: | ---: | ---: |
| Contains a Unicode decimal digit | 7 | 7 | 7 | 7 |
| Contains no Unicode decimal digit | 7 | 7 | 7 | 7 |

## Format

Each UTF-8 JSONL line encodes one example. `id` identifies an example and `group` links its counterfactuals. `language` identifies the variety and `cue` records whether the text explicitly mentions a credential (`explicit`) or leaves the candidate's role to context (`implicit`).

- `text` is the original text. If the pilot is later run through a detector, this is its entire input.
- `candidate` gives the exact `start` and `end` of the shared value in both positive and benign examples. This is annotation metadata.
- `spans` is an empty array for a benign example. For a positive example it contains one object giving `start`, `end`, and `kind` (`passphrase` or `access_code`). The annotated value excludes surrounding quotation marks, punctuation, and spaces. It includes meaningful internal spaces, punctuation, and combining marks.

Offsets are zero-based Unicode code-point indices with an exclusive end. Slice the text exactly as decoded before any Unicode normalization or whitespace rewriting. The file includes supplementary-plane emoji before an annotated value, a decomposed accent inside a candidate, Devanagari and Telugu decimal digits, and an embedded line break.

## Review handoff

Have a second annotator work from `text` and the annotation definitions with the existing spans, group membership, and detector output hidden. Ask reviewers familiar with each variety to judge whether the text establishes secret use and to mark the exact value. Resolve disagreements before treating the labels as reference annotations. Keep all examples in a counterfactual group together when assigning evaluation splits. Record language and category coverage separately when reviewing suitability for a larger set. This pilot covers two credential categories and contains no scored results.
