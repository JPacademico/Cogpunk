"""Art generator for Bezorro, Guardian of the Fundamental Stone (0.44.1, 2026-12-15).

Reconstructs the user's pixel-art base design at true 1:1 native pixel resolution (53 x 84 art px -> 106 x 168 game px,
facing left per D4 rule 8, using only colours from art/palettes/cogpunk.gpl) and rigs all anatomical parts across six
aligned multiplane grid sheets (140 x 140 art px -> 280 x 280 game px, 48 frames in 7 columns -> 1972 x 1972 px):
  - Bezorro_Far.png    : lifted dark-violet elytra carapace during hind-wing flight (and rising dissolve motes)
  - Bezorro_Wings.png  : dual veined beetle hind-wings (drawn at WingOpacity = 0.62 in C#)
  - Bezorro_Shell.png  : closed elytra carapace when grounded
  - Bezorro.png        : articulated samurai body (2-bone IK legs, kusazuri tassets, 3-ribbed silver cuirass, swaying
                         lilac shimenawa rope & tassels, scabbard, horned kabuto helmet)
  - Bezorro_Near.png   : articulated armored sword arm, full-scale katana, and tip-locked impact smear arcs / flashes
  - Bezorro_Glow.png   : glowing fierce yellow eye, impact eye-glint trails, slash smear highlights, and dissolve embers

Also writes BezorroRigData.cs, Projectiles/BezorroSlash.png, BezorroRift.png, BezorroShield.png, BezorroGleam.png,
Bezorro_Head_Boss.png, Items/BezorroBag.png, and Items/RiftSigil.png.

Run from repo root:
    python -P art/bosses/bezorro/make_bezorro_art.py [--preview FOLDER]
"""
import argparse
import math
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = "Content/Bosses/Bezorro/"
RIG_PATH = OUT + "BezorroRigData.cs"

CELL = 140
COLUMNS = 7
PAD = 2
OX, OY = 76, 122
BASE_OX, BASE_OY = 23, 83
MX, MY = OX - BASE_OX, OY - BASE_OY  # (53, 39)
WING_OPACITY = 0.62

# Exact colours from art/palettes/cogpunk.gpl
PAL = {
    "0": (18, 7, 28),       # Bezorro 0 (deep violet-ink outline, max=28 >= 24)
    "1": (35, 29, 63),      # BezChitin 1
    "2": (62, 56, 116),     # BezChitin 2
    "3": (89, 71, 136),     # BezChitin 3
    "4": (94, 92, 175),     # BezChitin 4
    "5": (111, 107, 187),   # BezChitin 5
    "6": (135, 128, 201),   # BezChitin 6
    "7": (46, 46, 57),      # BezPewter 1
    "8": (74, 65, 96),      # BezPewter 2
    "9": (88, 79, 109),     # BezPewter 3
    "A": (130, 121, 147),   # BezPewter 4
    "B": (149, 143, 161),   # BezPewter 5
    "C": (165, 156, 184),   # BezPewter 6
    "D": (172, 171, 178),   # BezSilver 1
    "E": (215, 215, 219),   # BezSilver 2
    "F": (63, 98, 102),     # BezTeal 1
    "G": (79, 118, 120),    # BezTeal 2
    "H": (104, 148, 149),   # BezTeal 3
    "I": (150, 114, 180),   # BezLilac 1
    "J": (192, 156, 215),   # BezLilac 2
    "K": (181, 131, 11),    # BezGold 1
    "L": (248, 210, 70),    # BezGold 2
    "M": (154, 60, 24),     # BezEmber 1
    "N": (203, 83, 22),     # BezEmber 2
    "O": (161, 124, 116),   # BezCream 1
    "P": (226, 190, 169),   # BezCream 2
    "W": (238, 241, 243),   # Steam 2 (specular white-silver in cogpunk.gpl)
    "S": (195, 200, 205),   # Steam 1
    "Q": (70, 58, 147),     # Aether 1
    "V": (124, 107, 224),   # Aether 2
    "U": (198, 189, 255),   # Aether 3
}

# 1:1 native 53 x 84 pixel-art base model reconstructed directly from the user's reference sprite
BASE_GRID = (
    ".......................0000..........................",  # 00
    "......................066610.........................",  # 01
    ".....................06666620........................",  # 02
    ".....................00022220........................",  # 03
    ".......................0022220.......................",  # 04
    ".........................02220.......................",  # 05
    ".........................02220.......................",  # 06
    "........................0552220......................",  # 07
    "........000.............0002220......................",  # 08
    "......00660...............02220......................",  # 09
    ".....06660................022220.....................",  # 10
    "....06660.................022220.....................",  # 11
    "....06620................0555220.....................",  # 12
    "...066220......00........03222220....................",  # 13
    "...0662200....0D0.........0222220.00.................",  # 14
    "...0222550...0DL0.........0222220.000................",  # 15
    "...02225500..0DL0........022222200DD0................",  # 16
    "....0225550..0DL0..00000.02222200DLD0................",  # 17
    "....02225550.0BBB000455500222200DBBD0................",  # 18
    ".....0222555000BB00200055500200BLBB0.................",  # 19
    "......02225555500000000055510DDDB00..................",  # 20
    "......0222255555555555200200DDD00000000..............",  # 21
    ".......0222222222555522200BDDD000BB055300............",  # 22
    "........00222222222222220BBB000DDBB0255590...........",  # 23
    "..........022200022222000BB00DDLLB002255550..........",  # 24
    "...........00009902200L00B00DDDDB000C2255550.........",  # 25
    "..............0090000LL000BBBD000020C22455500........",  # 26
    "...............0009000020BBB000000201C2222550........",  # 27
    ".............000009000020B0000DDD0001CC222250........",  # 28
    "............0DD0D0000BB900020DFFF00011CC222250.......",  # 29
    ".........000DD0ADBBBB9990000DFHHHHH0011CC22220.......",  # 30
    "........0HHFDD009BDB9999900DDHHHHHHH011CC222200......",  # 31
    ".......0HHHFD0009999900000DDFHHHHHHHH011CC22220......",  # 32
    "......0GGFGFD0AA99900AAA0DFFHHHHHHHHLH01CC22220......",  # 33
    "......0GLFFDD0AA000EEEAA0DDFFHHHHHGGGG011C222220.....",  # 34
    ".....0GGHGDD00AA999AEEAAA0DDFFHHHGDDDD011CC22220.....",  # 35
    ".000.0DDDDD00AAEEEEEAAEAA00DDFFLGDD0000011C22220.....",  # 36
    "00LL0.0000000AAA9999AAEAA000DDFDDD00HHH001CC22220....",  # 37
    "0LLM000G00..0AAAAEEEEEAA00900DDDD00HHHHL701C22220....",  # 38
    "0LKNNN000.0000AAEEEEEAAA0099000000HHHHGG701C22220....",  # 39
    ".00NNNNN0..0009AAAAAAA880099000000HHDDDDD01C22220....",  # 40
    "...00NN05000.0008AAA88AAA0090DD00GGDD000001C22220....",  # 41
    "..0F000440500LLM0888AAAAAA0000DDGGDD00HHHH00C2220....",  # 42
    "..0HHH040450LLKK0AAAAAA88899900DDDD00HHHHH00C2220....",  # 43
    "..0GHG030410LK7000AAA989999900000000GHDDDDD0C2220....",  # 44
    "..00GGG0020LK0DDDD00099999900000DDGGGD000110C2220....",  # 45
    "...00000000LK0BEEEDD0009900JJ0HH0DDGDA090110CC220....",  # 46
    "....0000..0KK0000EEEDDD000JJ0DHHH0BBB89011100C220....",  # 47
    "..........00001J000EEEEDD00I0DDDGG00088011100C220....",  # 48
    "............00JJ30000EEE0PP0000DDGGG000011100C220....",  # 49
    "...........000JJJJ00000E0PP04020DDG0000011100C220....",  # 50
    "..........0GG0IIJJ3JJ0000O0440400000000011100C20.....",  # 51
    ".........0GGGG00J3JJJ3JJ1004144040PP770000000C20.....",  # 52
    "........0HHGGD0033JJ33II3001031430OOPPOOOO00000000000",  # 53
    "........0DDGDD0JJ30II003JJ0000021OOOOOPPPPPPPPPMNMLL0",  # 54
    ".........00DD00JJJ00000JJJ0F0000000000OOOOOOOOOMNKKK0",  # 55
    "........0G0000JJ300GGG0JJ300DGGGG000000000OOOOOMNKK0.",  # 56
    "........0GGG00JJJ0GGGGG0JJJ0DGGGGGG0000110000000000..",  # 57
    ".......0HHGD003JJ0DDDDD0JJ300DGGDDDD0001100CC30......",  # 58
    ".......0DDD00JJI00FFFFF003JJ0DGDD0000001100CC30......",  # 59
    "........00000JJJ0GGGGGGG0JJJ00DD0GGGG001109CC80......",  # 60
    "..........0000J30GGGGGGD0JJJ0000GGGGG00110CCC80......",  # 61
    ".........00444000DDDDDDD0000900DGGGDDD0100CCC80......",  # 62
    ".........0444420000000000999900DGDDD00010CCC90.......",  # 63
    ".........04444200000..0009999000DD0000000CCC90.......",  # 64
    ".........0222220G00....000900000000000000CCC10.......",  # 65
    "..........02220GGG0.....00044440000.00000CC10........",  # 66
    "..........0000GGGGG0.....0344444000..0000CC10........",  # 67
    "...........0GGGGGG00.....02222220G00....0CC0.........",  # 68
    "...........00GGGG00.......0222220GG0.....00..........",  # 69
    "............0FFF00........012220GGG0.................",  # 70
    "............0GGG00.........0000GGG00.................",  # 71
    "............0GGG0..........0GGGGGG0..................",  # 72
    "...........0GGGGG0..........0GGGGG0..................",  # 73
    ".........00000GGG00..........00GGGG0.................",  # 74
    ".......000444000020...........0G00000................",  # 75
    "......0550004220220...........00044400...............",  # 76
    ".....0550542022000............01444440...............",  # 77
    ".....0405522000...............00044000...............",  # 78
    ".....00050000................0054034400..............",  # 79
    ".......000...................0444004440..............",  # 80
    ".............................0440000440..............",  # 81
    ".............................0040..0400..............",  # 82
    "..............................000..000...............",  # 83
)


# ---------------------------------------------------------------------------------------------------------------------
# Edge-preserving Scale3x (EPX 3x) part rotator & 2-bone clamped IK
# ---------------------------------------------------------------------------------------------------------------------
def grid_from_rows(rows, x0=0, y0=0):
    g = {}
    for dy, r in enumerate(rows):
        for dx, ch in enumerate(r):
            if ch != ".":
                g[(x0 + dx, y0 + dy)] = ch
    return g


