"""Source for the Magical Snail of the Grotto-Garden (D4). Run from the repo root:

    python -P art/secrets/grottogarden/make_snail_art.py [--preview FILE] [--only Idle0,Feed2] [--scale 8] [--cols 4] [--no-export]

v2, 0.74.0 (user: "rework/redesign the magical snail as it is bellow average in quality, it should look more mystical and cooler with a bigger shell
instead of stupid"). v1 (0.73.0: a small shell, ball eyes with pupils, a grin) is art/secrets/previous/make_snail_art_0-73-0.py.

An old spirit of the caves: a great spiral shell of indigo stone, fluted round its rim, its seam and the runes on it inlaid with gold, split along its
crest by the crimson crystals that grew out of it; under it a dark, slender body with lights along its flank, a swan's neck, a crown of small crystals,
long feelers, and two lamps on its stalks where a snail has eyes. No face to speak of: it looks at nobody.

Facing left, art pixels, the ground under its foot at y = 0. Everything round is worked out at four samples a pixel each way (`paint`), its light from the
top left; what must read (the head, the runes, the lamps) is typed by hand.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bosses", "trashtr0m"))
from partkit import Canvas, Cells, Kit, check, export, flat, glow_of, image, sheet_preview, tidy  # noqa: E402,F401
from rig import RAMP  # noqa: E402

OUT = "Content/Secrets/GrottoGarden/"
COLUMNS = 7
SKIN = [(5, 25, 28), (5, 32, 51), (6, 67, 88), (8, 100, 114), (11, 135, 137), (12, 176, 161), (96, 196, 212), (156, 230, 232)]
STONE = [(18, 7, 28), (35, 29, 63), (58, 47, 88), (62, 56, 116), (94, 92, 175), (111, 107, 187), (135, 128, 201), (198, 189, 255)]
GEM = [RAMP["crimson"][0], RAMP["carmine"][0], RAMP["crimson"][2], RAMP["crimson"][3], RAMP["carmine"][3], RAMP["carmine"][4], RAMP["bloom"][6]]
GOLD = [RAMP["gilt"][1], RAMP["gilt"][3], RAMP["gilt"][5], RAMP["gilt"][7], RAMP["gilt"][8], RAMP["gilt"][9]]
FR = RAMP["frog"]
LAMP = [(46, 128, 160), (67, 221, 248), (156, 230, 232), RAMP["gilt"][9]]
KEY = {}
KEY.update(zip("abcdefgh", SKIN))
KEY.update(zip("ABCDEFGH", STONE))
KEY.update(zip("0123456", GEM))
KEY.update(zip("opqrst", GOLD))
KEY.update(zip("IJKLMNOP", FR))
KEY.update(zip("wxyz", LAMP))
KEY.update(zip("WXYZ", [RAMP["ember"][1], RAMP["ember"][2], RAMP["ember"][3], RAMP["gilt"][9]]))     # the same lights when it is angry
KEY.update(v=(94, 50, 140))
KEY.update(U=RAMP["bloom"][1], V=RAMP["bloom"][2])
BUD = [RAMP["emerald"][2], RAMP["emerald"][4], RAMP["emerald"][5], RAMP["emerald"][6]]
KIT = Kit(KEY, [SKIN, STONE, GEM, GOLD, FR, LAMP, RAMP["bloom"], RAMP["emerald"], RAMP["ember"]], glow="123456rstwxyzWXYZ")
LIGHT = (-0.56, -0.66, 0.50)


def paint(cv, box, fn, edge=None, n=4, keep=None):
    """A shape worked out at n x n samples a pixel: `fn(x, y)` -> a letter, or None outside; each pixel takes the letter most of it has. `edge`: the
    letter of its outline (outside it), or a function (x, y, dx, dy) -> letter or None."""
    body = {}
    for y in range(math.floor(box[1]), math.ceil(box[3]) + 1):
        for x in range(math.floor(box[0]), math.ceil(box[2]) + 1):
            votes = {}
            for j in range(n):
                for i in range(n):
                    c = fn(x + (i + 0.5) / n, y + (j + 0.5) / n)
                    if c is not None:
                        votes[c] = votes.get(c, 0) + 1
            if sum(votes.values()) * 2 >= n * n:
                body[(x, y)] = max(votes, key=lambda c: (votes[c], c))
    if edge:
        for (x, y) in body:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) not in body:
                    c = edge(x + dx, y + dy, dx, dy) if callable(edge) else edge
                    if c:
                        cv.dot(x + dx, y + dy, c)
    for (x, y), c in body.items():
        if keep is None or keep(x, y):
            cv.dot(x, y, c)
    return body


# ---- the shell ------------------------------------------------------------------------------------------------------------------------
HUB, GIRTH, WIND, MOUTH = (11.0, -20.5), 25.0, 2.0, 146.0        # its middle; its radius at the mouth; how much each turn shrinks; the mouth's direction, degrees


def whorl(x, y, up=0):
    """Where a point lies on the spiral: (turns in from the mouth, how far across the whorl from its inner seam 0..1, the whorl's width, radius), or
    None off the shell."""
    dx, dy = x - HUB[0], y - HUB[1] + up
    r = math.hypot(dx, dy)
    phi = (math.degrees(math.atan2(dy, dx)) - MOUTH) % 360.0 / 360.0
    outer = GIRTH * WIND ** -phi
    if r > outer:
        return None
    n = 0
    while n < 6 and r <= outer / WIND:
        outer /= WIND
        n += 1
    inner = outer / WIND
    return phi + n, (r - inner) / (outer - inner), outer - inner, r


def on_shell(turn, across, up=0):
    """The point `turn` turns in from the mouth and `across` the whorl (0 its seam, 1 its rim)."""
    outer = GIRTH * WIND ** -turn
    r = outer / WIND + across * (outer - outer / WIND)
    a = math.radians(MOUTH + 360.0 * turn)
    return HUB[0] + r * math.cos(a), HUB[1] - up + r * math.sin(a)


RUNES = [check(r) for r in (("r..r", ".rr.", "..r.", ".rr.", "r..r"), (".rr.", "r..r", "rr.r", "r...", "r..."), ("..r.", ".rr.", "r.r.", "..r.", ".rrr"), ("r.r.", "rrr.", "..rr", ".r..", "rr.."),
                         (".rr.", "r...", "rrr.", "..r.", ".r.."), ("rrrr", ".r..", ".rr.", "...r", "..r."))]
RUNES_AT = (0.085, 0.165, 0.245, 0.325, 0.625, 0.715, 0.805)
STARS = ((0.045, 0.80), (0.125, 0.74), (0.21, 0.20), (0.49, 0.62), (0.56, 0.36), (0.57, 0.80), (0.67, 0.84), (0.76, 0.82), (0.86, 0.76), (0.93, 0.44), (1.12, 0.62), (1.62, 0.60))


CACHE = {}


def shell(cv, p):
    """The shell, its seam and its runes. (Its stone is the same at every height: worked out once.)"""
    up = p.up

    def tone(x, y):
        w = whorl(x, y, up)
        if w is None:
            return None
        turn, f, wide, r = w
        dx, dy = x - HUB[0], y - HUB[1] + up
        if r < 2.0:
            return "t" if r < 1.2 else "s"                       # the heart of it
        ux, uy = dx / r, dy / r
        deep = f * wide                                          # px from the seam
        if deep < (1.1 if wide > 4 else 0.9):
            return "r" if dx * LIGHT[0] + dy * LIGHT[1] > -2 else "q"
        a = 2.0 * f - 1.0
        nr = 0.95 * a
        nz = math.sqrt(max(0.0, 1.0 - nr * nr))
        lit = ux * nr * LIGHT[0] + uy * nr * LIGHT[1] + nz * LIGHT[2]
        lit = min(0.80, lit - 0.20 - 0.08 * min(turn, 2.0) - 0.012 * dy)
        if turn < 1.0 and f > 0.58 - 0.10 * math.sin(turn * 40):    # flutes carved round the rim of the last turn: a groove, its lit side
            g = (turn * 21.0 * (1.0 - 0.30 * turn) + 0.42 * f) % 1.0
            lit += -0.52 if g < 0.18 else 0.16 if g < 0.40 else -0.04
        elif turn >= 1.0 and f > 0.5:
            g = (turn * 13.0 + 0.4 * f) % 1.0
            lit += -0.22 if g < 0.30 else 0.0
        if deep < 2.1:
            lit -= 0.40                                          # the seam's own shadow
        i = 1 + int(max(0.0, min(0.999, (lit + 0.40) / 1.35)) * 6.6)
        return "ABCDEFGH"[min(7, i)]
    if up not in CACHE:
        CACHE[up] = paint(Canvas(KIT), (HUB[0] - 29, HUB[1] - 26 - up, HUB[0] + 22, HUB[1] + 24 - up), tone)
    body = CACHE[up]
    for (x, y) in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in body:
                cv.dot(x + dx, y + dy, "A")
    for (x, y), c in body.items():
        cv.dot(x, y, p.fire(c))
    for k, turn in enumerate(RUNES_AT):
        x, y = on_shell(turn, 0.42 if turn < 0.5 else 0.62, up)
        for j, row in enumerate(RUNES[k % len(RUNES)]):
            for i, ch in enumerate(row):
                q = (round(x) - 2 + i, round(y) - 2 + j)
                if ch != "." and q in body:
                    lit = 3 if p.pulse is None else (p.pulse + k) % 6
                    cv.dot(q[0], q[1], p.fire("s" if lit == 0 else "r" if lit in (1, 5) else "q"))
    for k, (turn, across) in enumerate(STARS):                # flecks of light deep in the stone, like stars
        x, y = on_shell(turn, across, up)
        on = 3 if p.pulse is None else (p.pulse + k * 5) % 12
        cv.dot(math.floor(x), math.floor(y), p.fire("z" if on == 0 else "y" if on in (1, 11) else "x" if on in (2, 10) else "w") if p.pulse is not None else "G")
    return body


# ---- the crystals ----------------------------------------------------------------------------------------------------------------------
def crystal(cv, foot, lean, length, width, blaze=0):
    """A six-sided column with a point, seen on an edge: three facets, each with its own face at the point, a bright ridge between the lit one and the
    front, flaws inside the big ones, darker where it grows out of the stone."""
    a = math.radians(lean)
    ux, uy, ex, ey = math.sin(a), -math.cos(a), math.cos(a), math.sin(a)
    half, neck, big = width / 2, length - width * (1.25 if width > 6 else 1.4), width > 5
    key = (foot, lean, length, width)
    body, known = CACHE.setdefault(key, {}), key in CACHE and CACHE[key]
    r = -1 if known else int(length + width) + 2
    for y in range(int(foot[1]) - r, int(foot[1]) + r):
        for x in range(int(foot[0]) - r, int(foot[0]) + r):
            votes = {}
            for j in range(4):
                for i in range(4):
                    dx, dy = x + (i + 0.5) / 4 - foot[0], y + (j + 0.5) / 4 - foot[1]
                    s, w = dx * ux + dy * uy, dx * ex + dy * ey
                    if s < -0.6 or s > length:
                        continue
                    grow = 0.80 + 0.20 * min(1.0, s / max(1.0, neck))   # a little narrower at its foot
                    room = half * grow if s < neck else half * (1 - (s - neck) / (length - neck))
                    if abs(w + (0.16 * half * max(0.0, (s - neck) / (length - neck)))) > room:
                        continue
                    f = w / (half * grow)
                    if s <= neck:
                        c = 4 if f < -0.36 else 3 if f < 0.32 else 2
                        if big and abs(f + 0.36) < 0.11:
                            c = 5
                        elif big and -0.24 < f < 0.24 and (abs((s - 0.46 * length) - f * 7) < 0.75 or abs((s - 0.22 * length) + f * 5) < 0.6):
                            c = 4
                        elif big and f > 0.4 and abs((s - 0.36 * length) - f * 6) < 0.8:
                            c = 1
                        if s < length * 0.26:
                            c -= 1
                    else:
                        c = 5 if f < -0.12 * (1 if s < (neck + length) / 2 else 0) else 4 if f < 0.34 * (length - s) / (length - neck) + 0.04 else 3
                    votes[c] = votes.get(c, 0) + 1
            if sum(votes.values()) >= 8:
                body[(x, y)] = max(votes, key=lambda c: (votes[c], c))
    for (x, y) in body:
        for dx, dy in ((1, 0), (-1, 0), (0, -1), (0, 1)):
            q = (x + dx, y + dy)
            if q not in body and (dy <= 0 or q not in cv.px):
                cv.dot(q[0], q[1], "0")
    for (x, y), c in body.items():
        cv.dot(x, y, str(max(1, min(6, c + blaze))))
    if width > 3:                                              # the glint under its point
        q = math.floor(foot[0] + ux * neck - ex * half * 0.45), math.floor(foot[1] + uy * neck - ey * half * 0.45)
        for d in ((0, 0), (0, 1)) if big else ((0, 0),):
            if (q[0] + d[0], q[1] + d[1]) in body:
                cv.dot(q[0] + d[0], q[1] + d[1], "6")


# where each grows: (from the shell's middle; its lean, degrees to the right; length; width): the far ones first, the great one, the chips before the rim
CREST = ((-13.0, -11.0, -42, 9.0, 4.0), (16.6, -5.0, 62, 12.0, 4.8), (-9.0, -13.0, -26, 15.0, 5.2), (14.0, -9.0, 44, 16.0, 6.0), (-4.0, -13.0, -12, 21.0, 6.8), (10.4, -11.0, 27, 22.0, 7.6),
         (3.0, -12.0, 5, 30.0, 10.2))
CHIPS = ((-8.4, -15.4, -30, 7.5, 3.8), (7.6, -15.0, 17, 10.5, 4.6), (-1.6, -16.6, -7, 9.5, 4.4), (14.0, -9.6, 50, 8.5, 4.2), (16.4, -3.4, 76, 6.0, 3.2))


def gem(cv, p, spec):
    x, y, lean, length, width = spec
    crystal(cv, (HUB[0] + x, HUB[1] + y - p.up), lean, length, width, p.blaze)


def shine_on(cv, body):
    """The crystals' own light on the stone they grew out of, strongest at their feet."""
    gems = {KEY[c] for c in "23456"}
    feet = [q for q in cv.px if cv.px[q] in gems]
    stone = [KEY[c] for c in "CDEFGH"]
    far = {}
    for x, y in feet:
        for dx in range(-4, 5):
            for dy in range(-1, 5):
                q, d = (x + dx, y + dy), dx * dx + dy * dy
                if d <= 16 and q in body and d < far.get(q, 99):
                    far[q] = d
    for q, d in far.items():
        if cv.px.get(q) in stone:
            i = stone.index(cv.px[q])
            if d <= 5:
                cv.dot(q[0], q[1], "U" if i < 2 else "V" if i < 4 else "V")
            elif d <= 11 and i < 5:
                cv.dot(q[0], q[1], "B" if i == 0 else "U" if i < 3 else "v")
            elif i < 4 and (q[0] + q[1]) % 2 == 0:
                cv.dot(q[0], q[1], "U" if i < 2 else "v")


MOSS = check((
    "...JKLK....",
    ".JKLMLKLKJ.",
    "JKKLKKJKLKJ",
    ".IJKJIIJKJI",
    "..IJI..IJ..",
))
STRANDS = ((0.5, 1, 8, 0), (3.5, 3, 12, 1), (7.5, 2, 9, 2), (9.5, 0, 5, 0))        # along the cushion, down it, length, which way it bends first


def moss(cv, p):
    """What has grown on it since: a cushion on the shell's back, and strands of the grotto's own glowing vine hanging off it."""
    x, y = math.floor(HUB[0]) + 11, math.floor(HUB[1]) + 1 - p.up
    for dx, dy, n, k in STRANDS:
        px = x + math.floor(dx)
        for j in range(n):
            if j and (j + k) % 4 == 3:
                px += 1 if (j // 4 + k) % 2 else -1
            sway = round(p.feel * 0.5) if j > n - 4 else 0
            q = (px + sway, y + 3 + dy + j)
            cv.dot(q[0], q[1], "J" if j % 2 else "K")
            if j % 3 == 1 and j < n - 2:
                cv.dot(q[0] + (1 if (j + k) % 2 else -1), q[1], "I" if j % 2 else "L")
        if n > 6:
            for ax, ay, c in ((-1, 0, "1"), (1, 0, "1"), (0, 0, "3"), (0, 1, "1"), (0, -1, "2")):
                cv.put(q[0] + ax, q[1] + 1 + ay, BUD[int(c)], True)
    cv.rows(x, y, MOSS)


# ---- the snail -----------------------------------------------------------------------------------------------------------------------------
def spline(pts, n=6):
    out = []
    p = [pts[0]] + list(pts) + [pts[-1]]
    for k in range(1, len(p) - 2):
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * p[k][i] + (p[k + 1][i] - p[k - 1][i]) * t + (2 * p[k - 1][i] - 5 * p[k][i] + 4 * p[k + 1][i] - p[k + 2][i]) * t * t
                                    + (3 * p[k][i] - p[k - 1][i] - 3 * p[k + 1][i] + p[k + 2][i]) * t ** 3) for i in (0, 1)))
    return out + [pts[-1]]


