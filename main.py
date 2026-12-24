#!/usr/bin/env python3
"""
Rainy Cat — Tokens & Prompts
A programmatic shopfront illustration (600x800 portrait).

Pure standard library: the scene is rasterised by hand into an RGB buffer
at 2x supersampling, box-downsampled for anti-aliasing, and written as a
PNG with zlib + struct. No image assets, no fonts, no third-party code.
The shop sells fresh AI tokens and prompt scrolls; the building itself
says so: a gold token coin in the gable, token jars and scrolls in the
window, a cat clerk behind the counter, cat ears on an umbrella roof,
and rain puddles on the pavement.
"""

import math
import os
import struct
import zlib

W, H = 600, 800          # final portrait size required by the brief
SS = 2                   # supersampling factor
CW, CH = W * SS, H * SS  # canvas size

# ---------------------------------------------------------------- palette
def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (0, 2, 4))

INK      = C("1b2340")   # deep navy outlines
SKY_TOP  = C("14224d")
SKY_BOT  = C("2e5f7a")
MOON     = C("ffe9a8")
STAR     = C("cfe8ff")
FACADE   = C("f6e3c2")   # warm cream plaster
FACADE_D = C("e8c99a")
TRIM     = C("0f766e")   # teal trim
TRIM_D   = C("0b5751")
CORAL    = C("ef6461")
CORAL_D  = C("c94a4e")
CREAM    = C("fff6e5")
GOLD     = C("f6b73c")
GOLD_D   = C("c9821e")
GOLD_L   = C("ffd873")
GLASS    = C("ffd98a")   # warm lit window
GLASS_D  = C("f2a65a")
WOOD     = C("7a4a2b")
WOOD_D   = C("5b3520")
PAVE     = C("3d4a6b")
PAVE_D   = C("2c3752")
PUDDLE   = C("7fb6d9")
PINK     = C("ff8fab")
NEON     = C("ff5d8f")
MINT     = C("7fe0c3")
CAT      = C("2b2f4a")
CAT_L    = C("454b73")
LEAF     = C("2e9e6b")
LEAF_D   = C("1f7350")
PAPER    = C("fff3d6")
WHITE    = C("ffffff")

buf = bytearray(CW * CH * 3)


def blend(dst, src, a):
    return tuple(int(dst[i] + (src[i] - dst[i]) * a) for i in range(3))


def put(x, y, col, alpha=1.0):
    """Plot one supersampled pixel (canvas coordinates)."""
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        else:
            buf[i] = int(buf[i] + (col[0] - buf[i]) * alpha)
            buf[i + 1] = int(buf[i + 1] + (col[1] - buf[i + 1]) * alpha)
            buf[i + 2] = int(buf[i + 2] + (col[2] - buf[i + 2]) * alpha)


def rect(x, y, w, h, col, alpha=1.0):
    """Filled rectangle in logical (600x800) coordinates."""
    x0, y0 = int(round(x * SS)), int(round(y * SS))
    x1, y1 = int(round((x + w) * SS)), int(round((y + h) * SS))
    for yy in range(max(0, y0), min(CH, y1)):
        base = yy * CW * 3
        for xx in range(max(0, x0), min(CW, x1)):
            i = base + xx * 3
            if alpha >= 1.0:
                buf[i], buf[i + 1], buf[i + 2] = col
            else:
                buf[i] = int(buf[i] + (col[0] - buf[i]) * alpha)
                buf[i + 1] = int(buf[i + 1] + (col[1] - buf[i + 1]) * alpha)
                buf[i + 2] = int(buf[i + 2] + (col[2] - buf[i + 2]) * alpha)


