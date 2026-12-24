"""Mechactus v2 (0.24.0): the multiplane pixel-art generator. Run from the repo root:

    python -P art/bosses/mechactus/make_mechactus_art.py [--preview DIR] [--only body|guns|nuke|fx|misc]

The user (2026-12-07): "Redesign Mechactus boss based on the video of this prompt (perform frame-analisis to ensure good
animation quality) make it as similar as possible. it should be a mecha with Cak-ti minuguns (instead of normal miniguns)
and a Cactus nuke missile on its back. Cactus as the plant not the military color. Lower his size in 40%".

The reference (a pixel-art mech animation, 800x800 at 12.5 fps, 4 video px an art pixel) was used for the design, the
proportions, the colours and the timing only (studied frame by frame: idle breath + back exhaust, the braced firing
stance, the barrel heat-up, the 4-frame firing shudder, the overheat vent with lowered smoking guns, the gun raised to the
sky, the hop and its landing, the knockback slide, the stagger, the damaged loop, the blast and the wreck); nothing is
traced: every part is modelled here in the Cogpunk palette.

The v1 sprite (art/bosses/mechactus/previous/make_mechactus_art_v1.py) was 82 art px tall; v2 is 52 (60%).

Rig space: 1 px = one art pixel, y down, the origin on the ground under the hips, the sprite facing left (D4 rule 8).
Planes (D4 rule 14), drawn far -> nuke -> far gun -> middle (+ _Glow) -> near -> near gun (+ its _Glow):
  Mechactus_Far   the far leg
  Mechactus       pelvis, torso, head, the back plate and the launch rack (the middle plane, the NPC texture)
  Mechactus_Near  the near leg
  Mechactus_GunFar / _GunNear   the Cak-ti minigun arms, pre-rendered every 5 degrees (never rotated at runtime) in two
                  barrel-spin phases; the near one carries the near pauldron. _Glow: their heat (faded in code).
  Mechactus_Nuke  the cactus nuke on the back rack (three angles); the flying one is Projectiles/MechactusMissile.
The rig data (cells, origins, per-frame pivots and points, gun muzzles) is written to MechactusRigData.cs.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
from rig import (RAMP, COLOR_INDEX, Xf, Poly, Ellipse, Capsule, Union, Minus, box, Canvas, face, dome, cyl, level, lit,  # noqa: E402
                 selout, soften_orphans, seg_pixels, _hash, ik)
from pixkit import export  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_BOSS = "Content/Bosses/Mechactus/"
OUT_PROJ = OUT_BOSS + "Projectiles/"
OUT_GORE = OUT_BOSS + "Gores/"
OUT_ITEM = OUT_BOSS + "Items/"
RIGDATA = OUT_BOSS + "MechactusRigData.cs"

ST = RAMP["steel"]      # 9: white armour (upper half) and the dark frame (lower half)
BL = RAMP["bloom"]      # 7: cactus-flower pink lights
CA = RAMP["cactus"]     # 5: the Cak-ti barrels and the nuke (the Cak-ti's own greens)
FR = RAMP["frog"]       # 8: deep cactus shadows and pale rib light on the big nuke
OK = RAMP["oak"]        # 6: the Cak-ti stocks
CU = RAMP["copper"]     # 5: the rusted cog joints
IV = RAMP["ivory"]      # 6: spines and petals
GI = RAMP["gilt"]       # 10: brass bands, flower hearts, hazard stripes
SM = RAMP["steam"]      # 4: smoke and glints
EM = RAMP["ember"]      # 4: rocket and jet flames

# ------------------------------------------------------------------------------------------------------------------
# Cells (1x art px; exported 2x). The body cell holds every body pose; the gun cells every aim.
# ------------------------------------------------------------------------------------------------------------------
CW, CH, OX, OY, COLS = 66, 62, 33, 58, 6                  # body: origin (33, 58) = the ground under the hips
GUN_MIN, GUN_MAX, GUN_STEP = -90, 60, 5                  # aim (pitch down, degrees): -90 straight up .. +60 down
GUN_ANGLES = list(range(GUN_MIN, GUN_MAX + 1, GUN_STEP))  # 31
SPINS = 2
FG_W, FG_H, FG_OX, FG_OY, FG_COLS = 58, 92, 47, 46, 8    # far gun cell, origin = the far shoulder pivot
NG_W, NG_H, NG_OX, NG_OY, NG_COLS = 40, 56, 28, 28, 8    # near gun cell, origin = the near shoulder pivot
NUKE_ANGLES = (-12, 0, 12)                                # the nuke's lean with the body (degrees, + = clockwise)
NK_W, NK_H, NK_OX, NK_OY = 40, 36, 12, 30                 # nuke cell, origin = the rack mouth


def P(x, y):
    return (int(math.floor(x)), int(math.floor(y)))


def put(cv, x, y, col, glow=False):
    if glow:
        cv.put_glow(int(x), int(y), col)
    else:
        cv.put(int(x), int(y), col)


def hline(cv, x0, x1, y, col, glow=False, inside=None):
    for x in range(int(x0), int(x1) + 1):
        if inside is None or (x, int(y)) in inside:
            put(cv, x, y, col, glow)


def stroke(cv, pts, col, glow=False, inside=None):
    """A pixel-perfect polyline (no L corners: a step that would make one is dropped)."""
    out = []
    for a, b in zip(pts, pts[1:]):
        seg = seg_pixels(a, b)
        out.extend(seg if not out else seg[1:])
    clean = []
    for q in out:
        if len(clean) >= 2:
            a, b = clean[-2], clean[-1]
            if abs(q[0] - a[0]) == 1 and abs(q[1] - a[1]) == 1 and (b[0] == a[0] or b[1] == a[1]):
                clean[-1] = q
                continue
        clean.append(q)
    for (x, y) in clean:
        if inside is None or (x, y) in inside:
            put(cv, x, y, col, glow)
    return clean


def finish(cv, lit_outline=True):
    soften_orphans(cv, 14.0)
    if lit_outline:
        selout(cv)


def ang_of(dx, dy):
    """Xf.pose angle that turns local 'down' (0, 1) onto (dx, dy)."""
    return math.degrees(math.atan2(-dx, dy))


# ==================================================================================================================
# The body
# ==================================================================================================================
class Pose:
    """One body pose (rig space, art px).
    hip: the pelvis centre; up: the chest anchor's offset from its default spot over the hips; lean: the upper body's
    tilt in degrees (+ = hunched further forward); nf/ff: (ankle x, lift, toe tilt) of the near/far foot; head: the
    head's offset; eye: the slit eye lit (1) or dark (0); rockets/jets: flame frame (0 = none)."""

    def __init__(self, hip=(-3, -17), up=(0, 0), lean=0.0, nf=(-11.0, 0, 0), ff=(11.0, 0, 0), head=(0, 0), eye=1,
                 rockets=0, jets=0, lying=0):
        self.hip, self.up, self.lean, self.nf, self.ff, self.head = hip, up, lean, nf, ff, head
        self.eye, self.rockets, self.jets, self.lying = eye, rockets, jets, lying


THIGH, SHIN = 8.5, 7.0           # bone lengths (art px): short, bulky legs (the reference's)
ANKLE_H = 4.5                    # the ankle joint's height over the sole


def upper_xf(pose):
    """The upper body's space: origin at the chest anchor (11 px over the hips, 1 px ahead), up = -y. A lean turns it
    about the waist; Xf.pose takes clockwise angles and a forward hunch is counter-clockwise for a left-facing body."""
    hx, hy = pose.hip
    ax, ay = hx - 1.0 + pose.up[0], hy - 9.5 + pose.up[1]
    waist = (hx, hy - 2.0)
    return Xf.pose(-pose.lean, waist, (ax - waist[0], ay - waist[1])).then(Xf.pose(0.0, (0.0, 0.0), waist))


def ux(pose, p):
    return upper_xf(pose).fwd(p)


def lighten(cv, x, y, steps=1, top=None):
    """One step up the pixel's own ramp (never onto the ramp's top highlight unless `top` allows it)."""
    col = cv.px.get((x, y))
    if col is None or (x, y) in cv.glow or col not in COLOR_INDEX:
        return
    ramp, idx = COLOR_INDEX[col]
    n = len(RAMP[ramp])
    cap = (n - 2) if top is None else top
    if idx == 0 or idx >= cap:
        return
    cv.px[(x, y)] = RAMP[ramp][min(cap, idx + steps)]


def brushed(cv, xf, inner, seed, density=0.14, cell=3.0):
    """Brushed metal: short streaks along the part's own x, a ramp step darker or lighter, hashed in part space (each
    streak stays on its plate however the plate turns: D4 rule 17)."""
    for (x, y) in list(inner):
        lx, ly = xf.inv((x + 0.5, y + 0.5))
        gx, gy = int(math.floor(lx / cell)), int(math.floor(ly))
        h = _hash(gx, gy, seed)
        if h < density * 0.5:
            cv.darken(x, y, 1)
        elif h < density:
            lighten(cv, x, y, 1)


def rivet_at(cv, xf, p, inner, lit=ST[8], dark=ST[3]):
    x, y = (int(math.floor(v)) for v in xf.fwd(p))
    if (x, y) in inner and (x + 1, y + 1) in inner:
        cv.put(x, y, lit)
        cv.put(x + 1, y + 1, dark)


def brass_bolt(cv, xf, p, inner):
    x, y = (int(math.floor(v)) for v in xf.fwd(p))
    pts = ((x, y, GI[8]), (x + 1, y, GI[5]), (x, y + 1, GI[5]), (x + 1, y + 1, GI[2]))
    if all((a, b) in inner for a, b, _ in pts):
        for a, b, c in pts:
            cv.put(a, b, c)


def draw_foot(cv, ankle_ground, tilt, depth, seed):
    """A big wedge foot: a lit, brushed top plate rising to an ankle block, its side face darker (worked out per pixel
    in the foot's own space, so a tilted foot never re-rolls it), toe splits, a heel spur."""
    ax, ay = ankle_ground
    xf = Xf.pose(tilt, (0.0, 0.0), (ax, ay))
    body = Poly([(-8.0, 0.0), (-8.0, -1.6), (-5.6, -3.6), (-1.6, -4.8), (3.8, -4.8), (6.0, -3.0), (6.0, 0.0)])
    inner = cv.part(xf, body, "steel", face((-0.3, -0.85, 0.42), lo=4, hi=8, gain=1.25, bias=0.15, ramp_len=9, fixed=True,
                                             dither=0.22), depth=depth, seed=seed)
    brushed(cv, xf, inner, seed + 1, density=0.18)
    for (x, y) in list(inner):                                # the side face under the top plate
        lx, ly = xf.inv((x + 0.5, y + 0.5))
        if ly > -1.0:
            cv.darken(x, y, 2)
        elif ly > -2.0:
            cv.darken(x, y, 1)
    stroke(cv, [P(*xf.fwd((-3.6, -3.8))), P(*xf.fwd((-3.6, -1.2)))], ST[max(1, 3 - depth)], inside=inner)   # toe split
    stroke(cv, [P(*xf.fwd((1.6, -4.2))), P(*xf.fwd((1.6, -1.2)))], ST[max(1, 3 - depth)], inside=inner)
    spur = Poly([(3.6, -4.8), (6.6, -6.4), (7.4, -4.6), (6.0, -3.0)])
    cv.part(xf, spur, "steel", face((0.3, -0.8, 0.5), lo=3, hi=6, ramp_len=9, fixed=True), depth=depth, seed=seed + 2)
    return inner


