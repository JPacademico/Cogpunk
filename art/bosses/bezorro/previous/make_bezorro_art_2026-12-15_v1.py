"""Source for Bezorro, the Fundamental Ruins' guardian (0.44.0, D4). Run from the repo root:

    python -P art/bosses/bezorro/make_bezorro_art.py [--preview DIR]

The user's design (art/bosses/bezorro/reference/bezorro_user_2026-12-15.png, user, 2026-12-15: "use the exact model/sprite i
provided as the base sprite, build animations that makes cohesive design sence"; "a beetle knight/swordmaster (1.5x player
size)"). The reference is pixel art of 54 x 87 cells (a ~17.6 x 16.8 px grid); 1.5 times a player is half of it, so BASE is the
reference redrawn at half its cells (27 x 44 art px, 54 x 88 in game), read block by block off the reference with a 2 x 2 grid
over it: its layout, shapes and colours kept, its outlines one art pixel. Its own palette (the Bezorro ramps in
art/palettes/cogpunk.gpl: outline, chitin, pewter, silver, teal, lilac, gold, ember, cream).

Every pose is the model's own parts moved (memory: "use the user's own art"): the head and horns, the elytra (back shell),
the torso, the sheathed sword's arm and hilt, and the two legs, by whole pixels (idle, walk), sheared (the legs' swing and
crouch), or turned with a RotSprite pass (the shell opening to fly, the back shin kneeling). Two things the reference shows
only in part are drawn from it: the drawn katana (its orange-wrapped hilt, gold tsuba and white blade, the blade's length
from the scabbard) on a teal forearm and violet gauntlet, at any angle as clean pixel lines; and the beetle's hind wings,
pewter membranes, under the lifted shell (user: "he keeps flying/hovering with his back wings (like rhino beetles)").

Planes (D4 rule 14): far (the shell and the wings), middle (the body), near (the drawn sword arm); a glow sheet (the eye and
the dissolve's edge). Grid sheets of CELL x CELL art px (exported 2x), COLUMNS columns, 2 px apart; the origin is the ground
under the body's middle. Effects: the slash wave, the rift, the shield, the gleam; the boss head icon, the bag and the Rift
Sigil. BezorroRigData.cs carries the frames, the cell and the points the code needs (the blade's tip, the hand).
"""
import argparse
import math
import os
import sys

from PIL import Image

ROOT = os.getcwd()
OUT = "Content/Bosses/Bezorro/"
RIG = OUT + "BezorroRigData.cs"

# ---------------------------------------------------------------------------------------------------------------------
# palette (the reference's own colours: the Bezorro ramps in cogpunk.gpl)
# ---------------------------------------------------------------------------------------------------------------------
PAL = {
    'o': (18, 7, 28),                                                       # outline
    'a': (35, 29, 63), 'b': (62, 56, 116), 'c': (89, 71, 136), 'd': (94, 92, 175), 'e': (111, 107, 187), 'f': (135, 128, 201),
    'P': (46, 46, 57), 'p': (74, 65, 96), 'q': (88, 79, 109), 'r': (130, 121, 147), 's': (149, 143, 161), 't': (165, 156, 184),
    'u': (172, 171, 178), 'v': (215, 215, 219),
    'i': (63, 98, 102), 'j': (79, 118, 120), 'k': (104, 148, 149),
    'm': (150, 114, 180), 'n': (192, 156, 215),
    'x': (181, 131, 11), 'y': (248, 210, 70),
    'F': (154, 60, 24), 'E': (203, 83, 22),
    'D': (161, 124, 116), 'C': (226, 190, 169),
    # effects only (existing palette colours): Steam 1-3, Aether 1-3, Ghost 4-5
    'S': (195, 200, 205), 'T': (238, 241, 243), 'W': (255, 255, 255),
    'A': (70, 58, 147), 'B': (124, 107, 224), 'G': (198, 189, 255),
    'J': (118, 220, 162), 'K': (196, 250, 214),
}
GPL = [  # (name, rgb) appended to art/palettes/cogpunk.gpl once
    ("Bezorro 0", PAL['o']),
    ("BezChitin 1", PAL['a']), ("BezChitin 2", PAL['b']), ("BezChitin 3", PAL['c']), ("BezChitin 4", PAL['d']),
    ("BezChitin 5", PAL['e']), ("BezChitin 6", PAL['f']),
    ("BezPewter 1", PAL['P']), ("BezPewter 2", PAL['p']), ("BezPewter 3", PAL['q']), ("BezPewter 4", PAL['r']),
    ("BezPewter 5", PAL['s']), ("BezPewter 6", PAL['t']),
    ("BezSilver 1", PAL['u']), ("BezSilver 2", PAL['v']),
    ("BezTeal 1", PAL['i']), ("BezTeal 2", PAL['j']), ("BezTeal 3", PAL['k']),
    ("BezLilac 1", PAL['m']), ("BezLilac 2", PAL['n']),
    ("BezGold 1", PAL['x']), ("BezGold 2", PAL['y']),
    ("BezEmber 1", PAL['F']), ("BezEmber 2", PAL['E']),
    ("BezCream 1", PAL['D']), ("BezCream 2", PAL['C']),
]

