"""Bounded source relations. No execution, value decoding, network or persistence."""
from dataclasses import dataclass
import io
import re
import tokenize
import unicodedata
from typing import Iterator

from contextual import REFERENCE, SLOT, SELECTOR
from model import Hit, MAX_HITS, VERSION


@dataclass(frozen=True)
class Candidate:
    start: int
    end: int
    category: str
    relation: str
    quoted: bool = False
    complete: bool = True


# Normalize labels only. Indices always address the untouched Python string.
KEY = re.compile(r"""(?<![\w-])(?P<key>[\w.\u0900-\u097f\u0c00-\u0c7f\u200c-]{1,96})['"]?[ \t]{0,32}(?:[:：]|=>|=(?!=))[ \t]{0,32}""")
XML = re.compile(r"(?i)<(?P<key>[\w.:-]{1,96})(?:\s[^<>]{0,256})?>\s*(?P<v>[^<]{1,4096})</(?P=key)>")
CALL = re.compile(r"""(?i)(?<!\w)(?:(?:set|save|store|update|change|reset|with|put|assign|write|add)_?(?P<call>[\w]{2,64})\s*\(\s*|--(?P<flag>[\w-]{2,64})['"]?[ \t=]+)""")
HEADER = re.compile(r"""(?i)\b(?:proxy-)?authorization['"]?[ \t]*[:=][ \t]*['"]?(?:basic|bearer|token|apikey)\s+""")
NAMED = re.compile(
    r"""(?i)(?<!\w)(?:key|name|field)['"]?[ \t]*[:=][ \t]*['"]?(?P<key>[\w.-]{1,96})['"]?"""
    r"""(?:[ \t]*,[ \t]*|[ \t]+|\r?\n[ \t]+)['"]?(?:value|data)['"]?[ \t]*[:=][ \t]*""")
LABEL = (r"password|passphrase|passcode|pin|secret|access code|recovery code|login code|"
         r"challenge answer|security answer|recovery key|backup key|api key|(?:access |refresh |auth )?token|"
         r"mot de passe|code secret|contraseña|clave(?: de acceso)?|senha|passwort|पासवर्ड|पिन|"
         r"कूटशब्द|పాస్‌వర్డ్|పాస్వర్డ్|పిన్|కోడ్")
MODIFIER = (r"(?:[ \t]+(?:field|value|for|de|del|du|para|da|für|to)[ \t]+"
            r"(?:[\w'-]{1,30}[ \t]+){0,4}[\w'-]{1,30})?")
SPOKEN = re.compile(r"(?i)(?<!\w)(?P<label>" + LABEL + r")"
                    r"(?:[ \t]+(?:field|value))?" + MODIFIER +
                    r"(?:[ \t]*[:：=][ \t]*|[ \t]+(?:est|es|é|ist|hai|है|हैं|idi|undi|ఇది|"
                    r"reads|equals|is now|was|is|sera|será|c'est)[ \t:=]+)")
BACKWARD = re.compile(r"(?i)(?:^|\s)(?:typed|use|using|set|enter|choose|save|store|put|try|selected|"
                      r"chose|assigned|utilise|usa|escribe|utiliza)\s+"
                      r"""(?P<v>['"][^\r\n]{1,256}?['"]|[^\s]{2,256})\s+"""
                      r"(?:as|for|comme|como)\s+(?:(?:the|my|our|your|a|new|login|temporary|"
                      r"second|backup|mi|la|el|mon|le)\s+){0,4}(?P<label>" + LABEL + r")(?!\w)")
MARKER = re.compile(r"(?i)(?:example|placeholder|required|changeme|your[_-](?:api[_-]?key|password)|"
                    r"<[a-z][a-z_ -]{1,40}>|\*{3,}|x{4,}|\.{3,})")
STATUS = re.compile(r"(?i)(?:missing|incorrect|absent|stored|invalid|expired|unknown|wrong|"
                    r"required|optional|encrypted|hidden|reset|changed|strong|weak|protected|"
                    r"incorrecto|caducada|oublié|गलत|galat)(?:[.!?]| (?:for|in|du|dans|por|en) .*)?$")
BARE = re.compile(r"""[^\s,;'"}]+""")
CLOSERS = {"'": "'", '"': '"', "‘": "’", "“": "”", "\x60": "\x60"}
PUBLIC = {"traceid", "requestid", "publicid", "checksum", "sha256", "buildid", "cachekey"}
TECHNICAL = {"name", "count", "length", "policy", "type", "hint", "enabled", "status", "id", "url"}


