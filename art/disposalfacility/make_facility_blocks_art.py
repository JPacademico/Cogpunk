"""Source for the Ancient Disposal Facility's blocks and walls (D4, 0.75.0). Run from the repo root:

    python -P art/disposalfacility/make_facility_blocks_art.py [--preview FILE]

A nuclear waste repository poured into the ice long ago: grey-green cast concrete, dark lead tread plate round the containment hall,
hazard stripes where it was once worth warning someone. Everything at 1x from art/palettes/cogpunk.gpl's ramps, exported at 2x.

Blocks (the standard 16 x 15 frame terrain sheet, three seamless variants, outlined on exposed sides only; tools/check_tile_seams.py):
    RepositoryConcreteTile    pores, a form-tie hole, a hairline crack
    LeadPlatingTile           tread plate: raised dashes, turned from one to the next
    HazardStripeTile          worn yellow and black
Catwalk (vanilla's platform frames): CatwalkTile, a steel grating with a yellow edge.
Walls (vanilla's wall frames; each sheet holds one picture 5 x 3 tiles large, FacilityWall picks the piece by the wall's place):
    RepositoryConcreteWall    cast slabs with tie holes and what ran out of them
    ServicePanelWall          steel panels behind two runs of pipe
    ContainmentWall           ribbed lead with slots of green light
Items: a block or a wall each.
"""
import argparse
import json
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "coghaven"))
from rig import RAMP  # noqa: E402
from make_coghaven_art import WALL_LOOKUP  # noqa: E402

OUT = "Content/DisposalFacility/"
JADE, STEEL, GILT, FELL, OLIVE, VERD, COPPER, CHAR = (RAMP[k] for k in ("jadestone", "steel", "gilt", "fellfire", "olive", "verd", "copper", "charcoal"))
RAMPS = [JADE, STEEL, GILT, FELL, OLIVE, VERD, COPPER]
WHERE = {}
for _r in RAMPS:
    for _i, _c in enumerate(_r):
        WHERE.setdefault(tuple(_c), (_r, _i))


def shade(c, d):
    r, i = WHERE.get(tuple(c), (None, 0))
    return c if r is None else r[max(0, min(len(r) - 1, i + d))]


def export(im, rel):
    os.makedirs(os.path.dirname(rel), exist_ok=True)
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(rel)
    print("wrote %s (%dx%d)" % (rel, im.width * 2, im.height * 2))


def read(rows, key):
    assert all(len(r) == 8 for r in rows) and len(rows) == 8, rows
    return [[key[ch] for ch in r] for r in rows]


# ---- blocks -----------------------------------------------------------------------------------------------------------------------------

K = {"a": JADE[0], "b": JADE[1], "c": JADE[2], "d": JADE[3], "e": JADE[4], "s": STEEL[4], "o": OLIVE[4],
     "0": STEEL[0], "1": STEEL[1], "2": STEEL[2], "3": STEEL[3], "4": STEEL[4], "5": STEEL[5], "6": STEEL[6],
     "Y": GILT[7], "y": GILT[6], "g": GILT[5], "h": GILT[4], "i": GILT[2]}

CONCRETE = [read(r, K) for r in (
    ("dddddddd",
     "ddsdddcd",
     "dddddddd",
     "ddddsddd",
     "dcdddddd",
     "dddddesd",
     "ddsddddd",
     "dddddddd"),
    ("dddddddd",
     "ddddsddd",
     "dsdddddd",
     "dddddcdd",
     "dddesddd",
     "dddddddd",
     "dcdddsdd",
     "dddddddd"),
    ("dddddddd",
     "dddddcdd",
     "ddddcbdd",
     "sddcbedd",
     "ddccbedd",
     "dddcdddd",
     "ddddddsd",
     "dddddddd"))]
LEAD = [read(r, K) for r in (
    ("22322223",
     "32252222",
     "22531222",
     "25312232",
     "23122232",
     "22222253",
     "32222531",
     "22325312"),
    ("22322223",
     "32252222",
     "22531222",
     "25312232",
     "22122222",
     "32222253",
     "22322531",
     "22325312"),
    ("22322223",
     "32262222",
     "22531222",
     "25312232",
     "23122222",
     "22232263",
     "32222531",
     "22325312"))]


