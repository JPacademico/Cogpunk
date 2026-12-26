"""Source for the Salamancer, the Failed Experiment (D4; 0.75.0; redrawn in 0.76.0, user: "improve the design of salamancer she should be a bit bigger and more
threatening (make her pink colars green instead so it matches). Polish some of her animations to feel impactfull (she should walk slower so it feels
heavy)"). Run from the repo root:

    python -P art/disposalfacility/make_salamancer_art.py [--preview FILE [--frames a,b,c | --seq Walk]]

What she looks like is salamancer_model.py; here is how she moves. Everything heavy in her obeys one rule: slow before, fast through, still after. She
gathers herself, the blow takes two or three frames, and her weight comes to rest. Her walk goes foot by foot: the planted foot stays where it is on the
ground (`WalkStep`: how far her body goes over it in each frame), she drops onto it, holds, heaves herself over.
Facing left, y down, the origin on the ground under her hips. Drawn at 1x, exported 2x. The design of 0.75.0: previous/make_salamancer_art_0-75-0.py.

    Salamancer_Far/_Body/_Near/_Glow/_Hot.png   packed frames, the poses in SEQUENCES' order
    SalamancerRigData.cs                        where each frame lies in them; her mouth, her eye and her flesh in every frame; the walk's numbers
"""
import argparse
import math
import os
import sys
from multiprocessing import Pool

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import salamancer_model as M  # noqa: E402
from salamancer_model import FELL, HIDE, REST, Plane, Relief, filled, hide, leaf, noise, paint, pose, smooth, spline  # noqa: E402

OUT = "Content/DisposalFacility/Boss/"


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * t


def mixed(p, q, t):
    """Between two poses."""
    out = {}
    for k in REST:
        a, b = p.get(k, REST[k]), q.get(k, REST[k])
        if k == "tail":
            out[k] = tuple(lerp(u, v, t) for u, v in zip(a, b))
        elif isinstance(a, bool):
            out[k] = b if t > 0.5 else a
        else:
            out[k] = lerp(a, b, t)
    return out


def moved(p, dx=0.0, dy=0.0):
    """The body moved, the feet where they are."""
    q = dict(REST)
    q.update(p)
    for k in ("hip", "chest", "neck", "hand", "hand2"):
        q[k] = (q[k][0] + dx, q[k][1] + dy)
    return q


def tail(a=0.0, b=0.0, c=0.0, d=0.0, far=0.0):
    """Her tail at rest, its points raised by a, b, c, d; `far`: drawn out."""
    return ((30, -28 - a), (53, -13 - b), (77 + far * 0.6, -7 - c), (100 + far, -15 - d))


# ---- the poses -------------------------------------------------------------------------------------------------------------------------------------

def idle(f):
    """A long breath: her chest first, her head after it, her gills open as she draws it in."""
    chest = (0, 0, 1, 1, 1, 1, 0, 0)[f]
    neck = (0, 0, 0, 1, 1, 1, 1, 0)[f]
    c = math.cos(f / 8 * math.tau)
    return pose(chest=(-9, -68 - chest), neck=(-25, -82 - neck), hand=(-38, -46 - chest), hand2=(-34, -35 - chest), sway=0.07 * c, jaw=0.10 if f < 4 else 0.13, tail=tail(0, 0, 0, round(1.4 * c)))


STEP = 26                                                     # art px her body goes over the planted foot in one step
GONE = (0, 1, 2, 5, 9, 14, 19, 23)                            # how far of it at the start of each of the step's 8 frames: she stops on her foot, then heaves over it
LIFT = ((0, 0, 1.0), (1, 0, 1.5), (0, -3, 3.0), (-6, -8, 4.0), (-14, -13, 3.0), (-22, -14, 0.0), (-28, -10, -2.0), (-28, -4, -1.0))      # the other foot: from where it stood, up, toes down
DROP = ((1, 2, 1, 0.00), (3, 4, 4, -0.05), (3, 4, 5, -0.08), (2, 3, 4, -0.06), (0, 1, 2, -0.02), (-1, -1, 0, 0.02), (-1, -1, -1, 0.03), (0, 0, -1, 0.02))    # hips, chest, neck down; her nod


