"""The desktop-owned controller. Only fixed operations are exposed over inherited pipes."""
import base64
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import struct
import sys
import tempfile
import threading
import time
from typing import BinaryIO
import uuid
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "xray"), str(HERE.parent / "engine")]
from activity import ledger
from adapters import cli
from browser_link import BROWSERS, OBSERVATION_SECONDS, active
from clean_types import VERIFIED, Refuse
from container_win import check_python
from controller import DEFAULT_DB, Child, Inspector, Stop, ensure_store, snapshot
from expo_fixture import DRAFT, PHOTO, PURIFIED, REGION, SHARING, VALUE, fixture_png
from gatekeeper import audit as file_audit, decision_for, Session as Gatekeeper
from host import RETENTION, history, initialize, installed_browsers, registrations, retention, trim, vault_event, vault_scan
from install_paths import DATA, INSTALLED, TOOLS
from model import VERSION, policy_file, validate_policy
from pipeline import DEFAULT, SHIPPED, Pipeline
from protocol import APP_VERSION, PROTOCOL, REQUEST_BYTES, RESPONSE_BYTES, PipeError, read, request, write
from runtime_images import active_generation, generation, verify_image
from publish import locked, publish
from purify import Operation
from vault import Refusal, Session, digest, policy_digest

ORIGINS = {"https://chatgpt.com", "https://gemini.google.com", "https://claude.ai",
           "https://mail.google.com", "https://drive.google.com"}
REFUSALS = {"cancelled", "policy_changed", "invalid_path", "stale", "sharing_refused",
            "invalid_request", "unsupported", "incompatible_backend", "review_required", "runtime_unavailable"}


def source_path(value: object, database: Path) -> Path:
    if type(value) is not str or not 2 < len(value) <= 32767 or not value.isprintable():
        raise PipeError("invalid_path")
    path = Path(value)
    if not path.is_absolute() or path.drive.startswith("\\") or ":" in value[2:] or ".." in path.parts:
        raise PipeError("invalid_path")
    if any(part.rstrip(" .") != part or re.fullmatch(
            r"(?i)(nul|aux|con|prn|lpt[1-9]|com[1-9])(?:\..*)?", part) for part in path.parts[1:]):
        raise PipeError("invalid_path")
    # Exclude AIRLOCK-owned installation, source and data paths. Snapshots and
    # publication also reject redirection and enforce local fixed volumes.
    if any(path.is_relative_to(root) for root in (TOOLS, DEFAULT_DB.parent, HERE.parent)):
        raise PipeError("invalid_path")
    if path.parent == database.parent and path.name.casefold().startswith(database.name.casefold()):
        raise PipeError("invalid_path")
    return path


def browser_state(observed: dict[str, float] | None = None) -> dict:
    root = DEFAULT_DB.parent
    result = {"browsers": installed_browsers(), "registrations": [], "origin": "",
              "native_version": "unknown", "connections": {}}
    try:
        result["registrations"] = registrations(root)
        with (root / "origin.txt").open("rb") as stream:
            origin = stream.read(257).decode("ascii").strip()
        if origin in ORIGINS:
            result["origin"] = origin
        with ((HERE.parent / "engine" if INSTALLED else root) / "model.py").open("rb") as stream:
            model = stream.read(8193)
        version = re.search(rb'^VERSION = "([0-9.]{5,12}-dev)"\r?$', model, re.M)
        if version:
            result["native_version"] = version[1].decode()
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if observed is not None:
        now = time.monotonic()
        for browser in BROWSERS:
            if active(root, VERSION, browser):
                observed[browser] = now
                state = "active"
            elif now - observed.get(browser, float("-inf")) < OBSERVATION_SECONDS:
                state = "recent"
            else:
                state = "unavailable"
            result["connections"][browser] = state
    return result


