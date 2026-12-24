"""Source for the Law ranged armor set (D4), 0.11.0:
  - Content/OldBrassTown/Items/LawHat.png          item icon
  - Content/OldBrassTown/Items/LawHat_Head.png     40x1120 (20 frames of 40x56)
  - Content/OldBrassTown/Items/LawVest.png         item icon
  - Content/OldBrassTown/Items/LawVest_Body.png    360x224 (1.4 composite 9x4 cells, male & female)
  - Content/OldBrassTown/Items/LawBoots.png        item icon
  - Content/OldBrassTown/Items/LawBoots_Legs.png   40x1120 (20 frames of 40x56)

Crafted from Tarnished Brass + Feather + Silk:
  - Law Hat: cattleman-creased wide-brimmed frontier Stetson, white eagle feather in a brass concho band, 5-point brass star.
  - Law Vest: dark leather lawman waistcoat over crisp linen shirt, crimson silk neckerchief, diagonal brass cartridge bandolier,
              brass sheriff star, linen sleeves with tarnished-brass arm garters, leather shooting gloves.
  - Law Boots: tooled gunbelt with brass buckle & hip holster, dark slate trail trousers, stitched western boots with brass heel spurs.

Authored at 1x on Cogpunk palette letters (art/palettes/cogpunk.gpl), exported at 2x nearest-neighbour.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scrap"))
sys.path.insert(0, os.path.join(HERE, "..", "mechanist"))
from make_scrap_art import Canvas as LCanvas, export as lexport  # noqa: E402
import make_mechanist_art as mech  # noqa: E402

OUT = "Content/OldBrassTown/Items/"
FW, FH = mech.FW, mech.FH
LAYOUT = mech.LAYOUT

SHIRT = ("j", "k", "s", "t", "t")
BRASS = ("B", "D", "E", "F", "G")
GLOVE = ("l", "l", "m", "n", "d")


# ================================================================================================
# Law Hat (20x28 frame facing right; head at x 6..14, y 5..14, face on right; DrawHatHair = true)
# ================================================================================================
HAT_ROWS = [
    # x = 3..17, y = 1..7
    "..ts...........",  # y=1: white feather tip sweeping back-up
    "..qtllBll......",  # y=2: cattleman twin-peak crown + feather shaft
    "...tsdnmmnl....",  # y=3: top-left lit saddle-leather crown + crease
    "...iqdnnmmnl...",  # y=4: mid crown
    ".ll.BEGFEDCB...",  # y=5: back brim curl + brass concho band & bright star (G/F)
    "lndnnmmmmmmndnl",  # y=6: wide Stetson brim sweeping forward over the brow
    ".llllllllmmnll.",  # y=7: crisp dark underside & forward visor tip
]


def hat_frame():
    c = LCanvas(FW, FH)
    c.blit(LCanvas.from_rows(HAT_ROWS), 3, 1)
    return c


def hat_icon():
    rows = [
        "...tts...........",
        "...qtsllBllBll...",
        "....qtsdnmnndmnl.",
        "....ikqdnnmmnnmnl",
        "......ldnnmmmmmdl",
        ".ll...BDEFGGFEDCB",
        "ldnllBEFGFFGFEDBl",
        "lnndnnnmmmmmmndnl",
        ".llllmmmmmmmmllll",
    ]
    return LCanvas.from_rows(rows)


def head_sheet():
    sheet = LCanvas(FW, FH * 20)
    frame = hat_frame()
    for f, dy in enumerate(LAYOUT["head_bob"]):
        cell = LCanvas(FW, FH)
        cell.blit(frame, 0, dy)
        sheet.blit(cell, 0, f * FH)
    return sheet


# ================================================================================================
# Law Vest (1.4 composite: 9x4 cells of 20x28; row 0 male torso, row 2 female torso)
# ================================================================================================
# Crimson silk neckerchief + leather waistcoat + linen shirt + diagonal brass cartridge bandolier + star badge
TORSO_MALE = [
    ".bxbbxb.",  # y=12: knotted crimson silk neckerchief at collar
    "ldbxbdml",  # y=13: silk kerchief tip + leather shoulders
    "lnFtsGml",  # y=14: brass bandolier cartridge (F) + linen shirt (ts) + brass star top (G)
    "lmEstFml",  # y=15: bandolier + shirt + gleaming sheriff star
    "lndEGbml",  # y=16: leather lapels + diagonal brass cartridges
    "lmndFEml",  # y=17: buttoned waistcoat + bandolier
    "lmmstDml",  # y=18: notched western vest hem showing shirt V
    "lmBGFEDl",  # y=19: brass-buckled cinch waist
]

TORSO_FEMALE = [
    ".bxbbxb.",
    "ldbxbdml",
    "lnFtsGml",
    "lmEstFml",
    ".ldEGml.",  # tailored waist taper
    "lmndFEml",
    "lmmstDml",
    "lmBGFEDl",
]

COAT_BACK = [
    ".ll.",  # x=3..6, y=14..20: subtle duster waistcoat back flap
    ".mnl",
    ".mml",
    "lmml",
    "lmdl",
    "lBEl",
    ".ll.",
]

SHOULDER_FRONT = [
    "..jkj.",  # x=4..9, y=12..16: crisp linen shirt shoulder + leather vest strap
    ".jstsj",
    ".kstqj",
    ".BFEBj",  # tarnished brass sleeve garter
]

SHOULDER_BACK = ["jj", "sj", "qj", "Bj"]


def torso_cell(female=False):
    c = LCanvas(FW, FH)
    c.blit(LCanvas.from_rows(COAT_BACK), 3, 14)
    c.blit(LCanvas.from_rows(TORSO_FEMALE if female else TORSO_MALE), 6, 12)
    return c


def pauldron_cell():
    c = LCanvas(FW, FH)
    c.blit(LCanvas.from_rows(SHOULDER_FRONT), 4, 12)
    return c


def back_shoulder_cell():
    c = LCanvas(FW, FH)
    c.blit(LCanvas.from_rows(SHOULDER_BACK), 14, 13)
    return c


def sleeve_limb(mask, pivot, glove_len=2.7):
    """Linen frontier shirt sleeve with a tarnished-brass dealer's garter band and dark leather shooting glove."""
    pts = [(x, y) for y, row in enumerate(mask) for x, ch in enumerate(row) if ch == "#"]
    c = LCanvas(FW, FH)
    if not pts:
        return c
    inside = set(pts)
    dist = {p: math.hypot(p[0] - pivot[0], p[1] - pivot[1]) for p in pts}
    far = max(dist.values())
    for (x, y) in pts:
        d = dist[(x, y)]
        is_glove = d >= far - glove_len
        is_garter = (not is_glove) and abs(d - far * 0.52) < 0.65
        ramp = GLOVE if is_glove else (BRASS if is_garter else SHIRT)
        edge = any((x + dx, y + dy) not in inside for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        lit = (x - 1, y) not in inside or (x, y - 1) not in inside
        dark = (x + 1, y) not in inside or (x, y + 1) not in inside
        if edge and not (lit and not dark and ramp is SHIRT):
            ch = ramp[0]
        elif lit:
            ch = ramp[3]
        elif dark:
            ch = ramp[1]
        else:
            ch = ramp[2]
        c.set(x, y, ch)
    return c


def body_sheet():
    sheet = LCanvas(FW * 9, FH * 4)
    for key, mask in LAYOUT["body_cells"].items():
        col, row = (int(v) for v in key.split(","))
        if col in (0, 1):
            if row in (0, 2):
                cell = torso_cell(female=(row == 2))
            elif col == 0:
                cell = pauldron_cell()
            else:
                cell = back_shoulder_cell()
        else:
            side = "front" if (col == 7 or (col <= 6 and row in (0, 1))) else "back"
            cell = sleeve_limb(mask, mech.ARM_PIVOT[side])
        sheet.blit(cell, col * FW, row * FH)
    return sheet


def vest_icon():
    rows = [
        "...jkkbbxbbxbkj....",
        "..jstldbbxbbdlsj...",
        ".jstsldnFtsGmdlstj.",
        ".BFEEBlmEstFmldEEB.",
        ".jkqkj.ndEGbml.kqj.",
        "..lll..mndFEml.lll.",
        ".......lmstDml.....",
        ".......lBGFEDl.....",
        ".......ll...ll.....",
    ]
    return LCanvas.from_rows(rows)


# ================================================================================================
# Law Boots (20 frames): gunbelt + hip holster, dark slate trousers, leather riding boots + brass spurs
# ================================================================================================
def legs_frame(mask):
    pts = [(x, y) for y, row in enumerate(mask) for x, ch in enumerate(row) if ch == "#"]
    c = LCanvas(FW, FH)
    if not pts:
        return c
    inside = set(pts)
    belt_rows, crotch, split = mech._leg_spec(mask)
    part = {}
    for (x, y) in pts:
        if y in belt_rows:
            part[(x, y)] = "belt"
        elif y < crotch:
            part[(x, y)] = "hip"
        else:
            part[(x, y)] = "L" if x < split[y] else "R"

    def outside(x, y):
        return (x, y) not in inside

    # Tooled leather gunbelt with brass buckle
    belt_y = max(belt_rows)
    belt = sorted(x for (x, y) in pts if y == belt_y)
    for (x, y), p in part.items():
        if p == "belt":
            ends = outside(x - 1, y) or outside(x + 1, y)
            c.set(x, y, "a" if ends else ("n" if outside(x - 2, y) else "m"))
    if len(belt) >= 5:
        c.set(belt[-3], belt_y, "G")
        c.set(belt[-2], belt_y, "E")

    # Hips: dark slate trail trousers + leather drop-holster with brass rivet on the side
    for (x, y), p in part.items():
        if p != "hip":
            continue
        if outside(x - 1, y) or outside(x + 1, y):
            c.set(x, y, "i")
        elif y == crotch - 1 and x == split.get(crotch, 10):
            c.set(x, y, "i")
        else:
            c.set(x, y, "q" if outside(x - 2, y) else "k")
    hip_ys = sorted({y for (_, y), p in part.items() if p == "hip"})
    for idx, hy in enumerate(hip_ys[:2]):
        hxs = sorted(x for (x, y), p in part.items() if p == "hip" and y == hy)
        if len(hxs) >= 5:
            hx = hxs[len(hxs) // 2]
            c.set(hx, hy, "F" if idx == 0 else "m")
            if hx + 1 < hxs[-1]:
                c.set(hx + 1, hy, "l")

    # Two distinct trouser legs + tall stitched saddle-leather boots + gleaming brass heel spur
    for leg in ("L", "R"):
        mine = {px for px, p in part.items() if p == leg}
        if not mine:
            continue
        low = max(y for _, y in mine)
        top = min(y for _, y in mine)
        boot_top = max(top, low - 2)
        for y in range(top, low + 1):
            run = sorted(x for (x, yy) in mine if yy == y)
            if not run:
                continue
            boot = y >= boot_top
            for i, x in enumerate(run):
                seam = leg == "R" and part.get((x - 1, y)) == "L"
                edge = outside(x - 1, y) or outside(x + 1, y)
                if seam or edge:
                    ch = "a" if boot else "i"
                elif y == low:
                    ch = "l"  # dark leather boot sole
                elif boot:
                    if y == boot_top and i == 1:
                        ch = "E"  # brass boot-cuff stud
                    else:
                        ch = "d" if i == 1 else "c"  # russet saddle-leather boot shaft
                elif i == 1:
                    ch = "q"  # lit slate trouser crease
                elif i == len(run) - 1:
                    ch = "j"
                else:
                    ch = "k"
                c.set(x, y, ch)
            # Brass rowel spur jutting 1px off the back heel
            if y == low - 1 and run:
                heel_x = run[0] - 1
                if heel_x >= 1 and c.get(heel_x, y) == ".":
                    c.set(heel_x, y, "F" if leg == "R" else "E")
    return c


def legs_sheet():
    sheet = LCanvas(FW, FH * 20)
    for f, mask in enumerate(LAYOUT["legs"]):
        sheet.blit(legs_frame(mask), 0, f * FH)
    return sheet


def boots_icon():
    rows = [
        "..amnBGFEmml..",
        "..iqkkFmkkji..",
        "..iqkkmlkkji..",
        "..iqkjiijkji..",
        "..aEdlaaEdla..",
        ".FBddcaEddca..",
        "..allllallll..",
    ]
    return LCanvas.from_rows(rows)


def export_all():
    lexport(head_sheet(), OUT + "LawHat_Head.png")
    lexport(body_sheet(), OUT + "LawVest_Body.png")
    lexport(legs_sheet(), OUT + "LawBoots_Legs.png")
    lexport(hat_icon(), OUT + "LawHat.png")
    lexport(vest_icon(), OUT + "LawVest.png")
    lexport(boots_icon(), OUT + "LawBoots.png")


if __name__ == "__main__":
    export_all()
