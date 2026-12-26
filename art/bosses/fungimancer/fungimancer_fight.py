"""The Fungimancer's fight things (D4). Called by make_fungimancer_art.export_all;
run alone for a preview:

    python -P art/bosses/fungimancer/fungimancer_fight.py PREVIEW.png

Outputs under Content/Bosses/Fungimancer/:
    Polymorph/Polymorphed.png, Polymorph/ShellShocked.png   the debuff icons (16 x 16)
His mushrooms, his spores, his bubble and his missile are make_mushrooms_art.py's since 0.82.0 (as they were: previous/fungimancer_fight_0-81-1.py).
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, HERE)
from rig import RAMP  # noqa: E402
from sculpt import Frame, Ell, Tube, Part, render  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402

K, EM, AE, SM, IV, AM, GI, FEL, EMR, PL, LE, BR = (
    RAMP[k] for k in ("crimson", "ember", "aether", "steam", "ivory", "amethyst", "gilt", "fel", "emerald", "plum", "leather", "brass")
)
CYAN = (67, 221, 248)
SPECTRUM = (K[4], EM[2], EM[3], FEL[6], EMR[4], CYAN, AE[2], AM[4])
CAP = ((5, 32, 51), (10, 47, 71), (6, 67, 88), (8, 100, 114), (11, 135, 137), (12, 176, 161), CYAN)
DARK = (8, 4, 6)


def img(px, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def stack(frames, w, h):
    out = Image.new("RGBA", (w, (h + 1) * len(frames)), (0, 0, 0, 0))
    for k, im in enumerate(frames):
        out.alpha_composite(im, (0, k * (h + 1)))
    return out


def outline(px, edge_colour):
    edge = {}
    for (x, y) in px:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in px:
                edge[q] = edge_colour
    edge.update(px)
    return edge


def sel_outline(px, owner, w, h):
    edge = {}
    for (x, y) in px:
        out_c = owner.get((x, y), PL[0])
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in px and 0 <= q[0] < w and 0 <= q[1] < h:
                edge[q] = out_c
    edge.update(px)
    return edge


def polymorph_icon():
    FR = RAMP["frog"]
    px = {}
    for y in range(16):
        for x in range(16):
            dx, dy = (x + 0.5 - 8.0) / 6.6, (y + 0.5 - 10.0) / 4.8
            if dx * dx + dy * dy <= 1.0:
                lit = -(dx * 0.6 + dy * 0.8)
                px[(x, y)] = FR[max(2, min(6, 4 + (1 if lit > 0.3 else 0) + (1 if lit > 0.75 else 0) - (1 if lit < -0.3 else 0)))]
    for (ex, ey) in ((4, 6), (10, 6)):
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 1), (2, 1), (0, -1), (1, -1)):
            px[(ex + dx, ey + dy)] = FR[5]
        px[(ex, ey)] = EM[3]
        px[(ex + 1, ey)] = EM[2]
        px[(ex, ey + 1)] = EM[2]
        px[(ex + 1, ey + 1)] = DARK
    for x in range(4, 12):
        px[(x, 12)] = FR[1]
    for (x, y, c) in ((7, 2, CAP[5]), (8, 2, CAP[5]), (6, 3, CAP[4]), (7, 3, CAP[6]), (8, 3, CAP[5]), (9, 3, CAP[4]), (7, 4, IV[4]),
                      (8, 4, IV[3])):
        px[(x, y)] = c
    return img(outline(px, FR[0]), 16, 16)


def shell_shocked_icon():
    px = {}
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - 8.0, y + 0.5 - 9.0
            d = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            r = 3.0 + 1.6 * (math.cos(a * 8) > 0.3)
            if d <= r:
                px[(x, y)] = SM[3] if d < 1.6 else SM[2] if d < 2.6 else SM[1]
    for (sx, sy) in ((3, 3), (12, 4), (8, 1)):
        for (dx, dy, c) in ((0, 0, GI[8]), (1, 0, GI[7]), (-1, 0, GI[7]), (0, 1, GI[7]), (0, -1, GI[7])):
            px[(sx + dx, sy + dy)] = c
    return img(outline(px, AE[0]), 16, 16)


def export_fight(out):
    export(polymorph_icon(), out + "Polymorph/Polymorphed.png")
    export(shell_shocked_icon(), out + "Polymorph/ShellShocked.png")


def preview(path, sc=6):
    tiles = [polymorph_icon(), shell_shocked_icon()]
    w = sum(t.width * sc + 8 for t in tiles) + 8
    h = max(t.height for t in tiles) * sc + 16
    out = Image.new("RGBA", (w, h), (30, 34, 60, 255))
    x = 8
    for t in tiles:
        out.alpha_composite(t.resize((t.width * sc, t.height * sc), Image.NEAREST), (x, 8))
        x += t.width * sc + 8
    out.save(path)
    print("preview", path)


if __name__ == "__main__":
    preview(sys.argv[1] if len(sys.argv) > 1 else "fight_preview.png", sc=3)
