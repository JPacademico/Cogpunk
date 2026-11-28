"""Generator for Coghaven's falling cherry blossom leaf/petal strip (0.6.0 visual quality update, D4).
Run from the repo root:

    python -P art/coghaven/make_cherry_leaf_art.py

Outputs Content/Coghaven/Visuals/CherryLeaf.png (16x128 at 2x = 8 vertical frames of 16x16 game px,
8x8 art px per frame): a notched sakura petal/leaf fluttering, banking, and tumbling smoothly
without SpriteBatch bitmap rotation (zero mixels, cogpunk.gpl palette only).
"""
import os
from PIL import Image

ROOT = os.getcwd()
OUT_DIR = os.path.join(ROOT, "Content", "Coghaven", "Visuals")

# Exact RGB tuples from art/palettes/cogpunk.gpl
OUTLINE = (84, 20, 28)       # Crimson 1 #54141c
DEEP = (168, 44, 42)         # Crimson 3 #a82c2a
MID = (206, 74, 56)          # Crimson 4 #ce4a38
SOFT = (236, 122, 88)        # Crimson 5 #ec7a58
PALE = (229, 191, 190)       # Fungimancer 45 #e5bfbe (pale sakura blossom pink)
CREAM = (250, 246, 230)      # Ivory 5 #faf6e6

# 8-frame 8x8 1x sakura leaf/petal tumble cycle:
# '.' = transparent, 'o' = dark crimson outline, 'd' = deep shade, 'm' = mid rose, 'p' = pale sakura, 'c' = cream highlight
FRAMES = [
    # 0: flat broad petal tilted left (notched sakura tip at top-left)
    [
        "..oo.oo.",
        ".oppoppo",
        ".ocpppmo",
        "..oppmmo",
        "..ommdo.",
        "...odoo.",
        "....oo..",
        "........",
    ],
    # 1: banking slightly right
    [
        "...oooo.",
        "..oppppo",
        "..ocppmo",
        "..opmmdo",
        "...omdo.",
        "...odoo.",
        "........",
        "........",
    ],
    # 2: edge-on swoop (thin crescent curve)
    [
        "....oo..",
        "...oppo.",
        "..ocpmo.",
        "..opmdo.",
        "...omdo.",
        "....oo..",
        "........",
        "........",
    ],
    # 3: banked right, underside catching sky bounce
    [
        "..oooo..",
        ".oppmmo.",
        ".opmmdo.",
        "..omddo.",
        "..oddo..",
        "...oo...",
        "........",
        "........",
    ],
    # 4: broad petal tilted right (notched tip at top-right)
    [
        ".oo.oo..",
        "oppoppo.",
        "ompppco.",
        "ommppo..",
        ".odmmo..",
        "..oodo..",
        "..oo....",
        "........",
    ],
    # 5: curling flat horizontal cup
    [
        "........",
        ".oooooo.",
        "ocppppmo",
        "oppmmmdo",
        ".oooooo.",
        "........",
        "........",
        "........",
    ],
    # 6: edge-on swoop left
    [
        "..oo....",
        ".oppo...",
        ".ompco..",
        ".odmpo..",
        ".odmo...",
        "..oo....",
        "........",
        "........",
    ],
    # 7: opening back toward broad left tilt
    [
        "..oooo..",
        ".ocpppo.",
        ".opppmo.",
        "..opmdo.",
        "...omdo.",
        "...oo...",
        "........",
        "........",
    ],
]

MAP = {
    "o": OUTLINE,
    "d": DEEP,
    "m": MID,
    "s": SOFT,
    "p": PALE,
    "c": CREAM,
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    im = Image.new("RGBA", (8, 8 * len(FRAMES)), (0, 0, 0, 0))
    px = im.load()
    for f, rows in enumerate(FRAMES):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in MAP:
                    c = MAP[ch]
                    px[x, f * 8 + y] = (c[0], c[1], c[2], 255)
    out = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    path = os.path.join(OUT_DIR, "CherryLeaf.png")
    out.save(path)
    print(f"wrote Content/Coghaven/Visuals/CherryLeaf.png ({out.width}x{out.height})")


if __name__ == "__main__":
    main()
