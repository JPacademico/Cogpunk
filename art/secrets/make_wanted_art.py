"""The wanted poster, its research icon and the quest marker (D4), 0.16.0 (user: "it should look like a small wanted poster (no need
for detailed writing on it) nailed to the wall ... Add a small cogpunk stylized floaty exclamation mark above it for visual
queue (calamity mod uses sometimes for npcs who are sellling new things, for reference)"). Run from the repo root:

    python -P art/secrets/make_wanted_art.py [--preview FILE]

The poster (16 x 16 art, a 2 x 2 tile): a sheet of yellowed paper (ivory) nailed at its two top corners (iron heads with their
shadow), lit from the top-left (lighter there, a shade down along its right and bottom edges, a soft horizontal fold), a
ragged bottom edge where it tore; on it, in brown ink (oak), a header bar notched like a word, a framed portrait of a bandit
(a wide-brimmed hat, a bandana over the face, shoulders) and a reward line of dashes. No lettering (asked). Its outline is
its own ramp (the darkest ivory, a step lighter on the lit sides).

The marker (10 x 20 art, 4 frames; 0.18.0, the brass one before it in previous/): an oxidised copper exclamation mark, a
tapered bar over a round dot, crusted in verdigris with the copper rubbed bare on its top and lit edge, lit from the
top-left, its outline its own ramps; frame 0 at rest, frames 1-3 a glint running down the worn edge (the C# plays them every
so often and bobs it a pixel, drawn after the solid tiles so no block hides it).

Outputs: Content/Secrets/Wanted/WantedPosterTile.png (the 2 x 2 tile sheet, 18 px stride, one style a quest side by side: the
bandit, the Emperor Scorpion since 0.38.0), Content/Secrets/Wanted/WantedPosterIcon.png and WantedScorpionIcon.png (the whole
posters, the research records' icons), Content/Secrets/Wanted/QuestMarker.png.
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


# The portraits, one a quest (0.38.0, the Wanted pattern: WantedQuest.Style is the poster's style, its column in the tile sheet):
# the bandit (a wide-brimmed hat, a bandana over the face, shoulders) and the Emperor Scorpion (side on: a claw raised in front, the
# tail arching over its back, the sting over its head). '#' is ink, '.' the paper.
BANDIT = ("..##..",
          "######",
          ".#..#.",
          ".####.",
          "######")
SCORPION = ("....##",            # side on, facing left: the sting at the top, the tail arching down behind, a claw in front, the
            "#....#",            # body and its legs
            "##..#.",
            ".####.",
            "#.#.#.")
WHITE_FANG = (".####.",
              "##.###",
              "#..##.",
              "..###.",
              ".####.")
DEAD_MAN_WALKING = (".####.",
                    "##.###",
                    "#.##.#",
                    "..###.",
                    ".##.##")
PORTRAITS = (BANDIT, SCORPION, WHITE_FANG, DEAD_MAN_WALKING)


def poster(face=BANDIT):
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
    for dy, row in enumerate(face):
        for dx, ch in enumerate(row):
            if ch == "#":
                p.put(5 + dx, 7 + dy, OAK, 1)
            else:
                p.put(5 + dx, 7 + dy, IVORY, 3)
    # the reward line
    if face != WHITE_FANG:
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


def tile_sheet(imgs):
    """Each 16 x 16 poster cut into its four tiles on vanilla's 18 px stride (9 px at 1x, a 1 px gap), the styles side by side
    (WantedPosterTile.StyleWidth: 36 px in game, 18 at 1x)."""
    out = Image.new("RGBA", (18 * len(imgs) - 1, 17), (0, 0, 0, 0))
    for k, img in enumerate(imgs):
        for ty in range(2):
            for tx in range(2):
                out.alpha_composite(img.crop((tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8)), (k * 18 + tx * 9, ty * 9))
    return out


# The quest marker (0.18.0, user: "rework the design for the exclamation mark for the wanted posters. It is not good quality and
# it clips under blocks while floating. it should look like a exidated exclamation mark"; the brass one with a cog for its dot
# is in previous/make_wanted_art_2026-12-04.py): oxidised copper, 10 x 20 art.
BAR_W = (4, 6, 6, 6, 6, 6, 4, 4, 4, 4, 4, 2, 2)        # the bar's width a row: a rounded top, tapering in two steps
DOT_W = (4, 6, 6, 6, 4)                                # the dot: round
MARK_W, MARK_H = 10, 20
DOT_TOP = 15
VERD, COPPER = RAMP["verd"], RAMP["copper"]
GLINT = {1: ((3, 1), (3, 2)), 2: ((3, 5), (4, 6)), 3: ((4, 9), (4, 10))}   # a glint running down the worn, lit edge


def mark_cells():
    """(x, y) -> 'bar' or 'dot': both centred on the 10-pixel canvas."""
    cells = {}
    for y, w in enumerate(BAR_W):
        for x in range(5 - w // 2, 5 + w // 2):
            cells[(x, y)] = "bar"
    for k, w in enumerate(DOT_W):
        for x in range(5 - w // 2, 5 + w // 2):
            cells[(x, DOT_TOP + k)] = "dot"
    return cells


def marker(frame):
    """Oxidised copper: verdigris crust over the metal, lit from the top-left (its lit side a step up the verdigris ramp, its
    far side a step down); bare copper where it is worn smooth (the bar's rounded top, a run of its lit edge, the dot's
    lit side, a step lighter at the very top-left); a darker run of patina down the shaded side; its outline its own ramps
    (the darkest step on the far side, the next on the lit side); frames 1-3 a glint running down the worn edge."""
    p = Pix(MARK_W, MARK_H)
    cells = mark_cells()
    for (x, y), kind in cells.items():
        row = [cx for (cx, cy) in cells if cy == y]
        left, right = min(row), max(row)
        if kind == "bar":
            if y <= 1 and x < right:
                p.put(x, y, COPPER, 4 if (x == left and y == 1) or (x == left + 1 and y == 0) else 3)   # the worn top
            elif x == left and 2 <= y <= 6:
                p.put(x, y, COPPER, 3 if y <= 4 else 2)       # the lit edge rubbed bare
            elif x == right and y >= 2:
                p.put(x, y, VERD, 1)                          # the shaded side
            elif x == right - 1 and 3 <= y <= 9 and right - left >= 4:
                p.put(x, y, VERD, 1 if y % 3 else 2)          # a run of darker patina
            else:
                p.put(x, y, VERD, 3 if x == left else 2)
        else:
            k = y - DOT_TOP
            if x <= left + 1 and k <= 2:
                p.put(x, y, COPPER, 4 if (x, k) == (left, 1) or (x, k) == (left + 1, 0) else 3)
            elif x == right or k == len(DOT_W) - 1:
                p.put(x, y, VERD, 1)
            else:
                p.put(x, y, VERD, 2 if x > left + 1 else 3)
    p.outline()
    for (x, y) in GLINT.get(frame, ()):
        if p.get(x, y):
            p.put(x, y, COPPER, 4, lock=True)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    posters = [poster(face).image() for face in PORTRAITS]
    poster_img = posters[0]
    export(tile_sheet(posters), OUT + "WantedPosterTile.png")
    export(poster_img, OUT + "WantedPosterIcon.png")
    export(posters[1], OUT + "WantedScorpionIcon.png")
    export(posters[2], OUT + "WantedWhiteFangIcon.png")
    export(posters[3], OUT + "WantedDeadManWalkingIcon.png")
    frames = [marker(k).image() for k in range(4)]
    export(sheet(frames), OUT + "QuestMarker.png")
    if a.preview:
        preview(posters + frames, a.preview, scale=8)


if __name__ == "__main__":
    main()
