"""AIRLOCK PRISM native Windows shell."""
from collections import Counter
import ctypes
from datetime import datetime, timezone
import json
from pathlib import Path
from queue import Empty, Queue
from statistics import median
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

HERE = Path(__file__).resolve().parent
INSTALLED = Path(sys.base_prefix) == HERE.parent / "python"
sys.path[:0] = [str(HERE), str(HERE.parent / "xray")]
from client import Client
from composer import Composer
from files import Files, Review
from prism import ActionRow, Design, Dialog, ICONS, PaletteDialog, THEMES
from protocol import APP_VERSION, PipeError, unique
from app import Viewer
from tkinterdnd2 import TkinterDnD

WORKSPACES = ("Overview", "LIVE", "X-RAY", "PURIFY", "VAULT", "GATEKEEPER", "RADAR", "POLICY", "LAB", "CONTROL")
HEADINGS = {
    "Overview": "Privacy command center",
    "LIVE": "Browser integration",
    "X-RAY": "File intelligence",
    "PURIFY": "Comparison studio",
    "VAULT": "Secure Composer",
    "GATEKEEPER": "Protected sharing review",
    "RADAR": "Local activity",
    "POLICY": "Effective configuration",
    "LAB": "Research qualification",
    "CONTROL": "Runtime diagnostics",
}
HELP = {
    "Overview": "Start with runtime readiness. Use X-RAY to inspect files or VAULT to review text. "
                "AIRLOCK processes content locally. This development build is for synthetic material.",
    "LIVE": "Install and register a reviewed extension and native host using the launch guide. "
            "A compatible clipboard port can be observed while its browser window is open.",
    "X-RAY": "Select local files, then select a file in the queue. Findings are masked. "
             "Only locations supplied by the parser are shown.",
    "PURIFY": "Inspect a file, choose removals and approve the plan. Review the independently verified candidate "
              "before choosing a new output filename. Other content may remain.",
    "VAULT": "Designate values or select ranges, preview and verify the candidate. Each copy, save or receipt "
             "needs a separate approval. Drafts stay in operation memory.",
    "GATEKEEPER": "Review the file and any supported removals. Verify the exact candidate and choose a new local "
                  "filename. Sharing the exported copy is a separate action.",
    "RADAR": "Filter fixed local activity metadata with dates, operation and destination. "
             "Stage counts can include multiple events for one operation.",
    "POLICY": "Review the effective configuration before editing. Changing policy can invalidate pending reviews "
              "and reduce protection. Shorter retention removes older activity records.",
    "LAB": "Qualification records describe historical, scoped experiments. "
           "Run synthetic controls to exercise the current local runtime.",
    "CONTROL": "Check local runtime status or restart the AIRLOCK-owned controller. "
               "Restart invalidates pending file reviews and composer approvals.",
}


