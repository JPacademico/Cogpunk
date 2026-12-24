"""The Rat Chariot (D4), 0.68.0, drawn again in 0.69.0: drawn for make_rats_art.py.

User, 2026-12-23: "rat chariot (taking the place of rat thug) that should be a carriage with a rat and a gatling gun (low acuracy) being
dragged by a big rat instead of a horse (it should be the strongest basic enemy of the event, and it does not need to stop to shoot)".
User, 2026-12-24: "all rat enemies from the invasion should be a bit smaller ... the chariot war hat walking animation is backwards and also his
legs are high and looking more like a horse than a rat, also the rat on the machinegun is visualy confusing and does not look like a rat,
provide a fix." The first one is previous/chariot_0-68-0.py.

Three things the game puts together, so that each keeps to its own ground and the gun can swing while it drives:
    the puller   a grey war rat, long and low, in a studded collar, a girth and a trace (three planes, facing left)
    the cart     planks, iron bands and a brass rail on two spoked wheels, a little steam engine hung on its back; what is behind the gunner
                 and what is in front of him are two sheets, one frame a quarter of a spoke
    the gunner   a cream rat in a red headband behind six barrels on a post, a cell for every 10 degrees he aims (up to 70 up and 30 down) and
                 three of the barrels' turn; mirrored about the post when he shoots backwards
"""
import math

import sculpt
from partkit import Kit, bend, check, mirror, point
from rig import RAMP
from sculpt import Ell, Frame, Part, Poly, Tube

IV, BL, EM, IR, ST, SM, HI, OK, CH, CR, GI, CO, JG, AE, DE, AM = (RAMP[k] for k in (
    "ivory", "bloom", "ember", "iron", "steel", "steam", "hide", "oak", "charcoal", "crimson", "gilt", "copper", "jadey_gold", "aether", "denim", "amber"))
GREY = [ST[0], ST[1], ST[2], ST[3], ST[4], ST[5], ST[7]]
PALE = [ST[1], ST[3], ST[5], ST[6], ST[7]]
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


def spline(pts, n=5):
    """Catmull-Rom through the points."""
    out = []
    q = [pts[0]] + list(pts) + [pts[-1]]
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3)
                             for i in (0, 1)))
    return out + [tuple(pts[-1])]


def union(*shapes):
    from make_rat_thief_art import Union
    return Union(*shapes)


# the puller -------------------------------------------------------------------------------------------------------------------
#
# A rat, not a pony (user, 0.69.0: "his legs are high and looking more like a horse than a rat"): a long low body that nearly drags on the
# ground, highest over the hips; a wedge of a head carried low, a pointed snout, two long front teeth, a big thin ear; short legs
# folded under him, long pink hind feet flat on the ground, little pink hands; a thick ringed tail trailing back under the cart.

HIP = (8.0, -10.2)                                                       # his hips when he stands: what his chest rears round
STEP = 5.0                                                               # px of ground a frame of the gallop covers


class Pose:
    """bob: px down; pitch: degrees, his chest up round his hips; long: stretched (1) or gathered (-1); near, far: ((hand x, lift), (hind toe x,
    lift, heel up in degrees)); nod: his snout up; jaw 0 to 1; ear: folded back; tail: how it waves (a phase), up: how high he holds it."""

    def __init__(self, name, bob=0, pitch=0.0, long=0.0, near=((-9.0, 0), (5.0, 0, 0)), far=((-7.0, 0), (8.0, 0, 0)), nod=0.0, jaw=0.0, ear=0, tail=0.0, up=0.0, sniff=0):
        self.__dict__.update(locals())
        del self.__dict__["self"]


def hand(x, lift, z):
    """A little pink hand, its fingers forward."""
    return Part("hand", Tube([(x + 1.0, lift - 1.0), (x - 1.8, lift - 0.8)], [1.05, 0.95]), BL, z, lo=2, hi=5, dither=0.0)


def foreleg(top, foot, z, lo=1, hi=5):
    x, lift = foot
    wrist = (x + 0.9, lift - 1.7)
    elbow, _ = bend(top, wrist, 3.4, 3.2, -1)
    return [Part("arm", Tube([top, elbow, wrist], [2.4, 1.8, 1.25]), GREY, z, lo=lo, hi=hi, dither=0.0), hand(x, lift, z + 0.1)]


