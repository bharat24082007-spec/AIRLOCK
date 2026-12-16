"""Protocol and state checks against the real controller and synthetic ledger."""
import json
from pathlib import Path
from queue import Queue
from shutil import copyfile
import sqlite3
import struct
import sys
import tempfile
import threading
from contextlib import closing
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))

from desktop_e2e import SyntheticClient, ROOT
import backend
from browser_link import OBSERVATION_SECONDS, PortProof
from client import Client
from host import SCHEMA
from protocol import APP_VERSION, PROTOCOL, REQUEST_BYTES, RESPONSE_BYTES, PipeError, read, write


def command(client, op, **fields):
    return client.call("vault", command={"op": op, **fields})


def reject(database: Path, raw: bytes, handshake=False) -> None:
    child = SyntheticClient(database).launch()
    try:
        if handshake:
            write(child.stdin, {"v": PROTOCOL, "id": 1, "op": "hello",
                                "args": {"version": APP_VERSION}}, REQUEST_BYTES)
            assert read(child.stdout, RESPONSE_BYTES)["body"]["version"] == APP_VERSION
        child.stdin.write(raw)
        child.stdin.close()
        assert child.wait(timeout=8) == 2
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=8)
        child.stdout.close()


def frame(data: bytes) -> bytes:
    return struct.pack("<I", len(data)) + data