def stripes(worn):
    out = []
    for y in range(8):
        row = []
        for x in range(8):
            k = (x + y) % 8
            c = (GILT[7], GILT[7], GILT[6], GILT[5], STEEL[1], STEEL[1], STEEL[0], STEEL[0])[k]
            row.append(c)
        out.append(row)
    for x, y, c in worn:
        out[y][x] = c
    return out


HAZARD = [stripes([(2, 3, GILT[4])]), stripes([(3, 5, GILT[3]), (4, 4, GILT[3]), (4, 5, GILT[2]), (5, 1, STEEL[2])]), stripes([(5, 3, GILT[4]), (5, 4, GILT[3]), (2, 6, GILT[8])])]


def block_sheet(variants, outline, rim=1):
    table = json.load(open("art/templates/terrain_exposure.json"))
    sheet = Image.new("RGBA", (16 * 9, 15 * 9))
    px = sheet.load()
    for key, exposure in table.items():
        fx, fy = (int(v) for v in key.split(","))
        cell = [row[:] for row in variants[(fx + fy * 2) % 3]]
        top, right, bottom, left = (ch != "-" for ch in exposure)
        for i in range(8):
            if top:
                cell[1][i] = shade(cell[1][i], rim)
            if left:
                cell[i][1] = shade(cell[i][1], rim)
            if bottom:
                cell[6][i] = shade(cell[6][i], -1)
            if right:
                cell[i][6] = shade(cell[i][6], -1)
        for i in range(8):
            if top:
                cell[0][i] = outline
            if bottom:
                cell[7][i] = outline
            if left:
                cell[i][0] = outline
            if right:
                cell[i][7] = outline
        for a, b, cx, cy, ix, iy in ((top, left, 0, 0, 1, 1), (top, right, 7, 0, 6, 1), (bottom, left, 0, 7, 1, 6), (bottom, right, 7, 7, 6, 6)):
            if a and b:
                cell[cy][cx] = None
                cell[iy][ix] = outline
        for y in range(8):
            for x in range(8):
                if cell[y][x]:
                    px[fx * 9 + x, fy * 9 + y] = tuple(cell[y][x]) + (255,)
    return sheet


def block_item(variants, outline):
    s = block_sheet(variants, outline)
    table = json.load(open("art/templates/terrain_exposure.json"))
    key = next(k for k, v in table.items() if v == "oooo")
    fx, fy = (int(v) for v in key.split(","))
    return s.crop((fx * 9, fy * 9, fx * 9 + 8, fy * 9 + 8))


# ---- the catwalk ----------------------------------------------------------------------------------------------------------------------------

def catwalk():
    """27 frames on a 9 px stride: 0 between two, 1 its right end, 2 its left end, 3 off a wall on its left, 4 on its right, 5 alone, 6 and 7 alone off
    a wall; the rest (stairs) as the middle: nobody hammers these."""
    sheet = Image.new("RGBA", (27 * 9, 9))
    px = sheet.load()
    for f in range(27):
        left_end, right_end = f in (2, 5, 7), f in (1, 5, 6)
        wall_left, wall_right = f in (3, 6), f in (4, 7)
        for x in range(8):
            col = [GILT[7], GILT[5], STEEL[5] if x % 4 != 3 else STEEL[2], STEEL[1]]          # the yellow edge, then the grating's bars
            if x % 4 == 1:
                col[0] = GILT[8]
            for y, c in enumerate(col):
                px[f * 9 + x, y] = tuple(c) + (255,)
            if x % 4 == 3:
                px[f * 9 + x, 2] = tuple(STEEL[0]) + (255,)
        if left_end or right_end:
            for y in range(4):
                px[f * 9 + (0 if left_end else 7), y] = tuple(STEEL[1] if y else GILT[4]) + (255,)
            if f == 5:
                px[f * 9 + 7, 0], px[f * 9 + 7, 1] = tuple(GILT[4]) + (255,), tuple(STEEL[1]) + (255,)
        for on, x0, step in ((wall_left, 0, 1), (wall_right, 7, -1)):                   # a bracket under it, on the wall
            if on:
                for k in range(4):
                    for y in range(4, 8 - k):
                        px[f * 9 + x0 + step * k, y] = tuple(STEEL[3] if y == 7 - k else STEEL[1]) + (255,)
    return sheet


