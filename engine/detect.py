"""Bounded, offline pattern matching. Nothing here tests credential validity."""
import re
from dataclasses import dataclass

MAX_BYTES = 16_384
MASK = "[REDACTED]"


@dataclass(frozen=True)
class Decision:
    categories: tuple[str, ...]
    detectors: tuple[str, ...]
    replacement: str | None = None


# Keep alternatives bounded and avoid repeated, overlapping variable-width groups.
RULES = (
    ("api_key", "google-key", r"(?<![\w-])AIza[\w-]{35}(?![\w-])"),
    ("api_key", "sk-key", r"(?<![\w-])sk-[\w-]{20,256}(?![\w-])"),
    ("private_key", "pem-header", r"-----BEGIN (?:[A-Z0-9]+ ){0,3}PRIVATE KEY-----"),
    ("password", "password-assignment",
     r"""(?i)(?<!\w)['"]?(?:password|passwd|pwd|db_password)['"]?[ \t]{0,32}[:=][ \t]{0,32}(?=["']?[^\s"'$,;{}])"""),
    ("access_token", "github-token", r"(?<!\w)(?:gh[pousr]_[a-zA-Z0-9]{36,255}|github_pat_[\w]{60,255})(?!\w)"),
    ("access_token", "bearer", r"(?i)\bbearer[ \t]{1,16}[-a-z0-9._~+/]{12,}"),
    ("database", "db-uri",
     r"(?i)\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis[s]?|mssql)://[^\s/@:]+:[^\s/@]+@"),
    ("email", "ascii-email",
     r"(?<![a-zA-Z0-9._%+-])[a-zA-Z0-9._%+-]{1,64}@[a-zA-Z0-9.-]{1,190}\.[a-zA-Z]{2,63}\b"),
    ("phone", "international-phone", r"(?<!\w)\+[1-9](?:[ .-]?[0-9]){9,14}(?![0-9])"),
    ("phone", "nanp-phone", r"(?<!\w)(?:\([2-9]\d\d\)|[2-9]\d\d)[ .-]?[2-9]\d\d[ .-]\d{4}(?!\w)"),
    ("personal_id", "us-ssn",
     r"(?<!\w)(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?!\w)"),
    ("personal_id", "in-pan", r"\b[A-Z]{3}[ABCFGHJLPT][A-Z][0-9]{4}[A-Z]\b"),
)
PATTERNS = [(category, name, re.compile(pattern, re.ASCII)) for category, name, pattern in RULES]


def matches(text: str):
    for category, name, pattern in PATTERNS:
        for hit in pattern.finditer(text):
            yield category, name, hit.span()


def scan(text: str) -> Decision:
    if not text or len(text.encode("utf-8")) > MAX_BYTES or "\x00" in text:
        raise ValueError("unsupported input")
    hits = list(matches(text))
    if not hits:
        return Decision((), ())
    categories = tuple(sorted({hit[0] for hit in hits}))
    detectors = tuple(sorted({hit[1] for hit in hits}))
    # Markers such as PEM headers do not delimit every byte of the secret.
    # Never offer to insert a partial credential or its surrounding context.
    if set(categories) <= {"email", "phone", "personal_id"}:
        pieces = []
        cursor = 0
        for start, end in sorted(h[2] for h in hits):
            if start >= cursor:
                pieces.extend((text[cursor:start], MASK))
            cursor = max(cursor, end)
        replacement = "".join(pieces) + text[cursor:]
    else:
        replacement = MASK
    if len(replacement.encode()) > MAX_BYTES or next(matches(replacement), None):
        replacement = None
    return Decision(categories, detectors, replacement)
