"""Source for the Blob (D4; 0.79.0, user: "a new rare mini boss enemy ... called "Blob" a caustic slime creature that traps the player inside him on contact (grab
attack) dealing continuous damage ... blob should be able to teleport sometimes (quickly melting and reconstructing predicting player movement)"). Run from the repo root:

    python -P art/disposalfacility/make_blob_art.py [--preview FILE [--seq Creep,Hold] [--cols 6] [--scale 3]]

What it looks like is blob_model.py; here is how it moves. It is one liquid: whatever it does it keeps about the same volume (as wide as it is flat), it is late with
its top when its foot has gone, it overshoots and comes to rest; what hangs in it goes with it, a little behind.
Facing left, y down, the origin on the ground under its middle. Drawn at 1x, exported 2x.

    Blob(_Gel/_Skin/_Glow).png   packed frames, the poses in SEQUENCES' order (Blob.png: what hangs in it)
    BlobRigData.cs               where each lies in them
    BlobDrop.png                 a drop of it: 4 sizes x 4 frames
    Gores/Blob_Gore1-2.png       a jaw, a hand
"""
import argparse
import math
import os
import sys
from multiprocessing import Pool

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from blob_model import BONE, FELL, HAND, JAW, SKULL, TEETH, Coat, draw, stamp  # noqa: E402

OUT = "Content/DisposalFacility/NPCs/"
TAU = math.tau
REST = ((0, -9, 28, 12), (3, -25, 21, 19), (11, -32, 12, 12), (-19, -14, 13, 13), (-8, -35, 10, 10), (-31, -4, 6, 5), (29, -4, 7, 6), (2, -44, 6, 5), (21, -18, 10, 11))
SKELETON = dict(skull=(-11, -31, -0.10, 0.25, 0), ribs=(4, -21, 0.12, 0), drum=(21, -15, 0.36, 0), cog=(14, -37, 0.3, 1), arm=((-3, -27), (-13, -16), (-22, -14)), hand=(-26, -15, -0.1))
BUBBLES = ((-15, 0.00, 1.8, 34), (22, 0.35, 2.0, 24), (-4, 0.62, 1.2, 40), (10, 0.15, 1.5, 38), (-22, 0.50, 1.3, 16), (27, 0.80, 0.9, 16), (4, 0.45, 0.9, 42), (-10, 0.75, 0.9, 38), (16, 0.55, 0.9, 32))


def bubbles(t, tall=1.0, more=0, wide=1.0):
    """Rising through it, each once in a loop (t 0 to 1): small at the bottom, bigger as it goes up, gone under its skin."""
    out = []
    for k, (x, at, r, rise) in enumerate(BUBBLES + tuple((n * 7.3 % 50 - 25, n * 0.377 % 1, 0.9 + n * 0.61 % 1.6, 18 + n * 5.7 % 24) for n in range(more))):
        p = (t + at) % 1.0
        grow = min(1.0, p * 3.0, (1.0 - p) * 6.0)
        if grow > 0.25:
            out.append(((x + 1.6 * math.sin(p * TAU + k)) * wide, -4 - rise * tall * p, max(0.7, r * grow)))
    return out


def body(w=1.0, h=1.0, lean=0.0, lobes=REST, wob=0.0, phase=0.0, up=0.0, **more):
    """The heap, `w` as wide and `h` as high as at rest, its top `lean` px forward (-) or back; every lobe a little by itself (`wob`); what hangs in it goes with it."""

    def at(x, y):
        return x * w + lean * (-y / 44.0) ** 1.2 if y < 0 else x * w, y * h - up
    out = []
    for i, (x, y, rx, ry) in enumerate(lobes):
        px, py = at(x, y)
        out.append((px + wob * math.sin(phase + i * 1.3), py + 0.7 * wob * math.cos(phase + i * 0.9), rx * w, ry * h))
    p = dict(lobes=out, k=6.0, rough=0.9, phase=phase, spec=1.0, look=16.0, core=(*at(5, -21), 6.6, 1.0), drift=(lean * 0.5, -up), drops=())
    k = SKELETON
    x, y = at(*k["skull"][:2])
    p["skull"] = (x + 0.5 * math.sin(phase + 1), y + 0.9 * math.sin(phase + 1.6), *k["skull"][2:])
    p["ribs"] = (*at(*k["ribs"][:2]), *k["ribs"][2:])
    x, y = at(*k["drum"][:2])
    p["drum"] = (x, y + 0.6 * math.sin(phase + 3), *k["drum"][2:])
    x, y = at(*k["cog"][:2])
    p["cog"] = (x, y + 0.8 * math.sin(phase + 4.4), *k["cog"][2:])
    p["arm"] = tuple(at(*q) for q in k["arm"])
    p["hand"] = (*at(*k["hand"][:2]), k["hand"][2])
    p["core"] = (p["ribs"][0] + 1, p["ribs"][1], 6.6, 1.0)
    p.update(more)
    return p


