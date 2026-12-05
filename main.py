#!/usr/bin/env python3
"""Sunday World — one-page newspaper front page for 6 December 2026.

Pure stdlib Python: renders news.png (1024x1024) with an embedded 5x7
bitmap font and a hand-written PNG encoder. No network, no timestamps,
no randomness: two runs produce byte-identical output.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- font ---
# 5x7 bitmap font. Each glyph is 7 rows of 5 bits ("1" = ink).
FONT = {
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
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
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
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
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "^": ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "`": ("01000", "00100", "00010", "00000", "00000", "00000", "00000"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "10110", "11001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "{": ("00010", "00100", "00100", "01110", "00100", "00100", "00010"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "}": ("01000", "00100", "00100", "01110", "00100", "00100", "01000"),
    "~": ("00000", "00000", "01101", "10010", "00000", "00000", "00000"),
}

# ------------------------------------------------------------- canvas ----
W, H = 1024, 1024
PAPER = (247, 243, 234)
INK = (26, 26, 26)
RED = (163, 18, 18)
NAVY = (18, 58, 92)
SKY = (174, 205, 225)
SKY2 = (203, 224, 236)
SEA = (38, 84, 120)
SEA2 = (24, 62, 94)
SUN = (242, 201, 76)
SMOKE = (120, 120, 118)
DARK = (52, 52, 52)
GREY = (110, 108, 100)
LIGHT = (233, 227, 212)
GOLD = (176, 141, 60)
GREEN = (46, 110, 62)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = c
                i += 3

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        minx, maxx = min(x0, x1, x2), max(x0, x1, x2)
        miny, maxy = min(y0, y1, y2), max(y0, y1, y2)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if d == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / d
                b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / d
                cc = 1 - a - b
                if a >= 0 and b >= 0 and cc >= 0:
                    self.set(xx, yy, c)

    def text(self, s, x, y, scale, c):
        """Draw text; returns width in px."""
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT["?"])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx - x

    def text_width(self, s, scale):
        return len(s) * 6 * scale

    def text_centered(self, s, cx, y, scale, c):
        w = self.text_width(s, scale)
        return self.text(s, cx - w // 2, y, scale, c)


def wrap_text(s, max_chars):
    """Greedy word wrap; returns list of lines, each <= max_chars."""
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        elif cur:
            cur += " " + word
        else:
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(cv, s, x, y, width, scale, color, leading=None):
    """Wrapped paragraph; returns y just below the last line."""
    max_chars = max(1, width // (6 * scale))
    lh = leading if leading is not None else 9 * scale
    for line in wrap_text(s, max_chars):
        cv.text(line, x, y, scale, color)
        y += lh
    return y


# -------------------------------------------------------------- png ------
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)

# -------------------------------------------------------------- page -----
DATE = "6 December 2026"


def masthead(cv):
    cv.text_centered("THE SUNDAY WORLD", 512, 16, 5, INK)
    cv.hline(36, 58, 952, INK, 3)
    cv.hline(36, 63, 952, INK, 1)
    cv.text_centered("SUNDAY 6 DECEMBER 2026", 512, 72, 2, RED)
    cv.text_centered("One page. Six stories. The world as it stood this Sunday.",
                     512, 96, 2, INK)
    cv.hline(36, 120, 952, INK, 2)


def lead_scene(cv, x, y, w, h):
    """Strait of Hormuz: sky, sun, sea, two tankers, smoke, a jet."""
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + h // 3, w, h - h // 3, SKY2)
    cv.circle(x + w - 70, y + 42, 26, SUN)
    cv.circle(x + w - 70, y + 42, 18, (250, 214, 110))
    # jet silhouette
    jx, jy = x + 90, y + 52
    cv.triangle(jx, jy, jx + 52, jy + 7, jx, jy + 14, DARK)
    cv.triangle(jx + 12, jy + 2, jx + 26, jy - 12, jx + 30, jy + 4, DARK)
    cv.triangle(jx + 12, jy + 12, jx + 26, jy + 26, jx + 30, jy + 10, DARK)
    # sea
    sea_y = y + int(h * 0.62)
    cv.rect(x, sea_y, w, h - int(h * 0.62), SEA)
    cv.rect(x, sea_y, w, 4, SEA2)
    for i in range(6):
        cv.hline(x + 20 + i * 88, sea_y + 26 + (i % 2) * 18, 52, SEA2, 3)
    # tanker 1 (left, burning)
    tx, ty = x + 30, sea_y - 34
    cv.rect(tx, ty, 190, 34, (38, 38, 38))
    cv.rect(tx + 130, ty - 26, 44, 26, (58, 58, 58))
    cv.rect(tx + 10, ty - 12, 30, 12, (90, 90, 90))
    cv.rect(tx, ty - 46, 8, 46, DARK)
    cv.circle(tx + 62, ty - 26, 12, SMOKE)
    cv.circle(tx + 80, ty - 40, 14, SMOKE)
    cv.circle(tx + 98, ty - 48, 8, (140, 140, 138))
    cv.circle(tx + 46, ty - 40, 9, (226, 110, 30))
    cv.circle(tx + 66, ty - 34, 12, (226, 110, 30))
    # tanker 2 (right)
    tx2, ty2 = x + w - 240, sea_y - 28
    cv.rect(tx2, ty2, 200, 28, (30, 30, 30))
    cv.rect(tx2 + 20, ty2 - 20, 36, 20, (58, 58, 58))
    cv.rect(tx2 + 150, ty2 - 10, 26, 10, (90, 90, 90))
    cv.circle(tx2 + 120, ty2 - 30, 11, SMOKE)
    cv.circle(tx2 + 136, ty2 - 44, 12, (140, 140, 138))
    # frame
    cv.rect(x, y, w, 3, INK)
    cv.rect(x, y + h - 3, w, 3, INK)
    cv.rect(x, y, 3, h, INK)
    cv.rect(x + w - 3, y, 3, h, INK)


def mini_scene(cv, x, y, w, h, kind):
    cv.rect(x, y, w, h, LIGHT)
    if kind == "mine":  # mountains over a mine
        cv.triangle(x + 8, y + h, x + 70, y + 12, x + 132, y + h, NAVY)
        cv.triangle(x + 90, y + h, x + 150, y + 26, x + 210, y + h, SEA)
        cv.rect(x + w - 70, y + h - 22, 56, 22, DARK)
        cv.circle(x + w - 42, y + h - 30, 6, GOLD)
    elif kind == "tunnel":  # tunnel mouth with fire
        cv.rect(x, y, w, h, DARK)
        cv.rect(x + w // 2 - 42, y + 14, 84, h - 14, (16, 16, 16))
        cv.circle(x + w // 2, y + h - 8, 12, (226, 110, 30))
        cv.circle(x + w // 2 - 14, y + h - 4, 8, (242, 201, 76))
        cv.circle(x + w // 2 + 16, y + h - 4, 7, (242, 201, 76))
    elif kind == "city":  # skyline under a dark sky
        cv.rect(x, y, w, h, (52, 56, 66))
        for i, bh in enumerate((34, 52, 26, 44, 30)):
            bx = x + 14 + i * 56
            cv.rect(bx, y + h - bh, 40, bh, (24, 26, 32))
            cv.rect(bx + 8, y + h - bh + 8, 6, 6, GOLD)
            cv.rect(bx + 22, y + h - bh + 20, 6, 6, GOLD)
        cv.circle(x + w - 46, y + 18, 10, (226, 110, 30))
    elif kind == "flag":  # stripes and a star
        for i in range(6):
            cv.rect(x, y + i * (h // 6), w, h // 6,
                    (178, 34, 52) if i % 2 == 0 else PAPER)
        cv.rect(x, y, w // 2, h // 2 + 8, NAVY)
        cv.circle(x + w // 4, y + h // 4, 9, PAPER)
    elif kind == "sun":  # sun over waves
        cv.rect(x, y, w, h, SKY2)
        cv.circle(x + w // 2, y + 22, 16, SUN)
        for i in range(3):
            yy = y + h - 26 + i * 9
            for j in range(4):
                xx = x + 16 + j * 68 + (i % 2) * 20
                cv.hline(xx, yy, 44, SEA, 4)
    elif kind == "chart":  # falling bars
        cv.rect(x, y, w, h, PAPER)
        cv.hline(x + 10, y + h - 10, w - 20, INK, 2)
        for i, bh in enumerate((34, 30, 24, 18, 12)):
            bx = x + 24 + i * 56
            cv.rect(bx, y + h - 10 - bh, 34, bh, RED if i > 1 else NAVY)
        cv.line(x + 24, y + 8, x + w - 24, y + h - 16, RED)


def story_card(cv, x, y, w, kicker, headline, body, source, scene):
    cv.rect(x, y, w, 3, RED)
    cv.text(kicker, x, y + 12, 2, RED)
    yy = y + 34
    for line in wrap_text(headline, max(1, w // (6 * 3))):
        cv.text(line, x, yy, 3, INK)
        yy += 24
    yy += 2
    mini_scene(cv, x, yy, w, 40, scene)
    yy += 46
    yy = para(cv, body, x, yy, w, 2, INK)
    yy += 4
    yy = para(cv, source, x, yy, w, 2, GREY)
    return yy


def draw_page():
    cv = Canvas(W, H, PAPER)
    masthead(cv)

    # ---- lead story ----
    y = 132
    cv.text("LEAD STORY  -  STRAIT OF HORMUZ", 36, y, 2, RED)
    y += 26
    cv.text("JET DOWN IN THE GULF AS", 36, y, 4, INK)
    y += 34
    cv.text("TANKERS BURN OFF THE UAE", 36, y, 4, INK)
    y += 40
    lead_scene(cv, 36, y, 560, 150)
    sx = 620
    yy = para(cv,
              "A US F-16 went down near the Strait of Hormuz on "
              "Friday and its pilot was rescued from the sea. "
              "Iran said the jet was hit by friendly fire.",
              sx, y, 368, 2, INK)
    yy += 10
    yy = para(cv,
              "Two tankers burned off Fujairah after attacks in "
              "the Gulf, and ABC News reported US strikes on "
              "Iran's Qeshm Island.",
              sx, yy, 368, 2, INK)
    yy += 10
    yy = para(cv, "Sources: ABC News, Reuters, US military - 6 Dec 2026",
              sx, yy, 368, 2, GREY)
    cv.text("Tankers burn off Fujairah. - Reuters", 36, y + 158, 2, GREY)
    y = max(y + 184, yy) + 4
    cv.hline(36, y, 952, INK, 2)

    # ---- three supporting stories ----
    y += 12
    card_w, gap = 304, 20
    tops = []
    tops.append(story_card(
        cv, 36, y, card_w, "PAKISTAN  -  BALOCHISTAN",
        "GUNMEN SEIZE MINE HOSTAGES",
        "Gunmen hit the Reko Diq mine, killing five and seizing "
        "about two dozen hostages.",
        "Sources: Reuters, AFP - 6 Dec 2026", "mine"))
    tops.append(story_card(
        cv, 36 + card_w + gap, y, card_w, "CHINA  -  FUJIAN",
        "TUNNEL FIRE KILLS 26",
        "A truck fire in a Fujian tunnel killed 26. State media "
        "said the driver was arrested.",
        "Sources: CCTV, Al Jazeera - 6 Dec 2026", "tunnel"))
    tops.append(story_card(
        cv, 36 + 2 * (card_w + gap), y, card_w, "UKRAINE  -  KYIV",
        "MISSILES HIT KYIV",
        "Russian strikes killed four in Kyiv. A blast at the "
        "Sarov nuclear centre killed five.",
        "Sources: Kyiv Post - 6 Dec 2026", "city"))
    y = max(tops) + 10
    cv.hline(36, y, 952, INK, 1)

    # ---- bottom row: justice, climate, markets ----
    y += 10
    tops = []
    tops.append(story_card(
        cv, 36, y, card_w, "USA  -  FORT HOOD",
        "ARMY READIES FIRST EXECUTION",
        "The Army prepared to execute Fort Hood gunman Nidal "
        "Hasan by firing squad on Saturday.",
        "Source: BBC - 6 Dec 2026", "flag"))
    tops.append(story_card(
        cv, 36 + card_w + gap, y, card_w, "CLIMATE  -  WORLD",
        "STRONGEST EL NINO ON RECORD",
        "The UN said this El Nino is the strongest since "
        "records began in 1950.",
        "Source: UN WMO - 6 Dec 2026", "sun"))
    tops.append(story_card(
        cv, 36 + 2 * (card_w + gap), y, card_w, "MARKETS  -  5 DEC",
        "STOCKS FALL AS AI FEARS SPREAD",
        "S&P 500 7,297 -1.47%. Nasdaq 24,187 -2.37%. Nikkei "
        "59,945 -2.70%. Gold $3,783 +0.33%.",
        "Source: market close, 5 Dec 2026", "chart"))
    y = max(tops) + 10
    cv.hline(36, y, 952, INK, 2)
    return cv, y


def main():
    cv, bottom = draw_page()
    print("page bottom y =", bottom)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if len(sys.argv) > 1:
        paths = [sys.argv[1]]
    elif os.environ.get("MAKEFUN_OUTPUT_DIR"):
        paths = [os.path.join(os.environ["MAKEFUN_OUTPUT_DIR"], "entry.png")]
    else:
        paths = [os.path.join(script_dir, "news.png")]
    sizes = []
    for p in paths:
        sizes.append((p, write_png(cv, p)))
    for p, n in sizes:
        print("wrote %s (%d bytes)" % (p, n))


if __name__ == "__main__":
    main()
