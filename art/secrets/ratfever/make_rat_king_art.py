"""The Rat King, the Rat Fever's boss (D4), redesigned in 0.68.0. Run from the repo root:

    python -P art/secrets/ratfever/make_rat_king_art.py [--preview FILE [--range 0-20] [--scale 4]] [--no-export]

User, 2026-12-23: "The rat king should look exact like the thief rat for the first part of the quest but with a crown, Redesign it ...
he is smaller now ... he should be a fast running and jumpy boss ... ensure cool animations". So he is the thief of
art/secrets/make_rat_thief_art.py, shape for shape and colour for colour (olive fur, a big round ear pink inside, a yellow eye, one buck
tooth, the dusky violet cloak with its lighter hood, a red-brown vest, a green belt, dark boots, a long pink tail), drawn at twice his
size so that there is room for detail, and with a gold crown a bit too big for him. The fat king in an ermine cape of 0.67.0 is
previous/make_rat_king_art_2026-12-23.py.

He is a puppet of smooth shapes (art/templates/sculpt.py: one light from the top-left, brought to pixels part by part), posed by bones:
hip, neck, head, jaw, ear, crown, arms, boots, tail and a cloak that streams; what must read at this size (the eye, the nose, the tooth,
the crown, the buckle, the paws) is placed by hand on top. Facing left, three planes (far: tail, far boot and arm; middle: cloak, body,
head, crown; near: near boot and arm, what he holds). His gun arm while he aims is a sheet of its own, one cell an angle.
"""
import argparse
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/trashtr0m", "..", "."):
    sys.path.insert(0, os.path.join(HERE, d))
import sculpt  # noqa: E402
import shitgun  # noqa: E402
from make_rat_thief_art import Union  # noqa: E402
from make_witch_art import Flow  # noqa: E402
from partkit import Cells, Kit, bend, check, cropped, export, flat, image, sheet_preview, smooth  # noqa: E402,F401
from rig import RAMP  # noqa: E402
from sculpt import Ell, Frame, Part, Poly, Tube  # noqa: E402

OUT = "Content/Secrets/RatFever/"
JG, IV, BL, EM, IR, ST, SM, HI, OK, DE, CR, GI, RO, AM, CO, CA = (RAMP[k] for k in (
    "jadey_gold", "ivory", "bloom", "ember", "iron", "steel", "steam", "hide", "oak", "denim", "crimson", "gilt", "rogue", "amber", "copper",
    "cactus"))
FUR = [JG[0], IV[1], JG[1], JG[2], JG[3], JG[4], JG[5]]                  # the thief's fur with the step he skips between lit and highlight
BOOT = [IR[0], IR[1], ST[2], ST[3], ST[5], ST[7]]
KEY = {str(i): FUR[i] for i in range(7)}
KEY.update(zip("ABCDEFG", BL))
KEY.update(y=EM[3], o=AM[1], g=SM[3], k=IR[0], w=IV[5], t=IV[4], v=IV[3])
KEY.update(zip("UVWXYZ", (GI[0], GI[2], GI[4], GI[6], GI[7], GI[8])))
KEY.update(N=CR[1], P=CR[3], Q=CR[5], h=DE[3], i=DE[5])
KEY.update(zip("abcdef", BOOT))
KIT = Kit(KEY, [FUR, BL, GI, CR, ST, IV, RO, DE, OK, AM, CO, CA, BOOT], glow="")

CROWN = check((
    ".UU.....UU.....UU.",
    "UYXU...UZXU...UXWU",
    "UXWU..UUYWUU..UWVU",
    ".UXU.UZYXXWWU.UWU.",
    ".UYXUZYXXXXWWUWVU.",
    ".UYXYYXXXXXWWWWVU.",
    ".UYXNPXXhhXXNPWVU.",
    ".UYXPQXXhiXXPQWVU.",
    ".UXXXXXXXWWWWWWVU.",
    ".UYYYYXXXXXWWWWVU.",
    "..UUUUUUUUUUUUUU..",
), "CROWN")

CW, CH, CX, CY = 128, 104, 64, 76                # the canvas a pose is modelled on and the rig's origin in it
SIZE = 0.86                                      # 0.69.0 (user: "all rat enemies from the invasion should be a bit smaller (including the boss)"): the poses are in
                                                 # the 0.68.0 king's px and brought down before they become pixels; what is placed by hand is drawn again smaller


def px(q):
    """A rig point in the pixels of the sheet."""
    return q[0] * SIZE, q[1] * SIZE


def whole(v):
    return int(math.floor(v * SIZE + 0.5))


def step(v):
    """A small move in the rig's px that comes out a whole pixel on the sheet: a part moved by a fraction would shade anew where it stands
    (flicker, D4 rule 17)."""
    return whole(v) / SIZE


def model(cv, parts, after=None):
    """Sculpted parts onto a canvas; `after(px, owner)` paints details on them first (cell coordinates)."""
    cells, _, owner = sculpt.render(sculpt.scaled(parts, SIZE), CW, CH, CX, CY)
    if after:
        after(cells, owner)
    for (x, y), c in cells.items():
        cv.put(x - CX, y - CY, c)
    return owner


class Bell:
    """The thief's cloak as cloth: narrow at the shoulders, wide at the hem, its folds deeper towards the hem, the hem in tatters."""

    def __init__(self, top, hem, w0, w1, x0=0.0, x1=0.0, folds=3.2, gain=0.85, phase=0.0, fray=1.5):
        self.top, self.hem, self.w0, self.w1, self.x0, self.x1 = top, hem, w0, w1, x0, x1
        self.folds, self.gain, self.phase, self.fray = folds, gain, phase, fray

    def bbox(self):
        w = max(self.w0, self.w1) + max(abs(self.x0), abs(self.x1))
        return -w, self.top, w, self.hem + self.fray

    def sample(self, lx, ly):
        v = (ly - self.top) / (self.hem - self.top)
        if v < 0:
            return None
        w = (self.w0 + (self.w1 - self.w0) * min(1.0, v) ** 0.8) * math.sqrt(min(1.0, v * 5.5 + 0.04))
        u = (lx - self.x0 - (self.x1 - self.x0) * v) / w
        if abs(u) > 1:
            return None
        teeth = abs(((u * 1.9 + self.phase * 0.3 + 0.13) % 1.0) - 0.5) * 2
        if ly > self.hem + self.fray * (teeth - 0.55):
            return None
        a = 2 * math.pi * (u * self.folds * 0.5 + self.phase)
        nx = u * 0.75 + math.sin(a) * self.gain * (0.12 + 0.88 * min(1.0, v) ** 1.3)
        ny = -0.62 * (1 - min(1.0, v)) ** 1.6 + 0.08
        m = math.sqrt(nx * nx + ny * ny + 1.0)
        return nx / m, ny / m, 1 / m


class Pose:
    """One frame. Whole art pixels for the small moves, degrees for the big ones; everything facing left.
    root: his hips' offset; lean: forwards; squash: his body's height; head: its offset, nod: his snout up; jaw: 0 shut to 1 wide;
    eye: open, angry, wide, shut, happy, cross; ear: folded back; crown: (x, y, tilt) on his head, None: gone; near, far: his boots (x, lift,
    toe down); hand, other: his paws from the rig's origin (None: under the cloak), claw: open paws; tail: (sway, up) or its points;
    cape: (degrees down from level, how far it streams, phase), fold: the cloak's own, hem: how low it hangs; gun: (angle, open) in his near paw; prop: ("slice" or
    "wheel", x, y, turn) in his paws; cheek: full; spin: all of him turned round his middle, degrees clockwise, about `pivot` (which stays over his middle)."""

    def __init__(self, name, root=(0, 0), lean=0, squash=1.0, head=(0, 0), nod=0, jaw=0.0, eye="open", ear=0, crown=(0, 0, 0), near=(-4, 0, 0),
                 far=(4, 0, 0), hand=(-4, -11), other=None, claw=False, tail=(0, 0), cape=(72, 4, 0.0), gun=None, prop=None, cheek=0, fold=0.0, spin=0, hem=4.6, pivot=None):
        self.__dict__.update(locals())
        del self.__dict__["self"]


def rot(x, y, deg):
    a = math.radians(deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def tail_points(p, hx, hy):
    if len(p.tail) > 2:
        return p.tail
    sway, up = p.tail
    return [(hx + 5, hy - 1.5), (hx + 11, hy + 1), (hx + 16, hy - 1.5 - up * 0.4), (hx + 18 + sway * 0.5, hy - 7 - up * 0.8), (hx + 17 + sway, hy - 12 - up)]


def spline(pts, n=5):
    """Catmull-Rom through the points."""
    out = []
    q = [pts[0]] + list(pts) + [pts[-1]]
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3)
                             for i in (0, 1)))
    return out + [tuple(pts[-1])]


def tail(cv, pts):
    line = [px(q) for q in spline(pts)]
    n = len(line)
    cv.tube(line, [4.1 + (1.9 - 4.1) * (k / (n - 1)) ** 0.8 for k in range(n)], (BL[5], BL[4], BL[3], BL[2]), BL[0], rings=(3, 1))