def ramped(w, n):
    out = []
    for k in range(n):
        t = k / (n - 1) * (len(w) - 1)
        i = min(len(w) - 2, int(t))
        out.append(w[i] + (w[i + 1] - w[i]) * (t - i))
    return out


NECK = (-21.0, -31.0)


def body(cv, p):
    """One long, dark muscle: the tail's tip, the foot along the ground, the raised front, up to its head. Lights along its flank, faint bands up its
    chest, and where it rests the ground shines."""
    hx, hy = NECK[0] + p.head[0], NECK[1] + p.head[1]
    pts = spline([(41.0, -4.8), (37.0, -1.9), (29.0, -2.1), (18.0, -3.2), (5.0, -4.0), (-6.0, -5.2), (-14.6, -8.8 + p.head[1] * 0.05), (-18.6 + p.head[0] * 0.2, -16.0 + p.head[1] * 0.2),
                  (-17.6 + p.head[0] * 0.55, -24.0 + p.head[1] * 0.6), (hx, hy)])
    w = ramped((1.2, 2.6, 4.4, 6.6, 8.4, 10.8, 12.6, 11.0, 8.2, 7.0), len(pts))
    along = [0.0]
    for k in range(1, len(pts)):
        along.append(along[-1] + math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]))
    total = along[-1]

    def near(x, y, ks):
        best = None
        for k in ks:
            (ax, ay), (bx, by) = pts[k], pts[k + 1]
            ex, ey = bx - ax, by - ay
            n2 = ex * ex + ey * ey or 1e-6
            t = max(0.0, min(1.0, ((x - ax) * ex + (y - ay) * ey) / n2))
            qx, qy = x - ax - ex * t, y - ay - ey * t
            half = (w[k] + (w[k + 1] - w[k]) * t) / 2
            d = math.hypot(qx, qy) / half
            if best is None or d < best[0]:
                n = math.sqrt(n2)
                best = (d, k, along[k] + n * t, (qx * ey - qy * ex) / n / half, qx / half, qy / half)
        return best
    cells = {}
    for y in range(-44, 0):
        for x in range(-36, 48):
            c = near(x + 0.5, y + 0.5, range(len(pts) - 1))
            if c[0] <= 1.0:
                cells[(x, y)] = c
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, -1)):
            if (x + dx, y + dy) not in cells:
                cv.dot(x + dx, y + dy, "a")
    for (x, y), (d, _, s, under, qx, qy) in cells.items():
        nz = math.sqrt(max(0.0, 1.0 - min(1.0, d) ** 2))
        lit = qx * LIGHT[0] + qy * LIGHT[1] + nz * LIGHT[2]
        c = "bbcdefg"[max(0, min(6, int((lit + 0.42) / 1.42 * 6.6)))]
        chest = s > total - 40 and under > 0.16
        if chest:                                                # bands up its chest
            band = int(s * 0.95) % 4
            c = "c" if band == 0 else ("f" if under > 0.74 else "e" if under > 0.44 else "d")
        elif under < -0.2 and (int(s) * 7 + int(under * 9) * 5) % 11 == 0:
            c = KIT_STEP(c, -1)
        if y >= -1 and x > -15:                                  # where it rests
            c = p.fire("w" if x > 30 or (x + 40) % 6 in (0, 1, 2) else "x" if (x + 40) % 6 != 4 else "y")
        cv.dot(x, y, c)
    for k in range(13):                                        # its lights, small behind, larger up its neck
        s0 = 9.0 + k * 6.0
        if s0 > total - 6:
            break
        q = min(cells, key=lambda c: abs(cells[c][2] - s0) + 5 * abs(cells[c][3] + 0.12))
        on = 3 if p.pulse is None else (p.pulse + k) % 6
        cv.dot(q[0], q[1], p.fire("z" if on == 0 else "y" if on in (1, 5) else "x"))
        if k > 5:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (q[0] + dx, q[1] + dy) in cells:
                    cv.dot(q[0] + dx, q[1] + dy, p.fire("x" if on in (0, 1, 5) else "w"))
    return hx, hy


