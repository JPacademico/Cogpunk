"""Source for the Cogspring Crossbow (D4), 0.41.0. Run from the repo root:

    python -P art/mechanist/make_cogspring_crossbow_art.py [--preview FILE]

User, 2026-12-15: "add a new mechanist weapon called "cogspring crossbow" crafted with rusted cogs tarnished brass and chain. it
should shoot a high speed arrow (consumes arrow) and cost 12 steam per attack". No reference image: the design follows the
Cogspring family (the Cogspring Sword's brass and jade, the Cogspring Bow's cog cams) and the cogpunk-pixel-art skill:

A brass steam crossbow facing right, as every gun (D4 rule 8), 34x20 art (68x40 in game):
- a steel prod bent back like a drawn bow, its tips in two small brass cogs (the cams), the string from each cam to the nut;
- a brass tiller, its middle a wound steel spring between two brass rails (the "cogspring" that draws the string), a brass
  mount block at the front with a jade light, the family's green core;
- a bolt on the rail: an oak shaft, jade fletching, a steel head past the mount;
- a leather stock slanting down behind, a brass butt plate, a leather pistol grip and a brass trigger;
Lit from the top-left; each part outlined in its own darkest step, the brass's lit edges a step lighter (selective outline).
Cogpunk palette (westbots RAMP: gilt, hide, steel, ghost), at most 16 colours (D4 rule 5).

Output: Content/Mechanist/Weapons/CogspringCrossbow.png (68x40).
Constants the game uses (CogspringCrossbow.cs): the grip (HoldoutOffset) and the bolt's tip (MuzzleDistance), printed by
--measure.
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "oldbrasstown"))
from westbots import RAMP  # noqa: E402

OUT = "Content/Mechanist/Weapons/CogspringCrossbow.png"
W, H = 34, 20
G, HD, ST, GH = (RAMP[k] for k in ("gilt", "hide", "steel", "ghost"))

PAL = {
    # brass (gilt): outline, shadow, dark, mid, light, highlight
    "O": G[0], "b": G[1], "c": G[3], "d": G[5], "e": G[7], "f": G[8],
    # leather (hide): outline, dark, mid, light
    "h": HD[0], "i": HD[1], "j": HD[3], "k": HD[5],
    # steel: outline, dark, mid, light
    "s": ST[1], "t": ST[3], "u": ST[5], "v": ST[7],
    # jade light (ghost)
    "g": GH[3], "G": GH[5],
}

# the prod: one steel bow across the mount block, its middle forward, its tips bent back to the cams like a drawn bow:
# x = PROD_FRONT - PROD_BEND * (y - PROD_MID)^2, from the top tip to the bottom one
PROD_FRONT, PROD_BEND, PROD_MID = 28.0, 0.142, 9.5
PROD_ROWS = (2, 17)
CAMS = ((20, 2), (20, 17))         # the cogs' centres, on the tips
NUT = (15, 7)                      # where the string meets the rail
GRIP_X, GRIP_Y = 10, 15            # the hand on the grip (art px), for HoldoutOffset
BOLT_TIP = (33, 7)

# a 5 x 5 cog: four teeth on the sides, the axle in the middle; lit on its upper-left
COG = (".ObO.",
       "OefdO",
       "bfscb",
       "OdcbO",
       ".ObO.")


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = [["."] * w for _ in range(h)]

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < self.w and 0 <= y < self.h else "."

    def set(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = ch

    def image(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        px = img.load()
        for y in range(self.h):
            for x in range(self.w):
                ch = self.g[y][x]
                if ch != ".":
                    px[x, y] = PAL[ch] + (255,)
        return img


def line(c, x0, y0, x1, y1, ch, only_empty=False):
    """A pixel-perfect Bresenham line."""
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        if not only_empty or c.get(x0, y0) == ".":
            c.set(x0, y0, ch)
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def strings(c):
    # from each cam's inner side to the nut; the lower one runs on behind the tiller
    line(c, CAMS[0][0] - 1, CAMS[0][1] + 2, NUT[0], NUT[1], "v")
    line(c, CAMS[1][0] - 1, CAMS[1][1] - 2, NUT[0] + 1, 13, "u")

def prod_x(y):
    return int(round(PROD_FRONT - PROD_BEND * (y - PROD_MID) ** 2))


def prod(c):
    """The bow as a band two pixels thick, drawn row to row so its flat ends stay joined: the side facing the light (up and
    back) lit, a step darker on the lower half, the far side its outline."""
    for y in range(PROD_ROWS[0], PROD_ROWS[1]):
        x0, x1 = prod_x(y), prod_x(y + 1)
        upper = y < PROD_MID
        line(c, x0, y, x1, y + 1, "v" if upper else "u")
        line(c, x0 + 1, y, x1 + 1, y + 1, "s")

def stock(c):
    """The stock slants down behind the tiller: a flat top, its underside dropping towards the butt plate."""
    for x in range(1, 9):
        top, bottom = 8, 12 + (8 - x) * 3 // 7
        for y in range(top, bottom + 1):
            if y == bottom:
                ch = "h"
            elif y == top:
                ch = "k"
            elif y == top + 1:
                ch = "j"
            else:
                ch = "i"
            c.set(x, y, ch)
        c.set(x, top - 1, "h")
    c.set(4, 9, "k")                   # a knot of lighter grain
    for y in range(8, 16):             # the butt plate: brass, lit on its upper part
        c.set(0, y, "e" if y == 8 else "d" if y < 11 else "c" if y < 14 else "b")
    c.set(0, 7, "O")
    c.set(0, 16, "O")

def tiller(c):
    # the brass rails, rows 8 and 12 outlines; rows 9-11 the body; the middle a wound spring
    for x in range(7, 25):
        c.set(x, 8, "b")
        c.set(x, 9, "e")
        c.set(x, 10, "d")
        c.set(x, 11, "c")
        c.set(x, 12, "O")
    for x in range(16, 23):            # the spring between the rails: a wire stroke every three columns
        for y in (9, 10, 11):
            on = (x - 16) % 3 == (y - 9)
            c.set(x, y, ({9: "v", 10: "u", 11: "t"}[y]) if on else "s")
    for y in (9, 10, 11):              # the spring's collars
        c.set(15, y, "c" if y < 11 else "b")
        c.set(23, y, "c" if y < 11 else "b")
    # a pressure dial on the rear panel: a steel face in a dark rim, its needle up and back
    for (dx, dy), ch in {(0, 0): "O", (1, 0): "u", (2, 0): "O", (0, 1): "v", (1, 1): "s", (2, 1): "u",
                         (0, 2): "O", (1, 2): "t", (2, 2): "O"}.items():
        c.set(10 + dx, 9 + dy, ch)
    c.set(13, 9, "f")                  # a rivet


def mount(c):
    # the brass block the prod passes through, rows 6-13, x 24-30
    for x in range(24, 31):
        for y in range(6, 14):
            if y == 6:
                ch = "b"
            elif y == 13:
                ch = "O"
            elif x in (24, 30):
                ch = "O" if x == 30 or y > 9 else "b"
            elif y == 7:
                ch = "e"
            elif y <= 9:
                ch = "d"
            elif y <= 11:
                ch = "c"
            else:
                ch = "b"
            c.set(x, y, ch)
    c.set(25, 7, "f")
    # the jade light, the family's green core, behind the bow
    c.set(25, 9, "G")
    c.set(26, 9, "g")
    c.set(25, 10, "g")
    c.set(26, 10, "g")


def cams(c):
    for cx, cy in CAMS:
        for dy, row in enumerate(COG):
            for dx, ch in enumerate(row):
                if ch != ".":
                    c.set(cx - 2 + dx, cy - 2 + dy, ch)


def bolt(c):
    for x in range(NUT[0], 31):
        c.set(x, 7, "k")
        if c.get(x, 8) in ("b", "e"):
            c.set(x, 8, "O")            # the groove's shadow under the shaft
    # the head past the mount
    c.set(31, 6, "s")
    c.set(31, 7, "u")
    c.set(31, 8, "s")
    c.set(32, 6, "t")
    c.set(32, 7, "v")
    c.set(32, 8, "t")
    c.set(33, 7, "v")
    # jade fletching rising off the rail
    c.set(NUT[0], 6, "g")
    c.set(NUT[0] + 1, 6, "G")
    c.set(NUT[0], 5, "g")
    c.set(NUT[0] - 1, 5, "g")


def grip(c):
    # the pistol grip under the tiller, slanting back; the trigger in front of it
    rows = {13: 9, 14: 9, 15: 8, 16: 8, 17: 7, 18: 7}
    for y, x0 in rows.items():
        last = y == 18
        c.set(x0, y, "h" if last else "k")
        c.set(x0 + 1, y, "h" if last else "j")
        c.set(x0 + 2, y, "h" if last else "i")
        c.set(x0 + 3, y, "h")
    c.set(13, 13, "d")
    c.set(13, 14, "c")
    c.set(14, 15, "b")


def crossbow():
    c = Canvas(W, H)
    strings(c)
    stock(c)
    tiller(c)
    grip(c)
    mount(c)
    prod(c)
    cams(c)
    bolt(c)
    return c


def export(img, rel):
    out = os.path.join(os.getcwd(), rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(out)
    print(f"wrote {rel} ({img.width * 2}x{img.height * 2})")


def preview(path):
    img = crossbow().image()
    z = 12
    big = img.resize((W * z, H * z), Image.NEAREST)
    out = Image.new("RGBA", (W * z * 2 + 30, H * z + 20), (40, 40, 52, 255))
    out.alpha_composite(big, (10, 10))
    light = Image.new("RGBA", big.size, (196, 208, 224, 255))
    light.alpha_composite(big)
    out.alpha_composite(light, (W * z + 20, 10))
    out.save(path)
    print("preview", path, "colours", len({px[:3] for px in img.getdata() if px[3]}))


def measure():
    """The grip and the bolt's tip in game px from the sprite's centre (vanilla holds a gun at its middle, x by HoldoutOffset)."""
    print("grip (game px from the sprite's left, top):", GRIP_X * 2, GRIP_Y * 2)
    print("bolt tip (game px):", BOLT_TIP[0] * 2 + 2, BOLT_TIP[1] * 2 + 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--measure", action="store_true")
    args = ap.parse_args()
    if args.measure:
        measure()
    elif args.preview:
        preview(args.preview)
    else:
        export(crossbow().image(), OUT)
