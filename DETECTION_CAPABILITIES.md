# Phase 13 capability taxonomy

| Capability | Scope under current evidence |
| --- | --- |
| Recognizable provider-specific format | Gitleaks and local patterns can identify recognized formats. Format matches express sensitivity evidence. Credential validity and account ownership are outside scope. |
| Explicit assignment | Supported literals near known labels can be detected. Long qualifiers, indirect references and context can defeat association. |
| Structured configuration | Supported locations and key/value forms are inspected. Templates, dynamically evaluated configuration and variant schemas have limited evidence. |
| Natural-language disclosure | Language cues identify some simple direct statements. Broad masking, nearby ordinary values and undetected passphrases remain possible. |
| Multilingual disclosure | Separate language breakdowns are required. The current small paired challenge found zero credential overlaps in each of Hindi, Telugu, Hinglish and Tenglish. No French or Spanish independent track has been run. |
| Implicit and ambiguous disclosure | Context may suggest sensitivity when no exact value is observable. Reliable general inference remains unsupported. |
| Personal information | Presidio and local rules contribute separate findings. Phase 13 reports no standalone fresh PII recall. |
| User-designated values | Bounded, exact equality within the current VAULT operation, including repeated occurrences within supported overlap rules. |
| Manually selected ranges | Selected edit verification is tied to the draft, policy, ranges and approved bytes. It measures user-directed utility. |

Separate all-value coverage, exact boundaries and benign interruptions. Credential validity is never tested with providers. User designations and manual selections are excluded from automatic detector precision and recall. [Challenge results](ACCURACY_REPORT.md)

## Historical documentation

# Phase 10 product scope

VAULT lets the user supply required values, inspect all exact occurrences and independently verify selected masks. These user decisions do not use confidence thresholds. Automatic findings remain advisory in the composer. Completion means all three scans returned, and additional findings require acknowledgement before manual handoff. Exact masked edits preserve surrounding content. See the [capability matrix](VAULT.md) and [benchmark limitations](TRANSFORMATION_UTILITY_REPORT.md).

## Earlier reports

# Detection capabilities

All findings express potential sensitivity. AIRLOCK cannot establish validity or account ownership. An arbitrary unlabelled password can be indistinguishable from a word or an identifier.

|Capability|Evidence and boundary|
|---|---|
|Recognizable provider credential|Pinned provider patterns can locate a known format. Rotated formats, fragments and examples may mislead. The fresh structural group includes URL and paired material and is not a provider-only estimate.|
|Explicit assignment|A field and local literal supply a relation. Dynamic evaluation and resolving variables are outside scope.|
|Configuration|Key/value and named-field relations, without resolving templates, includes or references.|
|Natural language|Selected cue and link expressions. Free word order, multiword values, inflection and dialogue are unreliable.|
|Implicit disclosure|The message can imply authentication through a scenario. No reliable general support.|
|User-designated confidential|`residual.designated` returns exact code-point ranges for the supplied operation only, with bounded nonoverlapping matches. No browser integration, account access or persistence.|
|Personal information|Presidio and local structures can interrupt independently of credentials. A credential-negative case may still contain PII. No fresh PII recall claim.|
|Ambiguous or insufficient context|Placeholders, discussions, arbitrary strings and ambiguous references may trigger a review, block or no match. No calibration or universal detection.|

## Uncertainty and action

Strong findings can block. Existing ambiguous findings can require masked review and explicit WARN-only override. Missing scanners, invalid input, unsupported operations or failed rescans prevent approval. The absence of findings says only that the active checks did not identify an actionable match. Insufficient context is a research label and cannot be reliably distinguished from ordinary no-match input by the host. Unsupported replacement syntax withholds the candidate independently of the original's policy.

In the synthetic lab, a classifier can add REVIEW for a previously allowed message. It cannot override an existing block, warning or scanner failure. Candidate digit shape, token label and document context are correlated and retained as separate experiments. No confidence probabilities or silent semantic shortcut.
