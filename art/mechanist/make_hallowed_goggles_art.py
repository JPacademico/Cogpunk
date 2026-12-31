"""Source for the Hallowed Goggles, the Mechanist's Hallowed head piece (D4), 0.101.0, 2026-12-31. Run from the repo root:

    python -P art/mechanist/make_hallowed_goggles_art.py [--preview FILE]

User, 2026-12-31: "add a hallowed bar armor for the mechanist class. inspect the other hallowed bar armors for the design as it should not diferentiate much from them." The four vanilla heads (Mask, Helmet, Headgear, Hood) are
one family: a crown of lemon gold with swept-back wings, lilac silver under it, a wine-red gem in front, no two with the same outline. This is the fifth: the same crown and gem over a silver skull cap, a pair of gold-rimmed
goggles across the eyes on a strap, a small cog where the strap turns over the ear. Its colours are the family's (the Hallow ramps in cogpunk.gpl); only the lenses are new, pale blue glass.
It is worn with vanilla's Hallowed Plate Mail and Greaves, so there is no body and no legs to draw. 20 frames of 40x56, the head's bob on the walk as in every head sheet (art/templates/armor_layout.json).

Outputs (Content/Mechanist/Armor/): HallowedGoggles_Head.png 40x1120, HallowedGoggles.png the item
"""
import argparse
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

G, S, R, D = (RAMP[k] for k in ("hallow_gold", "hallow_silver", "hallow_red", "denim"))
KEY = {"k": G[0], "g": G[1], "m": G[2], "y": G[3], "w": G[4], "a": S[0], "b": S[1], "c": S[2], "d": S[3], "e": S[4], "q": R[0], "r": R[1], "s": R[2], "t": D[2], "u": D[4], "v": D[5], "z": (255, 255, 255)}
BOB = json.load(open(os.path.join(HERE, "..", "templates", "armor_layout.json"), encoding="utf-8"))["head_bob"]

HEAD = (                                     # faces right; its first pixel lies at HEAD_AT in the 20 x 28 cell
    "......gg....",
    ".....gwg.gg.",
    "..abcgwygwk.",
    ".abdebkyywk.",
    "ggacdbgywysq",
    "gwwgbgywwyrq",
    ".gmywygggggq",
    "..kkgyzugzuk",
    "..gwkwvukvuk",
    "..kgkkmykmyk",
    "......kk.kk.",
)
HEAD_AT = (4, 3)

ITEM = (
    "......gg.....",
    ".....gwg..gg.",
    "..abcgwyggwk.",
    ".abdebkyyywk.",
    "ggacdbgywwysq",
    "gwwgbgywywyrq",
    ".gmywyggggggq",
    "..kkgyzuugzuk",
    "..gwkwvuukvuk",
    "..kgkkmyykmyk",
    "......kkk.kk.",
)


def draw(rows):
    im = Image.new("RGBA", (max(len(r) for r in rows), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in KEY:
                im.putpixel((x, y), tuple(KEY[ch]) + (255,))
    return im


def sheet():
    out = Image.new("RGBA", (20, 28 * 20), (0, 0, 0, 0))
    head = draw(HEAD)
    for f, dy in enumerate(BOB):
        out.alpha_composite(head, (HEAD_AT[0], f * 28 + HEAD_AT[1] + dy))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    export(sheet(), "Content/Mechanist/Armor/HallowedGoggles_Head.png")
    export(draw(ITEM), "Content/Mechanist/Armor/HallowedGoggles.png")
