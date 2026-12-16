"""PRISM presentation tokens and keyboard-operated shell dialogs."""
from dataclasses import dataclass
import tkinter as tk
from tkinter import font, ttk

from PIL import Image, ImageDraw, ImageTk


@dataclass(frozen=True)
class Palette:
    background: str
    rail: str
    surface: str
    raised: str
    border: str
    text: str
    muted: str
    accent: str
    on_accent: str
    warning: str
    danger: str


THEMES = {
    "Dark": Palette("#0B1118", "#101B25", "#16232F", "#233647", "#4C6579", "#EDF4F8",
                    "#A7B5C3", "#46D7B3", "#0B211C", "#E5B96A", "#FF8998"),
    "Light": Palette("#EDF3F5", "#E3ECF0", "#FFFFFF", "#D5E6EB", "#667C8E", "#132635",
                     "#455C70", "#066452", "#FFFFFF", "#794400", "#A1203B"),
    "High contrast": Palette("#000000", "#000000", "#080808", "#232323", "#CCCCCC", "#FFFFFF",
                             "#F2F2F2", "#6EFFD0", "#000000", "#FFDF70", "#FFA6B1"),
}

ICONS = {
    "Overview": "◈", "LIVE": "◉", "X-RAY": "⊞", "PURIFY": "◇", "VAULT": "▣",
    "GATEKEEPER": "⇥", "RADAR": "◌", "POLICY": "≡", "LAB": "△", "CONTROL": "⊡",
}


def emblem(size: int) -> Image.Image:
    """Original transit aperture, drawn at a fixed master size."""
    mark = Image.new("RGBA", (128, 128))
    draw = ImageDraw.Draw(mark)
    draw.rounded_rectangle((0, 0, 127, 127), radius=25, fill="#142938")
    draw.line(((64, 19), (102, 40), (102, 86), (64, 109), (26, 86), (26, 40), (64, 19)),
              fill="#46D7B3", width=8, joint="curve")
    draw.line(((46, 82), (64, 44), (82, 82)), fill="#EDF4F8", width=8, joint="curve")
    draw.line(((53, 70), (75, 70)), fill="#EDF4F8", width=6)
    return mark.resize((size, size), Image.Resampling.LANCZOS)


