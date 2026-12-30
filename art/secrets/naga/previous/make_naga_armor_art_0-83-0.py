"""The Naga Scale armor (D4), 0.83.0 (user: "Add a new armour for mage class made with naga scales and mythril/orichalcum. ... Ensure cool look"). Run from the repo root:

    python -P art/secrets/naga/make_naga_armor_art.py [--preview FILE]

What the nagas of the Fundamental Ruins wear and are, on somebody who isn't one: their jade scales, their gold, their tan ribbed throat, their dark cloth with a crystal on it.
  - the hood is a cobra: its skull over the wearer's brow, amber eyes, fangs at the temples, the hood spread to both sides of the face, which stays free;
  - the robe: a broad gold collar with a jade stone, the tan throat plates down the chest with three bars that light up one after another (NagaArmorLayers draws them: how far
    the set has recovered), scaled shoulders, the arms wrapped in scales down to a gold bracer;
  - the greaves: the nagas' tabard over scaled legs, gold at the knee and the ankle;
  - a tail (NagaTail.png): a sheet of its own, swaying, in five leans, so that it trails behind who runs and stands up behind who waits.
Drawn at 1x facing right on the shared layout (art/templates/armor_layout.json, walkkit), exported 2x.

Outputs, Content/Secrets/Nagas/Armor/: NagaScale{Hood,Vestments,Greaves}.png and their _Head, _Body, _Legs sheets, NagaTail.png, NagaHood_Eyes.png, NagaSpirit*.png (the serpent of
the set: make_naga_spirit_art.py), the two buff icons.
"""
import argparse
import json
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ART, "templates"))
sys.path.insert(0, os.path.join(ART, "bosses", "trashtr0m"))
import walkkit  # noqa: E402
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
GH, NS, HI, G, JJ, IV, AE, EM = (R[k] for k in ("ghost", "nagascale", "hide", "gilt", "jadey_jade", "ivory", "aether", "ember"))
OUT = "Content/Secrets/Nagas/Armor/"
FW, FH = 20, 28
LAYOUT = json.load(open(os.path.join(ART, "templates", "armor_layout.json"), encoding="utf-8"))
KEY = {"0": GH[0], "1": GH[1], "2": GH[2], "3": GH[3], "4": GH[4], "5": GH[5], "v": AE[2], "V": AE[3],                      # scales, their violet glint
       "B": JJ[0], "l": HI[0], "m": HI[1], "o": HI[3], "p": HI[4], "q": HI[5], "t": HI[6],                                             # the throat
       "a": G[0], "b": G[2], "c": G[4], "d": G[6], "e": G[8],                                                              # gold
       "N": NS[0], "O": NS[1], "P": NS[2], "Q": NS[3], "S": NS[4], "T": NS[5],                                             # cloth
       "n": GH[0], "j": JJ[2], "J": JJ[3], "K": JJ[5], "w": IV[5], "i": IV[3], "W": IV[5], "s": IV[4], "y": EM[2], "Y": EM[3]}


def stamp(px, rows, x0, y0):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in KEY:
                px[(x0 + x, y0 + y)] = KEY[ch]
    return px


# ---- the hood ---------------------------------------------------------------------------------------------------------------------------------------------------------
HOOD = (                                                                        # the wearer looks out of its open mouth: x 8..14, y 8..12 is theirs
    "....................",
    "........0000........",
    "......0055440.......",
    "....005544333000....",
    "...054433223332200..",
    "..0543322eYY2222110.",
    ".05433221dYa22111n10",
    ".0543pbceddddddccbb0",
    "05432qtb.w......w0..",
    "0443qtqo.i......i...",
    "0432tqto............",
    "0443qtqo............",
    ".0432tqom...........",
    ".0443qtqbddddccb0...",
    "..0443qt0111111100..",
    "...000000...........",
)


def head_frame():
    return stamp({}, HOOD, 0, 0)