# ---------------------------------------------------------------------------------------------------------------------
# the model (art px; x from the left, y from the horn's tip; the feet on rows 43-44)
# ---------------------------------------------------------------------------------------------------------------------
BASE_RUNS = {
    0: [(13, 'oo')],
    1: [(12, 'offo')],
    2: [(11, 'ofedbo')],
    3: [(12, 'oodbo')],
    4: [(13, 'odbo')],
    5: [(5, 'oo'), (13, 'odbo')],
    6: [(4, 'ofo'), (13, 'odbo')],
    7: [(3, 'ofeo'), (13, 'oebbo')],
    8: [(3, 'ofbo'), (8, 'o'), (13, 'odbbooo')],
    9: [(2, 'ofeboouo'), (13, 'odbbouuo')],
    10: [(2, 'oeebboyo'), (13, 'odbboyuo')],
    11: [(3, 'obeeduoooo'), (13, 'edbbouso')],
    12: [(3, 'obeffeddddeouuooo')],
    13: [(4, 'obbbbdedbououooedo')],
    14: [(5, 'obboooooouuyoobdeo')],
    15: [(6, 'oooaaxyouuooabbdeo')],
    16: [(7, 'ouoqrqouokkoabdeo')],
    17: [(5, 'okkuorqpoujkkkoabbbo')],
    18: [(4, 'ojkkuoqprojkkkkyatbbo')],
    19: [(4, 'oykkurvvrojkkjxoatbbo')],
    20: [(1, 'oyouuuorvvvrokkuyooatbbo')],
    21: [(0, 'oyyFoooorvvvrouookkyatbbo')],
    22: [(1, 'oEEEouorrrqqopuokkuotbbo')],
    23: [(1, 'okjdboyxqqqpouokkokjtbbo')],
    24: [(1, 'ojjobyxuvqppoujkuuuotbbo')],
    25: [(2, 'ooooyxvvuuonnokuuoatbbo')],
    26: [(7, 'oouvvuoCobokjotbbo')],
    27: [(7, 'onnnoouDdboujotbbo')],
    28: [(5, 'okjonnmnnodbdoCoooooooo')],
    29: [(5, 'oukononnmobboDCCCCCFEyyo')],
    30: [(5, 'okjnokkjnoukjooDDDDFExo')],
    31: [(5, 'ouunouuunoujkoooaatooo')],
    32: [(5, 'ooonojkknoojkkooato')],
    33: [(6, 'oomouuuoopjuoooato')],
    34: [(5, 'oddbooooopqouuooto')],
    35: [(5, 'obdbo'), (15, 'ouo'), (20, 'oto')],
    36: [(6, 'okjo'), (14, 'oddbo'), (20, 'oo')],
    37: [(6, 'okjo'), (14, 'obbbo')],
    38: [(6, 'okjo'), (15, 'okjo')],
    39: [(6, 'okkjo'), (15, 'okko')],
    40: [(4, 'ooddbbo'), (16, 'okjo')],
    41: [(3, 'oedbdbbo'), (15, 'odddbo')],
    42: [(3, 'odododbo'), (15, 'odbodbo')],
    43: [(3, 'oo.o.oo'), (15, 'odo.do')],
    44: [(16, 'o..o')],
}
# what the sheathed sword's arm, hilt and drawn blade hide (rows 20-27): the thorax's shadowed left side and the beads
ARMLESS_RUNS = {
    20: [(1, '..')],
    21: [(0, '....opqr')],
    22: [(1, '...opqr')],
    23: [(1, '...oppqq')],
    24: [(1, '...ooqqqq')],
    25: [(2, '...oopppqoo')],
    26: [(7, 'oonnmno')],
    27: [(7, 'onnnooo')],
}
# the scabbard behind which the shell's lower half is hidden: rebuilt for the opened shell (rows 28-30)
SHELL_HIDDEN = {28: [(20, 'otbbo')], 29: [(20, 'oatbo')], 30: [(20, 'oatbo')]}

MODEL_W, MODEL_H = 30, 46
EYE = ((11, 15), (12, 15))                    # the eye's two pixels in BASE (dim gold, bright)
HINGE = (19, 14)                              # where the shell meets the back (its turn for flight)
SHOULDER = (7, 21)                            # the near arm's root, under the left pauldron (drawn sword)
SCABBARD_MOUTH = (14, 27)                     # the koiguchi (the sheathe's end)
GRIP_LEN, BLADE_LEN = 4, 17                   # the katana (art px): hilt behind the hand, blade beyond the tsuba

CELL = 64                                     # square cells (art px)
MODEL_AT = (20, 14)                           # BASE (0, 0) in the cell: the origin (the ground under the body) at
OX, OY = 32, 58                               # (OX, OY) = BASE (12, 44)
COLUMNS = 6
PAD = 2
WING_OPACITY = 0.62                           # the hind wings' membranes, see-through (BezorroVisuals.WingOpacity)


def runs_to_grid(runs, w=MODEL_W, h=MODEL_H):
    g = {}
    for y, segs in runs.items():
        for x0, s in segs:
            for i, ch in enumerate(s):
                if ch != '.':
                    g[(x0 + i, y)] = ch
                else:
                    g.pop((x0 + i, y), None)
    return g


def base_model():
    return runs_to_grid(BASE_RUNS)


def armless_model():
    g = base_model()
    for y, segs in ARMLESS_RUNS.items():
        for x0, s in segs:
            for i, ch in enumerate(s):
                if ch == '.':
                    g.pop((x0 + i, y), None)
                else:
                    g[(x0 + i, y)] = ch
    return g


# ---------------------------------------------------------------------------------------------------------------------
# the parts (masks over BASE)
# ---------------------------------------------------------------------------------------------------------------------
ARM_PIXELS = set()
for y, xs in {20: range(1, 3), 21: range(0, 8), 22: range(1, 8), 23: range(1, 9), 24: range(1, 10), 25: range(2, 13),
              26: range(7, 14), 27: [13]}.items():
    for x in xs:
        ARM_PIXELS.add((x, y))


def part_of(x, y, armless=False):
    """'H' head and horns, 'L' the shell, 'A' the sheathed sword's arm, 'G' the front (left) leg, 'R' the back leg, 'T' torso."""
    if not armless and (x, y) in ARM_PIXELS:
        return 'A'
    if y <= 12:
        return 'H'
    if y <= 15:
        return 'L' if x >= 18 else 'H'
    if y == 16:
        return 'L' if x >= 19 else 'T'
    if y <= 27:
        return 'L' if x >= (21 if y == 23 else 20) else 'T'
    if y <= 30:
        return 'T'
    if y == 31:
        return 'L' if 21 <= x <= 24 else 'T'
    if y <= 37 and x >= 20:
        return 'L'
    if 34 <= y <= 43 and x <= (9 if y == 34 else 10):
        return 'G'
    if 36 <= y <= 44 and 14 <= x <= 21:
        return 'R'
    return 'T'


def split(g, armless=False):
    parts = {k: {} for k in 'HLAGRT'}
    for (x, y), ch in g.items():
        parts[part_of(x, y, armless)][(x, y)] = ch
    return parts


def shell_full():
    """The shell with the part the scabbard hides (rows 28-30) rebuilt, for flight."""
    s = dict(split(base_model())['L'])
    s.update(runs_to_grid(SHELL_HIDDEN))
    return s