def walk(f):
    k, side = f % 8, f // 8
    hip, chest, neck, nod = DROP[k]
    lean = (0, 0, 0, 1, 2, 3, 3, 1)[k]
    planted = (-17 + GONE[k], 0.0)
    back = -17 + STEP
    dx, up, toe = LIFT[k]
    swung = (back + dx, float(up))
    near, far = (planted, swung) if side == 0 else (swung, planted)
    far = (far[0] + 5, far[1])                               # the far leg stands a little behind
    toes = (0.0, toe if up < 0 else 0.0) if side == 0 else (toe if up < 0 else 0.0, 0.0)
    s = 1 if side == 0 else -1
    swing = s * (3, 3, 2, 1, -1, -2, -3, -3)[k]
    whip = (4, 6, 4, 2, 0, -1, 0, 2)[k]
    return pose(hip=(7, -41 + hip), chest=(-10 - lean, -68 + chest), neck=(-27 - lean, -80 + neck), head=-0.12 + nod, near=near, far=far, toe=toes, hand=(-38 - lean + swing, -45 + chest), hand2=(-34 - lean - swing, -35 + chest),
                jaw=0.18 if k < 3 else 0.10, sway=0.10 * math.sin(f / 16 * math.tau * 2), tail=tail(-hip * 0.5, -s * 1, -s * 2 + whip * 0.3, s * 3 + whip))


GATHER = dict(hip=(8, -39), chest=(-5, -65), neck=(-17, -80), head=-0.30, jaw=0.05, hand=(-33, -40), hand2=(-26, -33), grip=0.9, sway=0.25, tail=tail(2, 3, 4, 2))
REAR = dict(hip=(8, -40), chest=(-2, -69), neck=(-10, -88), head=0.34, jaw=0.35, hand=(-32, -46), hand2=(-26, -37), grip=0.2, sway=0.2, tail=tail(3, 5, 8, 10))
ROAR = dict(hip=(5, -39), chest=(-17, -65), neck=(-37, -78), head=0.20, jaw=1.0, near=(-14, 0), far=(18, 0), hand=(-41, -36), hand2=(-35, -27), grip=-0.7, flare=1.0, heat=0.5, core=0.35, tail=tail(4, 9, 17, 26, -4))


def roar(f):
    """She draws in, rears, and throws it out of her; it shakes her as long as it lasts."""
    if f == 0:
        return pose(**mixed({}, GATHER, 0.9))
    if f == 1:
        return pose(**REAR)
    if f == 2:
        p = mixed(REAR, ROAR, 0.62)
        p["jaw"], p["flare"] = 0.75, 0.5
        return pose(**p)
    p = dict(ROAR)
    k = f - 3
    p["head"] = 0.20 + (0.0, 0.05, -0.02, 0.04, 0.0)[k]
    p["flare"], p["sway"] = (1.25, 0.95, 1.1, 0.9, 1.05)[k], (0.10, -0.12, 0.12, -0.10, 0.06)[k]
    return pose(**moved(p, (-2, 0, 0, 0, 0)[k], 0))


BRACE = dict(hip=(9, -36), chest=(-9, -61), neck=(-27, -70), head=-0.36, jaw=0.05, near=(-15, 0), far=(20, 0), hand=(-37, -34), hand2=(-31, -24), grip=0.8, tail=tail(-3, -1, 0, 0, 2))
DRAWN = dict(hip=(11, -38), chest=(-1, -66), neck=(-11, -83), head=0.18, jaw=0.62, near=(-15, 0), far=(20, 0), hand=(-30, -43), hand2=(-25, -34), grip=0.9, flare=0.9, tail=tail(1, 3, 8, 14, 1))


def charge(f):
    """Her plates light one after another from her tail up, then her chest, then her throat; at the end she draws all the way back (the slow motion's picture)."""
    if f < 6:
        t = f / 5
        p = mixed({}, BRACE, smooth(0.30 + 0.70 * t))
        p["lit"], p["heat"], p["core"], p["sway"] = 0.08 + 0.94 * t, 0.15 + 0.75 * t, max(0.0, (t - 0.35) / 0.65) * 0.75, -0.10 * t
        if f == 5:
            p["jaw"] = 0.24
        return pose(**p)
    p = mixed(BRACE, DRAWN, (0.55, 1.0)[f - 6])
    p["lit"], p["heat"], p["core"] = 1.0, 1.0, (0.85, 1.0)[f - 6]
    p["jaw"] = (0.40, 0.66)[f - 6]
    return pose(**p)


AIMS = (-0.24, -0.02, 0.22, 0.46, 0.70, 0.95)                 # the breath's angles, up from level