def rrect(x, y, w, h, r, col, alpha=1.0):
    """Rounded rectangle."""
    x0, y0 = int(math.floor(x * SS)), int(math.floor(y * SS))
    x1, y1 = int(math.ceil((x + w) * SS)), int(math.ceil((y + h) * SS))
    for yy in range(max(0, y0), min(CH, y1)):
        ly = yy / SS
        for xx in range(max(0, x0), min(CW, x1)):
            lx = xx / SS
            cx = min(max(lx, x + r), x + w - r)
            cy = min(max(ly, y + r), y + h - r)
            if (lx - cx) ** 2 + (ly - cy) ** 2 <= r * r:
                put(xx, yy, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS) + 1
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS) + 1
    for yy in range(max(0, y0), min(CH, y1)):
        ly = (yy / SS - cy) / ry
        for xx in range(max(0, x0), min(CW, x1)):
            lx = (xx / SS - cx) / rx
            if lx * lx + ly * ly <= 1.0:
                put(xx, yy, col, alpha)


def circle(cx, cy, r, col, alpha=1.0):
    ellipse(cx, cy, r, r, col, alpha)


def ring(cx, cy, r, width, col, alpha=1.0):
    x0, x1 = int((cx - r) * SS), int((cx + r) * SS) + 1
    y0, y1 = int((cy - r) * SS), int((cy + r) * SS) + 1
    inner = max(0.0, r - width)
    for yy in range(max(0, y0), min(CH, y1)):
        for xx in range(max(0, x0), min(CW, x1)):
            d = math.hypot(xx / SS - cx, yy / SS - cy)
            if inner <= d <= r:
                put(xx, yy, col, alpha)


