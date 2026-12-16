"""Serial requests, parallel isolated detectors, no text cache."""
import atexit
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from contextual import classify, explain, interpret, profile
from pathlib import Path
import threading
import time

from adapters import Health, Worker
from model import SECRET, Finding, VERSION, correlate, policy_file, policy, redact, validate_text
from residual import verify
from rules import build, recognize
from install_paths import DATA, INSTALLED

SHIPPED = Path(__file__).with_name("policy.json")
DEFAULT = DATA / "policy.json" if INSTALLED else SHIPPED


@dataclass(frozen=True)
class Decision:
    action: str
    findings: tuple[Finding, ...]
    health: str
    replacement: str | None = None
    verification: str = "not_requested"

    contexts: tuple[str, ...] = ()
    destination: str = "unknown"

    @property
    def explanation(self):
        return explain(self.action, self.contexts, self.findings, self.destination)

    @property
    def categories(self):
        return tuple(sorted({hit.category for f in self.findings for hit in f.provenance}))

    @property
    def detectors(self):
        return tuple(sorted({hit.detector + "/" + hit.rule for f in self.findings for hit in f.provenance}))


class Pipeline:
    def __init__(self, config=DEFAULT):
        self.cfg = policy_file(config)
        self.rules = build(self.cfg)
        self.workers = [Worker(name, self.cfg) for name in ("gitleaks", "presidio")]
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.local = Health("airlock", VERSION)
        self.lock = threading.Lock()

    def close(self):
        self.pool.shutdown()
        for w in self.workers:
            w.close()

    def status(self):
        return [asdict(s) for s in [self.local, *(w.state for w in self.workers)]]

    def detect(self, text):
        validate_text(text)
        tasks = {w.state.detector: self.pool.submit(w.scan, text) for w in self.workers}
        t = time.perf_counter()
        try:
            local = recognize(text, self.rules)
            self.local.available = self.local.initialized = True
            self.local.result = "findings" if local else "clean"
        except Exception:
            self.local.available = False
            self.local.failures += 1
            self.local.result = "error"
            local = None
        self.local.duration_ms = round((time.perf_counter()-t)*1000, 3)
        return {"airlock": local, **{k: f.result() for k, f in tasks.items()}}

    def decide(self, text, parts, origin, authorized, action="paste"):
        decision = self._evaluate(text, parts, origin, authorized, action)
        contexts = classify(text)
        if any(h.category in SECRET for f in decision.findings for h in f.provenance):
            contexts += ("suspected-credential",)
        return replace(decision, contexts=contexts, destination=profile(origin, self.cfg)[0])

    def _evaluate(self, text, parts, origin, authorized, action):
        complete = all(parts.get(name) is not None for name in ("airlock", "gitleaks", "presidio"))
        hits = [h for values in parts.values() if values for h in values]
        findings = tuple(correlate(text, interpret(text, hits), self.cfg, origin, complete, action))
        choice = policy(findings, action, origin, authorized, complete)
        if choice == "UNABLE_TO_VERIFY":
            failure = "timeout" if any(s["result"] == "timeout" for s in self.status()) else "incomplete"
            return Decision(choice, findings, failure)
        if choice == "ALLOW":
            return Decision(choice, findings, "ok")
        if any(h.evidence == "incomplete" for h in hits):
            return Decision("BLOCK", findings, "ok", verification="rejected")
        candidate = redact(text, findings, self.cfg)
        if candidate is None:
            return Decision("BLOCK", findings, "ok", verification="rejected")
        verdict = verify(text, findings, candidate)
        if verdict != "verified":
            return Decision("WARN" if choice == "WARN" else "BLOCK", findings, "ok", verification=verdict)
        check = self.detect(candidate)
        if any(check.get(k) is None for k in ("airlock", "presidio", "gitleaks")):
            return Decision("UNABLE_TO_VERIFY", findings, "verification_failed", verification="incomplete")
        if interpret(candidate, [h for rows in check.values() for h in rows]):
            return Decision("BLOCK", findings, "ok", verification="rejected")
        return Decision(choice, findings, "ok", candidate, "verified")

    def scan(self, text, origin, authorized, action="paste"):
        if not self.lock.acquire(blocking=False):
            return Decision("UNABLE_TO_VERIFY", (), "busy")
        try:
            if origin != authorized or action not in ("paste", "inspect", "submit"):
                return Decision("UNABLE_TO_VERIFY", (), "unsupported")
            return self.decide(text, self.detect(text), origin, authorized, action)
        finally:
            self.lock.release()


_service = None


def get_service():
    global _service
    if _service is None:
        _service = Pipeline()
        atexit.register(_service.close)
    return _service


def scan(text, origin, authorized, action="paste"):
    return get_service().scan(text, origin, authorized, action)
