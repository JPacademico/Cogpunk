"""Mechactus v3 (0.64.2, 2026-12-22; face and upper body redrawn in 0.64.3): the multiplane pixel-art generator. Run from
the repo root:

    python -P art/bosses/mechactus/make_mechactus_art.py [--preview DIR] [--no-export]

Redesigned from the user's two reference sprites, measured part by part at half their size (the body parts, legs, waist,
shoulders, head and hat are polygons taken off the reference in rig space at the rest pose, each riding its bone from there) ("update/redesign mechactus boss and its missile so it
looks exaxtly like the image references of this prompt (just a bit more terraria style). Make sure to rework all animations
to match the new design. Also make the starting and death animation a bit faster and smoother with some more frames"):
  - Western ten-gallon brown leather cowboy hat (`oak` / `hide` with pinched double-peak crown, curled brim, dark band & gilt
    buckle) sitting over a brushed cool-silver steel helmet (`steel`) with a glowing lime-green 3-pronged Saguaro cactus visor
    emblem and glowing green temple optic (`fel`);
  - Hard-surface mech armour (0.64.3, the user on 0.64.2's pillow plates: "too geometrical and inflated it does not look like
    a propper mech boddy ... lacking detail density and color density"): a faceted chest hull with a vent, a collar and a
    segmented belly; layered pauldrons (a faceted cap, a cactus-green lame, a lime-trimmed lame) over dark ball joints;
    angular forearm shells on the minigun; a belted hip block; gilt and copper bolts and the reference's lime circuit lines;
  - Asymmetric cactus-tech weapons pre-rendered every 5 degrees in two spin/cycle phases:
      * Far arm (`Mechactus_GunFar`): long angular two-tone cactus-green & dark-olive heavy rail-blaster with front iron sight,
        rear green-ringed drum sight, stepped handguards, and hanging green-node power cables;
      * Near arm (`Mechactus_GunNear`): massive 4-barrel rotary cactus-green Gatling cannon with a 3/4-front oval 4-bore muzzle
        drum (`+` bores at spin 0 rotating to `x` bores at spin 1), glowing green power cell, and rear green-node cables;
  - Bulky dark-thigh mech legs with angled rounded-top silver knee/shin greave shields, glowing green calf seams, dark ribbed
    ankle pistons, and wide two-toed silver mech feet planted 1 art px (2 game px) into the ground (`check_grounding`);
  - Towering upright Saguaro Cactus ICBM Missile (`Mechactus_Nuke` on the vertical back rack + `Projectiles/MechactusMissile`
    in flight): conical warhead with curved dark seam & rivets, ribbed cactus-green fuselage with fixed part-space prickle
    speckles, lower-left and upper-right Saguaro cactus arms, and four swept cactus-green delta tail fins;
  - Dedicated multi-frame smooth & fast Intro (`Intro`, 9 frames) and Death (`Death`, 10 frames including progressive hydraulic
    buckling, blast jolt, forward collapse, and smoking `Wreck`).
  - The Mechactus Core's form (0.64.4, the user: "now update the acessory tarnsformation so it also uses the new model"): these same
    parts drawn again at half scale (`form_scale`: a root transform under every bone, `FormCanvas` for lit rims and seams in
    place of full outlines), with its own face, bigger head, guns, missile and leg plates, and its own 12 frames (`FORM_POSES`).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
from rig import (RAMP, COLOR_INDEX, Xf, Poly, Ellipse, Capsule, Union, Minus, box, Canvas, Info, face, dome, cyl,  # noqa: E402
                 selout, soften_orphans, seg_pixels, seam, _hash, ik)
from pixkit import export  # noqa: E402

import rig as _rig  # noqa: E402

RigCanvas = Canvas                          # the form (0.64.4) draws on its own canvas class in place of this one
RIG_LEVEL = _rig.level

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_BOSS = "Content/Bosses/Mechactus/"
OUT_PROJ = OUT_BOSS + "Projectiles/"
OUT_GORE = OUT_BOSS + "Gores/"
OUT_ITEM = OUT_BOSS + "Items/"
RIGDATA = OUT_BOSS + "MechactusRigData.cs"

ST = RAMP["steel"]       # 9: cool silver-chrome plates (upper half) and dark mechanical frame (lower half)
CA = RAMP["cactus"]      # 5: cactus-green weapon cowls and saguaro missile body
FR = RAMP["frog"]        # 8: rich cactus highlights and deeper teal-green shadows
OL = RAMP["olive"]       # 6: dark olive-gunmetal weapon receivers and recessed slots
FE = RAMP["fel"]         # 8: vivid electric lime-green cactus visor, circuit grooves, and cable nodes
OK = RAMP["oak"]         # 6: Western brown leather cowboy hat
HI = RAMP["hide"]        # 7: warm leather highlights
CU = RAMP["copper"]      # 5: copper/bronze mechanical clamps
IV = RAMP["ivory"]       # 6: cactus prickle highlights and exhaust steam
GI = RAMP["gilt"]        # 10: cowboy hat buckle, brass rivets, and heat accents
SM = RAMP["steam"]       # 4: smoke and specular glints
EM = RAMP["ember"]       # 4: hostile muzzle flashes, thruster fire, and barrel overheat

# ------------------------------------------------------------------------------------------------------------------
# Rig & Grid configuration (1x art px; exported 2x nearest-neighbor)
# ------------------------------------------------------------------------------------------------------------------
COLS = 8
GUN_MIN, GUN_MAX, GUN_STEP = -90, 60, 5
GUN_ANGLES = list(range(GUN_MIN, GUN_MAX + 1, GUN_STEP))   # 31 angles
NEAR_MIN, NEAR_MAX = -30, 45                                # 16 angles
SPINS = 2

RACK_ANGLE = 0.0                                            # Upright Saguaro missile strapped behind shoulders!
NUKE_ANGLES = (-8, 0, 8)
NK_W, NK_H, NK_OX, NK_OY = 42, 70, 21, 56


def P(x, y):
    return (int(math.floor(x)), int(math.floor(y)))


def put(cv, x, y, col, glow=False):
    if glow:
        cv.put_glow(int(math.floor(x)), int(math.floor(y)), col)
    else:
        cv.put(int(math.floor(x)), int(math.floor(y)), col)


def stroke(cv, pts, col, glow=False, inside=None):
    """A pixel-perfect 1px polyline (drops L-corners)."""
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
    """Xf.pose angle turning local 'down' (0, 1) onto (dx, dy)."""
    return math.degrees(math.atan2(-dx, dy))


def lighten(cv, x, y, steps=1, top=None):
    col = cv.px.get((x, y))
    if col is None or (x, y) in cv.glow or col not in COLOR_INDEX:
        return
    ramp, idx = COLOR_INDEX[col]
    n = len(RAMP[ramp])
    cap = (n - 2) if top is None else top
    if idx == 0 or idx >= cap:
        return
    cv.px[(x, y)] = RAMP[ramp][min(cap, idx + steps)]


def brushed(cv, xf, inner, seed, density=0.14, cell=3.0, snap=False):
    """Brushed Terraria metal texture evaluated strictly in part-local coordinates (zero frame crawl, D4 rule 17).
    snap (0.64.3): the streaks ride the part's origin by whole pixels but ignore its small turns (a lean of a few
    degrees would re-sample them every frame and they would flicker), as the lights snap to 45 degrees. None on the
    form (0.64.4): at half scale the streaks are noise on plates a few pixels wide."""
    if FORM:
        return
    if snap:
        ox, oy = xf.fwd((0.0, 0.0))
        ox, oy = int(math.floor(ox + 0.5)), int(math.floor(oy + 0.5))
    for (x, y) in list(inner):
        lx, ly = ((x - ox + 0.5, y - oy + 0.5) if snap else xf.inv((x + 0.5, y + 0.5)))
        gx, gy = int(math.floor(lx / cell)), int(math.floor(ly))
        h = _hash(gx, gy, seed)
        if h < density * 0.5:
            cv.darken(x, y, 1)
        elif h < density:
            lighten(cv, x, y, 1)


def rivet_at(cv, xf, p, inner, lit_c=ST[8], dark_c=ST[3]):
    x, y = (int(math.floor(v)) for v in xf.fwd(p))
    if (x, y) in inner and (x + 1, y + 1) in inner:
        cv.put(x, y, lit_c)
        cv.put(x + 1, y + 1, dark_c)


def draw_cable(cv, a, b, bulge, nodes=2, lit_nodes=True, depth=0):
    """Curved dark hydraulic/power cable studded with glowing lime-green energy nodes (matching Reference 1)."""
    pts = []
    steps = 14
    for k in range(steps + 1):
        t = k / float(steps)
        x = a[0] + (b[0] - a[0]) * t + bulge[0] * 4.0 * t * (1.0 - t)
        y = a[1] + (b[1] - a[1]) * t + bulge[1] * 4.0 * t * (1.0 - t)
        pts.append(P(x, y))
    chain = stroke(cv, pts, ST[0 if not depth else 1])
    if FORM:
        nodes = min(nodes, 1)                   # at half scale a row of nodes is a dotted line
    for (x, y) in chain[1:-1:2]:
        if (x + 1, y) not in cv.px:
            cv.put(x + 1, y, ST[1])
    if nodes > 0 and len(chain) >= 5:
        for idx_n in range(1, nodes + 1):
            pos = chain[min(len(chain) - 2, max(1, idx_n * len(chain) // (nodes + 1)))]
            col = (FE[6] if idx_n % 2 == 1 else FE[5]) if lit_nodes else FE[1]
            if not depth and lit_nodes:
                cv.put_glow(pos[0], pos[1], col)
            else:
                cv.put(pos[0], pos[1], FE[4] if lit_nodes else FE[1])


# ------------------------------------------------------------------------------------------------------------------
# The form's scale (0.64.4, the user: "now update the acessory tarnsformation so it also uses the new model"): the
# Mechactus Core's form is the boss drawn again at half scale from these same parts, no longer its finished frames
# shrunk (a 2x2 mode filter blurred the face, the plates and their bolts into noise). Every bone and part transform
# below starts at ROOT_XF: None for the boss, whose frames stay as they are, a scale for the form; FORM picks the few
# details that are drawn at the form's own size (the saguaro face, one-pixel bolts, fewer seams).
# ------------------------------------------------------------------------------------------------------------------
FORM = False
ROOT_XF = None


def rooted(xf):
    return xf if ROOT_XF is None else ROOT_XF.then(xf)


def rvec(v):
    """A rig-space offset at the current scale."""
    return v if ROOT_XF is None else ROOT_XF.vec(v)



N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
OUTLINE_KEEP = ("fel", "fellfire", "ivory", "gilt", "ember", "steam")


def form_outline(cv):
    """The form's silhouette: at half scale a thin part is painted without an outline (FormCanvas), so each canvas gets
    one round its outer edge, every edge pixel taking its own ramp's darkest shade (lime circuits, gilt and glows keep
    theirs); finish() then lightens it on the lit side."""
    out = {}
    for (x, y), col in cv.px.items():
        if (x, y) in cv.glow or col not in COLOR_INDEX:
            continue
        if any((x + dx, y + dy) not in cv.px for dx, dy in N4):
            ramp, k = COLOR_INDEX[col]
            if ramp not in OUTLINE_KEEP and k > 0:
                out[(x, y)] = RAMP[ramp][0]
    cv.px.update(out)


# ==================================================================================================================
# Body Rig & Parts
# ==================================================================================================================
class Pose:
    """One body pose in 1x art-pixel rig space (origin on ground under hips, facing left = -x, y down).
    Note: matching Reference 1's 3/4 gunfighter stance, the far leg (`ff`) leads forward (-x) while the near leg (`nf`)
    plants wide on the right (+x) so both angled silver knee-greaves and two-toed mech feet read side-by-side!
    """

    def __init__(self, hip=(2.0, -21.5), up=(0.0, 0.0), lean=0.0, nf=(10.2, 0.0, 0.0), ff=(-7.8, 0.0, 0.0),
                 head=(0.0, 0.0), hat_tilt=5.0, hat_off=(0.0, 0.0), eye=1, rockets=0, jets=0, lying=0):
        self.hip, self.up, self.lean = hip, up, lean
        self.nf, self.ff = nf, ff
        self.head, self.hat_tilt, self.hat_off = head, hat_tilt, hat_off
        self.eye, self.rockets, self.jets, self.lying = eye, rockets, jets, lying


# ------------------------------------------------------------------------------------------------------------------
# The legs (0.64.2, redrawn from the user's reference): each leg's parts are measured in rig space at the rest pose
# (Pose()'s hip (2.0, -21.5)), straight off the reference at half its size, and ride their bones from there: the thigh
# pad on the hip->knee bone, the frame, side panel and shin plate on the knee->ankle bone, the ankle bands and the
# clawed foot on the foot's ground point. The rest pose draws the reference; every other pose turns each part with its
# bone (two-bone IK, the bone lengths measured from the same rest points).
# ------------------------------------------------------------------------------------------------------------------
REST_HIP = (2.0, -21.5)

FAR_LEG = dict(
    hip_off=(-5.5, 0.5), knee=(-12.4, -15.4), ankle=(-5.9, -11.8), gx_off=1.9,
    pad=Union(Poly([(-17.4, -21.4), (-16.8, -23.6), (-11.4, -24.0), (-6.4, -19.6), (-2.0, -14.6), (-2.6, -14.0),
                    (-14.8, -14.0), (-16.4, -18.6)]), Ellipse(-15.2, -21.6, 2.3, 2.3)),
    pad_light=(-14.6, -22.6, 11.0), pad_seam=((-16.0, -19.2), (-6.0, -18.6)),
    frame=Poly([(-8.4, -22.6), (-1.4, -17.8), (0.6, -11.6), (-6.0, -11.6), (-10.4, -15.4)]),
    side=Poly([(-2.6, -17.4), (0.4, -17.0), (0.6, -11.6), (-1.2, -11.6)]),
    shin=Poly([(-14.6, -14.8), (-0.4, -14.8), (0.2, -11.6), (-13.0, -11.6)]),
    seam=((-4.6, -18.8), (-3.4, -15.4)),
    ankle_box=(-10.6, -11.8, -1.2, -5.6),
    foot=Poly([(-18.8, 1.0), (-18.0, -1.4), (-15.4, -4.6), (-13.6, -5.8), (-5.0, -5.8), (-3.8, -4.4), (-3.6, 1.0)]),
    claw=Poly([(-4.4, -3.0), (-1.0, -2.8), (2.4, 1.0), (-4.4, 1.0)]),
)

NEAR_LEG = dict(
    hip_off=(11.0, 1.5), knee=(7.6, -13.4), ankle=(17.1, -9.0), gx_off=6.9,
    pad=Union(Poly([(2.4, -21.4), (3.0, -23.2), (8.4, -23.6), (13.2, -20.0), (16.2, -16.8), (17.8, -12.6), (17.2, -11.2),
                    (5.2, -11.2), (3.6, -15.0)]), Ellipse(4.8, -21.2, 2.3, 2.3)),
    pad_light=(5.6, -21.8, 12.0), pad_seam=((3.6, -18.6), (14.0, -17.4)),
    frame=Poly([(10.4, -22.6), (19.6, -17.0), (22.2, -7.8), (12.0, -7.8), (8.0, -14.0)]),
    side=Poly([(19.2, -16.2), (22.0, -15.6), (22.4, -7.8), (20.4, -7.8)]),
    shin=Poly([(9.8, -12.0), (21.4, -12.0), (22.0, -7.8), (11.4, -7.8)]),
    seam=((17.4, -16.8), (19.2, -12.4)),
    ankle_box=(12.6, -9.0, 21.6, -3.8),
    foot=Poly([(8.0, 1.0), (8.6, -1.2), (10.4, -3.4), (11.6, -4.4), (19.8, -4.4), (21.0, -3.2), (21.2, 1.0)]),
    claw=Poly([(20.0, -2.4), (22.4, -2.2), (24.4, 1.0), (20.0, 1.0)]),
)


def _leg_rest(spec):
    hip = (REST_HIP[0] + spec["hip_off"][0], REST_HIP[1] + spec["hip_off"][1])
    knee, ankle = spec["knee"], spec["ankle"]
    thigh = math.hypot(knee[0] - hip[0], knee[1] - hip[1])
    shin = math.hypot(ankle[0] - knee[0], ankle[1] - knee[1])
    return hip, thigh, shin


for _spec in (FAR_LEG, NEAR_LEG):
    _spec["hip_rest"], _spec["thigh"], _spec["shin_len"] = _leg_rest(_spec)
    _spec["ground_rest"] = (_spec["ankle"][0], 0.0)
    _spec["a_thigh"] = math.atan2(_spec["knee"][1] - _spec["hip_rest"][1], _spec["knee"][0] - _spec["hip_rest"][0])
    _spec["a_shin"] = math.atan2(_spec["ankle"][1] - _spec["knee"][1], _spec["ankle"][0] - _spec["knee"][0])


def foot_ground(spec, foot):
    """The foot's ground point in rig space for a pose's (x, lift, tilt)."""
    return (foot[0] + spec["gx_off"], -foot[1])


def upper_xf(pose):
    hx, hy = pose.hip
    ax, ay = hx - 1.0 + pose.up[0], hy - 11.5 + pose.up[1]
    waist = (hx, hy - 2.0)
    return rooted(Xf.pose(-pose.lean, waist, (ax - waist[0], ay - waist[1])).then(Xf.pose(0.0, (0.0, 0.0), waist)))


def ux(pose, p):
    return upper_xf(pose).fwd(p)


def rigid(rest_pivot, angle_rad, pivot):
    """A part measured at rest about rest_pivot, turned by angle_rad and carried to pivot."""
    return Xf.pose(math.degrees(angle_rad), rest_pivot, (pivot[0] - rest_pivot[0], pivot[1] - rest_pivot[1]))


FORM_LEG = 1.2                              # the form's leg plates 1.2x round their own centres: big boots and pads


def chunky(xf, shape, about=None):
    """At the form's scale a plate grows FORM_LEG times round its centre (or `about`), its bone unchanged."""
    if not FORM:
        return xf
    if about is None:
        x0, y0, x1, y1 = shape.bbox()
        about = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    k = FORM_LEG
    return xf.then(Xf(k, 0.0, 0.0, k, about[0] * (1.0 - k), about[1] * (1.0 - k)))