class Design:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.fonts = {}
        for name, size, family in (
            ("Body", 10, "Segoe UI"), ("Small", 9, "Segoe UI"), ("Action", 10, "Segoe UI Semibold"),
            ("Section", 12, "Segoe UI Semibold"), ("Title", 26, "Segoe UI Semibold"),
            ("Brand", 18, "Segoe UI Semibold"), ("Metric", 18, "Segoe UI Semibold"),
            ("Expo", 32, "Segoe UI Semibold"), ("ExpoBody", 14, "Segoe UI"),
        ):
            self.fonts[name] = (font.Font(root=root, family=family, size=size), size)
        self.mark = ImageTk.PhotoImage(emblem(32), master=root)
        self.icon = ImageTk.PhotoImage(emblem(64), master=root)
        root.iconphoto(True, self.icon, self.mark)
        self.palette = THEMES["Dark"]
        self.apply("Dark", False)

    def type(self, role: str) -> font.Font:
        return self.fonts[role][0]

    def apply(self, name: str, large: bool) -> None:
        p = self.palette = THEMES[name]
        for face, size in self.fonts.values():
            face.configure(size=size + (2 if large else 0))
        s = self.style
        s.configure(".", font=self.type("Body"), background=p.background, foreground=p.text,
                    bordercolor=p.border, lightcolor=p.background, darkcolor=p.background,
                    troughcolor=p.rail, focuscolor=p.accent, selectbackground=p.raised, selectforeground=p.text)
        s.configure("Rail.TFrame", background=p.rail)
        s.configure("Card.TFrame", background=p.surface)
        for key, role, foreground, background in (
            ("Title", "Title", p.text, p.background), ("Section", "Section", p.text, p.background),
            ("Muted", "Body", p.muted, p.background), ("Accent", "Action", p.accent, p.background),
            ("Warn", "Body", p.warning, p.background), ("Rail", "Small", p.muted, p.rail),
            ("Brand", "Brand", p.text, p.rail), ("Card", "Body", p.muted, p.surface),
            ("Metric", "Metric", p.text, p.surface), ("Expo", "Expo", p.text, p.background),
            ("ExpoBody", "ExpoBody", p.text, p.background), ("CardAccent", "Action", p.accent, p.surface),
        ):
            s.configure(f"{key}.TLabel", font=self.type(role), foreground=foreground, background=background)
        s.configure("TButton", font=self.type("Action"), padding=(10, 6), background=p.surface, borderwidth=1,
                    lightcolor=p.surface, darkcolor=p.surface)
        s.map("TButton", background=[("pressed", p.rail), ("active", p.raised)],
              bordercolor=[("focus", p.accent), ("active", p.muted)], foreground=[("disabled", p.muted)])
        s.configure("Start.TButton", background=p.accent, foreground=p.on_accent)
        s.map("Start.TButton", background=[("disabled", p.surface), ("active", p.accent)],
              foreground=[("disabled", p.muted)], bordercolor=[("focus", p.text)])
        s.configure("Nav.TButton", anchor="w", padding=(10, 4), background=p.rail,
                    bordercolor=p.rail, lightcolor=p.rail, darkcolor=p.rail)
        s.configure("Current.Nav.TButton", background=p.raised, foreground=p.accent, bordercolor=p.border)
        s.configure("TEntry", fieldbackground=p.surface, insertcolor=p.text, padding=4)
        s.configure("TCombobox", fieldbackground=p.surface, arrowcolor=p.text, padding=4)
        s.map("TCombobox", fieldbackground=[("readonly", p.surface)], foreground=[("readonly", p.text)])
        s.configure("Treeview", fieldbackground=p.surface, background=p.surface, foreground=p.text,
                    rowheight=self.type("Body").metrics("linespace") + 10)
        s.map("Treeview", background=[("selected", p.raised)], foreground=[("selected", p.accent)])
        s.configure("Treeview.Heading", font=self.type("Action"), background=p.rail, padding=(6, 5))
        s.map("Treeview.Heading", background=[("active", p.raised)])
        s.configure("TNotebook.Tab", background=p.rail, padding=(8, 5))
        s.map("TNotebook.Tab", background=[("selected", p.surface)], foreground=[("selected", p.accent)])
        s.configure("TProgressbar", background=p.accent, troughcolor=p.raised, borderwidth=0)
        s.configure("TCheckbutton", indicatorbackground=p.surface)
        s.map("TCheckbutton", indicatorcolor=[("selected", p.accent)], background=[("active", p.raised)])
        s.configure("TScrollbar", background=p.raised, arrowcolor=p.text, troughcolor=p.rail)
        s.map("TScrollbar", background=[("active", p.border)])
        self.root.option_add("*TCombobox*Listbox.background", p.surface)
        self.root.option_add("*TCombobox*Listbox.foreground", p.text)
        self.recolor(self.root)

    def recolor(self, widget: tk.Misc) -> None:
        p = self.palette
        if isinstance(widget, (tk.Tk, tk.Toplevel)):
            widget.configure(background=p.background)
        elif isinstance(widget, (tk.Text, tk.Listbox)):
            widget.configure(background=p.surface, foreground=p.text, selectbackground=p.raised,
                             selectforeground=p.text, highlightcolor=p.accent, highlightbackground=p.border,
                             highlightthickness=1, font=self.type("Body"))
            if isinstance(widget, tk.Text):
                widget.configure(insertbackground=p.text)
                for tag in ("title", "small", "section"):
                    if tag in widget.tag_names():
                        widget.tag_configure(tag, foreground=p.muted if tag == "small" else p.accent)
        elif isinstance(widget, tk.Canvas):
            widget.configure(background=p.rail, highlightbackground=p.border, highlightcolor=p.accent)
        elif isinstance(widget, ActionRow):
            widget.after_idle(widget.layout)
        for child in widget.winfo_children():
            self.recolor(child)


