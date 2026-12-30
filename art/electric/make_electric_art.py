"""Icons and arcs of the electricity rules (0.88.0, the arcs 0.91.0). Run from the repo root:

    python -P art/electric/make_electric_art.py [--preview FILE] [--pick FILE]

Content/Electric/Shocked.png       one bolt: a first stack of Shocked!
Content/Electric/ShockedTwice.png  two of them, and the field about to give: a second stack
Content/Electric/ShockArcs.png, ShockArcsLarge.png
    the thin arcs that run along an outline (Content/Electric/ShockArcs.cs), for bodies up to a man's size and for bigger ones. A row for each way the outline can lie (0, 22.5, 45, 67.5 and
    90 degrees, "/"; the flips give the rest, out being up and left), and in it SHAPES shapes of three beats: it strikes, its kinks have moved, it breaks up.
1x, exported 2x. The stun's icon and bones are drawn in art/disposalfacility/make_hall_current_art.py, where they were first needed.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("../bosses/trashtr0m", "../disposalfacility"):
    sys.path.insert(0, os.path.join(HERE, p))
from rig import RAMP  # noqa: E402
from make_facility_blocks_art import export  # noqa: E402
from make_facility_props_art import Art  # noqa: E402

AETHER, GILT, WHITE = RAMP["aether"], RAMP["gilt"], RAMP["steam"][3]
# a bolt, drawn by hand: # its heart, + its lit left edge, - its far edge
BOLT = ("....+##.", "...+##-.", "..+##-..", ".+##-...", "+######-", ".--+##-.", "..+##-..", ".+##-...", ".+#-....", "+#-.....", "+-......")
SMALL = ("...+#.", "..+#-.", ".+#-..", "+####-", ".-+#-.", ".+#-..", "+#-...", "+-....")


def icon(stamps, field, cracks=()):
    a = Art(16, 16)
    for y in range(16):
        for x in range(16):
            edge = x in (0, 15) or y in (0, 15)
            if x in (0, 15) and y in (0, 15):
                continue
            a.set(x, y, AETHER[0] if edge else field[0] if x + y < 15 else field[1])
    for x, y in cracks:
        a.set(x, y, AETHER[2])
    for rows, ox, oy in stamps:
        near = {(ox + x, oy + y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch != "."}
        for x, y in near:                                                        # a dark seam round it, so it stands off its field
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + i, y + j) not in near and 0 < x + i < 15 and 0 < y + j < 15:
                    a.set(x + i, y + j, AETHER[0])
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    a.set(ox + x, oy + y, {"#": GILT[8], "+": WHITE, "-": GILT[6]}[ch])
    return a


ICONS = {
    "Shocked": lambda: icon([(BOLT, 4, 2)], (AETHER[1], AETHER[0])),
    "ShockedTwice": lambda: icon([(SMALL, 2, 2), (SMALL, 8, 6)], (AETHER[1], AETHER[0]), ((2, 12), (3, 12), (3, 13), (4, 13), (5, 12), (12, 2), (12, 3), (13, 3), (11, 2))),
}

# ---- the arcs -------------------------------------------------------------------------------------------------------------------------------------------------------------
TURNS, SHAPES, BEATS = 5, 4, 3
SIZES = {"ShockArcs": dict(long=11, bulge=2.6, bends=4, cell=16), "ShockArcsLarge": dict(long=18, bulge=4.0, bends=5, cell=24)}
# the dice that threw the good ones, picked by eye (--pick shows many): a row for each turn
PICKS = {"ShockArcs": ((0, 10, 14, 22), (4, 14, 17, 22), (5, 11, 18, 20), (2, 13, 16, 22), (8, 10, 14, 22)),
         "ShockArcsLarge": ((0, 10, 16, 18), (4, 9, 15, 19), (4, 5, 10, 20), (4, 12, 16, 19), (4, 9, 14, 22))}


def line(p, q):
    (x0, y0), (x1, y1) = p, q
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)) for k in range(n + 1)]


def thin(path):
    """One pixel wide, no corners: a pixel goes when the ones before and after it touch already."""
    out = []
    for q in path:
        if out and q == out[-1]:
            continue
        out.append(q)
        while len(out) >= 3 and max(abs(out[-1][0] - out[-3][0]), abs(out[-1][1] - out[-3][1])) <= 1:
            del out[-2]
    return out


def arc(seed, turn, beat, long, bulge, bends, cell):
    """From one point of an outline to the next, bowed outwards (up and left), never straight. Its shade lies on the side of the body: thin as it is, it reads on a white one, too."""
    rng = random.Random(seed * 1009 + turn * 31 + cell)
    a = math.radians(turn * 90 / (TURNS - 1))
    d, n = (math.cos(a), -math.sin(a)), (-math.sin(a), -math.cos(a))
    side, pts = rng.choice((-1, 1)), []
    for k in range(bends + 1):
        inner = 0 < k < bends
        t = k / bends + (rng.uniform(-0.22, 0.22) / bends if inner else 0)
        up = bulge * (4 * t * (1 - t)) ** 0.75 if inner else 0
        if inner:
            up += side * rng.uniform(0.9, 1.7)
            side = -side
        s = (t - 0.5) * long
        pts.append((cell / 2 + d[0] * s + n[0] * (up - bulge * 0.4), cell / 2 + d[1] * s + n[1] * (up - bulge * 0.4)))
    if beat:
        pts = [p if k in (0, bends) else (p[0] + n[0] * rng.choice((-1.2, -0.8, 0.9, 1.3)), p[1] + n[1] * rng.choice((-1.2, -0.8, 0.9, 1.3))) for k, p in enumerate(pts)]
    at = [(math.floor(x), math.floor(y)) for x, y in pts]
    path = thin([q for p, r in zip(at, at[1:]) for q in line(p, r)])
    art, last = Art(cell, cell), len(path) - 1
    middle = [1 - abs(k / max(1, last) - 0.5) * 2 for k in range(len(path))]
    if beat < 2:
        for k, q in enumerate(path):
            s = (q[0] - round(n[0] * 0.75), q[1] - round(n[1] * 0.75))
            if middle[k] >= (0.2, 0.5)[beat] and s not in path:
                art.set(*s, AETHER[2] if beat == 0 or k % 3 else AETHER[1])
    for k, q in enumerate(path):
        m = middle[k]
        if beat == 2 and (k + seed) % 5 in (0, 1):
            continue
        art.set(*q, (WHITE if m > 0.22 else AETHER[3]) if beat == 0 else (WHITE if m > 0.45 else AETHER[3] if m > 0.16 else AETHER[2]) if beat == 1 else AETHER[3] if m > 0.55 and k % 2 else AETHER[2])
    if beat == 0:                                                                # one short fork, outwards
        x, y = path[rng.randrange(max(1, last // 3), max(2, last * 2 // 3))]
        way = rng.choice((-1, 1))
        for j in range(1, 3 + (long > 14)):
            q = (round(x + n[0] * j + d[0] * way * j * 0.6), round(y + n[1] * j + d[1] * way * j * 0.6))
            if q not in art.px:
                art.set(*q, AETHER[3] if j == 1 else AETHER[2])
    return art


def arcs(name):
    size, step = SIZES[name], SIZES[name]["cell"] + 1
    page = Image.new("RGBA", (step * SHAPES * BEATS, step * TURNS))
    for turn, seeds in enumerate(PICKS[name]):
        for k, seed in enumerate(seeds):
            for beat in range(BEATS):
                page.paste(arc(seed, turn, beat, **size).image(), ((k * BEATS + beat) * step, turn * step))
    return page


def pick(path, throws=26):
    """Every throw's first two beats, to choose PICKS from."""
    rows = []
    for name, size in SIZES.items():
        c, z = size["cell"], 4
        for turn in range(TURNS):
            row = Image.new("RGBA", (throws * (c + 1) * z, (2 * c + 2) * z), (36, 38, 60, 255))
            for seed in range(throws):
                for beat in range(2):
                    row.alpha_composite(arc(seed, turn, beat, **size).image().resize((c * z, c * z), Image.NEAREST), (seed * (c + 1) * z, beat * c * z))
            rows.append(row)
    page = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)))
    y = 0
    for r in rows:
        page.paste(r, (0, y))
        y += r.height
    page.save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--pick")
    q = ap.parse_args()
    if q.pick:
        pick(q.pick)
        sys.exit()
    if q.preview:
        page = Image.new("RGBA", (60, 24), (60, 60, 70, 255))
        for k, fn in enumerate(ICONS.values()):
            page.alpha_composite(fn().image(), (4 + k * 20, 4))
        page.alpha_composite(Image.open("Content/Electric/Electrocuted.png").convert("RGBA").resize((16, 16), Image.NEAREST), (42, 4))
        page.resize((page.width * 12, page.height * 12), Image.NEAREST).convert("RGB").save(q.preview)
        sys.exit()
    for name, fn in ICONS.items():
        export(fn().image(), "Content/Electric/%s.png" % name)
    for name in SIZES:
        export(arcs(name), "Content/Electric/%s.png" % name)
