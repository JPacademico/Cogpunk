"""Art generator for Bezorro, Guardian of the Fundamental Stone (0.44.2, 2026-12-16; 0.55.2, 2026-12-17: the far sode keeps
one place in every pose and is never covered, the sword arm hangs from it, and the thrust and blink-cut hold show a
longer blade; the 0.44.2 generator is kept in previous/make_bezorro_art_2026-12-17_v3.py).

Reconstructs the user's pixel-art base design at true 1:1 native pixel resolution (53 x 84 art px -> 106 x 168 game px,
facing left per D4 rule 8, using only colours from art/palettes/cogpunk.gpl) and rigs all anatomical parts across six
aligned multiplane grid sheets (140 x 140 art px -> 280 x 280 game px, 49 frames in 7 columns -> 1972 x 1972 px):
  - Bezorro_Far.png    : lifted dark-violet elytra carapace during flight/flying-dodge (and rising dissolve motes)
  - Bezorro_Wings.png  : slender 3.6:1 rhino-beetle veined hind-wings (4-frame rapid buzz, WingOpacity = 0.62 in C#)
  - Bezorro_Shell.png  : closed elytra carapace when grounded
  - Bezorro.png        : articulated samurai body with full-body weight transfer, torso leaning, clamped 2-bone IK legs,
                         counter-swinging shoulders & scabbard, and phase-lagged kusazuri tassets & shimenawa tassels
  - Bezorro_Near.png   : clamped 2-bone IK armored sword arm (solid capsule + elbow cop + vambrace + gauntlet + sode),
                         full-scale katana, and diagonal bottom->up iaido sheath-draw slashes & impact smear arcs
  - Bezorro_Glow.png   : glowing fierce yellow eye, impact eye-glint trails, slash smear highlights, and dissolve embers

Enforces an automated connected-component check across every non-dissolve frame (including +-1 art px parallax shifts)
to guarantee zero floaty or disconnected limbs.

Companion sprites: the slash wave, the rift, the shield, the gleam, the boss head icon, the bag, the sigil, and (0.46.0) the
marked dashes' numbered marks (BezorroMark.png: an enso ring stamped in, steady and hot, and the digits 1-4).

Run from repo root:
    python -P art/bosses/bezorro/make_bezorro_art.py [--preview FOLDER] [--marks-only]
"""
from collections import deque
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
OX, OY = 84, 122  # (0.55.2) 76 -> 84: room in front for the forward poses' longer blade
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
# Edge-preserving Scale3x (EPX 3x) part rotator, solid capsule limbs, & 2-bone clamped IK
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


def draw_armored_capsule(a, b, radius, ramp):
    """
    Draws a gap-proof shaded armored limb segment from joint a -> joint b with solid circular endcaps.
    ramp = (top_light, mid_tone, bot_dark, cuff_trim)
    """
    ax, ay = a
    bx, by = b
    abx, aby = bx - ax, by - ay
    L2 = abx * abx + aby * aby
    L = math.sqrt(L2) if L2 > 1e-5 else 1.0
    # Perpendicular normal pointing generally upward (smaller Y) for consistent top-lit shading
    nx, ny = -aby / L, abx / L
    if ny > 0:
        nx, ny = -nx, -ny
    x0 = int(math.floor(min(ax, bx) - radius - 1))
    x1 = int(math.ceil(max(ax, bx) + radius + 1))
    y0 = int(math.floor(min(ay, by) - radius - 1))
    y1 = int(math.ceil(max(ay, by) + radius + 1))
    px = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = 0.0 if L2 < 1e-5 else max(0.0, min(1.0, ((x - ax) * abx + (y - ay) * aby) / L2))
            cx, cy = ax + abx * t, ay + aby * t
            d = math.hypot(x - cx, y - cy)
            if d <= radius:
                if t > 0.78 and len(ramp) >= 4:
                    ch = ramp[3]
                else:
                    lit = (x - cx) * nx + (y - cy) * ny
                    if lit > radius * 0.25:
                        ch = ramp[0]
                    elif lit > -radius * 0.35:
                        ch = ramp[1]
                    else:
                        ch = ramp[2]
                px[(x, y)] = ch
    return px


def draw_arm_chain(arm_dst, mid_dst, shoulder, wrist_want, L1=8.5, L2=8.5, bend_sign=-1.0, sode_part=None, sode_deg=0.0):
    """
    Gap-proof 2-bone IK samurai arm chain:
      - Anchors a 3-px dark socket bridge onto mid_dst so +-1 art px nearShift parallax never detaches shoulder from chest!
      - Renders upper armored sleeve + round silver elbow cop + sculpted teal vambrace + 3-fingered violet gauntlet
        as one unified outlined arm silhouette on arm_dst!
      - Optionally stamps the articulating sode pauldron right over the shoulder joint on arm_dst!
    Returns (elbow_xy, clamped_wrist_xy).
    """
    elbow, wrist = solve_ik_clamped(shoulder, wrist_want, L1, L2, bend_sign=bend_sign)
    # Socket bridge on _Mid behind the shoulder so parallax shift never opens a 1-px gap
    sx_i, sy_i = int(round(shoulder[0])), int(round(shoulder[1]))
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if dx * dx + dy * dy <= 5 and (sx_i + dx, sy_i + dy) not in mid_dst:
                mid_dst[(sx_i + dx, sy_i + dy)] = "8" if dy < 0 else "1"

    limb_px = {}
    # 1. Upper arm (chitin mail + teal plate)
    limb_px.update(draw_armored_capsule(shoulder, elbow, radius=2.45, ramp=("H", "G", "1", "D")))
    # 2. Forearm vambrace (kote)
    limb_px.update(draw_armored_capsule(elbow, wrist, radius=2.25, ramp=("H", "G", "F", "D")))
    # 3. Elbow cop highlight
    ex_i, ey_i = int(round(elbow[0])), int(round(elbow[1]))
    for dx, dy, ch in ((0, -1, "D"), (0, 0, "H"), (1, 0, "D"), (0, 1, "F")):
        limb_px[(ex_i + dx, ey_i + dy)] = ch
    # 4. 3-fingered violet chitin gauntlet wrapped around wrist
    wx_i, wy_i = int(round(wrist[0])), int(round(wrist[1]))
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if abs(dx) + abs(dy) <= 3:
                limb_px[(wx_i + dx, wy_i + dy)] = "5" if dy < 0 else ("0" if dx == 0 and dy == 1 else "4" if dy == 0 else "2")

    arm_dst.update(add_outline(limb_px, "0"))
    if sode_part is not None:
        sode_part.place(arm_dst, at=shoulder, deg=sode_deg)
    return elbow, wrist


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
    lames = {
        42: (15, "8888AAAAAA88999"),
        43: (15, "8AAAAAA88899999"),
        44: (15, "8AAA98999999888"),
        45: (15, "999AAAA99999888"),
        46: (15, "899999998888988"),
        47: (15, "888999988877888"),
        48: (15, "778888887777888"),
        49: (16, "77788877777888"),
        50: (16, "7777887777788"),
        51: (16, "777788777778"),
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
], *P(17, 55)), pivot=P(21, 55), strip=False)

