"""The Auto-Drinker (D4), 0.70.0 (user: "add a new accessory that can be found on dungeon chests called "auto-drinker" that makes so the player
automaticaly drinks health potions"). Run from the repo root:

    python -P art/dungeon/make_auto_drinker_art.py [--preview FILE]

The item, 22 x 18 art px, lit from the top-left: a round flask of healing potion (glass over the crimson) in a brass foot and cap, a wind-up cog on
the cap that drives it, and a copper straw bent over to a brass mouthpiece with a drop leaving it. Output: Content/Dungeon/Items/AutoDrinker.png
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Dungeon/Items/AutoDrinker.png"
W, H = 19, 18
CO, CR, G, ST, STM = RAMP["copper"], RAMP["crimson"], RAMP["gilt"], RAMP["steel"], RAMP["steam"]
KEY = {".": None, "A": G[0], "B": G[1], "C": G[3], "D": G[5], "E": G[7], "F": G[8], "o": G[0], "q": CO[2], "r": CO[3], "s": CO[4],
       "1": CR[1], "2": CR[2], "3": CR[3], "4": CR[4], "5": CR[5]}
COG = (0, 2, ("..FE..",
              ".EDDC.",
              "FDAACC",
              "EDAACB",
              ".CCCB.",
              "..CB.."))
STRAW = (7, 0, (".oooooooooo..",
                "ossrrrrrrqqo.",
                "orqqqqqqqrqqo",
                "orqooooooorqo",
                ".........orqo",
                ".........orqo"))
CAP = (5, 4, ("AEFEEDCA",
              "ACEDDCBA",
              ".ADCCBA."))
MOUTH = (15, 6, ("AEFDCA",
                 "ACDCBA",
                 ".AAAA."))
DROP = (17, 10, ("4.", "53", "32"))
FOOT = (4, 16, (".AEFEDDCCA",
                ".ABCCCBBBA"))
FLASK, R = (8.9, 11.6), 5.5


def stamp(px, art):
    ox, oy, rows = art
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if KEY[ch] is not None:
                px[(ox + x, oy + y)] = KEY[ch]


def flask(px):
    """The glass ball: its wall, the air over the potion, the potion lit from the top-left with the light it gathers low on the far side."""
    cx, cy = FLASK
    for y in range(H):
        for x in range(W + 4):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            if d > R:
                continue
            lit = (-dx * 0.62 - dy * 0.78) / R                 # 1 at the top-left, -1 at the bottom-right
            air = y < 9
            if d > R - 1.0:
                px[(x, y)] = (ST[6] if lit > 0.5 else ST[3]) if air else CR[1]
            elif air:
                px[(x, y)] = STM[3] if lit > 0.6 else STM[1] if lit > 0.2 else ST[6]
            elif y == 9:
                px[(x, y)] = CR[5] if dx < 1.5 else CR[4]      # the potion's surface
            else:
                far = lit < -0.45 and d > R - 2.2
                px[(x, y)] = CR[4] if far or lit > 0.32 else CR[3] if lit > -0.2 else CR[2]
    for q, c in (((6, 10), STM[3]), ((6, 11), STM[3]), ((7, 10), CR[5]), ((6, 12), CR[5])):       # the glint on the glass
        px[q] = c


def draw():
    px = {}
    flask(px)
    stamp(px, FOOT)
    stamp(px, COG)
    ox, oy, rows = COG
    for y, row in enumerate(rows):                             # its dark line, on the open side
        for x, ch in enumerate(row):
            if ch != ".":
                for q in ((ox + x - 1, oy + y), (ox + x, oy + y - 1), (ox + x, oy + y + 1)):
                    px.setdefault(q, G[0])
    stamp(px, STRAW)
    stamp(px, CAP)
    stamp(px, MOUTH)
    stamp(px, DROP)
    xs, ys = [x for x, _ in px], [y for _, y in px]
    im = Image.new("RGBA", (max(xs) - min(xs) + 1, max(ys) - min(ys) + 1), (0, 0, 0, 0))
    for (x, y), c in px.items():
        im.putpixel((x - min(xs), y - min(ys)), tuple(c) + (255,))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    im = draw()
    if a.preview:
        z = 20
        out = Image.new("RGB", (48 * z, 22 * z), (70, 74, 92))
        for k, bg in enumerate(((70, 74, 92), (150, 178, 208))):
            t = Image.new("RGBA", (24, 22), bg + (255,))
            t.alpha_composite(im, (1, 2))
            out.paste(t.resize((24 * z, 22 * z), Image.NEAREST).convert("RGB"), (24 * k * z, 0))
        out.save(a.preview)
        print("preview", a.preview, im.size)
    export(im, OUT)


if __name__ == "__main__":
    main()
