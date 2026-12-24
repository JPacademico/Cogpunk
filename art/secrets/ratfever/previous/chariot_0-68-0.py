"""The Rat Chariot (D4), 0.68.0: drawn for make_rats_art.py.

User, 2026-12-23: "rat chariot (taking the place of rat thug) that should be a carriage with a rat and a gatling gun (low acuracy) being
dragged by a big rat instead of a horse (it should be the strongest basic enemy of the event, and it does not need to stop to shoot)".

Three things the game puts together, so that each keeps to its own ground and the gun can swing while it drives:
    the puller   a grey war rat as big as a pony, in a studded collar and girth, blinkers on his bridle (three planes, facing left)
    the cart     planks, iron bands and brass trim on two spoked wheels, a little boiler smoking at its back, a crate of belts, a rag of a
                 flag; what is behind the gunner and what is in front of him are two sheets, one frame a quarter of a spoke
    the gunner   a rat in a leather helmet and goggles behind six barrels on a post, a cell for every 10 degrees he aims (up to 70 up and
                 30 down) and three of the barrels' turn; mirrored about the post when he shoots backwards
"""
import math

import sculpt
from partkit import Kit, bend, check, mirror, point
from rig import RAMP
from sculpt import Ell, Frame, Part, Poly, Tube

IV, BL, EM, IR, ST, SM, HI, OK, CH, CR, GI, CO, JG, AE, DE, AM = (RAMP[k] for k in (
    "ivory", "bloom", "ember", "iron", "steel", "steam", "hide", "oak", "charcoal", "crimson", "gilt", "copper", "jadey_gold", "aether", "denim", "amber"))
GREY = [ST[0], ST[1], ST[2], ST[3], ST[4], ST[5], ST[7]]
OLIVE = [JG[0], IV[1], JG[1], JG[2], JG[3], JG[5]]
KEY = {str(i): OLIVE[i] for i in range(6)}
KEY.update(zip("ABCDEFG", BL))
KEY.update(zip("abcdefghi", ST))
KEY.update(zip("opqrst", OK))
KEY.update(zip("UVWXYZ", (GI[0], GI[2], GI[4], GI[6], GI[7], GI[8])))
KEY.update(zip("HIJKLM", IV))
KEY.update(zip("NPQ", (CR[1], CR[3], CR[4])))
KEY.update(j=AE[1], l=AE[2], m=AE[3], w=IV[5], k=IR[0], y=EM[3], x=EM[2], z=SM[3], u=HI[2], v=HI[3])
KIT = Kit(KEY, [OLIVE, BL, ST, OK, GI, IV, CR, AE, HI, GREY, CO], glow="ml")

CW, CH_, CX, CY = 120, 90, 60, 74


def model(cv, parts):
    px, _, owner = sculpt.render(parts, CW, CH_, CX, CY)
    for (x, y), c in px.items():
        cv.put(x - CX, y - CY, c)
    return {(x - CX, y - CY): n for (x, y), n in owner.items()}


def union(*shapes):
    from make_rat_thief_art import Union
    return Union(*shapes)


# the puller -------------------------------------------------------------------------------------------------------------------

class Pose:
    """bob: px down; pitch: degrees, his chest up; near, far: ((front x, lift), (hind x, lift)); head: its offset, nod: his snout up; jaw 0 to 1;
    ear: folded back; tail: (sway, up)."""

    def __init__(self, name, bob=0, pitch=0, near=((-8, 0), (9, 0)), far=((-5, 0), (6, 0)), head=(0, 0), nod=0, jaw=0.0, ear=0, tail=(0, 0)):
        self.__dict__.update(locals())
        del self.__dict__["self"]


def leg(top, foot, back, z, w):
    (fx, fl) = foot
    ankle = (fx + 0.8, -2.2 + fl)
    d = math.hypot(ankle[0] - top[0], ankle[1] - top[1])
    l = max(4.4, d * 0.54)
    knee, _ = bend(top, ankle, l, l, 1 if back else -1)
    return [Part("leg", Tube([top, knee, ankle], [w + (1.6 if back else 0.6), w * 0.86, w * 0.62]), GREY, z, lo=1, hi=5, dither=0.0),
            Part("foot", Tube([(fx + 1.2, -1.2 + fl), (fx - 2.6, -1.1 + fl)], [1.5, 1.3]), BL, z + 0.1, lo=1, hi=4, dither=0.0)]


