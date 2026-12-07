"""Multiplane pixel-art generator for Mechactus (0.23.0, T5 Desert secret boss of 'thats punk!').
Run from the repo root:

    python -P art/bosses/mechactus/make_mechactus_art.py [--preview FILE]

Design (user, 2026-12-07): "Mechactus, a powerfull mecha with cactus miniguns that shoot spikes and a cactus missile
launcher on the back ... size should be arround 4x player size". Pose, heavy hunched mecha proportions, digitigrade
legs, sunken armored visor head, twin under-slung rotary gatling arms with dangling cables, and angled back launcher
pods are inspired by the user's reference mech animation (rebuilt from scratch in Cogpunk's palette, never traced).

Size: ~82 art px tall (164 game px = 3.9x-4.0x the 42 px Terraria player), 3/4 side view facing left, 3 parallax planes
(_Far, base, _Near) + _Glow + pre-rendered _ShoulderGun (13 angles, -60..+60 deg) + _Shield + projectiles + gores +
boss head icon + summon item + crafting manual.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "oldbrasstown"))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
from westbots import (RAMP, Xf, Poly, Ellipse, Capsule, Union, box, Canvas, flat, dome, face, cyl, ik, level, lit,
                      texture, finish, limb, P, _hash)  # noqa: E402
from pixkit import export  # noqa: E402

OUT_BOSS = "Content/Bosses/Mechactus/"
OUT_PROJ = OUT_BOSS + "Projectiles/"
OUT_GORE = OUT_BOSS + "Gores/"
OUT_ITEM = OUT_BOSS + "Items/"
OUT_MANUAL = "Content/Manuals/Items/"

ST = RAMP["steel"]       # 9 steps: heavy armored gunmetal mecha chassis (ties to Metal Cactus)
FG = RAMP["frog"]        # 8 steps: ribbed saguaro cactus plating & rotary cactus drums
CC = RAMP["cactus"]      # 5 steps: vivid cactus highlights
GL = RAMP["gilt"]        # 10 steps: brass muzzle collars, pistons, rivets, hazard trim
CR = RAMP["crimson"]     # 6 steps: desert cactus-flower markings & warning stripes
EM = RAMP["ember"]       # 4 steps: visor eye glow, rocket thrusters, heated vents
IV = RAMP["ivory"]       # 6 steps: cactus spines & needles
SM = RAMP["steam"]       # 4 steps: bright specular / core white

# Cell geometry (1x art px -> exported 2x nearest-neighbor)
CW1, CH1 = 104, 92       # 208 x 184 game px
OX1, OY1 = 58, 86        # ground origin in 1x cell -> 116, 172 in game px
COLUMNS = 4
WALK_STEP = 4            # game px per walk frame step

# Shoulder gun overlay cell (1x -> 2x): 13 angles from -60 to +60 deg in 10-deg steps
SG_MIN, SG_STEP, SG_FRAMES, SG_COLS = -60, 10, 13, 5
SG_CW1, SG_CH1 = 36, 30
SG_OX1, SG_OY1 = 16, 16  # local pivot at shoulder mount (-2, -73 art px -> -4, -146 game px)
SHOULDER_MOUNT_1X = (-2, -73)


def to_cell(cv, cw=CW1, ch=CH1, ox=OX1, oy=OY1, glow_only=False):
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    px = img.load()
    src = cv.glow if glow_only else cv.px
    for (x, y), col in src.items():
        if not glow_only and (x, y) in cv.glow:
            pass
        ix, iy = x + ox, y + oy
        if 0 <= ix < cw and 0 <= iy < ch:
            px[ix, iy] = col + (255,)
    return img


def pack_grid(cells, cols, gap=1):
    """Packs 1x cells with `gap` 1x padding (becomes 2 px at 2x export)."""
    if not cells:
        return Image.new("RGBA", (2, 2), (0, 0, 0, 0))
    cw, ch = cells[0].size
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * (cw + gap), rows * (ch + gap)), (0, 0, 0, 0))
    for k, c in enumerate(cells):
        sheet.alpha_composite(c, ((k % cols) * (cw + gap), (k // cols) * (ch + gap)))
    return sheet


def shade_panel(lo, hi, rib_period=0, seed=7, r=13.0, cx=-2.5, cy=-3.0):
    """Structured armor-plate & cactus-rib shader in local part space (zero flicker across frames, D4 rule 17 & 19)."""
    def f(i):
        dx = max(-0.95, min(0.95, (i.lx - cx) / r))
        dy = max(-0.95, min(0.95, (i.ly - cy) / r))
        d2 = min(0.96, dx * dx + dy * dy)
        d = lit(dx, dy, math.sqrt(1.0 - d2))
        base = level(d, lo, hi, 1.45) + i.bevel()
        gx, gy = int(math.floor(i.lx + 128.0)), int(math.floor(i.ly + 128.0))
        if rib_period > 0:
            rx = gx % rib_period
            if rx == 0:
                base -= 1
            elif rx == 1:
                base += 1
        # Crisp Metal-Slug armor plate seams & rivets in local space (2-step accents survive soften_orphans, patches <= 3.4 px)
        if (gy % 4 == 0 and gx % 3 != 1) or (gx % 5 == 0 and gy % 3 == 0):
            base -= 2 if (gx + gy) % 2 == 0 else 1
        else:
            h = _hash(gx, gy, seed)
            if h < 0.22:
                base += 2 if h < 0.09 else 1
            elif h > 0.78:
                base -= 2 if h > 0.91 else 1
        return max(1, min(hi, base))
    return f


def put_px(cv, x, y, col, is_glow=False):
    cv.px[(int(x), int(y))] = col
    if is_glow:
        cv.glow[(int(x), int(y))] = col


def draw_spine(cv, x, y, dx, dy, dark=False):
    c0 = IV[2] if dark else IV[4]
    c1 = IV[4] if dark else IV[5]
    put_px(cv, x, y, c0)
    put_px(cv, x + dx, y + dy, c1)


def draw_mech_leg(cv, hip, foot, knee_bend, is_far=False, rocket_on=False, glow_cv=None):
    """Digitigrade (reverse-knee) heavy mecha leg like the reference: armored upper thigh, backward-angled knee joint,
    thick shin armor plate with crimson stripe, and wide two-toed mechanical foot."""
    d_step = 1 if is_far else 0
    hx, hy = hip
    fx, fy = foot
    # Reverse/digitigrade knee + ankle geometry
    mid_y = (hy + fy) * 0.5
    kx = hx - 6.0 - knee_bend * 1.5
    ky = mid_y - 3.0
    ax = fx + 5.0
    ay = fy - 4.5

    # Hydraulic under-struts (steel + gilt piston rod)
    limb(cv, (hx, hy), (kx, ky), 4.2, "steel", d_step, lo=2, hi=7 - d_step)
    limb(cv, (kx, ky), (ax, ay), 3.6, "steel", d_step, lo=2, hi=7 - d_step)
    if not is_far:
        limb(cv, (hx + 2, hy + 2), (kx + 2, ky + 1), 1.6, "gilt", 0, lo=3, hi=7, outline=False)
        limb(cv, (kx + 1, ky + 2), (ax + 1, ay - 1), 1.5, "gilt", 0, lo=3, hi=8, outline=False)

    # Bulky beveled thigh armor shell (fixed in leg frame)
    txf = Xf.pose(0.0, (0.0, 0.0), (round((hx + kx) * 0.5), round((hy + ky) * 0.5)))
    thigh_poly = Poly([(-7, -7), (6, -8), (8, 3), (2, 8), (-8, 5)])
    cv.part(txf, thigh_poly, "steel", shade_panel(2, 6 - d_step, rib_period=3, seed=11, r=9.0), outline=True, rust=0.15)
    if not is_far:
        # Cactus-green armor inset + crimson warning chevron on thigh
        cv.part(txf, box(-5, -4, 3, 2), "frog", shade_panel(2, 6, rib_period=2, seed=12, r=6.0), outline=True, rust=0.0)
        put_px(cv, round((hx + kx) * 0.5) - 2, round((hy + ky) * 0.5) - 4, CR[4])
        put_px(cv, round((hx + kx) * 0.5) - 1, round((hy + ky) * 0.5) - 3, CR[3])
        put_px(cv, round((hx + kx) * 0.5) + 3, round((hy + ky) * 0.5) - 5, GL[7])

    # Shin armor grieve
    sxf = Xf.pose(0.0, (0.0, 0.0), (round((kx + ax) * 0.5), round((ky + ay) * 0.5)))
    shin_poly = Poly([(-6, -6), (5, -5), (7, 5), (-4, 6)])
    cv.part(sxf, shin_poly, "frog" if not is_far else "steel",
            shade_panel(2, (6 if not is_far else 6 - d_step), rib_period=3, seed=19), outline=True)
    if not is_far:
        sx0, sy0 = round((kx + ax) * 0.5), round((ky + ay) * 0.5)
        put_px(cv, sx0 - 2, sy0, CR[4])
        put_px(cv, sx0 - 1, sy0 + 1, CR[3])
        put_px(cv, sx0 + 2, sy0 - 2, GL[7])

    # Wide 2-toed mechanical stomp foot (planted flat on fy)
    fxf = Xf.pose(0.0, (0.0, 0.0), (round(fx), round(fy)))
    foot_poly = Poly([(-10, -1), (-7, -5), (4, -6), (9, -4), (11, -1), (-10, 0)])
    cv.part(fxf, foot_poly, "steel", shade_panel(1, 6 - d_step, rib_period=4, seed=23), outline=True)
    # Toe claw separator & gilt ankle bolt
    fx_i, fy_i = round(fx), round(fy)
    put_px(cv, fx_i - 5, fy_i - 2, ST[0])
    put_px(cv, fx_i - 5, fy_i - 3, ST[1])
    put_px(cv, fx_i + 2, fy_i - 4, GL[6 - d_step])

    # Foot rocket flames when hovering (Attack 7)
    if rocket_on and glow_cv is not None:
        for rx_off in (-3, 0, 3):
            put_px(glow_cv, fx_i + rx_off, fy_i + 1, EM[3], is_glow=True)
            put_px(glow_cv, fx_i + rx_off, fy_i + 2, EM[2], is_glow=True)
            put_px(glow_cv, fx_i + rx_off, fy_i + 3, EM[1], is_glow=True)
        put_px(glow_cv, fx_i, fy_i + 4, SM[2], is_glow=True)


def draw_missile_pod(cv, glow_cv, base_xy, is_far=False, smoke_flare=False):
    """Angled back Cactus Missile launcher tube tilted up-right behind the hunched shoulders (tops reach y=-82 -> 164 game px!)."""
    bx, by = round(base_xy[0]), round(base_xy[1])
    d = 1 if is_far else 0
    xf = Xf.pose(-0.55, (0.0, 0.0), (bx, by))
    # Heavy armored launcher pod box
    cv.part(xf, box(-5, -15, 5, 4), "steel", shade_panel(1, 6 - d, rib_period=3, seed=31, r=9.0), outline=True, rust=0.15)
    # Ribbed saguaro warhead dome protruding from pod mouth + crimson tip
    cv.part(xf, box(-4, -19, 4, -13), "frog", shade_panel(2, 6 - d, rib_period=2, seed=37, r=6.0), outline=True, rust=0.0)
    # Brass collar ring & side vents
    cv.part(xf, box(-5, -13, 5, -10), "gilt", shade_panel(2, 7 - d, seed=41, r=7.0), outline=True, rust=0.0)
    tx, ty = P(xf, (0.0, -18.0))
    put_px(cv, tx, ty, CR[4 - d])
    put_px(cv, tx + 1, ty, CR[3 - d])
    if not is_far:
        sp1 = P(xf, (-4, -17))
        sp2 = P(xf, (4, -17))
        draw_spine(cv, sp1[0], sp1[1], -1, -1)
        draw_spine(cv, sp2[0], sp2[1], 1, -1)
        if glow_cv is not None:
            lx, ly = P(xf, (0.0, -6.0))
            put_px(glow_cv, lx, ly, EM[3 if smoke_flare else 2], is_glow=True)


def draw_cactus_minigun(cv, glow_cv, shoulder_xy, angle_deg, spin_phase=0, is_far=False, hot=False):
    """Under-slung multi-barrel Cactus Minigun arm slung low at waist height like the reference mecha:
    heavy upper actuator, ribbed green cactus ammo drum, long 4-barrel rotary gatling cluster with cooling vents,
    twin brass barrel clamps, crimson decal chevron, cactus needles, and thick hanging hydraulic cable!"""
    sx, sy = shoulder_xy
    d = 1 if is_far else 0
    rad = math.radians(angle_deg)
    # Upper arm & low-slung elbow actuator (drops gun down to waist/lower-chest height!)
    ex = sx - 2.0 + 2.0 * math.cos(rad + 1.2)
    ey = sy + 13.0
    limb(cv, (sx, sy), (ex, ey), 4.2, "steel", d, lo=2, hi=6 - d)

    # Forearm + rotary minigun housing pivoted at elbow `ex, ey`, pointing left (-x is forward)
    gxf = Xf.pose(-rad, (0.0, 0.0), (round(ex), round(ey)))

    # Bulky ribbed cactus ammo drum & heavy steel receiver block
    cv.part(gxf, box(-13, -6, 7, 6), "frog", shade_panel(2, 6 - d, rib_period=3, seed=53, r=9.0), outline=True, rust=0.0)
    cv.part(gxf, box(-5, -7, 6, -2), "steel", shade_panel(2, 6 - d, seed=59, r=8.0), outline=True, rust=0.15)

    # Long multi-barrel rotary gatling cluster extending boldly forward (-35 .. -12)
    cv.part(gxf, box(-35, -5, -12, 5), "steel", shade_panel(1, 6 - d, seed=61, r=11.0), outline=True, rust=0.1)
    # Distinct separated rotary barrels + dark flutes & spin phase offset
    b_off = 1 if (spin_phase % 2 == 1) else 0
    for bx_local in range(-33, -13):
        p_top = P(gxf, (bx_local, -3 + b_off))
        p_gap1 = P(gxf, (bx_local, -1))
        p_mid = P(gxf, (bx_local, 0 + b_off))
        p_gap2 = P(gxf, (bx_local, 2))
        p_bot = P(gxf, (bx_local, 3 - b_off))
        put_px(cv, p_top[0], p_top[1], ST[6 - d if bx_local % 3 != 0 else 5 - d])
        put_px(cv, p_gap1[0], p_gap1[1], ST[0])
        put_px(cv, p_mid[0], p_mid[1], ST[5 - d])
        put_px(cv, p_gap2[0], p_gap2[1], ST[0])
        put_px(cv, p_bot[0], p_bot[1], ST[3 - d])

    # Twin brass barrel-clamp collars + dark muzzle ports
    cv.part(gxf, box(-23, -5.5, -20, 5.5), "gilt", shade_panel(2, 8 - d, seed=67, r=6.0), outline=True, rust=0.0)
    cv.part(gxf, box(-34, -5.5, -31, 5.5), "gilt", shade_panel(2, 8 - d, seed=71, r=6.0), outline=True, rust=0.0)

    if not is_far:
        # Crimson decal chevron along receiver + ivory cactus needles on ammo drum
        for cx_l, cy_l in ((-10, -2), (-9, -1), (-8, -2), (-7, -1), (-6, -2)):
            cp = P(gxf, (cx_l, cy_l))
            put_px(cv, cp[0], cp[1], CR[4])
        for sp_x in (-11, -7, -3):
            sp = P(gxf, (sp_x, -6))
            draw_spine(cv, sp[0], sp[1], 0, -1)
        if hot and glow_cv is not None:
            for hx_l in (-29, -26, -17):
                hp = P(gxf, (hx_l, 0))
                put_px(glow_cv, hp[0], hp[1], EM[3], is_glow=True)

    # Thick hanging hydraulic / ammo feed cable loop under the gatling gun (signature silhouette detail from reference!)
    c_start = P(gxf, (4, 6))
    c_mid = P(gxf, (-7, 13))
    c_end = P(gxf, (-18, 5))
    for step in range(15):
        u = step / 14.0
        qx = (1 - u) ** 2 * c_start[0] + 2 * (1 - u) * u * c_mid[0] + u ** 2 * c_end[0]
        qy = (1 - u) ** 2 * c_start[1] + 2 * (1 - u) * u * c_mid[1] + u ** 2 * c_end[1]
        ix, iy = round(qx), round(qy)
        put_px(cv, ix, iy, ST[1 if is_far else 3])
        put_px(cv, ix, iy + 1, ST[0 if is_far else 1])

    muzzle = P(gxf, (-36.0, 0.0))
    return muzzle


def draw_torso_and_head(mid_cv, near_cv, glow_cv, body_xy, eyes_mode="on", lean_deg=0.0):
    """Hunched armored cactus-mecha torso with sunken forward-jutting visor head nestled BETWEEN the massive shoulders
    (matching the menacing hunched silhouette of mech_example.mp4, rebuilt in Cogpunk gunmetal + saguaro + gilt)."""
    bx, by = round(body_xy[0]), round(body_xy[1])
    bxf = Xf.pose(math.radians(lean_deg), (0.0, 0.0), (bx, by))

    # Articulated pelvis core, twin brass waist hydraulic pistons & armored hip tassets (no flat cylinder!)
    pelvis = Poly([(-10, -38), (11, -38), (8, -26), (-8, -26)])
    mid_cv.part(bxf, pelvis, "steel", shade_panel(1, 5, rib_period=3, seed=73, r=9.0), outline=True, rust=0.2)
    # Armored front groin plate & side cactus-green hip tasset
    mid_cv.part(bxf, Poly([(-11, -37), (-3, -37), (-5, -27), (-10, -28)]), "frog",
                shade_panel(2, 5, rib_period=2, seed=75, r=6.0), outline=True, rust=0.0)
    # Brass hydraulic waist pistons & hazard belt
    mid_cv.part(bxf, box(-12, -41, 11, -37), "gilt", shade_panel(2, 7, rib_period=3, seed=79, r=9.0), outline=True, rust=0.0)
    for px_l in (-6, 3):
        p_top = P(bxf, (px_l, -42))
        p_bot = P(bxf, (px_l, -32))
        limb(mid_cv, p_top, p_bot, 1.5, "gilt", 0, lo=3, hi=8, outline=False)

    # Massive hunched barrel torso (-20..+17, -73..-40): high hunched back + ribbed saguaro cactus core + gunmetal armor
    hunch_back = Poly([(-17, -68), (-4, -74), (13, -72), (18, -52), (12, -40), (-15, -40), (-20, -54)])
    mid_cv.part(bxf, hunch_back, "frog", shade_panel(2, 6, rib_period=3, seed=83, r=15.0), outline=True, rust=0.0)

    # Heavy gunmetal steel chest & upper-hunch cowling plates (lo=1..6, gritty dark-to-mid steel, not white!)
    sternum = Poly([(-20, -64), (-5, -70), (4, -66), (2, -43), (-16, -42), (-21, -53)])
    mid_cv.part(bxf, sternum, "steel", shade_panel(2, 6, rib_period=4, seed=89, r=12.0), outline=True, rust=0.2)
    # Cactus spines sprouting along the top hunch ridge + crimson desert-flower crest
    for sx_l, sy_l, sdx in ((-4, -74, -1), (1, -74, 0), (7, -73, 1)):
        sp = P(bxf, (sx_l, sy_l))
        draw_spine(mid_cv, sp[0], sp[1], sdx, -1)
    fl1, fl2, fl3 = P(bxf, (-2, -75)), P(bxf, (-1, -76)), P(bxf, (0, -75))
    put_px(mid_cv, fl1[0], fl1[1], CR[3])
    put_px(mid_cv, fl2[0], fl2[1], CR[5])
    put_px(mid_cv, fl3[0], fl3[1], CR[4])

    # Crimson chest radiator vents & brass bolts
    for vx, vy in ((-16, -50), (-15, -50), (-16, -47), (-15, -47)):
        vp = P(bxf, (vx, vy))
        put_px(mid_cv, vp[0], vp[1], CR[4])
    for rx, ry in ((-6, -63), (-6, -46), (6, -62), (8, -48)):
        rp = P(bxf, (rx, ry))
        put_px(mid_cv, rp[0], rp[1], GL[7])

    # Sunken armored visor-head jutting FORWARD and LOW between the shoulders (-24..-8, -69..-54)!
    head_dome = Poly([(-24, -63), (-20, -69), (-9, -69), (-6, -62), (-7, -54), (-23, -54)])
    mid_cv.part(bxf, head_dome, "steel", shade_panel(2, 7, rib_period=3, seed=97, r=8.0, cx=-16, cy=-63), outline=True, rust=0.1)
    # Cactus brow crest over visor
    mid_cv.part(bxf, box(-21, -70, -11, -67), "frog", shade_panel(2, 6, rib_period=2, seed=101, r=6.0, cx=-16, cy=-68), outline=True, rust=0.0)
    # Deep recessed dark visor cavity
    for vx in range(-23, -11):
        for vy in range(-64, -58):
            vp = P(bxf, (vx, vy))
            put_px(mid_cv, vp[0], vp[1], ST[0 if vy in (-64, -59) else 1])

    # Visor eyes state: "off" (intro fall/crouch), "dim" (stun/wreck), "flare" (intro ignition!), "on" (combat!)
    if eyes_mode in ("on", "flare", "dim") and glow_cv is not None:
        e_main = EM[3] if eyes_mode != "dim" else EM[1]
        e_sub = EM[2] if eyes_mode != "dim" else EM[0]
        for vx in (-21, -20, -16, -15):
            ep = P(bxf, (vx, -61))
            ep2 = P(bxf, (vx, -60))
            put_px(mid_cv, ep[0], ep[1], e_main)
            put_px(glow_cv, ep[0], ep[1], e_main, is_glow=True)
            put_px(glow_cv, ep2[0], ep2[1], e_sub, is_glow=True)
        if eyes_mode == "flare":
            # Dramatic horizontal & vertical visor-ignition flare!
            for fx_off in range(-26, -9):
                fp = P(bxf, (fx_off, -61))
                put_px(glow_cv, fp[0], fp[1], SM[3] if -22 <= fx_off <= -14 else EM[3], is_glow=True)
            for fy_off in (-64, -63, -62, -60, -59, -58):
                fp = P(bxf, (-18, fy_off))
                put_px(glow_cv, fp[0], fp[1], EM[3], is_glow=True)

    # Near plane: Massive hunched cactus-armored shoulder pauldron towering at (5, -61) with crimson decal & spines!
    pxf = Xf.pose(math.radians(lean_deg), (0.0, 0.0), P(bxf, (5, -61)))
    pauldron = Ellipse(0, 0, 12.0, 11.5)
    near_cv.part(pxf, pauldron, "frog", shade_panel(2, 6, rib_period=3, seed=107, r=11.0), outline=True, rust=0.0)
    # Heavy steel & gilt lower pauldron rim + crimson war-stripe chevron (inspired by reference shoulder emblem!)
    near_cv.part(pxf, box(-11, 4, 11, 9), "steel", shade_panel(2, 6, rib_period=3, seed=109, r=9.0), outline=True, rust=0.15)
    near_cv.part(pxf, box(-10, 3, 10, 5), "gilt", shade_panel(2, 7, seed=111, r=9.0), outline=True, rust=0.0)
    for dx, dy, col in ((-5, -3, CR[4]), (-4, -4, CR[5]), (-3, -3, CR[4]), (-2, -2, CR[3]), (-1, -3, CR[4]), (0, -4, CR[5]),
                        (-6, 7, GL[7]), (0, 7, GL[7]), (6, 7, GL[7])):
        pp = P(pxf, (dx, dy))
        put_px(near_cv, pp[0], pp[1], col)
    # Sharp ivory cactus spines protruding around pauldron dome
    for sx_l, sy_l, sdx, sdy in ((-7, -9, -1, -1), (-1, -11, 0, -1), (6, -10, 1, -1), (11, -3, 1, 0)):
        sp = P(pxf, (sx_l, sy_l))
        draw_spine(near_cv, sp[0], sp[1], sdx, sdy)


def render_pose(body_dx=0, body_dy=0, lean_deg=0.0,
                near_foot=(-7, 0), far_foot=(9, 0), knee_bend=0.0,
                gun_deg=0.0, spin_phase=0, eyes_mode="on",
                rocket_on=False, hot_guns=False, wreck_mode=0):
    """Renders one complete 4-layer pose (far, mid, near, glow) and returns emitter coordinates in 2x game px."""
    far_cv, mid_cv, near_cv, glow_cv = Canvas(), Canvas(), Canvas(), Canvas()

    if wreck_mode == 2:
        # Frame 33: Collapsed smoking mech chassis heap on the ground (like 00:14 of reference!)
        wxf = Xf.pose(0.0, (0.0, 0.0), (0, -12))
        mid_cv.part(wxf, Poly([(-34, 10), (-26, -6), (-6, -12), (16, -10), (30, -2), (34, 10)]),
                    "steel", shade_panel(1, 6, rib_period=5, seed=131), outline=True)
        mid_cv.part(wxf, Poly([(-18, 6), (-12, -8), (10, -8), (18, 6)]),
                    "frog", shade_panel(1, 5, rib_period=3, seed=137), outline=True)
        near_cv.part(wxf, box(-38, 1, -10, 9), "steel", shade_panel(1, 6, seed=139), outline=True)
        near_cv.part(wxf, box(-28, 0, -24, 10), "gilt", shade_panel(2, 7, seed=149), outline=True)
        finish(far_cv, lit_outline=False)
        finish(mid_cv, lit_outline=True)
        finish(near_cv, lit_outline=True)
        return far_cv, mid_cv, near_cv, glow_cv, (-60, -16), (-50, -18), (12, -32)

    # Far plane: far missile pod, far leg, far minigun
    draw_missile_pod(far_cv, None, (body_dx + 6, body_dy - 66), is_far=True)
    draw_mech_leg(far_cv, (body_dx + 4, body_dy - 30), far_foot, knee_bend, is_far=True,
                  rocket_on=rocket_on, glow_cv=glow_cv)
    far_muz = draw_cactus_minigun(far_cv, glow_cv, (body_dx - 9, body_dy - 55),
                                  gun_deg - (35 if wreck_mode == 1 else 0), spin_phase, is_far=True, hot=hot_guns)

    # Middle plane: near missile pod, near leg, torso & head
    draw_missile_pod(mid_cv, glow_cv, (body_dx + 12, body_dy - 64), is_far=False, smoke_flare=hot_guns)
    draw_mech_leg(mid_cv, (body_dx - 2, body_dy - 29), near_foot, knee_bend, is_far=False,
                  rocket_on=rocket_on, glow_cv=glow_cv)
    draw_torso_and_head(mid_cv, near_cv, glow_cv, (body_dx, body_dy), eyes_mode=eyes_mode, lean_deg=lean_deg)

    # Near plane: near minigun arm (under near pauldron)
    near_gun_cv = Canvas()
    near_muz = draw_cactus_minigun(near_gun_cv, glow_cv, (body_dx + 5, body_dy - 54),
                                   gun_deg + (40 if wreck_mode == 1 else 0), spin_phase, is_far=False, hot=hot_guns)
    # Composite near gun under near pauldron so pauldron overlaps upper arm cleanly
    merged_near = Canvas()
    merged_near.px.update(near_gun_cv.px)
    merged_near.px.update(near_cv.px)
    near_cv = merged_near

    finish(far_cv, lit_outline=False)
    finish(mid_cv, lit_outline=True)
    finish(near_cv, lit_outline=True)

    pod_tip = (int(round((body_dx + 20) * 2)), int(round((body_dy - 78) * 2)))
    n_muz_2x = (int(round(near_muz[0] * 2)), int(round(near_muz[1] * 2)))
    f_muz_2x = (int(round(far_muz[0] * 2)), int(round(far_muz[1] * 2)))
    return far_cv, mid_cv, near_cv, glow_cv, n_muz_2x, f_muz_2x, pod_tip


def build_all_poses():
    poses = []

    # 1. Walk (12 frames, 0..11): step-by-step mech stomp cycle (whole-pixel body bobs!)
    # Frames 0..5: near leg lifts & steps forward while far foot slides back; Frames 6..11: far leg steps
    stride = [
        # (body_dy, near_foot, far_foot, knee)
        (0,  (-10, 0), (10, 0),  0.5),
        (-1, (-6, -3), (12, 0),  0.2),
        (-2, (-1, -5), (13, 0),  0.0),
        (-1, (-7, -3), (11, 0),  0.3),
        (0,  (-12, 0), (9, 0),   0.6),
        (1,  (-11, 0), (10, 0),  0.8),  # stomp settle!
        (0,  (-9, 0),  (11, 0),  0.5),
        (-1, (-7, 0),  (6, -3),  0.2),
        (-2, (-5, 0),  (1, -5),  0.0),
        (-1, (-6, 0),  (4, -3),  0.3),
        (0,  (-8, 0),  (9, 0),   0.6),
        (1,  (-9, 0),  (10, 0),  0.8),  # stomp settle!
    ]
    for bdy, nf, ff, kb in stride:
        poses.append(render_pose(body_dy=bdy, near_foot=nf, far_foot=ff, knee_bend=kb, gun_deg=0.0, eyes_mode="on"))

    # 2. Idle (4 frames, 12..15): seamless whole-pixel heavy hydraulic breath
    for bdy in (0, 0, -1, 0):
        poses.append(render_pose(body_dy=bdy, near_foot=(-8, 0), far_foot=(10, 0), knee_bend=0.4, eyes_mode="on"))

    # 3. Intro (4 frames, 16..19): 16=meteor drop tuck (eyes off), 17=crater crouch (eyes off), 18=half rise (eyes off), 19=eyes FLARE ON!
    poses.append(render_pose(body_dy=6, lean_deg=-10, near_foot=(-6, -4), far_foot=(8, -3), knee_bend=1.4, gun_deg=24, eyes_mode="off"))
    poses.append(render_pose(body_dy=8, lean_deg=-8, near_foot=(-10, 0), far_foot=(11, 0), knee_bend=1.8, gun_deg=28, eyes_mode="off"))
    poses.append(render_pose(body_dy=4, lean_deg=-4, near_foot=(-9, 0), far_foot=(10, 0), knee_bend=1.0, gun_deg=14, eyes_mode="off"))
    poses.append(render_pose(body_dy=0, lean_deg=0, near_foot=(-8, 0), far_foot=(10, 0), knee_bend=0.4, gun_deg=0, eyes_mode="flare"))

    # 4. Aiming & rotary barrel spin (6 frames, 20..25): 3 angles (+32 down, 0 mid, -32 up) x 2 barrel spin phases
    for g_deg in (32.0, 0.0, -32.0):
        for sp in (0, 1):
            poses.append(render_pose(body_dy=0, near_foot=(-9, 0), far_foot=(11, 0), knee_bend=0.5,
                                     gun_deg=g_deg, spin_phase=sp, eyes_mode="on", hot_guns=True))

    # 5. Steam Dash (2 frames, 26..27): 26=charge brace, 27=full-speed ram!
    poses.append(render_pose(body_dx=2, body_dy=5, lean_deg=-12, near_foot=(-11, 0), far_foot=(12, 0), knee_bend=1.4, gun_deg=18, eyes_mode="on"))
    poses.append(render_pose(body_dx=-3, body_dy=3, lean_deg=-16, near_foot=(-4, -2), far_foot=(14, -1), knee_bend=0.9, gun_deg=6, eyes_mode="flare", hot_guns=True))

    # 6. Shield Hover with foot rockets (2 frames, 28..29): hovering midair with blazing foot thrusters!
    for sp in (0, 1):
        poses.append(render_pose(body_dy=-2, near_foot=(-7, -1), far_foot=(9, -1), knee_bend=0.3,
                                 gun_deg=8, spin_phase=sp, eyes_mode="on", rocket_on=True, hot_guns=True))

    # 7. Stunned / Overheated (2 frames, 30..31): slumped low, guns drooping, dim flickering visor
    poses.append(render_pose(body_dy=6, lean_deg=-10, near_foot=(-9, 0), far_foot=(10, 0), knee_bend=1.5, gun_deg=36, eyes_mode="dim"))
    poses.append(render_pose(body_dy=7, lean_deg=-10, near_foot=(-9, 0), far_foot=(10, 0), knee_bend=1.5, gun_deg=38, eyes_mode="off"))

    # 8. Death overload & collapsed wreck (2 frames, 32..33)
    poses.append(render_pose(body_dy=2, lean_deg=8, near_foot=(-10, 0), far_foot=(10, 0), knee_bend=0.8, gun_deg=-25, eyes_mode="flare", wreck_mode=1))
    poses.append(render_pose(wreck_mode=2))

    return poses


def build_shoulder_gun():
    """13 pre-rendered frames (-60..+60 deg in 10-deg steps) of the pop-up Shoulder Railgun (D4 rule 14: no runtime rotation)."""
    cells = []
    muzzles = []
    for k in range(SG_FRAMES):
        deg = SG_MIN + k * SG_STEP
        rad = math.radians(deg)
        cv = Canvas()
        # Base turret mount
        cv.part(Xf(), box(-3, -2, 4, 4), "steel", shade_panel(2, 7, seed=151), outline=True)
        # Sleek pressurized brass-and-cactus sniper barrel pointing left (-x) rotated by -rad
        xf = Xf.pose(-rad, (0.0, 0.0), (0, 0))
        cv.part(xf, box(-14, -2.5, 2, 2.5), "gilt", shade_panel(2, 8, seed=157), outline=True)
        cv.part(xf, box(-9, -3.2, -1, 3.2), "frog", shade_panel(2, 7, rib_period=2, seed=163), outline=True)
        tp = P(xf, (-14, 0))
        put_px(cv, tp[0], tp[1], CR[4])
        finish(cv, lit_outline=True)
        cells.append(to_cell(cv, SG_CW1, SG_CH1, SG_OX1, SG_OY1))
        muz = P(xf, (-15.0, 0.0))
        muzzles.append((muz[0] * 2, muz[1] * 2))
    return pack_grid(cells, SG_COLS), muzzles


def build_shield():
    """Hexagonal cactus-emerald & gilt energy barrier sprite (104 x 100 art px -> 208 x 200 game px), opaque pixel-art rings
    drawn with alpha-0 additive tint in C# so there are zero semi-transparent pixels (D4 rule 9)."""
    w, h = 104, 100
    cx, cy = w * 0.5, h * 0.5
    rx, ry = 48.0, 46.0
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    EMR = RAMP["emerald"]
    for y in range(h):
        for x in range(w):
            ux, uy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            # Octagonal-hex facet metric
            d = max(abs(ux) * 0.92 + abs(uy) * 0.38, abs(uy) * 0.94 + abs(ux) * 0.32, math.hypot(ux, uy))
            if 0.88 <= d <= 0.99:
                col = EMR[5] if d > 0.94 else EMR[3]
                if (x + y) % 7 == 0:
                    col = GL[8]
                px[x, y] = col + (255,)
            elif d < 0.88:
                # Subtle internal hex lattice lines
                hx = (x - int(cx)) % 12
                hy = (y - int(cy)) % 12
                if (hx == 0 and hy % 2 == 0) or (hy == 0 and hx % 2 == 0):
                    if d > 0.58:
                        px[x, y] = EMR[2] + (255,)
    return img