def reach(p, dx, dy, a=None):
    """Its arm: the hand `dx`, `dy` further, the elbow half of it."""
    s, e, w = p["arm"]
    p["arm"] = (s, (e[0] + dx * 0.45, e[1] + dy * 0.45), (w[0] + dx, w[1] + dy))
    p["hand"] = (p["hand"][0] + dx, p["hand"][1] + dy, p["hand"][2] if a is None else a)
    return p


def posed(p):
    """The last touches: its arm as bones."""
    if p.get("arm"):
        s, e, w = p.pop("arm")
        p["bones"] = [(s, e, 1.1, 0), (e, w, 1.0, 0)] + list(p.get("bones", ()))
    p.pop("arm", None)
    return draw(p)


# ---- the poses -------------------------------------------------------------------------------------------------------------------------------------

def idle(f):
    t = f / 10
    ph = t * TAU
    p = body(1 + 0.020 * math.sin(ph), 1 - 0.024 * math.sin(ph), 0.8 * math.sin(ph + 0.8), wob=0.7, phase=ph, bubbles=bubbles(t))
    p["skull"] = (*p["skull"][:2], -0.11, 0.22, 0)
    p["core"] = (*p["core"][:2], 6.5 + 0.2 * math.sin(ph), 1.0)
    return reach(p, 0.8 * math.sin(ph), 1.0 * math.cos(ph))


def creep(f):
    """It throws a foot of itself forward, and the rest of it pours after."""
    t = f / 12
    ph = t * TAU
    out, pull = max(0.0, math.sin(ph)), max(0.0, -math.sin(ph))
    p = body(1 + 0.09 * math.sin(ph), 1 - 0.085 * math.sin(ph), -3.0 * math.sin(ph - 0.9) - 2.0, wob=0.6, phase=ph, bubbles=bubbles(t))
    p["lobes"] = list(p["lobes"]) + [(-30 - 9 * out, -4, 7 + 3 * out, 5 + 1.5 * out), (31 - 7 * pull + 3 * out, -3, 6, 4)]
    p["skull"] = (p["skull"][0] - 2.0 * out + 1.5 * pull, p["skull"][1] + 0.6 * pull, -0.12 - 0.10 * math.sin(ph - 0.6), 0.25 + 0.35 * out, 0)
    return reach(p, -6.0 * out + 4.0 * pull, 1.5 * pull - 1.0 * out, -0.15 - 0.25 * out)


def wind(f):
    """Down on itself before a leap, all of it, its core brighter, what is in it looking up."""
    w, h = ((1.07, 0.88), (1.17, 0.73), (1.25, 0.62), (1.23, 0.64))[f]
    p = body(w, h, 1.0 + f, wob=0.5, phase=f * 0.8, look=16 + 2 * f, bubbles=bubbles(0.3 + 0.04 * f, h))
    p["skull"] = (p["skull"][0] + f, p["skull"][1] - 1, 0.10 + 0.13 * f, 0.4 + 0.2 * f, 0)
    p["core"] = (*p["core"][:2], 6.6 + 0.3 * f, 1.0 + 0.06 * f)
    p["ribs"] = (p["ribs"][0], min(p["ribs"][1], -12.5), 0.12, 0)
    p["core"] = (p["core"][0], p["ribs"][1], *p["core"][2:])
    p["drum"] = (p["drum"][0], min(p["drum"][1], -10.5), 0.75, 0)
    return reach(p, 5 + f, 3, 0.3)


