"""Bezorro as a jointed model (D4), 0.70.0: the user's own beetle samurai (the 53 x 84 px sprite in previous/make_bezorro_art_0-55-2.py,
BASE_GRID) rebuilt part for part in the same colours, so that his whole body can move: hips, a back that bends, a head with its two horns,
arms and legs with joints, plates that hang and lag, a rope with its tassels, the wing cases on his back, a katana with a curve.

Smooth shapes are lit once from the top-left and brought to pixels part by part (art/templates/sculpt.py); what must stay crisp at this size
(the silver edges of the plates, the gold rivets, the eye, the blade) is drawn on them as pixels afterwards, along the same bones. Everything
is in art px, facing left, y down, the origin on the ground under his hips; angles of a blade: 0 points left, 90 up, 180 right, -90 down.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
import sculpt  # noqa: E402
from partkit import Kit, bend  # noqa: E402
from sculpt import Ell, Frame, Part, Poly, Tube  # noqa: E402

INK = (18, 7, 28)
CHITIN = [INK, (35, 29, 63), (62, 56, 116), (89, 71, 136), (94, 92, 175), (111, 107, 187), (135, 128, 201), (198, 189, 255)]
PEWTER = [INK, (46, 46, 57), (74, 65, 96), (88, 79, 109), (130, 121, 147), (149, 143, 161), (165, 156, 184), (172, 171, 178), (215, 215, 219), (238, 241, 243)]
TEAL = [INK, (32, 40, 56), (46, 64, 76), (63, 98, 102), (79, 118, 120), (104, 148, 149), (178, 206, 200)]
LILAC = [INK, (40, 32, 62), (89, 71, 136), (150, 114, 180), (192, 156, 215), (198, 189, 255)]
GOLD = [(43, 26, 14), (114, 74, 27), (181, 131, 11), (205, 163, 63), (248, 210, 70), (255, 250, 222)]
EMBER = [(42, 18, 12), (94, 40, 23), (154, 60, 24), (203, 83, 22), (236, 113, 40), (255, 199, 90)]
CREAM = [(52, 38, 30), (112, 78, 60), (161, 124, 116), (226, 190, 169), (250, 246, 230)]
BLADE = [INK, (61, 66, 78), (102, 109, 123), (155, 163, 175), (195, 200, 205), (238, 241, 243), (255, 255, 255)]
AETHER = [(34, 26, 69), (70, 58, 147), (124, 107, 224), (198, 189, 255), (238, 241, 243), (255, 255, 255)]
KIT = Kit({"0": INK}, [CHITIN, PEWTER, TEAL, LILAC, GOLD, EMBER, CREAM, BLADE, AETHER])

CW, CH, CX, CY = 236, 176, 128, 128              # the canvas a pose is modelled on and the origin in it
THIGH, SHIN, UPPER, FORE = 12.5, 13.5, 9.5, 10.5
HILT, STEEL_LEN = 11.0, 37.0                      # the katana: its grip and its blade
SCABBARD = 30.0


def rot(x, y, deg):
    a = math.radians(deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def way(angle):
    """The unit vector of a blade angle (0 left, 90 up)."""
    a = math.radians(angle)
    return -math.cos(a), -math.sin(a)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(a, b, t):
    return tuple(lerp(p, q, t) for p, q in zip(a, b))


class Pose:
    """One frame, all from the ground point under his hips at rest (art px, degrees).
    hip: where his hips are (rest (0, -28)); lean: his back forwards (+) or back; bow: the upper back on top of that; nod: his head down (+);
    far, near: his feet (x, lift, toe down) (far: his right one, the front one); hands: "hilt" (the right hand on the sheathed hilt), the right
    hand's place, or ("arm", angle, length) from its shoulder; blade: its angle, or None for sheathed; both: the left hand on the grip too; off: the left hand's place, "sheath" on the scabbard;
    scab: the scabbard's angle off its rest; plates: how far the shoulder and hip plates swing back (degrees); cloth: how far the tassels stream back;
    eye: 0 out, 1 lit, 2 flaring; shell: "shut", "open" or None; crack: 0-3, light breaking through him; out: how far the blade is out of the
    scabbard, 0-1, while sheathed; jut: the elbow's side of the sword arm; sag, sway, twist: whole pixels, for breathing and walking (the shoulder
    plates down, the tassels' ends aside, the shoulders against each other); gone: parts no longer on him; steel: how much of the
    blade's length shows (less while it sweeps towards us)."""

    def __init__(self, name, hip=(0, -28), lean=0.0, bow=0.0, nod=0.0, far=(-9, 0, 0), near=(9, 0, 0), hand="hilt", blade=None, both=False, off="sheath", scab=0.0,
                 plates=0.0, cloth=0.0, eye=1, shell="shut", crack=0, out=0.27, jut=1, knees=(1, 1), head=(0, 0), sag=0, sway=0, twist=0, gone=(), steel=1.0):
        self.__dict__.update(locals())
        del self.__dict__["self"]