def KIT_STEP(c, d):
    i = "abcdefgh".index(c) + d
    return "abcdefgh"[max(0, min(7, i))]


HEAD = check((                                                 # bowed a little, smooth, a crystal in its brow
    "......aaaaaa....",
    "....aagggfeeaa..",
    "...aggggfqfeeda.",
    "..agggffqsrfeeda",
    ".aggggffrtrfeeda",
    "aghggggffrqfeeda",
    "aghhggfffffeeeda",
    "agghggfffffeedda",
    "afgggfffffeeedda",
    "accbbbffeeeeddca",
    ".aeeeebbeeedddca",
    "..aadeeeedddcca.",
    "....aaadddccaa..",
    ".......aaaaa....",
))
HEAD_AT = (11, 8)
LAMP_ = check((
    ".wxw.",
    "wyzyw",
    "xzzzx",
    "wyzyw",
    ".wxw.",
))


def feeler(cv, pts, near):
    """A whisker: one pixel wide, two where it starts, its end lit."""
    line, last = [], None
    pts = spline(pts, 8)
    for k in range(len(pts) - 1):
        for j in range(6):
            t = j / 6
            q = (math.floor(pts[k][0] + (pts[k + 1][0] - pts[k][0]) * t), math.floor(pts[k][1] + (pts[k + 1][1] - pts[k][1]) * t))
            if q != last:
                line.append(q)
                last = q
                if len(line) > 2 and abs(line[-1][0] - line[-3][0]) == 1 and abs(line[-1][1] - line[-3][1]) == 1:
                    line.pop(-2)
    for k, (x, y) in enumerate(line):
        t = k / max(1, len(line) - 1)
        if t < 0.30:
            cv.dot(x + 1, y, "c" if near else "b")
        cv.dot(x, y, ("g" if t < 0.25 else "f" if t < 0.75 else "g") if near else ("e" if t < 0.6 else "d"))
    return line[-1]