def boot(cv, at):
    """A scuffed little boot (its middle, turned toe down)."""
    x, y, turn = at
    if abs(turn) < 8:
        cv.rows(math.floor(x * SIZE + 0.5) - 4, y * SIZE - 1.5, SHOE)
    else:
        cv.turned(SHOE, (4.4, 2.0), turn, (x * SIZE, y * SIZE), "a")


def leg(hip, at, z):
    x, y, turn = at
    dx, dy = rot(1.4, -2.0, -turn)
    ankle = (x + dx, y + dy)
    if math.hypot(ankle[0] - hip[0], ankle[1] - hip[1]) < 3.4:
        return []
    knee, _ = bend(hip, ankle, max(2.6, math.hypot(ankle[0] - hip[0], ankle[1] - hip[1]) * 0.56), max(2.6, math.hypot(ankle[0] - hip[0], ankle[1] - hip[1]) * 0.56), 1)
    return [Part("leg", Tube([hip, knee, ankle], [2.5, 2.1, 1.7]), HI, z, lo=1, hi=4, dither=0.0)]


def arm(shoulder, hand, z, side, lo=2, hi=5):
    """A loose sleeve with a turned-up cuff; it stretches for a long reach, as the thief's do."""
    d = math.hypot(hand[0] - shoulder[0], hand[1] - shoulder[1])
    l = max(5.2, d * 0.53)
    elbow, hand = bend(shoulder, hand, l, l, side)
    ux, uy = hand[0] - elbow[0], hand[1] - elbow[1]
    m = math.hypot(ux, uy) or 1.0
    ux, uy = ux / m, uy / m
    wrist = (hand[0] - ux * 1.6, hand[1] - uy * 1.6)
    cuff = (wrist[0] - ux * 1.5, wrist[1] - uy * 1.5)
    return [Part("sleeve", Tube([shoulder, elbow, cuff], [2.1, 2.1, 2.3]), RO, z, lo=lo, hi=hi, dither=0.0,
                 lines=[[(elbow[0] - uy * 1.4, elbow[1] + ux * 1.4), (elbow[0] + uy * 1.2, elbow[1] - ux * 1.2)]]),
            Part("cuff", Tube([cuff, wrist], [2.5, 2.5]), RO, z + 0.1, lo=lo + 1, hi=5, dither=0.0)], hand


SHOE = check((
    "...aaaaa",
    ".aafecba",
    "aedccbba",
    ".aaaaaa.",
), "SHOE")
PAW = check((
    ".00.",
    "0540",
    "0430",
    ".00.",
), "PAW")
CLAW = check((
    "0.0.0.",
    "06050.",
    "054430",
    ".04320",
    "..00..",
), "CLAW")
EYES = {
    "open": check((
        "0000.",
        "0yyy1",
        "0gky1",
        "0kko1",
        ".0yo1",
        "..11.",
    ), "open"),
    "angry": check((
        "00...",
        "0000.",
        "0gk00",
        "0kky0",
        ".0yo1",
        "..11.",
    ), "angry"),
    "wide": check((
        ".000.",
        "0yyy0",
        "0gky1",
        "0kko1",
        "0yyo1",
        ".111.",
    ), "wide"),
    "shut": check((
        ".....",
        "00...",
        ".000.",
        "...00",
        ".000.",
        "00...",
    ), "shut"),
    "cross": check((
        "0...0",
        "00.00",
        ".000.",
        "00.00",
        "0...0",
        ".....",
    ), "cross"),
    "happy": check((
        ".....",
        "..0..",
        ".000.",
        "00.00",
        "0...0",
        ".....",
    ), "happy"),
}


def head_parts(H, p):
    """His head in the frame H (its middle): skull and snout as one form, the mouth cut into it, the jaw, the cheek's tuft, the ear."""
    out = []
    tufts = [[(4.4, -5.6), (6.8, -4.0)], [(6.2, -1.6), (8.4, -0.4)], [(3.4, 0.4), (6.0, 1.8)], [(5.2, 3.2), (7.4, 4.0)], [(-3.4, -6.8), (-1.0, -7.4)],
             [(0.8, -4.0), (3.0, -3.4)], [(-1.6, -3.0), (0.4, -2.2)], [(1.6, 4.6), (3.6, 5.8)]]
    skull = Union(Ell(0, 0, 9.8, 8.4), Ell(-9.0, 3.2, 7.4, 4.0))
    out.append(Part("head", skull, FUR, 8.0, H, lo=1, hi=4, gain=1.08, ambient=0.10, dither=0.0, lines=tufts))
    out.append(Part("shine", Ell(-9.6, 0.4, 3.0, 1.0), FUR, 8.1, Frame(H.x, H.y, H.a - 0.0), lo=6, hi=6, dither=0.0, outline=False))
    if p.jaw > 0.02:
        a = 8.0 + p.jaw * 34.0
        J = Frame(*H.to_world(-1.6, 3.6), H.a - math.radians(a))
        lip = [H.to_world(-2.0, 3.2), H.to_world(-6.0, 3.8), H.to_world(-10.0, 4.4), H.to_world(-15.0, 4.0)]
        chin = [J.to_world(-11.0, 0.8), J.to_world(-6.0, 1.6), J.to_world(-0.6, 1.4)]
        out += [Part("mouth", Poly(lip + chin), CR, 8.2, lo=1, hi=1, dither=0.0, outline=False),
                Part("jaw", Tube([(2.0, 2.0), (-4.6, 2.4), (-9.6, 1.4)], [2.9, 2.2, 1.6]), FUR, 8.4, J, lo=1, hi=3, dither=0.0)]
        if p.jaw > 0.45:
            out.append(Part("tongue", Tube([(-3.4, 0.2), (-5.8, 0.3), (-8.0, -0.6)], [1.2, 1.4, 1.1]), CR, 8.3, J, lo=3, hi=5, dither=0.0, outline=False))
    if p.cheek:
        out.append(Part("cheek", Ell(-3.6, 4.6, 6.6, 5.0), FUR, 8.9, H, lo=2, hi=5, dither=0.0))
    else:
        out.append(Part("cheek", Poly([(-1.8, 1.4), (2.2, 1.0), (5.0, 3.0), (3.2, 3.8), (4.4, 5.8), (1.8, 5.4), (1.0, 7.4), (-1.0, 5.4)]), FUR, 8.9, H,
                        lo=4, hi=4, dither=0.0, outline=False, lines=[[(0.0, 2.6), (1.8, 4.2)], [(-0.6, 4.4), (0.8, 5.8)]]))
    E = Frame(*H.to_world(5.2, -4.4), H.a + math.radians(p.ear))
    k = 1.0 - min(0.45, abs(p.ear) / 120.0)
    out += [Part("ear", Ell(1.6 * k, -3.4, 5.3 * k, 5.7, flat=0.45), FUR, 9.5, E, lo=1, hi=4, dither=0.0),
            Part("earin", Ell(1.1 * k, -2.9, 3.7 * k, 4.1, flat=0.35), BL, 9.6, E, lo=3, hi=6, gain=1.15, dither=0.0, outline=False,
                 lines=[[(2.6 * k, -5.2), (3.2 * k, -2.6), (1.8 * k, 0.2)]])]
    return out


def face(cv, H, p, owner):
    """The nose, the tooth, the mouth and the eye by hand, on the head as it is turned."""
    deg = math.degrees(H.a)
    level = abs(deg) <= 9.0

    def at(x, y):
        wx, wy = px(H.to_world(x, y))
        return int(math.floor(wx)), int(math.floor(wy))
    if p.jaw <= 0.02:                                                    # the mouth: a line along the snout, curling up at its end
        for x, y in ((-12.6, 6.2), (-11.6, 6.2), (-10.6, 6.2), (-9.6, 5.8), (-8.6, 5.6), (-7.6, 5.4), (-6.6, 5.2), (-5.6, 4.8), (-4.6, 4.2), (-3.8, 3.4), (-3.4, 2.4)):
            cv.put(*at(x, y), FUR[0])
    tx, ty = at(-12.4, 6.9)                                              # the buck tooth
    if level:
        for dx, dy, ch in ((0, 0, "w"), (1, 0, "w"), (0, 1, "w"), (1, 1, "t"), (0, 2, "t"), (1, 2, "v"), (-1, 0, "0"), (-1, 1, "0"), (-1, 2, "0"), (2, 0, "0"), (2, 1, "0"),
                           (2, 2, "0"), (0, 3, "0"), (1, 3, "0")):
            cv.put(tx + dx, ty + dy, KEY[ch])
    else:
        tooth = check(("0000", "0wt0", "0ww0", "0wt0", "0000"), "tooth")
        cv.turned(tooth, (2.0, 0.8), -deg, px(H.to_world(-12.4, 6.6)), "0")
    nx, ny = at(-16.0, 1.4)                                              # the nose
    for dx, dy, ch in ((0, 0, "B"), (1, 0, "B"), (-1, 1, "B"), (0, 1, "E"), (1, 1, "D"), (2, 1, "B"), (-1, 2, "A"), (0, 2, "C"), (1, 2, "B"), (0, 3, "A")):
        cv.put(nx + dx, ny + dy, KEY[ch])
    rows = EYES[p.eye]
    if level:
        ex, ey = at(-5.6, -1.4)
        cv.rows(ex - 2, ey - 3, rows)
    elif p.eye in ("shut", "happy", "cross"):
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch != ".":
                    cv.put(*at(-5.6 + (c - 2.0) / SIZE, -1.4 + (r - 2.5) / SIZE), KEY[ch])
    else:
        round_eye(cv, H, p.eye)