class Rig:
    """Where a pose puts every bone."""

    def __init__(self, p):
        self.p = p
        self.hip = p.hip
        self.pelvis = Frame(p.hip[0], p.hip[1], math.radians(-p.lean * 0.35))
        self.waist = Frame(*self.pelvis.to_world(0, -5), math.radians(-p.lean))
        self.chest = Frame(*self.waist.to_world(0, -10.5), math.radians(-p.lean - p.bow))
        nx, ny = self.chest.to_world(-2.0, -17.0)
        self.head = Frame(nx + p.head[0], ny + p.head[1], math.radians(-p.lean * 0.45 - p.bow * 0.5 - p.nod))
        fx, fy = self.chest.to_world(-10.5, -8.5)
        self.far_shoulder = (fx - p.twist, fy)
        fx, fy = self.chest.to_world(8.5, -8.0)
        self.near_shoulder = (fx + p.twist, fy)
        # the scabbard at his left hip (the near side): its mouth in front of the belly, its end behind him
        sa = -15.0 + p.scab - p.lean * 0.6                      # degrees, pointing back (right) and down
        self.mouth = self.waist.to_world(-1.0, 1.5)
        self.scab_dir = rot(1.0, 0.0, -sa)
        # the sword
        if p.blade is None:
            back = (-self.scab_dir[0], -self.scab_dir[1])
            slide = p.out * STEEL_LEN
            self.guard = (self.mouth[0] + back[0] * (2.0 + slide), self.mouth[1] + back[1] * (2.0 + slide))
            self.grip_dir = back                                 # from the guard to the pommel
            hand = (self.guard[0] + back[0] * 4.4, self.guard[1] + back[1] * 4.4)
            if p.hand != "hilt":
                hand = self.reach(p.hand)
            self.blade_dir = self.scab_dir
        else:
            hand = self.reach(p.hand)
            self.blade_dir = way(p.blade)
        self.elbow, self.hand = bend(self.far_shoulder, hand, UPPER, FORE, p.jut)
        if p.blade is not None:
            d = self.blade_dir
            self.guard = (self.hand[0] + d[0] * 3.0, self.hand[1] + d[1] * 3.0)
            self.grip_dir = (-d[0], -d[1])
        # the left hand
        if p.both:
            off = (self.hand[0] + self.grip_dir[0] * 4.6, self.hand[1] + self.grip_dir[1] * 4.6)
        elif p.off == "sheath":
            off = (self.mouth[0] + self.scab_dir[0] * 7.5, self.mouth[1] + self.scab_dir[1] * 7.5)
        else:
            off = p.off
        self.off_elbow, self.off_hand = bend(self.near_shoulder, off, UPPER, FORE, -1)
        # the legs
        self.hips = (self.pelvis.to_world(-5.0, 1.0), self.pelvis.to_world(5.0, 1.0))
        self.legs = []
        for k, foot in enumerate((p.far, p.near)):
            x, lift, toe = foot
            ax, ay = rot(1.0 if k == 0 else 0.0, -5.0, -toe)
            ankle = (x + ax, -lift + ay)
            knee, ankle = bend(self.hips[k], ankle, THIGH, SHIN, p.knees[k])
            self.legs.append((knee, ankle, (ankle[0] - ax, ankle[1] - ay), toe))
        self.steel = STEEL_LEN * p.steel
        self.tip = (self.guard[0] + self.blade_dir[0] * self.steel, self.guard[1] + self.blade_dir[1] * self.steel)

    def reach(self, hand):
        """("arm", angle, length): that far from the sword arm's shoulder, the angle as a blade's; else a place as it is."""
        if hand[0] != "arm":
            return hand
        d = way(hand[1])
        return self.far_shoulder[0] + d[0] * hand[2], self.far_shoulder[1] + d[1] * hand[2]


# ---- shapes ----------------------------------------------------------------------------------------------------------------------------------


class Plates:
    """Parts and the crisp pixels drawn over them: `trim` lines (in the part's frame, a colour, a width) and rivets."""

    def __init__(self):
        self.parts, self.trims, self.dots, self.borders = [], [], [], []

    def add(self, part, trims=(), dots=()):
        self.parts.append(part)
        self.trims += [(part.name, part.frame, line, col) for line, col in trims]
        self.dots += [(part.name, part.frame, x, y, col) for x, y, col in dots]
        return part


def plate(P, name, pts, z, frame, lo=2, hi=5, tilt=(-0.35, -0.35), ramp=TEAL, silver=6, rivets=(), edge=None, dark=False, lines=(), width=1.15, laces=()):
    """A flat lacquered plate: its tone from the way it leans, a silver border inside its outline along `edge` (all but the first side when
    None), the cords it hangs by (`laces`)."""
    n = len(pts)
    edge = edge if edge is not None else [(pts[i], pts[(i + 1) % n]) for i in range(1, n)]
    s = silver - (2 if dark else 0)
    P.add(Part(name, Bent(pts, tilt), ramp, z, frame, lo=lo, hi=hi, gain=1.0, ambient=0.06, dither=0.0, lines=list(lines)), (),
          [(x, y, GOLD[4 if not dark else 2]) for x, y in rivets])
    P.borders.append((name, frame, list(edge), PEWTER[s], width))
    for x, y in laces:
        P.dots.append((name, frame, x, y, TEAL[2 if not dark else 1]))


