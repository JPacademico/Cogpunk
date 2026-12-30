"""Lockjaw (D4), 0.96.0 (user: "add a new hardmode lance with big range crafted using the tetanus and the scorpion sting lance and souls of might"). Run from the repo root:

    python -P art/soulweapons/make_lockjaw_art.py [--preview FILE]

A scorpion's tail made the way the Destroyer is: rusted rings on a rod, a light of might in each, that slide apart as it is thrust; at its end a pair of steel jaws on a gear, and the sting between them.
Redrawn at two thirds of its size in 0.97.0 (user: "lockjaw lance should be a bis smaller (not in range) right now is covers much of the player"; the big one: previous/).

Outputs, Content/SoulWeapons/:
    Lockjaw.png, Lockjaw_Glow.png              the item, folded, from the bottom left to the top right
    LockjawParts.png, LockjawParts_Glow.png    side by side, pointing right, all 22 art px high, the rod's line in the middle: the grip, a ring of each of three sizes, a length of rod, the head shut, half open, open
"""
import argparse
import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soulkit import FLAT, R, Plane, Relief, Turned, cells, export, paint, picture, preview, rolling, turned  # noqa: E402

OUT = "Content/SoulWeapons/"
HIGH, MID = 22, 11.0
M = int(MID)
STEEL, RUST, GILT, RED, JADE, BLUE = R["steel"], R["copper"], R["gilt"], R["crimson"], R["jadey_jade"], R["denim"]
MIGHT = [(46, 58, 100), (74, 136, 244), (92, 172, 237), (220, 250, 242), (255, 255, 255)]


def steel(seed, much=0.56, lo=2, hi=7):
    """Old plate: rust in patches that stay on it."""
    def skin(s, w, t, v):
        n = rolling(s * 0.36, w * 0.46, seed)
        return (RUST, 1, 4, 0, False) if n > much else (STEEL, lo, hi, 0, False)
    return skin


def gilt(s, w, t, v):
    return GILT, 2, 8, 0, False


def light(plane, x):
    """A lamp of might let into the plate on the rod's line: a dark seat, lit from its upper left."""
    for i in range(-1, 3):
        for j in (-2, -1, 0, 1):
            if i in (-1, 2) and j in (-2, 1):
                continue
            plane.put(x + i, M + j, STEEL[0])
    for i in range(2):
        plane.put(x + i, M - 1, MIGHT[4 - i], True)
        plane.put(x + i, M, MIGHT[3 - i], True)


def grip():
    p, f = Plane(), Relief()
    f.tube("haft", [(2.6, MID, 1.7, 0), (11.4, MID, 1.7, 0)], caps=(False, False))
    f.tube("knob", [(1.6, MID, 2.0, 2), (2.8, MID, 2.0, 2)])
    f.tube("ring", [(11.6, MID, 3.5, 3), (13.8, MID, 3.5, 3)], caps=(False, False))
    f.tube("socket", [(13.6, MID, 2.7, 1), (17.4, MID, 2.4, 1)], caps=(False, False))
    f.plate("up", [(11.2, MID - 2.4), (9.8, MID - 5.6), (12.2, MID - 4.6), (14.0, MID - 2.4)], FLAT, z=4, high=2, soft=2)
    f.plate("down", [(11.2, MID + 2.4), (9.8, MID + 5.6), (12.2, MID + 4.6), (14.0, MID + 2.4)], FLAT, z=4, high=2, soft=2)

    def wrap(s, w, t, v):
        return RED, 1, 5, -1 if int(s + w * 0.8 + 40) % 3 == 0 else 0, False
    paint(p, f, {"haft": wrap, "knob": gilt, "ring": gilt, "up": gilt, "down": gilt, "socket": steel(4)}, (STEEL[0], GILT[1]))
    light(p, 12)
    return p, 18


def ring(r, seed):
    """One ring of the tail: a sleeve that widens towards the tip, its lip over the next one's root."""
    p, f = Plane(), Relief()
    f.tube("sleeve", [(0.8, MID, r - 0.9, 0), (6.0, MID, r - 0.2, 0)], caps=(False, False))
    f.tube("lip", [(5.4, MID, r + 0.2, 2), (7.2, MID, r, 2)], caps=(False, False))
    f.plate("spine", [(1.8, MID - r + 0.8), (4.9, MID - r - 1.5), (6.4, MID - r + 0.6)], FLAT, z=3, high=2, soft=2)
    paint(p, f, {"sleeve": steel(seed), "lip": gilt, "spine": steel(seed + 3, 0.8)}, (STEEL[0], STEEL[1]))
    light(p, 2)
    return p, 8


def rod():
    p = Plane()
    for x in range(8):
        for y, k in ((-2, 0), (-1, 6), (0, 3), (1, 0)):
            p.put(x, M + y, STEEL[k])
        if x % 4 == 1:
            p.put(x, M - 1, STEEL[4])
            p.put(x, M, STEEL[2])
    return p, 8


