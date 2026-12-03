"""Source for Old Brass Town's locked strongbox and the Sheriff's Key (D4). Run from the repo root:

    python -P art/oldbrasstown/make_strongbox_art.py [--preview FILE]

The Brass Strongbox, redrawn 2026-12-02 (user: "redesign the brass sheriff chest as it is under quality. make it antique
designed and follow base terraria chest art quality"; the 2026-11-04 rasterized brass box is in
previous/make_strongbox_art_2026-11-04.py). Drawn by hand pixel by pixel at 16x17, as vanilla's chests are: an antique
sheriff's strongbox of dark oak planks bound in aged brass. A barrel-top lid (its slats lit from the top-left, two brass
straps riveted over it, a brass rim along its edge), the box under it in two planks with brass corner brackets, a brass
sheriff's star on its front, little brass feet, verdigris in the brackets' corners. Style 1 (locked) hangs an iron padlock
on the star's top point, the star's arms and legs showing round it; it never opens, so its three frames are the same.
Lid frames (vanilla animates a chest down the sheet's rows): 0 shut, 1 ajar (up 1, the dark inside shows), 2 open (up 2
and tilted back, a row shorter, coins glinting inside).

Layout (vanilla chests, ExampleMod 1.4.4 ExampleChest: 2 styles side by side, 3 lid frames stacked; each 2x2-tile frame
is 36x38 at 2x with 2 px between tiles, the bottom tiles 18 tall so the chest sinks 2 px into the floor). The highlight
(smart cursor) is each frame's outer ring in white. The Sheriff's Key is unchanged (2026-11-04).

Outputs:
    Content/OldBrassTown/Tiles/BrassStrongboxTile.png            72x114
    Content/OldBrassTown/Tiles/BrassStrongboxTile_Highlight.png  72x114
    Content/OldBrassTown/Items/BrassStrongbox.png                32x30: the item (the chest shut, unlocked; rows 2-16)
    Content/OldBrassTown/Items/SheriffsKey.png                   28x28
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP, WHITE, Xf, Poly, Capsule, Canvas, flat, face  # noqa: E402
from make_trashtr0m_art import export, to_image  # noqa: E402

I, B = RAMP["iron"], RAMP["brass"]
W1, H1 = 16, 17                      # one chest at 1x (2x2 tiles, the bottom row 1 px taller)
ITEM_TOP = 2                         # the item icon: the shut chest's rows 2..16

# Codes: a-f oak (0 darkest .. 5), 1-5 brass (its 0 is oak's 0 near enough: oak 0 serves both, so the sheet keeps to
# 16 colours), i-m iron (0..4), v-y verdigris (0..3), "." empty. Lit from the top-left:
# outlines are the ramps' darks (oak 1 on the lit side, oak 0 on the far side and under the lid's rim).
COLOURS = {k: RAMP["oak"][n] for n, k in enumerate("abcdef")}
COLOURS.update({str(n): B[n] for n in range(6)})
COLOURS.update({k: I[n] for n, k in enumerate("ijklm")})
COLOURS.update({k: RAMP["verd"][n] for n, k in enumerate("vwxy")})

# The shut chest (style 0). Rows 2-7 the lid: its top edge, the lit crest of its slats, the slats darkening down its
# curve, the brass straps (x3-4, x11-12) with a rivet each, the brass rim (row 7). Row 8 the shadow under the rim. Rows
# 9-15 the box: two planks (the seam at row 12), the corner brackets, the sheriff's star (x5-10, rows 9-14). Row 16 the
# feet, sunk into the floor.
SHUT = (
    "................",
    "................",
    "..a11aaaaaa11a..",
    ".be54eeeddd32ca.",
    "bdd43ddddcc32cba",
    "bcd52cdcccc41bba",
    "bcc32cbccbb21baa",
    "145444444333342a",
    "aaaaaaaaaaaaaaaa",
    "b443ded54ddd322a",
    "b5dbccc43ccccb3a",
    "b3ccc455432cbb2a",
    "abbbbb4432bbbbba",
    "b3dded3322dccc2a",
    "b4ccc32cc11cbb2a",
    "a43wbbbbbbbbw21a",
    ".21..........1a.",
)
# Style 1: an iron padlock, its shackle round the star's top point (rows 8-9), its body over the star's middle, its
# bottom rounded (row 14 two wide, the star's legs either side).
PADLOCK = ((6, 8, "l"), (7, 8, "m"), (8, 8, "l"), (9, 8, "k"), (6, 9, "l"), (9, 9, "j"),
           (6, 10, "m"), (7, 10, "m"), (8, 10, "l"), (9, 10, "k"),
           (6, 11, "m"), (7, 11, "l"), (8, 11, "l"), (9, 11, "j"),
           (6, 12, "l"), (7, 12, "i"), (8, 12, "k"), (9, 12, "j"),
           (6, 13, "k"), (7, 13, "i"), (8, 13, "j"), (9, 13, "i"),
           (7, 14, "j"), (8, 14, "i"))
LID_ROWS = (2, 8)                    # rows 2..7
INSIDE_TOP = "baaaaaaaaaaaaaaa"      # the dark inside under a raised lid (lit on the left wall)
INSIDE = "aaaaaaaaaaaaaaaa"
COINS = ((4, 7, "4"), (5, 7, "3"), (9, 7, "5"), (10, 7, "3"), (7, 8, "4"), (12, 8, "3"), (3, 8, "2"))


def grid(locked):
    g = [list(row) for row in SHUT]
    if locked:
        for (x, y, c) in PADLOCK:
            g[y][x] = c
    return g


def raised(g, lid):
    """The lid `lid` frames open: 1 up a row, 2 up two rows and a row shorter (tilted back); the inside shows under it
    and, open, the coins in it. The box (rows 9-16) stays put."""
    if lid == 0:
        return g
    out = [["."] * W1 for _ in range(H1)]
    rows = [list(r) for r in g[LID_ROWS[0]:LID_ROWS[1]]]
    if lid == 2:
        del rows[3]                                         # the lid's front, foreshortened
    top = LID_ROWS[0] - lid
    for k, r in enumerate(rows):
        out[top + k] = r
    for y in range(top + len(rows), 9):
        out[y] = list(INSIDE_TOP if y < 8 else INSIDE)
    if lid == 2:
        for (x, y, c) in COINS:
            out[y][x] = c
    for y in range(9, H1):
        out[y] = list(g[y])
    return out


def chest(locked, lid):
    """One frame at 1x (16x17): style 1 (locked) never opens, so all its frames are the shut one."""
    g = raised(grid(locked), 0 if locked else lid)
    img = Image.new("RGBA", (W1, H1), (0, 0, 0, 0))
    p = img.load()
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            if c != ".":
                p[x, y] = COLOURS[c] + (255,)
    return img


def outline_ring(img):
    """The highlight: the frame's outer ring (opaque pixels with an empty 4-neighbour) in white."""
    w, h = img.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px, po = img.load(), out.load()
    for y in range(h):
        for x in range(w):
            if px[x, y][3] == 0:
                continue
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ox, y + oy
                if not (0 <= nx < w and 0 <= ny < h) or px[nx, ny][3] == 0:
                    po[x, y] = WHITE + (255,)
                    break
    return out


