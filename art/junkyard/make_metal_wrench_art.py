"""The Metal Wrench (D4), 0.92.0. Run from the repo root:

    python -P art/junkyard/make_metal_wrench_art.py [--preview FILE]

User, 2026-12-29: "improve the design of the meatl wrench as it is bellow average." Still the pipe wrench of the user's own reference (2026-11-03: a long silver handle with a hanging hole, the knurled nut, the
heel and hook jaws; that drawing, two greys in a black outline, is in previous/make_tar_weapons_2026-12-29.py), now with the parts a big Stillson has: a grip bound in tarred leather, an I-beam handle enamelled
red and chipped, brass bands, a knurled brass nut across the housing, the thread it runs on cut into the hook's shank, a copper spring at its back, and two
jaws full of teeth.

It is painted at Z times its size in its own space, u along it from the butt and v across it, at 45 degrees: the light from the top left falls on it from exactly -v, so a part's tone follows from how far across it
one is. Each pixel is the commonest colour in it; then the outline, in each material's own darkest shades.

Output: Content/Junkyard/Weapons/MetalWrench.png (SIZE x SIZE art px, 2x): the item, and what is swung.
"""
import argparse
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../templates", "../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Junkyard/Weapons/MetalWrench.png"
SIZE, Z = 36, 12
START = (2.9, 33.1)                                                             # where the butt's middle is on the sprite
STEEL, BRASS, RED, HIDE, COPPER = RAMP["steel"], RAMP["gilt"], RAMP["crimson"], RAMP["hide"], RAMP["copper"]
CLEAR = (0, 0, 0, 0)
R2 = math.sqrt(0.5)


class Canvas:
    def __init__(self):
        self.im = Image.new("RGBA", (SIZE * Z, SIZE * Z), CLEAR)
        self.d = ImageDraw.Draw(self.im)

    @staticmethod
    def at(u, v):
        return ((START[0] + (u + v) * R2) * Z, (START[1] + (v - u) * R2) * Z)

    def poly(self, pts, c):
        self.d.polygon([self.at(*p) for p in pts], fill=tuple(c) + (255,))

    def disc(self, u, v, r, c):
        x, y = self.at(u, v)
        self.d.ellipse((x - r * Z, y - r * Z, x + r * Z, y + r * Z), fill=tuple(c) + (255,))

    def bar(self, u0, u1, lo, hi, ramp, tones):
        """A bar along the wrench from u0 to u1; lo(u), hi(u): its edges; `tones`: (share across, step), the first at its lit edge."""
        n = max(1, int((u1 - u0) * 4))
        for k in range(n):
            a, b = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n + 0.03
            last = 0.0
            for share, tone in tones:
                p, q = lo(a) + (hi(a) - lo(a)) * last, lo(a) + (hi(a) - lo(a)) * share
                self.poly([(a, p), (b, p), (b, q), (a, q)], ramp[tone])
                last = share


