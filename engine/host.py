"""Serial Native Messaging requests. Stdout is only for framed responses."""
import contextlib
import datetime
import json
import re
import sqlite3
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from model import MAX_BYTES
from pipeline import scan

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


def distinct(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("duplicate JSON field")
    return values


def read_message(stream):
    size, = struct.unpack("<I", stream.read(4))
    if not 0 < size <= FRAME_LIMIT:
        raise ValueError("invalid size")
    data = stream.read(size)
    if len(data) != size:
        raise ValueError("truncated")
    return json.loads(data.decode("utf-8"), object_pairs_hook=distinct)


def write_message(stream, message):
    data = json.dumps(message, ensure_ascii=False, allow_nan=False).encode()
    stream.write(struct.pack("<I", len(data)) + data)
    stream.flush()


def record(db, req, started, result):
    name = req["op"]
    if result is None:
        decision, health, enforcement = "error", "scanner_error", "blocked"
        category, detector = "unknown", "engine"
        if name == "reject":
            health, detector = "unsupported", "input-guard"
    else:
        decision = result.action.lower()
        health = result.health
        enforcement = "intercepted" if decision == "allow" else "blocked"
        category = ",".join(result.categories) or "none"
        detector = ",".join(result.detectors) or "airlock,gitleaks,presidio"
    elapsed = (time.perf_counter_ns() - started) / 1e6
    stamp = datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds")
    candidate = result.replacement if result else None
    db.execute("""INSERT INTO events
        (id,timestamp,origin,action,category,detector,decision,latency_ms,enforcement,health,can_sanitize)
        VALUES (?,?,?,'paste',?,?,?,?,?,?,?)""",
        (req["id"], stamp, req["origin"], category, detector, decision,
         round(elapsed, 4), enforcement, health, int(candidate is not None)))
    if result is not None:
        db.execute("CREATE TABLE IF NOT EXISTS checks(id TEXT PRIMARY KEY REFERENCES events(id) "
                   "ON DELETE CASCADE, verification TEXT NOT NULL)")
        db.execute("INSERT INTO checks VALUES(?,?)", (req["id"], result.verification))
    response = {"status": decision, "id": req["id"], "health": health,
                "policy": result.action if result is not None else "UNABLE_TO_VERIFY"}
    if decision in ("block", "warn", "sanitize"):
        response.update(categories=list(result.categories), replacement=candidate,
                        verified=result.verification == "verified")
    return response


def finish(db, req):
    row = db.execute("SELECT decision,enforcement,can_sanitize FROM events WHERE id=? AND origin=?",
                     (req["id"], req["origin"])).fetchone()
    if not row:
        return ERROR
    decision, state, can_sanitize = row
    outcome = req["outcome"]
    if outcome == "warned" and decision in ("block", "error", "warn", "sanitize", "unable_to_verify"):
        db.execute("UPDATE events SET warned=1 WHERE id=?", (req["id"],))
    elif outcome == state:
        pass  # idempotent acknowledgement
    elif ((state == "intercepted" and outcome in ("inserted", "stale", "insert_failed", "cancelled"))
          or (state == "blocked" and decision in ("block", "warn", "sanitize") and
              (outcome in ("cancelled", "stale", "insert_failed") or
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
    fields = {"scan": {"text"}, "reject": set(), "finish": {"outcome"}}.get(op)
    if fields is None or set(req) != fields | {"op", "id", "origin"}:
        return ERROR
    if op == "scan" and (not isinstance(req["text"], str) or len(req["text"]) > MAX_BYTES):
        return ERROR
    if op == "finish" and req["outcome"] not in (
            "warned", "inserted", "cancelled", "stale", "sanitized", "insert_failed"):
        return ERROR
    result = None
    if op == "scan":
        try:
            result = scan(req["text"], req["origin"], origin)
        except Exception:
            # No exception text or unmatched payload can enter the audit record.
            result = None
    with contextlib.closing(sqlite3.connect(database, timeout=0.4)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        db.execute(SCHEMA)
        if op == "finish":
            return finish(db, req)
        # A replay, even with different text, must never return a previous allow.
        if db.execute("SELECT 1 FROM events WHERE id=?", (req["id"],)).fetchone():
            return ERROR
        db.execute("DELETE FROM events WHERE rowid IN "
                   "(SELECT rowid FROM events ORDER BY rowid DESC LIMIT -1 OFFSET 9999)")
        return record(db, req, started, result)


def main():
    if sys.argv[1:2] != [CALLER]:
        return 1
    origin = (ROOT / "origin.txt").read_text(encoding="ascii").strip()
    while True:
        try:
            request = read_message(sys.stdin.buffer)
        except (ValueError, struct.error, OSError, RecursionError):
            return 0
        try:
            response = handle(request, origin, ROOT / "events.sqlite")
        except Exception:
            response = ERROR
        try:
            write_message(sys.stdout.buffer, response)
        except OSError:
            return 1
        finally:
            del request, response


if __name__ == "__main__":
    sys.exit(main())
