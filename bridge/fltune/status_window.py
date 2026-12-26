"""A small window with a light for each part of the setup.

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
from tkinter import messagebox, ttk
from typing import Callable, Optional

from fltune import error_log, status
from fltune.plugin_library import EFFECT, INSTRUMENT, PluginLibrary
from fltune.status import BAD, OK, Check, Checker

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
FONT = "Segoe UI"
WIDTH = 420
LIGHT = {"bg": "#ffffff", "text": "#1b1b1b", "soft": "#5f5f5f", "line": "#e5e5e5",
         "button": "#f0f0f0", "press": "#dedede", "ok": "#1a7f37", "bad": "#c62828", "wait": "#767676"}
DARK = {"bg": "#202020", "text": "#f3f3f3", "soft": "#b4b4b4", "line": "#383838",
        "button": "#363636", "press": "#4a4a4a", "ok": "#2ea043", "bad": "#e5534b", "wait": "#7d7d7d"}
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
    def __init__(self, window: "StatusWindow", parent: tk.Widget) -> None:
        c, px = window.colors, window.px
        self._window = window
        tk.Frame(parent, bg=c["line"], height=1).pack(fill="x")
        frame = tk.Frame(parent, bg=c["bg"], padx=px(16), pady=px(9))
        frame.pack(fill="x")
        frame.columnconfigure(1, weight=1)
        size = px(18)
        self.light = tk.Canvas(frame, width=size, height=size, bg=c["bg"], highlightthickness=0)
        self._dot = self.light.create_oval(1, 1, size - 1, size - 1, outline="")
        self._mark = self.light.create_text(size / 2, size / 2, fill="#ffffff", font=(FONT, 8, "bold"))
        self.light.grid(row=0, column=0, rowspan=2, padx=(0, px(12)))
        self.title = tk.Label(frame, bg=c["bg"], fg=c["text"], font=(FONT, 10, "bold"), anchor="w", pady=0)
        self.title.grid(row=0, column=1, sticky="ew")
        self.detail = tk.Label(frame, bg=c["bg"], fg=c["soft"], font=(FONT, 9), anchor="w", pady=0)
        self.detail.grid(row=1, column=1, sticky="ew")
        self.button = window.make_button(frame, "", self._press)
        self._action = ""

    def show(self, check: Check) -> None:
        self.light.itemconfigure(self._dot, fill=self._window.colors[check.state])
        self.light.itemconfigure(self._mark, text=MARKS[check.state])
        self.title.configure(text=check.title)
        self.detail.configure(text=check.detail)
        self._action = check.action
        if check.button:
            self.button.configure(text=check.button)
            self.button.grid(row=0, column=2, rowspan=2, padx=(self._window.px(8), 0))
        else:
            self.button.grid_remove()

    def _press(self) -> None:
        self._window.act(self._action)


class StatusWindow:
    def __init__(self, root: tk.Tk, checker: Checker, dark: Optional[bool] = None) -> None:
        self.root = root
        self.colors = DARK if (windows_uses_dark() if dark is None else dark) else LIGHT
        self._scale = root.winfo_fpixels("1i") / 96
        self._checker = checker
        self.watcher = Watcher(checker)
        c, px = self.colors, self.px
        root.title("FL Tune Support")
        root.configure(bg=c["bg"])
        root.resizable(False, False)
        if ICON.is_file():
            root.iconbitmap(default=str(ICON))
        self.summary = tk.Label(root, text="Checking...", bg=c["bg"], fg=c["text"],
                                font=(FONT, 13, "bold"), anchor="w", padx=px(16), pady=px(12))
        self.summary.pack(fill="x")
        body = tk.Frame(root, bg=c["bg"], width=px(WIDTH))
        body.pack(fill="x")
        tk.Frame(body, bg=c["bg"], width=px(WIDTH), height=0).pack()
        self.rows = [Row(self, body) for _ in range(7)]
        self.show([Check(t, status.WAIT, "Checking...") for t in (
            "loopMIDI", "FLTune-Midi port", "FL Studio script", "FL Studio",
            "FL 21 port numbers", "Your plugins", "AI app")], "Checking...")
        tk.Frame(root, bg=c["line"], height=1).pack(fill="x")
        foot = tk.Frame(root, bg=c["bg"], padx=px(16), pady=px(10))
        foot.pack(fill="x")
        tk.Label(foot, text=f"Checks every {CHECK_EVERY_S} seconds", bg=c["bg"], fg=c["soft"],
                 font=(FONT, 9)).pack(side="left")
        self.make_button(foot, "Setup guide", lambda: webbrowser.open(GUIDE)).pack(side="right")
        self.report_button = self.make_button(foot, "Copy error report", self.copy_report)
        self.report_button.pack(side="right", padx=(0, px(8)))
        root.protocol("WM_DELETE_WINDOW", self.close)

    def px(self, n: int) -> int:
        return round(n * self._scale)

    def make_button(self, parent: tk.Widget, text: str, command: Callable[[], None]) -> tk.Button:
        c = self.colors
        button = tk.Button(parent, text=text, command=command, font=(FONT, 9), bg=c["button"],
                           fg=c["text"], activebackground=c["press"], activeforeground=c["text"],
                           relief="flat", bd=0, padx=self.px(12), pady=self.px(4), cursor="hand2",
                           highlightthickness=1, highlightbackground=c["bg"], highlightcolor=c["text"])
        button.bind("<Return>", lambda _event: button.invoke())
        return button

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

    HINT = ("Missing a plugin? In FL Studio's Plugin Manager, click Find installed plugins.\n"
            "Then press Rescan.")

    def __init__(self, window: StatusWindow, library: PluginLibrary) -> None:
        self._library = library
        c, px = window.colors, window.px
        self.top = top = tk.Toplevel(window.root, bg=c["bg"])
        top.title("Your plugins")
        top.geometry(f"{px(520)}x{px(560)}")
        style = ttk.Style(top)
        style.theme_use("clam")     # the Windows theme ignores these colors
        style.configure("Plugins.Treeview", background=c["bg"], fieldbackground=c["bg"],
                        foreground=c["text"], borderwidth=0, font=(FONT, 10), rowheight=px(24))
        style.configure("Plugins.Treeview.Heading", background=c["button"], foreground=c["text"],
                        font=(FONT, 9), relief="flat")
        foot = tk.Frame(top, bg=c["bg"], padx=px(16), pady=px(10))
        foot.pack(side="bottom", fill="x")
        tk.Label(foot, text=self.HINT, bg=c["bg"], fg=c["soft"], font=(FONT, 9),
                 justify="left").pack(side="left")
        window.make_button(foot, "Rescan", self.rescan).pack(side="right")
        body = tk.Frame(top, bg=c["bg"])
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(body, columns=("vendor",), style="Plugins.Treeview")
        self.tree.heading("#0", text="Plugin", anchor="w")
        self.tree.heading("vendor", text="Made by", anchor="w")
        self.tree.column("vendor", width=px(150), stretch=False)
        bar = ttk.Scrollbar(body, command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.fill()

    def rescan(self) -> None:
        self._library.rescan()
        self.fill()

    def fill(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for kind, title in ((EFFECT, "Effects"), (INSTRUMENT, "Instruments")):
            plugins = self._library.families(kind)
            top = self.tree.insert("", "end", text=f"{title} ({len(plugins)})", open=True)
            for job, count in self._library.job_counts(kind).items():
                label = job[0].upper() + job[1:]
                parent = self.tree.insert(top, "end", text=f"{label} ({count})")
                for p in plugins:
                    if job in p.jobs or (job == "not sorted" and not p.jobs):
                        self.tree.insert(parent, "end", text=p.family, values=(p.vendor,))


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
