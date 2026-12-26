"""Source for the Ancient Disposal Facility's toxic sludge (D4, 0.75.0, user: "The water on this area should be "toxic sludge" (a faint green
glow with some radioactive particle cool effects)"). Run from the repo root:

    python -P art/disposalfacility/make_sludge_art.py

The liquid is vanilla water under a water style of its own (Content/DisposalFacility/Sludge/SludgeWaterStyle.cs), in the liquid layouts and patterns of
the Junkyard's tar (art/junkyard/make_tar_art.py), recoloured in the Fellfire ramp. Its particles (dust sheets of three frames, 1x drawn, 2x out):

    SludgeWaterStyle.png, _Block.png, _Slope.png, SludgeWaterfallStyle.png, SludgeDroplet.png, SludgeSplash.png
    SludgeMote.png      a speck of light that rises off it: a dot, a cross, a ring round nothing
    SludgeBubble.png    a bubble swelling on it, and what is left of one
    SludgeGlow.png      the light in it (drawn behind it: FacilityWall): 8 x 4 tiles of veins, 12 frames, seamless
    SludgeAtom.png      an atom, now and then: 8 frames of its electrons going round
    CorrosiveStain.png, Irradiated.png   the two debuffs' icons (32 x 32); ../FacilityBiome_Icon.png   the bestiary's (30 x 30)
"""
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("../junkyard", "../scrap", "../bosses/trashtr0m", "."):
    sys.path.insert(0, os.path.join(HERE, p))
import make_tar_art as tar  # noqa: E402
from make_scrap_art import PAL, Canvas, export as export_letters  # noqa: E402
from rig import RAMP  # noqa: E402
from make_facility_blocks_art import export  # noqa: E402
from make_facility_props_art import Art, trefoil  # noqa: E402

FELL, STEEL, GILT, OLIVE, EMBER, IVORY = (RAMP[k] for k in ("fellfire", "steel", "gilt", "olive", "ember", "ivory"))
PAL.update({"1": tuple(FELL[2]), "2": tuple(FELL[3]), "3": tuple(FELL[5]), "4": tuple(FELL[7]), "5": tuple(FELL[4])})
RECOLOUR = {"l": "2", "i": "1", "j": "5", "k": "3", "q": "4", "C": "3"}
OUT = "Content/DisposalFacility/Sludge/"


def recolour(c):
    out = Canvas(c.w, c.h)
    for y in range(c.h):
        for x in range(c.w):
            out.set(x, y, RECOLOUR.get(c.get(x, y), c.get(x, y)))
    return out


def strip(frames, w, h):
    im = Image.new("RGBA", (w, (h + 1) * len(frames)))
    for k, a in enumerate(frames):
        im.paste(a.image(), (0, k * (h + 1)))
    return im


def motes():
    out = []
    for kind in range(3):
        a = Art(5, 5)
        if kind == 0:
            a.rows(0, 0, (".....", "..3..", ".343.", "..3..", "....."), {"3": FELL[5], "4": FELL[7]})
        elif kind == 1:
            a.rows(0, 0, ("..2..", "..3..", "23432", "..3..", "..2.."), {"2": FELL[4], "3": FELL[6], "4": FELL[7]})
        else:
            a.rows(0, 0, (".....", ".....", "..3..", ".....", "....."), {"3": FELL[6]})
        out.append(a)
    return strip(out, 5, 5)


def bubbles():
    rows = (("......", "......", "......", ".243..", ".322..", "......"),
            ("......", ".234..", "24..3.", "2...2.", "12..2.", ".122.."),
            ("..3...", ".....3", "......", "3.....", ".....2", "..2..."))
    out = []
    for r in rows:
        a = Art(6, 6)
        a.rows(0, 0, r, {"1": FELL[2], "2": FELL[4], "3": FELL[5], "4": FELL[7]})
        out.append(a)
    return strip(out, 6, 6)


def ring(tilt, a=7.4, b=2.9, steps=240):
    """A tilted ring's pixels in order, one wide (no corners: a pixel whose neighbours already touch is dropped)."""
    px = []
    for s in range(steps):
        t = s / steps * math.tau
        x, y = a * math.cos(t), b * math.sin(t)
        p = round(8 + x * math.cos(tilt) - y * math.sin(tilt)), round(8 + x * math.sin(tilt) + y * math.cos(tilt))
        if not px or px[-1] != p:
            px.append(p)
    if px[0] == px[-1]:
        px.pop()
    k = 0
    while k < len(px):
        p, q = px[k - 1], px[(k + 1) % len(px)]
        if abs(p[0] - q[0]) == 1 and abs(p[1] - q[1]) == 1:
            px.pop(k)
        else:
            k += 1
    return px


