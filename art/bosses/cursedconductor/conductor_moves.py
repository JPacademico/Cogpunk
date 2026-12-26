"""How the Cursed Conductor moves (0.81.0): every sequence of conductor_model.py's poses, in the order `make_conductor_art.py` packs them.

Two clocks. Below the belt (`lowers`): the coat and the turbine, a loop of 16 pictures that never stops, in seven ways of standing in the wind: leant back two steps to
leant forward two (he floats into his movement, the coat streams behind him), and two in which the turbine's wash blows it wide. Above it (`uppers`): what he does.

A move is a few key poses with an ease between them (`play`); what hangs from him isn't keyed: the lantern swings on a spring from the hand that carries it and from his
lean (`hang`), the fringe of his epaulettes and the lids of his stacks come after, so nothing of him stops at once.

His face stays clear (0.81.1): a hand on its way to his cap or from it swings out beside his face, never across it, and the lantern goes aside when his jaw drops.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from conductor_model import Pose  # noqa: E402

PHASES = 16
LEANS = (-2, -1, 0, 1, 2)                                          # back .. forward (forward: the way he faces, left on the sheets)


def ease(t):
    return t * t * (3 - 2 * t)


def fast(t):                                                       # leaves at once, settles
    return 1 - (1 - t) ** 3


def slow(t):                                                       # gathers, then goes
    return t ** 2.4


def straight(t):
    return t


def mix(a, b, t):
    if a is None or b is None:
        return b if t > 0.5 else a
    if isinstance(a, tuple):
        return tuple(mix(x, y, t) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(a, str):
        return b if t >= 0.5 else a
    return a + (b - a) * t


def between(p, q, t):
    r = Pose()
    for k in p.__dict__:
        r.__dict__[k] = mix(p.__dict__[k], q.__dict__[k], t)
    return r


def play(start, *keys):
    """`keys`: (how many pictures it takes, the ease, the pose it comes to). The pictures after `start`."""
    out, p = [], start
    for n, how, q in keys:
        out += [between(p, q, how((k + 1) / n)) for k in range(n)]
        p = q
    return out


def hang(poses, loop=False, stiff=0.16, damp=0.26, give=0.9):
    """The lantern on a spring: thrown by its hand's and his own movement, a picture at a time. Its burning soul turns with the pictures."""
    s = v = 0.0
    turns = 3 if loop else 1
    n = len(poses)
    last = poses[-1] if loop else poses[0]
    before = 0.0
    for r in range(turns):
        for k, p in enumerate(poses):
            move = (p.lamp[0] - last.lamp[0]) + 0.6 * (p.lean - last.lean)
            push = move - before
            before = move
            v += -stiff * s - damp * v - give * push
            s += v
            last = p
            if r == turns - 1:
                p.swing += max(-3.4, min(3.4, s))
    for k, p in enumerate(poses):
        p.beat = k
        was = poses[k - 1] if k or loop else p
        p.fringe = max(-1, min(1, round((was.lean - p.lean) * 0.7 + (was.near[0] - p.near[0]) * 0.12)))
    return poses


# ---- below the belt -----------------------------------------------------------------------------------------------------------------------------------

def lowers():
    """Pictures (phase, lean, trail, flare): sets of PHASES, in the order the game counts them: LEANS, then half blown wide, then wide."""
    out = []
    for level in LEANS:
        out += [(k / PHASES, -1.6 * -level * 0.9, 2.7 * level, 0.35 * abs(level), k) for k in range(PHASES)]
    for flare in (1.7, 3.4):
        out += [(k / PHASES, 0.0, 0.0, flare, k) for k in range(PHASES)]
    return out


# ---- above it -----------------------------------------------------------------------------------------------------------------------------------------

REST = Pose()
BLOW = Pose(near=(-11, -53), elbow=(-23, -46), near_kind="mouth", head=(1, -1), tilt=2, opened=1, heat=1.0, lids=(4, 4), press=1.0, lean=1.6, breath=1)
MID = Pose(near=(-17, -46), elbow=(-24, -48), near_kind="low", head=(0, 0), tilt=0, heat=0.5, lids=(1, 0), press=0.5, lean=0.4)


