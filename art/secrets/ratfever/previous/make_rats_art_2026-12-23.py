"""The rats of the Rat Fever (D4), 0.67.0. Run from the repo root:

    python -P art/secrets/ratfever/make_rats_art.py [--preview FILE [--only Thug]] [--no-export]

User, 2026-12-23: "a new invasion event called "rat fever" ("febre do rato" in portuguese)". Four kinds of the rat thief's people
(the user's rat of 0.29.0: olive fur, a pink ear, a yellow eye, buck teeth, a pink tail), each with its own outline:

    FeverRat      on all fours, mangy and rabid: a hunched back, foam at the mouth, a sick green eye; runs and leaps
    RatThug       a flat cap, a striped jersey and a red neckerchief, a pipe wrench it swings down on you
    RatDoctor     a plague doctor: a wide hat, a beaked leather mask with a red lens, a long black coat, green flasks
    RatTunneler   a miner's helmet with its lamp lit, denim overalls, a hand drill with a steam motor; it digs and bursts out

Hand-placed pixel maps on shaped limbs (art/templates/partkit.py), facing left, three planes and a glow each; the maps move by whole
pixels. Outputs: Content/Secrets/RatFever/NPCs/<Name>.png, _Far, _Near, _Glow, RatFeverRigData.cs (every kind's cells and frames),
RatFlask.png (the thrown flask, 8 headings), Gores/<Name>_Gore*.png.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bosses", "trashtr0m"))
from partkit import Cells, Kit, bend, check, cropped, export, flat, glow_of, image, sheet_preview, smooth  # noqa: E402,F401
from rig import RAMP  # noqa: E402

OUT = "Content/Secrets/RatFever/"
JG, IV, BL, EM, IR, ST, SM, HI, OK, CH, DE, CR, GI, CO, FE, RO = (RAMP[k] for k in (
    "jadey_gold", "ivory", "bloom", "ember", "iron", "steel", "steam", "hide", "oak", "charcoal", "denim", "crimson", "gilt", "copper", "fel",
    "rogue"))
FUR = [JG[0], IV[1], JG[1], JG[2], JG[3], JG[5]]                       # the thief's: outline, cool shadow, mid, light, lit, highlight
ASH = [IV[0], IV[1], HI[3], IV[2], IV[3], IV[4]]                       # the fever rats' ashen coat
TAIL = (BL[5], BL[4], BL[3], BL[2])

# the letters every rat uses: fur 0-5, ear, nose and tail pinks A-G, eye y Y k, teeth w W
BASE = {str(i): FUR[i] for i in range(6)}
BASE.update(zip("ABCDEFG", BL))
BASE.update(y=EM[3], Y=SM[3], k=IR[0], w=IV[5], W=IV[4])


def kit(glow="", **groups):
    """A kit with the shared letters plus groups of (letters, ramp steps)."""
    key = dict(BASE)
    ramps = [FUR, BL, ST, OK, IV, CR, CH, DE, HI, GI, CO, FE, RO, EM, SM]
    for letters, colours in groups.values():
        key.update(zip(letters, colours))
    return Kit(key, ramps, glow)


HEAD = check((
    "......0000000....",
    "....005544333000.",
    "...05544433332210",
    "..055444003322210",
    ".0544440ky3322210",
    "BB5444kkyy3322110",
    "CB44440kky3321110",
    ".0044444333221100",
    "..0www03332211100",
    "...0ww0022221110.",
    "....0000000000...",
), "HEAD")
HEAD_BITE = check((                              # the mouth open: striking, howling, hit
    "......0000000....",
    "....005544333000.",
    "..005544400332210",
    ".0554444ky0322210",
    "BB544kkkyy3322210",
    "CB44440kky3322110",
    ".0WwwNN0333221110",
    "...0NNNN03322110.",
    "...0wNNN02222110.",
    "....0333222111 0.".replace(" ", "0"),
    ".....0000000000..",
), "HEAD_BITE")
EAR = check((
    "..00000.",
    ".0455430",
    "045EEE30",
    "04EFFFD0",
    "03EFFED0",
    "02EFED20",
    ".02DD20.",
    "..0000..",
), "EAR")
FOOT = check((
    "...000..",
    "..0EDC0.",
    "0EDEDCB0",
    ".AAAAAA.",
), "FOOT")
FOOT_TOE = check((                               # pushing off
    "....000.",
    "...0EDC0",
    ".0EDDCB0",
    "0EDCB00.",
    ".AAAA...",
), "FOOT_TOE")

ARM = (FUR[5], FUR[4], FUR[3], FUR[2])
WALK, STRIDE, LIFT = 8, 3.5, 3.0


def walk_foot(phase, middle):
    """(x, lift, toe): it slides back while planted (phase 0-0.5) and swings forward after."""
    phase %= 1.0
    if phase < 0.5:
        return int(round(middle - STRIDE + 4.0 * STRIDE * phase)), 0, phase > 0.4
    k = (phase - 0.5) * 2.0
    return int(round(middle + STRIDE - 2.0 * STRIDE * smooth(k))), -int(round(math.sin(math.pi * k) * LIFT)), k < 0.4


def tail(cv, x, y, sway=0, up=0):
    """A bare pink tail curling up behind: `sway` moves its tip across, `up` raises it."""
    cv.tube([(x, y), (x + 4, y + 2.5), (x + 8, y + 2.5), (x + 11.5 + sway * 0.5, y - 1 - up), (x + 11.5 + sway, y - 5 - up)],
            [3.4, 3.0, 2.6, 2.2, 2.0], TAIL, BL[0], rings=(3, 1))


def leg(cv, hip, foot, cols, line, width=4):
    x, lift, toe = foot
    ankle = (x + 0.5, -3.0 + lift)
    knee, ankle = bend(hip, ankle, 2.8, 2.6, 1)
    cv.tube([hip, knee, ankle], [width, width, width - 0.6], cols, line)
    cv.rows(x - 4, (-4 if toe else -3) + lift, FOOT_TOE if toe else FOOT)


def swing_arm(cv, shoulder, hand, cols=ARM, line=FUR[0], upper=5.0, fore=5.6, width=4.0, side=-1):
    elbow, hand = bend(shoulder, hand, upper, fore, side)
    cv.tube([shoulder, elbow], [width, width], cols, line)
    cv.tube([elbow, hand], [width - 0.8, width - 0.6], cols[:3], line)
    return hand


def paw(cv, x, y):
    cv.rows(x - 2, y - 2, PAW)


PAW = check((
    ".00.",
    "0540",
    "0430",
    ".00.",
), "PAW")


class Pose:
    def __init__(self, name, bob=0, lean=0, near=(-3, 0, False), far=(4, 0, False), hand=(-5, -11), other=(-8, -11), angle=-40, bite=False,
                 sway=0, up=0, head=(0, 0), extra=0):
        self.name, self.bob, self.lean, self.near, self.far = name, bob, lean, near, far
        self.hand, self.other, self.angle, self.bite, self.sway, self.up = hand, other, angle, bite, sway, up
        self.head, self.extra = head, extra


# the thug ----------------------------------------------------------------------------------------------------------------

THUG = kit(steel=("abcdefghi", ST), cap=("opqrst", OK), white=("HIJKLM", IV), red=("NOPQ", (CR[1], CR[2], CR[3], CR[4])),
           stripe=("RSTUV", CH), denim=("mnuvxz", DE))
CAP = check((
    "....ooooo....",
    "..oortttspo..",
    ".orttssrqqpo.",
    "orssqqqqqqppo",
    "oqppppppppppo",
    ".ooooooooooo.",
), "CAP")
JERSEY = check((
    "....000000...",
    "..00PQPPO00..",
    ".0MLOPPONKJ0.",
    ".0TTSOPOSSR0.",
    "0MMMLLONLKKJ0",
    "0MMMMLLLLKKJ0",
    "0TTTTTTSSSRR0",
    "0MMMMLLLLKKJ0",
    "0LMMMLLLKKJJ0",
    "0TTTTTSSSSRR0",
    "0ooqgaopooooo",
    ".0xvvuuuunn0.",
    ".0vvuu0uunn0.",
    "..0000.0000..",
), "JERSEY")
WRENCH = check((
    "...aaaa....................",
    "..aghhga...................",
    ".aggaafga..................",
    ".aha..aegaaaaaaaaaaa.......",
    ".aga..afhggggfffeeea.......",
    ".aggaafgfffeeeedddca.......",
    "..aggfgaaaaaaaaaaaaa.......",
    "...aaaa....................",
), "WRENCH")
WGRIP = (17.0, 5.0)
SWOOSH = [(3.0, IV[5]), (5.0, IV[4]), (6.5, ST[6])]


def thug(p):
    far, mid, near = THUG.canvas(1), THUG.canvas(), THUG.canvas()
    x, y = p.lean, p.bob
    tail(far, 5 + x * 0.5, -6 + y, p.sway, p.up)
    leg(far, (2.5, -7.5 + y), p.far, (DE[4], DE[3], DE[2]), DE[0])
    hand = swing_arm(far, (-3 + x, -15 + y), (p.other[0] + x, p.other[1] + y))
    paw(far, hand[0], hand[1])
    mid.rows(-6 + x, -19 + y, JERSEY)
    hx, hy = x + p.head[0], y + p.head[1]
    mid.rows(-14 + hx, -29 + hy, HEAD_BITE if p.bite else HEAD)
    mid.rows(-10 + hx, -32 + hy, CAP)
    mid.rows(1 + hx, -32 + hy, EAR)
    leg(near, (-2.0, -7.0 + y), p.near, (DE[4], DE[3], DE[2]), DE[0])
    grip = (p.hand[0] + x, p.hand[1] + y)
    near.turned(WRENCH, WGRIP, p.angle, grip, "a")
    hand = swing_arm(near, (3 + x, -15.5 + y), grip)
    paw(near, grip[0], grip[1])
    if p.extra:                                                          # the wrench's smear, coming down
        smear(near, (2 + x, -14 + y), 21.5, -118, -40 if p.extra == 1 else 2)
    return far, mid, near


def smear(cv, at, radius, a0, a1):
    """A crescent swept from angle a0 to a1 (degrees, 0 to the left, negative up), widest at its leading end."""
    for yy in range(int(at[1] - radius) - 3, int(at[1] + radius) + 4):
        for xx in range(int(at[0] - radius) - 3, int(at[0] + radius) + 4):
            dx, dy = xx + 0.5 - at[0], yy + 0.5 - at[1]
            d = math.hypot(dx, dy)
            a = math.degrees(math.atan2(dy, -dx))
            if not a0 <= a <= a1 or (xx, yy) in cv.px:
                continue
            k = (a - a0) / (a1 - a0)
            depth = radius - d
            if 0 <= depth <= 6.0 * k ** 1.3:
                q = depth / max(0.1, 6.0 * k ** 1.3)
                cv.put(xx, yy, SM[3] if q < 0.3 else SM[2] if q < 0.65 else SM[1])


def thug_frames():
    out = []
    for f in range(WALK):
        ph = f / WALK
        out.append(Pose("Walk", bob=(0, 1, 0, -1)[f % 4], near=walk_foot(ph, -1.5), far=walk_foot(ph + 0.5, 2.5),
                        hand=(-6, -10), other=(-7, -10), angle=-38, sway=(0, 1, 1, 0, 0, -1, -1, 0)[f]))
    for k in range(4):
        out.append(Pose("Idle", bob=(0, 0, 1, 1)[k], hand=(-6, -10), other=(-7, -10), angle=-38, sway=(0, 1, 1, 0)[k]))
    out.append(Pose("Air", bob=-1, near=(-4, -3, False), far=(4, -2, True), hand=(-5, -14), other=(-9, -14), angle=-58, up=2, bite=True))
    out.append(Pose("Windup", bob=0, lean=1, hand=(-1, -20), other=(-7, -15), angle=-95, near=(-4, 0, False), far=(5, 0, False), up=1))
    out.append(Pose("Windup", bob=1, lean=2, hand=(5, -22), other=(-8, -14), angle=-140, near=(-5, 0, False), far=(5, 0, False), up=2, bite=True))
    out.append(Pose("Windup", bob=1, lean=2, hand=(6, -22), other=(-8, -14), angle=-146, near=(-5, -1, False), far=(5, 0, False), up=2, bite=True))
    out.append(Pose("Swing", bob=1, lean=-1, hand=(-8, -17), other=(-3, -9), angle=-34, near=(-7, 0, False), far=(5, 0, True), extra=1, bite=True))
    out.append(Pose("Swing", bob=2, lean=-2, hand=(-8, -10), other=(-3, -8), angle=6, near=(-7, 0, False), far=(5, 0, True), extra=2, bite=True))
    out.append(Pose("Swing", bob=2, lean=-2, hand=(-8, -9), other=(-3, -8), angle=14, near=(-7, 0, False), far=(5, 0, False), head=(0, 1)))
    out.append(Pose("Swing", bob=1, lean=-1, hand=(-7, -9), other=(-5, -9), angle=-10, near=(-5, 0, False), far=(5, 0, False)))
    return out


# the doctor -------------------------------------------------------------------------------------------------------------

DOCTOR = kit("rst", coat=("abcdef", RO), leather=("opqu", (OK[0], OK[1], OK[3], OK[4])), bone=("HIJKLM", IV), gold=("UVXZ", (GI[0], GI[3], GI[5], GI[8])),
             red=("NP", (CR[2], CR[4])), plague=("lmnrst", (FE[0], FE[2], FE[4], FE[5], FE[6], FE[7])), glass=("ghi", (ST[0], ST[5], ST[8])))
HAT = check((
    ".......aaaaaa.......",
    "......affeedca......",
    "......afeedcba......",
    "......aPPPNNNa......",
    "..aaaaeeXZVdccaaaa..",
    "affeeeeddddcccbbbbba",
    ".aaaaaaaaaaaaaaaaaa.",
), "HAT")
MASK = check((
    "........0000000....",
    ".......0MMLKJJI0...",
    "......0MMLUUUJII0..",
    ".....0MMLUXZXUII0..",
    "...00MMLKUZtsXUJI0.",
    ".00MMMLLKUXsrVUJI0.",
    "0MMMLLHLKKUVVUJII0.",
    "0LMLLHLKHJJUUUIIH0.",
    ".0LKKHJJIH000IIH0..",
    "..0KJI0000..0000...",
    "...000.............",
), "MASK")
COAT = check((
    "....aaaaaaaa....",
    "...affeddccba...",
    "..affeXeddccba..",
    "..afeeVeddccba..",
    ".affeeXeddccbba.",
    ".afeeeVeddccbba.",
    ".aoqXVqqppppoba.",
    ".aopsroqsropoba.",
    ".afmnmamnmaccba.",
    "affeedaeddccbba.",
    "afeeddaeedddccba",
    "afeeddcaeedddcba",
    "aeeddccaeddddcba",
    "aeddcccbaeddccba",
    "acbaadcbaadcbaba",
    ".aa..aaa..aaa.a.",
), "COAT")
FLASK = check((
    "..ooo..",
    "..uqo..",
    "..gig..",
    ".lmtml.",
    "lmsttml",
    "lnsstnl",
    "lmnsnml",
    ".lmmml.",
    "..lll..",
), "FLASK")
SLEEVE = (RO[5], RO[4], RO[3], RO[2])
GLOVE = check((
    ".oo.",
    "ouqo",
    "oqpo",
    ".oo.",
), "GLOVE")


def doctor(p):
    far, mid, near = DOCTOR.canvas(1), DOCTOR.canvas(), DOCTOR.canvas()
    x, y = p.lean, p.bob
    tail(far, 6 + x * 0.5, -5 + y, p.sway, p.up)
    far.rows(p.far[0] - 4, (-4 if p.far[2] else -3) + p.far[1], FOOT_TOE if p.far[2] else FOOT)
    hand = swing_arm(far, (-3 + x, -16 + y), (p.other[0] + x, p.other[1] + y), SLEEVE, RO[0])
    far.rows(hand[0] - 2, hand[1] - 2, GLOVE)
    near.rows(p.near[0] - 4, (-4 if p.near[2] else -3) + p.near[1], FOOT_TOE if p.near[2] else FOOT)
    mid.over(near)                                                       # the boots under the coat's hem
    near.px.clear()
    mid.rows(-7 + x, -19 + y, COAT)
    hx, hy = x + p.head[0], y + p.head[1]
    mid.rows(1 + hx, -29 + hy, EAR)
    mid.rows(-15 + hx, -28 + hy, MASK)
    mid.rows(-11 + hx, -33 + hy, HAT)
    grip = (p.hand[0] + x, p.hand[1] + y)
    if p.extra != 2:                                                     # the flask standing in his hand (thrown: gone)
        near.turned(FLASK, (3.5, 8.0), p.angle, (grip[0], grip[1]), "l")
    hand = swing_arm(near, (3 + x, -16.0 + y), grip, SLEEVE, RO[0])
    near.rows(grip[0] - 2, grip[1] - 2, GLOVE)
    return far, mid, near


def doctor_frames():
    out = []
    for f in range(WALK):
        ph = f / WALK
        out.append(Pose("Walk", bob=(0, 1, 0, -1)[f % 4], near=walk_foot(ph, -1.0), far=walk_foot(ph + 0.5, 3.0),
                        hand=(-9, -9), other=(-5, -8), angle=0, sway=(0, 1, 1, 0, 0, -1, -1, 0)[f]))
    for k in range(4):
        out.append(Pose("Idle", bob=(0, 0, 1, 1)[k], hand=(-9, -9), other=(-5, -8), angle=0, sway=(0, 1, 1, 0)[k]))
    out.append(Pose("Air", bob=-1, near=(-3, -3, False), far=(5, -2, True), hand=(-9, -12), other=(-8, -8), angle=12, up=2))
    # the flask swung up behind his hat, shaken, then lobbed
    out.append(Pose("Windup", bob=0, lean=1, hand=(-6, -14), other=(-7, -9), angle=-12, near=(-3, 0, False), far=(5, 0, False), up=1))
    out.append(Pose("Windup", bob=1, lean=2, hand=(9, -22), other=(-8, -13), angle=-40, near=(-4, 0, False), far=(5, 0, False), up=2, head=(1, 0)))
    out.append(Pose("Windup", bob=1, lean=2, hand=(9, -24), other=(-8, -13), angle=-24, near=(-4, 0, False), far=(5, 0, False), up=2, head=(1, 0)))
    out.append(Pose("Throw", bob=0, lean=-1, hand=(-3, -28), other=(-3, -9), angle=18, near=(-6, 0, False), far=(5, 0, True)))
    out.append(Pose("Throw", bob=1, lean=-2, hand=(-10, -17), other=(-3, -9), extra=2, near=(-6, 0, False), far=(5, 0, True)))
    out.append(Pose("Throw", bob=1, lean=-2, hand=(-7, -10), other=(-3, -9), extra=2, near=(-6, 0, False), far=(5, 0, False)))
    return out


# the tunneler -----------------------------------------------------------------------------------------------------------

TUNNELER = kit("jl", steel=("abcdefghi", ST), gold=("UVWXYZ", (GI[0], GI[1], GI[3], GI[5], GI[7], GI[8])), denim=("mnuvxz", DE),
               lamp=("jl", (EM[3], SM[3])), red=("N", (CR[2],)), leather=("opqr", (OK[0], OK[1], OK[2], OK[3])), copper=("HIJ", (CO[1], CO[2], CO[3])))
HELMET = check((
    ".....UUUUU.....",
    "...UUZZYXXUU...",
    "..UZZYYXXXWWU..",
    ".aUZYYXXXWWWVU.",
    "ajjaYXXXXWWWVU.",
    "ajlaUUUUUUUUUUU",
    "ajjaYXXWWWWVVVU",
    ".aaUUUUUUUUUUU.",
), "HELMET")
OVERALLS = check((
    "....000000...",
    "..0054433200.",
    ".055xv4432210",
    ".05xv4443vu10",
    "054Yvvvvvvu10",
    "04zxvvYvvuu10",
    "0mzxxvvvuuun0",
    "0mzxhghvuuun0",
    "0mxxvvvvuunn0",
    "0mxvvvvvuunn0",
    "0ooqYXqpppooo",
    ".0xvvuuuunn0.",
    ".0vvuu0uunn0.",
    "..0000.0000..",
), "OVERALLS")
DRILL_BODY = check((
    "...UUUU......",
    "..UZYXXU.....",
    ".UZYYXXWUaa..",
    "UZYUUUXWUfga.",
    "UYXUJJUWUaaea",
    "UYXUIJUWU..fa",
    "UXWUUUVVUaaea",
    ".UXWWVVVUeda.",
    "..UWVVVU.aa..",
    "...UUUU......",
), "DRILL_BODY")
BIT = 15                                                                 # the bit's length, art px


def drill_rows(turn):
    """The drill pointing left: a steel cone whose thread runs back as it spins (turn 0-3), on its brass motor."""
    rows = []
    for r in range(10):
        row = ""
        for c in range(BIT):
            half = 0.6 + 4.0 * (c + 0.5) / BIT
            v = r + 0.5 - 5.0
            if abs(v) > half + 1.0:
                row += "."
            elif abs(v) > half:
                row += "a"
            else:
                t = (c + v * 0.55 + turn) % 4.0                          # the thread, slanted across the cone
                lit = 7 if v < -half * 0.35 else 5 if v < half * 0.35 else 4
                row += "abcdefghi"[max(1, min(8, lit + (1 if t < 1.2 else -3 if t >= 3.0 else 0)))]
        rows.append(row + DRILL_BODY[r])
    return check(tuple(rows), "drill")


DRILLS = [drill_rows(t) for t in range(4)]
DGRIP = (24.0, 5.0)


def tunneler(p):
    far, mid, near = TUNNELER.canvas(1), TUNNELER.canvas(), TUNNELER.canvas()
    x, y = p.lean, p.bob
    tail(far, 5 + x * 0.5, -6 + y, p.sway, p.up)
    leg(far, (2.5, -7.5 + y), p.far, (DE[4], DE[3], DE[2]), DE[0])
    grip = (p.hand[0] + x, p.hand[1] + y)
    a = math.radians(p.angle)
    front = (grip[0] - math.cos(a) * 6.0, grip[1] + math.sin(a) * 6.0)
    swing_arm(far, (-3 + x, -15 + y), front)
    mid.rows(-6 + x, -20 + y, OVERALLS)
    hx, hy = x + p.head[0], y + p.head[1]
    mid.rows(-14 + hx, -29 + hy, HEAD_BITE if p.bite else HEAD)
    mid.rows(0 + hx, -30 + hy, EAR)
    mid.rows(-13 + hx, -32 + hy, HELMET)
    leg(near, (-2.0, -7.0 + y), p.near, (DE[4], DE[3], DE[2]), DE[0])
    near.turned(DRILLS[p.extra % 4], DGRIP, p.angle, grip, "a")
    swing_arm(near, (3 + x, -15.0 + y), grip)
    paw(near, grip[0], grip[1])
    return far, mid, near


def tunneler_frames():
    out = []
    for f in range(WALK):
        ph = f / WALK
        out.append(Pose("Walk", bob=(0, 1, 0, -1)[f % 4], near=walk_foot(ph, -1.5), far=walk_foot(ph + 0.5, 2.5), hand=(-1, -9), angle=2,
                        sway=(0, 1, 1, 0, 0, -1, -1, 0)[f], extra=f))
    for k in range(4):
        out.append(Pose("Idle", bob=(0, 0, 1, 1)[k], hand=(-1, -9), angle=8, sway=(0, 1, 1, 0)[k], extra=0))
    for k in range(4):                                                   # down he goes: over the drill, its point in the ground
        out.append(Pose("Dig", bob=(1, 2, 2, 3)[k], lean=(-1, -2, -2, -2)[k], hand=((-4, -13), (-6, -15), (-6, -14), (-6, -14))[k],
                        angle=(50, 82, 88, 84)[k], near=(-5, 0, False), far=(5, 0, False), extra=k * 2, up=k % 2, head=(0, 1 if k else 0), bite=k > 0))
    for k in range(4):                                                   # up through the ground, drill first
        out.append(Pose("Burst", bob=(-1, -2, -2, -1)[k], lean=(1, 1, 0, 0)[k], hand=((-1, -17), (-1, -18), (-2, -17), (-3, -13))[k],
                        angle=(-84, -78, -62, -20)[k], near=(-3, -2, True), far=(3, -4 + k // 2, True), extra=k * 3, up=-2, bite=True))
    return out


# the fever rat ----------------------------------------------------------------------------------------------------------

FEVER = Kit(dict([(str(i), ASH[i]) for i in range(6)] + list(zip("ABCDEFG", BL)) + list(zip("nrs", (FE[4], FE[6], FE[7])))
                 + [("w", IV[5]), ("W", IV[4]), ("N", CR[1]), ("P", CR[2]), ("M", SM[3]), ("L", SM[2]), ("k", IR[0])]),
            [ASH, BL, FE, CR, SM], "rs")
FHEAD = check((
    ".......0000....",
    "......045EF0...",
    "...00005EFFD0..",
    "..0554430EED20.",
    ".0554rs0330320.",
    "BB544srk3332210",
    "CB4444433322210",
    ".0WwPPP0322110.",
    "..MNPPwN032110.",
    "...LMwN0032100.",
    "....0000000....",
), "FHEAD")
FHEAD_SHUT = check((
    ".......0000....",
    "......045EF0...",
    "...00005EFFD0..",
    "..0554430EED20.",
    ".0554rs0330320.",
    "BB544srk3332210",
    "CB4444433322210",
    ".04444333221100",
    "..00wW000 21100".replace(" ", "2"),
    "....LM.000000..",
), "FHEAD_SHUT")
FBODY = check((
    ".......00000000.....",
    ".....005545443300...",
    "...00554444333322 0.".replace(" ", "0"),
    "..0554443DE333222100",
    ".055444433DD32222110",
    ".0544444333332222110",
    "054443343333DE221110",
    "0544333333322D211110",
    "0443333332222221110.",
    ".04333322222211100..",
    "..0033222211100.....",
    "....0000000000......",
), "FBODY")
FBODY_LONG = check((                             # stretched out in the leap
    "........0000000........",
    ".....0005455443300.....",
    "...005544444433332200..",
    ".005544444DE33333222100",
    "05544444443DD3333222110",
    "05444333433333DE2222110",
    ".04443333333322222211 0".replace(" ", "1"),
    "..003333322222222 1100.".replace(" ", "1"),
    "....00222221111100.....",
    "......0000000000.......",
), "FBODY_LONG")
PAD = check((
    ".000.",
    "0EDC0",
    ".AAA.",
), "PAD")


def fleg(cv, top, foot, back, width=3.0):
    """A paw's leg: thigh, a bent hock, the pad; `back` bends the joint behind (the hind legs)."""
    joint, foot = bend(top, (foot[0], foot[1] - 1.5), 4.0, 3.6, 1 if back else -1)
    cv.tube([top, joint, foot], [width + (0.8 if back else 0.2), width - 0.4, width - 0.8], (ASH[4], ASH[3], ASH[2]), ASH[0])
    cv.rows(foot[0] - 2.5, foot[1] - 0.6, PAD)


