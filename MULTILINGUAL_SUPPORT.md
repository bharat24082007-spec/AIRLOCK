# Phase 9 language findings

Each row has 14 positives and 14 negatives, zero warnings and zero incomplete scans. Both deployed versions had identical detection. The last column counts benign blocks. Exact counts use the span denominator, all-value counts use the positive denominator.

|Language|Hits / predictions|Recall|Covered|Exact|All|Blocks|
|---|---:|---:|---:|---:|---:|---:|
|English|6/7|6/14|7/15|5|6|1|
|Spanish|7/9|7/14|9/16|5|7|2|
|French|4/6|4/14|4/15|4|3|2|
|Hindi|5/7|5/14|5/16|5|4|2|
|Hinglish|4/4|4/14|4/15|4|4|0|
|Telugu|3/4|3/14|4/16|4|3|1|
|Tenglish|4/4|4/14|4/15|4|3|0|

[Counts](evidence/phase9/fresh9.json) reflect different case mixtures and small correlated samples. All seven lack external validation. Transliterated forms have variable spelling. English Presidio and OCR resources do not support general multilingual recognition. Unsupported scripts, mixed syntax, paraphrases and text inside images may be missed. [Annotation workflow](ANNOTATION_GUIDE.md).

## Historical reports

# Language support and evidence

AEGIS uses a small vocabulary of labels and relationship words in mixed text. English spaCy and Presidio are retained for entity evidence. There is no learned multilingual credential model or automatic language routing. French and Spanish connectors, a few Devanagari and Telugu forms and romanized links such as `hai` and `undi` can contribute candidates. Code switching, inflection, spelling, word order and indirect reference often defeat this approach.

|Group|P7 hits / positive|P8 hits / positive|P8 hits / predictions|Covered / spans|Exact / spans|All values / positive|Benign blocks + warnings / negative|
|---|---:|---:|---:|---:|---:|---:|---:|
|en|87/300|127/300|127/157|126/314|101/314|121/300|21 + 1 / 300|
|es|3/40|5/40|5/6|5/42|2/42|5/40|2 + 0 / 40|
|fr|2/40|5/40|5/6|5/42|1/42|5/40|2 + 0 / 40|
|hi|1/30|1/30|1/2|1/32|1/32|1/30|1 + 0 / 30|
|hinglish|2/30|2/30|2/2|2/32|2/32|2/30|0 + 0 / 30|
|te|0/30|1/30|1/1|1/32|1/32|0/30|0 + 0 / 30|
|tenglish|1/30|1/30|1/1|1/32|1/32|1/30|0 + 0 / 30|

Hinglish and Tenglish are the author's romanized or mixed labels. They are not language-ID predictions. The English stratum includes structured inputs. Languages differ in case mix and share translated situations. These small, synthetic counts do not establish language-level readiness. Any later language router should be evaluated on mixed and unknown inputs with a fallback that retains other evidence. Obtain independent speaker review and reserve new scenario families first.
