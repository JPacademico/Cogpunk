"""The Jade Behemoth (D4), drawn anew in 0.93.0. Run from the repo root:

    python -P art/research/make_jade_behemoth_art.py [--preview FILE [--zoom N]]

User, 2026-12-29: "redesign/rework jade behemoth as the sprite animations are not matching our quality level (it seems too stiff, and two of his feet still arent touching the ground propperly i believe its a
perspective problem). Ensure cool look and keep core idea of a four legged hade powered ancient construct with kinda carved runic/abstract details."

So it is no longer a sheet of poses but a construct in the literal sense: carved stones that jade holds together, each its own picture, which the game puts together every frame (Content/Research/Summons/
JadeBehemothRig.cs): a body with a hump like a bison's, a mask with one jade lens for a face, a back of rune stones that rise as it charges, shields over its hips, a tail of floating stones, and four legs of two
stones and a flat foot each, whose feet are planted on the very ground under them, all four on one line (seen from the side there is no other). Nothing is turned by the game: whatever turns is drawn here once
for each angle.

Every piece is made of plates (a face, its lit and its dark edges, an outline) painted Z times its size and made small by the commonest colour; grooves, runes, inlays and moss are laid on it afterwards, pixel by
pixel, in the piece's own space, so that they turn with it.

Outputs (Content/Research/Summons/):
    JadeBehemoth.png        every piece, packed (the far legs two steps darker)
    JadeBehemoth_Glow.png   the same cells: what shines of them (runes, lens, joints); drawn as light (added)
    JadeBehemothBeam.png, JadeBehemothSpark.png     the beam and its flares (as they were)
    JadeBehemothRigData.cs  where each piece is, its pivot, and how the skeleton is put together (game px)

The generators before this one: previous/make_jade_behemoth_art_*.py.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for d in ("../templates", "../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from rig import RAMP  # noqa: E402

OUT_DIR = os.path.join(ROOT, "Content", "Research", "Summons")
RIG_PATH = os.path.join(OUT_DIR, "JadeBehemothRigData.cs")
CLEAR, WHITE, Z = (0, 0, 0, 0), (255, 255, 255), 8

JSTONE, BELLY, GILT, FEL, EMERALD, FROG, VERD = ([tuple(c) for c in RAMP[k]] for k in ("jadestone", "belly", "gilt", "fel", "emerald", "frog", "verd"))
STONE = JSTONE + [BELLY[3], BELLY[4]]                                             # 0 its outline .. 6 the sun on an edge
DARK = [(22, 24, 24), JSTONE[0], JSTONE[1], JSTONE[2], JSTONE[3], JSTONE[4], BELLY[3]]      # the same stone where less light comes
LIGHT3 = (-0.46, 0.62, 0.64)                                                      # from the top left, before it (y up)


# ---- the painter ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
class Piece:
    """One piece, `ang` radians round its pivot, which is at (ox, oy) of a w x h canvas (art px, y down). Everything is given in the piece's own space: u ahead, v up."""

    def __init__(self, w, h, ox, oy, ang=0.0, far=False):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.c, self.s, self.far = math.cos(ang), math.sin(ang), far
        self.im = Image.new("RGBA", (w * Z, h * Z), CLEAR)
        self.d = ImageDraw.Draw(self.im)
        self.late, self.shine = [], []

    def turned(self, u, v):
        return u * self.c - v * self.s, u * self.s + v * self.c

    def px(self, u, v):
        x, y = self.turned(u, v)
        return self.ox + x, self.oy - y

    def big(self, pts):
        return [(x * Z, y * Z) for x, y in (self.px(*p) for p in pts)]

    def tone(self, k, ramp=None):
        ramp = ramp or (DARK if self.far else STONE)
        return tuple(ramp[max(0, min(len(ramp) - 1, int(k)))]) + (255,)

    def fill(self, pts, c):
        self.d.polygon(self.big(pts), fill=c)

    def outline(self, pts, c, wide=1.0):
        q = self.big(pts)
        self.d.line(q + [q[0], q[1]], fill=c, width=int(wide * 2 * Z), joint="curve")

    def plate(self, pts, tone=3, bevel=1.25, ramp=None, edge=True):
        """A slab: its outline, its face, a light along the edges that look up and left, a shade along those that look down and right."""
        if edge:
            self.outline(pts, self.tone(0, ramp), 0.9)
        self.fill(pts, self.tone(tone, ramp))
        area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
        turn = 1 if area > 0 else -1
        for p, q in zip(pts, pts[1:] + pts[:1]):
            du, dv = q[0] - p[0], q[1] - p[1]
            n = math.hypot(du, dv)
            if n < 0.4:
                continue
            nu, nv = dv / n * turn, -du / n * turn                                    # outwards
            x, y = self.turned(nu, nv)
            lit = (x * -0.62 + y * 0.78)
            k = 2 if lit > 0.86 else 1 if lit > 0.30 else -1 if lit < -0.32 else 0
            if k == 0:
                continue
            w = bevel * (1.0 if k > 0 else 1.25)
            self.fill([p, q, (q[0] - nu * w, q[1] - nv * w), (p[0] - nu * w, p[1] - nv * w)], self.tone(tone + k, ramp))

    def bar(self, p, q, w0, w1, lo=1, hi=4, ramp=None, edge=True):
        """A pillar from p to q, round, w0 and w1 thick."""
        du, dv = q[0] - p[0], q[1] - p[1]
        n = max(0.01, math.hypot(du, dv))
        nu, nv = -dv / n, du / n
        box = [(p[0] + nu * w0 / 2, p[1] + nv * w0 / 2), (q[0] + nu * w1 / 2, q[1] + nv * w1 / 2), (q[0] - nu * w1 / 2, q[1] - nv * w1 / 2), (p[0] - nu * w0 / 2, p[1] - nv * w0 / 2)]
        if edge:
            self.outline(box, self.tone(0, ramp), 0.9)
        for k in range(12):
            t0, t1 = 1 - k / 6, 1 - (k + 1) / 6
            m = (t0 + t1) / 2
            x, y = self.turned(nu * m, nv * m)
            v = max(0.0, x * LIGHT3[0] + y * LIGHT3[1] + math.sqrt(max(0, 1 - m * m)) * LIGHT3[2])
            c = self.tone(round(lo + (hi - lo) * v), ramp)
            self.fill([(p[0] + nu * w0 / 2 * t0, p[1] + nv * w0 / 2 * t0), (q[0] + nu * w1 / 2 * t0, q[1] + nv * w1 / 2 * t0), (q[0] + nu * w1 / 2 * t1, q[1] + nv * w1 / 2 * t1), (p[0] + nu * w0 / 2 * t1, p[1] + nv * w0 / 2 * t1)], c)

    def disc(self, u, v, r, tones, ramp=None, edge=None, ry=None):
        """Rings of a disc from the outside in: (share of r, tone) ..."""
        ry = ry or r
        n = 40
        for share, k in tones:
            self.d.polygon(self.big([(u + math.cos(math.tau * i / n) * r * share, v + math.sin(math.tau * i / n) * ry * share) for i in range(n)]), fill=k + (255,) if isinstance(k, tuple) else self.tone(k, ramp))

    def groove(self, pts, deep=1, lip=None):
        """A line cut into it: dark, with light on the lip under it."""
        if lip is not None:
            self.late.append(([(u, v) for u, v in pts], self.tone(lip)[:3], (0, 1)))
        self.late.append((list(pts), self.tone(deep)[:3], (0, 0)))

    def rune(self, pts, dim=False):
        """A line that jade runs through."""
        self.late.append((list(pts), EMERALD[3] if self.far or dim else FEL[4], (0, 0)))
        self.shine.append((list(pts), FEL[4] if self.far or dim else FEL[5]))

    def dot(self, u, v, c, at=(0, 0)):
        self.late.append(([(u, v), (u, v)], tuple(c), at))

    def glow(self, u, v, c):
        self.shine.append(([(u, v), (u, v)], c))

    def done(self):
        """[picture, what shines of it], art px."""
        src, px = self.im.load(), {}
        half = 2
        for y in range(self.h):
            for x in range(self.w):
                votes = {}
                for j in range(1, Z, half):
                    for i in range(1, Z, half):
                        c = src[x * Z + i, y * Z + j]
                        votes[c] = votes.get(c, 0) + 1
                solid = {c: n for c, n in votes.items() if c[3]}
                if sum(solid.values()) >= 0.46 * (Z // half) ** 2:
                    px[(x, y)] = max(solid.items(), key=lambda q: (q[1], sum(q[0])))[0]
        out, light = Image.new("RGBA", (self.w, self.h), CLEAR), Image.new("RGBA", (self.w, self.h), CLEAR)
        for q, c in px.items():
            out.putpixel(q, c)

        def trace(pts, move=(0, 0)):
            for p, q in zip(pts, pts[1:]):
                (x0, y0), (x1, y1) = self.px(*p), self.px(*q)
                n = max(1, int(math.ceil(max(abs(x1 - x0), abs(y1 - y0)))))
                for k in range(n + 1):
                    yield int(math.floor(x0 + (x1 - x0) * k / n)) + move[0], int(math.floor(y0 + (y1 - y0) * k / n)) + move[1]
        for pts, c, move in self.late:
            for q in trace(pts, move):
                if q in px:
                    out.putpixel(q, tuple(c) + (255,))
        for pts, c in self.shine:
            for q in trace(pts):
                if q in px:
                    light.putpixel(q, tuple(c) + (255,))
        return out, light


def meander(u, v, s, turn=1, long=3):
    """A square spiral from the outside in, s art px a step (the construct's sign)."""
    return [(u - s * long * turn, v - s * long), (u - s * long * turn, v + s * long), (u + s * long * turn, v + s * long), (u + s * long * turn, v - s * (long - 1)), (u - s * (long - 2) * turn, v - s * (long - 1)),
            (u - s * (long - 2) * turn, v + s * (long - 2)), (u + s * (long - 2) * turn, v + s * (long - 2)), (u + s * (long - 2) * turn, v)]


# ---- the pieces ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
TILTS = (-8, -4, 0, 4, 8)                                                         # degrees the body can lean; +: its front up


def crystal(p, base, tip, wide, far=False):
    """Raw jade: a lit face, a dark one, the ridge between them."""
    (u0, v0), (u1, v1) = base, tip
    n = math.hypot(u1 - u0, v1 - v0)
    a, b = (u1 - u0) / n, (v1 - v0) / n
    l, r = (u0 - b * wide / 2, v0 + a * wide / 2), (u0 + b * wide / 2, v0 - a * wide / 2)
    kl, kr = (l[0] + a * n * 0.70, l[1] + b * n * 0.70), (r[0] + a * n * 0.62, r[1] + b * n * 0.62)
    ramp = EMERALD
    p.outline([l, kl, tip, kr, r], ramp[0] + (255,), 0.8)
    p.fill([l, kl, tip, kr, r], ramp[3 if not far else 2] + (255,))
    p.fill([l, kl, tip, ((u0 + tip[0]) / 2, (v0 + tip[1]) / 2), base], ramp[5 if not far else 3] + (255,))
    p.fill([kl, tip, (tip[0] * 0.55 + kr[0] * 0.45, tip[1] * 0.55 + kr[1] * 0.45)], ramp[6 if not far else 4] + (255,))
    p.shine.append(([(u0 + a * n * 0.2, v0 + b * n * 0.2), (u0 + a * n * 0.85, v0 + b * n * 0.85)], FEL[4]))


def moss(p, along, seed):
    """Moss along an upper edge: a ragged green rim that hangs over it here and there."""
    rng = random.Random(seed)
    for (u0, v0), (u1, v1) in zip(along, along[1:]):
        n = max(1, int(math.hypot(u1 - u0, v1 - v0) * 1.3))
        for k in range(n):
            t = k / n
            u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
            deep = rng.choice((0, 1, 1, 2, 2, 3))
            for j in range(deep):
                p.dot(u, v - j - 0.2, FROG[6 if j == 0 else 5 if j == 1 else 3])


def body(tilt):
    p = Piece(68, 50, 35, 29, math.radians(tilt))
    # what is under the plates: the dark of the hull, jade in its seams
    hull = [(-25, 1), (-24.5, 8), (-19, 13.5), (-9, 17), (0, 19.6), (8, 20.6), (15, 18.4), (20.4, 13), (23, 6), (22, -1), (18, -7), (10, -10.6), (1, -12), (-9, -11.4), (-18, -8.4), (-23.4, -4)]
    p.plate(hull, 1, 1.2)
    for a, b in (((-17, 6), (-8, 11.6)), ((10.6, 9), (10.4, -5)), ((-16.6, -5.6), (8.6, -8.4)), ((-2, 14.4), (10, 13.6))):
        p.rune([a, b], dim=True)
    # its belly: three keel stones
    for u0, u1, drop in ((-17, -8.6, 0.6), (-7.6, 1.4, 0), (2.4, 11.4, 0.5)):
        p.plate([(u0, -7.4), (u1, -8.0), (u1 - 0.8, -11.6 + drop), (u0 + 1.4, -11.2 + drop)], 2, 1.0)
        p.groove([(u0 + 2, -9.4), (u1 - 2, -9.7)], 0)
    # the flank: one great slab, and the sign cut into it
    flank = [(-15.4, -5.4), (-16.4, 4.6), (-9.4, 10.4), (2.6, 12.6), (9.0, 10.6), (9.0, -3.4), (2.6, -7.0), (-8.6, -7.0)]
    p.plate(flank, 3, 1.5)
    p.groove([(-12.6, -3.8), (-13.4, 3.4), (-8.4, 7.6), (1.8, 9.6), (6.4, 8.2), (6.4, -2.0), (1.8, -4.6), (-7.6, -4.6), (-12.6, -3.8)], 1, 4)
    p.rune(meander(-3.2, 2.2, 1.55, 1, 3))
    p.groove([(-11.2, -1.4), (-10.8, 2.6)], 1)
    p.groove([(4.0, -2.6), (4.4, 0.6)], 1)
    # the rump
    p.plate([(-25, 1), (-24.6, 7.8), (-19.2, 13.0), (-14.8, 12.0), (-17.6, 5.0), (-17.2, -4.8), (-20, -6.4), (-23.2, -3.6)], 3, 1.4)
    p.groove([(-22.6, 0.4), (-22.0, 6.4), (-18.4, 10.2)], 1, 4)
    p.rune([(-20.4, -2.6), (-20.6, 2.0), (-19.6, 5.4)])
    # along the back
    p.plate([(-19.6, 12.4), (-18.6, 15.0), (-10.6, 18.2), (-8.6, 16.6), (-9.6, 13.2), (-15.4, 11.4)], 4, 1.2)
    p.plate([(-9.8, 15.0), (-9.0, 18.0), (-0.8, 20.8), (1.4, 19.0), (0.2, 15.0), (-6.0, 13.8)], 4, 1.2)
    p.groove([(-16.6, 13.6), (-11.6, 15.6)], 1)
    p.groove([(-6.8, 16.0), (-1.8, 17.4)], 1)
    # the hump and the shoulder
    p.plate([(0.4, 15.6), (1.6, 19.8), (8, 21.4), (15.4, 19.0), (20.8, 13.4), (22.8, 7.4), (17.4, 8.4), (11.0, 12.4), (5.0, 14.2)], 4, 1.6)
    p.groove([(4.0, 17.4), (8.6, 18.4), (14.0, 16.2), (18.0, 12.0)], 1, 5)
    p.rune([(7.0, 15.6), (11.8, 14.4), (15.6, 11.4)])
    p.plate([(10.6, 10.6), (17.0, 7.2), (22.4, 6.2), (21.6, -1), (17.6, -6.4), (10.8, -8.2)], 2, 1.4)
    p.groove([(12.8, 7.0), (12.8, -5.0)], 1, 3)
    for v in (5.6, 2.2, -1.2, -4.4):
        p.groove([(14.2, v), (17.6, v - 0.6)], 1)
    # gold inlaid along the shoulder's foot, a verdigris band over the belly
    p.late.append(([(1.6, 14.6), (5.2, 13.2), (10.8, 11.4), (17.2, 7.6), (22.4, 6.6)], GILT[6], (0, 0)))
    p.late.append(([(1.6, 14.6), (5.2, 13.2), (10.8, 11.4), (17.2, 7.6), (22.4, 6.6)], GILT[2], (0, 1)))
    for u, v in ((2.4, 14.4), (8.0, 12.4), (14.4, 9.4), (20.4, 6.8)):
        p.dot(u, v, GILT[9])
    p.late.append(([(-15.0, -6.6), (-8.6, -7.8), (2.6, -7.8), (9.2, -4.4)], VERD[2], (0, 0)))
    p.late.append(([(-15.0, -6.6), (-8.6, -7.8), (2.6, -7.8), (9.2, -4.4)], VERD[0], (0, 1)))
    # raw jade that grew out of it, and what the years have left
    crystal(p, (-21.2, 9.6), (-26.8, 16.4), 3.6)
    crystal(p, (-18.8, 11.4), (-22.0, 20.2), 4.2)
    moss(p, ((-16.4, 16.2), (-11.6, 18.0)), 3)
    moss(p, ((3.2, 20.2), (8.0, 21.2), (12.8, 19.8)), 5)
    moss(p, ((-9.2, 10.8), (-3.4, 12.0)), 8)
    for u, v in ((-5.6, -5.6), (7.4, 4.2), (-14.2, 7.0), (18.6, 2.6)):
        p.dot(u, v, STONE[5])
    p.groove([(-0.6, 11.0), (-1.4, 8.4), (0.4, 6.6)], 0)                              # a crack
    p.groove([(17.0, 17.0), (15.4, 14.6), (16.2, 12.8)], 0)
    return p.done()


PITCHES = tuple(range(-60, 81, 10))                                               # degrees its mask can look down and up


def head(pitch):
    p = Piece(56, 56, 22, 28, math.radians(pitch))
    # the far horn, the neck
    p.bar((6.4, 8.6), (0.6, 14.0), 4.2, 3.2, 0, 2)
    p.bar((0.6, 14.0), (-1.4, 18.6), 3.0, 1.4, 0, 2)
    p.bar((-5.4, -0.4), (5.0, 0.2), 9.4, 11.0, 0, 3)
    for u in (-3.4, -0.6, 2.2):
        p.rune([(u, -4.0), (u + 0.3, 3.8)], dim=u != -0.6)
    # the jaw
    p.plate([(6.4, -7.2), (10.4, -12.2), (18.0, -12.4), (22.6, -9.4), (19.4, -6.6), (12.0, -5.6)], 2, 1.3)
    p.groove([(11.4, -9.4), (18.4, -9.8)], 0, 3)
    p.plate([(18.6, -9.2), (22.4, -5.0), (22.8, -9.4)], 5, 0.8)
    p.plate([(14.2, -9.8), (17.4, -5.4), (18.4, -9.8)], 5, 0.8)
    # the block of it
    p.plate([(2.6, -7.0), (1.4, 5.4), (5.4, 10.2), (13.6, 10.8), (19.4, 8.0), (20.4, 0), (19.0, -7.0), (12.0, -8.6), (6.0, -8.4)], 3, 1.5)
    p.groove([(4.8, -5.4), (4.0, 4.4), (6.6, 7.8)], 1, 4)
    p.rune([(7.4, 6.4), (7.0, 2.4), (9.0, 2.4)])
    p.rune([(7.4, -5.6), (7.0, -1.8), (9.0, -1.8)])
    # the lens in its ring
    p.disc(15.4, 0.2, 7.6, ((1.12, GILT[1]), (1.0, GILT[6]), (0.86, GILT[3]), (0.78, EMERALD[0]), (0.70, FEL[2]), (0.60, FEL[4]), (0.46, FEL[5]), (0.30, FEL[7])), ry=8.4)
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        p.dot(15.4 + math.cos(a) * 7.0, 0.2 + math.sin(a) * 7.8, GILT[9] if math.sin(a) > -0.2 and math.cos(a) < 0.6 else GILT[8])
    for q in ((13.4, 2.4), (17.4, 2.4), (17.4, -2.0), (13.4, -2.0)):
        p.dot(*q, EMERALD[1])
    p.late.append(([(13.2, 2.4), (17.6, 2.4), (17.6, -2.0), (13.2, -2.0), (13.2, 2.4)], EMERALD[2], (0, 0)))
    p.dot(15.4, 0.2, WHITE)
    for rr, c in ((5.0, FEL[4]), (3.9, FEL[5]), (1.0, FEL[7])):
        n = 26
        p.shine.append(([(15.4 + math.cos(math.tau * i / n) * rr, 0.2 + math.sin(math.tau * i / n) * rr * 1.1) for i in range(n + 1)], c))
    # the brow that juts over it, the near horn
    p.plate([(4.6, 9.2), (7.8, 13.6), (15.6, 14.4), (23.6, 11.6), (25.8, 7.6), (20.0, 7.6), (13.4, 9.4)], 4, 1.5)
    p.groove([(9.4, 11.4), (15.8, 12.0), (22.4, 9.6)], 1, 5)
    p.late.append(([(6.4, 9.6), (13.4, 9.8), (20.0, 8.0), (25.0, 8.0)], GILT[7], (0, 0)))
    p.bar((5.4, 10.6), (-1.0, 15.4), 5.2, 4.2, 1, 5)
    p.bar((-1.0, 15.4), (-3.8, 20.2), 4.0, 2.6, 1, 5)
    crystal(p, (-3.6, 19.8), (-3.0, 26.0), 2.8)
    p.late.append(([(-0.2, 13.0), (1.8, 16.0)], GILT[7], (0, 0)))
    p.late.append(([(-4.6, 18.2), (-1.8, 19.6)], GILT[7], (0, 0)))
    moss(p, ((9.0, 13.6), (13.0, 14.2)), 12)
    return p.done()


HEADINGS = 32                                                                     # a leg's stones: this many angles round
UPPER, LOWER = 12.0, 12.5                                                         # how long they are, joint to joint


def upper(n, far):
    p = Piece(34, 34, 17, 17, math.tau * n / HEADINGS, far)
    p.bar((-1.5, 0), (12.6, 0), 9.0, 6.8, 0 if far else 1, 3 if far else 4)
    p.plate([(-3.4, -4.6), (-3.8, 4.4), (0.4, 6.0), (7.4, 5.2), (9.6, 2.6), (9.6, -2.6), (7.4, -5.2), (0.4, -6.0)], 3, 1.3)
    p.groove([(-1.4, -3.6), (-1.6, 3.4), (1.2, 4.2)], 1, 4)
    p.rune([(1.6, 2.6), (1.6, -2.0), (5.8, -2.0), (5.8, 1.6), (3.8, 1.6), (3.8, 0.2)])
    p.late.append(([(10.4, -3.4), (10.4, 3.4)], GILT[3 if far else 6], (0, 0)))
    p.late.append(([(11.4, -3.2), (11.4, 3.2)], GILT[1 if far else 3], (0, 0)))
    return p.done()


def lower(n, far):
    p = Piece(34, 34, 17, 17, math.tau * n / HEADINGS, far)
    p.bar((0.6, 0), (12.8, 0), 6.4, 8.4, 0 if far else 1, 3 if far else 4)
    p.plate([(2.2, -3.6), (2.2, 3.6), (6.6, 4.4), (10.2, 4.4), (10.2, -4.4), (6.6, -4.4)], 3, 1.1)
    p.groove([(6.2, -4.0), (6.2, 4.0)], 0, 4)
    p.rune([(3.6, 1.6), (3.6, -1.6)])
    p.rune([(8.4, 2.4), (8.4, 0.0), (7.6, -2.4)])
    p.late.append(([(11.6, -4.0), (11.6, 4.0)], VERD[1 if far else 2], (0, 0)))
    p.late.append(([(12.4, -4.0), (12.4, 4.0)], VERD[0], (0, 0)))
    return p.done()


def knee(far):
    p = Piece(12, 12, 6, 6, 0, far)
    p.disc(0, 0, 4.4, ((1.0, EMERALD[0]), (0.80, EMERALD[2] if far else FEL[3]), (0.56, FEL[3] if far else FEL[5]), (0.26, FEL[5] if far else FEL[7])))
    for i in range(12):
        a = math.tau * i / 12
        p.shine.append(([(math.cos(a) * 2.2, math.sin(a) * 2.2), (0, 0)], FEL[3] if far else FEL[4]))
    if not far:
        p.dot(-1.2, 1.4, WHITE)
    return p.done()


FOOT_UP = 5.5                                                                     # the ankle over the sole


def foot(state, far):
    """Flat on the ground; or in the air, its toes hanging."""
    p = Piece(26, 16, 12, 9, math.radians((0, -14, -28)[state]), far)
    p.plate([(-6.4, -5.5), (-6.8, -2.4), (-4.4, 0.8), (3.0, 0.8), (6.2, -1.2), (9.8, -2.8), (10.4, -5.5)], 3, 1.3)
    p.plate([(-4.2, -0.6), (-3.4, 2.6), (3.4, 2.6), (4.2, -0.4)], 4, 1.0)
    for u in (1.4, 5.4):
        p.groove([(u + 1.2, -1.8), (u, -5.0)], 0)
    p.groove([(-5.6, -3.4), (0.2, -3.2)], 1, 4)
    for u in (-1.2, 3.4, 8.4):
        p.dot(u, -4.4, EMERALD[4] if not far else EMERALD[2])
        p.dot(u + 1, -4.4, EMERALD[5] if not far else EMERALD[3])
        p.glow(u + 1, -4.4, FEL[3])
    p.late.append(([(-3.6, 0.0), (3.8, 0.0)], GILT[2 if far else 6], (0, 0)))
    return p.done()


def shield(front):
    """Over a hip: a round stone with a whirl of jade in it."""
    r = 9.4 if front else 8.0
    p = Piece(24, 24, 12, 12)
    p.disc(0, 0, r, ((1.0, 0), (0.92, 2)))
    for k in range(14):                                                               # a rim of teeth, lit from the upper left
        a0, a1 = math.tau * k / 14, math.tau * (k + 0.86) / 14
        lit = math.cos(a0 + 0.2) * -0.62 + math.sin(a0 + 0.2) * 0.78
        p.fill([(math.cos(a0) * r * 0.94, math.sin(a0) * r * 0.94), (math.cos(a1) * r * 0.94, math.sin(a1) * r * 0.94), (math.cos(a1) * r * 0.72, math.sin(a1) * r * 0.72), (math.cos(a0) * r * 0.72, math.sin(a0) * r * 0.72)],
               p.tone(5 if lit > 0.7 else 4 if lit > 0.1 else 3 if lit > -0.5 else 2))
    p.disc(0, 0, r * 0.68, ((1.0, 0), (0.88, 3)))
    p.d.pieslice([(p.ox - r * 0.60) * Z, (p.oy - r * 0.60) * Z, (p.ox + r * 0.60) * Z, (p.oy + r * 0.60) * Z], 160, 300, fill=p.tone(4))
    p.disc(0.3, -0.3, r * 0.44, ((1.0, 3),))
    whirl = [(math.cos(0.5 + a * 0.60) * (0.9 + a * 0.44), math.sin(0.5 + a * 0.60) * (0.9 + a * 0.44)) for a in range(0, 13 if front else 11)]
    p.rune(whirl)
    p.dot(0, 0, FEL[7])
    p.glow(0, 0, FEL[7])
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        p.dot(math.cos(a) * r * 0.83, math.sin(a) * r * 0.83, GILT[8])
    return p.done()


STONES = ((8.4, 19.0, 118), (8.8, 22.0, 104), (7.6, 17.0, 92))                      # its back's: wide, tall, degrees they stand at


def monolith(k):
    """A rune stone out of its back, its foot (in the hull) dark with jade light on it."""
    wide, tall, stands = STONES[k]
    p = Piece(38, 44, 24, 34, math.radians(stands - 90))
    w = wide / 2
    p.plate([(-w, -6), (-w * 0.86, tall - 4.4), (-w * 0.30, tall), (w * 0.46, tall - 0.6), (w * 0.84, tall - 5.0), (w, -6)], 3, 1.5)
    p.fill([(w * 0.34, -5.4), (w * 0.34, tall - 3.0), (w * 0.62, tall - 4.6), (w * 0.82, -5.4)], p.tone(2))
    p.groove([(w * 0.34, -5.4), (w * 0.34, tall - 1.6)], 1)
    v = tall - 5.4
    signs = ((((-2.4, 0), (0.4, 0), (0.4, -2.6), (-1.6, -2.6), (-1.6, -1.6)), ((-2.4, -5.0), (0.4, -5.0)), ((-1.0, -5.0), (-1.0, -8.4), (0.4, -8.4))),
             (((-2.6, 0), (-2.6, -3.0), (0.4, -3.0), (0.4, -1.0), (-1.0, -1.0)), ((-2.6, -6.0), (0.4, -6.0), (0.4, -9.0), (-1.4, -9.0), (-1.4, -7.4)), ((-2.6, -12.0), (0.4, -12.0))),
             (((-2.0, 0), (0.2, 0), (0.2, -3.0), (-2.0, -3.0), (-2.0, -1.2)), ((-0.8, -3.0), (-0.8, -7.4))))[k]
    for line in signs:
        p.rune([(u, v + dv) for u, dv in line])
    p.late.append(([(-w * 0.94, 2.0), (w * 0.92, 2.0)], GILT[6], (0, 0)))
    p.late.append(([(-w * 0.94, 2.0), (w * 0.92, 2.0)], GILT[2], (0, 1)))
    if k == 1:
        p.groove([(-w * 0.8, tall * 0.62), (-w * 0.1, tall * 0.55), (0, tall * 0.44)], 0)
    moss(p, ((-w * 0.6, tall - 2.2), (w * 0.2, tall - 0.8)), 20 + k)
    p.shine.append(([(-w * 0.8, -1.0), (w * 0.8, -1.0)], FEL[4]))
    p.late.append(([(-w * 0.8, -1.0), (w * 0.8, -1.0)], EMERALD[3], (0, 0)))
    return p.done()


def bead(k):
    """The tail's: stones that float one behind the other, smaller and smaller, a line of jade through each."""
    r = (5.0, 4.2, 3.4)[k]
    p = Piece(16, 16, 8, 8)
    p.plate([(-r * 1.15, 0.2), (-r * 0.4, r * 0.86), (r * 0.7, r * 0.8), (r * 1.1, 0), (r * 0.5, -r * 0.84), (-r * 0.5, -r * 0.8)], 3, 1.1)
    p.rune([(-r * 0.6, 0.1), (r * 0.6, 0.1)])
    p.dot(-r * 0.2, r * 0.6, STONE[5])
    if k == 2:
        crystal(p, (-1.6, 0), (-7.0, 0.6), 2.4)
    return p.done()


# ---- the skeleton (art px; from the middle of the ground under it, ahead and up) --------------------------------------------------------------------------------------------------------------------
BODY = (0.0, 29.5)
NECK = (20.0, 1.5)                                                                # from the body's middle, as the next ones
LENS = (15.4, 0.2)                                                                # from the neck, in the mask's space
HIPS = ((14.0, -3.0), (19.0, -2.0), (-16.0, -3.5), (-11.0, -2.5))                     # near fore, far fore, near hind, far hind
FEET = (15.0, 27.0, -23.0, -9.0)                                                  # where they stand
BACK = ((-13.0, 13.0), (-5.0, 16.0), (3.0, 17.5))                                     # the back's stones
TAIL = (-25.0, 5.0)


# ---- the beam and its flares, as they were ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def build_behemoth_beam():
    """6 seamless frames, 12 x 11 art px -> 24 x 22 game px (Stride 24):
    A thick, continuous siege-grade Fel-jade laser column:
      - Unbroken 3-art-px (6-game-px) white-hot / pale-lime plasma spine down the center (zero beaded gaps!)
      - Traveling 12-px-period helical lime-emerald plasma surges along the inner & outer jade sheaths (2 art px/frame).
    """
    w, h = 12, 11
    frames = []
    for k in range(6):
        p = Image.new("RGBA", (w, h), CLEAR)
        shift = k * 2
        for x in range(w):
            wave_top = (x - shift) % 12
            wave_bot = (x - shift + 6) % 12
            surge_t = 1 if wave_top < 5 else (0 if wave_top < 9 else -1)
            surge_b = 1 if wave_bot < 5 else (0 if wave_bot < 9 else -1)

            if wave_top < 7:
                p.putpixel((x, 0), FEL[min(7, 3 if wave_top < 3 else 2)] + (255,))
            if wave_bot < 7:
                p.putpixel((x, 10), FEL[min(7, 3 if wave_bot < 3 else 2)] + (255,))

            p.putpixel((x, 1), FEL[min(7, 4 + max(0, surge_t))] + (255,))
            p.putpixel((x, 9), FEL[min(7, 4 + max(0, surge_b))] + (255,))

            p.putpixel((x, 2), FEL[min(7, 5 + max(0, surge_t))] + (255,))
            p.putpixel((x, 8), FEL[min(7, 5 + max(0, surge_b))] + (255,))

            p.putpixel((x, 3), FEL[min(7, 6 + (1 if wave_top in (1, 2) else 0))] + (255,))
            p.putpixel((x, 7), FEL[min(7, 6 + (1 if wave_bot in (1, 2) else 0))] + (255,))

            p.putpixel((x, 4), FEL[min(7, 7)] + (255,))
            p.putpixel((x, 6), FEL[min(7, 7)] + (255,))
            p.putpixel((x, 5), WHITE + (255,))
        frames.append(p)
    return frames


def build_behemoth_spark():
    """6 frames, 19 x 19 art px -> 38 x 38 game px (Stride 40):
      Frames 0..3: Pulsing octagonal core-aperture discharge & impact star (sits dead-center on the 15x15 core face!).
      Frames 4..5: Concentrating jade charge-up focal orbs shown at the core center during the 18-tick Brace wind-up!
    """
    size, c = 19, 9
    frames = []
    configs = (
        (3.1, 7, 4),
        (2.8, 6, 5),
        (3.3, 8, 4),
        (2.9, 6, 5),
    )
    for rad, cardinal_len, diag_len in configs:
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        px = im.load()
        for y in range(size):
            for x in range(size):
                dx, dy = abs(x - c), abs(y - c)
                d = math.hypot(dx, dy)
                col = None
                if d <= 1.2:
                    col = WHITE
                elif d <= 2.1:
                    col = FEL[7]
                elif d <= rad:
                    col = FEL[5] if d <= rad - 0.7 else FEL[3]
                if dx == 0 and dy <= cardinal_len:
                    s_col = WHITE if dy <= 1 else (FEL[7] if dy <= 3 else (FEL[5] if dy <= 5 else FEL[3]))
                    col = WHITE if col == WHITE else s_col
                elif dy == 0 and dx <= cardinal_len:
                    s_col = WHITE if dx <= 1 else (FEL[7] if dx <= 3 else (FEL[5] if dx <= 5 else FEL[3]))
                    col = WHITE if col == WHITE else s_col
                elif dx == dy and 2 <= dx <= diag_len:
                    if col is None or col == FEL[3]:
                        col = FEL[5] if dx <= 3 else FEL[3]
                if col is not None:
                    px[x, y] = col + (255,)
        frames.append(im)

    for stage in (0, 1):
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        px = im.load()
        r_core = 1.6 if stage == 0 else 2.8
        r_ring = 5.4 if stage == 0 else 4.0
        for y in range(size):
            for x in range(size):
                dx, dy = abs(x - c), abs(y - c)
                d = math.hypot(dx, dy)
                if d <= r_core:
                    col = WHITE if (stage == 1 and d <= 1.2) else (FEL[7] if d <= 1.6 else FEL[6])
                    px[x, y] = col + (255,)
                elif abs(d - r_ring) <= 0.65 and ((x + y + stage) % 2 == 0):
                    px[x, y] = FEL[5 if stage == 1 else 4] + (255,)
                elif stage == 1 and ((dx == 0 and dy <= 5) or (dy == 0 and dx <= 5)):
                    px[x, y] = FEL[6 if max(dx, dy) <= 3 else 4] + (255,)
        frames.append(im)

    return frames


# ---- put together ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def everything():
    """[(name, picture, light, pivot)], in the order the rig data names them."""
    out = []

    def add(name, made, pivot):
        out.append((name, made[0], made[1], pivot))
    for k, t in enumerate(TILTS):
        add("Body", body(t), (35, 29))
    for a in PITCHES:
        add("Head", head(a), (22, 28))
    for far in (False, True):
        for n in range(HEADINGS):
            add("UpperFar" if far else "Upper", upper(n, far), (17, 17))
        for n in range(HEADINGS):
            add("LowerFar" if far else "Lower", lower(n, far), (17, 17))
        add("KneeFar" if far else "Knee", knee(far), (6, 6))
        for s in range(3):
            add("FootFar" if far else "Foot", foot(s, far), (12, 9))
    for front in (True, False):
        add("Shield", shield(front), (12, 12))
    for k in range(3):
        add("Stone", monolith(k), (24, 34))
    for k in range(3):
        add("Bead", bead(k), (8, 8))
    return out


def trimmed(item):
    """A cell cut to what is on it, its pivot with it."""
    name, im, light, (ox, oy) = item
    x0, y0, x1, y1 = im.getbbox()
    return name, im.crop((x0, y0, x1, y1)), light.crop((x0, y0, x1, y1)), (ox - x0, oy - y0)


def packed(items, wide=256):
    """Shelves, the tallest first."""
    order = sorted(range(len(items)), key=lambda k: -items[k][1].height)
    x = y = shelf = 0
    places = [None] * len(items)
    for k in order:
        w, h = items[k][1].size
        if x + w > wide:
            x, y, shelf = 0, y + shelf + 1, 0
        places[k] = (x, y)
        x, shelf = x + w + 1, max(shelf, h)
    return places, (wide, y + shelf)


def pose(items, look=0, lift=0.0, dy=0.0, feet=None, stones=0.0):
    """It standing still, as the game puts it together (its drawing order, too)."""
    at = {}
    for k, it in enumerate(items):
        at.setdefault(it[0], k)
    W, H = 116, 100
    page, glow = Image.new("RGBA", (W, H), CLEAR), Image.new("RGBA", (W, H), CLEAR)
    gx, gy = 58, 94

    def put(k, x, y):
        _, im, light, (ox, oy) = items[k]
        q = (int(round(gx + x)) - ox, int(round(gy - y)) - oy)
        cover, over = Image.new("RGBA", (W, H), CLEAR), Image.new("RGBA", (W, H), CLEAR)
        cover.paste(im, q)
        over.paste(light, q)
        page.alpha_composite(cover)
        glow.paste(Image.new("RGBA", (W, H), CLEAR), (0, 0), cover.getchannel("A"))
        glow.alpha_composite(over)

    bx, by = BODY[0], BODY[1] + dy

    def leg(i, far):
        hx, hy = bx + HIPS[i][0], by + HIPS[i][1]
        fx, fy = (feet or FEET)[i], FOOT_UP - 1
        d = math.hypot(fx - hx, fy - hy)
        d = min(d, UPPER + LOWER - 0.05)
        a = math.atan2(fy - hy, fx - hx)
        c = math.acos(max(-1, min(1, (UPPER ** 2 + d * d - LOWER ** 2) / (2 * UPPER * d))))
        a1 = a + c * (1 if i < 2 else -1)                                             # fore knees ahead, hind ones behind
        kx, ky = hx + math.cos(a1) * UPPER, hy + math.sin(a1) * UPPER
        a2 = math.atan2(fy - ky, fx - kx)
        s = "Far" if far else ""
        put(at["Lower" + s] + int(round(a2 / math.tau * HEADINGS)) % HEADINGS, kx, ky)
        put(at["Foot" + s], fx, fy)
        put(at["Upper" + s] + int(round(a1 / math.tau * HEADINGS)) % HEADINGS, hx, hy)
        put(at["Knee" + s], kx, ky)
    leg(1, True)
    leg(3, True)
    for k in range(3):
        put(at["Bead"] + 2 - k, bx + TAIL[0] - 5 - (2 - k) * 7.4, by + TAIL[1] + 1 + (2 - k) * 1.6)
    for k in range(3):
        a = math.radians(STONES[k][2])
        put(at["Stone"] + k, bx + BACK[k][0] + math.cos(a) * stones, by + BACK[k][1] + math.sin(a) * stones)
    put(at["Body"] + 2, bx, by)
    leg(2, False)
    put(at["Shield"] + 1, bx + HIPS[2][0], by + HIPS[2][1])
    leg(0, False)
    put(at["Shield"], bx + HIPS[0][0], by + HIPS[0][1])
    put(at["Head"] + min(range(len(PITCHES)), key=lambda k: abs(PITCHES[k] - look)), bx + NECK[0], by + NECK[1])
    return page, glow


def lit(page, glow, strength):
    out = page.copy()
    p, q = out.load(), glow.load()
    for y in range(page.height):
        for x in range(page.width):
            if q[x, y][3]:
                c = p[x, y] if p[x, y][3] else (0, 0, 0, 255)
                p[x, y] = tuple(min(255, int(c[k] + q[x, y][k] * strength)) for k in range(3)) + (255,)
    return out


def write(items):
    cut = [trimmed(it) for it in items]
    places, (w, h) = packed(cut)
    sheet, light = Image.new("RGBA", (w, h), CLEAR), Image.new("RGBA", (w, h), CLEAR)
    for (name, im, shine, _), at in zip(cut, places):
        sheet.paste(im, at)
        light.paste(shine, at)
    for im, name in ((sheet, "JadeBehemoth"), (light, "JadeBehemoth_Glow")):
        im.resize((w * 2, h * 2), Image.NEAREST).save(os.path.join(OUT_DIR, name + ".png"))
        print("wrote", name, w * 2, h * 2)
    first = {}
    for k, it in enumerate(cut):
        first.setdefault(it[0], k)
    cells = []
    for (name, im, _, (ox, oy)), (x, y) in zip(cut, places):
        cells.append("%d, %d, %d, %d, %d, %d" % (x * 2, y * 2, im.width * 2, im.height * 2, ox * 2, oy * 2))
    rows = ["\t\t\t" + ", ".join(cells[k:k + 5]) + "," for k in range(0, len(cells), 5)]

    def pair(q):
        return "%gf, %gf" % (q[0] * 2, q[1] * 2)
    text = """// <auto-generated> by art/research/make_jade_behemoth_art.py: do not edit by hand.
namespace Cogpunk.Content.Research.Summons
{
	/// <summary>The Jade Behemoth in pieces (JadeBehemoth.png, what shines of them in JadeBehemoth_Glow.png), and how they go together: game px (2x art), looking right, ahead and up. Its beam's sheets.</summary>
	internal static class JadeBehemothRigData
	{
		/// <summary>Six numbers a piece: where it is on the sheet (x, y, wide, high) and its pivot in it.</summary>
		public static readonly short[] Cells = {
%s
		};
		public const int Body = %d, Tilts = %d, TiltStep = %d;
		public const int Head = %d, Pitches = %d, PitchLeast = %d, PitchStep = %d;
		public const int Headings = %d, Upper = %d, Lower = %d, Knee = %d, Foot = %d, UpperFar = %d, LowerFar = %d, KneeFar = %d, FootFar = %d;
		public const int Shield = %d, Stone = %d, Stones = 3, Bead = %d, Beads = 3;
		/// <summary>The body's middle over the ground; from it the neck, the four hips (near fore, far fore, near hind, far hind), the back's stones and the root of the tail; from the neck, along the mask, its lens.</summary>
		public const float BodyX = %gf, BodyY = %gf, NeckX = %gf, NeckY = %gf, LensX = %gf, LensY = %gf, TailX = %gf, TailY = %gf;
		public static readonly float[] Hips = { %s };
		public static readonly float[] Feet = { %s };
		public static readonly float[] Back = { %s };
		/// <summary>The way each of the back's stones stands, degrees.</summary>
		public static readonly short[] BackLean = { %s };
		/// <summary>A leg's two stones, joint to joint, and the ankle over the sole.</summary>
		public const float UpperLong = %gf, LowerLong = %gf, Ankle = %gf;
		public const int BeamSegmentLength = 24, BeamHeight = 22, BeamFrames = 6, BeamStride = 24, BeamFrameTicks = 2;
		public const int SparkSize = 38, SparkFrames = 4, SparkCharge0 = 4, SparkStride = 40, SparkFrameTicks = 3;
	}
}
""" % ("\n".join(rows), first["Body"], len(TILTS), TILTS[1] - TILTS[0], first["Head"], len(PITCHES), PITCHES[0], PITCHES[1] - PITCHES[0], HEADINGS, first["Upper"], first["Lower"], first["Knee"], first["Foot"],
       first["UpperFar"], first["LowerFar"], first["KneeFar"], first["FootFar"], first["Shield"], first["Stone"], first["Bead"], BODY[0] * 2, BODY[1] * 2, NECK[0] * 2, NECK[1] * 2, LENS[0] * 2, LENS[1] * 2,
       TAIL[0] * 2, TAIL[1] * 2, ", ".join(pair(q) for q in HIPS), ", ".join("%gf" % (q * 2) for q in FEET), ", ".join(pair(q) for q in BACK), ", ".join(str(s[2]) for s in STONES), UPPER * 2, LOWER * 2, FOOT_UP * 2)
    with open(RIG_PATH, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)
    for frames, name, step in ((build_behemoth_beam(), "JadeBehemothBeam", 12), (build_behemoth_spark(), "JadeBehemothSpark", 20)):
        w, h = frames[0].size
        im = Image.new("RGBA", (w, step * len(frames)), CLEAR)
        for k, f_ in enumerate(frames):
            im.paste(f_, (0, k * step))
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(OUT_DIR, name + ".png"))
        print("wrote", name, im.width * 2, im.height * 2)