def stalk(cv, p, root, reach, sway, near):
    """Up in one long curve, a lamp at its end."""
    tip = (root[0] + reach[0] + sway, root[1] + reach[1] + abs(sway) * 0.2)
    s = -1 if near else 1
    pts = spline([root, (root[0] - reach[0] * 0.10 + 0.6 * s, root[1] + reach[1] * 0.42), (root[0] + reach[0] * 0.28 + sway * 0.4, root[1] + reach[1] * 0.78), tip], 6)
    cv.tube(pts, ramped((3.8, 3.0, 2.4, 1.9), len(pts)), [KEY[c] for c in ("gfed" if near else "edc")], KEY["a"])
    x, y = math.floor(tip[0]), math.floor(tip[1])
    for j, row in enumerate(LAMP_):
        for i, ch in enumerate(row):
            if ch != ".":
                cv.dot(x - 2 + i, y - 4 + j, p.fire(ch))
    return x, y - 2


def head(cv, p, at):
    x0, y0 = round(at[0]) - HEAD_AT[0], round(at[1]) - HEAD_AT[1]
    f = p.feel
    for x, y, lean, n, w in ((16.4, 12.0, 66, 5.5, 3.0), (15.6, 8.0, 54, 7.0, 3.6), (13.6, 4.4, 38, 7.5, 3.8)):   # crystals down its nape
        crystal(cv, (x0 + x, y0 + y), lean, n, w, p.blaze)
    p.lamp2 = stalk(cv, p, (x0 + 10.6, y0 + 2.6), (4.6 + p.spread, -16.0), p.sway[1], False)
    feeler(cv, [(x0 + 5.6, y0 + 10.4), (x0 + 3.6 + f * 0.3, y0 + 14.6), (x0 + 4.6 + f * 0.7, y0 + 18.6), (x0 + 1.6 + f, y0 + 22.4), (x0 + 3.4 + f * 1.2, y0 + 25.0)], False)
    for j, row in enumerate(HEAD):
        for i, ch in enumerate(row):
            if ch != ".":
                cv.dot(x0 + i, y0 + j, p.fire(ch))
    p.lamp = stalk(cv, p, (x0 + 6.6, y0 + 2.8), (-5.0 - p.spread, -15.6), p.sway[0], True)
    for x in range(x0 + 4, x0 + 13):                           # they grow out of its brow: no line round their feet
        for y in range(y0 + 1, y0 + 7):
            if cv.px.get((x, y)) in (KEY["a"], KEY["b"]) and y > y0 + 1 and all(q in cv.px for q in ((x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1))):
                cv.dot(x, y, "g" if x < x0 + 6 else "f" if x < x0 + 9 else "e")
    feeler(cv, [(x0 + 2.4, y0 + 9.6), (x0 - 1.4 + f * 0.3, y0 + 13.4), (x0 - 0.6 + f * 0.7, y0 + 18.4), (x0 - 4.4 + f, y0 + 22.6), (x0 - 2.4 + f * 1.3, y0 + 26.0)], True)
    p.mouth = (x0, y0 + 8)