class Bent(Poly):
    """A plate with a little curve across it, so that it shades from one side to the other."""

    def __init__(self, pts, tilt=(0.0, 0.0), curve=0.75):
        super().__init__(pts, tilt)
        x0, y0, x1, y1 = self.bbox()
        self.c, self.r = ((x0 + x1) / 2, (y0 + y1) / 2), (max(1.0, (x1 - x0) / 2), max(1.0, (y1 - y0) / 2))
        self.curve = curve

    def sample(self, lx, ly):
        if super().sample(lx, ly) is None:
            return None
        nx = self.tilt[0] + (lx - self.c[0]) / self.r[0] * self.curve
        ny = self.tilt[1] + (ly - self.c[1]) / self.r[1] * self.curve
        m = math.sqrt(nx * nx + ny * ny + 1.0)
        return nx / m, ny / m, 1.0 / m


def legs(P, r, k, dark):
    """One leg: thigh, knee, greave, the clawed foot. k 0: the far one."""
    knee, ankle, foot, toe = r.legs[k]
    z = 1.0 if k == 0 else 2.0
    d = 1 if dark else 0
    hip = r.hips[k]
    P.add(Part("thigh%d" % k, Tube([hip, knee], [3.6, 3.0]), PEWTER, z, lo=1, hi=4 - d, dither=0.0))
    F = Frame(ankle[0], ankle[1], math.atan2(knee[1] - ankle[1], knee[0] - ankle[0]) + math.pi / 2)
    n = math.hypot(knee[0] - ankle[0], knee[1] - ankle[1])
    P.add(Part("greave%d" % k, Tube([(0, 1.0), (0, -n * 0.55), (0, -n + 1.5)], [2.6, 3.4, 3.5]), TEAL, z + 0.2, F, lo=2 - d, hi=5 - d, gain=0.95, dither=0.0,
               lines=[[(-3.0, -n * 0.40), (0.0, -n * 0.34), (3.0, -n * 0.40)]]),
          [([(-3.0, -n * 0.66), (3.4, -n * 0.66)], PEWTER[6 - 2 * d])])
    P.add(Part("knee%d" % k, Ell(0, 0, 3.5, 3.5), CHITIN, z + 0.4, Frame(knee[0], knee[1], 0), lo=2, hi=5 - d, gain=0.95, dither=0.0))
    G = Frame(foot[0], foot[1], math.radians(-toe))
    if k == 0:                                                 # side on: two long claws forward, the spur behind
        P.add(Part("spur%d" % k, Tube([(1.0, -3.0), (4.4, -1.4), (6.2, -1.0)], [2.0, 1.5, 0.9]), CHITIN, z + 0.3, G, lo=1, hi=4, dither=0.0))
        P.add(Part("claw%da" % k, Tube([(0.5, -3.6), (-5.0, -4.0), (-8.6, -1.3)], [2.6, 2.0, 1.2]), CHITIN, z + 0.5, G, lo=2, hi=5, dither=0.0))
        P.add(Part("claw%db" % k, Tube([(1.6, -2.8), (-2.0, -2.6), (-4.8, -1.2)], [2.2, 1.7, 1.2]), CHITIN, z + 0.6, G, lo=2, hi=5, gain=0.95, dither=0.0))
    else:                                                      # towards us: three claws spread
        P.add(Part("claw%da" % k, Tube([(0, -4.0), (-3.6, -3.4), (-5.4, -1.2)], [2.4, 1.9, 1.3]), CHITIN, z + 0.5, G, lo=2, hi=5, gain=0.95, dither=0.0))
        P.add(Part("claw%dc" % k, Tube([(0.4, -4.0), (4.4, -3.4), (6.6, -1.2)], [2.4, 1.8, 1.2]), CHITIN, z + 0.5, G, lo=1, hi=4, dither=0.0))
        P.add(Part("claw%db" % k, Tube([(0.2, -4.6), (0.6, -2.4), (0.8, -1.2)], [2.5, 2.0, 1.4]), CHITIN, z + 0.6, G, lo=2, hi=5, gain=0.95, dither=0.0))


def skirt(P, r, p):
    """The hip plates, two rows each, that hang from the belt and swing."""
    s = p.plates
    for name, x, w, z, a, rows, dark in (("tassetf", -9.0, 5.0, 2.6, -14.0, 2, True), ("tassetm", -1.0, 5.6, 2.8, 0.0, 3, False), ("tassetn", 7.6, 6.4, 3.4, 13.0, 3, False)):
        x0, y0 = r.pelvis.to_world(x, -3.0)
        base = r.pelvis.a * 0.5 + math.radians(-a - s * (0.5 if name == "tassetm" else 0.8 if name == "tassetf" else 1.0))
        F = Frame(x0, y0, base)
        for k in range(rows - 1, -1, -1):
            y = k * 4.4
            g = w + k * 0.9
            pts = [(-g + 0.6, y), (g - 0.6, y), (g + 0.6, y + 4.6), (g * 0.4, y + 6.4), (-g * 0.45, y + 5.8), (-g - 0.5, y + 5.0)]
            plate(P, "%s%d" % (name, k), pts, z - k * 0.1 + 0.3, F, lo=2 if dark else 3, hi=4 if dark else 5, edge=[(pts[2], pts[3]), (pts[3], pts[4]), (pts[4], pts[5])],
                  silver=6, dark=dark, tilt=(-0.2, -0.5 + 0.2 * k), laces=[(q, y + 2.0) for q in (-g * 0.55, 0.0, g * 0.55)] if k else ())