class Service:
    def __init__(self, database: Path = DEFAULT_DB, config: Path | None = None) -> None:
        self.database = database
        self.config = config
        self.policy = DEFAULT
        self.stamp = ""
        self.inspector = Inspector(database)
        self.vault = self.new_vault()
        self.reports: dict[str, tuple[Path, dict, str]] = {}
        self.operation: Operation | None = None
        self.binding = ""
        self.sharing = False
        self.sharing_eligible = False
        self.share_clock = 0.0
        self.export_used = False
        self.diagnostics: dict = {}
        self.browser_observations: dict[str, float] = {}
        self.runtime_invalid = False

    def new_vault(self) -> Session:
        return Session(lambda text: vault_scan(text, self.scanner(), self.policy),
                       lambda stage: vault_event(self.database, stage), self.policy_stamp)

    def config_path(self) -> Path:
        installed = DEFAULT_DB.parent / "policy.json"
        path = self.config or (installed if installed.exists() else DEFAULT)
        if any(item.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
               for item in (path, path.parent)):
            raise OSError
        return path

    def policy_stamp(self) -> str:
        return policy_digest(policy_file(self.config_path()))

    def synchronize(self) -> None:
        try:
            path = self.config_path()
            stamp = policy_digest(policy_file(path))
        except (OSError, ValueError, TypeError):
            self.close()
            self.stamp = ""
            raise PipeError("policy_changed")
        if stamp != self.stamp or path != self.policy:
            self.close()
            self.policy = path
            self.inspector = Inspector(self.database, self.policy)
            self.stamp = stamp

    def scanner(self) -> Pipeline:
        return self.inspector.scanner()

    def close(self) -> None:
        self.reports.clear()
        self.operation = None
        self.vault.reset()
        self.inspector.close()

    def browser_status(self) -> dict:
        return browser_state(self.browser_observations)

    def operation_path(self, value: object) -> Path:
        return source_path(value, self.database)

    def health(self, cancel: threading.Event, progress) -> dict:
        signals = {"python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
                   "sqlite_available": False, "detectors": [], "file_roles": {}, "cli": "unavailable",
                   "positive_control": False, "dependency_integrity": "unavailable"}
        progress(5, "Checking worker image integrity")
        try:
            token = active_generation(TOOLS)
            if token is None:
                raise OSError("runtime_generation_missing")
            for kind, folder in generation(TOOLS, token).items():
                if cancel.is_set():
                    raise Stop
                verify_image(TOOLS, folder)
                if kind in ("nlp", "parsers"):
                    check_python(folder)
            signals["dependency_integrity"] = "local_worker_inventory_checked"
            signals["runtime_generation"] = token
        except (OSError, KeyError, TypeError, ValueError):
            signals["dependency_integrity"] = "worker_inventory_failed"
            self.runtime_invalid = True
            self.close()
            signals["browser"] = self.browser_status()
            self.diagnostics = signals
            return signals
        self.runtime_invalid = False
        try:
            ensure_store(self.database)
            ledger(self.database, {})
            with closing(sqlite3.connect(":memory:")) as db:
                signals["sqlite_available"] = db.execute("SELECT 1").fetchone()[0] == 1
        except (OSError, sqlite3.Error):
            pass
        progress(15, "Running local detector controls")
        pipeline = self.scanner()
        try:
            probe = "runtime@example.invalid " + "ghp_" + "a1B2c3D4e5F6g7H8i9" * 2
            result = pipeline.scan(probe, "local://desktop", "local://desktop")
            sources = {hit.detector for finding in result.findings for hit in finding.provenance}
            signals["positive_control"] = (sources == {"airlock", "presidio", "gitleaks"}
                                           and result.health == "ok" and result.verification == "verified")
            proof = cli("AIRLOCK desktop health")
            signals["cli"] = {"status": proof["status"], "version": proof["version"]}
        except (ValueError, OSError, RuntimeError):
            pass
        signals["detectors"] = pipeline.status()
        if cancel.is_set():
            raise Stop
        progress(55, "Checking isolated file roles")
        for role in ("parse", "preview", "build", "verify"):
            if cancel.is_set():
                raise Stop
            try:
                with closing(Child(role)):
                    signals["file_roles"][role] = "launched"
            except (OSError, RuntimeError, ValueError):
                signals["file_roles"][role] = "unavailable"
        if signals["file_roles"]["parse"] == "launched":
            report = dict(findings=[], issues=[], metadata=[], engines=[], times={})
            try:
                image = Image.new("RGB", (360, 100), "white")
                ImageDraw.Draw(image).text((12, 32), "AIRLOCK runtime health", fill="black",
                                           font_size=23)
                encoded = BytesIO()
                image.save(encoded, format="PNG")
                self.inspector.analyze(encoded.getvalue(), "png", cancel,
                                       time.perf_counter() + 25, progress, report)
                signals["file_pipeline"] = report["status"]
                signals["file_versions"] = report["versions"]
                signals["ocr_result"] = "recognized" if any(row["characters"] for row in report["ocr"]) else "unavailable"
            except (OSError, RuntimeError, ValueError):
                signals["file_pipeline"] = "unavailable"
        signals["browser"] = self.browser_status()
        signals["go_tool_present"] = (TOOLS / "go" / "bin" / "go.exe").is_file()
        signals["installed_packages"] = {}
        for package in ("Pillow", "pikepdf", "pypdfium2", "tesserocr", "tkinterdnd2", "pywin32"):
            try:
                signals["installed_packages"][package] = version(package)
            except PackageNotFoundError:
                signals["installed_packages"][package] = "missing"
        self.diagnostics = signals
        return signals

    def command(self, name: str, args: dict, cancel: threading.Event, progress) -> dict:
        if cancel.is_set():
            raise Stop
        if name == "browser":
            return self.browser_status()
        if self.runtime_invalid and (name in ("lab", "inspect", "vault", "vault_handoff") or name.startswith("purify_")):
            raise PipeError("runtime_unavailable")
        if name == "activity":
            ensure_store(self.database)
            return ledger(self.database, args["filters"])
        if name == "retention":
            if type(args["limit"]) is not int or args["limit"] not in RETENTION or args["confirmed"] is not True:
                raise PipeError("invalid_request")
            ensure_store(self.database)
            return {"retention": history(self.database, "retain", args["limit"])["retention"]}
        if name == "restart":
            self.close()
            self.stamp = ""
        self.synchronize()
        if name in ("restart", "health"):
            return self.health(cancel, progress)
        if name == "lab":
            signals = self.health(cancel, progress)
            session = Session(lambda text: vault_scan(text, self.scanner(), self.policy),
                              lambda _: None, self.policy_stamp)
            session.handle({"op": "open"})
            proposal = session.handle({"op": "preview", "text": "Marker apricot.",
                                       "targets": ["apricot"], "ranges": [[7, 14]]})
            proof = session.handle({"op": "verify", "review": proposal.get("review"), "output": proposal.get("output")})
            return signals | {"synthetic_selected_removal": proof["status"]}
        if name == "diagnostics":
            if not self.diagnostics:
                raise PipeError("review_required")
            path = source_path(args["path"], self.database)
            scrubbed = {key: value for key, value in self.diagnostics.items() if key != "browser"}
            publish(path, json.dumps(scrubbed, indent=2).encode(), "json", lambda _: self.review_current(cancel))
            return {"saved": True}
        if name == "policy":
            ensure_store(self.database)
            return {"config": policy_file(self.policy), "retention": ledger(self.database, {})["retention"],
                    "origin": browser_state()["origin"], "revision": self.stamp,
                    "source": "browser installation" if self.policy == DEFAULT_DB.parent / "policy.json" else "desktop defaults"}
        if name == "policy_update":
            return self.update_policy(args, cancel)
        if name == "forget":
            self.operation = None
            self.reports.clear()
            return {"cleared": True}
        if name == "inspect":
            path = self.operation_path(args["path"])
            report = self.inspector.inspect(path, cancel, progress)
            if self.policy_stamp() != self.stamp:
                report["status"] = "partial"
                report["issues"].append("policy_changed")
            elif report["integrity"] == "verified" and report["activity"] == "finished":
                if len(self.reports) == 20:
                    del self.reports[next(iter(self.reports))]
                self.reports[report["scan_id"]] = (path, report, self.stamp)
            return {"report": report}
        if name.startswith("purify_"):
            return self.purify(name, args, cancel, progress)
        if name == "vault":
            ensure_store(self.database)
            body = args["command"]
            if type(body) is not dict or type(body.get("op")) is not str or body["op"] == "release":
                raise PipeError("invalid_request")
            if body["op"] == "result" and body.get("method") != "copy":
                raise PipeError("invalid_request")
            answer = self.vault.handle(body)
            if cancel.is_set():
                self.vault.handle({"op": "cancel"})
                raise Stop
            return answer
        if name == "vault_handoff":
            ensure_store(self.database)
            return self.handoff(args, cancel)
        raise PipeError("invalid_request")

    def purify(self, name: str, args: dict, cancel: threading.Event, progress) -> dict:
        if name == "purify_open":
            scan, sharing = args["scan"], args["sharing"]
            if self.operation or type(sharing) is not bool or type(scan) is not str or scan not in self.reports:
                raise PipeError("stale")
            path, report, self.binding = self.reports[scan]
            self.sharing = sharing
            self.sharing_eligible = False
            self.share_clock = time.monotonic()
            self.export_used = False
            self.operation = Operation(self.inspector, path, report)
            return {"operation": self.operation.uid, "plan": self.operation.plan}
        operation = self.operation
        if operation is None or args["operation"] != operation.uid or self.binding != self.policy_stamp():
            raise PipeError("stale")
        operation.cancel = cancel
        operation.progress = lambda stage: progress(0, stage)
        if name == "purify_preview":
            if type(args["page"]) is not int or not 1 <= args["page"] <= 12 or type(args["after"]) is not bool:
                raise PipeError("invalid_request")
            view = operation.preview(args["page"], args["after"])
            if "rgb" in view:
                view["rgb"] = base64.b64encode(view["rgb"]).decode("ascii")
            return {"view": view}
        if name == "purify_run":
            if type(args["plan"]) is not dict or operation.state != "new":
                raise PipeError("invalid_request")
            state = operation.run(args["plan"])
            eligible = state == VERIFIED
            if eligible and self.sharing:
                eligible = decision_for(Gatekeeper.review_verified_copy(operation), "strict") == "ALLOW"
                self.share_event("candidate_eligible" if eligible else "candidate_refused",
                                 "ALLOW" if eligible else "UNABLE_TO_VERIFY")
                self.sharing_eligible = eligible
            return {"state": state, "eligible": eligible, "output": operation.output,
                    "receipt": operation.receipt, "reason": operation.reason}
        if name == "purify_export":
            if self.export_used or operation.state != VERIFIED or operation.verified_sha != args["sha"]:
                raise PipeError("stale")
            self.export_used = True
            def authorize() -> None:
                if cancel.is_set():
                    raise Stop
                if self.binding != self.policy_stamp():
                    raise Refuse("policy_changed")
                if self.sharing and (not self.sharing_eligible or
                        decision_for(Gatekeeper.review_verified_copy(operation), "strict") != "ALLOW"):
                    raise Refuse("sharing_refused")
            destination = self.operation_path(args["path"])
            if self.sharing:
                authorize()
                self.share_event("approved", "review")
            success = operation.export(destination, authorize)
            if self.sharing:
                try:
                    self.share_event("manual_copy_exported" if success else "failed",
                                     "exported" if success else "failed")
                except (OSError, sqlite3.Error):
                    operation.reason = "published_activity_unavailable" if success else "activity_unavailable"
            return {"ok": success, "state": operation.state, "reason": operation.reason, "receipt": operation.receipt}
        if name == "purify_receipt":
            if not operation.receipt.get("exported"):
                raise PipeError("review_required")
            operation.save_receipt(source_path(args["path"], self.database), lambda: self.review_current(cancel))
            return {"saved": True}
        if name == "purify_close":
            self.operation = None
            if operation.state == "new":
                operation.event("cancelled")
            return {"closed": True}
        raise PipeError("invalid_request")

    def share_event(self, stage: str, state: str) -> None:
        file_audit(self.database, self.operation.uid + "-sharing", "local://file", stage, state,
                   self.share_clock, action="desktop_share")

    def review_current(self, cancel: threading.Event) -> None:
        if cancel.is_set():
            raise Stop
        if self.stamp != self.policy_stamp():
            raise PipeError("policy_changed")

    def update_policy(self, args: dict, cancel: threading.Event) -> dict:
        revision, confirmed = args["revision"], args["confirmed"]
        if type(revision) is not str or revision != self.stamp or confirmed is not True:
            raise PipeError("stale")
        current = policy_file(self.policy)
        replacement = args["config"]
        reset = replacement is None
        config = policy_file(SHIPPED) if reset else validate_policy(replacement)
        origin = browser_state()["origin"]
        allow = set(current["destinations"]) | ({origin} if origin else set())
        if not reset and (not set(config["destinations"]) <= allow or
                          not set(config["sanitize_origins"]) <= set(current["sanitize_origins"]) | allow):
            raise PipeError("invalid_request")
        payload = json.dumps(config, ensure_ascii=True, allow_nan=False, indent=2).encode() + b"\n"
        if len(payload) > 65536:
            raise PipeError("invalid_request")
        ensure_store(self.database)
        path = self.config or DEFAULT_DB.parent / "policy.json"
        with locked(path):
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".airlock-policy-", suffix=".tmp",
                                             delete=False) as output:
                staged = Path(output.name)
                try:
                    output.write(payload)
                    output.flush()
                    os.fsync(output.fileno())
                except BaseException:
                    output.close()
                    staged.unlink(missing_ok=True)
                    raise
            try:
                policy_file(staged)
                if cancel.is_set() or revision != self.policy_stamp():
                    raise PipeError("policy_changed")
                os.replace(staged, path)
            finally:
                staged.unlink(missing_ok=True)
        self.synchronize()
        stage = "reset" if reset else "updated"
        try:
            with closing(sqlite3.connect(self.database, timeout=.4)) as db, db:
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("PRAGMA secure_delete=ON")
                db.execute("BEGIN IMMEDIATE")
                initialize(db)
                trim(db, retention(db)-1)
                db.execute("""INSERT INTO events
                            (id,timestamp,origin,action,category,detector,decision,latency_ms,enforcement,health)
                            VALUES(?,?,'local','policy','none','airlock','review',0,?,'ok')""",
                           (str(uuid.uuid4()), datetime.now(timezone.utc).isoformat(timespec="milliseconds"), stage))
        except sqlite3.Error:
            return {"status": "updated_activity_unavailable"}
        return {"status": stage}

    def handoff(self, args: dict, cancel: threading.Event) -> dict:
        method = args["method"]
        if method not in ("copy", "save", "receipt") or (method == "copy" and args["path"] is not None):
            raise PipeError("invalid_request")
        identity = {"review": args["review"], "output": args["output"]}
        review = self.vault.review
        answer = self.vault.handle(identity | {"op": "release", "method": method})
        if answer["status"] != "authorized":
            return answer
        try:
            if cancel.is_set() or review.policy != self.policy_stamp() or digest(review.candidate) != answer["output"]:
                raise PipeError("stale")
            if method == "copy":
                return answer | {"text": review.candidate}
            path = source_path(args["path"], self.database)
            data = review.candidate if method == "save" else json.dumps(answer["receipt"], indent=2)
            def recheck(_: bytes) -> None:
                if cancel.is_set() or review.policy != self.policy_stamp():
                    raise PipeError("stale")
            publish(path, data.encode(), "txt" if method == "save" else "json", recheck)
        except Exception:
            self.vault.handle({"op": "result", "method": method, "success": False})
            return {"status": "handoff_failed"}
        try:
            self.vault.handle({"op": "result", "method": method, "success": True})
        except Exception:
            return {"status": "saved_activity_unavailable"}
        return {"status": "saved"}