def verify(directory: Path) -> None:
    database = directory / "synthetic.sqlite"
    config = directory / "policy.json"
    config.write_bytes((ROOT / "engine" / "policy.json").read_bytes())
    with patch.object(backend, "DEFAULT_DB", database):
        proof = PortProof(directory, APP_VERSION)
        accepted = {"op": "link_probe", "id": "synthetic", "browser": "Edge", "origin": "synthetic"}
        observation: dict[str, float] = {}
        try:
            offer = proof.handle_request(accepted)
            assert proof.handle_request(accepted | {"op": "link_confirm",
                                                    "challenge": offer["challenge"]})["status"] == "link_verified"
            with patch.object(backend.time, "monotonic", return_value=100):
                assert backend.browser_state(observation)["connections"]["Edge"] == "active"
        finally:
            proof.close()
        with patch.object(backend.time, "monotonic", return_value=101):
            assert backend.browser_state(observation)["connections"]["Edge"] == "recent"
        with patch.object(backend.time, "monotonic", return_value=100+OBSERVATION_SECONDS):
            assert backend.browser_state(observation)["connections"]["Edge"] == "unavailable"
    print("PASS verified browser observation, closure and stale expiration", flush=True)
    reject(database, struct.pack("<I", REQUEST_BYTES + 1))
    reject(database, struct.pack("<I", 8) + b"{}")
    reject(database, frame(b'{"v":1,"v":1,"id":1,"op":"hello","args":{}}'))
    reject(database, frame(b'{"v":true,"id":1,"op":"hello","args":{}}'))
    reject(database, frame(b'{"v":1,"id":1e999,"op":"hello","args":{}}'))
    reject(database, frame(b'{"v":1,"id":2,"op":"shell","args":{}}'), handshake=True)
    reject(database, frame(b'{"v":1,"id":1,"op":"hello","args":{"version":"0.1.0"}}'))
    reject(database, frame(b'{"v":1,"id":1,"op":"forget","args":{}}'), handshake=True)
    print("PASS malformed, oversized, truncated, duplicate, incompatible, unknown and replayed requests", flush=True)

    client = SyntheticClient(database)
    client.start()
    try:
        assert client.call("activity", filters={})["total"] == 0 and not database.exists()
        assert client.call("inspect", path=r"\\example.invalid\private\file.txt").get("error") == "invalid_path"
        assert client.call("inspect", path=str(ROOT / "README.md")).get("error") == "invalid_path"
        original = directory / "Original.txt"
        linked = directory / "Aliased.txt"
        original.write_bytes(b"Harmless synthetic original")
        linked.hardlink_to(original)
        report = client.call("inspect", path=str(linked))["report"]
        assert report["status"] == "parser_failure" and report["sha256"] is None
        assert original.read_bytes() == b"Harmless synthetic original"
        try:
            client.call("activity", filters={"from": "\ud800"})
        except PipeError as exc:
            assert str(exc) == "invalid_request"
        else:
            raise AssertionError("invalid request encoding accepted")
        client.start()
        assert "total" in client.call("activity", filters={})
        assert client.call("retention", limit=True, confirmed=True).get("error") == "invalid_request"
        assert client.call("retention", limit=100, confirmed=False).get("error") == "invalid_request"
        policy = client.call("policy")
        assert client.call("policy_update", revision=policy["revision"], config=None,
                           confirmed=False).get("error") == "stale"
        expanded = policy["config"] | {"destinations": {"https://other.invalid": {"kind": "unknown", "paste": "standard"}}}
        assert client.call("policy_update", revision=policy["revision"], config=expanded,
                           confirmed=True).get("error") == "invalid_request"
        fixture = directory / "Synthetic cancellation.txt"
        fixture.write_bytes(b"Harmless synthetic fixture\n" * 400000)
        cancelled = threading.Event()
        def cancel_at_read(_pct, _stage):
            cancelled.set()
        result = client.call("inspect", path=str(fixture), cancel=cancelled, progress=cancel_at_read, timeout=20)
        assert result["report"]["status"] == "cancelled", result["report"]["status"]
        assert client.call("purify_open", scan=result["report"]["scan_id"], sharing=False)["error"] == "stale"
        print("PASS protected paths, unconfirmed retention and in-flight cancellation", flush=True)

        assert command(client, "open")["status"] == "opened"
        residual = "Apricot remains. Apricot repeats."
        proposal = command(client, "preview", text=residual, targets=["Apricot"], ranges=[[0, 7]])
        keys = {key: proposal[key] for key in ("review", "output")}
        assert command(client, "verify", **keys)["status"] == "mandatory_target_remains"
        assert client.call("vault_handoff", method="copy", path=None, **keys)["status"] == "stale"

        def approved() -> dict:
            candidate = command(client, "preview", text="Apricot stays out.", targets=["Apricot"], ranges=[[0, 7]])
            identity = {key: candidate[key] for key in ("review", "output")}
            assert command(client, "verify", **identity)["status"] == "verified"
            assert command(client, "approve", acknowledge=True, **identity)["status"] == "approved"
            return identity

        identity = approved()
        changed = json.loads(config.read_text())
        changed["timeout_ms"] -= 1
        config.write_text(json.dumps(changed), encoding="utf-8")
        assert client.call("vault_handoff", method="copy", path=None, **identity)["status"] == "stale"
        identity = approved()
        destination = directory / "Existing.txt"
        destination.write_text("untouched", encoding="utf-8")
        assert client.call("vault_handoff", method="save", path=str(destination), **identity)["status"] == "handoff_failed"
        assert destination.read_text() == "untouched"
        assert client.call("vault_handoff", method="copy", path=None, **identity)["status"] == "stale"
        assert b"Apricot" not in database.read_bytes()
        with closing(sqlite3.connect(database)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            count = client.call("activity", filters={"action": "composer"})
            assert count["total"] and any(row["enforcement"] == "handoff_failed" for row in count["events"])
            assert client.call("retention", limit=100, confirmed=True)["error"] == "operation_unavailable"
        print("PASS residual refusal, policy drift, one-use failure and database contention", flush=True)
    finally:
        client.close()


def lifecycle(directory: Path) -> None:
    import os

    with patch.dict(os.environ, {"LOCALAPPDATA": str(directory)}):
        try:
            Client().start()
        except PipeError as error:
            assert str(error) == "backend_missing"
        else:
            raise AssertionError("Missing backend was accepted")

    archive = directory / "historical.sqlite"
    database = directory / "synthetic.sqlite"
    (directory / "policy.json").write_bytes((ROOT / "engine" / "policy.json").read_bytes())
    with closing(sqlite3.connect(archive)) as db, db:
        db.execute(SCHEMA)
        db.execute("""INSERT INTO events
                    (id,timestamp,origin,action,category,detector,decision,latency_ms,enforcement,health)
                    VALUES('synthetic-legacy','2026-12-01T00:00:00+00:00','local','paste','none','airlock',
                           'allow',12.0,'allowed','ok')""")
    prior = archive.read_bytes()
    copyfile(archive, database)
    fixture = directory / "Synthetic shutdown.txt"
    fixture.write_bytes(b"Harmless synthetic fixture\n" * 400000)

    client = SyntheticClient(database)
    client.start()
    try:
        ledger = client.call("activity", filters={"action": "paste"})
        assert ledger["total"] == 1 and ledger["events"][0]["verification"] is None
        assert client.call("retention", limit=100, confirmed=True)["retention"] == 100
        assert client.call("activity", filters={"action": "paste"})["total"] == 1
        assert archive.read_bytes() == prior
        seen, replies = threading.Event(), Queue()
        def inspect() -> None:
            try:
                replies.put(client.call("inspect", path=str(fixture), timeout=25,
                                        progress=lambda *_: seen.set()))
            except PipeError as error:
                replies.put({"error": str(error)})
        job = threading.Thread(target=inspect)
        job.start()
        assert seen.wait(6)
    finally:
        process = client.process
        client.close()
    job.join(timeout=5)
    assert process.poll() is not None and not job.is_alive()
    assert replies.get_nowait().get("report", {}).get("status") == "cancelled"
    replacement = SyntheticClient(database)
    replacement.start()
    try:
        assert replacement.call("activity", filters={"action": "paste"})["events"][0]["id"] == "synthetic-legacy"
    finally:
        replacement.close()
    print("PASS missing backend, synthetic historical database copy, in-flight shutdown and clean restart", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="airlock-control-lab-") as temporary:
        verify(Path(temporary))
    with tempfile.TemporaryDirectory(prefix="airlock-control-lab-") as temporary:
        lifecycle(Path(temporary))
