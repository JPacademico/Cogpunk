"""The Irradiated Scales (D4), 0.78.0. Run from the repo root:

    python -P art/artifacts/irradiated_scales/make_irradiated_scales_art.py [--preview FILE] [--no-export]

User, 2026-12-26: "salamancer drop should be a new artifact accessory called "Irradiated Scales" that gives her back scales (way smaller to accomodate for
player model, ensure cool look) that slowly light up while in combat". Her plates (art/disposalfacility/make_salamancer_art.py) are leaves of horn with five
points and a vein to each; these are the same leaves, five of them down a player's spine, drawn by hand at the size they are seen: the biggest between the
shoulders, one at the nape, the last over the hips. Cold, they are her hide's slate with a pale edge and a thread of green in each vein. Lit, they burn as hers do.

Outputs (Content/DisposalFacility/Items/):
    IrradiatedScales.png         the item: three of them on a scrap of her hide, the middle one still warm
    IrradiatedScales_Back.png    the back equip vanilla asks for: nothing on it (IrradiatedScalesLayer draws them: they stand out further than a player's frame)
    IrradiatedScales_Worn.png    6 columns (all five cold; then each of them lit, the nearest to the hips first) x 3 rows (at rest; every other one a step lower,
                                 walking; raised and spread: in the air, and while they burn), cells of CELL_W x CELL_H art px, facing right
    IrradiatedScalesBuff.png     the buff's icon
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/DisposalFacility/Items/"
HIDE, FELL, IVORY = (RAMP[k] for k in ("jadestone", "fellfire", "ivory"))
CELL_W, CELL_H = 26, 32                                        # art px; a player's frame (20 x 28) starts at FRAME in it
FRAME = (6, 4)

# --- the leaves, by hand, pointing back (to the left); h: the lit edge, m d s: from light to dark, k: the far edge, g: a vein, G: its root ---------------------
KEY_COLD = {"h": HIDE[4], "m": HIDE[3], "d": HIDE[2], "s": HIDE[1], "k": HIDE[0], "g": FELL[2], "G": FELL[3]}
KEY_LIT = {"h": FELL[6], "m": FELL[5], "d": FELL[4], "s": FELL[3], "k": FELL[2], "g": IVORY[5], "G": FELL[7]}
MAPS = {
    "nape": ("h....",
             "hh...",
             ".hmhG",
             "..mgs",
             "...k."),
    "upper": ("h.......",
              "hh......",
              ".hmh..h.",
              ".hmmh.mh",
              "..hmgdmG",
              "hhmmdggs",
              ".kdmggds",
              "...sdsk."),
    "middle": ("h.......",
               "hhh..h..",
               ".hmmhmh.",
               "..hmgdmG",
               "hhmmggGs",
               ".kddmgds",
               "...ksk.."),
    "lower": ("....h.",
              "h..hmG",
              "hhmmgd",
              ".hmggG",
              "hmddsk",
              ".k.k.."),
    "hip": ("..h.",
            "hhmG",
            ".mgd",
            "h.sk"),
}
# (leaf, its top left corner in a player's frame), from the hips to the nape
SCALES = (("hip", 3, 20), ("lower", 1, 16), ("middle", -1, 11), ("upper", -1, 5), ("nape", 2, 2))
ORDER = (0, 4, 1, 2, 3)                                        # the big ones over the small ones
# how far each is moved, (x, y): at rest, the tips a step lower as they walk, raised and spread
POSES = (((0, 0),) * 5, ((0, 0), (0, 1), (0, 0), (0, 1), (0, 0)), ((-1, 1), (-1, 0), (-1, 0), (-1, -1), (-1, -1)))


def leaf(name, x, y, lit):
    key = KEY_LIT if lit else KEY_COLD
    return {(x + i, y + j): key[ch] for j, row in enumerate(MAPS[name]) for i, ch in enumerate(row) if ch in key}


def worn(pose, which):
    """The cell for a pose: `which` None: all of them cold; else that one, lit, less what those over it cover."""
    im = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    owner, shapes = {}, {}
    for k in ORDER:
        name, x, y = SCALES[k]
        dx, dy = POSES[pose][k]
        shapes[k] = leaf(name, x + dx + FRAME[0], y + dy + FRAME[1], which is not None)
        for q in shapes[k]:
            owner[q] = k
    for (x, y), k in owner.items():
        if which is None or k == which:
            under = any(ORDER.index(owner.get(p, k)) > ORDER.index(k) for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))      # the shadow of the one over it
            c = (HIDE[0] if which is None else FELL[1]) if under else shapes[k][(x, y)]
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def sheet():
    n = len(SCALES) + 1
    im = Image.new("RGBA", (n * (CELL_W + 1), 3 * (CELL_H + 1)), (0, 0, 0, 0))
    for pose in range(3):
        for k in range(n):
            im.paste(worn(pose, None if k == 0 else k - 1), (k * (CELL_W + 1), pose * (CELL_H + 1)))
    return im


def stamp(im, cells):
    for (x, y), c in cells.items():
        if 0 <= x < im.width and 0 <= y < im.height:
            im.putpixel((x, y), tuple(c) + (255,))


# the item's leaves, points up: one that burns between two that are cold (the right one is the left one seen the other way)
BIG = ("......h......",
       "......h......",
       ".....hmd.....",
       ".h...hgd...d.",
       ".hh.hmgmd.dd.",
       ".hmhhmgmdmdd.",
       "..hmmmgmmdd..",
       "h..hmgggmd..d",
       "hh.hmmgmmd.dd",
       ".hmgmmgmmgds.",
       "..hmgmgmgds..",
       "...hmgGgds...",
       "....mGGGs....",
       ".....GGG.....")
SIDE = ("h......",
        "hh.....",
        "hmh..h.",
        ".hmhhm.",
        ".hmgmmd",
        "h.hmgmd",
        "hhhmgmd",
        ".hmmggd",
        "..hmmgG",
        "...mdgG")


def rows_of(rows, x, y, lit, flip=False):
    key = KEY_LIT if lit else KEY_COLD
    return {(x + i, y + j): key[ch] for j, row in enumerate(rows) for i, ch in enumerate(row[::-1] if flip else row) if ch in key}


def item():
    """Three of them, points up, on a strip of the hide they grew out of; the middle one burns."""
    im = Image.new("RGBA", (19, 18), (0, 0, 0, 0))
    stamp(im, rows_of(SIDE, 0, 5, False))
    for (x, y), c in rows_of(SIDE, 12, 5, False, flip=True).items():      # its light still comes from the left
        back = {tuple(KEY_COLD[q]): q for q in KEY_COLD}[tuple(c)]
        stamp(im, {(x, y): KEY_COLD[{"h": "m", "m": "d", "d": "s"}.get(back, back)]})
    stamp(im, rows_of(BIG, 3, 0, True))
    hide = ("...hmhmmhmmmdmd....",
            "..hmmdmmmdmmmdmds..",
            "...sddsddsddsdsk...",
            "....kk.kkkk.kkk....")
    for j, row in enumerate(hide):
        for i, ch in enumerate(row):
            if ch != ".":
                im.putpixel((i, 14 + j), tuple(KEY_COLD[ch]) + (255,))
    for x, y, c in ((6, 14, FELL[4]), (9, 14, FELL[7]), (12, 14, FELL[4]), (8, 15, FELL[5]), (10, 15, FELL[4]), (9, 16, FELL[3])):
        im.putpixel((x, y), tuple(c) + (255,))
    return im


def buff():
    """The one leaf, burning, with a dark edge (Core/UI/BuffBackdrop draws the field under it)."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    cells = rows_of(BIG, 1, 1, True)
    for (x, y) in list(cells):
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            cells.setdefault(q, FELL[0])
    stamp(im, cells)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    parts = {"IrradiatedScales_Worn": sheet(), "IrradiatedScales": item(), "IrradiatedScalesBuff": buff()}
    if a.preview:
        w = parts["IrradiatedScales_Worn"]
        k = 6
        page = Image.new("RGBA", (w.width * k // 1 + 20, w.height * k + 17 * 8 + 40), (34, 40, 48, 255))
        page.alpha_composite(w.resize((w.width * k, w.height * k), Image.NEAREST), (10, 10))
        x = 10
        for n in ("IrradiatedScales", "IrradiatedScalesBuff"):
            p = parts[n].resize((parts[n].width * 8, parts[n].height * 8), Image.NEAREST)
            page.alpha_composite(p, (x, w.height * k + 24))
            x += p.width + 20
        page.save(a.preview)
    if not a.no_export:
        for n, im in parts.items():
            export(im, OUT + n + ".png")
        Image.new("RGBA", (40, 1120), (0, 0, 0, 0)).save(OUT + "IrradiatedScales_Back.png")


if __name__ == "__main__":
    main()
