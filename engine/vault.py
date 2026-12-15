"""Bounded selected edits and an in-memory, single-use review protocol."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import time
from typing import Callable
from unicodedata import normalize
import uuid

from model import MAX_BYTES, VERSION, validate_text

Span = tuple[int, int]
MASK = "[REDACTED]"
MAX_TARGETS = 24
MAX_SPANS = 256
MAX_TARGET_BYTES = 512
POLICY = "vault-1"
ENGINES = ("airlock", "gitleaks", "presidio")


class Refusal(ValueError):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def digest(text: str) -> str:
    return sha256(text.encode()).hexdigest()


def target_set(values: object) -> tuple[str, ...]:
    if type(values) is not list or len(values) > MAX_TARGETS:
        raise Refusal("unsupported")
    targets = []
    for target in values:
        if type(target) is not str or not target or "\0" in target or len(target.encode()) > MAX_TARGET_BYTES:
            raise Refusal("unsupported")
        if target not in targets:
            targets.append(target)
    return tuple(targets)


def occurrences(text: str, targets: tuple[str, ...]) -> list[tuple[int, int, int]]:
    """Expose all exact code-point matches, including overlaps, without values."""
    validate_text(text)
    matches = []
    for index, target in enumerate(targets):
        start = text.find(target)
        while start >= 0:
            if len(matches) >= MAX_SPANS:
                raise Refusal("too_many_matches")
            end = start + len(target)
            matches.append((start, end, index))
            start = text.find(target, start + 1)
    return sorted(matches)


def ranges(source: str, values: object) -> tuple[Span, ...]:
    if type(values) is not list or not 1 <= len(values) <= MAX_SPANS:
        raise Refusal("unsupported")
    spans = []
    for row in values:
        if (type(row) is not list or len(row) != 2 or any(type(i) is not int for i in row)
                or not 0 <= row[0] < row[1] <= len(source)):
            raise Refusal("invalid_ranges")
        if len(source[row[0]:row[1]].encode()) > MAX_TARGET_BYTES:
            raise Refusal("unsupported")
        spans.append(tuple(row))
    ordered = tuple(sorted(set(spans)))
    if any(a[1] > b[0] for a, b in zip(ordered, ordered[1:])):
        raise Refusal("overlapping_ranges")
    return ordered


def candidate_for(source: str, selections: tuple[Span, ...]) -> str:
    chunks, cursor = [], 0
    for start, end in selections:
        chunks.extend((source[cursor:start], MASK))
        cursor = end
    result = "".join(chunks) + source[cursor:]
    validate_text(result)
    return result


def check_edits(source: str, selections: tuple[Span, ...], targets: tuple[str, ...], candidate: str) -> None:
    """Verify exact edits by consuming untouched text and masks from the end."""
    checked = ranges(source, [list(span) for span in selections])
    if checked != selections:
        raise Refusal("invalid_ranges")
    end_source = len(source)
    end_output = len(candidate)
    for start, end in reversed(checked):
        tail = source[end:end_source]
        expected = MASK + tail
        prior = end_output - len(expected)
        if prior < 0 or candidate[prior:end_output] != expected:
            raise Refusal("verification_failed")
        end_source, end_output = start, prior
    if candidate[:end_output] != source[:end_source]:
        raise Refusal("verification_failed")
    values = set(targets)
    values.update(source[a:b] for a, b in selections)
    canonical_output = normalize("NFC", candidate)
    if any(value in candidate or normalize("NFC", value) in canonical_output for value in values):
        raise Refusal("mandatory_target_remains")


@dataclass(frozen=True)
class Review:
    key: str
    source: str
    selections: tuple[Span, ...]
    targets: tuple[str, ...]
    candidate: str
    output: str
    policy: str
    expires: float
    state: str = "candidate"
    additional: int = 0

    @classmethod
    def create(cls, body: dict, policy: str, now: float) -> "Review":
        source = body["text"]
        validate_text(source)
        selected = ranges(source, body["ranges"])
        targets = target_set(body["targets"])
        candidate = candidate_for(source, selected)
        return cls(str(uuid.uuid4()), source, selected, targets, candidate,
                   digest(candidate), policy, now+300)


Scan = Callable[[str], list[dict]]
Audit = Callable[[str], None]


class Session:
    """One dedicated port. No persisted content, values, fingerprints or grants."""
    def __init__(self, scan: Scan, audit: Audit, policy: Callable[[], str],
                 clock: Callable[[], float] = time.monotonic):
        self.scan = scan
        self.audit = audit
        self.policy = policy
        self.clock = clock
        self.review: Review | None = None
        self.opened = False
        self.pending: str | None = None

    def reset(self) -> None:
        self.review = None
        self.pending = None

    def current(self, body: dict) -> Review:
        r = self.review
        if r is None or self.clock() >= r.expires or body["review"] != r.key or body["output"] != r.output:
            raise Refusal("stale")
        if r.policy != self.policy():
            raise Refusal("policy_changed")
        return r

    def handle(self, body: dict) -> dict:
        try:
            return self._handle(body)
        except Refusal as exc:
            self.reset()
            self.audit("refused")
            return {"status": exc.reason}
        except (ValueError, TypeError, UnicodeError, KeyError):
            self.reset()
            self.audit("refused")
            return {"status": "unsupported"}

    def _handle(self, body: dict) -> dict:
        op = body.get("op")
        fields = {
            "open": set(), "scan": {"text"}, "matches": {"text", "targets"},
            "preview": {"text", "targets", "ranges"},
            "verify": {"review", "output"}, "approve": {"review", "output", "acknowledge"},
            "release": {"review", "output", "method"}, "result": {"method", "success"},
            "clear": set(), "cancel": set(), "designation": set(), "selection": set(),
        }
        if type(op) is not str or op not in fields or set(body) != fields[op] | {"op"}:
            raise Refusal("unsupported")
        if op == "open" and not self.opened:
            self.audit("opened")
            self.opened = True
            return {"status": "opened", "version": VERSION}
        if not self.opened or op == "open":
            raise Refusal("stale")
        if op in ("clear", "cancel", "designation", "selection"):
            self.reset()
            self.audit({"clear": "cleared", "cancel": "cancelled",
                        "designation": "designated", "selection": "selected"}[op])
            return {"status": "ok"}
        if op == "matches":
            self.reset()
            return {"status": "ok", "matches": occurrences(body["text"], target_set(body["targets"]))}
        if op == "scan":
            self.reset()
            self.audit("scan_requested")
            findings = self.scan(body["text"])
            self.audit("scan_complete")
            return {"status": "complete", "findings": findings}
        if op == "preview":
            self.reset()
            r = Review.create(body, self.policy(), self.clock())
            self.audit("candidate_generated")
            self.review = r
            return {"status": "candidate", "review": r.key, "output": r.output, "candidate": r.candidate}
        if op == "result":
            if self.pending is None or body["method"] != self.pending or type(body["success"]) is not bool:
                raise Refusal("stale")
            method = self.pending
            self.reset()
            stage = {"copy": "copied", "save": "save_requested", "receipt": "receipt_requested"}[method]
            self.audit(stage if body["success"] else "handoff_failed")
            return {"status": "ok"}
        r = self.current(body)
        if op == "verify" and r.state == "candidate":
            if digest(r.candidate) != r.output:
                raise Refusal("verification_failed")
            check_edits(r.source, r.selections, r.targets, r.candidate)
            findings = self.scan(r.candidate)
            if r.policy != self.policy():
                raise Refusal("policy_changed")
            self.audit("verified")
            self.review = replace(r, state="verified", additional=len(findings))
            return {"status": "verified", "findings": findings}
        if op == "approve" and r.state == "verified" and type(body["acknowledge"]) is bool:
            if r.additional and not body["acknowledge"]:
                raise Refusal("additional_findings")
            self.audit("approved")
            self.review = replace(r, state="approved")
            return {"status": "approved"}
        if op == "release" and r.state == "approved" and body["method"] in ("copy", "save", "receipt"):
            if digest(r.candidate) != r.output:
                raise Refusal("verification_failed")
            check_edits(r.source, r.selections, r.targets, r.candidate)
            self.audit("handoff_authorized")
            self.current(body)
            self.review = None
            self.pending = body["method"]
            return {"status": "authorized", "output": r.output,
                    "receipt": {"version": VERSION, "policy": POLICY,
                                "selected_ranges": len(r.selections), "additional_findings": r.additional,
                                "verification": "selected_only"}}
        raise Refusal("stale")


def policy_digest(config: dict) -> str:
    return digest(json.dumps([VERSION, POLICY, config], sort_keys=True, separators=(",", ":")))