FLIGHT = (((0, -39, 19, 18), (2, -22, 13, 15), (3, -8, 7, 9), (-9, -47, 9, 8), (8, -50, 8, 7), (4, -1, 3, 4)),
          ((0, -34, 21, 19), (4, -17, 12, 12), (7, -5, 5, 7), (-13, -39, 10, 9), (11, -44, 9, 8)),
          ((0, -27, 23, 20), (-14, -28, 11, 11), (13, -31, 11, 12), (4, -43, 11, 8), (-3, -12, 13, 9)),
          ((0, -22, 24, 17), (-15, -19, 11, 10), (14, -20, 12, 11), (3, -38, 12, 10), (6, -50, 5, 6), (-6, -45, 5, 5)),
          ((0, -17, 28, 14), (-18, -14, 12, 9), (18, -15, 12, 10), (3, -31, 14, 11), (7, -44, 6, 7), (-5, -41, 5, 5)))


def leap(f):
    """Off the floor like something poured upwards, round at the top of it, and over them with its arm out."""
    p = body(lobes=FLIGHT[f], wob=0.4, phase=f * 1.1, floor=None, bubbles=())
    m = ((-4, -46, 0.42, 0.7), (-9, -39, 0.22, 0.8), (-11, -31, 0.0, 1.0), (-11, -23, -0.25, 1.0), (-11, -17, -0.35, 1.0))[f]
    p["skull"] = (*m, 0)
    p["ribs"] = (*((3, -31), (4, -27), (4, -22), (4, -21), (4, -18))[f], 0.12 - 0.08 * f, 0)
    p["core"] = (p["ribs"][0] + 1, p["ribs"][1], 6.8, 1.05)
    p["drum"] = (*((4, -14), (9, -14), (14, -20), (15, -24), (14, -27))[f], 0.4 + 0.5 * f, 0)
    p["cog"] = (*((9, -46), (12, -41), (13, -35), (8, -39), (6, -38))[f], 0.7 * f, 1)
    p["loose"] = f > 0
    p["arm"] = (((-4, -36), (-11, -30), (-13, -40)), ((-6, -34), (-17, -31), (-25, -39)), ((-6, -27), (-19, -24), (-30, -30)), ((-6, -20), (-20, -17), (-32, -20)), ((-6, -15), (-21, -13), (-33, -13)))[f]
    p["hand"] = (p["arm"][2][0] - 3.5, p["arm"][2][1] - 1.5, (0.6, 0.3, 0.1, -0.2, -0.4)[f])
    if f in (0, 1):
        p["drops"] = [(6, 6 + 3 * f, 2.2), (-3, 5 + 5 * f, 1.5)]
    return p


def splat(f):
    """Flat, a crown of it thrown up; up again too high, and at rest."""
    w, h = ((1.44, 0.44), (1.34, 0.58), (1.12, 0.86), (0.93, 1.10), (1.04, 0.96), (0.99, 1.01))[f]
    p = body(w, h, (0, 0, 1, -1, 0.5, 0)[f], wob=(1.6, 1.4, 1.0, 0.7, 0.5, 0.4)[f], phase=f * 1.7, bubbles=bubbles(0.1 * f, h))
    if f < 3:
        out = (6, 15, 20)[f]
        p["drops"] = [(s * (34 + 5 * k + out * (0.5 + 0.2 * k)), -4 - out * (1.0 - 0.25 * k) + (f == 2) * 8 * k, 2.6 - 0.6 * k - 0.4 * f) for s in (-1, 1) for k in range(3)]
        if f < 2:
            p["lobes"] = list(p["lobes"]) + [(s * 38, -5 - 5 * f, 4, 6 + 2 * f) for s in (-1, 1)]
    if h < 0.8:
        p["ribs"] = (p["ribs"][0], min(p["ribs"][1], -10.5), 0.3, 0)
        p["core"] = (p["ribs"][0] + 1, p["ribs"][1], *p["core"][2:])
        p["drum"] = (p["drum"][0], min(p["drum"][1], -9), 1.2, 0)
        p["skull"] = (p["skull"][0] - 3, min(p["skull"][1], -11.5), -0.25, 0.7, 0)
    return p