# ---- the robe's top ---------------------------------------------------------------------------------------------------------------------------------------------------
TORSO = (                                                                       # x 6..13, y 13..20: B the three bars, dark here
    "0ddeeeca",
    "02cdjKda",
    "0342BBB1",
    "0232tqp1",
    "0231BBB1",
    "0131tqp1",
    "abdBBBba",
    "0OcdecO0",
)
BARS = ((10, 15), (10, 17), (10, 19))                                            # where they are (3 px wide), the first to fill last: NagaArmorLayers
SHOULDER = (                                                                    # x 3..9, y 11..16: three rows of scales over a gold rim
    "..000..",
    ".05420.",
    "0543210",
    "0432v10",
    "acdedba",
    ".01110.",
)
BACK_SHOULDER = ("00.", "210", "310", "cba", "10.")

ARMS = {"sleeve": (GH[0], GH[4], GH[3], GH[2]), "elbow": (GH[0], GH[3], GH[2], GH[1]), "fore": (G[1], G[8], G[6], G[4]), "cuff": (G[0], G[7], G[5], G[2]), "hand": None,
        "farsleeve": (GH[0], GH[2], GH[2], GH[1]), "farelbow": (GH[0], GH[2], GH[1], GH[1]), "farfore": (G[0], G[5], G[4], G[2]), "farcuff": (G[0], G[4], G[3], G[1]), "farhand": None}


def body_cells():
    out = {}
    for key in LAYOUT["body_cells"]:
        col, row = (int(v) for v in key.split(","))
        if col in (0, 1):
            if row in (0, 2):
                px = stamp({}, TORSO, 6, 13)
            elif col == 0:
                px = stamp({}, SHOULDER, 3, 11)
            else:
                px = stamp({}, BACK_SHOULDER, 14, 12)
        else:
            px = walkkit.arm(col, row, ARMS)
        out[(col, row)] = px
    return out


# ---- the greaves with the tabard ----------------------------------------------------------------------------------------------------------------------------------------
LEGS = {"waist": (G[0], G[3], G[5], G[7], G[6], G[4], G[0]),
        "thigh": ((GH[0], GH[4], GH[3], GH[2]), (GH[0], GH[2], GH[1])), "knee": ((G[1], G[8], G[6], G[4]), (G[0], G[5], G[3])),
        "shin": ((GH[0], GH[3], GH[2], GH[1]), (GH[0], GH[2], GH[1])), "boot": ((G[0], G[7], G[5], G[3]), (G[0], G[4], G[2])),
        "sole": ((HI[0],) * 4, (HI[0],) * 3)}
SWAY = {5: 2, 7: 1, 8: 1, 9: 1, 10: 0, 14: -1, 15: -1, 16: -1, 17: 0}                # how far the tabard's foot swings


def legs_frame(f):
    px = walkkit.legs(f, LEGS)
    top = min(y for _, y in px)
    lift = 21 - top
    for k in range(6):                                                           # the nagas' tabard: dark cloth, a gold hem, a crystal that glows
        s = round(SWAY.get(f, 0) * k / 5)
        row = ("dPSPd", "dQjSd", "cPJPc", "cQjQc", "bPSPb", "abdba")[k]
        for i, ch in enumerate(row):
            q = (9 + i - 1 + s, top + 0 + k + (0 if lift else 0))
            if k < 5 or 0 < i < 4:
                px[q] = KEY[ch]
    return px


# ---- the tail ---------------------------------------------------------------------------------------------------------------------------------------------------------
TAIL_W, TAIL_H, TAIL_X, TAIL_Y = 30, 28, 27, 17                                     # a cell, and where its root is in it
SWAYS, LEANS = 12, 5


LONG, THICK, JOINTS = 23.0, 2.35, 24


def tail_line(phase, lean):
    """Its spine from the root: `lean` 0 stands up in an S behind a wearer who waits, 1 streams out behind one who runs."""
    pts, x, y = [], 0.0, 0.0
    for k in range(JOINTS + 1):
        s = k / JOINTS
        wave = math.sin(math.tau * (phase - s * 0.85)) * (0.10 + 0.55 * s)
        up = math.radians(-10 + 158 * max(0.0, s - 0.16) ** 0.8)                       # still: back along the ground, then up, its tip curling back out
        up -= math.radians(120) * max(0.0, s - 0.66) * 1.9
        run = math.radians(14 + 10 * math.sin(math.tau * (phase - s * 1.1)) * s)
        a = (up + wave * 0.5) * (1 - lean) + (run + wave * 0.6) * lean
        pts.append((x, y))
        x -= math.cos(a) * LONG / JOINTS
        y -= math.sin(a) * LONG / JOINTS
    return pts