# ---- the walls: one picture of 40 x 24 px (5 x 3 tiles) -----------------------------------------------------------------------------------

PW, PH = 40, 24


def noise(x, y, s=0):
    h = (x * 374761393 + y * 668265263 + s * 144665) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def concrete_wall(x, y):
    """One cast slab of 40 x 24 behind another: the boards of its form as faint lines, a tie hole near each corner, what ran out of two of them."""
    if y == 0 or x == 0:
        return JADE[0]
    if y == 23 or x == 39:
        return JADE[0]
    c = 2 if y == 1 or x == 1 else 1
    if y in (8, 15) and noise(x // 3, y, 2) > 0.35:
        c = 0
    if y in (9, 16) and noise(x // 4, y, 4) > 0.72:
        c = 2
    if c == 1 and noise(x // 2, y, 3) > 0.95:
        c = 2
    for hx, hy, run in ((6, 4, 0), (32, 4, 13), (6, 19, 0), (32, 19, 0), (19, 11, 9)):
        if x in (hx, hx + 1) and y == hy:
            return STEEL[0]
        if x in (hx, hx + 1) and y == hy + 1:
            return JADE[2]
        if run and x in (hx, hx + 1) and hy + 1 < y < hy + 2 + run - (x - hx) * 3:
            return OLIVE[1] if x == hx else JADE[0]
    for k, (cx, cy) in enumerate(((24, 5), (25, 6), (25, 7), (26, 8), (27, 9), (27, 10), (26, 11), (27, 12), (28, 13), (28, 14))):
        if (x, y) == (cx, cy):
            return JADE[0]                                   # a crack across it
        if (x, y) == (cx + 1, cy) and k % 3 != 1:
            return JADE[2]
    return JADE[c]


def panel_wall(x, y):
    u = x % 20
    pipe = {4: 2, 5: 4, 6: 3, 7: 1, 8: 0}.get(y)
    if pipe is not None:
        if x in (28, 29, 30) and y < 8:
            return STEEL[[5, 4, 2][x - 28]] if y in (4, 5) else STEEL[[3, 2, 1][x - 28]]        # a clamp
        return STEEL[pipe]
    pipe = {11: 1, 12: 2, 13: 0}.get(y)
    if pipe is not None:
        if x in (6, 7):
            return COPPER[[2, 1][x - 6]] if y < 13 else COPPER[0]
        return VERD[pipe] if y < 13 else STEEL[0]
    if u == 0:
        return STEEL[0]
    if u == 1:
        return STEEL[2]
    if (u, y) in ((3, 1), (17, 1), (3, 21), (17, 21)):
        return STEEL[4]
    if (u, y) in ((3, 2), (17, 2), (3, 22), (17, 22)):
        return STEEL[0]
    if y == 23:
        return STEEL[0]
    if y == 0 or y == 18:
        return STEEL[2]
    if y == 17:
        return STEEL[0]
    return STEEL[1] if noise(x, y, 9) < 0.88 else STEEL[0] if noise(x, y, 9) < 0.95 else STEEL[2]


def containment_wall(x, y):
    u = x % 20
    rib = {0: 0, 1: 2, 2: 3, 3: 2, 4: 1, 5: 0}.get(u)
    if rib is not None:
        if y % 12 == 5 and u in (1, 2, 3):
            return STEEL[[4, 5, 3][u - 1]]                      # a bolt on each rib
        if y % 12 == 6 and u in (1, 2, 3):
            return STEEL[0]
        return STEEL[rib]
    if x >= 20:                                               # every other bay is plain
        u = 7 if u in (10, 11, 12, 13, 14, 15) else u
    if u in (12, 13) and 6 <= y <= 17:                        # a slot of light
        if y in (6, 17):
            return FELL[2]
        return FELL[5] if u == 12 else FELL[3]
    if u in (11, 14) and 5 <= y <= 18 or u in (12, 13) and y in (5, 18):
        return STEEL[0]
    if u in (10, 15) and 6 <= y <= 17:
        return FELL[0]
    if y == 0:
        return STEEL[0]
    if y == 1:
        return STEEL[2]
    return STEEL[1] if (u + y * 3) % 11 else STEEL[0]


def wall_sheet(texture):
    """The whole ones (styles 15-19 x three variants) hold the picture's 5 x 3 pieces; the edges take the piece's row."""
    sheet = Image.new("RGBA", (13 * 18, 5 * 18))
    px = sheet.load()
    for style, frames in WALL_LOOKUP.items():
        bits = 15 if style >= 15 else style
        up, left, right, down = bool(bits & 1), bool(bits & 2), bool(bits & 4), bool(bits & 8)
        for variant, (fx, fy) in enumerate(frames):
            a, b = max(0, style - 15), variant
            for y in range(0 if up else 4, 16 if down else 12):
                for x in range(0 if left else 4, 16 if right else 12):
                    in_x, in_y = 4 <= x < 12, 4 <= y < 12
                    if not in_x and not in_y and not ((x < 4 and left or x >= 12 and right) and (y < 4 and up or y >= 12 and down)):
                        continue
                    c = texture((a * 8 + x - 4) % PW, (b * 8 + y - 4) % PH)
                    edge = not up and y == 4 or not down and y == 11 or not left and x == 4 or not right and x == 11
                    px[fx * 18 + x, fy * 18 + y] = tuple(STEEL[0] if edge else c) + (255,)
    return sheet


def wall_item(texture):
    im = Image.new("RGBA", (12, 12))
    px = im.load()
    for y in range(12):
        for x in range(12):
            if (x in (0, 11)) and (y in (0, 11)):
                continue
            edge = x in (0, 11) or y in (0, 11)
            px[x, y] = tuple(STEEL[0] if edge else texture(x + 7, y + 1)) + (255,)
    return im


BLOCKS = {"RepositoryConcrete": (CONCRETE, JADE[0]), "LeadPlating": (LEAD, STEEL[0]), "HazardStripe": (HAZARD, STEEL[0])}
WALLS = {"RepositoryConcreteWall": concrete_wall, "ServicePanelWall": panel_wall, "ContainmentWall": containment_wall}


def preview(path, scale=6):
    im = Image.new("RGBA", (40 * 9, 24 * 4 + 30), (20, 20, 26, 255))
    for k, t in enumerate(WALLS.values()):
        for y in range(48):
            for x in range(80):
                im.putpixel((k * 90 + x, y), tuple(t(x % PW, y % PH)) + (255,))
    for k, (v, o) in enumerate(BLOCKS.values()):
        for ty in range(5):
            for tx in range(8):
                cell = v[(tx * 7 + ty * 5 + tx * ty) % 3]
                for y in range(8):
                    for x in range(8):
                        im.putpixel((k * 90 + tx * 8 + x, 56 + ty * 8 + y), tuple(cell[y][x]) + (255,))
        im.alpha_composite(block_item(v, o), (k * 90 + 68, 60))
    im.alpha_composite(catwalk().crop((0, 0, 72, 9)), (0, 104))
    im.resize((im.width * scale // 2, im.height * scale // 2), Image.NEAREST).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
        sys.exit()
    for name, (v, o) in BLOCKS.items():
        export(block_sheet(v, o), OUT + "Tiles/%sTile.png" % name)
        export(block_item(v, o), OUT + "Items/%s.png" % name)
    export(catwalk(), OUT + "Tiles/CatwalkTile.png")
    for name, t in WALLS.items():
        export(wall_sheet(t), OUT + "Walls/%sTile.png" % name)
        export(wall_item(t), OUT + "Items/%s.png" % name)