def hindleg(hip, foot, z, lo=1, hi=5):
    """The haunch, the shank folded under it and the long foot, its heel up when he pushes off."""
    x, lift, heel = foot
    a = math.radians(heel)
    toe = (x, lift - 0.8)
    ankle = (toe[0] + 5.0 * math.cos(a), toe[1] - 5.0 * math.sin(a) - 0.3)
    knee, _ = bend(hip, (ankle[0] - 0.4, ankle[1] - 0.6), 4.8, 4.4, 1)
    return [Part("thigh", union(Ell(hip[0], hip[1], 4.6, 4.4), Tube([hip, knee], [3.8, 2.4])), GREY, z, lo=lo, hi=hi, gain=1.08, dither=0.0),
            Part("shank", Tube([knee, (ankle[0] - 0.2, ankle[1] - 0.4)], [2.0, 1.35]), GREY, z - 0.1, lo=lo, hi=hi - 1, dither=0.0),
            Part("sole", Tube([ankle, (toe[0] + 2.0 * math.cos(a), toe[1] - 2.0 * math.sin(a)), (toe[0] - 1.6, toe[1])], [1.1, 1.15, 0.95]), BL, z + 0.1, lo=2, hi=5, dither=0.0)]


def toes(cv, foot, near):
    """The dark lines between his toes, by hand."""
    x, lift = int(math.floor(foot[0])), foot[1]
    if len(foot) > 2 and foot[2] > 20:
        return
    cv.dot(x - 1, lift - 1, "B" if near else "A")