def draw():
    c = Canvas()
    flat = lambda k: (lambda u: k)                                                                                       # noqa: E731
    # the copper spring at its back, behind everything
    c.bar(16.4, 25.6, flat(4.2), flat(6.1), COPPER, ((0.45, 3), (0.8, 2), (1.0, 1)))
    for k in range(5):
        c.poly([(16.8 + k * 1.9, 4.0), (17.5 + k * 1.9, 4.0), (18.1 + k * 1.9, 6.3), (17.4 + k * 1.9, 6.3)], COPPER[0])
    # the hook's shank, up through the housing, a thread cut into its outer side
    c.bar(15.6, 31.0, flat(1.5), flat(4.7), STEEL, ((0.24, 7), (0.60, 5), (0.84, 4), (1.0, 2)))
    for k in range(9):
        u = 16.0 + k * 1.6
        c.poly([(u, 3.6), (u + 0.8, 3.6), (u + 0.8, 4.9), (u, 4.9)], STEEL[1])
    # the hook: out of the shank, over and down the other side; thick at the back, a beak at its end
    hook = [(28.6, 4.9), (31.4, 5.5), (34.0, 5.0), (36.0, 2.9), (37.0, -0.4), (37.0, -4.4), (36.0, -8.0), (34.4, -9.8), (32.9, -9.4), (33.2, -6.4), (33.0, -0.6), (31.6, 1.4), (28.6, 1.5)]
    c.poly(hook, STEEL[4])
    c.poly([(29.0, 3.2), (32.6, 3.0), (34.6, 1.0), (35.3, -2.4), (34.9, -6.4), (33.6, -9.2), (32.9, -9.4), (33.2, -6.4), (33.0, -0.6), (31.6, 1.4), (28.6, 1.5)], STEEL[5])
    c.poly([(33.0, -9.4), (34.4, -9.6), (35.9, -7.8), (36.8, -4.4), (36.9, -1.2), (36.0, -1.2), (35.8, -4.2), (34.9, -7.0), (33.9, -8.4)], STEEL[8])      # the light along its beak and over its back
    c.poly([(33.3, 5.1), (36.0, 2.9), (36.9, -0.2), (36.0, -0.2), (35.0, 2.2), (33.0, 4.0), (31.2, 4.5), (28.8, 4.1), (28.8, 4.9), (31.4, 5.5)], STEEL[2])
    # the handle: an I-beam, red enamel between two steel edges, its paint gone in places
    wide = lambda u: 1.9 + (u - 8) * 0.10                                                                                # noqa: E731
    c.bar(5.0, 19.6, lambda u: -wide(u), wide, STEEL, ((0.24, 8), (0.36, 6), (0.72, 3), (0.86, 4), (1.0, 2)))
    c.bar(12.6, 18.8, lambda u: -wide(u) * 0.40, lambda u: wide(u) * 0.52, RED, ((0.34, 4), (0.74, 3), (1.0, 2)))
    c.poly([(16.2, 0.2), (17.4, 0.2), (17.4, 1.2), (16.2, 1.2)], STEEL[6])
    # the grip: tarred leather wound round it, a brass band at either end
    fat = lambda u: 2.45 + 0.3 * math.sin((u - 4) * 0.5)                                                                   # noqa: E731
    c.bar(4.0, 11.4, lambda u: -fat(u), fat, HIDE, ((0.20, 4), (0.46, 3), (0.78, 2), (1.0, 1)))
    for k in range(4):
        u = 4.6 + k * 1.9
        c.poly([(u, -2.8), (u + 0.75, -2.8), (u + 2.0, 2.8), (u + 1.25, 2.8)], HIDE[0])
    for u, w in ((3.5, 2.6), (11.2, 2.8)):
        c.bar(u, u + 1.4, flat(-w), flat(w), BRASS, ((0.26, 9), (0.52, 6), (0.82, 4), (1.0, 2)))
    # the butt: a ring to hang it by
    c.disc(1.7, 0.0, 2.7, STEEL[4])
    c.disc(1.4, -0.4, 2.1, STEEL[6])
    c.poly([(0.3, -2.1), (2.4, -2.5), (2.7, -1.8), (0.5, -1.4)], STEEL[8])
    c.disc(1.7, 0.0, 1.05, STEEL[0])
    # the housing, and the heel jaw on it
    c.poly([(18.6, -3.0), (20.0, -4.0), (27.4, -4.6), (27.4, 2.6), (20.0, 3.4), (18.6, 3.0)], STEEL[3])
    c.poly([(18.6, -3.0), (20.0, -4.0), (27.4, -4.6), (27.4, -3.4), (20.0, -2.8), (18.6, -2.0)], STEEL[7])
    c.poly([(18.6, 2.2), (27.4, 1.8), (27.4, 2.6), (20.0, 3.4), (18.6, 3.0)], STEEL[1])
    c.poly([(25.2, -7.6), (28.3, -7.9), (28.3, 1.5), (25.4, 1.5)], STEEL[5])
    c.poly([(25.0, -7.6), (28.3, -7.9), (28.3, -6.7), (25.1, -6.3)], STEEL[8])
    c.poly([(25.3, -6.3), (26.2, -6.3), (26.2, 1.5), (25.4, 1.5)], STEEL[3])
    # the teeth of both jaws, in each other's faces
    for k in range(5):
        v = -7.6 + k * 1.75
        c.poly([(28.2, v), (29.6, v + 0.7), (28.2, v + 1.4)], STEEL[8 if k < 2 else 6])
        c.poly([(33.3, v - 0.5), (31.8, v + 0.2), (33.3, v + 0.9)], STEEL[7 if k < 2 else 5])
    # the nut: a brass drum across the housing, knurled
    c.bar(20.2, 24.3, flat(-5.2), flat(5.0), BRASS, ((0.16, 9), (0.40, 7), (0.70, 5), (0.88, 3), (1.0, 2)))
    for k in range(7):
        v = -4.6 + k * 1.5
        c.poly([(20.2, v), (24.3, v), (24.3, v + 0.55), (20.2, v + 0.55)], BRASS[4 if v < -1 else 2 if v < 2.5 else 1])
    c.poly([(20.2, -5.2), (20.8, -5.2), (20.8, 5.0), (20.2, 5.0)], BRASS[3])
    return c.im