def puller(p):
    far, mid, near = KIT.canvas(1), KIT.canvas(), KIT.canvas()
    B = Frame(0.0, -15.6 + p.bob, math.radians(p.pitch))                 # the middle of his back
    chest, rump = B.to_world(-9.0, 0.6), B.to_world(9.0, 0.0)
    sway, up = p.tail
    tx, ty = B.to_world(15.0, 1.4)
    far.tube([(tx, ty), (tx + 4, ty + 3), (tx + 8, ty + 4 - up * 0.5), (tx + 12, ty + 2 - up + sway * 0.6), (tx + 15, ty - 2 - up * 1.4 + sway)], [4.4, 3.8, 3.2, 2.6, 2.0],
             (BL[5], BL[4], BL[3], BL[2]), BL[0], rings=(3, 1))
    model(far, leg((chest[0] + 2.0, chest[1] + 4.0), p.far[0], False, 0, 2.6) + leg((rump[0] - 1.0, rump[1] + 3.0), p.far[1], True, 0, 2.8))
    fur = [[(-2, -4), (1, -3)], [(4, -4.6), (7, -3.4)], [(2, 1), (5, 2.4)], [(9, -1), (12, 0.8)], [(-6, 2), (-3.4, 3.6)], [(6, 4), (9, 5)], [(-11, -2), (-8.6, -0.8)]]
    body = union(Ell(-8.6, 0.8, 7.4, 7.2), Ell(0.4, 0.2, 9.0, 6.8), Ell(8.8, 0.2, 8.2, 7.6))
    parts = [Part("body", body, GREY, 2, B, lo=1, hi=5, gain=1.06, ambient=0.12, dither=0.0, lines=fur)]
    # the harness: a padded collar, a girth, a breeching strap, the trace along his side
    parts += [Part("girth", Tube([(0.6, -6.6), (1.6, -1.0), (0.8, 6.6)], [1.1, 1.2, 1.1]), OK, 3, B, lo=1, hi=4, dither=0.0),
              Part("breech", Tube([(8.6, -7.2), (12.6, -2.0), (13.6, 3.2)], [0.9, 0.9, 0.9]), OK, 3, B, lo=1, hi=4, dither=0.0),
              Part("trace", Tube([(-6.6, 1.8), (2.0, 2.2), (15.6, 2.0)], [1.1, 1.0, 1.0]), OK, 3.2, B, lo=1, hi=4, dither=0.0),
              Part("collar", Tube([(-10.2, -7.4), (-7.0, -4.0), (-6.4, 1.8), (-9.0, 6.6)], [1.7, 2.0, 2.0, 1.6]), CR, 3.4, B, lo=1, hi=4, dither=0.0)]
    model(mid, parts)
    for lx, ly in ((-8.4, -5.6), (-6.4, -1.8), (-6.4, 2.6), (0.9, -4.6), (1.4, 2.0), (12.4, -2.2)):               # brass studs
        x, y = B.to_world(lx, ly)
        mid.dot(math.floor(x), math.floor(y), "Z")
        mid.dot(math.floor(x) + 1, math.floor(y), "W")
    # neck and head
    H = Frame(*B.to_world(-18.0 + p.head[0], -5.6 + p.head[1]), math.radians(p.nod))
    parts = [Part("neck", Tube([B.to_world(-11.0, -1.0), H.to_world(3.0, 2.0)], [6.2, 5.0]), GREY, 0, lo=1, hi=4, dither=0.0),
             Part("ear2", Ell(-0.6, -3.0, 2.2, 3.0, flat=0.5), GREY, 0.5, Frame(*H.to_world(-0.4, -4.0), H.a + math.radians(p.ear)), lo=1, hi=2, dither=0.0),
             Part("head", union(Ell(0, 0, 6.4, 5.4), Ell(-6.8, 1.8, 5.4, 3.3)), GREY, 1, H, lo=1, hi=6, gain=1.02, ambient=0.12, dither=0.0,
                  lines=[[(1.4, 1.0), (3.6, 2.4)], [(0.4, 3.0), (2.4, 4.0)], [(2.8, -2.6), (5.0, -1.4)]])]
    if p.jaw > 0.05:
        J = Frame(*H.to_world(-1.0, 2.8), H.a - math.radians(5.0 + p.jaw * 28.0))
        parts += [Part("mouth", Poly([H.to_world(-1.0, 2.6), H.to_world(-6.0, 3.4), H.to_world(-11.0, 3.4), J.to_world(-8.6, 0.6), J.to_world(-0.6, 1.0)]), CR, 2, lo=1, hi=1, dither=0.0,
                       outline=False), Part("jaw", Tube([(1.0, 1.6), (-4.0, 1.8), (-8.2, 1.0)], [2.2, 1.8, 1.3]), GREY, 3, J, lo=1, hi=3, dither=0.0)]
    E = Frame(*H.to_world(3.6, -3.6), H.a + math.radians(10 + p.ear))
    k = 1.0 - min(0.4, abs(p.ear) / 110.0)
    parts += [Part("bridle", Tube([(-5.0, -1.4), (-4.6, 1.4), (-5.6, 4.6)], [0.9, 0.9, 0.9]), OK, 3.5, H, lo=1, hi=4, dither=0.0),
              Part("rein", Tube([(-4.8, 1.2), (-0.4, 0.6), (4.6, 1.6)], [0.8, 0.8, 0.8]), OK, 3.5, H, lo=1, hi=4, dither=0.0),
              Part("ear", Ell(0.8 * k, -2.6, 3.6 * k, 4.0, flat=0.45), GREY, 5, E, lo=1, hi=5, dither=0.0),
              Part("earin", Ell(0.4 * k, -2.2, 2.4 * k, 2.8, flat=0.4), BL, 6, E, lo=3, hi=5, dither=0.0, outline=False)]
    model(mid, parts)

    def at(x, y):
        wx, wy = H.to_world(x, y)
        return int(math.floor(wx)), int(math.floor(wy))
    x, y = at(-12.4, 0.4)                                                # nose
    for dx, dy, ch in ((0, 0, "B"), (1, 0, "D"), (0, 1, "C"), (1, 1, "C"), (0, 2, "A"), (1, 2, "B")):
        mid.dot(x + dx, y + dy, ch)
    x, y = at(-9.8, 4.4)                                                 # front teeth
    for dx, dy, ch in ((0, 0, "w"), (1, 0, "w"), (0, 1, "w"), (1, 1, "L"), (0, 2, "L"), (1, 2, "K")):
        mid.dot(x + dx, y + dy, ch)
    x, y = at(-2.8, -1.6)                                                # an angry red eye behind a leather blinker
    for r, row in enumerate(("000oo", "0yQor", "0QkoP", ".00oo")):
        for c, ch in enumerate(row):
            if ch != ".":
                mid.put(x + c - 2, y + r - 1, KEY[{"0": "a"}.get(ch, ch)])
    x, y = at(-4.8, 1.0)                                                 # the bit's ring
    for dx, dy, ch in ((0, 0, "Z"), (1, 0, "X"), (0, 1, "X"), (1, 1, "V")):
        mid.dot(x + dx, y + dy, ch)
    model(near, leg((chest[0] + 0.6, chest[1] + 3.6), p.near[0], False, 1, 2.9) + leg((rump[0] + 0.4, rump[1] + 2.6), p.near[1], True, 1, 3.1))
    return far, mid, near


