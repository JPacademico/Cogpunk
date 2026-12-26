"""Source for the Salamancer, the Failed Experiment (D4; 0.75.0; redrawn in 0.76.0, user: "improve the design of salamancer she should be a bit bigger and more
threatening (make her pink colars green instead so it matches). Polish some of her animations to feel impactfull (she should walk slower so it feels
heavy)"; her burp, her bite and her last charge since 0.77.0, her leap at somebody on a catwalk since 0.79.0). Run from the repo root:

    python -P art/disposalfacility/make_salamancer_art.py [--preview FILE [--frames a,b,c | --seq Walk]]

What she looks like is salamancer_model.py; here is how she moves. Everything heavy in her obeys one rule: slow before, fast through, still after. She
gathers herself, the blow takes two or three frames, and her weight comes to rest. Her walk goes foot by foot: the planted foot stays where it is on the
ground (`WalkStep`: how far her body goes over it in each frame), she drops onto it, holds, heaves herself over.
Her back plates are dark in every pose: each of the fourteen burns when the code says so (0.77.0, user: "the scale plates on her back should light up one at a
time every second"), from its own picture (`Coat.lit` in the model).
Facing left, y down, the origin on the ground under her hips. Drawn at 1x, exported 2x. Older designs: previous/.

    Salamancer(_Far/_Near/_Glow/_Hot/_Plates/_Jaw).png   packed frames, the poses in SEQUENCES' order, each as a few tight boxes
    SalamancerRigData.cs    where each box lies in them; her mouth, her grip, her eye and her flesh in every frame; the walk's numbers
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
from salamancer_model import FELL, HIDE, REST, SIZES, Coat, Relief, filled, hide, leaf, noise, paint, pose, smooth, spline  # noqa: E402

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
    """The light climbs her, belly, chest and throat; at the end she draws all the way back (the slow motion's picture)."""
    if f < 6:
        t = f / 5
        p = mixed({}, BRACE, smooth(0.30 + 0.70 * t))
        p["heat"], p["core"], p["sway"] = 0.15 + 0.75 * t, max(0.0, (t - 0.35) / 0.65) * 0.75, -0.10 * t
        if f == 5:
            p["jaw"] = 0.24
        return pose(**p)
    p = mixed(BRACE, DRAWN, (0.55, 1.0)[f - 6])
    p["heat"], p["core"] = 1.0, (0.85, 1.0)[f - 6]
    p["jaw"] = (0.40, 0.66)[f - 6]
    return pose(**p)


AIMS = (-0.24, -0.02, 0.22, 0.46, 0.70, 0.95)                 # the breath's angles, up from level


def breath(f):
    """Thrown forward over her feet, her whole body behind it."""
    k, shake = f // 2, f % 2
    a, up = AIMS[k], k / 5
    return pose(hip=(5, -37), chest=(round(-17 + 10 * up), round(-62 - 4 * up)), neck=(round(-36 + 19 * up) - shake, round(-70 - 13 * up)), head=a, jaw=1.0, heat=1.0, core=1.0, near=(-17, 0), far=(22, 0),
                hand=(round(-41 + 9 * up), round(-31 - 5 * up)), hand2=(round(-36 + 9 * up), round(-21 - 6 * up)), grip=-0.7, flare=1.05, sway=0.0, tail=tail(0, 2, 4, 8, 2))


def spent(f):
    """It has taken everything out of her for a moment: her head hangs, her plates cool."""
    d = (0, 1, 1, 0)[f]
    p = dict(hip=(8, -38 + d), chest=(-11, -63 + d), neck=(-30, -69 + d), head=-0.42, jaw=(0.62, 0.55, 0.45, 0.30)[f], hand=(-36, -32 + d), hand2=(-30, -22 + d), near=(-13, 0), far=(19, 0), grip=0.2,
             heat=(0.8, 0.6, 0.4, 0.2)[f], core=(0.45, 0.35, 0.3, 0.2)[f], sway=0.22, tail=tail(-2, 0, 0, -2))
    return pose(**mixed(p, {}, (0, 0, 0.15, 0.55)[f]))


def burp(f):
    """It comes up from very far down: her throat fills like a bullfrog's, and she lets it out: the bubble blows up at her lips (frames 3 and 4)."""
    if f == 0:
        return pose(**{**mixed({}, GATHER, 0.75), "head": -0.42, "jaw": 0.0, "core": 0.45, "heat": 0.4, "sac": 0.20})
    if f == 1:
        return pose(hip=(8, -40), chest=(-3, -67), neck=(-16, -82), head=-0.06, jaw=0.0, core=0.75, heat=0.6, sac=0.62, hand=(-31, -42), hand2=(-25, -34), grip=0.7, sway=0.12, tail=tail(1, 2, 3, 3))
    if f == 2:
        return pose(hip=(9, -40), chest=(-1, -68), neck=(-14, -85), head=0.14, jaw=0.0, core=1.0, heat=0.8, sac=1.0, hand=(-29, -43), hand2=(-23, -34), grip=0.9, sway=0.2, flare=0.4, tail=tail(2, 4, 6, 7), blink=True)
    if f == 3:
        return pose(hip=(6, -40), chest=(-12, -67), neck=(-29, -82), head=0.30, jaw=0.55, core=1.0, heat=0.8, sac=0.66, near=(-12, 0), far=(17, 0), hand=(-37, -42), hand2=(-32, -32), grip=-0.2, flare=0.7, tail=tail(3, 6, 10, 14))
    if f == 4:
        return pose(hip=(7, -40), chest=(-9, -67), neck=(-25, -83), head=0.34, jaw=0.80, core=0.9, heat=0.7, sac=0.34, near=(-12, 0), far=(17, 0), hand=(-35, -42), hand2=(-30, -32), grip=-0.4, flare=0.9, tail=tail(3, 5, 9, 12))
    return pose(chest=(-11, -66), neck=(-28, -79), head=0.02, jaw=0.34, core=0.4, heat=0.4, sac=0.10, hand=(-37, -43), hand2=(-32, -34), flare=0.3, tail=tail(1, 3, 5, 6))


COIL = dict(hip=(15, -35), chest=(6, -57), neck=(-3, -68), head=-0.16, near=(-6, 0), far=(26, 0), hand=(-22, -30), hand2=(-17, -20), grip=1.0, flare=0.5, heat=0.4, tail=((38, -26), (60, -20), (80, -24), (98, -38)))
LUNGES = (                                                    # low along the floor, level, and up at somebody over her: where her mouth goes
    dict(hip=(0, -39), chest=(-25, -49), neck=(-47, -44), head=-0.24, near=(24, -3), far=(8, 0), hand=(-51, -23), hand2=(-45, -18), tail=((25, -42), (50, -42), (75, -37), (99, -33))),
    dict(hip=(0, -41), chest=(-23, -60), neck=(-46, -66), head=-0.06, near=(22, -2), far=(6, 0), hand=(-54, -40), hand2=(-48, -30), tail=((24, -36), (48, -32), (73, -30), (98, -32))),
    dict(hip=(3, -43), chest=(-14, -76), neck=(-33, -97), head=0.32, near=(14, 0), far=(-3, 0), hand=(-46, -74), hand2=(-41, -62), tail=((26, -28), (48, -10), (72, -4), (97, -6))))


def coil(f):
    """The wind-up of her lunge: all the way back on her haunches, her jaws coming open."""
    if f == 0:
        return pose(**{**mixed({}, COIL, 0.55), "jaw": 0.16})
    p = dict(COIL)
    p["jaw"] = (0.42, 0.66)[f - 1]
    return pose(**(moved(p, 1, 1) if f == 2 else p))


def lunge(f):
    """Thrown at somebody with everything she has, mouth first; the second frame is the end of its reach."""
    p = dict(LUNGES[f // 2])
    far_out = f % 2
    p.update(jaw=1.0 if not far_out else 0.92, grip=-0.8, flare=0.5 if not far_out else 0.2, sway=0.24, heat=0.5, core=0.0)
    if far_out:
        for k, d in (("chest", (-3, 1)), ("neck", (-6, 1)), ("hand", (-3, 2)), ("hand2", (-3, 2))):
            p[k] = (p[k][0] + d[0], p[k][1] + d[1])
    return pose(**p)


def snap(f):
    """Her jaws shut, on the air or on whoever was there."""
    p = dict(LUNGES[f])
    for k, d in (("chest", (1, 1)), ("neck", (0, 2)), ("hand", (1, 1)), ("hand2", (1, 1))):
        p[k] = (p[k][0] + d[0], p[k][1] + d[1])
    p.update(jaw=0.0, grip=0.4, flare=0.0, sway=0.1, heat=0.4)
    return pose(**p)


def miss(f):
    """Nothing in them: she catches herself and stands up out of it, slowly."""
    low = dict(hip=(4, -36), chest=(-18, -52), neck=(-38, -57), head=-0.34, near=(-16, 0), far=(16, 0), hand=(-43, -26), hand2=(-37, -20), jaw=0.2, sway=0.2, tail=tail(-2, 0, 2, 4))
    return pose(**mixed(low, {}, (0.0, 0.30, 0.68)[f]))


# her leap at somebody on a catwalk (0.79.0, user: "make so salamancer lunge grab can be made higher like a jump to catch players on plataforms"): her origin stays under her hips
SQUAT = dict(hip=(13, -24), chest=(6, -44), neck=(-1, -60), head=0.52, near=(-9, 0), far=(25, 0), hand=(-24, -17), hand2=(-17, -9), grip=1.0, flare=0.6, heat=0.5, sway=0.2, tail=((36, -14), (59, -7), (81, -5), (101, -10)))
SPRINGS = (dict(hip=(9, -46), chest=(-6, -80), neck=(-19, -102), head=0.66, jaw=0.90, near=(6, 9), far=(23, 7), toe=(6, 7), hand=(-25, -55), hand2=(-18, -45), grip=0.2, flare=-0.2, tail=((23, -24), (31, -2), (36, 19), (37, 38))),
           dict(hip=(8, -45), chest=(-9, -78), neck=(-25, -100), head=0.54, jaw=1.10, near=(3, 2), far=(20, 2), toe=(5, 5), hand=(-39, -62), hand2=(-32, -50), grip=-0.4, flare=0.0, tail=((25, -25), (36, -5), (44, 14), (48, 32))),
           dict(hip=(6, -44), chest=(-14, -76), neck=(-35, -97), head=0.36, jaw=1.16, near=(-2, -5), far=(15, -4), toe=(3, 3), hand=(-54, -64), hand2=(-49, -51), grip=-0.9, flare=0.4, tail=((27, -27), (43, -12), (55, 3), (66, 17))))


def squat(f):
    """Before the leap: right down on her haunches, her eye on whoever is up there, her jaws coming open."""
    if f == 0:
        return pose(**{**mixed({}, SQUAT, 0.55), "jaw": 0.12})
    p = dict(SQUAT)
    p["jaw"] = (0.36, 0.62)[f - 1]
    return pose(**(moved(p, 1, 1) if f == 2 else p))


def spring(f):
    """Up, stretched out long, mouth first; at the top of it she reaches for them with all her neck."""
    return pose(**dict(sway=0.2, heat=0.6, **SPRINGS[f]))


def nab(f):
    """Shut, up there: on the air, or on whoever it was; then she curls up as it leaves her."""
    if f == 0:
        return pose(hip=(6, -44), chest=(-13, -74), neck=(-33, -93), head=0.30, jaw=0.0, near=(-5, -8), far=(13, -8), toe=(1, 1), hand=(-46, -58), hand2=(-41, -46), grip=0.5, flare=0.1, sway=0.1, heat=0.5, tail=((28, -29), (47, -20), (64, -12), (81, -9)))
    return pose(hip=(7, -42), chest=(-11, -71), neck=(-29, -86), head=0.12, jaw=0.0, near=(-10, -14), far=(10, -15), toe=(-1, -1), hand=(-41, -51), hand2=(-36, -40), grip=0.7, flare=0.5, sway=0.0, heat=0.5, tail=((30, -33), (52, -34), (73, -39), (92, -50)))


def drop(f):
    """And down, feet first, her tail and her gills after her, her jaws shut on what she has."""
    k = (0, 1)[f]
    return pose(hip=(7, -41), chest=(-10, -69), neck=(-27, -83 - k), head=0.02 + 0.04 * k, jaw=0.0, near=(-13, -1), far=(11, 1), toe=(-2, -1), hand=(-39, -50), hand2=(-34, -39), grip=0.6, flare=(0.9, 1.15)[f], sway=(0.05, -0.05)[f], heat=0.4,
                tail=((29, -40), (46, -57 - k), (58, -77 - 2 * k), (65 - k, -99 - 2 * k)))


def thud(f):
    """All of her weight into the floor, and up again out of it, her mouth still shut."""
    d = (18, 14, 6)[f]
    return pose(hip=(7, -41 + d), chest=(-13, -68 + d * 1.30), neck=(-33, -80 + d * 1.05), head=(0.10, 0.02, -0.04)[f], jaw=0.0, near=(-16, 0), far=(21, 0), hand=(-41, -28 + d * 0.5), hand2=(-34, -19 + d * 0.4), grip=0.1,
                flare=(1.2, 0.6, 0.2)[f], heat=0.4, tail=((30, -28 + d), (53, (-13, -4, -7)[f]), (76, (-32, -8, -3)[f]), (93, (-60, -23, -9)[f])))


# whoever she has between her teeth: up, over, down, and round again
SHAKES = (dict(neck=(-29, -86), head=0.40, chest=(-10, -69)), dict(neck=(-18, -91), head=0.86, chest=(-6, -70)), dict(neck=(-27, -85), head=0.36, chest=(-10, -68)),
          dict(neck=(-38, -72), head=-0.18, chest=(-15, -65)), dict(neck=(-38, -62), head=-0.62, chest=(-16, -62)), dict(neck=(-37, -73), head=-0.12, chest=(-14, -65)))


def shake(f):
    return pose(**{**dict(hip=(7, -39), near=(-14, 0), far=(18, 0), hand=(-36, -42 + (f in (3, 4)) * 5), hand2=(-30, -32 + (f in (3, 4)) * 5), grip=1.0, jaw=0.30, flare=(0.2, 0.7, 0.4, -0.1, -0.2, 0.1)[f], sway=(0.2, -0.1, -0.24, -0.2, 0.1, 0.24)[f],
                         heat=0.5, tail=tail(2, 4, 7 + (3, 6, 4, -2, -4, 0)[f], 10 + (5, 10, 6, -4, -8, 0)[f])), **SHAKES[f]})


def throw(f):
    """All the way back with them, round, and out of her mouth at the top of it."""
    if f == 0:
        return pose(hip=(10, -39), chest=(1, -68), neck=(-7, -88), head=0.98, jaw=0.30, near=(-13, 0), far=(20, 0), hand=(-26, -46), hand2=(-20, -37), grip=0.9, flare=0.5, sway=-0.2, heat=0.5, tail=tail(-3, -1, 2, 5))
    if f == 1:
        return pose(hip=(6, -40), chest=(-10, -71), neck=(-26, -92), head=0.60, jaw=0.34, near=(-14, 0), far=(19, 0), hand=(-36, -50), hand2=(-30, -41), grip=0.2, flare=0.7, sway=0.1, heat=0.5, tail=tail(3, 7, 12, 18))
    if f == 2:
        return pose(hip=(3, -40), chest=(-19, -68), neck=(-41, -83), head=0.26, jaw=1.0, near=(-15, 0), far=(20, 0), hand=(-44, -44), hand2=(-39, -34), grip=-0.7, flare=0.9, sway=0.24, heat=0.5, tail=tail(5, 11, 20, 30, -3))
    return pose(hip=(4, -38), chest=(-19, -62), neck=(-42, -70), head=-0.20, jaw=0.62, near=(-15, 0), far=(20, 0), hand=(-43, -36), hand2=(-38, -27), grip=-0.3, flare=0.3, sway=0.2, heat=0.4, tail=tail(3, 7, 12, 17))


# her last charge (user: "a devastating concentrated atomic laser ... upwards"): braced on all she has, her head going up until it points at the ceiling
SINK = dict(hip=(9, -36), chest=(-8, -58), neck=(-26, -62), head=-0.66, jaw=0.12, near=(-15, 0), far=(21, 0), hand=(-33, -28), hand2=(-27, -20), grip=0.3, sway=0.26, tail=tail(-4, -2, 0, -2, 2))
STAND = dict(hip=(9, -38), chest=(2, -65), neck=(-5, -84), head=1.18, jaw=0.86, near=(-17, 0), far=(23, 0), hand=(-30, -40), hand2=(-22, -30), grip=-0.6, flare=0.9, tail=tail(-2, 1, 6, 13, 0))
BLOW = dict(hip=(9, -33), chest=(5, -56), neck=(1, -74), head=1.36, jaw=1.15, near=(-20, 0), far=(27, 0), hand=(-29, -26), hand2=(-20, -17), grip=-0.9, flare=1.35, tail=tail(-6, -2, 4, 12, 3))


# 0.80.0 (user: "improve smoothness for the salamancer charging frames for the omega laser (for her movements, the laser is already perfect)"): 12 pictures were all
# she had for twelve seconds; now 82, every part of her in its own time: her hips first, her chest after them, her neck, her head and her jaw after that, the end of her
# tail last of all.
SWELL = dict(hip=(9, -41), chest=(4, -71), neck=(-2, -90), head=1.10, jaw=0.44, near=(-17, 0), far=(23, 0), hand=(-33, -52), hand2=(-25, -42), grip=0.95, flare=0.35, sway=0.26, tail=tail(2, 7, 15, 26, -3))
DROOP = dict(hip=(8, -36), chest=(-11, -60), neck=(-31, -64), head=-0.52, jaw=0.62, near=(-20, 0), far=(27, 0), hand=(-35, -26), hand2=(-29, -16), grip=0.1, sway=0.26, flare=-0.05, tail=tail(-4, -2, 0, -3, 2))
LATE = dict(hip=0.0, chest=0.22, neck=0.42, head=0.66, jaw=0.80, hand=0.50, hand2=0.62, grip=0.5, flare=0.85, sway=0.85, tail=0.40)


def keyed(t, *keys, soft=0.5):
    """A number that goes through (time, value) after (time, value), slower at each of them (`soft`: how much; all of it, and the middle of the way is a jump)."""
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if t <= b:
            k = max(0.0, (t - a) / (b - a))
            return u + (v - u) * (soft * smooth(k) + (1 - soft) * k)
    return keys[-1][1]


def follow(p, q, way, t, spread=0.34):
    """From one pose to another along `way` (time 0 to 1 -> how far), each part `LATE` of `spread` behind her hips; her feet stay where `p` has them."""
    out = {}
    for k in REST:
        a, b = p.get(k, REST[k]), q.get(k, REST[k])

        def far(late):
            return way(max(0.0, min(1.0, t * (1 + spread) - late * spread)))
        if k in ("near", "far", "toe", "blink"):
            out[k] = a
        elif k == "tail":
            out[k] = tuple(lerp(u, v, far(LATE[k] + 0.2 * i)) for i, (u, v) in enumerate(zip(a, b)))
        else:
            out[k] = lerp(a, b, far(LATE.get(k, 0.0)))
    return out


def stepping(p, foot, a, b, t):
    """A foot lifted from `a` and set down at `b`."""
    p[foot] = (lerp(a, b, smooth(t)), -4.0 * math.sin(math.pi * t) if 0 < t < 1 else 0.0)
    return p


def sink(f):
    """Everything in her goes out: she sags, her feet going wide under her, her head last and too far."""
    p = follow({}, SINK, lambda t: keyed(t, (0, 0), (0.80, 1.07), (1, 1)), (f + 1) / 7)
    stepping(p, "near", -8, -15, min(1.0, f / 2))
    stepping(p, "far", 15, 21, max(0.0, min(1.0, (f - 2) / 2)))
    return pose(**p)


def rise(f):
    """Then she lifts her head at the ceiling, in two heaves, and sets a foot down hard between them."""
    t = (f + 1) / 20
    p = follow(SINK, STAND, lambda v: keyed(v, (0, 0), (0.08, 0.02), (0.46, 0.50), (0.54, 0.49), (0.93, 1.02), (1, 1)), t, 0.26)
    p["head"] = lerp(SINK["head"], STAND["head"], keyed(t, (0, 0), (0.12, 0.0), (0.50, 0.44), (0.58, 0.47), (0.97, 1.0), (1, 1)))      # the furthest to go: evenly
    stepping(p, "near", -15, -17, max(0.0, min(1.0, (f - 7) / 3)))
    p["far"] = (21 + 2 * smooth(max(0.0, (t - 0.5) * 2)), 0.0)
    p["heat"], p["core"] = smooth(t), smooth(max(0.0, (t - 0.10) / 0.90))
    return pose(**p)


def hold(f):
    """Head up, mouth open under what gathers over it: heavy breaths, her claws closing on nothing, her tail beating. By whole pixels: she is held like this for seconds
    (D4 rule 17); the code plays them faster and faster."""
    a = f / 12 * math.tau
    p = dict(STAND)
    up = [round(1.4 * math.sin(a - late)) for late in (-0.3, 0.0, 0.5, 0.9, 1.3)]
    p["hip"], p["chest"], p["neck"] = (9, -38 - round(0.6 * math.sin(a + 0.4))), (2, -65 - up[1]), (-5, -84 - up[2])
    p["hand"], p["hand2"] = (-30 + round(1.2 * math.cos(a - 0.9)), -40 - round(2.2 * math.sin(a - 0.9))), (-22 + round(1.2 * math.cos(a - 1.4)), -30 - round(2.2 * math.sin(a - 1.4)))
    p["grip"], p["jaw"] = -0.25 + 0.45 * math.sin(a - 1.1), 0.86 + 0.05 * math.sin(a - 0.4)
    p["flare"], p["sway"] = 0.90 + 0.18 * math.sin(a - 0.8), 0.13 * math.sin(a - 0.5)
    p["tail"] = tail(-2, 1 + round(1.2 * math.sin(a - 0.6)), 6 + round(2.6 * math.sin(a - 1.3)), 13 + round(4.6 * math.sin(a - 2.0)))
    p["heat"], p["core"] = 1.0, 1.0
    return pose(**p)


def gather(f):
    """The last of it: she swells, up on her legs, her jaws closing on the light, her claws shut; the last nine while time all but stands still."""
    t = keyed(f, (-1, 0.0), (5, 0.70), (14, 1.0))
    p = follow(STAND, SWELL, lambda v: v, t, 0.22)
    p["heat"], p["core"] = 1.0, 1.0
    return pose(**p)


def burst(f):
    """And out: it slams her down."""
    p = mixed(SWELL, BLOW, (0.50, 1.14, 1.05)[f])
    p["heat"], p["core"], p["jaw"], p["flare"] = 1.0, 1.0, (1.05, 1.25, 1.18)[f], (0.8, 1.7, 1.45)[f]
    p["hip"] = (p["hip"][0], min(p["hip"][1], -31))
    return pose(**p)


def fire(f):
    """She holds on under it."""
    a = f / 8 * math.tau
    p = dict(BLOW)
    p["heat"], p["core"], p["flare"], p["sway"] = 1.0, 1.0, 1.35 + 0.16 * math.sin(2 * a), 0.13 * math.sin(a * 2 + 0.7)
    p["jaw"] = 1.17
    p["hand"], p["hand2"] = (-29 + round(math.cos(a)), -26 + round(2 * math.sin(a))), (-20 + round(math.cos(a + 1.6)), -17 + round(2 * math.sin(a + 1.6)))
    p["tail"] = tail(-6, -2 + round(1.2 * math.sin(a)), 4 + round(2.6 * math.sin(a - 0.9)), 12 + round(5 * math.sin(a - 1.8)), 3)
    return pose(**moved(p, (0, 1, 0, 1, 0, 0, 1, 0)[f], (0, 0, 1, 1, 0, 1, 0, 1)[f]))


def slump(f):
    """It leaves her: her head falls, and comes to rest swinging; two breaths; then she gets her feet back under her."""
    if f < 9:
        t = (f + 1) / 9
        p = follow(BLOW, DROOP, lambda v: keyed(v, (0, 0), (0.80, 1.05), (1, 1)), t, 0.16)
        p["head"] = lerp(BLOW["head"], DROOP["head"], keyed(t, (0, 0), (0.14, 0.05), (0.88, 1.06), (1, 1), soft=0.25))
    else:
        p = dict(DROOP)
        if f < 12:
            d = (1, 0, 1)[f - 9]
            p.update(chest=(-11, -60 + d), neck=(-31, -64 + d), hand=(-35, -26 + d), hand2=(-29, -16 + d), jaw=(0.50, 0.58, 0.46)[f - 9])
        else:
            p = follow(DROOP, {}, lambda t: keyed(t, (0, 0), (1, 1)), (f - 11) / 5.2, 0.20)
            stepping(p, "near", -20, -8, min(1.0, (f - 11) / 2))
            stepping(p, "far", 27, 15, max(0.0, min(1.0, (f - 13) / 2)))
    p["heat"], p["core"] = 1.0 - 0.8 * smooth(f / 14), 1.0 - 0.8 * smooth(f / 12)
    return pose(**p)


# the tail goes round in front of her: up behind her, over the ground towards us, out ahead, and home
WIND = (dict(chest=(-7, -67), neck=(-22, -81), head=-0.16, tail=((31, -32), (52, -28), (72, -38), (84, -58))),
        dict(hip=(9, -39), chest=(-3, -65), neck=(-17, -79), head=-0.10, tail=((31, -34), (52, -38), (68, -56), (69, -80))),
        dict(hip=(10, -37), chest=(-1, -63), neck=(-14, -77), head=-0.04, heat=0.5, tail=((31, -34), (53, -42), (67, -62), (64, -88))))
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
    planes, points = pose(hip=(5, -38), chest=(-9 + lean, -64), neck=(-23 + lean, -78), head=0.02, jaw=(0.3, 0.8, 0.9, 0.6, 0.3, 0.2)[k], heat=0.5, tail=((17, -28), (15, -22), (12, -18), (8, -15)), near=(-6, 0), far=(16, 0),
                          hand=(-34 + lean, -44), hand2=(-29 + lean, -35))
    far, body, near = planes
    whip = Coat()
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
        leaf(whip, (round(pts[i][0] + nx * r * 0.6), round(pts[i][1] + ny * r * 0.6)), round(math.atan2(ny, nx) / 0.16) * 0.16, size, size * 0.86, 0.0, n, tag=6 - n)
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
    return pose(hip=(9, -41 + d), chest=(-9, -68 + d * 1.35), neck=(-27, -80 + d * 1.45), head=0.06, hand=(-35, -40 + d * 0.9), hand2=(-30, -30 + d * 0.9), grip=0.9, near=(-13, 0), far=(18, 0), heat=0.35,
                tail=tail(-4 - d * 0.3, 1, 5 + 2 * f, 10 + 5 * f))


def leap(f):
    """Off the ground: thrown out long, rising, at the top, coming down feet first with her claws up. Her origin stays under her hips."""
    if f == 0:
        return pose(hip=(7, -43), chest=(-13, -74), neck=(-30, -90), head=0.34, near=(4, 5), far=(19, 4), toe=(5, 5), hand=(-40, -47), hand2=(-36, -38), jaw=0.45, flare=0.5, tail=((25, -24), (38, -6), (48, 10), (55, 25)))
    if f == 1:
        return pose(chest=(-14, -70), neck=(-32, -84), head=0.16, near=(-2, -4), far=(12, -5), toe=(3, 3), hand=(-42, -46), hand2=(-37, -36), jaw=0.4, tail=((28, -26), (46, -12), (60, 0), (74, 8)))
    if f == 2:
        return pose(chest=(-15, -68), neck=(-34, -80), head=0.0, near=(-11, -11), far=(9, -13), toe=(-1, -1), hand=(-43, -44), hand2=(-38, -34), grip=-0.3, jaw=0.6, tail=((30, -30), (53, -27), (75, -28), (95, -38)))
    return pose(hip=(7, -41), chest=(-11, -69), neck=(-28, -82), head=-0.22, near=(-13, -1), far=(11, 1), toe=(-2, -1), hand=(-39, -43), hand2=(-34, -33), grip=-0.7, jaw=0.95, flare=0.9, heat=0.4,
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
    return pose(hip=(12, 9 + s), chest=(-10, 6 + s), neck=(-26, 4 + s), head=0.0, jaw=0.0, near=(8, 44), far=(20, 44), hand=(-22, 32), hand2=(-18, 32), heat=0.5, tail=((28, 9 + s), (40, 7 + s), (52, 4 + s), (62, -5 + s)))


HURT = dict(hip=(10, -38), chest=(3, -65), neck=(-5, -82), head=0.46, jaw=0.75, hand=(-27, -46), hand2=(-20, -37), grip=-0.7, near=(-7, 0), far=(17, 0), sway=0.3, tail=tail(-5, -4, 0, 4, -5))


def stagger(f):
    return pose(**mixed({}, HURT, (0.65, 1.0, 0.8, 0.4)[f]))


KNEEL = dict(hip=(9, -26), chest=(-10, -48), neck=(-28, -55), head=-0.30, near=(-12, 0), far=(20, 0), hand=(-38, -12), hand2=(-31, -10), grip=0.1, jaw=0.25, tail=((34, -17), (57, -9), (79, -5), (101, -5)))
CRY = dict(hip=(9, -27), chest=(1, -54), neck=(-7, -70), head=1.02, jaw=1.0, near=(-12, 0), far=(20, 0), hand=(-29, -28), hand2=(-22, -20), grip=-0.8, flare=1.1, tail=((34, -17), (57, -9), (79, -5), (101, -5)))


def dying(f):
    """She totters, her plates flare and go out; down on her knees; one last cry at the ceiling with everything she has; then she runs away to sludge."""
    if f < 3:
        p = mixed({}, HURT, (0.6, 1.0, 0.7)[f])
        p["heat"], p["core"] = (1.0, 0.2, 0.8)[f], (0.6, 0.0, 0.5)[f]
        return pose(**p)
    if f < 5:
        p = mixed({}, KNEEL, (0.6, 1.0)[f - 3])
        p["heat"] = (0.3, 0.7)[f - 3]
        return pose(**p)
    if f < 9:
        p = mixed(KNEEL, CRY, (0.5, 1.0, 1.0, 1.0)[f - 5])
        p["heat"], p["core"], p["sway"] = 1.0, 1.0, (0, 0.12, -0.10, 0.12)[f - 5]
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
    out = Coat()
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
    return (Coat(2), out, Coat()), points


SEQUENCES = (("Idle", idle, 8), ("Walk", walk, 16), ("Roar", roar, 8), ("Charge", charge, 8), ("Breath", breath, 12), ("Spent", spent, 4), ("Burp", burp, 6), ("Sweep", sweep, 11), ("Crouch", crouch, 4), ("Leap", leap, 4),
             ("Land", land, 5), ("Swim", swim, 4), ("Stagger", stagger, 4), ("Coil", coil, 3), ("Lunge", lunge, 6), ("Snap", snap, 3), ("Miss", miss, 3), ("Shake", shake, 6), ("Throw", throw, 4), ("Sink", sink, 7), ("Rise", rise, 20),
             ("Hold", hold, 12), ("Gather", gather, 15), ("Burst", burst, 3), ("Fire", fire, 8), ("Slump", slump, 17), ("Squat", squat, 3), ("Spring", spring, 3), ("Nab", nab, 2), ("Drop", drop, 2), ("Thud", thud, 3), ("Dying", dying, 17))
LAST = ("Sink", "Rise", "Hold", "Gather", "Burst", "Fire", "Slump")      # her last charge
MELT = 9                                                      # from this frame of Dying on she is one mass: no plates of her own any more
HELD = ("Snap", "Shake", "Throw", "Nab", "Drop", "Thud")                             # what she may have somebody between her teeth in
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
    """One frame: its planes; what of it is hotter when she is charged (laid over it as her plates fill); each of her plates as it burns; her snout."""
    name, f = job
    fn = next(q[1] for q in SEQUENCES if q[0] == name)
    planes, points = fn(f)
    plates, jaw = {}, {}
    for p in planes:                                          # what a nearer plane covers isn't seen
        for q in p.px:
            plates.pop(q, None)
            jaw.pop(q, None)
        plates.update(p.lit)
        jaw.update({q: p.px[q] for q in p.jaw})
    hot = {}
    if name not in ("Breath", "Dying", *LAST):                 # those burn already
        M.HOT = 1.0
        cold = together(planes)
        hot = {q: c for q, c in together(fn(f)[0]).items() if cold.get(q) != c and q not in plates}
        M.HOT = 0.0
    points.pop("flesh", None)
    return name, [(p.px, p.glow, p.core) for p in planes], points, hot, plates, jaw if name in HELD else {}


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
    names7 = ("Far", "Body", "Near", "Glow", "Hot", "Plate", "Jaw")
    layers = {k: [] for k in names7}
    starts = {k: [0] for k in names7 if k != "Plate"}
    n_plates = len(SIZES)

    def scatter(layer, px, left=7, cost=260):
        for part in split(px, left, cost) if px else ():
            layers[layer].append(crop(part))
        starts[layer].append(len(layers[layer]))
    for name, planes, points, hot, plates, jaw in jobs:
        scatter("Hot", hot)
        for k, layer in enumerate(("Far", "Body", "Near")):
            scatter(layer, planes[k][0], 3, 900)              # what is round her is mostly air: a few boxes, not one
        glow = {}
        for px, lit, _ in planes:
            for q in px:
                glow.pop(q, None)
            glow.update(lit)
        scatter("Glow", glow)
        scatter("Jaw", jaw, 0)
        for k in range(n_plates):
            layers["Plate"].append(crop({q: c for q, (tag, c) in plates.items() if tag == k}))
    text = []
    counts, size = {}, 0
    for old in os.listdir(OUT):
        if old.startswith("Salamancer") and old.endswith(".png") and "Head_Boss" not in old and "Bar" not in old:
            os.remove(OUT + old)
    for layer, cells in layers.items():
        pages, table = pack(cells)
        counts[layer] = len(pages)
        for k, im in enumerate(pages):
            export(im, OUT + "Salamancer" + ("" if layer == "Body" else "_Plates" if layer == "Plate" else "_" + layer) + ("" if k == 0 else "_Page%d" % k) + ".png")
            size += im.width * im.height * 16
        if layer in starts:                                    # the boxes of frame f: from At[f] to At[f + 1] (DepthLayers.DrawParts)
            text.append("\t\tpublic static readonly short[] %sAt = {\n%s\n\t\t};" % (layer, rows(starts[layer], 32)))
        text.append("\t\tpublic static readonly short[] %sParts = {\n%s\n\t\t};" % (layer, rows(table)))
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
	/// <summary>The Salamancer's packed sheets (game px, facing left; <c>DepthLayers.DrawParts</c>): her far limbs, her body, her near limbs (and her tail as
	/// it sweeps in front of her), what glows of them all, what is hotter when she is charged (laid over the rest), each of her back plates as it burns, and the
	/// front of her upper jaw (over whoever is in it). The origin is the ground under her hips.</summary>
	public static class SalamancerRigData
	{
		public const int Frames = %d;
%s
		/// <summary>Her back plates, from the tail's end to the nape. <see cref="PlateParts"/> has a box for each of them in each frame (frame x Plates + plate).</summary>
		public const int Plates = %d;
		/// <summary>From this frame of her death on she is one mass, and has none.</summary>
		public const int MeltFrame = %d;
		/// <summary>Pages of each layer.</summary>
		public const int %s;
		/// <summary>The breath's angles (two frames each), degrees up from level.</summary>
		public static readonly short[] Aims = { %s };
		/// <summary>How far she goes over her planted foot during each frame of a step (px): moved like this, no foot slides.</summary>
		public static readonly short[] WalkStep = { %s };
		/// <summary>In each frame, from the origin: where her breath comes out, and the way it points (degrees up from level).</summary>
		public static readonly short[] MouthX = { %s };
		public static readonly short[] MouthY = { %s };
		public static readonly short[] MouthAngle = { %s };
		/// <summary>The end of her jaws: what she has hold of.</summary>
		public static readonly short[] GripX = { %s };
		public static readonly short[] GripY = { %s };
		/// <summary>And her eye.</summary>
		public static readonly short[] EyeX = { %s };
		public static readonly short[] EyeY = { %s };
		/// <summary>What can be hit of her: in each frame <see cref="HitBands"/> bands of <see cref="HitBandHeight"/> px from the ground up, each how far
		/// her flesh reaches to the left and to the right of the origin (0, 0: none there).</summary>
		public const int HitBands = %d, HitBandHeight = %d;
		public static readonly short[] Hit = {
%s
		};
		/// <summary>Page, x, y, width, height, origin x, origin y of each box; those of frame f from <c>At[f]</c> to <c>At[f + 1]</c>.</summary>
%s
	}
}
""" % (len(jobs), "\n".join(names), n_plates, MELT, ", ".join("%sPages = %d" % q for q in counts.items()), ", ".join(str(round(math.degrees(a))) for a in AIMS), ", ".join(str((b - a) * 2) for a, b in zip(gone, gone[1:])),
       points("mouth", 0), points("mouth", 1), ", ".join(str(round(math.degrees(j[2]["way"]))) for j in jobs), points("grip", 0), points("grip", 1), points("eye", 0), points("eye", 1), BANDS, BAND * 2, rows(hurt, 32), "\n".join(text))
    with open(OUT + "SalamancerRigData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    print("frames", len(jobs), "pages", counts, "%.1f MB of texture" % (size / 1e6))


def sheet(jobs, path, cols=6, scale=2, hot=False, plates=0):
    w, h, ox, oy = 224, 144, 108, 136
    cells = []
    for name, planes, points, burn, back, jaw in jobs:
        im = Image.new("RGBA", (w, h), (34, 38, 46, 255))
        for x in range(w):
            im.putpixel((x, oy), (70, 76, 90, 255))
        for px in [p[0] for p in planes] + ([burn] if hot else []) + [{q: c for q, (k, c) in back.items() if k < plates}]:
            for (x, y), c in px.items():
                if 0 <= x + ox < w and 0 <= y + oy < h:
                    im.putpixel((x + ox, y + oy), tuple(c) + (255,))
        gx, gy = points["grip"]
        for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) if plates < 0 else ():
            im.putpixel((max(0, min(w - 1, int(gx + i + ox))), max(0, min(h - 1, int(gy + j + oy)))), (255, 0, 255, 255))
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
    ap.add_argument("--plates", type=int, default=0)          # how many of them burn in the preview (-1: none, and where her grip is)
    a = ap.parse_args()
    if a.preview:
        todo = [(name, f) for name, fn, n in SEQUENCES for f in range(n)]
        if a.frames:
            todo = [todo[int(v)] for v in a.frames.split(",")]
        if a.seq:
            todo = [q for q in todo if q[0] in a.seq.split(",")]
        sheet(render(todo), a.preview, a.cols, a.scale, a.hot, a.plates)
        sys.exit()
    write(render())