class Dialog:
    def __init__(self, root: tk.Tk, title: str) -> None:
        self.root = root
        self.previous = root.focus_get()
        self.window = window = tk.Toplevel(root)
        window.title(title)
        window.transient(root)
        window.protocol("WM_DELETE_WINDOW", self.close)
        window.bind("<Escape>", self.close)
        window.grab_set()

    def center(self) -> None:
        self.window.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - self.window.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - self.window.winfo_height()) // 2
        self.window.geometry(f"{x:+d}{y:+d}")

    def close(self, _event=None) -> str:
        self.window.destroy()
        if self.previous and self.previous.winfo_exists() and self.previous.winfo_viewable():
            self.previous.focus_set()
        return "break"


class ActionRow(ttk.Frame):
    """Wrap application buttons when the available width changes."""

    def __init__(self, parent, actions) -> None:
        super().__init__(parent)
        self.buttons = {label: ttk.Button(self, text=label, command=action) for label, action in actions}
        self.bind("<Configure>", self.layout)
        self.layout()

    def layout(self, _event=None) -> None:
        available = self.winfo_width()
        if available <= 1:
            available = self.master.winfo_toplevel().winfo_reqwidth()
        row, column, left = 0, 0, available
        for button in self.buttons.values():
            needed = button.winfo_reqwidth() + 5
            if column and needed > left:
                row, column, left = row + 1, 0, available
            button.grid(row=row, column=column, sticky="w", padx=(0, 5), pady=(0, 3))
            left -= needed
            column += 1


class PaletteDialog(Dialog):
    def __init__(self, root: tk.Tk, commands, design: Design) -> None:
        super().__init__(root, "AIRLOCK | Command palette")
        self.commands = commands
        self.matches = []
        self.window.geometry("520x390")
        frame = ttk.Frame(self.window, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Command palette", style="Section.TLabel").pack(anchor="w")
        ttk.Label(frame, text="Search workspaces and actions", style="Muted.TLabel").pack(anchor="w", pady=(4, 7))
        self.query = tk.StringVar()
        self.query.trace_add("write", self.filter)
        entry = ttk.Entry(frame, textvariable=self.query)
        entry.pack(fill="x")
        self.items = tk.Listbox(frame, exportselection=False, activestyle="dotbox")
        self.items.pack(fill="both", expand=True, pady=8)
        self.items.bind("<Double-1>", self.invoke)
        ttk.Label(frame, text="↑ ↓  Select       Enter  Run       Esc  Close", style="Muted.TLabel").pack(anchor="w")
        for widget in (entry, self.items):
            widget.bind("<Up>", lambda _: self.move(-1))
            widget.bind("<Down>", lambda _: self.move(1))
            widget.bind("<Return>", self.invoke)
        self.filter()
        design.recolor(self.window)
        self.center()
        entry.focus_set()

    def filter(self, *_args) -> None:
        words = self.query.get().casefold().split()
        self.matches = [(label, action) for label, action in self.commands
                        if all(word in label.casefold() for word in words)]
        self.items.delete(0, "end")
        for label, _ in self.matches:
            self.items.insert("end", label)
        if not self.matches:
            self.items.insert("end", "No matching commands")
        self.move(0)

    def move(self, direction: int) -> str:
        if self.matches:
            selected = self.items.curselection()
            index = max(0, min(len(self.matches) - 1, (selected[0] if selected else 0) + direction))
            self.items.selection_clear(0, "end")
            self.items.selection_set(index)
            self.items.activate(index)
            self.items.see(index)
        return "break"

    def invoke(self, _event=None) -> str:
        selected = self.items.curselection()
        if self.matches and selected:
            _, action = self.matches[selected[0]]
            self.close()
            action()
        return "break"
