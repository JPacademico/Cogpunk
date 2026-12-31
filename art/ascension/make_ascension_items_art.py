"""Source for the Ascension Table, its orbs and what the Banned Cultist throws (D4), 0.101.0, 2026-12-31. Run from the repo root:

    python -P art/ascension/make_ascension_items_art.py [--preview FILE]

User, 2026-12-31: the "Ascention Table", "cog-orbs", the "hollow orb" ("tooltip of the hollow orb should say whitch stat is there"), the "fel orb", the "cleansing orb" and the "divination orb". Each orb is known by its
outline before its colour: the Cog Orb is a cog of brass round a warm glass, the Fel Orb a burning ball in iron claws, the Hollow Orb an empty bulb in a brass cage (full, its light takes the colour of its stat: _Core, white here),
the Cleansing Orb a pale pearl between two silver wings, the Divination Orb a star in an astrolabe's rings.
The table: a violet stone altar of the cult's, brass on its edges, their cloth over its front, a candle at each end; over it an orb floats in a ring of brass that turns (8 frames of 6 ticks; the lights on the _Glow sheet).
Outputs: Content/Ascension/Items/*.png, Content/Ascension/Tiles/AscensionTableTile.png, _Glow, _Highlight, Content/Town/RawCogOrb.png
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

R = {k: [tuple(c) for c in v] for k, v in RAMP.items()}
GILT, STONE, STEEL, CLOTH = R["gilt"], R["rogue"], R["steel"], R["witch"]
L = (-0.55, -0.62, 0.56)
FRAMES = 8


def clamp(v, a, b):
    return a if v < a else b if v > b else v


class Pic:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.px = self.im.load()
        self.w, self.h = w, h

    def put(self, x, y, c):
        if c is not None and 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = tuple(c[:3]) + (255,)

    def has(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and self.px[x, y][3] > 0

    def rows(self, x0, y0, rows, key):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in key:
                    self.put(x0 + dx, y0 + dy, key[ch])


def ball(p, cx, cy, r, ramp, lo=0, hi=None, inner=None, rim=True):
    """A glass ball: lit from the upper left, light gathering again at its lower right; `inner(dx, dy, d)` may colour what is in it."""
    hi = len(ramp) - 1 if hi is None else hi
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > r + 0.3:
                continue
            nz = math.sqrt(max(0.0, 1 - (d / (r + 0.3)) ** 2))
            n = dx / (r + 0.3) * L[0] + dy / (r + 0.3) * L[1] + nz * L[2]
            if rim and d > r - 0.75:
                p.put(x, y, ramp[lo + (1 if n > 0.35 else 0)])
                continue
            c = inner(dx, dy, d) if inner else None
            if c is None:
                back = max(0.0, (dx + dy) / (r * 1.42)) ** 2 * 0.55
                c = ramp[int(clamp(round(lo + 1 + (hi - lo - 1) * clamp(n * 0.95 + back, 0, 1)), lo + 1, hi))]
            p.put(x, y, c)


def glint(p, x, y, white=(255, 255, 255), soft=None):
    p.put(x, y, white)
    if soft:
        p.put(x + 1, y, soft)
        p.put(x, y + 1, soft)


def teeth(p, cx, cy, r, count, out, ramp, turn=0.0, wide=0.30):
    """A cog's rim: a band of brass with teeth, lit from the upper left."""
    for y in range(p.h):
        for x in range(p.w):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            a = (math.atan2(dy, dx) / (2 * math.pi) * count + turn) % 1.0
            edge = r + (out if abs(a - 0.5) < wide else 0)
            if not r - 1.7 <= d <= edge + 0.35:
                continue
            n = (dx * -0.62 + dy * -0.78) / max(d, 1e-3)
            v = 4.6 + n * 3.0
            open_ = d > edge - 0.6
            p.put(x, y, ramp[0] if open_ and n < 0.25 else ramp[1] if open_ else ramp[int(clamp(round(v), 1, 8))])


