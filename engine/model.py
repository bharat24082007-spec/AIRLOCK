"""No source values in a finding. Offsets are half-open Unicode code point ranges."""
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
import re
import uuid

VERSION = "0.16.0-dev"
MAX_BYTES = 16_384
MAX_HITS = 256
SECRET = {"api_key", "access_token", "password", "database", "private_key", "configuration"}
CATEGORIES = SECRET | {"email", "phone", "personal_id", "aadhaar", "pan", "upi",
                       "bank_account", "ifsc", "organization", "college", "payment_card"}
LEVEL = {"low": 0, "medium": 1, "high": 2, "critical": 3}


@dataclass(frozen=True)
class Hit:
    category: str
    detector: str
    version: str
    rule: str
    start: int
    end: int
    confidence: float
    severity: str
    evidence: str
    context: str = "general"


@dataclass(frozen=True)
class Finding:
    id: str
    start: int
    end: int
    category: str
    confidence: float
    severity: str
    provenance: tuple[Hit, ...]
    recommended_action: str
    completeness: str = "complete"
    masked_preview: str = "[hidden]"

    def export(self):
        primary = self.provenance[0]
        band = ("ambiguous" if primary.evidence == "ambiguous" else
                "structural" if primary.evidence in ("checksum", "structure", "vendor-rule")
                else "contextual")
        return {**asdict(self), "basis": band, "detector": primary.detector, "version": primary.version,
                "rule": primary.rule, "evidence": primary.evidence, "context": primary.context}


def validate_text(text: str):
    if not isinstance(text, str) or not text or "\0" in text or len(text.encode()) > MAX_BYTES:
        raise ValueError("unsupported input")


def policy_file(path: Path):
    def unique(pairs):
        if len(pairs) != len(dict(pairs)):
            raise ValueError("duplicate policy key")
        return dict(pairs)

    with path.open("rb") as stream:
        data = stream.read(65537)
    if len(data) > 65536:
        raise ValueError("policy length")
    return validate_policy(json.loads(data.decode("utf-8"), object_pairs_hook=unique))