def fever(p):
    """p.near / p.far: ((front x, lift), (hind x, lift)); p.extra 1: stretched out."""
    far, mid, near = FEVER.canvas(1), FEVER.canvas(), FEVER.canvas()
    x, y, long_ = p.lean, p.bob, p.extra == 1
    back = 9 + x + (1 if long_ else 0)
    far.tube([(back, -8 + y), (back + 5, -7 + y - p.up), (back + 10, -8 + y - p.up * 2 + p.sway), (back + 14, -10 + y - p.up * 2 + p.sway * 2)],
             [3.0, 2.4, 2.0, 1.8], TAIL, BL[0], rings=(3, 1))
    (fx, fl), (hx, hl) = p.far
    fleg(far, (-6 + x, -6 + y), (fx, fl), False)
    fleg(far, (6 + x, -6.5 + y), (hx, hl), True)
    mid.rows((-11 if long_ else -10) + x, (-13 if long_ else -14) + y, FBODY_LONG if long_ else FBODY)
    mid.rows(-20 + x + p.head[0], -15 + y + p.head[1], FHEAD if p.bite else FHEAD_SHUT)
    (fx, fl), (hx, hl) = p.near
    fleg(near, (-5 + x, -5.5 + y), (fx, fl), False)
    fleg(near, (7 + x, -6 + y), (hx, hl), True)
    return far, mid, near