def cog_orb():
    """A warm glass in a rim of brass teeth; the light in it is cut by the shadow of the cog that hangs there."""
    p = Pic(14, 14)
    teeth(p, 6.5, 6.5, 5.7, 10, 1.2, GILT, turn=0.5, wide=0.27)
    A = R["amber"]

    def warm(dx, dy, d):
        a = math.atan2(dy, dx) / (2 * math.pi) * 6
        cog_ = d < 1.9 + (0.75 if abs(a % 1.0 - 0.5) < 0.26 else 0)
        if cog_:
            return GILT[1] if d > 0.9 else A[5]
        return A[int(clamp(round(5.4 - d * 0.85 + (0.9 if dx + dy < -2 else 0)), 0, 5))]
    ball(p, 6.5, 6.5, 4.5, [GILT[0], GILT[2]] + A, inner=warm)
    glint(p, 4, 3, (255, 255, 255), GILT[9])
    p.put(3, 4, GILT[9])
    return p.im


def enchanted_orb():
    """The Cog Orb's own shape in silver, 0.102.0: its glass has turned to a cold violet with a star caught in it, and sparks hang round it."""
    p = Pic(16, 16)
    teeth(p, 7.5, 7.5, 5.7, 10, 1.2, STEEL, turn=0.5, wide=0.27)
    E = [(18, 21, 38), (34, 26, 69), (70, 58, 147), (124, 107, 224), (198, 189, 255), (255, 255, 255)]

    def cold(dx, dy, d):
        a = math.atan2(dy, dx) / (2 * math.pi) * 6
        if d < 1.9 + (0.75 if abs(a % 1.0 - 0.5) < 0.26 else 0) and not (abs(dx) < 0.6 or abs(dy) < 0.6):
            return E[1]
        return E[int(clamp(round(4.0 - d * 0.62 + (0.8 if dx + dy < -2 else 0)), 1, 4))]
    ball(p, 7.5, 7.5, 4.5, [STEEL[0], STEEL[3]] + E[1:5], inner=cold)
    for x, y, i in ((7, 7, 5), (8, 7, 5), (7, 8, 5), (8, 8, 4), (7, 6, 4), (7, 5, 4), (6, 7, 4), (5, 7, 3), (9, 7, 4), (10, 7, 3), (7, 9, 4), (7, 10, 3)):
        p.put(x, y, E[i])
    glint(p, 5, 4, (255, 255, 255), E[4])
    for x, y, i in ((14, 1, 4), (13, 1, 3), (15, 1, 3), (14, 0, 3), (14, 2, 3), (1, 13, 4), (0, 14, 3)):
        p.put(x, y, E[i])
    return p.im


def exalted_orb():
    """The same once more, 0.102.0: every other tooth has grown into a ray of gold, and its glass is so bright that only the cog's shadow is left in it."""
    p = Pic(18, 18)
    c = 8.5
    for y in range(18):
        for x in range(18):
            dx, dy = x - c, y - c
            d = math.hypot(dx, dy)
            a = (math.atan2(dy, dx) / (2 * math.pi) * 8) % 1.0
            off = min(a, 1.0 - a)
            straight = round((math.atan2(dy, dx) / (2 * math.pi) * 8)) % 2 == 0
            far = 8.9 if straight else 7.3
            wide = 0.46 * (far - d) / (far - 5.0) if d > 5.0 else 0
            if 5.0 < d <= far and off <= max(0.07, wide):
                lit = (dx * -0.62 + dy * -0.78) / max(d, 1e-3)
                p.put(x, y, GILT[int(clamp(round(6.2 + lit * 2.6 - (d - 5.0) * 0.35), 2, 9))])
    teeth(p, c, c, 5.6, 8, 0.0, GILT, wide=0.0)
    B = [GILT[1], GILT[5], (243, 175, 47), (253, 192, 77), (255, 233, 126), (255, 250, 222), (255, 255, 255)]

    def bright(dx, dy, d):
        a = math.atan2(dy, dx) / (2 * math.pi) * 6
        if 0.9 < d < 1.9 + (0.75 if abs(a % 1.0 - 0.5) < 0.26 else 0):
            return GILT[5]
        return B[int(clamp(round(6.4 - d * 0.75 + (0.8 if dx + dy < -2 else 0)), 3, 6))]
    ball(p, c, c, 4.4, [GILT[1], GILT[4]] + B[2:], inner=bright)
    glint(p, 6, 5)
    return p.im


