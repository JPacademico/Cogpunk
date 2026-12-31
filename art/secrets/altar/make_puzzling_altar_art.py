"""Source for the Puzzling Altar (D4), 0.102.0, 2026-12-31: the altar, its window, the five pieces of its runic drawing, the four that lie about the ruins, and the two icons. Run from the repo root:

    python -P art/secrets/altar/make_puzzling_altar_art.py [--preview FILE]

User, 2026-12-31: "add a new secret quest to the fundamental ruins area ... "puzzling altar" a interactable that opens a menu were the player have to finish off a Jigsaw puzzle of a runic drawing, but theres only one piece on the
table and the players have to find the other 4 pieces scattered arround the ruins".

The drawing is a round tablet of the ruins' own blue stone, cut into five. In its middle an eye at the neck of an hourglass; a moon on its left, a sun on its right; round it, clockwise from the top, twelve runes of the Ghedalari's
(art/secrets/make_ghedalari_script_art.py) that say: "Many nights. The Ghedalari sleep. The stone does not sleep. One song." Every cut runs through something that has to meet again: the hourglass's two ends, the moon, the sun, the
eye's lids. The five shapes are all different: a knob goes out or in on each side, and none has the same three.

Written to Content/Secrets/PuzzlingAltar/ (2x): PuzzlingAltarTile.png and _Glow (5 x 3 tiles, 4 pictures), AltarWindow.png, RunicPieces.png and _Glow (five cells of 128 + 2 px, a piece's own middle in the middle of its cell, so
that it can be turned), RunicPieceMoon/Sun/Sleep/Song.png (what is found of them), RunicDust.png, PuzzlingAltarIcon.png, KnowledgeLostInTime.png, and AltarArtData.cs with where each piece belongs and which cells of 4 px it covers.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bosses", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ascension"))
sys.path.insert(0, os.path.join(HERE, ".."))
import make_ascension_ui_art as ui  # noqa: E402
import make_ghedalari_script_art as script  # noqa: E402
from pixkit import Pix, export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Secrets/PuzzlingAltar/"
R = {k: [tuple(c) for c in v] for k, v in RAMP.items()}
BLUE, IRON, GOLD, VIOLET, STEEL = R["denim"], R["iron"], R["gilt"], R["aether"], R["steel"]
SIZE, MID, RIM = 98, 48.5, 48.6              # the tablet: its width at 1x, its middle, its radius
CELL = 64
EYE, MOON, SUN, SLEEP, SONG = range(5)       # the piece on the table; upper right, lower right, lower left, upper left, by what is written on them
NAMES = ("Eye", "Night", "Sleep", "Stone", "Song")
W, H = 280, 176                              # the window
BX, BY = 90, 95                              # the tablet's place in it
TRAY = (152, 22, 271, 145)
TEXT = (152, 152, 271, 168)
BROAD, FINE = ui.noise(21, 15.0), ui.noise(22, 4.0)


# --- the cut ---------------------------------------------------------------------------------------------------------------------------------
HUB = 19.0
K = 4.7                                      # a knob's radius
KNOBS = (                                    # (x, y, whose it is): a knob's middle lies a little beyond its own side
    (3.2, -33.5, 4), (33.5, -3.2, 2), (-3.2, 33.5, 2), (-33.5, -3.2, 3),
    (-15.8, -15.8, 0), (11.4, -11.4, 1), (15.8, 15.8, 0), (-11.4, 11.4, 3),
)


def owner(x, y):
    """Which piece a pixel of the tablet (from its middle) belongs to: 0 the hub, 1 upper right, 2 lower right, 3 lower left, 4 upper left; None outside."""
    if math.hypot(x, y) > RIM:
        return None
    for kx, ky, who in KNOBS:
        if math.hypot(x - kx, y - ky) <= K:
            return who
    if math.hypot(x, y) <= HUB:
        return 0
    return (1 if y < 0 else 2) if x > 0 else (4 if y < 0 else 3)


# --- the drawing -----------------------------------------------------------------------------------------------------------------------------
def drawing():
    """The lines, pixel by pixel: 2 bright, 1 thin."""
    m = {}

    def dot(x, y, v=2):
        q = (math.floor(x + 0.5), math.floor(y + 0.5))
        m[q] = max(v, m.get(q, 0))

    def line(x0, y0, x1, y1, v=2):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for k in range(n + 1):
            dot(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, v)

    def arc(cx, cy, r, a0, a1, v=2):
        n = int(abs(a1 - a0) * r * 1.6) + 2
        for k in range(n + 1):
            a = a0 + (a1 - a0) * k / n
            dot(cx + r * math.cos(a), cy + r * math.sin(a), v)

    c = MID
    arc(c, c, 33.6, 0, 2 * math.pi, 1)
    arc(c, c, 46.0, 0, 2 * math.pi, 1)
    for s in (-1, 1):                        # the hourglass: its two plates, the glass between them
        line(c - 14, c + s * 27, c + 14, c + s * 27)
        line(c - 12, c + s * 25, c + 12, c + s * 25, 1)
        for k in range(0, 200):
            y = 24.0 - 18.5 * k / 199
            w = 2.6 + 8.4 * math.sqrt(max(0.0, (y - 5.5) / 18.5))
            dot(c - w, c + s * y)
            dot(c + w, c + s * y)
    for px in range(SIZE):                   # by their middles, so that both halves are alike: what is left of the sand above, the heap below, a thread between
        for py in range(SIZE):
            x, y = abs(px - c), py - c
            if (px + py) % 2 == 0 and (-17 < y < -7 and x < 1.4 + 7.4 * math.sqrt((-y - 5.5) / 18.5) - 1 or 13 < y < 24.5 and x < (y - 12.5) * 0.85):
                dot(px, py, 1)
            if x < 1 and 7 < y < 13.6 and py % 2 == 0 and px < c:
                dot(px, py, 1)
    for k in range(0, 160):                  # the eye at its neck
        t = -1.0 + 2.0 * k / 159
        h = 6.4 * (1 - t * t)
        dot(c + 14.5 * t, c - h)
        dot(c + 14.5 * t, c + h)
    for px in range(SIZE):                   # its iris, a slit in it
        for py in range(SIZE):
            d = math.hypot(px - c, py - c)
            if 3.4 < d <= 4.8 or abs(px - c) < 1 and abs(py - c) < 2.6:
                dot(px, py)
    arc(c - 24, c, 6.6, math.radians(55), math.radians(305))      # the moon, lying on the left cut
    arc(c - 21.4, c, 5.6, math.radians(68), math.radians(292))
    arc(c + 24, c, 3.6, 0, 2 * math.pi)                          # the sun, on the right one
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4
        line(c + 24 + 5.6 * math.cos(a), c + 5.6 * math.sin(a), c + 24 + 7.6 * math.cos(a), c + 7.6 * math.sin(a))
    for x, y in ((-19, -20), (20, -19), (-19, 20), (19, 20)):    # a star in every corner
        for dx, dy, v in ((0, 0, 2), (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (0, 2, 1), (0, -2, 1), (2, 0, 1), (-2, 0, 1)):
            dot(c + x + dx, c + y + dy, v)
    words = ("MANY", "NIGHT", "DOT", "GHEDALARI", "SLEEP", "DOT", "STONE", "NOT", "SLEEP", "ONE", "SONG", "DOT")
    for k, word in enumerate(words):
        a = math.radians(-90 + (k // 3) * 90 + (21, 45, 69)[k % 3])
        gx, gy = round(c + 39.8 * math.cos(a) - 4), round(c + 39.8 * math.sin(a) - 5)
        for y, row in enumerate(script.RUNES[word]):
            for x, ch in enumerate(row):
                if ch in "#*":
                    dot(gx + x, gy + y)
    return m


LINES = drawing()


def pieces():
    """For each piece: its stone with the grooves (1x, a CELL wide), its lines alone, where its cell's middle lies from the tablet's."""
    out = []
    for who in range(5):
        mine = [(x, y) for x in range(SIZE) for y in range(SIZE) if owner(x - MID, y - MID) == who]
        inside = set(mine)
        x0, x1 = min(q[0] for q in mine), max(q[0] for q in mine)
        y0, y1 = min(q[1] for q in mine), max(q[1] for q in mine)
        ox, oy = (CELL - (x1 - x0 + 1)) // 2 - x0, (CELL - (y1 - y0 + 1)) // 2 - y0
        stone, glow = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0)), Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        for x, y in mine:
            v = 2.0 + (BROAD(x, y) - 0.5) * 1.5 + (FINE(x + 90, y) - 0.5) * 1.3
            left, up, right, down = ((x - 1, y) in inside, (x, y - 1) in inside, (x + 1, y) in inside, (x, y + 1) in inside)
            if not (right and down):
                i = 0                                        # the far side's edge alone is dark: put together, a cut is one line
            elif not (left and up):
                i = 4 if FINE(x * 1.4, y * 1.4) > 0.30 else 3
            elif not ((x + 2, y) in inside and (x, y + 2) in inside and (x + 1, y + 1) in inside):
                i = 1
            else:
                i = int(ui.clamp(round(v), 1, 3))
            col = BLUE[i]
            line = LINES.get((x, y), 0) if i not in (0,) else 0
            if line:
                col = VIOLET[1]
                glow.putpixel((x + ox, y + oy), (VIOLET[3] if line == 2 else VIOLET[2]) + (255,))
            elif i and LINES.get((x - 1, y - 1), 0) == 2:
                col = BLUE[max(0, i - 1)]                    # the groove's far wall, in shadow
            stone.putpixel((x + ox, y + oy), col + (255,))
        out.append((stone, glow, (CELL / 2 - ox - MID - 0.5, CELL / 2 - oy - MID - 0.5)))
    return out


def sheet(images):
    out = Image.new("RGBA", ((CELL + 1) * len(images) - 1, CELL), (0, 0, 0, 0))
    for k, im in enumerate(images):
        out.paste(im, (k * (CELL + 1), 0))
    return out


FOUND = {MOON: ("MANY", "up", "left"), SUN: ("SLEEP", "right", "up"), SLEEP: ("STONE", "down", "right"), SONG: ("SONG", "left", "down")}


def small(who):
    """A piece as it is found, small: a square of the same stone with a knob on one side and a hole in another, so that anybody sees what it is; one of its runes on it, lit."""
    word, knob, hole = FOUND[who]
    side = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
    p = Pix(20, 20)
    c = 9.5
    for x in range(20):
        for y in range(20):
            dx, dy = x - c, y - c
            inside = max(abs(dx), abs(dy)) <= 6.5
            kx, ky = side[knob]
            hx, hy = side[hole]
            inside = inside or math.hypot(dx - kx * 7.6, dy - ky * 7.6) <= 2.2
            if inside and math.hypot(dx - hx * 6.4, dy - hy * 6.4) > 1.9:
                p.put(x, y, tuple(BLUE), 3 if dx + dy < 1 else 2)
    solid = dict(p.m)
    p.outline(lit=False)
    for (x, y), (ramp, i) in solid.items():                  # the light along its upper left, inside the outline
        if p.m[(x, y)][1] and (p.m.get((x - 1, y), (0, 0))[1] == 0 or p.m.get((x, y - 1), (0, 0))[1] == 0):
            p.put(x, y, tuple(BLUE), 5 if (x + y) % 3 else 4)
        elif p.m[(x, y)][1] and (p.m.get((x + 1, y), (0, 0))[1] == 0 or p.m.get((x, y + 1), (0, 0))[1] == 0):
            p.put(x, y, tuple(BLUE), 1)
    rows = [r for r in script.RUNES[word]]
    dots = [(x, y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch in "#*"]
    x0, x1, y0, y1 = min(q[0] for q in dots), max(q[0] for q in dots), min(q[1] for q in dots), max(q[1] for q in dots)
    ox, oy = round(c - (x0 + x1) / 2.0), round(c - (y0 + y1) / 2.0)
    for x, y in dots:
        if (x + ox + 1, y + oy + 1) in p.m:
            p.put(x + ox + 1, y + oy + 1, tuple(BLUE), 0, lock=True)
    for x, y in dots:
        p.put(x + ox, y + oy, tuple(VIOLET), 3 if y < (y0 + y1) / 2.0 + 1 else 2, lock=True)
    im = p.image()
    return im.crop(im.getbbox())


# --- the altar -------------------------------------------------------------------------------------------------------------------------------
AW, AH = 40, 24


def altar():
    """The table: a thick top with the tablet's round bed in it, a waist with an hourglass cut into it, two short pillars, an iron plinth with a gold line. Lights apart: four pictures, breathing."""
    p = Pix(AW, AH)
    B, I, G = tuple(BLUE), tuple(IRON), tuple(GOLD)
    for y in range(20, 24):                                 # the plinth
        for x in range(1 if y > 21 else 3, AW - (1 if y > 21 else 3)):
            p.put(x, y, I, 3 if y in (20, 22) else 2 if x < AW * 0.6 else 1)
    for y in range(10, 20):                                 # the waist
        for x in range(9, 31):
            p.put(x, y, B, 1 if y == 10 else 3 if x < 12 else 1 if x > 27 else 2)
    for x0 in (3, 31):                                      # the pillars
        for y in range(10, 20):
            for x in range(x0, x0 + 6):
                p.put(x, y, B, 1 if y == 10 else 4 if x == x0 + 1 else 3 if x < x0 + 3 else 2 if x < x0 + 5 else 1)
    for y in range(4, 10):                                  # the top, its front face
        for x in range(0, AW):
            p.put(x, y, B, 4 if y in (4, 5) else 3 if y < 8 else 2)
    for x in range(1, AW - 1):
        p.put(x, 9, G, 5 if x < 12 else 4 if x < 26 else 3)
    for y in range(0, 6):                                   # the bed, seen from the side: a low round rim over the top
        for x in range(4, 36):
            d = math.hypot((x - 19.5) / 15.5, (y - 3.4) / 3.2)
            if d <= 1.0:
                p.put(x, y, B, 4 if d > 0.80 and y < 4 else 3 if d > 0.80 else 0)
    p.outline()
    for x in range(7, 33):                                  # the inside stays dark; what lies in it
        for y in range(2, 5):
            d = math.hypot((x - 19.5) / 15.5, (y - 3.4) / 3.2)
            if d <= 0.78:
                p.put(x, y, B, 1 if (x * 7 + y * 3) % 11 else 2, lock=True)
    for x, y in ((14, 14), (25, 14)):
        p.put(x, y, G, 5, lock=True)
    lines = []                                              # (x, y, how much it breathes)
    for s in (-1, 1):                                       # the hourglass on its waist
        for x in range(17, 23):
            lines.append((x, 14 + (s * 3 if s > 0 else -3) + (1 if s > 0 else 0), 0.2))
    for x, y in ((18, 12), (21, 12), (19, 13), (20, 13), (19, 14), (20, 14), (19, 15), (20, 15), (18, 16), (21, 16), (18, 17), (21, 17), (19, 17), (20, 17)):
        lines.append((x, y, 0.2))
    for x, y in ((5, 12), (6, 12), (5, 13), (5, 14), (6, 14), (6, 15), (5, 16), (6, 16), (33, 12), (34, 13), (33, 14), (34, 14), (33, 15), (34, 16), (33, 16)):
        lines.append((x, y, 0.7))
    for x, y in ((11, 3), (13, 2), (15, 4), (17, 3), (18, 2), (19, 3), (20, 3), (21, 4), (23, 2), (25, 3), (27, 4), (28, 3)):
        lines.append((x, y, 0.45))
    base, lights = Image.new("RGBA", (AW, AH), (0, 0, 0, 0)), []
    base.alpha_composite(p.image())
    for x, y, _ in lines:
        base.putpixel((x, y), tuple(VIOLET[0]) + (255,))
    for f in range(4):
        g = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
        for x, y, phase in lines:
            v = 0.5 + 0.5 * math.cos(2 * math.pi * (f / 4.0 - phase))
            g.putpixel((x, y), tuple(VIOLET[3] if v > 0.6 else VIOLET[2]) + (255,))
        lights.append(g)
    return base, lights


