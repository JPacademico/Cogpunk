"""Source for the Magical Snail of the Grotto-Garden (D4), 0.73.0. Run from the repo root:

    python -P art/secrets/grottogarden/make_snail_art.py [--preview FILE] [--only Idle0,Eat2] [--scale 8] [--cols 4] [--no-export]

The user's words: "Magical Snail (with cristals on his back) ... 2x player size ... theres a example of a snail with crystals on this prompt but just
make sure to look cool". The picture gave the idea (a teal snail, its front raised, red crystals for a shell); this one is its own animal: an old spiral
shell, mossy and in flower, split open by the crystals that grew out of it, a round friendly head, big eyes on long stalks (their pupils are the
game's to move: MagicalSnail.cs), a pale ribbed belly.

Facing left, art pixels, the ground under its foot at y = 0. One sheet of cells, its glow (the crystals), the pupil, and the rig's points.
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
COLUMNS = 6
# its skin: Ghedalar teal and the Fungimancer's sea greens, dark blue in the shade, pale in the light
SKIN = [(5, 25, 28), (10, 47, 71), (6, 67, 88), (8, 100, 114), (11, 135, 137), (12, 176, 161), (96, 196, 212), (156, 230, 232)]
PALE = [RAMP["verd"][0], RAMP["verd"][1], RAMP["verd"][2], RAMP["verd"][3], RAMP["emperor"][9]]
GEM = [RAMP["crimson"][0], RAMP["carmine"][0], RAMP["crimson"][2], RAMP["crimson"][3], RAMP["carmine"][3], RAMP["carmine"][4], RAMP["bloom"][6]]
NG, FR, IV, AM, AE = (RAMP[k] for k in ("nagascale", "frog", "ivory", "amber", "aether"))
KEY = {}
KEY.update(zip("abcdefgh", SKIN))
KEY.update(zip("ABCDE", PALE))
KEY.update(zip("0123456", GEM))
KEY.update(zip("tuvwxyz", NG))
KEY.update(zip("FGHIJKLM", FR))
KEY.update(zip("ijklmn", IV))
KEY.update(o=RAMP["crimson"][1], p=RAMP["crimson"][2], q=RAMP["crimson"][4])
KEY.update(P=AM[3], Q=AM[5], R=AE[1], S=AE[2], T=AE[3])
KIT = Kit(KEY, [SKIN, PALE, GEM, NG, FR, IV, AM, AE, RAMP["crimson"]], glow="123456")

TOP = (
    ".....aaaaaaaa......",
    "...aahhhgggffaa....",
    "..ahhhhhggggfffea..",
    ".ahhhhggggggfffeea.",
    ".ahhhgggggggfffeeda",
    "aghhggggggggfffeeda",
    "aggggggggggffffeeda",
)
HEAD = {
    "smile": check(TOP + (
        "agggggggggfffffeeda",
        "afgggggggfffbffeeda",
        "abffffffffbbfzfeeda",
        ".abbbbbbbbbfffeedca",
        "..aeffffffffeeedca.",
        "...aaeffffeeeddaa..",
        ".....aaaaaaaaaa....",
    )),
    "open": check(TOP + (
        "agggggggggfffffeeda",
        "afggggggfffffffeeda",
        "abbbbbbbbbbbffeeeda",
        "aboppqqqppbbfzeedca",
        ".aboppqqpobffeedca.",
        "..abbooobbffeddaa..",
        "....aaaaaaaaaaa....",
    )),
    "chew": check(TOP + (
        "agggggggghhhgfffeda",
        "aggggggggghhhgffeda",
        "afbbbbbffgghhgffeda",
        ".affffbbbfggzffedca",
        "..aeffffffffffedca.",
        "...aaeffffeeeddaa..",
        ".....aaaaaaaaaa....",
    )),
}
NECK_AT = (12, 9)                                              # where the neck comes in; the stalks' feet; the mouth
STALK, STALK2, LIPS = (6.4, 2.4), (11.6, 2.0), (2, 10)
EYE = check((
    "..aaa..",
    ".annna.",
    "annnnna",
    "annnnna",
    "annnnma",
    ".anmma.",
    "..aaa..",
))
LID = check((
    "..aaa..",
    ".ahhga.",
    "ahhggga",
    "ahggffa",
    "aaaaaaa",
    ".afffa.",
    "..aaa..",
))
GLAD = check((
    "..aaa..",
    ".ahhga.",
    "ahaaaga",
    "aaggfaa",
    "agggffa",
    ".afffa.",
    "..aaa..",
))


class Pose:
    def __init__(self, head=(0, 0), sway=(0.0, 0.0), face="smile", eyes="open", up=0, blaze=0):
        self.head, self.sway, self.face, self.eyes = head, sway, face, eyes   # px off its place; each stalk's lean, px at its tip
        self.up, self.blaze = up, blaze                        # the shell's lift, px; the crystals' light, steps


def spline(pts, n=5):
    out = []
    p = [pts[0]] + list(pts) + [pts[-1]]
    for k in range(1, len(p) - 2):
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * p[k][i] + (p[k + 1][i] - p[k - 1][i]) * t + (2 * p[k - 1][i] - 5 * p[k][i] + 4 * p[k + 1][i] - p[k + 2][i]) * t * t
                                    + (3 * p[k][i] - p[k - 1][i] - 3 * p[k + 1][i] + p[k + 2][i]) * t ** 3) for i in (0, 1)))
    return out + [pts[-1]]


def ramped(w, n):
    """Widths along a spline of n points from a few."""
    out = []
    for k in range(n):
        t = k / (n - 1) * (len(w) - 1)
        i = min(len(w) - 2, int(t))
        out.append(w[i] + (w[i + 1] - w[i]) * (t - i))
    return out


def crystal(cv, foot, lean, length, width, blaze=0):
    """A six-sided column with a point, seen on an edge: three facets, each with its own face at the point, a bright ridge between the lit
    one and the front, flaws inside the big ones, darker where it grows out of the shell."""
    a = math.radians(lean)
    ux, uy, ex, ey = math.sin(a), -math.cos(a), math.cos(a), math.sin(a)
    half, neck, big = width / 2, length - width * (1.15 if width > 6 else 1.3), width > 6
    body = {}
    r = int(length + width) + 2
    for y in range(int(foot[1]) - r, int(foot[1]) + r):
        for x in range(int(foot[0]) - r, int(foot[0]) + r):
            votes = {}
            for j in range(4):
                for i in range(4):
                    dx, dy = x + (i + 0.5) / 4 - foot[0], y + (j + 0.5) / 4 - foot[1]
                    s, w = dx * ux + dy * uy, dx * ex + dy * ey
                    if s < -0.6 or s > length:
                        continue
                    room = half if s < neck else half * (1 - (s - neck) / (length - neck))
                    if abs(w + (0.16 * half * max(0.0, (s - neck) / (length - neck)))) > room:
                        continue
                    f = w / half
                    if s <= neck:
                        c = 4 if f < -0.36 else 3 if f < 0.32 else 2
                        if big and abs(f + 0.36) < 0.10:
                            c = 5
                        elif big and -0.24 < f < 0.24 and (abs((s - 0.40 * length) - f * 7) < 0.75 or abs((s - 0.18 * length) + f * 5) < 0.6):
                            c = 4                                # a flaw catching the light
                        elif big and f > 0.4 and abs((s - 0.30 * length) - f * 6) < 0.8:
                            c = 1
                        if s < length * 0.22:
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


# where each crystal grows (from the shell's middle), its lean, length and width: the far ones first, the great one, the small ones before it
BEHIND = ((-6.0, -8.0, -34, 13.0, 5.4), (9.0, -6.5, 44, 15.0, 6.0), (3.0, -10.0, 20, 23.0, 8.0))
GREAT = (-0.6, -8.0, -5, 28.0, 11.0)
BEFORE = ((-7.4, -7.0, -52, 7.0, 4.2), (-4.4, -8.0, -20, 13.0, 5.4), (6.6, -8.0, 30, 14.5, 6.4), (10.6, -4.4, 62, 9.5, 4.8), (2.2, -7.8, 9, 10.0, 5.0))
MIDDLE, R_SHELL = (6.0, -15.5), 11.6


def shell(cv, p):
    """An old spiral shell, seen from its side: one round body lit from above, its seam winding in to the middle, a lit lip along it."""
    cx, cy = MIDDLE[0], MIDDLE[1] - p.up
    shape = {}
    for y in range(int(cy - R_SHELL) - 2, int(cy + R_SHELL) + 3):
        for x in range(int(cx - R_SHELL) - 2, int(cx + R_SHELL) + 3):
            dx, dy = (x + 0.5 - cx) / (R_SHELL + 1.0), (y + 0.5 - cy) / R_SHELL
            d = dx * dx + dy * dy
            if d > 1:
                continue
            t = 0.50 - 0.40 * (dx * 0.62 + dy * 0.78) + 0.12 * math.sqrt(1 - d)
            grown = int((math.atan2(dy, dx) + 0.55 * d) * 5.4 + 40) % 4 == 0 and d > 0.22   # the lines it grew by, across each whorl
            shape[(x, y)] = 1 + int(max(0.0, min(0.999, t)) * 5.6) - (1 if grown else 0)
    seam, last = [], None
    for k in range(400):
        t = k / 399.0
        rr, a = (R_SHELL - 0.4) * (1 - t) ** 0.92 + 0.4, math.radians(168) + 1.62 * math.tau * t
        q = (math.floor(cx + rr * 1.06 * math.cos(a)), math.floor(cy + rr * math.sin(a)))
        if q != last:
            seam.append(q)
            last = q
    line = []
    for q in seam:                                             # one pixel wide, no L corners
        if len(line) > 1 and abs(q[0] - line[-2][0]) == 1 and abs(q[1] - line[-2][1]) == 1:
            line.pop()
        line.append(q)
    for (x, y) in shape:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in shape:
                cv.dot(x + dx, y + dy, "t")
    dark = set(line)
    for (x, y), c in shape.items():
        if (x, y) in dark:
            c = 0
        elif (x, y - 1) in dark or (x - 1, y) in dark:
            c += 1                                               # the next whorl's lip catches the light
        elif (x, y + 1) in dark or (x + 1, y) in dark:
            c -= 1
        cv.dot(x, y, "tuvwxyz"[max(0, min(6, c))])
    return cx, cy


MOSS = check((
    "....IJ........",
    ".IIJKKJI..JI..",
    "IJKLKJJKIJKKJI",
    "GIJJIIJJIHJJIG",
    ".GHI.GIH.GIHG.",
    "..G...G...HG..",
    "..........G...",
))
LEAF = check((".JK", "JKI", "GG."))
SUN = check((".Q.", "QPQ", ".Q."))                             # a daybloom and a moonglow that found room to grow
MOON = check((".T.", "TST", ".R."))


def plants(cv, cx, cy):
    cv.rows(cx - 2, cy + 3, MOSS)
    cv.rows(cx + 10, cy + 0, LEAF)
    cv.rows(cx + 1, cy + 1, SUN)
    cv.rows(cx + 7, cy + 2, MOON)
    cv.rows(cx - 12, cy + 4, check((".IJ.", "IJKJ", "GIIH", ".G.G")))


FRECKLES = ((9.0, 0.10), (16.5, 0.72), (27.5, 0.68), (34.0, 0.02), (47.5, 0.20), (57.5, 0.12), (13.0, 0.30), (20.5, 0.52), (24.0, 0.16), (31.0, 0.44), (37.5, 0.24), (44.0, 0.50), (51.0, 0.62), (55.0, 0.34), (60.5, 0.58))


def body(cv, p):
    """The snail itself, one long muscle: the tail's tip, the foot along the ground, the raised front, up to its head. Pale and ribbed
    underneath: up its chest, and along the ground as a rippled skirt. Every mark sits at its own place along the muscle and across it."""
    hx, hy = -17.0 + p.head[0], -26.0 + p.head[1]
    pts = spline([(31.0, -0.9), (25.0, -2.2), (17.0, -3.6), (6.0, -4.4), (-5.0, -5.0), (-13.0, -6.6), (-17.0 + p.head[0] * 0.2, -12.4 + p.head[1] * 0.15),
                  (-15.6 + p.head[0] * 0.55, -19.6 + p.head[1] * 0.55), (hx, hy)])
    w = ramped((1.8, 4.4, 7.2, 8.8, 10.4, 13.0, 12.4, 10.4, 9.6), len(pts))
    along = [0.0]
    for k in range(1, len(pts)):
        along.append(along[-1] + math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]))
    cells = {}
    for y in range(-34, 0):
        for x in range(-34, 36):
            best = None
            for k in range(len(pts) - 1):
                (ax, ay), (bx, by) = pts[k], pts[k + 1]
                ex, ey = bx - ax, by - ay
                n2 = ex * ex + ey * ey or 1e-6
                t = max(0.0, min(1.0, ((x + 0.5 - ax) * ex + (y + 0.5 - ay) * ey) / n2))
                qx, qy = x + 0.5 - ax - ex * t, y + 0.5 - ay - ey * t
                d = math.hypot(qx, qy)
                half = (w[k] + (w[k + 1] - w[k]) * t) / 2
                if d <= half and (best is None or d / half < best[0]):
                    n = math.sqrt(n2)
                    under = (qx * ey - qy * ex) / n / half       # 1 at its belly's edge, -1 at its back's
                    lit = -(qx * 0.62 + qy * 0.78) / half
                    best = (d / half, along[k] + n * t, under, lit, d)
            if best:
                cells[(x, y)] = best
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, -1)):
            if (x + dx, y + dy) not in cells:
                cv.dot(x + dx, y + dy, "a")
    for (x, y), (_, s, under, lit, _) in cells.items():
        c = "bcdeefg"[max(0, min(6, int((lit * 0.5 + 0.52) * 7)))]
        if lit > 0.72 and int(s) % 13 in (3, 4, 5, 6):
            c = "h"                                             # wet
        if s > 36.0 and under > 0.30:                             # its chest
            rib = int(s) % 3 == 0
            c = ("C" if under < 0.55 else "D") if not rib else ("B" if under < 0.55 else "C")
            if not rib and 0.66 < under < 0.86:
                c = "E"
        elif y >= -2 and x > -14:                               # the skirt
            k = (x + 40) % 5
            c = ("B" if k == 0 else "C" if k in (1, 4) else "D") if y == -1 else ("B" if k == 0 else "D" if k in (2, 3) else "C")
        elif y == -1:
            c = "a"
        cv.dot(x, y, c)
    for s0, f0 in FRECKLES:
        q = min(cells, key=lambda c: abs(cells[c][1] - s0) + 6 * abs(-cells[c][2] - f0))
        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            c = (q[0] + dx, q[1] + dy)
            if c in cells and cells[c][2] < 0.2:
                cv.put(c[0], c[1], KIT.shade(cv.px[c], -2))
    return hx, hy


def stalk(cv, root, tip, near):
    mid = (root[0] + (tip[0] - root[0]) * 0.45 + (1.4 if near else -1.0), root[1] + (tip[1] - root[1]) * 0.55)
    pts = spline([root, mid, tip], 4)
    cv.tube(pts, ramped((4.4, 3.0, 2.8), len(pts)), [KEY[c] for c in ("ggfed" if near else "fedc")], KEY["a"])


def head(cv, p, at):
    x0, y0 = round(at[0]) - NECK_AT[0], round(at[1]) - NECK_AT[1]
    tips = []
    for a, b in (((2.6, 10.6), (-0.6, 13.4)), ((6.4, 12.0), (5.0, 15.2))):   # the feelers under its lip
        cv.tube([(x0 + a[0], y0 + a[1]), (x0 + b[0], y0 + b[1])], [2.6, 2.0], [KEY[c] for c in "gfe"], KEY["a"])
    cv.rows(x0, y0, HEAD[p.face])
    for near, root, reach, sway in ((False, STALK2, (3.0, -13.4), p.sway[1]), (True, STALK, (-3.6, -12.0), p.sway[0])):
        r = (x0 + root[0], y0 + root[1])
        t = (r[0] + reach[0] + sway, r[1] + reach[1] + abs(sway) * 0.25)
        stalk(cv, r, t, near)
        for x in range(math.floor(r[0]) - 4, math.floor(r[0]) + 5):   # it grows out of the brow: no line round its foot
            for y in range(y0 + 1, y0 + 6):
                if cv.px.get((x, y)) == KEY["a"] and x0 + 2 < x < x0 + 16 and (y > y0 + 1 or x0 + 4 < x < x0 + 13):
                    cv.dot(x, y, "e" if x > x0 + 11 else "f" if x > x0 + 8 else "g")
        tips.append((math.floor(t[0]) - 3, math.floor(t[1]) - 5))
    rows = {"open": EYE, "shut": LID, "glad": GLAD}[p.eyes]
    for ex, ey in tips:
        cv.rows(ex, ey, rows)
    (ex2, ey2), (ex, ey) = tips
    p.eye, p.eye2, p.mouth = (ex + 3.5, ey + 3.5), (ex2 + 3.5, ey2 + 3.5), (x0 + LIPS[0], y0 + LIPS[1])


def frame(p):
    cv = Canvas(KIT)
    cx, cy = MIDDLE[0], MIDDLE[1] - p.up
    for x, y, lean, length, width in BEHIND + (GREAT,):
        crystal(cv, (cx + x, cy + y), lean, length, width, p.blaze)
    shell(cv, p)
    for x, y, lean, length, width in BEFORE:
        crystal(cv, (cx + x, cy + y), lean, length, width, p.blaze)
    gone = [KEY[c] for c in "uvwxyz"]
    for x in range(-10, 13):                                   # the edge they broke, chipped, in their light
        ys = [y for y in range(math.floor(cy) - 13, math.floor(cy) + 4) if cv.px.get((math.floor(cx) + x, y)) in gone]
        if ys:
            top = min(ys)
            cv.dot(math.floor(cx) + x, top, "t" if x % 4 else "z")
            if x % 4 and (math.floor(cx) + x, top + 1) in cv.px:
                cv.dot(math.floor(cx) + x, top + 1, "y" if x < 2 else "w")
    plants(cv, math.floor(cx), math.floor(cy))
    head(cv, p, body(cv, p))
    tidy(cv)
    return (cv,)


def frames():
    out = []
    for k in range(10):                                        # at rest: its stalks sway, its head follows a beat later (the game blinks for it)
        a = math.tau * k / 10
        out.append(("Idle", Pose(head=(0, 1 if 3 <= k <= 7 else 0), sway=(round(1.4 * math.sin(a)), round(1.4 * math.sin(a - 1.1))), up=1 if 2 <= k <= 6 else 0)))
    for k in range(6):                                         # down to the flowers, a mouthful, up again chewing
        h = ((-2, 5), (-4, 12), (-4, 13), (-2, 6), (0, 2), (0, 1))[k]
        out.append(("Eat", Pose(head=h, sway=((-1, 1), (-2, 0), (-1, 1), (1, 2), (0, 1), (1, 0))[k], face=("open", "open", "smile", "chew", "smile", "chew")[k], eyes="shut" if k in (3, 4) else "open",
                                up=(0, 0, 0, 1, 1, 0)[k])))
    for k in range(6):                                         # full at last: up it goes, its crystals ablaze
        out.append(("Joy", Pose(head=(0, (-1, -3, -4, -4, -3, -1)[k]), sway=((-1, 1), (-3, 3), (-4, 4), (-3, 3), (-2, 2), (0, 0))[k], face="open", eyes="glad", up=(0, 1, 2, 2, 1, 0)[k], blaze=(0, 1, 1, 1, 1, 0)[k])))
    return out


PUPIL = check(("aaa", "aaa", "aaa"))


def looking(cv, p, look=(-1, 0)):
    """A preview's eyes: the pupils as the game draws them."""
    if p.eyes == "open":
        for ex, ey in (p.eye, p.eye2):
            cv.rows(math.floor(ex) - 1 + look[0], math.floor(ey) - 1 + look[1], PUPIL)
            cv.dot(math.floor(ex) - 1 + look[0], math.floor(ey) - 1 + look[1], "g")
    return cv


