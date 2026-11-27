#!/usr/bin/env python3
"""Draw a newspaper front page summing up world news of Friday 27 November 2026.

Pure Python 3 standard library: a small raster canvas, a 5x7 bitmap font stored
as integer bitmasks, and a hand-written PNG encoder (zlib + struct). No network,
no randomness, no clock anywhere in the image, so two runs are byte-identical.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   -> writes out/entry.png
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024


def rgb(r, g, b):
    return bytes((r, g, b))


PAPER = rgb(248, 243, 232)   # warm newsprint
INK = rgb(22, 22, 22)       # near-black
RED = rgb(168, 30, 35)      # headline red
BLUE = rgb(31, 58, 95)      # deep blue
NAVY = rgb(18, 32, 64)      # night sky
SKY = rgb(188, 211, 232)    # pale sky
STEEL = rgb(91, 107, 125)   # building grey-blue
GREY = rgb(92, 92, 92)
LIGHT = rgb(233, 225, 205)  # panel fill
GREEN = rgb(46, 125, 50)
BROWN = rgb(122, 74, 33)
GOLD = rgb(201, 138, 27)
WAVE = rgb(47, 111, 178)
WHITE = rgb(255, 255, 255)
ORANGE = rgb(214, 106, 32)
TEAL = rgb(32, 122, 110)
DARK = rgb(52, 52, 52)      # asphalt
FLAME = rgb(232, 84, 20)    # bright flame orange
SMOKE = rgb(74, 74, 74)


# ------------------------------------------------------------- 5x7 font ----
# Each glyph is 7 rows; each row is a 5-bit integer, bit 4 = leftmost column.
# Uppercase letters, digits and punctuation only: the page is set in caps.
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),
    ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 4, 8),
    "'": (4, 4, 8, 0, 0, 0, 0),
    "-": (0, 0, 0, 14, 0, 0, 0),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "/": (1, 2, 2, 4, 8, 8, 16),
    "&": (12, 18, 20, 8, 21, 18, 13),
    "%": (25, 26, 2, 4, 8, 11, 19),
    "$": (4, 15, 20, 14, 5, 30, 4),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 6, 4, 0, 4),
    "=": (0, 0, 31, 0, 31, 0, 0),
    "+": (0, 4, 4, 31, 4, 4, 0),
    "*": (0, 21, 14, 31, 14, 21, 0),
}

BLANK = (0, 0, 0, 0, 0, 0, 0)


# ---------------------------------------------------------------- canvas ----
class Canvas:
    """A flat RGB canvas with a few vector helpers and bitmap text."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(bg * (w * h))
        self.clip = None

    def set_clip(self, x, y, w, h):
        self.clip = (x, y, w, h)

    def clear_clip(self):
        self.clip = None

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = c

    def box(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if self.clip is not None:
            cx, cy, cw, ch = self.clip
            x0 = max(x0, cx)
            y0 = max(y0, cy)
            x1 = min(x1, cx + cw)
            y1 = min(y1, cy + ch)
        if x1 <= x0 or y1 <= y0:
            return
        row = c * (x1 - x0)
        n = (x1 - x0) * 3
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.buf[i:i + n] = row

    def hline(self, x, y, w, c, thick=1):
        self.box(x, y, w, thick, c)

    def vline(self, x, y, h, c, thick=1):
        self.box(x, y, thick, h, c)

    def seg(self, x1, y1, x2, y2, c, thick=1):
        dx = x2 - x1
        dy = y2 - y1
        steps = max(abs(dx), abs(dy), 1)
        half = thick // 2
        for s in range(steps + 1):
            x = int(round(x1 + dx * s / steps))
            y = int(round(y1 + dy * s / steps))
            self.box(x - half, y - half, thick, thick, c)

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            half = math.isqrt(max(0, r * r - dy * dy))
            self.box(cx - half, cy + dy, 2 * half + 1, 1, c)

    def ring(self, cx, cy, r, c, thick=2):
        for dy in range(-r, r + 1):
            half = math.isqrt(max(0, r * r - dy * dy))
            self.box(cx - half, cy + dy, thick, 1, c)
            self.box(cx + half - thick + 1, cy + dy, thick, 1, c)
        for dx in range(-r, r + 1):
            half = math.isqrt(max(0, r * r - dx * dx))
            self.box(cx + dx, cy - half, 1, thick, c)
            self.box(cx + dx, cy + half - thick + 1, 1, thick, c)

    def triangle(self, pts, c):
        (x1, y1), (x2, y2), (x3, y3) = sorted(pts, key=lambda p: p[1])

        def edge(xa, ya, xb, yb, y):
            if yb == ya:
                return float(xa)
            return xa + (xb - xa) * (y - ya) / (yb - ya)

        for y in range(y1, y3 + 1):
            if y < y2:
                xa = edge(x1, y1, x2, y2, y)
                xb = edge(x1, y1, x3, y3, y)
            else:
                xa = edge(x2, y2, x3, y3, y)
                xb = edge(x1, y1, x3, y3, y)
            x0 = int(min(xa, xb))
            x1x = int(max(xa, xb))
            self.box(x0, y, x1x - x0 + 1, 1, c)

    # ------------------------------------------------------------ text ----
    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, x, y, s, scale, c, bold=False):
        cx = x
        extra = max(1, scale // 3) if bold else 0
        for ch in s:
            rows = FONT.get(ch, BLANK)
            for r, bits in enumerate(rows):
                for col in range(5):
                    if bits >> (4 - col) & 1:
                        self.box(cx + col * scale, y + r * scale,
                                 scale, scale, c)
                        if extra:
                            self.box(cx + col * scale + extra,
                                     y + r * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def centred(self, y, s, scale, c, bold=False):
        self.text((self.w - self.text_w(s, scale)) // 2, y, s, scale, c, bold)

    def wrap(self, s, scale, maxw):
        lines = []
        cur = ""
        for word in s.split(" "):
            trial = (cur + " " + word).strip() if cur else word
            if self.text_w(trial, scale) <= maxw:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y, s, scale, maxw, c, leading=None, bold=False):
        step = leading if leading is not None else 9 * scale
        for ln in self.wrap(s, scale, maxw):
            self.text(x, y, ln, scale, c, bold)
            y += step
        return y


# ------------------------------------------------------------ PNG writer ----
def encode_png(w, h, buf):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# --------------------------------------------------------- illustrations ----
def draw_highway_fire(cv, x, y, w, h):
    """A fuel tanker burning on a highway: the Cairo lead story."""
    cv.box(x, y, w, h, SKY)
    cv.disc(x + 42, y + 30, 18, GOLD)          # low hazy sun
    cv.disc(x + 300, y + 22, 9, WHITE)
    cv.disc(x + 326, y + 30, 6, WHITE)
    # smoke column
    for sx, sy, sr in ((x + 178, y + 26, 22), (x + 196, y + 48, 28),
                       (x + 168, y + 72, 24), (x + 200, y + 92, 30)):
        cv.disc(sx, sy, sr, SMOKE)
    # highway: asphalt band with dashed centre line
    ry = y + h - 96
    cv.box(x, ry, w, 96, DARK)
    cv.hline(x, ry, w, WHITE, 3)
    for dx in range(x + 12, x + w - 20, 44):
        cv.box(dx, ry + 46, 24, 5, WHITE)
    cv.hline(x, y + h - 8, w, WHITE, 2)
    # tanker: cylindrical tank + cab, wheels on the road
    tx, ty = x + 64, ry - 52
    cv.box(tx, ty, 190, 40, STEEL)
    cv.disc(tx, ty + 20, 20, STEEL)
    cv.disc(tx + 190, ty + 20, 20, STEEL)
    cv.box(tx + 196, ty + 6, 52, 34, RED)      # cab
    cv.box(tx + 232, ty + 12, 14, 12, SKY)     # cab window
    for wx in (tx + 34, tx + 96, tx + 158, tx + 214):
        cv.disc(wx, ry + 2, 11, INK)
        cv.disc(wx, ry + 2, 4, GREY)
    # flames licking up from the tank
    for fx, fh in ((tx + 20, 66), (tx + 70, 88), (tx + 120, 78),
                   (tx + 168, 92), (tx + 205, 60)):
        cv.triangle([(fx, ty - 6), (fx + 26, ty - 6),
                     (fx + 13, ty - 6 - fh)], FLAME)
        cv.triangle([(fx + 6, ty - 6), (fx + 20, ty - 6),
                     (fx + 13, ty - 6 - fh // 2)], GOLD)
    # a small car stopped behind, headlights on
    cx0 = x + 292
    cv.box(cx0, ry - 22, 52, 20, BLUE)
    cv.box(cx0 + 6, ry - 32, 30, 10, BLUE)
    cv.disc(cx0 + 12, ry + 2, 7, INK)
    cv.disc(cx0 + 42, ry + 2, 7, INK)
    cv.disc(cx0 + 52, ry - 16, 3, GOLD)


def draw_refinery(cv, x, y, w, h):
    """Storage tanks and a tower in flames: the Bangkok depot fire."""
    cv.box(x, y, w, h, SKY)
    cv.disc(x + w - 40, y + 18, 10, GOLD)
    # smoke
    for sx, sy, sr in ((x + 120, y + 10, 12), (x + 140, y + 22, 15),
                       (x + 116, y + 34, 11)):
        cv.disc(sx, sy, sr, SMOKE)
    gy = y + h - 16
    cv.box(x, gy, w, 16, DARK)                 # ground
    # two storage tanks
    for tx in (x + 18, x + 108):
        cv.box(tx, gy - 44, 76, 44, WHITE)
        cv.disc(tx + 38, gy - 44, 38, WHITE)
        cv.box(tx + 38 - 38, gy - 44, 76, 4, STEEL)
        cv.box(tx, gy - 30, 76, 3, STEEL)
        cv.box(tx, gy - 16, 76, 3, STEEL)
    # distillation tower with pipes
    cv.box(x + 216, gy - 66, 30, 66, STEEL)
    cv.box(x + 222, gy - 76, 18, 10, STEEL)
    cv.seg(x + 246, gy - 50, x + 276, gy - 30, STEEL, 4)
    cv.box(x + 272, gy - 34, 26, 34, GOLD)
    # flames at the foot of the tanks
    for fx, fh in ((x + 34, 34), (x + 66, 44), (x + 124, 38),
                   (x + 156, 46), (x + 226, 30)):
        cv.triangle([(fx, gy - 2), (fx + 18, gy - 2),
                     (fx + 9, gy - 2 - fh)], FLAME)


def draw_summit(cv, x, y, w, h):
    """A ring of gold stars on EU blue above a summit hall: the budget row."""
    cv.box(x, y, w, h, BLUE)
    cx, cy = x + w // 2, y + 34
    for k in range(12):
        ang = 2 * math.pi * k / 12 - math.pi / 2
        sx = int(cx + 26 * math.cos(ang))
        sy = int(cy + 26 * math.sin(ang))
        cv.disc(sx, sy, 3, GOLD)
    # summit hall: columns and a roof line
    hy = y + h - 8
    cv.box(x + 24, hy - 26, w - 48, 26, WHITE)
    cv.triangle([(x + 16, hy - 26), (x + w - 16, hy - 26),
                 (x + w // 2, hy - 38)], WHITE)
    for px in range(x + 44, x + w - 44, 44):
        cv.box(px, hy - 24, 8, 24, BLUE)


def draw_ship(cv, x, y, w, h):
    """A container ship under a big 25% badge: the tariff story."""
    cv.box(x, y, w, h, SKY)
    cv.disc(x + 34, y + 16, 12, GOLD)          # low sun
    # sea
    for wy in (y + h - 16, y + h - 6):
        for wx in range(x, x + w, 26):
            cv.disc(wx + 13, wy, 10, WAVE)
        cv.box(x, wy, w, 10, WAVE)
    # hull
    hx, hy = x + 10, y + h - 52
    cv.triangle([(hx, hy), (hx + w - 96, hy),
                 (hx + w - 116, hy + 22)], INK)
    cv.box(hx, hy, w - 96, 22, INK)
    # containers
    cv.box(hx + 8, hy - 24, 44, 24, RED)
    cv.box(hx + 56, hy - 24, 44, 24, GOLD)
    cv.box(hx + 104, hy - 24, 44, 24, BLUE)
    cv.box(hx + 152, hy - 24, 44, 24, TEAL)
    # bridge
    cv.box(hx + w - 132, hy - 42, 28, 42, WHITE)
    cv.box(hx + w - 127, hy - 37, 8, 9, INK)
    cv.box(hx + w - 115, hy - 37, 8, 9, INK)
    # the rate, in a red disc
    bx, by = x + w - 48, y + 30
    cv.disc(bx, by, 28, RED)
    cv.ring(bx, by, 28, WHITE, 2)
    cv.text(bx - 19, by - 9, "25%", 2, WHITE, bold=True)


def draw_rocket(cv, x, y, w, h):
    """A rocket climbing past a satellite: Musk, SpaceX shares, 1M satellites."""
    cv.box(x, y, w, h, NAVY)
    for sx, sy in ((x + 22, y + 14), (x + w - 26, y + 20), (x + 52, y + 36),
                   (x + w - 58, y + 48), (x + 30, y + 62)):
        cv.disc(sx, sy, 2, WHITE)
    # satellite with solar panels, upper right
    sx, sy = x + w - 66, y + 22
    cv.box(sx - 26, sy - 3, 20, 6, BLUE)
    cv.box(sx + 6, sy - 3, 20, 6, BLUE)
    cv.box(sx - 6, sy - 6, 12, 12, GOLD)
    cv.seg(sx - 6, sy, sx - 26, sy, WHITE, 1)
    cv.seg(sx + 6, sy, sx + 26, sy, WHITE, 1)
    # rocket body
    rx = x + w // 2 - 60
    ry = y + 22
    cv.box(rx, ry, 24, 46, WHITE)
    cv.triangle([(rx, ry), (rx + 24, ry), (rx + 12, ry - 16)], RED)
    cv.box(rx - 8, ry + 32, 8, 14, RED)
    cv.box(rx + 24, ry + 32, 8, 14, RED)
    cv.disc(rx + 12, ry + 22, 5, BLUE)
    # flame
    cv.triangle([(rx + 3, ry + 46), (rx + 21, ry + 46),
                 (rx + 12, ry + 64)], ORANGE)
    cv.triangle([(rx + 7, ry + 46), (rx + 17, ry + 46),
                 (rx + 12, ry + 56)], GOLD)


def draw_station(cv, x, y, w, h):
    """A space station above the Earth: the first Pakistani astronaut in orbit."""
    cv.box(x, y, w, h, NAVY)
    for sx, sy in ((x + 18, y + 12), (x + w - 24, y + 16), (x + 46, y + 28),
                   (x + w - 70, y + 40), (x + 24, y + 52)):
        cv.disc(sx, sy, 2, WHITE)
    # Earth arc along the bottom, clipped to the illustration box
    cv.set_clip(x, y, w, h)
    cv.disc(x + w // 2, y + h + 150, 190, WAVE)
    cv.disc(x + w // 2 - 60, y + h + 150, 190, BLUE)
    cv.clear_clip()
    # station: central module with two long solar wings
    cx, cy = x + w // 2, y + 34
    cv.box(cx - 58, cy - 4, 116, 8, BLUE)      # wings
    cv.box(cx - 58, cy - 4, 116, 2, WHITE)
    cv.box(cx - 14, cy - 9, 28, 18, WHITE)     # module
    cv.box(cx + 16, cy - 6, 14, 12, GOLD)      # second module
    cv.disc(cx - 20, cy, 4, RED)
    # approaching capsule, lower right
    kx, ky = x + w - 66, y + h - 30
    cv.box(kx - 10, ky - 6, 20, 12, WHITE)
    cv.triangle([(kx + 10, ky - 6), (kx + 10, ky + 6),
                 (kx + 20, ky)], RED)
    cv.disc(kx - 2, ky, 3, BLUE)


def draw_reservists(cv, x, y, w, h):
    """A Union Jack on a pole above a row of helmeted soldiers: Britain's call-up."""
    cv.box(x, y, w, h, LIGHT)
    # flag pole and Union Jack
    cv.vline(x + 26, y + 8, 56, INK, 3)
    fx, fy = x + 30, y + 8
    cv.box(fx, fy, 92, 46, BLUE)
    cv.seg(fx, fy, fx + 92, fy + 46, WHITE, 7)
    cv.seg(fx + 92, fy, fx, fy + 46, WHITE, 7)
    cv.seg(fx, fy, fx + 92, fy + 46, RED, 3)
    cv.seg(fx + 92, fy, fx, fy + 46, RED, 3)
    cv.box(fx + 40, fy, 12, 46, WHITE)
    cv.box(fx, fy + 17, 92, 12, WHITE)
    cv.box(fx + 43, fy, 6, 46, RED)
    cv.box(fx, fy + 20, 92, 6, RED)
    # row of soldiers: helmets and shoulders
    sy = y + h - 14
    for i in range(6):
        sx = x + 44 + i * 42
        cv.disc(sx, sy - 12, 8, GREEN if i % 2 == 0 else DARK)
        cv.box(sx - 11, sy - 4, 22, 10, GREEN if i % 2 == 0 else DARK)
        cv.box(sx - 11, sy - 16, 22, 4, GREEN if i % 2 == 0 else DARK)


# -------------------------------------------------------------- page ----
def story_card(cv, x, y, w, kicker, headline, standfirst, draw_fn):
    """One secondary story: kicker, headline, illustration, standfirst."""
    cv.text(x, y, kicker, 1, RED, bold=True)
    y += 16
    y = cv.para(x, y, headline, 2, w, INK, leading=20, bold=True)
    y += 6
    draw_fn(cv, x, y, w, 88)
    y += 88 + 6
    y = cv.para(x, y, standfirst, 1, w, GREY, leading=10)
    return y


def build_page():
    cv = Canvas(W, H, PAPER)

    # ---- masthead ----
    cv.hline(24, 16, W - 48, INK, 4)
    cv.centred(30, "THE WORLD", 8, INK, bold=True)
    cv.centred(96, "FRIDAY 27 NOVEMBER 2026", 2, INK, bold=True)
    cv.hline(24, 124, W - 48, INK, 3)
    cv.hline(24, 130, W - 48, INK, 1)

    # ---- summary strip ----
    cv.centred(142, "CAIRO HIGHWAY FIRE KILLS 31 - BANGKOK REFINERY BLAZE", 1, INK)
    cv.centred(156, "EU BUDGET DEADLOCK - TRUMP TARIFFS - MUSK SPACEX SHARES", 1, INK)
    cv.hline(24, 172, W - 48, INK, 2)

    # ---- lead story: Cairo tanker fire ----
    lx, lw = 24, 596
    cv.text(lx, 188, "LEAD STORY - EGYPT", 1, RED, bold=True)
    y = 206
    for ln in ("FIRE ON CAIRO", "HIGHWAY KILLS 31"):
        cv.text(lx, y, ln, 4, INK, bold=True)
        y += 36
    y += 8
    y = cv.para(lx, y,
                "A FUEL TANKER CRASH SPARKS A HUGE FIRE ON A HIGHWAY "
                "NEAR CAIRO. AT LEAST 31 PEOPLE ARE KILLED.",
                2, lw, INK, leading=20)
    y += 10
    cv.text(lx, y, "CAIRO - 27 NOVEMBER 2026", 1, GREY, bold=True)
    draw_highway_fire(cv, 644, 188, 356, 250)
    cv.text(644, 444, "A TANKER BURNS ON THE HIGHWAY", 1, GREY)
    cv.hline(24, 460, W - 48, INK, 2)

    # ---- secondary stories, two rows of three ----
    col_w = 312
    gap = 20
    xs = [24, 24 + col_w + gap, 24 + 2 * (col_w + gap)]
    row1_y = 476
    story_card(cv, xs[0], row1_y, col_w, "THAILAND - AP",
               "BANGKOK REFINERY BLAZE FORCES EVACUATIONS",
               "A HUGE FIRE AND EXPLOSION AT THE BANGCHAK OIL DEPOT IN "
               "BANGKOK INJURES SEVERAL PEOPLE. NEARBY RESIDENTS ARE "
               "TOLD TO LEAVE AND ALL UNITS SHUT.", draw_refinery)
    story_card(cv, xs[1], row1_y, col_w, "EUROPE - AP",
               "EU LEADERS DEADLOCKED OVER 1.6 TRILLION BUDGET",
               "EU LEADERS STRUGGLE TO AGREE A 1.6 TRILLION EURO BUDGET "
               "FOR 2028-2034 AND A 49 BILLION DOLLAR LOAN TO UKRAINE "
               "AT A BRUSSELS SUMMIT.", draw_summit)
    story_card(cv, xs[2], row1_y, col_w, "UNITED STATES - AP",
               "TRUMP HITS INDIA WITH 25% TARIFFS",
               "TRUMP ANNOUNCES A PROPOSED 25% TARIFF ON INDIAN GOODS "
               "AFTER SECTION 301 PROBES, AND THREATENS A 40% TARIFF "
               "AIMED AT CHINA.", draw_ship)
    cv.hline(24, 668, W - 48, INK, 1)

    row2_y = 680
    story_card(cv, xs[0], row2_y, col_w, "SPACE - AP",
               "MUSK: TWO SPACEX SHARES FOR EVERY CHILD",
               "ELON MUSK SAYS EVERY CHILD IN AMERICA WILL GET TWO "
               "SPACEX SHARES, ABOUT 18 BILLION DOLLARS. SPACEX GETS "
               "THE NOD FOR 1 MILLION SATELLITES.", draw_rocket)
    story_card(cv, xs[1], row2_y, col_w, "SPACE - AP",
               "PAKISTANI ASTRONAUT JOINS CHINESE MISSION",
               "A PAKISTANI ASTRONAUT BECOMES THE FIRST FOREIGN "
               "NATIONAL TO JOIN A CHINESE SPACE MISSION, FLYING ON "
               "SHENZHOU-24 TO THE TIANGONG STATION.", draw_station)
    story_card(cv, xs[2], row2_y, col_w, "BRITAIN - AP",
               "BRITAIN CALLS UP RESERVISTS",
               "BRITAIN CALLS UP MILITARY RESERVISTS FOR THE FIRST "
               "TIME SINCE THE COLD WAR AS THE THREAT FROM RUSSIA "
               "GROWS.", draw_reservists)
    cv.hline(24, 872, W - 48, INK, 1)

    # ---- also today: the rest of the day's news, two columns ----
    cv.text(24, 884, "ALSO TODAY", 1, RED, bold=True)
    left = [
        "EBOLA IN DR CONGO PASSES 12,000 CASES",
        "KIM VOWS TO EXPAND NUCLEAR ARSENAL",
        "NY THANKSGIVING PARADE POSTPONED BY STORM",
        "GUKESH DRAWS GAME 2 WITH SINDAROV",
        "RAMAPHOSA WINS COURT BID OVER IMPEACHMENT REPORT",
        "HOUTHIS TARGET SAUDI RED SEA PORTS",
    ]
    right = [
        "ISRAELI STRIKE KILLS HAMAS OFFICIAL AND FAMILY",
        "NVIDIA HALTS SERVER SHIPMENTS TO 4 ASIAN STATES",
        "INDONESIA MINE RESCUE AFTER 13 DEATHS",
        "SINNER OUT OF AUSTRALIAN OPEN 2027 WITH KNEE INJURY",
        "VANCE SPENDS THANKSGIVING WITH US TROOPS",
    ]
    yy = 900
    for item in left:
        cv.text(24, yy, "- " + item, 1, INK)
        yy += 11
    yy = 900
    for item in right:
        cv.text(524, yy, "- " + item, 1, INK)
        yy += 11

    # ---- footer ----
    cv.hline(24, 980, W - 48, INK, 2)
    cv.centred(990, "ALL STORIES REPORTED 26-27 NOVEMBER 2026", 1, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build_page()
    data = encode_png(W, H, cv.buf)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