# ---------------------------------------------------------------------------------------------------------------------
# transforms
# ---------------------------------------------------------------------------------------------------------------------
def shift(part, dx, dy):
    return {(x + dx, y + dy): c for (x, y), c in part.items()}


def shear(part, top, bottom, dx_bottom, lift=0):
    """Rows from `top` (no shift) to `bottom` (dx_bottom) shift sideways in proportion: a leg swinging from the hip."""
    out = {}
    span = max(1, bottom - top)
    for (x, y), c in part.items():
        k = 0 if y <= top else round(dx_bottom * min(1.0, (y - top) / span))
        out[(x + k, y - lift)] = c
    return out


def squash(part, cut_from, rows):
    """Removes `rows` rows starting at `cut_from` and pulls the rows below up (a bent knee under the kusazuri)."""
    out = {}
    for (x, y), c in part.items():
        if cut_from <= y < cut_from + rows:
            continue
        out[(x, y - rows if y >= cut_from + rows else y)] = c
    return out


def _scale2x(g, w, h):
    out = {}
    for y in range(h):
        for x in range(w):
            e = g.get((x, y))
            if e is None:
                continue
            b, d, f, hh = g.get((x, y - 1)), g.get((x - 1, y)), g.get((x + 1, y)), g.get((x, y + 1))
            e0 = d if (d == b and b != f and d != hh) else e
            e1 = f if (b == f and b != d and f != hh) else e
            e2 = d if (d == hh and d != b and hh != f) else e
            e3 = f if (hh == f and d != hh and b != f) else e
            out[(2 * x, 2 * y)], out[(2 * x + 1, 2 * y)], out[(2 * x, 2 * y + 1)], out[(2 * x + 1, 2 * y + 1)] = e0, e1, e2, e3
    return {k: v for k, v in out.items() if v is not None}


def rotsprite(part, angle_deg, pivot):
    """RotSprite (scale2x three times, turn, sample back): a part turned by `angle_deg` (clockwise on screen) round `pivot`."""
    if not part:
        return {}
    xs = [x for x, _ in part]
    ys = [y for _, y in part]
    x0, y0 = min(xs) - 1, min(ys) - 1
    w, h = max(xs) - x0 + 2, max(ys) - y0 + 2
    g = {(x - x0, y - y0): c for (x, y), c in part.items()}
    for _ in range(3):
        g = _scale2x(g, w, h)
        w, h = w * 2, h * 2
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    px, py = (pivot[0] - x0 + 0.5) * 8, (pivot[1] - y0 + 0.5) * 8
    out = {}
    r = int(math.hypot(w, h) / 8) + 2
    cx, cy = pivot
    for oy in range(cy - r, cy + r + 1):
        for ox in range(cx - r, cx + r + 1):
            # the destination pixel's centre in big space, turned back
            bx, by = (ox - x0 + 0.5) * 8 - px, (oy - y0 + 0.5) * 8 - py
            sx = ca * bx + sa * by + px
            sy = -sa * bx + ca * by + py
            c = g.get((int(math.floor(sx)), int(math.floor(sy))))
            if c is not None:
                out[(ox, oy)] = c
    return out


def merge(*layers):
    out = {}
    for layer in layers:
        out.update(layer)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# drawn things: the katana and arm, the wings
# ---------------------------------------------------------------------------------------------------------------------
def line(x0, y0, x1, y1):
    """Bresenham's pixels from (x0, y0) to (x1, y1) inclusive."""
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return pts
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def outline(layer, colour='o', only_open=True):
    """A one-pixel outline round `layer`'s pixels (8-neighbours) on empty pixels."""
    out = dict(layer)
    for (x, y) in list(layer):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in layer:
                    out.setdefault(q, colour)
    return out


def katana(hand, angle_deg, blade_len=BLADE_LEN):
    """The drawn katana gripped at `hand` (art px), its blade pointing `angle_deg` (0 right, 90 down): the orange-wrapped
    hilt and yellow pommel behind the hand, the gold tsuba, then the blade: a white edge line and a silver back line (below a
    level blade, right of an upright one), the tip one bright pixel. `blade_len` shortens a blade going into the scabbard.
    Returns (pixels, tip, tsuba)."""
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    hx, hy = hand
    px = {}
    for k in range(1, GRIP_LEN + 1):
        q = (round(hx - ux * k), round(hy - uy * k))
        px[q] = 'y' if k == GRIP_LEN else ('E' if k % 2 else 'F')
    t = (round(hx + ux * 1.5), round(hy + uy * 1.5))
    nx, ny = -uy, ux
    for s in (-1, 0, 1):
        q = (round(t[0] + nx * s), round(t[1] + ny * s))
        px[q] = 'y' if s <= 0 else 'x'
    start = (round(hx + ux * 2.5), round(hy + uy * 2.5))
    tip = (round(hx + ux * (2.5 + blade_len)), round(hy + uy * (2.5 + blade_len)))
    edge = line(start[0], start[1], tip[0], tip[1])
    off = (0, 1) if abs(uy) < 0.7 else (1, 0)
    for i, q in enumerate(edge):
        px[q] = 'v' if i < len(edge) - 1 else 'T'
        if i < len(edge) - 2:
            b = (q[0] + off[0], q[1] + off[1])
            if b not in px:
                px[b] = 'u'
    return px, tip, t


def arm(shoulder, hand):
    """The near forearm from under the pauldron to the hand (teal, lit from the top-left), the violet gauntlet on the hand."""
    sx, sy = shoulder
    hx, hy = hand
    out = {}
    length = math.hypot(hx - sx, hy - sy)
    ux, uy = ((hx - sx) / length, (hy - sy) / length) if length > 0 else (1.0, 0.0)
    nx, ny = -uy, ux
    x0, x1 = min(sx, hx) - 3, max(sx, hx) + 3
    y0, y1 = min(sy, hy) - 3, max(sy, hy) + 3
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            vx, vy = x - sx, y - sy
            t = vx * ux + vy * uy
            if t < 0 or t > length:
                continue
            d = vx * nx + vy * ny
            if abs(d) <= 1.1:
                # the lit side is the one facing up-left
                lit = (nx * -0.7 + ny * -0.7) * d
                out[(x, y)] = 'k' if lit > 0.3 else ('i' if lit < -0.3 else 'j')
    for gx in range(hx - 1, hx + 2):
        for gy in range(hy - 1, hy + 2):
            out[(gx, gy)] = 'b'
    out[(hx - 1, hy - 1)] = 'd'
    out[(hx, hy - 1)] = 'd'
    out[(hx - 1, hy)] = 'd'
    return out


