#!/usr/bin/env python3
"""THE WORLD IN ONE PAGE — Thursday, 26 November 2026.

A one-page newspaper drawn entirely by this program: Python 3.13 standard
library only, no network, no image files. The page sums up the day's world
news — the Houthi claim on Ras Tanura as the hero story, with Mumbai's 26/11
anniversary, Pakistan's first astronaut on Tiangong, Bangladesh's garment
wage rise, the Colombia hostage rescue, the Gukesh–Sindarov chess final and
Sooryavanshi's 204 off 53 balls in the panels below.

The drawing is deterministic: the same code writes the same bytes every run.
It writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png) and checks the
result against the contest limits (PNG, at most 1024x1024, at most 1 MiB).
"""

import os
import struct
import zlib

W = 1024
H = 1024
MAX_BYTES = 1048576

# --------------------------------------------------------------------------
# A 5x7 bitmap font, drawn by hand. Each glyph is seven rows of five bits.
# --------------------------------------------------------------------------
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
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
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "=": ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
}
ALIASES = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
           "\u2013": "-", "\u00b7": ".", "\u2026": "."}


def glyph(ch):
    ch = ALIASES.get(ch, ch)
    if ch == "\u2014":
        return ("00000", "00000", "00000", "11111", "00000", "00000", "00000")
    return FONT.get(ch.upper(), FONT[" "])


