"""Source for the Smoker Book (D4), 2026-11-19. Run from the repo root:

    python -P art/mechanist/make_smoker_book_art.py [--preview FILE]

User, 2026-11-19: "add a new mechanist weapon that can be found on hell chests called "smoker book" a weapon that shoots mid
range big area (10% smaller than player in high) quick smoke trail that pieces and does damage to everything onthe way,
costs 8 steam". The look is my call:
* The book: a soot-blackened iron-bound tome (the iron ramp), its spine on the left, brass corner caps and a brass clasp,
  a round pressure gauge set in the cover (a pale dial, the needle in the red), ivory page edges down its right side, and
  a little brass smokestack on its top edge, a curl of soot over it. Held like vanilla's spell tomes (useStyle Shoot).
* The smoke: four puffs of soot (iron greys into the steam's), each a cluster of round lobes shaded as one soft mass lit
  from the top-left, a darker underside (no half-transparent pixels: the game fades the whole puff as it ages).
  0.15.0 (user, 2026-12-03: "make the smoke bigger (almost player hight)"): a full puff stands 21 art px (42 game px,
  the player's height) in a 24 px cell, and each puff has a young, smaller form (about 15 art px) it is laid as, so it
  swells in two drawn steps instead of being scaled at runtime (it was drawn at x0.7-0.95: mixels, D4 rule 1).

Outputs (Content/Mechanist/Weapons/):
    SmokerBook.png          the item, 28x34 (14x17 at 1x)
    SmokerBookSmoke.png     8 puffs of 24x24 at 1x (48x48), 1 px apart (2 at 2x): 0-3 full, 4-7 the same puffs young
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "oldbrasstown"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from westbots import RAMP  # noqa: E402
from make_trashtr0m_art import export, to_image  # noqa: E402

OUT = "Content/Mechanist/Weapons/"
IR, G, IV, SM, K = (RAMP[k] for k in ("iron", "gilt", "ivory", "steam", "crimson"))
PUFF = 24                        # SmokerSmoke.PuffSize = 2x
PUFFS = 4
YOUNG_SCALE = 0.72               # a young puff's size against a full one's
FULL_SCALE = 1.31                # 21 art px tall: the 0.14 puffs (16 px) x 1.31

# The book by hand (14 x 17): o iron outline, 1-4 iron shades, g/G/H brass (gilt 3/6/8), p/P pages (ivory 3/5), d the dial,
# n the needle, s the soot curl
BOOK = (
    "........ss....",
    ".......s..s...",
    "........gG....",
    "........gH....",
    ".oooooooggoo..",
    "o1222222222Pp.",
    "o1GH33333HGPp.",
    "o1H3333333HPp.",
    "o13333gGg33Pp.",
    "o1333gdddg3Pp.",
    "o1333Gdnd33Pp.",
    "o1333gdddg3Pp.",
    "o13333ggg33Pp.",
    "o1333333333Pp.",
    "o1H333333gHPp.",
    "o1GHo2222oGPp.",
    ".oooooooooooo.",
)
BOOK_LEGEND = {"o": IR[0], "1": IR[1], "2": IR[2], "3": IR[1], "4": IR[3], "g": G[3], "G": G[6], "H": G[8], "p": IV[3],
               "P": IV[5], "d": IV[5], "n": K[4], "s": SM[1]}


def book():
    px = {}
    for y, row in enumerate(BOOK):
        for x, ch in enumerate(row):
            if ch != ".":
                px[(x, y)] = BOOK_LEGEND[ch]
    # the cover's leather grain: a lit stripe along the top, a few scuffs
    for (x, y) in ((3, 7), (4, 7), (8, 13), (4, 12)):
        if px.get((x, y)) == IR[1]:
            px[(x, y)] = IR[2]
    return to_image(px, 0, 0, 14, 17)


def puff(seed, scale=FULL_SCALE):
    """A soot puff: a billow of round lobes (a big one in the middle, five round it). Each lobe is lit as a ball from the
    top-left and the one nearest the viewer at a pixel shades it, so the puff reads as a cluster of billows; where two
    lobes meet at the same depth a crease falls one step darker, and the underside's edge sinks into shadow. Banded in
    five soot greys (iron into the steam's), no half-transparent pixels: the game fades the whole puff as it ages. The
    same seed gives the same puff at every scale (its young and full forms). Until 0.15.0 the puff was shaded as one
    bevelled mass, which went flat at the larger size."""
    rnd = random.Random(seed)
    cx0, cy0 = PUFF / 2.0, PUFF / 2.0 + 0.5
    lobes = [(cx0, cy0, 6.2 * scale, 0.0)]
    for k in range(5):
        a = k / 5.0 * math.tau + rnd.uniform(-0.4, 0.4)
        lobes.append((cx0 + math.cos(a) * rnd.uniform(4.0, 5.0) * scale, cy0 + math.sin(a) * rnd.uniform(3.4, 4.6) * scale,
                      rnd.uniform(3.2, 4.4) * scale, 0.6 * scale if math.sin(a) < 0.2 else -0.8 * scale))
    light = (-0.55, -0.62, 0.56)                                  # from the top-left, towards the viewer
    ramp = (IR[1], IR[2], IR[3], SM[0], SM[1])                     # soot greys, lighter than iron: smoke, not stone
    px, depth = {}, {}
    for y in range(PUFF):
        for x in range(PUFF):
            best = second = None
            for (cx, cy, r, front) in lobes:
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                d2 = dx * dx + dy * dy
                if d2 > r * r:
                    continue
                h = math.sqrt(r * r - d2)
                z = h + front                                     # how near the viewer the lobe's skin is here
                if best is None or z > best[0]:
                    second = best
                    best = (z, dx / r, dy / r, h / r)
                elif second is None or z > second[0]:
                    second = (z, dx / r, dy / r, h / r)
            if best is None:
                continue
            _, nx, ny, nz = best
            lit = nx * light[0] + ny * light[1] + nz * light[2]
            k = 4 if lit > 0.78 else 3 if lit > 0.48 else 2 if lit > 0.12 else 1 if lit > -0.25 else 0
            if second is not None and best[0] - second[0] < 0.9 and k > 1:
                k -= 1                                            # the crease between two billows
            px[(x, y)] = k
            depth[(x, y)] = best[0]
    out = {}
    for (x, y), k in px.items():
        if (x + 1, y) not in px or (x, y + 1) not in px:
            k = min(k, 1)                                         # the underside's edge
        out[(x, y)] = ramp[k]
    return to_image(out, 0, 0, PUFF, PUFF)


def smoke_sheet():
    out = Image.new("RGBA", (PUFF, 2 * PUFFS * (PUFF + 1) - 1), (0, 0, 0, 0))
    for k in range(PUFFS):
        out.alpha_composite(puff(1900 + k * 7), (0, k * (PUFF + 1)))
        out.alpha_composite(puff(1900 + k * 7, FULL_SCALE * YOUNG_SCALE), (0, (PUFFS + k) * (PUFF + 1)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    b, s = book(), smoke_sheet()
    export(b, OUT + "SmokerBook.png")
    export(s, OUT + "SmokerBookSmoke.png")
    if args.preview:
        sc = 8
        sheet = Image.new("RGBA", (14 * sc + PUFF * sc * PUFFS + 60, max(17, PUFF) * sc * 2 + 30), (20, 20, 24, 255))
        for row, bg in enumerate(((30, 30, 36), (196, 214, 232))):
            y0 = 10 + row * (PUFF * sc + 10)
            band = Image.new("RGBA", (sheet.width - 20, PUFF * sc), bg + (255,))
            band.alpha_composite(b.resize((14 * sc, 17 * sc), Image.NEAREST), (0, 0))
            for k in range(PUFFS):
                p = s.crop((0, k * (PUFF + 1), PUFF, k * (PUFF + 1) + PUFF))
                band.alpha_composite(p.resize((PUFF * sc, PUFF * sc), Image.NEAREST), (14 * sc + 10 + k * PUFF * sc, 0))
            sheet.alpha_composite(band, (10, y0))
        sheet.save(args.preview)
        print("preview", args.preview)


if __name__ == "__main__":
    main()