def strip_outer_outline(part):
    out = {}
    for (x, y), c in part.items():
        if c == "0":
            if any((x + dx, y + dy) not in part for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                continue
        out[(x, y)] = c
    return out


def add_outline(part, outline_ch="0"):
    out = dict(part)
    for (x, y) in list(part.keys()):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (x + dx, y + dy)
            if nb not in out:
                out[nb] = outline_ch
    return out


def clean_orphans(part):
    out = {}
    for (x, y), c in part.items():
        if any((x + dx, y + dy) in part for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            out[(x, y)] = c
    return out


class PartSprite:
    def __init__(self, pixels, pivot, outline=True, strip=True):
        self.raw = dict(pixels)
        self.core = strip_outer_outline(pixels) if (outline and strip) else dict(pixels)
        if not self.core:
            self.core = dict(pixels)
        self.pivot = pivot
        self.outline = outline
        xs = [x for x, _ in self.core]
        ys = [y for _, y in self.core]
        self.x0, self.y0 = min(xs) - 1, min(ys) - 1
        self.w = max(xs) - self.x0 + 2
        self.h = max(ys) - self.y0 + 2
        src = [[None] * self.w for _ in range(self.h)]
        for (x, y), c in self.core.items():
            src[y - self.y0][x - self.x0] = c
        self.buf3 = [[None] * (self.w * 3) for _ in range(self.h * 3)]
        for y in range(self.h):
            for x in range(self.w):
                E = src[y][x]
                A = src[y - 1][x - 1] if y > 0 and x > 0 else None
                B = src[y - 1][x] if y > 0 else None
                C = src[y - 1][x + 1] if y > 0 and x + 1 < self.w else None
                D = src[y][x - 1] if x > 0 else None
                F = src[y][x + 1] if x + 1 < self.w else None
                G = src[y + 1][x - 1] if y + 1 < self.h and x > 0 else None
                H = src[y + 1][x] if y + 1 < self.h else None
                I = src[y + 1][x + 1] if y + 1 < self.h and x + 1 < self.w else None
                if B != H and D != F:
                    E0 = D if D == B else E
                    E1 = B if (D == B and E != C) or (B == F and E != A) else E
                    E2 = F if B == F else E
                    E3 = D if (D == B and E != G) or (D == H and E != A) else E
                    E4 = E
                    E5 = F if (B == F and E != I) or (H == F and E != C) else E
                    E6 = D if D == H else E
                    E7 = H if (D == H and E != I) or (H == F and E != G) else E
                    E8 = F if H == F else E
                else:
                    E0 = E1 = E2 = E3 = E4 = E5 = E6 = E7 = E8 = E
                bx, by = x * 3, y * 3
                self.buf3[by][bx], self.buf3[by][bx + 1], self.buf3[by][bx + 2] = E0, E1, E2
                self.buf3[by + 1][bx], self.buf3[by + 1][bx + 1], self.buf3[by + 1][bx + 2] = E3, E4, E5
                self.buf3[by + 2][bx], self.buf3[by + 2][bx + 1], self.buf3[by + 2][bx + 2] = E6, E7, E8

    def xform(self, pt, at=None, deg=0.0, sx=1.0, sy=1.0):
        px, py = self.pivot
        tx, ty = (px, py) if at is None else at
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        rx, ry = (pt[0] - px) * sx, (pt[1] - py) * sy
        return (tx + rx * ca - ry * sa, ty + rx * sa + ry * ca)

    def place(self, dst, at=None, deg=0.0, sx=1.0, sy=1.0, outline=None):
        px, py = self.pivot
        tx, ty = (px, py) if at is None else at
        use_outline = self.outline if outline is None else outline
        if abs(deg) < 0.25 and abs(sx - 1.0) < 0.01 and abs(sy - 1.0) < 0.01:
            ox, oy = int(round(tx - px)), int(round(ty - py))
            stamped = {(x + ox, y + oy): c for (x, y), c in self.core.items()}
            if use_outline:
                stamped = add_outline(stamped)
            dst.update(stamped)
            return
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        corners = []
        for cx in (self.x0, self.x0 + self.w):
            for cy in (self.y0, self.y0 + self.h):
                rx, ry = (cx - px) * sx, (cy - py) * sy
                corners.append((tx + rx * ca - ry * sa, ty + rx * sa + ry * ca))
        x_min = int(math.floor(min(c[0] for c in corners))) - 1
        x_max = int(math.ceil(max(c[0] for c in corners))) + 1
        y_min = int(math.floor(min(c[1] for c in corners))) - 1
        y_max = int(math.ceil(max(c[1] for c in corners))) + 1
        stamped = {}
        w3, h3 = self.w * 3, self.h * 3
        for y in range(y_min, y_max + 1):
            dy = y - ty
            for x in range(x_min, x_max + 1):
                dx = x - tx
                ux = (dx * ca + dy * sa) / sx + px
                uy = (-dx * sa + dy * ca) / sy + py
                ix = int(round((ux - self.x0) * 3.0 + 1.0))
                iy = int(round((uy - self.y0) * 3.0 + 1.0))
                if 0 <= ix < w3 and 0 <= iy < h3:
                    c = self.buf3[iy][ix]
                    if c is not None:
                        stamped[(x, y)] = c
        stamped = clean_orphans(stamped)
        if use_outline:
            stamped = add_outline(stamped)
        dst.update(stamped)


def solve_ik_clamped(hip, target, L1, L2, bend_sign=1.0):
    dx, dy = target[0] - hip[0], target[1] - hip[1]
    raw_d = math.hypot(dx, dy)
    max_d = L1 + L2 - 0.35
    min_d = abs(L1 - L2) + 0.35
    if raw_d < 1e-4:
        ux, uy, d = 0.0, 1.0, min_d
    else:
        ux, uy = dx / raw_d, dy / raw_d
        d = max(min_d, min(max_d, raw_d))
    clamped_end = (hip[0] + ux * d, hip[1] + uy * d)
    a = (L1 * L1 - L2 * L2 + d * d) / (2.0 * d)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    mx, my = hip[0] + a * ux, hip[1] + a * uy
    return (mx - bend_sign * h * uy, my + bend_sign * h * ux), clamped_end


def limb_deg(p0_base, p1_base, p0_now, p1_now):
    a0 = math.degrees(math.atan2(p1_base[1] - p0_base[1], p1_base[0] - p0_base[0]))
    a1 = math.degrees(math.atan2(p1_now[1] - p0_now[1], p1_now[0] - p0_now[0]))
    return a1 - a0


# ---------------------------------------------------------------------------------------------------------------------
# Anatomical segmentation of BASE_GRID
# ---------------------------------------------------------------------------------------------------------------------
BASE = grid_from_rows(BASE_GRID, MX, MY)


def P(bx, by):
    return (bx + MX, by + MY)


def extract_box(fn):
    return {(x, y): c for (x, y), c in BASE.items() if fn(x - MX, y - MY, c)}


def build_shell():
    sh = extract_box(lambda x, y, c: (
        (21 <= y <= 28 and x >= 34)
        or (29 <= y <= 36 and x >= 38)
        or (37 <= y <= 44 and x >= 41)
        or (45 <= y <= 51 and x >= 39)
        or (58 <= y <= 69 and x >= 38)
    ))
    fill = {52: "011100C20", 53: "011100C20", 54: "01100CC20", 55: "01100CC30", 56: "01100CC30", 57: "01100CC30"}
    for y, s in fill.items():
        for i, ch in enumerate(s):
            sh[P(39 + i, y)] = ch
    return PartSprite(sh, pivot=P(36, 25))


SHELL = build_shell()

HEAD = PartSprite(extract_box(lambda x, y, c: (
    y <= 20
    or (21 <= y <= 27 and x <= 34)
    or (y == 28 and 16 <= x <= 34)
    or (y == 29 and 18 <= x <= 27)
)), pivot=P(22, 29))
EYE_PTS = [P(22, 25), P(21, 26), P(22, 26)]


def build_torso():
    tr = extract_box(lambda x, y, c: (
        (28 <= y <= 32 and 15 <= x <= 28)
        or (33 <= y <= 44 and 13 <= x <= 29)
    ))
    # Full waist & right-flank pewter plates so 2-handed guards never expose a gap under the near sode!
    lames = {
        42: (16, "888AAAAAA88999"),
        43: (16, "AAAAAA88899999"),
        44: (16, "AAA98999999888"),
        45: (15, "999AAAA99999888"),
        46: (15, "899999998888988"),
        47: (16, "88999988877888"),
        48: (16, "7888888777788"),
        49: (17, "778887777788"),
        50: (17, "77788777778"),
    }
    for y, (xs, s) in lames.items():
        for i, ch in enumerate(s):
            if P(xs + i, y) not in tr:
                tr[P(xs + i, y)] = ch
    return PartSprite(tr, pivot=P(22, 48))


TORSO = build_torso()

KUSA_MID = PartSprite(grid_from_rows([
    ".GGGGGGG.",
    "GGGGGGGGG",
    ".DDDDDDD.",
    ".FFFFFFF.",
    "GGGGGGGGG",
    "GGGGGGGGD",
    ".DDDDDDD.",
], *P(17, 56)), pivot=P(21, 56), strip=False)

KUSA_L = PartSprite(grid_from_rows([
    "..GG..",
    ".GGGG.",
    "HHGGD.",
    "DDGDD.",
    ".GG...",
    ".GGG..",
    "HHGD..",
    "DDD...",
], *P(8, 51)), pivot=P(12, 51), strip=False)

KUSA_R = PartSprite(grid_from_rows([
    ".DGGGG...",
    "DGGGGGG..",
    ".DGGDDDD.",
    "DGDD.....",
    ".DD.GGGG.",
    "...GGGGG.",
    "..DGGGDDD",
    "..DGDDD..",
    "...DD....",
], *P(28, 56)), pivot=P(31, 56), strip=False)

ROPE_KNOT = PartSprite(grid_from_rows([
    ".JJ......",
    "JJJJ.....",
    "IIJJ3JJ..",
    ".J3JJJ3JJ",
    ".33JJ33II",
], *P(14, 49)), pivot=P(19, 51), strip=False)

TASSEL_L = PartSprite(grid_from_rows([
    ".JJ3",
    ".JJJ",
    ".JJ3",
    ".JJJ",
    "3JJ.",
    "JJI.",
    ".JJJ",
    "..J3",
], *P(13, 54)), pivot=P(16, 54), strip=False)

TASSEL_R = PartSprite(grid_from_rows([
    "3JJ.",
    "JJJ.",
    "JJ3.",
    "JJJ.",
    "JJ3.",
    "3JJ.",
    "JJJ.",
    "JJJ.",
], *P(23, 54)), pivot=P(24, 54), strip=False)

FAR_HIP_B, FAR_KNEE_B, FAR_ANKLE_B = P(14, 60), P(12, 66), P(13, 75)
FAR_THIGH = PartSprite(grid_from_rows([
    "..222..",
    ".22222.",
    ".44422.",
    "444422.",
    "44442..",
    "22222..",
    ".2222..",
], *P(10, 60)), pivot=FAR_HIP_B, strip=False)

FAR_GREAVE = PartSprite(grid_from_rows([
    "..GGG..",
    ".GGGGG.",
    "GGGGGG.",
    ".GGGG..",
    "..FFF..",
    "..GGG..",
    "..GGG..",
    ".GGGGG.",
    "..GGGG.",
    "..GGG..",
], *P(10, 65)), pivot=FAR_KNEE_B, strip=False)

FAR_FOOT = PartSprite(grid_from_rows([
    ".....222....",
    "..44422222..",
    ".550422022..",
    "550542022...",
    "405522......",
    ".05.........",
], *P(6, 74)), pivot=FAR_ANKLE_B, strip=False)

NEAR_HIP_B, NEAR_KNEE_B, NEAR_ANKLE_B = P(28, 61), P(28, 68), P(33, 76)
NEAR_THIGH = PartSprite(grid_from_rows([
    "..999..",
    ".9999..",
    "99999..",
    "9999...",
    ".4444..",
    "344444.",
    "222222.",
    ".22222.",
    ".1222..",
], *P(25, 62)), pivot=NEAR_HIP_B, strip=False)

NEAR_GREAVE = PartSprite(grid_from_rows([
    "GGG....",
    ".GGG...",
    ".GGGG..",
    "..GGG..",
    "GGGGGG.",
    ".GGGGG.",
    "..GGGG.",
    "..GGGG.",
], *P(29, 68)), pivot=NEAR_KNEE_B, strip=False)

NEAR_FOOT = PartSprite(grid_from_rows([
    "...222...",
    "...444...",
    "..144444.",
    "...444...",
    ".540344..",
    "44400444.",
    "440..044.",
    ".4....4..",
], *P(29, 75)), pivot=NEAR_ANKLE_B, strip=False)

FAR_SODE = PartSprite(grid_from_rows([
    "....DD.",
    "..HHFDD",
    ".HHHFD.",
    "GGFGFD.",
    "GLFFDD.",
    "GGHGDD.",
    ".DDDDD.",
], *P(6, 30)), pivot=P(13, 32), strip=False)

NEAR_SODE = PartSprite(grid_from_rows([
    "..DDD......",
    ".DFFF......",
    "DFHHHHH....",
    "DDHHHHHHH..",
    "DDFHHHHHHHH",
    "DFFHHHHHHHL",
    "DDFFHHHHHGG",
    "DDFFHHHGDDD",
    ".DDFFLGDD..",
    "..DDFDDD.HH",
    "...DDDD.HHH",
    "........HHH",
    "........HHD",
], *P(28, 28)), pivot=P(31, 33), strip=False)

SCABBARD = PartSprite(grid_from_rows([
    "PP...........................",
    "PP...........................",
    "OO.........PP77..............",
    ".OO.......OOPPOOOO...........",
    "..OOOOOOOOPPPPPPPPPMNMLL.....",
    "...........OOOOOOOOOMNKKK....",
    "...............OOOOOMNKK.....",
], *P(24, 49)), pivot=P(28, 52), strip=False)

OFF_FOREARM = PartSprite(grid_from_rows([
    "..GGDD...",
    ".DDGGDD..",
    "..DDDD...",
    "..DDGGGD.",
    "HH.DDGD..",
    "DHHH.....",
    "DDDGG....",
    "..DDGGG..",
    "...DDG...",
], *P(29, 41)), pivot=P(34, 42), strip=False)

OFF_HAND = PartSprite(grid_from_rows([
    ".402..",
    "4404..",
    "414404",
    "103143",
    "...21.",
], *P(27, 50)), pivot=P(30, 51), strip=False)

SHEATHED_HILT_BLADE = PartSprite(extract_box(lambda x, y, c: (
    (36 <= y <= 48 and x <= 14)
    or (45 <= y <= 50 and 14 <= x <= 23 and c in ("0", "B", "D", "E"))
)), pivot=P(16, 45))

SWORD_UPPER = PartSprite(grid_from_rows([
    "..HHHG...",
    ".HHHHGG..",
    "GGHHFFDD.",
    "GLHFFDDD.",
    ".DDDDDD..",
], -5, -3), pivot=(0, 0), strip=False)

SWORD_FOREARM = PartSprite(grid_from_rows([
    "...HHHH...",
    ".GGHHHHGG.",
    "4450GGFFDD",
    "40450DDDD.",
    "30410.....",
], -9, -2), pivot=(0, 0), strip=False)


def build_katana_part(blade_len=29):
    px = {}
    for x in range(2, 8):
        px[(x, -1)] = "N" if x % 2 == 0 else "M"
        px[(x, 0)] = "M" if x % 2 == 0 else "N"
    px[(8, -1)], px[(9, -1)] = "L", "L"
    px[(8, 0)], px[(9, 0)] = "K", "L"
    px[(0, -1)], px[(1, -1)] = "5", "4"
    px[(-1, 0)], px[(0, 0)], px[(1, 0)] = "4", "4", "2"
    px[(0, 1)], px[(1, 1)] = "3", "2"
    for ty in range(-3, 3):
        px[(-2, ty)] = "L" if ty <= 0 else "K"
        if ty in (-2, -1, 0, 1):
            px[(-1, ty)] = "K" if ty >= 0 else "L"
    for i in range(1, blade_len + 1):
        bx = -2 - i
        t = i / float(blade_len)
        cy = -int(round(2.3 * (t ** 1.8)))
        if i >= blade_len - 1:
            px[(bx, cy)] = "W"
            if i == blade_len - 1:
                px[(bx, cy + 1)] = "E"
        else:
            px[(bx, cy - 1)] = "W" if i > blade_len * 0.30 else "E"
            px[(bx, cy)] = "E" if i % 5 != 0 else "W"
            px[(bx, cy + 1)] = "D" if i < blade_len * 0.75 else "B"
    return PartSprite(px, pivot=(0, 0), strip=False)


KATANA = build_katana_part(29)


def build_hind_wings(angle_deg, dy=0):
    hx, hy = P(35, 29 + dy)

    def single_wing(ang, length, width, dark=False):
        rad = math.radians(ang)
        ux, uy = math.cos(rad), math.sin(rad)
        nx, ny = -uy, ux
        g = {}
        for s_i in range(0, length * 2 + 1):
            s = s_i * 0.5
            t = s / float(length)
            arch = -0.16 * length * math.sin(t * math.pi) * 0.35
            half_w = width * math.sin(min(1.0, t * 1.15) * math.pi * 0.88) * (1.0 - 0.20 * t)
            cx = hx + ux * s + nx * arch
            cy = hy + uy * s + ny * arch
            steps_w = int(math.ceil(half_w * 2)) + 1
            for w_i in range(-steps_w, steps_w + 1):
                v = w_i * 0.5
                if abs(v) > half_w:
                    continue
                px = int(round(cx + nx * v))
                py = int(round(cy + ny * v))
                if v <= -half_w + 1.2:
                    ch = "1" if dark else ("2" if t < 0.6 else "4")
                elif v >= half_w - 0.9:
                    ch = "3" if dark else "5"
                elif abs(v - (-half_w * 0.22 + 1.4 * t)) < 0.72 or (t > 0.35 and abs(v - half_w * 0.32) < 0.68):
                    ch = "2" if dark else "4"
                else:
                    ch = "I" if dark else ("U" if (t < 0.72 and v < 0) else "J")
                g[(px, py)] = ch
        return add_outline(clean_orphans(g), "1")

    out = single_wing(angle_deg - 14.0, length=36, width=11, dark=True)
    out.update(single_wing(angle_deg, length=42, width=14, dark=False))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# High-Impact Motion Smear Arcs & Flash Effects
# ---------------------------------------------------------------------------------------------------------------------
def draw_tip_locked_crescent(dst, glow_dst, center, wrist_pt, tip_pt, sweep_deg=120.0, ccw=False):
    cx, cy = center
    r_out = math.hypot(tip_pt[0] - cx, tip_pt[1] - cy)
    r_wrist = max(10.0, math.hypot(wrist_pt[0] - cx, wrist_pt[1] - cy) + 2.0)
    max_thick = max(10.0, min(24.0, r_out - r_wrist))

    def norm_ang(a):
        while a < 0:
            a += 360.0
        while a >= 360.0:
            a -= 360.0
        return a

    a_end = norm_ang(math.degrees(math.atan2(tip_pt[1] - cy, tip_pt[0] - cx)))
    a_start = norm_ang(a_end - sweep_deg if ccw else a_end + sweep_deg)

    arc_px = {}
    R_pad = int(math.ceil(r_out)) + 3
    for dy in range(-R_pad, R_pad + 1):
        for dx in range(-R_pad, R_pad + 1):
            r = math.hypot(dx, dy)
            if r > r_out + 0.4 or r < r_out - max_thick - 1.0:
                continue
            ang = norm_ang(math.degrees(math.atan2(dy, dx)))
            prog = (norm_ang(ang - a_start) if ccw else norm_ang(a_start - ang)) / sweep_deg
            if prog < 0.0 or prog > 1.0:
                continue
            thick = 1.2 + (max_thick - 1.2) * (prog ** 1.15)
            r_in = r_out - thick
            if r < r_in:
                continue
            u = (r - r_in) / max(1.0, r_out - r_in)
            if prog < 0.52 and 0.34 < u < 0.62 and prog < (0.52 - abs(u - 0.48) * 1.4):
                continue
            if prog < 0.22 and u < 0.62:
                continue
            x, y = int(round(cx + dx)), int(round(cy + dy))
            if u >= 0.80:
                ch = "W" if prog > 0.18 else "U"
                if prog > 0.25:
                    glow_dst[(x, y)] = "W"
            elif u >= 0.56:
                ch = "E" if prog > 0.42 else "U"
                if prog > 0.60:
                    glow_dst[(x, y)] = "U"
            elif u >= 0.28:
                ch = "J" if prog > 0.38 else "V"
            else:
                ch = "V" if prog > 0.45 else "3"
            arc_px[(x, y)] = ch

    arc_px = clean_orphans(arc_px)
    dst.update(add_outline(arc_px, "0"))


def draw_dash_shock_cone(dst, glow_dst, tip_pt, wrist_pt, intensity=1.0):
    tx, ty = int(round(tip_pt[0])), int(round(tip_pt[1]))
    wx, _ = int(round(wrist_pt[0])), int(round(wrist_pt[1]))
    cone = {}
    span = int((max(18, wx - tx + 6)) * intensity)
    for dx in range(0, span + 1):
        t = dx / max(1.0, float(span))
        half_h = 0.8 + (7.5 * intensity) * (t ** 0.85)
        x = tx + dx
        for side in (-1, 1):
            yw = int(round(ty + side * half_h))
            if t < 0.80:
                cone[(x, yw)] = "W" if t < 0.42 else ("U" if t < 0.65 else "V")
                if t < 0.45:
                    glow_dst[(x, yw)] = "W"
            if 0.12 < t < 0.90:
                cone[(x, int(round(ty + side * (half_h - 1.2))))] = "J" if t < 0.55 else "V"
        if dx % 2 == 0 and t < 0.65:
            cone[(x, ty - 2)] = "U"
            cone[(x, ty + 2)] = "V"
    cone = clean_orphans(cone)
    dst.update(add_outline(cone, "0"))


def draw_postslash_wake(dst, glow_dst, tip_pt, wrist_pt):
    tx, ty = int(round(tip_pt[0])), int(round(tip_pt[1]))
    wx, wy = int(round(wrist_pt[0])), int(round(wrist_pt[1]))
    wake = {}
    for i in range(-3, 40):
        x = tx + i
        y = int(round(ty + (wy - ty) * (i / max(1.0, float(wx - tx)))))
        if i < 28:
            wake[(x, y - 2)] = "W" if i < 16 else "U"
            wake[(x, y + 2)] = "J" if i < 18 else "V"
            if i < 16:
                glow_dst[(x, y - 2)] = "W"
        if 4 <= i <= 36:
            wake[(x, y - 3)] = "V"
    wake = clean_orphans(wake)
    dst.update(add_outline(wake, "0"))


def draw_impact_star(dst, glow_dst, tip, rx=5, ry=4):
    tx, ty = int(round(tip[0])), int(round(tip[1]))
    star = {}
    for d in range(-rx, rx + 1):
        ch = "W" if abs(d) <= 2 else "L"
        star[(tx + d, ty)] = ch
        glow_dst[(tx + d, ty)] = ch
    for d in range(-ry, ry + 1):
        ch = "W" if abs(d) <= 2 else "L"
        star[(tx, ty + d)] = ch
        glow_dst[(tx, ty + d)] = ch
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        star[(tx + dx, ty + dy)] = "W"
        glow_dst[(tx + dx, ty + dy)] = "W"
    dst.update(star)


# ---------------------------------------------------------------------------------------------------------------------
# Pose builder (all 48 frames)
# ---------------------------------------------------------------------------------------------------------------------
def build_idle_breath(dy_upper, tassel_dx):
    """
    Exact 1:1 pixel-art base model breathing cycle for Idle (6 frames):
    - dy_upper == 0 && tassel_dx == 0 is 100.0% pixel-identical to BASE_GRID.
    - When dy_upper == -1, the upper body (rows 0..56) lifts cleanly by 1 art px while the planted legs stay anchored
      on the ground with seamless 2-row overlap behind the kusazuri skirt; 0.00% flicker!
    """
    layers = {k: {} for k in ("far", "wings", "shell", "mid", "near", "glow")}
    SHELL.place(layers["shell"], at=(SHELL.pivot[0], SHELL.pivot[1] + dy_upper), deg=0.0)
    mid = layers["mid"]
    # Planted legs & lower apron (rows 55..83) stay solid on the floor
    for (x, y), c in BASE.items():
        by_orig = y - MY
        if by_orig >= 55 and ((x, y) not in layers["shell"] or x - MX < 38):
            mid[(x, y)] = c
    # Upper body & belt/tassets (rows 0..58) lift by dy_upper
    for (x, y), c in BASE.items():
        by_orig = y - MY
        if by_orig <= 58:
            # Skip shell pixels on _Shell
            if by_orig >= 21 and x - MX >= 38 and not (52 <= by_orig <= 57):
                continue
            if 21 <= by_orig <= 28 and x - MX >= 35:
                continue
            # Slight tassel follow-through on rows 56..61
            is_tassel = (56 <= by_orig <= 61) and c in ("I", "J", "3") and (13 <= x - MX <= 28)
            tx = x + (tassel_dx if is_tassel else 0)
            mid[(tx, y + dy_upper)] = c
    for ex, ey in EYE_PTS:
        layers["glow"][(ex, ey + dy_upper)] = "L"
    return layers, {"tip": P(14, 46 + dy_upper), "hand": P(8, 42 + dy_upper)}


def build_pose(
    bx=0, by=0,
    torso_deg=0.0,
    head_deg=0.0,
    far_foot_off=(0, 0), far_foot_deg=0.0,
    near_foot_off=(0, 0), near_foot_deg=0.0,
    kneel_legs=False,
    tassel_deg=0.0, tassel_lift=0,
    kusa_deg=0.0,
    scabbard_deg=0.0,
    shell_lift_deg=0.0,
    wing_deg=None,
    sword_drawn=False,
    sh_off=(-3, -13),
    elbow_off=(-8, 2, -8, 0),
    katana_deg=0.0,
    far_sode_deg=None,
    off_hand_on_hilt=False,
    planted_sword=False,
    smear_kind=None,
    smear_sweep=120.0,
    dash_intensity=1.0,
    impact_star=False,
    eye_flare=0,
    sheathe_stage=None,
):
    layers = {k: {} for k in ("far", "wings", "shell", "mid", "near", "glow")}
    waist = (TORSO.pivot[0] + bx, TORSO.pivot[1] + by)

    # 1. Shell / Hind-Wings
    sh_piv = TORSO.xform(SHELL.pivot, at=waist, deg=torso_deg * 0.5)
    if wing_deg is not None:
        SHELL.place(layers["far"], at=(sh_piv[0] + 1, sh_piv[1] - 2), deg=shell_lift_deg)
        layers["wings"] = build_hind_wings(wing_deg, dy=by)
    else:
        SHELL.place(layers["shell"], at=sh_piv, deg=torso_deg * 0.35 + shell_lift_deg)

    mid, near, glow = layers["mid"], layers["near"], layers["glow"]

    # 2. Far Leg
    f_hip = (FAR_HIP_B[0] + bx, FAR_HIP_B[1] + by)
    if kneel_legs:
        f_knee = (OX - 11 + bx, OY - 12)
        f_ank = (OX - 10 + bx, OY - 5)
        FAR_FOOT.place(mid, at=f_ank, deg=2.0)
        FAR_GREAVE.place(mid, at=f_knee, deg=limb_deg(FAR_KNEE_B, FAR_ANKLE_B, f_knee, f_ank))
        FAR_THIGH.place(mid, at=f_hip, deg=limb_deg(FAR_HIP_B, FAR_KNEE_B, f_hip, f_knee))
    else:
        f_ank_want = (FAR_ANKLE_B[0] + bx + far_foot_off[0], FAR_ANKLE_B[1] + far_foot_off[1])
        f_knee, f_ank = solve_ik_clamped(f_hip, f_ank_want, math.dist(FAR_HIP_B, FAR_KNEE_B), math.dist(FAR_KNEE_B, FAR_ANKLE_B), 1.0)
        FAR_FOOT.place(mid, at=f_ank, deg=far_foot_deg)
        FAR_GREAVE.place(mid, at=f_knee, deg=limb_deg(FAR_KNEE_B, FAR_ANKLE_B, f_knee, f_ank))
        FAR_THIGH.place(mid, at=f_hip, deg=limb_deg(FAR_HIP_B, FAR_KNEE_B, f_hip, f_knee))

    # 3. Far Sode
    f_sh = TORSO.xform(FAR_SODE.pivot, at=waist, deg=torso_deg)
    FAR_SODE.place(mid, at=f_sh, deg=torso_deg * 0.8 if far_sode_deg is None else far_sode_deg)

    # 4. Kusazuri & Torso
    KUSA_L.place(mid, at=(KUSA_L.pivot[0] + bx, KUSA_L.pivot[1] + by), deg=kusa_deg)
    KUSA_MID.place(mid, at=(KUSA_MID.pivot[0] + bx, KUSA_MID.pivot[1] + by), deg=kusa_deg * 0.5)
    TORSO.place(mid, at=waist, deg=torso_deg)

    # 5. Near Leg
    n_hip = (NEAR_HIP_B[0] + bx, NEAR_HIP_B[1] + by)
    if kneel_legs:
        n_knee = (OX + 4 + bx, OY - 5)
        n_ank = (OX + 12 + bx, OY - 6)
        NEAR_FOOT.place(mid, at=n_ank, deg=55.0)
        NEAR_GREAVE.place(mid, at=n_knee, deg=limb_deg(NEAR_KNEE_B, NEAR_ANKLE_B, n_knee, n_ank))
        NEAR_THIGH.place(mid, at=n_hip, deg=limb_deg(NEAR_HIP_B, NEAR_KNEE_B, n_hip, n_knee))
    else:
        n_ank_want = (NEAR_ANKLE_B[0] + bx + near_foot_off[0], NEAR_ANKLE_B[1] + near_foot_off[1])
        n_knee, n_ank = solve_ik_clamped(n_hip, n_ank_want, math.dist(NEAR_HIP_B, NEAR_KNEE_B), math.dist(NEAR_KNEE_B, NEAR_ANKLE_B), 1.0)
        NEAR_FOOT.place(mid, at=n_ank, deg=near_foot_deg)
        NEAR_GREAVE.place(mid, at=n_knee, deg=limb_deg(NEAR_KNEE_B, NEAR_ANKLE_B, n_knee, n_ank))
        NEAR_THIGH.place(mid, at=n_hip, deg=limb_deg(NEAR_HIP_B, NEAR_KNEE_B, n_hip, n_knee))

    KUSA_R.place(mid, at=(KUSA_R.pivot[0] + bx, KUSA_R.pivot[1] + by), deg=-kusa_deg * 0.7)

    # 6. Scabbard & Shimenawa Rope + Tassels
    SCABBARD.place(mid, at=(SCABBARD.pivot[0] + bx, SCABBARD.pivot[1] + by), deg=scabbard_deg + torso_deg * 0.25)
    ROPE_KNOT.place(mid, at=(ROPE_KNOT.pivot[0] + bx, ROPE_KNOT.pivot[1] + by), deg=torso_deg * 0.3)
    TASSEL_L.place(mid, at=(TASSEL_L.pivot[0] + bx, TASSEL_L.pivot[1] + by - tassel_lift), deg=tassel_deg)
    TASSEL_R.place(mid, at=(TASSEL_R.pivot[0] + bx, TASSEL_R.pivot[1] + by - tassel_lift), deg=tassel_deg * 0.85)

    # 7. Head & Glowing Eye
    neck = TORSO.xform(HEAD.pivot, at=waist, deg=torso_deg)
    tot_head_deg = torso_deg * 0.65 + head_deg
    HEAD.place(mid, at=neck, deg=tot_head_deg)
    eye_centers = []
    for ep in EYE_PTS:
        ex, ey = HEAD.xform(ep, at=neck, deg=tot_head_deg)
        ix, iy = int(round(ex)), int(round(ey))
        mid[(ix, iy)] = "L"
        glow[(ix, iy)] = "L"
        eye_centers.append((ix, iy))
    if eye_flare > 0 and eye_centers:
        ecx, ecy = eye_centers[1]
        for d in range(1, eye_flare + 1):
            ch = "W" if d <= 2 else "L"
            glow[(ecx + d, ecy)] = ch
            glow[(ecx - min(2, d), ecy)] = "W"

    # 8. Near Sode & Arms / Katana
    n_sh = TORSO.xform(NEAR_SODE.pivot, at=waist, deg=torso_deg)
    tip_pt, hand_pt = P(14, 46), P(8, 42)

    if not sword_drawn and sheathe_stage is None:
        SHEATHED_HILT_BLADE.place(mid, at=(P(16, 45)[0] + bx, P(16, 45)[1] + by), deg=torso_deg * 0.5 + scabbard_deg * 0.5)
        OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=torso_deg * 0.4)
        OFF_HAND.place(mid, at=(OFF_HAND.pivot[0] + bx, OFF_HAND.pivot[1] + by), deg=scabbard_deg * 0.5)
        NEAR_SODE.place(mid, at=n_sh, deg=torso_deg * 0.6)
    elif sheathe_stage is not None:
        # Authentic Noto blade-return along the exact scabbard axis into koiguchi mouth P(24, 49)!
        OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=torso_deg * 0.4)
        OFF_HAND.place(mid, at=(OFF_HAND.pivot[0] + bx, OFF_HAND.pivot[1] + by), deg=scabbard_deg * 0.5)
        NEAR_SODE.place(mid, at=n_sh, deg=torso_deg * 0.6)
        pull = 7 if sheathe_stage == 0 else 3  # extra art px pulled up-left along the scabbard line (-2, -1)
        dx_p, dy_p = -pull, -(pull // 2 + 1)
        # Stamp the user's exact hilt + 3 violet fingers + gold tsuba shifted up-left along the scabbard vector
        hilt_only = PartSprite(extract_box(lambda x, y, c: 36 <= y <= 48 and x <= 14), pivot=P(10, 42))
        hilt_only.place(near, at=(P(10, 42)[0] + bx + dx_p, P(10, 42)[1] + by + dy_p), deg=0.0)
        # Connect right upper arm cleanly from FAR_SODE down to the raised hand
        grip_now = (P(8, 42)[0] + bx + dx_p, P(8, 42)[1] + by + dy_p)
        SWORD_UPPER.place(mid, at=f_sh, deg=limb_deg((0, 0), (-6, 2), f_sh, grip_now))
        # Draw gleaming silver blade sliding smoothly from gold tsuba down-right into the scabbard mouth P(24, 49)!
        tsuba_x, tsuba_y = P(13, 45)[0] + bx + dx_p, P(13, 45)[1] + by + dy_p
        mouth_x, mouth_y = P(24, 50)[0] + bx, P(24, 50)[1] + by
        blade_px = {}
        steps_b = max(1, mouth_x - tsuba_x)
        for s_i in range(0, steps_b + 1):
            t_b = s_i / float(steps_b)
            bx_i = tsuba_x + s_i
            by_i = int(round(tsuba_y + (mouth_y - tsuba_y) * t_b))
            blade_px[(bx_i, by_i - 1)] = "D"
            blade_px[(bx_i, by_i)] = "W" if (sheathe_stage == 0 and 0.2 < t_b < 0.7) else "E"
            blade_px[(bx_i, by_i + 1)] = "E" if t_b < 0.65 else "D"
        near.update(add_outline(blade_px, "0"))
        if sheathe_stage == 0:
            # Tiny koiguchi glint where blade spine slides over the scabbard mouth
            glow[(mouth_x - 1, mouth_y - 1)] = "W"
        hand_pt = grip_now
        tip_pt = (mouth_x, mouth_y)
    else:
        sh_anchor = (waist[0] + sh_off[0], waist[1] + sh_off[1])
        if planted_sword:
            hilt_xy = (OX - 15 + bx, OY - 33)
            planted = build_katana_part(27)
            planted.place(near, at=hilt_xy, deg=-90.0)
            elb = (sh_anchor[0] - 6, sh_anchor[1] + 5)
            SWORD_UPPER.place(near, at=sh_anchor, deg=limb_deg((0, 0), (-6, 2), sh_anchor, elb))
            SWORD_FOREARM.place(near, at=elb, deg=limb_deg((0, 0), (-8, 0), elb, hilt_xy))
            off_elb = (n_sh[0] + 1, n_sh[1] + 9)
            OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=16.0)
            SWORD_FOREARM.place(near, at=off_elb, deg=limb_deg((0, 0), (-8, 0), off_elb, (hilt_xy[0] + 1, hilt_xy[1] - 1)))
            NEAR_SODE.place(near, at=n_sh, deg=torso_deg * 0.7 + 14.0)
            hand_pt = (int(round(hilt_xy[0])), int(round(hilt_xy[1])))
            tip_pt = (int(round(hilt_xy[0])), OY - 2)
        else:
            elb = (sh_anchor[0] + elbow_off[0], sh_anchor[1] + elbow_off[1])
            wrist = (elb[0] + elbow_off[2], elb[1] + elbow_off[3])
            tp = KATANA.xform((-31, -2), at=wrist, deg=katana_deg)
            tip_pt = (int(round(tp[0])), int(round(tp[1])))
            hand_pt = (int(round(wrist[0])), int(round(wrist[1])))

            if smear_kind == "strike":
                draw_tip_locked_crescent(near, glow, center=sh_anchor, wrist_pt=wrist, tip_pt=tip_pt, sweep_deg=smear_sweep, ccw=False)
            elif smear_kind == "rising":
                draw_tip_locked_crescent(near, glow, center=sh_anchor, wrist_pt=wrist, tip_pt=tip_pt, sweep_deg=smear_sweep, ccw=True)
            elif smear_kind == "dash":
                draw_dash_shock_cone(near, glow, tip_pt=tip_pt, wrist_pt=wrist, intensity=dash_intensity)
            elif smear_kind == "postslash":
                draw_postslash_wake(near, glow, tip_pt=tip_pt, wrist_pt=wrist)

            if off_hand_on_hilt:
                pommel_grip = KATANA.xform((5, 0), at=wrist, deg=katana_deg)
                off_elb = (n_sh[0] + 1, n_sh[1] + 9)
                OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=20.0)
                SWORD_FOREARM.place(near, at=off_elb, deg=limb_deg((0, 0), (-8, 0), off_elb, pommel_grip))
            else:
                OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=torso_deg * 0.4 + 8.0)
                OFF_HAND.place(mid, at=(OFF_HAND.pivot[0] + bx, OFF_HAND.pivot[1] + by), deg=scabbard_deg * 0.5)
                NEAR_SODE.place(mid, at=n_sh, deg=torso_deg * 0.7)

            KATANA.place(near, at=wrist, deg=katana_deg)
            SWORD_UPPER.place(near, at=sh_anchor, deg=limb_deg((0, 0), (-6, 1), sh_anchor, elb))
            SWORD_FOREARM.place(near, at=elb, deg=limb_deg((0, 0), (-8, 0), elb, wrist))
            if off_hand_on_hilt:
                NEAR_SODE.place(near, at=n_sh, deg=torso_deg * 0.6 + 10.0)
            if impact_star:
                draw_impact_star(near, glow, tip_pt)

    return layers, {"tip": tip_pt, "hand": hand_pt}


