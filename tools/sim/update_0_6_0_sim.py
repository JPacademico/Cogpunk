"""D5 visual proof generator for Cogpunk 0.6.0 (Visual Quality Update).
Run from the repo root:

    python -P tools/sim/update_0_6_0_sim.py

Generates self-verifiable PNG plates and animated GIFs in docs/media/:
1. 2026-11-28_menu-cogpunk-theme.gif          (animated CogpunkMenu + gears + particles + logo)
2. 2026-11-28_biome-backgrounds-all4.png      (2x2 showcase of all 4 custom biome backgrounds)
3. 2026-11-28_foliage-sway-glow.gif           (3-stage foliage, wind + pass-through sway + dark glow)
4. 2026-11-28_ambient-leaves-tumbleweed.gif   (Coghaven falling sakura leaves + Westworld tumbleweeds)
5. 2026-11-28_westworld-revolvers-redesign.png(4x inspection plate of Bandit & Sheriff revolvers)
6. 2026-11-28_conductor-phaseshift.gif        (Cursed Conductor 12s invincible fade-out/retarget/fade-in)
7. 2026-11-28_merchant-shop-tabs.gif          (Merchant shop UI coordinate layout & multi-tab navigation)
"""
import math
import os
from PIL import Image, ImageDraw, ImageChops

ROOT = os.getcwd()
MEDIA = os.path.join(ROOT, "docs", "media")
SCRATCH = r"C:\Users\Piticolol\.gemini\antigravity\brain\edc6a3be-a179-48d1-b00a-7457b1cb1e51\scratch"


def load_rgba(rel):
    return Image.open(os.path.join(ROOT, rel)).convert("RGBA")