def rope(P, r, p):
    """The shrine rope round his waist, its knot and two tassels."""
    W = r.waist
    P.add(Part("rope", Tube([(-8.6, -1.4), (-3.0, 0.6), (3.0, 0.4), (8.4, -2.0)], [2.2, 2.5, 2.5, 2.2]), LILAC, 5.0, W, lo=3, hi=4, gain=0.9, dither=0.0,
               lines=[[(x, -4.0), (x - 2.0, 3.4)] for x in (-5.2, -2.2, 0.8, 3.8, 6.6)]))
    kx, ky = W.to_world(-3.0, 1.6)
    c = p.cloth
    for name, x, len_, z, lag in (("tasself", -3.0, 13.0, 5.2, 0.8), ("tasseln", 2.0, 14.5, 5.3, 1.0)):
        a = math.radians(-c * lag + (17 if x < 0 else -19))
        pts, w = [(kx + x, ky)], []
        ang = a
        for k in range(5):                                    # it hangs from the knot and streams back, more towards its end
            seg = len_ / 5
            ang += math.radians(-c * 0.16 * lag)
            pts.append((pts[-1][0] - math.sin(ang) * seg + (p.sway if k == 3 else 0), pts[-1][1] + math.cos(ang) * seg))
        n = len(pts)
        P.add(Part(name, Tube(pts, [2.1, 2.1, 2.2, 2.3, 2.4, 2.1]), LILAC, z, lo=3, hi=4, gain=0.9, dither=0.0,
                   lines=[[(q[0] - 2.4, q[1] + (0.8 if k % 2 else -0.8)), (q[0] + 2.4, q[1] - (0.8 if k % 2 else -0.8))] for k, q in enumerate(pts[1:n], 1)]))
    P.add(Part("knot", Ell(0, 0, 3.4, 2.8), LILAC, 5.6, Frame(kx, ky, 0), lo=3, hi=4, dither=0.0, lines=[[(-1.6, -1.4), (1.2, 1.4)]]))


def body(P, r, p):
    """The cuirass over ringed belly plates, the gorget."""
    W, C = r.waist, r.chest
    for k, (y, w) in enumerate(((-0.6, 7.6), (-4.0, 8.2), (-7.4, 8.8))):
        P.add(Part("ring%d" % k, Ell(-0.6, y, w, 3.4, 0.25), PEWTER, 3.8 + k * 0.1, W, lo=2, hi=5, gain=0.95, ambient=0.05, dither=0.0))
    P.add(Part("chest", Ell(-1.4, -6.6, 10.6, 8.6, 0.12), PEWTER, 4.4, C, lo=2, hi=6, gain=1.0, ambient=0.05, dither=0.0,
               lines=[[(-9.0, -2.4), (-4.0, 0.2), (2.0, 0.0), (7.0, -2.6)], [(1.6, -13.0), (2.4, -8.0), (1.6, -2.0)]]),
          [([(-7.0, -9.4), (-3.2, -10.6), (-0.6, -9.0)], PEWTER[8]), ([(-7.6, -6.0), (-3.6, -5.2), (-0.8, -6.4)], PEWTER[8]), ([(-7.0, -8.6), (-4.0, -9.6)], PEWTER[8]),
           ([(-6.4, -2.8), (-2.6, -1.8)], PEWTER[7]), ([(3.8, -10.4), (6.0, -8.6)], PEWTER[6])], [(4.8, -5.2, GOLD[2]), (-7.4, -11.0, GOLD[2])])
    P.add(Part("gorget", Tube([(-6.4, -13.2), (-1.0, -12.2), (5.0, -13.6)], [2.3, 2.7, 2.5]), PEWTER, 4.8, C, lo=2, hi=5, dither=0.0))


def collar(P, r):
    """The neck guard: two silver bands behind the head, riveted in gold."""
    H = r.head
    for k, (pts, dots) in enumerate((([(5.0, -1.6), (9.4, -5.0), (12.8, -9.4), (16.2, -8.8), (15.8, -5.2), (11.8, -1.4), (6.6, 2.0)], ((13.9, -7.0), (11.0, -3.4))),
                                     ([(3.4, 4.0), (8.0, 0.4), (12.4, -2.6), (17.2, -3.0), (17.0, 0.6), (12.4, 2.8), (5.0, 6.6)], ((10.4, 0.6), (11.4, 0.6))))):
        P.add(Part("collar%d" % k, Bent(pts, (-0.35, -0.35), 0.5), PEWTER, 7.35 + k * 0.05, H, lo=5, hi=7, gain=1.0, dither=0.0),
              [([(6.4, 0.6 + k * 5.0), (11.6 + k * 0.6, -2.6 + k * 4.4), (15.6 + k, -6.4 + k * 5.4)], PEWTER[4])], [(x, y, GOLD[4]) for x, y in dots])


