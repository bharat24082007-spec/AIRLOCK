# Verification safety results

[Phase 8 replay](evidence/phase9/freeze.json) proposed 155 replacements overall, including 136 on sensitive rows. Eleven retained at least one complete labeled value. A PII-only edit or an edit to the wrong argument could still pass the original rescan.

|Retired row IDs|Observed cause|SENTINEL outcome|
|---|---|---|
|10, 924|One of two values found|Both refused|
|81|First argument selected instead of secret|Refused|
|87, 114, 121, 863|Email masked while a credential remained|All four refused|
|239, 592|Use-site variable and closing punctuation selected|Both refused|
|390, 566|Expression or wrapper selected|Both refused|

[Permanent tests](tests/test_sentinel.py) require healthy blocking and no replacement for each. All 11 refused, zero successful repairs and zero failed checks approved. The [retired replay](evidence/phase9/recheck.json) independently rebuilt all 27 eligible full-mask outputs, including three credential negatives. Of 500 positives, 340 had no proposal requested, 110 were unsupported, 26 rejected and 24 eligible. All 24 covered every value and contained no whole labeled string. Only 23 exactly matched gold-only edits. The remaining output changed additional content. Never equate target removal with fidelity.

Fresh [Phase 8](evidence/phase9/fresh8.json) generated and offered 37/98 positive proposals. Three retained a whole value, 30 covered all values with no recurrence and 25 exactly matched the gold edit. [Phase 9](evidence/phase9/fresh9.json) generated 37/98, refused 33 as unsupported and rejected four. Zero eligible, zero successful sanitized outputs out of 98. The residual fraction among eligible outputs is undefined. The stricter policy lost utility on this set. None of the eight interrupted negatives had an eligible replacement either.

Additional checks cover fragments, repeated designations, Unicode composition and format characters, encoding, multiple values, wrong boundaries, altered replay, missing engines and failed storage. Independent model review prompted regressions for an unrelated later mask, two-email lists, percent symmetry and combining marks. Only synthetic results. No unknown-secret guarantee.