# by hand on the finished sprite: the teeth of both jaws (light ones standing out of the dark line of the gap), a seam where the hook leaves its shank, a rivet, two old scratches
TOUCHES = (("8", ((20, 9), (22, 11), (22, 7), (24, 9), (26, 14))), ("7", ((26, 8), (27, 11), (19, 12))), ("3", ((27, 9), (25, 13), (26, 15), (24, 14), (18, 9))), ("2", ((24, 15), (27, 14))), ("6", ((23, 6), (24, 7), (25, 8), (26, 10), (26, 11))))


def touches(im):
    for step, places in TOUCHES:
        for x, y in places:
            im.putpixel((x, y), tuple(STEEL[int(step)]) + (255,))


def pixelate(master):
    src, px = master.load(), {}
    for y in range(SIZE):
        for x in range(SIZE):
            votes = {}
            for j in range(1, Z, 2):
                for i in range(1, Z, 2):
                    c = src[x * Z + i, y * Z + j]
                    votes[c] = votes.get(c, 0) + 1
            solid = {c: n for c, n in votes.items() if c[3]}
            if sum(solid.values()) >= 18:
                px[(x, y)] = max(solid.items(), key=lambda q: q[1])[0][:3]
    dark = {tuple(c): (ramp[0], ramp[1]) for ramp in (COPPER, HIDE, RED, BRASS, STEEL) for c in ramp}
    out = dict(px)
    for y in range(SIZE):
        for x in range(SIZE):
            if (x, y) in px:
                continue
            near = [(i, j) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1)) if (x + i, y + j) in px]
            if near:
                i, j = near[0]
                deep, soft = dark[tuple(px[(x + i, y + j)])]
                lit = near[0] in ((1, 0), (0, 1)) and (x - 1, y) not in px and (x, y - 1) not in px                      # it faces the light
                out[(x, y)] = soft if lit else deep
    im = Image.new("RGBA", (SIZE, SIZE), CLEAR)
    for (x, y), c in out.items():
        im.putpixel((x, y), tuple(c) + (255,))
    return im


def wrench():
    im = pixelate(draw())
    touches(im)
    return im


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    q = ap.parse_args()
    if not q.preview:
        export(wrench(), OUT)
        sys.exit()
    page = Image.new("RGBA", (1300, 560), (44, 46, 66, 255))
    page.paste((150, 190, 232, 255), (900, 0, 1300, 560))
    new, old = wrench(), Image.open(OUT).convert("RGBA")
    page.alpha_composite(new.resize((SIZE * 14, SIZE * 14), Image.NEAREST), (10, 20))
    page.alpha_composite(old.resize((old.width * 5, old.height * 5), Image.NEAREST), (540, 60))
    page.alpha_composite(new.resize((SIZE * 10, SIZE * 10), Image.NEAREST), (920, 20))
    page.alpha_composite(new.resize((SIZE * 2, SIZE * 2), Image.NEAREST), (1000, 420))
    page.convert("RGB").save(q.preview)
