"""Source for the Fel Firesaw (D4, 0.99.0; user, 2026-12-30: "add the firesaw upgrade it should be caled "Fel Firesaw" and crafted with cursed flames a firesaw and titanium/adamantine ... ensure cool design based on the original fire saw but
with the cursed flame aspect"). Run from the repo root:

    python -P art/mechanist/make_fel_firesaw_art.py [--preview FILE]

The Firesaw (make_firesaw_art.py) made over: the same chainsaw greatsword, canister, grip, hose, engine and bar, but
- the bar is a wider one of dark titanium, three slots cut through it with cursed fire in them, its chain with hooked teeth hot at their tips, running round the nose;
- the engine is a horned skull that has the bar between its jaws, its eye alight; behind it what is left of the engine block, its hazard stripes green;
- the canister is a cage of claws with a cursed flame in it; the hose to the engine glows as it pumps.
Modelled at 4 x 4 samples a pixel in the blade's own frame (x along it from the hand, y across it: + is the cutting edge) and laid on the diagonal by art/templates/sculpt.py, small things placed by hand. Six frames: the chain runs, the fire
flickers. What burns is on a sheet of its own as well (_Glow), drawn full-bright.

Outputs (Content/Mechanist/Weapons/, 2x nearest-neighbour):
    FelFiresaw.png, _Glow          the item (frame 0)
    FelFiresawSwing.png, _Glow     6 frames in the hand, 104 x 104 each, 2 px between them
    FelFiresawFire.png             6 frames of the right click's fire, 140 x 140 (the saw's frame grown up and right; their bottom-left corners meet)
    FelFiresawTrail.png, ...Fire   6 crescents each, as the Firesaw's, but torn like flame towards the tail
    FelFiresawBurn.png             8 frames: the whole slash left burning in the air, eaten away
The numbers the game needs are printed (Content/Mechanist/Weapons/FelFiresaw.cs).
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
from sculpt import Ell, Frame, Part, Poly, Tube, render  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Mechanist/Weapons/"
ST, EMP, GI, IV, FE, FL, RO = (RAMP[k] for k in ("steel", "emperor", "gilt", "ivory", "fellfire", "fel", "rogue"))
HOT = FL[7]                                                 # the heart of the flame
SIZE, FIRE = 54, 72
FRAMES = 6
HAND = (15.5, SIZE - 15.5)                                  # the hand, the swing's pivot, in the saw's frame (1x)
NOSE = 43.5                                                 # px from the hand to the bar's end
DIAG = -math.pi / 4
STEP = math.sqrt(2)                                          # a pixel along the diagonal
CHAIN = 3 * STEP                                            # from one tooth to the next: whole pixels, so every tooth is the same
SLOTS = ((20.6, 28.6), (31.4, 39.0))
CAGE = (-9.3, 0.0)
SKULL = (10.4, -0.2, 0.74)                                  # where the skull's own (9, 0) lies, and its size


class Bar:
    """The bar: a flat blade with a bevel at its spine and its edge, a shallow fuller between."""

    def __init__(self, pts):
        self.poly = Poly(pts)

    def bbox(self):
        return self.poly.bbox()

    def sample(self, x, y):
        if self.poly.sample(x, y) is None:
            return None
        ny = -0.92 if y < -3.4 else -0.55 if y < -2.3 else 0.10 if y < -1.3 else -0.20 if y < 1.2 else 0.30 if y < 2.6 else 0.66
        nx = -0.12 - 0.35 * max(0.0, (x - 36) / 6)
        m = math.sqrt(nx * nx + ny * ny + 0.36)
        return nx / m, ny / m, 0.6 / m


BAR = [(8, -4.7), (24, -4.9), (25, -4.1), (27.6, -5.0), (28.6, -4.2), (31.2, -5.0), (32.2, -4.2), (34.8, -5.0), (35.8, -4.3), (37.6, -4.6), (40.4, -3.5), (42.6, -1.6), (NOSE, 0.6), (41.6, 2.6), (39.0, 4.0), (8, 4.3)]


def edge_path():
    """Along the cutting edge and round the nose: points and the way out of the bar there."""
    pts = [(9 + k * 0.5, 4.7) for k in range(int((38.6 - 9) / 0.5) + 1)]
    cx, cy, r = 38.6, 0.0, 5.0
    for k in range(1, 26):
        a = math.pi / 2 - math.pi * 0.98 * k / 25
        pts.append((cx + r * 1.06 * math.cos(a), cy + r * math.sin(a)))
    out, far = [], 0.0
    for i, (x, y) in enumerate(pts):
        q, p = pts[min(len(pts) - 1, i + 1)], pts[max(0, i - 1)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        m = math.hypot(dx, dy) or 1
        if i:
            far += math.hypot(x - pts[i - 1][0], y - pts[i - 1][1])
        out.append((far, x, y, dx / m, dy / m))
    return out


PATH = edge_path()


def on_path(d):
    for (a, x0, y0, tx, ty), (b, x1, y1, _, _) in zip(PATH, PATH[1:]):
        if a <= d <= b:
            u = (d - a) / ((b - a) or 1)
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, tx, ty
    return None


def solid(k):
    """Everything that is metal, bone and leather, frame k."""
    f = Frame(*HAND, DIAG)
    p = []

    def add(name, shape, ramp, z, **kw):
        p.append(Part(name, shape, ramp, z, frame=f, **kw))
    # the bar, the chain on it, its teeth: hooked forward, running with the chain
    add("bar", Bar(BAR), EMP, 10, lo=2, hi=9, gain=1.12, dither=0.0)
    total = PATH[-1][0]
    add("chain", Tube([(x, y) for _, x, y, _, _ in PATH], [1.15] * len(PATH)), ST, 9, lo=0, hi=3, dither=0.0)
    for n in range(-1, 14):
        d = 1.1 + n * CHAIN + STEP * (k % 3)
        at = on_path(d) if 0 < d < total - 2.0 else None
        if at is None or at[0] < 19.0:
            continue
        x, y, tx, ty = at
        ox, oy = -ty, tx                                     # out of the bar: the path runs with it on its left
        a, b = (x - tx * 1.7 + ox * 0.4, y - ty * 1.7 + oy * 0.4), (x + tx * 1.5 + ox * 0.6, y + ty * 1.5 + oy * 0.6)
        tip, back = (x + ox * 4.0 + tx * 2.0, y + oy * 4.0 + ty * 2.0), (x + ox * 2.4 + tx * 0.1, y + oy * 2.4 + ty * 0.1)
        add("tooth", Poly([a, back, tip, b], tilt=(-0.5, -0.5)), ST, 8, lo=4, hi=8, dither=0.0, outline=False)
    # the engine block: a brass frame, hazard stripes in it, an exhaust under it
    add("exhaust", Tube([(5.8, 6.4), (4.9, 9.2)], [1.35, 1.15]), ST, 11, lo=1, hi=7, dither=0.0)
    add("frame", Poly([(2.6, -6.6), (9.0, -6.6), (9.0, 7.0), (2.6, 7.0)], tilt=(-0.45, -0.5)), GI, 12, lo=2, hi=8, dither=0.0)
    add("block", Poly([(4.0, -5.4), (9.0, -5.4), (9.0, 5.8), (4.0, 5.8)], tilt=(-0.1, -0.2)), ST, 13, lo=1, hi=3, dither=0.0, outline=False)
    # the skull: horn, spike, cranium, cheek, snout, brow, jaw, fangs; no bigger than its wielder can be seen behind (user, 0.97.0, of the Lockjaw: "right now is covers much of the player")
    q = lambda u, v: (SKULL[0] + (u - 9.0) * SKULL[2], SKULL[1] + v * SKULL[2])      # noqa: E731
    w = lambda *r: [n * SKULL[2] for n in r]                                      # noqa: E731
    add("horn", Tube([q(9.8, -8.0), q(7.4, -11.6), q(3.0, -13.2), q(-1.6, -12.0), q(-4.2, -9.2)], w(2.7, 2.4, 1.9, 1.3, 0.5)), IV, 22, lo=1, hi=5, gain=1.25)
    add("cranium", Ell(*q(12.0, -5.4), *w(5.4, 4.7)), IV, 20, lo=1, hi=5, gain=1.2)
    add("snout", Tube([q(14.0, -5.4), q(18.0, -5.2), q(21.4, -4.3)], w(3.7, 2.9, 1.9)), IV, 21, lo=1, hi=5, gain=1.2)
    add("cheek", Tube([q(10.4, -1.7), q(15.6, -2.1)], w(1.7, 1.1)), IV, 23, lo=2, hi=5, dither=0.0)
    add("brow", Tube([q(10.2, -8.3), q(13.8, -8.9), q(17.4, -7.3)], w(1.4, 1.7, 0.8)), IV, 24, lo=3, hi=5, gain=1.25, dither=0.0)
    add("jaw", Tube([q(8.6, 4.6), q(12.0, 7.6), q(16.6, 8.0), q(20.8, 6.2)], w(2.5, 2.6, 2.1, 1.0)), IV, 20, lo=0, hi=4, gain=1.1)
    for x0, y0, x1, y1, r in ((20.4, -3.2, 21.4, 0.8, 1.4), (16.4, -2.2, 16.8, 0.8, 1.1), (19.6, 5.6, 20.6, 1.8, 1.3)):
        add("fang", Tube([q(x0, y0), q(x1, y1)], w(r, 0.4)), IV, 25, lo=4, hi=5, dither=0.0, outline="outer")
    add("hinge", Ell(*q(8.8, 1.0), 1.9, 1.9, flat=0.25), GI, 26, lo=1, hi=9)
    # the grip, its rings, the cage's claws
    add("grip", Tube([(-6.6, 0), (3.2, 0)], [2.2, 2.2]), RO, 10, lo=0, hi=4, dither=0.0)
    for x in (-6.2, 1.8):
        add("ring", Tube([(x, -2.5), (x, 2.5)], [0.95, 0.95]), GI, 14, lo=2, hi=9, dither=0.0)
    add("cap", Tube([(-12.9, 0), (-15.0, 0)], [1.4, 0.4]), EMP, 16, lo=3, hi=9, dither=0.0)
    add("claw", Tube([(-6.8, -2.0), (-9.0, -3.8), (-11.6, -3.0), (-13.0, -0.4)], [0.85, 0.9, 0.9, 0.8]), EMP, 17, lo=3, hi=9, dither=0.0)
    add("claw", Tube([(-6.8, 2.0), (-9.0, 3.8), (-11.6, 3.0), (-13.0, 0.4)], [0.85, 0.9, 0.9, 0.8]), EMP, 17, lo=2, hi=8, dither=0.0)
    return p


def local(x, y, ox=0, oy=0):
    """A pixel's middle in the blade's frame."""
    dx, dy = x + 0.5 - ox - HAND[0], y + 0.5 - oy - HAND[1]
    c = math.sqrt(0.5)
    return (dx - dy) * c, (dx + dy) * c


def noise(x, y, seed=0):
    n = int(x) * 374761393 + int(y) * 668265263 + seed * 982451653
    n = (n ^ (n >> 13)) * 1274126177
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535


def soft(x, y, seed=0):
    """Smooth noise."""
    i, j = math.floor(x), math.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a, b, c, d = (noise(i + p, j + q, seed) for p, q in ((0, 0), (1, 0), (0, 1), (1, 1)))
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v


def heat(v):
    """A flame's colour by how hot it is there, or None."""
    return None if v < 0.16 else FE[2] if v < 0.26 else FE[3] if v < 0.40 else FE[4] if v < 0.56 else FE[5] if v < 0.72 else FE[7] if v < 0.90 else HOT