def wing(hinge, angle_deg, length=18, width=4.2, far=False):
    """A hind wing hinged at `hinge`, pointing `angle_deg` (0 back, -90 up): a lilac membrane (drawn see-through by the code,
    its own sheet), two veins and the leading edge in the shell's violet; the far wing a step darker."""
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    hx, hy = hinge
    fill, vein, lead = ('m', 'b', 'a') if far else ('n', 'm', 'b')
    out = {}
    for y in range(hy - length - 3, hy + length + 4):
        for x in range(hx - length - 3, hx + length + 4):
            vx, vy = x + 0.5 - hx, y + 0.5 - hy
            t = vx * ux + vy * uy
            d = vx * nx + vy * ny
            if t < 0.5 or t > length:
                continue
            half = width * math.sin(math.pi * min(1.0, t / length) ** 0.8) + 0.5
            if d < -1.0 or d > half:
                continue
            ch = fill
            if t > 3 and (abs(d - half * 0.45) < 0.5 or abs(d - half * 0.8) < 0.4 and t > length * 0.4):
                ch = vein
            if d < 0.0:
                ch = lead
            out[(x, y)] = ch
    return out


# ---------------------------------------------------------------------------------------------------------------------
# poses
# ---------------------------------------------------------------------------------------------------------------------
class Pose:
    def __init__(self, name, body=(0, 0), head=(0, 0), shell='closed', shell_dy=0, wings=None, legs=('stand', 'stand'),
                 legL=(0, 0), legR=(0, 0), sword=None, lean=0):
        self.name, self.body, self.head, self.shell, self.shell_dy = name, body, head, shell, shell_dy
        self.wings, self.legs, self.legL, self.legR, self.sword, self.lean = wings, legs, legL, legR, sword, lean


LEG_TOP_L, LEG_BOT_L = 34, 43
LEG_TOP_R, LEG_BOT_R = 36, 44


def pose_legs(parts, p):
    gl, gr = parts['G'], parts['R']
    kl, kr = p.legs
    (ldx, ldy), (rdx, rdy) = p.legL, p.legR
    if kl == 'kneel_up':                                    # the front leg: foot planted forward, the shin upright under the knee
        gl = squash(gl, 36, 3)
        gl = shift(shear(gl, LEG_TOP_L, LEG_BOT_L - 3, -2), 0, 3)
    elif kl == 'dangle':
        gl = shear(gl, LEG_TOP_L, LEG_BOT_L, 1)
    if kr == 'kneel_down':                                  # the back leg: the knee on the ground, the shin flat behind it
        knee = {q: c for q, c in gr.items() if q[1] <= 38}
        shin = {q: c for q, c in gr.items() if q[1] > 38}
        shin = rotsprite(shin, -90, (16, 39))
        gr = merge(shin, knee)
    elif kr == 'dangle':
        gr = shear(gr, LEG_TOP_R, LEG_BOT_R, 2)
    gl = shift(shear(gl, LEG_TOP_L, LEG_BOT_L, ldx), 0, ldy) if kl in ('stand', 'swing') else shift(gl, 0, ldy)
    gr = shift(shear(gr, LEG_TOP_R, LEG_BOT_R, rdx), 0, rdy) if kr in ('stand', 'swing') else shift(gr, 0, rdy)
    return gl, gr


def compose(p):
    """(far, wings, shell, middle, near, glow, points, offset) of pose `p` in BASE coordinates: the lifted shell, the hind
    wings, the closed shell, the body, the drawn sword's arm, the eye; and the body's offset (the code shifts the flight's shell
    and wings by it, so they ride any pose in the air)."""
    drawn = p.sword is not None
    model = armless_model() if drawn else base_model()
    parts = split(model, armless=drawn)
    bx, by = p.body
    hx, hy = p.head
    far, wings = {}, {}
    if p.shell == 'closed':
        shell = shift(parts['L'], bx + p.lean, by + p.shell_dy)
    else:
        far = shift(rotsprite(shell_full(), p.shell, HINGE), bx + p.lean, by + p.shell_dy)
        shell = {}
    if p.wings is not None:
        hinge = (HINGE[0] + bx + p.lean, HINGE[1] + by + 2)
        back = wing((hinge[0] + 1, hinge[1] - 1), p.wings - 16, far=True)
        front = wing(hinge, p.wings)
        wings = merge(outline(back, 'a'), outline(front, 'a'))
    gl, gr = pose_legs(parts, p)
    torso = shift(parts['T'], bx + p.lean, by)
    head = shift(parts['H'], bx + p.lean + hx, by + hy)
    middle = merge(gr, gl, torso, head)
    if not drawn:
        middle = merge(middle, shift(parts['A'], bx + p.lean, by))
    near, points = {}, {}
    if drawn:
        hand, angle = p.sword[0], p.sword[1]
        length = p.sword[2] if len(p.sword) > 2 else BLADE_LEN
        hand = (hand[0] + bx + p.lean, hand[1] + by)
        sh = (SHOULDER[0] + bx + p.lean, SHOULDER[1] + by)
        blade, tip, tsuba = katana(hand, angle, length)
        a = arm(sh, hand)
        near = outline(merge(blade, a))
        points = {'tip': tip, 'hand': hand}
    else:
        points = {'tip': (SCABBARD_MOUTH[0] + bx + p.lean, SCABBARD_MOUTH[1] + by), 'hand': (5 + bx + p.lean, 23 + by)}
    glow = {}
    for (ex, ey), ch in zip(EYE, ('x', 'y')):
        glow[(ex + bx + p.lean + hx, ey + by + hy)] = ch
    return far, wings, shell, middle, near, glow, points, (bx + p.lean, by)