def build_dissolve(kneel_layers, step):
    """6-frame bottom-to-top Fundamental Ruins light dissolution from the kneeling bow."""
    frac = (step + 1) / 6.5
    rng = random.Random(4400 + step * 37)
    out = {k: {} for k in ("far", "wings", "shell", "mid", "near", "glow")}
    # Find vertical span of kneeling figure
    all_ys = [y for k in ("shell", "mid", "near") for (_, y) in kneel_layers[k]]
    y_top, y_bot = min(all_ys), max(all_ys)
    span = max(1, y_bot - y_top)
    cut_y = y_bot - frac * (span + 8)

    for key in ("shell", "mid", "near"):
        src = kneel_layers[key]
        dst = out[key]
        for (x, y), c in src.items():
            # Organic jagged dissolution wave from feet upward
            wave = math.sin(x * 0.45 + step * 1.3) * 2.5
            margin = (y - wave) - cut_y
            if margin < -2.5:
                dst[(x, y)] = c
            elif margin < 0.0:
                dst[(x, y)] = "J" if (x + y + step) % 2 == 0 else "U"
                out["glow"][(x, y)] = "U"
            elif margin < 4.5 and rng.random() < 0.28:
                # Rising luminous ruins motes!
                rise = int(margin * 1.4) + 1 + step
                mx, my = x + rng.choice((-1, 0, 0, 1)), y - rise
                mote_c = "W" if rng.random() < 0.35 else ("U" if rng.random() < 0.6 else "V")
                out["far" if rng.random() < 0.4 else "glow"][(mx, my)] = mote_c
                if mote_c == "W":
                    out["glow"][(mx, my)] = "W"

    if step < 4:
        for (x, y), c in kneel_layers["glow"].items():
            if y < cut_y - 2:
                out["glow"][(x, y)] = c
    return out


