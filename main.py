"""The Daily World: Friday 27 November 2026 in one image.

Entry for the make.fun competition news-image-20261127.

The program draws a newspaper front page that sums up the world news of
Friday 27 November 2026 and writes it as a PNG to /output/entry.png (or
to $MAKEFUN_OUTPUT_DIR/entry.png when that variable is set).  It uses
only the Python standard library: the page is painted pixel by pixel
into an RGB framebuffer and encoded as a PNG with zlib.  Nothing in the
drawing reads a clock or a random source, so two runs of the program
write exactly the same bytes.

The page, top to bottom:
  * a masthead naming the paper and the date the page sums up,
  * the lead story: the Thanksgiving storm that battered the US east,
  * two half-width stories: Ukraine diplomacy and the Gulf attacks,
  * three third-width stories: the EU summit, North Korea, India,
  * an "also today" strip with three shorter items from the same day.
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------- canvas

WIDTH = 1000
HEIGHT = 1000

PAPER = (247, 243, 232)
PANEL_BG = (255, 253, 247)
INK = (26, 26, 32)
WHITE = (255, 255, 255)
NAVY = (23, 37, 84)
RED = (178, 34, 34)
BLUE = (29, 78, 216)
ORANGE = (194, 65, 12)
GOLD = (212, 160, 32)
SAFFRON = (233, 126, 34)
GREEN = (21, 101, 52)
CRIMSON = (153, 27, 27)
SLATE = (100, 116, 139)
SLATE_DARK = (71, 85, 105)
SKY = (147, 197, 253)
YELLOW = (250, 204, 21)
FLAME = (249, 115, 22)
PALE_AMBER = (254, 243, 199)
PALE_GRAY = (226, 232, 240)


class Canvas:
    """A minimal RGB raster with the primitives the page is drawn with."""

    def __init__(self, width, height, background):
        self.w = width
        self.h = height
        self.px = bytearray(background * (width * height))

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(int(x), 0)
        y0 = max(int(y), 0)
        x1 = min(int(x) + int(w), self.w)
        y1 = min(int(y) + int(h), self.h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def rect_outline(self, x, y, w, h, color, width=1):
        self.fill_rect(x, y, w, width, color)
        self.fill_rect(x, y + h - width, w, width, color)
        self.fill_rect(x, y, width, h, color)
        self.fill_rect(x + w - width, y, width, h, color)

    def fill_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(r * r - dy * dy, 0)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        for dy in range(-ry, ry + 1):
            frac = 1.0 - (dy / ry) ** 2
            dx = int(rx * math.sqrt(max(frac, 0.0)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        r = width // 2
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            if r > 0:
                self.fill_circle(x, y, r, color)
            else:
                self.set_px(x, y, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        y_lo = max(int(math.floor(min(ys))), 0)
        y_hi = min(int(math.ceil(max(ys))), self.h - 1)
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            nodes = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    nodes.append(ax + (y - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa = int(nodes[i])
                xb = int(nodes[i + 1])
                self.fill_rect(xa, y, xb - xa + 1, 1, color)


# ------------------------------------------------------------------ font
# A 5x7 pixel font.  Each glyph is seven rows; in each row the five bits
# run from the leftmost pixel (16) to the rightmost (1).

FONT = {
    " ": (0, 0, 0, 0, 0, 0, 0),
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (28, 18, 17, 17, 17, 18, 28),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 17, 25, 21, 19, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 17, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),
    "'": (4, 4, 8, 0, 0, 0, 0),
    ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 4, 8),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 6, 4, 0, 4),
    "-": (0, 0, 0, 15, 0, 0, 0),
    "+": (0, 4, 4, 14, 4, 4, 0),
    "/": (1, 2, 2, 4, 8, 8, 16),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "%": (25, 26, 2, 4, 8, 11, 19),
    "&": (12, 18, 18, 12, 21, 18, 13),
}


def text_width(text, scale):
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def draw_text(cv, x, y, text, scale, color, bold=False):
    """Draw text with its top-left corner at (x, y); returns its width."""
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (16 >> col):
                    w = scale + 1 if (bold and col < 4) else scale
                    cv.fill_rect(cx + col * scale, y + row * scale, w, scale, color)
        cx += 6 * scale
    return cx - x - scale


def draw_text_centered(cv, center_x, y, text, scale, color, bold=False):
    w = text_width(text, scale)
    return draw_text(cv, center_x - w // 2, y, text, scale, color, bold)


def draw_text_right(cv, right_x, y, text, scale, color, bold=False):
    w = text_width(text, scale)
    return draw_text(cv, right_x - w, y, text, scale, color, bold)


# ----------------------------------------------------------------- icons

def icon_storm(cv, cx, cy):
    """A storm cloud with a lightning bolt, rain and snow beneath it."""
    cv.fill_circle(cx - 34, cy - 26, 34, SLATE)
    cv.fill_circle(cx + 2, cy - 38, 42, SLATE)
    cv.fill_circle(cx + 38, cy - 24, 32, SLATE)
    cv.fill_rect(cx - 66, cy - 26, 136, 28, SLATE)
    cv.fill_rect(cx - 66, cy - 4, 136, 10, SLATE_DARK)
    bolt = [(cx + 4, cy + 2), (cx - 20, cy + 40), (cx - 2, cy + 40),
            (cx - 16, cy + 76), (cx + 24, cy + 30), (cx + 4, cy + 30),
            (cx + 20, cy + 2)]
    cv.polygon(bolt, YELLOW)
    for dx in (-52, -30, 52):
        cv.line(cx + dx, cy + 16, cx + dx - 8, cy + 34, BLUE, 3)
        cv.line(cx + dx, cy + 42, cx + dx - 8, cy + 60, BLUE, 3)
    for dx, dy in ((30, 22), (48, 44), (24, 62)):
        cv.fill_rect(cx + dx - 1, cy + dy - 6, 3, 13, SKY)
        cv.fill_rect(cx + dx - 6, cy + dy - 1, 13, 3, SKY)


def icon_dove(cv, cx, cy):
    """A white dove carrying an olive branch, on a blue disc."""
    cv.fill_circle(cx, cy, 40, BLUE)
    cv.polygon([(cx - 18, cy + 6), (cx - 34, cy - 2), (cx - 32, cy + 14),
                (cx - 16, cy + 14)], WHITE)
    cv.fill_ellipse(cx - 2, cy + 7, 21, 11, WHITE)
    cv.polygon([(cx - 4, cy + 2), (cx - 14, cy - 18), (cx + 4, cy - 12),
                (cx + 10, cy + 2)], PALE_GRAY)
    cv.fill_circle(cx + 15, cy - 6, 8, WHITE)
    cv.polygon([(cx + 21, cy - 8), (cx + 31, cy - 5), (cx + 21, cy - 2)],
               FLAME)
    cv.fill_circle(cx + 17, cy - 7, 1, INK)
    cv.line(cx + 28, cy - 4, cx + 16, cy + 8, GREEN, 2)
    cv.fill_ellipse(cx + 14, cy + 4, 5, 2, GREEN)
    cv.fill_ellipse(cx + 22, cy + 6, 5, 2, GREEN)


def icon_derrick(cv, cx, cy):
    """An oil derrick with a gas flare, on pale amber."""
    cv.fill_rect(cx - 42, cy - 42, 84, 84, PALE_AMBER)
    cv.line(cx - 22, cy + 30, cx - 6, cy - 18, INK, 3)
    cv.line(cx + 22, cy + 30, cx + 6, cy - 18, INK, 3)
    for t in range(5):
        yy = cy + 24 - t * 10
        half = 20 - t * 3
        cv.line(cx - half, yy, cx + half, yy, INK, 2)
    cv.line(cx - 17, cy + 14, cx + 12, cy - 8, INK, 1)
    cv.line(cx + 17, cy + 14, cx - 12, cy - 8, INK, 1)
    cv.fill_rect(cx - 30, cy + 30, 60, 3, INK)
    flame = [(cx, cy - 40), (cx + 8, cy - 26), (cx + 3, cy - 19),
             (cx, cy - 22), (cx - 3, cy - 19), (cx - 8, cy - 26)]
    cv.polygon(flame, FLAME)
    flame_in = [(cx, cy - 34), (cx + 4, cy - 26), (cx, cy - 21),
                (cx - 4, cy - 26)]
    cv.polygon(flame_in, YELLOW)


def star_points(cx, cy, r_out, r_in):
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def icon_eu(cv, cx, cy):
    """The EU ring of twelve gold stars on navy."""
    cv.fill_rect(cx - 21, cy - 21, 42, 42, NAVY)
    for i in range(12):
        a = -math.pi / 2 + i * math.pi / 6
        sx = cx + 13 * math.cos(a)
        sy = cy + 13 * math.sin(a)
        cv.polygon(star_points(sx, sy, 3.4, 1.4), GOLD)


def icon_missile(cv, cx, cy):
    """A missile climbing to the upper right, on pale gray."""
    cv.fill_rect(cx - 21, cy - 21, 42, 42, PALE_GRAY)
    body = [(cx + 13, cy - 15), (cx + 7, cy - 4), (cx - 3, cy + 6),
            (cx - 9, cy + 0), (cx - 2, cy - 9)]
    cv.polygon(body, CRIMSON)
    cv.polygon([(cx + 13, cy - 15), (cx + 9, cy - 7), (cx + 3, cy - 11)],
               SLATE_DARK)
    cv.polygon([(cx - 3, cy + 6), (cx - 12, cy + 8), (cx - 9, cy + 0)],
               SLATE_DARK)
    cv.polygon([(cx - 3, cy + 6), (cx - 4, cy + 15), (cx - 9, cy + 0)],
               SLATE_DARK)
    flame = [(cx - 9, cy + 4), (cx - 16, cy + 12), (cx - 5, cy + 11)]
    cv.polygon(flame, FLAME)
    for dx, dy in ((-14, 16), (-8, 18), (-18, 8)):
        cv.fill_circle(cx + dx, cy + dy, 1, SLATE)


def icon_flag_india(cv, cx, cy):
    """A tricolour flag on a pole."""
    cv.fill_rect(cx - 21, cy - 21, 42, 42, WHITE)
    cv.line(cx - 13, cy - 17, cx - 13, cy + 18, INK, 2)
    cv.fill_rect(cx - 12, cy - 17, 27, 6, SAFFRON)
    cv.fill_rect(cx - 12, cy - 11, 27, 6, WHITE)
    cv.fill_rect(cx - 12, cy - 5, 27, 6, GREEN)
    cv.fill_circle(cx + 1, cy - 8, 2, NAVY)


# ---------------------------------------------------------------- panels

def panel(cv, x, y, w, h, kicker, kicker_color, kicker_h):
    cv.fill_rect(x, y, w, h, PANEL_BG)
    cv.rect_outline(x, y, w, h, INK, 2)
    cv.fill_rect(x, y, w, kicker_h, kicker_color)
    draw_text(cv, x + 14, y + (kicker_h - 14) // 2, kicker, 2, WHITE, True)


def story_text(cv, x, y, headline, body, headline_scale, step_h, step_b):
    yy = y
    for line in headline:
        draw_text(cv, x, yy, line, headline_scale, INK, True)
        yy += step_h
    yy += 6
    for line in body:
        draw_text(cv, x, yy, line, 2, INK)
        yy += step_b
    return yy


# ------------------------------------------------------------------ page

def build_page():
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    cv.rect_outline(10, 10, WIDTH - 20, HEIGHT - 20, INK, 3)
    cv.rect_outline(18, 18, WIDTH - 36, HEIGHT - 36, INK, 1)

    # Masthead.
    draw_text(cv, 36, 24, "FRIDAY EDITION", 2, INK)
    draw_text_right(cv, 964, 24, "ONE DAY - ONE IMAGE", 2, INK)
    draw_text_centered(cv, 500, 46, "THE DAILY WORLD", 9, INK, True)
    cv.fill_rect(36, 120, 928, 4, INK)
    cv.fill_rect(36, 130, 928, 1, INK)

    # The date band: the day this page sums up, named in full.
    cv.fill_rect(36, 140, 928, 54, NAVY)
    draw_text_centered(cv, 500, 150, "FRIDAY 27 NOVEMBER 2026", 5, WHITE, True)
    draw_text_centered(cv, 500, 204, "THE WORLD'S NEWS OF ONE DAY, IN ONE IMAGE",
                       2, INK)

    # Lead story: the Thanksgiving storm in the United States.
    panel(cv, 36, 240, 928, 236, "TOP STORY - UNITED STATES - WEATHER", RED, 30)
    icon_storm(cv, 148, 372)
    story_text(cv, 272, 288,
               ["THANKSGIVING STORM", "BATTERS THE EAST"],
               ["724,000 HOMES LOSE POWER AS WIND, SNOW AND",
                "RAIN POUND THE EAST COAST; 400 FLIGHTS ARE",
                "CANCELLED, AND NEW YORK POSTPONES ITS BIG",
                "THANKSGIVING DAY PARADE UNTIL SATURDAY."],
               5, 48, 20)

    # Two half-width stories.
    panel(cv, 36, 492, 456, 238, "UKRAINE WAR - DIPLOMACY", BLUE, 26)
    icon_dove(cv, 84, 606)
    story_text(cv, 144, 534,
               ["TRUMP URGES PUTIN", "TO END THE WAR"],
               ["TRUMP SAYS PUTIN WOULD LIKE",
                "A DEAL, BUT RUSSIAN STRIKES",
                "KILL 5 AND CUT POWER ACROSS",
                "UKRAINE; ZELENSKY WARNS OF A",
                "NEW MASS STRIKE IN DAYS, AND",
                "SOLDIERS' REMAINS SWAPPED."],
               3, 30, 19)

    panel(cv, 508, 492, 456, 238, "MIDDLE EAST - ENERGY", ORANGE, 26)
    icon_derrick(cv, 556, 606)
    story_text(cv, 616, 534,
               ["GULF ON EDGE AFTER", "REFINERY ATTACK"],
               ["A SAUDI OIL REFINERY IS HIT",
                "IN A HOUTHI ATTACK, KILLING",
                "A NEPALI WORKER; A DRONE",
                "STRIKE IN KUWAIT KILLS TWO",
                "ITALIANS, AND EXPLOSIONS HIT",
                "THREE TANKERS IN HORMUZ."],
               3, 30, 19)

    # Three third-width stories.
    panel(cv, 36, 746, 300, 166, "EUROPE", NAVY, 24)
    icon_eu(cv, 285, 800)
    story_text(cv, 48, 782,
               ["EU SUMMIT ENDS", "IN DEADLOCK"],
               ["NO AGREEMENT ON THE",
                "BUDGET OR 45BN EURO",
                "LOAN FOR UKRAINE;",
                "TALKS MOVE TO DEC."],
               2, 20, 17)

    panel(cv, 350, 746, 300, 166, "NORTH KOREA", CRIMSON, 24)
    icon_missile(cv, 599, 800)
    story_text(cv, 362, 782,
               ["KIM ORDERS BIGGER", "NUCLEAR ARSENAL"],
               ["NORTH KOREA'S LEADER",
                "KIM JONG UN CALLS FOR",
                "EXPANSION OF THE",
                "NUCLEAR PROGRAMME."],
               2, 20, 17)

    panel(cv, 664, 746, 300, 166, "INDIA", SAFFRON, 24)
    icon_flag_india(cv, 913, 800)
    story_text(cv, 676, 782,
               ["INDIA OPPOSITION", "TAKES TO STREETS"],
               ["OPPOSITION PARTIES",
                "HOLD MARCHES ACROSS",
                "INDIA OVER ALLEGED",
                "ELECTION FRAUD."],
               2, 20, 17)

    # Also today: three shorter items from the same day.
    cv.fill_rect(36, 926, 928, 42, NAVY)
    draw_text_centered(cv, 500, 932,
                       "ALSO TODAY: BELGIUM OPENS EUROPE'S BIGGEST "
                       "SATELLITE FACTORY", 2, WHITE)
    draw_text_centered(cv, 500, 950,
                       "DIESEL TANKER CAPSIZES OFF IBIZA - WORLD COURT "
                       "RULES IN ROHINGYA CASE", 2, WHITE)

    draw_text_centered(cv, 500, 974,
                       "DRAWN ENTIRELY IN CODE WITH THE PYTHON STANDARD "
                       "LIBRARY", 1, INK)
    return cv


# ------------------------------------------------------------------- png

def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


def main():
    data = png_bytes(build_page())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote", path, len(data), "bytes")


if __name__ == "__main__":
    main()