def round_eye(cv, H, kind):
    """The eye on a head turned past a few degrees: its ball and pupil brought to pixels again, a dark lid on its crown side."""
    ex, ey = px(H.to_world(-5.6, -1.4))
    ball = {}
    for y in range(int(ey) - 6, int(ey) + 6):
        for x in range(int(ex) - 6, int(ex) + 6):
            n = pupil = low = 0
            for j in range(4):
                for i in range(4):
                    lx, ly = H.to_local((x + (i + 0.5) / 4) / SIZE, (y + (j + 0.5) / 4) / SIZE)
                    lx, ly = lx + 5.6, ly + 1.4
                    if (lx / 2.5) ** 2 + (ly / (3.2 if kind != "angry" else 2.7)) ** 2 <= 1 and not (kind == "angry" and ly < -1.0 - lx * 0.5):
                        n += 1
                        pupil += ((lx + 1.0) / 1.4) ** 2 + ((ly - 0.5) / 2.1) ** 2 <= 1
                        low += ly - lx > 1.9
            if n >= 8:
                ball[(x, y)] = "k" if pupil * 2 > n else "o" if low * 2 > n else "y"
    for q, ch in ball.items():
        cv.put(q[0], q[1], KEY[ch])
    dark = [q for q, ch in ball.items() if ch == "k"]
    if dark:
        cv.put(*min(dark, key=lambda q: q[0] + q[1]), KEY["g"])
    for (x, y) in ball:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in ball:
                lx, ly = H.to_local((x + dx + 0.5) / SIZE, (y + dy + 0.5) / SIZE)
                cv.put(x + dx, y + dy, FUR[0 if ly + 1.4 < -0.8 else 1])


class Tin(Poly):
    """A flat cut-out bent round a head: lit across like a barrel."""

    def sample(self, lx, ly):
        if Poly.sample(self, lx, ly) is None:
            return None
        u = max(-0.98, min(0.98, lx / 9.0))
        n = (u * 0.95, -0.12, math.sqrt(1 - 0.9 * u * u))
        m = math.sqrt(sum(c * c for c in n))
        return n[0] / m, n[1] / m, n[2] / m


def crown(cv, H, p):
    """The crown in his head's frame, drawn from its shapes at any tilt: one sheet of gold cut into three points, a ball on each, a thick rim, two
    rubies and a sapphire; the far side's points show between."""
    if p.crown is None:
        return
    cx, cy, tilt = step(p.crown[0]), step(p.crown[1]), p.crown[2]
    C = Frame(*H.to_world(-1.4 + cx, -7.4 + cy), H.a - math.radians(tilt))
    sheet = [(-7.6, 0.6), (-8.6, -8.4), (-6.4, -8.4), (-4.4, -5.6), (-1.5, -9.4), (1.5, -9.4), (4.4, -5.6), (6.4, -8.4), (8.6, -8.4), (7.6, 0.6), (4.0, 1.2), (0.0, 1.4), (-4.0, 1.2)]
    parts = [Part("back", Poly([(-6.0, -4.0), (-4.4, -8.2), (-2.4, -4.0), (2.4, -4.0), (4.4, -8.2), (6.0, -4.0)]), GI, 0, C, lo=1, hi=1, dither=0.0),
             Part("sheet", Tin(sheet), GI, 1, C, lo=2, hi=7, gain=1.12, ambient=0.06, dither=0.0, lines=[[(-6.0, -4.6), (0.0, -4.0), (6.0, -4.6)]]),
             Part("ball1", Ell(-7.6, -9.2, 1.9, 1.8), GI, 2, C, lo=3, hi=8, dither=0.0), Part("ball2", Ell(0.0, -10.4, 1.9, 1.8), GI, 2, C, lo=3, hi=9, dither=0.0),
             Part("ball3", Ell(7.6, -9.2, 1.9, 1.8), GI, 2, C, lo=2, hi=7, dither=0.0),
             Part("rim", Tube([(-7.2, 0.0), (-3.6, 0.6), (0.0, 0.8), (3.6, 0.6), (7.2, 0.0)], [1.3] * 5), GI, 3, C, lo=3, hi=8, gain=1.05, ambient=0.1, dither=0.0)]
    model(cv, parts)
    for lx, ly, gem in ((-4.4, -2.4, "PQN"), (0.0, -2.0, "iih"), (4.4, -2.4, "PQN")):
        wx, wy = px(C.to_world(lx, ly))
        gx, gy = math.floor(wx), math.floor(wy)
        for dx, dy, ch in ((0, 0, gem[1]), (1, 0, gem[0]), (0, 1, gem[0]), (1, 1, gem[2])):
            cv.put(gx + dx, gy + dy, KEY[ch])


MIDDLE = (0.0, -15.0)                            # what he spins round


def king(p):
    far, mid, near = KIT.canvas(1), KIT.canvas(), KIT.canvas()
    rx, ry = p.root
    if not p.spin:
        ry = min(ry, int(4.6 - 2.2 * p.squash))
    rx, ry = step(rx), step(ry)
    sn = math.radians(p.spin)

    def W(x, y):                                                         # a point of the upright rig, where the spin takes it
        if not p.spin:
            return x, y
        mx, my = p.pivot or MIDDLE
        dx, dy = rot(x - rx - mx, y - ry - my, p.spin)
        return rx + MIDDLE[0] + dx, ry + MIDDLE[1] + dy

    def turned(f):
        return Frame(*W(f.x, f.y), f.a + sn, f.sx, f.sy)
    B0 = Frame(rx, -5.0 + ry, -math.radians(p.lean), 1.0 / max(0.6, p.squash) ** 0.5, p.squash)
    B = turned(B0)
    neck = B0.to_world(-1.2, -11.6)
    ox, oy = rot(-1.6, -9.0, -p.lean * 0.35 + p.nod * 0.5)
    H = turned(Frame(neck[0] + ox + step(p.head[0]), neck[1] + oy + step(p.head[1]), math.radians(p.nod)))
    hipn, hipf = B.to_world(-1.6, 1.0), B.to_world(3.0, 0.6)

    def shoe(at):                                                        # the boot's middle: its sole on the ground when the lift is 0
        return W(at[0], at[1] - 1.9) + (at[2] - p.spin,)
    # far: the tail, the far boot, the far arm
    tail(far, [W(*q) for q in p.tail] if len(p.tail) > 2 else [W(*q) for q in tail_points(p, *B0.to_world(0.0, 1.0))])
    model(far, leg(hipf, shoe(p.far), 0.5))
    boot(far, shoe(p.far))
    if p.other is not None:
        parts, hand2 = arm(B.to_world(-4.6, -9.6), W(*p.other), 2, 1, lo=1, hi=4)
        model(far, parts)
        hand2 = px(hand2)
        far.rows(math.floor(hand2[0]) - 2, math.floor(hand2[1]) - 2, CLAW if p.claw else PAW)
    # middle: the streaming cloak, the body, the hood, the head
    down, stream, phase = p.cape
    parts = []
    if stream > 0:
        C = Frame(*B.to_world(2.4, -10.6), math.radians(down) + sn)
        parts.append(Part("cape", Flow(stream + 6.0, [-5.4, -5.8, -6.4, -6.0], [5.2, 6.4, 7.6, 7.8], 1.5, 0.8, phase, 2.4,
                                       [(0.10, 0), (0.30, 2.6), (0.52, 0.4), (0.74, 2.8), (0.92, 0.6)], fold_gain=1.2, tip=1.0), RO, 2, C, lo=1, hi=4, gain=0.95, bias=-0.04,
                          ambient=0.06, dither=0.0))
    parts.append(Part("cloak", Bell(-13.0, min(p.hem, (2.6 - ry) / p.squash), 5.6, 8.8, 0.4, 1.0, phase=p.fold), RO, 3, B, lo=1, hi=5, gain=1.10, ambient=0.16, dither=0.0))
    parts.append(Part("vest", Poly([(-1.4, -12.6), (-6.6, -10.8), (-8.0, -5.6), (-7.8, -1.0), (-2.6, -0.4), (-1.8, -5.0)], tilt=(-0.45, -0.45)), CO, 4, B, lo=1, hi=2,
                      gain=1.05, dither=0.0, lines=[[(-3.4, -11.0), (-3.8, -5.0), (-3.6, -0.6)]]))
    parts.append(Part("belt", Poly([(-8.6, -4.4), (-1.6, -3.8), (-1.4, -1.6), (-8.4, -2.0)], tilt=(-0.4, -0.4)), CA, 5, B, lo=1, hi=4, dither=0.0))
    parts.append(Part("tails", Poly([(-8.0, -1.8), (-1.6, -1.4), (-1.0, 1.8), (-3.4, 1.0), (-5.0, 2.2), (-7.4, 0.8)], tilt=(-0.3, 0.1)), CO, 4.5, B, lo=1, hi=2, dither=0.0))
    parts.append(Part("hood", Ell(4.6, -11.4, 5.0, 3.8), RO, 6.5, B, lo=2, hi=5, gain=1.1, dither=0.0, lines=[[(1.6, -10.6), (4.6, -9.2), (8.0, -10.8)]]))
    parts.append(Part("collar", Tube([(-6.8, -11.8), (-2.6, -13.2), (2.4, -13.4), (6.4, -12.2)], [2.2, 2.7, 2.8, 2.2]), RO, 7, B, lo=2, hi=5, gain=1.2, dither=0.0,
                      lines=[[(-4.6, -12.0), (-3.8, -13.8)], [(0.4, -12.2), (1.2, -14.2)]]))
    parts += head_parts(H, p)

    def dress(cells, owner):
        """The vest's buttons and the buckle."""
        for lx, ly, ch in ((-5.4, -9.0, "Y"), (-5.9, -6.6, "Y")):
            wx, wy = px(B.to_world(lx, ly))
            q = (int(math.floor(wx + CX)), int(math.floor(wy + CY)))
            if owner.get(q) == "vest":
                cells[q] = KEY[ch]
        wx, wy = px(B.to_world(-5.8, -3.0))
        bx, by = int(math.floor(wx + CX)) - 1, int(math.floor(wy + CY)) - 1
        for r, row in enumerate(("ZYX", "Y0W", "XWV")):
            for c, ch in enumerate(row):
                if owner.get((bx + c, by + r)) == "belt":
                    cells[(bx + c, by + r)] = KEY[ch]
    owner = model(mid, parts, dress)
    face(mid, H, p, owner)
    crown(mid, H, p)
    model(mid, [q for q in head_parts(H, p) if q.name in ("ear", "earin")])          # over the crown's back
    # near: the near boot, the near arm and what is in it
    model(near, leg(hipn, shoe(p.near), 0.5))
    boot(near, shoe(p.near))
    if p.prop:
        kind, x, y, turn = p.prop
        near.over({"slice": slice_, "wheel": cheese}[kind](turn), *(int(round(v)) for v in px(W(x, y))))
    if p.hand is not None:
        parts, hand1 = arm(B.to_world(1.4, -9.6), W(*p.hand), 3, -1)
        if p.gun:
            shitgun.draw(near, px(hand1), p.gun[0], p.gun[1] if len(p.gun) > 1 else 0.0)
        model(near, parts)
        hand1 = px(hand1)
        near.rows(math.floor(hand1[0]) - 2, math.floor(hand1[1]) - 2, CLAW if p.claw else PAW)
    if not p.spin and p.name not in AIR:
        floor(far, mid, near)
    prune(far, mid, near)
    return far, mid, near