def breath(f):
    """Thrown forward over her feet, her whole body behind it."""
    k, shake = f // 2, f % 2
    a, up = AIMS[k], k / 5
    return pose(hip=(5, -37), chest=(round(-17 + 10 * up), round(-62 - 4 * up)), neck=(round(-36 + 19 * up) - shake, round(-70 - 13 * up)), head=a, jaw=1.0, lit=1.0, heat=1.0, core=1.0, near=(-17, 0), far=(22, 0),
                hand=(round(-41 + 9 * up), round(-31 - 5 * up)), hand2=(round(-36 + 9 * up), round(-21 - 6 * up)), grip=-0.7, flare=1.05, sway=0.0, tail=tail(0, 2, 4, 8, 2))


def spent(f):
    """It has taken everything out of her for a moment: her head hangs, her plates cool."""
    d = (0, 1, 1, 0)[f]
    p = dict(hip=(8, -38 + d), chest=(-11, -63 + d), neck=(-30, -69 + d), head=-0.42, jaw=(0.62, 0.55, 0.45, 0.30)[f], hand=(-36, -32 + d), hand2=(-30, -22 + d), near=(-13, 0), far=(19, 0), grip=0.2,
             lit=(0.62, 0.40, 0.22, 0.08)[f], heat=(0.8, 0.6, 0.4, 0.2)[f], core=(0.45, 0.35, 0.3, 0.2)[f], sway=0.22, tail=tail(-2, 0, 0, -2))
    return pose(**mixed(p, {}, (0, 0, 0.15, 0.55)[f]))


def spit(f):
    if f == 0:                                               # it comes up
        return pose(**{**mixed({}, GATHER, 0.7), "core": 0.4, "heat": 0.5})
    if f == 1:
        return pose(hip=(8, -40), chest=(-3, -68), neck=(-13, -85), head=0.30, jaw=0.10, core=0.8, heat=0.8, hand=(-32, -45), hand2=(-26, -36), grip=0.8, sway=0.2, tail=tail(2, 4, 6, 6))
    if f == 2:                                               # and out
        return pose(hip=(4, -39), chest=(-18, -65), neck=(-39, -75), head=0.06, jaw=1.0, core=0.9, heat=0.9, near=(-13, 0), far=(18, 0), hand=(-41, -38), hand2=(-36, -28), grip=-0.6, flare=0.8, tail=tail(3, 7, 13, 20, -2))
    return pose(chest=(-13, -66), neck=(-31, -77), head=-0.10, jaw=0.45, core=0.35, heat=0.4, hand=(-38, -42), hand2=(-33, -33), tail=tail(1, 3, 5, 7))


# the tail goes round in front of her: up behind her, over the ground towards us, out ahead, and home
WIND = (dict(chest=(-7, -67), neck=(-22, -81), head=-0.16, tail=((31, -32), (52, -28), (72, -38), (84, -58))),
        dict(hip=(9, -39), chest=(-3, -65), neck=(-17, -79), head=-0.10, tail=((31, -34), (52, -38), (68, -56), (69, -80))),
        dict(hip=(10, -37), chest=(-1, -63), neck=(-14, -77), head=-0.04, lit=0.45, heat=0.5, tail=((31, -34), (53, -42), (67, -62), (64, -88))))
FRONT = (((20, -24), (29, -13), (16, -2), (-6, 0)), ((14, -22), (2, -8), (-30, -3), (-62, -8)), ((12, -21), (-14, -9), (-52, -8), (-90, -19)), ((13, -21), (-8, -8), (-42, -4), (-76, -8)), ((18, -22), (12, -6), (-12, 0), (-38, -2)),
         ((26, -22), (36, -8), (34, 0), (18, 1)))


