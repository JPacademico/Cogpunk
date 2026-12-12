"""Source for the Nagas of the Fundamental Ruins (D4), 0.37.0, 2026-12-12. Run from the repo root:

    python -P art/secrets/naga/make_naga_art.py [--preview FILE]

User, 2026-12-12: "add new enemies to populate the fundamental ruins called "naga" ... serpent ancestral warriors ... 2x the
player in size ... 1 - "naga mage" ... 2 - "naga raider" ... follow the design on the image as close as possible and build
seamless good quality animations following the base design". The design is the user's reference
(reference/naga_user_2026-12-12.webp, gitignored): a cobra-headed warrior, its hood flared behind the head (dark mauve scales
round a tan face of ridged belly scales), the tan underside running down the throat and chest with jade marks, gold pauldrons
and banded gold bracers (jade studs on the near one), three-clawed hands, a gold belt with a jade gem over a long dark panel
framed in gold with a jade gem at its foot and a fringe of gold lappets, digitigrade legs banded gold at the knee and ankle,
clawed feet, and a long tail sweeping back and curling up, tan underneath.

A traced copy of the reference at sprite size came out soft (an AI-drawn image: its grid drifts, and at 56 px the head became
a blob), so the naga is modelled the way the cogpunk-pixel-art skill asks for creatures (art/templates/sculpt.py): every part a
shape with a surface normal, sampled 4 x 4 per art pixel and pixelated per part, the ramps used over their length, ridges and
bands as one-step lines, selective outlines, rim light, cast shadows; the face, the jade and the gold studs placed by hand. The
proportions and every colour are read from the reference (traced to 49 x 56 for the layout), mirrored to face left (D4 rule 8).
56 art px from the feet to the hood: 112 in game, twice a player's 56 px frame ("2x the player in size").

Bones: hips, a spine that leans and bobs, two-bone arms and legs (IK to hand and foot targets), a head on the neck, a tail as a
chain whose points sway; every frame is a pose, rendered whole (never turned at runtime). Planes (D4 rule 14): far (the far arm,
the far leg, the tail; one ramp step darker), middle (the body), near (the near arm). Glow: the eyes and the jade.

Frames (the same for both, the action differs): 0-3 idle (breath, the hood's flare, the tail tip), 4-11 walk, 12-17 action:
the Mage's cast (draw in, raise, thrust, hold, release, recover) and the Raider's lunge (crouch, coil, leap, strike, land,
recover). The Raider wears the same body with amber for jade (eyes, gems) and no magic.

Outputs (Content/Secrets/Nagas/): NagaMage.png, NagaMage_Far.png, NagaMage_Near.png, NagaMage_Glow.png, the same for
NagaRaider, NagaRigData.cs; gores NagaMage_Gore*.png / NagaRaider_Gore*.png; the Infused Poison debuff icon
(InfusedPoison.png).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ART, "templates"))
sys.path.insert(0, os.path.join(ART, "bosses", "trashtr0m"))
from sculpt import Frame, Ell, Tube, Poly, Part, render  # noqa: E402
from rig import RAMP, Canvas, soften_orphans  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402

ROOT = os.getcwd()
OUT = "Content/Secrets/Nagas/"
SC = RAMP["nagascale"]
HI, G, JD, OK, EM, IV = (RAMP[k] for k in ("hide", "gilt", "jadey_jade", "oak", "ember", "ivory"))

W, H, OX, OY = 84, 68, 40, 64          # the render cell (1x) round the rig origin (the ground under the hips)


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


class Pose:
    """Every number of one frame (rig px, y down, facing left: forward is -x)."""

    def __init__(self, **kw):
        self.bob = 0.0            # the whole body above the hips, px (down positive)
        self.lean = 0.0           # radians the spine leans forward (about the hips)
        self.drop = 0.0           # the hips lowered (a crouch), px
        self.shift = 0.0          # the hips moved forward (negative) or back, px
        self.head = 0.0           # the head and hood raised (negative) or dipped, px, on top of the bob
        self.head_fwd = 0.0       # the head pushed forward along the facing, px
        self.flare = 0.0          # the hood flared wider, px
        self.mouth = 0            # 0 shut, 1 open (a hiss)
        self.near_hand = (-10.5, -20.0)
        self.far_hand = (10.0, -20.5)
        self.near_foot = (-8.5, -0.5)
        self.far_foot = (6.5, -0.5)
        self.near_lift = 0.0      # a lifted foot's toes point down (radians of the foot)
        self.far_lift = 0.0
        self.tail = 0.0           # the tail's sway phase, radians
        self.tail_amp = 1.0
        self.tail_raise = 0.0     # the tail's tip raised (negative) or lowered, px
        self.magic = 0.0          # the mage's jade in its hands, 0..1
        self.claws = 0.0          # the raider's claws spread, 0..1
        for k, v in kw.items():
            setattr(self, k, v)


# --- the skeleton -----------------------------------------------------------------------------------------------------
HIP = (0.0, -18.0)                 # the hips' middle
SHOULDER_N, SHOULDER_F = (-6.5, -33.5), (6.0, -34.0)
HIP_N, HIP_F = (-3.2, -17.5), (3.6, -17.5)
UPPER, FORE = 6.0, 6.0
THIGH, SHIN, CANNON = 6.4, 5.6, 4.0   # digitigrade: thigh, shin, then the long foot bone to the ankle


def spine(p, pt):
    """A point of the upper body (rig px, the neutral pose) moved by the pose: bobbed, leaned about the hips, the hips
    dropped and shifted."""
    x, y = pt
    px, py = HIP
    a = -p.lean                                     # forward is -x: a forward lean turns the top towards -x
    dx, dy = x - px, y - py
    c, s = math.cos(a), math.sin(a)
    rx, ry = px + dx * c - dy * s, py + dx * s + dy * c
    return rx + p.shift, ry + p.bob + p.drop


def hips(p, pt):
    x, y = pt
    return x + p.shift, y + p.drop


def ik(root, target, a_len, b_len, bend):
    """Two bones from root to target: the middle joint, bent to the side `bend` (+1 / -1), and the reached end."""
    sx, sy = root
    tx, ty = target
    dx, dy = tx - sx, ty - sy
    d = max(1e-3, min(a_len + b_len - 0.01, math.hypot(dx, dy)))
    a = math.atan2(dy, dx)
    cb = max(-1.0, min(1.0, (a_len * a_len + d * d - b_len * b_len) / (2 * a_len * d)))
    b = math.acos(cb) * bend
    mid = (sx + math.cos(a + b) * a_len, sy + math.sin(a + b) * a_len)
    ux, uy = tx - mid[0], ty - mid[1]
    ul = math.hypot(ux, uy) or 1.0
    end = (mid[0] + ux / ul * min(b_len, ul), mid[1] + uy / ul * min(b_len, ul))
    return mid, end


# --- the parts --------------------------------------------------------------------------------------------------------
def arm(parts, name, p, shoulder, hand, bend, plane, dim, variant, studs):
    """Upper arm (scale), the gold pauldron over the shoulder, the forearm in a banded gold bracer, the three-clawed hand."""
    elbow, wrist = ik(shoulder, hand, UPPER, FORE, bend)
    hi = 6 - dim
    fr = Frame(*shoulder)
    loc = lambda q: (q[0] - shoulder[0], q[1] - shoulder[1])   # noqa: E731
    parts.append(Part(name + "Upper", Tube([loc(shoulder), loc(elbow)], [2.3, 2.0]), SC, 20, frame=fr, lo=1, hi=hi, plane=plane,
                      bump_step=False))
    ux, uy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    ul = math.hypot(ux, uy) or 1.0
    ux, uy = ux / ul, uy / ul
    fr2 = Frame(*elbow)
    loc2 = lambda q: (q[0] - elbow[0], q[1] - elbow[1])        # noqa: E731
    parts.append(Part(name + "Fore", Tube([loc2(elbow), loc2(wrist)], [2.0, 1.8]), SC, 20.2, frame=fr2, lo=1, hi=hi, plane=plane,
                      bump_step=False))
    # the bracer: gold over the forearm's last two thirds, its bands one step darker
    b0 = (elbow[0] + ux * 2.2, elbow[1] + uy * 2.2)
    b1 = (wrist[0] - ux * 0.4, wrist[1] - uy * 0.4)
    nx, ny = -uy, ux
    bands = []
    for t in (0.33, 0.66):
        c = (lerp(b0[0], b1[0], t) - elbow[0], lerp(b0[1], b1[1], t) - elbow[1])
        bands.append(((c[0] + nx * 2.4, c[1] + ny * 2.4), (c[0] - nx * 2.4, c[1] - ny * 2.4)))
    parts.append(Part(name + "Bracer", Tube([loc2(b0), loc2(b1)], [2.3, 2.1]), G, 20.4, frame=fr2, lo=2, hi=8 - dim, plane=plane,
                      bump_step=False, lines=tuple(bands)))
    # the pauldron: a gold cap over the shoulder, a dark band across it
    pa = Frame(shoulder[0], shoulder[1] - 0.6, math.atan2(uy, ux) * 0.15)
    parts.append(Part(name + "Pauldron", Ell(0.0, 0.0, 3.0, 2.4), G, 20.6, frame=pa, lo=2, hi=8 - dim, plane=plane,
                      lines=(((-2.4, 0.4), (2.4, -0.4)),)))
    # the hand: a palm and three claws fanning out along the forearm's direction
    hand_c = (wrist[0] + ux * 1.6, wrist[1] + uy * 1.6)
    parts.append(Part(name + "Hand", Ell(0.0, 0.0, 1.9, 1.7), SC, 20.8, frame=Frame(*hand_c), lo=1, hi=hi, plane=plane))
    spread = 0.55 + 0.35 * p.claws
    for k, off in enumerate((-spread, 0.0, spread)):
        a = math.atan2(uy, ux) + off
        base = (hand_c[0] + math.cos(a) * 1.2, hand_c[1] + math.sin(a) * 1.2)
        tip = (hand_c[0] + math.cos(a) * 3.6, hand_c[1] + math.sin(a) * 3.6)
        curl = (tip[0] + math.cos(a + 1.3 * bend) * 1.0, tip[1] + math.sin(a + 1.3 * bend) * 1.0)
        parts.append(Part(name + "Claw%d" % k, Tube([(0.0, 0.0), (tip[0] - base[0], tip[1] - base[1]), (curl[0] - base[0], curl[1] - base[1])],
                                                     [0.95, 0.7, 0.45]), SC, 20.7, frame=Frame(*base), lo=1, hi=hi - 1, plane=plane,
                          bump_step=False))
    return hand_c, (b0, b1, nx, ny)


def leg(parts, name, p, hip, foot, plane, dim, lift):
    """Digitigrade: thigh (scale), a gold band at the knee, the shin, the long foot to the ankle banded gold, clawed toes."""
    knee, ankle = ik(hip, (foot[0] + 1.2, foot[1] - CANNON * 0.92), THIGH, SHIN, 1)
    hi = 6 - dim
    fr = Frame(*hip)
    loc = lambda q: (q[0] - hip[0], q[1] - hip[1])             # noqa: E731
    parts.append(Part(name + "Thigh", Tube([loc(hip), loc(knee)], [2.8, 2.2]), SC, 10, frame=fr, lo=1, hi=hi, plane=plane,
                      bump_step=False))
    fk = Frame(*knee)
    lk = lambda q: (q[0] - knee[0], q[1] - knee[1])            # noqa: E731
    parts.append(Part(name + "Shin", Tube([lk(knee), lk(ankle)], [2.0, 1.7]), SC, 10.2, frame=fk, lo=1, hi=hi, plane=plane,
                      bump_step=False))
    parts.append(Part(name + "Knee", Ell(0.0, 0.0, 2.3, 1.3), G, 10.4, frame=Frame(knee[0], knee[1] + 0.6,
                                                                                   math.atan2(ankle[1] - knee[1], ankle[0] - knee[0]) - math.pi / 2),
                      lo=2, hi=8 - dim, plane=plane, lines=(((-2.4, 0.0), (2.4, 0.0)),)))
    toe = (foot[0] - 0.6, foot[1])
    fa = Frame(*ankle)
    la = lambda q: (q[0] - ankle[0], q[1] - ankle[1])          # noqa: E731
    parts.append(Part(name + "Foot", Tube([la(ankle), la(toe)], [1.8, 1.5]), SC, 10.6, frame=fa, lo=1, hi=hi, plane=plane,
                      bump_step=False))
    parts.append(Part(name + "Anklet", Ell(0.0, 0.0, 2.2, 1.2), G, 10.7, frame=Frame(ankle[0], ankle[1] + 0.8), lo=2, hi=8 - dim,
                      plane=plane))
    for k, (dx, dy) in enumerate(((-4.2, 0.2), (-3.0, 0.5), (1.8, 0.3))):
        a = lift
        tx, ty = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
        parts.append(Part(name + "Toe%d" % k, Tube([(0.0, 0.0), (tx, ty)], [1.0, 0.6]), SC, 10.8 - k * 0.01,
                          frame=Frame(toe[0] + 0.2 * k, toe[1] - 0.6), lo=1, hi=hi - 1, plane=plane, bump_step=False))
    return knee, ankle


TAIL_BASE = [(3.5, -15.0), (8.5, -11.8), (13.5, -10.2), (18.2, -11.0), (21.6, -14.4), (22.8, -19.6), (21.8, -24.4),
             (19.0, -27.4), (16.0, -28.2)]
TAIL_R = [4.2, 3.9, 3.5, 3.1, 2.7, 2.3, 1.8, 1.3, 0.8]


def tail_points(p):
    """The tail's chain: each point swings round its neighbour more the further out it is (a wave from the base to the tip),
    the tip raised or lowered with the pose."""
    pts = []
    n = len(TAIL_BASE)
    for k, (x, y) in enumerate(TAIL_BASE):
        t = k / (n - 1)
        w = math.sin(p.tail - t * 2.2) * p.tail_amp * (0.0 if k < 2 else (t ** 1.3) * 1.6)
        x2, y2 = hips(p, (x, y))
        pts.append((x2 + w * 0.6, y2 + w * 0.8 + p.tail_raise * t * t))
    return pts


def model(p, variant, dim_far=1):
    parts = []
    # --- the tail (far plane, behind everything): scale on top, tan underneath (its outer edge)
    pts = tail_points(p)
    base = pts[0]
    loc = [(x - base[0], y - base[1]) for (x, y) in pts]
    parts.append(Part("Tail", Tube(loc, TAIL_R), SC, 1, frame=Frame(*base), lo=1, hi=6 - dim_far, plane="far", bump_step=False))
    under = []
    for k in range(1, len(loc)):
        x, y = loc[k]
        px_, py_ = loc[k - 1]
        dx, dy = x - px_, y - py_
        dl = math.hypot(dx, dy) or 1.0
        nx, ny = dy / dl, -dx / dl                      # the outer side of the curl
        under.append((x + nx * TAIL_R[k] * 0.72, y + ny * TAIL_R[k] * 0.72))
    parts.append(Part("TailBelly", Tube(under[:-1], [r * 0.34 for r in TAIL_R[1:-1]]), HI, 1.1, frame=Frame(*base), lo=3,
                      hi=6 - dim_far, plane="far", outline=False, bump_step=False,
                      lines=tuple(((under[k][0], under[k][1] - 0.8), (under[k][0], under[k][1] + 0.8)) for k in range(1, len(under) - 1, 1))))
    # --- the far leg and arm (far plane)
    leg(parts, "LegF", p, hips(p, HIP_F), p.far_foot, "far", dim_far, p.far_lift)
    far_hand, far_bracer = arm(parts, "ArmF", p, spine(p, SHOULDER_F), p.far_hand, 1, "far", dim_far, variant, False)
    # --- the body (middle plane)
    near_knee, _ = leg(parts, "LegN", p, hips(p, HIP_N), p.near_foot, "mid", 0, p.near_lift)
    parts.append(Part("Hips", Ell(0.0, 0.0, 5.6, 3.6), SC, 12, frame=Frame(*hips(p, (0.0, -18.6))), lo=1, hi=5))
    parts.append(Part("Waist", Ell(0.0, 0.0, 4.2, 3.6), SC, 12.5, frame=Frame(*spine(p, (0.0, -24.0)), -p.lean), lo=1, hi=5))
    torso_c = spine(p, (0.0, -29.6))
    parts.append(Part("Chest", Ell(0.0, 0.0, 5.9, 5.6), SC, 13, frame=Frame(*torso_c, -p.lean), lo=1, hi=6,
                      lines=(((-4.6, 1.6), (-3.2, 4.0)), ((4.4, 2.0), (3.2, 4.2)))))
    neck = [spine(p, q) for q in ((1.0, -41.0), (0.6, -37.0), (0.4, -33.5))]
    nb = neck[0]
    parts.append(Part("Neck", Tube([(x - nb[0], y - nb[1]) for (x, y) in neck], [3.8, 4.2, 4.6]), SC, 12.8, frame=Frame(*nb), lo=1,
                      hi=5, bump_step=False))
    # the tan underside from the throat down the chest, ridged every 2 px (the reference's belly scales)
    throat = [spine(p, q) for q in ((-1.8, -42.0), (-1.4, -37.0), (-0.9, -32.0), (-0.5, -27.4), (-0.3, -24.2))]
    tb = throat[0]
    ridges = []
    for k in range(-41, -24, 2):
        a = spine(p, (-5.0, k + 0.3))
        b = spine(p, (3.0, k - 0.3))
        ridges.append(((a[0] - tb[0], a[1] - tb[1]), (b[0] - tb[0], b[1] - tb[1])))
    parts.append(Part("Belly", Tube([(x - tb[0], y - tb[1]) for (x, y) in throat], [2.3, 2.7, 3.2, 2.8, 2.1]), HI, 13.4,
                      frame=Frame(*tb), lo=2, hi=6, bump_step=False, lines=tuple(ridges)))
    # the belt and the panel: gold belt, a dark cloth panel framed in gold down the front, gold lappets round the hips
    belt = [spine(p, q) for q in ((-4.8, -24.4), (-1.6, -24.0), (1.8, -24.0), (5.0, -24.4))]
    bb = belt[0]
    parts.append(Part("Belt", Tube([(x - bb[0], y - bb[1]) for (x, y) in belt], [1.3, 1.4, 1.4, 1.3]), G, 14, frame=Frame(*bb), lo=2,
                      hi=8, bump_step=False))
    for k, (x, ln) in enumerate(((-5.4, 3.6), (-3.4, 4.6), (2.0, 4.6), (4.0, 3.6))):   # the lappets: gold blades in a V
        top = hips(p, (x, -23.0))
        sway = 0.3 * math.sin(p.tail + k)
        tip = 0.9 if x < 0 else -0.9
        parts.append(Part("Lappet%d" % k, Poly([(0.0, 0.0), (2.0, 0.0), (1.4 + tip + sway, ln), (0.6 + tip + sway, ln + 0.4)]), G, 13.8,
                          frame=Frame(*top), lo=2, hi=7, dither=0.0))
    ptop = hips(p, (-1.9, -23.0))
    hang = 0.6 * math.sin(p.tail * 0.5)
    panel = [(0.0, 0.0), (3.8, 0.0), (3.7 + hang, 12.6), (1.9 + hang, 14.4), (0.1 + hang, 12.6)]
    parts.append(Part("PanelGold", Poly(panel), G, 14.2, frame=Frame(*ptop), lo=3, hi=7, dither=0.0))
    inner = [(0.9, 0.8), (2.9, 0.8), (2.8 + hang, 11.8), (1.9 + hang, 12.8), (1.0 + hang, 11.8)]
    parts.append(Part("Panel", Poly(inner), OK, 14.3, frame=Frame(*ptop), lo=1, hi=2, dither=0.0, outline=False))
    # --- the hood and head
    hb = 0.0 if not p.head else p.head
    hood_c = spine(p, (1.8, -45.4 + hb))
    hood_c = (hood_c[0] - p.head_fwd * 0.4, hood_c[1])
    rx = 7.6 + p.flare
    hl = -p.lean * 0.6
    parts.append(Part("Hood", Ell(0.0, 0.0, rx, 9.8), SC, 16, frame=Frame(*hood_c, hl), lo=1, hi=6,
                      lines=(((rx - 2.2, -4.0), (rx - 1.6, 3.0)),)))       # the flare's fold on the far side
    face = []
    for k in range(-4, 8, 2):                           # the hood's inner face: tan, ridged across (chevrons)
        face.append(((-4.8, k * 0.9 + 1.4), (-1.6, k * 0.9 + 0.8), (2.8, k * 0.9 + 1.4)))
    parts.append(Part("HoodFace", Ell(-0.6, 2.6, rx - 3.8, 6.4), HI, 16.2, frame=Frame(*hood_c, hl), lo=2, hi=6, lines=tuple(face)))
    parts.append(Part("HoodSpine", Tube([(-0.6, -2.6), (-0.4, 2.0), (-0.2, 8.8)], [0.9, 1.1, 0.8]), HI, 16.3,
                      frame=Frame(*hood_c, hl), lo=4, hi=6, outline=False, bump_step=False))
    head_c = spine(p, (-4.4, -52.4 + hb))
    head_c = (head_c[0] - p.head_fwd, head_c[1])
    parts.append(Part("Head", Ell(0.0, 0.0, 7.4, 3.2), SC, 17, frame=Frame(*head_c, hl - 0.1), lo=1, hi=6,
                      lines=(((-6.6, 1.8), (2.6, 2.4)),)))
    parts.append(Part("Brow", Ell(0.0, 0.0, 4.2, 1.2), SC, 17.2, frame=Frame(head_c[0] - 1.4, head_c[1] - 1.9, hl - 0.1), lo=3, hi=6,
                      outline=False))
    parts.append(Part("Chin", Ell(0.0, 0.0, 4.6, 0.9), HI, 17.1, frame=Frame(head_c[0] - 1.6, head_c[1] + 2.2, hl - 0.1), lo=2, hi=4,
                      outline=False))
    if p.mouth:
        parts.append(Part("Jaw", Tube([(0.0, 0.0), (-6.0, 1.8)], [1.2, 0.8]), SC, 16.9, frame=Frame(head_c[0] + 1.6, head_c[1] + 2.2), lo=1,
                          hi=4, bump_step=False))
    # --- the near arm (near plane)
    near_hand, near_bracer = arm(parts, "ArmN", p, spine(p, SHOULDER_N), p.near_hand, -1, "near", 0, variant, True)
    return parts, dict(head=head_c, hood=(round(hood_c[0]), round(hood_c[1])), near_hand=near_hand, far_hand=far_hand, near_bracer=near_bracer,
                       far_bracer=far_bracer, torso=torso_c, belt=belt, ptop=ptop, hang=hang)


def accents(variant):
    """The jade (the Mage) or amber (the Raider) of the eyes and gems: (dark, mid, light, glint)."""
    if variant == "raider":
        return EM[1], EM[2], EM[3], (255, 236, 170)
    return JD[2], JD[3], JD[4], JD[5]


def stamp(planes, glow, p, info, variant):
    """The small features by hand at sprite size: the eye, the nostril, the tongue when it hisses, the chest's jade marks, the
    belt's gem, the panel's gem, the bracer's studs."""
    mid = planes["mid"]
    near = planes["near"]
    d, m, l, g = accents(variant)

    def put(cv, x, y, c, glows=False):
        q = (int(math.floor(x)), int(math.floor(y)))
        cv[q] = c
        if glows:
            glow[q] = c
    hx, hy = info["head"]
    put(mid, hx - 2.6, hy - 1.0, l, True)                 # the eye: a slit of light with a dark edge under it
    put(mid, hx - 1.6, hy - 1.0, m, True)
    put(mid, hx - 2.6, hy, SC[1])
    put(mid, hx - 1.6, hy, SC[1])
    put(mid, hx - 6.2, hy + 0.2, SC[0])                   # the nostril
    if p.mouth:
        put(mid, hx - 4.6, hy + 2.6, RAMP["carmine"][2])   # the tongue's fork
        put(mid, hx - 5.6, hy + 3.2, RAMP["crimson"][2])
    ridges(mid, info)
    tx, ty = info["torso"]
    for (dx, dy, c) in ((-2.6, -5.0, m), (-2.2, -2.6, l), (-2.8, -0.2, m), (-2.0, 1.8, d)):   # the chest's jade marks
        put(mid, tx + dx, ty + dy, c, True)
    bx, by = info["belt"][1]
    for (dx, dy, c) in ((0, 0, l), (1, 0, m), (0, 1, m), (1, 1, d)):                      # the belt's gem
        put(mid, bx + 0.6 + dx, by - 0.6 + dy, c, True)
    px_, py_ = info["ptop"]
    hang = info["hang"]
    for (dx, dy, c) in ((2.2, 9.6, l), (3.2, 9.6, m), (2.2, 10.6, m), (3.2, 10.6, d)):    # the panel's gem
        put(mid, px_ + dx + hang * 0.8, py_ + dy, c, True)
    b0, b1, nx, ny = info["near_bracer"]
    for t in (0.2, 0.5, 0.8):                             # the near bracer's studs
        x = lerp(b0[0], b1[0], t) + nx * 0.6
        y = lerp(b0[1], b1[1], t) + ny * 0.6
        put(near, x, y, l if t == 0.5 else m, True)