def build_all_frames():
    cells = {k: [] for k in ("far", "wings", "shell", "mid", "near", "glow")}
    names = []
    points = []
    offsets = []

    def push(name, layers, pts, off_xy):
        names.append(name)
        points.append(pts)
        offsets.append(off_xy)
        for k in cells:
            cells[k].append(layers[k])

    # 1. Idle (0..5): 6-frame smooth 3+3 breath on the exact 1:1 base model (0.00% loop flicker!)
    idle_breaths = [(0, 0), (0, 0), (-1, 0), (-1, 1), (-1, 1), (0, 1)]
    # Wait: for 0.00% toggle even on tassel_dx, hold tassel_dx for 3 frames too: (0,0), (0,0), (-1,0), (-1,1), (-1,1), (0,1) ->
    # wrap: (0,1) -> (0,0) -> (0,0) holds 0 for 2, wait: 1 -> 1 -> 1 (3 frames!) and 0 -> 0 -> 0 (3 frames!):
    # frames 0,1,2 have tassel_dx=0; frames 3,4,5 have tassel_dx=1!
    # frames 1,2,3 have dy=-1; frames 4,5,0 have dy=0!
    # Check both:
    #   dy:        [0, -1, -1, -1,  0,  0] -> three -1s, three 0s (phase 0)!
    #   tassel_dx: [0,  0,  1,  1,  1,  0] -> three 1s, three 0s (phase-lagged by 1 frame = natural follow-through, ZERO A-B-A toggles!)
    idle_dy = [0, -1, -1, -1, 0, 0]
    idle_tx = [0, 0, 1, 1, 1, 0]
    for i in range(6):
        ly, pt = build_idle_breath(idle_dy[i], idle_tx[i])
        push(f"idle{i}", ly, pt, (0, idle_dy[i]))

    # 2. Walk (6..13): 8-frame planted-foot samurai stride (WalkStep = 6 game px = 3 art px per frame)
    # Piecewise-linear planted foot travel (-6..+6 art px while on ground, lifted arc on return!)
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0
        # Near leg phase a, Far leg phase a + pi
        s_n = math.sin(a)
        c_n = math.cos(a)
        s_f = -s_n
        c_f = -c_n
        f_dx = int(round(5.0 * s_f))
        n_dx = int(round(5.0 * s_n))
        f_lift = int(round(-3.2 * max(0.0, c_f))) + 2
        n_lift = int(round(-3.2 * max(0.0, c_n)))
        by = -1 if i in (1, 2, 5, 6) else 0
        torso_d = -2.5 + 2.0 * s_n
        ly, pt = build_pose(
            bx=0, by=by,
            torso_deg=torso_d,
            head_deg=-torso_d * 0.4,
            far_foot_off=(f_dx, f_lift),
            far_foot_deg=-8.0 * max(0.0, c_f),
            near_foot_off=(n_dx, n_lift),
            near_foot_deg=10.0 * max(0.0, c_n),
            tassel_deg=11.0 * math.sin(a - 0.7),
            kusa_deg=7.0 * s_n,
            scabbard_deg=3.5 * math.sin(a - 0.5),
        )
        push(f"walk{i}", ly, pt, (0, by))

    # 3. Hover (14..19): 6-frame hind-wing flight cycle under lifted dark-violet elytra carapace
    wing_angles = [-38.0, -20.0, 2.0, 12.0, -6.0, -26.0]
    shell_lifts = [-35.0, -33.0, -30.0, -29.0, -31.0, -34.0]
    hover_by = [-3, -4, -4, -3, -2, -2]
    hover_tassel = [10.0, 13.0, 15.0, 12.0, 9.0, 8.0]
    for i in range(6):
        by = hover_by[i]
        ly, pt = build_pose(
            bx=0, by=by,
            torso_deg=-3.5,
            head_deg=2.5,
            far_foot_off=(-1, -2), far_foot_deg=13.0,
            near_foot_off=(1, -3), near_foot_deg=15.0,
            tassel_deg=hover_tassel[i],
            kusa_deg=6.0,
            scabbard_deg=5.0,
            shell_lift_deg=shell_lifts[i],
            wing_deg=wing_angles[i],
        )
        push(f"hover{i}", ly, pt, (0, by))

    # 4. Crouch (20..21): 2-frame deep coiled iaido battoujutsu stance (dodge & ZCharge)
    for i, (by, td, ef) in enumerate(((4, -12.0, 2), (6, -15.0, 4))):
        ly, pt = build_pose(
            bx=-2, by=by,
            torso_deg=td, head_deg=8.0,
            far_foot_off=(-4, 2), near_foot_off=(4, 0),
            scabbard_deg=11.0, tassel_deg=15.0 + i * 3.0, kusa_deg=11.0,
            eye_flare=ef,
        )
        push(f"crouch{i}", ly, pt, (-2, by))

    # 5. Guard (22..23): 2-frame commanding two-handed samurai parry guard
    for i, (by, kd) in enumerate(((2, 68.0), (3, 65.0))):
        ly, pt = build_pose(
            bx=0, by=by,
            torso_deg=-4.0, head_deg=3.0,
            far_foot_off=(-2, 2), near_foot_off=(3, 0),
            sword_drawn=True, off_hand_on_hilt=True,
            elbow_off=(-7, 2, -6, -5), katana_deg=kd,
            tassel_deg=5.0 + i * 2.0,
        )
        push(f"guard{i}", ly, pt, (0, by))

    # 6. Windup (24..25): 2-frame high Jodan overhead samurai coil -> pre-strike eye-glint apex!
    ly, pt = build_pose(
        bx=1, by=1,
        torso_deg=6.0, head_deg=-4.0,
        far_foot_off=(-2, 1), near_foot_off=(3, 0),
        sword_drawn=True, off_hand_on_hilt=True,
        far_sode_deg=-20.0, sh_off=(-4, -14),
        elbow_off=(-3, -7, -2, -6), katana_deg=118.0,
        tassel_deg=-12.0, kusa_deg=-6.0,
    )
    push("windup0", ly, pt, (1, 1))

    ly, pt = build_pose(
        bx=2, by=1,
        torso_deg=9.0, head_deg=-6.0,
        far_foot_off=(-3, 0), near_foot_off=(4, 0),
        sword_drawn=True, off_hand_on_hilt=True,
        far_sode_deg=-26.0, sh_off=(-4, -15),
        elbow_off=(-2, -8, -1, -7), katana_deg=135.0,
        tassel_deg=-18.0, kusa_deg=-9.0, eye_flare=3,
    )
    push("windup1", ly, pt, (2, 1))

    # 7. Strike (26..27) + Follow (28):
    #    26 = STRIKE IMPACT FRAME (massive 124-deg razor-white/violet crescent smear + blade-tip star + blazing eye streak!)
    #    27 = Strike Settle (residual 44-deg forward wake as smear dissipates!)
    #    28 = Follow (clean extended samurai follow-through hold!)
    ly, pt = build_pose(
        bx=-4, by=4,
        torso_deg=-15.0, head_deg=7.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True, elbow_off=(-9, 1, -9, 2), katana_deg=-10.0,
        tassel_deg=25.0, kusa_deg=14.0, scabbard_deg=12.0,
        eye_flare=5, impact_star=True,
        smear_kind="strike", smear_sweep=124.0,
    )
    push("strike0", ly, pt, (-4, 4))

    ly, pt = build_pose(
        bx=-4, by=4,
        torso_deg=-14.0, head_deg=6.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True, elbow_off=(-9, 2, -9, 3), katana_deg=-13.0,
        tassel_deg=20.0, kusa_deg=11.0, scabbard_deg=10.0,
        eye_flare=2,
        smear_kind="strike", smear_sweep=44.0,
    )
    push("strike1", ly, pt, (-4, 4))

    ly, pt = build_pose(
        bx=-3, by=3,
        torso_deg=-12.0, head_deg=5.0,
        far_foot_off=(-4, 2), near_foot_off=(4, 0),
        sword_drawn=True, elbow_off=(-9, 2, -9, 3), katana_deg=-15.0,
        tassel_deg=12.0, kusa_deg=8.0, scabbard_deg=8.0,
    )
    push("follow", ly, pt, (-3, 3))

    # 8. Rising (29..30):
    #    29 = RISING IMPACT FRAME (upward reverse-kesa crescent smear sweeping from floor to high tip + impact star!)
    #    30 = Rising Apex Hold (residual uppercut wake at high guard!)
    ly, pt = build_pose(
        bx=-3, by=1,
        torso_deg=6.0, head_deg=-8.0,
        far_foot_off=(-4, 2), near_foot_off=(4, 0),
        sword_drawn=True, far_sode_deg=-22.0,
        elbow_off=(-8, -5, -8, -7), katana_deg=52.0,
        tassel_deg=-18.0, kusa_deg=-10.0, scabbard_deg=-8.0,
        eye_flare=4, impact_star=True,
        smear_kind="rising", smear_sweep=114.0,
    )
    push("rising0", ly, pt, (-3, 1))

    ly, pt = build_pose(
        bx=-2, by=1,
        torso_deg=5.0, head_deg=-6.0,
        far_foot_off=(-3, 2), near_foot_off=(3, 0),
        sword_drawn=True, far_sode_deg=-20.0,
        elbow_off=(-8, -6, -7, -7), katana_deg=58.0,
        tassel_deg=-12.0, kusa_deg=-7.0, scabbard_deg=-6.0,
        smear_kind="rising", smear_sweep=38.0,
    )
    push("rising1", ly, pt, (-2, 1))

    # 9. Dash (31..32):
    #    31 = DASH LAUNCH IMPACT FRAME (supersonic V-shock cone + tip star + blazing 6-px eye streak!)
    #    32 = Streamlined Supersonic Blitz Lunge!
    ly, pt = build_pose(
        bx=-6, by=5,
        torso_deg=-20.0, head_deg=6.0,
        far_foot_off=(-4, 1), near_foot_off=(6, -1), near_foot_deg=14.0,
        sword_drawn=True, elbow_off=(-10, 1, -10, 0), katana_deg=2.0,
        tassel_deg=28.0, kusa_deg=15.0, scabbard_deg=14.0,
        eye_flare=6, impact_star=True,
        smear_kind="dash", dash_intensity=1.0,
    )
    push("dash0", ly, pt, (-6, 5))

    ly, pt = build_pose(
        bx=-6, by=5,
        torso_deg=-19.0, head_deg=5.0,
        far_foot_off=(-4, 1), near_foot_off=(6, -1), near_foot_deg=14.0,
        sword_drawn=True, elbow_off=(-10, 1, -10, 0), katana_deg=1.0,
        tassel_deg=24.0, kusa_deg=14.0, scabbard_deg=13.0,
        eye_flare=3,
        smear_kind="dash", dash_intensity=0.55,
    )
    push("dash1", ly, pt, (-6, 5))

    # 10. PostSlash (33..34):
    #     33 = ANIME BLINK FINISH IMPACT (horizontal cut-line wake + gleaming blade-tip star!)
    #     34 = Iconic still low samurai hold before noto sheathing!
    ly, pt = build_pose(
        bx=-5, by=5,
        torso_deg=-15.0, head_deg=7.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True, elbow_off=(-9, 3, -9, 3), katana_deg=-14.0,
        tassel_deg=16.0, kusa_deg=12.0, scabbard_deg=10.0,
        eye_flare=5, impact_star=True,
        smear_kind="postslash",
    )
    push("postslash0", ly, pt, (-5, 5))

    ly, pt = build_pose(
        bx=-4, by=5,
        torso_deg=-14.0, head_deg=6.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True, elbow_off=(-9, 3, -9, 3), katana_deg=-14.0,
        tassel_deg=8.0, kusa_deg=9.0, scabbard_deg=9.0,
    )
    push("postslash1", ly, pt, (-4, 5))

    # 11. Sheathe (35..36): 2-frame smooth Noto blade return into scabbard mouth
    for i, by in enumerate((3, 1)):
        ly, pt = build_pose(
            bx=-2 + i, by=by,
            torso_deg=-6.0 + i * 3.0, head_deg=4.0 - i * 2.0,
            far_foot_off=(-2 + i, 2), near_foot_off=(2 - i, 0),
            tassel_deg=6.0 - i * 3.0, kusa_deg=4.0 - i * 2.0, scabbard_deg=6.0 - i * 3.0,
            sheathe_stage=i,
        )
        push(f"sheathe{i}", ly, pt, (-2 + i, by))

    # 12. Charge (37..38): 2-frame vertical two-handed sword focus behind the hex-aether shield
    for i, (by, lift, ef) in enumerate(((2, 1, 2), (3, 2, 4))):
        ly, pt = build_pose(
            bx=0, by=by,
            torso_deg=0.0, head_deg=4.0,
            far_foot_off=(-2, 2), near_foot_off=(2, 0),
            sword_drawn=True, off_hand_on_hilt=True,
            elbow_off=(-5, 2, -4, -6), katana_deg=88.0,
            tassel_lift=lift, tassel_deg=6.0 + i * 3.0,
            eye_flare=ef,
        )
        push(f"charge{i}", ly, pt, (0, by))

    # 13. Stun (39..40): 2-frame heavy staggered hunch leaning on planted katana after shield break
    for i, (by, hd) in enumerate(((5, 14.0), (7, 17.0))):
        ly, pt = build_pose(
            bx=-1, by=by,
            torso_deg=-13.0 - i * 2.0, head_deg=hd,
            far_foot_off=(-3, 2), near_foot_off=(3, 0),
            sword_drawn=True, planted_sword=True,
            tassel_deg=8.0, kusa_deg=7.0, scabbard_deg=11.0,
        )
        push(f"stun{i}", ly, pt, (-1, by))

    # 14. Kneel (41) + Dissolve (42..47): honorable one-knee samurai bow on planted katana -> 6-frame light dissolve
    kneel_ly, kneel_pt = build_pose(
        bx=-1, by=11,
        torso_deg=-10.0, head_deg=18.0,
        kneel_legs=True,
        sword_drawn=True, planted_sword=True,
        tassel_deg=6.0, scabbard_deg=13.0,
    )
    push("kneel", kneel_ly, kneel_pt, (-1, 11))

    for s in range(6):
        d_ly = build_dissolve(kneel_ly, s)
        push(f"dissolve{s}", d_ly, kneel_pt, (-1, 11))

    assert len(names) == 48, f"Expected 48 frames, got {len(names)}"
    return cells, names, points, offsets