AIR = ("Rise", "Flip", "Fall", "Hover", "Cast", "Dive", "Burst", "Tumble")


def floor(*planes):
    """Nothing of him under the ground he stands on; what is cut there gets its dark edge back."""
    for cv in planes:
        for (x, y) in [q for q in cv.px if q[1] == 1]:
            if (x, 0) in cv.px:
                cv.put(x, 0, KIT.shade(cv.px[(x, 0)], -9))
        for q in [q for q in cv.px if q[1] > 0]:
            cv.erase(*q)


def prune(*planes):
    """No one-pixel bumps or nubs on the silhouette: a pixel with one neighbour or none in the whole figure goes, twice over."""
    for _ in range(2):
        body = set().union(*(cv.px for cv in planes))
        for q in body:
            if sum((q[0] + dx, q[1] + dy) in body for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) <= 1:
                for cv in planes:
                    cv.erase(*q)


# the cheese -------------------------------------------------------------------------------------------------------------------

CHEESE_R, CHEESE_TURNS = 9.5, 16
HOLES = ((-3.6, -3.4, 1.9), (2.6, -4.6, 1.3), (4.4, 1.0, 1.7), (-4.8, 2.4, 1.4), (0.2, 5.2, 1.8), (-0.6, 0.4, 1.0))


def cheese(k):
    """A wheel of cheese turned k steps (22.5 degrees each), a wedge cut out of it: a dark rind, a lit face, holes; its light stays put."""
    cv = KIT.canvas()
    a = 2 * math.pi * k / CHEESE_TURNS
    ca, sa = math.cos(a), math.sin(a)
    for yy in range(-10, 10):
        for xx in range(-10, 10):
            hits, lum, rind, hole, edge = 0, 0.0, 0, 0, 0
            for j in range(3):
                for i in range(3):
                    wx, wy = xx + (i + 0.5) / 3, yy + (j + 0.5) / 3
                    lx, ly = wx * ca + wy * sa, -wx * sa + wy * ca
                    r = math.hypot(lx, ly)
                    t = math.degrees(math.atan2(ly, lx))
                    if r > CHEESE_R or (-24 < t < 24 and r > 1.0):
                        continue
                    hits += 1
                    rind += r > CHEESE_R - 1.7
                    edge += abs(abs(t) - 24) * math.pi / 180 * r < 1.1 and r > 2.0
                    lum += -(wx * 0.6 + wy * 0.8) / CHEESE_R
                    hole += any((lx - hx) ** 2 + (ly - hy) ** 2 < hr * hr for hx, hy, hr in HOLES)
            if hits < 5:
                continue
            v = lum / hits
            if rind * 2 > hits:
                c = AM[4] if v > 0.45 else AM[2] if v > -0.20 else AM[1]
            elif hole * 2 > hits:                                        # a hole: dark at its upper left, lit at its lower right
                c = GI[4] if any((wx * ca + wy * sa - hx) ** 2 + (-wx * sa + wy * ca - hy) ** 2 < (hr * 0.62) ** 2 for hx, hy, hr in HOLES) else AM[3]
            elif edge * 2 > hits:
                c = AM[5]
            else:
                c = AM[5] if v > 0.30 else AM[4] if v > -0.15 else AM[3]
            cv.put(xx, yy, c)
    ring(cv, HI[0])
    return cv


def ring(cv, col):
    body = set(cv.px)
    for (xx, yy) in list(body):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (xx + dx, yy + dy) not in body:
                cv.put(xx + dx, yy + dy, col)


def slice_(k):
    """The slice he throws up and waits for: a big wedge of cheese seen from its side, rind at the back, turned k steps of 22.5 degrees."""
    cv = KIT.canvas()
    a = 2 * math.pi * k / CHEESE_TURNS
    ca, sa = math.cos(a), math.sin(a)
    holes = ((2.6, -0.4, 1.7), (-1.4, 1.0, 1.2), (4.6, 2.2, 1.0), (0.6, 3.0, 0.8))
    for yy in range(-9, 9):
        for xx in range(-9, 9):
            votes = {}
            for j in range(3):
                for i in range(3):
                    wx, wy = xx + (i + 0.5) / 3, yy + (j + 0.5) / 3
                    lx, ly = wx * ca + wy * sa, -wx * sa + wy * ca
                    if not (-7.5 <= lx <= 7.0):
                        continue
                    top = -4.6 * (lx + 7.5) / 14.5
                    if not (top <= ly + 0.6 <= 4.2):
                        continue
                    if lx > 5.2:
                        c = AM[1]                                        # the rind
                    elif ly + 0.6 < top + 1.6:
                        c = AM[5]                                        # the lit top
                    elif any((lx - hx) ** 2 + (ly - hy) ** 2 < hr * hr for hx, hy, hr in holes):
                        c = GI[4]
                    else:
                        c = AM[4] if ly < 1.8 else AM[3]
                    votes[c] = votes.get(c, 0) + 1
            if sum(votes.values()) >= 5:
                cv.put(xx, yy, max(votes, key=votes.get))
    ring(cv, HI[0])
    return cv


# the poses --------------------------------------------------------------------------------------------------------------------

