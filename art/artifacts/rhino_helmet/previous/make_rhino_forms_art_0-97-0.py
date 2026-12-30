"""The Rhino Helmet's two forms (D4), 0.97.0 (user, 2026-12-30: "improve the different versions of the rhino helmet so they look cooler and does not feel to disconected to other melee amor sets. They can be more
diferent than the default rhino helmet if necessary but has to keep the beetle idea (ensure cool look and effect)"). Run from the repo root:

    python -P art/artifacts/rhino_helmet/make_rhino_forms_art.py [--preview FILE]

Both are helmets of steel, the size of the game's own (11 to 13 art px), with a dome, a dark visor and a trim, in the neutral metals every melee set goes with; the beetle is in the horns:
    Kabuto      a samurai's kabuto: a ribbed bowl of black steel, a gilt brim, cheek and neck guards laced in crimson, an iron mask; its crest is the forked horn of the kabutomushi, the rhinoceros beetle
    Juggernaut  a ram of a helm: thick bolted plates of iron and bronze, the two great horns of a Hercules beetle, one over the other, and a furnace behind the visor

Outputs, Content/Bosses/Bezorro/Items/: RhinoHelmet_<Form>Head.png (20 frames of 20 x 28, what lies in the head's frame), RhinoHelmet_<Form>Horns.png (the rest, in the horns' cell of 36 x 45, RhinoHornsLayer) and
RhinoHelmet_<Form>Glow.png (what is lit, in the same cell).
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/bezorro", "../../bosses/trashtr0m", "."):
    sys.path.insert(0, os.path.join(HERE, d))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402
import make_rhino_helmet_art as helmet  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
ST, GI, RE, CU, EM, AE, IV = (R[k] for k in ("steel", "gilt", "crimson", "copper", "ember", "aether", "ivory"))
OUT = "Content/Bosses/Bezorro/Items/RhinoHelmet_"
CELL_W, CELL_H, FRAME_X, FRAME_Y = helmet.CELL_W, helmet.CELL_H, helmet.FRAME_X, helmet.FRAME_Y
KEY = {"k": ST[0], "1": ST[1], "2": ST[2], "3": ST[3], "4": ST[4], "5": ST[5], "6": ST[6], "7": ST[7], "8": ST[8], "a": GI[0], "b": GI[1], "c": GI[3], "d": GI[5], "e": GI[7], "f": GI[8], "g": GI[9],
       "r": RE[0], "s": RE[1], "t": RE[2], "u": RE[3], "v": RE[4], "A": CU[0], "B": CU[1], "C": CU[2], "D": CU[3], "E": CU[4], "I": IV[4], "J": IV[5]}
LIT = {"x": AE[3], "w": (255, 255, 255), "X": AE[2], "o": EM[2], "O": EM[3], "q": EM[1]}

# (the picture's rows, where its corner lies in the 36 x 45 cell)
KABUTO = ((".......kkkkkk.....",
           ".....kk485746kk...",
           "....k3648574632k..",
           "....k3648574632k..",
           "...k2537463521kka.",
           "..abbccddeefgffeda",
           ".adeabbccddeefeeda",
           ".aefda1kkkkkkkkaa.",
           ".aedca12kxxwkxwk..",
           "..aba1233kkkk3kk..",
           "..k53kk134443442k.",
           ".ktuttrk13k44k3k..",
           ".k54432rk1kIkIk...",
           "kttuttutrk232k....",
           "k5544332k.kkkk....",
           ".kkkkkkk.........."), (8, 19))
KABUTO_HORN = (
    ((14.4, 21.0, 2.8), (13.2, 18.4, 2.4), (13.2, 15.6, 1.7), (14.8, 13.4, 0.8)),                 # the short one on its back leans over the brow
    ((21.4, 25.0, 3.8), (22.6, 21.0, 3.6), (23.6, 17.0, 3.4), (23.8, 14.6, 3.6)),                 # the great one: a thick stem out of the brow
    ((23.4, 15.4, 3.4), (20.8, 12.2, 2.9), (19.4, 9.4, 2.1), (19.6, 6.4, 0.9)),                   # and its fork, each arm with a barb
    ((24.0, 15.4, 3.4), (27.0, 12.6, 2.9), (28.6, 9.8, 2.1), (28.6, 6.6, 0.9)),
    ((20.6, 11.8, 2.0), (18.6, 11.0, 1.5), (16.8, 10.6, 0.8)),
    ((27.4, 12.0, 2.0), (29.4, 11.4, 1.5), (31.2, 11.2, 0.8)),
)


JUGGERNAUT = (("......kkkkkkk......",
               "....kk4678643kk....",
               "...k35678865432Ak..",
               "..k2456776543BDEk..",
               "..kADEEDDDCCBCDDAk.",
               ".k2kAAfAAfAAfAACBk.",
               ".k3564kkkkkkkkkkkk.",
               ".k24653kqoOOwwOokk.",
               ".kk3543kkkkokkkkk..",
               "AEDk4565432okk43k..",
               "ADCk3576543oqk52k..",
               ".Akk2ADEEDCkkCDBk..",
               ".k54kAAfAAAkAAfAk..",
               "k5433k23443k332k...",
               "k43221kkkkkkkkk....",
               ".kkkkk............."), (8, 19))
JUGGERNAUT_HORNS = (
    ((20.0, 21.6, 4.4), (24.0, 17.4, 4.0), (28.6, 14.6, 3.2), (32.4, 15.0, 2.2), (34.8, 17.6, 0.9)),          # the upper one, over the brow, hooks down
    ((22.0, 30.0, 3.8), (26.6, 29.2, 3.4), (30.4, 26.4, 2.7), (32.6, 23.0, 1.8), (33.0, 20.4, 0.8)),          # the lower one comes up to meet it
)


def rows_to(px, lit, art, corner):
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            q = (x + corner[0], y + corner[1])
            if ch in KEY:
                px[q] = KEY[ch]
                lit.pop(q, None)
            elif ch in LIT:
                px[q] = lit[q] = LIT[ch]


def horns(px, lines, tones, ink):
    """The blades of make_rhino_helmet_art, with an outline of their own ramp."""
    own = {}
    for line in lines:
        one = {}
        helmet.blade(one, line, tones)
        for q, c in one.items():
            if c == helmet.INK:
                own.setdefault(q, ink)
            else:
                own[q] = c
    px.update(own)


def kabuto():
    px, lit = {}, {}
    horns(px, KABUTO_HORN, (GI[8], GI[7], GI[5], GI[3]), GI[0])
    rows_to(px, lit, *KABUTO)
    return px, lit


def juggernaut():
    px, lit = {}, {}
    horns(px, JUGGERNAUT_HORNS, (CU[4], CU[4], CU[3], CU[2], CU[1]), CU[0])
    for (x, y), c in list(px.items()):                                                             # iron rings on them, and points that glow
        if c == CU[0]:
            continue
        ring_ = x in (25, 29) and y < 21 or x in (25, 29) and y > 24
        if ring_:
            px[(x, y)] = GI[8] if px.get((x, y - 1)) == CU[0] else GI[5]
        if x >= 32 and (y < 20 and x + (y - 15) >= 34 or y >= 20 and y <= 23):
            px[(x, y)] = lit[(x, y)] = EM[3] if (x + y) % 2 else EM[2]
    rows_to(px, lit, *JUGGERNAUT)
    return px, lit


def split(px, lit):
    """What lies in the head's own frame, what stands over or beside it, and what is lit."""
    low, up = {}, {}
    for (x, y), c in px.items():
        inside = 0 <= x - FRAME_X < 20 and 1 <= y - FRAME_Y < 28
        (low if inside else up)[(x, y)] = c
    return low, up, lit