# ---------------------------------------------------------------------------------------------------------------------
# Companion Sprites: Slash Wave (40x72), Rift (76x180), Shield (156x200), Gleam (22x22), Boss Head Icon, Bag, Sigil
# ---------------------------------------------------------------------------------------------------------------------
def slash_wave_frames():
    """3 frames of 20 x 36 art px (40 x 72 game px, flying +X right to match Projectile.rotation)."""
    w, h = 20, 36
    frames = []
    for f in range(3):
        g = {}
        for y in range(1, h - 1):
            v = (y - (h - 1) * 0.5) / ((h - 1) * 0.5)  # -1..+1
            if abs(v) > 0.96:
                continue
            front = 16.5 - 8.5 * (v * v)
            thick = (6.2 - 4.8 * (v * v)) + 0.4 * math.sin(y * 0.7 + f * 2.1)
            back = front - max(1.2, thick)
            for x in range(0, w):
                if back <= x <= front:
                    u = (x - back) / max(1.0, front - back)
                    if u > 0.76:
                        ch = "W"
                    elif u > 0.50:
                        ch = "E"
                    elif u > 0.25:
                        ch = "J" if (y + f) % 3 != 0 else "U"
                    else:
                        ch = "V"
                    g[(x, y)] = ch
            # Trailing energy sparks shifting per frame
            if abs(v) < 0.78 and (y + f * 2) % 5 == 0:
                sx = max(1, int(round(back)) - 2 - (y + f) % 2)
                g[(sx, y)] = "U" if (y + f) % 2 == 0 else "V"
        frames.append(add_outline(clean_orphans(g), "0"))
    return frames, (w, h)