def puller(p):
    far, mid, near = KIT.canvas(1), KIT.canvas(), KIT.canvas()
    B = Frame(HIP[0] + p.long * 0.8, HIP[1] + p.bob, math.radians(p.pitch))
    s = p.long
    chest, belly = (-14.4 - 1.4 * s, 1.0), (-7.4 - 0.6 * s, 0.4 + 0.9 * s)
    # far: the tail, trailing back under the cart (its tip is behind the wheel); the far legs
    root = B.to_world(6.6, -0.8)
    w, v = math.sin(p.tail), math.sin(p.tail + 1.3)
    line = spline([root, (root[0] + 4.0, root[1] + 1.8 - p.up * 0.4), (root[0] + 7.6, root[1] + 4.6 + 0.7 * w - p.up), (root[0] + 11.6, root[1] + 5.8 + 1.1 * v - p.up), (root[0] + 16.4, root[1] + 5.0 + 1.0 * w - p.up)])
    n = len(line)
    far.tube(line, [4.4 + (2.4 - 4.4) * (k / (n - 1)) ** 0.75 for k in range(n)], (BL[5], BL[4], BL[3], BL[2]), BL[0], rings=(3, 1))
    model(far, foreleg(B.to_world(chest[0] + 2.4, 3.0), p.far[0], 0, hi=4) + hindleg(B.to_world(1.8, 1.4), p.far[1], 0, hi=4))
    toes(far, p.far[1], False)
    # middle: the body as one mass, tufts down his back, a paler belly
    fur = [[(-13.0, -2.6), (-10.4, -1.2)], [(-6.0, -4.0), (-3.2, -2.8)], [(-1.0, -5.0), (1.6, -3.6)], [(-10.6, 1.2), (-8.0, 2.4)], [(3.4, -4.4), (5.6, -2.4)], [(-4.6, -0.4), (-2.0, 0.8)],
           [(-16.6, -0.4), (-14.4, 0.8)]]
    mass = [Ell(0.4, -0.6, 7.2, 6.8), Ell(belly[0], belly[1] - 0.6, 8.8, 5.6), Ell(chest[0], chest[1], 5.6, 4.8)]
    tufts = []
    for k in range(6):                                                   # a rough coat: tufts leaning back along his spine
        x = -13.4 + 3.4 * k
        y = min(ell.cy - ell.ry * math.sqrt(max(0.0, 1 - ((x - ell.cx) / ell.rx) ** 2)) for ell in mass if abs(x - ell.cx) < ell.rx)
        h = (1.0, 1.6, 1.2, 1.8, 1.4, 1.0)[k]
        tufts.append(Poly([(x - 2.0, y + 2.0), (x - 0.4, y - h * 0.3), (x + 2.8, y - h), (x + 2.6, y + 2.2)], tilt=(-0.35, -0.75)))
    parts = [Part("body", union(*mass, *tufts), GREY, 2, B, lo=1, hi=5, gain=1.06, ambient=0.12, dither=0.0, lines=fur),
             Part("under", Tube([(chest[0] - 0.6, chest[1] + 3.6), (belly[0], belly[1] + 4.0), (-1.6, 4.8)], [1.3, 1.6, 1.3]), PALE, 2.1, B, lo=2, hi=4, dither=0.0, outline=False)]
    # the harness: a girth and the trace along his side (the collar goes over his neck, below)
    parts += [Part("girth", Tube([(belly[0] + 1.6, belly[1] - 5.9), (belly[0] + 2.8, belly[1]), (belly[0] + 1.8, belly[1] + 4.7)], [0.95, 1.05, 0.95]), OK, 3, B, lo=2, hi=4, dither=0.0),
              Part("trace", Tube([(chest[0] + 0.6, chest[1] - 0.2), (belly[0] + 2.4, belly[1] + 0.8), (5.0, 0.2)], [0.95, 0.9, 0.9]), OK, 3.2, B, lo=2, hi=4, dither=0.0)]
    model(mid, parts)
    x, y = B.to_world(belly[0] + 2.6, belly[1] + 0.6)                    # the buckle where the trace meets the girth
    for dx, dy, ch in ((0, 0, "Z"), (1, 0, "X"), (0, 1, "X"), (1, 1, "V")):
        mid.dot(math.floor(x) + dx, math.floor(y) + dy, ch)
    model(near, foreleg(B.to_world(chest[0] + 1.4, 3.2), p.near[0], 1) + hindleg(B.to_world(0.4, 1.6), p.near[1], 1))
    toes(near, p.near[1], True)
    muzzle(mid, B, chest, p)
    collar = [(chest[0] + 2.2, chest[1] - 5.0), (chest[0] + 1.0, chest[1] - 1.0), (chest[0] + 0.6, chest[1] + 4.2)]
    model(mid, [Part("collar", Tube(collar, [1.3, 1.5, 1.35]), OK, 1, B, lo=1, hi=4, dither=0.0)])
    for lx, ly in ((chest[0] + 1.6, chest[1] - 3.2), (chest[0] + 1.0, chest[1] - 0.2), (chest[0] + 0.8, chest[1] + 2.6)):     # brass studs
        x, y = B.to_world(lx, ly)
        mid.dot(math.floor(x), math.floor(y), "Z")
        mid.dot(math.floor(x) + 1, math.floor(y), "W")
    prune(far, mid, near)
    return far, mid, near


def prune(*planes):
    """No one-pixel bumps on the silhouette: a pixel with one neighbour or none in the whole figure goes, twice over."""
    for _ in range(2):
        body = set().union(*(cv.px for cv in planes))
        for q in body:
            if sum((q[0] + dx, q[1] + dy) in body for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) <= 1:
                for cv in planes:
                    cv.erase(*q)