# --------------------------------------------------------------------------
# The canvas: an RGB framebuffer with the few shapes a newspaper needs.
# --------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, colour):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(colour) * (w * h))

    def set(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, colour, thick=1):
        self.rect(x, y, w, thick, colour)

    def vline(self, x, y, h, colour, thick=1):
        self.rect(x, y, thick, h, colour)

    def line(self, x0, y0, x1, y1, colour, thick=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.rect(x0 - thick // 2, y0 - thick // 2, thick, thick, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse(self, cx, cy, rx, ry, colour):
        if rx <= 0 or ry <= 0:
            return
        for yy in range(cy - ry, cy + ry + 1):
            span = int(rx * ((1 - ((yy - cy) / ry) ** 2) ** 0.5)) if ry else 0
            self.rect(cx - span, yy, span * 2 + 1, 1, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def ring(self, cx, cy, r, colour, thick=3):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick / 2 <= d <= r + thick / 2:
                    self.set(xx, yy, colour)

    def polygon(self, points, colour):
        ys = [p[1] for p in points]
        for yy in range(min(ys), max(ys) + 1):
            nodes = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(int(x0 + (yy - y0) / (y1 - y0) * (x1 - x0)))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(nodes[i], yy, nodes[i + 1] - nodes[i] + 1, 1, colour)

    def text(self, x, y, s, scale, colour, bold=False):
        cx = x
        for ch in s:
            rows = glyph(ch)
            for r, row in enumerate(rows):
                for c, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + c * scale, y + r * scale, scale, scale, colour)
                        if bold:
                            # The bold stroke stays inside the cell, so a bold
                            # line is exactly as wide as a plain one.
                            self.rect(cx + c * scale + max(1, scale // 3), y + r * scale,
                                      scale, scale, colour)
            cx += 6 * scale
        return cx - x

    def text_width(self, s, scale, bold=False):
        if not s:
            return 0
        return len(s) * 6 * scale - scale

    def text_centred(self, cx, y, s, scale, colour, bold=False):
        w = self.text_width(s, scale, bold)
        return self.text(cx - w // 2, y, s, scale, colour, bold)

    def text_right(self, rx, y, s, scale, colour, bold=False):
        w = self.text_width(s, scale, bold)
        return self.text(rx - w, y, s, scale, colour, bold)


def wrap(s, scale, max_width):
    words = s.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if cur and (len(trial) * 6 * scale - scale) > max_width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def lerp_colour(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------
PAPER = (247, 242, 231)
PANEL = (255, 253, 246)
INK = (20, 24, 29)
GREY = (90, 96, 104)
RED = (179, 49, 42)
BLUE = (29, 78, 137)
GOLD = (176, 124, 32)
TEAL = (18, 84, 104)

# --------------------------------------------------------------------------
# The hero scene: Ras Tanura at dusk — refinery, smoke, the sea, a tanker.
# --------------------------------------------------------------------------
def draw_hero_scene(cv, x, y, w, h):
    # Dusk sky in horizontal bands.
    top, mid, low = (38, 52, 84), (122, 96, 96), (224, 148, 74)
    for i in range(h * 3 // 5):
        t = i / (h * 3 // 5)
        c = lerp_colour(top, mid, t) if t < 0.6 else lerp_colour(mid, low, (t - 0.6) / 0.4)
        cv.hline(x, y + i, w, c)
    # Low sun.
    cv.circle(x + int(w * 0.80), y + h // 4, 36, (240, 180, 100))
    cv.circle(x + int(w * 0.80), y + h // 4, 21, (250, 205, 120))
    # Sea.
    sea_y = y + h * 3 // 5
    for i in range(sea_y, y + h):
        t = (i - sea_y) / (h - (sea_y - y))
        cv.hline(x, i, w, lerp_colour((38, 110, 128), (10, 52, 66), t))
    for i in range(26):
        wx = x + (i * 173) % w
        wy = sea_y + 12 + (i * 37) % (h - (sea_y - y) - 20)
        cv.hline(wx, wy, 26, (168, 205, 205))
    ground = y + h * 3 // 5
    # Refinery silhouette along the shore.
    sil = (24, 28, 36)
    cv.rect(x, ground - 6, int(w * 0.62), 8, sil)
    # Storage tanks.
    for tx, tw in ((30, 120), (168, 96), (282, 132)):
        cv.rect(x + tx, ground - 44, tw, 38, sil)
        cv.ellipse(x + tx + tw // 2, ground - 44, tw // 2, 8, sil)
        cv.hline(x + tx, ground - 30, tw, (52, 58, 68))
    # Distillation towers.
    for tx, th in ((448, 112), (512, 84)):
        cv.rect(x + tx, ground - th, 30, th, sil)
        for k in range(1, 5):
            cv.hline(x + tx - 5, ground - th + k * th // 5, 40, sil, 4)
    # Flare stack with its flame.
    cv.rect(x + 586, ground - 104, 8, 104, sil)
    cv.polygon([(x + 590, ground - 126), (x + 579, ground - 104),
                (x + 601, ground - 104)], (240, 132, 40))
    cv.polygon([(x + 590, ground - 118), (x + 585, ground - 104),
                (x + 595, ground - 104)], (250, 196, 84))
    # Smoke: dark puffs rising off the tank farm, drifting right, kept inside
    # the sky band so the plume never climbs over the scene's own frame.
    smoke = (30, 30, 34)
    for i, (dx, dy, r) in enumerate(((110, -62, 14), (160, -76, 18), (224, -88, 21),
                                     (300, -96, 24), (388, -102, 26), (480, -106, 28))):
        cv.ellipse(x + dx, ground + dy, r, int(r * 0.62), smoke if i % 2 == 0 else (44, 44, 50))
    cv.text(x + 18, ground + 12, "RAS TANURA", 2, (214, 232, 232))
    # The tanker, right of frame, with a fire amidships (the Hormuz scare).
    hx, hy = x + int(w * 0.66), sea_y + h // 5
    hull = (16, 20, 26)
    cv.polygon([(hx, hy), (hx + 250, hy), (hx + 226, hy + 26), (hx + 22, hy + 26)], hull)
    cv.rect(hx + 30, hy - 14, 150, 14, (196, 84, 52))
    cv.rect(hx + 196, hy - 30, 30, 30, (226, 222, 210))
    cv.rect(hx + 202, hy - 40, 6, 10, hull)
    cv.polygon([(hx + 92, hy - 44), (hx + 80, hy - 14), (hx + 106, hy - 14)], (240, 132, 40))
    cv.polygon([(hx + 93, hy - 34), (hx + 87, hy - 14), (hx + 100, hy - 14)], (250, 196, 84))
    for i, (dx, dy, r) in enumerate(((100, -62, 13), (128, -76, 17), (162, -86, 20))):
        cv.ellipse(hx + dx, hy + dy, r, int(r * 0.6), (40, 42, 48) if i % 2 == 0 else (56, 58, 64))
    cv.text(x + w - 268, y + h - 24, "STRAIT OF HORMUZ", 2, (214, 232, 232))
    # Frame the scene.
    for t in range(3):
        cv.hline(x - t, y - t, w + 2 * t, INK)
        cv.hline(x - t, y + h + t, w + 2 * t, INK)
        cv.vline(x - t, y - t, h + 2 * t, INK)
        cv.vline(x + w + t, y - t, h + 2 * t, INK)


# --------------------------------------------------------------------------
# Panel icons, drawn small and bold so they read at a glance.
# --------------------------------------------------------------------------
def icon_flame(cv, x, y, colour):
    cv.polygon([(x + 16, y), (x + 26, y + 16), (x + 30, y + 28), (x + 24, y + 40),
                (x + 8, y + 40), (x + 2, y + 28), (x + 6, y + 16)], colour)
    cv.polygon([(x + 16, y + 18), (x + 22, y + 28), (x + 20, y + 38),
                (x + 12, y + 38), (x + 10, y + 28)], (250, 196, 84))


def icon_rocket(cv, x, y, colour):
    cv.ellipse(x + 16, y + 16, 10, 16, colour)
    cv.polygon([(x + 6, y + 24), (x - 2, y + 40), (x + 8, y + 36)], colour)
    cv.polygon([(x + 26, y + 24), (x + 34, y + 40), (x + 24, y + 36)], colour)
    cv.circle(x + 16, y + 12, 4, (255, 253, 246))
    cv.polygon([(x + 12, y + 34), (x + 20, y + 34), (x + 16, y + 44)], (240, 132, 40))


def icon_coin(cv, x, y, colour):
    cv.circle(x + 18, y + 18, 17, colour)
    cv.circle(x + 18, y + 18, 12, (255, 253, 246))
    cv.text(x + 11, y + 8, "%", 3, colour)


def icon_shield(cv, x, y, colour):
    cv.polygon([(x + 18, y), (x + 34, y + 6), (x + 34, y + 20), (x + 30, y + 32),
                (x + 18, y + 42), (x + 6, y + 32), (x + 2, y + 20), (x + 2, y + 6)], colour)
    cv.line(x + 10, y + 20, x + 16, y + 27, (255, 253, 246), 3)
    cv.line(x + 16, y + 27, x + 27, y + 12, (255, 253, 246), 3)


def icon_knight(cv, x, y, colour):
    cv.polygon([(x + 26, y + 2), (x + 12, y + 6), (x + 4, y + 16), (x + 6, y + 22),
                (x + 14, y + 20), (x + 14, y + 30), (x + 10, y + 42), (x + 32, y + 42),
                (x + 32, y + 30), (x + 24, y + 26), (x + 26, y + 16), (x + 32, y + 10)],
               colour)
    cv.circle(x + 12, y + 12, 2, (255, 253, 246))


def icon_cricket(cv, x, y, colour):
    cv.polygon([(x + 20, y), (x + 27, y + 4), (x + 16, y + 30), (x + 9, y + 26)], colour)
    cv.rect(x + 13, y + 27, 6, 12, colour)
    cv.circle(x + 30, y + 34, 6, RED)
    cv.line(x + 26, y + 30, x + 34, y + 38, (255, 253, 246), 1)


ICON = {"flame": icon_flame, "rocket": icon_rocket, "coin": icon_coin,
        "shield": icon_shield, "knight": icon_knight, "cricket": icon_cricket}

# --------------------------------------------------------------------------
# The page
# --------------------------------------------------------------------------
def build_page():
    cv = Canvas(W, H, PAPER)
    m = 36                      # page margin
    right = W - m
    # --- Masthead -------------------------------------------------------
    cv.text_centred(W // 2, 22, "EST. 2026 - THE DAY, DISTILLED - ONE PAGE ONLY", 2, GREY)
    cv.text_centred(W // 2, 46, "THE WORLD IN ONE PAGE", 7, INK, bold=True)
    cv.hline(m, 106, right - m, INK, 4)
    cv.hline(m, 114, right - m, INK, 1)
    cv.text(m, 122, "THURSDAY, 26 NOVEMBER 2026", 3, INK, bold=True)
    cv.text_right(right, 122, "VOL. I - NO. 47", 3, GREY)
    cv.hline(m, 150, right - m, INK, 1)
    # --- Hero -----------------------------------------------------------
    hy = 164
    cv.text(m, hy, "GULF ESCALATION", 3, RED, bold=True)
    cv.text_right(right, hy, "THE DAY'S LEAD", 3, GREY)
    headline = ["HOUTHIS CLAIM HIT ON", "SAUDI ARABIA'S BIGGEST", "REFINERY AT RAS TANURA"]
    for i, line in enumerate(headline):
        cv.text(m, hy + 30 + i * 50, line, 6, INK, bold=True)
    draw_hero_scene(cv, m, hy + 184, right - m, 216)
    sub = ("Yemen's Houthis said their strike hit Ras Tanura, the kingdom's largest "
           "refinery. Riyadh says air defences downed four drones and confirms no "
           "hit - but satellite images show thick black smoke, and Brent leapt "
           "2.4% to $93.60 as Iran spoke of tankers hitting mines in Hormuz.")
    for i, line in enumerate(wrap(sub, 2, right - m)):
        cv.text(m, hy + 412 + i * 19, line, 2, INK)
    cv.text(m, hy + 412 + 4 * 19 + 4, "THE CLAIM IS NOT CONFIRMED - REPORTING: WIRE SERVICES, 26 NOV.",
            2, RED, bold=True)
    # --- Panels -----------------------------------------------------------
    panels = [
        ("INDIA", "MUMBAI REMEMBERS 26/11", "flame", RED,
         "The city honours the 166 killed in the 2008 attacks, 18 years on."),
        ("SPACE", "PAKISTAN FLIES TO TIANGONG", "rocket", BLUE,
         "First foreign astronaut aboard China's Tiangong space station."),
        ("ECONOMY", "GARMENT WAGES UP 36%", "coin", GOLD,
         "Minimum wage up for four million garment workers."),
        ("COLOMBIA", "20 HOSTAGES FREED", "shield", TEAL,
         "Police storm a supermarket and free 20 held for 17 hours."),
        ("CHESS", "GUKESH FACES SINDAROV", "knight", INK,
         "Gukesh defends the world crown against Sindarov in Geneva."),
        ("CRICKET", "204 OFF 53 BALLS", "cricket", RED,
         "Sooryavanshi, 15, hits 204 off 53 balls - a List A record."),
    ]
    py = hy + 508
    col_w = (right - m - 24) // 3
    row_h = 156
    for idx, (kicker, head, icon, colour, body) in enumerate(panels):
        px = m + (idx % 3) * (col_w + 12)
        pyy = py + (idx // 3) * (row_h + 8)
        cv.rect(px, pyy, col_w, row_h, PANEL)
        cv.hline(px, pyy, col_w, colour, 4)
        cv.vline(px, pyy, row_h, (214, 206, 188), 1)
        cv.vline(px + col_w - 1, pyy, row_h, (214, 206, 188), 1)
        cv.hline(px, pyy + row_h - 1, col_w, (214, 206, 188), 1)
        ICON[icon](cv, px + 12, pyy + 12, colour)
        cv.text(px + 62, pyy + 14, kicker, 3, colour, bold=True)
        cv.text(px + 62, pyy + 38, "26 NOV 2026", 2, GREY)
        for i, line in enumerate(wrap(head, 3, col_w - 24)):
            cv.text(px + 12, pyy + 58 + i * 25, line, 3, INK, bold=True)
        body_lines = wrap(body, 2, col_w - 24)
        for i, line in enumerate(body_lines[:3]):
            cv.text(px + 12, pyy + 108 + i * 16, line, 2, INK)
    # --- Footer -----------------------------------------------------------
    fy = py + 2 * row_h + 16
    cv.hline(m, fy, right - m, INK, 2)
    cv.text_centred(W // 2, fy + 8,
                    "THE WORLD IN ONE PAGE - THURSDAY 26 NOVEMBER 2026 - BRENT $93.60, UP 2.4%",
                    2, GREY)
    return cv


def encode_png(cv):
    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * stride:(yy + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    data = encode_png(build_page())
    assert len(data) <= MAX_BYTES, f"entry.png is {len(data)} bytes, over the 1 MiB cap"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print(f"wrote {path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