def tile_frame(img):
    """A 16x17 chest at 1x cut into vanilla's 2x2 tile frame at 1x: tiles 8x8 / 8x9 with a 1 px gap (2 px at 2x)."""
    out = Image.new("RGBA", (18, 19), (0, 0, 0, 0))
    out.alpha_composite(img.crop((0, 0, 8, 8)), (0, 0))
    out.alpha_composite(img.crop((8, 0, 16, 8)), (9, 0))
    out.alpha_composite(img.crop((0, 8, 8, 17)), (0, 9))
    out.alpha_composite(img.crop((8, 8, 16, 17)), (9, 9))
    return out


def sheet():
    tiles = Image.new("RGBA", (36, 57), (0, 0, 0, 0))
    glow = Image.new("RGBA", (36, 57), (0, 0, 0, 0))
    for style, locked in ((0, False), (1, True)):
        for lid in range(3):
            img = chest(locked, lid)
            tiles.alpha_composite(tile_frame(img), (style * 18, lid * 19))
            glow.alpha_composite(tile_frame(outline_ring(img)), (style * 18, lid * 19))
    return tiles, glow


def key_icon():
    """14x14: a brass key, a sheriff's star for its bow, the bit at the bottom right (2026-11-04, unchanged)."""
    cv = Canvas()
    cv.part(Xf(), Capsule((5.6, 5.4), (11.0, 11.0), 1.0), "brass", flat(3), rust=0.0)
    for (x, y) in ((10, 11), (11, 10), (12, 11), (11, 12)):
        cv.put(x, y, B[2])                                    # the bit's teeth
    cv.put(9, 11, B[3])
    pts = []
    for k in range(10):
        a = math.radians(-90 + k * 36)
        r = 4.6 if k % 2 == 0 else 2.2
        pts.append((4.4 + math.cos(a) * r, 4.6 + math.sin(a) * r))
    bow = cv.part(Xf(), Poly(pts), "brass", face((-0.5, -0.6, 0.6), lo=3, hi=5, fixed=True), rust=0.0)
    cv.put(4, 4, B[1])                                        # the hole through the star
    cv.put(3, 3, WHITE)
    del bow
    for k in range(5):                                        # the shank's lit edge
        cv.put(6 + k, 5 + k, B[4])
    return to_image(cv.px, 0, 0, 14, 14)


def export_all():
    tiles, glow = sheet()
    export(tiles, "Content/OldBrassTown/Tiles/BrassStrongboxTile.png")
    export(glow, "Content/OldBrassTown/Tiles/BrassStrongboxTile_Highlight.png")
    export(chest(False, 0).crop((0, ITEM_TOP, W1, H1)), "Content/OldBrassTown/Items/BrassStrongbox.png")
    export(key_icon(), "Content/OldBrassTown/Items/SheriffsKey.png")


def preview(path):
    """Every frame at 8x over dark and light, each on a strip of floor; then the sheet as the game cuts it, at 4x."""
    frames = [chest(locked, lid) for locked in (False, True) for lid in range(3)]
    S, cw = 8, W1 + 6
    out = Image.new("RGBA", (cw * len(frames) * S, 2 * (H1 + 6) * S), (0, 0, 0, 255))
    for row, bg in enumerate(((36, 40, 48), (150, 180, 210))):
        panel = Image.new("RGBA", (cw * len(frames), H1 + 6), bg + (255,))
        for k, f in enumerate(frames):
            x = 3 + k * cw
            panel.paste((110, 92, 74, 255), (x - 2, H1 + 2, x + W1 + 2, H1 + 6))
            panel.alpha_composite(f, (x, 3))
        out.paste(panel.resize((panel.width * S, panel.height * S), Image.NEAREST), (0, row * (H1 + 6) * S))
    out.save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
