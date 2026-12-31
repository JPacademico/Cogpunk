"""Source for the Tesla coil (D4, 0.99.0). Run from the repo root:

    python -P art/helldatacenter/make_tesla_coil_art.py [--preview FILE]

User, 2026-12-30: "Improve the effects of the tesla coils towers from the data center area they should charge with time (10 seconds) and deal eletric damage to the closest target". The pylon of 0.98.0 was a lattice mast with a
ball on it (previous/make_center_machines_art_0_98_0.py, `pylon`); this is a real one, drawn so that its charge can be read from afar:
    a needle on a ribbed brass torus, a corona ring under it; a column wound with copper wire, five rings of glass round it (one lights every two seconds, from the foot up: five rings, ten seconds); three turns of thick tube
    for its primary; a housing with a dial, feet.
Outputs (2x nearest-neighbour):
    Content/HellDataCenter/Tiles/PowerPylonTile.png       3 x 9 tiles, dark (its class keeps its first name: worlds are saved by it)
    Content/HellDataCenter/Coils/TeslaCoil_Lights.png, _FedLights     (0.102.0, user, 2026-12-31: "the electric effect turns green (they should be blue on default now)") blue, and the green of one that has fed:
                                                          whole pictures side by side, 24 x 72 each and 1 px between them: rings 1 to 5 (the foot's first), the torus alive (4), the winding red-hot after it has struck
    Content/HellDataCenter/Coils/TeslaCoil.png            the item, _Glow: its lights
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from centerkit import Art, tiled, export, RAMP, NAGA, STEEL, GILT, EMBER, FELL, COPPER, IVORY, FEL, K, disc, edge, noise  # noqa: E402

W, H = 24, 72
RINGS = (50, 42, 34, 26, 18)                       # the top row of each ring of glass, from the foot up
RING_X = (5, 18)
# what its light is made of, dark to bright: electric blue, or (0.102.0) the fel green of one that has fed on somebody
BLUE = [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in ("121526", "1f2644", "24508d", "2e80a0", "4a88f4", "5caced", "43ddf8", "9ce6e8")]
GREEN = [tuple(c) for c in FELL]
LIGHT, WHITE = list(BLUE), [(220, 250, 242)]
WIRE = (17, 54)                                    # the winding's rows
OUT = "Content/HellDataCenter/"


def torus(a, y0, x0, x1, tall, ribs=3):
    """A ribbed ring lying flat, seen from the side: a rounded bar with folds across it, lit from the top left."""
    r = tall / 2
    for y in range(y0, y0 + tall):
        v = (y + 0.5 - y0) / tall
        dy = (v - 0.5) * 2
        inset = r - math.sqrt(max(0.0, r * r - (dy * r) ** 2))
        for x in range(x0, x1 + 1):
            if x + 0.5 < x0 + inset - 0.2 or x + 0.5 > x1 + 1 - inset + 0.2:
                continue
            u = (x + 0.5 - x0) / (x1 + 1 - x0)
            k = 7.6 - 7.4 * v - 2.0 * (u - 0.35)                                    # light above, dark below, a little darker to the right
            fold = (x - x0) % ribs
            k += 0.9 if fold == 0 else -1.0 if fold == ribs - 1 else 0
            if y == y0 + 1 and 0.12 < u < 0.46 and fold != ribs - 1:
                k = 9
            a.set(x, y, GILT[max(1, min(9, round(k)))])


def body():
    a = Art(W, H)
    # ---- the winding -------------------------------------------------------------------------------------------------------------------------------
    for y in range(WIRE[0], WIRE[1] + 1):
        for x in range(7, 17):
            u = (x - 7) / 9
            k = (1, 3, 4, 3, 3, 2, 2, 1, 1, 0)[x - 7]
            if y % 2:
                k = max(0, k - 1)
            a.set(x, y, COPPER[k])
        if y % 8 == 6:
            a.set(9, y, IVORY[4])                                                    # the wire catches the light
    # ---- the rings of glass -------------------------------------------------------------------------------------------------------------------------
    for top in RINGS:
        for x in range(RING_X[0], RING_X[1] + 1):
            u = (x - RING_X[0]) / (RING_X[1] - RING_X[0])
            a.set(x, top, GILT[8 if 0.12 < u < 0.42 else 6 if u < 0.6 else 4])
            a.set(x, top + 1, LIGHT[2 if x % 3 == 0 else 1])
            a.set(x, top + 2, GILT[4 if u < 0.4 else 2 if u < 0.75 else 1])
        a.set(7, top + 1, LIGHT[3])
    # ---- the housing ------------------------------------------------------------------------------------------------------------------------------------
    for y in range(55, 64):                                                           # what the primary is wound on
        for x in range(8 - (y - 55) // 3, 16 + (y - 55) // 3):
            a.set(x, y, STEEL[1])
    for y in range(63, 70):
        for x in range(1, 23):
            v = (y - 63) / 6
            a.set(x, y, NAGA[max(1, min(6, round(5.0 - 3.2 * v - 1.6 * (x / 23) + (0.6 if (x * 5 + y * 3) % 11 == 0 else 0))))])
    for x in range(1, 23):
        a.set(x, 63, GILT[8 if x < 9 else 6 if x < 16 else 4])
        a.set(x, 64, GILT[3 if x < 14 else 2])
    for x0 in (3, 17):                                                                # vents, embers behind them
        for y in (66, 68):
            for x in range(x0, x0 + 4):
                a.set(x, y, K)
            a.set(x0 + 1, y, EMBER[1])
            a.set(x0 + 2, y, EMBER[0])
    for x0, x1 in ((0, 6), (17, 23)):                                                 # its feet
        for x in range(x0, x1 + 1):
            a.set(x, 70, NAGA[5 if x < x0 + 3 else 3])
            a.set(x, 71, NAGA[2 if x < x0 + 4 else 1])
    for x in range(7, 17):
        a.set(x, 70, NAGA[1])
    for x in (2, 21):
        a.set(x, 70, GILT[7 if x == 2 else 5])
    # ---- the torus, its corona ring, the needle --------------------------------------------------------------------------------------------------------------
    for x in range(8, 16):
        for y in range(13, 17):
            a.set(x, y, STEEL[4 if x < 10 else 3 if x < 13 else 1])
    torus(a, 5, 0, 23, 8)
    for y, c in ((0, 8), (1, 7), (2, 6), (3, 6), (4, 5)):
        a.set(11, y, STEEL[c])
        if y > 1:
            a.set(12, y, STEEL[max(1, c - 3)])
    for x, y, c in ((10, 3, 7), (13, 3, 4), (10, 4, 6), (13, 4, 3)):
        a.set(x, y, GILT[c])
    edge(a)
    for top in RINGS:                                                                 # the outline runs over their ends: give the glass its rim back
        a.set(RING_X[0], top + 1, GILT[3]), a.set(RING_X[1], top + 1, GILT[1])
    turn(a, 14, 6, 17, 0)                                                             # what is thin goes on after the outline: the corona ring, three turns of tube for its primary, each wider than the last
    for n, (y, x0, x1) in enumerate(((55, 5, 18), (58, 3, 20), (61, 1, 22))):
        turn(a, y, x0, x1, n)
    for dy, row in enumerate(("..kkkk..", ".kyYYhk.", "kyWWWwhk", "kYWrWwgk", "kywWrwgk", ".khwwgk.", "..kkkk..")):          # the dial: a pale face, its needle at rest
        for dx, ch in enumerate(row):
            if ch != ".":
                a.set(8 + dx, 64 + dy, {"k": K, "y": GILT[6], "Y": GILT[8], "h": GILT[4], "g": GILT[2], "W": IVORY[5], "w": IVORY[4], "r": EMBER[1]}[ch])
    return a


def colour(fed):
    LIGHT[:] = GREEN if fed else BLUE
    WHITE[0] = tuple(FEL[7]) if fed else (220, 250, 242)


def glass():
    """The five rings as they are while they are dark: laid over the coil's own, so that one can tell its colour at any moment."""
    a = Art(W, H)
    for top in RINGS:
        for x in range(RING_X[0], RING_X[1] + 1):
            a.set(x, top + 1, LIGHT[3 if x in (7, 8) else 2 if x % 3 == 0 else 1], True)
    return a


