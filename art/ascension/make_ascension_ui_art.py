"""Source for the Ascension Table's window and the Banned Cultist's (D4), 0.101.0, 2026-12-31. Run from the repo root:

    python -P art/ascension/make_ascension_ui_art.py [--preview FILE]

User, 2026-12-31: "ensure cool ascention table menu and tabs". The window is the altar itself seen from above: a slab of the cult's violet stone in a brass frame. A round basin is cut into it, with a channel in which a brass
cog ring turns round whatever lies in the middle; eight runes are carved round that, one lit for each improved stat, and ten small sockets, one lit for each ascension. Six plaques down the left side are the tabs, a slate on the
right carries the words. What glows (the runes, the sockets, the edge of the chosen plaque) is white here and takes the tab's colour in the game; the energy in the basin is a shader (art/effects/AscensionCircle.fx).

Everything is drawn at 1x and written 2x; the sizes and places below are the ones Content/Ascension/UI/AscensionUI.cs works with (times two).
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Ascension/UI/"
W, H = 260, 168                              # the table's window
DW, DH = 172, 96                             # the Banned Cultist's
CX, CY, BASIN = 86, 79, 52                   # the basin's middle and its lip
TAB_X, TAB_Y, TAB, TAB_STEP = 7, 19, 22, 24
PANEL = (144, 20, 252, 160)
RUNE_R, PIP_R = 34, 27
TEETH, RING_FRAMES = 24, 8

STONE = [tuple(c) for c in RAMP["rogue"]]
DARK = [tuple(c) for c in RAMP["emperor"]]
GILT = [tuple(c) for c in RAMP["gilt"]]
CLOTH = [tuple(c) for c in RAMP["witch"]]
WHITE = (255, 255, 255)
LIGHT = (-0.62, -0.78)                       # the top left


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def noise(seed, cell):
    """Smooth value noise, one number a pixel (0..1)."""
    grid = {}

    def at(ix, iy):
        key = (ix, iy)
        if key not in grid:
            grid[key] = random.Random((ix * 92821 + iy * 68917 + seed * 7919) & 0xFFFFFFFF).random()
        return grid[key]

    def f(x, y):
        gx, gy = x / cell, y / cell
        ix, iy = math.floor(gx), math.floor(gy)
        tx, ty = gx - ix, gy - iy
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = at(ix, iy) * (1 - tx) + at(ix + 1, iy) * tx
        b = at(ix, iy + 1) * (1 - tx) + at(ix + 1, iy + 1) * tx
        return a * (1 - ty) + b * ty
    return f


class Sheet:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.px = self.im.load()
        self.w, self.h = w, h

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = tuple(c) + (255,) if len(c) == 3 else tuple(c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def frame(self, x0, y0, x1, y1, lit, dark):
        for x in range(x0, x1 + 1):
            self.put(x, y0, lit)
            self.put(x, y1, dark)
        for y in range(y0, y1 + 1):
            self.put(x0, y, lit)
            self.put(x1, y, dark)
        self.put(x1, y0, dark)
        self.put(x0, y1, dark)


BROAD, FINE = noise(3, 17.0), noise(5, 4.6)


def slabs(s, x0, y0, x1, y1, seed, base=1.35, wide=(26, 40), tall=17):
    """Worn stone in courses of slabs: each a tone of its own, lit along its upper left edge, chipped at the corners."""
    rnd = random.Random(seed)
    y = y0
    row = 0
    while y <= y1:
        h = min(tall, y1 - y + 1)
        x = x0 - rnd.randrange(0, 18)
        while x <= x1:
            w = rnd.randrange(*wide)
            tone = rnd.uniform(-0.28, 0.28)
            chip = rnd.randrange(4)
            for py in range(y, y + h):
                for px in range(max(x, x0), min(x + w, x1 + 1)):
                    lx, ly = px - x, py - y
                    v = base + tone + (BROAD(px, py) - 0.5) * 1.1 + (FINE(px, py) - 0.5) * 0.9
                    if lx == 0 or ly == 0:
                        v = 0.2
                    elif lx == 1 or ly == 1:
                        v += 0.75
                    elif lx == w - 1 or ly == h - 1:
                        v -= 0.7
                    cx, cy = (lx if chip in (0, 2) else w - lx), (ly if chip in (0, 1) else h - ly)
                    if cx + cy < 5:
                        v -= 0.9
                    s.put(px, py, STONE[int(clamp(round(v), 0, 4))])
            x += w
        y += h
        row += 1


def crack(s, x, y, length, seed, dx=1.0, dy=0.5):
    rnd = random.Random(seed)
    for _ in range(length):
        s.put(int(x), int(y), STONE[0])
        s.put(int(x), int(y) + 1, STONE[3]) if rnd.random() < 0.5 else None
        x += dx * rnd.uniform(0.4, 1.2)
        y += dy * rnd.uniform(-0.6, 1.6)


def brass_frame(s, x0, y0, x1, y1, thick=5):
    """The frame: a rounded bar of brass, worn, with a groove along its middle."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = min(x - x0, y - y0, x1 - x, y1 - y)
            if d >= thick:
                continue
            side = min((x - x0, "l"), (y - y0, "t"), (x1 - x, "r"), (y1 - y, "b"))[1]
            lit = side in "lt"
            tone = {0: 0, 1: 6 if lit else 3, 2: 5 if lit else 3, 3: 2, 4: 4 if lit else 1}[d]
            v = tone + (1 if d in (1, 2) and FINE(x * 1.3, y * 1.3) > 0.66 else 0) - (1 if d in (1, 2) and BROAD(x * 1.7 + 40, y * 1.7) > 0.62 else 0)
            s.put(x, y, GILT[int(clamp(v, 0, 8))])


