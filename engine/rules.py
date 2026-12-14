"""Bounded local recognizers. Configuration permits literal prefixes, never executable patterns."""
import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Callable

from contextual import disclosures, nonliteral
from detect import PATTERNS
from model import Hit, MAX_HITS, SECRET, VERSION

# Verhoeff dihedral group multiplication and decimal permutations.
_D = ("0123456789", "1234067895", "2340178956", "3401289567", "4012395678",
      "5987604321", "6598710432", "7659821043", "8765932104", "9876543210")
_P = ("0123456789", "1576283094", "5803796142", "8916043527",
      "9453126870", "4286573901", "2793806415", "7046913258")


def aadhaar(value: str) -> bool:
    digits = value.replace(" ", "").replace("-", "")
    if len(digits) != 12 or digits[0] in "01" or not digits.isascii() or not digits.isdigit():
        return False
    c = 0
    for i, digit in enumerate(reversed(digits)):
        c = int(_D[c][int(_P[i % 8][int(digit)])])
    return c == 0


def entropy(value: str) -> float:
    return -sum(n/len(value) * math.log2(n/len(value)) for n in Counter(value).values())


@dataclass(frozen=True)
class Rule:
    category: str
    name: str
    pattern: re.Pattern
    score: float = .94
    evidence: str = "structure"
    context: str = "general"
    validator: Callable[[str], bool] | None = None


def rule(category, name, expression, *args):
    return Rule(category, name, re.compile(expression, re.ASCII), *args)


def literal(value):
    # A bare null/boolean configuration value is different from a quoted password.
    if value in {"null", "None", "true", "false", "True", "False"}:
        return False
    v = value.strip(" \t\"'")
    return bool(v and v not in ("[REDACTED]", "[PASSWORD]", "[CONFIGURATION]") and
                not re.fullmatch(r"(?:\$\{[A-Z_][A-Z_0-9]*\}|\$[A-Z_][A-Z_0-9]*|"
                                 r"process\.env\.\w+|os\.environ\[['\"]\w+['\"]\]|"
                                 r"getenv\(['\"]\w+['\"]\))", v))