def turn(a, y, x0, x1, n):
    """One turn of copper tube, seen from the side: light on it, its lower half dark, a shadow under it."""
    for x in range(x0, x1 + 1):
        u = (x - x0) / (x1 - x0)
        tip = x in (x0, x1)
        if not tip:
            a.set(x, y, COPPER[4 if u < 0.62 else 3])
            a.set(x, y + 2, K)
        a.set(x, y + 1, COPPER[2 if u < 0.5 else 1])
    a.set(x0 + 2 + n, y, IVORY[5]), a.set(x0 + 3 + n, y, IVORY[4])
    a.set(x0 - 1, y + 1, K), a.set(x1 + 1, y + 1, K)


def ring(k):
    """Ring k alight: glass full of it, brass with its shine."""
    a = Art(W, H)
    top = RINGS[k]
    for x in range(RING_X[0] + 1, RING_X[1]):
        a.set(x, top + 1, LIGHT[7 if 8 <= x <= 12 else 6 if 6 < x < 16 else 5], True)
    for x in range(8, 14):
        a.set(x, top, LIGHT[6 if 9 <= x <= 11 else 4], True)
        a.set(x, top + 2, LIGHT[4 if 9 <= x <= 12 else 3], True)
    for x in (9, 10):
        a.set(x, top + 1, WHITE[0] if x == 9 else LIGHT[7], True)
    for x in range(8, 15):                                                            # on the wire over and under it
        if (x + top) % 2:
            a.set(x, top - 1, LIGHT[2], True)
            a.set(x, top + 3, LIGHT[2], True)
    return a