def fel_orb():
    p = Pic(14, 15)
    F = R["fellfire"]
    swirl = random.Random(4)

    def fire(dx, dy, d):
        a = math.atan2(dy, dx)
        v = 0.5 + 0.5 * math.sin(a * 2 + d * 1.35 + 0.6)
        heat = 3.2 + v * 3.4 - d * 0.42 + (1.3 if d < 1.6 else 0) + swirl.uniform(-0.3, 0.3)
        return F[int(clamp(round(heat), 1, 7))]
    ball(p, 6.5, 7.5, 5.0, F, inner=fire)
    I = R["iron"]
    key = {"k": I[0], "a": I[1], "b": I[2], "c": I[3], "d": I[4], "r": R["crimson"][3]}
    p.rows(0, 0, (
        "...k......k...",
        "..kck....kbk..",
        "..kbak..kabk..",
        ".kcbk....kbak.",
        "kcbk......kbk.",
        "kbak......kak.",
        "kbk........kk.",
        "kak........kk.",
        "kbk........kak",
        "kcak......kbak",
        ".kcbk....kabk.",
        "..kcbkkkkbak..",
        "...kcbbbbak...",
        "....kkcakk....",
        ".....kkkk.....",
    ), key)
    p.put(6, 6, F[7])
    p.put(7, 7, (255, 255, 255))
    return p.im


def cage(p):
    """The Hollow Orb's brass: a cap with a ring, a foot, two ribs."""
    key = {"k": GILT[0], "a": GILT[2], "b": GILT[4], "c": GILT[6], "d": GILT[8], "o": None}
    p.rows(3, 0, (".kkkk...", "kdcbak..", ".kccak.."), key)
    p.rows(4, 12, ("kcbbak", ".kkkk."), key)
    for y in range(3, 12):
        t = (y - 7) / 4.6
        w = math.sqrt(max(0.0, 1 - t * t))
        for s, i in ((-1, 6), (1, 3)):
            p.put(int(clamp(round(6.5 + s * 4.9 * w), 2, 11)), y, GILT[i + (1 if y < 6 and s < 0 else 0)])


def hollow_orb():
    p = Pic(14, 14)
    V = [(22, 10, 36), (42, 20, 66), (66, 32, 102), (94, 50, 140), (126, 76, 176), (162, 112, 208)]

    def empty(dx, dy, d):
        v = 0.7 + max(0.0, (dx + dy) / 6.0) * 2.6 + (0.9 if d > 3.4 else 0)          # dark, but for the light that slides along its far side
        return V[int(clamp(round(v), 0, 4))]
    ball(p, 6.5, 7.0, 4.8, V, inner=empty)
    cage(p)
    glint(p, 4, 5, (206, 164, 236))
    p.put(4, 6, V[4])
    return p.im


def filled_orb():
    p = Pic(14, 14)
    G = STEEL

    def dim(dx, dy, d):
        return G[int(clamp(round(1.2 + (4.4 - d) * 0.75 + max(0.0, (dx + dy) / 6.0)), 1, 5))]
    ball(p, 6.5, 7.0, 4.8, [(22, 10, 36), (42, 20, 66), (66, 32, 102), (94, 50, 140)], inner=dim)
    cage(p)
    glint(p, 4, 5)
    core = Pic(14, 14)
    for y in range(14):
        for x in range(14):
            d = math.hypot(x - 6.5, y - 7.0)
            if d < 3.9:
                v = 255 if d < 1.3 else 226 if d < 2.4 else 176 if d < 3.2 else 120
                if (x, y) != (4, 5):
                    core.put(x, y, (v, v, v))
    for x, y in ((6, 6), (7, 6)):
        core.put(x, y, (255, 255, 255))
    return p.im, core.im