def atoms():
    """Two rings crossed round a small nucleus, an electron on each with a tail that fades into its ring."""
    out = []
    n = 8
    for f in range(n):
        a = Art(17, 17)
        for k, tilt in enumerate((math.radians(32), math.radians(148))):
            px = ring(tilt)
            for p in px:
                a.set(*p, FELL[2])
        for k, tilt in enumerate((math.radians(32), math.radians(148))):
            px = ring(tilt)
            at = int(((f / n if k == 0 else 1 - f / n) + k * 0.3) % 1.0 * len(px))
            way = -1 if k == 0 else 1
            for s in range(9, -1, -1):
                a.set(*px[(at + way * s) % len(px)], FELL[3 if s > 5 else 4 if s > 2 else 5 if s > 0 else 7])
        for x, y, c in ((8, 8, 7), (7, 8, 6), (8, 7, 7), (9, 8, 5), (8, 9, 5), (7, 7, 6), (9, 9, 4), (9, 7, 5), (7, 9, 5)):
            a.set(x, y, FELL[c])
        out.append(a)
    return strip(out, 17, 17)


GLOW_W, GLOW_H, GLOW_FRAMES = 64, 32, 12


def lattice(seed, nx, ny, nt):
    r = random.Random(seed)
    return [[[r.random() for _ in range(nx)] for _ in range(ny)] for _ in range(nt)]


def drift(grid, x, y, t):
    """Smooth noise that repeats in x, y and t (each in cells of the lattice)."""
    nt, ny, nx = len(grid), len(grid[0]), len(grid[0][0])
    ix, iy, it = int(math.floor(x)), int(math.floor(y)), int(math.floor(t))
    fx, fy, ft = (v - math.floor(v) for v in (x, y, t))
    fx, fy, ft = (v * v * (3 - 2 * v) for v in (fx, fy, ft))
    out = 0.0
    for c in range(2):
        for b in range(2):
            for a in range(2):
                out += grid[(it + c) % nt][(iy + b) % ny][(ix + a) % nx] * (fx if a else 1 - fx) * (fy if b else 1 - fy) * (ft if c else 1 - ft)
    return out


def glow():
    """The light in the sludge: veins that part and join, 8 x 4 tiles of them, seamless every way and in time."""
    one, two, bend = lattice(3, 8, 4, 4), lattice(9, 16, 8, 4), lattice(21, 4, 2, 2)
    frames = []
    for f in range(GLOW_FRAMES):
        a = Art(GLOW_W, GLOW_H)
        t = f / GLOW_FRAMES
        for y in range(GLOW_H):
            for x in range(GLOW_W):
                wx = x + 7 * (drift(bend, x / 16, y / 16, t * 2) - 0.5)
                wy = y + 5 * (drift(bend, x / 16 + 1.7, y / 16 + 0.6, t * 2) - 0.5)
                v = 0.72 * drift(one, wx / 8, wy / 8, t * 4) + 0.28 * drift(two, wx / 4, wy / 4, t * 4)
                k = abs(v - 0.5)
                if k < 0.012:
                    a.set(x, y, FELL[7])
                elif k < 0.030:
                    a.set(x, y, FELL[5])
                elif k < 0.060:
                    a.set(x, y, FELL[4])
                elif k < 0.085 and (x + y) % 2 == 0:
                    a.set(x, y, FELL[3])
        frames.append(a)
    im = Image.new("RGBA", (GLOW_W, GLOW_H * GLOW_FRAMES))
    for k, a in enumerate(frames):
        im.paste(a.image(), (0, k * GLOW_H))
    return im