def sweep(f):
    if f < 3:
        return pose(**WIND[f])
    if f == 3:                                               # still, at the top of it
        return pose(**moved(WIND[2], 0, 1))
    if f == 10:
        return pose(hip=(7, -40), tail=((29, -26), (50, -10), (68, -4), (86, -3)))
    k = f - 4
    front, lean = FRONT[k], (-2, 5, 8, 7, 5, 2)[k]
    planes, points = pose(hip=(5, -38), chest=(-9 + lean, -64), neck=(-23 + lean, -78), head=0.02, jaw=(0.3, 0.8, 0.9, 0.6, 0.3, 0.2)[k], lit=0.45, heat=0.5, tail=((17, -28), (15, -22), (12, -18), (8, -15)), near=(-6, 0), far=(16, 0),
                          hand=(-34 + lean, -44), hand2=(-29 + lean, -35))
    far, body, near = planes
    whip = Plane()
    curve = [(8.0, -38.0)] + list(front)
    if 0 < k < 5:                                             # where its end has just been: a sheet of light
        swoosh(whip, *((0.02, 0.62, 17.0), (0.20, 1.0, 20.0), (0.50, 1.0, 11.0), (0.72, 1.0, 5.0))[k - 1])
    pts = spline([(*q, 0.0) for q in curve], 48)
    for n, size in enumerate((14, 17, 16, 14, 12, 10, 13)):     # her plates, up off it as it lies over the ground
        i = 8 + n * 6
        (ax, ay, _), (bx, by, _) = pts[i - 1], pts[min(48, i + 1)]
        ang = math.atan2(by - ay, bx - ax)
        nx, ny = math.sin(ang), -math.cos(ang)
        if ny > 0:
            nx, ny = -nx, -ny
        r = 9.0 - n * 1.2
        leaf(whip, (round(pts[i][0] + nx * r * 0.6), round(pts[i][1] + ny * r * 0.6)), round(math.atan2(ny, nx) / 0.16) * 0.16, size, size * 0.86, 0.75, n)
    t = Relief()
    t.tube("tail", [(*q, r, z) for q, r, z in zip(curve, (12.4, 10.8, 8.0, 5.4, 2.0), (-2.0, 9.0, 18.0, 20.0, 20.0))], steps=40)
    paint(whip, t, {"tail": hide(11, 104.0, ((30, -1.5, 4.4, 2.6), (47, -1.5, 3.8, 2.2), (62, -1.2, 3.2, 1.8), (76, -0.8, 2.6, 1.4), (89, -0.5, 2.0, 1.0)), (), 0.5, belly=0.50, side=-1, size=4.2, from_=0.52)}, HIDE, under=points["flesh"], bounce=M.BOUNCE, below=body)
    for q in [q for q in whip.px if q[1] >= 2]:
        whip.px.pop(q)
        whip.glow.pop(q, None)
        whip.core.discard(q)
    near.lay(whip)
    return planes, points


ARC = ((66, -88), (84, -52), (66, -18), (20, -3), (-38, -3), (-96, -21))        # the way the tail's end goes, from behind her to out ahead