def melt(f):
    """It lets go of its shape, and what hung in it goes down with it; at the end there is only what runs away."""
    w, h = ((1.06, 0.88), (1.17, 0.69), (1.30, 0.49), (1.40, 0.33), (1.40, 0.21), (1.24, 0.135), (0.95, 0.10), (0.55, 0.08))[f]
    p = body(w, h, 0, wob=1.0, phase=f * 1.3, bubbles=bubbles(0.08 * f, h, more=4))
    if f > 4:                                                 # a film with thin ends
        p["lobes"] = [(0, 0.6, (37, 27, 15)[f - 5], (6.0, 4.6, 3.6)[f - 5]), ((-17, -12, -6)[f - 5], 0.2, (12, 9, 5)[f - 5], (4.4, 3.6, 3.0)[f - 5]), ((19, 11, 5)[f - 5], 0.4, (11, 8, 4)[f - 5], (4.0, 3.4, 2.8)[f - 5])]
    down = (0, 0, 1, 2, 3, 3, 3, 3)[f]
    drop = (0, 1, 3, 6, 10, 15, 20, 24)[f]
    p["skull"] = (p["skull"][0], -31 + (0, 5, 12, 19, 24, 29, 33, 36)[f], -0.1 - 0.12 * f, 0.5 + 0.1 * f, min(3, down))
    p["ribs"] = (p["ribs"][0], -21 + drop, 0.12 + 0.1 * f, min(3, down))
    p["drum"] = (p["drum"][0], -15 + drop * 0.8, 0.4 + 0.18 * f, min(3, down))
    p["core"] = (p["ribs"][0] + 1, min(-2.0, p["ribs"][1]), max(1.5, 6.6 - 0.8 * f), max(0.2, 1.0 - 0.10 * f))
    if f > 3:
        p.update(cog=None, drum=None if f > 5 else p["drum"], arm=None, hand=None, spec=0.6)
    if f > 5:
        p.update(skull=None, ribs=None)
    return p if p.get("arm") is None else reach(p, 0, min(10, drop), -0.3)


BALLS = (4.5, 8.0, 12.0, 16.0, 19.5, 22.0)


def form(f):
    """Out of the air: a spark of its core, drops that rush in from all round, a ball that swells, takes back what it carries, and sags into itself."""
    if f >= 6:
        w, h = ((0.92, 1.06), (1.07, 0.92), (0.99, 1.01))[f - 6]
        return body(w, h, 0, wob=0.8, phase=f * 1.1, bubbles=bubbles(0.1 * f, h))
    r = BALLS[f]
    c = (0, -24)
    lobes = [(c[0], c[1], r, r * 0.97)]
    if f > 1:
        lobes += [(c[0] + r * 0.62 * math.cos(k * 1.7 + f), c[1] + r * 0.60 * math.sin(k * 1.7 + f), r * 0.50, r * 0.48) for k in range(4)]
    far = (31, 27, 24, 24, 25, 27)[f]
    drops = [(c[0] + (far - k % 3 * 3) * math.cos(k * TAU / 7 + f * 0.35), c[1] + (far - k % 3 * 3) * 0.8 * math.sin(k * TAU / 7 + f * 0.35), (2.6, 2.8, 2.6, 2.2, 1.6, 1.2)[f] * (1.0 if k % 2 else 0.75)) for k in range(7 - (f > 3) * 2)]
    p = body(lobes=lobes, wob=0.3, phase=f * 0.9, floor=None, drops=drops, bubbles=(), look=10 + 1.6 * f, spec=0.9)
    p.update(core=(c[0] + 2, c[1] + 2, min(6.6, 2.6 + 0.9 * f), 1.1), cog=None, arm=None, hand=None)
    p["ribs"] = (c[0] + 1, c[1] + 2, 0.5 - 0.08 * f, max(0, 5 - f)) if f > 2 else None
    p["skull"] = (c[0] - 8, c[1] - 7, 0.5 - 0.10 * f, 0.6, max(0, 5 - f)) if f > 3 else None
    p["drum"] = (c[0] + 12, c[1] + 8, 1.0, 1) if f > 4 else None
    return p


