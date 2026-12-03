#!/usr/bin/env python3
"""Draw one day's world news as a newspaper front page (1024x1024 PNG).

Reads news.json from the repository root and renders it with an embedded
5x7 bitmap font. Standard library only, no network, no timestamps, fully
deterministic: two runs write byte-identical files.

Usage:
    python3 main.py            # writes $MAKEFUN_OUTPUT_DIR/entry.png
    python3 main.py --alphabet <path>   # renders a glyph test sheet
"""

import binascii
import json
import math
import os
import struct
import sys
import zlib
from pathlib import Path

# ---------------------------------------------------------------- font ----
# 5x7 bitmap glyphs, seven rows of five bits each, "1" = ink. Uppercase
# only; input is uppercased before drawing. Unlisted chars draw blank.
FONT = {
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "\u2022": ("00000", "00000", "01110", "01110", "01110", "00000", "00000"),
    "\u00b0": ("01100", "10010", "10010", "01100", "00000", "00000", "00000"),
}

# --------------------------------------------------------------- palette --
PAPER = (246, 241, 229)
INK = (26, 26, 26)
NAVY = (20, 38, 78)
RED = (179, 39, 30)
TEAL = (14, 107, 98)
GOLD = (176, 125, 16)
SLATE = (90, 98, 112)
WHITE = (255, 255, 255)
BORDER = (196, 188, 172)

W, H = 1024, 1024

COLORS = {"navy": NAVY, "red": RED, "teal": TEAL, "gold": GOLD}


