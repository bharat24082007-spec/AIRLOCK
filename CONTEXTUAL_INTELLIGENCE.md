# Context and structured input

## Phase 8

Classify context separately from extracting values. A message may contain a log, a command and a quoted object at once. Small shallow JSON and TOML parses provide tags. Assignment, namespaced and dotted keys, adjacent name/value fields, simple XML elements, environment syntax, shell flags, setter arguments, authorization headers, section-like settings and direct or reverse disclosures supply candidates. Tokenization supports simple Python tuple literals up to 4,096 characters and 1,024 tokens. Legacy URI and entropy rules still contribute. Do not execute snippets, interpolate references or evaluate formulas.

Inspect literal quoting before treating a token as a variable or selector. Public and technical labels suppress only their own candidate. Format hints cannot establish absence. No general AST, alias resolution, arbitrary section inheritance, escape decoding, shell expansion or reliable cross-sentence reference resolution is implemented. [Language results](MULTILINGUAL_SUPPORT.md) show substantial misses.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Contextual intelligence

Phase 4 adds bounded reverse attribution after selected verbs and a separate check for multiword password or passphrase text starting with a status word. These changes close both earlier disclosure misses. [New evaluation errors](ACCURACY_REPORT.md) include line breaks, intervening qualifiers, unrecognized verbs and language limits.

[AIRLOCK's local module](engine/contextual.py) separates format hints, literal extraction and interpretation of evidence. No source is executed. No external model, DNS lookup or provider request is needed.

* **Format hints** can overlap. JSON and TOML use Python's standard parsers on documents up to 4,096 characters with at most 24 opening square or curly brackets. Python's [tokenizer](https://docs.python.org/3/library/tokenize.html) supplies comment and string hints on small source-like snippets, capped at 1,024 tokens. Parsing errors leave the underlying scan active. A TOML-compatible assignment may also be shell or Python. These are hints for explanation, never permission to bypass detection.
* **Other syntax** uses bounded shape tests for YAML-like mappings, environment access, shell commands, error logs, documentation, conversation, authentication, examples, placeholders, digest-like strings, UUIDs and public identifiers. These are not full language parsers. We considered [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) for incomplete multilingual code. Native grammar distribution, offset conversion and parser isolation would add work before deployment. Python's [AST documentation](https://docs.python.org/3/library/ast.html) also warns of resource hazards on complex inputs. We avoid compiling arbitrary pastes and use [tomllib](https://docs.python.org/3/library/tomllib.html) only for bounded metadata.
* **Reference handling** evaluates the actual assignment span. Recognized environment access, selected field reads, zero-argument getters, explicit slots and empty/null comparisons can invalidate that assignment signal. Other detectors still inspect the entire text. A comment, markdown block or configuration file can contain real values. Generic keyword hits receive a separate check. No broad exemption by language, high entropy or destination.
* **Direct disclosures** cover selected English password, PIN, passcode, token, recovery, API and connection phrases plus narrow Hindi and transliterated constructions. The recognizer also identifies quoted arguments to selected setters and command switches. For free-form passphrases it conservatively masks the rest of the line. A matching body reaching the 1,024-character bound stops verification. Redaction can remove benign trailing context. It cannot guarantee coverage across line breaks or indirect wording.
* **Interpretation and rescan** use the same generic-rule handling. Every engine must complete on both passes before a candidate is offered. The local status probe requires real findings from all three engines and a successful rescan. AIRLOCK's CLI reports contexts and an explanation. The browser shows the decision and a fixed-vocabulary explanation. No raw snippets enter history.

The [tests](tests/test_context.py) exercise malformed code, literal arguments, comparisons, source references, explicit passwords, destination handling, policy corruption, Hindi and mixed-script examples. The model runs in English. No comprehensive Indian-language coverage is claimed. [Detection quality is a release blocker](ACCURACY_REPORT.md).
