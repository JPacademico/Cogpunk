"""Source for what stands in the Ancient Disposal Facility (D4, 0.75.0). Run from the repo root:

    python -P art/disposalfacility/make_facility_props_art.py [--preview FILE]

Things of whole tiles (18 px stride), each kind a column of its sheet; _Glow: its lights alone, drawn full-bright over it.
    WasteDrumTile        2x2 x3   two upright, one on its side and leaking, three stacked
    SpecimenTankTile     3x5 x3   something curled up asleep, something looking out, and one broken from the inside; 4 frames of bubbles
    FacilityConsoleTile  3x2 x2   a desk of dead and living screens; 2 frames of lamps
    WarningSignTile      2x2 x3   the trefoil, a figure running from it, a crossed-out spade
    WasteCaskTile        4x5 x2   a storage cask, and a cracked one with light in it
    CageLampTile         1x1      an amber lamp in its cage, hanging
    OvergrowthTile       1x1 x3   strands of the portal's vines that hang: a stalk and a tip; the lower half withered (Plantera is dead)
    ContainmentLeverTile 4x3 x2   the hall's lever: up, thrown
    ContainmentVessel    the great vessel behind the hall, whole and broken (96 x 128 art px, drawn by its lever)
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
sys.path.insert(0, HERE)
from rig import RAMP  # noqa: E402
from make_facility_blocks_art import export, noise  # noqa: E402

OUT = "Content/DisposalFacility/Tiles/"
JADE, STEEL, GILT, FELL, OLIVE, VERD, COPPER, EMBER, FROG, CACTUS, BLOOM, OAK, IVORY = (RAMP[k] for k in (
    "jadestone", "steel", "gilt", "fellfire", "olive", "verd", "copper", "ember", "frog", "cactus", "bloom", "oak", "ivory"))
BAR = (0.30, 0.62, 0.86, 1.0, 0.92, 0.78, 0.64, 0.50, 0.36, 0.22, 0.10)          # a round bar from its left edge to its right, lit from the top left


class Art:
    """Pixels at 1x and which of them glow."""

    def __init__(self, w, h):
        self.w, self.h, self.px, self.lit = w, h, {}, set()

    def set(self, x, y, c, glow=False):
        if c is None:
            self.px.pop((x, y), None)
            self.lit.discard((x, y))
        elif 0 <= x < self.w and 0 <= y < self.h:
            self.px[(x, y)] = tuple(c)
            (self.lit.add if glow else self.lit.discard)((x, y))

    def rect(self, x0, y0, x1, y1, c, glow=False):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c, glow)

    def bar(self, x0, y0, x1, y1, ramp, lo, hi, up=False):
        """A round bar: upright between x0 and x1, or lying (up=False: its axis upright) between y0 and y1."""
        n = (y1 - y0 if up else x1 - x0) or 1
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((y - y0) if up else (x - x0)) / n
                self.set(x, y, ramp[lo + round((hi - lo) * BAR[round(u * (len(BAR) - 1))])])

    def rows(self, x0, y0, rows, key, glow=""):
        for dy, r in enumerate(rows):
            for dx, ch in enumerate(r):
                if ch in key:
                    self.set(x0 + dx, y0 + dy, key[ch], ch in glow)

    def ell(self, cx, cy, rx, ry, fn):
        for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
            for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
                u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if u * u + v * v <= 1:
                    c = fn(u, v)
                    if c is not None:
                        self.set(x, y, *(c if isinstance(c[0], tuple) else (c,)))

    def outline(self, c, only=None):
        edge = [(x, y) for (x, y) in self.px if any((x + a, y + b) not in self.px for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, y in edge:
            if (x, y) not in self.lit and (only is None or only(x, y)):
                self.set(x, y, c)

    def image(self, lit=False):
        im = Image.new("RGBA", (self.w, self.h))
        for (x, y), c in self.px.items():
            if not lit or (x, y) in self.lit:
                im.putpixel((x, y), c + (255,))
        return im


def tiled(frames, cols, rows, lit=False):
    """Whole things cut into 8 px tiles with a gutter: `frames` is a list of columns (kinds), each a list of rows (animation)."""
    step_x, step_y = cols * 9, rows * 9
    sheet = Image.new("RGBA", (step_x * len(frames), step_y * max(len(f) for f in frames)))
    for k, col in enumerate(frames):
        for n, art in enumerate(col):
            im = art.image(lit)
            for j in range(rows):
                for i in range(cols):
                    sheet.paste(im.crop((i * 8, j * 8, i * 8 + 8, j * 8 + 8)), (k * step_x + i * 9, n * step_y + j * 9))
    return sheet


def trefoil(x, y, r):
    """The radiation sign, its middle at (0, 0): three blades, one down and two up, round a dot."""
    d = math.hypot(x, y)
    if d <= r * 0.24:
        return True
    a = math.degrees(math.atan2(y, x))
    return r * 0.42 < d <= r and any(abs((a - c + 180) % 360 - 180) <= 30 for c in (90, -30, -150))


# ---- drums ------------------------------------------------------------------------------------------------------------------------------------

def drum(a, x, y, ramp=GILT, lo=2, hi=8, mark=True, dent=False):
    """An upright drum 8 wide, 12 tall, its top-left at (x, y)."""
    a.bar(x, y + 1, x + 7, y + 11, ramp, lo, hi)
    for k in (4, 8):                                         # its two rolled ribs
        for i in range(8):
            c = a.px[(x + i, y + k)]
            j = ramp.index(c) if c in ramp else lo
            a.set(x + i, y + k, ramp[min(len(ramp) - 1, j + 1)])
            a.set(x + i, y + k + 1, ramp[max(0, j - 2)])
    for i in range(1, 7):
        a.set(x + i, y, ramp[lo + 1 if i in (1, 6) else lo + 3])       # the lid
    a.set(x + 2, y, STEEL[3])
    if mark:
        for i, j, c in ((3, 5, 0), (4, 5, 0), (2, 6, 0), (3, 6, 1), (4, 6, 1), (5, 6, 0), (3, 7, 0), (4, 7, 0)):          # its label: a red lozenge
            a.set(x + i, y + j, EMBER[2] if c else STEEL[0])
    if dent:
        for i, j in ((5, 6), (6, 6), (6, 7)):
            a.set(x + i, y + j, ramp[lo])
        a.set(x + 5, y + 7, ramp[hi - 1])
    for i in range(8):
        a.set(x + i, y + 11, ramp[max(0, lo - 1)] if 0 < i < 7 else None)
    for j in range(1, 11):
        a.set(x, y + j, ramp[max(0, lo - 1)])
        a.set(x + 7, y + j, ramp[0])


def drums():
    out = []
    a = Art(16, 16)
    drum(a, 0, 5)
    drum(a, 8, 4, VERD + VERD[-1:], 0, 3, mark=False, dent=True)
    for x in range(8, 16):                                    # the second stands a pixel further back
        a.set(x, 15, None)
        a.set(x, 16, None)
    out.append(a)
    a = Art(16, 16)                                          # on its side, the lid off, the sludge out of it
    a.bar(1, 6, 11, 13, GILT, 2, 8, up=True)
    for y in range(6, 14):
        for x in (4, 8):
            a.set(x, y, GILT[max(0, GILT.index(a.px[(x, y)]) - 2)])
        a.set(1, y, GILT[1])
    a.ell(12, 10, 2.2, 4.2, lambda u, v: STEEL[0] if u * u + v * v > 0.55 else FELL[1])
    for x, y, k in ((12, 9, 3), (12, 10, 4), (13, 11, 5), (13, 12, 5), (12, 12, 4), (14, 13, 5), (13, 13, 6)):
        a.set(x, y, FELL[k], True)
    for x in range(6, 16):
        a.set(x, 14, FELL[5 if 11 <= x <= 14 else 4], True)
        a.set(x, 15, FELL[3 if x % 3 else 4], True)
    a.set(5, 15, FELL[3], True)
    for i, j, c in ((6, 8, 0), (5, 9, 0), (6, 9, 1), (7, 9, 0), (5, 10, 0), (6, 10, 1), (7, 10, 0), (6, 11, 0)):
        a.set(i, j, EMBER[2] if c else STEEL[0])
    out.append(a)
    a = Art(16, 16)                                          # three stacked: small ones
    for x, y, r in ((0, 8, GILT), (8, 8, GILT), (4, 0, STEEL)):
        lo, hi = (2, 8) if r is GILT else (1, 6)
        a.bar(x, y, x + 7, y + 7, r, lo, hi)
        for i in range(8):
            for j, s in ((0, 1), (3, 1), (4, -2), (7, -3)):
                c = a.px[(x + i, y + j)]
                a.set(x + i, y + j, r[max(0, min(len(r) - 1, r.index(c) + s))])
        for j in range(8):
            a.set(x, y + j, r[1])
            a.set(x + 7, y + j, r[0])
        if r is GILT:
            for i, j in ((3, 1), (4, 1)):
                a.set(x + i, y + j + 4, EMBER[1])
    out.append(a)
    return [[a] for a in out]


# ---- specimen tanks -------------------------------------------------------------------------------------------------------------------------

EMBRYO = ("....kkkk....",
          "..kkbbbbkk..",
          ".kbbcccbbbk.",
          ".kbcddccbbbk",
          "kbcdeddcbbbk",
          "kbcwbddccbbk",
          "kbbccdcccbbk",
          ".kbbkkccbbk.",
          "..kk.kccbk..",
          "kk..kccbk...",
          "kbk.kcbk.kk.",
          "kbbkkcbkkbk.",
          ".kbbccbbbk..",
          "..kkbbbkk...",
          "....kkk.....")
LOOKING = ("...kkkkk....",
           "..kbccbbk...",
           ".kbcddcbbk..",
           "kbcdddcwbk..",
           "kbccdccbbbk.",
           ".kbbcccbbkk.",
           "..kkbccbk...",
           ".kk.kccbbk..",
           "kbbkbcccbbk.",
           "kbckkccckbk.",
           ".kk.kccckkk.",
           "...kbccbk...",
           "..kbckcbk...",
           "..kbk.kbbk..",
           "..kk...kbbk.",
           "........kbk.",
           "........kk..")


def tank(kind, frame):
    a = Art(24, 40)
    for y in range(6, 33):                                   # the fluid behind its glass: dark at the edges, a paler heart
        for x in range(3, 21):
            u = (x + 0.5 - 12) / 9.0
            d = abs(u) + 0.12 * math.sin(y * 0.5) * math.cos(x * 0.6)
            k = 3 if d < 0.30 else 2 if d < 0.62 else 1
            a.set(x, y, FELL[k] if kind < 2 else STEEL[0], kind < 2)
    key = {"k": FROG[0], "b": FROG[1], "c": FROG[2], "d": FROG[3], "e": FROG[4], "w": FELL[7]}
    if kind == 0:
        a.rows(6, 12 + (1 if frame in (1, 2) else 0), EMBRYO, key, "w")
    elif kind == 1:
        a.rows(7, 11 + (1 if frame in (2, 3) else 0), LOOKING, key, "w")
        for x, y in ((5, 20), (5, 21)):
            a.set(x, y, FELL[5], True)
    if kind < 2:
        for k, (x, y, r) in enumerate(((6, 28, 1), (17, 24, 1), (14, 30, 0), (18, 14, 0), (5, 15, 0))):       # bubbles that rise a quarter of their way a frame
            yy = 7 + (y - 7 - frame * 6 - k) % 25
            for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)) if r else ((0, 0),):
                if (x + i, yy + j) in a.px and a.px[(x + i, yy + j)] in FELL:
                    a.set(x + i, yy + j, FELL[6] if (i, j) == (0, 0) else FELL[4], True)
        for y in range(8, 31):                               # the glass: a long light on its left, a short one on its right
            if y % 11 not in (3, 4):
                a.set(5, y, FELL[5], True)
            if 10 < y < 20:
                a.set(18, y, FELL[4], True)
    else:                                                    # broken from the inside: shards in the frame, the last of it on the floor
        for x in range(3, 21):
            top = 6 + (0, 5, 8, 4, 2, 1, 3, 6, 9, 5, 2, 0, 1, 4, 7, 9, 6, 3)[x - 3]
            low = 32 - (9, 7, 4, 2, 5, 6, 3, 1, 0, 2, 4, 3, 1, 5, 8, 10, 11, 12)[x - 3]
            for y in range(6, 33):
                if y <= top or y >= low:
                    a.set(x, y, VERD[2] if y in (top, low) else VERD[1] if (x + y) % 5 else VERD[0])
                else:
                    a.set(x, y, None)
        for x in range(4, 20):
            a.set(x, 31, FELL[4 if x % 4 else 5], True)
            a.set(x, 32, FELL[3], True)
        for y in range(24, 31):
            a.set(12, y, None)
    for y in range(6, 33):
        a.set(2, y, STEEL[3])
        a.set(21, y, STEEL[1])
    for y0, y1 in ((0, 6), (33, 39)):                        # its cap and its foot
        a.bar(0, y0, 23, y1, STEEL, 1, 7)
        for x in range(24):
            a.set(x, y1 if y0 else y1, STEEL[0])
            c = a.px[(x, y0 + 1)]
            a.set(x, y0 + 1, STEEL[min(8, STEEL.index(c) + 1)])
            if y0 == 0:
                a.set(x, 0, STEEL[max(0, STEEL.index(c) - 2)] if 0 < x < 23 else None)
        for x in (4, 12, 19):
            a.set(x, y0 + 3, STEEL[0])
            a.set(x, y0 + 2, STEEL[7])
    for x in range(2, 22):
        k = (x + 1) % 6
        a.set(x, 36, GILT[7] if k < 3 else STEEL[0])
        a.set(x, 37, GILT[6] if (k + 1) % 6 < 3 else STEEL[0])
    a.bar(8, 0, 15, 2, COPPER, 0, 4)                          # the feed pipe into its cap
    return a


def tanks():
    return [[tank(k, f) for f in range(4)] for k in range(3)]


# ---- consoles, signs, lamps ----------------------------------------------------------------------------------------------------------------

def console(kind, frame):
    a = Art(24, 16)
    for y in range(9, 16):                                   # the desk
        for x in range(1, 23):
            a.set(x, y, STEEL[3 if y == 9 else 2 if x % 8 else 0])
    for x in range(0, 24):
        a.set(x, 8, STEEL[6 if x < 14 else 5])
        a.set(x, 9, STEEL[4])
    screens = ((2, 0, 10, 6), (14, 1, 21, 6)) if kind == 0 else ((1, 1, 6, 6), (8, 0, 15, 6), (17, 2, 22, 6))
    for n, (x0, y0, x1, y1) in enumerate(screens):
        a.rect(x0, y0, x1, y1, STEEL[4])
        for x in range(x0, x1 + 1):
            a.set(x, y0, STEEL[6])
        a.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, STEEL[0])
        if (n + kind) % 2 == 0:                              # a living one: a graph that runs, or lines of text
            for x in range(x0 + 1, x1):
                if kind == 0:
                    y = y0 + 3 + (0, -1, -2, 1, 1, 0, 0, 1)[(x + frame * 3) % 8]
                    a.set(x, min(y1 - 1, max(y0 + 1, y)), FELL[5], True)
                else:
                    for j in range(y0 + 1, y1, 2):
                        if noise(x + frame * 7, j, 3) > 0.35:
                            a.set(x, j, FELL[4], True)
        else:
            for k in range(x0 + 2, x1 - 1, 3):
                a.set(k, y0 + 2 + (k % 2), STEEL[1])
            a.set(x0 + 2, y0 + 1, STEEL[2])
    for x in range(3, 21, 3):                                # switches and lamps on the slope
        on = (x // 3 + frame + kind) % 3 == 0
        a.set(x, 11, (EMBER[2] if x % 2 else GILT[7]) if on else STEEL[1], on)
        a.set(x + 1, 11, STEEL[5])
        a.set(x, 13, STEEL[4])
        for x in ((x0 + x1) // 2, (x0 + x1) // 2 + 1):        # its stand
            a.set(x, 7, STEEL[3])
    a.outline(STEEL[0])
    for x0, y0, x1, y1 in screens:
        for x in range(x0 + 1, x1):
            a.set(x, y0, STEEL[7 if x < x0 + 4 else 5])
    return a


def consoles():
    return [[console(k, f) for f in range(2)] for k in range(2)]


def sign(kind):
    a = Art(16, 16)
    if kind == 1:
        a.rect(1, 1, 14, 14, GILT[7])
        for x in range(1, 15):
            a.set(x, 1, GILT[8])
            a.set(x, 14, GILT[5])
        rows = ("....###.....",
                "....###..#..",
                ".....#..##..",
                "..######....",
                ".#..##......",
                "....###.....",
                "....#.##....",
                "..###..#....",
                "..#....##...")
        a.rows(2, 3, rows, {"#": STEEL[0]})
        for x, y in ((13, 4), (13, 8), (13, 12)):
            a.set(x, y, EMBER[1])
    else:
        for y in range(1, 15):                               # a triangle, its point up
            half = (y - 0.5) * 0.52
            for x in range(16):
                if abs(x + 0.5 - 8) <= half + 0.4:
                    a.set(x, y, GILT[8] if y < 4 or x < 8 - half + 1.6 else GILT[7] if y < 13 else GILT[5])
        if kind == 0:
            for y in range(5, 14):
                for x in range(3, 13):
                    if trefoil(x + 0.5 - 8, y + 0.5 - 9.6, 4.0):
                        a.set(x, y, STEEL[0])
        else:
            a.rows(5, 6, ("..##..", "..##..", "..##..", ".####.", ".####.", "..##.."), {"#": STEEL[0]})
            for k in range(6):
                a.set(5 + k, 11 - k, EMBER[1])
                a.set(6 + k, 11 - k, EMBER[2])
    a.outline(STEEL[0])
    for x, y in ((2, 13), (13, 13)) if kind != 1 else ((2, 2), (13, 2), (2, 13)):
        a.set(x, y, STEEL[5])
    return a


def signs():
    return [[sign(k)] for k in range(3)]


def lamp():
    a = Art(8, 8)
    a.rows(0, 0, ("...55...",
                  "..2345..",
                  ".2.yy.2.",
                  ".2yYYy2.",
                  ".2yYwy2.",
                  ".2oyyo2.",
                  "..2222..",
                  "........"), {"2": STEEL[2], "3": STEEL[3], "4": STEEL[5], "5": STEEL[4], "y": EMBER[2], "Y": EMBER[3], "w": GILT[9], "o": EMBER[1]}, "yYwo")
    return [[a]]


# ---- the casks ----------------------------------------------------------------------------------------------------------------------------------

def cask(kind):
    a = Art(32, 40)
    a.bar(2, 5, 29, 38, JADE + JADE[-1:], 0, 5)                # the concrete overpack
    for y in range(5, 39):
        for x in range(2, 30):
            c = a.px[(x, y)]
            if noise(x, y, 11) > 0.94 and c in JADE:
                a.set(x, y, JADE[max(0, JADE.index(c) - 1)])
    for y0 in (8, 32):                                       # steel hoops
        a.bar(1, y0, 30, y0 + 2, STEEL, 1, 7)
        for x in range(1, 31):
            a.set(x, y0 + 3, JADE[0])
    for x in range(2, 30):                                   # the stripe round its middle
        k = (x * 1) % 8
        for j, y in enumerate(range(26, 30)):
            on = (x + j) % 8 < 4
            edge = 0 if 5 < x < 24 else 2
            a.set(x, y, GILT[max(1, (7 if x < 20 else 5) - edge)] if on else STEEL[0])
    a.ell(14, 18.5, 6.4, 6.4, lambda u, v: GILT[7 if u + v < 0.4 else 6])          # its sign, on a yellow round
    for y in range(12, 26):
        for x in range(7, 22):
            if trefoil(x + 0.5 - 14, y + 0.5 - 18.5, 5.6):
                a.set(x, y, STEEL[0])
    a.ell(16, 4, 13.5, 4, lambda u, v: STEEL[7 if v < -0.55 and u < 0.3 else 5 if v < 0.1 else 3])       # its lid, bolted
    for k in range(7):
        x = 5 + k * 11 // 3
        a.set(x, 4, STEEL[0])
        a.set(x, 3, STEEL[8])
    for x in range(2, 30):
        a.set(x, 38, JADE[0])
        a.set(x, 39, STEEL[0] if 2 < x < 29 else None)
    if kind == 1:                                            # split: what is inside shows
        crack = ((20, 10), (19, 11), (20, 12), (21, 13), (21, 14), (20, 15), (19, 16), (20, 17), (21, 18), (22, 19), (22, 20), (21, 21), (20, 22), (21, 23), (22, 24), (22, 25),
                 (21, 26), (20, 27), (20, 28), (21, 29), (22, 30), (23, 31), (23, 34), (22, 35), (23, 36), (24, 37))
        for k, (x, y) in enumerate(crack):
            a.set(x, y, FELL[6], True)
            a.set(x + 1, y, FELL[4], True)
            a.set(x - 1, y, JADE[0])
            a.set(x + 2, y, FELL[1])
            if k % 6 == 3:
                a.set(x + 2, y, FELL[3], True)
                a.set(x + 3, y - 1, FELL[2], True)
        for x in range(19, 31):
            a.set(x, 38, FELL[4 if x % 3 else 5], True)
            a.set(x, 39, FELL[3], True)
    a.outline(STEEL[0], lambda x, y: x > 27 or y > 30 or x < 3)
    return a


def casks():
    return [[cask(k)] for k in range(2)]


# ---- the great vessel ----------------------------------------------------------------------------------------------------------------------------------

def sleeper(k=0.74):
    """What the vessel holds: the Salamancer's own model (salamancer_model.py), curled up asleep, her tail round her feet and her head on her chest, smaller than she
    will stand (she fills it as it is), seen through the glass: its tones and nothing else."""
    from salamancer_model import HIDE, PALE, pose
    planes, _ = pose(hip=(20, -26), chest=(12, -54), neck=(2, -72), head=-0.62, jaw=0.0, near=(4, 0), far=(26, 0), hand=(-20, -38), hand2=(-16, -30), grip=1.2, blink=True, sway=0.35,
                     tail=((40, -17), (34, -1), (6, 3), (-28, -2)))
    full, lit = {}, set()
    for p in planes:
        for q, c in p.px.items():
            full[q] = c
            if q in p.glow:
                lit.add(q)
            else:
                lit.discard(q)
    out = {}
    pale, hide = [tuple(v) for v in PALE], [tuple(v) for v in HIDE]
    xs, ys = [q[0] for q in full], [q[1] for q in full]
    for y in range(int(min(ys) * k) - 1, int(max(ys) * k) + 2):
        for x in range(int(min(xs) * k) - 1, int(max(xs) * k) + 2):
            cell = [(math.floor((x + (i + 0.5) / 3) / k), math.floor((y + (j + 0.5) / 3) / k)) for i in range(3) for j in range(3)]
            cell = [q for q in cell if q in full]
            if len(cell) < 5:
                continue
            tones = [full[q] for q in cell]
            if sum(v in lit for v in cell) * 2 > len(cell):
                out[(x, y)] = FELL[4]
            elif sum(c in hide[:1] or c == tuple(FELL[0]) for c in tones) >= 4:
                out[(x, y)] = FROG[0]                          # the lines between her parts stay whole
            else:
                c = max(set(tones), key=tones.count)
                out[(x, y)] = FROG[4] if c in pale else FROG[(1, 1, 1, 2, 2, 3, 3, 5, 5, 6)[hide.index(c)]] if c in hide else FROG[5] if c in [tuple(v) for v in FELL[2:]] else FROG[2]
    return out


def vessel(broken):
    """96 x 128: a foot and a crown of bolted steel, struts, hoses up into the dark, and between them what it held."""
    a = Art(96, 128)
    for x0, sway in ((22, -5), (34, 3), (60, -3), (71, 6)):   # the hoses into its crown
        for y in range(0, 16):
            x = x0 + round(sway * math.sin((16 - y) / 16 * 1.6))
            for k, c in enumerate((2, 4, 3, 1)):
                a.set(x + k, y, COPPER[max(0, c - 1)] if x0 in (34, 71) and y % 3 else STEEL[max(0, c - 1 if y % 3 else c - 2)])
    cx = 48.0
    for y in range(22, 107):                                 # the fluid: darker at its walls, a glow low down
        for x in range(14, 82):
            u = (x + 0.5 - cx) / 34.0
            d = abs(u) + 0.10 * math.sin(y * 0.21 + x * 0.07) + 0.0035 * (106 - y)
            k = 3 if d < 0.34 else 2 if d < 0.66 else 1 if d < 0.92 else 0
            a.set(x, y, STEEL[0] if broken else FELL[k], not broken)
    if not broken:
        for (x, y), c in sleeper().items():
            if (47 + x, 97 + y) in a.px and 16 < 47 + x < 80 and 22 <= 97 + y < 107:
                a.set(47 + x, 97 + y, c, c == FELL[4])
        for y in range(26, 104):                             # the light along the glass
            if (y * 7) % 41 > 6:
                a.set(18, y, FELL[5], True)
                a.set(19, y, FELL[4], True)
            if 34 < y < 70:
                a.set(77, y, FELL[4], True)
        for x, y, r in ((26, 98, 2), (31, 90, 1), (70, 34, 2), (66, 100, 1), (24, 60, 1), (28, 40, 1), (73, 96, 1)):
            for i in range(-r, r + 1):
                for j in range(-r, r + 1):
                    if i * i + j * j <= r * r + 0.5:
                        a.set(x + i, y + j, FELL[6] if i + j < 0 else FELL[4], True)
    else:
        def shard(x, seed):                                  # teeth of glass, leaning, no two alike
            i = (x + seed * 5) // 9
            f = ((x + seed * 5) % 9) / 9.0
            high = 7 + 22 * noise(i, seed, 4)
            lean = 0.25 + 0.5 * noise(i, seed, 6)
            return high * (f / lean if f < lean else (1 - f) / (1 - lean))
        edge = [abs(x - 48) / 34.0 for x in range(96)]
        tops = [24 + int(shard(x, 1) * (0.5 + 0.9 * edge[x] ** 2) + 12 * edge[x] ** 3) for x in range(96)]
        lows = [104 - int(shard(x, 2) * (0.5 + 0.9 * edge[x] ** 2) + 20 * edge[x] ** 3) for x in range(96)]
        for y in range(22, 107):
            for x in range(14, 82):
                if tops[x] < y < lows[x]:
                    a.set(x, y, None)                         # the hole it left
                else:
                    edge = y in (tops[x], tops[x] - 1, lows[x], lows[x] + 1)
                    a.set(x, y, VERD[3] if edge and x % 3 else VERD[1] if (x + y) % 9 else VERD[2])
        for x in range(16, 80):
            for y in (103, 104, 105, 106):
                a.set(x, y, FELL[max(1, 5 - (y - 103) - (x % 5 == 0))], True)
        for x in (24, 41, 57, 70):                           # and runs over the foot
            for y in range(107, 107 + 8 + x % 9):
                a.set(x, y, FELL[4], True)
                a.set(x + 1, y, FELL[3], True)
    for x0 in (12, 80):                                      # struts
        a.bar(x0, 18, x0 + 4, 110, STEEL, 0, 5)
        for y in range(26, 106, 13):
            a.rect(x0 - 1, y, x0 + 5, y + 2, STEEL[3])
            a.set(x0 + 1, y + 1, STEEL[6])
            a.set(x0 + 3, y + 1, STEEL[0])
    for y0, y1, wide in ((12, 23, 40), (106, 127, 46)):      # the crown and the foot
        for y in range(y0, y1 + 1):
            half = wide - (max(0, 5 - (y - y0)) if y0 < 20 else 0) - (max(0, 4 - (y - y0)) if y0 > 20 else 0)
            for x in range(96):
                u = (x + 0.5 - cx) / half
                if abs(u) <= 1:
                    t = BAR[min(10, int((u + 1) / 2 * 11))]
                    a.set(x, y, STEEL[max(0, min(8, round(0.4 + 5.2 * t) + (1 if y == y0 + 1 else 0) - (2 if y in (y0 + 6, y1) else 0)))])
    for k in range(9):                                       # their bolts
        for y in (18, 114):
            x = 14 + k * 17 // 2
            a.rect(x, y, x + 1, y + 1, STEEL[6])
            a.set(x + 1, y + 1, STEEL[0])
    for x in range(4, 92):                                   # the stripe round its foot
        for j, y in enumerate(range(118, 124)):
            on = (x + j) % 12 < 6
            far = 0 if 14 < x < 70 else 2
            a.set(x, y, GILT[(6 if x < 60 else 5) - far] if on else STEEL[0])
    a.rect(38, 107, 57, 116, STEEL[1])                       # its plate
    a.rect(39, 108, 56, 115, STEEL[3])
    for y in range(108, 116):
        for x in range(40, 50):
            if trefoil(x + 0.5 - 44.5, y + 0.5 - 111.6, 3.9):
                a.set(x, y, GILT[7])
    for x, y in ((51, 110), (52, 110), (53, 110), (54, 110), (51, 112), (52, 112), (53, 112), (51, 114), (52, 114), (54, 114)):
        a.set(x, y, STEEL[6])
    a.outline(STEEL[0])
    return a


# ---- the vines that hang --------------------------------------------------------------------------------------------------------------------------

def overgrowth():
    """Rows: a stalk, a tip; then both withered. Three strands."""
    live = {"0": CACTUS[0], "1": CACTUS[1], "2": CACTUS[2], "3": CACTUS[3], "p": BLOOM[4], "P": BLOOM[5], "q": BLOOM[2]}
    dead = {"0": OAK[0], "1": OAK[1], "2": OAK[2], "3": OAK[3], "p": OAK[2], "P": OAK[3], "q": OAK[1]}
    stalk = (("...12...", "..0123..", "..012.3.", "...12.33", "...012..", ".3.0123.", "33.012..", "...12..."),
             ("...12...", "...012..", ".3.012..", "333012..", "...12.3.", "..01233.", "..012...", "...12..."),
             ("...12...", "..012...", "..0123..", "...1233.", "...12...", "3.012...", "33012...", "...12..."))
    tip = (("...12...", "..0123..", "...12.3.", "..012...", "..q1pq..", "..pPPp..", "...pp...", "........"),
           ("...12...", "...0123.", "33.012..", ".3.12...", "...012..", "...01...", "....1...", "........"),
           ("...12...", "..0123..", "..012.3.", "...123..", "..qpq...", "..pPp...", "...q....", "........"))
    cols = []
    for k in range(3):
        col = []
        for key in (live, dead):
            for rows in (stalk[k], tip[k]):
                a = Art(8, 8)
                a.rows(0, 0, rows, key)
                col.append(a)
        cols.append(col)
    return cols


# ---- the hall's lever -------------------------------------------------------------------------------------------------------------------------------

def lever(thrown):
    a = Art(32, 24)
    a.bar(3, 14, 28, 21, STEEL, 1, 6)                          # its block
    for x in range(2, 30):
        a.set(x, 13, STEEL[7 if x < 18 else 5])
        a.set(x, 14, STEEL[3])
        for y in (22, 23):
            a.set(x, y, GILT[7 if y == 22 else 5] if (x + y) % 8 < 4 else STEEL[0])
    a.rect(5, 16, 12, 20, STEEL[0])                          # a dial
    for x, y in ((6, 19), (6, 18), (7, 17), (8, 17), (9, 17), (10, 17), (11, 18), (11, 19)):
        a.set(x, y, FELL[3 if x < 9 else 5] if x < 10 or not thrown else EMBER[2], True)
    for k in range(3):
        a.set(8 + (k if thrown else -k) // 2, 19 - k, IVORY[4])
    for x in (20, 23, 26):                                   # its lamps
        a.rect(x, 17, x + 1, 18, (EMBER[2] if thrown else FELL[5]) if x != 23 else GILT[8], True)
        a.set(x, 19, STEEL[0])
        a.set(x + 1, 19, STEEL[0])
    a.rect(12, 11, 19, 13, STEEL[2])                         # the slot and the arm in it
    a.rect(13, 12, 18, 12, STEEL[0])
    x0, y0, x1, y1 = (16, 12, 24, 5) if thrown else (15, 12, 9, 3)
    n = 12
    for k in range(n + 1):
        x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
        a.set(x, y, STEEL[7])
        a.set(x + 1, y, STEEL[4])
        a.set(x + 2, y, STEEL[1])
    a.ell(x1 + 1, y1 - 0.5, 3.2, 3.2, lambda u, v: EMBER[3] if u + v < -0.8 else EMBER[2] if u + v < 0.1 else EMBER[1] if u + v < 0.9 else EMBER[0])
    a.outline(STEEL[0], lambda x, y: y > 13)
    return a


def levers():
    return [[lever(False)], [lever(True)]]


KINDS = {"WasteDrumTile": (drums, 2, 2), "SpecimenTankTile": (tanks, 3, 5), "FacilityConsoleTile": (consoles, 3, 2), "WarningSignTile": (signs, 2, 2), "CageLampTile": (lamp, 1, 1),
         "WasteCaskTile": (casks, 4, 5), "OvergrowthTile": (overgrowth, 1, 1), "ContainmentLeverTile": (levers, 4, 3)}


def preview(path, scale=5):
    im = Image.new("RGBA", (250, 190), (34, 40, 44, 255))
    y = 4
    x = 4
    for name, (fn, c, r) in KINDS.items():
        for col in fn():
            for a in col[:2]:
                if x + a.w > 246:
                    x, y = 4, y + 44
                im.alpha_composite(a.image(), (x, y))
                x += a.w + 4
    for k in range(2):
        im.alpha_composite(vessel(k == 1).image(), (146 - (100 if k == 0 else 0), 60))
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
        sys.exit()
    for name, (fn, c, r) in KINDS.items():
        cols = fn()
        export(tiled(cols, c, r), OUT + name + ".png")
        if any(x.lit for col in cols for x in col):
            export(tiled(cols, c, r, True), OUT + name + "_Glow.png")
    for name, broken in (("ContainmentVessel", False), ("ContainmentVessel_Broken", True)):
        v = vessel(broken)
        export(v.image(), OUT + name + ".png")
        export(v.image(True), OUT + name + "_Glow.png")