def tail(phase, lean):
    """Walked along instead of searched: a disc every half pixel of the spine, sampled 4 x 4; the nearest one to a sample has it."""
    pts, S, best = tail_line(phase, lean), 4, {}
    for k in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1e-6
        for m in range(3):
            t, s = m / 3, (k + m / 3) / (len(pts) - 1)
            cx, cy, r = ax + dx * t + TAIL_X, ay + dy * t + TAIL_Y, THICK * (1 - s) ** 0.62 + 0.42
            for j in range(int((cy - r) * S) - 1, int((cy + r) * S) + 2):
                for i in range(int((cx - r) * S) - 1, int((cx + r) * S) + 2):
                    ex, ey = (i + 0.5) / S - cx, (j + 0.5) / S - cy
                    d = math.hypot(ex, ey) / r
                    if d < 1 and ((i, j) not in best or d < best[(i, j)][0]):
                        best[(i, j)] = (d, (ex * dy - ey * dx) / L / r, s, ex / r, ey / r)
    cells = {}
    for (i, j), v in best.items():
        cells.setdefault((i // S, j // S), []).append(v)
    px = {}
    for q, votes in cells.items():
        if len(votes) * 2 < S * S or not (0 <= q[0] < TAIL_W and 0 <= q[1] < TAIL_H):
            continue
        votes.sort(key=lambda v: v[2])
        _, side, s, ex, ey = votes[len(votes) // 2]
        lit = -(ex * 0.6 + ey * 0.8)
        if s > 0.92:
            c = HI[5]                                                            # the tip
        elif side > 0.30:
            c = HI[6 if lit > 0.1 else 5 if lit > -0.35 else 4] if (s * 22) % 2 > 0.7 else HI[4]      # the belly's plates
        else:
            c = GH[4 if lit > 0.45 else 3 if lit > -0.05 else 2]
            if int(s * 12) % 3 == 0 and abs(side) < 0.55:
                c = GH[2] if c != GH[2] else GH[1]                                # its bands
        px[q] = c
    out = dict(px)
    for (x, y), c in px.items():                                                  # its edge; the thin tip keeps its colour, or it is a black thread
        open_ = [(i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) not in px]
        if len(open_) >= 3 or len(open_) == 2 and x < TAIL_X - 15:
            continue
        if open_:
            ramp = HI if c in HI else GH
            out[(x, y)] = ramp[(1 if all(o in ((-1, 0), (0, -1)) for o in open_) else 0) + (1 if ramp is HI else 0)]
    return out


def tail_sheet():
    im = Image.new("RGBA", (LEANS * (TAIL_W + 1), SWAYS * (TAIL_H + 1)))
    for l in range(LEANS):
        for k in range(SWAYS):
            for (x, y), c in tail(k / SWAYS, l / (LEANS - 1)).items():
                im.putpixel((l * (TAIL_W + 1) + x, k * (TAIL_H + 1) + y), c + (255,))
    return im


# ---- sheets ------------------------------------------------------------------------------------------------------------------------------------------------------------
def image(px, w=FW, h=FH):
    im = Image.new("RGBA", (w, h))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def head_sheet(px=None):
    im, frame = Image.new("RGBA", (FW, FH * 20)), image(px or head_frame())
    for f, dy in enumerate(LAYOUT["head_bob"]):
        cell = Image.new("RGBA", (FW, FH))
        cell.paste(frame, (0, dy))
        im.paste(cell, (0, f * FH))
    return im


def body_sheet():
    im = Image.new("RGBA", (FW * 9, FH * 4))
    for (col, row), px in body_cells().items():
        im.paste(image(px), (col * FW, row * FH))
    return im


def legs_sheet():
    im = Image.new("RGBA", (FW, FH * 20))
    for f in range(20):
        im.paste(image(legs_frame(f)), (0, f * FH))
    return im


# ---- the buffs ----------------------------------------------------------------------------------------------------------------------------------------------------------
QUICK = (                                                                       # the serpent, coiled to strike, its tail a bolt
    "......0000......",
    "....00544300....",
    "...0543eYy210...",
    "...043322a2110..",
    "...03cddddcc0...",
    "....0bw..bw.....",
    "..000tq0........",
    ".0543tqo0.000...",
    "05432qpo1054300.",
    "0432.0000432210.",
    "043200544322100Y",
    "0143354332210.YY",
    ".0114433221100Y.",
    "...000111000.YYe",
    "............Ye..",
    "............Y...",
)
SHED = (                                                                        # the skin it left: empty, pale, its eye a hole
    "................",
    "....iiiiii......",
    "...iWsWsWWi.....",
    "..iWs..iWsWi....",
    "..iWi.aaiWWi....",
    "..iWWi..iWsi....",
    "...iWsii.ii.....",
    "....iWsWi.......",
    ".....iiWsii.....",
    "...ii..iWsWi....",
    "..iWWi...iWsi...",
    ".iWs.i....iWWi..",
    ".iWWi....iWsWi..",
    "..iWsiiiiWsWi...",
    "...iiWsWWiii....",
    ".....iiii.......",
)


def icon(rows):
    return image(stamp({}, rows, 0, 0), 16, 16)


def crop(im):
    return im.crop(im.getbbox())


VEST = (                                                                        # the vestments laid out, both shoulders
    "..000.....000..",
    ".05430ddd04320.",
    "0543210e0543210",
    "0432v1jKj0432v1",
    "acdedbj0jacdedb",
    ".0430BBBB0320..",
    ".0cd02tqp0cb0..",
    ".0dc0BBBB0cb0..",
    ".0cb02tqp0ba0..",
    "..000BBBB000...",
    "....abdKJdba...",
    "....0OcdecO0...",
    ".....0PcdP0....",
    "......0000.....",
)


def vest_icon():
    im = image(stamp({}, VEST, 0, 0), 15, 14)
    for y in (5, 7, 9):                                                           # its bars alight
        for x, c in ((5, JJ[2]), (6, JJ[4]), (7, JJ[5]), (8, JJ[3])):
            im.putpixel((x, y), c + (255,))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    eyes = {q: c for q, c in head_frame().items() if q in ((11, 5), (12, 5), (12, 6))}
    bars = Image.new("RGBA", (FW * 9, FH * 4))
    for col, row in ((0, 0), (1, 0), (0, 2), (1, 2)):
        for x, y in BARS:
            for i, c in enumerate((JJ[4], JJ[5], JJ[4])):
                bars.putpixel((col * FW + x + i, row * FH + y), c + (255,))
    sheets = {"NagaScaleHood_Head": head_sheet(), "NagaScaleVestments_Body": body_sheet(), "NagaScaleGreaves_Legs": legs_sheet(), "NagaTail": tail_sheet(),
              "NagaScaleHood_Eyes": head_sheet(eyes), "NagaScaleVestments_Bars": bars, "NagaScaleHood": crop(image(head_frame())), "NagaScaleVestments": vest_icon(),
              "NagaScaleGreaves": crop(image(legs_frame(5))), "SerpentsHaste": icon(QUICK), "ShedSkin": icon(SHED)}
    if a.preview:
        for name, key in (("NagaScaleHood_Head", "_Head"), ("NagaScaleVestments_Body", "_Body"), ("NagaScaleGreaves_Legs", "_Legs"), ("NagaTail", "_Tail")):
            im = sheets[name]
            im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(a.preview + key + ".png")
        page = Image.new("RGB", (120, 24), (58, 66, 88))
        x = 2
        for n in ("NagaScaleHood", "NagaScaleVestments", "NagaScaleGreaves", "SerpentsHaste", "ShedSkin"):
            page.paste(sheets[n], (x, 2), sheets[n])
            x += sheets[n].width + 4
        page.resize((1200, 240), Image.NEAREST).save(a.preview + "_icons.png")
        return
    for name, im in sheets.items():
        export(im, OUT + name + ".png")


if __name__ == "__main__":
    main()