def cleansing_orb():
    p = Pic(18, 14)
    W = [(84, 70, 120), (152, 136, 176), (198, 189, 255), (255, 214, 214), (238, 241, 243), (255, 255, 255)]      # a pearl: lilac in its shadow, rose in its light
    S = STEEL
    key = {"k": S[1], "a": S[4], "b": S[6], "c": S[7], "d": S[8], "w": (255, 255, 255)}
    p.rows(0, 1, (
        "kk..............kk",
        "kdkk..........kkck",
        ".kwdk........kdck.",
        ".kcwck......kdcbk.",
        "..kbdck....kccak..",
        "..kkccbk..kcbkk...",
        "...kabck..kbak....",
        "....kkbk..kkk.....",
        "......k...k.......",
    ), key)
    ball(p, 8.5, 7.0, 4.6, W, lo=1, hi=5)
    for x, y, c in ((9, 7, 0), (10, 7, 0), (8, 8, 0), (9, 8, 1), (10, 8, 1), (9, 9, 0), (10, 9, 0), (11, 8, 0)):      # its rose heart, seen through it
        p.put(x, y, ((255, 214, 214), (250, 150, 178))[c])
    glint(p, 6, 5)
    for x, y in ((6, 11), (7, 12), (8, 12), (9, 12), (10, 12), (11, 11)):
        p.put(x, y, S[6] if x < 9 else S[4])
    return p.im


def divination_orb():
    p = Pic(16, 16)
    A = [(18, 21, 38), (31, 38, 68), (46, 58, 100), (66, 86, 136), (96, 122, 172), (144, 168, 208)]
    stars = {(5, 9), (10, 5), (11, 9), (6, 5), (9, 11)}

    def sky(dx, dy, d):
        x, y = round(dx + 7.5), round(dy + 7.5)
        if (x, y) in stars:
            return (198, 189, 255)
        return A[int(clamp(round(1.2 + max(0.0, (dx + dy) / 6) * 2.4 + (0.8 if dy > 1.6 else 0)), 1, 4))]
    ball(p, 7.5, 7.5, 5.0, A, inner=sky)
    # an astrolabe: the great ring upright round it, a second one leaning across, its near half over the ball
    for q in range(300):
        t = q / 300 * 2 * math.pi
        x, y = 7.5 + 6.9 * math.cos(t), 7.5 + 6.9 * math.sin(t)
        lit = -math.cos(t) * 0.6 - math.sin(t) * 0.8
        p.put(round(x), round(y), GILT[int(clamp(round(4.4 + lit * 3.4), 1, 8))])
    for q in range(300):
        t = q / 300 * 2 * math.pi
        ex, ey = 6.6 * math.cos(t), 2.1 * math.sin(t)
        x, y = 7.5 + ex * math.cos(-0.5) - ey * math.sin(-0.5), 7.5 + ex * math.sin(-0.5) + ey * math.cos(-0.5)
        if math.sin(t) > 0.05 and math.hypot(x - 7.5, y - 7.5) < 6.2:
            p.put(round(x), round(y) + 1, GILT[7 if math.cos(t) < 0 else 5])
    W, H1, H2 = (255, 255, 255), (198, 189, 255), (124, 107, 224)
    for x, y, c in ((7, 2, H1), (7, 3, W), (7, 4, W), (6, 5, H2), (7, 5, W), (8, 5, H2), (3, 6, H2), (4, 6, H1), (5, 6, W), (6, 6, W), (7, 6, W), (8, 6, W), (9, 6, W), (10, 6, H1), (11, 6, H2), (6, 7, H2), (7, 7, W), (8, 7, H2),
                    (7, 8, W), (7, 9, H1)):
        p.put(x, y, c)
    for x, y in ((7, 0), (0, 7), (15, 7), (7, 15)):
        p.put(x, y, GILT[8 if y == 0 or x == 0 else 3])
    return p.im


def raw_orb():
    p = Pic(8, 8)
    A = R["amber"]
    ball(p, 3.5, 3.5, 3.2, [GILT[0], GILT[2], GILT[4]] + A[2:6])
    p.put(2, 2, (255, 255, 255))
    p.put(5, 1, GILT[7])
    p.put(6, 5, GILT[5])
    return p.im