def cog(s, cx, cy, r, teeth, hub, ramp=GILT, turn=0.0):
    """A small cog as an ornament, a gem's bed in its hub."""
    for y in range(int(cy - r - 3), int(cy + r + 4)):
        for x in range(int(cx - r - 3), int(cx + r + 4)):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            a = (math.atan2(dy, dx) + turn) / (2 * math.pi) * teeth
            tooth = abs((a % 1.0) - 0.5) < 0.27
            edge = r + (2.2 if tooth else 0)
            if d > edge + 0.4:
                continue
            if d > edge - 0.7:
                s.put(x, y, ramp[0])
                continue
            n = (dx * LIGHT[0] + dy * LIGHT[1]) / max(1e-3, d)
            v = 4.4 + n * 2.6 if d > hub + 1 else 1.6 - n * 1.4
            if hub < d <= hub + 1:
                v = 5.4 - n * 2.4
            s.put(x, y, ramp[int(clamp(round(v), 0, 8))])


def bolt(s, x, y):
    for dx, dy, i in ((0, 0, 7), (1, 0, 5), (0, 1, 5), (1, 1, 2)):
        s.put(x + dx, y + dy, GILT[i])


RUNES = (                                    # 7 x 7, the cult's: cogs, eyes, hooks and a flame
    ("..###..", ".#...#.", "#..#..#", "#.###.#", "#..#..#", ".#...#.", "..###.."),
    ("#.....#", ".#...#.", "..#.#..", "...#...", "..#.#..", "..###..", "...#..."),
    ("...#...", "..###..", ".#.#.#.", "...#...", "...#...", ".#.#...", "..##..."),
    ("#######", "#......", "#.####.", "#.#..#.", "#.#.##.", "#.#....", "#.#####"),
    (".#...#.", ".#...#.", "..#.#..", "#..#..#", "..#.#..", ".#...#.", ".#...#."),
    ("...#...", "..#....", "..##...", ".#.#.#.", ".#..##.", "..#.#..", "...#..."),
    ("..###..", "..#.#..", "..###..", "...#...", ".#####.", "...#...", "...#..."),
    ("#..#..#", ".#.#.#.", "..###..", "###.###", "..###..", ".#.#.#.", "#..#..#"),
)


def rune_at(k):
    a = -math.pi / 2 + (k + 0.5) * 2 * math.pi / 8
    return round(CX + RUNE_R * math.cos(a)), round(CY + RUNE_R * math.sin(a))


def pip_at(k):
    a = -math.pi / 2 + (k + 0.5) * 2 * math.pi / 10
    return round(CX + PIP_R * math.cos(a)), round(CY + PIP_R * math.sin(a))


