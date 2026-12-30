"""The Enchanted Cog's five weapons (D4), 0.83.0 (user: "add one weapon for each class for enchanted cog tier made with enchanted cog and a previous pre hardmode weapon").
Run from the repo root:

    python -P art/cogcultists/runecog/make_runecog_weapons_art.py [--preview FILE]

Each is the weapon it is made of, taken apart and put together again by the Cog Cult: indigo lacquer over the grips, gilt over the iron, ember runes let into both, and an
Enchanted Cog where the old one had its teeth (art/templates/gear2d.py; it spins in drawn pictures, never turned in the game).
    Runewrench          the Metal Wrench: a cog in its open jaws
    Runespring Bow      the Cogspring Bow: a cog for each cam, a string of ember
    Cogmancer           the Scrapmancer: a cog with an eye on the cover
    Runespring Whip     the Cogspring Whip: gilt links, a cog at the tip
    Runecog Launcher    the Cog-launcher (art/mechanist/make_cog_launcher_art.py, its own gun): a cog in the cup

Outputs, Content/CogCultists/Weapons/: <Name>.png and <Name>_Glow.png (its runes alone, drawn at full light) for each, Runewrench_Empty.png and _Glow (after the blow), RunecogLauncher_Held.png and _Glow (the eight pictures of a shot: art/mechanist/cog_gun.py),
RunespringWhipLash.png (grip, link, collar), RuneCog.png and RuneCogSmall.png with _Glow (a quarter turn each), and CogmancerGear.png with _Glow (opening, one tooth of its turn,
closing) and CogmancerPinion.png.
"""
import argparse
import math
import os
import sys
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "..", "..")
for _p in ("templates", "bosses/trashtr0m", "mechanist"):
    sys.path.insert(0, os.path.join(ART, _p))
from gear2d import Gear, picture  # noqa: E402
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
G, D, E, ST, IV, HI = (R[k] for k in ("gilt", "denim", "ember", "steel", "ivory", "hide"))
OUT = "Content/CogCultists/Weapons/"
QUARTER = math.pi / 2

CAM = Gear(8, 5.6, 4.0, 1.6, runes=4, rune=(0.7, 0.7), tooth=0.56, flat=1.0)                                               # 11 px
SMALL = Gear(8, 6.6, 4.9, 2.3, runes=4, rune=(0.72, 0.62), tooth=0.56, flat=1.0)                                         # 13 px
BIT = Gear(8, 7.6, 5.7, 2.9, runes=4, rune=(0.75, 0.55), tooth=0.56, flat=0.95)                                          # 15 px
MIDDLE = Gear(8, 9.5, 7.2, 4.0, hub=2.2, bore=1.1, spokes=4, runes=4, rune=(0.8, 0.55), spoke=0.75, tooth=0.54, flat=0.9)   # 19 px
LARGE = Gear(10, 13.3, 10.6, 6.8, hub=3.4, bore=1.7, spokes=5, runes=5, rune=(1.0, 0.5), spoke=0.95, tooth=0.52, flat=0.8)   # 27 px