def draw_leg(cv, hip_j, ankle_x, lift, tilt, depth, seed, near):
    """Thigh plate over the knee, a short ribbed piston shin with a brass hydraulic rod behind it, the foot. Two-bone
    IK with the knee forward (-x). Every pattern is worked out per pixel in its part's own space (stable while the
    leg swings)."""
    ax, ay = ankle_x, -lift
    ankle = (ax + 0.5, ay - ANKLE_H)
    knee, _ = ik(hip_j, ankle, THIGH, SHIN, bend=-1)
    draw_foot(cv, (ax, ay), tilt, depth, seed)
    sh_ang = ang_of(ankle[0] - knee[0], ankle[1] - knee[1])
    sxf = Xf.pose(sh_ang, (0.0, 0.0), knee)
    rod = box(2.2, 0.5, 3.8, SHIN)                            # the hydraulic rod at the back of the shin
    cv.part(sxf, rod, "gilt", cyl((2.2, 0.0), (3.8, 0.0), 0.9, lo=2, hi=4, fixed=True), depth=depth, seed=seed + 4)
    shin = box(-2.6, -0.5, 2.6, SHIN + 0.8)
    si = cv.part(sxf, shin, "steel", cyl((-2.6, 0.0), (2.6, 0.0), 2.6, lo=1, hi=4, gain=1.2, fixed=True), depth=depth, seed=seed + 5)
    for (x, y) in list(si):                                   # the accordion ribs and a sheen down the front
        lx, ly = sxf.inv((x + 0.5, y + 0.5))
        if int(math.floor(ly)) % 2 == 1:
            cv.darken(x, y, 1)
        elif -1.6 < lx < -0.6:
            lighten(cv, x, y, 1, top=5)
    joint = Ellipse(0.0, 0.0, 2.8, 2.6)                       # the knee joint under the plate
    cv.part(sxf, joint, "steel", dome(-1.0, -1.0, 3.2, lo=1, hi=5, fixed=True, bevel=True), depth=depth, seed=seed + 6)
    th_ang = ang_of(knee[0] - hip_j[0], knee[1] - hip_j[1])
    txf = Xf.pose(th_ang, (0.0, 0.0), hip_j)
    plate = Poly([(-6.2, -2.4), (4.6, -3.4), (6.6, 1.6), (5.6, THIGH - 0.4), (2.0, THIGH + 2.6), (-4.4, THIGH + 2.0),
                  (-6.8, 4.0)])
    inner = cv.part(txf, plate, "steel", face((-0.5, -0.65, 0.57), lo=3, hi=8, gain=1.35, bias=0.1, ramp_len=9, fixed=True,
                                              dither=0.25), depth=depth, seed=seed + 7, shadow=(1, 1))
    brushed(cv, txf, inner, seed + 8, density=0.22)
    for (x, y) in list(inner):                                # the front face below the crease turns away from the light
        lx, ly = txf.inv((x + 0.5, y + 0.5))
        cy = 4.9 + (lx + 2.0) * (-0.23 if lx > -2.0 else 0.22)
        if ly > cy + 0.5:
            cv.darken(x, y, 2 if ly < THIGH + 0.6 else 3)
    crease = [(-6.6, 4.4), (-2.0, 5.4), (5.8, 3.6)]
    stroke(cv, [P(*txf.fwd(q)) for q in crease], ST[max(2, 3 - depth)], inside=inner)
    stroke(cv, [P(*txf.fwd((-5.4, 1.2))), P(*txf.fwd((4.4, 0.0)))], ST[max(3, 5 - depth)], inside=inner)    # upper seam
    col = BL[4] if (near and not depth) else BL[3]
    for off in (0.0, 2.0):                                    # the reference's pink double stripe
        stroke(cv, [P(*txf.fwd((-3.0 + off, 1.8))), P(*txf.fwd((-1.2 + off, 4.0)))], col, inside=inner)
    rivet_at(cv, txf, (3.6, -1.2), inner)
    rivet_at(cv, txf, (-4.6, 6.6), inner, lit=ST[6], dark=ST[2])
    brass_bolt(cv, txf, (2.6, 6.6), inner)
    return knee


def draw_pelvis(cv, pose, seed):
    hx, hy = pose.hip
    xf = Xf.pose(0.0, (0.0, 0.0), (hx, hy))
    core = Poly([(-6.5, -4.0), (7.0, -4.0), (6.0, 2.0), (2.0, 3.6), (-3.0, 3.6), (-6.5, 1.0)])
    inner = cv.part(xf, core, "steel", face((-0.2, -0.4, 0.9), lo=1, hi=4, gain=1.0, ramp_len=9, fixed=True), seed=seed)
    stroke(cv, [P(*xf.fwd((-5.5, -1.5))), P(*xf.fwd((6.0, -1.5)))], ST[3], inside=inner)
    for (lx, ly, k) in ((-2, -1, 2), (-1, -1, 3), (-2, 0, 1), (-1, 0, 2), (0, 0, 1)):   # the maroon power core
        x, y = xf.fwd((lx + 0.5, ly + 0.5))
        if P(x, y) in inner:
            put(cv, x, y, BL[k])
    rivet_at(cv, xf, (4.5, -3.0), inner, lit=ST[5], dark=ST[1])


def draw_hose(cv, a, b, bulge, depth=0):
    """A hanging hose (the reference's cables): a 2 px dark line on a curve from a to b, its top row catching light."""
    pts = []
    for k in range(13):
        t = k / 12.0
        x = a[0] + (b[0] - a[0]) * t + bulge[0] * 4 * t * (1 - t)
        y = a[1] + (b[1] - a[1]) * t + bulge[1] * 4 * t * (1 - t)
        pts.append(P(x, y))
    lo = stroke(cv, pts, ST[max(1, 2 - depth)])
    for (x, y) in lo:
        if (x, y + 1) not in cv.px:
            cv.put(x, y + 1, ST[1])
    for (x, y) in lo[2:-2:3]:
        cv.put(x, y, ST[3])
    if len(lo) > 3:                                           # copper clamps at both ends
        for (x, y) in (lo[1], lo[-2]):
            cv.put(x, y, CU[3])
            cv.put(x, y + 1, CU[1])


def draw_torso(cv, pose, seed):
    """The barrel chest (mostly behind the guns and pauldrons) on a ribbed waist, a dark collar under the head."""
    xf = upper_xf(pose)
    hx, hy = pose.hip
    waist = Poly([(hx - 5.0, hy - 1.0), (hx + 5.0, hy - 1.0), (hx + 5.5, hy - 7.5), (hx - 5.5, hy - 7.5)])
    wi = cv.part(Xf(), waist, "steel", cyl((hx - 5.0, 0.0), (hx + 5.0, 0.0), 5.0, lo=1, hi=4, gain=1.1, fixed=True), seed=seed)
    for yy in (hy - 3.5, hy - 5.5):
        for xx in range(int(hx) - 4, int(hx) + 5):
            if (xx, int(math.floor(yy))) in wi:
                cv.darken(xx, int(math.floor(yy)), 1)
    draw_hose(cv, xf.fwd((9.5, 1.0)), (hx + 6.0, hy - 1.0), (3.0, 1.5))
    chest = Union(Ellipse(0.5, -1.5, 10.5, 8.0), box(-9.0, -1.5, 10.0, 6.0))
    ci = cv.part(xf, chest, "steel", dome(-3.5, -5.0, 11.0, lo=3, hi=8, gain=1.3, bias=0.1, fixed=True, dither=0.22, bevel=True),
                 seed=seed + 1, shadow=(1, 1))
    brushed(cv, xf, ci, seed + 2, density=0.2)
    stroke(cv, [P(*xf.fwd((-7.5, 3.0))), P(*xf.fwd((8.0, 3.0)))], ST[4], inside=ci)
    stroke(cv, [P(*xf.fwd((-1.0, -8.0))), P(*xf.fwd((-1.0, 2.6)))], ST[5], inside=ci)
    collar = box(-6.0, -9.5, 2.0, -7.6)
    cv.part(xf, collar, "steel", face((0.0, -0.4, 0.9), lo=1, hi=3, ramp_len=9, fixed=True), seed=seed + 3)
    for (lx, ly) in ((-6.0, 1.2), (-6.0, 2.0)):                                               # chest light (glow)
        x, y = xf.fwd((lx, ly))
        if P(x, y) in ci:
            put(cv, x, y, BL[4], glow=True)
    rivet_at(cv, xf, (6.0, 0.0), ci)
    rivet_at(cv, xf, (-7.0, 4.4), ci, lit=ST[6], dark=ST[2])
    brass_bolt(cv, xf, (3.0, 4.2), ci)
    return ci


def draw_head(cv, pose, seed):
    """The helmet sunk in front between the pauldron and the back plate: a white dome, a dark visor frame round the
    pink slit eye (glow when lit), a crest seam, a cheek vent."""
    xf = upper_xf(pose).then(Xf.pose(0.0, (0.0, 0.0), (-2.5 + pose.head[0], -12.5 + pose.head[1])))
    neck = box(-2.0, 0.0, 4.5, 4.5)
    cv.part(xf, neck, "steel", face((0.0, -0.3, 0.95), lo=1, hi=3, ramp_len=9, fixed=True), seed=seed)
    helm = Union(Ellipse(0.4, -2.0, 4.6, 4.2), box(-4.2, -2.0, 5.0, 3.0))
    hi_ = cv.part(xf, helm, "steel", dome(-1.2, -3.6, 4.8, lo=3, hi=8, gain=1.3, bias=0.2, fixed=True, dither=0.2, bevel=True),
                  seed=seed + 1, shadow=(1, 1))
    visor = Poly([(-4.2, -3.0), (-0.8, -3.0), (-0.2, 3.0), (-4.2, 3.0)])
    cv.part(xf, visor, "steel", face((0.0, 0.0, 1.0), lo=1, hi=2, ramp_len=9, fixed=True), seed=seed + 2)
    ex, ey = xf.fwd((-2.8, -2.2))
    for k in range(3):
        col = (BL[6], BL[5], BL[4])[k] if pose.eye else (BL[2], BL[1], BL[1])[k]
        put(cv, ex, ey + k, col, glow=bool(pose.eye))
    if pose.eye:
        cx, cy = xf.fwd((-1.6, 1.8))
        put(cv, cx, cy, BL[3], glow=True)
    stroke(cv, [P(*xf.fwd((0.6, -5.2))), P(*xf.fwd((3.4, -2.4)))], ST[5], inside=hi_)
    for k in range(2):                                        # cheek vent
        x, y = xf.fwd((2.0 + k * 1.0, 1.2))
        if P(x, y) in hi_:
            cv.darken(int(math.floor(x)), int(math.floor(y)), 3)


def draw_backplate(cv, pose, seed):
    """The far shoulder: a wide, flat hump of armour under a raised ridge plate, the pink circuit 'C' round a dark port
    (glow), a vent grille, brushed metal, rivets and brass bolts."""
    xf = upper_xf(pose).then(Xf.pose(0.0, (0.0, 0.0), (7.0, -8.0)))
    hump = Union(Ellipse(0.5, -0.5, 10.2, 6.4), box(-8.8, -0.5, 10.6, 6.2))
    inner = cv.part(xf, hump, "steel", dome(-3.4, -3.4, 11.0, lo=3, hi=8, gain=1.35, bias=0.05, fixed=True, dither=0.22, bevel=True),
                    seed=seed, shadow=(1, 1))
    brushed(cv, xf, inner, seed + 3, density=0.2)
    ridge = Union(Ellipse(-0.6, -3.6, 7.4, 3.0), box(-7.6, -3.6, 6.4, -1.8))
    ri = cv.part(xf, ridge, "steel", dome(-3.2, -5.6, 8.0, lo=4, hi=8, gain=1.3, bias=0.25, fixed=True, bevel=True), seed=seed + 2)
    stroke(cv, [P(*xf.fwd((-6.4, -4.6))), P(*xf.fwd((-2.0, -6.2)))], ST[8], inside=ri)        # the ridge's lit lip
    port = Ellipse(3.0, 1.6, 2.6, 2.4)
    cv.part(xf, port, "steel", dome(2.2, 0.8, 2.8, lo=1, hi=2, fixed=True), seed=seed + 1)
    pc = P(*xf.fwd((3.0, 1.6)))
    put(cv, pc[0], pc[1], BL[3], glow=True)
    arc = [P(*xf.fwd((3.0 + 4.8 * math.cos(math.radians(a)), 1.6 + 3.8 * math.sin(math.radians(a)))))
           for a in range(-70, 215, 15)]
    stroke(cv, arc, BL[4], glow=True, inside=inner - ri)
    for k in range(3):                                                                         # vent grille
        stroke(cv, [P(*xf.fwd((-6.6 + k * 2.0, 1.4))), P(*xf.fwd((-6.6 + k * 2.0, 4.4)))], ST[2], inside=inner)
    stroke(cv, [P(*xf.fwd((-8.0, 5.0))), P(*xf.fwd((9.6, 5.0)))], ST[4], inside=inner)
    rivet_at(cv, xf, (8.4, -1.6), inner)
    rivet_at(cv, xf, (-1.0, 4.2), inner, lit=ST[6], dark=ST[2])
    brass_bolt(cv, xf, (7.0, 3.0), inner)
    brass_bolt(cv, xf, (-4.8, -5.0), ri)
    draw_cog(cv, xf, 8.2, -3.4, 1.7, 0, seed + 9)                                             # the Cak-ti's rusted cog


RACK_ANGLE = 46.0          # the nuke points up and back


def rack_xf(pose):
    return upper_xf(pose).then(Xf.pose(RACK_ANGLE, (0.0, 0.0), (11.0, -8.5)))


def draw_rack(cv, pose, seed):
    """The launch rack on the back: a dark frame open at the top, two vent slits at its foot (the exhaust)."""
    xf = rack_xf(pose)
    frame = Union(box(-4.6, -2.0, 4.6, 7.0), Ellipse(0.0, 7.0, 4.6, 2.2))
    inner = cv.part(xf, frame, "steel", cyl((-4.6, 0.0), (4.6, 0.0), 4.6, lo=1, hi=4, gain=1.2, fixed=True), seed=seed)
    for ly in (3.0, 5.0):
        stroke(cv, [P(*xf.fwd((-2.6, ly))), P(*xf.fwd((2.6, ly)))], ST[1], inside=inner)
    for (x, y) in list(inner):                                # a hazard band round the rack's mouth (gilt / dark)
        lx, ly = xf.inv((x + 0.5, y + 0.5))
        if -1.6 < ly < 0.4:
            put(cv, x, y, GI[6] if int(math.floor(lx - ly + 20)) % 3 else ST[1])
    lx, ly = xf.fwd((3.2, 1.0))
    if P(lx, ly) in inner:
        put(cv, lx, ly, BL[4], glow=True)