def draw_leg(cv, pose, spec, foot, depth, seed, lights_on=True):
    """One mech leg as the reference draws it: a big rounded silver thigh pad over the knee, a medium shin plate and a
    darker side panel under it with a lime seam between, a dark ribbed ankle block and a wide two-clawed silver foot
    whose sole bites 1 art px (2 game px) into the ground (check_grounding). Returns (knee, pad transform)."""
    hx, hy = pose.hip
    hip = (hx + spec["hip_off"][0], hy + spec["hip_off"][1])
    gx, gy = foot_ground(spec, foot)
    tilt = foot[2]
    ankle = (gx, gy + spec["ankle"][1])
    knee, _ = ik(hip, ankle, spec["thigh"], spec["shin_len"], bend=-1)
    a_t = math.atan2(knee[1] - hip[1], knee[0] - hip[0]) - spec["a_thigh"]
    a_s = math.atan2(ankle[1] - knee[1], ankle[0] - knee[0]) - spec["a_shin"]
    pad_xf = rooted(rigid(spec["hip_rest"], a_t, hip))
    shin_xf = rooted(rigid(spec["knee"], a_s, knee))
    g0 = spec["ground_rest"]
    foot_xf = rooted(Xf.pose(tilt, g0, (gx - g0[0], gy - g0[1])))
    ankle_xf = rooted(Xf.pose(tilt * 0.6, g0, (gx - g0[0], gy - g0[1])))
    dark = 1 if depth else 0

    # bones under the armour, so no gap opens when a leg stretches
    cv.part(rooted(Xf()), Capsule(hip, knee, 3.2), "steel", face((0.0, -0.2, 0.98), lo=1, hi=2, ramp_len=9, fixed=True),
            depth=depth, seed=seed + 1)
    cv.part(rooted(Xf()), Capsule(knee, ankle, 2.6), "steel", face((0.0, -0.2, 0.98), lo=1, hi=2, ramp_len=9, fixed=True),
            depth=depth, seed=seed + 2)

    # the foot: the inner claw behind, then the wide outer foot, lit from the top-left; a crease between the toes
    fx0, _, fx1, _ = spec["foot"].bbox()
    foot_xf = chunky(foot_xf, None, about=((fx0 + fx1) / 2.0, 1.0))       # the sole stays on the ground
    cv.part(foot_xf, spec["claw"], "steel", face((-0.3, -0.6, 0.74), lo=3, hi=5, ramp_len=9, fixed=True),
            depth=depth, seed=seed + 3)
    fi = cv.part(foot_xf, spec["foot"], "steel",
                 dome(g0[0] - 7.0, -6.6, 11.5, lo=3, hi=8, gain=1.18, bias=0.07, fixed=True, dither=0.12, bevel=True),
                 depth=depth, seed=seed + 4, shadow=(1, 1))
    toe = g0[0] - 8.6
    stroke(cv, [P(*foot_xf.fwd((toe, 0.0))), P(*foot_xf.fwd((toe + 2.2, -2.6)))], ST[2 + dark], inside=fi)
    stroke(cv, [P(*foot_xf.fwd((toe - 4.0, -2.0))), P(*foot_xf.fwd((toe + 4.0, -4.8)))], ST[8 - dark], inside=fi)

    # the ankle: a dark block of three ribs sitting on the foot
    x0, y0, x1, y1 = spec["ankle_box"]
    ankle_xf = chunky(ankle_xf, None, about=((x0 + x1) / 2.0, y1))
    ai = cv.part(ankle_xf, Union(box(x0, y0 + 0.6, x1, y1), box(x0 + 0.6, y0, x1 - 0.6, y1 + 0.4)), "steel",
                 cyl(((x0 + x1) / 2, y0 - 1.0), ((x0 + x1) / 2, y1 + 1.0), (x1 - x0) / 2, lo=0, hi=3, gain=1.2, fixed=True),
                 depth=depth, seed=seed + 5)
    for (x, y) in ([] if FORM else list(ai)):
        _, ly = ankle_xf.inv((x + 0.5, y + 0.5))
        if int(math.floor(ly - y0)) % 2 == 1:
            cv.darken(x, y, 1)

    # the shin: the dark frame under the pad's back edge, the darker side panel, the medium shin plate
    shin_xf = chunky(shin_xf, spec["shin"])
    fri = cv.part(shin_xf, spec["frame"], "steel", face((0.2, -0.3, 0.93), lo=0, hi=1, ramp_len=9, fixed=True),
                  depth=depth, seed=seed + 6)
    si = cv.part(shin_xf, spec["side"], "steel", face((0.5, -0.4, 0.77), lo=2, hi=4, ramp_len=9, fixed=True),
                 depth=depth, seed=seed + 7, shadow=(1, 1))
    shi = cv.part(shin_xf, spec["shin"], "steel", face((-0.3, -0.55, 0.78), lo=3, hi=6, gain=1.2, ramp_len=9, fixed=True,
                                                         dither=0.1), depth=depth, seed=seed + 8, shadow=(1, 1))
    brushed(cv, shin_xf, shi, seed + 9, density=0.10)

    # the big thigh pad, its top-left catching the light
    pad_xf = chunky(pad_xf, spec["pad"])
    lx, ly, lr = spec["pad_light"]
    pi = cv.part(pad_xf, spec["pad"], "steel",
                 dome(lx, ly, lr, lo=3, hi=8, gain=1.18, bias=0.06, fixed=True, dither=0.14, bevel=True),
                 depth=depth, seed=seed + 10, shadow=(1, 1))
    brushed(cv, pad_xf, pi, seed + 11, density=0.11)
    x_a, x_b = spec["pad_seam"]
    for (x, y) in ([] if FORM else list(pi)):
        qx, qy = pad_xf.inv((x + 0.5, y + 0.5))
        if x_a[0] <= qx <= x_b[0] and abs(qy - (x_a[1] + (x_b[1] - x_a[1]) * (qx - x_a[0]) / (x_b[0] - x_a[0]))) < 0.5:
            cv.darken(x, y, 2)
    if FORM:
        q = P(*pad_xf.fwd((lx + 6.0, ly + 6.4)))
        if q in pi:
            cv.put(q[0], q[1], GI[6 - dark])
    else:
        rivet_at(cv, pad_xf, (lx + 6.0, ly + 6.4), pi, lit_c=GI[6], dark_c=GI[2])
        rivet_at(cv, pad_xf, (lx + 0.6, ly + 6.0), pi, lit_c=ST[7 - dark], dark_c=ST[3])

    # the lime seam down the pad's back edge
    gcol = (FE[6] if not depth else FE[5]) if lights_on else FE[1]
    (s0, s1) = spec["seam"]
    stroke(cv, [P(*shin_xf.fwd(s0)), P(*shin_xf.fwd(s1))], gcol, glow=(lights_on and not depth), inside=fri | si | pi | shi)
    return knee, pad_xf


def draw_pelvis(cv, pose, seed, post):
    """The reference's black waist, as a mech's hip block: a dark ribbed core, a steel belt plate across its top and an
    armoured codpiece, copper bolts on the belt."""
    hx, hy = pose.hip
    xf = rooted(Xf.pose(0.0, (0.0, 0.0), (hx, hy)))
    core = Poly([(-12.0, -8.6), (15.6, -8.6), (16.4, -1.6), (13.4, 1.6), (-7.2, 1.6), (-11.4, -1.4)])
    ci = cv.part(xf, core, "steel", cyl((1.8, -9.6), (1.8, 2.6), 9.0, lo=1, hi=2, gain=1.1, fixed=True), seed=seed)
    if not FORM:
        ribs(cv, xf, ci)
    belt = Poly([(-11.6, -8.8), (15.8, -8.8), (16.2, -5.8), (-11.0, -5.8)])
    bi = plate(cv, xf, belt, (-0.2, -0.4, 0.89), 3, 4, seed + 1)
    brushed(cv, xf, bi, seed + 2, density=0.12)
    cod = Poly([(-3.0, -6.4), (5.0, -6.4), (5.6, -2.4), (3.2, 0.6), (-1.2, 0.6), (-3.4, -2.4)])
    di = plate(cv, xf, cod, (-0.3, -0.1, 0.95), 3, 5, seed + 3)
    if not FORM:
        groove(cv, xf, (-2.4, -3.4), (4.6, -3.4), di, dark=1, lip=5)

    def details():
        for bx in ((-5.6, 7.6) if FORM else (-9.6, -5.6, 7.6, 11.6)):
            stud(cv, xf, (bx, -7.8), bi, "copper")
        stud(cv, xf, (0.4, -5.6), di)
    post.append(details)


# ------------------------------------------------------------------------------------------------------------------
# The upper body (0.64.3; the user on 0.64.2: "The chest and shoulder they are too geometrical and inflated it does not
# look like a propper mech boddy (the legs are fine) lacking detail density and color density"): hard-surface armour in
# place of the 0.64.2 pillows. Every plate is a flat facet lit in its own space from the top-left with a bevel along its
# edges; each shoulder is a faceted cap over two lames (the upper one painted cactus green, as the guns are) and a dark
# ball joint; the chest is one hull folded into facets over a ribbed frame, with a vent, a collar notched under the face
# and a segmented belly; panel seams, part-space brushing, gilt and copper bolts and the reference's lime circuit lines
# break every plate up. Shapes are measured in rig space at the rest pose and U() turns
# them into the upper body's own space, so they ride its bone (lean, breathing) as the 0.64.2 parts did.
# ------------------------------------------------------------------------------------------------------------------
UPPER_REST = (1.0, -33.0)                   # upper_xf(Pose()) is a translation by this


def U(x, y):
    return (x - UPPER_REST[0], y - UPPER_REST[1])


def UP(*pts):
    return Poly([U(x, y) for (x, y) in pts])


def plate(cv, xf, shape, normal, lo, hi, seed, gain=1.2, bias=0.0, dither=0.0, depth=0, shadow=(1, 1), ramp="steel",
          outline=True, clip=None):
    """A flat armour facet lit in its own space (no crawl on a moving part, D4 rule 17) and bevelled: one shade up along
    its top-left inner edge, one down along its bottom-right."""
    n = len(RAMP[ramp])
    before = set(cv.px) if outline else None
    inner = cv.part(xf, shape, ramp, face(normal, lo=lo, hi=hi, gain=gain, bias=bias, ramp_len=n, fixed=True,
                                          dither=dither), outline=outline, depth=depth, seed=seed, shadow=shadow,
                    clip=clip)
    if outline and inner:
        # Where the plate lies over another part, its top and left edge is not a dark seam but the plate's own darkest
        # tone (the light reaches it, as on Horacio's plates); its bottom and right edge stay dark, so each overlap
        # reads as one seam, not two outlines side by side.
        mask = cv.raster(xf, shape) if clip is None else cv.raster(xf, shape) & clip
        r = RAMP[ramp]
        for (x, y) in mask - inner:
            outs = [(dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) not in mask]
            if outs and all((dx < 0 or dy < 0) and (x + dx, y + dy) in before for dx, dy in outs):
                cv.put(x, y, r[max(1, lo - 1 - depth)])
    return inner


def groove(cv, xf, a, b, inner, dark=2, lip=6, ramp="steel"):
    """A panel seam: a dark groove whose lower (or right) lip catches the light."""
    seam(cv, xf, a, b, ramp, inner, dark=dark, light=lip)


STUD = {"gilt": (GI[7], GI[5], GI[4], GI[2]), "copper": (CU[4], CU[3], CU[2], CU[1]),
        "steel": (ST[8], ST[6], ST[5], ST[2])}


def stud(cv, xf, p, inner, kind="gilt"):
    """A 2x2 bolt head lit from the top-left; stamped after finish(), whose despeckle would take its lone pixels."""
    x, y = (int(math.floor(v)) for v in xf.fwd(p))
    if FORM:                                    # at half scale a bolt is one lit pixel
        if (x, y) in inner:
            cv.put(x, y, STUD[kind][0])
        return
    cells = ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))
    if all(q in inner for q in cells):
        for q, col in zip(cells, STUD[kind]):
            cv.put(q[0], q[1], col)


def ridge(cv, xf, pts, inner, col=ST[7], glint=ST[8], glint_len=3):
    """The bright edge where a plate turns from its top facet to its front: a 1 px line led by a short glint."""
    line_px = stroke(cv, [P(*xf.fwd(p)) for p in pts], col, inside=inner)
    for q in [q for q in line_px if q in inner][:glint_len]:
        cv.put(q[0], q[1], glint)


def ribs(cv, xf, inner, period=2):
    """Heat-sink ribs on a dark frame: every other column one shade darker, in the part's own space. Only on parts that
    never turn (the hips): a turned stripe of period 2 re-rasterises every frame and flickers (check_flicker)."""
    for (x, y) in list(inner):
        lx, _ = xf.inv((x + 0.5, y + 0.5))
        if int(math.floor(lx)) % period == 0:
            cv.darken(x, y, 1)


def draw_back_frame(cv, pose, seed):
    """The dark frame behind the chest plates: it shows in every gap between them."""
    xf = upper_xf(pose)
    frame = UP((-10.0, -55.0), (8.0, -56.8), (12.6, -52.0), (12.6, -40.6), (3.0, -39.6), (-10.4, -40.0))
    cv.part(xf, frame, "steel", face((0.2, -0.2, 0.96), lo=1, hi=2, ramp_len=9, fixed=True), seed=seed)