def saw(k):
    """Frame k: (its picture, what of it burns)."""
    px, _, own = render(solid(k), SIZE, SIZE, 0, 0, ss=5)
    glow = {}

    def lit(x, y, c):
        px[(x, y)] = c
        glow[(x, y)] = c
    t = k / FRAMES
    for y in range(SIZE):
        for x in range(SIZE):
            u, v = local(x, y)
            who = own.get((x, y))
            if who == "bar":
                for a, b in SLOTS:                              # the slots: fire behind them, brighter where the beat runs
                    if a + abs(v + 0.3) * 0.7 <= u <= b - abs(v + 0.3) * 0.7 and abs(v + 0.3) <= 1.2:
                        run = 0.5 + 0.5 * math.cos((u / 11.0 - t) * math.tau)
                        lit(x, y, heat(0.60 + 0.40 * run - (0.16 if min(u - a, b - u) < 0.8 else 0)))
                    elif a - 1.2 <= u <= b + 1.2 and abs(v + 0.3) <= 2.3:
                        px[(x, y)] = EMP[1 if v + 0.3 < 0 else 7]     # the slot's shadow over it, its lit lip under
            elif who == "chain":
                d = min(PATH, key=lambda q: (q[1] - u) ** 2 + (q[2] - v) ** 2)[0]
                link = int(math.floor(d / STEP + 0.25)) - k
                px[(x, y)] = ST[0] if link % 3 == 0 else ST[4] if link % 3 == 1 else ST[2]
            elif who == "tooth":
                out = v - 4.7 if u < 38.6 else math.hypot(u - 38.6, v) - 5.0
                if out > 2.7:
                    lit(x, y, FE[6])
                elif out > 2.0:
                    lit(x, y, FE[4])
                else:
                    px[(x, y)] = ST[7 if out > 1.1 else 5]
            elif who == "block":
                px[(x, y)] = FE[4 if v < 2 else 3] if int(math.floor((u * 0.9 + v) / 2.1)) % 2 == 0 else ST[0]
            elif who == "grip":
                px[(x, y)] = RO[(1 if v > 0.9 else 2) if math.floor((u + v * 0.6) / 1.9) % 2 == 0 else (4 if v < -0.6 else 3 if v < 1.0 else 2)]
    for y in range(SIZE):                                       # the flame in the cage, seen between its claws
        for x in range(SIZE):
            u, v = local(x, y)
            if own.get((x, y)) in ("claw", "cap", "ring", "grip"):
                continue
            du, dv = (u - CAGE[0]) / 3.5, v / 3.3
            d = math.hypot(du, dv)
            if d <= 1.0:
                c = heat(1.12 - 0.72 * d + 0.45 * (soft(u * 0.55 + k * 2.1, v * 0.55, 21) - 0.5))
                if c:
                    lit(x, y, c)
    c = math.sqrt(0.5)
    at = lambda u, v: (int(HAND[0] + (u + v) * c), int(HAND[1] + (v - u) * c))      # noqa: E731
    ex, ey = at(SKULL[0] + 5.2 * SKULL[2], SKULL[1] - 5.6 * SKULL[2])      # the eye: a deep socket under the brow, a slit of fire in it
    for i, j, q in ((-1, 0, ST[0]), (0, -1, ST[0]), (1, -2, ST[0]), (0, 0, HOT), (1, -1, FE[7]), (1, 0, FE[5]), (2, -1, FE[5]), (0, 1, ST[0]), (1, 1, ST[0]), (2, 0, ST[0]), (3, -1, ST[0]), (2, -2, ST[0])):
        if (ex + i, ey + j) in px:
            px[(ex + i, ey + j)] = q
            if q != ST[0]:
                glow[(ex + i, ey + j)] = q
    for u, v in ((SKULL[0] + 10.8 * SKULL[2], SKULL[1] - 5.6 * SKULL[2]),):      # the nostril
        if at(u, v) in px:
            px[at(u, v)] = IV[0]
    fx, fy = at(4.4, 10.8)                                      # the exhaust spits
    for i, j, q in (((0, 0, 7), (0, 1, 5), (1, 1, 4)), ((0, 0, 6), (-1, 1, 5), (0, 1, 6), (0, 2, 4)), ((0, 0, 7), (1, 0, 5), (0, 1, 4)), ((0, 0, 5), (0, 1, 3)), ((0, 0, 6), (-1, 1, 4), (0, 1, 5)), ((0, 0, 7), (0, 1, 6), (1, 1, 5), (0, 2, 3)))[k]:
        lit(fx + i, fy + j, FE[q])
    # the hose from the cage to the block, on the cutting side: ribs, its glow running
    last = None
    for n in range(90):
        s = n / 89
        u, v = -7.0 + 10.0 * s, 3.0 + 3.4 * math.sin(s * math.pi) + 1.6 * s
        x, y = at(u, v)
        if (x, y) == last:
            continue
        last = (x, y)
        on = (n // 7 - k) % 3
        if own.get((x, y)) in (None, "grip"):
            for i, j in ((1, 0), (0, 1), (1, 1)):
                px.setdefault((x + i, y + j), ST[0])
            if on == 0:
                lit(x, y, FE[6])
            else:
                px[(x, y)] = EMP[6 if on == 1 else 4]
    return px, glow


def picture(px, w=SIZE, h=SIZE):
    im = Image.new("RGBA", (w, h))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


# ---- the right click's fire -------------------------------------------------------------------------------------------------------------------------------------------------------------
JET = 18.0                                                   # px past the nose


def fire(k):
    """Cursed fire off the chain, trailing towards the hilt, and a forked jet past the nose. Light: no outline."""
    im = Image.new("RGBA", (FIRE, FIRE))
    up = FIRE - SIZE
    t = k / FRAMES
    for y in range(FIRE):
        for x in range(FIRE):
            u, v = local(x, y, 0, up)
            best = 0.0
            if 16 < u < NOSE + 3:                               # tongues off the edge: they lean back
                d = v - 5.4
                lean = u + d * 0.9
                swell = 0.40 + 0.60 * min(1.0, (u - 16) / 12)
                tongue = (0.30 + 0.90 * soft(lean * 0.34 + t * 6.0, 1.7, 5) ** 1.3) * 9.0 * swell
                lick = soft(lean * 0.62 + t * 9.0, d * 0.35 - t * 3.0, 8)
                if d > -1.2:
                    best = max(best, 1.05 - max(0.0, d) / max(1.0, tongue) - 0.42 * (1 - lick) - (0.5 if d < -0.4 else 0))
                e = -v - 4.6                                     # a thinner sheet along the spine
                if -0.6 < e < 4 and u > 24:
                    best = max(best, 0.72 - max(0.0, e) / (0.8 + 2.8 * soft(u * 0.4 + t * 6.0, 4.0, 12)) - 0.4 * (1 - soft(u * 0.7 + t * 8, e, 14)))
            if u > NOSE - 3:                                    # the jet: two horns of flame that cross and part
                s = (u - (NOSE - 3)) / (JET + 3)
                if s < 1.15:
                    wave = math.sin(t * math.tau - s * 5.0) * 2.2 * s
                    for side in (-1, 1):
                        mid = side * 3.6 * s ** 1.3 + wave * 0.7
                        wide = 4.9 * (1 - s) ** 0.7 * (0.8 + 0.5 * soft(u * 0.45 - t * 6.0, side * 3.0, 17)) if s < 1 else 0.0
                        if wide > 0.2:
                            best = max(best, 1.18 - abs(v - 0.3 - mid) / wide * 0.95 - 0.30 * s - 0.25 * (1 - soft(u * 0.6 - t * 8.0, v * 0.6, 19)))
            c = heat(best)
            if c:
                im.putpixel((x, y), c + (255,))
    rng = random.Random(70 + k)                                 # loose sparks
    for _ in range(9):
        u, v = rng.uniform(18, NOSE + JET), rng.uniform(8, 15)
        c = math.sqrt(0.5)
        x, y = int(HAND[0] + (u + v) * c), int(up + HAND[1] + (v - u) * c)
        if 0 <= x < FIRE and 0 <= y < FIRE:
            im.putpixel((x, y), FE[rng.choice((4, 5, 6))] + (255,))
    return im


# ---- the slash it leaves -------------------------------------------------------------------------------------------------------------------------------------------------------------------
ARM = 5.0                                                    # px from the shoulder to the hand (Firesaw's ARM_REACH, 1x)
TRAIL_FRAMES, TRAIL_STEP, PAD = 6, 24, 3
IN = ARM + 11.0
REACH, FIRE_REACH = ARM + NOSE + 1.5, ARM + NOSE + JET
SHEEN = (EMP[3], EMP[5], FE[2], FE[4], EMP[8], FL[6])


def geometry(hot):
    r = FIRE_REACH if hot else REACH
    span = math.radians(TRAIL_FRAMES * TRAIL_STEP)
    left = int(math.ceil(-r * math.cos(span))) + PAD
    top = int(math.ceil(r)) + PAD
    return left + int(math.ceil(r)) + PAD, top + PAD, left, top, r


def crescent(k, hot, eaten=0.0, seed=0):
    """The arc swept behind a blade that lies along +x from the pivot, (k + 1) steps of it: bright at the blade and its rim; its tail torn into flames that stream along it. eaten: 0 whole to 1 gone."""
    w, h, px, py, r1 = geometry(hot)
    span = math.radians((k + 1) * TRAIL_STEP)
    im = Image.new("RGBA", (w, h))
    p = im.load()
    for y in range(h):
        for x in range(w):
            dx, dy = x + 0.5 - px, y + 0.5 - py
            r, a = math.hypot(dx, dy), math.atan2(-dy, dx)
            if a < -0.03 or a > span or r > r1 + 0.4 or r < IN:
                continue
            u, depth = max(0.0, a) / span, (r - IN) / (r1 - IN)
            along = a * r
            torn = soft(along * 0.085 + seed * 3.1, r * 0.30, 33) * 0.62 + soft(along * 0.21, r * 0.62 + seed, 35) * 0.38
            still = eaten > 0                                   # left in the air it burns all along, not only at the blade
            v = (1 - u) ** (0.42 if still else 0.9) * (0.20 + 0.95 * depth ** 1.5) + (0.34 * (1 - u) if r > r1 - 1.6 else 0)
            v -= (1 - torn) * (0.18 + (0.45 if still else 0.85) * u) * (0.9 if hot else 0.6)
            v -= eaten * (0.55 + 0.9 * (1 - torn))
            if hot:
                c = heat(v * 1.12)
            else:
                n = int(v * 7.0)
                c = None if n <= 0 else SHEEN[min(5, n - 1)]
            if c:
                p[x, y] = c + (255,)
    return im


def burn(f, n=8):
    """The whole slash in the air, burning away: frame f of n."""
    return crescent(TRAIL_FRAMES - 1, True, eaten=0.06 + 0.72 * (f / (n - 1)) ** 1.15, seed=f * 0.35)


# ---- out ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def column(frames):
    w, h = frames[0].size
    im = Image.new("RGBA", (w, len(frames) * (h + 1) - 1))
    for k, q in enumerate(frames):
        im.paste(q, (0, k * (h + 1)))
    return im


def export(im, name):
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(OUT + name)
    print("wrote %s (%dx%d)" % (OUT + name, im.width * 2, im.height * 2))


def show(path, s=6):
    a = [saw(k) for k in range(FRAMES)]
    page = Image.new("RGB", (3 * 74 * s, 2 * 74 * s + 40), (30, 34, 42))
    page.paste((132, 140, 154), (int(1.5 * 74 * s), 0, page.width, 74 * s))
    for n, k in enumerate((0, 1)):
        big = picture(a[k][0]).resize((SIZE * s, SIZE * s), Image.NEAREST)
        page.paste(big, (10 + n * int(1.5 * 74 * s), 60), big)
    for n, k in enumerate((0, 2, 4)):
        cell = Image.new("RGBA", (FIRE, FIRE))
        cell.alpha_composite(picture(a[k][0]), (0, FIRE - SIZE))
        cell.alpha_composite(fire(k))
        big = cell.resize((FIRE * s, FIRE * s), Image.NEAREST)
        page.paste(big, (6 + n * 74 * s, 74 * s + 20), big)
    page.save(path)
    print("preview", path, page.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        return show(a.preview)
    frames = [saw(k) for k in range(FRAMES)]
    export(picture(frames[0][0]), "FelFiresaw.png")
    export(picture(frames[0][1]), "FelFiresaw_Glow.png")
    export(column([picture(f[0]) for f in frames]), "FelFiresawSwing.png")
    export(column([picture(f[1]) for f in frames]), "FelFiresawSwing_Glow.png")
    export(column([fire(k) for k in range(FRAMES)]), "FelFiresawFire.png")
    for hot in (False, True):
        export(column([crescent(k, hot) for k in range(TRAIL_FRAMES)]), "FelFiresawTrail%s.png" % ("Fire" if hot else ""))
        w, h, px, py, r = geometry(hot)
        print("trail%s: %d x %d game px, pivot (%d, %d), %.0f px from the shoulder" % (" (fire)" if hot else "", 2 * w, 2 * h, 2 * px, 2 * py, 2 * r))
    export(column([burn(f) for f in range(8)]), "FelFiresawBurn.png")
    print("saw %d, fire %d game px; the hand at (%.0f, %.0f) from the left and the top, (%.0f, %.0f) in the fire's; the bar from %.0f to %.0f px, the jet to %.0f" % (
        2 * SIZE, 2 * FIRE, 2 * HAND[0], 2 * HAND[1], 2 * HAND[0], 2 * (HAND[1] + FIRE - SIZE), 2 * 11, 2 * (NOSE + 1.5), 2 * (NOSE + JET)))


if __name__ == "__main__":
    main()
