"""D5 Visual Proof Generator for Cogpunk 0.11.0:
  1. docs/media/2026-12-02_oldbrasstown-law-armor.png  (icons + worn male/female + A Man of Principles node)
  2. docs/media/2026-12-02_weapons-gun-recoil.gif      (SheriffsRevolver & BanditsDream crisp recoil + Law Vest +25% reload)
  3. docs/media/2026-12-02_oldbrasstown-bandit-sheriff.png & .gif (player-sized Bandit & Sheriff vs player scale + anim cycles)
  4. docs/media/2026-12-02_visuals-deep-illuminance.png (4-panel DeepIlluminance shader showcase across Coghaven, Westworld, Stones, Ruins)
  5. docs/media/2026-12-02_secrets-fundamental-ruins.png & 2026-12-02_secrets-ruins-puzzle-cutscene.gif (Bottom->Right->Left rubble clear + immune gate cutscene)
"""
import math
import os
import re
import sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools", "sim"))
import armor_preview as ap  # noqa: E402


BOB = [0, 0, 0, 0, 0, 0, 0, -1, -1, -1, 0, 0, 0, 0, -1, -1, -1, 0, 0, 0]


def load_rgba(rel):
    return Image.open(os.path.join(ROOT, rel)).convert("RGBA")


def compose_player(head, body, legs, f_idx, fem=False):
    return ap.compose(head, body, legs, f_idx, BOB, skin=True, female=fem)


