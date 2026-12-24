"""Bezorro's moves (D4), 0.70.0: every frame of his sheets as a pose of bezorro_model.py, in the order the sheets hold them.

His basic cuts are draws, from the scabbard up (user, 2026-12-16: "basic slashes have to come from his sheated sword in a diagonal bottom ->
up motion"): the steep one stretches him to his full height, the flat one throws him into a lunge; between two of them the blade goes home.
The timings beside the names are the ticks Bezorro.BodyFrame (C#) gives them.
"""
import math

from bezorro_model import Pose, Rig, U, lerp

REST = dict(hip=(0, -28), far=(-9, 0, 0), near=(9, 0, 0), out=0.27)


def smooth(t):
    return t * t * (3 - 2 * t)


def pose(name, base=None, **over):
    d = dict(REST)
    if base is not None:
        d = {k: v for k, v in base.__dict__.items() if k != "name"}
    d.update(over)
    return Pose(name, **d)


NUMBERS = ("hip", "lean", "bow", "nod", "far", "near", "blade", "scab", "plates", "cloth", "out", "head", "steel")


def tween(name, a, b, t, **over):
    """Between two poses: the numbers part of the way, the rest from the nearer one."""
    d = {k: v for k, v in (b if t >= 0.5 else a).__dict__.items() if k != "name"}
    for k in NUMBERS:
        x, y = getattr(a, k), getattr(b, k)
        if x is None or y is None:
            continue
        d[k] = tuple(lerp(p, q, t) for p, q in zip(x, y)) if isinstance(x, tuple) else lerp(x, y, t)
    if a.hand != "hilt" or b.hand != "hilt":
        if a.hand[0] == "arm" and b.hand[0] == "arm":
            d["hand"] = ("arm", lerp(a.hand[1], b.hand[1], t), lerp(a.hand[2], b.hand[2], t))
        elif (a.blade is None) == (b.blade is None):
            p, q = Rig(a).hand, Rig(b).hand
            d["hand"] = (lerp(p[0], q[0], t), lerp(p[1], q[1], t))
    d.update(over)
    return Pose(name, **d)


# ---- standing, walking, flying --------------------------------------------------------------------------------------------------------------------

IDLE = []                                                      # 8 frames, 8 ticks each: a breath; what hangs follows a frame late
for k in range(8):
    down = (0, 0, 1, 1, 1, 1, 0, 0)                            # in drawn pixels, as every small move here (U)
    late = down[(k - 1) % 8] - down[k]
    IDLE.append(pose("idle%d" % k, hip=(0, -28 + down[k] * U), head=(0, late * U), sag=late * U, sway=(0, 0, 0, 1, 1, 1, 1, 0)[k] * U))

STEP = 3                                                       # art px a planted foot slides back a frame
WALK = []                                                      # 8 frames, one every 6 game px
for k in range(8):
    def foot(i, x):
        i %= 8
        if i <= 4:
            return x + (i - 2) * STEP * U, 0, 0
        return x + (5, -3, -9)[i - 5], (4, 5, 2)[i - 5], (28, 4, -14)[i - 5]
    bob = (1, 0, -1, 0)[k % 4]
    WALK.append(pose("walk%d" % k, hip=(-1, -27 + bob * U), lean=6, nod=-4, far=foot(k, -3), near=foot(k + 4, 4), twist=(1, 1, 0, 0, -1, -1, 0, 0)[k] * U, sag=-(1, 0, -1, 0)[(k - 1) % 4] * U,
                     cloth=9, sway=(0, 1, 1, 0)[k % 4] * U))

HOVER = []                                                     # 6 frames: hanging from his wings, the legs trailing
for k in range(6):
    a = 2 * math.pi * k / 6
    y = round(1.2 * math.sin(a)) * U
    HOVER.append(pose("hover%d" % k, hip=(0, -36 + y), lean=14, nod=-10, far=(-5 + round(1.5 * math.sin(a - 1.2)), 9 - y, 30), near=(13 + round(1.5 * math.sin(a - 1.6)), 8 - y, 38), plates=4 + 3 * math.sin(a - 1.0),
                      cloth=16 + 6 * math.sin(a - 1.4)))

AIRDASH = [pose("airdash0", hip=(-1, -36), lean=30, bow=4, nod=-18, far=(8, 8, 48), near=(18, 12, 60), plates=16, cloth=40, eye=2),
           pose("airdash1", hip=(-3, -36), lean=44, bow=6, nod=-28, far=(15, 13, 66), near=(23, 18, 76), plates=26, cloth=66, eye=2),
           pose("airdash2", hip=(-3, -36), lean=44, bow=6, nod=-28, far=(16, 12, 68), near=(22, 19, 74), plates=22, cloth=74, eye=2)]