def facet(cv, xf, shape, normal, lo, hi, seed, clip, dither=0.0, gain=1.2, bias=0.0):
    """Another face of a plate already painted: no outline, no cast shadow, only inside the plate."""
    return plate(cv, xf, shape, normal, lo, hi, seed, gain=gain, bias=bias, dither=dither, outline=False, clip=clip,
                 shadow=None)


def draw_far_pauldron(cv, pose, seed, post):
    """The far shoulder: a faceted cap over two lames and a dark ball joint; the cap's top facet catches the light."""
    xf = upper_xf(pose)
    cv.part(xf, Ellipse(*U(-10.2, -50.4), 3.8, 3.8), "steel", dome(*U(-11.4, -51.6), 4.4, lo=1, hi=3, fixed=True),
            seed=seed)
    l2 = UP((-16.4, -47.0), (-15.6, -49.4), (-7.0, -49.4), (-6.4, -45.6), (-14.8, -45.2))
    i2 = set() if FORM else plate(cv, xf, l2, (-0.5, 0.25, 0.83), 4, 5, seed + 1)
    l1 = UP((-17.4, -49.8), (-16.8, -52.4), (-6.0, -52.4), (-5.6, -48.8), (-16.2, -48.4))
    i1 = plate(cv, xf, l1, (-0.55, 0.05, 0.83), 2, 3, seed + 2, ramp="cactus")
    cap = UP((-18.2, -52.2), (-17.4, -55.4), (-14.8, -58.4), (-6.6, -58.8), (-3.8, -57.4), (-3.4, -54.2), (-5.0, -51.6),
             (-16.8, -51.2))
    ic = plate(cv, xf, cap, (-0.5, -0.05, 0.86), 5, 6, seed + 3)
    top = UP((-18.0, -55.0), (-14.8, -58.4), (-6.6, -58.8), (-3.8, -57.4), (-3.6, -55.6), (-18.0, -55.2))
    facet(cv, xf, top, (-0.3, -0.65, 0.7), 7, 8, seed + 4, ic)
    brushed(cv, xf, ic | i2, seed + 5, density=0.12, snap=True)
    if not FORM:
        ridge(cv, xf, [U(-17.6, -55.2), U(-4.0, -55.4)], ic, col=ST[6], glint=ST[8], glint_len=2)

    def details():
        stud(cv, xf, U(-16.6, -54.2), ic)
        if not FORM:
            stud(cv, xf, U(-15.6, -51.0), i1, "copper")
    post.append(details)


HEAD_AT = (2.4, -27.0)                      # rig (3.4, -60.0) at rest: the face shows under the brim (0.64.3)
EMBLEM_AT = (-3.4, 2.0)                     # the saguaro's stem, rig (0.0, -58.0)
FORM_HEAD = 1.25                            # the form's head and hat: 1.25x the half scale, raised (head-local boss px),
FORM_HEAD_UP = (0.0, -2.5)                  # so the saguaro face reads at the form's size
FORM_FACE_DY = 1                            # the face's foot on the lowest row the collar leaves


def head_xf(pose):
    xf = upper_xf(pose).then(Xf.pose(0.0, (0.0, 0.0), (HEAD_AT[0] + pose.head[0], HEAD_AT[1] + pose.head[1])))
    if FORM:
        xf = xf.then(Xf(FORM_HEAD, 0.0, 0.0, FORM_HEAD, FORM_HEAD_UP[0], FORM_HEAD_UP[1]))
    return xf


def draw_head(cv, pose, seed, post=None):
    """The reference's head: a silver helmet under the hat brim whose face is a visor panel with the glowing lime saguaro
    (0.64.3: the face of the redesign's first draft, back at the user's word: "the face was better when the cactus
    pattern on it was more visible"; 2.4 px higher than 0.64.2, so six rows of face show between the brim and the
    collar) and a lime optic on its side, under a brown ten-gallon hat with an upturned brim."""
    hxf = head_xf(pose)
    lights_on = bool(pose.eye)
    cv.part(hxf, box(-5.4, 3.0, 4.6, 7.0), "steel", face((0.0, -0.3, 0.95), lo=1, hi=2, ramp_len=9, fixed=True),
            seed=seed)
    helm = Union(Ellipse(-0.9, 0.4, 6.5, 3.4), box(-7.4, 0.0, 5.6, 5.2))
    hi_ = cv.part(hxf, helm, "steel",
                  cyl((-0.9, -6.0), (-0.9, 4.0), 7.0, lo=3, hi=6, gain=1.18, bias=0.04, fixed=True),
                  seed=seed + 1, shadow=(1, 1))
    helm = getattr(cv, "parts", None)
    for (x, y) in list(hi_):
        _, ly = hxf.inv((x + 0.5, y + 0.5))
        if ly < -1.0:
            cv.darken(x, y, 1)                                           # the brim's shadow
    ex, ey = EMBLEM_AT
    stem_c = FE[5] if lights_on else FE[1]
    arm_c = FE[4] if lights_on else FE[1]
    top_c = FE[6] if lights_on else FE[2]
    if FORM:
        # The form's face (0.64.4): the saguaro in form pixels, 8 of them (the boss's 11 less a row of its arms) on a
        # dark visor panel, placed from the stem's foot so no two of its pixels land on one, and stamped
        # after finish() (the despeckle would fill the dark gaps between its arms), as the bolts are; one optic pixel
        # on the helmet's side.
        sx, sy = P(*hxf.fwd((ex + 0.1, ey + 1.1)))
        sy += FORM_FACE_DY

        def visor(q):                       # still the helmet's: not under the brim or the collar
            return q in hi_ and (helm is None or cv.owner.get(q) == helm)

        def face_px():
            for rdx in range(-3, 4):
                for rdy in range(-3, 1):
                    if visor((sx + rdx, sy + rdy)):
                        cv.put(sx + rdx, sy + rdy, ST[2] if abs(rdx) < 3 else ST[3])
            for dx, dy, col in ((0, -3, top_c), (-2, -2, top_c), (0, -2, stem_c), (2, -2, top_c),
                                (-1, -1, arm_c), (0, -1, stem_c), (1, -1, arm_c), (0, 0, arm_c)):
                if visor((sx + dx, sy + dy)):
                    put(cv, sx + dx, sy + dy, col, glow=lights_on)
            if visor((sx + 4, sy - 2)):
                put(cv, sx + 4, sy - 2, stem_c, glow=lights_on)
        if post is None:
            face_px()
        else:
            post.append(face_px)
        cactus_px = ()
    else:
        for rdx in range(-2, 3):
            for rdy in range(-3, 2):
                rq = P(*hxf.fwd((ex + rdx + 0.1, ey + rdy + 0.1)))
                if rq in hi_:
                    cv.darken(rq[0], rq[1], 1)                           # the visor panel round the saguaro
        cactus_px = (
            (0, -3, top_c), (0, -2, top_c), (0, -1, stem_c), (0, 0, stem_c), (0, 1, arm_c),
            (-2, -2, top_c), (-2, -1, stem_c), (-1, 0, arm_c),
            (2, -2, top_c), (2, -1, stem_c), (1, 0, arm_c),
        )
    for dx, dy, col in cactus_px:
        wx, wy = hxf.fwd((ex + dx + 0.1, ey + dy + 0.1))
        put(cv, wx, wy, col, glow=lights_on)
    for dx in (() if FORM else (1.6, 2.6, 3.6)):
        wx, wy = hxf.fwd((dx, 0.0))
        if P(wx, wy) in hi_:
            put(cv, wx, wy, stem_c, glow=lights_on)

    # the ten-gallon hat: a dented crown, a dark band, a brim that sweeps up at both tips (rest tilt 0, the reference's)
    hat_xf = hxf.then(Xf.pose(pose.hat_tilt - 5.0, (-0.6, -4.0), (pose.hat_off[0], pose.hat_off[1])))
    brim = Poly([(-11.0, -11.2), (-9.2, -10.6), (-6.8, -8.2), (-4.7, -7.2), (3.4, -6.8), (5.8, -8.6), (8.0, -12.2),
                 (9.6, -11.6), (9.4, -8.2), (7.2, -4.2), (4.6, -2.0), (-6.2, -2.0), (-9.0, -3.8), (-11.0, -7.2),
                 (-11.6, -10.2)])
    bri = cv.part(hat_xf, brim, "oak",
                  dome(-6.4, -10.0, 12.5, lo=1, hi=4, gain=1.2, bias=0.02, fixed=True, dither=0.12, bevel=True),
                  seed=seed + 11, shadow=(1, 1))
    crown = Poly([(-4.8, -5.2), (-4.7, -13.4), (-4.0, -15.6), (-2.4, -15.8), (-1.0, -14.6), (0.4, -14.8), (1.8, -15.2),
                  (3.0, -14.4), (3.6, -11.4), (3.7, -5.2)])
    ci = cv.part(hat_xf, crown, "oak",
                 cyl((-1.6, -16.4), (-1.6, -4.6), 4.6, lo=1, hi=4, gain=1.2, bias=0.0, fixed=True, dither=0.12),
                 seed=seed + 10, shadow=(1, 1))
    stroke(cv, [P(*hat_xf.fwd((-1.1, -14.0))), P(*hat_xf.fwd((-1.0, -12.4)))], OK[1], inside=ci)
    for lx in range(-5, 4):
        q = P(*hat_xf.fwd((lx + 0.3, -6.2)))
        if q in ci:
            cv.put(q[0], q[1], OK[1])
    stroke(cv, [P(*hat_xf.fwd((-10.2, -10.0))), P(*hat_xf.fwd((-6.8, -7.6))), P(*hat_xf.fwd((-4.4, -6.8)))], OK[4], inside=bri)
    stroke(cv, [P(*hat_xf.fwd((-3.8, -14.4))), P(*hat_xf.fwd((-3.8, -8.4)))], OK[4], inside=ci)


def draw_torso(cv, pose, seed, post, lights_on=True):
    """The chest: a segmented belly over a dark waist ring, then one armoured hull folded into facets (a bright upper
    and a darker lower facet each side of the keel, a dark near side), a collar round the neck; the keel carries the
    reference's lime line down into the belly and the far lower facet its lime trim; a vent, seams, gilt and copper
    bolts."""
    xf = upper_xf(pose)

    def belly(lo, hi):
        return cyl(U(-3.6, -50.0), U(-3.6, -30.0), 7.2, lo=lo, hi=hi, gain=1.2, fixed=True)
    ri = cv.part(xf, UP((-9.2, -34.6), (2.6, -34.6), (2.6, -30.6), (-8.8, -30.6)), "steel", belly(1, 3), seed=seed)
    i3 = cv.part(xf, UP((-9.0, -38.6), (2.2, -38.6), (2.2, -34.2), (-8.6, -34.2)), "steel", belly(4, 6),
                 seed=seed + 1, shadow=(0, 1))
    i2 = cv.part(xf, UP((-9.4, -42.2), (2.6, -42.2), (2.6, -38.2), (-9.0, -38.2)), "steel", belly(4, 7),
                 seed=seed + 2, shadow=(0, 1))

    hull = UP((-13.0, -50.0), (-11.8, -54.0), (-8.6, -55.8), (-4.0, -56.0), (-3.4, -55.2), (8.0, -55.2), (8.6, -56.0),
              (11.0, -55.0), (12.6, -52.4),
              (12.6, -43.4), (8.0, -42.6), (5.2, -43.0), (3.2, -44.8), (-9.0, -44.8), (-12.6, -47.4))
    hi_ = plate(cv, xf, hull, (-0.25, 0.15, 0.95), 5, 6, seed + 4)
    facet(cv, xf, UP((-13.4, -51.0), (-12.0, -56.6), (-0.9, -56.6), (-0.9, -51.0)), (-0.3, -0.6, 0.74), 6, 7,
          seed + 5, hi_)
    facet(cv, xf, UP((-0.9, -51.0), (-0.9, -56.6), (8.2, -56.6), (8.2, -51.0)), (0.05, -0.6, 0.8), 5, 6, seed + 6, hi_)
    facet(cv, xf, UP((-0.9, -51.0), (8.2, -51.0), (8.2, -42.0), (-0.9, -42.0)), (0.3, 0.1, 0.95), 4, 5, seed + 7, hi_)
    facet(cv, xf, UP((8.2, -57.0), (13.0, -57.0), (13.0, -42.0), (8.2, -42.0)), (0.8, -0.1, 0.6), 2, 3, seed + 8, hi_)
    for y in (() if FORM else (-50.2, -46.6)):
        groove(cv, xf, U(8.8, y), U(12.0, y), hi_, dark=1, lip=4)
    brushed(cv, xf, hi_ | i2 | i3, seed + 10, density=0.12, snap=True)
    ridge(cv, xf, [U(-12.4, -51.4), U(-1.4, -51.4)], hi_, col=ST[8], glint=ST[8], glint_len=0)
    if not FORM:
        ridge(cv, xf, [U(-0.4, -51.4), U(7.8, -51.4)], hi_, col=ST[7], glint=ST[7], glint_len=0)
    if not FORM:                            # at half scale the grooves fall on neighbouring pixels: a dark block
        for x in (1.6, 3.6, 5.6):
            groove(cv, xf, U(x, -49.6), U(x, -46.0), hi_, dark=1, lip=6)
        groove(cv, xf, U(10.2, -53.4), U(10.2, -44.0), hi_, dark=1, lip=4)
        groove(cv, xf, U(-11.4, -48.4), U(-2.0, -48.4), hi_, dark=3, lip=7)

    collar = UP((-3.2, -55.0), (8.0, -55.0), (8.8, -53.0), (-3.8, -53.0))
    plate(cv, xf, collar, (0.0, -0.6, 0.8), 3, 4, seed + 9)
    gcol = FE[6] if lights_on else FE[1]
    gcol2 = FE[5] if lights_on else FE[1]

    def details():
        if FORM:                            # the form: two gilt bolts, the keel down the hull only, the trim
            stud(cv, xf, U(-11.2, -54.0), hi_)
            stud(cv, xf, U(5.8, -54.4), hi_)
            stroke(cv, [P(*xf.fwd(U(-0.9, -54.4))), P(*xf.fwd(U(-0.9, -45.4)))], gcol, glow=lights_on)
            stroke(cv, [P(*xf.fwd(U(-11.6, -45.4))), P(*xf.fwd(U(-2.2, -45.4)))], gcol2, glow=lights_on)
            return
        stud(cv, xf, U(-11.2, -54.0), hi_)
        stud(cv, xf, U(-3.4, -53.4), hi_)
        stud(cv, xf, U(5.8, -54.4), hi_)
        stud(cv, xf, U(-10.4, -47.0), hi_, "copper")
        stud(cv, xf, U(10.8, -51.6), hi_, "copper")
        stud(cv, xf, U(10.8, -46.2), hi_, "copper")
        stud(cv, xf, U(-7.8, -33.8), ri, "copper")
        stud(cv, xf, U(0.4, -33.8), ri, "copper")
        stroke(cv, [P(*xf.fwd(U(-0.9, -54.4))), P(*xf.fwd(U(-0.9, -45.4))), P(*xf.fwd(U(-2.6, -43.2))),
                    P(*xf.fwd(U(-2.6, -36.0)))], gcol, glow=lights_on)
        stroke(cv, [P(*xf.fwd(U(-11.6, -45.4))), P(*xf.fwd(U(-2.2, -45.4)))], gcol2, glow=lights_on)
    post.append(details)


def rack_xf(pose):
    """Vertical back harness holding the giant Saguaro Cactus Missile behind Mechactus's shoulders
    (aligned so the warhead nosecone seam sits right behind the top of the cowboy hat crown, matching Reference 1!)."""
    return upper_xf(pose).then(Xf.pose(RACK_ANGLE, (0.0, 0.0), (9.6, 0.2)))