def muzzle(cv, B, chest, p):
    """His head: the skull and the long snout as one wedge, then the eye, the nose and the teeth by hand."""
    H = Frame(*B.to_world(chest[0] - 6.0, chest[1] - 1.2), B.a * 0.5 + math.radians(p.nod))
    parts = [Part("neck", Tube([B.to_world(chest[0] - 0.6, chest[1] - 0.8), H.to_world(1.4, 0.8)], [5.0, 4.2]), GREY, 0, lo=1, hi=4, dither=0.0)]
    E2, E = Frame(*H.to_world(-0.2, -3.6), H.a + math.radians(p.ear * 0.8)), Frame(*H.to_world(3.2, -2.6), H.a + math.radians(14 + p.ear))
    k = 1.0 - min(0.4, abs(p.ear) / 110.0)
    parts += [Part("ear2", Ell(-0.4, -2.0, 2.8, 3.1, flat=0.5), GREY, 0.5, E2, lo=2, hi=3, dither=0.0),
              Part("head", union(Ell(0.0, 0.0, 5.2, 4.5), Tube([(-1.0, 0.7), (-6.0, 1.9), (-9.8, 2.7)], [3.6, 2.4, 1.35])), GREY, 1, H, lo=1, hi=6, gain=1.04, ambient=0.12, dither=0.0,
                   lines=[[(1.4, 0.6), (3.6, 1.8)], [(0.2, 2.2), (2.2, 3.2)], [(-3.6, 3.0), (-1.4, 3.6)]])]
    if p.jaw > 0.05:
        J = Frame(*H.to_world(-1.0, 2.6), H.a - math.radians(4.0 + p.jaw * 26.0))
        parts += [Part("mouth", Poly([H.to_world(-1.4, 2.6), H.to_world(-5.0, 3.4), H.to_world(-9.0, 3.6), J.to_world(-6.8, 0.6), J.to_world(-0.6, 0.8)]), CR, 0.8, lo=1, hi=1, dither=0.0, outline=False),
                  Part("jaw", Tube([(0.8, 1.0), (-3.4, 1.3), (-6.6, 0.8)], [1.8, 1.4, 1.0]), GREY, 0.7, J, lo=1, hi=3, dither=0.0)]
    parts += [Part("ear", Ell(0.8 * k, -2.4, 3.5 * k, 3.8, flat=0.5), GREY, 5, E, lo=1, hi=5, dither=0.0),
              Part("earin", Ell(0.5 * k, -2.1, 2.4 * k, 2.7, flat=0.4), BL, 6, E, lo=3, hi=5, dither=0.0, outline=False, lines=[[(1.6 * k, -3.6), (1.2 * k, -1.2)]])]
    model(cv, parts)

    def at(x, y):
        wx, wy = H.to_world(x, y)
        return int(math.floor(wx)), int(math.floor(wy))
    x, y = at(-10.8, 1.2 - p.sniff)                                      # the nose
    for dx, dy, ch in ((0, 0, "D"), (1, 0, "E"), (0, 1, "C"), (1, 1, "D"), (0, 2, "A"), (1, 2, "B"), (-1, 0, "B"), (-1, 1, "A"), (0, -1, "B"), (1, -1, "B")):
        cv.dot(x + dx, y + dy, ch)
    x, y = at(-8.2, 4.0)                                                 # two long front teeth
    for dx, dy, ch in ((0, 0, "w"), (1, 0, "L"), (0, 1, "w"), (1, 1, "K"), (0, 2, "K"), (-1, 0, "a"), (-1, 1, "a"), (2, 0, "a"), (2, 1, "a"), (-1, 2, "a"), (1, 2, "a"), (0, 3, "a")):
        cv.dot(x + dx, y + dy, ch)
    x, y = at(-2.6, -0.8)                                                # a small red eye under a heavy brow
    for r, row in enumerate(("aaa.", "kQya", "akQa", ".aa.")):
        for c, ch in enumerate(row):
            if ch != ".":
                cv.dot(x + c - 1, y + r - 2, ch)


def head_alone():
    """His head and neck, for what is left of him."""
    cv = KIT.canvas()
    muzzle(cv, Frame(HIP[0], HIP[1], 0.0), (-14.4, 1.0), Pose("Gore", jaw=0.6, nod=6))
    return cv