def validate_policy(cfg: dict) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("policy object")
    cfg.setdefault("destinations", {})
    sites = cfg["destinations"]
    if not isinstance(sites, dict) or len(sites) > 32:
        raise ValueError("destination count")
    for origin, settings in sites.items():
        if (len(origin)>200 or not re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+", origin)
                or not isinstance(settings, dict) or set(settings) != {"kind","paste"}
                or settings["kind"] not in ("ai","email","code","private","unknown")
                or settings["paste"] not in ("standard","strict","sanitize")):
            raise ValueError("invalid destination")
    if set(cfg) != {"destinations", "confidence", "presidio_min_score", "severity", "thresholds", "mask", "identifiers",
                    "approved_warnings", "sanitize_origins", "timeout_ms", "regions"}:
        raise ValueError("policy fields")
    for field in ("severity", "mask", "thresholds"):
        if not isinstance(cfg[field], dict) or not set(cfg[field]) <= CATEGORIES:
            raise ValueError("policy categories")
    if not set(cfg["severity"].values()) <= set(LEVEL):
        raise ValueError("severity")
    if not set(cfg["mask"].values()) <= {"full", "partial", "remove", "placeholder"}:
        raise ValueError("mask")
    if not all(type(n) in (float, int) and 0 <= n <= 1
               for n in [cfg["confidence"], cfg["presidio_min_score"], *cfg["thresholds"].values()]):
        raise ValueError("threshold")
    if type(cfg["timeout_ms"]) is not int or not 1 <= cfg["timeout_ms"] <= 5000:
        raise ValueError("timeout")
    for key in ("regions", "approved_warnings", "sanitize_origins", "identifiers"):
        if not isinstance(cfg[key], list) or len(cfg[key]) > 32:
            raise ValueError("collection")
    if not cfg["regions"] or not set(cfg["regions"]) <= {"IN", "US", "GB"}:
        raise ValueError("region")
    if not all(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", r) for r in cfg["approved_warnings"]):
        raise ValueError("rule ID")
    if not all(re.fullmatch(r"https://[a-z0-9.-]{1,128}", r) for r in cfg["sanitize_origins"]):
        raise ValueError("origin")
    for spec in cfg["identifiers"]:
        if (set(spec) != {"prefix", "digits", "category"}
                or spec["category"] not in {"organization", "college"}
                or not re.fullmatch(r"[A-Z][A-Z0-9_-]{1,20}", spec["prefix"])
                or type(spec["digits"]) is not int or not 3 <= spec["digits"] <= 18):
            raise ValueError("identifier")
    return cfg


def ambiguous(text, h, cfg):
    """Weaken a decision only if *every* overlapping signal is ambiguous."""
    if h.evidence == "ambiguous":
        return h.confidence < cfg["thresholds"].get(h.category, cfg["confidence"])
    if h.category == "phone":
        prefix = text[max(0, h.start-45):h.start]
        if re.search(r"(?i)\b(?:order|invoice|tracking|parcel|shipment|build|issue|receipt|ticket|batch|job)"
                     r"(?: (?:id|number|reference|no\.?))?[ \t:#=-]{1,8}$", prefix) and re.fullmatch(
                         r"\d{9,12}", text[h.start:h.end], re.ASCII):
            return h.confidence < cfg["thresholds"].get("phone", 1.01)
    if h.category in SECRET:
        return False
    return (h.rule in cfg["approved_warnings"] or LEVEL[h.severity] <= 1 or
            h.confidence < cfg["thresholds"].get(h.category, cfg["confidence"]))


def correlate(text: str, hits: list[Hit], cfg: dict, origin: str, complete=True, operation: str = "inspect"):
    if len(hits) > MAX_HITS * 3:
        raise ValueError("findings overflow")
    groups = []
    for h in sorted(set(hits), key=lambda x: (x.start, x.end, x.detector, x.rule, x.category)):
        if (not 0 <= h.start < h.end <= len(text) or h.category not in CATEGORIES
                or not 0 <= h.confidence <= 1 or h.severity not in LEVEL):
            raise ValueError("invalid detector response")
        if not groups or h.start >= groups[-1][1]:
            groups.append([h.start, h.end, []])
        groups[-1][1] = max(groups[-1][1], h.end)
        groups[-1][2].append(replace(h, severity=cfg["severity"].get(h.category, h.severity)))
    if len(groups) > MAX_HITS:
        raise ValueError("findings overflow")
    output = []
    for start, end, group in groups:
        # Prefer credentials, then concrete evidence over generic guesses. Never add scores.
        group.sort(key=lambda h: (h.category not in SECRET, -h.confidence,
                                  -LEVEL[h.severity], h.category, h.detector, h.rule))
        top = group[0]
        severity = max((h.severity for h in group), key=LEVEL.get)
        mode = cfg.get("destinations", {}).get(origin, {}).get("paste", "standard")
        # Only a standalone, explicitly typed business ID under standard paste policy.
        # Keep mixed content, phone formatting, other evidence and stricter policies.
        business = (operation == "paste" and complete and mode == "standard" and origin not in cfg["sanitize_origins"]
                and origin.startswith("https://") and "phone" not in cfg["thresholds"]
                and "phone" not in cfg["severity"] and all(h.category == "phone" for h in group)
                and re.fullmatch(r"(?i)(?:(?:job|ticket|order|batch|build|shipment|invoice|serial|"
                                 r"package) (?:reference|number|tracking|id|no[.]?)|queue item) ", text[:start])
                and end == len(text) and re.fullmatch("[0-9]{10}", text[start:end]))
        action = "BLOCK"
        if not complete:
            action = "UNABLE_TO_VERIFY"
        elif business:
            action = "ALLOW"
        elif mode == "strict":
            action = "BLOCK"
        elif (mode == "sanitize" or origin in cfg["sanitize_origins"]) and not any(h.category in SECRET for h in group):
            action = "SANITIZE"
        elif all(ambiguous(text, h, cfg) for h in group):
            action = "WARN"
        output.append(Finding(str(uuid.uuid4()), start, end, top.category, top.confidence,
                              severity, tuple(group), action, "complete" if complete else "partial"))
    return output


def policy(findings, action, origin, authorized, complete):
    if not complete or origin != authorized or action not in ("paste", "inspect", "submit"):
        return "UNABLE_TO_VERIFY"
    choices = {f.recommended_action for f in findings}
    for choice in ("UNABLE_TO_VERIFY", "BLOCK", "SANITIZE", "WARN"):
        if choice in choices:
            return choice
    return "ALLOW"


def redact(text, findings, cfg):
    """Build a candidate. A separate, complete second scan must still pass."""
    parts, cursor = [], 0
    for f in findings:
        if not cursor <= f.start < f.end <= len(text):
            raise ValueError("invalid replacement range")
        original = text[f.start:f.end]
        mode = cfg["mask"].get(f.category, "full")
        replacement = "[REDACTED]"
        if mode == "placeholder":
            replacement = "[" + f.category.upper() + "]"
        elif mode == "remove":
            replacement = ""
        elif (mode == "partial" and len(original) >= 8 and len({h.category for h in f.provenance}) == 1
              and f.category in {"phone", "bank_account", "aadhaar", "personal_id", "payment_card"}):
            replacement = "••••" + original[-2:]
        parts.extend((text[cursor:f.start], replacement))
        cursor = f.end
    candidate = "".join(parts) + text[cursor:]
    # Independent literal survival check, including a repeated value outside a recognized context.
    if (not candidate or len(candidate.encode()) > MAX_BYTES or
            any(text[h.start:h.end] in candidate for f in findings for h in f.provenance)):
        return None
    return candidate