def head(P, r, p):
    H = r.head
    # the face, deep under the brow
    P.add(Part("jaw", Poly([(-7.6, 3.0), (-2.0, 3.6), (2.6, 4.4), (1.4, 7.6), (-2.6, 8.8), (-6.4, 7.0)], (-0.5, -0.3)), PEWTER, 6.6, H, lo=2, hi=3, dither=0.0,
               lines=[[(-6.8, 5.4), (1.6, 6.0)], [(-3.4, 3.8), (-3.0, 8.4)]]))
    P.add(Part("face", Ell(-1.0, 2.8, 6.6, 2.6, 0.2), PEWTER, 6.7, H, lo=1, hi=1, dither=0.0, outline=False))
    P.add(Part("skull", Ell(0.6, -1.2, 9.4, 4.4), CHITIN, 7.2, H, lo=2, hi=5, gain=0.95, ambient=0.05, dither=0.0,
               lines=[[(-1.0, -4.8), (1.4, -1.4), (2.6, 2.4)]]))
    # the thorax's horn, behind, its three notches
    big = [(7.2, 0.6), (8.2, -5.4), (8.4, -11.4), (7.4, -16.6), (5.0, -20.2), (1.6, -20.4)]
    P.add(Part("bighorn", Tube(big, [4.4, 3.7, 3.2, 2.8, 2.3, 1.4]), CHITIN, 7.0, H, lo=2, hi=5, gain=0.85, bias=-0.08, ambient=0.05, dither=0.0))
    for k, (x, y) in enumerate(((4.6, -12.6), (4.6, -6.6))):
        P.add(Part("notch%d" % k, Tube([(x + 2.0, y + 0.6), (x - 0.4, y - 0.6)], [1.9, 1.1]), CHITIN, 7.05, H, lo=3, hi=5, dither=0.0))
    # his own horn, sweeping forward and up
    horn = [(2.4, -1.4), (-5.0, -0.6), (-11.0, -2.2), (-15.0, -6.4), (-15.4, -11.4), (-11.4, -14.6)]
    P.add(Part("horn", Tube(horn, [2.8, 3.1, 3.3, 3.1, 2.6, 1.6]), CHITIN, 7.6, H, lo=2, hi=6, gain=0.95, ambient=0.04, dither=0.0,
               lines=[[(-1.6, -4.4), (-2.2, 2.4)], [(-4.4, -4.0), (-5.2, 2.8)]]))
    # the crest: a gold blade in a silver mount
    P.add(Part("crest", Poly([(-7.8, -2.4), (-7.4, -8.6), (-5.6, -10.4), (-4.4, -8.0), (-3.8, -2.6)], (-0.3, -0.2)), PEWTER, 7.8, H, lo=5, hi=7, dither=0.0),
          [([(-5.8, -8.4), (-5.8, -3.4)], GOLD[4])])


def sode(P, r, p, near):
    """A shoulder's plates, hung from it over the upper arm, one row over the next."""
    if near:
        sx, sy = r.near_shoulder
        arm = math.atan2(r.off_elbow[1] - sy, r.off_elbow[0] - sx) - math.pi / 2
        F = Frame(sx, sy + p.sag, r.chest.a * 0.45 + max(-0.45, min(0.45, arm * 0.22)) + math.radians(-p.plates * 0.6))
        rows = (([(-5.6, -0.8), (-1.0, -4.0), (4.6, -4.4), (8.6, -0.4), (9.4, 3.6), (4.6, 3.0), (1.0, 6.4), (-2.6, 5.4), (-5.0, 3.0)], 9.0, 0.0),
                ([(0.6, 4.4), (8.6, 2.4), (12.4, 5.0), (12.0, 9.0), (7.4, 8.4), (3.6, 11.6), (-1.0, 10.4), (-1.8, 7.8)], 8.8, 0.5),
                ([(1.8, 10.6), (9.0, 7.6), (12.8, 10.0), (12.0, 14.0), (7.6, 13.4), (4.2, 16.4), (0.2, 15.2), (-0.4, 12.8)], 8.6, 1.0),
                ([(0.6, 15.4), (8.0, 12.8), (11.2, 15.0), (10.0, 18.8), (6.2, 18.2), (3.0, 21.0), (-0.8, 19.8), (-1.2, 17.6)], 8.4, 1.4))
        for k in range(len(rows) - 1, -1, -1):
            pts, z, lag = rows[k]
            G = Frame(F.x, F.y, F.a + math.radians(-p.plates * 0.25 * lag))
            n = len(pts)
            plate(P, "soden%d" % k, pts, z, G, lo=3, hi=5, tilt=(-0.25, -0.35 + 0.1 * k), silver=7 if k == 0 else 6,
                  edge=[(pts[i], pts[(i + 1) % n]) for i in range(3, n)], rivets=((6.2, 0.8), (0.6, 3.6)) if k == 0 else ((9.6, 6.4),) if k == 1 else (),
                  laces=() if k == 0 else [(lerp(pts[0][0], pts[2][0], q), lerp(pts[0][1], pts[2][1], q) + 2.0) for q in (0.22, 0.50, 0.78)],
                  lines=[[(-3.6, 0.6), (1.4, -1.8), (6.4, -2.0)]] if k == 0 else ())
    else:
        sx, sy = r.far_shoulder
        arm = math.atan2(r.elbow[1] - sy, r.elbow[0] - sx) - math.pi / 2
        F = Frame(sx, sy + p.sag, r.chest.a * 0.5 + max(-1.4, min(1.4, arm * 0.55)) + math.radians(-p.plates * 0.5))
        for k, (pts, z) in enumerate((([(-3.4, -3.4), (1.6, -4.2), (4.2, -1.6), (3.4, 3.0), (-1.4, 4.4), (-5.8, 4.0), (-6.2, 0.2)], 5.9),
                                      ([(-4.6, 3.0), (3.0, 2.2), (3.0, 5.8), (-1.6, 8.4), (-6.0, 7.0)], 5.8))):
            n = len(pts)
            plate(P, "sodef%d" % k, pts, z, F, lo=3 - k, hi=5 - k, tilt=(-0.45, -0.35), silver=6, edge=[(pts[i], pts[(i + 1) % n]) for i in range(1 if k == 0 else 2, n)],
                  rivets=((-2.6, 1.8),) if k == 0 else ())