def frames():
    out = []
    add = lambda *a, **k: out.append(Pose(*a, **k))                      # noqa: E731
    # standing: he can't stand still: a breath, the tail, a glance
    for k in range(6):
        add("Idle", root=(0, (0, 0, 1, 1, 1, 0)[k]), head=(0, (0, 0, 0, 0, -1, 0)[k]), hand=(-4, -11 + (0, 0, 1, 1, 1, 0)[k]), tail=((0, 1, 2, 2, 1, 0)[k], (0, 1, 1, 0, 0, 0)[k]),
            cape=(74, 4, k / 6.0), crown=(0, (0, 0, 0, -1, 0, 0)[k], 0), far=(5, 0, 0))
    # the run: two bounds a turn, leaning into it, the cloak and the tail streaming, the crown a beat behind. A foot lands ahead of him, stays
    # where it is while he passes over it (it goes back: frames 1-3 the near one, 5-7 the far one), and swings forward in the air; he is off
    # the ground with his legs spread (0 and 4). Until 0.69.0 they swung the other way.
    for f in range(8):
        a = 2 * math.pi * f / 8.0
        flight = 2.0 if f % 4 == 0 else 0.0
        up = -(2, 1, 0, 1)[f % 4]                                        # a pixel a frame: steadier than the legs
        c, s_ = math.cos(a), math.sin(a)
        near = (int(round(-9.9 * c - 1)), -int(round(max(0.0, -6.0 * s_) + flight)), 46 if c < -0.3 else -14 if c > 0.5 else 18 if s_ < 0 else 0)
        far = (int(round(9.9 * c + 1)), -int(round(max(0.0, 6.0 * s_) + flight)), 46 if c > 0.3 else -14 if c < -0.5 else 18 if s_ > 0 else 0)
        add("Run", root=(-1, up), lean=24, nod=4, head=(-1, (1, 0, 0, 0)[f % 4]), jaw=0.35, eye="angry", ear=34, crown=(0, (0, -1, -1, 0)[f % 4], 5),
            near=near, far=far, hand=(int(round(-6 + 6 * c)), -15 + up + int(round(2 * s_))), other=(int(round(-5 - 6 * c)), -14 + up - int(round(2 * s_))), hem=1.4,
            tail=((8, -3 + up), (15, -5 + up - 2 * s_), (22, -7 + up + 2 * s_), (28, -10 + up + 3 * s_)), cape=(12 + 6 * math.sin(2 * a), 14, f / 8.0), fold=0.1)
    # heels in: turning round at speed
    add("Skid", root=(3, 1), lean=-16, nod=8, eye="wide", jaw=0.4, ear=-10, crown=(-3, 0, -10), near=(-9, 0, -16), far=(-3, 0, -16), hand=(-10, -20), other=(9, -19), claw=True,
        tail=((9, -5), (14, -9), (17, -15), (15, -21)), cape=(110, 8, 0.2), hem=3.0)
    add("Skid", root=(2, 1), lean=-10, nod=4, eye="angry", ear=0, crown=(-1, 0, -5), near=(-8, 0, -8), far=(-1, 0, 0), hand=(-9, -17), other=(7, -17), claw=True,
        tail=((9, -4), (15, -7), (19, -12), (18, -18)), cape=(96, 8, 0.5), hem=3.6)
    # down, up
    add("Crouch", root=(1, 2), lean=16, squash=0.88, head=(0, 1), nod=6, eye="angry", ear=20, near=(-6, 0, 0), far=(5, 0, 0), hand=(4, -9), other=(3, -10), tail=(3, 3), cape=(58, 8, 0.1),
        fold=0.2)
    add("Crouch", root=(1, 4), lean=24, squash=0.76, head=(0, 2), nod=10, eye="angry", ear=30, crown=(0, 1, 0), near=(-6, 0, 0), far=(5, 0, 0), hand=(7, -8), other=(6, -9), tail=(5, 6),
        cape=(40, 8, 0.2), fold=0.3)
    add("Rise", root=(0, -1), lean=8, squash=1.08, head=(0, -1), nod=16, jaw=0.4, eye="angry", ear=26, crown=(0, 1, 0), near=(1, 1, 62), far=(7, 1, 66), hand=(-11, -25), other=(-9, -27), claw=True,
        tail=((5, -2), (9, 3), (11, 8), (10, 13)), cape=(80, 13, 0.2), hem=2.4)
    add("Rise", root=(0, 0), lean=10, squash=1.02, nod=10, eye="angry", ear=20, crown=(0, 0, 0), near=(-6, -3, 24), far=(6, 0, 58), hand=(-10, -20), other=(-8, -22), claw=True,
        tail=((6, -2), (11, 2), (14, 7), (14, 12)), cape=(62, 13, 0.5), hem=2.0)
    # the flip: rolled up tight, heels over head
    for k in range(12):
        add("Flip", root=(0, 0), lean=44, nod=-34, head=(3, 6), eye="shut" if k % 6 == 3 else "angry", ear=44, crown=(0, 0, 0), near=(-8, -8, 20), far=(-3, -7, 24), hand=(-9, -11),
            tail=((5, -5), (9, -2), (7, 3), (0, 3), (-7, 0)), cape=(50, 6, k / 12.0), hem=0.4, spin=-30 * k, pivot=(-4.0, -17.0))
    add("Fall", root=(0, -1), lean=6, nod=-14, eye="angry", jaw=0.3, ear=-18, crown=(0, -2, 0), near=(-7, -3, -10), far=(6, -4, 30), hand=(-13, -24), other=(8, -25), claw=True,
        tail=((8, -9), (13, -14), (16, -20), (15, -26)), cape=(-46, 13, 0.1), hem=2.6)
    add("Fall", root=(0, -1), lean=6, nod=-14, eye="angry", jaw=0.3, ear=-22, crown=(0, -3, 3), near=(-8, -4, -10), far=(5, -3, 30), hand=(-13, -26), other=(8, -27), claw=True,
        tail=((8, -9), (12, -15), (14, -21), (17, -26)), cape=(-52, 13, 0.6), hem=2.6)
    add("Land", root=(0, 5), lean=14, squash=0.66, head=(-1, 2), nod=-4, eye="shut", ear=24, crown=(0, -5, 4), near=(-8, 0, 0), far=(7, 0, 0), hand=(-12, -8), other=(10, -8), claw=True, tail=(4, -4),
        cape=(20, 10, 0.2), fold=0.4)
    add("Land", root=(0, 3), lean=12, squash=0.80, head=(-1, 1), nod=0, eye="angry", ear=12, crown=(0, -1, 0), near=(-7, 0, 0), far=(6, 0, 0), hand=(-10, -10), other=(8, -9), tail=(3, -1),
        cape=(48, 9, 0.4), fold=0.3)
    add("Land", root=(0, 1), lean=6, squash=0.94, eye="angry", crown=(0, 0, 0), near=(-5, 0, 0), far=(5, 0, 0), hand=(-6, -11), tail=(1, 0), cape=(64, 8, 0.6), fold=0.2)
    # the double barrel: out from under the cloak, aimed (its arms are the aiming sheet's), two kicks, twirled and tucked away
    add("Draw", root=(1, 1), lean=-6, nod=-6, eye="angry", ear=8, near=(-7, 0, 0), far=(6, 0, 0), hand=(6, -12), other=(-9, -17), claw=True, tail=(2, 2), cape=(60, 9, 0.2), fold=0.2)
    add("Draw", root=(1, 1), lean=2, nod=0, eye="angry", jaw=0.3, ear=0, near=(-8, 0, 0), far=(7, 0, 0), hand=(-4, -17), other=(-10, -20), gun=(-52,), tail=(3, 3), cape=(56, 10, 0.4), fold=0.3)
    for name, lean, nod in (("Aim", 9, -2), ("AimUp", -8, 30), ("AimDown", 14, -20)):
        for k in range(2):
            add(name, root=(0, 1), lean=lean, nod=nod, head=(-1, 0), eye="angry", ear=10 + 8 * k, crown=(0, 0, -2), near=(-9, 0, 0), far=(8, 0, 0), hand=None, tail=(1 + 2 * k, 2 + k),
                cape=(62, 9, 0.2 + 0.3 * k), fold=0.2)
    add("Fire", root=(4, 0), lean=-20, nod=16, head=(1, 0), jaw=0.9, eye="shut", ear=-22, crown=(1, -4, -14), near=(-10, -3, -24), far=(9, 0, 0), hand=None, tail=(6, -4), cape=(100, 8, 0.6), fold=0.6)
    add("Fire", root=(3, 0), lean=-14, nod=10, jaw=0.6, eye="angry", ear=-10, crown=(1, -2, -8), near=(-9, -1, -12), far=(9, 0, 0), hand=None, tail=(5, -2), cape=(90, 8, 0.8), fold=0.5)
    add("Fire", root=(1, 1), lean=0, nod=4, eye="angry", crown=(0, 0, 0), near=(-9, 0, 0), far=(8, 0, 0), hand=None, tail=(3, 0), cape=(76, 8, 0.0), fold=0.3)
    for k in range(4):
        add("Twirl", root=(0, 0), lean=-4, nod=6, jaw=0.4, eye="happy", near=(-6, 0, 0), far=(5, 0, 0), hand=(-9, -17), gun=(-60 - 90 * k,),
            tail=((1, 2, 1, 0)[k], (1, 2, 2, 1)[k]), cape=(72, 8, k / 4.0), fold=0.2)
    add("Stow", root=(0, 1), lean=2, nod=-4, eye="open", near=(-5, 0, 0), far=(5, 0, 0), hand=(5, -11), tail=(1, 0), cape=(64, 10, 0.2), fold=0.4)
    # the snack: a slice out of the cloak, up it goes, and he waits under it with his mouth open; got it, or not
    add("Toss", root=(0, 0), nod=-10, eye="happy", hand=(-9, -13), other=(-11, -12), near=(-5, 0, 0), far=(5, 0, 0), prop=("slice", -13, -16, 0), tail=(1, 1), cape=(70, 7, 0.1))
    add("Toss", root=(2, 3), lean=-4, squash=0.86, nod=26, eye="open", hand=(2, -7), other=(-7, -7), near=(-6, 0, 0), far=(6, 0, 0), prop=("slice", -3, -5, 2), tail=(3, 3), cape=(64, 8, 0.3), fold=0.2)
    add("Toss", root=(-1, -1), lean=2, squash=1.08, nod=44, jaw=0.4, eye="wide", hand=(-9, -40), other=(-11, -36), claw=True, near=(-4, 0, 20), far=(4, 0, 24), tail=(-1, 4), cape=(84, 9, 0.5), fold=0.3)
    for k in range(4):
        add("Gape", root=((0, 1, 1, 0)[k], (1, 1, 0, 0)[k]), lean=-8, nod=64, head=(3, 1), jaw=1.0, eye="wide", ear=-14, crown=(3, 0, -16), near=(-6, -(k == 1) * 2, 0),
            far=(5, -(k == 3) * 2, 0), hand=(9, -22 + (0, 1, 0, -1)[k]), other=(-13, -21 + (0, -1, 0, 1)[k]), claw=True, tail=((-2, 0, 2, 0)[k], (2, 3, 3, 2)[k]), cape=(76, 8, k / 4.0), fold=0.1)
    add("Gulp", root=(0, 2), squash=0.88, nod=34, head=(2, 1), cheek=1, eye="shut", ear=14, crown=(1, -3, -8), near=(-6, 0, 0), far=(5, 0, 0), hand=(-9, -19), other=(-12, -18), tail=(4, 4), cape=(66, 8, 0.2),
        fold=0.2)
    add("Gulp", root=(0, 1), nod=6, cheek=1, eye="happy", ear=6, crown=(0, -1, 0), hand=(-9, -16), other=(-11, -15), tail=(2, 2), cape=(70, 7, 0.4))
    add("Gulp", root=(0, 0), nod=14, cheek=1, head=(0, 0), eye="happy", ear=-4, crown=(0, 0, 0), hand=(-8, -15), other=(-10, -14), tail=(0, 1), cape=(72, 7, 0.6))
    add("Gulp", root=(0, 1), lean=-8, squash=1.0, nod=16, jaw=0.35, eye="happy", ear=0, crown=(0, 0, -4), hand=(-7, -9), other=(-9, -8), tail=(3, 3), cape=(80, 7, 0.8), fold=0.1)
    add("Shock", root=(1, 0), lean=-10, nod=12, jaw=1.0, eye="wide", ear=-26, crown=(0, -5, 6), hand=(9, -26), other=(-12, -27), claw=True, near=(-6, 0, 0), far=(5, 0, 0), tail=((8, -8), (12, -13), (11, -19), (14, -24)),
        cape=(92, 8, 0.1))
    add("Shock", root=(1, 1), lean=-4, nod=6, jaw=0.8, eye="wide", ear=-14, crown=(0, -2, 3), hand=(-9, -24), other=(-12, -24), claw=True, near=(-6, 0, 0), far=(5, 0, 0), tail=(2, 4), cape=(84, 8, 0.4))
    add("Shock", root=(0, 1), lean=8, nod=-10, eye="shut", ear=26, crown=(0, 1, 4), hand=(-6, -8), other=(-8, -7), near=(-5, 0, 0), far=(5, 0, 0), tail=((6, -3), (12, -1), (18, -2), (23, -3)), cape=(76, 7, 0.7))
    # the whistle: two fingers in his mouth; then the order
    add("Whistle", root=(0, 0), lean=-2, nod=6, eye="open", hand=(-13, -20), near=(-5, 0, 0), far=(5, 0, 0), tail=(1, 1), cape=(74, 7, 0.1))
    add("Whistle", root=(0, 1), lean=-10, nod=22, cheek=1, eye="shut", ear=-16, crown=(0, -3, -8), hand=(-13, -25), near=(-6, 0, 0), far=(5, 0, 0), tail=(3, 5), cape=(86, 8, 0.4))
    add("Whistle", root=(-1, 0), lean=14, nod=2, jaw=0.7, eye="angry", ear=12, crown=(0, 0, 4), hand=(-20, -19), claw=True, near=(-8, 0, 0), far=(6, 0, 20), tail=(4, 4), cape=(50, 11, 0.7), fold=0.3)
    # in the air: his cloak spread on nothing, the crown afloat, slices turning round him; then out with them
    for k in range(6):
        a = 2 * math.pi * k / 6.0
        add("Hover", root=(0, int(round(math.sin(a)))), lean=4, nod=8, jaw=0.0, eye="angry", ear=-10 + 6 * math.sin(a), crown=(0, -3 - int(round(math.cos(a))), 6 * math.sin(a)),
            near=(-4, -1 + int(round(math.sin(a + 1))), 30), far=(4, -2 + int(round(math.sin(a + 2.5))), 44), hand=(14, -33 + int(round(math.sin(a)))), other=(-17, -37 + int(round(math.sin(a + 1)))), claw=True,
            tail=((6, 0), (10, 4), (9 + 3 * math.cos(a), 10), (4 + 5 * math.cos(a), 14 + 2 * math.sin(a))), cape=(-24 + 8 * math.sin(a), 15, k / 6.0), hem=2.6, fold=k / 6.0)
    add("Cast", root=(0, -2), lean=10, squash=1.06, nod=-4, jaw=1.0, eye="angry", ear=-26, crown=(0, -6, 0), near=(-7, 0, 10), far=(7, -1, 54), hand=(-18, -14), other=(-20, -20), claw=True,
        tail=((7, 1), (13, 3), (19, 1), (24, -4)), cape=(-34, 16, 0.2), hem=2.6)
    add("Cast", root=(0, -1), lean=6, squash=1.02, nod=0, jaw=0.7, eye="angry", ear=-16, crown=(0, -4, 0), near=(-6, -1, 16), far=(6, -1, 48), hand=(-16, -13), other=(-18, -19), claw=True,
        tail=((7, 1), (13, 4), (18, 5), (23, 1)), cape=(-28, 15, 0.5), hem=2.6)
    # the wheel: more than he can carry
    add("Heave", root=(2, 1), lean=-12, nod=-6, eye="angry", near=(-6, 0, 0), far=(6, 0, 0), hand=(9, -10), other=(4, -12), prop=("wheel", 14, -12, 2), tail=(-2, 6), cape=(100, 6, 0.1), fold=0.2)
    add("Heave", root=(1, 4), lean=-4, squash=0.80, nod=8, jaw=0.5, eye="shut", ear=20, crown=(0, 1, 0), near=(-8, 0, 0), far=(8, 0, 0), hand=(5, -39), other=(-10, -39), prop=("wheel", -2, -50, 3),
        tail=((7, -4), (12, -8), (12, -14), (16, -19)), cape=(82, 7, 0.3), fold=0.4)
    add("Heave", root=(-1, 3), lean=2, squash=0.86, nod=10, jaw=0.6, eye="shut", ear=10, crown=(-1, 1, 4), near=(-9, -1, 0), far=(7, 0, 0), hand=(3, -40), other=(-12, -40), prop=("wheel", -5, -51, 4),
        tail=((7, -4), (13, -6), (15, -12), (12, -17)), cape=(76, 7, 0.5), fold=0.6)
    add("Heave", root=(-3, 0), lean=30, squash=1.04, nod=6, jaw=1.0, eye="angry", ear=30, crown=(0, -3, 10), near=(-11, 0, 0), far=(7, 0, 46), hand=(-20, -25), other=(-22, -27), claw=True,
        tail=((8, -4), (15, -7), (21, -11), (26, -16)), cape=(18, 13, 0.7), fold=0.2, hem=3.0)
    add("Heave", root=(-4, 2), lean=36, squash=0.94, nod=-4, jaw=0.4, eye="angry", ear=24, crown=(0, -1, 6), near=(-10, 0, 0), far=(9, -6, 70), hand=(-19, -11), other=(-20, -12), claw=True,
        tail=((9, -6), (16, -10), (22, -12), (27, -11)), cape=(34, 12, 0.9), fold=0.3, hem=3.0)
    # head first into the ground, and out of it again
    add("Dive", root=(0, -6), lean=10, squash=1.06, nod=20, eye="angry", ear=30, near=(0, -4, 60), far=(6, -4, 64), hand=(-12, -36), other=(-15, -34), claw=True, tail=((6, -6), (10, -2), (13, 3), (12, 8)),
        cape=(76, 13, 0.1), hem=2.2)
    for k, sp in enumerate((-72, -128, -150, -150)):
        add("Dive", root=(0, (-12, -8, -2, -2)[k]), lean=4, squash=1.08, nod=22, eye="shut" if k > 1 else "angry", ear=36, near=((1, 1, 1, -5)[k], (0, 0, 1, -3)[k], 60), far=((6, 6, 7, 3)[k], (0, 1, -3, 1)[k], 64),
            hand=(-9, -40), other=(-12, -39), claw=True, tail=((6, -1), (10, 3), (12 + (k == 2) * 3, 8), (10 - (k == 3) * 4, 14)), cape=(84, 14, 0.2 + 0.2 * k), hem=2.2, spin=sp)
    for k in range(2):
        add("Burst", root=(0, 0), lean=0, squash=1.1, nod=18, jaw=1.0, eye="angry", ear=20 - 30 * k, crown=(0, (2, -2)[k], 0), near=(-1, 1, 60), far=(5, 2, 64), hand=(-5, -42), other=(-12, -40), claw=True,
            tail=((5, -1), (8, 4), (9, 9), (7, 14)), cape=(88, 14, 0.3 * k), hem=2.4)
    # the entrance: his crown comes down after him
    add("Preen", root=(0, 0), nod=34, eye="wide", jaw=0.5, crown=None, hand=(-10, -17), other=(-12, -19), claw=True, near=(-5, 0, 0), far=(5, 0, 0), tail=(0, 2), cape=(74, 7, 0.1))
    add("Preen", root=(0, 3), squash=0.86, head=(0, 1), eye="shut", ear=24, crown=(2, 1, 12), hand=(-10, -12), other=(9, -12), claw=True, near=(-6, 0, 0), far=(6, 0, 0), tail=(3, -2), cape=(66, 8, 0.3), fold=0.2)
    add("Preen", root=(0, 0), nod=4, eye="open", crown=(1, 0, 6), hand=(-9, -33), other=(-7, -11), near=(-5, 0, 0), far=(5, 0, 0), tail=(1, 1), cape=(74, 7, 0.5))
    add("Preen", root=(0, -1), lean=-6, squash=1.06, nod=10, eye="happy", crown=(0, 0, 0), hand=(-5, -10), other=(-9, -9), near=(-5, 0, 0), far=(5, 0, 0), tail=(3, 4), cape=(80, 8, 0.7), fold=0.2)
    # swearing, as the thief did
    for k in range(4):
        add("Swear", root=(0, 0), lean=11, nod=2, jaw=(0.95, 0.95, 0.4, 0.4)[k], eye="angry", ear=(8, 12, 16, 12)[k], crown=(0, (-1, -2, -1, 0)[k], (0, 3, 3, 0)[k]), near=(-6, -(k == 1) * 3, 0),
            far=(5, 0, 0), hand=((-19, -14), (-21, -15), (-17, -13), (-21, -14))[k], other=(-3, -9), tail=((-1, 0, 1, 0)[k], (3, 4, 4, 3)[k]), cape=(66, 9, k / 4.0), fold=0.1)
    # the end
    add("Hurt", root=(1, 0), lean=-24, nod=26, jaw=1.0, eye="cross", ear=-26, crown=None, near=(-9, -3, -20), far=(2, 0, -10), hand=(-13, -24), other=(8, -27), claw=True, tail=((8, -8), (12, -12), (18, -13), (22, -18)),
        cape=(100, 9, 0.2))
    add("Hurt", root=(1, 0), lean=-26, nod=20, jaw=0.8, eye="cross", ear=-16, crown=None, near=(-10, -5, -30), far=(-1, -3, -20), hand=(-12, -27), other=(9, -23), claw=True, tail=((8, -6), (13, -9), (18, -14), (20, -20)),
        cape=(96, 9, 0.6))
    for k in range(12):                                                  # knocked head over heels, limp, his crown gone its own way
        w = math.sin(2 * math.pi * k / 6.0)
        add("Tumble", root=(0, 0), lean=-8, nod=20, jaw=0.8, eye="cross", ear=-20, crown=None, near=(-8, -4 - int(round(w)), -10), far=(5, -3 + int(round(w)), 30),
            hand=(-13, -22 - int(round(2 * w))), other=(9, -25 + int(round(2 * w))), claw=True, tail=((6, -4), (11, -7), (15, -4), (19, -7)), cape=(94, 10, k / 12.0), hem=2.0, spin=30 * k,
            pivot=(-1.0, -17.0))
    for k in range(3):
        add("Down", root=(0, 7), lean=-2, nod=(24, 14, 14)[k], jaw=(0.9, 0.5, 0.6)[k], eye="cross", ear=(-20, 10, 10)[k], crown=None, near=((-9, -6, 0), (-8, -4, 10), (-10, -4, 0))[k],
            far=((-4, -3, 10), (-3, -1, 20), (-2, -2, 20))[k], hand=((-13, -20), (9, -24), (9, -23))[k], other=((-12, -26), (-12, -22), (-11, -23))[k], claw=True,
            tail=((5, 0), (8, 5), (8, 11), (5, 16)), cape=(88, 9, 0.2 * k), spin=90)
    for k in range(2):
        add("Carried", root=(0, 1 - k), lean=-10, nod=30, jaw=0.6, eye="cross", ear=-20, crown=None, near=(-3 + k, 2, 40), far=(3, 3, 44), hand=(12, -25 - k), other=(11, -20 + k), claw=True, tail=((6, 0), (12, 2), (16, 6), (17, 12)),
            cape=(74, 11, 0.4 * k), spin=90)
    return out


