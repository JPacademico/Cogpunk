"""Source for the Cog Cultist armor and its ghost cog (D4), 0.64.0 (user: "add a new hardmode mechanist armor set crafted with
enchanted cogs and cobalt/paladium: 1 - cog cultist hood ... 2 - cog cultist robes ... 3 - cog cultist greaves ... generates a
homing small ghost cog every 3 seconds"). Run from the repo root:

    python -P art/cogcultists/make_cog_cultist_armor.py [--preview FILE]

The Cog Cultists' own garb (art/cogcultists/make_cog_cultist_art.py: indigo oilcloth, tarnished gilt, the ember cog medallion,
the crimson stole, hide and steel boots) cut to the player's armor layout (art/templates/armor_layout.json, with the Brass and
Jade sets' helpers: art/mechanist/make_mechanist_art.py, art/gems/make_jade_art.py), drawn right-facing at 1x and lit from the
top-left (the cultist sprites face left, so they are redrawn, not mirrored: a mirror would light them from the right):
  - the hood: the cultists' indigo cowl swept back to its ritual peak, gilt trim round the face opening and a cog crest on the
    brow, the tarnished-brass clockwork mask with its ember lens and steel respirator (the whole head: DrawHead off);
  - the robes: a gilt-hemmed shoulder mantle, the glowing ember cog medallion on the chest, a hide belt with a gilt buckle,
    indigo bell sleeves with gilt cuffs (the hands bare); the skirt, the robe's _Legs texture (a
    robe draws it where the legs go, vanilla's robes), pleated to a gilt hem with the crimson stole down the front and the
    cultists' steel-toed boots under it;
  - the greaves: indigo leg wraps, gilt knee guards, the hide belt and the boots, shown when no robe hides them;
  - the ghost cog (0.64.1): Horacio's ghost cog, the cultists' ritual cog in his green soul fire, smaller (user: "like horacio
    ghost cog, green but smaller"; green by the user's word, over D3's brass-and-aether colours for friendly effects), 16
    frames of a quarter turn, drawn translucent in game.

Outputs (Content/CogCultists/Armor/):
    CogCultistHood_Head.png     40x1120   20 frames of 40x56 (the walk frames' head bob)
    CogCultistRobes_Body.png    360x224   1.4 composite layout, 9x4 cells
    CogCultistRobes_Legs.png    40x1120   the skirt (worn as a robe)
    CogCultistGreaves_Legs.png  40x1120
    CogCultistHood.png, CogCultistRobes.png, CogCultistGreaves.png   item icons
    CogCultistGhostCog.png      30x510    16 frames of 30x30, 2 px apart
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scrap"))
sys.path.insert(0, os.path.join(HERE, "..", "mechanist"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
import make_scrap_art  # noqa: E402
from make_scrap_art import Canvas, export  # noqa: E402
from rig import RAMP  # noqa: E402

# the cultists' ramps (rig.RAMP, all in art/palettes/cogpunk.gpl), as letters for the scrap canvas; the scrap module already
# names brass as B C D E F G (= gilt 0 1 3 5 7 8), leather l m n (hide 0 1 3), iron i j k q r and ember x y z
D, G, K, H = RAMP["denim"], RAMP["gilt"], RAMP["crimson"], RAMP["hide"]
NEW = {"N": D[0], "O": D[1], "P": D[2], "Q": D[3], "R": D[4], "S": D[5],
       "L": G[9], "T": K[0], "U": K[1], "V": K[2], "W": K[3], "X": K[4], "Y": H[2], "Z": H[5]}
for _k, _c in NEW.items():
    if _k in make_scrap_art.PAL and make_scrap_art.PAL[_k] != _c:
        raise SystemExit("letter %r is taken in make_scrap_art.PAL" % _k)
    make_scrap_art.PAL[_k] = _c
import make_mechanist_art as mech  # noqa: E402  (the armor template, its torso composite and crop)
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "horacio"))
import make_horacio_art as horacio  # noqa: E402  (the ghost cog's renderer and its fel ramp)

OUT = "Content/CogCultists/Armor/"
FW, FH = mech.FW, mech.FH
LAYOUT = mech.LAYOUT


def stamp(c, rows, x0, y0):
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                c.set(x0 + dx, y0 + dy, ch)


# ================================================================================================
# The hood (one 20x28 frame facing right; the player's head fills x 6..14, y 6..14, the eye at (11, 10))
# ================================================================================================
COWL = {2: (2, 2), 3: (2, 4), 4: (3, 7), 5: (3, 10), 6: (4, 12), 7: (4, 13), 8: (4, 14), 9: (3, 14), 10: (3, 14),
        11: (3, 14), 12: (4, 14), 13: (5, 13), 14: (6, 12)}   # the peak swept back to (2, 2), the cowl round the head
OPENING = {y: 11 for y in range(8, 14)}             # the face opening: x >= 11 on these rows is the mask
MASK = {                                           # the clockwork mask, x 11.., a brass plate lit from the top-left
    8: "FGFE",
    9: "EFDED",                                    # the nose ridge runs to the prow at x 15
    10: "DBzDC",                                   # the ember lens (z) in its dark socket (B)
    11: "DEDCB",                                   # the cheek plate's seam
    12: "CjkjB",                                   # the steel respirator
    13: "BCCB",
}
FOLD = {(4, 5), (5, 6), (6, 9), (6, 10), (7, 11), (7, 12)}   # a fold from the peak down the cowl's side, a step darker


def hood_frame():
    c = Canvas(FW, FH)
    cowl = {(x, y) for y, (x0, x1) in COWL.items() for x in range(x0, x1 + 1) if not (y in OPENING and x >= OPENING[y])}
    mask = {(11 + i, y) for y, row in MASK.items() for i, ch in enumerate(row)}
    solid = cowl | mask
    for (x, y) in cowl:
        lit = (x - 1, y) not in solid or (x, y - 1) not in solid
        dark = (x + 1, y) not in solid or (x, y + 1) not in solid
        d = (x - 4) + (y - 4)                          # how far from the lit top-left corner of the cowl
        ch = "S" if d <= 2 else ("R" if d <= 5 else ("Q" if d <= 9 else "P"))
        if (x, y) in FOLD:
            ch = {"S": "R", "R": "Q", "Q": "P", "P": "O"}[ch]
        if dark:
            ch = "N"
        elif lit:
            ch = "O" if d > 7 else ("R" if ch == "S" else ch)   # the lit edge a step down from the face, never black
        c.set(x, y, ch)
    for y in range(8, 14):                             # the gilt trim round the opening
        c.set(10, y, "G" if y == 8 else ("F" if y <= 10 else ("E" if y <= 12 else "D")))
    for x, ch in ((11, "G"), (12, "F"), (13, "E")):   # the trim over the brow
        c.set(x, 7, ch)
    c.set(12, 6, "F")                                  # the brow's cog crest: a gilt tooth on the trim
    c.set(11, 6, "D")
    for y, row in MASK.items():
        for i, ch in enumerate(row):
            c.set(11 + i, y, ch)
    return c


def head_sheet():
    sheet = Canvas(FW, FH * 20)
    frame = hood_frame()
    for f, dy in enumerate(LAYOUT["head_bob"]):
        cell = Canvas(FW, FH)
        cell.blit(frame, 0, dy)
        sheet.blit(cell, 0, f * FH)
    return sheet


# ================================================================================================
# The robes (1.4 composite: 9x4 cells of 20x28)
# ================================================================================================
TORSO = [                  # x 6..13, y 13..20, facing right: the mantle, its gilt hem, the ember medallion, the hide belt
    "ORRRRQPN",
    "ORSSRQPN",
    "DEFGFEDC",
    "ORQQPGPN",
    "ORQPFzDN",
    "ORQQPEPN",
    "lnZnGFml",
    "ORQQPPON",
]
PAULDRON = [               # the mantle over the front shoulder, x 3..9, y 12..16, its gilt hem
    "...NN..",
    "..ORSN.",
    ".ORSRQN",
    ".DFGFED",
    ".OCCCD.",
]
BACK_SHOULDER = ["NN", "QN", "PN", "DN"]


def torso_cell():
    c = Canvas(FW, FH)
    stamp(c, TORSO, 6, 13)                              # (no back cogwheel: at 5 px it read as a gold cross on the shoulder)
    return c


def pauldron_cell():
    c = Canvas(FW, FH)
    stamp(c, PAULDRON, 3, 12)
    return c


def back_shoulder_cell():
    c = Canvas(FW, FH)
    stamp(c, BACK_SHOULDER, 14, 13)
    return c


def sleeve(mask, pivot, hand_len=1.4):
    """An arm from the template: an indigo bell sleeve, a gilt cuff, the hand left bare (the wearer's skin shows)."""
    pts = [(x, y) for y, row in enumerate(mask) for x, ch in enumerate(row) if ch == "#"]
    c = Canvas(FW, FH)
    if not pts:
        return c
    dist = {p: math.hypot(p[0] - pivot[0], p[1] - pivot[1]) for p in pts}
    far = max(dist.values())
    if far < 4.5:
        hand_len = 0.0                                   # a short piece (the back arm behind the body): all sleeve, no hand
    cloth = {p for p in pts if dist[p] < far - hand_len or hand_len == 0.0}
    for (x, y) in cloth:
        d = dist[(x, y)]
        cuff = d >= far - hand_len - 1.3
        edge = any((x + dx, y + dy) not in cloth for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        lit = (x - 1, y) not in cloth or (x, y - 1) not in cloth
        dark = (x + 1, y) not in cloth or (x, y + 1) not in cloth
        if cuff:
            ch = "D" if edge and dark else ("F" if lit else "E")
        elif edge and not (lit and not dark):
            ch = "N"
        elif lit:
            ch = "R"
        elif dark:
            ch = "P"
        else:
            ch = "Q"
        c.set(x, y, ch)
    return c


def body_sheet():
    sheet = Canvas(FW * 9, FH * 4)
    for key, mask in LAYOUT["body_cells"].items():
        col, row = (int(v) for v in key.split(","))
        if col in (0, 1):
            if row in (0, 2):
                cell = torso_cell()
            elif col == 0:
                cell = pauldron_cell()
            else:
                cell = back_shoulder_cell()
        else:
            side = "front" if (col == 7 or (col <= 6 and row in (0, 1))) else "back"
            cell = sleeve(mask, mech.ARM_PIVOT[side])
        sheet.blit(cell, col * FW, row * FH)
    return sheet


# ================================================================================================
# The boots (both legs textures): hide, a steel toe cap at the front, a dark sole
# ================================================================================================
def foot_runs(mask, y):
    xs = [x for x, ch in enumerate(mask[y]) if ch == "#"] if 0 <= y < len(mask) else []
    runs, start = [], None
    for x in range(FW + 1):
        on = x in xs
        if on and start is None:
            start = x
        elif not on and start is not None:
            runs.append((start, x - 1))
            start = None
    if len(runs) == 1 and runs[0][1] - runs[0][0] >= 6:          # feet together: one run, split in two
        x0, x1 = runs[0]
        mid = (x0 + x1) // 2
        runs = [(x0, mid), (mid + 1, x1)]
    return runs


def boots(c, mask, top, bottom):
    """The boots on rows top..bottom over the frame's feet (the mask's runs on the bottom row): the near one lit."""
    runs = foot_runs(mask, bottom)
    for n, (x0, x1) in enumerate(runs):
        for y in range(top, bottom + 1):
            for x in range(x0, x1 + 1):
                if y == bottom:
                    ch = "l"                                            # the sole
                elif x == x1:
                    ch = "q" if y == top else "k"                       # the steel toe cap, at the front
                elif x == x0:
                    ch = "l"
                else:
                    ch = "Z" if (y == top and n == len(runs) - 1) else ("n" if x == x0 + 1 else "m")
                c.set(x, y, ch)


# ================================================================================================
# The skirt (the robe's _Legs texture, 20 frames): pleated indigo to a gilt hem, the stole down the front, the boots under it
# ================================================================================================
WAIST = 20


def skirt_frame(mask):
    rows = {}
    for y, row in enumerate(mask):
        xs = [x for x, ch in enumerate(row) if ch == "#"]
        if xs and y >= WAIST:
            rows[y] = (min(xs), max(xs))
    c = Canvas(FW, FH)
    if not rows:
        return c
    bottom = max(rows)
    hem = bottom - 2                                                   # the hem; the boots below it
    waist = rows[min(rows)]
    span = {}
    for y in range(WAIST, hem + 1):
        x0, x1 = rows.get(y, waist)
        x0, x1 = min(x0, waist[0]), max(x1, waist[1])
        if y >= WAIST + 2:
            x0, x1 = x0 - 1, x1 + 1                                    # it flares from the knees
        span[y] = (max(0, x0), min(FW - 1, x1))
    boots(c, mask, hem + 1, bottom)
    for y, (x0, x1) in span.items():
        stole = x1 - 2                                                 # the stole hangs down the front
        for x in range(x0, x1 + 1):
            if y == hem:
                ch = "D" if x in (x0, x1) else ("G" if x < (x0 + x1) // 2 - 1 else ("F" if x < x1 - 1 else "E"))
            elif x == x0:
                ch = "O"                                               # the lit side's edge, a step down
            elif x == x1:
                ch = "N"
            elif x == stole:
                ch = "X" if (y - WAIST) % 2 == 0 else "W"              # crimson, a gilt stitch every other row beside it
            elif x == stole - 1:
                ch = "F" if (y - WAIST) % 2 == 1 else "P"
            elif x == x0 + 1:
                ch = "R"
            elif (x - x0) % 3 == 0:
                ch = "P"                                               # the pleats
            else:
                ch = "Q"
            c.set(x, y, ch)
    return c


def skirt_sheet():
    sheet = Canvas(FW, FH * 20)
    for f, mask in enumerate(LAYOUT["legs"]):
        sheet.blit(skirt_frame(mask), 0, f * FH)
    return sheet


# ================================================================================================
# The greaves (20 frames): the hide belt, indigo hips, leg wraps, gilt knee guards, the boots
# ================================================================================================
def greaves_frame(mask):
    pts = [(x, y) for y, row in enumerate(mask) for x, ch in enumerate(row) if ch == "#"]
    c = Canvas(FW, FH)
    if not pts:
        return c
    inside = set(pts)
    belt_rows, crotch, split = mech._leg_spec(mask)
    bottom = max(y for _, y in pts)

    def outside(x, y):
        return (x, y) not in inside

    belt = sorted(x for (x, y) in pts if y == max(belt_rows))
    for (x, y) in pts:
        if y in belt_rows:                                             # the hide belt, a gilt buckle at the front
            c.set(x, y, "l" if (outside(x - 1, y) or outside(x + 1, y)) else ("n" if outside(x - 2, y) else "m"))
        elif y < crotch:                                               # the hips: indigo, a crease above the split
            if outside(x - 1, y) or outside(x + 1, y):
                c.set(x, y, "N" if outside(x + 1, y) else "O")
            elif y == crotch - 1 and x == split.get(crotch, 10):
                c.set(x, y, "O")
            else:
                c.set(x, y, "R" if outside(x - 2, y) else "Q")
    if len(belt) >= 5:
        c.set(belt[-3], max(belt_rows), "G")
        c.set(belt[-2], max(belt_rows), "E")
    for leg in ("L", "R"):
        mine = {(x, y) for (x, y) in pts if y >= crotch and y not in belt_rows
                and ((x < split[y]) if leg == "L" else (x >= split[y]))}
        if not mine:
            continue
        low = max(y for _, y in mine)
        top = min(y for _, y in mine)
        knee = low - 2 if low - top + 1 <= 4 else low - 3
        for y in range(top, low + 1):
            run = sorted(x for (x, yy) in mine if yy == y)
            if not run:
                continue
            if y >= low - 1:
                continue                                               # the boots, below
            for i, x in enumerate(run):
                seam = leg == "R" and (x - 1, y) in mine is False and (x - 1, y) in inside
                edge = outside(x - 1, y) or outside(x + 1, y) or (leg == "R" and i == 0)
                if y == knee and 0 < i < len(run) - 1:
                    ch = "F" if i == 1 else "E"                        # the gilt knee guard
                elif edge:
                    ch = "N" if (i == len(run) - 1 or leg == "R") else "O"
                elif (x + y) % 3 == 0:
                    ch = "P"                                           # the wrap's turns
                elif i == 1:
                    ch = "R"
                else:
                    ch = "Q"
                c.set(x, y, ch)
    boots(c, mask, bottom - 1, bottom)
    return c


def greaves_sheet():
    sheet = Canvas(FW, FH * 20)
    for f, mask in enumerate(LAYOUT["legs"]):
        sheet.blit(greaves_frame(mask), 0, f * FH)
    return sheet


# ================================================================================================
# The ghost cog (0.64.1, user: "like horacio ghost cog, green but smaller"): Horacio's own renderer (his soul-fire ramp, the
# cultists' ritual cog) in a 15 px cell at 0.75 of his scale (his: 21 px, 1.05), 16 frames of a quarter turn
# ================================================================================================
COG_CELL, COG_FRAMES, COG_K = 15, 16, 0.75


def ghost_cog_frames():
    return [horacio.ghost_cog_frame(f * 90.0 / COG_FRAMES, cell=COG_CELL, k=COG_K) for f in range(COG_FRAMES)]


def cog_image(px):
    img = Image.new("RGBA", (COG_CELL, COG_CELL), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < COG_CELL and 0 <= y < COG_CELL:
            img.putpixel((x, y), tuple(c) + (255,))
    return img


# ================================================================================================
ICON_MERGE = {"S": "R", "Z": "n", "q": "k", "C": "D"}   # the robe icon holds torso and skirt: four near shades merged (16 colours)


def robe_icon(body):
    c = mech.body_idle(body)
    c.blit(skirt_frame(LAYOUT["legs"][0]), 0, 0)
    for y in range(c.h):
        for x in range(c.w):
            c.g[y][x] = ICON_MERGE.get(c.g[y][x], c.g[y][x])
    return mech.crop(c)


def export_all():
    export(head_sheet(), OUT + "CogCultistHood_Head.png")
    body = body_sheet()
    export(body, OUT + "CogCultistRobes_Body.png")
    export(skirt_sheet(), OUT + "CogCultistRobes_Legs.png")
    export(greaves_sheet(), OUT + "CogCultistGreaves_Legs.png")
    export(mech.crop(hood_frame()), OUT + "CogCultistHood.png")
    export(robe_icon(body), OUT + "CogCultistRobes.png")
    export(mech.crop(greaves_frame(LAYOUT["legs"][5])), OUT + "CogCultistGreaves.png")
    horacio._strip(ghost_cog_frames(), COG_CELL, COG_CELL, os.path.join(mech.ROOT, OUT + "CogCultistGhostCog.png"))
    print("wrote %sCogCultistGhostCog.png (%dx%d)" % (OUT, COG_CELL * 2, COG_FRAMES * (COG_CELL + 1) * 2 - 2))


def preview(path):
    """The hood, the robes (idle, with the skirt), the greaves, the icons and the cog frames at 6x, over dark and light."""
    body = body_sheet()
    parts = [hood_frame(), robe_icon(body), mech.crop(greaves_frame(LAYOUT["legs"][5])), skirt_frame(LAYOUT["legs"][9]),
             greaves_frame(LAYOUT["legs"][9])]
    cogs = ghost_cog_frames()
    imgs = [p.image() for p in parts] + [cog_image(cogs[f]) for f in (0, 5, 10)]
    zoom, gap = 6, 6
    w = sum(i.width * zoom + gap for i in imgs) + gap
    h = max(i.height for i in imgs) * zoom + gap * 2
    out = Image.new("RGBA", (w, h * 2), (0, 0, 0, 255))
    for row, bg in enumerate(((28, 30, 40), (190, 205, 222))):
        band = Image.new("RGBA", (w, h), bg + (255,))
        x = gap
        for i in imgs:
            band.alpha_composite(i.resize((i.width * zoom, i.height * zoom), Image.NEAREST), (x, gap))
            x += i.width * zoom + gap
        out.alpha_composite(band, (0, row * h))
    out.save(path)
    print("wrote", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