def corona(f):
    """The torus full: its edge alight, sparks that run along its folds."""
    a = Art(W, H)
    base = body()
    for y in range(4, 13):
        for x in range(0, 24):
            if (x, y) not in base.px:
                continue
            rim = any((x + i, y + j) not in base.px for i, j in ((1, 0), (-1, 0), (0, -1)))
            if rim and noise(x + f * 7, y + f * 3, 31) < 0.72:
                a.set(x, y, LIGHT[7 if noise(x, y, 5 + f) > 0.6 else 5], True)
            elif (x + f * 2) % 9 == 0 and 6 <= y <= 10:
                a.set(x, y, LIGHT[6 if y < 9 else 4], True)
    for x, y, c in ((11, 0, 7), (11, 1, 7), (11, 2, 6), (12, 2, 5), (10, 3, 6), (11, 3, 7), (12, 3, 6)):
        a.set(x, y, LIGHT[c] if (x + y + f) % 3 or y == 0 else WHITE[0], True)
    return a


def hot():
    """The winding just after it has struck."""
    a = Art(W, H)
    for y in range(WIRE[0], WIRE[1] + 1):
        if any(top <= y <= top + 2 for top in RINGS):
            continue
        for x in range(8, 16):
            u = abs(x - 11) / 5
            a.set(x, y, EMBER[max(0, min(3, round(2.7 - 2.0 * u - (0.9 if y % 2 else 0))))], True)
    return a


def item():
    """A small one: the torus, the wire, two rings alight, the primary, the housing."""
    a = Art(16, 22)
    for y in range(7, 16):
        for x in range(5, 11):
            a.set(x, y, COPPER[max(0, (2, 4, 3, 3, 2, 1)[x - 5] - (y % 2))])
    for y in (8, 12):
        for x in range(4, 12):
            a.set(x, y, LIGHT[7 if 6 <= x <= 8 else 6 if 5 <= x <= 10 else 5], True)
            a.set(x, y + 1, GILT[4 if x < 8 else 2])
    for y in range(16, 20):
        for x in range(4, 12):
            a.set(x, y, STEEL[1])
    for y in (20, 21):
        for x in range(1, 15):
            a.set(x, y, GILT[7 if y == 20 and x < 8 else 5 if y == 20 else 2])
    for y in range(2, 7):
        v = (y - 2) / 4
        for x in range(0, 16):
            if (y in (2, 6)) and x in (0, 15):
                continue
            k = 7.4 - 6.0 * v - 1.6 * (x / 15 - 0.3) + (0.8 if x % 3 == 0 else -0.9 if x % 3 == 2 else 0)
            a.set(x, y, GILT[max(1, min(9, round(9 if y == 3 and 2 <= x <= 5 and x % 3 != 2 else k)))])
    a.set(7, 0, LIGHT[7], True), a.set(7, 1, LIGHT[6], True), a.set(8, 1, STEEL[4])
    edge(a)
    turn(a, 14, 3, 12, 0)
    turn(a, 17, 1, 14, 1)
    return a


def strip(frames, lit=False):
    sheet = Image.new("RGBA", (len(frames) * (W + 1) - 1, H))
    for k, a in enumerate(frames):
        sheet.paste(a.image(lit), (k * (W + 1), 0))
    return sheet


def lights():
    return [ring(k) for k in range(5)] + [corona(f) for f in range(4)] + [hot(), glass()]


def show(path, fed=False):
    colour(fed)
    """Dark, 1 to 5 rings, alive (4), struck; the item beside them; 5x on dark and on the hall's red."""
    base, lit = body().image(), [a.image() for a in lights()]
    states = [[]] + [lit[:n] for n in range(1, 6)] + [lit[:5] + [lit[5 + f]] for f in range(4)] + [[lit[9]]]
    cells = []
    for s in states:
        im = base.copy()
        for o in s:
            im.alpha_composite(o)
        cells.append(im)
    page = Image.new("RGB", ((len(cells) * 30 + 60) * 5, 2 * 78 * 5), (28, 20, 26))
    page.paste((72, 34, 30), (0, 78 * 5, page.width, page.height))
    for r in range(2):
        for n, im in enumerate(cells):
            big = im.resize((W * 5, H * 5), Image.NEAREST)
            page.paste(big, (15 + n * 150, 15 + r * 390), big)
        big = item().image().resize((16 * 5, 22 * 5), Image.NEAREST)
        page.paste(big, (15 + len(cells) * 150, 200 + r * 390), big)
    page.save(path)
    print("preview", path, page.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        show(a.preview)
        return
    export(tiled([[body()]], 3, 9), OUT + "Tiles/PowerPylonTile.png")
    export(strip(lights()), OUT + "Coils/TeslaCoil_Lights.png")
    colour(True)
    export(strip(lights()), OUT + "Coils/TeslaCoil_FedLights.png")
    colour(False)
    export(item().image(), OUT + "Coils/TeslaCoil.png")
    export(item().image(True), OUT + "Coils/TeslaCoil_Glow.png")


if __name__ == "__main__":
    main()
