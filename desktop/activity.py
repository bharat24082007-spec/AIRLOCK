"""Read the shared event ledger without taking a write transaction."""
from contextlib import closing
from datetime import date
from pathlib import Path
import sqlite3

from host import retention

FILTERS = ("from", "until", "action", "origin", "category", "outcome", "verification", "browser")
CURRENT = """SELECT id,timestamp,origin,action,category,substr(detector,1,512) AS detector,decision,
             latency_ms,enforcement,health,verification
             FROM events LEFT JOIN checks USING(id)
             WHERE (:from IS NULL OR timestamp >= :from)
               AND (:until IS NULL OR substr(timestamp,1,10) <= :until)
               AND (:action IS NULL OR action = :action)
               AND (:origin IS NULL OR origin = :origin)
               AND (:category IS NULL OR instr(',' || category || ',', ',' || :category || ',') > 0)
               AND (:outcome IS NULL OR enforcement = :outcome)
               AND (:verification IS NULL OR verification = :verification)
               AND (:browser IS NULL OR (action IN ('paste','submit','upload') AND :browser = 'recent'))
             ORDER BY events.rowid DESC LIMIT 100"""
LEGACY = """SELECT id,timestamp,origin,action,category,substr(detector,1,512) AS detector,decision,
            latency_ms,enforcement,health,NULL AS verification
            FROM events
            WHERE (:from IS NULL OR timestamp >= :from)
              AND (:until IS NULL OR substr(timestamp,1,10) <= :until)
              AND (:action IS NULL OR action = :action)
              AND (:origin IS NULL OR origin = :origin)
              AND (:category IS NULL OR instr(',' || category || ',', ',' || :category || ',') > 0)
              AND (:outcome IS NULL OR enforcement = :outcome)
              AND :verification IS NULL
              AND (:browser IS NULL OR (action IN ('paste','submit','upload') AND :browser = 'recent'))
            ORDER BY events.rowid DESC LIMIT 100"""


def ledger(database: Path, filters: dict) -> dict:
    if type(filters) is not dict or not set(filters) <= set(FILTERS):
        raise ValueError
    values = dict.fromkeys(FILTERS)
    for key, value in filters.items():
        if type(value) is not str or not 0 < len(value) <= 160 or not value.isprintable():
            raise ValueError
        if key in ("from", "until") and date.fromisoformat(value).isoformat() != value:
            raise ValueError
        if key == "browser" and value != "recent":
            raise ValueError
        values[key] = value
    result = {"events": [], "total": 0, "retention": 10000, "counts": {}}
    if not database.exists():
        return result
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=.4)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        names = {row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('events','checks','settings')")}
        if "events" not in names:
            raise sqlite3.DatabaseError("missing event table")
        rows = db.execute(CURRENT, values) if "checks" in names else db.execute(LEGACY, values)
        result["events"] = [dict(row) for row in rows]
        result["retention"] = retention(db) if "settings" in names else 10000
        result["total"] = db.execute("SELECT count(*) FROM events").fetchone()[0]
        result["counts"] = {action + "/" + state: count for action, state, count in db.execute(
            "SELECT action,enforcement,count(*) FROM events GROUP BY action,enforcement")}
    return result