def rift_frames():
    """11 frames of 38 x 90 art px (76 x 180 game px -> 76 x 2000 strip <= 2048): towering Fundamental Ruins portal."""
    w, h = 38, 90
    cx, cy = w * 0.5 - 0.5, h * 0.5 - 0.5
    frames = []
    for f in range(11):
        if f < 4:
            open_k = (f + 1) / 4.0
        elif f < 8:
            open_k = 1.0
        else:
            open_k = max(0.18, (11 - f) / 4.0)
        phase = f * 0.85
        g = {}
        half_h = 41.0 * min(1.0, 0.35 + 0.65 * open_k)
        for y in range(2, h - 2):
            v = (y - cy) / max(1.0, half_h)
            if abs(v) >= 1.0:
                continue
            jag = 1.6 * math.sin(y * 0.32 + phase) + 0.9 * math.cos(y * 0.71 - phase * 1.3)
            half_w = (13.5 * open_k) * ((1.0 - v * v) ** 0.58) + jag * 0.45 * open_k
            if half_w < 0.8:
                continue
            for x in range(1, w - 1):
                dx = abs(x - cx + jag * 0.35)
                if dx <= half_w:
                    u = dx / max(1.0, half_w)  # 0 at slit core -> 1 at outer rim
                    if u < 0.22 * open_k:
                        ch = "W"
                    elif u < 0.44:
                        ch = "U" if (x + y + f) % 4 != 0 else "H"
                    elif u < 0.68:
                        ch = "V" if (y + f) % 3 != 0 else "G"
                    elif u < 0.88:
                        ch = "2"
                    else:
                        ch = "1"
                    g[(x, y)] = ch
        frames.append(add_outline(clean_orphans(g), "0"))
    return frames, (w, h)