# ---- the table ---------------------------------------------------------------------------------------------------------------------------------------------------

TW, TH = 32, 25


def altar(p, glow):
    """The still part: plinth, pillar, slab, cloth, candles' sticks."""
    rnd = random.Random(12)

    def stone(x0, y0, x1, y1, base):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                edge = x == x0 or x == x1 or y == y1
                v = base + (1.0 if y == y0 else 0) + (0.7 if x == x0 + 1 else -0.7 if x == x1 - 1 else 0) + rnd.uniform(-0.45, 0.45)
                p.put(x, y, STONE[0] if edge and y != y0 else STONE[int(clamp(round(v), 0, 5))])
    stone(3, 21, 28, 24, 2.3)
    stone(5, 19, 26, 20, 2.0)
    stone(7, 14, 24, 18, 1.7)
    for x in (8, 23):                                                        # carved grooves on the pillar
        for y in range(15, 19):
            p.put(x, y, STONE[0])
            p.put(x + 1, y, STONE[3])
    stone(1, 10, 30, 13, 2.8)
    for x in range(1, 31):                                                  # brass along the slab's lip
        p.put(x, 10, GILT[7 if x < 10 else 6 if x < 22 else 4])
        p.put(x, 11, GILT[3 if x < 20 else 2])
    for x in (1, 30):
        p.put(x, 10, GILT[1])
        p.put(x, 11, GILT[0])
    for x in range(3, 29):
        p.put(x, 21, GILT[5 if x < 14 else 3]) if x % 5 != 0 else p.put(x, 21, GILT[1])
    # the cloth over the front, their cog on it
    for y in range(11, 21):
        half = 5 if y < 19 else 5 - (y - 18)
        for x in range(16 - half, 16 + half):
            side = x - (16 - half)
            v = 3 + (1 if side in (1, 2) else 0) - (1 if side > 2 * half - 3 else 0) - (1 if (x + 1) % 4 == 0 else 0)
            p.put(x, y, CLOTH[0] if side == 0 or side == 2 * half - 1 else CLOTH[int(clamp(v, 1, 5))])
        p.put(16 - half, y, CLOTH[1])
    for y in (11, 12):
        for x in range(11, 21):
            p.put(x, y, GILT[(6 if y == 11 else 3) - (1 if x > 16 else 0)])
    sign = ("..#.#..", ".#####.", "###.###", ".#...#.", "###.###", ".#####.", "..#.#..")                    # their sign
    for dy, row in enumerate(sign[1:6]):
        for dx, ch in enumerate(row):
            if ch == "#":
                p.put(12 + dx + (1 if dx > 3 else 0), 13 + dy, GILT[7 if dx + dy < 5 else 5 if dx + dy < 8 else 3])
                if dx == 3:
                    p.put(13 + dx, 13 + dy, GILT[5])
    for x, y in ((15, 15), (16, 15)):
        p.put(x, y, R["aether"][3 if x == 15 else 2])
        glow.put(x, y, R["aether"][3 if x == 15 else 2])
    # runes on the slab
    for x in (4, 7, 24, 27):
        for dx, dy in ((0, 0), (1, 1)) if x % 2 == 0 else ((1, 0), (0, 1)):
            p.put(x + dx, 12 + dy, R["aether"][2])
            glow.put(x + dx, 12 + dy, R["aether"][2])
    # candlesticks
    for x in (3, 27):
        for y, i in ((9, 5), (8, 6), (7, 3)):
            p.put(x, y, GILT[i])
            p.put(x + 1, y, GILT[max(0, i - 2)])
        p.put(x - 1, 7, GILT[4])
        p.put(x + 2, 7, GILT[1])
        for y in (5, 6):
            p.put(x, y, R["ivory"][4])
            p.put(x + 1, y, R["ivory"][2])


