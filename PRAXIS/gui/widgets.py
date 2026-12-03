"""Small design-system widgets for the PRAXIS desktop app."""
import math
import tkinter as tk

import customtkinter as ctk

from . import theme as t


class Card(ctk.CTkFrame):
    def __init__(self, master, **kw):
        kw.setdefault("fg_color", t.CARD)
        kw.setdefault("corner_radius", 16)
        kw.setdefault("border_width", 1)
        kw.setdefault("border_color", t.PEBBLE)
        super().__init__(master, **kw)


class PillButton(ctk.CTkButton):
    def __init__(self, master, variant="primary", **kw):
        if variant == "primary":
            kw.setdefault("fg_color", t.CHARCOAL)
            kw.setdefault("hover_color", t.HOVER_DARK)
            kw.setdefault("text_color", "#FFFFFF")
            kw.setdefault("border_width", 0)
        else:
            kw.setdefault("fg_color", "transparent")
            kw.setdefault("hover_color", t.FILL)
            kw.setdefault("text_color", t.CHARCOAL)
            kw.setdefault("border_width", 1)
            kw.setdefault("border_color", t.PEBBLE)
        kw.setdefault("corner_radius", 18)
        kw.setdefault("height", 36)
        kw.setdefault("font", t.f(14, "bold"))
        super().__init__(master, **kw)


class NavButton(ctk.CTkButton):
    def __init__(self, master, **kw):
        kw.setdefault("anchor", "w")
        kw.setdefault("height", 36)
        kw.setdefault("corner_radius", 18)
        kw.setdefault("fg_color", "transparent")
        kw.setdefault("hover_color", t.SKELETON)
        kw.setdefault("text_color", t.CHARCOAL)
        kw.setdefault("font", t.f(14))
        kw.setdefault("border_width", 0)
        super().__init__(master, **kw)


class StatTile(Card):
    def __init__(self, master, number="—", label="", **kw):
        super().__init__(master, **kw)
        self.grid_columnconfigure(0, weight=1)
        self.number = ctk.CTkLabel(self, text=number, font=t.f(26, "bold"),
                                   text_color=t.CHARCOAL, anchor="w")
        self.number.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 0))
        self.caption = ctk.CTkLabel(self, text=label, font=t.f(12),
                                    text_color=t.STONE, anchor="w")
        self.caption.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 14))

    def set(self, number, label=None):
        self.number.configure(text=number)
        if label is not None:
            self.caption.configure(text=label)


class LiveDot(tk.Canvas):
    def __init__(self, master, size=8, color=t.TEAL, bg=t.CANVAS):
        super().__init__(master, width=size, height=size, bg=bg,
                         highlightthickness=0, bd=0)
        self._dot = self.create_oval(1, 1, size - 1, size - 1,
                                     fill=color, outline="")


class Rail(tk.Canvas):
    """The signature learning rail: baseline marker + animated teal fill."""

    def __init__(self, master, baseline=0.611, bg=t.CARD, **kw):
        super().__init__(master, height=48, bg=bg, highlightthickness=0, bd=0, **kw)
        self.baseline = baseline
        self.value = 0.0
        self.target = 0.0
        self.bind("<Configure>", lambda e: self.redraw())
        self._animating = False

    def set(self, value, animate=True):
        self.target = max(0.0, min(1.0, float(value)))
        if not animate:
            self.value = self.target
            self.redraw()
            return
        if not self._animating:
            self._animating = True
            self._step()

    def _step(self):
        delta = self.target - self.value
        if abs(delta) < 0.002:
            self.value = self.target
            self.redraw()
            self._animating = False
            return
        self.value += delta * 0.12
        self.redraw()
        self.after(16, self._step)

    def redraw(self):
        self.delete("all")
        w = max(self.winfo_width(), 60)
        y = 16
        self.create_line(3, y, w - 3, y, width=6, fill=t.FILL,
                         capstyle=tk.ROUND)
        if self.value > 0:
            end = 3 + (w - 6) * self.value
            start = 3 + (w - 6) * self.baseline
            if self.value > self.baseline:
                # the teal segment is the gain over the learning-free baseline
                self.create_line(start, y, end, y, width=6, fill=t.TEAL,
                                 capstyle=tk.ROUND)
            else:
                self.create_line(3, y, end, y, width=6, fill=t.TEAL,
                                 capstyle=tk.ROUND)
        xb = 3 + (w - 6) * self.baseline
        self.create_line(xb, y - 7, xb, y + 7, fill=t.STONE, width=1)
        self.create_text(xb, y + 20, text="0.611  baseline", anchor="n",
                         fill=t.STONE, font=(t.FONT, 9))
        self.create_text(w - 3, y + 20, text="1.000", anchor="ne",
                         fill=t.STONE, font=(t.FONT, 9))


class Sparkline(tk.Canvas):
    def __init__(self, master, bg=t.CARD, **kw):
        super().__init__(master, height=64, bg=bg, highlightthickness=0, bd=0, **kw)
        self.values = []
        self.bind("<Configure>", lambda e: self.redraw())

    def set(self, values):
        self.values = [max(0.0, min(1.0, v)) for v in values]
        self.redraw()

    def redraw(self):
        self.delete("all")
        w = max(self.winfo_width(), 60)
        h = max(self.winfo_height(), 30)
        if len(self.values) < 2:
            self.create_line(4, h - 8, w - 4, h - 8, fill=t.FILL, width=1)
            return
        pts = []
        n = len(self.values)
        for i, v in enumerate(self.values):
            x = 4 + (w - 8) * i / (n - 1)
            y = h - 8 - (h - 18) * v
            pts.extend([x, y])
        self.create_line(*pts, fill=t.TEAL, width=2, smooth=True,
                         capstyle=tk.ROUND)
        self.create_oval(pts[-2] - 3, pts[-1] - 3, pts[-2] + 3, pts[-1] + 3,
                         fill=t.TEAL, outline=t.CARD, width=1)


class Bubble(ctk.CTkFrame):
    def __init__(self, master, text, role="assistant", mono=False, **kw):
        if role == "user":
            fg, fg_text, anchor = t.CHARCOAL, "#FFFFFF", "e"
            justify = "right"
        else:
            fg, fg_text, anchor = t.CARD, t.CHARCOAL, "w"
            justify = "left"
        super().__init__(master, fg_color=fg, corner_radius=14,
                         border_width=0 if role == "user" else 1,
                         border_color=t.PEBBLE, **kw)
        self.label = ctk.CTkLabel(
            self, text=text, font=t.mono(11) if mono else t.f(14),
            text_color=fg_text, wraplength=560,
            justify=justify, anchor="w")
        self.label.pack(padx=14, pady=10)
        self.grid_columnconfigure(0, weight=1)

    def set_text(self, text):
        self.label.configure(text=text)