def shield_frames():
    """6 frames of 78 x 100 art px (156 x 200 game px): hex-lattice ward bubble enclosing full 106 x 168 Bezorro.
    Drawn additively in C# (Color(255,255,255,0) * pulse), so transparent interior stays clear and hex lines/rim glow!
    """
    w, h = 78, 100
    cx, cy = (w - 1) * 0.5, (h - 1) * 0.5
    rx, ry = 36.0, 47.0
    frames = []
    # Deterministic crack polylines for frames 4 (<67%) and 5 (<34%)
    crack_seeds = [
        [(-0.55, -0.35), (-0.20, -0.15), (0.08, -0.25), (0.42, -0.05)],
        [(-0.45, 0.28), (-0.12, 0.14), (0.18, 0.32), (0.50, 0.18)],
        [(0.05, -0.68), (-0.08, -0.32), (-0.20, -0.15)],
        [(-0.12, 0.14), (0.04, 0.55), (-0.06, 0.78)],
        [(-0.68, 0.02), (-0.34, -0.02), (-0.20, -0.15)],
        [(0.18, 0.32), (0.35, 0.62)],
    ]

    def dist_seg(px, py, ax, ay, bx, by):
        abx, aby = bx - ax, by - ay
        L2 = abx * abx + aby * aby
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / L2))
        return math.hypot(px - (ax + abx * t), py - (ay + aby * t))

    for f in range(6):
        g = {}
        shimmer_y = -0.7 + (f % 4) * 0.46
        active_cracks = crack_seeds[:3] if f == 4 else (crack_seeds if f == 5 else [])
        for y in range(1, h - 1):
            ny = (y - cy) / ry
            for x in range(1, w - 1):
                nx = (x - cx) / rx
                r = math.hypot(nx, ny)
                if r > 1.0:
                    continue
                # Outer double-layered ward shell rim
                if r >= 0.90:
                    band = abs(ny - shimmer_y) < 0.22
                    if r >= 0.96:
                        g[(x, y)] = "2"
                    elif r >= 0.93:
                        g[(x, y)] = "W" if band else "U"
                    else:
                        g[(x, y)] = "V" if not band else "J"
                    continue
                # Hexagonal rune lattice lines inside dome
                hx_u = x * 0.22
                hy_u = y * 0.19 + (0.5 if int(math.floor(hx_u)) % 2 else 0.0)
                fx = abs(hx_u - round(hx_u))
                fy = abs(hy_u - round(hy_u))
                on_hex = (fx < 0.09 or fy < 0.09) and r > 0.42
                if on_hex:
                    band = abs(ny - shimmer_y) < 0.18
                    g[(x, y)] = "J" if band else ("3" if r > 0.68 else "1")
                # Fracture cracks on frames 4 and 5
                if active_cracks and r < 0.93:
                    for poly in active_cracks:
                        for i in range(1, len(poly)):
                            d = dist_seg(nx, ny, poly[i - 1][0], poly[i - 1][1], poly[i][0], poly[i][1])
                            if d < (0.028 if f == 5 else 0.022):
                                g[(x, y)] = "W" if d < 0.015 else "L"
                                break
        frames.append(g)
    return frames, (w, h)


def gleam_frames():
    """4 frames of 11 x 11 art px (22 x 22 game px) anime diamond glint."""
    s = 11
    c = 5
    radii = [(3, 2), (5, 4), (4, 3), (2, 1)]
    frames = []
    for rx, ry in radii:
        g = {}
        for d in range(-rx, rx + 1):
            g[(c + d, c)] = "W" if abs(d) <= rx // 2 else "L"
            g[(c, c + d)] = "W" if abs(d) <= rx // 2 else "L"
        for dx in range(-ry, ry + 1):
            for dy in range(-ry, ry + 1):
                if abs(dx) + abs(dy) <= ry:
                    if (c + dx, c + dy) not in g:
                        g[(c + dx, c + dy)] = "W" if abs(dx) + abs(dy) <= 1 else "U"
        frames.append(g)
    return frames, (s, s)


HEAD_ICON_ROWS = (
    "..00........000..",
    ".0660......06620.",
    "06620..00..05220.",
    "02250.0DL0.02220.",
    "0225500BB00220DD0",
    ".022555005520DLD0",
    "..0225555520DBB0.",
    "...022255220DDD0.",
    "....0222220BDD0..",
    ".....009200DLB0..",
    "......0900LL00...",
    "......00900020...",
    "......00BBBB90...",
    ".......099990....",
    "........0000.....",
)