def frames():
    out = []
    for f in range(8):                                                   # a heavy gallop, the fore and hind legs half a turn apart
        a = 2 * math.pi * f / 8.0

        def foot(middle, reach, ph):
            c, s = math.cos(a + ph), math.sin(a + ph)
            return int(round(middle - reach * c)), -int(round(max(0.0, 5.4 * s)))
        out.append(Pose("Run", bob=(0, -1, -2, -1)[f % 4], pitch=0, near=(foot(-9, 8, 0.0), foot(9, 8, 2.6)),
                        far=(foot(-6, 8, 0.7), foot(6, 8, 3.3)), head=(-1, 0), nod=3, jaw=0.6, ear=24, tail=((0, 1, 2, 1, 0, -1, -2, -1)[f], 3)))
    for k in range(4):
        out.append(Pose("Idle", bob=(0, 0, 1, 1)[k], near=((-8, 0), (10, 0)), far=((-5, 0), (7, 0)), jaw=0.0, ear=0,
                        tail=((0, 1, 1, 0)[k], 0)))
    out.append(Pose("Air", bob=-2, pitch=14, near=((-14, -8), (12, -2)), far=((-11, -9), (9, -1)), head=(0, -1), nod=14, jaw=0.9, ear=30, tail=(0, -2)))
    out.append(Pose("Air", bob=-2, pitch=-8, near=((-14, -3), (13, -8)), far=((-11, -2), (10, -9)), head=(-1, 1), nod=-4, jaw=0.6, ear=-16, tail=(2, 6)))
    out.append(Pose("Turn", bob=1, pitch=10, near=((-13, 0), (6, 0)), far=((-10, 0), (3, 0)), head=(2, -2), nod=18, jaw=0.9, ear=-10, tail=(-2, 4)))
    out.append(Pose("Turn", bob=0, pitch=22, near=((-13, -9), (7, 0)), far=((-9, -11), (4, 0)), head=(2, -2), nod=20, jaw=1.0, ear=-14, tail=(-3, 2)))
    return out