def build(cfg):
    rules = [Rule(c, n, p) for c, n, p in PATTERNS
             if n in ("google-key", "sk-key", "github-token", "ascii-email",
                      "international-phone", "nanp-phone", "us-ssn")]
    value = (r"""[ \t]{0,32}[:=][ \t]{0,32}(?P<value>"""
             r'''"(?:[^"\\\r\n]|\\[^\r\n])*"|'(?:[^'\\\r\n]|\\[^\r\n])*'|'''
             r'''(?:os\.environ\[['"]\w+['"]\]|getenv\(['"]\w+['"]\)|\$\{\w+\})(?=$|[\s,;}'"])|'''
             r'''[^\s,;'"}]+|["'][^\r\n]*)''')
    rules += [
        rule("password", "password-assignment",
             r"""(?i)(?<!\w)['"]?(?:password|passwd|pwd|[a-z][a-z0-9_]{0,40}_(?:password|passwd|pwd)|passphrase)['"]?""" + value,
             .97, "contextual", "assignment", literal),
        rule("configuration", "secret-setting",
             r"""(?i)(?<!\w)['"]?(?:client_secret|api[_-]?key|secret_key|auth_token|access_token)['"]?""" + value,
             .93, "contextual", "assignment", literal),
        rule("access_token", "authorization",
             r"(?i)\b(?:bearer[ \t]{1,16}(?P<bearer>[-a-z0-9._~+/]{12,}={0,2})|(?:proxy-)?authorization:[ \t]{0,16}(?:basic|token)[ \t]{1,16}(?P<basic>[-a-z0-9._~+/=]{6,}))",
             .97, "contextual", "header"),
        rule("access_token", "jwt-shape",
             r"\beyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{8,}"),
        rule("database", "db-uri",
             r"(?i)\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis[s]?|mssql)://[^\s/@:]*:[^\s/@]+@[^\s\"'<>]+",
             .99, "contextual", "connection"),
        rule("private_key", "pem-block",
             r"-----BEGIN (?:[A-Z0-9]+ ){0,3}PRIVATE KEY-----[\s\S]*?(?:-----END (?:[A-Z0-9]+ ){0,3}PRIVATE KEY-----|\Z)",
             .99, "structure", "key-material"),
        rule("pan", "pan",
             r"\b[A-Z]{3}[ABCFGHJLPT][A-Z][0-9]{4}[A-Z]\b"),
        rule("aadhaar", "verhoeff", r"(?<!\d)[2-9]\d{3}(?:[ -]?\d{4}){2}(?!\d)",
             .98, "checksum", "india", aadhaar),
        rule("phone", "in-mobile", r"(?<!\w)(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\w)",
             .86, "structure", "india"),
        rule("upi", "upi-handle",
             r"(?i)(?<![\w.-])[\w.-]{2,64}@(?:ok(?:sbi|axis|hdfcbank|icici)|ybl|ibl|axl|paytm|upi|apl|icici|sbi)(?![\w.-])",
             .92, "structure", "payments"),
        rule("ifsc", "ifsc", r"\b[A-Z]{4}0[A-Z0-9]{6}\b", .84, "structure", "india"),
        rule("bank_account", "account-context",
             r"(?i)\b(?:bank account|account(?: number| no\.?)?|a/c|acct)[ \t:#=-]{1,12}(?P<value>[0-9]{9,18})(?!\d)",
             .76, "suspected", "banking"),
        rule("configuration", "entropy-context",
             r"""(?i)\b(?:credential|signing_key|token|secret|session_id)[ \t"':=]{1,12}(?P<value>[a-z0-9+/_=-]{20,256})(?![a-z0-9+/_=-])""",
             .81, "entropy", "assignment", lambda x: entropy(x) >= 3.5),
    ]
    for item in cfg["identifiers"]:
        expression = r"(?<!\w)" + re.escape(item["prefix"]) + r"\d{" + str(item["digits"]) + r"}(?!\w)"
        rules.append(rule(item["category"], "local-" + item["category"], expression, .96,
                          "structure", "organization"))
    return rules


def recognize(text, rules):
    hits = disclosures(text)
    for r in rules:
        for match in r.pattern.finditer(text):
            start, end = match.span(match.lastgroup or 0)
            if r.validator and not r.validator(text[start:end]):
                continue
            if r.name in {"password-assignment", "secret-setting"}:
                if nonliteral(text, match):
                    continue
                if end - start > 1 and text[start] in "'\"" and text[end-1] == text[start]:
                    start, end = start+1, end-1
                elif match.span() == (0, len(text)):
                    start = 0  # Preserve the original standalone assignment behavior.
            evidence, context, score = r.evidence, r.context, r.score
            if r.name in {"password-assignment", "secret-setting"}:
                token = match["value"]
                # Quoted values, provider formats and co-located strong matches retain their force.
                if re.fullmatch(r"(?i)(?:example|placeholder|required|changeme|your[_-](?:api[_-]?key|password)|"
                                r"<[a-z][a-z_ -]{1,40}>|\*{3,}|x{4,}|\.{3,})", token):
                    evidence, context, score = "ambiguous", "placeholder", .4
                elif re.fullmatch(r"(?:[a-zA-Z_]\w*\.[a-zA-Z_]\w*|==?|>|[a-zA-Z_]\w*\(\))", token):
                    evidence, context, score = "ambiguous", "expression", .48
            hits.append(Hit(r.category, "airlock", VERSION, r.name, start, end, score,
                            "critical" if r.category in SECRET else "high", evidence, context))
            if len(hits) > MAX_HITS:
                raise ValueError("too many matches")
    return hits
