"""Bounded, local structural evidence. Never run source or resolve a reference."""
from dataclasses import replace
import json
import io
import tokenize
import re
import tomllib

from model import Hit, MAX_HITS, VERSION

DIGEST = re.compile(r"(?i)(?:[a-f0-9]{32}|[a-f0-9]{40}|[a-f0-9]{64}|[a-f0-9]{128})")
UUID = re.compile(r"(?i)\b[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}\b")
PUBLIC = re.compile(r"""(?i)(?<!\w)(?:cache_key|checksum|sha(?:1|256|512)|public_id|trace_id|request_id|etag)['"]?[ \t]{0,12}[:=][ \t]{0,12}['"]?$""")
REFERENCE = re.compile(
    r"""(?:\$\{[A-Z_][A-Z_0-9]*\}|\$[A-Z_][A-Z_0-9]*|\{\{\s*[\w.]{1,64}\s*\}\}|"""
    r"""(?:process\.env|os\.environ|request|settings|config|self|params|credentials|secrets|env)\.[A-Za-z_]\w*|"""
    r"""(?:os\.environ|process\.env)\[['"]\w+['"]\]|(?:os\.)?(?:getenv|environ\.get)\(['"]\w+['"]\)|"""
    r"""(?:getSecret|getPassword|loadToken|readSecret|fetchToken)\(\))(?=$|[\s,;)}\]])""", re.ASCII)
SLOT = re.compile(r"(?i)(?:<|\[)(?:your[ _-]?)?(?:api[_ -]?key|password|passphrase|token|secret|redacted|insert[_ -]here|paste[_ -]here)(?:>|\])")
TAGS = {
    "source": r"(?m)^[ \t]*(?:def |class |import |from \w+ import|const |let |var |if [(\w]|function |return |//|#)|\b\w{1,128}\.\w{1,128}\(",
    "configuration": r"(?m)^[ \t]*[\w.-]{1,80}[ \t]*[:=]",
    "environment": r"\$[A-Z_{]|process\.env|os\.environ|(?m:^[A-Z_]+[ \t]*=)",
    "yaml-like": r"(?m)^[ \t]*[\w-]+:[ \t]+",
    "shell": r"(?m)^[ \t]*(?:export|set|curl|sudo|echo)\s",
    "documentation": r"(?i)\b(?:usage|example|documentation|tutorial|sample|readme)\b|```",
    "log": r"(?i)\b(?:traceback|exception|error|warning|fatal|debug|info)\b",
    "authentication": r"(?i)password|passwd|token|credential|api[_ -]?key|auth|\bpin\b|passcode|पासवर्ड",
    "public-identifier": r"(?i)\b(?:trace[_ -]?id|order|tracking|request_id|public[_ -]?id|invoice|build)\b",
    "example-credential": r"(?i)\b(?:sample|example|dummy|fake)[ _-]+(?:password|api[_ ]key|token)\b",
    "placeholder": r"(?i)<(?:your|token|password)|\*{4}|placeholder|\byour[_-](?:key|password|api)",
}


def classify(text: str) -> tuple[str, ...]:
    tags = {name for name, pattern in TAGS.items() if re.search(pattern, text)}
    if "source" in tags and len(text) <= 4096:
        # Tokenize only as an additional positive hint. Invalid snippets retain all rule checks.
        try:
            for i, token in enumerate(tokenize.generate_tokens(io.StringIO(text).readline)):
                if i >= 1024:
                    break
                if token.type == tokenize.COMMENT:
                    tags.add("comment")
                if token.type == tokenize.STRING:
                    tags.add("string-literal")
        except (tokenize.TokenError, SyntaxError, ValueError, UnicodeError):
            pass
    if UUID.search(text):
        tags.add("uuid")
    if re.search(r"(?i)\b[a-f0-9]{32,128}\b", text):
        tags.add("digest-like")
    # Parsing is an optional format hint. Only small, shallow documents are parsed.
    s = text.strip()
    if len(s) <= 4096 and s.count("[")+s.count("{") <= 24:
        try:
            if s.startswith(("{","[")):
                json.loads(s)
                tags.add("json")
            elif "=" in s and "configuration" in tags:
                tomllib.loads(s)
                tags.add("toml-compatible")
        except (ValueError, RecursionError, OverflowError):
            pass
    if not tags.intersection({"source", "configuration", "shell", "log", "json"}):
        tags.add("conversation")
    return tuple(sorted(tags))