def fever_frames():
    # a gallop: gathered, driving off the hind legs, stretched, landing on the front, passing over, gathering
    run = [
        dict(bob=-1, near=((-4, -1), (3, -1)), far=((-6, -2), (2, -2)), head=(0, 1), up=0),
        dict(bob=0, near=((-9, -4), (9, 0)), far=((-7, -4), (7, 0)), head=(-1, 0), up=0),
        dict(bob=-1, near=((-14, -5), (14, -3)), far=((-12, -6), (12, -4)), head=(-2, 0), up=1, extra=1, bite=True),
        dict(bob=-1, near=((-12, 0), (13, -5)), far=((-10, -2), (11, -6)), head=(-2, 0), up=1, extra=1, bite=True),
        dict(bob=0, near=((-7, 0), (10, -5)), far=((-5, 0), (8, -4)), head=(-1, 1), up=0),
        dict(bob=-1, near=((-2, -1), (5, -2)), far=((0, -1), (3, -1)), head=(0, 1), up=0),
    ]
    out = [Pose("Run", sway=(0, 1, 1, 0, -1, -1)[k], **r) for k, r in enumerate(run)]
    for k in range(4):
        out.append(Pose("Idle", bob=(0, 0, 1, 1)[k], near=((-7, 0), (8, 0)), far=((-5, 0), (6, 0)), head=(0, (0, 0, 0, 1)[k]), sway=(0, 1, 1, 0)[k],
                        bite=k in (1, 2)))
    out.append(Pose("Crouch", bob=2, lean=2, near=((-7, 0), (9, 0)), far=((-5, 0), (7, 0)), head=(1, 0), up=2, bite=False))
    out.append(Pose("Crouch", bob=3, lean=3, near=((-7, 0), (9, 0)), far=((-5, 0), (7, 0)), head=(1, 0), up=2, bite=True))
    out.append(Pose("Leap", bob=-3, lean=-1, near=((-14, -9), (14, -2)), far=((-12, -10), (12, -3)), head=(-2, -2), up=0, extra=1, bite=True))
    out.append(Pose("Leap", bob=-3, lean=0, near=((-15, -6), (13, -7)), far=((-13, -7), (11, -8)), head=(-2, 0), up=1, extra=1, bite=True))
    return out


