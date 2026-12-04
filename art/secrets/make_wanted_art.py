"""The wanted poster, its research icon and the quest marker (D4), 0.16.0 (user: "it should look like a small wanted poster (no need
for detailed writing on it) nailed to the wall ... Add a small cogpunk stylized floaty exclamation mark above it for visual
queue (calamity mod uses sometimes for npcs who are sellling new things, for reference)"). Run from the repo root:

    python -P art/secrets/make_wanted_art.py [--preview FILE]

The poster (16 x 16 art, a 2 x 2 tile): a sheet of yellowed paper (ivory) nailed at its two top corners (iron heads with their
shadow), lit from the top-left (lighter there, a shade down along its right and bottom edges, a soft horizontal fold), a
ragged bottom edge where it tore; on it, in brown ink (oak), a header bar notched like a word, a framed portrait of a bandit
(a wide-brimmed hat, a bandana over the face, shoulders) and a reward line of dashes. No lettering (asked). Its outline is
its own ramp (the darkest ivory, a step lighter on the lit sides).

The marker (10 x 17 art, 4 frames): a brass exclamation mark whose dot is a little cog, lit from the top-left (a highlight
down its left side, a shade down its right), gilt outline; frame 0 at rest, frames 1-3 a glint running down it (the C#
plays them every so often and bobs it a pixel).

Outputs: Content/Secrets/Wanted/WantedPosterTile.png (the 2 x 2 tile sheet, 18 px stride), Content/Secrets/Wanted/
WantedPosterIcon.png (the whole poster, the research node's icon), Content/Secrets/Wanted/QuestMarker.png.
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import Pix, export, sheet, preview  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Secrets/Wanted/"
IVORY, OAK, IRON, GILT, BRASS = RAMP["ivory"], RAMP["oak"], RAMP["iron"], RAMP["gilt"], RAMP["brass"]


def poster():
    p = Pix(16, 16)
    # the paper, lit from the top-left: a light corner, the body, a shade down the right and along the bottom
    for y in range(1, 16):
        for x in range(2, 14):
            i = 4
            if x + y <= 6:
                i = 5
            if x == 13 or y == 15:
                i = 3
            p.put(x, y, IVORY, i)
    for x in (9, 13):
        p.clear(x, 15)                                       # the ragged bottom edge where it tore
    p.clear(12, 15)
    for x in range(3, 13):
        if x not in (6, 10):
            p.shift(x, 12, -1)                               # a soft fold across it
    # the header: a bar notched like a word
    for y in (3, 4):
        for x in range(3, 13):
            if x not in (5, 8, 11) or y == 4 and x == 8:
                p.put(x, y, OAK, 2)
    # the portrait: a frame of ink, a bandit inside (hat, bandana over the face, shoulders)
    for x in range(4, 12):
        p.put(x, 6, OAK, 2)
        p.put(x, 11, OAK, 2)
    for y in range(6, 12):
        p.put(4, y, OAK, 2)
        p.put(11, y, OAK, 2)
    face = ("..##..",
            "######",
            ".#..#.",
            ".####.",
            "######")
    for dy, row in enumerate(face):
        for dx, ch in enumerate(row):
            if ch == "#":
                p.put(5 + dx, 7 + dy, OAK, 1)
            else:
                p.put(5 + dx, 7 + dy, IVORY, 3)
    # the reward line
    for x in (4, 5, 7, 8, 9, 11):
        p.put(x, 13, OAK, 2)
    p.shift(11, 14, -1)                                     # a stain or two of age
    p.shift(3, 9, -1)
    p.outline()
    # nails at the top corners: a head and its shadow, after the outline
    for (x, y) in ((3, 2), (12, 2)):
        p.put(x, y, IRON, 4, lock=True)
        p.put(x + 1, y + 1, IRON, 1, lock=True)
    return p


def tile_sheet(img):
    """The 16 x 16 poster cut into its four tiles on vanilla's 18 px stride (9 px at 1x, a 1 px gap)."""
    out = Image.new("RGBA", (17, 17), (0, 0, 0, 0))
    for ty in range(2):
        for tx in range(2):
            out.alpha_composite(img.crop((tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8)), (tx * 9, ty * 9))
    return out


BAR = ("...####...",
       "..######..",
       "..######..",
       "..######..",
       "...####...",
       "...####...",
       "....##....",
       "....##....")
COG_TOP, COG_C = 9, (4.5, 13.0)                              # the cog dot: its first row and its centre (art px)
MARK_W, MARK_H = 10, 17
GLINT = {1: ((3, 1), (4, 2)), 2: ((4, 4), (4, 5)), 3: ((2, 11), (3, 12))}


def cog_cells():
    """The dot: a little six-toothed cog (teeth where cos(6a) is high), its axle a dark hole (filled: a see-through hole read
    as an eye at this size)."""
    import math
    cells = {}
    for y in range(COG_TOP, MARK_H):
        for x in range(MARK_W):
            dx, dy = x + 0.5 - COG_C[0], y + 0.5 - COG_C[1]
            r, a = math.hypot(dx, dy), math.atan2(dy, dx)
            outer = 3.95 if math.cos(6 * a + 0.3) > 0.35 else 3.0
            if r <= outer:
                cells[(x, y)] = "hole" if r < 1.15 else "cog"
    return cells


def marker(frame):
    p = Pix(MARK_W, MARK_H)
    for y, row in enumerate(BAR):
        filled = [x for x, ch in enumerate(row) if ch == "#"]
        left, right = min(filled), max(filled)
        for x in filled:
            i = 8 if x == left or (x == left + 1 and right - left > 2) else 5 if x == right else 7
            p.put(x, y, GILT, i)
    for (x, y), kind in cog_cells().items():
        if kind == "hole":
            p.put(x, y, BRASS, 1, lock=True)
            continue
        lit = (x + 0.5 - COG_C[0]) + (y + 0.5 - COG_C[1])        # towards the top-left: negative
        p.put(x, y, BRASS, 4 if lit < -1.5 else 2 if lit > 1.5 else 3)
    p.outline()
    for (x, y) in GLINT.get(frame, ()):
        if p.get(x, y):
            p.put(x, y, GILT, 9, lock=True)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    poster_img = poster().image()
    export(tile_sheet(poster_img), OUT + "WantedPosterTile.png")
    export(poster_img, OUT + "WantedPosterIcon.png")
    frames = [marker(k).image() for k in range(4)]
    export(sheet(frames), OUT + "QuestMarker.png")
    if a.preview:
        preview([poster_img] + frames, a.preview, scale=8)


if __name__ == "__main__":
    main()