def draw_rack(cv, pose, seed):
    """Dark mechanical back-silo clamp & exhaust vents behind the torso."""
    xf = rack_xf(pose)
    clamp = box(-6.2, -10.0, 6.2, 3.0)
    inner = cv.part(xf, clamp, "steel", cyl((0.0, -11.0), (0.0, 4.0), 6.2, lo=0, hi=3, gain=1.15, fixed=True), seed=seed)
    for ly in (-7.5, -0.5):
        stroke(cv, [P(*xf.fwd((-5.0, ly))), P(*xf.fwd((5.0, ly)))], ST[4], inside=inner)


def nuke_lean_index(pose):
    return 0 if pose.lean > 9 else (2 if pose.lean < -6 else 1)


def rack_mouth(pose):
    return rack_xf(pose).fwd((0.0, -4.0))


def rack_vent(pose):
    return rack_xf(pose).fwd((2.0, 2.5))


def near_pivot(pose):
    return ux(pose, (10.5, -10.5))


def far_pivot(pose):
    return ux(pose, (-10.5, -4.5))


def render_body(pose, seed=11):
    far, mid, near = Canvas(), Canvas(), Canvas()
    lights_on = bool(pose.eye)

    post = []
    f_knee, f_pad = draw_leg(far, pose, FAR_LEG, pose.ff, 1, seed + 100, lights_on=lights_on)
    draw_rack(mid, pose, seed + 40)
    draw_pelvis(mid, pose, seed + 50, post)
    draw_back_frame(mid, pose, seed + 55)
    draw_far_pauldron(mid, pose, seed + 60, post)
    draw_head(mid, pose, seed + 80, post)
    draw_torso(mid, pose, seed + 70, post, lights_on=lights_on)
    n_knee, n_pad = draw_leg(near, pose, NEAR_LEG, pose.nf, 0, seed + 200, lights_on=lights_on)

    for cv in (far, mid, near):
        if FORM:
            form_outline(cv)
        finish(cv)
    for fn in post:                                 # bolts and lime lines, after the despeckle
        fn()

    # The reference's hanging cables, dark with lime nodes, drawn after finish() so soften_orphans keeps the 1 px links:
    # from under the rifle down to the far thigh pad, and from the minigun's tail round to the near leg's side panel.
    if not pose.lying:
        fp = far_pivot(pose)
        o = rvec((-13.0, 5.0))
        draw_cable(far, (fp[0] + o[0], fp[1] + o[1]), f_pad.fwd((-16.6, -23.0)), rvec((-2.6, 1.6)),
                   nodes=2, lit_nodes=lights_on, depth=1)
        np = near_pivot(pose)
        o = rvec((15.5, 15.5))
        draw_cable(near, (np[0] + o[0], np[1] + o[1]), n_pad.fwd((19.6, -15.0)), rvec((5.0, 1.0)),
                   nodes=3, lit_nodes=lights_on, depth=0)

    for cv in (far, mid, near):
        for (x, y), col in list(cv.glow.items()):
            mid.glow[(x, y)] = col

    pts = {
        "near_pivot": near_pivot(pose),
        "far_pivot": far_pivot(pose),
        "mouth": rack_mouth(pose),
        "vent": rack_vent(pose),
        "eye": head_xf(pose).fwd(EMBLEM_AT),
    }
    return far, mid, near, pts


# ==================================================================================================================
# Asymmetric Cactus-Tech Weapons (Pre-rendered every 5 degrees in 2 spin/cycle phases)
# ==================================================================================================================
def gun_scale(about=(0.0, 0.0)):
    """The form's guns are FORM_GUN times its scale (big guns, as vanilla's chunky sprites), round their own pivot; the
    shoulder and forearm plates on the near gun stay at the body's scale."""
    if not FORM:
        return Xf()
    k = FORM_GUN
    return Xf(k, 0.0, 0.0, k, about[0] * (1.0 - k), about[1] * (1.0 - k))


def gun_xf(angle, pivot=(0.0, 0.0)):
    return rooted(Xf.pose(-angle, (0.0, 0.0), pivot).then(gun_scale()))


def render_gun_far(angle, spin, seed=301):
    """Far Arm: bright two-tone cactus-green & dark-olive double-rail repeater/sniper blaster
    (depth=0 because PreDraw already tints GunFar with farLit!) + hanging green-node cable."""
    cv, heat = Canvas(), Canvas()
    xf = gun_xf(angle)
    rec = (spin % 2) * 0.8

    # 1. Armored dark shoulder-forearm link + curved green shoulder trim (tucked behind chest, never protruding!)
    fore = Capsule((-1.0, -0.5), (-5.5, 1.2), 3.4)
    fi = cv.part(xf, fore, "steel", cyl((-3.2, -3.0), (-3.2, 3.0), 3.4, lo=1, hi=3, snap=45), seed=seed)
    if not FORM:
        stroke(cv, [P(*xf.fwd((-2.4, -1.6))), P(*xf.fwd((-5.2, 0.2)))], FE[5], glow=True, inside=fi)

    # 2. Dark olive-charcoal central barrel channel & receiver chassis
    core = Poly([(-31.2 + rec, -2.0), (2.6, -2.0), (3.6, 4.4), (-14.5, 4.4), (-15.8, 6.2), (-23.8, 6.2),
                 (-24.8, 4.4), (-31.2 + rec, 4.4)])
    ci = cv.part(xf, core, "olive", face((-0.3, -0.7, 0.65), lo=0, hi=2, gain=1.2, ramp_len=6, snap=45), seed=seed + 1)

    # 3. Rear circular drum sight: bright cactus-green outer ring with dark center pin (Reference 1 x=48..54, y=94..101!)
    sight = Ellipse(-7.0, -3.2, 3.0, 3.0)
    si = cv.part(xf, sight, "cactus", dome(-7.6, -3.8, 3.4, lo=2, hi=4, snap=45), seed=seed + 2)
    for sdx, sdy in ((0, 0), (-0.6, 0)):
        sq = P(*xf.fwd((-7.0 + sdx, -3.2 + sdy)))
        if sq in si:
            cv.put(sq[0], sq[1], OL[0])

    # 4. Crisp two-tier bright cactus-green upper barrel rail + raised front iron sight post!
    rail = Union(
        Poly([(-31.2 + rec, -2.8), (-8.4, -2.8), (-9.4, 0.8), (-31.2 + rec, 0.8)]),
        box(-31.0 + rec, -4.4, -28.6 + rec, -2.2),
    )
    ri = cv.part(xf, rail, "cactus", face((-0.4, -0.75, 0.52), lo=3, hi=4, gain=1.2, ramp_len=5, snap=45), seed=seed + 3)
    # Top specular cactus highlight + stepped mid-barrel receiver notch
    stroke(cv, [P(*xf.fwd((-28.0 + rec, -2.4))), P(*xf.fwd((-9.2, -2.4)))], FR[6], inside=ri)
    if not FORM:
        stroke(cv, [P(*xf.fwd((-22.0, -2.6))), P(*xf.fwd((-20.4, 0.4))), P(*xf.fwd((-9.6, 0.4)))], OL[0], inside=ri | ci)

    # 5. Bright cactus-green lower handguard pods (front lug, mid handguard block, rear receiver pod)
    pod_front = Poly([(-30.8 + rec, 2.2), (-27.0 + rec, 2.2), (-27.8 + rec, 4.8), (-30.4 + rec, 4.8)])
    pod_mid = Poly([(-23.6, 2.8), (-15.6, 2.8), (-15.6, 5.8), (-22.6, 5.8)])
    pod_rear = Poly([(-13.4, 1.4), (3.4, 1.4), (3.8, 4.8), (-13.4, 4.8)])
    for idx_p, pod in enumerate((pod_front, pod_mid, pod_rear)):
        cv.part(xf, pod, "cactus", face((-0.35, -0.65, 0.67), lo=2, hi=4, gain=1.25, ramp_len=5, snap=45),
                seed=seed + 4 + idx_p)

    stroke(cv, [P(*xf.fwd((-12.4, 4.2))), P(*xf.fwd((2.4, 4.2)))], FE[5], glow=True)

    # Dark recessed muzzle bore slot at front left
    for xx in (-29.8 + rec, -28.8 + rec):
        q = P(*xf.fwd((xx, 0.0)))
        if q in ci or q in ri:
            cv.put(q[0], q[1], OL[0])

    # Barrel overheat glow map
    for xx in range(-30, -9, 2):
        q = P(*xf.fwd((xx + 0.5, 0.8)))
        if q in ci or q in ri:
            heat.put(q[0], q[1], EM[3] if xx < -22 else EM[2])

    if FORM:
        form_outline(cv)
    finish(cv)
    # Hanging short cable loop under receiver with glowing green node (post-finish so 1px cable stays unbroken!)
    draw_cable(cv, xf.fwd((-15.5, 5.4)), xf.fwd((-5.5, 5.0)), xf.vec((-0.5, 4.2)), nodes=1, lit_nodes=True, depth=0)
    glow = Canvas()
    for (x, y), col in cv.glow.items():
        glow.put(x, y, col)
    return cv, glow, heat, xf.fwd((-32.4, 0.4))


NEAR_REST = (11.5, -43.5)                   # near_pivot(Pose()) in rig space


def NB(x, y):
    """A rig point at the rest pose in the near forearm plates' space (bxf)."""
    return (x - NEAR_REST[0], y - NEAR_REST[1])


def NS(x, y):
    """A rig point at the rest pose in the near shoulder's space (pxf: the near pivot, 1.5 px up)."""
    return (x - NEAR_REST[0], y - NEAR_REST[1] + 1.5)


def NBP(*pts):
    return Poly([NB(x, y) for (x, y) in pts])


def NSP(*pts):
    return Poly([NS(x, y) for (x, y) in pts])


NEAR_GRIP = (1.0, 10.5)


def render_gun_near(angle, spin, seed=401):
    """Near Arm: cohesive two-lobe juggernaut silver pauldron with glowing green circuit seams + massive 4-barrel rotary
    cactus-green Gatling cannon with large oval 3/4-front 4-bore muzzle drum (`+` at spin 0 -> `x` at spin 1)!"""
    cv, heat = Canvas(), Canvas()
    xf = rooted(Xf.pose(-angle, NEAR_GRIP, (0.0, 0.0)).then(gun_scale((NEAR_GRIP[0], 2.2))))   # grows from its top

    # 2. Massive Cactus-Green & Dark-Olive 4-Barrel Rotary Gatling Housing (Reference 1 x=74..144, y=97..130)
    #    Dark olive-charcoal central mechanical core
    housing = Poly([(-11.8, 2.4), (15.4, 3.2), (18.2, 6.8), (18.0, 13.6), (15.0, 16.4), (-11.8, 16.4)])
    hin = cv.part(xf, housing, "olive", face((-0.3, -0.7, 0.65), lo=0, hi=1, gain=1.1, ramp_len=6, snap=45),
                  seed=seed + 3, shadow=(1, 1))

    #    Bold bright cactus-green upper barrel cowl + central green barrel rib (matching Reference 1!)
    top_cowl = Poly([(-11.2, 2.2), (2.2, 2.2), (3.8, 3.8), (15.6, 3.8), (17.6, 7.8), (9.0, 7.8), (7.5, 9.2),
                     (-11.2, 9.2)])
    tci = cv.part(xf, top_cowl, "cactus",
                  face((-0.4, -0.75, 0.52), lo=3, hi=4, gain=1.25, ramp_len=5, snap=45),
                  seed=seed + 4)
    stroke(cv, [P(*xf.fwd((-10.4, 3.0))), P(*xf.fwd((1.6, 3.0)))], FR[6], inside=tci)
    if not FORM:
        stroke(cv, [P(*xf.fwd((-10.4, 6.2))), P(*xf.fwd((7.4, 6.2)))], OL[0], inside=tci)
        stroke(cv, [P(*xf.fwd((-10.4, 7.2))), P(*xf.fwd((7.0, 7.2)))], CA[3], inside=tci)

    #    Bold bright cactus-green lower armor cowls (front pod & wide rear cowling!)
    bot_front = Poly([(-6.8, 12.4), (0.2, 12.4), (1.0, 16.0), (-6.8, 16.0)])
    bot_rear = Poly([(4.2, 11.2), (17.2, 11.2), (15.2, 16.0), (3.2, 16.0)])
    bfi = cv.part(xf, bot_front, "cactus", face((-0.3, -0.6, 0.72), lo=3, hi=4, ramp_len=5, snap=45), seed=seed + 5)
    bri = cv.part(xf, bot_rear, "cactus", face((-0.3, -0.6, 0.72), lo=3, hi=4, ramp_len=5, snap=45), seed=seed + 6)
    stroke(cv, [P(*xf.fwd((5.0, 12.2))), P(*xf.fwd((16.4, 12.2)))], FR[6], inside=bri)

    #    Glowing lime-green horizontal power-cell bar near rear elbow!
    stroke(cv, [P(*xf.fwd((12.2, 9.6))), P(*xf.fwd((16.4, 9.6)))], FE[6], glow=True, inside=hin)

    # The near arm over the minigun (0.64.3): a dark frame under two angular vambrace plates, each folding from a lit
    # top facet to a darker front one and traced along its top edge by the reference's lime circuit.
    bxf = rooted(Xf.pose(-angle * 0.55, (0.0, 0.0), (0.0, 0.0)))
    under = NBP((1.0, -38.8), (4.2, -44.0), (14.0, -45.4), (25.2, -44.4), (26.4, -39.6), (4.0, -38.2))
    cv.part(bxf, under, "steel", face((0.0, -0.3, 0.95), lo=1, hi=2, ramp_len=9, fixed=True), seed=seed + 1)
    pa = NBP((-0.6, -38.6), (-0.4, -41.6), (2.4, -45.2), (6.6, -47.0), (12.8, -47.2), (15.6, -44.4), (15.8, -39.0),
             (14.6, -38.4))
    ka = plate(cv, bxf, pa, (-0.3, 0.15, 0.94), 4, 5, seed + 2)
    facet(cv, bxf, NBP((-1.0, -41.8), (2.0, -45.6), (6.6, -47.6), (13.0, -47.6), (16.2, -44.4), (16.2, -43.4),
                       (-1.0, -43.4)), (-0.3, -0.6, 0.74), 6, 7, seed + 3, ka)
    pb = NBP((12.2, -38.8), (12.8, -42.4), (15.4, -45.8), (22.6, -46.4), (26.0, -44.2), (27.0, -40.6), (26.2, -38.2))
    kb = plate(cv, bxf, pb, (-0.15, 0.15, 0.97), 4, 5, seed + 4)
    facet(cv, bxf, NBP((12.0, -43.0), (15.0, -46.4), (22.8, -47.0), (26.6, -44.4), (27.4, -43.0)), (-0.2, -0.6, 0.77),
          6, 7, seed + 5, kb)
    facet(cv, bxf, NBP((25.0, -46.0), (28.0, -46.0), (28.0, -37.0), (25.0, -37.0)), (0.7, 0.0, 0.7), 3, 4, seed + 6, kb)
    brushed(cv, bxf, ka | kb, seed + 7, density=0.12, snap=True)
    if not FORM:
        groove(cv, bxf, NB(3.4, -41.4), NB(12.6, -41.4), ka, dark=2, lip=6)
        groove(cv, bxf, NB(15.2, -41.0), NB(23.6, -41.0), kb, dark=2, lip=6)
        stroke(cv, [P(*bxf.fwd(NB(0.4, -41.4))), P(*bxf.fwd(NB(3.0, -44.8))), P(*bxf.fwd(NB(6.8, -46.4))),
                    P(*bxf.fwd(NB(12.4, -46.6))), P(*bxf.fwd(NB(14.8, -44.2)))], FE[6], glow=True, inside=ka)
        stroke(cv, [P(*bxf.fwd(NB(13.4, -42.2))), P(*bxf.fwd(NB(15.8, -45.2))), P(*bxf.fwd(NB(22.4, -45.8))),
                    P(*bxf.fwd(NB(25.4, -43.8)))], FE[5], glow=True, inside=kb)

    # 3. Large 3/4-Front Oval Cactus-Green 4-Bore Rotary Muzzle Drum (`10 x 16` art px, crisp outline & 4 inset bores!)
    drum_cx, drum_cy = -12.0, 9.2
    drum = Ellipse(drum_cx, drum_cy, 4.2, 7.2)
    di = cv.part(xf, drum, "cactus",
                 dome(drum_cx - 1.6, drum_cy - 3.0, 9.2, lo=3, hi=4, gain=1.20, bias=0.12, snap=45, bevel=True),
                 outline=True, seed=seed + 7, shadow=(1, 1))
    #    4 distinct 2x2 dark circular gun bores with clean cactus-green margin all around: '+' at spin=0, 'x' at spin=1!
    if spin % 2 == 0:
        bore_offs = ((-0.3, -3.7), (-2.1, -0.4), (1.4, -0.4), (-0.3, 2.9))
    else:
        bore_offs = ((-1.7, -2.6), (1.1, -2.6), (-1.7, 1.9), (1.1, 1.9))
    for bdx, bdy in bore_offs:
        bx, by = xf.fwd((drum_cx + bdx, drum_cy + bdy))
        ix, iy = int(math.floor(bx)), int(math.floor(by))
        for ox_, oy_ in (((0, 0),) if FORM else ((0, 0), (1, 0), (0, 1), (1, 1))):
            q = (ix + ox_, iy + oy_)
            if q in di:
                cv.put(q[0], q[1], OL[0])
                heat.put(q[0], q[1], EM[3] if (ox_ == 0 and oy_ == 0) else EM[2])

    for xx in range(-10, 7, 2):
        q = P(*xf.fwd((xx + 0.5, 9.2)))
        if q in hin or q in tci:
            heat.put(q[0], q[1], EM[2])

    # 4. The near shoulder (0.64.3): a faceted cap with a vent over two lames and a dark joint, the lowest lame trimmed in
    #    lime along its bottom; it turns a quarter as far as the gun.
    pxf = rooted(Xf.pose(-angle * 0.24, (0.0, 0.0), (0.0, -1.5)))
    cv.part(pxf, Capsule(NS(12.4, -46.6), NS(24.6, -46.6), 2.2), "steel",
            face((0.0, 0.2, 0.98), lo=1, hi=2, ramp_len=9, fixed=True), seed=seed + 8)
    l2 = NSP((10.8, -48.8), (11.8, -50.0), (24.8, -49.8), (26.8, -47.8), (26.0, -45.4), (19.0, -46.0), (12.2, -47.0))
    j2 = set() if FORM else plate(cv, pxf, l2, (-0.35, 0.3, 0.89), 4, 5, seed + 9)
    l1 = NSP((10.0, -51.8), (11.0, -53.2), (25.4, -53.0), (27.6, -50.4), (26.8, -47.6), (19.0, -48.4), (11.0, -49.4))
    j1 = plate(cv, pxf, l1, (-0.4, 0.05, 0.92), 2, 3, seed + 10, ramp="cactus")
    cap = NSP((9.0, -55.0), (10.8, -57.8), (13.8, -59.0), (22.8, -59.0), (26.2, -57.4), (28.2, -53.4), (27.4, -50.8),
              (19.0, -51.6), (10.2, -52.4))
    jc = plate(cv, pxf, cap, (-0.4, 0.0, 0.92), 5, 6, seed + 11)
    facet(cv, pxf, NSP((8.8, -55.6), (10.8, -57.8), (13.8, -59.0), (22.8, -59.0), (26.0, -57.6), (27.0, -55.6)),
          (-0.3, -0.65, 0.7), 7, 8, seed + 12, jc)
    brushed(cv, pxf, jc | j2, seed + 13, density=0.12, snap=True)
    if not FORM:
        ridge(cv, pxf, [NS(9.8, -55.8), NS(26.8, -55.8)], jc, col=ST[6], glint=ST[8], glint_len=2)
        for x in (15.4, 17.4, 19.4, 21.4):
            groove(cv, pxf, NS(x, -54.8), NS(x, -52.6), jc, dark=1, lip=6)
    gl = FE[5]
    stroke(cv, [P(*pxf.fwd(NS(12.6, -47.6))), P(*pxf.fwd(NS(19.0, -46.8))), P(*pxf.fwd(NS(25.6, -46.2)))], gl,
           glow=True, inside=j2)

    if FORM:
        form_outline(cv)
    finish(cv)
    stud(cv, pxf, NS(11.0, -54.4), jc)
    stud(cv, pxf, NS(24.6, -54.4), jc)
    if not FORM:
        stud(cv, pxf, NS(11.8, -51.6), j1, "copper")
        stud(cv, pxf, NS(24.8, -51.2), j1, "copper")
        stud(cv, bxf, NB(9.6, -43.6), ka)
    stud(cv, bxf, NB(20.6, -43.2), kb)
    draw_cable(cv, xf.fwd((15.6, 14.6)), xf.fwd((9.4, 16.2)), xf.vec((4.4, 3.8)), nodes=2, lit_nodes=True, depth=0)
    glow = Canvas()
    for (x, y), col in cv.glow.items():
        glow.put(x, y, col)
    return cv, glow, heat, xf.fwd((-16.8, 9.2))


