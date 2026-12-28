"""A small window: is everything ready, and what are my plugins and research?

The setup checks stay folded away while they are fine and open by themselves when
one needs fixing.

Run with `fltune-status`. The checks are in fltune/status.py; they run on a
helper thread, so the window never freezes while FL Studio is slow to answer.
"""
from __future__ import annotations

import ctypes
import logging
import os
import queue
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

from fltune import error_log, go_to, my_notes, research, status
from fltune.look import Card, Pill, Style
from fltune.plugin_library import EFFECT, INSTRUMENT, PluginLibrary
from fltune.status import BAD, OK, WAIT, Check, Checker

CHECK_EVERY_S = 5
GUIDE = "https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/docs/setup.md"
LINKS = {
    "get_loopmidi": "https://www.tobias-erichsen.de/software/loopmidi.html",
    "help_port": GUIDE + "#2-create-the-midi-port",
    "help_install": GUIDE + "#3-install-the-server",
    "help_fl": GUIDE + "#4-set-up-fl-studio",
    "help_fl21": GUIDE + "#extra-step-for-fl-studio-21",
    "help_ai": GUIDE + "#5-connect-your-ai-app",
}
ICON = Path(__file__).parent / "data" / "fltune.ico"
WIDTH = 440
SETUP = 5       # the first checks are about the setup, the others about the user's own things
LISTS = ("show_plugins", "show_research")       # these open a list, so the whole row does
MARKS = {"ok": "\u2713", "bad": "!", "wait": "\u2013"}     # so color isn't the only clue


def windows_uses_dark() -> bool:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


