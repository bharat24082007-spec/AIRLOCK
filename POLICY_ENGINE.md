# Policy and destination handling

## Phase 8

A standard HTTPS paste can retain phone evidence but allow a whole ten-digit business reference with one of the explicit labels in [model.py](engine/model.py). The exception requires complete processing, phone evidence alone, no phone threshold or severity customization and no sanitize origin. It cannot relax strict, submit or inspect decisions. A real phone number under such a label remains a risk. Public labels and status language also carry ambiguity. Preserve explicit reviewed WARN overrides, refuse incomplete dependencies and withhold candidates on recognized truncation or failed rescan. Files require separate policy and snapshot review. The [decision table](ACCURACY_REPORT.md) records worse benign blocking on the new set despite the historical improvement.

## Earlier documentation

The following material describes earlier checkpoints. The Phase 8 section above takes precedence.

### Policy and destination handling

Phase 4 evaluates the explicit submit action on a supported ChatGPT composer using the same destination strength and mandatory verification as paste. A site entry cannot grant new submission support. A second user gesture is required before release. [Workflow](PRE_SUBMISSION_SHIELD.md).

The browser worker derives the destination from a validated top-frame sender matching the selected origin. The host independently validates its one configured origin. A display name, text in a paste, similarity to an allowed domain or a profile entry cannot authorize a new origin. A local CLI inspection has no website grant.

The optional `destinations` object inside the local `policy.json` supports exact lowercase HTTPS sites. Example fragment for an operator to merge into the complete policy:

```json
{
  "destinations": {
    "https://chatgpt.com": {"kind": "ai", "paste": "strict"},
    "https://mail.google.com": {"kind": "email", "paste": "sanitize"},
    "https://code.example.invalid": {"kind": "code", "paste": "strict"},
    "https://notes.example.invalid": {"kind": "private", "paste": "standard"}
  }
}
```

The default kind is ai for the three AI sites, email for Gmail and unknown otherwise. Kind identifies destination context for explanations. It never weakens a finding. Paste mode controls enforcement. Code and private sites are policy foundations only. No browser permission or adapter was added for them.

1. Unknown actions, a mismatched origin or missing required results yield UNABLE_TO_VERIFY. No original or candidate can be inserted.
2. With complete detection and no actionable finding, ALLOW can proceed after commit and a fresh field check.
3. Strict mode blocks every finding. Sanitize mode and the earlier sanitize_origins list require a verified replacement for noncredential hits. Strong credentials still BLOCK.
4. Standard mode uses severity, thresholds and exact warning rules for PII. Only groups where every signal qualifies can WARN. A strong credential anywhere prevents one-time release. Review is required before the trusted **Allow once** click.
5. A failed independent literal check or a remaining candidate hit blocks the edit. An incomplete second pass stops verification. SANITIZE is a policy requirement. A sanitized receipt describes a real user choice, including after BLOCK or WARN.

The [schema](engine/model.py) rejects duplicate keys, unknown modes, wildcards, extra fields and files above 64 KiB. Configuration changes require a host restart. Installation preserves the existing policy. Close all profiles using the host, edit the private policy, reopen, refresh the site and verify readiness with harmless cases. A same-user process can replace local files. This check is not a signature.