def kind(key: str) -> str:
    key = unicodedata.normalize("NFKC", key).split(":")[-1]
    words = re.sub(r"([a-z])([A-Z])", r"\1_\2", key).lower()
    parts = re.split(r"[\s._-]+", words)
    flat = "".join(parts)
    if flat in PUBLIC:
        return "public"
    if parts[-1] in TECHNICAL:
        return "technical"
    if flat.endswith(("password", "passwd", "passphrase", "passcode", "motdepasse", "contraseña",
                      "senha", "passwort", "loginpin", "accesscode", "recoverycode", "logincode",
                      "backupcode", "challengeanswer", "securityanswer", "accessword")) or parts[-1] in {
                          "pwd", "pin", "pswd", "pass", "पासवर्ड", "पिन", "పిన్", "పాస్‌వర్డ్", "పాస్వర్డ్"}:
        return "password"
    if flat.endswith(("apikey", "accesskey", "signingkey", "privatekey", "secretkey",
                      "recoverykey", "backupkey", "apisecret", "clientsecret")) or parts[-1] in {
                          "secret", "credential"}:
        return "configuration"
    if parts[-1] in {"token", "bearer"} or flat.endswith(("authtoken", "accesstoken", "refreshtoken")):
        return "access_token"
    return ""


def value_at(text: str, pos: int, category: str, relation: str) -> Candidate | None:
    if pos >= len(text) or text[pos] in "\r\n":
        return None
    ref = REFERENCE.match(text, pos)
    if ref:
        return Candidate(pos, ref.end(), category, relation)
    ch = text[pos]
    if ch in CLOSERS:
        width = 3 if ch in "\"'" and text.startswith(ch*3, pos) else 1
        start = i = pos + width
        while i < len(text):
            if text.startswith(CLOSERS[ch]*width, i):
                tail = text[i+width:i+width+64].lstrip(" \t")
                if tail.startswith(("+", ".", "'", '"')) and relation in ("assignment", "named", "argument"):
                    return Candidate(start, i, category, relation, True, False)
                return Candidate(start, i, category, relation, True)
            i += 2 if text[i] == "\\" else 1
        return Candidate(pos, len(text), category, relation, True, False)
    if text.startswith("[REDACTED]", pos) and (pos+10 == len(text) or text[pos+10] in " \r\n\t,;<>)]}\"'"):
        return None
    if relation == "assignment" and ch in "|>" and re.match(r"[|>][-+]?\r?\n", text[pos:]):
        block = re.match(r"[|>][-+]?\r?\n(?P<v>(?:[ \t][^\r\n]*(?:\r?\n|$))+)", text[pos:])
        if block:
            start = block.start("v")
            return Candidate(pos+start, pos+start+len(block["v"].rstrip("\r\n")),
                             category, "block-scalar", True)
    slot = SLOT.match(text, pos)
    if slot and (slot.end() == len(text) or text[slot.end()] in " \n\r\t,;})]<>\"'"):
        return Candidate(pos, slot.end(), category, relation)
    if relation == "attribution":
        end = text.find("\n", pos)
        end = len(text) if end < 0 else end
        piece = text[pos:end].rstrip()
        if len(piece) > 1024:
            raise ValueError("unbounded attribution")
        end = pos + len(piece)
    else:
        match = BARE.match(text, pos)
        if not match:
            return None
        end = match.end()
        if relation in ("assignment", "named") and end < len(text):
            tail = text[end:].split("\n", 1)[0].strip()
            if tail.startswith("}") and len(tail)>1 and tail[1] not in " \t,;)]}":
                return Candidate(pos, end, category, relation, False, False)
            if (text[end] in " \t" and tail and tail[0] not in "#,;}]" and
                    not KEY.match(tail) and not tail.startswith("--")):
                return Candidate(pos, end, category, relation, False, False)
        if end < len(text) and text[end] in "'\"" and relation == "assignment":
            return Candidate(pos, end, category, relation, False, False)
    return Candidate(pos, end, category, relation)


