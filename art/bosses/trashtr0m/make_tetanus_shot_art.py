"""The Tetanus Shot, redrawn as a vaccine syringe (user, 2026-11-30: "redesign the tetanus shot so it looks more like a vaccine
seringe for tetanus"). Run from the repo root:

    python -P art/bosses/trashtr0m/make_tetanus_shot_art.py [--preview FILE] [--no-export]

An old glass syringe along the item diagonal, the needle up to the right like every pointed item (D4 rule 8), back to
front: a steel thumb press, plunger rod and finger flanges, a clear glass barrel with graduation ticks on its lit wall, the
pale vaccine behind a dark rubber stopper, the glass shoulder, a brass hub (the one cogpunk touch: brass press and flanges
read as a sword's pommel and guard) and a thin steel needle with a glint at its point. Lit from the top left, a selective outline from each part's own ramp (never black), 16 x 16 at 1x, exported 2x.

Coordinates: along the axis u = (x - y) / 2 (the needle's end +), across it a = x + y - 15 (the lit upper-left side -). On a
diagonal an even a only meets half steps of u and an odd a only whole ones, which is why every band below spans half a unit.
The 2026-11-18 tube this replaces is kept in art/research/make_research_art.py (shot(), no longer exported).
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, HERE)
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

SIZE, AXIS = 16, 15
OUT = "Content/Bosses/TrashTr0m/Items/TetanusShot.png"
ST, SM, GH, CR, BR = RAMP["steel"], RAMP["steam"], RAMP["ghost"], RAMP["crimson"], RAMP["brass"]
TICKS = (0.5, 1.5)                                  # graduation marks on the lit wall


def part(u, a):
    """What sits at axis position u, across offset a (None: nothing)."""
    if -6.0 <= u <= -5.5 and abs(a) <= 2:
        return "press"
    if -5.0 <= u <= -2.5 and a == 0:
        return "rod"
    if -2.0 <= u <= -1.5 and abs(a) <= 3:
        return "flange"
    if -1.0 <= u <= 2.5 and abs(a) <= 2:
        if abs(a) == 2:
            return "wall"
        return "stopper" if u <= -0.5 else "vaccine"
    if u == 3.0 and abs(a) <= 1:
        return "shoulder"
    if 3.5 <= u <= 4.0 and abs(a) <= 1:
        return "hub"
    if 4.5 <= u <= 6.5 and a == 0:
        return "needle"
    return None


def colour(name, u, a):
    lit = a < 0
    if name in ("press", "flange"):
        return ST[7] if lit else ST[6]
    if name == "rod":
        return ST[5]
    if name == "stopper":
        return CR[2] if lit else CR[1]
    if name == "wall":
        if a == -2:
            return ST[5] if u in TICKS else SM[2]
        return SM[0]
    if name == "vaccine":
        return GH[5] if lit else GH[4] if a == 0 else GH[3]
    if name == "shoulder":
        return SM[2] if lit else SM[0]
    if name == "hub":
        return BR[4] if lit else BR[3]
    if name == "needle":
        return SM[2] if u >= 6.5 else ST[6]
    raise ValueError(name)


# the outline round each part, from its own ramp: (lit side: above or left of the part, far side)
OUTLINE = {name: (ST[2], ST[1]) for name in ("press", "rod", "flange", "wall", "stopper", "vaccine", "shoulder", "needle")}
OUTLINE["hub"] = (BR[1], BR[0])


def shot():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    parts = {}
    for y in range(SIZE):
        for x in range(SIZE):
            u, a = (x - y) / 2.0, x + y - AXIS
            name = part(u, a)
            if name:
                parts[(x, y)] = name
                img.putpixel((x, y), colour(name, u, a) + (255,))
    for y in range(SIZE):
        for x in range(SIZE):
            if (x, y) in parts:
                continue
            # the lit side first: an outline pixel above or left of the part is lit by it
            lit = [parts.get((x + 1, y)), parts.get((x, y + 1))]
            far = [parts.get((x - 1, y)), parts.get((x, y - 1))]
            name = next((n for n in lit if n), None)
            if name:
                img.putpixel((x, y), OUTLINE[name][0] + (255,))
            else:
                name = next((n for n in far if n), None)
                if name:
                    img.putpixel((x, y), OUTLINE[name][1] + (255,))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    img = shot()
    if not a.no_export:
        export(img, OUT)
    if a.preview:
        sheet = Image.new("RGBA", (SIZE * 2 + 6, SIZE + 4), (0, 0, 0, 255))
        for i, bg in enumerate(((27, 32, 46, 255), (143, 163, 184, 255))):
            t = Image.new("RGBA", (SIZE + 2, SIZE + 4), bg)
            t.alpha_composite(img, (1, 2))
            sheet.alpha_composite(t, (i * (SIZE + 3), 0))
        sheet.resize((sheet.width * 12, sheet.height * 12), Image.NEAREST).save(a.preview)
        print("preview", a.preview)


if __name__ == "__main__":
    main()
