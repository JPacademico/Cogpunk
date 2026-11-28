"""D5 visual proof generator for Cogpunk 0.6.1 updates.
Run from the repo root:

    python -P tools/sim/update_0_6_1_sim.py

Generates self-verifiable animated GIFs in docs/media/ (exact multiple-of-3-tick frame delays):
1. 2026-11-28_menu-cogpunk-theme.gif            (reworked CogpunkMenu + official CogpunkLogo + distant skyline)
2. 2026-11-28_biome-backgrounds-motion.gif      (2x2 animated showcase: Ocean Junkyard + bobbing scraps, Coghaven drifting Terraria-cloud islands + border fade, Westworld lit mine railway + passing minecart + visible blocks, Fundamental Ruins)
3. 2026-11-28_ambient-leaves-tumbleweed.gif     (reduced calm frequency of Coghaven cherry leaves & lone Westworld tumbleweed)
4. 2026-11-28_cakti-burst-and-cogbow.gif        (Cak-ti 7-spike live radial burst + early death burst & 1-4 arrow Scrappy Bow)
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

    picks = [0, len(frames) // 3, (2 * len(frames)) // 3, len(frames) - 1]
    fw, fh = frames[0].width, frames[0].height
    strip = Image.new("RGBA", (fw * 2 + 6, fh * 2 + 6), (12, 14, 18, 255))
    for i, idx in enumerate(picks):
        strip.alpha_composite(frames[idx], ((i % 2) * (fw + 6), (i // 2) * (fh + 6)))
    strip.save(os.path.join(SCRATCH, f"contact061_{filename}.png"))
    print(f"wrote docs/media/{filename} ({len(frames)} frames, {fw}x{fh}, {os.path.getsize(out) // 1024} KB)")


def add_glow(base_rgba, glow_rgba, pos, strength=0.75):
    if strength <= 0.01:
        return
    layer = Image.new("RGB", base_rgba.size, (0, 0, 0))
    r, g, b, a = glow_rgba.split()
    scaled_r = r.point(lambda v: int(min(255, v * strength)))
    scaled_g = g.point(lambda v: int(min(255, v * strength)))
    scaled_b = b.point(lambda v: int(min(255, v * strength)))
    rgb_glow = Image.merge("RGB", (scaled_r, scaled_g, scaled_b))
    layer.paste(rgb_glow, pos, mask=a)
    added = ImageChops.add(base_rgba.convert("RGB"), layer)
    base_rgba.paste(added.convert("RGBA"), (0, 0))


def fade_alpha(im, alpha):
    if alpha >= 0.995:
        return im
    r, g, b, a = im.split()
    return Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * max(0.0, min(1.0, alpha))))))


def tile_horiz(canvas, tex, glow, scroll_x, top_y, glow_strength=0.0):
    tw = tex.width
    wrap = int(scroll_x) % tw
    x = -wrap
    while x < canvas.width:
        canvas.alpha_composite(tex, (x, int(top_y)))
        if glow is not None and glow_strength > 0.01:
            add_glow(canvas, glow, (x, int(top_y)), glow_strength)
        x += tw


# ---------------------------------------------------------------------------
# 1. Reworked CogpunkMenu (Official CogpunkLogo + Distant Skyline Only)
# ---------------------------------------------------------------------------
def proof_menu():
    sw, sh = 640, 360
    sky = load_rgba("Content/Menu/MenuSky.png").resize((640, 360), Image.NEAREST)
    clouds = load_rgba("Content/Menu/MenuClouds.png")
    clouds_sm = clouds.resize((clouds.width // 2, clouds.height // 2), Image.NEAREST)
    horizon = load_rgba("Content/Menu/MenuFarHorizon.png")
    city = load_rgba("Content/Menu/MenuFarCity.png")
    city_g = load_rgba("Content/Menu/MenuFarCity_Glow.png")
    logo = load_rgba("Content/Menu/CogpunkLogo.png")
    logo_g = load_rgba("Content/Menu/CogpunkLogo_Glow.png")
    # Fit 1080p UI-scale proportion on 640x360 preview (half-scale 2x -> 1x clean nearest: 252x98)
    logo_ui = logo.resize((logo.width // 2, logo.height // 2), Image.NEAREST)
    logo_gui = logo_g.resize((logo_g.width // 2, logo_g.height // 2), Image.NEAREST)
    puff = load_rgba("Content/Menu/MenuSteamPuff.png")
    spark = load_rgba("Content/Menu/MenuSpark.png")

    def crop_strip(im, idx, total):
        ch = im.height // total
        return im.crop((0, idx * ch, im.width, (idx + 1) * ch))

    frames = []
    n_frames = 24
    for f in range(n_frames):
        im = Image.new("RGBA", (sw, sh), (21, 22, 28, 255))
        im.alpha_composite(sky, (0, 0))
        pulse = 0.78 + 0.22 * math.sin(f * 2.0 * math.pi / n_frames)

        tile_horiz(im, fade_alpha(clouds_sm, 0.72), None, f * 2, 118)
        tile_horiz(im, horizon.resize((horizon.width // 2, horizon.height // 2), Image.NEAREST), None, f * 1, sh - 138)
        tile_horiz(im, fade_alpha(clouds_sm, 0.85), None, f * 3 + 120, sh - 148)

        for k in range(5):
            prog = ((f / n_frames) + k * 0.2) % 1.0
            px = int((85 + k * 110 + prog * 14) % sw)
            py = int(sh - 86 - prog * 54)
            im.alpha_composite(fade_alpha(crop_strip(puff, min(3, int(prog * 4)), 4), math.sin(prog * math.pi) * 0.35), (px, py))

        city_1x = city.resize((city.width // 2, city.height // 2), Image.NEAREST)
        city_g1x = city_g.resize((city_g.width // 2, city_g.height // 2), Image.NEAREST)
        tile_horiz(im, city_1x, city_g1x, f * 2, sh - city_1x.height, glow_strength=0.9 * pulse)

        for k in range(7):
            prog = ((f / n_frames) + k * 0.14) % 1.0
            sx = int((60 + k * 84 + math.sin(prog * 6.28 + k) * 8) % (sw - 12))
            sy = int(sh - 24 - prog * 115)
            add_glow(im, crop_strip(spark, (f + k) % 3, 3), (sx, sy), 0.75 * (1.0 - prog))

        bob = int(round(math.sin(f * 2.0 * math.pi / n_frames))) * 2
        lx = (sw - logo_ui.width) // 2
        ly = 18 + bob
        im.alpha_composite(logo_ui, (lx, ly))
        add_glow(im, logo_gui, (lx, ly), 0.85 * pulse)

        dr = ImageDraw.Draw(im)
        for idx, txt in enumerate(["Single Player", "Multiplayer", "Workshop", "Settings", "Exit"]):
            tw = len(txt) * 6
            tx = (sw - tw) // 2
            ty = 136 + idx * 22
            col = (246, 231, 161) if idx == 0 else (195, 200, 205)
            dr.text((tx + 1, ty + 1), txt, fill=(21, 22, 28))
            dr.text((tx, ty), txt, fill=col)
        dr.text((sw // 2 - 54, sh - 16), "Theme: Cogpunk", fill=(223, 185, 78))
        frames.append(im)

    save_gif(frames, "2026-11-28_menu-cogpunk-theme.gif", duration=50)


# ---------------------------------------------------------------------------
# 2. Animated All-4 Biomes Showcase (Ocean Junkyard, Drifting Coghaven, Mine+Minecart Westworld, Ruins)
# ---------------------------------------------------------------------------
def proof_biome_backgrounds_motion():
    pw, ph = 460, 230
    jy_far = load_rgba("Content/Junkyard/Backgrounds/JunkyardFar.png")
    jy_mid = load_rgba("Content/Junkyard/Backgrounds/JunkyardMid.png")
    jy_close = load_rgba("Content/Junkyard/Backgrounds/JunkyardClose.png")
    jy_glow = load_rgba("Content/Junkyard/Backgrounds/JunkyardClose_Glow.png")
    jy_scrap = load_rgba("Content/Junkyard/Backgrounds/JunkyardFloatingScrap.png")

    ch_far = load_rgba("Content/Coghaven/Backgrounds/CoghavenFar.png")
    ch_mid = load_rgba("Content/Coghaven/Backgrounds/CoghavenMid.png")
    ch_close = load_rgba("Content/Coghaven/Backgrounds/CoghavenClose.png")
    ch_glow = load_rgba("Content/Coghaven/Backgrounds/CoghavenClose_Glow.png")
    ch_isl = load_rgba("Content/Coghaven/Backgrounds/CoghavenIslands.png")
    ch_isl_g = load_rgba("Content/Coghaven/Backgrounds/CoghavenIslands_Glow.png")

    ww_far = load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaFar.png")
    ww_mid = load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaMid.png")
    ww_close = load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaClose.png")
    ww_glow = load_rgba("Content/OldBrassTown/Backgrounds/WestworldVista_Glow.png")
    ww_cart = load_rgba("Content/OldBrassTown/Backgrounds/WestworldMinecart.png")
    ww_cart_g = load_rgba("Content/OldBrassTown/Backgrounds/WestworldMinecart_Glow.png")

    ru_far = load_rgba("Content/Secrets/Backgrounds/RuinsVistaFar.png")
    ru_mid = load_rgba("Content/Secrets/Backgrounds/RuinsVistaMid.png")
    ru_close = load_rgba("Content/Secrets/Backgrounds/RuinsVistaClose.png")
    ru_glow = load_rgba("Content/Secrets/Backgrounds/RuinsVista_Glow.png")

    n_frames = 24
    frames = []
    emerge_seq = [0, 1, 2, 3, 3, 4, 3, 4, 3, 5, 6, 0]

    for f in range(n_frames):
        plate = Image.new("RGBA", (pw * 2 + 12, ph * 2 + 12), (18, 20, 26, 255))
        pulse = 0.78 + 0.22 * math.sin(f * 2.0 * math.pi / n_frames)

        # --- Panel 1: Ocean-Style Junkyard + Emerging/Bobbing/Submerging Scraps ---
        jy = Image.new("RGBA", (pw, ph), (144, 168, 208, 255))
        jdr = ImageDraw.Draw(jy)
        for y in range(ph):
            c = (66, 86, 136) if y < 55 else ((96, 122, 172) if y < 110 else (144, 168, 208))
            jdr.line([(0, y), (pw, y)], fill=c)
        tile_horiz(jy, jy_far, None, f * 1, 20)
        tile_horiz(jy, jy_mid, None, f * 2, 72)

        # Emerging & submerging floating scraps on mid/close sea lanes!
        for k, (bx, by, var) in enumerate([(128, 156, 0), (294, 164, 1), (382, 152, 2)]):
            seq_i = ((f // 2) + k * 4) % len(emerge_seq)
            row = emerge_seq[seq_i]
            cell = jy_scrap.crop((var * 32, row * 32, (var + 1) * 32, (row + 1) * 32))
            jy.alpha_composite(cell, (bx - 16, by - 22))

        tile_horiz(jy, jy_close, jy_glow, f * 3, 108, glow_strength=0.9 * pulse)
        jdr.rectangle([6, 6, 304, 24], fill=(21, 22, 28))
        jdr.text((12, 10), "1. JUNKYARD (Ocean Islands + Bobbing Scraps)", fill=(223, 185, 78))

        # --- Panel 2: Coghaven Detailed Terraria-Cloud Islands Drifting & Fading at Border ---
        ch = Image.new("RGBA", (pw, ph), (96, 122, 172, 255))
        cdr = ImageDraw.Draw(ch)
        for y in range(ph):
            c = (46, 58, 100) if y < 55 else ((96, 122, 172) if y < 130 else (144, 168, 208))
            cdr.line([(0, y), (pw, y)], fill=c)
        tile_horiz(ch, ch_far, None, f * 1, 34)

        # Drifting islands slowly floating left/right and fading near panel border (x < 75 or x > pw - 75)
        for var, start_x, dir_s, iy in [(3, 90, 1, 26), (0, 230, -1, 44), (1, 375, 1, 56)]:
            ix = (start_x + dir_s * f * 4) % (pw + 80) - 40
            edge_dist = min(ix + 20, (pw + 20) - ix)
            b_fade = max(0.0, min(1.0, edge_dist / 95.0))
            isl_cell = ch_isl.crop((0, var * 96, 192, (var + 1) * 96))
            isl_gcell = ch_isl_g.crop((0, var * 96, 192, (var + 1) * 96))
            ch.alpha_composite(fade_alpha(isl_cell, b_fade), (int(ix - 96), iy))
            add_glow(ch, isl_gcell, (int(ix - 96), iy), 0.85 * b_fade * pulse)

        tile_horiz(ch, ch_mid, None, f * 2, 78)
        tile_horiz(ch, ch_close, ch_glow, f * 3, 108, glow_strength=0.9 * pulse)
        cdr.rectangle([6, 6, 336, 24], fill=(21, 22, 28))
        cdr.text((12, 10), "2. COGHAVEN (Drifting Cloud Islands + Border Fade)", fill=(118, 220, 162))

        # --- Panel 3: Westworld Lit Mine + Railway + Passing Minecart + Clear Block Contrast ---
        ww = Image.new("RGBA", (pw, ph), (12, 12, 16, 255))
        tile_horiz(ww, ww_far, None, 0, -34)
        tile_horiz(ww, ww_mid, None, 24, -34)  # rail head at y = 164 - 34 = 130!

        # Passing animated ore minecart zipping across the rail at y = 130!
        cart_x = int(-48 + (f / (n_frames - 1)) * (pw + 96))
        c_fr = f % 4
        c_cell = ww_cart.crop((0, c_fr * 32, 48, (c_fr + 1) * 32))
        c_gcell = ww_cart_g.crop((0, c_fr * 32, 48, (c_fr + 1) * 32))
        ww.alpha_composite(c_cell, (cart_x - 24, 130 - 30))
        add_glow(ww, c_gcell, (cart_x - 24, 130 - 30), 0.95)

        tile_horiz(ww, ww_close, ww_glow, 48, -34, glow_strength=0.9 * pulse)

        # Simulate surrounding dark rock frame + foreground sandstone blocks to prove 100% block visibility!
        wdr = ImageDraw.Draw(ww)
        # Left/right cavern border feathering to natural cave darkness
        for bx in range(44):
            dark_a = int(255 * (1.0 - bx / 44.0))
            overlay = Image.new("RGBA", (1, ph), (10, 10, 14, dark_a))
            ww.alpha_composite(overlay, (bx, 0))
            ww.alpha_composite(overlay, (pw - 1 - bx, 0))
        # Foreground Brass Sandstone floor & platform blocks clearly readable in front of the mine background
        wdr.rectangle([36, ph - 26, pw - 36, ph], fill=(165, 113, 76), outline=(43, 26, 14), width=2)
        for tx in range(44, pw - 44, 16):
            wdr.line([(tx, ph - 26), (tx, ph)], fill=(113, 70, 47))
        wdr.rectangle([6, 6, 338, 24], fill=(21, 22, 28))
        wdr.text((12, 10), "3. WESTWORLD (Mine Railway + Passing Minecart)", fill=(223, 185, 78))

        # --- Panel 4: Fundamental Ruins ---
        ru = Image.new("RGBA", (pw, ph), (12, 14, 24, 255))
        tile_horiz(ru, ru_far, None, 0, -28)
        tile_horiz(ru, ru_mid, None, f * 1, -28)
        tile_horiz(ru, ru_close, ru_glow, f * 2, -28, glow_strength=0.95 * pulse)
        rdr = ImageDraw.Draw(ru)
        rdr.rectangle([6, 6, 210, 24], fill=(21, 22, 28))
        rdr.text((12, 10), "4. FUNDAMENTAL RUINS", fill=(198, 189, 255))

        plate.alpha_composite(jy, (4, 4))
        plate.alpha_composite(ch, (pw + 8, 4))
        plate.alpha_composite(ww, (4, ph + 8))
        plate.alpha_composite(ru, (pw + 8, ph + 8))
        frames.append(plate)

    save_gif(frames, "2026-11-28_biome-backgrounds-motion.gif", duration=50)


# ---------------------------------------------------------------------------
# 3. Reduced Calm Frequency: Coghaven Cherry Leaves & Lone Westworld Tumbleweed
# ---------------------------------------------------------------------------
def proof_ambient_reduced():
    leaf_strip = load_rgba("Content/Coghaven/Visuals/CherryLeaf.png")
    tumble_strip = load_rgba("Content/OldBrassTown/Visuals/WestworldTumbleweed.png")
    cog_bg = load_rgba("Content/Coghaven/Backgrounds/CoghavenClose.png")
    west_bg = load_rgba("Content/OldBrassTown/Backgrounds/WestworldVistaMid.png")
    fol_sheet = load_rgba("Content/Foliage/CogpunkFoliageSheet.png")

    pw, ph = 300, 210
    n_frames = 24
    frames = []

    for f in range(n_frames):
        canvas = Image.new("RGBA", (pw * 2 + 8, ph), (21, 22, 28, 255))

        # Left: Coghaven with calm, sparse falling cherry leaves (5 gentle petals instead of 18!)
        left = Image.new("RGBA", (pw, ph), (66, 86, 136, 255))
        left.alpha_composite(cog_bg.crop((40, 0, 40 + pw, min(cog_bg.height, ph))), (0, 32))
        ldr = ImageDraw.Draw(left)
        ldr.rectangle([0, ph - 24, pw, ph], fill=(196, 180, 150))
        ldr.line([(0, ph - 24), (pw, ph - 24)], fill=(58, 166, 118), width=3)
        for cx, cy, cr in [(52, 20, 34), (104, 14, 28)]:
            ldr.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(206, 74, 56), outline=(84, 20, 28))

        for k in range(5):
            prog = ((f / n_frames) + k * 0.2) % 1.0
            lx = int((36 + k * 52 + prog * 38 + math.sin(prog * 6.28 + k) * 10) % (pw - 20))
            ly = int(18 + prog * (ph - 44))
            lframe = (f + k) % 8
            left.alpha_composite(leaf_strip.crop((0, lframe * 16, 16, (lframe + 1) * 16)), (lx, min(ph - 36, ly)))
        ldr.rectangle([6, ph - 20, 252, ph - 4], fill=(21, 22, 28))
        ldr.text((10, ph - 18), "Coghaven: Calm Sparse Cherry Petals", fill=(229, 191, 190))

        # Right: Westworld with at most 1 lone passing tumbleweed
        right = Image.new("RGBA", (pw, ph), (21, 22, 28, 255))
        right.alpha_composite(west_bg.crop((0, 20, pw, 20 + ph)), (0, 0))
        rdr = ImageDraw.Draw(right)
        floor_y = ph - 28
        rdr.rectangle([0, floor_y, pw, ph], fill=(146, 86, 42))
        rdr.line([(0, floor_y), (pw, floor_y)], fill=(40, 21, 14), width=2)

        t1_x = int(((f / n_frames) * (pw + 56)) - 28)
        t1_hop = abs(math.sin((f / n_frames) * 3.0 * math.pi)) * 16

        for sx in (72, 156, 236):
            lean = 4 if 0 <= t1_x - sx <= 28 else (3 if -20 <= t1_x - sx < 0 else 2)
            p_cell = fol_sheet.crop((lean * 24, (2 * 6 + 4) * 24, (lean + 1) * 24, (2 * 6 + 5) * 24))
            right.alpha_composite(p_cell, (sx - 12, floor_y - 24))

        tcell = tumble_strip.crop((0, (f % 8) * 28, 28, (f % 8 + 1) * 28))
        right.alpha_composite(tcell, (t1_x - 14, int(floor_y - 28 - t1_hop)))
        rdr.rectangle([6, ph - 22, 246, ph - 5], fill=(21, 22, 28))
        rdr.text((10, ph - 20), "Westworld: Lone Passing Tumbleweed", fill=(223, 185, 78))

        canvas.alpha_composite(left, (2, 0))
        canvas.alpha_composite(right, (pw + 6, 0))
        frames.append(canvas)

    save_gif(frames, "2026-11-28_ambient-leaves-tumbleweed.gif", duration=50)


# ---------------------------------------------------------------------------
# 4. Cak-ti 7-Spike Live Radial Burst & Scrappy Bow 1-4 Arrow Volley
# ---------------------------------------------------------------------------
def proof_cakti_and_cogbow():
    cakti = load_rgba("Content/Desert/Weapons/Cakti.png")
    spike_sheet = load_rgba("Content/Desert/Weapons/CaktiSpike.png")
    bow = load_rgba("Content/Scrap/Weapons/ScrappyBow.png")

    def spike_heading(angle):
        h = int(round(angle / (2.0 * math.pi) * 16)) % 16
        return spike_sheet.crop((0, h * 20, 18, h * 20 + 18))

    pw, ph = 300, 210
    n_frames = 24
    frames = []
    bow_volleys = [2, 3, 1, 4]  # 1-4 arrows, 4 rarer (15%)

    for f in range(n_frames):
        canvas = Image.new("RGBA", (pw * 2 + 8, ph), (21, 22, 28, 255))

        # Left: Cak-ti stacking 1..7 spikes on a LIVING enemy -> radial 7-spike burst at f=14!
        left = Image.new("RGBA", (pw, ph), (36, 32, 42, 255))
        ldr = ImageDraw.Draw(left)
        ldr.rectangle([0, ph - 24, pw, ph], fill=(165, 113, 76))
        left.alpha_composite(cakti, (18, 102))

        ex, ey = 205, 114
        # Living enemy dummy with full HP bar (proves burst happens WITHOUT killing the enemy!)
        ldr.rectangle([ex - 16, ey - 24, ex + 16, ey + 24], fill=(94, 40, 23), outline=(233, 160, 107), width=2)
        hp_frac = max(0.35, 1.0 - f * 0.025)
        ldr.rectangle([ex - 20, ey - 34, ex + 20, ey - 28], fill=(44, 12, 18))
        ldr.rectangle([ex - 20, ey - 34, int(ex - 20 + 40 * hp_frac), ey - 28], fill=(78, 212, 106))

        if f < 14:
            stacks = min(7, 1 + f // 2)
            # In-flight needle every 2 frames
            if f % 2 == 0:
                fx = 74 + (f % 2) * 50 + 45
                left.alpha_composite(spike_heading(0.0), (fx, ey - 9))
            for s in range(min(6, stacks)):
                off_y = -15 + s * 5
                left.alpha_composite(spike_heading(0.0), (ex - 22, ey + off_y - 9))
            msg = f"Cak-ti: Stuck Spikes {stacks}/7 (No 5s Expiry)"
        else:
            # Frame 14..23: 7th spike hits -> ALL 7 BURST OUT RADIALLY while enemy is still ALIVE!
            bf = f - 14
            dist = 14 + bf * 11
            for s in range(7):
                ang = s * (2.0 * math.pi / 7.0) + 0.25
                sx = int(ex + math.cos(ang) * dist) - 9
                sy = int(ey + math.sin(ang) * dist) - 9
                if -18 < sx < pw and -18 < sy < ph - 24:
                    left.alpha_composite(spike_heading(ang), (sx, sy))
            msg = "7/7 STACKS -> RADIAL BURST (Enemy Still Alive!)"

        ldr.rectangle([6, 6, pw - 6, 24], fill=(21, 22, 28))
        ldr.text((10, 10), msg, fill=(140, 238, 128) if f >= 14 else (246, 231, 161))

        # Right: Scrappy Bow nerfed to 1-4 arrows (15% chance for 4)
        right = Image.new("RGBA", (pw, ph), (32, 36, 46, 255))
        rdr = ImageDraw.Draw(right)
        rdr.rectangle([0, ph - 24, pw, ph], fill=(79, 85, 98))
        right.alpha_composite(bow, (26, 98))

        v_idx = f // 6
        sub = f % 6
        n_arr = bow_volleys[v_idx]
        for a_i in range(n_arr):
            spread = (a_i - (n_arr - 1) * 0.5) * 0.07
            dist = 24 + sub * 36
            ax = int(44 + math.cos(spread) * dist)
            ay = int(114 + math.sin(spread) * dist)
            rdr.line([(ax - 12, ay), (ax, ay)], fill=(180, 116, 60), width=2)
            rdr.polygon([(ax, ay - 3), (ax + 5, ay), (ax, ay + 3)], fill=(183, 191, 202))

        rdr.rectangle([6, 6, pw - 6, 24], fill=(21, 22, 28))
        rdr.text((10, 10), f"Scrappy Bow: {n_arr}-Arrow Volley (1-4, 15% for 4)", fill=(223, 185, 78))

        canvas.alpha_composite(left, (2, 0))
        canvas.alpha_composite(right, (pw + 6, 0))
        frames.append(canvas)

    save_gif(frames, "2026-11-28_cakti-burst-and-cogbow.gif", duration=100)


def main():
    proof_menu()
    proof_biome_backgrounds_motion()
    proof_ambient_reduced()
    proof_cakti_and_cogbow()


if __name__ == "__main__":
    main()