# Only a full syntactic reference or an explicit template slot can negate an assignment.
def nonliteral(text, match):
    start, end = match.span("value")
    token = text[start:end]
    if token.startswith("="):
        return bool(re.match(r"""={1,2}[ \t]*(?:null\b|None\b|undefined\b|true\b|false\b|''|"")""",
                             text[start:start+64]))
    return bool(REFERENCE.match(text, start) or SLOT.fullmatch(token) or
                re.fullmatch(r"(?i)YOUR_(?:API_KEY|TOKEN|PASSWORD|SECRET)", token))


# Guard the generic vendor heuristic only. A digest in a secret slot remains a finding.
def interpret(text: str, hits: list[Hit]) -> list[Hit]:
    output = []
    for h in hits:
        if (h.rule == "entropy-context" and UUID.fullmatch(text[h.start:h.end])
                and re.search(r"(?i)\bsession_id\s*[:=]\s*$", text[max(0,h.start-50):h.start])):
            h = replace(h, evidence="ambiguous", confidence=.45, context="uuid-reference")
        if h.detector == "gitleaks" and h.rule == "generic-api-key":
            left = text[max(0,h.start-64):h.start]
            value = text[h.start:h.end]
            if PUBLIC.search(left) and (DIGEST.fullmatch(value) or UUID.fullmatch(value)):
                continue
            if REFERENCE.fullmatch(value) or SLOT.fullmatch(value):
                continue
            h = replace(h, evidence="generic-keyword-entropy", confidence=.78)
        output.append(h)
    return output


# A direct attribution differs from a request to reset or describe authentication.
UTTERANCE = re.compile(
    r"(?i)(?<!\w)(?P<label>password|passphrase|passcode|pin|access code|access phrase|recovery code|"
    r"backup code|api credential|api[ _-]?key|auth(?:entication)? token|access token|api token|token|"
    r"connection string|database url|fallback factor|access word|mot de passe|contraseña|पासवर्ड|पिन|एक्सेस कोड|パスワード)"
    r"(?:[ \t]{1,8}(?:to|is now|for (?:[\w-]{1,24} ){1,5}is|reads|is|was|hai|है|equals|es)[ \t:=]{1,8}|[ \t]{0,6}[:=：][ \t]{0,6})"
    r"(?=(?P<value>[^\r\n]{1,1024}))")
DISCUSSION = re.compile(
    r"(?i)^(?:what\b|how\b|a (?:secret|credential|password)\b|an (?:example|identifier)\b|the (?:same|default)\b|not |never |used |required\b|optional\b|expired\b|invalid\b|"
    r"incorrect\b|correct\b|missing\b|strong\b|weak\b|wrong\b|secure\b|encrypted\b|"
    r"stored\b|reset\b|changed\b|unknown\b|needed\b|case[- ]sensitive\b|"
    r"too |important\b|protected\b|disabled\b|forgotten\b|क्या|kya\b|galat\b)")
ARGUMENT = re.compile(
    r"""(?i)(?<!\w)(?P<label>password[ \t]*={2,3}|setpassword|set_password|settoken|set_api_key|--password|--api-key)"""
    r"""[ \t(=]{1,8}(?P<q>['"])(?P<value>[^'"\r\n]{1,512})(?P=q)""")


REVERSE = re.compile(
    r"(?im)(?:^|[ \t])(?:with|use|enter|type|try|assigned|selected|chose|set)[ \t]+"
    r"(?P<value>[^\s]{4,256})[ \t]+(?:as|for)[ \t]+(?:(?:my|the|your)[ \t]+)?"
    r"(?P<label>password|passcode|pin|passphrase|access token|api key)\b")
STATUS_PHRASE = re.compile(r"(?i)^(?:invalid|wrong|expired|weak|incorrect)\s+(?:[\w-]+\s+){1,}[\w-]+$")