RUFFLE = ((-12.4, -15.4), (-10.0, -11.4), (-4.0, -9.4), (4.0, -8.2), (12.0, -7.4), (20.0, -6.4), (27.0, -5.4))


def ruffle(cv, p):
    """The mantle, where the shell rests on it: a frill in waves, dark in its folds, lit at its edge."""
    pts = spline(RUFFLE, 10)
    along = 0.0
    for k in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        d = math.hypot(bx - ax, by - ay)
        n = max(1, int(d * 3))
        for j in range(n):
            t = j / n
            x, y, s = ax + (bx - ax) * t, ay + (by - ay) * t, along + d * t
            wave = math.sin(s * 1.05 + p.ripple)
            tall = (1.9 + 1.1 * wave) * min(1.0, (len(pts) - k) / 14.0 + 0.30, k / 9.0 + 0.25)
            nx, ny = -(by - ay) / (d or 1), (bx - ax) / (d or 1)
            for h in range(4):
                if h > tall:
                    break
                q = (math.floor(x + nx * h), math.floor(y + ny * h - 1))
                top = h + 1 > tall
                cv.dot(q[0], q[1], ("5" if wave > 0.5 else "4") if top else "3" if wave > 0 else "2")
        along += d


class Pose:
    def __init__(self, head=(0, 0), sway=(0.0, 0.0), spread=0.0, feel=0.0, up=0, blaze=0, ripple=0.0):
        self.head, self.sway, self.spread, self.feel = head, sway, spread, feel   # px off its place; each stalk's lean at its tip, px; both apart, px; the whiskers' swing
        self.up, self.blaze, self.ripple = up, blaze, ripple    # the shell's lift, px; the crystals' light, steps; the mantle's wave
        self.pulse, self.angry = None, False                   # its lights: None as its own sheet has them, or how far their wave has run

    def fire(self, c):
        """A light's letter in its mood."""
        return "WXYZ"["wxyz".index(c)] if self.angry and c in "wxyz" else {"q": "W", "r": "X", "s": "Y", "t": "Z"}.get(c, c) if self.angry else c