def frames():
    """The gallop: the hind feet land together ahead of the hands' last print, push him off, he flies stretched out; the hands land, pull him
    over them, he gathers himself. A planted foot goes back STEP px a frame, exactly the ground's way."""
    out = []
    hind = [(-5.0, 0, 0), (0.0, 0, 0), (5.0, 0, 34), (8.0, -3, 62), (6.0, -4, 50), (1.0, -4, 20), (-4.0, -3, -10), (-7.0, -1, -12)]
    fore = [(3.0, -3), (-3.0, -4), (-8.0, -3), (-9.0, -1), (-6.0, 0), (-1.0, 0), (4.0, 0), (6.0, -2)]
    for f in range(8):
        a = 2 * math.pi * (f + 1) / 8.0
        s = -math.cos(a)                                                 # stretched in frame 3, gathered in frame 7
        h, q = hind[f], fore[f]
        out.append(Pose("Run", bob=(0, 0, 0, -1, 0, 0, 0, -1)[f], pitch=(0, 2, 4, 3, 0, -3, -3, -1)[f], long=s, near=((q[0] - 8.0, q[1]), (h[0] + 6.0, h[1], h[2])),
                        far=((q[0] - 10.4, q[1]), (h[0] + 3.6, h[1], h[2])), nod=(2, 2, 0, -2, -2, 0, 2, 3)[f], jaw=0.45, ear=22, tail=a, up=0.8))
    for k in range(4):                                                   # standing: a breath, a sniff
        out.append(Pose("Idle", bob=(0, 0, 1, 1)[k], tail=(0.0, 0.8, 1.2, 0.6)[k], nod=(0, 0, 2, 2)[k], sniff=(0, 1, 0, 1)[k]))
    out.append(Pose("Air", bob=-1, pitch=12, long=0.8, near=((-17.0, -9), (13.0, -1, 58)), far=((-19.0, -10), (10.6, -2, 58)), nod=4, jaw=0.8, ear=26, tail=2.4, up=-2.0))
    out.append(Pose("Air", bob=-1, pitch=-8, long=0.6, near=((-19.0, -3), (12.0, -7, 40)), far=((-21.4, -2), (9.6, -8, 40)), nod=-4, jaw=0.5, ear=-14, tail=5.0, up=4.0))
    out.append(Pose("Turn", bob=1, pitch=8, long=-0.4, near=((-15.0, 0), (3.0, 0, 0)), far=((-17.0, 0), (6.0, 0, 0)), nod=8, jaw=0.9, ear=-10, tail=3.6, up=1.0))
    out.append(Pose("Turn", bob=0, pitch=34, long=-0.8, near=((-13.0, -14), (4.0, 0, 0)), far=((-15.0, -17), (7.0, 0, 0)), nod=6, jaw=1.0, ear=-14, tail=4.4, up=-1.0))
    return out


# the cart ---------------------------------------------------------------------------------------------------------------------

WHEEL_R, SPOKES, WHEEL_STEPS = 8.0, 6, 4                                 # frames: a quarter of the way from one spoke to the next
POST = (-3.0, -21.0)                                                     # the gun's pivot from the ground under the wheel
BOILER = [check(r, "BOILER") for r in (                                  # the little steam engine that turns the barrels, hung on the back:
    ("...UUUU.", "...UXWU.", "...UXWU.", "..UUUUUU", ".UZYXWWU", "UZYXXWVU", "UUUUUUUU", "UYXaaWVU", "UYXyxWVU", "UYXxaWVU", "UUUUUUUU", ".UWWVVU.", "..UUUU.."),
    ("...UUUU.", "...UXWU.", "...UXWU.", "..UUUUUU", ".UZYXWWU", "UZYXXWVU", "UUUUUUUU", "UYXaxWVU", "UYXyyWVU", "UYXyxWVU", "UUUUUUUU", ".UWWVVU.", "..UUUU.."),
)]                                                                       # its fire door, the flame low and high
STACK = (17.0, -22.0)                                                    # its smoke, from the ground under the wheel


def cart_back(k):
    """Behind the gunner: the far side and the floor, the engine on the back."""
    cv = KIT.canvas()
    cv.plate([(-14, -20), (-11, -21), (11, -15), (11, -9), (-14, -9)], OK, 1, 2, outline=0, lit_outline=0, facet=lambda x, y: -1 if (y + 40) % 4 == 0 else 0)
    cv.rows(12, -21, BOILER[(0, 1, 1, 0)[k % 4]])
    return cv