# the cart ---------------------------------------------------------------------------------------------------------------------

WHEEL_R, SPOKES, WHEEL_STEPS = 9.4, 6, 4                                 # frames: a quarter of the way from one spoke to the next
POST = (-1.0, -27.0)                                                     # the gun's pivot from the ground under the wheel
CRATE = check((
    "ooooooooooo",
    "ottstsstsro",
    "oYXYXYXYXYo",
    "oUUUUUUUUUo",
    "osrsrrsrrqo",
    "orqrqqrqqpo",
    "ooooooooooo",
), "CRATE")
BOILER = check((
    "...UUU...",
    "...UXU...",
    "...UXU...",
    "..UUUUU..",
    ".UZYXXWU.",
    "UZYYXXWVU",
    "UUUUUUUUU",
    "UYX000XVU",
    "UYX0x0XVU",
    "UXX0y0WVU",
    "UXW000WVU",
    "UUUUUUUUU",
    ".UVVVVVU.",
    "..UUUUU..",
), "BOILER")
FLAG = [check(r, "FLAG") for r in (
    ("QPPPPPNN..", "QPPYYPPPNN", "PPYYYYPPN.", "PPPPPPPNN.", "NNPPPNN...", "..NNN....."),
    ("QPPPPNN...", "QPPYYPPNN.", "PPYYYYPPNN", "PPPPPPPPN.", ".NNPPPPNN.", "....NNN..."),
    ("QPPPPPPN..", "PPPYYPPPN.", "PPYYYYPPNN", ".PPPPPPPN.", ".NNNPPNN..", "....NN...."),
    ("QPPPPPNN..", "QPPYYPPPN.", "PPYYYYPPPN", "PPPPPPPPN.", "NNPPPPNN..", "...NNN...."),
)]


def cart_back(k):
    """Behind the gunner: the far side and the floor, the boiler with its stack, the crate, the flag."""
    cv = KIT.canvas()
    cv.plate([(-17, -26), (-13, -27), (13, -20), (13, -11), (-17, -11)], OK, 1, 3, outline=0, lit_outline=0, facet=lambda x, y: -1 if (y + 40) % 4 == 0 else 0)
    cv.tube([(12.5, -14.0), (12.5, -45.0)], [1.6, 1.4], (OK[4], OK[2]), OK[0])
    cv.rows(13, -46 + (k % 2), FLAG[k % 4])
    cv.rows(5, -27, BOILER)
    cv.rows(-13, -18, CRATE)
    return cv