def nuke_lean_index(pose):
    """The pre-rendered nuke nearest the rack's real tilt: a forward hunch turns the rack towards upright (-12), a lean
    back turns it further back (+12)."""
    return 0 if pose.lean > 9 else (2 if pose.lean < -6 else 1)


def rack_mouth(pose):
    return rack_xf(pose).fwd((0.0, -1.0))


def rack_vent(pose):
    return rack_xf(pose).fwd((0.0, 8.5))


def near_pivot(pose):
    return ux(pose, (-9.0, -6.0))


def far_pivot(pose):
    return ux(pose, (1.0, -6.0))


def render_body(pose, seed=11):
    far, mid, near = Canvas(), Canvas(), Canvas()
    hx, hy = pose.hip
    n_hip = (hx - 3.0, hy + 0.5)
    f_hip = (hx + 4.0, hy - 0.5)
    nx, nlift, ntilt = pose.nf
    fx, flift, ftilt = pose.ff
    draw_leg(far, f_hip, fx, flift, ftilt, 1, seed + 100, near=False)
    draw_rack(mid, pose, seed + 40)
    draw_backplate(mid, pose, seed + 60)
    draw_pelvis(mid, pose, seed + 50)
    draw_torso(mid, pose, seed + 70)
    draw_head(mid, pose, seed + 80)
    draw_leg(near, n_hip, nx, nlift, ntilt, 0, seed + 200, near=True)
    for cv in (far, mid, near):
        finish(cv)
    pts = {
        "near_pivot": near_pivot(pose), "far_pivot": far_pivot(pose), "mouth": rack_mouth(pose), "vent": rack_vent(pose),
        "eye": upper_xf(pose).fwd((-5.3 + pose.head[0], -13.7 + pose.head[1])),
    }
    return far, mid, near, pts


# ==================================================================================================================
# The Cak-ti miniguns (overlays turning about the shoulders)
# ==================================================================================================================
def gun_xf(angle, pivot=(0.0, 0.0)):
    """Local gun space (x forward = -x, y down) turned so the barrel pitches `angle` degrees down."""
    return Xf.pose(-angle, (0.0, 0.0), pivot)


def draw_cog(cv, xf, cx, cy, r, depth, seed):
    """A small rusted cog (the Cak-ti's joint): a copper disc with tooth bumps and a dark hub."""
    teeth = [Ellipse(cx + (r + 0.5) * math.cos(math.radians(a)), cy + (r + 0.5) * math.sin(math.radians(a)), 0.9, 0.9)
             for a in range(0, 360, 60)]
    shape = Union(Ellipse(cx, cy, r, r), *teeth)
    inner = cv.part(xf, shape, "copper", dome(cx - 0.8, cy - 0.8, r + 0.8, lo=1, hi=3, fixed=True), depth=depth, seed=seed)
    hx, hy = xf.fwd((cx, cy))
    if P(hx, hy) in inner:
        put(cv, hx, hy, CU[0])
    return inner


def draw_flower(cv, xf, cx, cy, depth, pink=False):
    """The Cak-ti's blossom: petals round a gilt heart (white like the gun's; pink on the nuke)."""
    pet = (BL[5], BL[4], BL[3]) if pink else ((IV[5], IV[4], IV[3]) if not depth else (IV[4], IV[3], IV[2]))
    pts = [((0, -1), pet[0]), ((-1, 0), pet[0]), ((1, 0), pet[1]), ((0, 1), pet[2]), ((-1, -1), pet[1]), ((1, -1), pet[2])]
    for (dx, dy), col in pts:
        x, y = xf.fwd((cx + dx + 0.5, cy + dy + 0.5))
        put(cv, x, y, col)
    x, y = xf.fwd((cx + 0.5, cy + 0.5))
    put(cv, x, y, GI[7] if not depth else GI[6])


def draw_barrels(cv, xf, x0, x1, y0, y1, spin, depth, seed, rings, glow_cv=None, face_bores=False):
    """The rotary cactus barrel cluster along local x (x0 = muzzle end, x1 = breech): cactus green with ridges (a lit
    row over each dark gap between the turning barrels; the gaps move a pixel per spin phase), brass bands, two-pixel
    ivory spines; a brass muzzle ring with bores."""
    body = box(x0, y0, x1, y1)
    mid_y = (y0 + y1) * 0.5
    r = (y1 - y0) * 0.5
    inner = cv.part(xf, body, "cactus", cyl((0.0, mid_y), (1.0, mid_y), r, lo=1, hi=4, gain=1.3, bias=0.05, snap=45),
                    depth=depth, seed=seed)
    ph = spin % 2
    gy = y0 + 1.5 + ph
    while gy < y1 - 0.8:
        for xx in range(int(math.floor(x0)) + 1, int(math.floor(x1))):
            x, y = xf.fwd((xx + 0.5, gy))
            q = P(x, y)
            if q in inner:
                cv.darken(q[0], q[1], 2)
            x2, y2 = xf.fwd((xx + 0.5, gy - 1.0))
            q2 = P(x2, y2)
            if q2 in inner and q2 != q:
                col = cv.px.get(q2)
                if col in COLOR_INDEX and COLOR_INDEX[col][0] == "cactus":
                    k = COLOR_INDEX[col][1]
                    cv.put(q2[0], q2[1], CA[min(4 - (1 if depth else 0), k + 1)])
        gy += 2.0
    for rx in rings:
        band = box(rx, y0 - 0.6, rx + 1.6, y1 + 0.6)
        cv.part(xf, band, "gilt", cyl((0.0, mid_y), (1.0, mid_y), r + 0.6, lo=2, hi=7, snap=45), depth=depth, seed=seed + 3)
    mz = box(x0 - 1.8, y0 - 0.6, x0 + 0.4, y1 + 0.6)
    mi = cv.part(xf, mz, "gilt", cyl((0.0, mid_y), (1.0, mid_y), r + 0.6, lo=2, hi=7, snap=45), depth=depth, seed=seed + 4)
    for k in range(int(math.floor(y0 + 0.5 + ph)), int(math.ceil(y1)), 2):
        x, y = xf.fwd((x0 - 0.8, k + 0.5))
        if P(x, y) in mi:
            put(cv, x, y, GI[1] if not face_bores else CA[0])
    start = int(math.floor(x0)) + 3 + ph * 2
    for k, xx in enumerate(range(start, int(math.floor(x1)) - 1, 4)):
        top = (k % 2 == 0)
        for n in (1, 2):
            ly = y0 - n + 0.4 if top else y1 + n - 1.2
            x, y = xf.fwd((xx + 0.5, ly + 0.5))
            col = (IV[5] if n == 2 else IV[3]) if not depth else (IV[4] if n == 2 else IV[2])
            put(cv, x, y, col)
    if glow_cv is not None:                                  # heat: the ridges glow from the muzzle back (faded in code)
        for xx in range(int(math.floor(x0)), int(math.floor(x1)) - 1):
            heat = (xx - x0) / max(1.0, (x1 - x0))
            if heat > 0.72:
                continue
            gy = y0 + 0.5 + ph
            while gy < y1 - 0.5:
                x, y = xf.fwd((xx + 0.5, gy))
                if P(x, y) in inner:
                    col = BL[5] if heat < 0.18 else (BL[4] if heat < 0.42 else BL[3])
                    glow_cv.put(int(math.floor(x)), int(math.floor(y)), col)
                gy += 2.0
        for k in range(int(math.floor(y0 + 0.5 + ph)), int(math.ceil(y1)), 2):
            x, y = xf.fwd((x0 - 0.8, k + 0.5))
            glow_cv.put(int(math.floor(x)), int(math.floor(y)), BL[6])
    return inner


NEAR_MIN, NEAR_MAX = -30, 45      # the near (hip) gun's aim range; the far arm covers GUN_MIN..GUN_MAX
NEAR_GRIP = (4.0, 9.0)            # the near gun turns about its grip (its housing's middle), not the shoulder


def render_gun_far(angle, spin, seed=301):
    """The far Cak-ti minigun: the long one (the reference's upper gun) on the far arm, a ramp step darker (far):
    a thick cactus barrel cluster over a dark under-rail, a dark receiver with the reference's pink power stripe, a
    wooden grip and the rusted cog, the blossom on top."""
    cv, glow = Canvas(), Canvas()
    xf = gun_xf(angle)
    d = 1
    rail = box(-31.0, 4.0, -5.0, 6.2)
    ri = cv.part(xf, rail, "steel", face((-0.2, -0.6, 0.77), lo=1, hi=3, ramp_len=9, snap=45), depth=d, seed=seed + 1)
    for k in range(-29, -5, 4):
        x, y = xf.fwd((k + 0.5, 5.2))
        if P(x, y) in ri:
            put(cv, x, y, ST[3])
    housing = Poly([(-7.0, -2.6), (4.0, -2.6), (6.4, -0.6), (6.4, 5.6), (-7.0, 5.6)])
    hin = cv.part(xf, housing, "steel", face((-0.3, -0.7, 0.65), lo=1, hi=4, gain=1.2, ramp_len=9, snap=45), depth=d,
                  seed=seed + 2)
    stroke(cv, [P(*xf.fwd((-6.0, -1.4))), P(*xf.fwd((4.0, -1.4)))], BL[4], glow=True, inside=hin)
    grip = Poly([(-1.0, 4.6), (3.6, 4.6), (4.6, 8.6), (1.0, 8.6)])
    cv.part(xf, grip, "oak", face((-0.4, -0.5, 0.75), lo=2, hi=5, ramp_len=6, snap=45), depth=d, seed=seed + 3)
    draw_cog(cv, xf, -2.6, 1.8, 1.8, d, seed + 4)
    draw_barrels(cv, xf, -34.0, -7.0, -1.6, 4.4, spin, d, seed + 5, rings=(-26.0, -15.5), glow_cv=glow)
    draw_flower(cv, xf, -20.5, -3.4, d)
    joint = Ellipse(1.0, 1.0, 2.8, 2.8)
    cv.part(xf, joint, "steel", dome(0.0, 0.0, 3.2, lo=1, hi=4, snap=45), depth=d, seed=seed)
    finish(cv)
    for (x, y), col in list(cv.glow.items()):
        glow.put(x, y, col)
    return cv, glow, xf.fwd((-36.6, 1.4))


def render_gun_near(angle, spin, seed=401):
    """The near Cak-ti minigun: the fat drum gun (the reference's lower gun) under the near pauldron (which turns a
    third as far as the arm): a fat cactus barrel cluster behind a brass drum face with the bores, a dark receiver with
    a pink power line, a wooden stock and the rusted cog, a cable loop."""
    cv, glow = Canvas(), Canvas()
    xf = Xf.pose(-angle, NEAR_GRIP, (0.0, 0.0))             # the gun turns about its grip, held in front of the body
    top = xf.fwd((0.4, 5.0))                                 # the arm runs from the shoulder to the gun's top
    arm = Capsule((0.0, 0.5), top, 2.8)
    cv.part(Xf(), arm, "steel", cyl((-1.0, 0.0), (1.0, 0.0), 2.8, lo=3, hi=7, fixed=True), seed=seed + 1)
    stock = Poly([(10.0, 6.0), (16.0, 7.2), (16.0, 12.6), (10.0, 12.6)])
    cv.part(xf, stock, "oak", face((-0.3, -0.6, 0.75), lo=2, hi=5, ramp_len=6, snap=45), seed=seed + 3)
    housing = Poly([(-2.4, 4.2), (9.0, 4.2), (11.4, 6.2), (11.4, 13.4), (-2.4, 13.4)])
    hin = cv.part(xf, housing, "steel", face((-0.3, -0.7, 0.65), lo=1, hi=4, gain=1.25, ramp_len=9, snap=45), seed=seed + 2,
                  shadow=(1, 1))
    stroke(cv, [P(*xf.fwd((-1.4, 5.6))), P(*xf.fwd((9.4, 5.6)))], BL[4], glow=True, inside=hin)
    for k in (4.5, 8.5):
        stroke(cv, [P(*xf.fwd((k, 6.6))), P(*xf.fwd((k, 12.6)))], ST[4], inside=hin)
    draw_cog(cv, xf, 1.6, 9.6, 2.4, 0, seed + 4)
    draw_barrels(cv, xf, -16.0, -2.2, 4.4, 13.6, spin, 0, seed + 5, rings=(-9.5,), glow_cv=glow, face_bores=True)
    draw_flower(cv, xf, -7.5, 3.0, 0)
    a, b = xf.fwd((9.0, 13.6)), xf.fwd((2.0, 13.6))
    c = xf.fwd((5.5, 16.6))
    stroke(cv, [P(*a), P(*c), P(*b)], ST[1])
    pxf = Xf.pose(-angle * 0.33, (0.0, 0.0), (0.0, -1.0))
    rim = box(-6.8, 0.0, 8.0, 3.4)
    rin = cv.part(pxf, rim, "steel", face((-0.2, 0.4, 0.9), lo=1, hi=4, ramp_len=9, fixed=True), seed=seed + 8, shadow=(1, 1))
    stroke(cv, [P(*pxf.fwd((-5.6, 1.6))), P(*pxf.fwd((6.8, 1.6)))], BL[4], glow=True, inside=rin)
    paul = Union(Ellipse(0.6, -2.2, 8.0, 4.6), box(-7.2, -2.2, 8.4, 0.8))
    pin = cv.part(pxf, paul, "steel", dome(-3.0, -4.6, 9.0, lo=3, hi=8, gain=1.35, bias=0.1, fixed=True, dither=0.16),
                  seed=seed + 7, shadow=(1, 1))
    stroke(cv, [P(*pxf.fwd((-6.0, -1.0))), P(*pxf.fwd((-2.6, -5.0)))], ST[8], inside=pin)       # the lit lip
    stroke(cv, [P(*pxf.fwd((1.4, -6.4))), P(*pxf.fwd((6.6, -2.0)))], ST[5], inside=pin)       # a panel seam
    for (lx, ly) in ((5.0, -3.0), (-4.4, -0.2)):
        x, y = pxf.fwd((lx, ly))
        if P(x, y) in pin:
            put(cv, x, y, ST[8])
            put(cv, x + 1, y + 1, ST[4])
    finish(cv)
    for (x, y), col in list(cv.glow.items()):
        glow.put(x, y, col)
    return cv, glow, xf.fwd((-18.6, 9.0))