def write_rig(rel, cells, fr):
    first, count = {}, {}
    for i, (n, _) in enumerate(fr):
        first.setdefault(n, i)
        count[n] = count.get(n, 0) + 1
    seqs = ", ".join("%s = %d, %sFrames = %d" % (n, first[n], n, count[n]) for n in first)
    row = lambda vals: ", ".join("%d" % (2 * v) for v in vals)  # noqa: E731
    eat = fr[first["Eat"] + 1][1]
    tips = []
    for x, y, lean, length, _ in BEHIND + (GREAT,) + BEFORE:
        a = math.radians(lean)
        tips.append((round(MIDDLE[0] + x + math.sin(a) * length), round(MIDDLE[1] + y - math.cos(a) * length)))
    with open(os.path.join(os.getcwd(), rel), "w", encoding="utf-8", newline="\n") as f:
        f.write("""// <auto-generated> by art/secrets/grottogarden/make_snail_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>The Magical Snail's grid sheet and its glow (game px, facing left), equal cells with 2 px beside and under each; the origin is the
	/// ground under its middle. EyeX/EyeY, Eye2X/Eye2Y: the middles of its near and far eye in each frame (the game draws the pupils), Shut:
	/// the frames without one. Heart: the middle of its crystals; Tip: each crystal's point; Mouth: its lips, down at a flower.</summary>
	public static class MagicalSnailRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d;
		public const int %s;
		public const int HeartX = %d, HeartY = %d, MouthX = %d, MouthY = %d;
		public static readonly int[] EyeX = { %s };
		public static readonly int[] EyeY = { %s };
		public static readonly int[] Eye2X = { %s };
		public static readonly int[] Eye2Y = { %s };
		public static readonly bool[] Shut = { %s };
		public static readonly int[] TipX = { %s };
		public static readonly int[] TipY = { %s };
	}
}
""" % (cells.w * 2, cells.h * 2, cells.ox * 2, cells.oy * 2, COLUMNS, len(fr), seqs, 2 * MIDDLE[0], 2 * (MIDDLE[1] - 14), 2 * eat.mouth[0], 2 * eat.mouth[1],
                row(p.eye[0] for _, p in fr), row(p.eye[1] for _, p in fr), row(p.eye2[0] for _, p in fr), row(p.eye2[1] for _, p in fr),
                ", ".join("false" if p.eyes == "open" else "true" for _, p in fr), row(t[0] for t in tips), row(t[1] for t in tips)))
    print("wrote", rel)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only")
    ap.add_argument("--scale", type=int, default=6)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = frames()
    count, names = {}, []
    for n, _ in fr:
        names.append("%s%d" % (n, count.setdefault(n, 0)))
        count[n] += 1
    if a.preview:
        pick_ = [names.index(n) for n in a.only.split(",")] if a.only else list(range(len(fr)))
        sheet_preview([looking(flat(frame(fr[i][1])), fr[i][1]) for i in pick_], a.preview, a.scale, a.cols, bgs=((26, 34, 26), (150, 178, 160)))
    if a.no_export:
        return
    planes = [frame(p) for _, p in fr]
    cells = Cells([cv for pl in planes for cv in pl], COLUMNS)
    export(cells.grid([pl[0] for pl in planes]), OUT + "MagicalSnail.png")
    export(cells.grid([glow_of(pl) for pl in planes], True), OUT + "MagicalSnail_Glow.png")
    eye = Canvas(KIT)
    eye.rows(0, 0, PUPIL)
    eye.dot(0, 0, "g")
    export(image(eye, 3, 3, 0, 0), OUT + "MagicalSnail_Pupil.png")
    lid = Canvas(KIT)
    lid.rows(0, 0, LID)
    export(image(lid, 7, 7, 0, 0), OUT + "MagicalSnail_Lid.png")
    write_rig(OUT + "MagicalSnailRigData.cs", cells, fr)


if __name__ == "__main__":
    main()