def frame(p):
    cv = Canvas(KIT)
    for spec in CREST:
        gem(cv, p, spec)
    stone = shell(cv, p)
    for spec in CHIPS:
        gem(cv, p, spec)
    shine_on(cv, stone)
    moss(cv, p)
    at = body(cv, p)
    for x in range(-14, 16):                                   # the dark under its rim
        ys = [y for y in range(-26, -4) if (x, y) in cv.px]
        for y in range(min(ys), -5) if ys else ():
            if (x, y) not in cv.px:
                cv.dot(x, y, "A")
    ruffle(cv, p)
    head(cv, p, at)
    return (cv,)


def frames():
    out = []
    for k in range(12):                                        # at rest: a slow breath, its lamps and whiskers adrift, each a beat behind the last
        a = math.tau * k / 12
        out.append(("Idle", Pose(head=(0, 1 if 4 <= k <= 9 else 0), sway=(round(1.3 * math.sin(a)), round(1.3 * math.sin(a - 1.3))), feel=round(1.6 * math.sin(a - 0.7)), up=1 if 2 <= k <= 7 else 0)))
    for k in range(10):                                        # it bows to a flower, the flower comes apart, the light of it runs up into the shell
        out.append(("Feed", Pose(head=((0, 1), (-1, 4), (-3, 8), (-3, 9), (-3, 9), (-2, 7), (-1, 4), (0, 1), (0, 0), (0, 0))[k], sway=((0, 0), (-1, 0), (-2, -1), (-2, -1), (-1, 0), (0, 1), (1, 1), (1, 0), (0, 0), (0, 0))[k],
                                 spread=(0, 0, 1, 2, 2, 1, 0, 0, 0, 0)[k], feel=(0, 1, 2, 2, 1, 0, -1, -1, 0, 0)[k], up=(0, 0, 0, 0, 0, 1, 1, 1, 1, 0)[k], blaze=(0, 0, 0, 0, 0, 0, 1, 1, 1, 0)[k])))
    for k in range(10):                                        # full at last: its head high, its lamps apart, every crystal ablaze
        out.append(("Blaze", Pose(head=(0, (0, -1, -2, -3, -3, -3, -3, -2, -1, 0)[k]), spread=(0, 1, 2, 3, 3, 3, 3, 2, 1, 0)[k], sway=((0, 0), (0, 0), (-1, 1), (0, 0), (1, -1), (0, 0), (-1, 1), (0, 0), (0, 0), (0, 0))[k],
                                  feel=(0, -1, -2, -2, -1, 0, -1, -2, -1, 0)[k], up=(0, 1, 1, 2, 2, 2, 2, 1, 1, 0)[k], blaze=(0, 1, 1, 2, 2, 2, 2, 1, 1, 0)[k])))
    for k in range(10):                                        # its garden torn up: it draws back, rears, and shakes with it
        out.append(("Rage", Pose(head=((1, 1), (2, 2), (3, 1), (1, -2), (-1, -4), (-1, -4), (0, -4), (-1, -5), (0, -4), (-1, -4))[k], sway=((1, 1), (2, 2), (2, 2), (-1, 0), (-2, 1), (-1, 2), (-2, 1), (-1, 2), (-2, 1), (-1, 2))[k],
                                 spread=(0, 0, 0, 2, 4, 4, 4, 4, 4, 4)[k], feel=(1, 2, 2, -1, -3, -2, -3, -2, -3, -2)[k], up=(0, 0, 0, 1, 2, 2, 3, 2, 3, 2)[k], blaze=(0, 0, 1, 1, 2, 2, 2, 2, 2, 2)[k])))
    return out