# ==================================================================================================================
# The cactus nuke (on the rack, and in flight)
# ==================================================================================================================
def render_nuke(lean, seed=501):
    """A saguaro-shaped nuke: a ribbed green trunk with spines, two saguaro arms raised like a cactus's, a gilt hazard
    band, a pointed steel warhead crowned by a pink blossom, a radiation mark, steel tail fins round the nozzle (inside
    the rack). Axis: local up (-y) from the nozzle at (0, 0)."""
    cv = Canvas()
    xf = Xf.pose(RACK_ANGLE + lean, (0.0, 0.0), (0.0, 0.0))
    fins = Poly([(-6.0, 2.6), (-4.0, -1.6), (4.0, -1.6), (6.0, 2.6), (3.6, 4.2), (-3.6, 4.2)])
    cv.part(xf, fins, "steel", face((-0.4, -0.6, 0.7), lo=2, hi=6, ramp_len=9, fixed=True), seed=seed)
    trunk = box(-4.4, -15.0, 4.4, 0.0)
    tin = cv.part(xf, trunk, "cactus", cyl((-4.4, 0.0), (4.4, 0.0), 4.4, lo=1, hi=3, gain=1.25, bias=0.0, fixed=True),
                  seed=seed + 1)
    for lx in (-2.2, 0.2, 2.6):                              # the saguaro's ribs: a dark groove, a lit ridge beside it
        for ly in range(-14, 0):
            x, y = xf.fwd((lx, ly + 0.5))
            q = P(x, y)
            if q in tin:
                cv.darken(q[0], q[1], 1)
            x2, y2 = xf.fwd((lx - 1.0, ly + 0.5))
            q2 = P(x2, y2)
            if q2 in tin and q2 != q and cv.px.get(q2) in (CA[2], CA[3]):
                cv.put(q2[0], q2[1], CA[min(4, COLOR_INDEX[cv.px[q2]][1] + 1)])
    arm_r = Union(Capsule((3.8, -3.4), (7.6, -4.0), 1.8), Capsule((7.6, -4.0), (7.8, -9.4), 1.8))
    arm_l = Union(Capsule((-3.8, -5.8), (-7.8, -6.4), 1.9), Capsule((-7.8, -6.4), (-8.0, -12.0), 1.9))
    cv.part(xf, arm_r, "cactus", dome(6.8, -8.4, 3.8, lo=1, hi=3, fixed=True), seed=seed + 2)
    cv.part(xf, arm_l, "cactus", dome(-8.8, -11.0, 3.8, lo=1, hi=4, fixed=True), seed=seed + 3)
    band = box(-4.6, -14.0, 4.6, -11.6)
    bi = cv.part(xf, band, "gilt", cyl((-4.6, 0.0), (4.6, 0.0), 4.6, lo=3, hi=7, fixed=True), seed=seed + 4)
    for (x, y) in bi:
        lx, ly = xf.inv((x + 0.5, y + 0.5))
        if int(math.floor(lx - ly + 40)) % 3 == 0:
            put(cv, x, y, ST[1])
    tip = Poly([(-4.2, -14.0), (4.2, -14.0), (3.6, -18.0), (1.4, -21.2), (-1.4, -21.2), (-3.6, -18.0)])
    cv.part(xf, tip, "steel", face((-0.55, -0.45, 0.7), lo=3, hi=8, gain=1.3, ramp_len=9, fixed=True), seed=seed + 5)
    x, y = xf.fwd((-1.8, -17.4))
    put(cv, x, y, SM[3])
    rx, ry = -0.5, -6.4
    for (dx, dy, col) in ((-1, -1, GI[7]), (0, -1, GI[8]), (1, -1, GI[7]), (-1, 0, GI[6]), (0, 0, ST[1]), (1, 0, GI[6]),
                          (-1, 1, GI[5]), (0, 1, GI[6]), (1, 1, GI[5])):
        x, y = xf.fwd((rx + dx + 0.5, ry + dy + 0.5))
        if P(x, y) in tin:
            put(cv, x, y, col)
    for ly in range(-14, 0, 3):
        for side, col in ((-5.0, IV[5]), (4.8, IV[4])):
            x, y = xf.fwd((side, ly + (1.5 if side > 0 else 0.0)))
            put(cv, x, y, col)
    draw_flower(cv, xf, -0.5, -23.0, 0, pink=True)
    finish(cv)
    return cv