class Art:
    """A small canvas: {(x, y): (colour, glows)}."""

    def __init__(self, w, h):
        self.w, self.h, self.px = w, h, {}

    def put(self, x, y, c, glow=False):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(x, y)] = (tuple(c[:3]), glow)

    def shape(self, fn, sub=4):
        """`fn(x, y)` -> (ramp, level 0..1) or None. The pixel goes to the ramp most of it has, at the middle level; returns what it filled."""
        got = {}
        for y in range(self.h):
            for x in range(self.w):
                votes = [fn(x + (i + 0.5) / sub, y + (j + 0.5) / sub) for j in range(sub) for i in range(sub)]
                hit = [v for v in votes if v]
                if len(hit) * 2 < len(votes):
                    continue
                name = Counter(v[0] for v in hit).most_common(1)[0][0]
                got[(x, y)] = (name, sorted(v[1] for v in hit if v[0] == name)[len([v for v in hit if v[0] == name]) // 2])
        for (x, y), (name, level) in got.items():
            ramp = R[name]
            self.put(x, y, ramp[max(1, min(len(ramp) - 1, int(round(1 + level * (len(ramp) - 2)))))])
        return set(got)

    def outline(self, cells, skip=()):
        """The edge of these cells: the darkest of the ramp they are in, a step up where the open side faces the light."""
        for (x, y) in cells:
            open_ = [(i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) not in self.px]
            if not open_ or (x, y) in skip:
                continue
            c = self.px[(x, y)][0]
            ramp = next((r for r in (G, D, ST, HI, IV) if c in r), G)
            self.put(x, y, ramp[1 if all(o in ((-1, 0), (0, -1)) for o in open_) else 0])

    def gear(self, gear, cx, cy, angle, ramp=G):
        size = max(self.w, self.h)
        for (x, y), (c, glow) in gear.frame(size, angle, ramp, E, centre=(cx, cy)).items():
            self.put(x, y, c, glow)

    def rows(self, rows, key, x0=0, y0=0):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in key:
                    c, glow = key[ch] if isinstance(key[ch][0], tuple) else (key[ch], False)
                    self.put(x0 + x, y0 + y, c, glow)

    def image(self, only_glow=False):
        im = Image.new("RGBA", (self.w, self.h))
        for (x, y), (c, glow) in self.px.items():
            if glow or not only_glow:
                im.putpixel((x, y), c + (255,))
        return im


def seg(x, y, ax, ay, bx, by):
    """Distance to a segment and how far along it (0..1)."""
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - ax - dx * t, y - ay - dy * t), t


def parent(rel):
    """The older weapon's own sprite at 1x: {(x, y): colour}."""
    im = Image.open(rel).convert("RGBA")
    im = im.resize((im.width // 2, im.height // 2), Image.NEAREST)
    return {(x, y): im.getpixel((x, y))[:3] for y in range(im.height) for x in range(im.width) if im.getpixel((x, y))[3]}


def recast(cells, table):
    """Its ramps changed: `table`: {ramp: (new ramp, where its darkest and its lightest go)}."""
    out = {}
    for q, c in cells.items():
        for old, (new, lo, hi) in table.items():
            ramp = R[old]
            if c in ramp:
                c = R[new][int(round(lo + (hi - lo) * ramp.index(c) / (len(ramp) - 1)))]
                break
        out[q] = c
    return out


# ---- the Runewrench ------------------------------------------------------------------------------------------------------------------------------------------------
WRENCH, HEAD_U = 38, 33.6
K = math.sqrt(0.5)


def wrench(cog=True):
    """`cog` False: its jaws empty, after the blow has driven it out. Its own space: u from the pommel up to the right, v across it (> 0: down and right, the shaded side)."""
    a = Art(WRENCH, WRENCH)
    ox, oy = 3.4, WRENCH - 3.4
    cx, cy = ox + K * HEAD_U, oy - K * HEAD_U
    uv = lambda x, y: (K * (x - ox) - K * (y - oy), K * (x - ox) + K * (y - oy))      # noqa: E731

    def body(x, y):
        u, v = uv(x, y)
        ring = math.hypot(u - 1.2, v)
        if ring < 2.9:
            return None if ring < 0.8 else ("gilt", 0.62 - v * 0.14)
        r, front = math.hypot(x - cx, y - cy), u - HEAD_U
        if 7.0 < r < 10.6 and front < 4.2:                                   # the open jaws, a crescent of the old wrench's iron round the cog
            lit = -((x - cx) * 0.62 + (y - cy) * 0.78) / r
            return "steel", 0.56 + 0.34 * lit - (0.22 if r < 8.0 else 0.0) + (0.10 if r > 9.6 and lit > 0 else 0.0)
        if 3.0 < u < 20.5:
            w = 1.85 + 0.03 * u
            for b, e in ((3.6, 5.2), (11.2, 12.8), (18.8, 20.5)):
                if b < u < e:
                    return ("gilt", 0.66 - v * 0.20) if abs(v) < w + 0.75 else None
            return ("denim", 0.52 - v * 0.24) if abs(v) < w else None
        if 20.0 < u < 27.5:
            w = 2.3 + (u - 20.0) * 0.72
            return ("steel", 0.60 - v * 0.10) if abs(v) < w and r > 7.0 else None
        return None
    cells = a.shape(body)
    a.outline(cells)
    if cog:
        a.gear(BIT, cx, cy, 0.10)
    for u in (7.4, 9.4, 14.8, 16.8):                                             # runes down the grip, and one in the neck
        x, y = int(ox + K * u), int(oy - K * u)
        a.put(x, y, E[2], True)
    for du, dv, hot in ((23.0, 0.0, 3), (24.2, 0.0, 3), (23.6, -1.2, 2), (23.6, 1.2, 2), (25.4, 0.0, 2)):
        a.put(int(ox + K * (du + dv)), int(oy - K * (du - dv)), E[hot], True)
    return a


# ---- the Runespring Bow --------------------------------------------------------------------------------------------------------------------------------------------
BOW_X, BOW_Y = 4, 2                                                             # where the old bow sits in the new, bigger picture


def bow():
    a = Art(19, 30)
    old = parent("Content/Scrap/Weapons/CogspringBow.png")
    cells = recast(old, {"hide": ("denim", 1, 5), "steel": ("ember", 0, 3)})
    for (x, y), c in cells.items():
        string = x == 1 and 5 < y < 21
        if x < 5 and (y < 5 or y > 20) or not string and c in E:
            continue                                                             # its own little cams go
        a.put(x + BOW_X, y + BOW_Y, E[3 if y % 4 == 0 else 2] if string else c, string)
    for y in (8, 21, 22):                                                         # the string goes on up to the new ones
        a.put(BOW_X + 1, y, E[2], True)
    for y, c in ((13, 6), (17, 5)):                                              # gold bands on the grip, a rune between them
        for x in range(10, 16):
            if (x, y) in a.px:
                a.put(x, y, G[c] if x < 14 else G[2])
    for x, y, k in ((13, 15, 3), (12, 15, 2), (14, 15, 2), (13, 14, 2), (13, 16, 2)):
        a.put(x, y, E[k], True)
    a.gear(CAM, 5.5, 5.5, 0.0)
    a.gear(CAM, 5.5, 24.5, QUARTER / 6)
    return a


# ---- the Cogmancer -------------------------------------------------------------------------------------------------------------------------------------------------
BOOK = (
    ".gggggggggggggg..",
    "gnGHooooooooHGg..",
    "gnHoPPPPPPPPoHgi.",
    "gnoPPPQQQQPPPogip",
    "gNoPPQQQQQQPPogip",
    "gNoPQQQQQQQQPogip",
    "gnoPQQQQQQQQPogip",
    "gnoPQQQQQQQQPogip",
    "gNoPQQQQQQQQPogip",
    "gNoPQQQQQQQQPogip",
    "gnoPQQQQQQQQPogip",
    "gnoPPQQQQQQPPogip",
    "gNoPPPQQQQPPPogip",
    "gNoOPPPPPPPPOogip",
    "gnHoOOOOOOOOoHgip",
    "gnGHooooooooHGgip",
    ".ggggggggggggggip",
    "..iIIIIIIeIIIIIIp",
    "...pppppPEpppppp.",
    "........ee.......",
)
BKEY = {"g": G[0], "n": D[0], "N": G[4], "G": G[7], "H": G[5], "o": G[2], "O": D[1], "P": D[2], "Q": D[3], "i": IV[3], "I": IV[4], "p": IV[1],
        "e": (E[2], True), "E": (E[3], True)}


def tome():
    a = Art(17, 20)
    a.rows(BOOK, BKEY)
    a.gear(Gear(8, 5.6, 4.1, 2.7, tooth=0.50, flat=1.0), 7.5, 8.5, QUARTER / 8)
    for x, y, c in ((7, 8, E[3]), (7, 7, E[2]), (7, 9, E[2]), (6, 8, E[2]), (8, 8, E[2]), (6, 7, E[0]), (8, 7, E[0]), (6, 9, E[0]), (8, 9, E[0])):
        a.put(x, y, c, True)                                                     # its eye
    return a


# ---- the Runespring Whip -------------------------------------------------------------------------------------------------------------------------------------------
def whip():
    a = Art(28, 25)
    cells = recast(parent("Content/Scrap/Weapons/CogspringWhip.png"), {"steel": ("gilt", 0, 6)})
    for (x, y), c in cells.items():
        if x > 15 and y < 10 and not (x < 18 and y > 6):
            continue                                                             # its old cog goes
        a.put(x, y + 4, c)
    for (x, y) in list(a.px):                                                    # indigo over the grip, between two gold bands
        along, across = x - (y - 4) + 13, x + (y - 4) - 20
        if y >= 16 and x <= 7 and -5 <= along <= 5 and abs(across) <= 3:
            band = along in (-5, -4, 0, 5)
            ramp, k = (G, 7 - across - 3) if band else (D, 3 - across)
            a.put(x, y, ramp[max(1, min(len(ramp) - 1, k))])
    for x, y in ((11, 9), (5, 14), (15, 12), (13, 18)):                           # runes along it
        if (x, y) in a.px:
            a.put(x, y, E[2], True)
    a.gear(SMALL, 20.5, 6.5, 0.0)
    return a


LINK = ("..gKHg..",                                                             # a link every four pixels, and no line across: a chain, not a striped tape
        "..gHGg..",
        "..gGkg..",
        "..gkgg..",
        "..gKHg..")
COLLAR = ("..gggg..",
          ".gKHGkg.",
          ".gHeegg.",
          ".gGeeng.",
          ".gkGnkg.",
          "..gggg..")
HANDLE = ("...gg...",
          "..gKHg..",
          ".gKHGkg.",
          "..nQPn..",
          "..nPen..",
          "..nQPn..",
          "..gHkg..",
          "..nQPn..",
          "..nPen..",
          "..nQPn..",
          "..gHkg..",
          "..nQPn..",
          ".gKHGkg.",
          "..gggg..")
LKEY = {"g": G[0], "k": G[2], "n": D[0], "G": G[4], "H": G[6], "K": G[8], "P": D[2], "Q": D[4], "e": (E[2], True)}


def lash():
    """Grip, link, collar: cells of 8 x 14 art px under each other, each hanging from its top (the lash runs down)."""
    a = Art(8, 14 * 3)
    a.rows(HANDLE, LKEY, 0, 0)
    a.rows(LINK, LKEY, 0, 14)
    a.rows(COLLAR, LKEY, 0, 28)
    return a


# ---- the Runecog Launcher ------------------------------------------------------------------------------------------------------------------------------------------
def launcher():
    """The Cog-launcher's mechanism (art/mechanist/cog_gun.py) in the cult's indigo enamel, an ember behind its gauge, rune cogs in its drum and claws."""
    import cog_gun

    def cog(angle):
        return {(x - 8, y - 8): c for (x, y), c in BIT.frame(16, angle, G, E, hi=8).items()}
    st = cog_gun.Style(7.0, cog, case=D[1:], trim=G, tank=D[:5], steel=RAMP["steel"][1:], grip=D[:4], dark=[RAMP["wolf"][0]], vent=RAMP["steam"], eye=E)
    return (st,) + cog_gun.images(st)


# ---- the great gear of the Cogmancer ---------------------------------------------------------------------------------------------------------------------------------
def mark(u, v, k):
    """Runes on its ring, eight in four shapes: strokes round (u) and across it (v), art px."""
    v -= 3.3
    k %= 4
    if k == 0:
        return abs(u) < 0.62 and abs(v) < 2.3 or abs(v + 1.6) < 0.62 and abs(u) < 2.0
    if k == 1:
        return abs(abs(u) - 1.5) < 0.60 and abs(v) < 2.2 or abs(v) < 0.60 and abs(u) < 1.5
    if k == 2:
        return abs(abs(u) - (v + 2.2) * 0.55) < 0.66 and abs(v) < 2.2
    return 1.1 < math.hypot(u, v) < 2.2 or math.hypot(u, v) < 0.62


GREAT, OPENING, TURNING, CLOSING = 71, 6, 12, 5


def great(k=1.0):
    return Gear(16, 34.6 * k, 30.2 * k, 23.6 * k, hub=8.4 * k, bore=3.4 * k, spokes=8, runes=8, spoke=1.35, tooth=0.54, flat=0.74, marks=mark if k > 0.8 else None, rune=(1.4, 0.4))


def great_frames():
    pitch, out = math.tau / 8, []
    for f in range(OPENING):                                                       # it grows out of its eye, spinning fast
        t = (f + 1) / (OPENING + 1)
        k = 1 - (1 - t) ** 2.2
        out.append(great(0.16 + 0.84 * k).frame(GREAT, -(1 - t) ** 2 * 2.6, G, E))
    for f in range(TURNING):
        out.append(great().frame(GREAT, pitch * f / TURNING, G, E))
    whole = out[OPENING]
    for f in range(CLOSING):                                                       # its ring comes apart from the outside in
        t = (f + 1) / (CLOSING + 1)
        gone = {}
        for (x, y), v in whole.items():
            r = math.hypot(x + 0.5 - GREAT / 2, y + 0.5 - GREAT / 2)
            a = math.atan2(y + 0.5 - GREAT / 2, x + 0.5 - GREAT / 2) % (math.tau / 16) / (math.tau / 16)
            if r / 34.6 + abs(a - 0.5) * 0.5 < 1.25 - t * 1.25:
                gone[(x, y)] = v
        out.append(gone)
    return out


def stack(frames, size, only_glow=False, columns=1):
    rows = (len(frames) + columns - 1) // columns
    im = Image.new("RGBA", (columns * (size + 1), rows * (size + 1)))
    for k, cells in enumerate(frames):
        im.paste(picture(cells, size, only_glow), (k % columns * (size + 1), k // columns * (size + 1)))
    return im


def both(im, name):
    export(im.image(), OUT + name + ".png")
    export(im.image(only_glow=True), OUT + name + "_Glow.png")


def parts():
    return {"Runewrench": wrench(), "RunespringBow": bow(), "Cogmancer": tome(), "RunespringWhip": whip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    items = parts()
    if a.preview:
        show = list(items.values()) + [lash()]
        w, h = sum(i.w + 3 for i in show) + 3, max(i.h for i in show) + 4
        page = Image.new("RGB", (w, h * 2))
        for row, bg in enumerate(((34, 38, 50), (150, 178, 205))):
            page.paste(bg, (0, row * h, w, row * h + h))
            x = 2
            for i in show:
                page.paste(i.image(), (x, row * h + 2), i.image())
                x += i.w + 3
        page.resize((w * 8, h * 16), Image.NEAREST).save(a.preview)
        return
    for name, art in items.items():
        both(art, name)
    st, sheet, lights, item, item_lights = launcher()
    for name, im in (("_Held", sheet), ("_Held_Glow", lights), ("", item), ("_Glow", item_lights)):
        export(im, OUT + "RunecogLauncher%s.png" % name)
    import cog_gun
    cog_gun.data(OUT + "RunecogLauncherData.cs", "Cogpunk.Content.CogCultists.Weapons", "RunecogLauncherData", "Runecog Launcher", "art/cogcultists/runecog/make_runecog_weapons_art.py", st, item)
    both(lash(), "RunespringWhipLash")
    both(wrench(cog=False), "Runewrench_Empty")
    for name, gear, size, n in (("RuneCog", MIDDLE, 19, 12), ("RuneCogSmall", SMALL, 13, 12), ("CogmancerPinion", LARGE, 27, 10)):
        turn = QUARTER if gear is not LARGE else math.tau / 5
        frames = [gear.frame(size, turn * k / n, G, E) for k in range(n)]
        export(stack(frames, size), OUT + name + ".png")
        export(stack(frames, size, True), OUT + name + "_Glow.png")
    mark = Art(16, 16)                                                             # the whip's tag, as a buff's picture
    mark.gear(BIT, 8.0, 8.0, 0.10)
    for x, y, c in ((7, 7, E[3]), (8, 7, E[2]), (7, 8, E[2]), (8, 8, E[2])):
        mark.put(x, y, c, True)
    export(mark.image(), OUT + "RunespringMark.png")
    frames = great_frames()
    export(stack(frames, GREAT, columns=6), OUT + "CogmancerGear.png")
    export(stack(frames, GREAT, True, columns=6), OUT + "CogmancerGear_Glow.png")


if __name__ == "__main__":
    main()