def build_projectiles_and_items():
    # 1. MechactusSpike.png (12 x 5 art px -> 24 x 10 game px, pointing right)
    sp = Image.new("RGBA", (12, 5), (0, 0, 0, 0))
    spx = sp.load()
    spike_rows = [
        "..ggssss....",
        ".gGGGGSSii..",
        "gGGccSSSSIII",
        ".ggggssssii.",
        "..ggssss....",
    ]
    cmap_sp = {"g": GL[1], "G": GL[6], "c": FG[5], "s": ST[1], "S": ST[6], "i": IV[3], "I": IV[5]}
    for y, row in enumerate(spike_rows):
        for x, ch in enumerate(row):
            if ch != ".":
                spx[x, y] = cmap_sp[ch] + (255,)
    export(sp, OUT_PROJ + "MechactusSpike.png")

    # 2. MechactusPressurizedSpike.png (22 x 7 art px -> 44 x 14 game px, pointing right: glowing crimson-ember hitkill rail spike!)
    psp = Image.new("RGBA", (22, 7), (0, 0, 0, 0))
    ppx = psp.load()
    ps_rows = [
        "....gggg..............",
        "..ggGGGGrrrrrr........",
        ".gGGeeeeRRRRRReeee....",
        "gGGeWWWWYYYYYYWWWWEEE.",
        ".gGGeeeeRRRRRReeee....",
        "..ggggggrrrrrr........",
        "....gggg..............",
    ]
    cmap_ps = {"g": GL[1], "G": GL[7], "r": CR[1], "R": CR[4], "e": EM[2], "E": EM[3], "Y": GL[9], "W": SM[3]}
    for y, row in enumerate(ps_rows):
        for x, ch in enumerate(row):
            if ch != ".":
                ppx[x, y] = cmap_ps[ch] + (255,)
    export(psp, OUT_PROJ + "MechactusPressurizedSpike.png")

    # 3. MechactusMissile.png (10 x 18 art px x 2 frames vertical -> 20 x 74 game px, nose pointing UP)
    m_frames = []
    for f in range(2):
        cv = Canvas()
        # Crimson warhead tip, ribbed cactus body, steel tail fins, ember exhaust
        cv.part(Xf(), Poly([(-2, -6), (0, -9), (3, -6)]), "crimson", shade_panel(2, 5, seed=171), outline=True)
        cv.part(Xf(), box(-3, -5, 4, 4), "frog", shade_panel(2, 7, rib_period=2, seed=173), outline=True)
        cv.part(Xf(), box(-4, 2, 5, 5), "gilt", shade_panel(2, 7, seed=179), outline=True)
        put_px(cv, -4, 5, ST[2])
        put_px(cv, 4, 5, ST[2])
        put_px(cv, 0, 6, EM[3])
        put_px(cv, -1, 6 + f, EM[2])
        put_px(cv, 1, 6 + (1 - f), EM[2])
        put_px(cv, 0, 7 + f, EM[1])
        finish(cv, lit_outline=True)
        m_frames.append(to_cell(cv, 10, 18, 5, 9))
    export(pack_grid(m_frames, 1), OUT_PROJ + "MechactusMissile.png")

    # 4. MechactusMissile_Warning.png (14 x 24 art px x 2 frames -> 28 x 98 game px: bold '!' hazard sign)
    w_frames = []
    for f in range(2):
        im = Image.new("RGBA", (14, 24), (0, 0, 0, 0))
        wpx = im.load()
        hi = EM[3] if f == 0 else GL[9]
        mid = EM[2] if f == 0 else EM[3]
        lo = CR[1]
        for y in range(2, 16):
            w_half = 3 if y < 9 else 2
            for x in range(7 - w_half, 7 + w_half):
                edge = x in (7 - w_half, 7 + w_half - 1) or y in (2, 15)
                wpx[x, y] = (lo if edge else (hi if x < 7 else mid)) + (255,)
        for y in range(18, 22):
            for x in range(5, 9):
                edge = x in (5, 8) or y in (18, 21)
                wpx[x, y] = (lo if edge else hi) + (255,)
        w_frames.append(im)
    export(pack_grid(w_frames, 1), OUT_PROJ + "MechactusMissile_Warning.png")

    # 5. MechactusRollingCactus.png (16 x 16 art px x 4 frames vertical -> 32 x 134 game px: ribbed rolling desert cactus!)
    rc_frames = []
    for f in range(4):
        cv = Canvas()
        ang = f * (math.pi * 0.25)
        xf = Xf.pose(ang, (0.0, 0.0), (0, 0))
        cv.part(xf, Ellipse(0, 0, 6.2, 6.2), "frog", shade_panel(2, 7, rib_period=3, seed=181, r=6.5, cx=-1.5, cy=-1.5), outline=True)
        # Brass core hub + 8 outer cactus spines rotating cleanly in 4 steps
        put_px(cv, 0, 0, GL[7])
        put_px(cv, -1, 0, GL[5])
        for s_i in range(8):
            sa = ang + s_i * (math.pi * 0.25)
            sx = round(math.cos(sa) * 6.8)
            sy = round(math.sin(sa) * 6.8)
            put_px(cv, sx, sy, IV[5 if sy < 0 else 3])
        finish(cv, lit_outline=True)
        rc_frames.append(to_cell(cv, 16, 16, 8, 8))
    export(pack_grid(rc_frames, 1), OUT_PROJ + "MechactusRollingCactus.png")

    # 6. Boss head map icon: Mechactus_Head_Boss.png (16 x 15 art px -> 32 x 30 game px)
    bh = Canvas()
    bh.part(Xf(), Poly([(-6, -4), (-4, -7), (4, -7), (6, -3), (6, 5), (-6, 5)]), "steel",
            shade_panel(2, 8, rib_period=3, seed=191), outline=True)
    bh.part(Xf(), box(-4, -7, 3, -5), "frog", shade_panel(3, 7, seed=193), outline=True)
    put_px(bh, -1, -7, CR[5])
    put_px(bh, 0, -7, CR[4])
    for vx in range(-5, 3):
        put_px(bh, vx, -1, ST[0])
        put_px(bh, vx, 0, ST[1])
    for vx in (-4, -3, 0, 1):
        put_px(bh, vx, 0, EM[3])
    finish(bh, lit_outline=True)
    export(to_cell(bh, 16, 15, 8, 8), OUT_BOSS + "Mechactus_Head_Boss.png")

    # 7. Gores (Head, Minigun, Pod, Leg)
    gh = Canvas()
    gh.part(Xf(), Poly([(-6, -4), (-3, -6), (4, -6), (6, 3), (-6, 4)]), "steel", shade_panel(2, 7, seed=197), outline=True)
    put_px(gh, -3, -1, EM[1])
    put_px(gh, 0, -1, EM[1])
    finish(gh)
    export(to_cell(gh, 16, 14, 8, 7), OUT_GORE + "Mechactus_GoreHead.png")

    gg = Canvas()
    gg.part(Xf(), box(-10, -4, 4, 4), "steel", shade_panel(1, 7, seed=199), outline=True)
    gg.part(Xf(), box(0, -5, 8, 5), "frog", shade_panel(2, 6, rib_period=3, seed=211), outline=True)
    gg.part(Xf(), box(-8, -4, -5, 4), "gilt", shade_panel(2, 7, seed=223), outline=True)
    finish(gg)
    export(to_cell(gg, 22, 12, 11, 6), OUT_GORE + "Mechactus_GoreMinigun.png")

    gp = Canvas()
    gp.part(Xf(), box(-4, -7, 4, 6), "steel", shade_panel(1, 6, seed=227), outline=True)
    gp.part(Xf(), box(-3, -9, 3, -5), "frog", shade_panel(2, 6, seed=229), outline=True)
    finish(gp)
    export(to_cell(gp, 12, 18, 6, 10), OUT_GORE + "Mechactus_GorePod.png")

    gl = Canvas()
    gl.part(Xf(), Poly([(-8, 3), (-5, -5), (5, -5), (8, 3)]), "steel", shade_panel(2, 7, seed=233), outline=True)
    gl.part(Xf(), box(-4, -3, 3, 1), "frog", shade_panel(2, 6, seed=239), outline=True)
    finish(gl)
    export(to_cell(gl, 18, 12, 9, 6), OUT_GORE + "Mechactus_GoreLeg.png")

    # 8. Summon item: MeteorCactusPod.png (14 x 16 art px -> 28 x 32 game px)
    mc = Canvas()
    mc.part(Xf(), Ellipse(0, 1, 5.2, 6.2), "frog", shade_panel(2, 7, rib_period=3, seed=241, r=6.0, cx=-1.5, cy=-1.5), outline=True)
    mc.part(Xf(), box(-4, 4, 4, 7), "steel", shade_panel(2, 7, seed=251), outline=True)
    # Crimson cactus flower & glowing meteorite core seam
    put_px(mc, -1, -6, CR[4])
    put_px(mc, 0, -7, CR[5])
    put_px(mc, 1, -6, CR[3])
    for sy in (-2, -1, 0, 1, 2):
        put_px(mc, 0, sy, EM[3 if sy == 0 else 2])
    draw_spine(mc, -5, -2, -1, 0)
    draw_spine(mc, 5, -2, 1, 0)
    finish(mc, lit_outline=True)
    export(to_cell(mc, 14, 16, 7, 8), OUT_ITEM + "MeteorCactusPod.png")

    # 9. Crafting manual: CactusSchematic.png (14 x 16 art px -> 28 x 32 game px) + CactusSchematic_Aura.png
    cm = Canvas()
    cm.part(Xf(), box(-5, -7, 5, 7), "steel", shade_panel(2, 7, seed=257), outline=True)
    cm.part(Xf(), box(-4, -6, 4, 6), "frog", shade_panel(2, 6, rib_period=3, seed=263), outline=True)
    # Brass spine & glowing cactus-visor schematic emblem
    for by_i in range(-6, 6):
        put_px(cm, -4, by_i, GL[6 if by_i % 2 == 0 else 3])
    for ex_i in (-1, 0, 1, 2):
        put_px(cm, ex_i, -1, EM[3])
    put_px(cm, 0, -4, CR[4])
    put_px(cm, 1, -4, CR[5])
    finish(cm, lit_outline=True)
    export(to_cell(cm, 14, 16, 7, 8), OUT_MANUAL + "CactusSchematic.png")

    aura = Image.new("RGBA", (22, 22), (0, 0, 0, 0))
    apx = aura.load()
    for y in range(22):
        for x in range(22):
            d = math.hypot(x - 10.5, y - 10.5)
            if 8.2 <= d <= 9.8:
                apx[x, y] = (FG[6] if d < 9.0 else EM[2]) + (255,)
    export(aura, OUT_MANUAL + "CactusSchematic_Aura.png")


