"""The omen of the Curse of the Fell Omen come true (0.92.0): one cut of fell fire over whoever the glaives struck. Run from the repo root:

    python -P art/bosses/jadey/make_fell_omen_art.py [--preview FILE]

Content/Bosses/Jadey/Weapons/FellOmenCut.png   6 frames under each other (48 x 48 art px, 1 px apart), drawn "/" and bowed to the lower right: a glint at one end, the cut at its full length, its fire swelling from the
middle, breaking up from there, and two embers at the tips. The game flips it, so there are four of it. 1x, exported 2x.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "../../disposalfacility"))
from rig import RAMP  # noqa: E402
from make_facility_blocks_art import export  # noqa: E402
from make_facility_props_art import Art  # noqa: E402

FIRE, WHITE = RAMP["fellfire"], RAMP["steam"][3]
CELL, FRAMES = 48, 6
LONG, BOW = 21.5, 4.0
# from .. to along the cut (-1 .. 1), how thick in the middle, how much of the middle is gone, how far the fire has blown off it
BEATS = ((-1.0, -0.35, 1.3, 0.0, 0.0), (-1.0, 1.0, 2.6, 0.0, 0.0), (-1.0, 1.0, 4.4, 0.0, 0.0), (-1.0, 1.0, 3.7, 0.24, 0.8), (-1.0, 1.0, 2.5, 0.56, 1.7), (-1.0, 1.0, 1.5, 0.80, 2.6))


def cut(f):
    a, rng = Art(CELL, CELL), random.Random(40 + f)
    start, end, thick, gone, blown = BEATS[f]
    rough = [rng.uniform(-1, 1) for _ in range(64)]
    c = CELL / 2
    for y in range(CELL):
        for x in range(CELL):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            t, n = (dx - dy) / math.sqrt(2) / LONG, (dx + dy) / math.sqrt(2)                       # along the "/" and across it (towards the lower right)
            if not start <= t <= end:
                continue
            n -= BOW * (1 - t * t) - BOW * 0.55
            wide = thick * max(0.0, 1 - ((t - (start + end) / 2) / ((end - start) / 2)) ** 2) ** 0.85
            wave = rough[int((t + 1) * 20) % 64]
            if gone and abs(t) < gone + 0.10 * wave:                                              # it breaks up from the middle
                continue
            up = wide * (0.62 + 0.30 * wave) + blown * max(0.0, wave)                              # fire on the outside, a clean edge inside
            down = wide * 0.42
            d = n / up if n > 0 else -n / max(0.4, down)
            if d > 1:
                continue
            hot = 1 - d
            k = 7 if hot > 0.62 else 6 if hot > 0.42 else 5 if hot > 0.26 else 4 if hot > 0.12 else 2
            k -= 1 if f == 3 else 2 if f == 4 else 3 if f == 5 else 0
            a.set(x, y, WHITE if hot > 0.80 and f in (0, 1, 2) and wide > 1.0 else FIRE[max(1, k)])
    for _ in range((3, 5, 8, 9, 7, 4)[f]):                                                         # sparks off the outside
        t = rng.uniform(-0.9, 0.9)
        far = rng.uniform(2.0, 5.5) + blown * 2.2 + BOW * (1 - t * t) - BOW * 0.55
        x, y = c + (t * LONG + far) / math.sqrt(2), c + (-t * LONG + far) / math.sqrt(2)
        if start <= t <= end:
            a.set(int(x), int(y), FIRE[(6, 6, 7, 5, 4, 3)[f]])
            if f in (2, 3) and rng.random() < 0.5:
                a.set(int(x) + 1, int(y) + 1, FIRE[3])
    return a


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    q = ap.parse_args()
    sheet = Image.new("RGBA", (CELL, (CELL + 1) * FRAMES))
    for f in range(FRAMES):
        sheet.paste(cut(f).image(), (0, f * (CELL + 1)))
    if q.preview:
        page = Image.new("RGBA", (CELL * FRAMES * 6, CELL * 6), (38, 40, 60, 255))
        for f in range(FRAMES):
            page.alpha_composite(sheet.crop((0, f * (CELL + 1), CELL, f * (CELL + 1) + CELL)).resize((CELL * 6, CELL * 6), Image.NEAREST), (f * CELL * 6, 0))
        page.convert("RGB").save(q.preview)
    else:
        export(sheet, "Content/Bosses/Jadey/Weapons/FellOmenCut.png")