def stain_icon():
    """A breastplate the sludge is eating through."""
    a = Art(16, 16)
    a.rows(1, 1, ("..54....45...",
                  ".6554..4543..",
                  "66555555544..",
                  "665555555443.",
                  ".6655555443..",
                  "..65555443...",
                  "..65554443...",
                  "..65544433...",
                  "..55444332...",
                  "...5443322...",
                  "....43322....",
                  ".....322....."), {"2": STEEL[2], "3": STEEL[3], "4": STEEL[5], "5": STEEL[6], "6": STEEL[8]})
    for x, y, k in ((5, 1, 5), (6, 1, 6), (5, 2, 4), (6, 2, 5), (7, 2, 6), (5, 3, 3), (6, 3, 5), (7, 3, 6), (8, 3, 5), (6, 4, 4), (7, 4, 6), (8, 4, 5), (9, 4, 4), (6, 5, 3), (7, 5, 5), (8, 5, 7),
                    (9, 5, 5), (7, 6, 4), (8, 6, 6), (9, 6, 5), (10, 6, 3), (7, 7, 3), (8, 7, 5), (9, 7, 4), (8, 8, 4), (8, 9, 5), (8, 10, 4), (8, 12, 5), (8, 13, 4), (10, 7, 4), (10, 8, 5), (10, 9, 4), (10, 11, 5),
                    (6, 6, 3), (6, 7, 4), (6, 8, 5), (6, 10, 4)):
        a.set(x, y, FELL[k])
    for x, y in ((7, 8), (9, 8), (9, 9), (7, 9)):
        a.set(x, y, STEEL[0])
    a.outline(STEEL[0], lambda x, y: a.px.get((x, y)) not in [tuple(c) for c in FELL])
    return a


def irradiated_icon():
    """The radiation sign itself, yellow and black, and the green light it gives off round its rim."""
    a = Art(16, 16)
    for y in range(16):
        for x in range(16):
            u, v = x + 0.5 - 8, y + 0.5 - 8
            r, turn, lit = math.hypot(u, v), math.degrees(math.atan2(v, u)) % 360, -(u + v)
            if r > 7.9:
                continue
            if r > 6.9:
                a.set(x, y, FELL[7 if lit > 7 else 5 if lit > -4 else 3])
            elif r < 1.3 or 2.2 < r < 6.4 and min(abs(turn - c) for c in (270, 30, 150)) < 30:      # one blade up, two down: the other way up it is a face
                a.set(x, y, STEEL[0])
            else:
                a.set(x, y, GILT[8 if lit > 5 else 7 if lit > -3 else 6])
    return a


def biome_icon():
    """The bestiary's filter icon (30 x 30): a waste drum that has begun to leak."""
    a = Art(15, 15)
    a.rows(0, 0, ("...............",
                  "....dcbbba.....",
                  "..dcbbaaaaba...",
                  "..edcbbbbaag...",
                  "..edccccbbbg...",
                  "..hgggggggggg..",
                  "..edcKccKbbg...",
                  "..edcKKKKbbg...",
                  "..edccKKcbbg3..",
                  "..hggggggg24...",
                  "..edccccc24b...",
                  "..edcccc244g...",
                  "...edcc2343.4..",
                  ".12233443332...",
                  "..1122222211..."), {"a": GILT[5], "b": GILT[6], "c": GILT[7], "d": GILT[8], "e": GILT[9 if len(GILT) > 9 else 8], "g": STEEL[4], "h": STEEL[6], "K": STEEL[0],
                                      "1": FELL[2], "2": FELL[4], "3": FELL[5], "4": FELL[7]})
    a.outline(STEEL[0], lambda x, y: a.px.get((x, y)) not in [tuple(c) for c in FELL])
    return a


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, canvas in {"SludgeWaterStyle.png": tar.make_water(), "SludgeWaterStyle_Block.png": tar.make_block(), "SludgeWaterStyle_Slope.png": tar.make_slope(),
                         "SludgeWaterfallStyle.png": tar.make_waterfall(), "SludgeDroplet.png": tar.make_droplet(), "SludgeSplash.png": tar.make_splash()}.items():
        export_letters(recolour(canvas), OUT + name)
    export(glow(), OUT + "SludgeGlow.png")
    export(motes(), OUT + "SludgeMote.png")
    export(bubbles(), OUT + "SludgeBubble.png")
    export(atoms(), OUT + "SludgeAtom.png")
    export(stain_icon().image(), OUT + "CorrosiveStain.png")
    export(irradiated_icon().image(), OUT + "Irradiated.png")
    export(biome_icon().image(), "Content/DisposalFacility/FacilityBiome_Icon.png")
