"""Source for the player-sized Sheriff mini-boss of Old Brass Town, his stars, and Sheriff Badge (D4), 0.11.0 redesign.
Run from the repo root:

    python -P art/oldbrasstown/make_sheriff_art.py [--preview FILE]

Player-proportioned (~48 game px tall, 20x44 hitbox) high-density pixel art:
  - Wide-brimmed frontier Lawman Stetson with gilt concho band & gleaming front Sheriff star.
  - Polished silver-steel automaton head with furrowed brow, 2 glowing ember optics, sculpted ivory handlebar mustache
    curling up at both tips, and slotted steel jaw grille.
  - Flowing knee-length dark-hide Lawman Duster Coat (animated coattails) open over a crimson waistcoat with a 5-point
    gilt Sheriff star badge, draped gold watch chain, and brass-buckled gunbelt.
  - Hide/steel arms wielding a sleek ventilated-rib silver-and-gilt Peacekeeper magnum revolver.

Outputs:
    Content/OldBrassTown/NPCs/Sheriff.png, _Far.png, _Near.png, _Glow.png
    Content/OldBrassTown/NPCs/SheriffRigData.cs
    Content/OldBrassTown/Projectiles/SheriffStar.png, _Glow.png
    Content/OldBrassTown/Minions/SheriffStarMinion.png, _Glow.png
    Content/OldBrassTown/Minions/SheriffBadge.png
    Content/OldBrassTown/Minions/SheriffStarBuff.png
    Content/OldBrassTown/Gores/Sheriff_GoreHead.png, _GoreHat.png, _GoreBadge.png
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "mecharmy"))
from westbots import (RAMP, Xf, Poly, Ellipse, Union, box, Canvas, face, dome, P, finish, limb, ik,  # noqa: E402
                      B, E, ST, G, H, K, D, IV)
from make_trashtr0m_art import export, to_image, vertical  # noqa: E402
from make_mecharmy_art import fit_cell, grid_layer  # noqa: E402

ROOT = os.getcwd()
OUT = "Content/OldBrassTown/"
A = RAMP["aether"]

# Player-scale proportions (24 art px = 48 game px tall)
THIGH, SHIN = 2.9, 2.7
UPPER, FORE = 2.7, 2.6
AIM_ANGLES = (0.0, -25.0, 25.0)
SHOULDER_NEAR, SHOULDER_FAR = (-2.6, -13.4), (2.4, -13.6)
HIP_NEAR, HIP_FAR = (-0.9, -7.4), (1.2, -7.6)

PAL_MAP = {
    "h": H[0], "1": H[1], "2": H[2], "3": H[3], "4": H[4], "5": H[5], "6": H[6],
    "g": G[1], "b": G[3], "B": G[5], "Y": G[7], "W": G[8], "Z": G[9],
    "k": K[0], "r": K[1], "R": K[2], "M": K[3], "P": K[4],
    "s": ST[0], "d": ST[1], "m": ST[3], "S": ST[5], "L": ST[7], "N": ST[8],
    "i": IV[2], "I": IV[4], "V": IV[5],
}

# Stetson hat + silver-steel lawman head + brow + handlebar mustache + jaw grille (x = -7..7, y = -24..-14)
HEAD_TEMPLATE = [
    "....h564h43h...",  # y=-24: cattleman twin-peak Stetson crown
    "...h565Z4432h..",  # y=-23: felt crown + top tip of Sheriff star (Z)
    "...hBZWWYBYbh..",  # y=-22: gilt concho band + bright Sheriff star (ZWWY)
    ".h6h555444321h.",  # y=-21: wide curled Stetson brim upper edge
    "h66544333221hh.",  # y=-20: Stetson brim shading brow
    "..sNLSSmmSds...",  # y=-19: polished silver-steel forehead & heavy furrowed brow
    "..sddddddSds...",  # y=-18: recessed dark optic housing (ember eyes stamped in glow)
    "..sLVSmSSmds...",  # y=-17: nose plate & riveted cheek plates
    ".iVVIVVVIIis...",  # y=-16: sculpted ivory handlebar mustache curled up at tips!
    "..sdSdSdSds....",  # y=-15: vertical-slotted steel jaw grille
]

# Flowing duster coat + crimson waistcoat + 5-point Sheriff star + watch chain + gunbelt (x = -5..5, y = -14..-4)
TORSO_BASE = [
    ".h54PMR32h.",  # y=-14: duster collar lapels + crimson waistcoat neck
    "h54ZWWPM32h",  # y=-13: gleaming 5-point Gilt Sheriff Star on chest (ZWW) + crimson vest
    "h54YBYRP31h",  # y=-12: lower points of Sheriff Star + waistcoat
    "h43MPZWR21h",  # y=-11: crimson waistcoat + draped gold pocket-watch chain (ZW)
    "h42RBYMr21h",  # y=-10: watch chain arc + gilt waistcoat button
    "h2ZWYBb21hh",  # y=-9:  tooled leather gunbelt + gleaming gilt buckle (ZWY)
    "h43h11h321h",  # y=-8:  duster coat waist & pocket flaps
]


class Pose:
    def __init__(self, bob=0, near_foot=(-1.4, 0.0), far_foot=(1.6, 0.0), near_hand=(-2.8, -9.2), far_hand=(2.8, -9.4),
                 aim=None, recoil=0, flash=False, reload=False, tails=0, load=0):
        self.bob = bob
        self.near_foot, self.far_foot = near_foot, far_foot
        self.near_hand, self.far_hand = near_hand, far_hand
        self.aim, self.recoil, self.flash, self.reload = aim, recoil, flash, reload
        self.tails = tails
        self.load = load


def stamp(cv, rows, x0, y0):
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                cv.put(x0 + dx, y0 + dy, PAL_MAP[ch])


def boot_small(cv, ankle, depth):
    ax, ay = int(round(ankle[0])), int(round(ankle[1]))
    if depth > 0:
        for dx, dy, col in ((-2, 0, H[0]), (-1, 0, H[2]), (0, 0, H[2]), (1, 0, H[0]),
                            (-3, 1, H[0]), (-2, 1, H[2]), (-1, 1, H[2]), (0, 1, H[1]), (1, 1, H[0]), (2, 1, G[4]),
                            (-3, 2, H[0]), (-2, 2, H[0]), (-1, 2, H[0]), (0, 2, H[0]), (1, 2, H[0])):
            cv.put(ax + dx, ay + dy, col)
        return
    for dx, dy, col in ((-1, -1, H[0]), (0, -1, H[4]), (1, -1, H[2]),
                        (-2, 0, H[0]), (-1, 0, H[4]), (0, 0, H[3]), (1, 0, H[1]),
                        (-3, 1, ST[6]), (-2, 1, ST[4]), (-1, 1, H[3]), (0, 1, H[2]), (1, 1, H[1]), (2, 1, G[8]),
                        (-3, 2, H[0]), (-2, 2, H[1]), (-1, 2, H[1]), (0, 2, H[0]), (1, 2, H[0])):
        cv.put(ax + dx, ay + dy, col)


def leg_small(cv, hip, foot_x, lift, depth):
    ankle = (foot_x, -2.1 - lift)
    knee, ankle = ik(hip, ankle, THIGH, SHIN, -1)
    limb(cv, hip, knee, 1.48, "denim", depth)
    limb(cv, knee, ankle, 1.36, "denim", depth)
    boot_small(cv, ankle, depth)
    if depth == 0:
        kx, ky = int(round(knee[0])), int(round(knee[1]))
        cv.put(kx - 1, ky, ST[7])
        cv.put(kx, ky, ST[5])


def arm_small(cv, shoulder, hand, depth):
    elbow, wrist = ik(shoulder, hand, UPPER, FORE, 1)
    limb(cv, shoulder, elbow, 1.45, "hide", depth)
    limb(cv, elbow, wrist, 1.32, "steel", depth)
    wx, wy = int(round(wrist[0])), int(round(wrist[1]))
    if depth > 0:
        for dx, dy in ((0, 0), (-1, 0), (0, 1)):
            cv.put(wx + dx, wy + dy, H[2])
    else:
        cv.put(wx + 1, wy, G[8])
        for dx, dy, col in ((0, 0, H[4]), (-1, 0, H[5]), (0, 1, H[2]), (-1, 1, H[3])):
            cv.put(wx + dx, wy + dy, col)
    return (wrist[0] - 0.5, wrist[1])


def peacekeeper_small(cv, grip, angle_deg, flash=False, glow=None, open_cyl=False):
    """Crisp player-scale silver-steel & gilt Peacekeeper magnum (~12 game px barrel) with ivory grip."""
    xf = Xf.pose(angle_deg, (0.0, 0.0), grip)
    barrel = 5.8
    bx = -1.6 - barrel
    grip_poly = Poly([(-0.2, -0.3), (1.9, -0.3), (3.0, 2.6), (2.3, 3.7), (0.5, 3.7), (-0.2, 2.0)])
    frame_poly = box(-2.1, -3.2, 1.5, 0.4)
    barrel_poly = box(bx, -3.1, -1.6, -1.2)
    cyl_poly = Ellipse(-0.6, 1.4, 1.8, 1.6) if open_cyl else box(-1.9, -3.5, 0.9, 0.2)

    sil = cv.part(xf, Union(grip_poly, frame_poly, barrel_poly, cyl_poly), "steel",
                  face((-0.45, -0.6, 0.68), lo=4, hi=7, ramp_len=9, fixed=True), rust=0.0)
    cv.part(xf, grip_poly, "ivory", face((-0.5, -0.35, 0.8), lo=2, hi=5, ramp_len=6, fixed=True), outline=False, clip=sil, rust=0.0)

    # Gilt cylinder flutes, ventilated silver barrel rib & gilt muzzle collar
    for y in (-2.9, -1.7):
        for x in (-1.5, -0.5):
            q = P(xf, (x, y))
            if q in sil and not open_cyl:
                cv.put(q[0], q[1], G[8 if y < -2.2 else 5])
    for k in range(int(barrel)):
        q = P(xf, (bx + 0.5 + k, -2.4))
        if q in sil:
            cv.put(q[0], q[1], G[8] if k == 0 else (ST[8] if k % 2 == 0 else ST[6]))
    qs = P(xf, (bx + 0.6, -3.5))
    cv.put(qs[0], qs[1], G[8])
    qh = P(xf, (1.6, -3.6))
    cv.put(qh[0], qh[1], G[8])

    if flash and glow is not None:
        m = xf.fwd((bx - 0.8, -2.2))
        mx, my = int(math.floor(m[0])), int(math.floor(m[1]))
        for dx, dy, col in ((0, 0, E[3]), (-1, 0, E[3]), (-2, 0, E[3]), (-1, -1, E[2]), (-1, 1, E[2]), (-3, 0, E[2])):
            cv.put_glow(mx + dx, my + dy, col)
            glow.put_glow(mx + dx, my + dy, col)
    return xf.fwd((bx - 0.3, -2.2))


def body(mid, glow, p):
    oy = p.bob
    stamp(mid, TORSO_BASE, -5, -14 + oy)

    # Flowing knee-length duster coat skirts (front lapel skirt + animated swinging back coattail)
    t = p.tails
    duster_skirt = [
        ("h43h...h321h" if t == 0 else "h43h....h321h"),  # y=-7
        ("h32h...h21hh" if t == 0 else "h32h....h211h"),  # y=-6
        (".hh.....hhh." if t == 0 else ".hh......hhh."),  # y=-5
    ]
    stamp(mid, duster_skirt, -5, -7 + oy)

    stamp(mid, HEAD_TEMPLATE, -7, -24 + oy)

    # Glowing ember lawman optics under heavy steel brow
    ey = -18 + oy
    for ex, col in ((-4, E[3]), (-3, E[2]), (-1, E[3]), (0, E[2])):
        mid.put_glow(ex, ey, col)
        glow.put_glow(ex, ey, col)

    return ((SHOULDER_NEAR[0], SHOULDER_NEAR[1] + oy),
            (SHOULDER_FAR[0], SHOULDER_FAR[1] + oy),
            (HIP_NEAR[0], HIP_NEAR[1] + oy),
            (HIP_FAR[0], HIP_FAR[1] + oy))


def frame(p):
    far, mid, near, glow = Canvas(), Canvas(), Canvas(), Canvas()
    hip_near = (HIP_NEAR[0], HIP_NEAR[1] + p.bob)
    leg_small(mid, hip_near, p.near_foot[0], p.near_foot[1], 0)
    finish(mid)
    sh_near, sh_far, _, hip_far = body(mid, glow, p)
    leg_small(far, hip_far, p.far_foot[0], p.far_foot[1], 1)
    muzzle = None
    if p.aim is not None:
        a = math.radians(p.aim)
        reach = UPPER + FORE - 0.3
        hand = (sh_near[0] - math.cos(a) * reach + p.recoil, sh_near[1] + math.sin(a) * reach)
        fist = arm_small(near, sh_near, hand, 0)
        muzzle = peacekeeper_small(near, (fist[0] + 0.3, fist[1] - 0.3), -p.aim + (16.0 if p.recoil else 0.0),
                                   flash=p.flash, glow=glow)
        arm_small(far, sh_far, (sh_far[0] + 0.6, sh_far[1] + 4.2), 1)
    elif p.reload:
        fist = arm_small(near, sh_near, (-4.4, -11.4 + p.bob), 0)
        peacekeeper_small(near, (fist[0] + 0.2, fist[1] - 0.3), -48.0, open_cyl=True)
        far_hand = ((0.6, -9.8), (-1.2, -10.6), (-2.8, -11.2))[p.load]
        arm_small(far, sh_far, (far_hand[0], far_hand[1] + p.bob), 1)
    else:
        fist = arm_small(near, sh_near, (p.near_hand[0], p.near_hand[1] + p.bob), 0)
        peacekeeper_small(near, (fist[0] + 0.2, fist[1] - 0.3), -66.0)
        arm_small(far, sh_far, (p.far_hand[0], p.far_hand[1] + p.bob), 1)
    for cv in (far, near):
        finish(cv)
    for cv in (far, mid, near):
        for q, c in list(cv.px.items()):
            if c == G[3]:
                cv.px[q] = G[4]
    return far, mid, near, glow, muzzle


WALK = 6
STRIDE = 3.8


def cycle_foot(phase, n, stride, lift):
    t = (phase % n) / n
    if t < 0.5:
        return (stride / 2 - stride * (t / 0.5), 0.0)
    u = (t - 0.5) / 0.5
    return (-stride / 2 + stride * u, round(lift * math.sin(math.pi * u)))


def walk_pose(k):
    nf, ff = cycle_foot(k, WALK, STRIDE, 1.4), cycle_foot(k + WALK // 2, WALK, STRIDE, 1.4)
    swing = 1 if k in (1, 2) else (-1 if k in (4, 5) else 0)
    return Pose(bob=1 if k % 3 == 1 else 0, near_foot=(nf[0] - 1.2, nf[1]), far_foot=(ff[0] + 1.4, ff[1]),
                near_hand=(-2.8 - swing * 0.7, -9.2), far_hand=(2.8 + swing * 0.7, -9.4), tails=1 if k in (0, 1, 3, 4) else 0)


FRAMES = ([("Walk%d" % k, walk_pose(k)) for k in range(WALK)]
          + [("Idle0", Pose()), ("Idle1", Pose(bob=1, tails=1))]
          + [("Aim%d" % k, Pose(aim=a, near_foot=(-2.0, 0.0), far_foot=(2.0, 0.0))) for k, a in enumerate(AIM_ANGLES)]
          + [("Shoot%d" % k, Pose(aim=a, recoil=1, flash=True, near_foot=(-2.0, 0.0), far_foot=(2.0, 0.0))) for k, a in enumerate(AIM_ANGLES)]
          + [("Reload%d" % k, Pose(reload=True, load=(0, 1, 2, 1)[k])) for k in range(4)])
INDEX = {n: k for k, (n, _) in enumerate(FRAMES)}


# ================================================================================================
# Sheriff Stars, Badge & Buff Icon (preserved unchanged)
# ================================================================================================
def star_points(cx, cy, r_out, r_in, rot_deg, n=5):
    pts = []
    for k in range(n * 2):
        a = math.radians(rot_deg - 90.0 + k * 180.0 / n)
        r = r_out if k % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


STAR = 13


def star(rot, gem, rim_lit=False, size=STAR, r_out=6.3, r_in=3.0):
    cv, gl = Canvas(), Canvas()
    c = size / 2.0
    shape = Poly(star_points(c, c, r_out, r_in, rot))
    mask = cv.raster(Xf(), shape)
    edge = {q for q in mask if any((q[0] + ox, q[1] + oy) not in mask for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    for q in mask:
        dx, dy = q[0] + 0.5 - c, q[1] + 0.5 - c
        d = math.hypot(dx, dy)
        if q in edge:
            col = B[4] if rim_lit else B[1]
            cv.put(q[0], q[1], col)
            if rim_lit:
                gl.put_glow(q[0], q[1], col)
            continue
        a = math.degrees(math.atan2(dy, dx))
        rel = (a - (rot - 90.0)) % 72.0
        off = min(rel, 72.0 - rel)
        light = (dx * -0.6 + dy * -0.75) / max(1.0, d)
        k = 4 if light > 0.2 else (3 if light > -0.45 else 2)
        if off < 10.0 and d > 1.6:
            k += 1
        cv.put(q[0], q[1], B[min(5, k)])
    g = (int(math.floor(c)), int(math.floor(c)))
    ramp = E if gem == "ember" else A
    for (dx, dy, col) in ((0, 0, ramp[2]), (-1, 0, ramp[3]), (0, -1, ramp[3]), (-1, -1, ramp[3]), (0, 1, ramp[1]), (1, 0, ramp[1]),
                          (1, 1, ramp[1]), (-1, 1, ramp[2]), (1, -1, ramp[2])):
        cv.put_glow(g[0] + dx, g[1] + dy, col)
        gl.put_glow(g[0] + dx, g[1] + dy, col)
    return cv, gl


SPIN = 6


def star_sheets(gem):
    frames, glows = [], []
    for rim in ((False, True) if gem == "ember" else (False,)):
        for k in range(SPIN):
            cv, gl = star(k * 12.0, gem, rim_lit=rim)
            frames.append(to_image(cv.px, 0, 0, STAR, STAR))
            glows.append(to_image(gl.glow, 0, 0, STAR, STAR))
    return vertical(frames), vertical(glows)


def badge_icon():
    cv = Canvas()
    c = 6.5
    for y in range(14):
        for x in range(14):
            d = math.hypot(x + 0.5 - c - 0.5, y + 0.5 - c - 0.5)
            if 5.6 <= d <= 6.9:
                outer = d > 6.3
                lit = (x - c) + (y - c) < 0
                cv.put(x, y, B[0] if outer else (B[4] if lit else B[2]))
    s, _ = star(0.0, "aether", size=14, r_out=5.4, r_in=2.6)
    cv.px.update(s.px)
    return to_image(cv.px, 0, 0, 14, 14)


def buff_icon():
    s, _ = star(0.0, "aether", size=16, r_out=7.2, r_in=3.4)
    return to_image(s.px, 0, 0, 16, 16)


def crop(px):
    xs = [x for (x, _) in px]
    ys = [y for (_, y) in px]
    x0, y0 = min(xs), min(ys)
    return to_image(px, x0, y0, max(xs) - x0 + 1, max(ys) - y0 + 1)


def gores():
    _, mid, _, _, _ = frame(dict(FRAMES)["Idle0"])
    return {
        "Sheriff_GoreHat": crop({q: c for q, c in mid.px.items() if q[1] <= -20}),
        "Sheriff_GoreHead": crop({q: c for q, c in mid.px.items() if -19 <= q[1] <= -15}),
        "Sheriff_GoreBadge": crop(star(0.0, "ember")[0].px),
    }


def write_rig(path, cell, muzzles, hat_top):
    w, h, ox, oy = cell
    m = ["MuzzleLevelX = %d, MuzzleLevelY = %d" % (round(muzzles[0][0] * 2), round(muzzles[0][1] * 2)),
         "MuzzleUpX = %d, MuzzleUpY = %d" % (round(muzzles[1][0] * 2), round(muzzles[1][1] * 2)),
         "MuzzleDownX = %d, MuzzleDownY = %d" % (round(muzzles[2][0] * 2), round(muzzles[2][1] * 2))]
    L = ["// <auto-generated> by art/oldbrasstown/make_sheriff_art.py - do not edit by hand. </auto-generated>",
         "namespace Cogpunk.Content.OldBrassTown.NPCs",
         "{",
         "\t/// <summary>The Sheriff's grid sheets (game px, left-facing): far, middle, near planes and the glow, equal cells with",
         "\t/// 2 px under each; the origin is the ground point under his hips. Aim and Shoot hold three frames each: level, up and",
         "\t/// down (<see cref=\"AimAngle\"/> degrees); the muzzles are from the origin, facing left; HatTopY is the hat's crown. The",
         "\t/// star sheets hold <see cref=\"StarSpin\"/> spin frames of <see cref=\"StarCell\"/> px (the hostile one then as many",
         "\t/// telegraph frames, the rim lit).</summary>",
         "\tpublic static class SheriffRigData",
         "\t{",
         "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d;" % (w * 2, h * 2, ox * 2, oy * 2, len(FRAMES)),
         "\t\tpublic const int Walk = 0, WalkFrames = %d, Idle = %d, IdleFrames = 2, Aim = %d, AimFrames = 3, Shoot = %d, ShootFrames = 3, Reload = %d, ReloadFrames = 4;"
         % (WALK, INDEX["Idle0"], INDEX["Aim0"], INDEX["Shoot0"], INDEX["Reload0"]),
         "\t\tpublic const int AimAngle = %d, HatTopY = %d;" % (abs(int(AIM_ANGLES[1])), round(hat_top * 2)),
         "\t\t/// <summary>Game px a planted foot slides back per walk frame (the stride over half the cycle).</summary>",
         "\t\tpublic const int WalkStep = %d;" % max(2, round(STRIDE * 2 / (WALK / 2))),
         "\t\tpublic const int %s;" % ", ".join(m),
         "\t\tpublic const int StarSpin = %d, StarCell = %d;" % (SPIN, STAR * 2),
         "\t}",
         "}"]
    with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", path)


def export_all():
    frames = [frame(p) for _, p in FRAMES]
    cell = fit_cell([fr[:3] for fr in frames])
    for suffix, idx in (("_Far", 0), ("", 1), ("_Near", 2)):
        export(grid_layer([fr[idx] for fr in frames], cell), OUT + "NPCs/Sheriff%s.png" % suffix)
    export(grid_layer([fr[3] for fr in frames], cell, glow=True), OUT + "NPCs/Sheriff_Glow.png")
    hat_top = min(y for (_, y) in frames[INDEX["Idle0"]][1].px)
    write_rig(OUT + "NPCs/SheriffRigData.cs", cell, [frames[INDEX["Aim%d" % k]][4] for k in range(3)], hat_top)
    sheet, glow = star_sheets("ember")
    export(sheet, OUT + "Projectiles/SheriffStar.png")
    export(glow, OUT + "Projectiles/SheriffStar_Glow.png")
    sheet, glow = star_sheets("aether")
    export(sheet, OUT + "Minions/SheriffStarMinion.png")
    export(glow, OUT + "Minions/SheriffStarMinion_Glow.png")
    export(badge_icon(), OUT + "Minions/SheriffBadge.png")
    export(buff_icon(), OUT + "Minions/SheriffStarBuff.png")
    for name, im in gores().items():
        export(im, OUT + "Gores/" + name + ".png")


def preview(path):
    cw, ch = 38, 32
    cols = 6
    rows = (len(FRAMES) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, ch * rows * 2 + 16), (0, 0, 0, 0))
    for half, bg in ((0, (36, 40, 48, 255)), (1, (150, 180, 210, 255))):
        tile = Image.new("RGBA", (cw * cols, ch * rows), bg)
        for k, (_, p) in enumerate(FRAMES):
            far, mid, near, glow, _ = frame(p)
            t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            for cv in (far, mid, near, glow):
                t.alpha_composite(to_image(cv.px, -cw // 2 - 3, -ch + 3, cw, ch))
            tile.alpha_composite(t, ((k % cols) * cw, (k // cols) * ch))
        sheet.paste(tile, (0, half * ch * rows))
    extras = Image.new("RGBA", (cw * cols, 16), (36, 40, 48, 255))
    x = 2
    for k in range(SPIN):
        cv, _ = star(k * 12.0, "ember")
        extras.alpha_composite(to_image(cv.px, 0, 0, STAR, STAR), (x, 1))
        x += STAR + 1
    for k in range(SPIN):
        cv, _ = star(k * 12.0, "aether")
        extras.alpha_composite(to_image(cv.px, 0, 0, STAR, STAR), (x, 1))
        x += STAR + 1
    extras.alpha_composite(badge_icon(), (x + 4, 1))
    sheet.paste(extras, (0, ch * rows * 2))
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
