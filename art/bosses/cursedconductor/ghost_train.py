"""The Conductor's ghost train (0.81.0): the same train as before in size and place, drawn anew and at 49 headings instead of 9, so that it bends round a loop or a wave
without snapping; its wheels turn, its rods go, the dead in its windows move.

The engine's front is a skull: an ember eye in the smokebox, the cowcatcher for a jaw, as its Conductor's. It is drawn once, in its own space (x forward, y down, art px, its
middle at the origin), as shapes laid over each other; every heading samples that sixteen times a pixel and keeps the colour that has most of it (never a mix), then draws
its line anew. The light is its own, so nothing on it changes as it turns (D4 rule 17).

    engine(phase), car(kind, phase)  -> [(test, ramp, tone, glow), ...], painted in order
    at_heading(shapes, degrees)      -> {pixel: colour}, {pixel: colour that glows}
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
from rig import RAMP  # noqa: E402

GH, EM, VE, ST = ([tuple(c[:3]) for c in RAMP[k]] for k in ("ghost", "ember", "verd", "steel"))
HEADINGS = 49                                                     # straight up to straight down, facing right: 3.75 degrees apart
PHASES = 4                                                        # of a wheel's quarter turn (it has four spokes)
KINDS = 3                                                         # carriages: the dead at their windows; a hearse; the last one, with its red lamp


def box(x0, y0, x1, y1):
    return lambda x, y: x0 <= x < x1 and y0 <= y < y1


def disc(cx, cy, r, ry=None):
    ry = ry or r
    return lambda x, y: ((x - cx) / r) ** 2 + ((y - cy) / ry) ** 2 <= 1.0


def poly(*pts):
    def test(x, y):
        c = False
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c
    return test


def bar(x0, y0, x1, y1, w):
    ex, ey = x1 - x0, y1 - y0
    l2 = ex * ex + ey * ey or 1e-9

    def test(x, y):
        t = max(0.0, min(1.0, ((x - x0) * ex + (y - y0) * ey) / l2))
        return math.hypot(x - x0 - ex * t, y - y0 - ey * t) <= w / 2.0
    return test


def round_(y0, y1, lo, hi):
    """The tone of a barrel lying along x: bright a third of the way down, dark under."""
    def tone(x, y):
        v = (y - y0) / float(y1 - y0)
        return lo + (hi - lo) * max(0.0, 1.0 - abs(v - 0.26) / 0.62)
    return tone


def wheel(out, cx, cy, r, phase, spokes=4):
    out.append((disc(cx, cy, r), GH, 0, False))
    out.append((disc(cx, cy, r - 0.75), GH, 3, False))
    out.append((disc(cx, cy, r - 1.75), GH, 0, False))
    for k in range(spokes):
        a = math.pi * 2 * (k + phase / PHASES) / spokes
        out.append((bar(cx, cy, cx + (r - 1.2) * math.cos(a), cy + (r - 1.2) * math.sin(a), 0.95), GH, 3, False))
    out.append((disc(cx, cy, 1.0), GH, 5, True))


def engine(phase):
    o = []
    turn = math.pi * 2 * phase / PHASES / 4.0
    crank = (1.7 * math.cos(turn * 4), 1.7 * math.sin(turn * 4))
    # under it all: the frame, the wheels
    o.append((box(-21, 3.0, 17, 5.0), GH, 0, False))
    for wx in (-15.5, -7.0, 1.5):
        wheel(o, wx, 7.0, 4.3, phase)
    for wx in (9.0, 14.0):
        wheel(o, wx, 8.6, 2.5, phase, 2)
    o.append((bar(-15.5 + crank[0], 7.0 + crank[1], 1.5 + crank[0], 7.0 + crank[1], 1.5), GH, 4, False))
    o.append((bar(1.5 + crank[0], 7.0 + crank[1], 9.0 + crank[0] * 0.8, 5.6, 1.2), GH, 5, False))
    o.append((box(7.5, 3.6, 14.0, 7.4), GH, 1, False))                                      # the cylinder
    o.append((box(8.2, 4.2, 13.4, 5.6), GH, 3, False))
    # the boiler, its bands, its rivets
    o.append((box(-10, -8.2, 14.6, 3.4), GH, 0, False))
    o.append((box(-9.4, -7.4, 14.0, 2.8), GH, round_(-7.4, 2.8, 0.8, 4.3), False))
    for bx in (-5.0, 1.0, 7.0):
        o.append((box(bx, -7.8, bx + 1.3, 3.0), GH, round_(-7.4, 2.8, 2.6, 5.2), True))
    o.append((bar(-9.0, -2.6, 13.0, -2.6, 0.8), GH, 1, False))                              # a rail along it
    o.append((box(-21, 2.6, 16.5, 4.0), GH, 2, False))                                      # the running board
    o.append((box(-21, 2.6, 16.5, 3.2), GH, 4, False))
    # what stands on it: the dome, the bell, the stack with its crown
    o.append((disc(4.2, -8.4, 3.3, 3.0), GH, 0, False))
    o.append((disc(4.2, -8.4, 2.6, 2.3), GH, 3, False))
    o.append((disc(3.5, -9.0, 1.1, 0.9), GH, 5, False))
    o.append((poly((-3.9, -7.6), (-3.3, -10.6), (-1.7, -10.6), (-1.1, -7.6)), GH, 3, False))
    o.append((box(-3.2, -11.6, -1.8, -10.6), GH, 1, False))
    o.append((poly((8.4, -7.2), (9.2, -11.0), (6.2, -17.6), (15.4, -17.6), (12.4, -11.0), (13.2, -7.2)), GH, 0, False))
    o.append((poly((9.2, -7.4), (9.9, -11.2), (7.4, -17.0), (14.2, -17.0), (11.7, -11.2), (12.4, -7.4)), GH, lambda x, y: 3.6 - 0.42 * (x - 8.6), False))
    o.append((box(6.0, -19.2, 15.6, -17.2), GH, 1, False))
    o.append((box(6.6, -18.8, 15.0, -17.8), GH, lambda x, y: 4.6 - 0.35 * (x - 6.6), False))
    # the cab, its roof, and who drives it
    o.append((box(-22.4, -14.0, -8.8, 3.6), GH, 0, False))
    o.append((box(-21.6, -13.2, -9.6, 2.8), GH, lambda x, y: 2.4 + 0.10 * (-9.6 - x) - 0.06 * (y + 13), False))
    o.append((box(-24.6, -16.2, -6.8, -13.4), GH, 0, False))
    o.append((box(-23.8, -15.6, -7.6, -14.4), GH, lambda x, y: 3.6 + 0.05 * (-8 - x), False))
    o.append((box(-20.0, -11.6, -11.4, -4.2), GH, 0, False))
    o.append((box(-19.4, -11.0, -12.0, -4.8), GH, 5, True))
    nod = 0.6 if phase in (1, 2) else 0.0
    o.append((disc(-14.6, -7.0 + nod, 2.3, 2.6), GH, 1, True))                              # his own shape in the window, cap and all
    o.append((box(-17.4, -10.4 + nod, -12.4, -8.6 + nod), GH, 0, True))
    o.append((box(-12.6, -9.2 + nod, -11.4, -8.4 + nod), GH, 0, True))
    o.append((disc(-13.6, -7.4 + nod, 0.75), EM, 3, True))
    for x in (-20.4, -10.8):
        for y in (-2.6, 1.2):
            o.append((disc(x, y, 0.6), GH, 4, False))
    # the skull it goes with: the smokebox
    o.append((poly((13.6, -9.6), (19.0, -8.8), (21.6, -5.0), (21.4, -0.4), (19.4, 3.8), (13.6, 4.2)), GH, 0, False))
    o.append((poly((14.2, -8.8), (18.6, -8.0), (20.8, -4.6), (20.6, -0.8), (18.8, 3.0), (14.2, 3.4)), GH, lambda x, y: 4.6 - 0.20 * (y + 9) - 0.10 * (x - 14), False))
    o.append((poly((15.2, -5.6), (19.6, -4.8), (19.2, -1.6), (16.4, -1.4)), GH, 0, False))   # its socket
    o.append((disc(17.8, -3.4, 1.55), EM, 2, True))
    o.append((disc(18.1, -3.7, 0.8), EM, 3, True))
    o.append((poly((19.6, 0.0), (20.9, -0.6), (20.4, 1.6)), GH, 0, False))                   # the nose
    for k in range(3):                                                                       # upper teeth
        o.append((box(14.6 + k * 1.7, 2.0, 15.6 + k * 1.7, 4.4), GH, 5, False))
    # the jaw
    o.append((poly((13.0, 4.6), (18.8, 4.6), (26.0, 11.4), (13.4, 11.4)), GH, 0, False))
    for k in range(5):                                                                       # its slats, the dark between them
        o.append((bar(14.2 + k * 1.05, 5.2, 14.6 + k * 2.45, 10.8, 1.05), GH, 5 if k == 0 else 4 if k < 4 else 3, False))
    o.append((box(13.6, 10.3, 25.4, 11.3), GH, 4, False))
    o.append((bar(13.8, 5.0, 18.6, 5.0, 1.0), GH, 5, False))
    # the lamp on its brow
    o.append((box(14.4, -13.4, 19.2, -9.0), GH, 0, False))
    o.append((box(15.0, -12.8, 17.6, -9.6), GH, 3, False))
    o.append((box(17.2, -12.8, 19.0, -9.6), EM, 2, True))
    o.append((box(18.0, -12.2, 19.0, -10.2), EM, 3, True))
    return o


def car(kind, phase):
    o = []
    o.append((box(-18.4, 3.4, 18.4, 5.4), GH, 0, False))
    for bx in (-11.4, 11.4):
        for wx in (-3.0, 3.0):
            wheel(o, bx + wx, 7.4, 2.8, phase, 2)
        o.append((bar(bx - 4.6, 5.8, bx + 4.6, 5.8, 1.6), GH, 2, False))
    for ex in (-20.4, 18.0):                                                                 # the couplers
        o.append((box(ex, 2.4, ex + 2.4, 4.0), GH, 3, False))
    if kind == 1:                                                                            # a hearse: a low cover on ribs, the box under it
        o.append((box(-17.6, -9.6, 17.6, 4.2), GH, 0, False))
        o.append((box(-17.0, 1.2, 17.0, 3.8), GH, 2, False))
        o.append((box(-17.0, 1.2, 17.0, 1.9), GH, 4, False))
        o.append((poly((-10.6, -3.4), (-7.4, -5.0), (9.0, -4.4), (11.4, -2.4), (11.4, 0.6), (-10.6, 0.6)), GH, lambda x, y: 4.4 - 0.5 * (y + 5), True))   # who is in it
        o.append((bar(-7.0, -2.6, 9.0, -2.2, 0.7), GH, 1, True))
        o.append((bar(-4.2, -4.4, -4.2, -0.4, 0.9), GH, 1, True))
        o.append((bar(-6.2, -3.2, -2.2, -3.2, 0.9), GH, 1, True))
        for k in range(8):
            x = -16.6 + k * 4.75
            o.append((bar(x, -9.0, x, 1.4, 1.25), GH, 3 if k % 2 else 4, False))
        o.append((poly((-18.6, -9.0), (-16.4, -12.2), (16.4, -12.2), (18.6, -9.0)), GH, 0, False))
        o.append((poly((-17.6, -9.6), (-15.8, -11.6), (15.8, -11.6), (17.6, -9.6)), GH, lambda x, y: 3.7 - 0.05 * x, False))
        for x in (-17.4, 16.2):                                                              # a lantern at each end
            o.append((box(x, -8.0, x + 1.6, -5.0), GH, 5, True))
        for k in range(4):                                                                   # torn cloth on its edge
            o.append((poly((-14 + k * 8, -9.4), (-10 + k * 8, -9.4), (-12.6 + k * 8 + (phase % 2), -6.4 - k % 2)), GH, 1, False))
        return o
    o.append((box(-17.8, -9.0, 17.8, 4.2), GH, 0, False))
    o.append((box(-17.0, -8.4, 17.0, 3.6), GH, lambda x, y: 3.3 - 0.13 * (y + 8.4) - 0.022 * x, False))
    o.append((box(-17.0, 0.1, 17.0, 1.3), GH, 1, False))
    o.append((box(-17.0, 1.3, 17.0, 2.4), GH, 4, False))
    o.append((box(-19.0, -11.2, 19.0, -8.6), GH, 0, False))                                  # the roof, and the raised part of it
    o.append((box(-18.2, -10.6, 18.2, -9.2), GH, lambda x, y: 3.7 - 0.03 * x, False))
    o.append((box(-14.8, -13.4, 14.8, -10.8), GH, 0, False))
    o.append((box(-14.0, -12.8, 14.0, -11.4), GH, lambda x, y: 4.3 - 0.04 * x, False))
    for k in range(4 if kind == 0 else 3):                                                   # windows, and who looks out of them
        x = -15.4 + k * 8.0
        o.append((box(x, -7.4, x + 6.4, -0.6), GH, 0, False))
        o.append((box(x + 0.7, -6.8, x + 5.7, -1.2), GH, lambda px, py: 5.2 if py < -5.2 else 4.6, True))
        who = (k + (2 if kind == 2 else 0)) % 4
        up = 0.7 if (phase + k) % 4 in (1, 2) else 0.0
        if who in (0, 3):                                                                    # a wailing face against the glass
            o.append((disc(x + 3.2, -3.4 - up, 1.95, 2.2), GH, 2, True))
            for ex in (2.4, 4.0):
                o.append((disc(x + ex, -4.2 - up, 0.55), GH, 0, True))
            o.append((disc(x + 3.2, -2.6 - up, 0.6, 0.6 + up), GH, 0, True))
        elif who == 1:                                                                       # two hands
            for hx in (1.8, 4.6):
                o.append((disc(x + hx, -3.2 + (up if hx < 3 else -up), 0.95, 1.3), GH, 2, True))
        else:
            o.append((box(x + 0.7, -2.4, x + 5.7, -1.2), GH, 2, True))
    if kind == 2:                                                                            # the last of them: a platform, a lamp that says so
        o.append((box(9.4, -7.6, 17.2, 3.4), GH, 0, False))
        o.append((box(10.0, -7.0, 13.4, 3.0), GH, 3, False))
        o.append((bar(16.4, -8.0, 16.4, 3.0, 0.9), GH, 3, False))
        for y in (-1.6, 0.8):
            o.append((bar(13.4, y, 16.8, y, 0.8), GH, 3, False))
        o.append((disc(15.4, -5.2, 1.7), EM, 1, True))
        o.append((disc(15.2, -5.4, 0.95), EM, 3, True))
    return o


SUB = (0.125, 0.375, 0.625, 0.875)


def quiet(got):
    """A lone pixel among pixels of one other colour takes theirs (lights stay)."""
    out = dict(got)
    for (x, y), c in got.items():
        if c[1]:
            continue
        near = [got.get(q) for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))]
        if c not in near:
            best = max(set(near), key=near.count)
            if best is not None and not best[1] and near.count(best) >= 2:
                out[(x, y)] = best
    return out


def at_heading(shapes, degrees, reach):
    """The shapes turned to a heading (0: to the right; under 0: upwards), as pixels round the origin."""
    a = math.radians(degrees)
    ca, sa = math.cos(a), math.sin(a)
    got, px, glow = {}, {}, {}
    back = shapes[::-1]
    for y in range(-reach, reach):
        for x in range(-reach, reach):
            votes = {}
            for i in SUB:
                for j in SUB:
                    dx, dy = x + i, y + j
                    u, v = dx * ca + dy * sa, -dx * sa + dy * ca
                    if abs(u) > 27 or not -20 < v < 13:
                        continue
                    for test, ramp, tone, lit in back:
                        if test(u, v):
                            k = tone(u, v) if callable(tone) else tone
                            c = (ramp[max(0, min(len(ramp) - 1, int(k + 0.5)))], lit)
                            votes[c] = votes.get(c, 0) + 1
                            break
            n = sum(votes.values())
            if n >= 8:
                got[(x, y)] = max(votes, key=lambda c: (votes[c] + (0.5 if c[1] else 0)))
    got = quiet(got)
    for q, (c, lit) in got.items():
        px[q] = c
        if lit:
            glow[q] = c
    for (x, y) in got:                                                                       # its line
        for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if q not in got:
                px[q] = GH[0]
    return px, glow


def track(phase=0):
    """A stretch of the ghost track a train is about to take: two rails as far apart as it is thick, a sleeper."""
    return [(box(-1.3, -8.6, 1.3, 8.6), GH, 1, True), (box(-0.6, -8.6, 0.6, 8.6), GH, 2, True), (box(-4.6, -10.6, 4.6, -8.4), GH, 1, True), (box(-4.6, 8.4, 4.6, 10.6), GH, 1, True),
            (box(-4.6, -10.2, 4.6, -9.0), GH, 4, True), (box(-4.6, 9.0, 4.6, 10.2), GH, 4, True)]


def heading(k):
    return -90.0 + 180.0 * k / (HEADINGS - 1)