def flame(p, glow, x, f):
    A = R["aether"]
    shape = ((0, 4), (0, 3), (0, 2)) if f % 4 < 2 else ((0, 4), (1, 3), (1, 2)) if f % 4 == 2 else ((0, 4), (0, 3), (1, 2))
    for k, (dx, y) in enumerate(shape):
        for q in (p, glow):
            q.put(x + dx, y, (A[3], A[3], A[2])[k])
    for q in (p, glow):
        q.put(x + 1, 4, A[2])


def halo(p, glow, cx, cy, r, out, count, f, floor, portal):
    """Half a cog wheel that stands behind the slab, and what turns in it: arms of violet light wound round the orb."""
    P = [(22, 10, 36), (42, 20, 66), (66, 32, 102), (94, 50, 140), (126, 76, 176), (162, 112, 208)]
    for y in range(floor):
        for x in range(p.w):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d < portal:
                v = 0.5 + 0.5 * math.sin(3 * math.atan2(dy, dx) + d * 1.25 - f / FRAMES * 2 * math.pi)
                i = int(clamp(round(0.4 + v * 3.6 + (portal - d) * 0.16 - (1.4 if d > portal - 1 else 0)), 0, 5))
                p.put(x, y, P[i])
                if i >= 3:
                    glow.put(x, y, P[i])
    q = Pic(p.w, p.h)
    teeth(q, cx, cy, r, count, out, GILT, turn=f / FRAMES, wide=0.27)
    for y in range(floor):
        for x in range(p.w):
            if q.has(x, y):
                p.put(x, y, q.px[x, y])
                if glow.has(x, y):
                    glow.px[x, y] = (0, 0, 0, 0)


ORB = [(34, 26, 69), (70, 58, 147), (70, 58, 147), (124, 107, 224), (124, 107, 224), (198, 189, 255), (255, 255, 255)]


def table_frame(f):
    p, glow = Pic(TW, TH), Pic(TW, TH)
    halo(p, glow, 15.5, 10.5, 8.6, 2.0, 14, f, 10, 7.2)
    altar(p, glow)
    flame(p, glow, 3, f)
    flame(p, glow, 27, f + 2)
    bob = (0, 0, 0, 1, 1, 1, 1, 0)[f]
    cx, cy = 15.5, 5.5 + bob
    ball(p, cx, cy, 2.9, ORB, lo=0, hi=6)
    ball(glow, cx, cy, 2.9, ORB, lo=1, hi=6)
    for q in (p, glow):
        q.put(14, 4 + bob, (255, 255, 255))
        q.put(15, 4 + bob, ORB[5])
    return p.im, glow.im


def tiles(frames, name):
    """Cut into 16 px tiles with vanilla's 2 px between them, the last row 18 px tall."""
    big = [im.resize((TW * 2, TH * 2), Image.NEAREST) for im in frames]
    sheet = Image.new("RGBA", (4 * 18, 56 * len(big)), (0, 0, 0, 0))
    for k, im in enumerate(big):
        for i in range(4):
            for j, (y, h) in enumerate(((0, 16), (16, 16), (32, 18))):
                sheet.paste(im.crop((i * 16, y, i * 16 + 16, y + h)), (i * 18, k * 56 + j * 18))
    os.makedirs(os.path.dirname(name), exist_ok=True)
    sheet.save(name)
    print("wrote", name, sheet.size)


