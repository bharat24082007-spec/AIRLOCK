"""Serial Native Messaging requests. Stdout is only for framed responses."""
import contextlib
import datetime
import json
import re
import sqlite3
import struct
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from model import MAX_BYTES, VERSION, policy_file
from install_paths import BUNDLE, DATA, INSTALLED
from browser_link import PortProof
from pipeline import DEFAULT, get_service, scan
from contextual import interpret
from model import correlate, validate_text
from vault import ENGINES, Refusal, Session, policy_digest

CALLER = "chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/"
FRAME_LIMIT = 128 * 1024
ID = re.compile(r"[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}")
SCHEMA = """CREATE TABLE IF NOT EXISTS events(
    id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, origin TEXT NOT NULL,
    action TEXT NOT NULL, category TEXT NOT NULL, detector TEXT NOT NULL,
    decision TEXT NOT NULL, latency_ms REAL NOT NULL, enforcement TEXT NOT NULL,
    health TEXT NOT NULL, warned INTEGER NOT NULL DEFAULT 0,
    can_sanitize INTEGER NOT NULL DEFAULT 0
)"""
ERROR = {"status": "error"}
VAULT_STAGES = frozenset({
    "opened", "scan_requested", "scan_complete", "designated", "selected",
    "candidate_generated", "verified", "approved", "handoff_requested", "copied",
    "save_requested", "receipt_requested", "handoff_failed", "cleared", "cancelled", "refused",
})