# ==================================================================================================================
# Towering Saguaro Cactus ICBM Missile (`Mechactus_Nuke` on back rack & `MechactusMissile` in flight)
# ==================================================================================================================
# Fixed deterministic part-space thorn/prickle coordinates across the full 64-art-px Saguaro Cactus Missile (Reference 2!)
MISSILE_PRICKLES = (
    # Pointed ogive nosecone thorns (`y = -48 .. -35`)
    (-0.4, -47.0), (0.8, -44.2), (-1.4, -42.0), (1.2, -40.2), (-0.5, -38.4), (-2.4, -36.6), (2.2, -36.0),
    # Tall cylindrical fuselage thorns (`y = -32 .. +7`)
    (-2.8, -31.2), (1.8, -29.8), (-1.0, -26.8), (2.8, -25.0), (-3.6, -22.5), (0.6, -20.8),
    (-2.2, -17.8), (2.4, -16.2), (-0.6, -13.6), (-3.4, -11.0), (1.8, -9.4), (-1.4, -6.8),
    (2.6, -4.6), (-2.8, -2.0), (0.8, 0.4), (-1.8, 3.0), (1.6, 5.2), (-3.0, 7.2),
    # Upper-right Saguaro arm thorns (`x = +8..+13, y = -27..-13`)
    (10.8, -26.0), (12.4, -23.0), (10.2, -19.8), (12.2, -16.5), (8.4, -14.2),
    # Lower-left Saguaro arm thorns (`x = -13..-8, y = -16..-3`)
    (-12.2, -15.2), (-10.2, -12.4), (-12.4, -9.0), (-10.0, -5.8), (-7.8, -4.2),
)


# The form's fins (0.64.4): the boss's swept fins are 2 px thin and leave lone tip pixels at half scale; these keep
# 2 form px of fin down to their tips.
FORM_FIN = [(-5.6, 0.4), (-13.4, 9.0), (-13.4, 12.2), (-9.4, 12.2), (-5.4, 10.0), (-3.0, 10.0), (-3.0, 0.4)]


def render_nuke(lean, full_fins=False, seed=501):
    """Exact Terraria-styled Saguaro Cactus ICBM Missile matching Reference 1 & Reference 2 (`62 x 128` game px!):
      - Sleek pointed ogive conical warhead (`y = -52.5 .. -34.0`) + tall cylindrical fuselage (`y = -34.0 .. +9.2`) +
        flared swept delta tail fins (`y = +2.5 .. +11.2`) unified into one seamless cactus-green hull;
      - Secondary rear delta fins peeking above the foreground fins (`y = +4.2 .. +8.4`);
      - Thick higher-right (`y = -29 .. -13`) & lower-left (`y = -18 .. -3`) Saguaro cactus arms;
      - Post-finish curved dark warhead seam, diagonal fin-root creases, and subtle organic cactus prickle speckles!
    """
    cv = Canvas()
    xf = rooted(Xf.pose(RACK_ANGLE + lean, (0.0, 0.0), (0.0, 0.0)))

    # 1. Secondary (rear) swept cactus tail fins peeking behind the main delta fins (Reference 2 y=118..126!)
    sec_fin_l = Poly([(-5.8, 3.8), (-12.4, 7.0), (-12.0, 8.4), (-5.8, 8.2)])
    sec_fin_r = Poly([(5.8, 3.8), (12.4, 7.0), (12.0, 8.4), (5.8, 8.2)])
    if not FORM:                            # at half scale the rear fins are a line of outline under the front ones
        cv.part(xf, sec_fin_l, "cactus", face((-0.6, -0.5, 0.62), lo=3, hi=4, ramp_len=5, fixed=True), seed=seed + 1)
        cv.part(xf, sec_fin_r, "olive", face((0.5, -0.5, 0.70), lo=1, hi=2, ramp_len=6, fixed=True), seed=seed + 2)

    # 2. Thick Asymmetric Saguaro Cactus Arms (`radius = 3.2`, higher right & lower left matching Reference 2!)
    arm_r = Union(
        Capsule((4.8, -14.2), (11.6, -14.5), 3.1),
        Capsule((11.8, -14.8), (11.8, -28.2), 3.2),
    )
    arm_l = Union(
        Capsule((-4.8, -3.8), (-11.6, -4.1), 3.0),
        Capsule((-11.8, -4.4), (-11.8, -17.2), 3.1),
    )
    ari = cv.part(xf, arm_r, "cactus",
                  cyl((11.8, -30.0), (11.8, -11.0), 3.3, lo=1, hi=4, gain=1.25, bias=-0.10, fixed=True, dither=0.05),
                  seed=seed + 3)
    ali = cv.part(xf, arm_l, "cactus",
                  cyl((-11.8, -19.0), (-11.8, -1.0), 3.2, lo=1, hi=4, gain=1.25, bias=-0.04, fixed=True, dither=0.05),
                  seed=seed + 4)

    # 3. Seamless Unified Rocket Fuselage + Pointed Ogive Warhead Cone + Flared Swept Delta Tail Skirt (Reference 2!)
    rocket_body = Union(
        # Main vertical fuselage
        box(-6.4, -34.0, 6.4, 9.2),
        # Sleek pointed ogive warhead cone (`y = -34.0` tapering smoothly to sharp tip at `y = -52.5`!)
        Poly([(-6.4, -34.0), (6.4, -34.0), (4.4, -42.0), (2.1, -48.6), (0.7, -52.2), (-0.7, -52.2), (-2.1, -48.6), (-4.4, -42.0)]),
        # Left & right swept foreground delta tail fins seamlessly flaring from the lower hull (`y = +2.4 .. +11.4`)
        Poly(FORM_FIN if FORM else [(-6.2, 2.4), (-14.2, 11.2), (-12.2, 11.2), (-6.8, 9.2), (-3.0, 9.6), (-3.0, 2.4)]),
        Poly([(-x, y) for (x, y) in FORM_FIN] if FORM else
             [(6.2, 2.4), (14.2, 11.2), (12.2, 11.2), (6.8, 9.2), (3.0, 9.6), (3.0, 2.4)]),
    )
    tin = cv.part(xf, rocket_body, "cactus",
                  cyl((0.0, -54.0), (0.0, 12.0), 6.6, lo=1, hi=4, gain=1.25, bias=-0.06, fixed=True, dither=0.05),
                  seed=seed + 5, shadow=(1, 1))

    if FORM:
        form_outline(cv)
    finish(cv)

    # 4. Post-finish hand details (never eaten by soften_orphans!):
    #    (a) Subtle pale-cactus specular highlight down the lit left edge of the ogive cone & swept left fin
    stroke(cv, [P(*xf.fwd((-0.8, -50.6))), P(*xf.fwd((-3.4, -42.2))), P(*xf.fwd((-5.2, -34.6)))], FR[7], inside=tin)
    stroke(cv, [P(*xf.fwd((-6.2, 3.8))), P(*xf.fwd((-12.6, 10.4)))], FR[6], inside=tin)

    #    (b) Short diagonal dark fin-root creases where the swept delta fins flare out of the fuselage (Reference 2!)
    stroke(cv, [P(*xf.fwd((-6.0, 3.0))), P(*xf.fwd((-4.2, 4.8)))], CA[0], inside=tin)
    stroke(cv, [P(*xf.fwd((6.0, 3.0))), P(*xf.fwd((4.2, 4.8)))], CA[0], inside=tin)

    #    (c) Full-width curved 1px dark warhead separation seam (bowing gently +1px downward across the middle!)
    seam_pts = [
        P(*xf.fwd((-5.6, -34.2))),
        P(*xf.fwd((-3.2, -33.2))),
        P(*xf.fwd((0.0, -32.9))),
        P(*xf.fwd((3.2, -33.2))),
        P(*xf.fwd((5.6, -34.2))),
    ]
    stroke(cv, seam_pts, CA[0], inside=tin)

    #    (d) Organic subtle 2px cactus prickle speckles (1 shade darker + 1 shade lighter, matching Reference 1 & 2!)
    valid = tin | ari | ali
    for px_, py_ in MISSILE_PRICKLES:
        q_dark = P(*xf.fwd((px_, py_)))
        q_lit = P(*xf.fwd((px_ - 0.9, py_ - 0.4)))
        if q_dark in valid:
            cv.darken(q_dark[0], q_dark[1], 1)
        if q_lit in valid and q_lit != q_dark:
            lighten(cv, q_lit[0], q_lit[1], 1, top=4)
            if px_ < 0.5 and cv.px.get(q_lit) == CA[4]:
                cv.px[q_lit] = FR[7]

    return cv


# ==================================================================================================================
# Raster & Packing Helpers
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


# ==================================================================================================================
# Reworked Animations (including faster, smoother 9-frame Intro & 10-frame Death!)
# ==================================================================================================================
WALK_ADVANCE = (1, 1, 1, 1, 1, 1, 1, 1, 0, 0) * 2
WALK_TICKS = (2, 2, 2, 2, 2, 2, 2, 2, 4, 4) * 2


def walk_poses():
    """20-frame root-motion shuffle walk matching the new gunfighter stance (far foot around -8, near foot around +11)."""
    out = []
    lifts = [1, 2, 3, 4, 4, 3, 2, 1, 0, 0]
    hips = [-21, -21, -20, -20, -20, -20, -21, -21, -21, -21]
    ups = [(0, 0)] * 8 + [(-1, 1), (0, 0)]
    # Step A: far (lead) foot swings forward -4 -> -12 while near (rear) foot slides back +5 -> +13
    for k in range(10):
        sw = -4 - min(8, k + 1)
        st = 5 + min(8, k + 1)
        out.append(Pose(hip=(1, hips[k]), nf=(st, 0, 0), ff=(sw, lifts[k], 0), up=ups[k]))
    # Step B: near (rear) foot swings forward +13 -> +5 while far (lead) foot slides back -12 -> -4
    for k in range(10):
        sw = 13 - min(8, k + 1)
        st = -12 + min(8, k + 1)
        out.append(Pose(hip=(1, hips[k]), nf=(sw, lifts[k], 0), ff=(st, 0, 0), up=ups[k]))
    return out


