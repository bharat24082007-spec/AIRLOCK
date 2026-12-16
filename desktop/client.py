"""Trusted Tk-to-controller transport. Never retries operations automatically."""
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import stat
import sys
import threading
import time
from typing import Callable

from protocol import APP_VERSION, PROTOCOL, REQUEST_BYTES, RESPONSE_BYTES, PipeError, read, write

HERE = Path(__file__).resolve().parent


def runtime_environment() -> dict[str, str]:
    fields = ("SystemRoot", "WINDIR", "SystemDrive", "LOCALAPPDATA", "USERPROFILE",
              "TEMP", "TMP", "ProgramFiles", "ProgramFiles(x86)")
    environment = {key: os.environ[key] for key in fields if key in os.environ}
    environment["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    return environment


class Client:
    def __init__(self, *, expo: bool = False) -> None:
        self.expo = expo
        self.process: subprocess.Popen | None = None
        self.inbox: Queue = Queue(16)
        self.lock = threading.Lock()
        self.sequence = 0
        self.closing = threading.Event()

    def launch(self) -> subprocess.Popen:
        base = Path(sys.base_prefix)
        installed = base == HERE.parent / "python" and HERE.parent.parent.name == "releases"
        tools = base if installed else Path(os.environ["LOCALAPPDATA"]) / "AIRLOCK-Tools-v1"
        executable = base / "python.exe" if installed else tools / "xray" / "Scripts" / "python.exe"
        try:
            components = (HERE.parent, tools, executable) if installed else (
                tools, tools / "xray", executable.parent, executable)
            for component in components:
                if component.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    raise PipeError("backend_path_redirected")
            if not executable.is_file() or not (HERE / "backend.py").is_file():
                raise PipeError("backend_missing")
        except OSError as exc:
            raise PipeError("backend_missing") from exc
        command = [str(executable), "-I", "-B", str(HERE / "backend.py")]
        if self.expo:
            command.append("--expo")
        return subprocess.Popen(
            command,
            cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env=runtime_environment(), close_fds=True, creationflags=subprocess.CREATE_NO_WINDOW,
        )

    @staticmethod
    def receive(process: subprocess.Popen, inbox: Queue) -> None:
        with process.stdout:
            try:
                while (message := read(process.stdout, RESPONSE_BYTES)) is not None:
                    inbox.put_nowait(message)
            except Exception:
                pass
            try:
                inbox.put_nowait(None)
            except Exception:
                pass

    def start(self) -> None:
        with self.lock:
            if self.closing.is_set():
                raise PipeError("closed")
            if self.process is not None:
                self.stop()
            self.inbox = Queue(16)
            self.sequence = 0
            self.process = self.launch()
            threading.Thread(target=self.receive, args=(self.process, self.inbox), daemon=True).start()
            try:
                result = self.exchange("hello", {"version": APP_VERSION}, 8, None, None)
                if result != {"version": APP_VERSION}:
                    raise PipeError("incompatible_backend")
            except Exception:
                self.stop()
                raise

    def stop(self) -> None:
        process, self.process = self.process, None
        if process is None:
            return
        try:
            process.stdin.close()
        except OSError:
            pass
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)

    def close(self) -> None:
        self.closing.set()
        with self.lock:
            self.stop()

    def call(self, name: str, *, timeout: float = 16,
             cancel: threading.Event | None = None, progress: Callable | None = None, **args) -> dict:
        if not self.lock.acquire(False):
            raise PipeError("backend_busy")
        try:
            if self.process is None or self.closing.is_set():
                raise PipeError("backend_unavailable")
            return self.exchange(name, args, timeout, cancel, progress)
        except (OSError, PipeError) as exc:
            self.stop()
            if isinstance(exc, PipeError):
                raise
            raise PipeError("backend_unavailable") from exc
        finally:
            self.lock.release()

    def exchange(self, operation: str, args: dict, timeout: float,
                 cancel: threading.Event | None, progress: Callable | None) -> dict:
        self.sequence += 1
        number = self.sequence
        deadline = time.monotonic() + timeout
        self.send({"v": PROTOCOL, "id": number, "op": operation, "args": args}, deadline)
        sent_cancel = False
        while time.monotonic() < deadline:
            if not sent_cancel and (self.closing.is_set() or (cancel and cancel.is_set())):
                sent_cancel = True
                deadline = min(deadline, time.monotonic() + 10)
                self.send({"v": PROTOCOL, "id": number, "op": "cancel", "args": {}}, deadline)
            try:
                response = self.inbox.get(timeout=.04)
            except Empty:
                continue
            if (not isinstance(response, dict) or set(response) != {"v", "id", "kind", "body"}
                    or type(response["v"]) is not int or response["v"] != PROTOCOL
                    or type(response["id"]) is not int or response["id"] != number
                    or type(response["body"]) is not dict):
                raise PipeError("unmatched_reply")
            if response["kind"] == "result":
                return response["body"]
            if response["kind"] != "progress" or set(response["body"]) != {"percent", "stage"}:
                raise PipeError("invalid_reply")
            percent, stage = response["body"]["percent"], response["body"]["stage"]
            if type(percent) is not int or not 0 <= percent <= 100 or type(stage) is not str or len(stage) > 80:
                raise PipeError("invalid_reply")
            if progress:
                progress(percent, stage)
        raise PipeError("deadline_result_unknown")

    def send(self, frame: dict, deadline: float) -> None:
        process = self.process
        errors = []
        def transmit() -> None:
            try:
                write(process.stdin, frame, REQUEST_BYTES)
            except (ValueError, TypeError, RecursionError):
                errors.append(PipeError("invalid_request"))
            except (OSError, PipeError) as exc:
                errors.append(exc)
        writer = threading.Thread(target=transmit, daemon=True)
        writer.start()
        while writer.is_alive() and time.monotonic() < deadline:
            if self.closing.is_set():
                deadline = min(deadline, time.monotonic() + 3)
            writer.join(min(.04, max(0, deadline - time.monotonic())))
        if writer.is_alive():
            if process.poll() is None:
                process.kill()
            writer.join(2)
            raise PipeError("deadline_result_unknown")
        if errors:
            raise errors[0]