class Desktop:
    def __init__(self, root: tk.Tk, client: Client | None = None) -> None:
        self.root = root
        self.client = client or Client()
        self.messages: Queue = Queue()
        self.busy = False
        self.ready = False
        self.closing = False
        self.health: dict = {}
        self.policy_view: dict = {}
        self.live_history = ""
        self.cancel = threading.Event()
        self.status = tk.StringVar(value="Starting desktop controller…")
        self.notice = tk.StringVar()
        self.notifications = tk.BooleanVar(value=True)
        self.route = tk.StringVar()
        self.heading = tk.StringVar()
        self.pages: dict[str, ttk.Frame] = {}
        self.views: dict[str, tk.Text] = {}
        self.links: dict[str, ttk.Button] = {}
        self.design = Design(root)
        self.scheme = tk.StringVar(value="Dark")
        self.large = tk.BooleanVar(value=False)
        self.collapsed = False
        self.operation_started: float | None = None
        self.operation_time = tk.StringVar()
        self.operation_active = False
        self.overview_metrics = {key: tk.StringVar(value="Checking…") for key in (
            "Runtime", "Browser link", "Inspections", "Verified removals")}
        self.live_cards: dict[str, tk.StringVar] = {}
        self.expo = None
        self.browser_checked = ""
        root.title("AIRLOCK | PRISM")
        width = min(1260, root.winfo_screenwidth() - 32)
        height = min(800, root.winfo_screenheight() - 100)
        root.geometry(f"{width}x{height}")
        root.minsize(900, 580)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.report_callback_exception = self.callback_failed

        self.rail = rail = ttk.Frame(root, style="Rail.TFrame", width=192)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        brand = ttk.Frame(rail, style="Rail.TFrame")
        brand.pack(fill="x", padx=12, pady=(17, 0))
        ttk.Label(brand, image=self.design.mark, style="Rail.TLabel").pack(side="left")
        self.brand_name = ttk.Label(brand, text="AIRLOCK", style="Brand.TLabel")
        self.brand_name.pack(side="left", padx=(7, 0))
        self.tagline = ttk.Label(rail, text="Inspect. Refine. Control.", style="Rail.TLabel")
        self.tagline.pack(fill="x", padx=13, pady=(5, 6))
        ttk.Button(rail, text="≡", command=self.toggle_nav, width=3, takefocus=True).pack(anchor="w", padx=12, pady=(4, 8))
        self.version = ttk.Label(rail, text=f"{APP_VERSION}  ·  Experimental", style="Rail.TLabel")
        self.version.pack(side="bottom", anchor="w", padx=12, pady=12)
        for name in WORKSPACES:
            button = ttk.Button(rail, text=f"{ICONS[name]}   {name}", style="Nav.TButton",
                                command=lambda target=name: self.show(target))
            button.pack(fill="x", padx=9, pady=1)
            self.links[name] = button

        content = ttk.Frame(root, padding=(20, 13, 20, 10))
        content.pack(side="left", fill="both", expand=True)
        tools = ttk.Frame(content)
        tools.pack(fill="x")
        ttk.Label(tools, textvariable=self.route, style="Accent.TLabel").pack(side="left")
        ttk.Button(tools, text="Help", command=self.help).pack(side="right")
        ttk.Button(tools, text="Expo", command=self.open_expo).pack(side="right", padx=(0, 6))
        ttk.Button(tools, text="Commands  Ctrl+K", command=self.commands).pack(side="right", padx=(0, 6))
        theme = ttk.Combobox(tools, textvariable=self.scheme, values=tuple(THEMES), state="readonly", width=13)
        theme.pack(side="right", padx=(0, 6))
        theme.bind("<<ComboboxSelected>>", lambda _: self.apply_theme())
        ttk.Label(tools, text="Theme", style="Muted.TLabel").pack(side="right", padx=(0, 5))
        ttk.Label(content, textvariable=self.heading, style="Title.TLabel").pack(anchor="w", pady=(1, 7))
        footer = ttk.Frame(content)
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        self.cancel_button = ttk.Button(footer, text="Cancel operation", command=self.cancel_current, state="disabled")
        self.cancel_button.pack(side="right")
        ttk.Label(footer, textvariable=self.operation_time, style="Muted.TLabel").pack(side="right", padx=8)
        ttk.Label(footer, textvariable=self.status).pack(side="left")
        meter = ttk.Frame(content)
        meter.pack(side="bottom", fill="x")
        self.operation_bar = ttk.Progressbar(meter, mode="indeterminate")
        ttk.Label(content, textvariable=self.notice, style="Warn.TLabel", wraplength=720).pack(side="bottom", anchor="w")
        self.viewport = ttk.Frame(content)
        self.viewport.pack(fill="both", expand=True)
        for name in WORKSPACES:
            if name not in ("PURIFY", "GATEKEEPER"):
                self.pages[name] = ttk.Frame(self.viewport)
        self.pages["PURIFY"] = self.pages["GATEKEEPER"] = self.pages["X-RAY"]

        self.file_note = tk.StringVar()
        ttk.Label(self.pages["X-RAY"], textvariable=self.file_note, wraplength=670, style="Muted.TLabel").pack(anchor="w")
        self.viewer = Viewer(root, parent=self.pages["X-RAY"], inspector=Files(self.client),
                             operation_factory=lambda report, sharing, progress: Review(self.client, report, sharing, progress),
                             activity=lambda: self.show("RADAR"), available=lambda: self.file_ready and not self.busy,
                             design=self.design)
        self.composer = Composer(self.pages["VAULT"], self)
        self.make_panels()
        self.apply_theme()
        root.bind("<Alt-Left>", lambda _: self.switch(-1))
        root.bind("<Alt-Right>", lambda _: self.switch(1))
        root.bind("<Control-k>", self.commands)
        root.bind("<F1>", self.help)
        root.after(45, self.poll)
        root.after(5000, self.poll_browser)
        self.show("Overview")
        root.after(25, self.start)

    def apply_theme(self) -> None:
        self.design.apply(self.scheme.get(), self.large.get())

    def change_theme(self, name: str) -> None:
        self.scheme.set(name)
        self.apply_theme()

    def toggle_text(self) -> None:
        self.large.set(not self.large.get())
        self.apply_theme()

    def toggle_nav(self) -> None:
        self.collapsed = not self.collapsed
        for name, button in self.links.items():
            button.configure(text=ICONS[name] if self.collapsed else f"{ICONS[name]}   {name}")
        if self.collapsed:
            self.brand_name.pack_forget()
            self.tagline.configure(text="")
            self.version.configure(text="PRISM")
            self.rail.configure(width=61)
        else:
            self.rail.configure(width=192)
            self.brand_name.pack(side="left", padx=(7, 0))
            self.tagline.configure(text="Inspect. Refine. Control.")
            self.version.configure(text=f"{APP_VERSION}  ·  Experimental")

    def commands(self, _event=None) -> str:
        if not self.root.grab_current():
            commands = [(f"Open {name}", lambda route=name: self.show(route)) for name in WORKSPACES]
            commands.extend((
                ("Inspect local files", lambda: self.file_action("X-RAY")),
                ("View recent activity", lambda: self.show("RADAR")),
                ("Check runtime health", lambda: (self.show("CONTROL"), self.start())),
                ("Open qualification report", lambda: (self.show("LAB"), self.qualification("LAB"))),
                ("Show workspace help", self.help), ("Open Expo Mode", self.open_expo),
                ("Toggle larger text", self.toggle_text),
            ))
            commands.extend((f"Change theme to {name}", lambda theme=name: self.change_theme(theme))
                            for name in THEMES)
            PaletteDialog(self.root, commands, self.design)
        return "break"

    def help(self, _event=None) -> str:
        if self.root.grab_current():
            return "break"
        name = self.route.get()
        dialog = Dialog(self.root, f"AIRLOCK | {name} help")
        frame = ttk.Frame(dialog.window, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=HEADINGS[name], style="Section.TLabel").pack(anchor="w")
        ttk.Label(frame, text=HELP[name], wraplength=490).pack(anchor="w", pady=10)
        ttk.Label(frame, text="Experimental. Automatic detection can miss information. "
                  "Review all output before sharing. Browser qualification is limited to recorded scopes.",
                  wraplength=490, style="Warn.TLabel").pack(anchor="w", pady=(0, 10))
        actions = ttk.Frame(frame)
        actions.pack(fill="x")
        ttk.Button(actions, text="Toggle larger text", command=self.toggle_text).pack(side="left")
        ttk.Button(actions, text="Check runtime", command=lambda: (dialog.close(), self.show("CONTROL"),
                                                                  self.start())).pack(side="left", padx=6)
        close = ttk.Button(actions, text="Close", command=dialog.close)
        close.pack(side="right")
        dialog.center()
        close.focus_set()
        self.design.recolor(dialog.window)
        return "break"

    def open_expo(self) -> None:
        if not self.working() and not self.root.grab_current():
            from expo import Expo
            self.expo = Expo(self.root, self.design)
        else:
            self.notice.set("Finish the current operation before opening Expo.")

    def make_panels(self) -> None:
        intro = ttk.Frame(self.pages["Overview"])
        intro.pack(fill="x", pady=(0, 8))
        ttk.Label(intro, text="Local runtime and retained activity", style="Muted.TLabel").pack(anchor="w")
        self.cards(self.pages["Overview"], self.overview_metrics).pack(fill="x", pady=(0, 9))
        self.buttons("Overview", (
            ("Inspect files…", lambda: self.file_action("X-RAY")), ("Sanitize…", lambda: self.file_action("PURIFY")),
            ("Open VAULT", lambda: self.show("VAULT")), ("Prepare sharing…", lambda: self.file_action("GATEKEEPER")),
            ("Getting started", self.help),
        ))
        ttk.Label(self.pages["Overview"], style="Warn.TLabel", wraplength=680,
                  text="Experimental · Production release blocked. Automatic detection can miss confidential values.").pack(
                      anchor="w", pady=(8, 0))
        for name in ("Chrome", "Edge", "Chromium"):
            self.live_cards[name] = tk.StringVar(value="Unobserved")
        self.cards(self.pages["LIVE"], self.live_cards).pack(fill="x", pady=(0, 8))
        self.buttons("LIVE", (("Refresh browser connection", self.refresh_browser),
                              ("Connection help", self.help),
                              ("Controlled receiver evidence", lambda: self.reference("LIVE", "UPLOAD_RECEIVER_EVIDENCE.md"))))
        self.filters: dict[str, tk.StringVar] = {}
        for index, (key, title) in enumerate((("from", "From (YYYY-MM-DD)"), ("until", "Through (YYYY-MM-DD)"),
                                             ("action", "Operation"), ("origin", "Destination"),
                                             ("category", "Category"), ("outcome", "Outcome"),
                                             ("verification", "Verification"))):
            bar = self.pages["RADAR"]
            control = ttk.Frame(bar)
            control.grid(row=index // 4, column=index % 4, sticky="ew", padx=(0, 6), pady=3)
            bar.columnconfigure(index % 4, weight=1)
            ttk.Label(control, text=title).pack(anchor="w")
            variable = self.filters[key] = tk.StringVar()
            field = ttk.Entry(control, textvariable=variable, width=18)
            field.pack(fill="x")
            field.bind("<Return>", lambda _: self.refresh())
        ttk.Button(bar, text="Apply filters", command=self.refresh).grid(row=1, column=3, sticky="sew", pady=4)
        self.radar_summary = ttk.Frame(bar)
        self.radar_summary.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(6, 0))
        self.radar_chart([])
        self.limit = tk.StringVar(value="10000")
        policy = self.pages["POLICY"]
        line = ttk.Frame(policy)
        line.pack(fill="x", pady=6)
        ttk.Label(line, text="Retain at most").pack(side="left")
        ttk.Combobox(line, textvariable=self.limit, values=("100", "1000", "10000"), state="readonly",
                     width=8).pack(side="left", padx=7)
        ttk.Button(line, text="Apply retention…", command=self.retain).pack(side="left")
        ttk.Button(line, text="Edit policy…", command=self.edit_policy).pack(side="left", padx=6)
        ttk.Button(line, text="Reset rules…", command=lambda: self.save_policy(None)).pack(side="left")
        ttk.Button(line, text="Refresh policy", command=self.load_policy).pack(side="right")
        self.buttons("LAB", (("Benchmark results", lambda: self.qualification("LAB")),
                             ("Run synthetic controls", self.lab),
                             ("Test commands", lambda: self.reference("LAB", "TESTING.md")),
                             ("Capability matrix", lambda: self.reference("LAB", "PRODUCT_QUALIFICATION_MATRIX.md"))))
        self.buttons("CONTROL", (("Check runtime", self.start),
                                 ("Restart owned controller", lambda: self.start(restart=True)),
                                 ("Export diagnostics…", self.diagnostics),
                                 ("Qualification record", lambda: self.qualification("CONTROL"))))
        ttk.Checkbutton(self.pages["CONTROL"], text="Show in-app completion notifications",
                        variable=self.notifications).pack(anchor="w", pady=6)
        for name in ("Overview", "LIVE", "RADAR", "POLICY", "LAB", "CONTROL"):
            parent = self.pages[name]
            box = ttk.Frame(parent, padding=(0, 9, 0, 0))
            if name == "RADAR":
                box.grid(row=3, column=0, columnspan=4, sticky="nsew")
                parent.rowconfigure(3, weight=1)
            else:
                box.pack(fill="both", expand=True)
            area = tk.Text(box, wrap="word", padx=17, pady=12, height=7,
                           state="disabled", relief="flat", takefocus=True)
            area.tag_configure("section", font=self.design.type("Section"), spacing1=4, spacing3=4)
            scroll = ttk.Scrollbar(box, command=area.yview)
            scroll.pack(side="right", fill="y")
            area.configure(yscrollcommand=scroll.set)
            area.pack(fill="both", expand=True)
            self.views[name] = area
        self.qualification("LAB")
        self.present("Overview", "Starting local runtime. Activity appears after the controller connects.")

    @staticmethod
    def cards(parent, values: dict[str, tk.StringVar]) -> ttk.Frame:
        row = ttk.Frame(parent)
        for index, (title, value) in enumerate(values.items()):
            row.columnconfigure(index, weight=1, uniform="metrics")
            card = ttk.Frame(row, style="Card.TFrame", padding=(12, 8))
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 6 if index < len(values) - 1 else 0))
            ttk.Label(card, text=title, style="Card.TLabel").pack(anchor="w")
            ttk.Label(card, textvariable=value, style="Metric.TLabel", wraplength=164).pack(anchor="w", pady=(2, 0))
        return row

    def radar_chart(self, events: list[dict]) -> None:
        for child in self.radar_summary.winfo_children():
            child.destroy()
        decisions = Counter(row["decision"] for row in events)
        timing = [row["latency_ms"] for row in events if type(row["latency_ms"]) in (int, float)]
        verification = Counter(row["verification"] for row in events if row["verification"])
        inspections = sum(row["action"] == "inspect" for row in events)
        errors = sum(row["enforcement"] in ("failed", "error") or row["health"] in ("error", "failed") for row in events)
        cancelled = sum("cancel" in row["enforcement"] for row in events)
        line = f"Shown rows  ·  {inspections} inspection events  ·  {errors} errors  ·  {cancelled} cancellations"
        if timing:
            line += f"  ·  {median(timing):.0f} ms median stage latency"
        ttk.Label(self.radar_summary, text=line, style="Muted.TLabel", wraplength=660).pack(anchor="w")
        bars = ttk.Frame(self.radar_summary)
        bars.pack(fill="x")
        for column, (label, count) in enumerate(decisions.most_common(4)):
            bars.columnconfigure(column, weight=1, uniform="distribution")
            box = ttk.Frame(bars, style="Card.TFrame", padding=(7, 4))
            box.grid(row=0, column=column, sticky="ew", padx=(0, 6), pady=3)
            ttk.Label(box, text=f"{label} · {count}", style="Card.TLabel").pack(anchor="w")
            ttk.Progressbar(box, maximum=len(events), value=count, length=60).pack(fill="x", pady=(3, 1))
        if verification:
            ttk.Label(self.radar_summary, text="Verification  ·  " + "  ·  ".join(
                f"{key} {count}" for key, count in verification.most_common(5)),
                style="Muted.TLabel", wraplength=660).pack(anchor="w")

    def buttons(self, name: str, actions) -> None:
        ActionRow(self.pages[name], actions).pack(fill="x", pady=(5, 0))

    def show(self, name: str) -> None:
        for page in self.pages.values():
            page.pack_forget()
        for key, button in self.links.items():
            button.configure(style="Current.Nav.TButton" if key == name else "Nav.TButton")
        self.route.set(name)
        self.heading.set(HEADINGS[name])
        self.pages[name].pack(fill="both", expand=True)
        if name in ("X-RAY", "PURIFY", "GATEKEEPER"):
            self.viewer.sharing = name == "GATEKEEPER"
            self.viewer.show()
            self.viewer.purify.configure(text="Review sharing copy…" if self.viewer.sharing else "PURIFY selected…")
            self.file_note.set({
                "X-RAY": "Choose files or drop them here for isolated inspection.",
                "PURIFY": "Select an inspection and review a supported transformation before exporting.",
                "GATEKEEPER": "Select → Inspect → Review → Sanitize where supported → Verify → Approve → Export locally.",
            }[name])
        if name in ("Overview", "RADAR"):
            self.refresh()
        if name == "LIVE":
            self.show_live(activity=False)
            self.refresh_browser()
        if name == "POLICY":
            self.load_policy()

    def switch(self, step: int) -> None:
        name = WORKSPACES[(WORKSPACES.index(self.route.get()) + step) % len(WORKSPACES)]
        self.show(name)
        self.links[name].focus_set()

    def present(self, name: str, text: str) -> None:
        area = self.views[name]
        Composer.write(area, text)
        area.tag_add("section", "1.0", "1.end")

    def reference(self, workspace: str, document: str) -> None:
        with (HERE.parent / document).open("r", encoding="utf-8") as report:
            self.present(workspace, report.read(160_000))

    def qualification(self, workspace: str) -> None:
        report = HERE.parent / "evidence" / "phase13" / "QUALIFICATION.txt"
        try:
            content = report.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            content = "Qualification record unavailable. See PROVING_GROUND.md in the repository."
        self.present(workspace, "Recorded research results · use CONTROL to check current runtime health.\n\n" + content)

    def callback_failed(self, *_args) -> None:
        self.notice.set("The current action could not be completed.")

    def file_action(self, name: str) -> None:
        self.show(name)
        if self.file_ready and not self.busy:
            self.viewer.pick()

    @property
    def file_ready(self) -> bool:
        roles = self.health.get("file_roles", {})
        return self.ready and self.health.get("dependency_integrity") == "local_worker_inventory_checked" and (
            self.health.get("file_pipeline") == "complete") and all(
            roles.get(role) == "launched" for role in ("parse", "preview", "build", "verify"))

    @property
    def text_ready(self) -> bool:
        return (self.ready and self.health.get("dependency_integrity") == "local_worker_inventory_checked"
                and self.health.get("positive_control") is True and self.health.get("sqlite_available") is True)

    def readiness(self) -> str:
        if not self.ready:
            return "Desktop controller unavailable"
        return "Desktop controller ready" if self.file_ready and self.text_ready else "Connected · runtime degraded"

    def working(self) -> bool:
        modal = self.viewer.workspace
        return self.busy or self.viewer.active or bool(modal and modal.win.winfo_exists())

    def run(self, label: str, action, done) -> None:
        if self.busy or self.closing:
            return
        self.busy = True
        self.cancel.clear()
        self.status.set(label + "…")
        self.notice.set("")
        def execute() -> None:
            try:
                response = action()
            except PipeError as exc:
                response = {"error": str(exc)}
            except Exception:
                response = {"error": "operation_unavailable"}
            self.messages.put(("result", (label, done, response)))
        threading.Thread(target=execute, daemon=True).start()

    def update_progress(self, _percent: int, stage: str) -> None:
        self.messages.put(("progress", stage))

    def poll(self) -> None:
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == "closed":
                    self.root.destroy()
                    return
                if kind == "progress":
                    self.status.set(value.replace("_", " "))
                    continue
                self.busy = False
                label, done, answer = value
                self.ready = self.client.process is not None and self.client.process.poll() is None
                if "error" in answer:
                    self.notice.set(answer["error"].replace("_", " ").capitalize()
                                    + ". See CONTROL for recovery.")
                elif self.notifications.get() and not label.startswith(("Reading ", "Checking ")):
                    self.notice.set("Local operation completed.")
                if not self.closing:
                    done(answer)
                if not self.busy and not self.closing:
                    self.status.set(self.readiness())
        except Empty:
            pass
        if not self.busy and not self.closing:
            if self.client.process is None or self.client.process.poll() is not None:
                self.ready = False
            if self.viewer.active:
                self.status.set(self.viewer.status.cget("text"))
            elif self.operation_active:
                self.status.set(self.readiness())
            self.viewer.choose.configure(state="normal" if self.file_ready and not self.viewer.active else "disabled")
        modal = self.viewer.workspace
        reviewing = bool(modal and modal.win.winfo_exists() and modal.busy)
        active = (self.busy or self.viewer.active or reviewing) and not self.closing
        if active != self.operation_active:
            self.operation_active = active
            self.cancel_button.configure(state="normal" if active else "disabled")
            if active:
                self.operation_started = time.monotonic()
                self.operation_bar.pack(fill="x", pady=(5, 0))
                self.operation_bar.start(18)
            else:
                self.operation_bar.stop()
                self.operation_bar.pack_forget()
                self.operation_time.set("")
        if active and self.operation_started is not None:
            elapsed = int(time.monotonic() - self.operation_started)
            self.operation_time.set(f"{elapsed // 60}:{elapsed % 60:02d}")
        self.root.after(45, self.poll)

    def cancel_current(self) -> None:
        self.cancel.set()
        self.viewer.stop.set()
        if self.viewer.workspace and self.viewer.workspace.win.winfo_exists():
            self.viewer.workspace.op.cancel.set()

    def close(self) -> None:
        if self.closing:
            return
        self.closing = True
        if self.expo and self.expo.window.winfo_exists():
            self.expo.close()
        self.cancel_current()
        self.status.set("Closing AIRLOCK-owned workers…")
        def shutdown() -> None:
            try:
                self.client.close()
            finally:
                self.messages.put(("closed", None))
        threading.Thread(target=shutdown, daemon=True).start()

    def start(self, restart: bool = False) -> None:
        if self.working():
            return
        def action() -> dict:
            if restart or self.client.process is None or self.client.process.poll() is not None:
                self.composer.opened = False
                self.client.start()
            return self.client.call("health", timeout=55, progress=self.update_progress, cancel=self.cancel)
        if restart:
            self.composer.invalidate()
            self.viewer.reset()
        self.run("Checking runtime", action, self.show_health)

    def show_health(self, answer: dict) -> None:
        self.health = answer
        if "browser" in answer:
            self.browser_checked = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        if answer.get("error"):
            self.overview_metrics["Runtime"].set("Unavailable")
            recovery = ("Close AIRLOCK and run the installer again to repair the private runtime."
                        if INSTALLED else "Run scripts/setup.ps1 and scripts/setup-xray.ps1 from this checkout "
                                          "and restart the desktop. See DESKTOP.md.")
            self.present("CONTROL", "Initialization failed. " + recovery)
            self.present("Overview", "Desktop runtime unavailable. Open CONTROL to review recovery options.")
        else:
            self.present("CONTROL", f"AIRLOCK {APP_VERSION}\n"
                         "Worker access isolation: controlled AppContainer role tests are recorded separately.\n"
                         "Resource containment: per-worker Job Object budgets; shared-section containment pending.\n"
                         "Package state: Windows may retain worker-created state.\n"
                         "Automatic detection: release gate failed. Selected removal applies to designated content.\n"
                         "Application qualification: see LIVE and the controlled-receiver reports.\n\n"
                         + json.dumps(answer, indent=2))
        self.show_live()
        if self.route.get() in ("Overview", "RADAR"):
            self.refresh()

    def show_live(self, *, activity: bool = True) -> None:
        stats = self.health.get("browser", {})
        lines = []
        connections = {"active": "active verified clipboard port", "recent": "recently observed, disconnected",
                       "unavailable": "connection unavailable"}
        for browser in self.live_cards:
            installed = "installed" if browser in stats.get("browsers", []) else "installation unobserved"
            registered = "native host registered" if browser in stats.get("registrations", []) else "registration unavailable"
            state = stats.get("connections", {}).get(browser)
            extension = "compatible extension observed" if state in ("active", "recent") else "extension unobserved"
            self.live_cards[browser].set({"active": "Active", "recent": "Stale", "unavailable": "Disconnected"}.get(
                state, "Unobserved"))
            lines.append(f"{browser}    {installed} · {registered} · {extension} · {connections.get(state, 'unobserved')}")
        lines.extend(("", "Last local check (UTC)  " + (self.browser_checked or "Unavailable"),
                      "Configured destination  " + (stats.get("origin") or "Unavailable"),
                      "Installed host version: " + stats.get("native_version", "unknown"),
                      "Connection is a snapshot. Open the extension popup to check the current browser and scanner.",
                      "", "Historical qualification covers controlled clipboard, submission and file receivers within their tested scopes.",
                      "See INTEGRATION_MATRIX.md and UPLOAD_RECEIVER_EVIDENCE.md for exact results and pending site qualification.",
                      "This window can close while the browser native hosts continue independently.",
                      "", "Review recorded browser events in RADAR using the paste, submit or upload operation filter."))
        text = "\n".join(lines)
        self.present("LIVE", text + self.live_history)
        if activity and self.route.get() == "LIVE" and self.ready and not self.working():
            def browser_events(answer: dict) -> None:
                if answer.get("error"):
                    self.live_history = "\n\nRecent browser activity unavailable."
                    self.show_live(activity=False)
                    return
                rows = answer["events"][:12]
                recent = "\n".join(f"{row['timestamp']} · {row['action']} · {row['origin']} · {row['enforcement']}"
                                   for row in rows)
                self.live_history = "\n\n" + (recent or "No browser activity recorded.")
                self.show_live(activity=False)
            self.run("Reading browser activity", lambda: self.client.call("activity", filters={"browser": "recent"}),
                     browser_events)

    def refresh_browser(self, *, activity: bool = True) -> None:
        if self.working() or not self.ready:
            return
        def show(answer: dict) -> None:
            self.health["browser"] = {} if answer.get("error") else answer
            self.browser_checked = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            self.show_live(activity=activity)
        self.run("Checking browser connection", lambda: self.client.call("browser", timeout=3), show)

    def poll_browser(self) -> None:
        if self.closing:
            return
        if self.route.get() == "LIVE":
            self.refresh_browser(activity=False)
        self.root.after(5000, self.poll_browser)

    def refresh(self) -> None:
        if self.working() or not self.ready:
            return
        name = self.route.get()
        filters = {key: value.get().strip() for key, value in self.filters.items() if value.get().strip()} if name == "RADAR" else {}
        def render(answer: dict) -> None:
            if answer.get("error"):
                if name == "RADAR":
                    self.radar_chart([])
                self.present(name, "Activity unavailable. Check filter formats and SQLite readiness.")
                return
            counts = answer["counts"]
            if name == "Overview":
                connections = self.health.get("browser", {}).get("connections", {})
                active_browsers = ", ".join(browser for browser, state in connections.items() if state == "active")
                link = active_browsers or "none observed at last check"
                self.overview_metrics["Runtime"].set("Ready" if self.file_ready and self.text_ready else "Degraded")
                self.overview_metrics["Browser link"].set(active_browsers or "Unobserved")
                self.overview_metrics["Inspections"].set(str(counts.get("inspect/complete", 0)))
                self.overview_metrics["Verified removals"].set(str(
                    counts.get("purify/verification_passed", 0) + counts.get("composer/verified", 0)))
                failures = [row for row in answer["events"] if row["enforcement"] in
                            ("failed", "error", "verification_failed", "handoff_failed", "partially_verified")]
                text = (f"Runtime and local activity · {answer['total']} retained stages\n"
                        f"Worker dependency inventory: {self.health.get('dependency_integrity', 'unavailable')}\n"
                        f"Engine positive control: {self.health.get('positive_control', 'unavailable')}\n"
                        f"File inspection probe: {self.health.get('file_pipeline', 'unavailable')}\n"
                        f"Clipboard port at last check: {link}. Open LIVE for current browser status.\n\n"
                        f"Inspection starts recorded: {counts.get('inspect/started', 0)}\n"
                        f"PURIFY selected removals verified: {counts.get('purify/verification_passed', 0)}\n"
                        f"PURIFY exports recorded: {counts.get('purify/output_exported', 0)}\n"
                        f"Manual sharing copies exported: {counts.get('desktop_share/manual_copy_exported', 0)}\n"
                        f"VAULT selected removals verified: {counts.get('composer/verified', 0)}\n"
                        f"Browser events currently recorded as blocked: {counts.get('paste/blocked', 0) + counts.get('submit/blocked', 0)}\n\n"
                        f"Failure stages in the latest {len(answer['events'])} rows: {len(failures)}\n\n"
                        "Product qualification · Production release blocked\n"
                        "Experimental detection can miss confidential values. Windows shared memory "
                        "and package-state isolation remain incomplete. Verified selected removals require human review.\n\n"
                        "Phase 9 detection benchmark  ·  80.49% precision  ·  33.67% recall  ·  34.26% full-span coverage\n"
                        "30.61% all-value coverage  ·  8.16% benign false-block rate\n"
                        "Phase 10 selected edits  ·  96 eligible  ·  128 correctly refused  ·  64 eligible outputs retained an undesignated value\n\n")
            else:
                self.radar_chart(answer["events"])
                text = f"{len(answer['events'])} matching rows shown · {answer['total']} rows retained\n\n"
            events = answer["events"] if name == "RADAR" else answer["events"][:8]
            for row in events:
                text += (f"{row['timestamp']}   {row['action']} / {row['enforcement']}   {row['latency_ms']} ms\n"
                         f"{row['origin']} · {row['category']} · {row['detector']} · {row['decision']} · "
                         f"{row['health']} · {row['verification'] or 'no verification recorded'}\n\n")
            self.present(name, text if events else text + "No matching activity. Local results appear here after operations.")
        self.run("Reading local activity", lambda: self.client.call("activity", filters=filters), render)

    def load_policy(self) -> None:
        if not self.ready or self.working():
            return
        def render(answer: dict) -> None:
            if answer.get("error"):
                self.policy_view = {}
                self.present("POLICY", "Effective policy unavailable.")
                return
            self.policy_view = answer
            self.limit.set(str(answer["retention"]))
            config = answer["config"]
            headings = (
                ("Detection categories and confidence", ("confidence", "presidio_min_score", "regions", "thresholds",
                                                          "severity", "identifiers")),
                ("Destination policies", ("destinations", "sanitize_origins")),
                ("User overrides and privacy", ("approved_warnings", "mask")),
                ("Incomplete-scan handling", ("timeout_ms",)),
            )
            lines = [f"Effective rules · {answer['source']}",
                     "Mandatory verification refuses incomplete candidate rescans.",
                     f"Shared activity retention · {answer['retention']:,} rows",
                     "Reducing retention removes older desktop and browser activity.",
                     "Configured browser destination · " + (answer["origin"] or "Unobserved")]
            shown = set()
            for heading, fields in headings:
                lines.extend(("", heading))
                lines.extend(f"  {field.replace('_', ' ')}  ·  {json.dumps(config[field], ensure_ascii=False)}"
                             for field in fields if field in config)
                shown.update(fields)
            for field in sorted(config.keys() - shown):
                lines.append(f"  {field.replace('_', ' ')}  ·  {json.dumps(config[field], ensure_ascii=False)}")
            self.present("POLICY", "\n".join(lines))
        self.run("Reading effective policy", lambda: self.client.call("policy"), render)

    def edit_policy(self) -> None:
        if not self.ready or self.working() or not self.policy_view:
            return
        window = tk.Toplevel(self.root)
        window.title("AIRLOCK | Edit effective policy")
        window.geometry("680x580")
        window.transient(self.root)
        window.grab_set()
        ttk.Label(window, text="Edit local policy JSON. Browser protection still uses its existing site grants.",
                  wraplength=630, padding=12).pack(anchor="w")
        area = tk.Text(window, wrap="none", padx=12, pady=10, font=("Consolas", 11))
        area.pack(fill="both", expand=True, padx=12)
        area.insert("1.0", json.dumps(self.policy_view["config"], indent=2))
        message = tk.StringVar()
        ttk.Label(window, textvariable=message, style="Warn.TLabel").pack(anchor="w", padx=12)
        def apply() -> None:
            text = area.get("1.0", "end-1c")
            try:
                if len(text.encode()) > 65536:
                    raise ValueError
                config = json.loads(text, object_pairs_hook=unique)
                if type(config) is not dict:
                    raise ValueError
            except (ValueError, RecursionError, PipeError):
                message.set("Enter a valid JSON object of at most 64 KiB.")
                return
            if self.save_policy(config, parent=window):
                window.destroy()
        ttk.Button(window, text="Review and apply…", command=apply).pack(side="left", padx=12, pady=8)
        ttk.Button(window, text="Cancel", command=window.destroy).pack(side="right", padx=12, pady=8)
        window.bind("<Escape>", lambda _: window.destroy())
        self.design.recolor(window)
        area.focus_set()

    def save_policy(self, config: dict | None, *, parent=None) -> bool:
        if not self.ready or self.working() or not self.policy_view:
            return False
        action = "Replace local rules with the shipped defaults?" if config is None else "Apply these local rule changes?"
        prompt = (action + " Changes can reduce protection, invalidate pending reviews and require a browser host "
                  "restart. Mandatory verification remains in effect.")
        if not messagebox.askyesno("Confirm local policy change", prompt, default="no", parent=parent or self.root):
            return False
        revision = self.policy_view["revision"]
        def saved(answer: dict) -> None:
            if answer.get("status"):
                self.composer.invalidate()
                self.viewer.reset()
                if answer["status"] == "updated_activity_unavailable":
                    self.policy_view = {}
                    self.present("POLICY", "Policy changed. Activity receipt unavailable. Refresh the effective policy.")
                else:
                    self.load_policy()
        self.run("Updating local security policy", lambda: self.client.call(
            "policy_update", revision=revision, config=config, confirmed=True, cancel=self.cancel), saved)
        return True

    def retain(self) -> None:
        if not self.ready or self.working():
            return
        limit = int(self.limit.get())
        if messagebox.askyesno("Change shared retention", f"Keep at most {limit} activity rows? Older rows above the limit will be deleted.",
                               default="no", parent=self.root):
            self.run("Applying retention", lambda: self.client.call("retention", limit=limit, confirmed=True),
                     lambda answer: self.load_policy() if "retention" in answer else None)

    def lab(self) -> None:
        if self.ready and not self.working():
            self.run("Running synthetic controls", lambda: self.client.call(
                "lab", timeout=55, progress=self.update_progress, cancel=self.cancel),
                lambda answer: self.present("LAB", "Synthetic local results\n\n" + json.dumps(answer, indent=2)))

    def diagnostics(self) -> None:
        if not self.ready or self.working():
            return
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json", initialfile="AIRLOCK diagnostics.json")
        if path:
            self.run("Exporting diagnostics", lambda: self.client.call(
                "diagnostics", path=path, cancel=self.cancel), lambda _: None)


def main() -> None:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    if sys.argv[1:] not in ([], ["--expo"]):
        raise SystemExit(2)
    mutex = kernel.CreateMutexW(None, False, "Local\\AIRLOCK.LAUNCHPAD.TK" if INSTALLED else "Local\\AIRLOCK.CONTROL.0.11")
    if not mutex:
        raise SystemExit(2)
    try:
        if ctypes.get_last_error() == 183:
            return
        root = TkinterDnD.Tk()
        desktop = Desktop(root)
        if sys.argv[1:] == ["--expo"]:
            root.after_idle(desktop.open_expo)
        root.mainloop()
    finally:
        kernel.CloseHandle(mutex)


if __name__ == "__main__":
    main()
