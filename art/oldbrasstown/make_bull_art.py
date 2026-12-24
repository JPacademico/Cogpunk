"""Source for the Mechanical Bull, Westworld's steam rodeo bull (D4). Run from the repo root:

    python -P art/oldbrasstown/make_bull_art.py [--preview FILE] [--only Trot0,Charge2] [--scale 8] [--no-export]

v4, 0.72.1 (user: "rework/redesign the mechanical bull enemy as it is bellow average in quality"). v3 (2026-11-05b, a grey cow in flat plates) is
previous/make_bull_art_0-72-0.py. A black iron longhorn, facing left (D4 rule 8), all of it in the shoulders: the hump is a riveted copper boiler with
a furnace door burning in its side and two stacks behind it, the barrel of the body dark steel in gilt hoops, a worn saddle over a crimson blanket (it
was built to be ridden), a branded haunch, ivory horns in gilt sockets, a ring through a copper muzzle.

Shaped masses in the body's own space (`body`: every pixel asks what is there, so the body can pitch as far as a buck without a crawling pixel),
hand-placed maps for the head, the hooves, the saddle's tack. Three planes (DepthLayers.DrawWalker grid sheets): far (far legs, the far horn, a step
darker), middle (tail, body, head), near (near legs, the near horn); the glow sheet holds the eye, the furnace and the vents.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Canvas, Cells, Kit, bend, check, cover, cropped, export, flat, glow_of, image, sheet_preview, smooth, tidy  # noqa: E402,F401
from rig import RAMP  # noqa: E402

OUT = "Content/OldBrassTown/"
ST, CO, GI, CR, HI, IV, EM = (RAMP[k] for k in ("steel", "copper", "gilt", "crimson", "hide", "ivory", "ember"))
# letters: steel 0-8; copper a-e; gilt A-J; crimson k-p; hide q-w; ivory K-P; ember X (cold), x y z (glow)
KEY = {str(i): ST[i] for i in range(9)}
KEY.update(zip("abcde", CO))
KEY.update(zip("ABCDEFGHIJ", GI))
KEY.update(zip("klmnop", CR))
KEY.update(zip("qrstuvw", HI))
KEY.update(zip("KLMNOP", IV))
KEY.update(zip("Xxyz", EM))
KEY.update(B=GI[0], D=GI[2], F=GI[4], H=GI[6], v=HI[3], u=HI[3], p=CR[4], k=CR[1])              # neighbours share a step: 32 colours a sheet at most (D4 rule 5)
KEY["1"] = ST[2]
KIT = Kit(KEY, [ST, CO, GI, CR, HI, IV, EM], glow="xyz")

PIVOT = (4.0, -12.0)                                           # what the body pitches about
TALL = 2                                                       # px the body stands above its drawing
FORE = [(-15.5, -16.0), (-14.2, -20.6), (-10.8, -24.6), (-6.0, -26.4), (-1.0, -26.0), (3.0, -23.8), (4.8, -20.0), (4.8, -12.5), (3.0, -8.8), (-3.0, -7.4), (-9.0, -7.8),
        (-13.0, -10.4), (-15.2, -13.4)]                        # the hump, the shoulder, the chest
BARREL = [(2.0, -22.0), (9.0, -20.6), (18.0, -20.4), (21.0, -18.0), (21.0, -11.0), (17.0, -8.8), (6.0, -8.0), (1.0, -8.4)]
HAUNCH = [(16.0, -20.4), (20.0, -21.4), (24.4, -20.2), (27.2, -16.8), (27.4, -12.6), (25.2, -9.4), (20.4, -8.2), (16.5, -9.8), (15.0, -14.0)]


def inside(poly, x, y):
    hit = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def dome(x, y, cx, cy, rx, ry):
    """How lit a round form is there, 0 to 1, from the top-left."""
    nx, ny = (x - cx) / rx, (y - cy) / ry
    nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
    return max(0.0, min(1.0, 0.20 - 0.46 * nx - 0.62 * ny + 0.46 * nz))


def pick(letters, v):
    return letters[max(0, min(len(letters) - 1, int(v * len(letters))))]


DOOR = (-5.6, -15.6)                                           # the furnace door on its shoulder


def skin(x, y, hot):
    """What the body is made of at a point of its own space (None: nothing)."""
    if inside(FORE, x, y):
        r = math.hypot(x - DOOR[0], y - DOOR[1])
        if r < 5.0:                                            # a round steel door, barred, the fire behind it
            if r < 3.1:
                bar = abs(abs(x - DOOR[0]) - 1.5) < 0.5
                return "0" if bar else ("z" if r < (2.2 if hot else 1.2) else "y" if r < 2.6 or hot else "x")
            lit = -((x - DOOR[0]) * 0.62 + (y - DOOR[1]) * 0.78) / r
            return ("7" if lit > 0.55 else "5" if lit > -0.1 else "3" if lit > -0.6 else "2") if r < 4.2 else "0"
        if x > 2.4:                                            # the gilt hoop where the boiler ends
            return "A" if x < 3.0 or x > 4.6 else pick("BDFHI", dome(x, y, 0, -16, 20, 12.5))
        if x + 0.30 * (y + 16) < -12.2:                        # a steel collar for the neck
            return pick("0123456", dome(x, y, -10, -16, 11, 12))
        if x + 0.30 * (y + 16) < -11.4:
            return "a"
        return pick("abbccdde", dome(x, y, -4.5, -16.0, 13.0, 11.6))
    if inside(HAUNCH, x, y):
        if x > 23.4 and y < -11.0 or x > 24.6:                 # a copper cap over the rump
            return "a" if x < 24.2 and y < -11.0 else pick("abbccdde", dome(x, y, 21, -14, 9, 9))
        return pick("0123345567", dome(x, y, 20.4, -14.4, 8.4, 8.6))
    if inside(BARREL, x, y):
        for hoop in (15.4,):
            if abs(x - hoop) < 1.0:
                return pick("BCDFHI", dome(x, y, 9, -14.6, 60, 8.0))
            if abs(x - hoop) < 1.6:
                return "0"
        return pick("00112234567", dome(x, y, 9, -14.6, 60, 7.8))
    return None


HEAD = check((                                                 # facing left, a little towards us; the neck at its right side
    "........000000....",
    "......0077665500..",
    ".....077766655440.",
    "....07776665554430",
    "...077600055544320",
    "...07600z005544320",
    "..07660yzy05544320",
    "..07666000A5AA4320",
    ".077666655AIHGA320",
    "aaaddd655AIGFEA320",
    "adeeddcb54AGEDA220",
    "adeeddccba5AAA3220",
    "a000dd00cba443220.",
    "a00dddc0cba33220..",
    "adddcccbbba0220...",
    ".aa00000aa.000....",
    "..abccbba.........",
    "...aaaaa..........",
))
NECK = (15, 7)
POLL = (12, 1)                                                 # where the horns come out of it
LOW = check((                                                  # the head down: the brow at you, the muzzle tucked in
    ".....0000000....",
    "...00777665500..",
    "..0777766655440.",
    ".07777666555443 ".replace(" ", "0"),
    ".07760000555443 ".replace(" ", "0"),
    ".0760zzy00554430",
    ".07660000A5AA430",
    ".0776665AIHGA320",
    "..077665AIGFA320",
    "..07766aAGEDA20.",
    "..0adddcbAAA320.",
    "..adeeddcb4320..",
    ".adeeddccba20...",
    ".a00ddc00cba....",
    ".a0dddcc0bba....",
    ".adddcccbba.....",
    "..aaa000aa......",
    "....abba........",
))
LOW_NECK = (13, 6)
LOW_POLL = (10, 1)
RING = (check((".IH.", "I..F", "G..E", ".FD.")), check((".IH..", "I..F.", ".G..E", "..FD.")))
EAR = check(("000...", "05540.", ".04430", "..0000"))
HOOF = check((
    ".HIGFE.",
    "0466430",
    "0455321",
    "0000000",
))
KICKED = check((                                               # a hoof thrown out behind, its sole at you
    ".000",
    "H670",
    "I660",
    "G540",
    "F430",
    "E320",
    ".000",
))
SADDLE = check((                                               # a western saddle from the side: its horn, the seat, the cantle, a fender and a stirrup
    ".qqq..........",
    "qsvsq.....qqq.",
    "qqtqq....qstrq",
    ".qtrq...qstrrq",
    ".qutsqqqstsrrq",
    "qstttsssttsrrq",
    "qrsssrrssssrq.",
    ".qqrrssrrrqqq.",
    "...qqtsrqq....",
    "....qtsrq.....",
    "....qtsrq.....",
    ".....qsq......",
    "....AHHGA.....",
    "....H...E.....",
    "....AIGFA.....",
))


class Pose:
    def __init__(self, feet, body=(0, 0), pitch=0.0, head="up", nod=(0, 0), hot=0, tail=0.0, flow=0.0, ring=0):
        self.feet = feet                                       # near front, near hind, far front, far hind: (x, y), y 0 on the ground
        self.body, self.pitch = body, pitch                    # px; degrees, nose down positive
        self.head, self.nod = head, nod                        # up, low or hang; whole px
        self.hot = hot                                         # the furnace: 0 banked, 1 roaring
        self.tail, self.flow, self.ring = tail, flow, ring     # the tail's swing and how far it streams behind, -1..1 and 0..1


SMALL = 8.5                                                    # up to this pitch the body is slid column by column, whole px: nothing on it crawls (D4 rule 17)


def slide(x, pose):
    """How far down a column of the body goes for a small pitch."""
    return round(-(math.floor(x) + 0.5 - PIVOT[0]) * math.sin(math.radians(pose.pitch)))


def tilt(p, pose):
    """A point of the body after its pitch and its move."""
    if abs(pose.pitch) <= SMALL:
        return p[0] + pose.body[0], p[1] + slide(p[0], pose) + pose.body[1] - TALL
    a = math.radians(-pose.pitch)
    x, y = p[0] - PIVOT[0], p[1] - PIVOT[1]
    return x * math.cos(a) - y * math.sin(a) + PIVOT[0] + pose.body[0], x * math.sin(a) + y * math.cos(a) + PIVOT[1] + pose.body[1] - TALL


def mass(cv, pose, n=4):
    """The body's masses: the commonest answer of each pixel's samples, and the outline round them."""
    a = math.radians(pose.pitch)
    ca, sa = math.cos(a), math.sin(a)
    small = abs(pose.pitch) <= SMALL
    cells = {}
    for y in range(-40, 0):
        for x in range(-24, 34):
            seen = {}
            down = slide(x - pose.body[0], pose) if small else 0
            for j in range(n):
                for i in range(n):
                    if small:
                        c = skin(x + (i + 0.5) / n - pose.body[0], y + (j + 0.5) / n - pose.body[1] + TALL - down, pose.hot)
                        seen[c] = seen.get(c, 0) + 1
                        continue
                    wx, wy = x + (i + 0.5) / n - pose.body[0] - PIVOT[0], y + (j + 0.5) / n - pose.body[1] - PIVOT[1] + TALL
                    c = skin(wx * ca - wy * sa + PIVOT[0], wx * sa + wy * ca + PIVOT[1], pose.hot)
                    seen[c] = seen.get(c, 0) + 1
            if seen.get(None, 0) * 2 <= n * n:
                seen.pop(None, None)
                cells[(x, y)] = max(seen, key=seen.get)
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in cells:
                cv.dot(x + dx, y + dy, "a" if cells[(x, y)] in "abcde" else "0")
    for (x, y), c in cells.items():
        cv.dot(x, y, c)


def stack(cv, pose, x, y, tall, lean):
    """A smokestack: a steel pipe with a gilt lip, soot at its mouth."""
    foot, top = tilt((x, y), pose), tilt((x + lean, y - tall), pose)
    cv.tube([foot, (top[0], top[1] + 1.4)], [3.6, 3.2], [KEY[c] for c in "75421"], KEY["0"])
    lx, ly = round(top[0]), round(top[1])
    for q in [q for q in cv.px if q[1] < ly and abs(q[0] - lx) < 6]:      # nothing of the pipe over its lip
        cv.erase(*q)
    cv.rows(lx - 3, ly - 1, check((".AAAA.", "A0000A", "AJHGDA", ".AAAA.")))


def tack(cv, pose):
    """The saddle: a crimson blanket with a gilt fringe, a worn seat, its horn."""
    def at(x, y, c):
        px, py = tilt((x, y), pose)
        cv.dot(round(px), round(py), c)
    x0, x1 = 5, 18
    for x in range(x0, x1):                                    # the blanket over the barrel
        top = -21.6 + (0.15 * (x - 5) if x < 9 else 0.6)
        for y in range(10):
            edge = x in (x0, x1 - 1)
            c = "l" if edge else "p" if y == 0 else "o" if y < 3 else "n" if y < 6 else "m"
            if y in (2, 7) and not edge:                       # two gilt stripes, a row of diamonds between them
                c = ("I" if x < 11 else "G") if y == 2 else ("G" if x < 11 else "E")
            if y in (4, 5) and not edge and (x + y) % 4 == 0:
                c = "J" if x < 11 else "H"
            at(x, top + y, "k" if y == 9 else c)
        if x % 2 == 0 and x0 < x < x1 - 1:                     # the fringe
            at(x, top + 10, "G")
            at(x, top + 11, "C")
    px, py = tilt((11.4, -21.0), pose)
    if abs(pose.pitch) <= SMALL:
        cv.rows(round(px) - 7, round(py) - 6, SADDLE)
    else:
        cv.turned(SADDLE, (7, 6), pose.pitch, (px, py), "q")


def rivets(cv, pose):
    def dot(x, y, c):
        px, py = tilt((x, y), pose)
        q = (round(px), round(py))
        if q in cv.px:
            cv.dot(q[0], q[1], c)
    for x, y in ((-10.4, -21.4), (-7.2, -23.8), (-3.2, -24.6), (0.4, -23.4), (1.4, -19.4), (1.4, -14.6), (0.4, -10.4), (-10.6, -11.0), (-6.6, -9.0), (-2.2, -8.8)):      # round the boiler
        dot(x, y, "e" if y < -16 else "d")
        dot(x + 1, y + 1, "a")
    for y in (-19.4, -16.0, -12.8):                            # the collar's bolts
        dot(-13.6 - 0.1 * (y + 16), y, "8")
    for x in (7.0, 10.0, 13.0):                                # the belly's
        dot(x, -9.4, "4")
    for k in range(5):                                         # the haunch's edge
        a = math.radians(200 + 34 * k)
        dot(19.8 + 5.2 * math.cos(a), -14.6 + 5.2 * math.sin(a), "7")


def tail(cv, pose):
    """A chain of iron links with a tuft of red cord."""
    x, y = tilt((26.8, -17.6), pose)
    a = math.radians(74 - 64 * pose.flow + 14 * pose.tail)
    pts = [(x, y)]
    for k in range(5):
        pts.append((pts[-1][0] + 2.3 * math.cos(a), min(-5.0, pts[-1][1] + 2.3 * math.sin(a))))
        a += math.radians((10 - 26 * pose.flow) * (1 if k < 3 else -1) + 8 * pose.tail)
    cv.tube(pts, [2.6, 2.4, 2.2, 2.2, 2.0, 2.0], [KEY[c] for c in "653"], KEY["0"], rings=(2, 3))
    tx, ty = round(pts[-1][0]), round(pts[-1][1])
    cv.rows(tx - 2, ty - 1, check((".kk..", "kpnk.", "konmk", "knmk.", ".klk.", "..k..")))


def horn(cv, x, y, near, low):
    """A long horn in a gilt socket: out from the poll, forward over the brow, and up to its point."""
    if low:
        path = [(0, 0), (-4.4, -1.6), (-9.4, -1.6), (-14.0, 0.2), (-17.6, 3.0)] if near else [(0, 0), (-3.0, -4.0), (-7.4, -6.4), (-12.4, -6.6), (-16.8, -4.6)]
    else:
        path = [(0, 0), (-4.2, -2.2), (-9.4, -3.0), (-14.0, -5.0), (-16.6, -9.6)] if near else [(0, 0), (-1.0, -4.4), (-4.0, -8.0), (-6.8, -10.6), (-7.4, -15.0)]
    cv.tube([(x + a, y + b) for a, b in path], [4.2, 4.2, 3.6, 2.6, 0.9], [KEY[c] for c in "PONML"], KEY["K"])
    cv.tube([(x + 0.6, y + 0.3), (x - 1.0, y - (0.5 if near else 1.4))], [4.6, 4.6], [KEY[c] for c in "JIGEC"], KEY["A"])


FRONT, HIND = (-7.6, -10.6), (20.6, -11.4)                     # the near shoulder and hip, before the body moves
FAR = (4.6, -0.4)
THIGH, SHIN = 5.2, 5.4


def leg(cv, hip, foot, front, near):
    out = len(foot) > 2                                        # kicking: the leg straight out, the hoof on its end
    knee, end = bend(hip, (foot[0], foot[1] - (0 if out else 3.4)), THIGH, SHIN, -1 if front else 1)
    cv.limb(hip, knee, 5.6 if near else 4.8, [KEY[c] for c in ("765421" if front else "654321")], KEY["0"])
    cv.limb(knee, end, 3.2, [KEY[c] for c in "8642"], KEY["0"])
    kx, ky = round(knee[0]), round(knee[1])
    for dx, dy, c in ((-1, -2, "A"), (0, -2, "A"), (1, -2, "A"), (-2, -1, "A"), (2, -1, "A"), (-2, 0, "A"), (2, 0, "A"), (-2, 1, "A"), (2, 1, "A"), (-1, 2, "A"), (0, 2, "A"), (1, 2, "A"),
                      (-1, -1, "J"), (0, -1, "I"), (1, -1, "G"), (-1, 0, "I"), (0, 0, "B"), (1, 0, "E"), (-1, 1, "G"), (0, 1, "E"), (1, 1, "D")):
        cv.dot(kx + dx, ky + dy, c)
    if out:
        cv.rows(end[0], end[1] - 3, KICKED)
    else:
        cv.rows(foot[0] - 3, foot[1] - 4, HOOF)


def set_head(pose):
    """Where the head's map goes: (rows, x, y, neck x, neck y, poll)."""
    base = tilt((-15.0, -17.6), pose)
    low = pose.head == "low"
    x, y = round(base[0]) - 4 + pose.nod[0], round(base[1]) + {"up": -1, "low": 3, "hang": 4}[pose.head] + pose.nod[1]
    rows, neck, poll = (LOW, LOW_NECK, LOW_POLL) if low else (HEAD, NECK, POLL)
    return rows, x - neck[0], y - neck[1], x, y, poll