JUMP = [pose("jump0", hip=(-1, -33), lean=10, nod=-14, far=(-10, 9, 20), near=(9, 3, 40), plates=-8, cloth=-8),
        pose("jump1", hip=(0, -34), lean=4, nod=4, far=(-9, 6, 24), near=(12, 8, 30), plates=14, cloth=26)]

# ---- the draw stance and the two cuts ---------------------------------------------------------------------------------------------------------------

COIL = pose("coil", hip=(4, -19), lean=27, bow=8, nod=-16, far=(-16, 0, 0), near=(18, 0, 0), plates=5, cloth=6, eye=2, out=0.06, scab=4)
CROUCH = [pose("crouch0", COIL), pose("crouch1", COIL, sag=U, out=0.09), pose("crouch2", COIL, hip=(4, -19 + U), head=(0, -U), out=0.12), pose("crouch3", COIL, hip=(4, -19 + U), sag=-U, out=0.09)]
TOCOIL = [tween("tocoil0", pose("rest"), COIL, 0.35, eye=1, plates=-4), tween("tocoil1", pose("rest"), COIL, 0.8, plates=-2)]
LOOSE = pose("loose", COIL, hip=(1, -19), lean=24, out=0.55, eye=2, plates=-6, cloth=2, scab=14)             # the blade leaving the scabbard

STEEP = [pose("steep0", hip=(-3, -20), lean=20, bow=4, nod=-12, far=(-17, 0, 0), near=(18, 0, 0), hand=("arm", -66, 16), blade=-68, off="sheath", scab=16, plates=-8, cloth=4, eye=2, steel=0.62),
         pose("steep1", hip=(-6, -25), lean=8, bow=-2, nod=-10, far=(-17, 0, 0), near=(17, 0, -8), hand=("arm", -4, 19.5), blade=-2, off="sheath", scab=18, plates=6, cloth=20, eye=2),
         pose("steep2", hip=(-7, -30), lean=-5, bow=-8, nod=-12, far=(-16, 0, 0), near=(15, 0, -16), hand=("arm", 66, 19.5), blade=76, off="sheath", scab=16, plates=20, cloth=30, eye=1),
         pose("steep3", hip=(-7, -30), lean=-8, bow=-9, nod=-10, far=(-16, 0, 0), near=(14, 0, -16), hand=("arm", 80, 19), blade=98, off="sheath", scab=12, plates=8, cloth=14, eye=1),
         pose("steep4", hip=(-5, -28), lean=-5, bow=-6, nod=-6, far=(-15, 0, 0), near=(14, 0, -6), hand=("arm", 82, 18), blade=104, off="sheath", scab=8, plates=-4, cloth=2, eye=1)]
FLAT = [pose("flat0", hip=(-5, -19), lean=24, bow=6, nod=-14, far=(-20, 0, 0), near=(19, 0, 0), hand=("arm", -56, 16), blade=-58, off="sheath", scab=16, plates=-8, cloth=8, eye=2, steel=0.62),
        pose("flat1", hip=(-10, -17), lean=28, bow=6, nod=-18, far=(-26, 0, 0), near=(20, 0, -10), hand=("arm", -24, 19.5), blade=-14, off="sheath", scab=20, plates=8, cloth=34, eye=2),
        pose("flat2", hip=(-13, -17), lean=26, bow=2, nod=-20, far=(-28, 0, 0), near=(20, 0, -18), hand=("arm", 6, 19.8), blade=22, off="sheath", scab=18, plates=24, cloth=54, eye=1),
        pose("flat3", hip=(-13, -17), lean=23, bow=0, nod=-18, far=(-28, 0, 0), near=(20, 0, -18), hand=("arm", 12, 19.4), blade=32, off="sheath", scab=14, plates=12, cloth=34, eye=1),
        pose("flat4", hip=(-12, -18), lean=20, bow=0, nod=-14, far=(-27, 0, 0), near=(19, 0, -12), hand=("arm", 10, 18.6), blade=35, off="sheath", scab=10, plates=0, cloth=14, eye=1)]

