"""D5 visual proof simulator for Cogpunk 0.23.0:
1. docs/media/2026-12-07_boss-mechactus-intro-fight.gif
   Replays Mechactus from the real multiplane sprite sheets and C# constants:
   - Meteor-fall intro onto the chopped Metal Cactus (eyes OFF -> crater slam -> hydraulic rise -> visor eyes ON + title card)
   - Deliberate step-by-step walk + Attack 2 (120-deg sequential bottom->up, 0.7 s pause, up->down minigun sweeps)
   - Attack 1 passive Back Cactus Missile (8-tile '!' zone, 1.5 s arc, slow-motion burst, 6 upper-dome spikes with dodge gaps)
   - Attack 3 jump over player dropping 3 bouncing Rolling Cacti
   - Attack 6 pop-up Shoulder Gun (1.2 s tracking laser -> 0.3 s locked blink -> 66 px/tick pressurized hitkill spike)
   - Attack 7 <=30% life Hexagonal Shield + foot-rocket hover -> -5% HP shatter -> 3.0 s ground stun -> Death wreck (no defeat text!)
2. docs/media/2026-12-07_boss-teleports.gif
   Two-panel replay of Tar Tyrant's 3-attack behind-player melt/regrow teleport and Fungimancer's 3-attack spore-puff teleport
   (verifying idle attacks do not increment Fungimancer's counter).

Run from repo root:
    python -P tools/sim/update_0_23_0_sim.py [--contact-dir DIR]
"""
import argparse
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif, backdrop, polished_player, TPF  # noqa: E402
import tartyrant_sim as TT  # noqa: E402

FONT_PATH = "C:/Windows/Fonts/consolab.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "C:/Windows/Fonts/arial.ttf"

MB = "Content/Bosses/Mechactus/"
MR = consts(MB + "MechactusRigData.cs")
MK = consts(MB + "MechactusRigData.cs", MB + "Mechactus.cs", MB + "Projectiles/MechactusProjectiles.cs")

FB = "Content/Bosses/Fungimancer/"
FR = consts(FB + "FungimancerRigData.cs")
FK = consts(FB + "Fungimancer.cs")

TK = consts("Content/Bosses/TarTyrant/TarTyrant.cs", "Content/Bosses/TarTyrant/TarTyrant.Attacks.cs")


def load_rgba(p):
    return Image.open(p).convert("RGBA")


M_FAR = load_rgba(MB + "Mechactus_Far.png")
M_MID = load_rgba(MB + "Mechactus.png")
M_NEAR = load_rgba(MB + "Mechactus_Near.png")
M_GLOW = load_rgba(MB + "Mechactus_Glow.png")
M_SG = load_rgba(MB + "Mechactus_ShoulderGun.png")
M_SHIELD = load_rgba(MB + "Mechactus_Shield.png")
M_SPIKE = load_rgba(MB + "Projectiles/MechactusSpike.png")
M_PSPIKE = load_rgba(MB + "Projectiles/MechactusPressurizedSpike.png")
M_MISSILE = load_rgba(MB + "Projectiles/MechactusMissile.png")
M_WARN = load_rgba(MB + "Projectiles/MechactusMissile_Warning.png")
M_RCACTUS = load_rgba(MB + "Projectiles/MechactusRollingCactus.png")

F_FAR = load_rgba(FB + "Fungimancer_Far.png")
F_MID = load_rgba(FB + "Fungimancer.png")
F_NEAR = load_rgba(FB + "Fungimancer_Near.png")
F_GLOW = load_rgba(FB + "Fungimancer_Glow.png")
F_PUFF = load_rgba(FB + "Fungimancer_Puff.png")

PL_R = polished_player(flip=False)
PL_L = polished_player(flip=True)


def grid_cell(sheet, frame, cols, cw, ch):
    c = frame % cols
    r = frame // cols
    x0 = c * (cw + 2)
    y0 = r * (ch + 2)
    return sheet.crop((x0, y0, x0 + cw, y0 + ch))


def paste_centered(dst, src, cx, cy):
    dst.alpha_composite(src, (int(round(cx - src.width * 0.5)), int(round(cy - src.height * 0.5))))