def highlight(im):
    """Vanilla's outline for smart interact: the silhouette's edge, white."""
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    a, b = im.load(), out.load()
    for y in range(im.height):
        for x in range(im.width):
            if a[x, y][3] and any(not (0 <= x + dx < im.width and 0 <= y + dy < im.height) or not a[x + dx, y + dy][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                b[x, y] = (255, 255, 255, 255)
    return out


def table_icon():
    """The item: the altar alone, small, its orb close over it."""
    p = Pic(22, 19)
    q = Pic(TW, TH)
    key = {"k": STONE[0], "a": STONE[1], "b": STONE[2], "c": STONE[3], "d": STONE[4], "g": GILT[6], "G": GILT[8], "h": GILT[3], "i": GILT[1], "v": CLOTH[2], "V": CLOTH[4], "w": CLOTH[1], "p": R["ivory"][4], "P": R["ivory"][2],
           "f": R["aether"][3], "F": R["aether"][2]}
    p.rows(0, 0, (
        "......................",
        "......................",
        ".f..................f.",
        ".F..................F.",
        ".p..................p.",
        ".P..................P.",
        ".h..................h.",
        "GGGggggggggggggggggghi",
        "hhhhhhhhhhhhhhhhhhiiik",
        "kdccFcchGGggggggchFcbk",
        ".kkccbchvVVvvvwwhcbkk.",
        "...kcckwVgGggwvwkbbk..",
        "...kcbkwVgFFgvvwkbak..",
        "...kcbkwVgFFgvvwkbak..",
        "...kcckwVgggGwvwkbak..",
        "..kcccckwVVvvvwkccbak.",
        ".khhghhhkwVvvwkhhhhhik",
        ".kdcccccbkwwwkbccbbbak",
        ".kkkkkkkkkkkkkkkkkkkkk",
    ), key)
    back = Pic(22, 19)
    halo(back, Pic(22, 19), 10.5, 7.2, 5.6, 1.6, 12, 0, 7, 4.4)
    ball(back, 10.5, 3.9, 1.9, ORB, lo=0, hi=6)
    back.put(10, 3, (255, 255, 255))
    for y in range(7):
        for x in range(22):
            if back.has(x, y) and not p.has(x, y):
                p.put(x, y, back.px[x, y])
    return p.im


def all_items():
    full, core = filled_orb()
    return {"CogOrb": cog_orb(), "EnchantedCogOrb": enchanted_orb(), "ExaltedCogOrb": exalted_orb(), "FelOrb": fel_orb(), "HollowOrb": hollow_orb(), "FilledHollowOrb": full, "FilledHollowOrb_Core": core, "CleansingOrb": cleansing_orb(), "DivinationOrb": divination_orb(), "AscensionTable": table_icon()}


def preview(items, frames, path):
    page = Image.new("RGBA", (1500, 760), (58, 62, 84, 255))
    for y in range(0, 230):
        for x in range(750, 1500):
            page.putpixel((x, y), (186, 206, 228, 255))
    for half in (0, 750):
        x = half + 14
        for n in ("CogOrb", "EnchantedCogOrb", "ExaltedCogOrb", "FelOrb", "HollowOrb", "FilledHollowOrb", "CleansingOrb", "DivinationOrb"):
            im = items[n]
            if n == "FilledHollowOrb":
                im = im.copy()
                c = items["FilledHollowOrb_Core"]
                tint = Image.new("RGBA", c.size)
                tint.putdata([(int(q[0] * 236 / 255), int(q[1] * 84 / 255), int(q[2] * 60 / 255), q[3]) for q in list(c.getdata())])
                im.alpha_composite(tint)
            big = im.resize((im.width * 5, im.height * 5), Image.NEAREST)
            page.alpha_composite(big, (x, 20))
            page.alpha_composite(im.resize((im.width * 2, im.height * 2), Image.NEAREST), (x + 10, 150))
            x += big.width + 14
    for k in (0, 3):
        a, g = frames[k]
        page.alpha_composite(a.resize((TW * 14, TH * 14), Image.NEAREST), (20 + (470 if k else 0), 280))
    a, g = frames[0]
    page.alpha_composite(g.resize((TW * 14, TH * 14), Image.NEAREST), (980, 280))
    page.save(path)
    print("wrote", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    made = all_items()
    for name, im in made.items():
        export(im, "Content/Ascension/Items/" + name + ".png")
    export(raw_orb(), "Content/Town/RawCogOrb.png")
    frames = [table_frame(f) for f in range(FRAMES)]
    tiles([q[0] for q in frames], "Content/Ascension/Tiles/AscensionTableTile.png")
    tiles([q[1] for q in frames], "Content/Ascension/Tiles/AscensionTableTile_Glow.png")
    tiles([highlight(q[0]) for q in frames], "Content/Ascension/Tiles/AscensionTableTile_Highlight.png")
    if a.preview:
        preview(made, frames, a.preview)
