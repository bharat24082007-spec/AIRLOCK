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