def cart_front(k):
    """Before the gunner: the near side in planks and iron with a brass rail, the wheel k steps round."""
    cv = KIT.canvas()
    cv.tube([(-12.0, -10.6), (-17.0, -10.8)], [2.6, 2.3], (OK[4], OK[3], OK[2]), OK[0])
    side = [(-15, -19), (-12.6, -20.2), (-5.6, -15.2), (7, -14.4), (12, -15.6), (12.8, -9), (-13.4, -8.6)]
    cv.plate(side, OK, 2, 5, outline=0, lit_outline=1, facet=lambda x, y: -2 if (y + 40) % 4 == 1 else -1 if (x * 7 + (y // 4) * 5) % 13 == 0 else 0)
    cv.tube([(-14.6, -19.0), (-12.2, -19.8), (-5.4, -14.8), (7.0, -14.0), (12.0, -15.2)], [1.6] * 5, (GI[7], GI[5], GI[3]), GI[0])
    for x in (-10, 3, 10):                                               # iron bands, a rivet at each end
        top = -16 if x < -8 else -13
        for y in range(top, -9):
            cv.dot(x, y, "e" if y % 5 else "f")
            cv.dot(x + 1, y, "c")
        cv.dot(x, top + 1, "h")
        cv.dot(x, -10, "h")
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
                    elif d > r - 1.5:
                        c = ST[7 if lit > 0.55 else 5 if lit > 0.0 else 3]
                    elif d > r - 2.4:
                        c = OK[4 if lit > 0.3 else 3 if lit > -0.4 else 2]
                    elif d > r - 2.9:
                        c = OK[0]
                    elif d < 1.1:
                        c = GI[8]
                    elif d < 2.3:
                        c = GI[6 if lit > 0 else 3]
                    elif d < 2.9:
                        c = GI[0]
                    else:
                        a = (math.atan2(dy, dx) - turn) % (2 * math.pi / SPOKES)
                        off = min(a, 2 * math.pi / SPOKES - a) * d
                        if off < 0.85:
                            c = OK[4 if lit > -0.1 else 3]
                        else:
                            continue
                    votes[c] = votes.get(c, 0) + 1
            if sum(votes.values()) >= 8:
                cv.put(x, y, max(votes, key=votes.get))


# the gunner --------------------------------------------------------------------------------------------------------------------
#
# User, 0.69.0: "the rat on the machinegun is visualy confusing and does not look like a rat": nothing hides his face any more. A cream rat,
# so that he stands out from the wood, the brass and the steel: both round ears up, a long snout over the gun, a red eye, front teeth, a red
# rag round his head with its ends flying, pink hands on the grips, a leather vest with a belt of rounds across it. The gun is shorter, all
# steel with a brass band, and stands well in front of him.

AIMS = list(range(-70, 31, 10))
SPINS = 3
HEAD = check((                                                           # H-M: his fur, dark to light
    "..........HHHHHH....",
    "........HHNNNNNNHH..",
    ".......HPQQPPPPNNNH.",
    ".....HHMHHHLKKJJIIH.",
    "..HHHMMLHkQHLKKJJIH.",
    "BBMMMLLLHkkHLKKJJIIH",
    "CBMLLLLLLLLLLKKJJIIH",
    ".HHKKKKKKKLLKKJJIIH.",
    "...HwwHHHHHHKJJIIH..",
    "...HwLH.....HHHHH...",
    "....HH..............",
), "HEAD")
NEAR_EAR = check((
    ".HHHH.",
    "HLKKJH",
    "HKFEJH",
    "HKEEDH",
    ".HDDH.",
    "..HH..",
), "NEAR_EAR")
FAR_EAR = check((
    ".HHH.",
    "HKJJH",
    "HJDCH",
    "HJDCH",
    ".HHH.",
), "FAR_EAR")
RAG = [check(r, "RAG") for r in (                                        # the knot's two ends, flying behind him
    ("PP...", ".PPN.", "PPNNN", ".PP..", "..NN."),
    ("PP...", ".PPP.", ".PNNN", "PPN..", ".NNN."),
    ("PP..N", ".PPNN", "PP...", ".PPN.", "...NN"),
)]
TORSO = check((
    "...HHHHHH..",
    "..HMLLoqqo.",
    ".HMMLLorqpo",
    ".HMZYLorqpo",
    ".HLWZYorqpo",
    ".HLLWZYrqpo",
    ".HKLLWZYqpo",
    "..oUUYXUUo.",
    "..orrqqqpo.",
    "..orqqqppo.",
), "TORSO")
HOUSING = check((
    "aaaaaaa...",
    "ahhggfca..",
    "agYXXWVaaa",
    "afYPPNVafa",
    "aeXXWVVaaa",
    "aeddcccba.",
    ".aaaaaaa..",
), "HOUSING")
BARREL = 13                                                              # the barrels' length, art px


def gun_rows(spin):
    """The gatling gun pointing left: six barrels in a drum (their lights run down as it turns), a steel box with a brass plate, the grips."""
    tones = ("h", "e", "c")
    rows = []
    for r in range(7):
        row = ""
        for c in range(BARREL):
            v = r - 3
            ring = c in (1, 2) or c == 8
            half = 3 if ring else 2
            if abs(v) > half:
                row += "."
            elif abs(v) == half:
                row += "U" if ring else "a"
            elif c == 0:
                row += "a" if (v + 2 + spin) % 2 else "g"                # the bores
            elif ring:
                row += "Z" if v < 0 else "X" if v < 1 else "V"
            else:
                row += tones[(v + 2 + spin) % 3]
        rows.append(row + HOUSING[r])
    return check(tuple(rows), "gun")


GUNS = [gun_rows(s) for s in range(SPINS)]
GRIP = (BARREL + 3.0, 4.0)                                               # what turns on the post
HANDS = (BARREL + 9.0, 3.5)                                              # where his hands hold it
PAW = check((
    ".BB.",
    "BFEB",
    "BEDB",
    ".BB.",
), "PAW")
SEAT = (13.0, 0.0)                                                      # his chest from the pivot: well behind the gun


def gunner(a, spin):
    """The gunner and his gun at one angle, the origin on the post's top (the pivot), shooting to the left. Returns (cell, the muzzle)."""
    cv = KIT.canvas()
    up, down = max(0.0, -a / 70.0), max(0.0, a / 30.0)                   # up: he sinks back under it; down: he rises over it
    bx, by = int(round(SEAT[0] + 1.0 * up - 1.0 * down)), int(round(SEAT[1] + 1.0 * up - 2.0 * down))
    cv.tube([(0.0, 2.0), (0.0, 12.0)], [3.0, 3.8], (ST[6], ST[4], ST[2]), ST[0])                           # the post
    hx, hy = bx - 13 + int(round(2.0 * up)), by - 14
    back = point((0.0, 0.0), GRIP, a, *HANDS)
    # the far arm, the body, the ears, the head
    sleeve = (IV[4], IV[3], IV[2])
    elbow, far_hand = bend((bx - 2.0, by - 1.0), (back[0] - 0.6, back[1] - 1.0), 4.4, 4.2, -1)
    cv.tube([(bx - 2.0, by - 1.0), elbow, far_hand], [3.0, 2.6, 2.2], (IV[3], IV[2]), IV[0])
    cv.rows(bx - 6, by - 4, TORSO)
    cv.rows(hx + 18, hy + 1, RAG[spin % 3])
    cv.rows(hx + 7, hy - 3, FAR_EAR)
    cv.rows(hx, hy, HEAD)
    cv.rows(hx + 13, hy - 3, NEAR_EAR)
    cv.turned(GUNS[spin], GRIP, a, (0.0, 0.0), "a")
    elbow, near_hand = bend((bx + 1.0, by + 0.0), (back[0] + 0.4, back[1] + 0.6), 4.6, 4.4, -1)
    cv.tube([(bx + 1.0, by + 0.0), elbow, near_hand], [3.4, 3.0, 2.4], sleeve, IV[0])
    cv.rows(near_hand[0] - 2, near_hand[1] - 2, PAW)
    return cv, point((0.0, 0.0), GRIP, a, 0.0, 3.5)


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


PULLER_X, CART_X = -18.0, 18.0                                           # both from the ground under the hitbox's middle
SHAFT = ((-1.0, -8.6), (-16.0, -10.8))                                   # the shaft's ends: from the war rat's origin, from the cart's


def together(p, k=0, a=-10, spin=0, gun_flip=False):
    """All of it as the game shows it, for previews."""
    cv = KIT.canvas()
    cart, pull = int(CART_X), int(PULLER_X)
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
    cv.tube([(pull + SHAFT[0][0], SHAFT[0][1]), (cart + SHAFT[1][0], SHAFT[1][1])], [2.4, 2.4], (OK[4], OK[3], OK[2]), OK[0])
    cv.over(cart_front(k), cart, 0)
    cv.over(near, pull, 0)
    return cv