def basin(s, cx, cy, big, channel, full=True):
    """The round cut: a lip, the ring's channel, the dish with its engraved lines and the runes' and sockets' beds."""
    for y in range(cy - big - 2, cy + big + 3):
        for x in range(cx - big - 2, cx + big + 3):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > big + 1.5:
                continue
            n = (dx * LIGHT[0] + dy * LIGHT[1]) / max(1e-3, d)       # 1 where the rim faces the light from outside
            v = None
            if d > big + 0.5:
                v = 0.0
            elif d > big - 1.5:
                v = 2.6 + n * 1.9                                     # the lip, raised
            elif d > big - 3:
                v = 1.2 - n * 1.5                                     # and down into the channel
            elif d > channel:
                v = 0.25 + (FINE(x, y) > 0.72) * 0.9                  # the channel's floor
            elif d > channel - 1.5:
                v = 1.9 + n * 1.5                                     # its inner wall's edge
            else:
                v = 0.95 + (BROAD(x + 60, y) - 0.5) * 1.5 + (FINE(x, y + 40) - 0.5) * 0.9 - (1 - d / channel) * 0.4
            s.put(x, y, STONE[int(clamp(round(v), 0, 4))])
    # engraved: a star of two squares and the circle round the slot
    for k in range(8 if full else 4):
        a0 = -math.pi / 2 + k * 2 * math.pi / (8 if full else 4)
        a1 = a0 + 2 * math.pi * (3 if full else 1) / (8 if full else 4)
        r = channel - 3
        x0, y0, x1, y1 = cx + r * math.cos(a0), cy + r * math.sin(a0), cx + r * math.cos(a1), cy + r * math.sin(a1)
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for q in range(steps + 1):
            x, y = round(x0 + (x1 - x0) * q / steps), round(y0 + (y1 - y0) * q / steps)
            s.put(x, y, STONE[0])
            if s.px[x + 1, y + 1][:3] != STONE[0]:
                s.put(x + 1, y + 1, STONE[2])
    circle(s, cx, cy, channel - 3, STONE[0], STONE[3])


def circle(s, cx, cy, r, dark, lit):
    for q in range(int(r * 8)):
        a = q * 2 * math.pi / (r * 8)
        x, y = round(cx + r * math.cos(a)), round(cy + r * math.sin(a))
        s.put(x, y, dark)
        if math.cos(a) * LIGHT[0] + math.sin(a) * LIGHT[1] < -0.2:
            s.put(round(cx + (r - 1) * math.cos(a)), round(cy + (r - 1) * math.sin(a)), lit)


def bed(s, x, y, r):
    """A small round bed cut into the dish."""
    for yy in range(y - r - 1, y + r + 2):
        for xx in range(x - r - 1, x + r + 2):
            d = math.hypot(xx - x, yy - y)
            if d <= r - 0.4:
                s.put(xx, yy, STONE[0])
            elif d <= r + 0.7:
                s.put(xx, yy, STONE[3] if (xx - x) + (yy - y) > 0 else STONE[1])


def slate(s, x0, y0, x1, y1):
    """The panel for the words: smooth dark slate sunk into the stone, a brass bead round it."""
    s.frame(x0 - 3, y0 - 3, x1 + 3, y1 + 3, STONE[0], STONE[3])
    s.frame(x0 - 2, y0 - 2, x1 + 2, y1 + 2, GILT[6], GILT[2])
    s.frame(x0 - 1, y0 - 1, x1 + 1, y1 + 1, GILT[1], GILT[4])
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = min(x - x0, y - y0, x1 - x, y1 - y)
            v = 1.0 + (0.62 if (y - y0) % 7 == 3 and FINE(x * 0.35, y * 5) > 0.60 else 0) - (0.9 if d < 2 or d < 3 and (x + y) % 2 == 0 else 0)       # brushed, and quiet: it is read on
            s.put(x, y, DARK[int(clamp(round(v), 0, 3))])
    for x, y in ((x0 - 3, y0 - 3), (x1 + 2, y0 - 3), (x0 - 3, y1 + 2), (x1 + 2, y1 + 2)):
        bolt(s, x, y)