class ExpoService(Service):
    """An independent controller instance with fixed synthetic inputs and outputs."""

    def __init__(self, folder: Path) -> None:
        super().__init__(folder / "activity.sqlite", SHIPPED)
        self.source = folder / "Fictional field notes.png"
        fixture = fixture_png()
        with locked(self.source):
            with self.source.open("xb") as stream:
                stream.write(fixture)
        self.source_hash = sha256(fixture).hexdigest()
        self.destinations = {PURIFIED: folder / "Expo purified.png", SHARING: folder / "Expo manual copy.png"}

    def browser_status(self) -> dict:
        return {}

    def operation_path(self, value: object) -> Path:
        for path in (self.source, *self.destinations.values()):
            if value == str(path):
                return path
        raise PipeError("invalid_path")

    def command(self, name: str, args: dict, cancel: threading.Event, progress) -> dict:
        if name not in ("activity", "health", "inspect", "purify_open", "purify_preview", "purify_run",
                        "purify_export", "purify_close", "vault"):
            raise PipeError("invalid_request")
        if name not in ("activity", "health") and (self.runtime_invalid or
                self.diagnostics.get("positive_control") is not True or
                self.diagnostics.get("sqlite_available") is not True or
                self.diagnostics.get("file_pipeline") != "complete"):
            raise PipeError("runtime_unavailable")
        if name == "inspect":
            if args["path"] != PHOTO:
                raise PipeError("invalid_path")
            with locked(self.source, source=True):
                identity, _ = snapshot(self.source, cancel, time.monotonic() + 3, retain=False)
                if identity[1] != self.source_hash:
                    raise PipeError("stale")
                return super().command(name, {"path": str(self.source)}, cancel, progress)
        if name == "purify_run":
            plan = self.operation.plan | {"boxes": [list(REGION)]} if self.operation else {}
            if args["plan"] != plan:
                raise PipeError("invalid_request")
        if name == "purify_export":
            alias = SHARING if self.sharing else PURIFIED
            if args["path"] != alias:
                raise PipeError("invalid_path")
            args = args | {"path": str(self.destinations[alias])}
        if name == "vault":
            body = args["command"]
            if type(body) is not dict:
                raise PipeError("invalid_request")
            op = body.get("op")
            if op in ("scan", "matches", "preview") and body.get("text") != DRAFT:
                raise PipeError("invalid_request")
            if op in ("matches", "preview") and body.get("targets") != [VALUE]:
                raise PipeError("invalid_request")
            if op == "preview":
                start = DRAFT.index(VALUE)
                if body.get("ranges") != [[start, start + len(VALUE)]]:
                    raise PipeError("invalid_request")
            if op not in ("open", "scan", "matches", "preview", "verify", "approve", "clear", "cancel",
                          "designation", "selection"):
                raise PipeError("invalid_request")
        return super().command(name, args, cancel, progress)