def tiled(images, columns, rows):
    """Pictures of whole tiles under each other, cut into 8 px tiles with one px between them (2x: 16 and 2)."""
    out = Image.new("RGBA", (columns * 9, rows * 9 * len(images)), (0, 0, 0, 0))
    for f, im in enumerate(images):
        for i in range(columns):
            for j in range(rows):
                out.paste(im.crop((i * 8, j * 8, i * 8 + 8, j * 8 + 8)), (i * 9, f * rows * 9 + j * 9))
    return out


# --- the window ------------------------------------------------------------------------------------------------------------------------------
def window():
    was = ui.STONE, ui.GILT, ui.BROAD, ui.FINE
    ui.STONE = BLUE[:5]
    s = ui.Sheet(W, H)
    ui.slabs(s, 0, 0, W - 1, H - 1, 7, base=1.15, wide=(22, 38), tall=16)
    for x, y, n, seed, dx, dy in ((12, 30, 9, 1, 1.0, 0.7), (140, 160, 9, 2, -1.0, -0.6), (18, 158, 8, 3, 0.9, -0.5)):
        ui.crack(s, x, y, n, seed, dx, dy)
    ui.GILT = [IRON[0], IRON[1], IRON[1], IRON[2], IRON[2], IRON[3], IRON[3], IRON[4], IRON[4], IRON[4]]
    ui.brass_frame(s, 0, 0, W - 1, H - 1)
    ui.GILT = was[1]
    for d in range(4):                                      # a thin gold line inside the iron, broken at the corners
        for x in range(12, W - 12):
            if d == 0:
                s.put(x, 5, GOLD[4])
                s.put(x, H - 6, GOLD[2])
        for y in range(12, H - 12):
            if d == 0:
                s.put(5, y, GOLD[4])
                s.put(W - 6, y, GOLD[2])
    for y in range(BY - 58, BY + 59):                       # the tablet's bed
        for x in range(BX - 58, BX + 59):
            d = math.hypot(x + 0.5 - BX, y + 0.5 - BY)
            if d > 56.5:
                continue
            n = ((x - BX) * ui.LIGHT[0] + (y - BY) * ui.LIGHT[1]) / max(1e-3, d)
            if d > 55.4:
                s.put(x, y, BLUE[0])
            elif d > 51.0:
                s.put(x, y, BLUE[int(ui.clamp(round(2.6 + n * 1.9 + (BROAD(x, y) - 0.5)), 0, 4))])
            elif d > 49.6:
                s.put(x, y, GOLD[int(ui.clamp(round(3.6 - n * 2.4), 1, 6))])
            else:
                s.put(x, y, BLUE[0] if (x * 5 + y * 3) % 17 or d > 47 else BLUE[1])
    for k in range(4):                                      # where the cuts meet the bed's rim: four notches
        a = k * math.pi / 2
        for r in (52, 53, 54):
            s.put(int(BX + r * math.cos(a)), int(BY + r * math.sin(a)), GOLD[5])
    for x0, y0, x1, y1 in (TRAY, TEXT):
        ui.slate(s, x0, y0, x1, y1)
    ui.plate(s, 92, 1, 187, 15)
    for x, y in ((3, 3), (W - 4, 3), (3, H - 4), (W - 4, H - 4)):
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if abs(dx) + abs(dy) <= 4:
                    s.put(x + dx, y + dy, IRON[int(ui.clamp(3 - (dx + dy) * 0.4, 1, 4))] if abs(dx) + abs(dy) < 4 else IRON[0])
        s.put(x, y, VIOLET[3])
        s.put(x + 1, y, VIOLET[2])
        s.put(x, y + 1, VIOLET[2])
    ui.STONE = was[0]
    return s.im