# --------------------------------------------------------------- canvas ---
class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(bg * (width * height))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            base = (yy * self.w + x) * 3
            for xx in range(w):
                i = base + xx * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def text_width(self, text, scale):
        return len(text.upper()) * 6 * scale

    def draw_text(self, text, x, y, scale, color):
        """Draw uppercased text; glyph cell is 6*scale wide, 7*scale tall."""
        cx = x
        for ch in text.upper():
            glyph = FONT.get(ch)
            if glyph is not None:
                for row, bits in enumerate(glyph):
                    for col, bit in enumerate(bits):
                        if bit == "1":
                            self.rect(cx + col * scale, y + row * scale,
                                      scale, scale, color)
            cx += 6 * scale
        return cx

    def draw_centered(self, text, y, scale, color, x0=0, x1=None):
        if x1 is None:
            x1 = self.w
        tw = self.text_width(text, scale)
        return self.draw_text(text, x0 + (x1 - x0 - tw) // 2, y, scale, color)

    def circle(self, cx, cy, r, color):
        for deg in range(360):
            a = math.radians(deg)
            self.set(round(cx + r * math.cos(a)), round(cy + r * math.sin(a)), color)

    def line(self, x0, y0, x1, y1, color):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            self.set(x, y, color)

    def wave(self, x0, x1, base_y, amp, phase, color, thick=2):
        for x in range(x0, x1):
            y = base_y + round(amp * math.sin((x - x0) / 46.0 * math.pi + phase))
            for t in range(thick):
                self.set(x, y + t, color)


# -------------------------------------------------------------- wrapping --
def wrap(text, scale, max_width):
    """Greedy word wrap; overlong words are hard-split. Returns lines."""
    text = text.upper()
    char_w = 6 * scale
    max_chars = max(1, max_width // char_w)
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        cur = ""
        for word in words:
            while len(word) > max_chars:
                if cur:
                    lines.append(cur)
                    cur = ""
                lines.append(word[:max_chars])
                word = word[max_chars:]
            if not cur:
                cur = word
            elif len(cur) + 1 + len(word) <= max_chars:
                cur = cur + " " + word
            else:
                lines.append(cur)
                cur = word
        if cur or not lines:
            lines.append(cur)
    return lines


# ------------------------------------------------------------------ png ---
def write_png(canvas, path):
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        start = y * canvas.w * 3
        raw += canvas.px[start:start + canvas.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(png)
    return len(png)


# -------------------------------------------------------------- checking --
FIT_WARNINGS = []


def fit_check(label, lines, limit):
    if len(lines) > limit:
        FIT_WARNINGS.append(
            "fit: %s needs %d lines, slot holds %d"
            % (label, len(lines), limit))
        return lines[:limit]
    return lines


# -------------------------------------------------------------- drawing --
def draw_front_page(data):
    c = Canvas(W, H, PAPER)

    # --- masthead ------------------------------------------------------
    c.rect(0, 0, W, 132, NAVY)
    c.draw_centered(data["masthead"], 24, 5, WHITE)
    c.rect((W - 240) // 2, 70, 240, 4, GOLD)
    c.draw_centered(data["date"], 84, 4, GOLD)
    for gx in (52, 972):
        c.circle(gx, 66, 30, WHITE)
        c.line(gx - 30, 66, gx + 30, 66, WHITE)
        c.line(gx, 36, gx, 96, WHITE)
        c.wave(gx - 26, gx + 26, 56, 7, 0.0, WHITE, thick=1)
        c.wave(gx - 26, gx + 26, 76, 7, math.pi, WHITE, thick=1)
    c.rect(0, 132, W, 8, RED)

    # --- lead card -----------------------------------------------------
    lead = data["lead"]
    lx, ly, lw, lh = 28, 156, 968, 268
    c.rect(lx, ly, lw, lh, WHITE)
    c.rect(lx, ly, lw, 1, BORDER)
    c.rect(lx, ly + lh - 1, lw, 1, BORDER)
    c.rect(lx, ly, 1, lh, BORDER)
    c.rect(lx + lw - 1, ly, 1, lh, BORDER)
    c.rect(lx, ly, 10, lh, RED)
    inner_x = lx + 28
    inner_w = lw - 28 - 24
    c.draw_text(lead["kicker"], inner_x, ly + 16, 3, RED)
    hl = fit_check("lead headline",
                   wrap(lead["headline"], 4, inner_w), 2)
    y = ly + 48
    for line in hl:
        c.draw_text(line, inner_x, y, 4, INK)
        y += 34
    sl = fit_check("lead summary",
                   wrap(lead["summary"], 3, inner_w), 3)
    y += 14
    for line in sl:
        c.draw_text(line, inner_x, y, 3, SLATE)
        y += 28
    if y - 7 > ly + lh - 40:
        FIT_WARNINGS.append("fit: lead summary runs into waves")
    wave_y = ly + lh - 34
    c.wave(inner_x, lx + lw - 24, wave_y, 5, 0.0, TEAL)
    c.wave(inner_x, lx + lw - 24, wave_y + 10, 5, 1.1, TEAL)
    c.wave(inner_x, lx + lw - 24, wave_y + 20, 5, 2.2, TEAL)

    # --- story cards ---------------------------------------------------
    stories = data["stories"]
    positions = [(28, 440), (532, 440), (28, 648), (532, 648)]
    for story, (cx, cy) in zip(stories, positions):
        cw, ch = 480, 192
        color = COLORS.get(story.get("color", "navy"), NAVY)
        c.rect(cx, cy, cw, ch, WHITE)
        c.rect(cx, cy, cw, 1, BORDER)
        c.rect(cx, cy + ch - 1, cw, 1, BORDER)
        c.rect(cx, cy, 1, ch, BORDER)
        c.rect(cx + cw - 1, cy, 1, ch, BORDER)
        c.rect(cx, cy, cw, 6, color)
        pad = 20
        tx = cx + pad
        tw = cw - 2 * pad
        c.draw_text(story["kicker"], tx, cy + 18, 3, color)
        hl = fit_check("card headline %s" % story["kicker"],
                       wrap(story["headline"], 3, tw), 3)
        y = cy + 50
        for line in hl:
            c.draw_text(line, tx, y, 3, INK)
            y += 28
        sl = fit_check("card summary %s" % story["kicker"],
                       wrap(story["summary"], 3, tw), 2)
        y += 6
        for line in sl:
            c.draw_text(line, tx, y, 3, SLATE)
            y += 28
        if y - 7 > cy + ch - 2:
            FIT_WARNINGS.append(
                "fit: card summary %s runs past card bottom" % story["kicker"])

    # --- also strip ----------------------------------------------------
    ax, ay, aw, ah = 28, 852, 968, 100
    c.rect(ax, ay, aw, ah, TEAL)
    al = fit_check("also strip",
                   wrap(data["also"], 3, aw - 40), 3)
    y = ay + 14
    for line in al:
        c.draw_text(line, ax + 20, y, 3, WHITE)
        y += 28

    # --- footer --------------------------------------------------------
    c.draw_centered(data["footer"], 968, 2, SLATE)
    return c


def draw_alphabet():
    c = Canvas(W, H, PAPER)
    c.draw_text("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 28, 40, 4, INK)
    c.draw_text("0123456789", 28, 140, 4, INK)
    c.draw_text(".,:;!?-", 28, 240, 4, INK)
    c.draw_text("\u2014'\"()/&%+=$", 28, 340, 4, INK)
    c.draw_text("\u2022 \u00b0", 28, 440, 4, INK)
    c.draw_text("THE QUICK BROWN FOX JUMPS", 28, 560, 4, INK)
    c.draw_text("OVER THE LAZY DOG 1234567890", 28, 660, 4, INK)
    return c


# ----------------------------------------------------------------- main ---
def main(argv):
    if len(argv) >= 3 and argv[1] == "--alphabet":
        size = write_png(draw_alphabet(), argv[2])
        print("wrote %s (%d bytes)" % (argv[2], size))
        return 0
    root = Path(__file__).resolve().parent
    data = json.loads((root / "news.json").read_text(encoding="utf-8"))
    canvas = draw_front_page(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output/entry.png")
    out_path = out_dir if out_dir.endswith(".png") else os.path.join(out_dir, "entry.png")
    size = write_png(canvas, out_path)
    for warning in FIT_WARNINGS:
        print(warning, file=sys.stderr)
    print("wrote %s (%d bytes)" % (out_path, size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