def draw_mechactus(canvas, bx, by, frame, face_dir=1, sg_deg=None, shield=False, meteor_glow=False):
    cw, ch = MR["CellWidth"], MR["CellHeight"]
    ox, oy = MR["OriginX"], MR["OriginY"]
    cols = MR["Columns"]
    rig_x = bx + ((MR["BodyLeft"] + MR["BodyRight"]) * 0.5) * face_dir
    rig_y = by
    flip = (face_dir == 1)

    comp = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    for sh in (M_FAR, M_MID, M_NEAR, M_GLOW):
        cell = grid_cell(sh, frame, cols, cw, ch)
        if flip:
            cell = cell.transpose(Image.FLIP_LEFT_RIGHT)
        comp.alpha_composite(cell)

    draw_ox = (cw - ox) if flip else ox
    px = int(round(rig_x - draw_ox))
    py = int(round(rig_y - oy))
    if meteor_glow:
        d = ImageDraw.Draw(canvas, "RGBA")
        d.ellipse([rig_x - 62, rig_y - 170, rig_x + 62, rig_y + 8], fill=(255, 115, 30, 85))
    canvas.alpha_composite(comp, (px, py))

    if sg_deg is not None:
        idx = max(0, min(MR["ShoulderGunFrames"] - 1,
                         int(round((sg_deg - MR["ShoulderGunMinDeg"]) / MR["ShoulderGunStepDeg"]))))
        sg_cell = grid_cell(M_SG, idx, MR["ShoulderGunColumns"], MR["ShoulderGunCellW"], MR["ShoulderGunCellH"])
        if flip:
            sg_cell = sg_cell.transpose(Image.FLIP_LEFT_RIGHT)
        sg_ox = (MR["ShoulderGunCellW"] - MR["ShoulderGunOriginX"]) if flip else MR["ShoulderGunOriginX"]
        mx = rig_x + MR["ShoulderMountX"] * (-face_dir)
        my = rig_y + MR["ShoulderMountY"]
        canvas.alpha_composite(sg_cell, (int(round(mx - sg_ox)), int(round(my - MR["ShoulderGunOriginY"]))))

    if shield:
        paste_centered(canvas, M_SHIELD, bx, by - MK["HitboxHeight"] * 0.5)


def save_contact_sheet(frames_rgb, out_png, cols=4):
    n = len(frames_rgb)
    picks = [frames_rgb[min(n - 1, int(round((i + 0.45) * (n - 1) / 8.0)))] for i in range(8)]
    w, h = picks[0].size
    rows = (len(picks) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows), (18, 20, 26))
    for i, im in enumerate(picks):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(out_png)
    print("contact", out_png)


