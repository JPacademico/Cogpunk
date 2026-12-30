"""The Junkyard Chest, its key, and the Glowing Residue (D4), 0.96.0 (user: "at the botton of the tar pool should be the new junkyard biome chest that requires the hardmode key for it"; "make so enemies of the
facility area drop glowing residue a new material item"). Run from the repo root:

    python -P art/junkyard/make_junkyard_chest_art.py [--preview FILE]

Drawn pixel by pixel, as vanilla's chests are: a box pressed out of scrap, rust and steel plates, hazard paint along the lid's lip and a cog for a lock. Style 1, the locked one from the pool: its cog glows and the
tar still hangs off it. The three lid frames and the cells are vanilla's (ExampleMod 1.4.4 ExampleChest).

Outputs:
    Content/Junkyard/Tiles/JunkyardChestTile.png, _Highlight.png    72x114, two styles side by side, three lids under each other
    Content/Junkyard/Tiles/JunkyardChestTile_Glow.png               the same cells, the locked one's light alone
    Content/Junkyard/Items/JunkyardChest.png                        the item
    Content/Junkyard/Items/JunkyardKey.png, _Glow.png               the key, and the light in its cog
    Content/DisposalFacility/Items/GlowingResidue.png, _Glow.png    a cluster of dried sludge
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ("templates", "bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, "..", _p))
from pixkit import export, preview  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
ST, CU, GI, EM, TA, FE = R["steel"], R["copper"], R["gilt"], R["ember"], R["leather"], R["fel"]
KEY = {"K": ST[0], "D": ST[1], "d": ST[3], "s": ST[5], "S": ST[7], "W": ST[8], "r": CU[1], "R": CU[2], "q": CU[3], "Q": CU[4], "o": CU[0], "b": ST[1], "Y": GI[5], "y": GI[3], "w": GI[7], "t": TA[0], "T": TA[1],
       "e": (EM[2], True), "E": (EM[3], True), "x": EM[0], "1": FE[0], "2": FE[1], "3": (FE[3], True), "4": (FE[4], True), "5": (FE[6], True), "6": (FE[7], True)}
LID = ("...KKKKKKKKKK...",
       "..KqQQqSSsqQqK..",
       ".KqRRqKsSKqRRqK.",
       ".KRRrRKssKRRrRK.",
       ".KRrroKddKorrrK.",
       "KwbbYwbbYwbbYwbK",
       "KbYybbYybbYybbyK")
BOX = ("KKKKKKKKKKKKKKKK",
       "KsSsqQqKKqQqsSsK",
       "KdSKRqKYYKqRKsdK",
       "KdsKRKYggYKRKsdK",
       "KdsKRKYggYKRKddK",
       "KDdKrRKyyKRrKdDK",
       "KDDKorrKKrroKDDK",
       "KKKKKKKKKKKKKKKK",
       ".KyK........KyK.")
TAR = ((1, 9, "t"), (1, 10, "T"), (1, 11, "t"), (12, 8, "t"), (12, 9, "T"), (12, 10, "t"), (12, 11, "T"), (12, 12, "t"), (13, 8, "t"), (13, 9, "t"), (4, 8, "t"), (4, 9, "t"), (5, 7, "t"), (4, 7, "T"), (12, 7, "T"), (13, 7, "t"), (1, 8, "T"),
       (1, 7, "t"), (2, 7, "t"))


def paint(rows, w, h, x0=0, y0=0, im=None, only_glow=False):
    im = im or Image.new("RGBA", (w, h))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in KEY and 0 <= y0 + y < h:
                v = KEY[ch]
                c, glow = v if isinstance(v[0], tuple) else (v, False)
                if glow or not only_glow:
                    im.putpixel((x0 + x, y0 + y), c + (255,))
    return im


def chest(locked, lid, only_glow=False):
    """16 x 17: `lid` 0 shut, 1 ajar, 2 open and tilted back. A locked one never opens."""
    box = [row.replace("gg", ("eE" if k == 3 else "Ee") if locked else "dK" if k == 3 else "KD") for k, row in enumerate(BOX)]
    im = Image.new("RGBA", (16, 17))
    if locked or lid == 0:
        paint(LID, 16, 17, 0, 1, im, only_glow)
    elif lid == 1:
        paint(LID, 16, 17, 0, 0, im, only_glow)
        paint(("KKKDDyDDDDyDDKKK",), 16, 17, 0, 7, im, only_glow)
    else:
        paint([LID[k] for k in (0, 1, 3, 5, 6)], 16, 17, 0, 0, im, only_glow)
        paint((".KKKKKKKKKKKKKK.", "KKDDYDDwDDDYDDKK", "KDYwYDYwYDYYwYDK"), 16, 17, 0, 5, im, only_glow)
    paint(box, 16, 17, 0, 8, im, only_glow)
    if locked and not only_glow:
        for x, y, ch in TAR:
            im.putpixel((x, y), KEY[ch] + (255,))
    return im


def ring(im):
    """The highlight: the picture's outer ring in white."""
    out = Image.new("RGBA", im.size)
    for y in range(im.height):
        for x in range(im.width):
            if im.getpixel((x, y))[3] and any(not (0 <= x + i < im.width and 0 <= y + j < im.height) or im.getpixel((x + i, y + j))[3] == 0 for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), (255, 255, 255, 255))
    return out