JAW_SEEDS = (16, 11)                                                                                 # their rust: the lower one's, the upper one's
JAW = [(-1.9, 0.0), (-0.8, -2.8), (2.6, -4.9), (7.4, -5.4), (12.0, -4.3), (15.4, -1.8), (17.0, 1.9), (13.8, -0.4), (11.6, -1.4), (10.4, 1.2), (8.2, -2.2), (6.6, 0.6), (4.6, -2.0), (1.6, -0.6)]


def head(open_, needle=True):
    """The jaws turned `open_` degrees apart; between them the jade bulb and its needle, further out the wider they are."""
    p, f = Plane(), Relief()
    out = open_ / 34.0 * 2.0
    f.tube("neck", [(0.0, MID, 2.2, 0), (4.4, MID, 2.6, 0)], caps=(False, False))
    paint(p, f, {"neck": steel(9)}, (STEEL[0], STEEL[1]))
    f = Relief()
    f.tube("bulb", [(6.4 + out, MID, 1.3, 0), (9.0 + out, MID, 2.3, 0), (12.0 + out, MID, 0.9, 0)])

    def jade(s, w, t, v):
        return JADE, 1, 5, 0, False
    paint(p, f, {"bulb": jade}, (JADE[0], JADE[1]))
    shut = open_ < 8
    for x in range(8, 20 if shut else 8):                                                     # shut, it is dark in there, and only the needle's point stands out
        for y in range(M - 2, M + 2):
            p.put(x, y, STEEL[0])
    for x in range(21 if shut else int(11 + out), 24 if needle else 0):                                        # the needle: two pixels, then one
        thin = x > 20
        for y, c in ((M - 1, STEEL[8]), (M, STEEL[5])) if not thin else ((M - 1, STEEL[8]),):
            p.put(x, y, c)
        if not thin:
            p.put(x, M - 2, STEEL[0])
            p.put(x, M + 1, STEEL[0])
    for side in (1, -1):                                                                      # the lower one is the upper one seen in the rod
        f = Relief()
        pts = [(x, y * side) for x, y in JAW]
        f.plate("jaw", pts, Turned((5.4, MID - 1.1 * side), math.radians(-(open_ - 5.0) * side)), z=5, high=3, soft=3)
        paint(p, f, {"jaw": steel(JAW_SEEDS[side > 0], 0.52, 3 if side > 0 else 2, 8 if side > 0 else 6)}, (STEEL[0], STEEL[1]), rim=2 if side > 0 else 0)
    f = Relief()
    f.tube("hub", [(5.2, MID, 2.0, 9), (5.6, MID, 2.0, 9)])
    paint(p, f, {"hub": gilt}, (GILT[0], GILT[1]))
    p.put(5, M - 1, MIGHT[4], True)
    p.put(5, M, MIGHT[3], True)
    return p, 25


def item(parts):
    """The whole of it folded, drawn along a line and turned up by 45 degrees."""
    line = []
    x = 0
    for (p, w), step in ((parts["grip"], 16), (parts["large"], 6), (parts["middle"], 6), (parts["small"], 6), (head(17.0, False), 25)):
        line.append((p, w, x))
        x += step
    size = (46, 46)
    out = [Image.new("RGBA", size) for _ in range(2)]
    for k, glow in enumerate((False, True)):
        flat = Image.new("RGBA", (x, HIGH))
        for p, w, at in reversed(line[:-1]):
            flat.alpha_composite(picture(p, w, HIGH, only_glow=glow), (at, 0))
        head_ = picture(line[-1][0], line[-1][1], HIGH, only_glow=glow)
        flat.alpha_composite(head_, (line[-1][2], 0))
        out[k] = turned(flat, -45, size, (0.0, MID), (2.6, 43.0))
    solid = out[0]                                                                             # a thin line falls apart when it is turned: the needle is drawn on the finished icon
    for x in range(34, 44):
        y = 45 - x
        for q, c in (((x - 1, y), STEEL[0]), ((x + 2, y), STEEL[0]), ((x, y), STEEL[8]), ((x + 1, y), STEEL[5])) if x < 42 else (((x, y), STEEL[8]),):
            if c != STEEL[0] or solid.getpixel(q)[3] == 0:
                solid.putpixel(q, c + (255,))
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--preview")
    args = a.parse_args()
    parts = {"grip": grip(), "large": ring(3.7, 11), "middle": ring(3.3, 12), "small": ring(2.9, 14), "rod": rod(), "shut": head(5.0), "half": head(17.0), "open": head(34.0)}
    order = ("grip", "large", "middle", "small", "rod", "shut", "half", "open")
    sheets = []
    for glow in (False, True):
        im, at = cells([picture(parts[n][0], parts[n][1], HIGH, only_glow=glow) for n in order])
        sheets.append(im)
    export(sheets[0], OUT + "LockjawParts.png")
    export(sheets[1], OUT + "LockjawParts_Glow.png")
    icon = item(parts)
    export(icon[0], OUT + "Lockjaw.png")
    export(icon[1], OUT + "Lockjaw_Glow.png")
    print("cells (2x):", ", ".join("%s %d+%d" % (n, x * 2, parts[n][1] * 2) for n, x in zip(order, at)))
    if args.preview:
        preview([icon[0], sheets[0]], args.preview, scale=5)


if __name__ == "__main__":
    main()