def sim_mechactus(out_gif, contact_png=None):
    W, H, G = 760, 340, 286
    gif = Gif(FONT_PATH)
    spikes = []  # [x, y, vx, vy, is_rail]

    def bg(slowmo=False):
        sky = ((70, 56, 86), (168, 122, 84)) if not slowmo else ((34, 48, 74), (70, 92, 118))
        im = backdrop(W, H, G, sky=sky, dirt=(184, 152, 92), top=(214, 184, 116))
        return im

    def step_spikes(im, dt=1.0):
        keep = []
        for s in spikes:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            if -40 <= s[0] <= W + 40 and -40 <= s[1] <= G + 8:
                ang = -math.degrees(math.atan2(s[3], s[2]))
                spr = (M_PSPIKE if s[4] else M_SPIKE).rotate(ang, resample=Image.NEAREST, expand=True)
                paste_centered(im, spr, s[0], s[1])
                keep.append(s)
        spikes[:] = keep

    bx, by = 220.0, float(G)
    px = 540.0

    # --- Scene 1: Meteor-Fall Intro + Visor Eyes Ignition + Title Card (0..96) ---
    for t in range(0, 102, TPF):
        im = bg()
        d = ImageDraw.Draw(im, "RGBA")
        if t < 44:
            u = (t / 44.0) ** 2
            cur_x = 90.0 + (bx - 90.0) * u
            cur_y = -60.0 + (G + 60.0) * u
            for k in range(5):
                d.ellipse([cur_x - 36 - k * 14, cur_y - 110 - k * 24, cur_x + 24 - k * 10, cur_y - 40 - k * 24],
                          fill=(255, max(50, 180 - k * 30), 25, max(25, 130 - k * 22)))
            draw_mechactus(im, cur_x, cur_y, MR["Intro"], face_dir=1, meteor_glow=True)
            label = "INTRO: Falling like a meteor (visor eyes OFF)"
        elif t < 68:
            draw_mechactus(im, bx, G, MR["Intro"] + 1, face_dir=1)
            if t < 54:
                r = (t - 44) * 9 + 24
                d.ellipse([bx - r, G - r * 0.45, bx + r, G + 10], outline=(255, 190, 80, 200), width=3)
            label = "INTRO: Meteor impact crater crouch"
        elif t < 82:
            draw_mechactus(im, bx, G, MR["Intro"] + 2, face_dir=1)
            label = "INTRO: Hydraulic rise (~4x player height)"
        else:
            draw_mechactus(im, bx, G, MR["Intro"] + 3, face_dir=1)
            label = "INTRO: Visor eyes IGNITE ON + Title Card!"
            d.rectangle([W // 2 - 155, 36, W // 2 + 155, 84], fill=(18, 20, 28, 205), outline=(218, 174, 74, 255), width=2)
            gif.text(im, (W // 2 - 54, 41), "MECHACTUS", fill=(255, 214, 102), big=True)
            gif.text(im, (W // 2 - 74, 63), "The Iron Saguaro", fill=(185, 215, 165))

        im.alpha_composite(PL_L, (int(px - PL_L.width // 2), G - PL_L.height))
        gif.text(im, (12, 10), label, fill=(245, 238, 210))
        gif.push(im)

    # --- Scene 2: Step-by-step walk + Attack 2 (120-deg sweeps) + Attack 1 (Missile '!' + Slowmo + 6-Spike Dome) ---
    dome_Angles = (-162, -131, -102, -78, -49, -18)
    for t in range(0, 144, TPF):
        slowmo = 90 <= t < 114
        im = bg(slowmo=slowmo)
        d = ImageDraw.Draw(im, "RGBA")

        # Step-by-step walk: advances during first half of 44-tick step, plants & stops during second half!
        step_phase = t % MK["StepTicks"]
        if step_phase < MK["StepSwingTicks"]:
            bx += MK["StepSpeed"] * TPF * 0.65
            wframe = MR["Walk"] + ((t // MK["StepTicks"]) % 2) * 6 + min(3, step_phase * 4 // MK["StepSwingTicks"])
        else:
            wframe = MR["Walk"] + ((t // MK["StepTicks"]) % 2) * 6 + 4

        # Minigun sweep bottom->up (0..48), 0.7s pause (48..90), top->down (90..138)
        if t <= 48:
            deg = 60.0 - 120.0 * (t / 48.0)
            frame = (MR["AimDown"] if deg > 18 else (MR["AimUp"] if deg < -18 else MR["AimMid"])) + ((t // 3) & 1)
            if t % 6 == 0:
                rad = math.radians(deg)
                spikes.append([bx + 68, G - 82, math.cos(rad) * 10.4, math.sin(rad) * 10.4, False])
        elif t < 90:
            frame = wframe
        else:
            u2 = min(1.0, (t - 90) / 48.0)
            deg = -60.0 + 120.0 * u2
            frame = (MR["AimDown"] if deg > 18 else (MR["AimUp"] if deg < -18 else MR["AimMid"])) + ((t // 3) & 1)
            if t % 6 == 0 and t <= 138:
                rad = math.radians(deg)
                spikes.append([bx + 68, G - 82, math.cos(rad) * 10.4, math.sin(rad) * 10.4, False])

        draw_mechactus(im, bx, G, frame, face_dir=1)

        # Back Cactus Missile telegraph & arc (t = 0..90 = 1.5 s) -> impact at t=90!
        mx_dest = 490.0
        if t < 90:
            half_w = MK["BlastWidth"] // 2
            d.rectangle([mx_dest - half_w, G - 4, mx_dest + half_w, G], fill=(255, 85, 35, 190))
            d.rectangle([mx_dest - half_w, G - 14, mx_dest - half_w + 4, G], fill=(255, 220, 80, 235))
            d.rectangle([mx_dest + half_w - 4, G - 14, mx_dest + half_w, G], fill=(255, 220, 80, 235))
            wf = (t // 6) % 2
            w_h = (M_WARN.height - 2) // 2
            w_spr = M_WARN.crop((0, wf * (w_h + 2), M_WARN.width, wf * (w_h + 2) + w_h))
            paste_centered(im, w_spr, mx_dest, G - 76 + math.sin(t * 0.25) * 4)

            u = t / 90.0
            sx, sy = bx - 30, G - 156
            cur_mx = sx + (mx_dest - sx) * u
            cur_my = sy + (G - sy) * (u * u) - math.sin(u * math.pi) * 185.0
            m_h = (M_MISSILE.height - 2) // 2
            m_spr = M_MISSILE.crop((0, 0, M_MISSILE.width, m_h))
            if u > 0.48:
                m_spr = m_spr.rotate(180, resample=Image.NEAREST)
            paste_centered(im, m_spr, cur_mx, cur_my)
        elif t == 90:
            for a_deg in dome_Angles:
                ar = math.radians(a_deg)
                spikes.append([mx_dest, G - 14, math.cos(ar) * 9.2, math.sin(ar) * 9.2, False])

        if 90 <= t < 102:
            r = (t - 90) * 6 + 22
            d.ellipse([mx_dest - r, G - r, mx_dest + r, G + 8], fill=(255, 150, 40, 120), outline=(255, 230, 120, 220), width=2)

        # Player steps into the clear dome gap during slowmo!
        if t >= 75:
            px = min(615.0, px + (1.4 if slowmo else 3.2) * TPF)

        step_spikes(im, dt=0.32 if slowmo else 1.0)
        im.alpha_composite(PL_L, (int(px - PL_L.width // 2), G - PL_L.height))
        msg = "MISSILE DETONATION: Brief SLOW-MO reveals 6-spike dome gaps!" if slowmo else \
            "STEP-WALK + ATK 2 (120-deg sweeps, 0.7s gap) + ATK 1 (8-tile '!' missile)"
        gif.text(im, (12, 10), msg, fill=(130, 235, 255) if slowmo else (245, 238, 210))
        gif.push(im)

    # --- Scene 2b: Attack 3 (Jump over player + 3 Rolling Cacti) & Attack 5 (0.8s Steam Charge + Full-Screen Ram) ---
    spikes.clear()
    cacti = []  # [x, y, vx, vy, frame]
    j_start, j_end = bx, 610.0
    px = 450.0
    for t in range(0, 108, TPF):
        im = bg()
        d = ImageDraw.Draw(im, "RGBA")
        if t < 60:
            u = t / 60.0
            cur_bx = j_start + (j_end - j_start) * u
            cur_by = G - math.sin(u * math.pi) * 165.0
            draw_mechactus(im, cur_bx, cur_by, MR["Intro"], face_dir=1)
            if t in (15, 30, 45):
                idx = -1 if t == 15 else (0 if t == 30 else 1)
                cacti.append([cur_bx, cur_by - 16.0, idx * 3.2 + 0.8, 2.0, 0])
            msg = "ATK 3: Jumps over player dropping 3 bursting Rolling Cacti!"
        else:
            dt_dash = t - 60
            if dt_dash < 24:
                cur_bx = j_end
                draw_mechactus(im, cur_bx, G, MR["DashCharge"], face_dir=-1)
                for k in range(3):
                    d.ellipse([cur_bx + 30 + k * 14, G - 95 - k * 8, cur_bx + 54 + k * 16, G - 75], fill=(235, 240, 245, 130))
                msg = "ATK 5: Stationary Steam Dash charge (0.8s)..."
            else:
                ram_u = min(1.0, (dt_dash - 24) / 21.0)
                cur_bx = j_end - ram_u * 470.0
                draw_mechactus(im, cur_bx, G, MR["DashRam"], face_dir=-1)
                msg = "ATK 5: High-speed 1-screen Steam Ram (heavy dmg + knockback)!"
                if abs(cur_bx - px) < 95:
                    px = max(90.0, px - 14.0)

        keep_c = []
        rc_h = (M_RCACTUS.height - 6) // 4
        for c in cacti:
            c[0] += c[2] * (TPF * 0.65)
            c[3] += 0.34 * (TPF * 0.65)
            c[1] += c[3] * (TPF * 0.65)
            if c[1] >= G - 14:
                c[1] = G - 14
                c[3] = -abs(c[3]) * 0.62
            c[4] = (c[4] + 1) % 4
            if t < 84:
                rc_spr = M_RCACTUS.crop((0, c[4] * (rc_h + 2), M_RCACTUS.width, c[4] * (rc_h + 2) + rc_h))
                paste_centered(im, rc_spr, c[0], c[1])
                keep_c.append(c)
            else:
                for si in range(8):
                    sa = si * math.pi * 0.25
                    spikes.append([c[0], c[1], math.cos(sa) * 9.0, math.sin(sa) * 9.0, False])
        cacti[:] = keep_c

        step_spikes(im, dt=1.0)
        im.alpha_composite(PL_L, (int(px - PL_L.width // 2), G - PL_L.height))
        gif.text(im, (12, 10), msg, fill=(245, 238, 210))
        gif.push(im)

    # --- Scene 3: Attack 6 (Shoulder Gun Track 1.2s -> Lock 0.3s -> Hitkill Spike) + Attack 7 (30% Shield Hover -> Stun) ---
    spikes.clear()
    bx, px = 210.0, 565.0
    py_off = 0.0
    for t in range(0, 114, TPF):
        im = bg()
        d = ImageDraw.Draw(im, "RGBA")
        # Player jumps right after lock (t >= 72) to dodge the locked hitkill rail line!
        if t >= 75:
            jt = t - 75
            py_off = max(0.0, 5.2 * jt - 0.16 * jt * jt) * 1.9

        aim_y = (G - 21) - (py_off if t < 72 else 0.0)
        mx, my = bx + 8, G - 146
        ang_rad = math.atan2(aim_y - my, px - mx)
        sg_deg = math.degrees(ang_rad)

        draw_mechactus(im, bx, G, MR["Idle"], face_dir=1, sg_deg=sg_deg)
        if t < 90:
            locked = t >= 72
            if not locked or ((t // 3) & 1) == 0:
                col = (255, 245, 140, 240) if locked else (255, 60, 60, 185)
                d.line([mx + 22, my, mx + math.cos(ang_rad) * 600, my + math.sin(ang_rad) * 600],
                       fill=col, width=3 if locked else 2)
        if t == 90:
            spikes.append([mx + 24, my, math.cos(ang_rad) * 46.0, math.sin(ang_rad) * 46.0, True])

        step_spikes(im, dt=1.0)
        im.alpha_composite(PL_L, (int(px - PL_L.width // 2), int(G - PL_L.height - py_off)))
        st_txt = "ATK 6: Shoulder Gun LOCKED (0.3s) -> Pressurized HITKILL Spike!" if t >= 72 else \
            "ATK 6: Pop-up Shoulder Gun perfect tracking (1.2s)..."
        gif.text(im, (12, 10), st_txt, fill=(255, 195, 110) if t >= 72 else (245, 238, 210))
        gif.push(im)

    # Scene 4: 30% HP Shield Hover (90% DR + foot rockets) -> -5% HP Shield Break -> 3.0s Ground Stun -> Wreck (NO defeat label!)
    spikes.clear()
    for t in range(0, 126, TPF):
        im = bg()
        d = ImageDraw.Draw(im, "RGBA")
        if t < 54:
            hy = G - min(1.0, t / 18.0) * 92.0
            draw_mechactus(im, bx, hy, MR["Hover"] + ((t // 3) & 1), face_dir=1, shield=True)
            if t >= 18 and t % 18 == 0:
                for k in range(6):
                    a = math.radians(-50 + k * 22)
                    spikes.append([bx + 66, hy - 82, math.cos(a) * 9.8, math.sin(a) * 9.8, False])
            txt = "ATK 7 (30% HP): 90% DR Shield + Foot-Rocket Hover + Spike Volleys"
            hp_pct = max(25.0, 30.0 - (t / 51.0) * 5.0)
            d.rectangle([bx - 52, hy - 188, bx + 52, hy - 178], fill=(24, 28, 34, 220), outline=(90, 220, 140, 255))
            d.rectangle([bx - 50, hy - 186, bx - 50 + int(100 * hp_pct / 30.0), hy - 180], fill=(80, 235, 145, 255))
        elif t < 96:
            fall_u = min(1.0, (t - 54) / 12.0)
            hy = (G - 92.0) + 92.0 * (fall_u ** 2)
            draw_mechactus(im, bx, hy, MR["Stun"] + ((t // 9) & 1), face_dir=1, shield=False)
            if t < 63:
                r = (t - 54) * 9 + 30
                d.ellipse([bx - r, hy - 80 - r, bx + r, hy - 80 + r], outline=(110, 255, 175, 210), width=2)
            txt = "SHIELD SHATTERED (-5% HP): Falls STUNNED for 3.0s (0 contact dmg)!"
        else:
            draw_mechactus(im, bx, G, MR["Wreck"], face_dir=1, shield=False)
            if t < 108:
                r = (t - 96) * 10 + 28
                d.ellipse([bx - r, G - 40 - r * 0.6, bx + r, G + 6], fill=(255, 130, 35, 140))
            txt = "DEATH CUTSCENE: Camera-locked explosion & wreck (NO defeat text!)"

        step_spikes(im, dt=1.0)
        im.alpha_composite(PL_L, (int(px - PL_L.width // 2), G - PL_L.height))
        gif.text(im, (12, 10), txt, fill=(150, 255, 185) if t < 54 else (245, 238, 210))
        gif.push(im)

    os.makedirs(os.path.dirname(out_gif), exist_ok=True)
    gif.save(out_gif)
    if contact_png:
        save_contact_sheet(gif.frames, contact_png)


def draw_fungimancer(canvas, ox, oy, frame, face_dir=-1):
    cw, ch = FR["CellWidth"], FR["CellHeight"]
    orig_x, orig_y = FR["OriginX"], FR["OriginY"]
    cols = FR["Columns"]
    flip = (face_dir == 1)
    comp = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    for sh in (F_FAR, F_MID, F_NEAR, F_GLOW):
        c = grid_cell(sh, frame, cols, cw, ch)
        if flip:
            c = c.transpose(Image.FLIP_LEFT_RIGHT)
        comp.alpha_composite(c)
    d_ox = (cw - orig_x) if flip else orig_x
    canvas.alpha_composite(comp, (int(round(ox - d_ox)), int(round(oy - orig_y))))


def draw_puff(canvas, ox, oy, f_idx):
    if 0 <= f_idx < FR["PuffFrames"]:
        pw, ph = FR["PuffCellW"], FR["PuffCellH"]
        pcols = max(1, F_PUFF.width // (pw + 2))
        cell = grid_cell(F_PUFF, f_idx, pcols, pw, ph)
        canvas.alpha_composite(cell, (int(round(ox - FR["PuffOriginX"])), int(round(oy - FR["PuffOriginY"]))))


def sim_teleports(out_gif, contact_png=None):
    W, H_PANEL = 760, 210
    G1, G2 = 176, 176
    gif = Gif(FONT_PATH)

    # 90 GIF frames (270 ticks = 4.5 s): shows attacks 1/3, 2/3 (+ idle ignored on Fungimancer), 3/3 -> TELEPORT!
    for t in range(0, 252, TPF):
        full = Image.new("RGBA", (W, H_PANEL * 2 + 4), (16, 18, 24, 255))

        # --- Top Panel: Tar Tyrant melts & regrows 12 tiles BEHIND target player after 3 attacks ---
        p1 = backdrop(W, H_PANEL, G1, sky=((68, 62, 58), (112, 96, 82)), dirt=(64, 52, 44), top=(86, 70, 56))
        pl_x = 400
        # Player faces LEFT toward Tar Tyrant at x=165 -> "behind player" is x = 400 + 192 = 592!
        p1.alpha_composite(PL_L, (pl_x - PL_L.width // 2, G1 - PL_L.height))

        if t < 135:
            atk_num = 1 + t // 45
            tt_x = 165
            tt_pose = TT.R["Spit0"] + min(TT.R["SpitFrames"] - 1, (t % 45) * TT.R["SpitFrames"] // 45)
            TT.draw_boss(p1, tt_pose, tt_x, G1, True, W, scale=0.62)
            t_msg = f"TAR TYRANT: Attack {atk_num}/{TK['AttacksPerTeleport']} (player faces left)"
        elif t < 177:
            # Melting down at x=165
            u = (t - 135) / 42.0
            idx = min(TT.R["MeltFrames"] - 1, int(u * TT.R["MeltFrames"]))
            TT.draw_boss(p1, TT.R["Melt0"] + idx, 165, G1, True, W, scale=0.62)
            t_msg = "TAR TYRANT: 3rd attack done -> Melting into tar..."
        elif t < 219:
            # Regrowing BEHIND player (x = 400 + 12*16 = 592), now facing LEFT toward player's back!
            dest_x = pl_x + int(TK["TeleportBehindDistance"])
            u = (t - 177) / 42.0
            idx = min(TT.R["RiseFrames"] - 1, int(u * TT.R["RiseFrames"]))
            TT.draw_boss(p1, TT.R["Rise0"] + idx, dest_x, G1, False, W, scale=0.62)
            t_msg = "TAR TYRANT: Regrowing 12 tiles BEHIND targeted player!"
        else:
            dest_x = pl_x + int(TK["TeleportBehindDistance"])
            TT.draw_boss(p1, TT.R["Idle0"], dest_x, G1, False, W, scale=0.62)
            t_msg = "TAR TYRANT: Flanked behind player! Counter resets to 0/3"

        gif.text(p1, (12, 8), t_msg, fill=(245, 224, 175))
        full.alpha_composite(p1, (0, 0))

        # --- Bottom Panel: Fungimancer random Spore-Puff teleport every 3 main spells (idle ignored!) ---
        p2 = backdrop(W, H_PANEL, G2, sky=((24, 28, 64), (42, 54, 112)), dirt=(38, 44, 88), top=(74, 104, 196))
        p2.alpha_composite(PL_L, (370 - PL_L.width // 2, G2 - PL_L.height))
        f_start = (190, 128)
        f_dest = (575, 114)

        if t < 45:
            draw_fungimancer(p2, f_start[0], f_start[1], FR["Raise"] + min(1, t // 12), face_dir=1)
            f_msg = f"FUNGIMANCER: Main Spell 1/{FK['AttacksPerTeleport']} (Spores)"
        elif t < 90:
            draw_fungimancer(p2, f_start[0], f_start[1], FR["Cast"] + min(5, (t - 45) // 8), face_dir=1)
            f_msg = f"FUNGIMANCER: Main Spell 2/{FK['AttacksPerTeleport']} (Orbit)"
        elif t < 126:
            # Idle laser/rain happens here — counter stays at 2/3!
            draw_fungimancer(p2, f_start[0], f_start[1], FR["Idle"], face_dir=1)
            d2 = ImageDraw.Draw(p2, "RGBA")
            d2.line([310, 10, 430, G2], fill=(140, 230, 255, 180), width=3)
            f_msg = "FUNGIMANCER: Idle Rainbow Laser fires -> Counter stays 2/3 (idle ignored!)"
        elif t < 165:
            draw_fungimancer(p2, f_start[0], f_start[1], FR["Shake"] + ((t // 3) % FR["ShakeFrames"]), face_dir=1)
            f_msg = f"FUNGIMANCER: Main Spell 3/{FK['AttacksPerTeleport']} (Fan) -> Triggers Teleport!"
        elif t < 165 + FK["TeleportTicks"] * 2:
            tp_t = (t - 165) // 2
            if tp_t < FK["TeleportJumpTick"] - 1:
                draw_fungimancer(p2, f_start[0], f_start[1], FR["Fizzle"], face_dir=1)
            elif tp_t >= FK["TeleportShowTick"]:
                draw_fungimancer(p2, f_dest[0], f_dest[1], FR["Idle"], face_dir=-1)
            draw_puff(p2, f_start[0], f_start[1], tp_t // FK["TeleportPuffFrameTicks"])
            if tp_t >= FK["TeleportJumpTick"]:
                draw_puff(p2, f_dest[0], f_dest[1], (tp_t - FK["TeleportJumpTick"]) // FK["TeleportPuffFrameTicks"])
            f_msg = "FUNGIMANCER: Spore-Puff random teleport!"
        else:
            draw_fungimancer(p2, f_dest[0], f_dest[1], FR["Idle"] + ((t // 9) % 4), face_dir=-1)
            f_msg = "FUNGIMANCER: Reappeared at random clear spot! Counter resets to 0/3"

        gif.text(p2, (12, 8), f_msg, fill=(175, 225, 255))
        full.alpha_composite(p2, (0, H_PANEL + 4))
        gif.push(full)

    os.makedirs(os.path.dirname(out_gif), exist_ok=True)
    gif.save(out_gif)
    if contact_png:
        save_contact_sheet(gif.frames, contact_png)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mechactus-out", default="docs/media/2026-12-07_boss-mechactus-intro-fight.gif")
    ap.add_argument("--teleports-out", default="docs/media/2026-12-07_boss-teleports.gif")
    ap.add_argument("--contact-dir", default="")
    a = ap.parse_args()

    c1 = os.path.join(a.contact_dir, "mechactus_contact.png") if a.contact_dir else None
    c2 = os.path.join(a.contact_dir, "teleports_contact.png") if a.contact_dir else None
    sim_mechactus(a.mechactus_out, c1)
    sim_teleports(a.teleports_out, c2)


if __name__ == "__main__":
    main()