def cell(im):
    """Its four tiles, 1 px (2 in the game) apart."""
    out = Image.new("RGBA", (17, 18))
    for tx in range(2):
        for ty, h in ((0, 8), (1, 9)):
            out.paste(im.crop((tx * 8, ty * 8, tx * 8 + 8, ty * 8 + h)), (tx * 9, ty * 9))
    return out


def sheet(make):
    out = Image.new("RGBA", (36, 57))
    for style in range(2):
        for lid in range(3):
            out.paste(cell(make(style == 1, lid)), (style * 18, lid * 19))
    return out


KEYROWS = ("...KKKKK...",
           ".KKqQYqqKK.",
           ".KqYKKKYqK.",
           "KKYKeEeKYKK",
           "KQYKEEEKYRK",
           "KKYKeEeKYKK",
           ".KRYKKKYrK.",
           ".KKRrYrrKK.",
           "...KKYKK...",
           "....KwK....",
           "....KYK....",
           "...KyYyK...",
           "....KYK....",
           "....KYKKK..",
           "....KYsSdK.",
           "....KyKKK..",
           "....KYsSK..",
           "....KyKK...",
           "....KKK....")
RESIDUE = ("......11.......",
           ".....1541......",
           ".....1651..1...",
           "..1.156431141..",
           ".141165431541..",
           ".154156431651..",
           ".1651564316431.",
           "116431543165431",
           "1254314431543211",
           "1235433443443321",
           ".12233233233221.",
           "..112222222211..",
           "....11111111....")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--preview")
    args = a.parse_args()
    tiles = sheet(chest)
    export(tiles, "Content/Junkyard/Tiles/JunkyardChestTile.png")
    export(sheet(lambda locked, lid: ring(chest(locked, lid))), "Content/Junkyard/Tiles/JunkyardChestTile_Highlight.png")
    export(sheet(lambda locked, lid: chest(locked, lid, True)), "Content/Junkyard/Tiles/JunkyardChestTile_Glow.png")
    item = chest(False, 0).crop((0, 1, 16, 17))
    export(item, "Content/Junkyard/Items/JunkyardChest.png")
    key = [paint(KEYROWS, 11, 19, only_glow=g) for g in (False, True)]
    export(key[0], "Content/Junkyard/Items/JunkyardKey.png")
    export(key[1], "Content/Junkyard/Items/JunkyardKey_Glow.png")
    lump = [paint(RESIDUE, 16, 13, only_glow=g) for g in (False, True)]
    export(lump[0], "Content/DisposalFacility/Items/GlowingResidue.png")
    export(lump[1], "Content/DisposalFacility/Items/GlowingResidue_Glow.png")
    if args.preview:
        preview([chest(False, 0), chest(False, 1), chest(False, 2), chest(True, 0), key[0], lump[0]], args.preview, scale=9)


if __name__ == "__main__":
    main()