XML_VALUE = re.compile(r"(?i)<(?P<label>password|passphrase|token|api_key)>\s*(?P<value>[^<\r\n]{1,512})</(?P=label)>")
SECTION = re.compile(r"(?m)^\s*\[[\w.-]{1,60}\][ \t]*(?:\#[^\r\n]*)?$")
SECTION_TOKEN = re.compile(r"""(?im)^[ \t]*(?P<label>token)[ \t]*=[ \t]*['"]?(?P<value>[\w.+/@!-]{5,256})(?=['"\s;#]|$)""")
BEARER = re.compile(r"(?im)^\s*(?:proxy-)?(?P<label>authorization)[ \t]*:[ \t]*bearer[ \t]+(?P<value>[\w.~+/=-]{12,256})(?=\s|$)")
SELECTOR = re.compile(r"""(?:document|form|root)\.querySelector\(['"][\w.# -]{1,60}['"]\);?""")

def disclosures(text: str) -> list[Hit]:
    found = []
    for pattern, name in ((XML_VALUE, "xml-literal"), (SECTION_TOKEN, "section-token"), (BEARER,"bearer-context"),
                          (UTTERANCE, "direct-disclosure"), (ARGUMENT, "literal-argument"),
                          (REVERSE, "reverse-disclosure")):
        for m in pattern.finditer(text):
            label = m["label"].lower()
            if pattern is SECTION_TOKEN and not SECTION.search(text,0,m.start()):
                continue
            direct = text[m.end("label"):m.start("value")].strip()
            if pattern is UTTERANCE and direct in (":", "=") and label in {"password","passphrase","api_key","api-key","apikey","token"}:
                continue  # The assignment parser owns quoted and bare values.
            start, end = m.span("value")
            value = m["value"].strip()
            if not value or value.startswith("[REDACTED]") or SLOT.fullmatch(value) or REFERENCE.fullmatch(value):
                continue
            if pattern is UTTERANCE:
                if direct == "=" and SELECTOR.fullmatch(value):
                    continue
                if (DISCUSSION.match(value) and not re.search(r"[0-9@#!$%&*]", value)
                        and not (label in ("password", "passphrase") and STATUS_PHRASE.fullmatch(value))):
                    continue
                # Keep the entire rest of a line for unquoted passphrases.
                if end-start == 1024:
                    raise ValueError("disclosure too long")
                end = start+len(value)
            category = ("database" if label in {"connection string","database url"} else
                        "api_key" if "key" in label or label=="api credential" else "access_token" if "token" in label or pattern is BEARER else "password")
            found.append(Hit(category,"airlock",VERSION,name,start,end,.92,"critical",
                             "direct-attribution","source" if pattern is ARGUMENT else "conversation"))
            if len(found) > MAX_HITS:
                raise ValueError("disclosure count")
    return found

DESTINATIONS = {"https://chatgpt.com": "ai", "https://gemini.google.com": "ai",
                "https://claude.ai": "ai", "https://mail.google.com": "email"}


def profile(origin: str, cfg: dict) -> tuple[str, str]:
    selected = cfg.get("destinations", {}).get(origin)
    if selected:
        return selected["kind"], selected["paste"]
    return DESTINATIONS.get(origin, "unknown"), "standard"


def explain(decision, kinds, findings, destination):
    if decision == "UNABLE_TO_VERIFY":
        return "A required check did not complete. Nothing is approved for insertion."
    if decision == "ALLOW":
        return "All required checks completed without an actionable match."
    hits = [h for f in findings for h in f.provenance]
    if decision == "WARN":
        if any(h.context == "placeholder" for h in hits):
            why = "This looks like a placeholder, but it could be a password in use."
        elif any(h.category == "phone" for h in hits):
            why = "This number may be a reference or a personal phone number."
        else:
            why = "The context is ambiguous. A sensitive value may be present."
    elif any(h.rule in ("direct-disclosure", "reverse-disclosure") for h in hits):
        why = "The message appears to state a credential directly."
    elif any(h.context == "assignment" or h.rule == "literal-argument" for h in hits):
        why = "A credential field contains a possible literal value."
    elif any(h.evidence == "checksum" for h in hits):
        why = "An identifier passed its format and checksum test."
    elif any(h.rule == "generic-api-key" for h in hits):
        why = "A key-like value matched a keyword and entropy rule."
    else:
        why = "A sensitive data pattern matched."
    context = next((name for name in ("json","source","shell","log","documentation","configuration","conversation")
                    if name in kinds), "text")
    return why + " Context · " + context + " / " + destination + "."