def gulp(f):
    """It rears up over them like a wave, comes down on the far side of them, and shuts."""
    if f == 3:
        p = hold(0, raw=True)
        p["lobes"] = [(x * 1.06, y * 0.95, rx * 1.06, ry * 0.95) for x, y, rx, ry in p["lobes"]]
        return p
    waves = (((0, -8, 29, 11), (15, -26, 16, 21), (12, -45, 13, 10), (0, -52, 9, 7), (-23, -10, 10, 9), (28, -5, 7, 6)),
             ((0, -8, 30, 11), (17, -27, 14, 20), (6, -47, 15, 9), (-12, -48, 11, 8), (-22, -39, 7, 9), (-28, -11, 9, 11), (28, -5, 7, 6)),
             ((0, -9, 30, 12), (16, -27, 15, 19), (0, -45, 18, 10), (-19, -38, 12, 13), (-26, -20, 10, 15), (28, -5, 7, 6)))[f]
    p = body(lobes=waves, wob=0.5, phase=f, bubbles=())
    p["skull"] = (13 + f, -40 - f, 0.05, 1.0, 0)
    p["ribs"] = (18, -24, 0.1, 0)
    p["core"] = (19, -24, 6.6, 1.1)
    p["drum"] = (-22, -9, -0.5, 0) if f == 2 else (24, -8, 0.9, 0)
    p["cog"] = None
    p["arm"] = (((12, -32), (2, -36), (-8, -44)), ((12, -32), (1, -32), (-13, -36)), ((12, -32), (3, -22), (-10, -20)))[f]
    p["loose"] = True
    p["hand"] = (p["arm"][2][0] - 3, p["arm"][2][1] + (0 if f == 0 else 1), (0.4, -0.3, -0.5)[f])
    return p


FULL = ((0, -10, 31, 13), (0, -29, 26, 23), (13, -38, 14, 13), (-19, -20, 14, 16), (-9, -44, 13, 11), (-32, -5, 7, 6), (32, -5, 8, 7), (2, -53, 9, 6), (23, -21, 12, 14))


def hold(f, raw=False):
    """Somebody is in it. It is swollen with them and churns; what is left of the keeper has its arm round them and looks at them closely."""
    t = f / 12
    ph = t * TAU
    p = body(1 + 0.022 * math.sin(ph * 2), 1 - 0.026 * math.sin(ph * 2), 1.4 * math.sin(ph), lobes=FULL, wob=1.1, phase=ph, look=20.0, bubbles=bubbles(t, 1.25, more=9, wide=1.05))
    p["skull"] = (15 + 0.8 * math.sin(ph), -41 + 1.0 * math.sin(ph * 2 + 1), -0.38 + 0.08 * math.sin(ph), 0.45 + 0.35 * math.sin(ph * 2), 0)
    p["ribs"] = (20 + 0.6 * math.sin(ph + 2), -22 + 0.6 * math.sin(ph * 2), 0.16, 0)
    p["core"] = (p["ribs"][0] + 1, p["ribs"][1], 6.8 + 0.5 * math.sin(ph * 2), 1.1)
    p["drum"] = (-22 + 0.5 * math.sin(ph + 1), -12 + 0.9 * math.sin(ph + 4), -0.42, 0)
    p["cog"] = (-19 + 0.8 * math.cos(ph), -36 + 1.2 * math.sin(ph), t * TAU / 8, 1)
    p["arm"] = ((14, -30), (7, -13 + 0.7 * math.sin(ph)), (-7, -12 + 0.9 * math.sin(ph + 0.7)))
    p["hand"] = (-10, -13 + 0.9 * math.sin(ph + 0.7), -0.15)
    return p