KINDS = {"FeverRat": (fever, fever_frames, 2), "RatThug": (thug, thug_frames, 2), "RatDoctor": (doctor, doctor_frames, 2),
         "RatTunneler": (tunneler, tunneler_frames, 2)}


# what they throw, what is left of them ------------------------------------------------------------------------------------

SPIN = 8                                                                 # the flask's headings, 45 degrees apart (it tumbles fast)


def flask(k):
    cv = DOCTOR.canvas()
    cv.turned(FLASK, (3.5, 4.8), 45.0 * k, (7.0, 7.0), "l")
    return image(cv, 14, 14, 0, 0)


FROG = RAMP["frog"]
GAS, GAS_FRAMES = (44, 30), 9                                            # the stink it lets out: swell 0-2, hang 3-6 (a loop), tear 7-8


def noise(x, y, seed):
    """Smooth value noise, one cell a unit."""
    def h(ix, iy):
        n = (ix * 374761393 + iy * 668265263 + seed * 144269) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = smooth(x - x0), smooth(y - y0)
    a, b, c, d = h(x0, y0), h(x0 + 1, y0), h(x0, y0 + 1), h(x0 + 1, y0 + 1)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


PUFFS = [(-14, 5, 6.4), (-6, 3, 8.4), (4, 3, 9.0), (13, 5, 6.8), (-2, -3, 7.0), (8, -3, 5.8)]


