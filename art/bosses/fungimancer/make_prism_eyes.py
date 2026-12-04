"""The Fungimancer's prism eyes (D4), 0.16.0 (user: "fungimancer stops and gains 90% damage reduction for 8 seconds, during this
his eyes becomes rainbow colored"). Run from the repo root:

    python -P art/bosses/fungimancer/make_prism_eyes.py

make_fungimancer_art.py draws the whole boss from a reference image kept out of the repository (art/**/reference/ is
ignored), so this overlay is made on its own: the eye boxes, margins and cell are that generator's (EYES, MARGIN_X,
MARGIN_TOP, EYE_BOX, RAINBOW, EYE_FRAMES; copied here), and the script first rebuilds the existing hypnotic eyes
(Fungimancer_Eyes.png) the way that generator does and stops if a pixel differs, so the two can't drift apart.

Each iris is a rainbow whose colours run in diagonal bands from the top-left and step one colour a frame, the pupil kept dark
in the middle and a pale glint at the top-left (they still read as his eyes, not as the channel's pinwheel); the same cell,
origin and two breath rows as the hypnotic eyes, so the C# draws it with the Eye* rig numbers. 8 frames, full-bright.
make_fungimancer_art.py has the same function (prism_eye_cells) for a full run.

Output: Content/Bosses/Fungimancer/Fungimancer_PrismEyes.png
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402

OUT = "Content/Bosses/Fungimancer/"
# make_fungimancer_art.py's numbers (model px)
EYES = ((22, 8, 25, 11), (33, 7, 37, 11))
MARGIN_X, MARGIN_TOP = 4, 9
EYE_BOX = (21, 6, 38, 12)
EYE_FRAMES = 8
RAINBOW = (RAMP["crimson"][4], RAMP["ember"][2], RAMP["ember"][3], RAMP["fel"][6], RAMP["emerald"][4], (67, 221, 248),
           RAMP["aether"][2], RAMP["amethyst"][4])
DARK = (8, 4, 6)
SM = RAMP["steam"]


def ring_order(x0, y0, x1, y1):
    top = [(x, y0) for x in range(x0, x1)]
    right = [(x1 - 1, y) for y in range(y0 + 1, y1)]
    bottom = [(x, y1 - 1) for x in range(x1 - 2, x0 - 1, -1)]
    left = [(x0, y) for y in range(y1 - 2, y0, -1)]
    return top + right + bottom + left


def crop_cell(px, box):
    x0, y0, x1, y1 = box
    cx0, cy0 = x0 + MARGIN_X, y0 + MARGIN_TOP - 1
    w, h = x1 - x0, y1 - y0 + 1
    return {(x - cx0, y - cy0): c for (x, y), c in px.items() if cx0 <= x < cx0 + w and cy0 <= y < cy0 + h}, w, h


def hypnotic_cells():
    rows = []
    for b in (0, 1):
        row = []
        for k in range(EYE_FRAMES):
            px = {}
            for (x0, y0, x1, y1) in EYES:
                for i, (x, y) in enumerate(ring_order(x0, y0, x1, y1)):
                    px[(x + MARGIN_X, y - b + MARGIN_TOP)] = RAINBOW[(i + k) % len(RAINBOW)]
                for y in range(y0 + 1, y1 - 1):
                    for x in range(x0 + 1, x1 - 1):
                        px[(x + MARGIN_X, y - b + MARGIN_TOP)] = RAINBOW[(len(RAINBOW) - k + 3) % len(RAINBOW)]
            row.append(crop_cell(px, EYE_BOX))
        rows.append(row)
    return rows


def prism_cells():
    rows = []
    for b in (0, 1):
        row = []
        for k in range(EYE_FRAMES):
            px = {}
            for (x0, y0, x1, y1) in EYES:
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        px[(x + MARGIN_X, y - b + MARGIN_TOP)] = RAINBOW[((x - x0) + (y - y0) - k) % len(RAINBOW)]
                px[(x0 + MARGIN_X, y0 - b + MARGIN_TOP)] = SM[3]
                cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
                px[(cx + MARGIN_X, cy - b + MARGIN_TOP)] = DARK
            row.append(crop_cell(px, EYE_BOX))
        rows.append(row)
    return rows


def overlay_sheet(rows):
    w, h = rows[0][0][1], rows[0][0][2]
    out = Image.new("RGBA", ((w + 1) * len(rows[0]), (h + 1) * len(rows)), (0, 0, 0, 0))
    for r, row in enumerate(rows):
        for k, cell in enumerate(row):
            for (x, y), c in cell[0].items():
                out.putpixel((k * (w + 1) + x, r * (h + 1) + y), tuple(c) + (255,))
    return out


def main():
    mine = overlay_sheet(hypnotic_cells())
    big = mine.resize((mine.width * 2, mine.height * 2), Image.NEAREST)
    real = Image.open(os.path.join(OUT, "Fungimancer_Eyes.png")).convert("RGBA")
    if big.size != real.size or big.tobytes() != real.tobytes():
        sys.exit("the eye cell no longer matches make_fungimancer_art.py's Fungimancer_Eyes.png: copy its numbers again")
    export(overlay_sheet(prism_cells()), OUT + "Fungimancer_PrismEyes.png")


if __name__ == "__main__":
    main()
