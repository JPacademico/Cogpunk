"""The Rhino Helmet (D4), 0.70.0 (user: "make so defeating bezorro rewards a new melee artifact head armor piece called "Rhino Helmet""): Bezorro's
own, as a player wears it: a violet beetle-shell bowl with a gold brow, his silver neck guard, a mask with two gold eyes in the dark, and the two
horns, his long one sweeping up in front and the thorax's behind. Run from the repo root:

    python -P art/artifacts/rhino_helmet/make_rhino_helmet_art.py [--preview FILE]

Outputs (Content/Bosses/Bezorro/Items/): RhinoHelmet.png the item (facing right), RhinoHelmet_Head.png the bowl worn (20 frames of 20 x 28 art px,
2 px higher on a step as vanilla's: frames 7-9 and 14-16), RhinoHelmet_Horns.png the horns alone in a cell with 8 art px of room at the sides and 17
above that frame (RhinoHornsLayer: they stand taller than it).
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/bezorro", "../../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
import sculpt  # noqa: E402
from bezorro_model import CHITIN, GOLD, INK, LILAC, PEWTER, TEAL  # noqa: E402
from partkit import Kit, check, export, image  # noqa: E402
from sculpt import Part, Tube  # noqa: E402

OUT = "Content/Bosses/Bezorro/Items/RhinoHelmet"
KEY = {"0": INK, "G": GOLD[4], "H": GOLD[2], "W": GOLD[5], "t": TEAL[3], "u": TEAL[4], "v": TEAL[5], "l": LILAC[3], "m": LILAC[4]}
KEY.update(zip("1234567", CHITIN[1:]))
KEY.update(zip("abcdefgh", (PEWTER[1], PEWTER[2], PEWTER[3], PEWTER[4], PEWTER[5], PEWTER[7], PEWTER[8], PEWTER[9])))
KIT = Kit(KEY, [CHITIN, PEWTER, TEAL, GOLD, LILAC])
FRAME_X, FRAME_Y, CELL_W, CELL_H = 8, 17, 36, 45

WORN = check((
    "....000000....",
    "..0066655500..",
    ".065665555440.",
    ".0555565544430",
    "00345555444330",
    "0g0HGGWGGGGGH0",
    "0fg00000000000",
    "0ue0aaGGaaWG0.",
    ".0gf0aaHaaaH0.",
    ".0ue0bdeedcb0.",
    "..0gf0cdhdc0..",
    "..0u0.0bcb0...",
    "...0...000....",
), "worn")
WORN_AT = (3, 1)

ITEM = check((
    "......0000000.......",
    "....00566545500.....",
    "...0566654555440....",
    "..056666545555440...",
    "..0556655455554430..",
    ".003455554555444330.",
    ".0g034444345444320..",
    "0gff0HGGGWGGGGGGGH0.",
    "0fuu0000000000000H0.",
    "0gff0aaaGGaaaaWGa0..",
    ".0fuu0aaaHGaaaHG0...",
    ".0gff0bcdaaaaadcb0..",
    "..0fuu0cdegddedc0...",
    "..0gff0.0cdegdc0....",
    "...0ff0..00cc00.....",
    "....00.....00.......",
), "item")


def horns(cv, front, back, s, notches):
    """The two horns as smooth tubes in ink, `front` and `back` their middle lines, the back one with its `notches` on the inner side; the light
    from the top-left."""
    parts = [Part("back", Tube(back, [2.9 * s, 2.7 * s, 2.5 * s, 2.2 * s, 1.5 * s]), CHITIN, 1, lo=2, hi=6, gain=1.0, ambient=0.05, dither=0.0),
             Part("front", Tube(front, [2.6 * s, 2.8 * s, 2.7 * s, 2.5 * s, 2.1 * s, 1.5 * s]), CHITIN, 2, lo=2, hi=7, gain=1.05, ambient=0.05, dither=0.0)]
    cells, _, owner = sculpt.render(parts, 60, 70, 20, 40, inked=True)
    for (x, y), c in cells.items():
        cv.put(x - 20, y - 40, c)
    for y in notches:                                          # a spur each: the ink on the inner side pushed out by a pixel
        row = [x - 20 for (x, q), o in owner.items() if q == y + 40 and o == "back"]
        x = max(row)
        for dx, dy, c in ((0, 0, CHITIN[6]), (0, 1, CHITIN[4]), (1, 0, CHITIN[5]), (1, -1, INK), (2, 0, INK), (1, 1, INK), (0, -1, INK), (0, 2, INK)):
            cv.put(x + dx, y + dy, c)


def crest(cv, x, y, tall):
    """The gold blade on the brow in its silver mount."""
    for k in range(tall):
        cv.put(x, y - k, GOLD[4] if k < tall - 1 else GOLD[5])
        cv.put(x - 1, y - k, PEWTER[7] if k < tall - 1 else INK)
        cv.put(x + 1, y - k, INK)
        cv.put(x - 2, y - k, INK)
    cv.put(x, y - tall, INK)


def item():
    cv = KIT.canvas()
    horns(cv, [(12.0, 5.2), (16.2, 4.6), (19.2, 1.8), (20.0, -1.8), (18.2, -4.8), (15.4, -5.8)], [(6.0, 3.0), (4.9, -1.2), (5.0, -5.2), (7.2, -8.4), (10.8, -9.4)],
          0.96, (-5, -1))
    cv.rows(0, 0, ITEM)
    crest(cv, 12, 1, 4)
    xs, ys = [x for x, _ in cv.px], [y for _, y in cv.px]
    return image(cv, max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, -min(xs), -min(ys))


def worn():
    """(the bowl in its frame, the horns in their cell)."""
    bowl = KIT.canvas()
    bowl.rows(WORN_AT[0], WORN_AT[1], WORN)
    up = KIT.canvas()
    horns(up, [(11.6, 4.8), (15.3, 4.2), (18.0, 2.2), (19.0, -1.0), (17.6, -3.6), (15.2, -4.4)], [(7.2, 2.6), (6.3, -1.0), (6.4, -4.4), (8.0, -7.0), (11.0, -7.9)], 0.86,
          (-4, -1))
    for (x, y) in list(up.px):                                 # their roots stay on the bowl: over its brow band and behind its back nothing shows
        if (x, y) in bowl.px and (y >= 6 or y >= 3 and x < 11):
            up.erase(x, y)
    crest(up, 12, 1, 3)
    return bowl, up


def sheets():
    bowl, up = worn()
    head = Image.new("RGBA", (20, 28 * 20), (0, 0, 0, 0))
    for k in range(20):
        lift = 1 if k in (7, 8, 9, 14, 15, 16) else 0
        head.alpha_composite(image(bowl, 20, 28, 0, -lift + 0) if not lift else image(bowl, 20, 28, 0, -1), (0, k * 28))
    return head, image(up, CELL_W, CELL_H, FRAME_X, FRAME_Y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    icon, (head, up) = item(), sheets()
    if a.preview:
        z = 14
        out = Image.new("RGB", ((30 + 40 + 40) * z, 46 * z), (70, 74, 92))
        for k, bg in enumerate(((70, 74, 92), (150, 178, 208))):
            t = Image.new("RGBA", (40, 46), bg + (255,))
            t.alpha_composite(head.crop((0, 0, 20, 28)), (FRAME_X, FRAME_Y))
            t.alpha_composite(up, (0, 0))
            out.paste(t.resize((40 * z, 46 * z), Image.NEAREST).convert("RGB"), ((30 + 40 * k) * z, 0))
        t = Image.new("RGBA", (30, 46), (70, 74, 92, 255))
        t.alpha_composite(icon, (2, 4))
        out.paste(t.resize((30 * z, 46 * z), Image.NEAREST).convert("RGB"), (0, 0))
        out.save(a.preview)
        print("preview", a.preview, out.size, "icon", icon.size)
    export(icon, OUT + ".png")
    export(head, OUT + "_Head.png")
    export(up, OUT + "_Horns.png")


if __name__ == "__main__":
    main()
