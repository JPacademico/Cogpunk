"""What the Orbullom's research calls out of its sky (D4), 0.94.0. Run from the repo root:

    python -P art/artifacts/orbullom/make_orbullom_sky_art.py [--preview FILE]

User, 2026-12-29: "build the artifact node chain for orbullom." The globe itself stays the one the user approved (make_orbullom_art.py, imported here and not touched): its two transformations change the sky in the
glass, not the glass nor the ring. Everything is drawn three times over, a column each: the sky as it fell (green and violet), HOLLOW (it has fallen into itself: a black hole), RADIANT (one of its stars has come up).

Outputs, Content/Artifacts/Orbullom/:
    OrbullomHollow.png, OrbullomRadiant.png     the globe in its ring, as Orbullom.png: FRAMES pictures under each other
    OrbullomMotes.png       the little stars that go round it: unlit, lit, and one a gift has been counted on; a row a form
    OrbStar.png             a star on its way, STAR_FRAMES rows
    OrbWish.png             the star that can be caught: WISH_FRAMES pictures of it turning
    OrbComet.png            the comet, two columns a form (the Amber Hammer's meteor in glass: its painter is asked)
    OrbComet_Burst.png      what it does where it falls, two columns each for the sky and the sun
    OrbHole.png             the black hole: it opens, turns, closes; two columns
    OrbSkyfall.png          its wearer as a falling star, STAR_FRAMES rows
    Node_<Name>.png         the research nodes' icons; Starborn.png, SkyMending.png: the two buffs'
    OrbullomArtData.cs      the sizes
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
for d in (".", "../amber_hammer", "../../templates", "../../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
import make_amber_forms_art as fire  # noqa: E402
import make_orbullom_art as base  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Artifacts/Orbullom/"
R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
GH, SP, WI, RO, AM, GI, AR, IV, EMP, SUN, BLOOM = (R[k] for k in ("ghost", "ghedalar_spirit", "witch", "rogue", "amethyst", "gilt", "amber", "ivory", "emperor", "umbu_gold", "bloom"))
WHITE, CLEAR = (255, 255, 255), (0, 0, 0, 0)
FRAMES, SIZE = base.FRAMES, base.SIZE
FORMS = ("Sky", "Hollow", "Radiant")
# a star's four colours from its hem to its heart, by form
GLINT = ((SP[2], GH[3], GH[5], WHITE), (WI[3], AM[3], AM[5], WHITE), (AR[1], AR[4], SUN[4], WHITE))
LOOKS = (
    fire.Look([GH[0], SP[2], GH[3], GH[4], GH[5], WHITE], SP[0], (WI[3], SP[2], GH[3], GH[4], WHITE), (WI[1], WI[0]), None),
    fire.Look([EMP[0], WI[0], WI[1], WI[2], WI[4], AM[5]], EMP[0], (WI[1], WI[3], AM[3], AM[4], WHITE), (WI[1], WI[0]), None),
    fire.Look([AR[0], AR[2], AR[4], SUN[3], SUN[4], WHITE], AR[0], (AR[0], AR[2], AR[4], SUN[3], WHITE), (R["carmine"][1], AR[0]), None),
)


# ---- the two other skies ------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def glass(px, ramp):
    """The shell of it, which stands still (make_orbullom_art.globe's last pass, in the form's own light)."""
    half = SIZE / 2
    rad = half - 0.35
    for y in range(SIZE):
        for x in range(SIZE):
            if not px[x, y][3]:
                continue
            dx, dy = (x + 0.5 - half) / rad, (y + 0.5 - half) / rad
            r, light = math.hypot(dx, dy), -(dx * 0.60 + dy * 0.80)
            out = any(not (0 <= x + i < SIZE and 0 <= y + j < SIZE) or not px[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if out:
                px[x, y] = ramp[3 if light > 0.62 else 2 if light > 0.15 else 1 if light > -0.45 else 0] + (255,)
            elif r > 0.74 and -0.98 < light / max(r, 0.01) < -0.80:
                px[x, y] = ramp[4] + (255,)
    for i, j, c in ((4, 2, WHITE), (5, 2, ramp[5]), (3, 3, WHITE), (2, 4, ramp[5]), (3, 4, ramp[4])):
        px[i, j] = c + (255,)


def hollow(f):
    """The sky has fallen into itself: a black disc with a thread of light round it, a leaning wheel of what is falling in, its far half bent up over the top."""
    a, im, half = f / FRAMES * math.tau, Image.new("RGBA", (SIZE, SIZE)), SIZE / 2
    rad, px = half - 0.35, im.load()
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = (x + 0.5 - half) / rad, (y + 0.5 - half) / rad
            r = math.hypot(dx, dy)
            if r > 1:
                continue
            q = math.atan2(dy, dx)
            u, v = dx * 0.94 - dy * 0.34, (dx * 0.34 + dy * 0.94) / 0.34
            rho, turn = math.hypot(u, v), math.atan2(v, u)
            swirl = base.noise(math.cos(q + 2.4 * math.log(r + 0.2) - a) * 2.1 + 5, math.sin(q + 2.4 * math.log(r + 0.2) - a) * 2.1 + 5, r * 3, 4)
            c = WI[2] if swirl > 0.66 else WI[1] if swirl > 0.44 else RO[0]
            if r < 0.40:
                c = EMP[0]
            elif r < 0.54:
                c = AM[5] if math.cos(q - a * 2) > 0.2 else AM[4]
            if 0.50 < rho < 1.06 and (v > 0 or r > 0.5):
                n = 0.5 + 0.5 * math.sin(turn * 2 - a * 3 + rho * 3) + (0.25 if u < 0 else -0.1)
                c = WHITE if n > 1.0 else AM[5] if n > 0.72 else AM[4] if n > 0.40 else AM[3] if n > 0.1 else AM[2]
            px[x, y] = c + (255,)
    glass(px, (WI[0], WI[2], WI[4], WI[5], AM[4], AM[5]))
    return im


def radiant(f):
    """A star of its own: a boiling face, dark spots that come round, its rim darker."""
    a, im, half = f / FRAMES * math.tau, Image.new("RGBA", (SIZE, SIZE)), SIZE / 2
    rad, px = half - 0.35, im.load()
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = (x + 0.5 - half) / rad, (y + 0.5 - half) / rad
            r = math.hypot(dx, dy)
            if r > 1:
                continue
            z = math.sqrt(max(0.0, 1 - r * r))
            face = base.clouds([1.9 * q + 4 for q in base.spun((dx, dy, z), -a)], 23)
            fine = base.noise(*[4.2 * q + 11 for q in base.spun((dx, dy, z), -a)], 6)
            v = 0.96 - 0.62 * r ** 2.4 + (face - 0.5) * 1.5 + (fine - 0.5) * 0.55
            px[x, y] = (WHITE if v > 1.14 else SUN[4] if v > 0.92 else SUN[3] if v > 0.72 else AR[4] if v > 0.52 else AR[2] if v > 0.32 else AR[1] if v > 0.14 else AR[0]) + (255,)
    glass(px, (AR[0], AR[1], AR[3], SUN[3], SUN[4], WHITE))
    return im


def strip(orb):
    im = Image.new("RGBA", (base.WIDE, FRAMES * (SIZE + 1)))
    for k in range(FRAMES):
        im.paste(base.whole(orb(k), k), (0, k * (SIZE + 1)))
    return im


# ---- stars ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def motes():
    keys = [{"a": q[0], "b": q[1], "c": q[2], "d": q[3], "w": q[4]} for q in ((SP[1], SP[2], GH[4], GH[4], WHITE), (WI[1], WI[3], AM[4], AM[4], WHITE), (AR[0], AR[1], AR[4], AR[4], WHITE))]
    im = Image.new("RGBA", (18, 18), CLEAR)
    for j, key in enumerate(keys):
        for i, rows in enumerate((base.MOTES[0], base.MOTES[1], ("..g..", ".gGg.", "gGwGg", ".gGg.", "..g.."))):
            im.paste(base.letters(rows, dict(key, g=GI[5], G=GI[8])), (i * 6, j * 6))
    return im


STAR, STAR_FRAMES = 15, 4


def points(size, arms, tone):
    """A star of light: `arms`: how many, how long, how thick, from which angle, with which of its colours; the last over the first."""
    im, c = Image.new("RGBA", (size, size), CLEAR), size / 2
    px = im.load()
    for y in range(size):
        for x in range(size):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            r, q = math.hypot(dx, dy), math.atan2(dy, dx)
            for n, long, thick, first, k in arms:
                off = (q - first + math.pi / n) % (math.tau / n) - math.pi / n
                along, across = r * math.cos(off), abs(r * math.sin(off))
                if along < long and across <= thick * (1 - along / long) + 0.05:
                    px[x, y] = tone[k] + (255,)
    return im


def star(f, tone):
    b = (1.0, 0.9, 1.06, 0.94)[f]
    return points(STAR, ((4, 7.4 * b, 2.5, 0, 0), (4, 4.6 / b, 1.8, math.pi / 4, 0), (4, 6.0 * b, 1.7, 0, 1), (4, 3.2 / b, 1.2, math.pi / 4, 1), (4, 4.4 * b, 1.4, 0, 2), (8, 2.2, 1.3, 0, 3)), tone)


SKYFALL = 31


def falling(f, tone):
    """Its wearer, falling: a big star, its rays breathing."""
    b = (1.0, 0.86, 1.08, 0.93)[f]
    return points(SKYFALL, ((4, 15.4 * b, 4.4, 0, 0), (4, 10.4 / b, 3.6, math.pi / 4, 0), (4, 13.2 * b, 3.2, 0, 1), (4, 8.2 / b, 2.8, math.pi / 4, 1), (4, 10.4 * b, 2.7, 0, 2), (4, 6.0 / b, 2.4, math.pi / 4, 2), (8, 5.2, 3.0, 0, 3)), tone)


WISH, WISH_FRAMES = 15, 8


def wish(f):
    """The star that can be caught, a golden one with five points, turning about itself."""
    b, wide = fire.Big(WISH, WISH, mid=True), math.cos(math.tau * f / WISH_FRAMES / 2)
    face, side = abs(wide), wide < 0

    def five(r0, r1):
        return [(math.cos(math.pi / 2 + math.pi * k / 5) * (r0 if k % 2 == 0 else r1) * max(face, 0.16), math.sin(math.pi / 2 + math.pi * k / 5) * (r0 if k % 2 == 0 else r1) - 0.4) for k in range(10)]
    b.poly(five(6.9, 3.3), GI[5])
    outer = five(6.9, 3.3)
    for k in range(10):                                                                 # each point a light side and a dark one
        p, q = outer[k], outer[(k + 1) % 10]
        lit = (k % 2 == 0) != side
        b.poly([(0, -0.4), p, q], GI[9] if lit and p[1] + q[1] > 1 else GI[8] if lit else GI[6] if p[1] + q[1] > 0 else GI[5])
    im = b.small(edge=GI[2])
    if f in (0, 1):
        for x, y in ((5, 4), (6, 3), (6, 4)):
            im.putpixel((x, y), WHITE + (255,))
    return im


# ---- the black hole ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
HOLE, HOLE_OPEN, HOLE_LOOP, HOLE_CLOSE, HOLE_ROWS = 72, 4, 12, 4, 10
WIND, DUST = fire.Flow(51, 12), fire.Flow(52, 24)


def hole(f):
    """It opens in HOLE_OPEN pictures, turns for HOLE_LOOP, closes in HOLE_CLOSE."""
    big = (0.24, 0.62, 1.10, 1.04)[f] if f < HOLE_OPEN else 1.0 if f < HOLE_OPEN + HOLE_LOOP else (0.88, 0.60, 0.34, 0.14)[f - HOLE_OPEN - HOLE_LOOP]
    t = (f - HOLE_OPEN) % HOLE_LOOP / HOLE_LOOP
    im, m = Image.new("RGBA", (HOLE, HOLE), CLEAR), HOLE / 2
    px = im.load()
    c_, s_ = math.cos(-0.30), math.sin(-0.30)
    for y in range(HOLE):
        for x in range(HOLE):
            dx, dy = (x + 0.5 - m) / big, (y + 0.5 - m) / big
            r, q = math.hypot(dx, dy), math.atan2(dy, dx)
            u, v = dx * c_ + dy * s_, (-dx * s_ + dy * c_) / 0.27
            rho, turn = math.hypot(u, v), math.atan2(v, u) / math.tau
            c, grid = None, (x + y) % 2
            arm = WIND.at(q / math.tau * 12 + 1.9 * math.log(r + 1) * 2 - t * 12, r / 9)                                      # what is drawn in from far off, in thin arms
            v0 = (arm - 0.52) * 2.2 - max(0.0, r - 14) / 22 + (0.05 if grid else -0.05)
            if 12 < r < 34:
                c = WI[4] if v0 > 0.46 else WI[3] if v0 > 0.28 else WI[2] if v0 > 0.13 else WI[1] if v0 > 0.02 and grid else None
            if 11.4 < r < 15.6:                                                                                               # the far half of the wheel, bent up over it, and under it thinner
                b = 0.95 - abs(r - 13.0) / (3.2 if dy < 0 else 1.6) + (DUST.at(q / math.tau * 24 - t * 24, 3) - 0.5) * 0.7
                c = WHITE if b > 0.98 else AM[5] if b > 0.76 else AM[4] if b > 0.50 else AM[3] if b > 0.24 else AM[2] if b > 0.04 else c
            if r < 10.6:
                c = EMP[0]
            elif r < 11.8:
                c = WHITE if math.cos(q - math.tau * t) > -0.3 else AM[5]
            if 12.0 < rho < 33.0 and (v > 0 or r > 11.8):                                                                      # the wheel
                far = (rho - 12.0) / 21.0
                n = WIND.at(turn * 12 - t * 12 - far * 4, 7 + far * 5) * 0.55 + DUST.at(turn * 24 - t * 24 - far * 7, 20 + far * 9) * 0.45
                b = (1 - far) ** 0.62 * (0.50 + 1.0 * n) * (1.16 if u < 0 else 0.86) + (0.03 if grid else -0.03)
                w = WHITE if b > 0.92 else AM[5] if b > 0.76 else AM[4] if b > 0.58 else AM[3] if b > 0.40 else AM[2] if b > 0.25 else AM[1] if b > 0.13 else None
                c = w if w is not None else c
            if c is not None:
                px[x, y] = c + (255,)
    rng = random.Random(8)
    for k in range(16):                                                                                                        # sparks on their way in
        a0, p = rng.uniform(0, math.tau), (rng.random() + t * rng.choice((1, 1, 2))) % 1.0
        r = (34 - 22 * p) * big
        a = a0 + 2.6 * p * p
        x, y = int(m + math.cos(a) * r), int(m + math.sin(a) * r * 0.86)
        if 0 <= x < HOLE and 0 <= y < HOLE:
            px[x, y] = (WHITE if p > 0.6 else AM[5] if p > 0.3 else AM[4]) + (255,)
    return im


# ---- icons ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def canvas():
    return Image.new("RGBA", (16, 16), CLEAR)


def streak(im, p, q, colours):
    """A line of light that fades away from q."""
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])))
    for k in range(n + 1):
        t = k / max(1, n)
        x, y = round(p[0] + (q[0] - p[0]) * t), round(p[1] + (q[1] - p[1]) * t)
        im.putpixel((x, y), colours[min(len(colours) - 1, int(t * len(colours)))] + (255,))


def spark(im, x, y, tone, big=True):
    rows = ("..a..", ".aba.", "abwba", ".aba.", "..a..") if big else (".b.", "bwb", ".b.")
    key = {"a": tone[0], "b": tone[1], "w": tone[3]}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            q = (x - len(row) // 2 + i, y - len(rows) // 2 + j)
            if ch in key and 0 <= q[0] < 16 and 0 <= q[1] < 16:
                im.putpixel(q, key[ch] + (255,))


def disc(im, x, y, r, colours):
    """Lit from the upper left; `colours` from its dark edge in."""
    for j in range(16):
        for i in range(16):
            dx, dy = i + 0.5 - x, j + 0.5 - y
            d = math.hypot(dx, dy)
            if d <= r:
                v = (1 - math.hypot(dx + r * 0.3, dy + r * 0.3) / (r * 1.35)) if d < r - 0.9 else 0
                im.putpixel((i, j), colours[max(0, min(len(colours) - 1, int(v * len(colours) + (0.6 if d < r - 0.9 else 0))))] + (255,))


def icons():
    sky, dark, sun = GLINT
    out = {}
    b = fire.Big(16, 16, mid=True)                                                                                             # Shooting Star
    for c, wide, long in ((SP[1], 3.4, 13.6), (SP[2], 2.5, 12.0), (GH[3], 1.6, 9.6), (GH[5], 0.8, 6.0)):
        b.poly([(3.0 + wide * 0.71, -3.0 + wide * 0.71), (3.0 - long * 0.71, -3.0 + long * 0.71), (3.0 - wide * 0.71, -3.0 - wide * 0.71)], c)
    for c, r, w in ((SP[2], 5.8, 1.9), (GH[4], 5.0, 1.4), (WHITE, 3.6, 1.2)):
        for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            b.poly([(3 + x * r, -3 + y * r), (3 - y * w, -3 + x * w), (3 + y * w, -3 - x * w)], c)
    out["ShootingStar"] = b.small()
    im = canvas()                                                                                                              # Constellation
    pts = ((2, 11), (6, 4), (10, 9), (13, 2))
    for p, q in zip(pts, pts[1:]):
        streak(im, p, q, (SP[2], GH[3], SP[2]))
    for k, p in enumerate(pts):
        spark(im, *p, sky, big=k in (0, 2) or k == 1)
    spark(im, 13, 13, sky, big=False)
    out["Constellation"] = im
    im = canvas()                                                                                                              # Wishing Star
    im.alpha_composite(wish(0).crop((1, 0, 15, 14)), (1, 0))
    for x, y in ((1, 13), (4, 15), (11, 15), (14, 12)):
        im.putpixel((x, y), GI[8] + (255,))
    spark(im, 13, 2, (GI[5], GI[8], GI[9], WHITE), big=False)
    out["WishingStar"] = im
    im = canvas()                                                                                                              # Alignment: four in a line, each in its soul's colour, a ray through them
    streak(im, (1, 14), (14, 1), (SP[1], SP[2], GH[3], SP[2], SP[1]))
    for (x, y, r), cs in zip(((2.6, 13.4, 2.4), (6.2, 9.8, 2.9), (10.0, 6.0, 2.4), (13.0, 3.0, 2.9)), ((SP[1], SP[3], SP[4]), (GH[1], GH[3], GH[5]), (AR[0], AR[2], AR[5]), (GI[3], GI[7], GI[9]))):
        disc(im, x, y, r, cs)
    out["Alignment"] = im
    im = canvas()                                                                                                              # Black Hole
    big = hole(HOLE_OPEN + 3)
    px, src = im.load(), big.load()
    for j in range(16):
        for i in range(16):
            votes = {}
            for y in range(4):
                for x in range(4):
                    c = src[4 + i * 4 + x, 4 + j * 4 + y]
                    votes[c] = votes.get(c, 0) + 1
            c, n = max(votes.items(), key=lambda q: q[1])
            solid = {k: v for k, v in votes.items() if k[3]}
            if sum(solid.values()) >= 8:
                px[i, j] = max(solid.items(), key=lambda q: q[1])[0]
    disc(im, 8, 8, 2.7, (EMP[0],))
    out["BlackHole"] = im
    im = canvas()                                                                                                              # Second Sun
    for k in range(8):
        a, long = math.tau * k / 8, (7.6 if k % 2 == 0 else 6.6)
        streak(im, (round(7.5 + math.cos(a) * 4), round(7.5 + math.sin(a) * 4)), (min(15, max(0, round(7.5 + math.cos(a) * long))), min(15, max(0, round(7.5 + math.sin(a) * long)))), (SUN[3], AR[4], AR[2]))
    disc(im, 8, 8, 4.7, (AR[1], AR[4], SUN[3], SUN[4], WHITE))
    out["SecondSun"] = im
    b = fire.Big(16, 16, mid=True)                                                                                             # Skyfall: a star comes down on the ground, which flies up
    for c, w in ((SP[1], 2.6), (SP[2], 1.8), (GH[4], 0.9)):
        b.poly([(-w, -1), (0, 8), (w, -1)], c)
    for side in (1, -1):
        for a, far, w in ((0.42, 8.6, 1.3), (0.80, 7.6, 1.2)):
            for c, less in ((SP[2], 1.0), (GH[3], 0.72)):
                b.poly([(side * math.cos(a) * far * less, -5.6 + math.sin(a) * far * less), (side * 2.4 - side * w * math.sin(a), -5.6 + w), (side * 2.4 + side * w * math.sin(a), -5.6)], c)
    b.poly([(-8, -8), (-8, -7.2), (-3, -5.8), (3, -5.8), (8, -7.2), (8, -8)], SP[1])
    b.poly([(-6, -8), (-6, -7.2), (-2.4, -6.4), (2.4, -6.4), (6, -7.2), (6, -8)], GH[3])
    for c, r, w in ((GH[3], 5.4, 2.4), (GH[5], 4.4, 1.9), (WHITE, 3.0, 1.6)):
        for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            b.poly([(x * r, -2 + y * r), (-y * w, -2 + x * w), (y * w, -2 - x * w)], c)
    out["Skyfall"] = b.small()
    made = {"Node_" + n: q for n, q in out.items()}
    im = canvas()                                                                                                              # the two buffs: the globe with all its stars, and with none
    im.alpha_composite(base.globe(6), (1, 1))
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        spark(im, x, y, sky)
    made["Starborn"] = im
    im = canvas()
    dull = base.globe(18)
    q_ = dull.load()
    for y in range(SIZE):
        for x in range(SIZE):
            if q_[x, y][3]:
                v = 0.299 * q_[x, y][0] + 0.587 * q_[x, y][1] + 0.114 * q_[x, y][2]
                q_[x, y] = (RO[0] if v < 45 else RO[2] if v < 95 else RO[3] if v < 150 else RO[4]) + (255,)
    im.alpha_composite(dull, (1, 1))
    streak(im, (6, 3), (9, 7), (RO[0],)), streak(im, (9, 7), (6, 10), (RO[0],)), streak(im, (9, 7), (12, 9), (RO[0],))
    made["SkyMending"] = im
    return made


# ---- put away ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def twice(im):
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


def sheets():
    comets = [[fire.meteor(k, look) for k in range(fire.METEOR_FRAMES)] for look in LOOKS]
    rows = fire.METEOR_ROWS
    bursts = [[fire.blast(k, LOOKS[i]) for k in range(fire.BLAST_FRAMES)] for i in (0, 2)]
    holes = [hole(k) for k in range(HOLE_OPEN + HOLE_LOOP + HOLE_CLOSE)]
    return {
        "OrbStar": fire.grid([[star(k, t) for k in range(STAR_FRAMES)] for t in GLINT]),
        "OrbSkyfall": fire.grid([[falling(k, t) for k in range(STAR_FRAMES)] for t in GLINT]),
        "OrbWish": fire.grid([[wish(k) for k in range(WISH_FRAMES)]]),
        "OrbComet": fire.grid([c[k * rows:(k + 1) * rows] for c in comets for k in (0, 1)]),
        "OrbComet_Burst": fire.grid([b[k * fire.BLAST_ROWS:(k + 1) * fire.BLAST_ROWS] for b in bursts for k in (0, 1)]),
        "OrbHole": fire.grid([holes[k * HOLE_ROWS:(k + 1) * HOLE_ROWS] for k in (0, 1)]),
    }


DATA = """// <auto-generated> by art/artifacts/orbullom/make_orbullom_sky_art.py: do not edit by hand.
namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>The sheets of what the Orbullom's research calls (game px): cells in columns, 2 px after each; a column (the comet and its burst two) for each of <see cref="OrbForm"/>.</summary>
	internal static class OrbullomArtData
	{
		public const int Star = %d, StarFrames = %d, Skyfall = %d, Wish = %d, WishFrames = %d;
		public const int CometWide = %d, CometHigh = %d, CometFrames = %d, CometRows = %d, CometX = %d, CometY = %d;
		public const int Burst = %d, BurstFrames = %d, BurstRows = %d;
		public const int Hole = %d, HoleOpen = %d, HoleLoop = %d, HoleClose = %d, HoleRows = %d;
	}
}
""" % (STAR * 2, STAR_FRAMES, SKYFALL * 2, WISH * 2, WISH_FRAMES, fire.METEOR[0] * 2, fire.METEOR[1] * 2, fire.METEOR_FRAMES, fire.METEOR_ROWS, int(fire.ROCK[0] * 2), int(fire.ROCK[1] * 2),
       fire.BLAST * 2, fire.BLAST_FRAMES, fire.BLAST_ROWS, HOLE * 2, HOLE_OPEN, HOLE_LOOP, HOLE_CLOSE, HOLE_ROWS)


def preview(path):
    page = Image.new("RGBA", (1560, 1500), (44, 46, 66, 255))
    ImageDraw.Draw(page).rectangle((1040, 0, 1560, 1500), fill=(150, 190, 232, 255))
    for j, orb in enumerate((base.globe, hollow, radiant)):
        for k in range(6):
            page.alpha_composite(base.whole(orb(k * 8), k * 8).resize((base.WIDE * 6, SIZE * 6), Image.NEAREST), (10 + k * 106, 8 + j * 92))
        page.alpha_composite(twice(base.whole(orb(4), 4)), (1060, 20 + j * 60))
        for k in range(STAR_FRAMES):
            page.alpha_composite(star(k, GLINT[j]).resize((60, 60), Image.NEAREST), (660 + k * 66, 8 + j * 92))
        page.alpha_composite(falling(j, GLINT[j]).resize((93, 93), Image.NEAREST), (940, 4 + j * 92))
        page.alpha_composite(twice(falling(0, GLINT[j])), (1120, 10 + j * 62)), page.alpha_composite(twice(star(0, GLINT[j])), (1200, 24 + j * 62))
    page.alpha_composite(motes().resize((126, 126), Image.NEAREST), (1260, 10))
    for k in range(WISH_FRAMES):
        page.alpha_composite(wish(k).resize((60, 60), Image.NEAREST), (10 + k * 64, 290))
        page.alpha_composite(twice(wish(k)), (1060 + k * 34, 230))
    for i, look in enumerate(LOOKS):
        for k in range(2):
            page.alpha_composite(twice(fire.meteor(k * 5, look)), (10 + i * 340 + k * 160, 360))
        page.alpha_composite(twice(fire.meteor(2, look)), (1050 + i * 160, 300))
    for i, k in enumerate((1, 3, 5, 8, 12, 17)):
        page.alpha_composite(twice(hole(k)), (10 + i * 156, 590))
    page.alpha_composite(twice(hole(6)), (1060, 590))
    for j, look in enumerate((LOOKS[0], LOOKS[2])):
        for i, k in enumerate((0, 2, 4, 6, 7)):
            page.alpha_composite(twice(fire.blast(k, look)), (10 + i * 250, 750 + j * 250))
    for k, (n, im) in enumerate(icons().items()):
        page.alpha_composite(im.resize((96, 96), Image.NEAREST), (10 + k * 112, 1270))
        page.alpha_composite(twice(im), (10 + k * 112, 1400)), page.alpha_composite(twice(im), (1060 + k % 9 * 40, 1440))
    page.convert("RGB").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a_ = ap.parse_args()
    if a_.preview:
        preview(a_.preview)
        sys.exit()
    files = dict(sheets(), OrbullomHollow=twice(strip(hollow)), OrbullomRadiant=twice(strip(radiant)), OrbullomMotes=twice(motes()), **{n: twice(im) for n, im in icons().items()})
    for n_, im_ in files.items():
        im_.save(OUT + n_ + ".png")
        print("wrote", n_, im_.size)
    with open(OUT + "OrbullomArtData.cs", "w", encoding="utf-8", newline="\r\n") as f_:
        f_.write(DATA)
