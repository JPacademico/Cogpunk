"""Source for the Dragonete Miudo, the Underworld's baby dragon, and its fire bolt (D4). Run from the repo root:

    python -P art/underworld/make_dragonete_art.py [--preview FILE] [--only Fly0,Bite1] [--scale 8] [--no-export]

v3, 0.73.0 (user: "rework/redesign the "dragonete miudo" enemy as it is bellow average quality"). v2 (2026-11-23, a red ball under two leaves, its head
hanging in the air beside it) is previous/make_dragonete_art_0-72-1.py. Still the user's baby dragon that spits fire and flies in to bite: big-headed and
short-legged like any hatchling, facing left (D4 rule 8), crimson scales, a belly plated in gold with the fire showing through it when it breathes in,
bat's wings whose skin glows like coals at its edge, horns, a frill, a tail that ends in a flame.

Hand-placed maps for the head, shaped parts for the rest (art/templates/partkit.py). The wings are a real wing: an arm, a forearm, three fingers
and the skin between them, laid out flat (WING) and turned by two angles, the outer half following the inner one a beat late. Three planes
(DepthLayers.DrawWalker grid sheets): far (far wing and legs, a step darker), middle (tail, body, neck, head), near (near wing and legs); the glow sheet
holds the eye, the fire and the hot edges.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Canvas, Cells, Kit, bend, check, cover, cropped, export, flat, glow_of, image, sheet_preview, tidy  # noqa: E402,F401
from rig import RAMP  # noqa: E402

OUT = "Content/Underworld/"
COLUMNS = 6
CR, GI, IV, EM, AM = (RAMP[k] for k in ("crimson", "gilt", "ivory", "ember", "amber"))
# letters: crimson a-f; gilt A-J; ivory i-n; coals W X (cold); x y z the fire (glow)
KEY = {}
KEY.update(zip("abcdef", CR))
KEY.update(zip("ABCDEFGHIJ", GI))
KEY.update(zip("ijklmn", IV))
KEY.update(W=EM[0], X=EM[1], x=EM[2], y=EM[3], z=AM[5], Z=GI[9])
KIT = Kit(KEY, [CR, GI, IV, EM, AM], glow="xyzZ")

SHUT = check((                                                 # facing left, a little towards us; the neck at its lower right
    "...........aa......",
    ".......aaaaeeaa....",
    ".....aaeeffeeddaa..",
    "...aaeeffffeedddca.",
    "..aeeefffeedddddcba",
    ".aeeeefeddaaaadcccb",
    ".aeeeeedaazzyyaccba",
    "aeaaeeddayzaayacbba",
    "aeeeeddddayaaxabbba",
    "adddddccccaaaaccbba",
    "aaaccccccccccccbbba",
    ".namaaaaacccccbbaa.",
    "..a.nabbbaaaabbba..",
    "..acccccccbbbbba...",
    "...aabbbbbbbbaa....",
    ".....aaaaaaaa......",
))
OPEN = check((                                                 # the same head, its jaws apart
    "...........aa......",
    ".......aaaaeeaa....",
    ".....aaeeffeeddaa..",
    "...aaeeffffeedddca.",
    "..aeeefffeedddddcba",
    ".aeeeefeddaaaadcccb",
    ".aeeeeedaazzyyaccba",
    "aeaaeeddayzaayacbba",
    "aeeeeddddayaaxabbba",
    "adddddccccaaaaccbba",
    "aanancaccccccccbbba",
    ".n.n.aXXacccccbbaa.",
    ".....XXxXXaccbbba..",
    "..n.XXxxxXaabbba...",
    ".anaXXXXXaabbbba...",
    ".acbaaaaabbbbaa....",
    "..accbbbbbbbaa.....",
    "...aaaaaaaaa.......",
))
NECK = (15, 11)
MOUTH = (3, 12)                                                # where the fire leaves
EAR = check((                                                  # the fin behind the jaw, its skin hot at the edge
    "aaa....",
    "adeaaa.",
    ".aXdcda",
    "..axXca",
    "aaaXWba",
    "adcXba.",
    ".aaaa..",
))
BODY = check((                                                 # upright, round, its plated belly towards us
    "....aaaaaa....",
    "..aaGHGeedaa..",
    ".aGHHGFFeddca.",
    ".aCCCCCBeeddca",
    "aGHIHGGFFeddca",
    "aHHHHGGFFeddca",
    "aCCCCCCCBeddca",
    "aHHIHGGGFFedcb",
    "aHHHHGGGFFedcb",
    "aCCCCCCCCBdccb",
    "aGHHHGGFFEdcba",
    ".aGHGGFFFEccba",
    ".aBCCCCCBBcba.",
    "..aFGGFFEbaa..",
    "...aaaaaaa....",
))
DIVE = check((                                                 # stretched out, the belly under it
    "....aaaaaaa......",
    "..aaeeeeeddaaa...",
    ".aeeeeeddddddcaa.",
    "aGeeedddddddcccba",
    "aHBeedddddddccbba",
    "aHGBGddddddcccbba",
    "aGHGBGGdddccccbba",
    ".aGHGBGGGcccccba.",
    "..aGGGBFFFBFcba..",
    "...aaFFCFFFCaa...",
    ".....aaaaaaa.....",
))
FOOT = check((                                                 # toes, two claws
    "..aaaa.",
    ".aeddca",
    "aeddccb",
    "nanabba",
))
TOES = check((                                                 # the same foot, trailing behind it
    "aaaa..",
    "adcdan",
    "abcca.",
    ".aabdn",
    "...aa.",
))
PAW = check(("aaaa", "nedc", "aacb", "naaa"))
SPADE = check((                                                # the tail's end (pointing left: `turned` sets it on the tail)
    "....aa..",
    "..aadda.",
    "aaedcba.",
    "aeddcccc",
    "aabcbba.",
    "..aabba.",
    "....aa..",
))


class Pose:
    def __init__(self, inner, outer, fold=1.0, at=(0, 0), torso="up", lean=0, head="shut", nod=(0, 0), fire=0, legs=0.0, arm=0, tail=0.0, trail=None):
        self.inner, self.outer, self.fold = inner, outer, fold   # the wing's two halves' height, degrees (90 straight up); how far it is spread
        self.at, self.torso, self.lean = at, torso, lean       # px; "up" or "dive"; degrees the body leans back (+) or on (-)
        self.head, self.nod, self.fire = head, nod, fire         # shut or open; px; the fire in it: 0 none, 1-3 climbing to its throat
        c = math.cos(math.radians(inner))                        # how steeply the wing's skin trails off its bones: under them as they rise, over as they fall
        self.trail = trail if trail is not None else 0.10 + 0.20 * c * (1 if inner > -10 else -1.6)
        self.legs, self.arm, self.tail = legs, arm, tail         # 0 hanging .. 1 streaming behind; 0 at its chest, 1 reaching, -1 swept back; the tail's swing


# where everything joins the body: (upright, diving), px from the origin
JOINTS = {"neck": ((-0.6, -16.4), (-4.0, -12.6)), "head": ((-3, -21), (-8, -14)), "arm": ((4.6, -13.4), (-1.0, -10.4)), "arm2": ((-3.4, -13.0), (-3.4, -9.6)),
          "leg": ((5.8, -6.4), (7.6, -10.0)), "leg2": ((-1.4, -4.8), (6.4, -8.6)), "tail": ((6.6, -7.0), (9.0, -12.4)),
          "wing": ((4.6, -15.6), (2.6, -15.6)), "wing2": ((0.6, -17.0), (0.0, -16.6))}
WAIST = (2.0, -8.0)


def joint(name, p):
    x, y = JOINTS[name][p.torso == "dive"]
    a = math.radians(p.lean)
    dx, dy = x - WAIST[0], y - WAIST[1]
    return WAIST[0] + dx * math.cos(a) - dy * math.sin(a) + p.at[0], WAIST[1] + dx * math.sin(a) + dy * math.cos(a) + p.at[1]


# the wing laid flat: u out along the span, v back along the body
SHOULDER, ELBOW, WRIST = (0.0, 0.0), (7.0, 2.4), (15.0, -0.8)
TIPS = ((31.0, 5.0), (27.0, 15.4), (17.5, 20.4))               # the three fingers' ends
VALLEYS = ((25.4, 9.0), (19.6, 15.2))                          # where the skin hangs in between them
ROOT = ((10.0, 14.6), (1.0, 9.6))                              # the skin's last edge, and where it meets the back


def wing(cv, p, near):
    base = joint("wing" if near else "wing2", p)
    a, b = math.radians(p.inner), math.radians(p.outer)

    def at(q):
        u, v = q[0] * p.fold, q[1] * (0.55 + 0.45 * p.fold)
        i, o = min(u, 15.0 * p.fold), max(0.0, u - 15.0 * p.fold)
        if near:
            x = 0.36 * i * math.cos(a) + 0.12 * i + 0.50 * o * math.cos(b) + 0.16 * o + v * 0.82
        else:                                                  # the far one opens the other way, behind its head
            x = -0.34 * i * math.cos(a) - 0.14 * i - 0.46 * o * math.cos(b) - 0.18 * o + v * 0.62
        return base[0] + x, base[1] - i * math.sin(a) - o * math.sin(b) + v * p.trail
    s, e, w = at(SHOULDER), at(ELBOW), at(WRIST)
    tips = [at(t) for t in TIPS]
    val, root = [at(v) for v in VALLEYS], [at(r) for r in ROOT]
    skin = [s, e, w, tips[0], val[0], tips[1], val[1], tips[2], root[0], root[1]]
    rim = [tips[0], val[0], tips[1], val[1], tips[2], root[0], root[1]]
    xs, ys = [q[0] for q in skin], [q[1] for q in skin]
    bones = [(w, t) for t in tips]

    def reach(q, p1, p2):
        ex, ey = p2[0] - p1[0], p2[1] - p1[1]
        n = ex * ex + ey * ey or 1.0
        t = max(0.0, min(1.0, ((q[0] - p1[0]) * ex + (q[1] - p1[1]) * ey) / n))
        return math.hypot(q[0] - p1[0] - ex * t, q[1] - p1[1] - ey * t), (q[0] - p1[0]) * ey - (q[1] - p1[1]) * ex
    cells = {}
    for y in range(math.floor(min(ys)) - 1, math.ceil(max(ys)) + 2):
        for x in range(math.floor(min(xs)) - 1, math.ceil(max(xs)) + 2):
            if cover(skin, x, y) < 0.5:
                continue
            q = (x + 0.5, y + 0.5)
            edge = min(reach(q, rim[k], rim[k + 1])[0] for k in range(len(rim) - 1))
            d, side = min((reach(q, *b_) for b_ in bones), key=lambda r: r[0])
            # the skin: lit along each finger's near side, dark on its far one, hot towards its hanging edge
            cells[(x, y)] = "x" if edge < 0.9 else "X" if edge < 2.1 else "b" if d < 1.7 and side < 0 else "W" if edge < 3.4 else "c"
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in cells:
                cv.dot(x + dx, y + dy, "a")
    for (x, y), c in cells.items():
        cv.dot(x, y, c)
    for p1, p2 in bones[::-1]:                                 # the fingers: one pixel wide, pixel-perfect
        n = max(abs(p2[0] - p1[0]), abs(p2[1] - p1[1]))
        for k in range(int(n) + 1):
            t = k / max(1.0, n)
            cv.dot(math.floor(p1[0] + (p2[0] - p1[0]) * t), math.floor(p1[1] + (p2[1] - p1[1]) * t), "f" if t < 0.3 else "e" if t < 0.8 else "d")
    cv.tube([s, e, w], [3.6, 3.0, 2.4], [KEY[c] for c in "feedc"], KEY["a"])
    wx, wy = math.floor(w[0]), math.floor(w[1])
    cv.rows(wx - 2, wy - 3, check((".n..", ".ml.", "..ka")))    # the thumb's claw


def leg(cv, p, near):
    """A stubby leg that hangs, or streams behind in a dive."""
    h = joint("leg" if near else "leg2", p)
    cols = [KEY[c] for c in ("eeddcb" if near else "dccb")]
    if p.legs < 0.5:
        f = (h[0] - 1.6 + 3.0 * p.legs, h[1] + 4.6 - 1.4 * p.legs)
        cv.tube([h, (h[0] - 0.2, h[1] + 1.8), f], [6.6, 5.6, 3.4], cols, KEY["b" if near else "a"])
        cv.rows(f[0] - 4, f[1] - 1, FOOT)
    else:
        f = (h[0] + 6.4 * p.legs, h[1] + 2.6)
        cv.tube([h, (h[0] + 2.4, h[1] + 1.0), f], [6.4, 5.0, 3.0], cols, KEY["b" if near else "a"])
        cv.rows(f[0] - 1, f[1] - 2, TOES)


def arm(cv, p, near):
    s = joint("arm" if near else "arm2", p)
    k, h = {0: ((1.6, 2.6), (-0.2, 5.0)), 1: ((-1.6, 2.6), (-5.6, 2.2)), -1: ((2.4, 1.8), (3.0, 4.4))}[p.arm]
    cv.tube([s, (s[0] + k[0], s[1] + k[1]), (s[0] + h[0], s[1] + h[1])], [4.0, 3.2, 2.6], [KEY[c] for c in ("eedc" if near else "dcb")], KEY["b" if near else "a"])
    cv.rows(s[0] + h[0] - 3, s[1] + h[1] - 1, PAW)


def tail(cv, p):
    """Out behind it in a long curve, spined, a spade at its end."""
    pts, a = [joint("tail", p)], math.radians(24 + 14 * p.tail) * (1 - 0.8 * p.legs)
    for k in range(8):
        q = pts[-1]
        pts.append((q[0] + 2.9 * math.cos(a), q[1] + 2.9 * math.sin(a)))
        a -= math.radians((18 - 13 * p.tail * math.cos(k * 0.6)) * (1 - 0.75 * p.legs))
    end, a = pts[-1], a + math.radians((18 - 13 * p.tail * math.cos(7 * 0.6)) * (1 - 0.75 * p.legs))
    cv.turned(SPADE, (7.0, 3.5), 180 - math.degrees(a), end, "a", flip=False)
    cv.tube(pts, [8.4, 7.0, 5.8, 4.8, 4.0, 3.2, 2.6, 2.2, 2.0], [KEY[c] for c in "eeddcb"], KEY["a"])
    for k, w in ((1, 7.0), (3, 4.8), (5, 3.2)):                # its spines
        (x1, y1), (x2, y2) = pts[k], pts[k + 1]
        nx, ny = (y2 - y1), -(x2 - x1)
        n = math.hypot(nx, ny) or 1.0
        spine(cv, x1 + nx / n * (w / 2 + 0.4), y1 + ny / n * (w / 2 + 0.4))


def spine(cv, x, y):
    x, y = math.floor(x), math.floor(y)
    cv.dot(x, y, "l")
    cv.dot(x + 1, y - 1, "n")
    cv.dot(x + 1, y, "k")


HOT = {1: "x", 2: "y", 3: "z"}


def body(cv, p):
    """Its body: a hand-placed map, its rows slid when it leans; the lines between its plates light up with the fire in it, from the lowest."""
    rows = BODY if p.torso == "up" else DIVE
    x0, y0 = (-5, -18) if p.torso == "up" else (-6, -17)
    if p.fire and p.torso == "up":
        lit = {1: (12, 9), 2: (12, 9, 6), 3: (12, 9, 6, 3)}[p.fire]
        rows = tuple("".join((HOT[max(1, p.fire - (k < 6))] if c in "C" else "X" if c == "B" else c) for c in r) if k in lit else r for k, r in enumerate(rows))
    for k, row in enumerate(rows):                              # a lean slides its rows by whole pixels: every plate keeps its shape
        cv.rows(x0 + p.at[0] - round((y0 + k - WAIST[1]) * math.sin(math.radians(p.lean)) * -1), y0 + p.at[1] + k, (row,))
    back = ((5, -18), (8, -15), (9, -11)) if p.torso == "up" else ((3, -17), (7, -16), (10, -14))
    for x, y in back:
        a = math.radians(p.lean)
        dx, dy = x - WAIST[0], y - WAIST[1]
        spine(cv, WAIST[0] + dx * math.cos(a) - dy * math.sin(a) + p.at[0], WAIST[1] + dx * math.sin(a) + dy * math.cos(a) + p.at[1])


def horn(cv, x, y, near):
    pts = [(0, 0), (3.2, -2.6), (7.0, -3.4), (10.0, -1.8)] if near else [(0, 0), (2.4, -3.2), (5.6, -5.0), (8.6, -4.6)]
    cv.tube([(x + a, y + b) for a, b in pts], [3.8, 3.2, 2.2, 0.9], [KEY[c] for c in "nmlk"], KEY["i"], rings=(2.2, 1))


def head(mid, far, near, p):
    j, n = joint("head", p), joint("neck", p)
    hx, hy = round(j[0]) + p.nod[0], round(j[1]) + p.nod[1]
    x0, y0 = hx - NECK[0], hy - NECK[1]
    mid.tube([n, (hx + 0.5, hy)], [9.0, 7.6], [KEY[c] for c in "eeddcb"], KEY["a"])
    ax, ay, bx, by = n[0] - 4.0, n[1] + 2.8, hx - 3.2, hy + 3.0    # the plates go on up its throat
    steps = max(2, round(ay - by))
    for k in range(steps + 1):
        x, y = math.floor(ax + (bx - ax) * k / steps + 0.5), math.floor(ay - (ay - by) * k / steps + 0.5)
        seam = k % 3 == 2
        for d, c in enumerate("CCCB" if seam else "GHGF"):
            if (x + d, y) in mid.px:
                mid.dot(x + d, y, ("z" if p.fire == 3 else "y") if seam and p.fire > 1 and d < 3 else c)
        mid.dot(x - 1, y, "a")
    horn(far, x0 + 11.5, y0 + 1.5, False)
    mid.rows(x0 + 14, y0 + 6, EAR)
    mid.rows(x0, y0, OPEN if p.head == "open" else SHUT)
    horn(near, x0 + 13.6, y0 + 2.4, True)
    return x0 + MOUTH[0], y0 + MOUTH[1]


def frame(p):
    far, mid, near = Canvas(KIT, 1), Canvas(KIT), Canvas(KIT)
    wing(far, p, False)
    leg(far, p, False)
    arm(far, p, False)
    tail(mid, p)
    body(mid, p)
    p.mouth = head(mid, far, near, p)
    leg(near, p, True)
    arm(near, p, True)
    wing(near, p, True)
    for cv in (far, mid, near):
        tidy(cv)
    return far, mid, near


BEAT = ((80, 88, 1.0), (62, 84, 1.0), (28, 62, 1.0), (-6, 36, 1.0), (-40, -30, 1.0), (-34, -58, 0.88), (14, -36, 0.88), (54, 14, 0.90))
TRAIL = (None, None, None, None, None, None, -0.30, 0.34)


def frames():
    out = []
    for k, (i, o, s) in enumerate(BEAT):                        # a beat: down in three, folded on its way up; the body rises as they fall
        lift = (1, 0, -1, -2, -2, -1, 0, 1)[k]
        out.append(("Fly", Pose(i, o, s, at=(0, lift), nod=(0, (0, 0, 1, 1, 0, 0, -1, 0)[k]), tail=math.sin(math.tau * k / 8), legs=(0, 0, 0.1, 0.2, 0.2, 0.1, 0, 0)[k], trail=TRAIL[k])))
    for k in range(4):                                         # breathing in: the head draws back, the fire climbs from its belly to its throat
        i, o, s = BEAT[(1, 2, 3, 2)[k]]
        out.append(("Inhale", Pose(i, o, s, at=(0, (0, -1, -1, 0)[k]), lean=(0, 8, 14, 14)[k], nod=((1, 0), (2, 0), (3, 1), (3, 1))[k], fire=(1, 2, 3, 3)[k], tail=(0, 0.4, 0.8, 0.6)[k])))
    for k in range(3):                                         # the spit: the head shoots out, the jaws wide, the wings brace
        i, o, s = BEAT[(4, 5, 7)[k]]
        out.append(("Spit", Pose(i, o, s, at=((1, -1), (1, 0), (0, 0))[k], lean=(-12, -8, 0)[k], head="open" if k < 2 else "shut", nod=((-4, 1), (-3, 1), (-1, 0))[k], fire=(2, 1, 0)[k],
                                arm=-1 if k < 2 else 0, tail=(-0.8, -0.4, 0)[k])))
    for k in range(3):                                         # it missed: up on its tail, wings high, claws out, a cry
        out.append(("Rear", Pose((66, 82, 86)[k], (84, 94, 90)[k], 1.0, at=(0, (0, -2, -2)[k]), lean=(6, 14, 14)[k], head="shut" if k == 0 else "open", nod=((1, 0), (2, -1), (2, -2))[k], arm=0 if k == 0 else 1,
                                legs=(0, 0.2, 0.2)[k], tail=(0.3, 0.9, 0.6)[k])))
    for k in range(4):                                         # the dive: wings half shut and swept, everything streaming behind the open jaws
        up = k in (1, 2)
        out.append(("Swoop", Pose(58 if up else 54, 32 if up else 22, 1.0, at=(0, -1 if up else 0), torso="dive", head="open", legs=1.0, arm=1, tail=0.3 if up else -0.3)))
    for k in range(3):                                         # the bite: thrown forward, shut, shaken
        i, o, s = ((70, 80, 1.0), (52, 70, 1.0), (34, 60, 1.0))[k]
        out.append(("Bite", Pose(i, o, s, at=((-1, 0), (0, 1), (0, 0))[k], lean=(-10, -18, -8)[k], head="open" if k == 0 else "shut", nod=((-2, -1), (-5, 2), (-3, 1))[k], arm=1 if k < 2 else 0,
                                legs=(0.4, 0.4, 0.2)[k], tail=(-0.5, 0.6, 0.2)[k])))
    return out


BOLT = (check((                                                # a ball of fire and its tail, flying right
    "......XX......",
    "..X..XxxXXX...",
    ".Xx.XxyyyxxX..",
    "X.xXxyyzzyyxX.",
    ".XxxyyzZZzyyxX",
    "..XxxyyzzyyxX.",
    ".X.XXxyyyxxX..",
    "..X..XXxxXX...",
    "......XXX.....",
)), check((
    "....X..XX.....",
    ".X..XXXxxXX...",
    "..XXxxxyyyxX..",
    ".XxxyyyzzyyxX.",
    "XxxxyyzZZzyyxX",
    ".XXxxyyzzyyxX.",
    "...XxxyyyyxX..",
    ".X...XxxxXX...",
    "....X..XX.....",
)))


def bolts():
    out = []
    for k, rows in enumerate((BOLT[0], BOLT[1], BOLT[0][::-1], BOLT[1][::-1])):
        cv = Canvas(KIT)
        cv.rows(0, 0, rows)
        out.append(cv)
    sheet = Image.new("RGBA", (14, 10 * len(out)), (0, 0, 0, 0))
    for k, cv in enumerate(out):
        sheet.paste(image(cv, 14, 9, 0, 0), (0, 10 * k))
    return sheet


def gores():
    p = Pose(70, 80)
    head_, wing_, tail_, leg_ = Canvas(KIT), Canvas(KIT), Canvas(KIT), Canvas(KIT)
    horn(head_, 11.5, 1.5, False)
    head_.rows(0, 0, SHUT)
    horn(head_, 13.6, 2.4, True)
    wing(wing_, p, True)
    tail(tail_, p)
    leg(leg_, p, True)
    return {"Head": head_, "Wing": wing_, "Tail": tail_, "Leg": leg_}


def write_rig(path, cells, fr):
    first, count = {}, {}
    for i, (n, _) in enumerate(fr):
        first.setdefault(n, i)
        count[n] = count.get(n, 0) + 1
    low = cells.h - 1 - cells.oy                               # the origin lies under everything: a flyer has no ground line to be cut at
    seqs = ", ".join("%s = %d, %sFrames = %d" % (n, first[n], n, count[n]) for n in first)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("""// <auto-generated> by art/underworld/make_dragonete_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Underworld.NPCs
{
	/// <summary>The Dragonete Miudo's grid sheets (game px, facing left): far, middle, near planes and the glow, equal cells with 2 px beside
	/// and under each; the origin is under the middle of its body, <c>FeetY</c> under its hanging feet. MouthX/MouthY: its mouth in each frame.</summary>
	public static class DragoneteMiudoRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d, FeetY = %d;
		public const int %s;
		public static readonly int[] MouthX = { %s };
		public static readonly int[] MouthY = { %s };
	}
}
""" % (cells.w * 2, cells.h * 2, cells.ox * 2, (cells.oy + low) * 2, COLUMNS, len(fr), low * 2, seqs, ", ".join(str(p.mouth[0] * 2) for _, p in fr), ", ".join(str((p.mouth[1] - low) * 2) for _, p in fr)))
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only")
    ap.add_argument("--scale", type=int, default=6)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = frames()
    count, names = {}, []
    for n, _ in fr:
        names.append("%s%d" % (n, count.setdefault(n, 0)))
        count[n] += 1
    if a.preview:
        pick_ = [names.index(n) for n in a.only.split(",")] if a.only else list(range(len(fr)))
        sheet_preview([flat(frame(fr[i][1])) for i in pick_], a.preview, a.scale, a.cols, bgs=((58, 30, 26), (150, 178, 208)))
    if a.no_export:
        return
    planes = [frame(p) for _, p in fr]
    cells = Cells([cv for pl in planes for cv in pl], COLUMNS)
    for k, suffix in enumerate(("_Far", "", "_Near")):
        export(cells.grid([pl[k] for pl in planes]), OUT + "NPCs/DragoneteMiudo%s.png" % suffix)
    export(cells.grid([glow_of(pl) for pl in planes], True), OUT + "NPCs/DragoneteMiudo_Glow.png")
    write_rig(OUT + "NPCs/DragoneteMiudoRigData.cs", cells, fr)
    export(bolts(), OUT + "Projectiles/DragoneteFireBolt.png")
    for name, cv in gores().items():
        export(cropped(cv), OUT + "Gores/DragoneteMiudo_Gore%s.png" % name)


if __name__ == "__main__":
    main()