def distinct(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("duplicate JSON field")
    return values


def invalid_number(_):
    raise ValueError("non-finite number")


class Connection:
    """Bound per-port replay memory and bursts. A rejected port must reconnect."""
    def __init__(self):
        self.recent = {}
        self.tokens = 96.0
        self.last = time.monotonic()

    def accept(self, packet):
        now = time.monotonic()
        self.tokens = min(96.0, self.tokens + (now-self.last)*64)
        self.last = now
        if self.tokens < 1:
            raise ValueError("connection limit")
        self.tokens -= 1
        if not isinstance(packet, dict):
            return False
        key = packet.get("request")
        if type(key) is not str or not ID.fullmatch(key) or key in self.recent:
            return False
        self.recent[key] = None
        if len(self.recent) > 1024:
            del self.recent[next(iter(self.recent))]
        return True


def read_message(stream):
    size, = struct.unpack("<I", stream.read(4))
    if not 0 < size <= FRAME_LIMIT:
        raise ValueError("invalid size")
    data = stream.read(size)
    if len(data) != size:
        raise ValueError("truncated")
    return json.loads(data.decode("utf-8"), object_pairs_hook=distinct, parse_constant=invalid_number)


def write_message(stream, message):
    data = json.dumps(message, ensure_ascii=False, allow_nan=False).encode()
    if len(data) > FRAME_LIMIT:
        raise ValueError("oversize response")
    stream.write(struct.pack("<I", len(data)) + data)
    stream.flush()


def record(db, req, started, result):
    name = req["op"]
    if result is None:
        decision, health, enforcement = "error", "scanner_error", "blocked"
        category, detector = "unknown", "engine"
        if name in ("reject", "reject_submit"):
            health, detector = "unsupported", "input-guard"
    else:
        decision = result.action.lower()
        health = result.health
        enforcement = "intercepted" if decision == "allow" else "blocked"
        category = ",".join(result.categories) or "none"
        detector = ",".join(result.detectors) or "airlock,gitleaks,presidio"
    elapsed = (time.perf_counter_ns() - started) / 1e6
    stamp = datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds")
    candidate = result.replacement if result and result.verification == "verified" and health == "ok" else None
    db.execute("""INSERT INTO events
        (id,timestamp,origin,action,category,detector,decision,latency_ms,enforcement,health,can_sanitize)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (req["id"], stamp, req["origin"], "submit" if name in ("submit","reject_submit") else "paste",
         category, detector, decision,
         round(elapsed, 4), enforcement, health, int(candidate is not None)))
    if result is not None:
        db.execute("INSERT INTO checks VALUES(?,?)", (req["id"], result.verification))
    response = {"status": decision, "id": req["id"], "health": health,
                "explanation": result.explanation if result else "The scan could not complete.",
                "policy": result.action if result is not None else "UNABLE_TO_VERIFY"}
    if decision in ("block", "warn", "sanitize"):
        response.update(categories=list(result.categories), replacement=candidate,
                        verified=candidate is not None, sources=list(result.detectors)[:12])
    return response


def finish(db, req):
    row = db.execute("SELECT decision,enforcement,can_sanitize,action FROM events WHERE id=? AND origin=?",
                     (req["id"], req["origin"])).fetchone()
    if not row:
        return ERROR
    decision, state, can_sanitize, action = row
    outcome = req["outcome"]
    if (outcome == "released" and action != "submit") or (outcome == "inserted" and action != "paste"):
        return ERROR
    if outcome == "warned" and decision in ("block", "error", "warn", "sanitize", "unable_to_verify"):
        db.execute("UPDATE events SET warned=1 WHERE id=?", (req["id"],))
    elif outcome == state:
        pass  # idempotent acknowledgement
    elif ((state == "intercepted" and outcome in ("inserted", "released", "stale", "insert_failed", "cancelled"))
          or (state == "blocked" and decision in ("block", "warn", "sanitize") and
              (outcome in ("cancelled", "stale", "insert_failed") or
               (decision == "warn" and outcome == "allowed_once") or
               (outcome == "sanitized" and can_sanitize)))):
        db.execute("UPDATE events SET enforcement=?, health=? WHERE id=?",
                   (outcome, "insertion_error" if outcome == "insert_failed" else "ok", req["id"]))
    else:
        return ERROR
    return {"status": "ack", "id": req["id"]}


def handle(req, origin, database):
    started = time.perf_counter_ns()
    if (not isinstance(req, dict) or req.get("origin") != origin
            or not isinstance(req.get("id"), str) or not ID.fullmatch(req["id"])):
        return ERROR
    op = req.get("op")
    if not isinstance(op, str):
        return ERROR
    fields = {"scan": {"text"}, "submit": {"text"}, "reject": set(), "reject_submit": set(), "finish": {"outcome"}}.get(op)
    if fields is None or set(req) != fields | {"op", "id", "origin"}:
        return ERROR
    if op in ("submit","reject_submit") and origin != "https://chatgpt.com" and not re.fullmatch(
            r"http://127\.0\.0\.1:\d{4,5}", origin):
        return ERROR
    if op in ("scan","submit") and (not isinstance(req["text"], str) or not req["text"] or len(req["text"]) > MAX_BYTES):
        return ERROR
    if op == "finish" and req["outcome"] not in (
            "warned", "inserted", "released", "allowed_once", "cancelled", "stale", "sanitized", "insert_failed"):
        return ERROR
    result = None
    if op in ("scan","submit"):
        try:
            result = scan(req["text"], req["origin"], origin, "submit" if op == "submit" else "paste")
        except Exception:
            # No exception text or unmatched payload can enter the audit record.
            result = None
    with contextlib.closing(sqlite3.connect(database, timeout=0.4)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        initialize(db)
        if op == "finish":
            return finish(db, req)
        # A replay, even with different text, must never return a previous allow.
        if db.execute("SELECT 1 FROM events WHERE id=?", (req["id"],)).fetchone():
            return ERROR
        trim(db, retention(db)-1)
        return record(db, req, started, result)


RETENTION = (100, 1000, 10000)
PROTOCOL = 2


def initialize(db):
    db.execute(SCHEMA)
    db.execute("CREATE TABLE IF NOT EXISTS checks(id TEXT PRIMARY KEY REFERENCES events(id) "
               "ON DELETE CASCADE, verification TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value INTEGER NOT NULL)")


def retention(db):
    row = db.execute("SELECT value FROM settings WHERE key='retention'").fetchone()
    return row[0] if row and row[0] in RETENTION else 10000


def trim(db, keep):
    db.execute("DELETE FROM events WHERE rowid IN "
               "(SELECT rowid FROM events ORDER BY rowid DESC LIMIT -1 OFFSET ?)", (keep,))


def history(database, op, limit=None):
    with contextlib.closing(sqlite3.connect(database, timeout=.4)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        initialize(db)
        if op == "clear":
            db.execute("DELETE FROM events")
        if op == "retain":
            db.execute("INSERT OR REPLACE INTO settings VALUES('retention',?)", (limit,))
            trim(db, limit)
        rows = db.execute("""
            SELECT events.id,timestamp,origin,action,category,substr(detector,1,512) AS detector,
                   decision,latency_ms,enforcement,health,verification,warned
            FROM events LEFT JOIN checks USING(id) ORDER BY events.rowid DESC LIMIT 25""")
        return {"events": [dict(row) for row in rows], "retention": retention(db),
                "total": db.execute("SELECT COUNT(*) FROM events").fetchone()[0]}


def registrations(root=ROOT):
    import winreg
    if INSTALLED:
        root = DATA
    manifest = root / "manifest.json"
    launcher = BUNDLE.parent.parent / "AIRLOCK-Paste.exe" if INSTALLED else root / "start.cmd"
    if not manifest.is_file():
        return []
    with manifest.open("rb") as stream:
        data = json.loads(stream.read(8193)) if manifest.stat().st_size <= 8192 else {}
    found = []
    if (type(data) is not dict or data.get("allowed_origins") != [CALLER] or data.get("type") != "stdio" or
            not re.fullmatch(r"org\.airlock\.paste(?:\.test_[a-f0-9]{16})?", str(data.get("name")))
            or data.get("path") != str(launcher) or not launcher.is_file()):
        return found
    for name, vendor in [("Chrome", "Google\\Chrome"), ("Edge", "Microsoft\\Edge"), ("Chromium", "Chromium")]:
        key = "Software\\" + vendor + "\\NativeMessagingHosts\\" + data["name"]
        try:
            if winreg.QueryValue(winreg.HKEY_CURRENT_USER, key) == str(manifest):
                found.append(name)
        except OSError:
            continue
    return found


def installed_browsers():
    import os
    found = []
    for name, path in (("Chrome", r"Google\Chrome\Application\chrome.exe"),
                       ("Edge", r"Microsoft\Edge\Application\msedge.exe")):
        if any((Path(os.environ[root])/path).is_file()
               for root in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)") if root in os.environ):
            found.append(name)
    return found


def dashboard(req, origin, database):
    op = req["op"]
    info = dict(status="report", id=req["id"], version=VERSION, database=False)
    try:
        info.update(history(database, op, req.get("limit")))
        info["database"] = True
    except sqlite3.Error:
        pass  # Expose store failure independently of scanner diagnostics.
    if op != "check":
        return info
    info.update(installed=installed_browsers(), policy=False, registrations=[], engines=[], passed=False)
    try:
        info["registrations"] = registrations()
        service = get_service()
        info["policy"] = service.cfg == policy_file(DEFAULT)
        # Require a positive response from all three real engines plus a clean rescan.
        probe = "runtime@example.invalid " + "ghp_" + "a1B2c3D4e5F6g7H8i9"*2
        result = service.scan(probe, origin, origin)
        sources = {h.detector for f in result.findings for h in f.provenance}
        info["passed"] = (sources == {"airlock", "presidio", "gitleaks"}
                          and result.action == "BLOCK" and result.verification == "verified")
        info["engines"] = service.status()
        for item in info["engines"]:
            item["matched"] = item["detector"] in sources
    except (ValueError, KeyError, TypeError, OSError, RuntimeError):
        info["passed"] = False
    return info


def dispatch(packet, origin, database, proof: PortProof | None = None):
    if (type(packet) is not dict or set(packet) != {"v", "request", "body"} or
            type(packet["v"]) is not int or packet["v"] != PROTOCOL or
            type(packet["request"]) is not str or not ID.fullmatch(packet["request"])):
        return ERROR
    req = packet["body"]
    if (type(req) is not dict or type(req.get("id")) is not str or not ID.fullmatch(req["id"])
            or req.get("origin") != origin or type(req.get("op")) is not str):
        return ERROR
    outer = {"request": packet["request"], "v": PROTOCOL}
    try:
        if proof is not None and req["op"] in ("link_probe", "link_confirm"):
            answer = proof.handle_request(req)
        elif req["op"] in ("check", "history", "retain", "clear"):
            fields = {"op", "origin", "id"}
            if req["op"] == "retain":
                fields.add("limit")
                if type(req.get("limit")) is not int or req["limit"] not in RETENTION:
                    return ERROR
            if set(req) != fields:
                return ERROR
            answer = dashboard(req, origin, database)
        else:
            if req["op"] in ("scan","submit") and get_service().cfg != policy_file(DEFAULT):
                raise ValueError("restart required after policy changes")
            answer = handle(req, origin, database)
    except Exception:
        answer = ERROR
    return outer | {"body": answer}


def main():
    if sys.argv[1:2] != [CALLER]:
        return 1
    state = DATA if INSTALLED else ROOT
    try:
        with (state/"origin.txt").open("rb") as config:
            origin = config.read(257).decode("ascii")
        if len(origin) > 256:
            return 1
        origin = origin.strip()
    except (OSError, UnicodeError):
        return 1
    if origin not in ("https://chatgpt.com", "https://gemini.google.com", "https://claude.ai",
                      "https://mail.google.com", "https://drive.google.com") and not (
            re.fullmatch(r"AIRLOCK-test-[0-9a-f]{16}", ROOT.name)
            and re.fullmatch(r"http://127\.0\.0\.1:\d{4,5}", origin)):
        return 1
    serve(sys.stdin.buffer, sys.stdout.buffer, origin, state / "events.sqlite")
    return 0


def vault_scan(text: str, service=None, config=DEFAULT) -> list[dict]:
    validate_text(text)
    if service is None:
        service = get_service()
    if service.cfg != policy_file(config):
        raise Refusal("policy_changed")
    results = service.detect(text)
    if any(results.get(name) is None for name in ENGINES):
        raise Refusal("scan_incomplete")
    hits = interpret(text, [hit for name in ENGINES for hit in results[name]])
    findings = correlate(text, hits, service.cfg, "local", operation="inspect")
    return [dict(start=f.start, end=f.end, category=f.category, confidence=f.confidence,
                 severity=f.severity, incomplete=any(h.evidence=="incomplete" for h in f.provenance),
                 sources=sorted({h.detector+"/"+h.rule for h in f.provenance})[:8]) for f in findings]


def vault_event(database: Path, stage: str) -> None:
    if stage not in VAULT_STAGES:
        raise ValueError("unknown VAULT event")
    with contextlib.closing(sqlite3.connect(database, timeout=.4)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        initialize(db)
        trim(db, retention(db)-1)
        db.execute("""INSERT INTO events
            (id,timestamp,origin,action,category,detector,decision,latency_ms,enforcement,health)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()), datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds"),
             "local", "composer", "none", "vault", "review", 0, stage,
             "incomplete" if stage in ("refused", "handoff_failed") else "ok"))