def walk_pose(i, n=8):
    """Walk frame i of n facing left: each foot swings 3 art px either side of its rest; the one going back (planted, the
    body passing over it) stays down, the one coming forward lifts a pixel; the body is lowest with the feet apart. With
    WalkStep (3 game px a frame) a planted foot keeps its place on the ground."""
    ph = i / n * 2 * math.pi
    swing = 3
    ldx = round(-swing * math.cos(ph))                     # frame 0: the front (left) foot forward
    rdx = -ldx
    lift_l = 1 if math.sin(ph) < -0.5 else 0               # coming forward again (frames 5-7)
    lift_r = 1 if math.sin(ph) > 0.5 else 0                # frames 1-3
    bob = 1 if abs(math.cos(ph)) > 0.9 else 0
    return Pose('walk%d' % i, body=(0, bob), legs=('swing', 'swing'), legL=(ldx, -lift_l), legR=(rdx, -lift_r), shell_dy=0)


def frames():
    out = []
    # 0-5 idle: a one-pixel breath, the shell a frame behind
    bob = (0, 0, 1, 1, 1, 0)
    lag = (0, 0, 0, 1, 1, 1)
    for i in range(6):
        out.append(Pose('idle%d' % i, body=(0, bob[i]), shell_dy=lag[i] - bob[i]))
    # 6-13 walk
    for i in range(8):
        out.append(walk_pose(i))
    # 14-19 hover: the shell lifted, the wings beating, the legs hanging
    beat = (-62, -36, -8, 18, -4, -38)
    for i in range(6):
        b = 0 if i in (0, 1, 5) else 1
        out.append(Pose('hover%d' % i, body=(0, b - 2), shell=-78, wings=beat[i], legs=('dangle', 'dangle'),
                        legL=(0, -2 + b), legR=(0, -2 + b)))
    # 20-21 the iaido crouch (sheathed): the Z's charge, the dodge
    out.append(Pose('crouch0', body=(0, 3), legL=(-2, 0), legR=(2, 0), lean=-1))
    out.append(Pose('crouch1', body=(0, 4), legL=(-2, 0), legR=(2, 0), lean=-1))
    # 22-23 guard (the parry): drawn, the blade up before him
    out.append(Pose('guard0', body=(0, 1), legL=(-1, 0), legR=(1, 0), sword=((4, 26), 248)))
    out.append(Pose('guard1', body=(0, 2), legL=(-1, 0), legR=(1, 0), sword=((4, 27), 252)))
    # 24-27 the cuts: wind-up, strike, follow-through, rising cut
    out.append(Pose('windup', body=(0, 1), legL=(-1, 0), legR=(2, 0), sword=((10, 13), 300), lean=1))
    out.append(Pose('strike', body=(0, 2), legL=(-3, 0), legR=(3, 0), sword=((1, 24), 168), lean=-2))
    out.append(Pose('follow', body=(0, 2), legL=(-3, 0), legR=(3, 0), sword=((6, 30), 40), lean=-1))
    out.append(Pose('rising', body=(0, 1), legL=(-2, 0), legR=(2, 0), sword=((2, 17), 215), lean=-1))
    # 28 the dash: lunging, the blade forward
    out.append(Pose('dash', body=(0, 3), legL=(-3, 0), legR=(4, 0), sword=((0, 23), 184), lean=-3, head=(-1, 0)))
    # 29-31 after the cut, and the sheathe
    out.append(Pose('postslash', body=(0, 4), legL=(-3, 0), legR=(3, 0), sword=((0, 27), 172), lean=-2, head=(0, 1)))
    out.append(Pose('sheathe0', body=(0, 3), legL=(-2, 0), legR=(2, 0), sword=((4, 24), 17, 8), lean=-1))
    out.append(Pose('sheathe1', body=(0, 2), legL=(-1, 0), legR=(1, 0), sword=((9, 25), 17, 3)))
    # 32-33 the charge under the shield: the blade upright before him
    out.append(Pose('charge0', body=(0, 2), legL=(-2, 0), legR=(2, 0), sword=((5, 25), 272)))
    out.append(Pose('charge1', body=(0, 3), legL=(-2, 0), legR=(2, 0), sword=((5, 26), 272)))
    # 34-35 stunned: bowed, the blade's tip on the ground
    out.append(Pose('stun0', body=(0, 3), head=(-1, 1), legL=(-1, 0), legR=(1, 0), sword=((5, 29), 130, 13), lean=-1))
    out.append(Pose('stun1', body=(0, 4), head=(-1, 2), legL=(-1, 0), legR=(1, 0), sword=((5, 29), 126, 13), lean=-1))
    # 36 the last bow: kneeling, the sword planted
    kneel = Pose('kneel', body=(0, 6), head=(-1, 2), legs=('kneel_up', 'kneel_down'), legR=(0, 5), sword=((4, 29), 92, 7),
                 lean=-1)
    out.append(kneel)
    return out


NAMES = None


# ---------------------------------------------------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------------------------------------------------
def to_cell(layer):
    """BASE coordinates to cell coordinates (pixels outside the cell dropped)."""
    out = {}
    for (x, y), c in layer.items():
        X, Y = x + MODEL_AT[0], y + MODEL_AT[1]
        if 0 <= X < CELL and 0 <= Y < CELL:
            out[(X, Y)] = c
    return out


def despeckle(layer):
    """Lone pixels (all four neighbours another single colour) take that colour; outline nubs (an outline pixel with one
    filled neighbour and nothing else round it) go."""
    out = dict(layer)
    for (x, y), c in layer.items():
        n = [layer.get((x + 1, y)), layer.get((x - 1, y)), layer.get((x, y + 1)), layer.get((x, y - 1))]
        if c == 'o' and sum(1 for v in n if v is not None) == 1 and all(layer.get((x + dx, y + dy)) is None for dx, dy in
                                                                       ((1, 1), (1, -1), (-1, 1), (-1, -1))):
            out.pop((x, y))
    return out


def dissolve(layers, k, steps=6):
    """Step k of the last bow's dissolve: pixels whose hash is under the threshold are gone, a band just over it glows."""
    th = (k + 1) / steps
    edge = 0.08
    res = []
    glow = {}
    for layer in layers:
        out = {}
        for (x, y), c in layer.items():
            h = (x * 0x27D4EB2D ^ y * 0x165667B1) & 0xFFFFFFFF
            h = ((h ^ (h >> 15)) * 0x85EBCA6B) & 0xFFFFFFFF
            h ^= h >> 13
            v = (h & 0xFFFF) / 65535.0
            v = 0.55 * v + 0.45 * (1.0 - (y / CELL))       # the dissolve climbs from the feet to the horns
            if v < th - edge:
                continue
            if v < th:
                out[(x, y)] = 'G'
                glow[(x, y)] = 'G'
                continue
            out[(x, y)] = c
        res.append(out)
    return res, glow


