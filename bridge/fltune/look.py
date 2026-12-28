"""How the status window looks: colors, type, and the few shapes Tk can't draw.

Tk's own shapes have jagged edges, so round corners, pills and lights are small
pictures with smooth edges, made here and kept for reuse.
"""
from __future__ import annotations

import ctypes
import math
import tkinter as tk
from tkinter import font as tkfont, ttk
from typing import Callable, Optional

LIGHT = {"bg": "#f5f5f7", "card": "#ffffff", "press": "#ececef", "text": "#1d1d1f", "soft": "#66666b",
         "line": "#e6e6ea", "button": "#ebebef", "button_over": "#e1e1e6", "button_press": "#d4d4da",
         "main": "#ffab52", "main_over": "#ffa03d", "main_press": "#f0902b", "on_main": "#2a1600",
         "ok": "#1a7f37", "bad": "#c62828", "wait": "#7d7d82", "pick": "#ffe6c9"}
DARK = {"bg": "#1c1c1e", "card": "#2a2a2c", "press": "#363639", "text": "#f5f5f7", "soft": "#a5a5ab",
        "line": "#3a3a3d", "button": "#3d3d41", "button_over": "#48484d", "button_press": "#56565c",
        "main": "#ff9d3c", "main_over": "#ffab58", "main_press": "#e68a2c", "on_main": "#2a1600",
        "ok": "#2b9a45", "bad": "#dc4c42", "wait": "#77777c", "pick": "#5a4128"}


def _rgb(color: str) -> tuple[int, ...]:
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def _mix(under: str, over: str, amount: float) -> bytes:
    return bytes(round(a + (b - a) * amount) for a, b in zip(_rgb(under), _rgb(over)))