def ridges(px, info):
    """The ridged tan scales of the hood's face and the throat (the reference's strongest pattern): every other row of tan
    one step darker, bent into a shallow chevron about the throat's middle line, in the part's own rows (they move with the
    hood). Only tan pixels inside the outline (all four neighbours filled) change."""
    hx, hy = info["hood"]
    tan = {c: k for k, c in enumerate(HI)}
    changes = {}
    for (x, y), c in px.items():
        k = tan.get(c)
        if k is None or k < 3 or y > hy + 16:
            continue
        if any((x + dx, y + dy) not in px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            continue
        bend = abs(x - (hx - 0.6)) // 3
        if (int(y - hy) + int(bend)) % 2 == 0:
            changes[(x, y)] = HI[k - 1]
    px.update(changes)


def render_pose(p, variant):
    """The pose's planes: {plane: {(x, y): colour}} in rig px, and the glow."""
    parts, info = model(p, variant)
    planes = {}
    glow = {}
    for plane in ("far", "mid", "near"):
        sel = [q for q in parts if q.plane == plane]
        px, gl, _ = render(sel, W, H, OX, OY)
        cv = Canvas()
        for (x, y), c in px.items():
            cv.put(x - OX, y - OY, c)
        soften_orphans(cv, 14.0)
        planes[plane] = cv.px
        for (x, y), c in gl.items():
            glow[(x - OX, y - OY)] = c
    stamp(planes, glow, p, info, variant)
    magic(planes, glow, p, info, variant)
    return planes, glow, info


def magic(planes, glow, p, info, variant):
    """The Mage's jade in its near hand while it casts: a small banded orb at the palm (glow only)."""
    if variant != "mage" or p.magic <= 0.0:
        return
    hx, hy = info["near_hand"]
    rad = 1.4 + 1.8 * p.magic
    cx, cy = hx - 2.0, hy - 1.6
    for y in range(int(cy - rad - 1), int(cy + rad + 2)):
        for x in range(int(cx - rad - 1), int(cx + rad + 2)):
            dd = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if dd <= rad:
                col = JD[5] if dd < rad * 0.35 else JD[4] if dd < rad * 0.7 else JD[3]
                glow[(x, y)] = col


# ================================================================================================
# The frames
# ================================================================================================
IDLE, IDLE_FRAMES = 0, 4
WALK, WALK_FRAMES = 4, 8
ACTION, ACTION_FRAMES = 12, 6
FRAMES = 18
COLUMNS = 2
STRIDE = 8.0                       # art px a foot travels over a half cycle
WALK_STEP = STRIDE / (WALK_FRAMES / 2.0) * 2.0   # game px the body moves per walk frame (a planted foot's slide)


def idle_pose(k, variant):
    bob = (0, 0, 1, 1)[k]
    base = Pose(bob=bob, flare=(0.0, 0.4, 0.6, 0.2)[k], tail=k * math.pi / 2, tail_amp=0.8,
                magic=(0.25 if variant == "mage" else 0.0))
    base.near_hand = (-10.5, -20.0 + bob)
    base.far_hand = (10.0, -20.5 + bob)
    return base


def walk_pose(k, variant):
    """Frame k of the walk: contact at 0 and 4 (the body lowest), passing at 2 and 6; the feet on their strides, the arms
    swinging against them, the tail swaying a full wave a cycle."""
    u = k / float(WALK_FRAMES)

    def foot(u, base_x, lift_h):
        u %= 1.0
        if u < 0.5:                                    # stance: on the ground, sliding back as the body goes on
            t = u / 0.5
            return (base_x - STRIDE / 2 + STRIDE * t, -0.5), 0.0
        t = (u - 0.5) / 0.5                            # swing: lifted, carried forward
        e = ease(t)
        return (base_x + STRIDE / 2 - STRIDE * e, -0.5 - lift_h * math.sin(math.pi * t)), -0.5 * math.sin(math.pi * t)

    raider = variant == "raider"
    nf, nl = foot(u, -4.5, 3.0)
    ff, fl = foot(u + 0.5, 3.5, 3.0)
    bob = (1, 1, 0, 0, 1, 1, 0, 0)[k]
    swing = math.cos(2 * math.pi * u)
    p = Pose(bob=bob, lean=0.1 if raider else 0.05, tail=2 * math.pi * u, tail_amp=1.0,
             magic=(0.2 if variant == "mage" else 0.0), claws=0.3 if raider else 0.0)
    p.near_foot, p.near_lift = nf, nl
    p.far_foot, p.far_lift = ff, fl
    p.near_hand = (-10.0 + 2.4 * swing, -20.0 + bob - abs(swing) * 0.6)
    p.far_hand = (9.5 - 2.4 * swing, -20.5 + bob - abs(swing) * 0.6)
    return p


def action_pose(k, variant):
    if variant == "mage":
        keys = (
            dict(bob=1, lean=-0.04, flare=0.6, magic=0.3, near_hand=(-6.5, -27.0), far_hand=(5.5, -27.5)),            # draw in
            dict(bob=0, lean=0.0, flare=1.0, magic=0.6, near_hand=(-9.0, -37.0), far_hand=(8.0, -30.5)),             # raise
            dict(bob=0, lean=0.07, flare=1.2, magic=1.0, mouth=1, near_hand=(-14.0, -38.0), far_hand=(9.0, -31.5)),  # thrust
            dict(bob=0, lean=0.07, flare=1.1, magic=0.85, mouth=1, near_hand=(-14.0, -37.0), far_hand=(9.0, -31.0)),  # hold
            dict(bob=0, lean=0.04, flare=0.6, magic=0.5, near_hand=(-14.0, -30.0), far_hand=(4.0, -28.0)),           # release
            dict(bob=1, lean=0.0, flare=0.2, magic=0.15, near_hand=(-11.0, -22.0), far_hand=(9.5, -21.5)),           # recover
        )
    else:
        keys = (
            dict(drop=2, lean=0.12, shift=1.0, head=1, tail_raise=-2.0, claws=0.5,
                 near_hand=(-6.5, -19.0), far_hand=(8.5, -17.0), near_foot=(-8.0, -0.5), far_foot=(7.0, -0.5)),       # crouch
            dict(drop=3, lean=0.2, shift=2.0, head=1, head_fwd=1.0, mouth=1, claws=1.0, tail_raise=-3.0,
                 near_hand=(-8.0, -24.0), far_hand=(9.0, -19.0), near_foot=(-8.0, -0.5), far_foot=(7.5, -0.5)),       # coil
            dict(drop=0, lean=0.42, shift=-3.0, head_fwd=2.0, mouth=1, claws=1.0, tail_raise=2.0,
                 near_hand=(-20.0, -31.0), far_hand=(-6.0, -29.0), near_foot=(-12.0, -3.0), far_foot=(10.0, -0.5),
                 near_lift=-0.4),                                                                                    # leap
            dict(drop=0, lean=0.5, shift=-4.0, head_fwd=2.0, mouth=1, claws=1.0, tail_raise=2.0,
                 near_hand=(-22.0, -26.0), far_hand=(-12.0, -26.0), near_foot=(-12.0, -1.5), far_foot=(9.0, -0.5)),   # strike
            dict(drop=2, lean=0.25, shift=-2.0, head_fwd=1.0, claws=0.5, tail_raise=0.0,
                 near_hand=(-13.0, -18.0), far_hand=(4.0, -17.0), near_foot=(-10.0, -0.5), far_foot=(6.0, -0.5)),     # land
            dict(drop=1, lean=0.08, shift=-0.5, claws=0.2,
                 near_hand=(-11.0, -20.0), far_hand=(9.5, -20.0), near_foot=(-8.5, -0.5), far_foot=(6.5, -0.5)),      # recover
        )
    p = Pose(tail=k * 0.9, tail_amp=0.9)
    for key, v in keys[k].items():
        setattr(p, key, v)
    return p


def pose_of(frame, variant):
    if frame < WALK:
        return idle_pose(frame - IDLE, variant)
    if frame < ACTION:
        return walk_pose(frame - WALK, variant)
    return action_pose(frame - ACTION, variant)


def render_all(variant):
    frames = []
    for f in range(FRAMES):
        planes, glow, info = render_pose(pose_of(f, variant), variant)
        frames.append((planes, glow, info))
    return frames


def deflicker(frames, first, count, loop):
    """D4 (no visual glitches): a colour that pops for one frame in place (tools/check_flicker.py's "flash": A -> B -> A on an
    interior pixel, B nowhere in its 3 x 3 in the frames either side; a shading band or ridge row flipping as the hood breathes
    or the tail sways) takes back the colour of the frames either side, plane by plane, the loops wrapping round; twice, as
    a fix can uncover another. Returns the pixels changed."""
    fixed = 0
    for _ in range(2):
        for plane in ("far", "mid", "near"):
            seq = [frames[first + k][0][plane] for k in range(count)]
            for i in (range(count) if loop else range(1, count - 1)):
                a, b, c = seq[(i - 1) % count], seq[i], seq[(i + 1) % count]
                changes = []
                for (x, y), cb in b.items():
                    ring = ((x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
                    if not all(q in d for d in (a, b, c) for q in ring):
                        continue
                    ca, cc = tuple(a[(x, y)]), tuple(c[(x, y)])
                    if ca != cc or tuple(cb) == ca:
                        continue
                    if any(tuple(d.get((x + dx, y + dy), ())) == tuple(cb) for d in (a, c) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                        continue                                      # it moved there: motion, not a flash
                    changes.append(((x, y), tuple(cb), ca))
                glow, before = frames[first + i][1], frames[first + (i - 1) % count][1]
                for q, cb, ca in changes:
                    b[q] = ca
                    if tuple(glow.get(q, ())) == cb:                  # a glowing pixel follows its colour
                        if tuple(before.get(q, ())) == ca:
                            glow[q] = before[q]
                        else:
                            glow.pop(q, None)
                fixed += len(changes)
    return fixed


def bounds(all_frames):
    xs, ys = [], []
    for frames in all_frames:
        for planes, glow, _ in frames:
            for pl in list(planes.values()) + [glow]:
                for (x, y) in pl:
                    xs.append(x)
                    ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def sheet(frames, layer, w, h, ox, oy, pad=1):
    rows = (FRAMES + COLUMNS - 1) // COLUMNS
    im = Image.new("RGBA", ((w + pad) * COLUMNS - pad, (h + pad) * rows - pad), (0, 0, 0, 0))
    for k, (planes, glow, _) in enumerate(frames):
        src = glow if layer == "glow" else planes[layer]
        bx, by = (k % COLUMNS) * (w + pad), (k // COLUMNS) * (h + pad)
        for (x, y), c in src.items():
            cx, cy = x + ox, y + oy
            if not (0 <= cx < w and 0 <= cy < h):
                raise SystemExit("pixel (%d, %d) of frame %d is outside its %dx%d cell" % (x, y, k, w, h))
            im.putpixel((bx + cx, by + cy), tuple(c) + (255,))
    return im


def gores(variant):
    """Death pieces from the idle frame: the head with its hood, the near arm, the tail's tip (owner maps of the render)."""
    p = pose_of(0, variant)
    parts, info = model(p, variant)
    groups = {"Head": ("Hood", "HoodFace", "HoodSpine", "Head", "Brow", "Chin"),
              "Arm": tuple(n for n in (q.name for q in parts) if n.startswith("ArmN")),
              "Tail": ("Tail", "TailBelly")}
    out = {}
    for gname, names in groups.items():
        sel = [q for q in parts if q.name in names]
        for q in sel:
            q.plane = "mid"
        px, _, _ = render(sel, W, H, OX, OY)
        if gname == "Tail":                                       # only the tail's outer half
            px = {k: v for k, v in px.items() if k[0] - OX > 14}
        if not px:
            continue
        xs, ys = [x for x, _ in px], [y for _, y in px]
        x0, y0 = min(xs), min(ys)
        im = Image.new("RGBA", (max(xs) - x0 + 1, max(ys) - y0 + 1), (0, 0, 0, 0))
        for (x, y), c in px.items():
            im.putpixel((x - x0, y - y0), tuple(c) + (255,))
        out[gname] = im
    return out


def write_rig(path, w, h, ox, oy, mage_frames, raider_frames):
    def pt(info, key):
        x, y = info[key]
        return int(round(2 * x)), int(round(2 * y))
    cast = mage_frames[ACTION + 2][2]
    strike = raider_frames[ACTION + 3][2]
    cx, cy = pt(cast, "near_hand")
    sx, sy = pt(strike, "near_hand")
    hx, hy = pt(mage_frames[0][2], "head")
    src = ("// Generated by art/secrets/naga/make_naga_art.py: do not edit (0.37.0, 2026-12-12).\n"
           "namespace Cogpunk.Content.Secrets.Nagas\n{\n"
           "\t/// <summary>The Nagas' grid sheets (game px, facing left): far, middle, near planes and the glow, equal cells in %d\n"
           "\t/// columns, 2 px between them; the origin is the ground under the hips. Frames: idle, walk, then the action (the Mage's\n"
           "\t/// cast, the Raider's lunge). Points are from the origin, facing left.</summary>\n"
           "\tpublic static class NagaRigData\n\t{\n"
           "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d;\n"
           "\t\tpublic const int Idle = %d, IdleFrames = %d, Walk = %d, WalkFrames = %d, Action = %d, ActionFrames = %d;\n"
           "\t\t/// <summary>Game px the body moves per walk frame (a planted foot's slide).</summary>\n"
           "\t\tpublic const int WalkStep = %d;\n"
           "\t\t/// <summary>The Mage's casting hand at the cast's thrust (frame Action + 2), the Raider's claws at the strike (Action + 3),\n"
           "\t\t/// the head (the hiss, the eyes).</summary>\n"
           "\t\tpublic const int CastHandX = %d, CastHandY = %d, StrikeX = %d, StrikeY = %d, HeadX = %d, HeadY = %d;\n"
           "\t}\n}\n") % (COLUMNS, 2 * w, 2 * h, 2 * ox, 2 * oy, FRAMES, COLUMNS, IDLE, IDLE_FRAMES, WALK, WALK_FRAMES, ACTION, ACTION_FRAMES,
                         int(round(WALK_STEP)), cx, cy, sx, sy, hx, hy)
    with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    print("wrote", path)


# ================================================================================================
# Preview
# ================================================================================================
def compose(planes, glow, bg):
    xs = [x for pl in planes.values() for (x, _) in pl]
    ys = [y for pl in planes.values() for (_, y) in pl]
    x0, y0, x1, y1 = min(xs) - 2, min(ys) - 2, max(xs) + 3, max(ys) + 3
    im = Image.new("RGBA", (x1 - x0, y1 - y0), bg + (255,))
    for plane in ("far", "mid", "near"):
        for (x, y), c in planes[plane].items():
            im.putpixel((x - x0, y - y0), tuple(c) + (255,))
    for (x, y), c in glow.items():
        if 0 <= x - x0 < im.width and 0 <= y - y0 < im.height and not any((x, y) in pl for pl in planes.values()):
            im.putpixel((x - x0, y - y0), tuple(c) + (255,))
    return im


def frame_image(planes, glow, w, h, ox, oy, bg):
    im = Image.new("RGBA", (w, h), bg + (255,))
    for plane in ("far", "mid", "near"):
        for (x, y), c in planes[plane].items():
            im.putpixel((x + ox, y + oy), tuple(c) + (255,))
    for (x, y), c in glow.items():
        im.putpixel((x + ox, y + oy), tuple(c) + (255,))
    return im


def infused_poison_icon():
    """The Infused Poison debuff icon (16 x 16 at 1x, 32 x 32 in game): a Naga's fang curving down out of a scrap of its jaw, a
    drop of jade venom hanging from its point with a glint of drunk mana (aether) inside, and a small mana star beside it (the
    mana it drains). Sculpted like the bodies (ramp shading, selective outline, rim light)."""
    spine = []
    for k in range(6):                                           # the fang's spine: an arc, root up-left, point down-right
        a = math.radians(178.0 - k * 13.0)
        spine.append((11.0 + 6.4 * math.cos(a), 3.6 + 6.4 * math.sin(a)))
    radii = [2.3, 2.1, 1.75, 1.3, 0.85, 0.45]
    tip = spine[-1]
    parts = [
        Part("Gum", Ell(4.4, 2.7, 3.4, 1.4, flat=0.2), SC, 3, lo=1, hi=5),     # the jaw, the fang's root under it
        Part("Fang", Tube(spine, radii), IV, 2, lo=1, hi=5),
        Part("Thread", Tube([tip, (tip[0] + 0.5, tip[1] + 1.0)], [0.45, 0.7]), JD, 3, lo=2, hi=4, glow_from=4),
        Part("Drop", Ell(tip[0] + 0.9, tip[1] + 3.0, 2.5, 2.1, flat=0.1), JD, 3, lo=1, hi=5, glow_from=4),
    ]
    px, glow, owner = render(parts, 16, 16, 0, 0)
    ae = RAMP["aether"]
    cx, cy = int(round(tip[0] + 0.4)), int(round(tip[1] + 2.6))
    for q, c in (((cx, cy), ae[3]), ((cx + 1, cy + 1), ae[2])):    # the mana it drinks, inside the venom
        if owner.get(q) == "Drop":
            px[q] = c
            glow[q] = c
    for q, c in (((12, 5), ae[3]), ((11, 5), ae[2]), ((13, 5), ae[2]), ((12, 4), ae[2]), ((12, 6), ae[2]),
                 ((11, 4), ae[0]), ((13, 4), ae[0]), ((11, 6), ae[0]), ((13, 6), ae[0]), ((12, 3), ae[1]), ((12, 7), ae[1]),
                 ((10, 5), ae[1]), ((14, 5), ae[1])):              # a mana star: the aether ramp, darkest at its notches
        if q not in px:
            px[q] = c
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < 16 and 0 <= y < 16:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    data = {v: render_all(v) for v in ("mage", "raider")}
    for v, frames in data.items():
        n = (deflicker(frames, IDLE, IDLE_FRAMES, True) + deflicker(frames, WALK, WALK_FRAMES, True)
             + deflicker(frames, ACTION, ACTION_FRAMES, False))
        print("%s: %d one-frame colour pops evened out" % (v, n))
    x0, y0, x1, y1 = bounds(data.values())
    ox, oy = -x0 + 1, -y0 + 1
    w, h = x1 - x0 + 3, y1 - y0 + 3
    w += w % 2
    h += h % 2
    names = {"mage": "NagaMage", "raider": "NagaRaider"}
    for v, frames in data.items():
        n = names[v]
        export(sheet(frames, "mid", w, h, ox, oy), OUT + n + ".png")
        export(sheet(frames, "far", w, h, ox, oy), OUT + n + "_Far.png")
        export(sheet(frames, "near", w, h, ox, oy), OUT + n + "_Near.png")
        export(sheet(frames, "glow", w, h, ox, oy), OUT + n + "_Glow.png")
        for g, im in gores(v).items():
            export(im, OUT + "Gores/" + n + "_Gore" + g + ".png")
    export(infused_poison_icon(), OUT + "InfusedPoison.png")
    write_rig(OUT + "NagaRigData.cs", w, h, ox, oy, data["mage"], data["raider"])
    print("cell %dx%d (1x), origin (%d, %d)" % (w, h, ox, oy))
    if args.preview:
        tiles = []
        for v in ("mage", "raider"):
            for k, (planes, glow, _) in enumerate(data[v]):
                tiles.append(frame_image(planes, glow, w, h, ox, oy, (40, 40, 48)))
        cols = 9
        z = 3
        sheet_im = Image.new("RGBA", (cols * (w * z + 4), ((len(tiles) + cols - 1) // cols) * (h * z + 4)), (0, 0, 0, 255))
        for k, t in enumerate(tiles):
            sheet_im.paste(t.resize((w * z, h * z), Image.NEAREST), ((k % cols) * (w * z + 4), (k // cols) * (h * z + 4)))
        sheet_im.save(args.preview)
        print("preview", args.preview)


if __name__ == "__main__":
    main()