def render(layer):
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    for (x, y), c in layer.items():
        img.putpixel((x, y), PAL[c] + (255,))
    return img


def darker(layer):
    """The far plane one ramp step darker (D4 rule 14)."""
    step = {'f': 'e', 'e': 'd', 'd': 'b', 'c': 'b', 'b': 'a', 'a': 'o', 't': 's', 's': 'r', 'r': 'q', 'q': 'p', 'p': 'P',
            'v': 'u', 'u': 's', 'k': 'j', 'j': 'i', 'n': 'm'}
    return {q: step.get(c, c) for q, c in layer.items()}


def grid_sheet(cells, scale=2):
    rows = (len(cells) + COLUMNS - 1) // COLUMNS
    w = COLUMNS * (CELL * scale + PAD) - PAD
    h = rows * (CELL * scale + PAD) - PAD
    sheet = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        col, row = i % COLUMNS, i // COLUMNS
        sheet.paste(c.resize((CELL * scale, CELL * scale), Image.NEAREST), (col * (CELL * scale + PAD), row * (CELL * scale + PAD)))
    return sheet


def build():
    poses = frames()
    cells = {'far': [], 'wings': [], 'shell': [], 'mid': [], 'near': [], 'glow': []}
    names, points, offsets = [], [], []
    for p in poses:
        far, wings, shell, mid, near, glow, pts, off = compose(p)
        cells['far'].append(despeckle(to_cell(far)))
        cells['wings'].append(to_cell(wings))
        cells['shell'].append(to_cell(shell))
        cells['mid'].append(despeckle(to_cell(mid)))
        cells['near'].append(to_cell(near))
        cells['glow'].append(to_cell(glow))
        names.append(p.name)
        points.append(pts)
        offsets.append(off)
    kneel = len(poses) - 1
    for k in range(6):
        (f, sh, m, n), g = dissolve([cells['far'][kneel], cells['shell'][kneel], cells['mid'][kneel], cells['near'][kneel]], k)
        for key, layer in (('far', f), ('shell', sh), ('mid', m), ('near', n), ('glow', g), ('wings', {})):
            cells[key].append(layer)
        names.append('dissolve%d' % k)
        points.append(points[kneel])
        offsets.append(offsets[kneel])
    return cells, names, points, offsets


# ---------------------------------------------------------------------------------------------------------------------
# effects and items
# ---------------------------------------------------------------------------------------------------------------------
def slash_wave():
    """The slash wave (the counter, the flurry): a crescent 20 x 36 art px facing right (its convex side forward), a white
    core (Steam) inside violet edges, 3 frames shimmering. Its hitbox: the crescent's middle."""
    W, H = 20, 36
    frames_ = []
    for f in range(3):
        g = {}
        for y in range(H):
            for x in range(W):
                u = (y + 0.5 - H / 2) / (H / 2)              # -1..1 along the arc
                if abs(u) >= 1:
                    continue
                front = 15.5 - 9.0 * u * u                    # the convex edge's x
                thick = 6.0 * (1 - u * u) ** 0.7 + 0.6
                back = front - thick
                cx = x + 0.5
                if cx > front or cx < back:
                    continue
                k = (front - cx) / max(thick, 0.1)
                wob = ((x * 7 + y * 13 + f * 5) % 9) / 9.0 * 0.12
                if k < 0.22 + wob:
                    ch = 'W' if abs(u) < 0.55 else 'T'
                elif k < 0.45:
                    ch = 'T' if abs(u) < 0.7 else 'S'
                elif k < 0.7:
                    ch = 'G'
                elif k < 0.88:
                    ch = 'B'
                else:
                    ch = 'A'
                g[(x, y)] = ch
        frames_.append(g)
    return frames_, (W, H)


def rift_frames():
    """The rift (the intro): a tear in the air 26 x 64 art px, opening (4), shimmering (4), closing (3): an outline-dark core,
    banded violet and aether walls with jade sparks, its edge torn."""
    W, H = 26, 64
    opening = (0.18, 0.42, 0.7, 1.0)
    loop = (1.0, 1.0, 1.0, 1.0)
    closing = (0.65, 0.35, 0.12)
    widths = list(opening) + list(loop) + list(closing)
    out = []
    for f, wk in enumerate(widths):
        g = {}
        for y in range(H):
            v = (y + 0.5 - H / 2) / (H / 2)
            if abs(v) >= 1:
                continue
            tear = ((y * 37 + f * 11) % 7 - 3) * 0.35          # torn edge
            half = (W / 2 - 1.5) * (1 - v * v) ** 0.6 * wk + (tear * wk if abs(v) < 0.92 else 0)
            for x in range(W):
                d = abs(x + 0.5 - W / 2)
                if d > half:
                    continue
                k = d / max(half, 0.1)
                band = (y * 3 + f * 2 + int(d * 2)) % 6
                if k < 0.35:
                    ch = 'o'
                elif k < 0.55:
                    ch = 'a' if band < 3 else 'b'
                elif k < 0.75:
                    ch = 'A' if band < 4 else 'd'
                elif k < 0.9:
                    ch = 'B'
                else:
                    ch = 'G'
                g[(x, y)] = ch
        # jade sparks on the walls (the Nagas' time)
        for s in range(5):
            sy = (s * 13 + f * 7) % (H - 8) + 4
            v = (sy + 0.5 - H / 2) / (H / 2)
            half = (W / 2 - 1.5) * max(0.0, 1 - v * v) ** 0.6 * wk
            if half > 2:
                sx = int(W / 2 + (half - 1) * (1 if s % 2 else -1))
                if (sx, sy) in g:
                    g[(sx, sy)] = 'K' if f % 2 else 'J'
        out.append(g)
    return out, (W, H)