def lights(p, pulse, angry):
    """What shines on it, its lights' wave run to `pulse`, calm or angry."""
    p.pulse, p.angry = pulse, angry
    out = glow_of(frame(p))
    p.pulse, p.angry = None, False
    return out


# ---- what comes with it --------------------------------------------------------------------------------------------------------------------
SHARDS = (check(("...0...", "..050..", "..0540.", ".055430", ".054430", ".054320", ".043320", "..0320.", "..0320.", "...00..")),
          check(("..0..", ".050.", ".0540", "05430", "05430", "04320", ".0320", "..00.")), check((".0..", "050.", "0540", "0430", "0320", ".00.")))
PUFF, PUFF_FRAMES = 88, 11


def puff():
    """It goes: a great burst of its own light and stone-dark smoke, runes' gold and its lamps' stars thrown out of it (the witch's puff is this
    one's small sister: make_witch_art.py's cloud)."""
    sys.path.insert(0, os.path.join(HERE, ".."))
    import make_witch_art as witch
    hot = [GOLD[5], RAMP["bloom"][6], RAMP["bloom"][5], RAMP["bloom"][4], RAMP["bloom"][3], RAMP["bloom"][2]]
    smoke = [STONE[0], STONE[1], STONE[3], STONE[4], STONE[6]]
    out = Image.new("RGBA", (PUFF, (PUFF + 1) * PUFF_FRAMES), (0, 0, 0, 0))
    for k in range(PUFF_FRAMES):
        t = (k + 0.45) / PUFF_FRAMES
        px = witch.cloud(PUFF, 37.0, t, 41, hot, 1.55, smoke, rise=7.0, puffs=13, squash=0.82, torn=0.72)
        gold, lamp = {"Y": GOLD[3], "W": GOLD[5]}, {"Y": LAMP[1], "W": LAMP[2]}
        if k > 0:
            witch.scatter(px, PUFF, t, 17, 12, 40.0, -2.0, lambda i, u, k=k: witch.STAR[(2 if u < 0.5 else 1) if (i + k) % 2 else 0], gold)
            witch.scatter(px, PUFF, t, 23, 11, 33.0, 3.0, lambda i, u, k=k: witch.STAR[1 if (i + k) % 3 else 0], lamp)
        im = Image.new("RGBA", (PUFF, PUFF), (0, 0, 0, 0))
        for (x, y), c in px.items():
            if 0 <= x < PUFF and 0 <= y < PUFF:
                im.putpixel((x, y), tuple(c[:3]) + (255,))
        out.paste(im, (0, k * (PUFF + 1)))
    return out