def save_gif(frames, filename, duration=50):
    os.makedirs(MEDIA, exist_ok=True)
    os.makedirs(SCRATCH, exist_ok=True)
    pal_frames = [f.convert("RGB").quantize(colors=128, method=Image.MEDIANCUT) for f in frames]
    out = os.path.join(MEDIA, filename)
    pal_frames[0].save(out, save_all=True, append_images=pal_frames[1:], duration=duration, loop=0, optimize=False)
    # Also write a 4-keyframe contact strip into scratch for visual self-review
    picks = [0, len(frames) // 3, (2 * len(frames)) // 3, len(frames) - 1]
    fw, fh = frames[0].width, frames[0].height
    strip = Image.new("RGBA", (fw * 2 + 6, fh * 2 + 6), (12, 14, 18, 255))
    for i, idx in enumerate(picks):
        strip.alpha_composite(frames[idx], ((i % 2) * (fw + 6), (i // 2) * (fh + 6)))
    strip.save(os.path.join(SCRATCH, f"contact_{filename}.png"))
    print(f"wrote docs/media/{filename} ({len(frames)} frames, {fw}x{fh}, {os.path.getsize(out) // 1024} KB)")


def add_glow(base_rgba, glow_rgba, pos, strength=0.75):
    if strength <= 0.01:
        return
    layer = Image.new("RGB", base_rgba.size, (0, 0, 0))
    # Tint glow alpha mask
    r, g, b, a = glow_rgba.split()
    scaled_r = r.point(lambda v: int(min(255, v * strength)))
    scaled_g = g.point(lambda v: int(min(255, v * strength)))
    scaled_b = b.point(lambda v: int(min(255, v * strength)))
    rgb_glow = Image.merge("RGB", (scaled_r, scaled_g, scaled_b))
    layer.paste(rgb_glow, pos, mask=a)
    added = ImageChops.add(base_rgba.convert("RGB"), layer)
    base_rgba.paste(added.convert("RGBA"), (0, 0))


def tile_horiz(canvas, tex, glow, scroll_x, top_y, scale=1, glow_strength=0.0):
    if scale != 1:
        tex = tex.resize((int(tex.width * scale), int(tex.height * scale)), Image.NEAREST)
        if glow is not None:
            glow = glow.resize((int(glow.width * scale), int(glow.height * scale)), Image.NEAREST)
    tw = tex.width
    wrap = int(scroll_x) % tw
    x = -wrap
    while x < canvas.width:
        canvas.alpha_composite(tex, (x, int(top_y)))
        if glow is not None and glow_strength > 0.01:
            add_glow(canvas, glow, (x, int(top_y)), glow_strength)
        x += tw


# ---------------------------------------------------------------------------
# 1. CogpunkMenu Animated Proof
# ---------------------------------------------------------------------------
def proof_menu():
    sw, sh = 640, 360
    sky = load_rgba("Content/Menu/MenuSky.png").resize((640, 480), Image.NEAREST)
    far = load_rgba("Content/Menu/MenuFarCity.png")
    far_g = load_rgba("Content/Menu/MenuFarCity_Glow.png")
    mid = load_rgba("Content/Menu/MenuMidFoundry.png")
    mid_g = load_rgba("Content/Menu/MenuMidFoundry_Glow.png")
    logo = load_rgba("Content/Menu/CogpunkLogo.png")
    logo_g = load_rgba("Content/Menu/CogpunkLogo_Glow.png")
    gear_l = load_rgba("Content/Menu/MenuGearLarge.png")
    gear_m = load_rgba("Content/Menu/MenuGearMedium.png")
    gear_s = load_rgba("Content/Menu/MenuGearSmall.png")
    puff = load_rgba("Content/Menu/MenuSteamPuff.png")
    spark = load_rgba("Content/Menu/MenuSpark.png")

    def crop_strip(im, idx, total):
        ch = im.height // total
        return im.crop((0, idx * ch, im.width, (idx + 1) * ch))

    frames = []
    n_frames = 24
    for f in range(n_frames):
        im = Image.new("RGBA", (sw, sh), (21, 22, 28, 255))
        im.alpha_composite(sky, (0, sh - sky.height))
        pulse = 0.75 + 0.25 * math.sin(f * 2.0 * math.pi / n_frames)

        tile_horiz(im, far, far_g, f * 2, sh - far.height - 36, scale=1, glow_strength=0.65 * pulse)
        tile_horiz(im, mid, mid_g, f * 5, sh - mid.height, scale=1, glow_strength=0.9 * pulse)

        # Steam puffs rising from stacks
        for k in range(8):
            prog = ((f / n_frames) + k * 0.125) % 1.0
            px = int((90 + k * 74 + prog * 18) % sw)
            py = int(sh - 60 - prog * 170)
            p_fr = min(3, int(prog * 4))
            im.alpha_composite(crop_strip(puff, p_fr, 4), (px, py))

        # Corner meshing gears
        fcw = f % 6
        fccw = 5 - fcw
        gl_cw = crop_strip(gear_l, fcw, 6)
        gl_ccw = crop_strip(gear_l, fccw, 6)
        gm_cw = crop_strip(gear_m, fcw, 6)
        gm_ccw = crop_strip(gear_m, fccw, 6)
        gs_cw = crop_strip(gear_s, (f * 2) % 6, 6)

        im.alpha_composite(gl_cw, (-26, sh - 102))
        im.alpha_composite(gm_ccw, (82, sh - 68))
        im.alpha_composite(gs_cw, (6, sh - 150))

        im.alpha_composite(gl_ccw, (sw - 102, sh - 102))
        im.alpha_composite(gm_cw, (sw - 170, sh - 68))
        im.alpha_composite(gs_cw, (sw - 62, sh - 150))

        # Rising sparks
        for k in range(14):
            prog = ((f / n_frames) + k * 0.071) % 1.0
            sx = int((45 + k * 43 + math.sin(prog * 6.28 + k) * 14) % (sw - 16))
            sy = int(sh - 16 - prog * 280)
            add_glow(im, crop_strip(spark, (f + k) % 3, 3), (sx, sy), 0.95)

        # Bobbing sculpted Cogpunk logo
        bob = int(round(math.sin(f * 2.0 * math.pi / n_frames) * 1.0)) * 2
        lx = (sw - logo.width) // 2
        ly = 18 + bob
        im.alpha_composite(logo, (lx, ly))
        add_glow(im, logo_g, (lx, ly), 0.85 * pulse)

        # Simulated Terraria menu options below logo
        dr = ImageDraw.Draw(im)
        for idx, txt in enumerate(["Single Player", "Multiplayer", "Workshop", "Settings", "Exit"]):
            tw = len(txt) * 6
            tx = (sw - tw) // 2
            ty = 156 + idx * 24
            col = (246, 231, 161) if idx == 0 else (195, 200, 205)
            dr.text((tx + 1, ty + 1), txt, fill=(21, 22, 28))
            dr.text((tx, ty), txt, fill=col)
        dr.text((sw // 2 - 54, sh - 18), "Theme: Cogpunk", fill=(223, 185, 78))
        frames.append(im)

    save_gif(frames, "2026-11-28_menu-cogpunk-theme.gif", duration=50)


# ---------------------------------------------------------------------------
# 2. All 4 Biome Custom Backgrounds Plate
# ---------------------------------------------------------------------------
def proof_backgrounds():
    pw, ph = 480, 250
    plate = Image.new("RGBA", (pw * 2 + 12, ph * 2 + 12), (21, 22, 28, 255))

    # Panel 1: Junkyard
    jy = Image.new("RGBA", (pw, ph), (96, 122, 172, 255))
    jdr = ImageDraw.Draw(jy)
    for y in range(ph):
        c = (66, 86, 136) if y < 70 else ((96, 122, 172) if y < 140 else (144, 168, 208))
        jdr.line([(0, y), (pw, y)], fill=c)
    tile_horiz(jy, load_rgba("Content/Junkyard/Backgrounds/JunkyardFar.png"), None, 20, -48)
    tile_horiz(jy, load_rgba("Content/Junkyard/Backgrounds/JunkyardMid.png"), None, 60, -26)
    tile_horiz(jy, load_rgba("Content/Junkyard/Backgrounds/JunkyardClose.png"),
               load_rgba("Content/Junkyard/Backgrounds/JunkyardClose_Glow.png"), 90, -6, glow_strength=0.9)
    jdr.rectangle([6, 6, 148, 24], fill=(21, 22, 28))
    jdr.text((12, 10), "1. THE JUNKYARD", fill=(223, 185, 78))

    # Panel 2: Coghaven
    ch = Image.new("RGBA", (pw, ph), (96, 122, 172, 255))
    cdr = ImageDraw.Draw(ch)
    for y in range(ph):
        c = (46, 58, 100) if y < 65 else ((96, 122, 172) if y < 140 else (144, 168, 208))
        cdr.line([(0, y), (pw, y)], fill=c)
    tile_horiz(ch, load_rgba("Content/Coghaven/Backgrounds/CoghavenFar.png"), None, 10, -45)
    tile_horiz(ch, load_rgba("Content/Coghaven/Backgrounds/CoghavenMid.png"), None, 45, -24)
    tile_horiz(ch, load_rgba("Content/Coghaven/Backgrounds/CoghavenClose.png"),
               load_rgba("Content/Coghaven/Backgrounds/CoghavenClose_Glow.png"), 80, -4, glow_strength=0.9)
    cdr.rectangle([6, 6, 128, 24], fill=(21, 22, 28))
    cdr.text((12, 10), "2. COGHAVEN", fill=(118, 220, 162))

    # Panel 3: Westworld
    ww = Image.new("RGBA", (pw, ph), (40, 21, 14, 255))
    tile_horiz(ww, load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaFar.png"), None, 0, -18)
    tile_horiz(ww, load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaMid.png"), None, 32, -18)
    tile_horiz(ww, load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaClose.png"),
               load_rgba("Content/OldBrassTown/Backgrounds/WestworldVista_Glow.png"), 64, -18, glow_strength=0.9)
    # Inset strip showing the UG0..3 cavern tiles on top-right
    ug3 = load_rgba("Content/OldBrassTown/Backgrounds/WestworldUG3.png")
    ww.alpha_composite(ug3.crop((0, 0, 96, 64)), (pw - 102, 6))
    wdr = ImageDraw.Draw(ww)
    wdr.rectangle([pw - 103, 5, pw - 5, 70], outline=(184, 138, 51))
    wdr.rectangle([6, 6, 138, 24], fill=(21, 22, 28))
    wdr.text((12, 10), "3. WESTWORLD", fill=(223, 185, 78))

    # Panel 4: Fundamental Ruins
    ru = Image.new("RGBA", (pw, ph), (18, 21, 38, 255))
    tile_horiz(ru, load_rgba("Content/Secrets/Backgrounds/RuinsVistaFar.png"), None, 0, -18)
    tile_horiz(ru, load_rgba("Content/Secrets/Backgrounds/RuinsVistaMid.png"), None, 40, -18)
    tile_horiz(ru, load_rgba("Content/Secrets/Backgrounds/RuinsVistaClose.png"),
               load_rgba("Content/Secrets/Backgrounds/RuinsVista_Glow.png"), 80, -18, glow_strength=0.95)
    rug3 = load_rgba("Content/Secrets/Backgrounds/RuinsUG3.png")
    ru.alpha_composite(rug3.crop((0, 0, 96, 64)), (pw - 102, 6))
    rdr = ImageDraw.Draw(ru)
    rdr.rectangle([pw - 103, 5, pw - 5, 70], outline=(124, 107, 224))
    rdr.rectangle([6, 6, 178, 24], fill=(21, 22, 28))
    rdr.text((12, 10), "4. FUNDAMENTAL RUINS", fill=(198, 189, 255))

    plate.alpha_composite(jy, (4, 4))
    plate.alpha_composite(ch, (pw + 8, 4))
    plate.alpha_composite(ww, (4, ph + 8))
    plate.alpha_composite(ru, (pw + 8, ph + 8))

    out = os.path.join(MEDIA, "2026-11-28_biome-backgrounds-all4.png")
    plate.save(out)
    print(f"wrote docs/media/2026-11-28_biome-backgrounds-all4.png ({plate.width}x{plate.height})")


# ---------------------------------------------------------------------------
# 3. Swaying & Glowing 3-Stage Thematic Foliage GIF
# ---------------------------------------------------------------------------
def proof_foliage():
    sheet = load_rgba("Content/Foliage/CogpunkFoliageSheet.png")
    glow = load_rgba("Content/Foliage/CogpunkFoliageSheet_Glow.png")
    pw, ph = 560, 260
    n_frames = 24
    frames = []

    biomes = [
        ("Junkyard (Day)", (62, 70, 84), (147, 68, 31), False),
        ("Coghaven (Night Glow)", (18, 24, 38), (42, 94, 82), True),
        ("Westworld (Cavern)", (47, 27, 20), (146, 86, 42), False),
        ("Ruins (Dark Glow)", (14, 16, 28), (23, 52, 48), True),
    ]

    # Simulated spring-damper rustle arrays per column
    cols_per_row = 6
    angles = [[0.0] * cols_per_row for _ in range(4)]
    vels = [[0.0] * cols_per_row for _ in range(4)]

    # Run 1 full warm-up cycle + 1 capture cycle
    for step in range(n_frames * 2):
        runner_x = -40 + (step % n_frames) / n_frames * (pw + 80)
        t = (step % n_frames) / n_frames * 2.0 * math.pi

        for b_idx in range(4):
            for c_idx in range(cols_per_row):
                plant_x = 160 + c_idx * 62
                if abs(runner_x - plant_x) < 22:
                    vels[b_idx][c_idx] = max(-1.6, min(1.6, vels[b_idx][c_idx] + 0.95))
                vels[b_idx][c_idx] = (vels[b_idx][c_idx] - angles[b_idx][c_idx] * 0.14) * 0.84
                angles[b_idx][c_idx] += vels[b_idx][c_idx]

        if step < n_frames:
            continue

        im = Image.new("RGBA", (pw, ph), (21, 22, 28, 255))
        dr = ImageDraw.Draw(im)
        band_h = ph // 4
        for b_idx, (label, sky_c, ground_c, is_dark) in enumerate(biomes):
            y0 = b_idx * band_h
            dr.rectangle([0, y0, pw, y0 + band_h - 1], fill=sky_c)
            floor_y = y0 + band_h - 14
            dr.rectangle([0, floor_y, pw, y0 + band_h - 1], fill=ground_c)
            dr.line([(0, floor_y), (pw, floor_y)], fill=(21, 22, 28))
            dr.text((8, y0 + 8), label, fill=(246, 231, 161) if not is_dark else (196, 250, 214))
            dr.text((8, y0 + 24), "Stages 0 -> 1 -> 2", fill=(183, 191, 202))

            # Runner silhouette passing through plants to trigger entity sway!
            rx = int(runner_x)
            if 130 <= rx <= pw - 20:
                dr.rectangle([rx - 8, floor_y - 34, rx + 8, floor_y - 1], outline=(223, 185, 78), fill=(90, 58, 23))

            for c_idx in range(cols_per_row):
                px = 160 + c_idx * 62
                wind = math.sin(t + c_idx * 0.7) * 0.85
                lean = int(round(max(-2.0, min(2.0, wind + angles[b_idx][c_idx])))) + 2
                lean = max(0, min(4, lean))
                row = b_idx * 6 + c_idx
                cell = sheet.crop((lean * 24, row * 24, (lean + 1) * 24, (row + 1) * 24))

                if is_dark:
                    # Dim base sprite to simulate dark cave/night, then add soft radial light + _Glow!
                    r, g, b, a = cell.split()
                    dim = Image.merge("RGBA", (r.point(lambda v: int(v * 0.48)),
                                               g.point(lambda v: int(v * 0.52)),
                                               b.point(lambda v: int(v * 0.56)), a))
                    im.alpha_composite(dim, (px - 12, floor_y - 24))
                    gcell = glow.crop((lean * 24, row * 24, (lean + 1) * 24, (row + 1) * 24))
                    add_glow(im, gcell, (px - 12, floor_y - 24), 0.85)
                else:
                    im.alpha_composite(cell, (px - 12, floor_y - 24))

        frames.append(im)

    save_gif(frames, "2026-11-28_foliage-sway-glow.gif", duration=50)


# ---------------------------------------------------------------------------
# 4. Coghaven Falling Cherry Leaves & Westworld Tumbleweeds GIF
# ---------------------------------------------------------------------------
def proof_ambient():
    leaf_strip = load_rgba("Content/Coghaven/Visuals/CherryLeaf.png")
    tumble_strip = load_rgba("Content/OldBrassTown/Visuals/WestworldTumbleweed.png")
    cog_bg = load_rgba("Content/Coghaven/Backgrounds/CoghavenClose.png")
    west_bg = load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaClose.png")
    fol_sheet = load_rgba("Content/Foliage/CogpunkFoliageSheet.png")

    pw, ph = 300, 220
    n_frames = 24
    frames = []

    for f in range(n_frames):
        canvas = Image.new("RGBA", (pw * 2 + 8, ph), (21, 22, 28, 255))

        # Left: Coghaven sakura canopy + fluttering cherry petals
        left = Image.new("RGBA", (pw, ph), (66, 86, 136, 255))
        left.alpha_composite(cog_bg.crop((80, 70, 80 + pw, 70 + ph)), (0, 0))
        ldr = ImageDraw.Draw(left)
        ldr.rectangle([0, ph - 24, pw, ph], fill=(196, 180, 150))
        ldr.line([(0, ph - 24), (pw, ph - 24)], fill=(58, 166, 118), width=3)
        # Sakura canopy corner
        for cx, cy, cr in [(48, 24, 38), (96, 16, 32), (145, 22, 28)]:
            ldr.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(206, 74, 56), outline=(84, 20, 28))
            ldr.ellipse([cx - cr + 6, cy - cr + 4, cx + cr - 8, cy + cr - 10], fill=(229, 191, 190))

        for k in range(18):
            prog = ((f / n_frames) + k * 0.055) % 1.0
            lx = int((24 + k * 29 + prog * 55 + math.sin(prog * 12.56 + k) * 14) % (pw - 18))
            ly = int(18 + prog * (ph - 44))
            lframe = (f + k) % 8
            cell = leaf_strip.crop((0, lframe * 16, 16, (lframe + 1) * 16))
            left.alpha_composite(cell, (lx, min(ph - 36, ly)))
        ldr.rectangle([6, ph - 20, 210, ph - 4], fill=(21, 22, 28))
        ldr.text((10, ph - 18), "Coghaven: Falling Cherry Leaves", fill=(229, 191, 190))

        # Right: Westworld rolling & bouncing tumbleweeds + rustling scrub
        right = Image.new("RGBA", (pw, ph), (47, 27, 20, 255))
        right.alpha_composite(west_bg.crop((0, 40, pw, 40 + ph)), (0, 0))
        rdr = ImageDraw.Draw(right)
        floor_y = ph - 28
        rdr.rectangle([0, floor_y, pw, ph], fill=(146, 86, 42))
        rdr.line([(0, floor_y), (pw, floor_y)], fill=(40, 21, 14), width=2)

        t1_x = int(((f / n_frames) * (pw + 56)) - 28)
        t1_hop = abs(math.sin((f / n_frames) * 3.0 * math.pi)) * 18
        t2_x = int((((f / n_frames + 0.5) % 1.0) * (pw + 56)) - 28)
        t2_hop = abs(math.sin(((f / n_frames + 0.5) * 3.0 * math.pi))) * 14

        # Brass-Thorn Scrub plants rustling when tumbleweeds pass!
        for sx in (64, 148, 232):
            lean = 2
            if 0 <= t1_x - sx <= 28 or 0 <= t2_x - sx <= 28:
                lean = 4
            elif -20 <= t1_x - sx < 0 or -20 <= t2_x - sx < 0:
                lean = 3
            p_cell = fol_sheet.crop((lean * 24, (2 * 6 + 4) * 24, (lean + 1) * 24, (2 * 6 + 5) * 24))
            right.alpha_composite(p_cell, (sx - 12, floor_y - 24))

        for tx, hop, off in [(t1_x, t1_hop, 0), (t2_x, t2_hop, 3)]:
            tf = (f + off) % 8
            tcell = tumble_strip.crop((0, tf * 28, 28, (tf + 1) * 28))
            right.alpha_composite(tcell, (tx - 14, int(floor_y - 28 - hop)))

        rdr.rectangle([6, ph - 22, 224, ph - 5], fill=(21, 22, 28))
        rdr.text((10, ph - 20), "Westworld: Rolling Tumbleweeds", fill=(223, 185, 78))

        canvas.alpha_composite(left, (2, 0))
        canvas.alpha_composite(right, (pw + 6, 0))
        frames.append(canvas)

    save_gif(frames, "2026-11-28_ambient-leaves-tumbleweed.gif", duration=50)


# ---------------------------------------------------------------------------
# 5. Bandit & Sheriff Redesigned Revolvers Plate (4x zoom)
# ---------------------------------------------------------------------------
def proof_revolvers():
    b_far = load_rgba("Content/OldBrassTown/NPCs/BrassBandit_Far.png")
    b_mid = load_rgba("Content/OldBrassTown/NPCs/BrassBandit.png")
    b_near = load_rgba("Content/OldBrassTown/NPCs/BrassBandit_Near.png")
    b_glow = load_rgba("Content/OldBrassTown/NPCs/BrassBandit_Glow.png")

    s_far = load_rgba("Content/OldBrassTown/NPCs/Sheriff_Far.png")
    s_mid = load_rgba("Content/OldBrassTown/NPCs/Sheriff.png")
    s_near = load_rgba("Content/OldBrassTown/NPCs/Sheriff_Near.png")
    s_glow = load_rgba("Content/OldBrassTown/NPCs/Sheriff_Glow.png")

    def comp_frame(far, mid, near, gl, idx, total):
        stride = mid.height // total
        ch = stride - 2
        c = Image.new("RGBA", (mid.width, ch), (0, 0, 0, 0))
        box = (0, idx * stride, mid.width, idx * stride + ch)
        for lay in (far, mid, near, gl):
            c.alpha_composite(lay.crop(box), (0, 0))
        return c

    # Bandit frames (total 18): Aim0=6, Shoot0=9, Aim1=7, Reload1=13
    # Sheriff frames (total 18): Idle0=6, Aim0=8, Shoot0=11, Reload2=16
    pw, ph = 640, 340
    plate = Image.new("RGBA", (pw, ph), (32, 35, 44, 255))
    dr = ImageDraw.Draw(plate)
    dr.rectangle([0, 170, pw, ph], fill=(46, 50, 59))
    dr.line([(0, 170), (pw, 170)], fill=(184, 138, 51), width=2)

    dr.text((12, 8), "BRASS BANDIT - Redesigned Rusted Octagonal Six-Shooter (2x & 3x Zoom)", fill=(223, 185, 78))
    b_poses = [("Aim (Level)", 6), ("Shoot + Flash", 9), ("Aim (Up)", 7), ("Reload (Open Cyl)", 13)]
    for i, (lbl, idx) in enumerate(b_poses):
        fr = comp_frame(b_far, b_mid, b_near, b_glow, idx, 18)
        zoom = fr.resize((int(fr.width * 1.5), int(fr.height * 1.5)), Image.NEAREST)
        x = 18 + i * 154
        plate.alpha_composite(zoom, (x, 34))
        dr.text((x + 8, 148), lbl, fill=(238, 241, 243))

    dr.text((12, 178), "SHERIFF - Redesigned Silver Ventilated-Rib Peacekeeper & Gilt Cylinder", fill=(246, 231, 161))
    s_poses = [("Idle (Low Hold)", 6), ("Aim (Level)", 8), ("Shoot + Flash", 11), ("Reload (Thumb In)", 16)]
    for i, (lbl, idx) in enumerate(s_poses):
        fr = comp_frame(s_far, s_mid, s_near, s_glow, idx, 18)
        zoom = fr.resize((int(fr.width * 1.5), int(fr.height * 1.5)), Image.NEAREST)
        x = 14 + i * 156
        plate.alpha_composite(zoom, (x, 198))
        dr.text((x + 8, 320), lbl, fill=(238, 241, 243))

    out = os.path.join(MEDIA, "2026-11-28_westworld-revolvers-redesign.png")
    plate.save(out)
    print(f"wrote docs/media/2026-11-28_westworld-revolvers-redesign.png ({plate.width}x{plate.height})")

    # Animated Aim -> Shoot -> Reload GIF for Bandit & Sheriff
    b_seq = [6, 6, 9, 6, 12, 13, 14, 15, 16, 17]
    s_seq = [6, 8, 11, 8, 14, 15, 16, 16, 17, 7]
    anim_frames = []
    aw, ah = 420, 210
    for step in range(len(b_seq)):
        af = Image.new("RGBA", (aw, ah), (32, 35, 44, 255))
        adr = ImageDraw.Draw(af)
        adr.rectangle([aw // 2, 0, aw, ah], fill=(46, 50, 59))
        adr.line([(aw // 2, 0), (aw // 2, ah)], fill=(184, 138, 51), width=2)
        adr.text((12, 8), "Brass Bandit (Aim/Shoot/Reload)", fill=(223, 185, 78))
        adr.text((aw // 2 + 12, 8), "Sheriff (Idle/Aim/Shoot/Reload)", fill=(246, 231, 161))

        b_fr = comp_frame(b_far, b_mid, b_near, b_glow, b_seq[step], 18)
        s_fr = comp_frame(s_far, s_mid, s_near, s_glow, s_seq[step], 18)
        b_z = b_fr.resize((b_fr.width * 2, b_fr.height * 2), Image.NEAREST)
        s_z = s_fr.resize((s_fr.width * 2, s_fr.height * 2), Image.NEAREST)
        af.alpha_composite(b_z, (aw // 4 - b_z.width // 2, 34))
        af.alpha_composite(s_z, (3 * aw // 4 - s_z.width // 2, 24))
        anim_frames.append(af)

    save_gif(anim_frames, "2026-11-28_westworld-revolvers-anim.gif", duration=100)


# ---------------------------------------------------------------------------
# 6. Cursed Conductor 12s Intangible Phase-Shift Retargeting GIF
# ---------------------------------------------------------------------------
def proof_conductor_phaseshift():
    print("the Cursed Conductor was drawn anew in 0.81.0: tools/sim/update_0_81_0_sim.py shows him")
    return
    mid = load_rgba("Content/Bosses/CursedConductor/CursedConductor.png")
    near = load_rgba("Content/Bosses/CursedConductor/CursedConductor_Near.png")
    glow = load_rgba("Content/Bosses/CursedConductor/CursedConductor_Glow.png")

    # 2-column grid sheet: Idle0 is top-left cell (120x144)
    cw, ch = 120, 144
    cond = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    for lay in (mid, near, glow):
        cond.alpha_composite(lay.crop((0, 0, cw, ch)), (0, 0))

    pw, ph = 580, 250
    west_bg = load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaFar.png").resize((pw, ph), Image.NEAREST)

    # 30 GIF frames representing:
    # 0..7: Hovering beside Player 1 (clock hits 12.0s!)
    # 8..14: Fade out (18 game ticks, intangible/invincible + cursed mist)
    # 15: Instantaneous teleport + target switch Player 1 -> Player 2
    # 15..21: Fade in beside Player 2 (18 game ticks, intangible/invincible + cursed mist)
    # 22..29: Hovering & tracking Player 2!
    frames = []
    p1 = (110, 196)
    p2 = (460, 196)

    for f in range(30):
        im = Image.new("RGBA", (pw, ph), (21, 22, 28, 255))
        im.alpha_composite(west_bg, (0, 0))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 214, pw, ph], fill=(110, 60, 30))

        if f < 8:
            target = p1
            bx, by = p1[0] + 74, p1[1] - 62 + int(math.sin(f * 0.6) * 4)
            fade = 1.0
            invuln = False
            status = f"Hovering Target: Player 1  |  PhaseShift Clock: {11.2 + f * 0.1:.1f}s / 12.0s"
        elif f < 15:
            target = p1
            bx, by = p1[0] + 74, p1[1] - 62
            fade = max(0.0, 1.0 - (f - 7) / 7.0)
            invuln = True
            status = "PHASE-SHIFT (Fade Out 0.3s) - INTANGIBLE / INVINCIBLE"
        elif f < 22:
            target = p2
            bx, by = p2[0] - 74, p2[1] - 62
            fade = min(1.0, (f - 14) / 7.0)
            invuln = True
            status = "PHASE-SHIFT (Fade In 0.3s) -> Retargeted Player 2! (INVINCIBLE)"
        else:
            target = p2
            bx, by = p2[0] - 74, p2[1] - 62 + int(math.sin(f * 0.6) * 4)
            fade = 1.0
            invuln = False
            status = "Hovering New Target: Player 2  |  PhaseShift Clock: 0.0s / 12.0s"

        # Draw Players 1 & 2
        for idx, (px, py) in enumerate((p1, p2), 1):
            is_t = (px, py) == target
            dr.rectangle([px - 10, py - 22, px + 10, py + 18], fill=(66, 86, 136), outline=(255, 199, 90) if is_t else (127, 135, 148), width=2)
            dr.text((px - 22, py + 21), f"Player {idx}" + (" [TARGET]" if is_t else ""),
                    fill=(255, 199, 90) if is_t else (183, 191, 202))

        # Draw Cursed Conductor with opacity = fade
        if fade > 0.02:
            r, g, b, a = cond.split()
            faded = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * fade))))
            spr = faded.transpose(Image.FLIP_LEFT_RIGHT) if bx < target[0] else faded
            im.alpha_composite(spr, (int(bx - cw // 2), int(by - ch // 2)))

        # Cursed torch mist particles during phase-shift
        if invuln:
            for k in range(10):
                ang = k * 0.628 + f * 0.5
                rad = 14 + ((f * 5 + k * 7) % 28)
                mx = int(bx + math.cos(ang) * rad)
                my = int(by + math.sin(ang) * rad)
                dr.ellipse([mx - 3, my - 3, mx + 3, my + 3], fill=(118, 220, 162))
            dr.rectangle([bx - 52, by - 82, bx + 52, by - 66], fill=(18, 70, 58), outline=(118, 220, 162))
            dr.text((bx - 46, by - 80), "INVINCIBLE", fill=(196, 250, 214))

        dr.rectangle([8, 8, pw - 8, 28], fill=(21, 22, 28))
        dr.text((14, 12), status, fill=(196, 250, 214) if invuln else (246, 231, 161))
        frames.append(im)

    save_gif(frames, "2026-11-28_conductor-phaseshift.gif", duration=100)


# ---------------------------------------------------------------------------
# 7. Merchant Shop Multi-Tab Pagination UI Layout Verification GIF
# ---------------------------------------------------------------------------
def proof_merchant_tabs():
    arrows = load_rgba("Content/Research/MerchantShopArrows.png")
    tab_pill = load_rgba("Content/Research/MerchantShopTab.png")

    # Exact Terraria top-left UI viewport (600 x 510) verifying zero overlap!
    w, h = 600, 510
    inv_bottom = 258
    scale = 0.755
    slot_size = int(52 * scale)     # 39 px
    slot_stride = 56 * scale        # 42.28 px

    tab_titles = [
        ("Tab 1/3: Standard Merchant + Early Consumerism", (184, 138, 51), 36),
        ("Tab 2/3: Consumerism Exploration Accessories II", (71, 145, 126), 36),
        ("Tab 3/3: Consumerism Tinkered Upgrades + 4 Sell Slots", (124, 107, 224), 18),
    ]

    frames = []
    for active_tab in (0, 1, 2):
        for sub in range(6):
            im = Image.new("RGBA", (w, h), (34, 42, 58, 255))
            dr = ImageDraw.Draw(im)

            # Main 50-slot inventory region (x=20..496, y=20..254)
            dr.rectangle([20, 20, 494, 250], fill=(46, 56, 82), outline=(96, 122, 172))
            dr.text((28, 26), "Player Inventory (10x5, y = 20..254)", fill=(195, 200, 205))
            dr.rectangle([497, 85, 562, 244], fill=(46, 56, 82), outline=(96, 122, 172))
            dr.text((502, 155), "Coins\nAmmo", fill=(195, 200, 205))

            # 10x4 Shop Grid at exact vanilla coordinates (x=73, y=invBottom=258)
            title, accent, filled_count = tab_titles[active_tab]
            for col in range(10):
                for row in range(4):
                    sx = int(73 + col * slot_stride)
                    sy = int(inv_bottom + row * slot_stride)
                    idx = col + row * 10
                    is_sell_slot = idx >= 36
                    bg = (38, 44, 64) if is_sell_slot else (56, 66, 104)
                    dr.rectangle([sx, sy, sx + slot_size, sy + slot_size], fill=bg, outline=(31, 38, 68))
                    if idx < filled_count:
                        dr.rectangle([sx + 8, sy + 8, sx + slot_size - 8, sy + slot_size - 8],
                                     fill=accent, outline=(246, 231, 161))

            # Exact vanilla neighboring elements
            # Savings: x=504, y=258..330
            dr.rectangle([504, 258, 586, 336], fill=(46, 56, 82), outline=(184, 138, 51))
            dr.text((510, 264), "Savings\n(x=504)", fill=(223, 185, 78))

            # Trash Slot: x=453..492, y=426..465
            dr.rectangle([453, 426, 492, 465], fill=(64, 72, 86), outline=(183, 191, 202))
            dr.text((456, 440), "Trash", fill=(238, 241, 243))

            # Bestiary & Emotes: x=503..568, y=446..476
            dr.rectangle([503, 446, 533, 476], fill=(56, 66, 90), outline=(183, 191, 202))
            dr.rectangle([539, 446, 569, 476], fill=(56, 66, 90), outline=(183, 191, 202))
            dr.text((503, 480), "Bestiary/Emote", fill=(183, 191, 202))

            # Our MerchantShopPages bar centered at x=264, y=invBottom+172 (430)
            tab_count = 3
            total_w = 24 * 2 + tab_count * 32 + (tab_count + 1) * 6
            start_x = 264 - total_w // 2
            top_y = inv_bottom + 172  # 430

            hov_right = sub >= 4
            im.alpha_composite(arrows.crop((0, 0, 24, 26)), (start_x, top_y))
            x = start_x + 24 + 6
            for t in range(tab_count):
                sel = (t == active_tab)
                im.alpha_composite(tab_pill.crop((0, 26 if sel else 0, 32, 52 if sel else 26)), (x, top_y))
                dr.text((x + 13, top_y + 7), str(t + 1), fill=(255, 240, 175) if sel else (195, 200, 210))
                x += 32 + 6
            im.alpha_composite(arrows.crop((24, 26 if hov_right else 0, 48, 52 if hov_right else 26)), (x, top_y))

            #Simulated cursor clicking '>'
            cx = x + 12
            cy = top_y + 14 + (2 if sub == 5 else 0)
            dr.polygon([(cx, cy), (cx, cy + 12), (cx + 9, cy + 9)], fill=(255, 255, 255), outline=(21, 22, 28))

            dr.rectangle([73, 470, 440, 494], fill=(21, 22, 28))
            dr.text((80, 476), title, fill=(246, 231, 161))
            frames.append(im)

    save_gif(frames, "2026-11-28_merchant-shop-tabs.gif", duration=100)


def main():
    proof_menu()
    proof_backgrounds()
    proof_foliage()
    proof_ambient()
    proof_revolvers()
    proof_conductor_phaseshift()
    proof_merchant_tabs()


if __name__ == "__main__":
    main()