# --- the icons -------------------------------------------------------------------------------------------------------------------------------
def quest_icon():
    """The tablet in its gold rim, its eye, and one piece out of it."""
    p = Pix(16, 16)
    for x in range(16):
        for y in range(16):
            dx, dy = x - 7.5, y - 7.5
            d = math.hypot(dx, dy)
            if d > 7.7:
                continue
            if d > 6.3:
                p.put(x, y, tuple(GOLD), int(ui.clamp(round(4.5 - (dx + dy) * 0.32), 2, 7)))
            elif dx > 0.6 and dy < -0.6 and d > 3.0:
                p.put(x, y, tuple(BLUE), 0)
            else:
                p.put(x, y, tuple(BLUE), 3 if dx + dy < 0 else 2)
    p.outline()
    for x, y, i in ((4, 7, 2), (5, 6, 3), (6, 6, 3), (7, 5, 3), (8, 5, 3), (9, 6, 3), (10, 6, 3), (11, 7, 2), (4, 8, 2), (5, 9, 2), (6, 9, 3), (7, 10, 3), (8, 10, 3), (9, 9, 3), (10, 9, 2), (11, 8, 2), (7, 7, 3), (8, 7, 3), (7, 8, 3), (8, 8, 3)):
        p.put(x, y, tuple(VIOLET), i, lock=True)
    return p.image()


