"""Source for the Jade Macuahuitl (D4), 0.31.0 (user, 2026-12-09, with a reference render: "add ... "Jade Macuhatil" evolution
of macuhatil (makuhatil + jade + bones) dealing heavy damage with slightly bigger range, aplying jade curse and healing when
it hits a jade petrified enemy (10 health per hit). design referance on image of the prompt"). The reference is a 3D render,
so it gives the parts, proportions and colours, not pixels (the cogpunk-pixel-art skill §1). Run from the repo root:

    python -P art/junkyard/make_jade_macuahuitl_art.py [--preview FILE]

Pointing top-right like every swung sword (D4 rule 8), 38x38 art (76x76 in game: the Macuahuitl's 34x34 grown by two art
pixels a side, its "slightly bigger range"), the reference's parts from the hand's end to the tip:
- a lotus pommel: a brass cup flaring at the end, its petals cut by shadow, on a narrow brass stem;
- a brass handle wrapped in red cloth (a turn every other step), a red ribbon trailing down from the wrap (the reference's
  small feather left out: at this size it read as a speck);
- a brass knot collar and a dark red guard set with a jade gem;
- the paddle: a brass frame round a blued-steel plate split by a centre ridge, brass rivets down both panels;
- jade slabs set in both edges, three pixels long with a pixel of brass between (the reference's square jade teeth, five a
  side), each lit on its upper-left facet with a glint at its lower end;
- a squared brass tip.
Lit from the top-left, ramp outlines (a lighter one on the lit edge), at most 16 colours (D4 rule 5): Brass (the Jade Staff's
gold), Ghost (the Jade gem's ramp), Steel and Crimson from art/bosses/trashtr0m/rig.py.

Coordinates as the Macuahuitl's generator: across the club a = x + y - AXIS (less is the lit upper-left side), along it
s = x - y (the pommel's end -33, the tip +35).

Output: Content/Junkyard/Weapons/JadeMacuahuitl.png (76x76).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scrap"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
import make_scrap_art  # noqa: E402
from make_scrap_art import Canvas, export  # noqa: E402
from rig import RAMP  # noqa: E402

# brass: B (outline) D E F G (the Jade Staff's gold); jade (Ghost): 1 (outline) .. 5 (glint); steel: 6 7 8; crimson: K L M
for _k, _c in zip("12345", (RAMP["ghost"][0], RAMP["ghost"][2], RAMP["ghost"][3], RAMP["ghost"][4], RAMP["ghost"][5])):
    make_scrap_art.PAL[_k] = _c
for _k, _c in zip("678", (RAMP["steel"][2], RAMP["steel"][4], RAMP["steel"][6])):
    make_scrap_art.PAL[_k] = _c
for _k, _c in zip("KLM", (RAMP["crimson"][1], RAMP["crimson"][2], RAMP["crimson"][3])):
    make_scrap_art.PAL[_k] = _c

OUT = "Content/Junkyard/Weapons/JadeMacuahuitl.png"
SIZE = 38
AXIS = 37                                              # the diagonal from the bottom-left corner to the top-right
POMMEL = (-33, -28)                                    # s: the lotus cup (the end) and its stem
HANDLE = (-27, -15)
WRAP = (-24, -17)
COLLAR = (-14, -13)
GUARD = (-12, -9)
PADDLE = (-8, 33)
TIP = 34                                               # s 34..35: the squared tip
SLAB = 8                                               # a slab every 8 steps (4 px down each band): 3 px of jade, 1 of brass


def pommel(s, a):
    """The lotus cup: half-width 4 at the end, narrowing to the stem; petals as lit and shaded facets."""
    half = {-33: 3, -32: 4, -31: 4, -30: 3, -29: 2, -28: 1}[s]
    edge = abs(a)
    if edge > half:
        return None
    if s == -33:                                       # the cup's rim: petal tips with notches between
        return ("F" if a < 0 else "D") if edge % 2 == 1 else "B"
    if edge == half:
        return "D" if a < 0 else "B"                   # the cup's outline: lighter on the lit side
    if s <= -31:
        petal = (a + s) % 3 == 0                       # the seams between petals, slanting round the cup
        if petal:
            return "D"
        return "G" if a <= -2 else ("F" if a < 0 else "E")
    return "F" if a < 0 else "E"


def handle(s, a):
    edge = abs(a)
    if WRAP[0] <= s <= WRAP[1]:
        if edge > 2:
            return None
        if edge == 2:
            return "L" if a < 0 else "K"               # the wrap's edge: lit, and the outline under
        turn = (s + a) % 4 in (0, 1)                   # the cloth's turns, slanting
        if a < 0:
            return "M" if turn else "L"
        return "L" if turn else "K"
    ring = s in (HANDLE[0], HANDLE[0] + 1, WRAP[0] - 1, WRAP[1] + 1, HANDLE[1])
    half = 2 if ring else 1
    if edge > half:
        return None
    if edge == half:
        return "D" if a < 0 else "B"
    return ("G" if ring else "F") if a < 0 else "E"


def collar(s, a):
    edge = abs(a)
    if edge > 3:
        return None
    if edge == 3:
        return "D" if a < 0 else "B"
    if s == COLLAR[0]:
        return "F" if a < 0 else "E"
    return "G" if a == -2 else ("E" if a < 0 else "D")  # the knot's far turn, shaded


def guard(s, a):
    edge = abs(a)
    if edge > 5:
        return None
    if edge == 5 or s in (GUARD[0], GUARD[1]):
        if edge == 5:
            return "D" if a < 0 else "B"
        return "F" if a < 0 else "E"                   # brass trim at both ends
    if s in (-11, -10) and edge <= 2:                  # the jade gem in the guard: a small diamond, a glint on its lit side
        return {(-10, -1): "5", (-11, -2): "4", (-11, 0): "3", (-10, 1): "2", (-11, 2): "2"}.get((s, a), "3")
    return "L" if a < 0 else "K"                       # the dark red wood


def paddle(s, a):
    edge = abs(a)
    lit = a < 0
    if edge > 7:
        return None
    if s >= TIP:                                       # the squared tip
        if edge > 4:
            return None
        if s == TIP + 1:
            return "D" if lit else "B"
        return "G" if a == -3 else ("F" if lit else "E")
    if edge >= 5:                                      # the jade slabs
        k = (s - PADDLE[0]) % SLAB
        if k >= SLAB - 2:
            return ("E" if lit else "D") if edge == 5 else None   # brass between slabs; a gap at the teeth
        if edge == 7:
            return "2" if lit else "1"                 # the slab's outline: lighter on the lit side
        if edge == 5:
            if lit:
                return "5" if k <= 1 else "4"          # the lit facet, a glint at its lower end
            return "3"
        return "3" if lit else "2"
    if edge == 4:
        return "D" if lit else "B"                     # the frame's outer edge, under the slabs
    if edge == 3:
        return "F" if lit else "E"                     # the brass frame
    if s == PADDLE[0]:
        return "E" if lit else "D"                     # the frame across the plate's foot
    if edge == 2 and (s - PADDLE[0]) % 6 == 3:
        return "G" if lit else "F"                     # a rivet
    if a == 0:
        return "6"                                     # the centre ridge
    if lit:
        return "8" if a == -1 else "7"
    return "7" if a == 1 else "6"


def club():
    c = Canvas(SIZE, SIZE)
    for y in range(SIZE):
        for x in range(SIZE):
            a, s = x + y - AXIS, x - y
            ch = None
            if POMMEL[0] <= s <= POMMEL[1]:
                ch = pommel(s, a)
            elif HANDLE[0] <= s <= HANDLE[1]:
                ch = handle(s, a)
            elif COLLAR[0] <= s <= COLLAR[1]:
                ch = collar(s, a)
            elif GUARD[0] <= s <= GUARD[1]:
                ch = guard(s, a)
            elif PADDLE[0] <= s <= TIP + 1:
                ch = paddle(s, a)
            if ch:
                c.set(x, y, ch)
    ribbon(c)
    return c


# the ribbon's pixels (x, y), row by row: (y, first x, the colours left to right); it leaves the wrap's shaded side and
# trails down and out behind the swing, lit along its top, a fold where it turns
RIBBON = (
    (30, 9, "LK"),
    (31, 10, "MLK"),
    (32, 11, "MMLK"),
    (33, 12, "KMMLK"),
    (34, 14, "LMMLK"),
    (35, 16, "KLMK"),
    (36, 17, "K.KK"),
)


def ribbon(c):
    """The red ribbon (<see RIBBON>): only on empty pixels."""
    for y, x0, cols in RIBBON:
        for k, ch in enumerate(cols):
            if ch != "." and c.get(x0 + k, y) == ".":
                c.set(x0 + k, y, ch)


def preview(path):
    img = club().image()
    z = 10
    out = Image.new("RGBA", (SIZE * z * 2 + 30, SIZE * z + 20), (60, 60, 70, 255))
    big = img.resize((SIZE * z, SIZE * z), Image.NEAREST)
    out.alpha_composite(big, (10, 10))
    light = Image.new("RGBA", big.size, (196, 208, 224, 255))
    light.alpha_composite(big)
    out.alpha_composite(light, (SIZE * z + 20, 10))
    out.save(path)
    print("preview", path, "colours", len({px[:3] for px in img.getdata() if px[3]}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    if args.preview:
        preview(args.preview)
    else:
        export(club(), OUT)