class Watcher:
    """Runs the checks on its own thread and hands over the results."""

    def __init__(self, checker: Checker) -> None:
        self.results: queue.Queue = queue.Queue()
        self._checker = checker
        self._wake = threading.Event()
        self._stop = False
        self._thread = threading.Thread(target=self._run, name="fltune-checks", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def check_now(self) -> None:
        self._wake.set()

    def stop(self) -> None:
        self._stop = True
        self._wake.set()
        self._thread.join(timeout=4)

    def _run(self) -> None:
        while not self._stop:
            self._wake.clear()
            try:
                self.results.put(self._checker.run())
            except Exception as exc:  # noqa: BLE001 - keep checking
                error_log.failed("status checks", {}, exc, expected=False)
                self.results.put(exc)
            self._wake.wait(CHECK_EVERY_S)
        self._checker.close()


class Row:
    """One line in a card. With `on_click` the whole line can be pressed."""

    def __init__(self, window: "StatusWindow", card: Card) -> None:
        look = window.look
        c, px = look.colors, look.px
        self._window, self._card = window, card
        self.on_click: Optional[Callable[[], None]] = None
        self.frame = tk.Frame(card, bg=c["card"])
        self.line = tk.Frame(self.frame, bg=c["line"], height=1)
        self.line.pack(fill="x", padx=(px(46), 0))
        self._inside = tk.Frame(self.frame, bg=c["card"], padx=px(16), pady=px(10), highlightthickness=1,
                                highlightbackground=c["card"], highlightcolor=c["soft"])
        self._inside.pack(fill="x")
        self._inside.columnconfigure(1, weight=1)
        self.light = tk.Label(self._inside, bg=c["card"], fg="#ffffff", font=(look.small[0], 8, "bold"),
                              compound="center", bd=0)
        self.light.grid(row=0, column=0, rowspan=2, padx=(0, px(12)))
        self.title = tk.Label(self._inside, bg=c["card"], fg=c["text"], font=look.title, anchor="w", pady=0)
        self.title.grid(row=0, column=1, sticky="ew")
        self.detail = tk.Label(self._inside, bg=c["card"], fg=c["soft"], font=look.small, anchor="w", pady=0)
        self.detail.grid(row=1, column=1, sticky="ew")
        self.button = Pill(self._inside, look, "", self._press)
        self.arrow = tk.Label(self._inside, bg=c["card"], fg=c["soft"], font=("Segoe MDL2 Assets", 9))
        self._action = ""
        self._surfaces = (self._inside, self.light, self.title, self.detail, self.arrow)
        for part in self._surfaces:
            part.bind("<ButtonPress-1>", lambda _e: self._paint(True))
            part.bind("<ButtonRelease-1>", self._release)
        self._inside.bind("<Return>", lambda _e: self._click())
        self._inside.bind("<space>", lambda _e: self._click())

    def show(self, check: Check) -> None:
        look = self._window.look
        size = look.px(18)
        self.light.configure(image=look.shape(size, size, size / 2, look.colors[check.state], look.colors["card"]),
                             text=MARKS[check.state])
        self.title.configure(text=check.title)
        self.detail.configure(text=check.detail)
        self._action = check.action
        opens = bool(check.button) and check.action in LISTS
        if opens:
            self.clickable(self._press, "\ue76c")        # an arrow to the right
        if check.button and not opens:
            self.button.configure(text=check.button)
            self.button.set_main(check.state == BAD)
            self.button.grid(row=0, column=2, rowspan=2, padx=(look.px(8), 0))
        else:
            self.button.grid_remove()

    def clickable(self, on_click: Callable[[], None], arrow: str) -> None:
        self.on_click = on_click
        self.arrow.configure(text=arrow)
        self.arrow.grid(row=0, column=3, rowspan=2, padx=(self._window.look.px(8), 0))
        for part in self._surfaces:
            part.configure(cursor="hand2")
        self._inside.configure(takefocus=1)

    def _paint(self, down: bool) -> None:
        if not self.on_click:
            return
        color = self._window.look.colors["press" if down else "card"]
        for part in self._surfaces:
            part.configure(bg=color)
        rows = [r for r in self._card.winfo_children() if r.winfo_manager() == "pack"]
        self._card.tint(color if rows[0] is self.frame else None, color if rows[-1] is self.frame else None)

    def _release(self, event: tk.Event) -> None:
        self._paint(False)
        x, y = event.x_root - self.frame.winfo_rootx(), event.y_root - self.frame.winfo_rooty()
        if 0 <= x < self.frame.winfo_width() and 0 <= y < self.frame.winfo_height():     # else: changed their mind
            self._click()

    def _click(self) -> None:
        if self.on_click:
            self.on_click()

    def _press(self) -> None:
        self._window.act(self._action)


class StatusWindow:
    def __init__(self, root: tk.Tk, checker: Checker, dark: Optional[bool] = None) -> None:
        self.root = root
        self.look = look = Style(root, windows_uses_dark() if dark is None else dark)
        self._checker = checker
        self.watcher = Watcher(checker)
        c, px = look.colors, look.px
        root.title("FL Tune Support")
        root.configure(bg=c["bg"])
        root.resizable(False, False)
        if ICON.is_file():
            root.iconbitmap(default=str(ICON))
        self.summary = tk.Label(root, text="Checking...", bg=c["bg"], fg=c["text"], font=look.headline,
                                anchor="w", padx=0)
        self.summary.pack(fill="x", padx=px(16), pady=(px(12), px(12)))
        mine = Card(root, look)
        mine.pack(fill="x", padx=px(16))
        tk.Frame(mine, bg=c["card"], width=px(WIDTH - 32), height=0).pack()
        setup = Card(root, look)
        setup.pack(fill="x", padx=px(16), pady=(px(12), 0))
        self.setup = Row(self, setup)
        self.setup.line.pack_forget()
        self.setup.frame.pack(fill="x")
        self.setup.clickable(self.fold, "")
        self.rows = [Row(self, setup) for _ in range(SETUP)] + [Row(self, mine) for _ in range(3)]
        for row in self.rows[SETUP:]:
            row.frame.pack(fill="x")
        self.rows[SETUP].line.pack_forget()
        for card in (mine, setup):
            card.tint()     # brings the round corners in front of the rows
        self.open: Optional[bool] = None        # None until the first real results
        self._trouble = False
        self._fold(False)
        self.show([Check(t, WAIT, "Checking...") for t in (
            "loopMIDI", "FLTune-Midi port", "FL Studio script", "FL Studio",
            "FL 21 port numbers", "Your plugins", "Your research", "AI app")], "Checking...")
        foot = tk.Frame(root, bg=c["bg"])
        foot.pack(fill="x", padx=px(16), pady=px(14))
        self.report_button = Pill(foot, look, "Copy error report", self.copy_report)
        self.report_button.pack(side="left")
        Pill(foot, look, "Setup guide", lambda: webbrowser.open(GUIDE)).pack(side="right")
        root.protocol("WM_DELETE_WINDOW", self.close)
        look.lists()
        look.title_bar(root)

    def fold(self) -> None:
        """Open or close the setup checks."""
        self._fold(not self.open)

    def _fold(self, open_: bool) -> None:
        self.open = open_
        self.setup.arrow.configure(text="\ue70e" if open_ else "\ue70d")     # arrow up or down
        for row in self.rows[:SETUP]:
            if open_:
                row.frame.pack(fill="x")
            else:
                row.frame.pack_forget()

    def start(self) -> None:
        self.watcher.start()
        self._poll()

    def _poll(self) -> None:
        latest = None
        while not self.watcher.results.empty():
            latest = self.watcher.results.get_nowait()
        if isinstance(latest, Exception):
            self.summary.configure(text="Couldn't run the checks")
            self.rows[0].detail.configure(text=str(latest))
        elif latest is not None:
            self.show(latest, status.summary(latest))
        self._timer = self.root.after(150, self._poll)

    def show(self, checks: list[Check], headline: str) -> None:
        self.summary.configure(text=headline)
        self._checks = checks
        for row, check in zip(self.rows, checks):
            row.show(check)
        setup = checks[:SETUP]
        bad = sum(check.state == BAD for check in setup)
        if bad:
            told = Check("Setup", BAD, "One part needs fixing" if bad == 1 else f"{bad} parts need fixing")
        elif all(check.state == OK for check in setup[:4]):
            told = Check("Setup", OK, setup[3].detail)
        else:
            told = Check("Setup", WAIT, next(check.detail for check in setup if check.state == WAIT))
        self.setup.show(told)
        if bool(bad) != self._trouble:      # only then, so it stays how the user left it
            self._trouble = bool(bad)
            self._fold(self._trouble)

    def act(self, action: str) -> None:
        try:
            if action in LINKS:
                webbrowser.open(LINKS[action])
            elif action == "open_loopmidi":
                exe = self._checker.system.loopmidi_exe()
                if exe:
                    os.startfile(exe)
            elif action == "show_plugins":
                PluginList(self, self._checker.library)
            elif action == "show_research":
                ResearchList(self)
            elif action == "install_script":
                status.install_script(self._checker.client.bridge_dir)
                messagebox.showinfo("FL Tune Support", "The FL Studio script is installed.\n\n"
                                    "If FL Studio is open, save your project and restart it.",
                                    parent=self.root)
        except OSError as exc:
            messagebox.showerror("FL Tune Support", str(exc), parent=self.root)
        self.watcher.check_now()

    def copy_report(self) -> None:
        """Put versions, the lights and the latest errors on the clipboard."""
        lights = [(c.title, f"{c.state}, {c.detail}") for c in self._checks]
        self.root.clipboard_clear()
        self.root.clipboard_append(error_log.report(self._checker.client.bridge_dir, lights))
        self.report_button.configure(text="Copied")
        self.root.after(2000, lambda: self.report_button.configure(text="Copy error report"))

    def close(self) -> None:
        self.root.withdraw()
        if hasattr(self, "_timer"):
            self.root.after_cancel(self._timer)
        self.watcher.stop()
        self.root.destroy()


class PluginList:
    """The user's plugins, sorted by what they are for."""

    HINT = ("Missing a plugin? In FL Studio's Plugin Manager, click\n"
            "Find installed plugins. Then press Rescan here.")

    def __init__(self, window: StatusWindow, library: PluginLibrary) -> None:
        self._library = library
        look = window.look
        c, px = look.colors, look.px
        self.top = top = tk.Toplevel(window.root, bg=c["bg"])
        top.title("Your plugins")
        top.geometry(f"{px(500)}x{px(580)}")
        top.minsize(px(420), px(300))
        foot = tk.Frame(top, bg=c["bg"])
        foot.pack(side="bottom", fill="x", padx=px(16), pady=px(14))
        tk.Label(foot, text=self.HINT, bg=c["bg"], fg=c["soft"], font=look.small,
                 justify="left").pack(side="left")
        Pill(foot, look, "Rescan", self.rescan).pack(side="right")
        self.tree = make_list(top, look, "vendor", px(150))
        look.title_bar(top)
        self.fill()

    def rescan(self) -> None:
        self._library.rescan()
        self.fill()

    def fill(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for kind, title in ((EFFECT, "Effects"), (INSTRUMENT, "Instruments")):
            plugins = self._library.families(kind)
            top = self.tree.insert("", "end", text=f"{title} ({len(plugins)})", open=True, tags="title")
            for job, count in self._library.job_counts(kind).items():
                label = job[0].upper() + job[1:]
                parent = self.tree.insert(top, "end", text=f"{label} ({count})")
                for p in plugins:
                    if job in p.jobs or (job == "not sorted" and not p.jobs):
                        self.tree.insert(parent, "end", text=p.family, values=(p.vendor,))


def make_list(top: tk.Toplevel, look: Style, column: str, width: int) -> ttk.Treeview:
    """A list on a card that fills the window."""
    px = look.px
    card = Card(top, look)
    card.pack(fill="both", expand=True, padx=px(16), pady=(px(6), 0))
    tree = ttk.Treeview(card, columns=(column,), show="tree", style="Calm.Treeview", selectmode="browse")
    tree.column("#0", width=px(200))
    tree.column(column, width=width, stretch=False)
    tree.tag_configure("title", font=look.title)
    bar = ttk.Scrollbar(card, command=tree.yview, style="Calm.Vertical.TScrollbar")

    def moved(first: str, last: str) -> None:
        bar.set(first, last)
        if float(first) <= 0 and float(last) >= 1:      # all of it shows
            bar.pack_forget()
        elif not bar.winfo_manager():
            bar.pack(side="right", fill="y", padx=(0, px(4)), pady=px(12), before=tree)
    tree.configure(yscrollcommand=moved)
    tree.pack(side="left", fill="both", expand=True, padx=px(10), pady=px(10))
    card.tint()
    return tree


class ResearchList:
    """The folders with the user's own notes. Importing only remembers where a folder is."""

    HINT = ("Your AI searches these folders for mixing and production advice.\n"
            "They stay on your PC. Only the parts a search finds go to your AI app.")

    def __init__(self, window: StatusWindow) -> None:
        self._window = window
        self._results: queue.Queue = queue.Queue()
        look = window.look
        c, px = look.colors, look.px
        self.top = top = tk.Toplevel(window.root, bg=c["bg"])
        top.title("Your research")
        top.geometry(f"{px(580)}x{px(340)}")
        top.minsize(px(560), px(260))
        tk.Label(top, text=self.HINT, bg=c["bg"], fg=c["soft"], font=look.small, justify="left",
                 anchor="w").pack(fill="x", padx=px(20), pady=(px(12), px(6)))
        foot = tk.Frame(top, bg=c["bg"])
        foot.pack(side="bottom", fill="x", padx=px(16), pady=px(14))
        Pill(foot, look, "Import a folder...", self.choose, main=True).pack(side="left")
        self.copy = Pill(foot, look, "Copy template for AI", self.copy_template)
        self.copy.pack(side="left", padx=px(8))
        Pill(foot, look, "Open my notes", self.open_mine).pack(side="left")
        self.stop = Pill(foot, look, "Stop using", self.remove)
        self.tree = make_list(top, look, "notes", px(190))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._chosen())
        look.title_bar(top)
        self.fill()

    def fill(self) -> None:
        """Reading a big folder takes a moment, so it happens on another thread."""
        threading.Thread(target=self._look, name="fltune-research", daemon=True).start()
        self._wait()

    def _chosen(self) -> None:
        """Only an imported folder can be taken out, so only then offer it."""
        if self.tree.selection() and self.tree.selection()[0] != "0":
            self.stop.pack(side="right")
        else:
            self.stop.pack_forget()

    def _look(self) -> None:
        try:
            self._results.put(my_notes.overview())
        except Exception as exc:  # noqa: BLE001 - shown in the window
            error_log.failed("research folders", {}, exc, expected=False)
            self._results.put([])

    def _wait(self) -> None:
        if not self.top.winfo_exists():
            return
        if self._results.empty():
            self.top.after(50, self._wait)
            return
        places = self._results.get_nowait()
        self.tree.delete(*self.tree.get_children())
        for i, place in enumerate(places):
            notes, unread = place["notes"], sum(place.get("cannot_read", {}).values())
            told = f"{notes} note{'' if notes == 1 else 's'}" + (f", {unread} can't be read" if unread else "")
            if not place["found"]:
                told = "Isn't there" if i else "None yet"
            self.tree.insert("", "end", iid=str(i), text=place["folder"], values=(told,))
        self._chosen()

    def choose(self) -> None:
        folder = filedialog.askdirectory(parent=self.top, title="Choose the folder with your research", mustexist=True)
        if folder:
            self._do(my_notes.add, folder)

    def remove(self) -> None:
        chosen = self.tree.selection()
        if not chosen:
            messagebox.showinfo("FL Tune Support", "Select a folder in the list first.", parent=self.top)
        elif chosen[0] == "0":
            messagebox.showinfo("FL Tune Support", "This is your own notes folder. To stop using a note, move it out of there.",
                                parent=self.top)
        else:
            self._do(my_notes.remove, self.tree.item(chosen[0], "text"))    # the files stay

    def copy_template(self) -> None:
        """For any AI app: it says how to write research so that the tool can use all of it."""
        self.top.clipboard_clear()
        self.top.clipboard_append(research.template(go_to.jobs()))
        self.copy.configure(text="Copied. Paste it to your AI")
        self.top.after(3000, lambda: self.copy.winfo_exists() and self.copy.configure(text="Copy template for AI"))

    def open_mine(self) -> None:
        def show() -> None:
            my_notes.my_folder().mkdir(parents=True, exist_ok=True)
            os.startfile(my_notes.my_folder())
        self._do(show)

    def _do(self, change: Callable, *args: object) -> None:
        try:
            change(*args)
        except (my_notes.NotesError, OSError) as exc:
            messagebox.showerror("FL Tune Support", str(exc), parent=self.top)
        self.fill()
        self._window.watcher.check_now()


def main() -> None:
    logging.basicConfig(level=logging.ERROR)
    if sys.platform != "win32":
        sys.exit("FL Tune Support only works on Windows.")
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)      # sharp text on scaled screens
    except (AttributeError, OSError):
        pass
    checker = Checker()
    error_log.start(checker.client.bridge_dir)
    root = tk.Tk()
    StatusWindow(root, checker).start()
    root.mainloop()


if __name__ == "__main__":
    main()
