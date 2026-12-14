# Detector registry

Phase 4 adds `reverse-disclosure` for selected literal-before-label constructions and revises the direct disclosure discussion filter for status-like phrases. These are 0.92 contextual heuristics. [Evaluation](ACCURACY_REPORT.md).

## Phase 3 contextual rules

[Context module](engine/contextual.py) adds `direct-disclosure` for selected password, code, token and connection phrases and `literal-argument` for selected quoted setters and switches. These use 0.92 heuristic confidence. The assignment rules examine references separately. The adapter checks only Gitleaks `generic-api-key` against reference and slot syntax and against digest or UUID shape in a public context. Retained generic hits use 0.78. Vendor-specific rules remain active. [Calibration limits](CONFIDENCE_MODEL.md).

All labels represent exposure risk. A checksum or contextual indicator never verifies a person's identity, account ownership, credential validity or issuing institution.

## Phase 2 evidence and policy

Structure covers recognizable formats, checksum evidence indicates an arithmetic check, contextual and entropy rules identify suspected values, and ambiguous assignment hits record placeholder or expression context. A public identifier without a hit produces no risk finding. Ambiguity is decided per group including other detectors. Phone-shaped references retain their provenance. Incomplete scans always withhold insertion. See [policy errors](FALSE_POSITIVE_ANALYSIS.md).

## AIRLOCK rules

[Rules](engine/rules.py) use reviewed expressions, optional validation, a score, severity, evidence type and context. Several static formats reuse the unchanged [Phase 0 patterns](engine/detect.py). Enable custom IDs through literal prefix specifications. Never accept arbitrary user regex or executable callbacks from a page.

| Category | Recognizers and evidence | Scope limits |
| --- | --- | --- |
| API key | `google-key`, `sk-key` check prefix and bounded suffix shape | Other providers and new lengths may pass. |
| Token and header | `github-token`, `authorization` and `jwt-shape` cover selected GitHub forms, Bearer and Basic/Token headers and JWT-shaped strings | Tokens are never decoded remotely or exercised. |
| Password | `password-assignment` matches contextual assignments including quoted values | Bare booleans, null and selected environment expressions are treated as references or typed values. This can miss literal weak passwords. |
| Configuration | `secret-setting` for named properties, `entropy-context` for 20–256 character values near selected keywords at 3.5 or more bits per character | Random examples can match. Entropy alone does not trigger this rule. |
| Database | `db-uri` for selected SQL, MongoDB and Redis URIs with inline credentials | Driver-specific settings and unconventional encoding may pass. |
| Private key | `pem-block` through the end marker or input end | A header is sufficient to stop. No claim about binary keystores. |
| Email, phone and US ID | ASCII email, international plus notation, North American forms and SSN shape with selected reserved-group exclusions | Addresses inside URIs can have two labels. Presidio and AIRLOCK can disagree. |
| Aadhaar | `verhoeff` checks 12 digits, a leading digit 2–9, optional space or hyphen separators and Verhoeff checksum | Synthetic passing numbers are not evidence of issuance. See [UIDAI handbook](https://www.uidai.gov.in/images/LR_Aadhaar_Handbook_2026.pdf) and [Presidio implementation](https://github.com/data-privacy-stack/presidio/blob/main/presidio-analyzer/presidio_analyzer/predefined_recognizers/country_specific/india/in_aadhaar_recognizer.py). |
| PAN | `pan` checks the ten-character uppercase structure including the fourth-position holder code | No authoritative registry check. [Income Tax Department](https://www.incometaxindia.gov.in/documents/d/guest/1-permanent-account-number-pan-pdf) |
| Indian mobile | `in-mobile` checks ten digits beginning 6–9 with optional 91, +91 and common spacing | Order and tracking numbers can be indistinguishable. |
| UPI | `upi-handle` detects selected payment handles such as ybl, okaxis and oksbi | Limited list, no bank lookup. [NPCI UPI FAQs](https://www.npci.org.in/what-we-do/upi/faqs) |
| IFSC | `ifsc` checks four uppercase letters, a zero and six uppercase alphanumerics | Public routing code, medium default severity. [RBI NEFT FAQ](https://www.rbi.org.in/CommonPerson/english/scripts/FAQs.aspx?Id=274) |
| Bank account | `account-context` checks 9–18 digits near a supported account phrase | Heuristic only. Confidence 0.76 versus 0.8 default block threshold. |
| College and organization | `local-college` and `local-organization` from user-defined escaped prefixes and 3–18 digits | No default local ID conventions. Up to 32 specifications. |

## Other sources

* Gitleaks 8.30.1 uses its bundled default rules, inline allow comments ignored and recursive decoding disabled. The bridge locates exact reported secret strings and returns every occurrence of a repeated detected value. Identity comes from the upstream rule ID. Category mapping recognizes key material, passwords, connection strings and common token rules. Other rules fall into the broad API-key category. This coarse fallback affects label precision.
* Presidio Analyzer 2.2.366 runs PhoneRecognizer, CreditCardRecognizer, selected InPanRecognizer patterns, InAadhaarRecognizer and UsSsnRecognizer as configured. The offline email PatternRecognizer avoids public-suffix downloads. The application-specific SupportTicket recognizer starts below the default cutoff and can be promoted by the local lemma context around `TKT-` identifiers. The trained English pipeline handles tokenization and lemmatization. General person-name and address extraction are outside this deployment.
* `regions` selects Presidio regional recognizers and phone regions. It does not turn off deterministic AIRLOCK rules. The detector list, thresholds, aggregation and open risks are documented in [DETECTION_ENGINE.md](DETECTION_ENGINE.md).

## Configure

Start from [the default policy](engine/policy.json). A [benchmark profile](benchmarks/policy.json) adds two invented ID conventions. Check a profile with `python -I -B scripts/airlock.py status --policy benchmarks/policy.json`. The installer copies a supplied `--policy` on first installation. Later installations preserve the existing policy. Back up and edit `%LOCALAPPDATA%\AIRLOCK\policy.json` explicitly for an existing installation. Restart the host by closing the test browser before changing it. Validate the chosen file with the status command before using it.