def serve(incoming: BinaryIO, outgoing: BinaryIO, service: Service) -> int:
    guard = threading.Lock()
    active: tuple[int, threading.Event, threading.Thread] | None = None
    sequence = 0

    def reply(number: int, kind: str, body: dict) -> None:
        write(outgoing, {"v": PROTOCOL, "id": number, "kind": kind, "body": body}, RESPONSE_BYTES)

    def run(number: int, name: str, args: dict, cancel: threading.Event) -> None:
        nonlocal active
        try:
            body = service.command(name, args, cancel,
                                   lambda percent, stage: reply(number, "progress", {"percent": percent, "stage": stage}))
        except Stop:
            body = {"error": "cancelled"}
        except (PipeError, Refusal, Refuse) as exc:
            reason = str(exc)
            body = {"error": reason if reason in REFUSALS else "unsupported"}
        except (ValueError, TypeError, KeyError, RecursionError):
            body = {"error": "invalid_request"}
        except Exception:
            body = {"error": "operation_unavailable"}
        with guard:
            active = None
            try:
                reply(number, "result", body)
            except (UnicodeError, PipeError):
                service.close()
                reply(number, "result", {"error": "response_limit"})
            except OSError:
                pass

    try:
        while (frame := read(incoming, REQUEST_BYTES)) is not None:
            number, name, args = request(frame)
            with guard:
                if name == "cancel":
                    if active and number == active[0]:
                        active[1].set()
                    continue
                if active or number != sequence + 1:
                    return 2
                sequence = number
                if sequence == 1:
                    if name != "hello" or args["version"] != VERSION or APP_VERSION != VERSION:
                        reply(number, "result", {"error": "incompatible_backend"})
                        return 2
                    reply(number, "result", {"version": VERSION})
                    continue
                if name == "hello":
                    return 2
                cancel = threading.Event()
                worker = threading.Thread(target=run, args=(number, name, args, cancel))
                active = number, cancel, worker
                worker.start()
    except (OSError, PipeError, struct.error):
        return 2
    finally:
        with guard:
            job = active
        if job:
            job[1].set()
            job[2].join()
        service.close()
    return 0


if __name__ == "__main__":
    if os.name != "nt" or struct.calcsize("P") != 8 or sys.version_info[:3] != (3, 12, 16):
        sys.exit(2)
    if sys.argv[1:] == ["--expo"]:
        scratch = DATA / "operations" if INSTALLED else None
        if scratch is not None:
            scratch.mkdir(exist_ok=True)
            if scratch.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                sys.exit(2)
        with tempfile.TemporaryDirectory(prefix="airlock-expo-", dir=scratch) as directory:
            outcome = serve(sys.stdin.buffer, sys.stdout.buffer, ExpoService(Path(directory)))
        sys.exit(outcome)
    sys.exit(serve(sys.stdin.buffer, sys.stdout.buffer, Service()) if len(sys.argv) == 1 else 2)
