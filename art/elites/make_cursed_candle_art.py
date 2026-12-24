"""Cursed Candle (0.63.0, user: "add a new decoration to our mod called cursed candle that increases spawn chance of elites on a
area (like water candle). make so at least 2 spawn in the dungeon in diferent places").

A stub of black-violet wax (the palette's Plum and Amethyst ramps, lit from the top-left) dripping onto a small brass dish, a
sickly green flame on its wick (the Fel ramp: the elites' cursed fire). Drawn at 1x and exported 2x nearest-neighbour:

    Content/Elites/CursedCandleTile.png   the tile: 1 x 1, three flame frames stacked 18 px apart (16 x 16 each)
    Content/Elites/CursedCandle.png       the item (12 x 16 at 1x)
    Content/Elites/CursedCandleBuff.png   the buff icon (16 x 16 at 1x)

    python -P art/elites/make_cursed_candle_art.py
"""
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Content", "Elites")

C = {
    "k": (26, 14, 26),          # Plum 0: the outline, the wick
    "p": (44, 24, 42),          # Plum 1: the wax's shade
    "P": (66, 38, 62),          # Plum 2: the wax
    "a": (78, 22, 88),          # Amethyst 1: the wax's lit side
    "A": (128, 36, 140),        # Amethyst 2: the wax's highlight, its fresh drip
    "b": (90, 58, 23),          # Brass 1: the dish's shade
    "B": (138, 93, 34),         # Brass 2
    "y": (184, 138, 51),        # Brass 3: the dish's lit rim
    "f": (30, 120, 40),         # Fel 2: the flame's edge
    "F": (72, 204, 62),         # Fel 4
    "g": (140, 228, 88),        # Fel 5
    "W": (226, 252, 150),       # Fel 7: the flame's heart
}

# the tile (8 x 8 at 1x): the candle on its dish, the flame in three flickers
TILE_BODY = [
    "........",
    "........",
    "........",
    "...k....",
    "..kaPk..",
    "..kAPk..",
    "..kapk..",
    ".kyBBbk.",
]
FLAMES = [
    ["...f....", "..fgf...", "..gWg..."],
    ["....f...", "...gF...", "..fWg..."],
    ["..f.....", "..gF....", "..gWf..."],
]

# the item (12 x 16 at 1x): a taller look at the same candle
ITEM = [
    "............",
    ".....f......",
    "....fgf.....",
    "....gWg.....",
    "....fWF.....",
    ".....k......",
    "....kkk.....",
    "...kaPPk....",
    "...kAaPk....",
    "...kaPpk....",
    "...kAPpk....",
    "...kaPpk....",
    "..AkaPpk....",
    ".kkaPPppkk..",
    "kyyBBBBBbbk.",
    ".kkkkkkkkk..",
]

# the buff (16 x 16 at 1x): the candle and a tall cursed flame
BUFF = [
    "................",
    ".......f........",
    "......fgf.......",
    "......gWg.......",
    ".....fgWgf......",
    ".....gWWWg......",
    "......gWg.......",
    ".......k........",
    "......kak.......",
    ".....kaPPk......",
    ".....kAPpk......",
    ".....kaPpk......",
    "....AkaPpk......",
    "...kkaPPppkk....",
    "..kyyBBBBBbbk...",
    "...kkkkkkkkk....",
]


def image(rows):
    w, h = len(rows[0]), len(rows)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), C[ch] + (255,))
    return img


def tile_frame(k):
    rows = list(TILE_BODY)
    for j, line in enumerate(FLAMES[k]):
        rows[j] = line
    return image(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.new("RGBA", (18, 18 * len(FLAMES)), (0, 0, 0, 0))
    for k in range(len(FLAMES)):
        sheet.alpha_composite(tile_frame(k).resize((16, 16), Image.NEAREST), (0, k * 18))
    sheet.save(os.path.join(OUT, "CursedCandleTile.png"))
    image(ITEM).resize((24, 32), Image.NEAREST).save(os.path.join(OUT, "CursedCandle.png"))
    image(BUFF).resize((32, 32), Image.NEAREST).save(os.path.join(OUT, "CursedCandleBuff.png"))
    print("wrote CursedCandleTile.png (18 x 54), CursedCandle.png (24 x 32), CursedCandleBuff.png (32 x 32)")


if __name__ == "__main__":
    main()