def halo(size):
    """A soft light in bands, white on black, to be added (D4 rule 21): any light's own colour is given as it is drawn."""
    out, c = Image.new("RGB", (size, size)), size / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c) / c
            v = max(0.0, 1.0 - d) ** 1.7 * 9.0
            v = int(v + (0.5 if (x + y) % 2 else 0.0)) / 9.0     # flat bands, dithered where two meet
            g = int(255 * min(1.0, v))
            out.putpixel((x, y), (g, g, g))
    return out


def write_rig(rel, cells, fr):
    first, count = {}, {}
    for i, (n, _) in enumerate(fr):
        first.setdefault(n, i)
        count[n] = count.get(n, 0) + 1
    seqs = ", ".join("%s = %d, %sFrames = %d" % (n, first[n], n, count[n]) for n in first)
    row = lambda vals: ", ".join("%d" % (2 * v) for v in vals)  # noqa: E731
    bow = fr[first["Feed"] + 3][1]
    tips = []
    for x, y, lean, length, _ in CREST + CHIPS:
        a = math.radians(lean)
        tips.append((round(HUB[0] + x + math.sin(a) * length) - MIDDLE, round(HUB[1] + y - math.cos(a) * length)))
    with open(os.path.join(os.getcwd(), rel), "w", encoding="utf-8", newline="\n") as f:
        f.write("""// <auto-generated> by art/secrets/grottogarden/make_snail_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>The Magical Snail's grid sheet, its lights and its angry lights (game px, facing left), equal cells with 2 px beside and under each;
	/// the origin is the ground under its middle. LampX/LampY, Lamp2X/Lamp2Y: its near and far lamp in each frame. Heart: the middle of its shell's
	/// spiral; Crest: the middle of its crystals; Tip: each crystal's point; Mouth: where a flower hangs before it as it bows. Puff: the burst it goes
	/// in, square cells, one column.</summary>
	public static class MagicalSnailRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d;
		public const int %s;
		public const int HeartX = %d, HeartY = %d, CrestX = %d, CrestY = %d, MouthX = %d, MouthY = %d;
		public const int PuffCell = %d, PuffFrames = %d, Shards = %d, ShardCell = %d;
		public static readonly int[] LampX = { %s };
		public static readonly int[] LampY = { %s };
		public static readonly int[] Lamp2X = { %s };
		public static readonly int[] Lamp2Y = { %s };
		public static readonly int[] TipX = { %s };
		public static readonly int[] TipY = { %s };
	}
}
""" % (cells.w * 2, cells.h * 2, (cells.ox + MIDDLE) * 2, cells.oy * 2, COLUMNS, len(fr), seqs, 2 * (HUB[0] - MIDDLE), 2 * HUB[1], 2 * (HUB[0] + 4 - MIDDLE), 2 * (HUB[1] - 24),
                2 * (bow.mouth[0] - 6 - MIDDLE), 2 * bow.mouth[1], PUFF * 2, PUFF_FRAMES, len(SHARDS), 20,
                row(p.lamp[0] - MIDDLE for _, p in fr), row(p.lamp[1] for _, p in fr), row(p.lamp2[0] - MIDDLE for _, p in fr), row(p.lamp2[1] for _, p in fr),
                row(t[0] for t in tips), row(t[1] for t in tips)))
    print("wrote", rel)


MIDDLE = 3                                                     # its middle, art px right of the rig's own


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only")
    ap.add_argument("--scale", type=int, default=5)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = frames()
    count, names = {}, []
    for n, _ in fr:
        names.append("%s%d" % (n, count.setdefault(n, 0)))
        count[n] += 1
    if a.preview:
        shown = [names.index(n) for n in a.only.split(",")] if a.only else list(range(len(fr)))
        pics = []
        for i in shown:
            p = fr[i][1]
            cv = flat(frame(p))
            cv.over(lights(p, i, fr[i][0] == "Rage"))
            pics.append(cv)
        sheet_preview(pics, a.preview, a.scale, a.cols, bgs=((20, 30, 24), (150, 178, 160)))
    if a.no_export:
        return
    planes = [frame(p) for _, p in fr]
    cells = Cells([pl[0] for pl in planes], COLUMNS)
    export(cells.grid([pl[0] for pl in planes]), OUT + "MagicalSnail.png")
    export(cells.grid([lights(p, i, False) for i, (_, p) in enumerate(fr)], True), OUT + "MagicalSnail_Glow.png")
    export(cells.grid([lights(p, i, True) for i, (_, p) in enumerate(fr)], True), OUT + "MagicalSnail_Anger.png")
    write_rig(OUT + "MagicalSnailRigData.cs", cells, fr)
    bits = Image.new("RGBA", (10, 11 * len(SHARDS)), (0, 0, 0, 0))
    for k, rows in enumerate(SHARDS):
        cv = Canvas(KIT)
        cv.rows((10 - len(rows[0])) // 2, (10 - len(rows)) // 2, rows)
        bits.paste(image(cv, 10, 10, 0, 0), (0, 11 * k))
    export(bits, OUT + "MagicalSnail_Shard.png")
    export(puff(), OUT + "SnailPuff.png")
    export(halo(48), "Assets/Effects/SoftHalo.png")


if __name__ == "__main__":
    main()