def scale_nn(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def eval_shader_quad(w, h, mode, rgb, alpha, exposure=0.95, t=0.8):
    """Exact NumPy evaluation of art/effects/DeepIlluminance.fx for pixel-accurate D5 proof."""
    yy, xx = np.mgrid[0:h, 0:w]
    px = (xx + 0.5) / (w * 0.5) - 1.0
    py = (yy + 0.5) / (h * 0.5) - 1.0
    qpx = np.round(px * 36.0) / 36.0
    qpy = np.round(py * 36.0) / 36.0
    r2 = qpx * qpx + qpy * qpy
    fall = np.clip(1.0 - r2, 0.0, 1.0)
    deep_scatter = fall * fall
    mid_halo = deep_scatter * fall

    base = np.array(rgb, dtype=np.float32) / 255.0
    shape_mask = np.ones_like(fall)
    shimmer = np.ones_like(fall)

    if mode == 0:
        bx = np.abs(qpx) * 1.18
        by = np.abs(qpy) * 0.96
        silk = np.clip(1.0 - (bx ** 2.2 + by ** 1.8) * 2.4, 0.0, 1.0)
        core = silk * silk
        shimmer = 0.94 + 0.06 * np.sin(t * 3.4 + qpy * 4.0)
        deep_col = np.array([base[0] * 0.95, base[1] * 0.44, base[2] * 0.36])
        hot_col = np.array([1.0, 0.95, 0.80])
    elif mode == 1:
        bd = qpx * qpx + (qpy + 0.36) ** 2
        bf = np.clip(1.0 - bd * 5.2, 0.0, 1.0)
        core = bf ** 3
        down_y = np.clip((qpy + 0.42) / 1.42, 0.0, 1.0)
        hw = 0.16 + down_y * 0.78
        cone_x = np.clip(1.0 - np.abs(qpx) / hw, 0.0, 1.0)
        hood = np.clip((qpy + 0.55) / 0.29, 0.0, 1.0)
        hood = hood * hood * (3.0 - 2.0 * hood)
        cone_ray = cone_x * cone_x * hood * (1.0 - down_y * 0.45)
        shape_mask = 0.38 + (1.32 - 0.38) * cone_ray
        shimmer = 0.93 + 0.07 * np.sin(t * 4.8 + qpx * 9.0 - qpy * 5.0)
        deep_col = np.array([base[0] * 0.92, base[1] * 0.54, base[2] * 0.22])
        hot_col = np.array([1.0, 0.94, 0.74])
    elif mode == 2:
        pf = np.clip(1.0 - ((qpx * 1.28) ** 2 + (qpy * 0.82) ** 2), 0.0, 1.0)
        cf = np.clip(1.0 - ((qpx * 1.7) ** 2 + (qpy * 1.15) ** 2), 0.0, 1.0)
        core = (cf ** 3) * 0.34
        mid_halo = (pf ** 3) * 0.72
        deep_scatter = (pf ** 2) * 1.15
        shimmer = 0.90 + 0.12 * np.sin(qpy * 8.5 + t * 2.1) * np.cos(qpx * 7.0 - t * 1.6)
        if base[0] > base[2]:
            deep_col = np.array([base[0] * 0.90, base[1] * 0.52, base[2] * 0.20])
        else:
            deep_col = np.array([base[0] * 0.52 + 0.08, base[1] * 0.58, base[2] * 1.08])
        hot_col = np.clip(base * 1.20 + np.array([0.20, 0.24, 0.30]), 0.0, 1.0)
    else:
        df = np.clip(1.0 - ((qpx * 1.08) ** 2 + ((qpy - 0.14) * 1.16) ** 2), 0.0, 1.0)
        deep_scatter = df * df
        mid_halo = deep_scatter * df
        core = mid_halo * df * 0.75
        shimmer = 0.90 + 0.10 * np.sin(t * 2.3 + qpx * 5.0 - qpy * 4.0)
        deep_col = base * np.array([0.48, 0.82, 0.94])
        hot_col = np.clip(base * 1.30 + np.array([0.24, 0.36, 0.34]), 0.0, 1.0)

    mask = (r2 < 1.0).astype(np.float32)
    intensity = alpha * exposure * shape_mask * shimmer * mask
    out = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        out[:, :, c] = (deep_col[c] * deep_scatter * 0.42 + base[c] * mid_halo * 0.78 + hot_col[c] * core * 0.95) * intensity
    return out


def add_glow(canvas_img, cx, cy, rx, ry, mode, rgb, alpha, exposure=0.95, t=0.8):
    w, h = max(4, int(round(rx * 2))), max(4, int(round(ry * 2)))
    x0, y0 = int(round(cx - rx)), int(round(cy - ry))
    glow = eval_shader_quad(w, h, mode, rgb, alpha, exposure, t)

    cw, ch = canvas_img.size
    ix0, iy0 = max(0, x0), max(0, y0)
    ix1, iy1 = min(cw, x0 + w), min(ch, y0 + h)
    if ix0 >= ix1 or iy0 >= iy1:
        return
    arr = np.array(canvas_img, dtype=np.float32)
    sub = glow[iy0 - y0:iy1 - y0, ix0 - x0:ix1 - x0] * 255.0
    arr[iy0:iy1, ix0:ix1, :3] = np.clip(arr[iy0:iy1, ix0:ix1, :3] + sub, 0.0, 255.0)
    canvas_img.paste(Image.fromarray(arr.astype(np.uint8), "RGBA"))


def build_law_armor_proof():
    head = load_rgba("Content/OldBrassTown/Items/LawHat_Head.png")
    body = load_rgba("Content/OldBrassTown/Items/LawVest_Body.png")
    legs = load_rgba("Content/OldBrassTown/Items/LawBoots_Legs.png")
    hat_i = load_rgba("Content/OldBrassTown/Items/LawHat.png")
    vest_i = load_rgba("Content/OldBrassTown/Items/LawVest.png")
    boots_i = load_rgba("Content/OldBrassTown/Items/LawBoots.png")

    canvas = Image.new("RGBA", (368, 132), (28, 22, 18, 255))
    d = ImageDraw.Draw(canvas)
    # Warm Old Brass Town saloon plank panel + border
    d.rectangle([4, 4, 363, 127], outline=(184, 138, 51, 255), width=2)
    d.rectangle([8, 8, 152, 123], fill=(38, 29, 24, 255), outline=(90, 58, 23, 255))

    # Item icons at 2x display + secret node box
    canvas.alpha_composite(scale_nn(hat_i, 2), (18, 16))
    canvas.alpha_composite(scale_nn(vest_i, 2), (16, 54))
    canvas.alpha_composite(scale_nn(boots_i, 2), (24, 94))

    # "A Man of Principles" secret node frame
    d.rectangle([104, 44, 144, 84], fill=(22, 28, 42, 255), outline=(223, 185, 78, 255), width=2)
    canvas.alpha_composite(hat_i, (107, 55))

    # Male idle, Male walk, Female idle, Jump poses (2x magnified)
    poses = [
        (0, False, 160),
        (9, False, 210),
        (0, True, 260),
        (5, False, 308),
    ]
    for f_idx, fem, px in poses:
        fr = compose_player(head, body, legs, f_idx, fem)
        canvas.alpha_composite(scale_nn(fr, 2), (px, 6))
        d.line([px + 10, 122, px + 70, 122], fill=(91, 54, 38, 255), width=2)

    out_png = os.path.join(ROOT, "docs/media/2026-12-02_oldbrasstown-law-armor.png")
    canvas.save(out_png)
    print("wrote", out_png)


def recoil_curve(elapsed, duration):
    if elapsed < 0 or elapsed >= duration:
        return 0.0
    u = elapsed / float(duration)
    snap = 0.18
    if u < snap:
        s = u / snap
        return 1.0 - (1.0 - s) ** 3
    w = (u - snap) / (1.0 - snap)
    return ((1.0 - w) ** 2) * (1.0 + 0.6 * w)


def build_recoil_gif():
    head = load_rgba("Content/OldBrassTown/Items/LawHat_Head.png")
    body = load_rgba("Content/OldBrassTown/Items/LawVest_Body.png")
    legs = load_rgba("Content/OldBrassTown/Items/LawBoots_Legs.png")
    rev = load_rgba("Content/OldBrassTown/Weapons/SheriffsRevolver.png")
    bd = load_rgba("Content/Research/Weapons/BanditsDream.png")
    bullet = load_rgba("Content/OldBrassTown/Weapons/SheriffsBullet.png").crop((0, 0, 14, 6))
    pip = load_rgba("Content/OldBrassTown/Weapons/SheriffsRevolver_Round.png")

    player_idle = compose_player(head, body, legs, 0, False)
    frames_out = []
    total_ticks = 48

    for tick in range(total_ticks):
        im = Image.new("RGBA", (300, 120), (30, 23, 19, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([2, 2, 297, 117], outline=(138, 93, 34, 255))
        d.line([0, 96, 300, 96], fill=(91, 54, 38, 255), width=3)
        d.line([150, 8, 150, 112], fill=(70, 50, 36, 255), width=1)

        # Left panel: Sheriff's Revolver (fires at tick 2 & tick 25)
        # Right panel: Bandit's Dream (fires at tick 8 & tick 31)
        for panel, gun_img, shot_ticks, kick_px, kick_deg, dur in (
            (0, rev, (2, 25), 5.5, 17.5, 13),
            (1, bd, (8, 31), 6.0, 15.0, 14),
        ):
            ox = panel * 150 + 24
            py = 40
            im.alpha_composite(player_idle, (ox, py))

            # Evaluate active recoil
            amt = 0.0
            active_dt = -1
            for st in shot_ticks:
                if 0 <= tick - st < dur:
                    amt = recoil_curve(tick - st, dur)
                    active_dt = tick - st
            rot = amt * kick_deg
            kx = -int(round(amt * kick_px))
            ky = -int(round(amt * 1.3))

            gun_rot = gun_img.rotate(rot, resample=Image.NEAREST, expand=True, center=(6, gun_img.height // 2))
            gx = ox + 22 + kx
            gy = py + 24 - gun_rot.height // 2 + ky
            im.alpha_composite(gun_rot, (gx, gy))

            # Muzzle flash & flying brass round
            for st in shot_ticks:
                dt = tick - st
                if 0 <= dt <= 2:
                    add_glow(im, gx + gun_img.width - 4, gy + gun_rot.height // 2 - 2, 18, 14, 1, (255, 200, 95), 0.85)
                if 0 <= dt < 10:
                    bx = ox + 52 + dt * 9
                    if bx < panel * 150 + 142:
                        im.alpha_composite(bullet, (bx, py + 25))

            # Overhead cylinder pips
            spent = sum(1 for st in shot_ticks if tick >= st)
            for k in range(6):
                loaded = k < (6 - spent)
                src = pip.crop((0, 0 if loaded else 10, 8, 8 if loaded else 18))
                im.alpha_composite(src, (ox + 4 + k * 9, py - 10 + abs(k - 2) * 1))

        frames_out.append(scale_nn(im, 2))

    out_gif = os.path.join(ROOT, "docs/media/2026-12-02_weapons-gun-recoil.gif")
    frames_out[0].save(out_gif, save_all=True, append_images=frames_out[1:], duration=35, loop=0)
    print("wrote", out_gif)


def rig_info(cs_path):
    txt = open(os.path.join(ROOT, cs_path), encoding="utf-8").read()
    return {k: int(v) for k, v in re.findall(r"(\w+)\s*=\s*(-?\d+)", txt)}


def extract_npc_frame(base_rel, rig, f_idx):
    cw, ch = rig["CellWidth"], rig["CellHeight"]
    y0 = f_idx * (ch + 2)
    comp = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    for suf in ("_Far", "", "_Near", "_Glow"):
        p = os.path.join(ROOT, base_rel + suf + ".png")
        if os.path.isfile(p):
            sh = Image.open(p).convert("RGBA")
            comp.alpha_composite(sh.crop((0, y0, cw, y0 + ch)))
    return comp


def build_bandit_sheriff_proofs():
    b_rig = rig_info("Content/OldBrassTown/NPCs/BrassBanditRigData.cs")
    s_rig = rig_info("Content/OldBrassTown/NPCs/SheriffRigData.cs")
    head = load_rgba("Content/OldBrassTown/Items/LawHat_Head.png")
    body = load_rgba("Content/OldBrassTown/Items/LawVest_Body.png")
    legs = load_rgba("Content/OldBrassTown/Items/LawBoots_Legs.png")
    star_sh = load_rgba("Content/OldBrassTown/Projectiles/SheriffStar.png")
    player_ref = compose_player(head, body, legs, 0, False)

    # Static scale & pose sheet
    png = Image.new("RGBA", (320, 120), (34, 26, 20, 255))
    d = ImageDraw.Draw(png)
    d.rectangle([2, 2, 317, 117], outline=(184, 138, 51, 255))
    ground_y = 98
    d.line([10, ground_y, 310, ground_y], fill=(138, 90, 60, 255), width=2)

    # Player stand-in (42px height reference) vs Brass Bandit vs Sheriff
    png.alpha_composite(player_ref, (22, ground_y - 54))
    for i, f_idx in enumerate((0, 6, 9, 12)):
        bf = extract_npc_frame("Content/OldBrassTown/NPCs/BrassBandit", b_rig, f_idx)
        png.alpha_composite(bf, (86 + i * 34 - b_rig["OriginX"], ground_y - b_rig["OriginY"]))

    sf_idle = extract_npc_frame("Content/OldBrassTown/NPCs/Sheriff", s_rig, s_rig["Idle"])
    sf_shoot = extract_npc_frame("Content/OldBrassTown/NPCs/Sheriff", s_rig, s_rig["Shoot"])
    for sx, sf in ((236, sf_idle), (284, sf_shoot)):
        png.alpha_composite(sf, (sx - s_rig["OriginX"], ground_y - s_rig["OriginY"]))
        for slot in range(3):
            st = star_sh.crop((0, slot * 28, 26, slot * 28 + 26))
            png.alpha_composite(st, (sx + (slot - 1) * 20 - 13, ground_y + s_rig["HatTopY"] - 26 - (6 if slot == 1 else 0)))

    out_png = os.path.join(ROOT, "docs/media/2026-12-02_oldbrasstown-bandit-sheriff.png")
    scale_nn(png, 2).save(out_png)
    print("wrote", out_png)

    # Animated Walk -> Aim -> Shoot -> Reload GIF
    gif_frames = []
    b_seq = [0, 1, 2, 3, 4, 5, 6, 6, 9, 6, 9, 12, 13, 14, 15, 16, 17, 6]
    s_seq = [0, 1, 2, 3, 4, 5, 8, 8, 11, 8, 11, 14, 15, 16, 17, 6, 7, 8]
    for step in range(len(b_seq)):
        fr = Image.new("RGBA", (220, 116), (30, 23, 18, 255))
        fd = ImageDraw.Draw(fr)
        fd.rectangle([2, 2, 217, 113], outline=(138, 93, 34, 255))
        gy = 96
        fd.line([8, gy, 212, gy], fill=(138, 90, 60, 255), width=2)
        fr.alpha_composite(player_ref, (18, gy - 54))

        bf = extract_npc_frame("Content/OldBrassTown/NPCs/BrassBandit", b_rig, b_seq[step])
        fr.alpha_composite(bf, (98 - b_rig["OriginX"], gy - b_rig["OriginY"]))

        sf = extract_npc_frame("Content/OldBrassTown/NPCs/Sheriff", s_rig, s_seq[step])
        sx = 168
        fr.alpha_composite(sf, (sx - s_rig["OriginX"], gy - s_rig["OriginY"]))
        for slot in range(3):
            spin = (step + slot * 2) % 6
            st = star_sh.crop((0, spin * 28, 26, spin * 28 + 26))
            fr.alpha_composite(st, (sx + (slot - 1) * 20 - 13, gy + s_rig["HatTopY"] - 26 - (6 if slot == 1 else 0) - ((step // 4 + slot) % 2) * 2))

        gif_frames.append(scale_nn(fr, 2))

    out_gif = os.path.join(ROOT, "docs/media/2026-12-02_oldbrasstown-bandit-sheriff.gif")
    gif_frames[0].save(out_gif, save_all=True, append_images=gif_frames[1:], duration=90, loop=0)
    print("wrote", out_gif)


def build_illuminance_proof():
    """4-quadrant showcase of DeepIlluminance.fx across Coghaven, Westworld, Fundamental Stones, and Fundamental Ruins."""
    pw, ph = 220, 140
    full = Image.new("RGBA", (pw * 2, ph * 2), (10, 12, 20, 255))

    stone_base = load_rgba("Content/Secrets/FundamentalStoneTile.png")
    stone_glow = load_rgba("Content/Secrets/FundamentalStoneTile_Glow.png")
    stone_awake = load_rgba("Content/Secrets/FundamentalStoneTile_Awake.png")
    glyph_base = load_rgba("Content/Secrets/Ruins/Tiles/FundamentalGlyphTile.png")
    glyph_glow = load_rgba("Content/Secrets/Ruins/Tiles/FundamentalGlyphTile_Glow.png")
    foliage_sh = load_rgba("Content/Foliage/CogpunkFoliageSheet.png")
    foliage_gl = load_rgba("Content/Foliage/CogpunkFoliageSheet_Glow.png")

    # Panel 1 (Top-Left): Coghaven Twilight Paper Lanterns + Jade Foliage
    p1 = Image.new("RGBA", (pw, ph), (14, 24, 34, 255))
    d1 = ImageDraw.Draw(p1)
    d1.rectangle([0, 108, pw, ph], fill=(32, 48, 46, 255))
    d1.rectangle([24, 26, 196, 36], fill=(128, 38, 32, 255))  # cinnabar eave beam
    for lx in (58, 162):
        d1.rectangle([lx - 1, 36, lx + 1, 44], fill=(43, 26, 14, 255))
        d1.rounded_rectangle([lx - 10, 44, lx + 10, 66], radius=4, fill=(226, 98, 56, 255), outline=(94, 40, 23, 255))
        d1.rectangle([lx - 5, 49, lx + 5, 61], fill=(255, 220, 145, 255))
    for fx_i, stage in ((36, 2), (96, 1), (124, 2), (184, 2)):
        row = 1 * 6 + stage * 2
        p1.alpha_composite(foliage_sh.crop((48, row * 24, 72, (row + 1) * 24)), (fx_i - 12, 108 - 24))
        p1.alpha_composite(foliage_gl.crop((48, row * 24, 72, (row + 1) * 24)), (fx_i - 12, 108 - 24))
        add_glow(p1, fx_i, 100, 34, 30, 3, (104, 232, 174), 0.45)
    for lx in (58, 162):
        add_glow(p1, lx, 55, 68, 64, 0, (255, 174, 102), 0.72)

    # Panel 2 (Top-Right): Westworld Saloon Hooded Metal Lights & Street Lamppost
    p2 = Image.new("RGBA", (pw, ph), (20, 14, 10, 255))
    d2 = ImageDraw.Draw(p2)
    d2.rectangle([0, 112, pw, ph], fill=(64, 42, 26, 255))
    d2.rectangle([16, 22, 134, 30], fill=(72, 46, 28, 255))
    for mx in (48, 108):
        d2.line([mx, 30, mx, 42], fill=(79, 85, 98, 255), width=2)
        d2.polygon([(mx - 8, 46), (mx + 8, 46), (mx + 3, 41), (mx - 3, 41)], fill=(79, 85, 98, 255))
        d2.rectangle([mx - 3, 46, mx + 3, 53], fill=(255, 226, 148, 255))
        add_glow(p2, mx, 49 + 0.36 * 68, 60, 68, 1, (255, 196, 98), 0.72)
    # Tall iron streetlamp on right
    sx = 178
    d2.rectangle([sx - 2, 34, sx + 2, 112], fill=(46, 50, 59, 255))
    d2.polygon([(sx - 9, 34), (sx + 9, 34), (sx + 4, 28), (sx - 4, 28)], fill=(79, 85, 98, 255))
    d2.rectangle([sx - 4, 34, sx + 4, 42], fill=(255, 232, 162, 255))
    add_glow(p2, sx, 38 + 0.36 * 88, 72, 88, 1, (255, 206, 112), 0.80)

    # Panel 3 (Bottom-Left): Fundamental Stones (Sealed Cobalt-Aether vs Awake Celestial Gold)
    p3 = Image.new("RGBA", (pw, ph), (9, 13, 26, 255))
    d3 = ImageDraw.Draw(p3)
    d3.rectangle([0, 116, pw, ph], fill=(38, 46, 66, 255))
    for idx, (st_x, awake) in enumerate(((56, False), (160, True))):
        for tx in range(4):
            for ty in range(6):
                cell = stone_base.crop((idx * 72 + tx * 18, ty * 18, idx * 72 + tx * 18 + 16, ty * 18 + 16))
                gl = (stone_awake if awake else stone_glow).crop((idx * 72 + tx * 18, ty * 18, idx * 72 + tx * 18 + 16, ty * 18 + 16))
                p3.alpha_composite(cell, (st_x - 32 + tx * 16, 116 - 96 + ty * 16))
                p3.alpha_composite(gl, (st_x - 32 + tx * 16, 116 - 96 + ty * 16))
        if awake:
            add_glow(p3, st_x, 66, 96, 112, 2, (255, 206, 88), 0.62)
        else:
            add_glow(p3, st_x, 66, 92, 108, 2, (92, 166, 255), 0.60)

    # Panel 4 (Bottom-Right): Fundamental Ruins Puzzle Glyphs + Bioluminescent Ruins Foliage
    p4 = Image.new("RGBA", (pw, ph), (8, 14, 28, 255))
    d4 = ImageDraw.Draw(p4)
    d4.rectangle([0, 114, pw, ph], fill=(32, 62, 68, 255))
    for g_idx, (gx, lit) in enumerate(((62, True), (164, False))):
        for tx in range(2):
            for ty in range(3):
                cell = glyph_base.crop((g_idx * 36 + tx * 18, ty * 18, g_idx * 36 + tx * 18 + 16, ty * 18 + 16))
                gl = glyph_glow.crop((g_idx * 36 + tx * 18, ty * 18, g_idx * 36 + tx * 18 + 16, ty * 18 + 16))
                p4.alpha_composite(cell, (gx - 16 + tx * 16, 114 - 48 + ty * 16))
                if lit:
                    p4.alpha_composite(gl, (gx - 16 + tx * 16, 114 - 48 + ty * 16))
        add_glow(p4, gx, 90, 86 if lit else 58, 102 if lit else 70, 2, (118, 182, 255), 0.64 if lit else 0.42)
    for fx_i, stage in ((24, 2), (108, 2), (128, 1), (198, 2)):
        row = 3 * 6 + stage * 2
        p4.alpha_composite(foliage_sh.crop((48, row * 24, 72, (row + 1) * 24)), (fx_i - 12, 114 - 24))
        p4.alpha_composite(foliage_gl.crop((48, row * 24, 72, (row + 1) * 24)), (fx_i - 12, 114 - 24))
        add_glow(p4, fx_i, 104, 34, 32, 3, (84, 202, 255), 0.52)

    for (pan, px, py) in ((p1, 0, 0), (p2, pw, 0), (p3, 0, ph), (p4, pw, ph)):
        d = ImageDraw.Draw(pan)
        d.rectangle([0, 0, pw - 1, ph - 1], outline=(90, 115, 145, 255))
        full.paste(pan, (px, py))

    out_png = os.path.join(ROOT, "docs/media/2026-12-02_visuals-deep-illuminance.png")
    scale_nn(full, 2).save(out_png)
    print("wrote", out_png)


def build_ruins_puzzle_proofs():
    txt = open(os.path.join(ROOT, "Content/Secrets/Generation/FundamentalRuinsLayout.cs"), encoding="utf-8").read()
    rows = re.findall(r'"([#.,=\-~^rAH123cE]{112})"', txt)
    assert len(rows) == 60, f"expected 60 rows, got {len(rows)}"

    # 1. Full map overview PNG showing unblocked Bottom Rune ('1'), Right Rune ('2') behind rubble, Left Rune ('3') behind rubble
    scale = 4
    mw, mh = 112 * scale, 60 * scale
    map_im = Image.new("RGBA", (mw, mh), (16, 22, 34, 255))
    md = ImageDraw.Draw(map_im)
    cmap = {
        "#": (38, 68, 72, 255),
        ".": (14, 20, 32, 255),
        ",": (22, 32, 48, 255),
        "=": (135, 148, 168, 255),
        "-": (71, 145, 126, 255),
        "~": (36, 92, 164, 255),
        "^": (195, 200, 205, 255),
        "r": (214, 126, 52, 255),
        "A": (28, 34, 52, 255),
        "H": (18, 26, 44, 255),
        "E": (42, 94, 82, 255),
        "c": (223, 185, 78, 255),
        "1": (90, 210, 255, 255),
        "2": (130, 175, 255, 255),
        "3": (175, 145, 255, 255),
    }
    for ry, line in enumerate(rows):
        for rx, ch in enumerate(line):
            md.rectangle([rx * scale, ry * scale, (rx + 1) * scale - 1, (ry + 1) * scale - 1], fill=cmap[ch])

    # Highlight Gate slab over Arena (row 30 in 0..59 map) & the 3 numbered Rune Shrines (1=Bottom, 2=Right, 3=Left)
    md.rectangle([51 * scale, 30 * scale, 60 * scale, 31 * scale], fill=(168, 142, 255, 255))
    for ry, line in enumerate(rows):
        for rx, ch in enumerate(line):
            if ch in ("1", "2", "3"):
                cx, cy = rx * scale + 2, ry * scale + 2
                md.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], outline=(255, 232, 130, 255), width=2)

    out_map = os.path.join(ROOT, "docs/media/2026-12-02_secrets-fundamental-ruins.png")
    map_im.save(out_map)
    print("wrote", out_map)

    # 2. Animated Gate Cutscene & Rubble-Clearing Sequence GIF
    seal_base = load_rgba("Content/Secrets/Ruins/Tiles/FundamentalSealTile.png")
    seal_glow = load_rgba("Content/Secrets/Ruins/Tiles/FundamentalSealTile_Glow.png")
    glyph_base = load_rgba("Content/Secrets/Ruins/Tiles/FundamentalGlyphTile.png")
    glyph_glow = load_rgba("Content/Secrets/Ruins/Tiles/FundamentalGlyphTile_Glow.png")
    rubble_tile = load_rgba("Content/Secrets/Ruins/Tiles/FundamentalRubbleTile.png").crop((18, 18, 34, 34))
    brick_tile = load_rgba("Content/Secrets/Ruins/Tiles/FundamentalArenaBrickTile.png").crop((18, 18, 34, 34))
    head = load_rgba("Content/OldBrassTown/Items/LawHat_Head.png")
    body = load_rgba("Content/OldBrassTown/Items/LawVest_Body.png")
    legs = load_rgba("Content/OldBrassTown/Items/LawBoots_Legs.png")
    player_im = compose_player(head, body, legs, 0, False)

    frames = []
    # 30-frame storyboard:
    #   0..5:   Step 1 Bottom Rune lit -> East rubble crumbles
    #   6..11:  Step 2 Right Rune lit -> West rubble crumbles
    #   12..15: Step 3 Left Rune lit -> Camera locks onto closed Sealed Gate (player immune aura)
    #   16..23: Closed Sealed Gate sockets 1, 2, 3 & rune ring surge with DeepIlluminance
    #   24..29: Sealed Gate shatters open into the illuminated Arena below!
    for f in range(30):
        im = Image.new("RGBA", (260, 144), (10, 15, 28, 255))
        d = ImageDraw.Draw(im)

        lit_count = 1 if f >= 2 else 0
        if f >= 8:
            lit_count = 2
        if f >= 13:
            lit_count = 3

        # Top HUD strip showing Bottom(1) -> Right(2) -> Left(3) runes & rubble walls
        d.rectangle([4, 4, 255, 52], fill=(16, 22, 38, 255), outline=(66, 86, 136, 255))
        for idx, gx in enumerate((38, 122, 206)):
            is_lit = idx < lit_count
            for tx in range(2):
                for ty in range(3):
                    c = glyph_base.crop((idx * 36 + tx * 18, ty * 18, idx * 36 + tx * 18 + 16, ty * 18 + 16))
                    im.alpha_composite(scale_nn(c, 1), (gx + tx * 12, 8 + ty * 12))
                    if is_lit:
                        g = glyph_glow.crop((idx * 36 + tx * 18, ty * 18, idx * 36 + tx * 18 + 16, ty * 18 + 16))
                        im.alpha_composite(g, (gx + tx * 12, 8 + ty * 12))
            if is_lit:
                add_glow(im, gx + 14, 26, 28, 26, 2, (118, 182, 255), 0.72)

        # Rubble barrier 1 (between Bottom & Right, clears at f >= 3) & Rubble barrier 2 (between Right & Left, clears at f >= 9)
        for b_idx, (bx, clear_f) in enumerate(((84, 3), (168, 9))):
            if f < clear_f:
                for ry in range(2):
                    im.alpha_composite(rubble_tile, (bx, 12 + ry * 16))
            elif f == clear_f:
                add_glow(im, bx + 8, 28, 24, 24, 0, (190, 210, 255), 0.65)

        # Lower Gate Hall & Sealed Gate Cutscene View
        gate_x = 58
        gate_y = 96
        for col in range(16):
            if col < 3 or col >= 12:
                for row in range(3):
                    im.alpha_composite(brick_tile, (10 + col * 15, gate_y + row * 15))

        gate_open = f >= 24
        if not gate_open:
            charge = max(0.0, min(1.0, (f - 14) / 9.0)) if f >= 14 else 0.0
            for gx in range(9):
                for gy in range(3):
                    cell = seal_base.crop((gx * 18, gy * 18, gx * 18 + 16, gy * 18 + 16))
                    im.alpha_composite(cell, (gate_x + gx * 16, gate_y + gy * 15))
                    sock = 0 if (gy == 1 and gx == 2) else (1 if (gy == 1 and gx == 4) else (2 if (gy == 1 and gx == 6) else -1))
                    show_gl = (sock >= 0 and sock < lit_count) or (f >= 16 and charge > 0.2)
                    if show_gl:
                        gl = seal_glow.crop((gx * 18, gy * 18, gx * 18 + 16, gy * 18 + 16))
                        im.alpha_composite(gl, (gate_x + gx * 16, gate_y + gy * 15))
            if charge > 0.0:
                add_glow(im, gate_x + 72, gate_y + 22, 86 + 34 * charge, 44 + 22 * charge, 2, (138, 195, 255), 0.45 + 0.52 * charge)
        else:
            # Shattered open gateway into glowing cobalt arena below!
            add_glow(im, gate_x + 72, gate_y + 34, 96, 48, 2, (92, 166, 255), 0.75 if f == 24 else 0.48)

        # Player watching beside the gate with golden immunity ring during cutscene (f >= 13)
        px, py = 16, gate_y - 52
        im.alpha_composite(player_im, (px, py))
        if f >= 13:
            d.ellipse([px + 2, py + 4, px + 38, py + 54], outline=(255, 224, 128, 220), width=1)

        frames.append(scale_nn(im, 2))

    out_gif = os.path.join(ROOT, "docs/media/2026-12-02_secrets-ruins-puzzle-cutscene.gif")
    frames[0].save(out_gif, save_all=True, append_images=frames[1:], duration=95, loop=0)
    print("wrote", out_gif)


if __name__ == "__main__":
    build_law_armor_proof()
    build_recoil_gif()
    build_bandit_sheriff_proofs()
    build_illuminance_proof()
    build_ruins_puzzle_proofs()