def cell(px):
    im = Image.new("RGBA", (CELL_W, CELL_H))
    for (x, y), c in px.items():
        if 0 <= x < CELL_W and 0 <= y < CELL_H:
            im.putpixel((x, y), tuple(c[:3]) + (255,))
    return im


def strip(low):
    whole = cell(low).crop((FRAME_X, FRAME_Y, FRAME_X + 20, FRAME_Y + 28))
    out = Image.new("RGBA", (20, 28 * 20))
    for k in range(20):
        out.alpha_composite(whole, (0, k * 28)) if k not in (7, 8, 9, 14, 15, 16) else out.paste(whole.crop((0, 1, 20, 28)), (0, k * 28))
    return out


FORMS = {"Kabuto": kabuto, "Juggernaut": juggernaut}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--preview")
    a = p.parse_args()
    for name, draw in FORMS.items():
        low, up, lit = split(*draw())
        export(strip(low), OUT + name + "Head.png")
        export(cell(up), OUT + name + "Horns.png")
        export(cell(lit), OUT + name + "Glow.png")
    if a.preview:
        z = 16
        page = Image.new("RGB", (CELL_W * z * len(FORMS), CELL_H * z), (70, 78, 110))
        for k, draw in enumerate(FORMS.values()):
            im = cell(draw()[0]).resize((CELL_W * z, CELL_H * z), Image.NEAREST)
            page.paste(im, (k * CELL_W * z, 0), im)
        page.save(a.preview)


if __name__ == "__main__":
    main()