def intro_poses():
    """(0.64.3: the hips move by whole pixels, on the rest pose's half-pixel row, so the hip block's ribs and the plates'
    texture are carried, not re-sampled, from frame to frame; check_flicker.)
    9 dedicated Intro frames (faster 108-tick / 1.8s starting cinematic: meteor drop -> 2-frame crater impact squat ->
    4-frame smooth monotonic hydraulic piston rise -> 2-frame visor ignition & cowboy hat tip ready!)."""
    return [
        # 0: Meteor drop through sky (eyes off, limbs tucked, cowboy hat pressed up by wind)
        Pose(hip=(2, -22.5), lean=-3, nf=(8.5, 4, -10), ff=(-6.5, 5, 8), head=(0, -1), hat_tilt=6, hat_off=(0, -1), eye=0),
        # 1..2: Crater impact slam & deep compression hold (hat slams low, monotonic start of rise)
        Pose(hip=(1, -13.5), lean=16, nf=(11.8, 0, 0), ff=(-9.8, 0, 0), up=(-1, 2), head=(0, 2), hat_tilt=-8, hat_off=(-1, 1), eye=0),
        Pose(hip=(1, -14.5), lean=14, nf=(11.6, 0, 0), ff=(-9.5, 0, 0), up=(-1, 2), head=(0, 2), hat_tilt=-6, hat_off=(-1, 1), eye=0),
        # 3..6: Smooth 4-stage monotonic hydraulic rise (pistons extend smoothly, torso straightens)
        Pose(hip=(1, -15.5), lean=11, nf=(11.3, 0, 0), ff=(-9.1, 0, 0), up=(0, 1), head=(0, 1), hat_tilt=-4, eye=0),
        Pose(hip=(2, -17.5), lean=7,  nf=(11.0, 0, 0), ff=(-8.7, 0, 0), up=(0, 1), head=(0, 1), hat_tilt=-1, eye=0),
        Pose(hip=(2, -19.5), lean=4,  nf=(10.7, 0, 0), ff=(-8.3, 0, 0), up=(0, 0), head=(0, 0), hat_tilt=1,  eye=0),
        Pose(hip=(2, -20.5), lean=2,  nf=(10.4, 0, 0), ff=(-8.0, 0, 0), up=(0, 0), head=(0, 0), hat_tilt=3,  eye=0),
        # 7..8: Cactus visor & circuits IGNITE ON! Smooth monotonic settle into exact Idle pose!
        Pose(hip=(2, -21.5), lean=1,  nf=(10.3, 0, 0), ff=(-7.9, 0, 0), up=(0, 0), head=(0, 0), hat_tilt=4,  eye=1),
        Pose(hip=(2.0, -21.5), lean=0,  nf=(10.2, 0, 0), ff=(-7.8, 0, 0), up=(0, 0), head=(0, 0), hat_tilt=5,  eye=1),
    ]


def death_poses():
    """10 dedicated Death frames (faster 118-tick / 2.0s death cinematic: 6 progressive monotonic hydraulic buckling frames
    before the back Saguaro missile detonates at tick 64, then 3 forward-collapse frames into the smoking Wreck!)."""
    return [
        # 0..5: Progressive monotonic hydraulic overload & buckling (runtime PreDraw handles circuit sputter/flicker!)
        Pose(hip=(2, -20.5), lean=3,  nf=(10.4, 0, 0),  ff=(-8.0, 0, 0),   up=(0, 0), head=(0, 0), hat_tilt=2,   eye=1),
        Pose(hip=(2, -19.5), lean=7,  nf=(10.6, 0, 3),  ff=(-8.2, 0, 0),   up=(0, 1), head=(0, 1), hat_tilt=-2,  eye=1),
        Pose(hip=(2, -17.5), lean=12, nf=(10.8, 0, 6),  ff=(-8.4, 0, -2),  up=(0, 1), head=(0, 1), hat_tilt=-6,  eye=1),
        Pose(hip=(1, -16.5), lean=17, nf=(11.0, 0, 10), ff=(-8.5, 0, -4),  up=(0, 1), head=(0, 2), hat_tilt=-10, eye=1),
        Pose(hip=(1, -15.5), lean=21, nf=(11.2, 0, 13), ff=(-8.6, 0, -6),  up=(0, 2), head=(0, 2), hat_tilt=-14, eye=1),
        Pose(hip=(1, -13.5), lean=25, nf=(11.3, 0, 16), ff=(-8.7, 0, -8),  up=(0, 2), head=(0, 2), hat_tilt=-17, eye=1),
        # 6..8: Back-missile detonation -> lights blow out -> pitching forward -> slamming into desert sand!
        Pose(hip=(0, -12.5), lean=30, nf=(11.5, 0, 19), ff=(-8.8, 0, -11), up=(0, 2), head=(0, 2), hat_tilt=-21, hat_off=(-1, 0), eye=0),
        Pose(hip=(0, -11.5), lean=35, nf=(11.7, 0, 22), ff=(-8.9, 0, -14), up=(0, 2), head=(0, 2), hat_tilt=-25, hat_off=(-2, 1), eye=0),
        Pose(hip=(0, -10.5), lean=39, nf=(11.8, 0, 24), ff=(-9.0, 0, -16), up=(0, 2), head=(0, 2), hat_tilt=-28, hat_off=(-2, 1), eye=0, lying=1),
        # 9: Final smoking Wreck (settled low, hat crooked, visor dark, whole guns resting flat on the desert sand!)
        Pose(hip=(0, -9.5),  lean=42, nf=(12.0, 0, 26), ff=(-9.0, 0, -18), up=(0, 2), head=(0, 3), hat_tilt=-30, hat_off=(-2, 2), eye=0, lying=1),
    ]


def frame_list():
    seqs = []
    seqs.append(("Idle", [
        Pose(),
        Pose(up=(0, 1)),
        Pose(up=(0, 1), head=(0, 1)),
        Pose(up=(0, 0), head=(0, 0)),
    ]))
    seqs.append(("Walk", walk_poses()))
    seqs.append(("BraceIn", [Pose(hip=(1, -18), lean=7, nf=(12, 0, 0), ff=(-11, 1, -6), up=(-1, 0))]))
    seqs.append(("Brace", [
        Pose(hip=(1, -19), lean=5, nf=(13, 0, 0), ff=(-12, 0, 0), up=(-1, 0)),
        Pose(hip=(2, -19), lean=5, nf=(13, 0, 0), ff=(-12, 0, 0), up=(-1, 0)),
    ]))
    seqs.append(("Vent", [
        Pose(hip=(1, -20), lean=4, nf=(11, 0, 0), ff=(-9, 0, 0), up=(0, 1), head=(0, 1), hat_tilt=-3),
        Pose(hip=(1, -20), lean=6, nf=(11, 0, 0), ff=(-9, 0, 0), up=(0, 2), head=(0, 1), hat_tilt=-5),
        Pose(hip=(1, -20), lean=6, nf=(11, 0, 0), ff=(-9, 0, 0), up=(0, 2), head=(0, 2), hat_tilt=-5),
        Pose(hip=(1, -20), lean=4, nf=(11, 0, 0), ff=(-9, 0, 0), up=(0, 1), head=(0, 2), hat_tilt=-3),
    ]))
    seqs.append(("Crouch", [
        Pose(hip=(1, -15), lean=11, nf=(12, 0, 0), ff=(-10, 0, 0), up=(0, 1)),
        Pose(hip=(1, -18), lean=6,  nf=(11, 0, 0), ff=(-9, 0, 0)),
    ]))
    seqs.append(("Air", [
        Pose(hip=(1, -22), lean=4,  nf=(8, 5, 10), ff=(-7, 6, -14), hat_tilt=-3),
        Pose(hip=(1, -23), lean=-2, nf=(9, 1, 8),  ff=(-8, 1, -8),  hat_tilt=4),
    ]))
    seqs.append(("DashCharge", [
        Pose(hip=(2, -18), lean=-6, nf=(12, 0, 0), ff=(-11, 0, 0)),
        Pose(hip=(3, -18), lean=-6, nf=(12, 0, 0), ff=(-11, 0, 0)),
    ]))
    seqs.append(("Ram", [
        Pose(hip=(0, -19), lean=16, nf=(13, 2, 20), ff=(-12, 0, 0), hat_tilt=-4, jets=1),
        Pose(hip=(0, -19), lean=16, nf=(13, 2, 20), ff=(-12, 0, 0), hat_tilt=-4, jets=2),
    ]))
    seqs.append(("Brake", [Pose(hip=(2, -18), lean=-10, nf=(10, 0, 0), ff=(-13, 0, -12), hat_tilt=5)]))
    seqs.append(("Hover", [
        Pose(hip=(1, -23), lean=2, nf=(8, 1, -16), ff=(-7, 1, -20), rockets=1),
        Pose(hip=(1, -23), lean=2, nf=(8, 1, -16), ff=(-7, 1, -20), rockets=2),
    ]))
    seqs.append(("Stun", [
        Pose(hip=(1, -16), lean=13, nf=(11, 0, 0), ff=(-9, 0, 0), up=(0, 1), head=(0, 2), hat_tilt=-6),
        Pose(hip=(1, -16), lean=13, nf=(11, 0, 0), ff=(-9, 0, 0), up=(0, 1), head=(0, 3), hat_tilt=-8),
    ]))
    seqs.append(("Intro", intro_poses()))
    seqs.append(("Death", death_poses()))
    return seqs


REST_AIM = {
    "Idle": (0, 0),
    "Walk": (3, 4),
    "BraceIn": (5, 6),
    "Brace": (0, 0),
    "Vent": (48, 36),
    "Crouch": (14, 16),
    "Air": (-10, 0),
    "DashCharge": (10, 14),
    "Ram": (-4, -2),
    "Brake": (18, 22),
    "Hover": (12, 14),
    "Stun": (46, 38),
    "Intro": [(-15, -5), (32, 28), (28, 24), (22, 18), (15, 12), (8, 6), (4, 3), (-3, -2), (0, 0)],
    "Death": [(-8, -4), (12, 10), (24, 20), (36, 28), (46, 36), (54, 42), (28, 22), (18, 12), (4, -6), (2, -10)],
}


def rest_aim_for(name, sub_idx):
    val = REST_AIM[name]
    if isinstance(val, list):
        return val[min(sub_idx, len(val) - 1)]
    return val


def draw_flames(glow, x, y, frame):
    length = 4 if frame == 1 else 6
    for k in range(length):
        col = IV[5] if k == 0 else (EM[3] if k == 1 else (EM[2] if k < length - 1 else EM[1]))
        glow.put_glow(int(x), int(y + k), col)
        if k < length - 2:
            glow.put_glow(int(x) - 1, int(y + k), EM[3] if k == 0 else EM[2])
            glow.put_glow(int(x) + 1, int(y + k), EM[2])


