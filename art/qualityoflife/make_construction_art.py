"""Generator for the compacted structures' item icons (0.22.0, D4).
Run from the repo root:

    python -P art/qualityoflife/make_construction_art.py [--preview OUT.png]

User (2026-12-07): "add two new construction itens: 1 - compacted house ... 2 - compacted bridge". Both 16x16 art px (items:
12-24), drawn by hand with art/templates/pixkit.py, light from the top-left, ramp-coloured outlines (no black):

* CompactedHouse: a little wooden house as a model on a riveted brass base plate: a copper gable roof (the lit left slope a
  step lighter, shingle rows on the shaded one) over an eave shadow, oak plank walls with two seams, a dark door with a brass
  knob, two lit windows, a copper stove pipe.
* CompactedBridge: four oak planks stacked flush and staggered (each lit on top, a dark seam under it, its cut end lit),
  bound by two twisted rope bands, a brass buckle on the near one.

Outputs Content/QualityOfLife/Construction/CompactedHouse.png and CompactedBridge.png (32x32 at 2x).
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
from pixkit import Pix, export, preview  # noqa: E402

OUT = "Content/QualityOfLife/Construction/"

# cogpunk.gpl ramps, darkest first
OAK = [(40, 21, 14), (76, 40, 22), (110, 60, 30), (146, 86, 42), (180, 116, 60), (212, 154, 90)]
COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
IRON = [(21, 22, 28), (46, 50, 59), (79, 85, 98), (127, 135, 148), (183, 191, 202)]
EMBER = [(77, 20, 10), (163, 48, 26), (236, 113, 40), (255, 199, 90)]
IVORY = [(52, 38, 30), (104, 84, 64), (152, 132, 104), (196, 180, 150), (228, 218, 192), (250, 246, 230)]


def house():
    p = Pix(16, 16)
    # the roof: a gable from the apex (x 7-8, row 1) to the eaves (x 1-14, row 6), shingle rows on both slopes
    for r in range(1, 7):
        x0, x1 = 8 - r, 7 + r
        for x in range(x0, x1 + 1):
            left = x <= 7
            shade = (4 if left else 3) - (1 if r % 2 == 0 else 0)
            if r % 2 == 0 and (x + r) % 4 == 0:
                shade += 1                                  # the shingles' staggered joints
            p.put(x, r, COPPER, shade)
    for x in range(1, 15):
        p.put(x, 7, COPPER, 1)                              # the eave's underside
    # the stove pipe through the shaded slope
    for r in range(0, 5):
        p.put(10, r, COPPER, 3)                             # a copper stove pipe
        p.put(11, r, COPPER, 2)
    # the walls: oak planks, the row under the eave in its shadow, two seams
    for r in range(8, 14):
        for x in range(2, 14):
            shade = 4
            if r == 8:
                shade = 2
            elif r in (10, 12):
                shade = 3
            if x == 2 and r > 8:
                shade = min(5, shade + 1)                   # the lit corner board
            p.put(x, r, OAK, shade)
    # the door and its knob
    for r in range(10, 14):
        for x in (7, 8):
            p.put(x, r, OAK, 1)
    # windows: lit from inside
    for (wx, wy) in ((3, 9), (11, 9)):
        p.put(wx, wy, EMBER, 3)
        p.put(wx + 1, wy, EMBER, 2)
        p.put(wx, wy + 1, EMBER, 2)
        p.put(wx + 1, wy + 1, EMBER, 2)
    # the base plate
    for x in range(1, 15):
        p.put(x, 14, BRASS, 3)
        p.put(x, 15, BRASS, 2)
    p.outline()
    p.put(8, 12, BRASS, 5, lock=True)                        # the knob
    for x in (3, 12):
        p.put(x, 14, BRASS, 5, lock=True)                    # rivets
    return p


def bridge():
    p = Pix(16, 16)
    planks = ((2, 14, 2), (1, 13, 5), (2, 14, 8), (1, 13, 11))   # (x0, x1, top row): four planks stacked flush, staggered
    for (x0, x1, top) in planks:
        for x in range(x0, x1 + 1):
            p.put(x, top, OAK, 4)
            p.put(x, top + 1, OAK, 3 if (x + top) % 5 else 2)   # a grain streak along the middle
            p.put(x, top + 2, OAK, 1)                           # the seam: the plank below is in its shadow
        # the cut end (the left one faces the light): end grain
        p.put(x0, top, OAK, 5)
        p.put(x0, top + 1, OAK, 4)
    # two rope bands round the stack, twisted (a darker twist every other pixel)
    for bx in (4, 10):
        for r in range(1, 15):
            p.put(bx, r, IVORY, 4 if r % 2 else 3)
            p.put(bx + 1, r, IVORY, 3 if r % 2 else 2)
    p.outline()
    # the buckle on the near band
    p.put(10, 7, BRASS, 5, lock=True)
    p.put(11, 7, BRASS, 4, lock=True)
    p.put(10, 8, BRASS, 3, lock=True)
    p.put(11, 8, BRASS, 2, lock=True)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    sprites = {"CompactedHouse": house(), "CompactedBridge": bridge()}
    for name, p in sprites.items():
        print(name, len(p.colours()), "colours")
        export(p.image(), OUT + name + ".png")
    if a.preview:
        preview([p.image() for p in sprites.values()], a.preview, scale=6)


if __name__ == "__main__":
    main()
