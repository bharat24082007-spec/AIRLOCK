"""Drive the real desktop shell and fixed-operation controller with a private test ledger."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from unittest.mock import patch

PRIVATE_PYTHON = Path(sys.base_prefix)
RELEASE = PRIVATE_PYTHON.parent
ROOT = (RELEASE if PRIVATE_PYTHON.name == "python" and RELEASE.parent.name == "releases"
        else Path(__file__).resolve().parents[1])
sys.path.insert(0, str(ROOT / "desktop"))


if sys.argv[1:2] == ["--synthetic-controller"]:
    from backend import Service, serve
    database = Path(sys.argv[2])
    assert database.name == "synthetic.sqlite" and database.parent.name.startswith("airlock-control-lab-")
    (database.parent / "controller.pid").write_text(str(os.getpid()), encoding="ascii")
    raise SystemExit(serve(sys.stdin.buffer, sys.stdout.buffer,
                           Service(database, database.parent / "policy.json")))

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
import pikepdf
from main import Desktop, TkinterDnD, WORKSPACES
from client import Client, runtime_environment


class SyntheticClient(Client):
    def __init__(self, database: Path) -> None:
        super().__init__()
        self.database = database

    def launch(self) -> subprocess.Popen:
        return subprocess.Popen(
            [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--synthetic-controller", str(self.database)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=runtime_environment(), close_fds=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )


def wait(root, predicate, timeout: float = 90) -> float:
    start = time.perf_counter()
    while not predicate() and time.perf_counter() < start + timeout:
        root.update()
        time.sleep(.015)
    root.update()
    assert predicate(), "Windows workflow did not reach the expected state"
    return round(1000 * (time.perf_counter() - start), 2)


def capture(window, path: Path) -> None:
    import ctypes
    import win32gui
    import win32ui

    window.update()
    ancestor = ctypes.windll.user32.GetAncestor
    ancestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    ancestor.restype = ctypes.c_void_p
    hwnd = ancestor(window.winfo_id(), 2)
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    width, height = right - left, bottom - top
    source = win32gui.GetWindowDC(hwnd)
    dc = win32ui.CreateDCFromHandle(source)
    target = dc.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(dc, width, height)
    target.SelectObject(bitmap)
    try:
        assert ctypes.windll.user32.PrintWindow(hwnd, target.GetSafeHdc(), 2)
        Image.frombuffer("RGB", (width, height), bitmap.GetBitmapBits(True), "raw", "BGRX", 0, 1).save(path)
    finally:
        target.DeleteDC()
        win32gui.DeleteObject(bitmap.GetHandle())
        dc.DeleteDC()
        win32gui.ReleaseDC(hwnd, source)


def working_set(client: Client) -> dict:
    import win32api
    import win32process

    worker_id = int((client.database.parent / "controller.pid").read_text(encoding="ascii"))
    backend = win32api.OpenProcess(0x410, False, worker_id)
    try:
        return {
            "gui_mib": round(win32process.GetProcessMemoryInfo(win32api.GetCurrentProcess())["WorkingSetSize"] / 2**20, 2),
            "controller_mib": round(win32process.GetProcessMemoryInfo(backend)["WorkingSetSize"] / 2**20, 2),
        }
    finally:
        backend.Close()


def scenario(folder: Path, screenshots: Path | None) -> None:
    database = folder / "synthetic.sqlite"
    policy = folder / "policy.json"
    policy.write_bytes((ROOT / "engine" / "policy.json").read_bytes())
    sample = folder / "Synthetic image.png"
    image = Image.new("RGB", (720, 410), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("arial.ttf", 42)
    draw.text((36, 55), "Synthetic record", font=font, fill="#183934")
    draw.text((36, 160), "Laboratory image for review", font=font, fill="black")
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Comment", "Synthetic metadata for removal")
    image.save(sample, pnginfo=metadata)
    pdf = folder / "Synthetic blank.pdf"
    with pikepdf.Pdf.new() as document:
        document.add_blank_page(page_size=(360, 240))
        document.save(pdf)

    client = SyntheticClient(database)
    started = time.perf_counter()
    cpu_started = time.process_time()
    root = TkinterDnD.Tk()
    screen = Desktop(root, client)
    root.update()
    timings = {"window_ms": round(1000 * (time.perf_counter() - started), 2)}
    try:
        timings["backend_ready_ms"] = wait(root, lambda: screen.health.get("positive_control") and not screen.busy)
        assert not database.exists()
        assert screen.health["file_roles"] == dict.fromkeys(("parse", "preview", "build", "verify"), "launched")
        timings["idle_working_set"] = working_set(client)
        switches = []
        for workspace in WORKSPACES:
            switch_start = time.perf_counter()
            screen.show(workspace)
            root.update_idletasks()
            switches.append(round(1000 * (time.perf_counter() - switch_start), 2))
            wait(root, lambda: not screen.busy)
            assert screen.route.get() == workspace
        timings["workspace_switch_max_ms"] = max(switches)
        print("PASS real desktop readiness, empty ledger and ten workspace routes", flush=True)
        screen.links["CONTROL"].focus_force()
        root.update()
        screen.links["CONTROL"].event_generate("<Alt-Right>")
        wait(root, lambda: screen.route.get() == "Overview" and not screen.busy)
        assert root.focus_get() == screen.links["Overview"]
        screen.links["Overview"].event_generate("<Alt-Left>")
        wait(root, lambda: screen.route.get() == "CONTROL" and not screen.busy)
        assert root.focus_get() == screen.links["CONTROL"]
        print("PASS Tk keyboard route bindings and focus restoration", flush=True)
        screen.show("X-RAY")
        screen.viewer.start((str(sample), str(pdf)))
        timings["image_and_pdf_ms"] = wait(root, lambda: not screen.viewer.active)
        report = screen.viewer.reports["0"]
        assert report["format"] == "png" and report["integrity"] == "verified" and report["metadata"]
        assert screen.viewer.reports["1"]["format"] == "pdf"
        assert screen.viewer.reports["1"]["integrity"] == "verified"
        if screenshots:
            screen.viewer.tabs.select(1)
            capture(root, screenshots / "xray.png")
        original = sample.read_bytes()
        for route in ("PURIFY", "GATEKEEPER"):
            screen.show(route)
            screen.viewer.list.selection_set("0")
            screen.viewer.clean()
            review = screen.viewer.workspace
            wait(root, lambda: not review.busy and (review.views or "unavailable" in review.status.get()), 40)
            assert review.views, review.status.get()
            if route == "PURIFY":
                started_zoom = time.perf_counter()
                review.resize(1.3)
                review.fit()
                root.update_idletasks()
                timings["compare_zoom_and_fit_ms"] = round(1000 * (time.perf_counter() - started_zoom), 2)
            with patch("tkinter.messagebox.askyesno", return_value=True):
                review.approve()
            timings["active_working_set"] = working_set(client)
            timings[route.lower() + "_verify_ms"] = wait(root, lambda: not review.busy)
            assert len(review.views) == 2, review.status.get()
            assert review.op.eligible and review.op.receipt["original_integrity"] == "verified"
            if screenshots and route == "PURIFY":
                capture(review.win, screenshots / "purify.png")
            exported = folder / (route.lower() + ".png")
            with patch("tkinter.messagebox.askyesno", return_value=True), patch(
                    "tkinter.filedialog.asksaveasfilename", return_value=str(exported)):
                review.save()
            wait(root, lambda: not review.busy)
            assert review.op.receipt.get("disk_reverified"), (route, review.status.get())
            with Image.open(exported) as reopened:
                assert "Comment" not in reopened.info
                reopened.verify()
            assert sample.read_bytes() == original
            if route == "PURIFY":
                receipt = folder / "Synthetic file verification.json"
                with patch("tkinter.filedialog.asksaveasfilename", return_value=str(receipt)):
                    review.save_receipt()
                wait(root, lambda: not review.busy)
                assert json.loads(receipt.read_bytes())["disk_reverified"] is True
            review.close()
        print("PASS PDF and image inspection, PURIFY and GATEKEEPER exports independently reopened", flush=True)

        def prepare(text: str) -> None:
            composer.clear()
            wait(root, lambda: not screen.busy)
            composer.draft.insert("1.0", text)
            root.update()
            composer.target.set("Apricot")
            composer.designate()
            composer.matches()
            wait(root, lambda: not screen.busy)
            composer.preview()
            wait(root, lambda: composer.state == "candidate")
            composer.verify()
            timings["composer_verify_ms"] = wait(root, lambda: composer.state == "verified")
            with patch("tkinter.messagebox.askyesno", return_value=True):
                composer.approve()
            wait(root, lambda: composer.state == "approved")

        screen.show("VAULT")
        composer = screen.composer
        prepare("Apricot stays out. Apricot appears twice.")
        if screenshots:
            capture(root, screenshots / "vault.png")
        composer.draft.insert("end", " Edited after approval.")
        root.update()
        assert composer.identity("approved") is None
        prepare("Apricot stays out. Apricot appears twice.")
        output = folder / "Reviewed synthetic draft.txt"
        with patch("tkinter.filedialog.asksaveasfilename", return_value=str(output)):
            composer.handoff("save")
        wait(root, lambda: not screen.busy)
        assert output.read_text(encoding="utf-8") == "[REDACTED] stays out. [REDACTED] appears twice."
        assert composer.identity("approved") is None
        prepare("Apricot stays out. Apricot appears twice.")
        composer.handoff("copy")
        wait(root, lambda: not screen.busy)
        assert composer.message.get() == "Reviewed text copied."
        assert root.clipboard_get() == "[REDACTED] stays out. [REDACTED] appears twice."
        prepare("Apricot stays out. Apricot appears twice.")
        with patch.object(composer.frame, "clipboard_append", side_effect=tk.TclError):
            composer.handoff("copy")
            wait(root, lambda: not screen.busy)
        assert composer.message.get() == "Clipboard handoff failed."
        assert composer.identity("approved") is None
        prepare("Apricot stays out. Apricot appears twice.")
        receipt = folder / "Synthetic text verification.json"
        with patch("tkinter.filedialog.asksaveasfilename", return_value=str(receipt)):
            composer.handoff("receipt")
        wait(root, lambda: not screen.busy)
        assert json.loads(receipt.read_bytes())["selected_ranges"] == 2
        assert b"Apricot" not in receipt.read_bytes()
        print("PASS VAULT exact matches, independent verification, edit invalidation, save and clipboard", flush=True)

        screen.show("RADAR")
        screen.filters["action"].set("composer")
        wait(root, lambda: not screen.busy)
        screen.refresh()
        wait(root, lambda: not screen.busy)
        assert "save_requested" in screen.views["RADAR"].get("1.0", "end")
        screen.show("POLICY")
        wait(root, lambda: not screen.busy)
        screen.limit.set("1000")
        with patch("tkinter.messagebox.askyesno", return_value=True):
            screen.retain()
        wait(root, lambda: not screen.busy)
        with closing(sqlite3.connect(database)) as db:
            assert db.execute("SELECT value FROM settings WHERE key='retention'").fetchone() == (1000,)
            assert db.execute("SELECT count(*) FROM events WHERE action='desktop_share' "
                              "AND enforcement='manual_copy_exported'").fetchone() == (1,)
        changed = screen.policy_view["config"].copy()
        changed["timeout_ms"] -= 1
        with patch("tkinter.messagebox.askyesno", return_value=True):
            assert screen.save_policy(changed)
        wait(root, lambda: not screen.busy)
        assert json.loads(policy.read_bytes())["timeout_ms"] == changed["timeout_ms"]
        assert b"Apricot" not in database.read_bytes() and str(folder).encode() not in database.read_bytes()
        screen.show("LAB")
        screen.qualification("LAB")
        record = screen.views["LAB"].get("1.0", "end")
        assert "use CONTROL to check current runtime health" in record and "Test commit" in record
        screen.reference("LAB", "TESTING.md")
        assert "Phase 11 CONTROL checks" in screen.views["LAB"].get("1.0", "end")
        screen.lab()
        wait(root, lambda: not screen.busy)
        assert '"synthetic_selected_removal": "verified"' in screen.views["LAB"].get("1.0", "end")
        process = client.process
        import win32api
        import win32event
        worker_id = int((folder / "controller.pid").read_text(encoding="ascii"))
        worker = win32api.OpenProcess(0x100000, False, worker_id)
        try:
            process.kill()
            process.wait(timeout=5)
            assert win32event.WaitForSingleObject(worker, 5000) == win32event.WAIT_OBJECT_0
        finally:
            worker.Close()
        screen.show("CONTROL")
        screen.qualification("CONTROL")
        assert screen.views["CONTROL"].get("1.0", "end") == record
        screen.start(restart=True)
        timings["worker_recovery_ms"] = wait(root, lambda: not screen.busy and screen.health.get("positive_control"))
        assert client.process.pid != process.pid
        diagnostics = folder / "Synthetic diagnostics.json"
        with patch("tkinter.filedialog.asksaveasfilename", return_value=str(diagnostics)):
            screen.diagnostics()
        wait(root, lambda: not screen.busy)
        health = json.loads(diagnostics.read_bytes())
        assert health["positive_control"] and "browser" not in health
        assert str(folder).encode() not in diagnostics.read_bytes()
        timings["gui_cpu_seconds"] = round(time.process_time() - cpu_started, 3)
        print("PASS real filtered activity, retention, privacy, synthetic lab and backend recovery", flush=True)
        print(json.dumps(timings), flush=True)
    finally:
        screen.close()
        deadline = time.monotonic() + 20
        while client.process is not None and time.monotonic() < deadline:
            root.update()
            time.sleep(.02)
        assert client.process is None


if __name__ == "__main__":
    output = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    if output:
        output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="airlock-control-lab-") as directory:
        scenario(Path(directory), output)