class Style:
    """Colors, fonts and shapes for one window at one screen scale."""

    def __init__(self, root: tk.Misc, dark: bool) -> None:
        self.root, self.dark = root, dark
        self.colors = DARK if dark else LIGHT
        self.scale = root.winfo_fpixels("1i") / 96
        self._shapes: dict[tuple, tk.PhotoImage] = {}
        # Windows 11 has a cut of its font for large text and one for small text.
        there = set(tkfont.families(root))
        text = "Segoe UI Variable Text" if "Segoe UI Variable Text" in there else "Segoe UI"
        big = "Segoe UI Variable Display" if "Segoe UI Variable Display" in there else "Segoe UI"
        self.headline = (big, 16, "bold")
        self.title = (text, 10, "bold")
        self.body = (text, 10)
        self.small = (text, 9)

    def px(self, n: float) -> int:
        return round(n * self.scale)

    def shape(self, w: int, h: int, r: float, fill: str, under: str, ring: str = "") -> tk.PhotoImage:
        """A rounded box with smooth edges, on the color behind it."""
        key = (w, h, r, fill, under, ring)
        if key not in self._shapes:
            line = 1.5 * self.scale if ring else 0

            def row(y: int) -> bytes:
                out = []
                dy = max(r - y - 0.5, y + 0.5 - (h - r), 0)
                solid = None
                for x in range(w):
                    dx = max(r - x - 0.5, x + 0.5 - (w - r), 0)
                    if dx == 0 and not ring:
                        if solid is None:
                            solid = _mix(under, fill, min(1, max(0, r - dy + 0.5)))
                        out.append(solid)
                        continue
                    edge = r - math.hypot(dx, dy) if dx and dy else min(x + 0.5, w - x - 0.5, y + 0.5, h - y - 0.5)
                    inside = min(1, max(0, edge + 0.5))
                    if ring and edge < line:
                        out.append(_mix(under, ring, inside))
                    else:
                        out.append(_mix(under, fill, inside))
                return b"".join(out)
            data = b"P6 %d %d 255 " % (w, h) + b"".join(row(y) for y in range(h))
            self._shapes[key] = tk.PhotoImage(master=self.root, data=data, format="ppm")
        return self._shapes[key]

    def corner(self, r: int, which: str, fill: str, under: str) -> tk.PhotoImage:
        key = (r, which, fill, under)
        if key not in self._shapes:
            whole = self.shape(2 * r, 2 * r, r, fill, under)
            x, y = r * ("e" in which), r * ("s" in which)
            part = tk.PhotoImage(master=self.root, width=r, height=r)
            part.tk.call(part, "copy", whole, "-from", x, y, x + r, y + r)
            self._shapes[key] = part
        return self._shapes[key]

    def title_bar(self, window: tk.Misc) -> None:
        """Let the title bar match the window. Older Windows versions ignore this."""
        try:
            window.update_idletasks()
            handle = ctypes.windll.user32.GetParent(window.winfo_id())
            r, g, b = _rgb(self.colors["bg"])
            for what, value in ((20, int(self.dark)), (35, r | g << 8 | b << 16)):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    ctypes.c_void_p(handle), what, ctypes.byref(ctypes.c_int(value)), 4)
        except (AttributeError, OSError):
            pass

    def lists(self) -> None:
        """Lists and scroll bars without borders, arrows or a grid."""
        c, px = self.colors, self.px
        style = ttk.Style(self.root)
        style.theme_use("clam")     # the Windows theme ignores these colors
        style.layout("Calm.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure("Calm.Treeview", background=c["card"], fieldbackground=c["card"], foreground=c["text"],
                        borderwidth=0, font=self.body, rowheight=px(30), indent=px(18))
        style.map("Calm.Treeview", background=[("selected", c["pick"])], foreground=[("selected", c["text"])])
        style.layout("Calm.Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
        thumb = c["button_press"]
        style.configure("Calm.Vertical.TScrollbar", background=thumb, troughcolor=c["card"], bordercolor=c["card"],
                        lightcolor=thumb, darkcolor=thumb, relief="flat", borderwidth=0, width=px(8), gripcount=0)
        style.map("Calm.Vertical.TScrollbar", background=[("disabled", c["card"]), ("active", c["wait"])],
                  lightcolor=[("disabled", c["card"])], darkcolor=[("disabled", c["card"])])


class Pill(tk.Button):
    """A button that answers the moment it is pressed. `main` is for the one thing to do next."""

    def __init__(self, parent: tk.Misc, look: Style, text: str, command: Callable[[], None],
                 main: bool = False) -> None:
        self._look, self._main, self._over, self._down = look, main, False, False
        self._under = str(parent["bg"])
        super().__init__(parent, text=text, command=command, font=look.small, compound="center",
                         relief="flat", overrelief="flat", bd=0, padx=0, pady=0, highlightthickness=0,
                         cursor="hand2", bg=self._under, activebackground=self._under)
        for event, name, on in (("<Enter>", "_over", True), ("<Leave>", "_over", False),
                                ("<ButtonPress-1>", "_down", True), ("<ButtonRelease-1>", "_down", False)):
            self.bind(event, lambda _e, n=name, v=on: (setattr(self, n, v), self._draw()), add="+")
        self.bind("<FocusIn>", lambda _e: self._draw(), add="+")
        self.bind("<FocusOut>", lambda _e: self._draw(), add="+")
        self.bind("<Return>", lambda _e: self.invoke())
        self._draw()

    def configure(self, cnf=None, **options):       # type: ignore[override]
        answer = super().configure(cnf, **options)
        if "text" in options:
            self._draw()
        return answer

    def set_main(self, main: bool) -> None:
        self._main = main
        self._draw()

    def _draw(self) -> None:
        look, c = self._look, self._look.colors
        kind = "main" if self._main else "button"
        fill = c[kind + ("_press" if self._down and self._over else "_over" if self._over else "")]
        ink = c["on_main"] if self._main else c["text"]
        width = tkfont.Font(root=self, font=look.small).measure(self["text"]) + look.px(26)
        height = look.px(28)
        ring = c["text"] if self.focus_displayof() is self else ""
        super().configure(image=look.shape(width, height, height / 2, fill, self._under, ring),
                          fg=ink, activeforeground=ink)


class Card(tk.Frame):
    """A group of related things on a rounded surface."""

    def __init__(self, parent: tk.Misc, look: Style) -> None:
        super().__init__(parent, bg=look.colors["card"])
        self._look = look
        self._corners = {}
        for which in ("nw", "ne", "sw", "se"):
            label = tk.Label(self, bd=0, highlightthickness=0)
            label.place(relx=float("e" in which), rely=float("s" in which), anchor=which)
            self._corners[which] = label
        self.tint()

    def tint(self, top: Optional[str] = None, bottom: Optional[str] = None) -> None:
        """Color the corners like the rows they sit on."""
        c = self._look.colors
        for which, label in self._corners.items():
            fill = (top if "n" in which else bottom) or c["card"]
            label.configure(image=self._look.corner(self._look.px(12), which, fill, c["bg"]))
            label.lift()