def arm(P, shoulder, elbow, hand, z, near):
    d = 0 if near else 0
    name = "n" if near else "f"
    P.add(Part("upper" + name, Tube([shoulder, elbow], [2.9, 2.6]), PEWTER, z, lo=1, hi=4 + d, dither=0.0))
    F = Frame(elbow[0], elbow[1], math.atan2(hand[1] - elbow[1], hand[0] - elbow[0]))
    n = math.hypot(hand[0] - elbow[0], hand[1] - elbow[1])
    P.add(Part("vambrace" + name, Tube([(0.5, 0), (n * 0.5, 0), (n - 1.6, 0)], [2.8, 3.2, 2.4]), TEAL, z + 0.2, F, lo=2, hi=5, gain=0.95, dither=0.0),
          [([(n - 2.8, -2.6), (n - 2.8, 2.6)], PEWTER[6])])
    P.add(Part("elbow" + name, Ell(0, 0, 2.6, 2.6), CHITIN, z + 0.3, Frame(elbow[0], elbow[1], 0), lo=2, hi=5, gain=0.95, dither=0.0))


def fist(P, at, along, z, name):
    """A gauntlet closed round a grip that runs `along`."""
    F = Frame(at[0], at[1], math.atan2(along[1], along[0]))
    P.add(Part("fist" + name, Ell(0, 0, 2.7, 3.0, 0.2), CHITIN, z, F, lo=2, hi=5, gain=1.0, dither=0.0, lines=[[(-0.9, -2.6), (-0.9, 2.4)], [(1.1, -2.6), (1.1, 2.4)]]))


def shell(P, r, p):
    """The wing cases, shut on his back: the near one a long curved shield behind his shoulder, a pale inner edge, the dark between them."""
    C = r.chest
    F = Frame(*C.to_world(8.0, -14.0), C.a * 0.72 + math.radians(-p.plates * 0.35))
    dark = [(-4.0, 6.0), (3.0, 0.0), (9.0, 8.0), (12.0, 22.0), (10.0, 38.0), (6.0, 45.0), (0.0, 44.0), (-4.0, 30.0)]
    P.add(Part("shellin", Poly(dark, (0.4, 0.2)), CHITIN, 0.1, F, lo=1, hi=1, dither=0.0))
    out = [(-0.6, -2.6), (4.4, -3.6), (9.0, -0.6), (12.6, 7.0), (14.6, 17.0), (14.6, 28.0), (12.6, 38.0), (10.0, 46.0), (8.0, 42.0), (9.6, 32.0), (9.8, 21.0), (7.6, 10.0), (3.0, 2.4)]
    P.add(Part("shellout", Bent(out, (0.15, -0.30), 1.0), CHITIN, 0.4, F, lo=2, hi=5, gain=0.95, ambient=0.05, dither=0.0,
               lines=[[(5.0, -1.0), (9.6, 6.0), (12.0, 16.0), (12.2, 27.0), (11.0, 37.0)], [(8.6, 2.6), (10.8, 9.0)]]),
          [([(3.6, -1.8), (6.6, 0.4), (8.6, 3.6)], CHITIN[6]), ([(12.6, 13.0), (13.2, 18.0)], CHITIN[5])])
    P.add(Part("shellrim", Tube([(0.4, 0.6), (4.8, 6.0), (7.2, 14.0), (7.8, 24.0), (7.2, 34.0), (6.0, 44.0)], [0.9, 1.2, 1.3, 1.5, 2.2, 2.4]), PEWTER, 0.5, F, lo=4, hi=6,
               gain=1.0, dither=0.0, outline="outer", lines=[[(6.0, 33.0), (5.0, 45.0)]]))


# ---- crisp work over the parts ------------------------------------------------------------------------------------------------------------------


def segment(a, b):
    """The pixels of a line without corners."""
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 1
    out = []
    for k in range(n + 1):
        q = (int(math.floor(lerp(a[0], b[0], k / n))), int(math.floor(lerp(a[1], b[1], k / n))))
        if out and q == out[-1]:
            continue
        if len(out) > 1 and abs(q[0] - out[-2][0]) == 1 and abs(q[1] - out[-2][1]) == 1:
            out.pop()
        out.append(q)
    return out


