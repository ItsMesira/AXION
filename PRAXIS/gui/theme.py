"""Design tokens for PRAXIS Studio (from design.md, Perplexity-style)."""
import customtkinter as ctk

# palette
CANVAS = "#FAF8F5"
CARD = "#FFFFFF"
INK = "#000000"
CHARCOAL = "#27251E"
ASH = "#72706B"
STONE = "#92918B"
PEBBLE = "#D1D1CD"
TEAL = "#016A71"
FILL = "#E8E6E1"
SKELETON = "#F0EEEA"
HOVER_DARK = "#1B1A15"

FONT = "Helvetica Neue"
MONO = "Menlo"


def setup():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")


def f(size=14, weight="normal"):
    return ctk.CTkFont(family=FONT, size=size, weight=weight)


def mono(size=12):
    return ctk.CTkFont(family=MONO, size=size)