# the blade home: round over his head's front and down to the scabbard's mouth, then in
HOME = [pose("home0", hip=(-4, -23), lean=8, bow=2, nod=4, far=(-15, 0, 0), near=(15, 0, 0), hand=("arm", 8, 15), blade=128, off="sheath", scab=10, plates=-6, cloth=2),
        pose("home1", hip=(0, -21), lean=16, bow=4, nod=4, far=(-15, 0, 0), near=(16, 0, 0), hand=("arm", -30, 18.5), blade=188, off="sheath", scab=8, plates=-2, cloth=4),
        pose("home2", hip=(2, -20), lean=20, bow=6, nod=-2, far=(-15, 0, 0), near=(17, 0, 0), out=0.44, scab=6, plates=2, cloth=6)]
NOTO = [pose("noto0", hip=(-6, -20), lean=16, bow=2, nod=0, far=(-22, 0, 0), near=(17, 0, 0), hand=("arm", -34, 18.5), blade=-52, off="sheath", scab=8, plates=10, cloth=10),      # the flick
        pose("noto1", hip=(-5, -21), lean=12, bow=2, nod=6, far=(-20, 0, 0), near=(16, 0, 0), hand=("arm", 6, 15.5), blade=132, off="sheath", scab=10, plates=-4, cloth=4),
        pose("noto2", hip=(-3, -23), lean=10, bow=4, nod=12, far=(-16, 0, 0), near=(14, 0, 0), hand=("arm", -26, 18.5), blade=190, off="sheath", scab=8, plates=-2, cloth=2),
        pose("noto3", hip=(-2, -24), lean=9, bow=4, nod=14, far=(-13, 0, 0), near=(12, 0, 0), out=0.46, scab=4),
        pose("noto4", hip=(-1, -26), lean=6, bow=2, nod=12, far=(-11, 0, 0), near=(10, 0, 0), out=0.18, scab=0),
        pose("noto5", hip=(0, -27), lean=2, bow=0, nod=8, far=(-9, 0, 0), near=(9, 0, 0), out=0.0, scab=-3, sag=1)]

# ---- the parry ----------------------------------------------------------------------------------------------------------------------------------------

GUARDED = pose("guard", hip=(2, -25), lean=-2, bow=2, nod=-4, far=(-13, 0, 0), near=(14, 0, 0), hand=("arm", -40, 14), blade=62, both=True, plates=2, cloth=2, eye=2, scab=-2)
RAISE = [pose("raise0", COIL, hip=(1, -23), lean=14, bow=4, out=0.5, scab=12, plates=-6),
         pose("raise1", hip=(-2, -24), lean=6, bow=0, nod=-8, far=(-14, 0, 0), near=(14, 0, 0), hand=("arm", -20, 19), blade=-6, off="sheath", scab=14, plates=4, cloth=16, eye=2),
         pose("raise2", GUARDED, hip=(1, -26), hand=("arm", -14, 16), blade=84, plates=10, cloth=14)]
GUARD = [pose("guard0", GUARDED), pose("guard1", GUARDED, sag=U), pose("guard2", GUARDED, hip=(2, -25 + U), head=(0, -U)), pose("guard3", GUARDED, hip=(2, -25 + U), sag=-U)]
CLASH = [pose("clash0", GUARDED, hip=(6, -24), lean=-12, bow=-4, nod=6, hand=("arm", -16, 13), blade=96, plates=18, cloth=-22, near=(18, 0, 0), eye=2),
         pose("clash1", GUARDED, hip=(5, -23), lean=-6, bow=0, nod=0, hand=("arm", -24, 14), blade=80, plates=-6, cloth=-6, near=(18, 0, 0), eye=2)]

# ---- the thrust, the hold after a blink ------------------------------------------------------------------------------------------------------------------

THRUST = [pose("thrust0", hip=(-4, -32), lean=36, bow=6, nod=-24, far=(-4, 7, 40), near=(20, 7, 56), hand=("arm", -14, 16), blade=0, off=(8, -46), plates=14, cloth=40, eye=2),
          pose("thrust1", hip=(-6, -32), lean=48, bow=6, nod=-32, far=(15, 11, 70), near=(25, 13, 78), hand=("arm", 2, 19.8), blade=2, off=(8, -40), plates=28, cloth=72, eye=2),
          pose("thrust2", hip=(-6, -32), lean=48, bow=6, nod=-32, far=(16, 10, 72), near=(24, 14, 76), hand=("arm", 2, 19.8), blade=2, off=(8, -40), plates=24, cloth=80, eye=2)]
