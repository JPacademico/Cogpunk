"""Source for the Jade Behemoth (D4), the Jade Coin's fourth form on the Behemoth path (0.34.0; user, 2026-12-10, with a
reference image: "jade behemoth: a jade construct that shoots a constant powerfull jade laser beam at enemies in range ...
use the the reference on the prompt image as base model and build its animation frames (ensure good quality and no visual
disruptions)"). Run from the repo root:

    python -P art/research/make_jade_behemoth_art.py [--trace FILE] [--preview FILE]

The reference (art/research/reference/jade_behemoth.jpg) is upscaled pixel art on a 9.25 px grid (measured once with
art/bosses/jadey/user_art.measure_grid on the figure's crop, written down in GRID), so it is the source sprite (the
cogpunk-pixel-art skill §1, SKILL.md §3.12, the user-art rule): read on its own grid, mapped to the palette by material,
shrunk by area to Terraria's size and tidied; nothing redrawn. Its animation moves the model's own parts (the legs, the
crystals, the core's light), never adds any.

Output: Content/Research/Summons/JadeBehemoth.png (frames stacked, 2x), JadeBehemoth_Glow.png (the core and crystal light,
drawn additively), and Content/Research/Summons/JadeBehemothRigData.cs (cell size, origin, frame counts, the core point).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "jadey"))
import user_art as U  # noqa: E402

REFERENCE = os.path.join(HERE, "reference", "jade_behemoth.jpg")
CROP = (100, 20, 1400, 900)                            # the figure's box in the reference
GRID = (9.25, 7.708, 4.625)                            # block, x offset, y offset in the crop (user_art.measure_grid)
BACKDROP = (247, 247, 247)
SCALE = 2.0                                            # native 126 x 86 -> 63 x 43 art (126 x 86 in game): whole 2x2 blocks

# The palette by material (art/palettes/cogpunk.gpl), measured on the reference's own tones per material: its black outlines
# to Charcoal 0 (D4: never black), its grey-green stone to Jadestone (a ramp added for it, 0.34.0), its crystals and lime core
# to Fel (the user's jade glaive's ramp), its gold trims to Brass.
OUTLINE = (22, 24, 24)
STONE = [OUTLINE, (30, 38, 35), (45, 58, 53), (66, 84, 75), (96, 124, 108), (140, 164, 132)]
GREEN = [(12, 40, 22), (16, 76, 33), (30, 120, 40), (40, 168, 52), (72, 204, 62), (140, 228, 88), (196, 246, 48), (226, 252, 150)]
GOLD = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78)]
PALETTE = STONE + GREEN + GOLD


def native():
    img = Image.open(REFERENCE).convert("RGB").crop(CROP)
    tmp = os.path.join(ROOT, "art", "research", "reference", "_jade_behemoth_crop.png")
    img.save(tmp)
    try:
        return U.native(tmp, GRID)
    finally:
        os.remove(tmp)


def largest_piece(pix):
    """Only the figure: the largest 8-connected piece (drops specks of the backdrop's JPEG noise)."""
    seen, best = set(), set()
    for start in pix:
        if start in seen:
            continue
        piece, stack = set(), [start]
        seen.add(start)
        while stack:
            x, y = stack.pop()
            piece.add((x, y))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q in pix and q not in seen:
                        seen.add(q)
                        stack.append(q)
        if len(piece) > len(best):
            best = piece
    return {p: pix[p] for p in best}


def trace():
    pix = U.to_palette(native(), PALETTE, BACKDROP, clear_dist=12.0)
    pix = largest_piece(pix)
    keep = {OUTLINE: 0.9}                                 # the black outlines a little under the rest (ties go to the inside)
    for c in GOLD:
        keep[c] = 1.6                                     # thin gold trims weighted up so they survive
    small = U.shrink(pix, SCALE, fill=0.5, keep=keep)
    return U.tidy(small)


# The core's seal (hand-placed: a 2x reduction can't keep the reference's one-pixel lines, so its layout is redrawn at the
# new size, the skill's "details too small to survive the shrink"): the reference's top T, inverted bottom T, side hooks and
# central square, lime on the dark core field; '.' keeps the traced rim.
SEAL = (
    "...HHLLLL...",
    "..HHdLLdLL..",
    ".ddddLLdddd.",
    "LHLLdLLdLLLL",
    "HLdLddddLdLL",
    "LddLdLLdLddL",
    "LddLdLLdLddL",
    "LLdLddddLdLL",
    "LLLLdLLdLLLL",
    ".ddddLLdddd.",
    "..LLdLLdLL..",
    "...LLLLLL...",
)
SEAL_AT = (39, 18)                                     # its top-left in the trace (the core's field: x 39-50, y 18-29)
SEAL_COLOURS = {"L": (196, 246, 48), "H": (226, 252, 150), "d": (16, 76, 33)}

# The animation (the model's own parts moved by whole pixels, D4 rule 17): the body (with its crystals and core) drops over
# planted feet, and the feet step out a pixel for the braced stance. SPLIT: per column, the first row that stays with the
# feet (the knees and hips: everything above it moves with the body). FEET_FROM: the rows that step out sideways.
SPLIT_ROW = 34
FEET_FROM = 40
FRONT_FROM_X = 27                                      # columns at or past this are the front legs (step right), before it the back
# frames: (body drop in px, feet step out in px)
FRAMES = ((0, 0), (1, 0), (2, 1), (1, 1))
CELL_W, CELL_H = 70, 47                                # the trace (68 x 47) with a pixel spare each side for the stance; the feet on its bottom row
TRACE_AT = (1, 0)
GLOW_GREENS = {(140, 228, 88), (196, 246, 48), (226, 252, 150)}   # Fel 5-7: the core's light and the crystals' lit facets


def model():
    """The trace with the core's seal placed by hand."""
    t = trace()
    for y, row in enumerate(SEAL):
        for x, ch in enumerate(row):
            if ch != ".":
                t[(SEAL_AT[0] + x, SEAL_AT[1] + y)] = SEAL_COLOURS[ch]
    return t


def pose(t, drop, step):
    """One frame of the model: the body dropped `drop` px over the feet, the feet stepped `step` px out (the back feet left,
    the front right). The body is drawn over the legs, so dropping covers the legs' top rows and never opens a gap."""
    legs, body = {}, {}
    for (x, y), c in t.items():
        (legs if y >= SPLIT_ROW else body)[(x, y)] = c
    out = {}
    for (x, y), c in legs.items():
        dx = 0
        if y >= FEET_FROM and step:
            dx = step if x >= FRONT_FROM_X else -step
        out[(x + dx, y)] = c
    for (x, y), c in body.items():
        out[(x, y + drop)] = c                         # over the legs
    # the feet's step leaves the knee row's pixel behind: close the one-pixel gap at the joint with the leg's own colour
    if step:
        for (x, y), c in list(out.items()):
            if y == FEET_FROM:
                inner = x - step if x >= FRONT_FROM_X else x + step
                if (inner, y - 1) in out and (inner, y) not in out:
                    out[(inner, y)] = out[(inner, y - 1)]
    return out


def frames():
    t = model()
    cells, glows = [], []
    for drop, step in FRAMES:
        f = pose(t, drop, step)
        cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
        glow = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
        for (x, y), c in f.items():
            at = (x + TRACE_AT[0], y + TRACE_AT[1])
            if 0 <= at[0] < CELL_W and 0 <= at[1] < CELL_H:
                cell.putpixel(at, c + (255,))
                if c in GLOW_GREENS:
                    glow.putpixel(at, c + (255,))
        cells.append(cell)
        glows.append(glow)
    return cells, glows


def sheet(cells):
    """Frames stacked down the sheet with a 2 px gap (art px), exported 2x."""
    out = Image.new("RGBA", (CELL_W, len(cells) * (CELL_H + 2) - 2), (0, 0, 0, 0))
    for k, c in enumerate(cells):
        out.alpha_composite(c, (0, k * (CELL_H + 2)))
    return out.resize((out.width * 2, out.height * 2), Image.NEAREST)


RIG = "Content/Research/Summons/JadeBehemothRigData.cs"


def write_rig():
    core_x = SEAL_AT[0] + len(SEAL[0]) / 2 + TRACE_AT[0]
    core_y = SEAL_AT[1] + len(SEAL) / 2 + TRACE_AT[1]
    lines = [
        "// <auto-generated> by art/research/make_jade_behemoth_art.py: do not edit by hand.",
        "namespace Cogpunk.Content.Research.Summons",
        "{",
        "\t/// <summary>The Jade Behemoth's sheet (JadeBehemoth.png, its glow JadeBehemoth_Glow.png): frames stacked with a 2 px gap,",
        "\t/// game px (2x art); facing right; the ground line at the cell's bottom; the core's centre from the cell's bottom middle, and",
        "\t/// how far each frame drops the body (the core with it).</summary>",
        "\tinternal static class JadeBehemothRigData",
        "\t{",
        "\t\tpublic const int CellWidth = %d, CellHeight = %d, Stride = %d, Frames = %d;" % (CELL_W * 2, CELL_H * 2, (CELL_H + 2) * 2, len(FRAMES)),
        "\t\tpublic const float CoreX = %gf, CoreY = %gf;" % ((core_x - CELL_W / 2) * 2, (core_y - CELL_H) * 2),
        "\t\tpublic static readonly byte[] Drop = { %s };" % ", ".join(str(d * 2) for d, _ in FRAMES),
        "\t\t// the frames: 0 standing, 1 the body down a pixel, 2 braced (down two, feet out), 3 braced and up a pixel (its tremble)",
        "\t\tpublic const int Stand = 0, Settle = 1, Brace = 2, BraceUp = 3;",
        "\t}",
        "}",
        "",
    ]
    text = "\r\n".join(l.replace("\\t", "\t") for l in lines)
    with open(os.path.join(ROOT, RIG), "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("wrote", RIG)


def export():
    cells, glows = frames()
    sheet(cells).save(os.path.join(ROOT, "Content/Research/Summons/JadeBehemoth.png"))
    sheet(glows).save(os.path.join(ROOT, "Content/Research/Summons/JadeBehemoth_Glow.png"))
    write_rig()
    print("wrote Content/Research/Summons/JadeBehemoth.png and _Glow.png", len(cells), "frames of", CELL_W * 2, "x", CELL_H * 2)


def preview(path):
    cells, glows = frames()
    z = 5
    w, h = CELL_W * z, CELL_H * z
    out = Image.new("RGBA", (len(cells) * (w + 10), h * 3 + 20), (30, 30, 38, 255))
    for k, (c, g) in enumerate(zip(cells, glows)):
        big = c.resize((w, h), Image.NEAREST)
        out.alpha_composite(Image.new("RGBA", (w, h), (40, 40, 52, 255)), (k * (w + 10), 0))
        out.alpha_composite(big, (k * (w + 10), 0))
        light = Image.new("RGBA", (w, h), (200, 210, 225, 255))
        light.alpha_composite(big)
        out.alpha_composite(light, (k * (w + 10), h + 10))
        gl = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        gl.alpha_composite(g.resize((w, h), Image.NEAREST))
        out.alpha_composite(gl, (k * (w + 10), 2 * h + 20))
    out.save(path)


def to_image(pix, z=1, bg=None):
    xs, ys = [x for x, _ in pix], [y for _, y in pix]
    x0, y0 = min(xs), min(ys)
    w, h = max(xs) - x0 + 1, max(ys) - y0 + 1
    im = Image.new("RGBA", (w, h), bg or (0, 0, 0, 0))
    for (x, y), c in pix.items():
        im.putpixel((x - x0, y - y0), c + (255,))
    return im.resize((w * z, h * z), Image.NEAREST) if z > 1 else im


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace")
    ap.add_argument("--preview")
    args = ap.parse_args()
    if args.trace:
        t = trace()
        im = to_image(t)
        print("trace", im.size, "colours", len(set(t.values())))
        z = 8
        dark = Image.new("RGBA", (im.width * z, im.height * z), (40, 40, 52, 255))
        dark.alpha_composite(im.resize((im.width * z, im.height * z), Image.NEAREST))
        dark.save(args.trace)
    elif args.preview:
        preview(args.preview)
    else:
        export()