def node_icon():
    """The hourglass and its eye, lit."""
    p = Pix(16, 16)
    G, V = tuple(GOLD), tuple(VIOLET)
    for x in range(2, 14):
        for y, i in ((0, 6), (1, 4), (14, 5), (15, 3)):
            p.put(x, y, G, i)
    for y in range(2, 14):
        w = 1.4 + 4.0 * math.sqrt(abs(y - 7.5) / 5.5)
        for x in range(16):
            if abs(x - 7.5) <= w:
                p.put(x, y, V, 1 if abs(x - 7.5) > w - 1.2 else 0)
    p.outline()
    for y in range(4, 6):
        for x in range(5, 11):
            if (x + y) % 2 == 0:
                p.put(x, y, V, 2, lock=True)
    for x, y in ((7, 11), (8, 11), (6, 12), (7, 12), (8, 12), (9, 12), (5, 13), (6, 13), (7, 13), (8, 13), (9, 13), (10, 13)):
        p.put(x, y, V, 3 if y == 13 or x in (7, 8) else 2, lock=True)
    for x, y, i in ((4, 7, 2), (5, 6, 3), (6, 6, 3), (7, 6, 3), (8, 6, 3), (9, 6, 3), (10, 6, 3), (11, 7, 2), (5, 8, 3), (6, 8, 3), (7, 8, 3), (8, 8, 3), (9, 8, 3), (10, 8, 3), (5, 7, 0), (6, 7, 0), (9, 7, 0), (10, 7, 0), (7, 7, 3), (8, 7, 3)):
        p.put(x, y, V, i, lock=True)
    return p.image()


