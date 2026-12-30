"""What the Orbullom's research calls out of its sky (D4), 0.94.0, for the user's own chain since 0.95.0 (the one before: previous/make_orbullom_sky_art_0-94-0.py). Run from the repo root:

    python -P art/artifacts/orbullom/make_orbullom_sky_art.py [--preview FILE] [--elements FILE]

User, 2026-12-30: "every star should come infused with a random element (diferent star color for every debuff)", "summons a black hole ... and them implodes (cool effect)", "condensed into a bigger star", "black hole or
seconds sun should only change the orbullon appearence while the skill is active". The globe itself stays the one the user approved (make_orbullom_art.py, imported here and not touched): while a skill lasts the sky in
the glass is another one, not the glass nor the ring: HOLLOW (it has fallen into itself), RADIANT (one of its stars has come up).

Outputs, Content/Artifacts/Orbullom/:
    OrbullomHollow.png, OrbullomRadiant.png     the globe in its ring, as Orbullom.png: FRAMES pictures under each other
    OrbullomMotes.png       the little stars that go round it: unlit, lit, and gold; a row a form
    OrbStar.png             a shooting star, STAR_FRAMES rows; a column for the plain one and for each element (OrbElement's order): a colour each, and a shape
    OrbWish.png             the star that floats: WISH_FRAMES pictures of it turning
    OrbSun.png              the big star, SUN_FRAMES rows; OrbSun_Burst.png: what it does where it strikes, two columns
    OrbHole.png             the black hole: it opens, turns, falls in; OrbHole_Implosion.png: and bursts
    Node_<Name>.png         the research nodes' icons; CosmicRevelation.png, SecondSunRisen.png, SkyMending.png: the buffs'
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
GH, SP, WI, RO, AM, GI, AR, IV, EMP, SUN, BLOOM, GOLD, DEN, EMB, FELL, JADEY = (R[k] for k in ("ghost", "ghedalar_spirit", "witch", "rogue", "amethyst", "gilt", "amber", "ivory", "emperor", "umbu_gold", "bloom",
                                                                                                "ghedalar_gold", "denim", "ember", "fellfire", "jadey_jade"))
WHITE, CLEAR = (255, 255, 255), (0, 0, 0, 0)
FRAMES, SIZE = base.FRAMES, base.SIZE
FORMS = ("Sky", "Hollow", "Radiant")
# a star's four colours from its hem to its heart: the plain one, then an element each, the common ones first (OrbElement); and its arms: how many, how thick, how long, whether it is one of the rare ones
GLINT = ((SP[2], GH[3], GH[5], WHITE), (WI[3], AM[3], AM[5], WHITE), (AR[1], AR[4], SUN[4], WHITE))
ELEMENTS = (
    ("plain", GLINT[0], 4, 1.0, 1.0, False),
    ("Frostburn", (DEN[3], DEN[5], R["steam"][2], WHITE), 6, 0.66, 1.06, False),
    ("Hellfire", (EMB[1], EMB[2], EMB[3], WHITE), 4, 1.15, 1.0, False),
    ("Shocked", (GOLD[2], GOLD[4], GOLD[5], WHITE), 4, 0.62, 1.08, False),
    ("Shadowflame", (WI[2], WI[4], WI[6], WHITE), 4, 1.15, 1.0, False),
    ("Cursed Inferno", (FELL[3], FELL[5], FELL[7], WHITE), 5, 0.95, 0.98, False),
    ("Ichor", (GI[2], GI[5], GI[8], GI[9]), 4, 1.45, 0.90, False),
    ("Acid Venom", (BLOOM[2], BLOOM[4], BLOOM[5], WHITE), 5, 0.95, 0.98, False),
    ("Jade Curse", (JADEY[0], JADEY[2], JADEY[4], JADEY[5]), 4, 1.70, 0.86, False),
    ("Celled", (SP[1], SP[3], SP[4], WHITE), 6, 0.80, 1.06, True),
    ("Daybroken", (AR[0], AR[3], AR[5], WHITE), 8, 0.86, 1.08, True),
)
SUNFIRE = fire.Look([AR[0], AR[2], AR[4], SUN[3], SUN[4], WHITE], AR[0], (AR[0], AR[2], AR[4], SUN[3], WHITE), (R["carmine"][1], AR[0]), None)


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


def star(f, kind=0):
    """A shooting star. Four rays and four short ones between them; an element has rays of its own number and weight, the rare ones a second ring of them."""
    _, tone, n, thick, long, rare = ELEMENTS[kind]
    b = (1.0, 0.9, 1.06, 0.94)[f] * long
    first = -math.pi / 2 if n % 2 else 0
    half = first + math.pi / n
    arms = [(n, 7.4 * b, 2.5 * thick, first, 0), (n, (6.4 if rare else 4.6) / b, 1.8 * thick, half, 0), (n, 6.0 * b, 1.7 * thick, first, 1), (n, (4.8 if rare else 3.2) / b, 1.2 * thick, half, 1), (n, 4.4 * b, 1.4 * thick, first, 2),
            (8, 2.6 if rare else 2.2, 1.3, 0, 3)]
    return points(STAR, arms, tone)


ORB_SUN, SUN_FRAMES = 39, 8
FACE, FLARE = fire.Flow(71, 8), fire.Flow(72, 16)


def big_star(f):
    """Four stars in one: a boiling face, a crown of rays that breathe in turns, licks of fire between them. It turns by one ray in SUN_FRAMES pictures, so it goes round without a seam."""
    im, m, t = Image.new("RGBA", (ORB_SUN, ORB_SUN), CLEAR), ORB_SUN / 2, f / SUN_FRAMES
    px = im.load()
    for y in range(ORB_SUN):
        for x in range(ORB_SUN):
            dx, dy = x + 0.5 - m, y + 0.5 - m
            r, q = math.hypot(dx, dy), math.atan2(dy, dx)
            u = (q / math.tau + t / 8) * 8                                                    # eight rays, every other one longer
            k, off = int(round(u)) % 8, abs(u - round(u)) * 2
            long = (17.6 if k % 2 == 0 else 13.4) + 1.2 * math.sin(math.tau * t + k * 2.4)
            ray = 8.6 + (long - 8.6) * max(0.0, 1 - off / 0.62) ** 1.5
            lick = 1.8 * (FLARE.at((q / math.tau + t / 8) * 16, 9 + 3 * t) - 0.4) * (1 - abs(2 * t - 1) * 0)
            e = ray + lick
            if r > e:
                continue
            v = 1 - r / max(e, 1)                                                             # 0 at the hem
            if r < 7.8:
                n = FACE.at((q / math.tau + t / 8) * 8 + r * 0.16, r * 0.34 + 2) - 0.5
                w = 1.0 - r / 7.8 + n * 0.55
                c = WHITE if w > 0.34 else SUN[4] if w > 0.10 else SUN[3] if w > -0.10 else AR[4]
            else:
                c = SUN[4] if v > 0.42 else AR[4] if v > 0.27 else AR[2] if v > 0.13 else AR[1] if v > 0.05 else AR[0]
            px[x, y] = c + (255,)
    return im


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
HOLE, HOLE_OPEN, HOLE_LOOP, HOLE_CLOSE, HOLE_ROWS = 92, 4, 12, 4, 10
WIND, DUST = fire.Flow(51, 12), fire.Flow(52, 24)


def hole(f):
    """It opens in HOLE_OPEN pictures, turns for HOLE_LOOP, closes in HOLE_CLOSE."""
    big = ((0.24, 0.62, 1.10, 1.04)[f] if f < HOLE_OPEN else 1.0 if f < HOLE_OPEN + HOLE_LOOP else (0.88, 0.60, 0.34, 0.14)[f - HOLE_OPEN - HOLE_LOOP]) * HOLE / 72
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
    for k in range(26):                                                                                                        # sparks on their way in
        a0, p = rng.uniform(0, math.tau), (rng.random() + t * rng.choice((1, 1, 2))) % 1.0
        r = (34 - 22 * p) * big
        a = a0 + 2.6 * p * p
        x, y = int(m + math.cos(a) * r), int(m + math.sin(a) * r * 0.86)
        if 0 <= x < HOLE and 0 <= y < HOLE:
            px[x, y] = (WHITE if p > 0.6 else AM[5] if p > 0.3 else AM[4]) + (255,)
    return im


# ---- and how it ends ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
IMPLOSION, IMPLOSION_FRAMES, IMPLOSION_ROWS = 160, 14, 5
SHELL, GRAIN, TORN = fire.Flow(61, 9), fire.Flow(62, 20), fire.Flow(63, 40)


def implosion(f):
    """All of it out again at once: a white heart that throws blades of light, a ring that runs, and behind it a shell of torn violet cloud with nothing in it, which opens, twists and goes to shreds; splinters of stars
    fly through all of it."""
    im, m = Image.new("RGBA", (IMPLOSION, IMPLOSION), CLEAR), IMPLOSION / 2
    px, g = im.load(), f / (IMPLOSION_FRAMES - 1)
    out = 1 - (1 - min(1.0, (f + 1) / 11)) ** 2.4
    ring, wide = 12 + 65 * out, max(0.9, 6.4 * (1 - f / 10.5))
    heart = (27, 33, 27, 17, 8)[f] if f < 5 else 0
    inner, outer = 60 * max(0.0, (f - 2.2) / (IMPLOSION_FRAMES - 1)) ** 0.8, ring - 2
    rng = random.Random(77)
    blades = [(rng.uniform(0, math.tau), rng.uniform(0.62, 1.0), rng.uniform(1.6, 3.4)) for _ in range(15)]
    for y in range(IMPLOSION):
        for x in range(IMPLOSION):
            dx, dy = x + 0.5 - m, y + 0.5 - m
            r, q, grid = math.hypot(dx, dy), math.atan2(dy, dx), (x + y) % 2
            a = q / math.tau
            c = None
            if f >= 1 and inner < r < outer:                                                                                   # the shell
                d = (r - inner) / max(1.0, outer - inner)
                twist = 0.9 * f / IMPLOSION_FRAMES * (1 - d)
                n = SHELL.at((a + twist * 0.25) * 9, r / 15 - f * 0.45) * 0.52 + GRAIN.at((a + twist * 0.25) * 20, r / 7 - f * 0.8) * 0.31 + TORN.at(a * 40, r / 3.6 - f) * 0.17
                v = n + 0.40 * d + 0.16 * (1 - abs(2 * d - 1)) - 0.10 - 0.62 * g ** 1.35 + (0.018 if grid else -0.018)
                c = (WHITE if v > 0.86 else AM[5] if v > 0.75 else AM[4] if v > 0.64 else AM[3] if v > 0.54 else AM[2] if v > 0.46 else WI[2] if v > 0.40 else WI[1] if v > 0.345 else None)
                if c is None and f < 9 and v > 0.29 and d > 0.10:
                    c = EMP[0] if v > 0.31 else WI[0] if grid else None                                                          # the dark between them
            if f < 11:                                                                                                         # the ring
                b = 1 - abs(r - ring) / wide + (TORN.at(a * 40, f * 1.3) - 0.5) * (0.35 + 0.10 * f)
                if b > 0:
                    c = WHITE if b > 0.62 - 0.02 * f else AM[5] if b > 0.40 else AM[4] if b > 0.20 else AM[3] if grid or b > 0.10 else c
            if f < 4:                                                                                                          # blades of light
                for k, (at, long, thick) in enumerate(blades):
                    off = (q - at + math.pi) % math.tau - math.pi
                    if abs(off) < 0.5:
                        far, across = (40, 74, 76, 60)[f] * long, abs(r * math.sin(off))
                        if r < far and across <= thick * (1 - r / far) * (1.0, 1.15, 0.8, 0.45)[f]:
                            c = WHITE if across < thick * 0.5 * (1 - r / far) or r < far * 0.4 else AM[5]
            if r < heart * (0.90 + 0.22 * (SHELL.at(a * 9, f) - 0.5)):
                c = WHITE if r < heart * (0.80 if f < 3 else 0.45) else AM[5] if f < 4 else AM[4]
            if c is not None:
                px[x, y] = c + (255,)
    for k in range(34):                                                                                                        # splinters of the stars it had taken
        a, far, late, big = rng.uniform(0, math.tau), rng.uniform(0.62, 1.04), rng.uniform(0, 0.10), rng.random() < 0.4
        p = max(0.0, g - late) / (1 - late)
        r = 10 + 70 * far * (1 - (1 - p) ** 2.2)
        if not 0.02 < p < 0.55 + 0.42 * rng.random():
            continue
        tone = ELEMENTS[1 + k % 10][1]
        a += 0.5 * p
        for back in range(1, 7 if p < 0.5 else 4):                                                                             # and its trail
            q_ = r - back * (2.4 if p < 0.4 else 1.4)
            x, y = int(m + math.cos(a) * q_), int(m + math.sin(a) * q_)
            if q_ > heart + 4 and 0 <= x < IMPLOSION and 0 <= y < IMPLOSION:
                px[x, y] = tone[1 if back < 3 else 0] + (255,)
        x, y = int(m + math.cos(a) * r), int(m + math.sin(a) * r)
        if r <= heart + 6:
            continue
        for i, j, c in ((0, 0, 3), (1, 0, 2), (-1, 0, 2), (0, 1, 2), (0, -1, 2)) + (((2, 0, 1), (-2, 0, 1), (0, 2, 1), (0, -2, 1)) if big else ()):
            if 0 <= x + i < IMPLOSION and 0 <= y + j < IMPLOSION:
                px[x + i, y + j] = tone[c] + (255,)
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
    im = canvas()                                                                                                              # Alignment: in a line, each of another element
    streak(im, (1, 14), (14, 1), (WI[2], WI[3], WI[4], WI[3], WI[2]))
    for (x, y), kind in zip(((2, 13), (6, 9), (10, 5), (14, 1)), (9, 2, 5, 7)):
        spark(im, x, y, ELEMENTS[kind][1], big=x in (6, 10) or x == 2)
    spark(im, 13, 2, ELEMENTS[7][1])
    out["Alignment"] = im
    im = canvas()                                                                                                              # Black Hole
    big = hole(HOLE_OPEN + 3)
    px, src = im.load(), big.load()
    for j in range(16):
        for i in range(16):
            votes = {}
            for y in range(5):
                for x in range(5):
                    c = src[(HOLE - 80) // 2 + i * 5 + x, (HOLE - 80) // 2 + j * 5 + y]
                    votes[c] = votes.get(c, 0) + 1
            c, n = max(votes.items(), key=lambda q: q[1])
            solid = {k: v for k, v in votes.items() if k[3]}
            if sum(solid.values()) >= 12:
                px[i, j] = max(solid.items(), key=lambda q: q[1])[0]
    disc(im, 8, 8, 2.4, (EMP[0],))
    out["BlackHole"] = im
    im = canvas()                                                                                                              # Second Sun
    for k in range(8):
        a, long = math.tau * k / 8, (7.6 if k % 2 == 0 else 6.6)
        streak(im, (round(7.5 + math.cos(a) * 4), round(7.5 + math.sin(a) * 4)), (min(15, max(0, round(7.5 + math.cos(a) * long))), min(15, max(0, round(7.5 + math.sin(a) * long)))), (SUN[3], AR[4], AR[2]))
    disc(im, 8, 8, 4.7, (AR[1], AR[4], SUN[3], SUN[4], WHITE))
    out["SecondSun"] = im
    eye = base.letters((".......g........", "...g...g...g....", "....g.aaaa.g....", ".....abbbbaa....", "...aabccccbbaa..", "..abbcdwwdccbba.", ".abbcdwkkwdccbba", "abbccdkkkkdccbba", "abbccdkkkkdccbba", ".abbcdwkkwdccbba",
                        "..abbcdwwdccbba.", "...aabccccbbaa..", ".....abbbbaa....", "....g.aaaa.g....", "...g...g...g....", ".......g........"),
                       {"a": WI[1], "b": WI[3], "c": AM[3], "d": AM[5], "w": WHITE, "k": EMP[0], "g": GI[8]})                    # Cosmic Revelation: an eye, a black hole for its pupil
    out["CosmicRevelation"] = eye
    made = {"Node_" + n: q for n, q in out.items()}
    im = canvas()                                                                                                              # the buffs: the globe with all its stars; the sun over it; the globe gone dark
    im.alpha_composite(base.globe(6), (1, 1))
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        spark(im, x, y, GLINT[1])
    made["CosmicRevelation"] = im
    im = canvas()
    im.alpha_composite(out["SecondSun"])
    for (x, y), kind in zip(((2, 2), (13, 2), (2, 13), (13, 13)), (9, 5, 7, 4)):
        spark(im, x, y, ELEMENTS[kind][1], big=False)
    made["SecondSunRisen"] = im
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
    burst = [fire.blast(k, SUNFIRE) for k in range(fire.BLAST_FRAMES)]
    holes = [hole(k) for k in range(HOLE_OPEN + HOLE_LOOP + HOLE_CLOSE)]
    ends = [implosion(k) for k in range(IMPLOSION_FRAMES)]
    ends += [Image.new("RGBA", (IMPLOSION, IMPLOSION), CLEAR)] * (-len(ends) % IMPLOSION_ROWS)
    return {
        "OrbStar": fire.grid([[star(k, e) for k in range(STAR_FRAMES)] for e in range(len(ELEMENTS))]),
        "OrbWish": fire.grid([[wish(k) for k in range(WISH_FRAMES)]]),
        "OrbSun": fire.grid([[big_star(k) for k in range(SUN_FRAMES)]]),
        "OrbSun_Burst": fire.grid([burst[k * fire.BLAST_ROWS:(k + 1) * fire.BLAST_ROWS] for k in (0, 1)]),
        "OrbHole": fire.grid([holes[k * HOLE_ROWS:(k + 1) * HOLE_ROWS] for k in (0, 1)]),
        "OrbHole_Implosion": fire.grid([ends[k * IMPLOSION_ROWS:(k + 1) * IMPLOSION_ROWS] for k in range(len(ends) // IMPLOSION_ROWS)]),
    }


DATA = """// <auto-generated> by art/artifacts/orbullom/make_orbullom_sky_art.py: do not edit by hand.
namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>The sheets of what the Orbullom's research calls (game px): cells in columns, 2 px after each; the shooting star's a column for each <see cref="OrbElement"/>.</summary>
	internal static class OrbullomArtData
	{
		public const int Star = %d, StarFrames = %d, Wish = %d, WishFrames = %d;
		public const int Sun = %d, SunFrames = %d, Burst = %d, BurstFrames = %d, BurstRows = %d;
		public const int Hole = %d, HoleOpen = %d, HoleLoop = %d, HoleClose = %d, HoleRows = %d;
		public const int Implosion = %d, ImplosionFrames = %d, ImplosionRows = %d;
	}
}
""" % (STAR * 2, STAR_FRAMES, WISH * 2, WISH_FRAMES, ORB_SUN * 2, SUN_FRAMES, fire.BLAST * 2, fire.BLAST_FRAMES, fire.BLAST_ROWS, HOLE * 2, HOLE_OPEN, HOLE_LOOP, HOLE_CLOSE, HOLE_ROWS, IMPLOSION * 2, IMPLOSION_FRAMES,
       IMPLOSION_ROWS)


def preview(path):
    page = Image.new("RGBA", (1960, 1500), (26, 26, 44, 255))
    ImageDraw.Draw(page).rectangle((1500, 0, 1960, 420), fill=(150, 190, 232, 255))
    for e in range(len(ELEMENTS)):
        for k in range(STAR_FRAMES):
            page.alpha_composite(star(k, e).resize((60, 60), Image.NEAREST), (10 + e * 86, 6 + k * 62))
        page.alpha_composite(twice(star(0, e)), (1510 + e * 40, 20))
    for k in range(SUN_FRAMES):
        page.alpha_composite(twice(big_star(k)), (10 + k * 84, 262))
        page.alpha_composite(big_star(k).resize((117, 117), Image.NEAREST), (700 + k % 4 * 120, 262 + k // 4 * 0)) if k % 2 == 0 else None
    page.alpha_composite(twice(big_star(0)), (1520, 90))
    for i, k in enumerate((1, 3, 6, 11, 16, 18)):
        page.alpha_composite(twice(hole(k)), (10 + i * 190, 400))
    page.alpha_composite(twice(hole(6)), (1620, 90))
    for k in range(IMPLOSION_FRAMES):
        page.alpha_composite(implosion(k), (10 + k % 7 * 166, 600 + k // 7 * 166))
    for i, k in enumerate((1, 4, 7)):
        page.alpha_composite(twice(implosion(k)), (1180 + i % 2 * 330, 440 + i // 2 * 330 + i * 0))
    for k, (n, im) in enumerate(icons().items()):
        page.alpha_composite(im.resize((96, 96), Image.NEAREST), (10 + k * 112, 960)), page.alpha_composite(twice(im), (10 + k * 112, 1070)), page.alpha_composite(twice(im), (1510 + k % 9 * 40, 290 + k // 9 * 40))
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
