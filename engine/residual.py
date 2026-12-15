"""Independent, conservative checks on selected text only. Never persist targets."""
import base64
import re
import unicodedata
from urllib.parse import unquote

from model import Finding, MAX_BYTES, MAX_HITS, validate_text


def folded(value: str) -> str:
    visible = "".join(ch for ch in value if unicodedata.category(ch) != "Cf")
    return unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", visible).casefold())


def designated(text: str, target: str) -> tuple[tuple[int, int], ...]:
    """Experimental operation-scoped exact match. Fail on ambiguous overlapping edits."""
    validate_text(text)
    validate_text(target)
    result = []
    pos = text.find(target)
    while pos != -1:
        if len(result) >= MAX_HITS or (result and pos < result[-1][1]):
            raise ValueError("ambiguous designation")
        result.append((pos, pos + len(target)))
        pos = text.find(target, pos + 1)
    return tuple(result)


def survives(target: str, candidate: str) -> bool:
    """Check one percent layer, contiguous standard/url-safe base64 and fragments."""
    needle = folded(target)
    if not needle:
        return True
    decoded = unquote(candidate, errors="strict")
    view = folded(decoded)
    if (needle in view or needle in folded(candidate)
            or folded(unquote(target, errors="strict")) in view):
        return True
    if len(needle) >= 6 and any(needle[i:i+6] in view for i in range(len(needle)-5)):
        return True
    return any(encode(target.encode()).decode().rstrip("=") in decoded
               for encode in (base64.b64encode, base64.urlsafe_b64encode))


# Anchored envelopes for edits. These do not discover spans or set policy.
MASK = r"\[REDACTED\]"
QUOTED = rf"""(?:{MASK}|'{MASK}'|"{MASK}")"""
KEY = r"[a-z_][a-z_.-]{0,63}"
LABEL = (r"(?:password|passphrase|passcode|pin|token|secret|access (?:code|phrase)|"
         r"recovery code|api key|authentication token|connection string|fallback factor|"
         r"mot de passe|contraseña|clave|पासवर्ड|पिन|పిన్|パスワード)")
ASSIGN = rf"{KEY} *= *{QUOTED}"
FORMS = [re.compile(p, re.I) for p in (
    rf"(?:export +)?{ASSIGN}(?: +{ASSIGN}){{0,15}}",
    rf"{KEY} *, *{KEY} *= *{QUOTED} *, *{QUOTED}",
    rf"{KEY}\( *{QUOTED} *\)",
    rf"<(?P<name>{KEY})>{MASK}</(?P=name)>",
    rf"(?:authorization: +)?bearer +{MASK}",
    rf"(?:(?:my|our|the|temporary|set|le|la|mi|mera|मेरा) +)?{LABEL}"
    rf"(?: +for +(?:(?:the|this|my|new) +){{0,2}}[a-z]{{1,32}})?"
    rf"(?: *: *| +(?:is|est|es|reads|to|hai|है|ఇది) +){QUOTED}",
    rf"(?:use|try signing in with|they assigned) +{MASK} +(?:as|for) +(?:your|my|the) +{LABEL}\.?",
    rf"(?:order +#|contact +|(?:round|step|item|row|line) +[0-9]{{1,2}} +)?{MASK}",
)]


def supported(line: str) -> bool:
    # Ignore leading decorative symbols only for grammar checking. Never
    # transform the source, offsets, or output with this representation.
    line = line.strip()
    if line and unicodedata.category(line[0]) == "So":
        line = line[1:].lstrip()
    if any(p.fullmatch(line) for p in FORMS):
        return True
    # Standalone mask list. Permit short Unicode annotations, no assignments,
    # numbers, credential cues, or expressions between masks.
    pieces = line.split("[REDACTED]")
    if len(pieces) < 3 or any(p.strip(" /") for p in pieces[1:-1]):
        return False
    return all(len(p) <= 16 and len(folded(p).split()) <= 2
               and len("".join(c for c in folded(p) if c.isalpha() or c.isspace()).split()) <= 1
               and not re.search(LABEL+"|otp|credential|key", folded(p), re.I)
               and all(c.isspace() or unicodedata.category(c) in
                       {"So", "Sk", "Mn", "Mc", "Lo", "Cf", "Ll"} for c in p)
               for p in (pieces[0], pieces[-1]))


def verify(text: str, findings: tuple[Finding, ...], candidate: str) -> str:
    """Independently replay only full masks and reject unexplained value-like context."""
    if not findings or not candidate or len(candidate.encode()) > MAX_BYTES:
        return "rejected"
    if candidate.count("[REDACTED]") != len(findings):
        return "rejected"
    cursor = 0
    expected = []
    for f in findings:
        if (not cursor <= f.start < f.end <= len(text) or f.completeness != "complete"
                or not f.provenance or any((h.start, h.end) != (f.start, f.end) for h in f.provenance)):
            return "unsupported"
        value = text[f.start:f.end]
        if not any(c.isalnum() for c in value) or any(c in value for c in "()\r\n"):
            return "unsupported"
        if (f.start and text[f.start-1] not in " \t\n\r:=#<>\"'(" and f.start != cursor
                or f.end < len(text) and text[f.end] not in " \t\n\r,;<>\"')"):
            return "unsupported"
        expected.extend([text[cursor:f.start], "[REDACTED]"])
        cursor = f.end
    expected.append(text[cursor:])
    if "".join(expected) != candidate:
        return "rejected"
    try:
        if any(survives(text[f.start:f.end], candidate) for f in findings):
            return "rejected"
    except UnicodeError:
        return "unsupported"
    for line in candidate.splitlines():
        if not line.strip() or re.fullmatch(r"(?i)\[[a-z_-]{1,24}\]|reply:", line.strip()):
            continue
        if not supported(line):
            return "unsupported"
    return "verified"