def python_literals(text: str) -> Iterator[Candidate]:
    """Tuple assignments in simple Python snippets. Never evaluate an expression."""
    if len(text) > 4096 or "," not in text or "=" not in text:
        return
    starts = [0] + [i+1 for i,ch in enumerate(text) if ch == "\n"]
    statement = []
    try:
        for i, t in enumerate(tokenize.generate_tokens(io.StringIO(text).readline)):
            if i >= 1024:
                break
            if t.type in (tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT):
                continue
            if t.type != tokenize.NEWLINE:
                if t.string not in (",", "(", ")"):
                    statement.append(t)
                continue
            n = len(statement)//2
            if n >= 2 and len(statement)==2*n+1 and statement[n].string=="=":
                for key, item in zip(statement[:n], statement[n+1:]):
                    category = kind(key.string)
                    if key.type == tokenize.NAME and category and item.type == tokenize.STRING:
                        pos = starts[item.start[0]-1] + item.start[1]
                        if text[pos] in CLOSERS:
                            yield value_at(text, pos, category, "tuple")
            statement = []
    except (SyntaxError, tokenize.TokenError, ValueError, UnicodeError):
        return


def generate(text: str) -> Iterator[Candidate]:
    yield from python_literals(text)
    for pattern, relation in ((KEY, "assignment"), (NAMED, "named"), (CALL, "argument"), (HEADER, "header"),
                              (XML, "element"), (SPOKEN, "attribution"), (BACKWARD, "reverse")):
        for m in pattern.finditer(text):
            fields = m.groupdict()
            label = fields.get("key") or fields.get("call") or fields.get("flag") or fields.get("label")
            category = kind(label) if label else "access_token"
            if pattern in (SPOKEN, BACKWARD):
                category = category or "password"
            if not category:
                continue
            if pattern is SPOKEN:
                link = text[m.end("label"):m.end()].strip().lower()
                if link in ("=", ":", "：") and (kind(label) and " " not in label):
                    continue
                if link in ("is", "was", "hai", "है", "reads", "equals", "es") and re.fullmatch(
                        r"(?i)password|pin|passphrase|passcode|access code|recovery code|"
                        r"api key|auth token|access token|token|mot de passe|contraseña|पासवर्ड|पिन", label):
                    continue  # existing direct discourse recognizer
            if pattern in (XML, BACKWARD):
                a,b = m.span("v")
                if pattern is BACKWARD and text[a] in CLOSERS and text[b-1] == CLOSERS[text[a]]:
                    a,b = a+1,b-1
                yield Candidate(a,b,category,relation,pattern is XML)
            else:
                candidate = value_at(text, m.end(), category, relation)
                if candidate:
                    yield candidate


def classify_value(text: str, c: Candidate) -> str:
    raw = text[c.start:c.end]
    if c.category in {"public", "technical"}:
        return c.category
    if not c.quoted and SELECTOR.fullmatch(text[c.start:].split("\n", 1)[0]):
        return "technical"
    if not c.quoted and c.relation == "assignment" and raw in {"null", "None", "false", "true", "True", "False"}:
        if c.complete or text[c.end:c.end+1] in {"'", '"'}:
            return "technical"
    if not c.complete:
        return "incomplete"
    if not raw or raw == "[REDACTED]":
        return "empty"
    if c.quoted:
        return "literal"
    if REFERENCE.fullmatch(raw) or SLOT.fullmatch(raw) or re.fullmatch(r"(?i)YOUR_(?:API_KEY|TOKEN|PASSWORD|SECRET)", raw):
        return "reference"
    if c.relation == "attribution" and STATUS.fullmatch(raw):
        return "discussion"
    if c.category=="access_token" and re.fullmatch(r"X{20,}", raw) and re.search(
            r"(?i)(?:^|\s)token\s*=\s*$", text[:c.start]):
        return "technical"
    if MARKER.fullmatch(raw):
        return "example" if raw.lower() == "example" else "placeholder"
    if re.fullmatch(r"(?:[a-zA-Z_]\w*\.[a-zA-Z_]\w*|[a-zA-Z_]\w*\(\))", raw):
        return "ambiguous"
    return "literal"


def extract(text: str) -> list[Hit]:
    hits = []
    for i, c in enumerate(generate(text)):
        if i >= MAX_HITS:
            raise ValueError("candidate limit")
        label = classify_value(text, c)
        if label in {"public", "technical", "discussion", "reference", "empty"}:
            continue
        uncertain = label in {"ambiguous", "placeholder", "example"}
        hits.append(Hit(c.category, "airlock", VERSION, "aegis-" + c.relation, c.start, c.end,
                        .4 if uncertain else .95, "critical", "ambiguous" if uncertain else label,
                        "placeholder" if uncertain else c.relation))
    return hits