def rule(s, x0, x1, y):
    """The line under the panel's title, a small cog in its middle."""
    mid = (x0 + x1) // 2
    for x in range(x0, x1 + 1):
        fade = min(x - x0, x1 - x)
        if fade > 6 or x % 2 == 0:
            s.put(x, y, GILT[4 if fade > 14 else 2])
    for dx, dy, i in ((0, -2, 6), (-1, -1, 7), (0, -1, 6), (1, -1, 5), (-2, 0, 6), (-1, 0, 6), (0, 0, 0), (1, 0, 4), (2, 0, 3), (-1, 1, 5), (0, 1, 4), (1, 1, 3), (0, 2, 2)):
        s.put(mid + dx, y + dy, GILT[i])


def plate(s, x0, y0, x1, y1):
    """A plate of brass for a title."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            cut = (x - x0) + min(y - y0, y1 - y) < 3 or (x1 - x) + min(y - y0, y1 - y) < 3
            if cut:
                continue
            d = min(x - x0, y - y0, x1 - x, y1 - y)
            edge = d == 0 or (x - x0) + min(y - y0, y1 - y) == 3 or (x1 - x) + min(y - y0, y1 - y) == 3
            if edge:
                i = 0
            elif y == y0 + 1:
                i = 7
            elif y == y1 - 1:
                i = 1
            else:
                i = 3 - (1 if FINE(x * 0.7, y * 2.2) > 0.62 else 0) + (1 if BROAD(x * 1.4, y * 3) > 0.6 else 0) + (1 if y < y0 + 4 else 0)
            s.put(x, y, GILT[i])
    for x in (x0 + 4, x1 - 5):
        bolt(s, x, (y0 + y1) // 2)


def window():
    s = Sheet(W, H)
    slabs(s, 0, 0, W - 1, H - 1, 11)
    for x, y, n, seed, dx, dy in ((36, 24, 9, 1, 1.0, 0.7), (134, 128, 10, 2, -1.0, 0.6), (31, 139, 9, 3, 0.9, 0.5), (139, 34, 7, 4, -0.8, 0.8)):
        crack(s, x, y, n, seed, dx, dy)
    brass_frame(s, 0, 0, W - 1, H - 1)
    # the plaques' niche
    for y in range(17, 164 - 1):
        for x in range(5, 32):
            q = s.px[x, y][:3]
            i = STONE.index(q) if q in STONE else 1
            s.put(x, y, STONE[max(0, i - 1)])
    for y in range(17, 163):
        s.put(31, y, STONE[0])
        s.put(32, y, STONE[3])
    basin(s, CX, CY, BASIN, 39)
    circle(s, CX, CY, 21, STONE[0], STONE[2])
    for k in range(8):
        x, y = rune_at(k)
        bed(s, x, y, 5)
        carve(s, x - 3, y - 3, RUNES[k], STONE[2])
    for k in range(10):
        x, y = pip_at(k)
        bed(s, x, y, 2)
    slate(s, *PANEL)
    rule(s, PANEL[0] + 8, PANEL[2] - 8, PANEL[1] + 15)
    plate(s, 78, 1, 181, 15)
    for x, y in ((3, 3), (W - 4, 3), (3, H - 4), (W - 4, H - 4)):
        cog(s, x + (1 if x < 9 else -1), y + (1 if y < 9 else -1), 6, 8, 2.4)
        gem(s, x + (1 if x < 9 else -1), y + (1 if y < 9 else -1))
    return s.im


def carve(s, x, y, rows, tone):
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == "#":
                s.put(x + dx, y + dy, tone)


def gem(s, x, y):
    A = [tuple(c) for c in RAMP["aether"]]
    for dx, dy, i in ((0, -1, 3), (-1, 0, 3), (0, 0, 2), (1, 0, 1), (0, 1, 1)):
        s.put(x + dx, y + dy, A[i])


def disenchant():
    """The Banned Cultist's: a smaller slab, a crucible for the item, a trough for what comes out of it."""
    s = Sheet(DW, DH)
    slabs(s, 0, 0, DW - 1, DH - 1, 29)
    crack(s, 70, 20, 8, 8, 0.8, 0.9)
    crack(s, 150, 74, 7, 9, -0.9, 0.5)
    brass_frame(s, 0, 0, DW - 1, DH - 1)
    basin(s, 34, 50, 25, 18, full=False)
    slate(s, 70, 24, 162, 66)
    plate(s, 38, 1, 133, 15)
    for x, y in ((4, 4), (DW - 5, 4), (4, DH - 5), (DW - 5, DH - 5)):
        cog(s, x, y, 6, 8, 2.4)
        gem(s, x, y)
    return s.im