# ==================================================================================================================
# Raster helpers
# ==================================================================================================================
def to_cell(cv, w, h, ox, oy, glow_only=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    src = cv.glow if glow_only else cv.px
    for (x, y), col in src.items():
        ix, iy = x + ox, y + oy
        if 0 <= ix < w and 0 <= iy < h:
            px[ix, iy] = tuple(col) + (255,)
    return img


def pack(cells, cols, gap=1):
    cw, ch = cells[0].size
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * (cw + gap), rows * (ch + gap)), (0, 0, 0, 0))
    for k, c in enumerate(cells):
        sheet.alpha_composite(c, ((k % cols) * (cw + gap), (k // cols) * (ch + gap)))
    return sheet


def composite_preview(pose, near_angle=8, far_angle=4, spin=0, lean_idx=1, path=None, scale=6):
    """Every layer of one pose in draw order, over a dark and a light background (for looking at it)."""
    far, mid, near, pts = render_body(pose)
    fg, fgg, fmz = render_gun_far(far_angle, spin)
    ng, ngg, nmz = render_gun_near(near_angle, spin)
    nk = render_nuke(NUKE_ANGLES[lean_idx] - 0)
    W, H, ox, oy = 96, 72, 56, 62
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def stamp(cv, dx=0, dy=0, glow_only=False):
        src = cv.glow if glow_only else cv.px
        for (x, y), col in src.items():
            ix, iy = x + dx + ox, y + dy + oy
            if 0 <= ix < W and 0 <= iy < H:
                img.putpixel((ix, iy), tuple(col) + (255,))
    stamp(far)
    mx, my = pts["mouth"]
    stamp(nk, int(round(mx)), int(round(my)))
    fx, fy = pts["far_pivot"]
    stamp(fg, int(round(fx)), int(round(fy)))
    stamp(mid)
    stamp(near)
    nx, ny = pts["near_pivot"]
    stamp(ng, int(round(nx)), int(round(ny)))
    if path:
        out = Image.new("RGBA", (W * scale * 2 + 24, H * scale + 16), (0, 0, 0, 255))
        for k, bg in enumerate(((34, 34, 42), (190, 200, 214))):
            band = Image.new("RGBA", (W * scale, H * scale), bg + (255,))
            band.alpha_composite(img.resize((W * scale, H * scale), Image.NEAREST))
            out.alpha_composite(band, (8 + k * (W * scale + 8), 8))
        out.save(path)
        print("wrote", path)
    return img


# ==================================================================================================================
# Frames
# ==================================================================================================================
# The walk: a heavy shuffle (the front foot steps out, the back foot catches up), 10 frames a step: 8 swing frames that
# carry the body WALK_ADVANCE art px each (root motion: the planted foot slides back exactly that far in rig space, one
# pixel a frame so nothing jumps), then a stomp and a settle. WALK_TICKS: the swing quick, the stomp held.
WALK_ADVANCE = (1, 1, 1, 1, 1, 1, 1, 1, 0, 0) * 2
WALK_TICKS = (2, 2, 2, 2, 2, 2, 2, 2, 4, 4) * 2


def walk_poses():
    out = []
    lifts = [1, 2, 3, 4, 4, 3, 2, 1, 0, 0]
    hips = [-16, -16, -15, -15, -15, -15, -16, -16, -16, -16]
    ups = [(0, 0)] * 8 + [(-1, 1), (0, 0)]       # the stomp: the upper body sinks and leans a pixel (no tilt, D4 rule 17)
    # step A: the near (front) foot swings -4 -> -12, the far foot slides back 4 -> 12
    for k in range(10):
        sw = -4 - min(8, k + 1)
        st = 4 + min(8, k + 1)
        out.append(Pose(hip=(-3, hips[k]), nf=(sw, lifts[k], 0), ff=(st, 0, 0), up=ups[k]))
    # step B: the far (back) foot swings 12 -> 4, the near foot slides back -12 -> -4
    for k in range(10):
        sw = 12 - min(8, k + 1)
        st = -12 + min(8, k + 1)
        out.append(Pose(hip=(-3, hips[k]), nf=(st, 0, 0), ff=(sw, lifts[k], 0), up=ups[k]))
    return out


def frame_list():
    """(sequence name, [poses]) in sheet order, plus per-frame flags."""
    seqs = []
    seqs.append(("Idle", [Pose(), Pose(up=(0, 1)), Pose(up=(0, 1), head=(0, 1)), Pose(up=(0, 0), head=(0, 0))]))
    seqs.append(("Walk", walk_poses()))
    seqs.append(("BraceIn", [Pose(hip=(-3, -14), lean=8, nf=(-13, 1, -6), ff=(12, 0, 0), up=(-1, 0))]))
    seqs.append(("Brace", [Pose(hip=(-3, -15), lean=6, nf=(-14, 0, 0), ff=(13, 0, 0), up=(-1, 0)),
                           Pose(hip=(-2, -15), lean=6, nf=(-14, 0, 0), ff=(13, 0, 0), up=(-1, 0))]))
    seqs.append(("Vent", [Pose(hip=(-3, -16), lean=-2, nf=(-12, 0, 0), ff=(12, 0, 0), up=(0, 1), head=(0, 1)),
                          Pose(hip=(-3, -16), lean=-2, nf=(-12, 0, 0), ff=(12, 0, 0), up=(0, 2), head=(0, 1)),
                          Pose(hip=(-3, -16), lean=-2, nf=(-12, 0, 0), ff=(12, 0, 0), up=(0, 2), head=(0, 2)),
                          Pose(hip=(-3, -16), lean=-2, nf=(-12, 0, 0), ff=(12, 0, 0), up=(0, 1), head=(0, 2))]))
    seqs.append(("Crouch", [Pose(hip=(-3, -12), lean=10, nf=(-13, 0, 0), ff=(13, 0, 0), up=(0, 1)),
                            Pose(hip=(-3, -14), lean=6, nf=(-12, 0, 0), ff=(12, 0, 0))]))
    seqs.append(("Air", [Pose(hip=(-3, -18), lean=4, nf=(-8, 6, -14), ff=(8, 5, 10)),
                         Pose(hip=(-3, -19), lean=-2, nf=(-10, 0, -8), ff=(10, 0, 8))]))
    seqs.append(("DashCharge", [Pose(hip=(-3, -14), lean=-6, nf=(-13, 0, 0), ff=(12, 0, 0)),
                                Pose(hip=(-2, -14), lean=-6, nf=(-13, 0, 0), ff=(12, 0, 0))]))
    seqs.append(("Ram", [Pose(hip=(-4, -15), lean=16, nf=(-14, 0, 0), ff=(14, 2, 22), jets=1),
                         Pose(hip=(-4, -15), lean=16, nf=(-14, 0, 0), ff=(14, 2, 22), jets=2)]))
    seqs.append(("Brake", [Pose(hip=(-2, -14), lean=-10, nf=(-15, 0, -12), ff=(10, 0, 0))]))
    seqs.append(("Hover", [Pose(hip=(-3, -19), lean=2, nf=(-8, 1, -22), ff=(8, 1, -16), rockets=1),
                           Pose(hip=(-3, -19), lean=2, nf=(-8, 1, -22), ff=(8, 1, -16), rockets=2)]))
    seqs.append(("Stun", [Pose(hip=(-3, -12), lean=14, nf=(-12, 0, 0), ff=(12, 0, 0), up=(0, 1), head=(0, 2)),
                          Pose(hip=(-3, -12), lean=14, nf=(-12, 0, 0), ff=(12, 0, 0), up=(0, 1), head=(0, 3))]))
    seqs.append(("Kneel", [Pose(hip=(-3, -10), lean=24, nf=(-7, 0, 18), ff=(9, 0, 22), up=(0, 1), head=(0, 2))]))
    seqs.append(("Wreck", [Pose(hip=(-3, -8), lean=52, nf=(-6, 0, 26), ff=(9, 0, 30), up=(0, 2), head=(0, 3), eye=0,
                                lying=1)]))
    return seqs


# Gun aims each frame shows at rest (code overrides them while aiming): pitch-down degrees, far then near.
REST_AIM = {"Idle": (4, 6), "Walk": (6, 8), "BraceIn": (8, 10), "Brace": (0, 0), "Vent": (55, 40), "Crouch": (14, 18),
            "Air": (-10, 0), "DashCharge": (10, 16), "Ram": (-4, -2), "Brake": (20, 24), "Hover": (14, 16),
            "Stun": (50, 40), "Kneel": (58, 45), "Wreck": (16, 20)}


def draw_flames(glow, x, y, frame, down=True):
    """A small rocket flame under a foot (glow): white core, pink-ember tongue, 2 frames."""
    length = 4 if frame == 1 else 5
    for k in range(length):
        col = BL[6] if k == 0 else (EM[3] if k == 1 else (EM[2] if k < length - 1 else EM[1]))
        glow.put_glow(int(x), int(y + k), col)
        if k < length - 2:
            glow.put_glow(int(x) - 1, int(y + k), EM[2] if k else BL[5])
            glow.put_glow(int(x) + 1, int(y + k), EM[2] if k else BL[5])


def render_frame(pose, name):
    far, mid, near, pts = render_body(pose)
    if pose.rockets:
        for fx in (pose.nf[0], pose.ff[0]):
            draw_flames(mid, fx - 0.5, -pose.nf[1] + 1 if fx == pose.nf[0] else -pose.ff[1] + 1, pose.rockets)
    if pose.jets:
        vx, vy = pts["vent"]
        length = 5 + pose.jets * 2
        for k in range(length):
            col = BL[6] if k == 0 else (SM[3] if k < 3 else (SM[2] if k < length - 2 else SM[1]))
            mid.put_glow(int(round(vx)) + k, int(round(vy)) + k // 3, col)
            if 0 < k < length - 2:
                mid.put_glow(int(round(vx)) + k, int(round(vy)) + k // 3 + 1, SM[1] if k > 3 else SM[2])
    if pose.lying:                                           # the wreck: guns lie on the ground, baked in
        fa, na = REST_AIM[name]
        fg, _, _ = render_gun_far(fa, 0)
        ng, _, _ = render_gun_near(na, 0)
        for cv, piv in ((fg, pts["far_pivot"]), (ng, pts["near_pivot"])):
            dx, dy = int(round(piv[0])), int(round(piv[1]))
            for (x, y), col in cv.px.items():
                if y + dy <= 0:
                    mid.put(x + dx, y + dy, col)
    return far, mid, near, pts


def strips_of(pixels, count):
    """Vertical silhouette strips: the frame's x range cut in `count` equal strips, each the box of its pixels."""
    if not pixels:
        return [(0, 0, 0, 0)] * count
    xs = [p[0] for p in pixels]
    x0, x1 = min(xs), max(xs) + 1
    out = []
    for k in range(count):
        a = x0 + (x1 - x0) * k // count
        b = x0 + (x1 - x0) * (k + 1) // count
        col = [p for p in pixels if a <= p[0] < b]
        if not col:
            out.append((0, 0, 0, 0))
            continue
        out.append((min(p[0] for p in col), min(p[1] for p in col), max(p[0] for p in col) + 1, max(p[1] for p in col) + 1))
    return out


def gun_strips(pixels, angle, count=3):
    """Boxes along a gun's axis: its pixels split by their place along the barrel into `count` runs."""
    if not pixels:
        return [(0, 0, 0, 0)] * count
    t = math.radians(-angle)
    ux_, uy_ = -math.cos(t), math.sin(t)           # forward along the barrel (rig space, facing left)
    ux_, uy_ = -math.cos(math.radians(angle)), math.sin(math.radians(angle))
    proj = [((p[0] + 0.5) * ux_ + (p[1] + 0.5) * uy_, p) for p in pixels]
    lo, hi = min(v for v, _ in proj), max(v for v, _ in proj) + 1e-6
    out = []
    for k in range(count):
        a = lo + (hi - lo) * k / count
        b = lo + (hi - lo) * (k + 1) / count
        col = [p for v, p in proj if a <= v < b]
        if not col:
            out.append((0, 0, 0, 0))
            continue
        out.append((min(p[0] for p in col), min(p[1] for p in col), max(p[0] for p in col) + 1, max(p[1] for p in col) + 1))
    return out


BODY_STRIPS = 5
GUN_STRIPS = 3


def bbox_of(canvases):
    xs, ys = [], []
    for cv in canvases:
        for (x, y) in cv.px:
            xs.append(x)
            ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def build_body():
    seqs = frame_list()
    frames, names, starts = [], [], {}
    for name, poses in seqs:
        starts[name] = (len(frames), len(poses))
        for p in poses:
            frames.append((name, p, render_frame(p, name)))
    allc = [c for _, _, (f, m, n, _) in frames for c in (f, m, n)]
    x0, y0, x1, y1 = bbox_of(allc)
    print("body bbox", x0, y0, x1, y1)
    ox, oy = -x0 + 1, -y0 + 1
    cw, ch = x1 - x0 + 3, y1 - y0 + 3
    far_cells, mid_cells, near_cells, glow_cells = [], [], [], []
    info = []
    for name, pose, (f, m, n, pts) in frames:
        far_cells.append(to_cell(f, cw, ch, ox, oy))
        mid_cells.append(to_cell(m, cw, ch, ox, oy))
        near_cells.append(to_cell(n, cw, ch, ox, oy))
        g = Canvas()
        for cv in (f, m):
            for q, col in cv.glow.items():
                g.px[q] = col
        glow_cells.append(to_cell(g, cw, ch, ox, oy))
        pix = set(f.px) | set(m.px) | set(n.px)
        info.append((name, pose, pts, strips_of(pix, BODY_STRIPS)))
    return dict(far=pack(far_cells, COLS), mid=pack(mid_cells, COLS), near=pack(near_cells, COLS),
                glow=pack(glow_cells, COLS), cw=cw, ch=ch, ox=ox, oy=oy, info=info, starts=starts, frames=frames)


def build_gun(kind):
    fn = render_gun_far if kind == "far" else render_gun_near
    angles = GUN_ANGLES if kind == "far" else [a for a in GUN_ANGLES if NEAR_MIN <= a <= NEAR_MAX]
    renders = [(a, sp, fn(a, sp)) for a in angles for sp in range(SPINS)]
    allc = [r[0] for _, _, r in renders] + [r[1] for _, _, r in renders]
    x0, y0, x1, y1 = bbox_of(allc)
    ox, oy = -x0 + 1, -y0 + 1
    cw, ch = x1 - x0 + 3, y1 - y0 + 3
    cols = 8
    body_cells, glow_cells, heat_cells, muzzles, strips = [], [], [], [], []
    for a, sp, (cv, heat, mz) in renders:
        body_cells.append(to_cell(cv, cw, ch, ox, oy))
        glow_cells.append(to_cell(cv, cw, ch, ox, oy, glow_only=True))
        heat_only = Canvas()
        for q, col in heat.px.items():
            if q not in cv.glow:
                heat_only.px[q] = col
        heat_cells.append(to_cell(heat_only, cw, ch, ox, oy))
        if sp == 0:
            muzzles.append(mz)
            strips.append(gun_strips(set(cv.px), a, GUN_STRIPS))
    return dict(body=pack(body_cells, cols), glow=pack(glow_cells, cols), heat=pack(heat_cells, cols), cw=cw, ch=ch,
                ox=ox, oy=oy, cols=cols, angles=angles, muzzles=muzzles, strips=strips)


def build_nuke():
    cells = []
    for lean in NUKE_ANGLES:
        cells.append(to_cell(render_nuke(lean), NK_W, NK_H, NK_OX, NK_OY))
    return pack(cells, len(cells))


def cs_array(name, values, per_line=24, kind="short"):
    lines = []
    for k in range(0, len(values), per_line):
        lines.append("\t\t\t" + ", ".join(str(int(v)) for v in values[k:k + per_line]) + ",")
    return "\t\tpublic static readonly %s[] %s = {\n%s\n\t\t};\n" % (kind, name, "\n".join(lines))


def g2(v):
    """Art px (rig) -> game px, whole."""
    return int(round(v * 2))


def write_rigdata(body, far, near):
    info, starts = body["info"], body["starts"]
    n = len(info)
    out = []
    out.append("// <auto-generated> by art/bosses/mechactus/make_mechactus_art.py - do not edit by hand. </auto-generated>\n")
    out.append("namespace Cogpunk.Content.Bosses.Mechactus\n{\n")
    out.append("\t/// <summary>Mechactus v2's rig (game px, facing left, y down, origin on the ground under the hips): the body grid\n"
               "\t/// sheets (_Far, base, _Near, _Glow), the two Cak-ti minigun overlays (an aim every GunStep degrees, two spin\n"
               "\t/// phases) and the back nuke. Per-frame points ride the body's pose so the overlays follow it.</summary>\n")
    out.append("\tpublic static class MechactusRigData\n\t{\n")
    out.append("\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d;\n"
               % (body["cw"] * 2, body["ch"] * 2, body["ox"] * 2, body["oy"] * 2, n, COLS))
    for name, (st, cnt) in starts.items():
        out.append("\t\tpublic const int %s = %d, %sFrames = %d;\n" % (name, st, name, cnt))
    out.append("\t\tpublic const int Spins = %d, GunStep = %d, GunMin = %d, GunMax = %d, NearMin = %d, NearMax = %d;\n"
               % (SPINS, GUN_STEP, GUN_MIN, GUN_MAX, NEAR_MIN, NEAR_MAX))
    for key, g in (("Far", far), ("Near", near)):
        out.append("\t\tpublic const int %sGunCellW = %d, %sGunCellH = %d, %sGunOriginX = %d, %sGunOriginY = %d, %sGunColumns = %d, %sGunAngles = %d;\n"
                   % (key, g["cw"] * 2, key, g["ch"] * 2, key, g["ox"] * 2, key, g["oy"] * 2, key, g["cols"], key, len(g["angles"])))
    out.append("\t\tpublic const int NukeCellW = %d, NukeCellH = %d, NukeOriginX = %d, NukeOriginY = %d, NukeAngles = %d;\n"
               % (NK_W * 2, NK_H * 2, NK_OX * 2, NK_OY * 2, len(NUKE_ANGLES)))
    out.append("\t\tpublic const int BodyStrips = %d, GunStrips = %d;\n" % (BODY_STRIPS, GUN_STRIPS))
    out.append("\t\t/// <summary>The rack's tilt (degrees clockwise from straight up, facing left) and the nuke's three leans.</summary>\n")
    out.append("\t\tpublic const float RackAngle = %.1ff;\n" % RACK_ANGLE)
    out.append("\t\tpublic static readonly float[] NukeLeanDeg = { %s };\n" % ", ".join("%.1ff" % v for v in NUKE_ANGLES))
    xs = [p[0] for _, _, pts, s in info for p in [(a, b) for (a, b, c, d) in s if c > a]] + \
         [p[2] for _, _, pts, s in info for p in [(a, b, c, d) for (a, b, c, d) in s if c > a]]
    idle0 = info[starts["Idle"][0]][3]
    bl = min(a for (a, b, c, d) in idle0 if c > a)
    br = max(c for (a, b, c, d) in idle0 if c > a)
    bt = min(b for (a, b, c, d) in idle0 if c > a)
    out.append("\t\t/// <summary>The idle silhouette's box (game px from the origin): the NPC rectangle.</summary>\n")
    out.append("\t\tpublic const int BodyLeft = %d, BodyRight = %d, BodyTop = %d, BodyBottom = 0;\n" % (g2(bl), g2(br), g2(bt)))
    out.append("\t\t/// <summary>Body pixels the walk carries forward per walk frame (game px; root motion on frame changes).</summary>\n")
    out.append(cs_array("WalkAdvance", [g2(v) for v in WALK_ADVANCE], kind="sbyte"))
    out.append("\t\t/// <summary>Ticks each walk frame is held (the swing quick, the stomp held); their sum is one cycle.</summary>\n")
    out.append(cs_array("WalkTicks", list(WALK_TICKS), kind="byte"))
    out.append("\t\tpublic const int WalkCycleTicks = %d;\n" % sum(WALK_TICKS))
    fa = [REST_AIM[name][0] for name, _, _, _ in info]
    na = [REST_AIM[name][1] for name, _, _, _ in info]
    out.append("\t\t/// <summary>Each frame's resting aims (pitch-down degrees) for the far and near guns.</summary>\n")
    out.append(cs_array("RestAimFar", fa, kind="sbyte"))
    out.append(cs_array("RestAimNear", na, kind="sbyte"))
    for key in ("near_pivot", "far_pivot", "mouth", "vent", "eye"):
        cname = {"near_pivot": "NearPivot", "far_pivot": "FarPivot", "mouth": "Nuke", "vent": "Vent", "eye": "Eye"}[key]
        out.append(cs_array(cname + "X", [g2(pts[key][0]) for _, _, pts, _ in info]))
        out.append(cs_array(cname + "Y", [g2(pts[key][1]) for _, _, pts, _ in info]))
    lean = [nuke_lean_index(pose) for _, pose, _, _ in info]
    out.append("\t\t/// <summary>Which pre-rendered nuke lean (0 back, 1 upright, 2 forward) each frame carries.</summary>\n")
    out.append(cs_array("NukeLean", lean, kind="byte"))
    baked = [1 if pose.lying else 0 for _, pose, _, _ in info]
    out.append("\t\t/// <summary>1 where the guns are part of the body frame (the wreck): no overlays then.</summary>\n")
    out.append(cs_array("GunsBaked", baked, kind="byte"))
    hit = []
    for _, _, _, s in info:
        for (a, b, c, d) in s:
            hit += [g2(a), g2(b), g2(c), g2(d)]
    out.append("\t\t/// <summary>Contact boxes per frame (BodyStrips vertical strips of x0, y0, x1, y1), from the origin.</summary>\n")
    out.append(cs_array("BodyHit", hit))
    for key, g in (("Far", far), ("Near", near)):
        out.append("\t\t/// <summary>%s gun muzzle per aim (game px from its pivot, facing left).</summary>\n" % key)
        out.append(cs_array(key + "MuzzleX", [g2(m[0]) for m in g["muzzles"]]))
        out.append(cs_array(key + "MuzzleY", [g2(m[1]) for m in g["muzzles"]]))
        gh = []
        for s in g["strips"]:
            for (a, b, c, d) in s:
                gh += [g2(a), g2(b), g2(c), g2(d)]
        out.append("\t\t/// <summary>%s gun boxes per aim (GunStrips boxes along the barrel, from its pivot).</summary>\n" % key)
        out.append(cs_array(key + "GunHit", gh))
    out.append("\t}\n}\n")
    text = "".join(out)
    with open(os.path.join(ROOT, RIGDATA), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", RIGDATA)


# ==================================================================================================================
# Effects, gores, icon, projectiles
# ==================================================================================================================
def cloud_mask(r, k, seed=7):
    """A puff's shape: three lobes that open up as it grows (k = 0..1)."""
    lobes = [(-0.45 * r, 0.15 * r, 0.62 * r), (0.2 * r, -0.3 * r, 0.7 * r), (0.5 * r, 0.3 * r, 0.55 * r)]
    return Union(*[Ellipse(cx * (1 + 0.3 * k), cy * (1 + 0.3 * k), rr, rr * 0.9) for cx, cy, rr in lobes])


def render_smoke():
    """The reference's exhaust puff, 6 frames: a lit beige cloud that swells (0-3), then only its rim, broken into
    dashes, is left (4-5): it dissolves by its outline, never by semi-transparent pixels."""
    cells = []
    W = 16
    for f in range(6):
        cv = Canvas()
        r = 3.2 + f * 0.9
        shape = cloud_mask(r, f / 5.0)
        xf = Xf.pose(0.0, (0.0, 0.0), (W / 2.0, W / 2.0))
        if f < 4:
            cv.part(xf, shape, "ivory", dome(-r * 0.3, -r * 0.4, r * 1.4, lo=2, hi=5, gain=1.3, fixed=True), outline=True,
                    seed=11 + f)
        else:
            full = cv.raster(xf, shape)
            edge = {p for p in full if any((p[0] + dx, p[1] + dy) not in full for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
            for (x, y) in sorted(edge):
                if f == 5 and (x * 3 + y * 5) % 4 < 2:
                    continue
                if f == 4 and (x + y * 2) % 5 == 0:
                    continue
                cv.put(x, y, IV[3] if y < W / 2 else IV[2])
        img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        for (x, y), col in cv.px.items():
            if 0 <= x < W and 0 <= y < W:
                img.putpixel((x, y), tuple(col) + (255,))
        cells.append(img)
    return pack(cells, 1)


def render_flash():
    """The muzzle flash, 3 frames: an eight-point star (warm white core, pink rays) shrinking to a glint."""
    cells = []
    W = 15
    c = W // 2
    for f in range(3):
        img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        long_, short_ = (7, 4) if f == 0 else ((5, 3) if f == 1 else (3, 1))
        for k in range(1, long_ + 1):
            col = BL[6] if k <= 1 else (BL[5] if k <= long_ // 2 + 1 else BL[4])
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                img.putpixel((c + dx * k, c + dy * k), col + (255,))
        for k in range(1, short_ + 1):
            col = BL[5] if k == 1 else BL[3]
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                img.putpixel((c + dx * k, c + dy * k), col + (255,))
        core = 1 if f < 2 else 0
        for dx in range(-core, core + 1):
            for dy in range(-core, core + 1):
                img.putpixel((c + dx, c + dy), BL[6] + (255,))
        img.putpixel((c, c), (255, 255, 255, 255))
        cells.append(img)
    return pack(cells, 1)


def render_blast():
    """The death blast (the nuke on the back going off), 6 frames: a white flash disc, then the reference's white rings
    widening and thinning over fire, broken into dashes at the end."""
    cells = []
    W = 48
    c = W / 2.0
    for f in range(6):
        img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        px = img.load()
        r_out = [9, 14, 18, 21, 23, 24][f]
        width = [9, 4, 3, 2, 1, 1][f]
        for y in range(W):
            for x in range(W):
                d = math.hypot(x + 0.5 - c, y + 0.5 - c)
                if d <= r_out and d > r_out - width:
                    if f >= 4 and (int(math.degrees(math.atan2(y - c, x - c)) + 360) // 12) % 2 == f % 2:
                        continue
                    px[x, y] = (255, 255, 255, 255) if f < 3 else (SM[2] + (255,))
                elif d <= r_out - width and f in (1, 2):
                    n = _hash(x // 2, y // 2, 17 + f)
                    if n < (0.55 if f == 1 else 0.3):
                        px[x, y] = (EM[3] if n < 0.2 else (EM[2] if n < 0.4 else BL[3])) + (255,)
        if f == 0:
            for y in range(W):
                for x in range(W):
                    if math.hypot(x + 0.5 - c, y + 0.5 - c) <= 4:
                        px[x, y] = BL[6] + (255,)
        cells.append(img)
    return pack(cells, 1)


def render_shield():
    """The overdrive shield: a ring of hexagons in the bloom pink, drawn additively and pulsed in code."""
    W = 64
    c = W / 2.0
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    px = img.load()
    R_ = 30.5
    hexr = 5.0
    for y in range(W):
        for x in range(W):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            d = math.hypot(dx, dy)
            if d > R_:
                continue
            if d > R_ - 1.6:
                px[x, y] = (BL[5] if dy < 0 else BL[4]) + (255,)
                continue
            # hex lattice (pointy axial coords)
            q = (math.sqrt(3) / 3 * dx - dy / 3) / hexr
            r = (2.0 / 3 * dy) / hexr
            xq, zq = q, r
            yq = -xq - zq
            rx, ry, rz = round(xq), round(yq), round(zq)
            ddx, ddy, ddz = abs(rx - xq), abs(ry - yq), abs(rz - zq)
            edge = max(ddx, ddy, ddz)
            if edge > 0.42 and (x + y) % 2 == 0:
                px[x, y] = (BL[3] if d < R_ * 0.7 else BL[4]) + (255,)
    return img


def small(cv, pad=1):
    xs = [p[0] for p in cv.px]
    ys = [p[1] for p in cv.px]
    x0, y0 = min(xs) - pad, min(ys) - pad
    w, h = max(xs) - x0 + 1 + pad, max(ys) - y0 + 1 + pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), col in cv.px.items():
        img.putpixel((x - x0, y - y0), tuple(col) + (255,))
    return img


def render_gores():
    out = {}
    # the helmet with its visor
    cv = Canvas()
    draw_head(cv, Pose(up=(0, 0)), 81)
    finish(cv)
    out["Mechactus_GoreHead"] = small(cv)
    # a cactus barrel length with a brass band
    cv = Canvas()
    xf = gun_xf(0)
    draw_barrels(cv, xf, -12.0, 0.0, -1.6, 4.4, 0, 0, 77, rings=(-6.0,))
    finish(cv)
    out["Mechactus_GoreMinigun"] = small(cv)
    # the nuke's warhead and hazard band
    cv = Canvas()
    xf = Xf.pose(20.0, (0.0, 0.0), (0.0, 0.0))
    band = box(-4.6, -14.0, 4.6, -11.6)
    bi = cv.part(xf, band, "gilt", cyl((-4.6, 0.0), (4.6, 0.0), 4.6, lo=3, hi=7, fixed=True), seed=5)
    for (x, y) in bi:
        lx, ly = xf.inv((x + 0.5, y + 0.5))
        if int(math.floor(lx - ly + 40)) % 3 == 0:
            put(cv, x, y, ST[1])
    tip = Poly([(-4.2, -14.0), (4.2, -14.0), (3.6, -18.0), (1.4, -21.2), (-1.4, -21.2), (-3.6, -18.0)])
    cv.part(xf, tip, "steel", face((-0.55, -0.45, 0.7), lo=3, hi=8, gain=1.3, ramp_len=9, fixed=True), seed=6)
    finish(cv)
    out["Mechactus_GorePod"] = small(cv)
    # a foot and its ribbed shin
    cv = Canvas()
    draw_leg(cv, (0.0, -14.0), -2.0, 0, 0, 0, 91, near=True)
    finish(cv)
    out["Mechactus_GoreLeg"] = small(cv)
    return out


def render_head_icon():
    """The boss-bar head: the helmet and its pink slit eye, centred, over the top of the pauldron."""
    cv = Canvas()
    pose = Pose()
    xf = upper_xf(pose).then(Xf.pose(0.0, (0.0, 0.0), (-9.0, -6.0)))
    paul = Union(Ellipse(0.6, -2.2, 8.0, 4.6), box(-7.2, -2.2, 8.4, 0.8))
    cv.part(xf, paul, "steel", dome(-3.0, -4.6, 9.0, lo=3, hi=8, gain=1.35, bias=0.1, fixed=True), seed=12, shadow=(1, 1))
    draw_head(cv, pose, 81)
    finish(cv)
    hx, hy = upper_xf(pose).fwd((-2.5 + 0.4, -12.5 - 1.0))      # the helmet's middle
    out = Image.new("RGBA", (16, 15), (0, 0, 0, 0))
    ox, oy = 8 - int(round(hx)), 7 - int(round(hy))
    for (x, y), col in cv.px.items():
        ix, iy = x + ox, y + oy
        if 0 <= ix < 16 and 0 <= iy < 15:
            out.putpixel((ix, iy), tuple(col) + (255,))
    return out


def render_missile():
    """The flying cactus nuke (nose up, the projectile turns it along its arc): two frames, its exhaust flame long
    and short."""
    cells = []
    W, H = 20, 36
    for f in range(2):
        cv = Canvas()
        global RACK_ANGLE
        keep = RACK_ANGLE
        RACK_ANGLE = 0.0
        nk = render_nuke(0)
        RACK_ANGLE = keep
        for (x, y), col in nk.px.items():
            cv.px[(x, y)] = col
        length = 5 if f == 0 else 7
        for k in range(length):
            col = BL[6] if k == 0 else (EM[3] if k < 2 else (EM[2] if k < length - 2 else EM[1]))
            for dx in ((-1, 0, 1) if k < length - 2 else (0,)):
                if k == 0 or dx == 0 or k < 3:
                    cv.px[(dx, 4 + k)] = col if dx == 0 else (EM[3] if k < 2 else EM[2])
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for (x, y), col in cv.px.items():
            ix, iy = x + W // 2, y + 24
            if 0 <= ix < W and 0 <= iy < H:
                img.putpixel((ix, iy), tuple(col) + (255,))
        cells.append(img)
    return pack(cells, 1)


def render_spike():
    """The Cak-ti spike (pointing right): a green nub, an ivory shaft, a pale tip."""
    img = Image.new("RGBA", (12, 5), (0, 0, 0, 0))
    rows = {
        1: [(0, CA[1]), (1, CA[2]), (2, IV[2]), (3, IV[3]), (4, IV[3]), (5, IV[4]), (6, IV[4]), (7, IV[4]), (8, IV[5])],
        2: [(0, CA[0]), (1, CA[3]), (2, CA[2]), (3, IV[4]), (4, IV[5]), (5, IV[5]), (6, IV[5]), (7, IV[5]), (8, IV[5]),
            (9, IV[5]), (10, SM[3]), (11, IV[4])],
        3: [(0, CA[1]), (1, CA[1]), (2, IV[2]), (3, IV[2]), (4, IV[3]), (5, IV[3]), (6, IV[3]), (7, IV[4]), (8, IV[3])],
    }
    for y, row in rows.items():
        for x, col in row:
            img.putpixel((x, y), col + (255,))
    img.putpixel((1, 0), CA[1] + (255,))
    img.putpixel((1, 4), CA[0] + (255,))
    return img


def render_rail_spike():
    """The pressurized spike (pointing right): a long white-hot needle in a pink sheath."""
    img = Image.new("RGBA", (22, 7), (0, 0, 0, 0))
    for x in range(22):
        t = x / 21.0
        if t < 0.15:
            cols = (BL[1], BL[3], BL[1])
        elif t < 0.85:
            cols = (BL[3], BL[6] if x % 3 else (255, 255, 255), BL[3])
        else:
            cols = (None, (255, 255, 255), None)
        for dy, col in zip((-1, 0, 1), cols):
            if col is not None:
                img.putpixel((x, 3 + dy), col + (255,))
        if 0.2 < t < 0.7:
            img.putpixel((x, 1), BL[4] + (255,)) if x % 2 == 0 else None
            img.putpixel((x, 5), BL[2] + (255,)) if x % 2 == 1 else None
    return img


def render_rolling_cactus():
    """The rolling barrel cactus: a ribbed green ball with spines and a pink bloom, 4 frames 45 degrees apart (the
    ribs and the bloom turn with it; never turned at runtime)."""
    cells = []
    W = 16
    for f in range(4):
        cv = Canvas()
        ang = f * 45.0
        xf = Xf.pose(ang, (0.0, 0.0), (W / 2.0, W / 2.0))
        ball = Ellipse(0.0, 0.0, 6.6, 6.6)
        inner = cv.part(Xf.pose(0.0, (0.0, 0.0), (W / 2.0, W / 2.0)), ball, "cactus",
                        dome(-2.4, -2.4, 7.4, lo=1, hi=4, gain=1.3, fixed=True), seed=21)
        for k in range(-2, 3):                                    # ribs, turned with the roll
            for t_ in range(-6, 7):
                x, y = xf.fwd((k * 2.4 + 0.3 * t_ * 0.0, t_ + 0.5))
                q = P(x, y)
                if q in inner:
                    cv.darken(q[0], q[1], 1)
        for a in range(0, 360, 45):                               # spines round the rim
            x, y = xf.fwd((7.4 * math.cos(math.radians(a)), 7.4 * math.sin(math.radians(a))))
            put(cv, x, y, IV[5] if a in (0, 90, 135, 180, 225) else IV[4])
        bx, by = xf.fwd((0.0, -4.6))
        draw_flower(cv, Xf(), bx - 0.5, by - 0.5, 0, pink=True)
        finish(cv)
        img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        for (x, y), col in cv.px.items():
            if 0 <= x < W and 0 <= y < W:
                img.putpixel((x, y), tuple(col) + (255,))
        cells.append(img)
    return pack(cells, 1)


def export_misc():
    export(render_smoke(), OUT_BOSS + "Mechactus_Smoke.png")
    export(render_flash(), OUT_BOSS + "Mechactus_Flash.png")
    export(render_blast(), OUT_BOSS + "Mechactus_Blast.png")
    export(render_shield(), OUT_BOSS + "Mechactus_Shield.png")
    export(render_head_icon(), OUT_BOSS + "Mechactus_Head_Boss.png")
    for name, img in render_gores().items():
        export(img, OUT_GORE + name + ".png")
    export(render_missile(), OUT_PROJ + "MechactusMissile.png")
    export(render_spike(), OUT_PROJ + "MechactusSpike.png")
    export(render_rail_spike(), OUT_PROJ + "MechactusPressurizedSpike.png")
    export(render_rolling_cactus(), OUT_PROJ + "MechactusRollingCactus.png")


# ==================================================================================================================
# The artifact: the Mechactus Core's form (a half-size Mechactus), its icon, buffs and nuke
# ==================================================================================================================
FORM_RIGDATA = OUT_BOSS + "Form/MechactusFormRigData.cs"
FORM_AIMS = list(range(-90, 61, 10))           # the form's aims, pitch-down degrees (16)
FORM_POSES = [("Idle", 0), ("Idle", 2), ("Walk", 1), ("Walk", 4), ("Walk", 8), ("Walk", 11), ("Walk", 14), ("Walk", 18),
              ("Air", 0), ("Air", 1)]
FW, FH, FOX, FOY = 100, 80, 58, 66              # the full-size scratch canvas (origin at FOX, FOY)


def lum_of(c):
    def lin(u):
        u /= 255.0
        return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4
    y = 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])
    return 116 * (y ** (1 / 3)) - 16 if y > 0.008856 else 903.3 * y


def half(img, glow_keep=()):
    """Half resolution by part (the skill's codixel method): each 2x2 block takes its most common opaque colour, weighted
    so a one-pixel outline or seam doesn't win the block (ramp shades 0-1 count 0.6) and lights do (bloom 1.6); ties go to
    the lighter colour (the plates' dither and brushing made ties everywhere, and a darker tie-break turned the white armour
    black). A block with fewer than two opaque pixels is empty. Colours never mix, so the palette holds."""
    w, h = img.size
    out = Image.new("RGBA", ((w + 1) // 2, (h + 1) // 2), (0, 0, 0, 0))
    src = img.load()
    dst = out.load()
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            cnt = {}
            opaque = 0
            for dy in (0, 1):
                for dx in (0, 1):
                    if x + dx < w and y + dy < h:
                        p = src[x + dx, y + dy]
                        if p[3] >= 128:
                            c = p[:3]
                            opaque += 1
                            wgt = 1.0
                            if c in glow_keep or (c in COLOR_INDEX and COLOR_INDEX[c][0] == "bloom"):
                                wgt = 1.6
                            elif c in COLOR_INDEX and COLOR_INDEX[c][1] <= 1:
                                wgt = 0.6
                            cnt[c] = cnt.get(c, 0.0) + wgt
            if opaque < 2:
                continue
            best = sorted(cnt.items(), key=lambda kv: (-kv[1], -lum_of(kv[0])))[0][0]
            dst[x // 2, y // 2] = best + (255,)
    return out


def reoutline(img):
    """The half-size silhouette's rim back to each ramp's dark outline (glows, spines and petals kept), then the
    lit side's selective outline."""
    cv = Canvas()
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if px[x, y][3] >= 128:
                cv.px[(x, y)] = px[x, y][:3]
    keep = {"bloom", "ivory", "gilt", "ember", "steam"}
    changes = {}
    for (x, y), col in cv.px.items():
        if any((x + dx, y + dy) not in cv.px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            if col in COLOR_INDEX:
                ramp, k = COLOR_INDEX[col]
                if ramp not in keep and k > 1:
                    changes[(x, y)] = RAMP[ramp][0]
    cv.px.update(changes)
    soften_orphans(cv, 14.0)
    selout(cv)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), col in cv.px.items():
        out.putpixel((x, y), tuple(col) + (255,))
    return out


def stamp_into(img, cv, dx, dy, glow_only=False):
    src = cv.glow if glow_only else cv.px
    W, H = img.size
    for (x, y), col in src.items():
        ix, iy = x + int(round(dx)) + FOX, y + int(round(dy)) + FOY
        if 0 <= ix < W and 0 <= iy < H:
            img.putpixel((ix, iy), tuple(col) + (255,))


def build_form(body):
    """The form's body frames (no guns) and its two-gun overlay per aim, half size, plus the rig points."""
    frames = body["frames"]
    starts = body["starts"]
    bodies, glows, pivots = [], [], []
    for name, k in FORM_POSES:
        fr = frames[starts[name][0] + k]
        _, pose, (f, m, n, pts) = fr
        img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        gl = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        stamp_into(img, f, 0, 0)
        stamp_into(img, render_nuke(NUKE_ANGLES[nuke_lean_index(pose)]), *pts["mouth"])
        stamp_into(img, m, 0, 0)
        stamp_into(img, n, 0, 0)
        stamp_into(gl, m, 0, 0, glow_only=True)
        bodies.append(reoutline(half(img)))
        glows.append(half(gl, glow_keep=tuple(BL)))
        pivots.append((pts["far_pivot"], pts["near_pivot"]))
    base_far, base_near = pivots[0]
    guns, gun_glows, muzzles = [], [], []
    for aim in FORM_AIMS:
        for sp in range(SPINS):
            img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
            gl = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
            fg, fgh, fmz = render_gun_far(aim, sp)
            na = max(NEAR_MIN, min(NEAR_MAX, aim))
            ng, ngh, nmz = render_gun_near(na, sp)
            stamp_into(img, fg, *base_far)
            stamp_into(img, ng, *base_near)
            stamp_into(gl, ng, *base_near, glow_only=True)
            guns.append(reoutline(half(img)))
            gun_glows.append(half(gl, glow_keep=tuple(BL)))
            if sp == 0:
                muzzles.append(((base_far[0] + fmz[0]) / 2.0, (base_far[1] + fmz[1]) / 2.0,
                                (base_near[0] + nmz[0]) / 2.0, (base_near[1] + nmz[1]) / 2.0))
    # crop every frame to the union box of its sheet (same origin for all)
    def crop_all(imgs):
        boxes = [im.getbbox() for im in imgs if im.getbbox()]
        x0 = min(b[0] for b in boxes)
        y0 = min(b[1] for b in boxes)
        x1 = max(b[2] for b in boxes)
        y1 = max(b[3] for b in boxes)
        return [im.crop((x0, y0, x1, y1)) for im in imgs], (FOX // 2 - x0, FOY // 2 - y0), (x1 - x0, y1 - y0)
    bodies_c, borig, bsize = crop_all(bodies + glows)
    gun_c, gorig, gsize = crop_all(guns + gun_glows)
    nb = len(bodies)
    ng_ = len(guns)
    gun_dy = [int(round((pv[0][1] - base_far[1]) / 2.0)) for pv in pivots]
    return dict(body=pack(bodies_c[:nb], 5), glow=pack(bodies_c[nb:], 5), guns=pack(gun_c[:ng_], 8),
                gun_glow=pack(gun_c[ng_:], 8), borig=borig, bsize=bsize, gorig=gorig, gsize=gsize, muzzles=muzzles,
                gun_dy=gun_dy)


def write_form_rigdata(form):
    out = []
    out.append("// <auto-generated> by art/bosses/mechactus/make_mechactus_art.py - do not edit by hand. </auto-generated>\n")
    out.append("namespace Cogpunk.Content.Bosses.Mechactus.Form\n{\n")
    out.append("\t/// <summary>The Mechactus Core's form: a half-size Mechactus (game px, facing left, origin on the ground under\n"
               "\t/// the hips). Body frames (no guns) and a two-gun overlay per aim, drawn at the same origin.</summary>\n")
    out.append("\tpublic static class MechactusFormRigData\n\t{\n")
    bw, bh = form["bsize"]
    gw, gh = form["gsize"]
    out.append("\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = 5;\n"
               % (bw * 2, bh * 2, form["borig"][0] * 2, form["borig"][1] * 2, len(FORM_POSES)))
    out.append("\t\tpublic const int Idle = 0, IdleFrames = 2, Walk = 2, WalkFrames = 6, Jump = 8, Fall = 9;\n")
    out.append("\t\tpublic const int GunCellW = %d, GunCellH = %d, GunOriginX = %d, GunOriginY = %d, GunColumns = 8;\n"
               % (gw * 2, gh * 2, form["gorig"][0] * 2, form["gorig"][1] * 2))
    out.append("\t\tpublic const int AimMin = %d, AimMax = %d, AimStep = %d, Aims = %d, Spins = %d;\n"
               % (FORM_AIMS[0], FORM_AIMS[-1], FORM_AIMS[1] - FORM_AIMS[0], len(FORM_AIMS), SPINS))
    out.append("\t\t/// <summary>Each body frame's gun overlay offset (game px, down): the guns ride the body's bob.</summary>\n")
    out.append(cs_array("GunDY", [v * 2 for v in form["gun_dy"]], kind="sbyte"))
    for k, name in ((0, "FarMuzzleX"), (1, "FarMuzzleY"), (2, "NearMuzzleX"), (3, "NearMuzzleY")):
        out.append(cs_array(name, [int(round(m[k] * 2)) for m in form["muzzles"]]))
    out.append("\t}\n}\n")
    os.makedirs(os.path.join(ROOT, os.path.dirname(FORM_RIGDATA)), exist_ok=True)
    with open(os.path.join(ROOT, FORM_RIGDATA), "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(out))
    print("wrote", FORM_RIGDATA)


def render_core_icon():
    """The Mechactus Core (inventory): the mech's heart, a white armoured casing round a pink cactus-flower core, a
    ribbed cactus collar with spines, a blossom on top."""
    cv = Canvas()
    xf = Xf.pose(0.0, (0.0, 0.0), (8.0, 9.0))
    collar = Union(Ellipse(0.0, 2.6, 6.4, 3.2), box(-6.4, 1.0, 6.4, 2.6))
    ci = cv.part(xf, collar, "cactus", dome(-2.0, 1.0, 7.0, lo=1, hi=4, fixed=True), seed=3)
    for lx in (-3.5, -1.0, 1.5, 4.0):
        for ly in (2.0, 3.0, 4.0):
            x, y = xf.fwd((lx, ly + 0.5))
            if P(x, y) in ci:
                cv.darken(int(math.floor(x)), int(math.floor(y)), 1)
    case = Ellipse(0.0, -1.6, 5.4, 5.0)
    cv.part(xf, case, "steel", dome(-2.0, -3.6, 6.4, lo=3, hi=8, gain=1.35, bias=0.1, fixed=True), seed=5, shadow=(1, 1))
    core = Ellipse(0.0, -1.2, 2.6, 2.6)
    cv.part(xf, core, "bloom", dome(-0.8, -2.2, 3.0, lo=2, hi=5, fixed=True), seed=6)
    x, y = xf.fwd((-0.8, -2.4))
    cv.put_glow(int(x), int(y), BL[6])
    for (lx, ly, col) in ((-6.8, 2.0, IV[5]), (6.6, 2.4, IV[4]), (-5.2, 4.8, IV[4]), (5.0, 5.0, IV[3])):
        x, y = xf.fwd((lx, ly))
        put(cv, x, y, col)
    draw_flower(cv, xf, -0.5, -8.0, 0, pink=True)
    finish(cv)
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for (x, y), col in cv.px.items():
        if 0 <= x < 16 and 0 <= y < 16:
            img.putpixel((x, y), tuple(col) + (255,))
    return img


def render_buff_icons():
    """Two 16x16 icons (32x32 in game): the form (the helmet and its pink eye) and the recharge (a dimmed core)."""
    out = {}
    cv = Canvas()
    pose = Pose()
    draw_head(cv, pose, 81)
    finish(cv)
    head = small(cv)
    form = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    form.alpha_composite(head, ((16 - head.width) // 2, (16 - head.height) // 2))
    out["MechactusFormBuff"] = form
    core = render_core_icon()
    dim = Image.new("RGBA", core.size, (0, 0, 0, 0))
    for y in range(core.height):
        for x in range(core.width):
            p = core.getpixel((x, y))
            if p[3] < 128:
                continue
            c = p[:3]
            if c in COLOR_INDEX:
                ramp, k = COLOR_INDEX[c]
                c = RAMP[ramp][max(0, k - 2)] if ramp != "bloom" else RAMP["steel"][max(1, min(4, k))]
            dim.putpixel((x, y), c + (255,))
    out["MechactusCooldownBuff"] = dim
    return out


def render_core_nuke():
    """The form's nuke in flight (nose up): the cactus nuke at half size, two flame frames."""
    full = Image.open(os.path.join(ROOT, OUT_PROJ + "MechactusMissile.png")).convert("RGBA")
    full = full.resize((full.width // 2, full.height // 2), Image.NEAREST)        # back to 1x
    fh = full.height // 2 - 1
    cells = []
    for f in range(2):
        cell = full.crop((0, f * (fh + 1), full.width, f * (fh + 1) + fh))
        cells.append(reoutline(half(cell)))
    return pack(cells, 1)


def export_form(body):
    form = build_form(body)
    export(form["body"], OUT_BOSS + "Form/MechactusForm.png")
    export(form["glow"], OUT_BOSS + "Form/MechactusForm_Glow.png")
    export(form["guns"], OUT_BOSS + "Form/MechactusForm_Guns.png")
    export(form["gun_glow"], OUT_BOSS + "Form/MechactusForm_GunsGlow.png")
    write_form_rigdata(form)
    export(render_core_icon(), OUT_ITEM + "MechactusCore.png")
    for name, img in render_buff_icons().items():
        export(img, OUT_BOSS + "Form/" + name + ".png")
    export(render_core_nuke(), OUT_BOSS + "Form/MechactusCoreNuke.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", default=None)
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()
    body = build_body()
    far = build_gun("far")
    near = build_gun("near")
    nuke = build_nuke()
    if not args.no_export:
        export(body["far"], OUT_BOSS + "Mechactus_Far.png")
        export(body["mid"], OUT_BOSS + "Mechactus.png")
        export(body["near"], OUT_BOSS + "Mechactus_Near.png")
        export(body["glow"], OUT_BOSS + "Mechactus_Glow.png")
        export(far["body"], OUT_BOSS + "Mechactus_GunFar.png")
        export(far["glow"], OUT_BOSS + "Mechactus_GunFar_Glow.png")
        export(far["heat"], OUT_BOSS + "Mechactus_GunFar_Heat.png")
        export(near["body"], OUT_BOSS + "Mechactus_GunNear.png")
        export(near["glow"], OUT_BOSS + "Mechactus_GunNear_Glow.png")
        export(near["heat"], OUT_BOSS + "Mechactus_GunNear_Heat.png")
        export(nuke, OUT_BOSS + "Mechactus_Nuke.png")
        write_rigdata(body, far, near)
        export_misc()
        export_form(body)
    if args.preview:
        composite_preview(Pose(), path=os.path.join(args.preview, "mech_idle.png"))


if __name__ == "__main__":
    main()


def debug_layers(pose, path, scale=6):
    """Each layer alone (far, nuke, far gun, middle, near, near gun) and the composite, on the same grid."""
    far, mid, near, pts = render_body(pose)
    fg, _, _ = render_gun_far(0, 0)
    ng, _, _ = render_gun_near(0, 0)
    nk = render_nuke(0)
    W, H, ox, oy = 96, 72, 56, 62
    layers = [("far", far, (0, 0)), ("nuke", nk, pts["mouth"]), ("fargun", fg, pts["far_pivot"]), ("mid", mid, (0, 0)),
              ("near", near, (0, 0)), ("neargun", ng, pts["near_pivot"])]
    tiles = []
    for name, cv, off in layers + [("all", None, None)]:
        img = Image.new("RGBA", (W, H), (40, 40, 48, 255))
        todo = layers if cv is None else [(name, cv, off)]
        for _, c, o in todo:
            for (x, y), col in c.px.items():
                ix, iy = x + int(round(o[0])) + ox, y + int(round(o[1])) + oy
                if 0 <= ix < W and 0 <= iy < H:
                    img.putpixel((ix, iy), tuple(col) + (255,))
        for k, v in pts.items():
            ix, iy = int(round(v[0])) + ox, int(round(v[1])) + oy
            if 0 <= ix < W and 0 <= iy < H and cv is not None:
                img.putpixel((ix, iy), (0, 255, 255, 255))
        tiles.append(img.resize((W * scale, H * scale), Image.NEAREST))
    cols = 4
    out = Image.new("RGBA", (cols * W * scale, 2 * H * scale), (0, 0, 0, 255))
    for k, t in enumerate(tiles):
        out.alpha_composite(t, ((k % cols) * W * scale, (k // cols) * H * scale))
    out.save(path)
    print("wrote", path)


def compare_with_reference(pose, ref_png, path, scale=6, near_angle=0, far_angle=0):
    """Ours beside the reference frame (box-downscaled to our size), both on the same ground line (for proportions)."""
    ours = composite_preview(pose, near_angle=near_angle, far_angle=far_angle)
    ref = Image.open(ref_png).convert("RGBA")
    S = 0.1125
    ref = ref.crop((0, 120, 800, 660)).resize((int(800 * S), int(540 * S)), Image.BOX)   # ground at y 58
    W, H = 96, 64
    canvas = Image.new("RGBA", (W * 2, H), (60, 64, 72, 255))
    canvas.alpha_composite(ref.crop((0, 0, min(ref.width, W), min(ref.height, H))), (4, 0))
    o = ours.crop((0, 62 - 58, 96, 62 - 58 + H))
    canvas.alpha_composite(o, (W, 0))
    canvas.resize((W * 2 * scale, H * scale), Image.NEAREST).save(path)
    print("wrote", path)


def gun_sheet_preview(path, scale=6):
    """The two guns and the nuke alone, at a few aims, for looking at them up close."""
    tiles = []
    for ang in (-90, -45, 0, 30, 60):
        cv, _, mz = render_gun_far(ang, 0)
        tiles.append((cv, 47, 46, 58, 92, mz))
    for ang in (-30, 0, 45):
        cv, _, mz = render_gun_near(ang, (ang // 15) & 1)
        tiles.append((cv, 28, 28, 40, 56, mz))
    tiles.append((render_nuke(0), NK_OX, NK_OY, NK_W, NK_H, None))
    W = sum(t[3] for t in tiles) + 4 * len(tiles)
    H = max(t[4] for t in tiles)
    img = Image.new("RGBA", (W, H), (40, 40, 48, 255))
    x0 = 0
    for cv, ox, oy, w, h, mz in tiles:
        for (x, y), col in cv.px.items():
            ix, iy = x + ox + x0, y + oy
            if 0 <= ix - x0 < w and 0 <= iy < h:
                img.putpixel((ix, iy), tuple(col) + (255,))
        if mz is not None:
            mx, my = int(round(mz[0])) + ox + x0, int(round(mz[1])) + oy
            if 0 <= mx < W and 0 <= my < H:
                img.putpixel((mx, my), (0, 255, 255, 255))
        x0 += w + 4
    img.resize((W * scale, H * scale), Image.NEAREST).save(path)
    print("wrote", path)


def compose_frame(fr, far_aim=None, near_aim=None, spin=0, nuke=True, show_glow=True):
    """One full frame in the game's draw order (far, nuke, far gun, middle, glow, near, near gun), 1x RGBA, with the
    rig origin at (OXC, OYC)."""
    name, pose, (f, m, n, pts) = fr
    fa = REST_AIM[name][0] if far_aim is None else far_aim
    na = REST_AIM[name][1] if near_aim is None else near_aim
    img = Image.new("RGBA", (COMP_W, COMP_H), (0, 0, 0, 0))

    def stamp(cv, dx=0.0, dy=0.0, glow_only=False):
        src = cv.glow if glow_only else cv.px
        ix0, iy0 = int(round(dx)) + OXC, int(round(dy)) + OYC
        for (x, y), col in src.items():
            ix, iy = x + ix0, y + iy0
            if 0 <= ix < COMP_W and 0 <= iy < COMP_H:
                img.putpixel((ix, iy), tuple(col) + (255,))
    stamp(f)
    baked = bool(pose.lying)
    if nuke and not baked:
        lean = nuke_lean_index(pose)
        stamp(render_nuke(NUKE_ANGLES[lean]), *pts["mouth"])
    if not baked:
        fg, _, _ = render_gun_far(fa, spin)
        stamp(fg, *pts["far_pivot"])
    stamp(m)
    stamp(n)
    if not baked:
        na = max(NEAR_MIN, min(NEAR_MAX, na))
        ng, _, _ = render_gun_near(na, spin)
        stamp(ng, *pts["near_pivot"])
    return img


COMP_W, COMP_H, OXC, OYC = 100, 80, 58, 66


def contact_sheet(path, scale=3, cols=8):
    from PIL import ImageDraw
    frames = build_body()["frames"]
    tiles = []
    for k, fr in enumerate(frames):
        img = compose_frame(fr)
        bg = Image.new("RGBA", img.size, (54, 58, 68, 255))
        bg.alpha_composite(img)
        big = bg.resize((COMP_W * scale, COMP_H * scale), Image.NEAREST)
        d = ImageDraw.Draw(big)
        d.text((4, 2), "%d %s" % (k, fr[0]), fill=(255, 255, 0, 255))
        d.line([(0, OYC * scale), (COMP_W * scale, OYC * scale)], fill=(90, 70, 50, 255))
        tiles.append(big)
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGBA", (cols * COMP_W * scale, rows * COMP_H * scale), (0, 0, 0, 255))
    for k, t in enumerate(tiles):
        out.alpha_composite(t, ((k % cols) * COMP_W * scale, (k // cols) * COMP_H * scale))
    out.save(path)
    print("wrote", path, out.size)