def swoosh(pl, first, last, wide):
    """The tail's path as light (D4 rule 10): a crescent from `first` to `last` of the way, sharp and pale on its outer edge, torn on its inner one."""
    n = 460
    line = spline(ARC, n)
    done = {}
    for i in range(int(first * n), int(last * n)):
        (ax, ay), (bx, by) = line[i], line[min(n, i + 1)]
        ln = math.hypot(bx - ax, by - ay) or 1e-6
        nx, ny = (by - ay) / ln, -(bx - ax) / ln               # inwards: towards her
        if nx * (0 - ax) + ny * (-55 - ay) < 0:
            nx, ny = -nx, -ny
        u = (i / n - first) / max(1e-6, last - first)
        w = wide * max(0.0, math.sin(math.pi * min(1.0, 0.06 + 0.94 * max(0.0, u) ** 0.75))) ** 0.7
        w *= 0.80 + 0.40 * noise(i // 26, 3, 9)
        for j in range(int(w * 2) + 1):
            d = j / 2
            q = (math.floor(ax + nx * d), math.floor(ay + ny * d))
            f = d / max(1.0, w)
            done[q] = min(f, done.get(q, 9.0))
    for (x, y), f in done.items():
        if f < 0.20:
            pl.put(x, y, FELL[7], True)
        elif f < 0.46:
            pl.put(x, y, FELL[6], True)
        elif f < 0.72:
            pl.put(x, y, FELL[4], True)
        elif (x + y) % 2 == 0:
            pl.put(x, y, FELL[3], True)


def crouch(f):
    """Down onto her haunches, all of her weight wound up."""
    d = (6, 11, 14, 13)[f]
    return pose(hip=(9, -41 + d), chest=(-9, -68 + d * 1.35), neck=(-27, -80 + d * 1.45), head=0.06, hand=(-35, -40 + d * 0.9), hand2=(-30, -30 + d * 0.9), grip=0.9, near=(-13, 0), far=(18, 0), lit=0.25, heat=0.35,
                tail=tail(-4 - d * 0.3, 1, 5 + 2 * f, 10 + 5 * f))


def leap(f):
    """Off the ground: thrown out long, rising, at the top, coming down feet first with her claws up. Her origin stays under her hips."""
    if f == 0:
        return pose(hip=(7, -43), chest=(-13, -74), neck=(-30, -90), head=0.34, near=(4, 5), far=(19, 4), toe=(5, 5), hand=(-40, -47), hand2=(-36, -38), jaw=0.45, flare=0.5, tail=((25, -24), (38, -6), (48, 10), (55, 25)))
    if f == 1:
        return pose(chest=(-14, -70), neck=(-32, -84), head=0.16, near=(-2, -4), far=(12, -5), toe=(3, 3), hand=(-42, -46), hand2=(-37, -36), jaw=0.4, tail=((28, -26), (46, -12), (60, 0), (74, 8)))
    if f == 2:
        return pose(chest=(-15, -68), neck=(-34, -80), head=0.0, near=(-11, -11), far=(9, -13), toe=(-1, -1), hand=(-43, -44), hand2=(-38, -34), grip=-0.3, jaw=0.6, tail=((30, -30), (53, -27), (75, -28), (95, -38)))
    return pose(hip=(7, -41), chest=(-11, -69), neck=(-28, -82), head=-0.22, near=(-13, -1), far=(11, 1), toe=(-2, -1), hand=(-39, -43), hand2=(-34, -33), grip=-0.7, jaw=0.95, flare=0.9, lit=0.3, heat=0.4,
                tail=((29, -40), (46, -56), (58, -76), (66, -98)))


def land(f):
    """Into the floor, all the way down; still; and up again, slowly."""
    d = (17, 15, 13, 8, 3)[f]
    return pose(hip=(7, -41 + d), chest=(-13, -68 + d * 1.35), neck=(-34, -78 + d * 1.35), head=(-0.18, -0.08, -0.02, -0.06, -0.10)[f], jaw=(1.0, 0.7, 0.4, 0.2, 0.1)[f], near=(-16, 0), far=(21, 0),
                hand=(-41, -27 + d * 0.5), hand2=(-34, -18 + d * 0.4), grip=-0.4 if f < 2 else 0.3, flare=(1.2, 0.7, 0.3, 0.1, 0.0)[f],
                tail=((30, -28 + d), (53, (-14, -4, -4, -8, -11)[f]), (76, (-34, -10, -2, -4, -6)[f]), (92, (-62, -26, -6, -6, -11)[f])))


def swim(f):
    """What shows of her as she goes through the sludge: her plates, the crown of her head, her tail's tip. The surface is the ground line."""
    s = (0, 1, 1, 0)[f]
    return pose(hip=(12, 9 + s), chest=(-10, 6 + s), neck=(-26, 4 + s), head=0.0, jaw=0.0, near=(8, 44), far=(20, 44), hand=(-22, 32), hand2=(-18, 32), lit=0.4, heat=0.5, tail=((28, 9 + s), (40, 7 + s), (52, 4 + s), (62, -5 + s)))


HURT = dict(hip=(10, -38), chest=(3, -65), neck=(-5, -82), head=0.46, jaw=0.75, hand=(-27, -46), hand2=(-20, -37), grip=-0.7, near=(-7, 0), far=(17, 0), sway=0.3, tail=tail(-5, -4, 0, 4, -5))


def stagger(f):
    return pose(**mixed({}, HURT, (0.65, 1.0, 0.8, 0.4)[f]))


KNEEL = dict(hip=(9, -26), chest=(-10, -48), neck=(-28, -55), head=-0.30, near=(-12, 0), far=(20, 0), hand=(-38, -12), hand2=(-31, -10), grip=0.1, jaw=0.25, tail=((34, -17), (57, -9), (79, -5), (101, -5)))
CRY = dict(hip=(9, -27), chest=(1, -54), neck=(-7, -70), head=1.02, jaw=1.0, near=(-12, 0), far=(20, 0), hand=(-29, -28), hand2=(-22, -20), grip=-0.8, flare=1.1, tail=((34, -17), (57, -9), (79, -5), (101, -5)))


def dying(f):
    """She totters, her plates flare and go out; down on her knees; one last cry at the ceiling with everything she has; then she runs away to sludge."""
    if f < 3:
        p = mixed({}, HURT, (0.6, 1.0, 0.7)[f])
        p["lit"], p["heat"], p["core"] = (1.0, 0.0, 0.7)[f], (1.0, 0.2, 0.8)[f], (0.6, 0.0, 0.5)[f]
        return pose(**p)
    if f < 5:
        p = mixed({}, KNEEL, (0.6, 1.0)[f - 3])
        p["lit"], p["heat"] = (0.0, 0.5)[f - 3], (0.3, 0.7)[f - 3]
        return pose(**p)
    if f < 9:
        p = mixed(KNEEL, CRY, (0.5, 1.0, 1.0, 1.0)[f - 5])
        p["lit"], p["heat"], p["core"], p["sway"] = 1.0, 1.0, 1.0, (0, 0.12, -0.10, 0.12)[f - 5]
        return pose(**p)
    return melt(pose(**{**CRY, "lit": 1.0, "heat": 1.0, "core": 1.0}), (f - 8) / 8)


def melt(posed, t):
    planes, points = posed
    flat, lit = {}, {}
    for p in planes:
        flat.update(p.px)
        for q in p.px:
            lit.pop(q, None)
        lit.update(p.glow)
    out = Plane()
    fall = smooth(t)

    def slow(v, s):                                          # noise that rolls instead of jumping
        i = math.floor(v)
        f = smooth(v - i)
        return noise(i, s, 5) * (1 - f) + noise(i + 1, s, 5) * f

    for (x, y), c in sorted(flat.items(), key=lambda q: q[0][1]):
        run = 0.45 + 1.2 * slow((x + 200) / 12.0, 3)
        h = -y * (1 - fall) ** run
        spread = 1 + 0.50 * fall * (1 - min(1.0, -y / 110.0))
        x2, y2 = x * spread, -h
        green = 0.65 * slow((x + 200) / 6.0, int(y + 200) // 8) + 0.35 * noise(int(x + 200) // 2, int(y + 200) // 5, 8) < fall * 1.25
        k = 5 if slow((x + 200) / 3.0, 77) > 0.62 else 4 if slow((x + 200) / 3.0, 77) > 0.30 else 3       # it runs down in streaks
        for i in range(2 if spread > 1.1 else 1):
            out.put(round(x2) + i, round(y2), FELL[k] if green else c, green or (x, y) in lit)
    for x in range(round(-42 - 24 * fall), round(50 + 30 * fall)):          # the pool of it
        d = abs((x - 4) / (44 + 28 * fall))
        high = round(6 * fall * math.sqrt(max(0.0, 1 - d * d)))
        for j in range(high):
            out.put(x, -1 - j, FELL[6 if j >= high - 1 else 4 if (x + j) % 5 else 5], True)
    return (Plane(2), out, Plane()), points


SEQUENCES = (("Idle", idle, 8), ("Walk", walk, 16), ("Roar", roar, 8), ("Charge", charge, 8), ("Breath", breath, 12), ("Spent", spent, 4), ("Spit", spit, 4), ("Sweep", sweep, 11), ("Crouch", crouch, 4), ("Leap", leap, 4),
             ("Land", land, 5), ("Swim", swim, 4), ("Stagger", stagger, 4), ("Dying", dying, 17))
PAGE = 1024


# ---- the sheets --------------------------------------------------------------------------------------------------------------------------------------

def crop(px):
    if not px:
        return None
    xs, ys = [q[0] for q in px], [q[1] for q in px]
    x0, y0 = min(xs), min(ys)
    im = Image.new("RGBA", (max(xs) - x0 + 1, max(ys) - y0 + 1))
    for (x, y), c in px.items():
        im.putpixel((x - x0, y - y0), tuple(c) + (255,))
    return im, -x0, -y0


def pack(cells):
    """Cropped frames on shelves over as many pages as it takes, the same picture once; the table (page, x, y, w, h, origin x, origin y; game px)."""
    seen = {}
    order = sorted((k for k, c in enumerate(cells) if c), key=lambda k: (-cells[k][0].height, -cells[k][0].width, k))
    pages, spots = [], {}
    page, x, y, shelf = -1, PAGE, PAGE, 0
    for k in order:
        key = (cells[k][0].size, cells[k][0].tobytes())
        if key in seen:
            spots[k] = spots[seen[key]]
            continue
        seen[key] = k
        w, h = cells[k][0].size
        if x + w > PAGE:
            x, y, shelf = 0, y + shelf + 1, 0
        if y + h > PAGE:
            page, x, y, shelf = page + 1, 0, 0, 0
            pages.append(Image.new("RGBA", (PAGE, PAGE)))
        pages[page].paste(cells[k][0], (x, y))
        spots[k] = (page, x, y)
        x += w + 1
        shelf = max(shelf, h)
    pages = [p.crop((0, 0, p.getbbox()[2], p.getbbox()[3])) for p in pages]
    table = []
    for k, c in enumerate(cells):
        table += [spots[k][0], spots[k][1] * 2, spots[k][2] * 2, c[0].width * 2, c[0].height * 2, c[1] * 2, c[2] * 2] if c else [0] * 7
    return pages, table


def split(px, left=7, cost=260):
    """Scattered pixels as a few tight boxes rather than one loose one: cut where that saves the most, while it saves anything."""
    xs, ys = [q[0] for q in px], [q[1] for q in px]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    best, where = cost, None
    for axis, lo, hi in ((0, x0, x1), (1, y0, y1)):
        side = {}
        for q in px:
            a, b = q[axis], q[1 - axis]
            u = side.get(a)
            side[a] = (min(u[0], b), max(u[1], b)) if u else (b, b)
        for flip in (0,):
            low, high, first = {}, {}, None
            m0, m1, last = 1e9, -1e9, None
            for a in range(lo, hi + 1):                       # everything up to a
                if a in side:
                    m0, m1, last = min(m0, side[a][0]), max(m1, side[a][1]), a
                low[a] = (last - lo + 1) * (m1 - m0 + 1)
            m0, m1, last = 1e9, -1e9, None
            for a in range(hi, lo - 1, -1):                   # and from a on
                if a in side:
                    m0, m1, last = min(m0, side[a][0]), max(m1, side[a][1]), a
                high[a] = (hi - last + 1) * (m1 - m0 + 1)
            for a in range(lo, hi):
                gain = (x1 - x0 + 1) * (y1 - y0 + 1) - low[a] - high[a + 1]
                if gain > best:
                    best, where = gain, (axis, a)
    if where is None or left <= 0:
        return [px]
    axis, a = where
    one, two = {q: c for q, c in px.items() if q[axis] <= a}, {q: c for q, c in px.items() if q[axis] > a}
    return split(one, (left - 1) // 2 + (left - 1) % 2, cost) + split(two, (left - 1) // 2, cost)


def rows(values, per=21):
    return ",\n".join("\t\t\t" + ", ".join(str(v) for v in values[i:i + per]) for i in range(0, len(values), per))


def together(planes):
    out = {}
    for p in planes:
        out.update(p.px)
    return out


def one(job):
    """One frame; and what of it is another colour when its plates burn (past the meltdown they never go out), to be laid over it."""
    name, f = job
    fn = next(q[1] for q in SEQUENCES if q[0] == name)
    planes, points = fn(f)
    hot = {}
    if name not in ("Breath", "Dying"):
        M.EMBER = 0.66
        cold = together(planes)
        hot = {q: c for q, c in together(fn(f)[0]).items() if cold.get(q) != c}
        M.EMBER = 0.0
    points.pop("flesh", None)
    return name, [(p.px, p.glow, p.core) for p in planes], points, hot


def render(jobs=None):
    jobs = jobs or [(name, f) for name, _, n in SEQUENCES for f in range(n)]
    with Pool(min(10, os.cpu_count() or 4)) as pool:
        return pool.map(one, jobs, chunksize=2)


BANDS, BAND = 16, 7                                           # her hurt boxes: bands of 7 art px from the ground up


def bands(planes):
    """In each band, how far her flesh reaches to the left and to the right of the origin (game px; 0, 0: none there)."""
    out = []
    core = set().union(*(p[2] for p in planes))
    for k in range(BANDS):
        xs = sorted(x for x, y in core if -(k + 1) * BAND <= y < -k * BAND)
        out += [xs[0] * 2 + 2, xs[-1] * 2] if len(xs) > 12 else [0, 0]
    return out


def write(jobs):
    from make_facility_blocks_art import export
    layers = {"Far": [], "Body": [], "Near": [], "Glow": [], "Hot": []}
    starts = {"Glow": [0], "Hot": [0]}

    def scatter(layer, px):
        for part in split(px) if px else ():
            layers[layer].append(crop(part))
        starts[layer].append(len(layers[layer]))
    for name, planes, points, hot in jobs:
        scatter("Hot", hot)
        for k, layer in enumerate(("Far", "Body", "Near")):
            layers[layer].append(crop(planes[k][0]))
        glow = {}
        for px, lit, _ in planes:
            for q in px:
                glow.pop(q, None)
            glow.update(lit)
        scatter("Glow", glow)
    text = []
    counts = {}
    for old in os.listdir(OUT):
        if old.startswith("Salamancer") and "_Page" in old and old.endswith(".png"):
            os.remove(OUT + old)
    for layer, cells in layers.items():
        pages, table = pack(cells)
        counts[layer] = len(pages)
        for k, im in enumerate(pages):
            export(im, OUT + "Salamancer" + ("" if layer == "Body" else "_" + layer) + ("" if k == 0 else "_Page%d" % k) + ".png")
        if layer in starts:                                    # what glows is scattered over her: a few boxes a frame (DepthLayers.DrawParts)
            text.append("\t\tpublic static readonly short[] %sAt = {\n%s\n\t\t};" % (layer, rows(starts[layer], 32)))
        text.append("\t\tpublic static readonly short[] %s%s = {\n%s\n\t\t};" % (layer, "Parts" if layer in starts else "Frames", rows(table)))
    at, names = 0, []
    for name, fn, n in SEQUENCES:
        names.append("\t\tpublic const int %s = %d, %sFrames = %d;" % (name, at, name, n))
        at += n
    hurt = sum((bands(j[1]) for j in jobs), [])

    def points(key, k):
        return ", ".join(str(round(j[2][key][k] * 2)) for j in jobs)
    gone = list(GONE) + [STEP]
    src = """// <auto-generated> by art/disposalfacility/make_salamancer_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>The Salamancer's packed sheets (game px, facing left; <c>DepthLayers.DrawFrame</c>): her far limbs, her body, her near limbs (and her tail as
	/// it sweeps in front of her), what glows of them all, and what burns past the meltdown (laid over the rest). The origin is the ground under her hips.</summary>
	public static class SalamancerRigData
	{
		public const int Frames = %d;
%s
		/// <summary>Pages of each layer.</summary>
		public const int FarPages = %d, BodyPages = %d, NearPages = %d, GlowPages = %d, HotPages = %d;
		/// <summary>The breath's angles (two frames each), degrees up from level.</summary>
		public static readonly short[] Aims = { %s };
		/// <summary>How far she goes over her planted foot during each frame of a step (px): moved like this, no foot slides.</summary>
		public static readonly short[] WalkStep = { %s };
		/// <summary>In each frame, from the origin: where her breath comes out, and the way it points (degrees up from level).</summary>
		public static readonly short[] MouthX = { %s };
		public static readonly short[] MouthY = { %s };
		public static readonly short[] MouthAngle = { %s };
		/// <summary>And her eye.</summary>
		public static readonly short[] EyeX = { %s };
		public static readonly short[] EyeY = { %s };
		/// <summary>What can be hit of her: in each frame <see cref="HitBands"/> bands of <see cref="HitBandHeight"/> px from the ground up, each how far
		/// her flesh reaches to the left and to the right of the origin (0, 0: none there).</summary>
		public const int HitBands = %d, HitBandHeight = %d;
		public static readonly short[] Hit = {
%s
		};
		/// <summary>Page, x, y, width, height, origin x, origin y of each frame; of what glows and what burns, of each of its boxes (those of frame f from
		/// <c>At[f]</c> to <c>At[f + 1]</c>).</summary>
%s
	}
}
""" % (len(jobs), "\n".join(names), counts["Far"], counts["Body"], counts["Near"], counts["Glow"], counts["Hot"], ", ".join(str(round(math.degrees(a))) for a in AIMS), ", ".join(str((b - a) * 2) for a, b in zip(gone, gone[1:])),
       points("mouth", 0), points("mouth", 1), ", ".join(str(round(math.degrees(j[2]["way"]))) for j in jobs), points("eye", 0), points("eye", 1), BANDS, BAND * 2, rows(hurt, 32), "\n".join(text))
    with open(OUT + "SalamancerRigData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    print("frames", len(jobs), "pages", counts)


def sheet(jobs, path, cols=6, scale=2, hot=False):
    w, h, ox, oy = 214, 134, 98, 126
    cells = []
    for name, planes, points, burn in jobs:
        im = Image.new("RGBA", (w, h), (34, 38, 46, 255))
        for x in range(w):
            im.putpixel((x, oy), (70, 76, 90, 255))
        for px in [p[0] for p in planes] + ([burn] if hot else []):
            for (x, y), c in px.items():
                if 0 <= x + ox < w and 0 <= y + oy < h:
                    im.putpixel((x + ox, y + oy), tuple(c) + (255,))
        cells.append(im)
    r = -(-len(cells) // cols)
    out = Image.new("RGBA", (w * cols, h * r))
    for k, c in enumerate(cells):
        out.paste(c, (k % cols * w, k // cols * h))
    out.resize((out.width * scale, out.height * scale), Image.NEAREST).convert("RGB").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--frames", default="")
    ap.add_argument("--seq", default="")
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--hot", action="store_true")
    a = ap.parse_args()
    if a.preview:
        todo = [(name, f) for name, fn, n in SEQUENCES for f in range(n)]
        if a.frames:
            todo = [todo[int(v)] for v in a.frames.split(",")]
        if a.seq:
            todo = [q for q in todo if q[0] in a.seq.split(",")]
        sheet(render(todo), a.preview, a.cols, a.scale, a.hot)
        sys.exit()
    write(render())