# the aiming sheet: both his arms and the gun at every angle ----------------------------------------------------------------------

AIMS = list(range(-80, 61, 10))


def aim_hand(a):
    """Where the fist is, from the rig's origin (no lean, no bob), for a gun turned `a` degrees down from level."""
    if a < 0:
        t = -a / 80.0
        return round(-5 - 1 * t - 2 * math.sin(math.pi * t)), round(-14 - 9 * t)
    t = a / 60.0
    return round(-5 + 1 * t), round(-14 - 1 * t)


def gun_cell(a):
    """Facing left; the shoulders are the aiming body's (no lean, no bob). The far paw holds the fore-end from below."""
    cv = KIT.canvas()
    hand = tuple(whole(v) for v in aim_hand(a))
    gun = KIT.canvas()
    spots = shitgun.draw(gun, hand, a)
    fx, fy = spots["fore"]
    parts, _ = arm((-4.6, -14.6), (fx / SIZE, (fy + 1) / SIZE), 0, 1, lo=1, hi=4)
    model(cv, parts)
    cv.over(gun)
    cv.rows(math.floor(fx) - 2, math.floor(fy) - 1, PAW)
    parts, near = arm((1.4, -14.6), (hand[0] / SIZE, hand[1] / SIZE), 0, -1)
    model(cv, parts)
    near = px(near)
    cv.rows(math.floor(near[0]) - 2, math.floor(near[1]) - 2, PAW)
    return cv, spots["muzzle"]


