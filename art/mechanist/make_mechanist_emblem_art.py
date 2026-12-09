"""Source for the Mechanist Emblem (D4), 0.31.0 (user, 2026-12-09: "add the mechanist emblem to drop from the wall of flesh
(just like all other classes)"). Run from the repo root:

    python -P art/mechanist/make_mechanist_emblem_art.py [--preview FILE]

A class emblem the size of vanilla's (28x28 in game, 14x14 art), drawn for Cogpunk rather than copied: a round brass medallion
(its rim lit from the top-left, a dark groove inside it) round a verdigris face (the green of old brass, the steam engine's
colour), and on the face the Mechanist's mark, a four-toothed brass cog with a hole through its hub. Brass and Verdigris from
make_scrap_art.PAL, at most 16 colours (D4 rule 5).

Output: Content/Mechanist/Accessories/MechanistEmblem.png (28x28).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scrap"))
import make_scrap_art  # noqa: E402
from make_scrap_art import Canvas, export  # noqa: E402

make_scrap_art.PAL["V"] = (23, 52, 48)                 # verdigris' darkest step (art/bosses/trashtr0m/rig.py "verd")

OUT = "Content/Mechanist/Accessories/MechanistEmblem.png"
SIZE = 14
C = 7.0                                                # the centre (pixel-edge coordinates)
# the cog, hand-placed (6x6 at pixels 4..9, the medallion's centre): '#' brass, 'o' the hole through its hub
COG = (
    "..##..",
    ".####.",
    "##oo##",
    "##oo##",
    ".####.",
    "..##..",
)
COG_AT = 4


def emblem():
    c = Canvas(SIZE, SIZE)
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = x + 0.5 - C, y + 0.5 - C
            r = math.hypot(dx, dy)
            lit = -(dx + dy) / max(r, 1e-6)            # 1 facing the top-left light, -1 away
            ch = None
            if r > 6.95:
                continue
            if r > 6.2:
                ch = "D" if lit > 0.5 else "B"         # the outline, lighter on the lit side
            elif r > 5.3:
                ch = "G" if lit > 0.75 else "F" if lit > 0.2 else "E" if lit > -0.45 else "D"
            elif r > 4.6:
                ch = "C" if lit > -0.2 else "B"        # the groove inside the rim: its far side in shadow
            else:
                ch = face(x, y, dx, dy, lit)
            c.set(x, y, ch)
    return c


def face(x, y, dx, dy, lit):
    """The verdigris face and the brass cog on it (<see COG>): the cog lit from the top-left, its lower-right edge darkened,
    its shadow cast down and right on the face."""
    n = len(COG)
    cx, cy = x - COG_AT, y - COG_AT
    mark = COG[cy][cx] if 0 <= cx < n and 0 <= cy < n else "."
    if mark == "o":
        return "V"                                     # the hole through the hub
    if mark == "#":
        below = COG[cy + 1][cx] if cy + 1 < n else "."
        right = COG[cy][cx + 1] if cx + 1 < n else "."
        if x + y >= 14 and (below != "#" or right != "#"):
            return "D"                                 # the cog's lower-right edge
        return "G" if x + y <= 10 else "F" if x + y <= 13 else "E"
    above = COG[cy - 1][cx] if 0 < cy <= n and 0 <= cx < n else "."
    left = COG[cy][cx - 1] if 0 <= cy < n and 0 < cx <= n else "."
    if above == "#" or left == "#":
        return "V"                                     # the cog's shadow on the face
    return "u" if lit > 0.55 else "w" if lit > -0.4 else "v"


def preview(path):
    img = emblem().image()
    z = 16
    big = img.resize((SIZE * z, SIZE * z), Image.NEAREST)
    out = Image.new("RGBA", (SIZE * z * 2 + 30, SIZE * z + 20), (60, 60, 70, 255))
    out.alpha_composite(big, (10, 10))
    light = Image.new("RGBA", big.size, (196, 208, 224, 255))
    light.alpha_composite(big)
    out.alpha_composite(light, (SIZE * z + 20, 10))
    out.save(path)
    print("preview", path, "colours", len({px[:3] for px in img.get_flattened_data() if px[3]}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    if args.preview:
        preview(args.preview)
    else:
        export(emblem(), OUT)