KUSA_L = PartSprite(grid_from_rows([
    "..GG..",
    ".GGGG.",
    "HHGGD.",
    "DDGDD.",
    ".GG...",
    ".GGG..",
    "HHGD..",
    "DDD...",
], *P(8, 51)), pivot=P(13, 51), strip=False)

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
], *P(28, 55)), pivot=P(31, 55), strip=False)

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
    "..2222..",
    ".222222.",
    ".444222.",
    "444422..",
    "44442...",
    "22222...",
    ".2222...",
], *P(10, 59)), pivot=FAR_HIP_B, strip=False)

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
    "..9999.",
    ".99999.",
    "99999..",
    "9999...",
    ".4444..",
    "344444.",
    "222222.",
    ".22222.",
    ".1222..",
], *P(25, 61)), pivot=NEAR_HIP_B, strip=False)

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
    "....DDD.",
    "..HHFDDD",
    ".HHHFD..",
    "GGFGFD..",
    "GLFFDD..",
    "GGHGDD..",
    ".DDDDD..",
], *P(6, 30)), pivot=P(13, 33), strip=False)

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


def in_sode_rim(x, y):
    """The far sode's bottom rim and its outline (base row 36): the hilt parts cut from the base used to carry a copy of it,
    stamped wherever the hilt went (0.55.2)."""
    return y == 36 and 5 <= x <= 12


# The sheathed hilt, its hand and its drawn steel turn about the scabbard's mouth (koiguchi) so the hand keeps under the far
# sode as the torso leans (0.55.2: a crouch or a dodge dropped the sode onto the hilt, and one of the two vanished).
SHEATH_MOUTH_B = P(24, 50)
SHEATH_HAND_B = P(4, 43)
SHEATHED_HILT_BLADE = PartSprite(extract_box(lambda x, y, c: (
    (36 <= y <= 48 and x <= 14 and not in_sode_rim(x, y))
    or (45 <= y <= 50 and 14 <= x <= 23 and c in ("0", "B", "D", "E"))
)), pivot=SHEATH_MOUTH_B)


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


BLADE_LEN = 29
# (0.55.2, user: "his sword whould be longer on the animations were he is pointing the sword foward") the thrust and the
# blink-cut hold show the whole blade the scabbard implies: the base sprite's ~10 px of drawn steel + its 28 px scabbard.
FORWARD_BLADE_LEN = 40
KATANA = build_katana_part(BLADE_LEN)
_KATANAS = {BLADE_LEN: KATANA}


def katana_part(blade_len):
    if blade_len not in _KATANAS:
        _KATANAS[blade_len] = build_katana_part(blade_len)
    return _KATANAS[blade_len]


def katana_tip(blade_len):
    """The blade's last pixel in the katana part's own space (build_katana_part: the tip row at -2)."""
    return (-2 - blade_len, -2)


def build_rhino_hind_wings(angle_deg, spread=1.0, dx=0, dy=0):
    """
    Slender 3.6:1 rhinoceros-beetle hind-wings modeled directly after Cogpunk's RhinoBeetle (make_rhino_beetle_art.py):
    narrow root, stiff dark costal leading edge, longitudinal media/cubitus veins, and tapered membrane apex!
    """
    hx, hy = P(35 + dx, 29 + dy)

    def single_wing(ang, length, half_max, dark=False):
        rad = math.radians(ang)
        ux, uy = math.cos(rad), math.sin(rad)
        nx, ny = -uy, ux
        g = {}
        eff_len = max(16.0, length * spread)
        steps = int(math.ceil(eff_len * 2.2))
        for s_i in range(0, steps + 1):
            t = s_i / float(steps)
            s = t * eff_len
            # Slender rhino-beetle profile: narrow root -> sleek 3.6:1 blade -> tapered tip
            arch = -1.6 * math.sin(t * math.pi)
            w_top = half_max * (0.28 + 0.85 * math.sin((t ** 0.72) * math.pi * 0.92)) * (1.0 - 0.28 * (t ** 2))
            w_bot = half_max * 0.72 * math.sin((t ** 0.80) * math.pi * 0.96) * (1.0 - 0.15 * t)
            cx = hx + ux * s + nx * arch
            cy = hy + uy * s + ny * arch
            hi_i = int(math.ceil(w_bot * 2)) + 1
            lo_i = -int(math.ceil(w_top * 2)) - 1
            for w_i in range(lo_i, hi_i + 1):
                v = w_i * 0.5
                if v < -w_top or v > w_bot:
                    continue
                px = int(round(cx + nx * v))
                py = int(round(cy + ny * v))
                # Stiff costal leading spar along top edge
                if v <= -w_top + 1.1:
                    ch = "1" if dark else ("2" if t < 0.65 else "4")
                # Longitudinal rhino-beetle veins
                elif abs(v - (-w_top * 0.25 + 0.9 * t)) < 0.55 or (0.30 < t < 0.86 and abs(v - (w_bot * 0.34)) < 0.50):
                    ch = "2" if dark else "4"
                # Slender translucent membrane
                else:
                    ch = "I" if dark else ("U" if v < 0.2 else "J")
                g[(px, py)] = ch
        return add_outline(clean_orphans(g), "1")

    out = single_wing(angle_deg - 10.0, length=38.0, half_max=4.4, dark=True)
    out.update(single_wing(angle_deg, length=44.0, half_max=5.6, dark=False))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# High-Impact Motion Smear Arcs & Flash Effects