# the crown on its own, his little rats, his shots, his icons ------------------------------------------------------------------------

CROWN_TURNS = 12


def loose_crown(k):
    """The crown off his head, k steps of 30 degrees over; its middle at the cell's."""
    cv = KIT.canvas()
    a = 2 * math.pi * k / CROWN_TURNS
    x, y = rot(0.0, 4.6, math.degrees(a))
    p = Pose("Crown", crown=(1.4, 7.4, -math.degrees(a)))
    crown(cv, Frame(x, y, 0.0), p)
    return cv


TINY = [check(r, "TINY") for r in (              # his little rats, a scurry of four
    ("....00............", "...0EE000000......", "..054D43333200....", "B54k44333322220...", ".04444333222221...", "..00033222222110DD", "....0D00..0D0.DD..", "...0DD0..0DD0....."),
    ("....00............", "...0EE000000......", "..054D43333200....", "B54k44333322220...", ".04444333222221.D.", "..0003322222211DD.", "...0D0...00D0.....", "..0DD0....0DD0...."),
    ("..................", "....00............", "...0EE000000....D.", "..054D43333200.D..", "B54k44333322220D..", ".0444433322222100.", "..0000D322D0000...", ".....0DD0DD0......"),
    ("....00............", "...0EE000000.....D", "..054D43333200..D.", "B54k44333322220D..", ".04444333222221...", "..00033222222110..", ".....0D0.0D0......", "....0DD00DD0......"),
)]
COATS = (FUR[:5] + [FUR[6]], [IV[0], IV[1], HI[3], IV[2], IV[3], IV[4]], [HI[0], HI[1], HI[2], HI[3], HI[4], HI[6]])     # olive, ash, brown


def tiny(k, coat):
    key = dict(KEY)
    key.update({str(i): COATS[coat][i] for i in range(6)})
    kit = Kit(key, [COATS[coat], BL], "")
    cv = kit.canvas()
    cv.rows(0, 0, TINY[k])
    return image(cv, 18, 8, 0, 0)


HEADINGS = 16


def wedge(k):
    """A sharp sliver of cheese at heading k (22.5 degrees apart), point first: a bright edge, a dark rind behind."""
    cv = KIT.canvas()
    a = 2 * math.pi * k / HEADINGS
    ca, sa = math.cos(a), math.sin(a)
    for yy in range(-9, 9):
        for xx in range(-9, 9):
            votes = {}
            for j in range(4):
                for i in range(4):
                    wx, wy = xx + (i + 0.5) / 4, yy + (j + 0.5) / 4
                    lx, ly = wx * ca + wy * sa, -wx * sa + wy * ca      # the point is at +x
                    if not (-5.6 <= lx <= 6.6 and abs(ly) <= (6.6 - lx) * 0.30):
                        continue
                    up = -(wy + 0.35 * wx)                               # the lit side stays the sky's
                    c = AM[1] if lx < -4.0 else GI[4] if (lx + 1.8) ** 2 + (ly - 0.6) ** 2 < 1.2 else AM[5] if ly * ca - lx * 0.0 < -0.3 * (1 if ca >= 0 else -1) and up > -1 else AM[4] if lx > -1 else AM[3]
                    votes[c] = votes.get(c, 0) + 1
            if sum(votes.values()) >= 8:
                cv.put(xx, yy, max(votes, key=votes.get))
    ring(cv, HI[0])
    return image(cv, 18, 18, 9, 9)