HOLD = [pose("hold0", hip=(-9, -17), lean=32, bow=8, nod=-22, far=(-25, 0, 0), near=(22, 0, -14), hand=("arm", -8, 19.8), blade=0, off=(14, -34), plates=26, cloth=64, eye=2),
        pose("hold1", hip=(-9, -16), lean=33, bow=8, nod=-20, far=(-25, 0, 0), near=(22, 0, -14), hand=("arm", -14, 19.6), blade=-8, off=(13, -32), plates=12, cloth=36, eye=1),
        pose("hold2", hip=(-9, -16), lean=33, bow=9, nod=-14, far=(-25, 0, 0), near=(22, 0, -10), hand=("arm", -18, 19.4), blade=-12, off=(12, -30), plates=2, cloth=14, eye=1),
        pose("hold3", hip=(-9, -16), lean=33, bow=10, nod=-8, far=(-25, 0, 0), near=(22, 0, -8), hand=("arm", -19, 19.4), blade=-13, off=(12, -30), plates=-2, cloth=4, eye=1)]

# ---- the charge ------------------------------------------------------------------------------------------------------------------------------------------

HIGH = pose("high", hip=(3, -22), lean=-2, bow=6, nod=8, far=(-17, 0, 0), near=(19, 0, 0), hand=(-18, -48), blade=93, both=True, plates=-6, cloth=24, eye=2, scab=-4)      # upright before
LIFT = [pose("lift0", hip=(0, -24), lean=6, bow=2, nod=2, far=(-14, 0, 0), near=(15, 0, 0), hand=("arm", -26, 17), blade=14, both=False, off="sheath", scab=8, plates=6, cloth=8),   # his face
        pose("lift1", hip=(2, -25), lean=-6, bow=-2, nod=-6, far=(-16, 0, 0), near=(18, 0, 0), hand=("arm", 8, 15), blade=74, both=True, plates=-14, cloth=-10, eye=2)]
CHARGE = [pose("charge0", HIGH), pose("charge1", HIGH, hip=(3 + U, -22 - U), cloth=34, sag=-U), pose("charge2", HIGH, cloth=44, sag=-U), pose("charge3", HIGH, hip=(3 + U, -22 - U), cloth=34, sag=-U)]
LEAN = [pose("lean0", hip=(5, -18), lean=22, bow=6, nod=-14, far=(-15, 0, 0), near=(21, 0, 0), hand=("arm", 128, 16), blade=164, both=True, plates=-10, cloth=6, eye=2),
        pose("lean1", hip=(6, -17), lean=28, bow=8, nod=-18, far=(-15, 0, 0), near=(22, 0, 0), hand=("arm", 134, 15), blade=170, both=True, plates=-6, cloth=2, eye=2)]

# ---- stunned: hanging on the planted sword ---------------------------------------------------------------------------------------------------------------------

DAZED = pose("dazed", hip=(5, -21), lean=26, bow=16, nod=14, far=(-12, 0, 0), near=(19, 0, 0), hand=(-19, -39), blade=-90, both=True, plates=-10, cloth=2, eye=0, scab=-6)
REEL = [pose("reel0", hip=(6, -25), lean=-16, bow=-10, nod=-20, far=(-10, 2, -20), near=(17, 0, 0), hand=("arm", 40, 18), blade=118, off=(22, -44), plates=24, cloth=-28, eye=0),
        pose("reel1", hip=(7, -23), lean=4, bow=2, nod=10, far=(-11, 0, 0), near=(20, 0, 0), hand=("arm", -30, 17), blade=-58, off=(20, -36), plates=-12, cloth=10, eye=0)]
STUN = []
for k in range(6):
    a = 2 * math.pi * k / 6
    STUN.append(pose("stun%d" % k, DAZED, hip=(5 + round(math.sin(a)) * U, -21 + (U if k in (2, 3) else 0)), head=(round(1.4 * math.sin(a - 0.7)) * U, round(0.7 * math.cos(a - 0.4)) * U), nod=14 + 5 * math.sin(a - 0.6),
                     sag=(0, 0, 1, 0, 0, -1)[k] * U))

RUNS = [("Idle", IDLE), ("Walk", WALK), ("Hover", HOVER), ("AirDash", AIRDASH), ("Jump", JUMP), ("ToCoil", TOCOIL), ("Crouch", CROUCH), ("Loose", [LOOSE]), ("Steep", STEEP), ("Flat", FLAT), ("Home", HOME),
        ("Noto", NOTO), ("Raise", RAISE), ("Guard", GUARD), ("Clash", CLASH), ("Thrust", THRUST), ("Hold", HOLD), ("Lift", LIFT), ("Charge", CHARGE), ("Lean", LEAN), ("Reel", REEL), ("Stun", STUN)]
