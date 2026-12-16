"""Exercise the PRISM UI and its independent synthetic Expo controller on Windows."""
import json
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from desktop_e2e import ROOT, SyntheticClient, capture as capture_window, wait, working_set
from main import Desktop, TkinterDnD, WORKSPACES
from expo_fixture import PHOTO
from prism import THEMES


def capture(window, destination: Path) -> None:
    capture_window(window, destination)
    with Image.open(destination) as image:
        low, high = image.convert("L").getextrema()
    assert high - low > 40, f"Window capture was blank: {destination.name}"


def scenario(folder: Path, screenshots: Path) -> None:
    (folder / "policy.json").write_bytes((ROOT / "engine" / "policy.json").read_bytes())
    client = SyntheticClient(folder / "synthetic.sqlite")
    start = time.perf_counter()
    root = TkinterDnD.Tk()
    desktop = Desktop(root, client)
    root.update()
    timings = {"window_ms": round((time.perf_counter() - start) * 1000, 2)}
    try:
        timings["ready_ms"] = wait(root, lambda: desktop.file_ready and desktop.text_ready and not desktop.busy)
        timings["idle_working_set"] = working_set(client)
        desktop.reference("LIVE", "UPLOAD_RECEIVER_EVIDENCE.md")
        desktop.reference("LAB", "TESTING.md")
        desktop.reference("LAB", "PRODUCT_QUALIFICATION_MATRIX.md")
        desktop.qualification("LAB")
        assert "Qualification record unavailable" not in desktop.views["LAB"].get("1.0", "end")
        geography = {"Dark": "1250x620+0+0", "Light": "1320x680+0+0", "High contrast": "1250x620+0+0"}
        for theme in THEMES:
            started = time.perf_counter()
            desktop.change_theme(theme)
            root.update_idletasks()
            timings[f"theme_{theme}_ms"] = round((time.perf_counter() - started) * 1000, 2)
            root.geometry(geography[theme])
            for route in WORKSPACES:
                desktop.show(route)
                root.update()
                wait(root, lambda: not desktop.busy)
                assert desktop.pages[route].winfo_viewable()
                assert desktop.cancel_button.winfo_viewable()
                if theme != "High contrast" or route == "VAULT":
                    capture(root, screenshots / f"{theme.lower().replace(' ', '-')}-{route.lower()}.png")
        desktop.toggle_nav()
        assert desktop.collapsed and int(desktop.rail.cget("width")) == 61
        desktop.toggle_nav()
        desktop.toggle_text()
        assert desktop.large.get()
        desktop.show("VAULT")
        root.geometry("1075x620+0+0")
        root.update()
        copy = desktop.composer.review_buttons["Copy"]
        assert copy.winfo_viewable() and copy.winfo_rootx() + copy.winfo_width() <= root.winfo_rootx() + root.winfo_width()
        desktop.toggle_text()
        desktop.change_theme("Dark")
        desktop.show("Overview")
        wait(root, lambda: not desktop.busy)
        desktop.links["Overview"].focus_force()
        root.update()
        started = time.perf_counter()
        desktop.links["Overview"].event_generate("<Control-k>")
        root.update()
        timings["palette_ms"] = round((time.perf_counter() - started) * 1000, 2)
        palette = root.grab_current()
        assert palette is not None and palette.title() == "AIRLOCK | Command palette"
        capture(palette, screenshots / "palette.png")
        palette.event_generate("<Escape>")
        root.update()
        assert root.grab_current() is None and root.focus_get() == desktop.links["Overview"]
        print("PASS three themes, ten workspaces, collapsible rail, larger text and command focus return", flush=True)

        local_before = client.call("activity", filters={})
        desktop.open_expo()
        expo = desktop.expo
        wait(root, lambda: not expo.busy)
        assert expo.ready, expo.status.get()
        assert expo.client.call("inspect", path=str(folder / "policy.json")) == {"error": "invalid_path"}
        assert expo.client.call("retention", limit=100, confirmed=True) == {"error": "invalid_request"}
        assert expo.client.call("vault", command={"op": "scan", "text": "different input"}) == {"error": "invalid_request"}
        assert expo.client.call("activity", filters={})["total"] == 0
        timings["expo_initial_fullscreen"] = bool(expo.fullscreen and expo.window.attributes("-fullscreen"))
        if not timings["expo_initial_fullscreen"]:
            if expo.fullscreen:
                expo.toggle_fullscreen()
            expo.window.focus_force()
            root.update()
            expo.window.event_generate("<F11>")
        wait(root, lambda: expo.fullscreen and bool(expo.window.attributes("-fullscreen")))
        expo.inspect()
        timings["expo_inspect_ms"] = wait(root, lambda: not expo.busy)
        assert expo.completed == 0, expo.status.get()
        assert expo.report["metadata"], expo.report["issues"]
        capture(expo.window, screenshots / "expo-x-ray.png")
        for step in (1, 2, 3, 4):
            expo.navigate(1)
            assert expo.step == step
            if step in (1, 3):
                with patch("tkinter.messagebox.askyesno", return_value=False):
                    expo.sanitize()
                assert not expo.busy and expo.review is None
                with patch("tkinter.messagebox.askyesno", return_value=True):
                    expo.sanitize()
                timings[f"expo_step_{step}_verify_ms"] = wait(root, lambda: not expo.busy, 150)
                assert expo.review and expo.review.eligible, expo.status.get()
                original, candidate = (view["rgb"] for _, view in expo.views[step]["images"])
                assert len(expo.photos) == 2 and original != candidate
                assert expo.client.call("purify_export", operation=expo.review.operation, path=str(folder / "bad.png"),
                                        sha=expo.review.receipt["output_sha256"]) == {"error": "invalid_path"}
                capture(expo.window, screenshots / ("expo-purify.png" if step == 1 else "expo-gatekeeper.png"))
                with patch("tkinter.messagebox.askyesno", return_value=False):
                    expo.export()
                assert not expo.busy and expo.completed == step - 1
                with patch("tkinter.messagebox.askyesno", return_value=True):
                    expo.export()
                timings[f"expo_step_{step}_export_ms"] = wait(root, lambda: not expo.busy, 100)
                assert "Reopened bytes passed" in expo.views[step]["text"], expo.status.get()
            elif step == 2:
                expo.vault()
                wait(root, lambda: not expo.busy)
                assert "[REDACTED]" in expo.views[step]["candidate"], expo.status.get()
                assert expo.completed == 1
                with patch("tkinter.messagebox.askyesno", return_value=True):
                    expo.approve_vault()
                wait(root, lambda: not expo.busy)
                capture(expo.window, screenshots / "expo-vault.png")
            else:
                expo.summarize()
                wait(root, lambda: not expo.busy)
                capture(expo.window, screenshots / "expo-radar-control.png")
            assert expo.completed == step, expo.status.get()
        if not expo.fullscreen:
            expo.toggle_fullscreen()
        wait(root, lambda: bool(expo.window.attributes("-fullscreen")))
        expo.window.focus_force()
        root.update()
        expo.window.event_generate("<F11>")
        timings["expo_fullscreen_exit_ms"] = wait(
            root, lambda: not expo.fullscreen and not expo.window.attributes("-fullscreen"))
        activity = expo.client.call("activity", filters={})
        assert activity["counts"]["desktop_share/manual_copy_exported"] == 1
        assert activity["counts"]["purify/output_exported"] == 2
        assert "composer/copied" not in activity["counts"]
        assert client.call("activity", filters={}) == local_before
        expo.restart()
        wait(root, lambda: not expo.busy)
        assert expo.ready and expo.completed == -1 and expo.client.call("activity", filters={})["total"] == 0
        assert client.call("activity", filters={}) == local_before
        expo.run("Synthetic cancellation control",
                 lambda: expo.client.call("inspect", path=PHOTO, timeout=40, cancel=expo.cancel),
                 lambda answer: expo.status.set(answer.get("error", answer.get("report", {}).get("status", "unknown"))))
        expo.cancel_operation()
        timings["expo_cancel_ms"] = wait(root, lambda: not expo.busy)
        accepted = ("cancelled", "source unavailable", "Cancelled. Restart the synthetic session to retry.")
        assert expo.status.get() in accepted, expo.status.get()
        expo.window.focus_force()
        root.update()
        expo.window.event_generate("<Escape>")
        wait(root, lambda: expo.client.process is None and not expo.window.winfo_exists())
        print("PASS five real Expo steps, verified disk exports, refusal, cancellation and isolated restart", flush=True)
        print(json.dumps(timings), flush=True)
    finally:
        desktop.close()
        deadline = time.monotonic() + 20
        while client.process is not None and time.monotonic() < deadline:
            root.update()
            time.sleep(.02)
        assert client.process is None


if __name__ == "__main__":
    output = Path(sys.argv[1]).resolve()
    output.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="airlock-control-lab-") as directory:
        scenario(Path(directory), output)