def apart(x, y, a, b):
    """How far a point is from a line's stretch."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * ex + (y - a[1]) * ey) / (ex * ex + ey * ey or 1e-9)))
    return math.hypot(x - a[0] - ex * t, y - a[1] - ey * t)


def paint(cv, P, owner):
    """Borders, trims and rivets, only where their own part shows."""
    mine = {}
    for (x, y), name in owner.items():
        mine.setdefault(name, []).append((x - CX, y - CY))
    for name, F, edge, col, width in P.borders:
        for q in mine.get(name, ()):
            if cv.px[q] == INK:
                continue
            lx, ly = F.to_local(q[0] + 0.5, q[1] + 0.5)
            if min(apart(lx, ly, a, b) for a, b in edge) <= 0.85 + width:
                cv.px[q] = col
    for name, F, line, col in P.trims:
        for a, b in zip(line, line[1:]):
            for q in segment(F.to_world(*a), F.to_world(*b)):
                if owner.get((q[0] + CX, q[1] + CY)) == name and cv.px.get(q) != INK:
                    cv.px[q] = col
    for name, F, x, y, col in P.dots:
        q = F.to_world(x, y)
        q = (int(math.floor(q[0])), int(math.floor(q[1])))
        if owner.get((q[0] + CX, q[1] + CY)) == name:
            cv.px[q] = col


def model(cv, P):
    cells, _, owner = sculpt.render(P.parts, CW, CH, CX, CY, inked=True)
    for (x, y), c in cells.items():
        cv.put(x - CX, y - CY, c)
    paint(cv, P, owner)
    return owner


def eye(cv, r, p):
    """Two gold slits under the brow, the near one long; a flare runs off it."""
    if p.eye <= 0:
        return []
    H = r.head
    pts = []
    for (x, y, col) in ((-0.6, 4.0, GOLD[4]), (0.4, 3.8, GOLD[5]), (1.4, 3.2, GOLD[4]), (2.4, 2.4, GOLD[4]), (0.4, 4.8, GOLD[2]), (1.4, 4.4, GOLD[2]), (-5.0, 3.6, GOLD[4]),
                        (-4.2, 4.0, GOLD[2])):
        q = H.to_world(x, y)
        pts.append((int(math.floor(q[0])), int(math.floor(q[1])), col))
    if p.eye > 1:
        for k in range(1, 7):
            q = H.to_world(2.4 + k, 2.4 - k * 0.45)
            pts.append((int(math.floor(q[0])), int(math.floor(q[1])), GOLD[5] if k < 3 else GOLD[4] if k < 5 else GOLD[3]))
    for x, y, c in pts:
        cv.put(x, y, c)
    return pts


def katana(cv, guard, d, length=STEEL_LEN, curve=2.6, grip=True, tip=True, gleam=None):
    """The sword, drawn along its own line: a thin curved blade (its edge outside the curve, bright; a grey back), a gold guard, a grip wrapped in
    ember with a gold pommel. d: the way the blade points."""
    ux, uy = d
    ex, ey = uy, -ux                                          # across the blade; the edge is on the outside of the curve, away from the wielder's back
    if ey > 0 or (abs(ey) < 1e-6 and ex > 0):
        pass
    side = -1.0 if (ux * 0 + uy) == 0 else 1.0
    cells = {}
    steps = int(length * 3)
    for k in range(steps + 1):
        t = k / steps
        s = t * length
        bow = -curve * (4 * t * (1 - t)) * 0.0 - curve * t * t  # it curves back towards its tip
        half = 1.45 if t < 0.86 else 1.45 * (1 - (t - 0.86) / 0.14) + 0.25
        for j in range(-6, 7):
            w = j / 6 * half
            x = guard[0] + ux * (s + 1.0) + ex * (w + bow)
            y = guard[1] + uy * (s + 1.0) + ey * (w + bow)
            q = (int(math.floor(x)), int(math.floor(y)))
            v = w / half
            cells.setdefault(q, []).append((v, t))
    out = {}
    for q, vs in cells.items():
        v = sum(a for a, _ in vs) / len(vs)
        t = sum(b for _, b in vs) / len(vs)
        if len(vs) < 4:
            continue
        out[q] = BLADE[5] if v > 0.2 else BLADE[4] if v > -0.35 else BLADE[2]
        if gleam is not None and abs(t - gleam) < 0.07:
            out[q] = BLADE[6]
    for q in list(out):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (q[0] + dx, q[1] + dy)
            if n not in out:
                cv.put(n[0], n[1], INK)
    for q, c in out.items():
        cv.put(q[0], q[1], c)
    if grip:
        hilt(cv, guard, d)
    return out


def hilt(cv, guard, d):
    ux, uy = d
    ex, ey = uy, -ux
    cells = {}
    for k in range(int(HILT * 4) + 1):                         # the grip, wrapped
        s = k / 4
        for j in range(-5, 6):
            w = j / 5 * 1.5
            q = (int(math.floor(guard[0] - ux * s + ex * w)), int(math.floor(guard[1] - uy * s + ey * w)))
            if s > HILT - 2.4:
                c = GOLD[4] if w > 0 else GOLD[2]
            else:
                c = EMBER[2] if int(s / 1.7) % 2 else (EMBER[4] if w > 0.2 else EMBER[3])
            cells[q] = c
    for j in range(-14, 15):                                    # the guard
        w = j / 14 * 3.6
        for s in (0.0, 0.7, 1.4):
            q = (int(math.floor(guard[0] + ux * s + ex * w)), int(math.floor(guard[1] + uy * s + ey * w)))
            cells[q] = GOLD[4] if w > 0.6 else GOLD[2]
    for q in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (q[0] + dx, q[1] + dy)
            if n not in cells:
                cv.put(n[0], n[1], INK)
    for q, c in cells.items():
        cv.put(q[0], q[1], c)


def scabbard(cv, r, empty):
    """The pale wooden scabbard, its collar and its ember and gold end."""
    ux, uy = r.scab_dir
    ex, ey = uy, -ux
    if ey > 0:
        ex, ey = -ex, -ey
    cells = {}
    for k in range(int(SCABBARD * 4) + 1):
        s = k / 4
        t = s / SCABBARD
        bow = 1.6 * t * t
        for j in range(-6, 7):
            w = j / 6 * 1.35
            q = (int(math.floor(r.mouth[0] + ux * s + ex * (w + bow))), int(math.floor(r.mouth[1] + uy * s + ey * (w + bow))))
            if s < 1.6:
                c = INK if empty and s < 0.8 and abs(w) < 1.0 else CREAM[4 if w > 0 else 3]
            elif s > SCABBARD - 3.0:
                c = GOLD[4] if w > 0 else GOLD[2]
            elif s > SCABBARD - 5.0:
                c = EMBER[3] if w > 0 else EMBER[2]
            else:
                c = CREAM[3] if w > 0.3 else CREAM[2]
            cells[q] = c
    for q in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (q[0] + dx, q[1] + dy)
            if n not in cells:
                cv.put(n[0], n[1], INK)
    for q, c in cells.items():
        cv.put(q[0], q[1], c)


# ---- a whole frame -------------------------------------------------------------------------------------------------------------------------------


def draw(p, owned=False):
    """A pose's planes: back (the wing cases), body, and what glows; its rig; and, when asked, which part each pixel belongs to."""
    r = Rig(p)
    back, cv = KIT.canvas(), KIT.canvas()
    owner = {}

    def layer(on, *builds):
        P = Plates()
        for build in builds:
            build(P)
        for (x, y), name in model(on, P).items():
            owner[(x - CX, y - CY)] = name

    def item(name, paint_it):
        t = KIT.canvas()
        paint_it(t)
        cv.over(t)
        for q in t.px:
            owner[q] = name

    if p.shell == "shut":
        layer(back, lambda P: shell(P, r, p))
    layer(cv, lambda P: legs(P, r, 0, True), lambda P: legs(P, r, 1, False), lambda P: skirt(P, r, p), lambda P: body(P, r, p))
    layer(cv, lambda P: rope(P, r, p))
    layer(cv, lambda P: arm(P, r.near_shoulder, r.off_elbow, r.off_hand, 8.0, True), lambda P: collar(P, r), lambda P: head(P, r, p))
    item("scabbard", lambda c: scabbard(c, r, p.blade is not None))
    if p.blade is None:
        if p.out > 0.02:
            item("katana", lambda c: stub(c, r, p))
        item("katana", lambda c: hilt(c, r.guard, (-r.grip_dir[0], -r.grip_dir[1])))
    lit = eye(cv, r, p)
    layer(cv, lambda P: arm(P, r.far_shoulder, r.elbow, r.hand, 5.5, False), lambda P: sode(P, r, p, False))
    if p.blade is not None:
        item("katana", lambda c: katana(c, r.guard, r.blade_dir, r.steel))
    layer(cv, lambda P: fist(P, r.hand, r.grip_dir, 9.5, "f"), lambda P: fist(P, r.off_hand, r.grip_dir if p.both else r.scab_dir, 9.4, "n"), lambda P: sode(P, r, p, True))
    glow = KIT.canvas()
    for x, y, c in lit:
        if cv.px.get((x, y)) == c:
            glow.put(x, y, c)
    return (back, cv, glow, r, owner) if owned else (back, cv, glow, r)


def stub(cv, r, p):
    """The part of the blade between the guard and the scabbard's mouth while it is not all the way in."""
    ux, uy = r.scab_dir
    ex, ey = uy, -ux
    if ey > 0:
        ex, ey = -ex, -ey
    n = math.hypot(r.mouth[0] - r.guard[0], r.mouth[1] - r.guard[1])
    cells = {}
    for k in range(int(n * 4) + 1):
        for j in range(-5, 6):
            w = j / 5 * 1.5
            q = (int(math.floor(r.guard[0] + ux * k / 4 + ex * w)), int(math.floor(r.guard[1] + uy * k / 4 + ey * w)))
            cells[q] = BLADE[5] if w > 0.4 else BLADE[4] if w > -0.5 else BLADE[3]
    for q in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m = (q[0] + dx, q[1] + dy)
            if m not in cells:
                cv.put(m[0], m[1], INK)
    for q, c in cells.items():
        cv.put(q[0], q[1], c)