def render_frame(pose, name, sub_idx=0):
    far, mid, near, pts = render_body(pose)
    if pose.rockets:
        for spec, foot in ((NEAR_LEG, pose.nf), (FAR_LEG, pose.ff)):
            gx, gy = foot_ground(spec, foot)
            draw_flames(mid, gx - 0.5, gy + 1, pose.rockets)
    if pose.jets:
        vx, vy = pts["vent"]
        length = 5 + pose.jets * 2
        for k in range(length):
            col = FE[6] if k == 0 else (SM[3] if k < 3 else (SM[2] if k < length - 2 else SM[1]))
            mid.put_glow(int(round(vx)) + k, int(round(vy)) + k // 3, col)
            if 0 < k < length - 2:
                mid.put_glow(int(round(vx)) + k, int(round(vy)) + k // 3 + 1, SM[1] if k > 3 else SM[2])
    if pose.lying:
        fa, na = rest_aim_for(name, sub_idx)
        fg, _, _, _ = render_gun_far(fa, 0)
        ng, _, _, _ = render_gun_near(na, 0)
        for cv, piv in ((fg, pts["far_pivot"]), (ng, pts["near_pivot"])):
            dx, dy = int(round(piv[0])), int(round(piv[1]))
            for (x, y), col in cv.px.items():
                if y + dy <= 1:
                    mid.put(x + dx, y + dy, col)
    return far, mid, near, pts


def strips_of(pixels, count):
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
    if not pixels:
        return [(0, 0, 0, 0)] * count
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
    frames, starts = [], {}
    for name, poses in seqs:
        starts[name] = (len(frames), len(poses))
        for sub_idx, p in enumerate(poses):
            frames.append((name, sub_idx, p, render_frame(p, name, sub_idx)))
    allc = [c for _, _, _, (f, m, n, _) in frames for c in (f, m, n)]
    x0, y0, x1, y1 = bbox_of(allc)
    print("body bbox", x0, y0, x1, y1)
    ox, oy = -x0 + 1, -y0 + 1
    cw, ch = x1 - x0 + 3, y1 - y0 + 3
    far_cells, mid_cells, near_cells, glow_cells = [], [], [], []
    info = []
    for name, sub_idx, pose, (f, m, n, pts) in frames:
        far_cells.append(to_cell(f, cw, ch, ox, oy))
        mid_cells.append(to_cell(m, cw, ch, ox, oy))
        near_cells.append(to_cell(n, cw, ch, ox, oy))
        g = Canvas()
        for cv in (f, m, n):
            for q, col in cv.glow.items():
                g.px[q] = col
        glow_cells.append(to_cell(g, cw, ch, ox, oy))
        pix = set(f.px) | set(m.px) | set(n.px)
        info.append((name, sub_idx, pose, pts, strips_of(pix, BODY_STRIPS)))
    return dict(far=pack(far_cells, COLS), mid=pack(mid_cells, COLS), near=pack(near_cells, COLS),
                glow=pack(glow_cells, COLS), cw=cw, ch=ch, ox=ox, oy=oy, info=info, starts=starts, frames=frames)


def build_gun(kind):
    fn = render_gun_far if kind == "far" else render_gun_near
    angles = GUN_ANGLES if kind == "far" else [a for a in GUN_ANGLES if NEAR_MIN <= a <= NEAR_MAX]
    renders = [(a, sp, fn(a, sp)) for a in angles for sp in range(SPINS)]
    allc = [r[0] for _, _, r in renders] + [r[1] for _, _, r in renders] + [r[2] for _, _, r in renders]
    x0, y0, x1, y1 = bbox_of(allc)
    ox, oy = -x0 + 1, -y0 + 1
    cw, ch = x1 - x0 + 3, y1 - y0 + 3
    cols = 8
    body_cells, glow_cells, heat_cells, muzzles, strips = [], [], [], [], []
    for a, sp, (cv, glow, heat, mz) in renders:
        body_cells.append(to_cell(cv, cw, ch, ox, oy))
        glow_cells.append(to_cell(glow, cw, ch, ox, oy))
        heat_cells.append(to_cell(heat, cw, ch, ox, oy))
        if sp == 0:
            muzzles.append(mz)
            strips.append(gun_strips(set(cv.px), a, GUN_STRIPS))
    return dict(body=pack(body_cells, cols), glow=pack(glow_cells, cols), heat=pack(heat_cells, cols), cw=cw, ch=ch,
                ox=ox, oy=oy, cols=cols, angles=angles, muzzles=muzzles, strips=strips)


def build_nuke():
    cells = [to_cell(render_nuke(lean), NK_W, NK_H, NK_OX, NK_OY) for lean in NUKE_ANGLES]
    return pack(cells, len(cells))


def cs_array(name, values, per_line=24, kind="short"):
    lines = []
    for k in range(0, len(values), per_line):
        lines.append("\t\t\t" + ", ".join(str(int(v)) for v in values[k:k + per_line]) + ",")
    return "\t\tpublic static readonly %s[] %s = {\n%s\n\t\t};\n" % (kind, name, "\n".join(lines))


def g2(v):
    return int(round(v * 2))


def write_rigdata(body, far, near):
    info, starts = body["info"], body["starts"]
    n = len(info)
    death_st, death_cnt = starts["Death"]
    wreck_idx = death_st + death_cnt - 1
    kneel_idx = death_st + 5

    out = []
    out.append("// <auto-generated> by art/bosses/mechactus/make_mechactus_art.py - do not edit by hand. </auto-generated>\n")
    out.append("namespace Cogpunk.Content.Bosses.Mechactus\n{\n")
    out.append("\t/// <summary>Mechactus v3's rig (game px, facing left, y down, origin on the ground under the hips): the body grid\n"
               "\t/// sheets (_Far, base, _Near, _Glow), the asymmetric rail-blaster & 4-bore rotary gatling overlays (an aim every\n"
               "\t/// GunStep degrees, two spin phases) and the upright Saguaro cactus missile on the back rack.</summary>\n")
    out.append("\tpublic static class MechactusRigData\n\t{\n")
    out.append("\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d;\n"
               % (body["cw"] * 2, body["ch"] * 2, body["ox"] * 2, body["oy"] * 2, n, COLS))
    for name, (st, cnt) in starts.items():
        out.append("\t\tpublic const int %s = %d, %sFrames = %d;\n" % (name, st, name, cnt))
    out.append("\t\tpublic const int Kneel = %d, KneelFrames = 1, Wreck = %d, WreckFrames = 1;\n" % (kneel_idx, wreck_idx))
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

    idle0 = info[starts["Idle"][0]][4]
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

    fa = [rest_aim_for(name, sub_idx)[0] for name, sub_idx, _, _, _ in info]
    na = [rest_aim_for(name, sub_idx)[1] for name, sub_idx, _, _, _ in info]
    out.append("\t\t/// <summary>Each frame's resting aims (pitch-down degrees) for the far and near guns.</summary>\n")
    out.append(cs_array("RestAimFar", fa, kind="sbyte"))
    out.append(cs_array("RestAimNear", na, kind="sbyte"))

    for key in ("near_pivot", "far_pivot", "mouth", "vent", "eye"):
        cname = {"near_pivot": "NearPivot", "far_pivot": "FarPivot", "mouth": "Nuke", "vent": "Vent", "eye": "Eye"}[key]
        out.append(cs_array(cname + "X", [g2(pts[key][0]) for _, _, _, pts, _ in info]))
        out.append(cs_array(cname + "Y", [g2(pts[key][1]) for _, _, _, pts, _ in info]))
    lean = [nuke_lean_index(pose) for _, _, pose, _, _ in info]
    out.append("\t\t/// <summary>Which pre-rendered nuke lean (0 back, 1 upright, 2 forward) each frame carries.</summary>\n")
    out.append(cs_array("NukeLean", lean, kind="byte"))
    baked = [1 if pose.lying else 0 for _, _, pose, _, _ in info]
    out.append("\t\t/// <summary>1 where the guns are part of the body frame (the wreck): no overlays then.</summary>\n")
    out.append(cs_array("GunsBaked", baked, kind="byte"))

    hit = []
    for _, _, _, _, s in info:
        for (a, b, c, d) in s:
            hit += [g2(a), g2(b), g2(c), g2(min(0, d))]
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
    with open(os.path.join(ROOT, RIGDATA), "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(out))
    print("wrote", RIGDATA)


# ==================================================================================================================
# Effects, Gores, Head Icon, and Projectiles
# ==================================================================================================================
def cloud_mask(r, k):
    lobes = [(-0.45 * r, 0.15 * r, 0.62 * r), (0.2 * r, -0.3 * r, 0.7 * r), (0.5 * r, 0.3 * r, 0.55 * r)]
    return Union(*[Ellipse(cx * (1 + 0.3 * k), cy * (1 + 0.3 * k), rr, rr * 0.9) for cx, cy, rr in lobes])


def render_smoke():
    cells = []
    W = 16
    for f in range(6):
        cv = Canvas()
        r = 3.2 + f * 0.9
        shape = cloud_mask(r, f / 5.0)
        xf = Xf.pose(0.0, (0.0, 0.0), (W / 2.0, W / 2.0))
        if f < 4:
            cv.part(xf, shape, "ivory", dome(-r * 0.3, -r * 0.4, r * 1.4, lo=2, hi=5, gain=1.3, fixed=True),
                    outline=True, seed=11 + f)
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
    """Hostile cactus-energy & amber muzzle flash, 3 frames."""
    cells = []
    W = 15
    c = W // 2
    for f in range(3):
        img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        long_, short_ = (7, 4) if f == 0 else ((5, 3) if f == 1 else (3, 1))
        for k in range(1, long_ + 1):
            col = FE[7] if k <= 1 else (EM[3] if k <= long_ // 2 + 1 else EM[2])
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                img.putpixel((c + dx * k, c + dy * k), col + (255,))
        for k in range(1, short_ + 1):
            col = FE[6] if k == 1 else EM[2]
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                img.putpixel((c + dx * k, c + dy * k), col + (255,))
        core = 1 if f < 2 else 0
        for dx in range(-core, core + 1):
            for dy in range(-core, core + 1):
                img.putpixel((c + dx, c + dy), FE[7] + (255,))
        img.putpixel((c, c), (255, 255, 255, 255))
        cells.append(img)
    return pack(cells, 1)


def render_blast():
    """Back Saguaro missile detonation blast, 6 frames."""
    cells = []
    W = 52
    c = W / 2.0
    for f in range(6):
        img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        px = img.load()
        r_out = [10, 15, 19, 22, 24, 25][f]
        width = [10, 4, 3, 2, 1, 1][f]
        for y in range(W):
            for x in range(W):
                d = math.hypot(x + 0.5 - c, y + 0.5 - c)
                if r_out - width < d <= r_out:
                    if f >= 4 and (int(math.degrees(math.atan2(y - c, x - c)) + 360) // 12) % 2 == f % 2:
                        continue
                    px[x, y] = (255, 255, 255, 255) if f < 3 else (FE[5] + (255,))
                elif d <= r_out - width and f in (1, 2):
                    n = _hash(x // 2, y // 2, 17 + f)
                    if n < (0.55 if f == 1 else 0.3):
                        px[x, y] = (EM[3] if n < 0.22 else (FE[6] if n < 0.38 else EM[2])) + (255,)
        if f == 0:
            for y in range(W):
                for x in range(W):
                    if math.hypot(x + 0.5 - c, y + 0.5 - c) <= 5:
                        px[x, y] = FE[7] + (255,)
        cells.append(img)
    return pack(cells, 1)


def render_shield():
    """Overdrive hexagon barrier in Mechactus's lime-green circuit energy."""
    W = 72
    c = W / 2.0
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    px = img.load()
    R_ = 34.5
    hexr = 5.2
    for y in range(W):
        for x in range(W):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            d = math.hypot(dx, dy)
            if d > R_:
                continue
            if d > R_ - 1.6:
                px[x, y] = (FE[6] if dy < 0 else FE[5]) + (255,)
                continue
            q = (math.sqrt(3) / 3 * dx - dy / 3) / hexr
            r = (2.0 / 3 * dy) / hexr
            xq, zq = q, r
            yq = -xq - zq
            rx, ry, rz = round(xq), round(yq), round(zq)
            edge = max(abs(rx - xq), abs(ry - yq), abs(rz - zq))
            if edge > 0.42 and (x + y) % 2 == 0:
                px[x, y] = (FE[4] if d < R_ * 0.7 else FE[5]) + (255,)
    return img


def small(cv, pad=1):
    pts = set(cv.px) | set(cv.glow)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0 = min(xs) - pad, min(ys) - pad
    w, h = max(xs) - x0 + 1 + pad, max(ys) - y0 + 1 + pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), col in cv.px.items():
        img.putpixel((x - x0, y - y0), tuple(col) + (255,))
    for (x, y), col in cv.glow.items():
        img.putpixel((x - x0, y - y0), tuple(col) + (255,))
    return img


def render_gores():
    out = {}
    # 1. Cowboy hat + silver cactus-visor helmet!
    cv = Canvas()
    draw_head(cv, Pose(), 81)
    finish(cv)
    out["Mechactus_GoreHead"] = small(cv)

    # 2. 4-bore cactus-green rotary gatling barrel drum!
    cv, _, _, _ = render_gun_near(0, 0)
    sub = Canvas()
    for (x, y), col in cv.px.items():
        if y >= 3:
            sub.px[(x, y)] = col
    out["Mechactus_GoreMinigun"] = small(sub)

    # 3. Saguaro missile conical warhead nosecone!
    nk = render_nuke(12)
    pod = Canvas()
    for (x, y), col in nk.px.items():
        if y <= -28:
            pod.px[(x, y)] = col
    out["Mechactus_GorePod"] = small(pod)

    # 4. Angled silver knee-greave + two-toed mech foot!
    cv = Canvas()
    draw_leg(cv, Pose(), NEAR_LEG, Pose().nf, 0, 91)
    finish(cv)
    out["Mechactus_GoreLeg"] = small(cv)
    return out


def render_head_icon():
    """Boss map & boss bar head icon: Mechactus's brown cowboy hat + silver helmet + glowing lime-green cactus visor!"""
    cv = Canvas()
    pose = Pose()
    draw_head(cv, pose, 81)
    finish(cv)
    return small(cv, pad=1)


def render_missile():
    """The flying Saguaro Cactus ICBM Missile (`Projectiles/MechactusMissile.png`, nose pointing UP -y, rotated along
    its parabolic trajectory in code): exact Reference 2 silhouette (`62 x 132` game px) + 2-frame roaring rocket thruster plume!"""
    cells = []
    W, H = 34, 78
    ox, oy = W // 2, 55
    base_nuke = render_nuke(0, full_fins=True)
    for f in range(2):
        cv = Canvas()
        for (x, y), col in base_nuke.px.items():
            cv.px[(x, y)] = col
        # Roaring rocket thruster flame out the nozzle below y = +10
        length = 7 if f == 0 else 10
        for k in range(length):
            y_fl = 10 + k
            core_c = (255, 255, 255) if k <= 1 else (EM[3] if k < 4 else (EM[2] if k < length - 2 else EM[1]))
            cv.px[(0, y_fl)] = core_c
            if k < length - 1:
                rim_c = EM[3] if k < 2 else (EM[2] if k < length - 3 else EM[1])
                cv.px[(-1, y_fl)] = rim_c
                cv.px[(1, y_fl)] = rim_c
            if 1 <= k <= 4:
                cv.px[(-2, y_fl)] = EM[2] if k < 3 else EM[1]
                cv.px[(2, y_fl)] = EM[2] if k < 3 else EM[1]
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for (x, y), col in cv.px.items():
            ix, iy = x + ox, y + oy
            if 0 <= ix < W and 0 <= iy < H:
                img.putpixel((ix, iy), tuple(col) + (255,))
        cells.append(img)
    return pack(cells, 1)


def render_spike():
    """Cactus thorn projectile (pointing right): green base collar, crisp ivory/lime spine shaft, needle tip."""
    img = Image.new("RGBA", (12, 5), (0, 0, 0, 0))
    rows = {
        1: [(0, CA[1]), (1, CA[3]), (2, FR[6]), (3, IV[3]), (4, IV[4]), (5, IV[4]), (6, IV[5]), (7, IV[5]), (8, IV[5])],
        2: [(0, CA[0]), (1, CA[4]), (2, FE[6]), (3, IV[5]), (4, IV[5]), (5, IV[5]), (6, IV[5]), (7, IV[5]), (8, IV[5]),
            (9, IV[5]), (10, SM[3]), (11, IV[4])],
        3: [(0, CA[0]), (1, CA[2]), (2, CA[3]), (3, IV[2]), (4, IV[3]), (5, IV[3]), (6, IV[3]), (7, IV[4]), (8, IV[3])],
    }
    for y, row in rows.items():
        for x, col in row:
            img.putpixel((x, y), col + (255,))
    img.putpixel((1, 0), CA[1] + (255,))
    img.putpixel((1, 4), CA[0] + (255,))
    return img


def render_rail_spike():
    """High-velocity pressurized rail spike from the far heavy blaster (pointing right): white-hot core in lime-ember sheath."""
    img = Image.new("RGBA", (22, 7), (0, 0, 0, 0))
    for x in range(22):
        t = x / 21.0
        if t < 0.15:
            cols = (CA[1], FE[5], CA[1])
        elif t < 0.85:
            cols = (EM[2] if x % 2 else FE[5], FE[7] if x % 3 else (255, 255, 255), EM[2] if x % 2 else FE[4])
        else:
            cols = (None, (255, 255, 255), None)
        for dy, col in zip((-1, 0, 1), cols):
            if col is not None:
                img.putpixel((x, 3 + dy), col + (255,))
        if 0.2 < t < 0.75:
            if x % 2 == 0:
                img.putpixel((x, 1), EM[3] + (255,))
            else:
                img.putpixel((x, 5), FE[4] + (255,))
    return img


def render_rolling_cactus():
    """Rolling barrel cactus bomb (4 pre-rendered 45-deg frames): ribbed cactus sphere with thorns and glowing lime core."""
    cells = []
    W = 16
    for f in range(4):
        cv = Canvas()
        ang = f * 45.0
        xf = Xf.pose(ang, (0.0, 0.0), (W / 2.0, W / 2.0))
        ball = Ellipse(0.0, 0.0, 6.6, 6.6)
        inner = cv.part(Xf.pose(0.0, (0.0, 0.0), (W / 2.0, W / 2.0)), ball, "cactus",
                        dome(-2.4, -2.4, 7.4, lo=1, hi=4, gain=1.3, fixed=True), seed=21)
        for k in (-2, -1, 0, 1, 2):
            for t_ in range(-6, 7):
                x, y = xf.fwd((k * 2.3, t_ + 0.5))
                q = P(x, y)
                if q in inner:
                    cv.darken(q[0], q[1], 1)
        for a in range(0, 360, 45):
            x, y = xf.fwd((7.4 * math.cos(math.radians(a)), 7.4 * math.sin(math.radians(a))))
            put(cv, x, y, IV[5] if a in (0, 90, 135, 180, 225) else FR[7])
        bx, by = xf.fwd((0.0, -3.8))
        for dx, dy, col in ((0, 0, FE[7]), (-1, 0, FE[5]), (1, 0, FE[5]), (0, -1, FE[6]), (0, 1, FE[4])):
            put(cv, bx + dx, by + dy, col)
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
# Mechactus Core Artifact Form: the Mechactus at half scale, drawn from the boss's own parts (0.64.4), + icons + the
# form's mini cactus missile
# ==================================================================================================================
FORM_RIGDATA = OUT_BOSS + "Form/MechactusFormRigData.cs"
FORM_AIMS = list(range(-90, 61, 10))
FS = 0.5                                    # the form's scale: half the boss
FORM_OFF = (0.0, 0.25)                      # at this scale the soles fill row 0: 1 art px (2 game px) into the ground
# The form's own poses (0.64.4), not picks from the boss's walk: the upper body moves by whole pixels at half scale (an
# odd boss pixel is half a form pixel and would re-sample the plates every frame, check_flicker), and nothing leans, so
# the gun overlay, drawn at one pivot and carried by GunDY, stays on the shoulders.
FORM_POSES = [
    ("Idle", Pose()),                       # a breath in a wave: the head dips, the body follows, the head rises,
    ("Idle", Pose(head=(0, 2))),            # the body rises (a 2-frame bob flips every edge the body slides over and
    ("Idle", Pose(up=(0, 2), head=(0, 2))), # back, check_flicker; this one flashes no pixel)
    ("Idle", Pose(up=(0, 2))),
    ("Walk", Pose(ff=(-6, 2, 0), nf=(7, 0, 0))),
    ("Walk", Pose(hip=(2.0, -19.5), ff=(-9, 4, 0), nf=(10, 0, 0))),
    ("Walk", Pose(ff=(-12, 0, 0), nf=(13, 0, 0))),
    ("Walk", Pose(ff=(-10, 0, 0), nf=(11, 2, 0))),
    ("Walk", Pose(hip=(2.0, -19.5), ff=(-7, 0, 0), nf=(8, 4, 0))),
    ("Walk", Pose(ff=(-4, 0, 0), nf=(5, 0, 0))),
    ("Air", Pose(hip=(2.0, -23.5), nf=(8, 5, 10), ff=(-7, 6, -14), hat_tilt=-3)),
    ("Air", Pose(hip=(2.0, -23.5), nf=(9, 1, 8), ff=(-8, 1, -8), hat_tilt=4)),
]
FCW, FCH, FCX, FCY = 96, 100, 46, 76        # the form's working canvas (form px) and the rig origin on it
FORM_GUN = 1.25                             # the gun bodies and the back missile 1.25x the form's scale (gun_scale)


FORM_SEAM = 3                               # how far under a plate's tone its seams sit at the form's scale


class FormCanvas(RigCanvas):
    """A canvas at the form's scale. A part's outline is its darkest shade only where the part meets empty space; where
    it lies over a part already painted, its top and left edge is a lit rim (its own tone a step up) and its bottom and
    right edge a seam FORM_SEAM steps down, as light from the top-left would show an overlap: at half scale a full
    outline round every plate would take half of each plate and turn the form dark."""

    def __init__(self):
        super().__init__()
        self.owner, self.parts = {}, 0          # the part that painted each pixel last (the face keeps to its helmet)

    def part(self, xf, shape, ramp, shade, outline=True, shadow=None, glow=False, depth=0, clip=None, rust=None,
             seed=None, merge=None):
        before = set(self.px)
        mask = self.raster(xf, shape)
        if clip is not None:
            mask &= clip
        self.parts += 1
        for p in mask:
            self.owner[p] = self.parts
        if outline:
            core = [p for p in mask if all((p[0] + dx, p[1] + dy) in mask for dx, dy in N4)]
            if len(core) * 4 < len(mask):
                outline = False                 # a part 2 px thick is all outline at this scale: form_outline edges it
        inner = RigCanvas.part(self, xf, shape, ramp, shade, outline=outline, shadow=shadow, glow=glow, depth=depth,
                               clip=clip, rust=rust, seed=seed, merge=merge)
        if outline and inner:
            info = Info(xf, mask, inner)
            r = RAMP[ramp]
            for p in mask - inner:
                outs = [(p[0] + dx, p[1] + dy) for dx, dy in N4 if (p[0] + dx, p[1] + dy) not in mask]
                if outs and all(q in before for q in outs):
                    info.at(p)
                    k = max(1, min(len(r) - 1, shade(info)) - depth)
                    lit_side = all(q[0] < p[0] or q[1] < p[1] for q in outs)
                    col = r[min(len(r) - 1, k + 1)] if lit_side else r[max(1, k - FORM_SEAM)]
                    (self.put_glow if glow else self.put)(p[0], p[1], col)
        return inner


class form_scale:
    """`with form_scale(offset, k):` draws at the form's scale times k (offset in form px) inside the block, on
    FormCanvases."""

    def __init__(self, offset=(0.0, 0.0), k=1.0):
        self.offset, self.k = offset, k

    def __enter__(self):
        global FORM, ROOT_XF, Canvas
        sc = FS * self.k
        FORM, ROOT_XF, Canvas = True, Xf(sc, 0.0, 0.0, sc, self.offset[0], self.offset[1]), FormCanvas
        self.bevel, Info.bevel = Info.bevel, _lit_bevel     # a plate a few pixels wide is all bevel otherwise
        _rig.level = _level_flat

    def __exit__(self, *exc):
        global FORM, ROOT_XF, Canvas
        FORM, ROOT_XF, Canvas = False, None, RigCanvas
        Info.bevel = self.bevel
        _rig.level = RIG_LEVEL
        return False


def _level_flat(intensity, lo, hi, gain=1.0, bias=0.0, dither=None):
    """The form's bands without the part-space checker: at half scale its cells no longer fall one to a pixel, and it
    would speckle (rig.level)."""
    return RIG_LEVEL(intensity, lo, hi, gain, bias, None)


def _lit_bevel(info):
    """The form's bevel: only the lit top-left inner edge steps up (a dark lower edge as well would leave a plate a few
    pixels wide with no face of its own)."""
    p = (info.x, info.y)
    return 1 if p in info.lit and p not in info.dark else 0


def ipos(p):
    return (int(round(p[0])), int(round(p[1])))


def form_cell(layers, glow_only=False):
    """Canvases stamped in order, each at its whole-pixel offset, on the working canvas (rig origin at FCX, FCY)."""
    img = Image.new("RGBA", (FCW, FCH), (0, 0, 0, 0))
    px = img.load()
    for cv, (dx, dy) in layers:
        for (x, y), col in (cv.glow if glow_only else cv.px).items():
            ix, iy = x + dx + FCX, y + dy + FCY
            if 0 <= ix < FCW and 0 <= iy < FCH:
                px[ix, iy] = tuple(col) + (255,)
    return img


def build_form():
    bodies, glows, pivots, fronts = [], [], [], []
    for name, pose in FORM_POSES:
        with form_scale(FORM_OFF):
            f, m, n, pts = render_body(pose)
        with form_scale(k=FORM_GUN):            # the back missile as big as the guns: it towers over the hat
            nk = render_nuke(NUKE_ANGLES[nuke_lean_index(pose)])
        bodies.append(form_cell([(f, (0, 0)), (nk, ipos(pts["mouth"])), (m, (0, 0)), (n, (0, 0))]))
        glows.append(form_cell([(f, (0, 0)), (m, (0, 0)), (n, (0, 0))], glow_only=True))
        pivots.append((pts["far_pivot"], pts["near_pivot"]))
        fronts.append(set(m.px) | set(n.px))

    bf, bn = ipos(pivots[0][0]), ipos(pivots[0][1])
    guns, gun_glows, muzzles = [], [], []
    for aim in FORM_AIMS:
        for sp in range(SPINS):
            with form_scale():
                fg, fg_gl, _, fmz = render_gun_far(aim, sp)
                ng, ng_gl, _, nmz = render_gun_near(max(NEAR_MIN, min(NEAR_MAX, aim)), sp)
            # The boss draws the far gun behind its body; the form's overlay comes after the body, so the far gun's
            # pixels under the body (the rest frame's: the overlay rides the body's bob) are left out.
            for cv in (fg, fg_gl):
                for q in [q for q in cv.px if (q[0] + bf[0], q[1] + bf[1]) in fronts[0]]:
                    del cv.px[q]
                    cv.glow.pop(q, None)
            guns.append(form_cell([(fg, bf), (ng, bn)]))
            gun_glows.append(form_cell([(fg_gl, bf), (ng_gl, bn)]))
            if sp == 0:
                muzzles.append((bf[0] + fmz[0], bf[1] + fmz[1], bn[0] + nmz[0], bn[1] + nmz[1]))

    def crop_all(imgs):
        boxes = [im.getbbox() for im in imgs if im.getbbox()]
        x0 = min(b[0] for b in boxes)
        y0 = min(b[1] for b in boxes)
        x1 = max(b[2] for b in boxes)
        y1 = max(b[3] for b in boxes)
        return [im.crop((x0, y0, x1, y1)) for im in imgs], (FCX - x0, FCY - y0), (x1 - x0, y1 - y0)

    bodies_c, borig, bsize = crop_all(bodies + glows)
    gun_c, gorig, gsize = crop_all(guns + gun_glows)
    nb, ng_ = len(bodies), len(guns)
    gun_dy = [int(round(pv[0][1] - pivots[0][0][1])) for pv in pivots]
    return dict(body=pack(bodies_c[:nb], 5), glow=pack(bodies_c[nb:], 5), guns=pack(gun_c[:ng_], 8),
                gun_glow=pack(gun_c[ng_:], 8), borig=borig, bsize=bsize, gorig=gorig, gsize=gsize, muzzles=muzzles,
                gun_dy=gun_dy, cells=bodies, gun_cells=guns)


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
    names = [n for n, _ in FORM_POSES]
    out.append("\t\tpublic const int Idle = %d, IdleFrames = %d, Walk = %d, WalkFrames = %d, Jump = %d, Fall = %d;\n"
               % (names.index("Idle"), names.count("Idle"), names.index("Walk"), names.count("Walk"), names.index("Air"),
                  names.index("Air") + 1))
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
    """Mechactus Core artifact item icon (<=16 colours): silver-chrome reactor shell with glowing lime Saguaro core & cactus collar."""
    cv = Canvas()
    xf = Xf.pose(0.0, (0.0, 0.0), (8.0, 9.0))
    collar = Union(Ellipse(0.0, 2.8, 6.4, 3.0), box(-6.4, 1.0, 6.4, 2.8))
    ci = cv.part(xf, collar, "cactus", dome(-2.0, 1.0, 7.0, lo=1, hi=3, fixed=True), seed=3)
    for lx in (-3.5, -1.0, 1.5, 4.0):
        for ly in (2.0, 3.0, 4.0):
            x, y = xf.fwd((lx, ly + 0.5))
            if P(x, y) in ci:
                cv.darken(int(math.floor(x)), int(math.floor(y)), 1)
    case = Ellipse(0.0, -1.6, 5.4, 5.0)
    cv.part(xf, case, "steel", dome(-2.0, -3.6, 6.4, lo=4, hi=7, gain=1.25, bias=0.08, fixed=True), seed=5, shadow=(1, 1))
    core = Ellipse(0.0, -1.4, 2.8, 2.8)
    cv.part(xf, core, "fel", dome(-0.8, -2.2, 3.2, lo=3, hi=6, fixed=True), seed=6)
    # Mini glowing green cactus emblem inside core
    for dx, dy, col in ((0, -3, FE[6]), (0, -2, FE[6]), (0, -1, FE[5]), (-1, -2, FE[5]), (1, -2, FE[5])):
        put(cv, 8 + dx, 9 + dy, col)
    finish(cv)
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for (x, y), col in cv.px.items():
        if 0 <= x < 16 and 0 <= y < 16:
            img.putpixel((x, y), tuple(col) + (255,))
    return img


def render_buff_icons():
    out = {}
    with form_scale():                          # the form's own head (0.64.4), no longer the boss's icon shrunk
        cv, post = Canvas(), []
        draw_head(cv, Pose(), 81, post)
        finish(cv)
        for fn in post:
            fn()
    head_s = small(cv, pad=0)
    head_s = head_s.crop((0, max(0, head_s.height - 16), min(16, head_s.width), head_s.height))
    form = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    form.alpha_composite(head_s, (max(0, (16 - head_s.width) // 2), max(0, (16 - head_s.height) // 2)))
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
                c = RAMP[ramp][max(0, k - 2)] if ramp not in ("fel", "fellfire") else RAMP["steel"][max(1, min(4, k))]
            dim.putpixel((x, y), c + (255,))
    out["MechactusCooldownBuff"] = dim
    return out


def render_core_nuke():
    """The form's mini cactus missile (0.64.4): the boss's missile drawn at the form's scale, with a flame of its own."""
    with form_scale():
        base = render_nuke(0, full_fins=True)
    W, H, ox, oy = 18, 38, 9, 27
    cells = []
    for f in range(2):
        cv = Canvas()
        cv.px.update(base.px)
        length = 4 if f == 0 else 5
        for k in range(length):
            y = 5 + k
            core_c = (255, 255, 255) if k == 0 else (EM[3] if k < 2 else (EM[2] if k < length - 1 else EM[1]))
            cv.px[(-1, y)] = core_c
            cv.px[(0, y)] = core_c
            if k < length - 2:
                cv.px[(-2, y)] = EM[2] if k < 2 else EM[1]
                cv.px[(1, y)] = EM[2] if k < 2 else EM[1]
        cells.append(to_cell(cv, W, H, ox, oy))
    return pack(cells, 1)


def export_form():
    form = build_form()
    export(form["body"], OUT_BOSS + "Form/MechactusForm.png")
    export(form["glow"], OUT_BOSS + "Form/MechactusForm_Glow.png")
    export(form["guns"], OUT_BOSS + "Form/MechactusForm_Guns.png")
    export(form["gun_glow"], OUT_BOSS + "Form/MechactusForm_GunsGlow.png")
    write_form_rigdata(form)
    export(render_core_icon(), OUT_ITEM + "MechactusCore.png")
    for name, img in render_buff_icons().items():
        export(img, OUT_BOSS + "Form/" + name + ".png")
    export(render_core_nuke(), OUT_BOSS + "Form/MechactusCoreNuke.png")


# ==================================================================================================================
# Previews & Contact Sheets
# ==================================================================================================================
COMP_W, COMP_H, OXC, OYC = 114, 106, 62, 94


def compose_frame(fr, far_aim=None, near_aim=None, spin=0, nuke=True):
    name, sub_idx, pose, (f, m, n, pts) = fr
    fa, na = rest_aim_for(name, sub_idx)
    if far_aim is not None:
        fa = far_aim
    if near_aim is not None:
        na = near_aim
    img = Image.new("RGBA", (COMP_W, COMP_H), (0, 0, 0, 0))

    def stamp(cv, dx=0.0, dy=0.0):
        ix0, iy0 = int(round(dx)) + OXC, int(round(dy)) + OYC
        for (x, y), col in cv.px.items():
            ix, iy = x + ix0, y + iy0
            if 0 <= ix < COMP_W and 0 <= iy < COMP_H:
                img.putpixel((ix, iy), tuple(col) + (255,))
        for (x, y), col in cv.glow.items():
            ix, iy = x + ix0, y + iy0
            if 0 <= ix < COMP_W and 0 <= iy < COMP_H:
                img.putpixel((ix, iy), tuple(col) + (255,))

    stamp(f)
    baked = bool(pose.lying)
    if nuke and not baked:
        lean = nuke_lean_index(pose)
        stamp(render_nuke(NUKE_ANGLES[lean]), *pts["mouth"])
    if not baked:
        fg, _, _, _ = render_gun_far(fa, spin)
        stamp(fg, *pts["far_pivot"])
    stamp(m)
    stamp(n)
    if not baked:
        na_c = max(NEAR_MIN, min(NEAR_MAX, na))
        ng, _, _, _ = render_gun_near(na_c, spin)
        stamp(ng, *pts["near_pivot"])
    return img


def composite_preview(pose=None, near_angle=0, far_angle=0, spin=0, path=None, scale=5):
    pose = pose or Pose()
    fr = ("Idle", 0, pose, render_frame(pose, "Idle", 0))
    img = compose_frame(fr, far_aim=far_angle, near_aim=near_angle, spin=spin)
    if path:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        out = Image.new("RGBA", (COMP_W * scale * 2 + 24, COMP_H * scale + 16), (0, 0, 0, 255))
        for k, bg in enumerate(((30, 32, 40), (186, 198, 212))):
            band = Image.new("RGBA", (COMP_W * scale, COMP_H * scale), bg + (255,))
            band.alpha_composite(img.resize((COMP_W * scale, COMP_H * scale), Image.NEAREST))
            out.alpha_composite(band, (8 + k * (COMP_W * scale + 8), 8))
        out.save(path)
        print("wrote", path)
    return img


def contact_sheet(body, path, scale=3, cols=8, bg_col=(44, 48, 58)):
    from PIL import ImageDraw
    frames = body["frames"]
    tiles = []
    for k, fr in enumerate(frames):
        nuke_on = not (fr[0] == "Death" and fr[1] >= 6)
        img = compose_frame(fr, nuke=nuke_on)
        bg = Image.new("RGBA", img.size, bg_col + (255,))
        bg.alpha_composite(img)
        big = bg.resize((COMP_W * scale, COMP_H * scale), Image.NEAREST)
        d = ImageDraw.Draw(big)
        d.text((4, 2), "%d %s" % (k, fr[0]), fill=(255, 240, 120, 255) if bg_col[0] < 120 else (24, 28, 36, 255))
        d.line([(0, OYC * scale), (COMP_W * scale, OYC * scale)], fill=(110, 90, 65, 255))
        tiles.append(big)
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGBA", (cols * COMP_W * scale, rows * COMP_H * scale), (0, 0, 0, 255))
    for k, t in enumerate(tiles):
        out.alpha_composite(t, ((k % cols) * COMP_W * scale, (k // cols) * COMP_H * scale))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    print("wrote", path, out.size)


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
        export_form()
    if args.preview:
        composite_preview(Pose(), path=os.path.join(args.preview, "mech_idle.png"))
        contact_sheet(body, os.path.join(args.preview, "frames_dark.png"), bg_col=(36, 40, 50))
        contact_sheet(body, os.path.join(args.preview, "frames_light.png"), bg_col=(184, 198, 212))


if __name__ == "__main__":
    main()
