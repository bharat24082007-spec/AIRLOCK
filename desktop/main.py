"""AIRLOCK CONTROL native Windows shell."""
import ctypes
import json
from pathlib import Path
from queue import Empty, Queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "xray")]
from client import Client
from composer import Composer
from files import Files, Review
from protocol import APP_VERSION, PipeError, unique
from app import Viewer
from tkinterdnd2 import TkinterDnD

INK = "#102624"
PAPER = "#f1f6f5"
GREEN = "#08675e"
WORKSPACES = ("Overview", "LIVE", "X-RAY", "PURIFY", "VAULT", "GATEKEEPER", "RADAR", "POLICY", "LAB", "CONTROL")
HEADINGS = {
    "Overview": "Local runtime and recent activity",
    "LIVE": "Browser protection",
    "X-RAY": "Inspect local files",
    "PURIFY": "Remove selected content",
    "VAULT": "Secure Composer",
    "GATEKEEPER": "Prepare files for manual sharing",
    "RADAR": "Local activity",
    "POLICY": "Effective configuration",
    "LAB": "Research qualification",
    "CONTROL": "Runtime diagnostics",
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
        root.title("AIRLOCK | CONTROL")
        root.geometry("1200x790")
        root.minsize(1040, 695)
        root.configure(background=PAPER)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.report_callback_exception = self.callback_failed

        rail = tk.Frame(root, background=INK, width=176)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        tk.Label(rail, text="AIRLOCK", background=INK, foreground="white",
                 font=("Segoe UI Semibold", 21)).pack(anchor="w", padx=18, pady=(23, 0))
        tk.Label(rail, text=APP_VERSION, background=INK, foreground="#aacac2",
                 font=("Segoe UI", 10)).pack(anchor="w", padx=19, pady=(0, 21))
        for name in WORKSPACES:
            button = ttk.Button(rail, text=name, style="Nav.TButton", command=lambda target=name: self.show(target))
            button.pack(fill="x", padx=12, pady=2)
            self.links[name] = button

        content = ttk.Frame(root, padding=(24, 17, 24, 12))
        content.pack(side="left", fill="both", expand=True)
        ttk.Label(content, textvariable=self.route, font=("Segoe UI Semibold", 10),
                  foreground=GREEN).pack(anchor="w")
        ttk.Label(content, textvariable=self.heading, font=("Segoe UI Semibold", 24)).pack(anchor="w", pady=(2, 8))
        ttk.Separator(content).pack(fill="x", pady=(0, 6))
        footer = ttk.Frame(content)
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(footer, text="Cancel operation", command=self.cancel_current, style="Shell.TButton").pack(side="right")
        ttk.Label(footer, textvariable=self.status).pack(side="left")
        ttk.Label(content, textvariable=self.notice, foreground="#854018").pack(side="bottom", anchor="w")
        self.viewport = ttk.Frame(content)
        self.viewport.pack(fill="both", expand=True)
        for name in WORKSPACES:
            if name not in ("PURIFY", "GATEKEEPER"):
                self.pages[name] = ttk.Frame(self.viewport)
        self.pages["PURIFY"] = self.pages["GATEKEEPER"] = self.pages["X-RAY"]

        self.file_note = tk.StringVar()
        ttk.Label(self.pages["X-RAY"], textvariable=self.file_note, wraplength=790).pack(anchor="w")
        self.viewer = Viewer(root, parent=self.pages["X-RAY"], inspector=Files(self.client),
                             operation_factory=lambda report, sharing, progress: Review(self.client, report, sharing, progress),
                             activity=lambda: self.show("RADAR"), available=lambda: self.file_ready and not self.busy)
        self.styles()
        self.composer = Composer(self.pages["VAULT"], self)
        self.make_panels()
        root.bind("<Alt-Left>", lambda _: self.switch(-1))
        root.bind("<Alt-Right>", lambda _: self.switch(1))
        root.after(45, self.poll)
        root.after(5000, self.poll_browser)
        self.show("Overview")
        root.after(25, self.start)

    @staticmethod
    def styles() -> None:
        style = ttk.Style()
        style.configure("Nav.TButton", background="#183934", foreground="white", anchor="w",
                        padding=(13, 9), font=("Segoe UI Semibold", 11), borderwidth=1)
        style.map("Nav.TButton", background=[("pressed", "#237c6f"), ("focus", "#23574e"), ("active", "#205148")],
                  bordercolor=[("focus", "#d7fff2")])
        style.configure("Current.Nav.TButton", background="#287468")
        style.configure("Shell.TButton", padding=(12, 6))
        style.map("TButton", bordercolor=[("focus", "#164f48")])

    def make_panels(self) -> None:
        self.buttons("Overview", (
            ("Inspect file…", lambda: self.file_action("X-RAY")), ("Sanitize file…", lambda: self.file_action("PURIFY")),
            ("Secure Composer", lambda: self.show("VAULT")), ("Prepare sharing…", lambda: self.file_action("GATEKEEPER")),
            ("Review activity", lambda: self.show("RADAR")), ("Health", self.start),
        ))
        self.buttons("LIVE", (("Refresh browser connection", self.refresh_browser),))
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
                box.grid(row=2, column=0, columnspan=4, sticky="nsew")
                parent.rowconfigure(2, weight=1)
            else:
                box.pack(fill="both", expand=True)
            area = tk.Text(box, wrap="word", font=("Segoe UI", 11), padx=17, pady=13, height=7,
                           state="disabled", relief="flat", foreground=INK, background="white", takefocus=True)
            scroll = ttk.Scrollbar(box, command=area.yview)
            scroll.pack(side="right", fill="y")
            area.configure(yscrollcommand=scroll.set)
            area.pack(fill="both", expand=True)
            self.views[name] = area
        self.qualification("LAB")
        self.present("Overview", "Starting local runtime. Activity appears after the controller connects.")

    def buttons(self, name: str, actions) -> None:
        row = ttk.Frame(self.pages[name])
        row.pack(fill="x", pady=(5, 0))
        for label, command in actions:
            ttk.Button(row, text=label, command=command, style="Shell.TButton").pack(side="left", padx=(0, 5))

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
            self.viewer.purify.configure(text="Review sharing copy…" if self.viewer.sharing else "PURIFY selected…")
            self.file_note.set({
                "X-RAY": "Choose files or drop them here for isolated inspection.",
                "PURIFY": "Select an inspection and review a supported transformation before exporting.",
                "GATEKEEPER": "Inspect a file, verify selected removals and review the exact digest before manual export.",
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
        Composer.write(self.views[name], text)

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
            self.messages.put(("result", (done, response)))
        threading.Thread(target=execute, daemon=True).start()

    def update_progress(self, percent: int, stage: str) -> None:
        self.messages.put(("progress", (percent, stage)))

    def poll(self) -> None:
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == "closed":
                    self.root.destroy()
                    return
                if kind == "progress":
                    self.status.set(f"{value[1].replace('_', ' ')}  ·  {value[0]}%")
                    continue
                self.busy = False
                done, answer = value
                self.ready = self.client.process is not None and self.client.process.poll() is None
                if "error" in answer:
                    self.notice.set(answer["error"].replace("_", " ").capitalize()
                                    + ". See CONTROL for recovery.")
                elif self.notifications.get():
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
                self.status.set("X-Ray inspection in progress")
            elif self.status.get() == "X-Ray inspection in progress":
                self.status.set(self.readiness())
            self.viewer.choose.configure(state="normal" if self.file_ready and not self.viewer.active else "disabled")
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
        if answer.get("error"):
            self.present("CONTROL", "Initialization failed. Run scripts/setup.ps1 and scripts/setup-xray.ps1 "
                         "from this checkout, close the old desktop session, then retry. See DESKTOP.md.")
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
        for browser in ("Chrome", "Edge", "Chromium"):
            installed = "installed" if browser in stats.get("browsers", []) else "installation unobserved"
            registered = "native host registered" if browser in stats.get("registrations", []) else "registration unavailable"
            state = stats.get("connections", {}).get(browser)
            extension = "compatible extension observed" if state in ("active", "recent") else "extension unobserved"
            lines.append(f"{browser}    {installed} · {registered} · {extension} · {connections.get(state, 'unobserved')}")
        lines.extend(("", "Configured origin: " + (stats.get("origin") or "unavailable"),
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
                self.present(name, "Activity unavailable. Check filter formats and SQLite readiness.")
                return
            counts = answer["counts"]
            if name == "Overview":
                connections = self.health.get("browser", {}).get("connections", {})
                active_browsers = ", ".join(browser for browser, state in connections.items() if state == "active")
                link = active_browsers or "none observed at last check"
                text = (f"{self.readiness()} · {answer['total']} retained activity events\n"
                        f"Worker dependency inventory: {self.health.get('dependency_integrity', 'unavailable')}\n"
                        f"Engine positive control: {self.health.get('positive_control', 'unavailable')}\n"
                        f"File inspection probe: {self.health.get('file_pipeline', 'unavailable')}\n"
                        f"Clipboard port at last check: {link}. Open LIVE for current browser status.\n\n"
                        f"Completed inspections: {counts.get('inspect/complete', 0)}\n"
                        f"Inspections with only a start event: {counts.get('inspect/started', 0)}\n"
                        f"PURIFY selected removals verified: {counts.get('purify/verification_passed', 0)}\n"
                        f"PURIFY exports recorded: {counts.get('purify/output_exported', 0)}\n"
                        f"Manual sharing copies exported: {counts.get('desktop_share/manual_copy_exported', 0)}\n"
                        f"VAULT selected removals verified: {counts.get('composer/verified', 0)}\n"
                        f"Browser events currently recorded as blocked: {counts.get('paste/blocked', 0) + counts.get('submit/blocked', 0)}\n\n"
                        "Release blocked. Experimental detection can miss confidential values. Windows shared memory "
                        "and package-state isolation remain incomplete. Verified selected removals require human review.\n\n"
                        "Phase 9 detection benchmark  ·  80.49% precision  ·  33.67% recall  ·  34.26% full-span coverage\n"
                        "30.61% all-value coverage  ·  8.16% benign false-block rate\n"
                        "Phase 10 selected edits  ·  96 eligible  ·  128 correctly refused  ·  64 eligible outputs retained an undesignated value\n\n")
            else:
                text = f"{len(answer['events'])} matching rows shown · {answer['total']} rows retained\n\n"
            events = answer["events"] if name == "RADAR" else answer["events"][:8]
            for row in events:
                text += (f"{row['timestamp']}   {row['action']} / {row['enforcement']}   {row['latency_ms']} ms\n"
                         f"{row['origin']} · {row['category']} · {row['detector']} · {row['decision']} · "
                         f"{row['health']} · {row['verification'] or 'no verification recorded'}\n\n")
            self.present(name, text if events else text + "No matching activity.")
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
            self.present("POLICY", "Shared SQLite retention applies to desktop and browser activity. Shortening it "
                         "deletes older rows. Detection policy is read from " + answer["source"]
                         + ". Incomplete candidate rescans cannot authorize protected handoff.\n\n"
                         + "Configured browser origin: " + (answer["origin"] or "unavailable") + "\n\n"
                         + json.dumps(answer["config"], indent=2))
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
        ttk.Label(window, textvariable=message, foreground="#854018").pack(anchor="w", padx=12)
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
    mutex = kernel.CreateMutexW(None, False, "Local\\AIRLOCK.CONTROL.0.11")
    if not mutex:
        raise SystemExit(2)
    try:
        if ctypes.get_last_error() == 183:
            return
        root = TkinterDnD.Tk()
        Desktop(root)
        root.mainloop()
    finally:
        kernel.CloseHandle(mutex)


if __name__ == "__main__":
    main()
