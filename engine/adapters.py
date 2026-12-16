"""Bounded local Gitleaks and Presidio transports. No captured diagnostics are logged."""
import hashlib
import json
import os
from pathlib import Path
import re
from contextlib import closing
import threading
import time
from dataclasses import dataclass

from container_win import Process, checked, installation
from vendor_ids import RULES
from model import Hit, validate_text, MAX_HITS

TOOLS = Path(os.environ["LOCALAPPDATA"]) / "AIRLOCK-Tools-v1"
GITLEAKS = "8.30.1"
CLI_HASH = "17d87b3feb27b695cce7ff2f7af932528581d8f156b256fa6dd6538910b8dcb6"
BRIDGE_HASH = "6e85c901282588ba62a60a9cdebbd4b04ca56fdfe98dab2bf45840ba4af93275"
PRESIDIO = ["2.2.366", "3.8.21", "3.8.0"]
PII = {"PHONE_NUMBER": "phone", "IN_PAN": "pan", "IN_AADHAAR": "aadhaar",
       "EMAIL_ADDRESS": "email", "US_SSN": "personal_id", "CREDIT_CARD": "payment_card",
       "APP_ID": "organization"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def category(rule):
    if "private-key" in rule:
        return "private_key"
    if "password" in rule:
        return "password"
    if "connection-string" in rule or "database" in rule:
        return "database"
    if any(term in rule for term in ("token", "pat", "jwt", "github", "oauth")):
        return "access_token"
    return "api_key"


def rule_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", value):
        raise ValueError("unknown rule")
    return value


def cli_process(folder: Path, args: list[str], data: bytes, timeout: float) -> tuple[int, bytes]:
    """One-shot CLI diagnostics use their own token, wall time and report budget."""
    with closing(Process(folder, [str(folder / "gitleaks-cli.exe"), *args])) as child:
        expired = threading.Event()
        def stop() -> None:
            expired.set()
            child.kill()
        timer = threading.Timer(timeout, stop)
        timer.start()
        try:
            child.stdin.write(data)
            child.stdin.close()
            raw = child.stdout.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("report limit")
            child.wait(timeout)
            code = child.poll()
        finally:
            timer.cancel()
            timer.join()
            if expired.is_set():
                raise TimeoutError("CLI stopped")
        if code is None:
            raise ValueError("unexpected process state")
        return code, raw


def cli(text, timeout=5.0, executable=TOOLS / "gitleaks-cli.exe"):
    """Pinned upstream CLI rebuilt with patched dependencies. Keep only rule IDs."""
    started = time.perf_counter()
    result = {"engine": "gitleaks-cli", "version": None, "rules": [], "status": "error"}
    try:
        validate_text(text)
        if digest(executable) != CLI_HASH:
            raise ValueError("integrity")
        folder = installation("cli")
        if digest(folder / "gitleaks-cli.exe") != CLI_HASH:
            raise ValueError("staged CLI integrity")
        code, version = cli_process(folder, ["version"], b"", timeout)
        if code or version.decode().strip() != GITLEAKS:
            raise ValueError("version")
        result["version"] = GITLEAKS
        code, raw = cli_process(folder, ["stdin", "--no-banner", "--no-color",
                              "--ignore-gitleaks-allow", "--max-decode-depth=0", "--redact=100",
                              "--report-format=json", "--report-path=-", "--exit-code=23"],
                              text.encode(), timeout)
        if code not in (0, 23):
            raise ValueError("execution")
        report = json.loads(raw)
        if not isinstance(report, list) or bool(report) != (code == 23):
            raise ValueError("report")
        ids = sorted({rule_id(entry["RuleID"]) for entry in report})
        if not RULES.issuperset(ids):
            raise ValueError("unknown CLI rule")
        result.update(status="findings" if ids else "clean",
                      rules=[{"rule": r, "category": category(r)} for r in ids])
    except TimeoutError:
        result["status"] = "timeout"
    except (OSError, ValueError, KeyError, TypeError):
        result["status"] = "error"
    result["duration_ms"] = round((time.perf_counter()-started)*1000, 2)
    return result


@dataclass
class Health:
    detector: str
    version: str | None = None
    available: bool = False
    initialized: bool = False
    result: str = "not_run"
    duration_ms: float | None = None
    startup_ms: float | None = None
    failures: int = 0
    model: str | None = None
    stages_ms: dict | None = None
    isolated: bool = False
    failure_stage: str | None = None


class Worker:
    """One in-flight request. Parent owns the process lifetime, pipe and deadlines."""
    def __init__(self, engine, cfg):
        self.state = Health(engine)
        self.cfg = cfg
        self.child = None

    def close(self):
        p, self.child = self.child, None
        self.state.initialized = False
        self.state.isolated = False
        if p is not None:
            try:
                if p.poll() is None:
                    p.kill()
                p.wait(timeout=3)
            finally:
                p.close()

    def exchange(self, data, seconds):
        p = self.child
        expired = threading.Event()

        def abort():
            expired.set()
            if p.poll() is None:
                p.kill()

        timer = threading.Timer(seconds, abort)
        timer.daemon = True
        timer.start()
        try:
            if data is not None:
                p.stdin.write(json.dumps(data, ensure_ascii=False).encode() + b"\n")
                p.stdin.flush()
            line = p.stdout.readline(131073)
        finally:
            timer.cancel()
            timer.join()
            if expired.is_set():
                raise TimeoutError("detector timeout")
        if not line.endswith(b"\n") or len(line) > 131072:
            raise ValueError("worker framing")
        def unique(pairs: list) -> dict:
            if len(pairs) != len(dict(pairs)):
                raise ValueError("duplicate detector field")
            return dict(pairs)
        return json.loads(line, object_pairs_hook=unique)

    def start(self):
        t = time.perf_counter()
        if self.state.detector == "gitleaks":
            folder = installation("bridge")
            exe = folder / "bridge.exe"
            if digest(exe) != BRIDGE_HASH:
                raise ValueError("bridge integrity")
            args, expected = [str(exe)], "v" + GITLEAKS
        else:
            folder = checked("nlp", Path(__file__).parent, ("pii.py",))
            args = [str(folder / "python.exe"), "-I", "-B", "-S",
                    str(folder / "pii.py"), ",".join(self.cfg["regions"]),
                    str(self.cfg["presidio_min_score"])]
            expected = PRESIDIO
        self.child = Process(folder, args)
        self.state.isolated = True
        hello = self.exchange(None, 16)
        if self.state.detector == "presidio":
            if (type(hello) is not dict or set(hello) != {"versions", "ms"}
                    or type(hello["ms"]) is not dict or set(hello["ms"]) != {"presidio", "spacy_import", "model"}
                    or not all(type(v) in (int, float) and 0 <= v <= 16000 for v in hello["ms"].values())):
                raise ValueError("invalid initialization")
            self.state.stages_ms = hello["ms"]
            hello = hello["versions"]
        if hello != expected:
            raise ValueError("version mismatch")
        self.state.version = GITLEAKS if self.state.detector == "gitleaks" else PRESIDIO[0]
        if self.state.detector == "presidio":
            self.state.model = "en_core_web_sm@" + PRESIDIO[2] + " spacy@" + PRESIDIO[1]
        self.state.initialized = True
        self.state.startup_ms = round((time.perf_counter() - t)*1000, 2)

    def scan(self, text):
        t = time.perf_counter()
        stage = "input_validation"
        try:
            validate_text(text)
            if self.child is None:
                stage = "worker_startup"
                self.start()
            stage = "detector_exchange"
            nonce = os.urandom(16).hex()
            reply = self.exchange({"ID": nonce, "Text": text}, self.cfg["timeout_ms"]/1000)
            stage = "detector_response"
            if type(reply) is not dict or set(reply) != {"ID", "Hits"} or reply["ID"] != nonce:
                raise ValueError("stale response")
            rows = reply["Hits"]
            if not isinstance(rows, list) or len(rows) > MAX_HITS:
                raise ValueError("invalid output")
            hits = []
            for row in rows:
                if self.state.detector == "gitleaks":
                    if type(row) is not dict or set(row) != {"Rule", "Start", "End"}:
                        raise ValueError("invalid bridge fields")
                    rule = rule_id(row["Rule"])
                    if rule not in RULES:
                        raise ValueError("unknown vendor rule")
                    hit = Hit(category(rule), "gitleaks", GITLEAKS, rule, row["Start"],
                              row["End"], .91, "critical", "vendor-rule", "credential")
                else:
                    if type(row) is not list or len(row) != 5:
                        raise ValueError("invalid recognizer fields")
                    kind, start, end, score, rule = row
                    if rule not in {"PhoneRecognizer", "InPanRecognizer", "InAadhaarRecognizer",
                                    "OfflineEmail", "UsSsnRecognizer", "CreditCardRecognizer", "SupportTicket"}:
                        raise ValueError("unknown recognizer")
                    hit = Hit(PII[kind], "presidio", PRESIDIO[0], rule_id(rule), start, end, score,
                              "high", "recognizer", "application" if kind == "APP_ID" else "personal")
                if type(hit.start) is not int or type(hit.end) is not int or type(hit.confidence) not in (int, float):
                    raise ValueError("invalid detector scalar")
                if not 0 <= hit.start < hit.end <= len(text) or not 0 <= hit.confidence <= 1:
                    raise ValueError("invalid range")
                hits.append(hit)
            self.state.result = "findings" if hits else "clean"
            self.state.available = True
            self.state.failure_stage = None
            return hits
        except Exception as error:
            self.state.result = "timeout" if isinstance(error, TimeoutError) else "error"
            self.state.failure_stage = "worker_admission" if isinstance(error, BlockingIOError) else stage
            self.state.available = False
            self.state.failures += 1
            self.close()
            return None
        finally:
            self.state.duration_ms = round((time.perf_counter()-t)*1000, 3)
