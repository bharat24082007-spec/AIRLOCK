# Confidential value matching

A designation comes from an explicit selection or the local value field. It is mandatory for any currently approved output. Lists show an ordinal and half-open Unicode code-point ranges. Native offsets use the original Unicode string. The renderer converts textarea UTF-16 selection offsets and rejects boundaries that split a surrogate pair. Glyph, grapheme cluster and visual column can differ from the code-point index. Textarea input uses LF newlines.

|Bound|Limit|
|---|---:|
|Draft or candidate|16,384 UTF-8 bytes|
|Individual target or selected slice|512 UTF-8 bytes|
|Distinct designated targets|24|
|Reported occurrences or selected ranges|256|

Matching uses case-sensitive literal search and reports overlapping occurrences. The scanner cannot suppress a designation. Identical selected ranges deduplicate. Conflicting overlaps refuse the edit. A manually selected value is also checked for repeats after applying the proposed masks, even when it has no saved designation. Unselected occurrences can therefore block approval.

The independent verifier checks the complete selected strings literally and after NFC canonical normalization. It preserves the source offsets and output bytes and refuses when a normalized equivalent remains. Occurrence discovery still uses exact bytes as represented by the Unicode string. To remove a remaining canonical equivalent, select its actual source range. NFC catches composed and decomposed forms and can refuse additional cases. Case folding, whitespace normalization, transliteration, encodings, partial fragments and paraphrases are outside automatic VAULT matching. A different Phase 9 verification path still applies to clipboard proposals. [Regression evidence](TRANSFORMATION_UTILITY_REPORT.md)