def idle(level):
    out = []
    for k in range(PHASES):
        a = math.tau * k / PHASES
        rise = 0.5 - 0.5 * math.cos(a)                              # a breath
        late = 0.5 - 0.5 * math.cos(a - 0.9)
        p = Pose(lean=-1.5 * level, breath=round(rise), head=(-0.35 * level, 0), tilt=-0.6 * level, heat=0.25 + 0.28 * late, press=0.25 + 0.12 * math.sin(a),
                 near=(-18 + 0.7 * level, -35 - round(late)), lamp=(3 - 1.0 * level + (level < -1), -46 - round(late) + (level < -1)), swing=1.1 * math.sin(a + 0.6) + 1.05 * level,
                 lids=(1 if k in (4, 5) else 0, 1 if k in (12, 13) else 0), beat=k, fringe=1 if level > 0 and k % 8 < 4 else 0)
        out.append(p)
    return out


def turn():
    """From the side he faces to his front: the lantern passes to the middle, where it is in both hands; the game mirrors him there and plays it back."""
    return hang(play(REST, (1, straight, REST.but(near=(-15, -38), lamp=(2.6, -46), head=(0.6, 0), breath=0)),
                     (1, straight, REST.but(near=(-10, -43), near_kind="fist", lamp=(1.8, -47), head=(1.6, 0), breath=1)),
                     (1, straight, REST.but(near=(-5, -46), near_kind="fist", lamp=(0.8, -47), head=(0, 0), front=True, breath=1)),
                     (1, straight, REST.but(near=(-4, -46), near_kind="fist", lamp=(0, -47), head=(0, 0), front=True, breath=1))))


def lift():
    """The whistle to his mouth: the arm swings out, up and in; he draws breath."""
    out = play(REST, (2, slow, REST.but(near=(-21, -37), elbow=(-24, -46), lean=-0.6, head=(-1, 1), tilt=-1, heat=0.2)),
               (3, straight, REST.but(near=(-25, -50), elbow=(-26, -49), lean=0.4, head=(0, 0), heat=0.3, breath=1)),
               (2, fast, BLOW.but(near=(-13, -55), heat=0.5, lids=(0, 0), press=0.6, lean=2.4, head=(2, -1), tilt=3, opened=0, breath=2)))
    for k, p in enumerate(out):
        p.near_kind = "low" if k < 4 else "mouth"
    return hang(out)


def blow():
    """The shriek: he shakes with it, the lids clap, the soul in the lantern cries."""
    out = []
    for k in range(8):
        a = math.tau * k / 8
        j = k // 2 % 2                                              # he trembles: a pixel, every other picture, never all of him at once
        out.append(BLOW.but(near=(-11, -53 - j), head=(1 + j, -1), heat=0.93 + 0.07 * math.sin(a), lids=(4 + 2 * math.sin(a), 4 + 2 * math.sin(a + 2.1)),
                            press=0.95 + 0.05 * j, power=0.8, cap_off=(0, -1 if k in (4, 5) else 0)))
    return hang(out, loop=True)


def gasp():
    """Between two shrieks: a breath, head thrown back."""
    end = BLOW.but(near=(-13, -55), heat=0.35, lids=(0, 0), press=0.55, lean=2.8, head=(2, -1), tilt=3, opened=0, breath=2)
    return hang(play(BLOW, (3, ease, end), (3, fast, BLOW.but(lean=0.4, head=(-1, 1), tilt=0, breath=0, opened=2))))


def drop():
    """The whistle down again; the arm falls past its place and comes back."""
    out = play(BLOW, (3, ease, REST.but(near=(-24, -48), elbow=(-26, -50), lean=0.6, heat=0.6, lids=(2, 1), press=0.6)),
               (3, fast, REST.but(near=(-20, -33), lean=-0.7, head=(-1, 1), tilt=-1, heat=0.4)), (2, ease, REST))
    for k, p in enumerate(out):
        p.near_kind = "mouth" if k < 1 else "low"
    return hang(out)


POINTS = Pose(near=(-33, -57), near_kind="point", near_side=-1, lean=-2.6, head=(-2, 1), tilt=-2, opened=4, heat=1.0, lids=(2, 2), press=0.8, breath=0)


def wind():
    """Before the arm goes out: it is drawn across him, he leans away."""
    out = play(BLOW, (2, ease, BLOW.but(near=(-14, -46), elbow=(-24, -44), opened=0, heat=0.6, lean=2.2)),
               (3, fast, REST.but(near=(-4, -48), elbow=(-19, -43), near_kind="fist", lean=3.4, head=(2, 0), tilt=3, heat=0.5, breath=1, press=0.7)),
               (1, straight, REST.but(near=(-3, -48), elbow=(-18, -43), near_kind="fist", lean=3.8, head=(3, 0), tilt=3, heat=0.6, breath=1, press=0.7)))
    for k, p in enumerate(out):
        p.near_kind = "mouth" if k < 1 else "fist"
    return hang(out)