def spit(f):
    """It has had enough of them: it draws in under them, and they come out of the top of it."""
    if f == 4:
        return body(0.98, 1.02, 0, wob=0.4, phase=4.0, bubbles=bubbles(0.5))
    if f == 0:
        p = hold(0)
        p["lobes"] = [(x * 0.90, y * 1.12, rx * 0.90, ry * 1.12) for x, y, rx, ry in p["lobes"]]
        return p
    w, h = ((1.12, 0.80), (1.24, 0.66), (0.95, 1.07))[f - 1]
    p = body(w, h, 0, wob=1.2, phase=f * 1.9, bubbles=bubbles(0.2 * f, h))
    if f < 3:
        p["lobes"] = list(p["lobes"]) + [(x, -44 * h - y * (1.0 if f == 1 else 0.45), 3.4, high * (1.0 if f == 1 else 0.6)) for x, y, high in ((-17, -5, 6), (-9, 1, 7), (-1, 5, 11), (7, 2, 6), (14, -3, 8))]      # the crown of what goes up with them
        p["drops"] = [(x, y - (0 if f == 1 else 9), size) for x, y, size in ((-22, -50, 2.0), (-6, -62, 2.6), (3, -58, 1.6), (12, -55, 2.3), (21, -46, 1.6))]
    if h < 0.8:
        p["ribs"] = (p["ribs"][0], min(p["ribs"][1], -12.5), 0.2, 0)
        p["core"] = (p["ribs"][0] + 1, p["ribs"][1], *p["core"][2:])
        p["drum"] = (p["drum"][0], min(p["drum"][1], -10), 0.9, 0)
    return p