def preview(items, path, zoom):
    W, H = 116, 100
    page = Image.new("RGBA", (W * zoom * 2, H * zoom + H * 2 + 10), (46, 50, 68, 255))
    page.paste((150, 190, 232, 255), (W * zoom, 0, W * zoom * 2, page.height))
    a, g = pose(items)
    whole = lit(a, g, 0.45)
    ground = Image.new("RGBA", (W * zoom, 6 * zoom), (92, 64, 44, 255))
    for k in range(2):
        page.paste(ground, (k * W * zoom, 94 * zoom))
        page.alpha_composite(whole.resize((W * zoom, H * zoom), Image.NEAREST), (k * W * zoom, 0))
    for k, (look, st, dy) in enumerate(((-30, 0, 0), (30, 4, -2), (60, 6, -3), (0, 0, 1), (-60, 0, 0), (10, 6, -3))):
        a, g = pose(items, look, dy=dy, stones=st)
        page.alpha_composite(lit(a, g, 0.3 + st * 0.12).resize((W * 2, H * 2), Image.NEAREST), (k * (W * 2 + 4), H * zoom + 6))
    page.convert("RGB").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--zoom", type=int, default=7)
    a_ = ap.parse_args()
    made = everything()
    preview(made, a_.preview, a_.zoom) if a_.preview else write(made)