def throw():
    """The arm goes out, too far, and settles; he shouts."""
    start = wind()[-1]
    out = play(start.but(swing=0.0), (1, straight, POINTS.but(near=(-20, -58), elbow=(-24, -53), lean=0.4, opened=2, head=(0, 0), tilt=0)),
               (1, straight, POINTS.but(near=(-34, -58), lean=-3.6, head=(-3, 2), tilt=-3, opened=5)), (2, ease, POINTS.but(near=(-33, -56), lean=-2.2)), (1, straight, POINTS))
    for p in out:
        p.near_kind = "point"
    return hang(out)


def points():
    """Held out while the train sets off; the hand trembles, he goes on shouting."""
    return hang([POINTS.but(near=(-33, -57 + k // 2 % 2), opened=4 - (k in (2, 3)), heat=0.95 + 0.05 * math.sin(math.tau * k / 6), lids=(2 + math.sin(math.tau * k / 6), 2 - math.sin(math.tau * k / 6)))
                 for k in range(6)], loop=True)


def back():
    """The arm comes home."""
    out = play(POINTS, (2, slow, POINTS.but(near=(-30, -52), lean=-1.6, opened=1, heat=0.6)), (3, straight, REST.but(near=(-22, -36), lean=0.6, heat=0.4, near_side=1)),
               (3, ease, REST))
    for k, p in enumerate(out):
        p.near_kind = "point" if k < 2 else "low"
        if k >= 2:
            p.near_side = 1
    return hang(out)


def tip():
    """His entrance: hand to the visor, the cap off with a flourish, fire standing out of his open skull; a bow; the cap back on, pulled down over his eyes."""
    hold = REST.but(near=(-15, -74), elbow=(-24, -64), near_kind="visor", head=(0, 0), lean=0.3)
    off = REST.but(near=(-24, -72), elbow=(-24, -60), near_kind="cap", cap=False, cap_turn=-0.25, heat=1.0, lean=0.8, head=(1, 0), tilt=1, lids=(3, 3), press=0.9, breath=1)
    out_ = off.but(near=(-33, -56), elbow=None, near_side=-1, cap_turn=0.55, lean=0.2)
    bow = out_.but(near=(-26, -44), elbow=(-24, -50), cap_turn=0.95, head=(0, 7), tilt=-4, lean=-2.6, breath=-2, lamp=(1, -43), heat=0.8, lids=(0, 0))
    aside = off.but(near=(-30, -66), elbow=None, near_side=-1, cap_turn=-0.15, lean=0.6)
    up = off.but(near=(-25, -72), cap_turn=-0.2, lids=(1, 1), heat=0.7)
    back = [out_.but(near=near, cap_turn=turn, head=head, lean=lean, tilt=tilt, breath=breath, lids=(1, 1), heat=0.75)
            for near, turn, head, lean, tilt, breath in (((-31, -52), 0.62, (0, 6), -1.9, -3, -1), ((-34, -60), 0.22, (0, 3), -0.8, -1, 0), ((-31, -67), -0.12, (1, 1), 0.2, 0, 1))]
    pull = hold.but(near=(-15, -72), head=(-1, 2), tilt=-2, eyes=1.0, heat=0.9, opened=1, lean=-1.2)
    keys = ((2, slow, REST.but(near=(-21, -38), lean=-0.5)), (3, straight, REST.but(near=(-23, -58), elbow=(-27, -52), lean=0.2)), (2, fast, hold), (1, straight, hold),
            (3, slow, off), (1, straight, aside), (2, ease, out_), (5, ease, bow), (4, ease, bow.but(head=(0, 8))), *((1, straight, q) for q in back), (1, straight, up),
            (2, straight, hold), (2, fast, pull), (2, ease, pull.but(near=(-15, -73))), (2, ease, REST.but(near=(-26, -59), elbow=(-27, -51), lean=-0.3)), (3, ease, REST))
    out = play(REST, *keys)
    a, b = 8, 8 + 3 + 3 + 5 + 4 + 4
    for k, p in enumerate(out):
        p.cap = not a <= k < b
        p.near_kind = "low" if k < 3 else "fist" if k < 5 else "visor" if k < a else "cap" if k < b else "visor" if k < b + 6 else "fist" if k < b + 9 else "low"
    return hang(out)


def burst():
    """Half his life gone: he folds, then is torn open by it: fire out of jaw and stacks."""
    fold = REST.but(near=(-14, -40), elbow=(-22, -46), lean=-2.6, head=(0, 5), tilt=-3, breath=-2, heat=0.1, eyes=1.0, lamp=(1, -43))
    wide = REST.but(near=(-27, -46), elbow=(-25, -56), lean=2.8, head=(3, -2), tilt=4, opened=6, heat=1.0, lids=(6, 6), press=1.0, breath=2, lamp=(14, -46), power=1.0)
    out = play(REST, (4, ease, fold), (1, straight, fold.but(head=(0, 6))), (3, ease, wide.but(lean=3.6)))
    out += [wide.but(head=(3 + k // 2 % 2, -2), lids=(5 + math.sin(k * 1.05), 5 + math.sin(k * 1.05 + 2.1)), lean=2.8) for k in range(6)]
    out += play(wide, (3, ease, REST.but(lean=-0.8, head=(-1, 1), heat=0.7, lids=(2, 1), near=(-20, -34))), (3, ease, REST))
    for p in out:
        p.near_kind = "low"
    return hang(out)


def fall():
    """Beaten: struck back, then everything lets go."""
    hit = REST.but(near=(-24, -41), elbow=(-25, -50), lean=3.6, head=(3, -1), tilt=4, opened=5, heat=1.0, lids=(6, 5), press=1.0, breath=1, lamp=(13, -45))
    limp = REST.but(near=(-17, -31), lean=-2.2, head=(0, 6), tilt=-4, opened=3, heat=0.08, eyes=0.3, breath=-3, lamp=(6, -40), press=0.0)
    out = play(REST, (2, fast, hit), (3, ease, hit.but(lean=1.6, head=(1, 1), tilt=1, opened=3, heat=0.6, lids=(2, 2))), (3, ease, hit.but(lean=2.4, head=(2, 0), tilt=2, opened=3, heat=0.6, lids=(2, 1))),
               (8, ease, limp), (3, ease, limp.but(head=(0, 5), breath=-2)), (3, ease, limp))
    for k, p in enumerate(out):
        p.near_kind = "low"
        p.eyes = 1.0 if k < 7 else max(0.3, p.eyes)
    return hang(out)


LIMP = Pose(near=(-17, -31), lean=-2.2, head=(0, 6), tilt=-4, opened=3, heat=0.0, eyes=0.0, breath=-3, lamp=(6, -40), press=0.0, dead=True)


def limp():
    """The lantern is out. Only the coat still moves, and what hangs."""
    return hang([LIMP.but(lamp=(6 + 0.4 * math.sin(math.tau * k / 8), -40), swing=1.2 * math.sin(math.tau * k / 8), head=(0, 6 + (k in (3, 4, 5)))) for k in range(8)], loop=True)


def salute():
    """Far off, the last train whistles. His eyes light again; he straightens, and his hand goes to his cap."""
    hear = LIMP.but(eyes=0.4, head=(0, 4), heat=0.15)
    look = REST.but(eyes=1.0, head=(0, 0), tilt=0, heat=0.4, near=(-18, -36), lean=0.0, breath=0, dead=False)
    hand = REST.but(near=(-15, -73), elbow=(-26, -62), near_kind="visor", head=(0, -1), tilt=1, lean=0.8, breath=2, heat=0.7, lids=(2, 2), press=0.8, power=0.5)
    out = play(LIMP, (2, ease, hear), (4, ease, look), (2, straight, look.but(near=(-24, -52), elbow=(-28, -54), breath=1)), (2, fast, hand.but(near=(-15, -75))), (2, ease, hand))
    for k, p in enumerate(out):
        p.near_kind = "low" if k < 6 else "fist" if k < 8 else "visor"
        p.dead = k < 3
    return hang(out)


SEQUENCES = ([("Idle%d" % k, lambda level=level: idle(level)) for k, level in enumerate(LEANS)]
             + [(f.__name__.capitalize(), f) for f in (turn, lift, blow, gasp, drop, wind, throw, points, back, tip, burst, fall, limp, salute)])


def uppers():
    """[(name, [Pose, ...]), ...]"""
    return [(name, make()) for name, make in SEQUENCES]
