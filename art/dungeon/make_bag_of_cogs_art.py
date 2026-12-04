"""The Bag of Cogs and its cogs (D4), 0.17.0 (user: "a new mage weapon called "bag of cogs" it should shoot a burst of 5 bouncing
rusted cog projectiles ... with varying sizes (50% bigger or 50% smaller, at random)"). Run from the repo root:

    python -P art/dungeon/make_bag_of_cogs_art.py [--preview FILE]

The item (16 x 16 art): a leather sack (the hide ramp) bulging with its load, its neck cinched by a brass-capped cord, two rusted
cogs (the Rusted Cog's copper ramp) spilling out of its mouth at the top-right; lit from the top-left (the sack a dome: light
upper-left, shade lower-right, a crease where the cord pulls it in), its outline its own ramps.
The cogs (BagOfCogsCog.png): five rusted cogs, 6, 9, 12, 15 and 18 art px across (half to one and a half of the middle one; the
game draws each at its own size, never scaled), in 18 x 18 cells 1 px apart. Each: teeth round a rim (more teeth as it
grows), an axle hole, lit from the top-left (a ramp step per band of the light), a few rust patches a step darker at fixed
spots (the same on every frame: the game turns the whole sprite). The two smallest are drawn by hand (SMALL).

Outputs: Content/Dungeon/Weapons/BagOfCogs.png, Content/Dungeon/Weapons/BagOfCogsCog.png
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import Pix, export, preview  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Dungeon/Weapons/"
COPPER, HIDE, BRASS, OAK = RAMP["copper"], RAMP["hide"], RAMP["brass"], RAMP["oak"]
SIZES = (6, 9, 12, 15, 18)
TEETH = (4, 6, 7, 8, 9)
CELL = 18
SMALL = {                                    # copper ramp steps (0 darkest .. 4 lightest), "." empty
    6: ("..43..",
        ".4433.",
        "440032",
        "330022",
        ".3221.",
        "..21.."),
    9: ("..4.4.3..",
        ".4443332.",
        "444333332",
        ".4300032.",
        "443000221",
        ".3300021.",
        "333222221",
        ".2222211.",
        "..2.1.1.."),
}
LIGHT = (-0.7071, -0.7071)


def cog(p, ox, oy, d, teeth, rust_seed=0):
    """A cog d art px across with its top-left at (ox, oy): chunky teeth (a wide duty: blocks, not spikes) round a rim, a
    groove a step darker round the hub on the bigger ones, an axle drawn dark (a see-through hole read as a ring at this
    size), lit from the top-left."""
    if d in SMALL:
        # too small for the round recipe (6 px came out a cross, then a spool once outlined; 9 px a blob): drawn by hand, the
        # copper ramp's steps placed for the light (top-left light, bottom-right dark: their own outline), every pixel locked
        # so the outline pass leaves them as drawn. 6 px: a round cog with four stubby teeth round a 2 x 2 axle; 9 px: a
        # toothed ring (three teeth a side) round a 3 x 3 axle. No rust spots: a spot would eat a tooth at this size.
        for y, row in enumerate(SMALL[d]):
            for x, ch in enumerate(row):
                if ch != ".":
                    p.put(ox + x, oy + y, COPPER, int(ch), lock=True)
        return
    c = d / 2.0
    root = c - (1.0 if d < 12 else 1.8)
    axle = 0.8 if d < 12 else d * 0.09 + 0.4
    for y in range(d):
        for x in range(d):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            r, a = math.hypot(dx, dy), math.atan2(dy, dx)
            edge = c - 0.1 if math.cos(teeth * a + 0.4) > -0.2 else root
            if r > edge:
                continue
            lit = (dx * LIGHT[0] + dy * LIGHT[1]) / max(c, 1.0)
            i = 4 if lit > 0.45 else 3 if lit > -0.05 else 2 if lit > -0.5 else 1
            if d >= 12 and root * 0.5 < r < root * 0.68:
                i = max(1, i - 1)                                     # the groove round the hub
            if r < axle:
                i = 0                                                 # the axle
            p.put(ox + x, oy + y, COPPER, i, lock=r < axle)
    # rust: a few patches a step darker, at fixed spots of this size
    k = 0
    for y in range(d):
        for x in range(d):
            h = (x * 73 + y * 151 + d * 37 + rust_seed * 11) % 97
            q = p.get(ox + x, oy + y)
            if q and h < 9 and q[1] > 1:
                p.shift(ox + x, oy + y, -1)
                k += 1


def cog_sheet():
    p = Pix(CELL * len(SIZES) + len(SIZES) - 1, CELL)
    for k, (d, t) in enumerate(zip(SIZES, TEETH)):
        off = (CELL - d) // 2
        cog(p, k * (CELL + 1) + off, off, d, t, k)
    p.outline()
    return p


def bag():
    p = Pix(16, 16)
    # the sack: a dome from x 1..12, y 5..15, lit from the top-left
    cx, cy, rx, ry = 6.5, 10.5, 5.8, 5.2
    for y in range(4, 16):
        for x in range(0, 14):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if dx * dx + dy * dy > 1.0 or y < 5:
                continue
            lit = -(dx * 0.7 + dy * 0.7)
            i = 5 if lit > 0.55 else 4 if lit > 0.1 else 3 if lit > -0.35 else 2
            p.put(x, y, HIDE, i)
    for x in (4, 7, 10):                                             # creases where the cord pulls it in
        p.shift(x, 6, -1)
        p.shift(x, 7, -1)
    # the neck and its cord
    for x in range(4, 10):
        p.put(x, 4, HIDE, 3)
        p.put(x, 3, HIDE, 4 if x < 7 else 3)
    for x in range(3, 11):
        p.put(x, 5, OAK, 2 if x < 9 else 1)
    p.put(11, 5, BRASS, 4)
    p.put(11, 6, BRASS, 3)
    p.outline()
    # a cog spilling out of its mouth at the top-right (drawn over, its own outline)
    q = Pix(16, 16)
    cog(q, 7, 0, 9, 6, 1)
    q.outline()
    for (x, y), v in q.m.items():
        p.m[(x, y)] = v
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    item = bag().image()
    export(item, OUT + "BagOfCogs.png")
    sheet = cog_sheet().image()
    export(sheet, OUT + "BagOfCogsCog.png")
    if a.preview:
        preview([item, sheet], a.preview, scale=8)


if __name__ == "__main__":
    main()