def cart_front(k):
    """Before the gunner: the shaft's end, the near side in planks and iron, the wheel k steps round."""
    cv = KIT.canvas()
    cv.tube([(-14.0, -13.0), (-24.0, -13.6)], [2.8, 2.4], (OK[4], OK[3], OK[2]), OK[0])
    side = [(-18, -24), (-15, -25.4), (-6, -19.4), (8, -18.4), (14, -20), (15, -11), (-16, -10.4)]
    cv.plate(side, OK, 2, 5, outline=0, lit_outline=1, facet=lambda x, y: -2 if (y + 40) % 4 == 1 else -1 if (x * 7 + (y // 4) * 5) % 13 == 0 else 0)
    cv.tube([(-17.4, -24.0), (-14.6, -24.8), (-6.0, -19.0), (8.0, -18.0), (14.0, -19.4)], [1.7] * 5, (GI[7], GI[5], GI[3]), GI[0])
    for x in (-11, 3, 11):                                               # iron bands with a rivet at each end
        top = -21 if x < -8 else -17
        for y in range(top, -10):
            cv.dot(x, y, "e" if y % 5 else "f")
            cv.dot(x + 1, y, "c")
        cv.dot(x, top + 1, "h")
        cv.dot(x, -12, "h")
    wheel(cv, 0.0, -WHEEL_R - 0.6, 2 * math.pi / SPOKES * k / WHEEL_STEPS)
    return cv


def wheel(cv, cx, cy, turn):
    """An iron-shod wheel of six wooden spokes on a brass hub, lit from the top-left whatever its turn."""
    r = WHEEL_R
    for y in range(int(cy - r) - 2, int(cy + r) + 3):
        for x in range(int(cx - r) - 2, int(cx + r) + 3):
            votes = {}
            for j in range(4):
                for i in range(4):
                    dx, dy = x + (i + 0.5) / 4 - cx, y + (j + 0.5) / 4 - cy
                    d = math.hypot(dx, dy)
                    lit = -(dx * 0.62 + dy * 0.78) / r
                    if d > r + 0.6:
                        continue
                    if d > r - 0.4:
                        c = ST[0]
                    elif d > r - 1.6:
                        c = ST[7 if lit > 0.55 else 5 if lit > 0.0 else 3]
                    elif d > r - 2.7:
                        c = OK[4 if lit > 0.3 else 3 if lit > -0.4 else 2]
                    elif d > r - 3.3:
                        c = OK[0]
                    elif d < 1.3:
                        c = GI[8]
                    elif d < 2.7:
                        c = GI[6 if lit > 0 else 3]
                    elif d < 3.4:
                        c = GI[0]
                    else:
                        a = (math.atan2(dy, dx) - turn) % (2 * math.pi / SPOKES)
                        off = min(a, 2 * math.pi / SPOKES - a) * d
                        if off < 0.95:
                            c = OK[4 if lit > -0.1 else 3]
                        else:
                            continue
                    votes[c] = votes.get(c, 0) + 1
            if sum(votes.values()) >= 8:
                cv.put(x, y, max(votes, key=votes.get))


# the gunner --------------------------------------------------------------------------------------------------------------------

AIMS = list(range(-70, 31, 10))
SPINS = 3
HELMET = check((
    "......ooooooo....",
    "....oottssrqoo...",
    "...ottssrrrqqpo..",
    "..UUUUsssrrrqqpo.",
    ".UjlmUUUUUVVVVUo.",
    "0UjjlUrqqqqqpppo.",
    "BB0UU054oqqqqppo.",
    "CB44444433oqqppo.",
    ".00444443320oppo.",
    "..0ww0033220.oo..",
    "...0w00221100....",
    "....00000000.....",
), "HELMET")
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
VEST = check((
    "...000000...",
    "..0PPQPPN0..",
    ".0MLPPPNKJ0.",
    ".0MMLLKKYX0.",
    "0MMMLLKYXVK0",
    "0MMMLLYXVKJ0",
    "0LMMLYXVKKJ0",
    "0LMMYXVLKJJ0",
    "0LMYXVLLKJJ0",
    "0ooqgaopoooo",
    ".0uuvvuuuu0.",
    ".0uuv0uuuu0.",
), "VEST")
HOUSING = check((
    "..UUUUUUUU....",
    ".UZYYXXXWVU...",
    "UZYXXXXXWWVU..",
    "UYXXVVVXWWVUaa",
    "UYXVPQPVWWVUfa",
    "UXXVPPNVWVVUda",
    "UXWWVVVWWVVUaa",
    ".UWWWWWVVVU...",
    "..UUUUUUUU....",
), "HOUSING")
BARREL = 15                                                              # the barrels' length, art px


def gun_rows(spin):
    """The gatling gun pointing left: six barrels in a drum (their lights run down as it turns), a brass housing, the grip behind."""
    tones = ("h", "e", "c")
    rows = []
    for r in range(9):
        row = ""
        for c in range(BARREL):
            v = r - 4
            ring = c in (2, 3) or c == 9
            half = 4 if ring else 3
            if abs(v) > half:
                row += "."
            elif abs(v) == half:
                row += "U" if ring else "a"
            elif c == 0:
                row += "a"
            elif c == 1:
                row += "a" if (v + 3 + spin) % 3 == 1 else "g"            # the bores
            elif ring:
                row += "Z" if v < -1 else "X" if v < 1 else "V"
            else:
                row += tones[(v + 3 + spin) % 3]
        rows.append(row + HOUSING[r])
    return check(tuple(rows), "gun")


GUNS = [gun_rows(s) for s in range(SPINS)]
GRIP = (BARREL + 5.0, 6.5)                                               # what turns on the post
ARM = (OLIVE[5], OLIVE[4], OLIVE[3], OLIVE[2])
PAW = check((".00.", "0540", "0430", ".00."), "PAW")


def gunner(a, spin):
    """The gunner and his gun at one angle, the origin on the post's top (the pivot), shooting to the left. Returns (cell, the muzzle)."""
    cv = KIT.canvas()
    lean = -a / 70.0 if a < 0 else -a / 60.0                             # up: he sinks back under it; down: he leans over it
    bx, by = int(round(9 + 1.5 * lean)), int(round(-3 + 2.5 * max(0.0, lean)))
    cv.tube([(0.0, 3.0), (0.0, 16.0)], [3.6, 4.4], (ST[7], ST[5], ST[3]), ST[0])                           # the post
    cv.rows(bx - 5, by - 1, VEST)
    hx, hy = bx - 9, by - 12
    cv.rows(hx + 14, hy + 1, EAR)
    cv.rows(hx, hy, HELMET)
    cv.turned(GUNS[spin], GRIP, a, (0.0, 0.0), "a")
    back = point((0.0, 0.0), GRIP, a, BARREL + 13.0, 4.5)
    for side, (sx, sy) in ((1, (bx - 2, by + 4)), (-1, (bx + 3, by + 4))):
        elbow, hand = bend((sx, sy), (back[0], back[1] + (0.6 if side > 0 else -0.4)), 4.6, 4.6, -1)
        if side < 0:
            cv.tube([(sx, sy), elbow, hand], [4.0, 3.6, 3.0], (IV[5], IV[4], IV[3]), IV[0])
            cv.rows(hand[0] - 2, hand[1] - 2, PAW)
    return cv, point((0.0, 0.0), GRIP, a, 0.0, 4.5)


def bullet(k, heads=16):
    """A brass round at heading k, its tail glowing."""
    cv = KIT.canvas()
    a = 2 * math.pi * k / heads
    ca, sa = math.cos(a), math.sin(a)
    for y in range(-8, 8):
        for x in range(-8, 8):
            votes = {}
            for j in range(4):
                for i in range(4):
                    wx, wy = x + (i + 0.5) / 4, y + (j + 0.5) / 4
                    lx, ly = wx * ca + wy * sa, -wx * sa + wy * ca
                    if not (-6.4 <= lx <= 4.0 and abs(ly) <= (1.5 if lx > -1.6 else 1.5 * (lx + 6.4) / 4.8)):
                        continue
                    c = GI[9] if lx > 2.6 else (GI[7] if ly * ca < 0.2 else GI[4]) if lx > -1.6 else AM[4] if lx > -3.4 else AM[1]
                    votes[c] = votes.get(c, 0) + 1
            if sum(votes.values()) >= 7:
                cv.put(x, y, max(votes, key=votes.get))
    return cv


def together(p, k=0, a=-10, spin=0, gun_flip=False):
    """All of it as the game shows it, for previews: the puller 40 px before the cart's wheel."""
    cv = KIT.canvas()
    cart = 21
    pull = -17
    far, mid, near = puller(p)
    cv.over(cart_back(k), cart, 0)
    cell, _ = gunner(a, spin)
    if gun_flip:
        turned = KIT.canvas()
        for (x, y), c in cell.px.items():
            turned.put(-1 - x, y, c, (x, y) in cell.lamp)
        cell = turned
    cv.over(cell, cart + int(POST[0]), int(POST[1]))
    for q in (far, mid):
        cv.over(q, pull, 0)
    cv.tube([(pull + 6.0, -13.4), (cart - 22.0, -13.4)], [2.4, 2.4], (OK[4], OK[3], OK[2]), OK[0])
    cv.over(cart_front(k), cart, 0)
    cv.over(near, pull, 0)
    return cv