def dust():
    """Four small runes under each other and two motes, the altar's last."""
    rows = (("..#..", ".#.#.", "#...#", ".#.#.", "..#.."), ("#.#.#", "#.#.#", "#.#.#", "#####", "....."), ("#..#.", ".##..", "..#..", "..##.", ".#..#"), (".###.", "#...#", "..#..", "#...#", ".###."), ("..#..", ".###.", "..#..", ".....", "....."), (".....", "..#..", ".....", ".....", "....."))
    out = Image.new("RGBA", (5, 6 * len(rows) - 1), (0, 0, 0, 0))
    for k, rune in enumerate(rows):
        for y, row in enumerate(rune):
            for x, ch in enumerate(row):
                if ch == "#":
                    out.putpixel((x, k * 6 + y), tuple(VIOLET[3] if y < 3 else VIOLET[2]) + (255,))
    return out


PIECES = pieces()


def data():
    rows = ["// Written by art/secrets/altar/make_puzzling_altar_art.py: change it there.", "using Microsoft.Xna.Framework;", "", "namespace Cogpunk.Content.Secrets.PuzzlingAltar", "{",
            "\t/// <summary>The runic drawing's five pieces as they are cut: the one on the table, then upper right, lower right, lower left, upper left.</summary>", "\tpublic static class AltarArtData", "\t{",
            "\t\tpublic const int Pieces = 5, CellPx = %d, Stride = %d, WindowW = %d, WindowH = %d;" % (CELL * 2, (CELL + 1) * 2, W * 2, H * 2),
            "\t\t/// <summary>The tablet's middle, the tray and the words' panel in the window (px from its corner).</summary>",
            "\t\tpublic static readonly Point Board = new(%d, %d);" % (BX * 2, BY * 2),
            "\t\tpublic static readonly Rectangle Tray = new(%d, %d, %d, %d), Words = new(%d, %d, %d, %d);" % (TRAY[0] * 2, TRAY[1] * 2, (TRAY[2] - TRAY[0] + 1) * 2, (TRAY[3] - TRAY[1] + 1) * 2, TEXT[0] * 2, TEXT[1] * 2, (TEXT[2] - TEXT[0] + 1) * 2, (TEXT[3] - TEXT[1] + 1) * 2),
            "\t\t/// <summary>The middle of each piece's cell from the tablet's middle, px, where it belongs.</summary>",
            "\t\tpublic static readonly Point[] Home = { %s };" % ", ".join("new(%d, %d)" % (round(p[2][0] * 2), round(p[2][1] * 2)) for p in PIECES),
            "\t\t/// <summary>What each covers: a bit for every 4 x 4 px of its cell, a row a number, the leftmost column its highest bit.</summary>", "\t\tpublic static readonly uint[][] Covers = {"]
    for stone, _, _ in PIECES:
        nums = []
        for y in range(CELL // 2):
            v = 0
            for x in range(CELL // 2):
                there = sum(1 for a in range(2) for b in range(2) if stone.getpixel((x * 2 + a, y * 2 + b))[3])
                v = v << 1 | (1 if there >= 2 else 0)
            nums.append("0x%08Xu" % v)
        rows.append("\t\t\tnew uint[] { %s }," % ", ".join(nums))
    rows += ["\t\t};", "\t}", "}", ""]
    open(OUT + "AltarArtData.cs", "w", encoding="utf-8", newline="\n").write("\n".join(rows))
    print("wrote", OUT + "AltarArtData.cs")


def whole(glow=1.0):
    """The tablet put together, for the preview."""
    im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for stone, light, (ox, oy) in PIECES:
        at = (round(MID + 0.5 + ox - CELL / 2), round(MID + 0.5 + oy - CELL / 2))
        layer = Image.new("RGBA", (SIZE + CELL * 2, SIZE + CELL * 2), (0, 0, 0, 0))
        layer.alpha_composite(stone, (at[0] + CELL, at[1] + CELL))
        if glow:
            layer.alpha_composite(light, (at[0] + CELL, at[1] + CELL))
        im.alpha_composite(layer.crop((CELL, CELL, CELL + SIZE, CELL + SIZE)))
    return im


def preview(path):
    out = Image.new("RGBA", (420, 300), (30, 33, 46, 255))
    w = window()
    w.alpha_composite(whole(), (BX - 49, BY - 49))
    out.alpha_composite(w, (4, 4))
    x = 4
    for stone, light, _ in PIECES:
        out.alpha_composite(stone, (x, 184))
        out.alpha_composite(light, (x, 184))
        x += 66
    base, lights = altar()
    for f, (ax, ay) in enumerate(((290, 6), (334, 6), (376, 6), (290, 34))):
        out.alpha_composite(base, (ax, ay))
        out.alpha_composite(lights[f], (ax, ay))
    x = 292
    for who in range(1, 5):
        im = small(who)
        out.alpha_composite(im, (x, 70))
        x += im.width + 4
    out.alpha_composite(quest_icon(), (292, 100))
    out.alpha_composite(node_icon(), (316, 100))
    out.resize((out.width * 3, out.height * 3), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
        sys.exit()
    export(sheet([p[0] for p in PIECES]), OUT + "RunicPieces.png")
    export(sheet([p[1] for p in PIECES]), OUT + "RunicPieces_Glow.png")
    base, lights = altar()
    export(tiled([base] * 4, 5, 3), OUT + "PuzzlingAltarTile.png")
    export(tiled(lights, 5, 3), OUT + "PuzzlingAltarTile_Glow.png")
    export(window(), OUT + "AltarWindow.png")
    for who in range(1, 5):
        export(small(who), OUT + "RunicPiece" + NAMES[who] + ".png")
    export(dust(), OUT + "RunicDust.png")
    export(quest_icon(), OUT + "PuzzlingAltarIcon.png")
    export(node_icon(), OUT + "KnowledgeLostInTime.png")
    data()