def dying(f):
    """It boils: its core has gone wild, it heaves, it swells, it comes apart; and lets go of what it had."""
    if f < 7:
        big = (0.03, -0.03, 0.06, -0.02, 0.10, 0.03, 0.17)[f]
        p = body(1 + big, 1 + big * (1.1 if f % 2 == 0 else -0.8), (1, -2, 2, -2, 1, -1, 0)[f], wob=1.2 + 0.35 * f, phase=f * 2.3, bubbles=bubbles(f * 0.21, 1.0, more=8 + 3 * f), look=17 + 2 * f)
        p["rough"] = 1.0 + 0.35 * f
        p["core"] = (*p["core"][:2], 6.4 + 0.5 * f, (1.25, 0.6, 1.3, 0.7, 1.35, 0.8, 1.5)[f])
        p["skull"] = (*p["skull"][:2], (0.1, 0.35, 0.2, 0.45, 0.35, 0.55, 0.6)[f], 0.8 + 0.05 * f, 0)
        return reach(p, 2, -6 - f, 0.6)
    k = f - 7
    w, h = ((1.36, 0.70), (1.46, 0.44), (1.50, 0.27), (1.44, 0.18), (1.36, 0.135), (1.26, 0.105), (1.12, 0.085))[k]
    p = body(w, h, 0, wob=1.4 - 0.15 * k, phase=k * 1.4, bubbles=bubbles(0.1 * k, h, more=5) if k < 5 else (), spec=1.0 - 0.1 * k)
    if k > 3:
        n = k - 4
        p["lobes"] = [(0, 0.6, (42, 38, 33)[n], (6.4, 5.4, 4.6)[n]), (-20, 0.4, (15, 13, 11)[n], (5.0, 4.4, 3.8)[n]), (21, 0.4, (13, 12, 10)[n], (4.4, 4.0, 3.6)[n])]
    if k < 4:
        out = (5, 15, 22, 26)[k]
        p["drops"] = [(s * (22 + 6 * n + out * (0.7 + 0.22 * n)), -10 - out * (1.35 - 0.35 * n) + k * k * (1.5 + n), max(1.0, 3.2 - 0.5 * n - 0.5 * k)) for s in (-1, 1) for n in range(4)]
    heat = (1.1, 0.8, 0.55, 0.35, 0.2, 0.1, 0.0)[k]
    p["core"] = (4, max(-15 + 2.4 * k, -15), max(1.0, 7.0 - 0.9 * k), heat)
    # what it had stays lying there, out of the gel
    y = (-21, -14, -9.5, -8, -8, -8, -8)[k]
    p["skull"] = None
    p["ribs"] = (5, max(-15 + 3.2 * k, -15) if k < 3 else -6, 0.3 + 0.25 * k, min(3, k // 2)) if k < 5 else None
    p["drum"] = (24, (-10, -8, -8, -7, -6, -5, -4)[k], 1.25, min(3, k // 2)) if k < 6 else None
    p["cog"] = p["arm"] = p["hand"] = None
    p["lie"] = (-13, y, -0.35 - 0.06 * min(k, 3), 0.5)
    return p


SEQUENCES = (("Idle", idle, 10), ("Creep", creep, 12), ("Wind", wind, 4), ("Leap", leap, 5), ("Splat", splat, 6), ("Melt", melt, 8), ("Form", form, 9), ("Gulp", gulp, 4), ("Hold", hold, 12), ("Spit", spit, 5), ("Dying", dying, 14))


def one(job):
    name, f = job
    p = next(q[1] for q in SEQUENCES if q[0] == name)(f)
    lie = p.pop("lie", None)
    layers, points = posed(p)
    if lie:                                                   # the skull on top of the puddle
        x, y, a, jaw = lie
        over = Coat()
        c, s = math.cos(a), math.sin(a)
        for rows, u, v, turn in ((JAW, -0.6, 7.6 + jaw * 4.6, a - jaw * 0.4), (TEETH, -0.5, 7.5, a), (SKULL, 0, 0, a)):
            stamp(over, rows, {**BONE, "e": BONE["k"], "E": BONE["k"], "o": FELL[0]}, (x + u * c - v * s, y + u * s + v * c), turn, lambda p0, q0: q0 < 0)
        for q, col in over.px.items():
            layers[2][q] = col
            layers[3].pop(q, None)
    return name, layers, points, bands(points.pop("body"))


def render(jobs=None):
    jobs = jobs or [(name, f) for name, _, n in SEQUENCES for f in range(n)]
    with Pool(min(10, os.cpu_count() or 4)) as pool:
        return pool.map(one, jobs, chunksize=2)


# ---- the sheets --------------------------------------------------------------------------------------------------------------------------------------

BANDS, BAND = 12, 6                                           # what of it can be touched: bands of 6 art px from the ground up


def bands(mass):
    """In each band, how far it reaches to the left and to the right of the origin (game px; 0, 0: not there)."""
    out = []
    for k in range(BANDS):
        xs = [x for x, y in mass if -(k + 1) * BAND <= y < -k * BAND]
        out += [min(xs) * 2 + 2, max(xs) * 2] if len(xs) > 14 else [0, 0]
    return out


def drops():
    """A drop of it on its way: three sizes, four pictures each as it wobbles; opaque, its light in it."""
    im = Image.new("RGBA", (3 * 17, 4 * 17))
    for c, r in enumerate((2.6, 4.0, 5.6)):
        for f in range(4):
            a = f / 4 * TAU
            layers, _ = draw(dict(lobes=[(0, 0, r * (1 + 0.16 * math.cos(a)), r * (1 - 0.16 * math.cos(a)))], floor=None, core=(0.6, 0.8, 0.0, 0.8), look=r * 1.2, phase=a, spec=1.6))
            for layer in layers[:3]:
                for (x, y), col in layer.items():
                    if -8 <= x < 8 and -8 <= y < 8:
                        im.putpixel((c * 17 + 8 + x, f * 17 + 8 + y), tuple(col) + (255,))
    return im.crop((0, 0, 3 * 17 - 1, 4 * 17 - 1))


def gores(export):
    for n, part in enumerate((JAW, HAND)):
        c = Coat()
        stamp(c, part, BONE, (0, 0))
        out(c.px, "Gores/Blob_Gore%d.png" % (n + 1), export)


def out(px, name, export):
    from make_salamancer_art import crop
    im = crop(px)[0]
    if im.width % 2 or im.height % 2:                         # even at 1x too: vanilla turns a gore about its middle
        big = Image.new("RGBA", (im.width + im.width % 2, im.height + im.height % 2))
        big.paste(im, (0, 0))
        im = big
    export(im, OUT + name)


def write(done):
    from make_facility_blocks_art import export
    from make_salamancer_art import crop, pack, rows, split
    names = ("Gel", "Body", "Skin", "Glow")
    layers, starts = {k: [] for k in names}, {k: [0] for k in names}
    for _, planes, _, _ in done:
        for k, px in zip(names, planes):
            for part in split(px, *{"Gel": (3, 500), "Body": (5, 260), "Skin": (7, 260), "Glow": (7, 260)}[k]) if px else ():
                layers[k].append(crop(part))
            starts[k].append(len(layers[k]))
    text, counts, size = [], {}, 0
    for old in os.listdir(OUT):
        if old.startswith("Blob") and old.endswith(".png"):
            os.remove(OUT + old)
    for k in names:
        pages, table = pack(layers[k])
        counts[k] = len(pages)
        for n, im in enumerate(pages):
            export(im, OUT + "Blob" + ("" if k == "Body" else "_" + k) + ("" if n == 0 else "_Page%d" % n) + ".png")
            size += im.width * im.height * 16
        text.append("\t\tpublic static readonly short[] %sAt = {\n%s\n\t\t};" % (k, rows(starts[k], 32)))
        text.append("\t\tpublic static readonly short[] %sParts = {\n%s\n\t\t};" % (k, rows(table)))
    at, seq = 0, []
    for name, _, n in SEQUENCES:
        seq.append("\t\tpublic const int %s = %d, %sFrames = %d;" % (name, at, name, n))
        at += n
    hit = sum((q[3] for q in done), [])
    src = """// <auto-generated> by art/disposalfacility/make_blob_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.DisposalFacility.NPCs
{
	/// <summary>The Blob's packed sheets (game px, facing left; <c>DepthLayers.DrawParts</c>), back to front: its gel, which the code draws half transparent over whoever is in
	/// it; what hangs in it; its skin and its shine; what of it all burns. The origin is the ground under its middle.</summary>
	public static class BlobRigData
	{
		public const int Frames = %d;
%s
		/// <summary>Pages of each layer.</summary>
		public const int %s;
		/// <summary>In each frame, from the origin: its core.</summary>
		public static readonly short[] CoreX = { %s };
		public static readonly short[] CoreY = { %s };
		/// <summary>What can be touched of it: in each frame <see cref="HitBands"/> bands of <see cref="HitBandHeight"/> px from the ground up, each how far it reaches to the
		/// left and to the right of the origin (0, 0: not there).</summary>
		public const int HitBands = %d, HitBandHeight = %d;
		public static readonly short[] Hit = {
%s
		};
		/// <summary>Page, x, y, width, height, origin x, origin y of each box; those of frame f from <c>At[f]</c> to <c>At[f + 1]</c>.</summary>
%s
	}
}
""" % (len(done), "\n".join(seq), ", ".join("%sPages = %d" % q for q in counts.items()), ", ".join(str(round(q[2]["core"][0] * 2)) for q in done), ", ".join(str(round(q[2]["core"][1] * 2)) for q in done),
       BANDS, BAND * 2, rows(hit, 24), "\n".join(text))
    with open(OUT + "BlobRigData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    export(drops(), OUT + "BlobDrop.png")
    gores(export)
    print("frames", len(done), "pages", counts, "%.1f MB of texture" % (size / 1e6))


def preview(done, path, cols, scale, alpha=0.60, player=()):
    W, H, ox, oy = 116, 76, 58, 68
    cells = []
    for name, (gel, inner, skin, glow), points, _ in done:
        im = Image.new("RGB", (W, H), (34, 38, 46))
        px = im.load()
        for y in range(H):
            for x in range(W):
                px[x, y] = (56, 60, 68) if y >= oy else (30, 34, 41) if (x // 8 + y // 8) % 2 else (34, 38, 46)
        if name in player:
            for y in range(-43, -22):
                for x in range(-5, 5):
                    px[x + ox, y + oy] = (196, 150, 110) if y < -36 else (150, 60, 60) if y < -28 else (70, 80, 130)
        for (x, y), c in gel.items():
            q = (x + ox, y + oy)
            if 0 <= q[0] < W and 0 <= q[1] < H:
                px[q] = tuple(round(px[q][i] * (1 - alpha) + c[i] * alpha) for i in range(3))
        for layer in (inner, skin):
            for (x, y), c in layer.items():
                if 0 <= x + ox < W and 0 <= y + oy < H:
                    px[x + ox, y + oy] = c
        cells.append(im)
    r = -(-len(cells) // cols)
    out = Image.new("RGB", (W * cols, H * r))
    for k, c in enumerate(cells):
        out.paste(c, (k % cols * W, k // cols * H))
    out.resize((out.width * scale, out.height * scale), Image.NEAREST).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--seq", default="")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--scale", type=int, default=3)
    a = ap.parse_args()
    if a.preview:
        todo = [(name, f) for name, fn, n in SEQUENCES for f in range(n) if not a.seq or name in a.seq.split(",")]
        preview(render(todo), a.preview, a.cols, a.scale, alpha=0.42 if a.seq == "Hold" else 0.60, player=("Hold",))
        sys.exit()
    write(render())