def shield_frames():
    """The shield (the charge): a bubble 34 x 48 art px, a hex lattice of aether light round its rim, shimmering (4), then
    cracked (2: under two thirds and under a third)."""
    W, H = 34, 48
    out = []
    for f in range(6):
        g = {}
        for y in range(H):
            for x in range(W):
                ux = (x + 0.5 - W / 2) / (W / 2)
                uy = (y + 0.5 - H / 2) / (H / 2)
                r = math.hypot(ux, uy)
                if r > 1:
                    continue
                hexa = ((x // 3 + (y // 3) % 2) + y // 3 + f) % 4 == 0
                if r > 0.93:
                    ch = 'G'
                elif r > 0.84:
                    ch = 'B'
                elif r > 0.72 and hexa:
                    ch = 'A'
                else:
                    continue
                g[(x, y)] = ch
        if f >= 4:
            cracks = [((W // 2, 3), (W // 2 - 6, 18)), ((W // 2 - 6, 18), (W // 2 + 2, 30)), ((W - 4, 14), (W // 2 + 4, 22))]
            if f == 5:
                cracks += [((4, 24), (12, 30)), ((12, 30), (8, 42)), ((W // 2 + 2, 30), (W - 6, 40))]
            for (a, b) in cracks:
                for q in line(a[0], a[1], b[0], b[1]):
                    g[q] = 'W'
        out.append(g)
    return out, (W, H)


def gleam_frames():
    """A four-point gleam (the guard, the charge's glint): 11 x 11 art px, growing and fading, 4 frames."""
    W = H = 11
    out = []
    for f, r in enumerate((2, 4, 5, 3)):
        g = {}
        c = W // 2
        for k in range(-r, r + 1):
            ch = 'W' if abs(k) <= max(1, r // 3) else ('T' if abs(k) <= r - 1 else 'G')
            g[(c + k, c)] = ch
            g[(c, c + k)] = ch
        if r >= 4:
            for d in (-1, 1):
                g[(c + d, c + d)] = 'T'
                g[(c + d, c - d)] = 'T'
        out.append(g)
    return out, (W, H)


def head_icon():
    """The boss head for the map: the helmet, the eye and both horns (BASE rows 0-16) shrunk by half by majority."""
    g = split(base_model())['H']
    out = {}
    for ty in range(0, 9):
        for tx in range(0, 12):
            votes = {}
            for dy in (0, 1):
                for dx in (0, 1):
                    c = g.get((tx * 2 + dx + 1, ty * 2 + dy))
                    if c is not None:
                        votes[c] = votes.get(c, 0) + (0.9 if c == 'o' else (2.0 if c in 'xy' else 1.0))
            if sum(votes.values()) >= 1.5:
                out[(tx, ty)] = max(votes.items(), key=lambda kv: kv[1])[0]
    out[(6, 7)] = 'y'
    return outline({q: c for q, c in out.items() if c != 'o'})


BAG_ROWS = (
    ".....oooooo.....",
    "....oyxxxxyo....",
    ".....oxxxxo.....",
    "....obbddbbo....",
    "...obddeedbbo...",
    "..obdeffeddbbo..",
    "..obdeeeddbbbo..",
    ".obddeedddbbbao.",
    ".obdeyyyyydbbao.",
    ".obddyoooydbbao.",
    ".obdddyyydbbbao.",
    ".obbdddddbbbaao.",
    "..obbbbbbbbaao..",
    "..oobbbbbbaaoo..",
    "....oooooooo....",
)

SIGIL_ROWS = (
    "......oooo......",
    ".....oqrrqo.....",
    "....oqrssrqo....",
    "...oqrsBBsrqo...",
    "..oqrsBGGBsrqo..",
    "..oqrBGooGBrqo..",
    ".oqrsBGooGBsrqo.",
    ".oqrsBGGGGBsrqo.",
    ".oqrrsBBBBsrrqo.",
    "..oqrrssssrrqo..",
    "..oqqrrrrrrqqo..",
    "...opqqqqqqpo...",
    "....oppppppo....",
    ".....oooooo.....",
)


def item(rows):
    return {(x, y): c for y, r in enumerate(rows) for x, c in enumerate(r) if c != '.'}


def image_of(g, w, h, scale=2):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), c in g.items():
        if 0 <= x < w and 0 <= y < h:
            img.putpixel((x, y), PAL[c] + (255,))
    return img.resize((w * scale, h * scale), Image.NEAREST)


def strip(frames_, size, gap=2, scale=2):
    w, h = size
    out = Image.new("RGBA", (w * scale, len(frames_) * (h * scale + gap) - gap), (0, 0, 0, 0))
    for i, g in enumerate(frames_):
        out.paste(image_of(g, w, h, scale), (0, i * (h * scale + gap)))
    return out


def save(img, rel):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


# ---------------------------------------------------------------------------------------------------------------------
# palette and rig data
# ---------------------------------------------------------------------------------------------------------------------
def ensure_palette():
    path = os.path.join(ROOT, "art/palettes/cogpunk.gpl")
    text = open(path, encoding="utf-8").read()
    if "Bezorro 0" in text:
        return
    lines = ["#", "# Bezorro (2026-12-15, 0.44.0): the Fundamental Ruins' guardian, the user's own design's colours (its violet chitin,",
             "# lilac-grey pewter and silver plate, blue-teal armour, lilac beads, lemon gold, ember and cream sword fittings)."]
    for name, (r, g, b) in GPL:
        lines.append("%3d %3d %3d\t%s #%02x%02x%02x" % (r, g, b, name, r, g, b))
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        if not text.endswith("\n"):
            f.write("\n")
        f.write("\n".join(lines) + "\n")


def write_rig(names, points, offsets, frame_count):
    def idx(n):
        return names.index(n)

    def pt(n, key):
        x, y = points[idx(n)][key]
        return (x + MODEL_AT[0] - OX) * 2, (y + MODEL_AT[1] - OY) * 2

    lines = [
        "// Generated by art/bosses/bezorro/make_bezorro_art.py: do not edit (0.44.0, 2026-12-15).",
        "namespace Cogpunk.Content.Bosses.Bezorro",
        "{",
        "\t/// <summary>Bezorro's grid sheets (game px, facing left): far (the shell, the wings), middle (the body), near (the drawn",
        "\t/// sword's arm), glow (the eye); equal square cells in <see cref=\"Columns\"/> columns, 2 px apart; the origin is the ground",
        "\t/// under the body's middle. Points are from the origin, facing left.</summary>",
        "\tpublic static class BezorroRigData",
        "\t{",
        "\t\tpublic const int Cell = %d, CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d, Padding = %d;" % (
            CELL * 2, CELL * 2, CELL * 2, OX * 2, OY * 2, frame_count, COLUMNS, PAD),
        "\t\tpublic const int Idle = %d, IdleFrames = 6, Walk = %d, WalkFrames = 8, Hover = %d, HoverFrames = 6;" % (
            idx('idle0'), idx('walk0'), idx('hover0')),
        "\t\tpublic const int Crouch = %d, Guard = %d, Windup = %d, Strike = %d, Follow = %d, Rising = %d, Dash = %d;" % (
            idx('crouch0'), idx('guard0'), idx('windup'), idx('strike'), idx('follow'), idx('rising'), idx('dash')),
        "\t\tpublic const int PostSlash = %d, Sheathe = %d, Charge = %d, Stun = %d, Kneel = %d, Dissolve = %d, DissolveFrames = 6;" % (
            idx('postslash'), idx('sheathe0'), idx('charge0'), idx('stun0'), idx('kneel'), idx('dissolve0')),
        "\t\t/// <summary>Game px the body moves per walk frame (the feet's swing: 3 art px each way).</summary>",
        "\t\tpublic const int WalkStep = 3;",
    ]
    for n, nm in (('strike', 'Strike'), ('rising', 'Rising'), ('dash', 'Dash'), ('postslash', 'PostSlash'), ('guard0', 'Guard'),
                  ('charge0', 'Charge'), ('windup', 'Windup')):
        tx, ty = pt(n, 'tip')
        hx, hy = pt(n, 'hand')
        lines.append("\t\tpublic const int %sTipX = %d, %sTipY = %d, %sHandX = %d, %sHandY = %d;" % (nm, tx, nm, ty, nm, hx, nm, hy))
    ex, ey = (EYE[1][0] + MODEL_AT[0] - OX) * 2, (EYE[1][1] + MODEL_AT[1] - OY) * 2
    lines += [
        "\t\t/// <summary>Each frame's body offset from the base pose (game px, facing left): the flight's shell and wings follow it.</summary>",
        "\t\tpublic static readonly sbyte[] BodyX = { %s };" % ", ".join(str(o[0] * 2) for o in offsets),
        "\t\tpublic static readonly sbyte[] BodyY = { %s };" % ", ".join(str(o[1] * 2) for o in offsets),
        "\t\t/// <summary>The eye (idle), and the body's box: its sprite's body without the horns (1.5 times a player's).</summary>",
        "\t\tpublic const int EyeX = %d, EyeY = %d;" % (ex, ey),
        "\t\tpublic const int BodyWidth = 30, BodyHeight = 64;",
        "\t}",
        "}",
    ]
    with open(os.path.join(ROOT, RIG), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", default=None, help="a folder for the contact sheet and test strips")
    args = ap.parse_args()
    ensure_palette()
    cells, names, points, offsets = build()
    for key, suffix in (('mid', ""), ('far', "_Far"), ('wings', "_Wings"), ('shell', "_Shell"), ('near', "_Near"), ('glow', "_Glow")):
        save(grid_sheet([render(c) for c in cells[key]]), OUT + "Bezorro" + suffix + ".png")
    write_rig(names, points, offsets, len(names))
    wave, ws = slash_wave()
    save(strip(wave, ws), OUT + "Projectiles/BezorroSlash.png")
    rift, rs = rift_frames()
    save(strip(rift, rs), OUT + "BezorroRift.png")
    sh, ss = shield_frames()
    save(strip(sh, ss), OUT + "BezorroShield.png")
    gl, gs = gleam_frames()
    save(strip(gl, gs), OUT + "BezorroGleam.png")
    icon = head_icon()
    xs = [x for x, _ in icon]
    ys = [y for _, y in icon]
    icon = {(x - min(xs), y - min(ys)): c for (x, y), c in icon.items()}
    save(image_of(icon, max(xs) - min(xs) + 1, max(ys) - min(ys) + 1), OUT + "Bezorro_Head_Boss.png")
    save(image_of(item(BAG_ROWS), 16, 15), OUT + "Items/BezorroBag.png")
    save(image_of(item(SIGIL_ROWS), 16, 14), OUT + "Items/RiftSigil.png")
    print("Bezorro: %d frames (%s), cell %d px" % (len(names), ", ".join(names), CELL * 2))
    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        contact(cells, names, os.path.join(args.preview, "bezorro_contact.png"))


def compose_image(cells, i):
    """Frame i as the game draws it: far, wings (see-through), middle, near, glow."""
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    img.alpha_composite(render(cells['far'][i]))
    w = render(cells['wings'][i])
    alpha = w.getchannel('A').point(lambda v: int(v * WING_OPACITY))
    w.putalpha(alpha)
    img.alpha_composite(w)
    for key in ('shell', 'mid', 'near', 'glow'):
        img.alpha_composite(render(cells[key][i]))
    return img


def contact(cells, names, path, scale=3):
    from PIL import ImageDraw
    n = len(names)
    cols = 8
    rows = (n + cols - 1) // cols
    cw = CELL * scale
    sheet = Image.new("RGB", (cols * (cw + 6), rows * (cw + 18)), (44, 46, 60))
    d = ImageDraw.Draw(sheet)
    for i in range(n):
        img = compose_image(cells, i)
        x, y = (i % cols) * (cw + 6), (i // cols) * (cw + 18)
        bg = Image.new("RGBA", (cw, cw), (60, 64, 84, 255) if (i // cols) % 2 == 0 else (176, 190, 206, 255))
        bg.alpha_composite(img.resize((cw, cw), Image.NEAREST))
        sheet.paste(bg.convert("RGB"), (x, y + 14))
        d.text((x + 2, y + 1), "%d %s" % (i, names[i]), fill=(255, 230, 120))
        d.line([(x + OX * scale, y + 14 + OY * scale), (x + OX * scale + 8, y + 14 + OY * scale)], fill=(255, 80, 80))
    sheet.save(path)


if __name__ == "__main__":
    main()