def write_rig_data(n_muz, f_muz, pods, sg_muzzles):
    n = len(n_muz)
    nx = ", ".join(str(p[0]) for p in n_muz)
    ny = ", ".join(str(p[1]) for p in n_muz)
    fx = ", ".join(str(p[0]) for p in f_muz)
    fy = ", ".join(str(p[1]) for p in f_muz)
    px = ", ".join(str(p[0]) for p in pods)
    py = ", ".join(str(p[1]) for p in pods)
    sgx = ", ".join(str(p[0]) for p in sg_muzzles)
    sgy = ", ".join(str(p[1]) for p in sg_muzzles)
    code = f"""// <auto-generated> by art/bosses/mechactus/make_mechactus_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Bosses.Mechactus
{{
\t/// <summary>Mechactus's multiplane grid sheets (game px, left-facing): _Far, base, _Near, _Glow, _ShoulderGun and _Shield.</summary>
\tpublic static class MechactusRigData
\t{{
\t\tpublic const int CellWidth = {CW1 * 2}, CellHeight = {CH1 * 2}, OriginX = {OX1 * 2}, OriginY = {OY1 * 2}, Frames = {n}, Columns = {COLUMNS};
\t\tpublic const int Walk = 0, WalkFrames = 12, WalkStep = {WALK_STEP};
\t\tpublic const int Idle = 12, IdleFrames = 4;
\t\tpublic const int Intro = 16, IntroFrames = 4;
\t\tpublic const int AimDown = 20, AimMid = 22, AimUp = 24;
\t\tpublic const int DashCharge = 26, DashRam = 27;
\t\tpublic const int Hover = 28, HoverFrames = 2;
\t\tpublic const int Stun = 30, StunFrames = 2;
\t\tpublic const int Overload = 32, Wreck = 33;
\t\tpublic const int BodyLeft = -58, BodyRight = 54, BodyTop = -156, BodyBottom = 0;
\t\tpublic const int ShoulderMountX = {SHOULDER_MOUNT_1X[0] * 2}, ShoulderMountY = {SHOULDER_MOUNT_1X[1] * 2};
\t\tpublic const int ShoulderGunMinDeg = {SG_MIN}, ShoulderGunStepDeg = {SG_STEP}, ShoulderGunFrames = {SG_FRAMES}, ShoulderGunColumns = {SG_COLS};
\t\tpublic const int ShoulderGunCellW = {SG_CW1 * 2}, ShoulderGunCellH = {SG_CH1 * 2}, ShoulderGunOriginX = {SG_OX1 * 2}, ShoulderGunOriginY = {SG_OY1 * 2};
\t\tpublic static readonly short[] NearMuzzleX = {{ {nx} }};
\t\tpublic static readonly short[] NearMuzzleY = {{ {ny} }};
\t\tpublic static readonly short[] FarMuzzleX = {{ {fx} }};
\t\tpublic static readonly short[] FarMuzzleY = {{ {fy} }};
\t\tpublic static readonly short[] PodX = {{ {px} }};
\t\tpublic static readonly short[] PodY = {{ {py} }};
\t\tpublic static readonly short[] ShoulderMuzzleX = {{ {sgx} }};
\t\tpublic static readonly short[] ShoulderMuzzleY = {{ {sgy} }};
\t}}
}}
"""
    out_cs = OUT_BOSS + "MechactusRigData.cs"
    os.makedirs(os.path.dirname(out_cs), exist_ok=True)
    with open(out_cs, "w", encoding="utf-8", newline="\n") as f:
        f.write(code)
    print("wrote", out_cs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()

    poses = build_all_poses()
    fars, mids, nears, glows = [], [], [], []
    n_muz, f_muz, pods = [], [], []
    for f_cv, m_cv, n_cv, g_cv, nm, fm, pd in poses:
        fars.append(to_cell(f_cv))
        mids.append(to_cell(m_cv))
        nears.append(to_cell(n_cv))
        glows.append(to_cell(g_cv, glow_only=True))
        n_muz.append(nm)
        f_muz.append(fm)
        pods.append(pd)

    export(pack_grid(fars, COLUMNS), OUT_BOSS + "Mechactus_Far.png")
    export(pack_grid(mids, COLUMNS), OUT_BOSS + "Mechactus.png")
    export(pack_grid(nears, COLUMNS), OUT_BOSS + "Mechactus_Near.png")
    export(pack_grid(glows, COLUMNS), OUT_BOSS + "Mechactus_Glow.png")

    sg_sheet, sg_muzzles = build_shoulder_gun()
    export(sg_sheet, OUT_BOSS + "Mechactus_ShoulderGun.png")
    export(build_shield(), OUT_BOSS + "Mechactus_Shield.png")

    build_projectiles_and_items()
    write_rig_data(n_muz, f_muz, pods, sg_muzzles)

    if a.preview:
        # Composite key poses (Idle, Walk, Intro Flare, AimUp, DashRam, Hover+Shield, Wreck) over dark & desert backgrounds
        picks = [12, 2, 17, 19, 24, 27, 28, 33]
        pw, ph = CW1 + 8, CH1 + 8
        sheet = Image.new("RGBA", (pw * len(picks), ph * 2), (20, 22, 30, 255))
        for idx, k in enumerate(picks):
            comp = Image.new("RGBA", (CW1, CH1), (0, 0, 0, 0))
            comp.alpha_composite(fars[k])
            comp.alpha_composite(mids[k])
            comp.alpha_composite(nears[k])
            comp.alpha_composite(glows[k])
            for row, bg in enumerate(((26, 30, 44, 255), (196, 178, 124, 255))):
                box_im = Image.new("RGBA", (pw, ph), bg)
                box_im.alpha_composite(comp, (4, 4))
                sheet.alpha_composite(box_im, (idx * pw, row * ph))
        sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(a.preview)
        print("preview", a.preview)


if __name__ == "__main__":
    main()