def neck(cv, pose):
    """Plates of dark steel from the collar to the back of the skull; the boiler hangs over them."""
    _, _, _, x, y, _ = set_head(pose)
    a, b = tilt((-9.0, -16.4), pose), tilt((-15.0, -16.8), pose)
    cv.tube([a, b, (x - 1.0, y + 0.6)], [13.6, 12.6, 9.6], [KEY[c] for c in "65433211"], KEY["0"], rings=(3, 2))
    cv.tube([(a[0], a[1] - 5.6), (b[0], b[1] - 5.0), (x + 0.5, y - 3.6)], [2.4, 2.4, 2.2], [KEY[c] for c in "edb"], KEY["a"])      # the steam pipe along its crest


def head(mid, far, near, pose):
    rows, x0, y0, _, _, poll = set_head(pose)
    low = pose.head == "low"
    horn(far, x0 + poll[0] - 3, y0 + poll[1], False, low)
    mid.rows(x0, y0, rows)
    mid.rows(x0 + poll[0], y0 + poll[1] + 2, EAR)
    mid.rows(x0 - (0 if low else 1), y0 + (15 if low else 13), RING[pose.ring])
    horn(near, x0 + poll[0], y0 + poll[1] + 1, True, low)


def frame(p):
    far, mid, near = Canvas(KIT, 1), Canvas(KIT), Canvas(KIT)
    nf, nh, ff, fh = p.feet
    f, h = tilt(FRONT, p), tilt(HIND, p)
    ff_, fh_ = tilt((FRONT[0] + FAR[0], FRONT[1] + FAR[1]), p), tilt((HIND[0] + FAR[0], HIND[1] + FAR[1]), p)
    leg(far, ff_, ff, True, False)
    leg(far, fh_, fh, False, False)
    tail(mid, p)
    neck(mid, p)
    stack(mid, p, 2.0, -22.6, 9.0, 2.4)
    stack(mid, p, -2.4, -24.6, 8.0, 1.8)
    mass(mid, p)
    rivets(mid, p)
    tack(mid, p)
    head(mid, far, near, p)
    leg(near, h, nh, False, True)
    leg(near, f, nf, True, True)
    for cv in (far, mid, near):
        tidy(cv)
    return far, mid, near