HEAD_ICON = check((
    "...U......U......U....",
    "..UZU....UZU....UYU...",
    "...UXU..UYXWU..UXU....",
    "...UYXUUYXXWWUUXWU....",
    "...UYYXXXXXXWWWWVU.00.",
    "...UYPQXXihXXPQWVU0540",
    "...UYYYXXXXXWWWWV05FE3",
    "...UUUUUUUUUUUUUU4FFED",
    ".....0554443333320EFED",
    "....055000004333330DD0",
    "...0555gkyy04433333320",
    ".BB6665kkyy14443333320",
    "BDDC555kkyo14444333320",
    ".BCB44444oo14444333320",
    "..00444444444443333220",
    "...000000044443333220.",
    "...0w00.00044333220...",
    "...0t0....00000000....",
    "....0.................",
), "HEAD_ICON")
QUEST_ICON = check((
    "..U....U....U...",
    ".UZU..UZU..UYU..",
    "..UXUUYXWUUXU...",
    "..UYXXXXXWWVU00.",
    "..UYPQXihXPWV540",
    "..UUUUUUUUUUUFE3",
    "....0554433330ED",
    "...055000433330D",
    "..0555gky0433320",
    ".B6655kky1443320",
    "BDC5554yo1443320",
    ".BB4444444443320",
    "..0000004443320.",
    "..0w0..0000000..",
    "..0t0...........",
    "...0............",
), "QUEST_ICON")


def column(images, gap=1):
    w, h = images[0].size
    out = Image.new("RGBA", (w, (h + gap) * len(images)), (0, 0, 0, 0))
    for k, im in enumerate(images):
        out.paste(im, (0, k * (h + gap)))
    return out


def one(rows, kit=KIT):
    cv = kit.canvas()
    cv.rows(0, 0, rows)
    return image(cv, len(rows[0]), len(rows), 0, 0)


COLUMNS = 11


def table(name, values, kind="sbyte"):
    return "\t\tpublic static readonly %s[] %s = { %s };" % (kind, name, ", ".join(str(int(round(v))) for v in values))


RIG = """// <auto-generated> by art/secrets/ratfever/make_rat_king_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Secrets.RatFever.Boss
{
	/// <summary>The Rat King's grid sheets (game px, facing left): far (tail, far boot and arm), middle (cloak, body, head, crown), near (near boot
	/// and arm, what he holds), equal cells in columns with 2 px beside and under each; the origin is the ground between his feet. In the Aim
	/// and Fire frames he has no arms: they and the gun are a cell of the gun sheet, one an angle (AimMin to AimMax, degrees down from
	/// level), drawn from the same origin and carried by the frame (RideX, RideY). Every point is from the origin, facing left.</summary>
	public static class RatKingRigData
	{
		public const int CellWidth = %(cw)d, CellHeight = %(ch)d, OriginX = %(ox)d, OriginY = %(oy)d, Columns = %(cols)d, Frames = %(frames)d;
%(seq)s
		/// <summary>His body for hits: from his boots to his ears.</summary>
		public const int BodyWidth = 34, BodyHeight = 54;
		/// <summary>His middle, what a flip turns round.</summary>
		public const int MiddleY = %(midy)d;
		/// <summary>Px run in one turn of the gallop.</summary>
		public const int RunCycle = %(run)d;
		public const int AimMin = %(a0)d, AimMax = %(a1)d, AimStep = %(da)d, Aims = %(aims)d;
		public const int GunCellWidth = %(gw)d, GunCellHeight = %(gh)d, GunOriginX = %(gox)d, GunOriginY = %(goy)d, GunColumns = 5;
		/// <summary>The gun's shoulder, his crown's middle, his open mouth under the falling slice, the paw that throws it, the one that throws the
		/// wheel (its middle).</summary>
		public const int ShoulderX = %(sx)d, ShoulderY = %(sy)d, CrownX = %(crx)d, CrownY = %(cry)d, MouthX = %(mx)d, MouthY = %(my)d, TossX = %(tx)d, TossY = %(ty)d, WheelX = %(wx)d, WheelY = %(wy)d;
		public const int WheelCell = 44, WheelTurns = %(turns)d, SliceCell = 40, WedgeCell = 36, WedgeHeadings = %(heads)d, CrownCell = %(cc)d, CrownTurns = %(ct)d;
		public const int TinyWidth = 36, TinyHeight = 16, TinyFrames = 4, TinyCoats = 3;
%(tables)s
	}
}
"""


def mouth():
    """The middle of his open mouth in the Gape frames, art px from the origin."""
    p = next(f for f in frames() if f.name == "Gape")
    rx, ry = p.root
    B = Frame(rx, -5.0 + ry, -math.radians(p.lean))
    neck = B.to_world(-1.2, -11.6)
    ox, oy = rot(-1.6, -9.0, -p.lean * 0.35 + p.nod * 0.5)
    H = Frame(neck[0] + ox + p.head[0], neck[1] + oy + p.head[1], math.radians(p.nod))
    return H.to_world(-9.0, 6.0)


def write_rig(fr, cells, gun_cells, muzzles, crown_cells):
    names = [p.name for p in fr]
    mx, my = mouth()
    text = RIG % dict(cw=cells.w * 2, ch=cells.h * 2, ox=cells.ox * 2, oy=cells.oy * 2, cols=COLUMNS, frames=len(fr), midy=2 * whole(MIDDLE[1]), run=round(8 * 9.9 * math.cos(math.pi / 4) * 2 * SIZE), sx=2, sy=2 * whole(-15), tx=2 * whole(-10), ty=2 * whole(-44), wx=2 * whole(-20), wy=2 * whole(-37),
                      seq="\n".join("\t\tpublic const int %s = %d, %sFrames = %d;" % (n, names.index(n), n, names.count(n)) for n in dict.fromkeys(names)),
                      a0=AIMS[0], a1=AIMS[-1], da=AIMS[1] - AIMS[0], aims=len(AIMS), gw=gun_cells.w * 2, gh=gun_cells.h * 2, gox=gun_cells.ox * 2, goy=gun_cells.oy * 2,
                      crx=2 * whole(-4), cry=2 * whole(-39), mx=round(mx * 2 * SIZE), my=round(my * 2 * SIZE), turns=CHEESE_TURNS, heads=HEADINGS, cc=crown_cells.w * 2, ct=CROWN_TURNS,
                      tables="\n".join((table("RideX", [whole(p.root[0]) * 2 for p in fr]), table("RideY", [whole(p.root[1]) * 2 for p in fr]), table("MuzzleX", [m[0] * 2 for m in muzzles], "short"),
                                        table("MuzzleY", [m[1] * 2 for m in muzzles], "short"))))
    path = OUT + "Boss/RatKingRigData.cs"
    with open(os.path.join(os.getcwd(), path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", path)


class Square(Cells):
    """Cells with the origin in their middle."""

    def __init__(self, cvs, columns=1):
        super().__init__(cvs, columns)
        r = max(self.ox, self.oy, self.w - self.ox, self.h - self.oy)
        self.ox = self.oy = r
        self.w = self.h = r * 2


def export_all(fr, planes):
    boss = OUT + "Boss/"
    cells = Cells([cv for pl in planes for cv in pl], COLUMNS)
    for k, suffix in enumerate(("_Far", "", "_Near")):
        export(cells.grid([pl[k] for pl in planes]), boss + "RatKing%s.png" % suffix)
    guns = [gun_cell(a) for a in AIMS]
    gun_cells = Cells([g for g, _ in guns], 5)
    export(gun_cells.grid([g for g, _ in guns]), boss + "RatKing_Gun.png")
    crowns = [loose_crown(k) for k in range(CROWN_TURNS)]
    crown_cells = Square(crowns)
    export(crown_cells.grid(crowns), boss + "RatKing_Crown.png")
    write_rig(fr, cells, gun_cells, [m for _, m in guns], crown_cells)
    coats = Image.new("RGBA", (19 * 3, 9 * 4), (0, 0, 0, 0))
    for c in range(3):
        for k in range(4):
            coats.paste(tiny(k, c), (19 * c, 9 * k))
    export(coats, boss + "RatKing_Court.png")
    export(column([image(cheese(k), 22, 22, 11, 11) for k in range(CHEESE_TURNS)]), boss + "RatCheeseWheel.png")
    export(column([image(slice_(k), 20, 20, 10, 10) for k in range(CHEESE_TURNS)]), boss + "RatCheeseSlice.png")
    export(column([wedge(k) for k in range(HEADINGS)]), boss + "RatCheeseWedge.png")
    export(one(HEAD_ICON), boss + "RatKing_Head_Boss.png")
    export(one(QUEST_ICON), OUT + "TheKingIcon.png")
    export(cropped(crowns[0]), OUT + "Gores/RatKing_GoreCrown.png")
    gun = shitgun.KIT.canvas()
    shitgun.parts(gun)
    export(cropped(gun), OUT + "Gores/RatKing_GoreGun.png")


def render(i):
    return king(frames()[i])


def render_all(which, jobs=6):
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(render, which))


def picked(text, n):
    if not text:
        return list(range(n))
    return [v for part in text.split(",") for v in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else (int(part),))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--range", default=None)
    ap.add_argument("--name", default=None, help="only the frames of these animations")
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = frames()
    which = picked(a.range, len(fr))
    if a.name:
        which = [i for i in which if fr[i].name in a.name.split(",")]
    planes = render_all(which, a.jobs)
    if a.preview:
        sheet_preview([flat(pl) for pl in planes], a.preview, a.scale, a.cols, bgs=((96, 104, 112),))
    if not a.no_export and not a.range and not a.name:
        export_all(fr, planes)


if __name__ == "__main__":
    main()