BAG_ROWS = (
    ".....00..00.....",
    "....05200250....",
    "....025KK520....",
    "...000LLLL000...",
    "..022200002220..",
    ".025522FF225520.",
    ".0252FFHHFF2520.",
    "0222FHHHHHHF2220",
    "022FHHLLLLHHF220",
    "022FHHL00LHHF220",
    "0122FHHLLHHF2210",
    ".0122FFFFFF2210.",
    ".01122222222110.",
    "..001112211100..",
    "....00000000....",
)

SIGIL_ROWS = (
    "......0000......",
    ".....024420.....",
    "....02455420....",
    "...0245UU5420...",
    "..0245UWWU5420..",
    "..024UW00WU420..",
    ".0245UWLLWU5420.",
    ".0245UWWWWU5420.",
    ".02445UUUU54420.",
    "..024455554420..",
    "..022444444220..",
    "...0122222210...",
    "....01111110....",
    ".....000000.....",
)


# ---------------------------------------------------------------------------------------------------------------------
# Rendering, RigData writer, & contact preview
# ---------------------------------------------------------------------------------------------------------------------
def render_cell(g, w=CELL, h=CELL, scale=2):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for (x, y), c in g.items():
        if 0 <= x < w and 0 <= y < h:
            px[x, y] = PAL[c] + (255,)
    return im.resize((w * scale, h * scale), Image.NEAREST) if scale > 1 else im


def grid_sheet(cell_imgs, cols=COLUMNS, pad=PAD):
    n = len(cell_imgs)
    rows = (n + cols - 1) // cols
    cw, ch = cell_imgs[0].size
    out = Image.new("RGBA", (cols * cw + (cols - 1) * pad, rows * ch + (rows - 1) * pad), (0, 0, 0, 0))
    for i, im in enumerate(cell_imgs):
        c, r = i % cols, i // cols
        out.paste(im, (c * (cw + pad), r * (ch + pad)))
    return out


def strip_sheet(frames_g, size, gap=PAD, scale=2):
    w, h = size
    out = Image.new("RGBA", (w * scale, len(frames_g) * (h * scale + gap) - gap), (0, 0, 0, 0))
    for i, g in enumerate(frames_g):
        out.paste(render_cell(g, w, h, scale), (0, i * (h * scale + gap)))
    return out


def save_png(img, rel):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)


def write_rig(names, points, offsets):
    def idx(n):
        return names.index(n)

    def pt_game(n, key):
        x, y = points[idx(n)][key]
        return (x - OX) * 2, (y - OY) * 2

    ex, ey = (EYE_PTS[1][0] - OX) * 2, (EYE_PTS[1][1] - OY) * 2
    lines = [
        "// Generated by art/bosses/bezorro/make_bezorro_art.py: do not edit (0.44.1, 2026-12-15).",
        "namespace Cogpunk.Content.Bosses.Bezorro",
        "{",
        "\t/// <summary>Bezorro's grid sheets (game px, facing left): far (the lifted shell), wings (dual veined hind-wings),",
        "\t/// shell (closed carapace), middle (articulated samurai body), near (drawn sword arm & impact smears), glow (eye &",
        "\t/// flash highlights); equal square cells in <see cref=\"Columns\"/> columns, 2 px apart; the origin is the ground",
        "\t/// under the body's middle. Points are from the origin, facing left.</summary>",
        "\tpublic static class BezorroRigData",
        "\t{",
        "\t\tpublic const int Cell = %d, CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d, Padding = %d;" % (
            CELL * 2, CELL * 2, CELL * 2, OX * 2, OY * 2, len(names), COLUMNS, PAD),
        "\t\tpublic const int Idle = %d, IdleFrames = 6, Walk = %d, WalkFrames = 8, Hover = %d, HoverFrames = 6;" % (
            idx("idle0"), idx("walk0"), idx("hover0")),
        "\t\tpublic const int Crouch = %d, Guard = %d, Windup = %d, Strike = %d, Follow = %d, Rising = %d, Dash = %d;" % (
            idx("crouch0"), idx("guard0"), idx("windup0"), idx("strike0"), idx("follow"), idx("rising0"), idx("dash0")),
        "\t\tpublic const int PostSlash = %d, Sheathe = %d, Charge = %d, Stun = %d, Kneel = %d, Dissolve = %d, DissolveFrames = 6;" % (
            idx("postslash0"), idx("sheathe0"), idx("charge0"), idx("stun0"), idx("kneel"), idx("dissolve0")),
        "\t\t/// <summary>Game px the body moves per walk frame (planted 1:1 stride: 3 art px = 6 game px).</summary>",
        "\t\tpublic const int WalkStep = 6;",
    ]
    for frame_name, prefix in (
        ("strike0", "Strike"),
        ("rising0", "Rising"),
        ("dash0", "Dash"),
        ("postslash0", "PostSlash"),
        ("guard0", "Guard"),
        ("charge0", "Charge"),
        ("windup1", "Windup"),
    ):
        tx, ty = pt_game(frame_name, "tip")
        hx, hy = pt_game(frame_name, "hand")
        lines.append("\t\tpublic const int %sTipX = %d, %sTipY = %d, %sHandX = %d, %sHandY = %d;" % (
            prefix, tx, prefix, ty, prefix, hx, prefix, hy))

    lines += [
        "\t\t/// <summary>Each frame's body offset from the base pose (game px, facing left): the flight's shell and wings follow it.</summary>",
        "\t\tpublic static readonly sbyte[] BodyX = { %s };" % ", ".join(str(o[0] * 2) for o in offsets),
        "\t\tpublic static readonly sbyte[] BodyY = { %s };" % ", ".join(str(o[1] * 2) for o in offsets),
        "\t\t/// <summary>The fierce eye (idle), and the armored body's hurtbox (excluding horns and outstretched blade).</summary>",
        "\t\tpublic const int EyeX = %d, EyeY = %d;" % (ex, ey),
        "\t\tpublic const int BodyWidth = 48, BodyHeight = 114;",
        "\t}",
        "}",
    ]
    with open(os.path.join(ROOT, RIG_PATH), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def compose_preview_frame(cells, i, airborne=False):
    im = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    if airborne:
        im.alpha_composite(render_cell(cells["far"][i], scale=1))
        w = render_cell(cells["wings"][i], scale=1)
        w.putalpha(w.getchannel("A").point(lambda a: int(a * WING_OPACITY)))
        im.alpha_composite(w)
    else:
        im.alpha_composite(render_cell(cells["shell"][i], scale=1))
        if i >= 42:
            im.alpha_composite(render_cell(cells["far"][i], scale=1))
    for k in ("mid", "glow", "near"):
        im.alpha_composite(render_cell(cells[k][i], scale=1))
    return im


def save_contact(cells, names, out_file, scale=2):
    cols = 8
    rows = (len(names) + cols - 1) // cols
    cw = CELL * scale
    sheet = Image.new("RGBA", (cols * (cw + 6) + 6, rows * (cw + 18) + 6), (28, 30, 38, 255))
    d = ImageDraw.Draw(sheet)
    for i, nm in enumerate(names):
        air = nm.startswith("hover")
        im = compose_preview_frame(cells, i, airborne=air)
        bb = im.getchannel("A").getbbox()
        if bb is not None:
            assert bb[0] >= 2 and bb[1] >= 2 and bb[2] <= CELL - 2 and bb[3] <= CELL - 2, (
                f"Frame {i} ({nm}) too close to cell edge: {bb}"
            )
        x = 6 + (i % cols) * (cw + 6)
        y = 6 + (i // cols) * (cw + 18)
        bgc = (54, 58, 76, 255) if (i // cols) % 2 == 0 else (168, 180, 198, 255)
        tile = Image.new("RGBA", (cw, cw), bgc)
        ImageDraw.Draw(tile).line([(0, OY * scale), (cw, OY * scale)], fill=(96, 104, 130, 255))
        tile.alpha_composite(im.resize((cw, cw), Image.NEAREST))
        sheet.alpha_composite(tile, (x, y + 14))
        d.text((x + 2, y + 1), f"{i:02d} {nm}", fill=(255, 230, 125, 255))
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    sheet.convert("RGB").save(out_file)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", default=None, help="Directory to write 48-frame contact sheet")
    args = ap.parse_args()

    cells, names, points, offsets = build_all_frames()
    for key, suffix in (("mid", ""), ("far", "_Far"), ("wings", "_Wings"), ("shell", "_Shell"), ("near", "_Near"), ("glow", "_Glow")):
        rendered = [render_cell(c, CELL, CELL, scale=2) for c in cells[key]]
        sheet = grid_sheet(rendered, cols=COLUMNS, pad=PAD)
        assert sheet.width <= 2048 and sheet.height <= 2048 and sheet.width % 2 == 0 and sheet.height % 2 == 0, (
            f"Invalid sheet size {sheet.size}"
        )
        save_png(sheet, OUT + "Bezorro" + suffix + ".png")

    write_rig(names, points, offsets)

    waves, ws = slash_wave_frames()
    save_png(strip_sheet(waves, ws), OUT + "Projectiles/BezorroSlash.png")

    rifts, rs = rift_frames()
    save_png(strip_sheet(rifts, rs), OUT + "BezorroRift.png")

    shields, ss = shield_frames()
    save_png(strip_sheet(shields, ss), OUT + "BezorroShield.png")

    gleams, gs = gleam_frames()
    save_png(strip_sheet(gleams, gs), OUT + "BezorroGleam.png")

    save_png(render_cell(grid_from_rows(HEAD_ICON_ROWS), len(HEAD_ICON_ROWS[0]), len(HEAD_ICON_ROWS), scale=2), OUT + "Bezorro_Head_Boss.png")
    save_png(render_cell(grid_from_rows(BAG_ROWS), len(BAG_ROWS[0]), len(BAG_ROWS), scale=2), OUT + "Items/BezorroBag.png")
    save_png(render_cell(grid_from_rows(SIGIL_ROWS), len(SIGIL_ROWS[0]), len(SIGIL_ROWS), scale=2), OUT + "Items/RiftSigil.png")

    print(f"Bezorro: generated {len(names)} frames, cell {CELL * 2}x{CELL * 2} game px ({COLUMNS} cols -> {COLUMNS * (CELL * 2 + PAD) - PAD}x{((len(names) + COLUMNS - 1) // COLUMNS) * (CELL * 2 + PAD) - PAD}).")
    if args.preview:
        out_c = os.path.join(args.preview, "bezorro_contact_48.png")
        save_contact(cells, names, out_c)
        print("Saved preview contact sheet:", out_c)


if __name__ == "__main__":
    main()
