"""Fullscreen synthetic presentation backed by a dedicated AIRLOCK controller."""
from pathlib import Path
from queue import Empty, Queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from clean_types import Refuse, VERIFIED
from client import Client
from composer import Composer
from expo_fixture import DRAFT, PHOTO, PURIFIED, REGION, SHARING, VALUE
from files import Files, Review, result
from prism import Design, Dialog
from protocol import APP_VERSION, PipeError

STEPS = (
    ("X-RAY", "Inspect a fictional exhibit", "Read the parser, metadata and OCR findings from a bundled synthetic PNG."),
    ("PURIFY", "Verify selected removals", "Remove the planted metadata and mask the pictured address. Inspect both images."),
    ("VAULT", "Review a synthetic draft", "Designate an exact value, build a preview and independently verify the selected removal."),
    ("GATEKEEPER", "Prepare an approved sharing copy", "Check the strict sharing policy and reopen the exact bytes during local publication."),
    ("RADAR + CONTROL", "Review activity and runtime", "Read the demonstration ledger and recheck the runtime on this workstation."),
)


class Expo(Dialog):
    def __init__(self, root: tk.Tk, design: Design) -> None:
        super().__init__(root, "AIRLOCK | Expo")
        self.client = Client(expo=True)
        self.design = design
        self.messages: Queue = Queue()
        self.cancel = threading.Event()
        self.started = 0.0
        self.busy = False
        self.closing = False
        self.ready = False
        self.step = 0
        self.completed = -1
        self.report: dict = {}
        self.review: Review | None = None
        self.vault_opened = False
        self.views: dict[int, dict] = {}
        self.photos: list[ImageTk.PhotoImage] = []
        self.status = tk.StringVar()
        self.elapsed = tk.StringVar()
        self.fullscreen = False
        window = self.window
        window.geometry(f"{min(1170, root.winfo_screenwidth() - 40)}x{min(760, root.winfo_screenheight() - 90)}")
        window.minsize(820, 540)
        window.bind("<Alt-Left>", lambda _: self.navigate(-1))
        window.bind("<Alt-Right>", lambda _: self.navigate(1))
        window.bind("<F11>", self.toggle_fullscreen)
        frame = ttk.Frame(window, padding=(28, 16))
        frame.pack(fill="both", expand=True)
        top = ttk.Frame(frame)
        top.pack(fill="x")
        ttk.Label(top, image=design.mark).pack(side="left", padx=(0, 10))
        ttk.Label(top, text=f"AIRLOCK EXPO   ·   Synthetic session   ·   {APP_VERSION}", style="Accent.TLabel").pack(side="left")
        ttk.Button(top, text="Exit  Esc", command=self.close).pack(side="right")
        ttk.Button(top, text="Fullscreen  F11", command=self.toggle_fullscreen).pack(side="right", padx=7)
        self.restart_button = ttk.Button(top, text="Restart session", command=self.restart)
        self.restart_button.pack(side="right")
        ttk.Separator(frame).pack(fill="x", pady=(11, 8))
        self.stage = ttk.Label(frame, style="Accent.TLabel")
        self.stage.pack(anchor="w")
        self.title = ttk.Label(frame, style="Expo.TLabel")
        self.title.pack(anchor="w")
        self.subtitle = ttk.Label(frame, style="ExpoBody.TLabel", wraplength=850)
        self.subtitle.pack(anchor="w", pady=(0, 9))
        self.panes = ttk.Frame(frame)
        self.panes.pack(fill="x")
        self.panes.columnconfigure((0, 1), weight=1, uniform="expo")
        footer = ttk.Frame(frame)
        footer.pack(side="bottom", fill="x", pady=(8, 0))
        self.previous_button = ttk.Button(footer, text="‹  Previous", command=lambda: self.navigate(-1))
        self.previous_button.pack(side="left")
        self.next_button = ttk.Button(footer, text="Next  ›", command=lambda: self.navigate(1))
        self.next_button.pack(side="left", padx=6)
        self.action = ttk.Button(footer, style="Start.TButton")
        self.action.pack(side="right")
        self.cancel_button = ttk.Button(footer, text="Cancel operation", command=self.cancel_operation)
        self.cancel_button.pack(side="right", padx=6)
        meter = ttk.Frame(frame)
        meter.pack(side="bottom", fill="x")
        self.progress = ttk.Progressbar(meter, mode="indeterminate")
        ttk.Label(frame, textvariable=self.elapsed, style="Muted.TLabel").pack(side="bottom", anchor="w")
        ttk.Label(frame, textvariable=self.status, style="Warn.TLabel", wraplength=900).pack(side="bottom", anchor="w")
        box = ttk.Frame(frame)
        box.pack(fill="both", expand=True)
        scroll = ttk.Scrollbar(box)
        scroll.pack(side="right", fill="y")
        self.details = tk.Text(box, wrap="word", height=4, width=50, padx=14, pady=8, takefocus=True,
                               relief="flat", state="disabled", yscrollcommand=scroll.set)
        self.details.pack(fill="both", expand=True)
        scroll.configure(command=self.details.yview)
        self.design.recolor(window)
        self.details.configure(font=design.type("ExpoBody"))
        self.render()
        self.toggle_fullscreen()
        self.restart()
        window.after_idle(window.focus_set)
        self.window.after(40, self.poll)

    def toggle_fullscreen(self, _event=None) -> str:
        self.fullscreen = not self.fullscreen
        self.window.attributes("-fullscreen", self.fullscreen)
        return "break"

    def navigate(self, direction: int) -> str:
        step = self.step + direction
        if not self.busy and self.ready and 0 <= step < len(STEPS) and step <= self.completed + 1:
            self.step = step
            self.status.set("")
            self.render()
        return "break"

    def control(self) -> dict:
        answer = result(self.client.call("health", timeout=65, progress=self.update_progress, cancel=self.cancel))
        return answer

    @staticmethod
    def qualified(health: dict) -> bool:
        return (health.get("positive_control") is True and health.get("sqlite_available") is True and
                health.get("file_pipeline") == "complete" and
                health.get("dependency_integrity") == "local_worker_inventory_checked")

    def restart(self) -> None:
        if self.busy:
            return
        self.ready = False
        self.completed = -1
        self.step = 0
        self.views.clear()
        self.report = {}
        self.review = None
        self.vault_opened = False

        def start() -> dict:
            self.client.start()
            return self.control()

        def opened(answer: dict) -> None:
            self.ready = self.qualified(answer)
            self.status.set("Demo runtime ready." if self.ready else
                            "Demo runtime degraded. Use CONTROL to diagnose, then restart Expo.")

        self.render()
        self.run("Checking the synthetic session runtime", start, opened)

    def update_progress(self, _percent: int, stage: str) -> None:
        self.messages.put(("stage", stage.replace("_", " ")))

    def run(self, label, action, finish) -> None:
        if self.busy or self.closing:
            return
        self.busy = True
        self.started = time.monotonic()
        self.cancel.clear()
        if self.review:
            self.review.cancel.clear()
        self.status.set(label + "…")
        self.progress.pack(fill="x", pady=(5, 0))
        self.progress.start(18)
        self.update_buttons()

        def worker() -> None:
            try:
                output = action()
                self.messages.put(("done", (output, finish)))
            except (PipeError, Refuse) as error:
                self.messages.put(("error", str(error).replace("_", " ")))
            except Exception:
                self.messages.put(("error", "Local operation unavailable"))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self) -> None:
        try:
            while True:
                kind, payload = self.messages.get_nowait()
                if kind == "closed":
                    super().close()
                    return
                if self.closing:
                    continue
                if kind == "stage":
                    if not self.cancel.is_set():
                        self.status.set(payload)
                    continue
                self.busy = False
                self.progress.stop()
                self.progress.pack_forget()
                if kind == "error":
                    self.status.set(f"{payload.capitalize()}. Restart the synthetic session to retry.")
                    self.ready = False
                else:
                    answer, finish = payload
                    finish(answer)
                self.render()
        except Empty:
            pass
        if self.busy:
            self.elapsed.set(f"Elapsed  {time.monotonic() - self.started:.0f} s")
        self.window.after(40, self.poll)

    def cancel_operation(self) -> None:
        self.cancel.set()
        if self.review:
            self.review.cancel.set()
        self.status.set("Cancellation requested. Waiting for the controller.")

    def close(self, _event=None) -> str:
        if self.closing:
            return "break"
        self.closing = True
        self.cancel_operation()
        self.update_buttons()

        def stop() -> None:
            try:
                self.client.close()
            finally:
                self.messages.put(("closed", None))

        threading.Thread(target=stop, daemon=True).start()
        return "break"

    def update_buttons(self) -> None:
        idle = not self.busy and not self.closing
        self.previous_button.configure(state="normal" if idle and self.step > 0 else "disabled")
        self.next_button.configure(state="normal" if idle and self.ready and
                                   self.step < len(STEPS) - 1 and self.step <= self.completed else "disabled")
        self.restart_button.configure(state="normal" if idle else "disabled")
        self.cancel_button.configure(state="normal" if self.busy and not self.closing else "disabled")
        self.action.configure(state="normal" if idle and self.ready and self.step > self.completed else "disabled")

    def render(self) -> None:
        name, title, about = STEPS[self.step]
        self.stage.configure(text=f"{self.step + 1} / {len(STEPS)}   ·   {name}")
        self.title.configure(text=title)
        self.subtitle.configure(text=about)
        for child in self.panes.winfo_children():
            child.destroy()
        self.photos.clear()
        view = self.views.get(self.step, {})
        images = view.get("images", ())
        if images:
            self.panes.pack(after=self.subtitle, fill="x")
        else:
            self.panes.pack_forget()
        for column, (label, pixels) in enumerate(images):
            image = Image.frombytes("RGB", tuple(pixels["preview"]), pixels["rgb"])
            image.thumbnail((420, 188), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image, master=self.window)
            self.photos.append(photo)
            card = ttk.Frame(self.panes, style="Card.TFrame", padding=6)
            card.grid(row=0, column=column, sticky="ew", padx=5, pady=(0, 6))
            ttk.Label(card, text=label, style="CardAccent.TLabel").pack(anchor="w")
            ttk.Label(card, image=photo, style="Card.TLabel").pack()
        Composer.write(self.details, view.get("text", "Only the bundled fixture and temporary Expo activity are used."))
        actions = (
            ("Inspect synthetic file", self.inspect),
            ("Review and verify plan…", self.sanitize),
            ("Verify synthetic draft", self.vault),
            ("Review and verify sharing plan…", self.sanitize),
            ("Read activity and check runtime", self.summarize),
        )
        label, action = actions[self.step]
        if self.step in (1, 3) and self.review and view.get("verified"):
            label, action = "Approve local export…", self.export
        elif self.step == 2 and view.get("identity"):
            label, action = "Approve this preview…", self.approve_vault
        self.action.configure(text=label, command=action)
        self.update_buttons()

    def complete(self, text: str) -> None:
        self.views.setdefault(self.step, {})["text"] = text
        self.completed = self.step
        self.status.set("Step completed.")

    def inspect(self) -> None:
        def inspected(report: dict) -> None:
            self.report = report
            details = [f"Inspection {report['status']} · original integrity {report['integrity']}",
                       f"{len(report['findings'])} detector findings · {len(report['metadata'])} metadata findings",
                       f"SHA-256  {report['sha256']}"]
            for finding in report["metadata"] + report["findings"]:
                details.append(f"{finding['category'].replace('_', ' ')} · {finding['masked']} · {finding['detector']}")
            details.extend(f"OCR · {row['characters']} characters · {row['ms']} ms" for row in report["ocr"])
            details.extend(f"Inspection issue · {issue}" for issue in report["issues"])
            if report["status"] == "complete" and report["integrity"] == "verified" and report["activity"] == "finished":
                self.complete("\n".join(details))
            else:
                self.views[0] = {"text": "\n".join(details)}
                self.status.set("Inspection incomplete. Review this result and retry the synthetic fixture.")

        self.run("Inspecting fictional field notes",
                 lambda: Files(self.client).inspect(Path(PHOTO), self.cancel, self.update_progress), inspected)

    def sanitize(self) -> None:
        sharing = self.step == 3
        if not messagebox.askyesno("Approve synthetic plan",
                "Remove PNG metadata and redact the address at pixel bounds (43, 201, 685, 278)? "
                "The controller will independently check the candidate. Other content may remain.",
                default="no", parent=self.window):
            return

        def build() -> dict:
            report = Files(self.client).inspect(Path(PHOTO), self.cancel, self.update_progress) if sharing else self.report
            if self.cancel.is_set():
                raise PipeError("cancelled")
            review = Review(self.client, report, sharing, lambda stage: self.update_progress(0, stage))
            review.cancel = self.cancel
            try:
                plan = review.plan | {"boxes": [list(REGION)]}
                state = review.run(plan)
                if state != VERIFIED or not review.eligible:
                    raise Refuse(review.reason or ("sharing_refused" if sharing else state))
                return {"review": review, "images": (("Original", review.preview(1, False)),
                                                      ("Independently verified candidate", review.preview(1, True)))}
            except BaseException:
                # Closing a review must not reset the presentation's cancellation event.
                review.cancel = threading.Event()
                review.close()
                raise

        def built(answer: dict) -> None:
            self.review = answer["review"]
            self.views[self.step] = {
                "images": answer["images"], "verified": True,
                "text": ("Selected removals verified. Original identity was rechecked.\n"
                         + ("Strict sharing policy allowed the candidate. Delivery remains a separate action.\n" if sharing else "")
                         + f"Candidate SHA-256  {self.review.receipt['output_sha256']}\n"
                         "Review the candidate and approve a new local copy inside this synthetic session."),
            }
            self.status.set("Awaiting a separate export decision.")

        self.run("Building and independently verifying selected removals", build, built)

    def export(self) -> None:
        review = self.review
        if review is None:
            return
        sharing = self.step == 3
        alias = SHARING if sharing else PURIFIED
        filename = "Expo manual copy.png" if sharing else "Expo purified.png"
        checksum = review.receipt["output_sha256"]
        if not messagebox.askyesno("Approve synthetic export",
                f"Publish {filename} inside the temporary Expo session?\n\nCandidate SHA-256\n{checksum}\n\n"
                "This creates a new local file. Only selected removals were verified.",
                default="no", parent=self.window):
            return

        def publish() -> dict:
            try:
                if not review.export(Path(alias)) or review.receipt.get("disk_reverified") is not True:
                    raise Refuse(review.reason or "disk_verification_unavailable")
                if review.reason:
                    raise Refuse(review.reason)
                return review.receipt
            finally:
                review.cancel = threading.Event()
                review.close()

        def published(receipt: dict) -> None:
            self.review = None
            self.complete(f"{filename} published in the temporary Expo session.\n"
                          f"Reopened bytes passed independent verification. SHA-256  {receipt['output_sha256']}\n"
                          "Original identity was rechecked. This export stayed local.")

        self.run("Reopening and publishing the approved local copy", publish, published)

    def vault_call(self, op: str, **fields) -> dict:
        answer = result(self.client.call("vault", command={"op": op} | fields, cancel=self.cancel))
        return answer

    def vault(self) -> None:
        def verify() -> dict:
            if not self.vault_opened:
                opened = self.vault_call("open")
                if opened["status"] != "opened":
                    raise Refuse(opened["status"])
            designated = self.vault_call("designation")
            if designated["status"] != "ok":
                raise Refuse(designated["status"])
            scan = self.vault_call("scan", text=DRAFT)
            matches = self.vault_call("matches", text=DRAFT, targets=[VALUE])
            if scan["status"] != "complete" or matches["status"] != "ok":
                raise Refuse("draft_scan_incomplete")
            selected = [[start, end] for start, end, _ in matches["matches"]]
            candidate = self.vault_call("preview", text=DRAFT, targets=[VALUE], ranges=selected)
            if candidate["status"] != "candidate":
                raise Refuse(candidate["status"])
            identity = {key: candidate[key] for key in ("review", "output")}
            proof = self.vault_call("verify", **identity)
            if proof["status"] != "verified":
                raise Refuse(proof["status"])
            return {"identity": identity, "candidate": candidate["candidate"], "original_count": len(scan["findings"]),
                    "remaining": proof["findings"]}

        def verified(answer: dict) -> None:
            self.vault_opened = True
            self.views[2] = answer | {"text": f"Local draft\n{DRAFT}\nCandidate\n{answer['candidate']}\n"
                                    f"Original detector findings {answer['original_count']} · "
                                    f"Remaining findings {len(answer['remaining'])}\n"
                                    "One designated value was selected and independently verified."}
            self.status.set("Selected removal verified. Review the candidate before approval.")

        self.run("Designating, scanning and verifying the synthetic draft", verify, verified)

    def approve_vault(self) -> None:
        view = self.views[2]
        if not messagebox.askyesno("Approve synthetic preview",
                f"Approve this verified preview? Remaining findings from the rescan: {len(view['remaining'])}. "
                "The preview stays inside Expo.", default="no", parent=self.window):
            return

        def approved(answer: dict) -> None:
            if answer["status"] == "approved":
                self.complete(view["text"] + "\nPreview approved in memory. No copy or save was requested.")
            else:
                self.ready = False
                self.status.set(f"Approval refused ({answer['status']}). Restart the presentation to retry.")

        self.run("Recording the one-use approval",
                 lambda: self.vault_call("approve", **view["identity"], acknowledge=bool(view["remaining"])), approved)

    def summarize(self) -> None:
        def read() -> dict:
            return {"health": self.control(), "activity": result(self.client.call("activity", filters={}, cancel=self.cancel))}

        def summary(answer: dict) -> None:
            health, ledger = answer["health"], answer["activity"]
            lines = [f"Runtime readiness  {'Ready' if self.qualified(health) else 'Degraded'}",
                     f"File pipeline  {health.get('file_pipeline', 'unavailable')} · Engine control  {health['positive_control']}",
                     f"Temporary Expo ledger  {ledger['total']} recorded stages", ""]
            lines.extend(f"{key.replace('_', ' ')}  ·  {count}" for key, count in sorted(ledger["counts"].items()))
            lines.extend(("", "Production release blocked. Detection can miss values. Worker access tests have a bounded scope. "
                          "Shared-memory and package-state containment and publisher signing remain pending."))
            if self.qualified(health):
                self.complete("\n".join(lines))
            else:
                self.views[self.step] = {"text": "\n".join(lines)}
                self.status.set("Runtime recheck degraded. Open CONTROL to investigate after leaving Expo.")

        self.run("Checking the current runtime and reading the Expo ledger", read, summary)