def gas(k):
    """A low bank of pale green vapour: a few soft swells in three close tones, wisps curling off its top, its edge eaten by noise that
    drifts up; opaque pixels: the game fades it."""
    w, h = GAS
    grow = (0.45, 0.75, 0.95)[k] if k < 3 else 1.0
    torn = 0.0 if k < 7 else (0.30, 0.56)[k - 7]
    t = (k - 3) % 4 / 4.0 if 3 <= k < 7 else 0.0
    val = {}
    for y in range(h):
        for x in range(w):
            dx, dy = x + 0.5 - w / 2.0, y + 0.5 - h / 2.0 - 2.0
            field = 0.0                                                  # a sum of soft bumps: the swells run together
            for i, (px, py, r) in enumerate(PUFFS):
                sway = math.sin(2 * math.pi * (t + i * 0.37))
                cx, cy, rr = px * grow + sway * 0.9, py * grow + math.cos(2 * math.pi * (t + i * 0.29)) * 0.6, r * (0.5 + 0.5 * grow)
                q = max(0.0, 1.0 - ((dx - cx) ** 2 + ((dy - cy) * 1.15) ** 2) / (rr * rr * 1.5))
                field += q * q
            ox, oy = 0.9 * math.cos(2 * math.pi * t), 0.9 * math.sin(2 * math.pi * t)       # round and back: the hang loops
            curl = noise(dx * 0.20 + 3.0 * noise(dx * 0.13 + 9, dy * 0.13 + 5, 3) + 40 + ox, dy * 0.26 + 40 + oy, 7) - 0.5
            v = field + 0.9 * curl * min(1.0, field * 3.5)
            if v > 0.30 + torn:
                val[(x, y)] = (v, curl, dy)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), (v, curl, dy) in val.items():
        if sum((x + a, y + b) in val for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 0:
            continue
        lift = -dy / 14.0 + curl * 2.2                                   # paler towards the top and along the curls
        i = 6 if lift > 0.62 else 5 if lift > -0.10 else 4
        if v < 0.44 + torn:
            i -= 1
        im.putpixel((x, y), tuple(FROG[i]) + (255,))
    return im


def gores():
    out = {}
    def one(name, kit_, *maps):
        cv = kit_.canvas()
        for x, y, rows in maps:
            cv.rows(x, y, rows)
        out[name] = cropped(cv)
    one("FeverRat_GoreHead", FEVER, (0, 0, FHEAD))
    one("FeverRat_GoreBody", FEVER, (0, 0, FBODY))
    one("RatThug_GoreHead", THUG, (0, 3, HEAD_BITE), (4, 0, CAP), (15, 0, EAR))
    one("RatThug_GoreWrench", THUG, (0, 0, WRENCH))
    one("RatDoctor_GoreMask", DOCTOR, (0, 0, MASK))
    one("RatDoctor_GoreHat", DOCTOR, (0, 0, HAT))
    one("RatTunneler_GoreHead", TUNNELER, (0, 3, HEAD_BITE), (1, 0, HELMET), (14, 2, EAR))
    one("RatTunneler_GoreDrill", TUNNELER, (0, 0, DRILLS[0]))
    tailpiece = THUG.canvas()
    tail(tailpiece, 0, 0)
    out["RatFever_GoreTail"] = cropped(tailpiece)
    return out


def column(images, gap=1):
    w, h = images[0].size
    out = Image.new("RGBA", (w, (h + gap) * len(images)), (0, 0, 0, 0))
    for k, im in enumerate(images):
        out.paste(im, (0, k * (h + gap)))
    return out


DOC = {
    "FeverRat": "the rabid runner: a gallop of 6, Crouch (the leap's warning) and Leap",
    "RatThug": "the wrench thug: Windup (the warning), then Swing: the wrench is down in its second frame",
    "RatDoctor": "the plague doctor: Windup (the flask swung up behind his hat), then Throw: it leaves his hand after the first frame",
    "RatTunneler": "the tunneler: Dig (over the drill), Burst (up through the ground, drill first)",
}


def points(name):
    """Where things happen, from the origin, game px, facing left."""
    if name == "RatThug":
        return "\t\t/// <summary>The middle of the blow (px from the origin) and how far round it reaches.</summary>\n\t\tpublic const int BlowX = -34, BlowY = -20, BlowWidth = 44, BlowHeight = 44;\n"
    if name == "RatDoctor":
        return "\t\t/// <summary>Where the flask leaves his hand.</summary>\n\t\tpublic const int ReleaseX = -8, ReleaseY = -64;\n"
    if name == "RatTunneler":
        return "\t\t/// <summary>The lamp on his helmet and his drill's point while he walks.</summary>\n\t\tpublic const int LampX = -24, LampY = -52, DrillX = -48, DrillY = -18;\n"
    return "\t\t/// <summary>Its mouth.</summary>\n\t\tpublic const int MouthX = -34, MouthY = -16;\n"


def write_rig(name, cells, frames, cycle):
    names = [p.name for p in frames]
    seq = ", ".join("%s = %d, %sFrames = %d" % (n, names.index(n), n, names.count(n)) for n in dict.fromkeys(names))
    text = """// <auto-generated> by art/secrets/ratfever/make_rats_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Secrets.RatFever.NPCs
{
	/// <summary>The sheets of %s (game px, facing left): far, middle, near planes and the glow, equal
	/// cells in columns with 2 px beside and under each; the origin is the ground point between the feet. Cycle: px moved in one turn of the
	/// walk or the gallop.</summary>
	public static class %sRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d;
		public const int %s;
		public const int Cycle = %d;
%s	}
}
""" % (DOC[name], name, cells.w * 2, cells.h * 2, cells.ox * 2, cells.oy * 2, cells.columns, len(frames), seq, cycle, points(name))
    path = OUT + "NPCs/%sRigData.cs" % name
    with open(os.path.join(os.getcwd(), path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only")
    ap.add_argument("--scale", type=int, default=6)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    for name, (draw, frames, columns) in KINDS.items():
        if a.only and a.only != name:
            continue
        fr = frames()
        planes = [draw(p) for p in fr]
        if a.preview:
            sheet_preview([flat(pl) for pl in planes], a.preview, a.scale, a.cols)
        if a.no_export:
            continue
        cells = Cells([cv for pl in planes for cv in pl], columns)
        for k, suffix in enumerate(("_Far", "", "_Near")):
            export(cells.grid([pl[k] for pl in planes]), OUT + "NPCs/%s%s.png" % (name, suffix))
        glows = [glow_of(pl) for pl in planes]
        if any(g.px for g in glows):
            export(cells.grid(glows, True), OUT + "NPCs/%s_Glow.png" % name)
        write_rig(name, cells, fr, round(STRIDE * 8) if name != "FeverRat" else 72)
    if a.no_export or (a.only and a.only != "extras"):
        return
    export(column([flask(k) for k in range(SPIN)]), OUT + "Projectiles/RatFlask.png")
    export(column([gas(k) for k in range(GAS_FRAMES)]), OUT + "Projectiles/RatGas.png")
    for name, im in gores().items():
        export(im, OUT + "Gores/%s.png" % name)


if __name__ == "__main__":
    main()
