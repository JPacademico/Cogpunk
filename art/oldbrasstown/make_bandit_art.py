"""Source for the player-sized Brass Bandit of Old Brass Town (D4), 0.11.0 redesign.
Run from the repo root:

    python -P art/oldbrasstown/make_bandit_art.py [--preview FILE]

Player-proportioned (~46 game px tall, 18x42 hitbox) high-density pixel art:
  - Slouched battle-scarred hide outlaw hat with bullet notch & tarnished brass concho band.
  - Gleaming brass automaton head with recessed steel visor slit, 2 glowing ember optics, and a draped crimson outlaw
    bandana with ivory dots & fluttering knotted tails.
  - Tattered crimson-and-hide serape vest over dark denim shirt, diagonal brass cartridge bandolier, brass-buckled gunbelt.
  - Articulated denim/steel limbs, stitched riding boots with gilt heel spurs, and crisp player-scale rusted six-shooter.

Outputs:
    Content/OldBrassTown/NPCs/BrassBandit.png, _Far.png, _Near.png, _Glow.png
    Content/OldBrassTown/NPCs/BrassBanditRigData.cs
    Content/OldBrassTown/Projectiles/RustyBullet.png
    Content/OldBrassTown/Gores/BrassBandit_GoreHead.png, _GoreHat.png, _GoreGun.png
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
from westbots import (RAMP, Xf, Poly, Ellipse, Union, box, Canvas, flat, dome, face, P, finish, limb, ik,  # noqa: E402
                      ST, G, H, K, D, IV, E, C, OK)
from make_trashtr0m_art import export, to_image, vertical  # noqa: E402
from make_mecharmy_art import fit_cell, grid_layer  # noqa: E402

ROOT = os.getcwd()
OUT = "Content/OldBrassTown/"

# Player-scale proportions (1 art px = 2x2 game px; total height 23 art px = 46 game px)
THIGH, SHIN = 2.8, 2.7
UPPER, FORE = 2.6, 2.5
AIM_ANGLES = (0.0, -25.0, 25.0)
SHOULDER_NEAR = (-2.4, -12.8)
SHOULDER_FAR = (2.0, -13.0)
HIP_NEAR, HIP_FAR = (-0.8, -7.2), (1.1, -7.4)
HEAD_Y = -16


# Hand-sculpted 1x pixel templates (palette table below) for crisp Metal Slug / Terraria Arms Dealer density
PAL_MAP = {
    # Hide / leather (7 shades: H[0..6])
    "h": H[0], "1": H[1], "2": H[2], "3": H[3], "4": H[4], "5": H[5], "6": H[6],
    # Gilt / tarnished brass (10 shades: G[0..9])
    "g": G[1], "b": G[3], "B": G[5], "Y": G[7], "W": G[8], "Z": G[9],
    # Crimson bandana / poncho (6 shades: K[0..5])
    "k": K[0], "r": K[1], "R": K[2], "M": K[3], "P": K[4], "Q": K[5],
    # Steel / iron (9 shades: ST[0..8])
    "s": ST[0], "d": ST[1], "m": ST[3], "S": ST[5], "L": ST[7],
    # Denim shirt / trousers (6 shades: D[0..5])
    "n": D[0], "u": D[2], "U": D[3], "V": D[4],
    # Ivory dot / glint & Copper rust
    "i": IV[4], "c": C[3],
}


# Slouched outlaw hat + brass robot head + visor + crimson bandana (x = -7..6, y = -23..-12)
HEAD_TEMPLATE = [
    "....h453h21h..",  # y=-23: pinched crown with bullet notch (h2) on back-right
    "...h5643h432h.",  # y=-22: felt crown shaded top-left -> bottom-right
    "...hBZYBWBYbh.",  # y=-21: tarnished brass concho hatband
    ".h5h455443321h",  # y=-20: curled left tip & upper brim
    "h56544333221h.",  # y=-19: wide slouched brim shading the brow
    "..gZWYBBbmSg..",  # y=-18: gleaming brass forehead dome + steel ear-bolt (mS)
    "..sdddddmdms..",  # y=-17: recessed dark-steel visor slit (eyes stamped in glow)
    "..gYBkkPMRrkk.",  # y=-16: brass cheek + top of crimson outlaw bandana + knot
    "..kMPiPMMRrk..",  # y=-15: crimson bandana folds + ivory polka dot (i)
    "...kMPRiRrkk..",  # y=-14: bandana point + second ivory dot
    "....kMRrk.....",  # y=-13: lower bandana tip over collar
]

# Outlaw poncho/vest + denim shirt + brass cartridge bandolier + buckled gunbelt (x = -4..4, y = -13..-7)
TORSO_TEMPLATE = [
    ".h43uU21h",  # y=-13: leather vest shoulders + denim collar
    "h54ZYUu21",  # y=-12: diagonal brass bandolier shell (ZY) + hide vest + denim
    "h43bZYu31",  # y=-11: bandolier cartridges across chest
    "h32uVbZ21",  # y=-10: lit denim crease + bandolier shell
    "h31UuBb2h",  # y=-9:  buttoned shirt + lower bandolier
    "h2ZWY321h",  # y=-8:  tooled hide gunbelt with bright gilt buckle (ZWY)
    ".hhhhhhhh",  # y=-7:  belt lower edge
]


class Pose:
    def __init__(self, bob=0, lean=0, near_foot=(-1.3, 0.0), far_foot=(1.5, 0.0), near_hand=(-3.2, -8.8), far_hand=(2.7, -9.2),
                 aim=None, recoil=0, flash=False, reload=False, tails=0):
        self.bob, self.lean = bob, lean
        self.near_foot, self.far_foot = near_foot, far_foot
        self.near_hand, self.far_hand = near_hand, far_hand
        self.aim = aim
        self.recoil, self.flash, self.reload = recoil, flash, reload
        self.tails = tails


def stamp(cv, rows, x0, y0):
    placed = set()
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                x, y = x0 + dx, y0 + dy
                cv.put(x, y, PAL_MAP[ch])
                placed.add((x, y))
    return placed


def boot_small(cv, ankle, depth):
    """Player-scale stitched western boot with steel toe & gilt heel spur."""
    ax, ay = int(round(ankle[0])), int(round(ankle[1]))
    if depth > 0:
        for dx, dy, col in ((-2, 0, H[0]), (-1, 0, H[2]), (0, 0, H[2]), (1, 0, H[0]),
                            (-3, 1, H[0]), (-2, 1, H[2]), (-1, 1, H[2]), (0, 1, H[1]), (1, 1, H[0]), (2, 1, G[4]),
                            (-3, 2, H[0]), (-2, 2, H[0]), (-1, 2, H[0]), (0, 2, H[0]), (1, 2, H[0])):
            cv.put(ax + dx, ay + dy, col)
        return
    for dx, dy, col in ((-1, -1, H[0]), (0, -1, H[4]), (1, -1, H[2]),
                        (-2, 0, H[0]), (-1, 0, H[4]), (0, 0, H[3]), (1, 0, H[1]),
                        (-3, 1, ST[5]), (-2, 1, ST[3]), (-1, 1, H[3]), (0, 1, H[2]), (1, 1, H[1]), (2, 1, G[8]),
                        (-3, 2, H[0]), (-2, 2, H[1]), (-1, 2, H[1]), (0, 2, H[0]), (1, 2, H[0])):
        cv.put(ax + dx, ay + dy, col)


def leg_small(cv, hip, foot_x, lift, depth):
    ankle = (foot_x, -2.1 - lift)
    knee, ankle = ik(hip, ankle, THIGH, SHIN, -1)
    limb(cv, hip, knee, 1.42, "denim", depth)
    limb(cv, knee, ankle, 1.32, "denim", depth)
    boot_small(cv, ankle, depth)
    if depth == 0:
        kx, ky = int(round(knee[0])), int(round(knee[1]))
        cv.put(kx - 1, ky, ST[6])
        cv.put(kx, ky, ST[4])


def arm_small(cv, shoulder, hand, depth):
    elbow, wrist = ik(shoulder, hand, UPPER, FORE, 1)
    limb(cv, shoulder, elbow, 1.38, "denim", depth)
    limb(cv, elbow, wrist, 1.28, "steel", depth)
    wx, wy = int(round(wrist[0])), int(round(wrist[1]))
    if depth > 0:
        for dx, dy in ((0, 0), (-1, 0), (0, 1)):
            cv.put(wx + dx, wy + dy, H[2])
    else:
        cv.put(wx + 1, wy, G[7])  # gilt wrist cuff
        for dx, dy, col in ((0, 0, H[4]), (-1, 0, H[5]), (0, 1, H[2]), (-1, 1, H[3])):
            cv.put(wx + dx, wy + dy, col)
    return (wrist[0] - 0.5, wrist[1])


def revolver_small(cv, grip, angle_deg, flash=False, glow=None, open_cyl=False):
    """Crisp player-scale rusted six-shooter (~11 game px barrel) with brass sight, cylinder ring, & oak grip."""
    xf = Xf.pose(angle_deg, (0.0, 0.0), grip)
    barrel = 5.2
    bx = -1.6 - barrel
    grip_poly = Poly([(-0.2, -0.3), (1.8, -0.3), (2.9, 2.5), (2.2, 3.6), (0.5, 3.6), (-0.2, 2.0)])
    frame_poly = box(-2.0, -3.1, 1.4, 0.4)
    barrel_poly = box(bx, -3.0, -1.6, -1.2)
    cyl_poly = Ellipse(-0.6, 1.3, 1.7, 1.6) if open_cyl else box(-1.8, -3.4, 0.9, 0.2)

    sil = cv.part(xf, Union(grip_poly, frame_poly, barrel_poly, cyl_poly), "steel",
                  face((-0.45, -0.6, 0.68), lo=2, hi=6, ramp_len=9, fixed=True), rust=0.32, seed=17)
    cv.part(xf, grip_poly, "oak", face((-0.5, -0.35, 0.8), lo=2, hi=5, ramp_len=6, fixed=True), outline=False, clip=sil, rust=0.0)

    # Brass cylinder band & front sight
    for y in (-2.8, -1.6):
        q = P(xf, (-1.4, y))
        if q in sil and not open_cyl:
            cv.put(q[0], q[1], G[7 if y < -2.0 else 5])
    for k in range(int(barrel)):
        q = P(xf, (bx + 0.5 + k, -2.3))
        if q in sil:
            cv.put(q[0], q[1], G[7] if k == 0 else (ST[7] if k % 2 == 0 else C[3]))
    qs = P(xf, (bx + 0.6, -3.4))
    cv.put(qs[0], qs[1], G[7])
    qh = P(xf, (1.5, -3.5))
    cv.put(qh[0], qh[1], ST[6])

    if flash and glow is not None:
        m = xf.fwd((bx - 0.8, -2.1))
        mx, my = int(math.floor(m[0])), int(math.floor(m[1]))
        for dx, dy, col in ((0, 0, E[3]), (-1, 0, E[3]), (-2, 0, E[2]), (-1, -1, E[2]), (-1, 1, E[2]), (-3, 0, E[1])):
            cv.put_glow(mx + dx, my + dy, col)
            glow.put_glow(mx + dx, my + dy, col)
    return xf.fwd((bx - 0.3, -2.1))


def holster_small(cv, hip):
    hx, hy = int(round(hip[0])) - 1, int(round(hip[1]))
    for dx, dy, col in ((0, -1, OK[4]), (1, -1, G[6]),
                        (-1, 0, H[0]), (0, 0, H[4]), (1, 0, H[2]),
                        (-1, 1, H[0]), (0, 1, H[3]), (1, 1, H[1]),
                        (0, 2, H[0]), (1, 2, H[0])):
        cv.put(hx + dx, hy + dy, col)


def body(mid, glow, p):
    ox, oy = -p.lean, p.bob
    stamp(mid, TORSO_TEMPLATE, -4 + ox, -13 + oy)
    stamp(mid, HEAD_TEMPLATE, -7 + ox, -23 + oy)

    # Fluttering crimson bandana tails behind the neck
    tx, ty = 5 + ox, -16 + oy - p.tails
    mid.put(tx, ty, K[3])
    mid.put(tx + 1, ty, K[2])
    mid.put(tx + 1, ty + 1, K[1])

    # Glowing ember automaton optics inside visor slit
    vy = -17 + oy
    for ex, col in ((-4 + ox, E[3]), (-3 + ox, E[2]), (-1 + ox, E[3]), (0 + ox, E[2])):
        mid.put_glow(ex, vy, col)
        glow.put_glow(ex, vy, col)

    return ((SHOULDER_NEAR[0] + ox, SHOULDER_NEAR[1] + oy),
            (SHOULDER_FAR[0] + ox, SHOULDER_FAR[1] + oy),
            (HIP_NEAR[0] + ox, HIP_NEAR[1] + oy),
            (HIP_FAR[0] + ox, HIP_FAR[1] + oy))


def frame(p):
    far, mid, near, glow = Canvas(), Canvas(), Canvas(), Canvas()
    hip_near = (HIP_NEAR[0] - p.lean, HIP_NEAR[1] + p.bob)
    leg_small(mid, hip_near, p.near_foot[0] - p.lean, p.near_foot[1], 0)
    finish(mid)
    sh_near, sh_far, _, hip_far = body(mid, glow, p)
    if p.aim is None and not p.reload:
        holster_small(mid, hip_near)
    leg_small(far, hip_far, p.far_foot[0] - p.lean, p.far_foot[1], 1)
    muzzle = None
    if p.aim is not None:
        a = math.radians(p.aim)
        reach = UPPER + FORE - 0.3
        hand = (sh_near[0] - math.cos(a) * reach + p.recoil, sh_near[1] + math.sin(a) * reach)
        fist = arm_small(near, sh_near, hand, 0)
        muzzle = revolver_small(near, (fist[0] + 0.3, fist[1] - 0.3), -p.aim + (15.0 if p.recoil else 0.0),
                                flash=p.flash, glow=glow)
        arm_small(far, sh_far, (sh_far[0] + 0.6, sh_far[1] + 3.8), 1)
    elif p.reload:
        fist = arm_small(near, sh_near, (p.near_hand[0] - p.lean, p.near_hand[1] + p.bob), 0)
        revolver_small(near, (fist[0] + 0.2, fist[1] - 0.3), -50.0, open_cyl=True)
        arm_small(far, sh_far, (p.far_hand[0] - p.lean, p.far_hand[1] + p.bob), 1)
    else:
        arm_small(near, sh_near, (p.near_hand[0] - p.lean, p.near_hand[1] + p.bob), 0)
        arm_small(far, sh_far, (p.far_hand[0] - p.lean, p.far_hand[1] + p.bob), 1)
    for cv in (far, near):
        finish(cv)
    for cv in (far, mid, near):
        for q, col in list(cv.px.items()):
            if col == G[3]:
                cv.px[q] = G[4]
            elif col == D[1]:
                cv.px[q] = D[2]
            elif col == OK[4]:
                cv.px[q] = H[4]
    return far, mid, near, glow, muzzle


WALK = 6
STRIDE = 3.6
RUN_STRIDE = 4.8


def cycle_foot(phase, n, stride, lift):
    t = (phase % n) / n
    if t < 0.5:
        return (stride / 2 - stride * (t / 0.5), 0.0)
    u = (t - 0.5) / 0.5
    return (-stride / 2 + stride * u, round(lift * math.sin(math.pi * u)))


def walk_pose(k):
    nf, ff = cycle_foot(k, WALK, STRIDE, 1.3), cycle_foot(k + WALK // 2, WALK, STRIDE, 1.3)
    swing = 1 if k in (1, 2) else (-1 if k in (4, 5) else 0)
    return Pose(bob=1 if k in (1, 2, 4, 5) else 0, near_foot=(nf[0] - 1.1, nf[1]), far_foot=(ff[0] + 1.3, ff[1]),
                near_hand=(-3.2 - swing * 0.7, -8.8), far_hand=(2.6 + swing * 0.7, -9.2), tails=1 if k in (1, 2, 4, 5) else 0)


def reload_pose(k):
    nf, ff = cycle_foot(k, WALK, RUN_STRIDE, 1.8), cycle_foot(k + WALK // 2, WALK, RUN_STRIDE, 1.8)
    return Pose(bob=1 if k % 3 == 1 else 0, lean=1, near_foot=(nf[0] - 1.2, nf[1]), far_foot=(ff[0] + 1.3, ff[1]),
                near_hand=(-4.2, -10.8), far_hand=(-2.4 + (1 if k % 3 == 1 else 0), -10.4), reload=True, tails=1 if k % 3 == 2 else 0)


FRAMES = ([("Walk%d" % k, walk_pose(k)) for k in range(WALK)]
          + [("Aim%d" % k, Pose(aim=a, near_foot=(-1.8, 0.0), far_foot=(1.8, 0.0))) for k, a in enumerate(AIM_ANGLES)]
          + [("Shoot%d" % k, Pose(aim=a, recoil=1, flash=True, near_foot=(-1.8, 0.0), far_foot=(1.8, 0.0), tails=1)) for k, a in enumerate(AIM_ANGLES)]
          + [("Reload%d" % k, reload_pose(k)) for k in range(WALK)])
INDEX = {n: k for k, (n, _) in enumerate(FRAMES)}


HEADINGS = 16


def bullet(heading_deg, cell=7):
    cv = Canvas()
    c = (cell - 1) / 2.0
    xf = Xf.pose(heading_deg, (0.0, 0.0), (c + 0.5, c + 0.5))
    cv.part(xf, Ellipse(-0.6, 0.0, 1.6, 1.05), "steel", flat(4, bevel=False), rust=0.0)
    cv.part(xf, Ellipse(0.9, 0.0, 1.5, 1.05), "copper", dome(0.4, -0.4, 1.8, lo=2, hi=4, fixed=True), outline=False, rust=0.0)
    return to_image(cv.px, 0, 0, cell, cell)


def crop(px):
    xs = [x for (x, _) in px]
    ys = [y for (_, y) in px]
    x0, y0 = min(xs), min(ys)
    return to_image(px, x0, y0, max(xs) - x0 + 1, max(ys) - y0 + 1)


def gores():
    _, mid, _, _, _ = frame(dict(FRAMES)["Walk0"])
    _, _, near_aim, _, _ = frame(dict(FRAMES)["Aim0"])
    return {
        "BrassBandit_GoreHat": crop({q: c for q, c in mid.px.items() if q[1] <= -19}),
        "BrassBandit_GoreHead": crop({q: c for q, c in mid.px.items() if -18 <= q[1] <= -13}),
        "BrassBandit_GoreGun": crop({q: c for q, c in near_aim.px.items() if q[0] <= -7}),
    }


def write_rig(path, cell, muzzles):
    w, h, ox, oy = cell
    m = ["MuzzleLevelX = %d, MuzzleLevelY = %d" % (round(muzzles[0][0] * 2), round(muzzles[0][1] * 2)),
         "MuzzleUpX = %d, MuzzleUpY = %d" % (round(muzzles[1][0] * 2), round(muzzles[1][1] * 2)),
         "MuzzleDownX = %d, MuzzleDownY = %d" % (round(muzzles[2][0] * 2), round(muzzles[2][1] * 2))]
    L = ["// <auto-generated> by art/oldbrasstown/make_bandit_art.py - do not edit by hand. </auto-generated>",
         "namespace Cogpunk.Content.OldBrassTown.NPCs",
         "{",
         "\t/// <summary>The Brass Bandit's grid sheets (game px, left-facing): far, middle, near planes and the glow, equal cells",
         "\t/// with 2 px under each; the origin is the ground point under its hips. Aim and Shoot hold three frames each: level, up",
         "\t/// and down (<see cref=\"AimAngle\"/> degrees); the muzzles are from the origin, facing left.</summary>",
         "\tpublic static class BrassBanditRigData",
         "\t{",
         "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d;" % (w * 2, h * 2, ox * 2, oy * 2, len(FRAMES)),
         "\t\tpublic const int Walk = 0, WalkFrames = %d, Aim = %d, AimFrames = 3, Shoot = %d, ShootFrames = 3, Reload = %d, ReloadFrames = %d;"
         % (WALK, INDEX["Aim0"], INDEX["Shoot0"], INDEX["Reload0"], WALK),
         "\t\tpublic const int AimAngle = %d;" % abs(int(AIM_ANGLES[1])),
         "\t\t/// <summary>Game px a planted foot slides back per walk frame (the stride over half the cycle).</summary>",
         "\t\tpublic const int WalkStep = %d, RunStep = %d;" % (max(2, round(STRIDE * 2 / (WALK / 2))), max(3, round(RUN_STRIDE * 2 / (WALK / 2)))),
         "\t\tpublic const int %s;" % ", ".join(m),
         "\t\t/// <summary>Headings of the rusty bullet's sheet (0 = flying right, clockwise).</summary>",
         "\t\tpublic const int BulletHeadings = %d;" % HEADINGS,
         "\t}",
         "}"]
    with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", path)


def export_all():
    frames = [frame(p) for _, p in FRAMES]
    cell = fit_cell([fr[:3] for fr in frames])
    for suffix, idx in (("_Far", 0), ("", 1), ("_Near", 2)):
        export(grid_layer([fr[idx] for fr in frames], cell), OUT + "NPCs/BrassBandit%s.png" % suffix)
    export(grid_layer([fr[3] for fr in frames], cell, glow=True), OUT + "NPCs/BrassBandit_Glow.png")
    write_rig(OUT + "NPCs/BrassBanditRigData.cs", cell, [frames[INDEX["Aim%d" % k]][4] for k in range(3)])
    export(vertical([bullet(k * 360.0 / HEADINGS) for k in range(HEADINGS)]), OUT + "Projectiles/RustyBullet.png")
    for name, im in gores().items():
        export(im, OUT + "Gores/" + name + ".png")


def preview(path):
    cw, ch = 36, 30
    cols = 6
    rows = (len(FRAMES) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, ch * rows * 2), (0, 0, 0, 0))
    for half, bg in ((0, (36, 40, 48, 255)), (1, (150, 180, 210, 255))):
        tile = Image.new("RGBA", (cw * cols, ch * rows), bg)
        for k, (_, p) in enumerate(FRAMES):
            far, mid, near, glow, _ = frame(p)
            t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            for cv in (far, mid, near, glow):
                t.alpha_composite(to_image(cv.px, -cw // 2 - 3, -ch + 3, cw, ch))
            tile.alpha_composite(t, ((k % cols) * cw, (k // cols) * ch))
        sheet.paste(tile, (0, half * ch * rows))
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