def ring(cell, outer, inner, teeth, tooth):
    """The cog ring, `RING_FRAMES` steps of the turn from one tooth to the next (every tooth is like the last: the turn closes)."""
    mid = (cell - 1) / 2
    frames = []
    for f in range(RING_FRAMES):
        s = Sheet(cell, cell)
        turn = f / RING_FRAMES
        for y in range(cell):
            for x in range(cell):
                dx, dy = x - mid, y - mid
                d = math.hypot(dx, dy)
                a = math.atan2(dy, dx) / (2 * math.pi) * teeth - turn
                t = a % 1.0 - 0.5
                edge = outer if abs(t) < 0.24 + (outer - d) * 0.035 else outer - tooth
                if d > edge or d < inner:
                    continue
                n = (dx * LIGHT[0] + dy * LIGHT[1]) / max(1e-3, d)
                if d > edge - 1 or d < inner + 1:
                    v = 1 if n > 0.2 and d > inner + 1 else 0
                elif d > outer - tooth - 0.5:
                    v = 4.6 + n * 2.2                                     # the teeth
                elif d > outer - tooth - 2:
                    v = 5.2 + n * 2.7                                     # the rim behind them, raised
                elif d < inner + 2.2:
                    v = 3.6 - n * 2.4                                     # the inner edge, facing the other way
                else:
                    v = 3.2 + n * 1.0                                     # the face between
                    hole = abs(t) * d * 2 * math.pi / teeth
                    q = math.hypot(hole, d - (inner + outer - tooth) / 2)
                    if q < 1.0:
                        v = 0
                    elif q < 1.9:
                        v = 3 + (1.5 if (dy + dx) > 0 else -1.5)
                s.put(x, y, GILT[int(clamp(round(v), 0, 8))])
        frames.append(s.im)
    out = Image.new("RGBA", (cell, (cell + 1) * RING_FRAMES), (0, 0, 0, 0))
    for k, im in enumerate(frames):
        out.alpha_composite(im, (0, k * (cell + 1)))
    return out