def poly(points, col, alpha=1.0):
    """Filled polygon (even-odd scanline)."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS) + 1
    n = len(points)
    for yy in range(max(0, y0), min(CH, y1)):
        ly = yy / SS
        nodes = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= ly < y2p) or (y2p <= ly < y1p):
                nodes.append(x1 + (ly - y1p) / (y2p - y1p) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            xa, xb = int(nodes[i] * SS), int(nodes[i + 1] * SS)
            for xx in range(max(0, xa), min(CW, xb)):
                put(xx, yy, col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col, alpha)


def arc(cx, cy, r, a0, a1, width, col, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * r * SS))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, col, alpha)


# ------------------------------------------------------------ pixel font
# 5x7 glyphs, '#' = ink. Only the letters this shopfront needs.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    " ": ["....."] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, cx, y, scale, col, shadow=None):
    """Draw centred pixel text; (cx, y) = centre-x, top."""
    x = cx - text_width(s, scale) / 2
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, px in enumerate(row):
                if px == "#":
                    if shadow:
                        rect(x + col_i * scale + scale * 0.35,
                             y + row_i * scale + scale * 0.35,
                             scale, scale, shadow)
                    rect(x + col_i * scale, y + row_i * scale,
                         scale, scale, col)
        x += 6 * scale


# ------------------------------------------------------------ scene parts
def sky():
    for yy in range(CH):
        t = yy / CH
        col = blend(SKY_TOP, SKY_BOT, min(1.0, t * 1.25))
        base = yy * CW * 3
        row = bytes(col) * CW
        buf[base:base + CW * 3] = row
    # stars (fixed pseudo-random scatter, deterministic)
    seed = 1234567
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 600
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 300
        r = 1.2 if seed % 5 else 2.0
        circle(x, y, r, STAR, 0.75)
    # crescent moon, top left (clear of the chimney bubbles)
    circle(74, 74, 32, MOON)
    circle(92, 62, 28, blend(SKY_TOP, SKY_BOT, 0.18))
    circle(52, 118, 3, STAR)
    # distant rooftops silhouettes
    sil = C("1d2c52")
    poly([(0, 300), (0, 210), (38, 178), (76, 210), (76, 300)], sil)
    poly([(524, 300), (524, 196), (562, 164), (600, 196), (600, 300)], sil)
    for (x, y) in [(24, 232), (48, 256), (548, 220), (570, 248)]:
        rect(x, y, 9, 12, GLASS, 0.85)


def pavement():
    rect(0, 668, 600, 132, PAVE)
    rect(0, 668, 600, 8, PAVE_D)
    # cobble rows
    for row, y in enumerate(range(692, 800, 26)):
        offset = 30 if row % 2 else 0
        for x in range(-30 + offset, 620, 60):
            rrect(x + 3, y, 54, 20, 8, blend(PAVE, PAVE_D, 0.45))
    # warm light spill from the shop
    ellipse(300, 706, 235, 34, GLASS, 0.20)
    ellipse(300, 700, 170, 24, GLASS, 0.18)
    # wet-pavement reflections: smeared vertical streaks of the shop's
    # own colours (window gold, awning coral/cream, door teal, neon
    # pink/mint), broken into dashes so the light spill reads as a
    # rainy reflection instead of an empty grey oval
    # Mostly warm window-gold with only a few accent colours, drawn as
    # thin, elongated, downward-fading dashes with a slight sideways
    # wobble per segment (rain ripples) -- equal-width opaque blocks
    # read as confetti rather than reflections on wet stone.
    streaks = [(158, GOLD_L), (196, GOLD), (232, CREAM), (266, GOLD_L),
               (300, NEON), (332, GOLD_L), (366, GOLD), (400, CORAL),
               (434, MINT), (462, GOLD_L)]
    for i, (x, col) in enumerate(streaks):
        y = 688 + (i % 3) * 4
        for seg, h in enumerate((24, 15, 9)):
            wobble = (2 if seg % 2 else -2) * seg
            rrect(x + wobble, y, 8 - seg * 2, h, 3, col, 0.22 - seg * 0.065)
            y += h + 5
    # puddles with neon reflections
    ellipse(128, 742, 66, 13, PUDDLE, 0.75)
    ellipse(470, 758, 78, 14, PUDDLE, 0.75)
    ellipse(300, 782, 52, 9, PUDDLE, 0.55)
    for (x, y, w, col) in [(96, 740, 44, NEON), (110, 747, 30, GOLD_L),
                           (436, 756, 52, MINT), (452, 764, 34, NEON),
                           (278, 780, 36, GOLD_L)]:
        rrect(x, y, w, 4, 2, col, 0.65)


def building_shell():
    # soft shadow
    ellipse(300, 682, 232, 20, INK, 0.35)
    # main facade
    rrect(96, 196, 408, 482, 14, FACADE)
    # side shading + brick hints
    rect(96, 196, 26, 482, FACADE_D, 0.55)
    rect(478, 196, 26, 482, FACADE_D, 0.55)
    for y in range(232, 660, 34):
        for x in range(118, 486, 46):
            rect(x + (23 if (y // 34) % 2 else 0), y, 22, 3, FACADE_D, 0.5)
    # plinth
    rrect(88, 648, 424, 34, 8, TRIM_D)
    rect(88, 648, 424, 7, TRIM)
    # corner pilasters
    for x in (96, 482):
        rect(x, 196, 22, 452, TRIM)
        rect(x, 196, 22, 12, TRIM_D)
        circle(x + 11, 252, 6, GOLD)


def _curved_ear(base_outer, apex, base_inner, col):
    """One cat ear with gently curved sides (quadratic Beziers)."""
    def bez(p0, p1, p2, n=10):
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0]
                        + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1]
                        + t * t * p2[1]))
        return pts
    # outer edge bows out, inner edge scoops in: a soft ear, not a wedge
    bow = -7 if base_outer[0] < apex[0] else 7
    scoop = -4 if base_inner[0] > apex[0] else 4
    mid_o = ((base_outer[0] + apex[0]) / 2 + bow, (base_outer[1] + apex[1]) / 2)
    mid_i = ((base_inner[0] + apex[0]) / 2 + scoop, (base_inner[1] + apex[1]) / 2)
    poly(bez(base_outer, mid_o, apex) + bez(apex, mid_i, base_inner), col)


def umbrella_roof():
    # Cat ears FIRST, so the canopy occludes their bases and only the
    # tips emerge from behind the umbrella (drawn after, they read as
    # big triangular stickers pasted over the stripes).
    for flip in (1, -1):  # flip=1: left ear, -1: right (mirrored in x)
        def mx(x):
            return x if flip > 0 else 600 - x
        _curved_ear((mx(124), 166), (mx(158), 54), (mx(216), 152), TRIM_D)
        _curved_ear((mx(146), 146), (mx(161), 82), (mx(198), 138), PINK)
    # umbrella canopy: scalloped half-dome
    cx, cy, rx, ry = 300, 214, 238, 118
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS)
    y0, y1 = int((cy - ry) * SS), int(cy * SS)
    for yy in range(max(0, y0), min(CH, y1)):
        for xx in range(max(0, x0), min(CW, x1)):
            lx, ly = xx / SS, yy / SS
            nx, ny = (lx - cx) / rx, (ly - cy) / ry
            if nx * nx + ny * ny <= 1.0:
                stripe = int((lx - (cx - rx)) // 59.5) % 2
                put(xx, yy, CORAL if stripe else CREAM)
    # canopy ribs + scalloped hem
    for i in range(9):
        x = cx - rx + i * (2 * rx / 8)
        line(cx, cy - ry + 6, x, cy - 4, 3, CORAL_D, 0.55)
    for i in range(8):
        x = cx - rx + (i + 0.5) * (2 * rx / 8)
        col = CORAL if i % 2 == 0 else CREAM
        ellipse(x, cy - 2, 2 * rx / 16, 15, col)
        arc(x, cy - 2, 2 * rx / 16, 0, math.pi, 3, CORAL_D, 0.6)
    line(cx - rx, cy - 4, cx + rx, cy - 4, 5, CORAL_D)
    # finial: a little gold token on top
    line(cx, cy - ry, cx, cy - ry - 22, 5, WOOD_D)
    circle(cx, cy - ry - 34, 17, GOLD)
    ring(cx, cy - ry - 34, 17, 4, GOLD_D)
    draw_text("T", cx, cy - ry - 45, 3, WOOD_D)
    # chimney with chat-bubble steam
    rect(470, 128, 30, 62, C("b5654d"))
    rect(464, 120, 42, 14, WOOD_D)
    for (x, y, r) in [(486, 104, 12), (500, 82, 16), (518, 56, 20)]:
        circle(x, y, r, WHITE, 0.9)
        poly([(x - 6, y + r - 4), (x + 8, y + r - 4), (x - 2, y + r + 10)], WHITE)
        for dx in (-r * 0.4, 0, r * 0.4):
            circle(x + dx, y, 2.6, TRIM)


def sign_board():
    # hanging sign plaque under the roof hem
    rrect(128, 222, 344, 104, 16, INK)
    rrect(136, 230, 328, 88, 12, C("232c52"))
    # neon border dots
    for x in range(148, 460, 26):
        circle(x, 238, 3.2, NEON)
        circle(x, 318, 3.2, MINT)
    draw_text("RAINY CAT", 300, 246, 6, CREAM, shadow=NEON)
    draw_text("TOKENS + PROMPTS", 300, 294, 2.6, GOLD_L)


def awning():
    # striped awning over window + door, scalloped front edge
    x0, x1, y_top, y_bot = 112, 488, 344, 392
    poly([(x0, y_bot), (x0 + 26, y_top), (x1 - 26, y_top), (x1, y_bot)], CORAL)
    stripe_w = (x1 - x0) / 10
    for i in range(10):
        if i % 2 == 1:
            sx = x0 + i * stripe_w
            poly([(sx, y_bot), (sx + stripe_w, y_bot),
                  (sx + stripe_w - 5, y_top), (sx + 5, y_top)], CREAM)
    for i in range(10):
        cx = x0 + (i + 0.5) * stripe_w
        col = CORAL if i % 2 == 0 else CREAM
        ellipse(cx, y_bot, stripe_w / 2, 13, col)
        arc(cx, y_bot, stripe_w / 2, 0, math.pi, 3, CORAL_D, 0.7)
    line(x0, y_bot, x1, y_bot, 4, CORAL_D)
    # string lights under the awning
    for i in range(13):
        x = 132 + i * 28
        y = 414 + 7 * math.sin(i / 12 * math.pi)
        line(x, 404, x, y - 6, 2, INK, 0.7)
        circle(x, y, 9, [GOLD_L, PINK, MINT][i % 3], 0.35)
        circle(x, y, 4.5, [GOLD_L, PINK, MINT][i % 3])


def token_jar(cx, cy, scale=1.0):
    """Glass jar full of gold token coins."""
    w, h = 34 * scale, 44 * scale
    rrect(cx - w / 2, cy - h / 2, w, h, 8 * scale, C("bfe6f2"), 0.85)
    for (dx, dy) in [(-8, 12), (7, 14), (-2, 4), (9, -3), (-9, -2), (1, -10)]:
        circle(cx + dx * scale, cy + dy * scale, 7 * scale, GOLD)
        ring(cx + dx * scale, cy + dy * scale, 7 * scale, 2 * scale, GOLD_D)
    rrect(cx - w / 2, cy - h / 2, w, h, 8 * scale, WHITE, 0.0)
    rect(cx - w / 2 - 2, cy - h / 2 - 7 * scale, w + 4, 8 * scale, CORAL)
    line(cx - w / 2 + 5 * scale, cy - h / 2 + 6 * scale,
         cx - w / 2 + 5 * scale, cy + h / 2 - 8 * scale, 3 * scale, WHITE, 0.8)


def scroll(cx, cy, scale=1.0):
    """A rolled prompt scroll with a ribbon."""
    w, h = 40 * scale, 30 * scale
    rrect(cx - w / 2, cy - h / 2, w, h, 5 * scale, PAPER)
    for i, dy in enumerate((-8, -2, 4)):
        rect(cx - w / 2 + 7 * scale, cy + dy * scale,
             (w - 14 * scale) * (1.0 if i < 2 else 0.6), 3 * scale, C("5b6aa8"))
    ellipse(cx - w / 2, cy, 5 * scale, h / 2, C("e8d5a8"))
    ellipse(cx + w / 2, cy, 5 * scale, h / 2, C("e8d5a8"))
    rect(cx - 3 * scale, cy - h / 2, 6 * scale, h, NEON)
    circle(cx, cy, 4.5 * scale, GOLD)


def cat_clerk(cx, cy):
    """The cat behind the counter, waving."""
    # body + apron
    ellipse(cx, cy + 44, 34, 38, CAT)
    poly([(cx - 20, cy + 22), (cx + 20, cy + 22),
          (cx + 26, cy + 78), (cx - 26, cy + 78)], MINT)
    circle(cx, cy + 48, 8, GOLD)
    ring(cx, cy + 48, 8, 2.5, GOLD_D)
    # waving arm
    line(cx + 28, cy + 30, cx + 52, cy - 8, 13, CAT)
    circle(cx + 54, cy - 12, 10, CAT)
    for dx in (-6, 0, 6):
        line(cx + 54 + dx, cy - 20, cx + 56 + dx * 1.6, cy - 30, 3.5, PINK)
    line(cx - 28, cy + 34, cx - 44, cy + 58, 13, CAT)
    circle(cx - 45, cy + 60, 9, CAT)
    # head + ears
    poly([(cx - 30, cy - 18), (cx - 34, cy - 52), (cx - 6, cy - 34)], CAT)
    poly([(cx + 30, cy - 18), (cx + 34, cy - 52), (cx + 6, cy - 34)], CAT)
    poly([(cx - 27, cy - 24), (cx - 29, cy - 44), (cx - 13, cy - 32)], PINK)
    poly([(cx + 27, cy - 24), (cx + 29, cy - 44), (cx + 13, cy - 32)], PINK)
    circle(cx, cy, 34, CAT)
    ellipse(cx, cy + 14, 17, 12, CAT_L)
    # happy closed eyes, nose, whiskers, blush
    arc(cx - 14, cy - 4, 7, math.pi * 1.08, math.pi * 1.92, 3.5, WHITE)
    arc(cx + 14, cy - 4, 7, math.pi * 1.08, math.pi * 1.92, 3.5, WHITE)
    poly([(cx - 4, cy + 8), (cx + 4, cy + 8), (cx, cy + 13)], PINK)
    arc(cx, cy + 12, 7, math.pi * 0.15, math.pi * 0.85, 3, WHITE)
    for s in (-1, 1):
        for dy in (-2, 4):
            line(cx + s * 20, cy + 10 + dy, cx + s * 40, cy + 7 + dy * 1.8,
                 2, WHITE, 0.85)
        ellipse(cx + s * 24, cy + 10, 7, 4.5, PINK, 0.75)
    # little shop cap with a token badge
    arc(cx, cy - 16, 30, math.pi * 1.02, math.pi * 1.98, 13, CORAL)
    rect(cx - 34, cy - 22, 68, 8, CORAL_D)
    circle(cx, cy - 34, 8, GOLD)
    draw_text("T", cx, cy - 39, 1.6, WOOD_D)


def shop_window():
    # arched window frame
    rrect(126, 428, 252, 224, 26, TRIM_D)
    rrect(136, 438, 232, 204, 20, GLASS)
    # interior back wall glow + shelves
    rrect(136, 438, 232, 204, 20, GLASS_D, 0.35)
    for shelf_y in (512, 574):
        rect(146, shelf_y, 212, 8, WOOD)
        rect(146, shelf_y + 8, 212, 4, WOOD_D)
    # top shelf: token jars; middle shelf: prompt scrolls + coin stack
    token_jar(176, 484, 0.95)
    token_jar(224, 484, 0.8)
    scroll(282, 492, 0.9)
    scroll(332, 492, 0.75)
    scroll(178, 552, 0.95)
    token_jar(238, 546, 0.85)
    for i in range(4):
        ellipse(300, 566 - i * 9, 20, 7, GOLD)
        ellipse(300, 563 - i * 9, 20, 7, GOLD_L)
    draw_text("T", 300, 528, 2.2, WOOD_D)
    # cat clerk behind the counter (right side of window)
    cat_clerk(322, 560)
    # counter
    rect(136, 612, 232, 30, WOOD)
    rect(136, 612, 232, 7, C("9c6638"))
    for x in range(152, 360, 34):
        rect(x, 624, 20, 3, WOOD_D, 0.7)
    # a small jar + scroll on the counter
    token_jar(172, 592, 0.62)
    scroll(216, 600, 0.62)
    # window mullions + glass shine
    rect(248, 438, 7, 204, TRIM_D)
    poly([(158, 642), (212, 438), (244, 438), (190, 642)], WHITE, 0.20)
    poly([(262, 642), (306, 470), (326, 470), (282, 642)], WHITE, 0.14)
    # flower box under the window
    rrect(140, 652, 224, 20, 6, CORAL_D)
    for x in range(158, 356, 28):
        circle(x, 650, 10, LEAF)
        circle(x + 12, 644, 8, LEAF_D)
        circle(x + 4, 642, 5.5, [PINK, GOLD_L, CORAL][(x // 28) % 3])
        circle(x + 4, 642, 2.2, WHITE)


def door():
    # door frame + door
    rrect(400, 428, 92, 224, 18, TRIM_D)
    rrect(409, 437, 74, 215, 13, TRIM)
    # arched glass with warm light and a hanging OPEN sign
    rrect(421, 452, 50, 92, 22, GLASS)
    poly([(428, 540), (452, 456), (466, 456), (442, 540)], WHITE, 0.22)
    line(446, 452, 434, 482, 2.5, WOOD_D)
    line(446, 452, 458, 482, 2.5, WOOD_D)
    rrect(420, 482, 52, 26, 6, INK)
    draw_text("OPEN", 446, 488, 2.1, MINT)
    # panels + knob + step
    rrect(421, 560, 50, 36, 8, TRIM_D)
    rrect(421, 606, 50, 36, 8, TRIM_D)
    circle(474, 556, 6, GOLD)
    ring(474, 556, 6, 2, GOLD_D)
    rrect(394, 652, 104, 16, 6, PAVE_D)
    rrect(386, 666, 120, 12, 6, blend(PAVE, PAVE_D, 0.5))
    # THE NUMBER: big brass plaque beside the door, clearly readable
    rrect(398, 392, 96, 34, 10, GOLD)
    rrect(403, 397, 86, 24, 7, GOLD_L)
    draw_text("42", 446, 399, 2.9, WOOD_D)
    circle(410, 409, 3, GOLD_D)
    circle(482, 409, 3, GOLD_D)
    # round paper lantern hanging beside the door
    line(388, 428, 388, 446, 3, INK)
    circle(388, 472, 30, GOLD_L, 0.28)
    ellipse(388, 472, 17, 24, CORAL)
    for dy in (-14, -5, 5, 14):
        arc(388, 472 + dy, 16, 0.15 * math.pi, 0.85 * math.pi, 2.5, CORAL_D, 0.8)
    rect(380, 446, 16, 6, WOOD_D)
    rect(380, 494, 16, 6, WOOD_D)
    line(388, 500, 388, 514, 3, GOLD)
    circle(388, 518, 4, GOLD)


def street_props():
    # A-frame sidewalk sign with a token coin
    poly([(24, 702), (56, 616), (88, 702)], WOOD_D)
    poly([(32, 694), (56, 630), (80, 694)], INK)
    circle(56, 658, 16, GOLD)
    ring(56, 658, 16, 4, GOLD_D)
    draw_text("T", 56, 648, 3, WOOD_D)
    rect(41, 682, 30, 4, MINT)
    # potted plants flanking the shop
    for cx in (118, 512):
        poly([(cx - 20, 676), (cx + 20, 676), (cx + 14, 646), (cx - 14, 646)], CORAL_D)
        rect(cx - 21, 640, 42, 10, CORAL)
        for dx, dy, r in [(-14, -14, 13), (0, -24, 16), (14, -14, 13), (0, -8, 13)]:
            circle(cx + dx, 640 + dy, r, LEAF if dx else LEAF_D)
        for dx, dy in [(-12, -22), (10, -30), (2, -12)]:
            circle(cx + dx, 640 + dy, 4.5, PINK)
    # a small cat silhouette sitting on the pavement, tail up
    cx, cy = 520, 716
    ellipse(cx, cy, 20, 15, CAT)
    circle(cx - 12, cy - 18, 13, CAT)
    poly([(cx - 24, cy - 24), (cx - 25, cy - 40), (cx - 12, cy - 30)], CAT)
    poly([(cx - 2, cy - 28), (cx + 1, cy - 42), (cx + 8, cy - 26)], CAT)
    arc(cx + 22, cy - 6, 20, -0.4, 1.9, 7, CAT)
    circle(cx - 16, cy - 19, 2.4, GOLD_L)


def rain():
    """Gentle rain (the 'rainy' in Rainy Cat), drawn behind the building
    so streaks never scratch across the window glass."""
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 600
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 30 + seed % 640
        line(x, y, x - 5, y + 14, 2, STAR, 0.35)


def draw():
    sky()
    pavement()
    rain()
    building_shell()
    umbrella_roof()
    sign_board()
    awning()
    shop_window()
    door()
    street_props()
    # thin frame so nothing reads as cropped
    for i in range(3):
        rect(0, i, 600, 1, INK, 0.55)
        rect(0, 799 - i, 600, 1, INK, 0.55)
        rect(i, 0, 1, 800, INK, 0.55)
        rect(599 - i, 0, 1, 800, INK, 0.55)


# ------------------------------------------------------------------- PNG
def downsample():
    """Box-downsample the supersampled buffer to 600x800."""
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * W + x) * 3
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return bytes(out)


def png_bytes(rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes(downsample())
    written = []
    # The grader reads /output/entry.png; also keep a local copy so the
    # picture can be previewed from the repository.
    for path in ("/output/entry.png", "entry.png"):
        try:
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
            written.append(path)
        except OSError:
            pass
    if not written:
        raise SystemExit("could not write entry.png anywhere")
    print(f"wrote {', '.join(written)} ({W}x{H}, {len(data)} bytes)")


if __name__ == "__main__":
    main()