# ---------------------------------------------------------------------------------------------------------------------
def draw_tip_locked_crescent(dst, glow_dst, center, wrist_pt, tip_pt, sweep_deg=120.0, ccw=True):
    """
    Tip-locked concentric katana crescent smear.
    With ccw=True (screen Y-down: angle increases clockwise 90=down -> 180=left -> 225=up-left!),
    a_start = a_end - sweep_deg sweeps DIAGONALLY BOTTOM -> UP from the hip scabbard mouth up to tip_pt!
    """
    cx, cy = center
    r_out = math.hypot(tip_pt[0] - cx, tip_pt[1] - cy)
    r_wrist = max(10.0, math.hypot(wrist_pt[0] - cx, wrist_pt[1] - cy) + 2.0)
    max_thick = max(10.0, min(23.0, r_out - r_wrist))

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
            if y > OY - 1:
                continue  # never clip below floor line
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
# Unified Articulated Pose Builder
# ---------------------------------------------------------------------------------------------------------------------
def build_pose(
    exact_base=False,
    bx=0, by=0,
    torso_deg=0.0,
    head_deg=0.0,
    far_foot_off=(0, 0), far_foot_deg=0.0,
    near_foot_off=(0, 0), near_foot_deg=0.0,
    kneel_legs=False,
    tassel_deg=0.0, tassel_lift=0,
    kusa_deg=0.0,
    scabbard_deg=0.0,
    sheath_arm_deg=0.0,
    shell_lift_deg=0.0,
    wing_deg=None, wing_spread=1.0,
    sword_drawn=False,
    iaido_coil_stage=None,   # 0 = reaching low to hip sheath, 1 = breaking gleaming blade low out of koiguchi!
    sheathe_stage=None,      # 0 = sliding into koiguchi mouth, 1 = sliding home!
    sh_off=(-6, -15),
    wrist_off=(-19, -22),    # relative to waist! Clamped via 2-bone IK so arm NEVER disconnects!
    arm_bend=-1.0,
    katana_deg=45.0,
    off_hand_on_hilt=False,
    planted_sword=False,
    smear_kind=None,         # "up_slash", "cross_up", "parry_up", "dash", "postslash"
    smear_sweep=122.0,
    dash_intensity=1.0,
    impact_star=False,
    eye_flare=0,
    blade_len=BLADE_LEN,     # (0.55.2) the drawn katana's blade, art px: longer in the poses that point it forward
):
    layers = {k: {} for k in ("far", "wings", "shell", "mid", "near", "glow")}

    if exact_base:
        SHELL.place(layers["shell"], at=(SHELL.pivot[0] + bx, SHELL.pivot[1] + by), deg=0.0)
        for (x, y), c in BASE.items():
            if (x, y) not in layers["shell"] or x - MX < 38 or (52 <= y - MY <= 57):
                layers["mid"][(x + bx, y + by)] = c
        for ex, ey in EYE_PTS:
            layers["glow"][(ex + bx, ey + by)] = "L"
        return layers, {"tip": P(14, 46), "hand": P(8, 42)}

    waist = (TORSO.pivot[0] + bx, TORSO.pivot[1] + by)

    # 1. Shell / Slender Rhino-Beetle Hind-Wings
    sh_piv = TORSO.xform(SHELL.pivot, at=waist, deg=torso_deg * 0.5)
    if wing_deg is not None:
        SHELL.place(layers["far"], at=(sh_piv[0] + 1, sh_piv[1] - 2), deg=shell_lift_deg)
        layers["wings"] = build_rhino_hind_wings(wing_deg, spread=wing_spread, dx=bx, dy=by)
    else:
        SHELL.place(layers["shell"], at=sh_piv, deg=torso_deg * 0.4 + shell_lift_deg)

    mid, near, glow = layers["mid"], layers["near"], layers["glow"]

    # 2. Far Leg (clamped 2-bone IK)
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

    # 3. Far Sode (0.55.2, user: "his shoulder armor is vanishing then reapearing"): one place and one tilt in every pose, the
    #    sword shoulder as the torso turns it, and the sword arm always hangs from under it. It is stamped after whatever used to
    #    cover it (the sheathed hilt in the stances, crouches and dodges; the grip in the sheathe), on _Mid while the blade is
    #    sheathed and on _Near with the sword arm (parallax never splits arm & pauldron). Before, the hilt hid half to three
    #    quarters of it and the drawn poses rooted the arm at a fixed spot that ignored the torso's lean, so it jumped 4-8 px on every draw.
    f_sh = TORSO.xform(FAR_SODE.pivot, at=waist, deg=torso_deg)
    f_sode_deg = torso_deg * 0.8 + sheath_arm_deg * 0.5
    arm_root = (f_sh[0] + 1, f_sh[1] + 2)

    # 4. Kusazuri & Torso
    KUSA_L.place(mid, at=(KUSA_L.pivot[0] + bx, KUSA_L.pivot[1] + by), deg=kusa_deg)
    KUSA_MID.place(mid, at=(KUSA_MID.pivot[0] + bx, KUSA_MID.pivot[1] + by), deg=kusa_deg * 0.5)
    TORSO.place(mid, at=waist, deg=torso_deg)

    # 5. Near Leg (clamped 2-bone IK)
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
    sc_at = (SCABBARD.pivot[0] + bx, SCABBARD.pivot[1] + by)
    sc_tot_deg = scabbard_deg + torso_deg * 0.3
    SCABBARD.place(mid, at=sc_at, deg=sc_tot_deg)
    ROPE_KNOT.place(mid, at=(ROPE_KNOT.pivot[0] + bx, ROPE_KNOT.pivot[1] + by), deg=torso_deg * 0.35)
    TASSEL_L.place(mid, at=(TASSEL_L.pivot[0] + bx, TASSEL_L.pivot[1] + by - tassel_lift), deg=tassel_deg)
    TASSEL_R.place(mid, at=(TASSEL_R.pivot[0] + bx, TASSEL_R.pivot[1] + by - tassel_lift), deg=tassel_deg * 0.85)

    # 7. Head & Fierce Glowing Eye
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

    # 8. Near Sode & Arms / Weapon
    n_sh = TORSO.xform(NEAR_SODE.pivot, at=waist, deg=torso_deg)
    tip_pt, hand_pt = P(14, 46), P(8, 42)

    if not sword_drawn and iaido_coil_stage is None and sheathe_stage is None:
        # Sheathed stances (Idle breath, Walk counter-swing, Hover, FlyDodge, Crouch)
        mouth = SCABBARD.xform(SHEATH_MOUTH_B, at=sc_at, deg=sc_tot_deg)
        hand_want = (f_sh[0] + SHEATH_HAND_B[0] - FAR_SODE.pivot[0], f_sh[1] + SHEATH_HAND_B[1] - FAR_SODE.pivot[1])
        turn = (math.atan2(hand_want[1] - mouth[1], hand_want[0] - mouth[0])
                - math.atan2(SHEATH_HAND_B[1] - SHEATH_MOUTH_B[1], SHEATH_HAND_B[0] - SHEATH_MOUTH_B[0]))
        turn = math.degrees(math.atan2(math.sin(turn), math.cos(turn)))
        SHEATHED_HILT_BLADE.place(mid, at=mouth, deg=turn + sheath_arm_deg)
        OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=torso_deg * 0.4 + sheath_arm_deg * 0.4)
        OFF_HAND.place(mid, at=(OFF_HAND.pivot[0] + bx, OFF_HAND.pivot[1] + by), deg=scabbard_deg * 0.5)
        NEAR_SODE.place(mid, at=n_sh, deg=torso_deg * 0.65 - sheath_arm_deg * 0.5)
        FAR_SODE.place(mid, at=f_sh, deg=f_sode_deg)
    elif iaido_coil_stage is not None:
        # Low Hip-Sheath Iaido Draw Coil (bottom chamber right before diagonal bottom->up Parry or Slash!):
        # Stage 0: right hand seats hilt low across waist at the scabbard mouth; left hand pulls sayabiki back!
        # Stage 1: right hand pulls 14 px of gleaming blade LOW & forward-down (-32 deg) out of the koiguchi mouth, coiled at the bottom!
        OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=torso_deg * 0.4 + 10.0)
        OFF_HAND.place(mid, at=(OFF_HAND.pivot[0] + bx, OFF_HAND.pivot[1] + by), deg=scabbard_deg * 0.5)
        NEAR_SODE.place(mid, at=n_sh, deg=torso_deg * 0.7 + 6.0)
        mouth_xy = SCABBARD.xform(P(24, 50), at=sc_at, deg=sc_tot_deg)
        mx_i, my_i = int(round(mouth_xy[0])), int(round(mouth_xy[1]))
        if iaido_coil_stage == 0:
            wrist_want = (mx_i - 9, my_i - 4)
        else:
            wrist_want = (mx_i - 14, my_i + 1)
        _, wrist_cl = draw_arm_chain(near, mid, arm_root, wrist_want, L1=8.5, L2=8.5, bend_sign=1.0)
        wx_i, wy_i = int(round(wrist_cl[0])), int(round(wrist_cl[1]))
        # Orange hilt & gold tsuba gripped in low coiled hand + gleaming silver blade emerging out of koiguchi mouth!
        hilt_ang = -24.0 if iaido_coil_stage == 0 else -12.0
        low_hilt = PartSprite(extract_box(lambda x, y, c: 36 <= y <= 47 and x <= 14 and not in_sode_rim(x, y)), pivot=P(9, 42))
        low_hilt.place(near, at=(wx_i, wy_i), deg=hilt_ang)
        blade_px = {}
        steps_b = max(1, mx_i - (wx_i + 2))
        for s_i in range(0, steps_b + 1):
            t_b = s_i / float(steps_b)
            bx_i = wx_i + 2 + s_i
            by_i = int(round((wy_i + 2) + (my_i - (wy_i + 2)) * t_b))
            blade_px[(bx_i, by_i - 1)] = "D"
            blade_px[(bx_i, by_i)] = "W" if iaido_coil_stage == 1 else "E"
            blade_px[(bx_i, by_i + 1)] = "E"
            if iaido_coil_stage == 1 and 0.25 <= t_b <= 0.75:
                glow[(bx_i, by_i)] = "W"
        near.update(add_outline(blade_px, "0"))
        FAR_SODE.place(near, at=f_sh, deg=f_sode_deg)
        hand_pt = (wx_i, wy_i)
        tip_pt = (mx_i, my_i)
    elif sheathe_stage is not None:
        # Smooth scabbard-aligned Noto blade return with gap-proof IK arm chain!
        OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=torso_deg * 0.4)
        OFF_HAND.place(mid, at=(OFF_HAND.pivot[0] + bx, OFF_HAND.pivot[1] + by), deg=scabbard_deg * 0.5)
        NEAR_SODE.place(mid, at=n_sh, deg=torso_deg * 0.6)
        pull = 7 if sheathe_stage == 0 else 3
        dx_p, dy_p = -pull, -(pull // 2 + 1)
        grip_want = (P(8, 42)[0] + bx + dx_p, P(8, 42)[1] + by + dy_p)
        _, grip_now = draw_arm_chain(near, mid, arm_root, grip_want, L1=8.5, L2=8.5, bend_sign=1.0)
        gx_i, gy_i = int(round(grip_now[0])), int(round(grip_now[1]))
        hilt_only = PartSprite(extract_box(lambda x, y, c: 36 <= y <= 48 and x <= 14 and not in_sode_rim(x, y)), pivot=P(8, 42))
        hilt_only.place(near, at=(gx_i, gy_i), deg=0.0)
        tsuba_x, tsuba_y = gx_i + 5, gy_i + 3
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
        FAR_SODE.place(near, at=f_sh, deg=f_sode_deg)
        if sheathe_stage == 0:
            glow[(mouth_x - 1, mouth_y - 1)] = "W"
        hand_pt = (gx_i, gy_i)
        tip_pt = (mouth_x, mouth_y)
    else:
        # Full Drawn Katana Combat Pose — 100% clamped 2-bone IK arm chain (zero floaty limbs!)
        # sh_off and wrist_off give each pose its arm (0.44.1); since 0.55.2 the arm hangs from the sode's shoulder (arm_root),
        # the whole arm and katana moved by the difference, except where both hands or the ground hold the hilt: there the
        # katana stays put and the arm reaches it from the shoulder.
        old_anchor = (waist[0] + sh_off[0], waist[1] + sh_off[1])
        shift = (arm_root[0] - old_anchor[0], arm_root[1] - old_anchor[1])
        if planted_sword:
            hilt_want = (OX - 14 + bx, OY - 33)
            _, hilt_xy = solve_ik_clamped(old_anchor, hilt_want, 8.5, 8.5, bend_sign=1.0)
            planted = build_katana_part(max(20, int(round(OY - 2 - hilt_xy[1])) - 3))
            planted.place(near, at=hilt_xy, deg=-90.0)
            draw_arm_chain(near, mid, arm_root, hilt_xy, L1=8.5, L2=8.5, bend_sign=1.0)
            FAR_SODE.place(near, at=f_sh, deg=f_sode_deg)
            off_sh = (n_sh[0] - 1, n_sh[1] + 3)
            draw_arm_chain(near, mid, off_sh, (hilt_xy[0] + 2, hilt_xy[1]), L1=9.0, L2=9.0, bend_sign=1.0, sode_part=NEAR_SODE, sode_deg=14.0)
            hand_pt = (int(round(hilt_xy[0])), int(round(hilt_xy[1])))
            tip_pt = (int(round(hilt_xy[0])), OY - 2)
        else:
            wrist_want = (waist[0] + wrist_off[0], waist[1] + wrist_off[1])
            if off_hand_on_hilt:
                _, wrist = solve_ik_clamped(old_anchor, wrist_want, 8.8, 8.8, bend_sign=arm_bend)
            else:
                wrist_want = (wrist_want[0] + shift[0], wrist_want[1] + shift[1])
                _, wrist = solve_ik_clamped(arm_root, wrist_want, 8.8, 8.8, bend_sign=arm_bend)
            katana = katana_part(blade_len)
            tp = katana.xform(katana_tip(blade_len), at=wrist, deg=katana_deg)
            tip_pt = (int(round(tp[0])), int(round(tp[1])))
            hand_pt = (int(round(wrist[0])), int(round(wrist[1])))

            # 1) Draw bottom->up diagonal crescent smear / supersonic wake BEHIND the katana blade!
            if smear_kind in ("up_slash", "parry_up", "cross_up"):
                # Center the arc near the lower chest / hip scabbard draw axis so the crescent sweeps straight out of the sheath bottom -> up!
                arc_center = (waist[0] - 2, waist[1] - 6)
                draw_tip_locked_crescent(near, glow, center=arc_center, wrist_pt=wrist, tip_pt=tip_pt, sweep_deg=smear_sweep, ccw=True)
            elif smear_kind == "dash":
                draw_dash_shock_cone(near, glow, tip_pt=tip_pt, wrist_pt=wrist, intensity=dash_intensity)
            elif smear_kind == "postslash":
                draw_postslash_wake(near, glow, tip_pt=tip_pt, wrist_pt=wrist)

            # 2) Off-hand: either two-handed morote grip reaching cleanly from NEAR_SODE to lower hilt, or bracing scabbard at hip!
            if off_hand_on_hilt:
                pommel_grip = katana.xform((5, 0), at=wrist, deg=katana_deg)
                off_sh = (n_sh[0], n_sh[1] + 4)
                katana.place(near, at=wrist, deg=katana_deg)
                draw_arm_chain(near, mid, arm_root, wrist, L1=8.8, L2=8.8, bend_sign=arm_bend)
                FAR_SODE.place(near, at=f_sh, deg=f_sode_deg)
                draw_arm_chain(near, mid, off_sh, pommel_grip, L1=9.5, L2=9.5, bend_sign=1.0, sode_part=None)
                NEAR_SODE.place(near, at=n_sh, deg=torso_deg * 0.6 + 8.0)
            else:
                OFF_FOREARM.place(mid, at=(OFF_FOREARM.pivot[0] + bx, OFF_FOREARM.pivot[1] + by), deg=torso_deg * 0.4 + 9.0)
                OFF_HAND.place(mid, at=(OFF_HAND.pivot[0] + bx, OFF_HAND.pivot[1] + by), deg=scabbard_deg * 0.5)
                NEAR_SODE.place(mid, at=n_sh, deg=torso_deg * 0.7)
                katana.place(near, at=wrist, deg=katana_deg)
                draw_arm_chain(near, mid, arm_root, wrist, L1=8.8, L2=8.8, bend_sign=arm_bend)
                FAR_SODE.place(near, at=f_sh, deg=f_sode_deg)

            if impact_star:
                draw_impact_star(near, glow, tip_pt)

    return layers, {"tip": tip_pt, "hand": hand_pt}


def build_dissolve(kneel_layers, step):
    frac = (step + 1) / 6.5
    rng = random.Random(4400 + step * 37)
    out = {k: {} for k in ("far", "wings", "shell", "mid", "near", "glow")}
    all_ys = [y for k in ("shell", "mid", "near") for (_, y) in kneel_layers[k]]
    y_top, y_bot = min(all_ys), max(all_ys)
    span = max(1, y_bot - y_top)
    cut_y = y_bot - frac * (span + 8)

    for key in ("shell", "mid", "near"):
        src = kneel_layers[key]
        dst = out[key]
        for (x, y), c in src.items():
            wave = math.sin(x * 0.45 + step * 1.3) * 2.5
            margin = (y - wave) - cut_y
            if margin < -2.5:
                dst[(x, y)] = c
            elif margin < 0.0:
                dst[(x, y)] = "J" if (x + y + step) % 2 == 0 else "U"
                out["glow"][(x, y)] = "U"
            elif margin < 4.5 and rng.random() < 0.28:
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


def verify_no_floating_limbs(cells, names):
    """
    Automated anatomical integrity gate:
    For every non-dissolve frame (0..42), composites the active layers under nearShift in (-1, 0, +1) art px
    and asserts that the entire character + legs + arms + weapon form ONE single 8-connected component!
    """
    N8 = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
    for i, nm in enumerate(names):
        if nm.startswith("dissolve"):
            continue
        air = nm.startswith("hover") or nm.startswith("flydodge")
        for near_dx in (-1, 0, 1):
            occ = set()
            if air:
                occ.update(cells["far"][i].keys())
                occ.update(cells["wings"][i].keys())
            else:
                occ.update(cells["shell"][i].keys())
            occ.update(cells["mid"][i].keys())
            occ.update((x + near_dx, y) for (x, y) in cells["near"][i].keys())
            assert occ, f"Empty frame {i} ({nm})"
            # Flood-fill largest 8-connected component
            unseen = set(occ)
            comps = []
            while unseen:
                seed = next(iter(unseen))
                unseen.remove(seed)
                q = deque([seed])
                comp = [seed]
                while q:
                    cx, cy = q.popleft()
                    for dx, dy in N8:
                        nb = (cx + dx, cy + dy)
                        if nb in unseen:
                            unseen.remove(nb)
                            comp.append(nb)
                            q.append(nb)
                comps.append(comp)
            comps.sort(key=len, reverse=True)
            # Any secondary component > 2 px is a floating limb/fragment! (Even 1-2 px specks shouldn't exist!)
            extras = [len(c) for c in comps[1:]]
            assert not extras, (
                f"Disconnected floating pixels on frame {i} ({nm}) at near_dx={near_dx}: main={len(comps[0])}, floating={extras} at {comps[1][:5]}"
            )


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

    # 1. Idle (0..5, 6 frames): Symmetric S0 -> S1 -> S2 -> S2 -> S1 -> S0 living samurai breath & lean
    #    Frame 0 is exact_base=True (100% user sprite); frames 1..4 flex knees, lean chest slightly forward,
    #    counter-poise head, rock scabbard & tassels smoothly, and return through S0 (0.00% loop flash!).
    s0_ly, s0_pt = build_pose(exact_base=True)
    s1_ly, s1_pt = build_pose(
        bx=0, by=1, torso_deg=-1.8, head_deg=1.4,
        far_foot_off=(0, 0), near_foot_off=(0, 0),
        tassel_deg=4.0, kusa_deg=2.5, scabbard_deg=2.0, sheath_arm_deg=-1.5,
    )
    s2_ly, s2_pt = build_pose(
        bx=-1, by=2, torso_deg=-3.2, head_deg=2.4,
        far_foot_off=(0, 0), near_foot_off=(0, 0),
        tassel_deg=7.5, kusa_deg=4.5, scabbard_deg=3.5, sheath_arm_deg=-3.0,
    )
    idle_seq = [
        (s0_ly, s0_pt, (0, 0)),
        (s1_ly, s1_pt, (0, 1)),
        (s2_ly, s2_pt, (-1, 2)),
        (s2_ly, s2_pt, (-1, 2)),
        (s1_ly, s1_pt, (0, 1)),
        (s0_ly, s0_pt, (0, 0)),
    ]
    for i, (ly, pt, off) in enumerate(idle_seq):
        push(f"idle{i}", ly, pt, off)

    # 2. Walk (6..13, 8 frames): Forward-leaning samurai prowl with double-bob weight shift, shoulder & scabbard counter-swing!
    walk_bobs = [1, 0, -1, 0, 1, 0, -1, 0]
    walk_bx = [-1, -2, -1, 0, -1, -2, -1, 0]
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0
        s_n, c_n = math.sin(a), math.cos(a)
        s_f, c_f = -s_n, -c_n
        f_dx = int(round(5.5 * s_f))
        n_dx = int(round(5.5 * s_n))
        f_lift = int(round(-3.4 * max(0.0, c_f))) + 2
        n_lift = int(round(-3.4 * max(0.0, c_n)))
        by = walk_bobs[i]
        bx = walk_bx[i]
        torso_d = -7.0 + 3.0 * s_n
        ly, pt = build_pose(
            bx=bx, by=by,
            torso_deg=torso_d,
            head_deg=-torso_d * 0.55,
            far_foot_off=(f_dx, f_lift),
            far_foot_deg=-9.0 * max(0.0, c_f),
            near_foot_off=(n_dx, n_lift),
            near_foot_deg=11.0 * max(0.0, c_n),
            tassel_deg=14.0 * math.sin(a - 0.75) + 4.0,
            kusa_deg=9.0 * s_n,
            scabbard_deg=5.0 * math.sin(a - 0.5) + 3.0,
            sheath_arm_deg=4.5 * s_f,
        )
        push(f"walk{i}", ly, pt, (bx, by))

    # 3. Hover (14..17, 4 fast frames): Slender 3.6:1 Rhino Beetle wings beating rapidly (-48 -> -12 -> +24 -> -16)
    #    with quadrature 2+2 [A, B, B, A] aerial body counter-pitch & swaying suspended legs (0.00% flicker!).
    hover_specs = [
        # (wing_deg, spread, bx, by, torso_deg, shell_lift, f_off, n_off, tassel)
        (-48.0, 1.00, -1, -4, -8.0, -35.0, (-1, -3), (1, -4), 13.0),
        (-12.0, 0.94, -2, -2, -9.5, -32.0, (-2, -2), (2, -3), 17.0),
        (24.0,  1.00, -2, -2, -9.5, -32.0, (-2, -2), (2, -3), 17.0),
        (-16.0, 0.95, -1, -4, -8.0, -35.0, (-1, -3), (1, -4), 13.0),
    ]
    for i, (wd, sp, bx, by, td, sl, fo, no, tas) in enumerate(hover_specs):
        ly, pt = build_pose(
            bx=bx, by=by,
            torso_deg=td, head_deg=5.0,
            far_foot_off=fo, far_foot_deg=16.0,
            near_foot_off=no, near_foot_deg=18.0,
            tassel_deg=tas, kusa_deg=8.0, scabbard_deg=8.0, sheath_arm_deg=-3.0,
            shell_lift_deg=sl, wing_deg=wd, wing_spread=sp,
        )
        push(f"hover{i}", ly, pt, (bx, by))

    # 4. FlyDodge (18..19, 2 frames): Airborne winged evasion dash (deep aerodynamic lean, tucked legs high off ground!)
    for i, (bx, by, td, wd) in enumerate(((-4, -3, -17.0, -36.0), (-5, -2, -19.0, 18.0))):
        ly, pt = build_pose(
            bx=bx, by=by,
            torso_deg=td, head_deg=10.0,
            far_foot_off=(2, -5), far_foot_deg=24.0,
            near_foot_off=(4, -6), near_foot_deg=26.0,
            tassel_deg=26.0, kusa_deg=15.0, scabbard_deg=14.0, sheath_arm_deg=-6.0,
            shell_lift_deg=-38.0, wing_deg=wd, wing_spread=1.0,
            eye_flare=3,
        )
        push(f"flydodge{i}", ly, pt, (bx, by))

    # 5. Crouch (20..21, 2 frames): Deep coiled ZCharge iaido stance
    for i, (bx, by, td, ef) in enumerate(((-2, 4, -12.0, 2), (-3, 6, -16.0, 4))):
        ly, pt = build_pose(
            bx=bx, by=by,
            torso_deg=td, head_deg=9.0,
            far_foot_off=(-4, 2), near_foot_off=(4, 0),
            scabbard_deg=12.0, tassel_deg=16.0 + i * 3.0, kusa_deg=12.0, sheath_arm_deg=-4.0,
            eye_flare=ef,
        )
        push(f"crouch{i}", ly, pt, (bx, by))

    # 6. ParrySweep (22) + Guard (23..24):
    #    22 = Diagonal BOTTOM -> UP sheath-draw parry sweep (whipping blade up out of hip scabbard with upward draw-arc smear!)
    #    23..24 = Two-handed diagonal samurai parry guard with active torso poise
    ly, pt = build_pose(
        bx=-1, by=3,
        torso_deg=-8.0, head_deg=5.0,
        far_foot_off=(-3, 2), near_foot_off=(3, 0),
        sword_drawn=True, off_hand_on_hilt=True,
        sh_off=(-5, -14), wrist_off=(-13, -10), arm_bend=1.0, katana_deg=58.0,
        tassel_deg=12.0, kusa_deg=8.0, scabbard_deg=9.0, eye_flare=3,
        smear_kind="parry_up", smear_sweep=96.0,
    )
    push("parrysweep", ly, pt, (-1, 3))

    for i, (bx, by, td, kd) in enumerate(((0, 2, -5.0, 68.0), (-1, 3, -6.5, 65.0))):
        ly, pt = build_pose(
            bx=bx, by=by,
            torso_deg=td, head_deg=4.0,
            far_foot_off=(-3, 2), near_foot_off=(3, 0),
            sword_drawn=True, off_hand_on_hilt=True,
            sh_off=(-5, -14), wrist_off=(-13, -11), arm_bend=1.0, katana_deg=kd,
            tassel_deg=6.0 + i * 2.5, kusa_deg=4.0 + i * 1.5, scabbard_deg=5.0,
        )
        push(f"guard{i}", ly, pt, (bx, by))

    # 7. Windup (25..26, 2 frames): LOW HIP-SHEATH IAIDO DRAW COIL (bottom chamber for diagonal bottom -> up slashes!)
    #    25 = Reaching across waist to seat right hand low on hilt at scabbard mouth
    #    26 = Deeper coil pulling gleaming silver steel low out of koiguchi mouth, ready to rip diagonally UP!
    ly, pt = build_pose(
        bx=1, by=3,
        torso_deg=-10.0, head_deg=7.0,
        far_foot_off=(-3, 2), near_foot_off=(4, 0),
        iaido_coil_stage=0,
        tassel_deg=10.0, kusa_deg=8.0, scabbard_deg=9.0,
    )
    push("windup0", ly, pt, (1, 3))

    ly, pt = build_pose(
        bx=2, by=5,
        torso_deg=-14.0, head_deg=10.0,
        far_foot_off=(-4, 2), near_foot_off=(5, 0),
        iaido_coil_stage=1,
        tassel_deg=16.0, kusa_deg=12.0, scabbard_deg=13.0, eye_flare=3,
    )
    push("windup1", ly, pt, (2, 5))

    # 8. Strike (27..28) + Follow (29): PRIMARY DIAGONAL BOTTOM -> UP IAIDO DRAW-SLASH!
    #    27 = Explosive upward-lunging body drive + massive 126-deg BOTTOM -> UP crescent smear sweeping right out of the hip sheath!
    #    28 = Upper-diagonal residual wake settle
    #    29 = High-diagonal samurai follow-through poise
    ly, pt = build_pose(
        bx=-4, by=2,
        torso_deg=5.0, head_deg=-6.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True,
        sh_off=(-6, -15), wrist_off=(-18, -21), arm_bend=-1.0, katana_deg=44.0,
        tassel_deg=-18.0, kusa_deg=-11.0, scabbard_deg=-9.0,
        eye_flare=5, impact_star=True,
        smear_kind="up_slash", smear_sweep=126.0,
    )
    push("strike0", ly, pt, (-4, 2))

    ly, pt = build_pose(
        bx=-4, by=1,
        torso_deg=6.0, head_deg=-5.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True,
        sh_off=(-6, -15), wrist_off=(-17, -23), arm_bend=-1.0, katana_deg=52.0,
        tassel_deg=-14.0, kusa_deg=-9.0, scabbard_deg=-7.0,
        eye_flare=2,
        smear_kind="up_slash", smear_sweep=44.0,
    )
    push("strike1", ly, pt, (-4, 1))

    ly, pt = build_pose(
        bx=-3, by=1,
        torso_deg=4.5, head_deg=-4.0,
        far_foot_off=(-4, 2), near_foot_off=(4, 0),
        sword_drawn=True,
        sh_off=(-6, -15), wrist_off=(-16, -23), arm_bend=-1.0, katana_deg=56.0,
        tassel_deg=-8.0, kusa_deg=-6.0, scabbard_deg=-5.0,
    )
    push("follow", ly, pt, (-3, 1))

    # 9. Rising (30..31): Alternating Flurry Diagonal Bottom -> Up Wide Sweeping Cut (sweeps from low-front -18 deg up to +28 deg!)
    ly, pt = build_pose(
        bx=-5, by=3,
        torso_deg=-8.0, head_deg=4.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True,
        sh_off=(-6, -14), wrist_off=(-19, -15), arm_bend=-1.0, katana_deg=24.0,
        tassel_deg=20.0, kusa_deg=12.0, scabbard_deg=10.0,
        eye_flare=4, impact_star=True,
        smear_kind="cross_up", smear_sweep=112.0,
    )
    push("rising0", ly, pt, (-5, 3))

    ly, pt = build_pose(
        bx=-4, by=2,
        torso_deg=-5.0, head_deg=2.0,
        far_foot_off=(-5, 2), near_foot_off=(4, 0),
        sword_drawn=True,
        sh_off=(-6, -14), wrist_off=(-19, -17), arm_bend=-1.0, katana_deg=32.0,
        tassel_deg=14.0, kusa_deg=9.0, scabbard_deg=7.0,
        smear_kind="cross_up", smear_sweep=40.0,
    )
    push("rising1", ly, pt, (-4, 2))

    # 10. Dash (32..33): Supersonic Rhino-Beetle Blitz Lunge (from low sheath draw into horizontal thrust!)
    ly, pt = build_pose(
        bx=-6, by=5,
        torso_deg=-20.0, head_deg=6.0,
        far_foot_off=(-4, 1), near_foot_off=(6, -1), near_foot_deg=14.0,
        sword_drawn=True,
        sh_off=(-7, -13), wrist_off=(-22, -12), arm_bend=1.0, katana_deg=2.0,
        tassel_deg=28.0, kusa_deg=15.0, scabbard_deg=14.0,
        eye_flare=6, impact_star=True,
        smear_kind="dash", dash_intensity=1.0, blade_len=FORWARD_BLADE_LEN,
    )
    push("dash0", ly, pt, (-6, 5))

    ly, pt = build_pose(
        bx=-6, by=5,
        torso_deg=-19.0, head_deg=5.0,
        far_foot_off=(-4, 1), near_foot_off=(6, -1), near_foot_deg=14.0,
        sword_drawn=True,
        sh_off=(-7, -13), wrist_off=(-22, -12), arm_bend=1.0, katana_deg=1.0,
        tassel_deg=24.0, kusa_deg=14.0, scabbard_deg=13.0,
        eye_flare=3,
        smear_kind="dash", dash_intensity=0.55, blade_len=FORWARD_BLADE_LEN,
    )
    push("dash1", ly, pt, (-6, 5))

    # 11. PostSlash (34..35): Anime Blink Finish (horizontal cut-line wake + tip star -> still samurai hold)
    ly, pt = build_pose(
        bx=-5, by=5,
        torso_deg=-15.0, head_deg=7.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True,
        sh_off=(-6, -13), wrist_off=(-20, -8), arm_bend=1.0, katana_deg=-12.0,
        tassel_deg=18.0, kusa_deg=12.0, scabbard_deg=10.0,
        eye_flare=5, impact_star=True,
        smear_kind="postslash", blade_len=FORWARD_BLADE_LEN,
    )
    push("postslash0", ly, pt, (-5, 5))

    ly, pt = build_pose(
        bx=-4, by=5,
        torso_deg=-14.0, head_deg=6.0,
        far_foot_off=(-5, 2), near_foot_off=(5, 0),
        sword_drawn=True,
        sh_off=(-6, -13), wrist_off=(-20, -8), arm_bend=1.0, katana_deg=-12.0,
        tassel_deg=9.0, kusa_deg=9.0, scabbard_deg=9.0, blade_len=FORWARD_BLADE_LEN,
    )
    push("postslash1", ly, pt, (-4, 5))

    # 12. Sheathe (36..37): Smooth scabbard-aligned Noto blade return
    for i, (bx, by, td) in enumerate(((-2, 3, -7.0), (-1, 1, -3.5))):
        ly, pt = build_pose(
            bx=bx, by=by,
            torso_deg=td, head_deg=4.0 - i * 2.0,
            far_foot_off=(-2 + i, 2), near_foot_off=(2 - i, 0),
            tassel_deg=7.0 - i * 3.5, kusa_deg=5.0 - i * 2.5, scabbard_deg=6.0 - i * 3.0,
            sheathe_stage=i,
        )
        push(f"sheathe{i}", ly, pt, (bx, by))

    # 13. Charge (38..39): Two-handed vertical sword focus behind hex-aether shield with breathing poise & floating tassels
    for i, (bx, by, td, lift, ef) in enumerate(((0, 2, -2.0, 1, 2), (-1, 3, -4.0, 2, 4))):
        ly, pt = build_pose(
            bx=bx, by=by,
            torso_deg=td, head_deg=4.0,
            far_foot_off=(-2, 2), near_foot_off=(2, 0),
            sword_drawn=True, off_hand_on_hilt=True,
            sh_off=(-5, -14), wrist_off=(-10, -11), arm_bend=1.0, katana_deg=88.0,
            tassel_lift=lift, tassel_deg=7.0 + i * 4.0, kusa_deg=3.0 + i * 2.0,
            eye_flare=ef,
        )
        push(f"charge{i}", ly, pt, (bx, by))

    # 14. Stun (40..41): Heavy staggered hunch leaning on planted katana
    for i, (bx, by, td, hd) in enumerate(((-1, 5, -13.0, 14.0), (-2, 7, -16.0, 18.0))):
        ly, pt = build_pose(
            bx=bx, by=by,
            torso_deg=td, head_deg=hd,
            far_foot_off=(-3, 2), near_foot_off=(3, 0),
            sword_drawn=True, planted_sword=True,
            tassel_deg=9.0 + i * 2.0, kusa_deg=7.0, scabbard_deg=11.0,
        )
        push(f"stun{i}", ly, pt, (bx, by))

    # 15. Kneel (42) + Dissolve (43..48, 6 frames): Honorable one-knee samurai bow -> 6-frame light dissolve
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

    assert len(names) == 49, f"Expected 49 frames (full 7x7 grid), got {len(names)}"
    verify_no_floating_limbs(cells, names)
    return cells, names, points, offsets


# ---------------------------------------------------------------------------------------------------------------------
# Companion Sprites: Slash Wave (40x72), Rift (76x180), Shield (156x200), Gleam (22x22), Boss Head Icon, Bag, Sigil
# ---------------------------------------------------------------------------------------------------------------------
def slash_wave_frames():
    w, h = 20, 36
    frames = []
    for f in range(3):
        g = {}
        for y in range(1, h - 1):
            v = (y - (h - 1) * 0.5) / ((h - 1) * 0.5)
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
            if abs(v) < 0.78 and (y + f * 2) % 5 == 0:
                sx = max(1, int(round(back)) - 2 - (y + f) % 2)
                g[(sx, y)] = "U" if (y + f) % 2 == 0 else "V"
        frames.append(add_outline(clean_orphans(g), "0"))
    return frames, (w, h)


def rift_frames():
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
                    u = dx / max(1.0, half_w)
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
    w, h = 78, 100
    cx, cy = (w - 1) * 0.5, (h - 1) * 0.5
    rx, ry = 36.0, 47.0
    frames = []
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
                if r >= 0.90:
                    band = abs(ny - shimmer_y) < 0.22
                    if r >= 0.96:
                        g[(x, y)] = "2"
                    elif r >= 0.93:
                        g[(x, y)] = "W" if band else "U"
                    else:
                        g[(x, y)] = "V" if not band else "J"
                    continue
                hx_u = x * 0.22
                hy_u = y * 0.19 + (0.5 if int(math.floor(hx_u)) % 2 else 0.0)
                fx = abs(hx_u - round(hx_u))
                fy = abs(hy_u - round(hy_u))
                if (fx < 0.09 or fy < 0.09) and r > 0.42:
                    band = abs(ny - shimmer_y) < 0.18
                    g[(x, y)] = "J" if band else ("3" if r > 0.68 else "1")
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
                if abs(dx) + abs(dy) <= ry and (c + dx, c + dy) not in g:
                    g[(c + dx, c + dy)] = "W" if abs(dx) + abs(dy) <= 1 else "U"
        frames.append(g)
    return frames, (s, s)


# ---------------------------------------------------------------------------------------------------------------------
# The marked dashes' marks (0.46.0, 2026-12-16, user: "marks 4 places next to players in numbered sequence (it shows the
# numbers)"): a 32 x 32 art px cell (64 x 64 in game). Frames: 0 the stamp's flash (a four-point star), 1 a bright ring
# coming in, 2 the brush ring settling, 3 the steady mark, 4 the hot mark (its stroke is next), then 5-8 the digits 1-4,
# drawn over the ring's middle. The ring is an enso: one brush stroke round, lifting at the upper right, its tail thinning
# into the gap; lit from the top-left like a tube (the outer face bright there, the inner face in its own shadow), in the
# hostile warning colours (D3: ember and gold), its outline ink on the shadow side and ember on the lit side; the digits
# white with silver bottom-right edges and an ink outline, readable on dark and light alike.
# ---------------------------------------------------------------------------------------------------------------------
MARK_CELL = 32
MARK_C = (MARK_CELL - 1) * 0.5
MARK_LIGHT = (-0.7071, -0.7071)          # towards the light (top-left), y down
MARK_GAP = (-60.0, -30.0)                # the brush lifts at the upper right (screen angles, y down)
MARK_TAIL = -118.0                       # the stroke thins from here into the gap
MARK_DIGITS = {
    1: ("..##..", ".###..", "####..", "..##..", "..##..", "..##..", "..##..", "..##..", "######"),
    2: (".####.", "##..##", "....##", "...##.", "..##..", ".##...", "##....", "##....", "######"),
    3: (".####.", "##..##", "....##", "..###.", "....##", "....##", "....##", "##..##", ".####."),
    4: ("....##", "...###", "..####", ".##.##", "##..##", "######", "....##", "....##", "....##"),
}


def mark_ring(r_in, r_out, hot=False, flash=False, outline=True, gap=True):
    s, c = MARK_CELL, MARK_C
    lx, ly = MARK_LIGHT
    band = {}
    for y in range(s):
        for x in range(s):
            dx, dy = x - c, y - c
            d = math.hypot(dx, dy)
            th = math.degrees(math.atan2(dy, dx))
            if gap and MARK_GAP[0] < th < MARK_GAP[1]:
                continue
            w = 1.0
            if gap and MARK_TAIL <= th <= MARK_GAP[0]:
                w = 1.0 - 0.65 * (th - MARK_TAIL) / (MARK_GAP[0] - MARK_TAIL)
            ro = r_in + (r_out - r_in) * w
            if r_in <= d <= ro:
                band[(x, y)] = (d, dx / max(d, 1e-6), dy / max(d, 1e-6), ro)
    g = {}
    for (x, y), (d, nx, ny, ro) in band.items():
        a = nx * lx + ny * ly
        mid = (r_in + ro) * 0.5
        tone = a if d >= mid else a - 0.55
        if flash:
            ch = "W" if tone > 0.2 else "L"
        elif hot:
            ch = "W" if tone > 0.78 else "L" if tone > 0.05 else "K" if tone > -0.6 else "N"
        else:
            ch = "L" if tone > 0.55 else "K" if tone > 0.12 else "N" if tone > -0.55 else "M"
            if a > 0.93 and abs(d - mid) < 0.9:
                ch = "W"
        g[(x, y)] = ch
    g = clean_orphans(g)
    if not outline:
        return g
    out = dict(g)
    for (x, y) in list(g.keys()):
        for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (x + ddx, y + ddy)
            if nb in out:
                continue
            dx, dy = nb[0] - c, nb[1] - c
            d = math.hypot(dx, dy)
            a = (dx * lx + dy * ly) / max(d, 1e-6)
            out[nb] = "M" if d > r_in and a > 0.25 else "0"
    return out


def mark_star():
    s = MARK_CELL
    g = {}
    for d in range(0, 9):
        ch = "W" if d <= 3 else "L" if d <= 6 else "K"
        for v in (15 - d, 16 + d):
            if 0 <= v < s:
                for w in (15, 16):
                    g[(v, w)] = ch
                    g[(w, v)] = ch
    for p in ((13, 13), (18, 13), (13, 18), (18, 18)):
        g[p] = "U"
    return g


def mark_digit(n):
    rows = MARK_DIGITS[n]
    w, h = len(rows[0]), len(rows)
    glyph = grid_from_rows(rows, (MARK_CELL - w) // 2, (MARK_CELL - h) // 2 - 1)
    g = {(x, y): ("E" if (x + 1, y) not in glyph or (x, y + 1) not in glyph else "W") for (x, y) in glyph}
    out = dict(g)
    for (x, y) in list(g.keys()):
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                out.setdefault((x + ddx, y + ddy), "0")
    return out


def mark_frames():
    frames = [
        mark_star(),
        mark_ring(12.2, 14.4, flash=True, outline=False, gap=False),
        mark_ring(11.0, 13.3),
        mark_ring(9.4, 12.0),
        mark_ring(9.4, 12.0, hot=True),
    ]
    frames += [mark_digit(n) for n in (1, 2, 3, 4)]
    return frames, (MARK_CELL, MARK_CELL)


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
        "// Generated by art/bosses/bezorro/make_bezorro_art.py: do not edit (0.55.2, 2026-12-17).",
        "namespace Cogpunk.Content.Bosses.Bezorro",
        "{",
        "\t/// <summary>Bezorro's grid sheets (game px, facing left): far (the lifted shell), wings (slender rhino-beetle hind-wings),",
        "\t/// shell (closed carapace), middle (articulated samurai body), near (IK sword arm & bottom->up impact smears), glow (eye &",
        "\t/// flash highlights); equal square cells in <see cref=\"Columns\"/> columns, 2 px apart; the origin is the ground",
        "\t/// under the body's middle. Points are from the origin, facing left.</summary>",
        "\tpublic static class BezorroRigData",
        "\t{",
        "\t\tpublic const int Cell = %d, CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d, Padding = %d;" % (
            CELL * 2, CELL * 2, CELL * 2, OX * 2, OY * 2, len(names), COLUMNS, PAD),
        "\t\tpublic const int Idle = %d, IdleFrames = 6, Walk = %d, WalkFrames = 8, Hover = %d, HoverFrames = 4;" % (
            idx("idle0"), idx("walk0"), idx("hover0")),
        "\t\tpublic const int FlyDodge = %d, Crouch = %d, ParrySweep = %d, Guard = %d, Windup = %d, Strike = %d, Follow = %d;" % (
            idx("flydodge0"), idx("crouch0"), idx("parrysweep"), idx("guard0"), idx("windup0"), idx("strike0"), idx("follow")),
        "\t\tpublic const int Rising = %d, Dash = %d, PostSlash = %d, Sheathe = %d, Charge = %d, Stun = %d, Kneel = %d;" % (
            idx("rising0"), idx("dash0"), idx("postslash0"), idx("sheathe0"), idx("charge0"), idx("stun0"), idx("kneel")),
        "\t\tpublic const int Dissolve = %d, DissolveFrames = 6;" % idx("dissolve0"),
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
        if i >= 43:
            im.alpha_composite(render_cell(cells["far"][i], scale=1))
    for k in ("mid", "glow", "near"):
        im.alpha_composite(render_cell(cells[k][i], scale=1))
    return im


def save_contact(cells, names, out_file, scale=2):
    cols = 7
    rows = (len(names) + cols - 1) // cols
    cw = CELL * scale
    sheet = Image.new("RGBA", (cols * (cw + 6) + 6, rows * (cw + 18) + 6), (28, 30, 38, 255))
    d = ImageDraw.Draw(sheet)
    for i, nm in enumerate(names):
        air = nm.startswith("hover") or nm.startswith("flydodge")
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
    ap.add_argument("--preview", default=None, help="Directory to write 49-frame contact sheet")
    ap.add_argument("--marks-only", action="store_true", help="Write only BezorroMark.png (the marked dashes' marks, 0.46.0)")
    args = ap.parse_args()

    marks, ms = mark_frames()
    save_png(strip_sheet(marks, ms), OUT + "BezorroMark.png")
    if args.marks_only:
        print("Bezorro: wrote BezorroMark.png (%d frames of %dx%d game px)." % (len(marks), ms[0] * 2, ms[1] * 2))
        return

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

    print(f"Bezorro: generated {len(names)} frames ( connectivity verified across +-1 art px parallax! ), cell {CELL * 2}x{CELL * 2} game px ({COLUMNS} cols -> {COLUMNS * (CELL * 2 + PAD) - PAD}x{((len(names) + COLUMNS - 1) // COLUMNS) * (CELL * 2 + PAD) - PAD}).")
    if args.preview:
        out_c = os.path.join(args.preview, "bezorro_contact_49_v3.png")
        save_contact(cells, names, out_c)
        print("Saved preview contact sheet:", out_c)


if __name__ == "__main__":
    main()