def runes():
    """The runes' light: a cell each, white, a soft step round the strokes."""
    out = Sheet(11, 12 * 8)
    for k, rows in enumerate(RUNES):
        on = {(dx + 2, dy + 2) for dy, row in enumerate(rows) for dx, ch in enumerate(row) if ch == "#"}
        for y in range(11):
            for x in range(11):
                if (x, y) in on:
                    out.put(x, k * 12 + y, WHITE)
                elif any((x + a, y + b) in on for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    out.put(x, k * 12 + y, (58, 58, 58))
                else:
                    out.put(x, k * 12 + y, (0, 0, 0))
    return out.im


def pip():
    out = Sheet(7, 7)
    for y in range(7):
        for x in range(7):
            d = math.hypot(x - 3, y - 3)
            v = 255 if d < 1.2 else 150 if d < 2.1 else 46 if d < 3.2 else 0
            out.put(x, y, (v, v, v))
    return out.im


def tab(lit):
    """A plaque: idle it lies in its niche, chosen it stands out in bright brass with its back to the basin."""
    w = TAB + (4 if lit else 0)
    s = Sheet(TAB + 4, TAB)
    for y in range(TAB):
        for x in range(w):
            d = min(x, y, w - 1 - x, TAB - 1 - y)
            corner = min(x, w - 1 - x) + min(y, TAB - 1 - y) < 2
            if corner:
                continue
            top = y <= x and y <= w - 1 - x and y <= TAB - 1 - y or x <= y and x <= TAB - 1 - y
            if d == 0:
                c = GILT[0]
            elif d == 1:
                c = GILT[(8 if lit else 5) if top else (4 if lit else 2)]
            elif d == 2:
                c = GILT[(6 if lit else 3) if top else (2 if lit else 1)]
            elif d == 3:
                c = STONE[0]
            else:
                v = (1.5 if lit else 0.9) + (BROAD(x + 30, y + 5) - 0.5) * 1.6 + (FINE(x, y) - 0.5) * 0.9
                c = STONE[int(clamp(round(v), 0, 3))]
            s.put(x, y, c)
    return s.im


def tabs():
    a, b = tab(False), tab(True)
    out = Image.new("RGBA", (a.width, (TAB + 1) * 2), (0, 0, 0, 0))
    out.alpha_composite(a, (0, 0))
    out.alpha_composite(b, (0, TAB + 1))
    return out


def tab_light():
    """The light round the chosen one's bed."""
    s = Sheet(TAB + 4, TAB)
    for y in range(TAB):
        for x in range(TAB + 4):
            d = min(x, y, TAB + 3 - x, TAB - 1 - y)
            v = {3: 255, 4: 120, 5: 48, 6: 18}.get(d, 0)
            s.put(x, y, (v, v, v))
    return s.im


def slot(size, claws):
    """What holds an item: a brass bezel with four claws, dark glass in it."""
    s = Sheet(size, size)
    for y in range(size):
        for x in range(size):
            d = min(x, y, size - 1 - x, size - 1 - y)
            corner = min(x, size - 1 - x) + min(y, size - 1 - y)
            if corner < 3:
                continue
            top = y <= x and y <= size - 1 - x or x <= y and x <= size - 1 - y
            if d == 0 or corner == 3:
                c = GILT[0]
            elif d == 1 or corner == 4:
                c = GILT[7 if top else 3]
            elif d == 2 or corner == 5:
                c = GILT[4 if top else 2]
            elif d == 3:
                c = DARK[0]
            else:
                v = 1.0 + (BROAD(x + 8, y + 70) - 0.5) * 1.6 + (0.8 if x + y < size * 0.62 else 0)
                c = DARK[int(clamp(round(v), 0, 3))]
            s.put(x, y, c)
    if claws:
        m = size // 2
        for k in range(-3, 4):
            for q, i in ((0, 0), (1, 7 if abs(k) < 3 else 4), (2, 5 if abs(k) < 3 else 2), (3, 3)):
                for x, y, j in ((m + k, q, i), (m + k, size - 1 - q, max(0, i - 2)), (q, m + k, i), (size - 1 - q, m + k, max(0, i - 2))):
                    s.put(x, y, GILT[j])
            if abs(k) < 2:
                for x, y in ((m + k, 4), (m + k, size - 5), (4, m + k), (size - 5, m + k)):
                    s.put(x, y, GILT[1 if k else 6])
    return s.im


def helper():
    """Two small beds on the ring's rim (0.102.0), for the orbs that help an improvement along: one as it is, one chosen, its edge alight."""
    n = 20
    out = Sheet(n, n * 2 + 1)
    for f in range(2):
        for y in range(n):
            for x in range(n):
                d = math.hypot(x - 9.5, y - 9.5)
                if d > 9.7:
                    continue
                lit = ((x - 9.5) * LIGHT[0] + (y - 9.5) * LIGHT[1]) / max(d, 1e-3)
                if d > 8.8:
                    c = GILT[0]
                elif d > 6.9:
                    c = GILT[int(clamp(round(4.4 + lit * 3.0 + (1.6 if f else 0)), 1, 9))]
                elif d > 6.0:
                    c = GILT[8] if f else DARK[0]
                else:
                    c = DARK[int(clamp(round(0.9 + (0.8 if x + y < 16 else 0) + (0.7 if f else 0)), 0, 3))]
                out.put(x, f * (n + 1) + y, c)
    return out.im


def button():
    """Resting, pointed at, and out of use."""
    w, h = 84, 16
    out = Image.new("RGBA", (w, (h + 1) * 3), (0, 0, 0, 0))
    for k, (hi, body, lo) in enumerate(((6, 3, 1), (8, 5, 2), (2, 1, 0))):
        s = Sheet(w, h)
        for y in range(h):
            for x in range(w):
                e = min(x, w - 1 - x) + min(y, h - 1 - y)
                d = min(x, y, w - 1 - x, h - 1 - y)
                if e < 3:
                    continue
                if d == 0 or e == 3:
                    c = GILT[0]
                elif y == 1:
                    c = GILT[hi]
                elif y == h - 2:
                    c = GILT[lo]
                elif x < 9 or x > w - 10:
                    c = GILT[max(0, body - 1 + (1 if (x + y) % 6 < 3 else 0) * (1 if k < 2 else 0))]
                elif x in (9, w - 10):
                    c = GILT[max(0, lo - 1)]
                else:
                    c = GILT[int(clamp(body + (1 if y < 5 else 0) - (1 if FINE(x * 0.6, y * 2.4 + 9) > 0.64 else 0), 0, 8))]
                s.put(x, y, c)
        for x in (4, w - 6):
            bolt(s, x, h // 2 - 1) if k < 2 else None
        out.alpha_composite(s.im, (0, k * (h + 1)))
    return out


def help_mark():
    """A brass ring with a question in it; lit when pointed at."""
    out = Image.new("RGBA", (13, 28), (0, 0, 0, 0))
    q = (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#..")
    for k in range(2):
        s = Sheet(13, 13)
        for y in range(13):
            for x in range(13):
                d = math.hypot(x - 6, y - 6)
                if d > 6.4:
                    continue
                n = ((x - 6) * LIGHT[0] + (y - 6) * LIGHT[1]) / max(1e-3, d)
                s.put(x, y, GILT[0] if d > 5.5 else GILT[int(clamp(round((5.6 if k else 4.2) + n * 2.2), 0, 8))] if d > 4.4 else DARK[1 if k else 0])
        for dy, row in enumerate(q):
            for dx, ch in enumerate(row):
                if ch == "#":
                    s.put(4 + dx, 3 + dy, GILT[8 if k else 6])
        out.alpha_composite(s.im, (0, k * 14))
    return out


def all_art():
    return {
        "AscensionWindow": window(), "DisenchantWindow": disenchant(), "AscensionRing": ring(104, 50.5, 40.5, TEETH, 4.2), "DisenchantRing": ring(52, 25.0, 18.8, 16, 2.6), "AscensionRunes": runes(),
        "AscensionPip": pip(), "AscensionTab": tabs(), "AscensionTabLight": tab_light(), "AscensionSlot": slot(32, True), "AscensionSocket": slot(24, False), "AscensionHelper": helper(), "AscensionButton": button(), "AscensionHelp": help_mark(),
    }


def preview(art, path):
    win = art["AscensionWindow"].copy()
    ringf = art["AscensionRing"].crop((0, 0, 104, 104))
    win.alpha_composite(ringf, (CX - 52, CY - 52))
    win.alpha_composite(art["AscensionSlot"], (CX - 16, CY - 16))
    win.alpha_composite(art["AscensionSocket"], (CX - 12, CY + 36))
    for k in range(6):
        t = art["AscensionTab"].crop((0, 23 if k == 0 else 0, 26, 45 if k == 0 else 22))
        win.alpha_composite(t, (TAB_X, TAB_Y + k * TAB_STEP))
    win.alpha_composite(art["AscensionButton"].crop((0, 0, 84, 16)), (CX - 42, 146))
    win.alpha_composite(art["AscensionHelp"].crop((0, 14, 13, 27)), (W - 27, 4))
    dis = art["DisenchantWindow"].copy()
    dis.alpha_composite(art["DisenchantRing"].crop((0, 0, 52, 52)), (34 - 26, 50 - 26))
    dis.alpha_composite(art["AscensionSocket"], (34 - 12, 50 - 12))
    dis.alpha_composite(art["AscensionButton"].crop((0, 17, 84, 33)), (74, 73))
    page = Image.new("RGBA", ((W + DW + 30) * 3, (H + 20) * 3), (58, 66, 92, 255))
    page.alpha_composite(win.resize((W * 3, H * 3), Image.NEAREST), (30, 30))
    page.alpha_composite(dis.resize((DW * 3, DH * 3), Image.NEAREST), ((W + 20) * 3, 30))
    page.save(path)
    print("wrote", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    made = all_art()
    for name, im in made.items():
        export(im, OUT + name + ".png")
    if a.preview:
        preview(made, a.preview)
