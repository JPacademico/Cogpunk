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
sys.path.insert(0, os.path.join(HERE, "../templates"))
import walkkit  # noqa: E402  (which leg, part and light every pixel of a walking player is)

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


ARMS = {"sleeve": ("j", "t", "s", "q"), "elbow": ("B", "F", "E", "D"), "fore": ("j", "t", "s", "q"), "hand": ("l", "n", "m", "m"),      # linen, a dealer's garter,
        "farsleeve": ("j", "s", "q", "k"), "farelbow": ("B", "E", "D", "D"), "farfore": ("j", "q", "q", "k"), "farhand": ("l", "m", "m", "l")}   # a shooting glove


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
            cell = walkkit.onto(LCanvas(FW, FH), walkkit.arm(col, row, ARMS))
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
LEGS = {"waist": ("a", "n", "m", "m", "G", "E", "a"), "thigh": (("i", "q", "m", "l"), ("i", "k", "j")), "knee": (("i", "q", "k", "j"), ("i", "k", "j")),      # the holster on the thigh
        "shin": (("a", "E", "d", "c"), ("a", "D", "b")), "boot": (("a", "e", "d", "c"), ("a", "c", "b")), "sole": (("l",) * 4, ("l",) * 3)}              # beside us, a stud on the boot


def legs_frame(f):
    c = walkkit.onto(LCanvas(FW, FH), walkkit.legs(f, LEGS))
    for x, y, near in walkkit.heels(f):                        # the spurs, each on its own heel
        c.set(x, y, "F" if near else "D")
    return c


def legs_sheet():
    sheet = LCanvas(FW, FH * 20)
    for f in range(20):
        sheet.blit(legs_frame(f), 0, f * FH)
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
