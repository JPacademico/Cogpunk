"""The pieces of the Metal Cactus that fly when it blows up after Mechactus (D4), 0.29.0 (user: "make so the metal cactus explodes
after mechactus is defeated"). Run from the repo root (after art/secrets/make_metal_cactus_art.py):

    python -P art/secrets/make_metal_cactus_gores.py [--preview FILE]

Cut from the cactus's own tile sheet (Content/Secrets/MetalCactus/MetalCactusTile.png: 3 x 5 cells of 8 x 8 art px, a pixel
apart), so they are its exact metal: the crown (the rounded top segment), an arm (its upright and its elbow), a trunk segment,
and a shard (a corner of a segment). Where a piece was torn from the rest, its edge is closed with the iron ramp's darkest step
(a ramp outline, never black) and the pixel inside it a step down, so the break reads as a broken edge and not a clean cut.

Outputs: Content/Secrets/MetalCactus/Gores/MetalCactus_GoreCrown.png, _GoreArm.png, _GoreTrunk.png, _GoreShard.png
(tModLoader loads every texture in a Gores folder as a gore; MetalCactusDetonation throws them).
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import export, preview  # noqa: E402
from rig import RAMP  # noqa: E402

SHEET = "Content/Secrets/MetalCactus/MetalCactusTile.png"
OUT = "Content/Secrets/MetalCactus/Gores/"
IRON = RAMP["iron"]
CELL, STRIDE = 8, 9                      # art px


def art_sheet():
    big = Image.open(SHEET).convert("RGBA")
    return big.resize((big.width // 2, big.height // 2), Image.NEAREST)


def cell(sheet, column, row):
    x, y = column * STRIDE, row * STRIDE
    return sheet.crop((x, y, x + CELL, y + CELL))


def stack(*cells):
    out = Image.new("RGBA", (max(c.width for c in cells), sum(c.height for c in cells)), (0, 0, 0, 0))
    y = 0
    for c in cells:
        out.alpha_composite(c, (0, y))
        y += c.height
    return out


def close_breaks(img, sides):
    """The torn sides (any of "top", "bottom", "left", "right") get a ramp outline: the last opaque pixel of each line the iron's
    darkest step, the one inside it a step down from its own colour (here: the iron's second step)."""
    px = img.load()
    w, h = img.size
    lines = []
    if "top" in sides or "bottom" in sides:
        for x in range(w):
            ys = [y for y in range(h) if px[x, y][3]]
            if ys:
                if "top" in sides:
                    lines.append(((x, ys[0]), (x, ys[0] + 1)))
                if "bottom" in sides:
                    lines.append(((x, ys[-1]), (x, ys[-1] - 1)))
    if "left" in sides or "right" in sides:
        for y in range(h):
            xs = [x for x in range(w) if px[x, y][3]]
            if xs:
                if "left" in sides:
                    lines.append(((xs[0], y), (xs[0] + 1, y)))
                if "right" in sides:
                    lines.append(((xs[-1], y), (xs[-1] - 1, y)))
    for edge, inner in lines:
        px[edge] = tuple(IRON[0]) + (255,)
        if 0 <= inner[0] < w and 0 <= inner[1] < h and px[inner][3] and px[inner][:3] != tuple(IRON[0]):
            px[inner] = tuple(IRON[1]) + (255,)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    sheet = art_sheet()
    crown = close_breaks(cell(sheet, 1, 0), ("bottom",))
    arm = close_breaks(stack(cell(sheet, 2, 1), cell(sheet, 2, 2)), ("left",))
    trunk = close_breaks(cell(sheet, 1, 1), ("top", "bottom"))
    shard = close_breaks(cell(sheet, 1, 4).crop((2, 1, 7, 6)), ("top", "bottom", "left", "right"))
    pieces = {"Crown": crown, "Arm": arm, "Trunk": trunk, "Shard": shard}
    for name, img in pieces.items():
        bbox = img.getbbox()
        export(img.crop(bbox) if bbox else img, OUT + "MetalCactus_Gore" + name + ".png")
    if args.preview:
        preview(list(pieces.values()), args.preview, scale=8)


if __name__ == "__main__":
    main()
