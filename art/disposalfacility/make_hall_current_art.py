"""Source for the current in the containment hall's catwalks (D4, 0.76.0, user: "make so the plataforms on the arena eletrocute at random, one plataform every 5
seconds, dealing heavy damage and stun to player on it (ensure cool effect)"). Run from the repo root:

    python -P art/disposalfacility/make_hall_current_art.py [--preview FILE]

Blue-white, the one colour in the hall that is not hers, so nobody takes it for the sludge or her breath. 1x, exported 2x, frames under each other with a
1 px gutter:
    CatwalkShock.png        8 frames of 4 tiles of current (32 x 28; they join end to end; the grating's top is row 21)
    CatwalkShock_Creep.png  4 of what crawls along the edge behind the two sparks (32 x 9; the top is row 5)
    CatwalkShock_Spark.png  4 of a spark that runs in from an end (17 x 17, its middle)
    CatwalkShock_Burst.png  5 of the clap where they meet and at both ends (40 x 40, its middle)
    ../Electrocuted_Arcs.png  6 of the arcs over whoever it caught (24 x 32); ../Electrocuted_Bones.png  what shows of them for an instant (20 x 28, a player's frame)
    ../Electrocuted.png     the debuff's icon
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("../bosses/trashtr0m", "."):
    sys.path.insert(0, os.path.join(HERE, p))
from rig import RAMP  # noqa: E402
from make_facility_blocks_art import export, noise  # noqa: E402
from make_facility_props_art import Art  # noqa: E402

AETHER, IVORY, STEEL, GILT = (RAMP[k] for k in ("aether", "ivory", "steel", "gilt"))
WHITE = RAMP["steam"][3]
OUT = "Content/DisposalFacility/Boss/Projectiles/"
TONES = (WHITE, AETHER[3], AETHER[2], AETHER[1])               # its heart, its edge, its glow, the last of it


class Bolt:
    """Jagged lines laid on a strip that closes on itself (or not), brightest at the line."""

    def __init__(self, w, h, wrap=True):
        self.w, self.h, self.wrap, self.near = w, h, wrap, {}

    def line(self, pts, power=1.0):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
            for k in range(n + 1):
                x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                for i, j, d in ((0, 0, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 2), (-1, 1, 2), (1, -1, 2), (-1, -1, 2)):
                    px, py = math.floor(x) + i, math.floor(y) + j
                    if self.wrap:
                        px %= self.w
                    if 0 <= px < self.w and 0 <= py < self.h:
                        q = d + (1 - power) * 2
                        self.near[(px, py)] = min(q, self.near.get((px, py), 9))

    def art(self, a=None, seed=0):
        a = a or Art(self.w, self.h)
        for (x, y), d in self.near.items():
            grain = noise(x // 2, y // 2, seed)
            k = 0 if d < 0.3 else 1 if d < 0.9 or d < 1.2 and grain > 0.62 else 2 if d < 1.7 else 3
            if k == 3 and grain < 0.80 or k == 2 and grain < 0.22:
                continue
            a.set(x, y, TONES[k])
        return a


def jag(rng, x0, y0, x1, y1, step, wild):
    """From one point to another, not straight."""
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step))
    out = [(x0, y0)]
    for k in range(1, n):
        t = k / n
        out.append((x0 + (x1 - x0) * t + rng.uniform(-wild, wild), y0 + (y1 - y0) * t + rng.uniform(-wild, wild)))
    return out + [(x1, y1)]


TOP = 21


def leaps(rng, b, base, low, high, near, far, power):
    """Arcs from one point of the edge to the next, no two alike, all the way round the strip."""
    x, spots = 0.0, []
    while x < b.w - near * 0.6:
        spots.append(x)
        x += rng.uniform(near, far)
    for k, x0 in enumerate(spots):
        x1 = spots[k + 1] if k + 1 < len(spots) else b.w + spots[0]
        up = rng.uniform(low, high) * min(1.0, (x1 - x0) / near * 0.7)
        n = max(3, int((x1 - x0) / 2.2))
        pts = [(x0, base)]
        for i in range(1, n):
            t = i / n
            pts.append((x0 + (x1 - x0) * t + rng.uniform(-1.0, 1.0), base - up * (4 * t * (1 - t)) ** 0.6 - rng.uniform(-1.4, 1.4)))
        b.line(pts + [(x1, base)], power)


def current(f):
    """It runs tight along the grating and leaps off it in arcs of every size; tongues lick up out of them, drips under it."""
    rng = random.Random(1100 + f)
    b = Bolt(32, 28)
    leaps(rng, b, TOP - 1, 0.5, 2.5, 3, 7, 0.95)
    leaps(rng, b, TOP - 1, 5, 12, 9, 16, 1.0)
    for _ in range(2):                                        # tongues
        x = rng.uniform(0, 32)
        b.line(jag(rng, x, TOP - 3, x + rng.uniform(-7, 7), TOP - rng.uniform(13, 20), 2.6, 1.6), 0.8)
    for _ in range(2):                                        # and under it
        x = rng.uniform(0, 32)
        b.line(jag(rng, x, TOP + 1, x + rng.uniform(-3, 3), TOP + rng.uniform(3, 6), 2.0, 1.0), 0.7)
    a = b.art(seed=f)
    for x in range(32):                                       # the grating itself, white hot
        a.set(x, TOP, WHITE if noise(x // 2, f, 3) > 0.30 else AETHER[3])
        if noise(x // 3, f, 5) > 0.35:
            a.set(x, TOP + 1, AETHER[2])
    return a


def creep(f):
    rng = random.Random(300 + f)
    b = Bolt(32, 9)
    leaps(rng, b, 5, 0.6, 3.4, 4, 10, 0.85)
    x = rng.uniform(4, 28)
    b.line(jag(rng, x, 4, x + rng.uniform(-3, 3), 0.5, 2.0, 0.8), 0.5)
    a = b.art(seed=f)
    for x in range(32):
        if noise(x // 2, f, 9) > 0.45:
            a.set(x, 5, AETHER[3])
            a.set(x, 6, AETHER[2])
    return a


def spark(f):
    rng = random.Random(500 + f)
    b = Bolt(17, 17, wrap=False)
    for k in range(5):
        an = (k + rng.random()) / 5 * math.tau
        r = rng.uniform(4.0, 7.6)
        b.line(jag(rng, 8.5, 8.5, 8.5 + math.cos(an) * r, 8.5 + math.sin(an) * r, 2.0, 1.1), 0.7)
    a = b.art(seed=f)
    for y in range(17):
        for x in range(17):
            d = math.hypot(x + 0.5 - 8.5, y + 0.5 - 8.5)
            if d < 3.4:
                a.set(x, y, WHITE if d < 2.4 else AETHER[3])
    return a


def clap(f):
    rng = random.Random(700 + f)
    b = Bolt(40, 40, wrap=False)
    reach = (9, 15, 19, 18, 15)[f]
    for k in range(9):
        an = (k + rng.random() * 0.8) / 9 * math.tau
        r = reach * rng.uniform(0.6, 1.0)
        r0 = (0, 0, 4, 8, 11)[f]
        if r > r0 + 2:
            b.line(jag(rng, 20 + math.cos(an) * r0, 20 + math.sin(an) * r0, 20 + math.cos(an) * r, 20 + math.sin(an) * r, 3.0, 1.8), (1.0, 1.0, 0.9, 0.7, 0.5)[f])
    a = b.art(seed=f)
    core = (6.5, 7.5, 5.0, 0, 0)[f]
    for y in range(40):
        for x in range(40):
            d = math.hypot(x + 0.5 - 20, y + 0.5 - 20)
            if d < core:
                a.set(x, y, WHITE if d < core - 1.6 else AETHER[3])
    return a


def arcs(f):
    """Round a body 10 x 21 in the middle of it."""
    rng = random.Random(900 + f)
    b = Bolt(24, 32, wrap=False)
    for k in range(3):
        y0, y1 = 5 + k * 8 + rng.uniform(-2, 2), 9 + k * 8 + rng.uniform(-3, 4)
        left, right = 12 - rng.uniform(5, 9), 12 + rng.uniform(5, 9)
        if (k + f) % 2:
            left, right = right, left
        b.line(jag(rng, left, y0, right, y1, 2.4, 2.0), 1.0)
    for _ in range(2):
        an, y = rng.uniform(0, math.tau), rng.uniform(8, 26)
        b.line(jag(rng, 12 + math.cos(an) * 5, y, 12 + math.cos(an) * 11, y + math.sin(an) * 6, 2.4, 1.4), 0.6)
    return b.art(seed=f)


BONES = (                                                     # a player's frame (20 x 28), facing right as vanilla draws them
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "......aaaaaa........",
    ".....awwwwwwa.......",
    ".....wwwwwwww.......",
    ".....wwwwwwww.......",
    ".....wwwkkwkk.......",
    ".....awwkkwkk.......",
    "......wwwwkww.......",
    "......akwkwka.......",
    ".......wwwwa........",
    ".........w..........",
    "....ww.aaawaa.ww....",
    "....w..w..w..w.w....",
    "....w..awwwwwa.w....",
    "....w..w..w..w.w....",
    "....a...awwwa..a....",
    "....w.....w....w....",
    "....w..awwwwwa.w....",
    ".......ww...ww......",
    ".......w.....w......",
    ".......w.....w......",
    ".......a.....a......",
    ".......w.....w......",
    ".......wwa...wwa....")


def bones():
    a = Art(20, 28)
    for y, row in enumerate(BONES):
        for x, ch in enumerate(row):
            if ch != ".":
                a.set(x, y, {"w": WHITE, "a": AETHER[3], "k": AETHER[0]}[ch])
    return a


def icon():
    """A bolt through a body gone rigid, on violet."""
    a = Art(16, 16)
    for y in range(16):
        for x in range(16):
            edge = x in (0, 15) or y in (0, 15)
            if edge and (x in (0, 15)) and (y in (0, 15)):
                continue
            a.set(x, y, AETHER[0] if edge else AETHER[1] if x + y < 18 else AETHER[0])
    for y, row in enumerate(("....www...", "....www...", ".....a....", ".w.wwwww.w", "..wwwwwww.", "....www...", "....www...", "....w.w...", "...w...w..", "..w.....w.")):
        for x, ch in enumerate(row):
            if ch != ".":
                a.set(x + 3, y + 3, AETHER[2] if ch == "w" else AETHER[2])
    for x, y in ((10, 1), (9, 2), (9, 3), (8, 4), (8, 5), (7, 6), (6, 7), (7, 7), (8, 7), (9, 7), (9, 8), (8, 9), (8, 10), (7, 11), (7, 12), (6, 13), (6, 14)):
        a.set(x, y, WHITE)
        a.set(x + 1, y, GILT[8])
    return a


def strip(arts):
    im = Image.new("RGBA", (arts[0].w, (arts[0].h + 1) * len(arts)))
    for k, a in enumerate(arts):
        im.paste(a.image(), (0, k * (a.h + 1)))
    return im


SHEETS = {"Projectiles/CatwalkShock": lambda: [current(f) for f in range(8)], "Projectiles/CatwalkShock_Creep": lambda: [creep(f) for f in range(4)], "Projectiles/CatwalkShock_Spark": lambda: [spark(f) for f in range(4)],
          "Projectiles/CatwalkShock_Burst": lambda: [clap(f) for f in range(5)], "Electrocuted_Arcs": lambda: [arcs(f) for f in range(6)], "Electrocuted_Bones": lambda: [bones()], "Electrocuted": lambda: [icon()]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    q = ap.parse_args()
    if q.preview:
        im = Image.new("RGBA", (330, 240), (24, 40, 34, 255))
        x = 4
        for name, fn in SHEETS.items():
            cells = fn()
            for k, a in enumerate(cells):
                im.alpha_composite(a.image(), (x, 4 + k * (a.h + 1)))
                if name.endswith(("Shock", "Creep")):
                    im.alpha_composite(a.image(), (x + 32, 4 + k * (a.h + 1)))
            x += cells[0].w + 5 + (32 if name.endswith(("Shock", "Creep")) else 0)
        im.resize((im.width * 5, im.height * 5), Image.NEAREST).convert("RGB").save(q.preview)
        sys.exit()
    for name, fn in SHEETS.items():
        cells = fn()
        export(strip(cells) if len(cells) > 1 else cells[0].image(), "Content/DisposalFacility/Boss/" + name + ".png")