STAND = ((-8, 0), (20, 0), (-3, 0), (25, 0))
STEP = 6.0                                                     # half a trot's stride, art px


def step(phase, x0, reach=STEP, lift=2.6, stance=0.55):
    """A hoof's place at `phase` of a stride: back along the ground while it stands, forward through the air after."""
    phase %= 1.0
    if phase < stance:
        return x0 - reach + 2 * reach * phase / stance, 0
    t = (phase - stance) / (1 - stance)
    return x0 + reach - 2 * reach * smooth(t), -lift * math.sin(math.pi * t)


def whole(feet):
    return tuple((round(x), round(y)) for x, y in feet)


def held(point, pitch, dx=0, dy=0):
    """The body's move that leaves a point of it where it was, whatever its pitch (rearing on its hind legs, bucking on its fore legs)."""
    q = tilt(point, Pose(STAND, pitch=pitch))
    return point[0] - q[0] + dx, point[1] - TALL - q[1] + dy


def frames():
    out = []
    for k in range(4):                                         # it breathes, the fire with it, the ring swings
        out.append(("Idle", Pose(STAND, body=(0, (0, 0, 1, 1)[k]), nod=(0, (0, 0, 0, 1)[k]), tail=(0, 0.6, 0, -0.6)[k], ring=k // 2)))
    for k in range(8):                                         # a heavy trot: diagonal pairs, the head nodding against the body
        t = k / 8.0
        feet = whole((step(t, -8), step(t + 0.5, 20), step(t + 0.5, -3), step(t, 25)))
        out.append(("Trot", Pose(feet, body=(0, (0, 1, 0, 0)[k % 4]), nod=(0, (0, 0, 1, 0)[k % 4]), tail=math.sin(math.tau * t), ring=k // 2 % 2)))
    for k in range(6):                                         # the warning: the head goes down, then a fore hoof rakes the ground
        rake = (0, 0, -3, -1, 2, 4)[k]
        lift = (0, 0, -3, -4, 0, 0)[k]
        out.append(("Paw", Pose(((-9 + rake, lift), (21, 0), (-4, 0), (26, 0)), body=((0, 1, 2, 2, 1, 1)[k], (0, 1, 1, 1, 1, 1)[k]), pitch=(1, 4, 6, 6, 5, 5)[k],
                                head="up" if k == 0 else "low", nod=((0, 3), (0, 0), (0, 1), (0, 1), (0, 0), (0, 0))[k], hot=1 if k else 0,
                                tail=(0, 0.5, 1, 0.5, -0.5, -1)[k], flow=0.35 if k else 0, ring=k % 2)))
    charge = (                                                 # a gallop: gathered under it, off the hind legs, stretched out, onto the fore legs, over them, gathering
        (((-3, 0), (12, 0), (2, -1), (17, -1)), (0, 1), 1),
        (((-9, -4), (17, 0), (-4, -5), (22, 0)), (0, -1), -3),
        (((-17, -4), (27, -1), (-12, -5), (31, -3)), (-1, -2), -1),
        (((-16, 0), (27, -5), (-11, -1), (31, -6)), (-1, -1), 3),
        (((-10, 0), (22, -6), (-5, 0), (27, -6)), (0, 0), 5),
        (((-4, 0), (14, -3), (1, 0), (19, -4)), (0, 1), 3),
    )
    for k, (feet, move, pitch) in enumerate(charge):
        out.append(("Charge", Pose(feet, body=move, pitch=pitch, head="low", nod=(0, (0, 0, -1, -1, 0, 0)[k]), hot=1, tail=(0, 1, 0.5, 0, -1, -0.5)[k], flow=1.0, ring=k % 2)))
    for k in range(2):                                         # all four legs braced against the run
        out.append(("Skid", Pose(((-15, 0), (12, 0), (-10, 0), (17, 0)), body=(3, 2), pitch=-7, head="up", nod=(1, k), hot=1, tail=1 if k else 0.4, flow=0.2, ring=k)))
    for k, (pitch, fore, dy) in enumerate(((-15, ((-13, -8), (-8, -7)), 0), (-34, ((-14, -21), (-6, -18)), 0), (-20, ((-15, -11), (-9, -9)), 1))):      # up on its hind legs, wheeling round
        move = held(HIND, pitch, 0, 1 + dy)
        out.append(("Rear", Pose((fore[0], (20, 0), fore[1], (25, 0)), body=move, pitch=pitch, head="up", nod=((0, 0), (1, 1), (0, 1))[k], hot=1, tail=(0.4, -0.5, 0)[k], flow=0.1, ring=k % 2)))
    kick = (                                                   # the buck: the rump drops, then both hind legs go out behind it
        ((20, 0), (25, 0), -6, "up", 2), ((19, 0), (24, 0), -9, "up", 3), ((31, -12, "k"), (34, -10, "k"), 11, "low", 0),
        ((38, -21, "k"), (41, -18, "k"), 19, "low", -1), ((35, -17, "k"), (38, -14, "k"), 13, "low", 0), ((23, 0), (28, 0), 3, "low", 1),
    )
    for k, (nh, fh, pitch, face, dy) in enumerate(kick):
        move = held(FRONT, pitch, 0, dy if k < 2 else 1)
        out.append(("Kick", Pose(((-8, 0), nh, (-3, 0), fh), body=move, pitch=pitch, head=face, nod=(0, (0, 1, -2, -4, -3, 0)[k]), hot=1 if 1 <= k < 5 else 0, tail=(0, 0.6, -1, -1, 0, 0.5)[k],
                                 flow=(0.25, 0.4, 0.8, 1.1, 0.8, 0.2)[k], ring=k % 2)))
    for k in range(4):                                         # blown out, or stunned: the head hangs and sways
        out.append(("Winded", Pose(((-10, 0), (20, 0), (-3, 0), (26, 0)), body=(0, (2, 2, 3, 3)[k]), pitch=3, head="hang", nod=((0, 1, 0, -1)[k], (1, 1, 2, 2)[k]), hot=0,
                                   tail=(0, 0.3, 0, -0.3)[k], ring=k // 2)))
    out.append(("Air", Pose(((-13, -5), (22, -2), (-8, -5), (27, -3)), body=(0, -2), pitch=-5, head="up", nod=(0, 0), tail=0.5, flow=0.6)))
    return out


COLUMNS = 6
MIDDLE = 5                                                     # art px from the drawing's origin to the middle of the body: the hitbox's bottom centre
CHARGE_CYCLE, TROT_CYCLE = 132, 44                             # game px it covers in one turn of each


def nostril(p):
    rows, x0, y0, _, _, _ = set_head(p)
    return x0 + (1 if p.head == "low" else 0), y0 + (14 if p.head == "low" else 12)


def write_rig(rel, cells, fr):
    names = [n for n, _ in fr]
    seq = ", ".join("%s = %d, %sFrames = %d" % (n, names.index(n), n, names.count(n)) for n in dict.fromkeys(names))
    row = lambda name, vals: "\t\tpublic static readonly int[] %s = { %s };\n" % (name, ", ".join("%d" % (2 * round(v)) for v in vals))  # noqa: E731
    stacks, snouts = [tilt((2.2, -33.0), p) for _, p in fr], [nostril(p) for _, p in fr]
    with open(os.path.join(os.getcwd(), rel), "w", encoding="utf-8", newline="\n") as f:
        f.write("""// <auto-generated> by art/oldbrasstown/make_bull_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.OldBrassTown.NPCs
{
	/// <summary>The Mechanical Bull's grid sheets (game px, facing left): far, middle, near and glow, equal cells with 2 px beside and under
	/// each; the origin is the ground point under the middle of its body. TrotCycle, ChargeCycle: px covered in one turn of each (its planted
	/// hooves don't slide). StackX/StackY, SnoutX/SnoutY: the smokestacks' mouths and the nostrils in each frame. DoorX/DoorY: the furnace.</summary>
	public static class MechanicalBullRigData
	{
""")
        f.write("\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d;\n"
                % (cells.w * 2, cells.h * 2, (cells.ox + MIDDLE) * 2, cells.oy * 2, COLUMNS, len(fr)))
        f.write("\t\tpublic const int %s;\n" % seq)
        f.write("\t\tpublic const int TrotCycle = %d, ChargeCycle = %d;\n" % (TROT_CYCLE, CHARGE_CYCLE))
        f.write("\t\tpublic const int DoorX = %d, DoorY = %d;\n" % (2 * round(DOOR[0] - MIDDLE), 2 * round(DOOR[1] - TALL)))
        for name, vals in (("StackX", [q[0] - MIDDLE for q in stacks]), ("StackY", [q[1] for q in stacks]), ("SnoutX", [q[0] - MIDDLE for q in snouts]), ("SnoutY", [q[1] for q in snouts])):
            f.write(row(name, vals))
        f.write("\t}\n}\n")
    print("wrote", rel)


def gores():
    """What is left of it: the head, a horn, the furnace door, the saddle, a leg."""
    skull, tusk, door, seat, foot = (Canvas(KIT) for _ in range(5))
    skull.rows(0, 0, HEAD)
    horn(tusk, 0, 0, True, False)
    for y in range(-22, -9):
        for x in range(-12, 2):
            r = math.hypot(x + 0.5 - DOOR[0], y + 0.5 - DOOR[1])
            if r < 5.6:
                c = skin(x + 0.5, y + 0.5, 0)
                door.dot(x, y, "0" if r > 4.9 else {"x": "X", "y": "X", "z": "x"}.get(c, c))
    seat.rows(0, 0, SADDLE)
    leg(foot, (0, 0), (1, 11), True, True)
    return {"Head": skull, "Horn": tusk, "Door": door, "Saddle": seat, "Leg": foot}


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
        sheet_preview([flat(frame(fr[i][1])) for i in pick_], a.preview, a.scale, a.cols, bgs=((70, 52, 40), (196, 172, 128)))
    if a.no_export:
        return
    planes = [frame(p) for _, p in fr]
    cells = Cells([cv for pl in planes for cv in pl], COLUMNS)
    for k, suffix in enumerate(("_Far", "", "_Near")):
        export(cells.grid([pl[k] for pl in planes]), OUT + "NPCs/MechanicalBull%s.png" % suffix)
    export(cells.grid([glow_of(pl) for pl in planes], True), OUT + "NPCs/MechanicalBull_Glow.png")
    write_rig(OUT + "NPCs/MechanicalBullRigData.cs", cells, fr)
    for name, cv in gores().items():
        export(cropped(cv), OUT + "Gores/MechanicalBull_Gore%s.png" % name)


if __name__ == "__main__":
    main()