def vault_dispatch(session: Session, request: dict) -> dict:
    if set(request) != {"v", "request", "body"} or type(request["body"]) is not dict:
        raise ValueError("vault frame")
    try:
        answer = session.handle(request["body"])
        if len(json.dumps(answer, ensure_ascii=False, allow_nan=False).encode()) > FRAME_LIMIT-256:
            session.reset()
            session.audit("refused")
            answer = {"status": "unsupported"}
    except Exception:
        session.reset()
        answer = {"status": "unavailable"}
    return {"request": request["request"], "v": 4, "body": answer}


def serve(incoming, outgoing, origin: str, database: Path) -> None:
    with contextlib.closing(PortProof(database.parent, VERSION)) as proof:
        serve_port(incoming, outgoing, origin, database, proof)


def serve_port(incoming, outgoing, origin: str, database: Path, proof: PortProof) -> None:
    connection = Connection()
    lane = None
    vault = None
    while True:
        try:
            request = read_message(incoming)
            accepted = connection.accept(request)
        except (ValueError, struct.error, OSError, RecursionError):
            return
        try:
            if accepted:
                version = request.get("v")
                if lane is None and type(version) is int and version in (2, 4):
                    lane = version
                    if lane == 4:
                        vault = Session(vault_scan, lambda stage: vault_event(database, stage),
                                        lambda: policy_digest(policy_file(DEFAULT)))
                if lane == 4:
                    if type(version) is not int or version != lane:
                        return
                    response = vault_dispatch(vault, request)
                else:
                    response = dispatch(request, origin, database, proof if lane == 2 else None)
            else:
                if lane == 4:
                    return
                response = ERROR
        except Exception:
            return
        try:
            write_message(outgoing, response)
        except OSError:
            return
        finally:
            del request, response


if __name__ == "__main__":
    sys.exit(main())
