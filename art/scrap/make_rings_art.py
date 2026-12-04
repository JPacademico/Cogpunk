"""Source for the Oxidated Ring and the Polished Ring (D4), 2026-12-03. Run from the repo root:

    python -P art/scrap/make_rings_art.py [--preview FILE]

User, 2026-12-03: "add a new accessory that can be found on rusted chests called "oxidated ring" ... It should also be a
material to craft a new accessory called "polished ring" ... using oxidated ring + 3 sand blocks on the rust polisher".
The look is my call: one ring, before and after the polish, so the pair reads as the same object.
* The ring: a chunky copper band seen a little from above (an elliptical band: its upper left lit, its lower right in
  shadow; inside the hole the opposite, as a concave face), a small cog for a bezel on its top, a stone in the cog.
* Oxidated: the copper gone dull (its lightest step unused), crusted with verdigris (the verd ramp) in patches on the
  band and the cog's teeth, the stone a clouded dark red.
* Polished: the same pixels scoured clean: the copper's full ramp with a bright rim along the lit side, a white glint,
  the stone cleared to a lit crimson with its own glint.

Outputs (Content/Scrap/Accessories/): OxidatedRing.png, PolishedRing.png, 28x28 (14x14 at 1x).
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP  # noqa: E402
from pixkit import Pix, export, preview  # noqa: E402

OUT = "Content/Scrap/Accessories/"
CU, VE, KR, SM = RAMP["copper"], RAMP["verd"], RAMP["crimson"], RAMP["steam"]
SIZE = 14
CX, CY = 7.5, 9.0                       # the band's centre (the hole's middle): column 7, so the ring is symmetric
RX_OUT, RY_OUT = 5.5, 4.4
RX_IN, RY_IN = 2.9, 2.0

# Verdigris patches on the oxidated band (art px), set by hand so the crust sits on the band's turns, not in a pattern.
CRUST = {(2, 8), (2, 9), (3, 10), (3, 7), (5, 12), (6, 12), (9, 12), (11, 11), (12, 9), (12, 8), (11, 6), (4, 6)}
# The cog bezel: 7 wide, 5 tall, its top-left at (4, 1), centred on column 7. t a tooth, c the cog's face, s the stone.
COG = (
    ".t.t.t.",
    "tcsssct",
    ".csssc.",
    "tccccct",
    ".ccccc.",
)


def band_shade(x, y):
    """The band's shade at a pixel (None outside it): the outer face lit from the top-left, the hole's face the opposite."""
    dx, dy = x + 0.5 - CX, y + 0.5 - CY
    outer = (dx / RX_OUT) ** 2 + (dy / RY_OUT) ** 2
    inner = (dx / RX_IN) ** 2 + (dy / RY_IN) ** 2
    if outer > 1.0 or inner <= 1.0:
        return None
    ang = math.atan2(dy, dx)
    facing = -(math.cos(ang) + math.sin(ang)) / math.sqrt(2.0)        # 1 on the upper left, -1 on the lower right
    near_hole = inner < 1.55                                         # the inner lip shows the hole's concave face
    return -facing if near_hole else facing


def ring(polished):
    p = Pix(SIZE, SIZE)
    for y in range(SIZE):
        for x in range(SIZE):
            s = band_shade(x, y)
            if s is None:
                continue
            if polished:
                i = 4 if s > 0.62 else 3 if s > 0.05 else 2 if s > -0.55 else 1
            else:
                i = 3 if s > 0.45 else 2 if s > -0.35 else 1                # dull: the top step never shows
            p.put(x, y, CU, i)
            if not polished and (x, y) in CRUST:
                p.put(x, y, VE, 2 if s > 0 else 1)
    # the cog bezel on the band's top
    key = {"t": (CU, 2), "c": (CU, 3 if polished else 2), "s": (KR, 3 if polished else 1)}
    p.rows(4, 1, COG, key)
    for (x, y) in ((5, 2), (5, 4)):                                  # the cog face's lit side
        p.shift(x, y, 1)
    if not polished:
        for (x, y) in ((5, 1), (9, 1), (4, 4), (10, 4)):             # verdigris in the teeth
            p.put(x, y, VE, 2)
    p.outline()
    if polished:
        p.put(6, 2, KR, 5, lock=True)                                # the stone's glint, on its lit corner
        p.put(7, 2, KR, 4, lock=True)
        p.put(3, 7, SM, 2, lock=True)                                # the band's glint
        p.put(4, 6, CU, 4, lock=True)
    else:
        p.put(6, 2, KR, 2, lock=True)                                # a clouded stone, no glint
    return p.image()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    ox, po = ring(False), ring(True)
    export(ox, OUT + "OxidatedRing.png")
    export(po, OUT + "PolishedRing.png")
    if args.preview:
        preview([ox, po], args.preview, scale=8)


if __name__ == "__main__":
    main()
