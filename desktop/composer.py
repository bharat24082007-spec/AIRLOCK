"""Windows Secure Composer. Draft and review state are process-local."""
from hashlib import sha256
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from prism import ActionRow


def output_id(text: str) -> str:
    return sha256(text.encode()).hexdigest()


class Composer:
    def __init__(self, frame: ttk.Frame, shell) -> None:
        self.frame, self.shell = frame, shell
        self.opened = False
        self.targets: list[str] = []
        self.ranges: list[tuple[int, int]] = []
        self.review: dict = {}
        self.selection = None
        self.generation = 0
        self.state = ""
        self.message = tk.StringVar(value="Drafts and selections stay in memory.")
        self.stats = tk.StringVar(value="0 words · 0 characters · 0 UTF-8 bytes")
        self.target = tk.StringVar()
        self.target.trace_add("write", lambda *_: self.invalidate())
        ttk.Label(frame, text="Local draft   ·   Verify selected removals before a one-use handoff",
                  style="Muted.TLabel").pack(anchor="w")
        ttk.Label(frame, textvariable=self.stats, style="Accent.TLabel").pack(anchor="w", pady=(3, 0))
        editors = ttk.Panedwindow(frame, orient="horizontal")
        self.draft = self.editor(editors, "Local draft")
        self.candidate = self.editor(editors, "Candidate preview", readonly=True)
        self.draft.bind("<<Modified>>", self.changed)
        self.draft.bind("<Control-v>", self.paste)
        controls = ttk.Frame(frame)
        controls.pack(side="bottom", fill="x")
        self.actions(controls, (
            ("Paste locally", self.paste), ("Scan draft", self.scan), ("Add highlighted range", self.add_range),
            ("Clear ranges", self.clear_ranges), ("Clear draft", self.clear),
        ))
        target_row = ttk.Frame(controls)
        target_row.pack(fill="x", pady=(6, 0))
        ttk.Label(target_row, text="Exact confidential value").pack(side="left", padx=(0, 6))
        self.target_entry = ttk.Entry(target_row, textvariable=self.target, show="●")
        self.target_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(target_row, text="Designate", command=self.designate).pack(side="left", padx=4)
        ttk.Button(target_row, text="Select exact matches", command=self.matches).pack(side="left", padx=4)
        ttk.Button(target_row, text="Clear values", command=self.clear_targets).pack(side="left")
        self.review_buttons = self.actions(controls, (
            ("Build preview", self.preview), ("Verify selected removals", self.verify), ("Approve once", self.approve),
            ("Copy", lambda: self.handoff("copy")), ("Save text…", lambda: self.handoff("save")),
            ("Export receipt…", lambda: self.handoff("receipt")),
        ))
        detail = ttk.Frame(controls)
        detail.pack(fill="x", pady=(7, 3))
        self.details = tk.Text(detail, height=4, wrap="word", state="disabled", padx=8, pady=5,
                               font=("Segoe UI", 10), takefocus=True)
        scrollbar = ttk.Scrollbar(detail, command=self.details.yview)
        scrollbar.pack(side="right", fill="y")
        self.details.configure(yscrollcommand=scrollbar.set)
        self.details.pack(fill="x", expand=True)
        ttk.Label(controls, textvariable=self.message, wraplength=665, style="Muted.TLabel").pack(anchor="w")
        editors.pack(fill="both", expand=True, pady=(7, 8))
        self.describe("Designate exact values or select draft ranges. Detector findings may be incomplete.")
        self.update_review_buttons()

    @staticmethod
    def editor(parent, label: str, readonly: bool = False) -> tk.Text:
        column = ttk.LabelFrame(parent, text=label)
        parent.add(column, weight=1)
        area = tk.Text(column, height=9, width=24, wrap="word", padx=8, pady=7,
                       font=("Segoe UI", 11), exportselection=False)
        bar = ttk.Scrollbar(column, command=area.yview)
        bar.pack(side="right", fill="y")
        area.configure(yscrollcommand=bar.set, state="disabled" if readonly else "normal")
        area.pack(fill="both", expand=True)
        return area

    @staticmethod
    def actions(parent, actions) -> dict:
        row = ActionRow(parent, actions)
        row.pack(fill="x", pady=(5, 0))
        return row.buttons

    def update_review_buttons(self) -> None:
        for name, state in (("Verify selected removals", "candidate"), ("Approve once", "verified"),
                            ("Copy", "approved"), ("Save text…", "approved"), ("Export receipt…", "approved")):
            self.review_buttons[name].configure(state="normal" if self.state == state else "disabled")

    @staticmethod
    def write(area: tk.Text, value: str) -> None:
        area.configure(state="normal")
        area.delete("1.0", "end")
        area.insert("1.0", value)
        area.configure(state="disabled")

    def snapshot(self) -> tuple[str, tuple, tuple]:
        return self.draft.get("1.0", "end-1c"), tuple(self.targets), tuple(sorted(self.ranges))

    def invalidate(self) -> None:
        self.generation += 1
        self.review = {}
        self.state = ""
        self.selection = None
        self.write(self.candidate, "")
        self.update_review_buttons()

    def changed(self, _event=None) -> None:
        if self.draft.edit_modified():
            self.draft.edit_modified(False)
            self.invalidate()
            self.ranges.clear()
            self.describe()

    def describe(self, text: str = "") -> None:
        draft = self.draft.get("1.0", "end-1c")
        self.stats.set(f"{len(draft.split()):,} words · {len(draft):,} characters · {len(draft.encode()):,} UTF-8 bytes")
        self.draft.tag_remove("selected_removal", "1.0", "end")
        self.draft.tag_configure("selected_removal", underline=True)
        previous = 0
        index = "1.0"
        for start, stop in sorted(self.ranges):
            # Tcl/Tk indices may count supplementary characters differently from Python.
            # Count the selected prefix in the active interpreter before applying the decoration.
            if start < previous:
                previous, index = 0, "1.0"
            a = self.draft.tk.call("string", "length", draft[previous:start])
            b = self.draft.tk.call("string", "length", draft[start:stop])
            index = self.draft.index(f"{index}+{a}indices")
            self.draft.tag_add("selected_removal", index, f"{index}+{b}indices")
            previous = start
        self.write(self.details, f"{len(self.targets)} designated values (masked) · {len(self.ranges)} selected ranges\n"
                   + ("Selected offsets: " + ", ".join(f"{a}–{b}" for a, b in sorted(self.ranges)) if self.ranges else "")
                   + ("\n" + text if text else ""))

    def paste(self, _event=None) -> str:
        if not self.shell.working():
            try:
                text = self.frame.clipboard_get()
                if len(text.encode()) > 16_384:
                    raise ValueError
                if self.draft.tag_ranges("sel"):
                    self.draft.delete("sel.first", "sel.last")
                self.draft.insert("insert", text)
            except (tk.TclError, ValueError):
                self.message.set("Clipboard text unavailable or exceeds the draft limit.")
        return "break"

    def designate(self) -> None:
        value = self.target.get()
        if not self.shell.working() and value and len(value.encode()) <= 512 and len(self.targets) < 24:
            if value not in self.targets:
                self.targets.append(value)
            self.target.set("")
            self.clear_ranges()
        elif value:
            self.message.set("A value must be at most 512 UTF-8 bytes. Up to 24 values can be designated.")

    def add_range(self) -> None:
        if self.shell.working() or not self.draft.tag_ranges("sel"):
            return
        a, b = (len(self.draft.get("1.0", ix)) for ix in ("sel.first", "sel.last"))
        if (a, b) not in self.ranges:
            self.invalidate()
            self.ranges.append((a, b))
            self.describe()

    def clear_ranges(self) -> None:
        if not self.shell.working():
            self.invalidate()
            self.ranges.clear()
            self.describe()

    def clear_targets(self) -> None:
        if not self.shell.working():
            self.targets.clear()
            self.target.set("")
            self.clear_ranges()

    def clear(self) -> None:
        if self.shell.working():
            return
        self.draft.delete("1.0", "end")
        self.clear_targets()
        if self.opened and self.shell.ready:
            self.send({"op": "clear"}, lambda _: self.message.set("Draft cleared."))

    def send(self, command: dict, finish) -> None:
        def execute() -> dict:
            if not self.opened:
                answer = self.shell.client.call("vault", command={"op": "open"})
                if answer.get("status") != "opened":
                    return answer
                self.opened = True
            return self.shell.client.call("vault", command=command, timeout=26, cancel=self.shell.cancel)
        self.perform("Secure Composer", execute, finish)

    def perform(self, label: str, execute, finish) -> None:
        if self.shell.working() or not self.shell.text_ready:
            self.message.set("Secure Composer is unavailable. Check detector and activity readiness in CONTROL.")
            return
        self.draft.configure(state="disabled")
        self.target_entry.configure(state="disabled")
        def done(response: dict) -> None:
            self.draft.configure(state="normal")
            self.target_entry.configure(state="normal")
            if response.get("error"):
                self.invalidate()
                self.message.set(response["error"].replace("_", " ").capitalize())
            else:
                finish(response)
            self.update_review_buttons()
        self.shell.run(label, execute, done)

    def scan(self) -> None:
        if self.shell.working():
            return
        self.invalidate()
        self.send({"op": "scan", "text": self.snapshot()[0]}, self.show_findings)

    def show_findings(self, response: dict) -> None:
        findings = response.get("findings", [])
        self.message.set(response.get("status", "unavailable").replace("_", " ").capitalize())
        self.describe("\n".join(f"{f['category']} · offsets {f['start']}–{f['end']} · "
                                + ", ".join(f["sources"]) for f in findings)
                      or "No findings returned. Check scan status. Detection can miss sensitive values.")

    def matches(self) -> None:
        if self.shell.working():
            return
        self.invalidate()
        text, targets, _ = self.snapshot()
        def selected(response: dict) -> None:
            if response.get("status") == "ok":
                self.ranges = sorted(set((a, b) for a, b, _ in response["matches"]) | set(self.ranges))
            self.message.set(response.get("status", "unavailable").replace("_", " ").capitalize())
            self.describe()
        self.send({"op": "matches", "text": text, "targets": list(targets)}, selected)

    def preview(self) -> None:
        if self.shell.working():
            return
        self.invalidate()
        bound = self.snapshot()
        text, targets, spans = bound
        def reviewed(response: dict) -> None:
            if response.get("status") == "candidate" and bound == self.snapshot():
                self.selection = bound
                self.review = response
                self.state = "candidate"
                self.write(self.candidate, response["candidate"])
            self.message.set(response.get("status", "unavailable").replace("_", " ").capitalize())
        self.send({"op": "preview", "text": text, "targets": list(targets),
                   "ranges": [list(span) for span in spans]}, reviewed)

    def identity(self, state: str) -> dict | None:
        if self.shell.working() or self.state != state or self.selection != self.snapshot():
            self.message.set("A current " + state + " review is required.")
            return None
        if output_id(self.candidate.get("1.0", "end-1c")) != self.review["output"]:
            self.invalidate()
            self.message.set("The preview changed. Build a new candidate.")
            return None
        return {key: self.review[key] for key in ("review", "output")}

    def verify(self) -> None:
        identity = self.identity("candidate")
        if identity is None:
            return
        def verified(response: dict) -> None:
            self.show_findings(response)
            if response.get("status") == "verified":
                self.state = "verified"
                self.message.set("Selected removals verified. Review remaining findings and the entire candidate.")
            else:
                self.invalidate()
        self.send({"op": "verify", **identity}, verified)

    def approve(self) -> None:
        identity = self.identity("verified")
        if identity is None or not messagebox.askyesno(
            "Approve one local handoff",
            "I reviewed the candidate and remaining findings. Verification covers selected removals only. Approve one copy, save or receipt?",
            parent=self.frame, default="no",
        ):
            return
        def approved(response: dict) -> None:
            if response.get("status") == "approved":
                self.state = "approved"
                self.message.set("Approved for one local handoff.")
            else:
                self.invalidate()
                self.message.set("Approval refused.")
        self.send({"op": "approve", "acknowledge": True, **identity}, approved)

    def handoff(self, method: str) -> None:
        identity = self.identity("approved")
        if identity is None:
            return
        path = None
        if method != "copy":
            extension = ".txt" if method == "save" else ".json"
            path = filedialog.asksaveasfilename(parent=self.frame, defaultextension=extension,
                                               initialfile="Reviewed" + extension)
            if not path or self.identity("approved") != identity:
                return
        bound = self.selection
        generation = self.generation
        self.state = ""
        self.update_review_buttons()
        def handed(response: dict) -> None:
            status = response.get("status", "unavailable")
            if method == "copy" and status == "authorized":
                success = False
                try:
                    text = response["text"]
                    if (not self.shell.cancel.is_set() and generation == self.generation
                            and bound == self.snapshot() and identity["output"] == output_id(text)):
                        self.frame.clipboard_clear()
                        self.frame.clipboard_append(text)
                        success = True
                except (KeyError, tk.TclError, ValueError):
                    pass
                self.invalidate()
                label = "Reviewed text copied" if success else "Clipboard handoff failed"
                def recorded(receipt: dict) -> None:
                    suffix = "." if receipt.get("status") == "ok" else ". Activity receipt unavailable."
                    self.message.set(label + suffix)
                self.send({"op": "result", "method": "copy", "success": success}, recorded)
            else:
                self.invalidate()
                self.message.set(status.replace("_", " ").capitalize())
        self.perform("Local handoff", lambda: self.shell.client.call(
            "vault_handoff", timeout=18, cancel=self.shell.cancel, method=method, path=path, **identity), handed)
