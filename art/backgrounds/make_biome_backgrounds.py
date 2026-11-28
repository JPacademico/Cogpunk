"""Generator for all four Cogpunk biome custom backgrounds & dynamic ambient sprites (0.6.1 update, D4).
Run from the repo root:

    python -P art/backgrounds/make_biome_backgrounds.py

Strictly uses colours from art/palettes/cogpunk.gpl, draws at 1x, cleans lone interior noise, and
exports at 200% nearest-neighbour (zero mixels, zero semi-transparent pixels).

Outputs:
1. Junkyard (Content/Junkyard/Backgrounds/) — Ocean-biome horizon with Scrap Islands & bobbing scraps:
    JunkyardFar.png (640x240), JunkyardMid.png (640x200),
    JunkyardClose.png (640x160), JunkyardClose_Glow.png (640x160),
    JunkyardFloatingScrap.png (96x224: 3 scrap variants x 7 emerge/bob/submerge frames, 32x32 2x each)
2. Coghaven (Content/Coghaven/Backgrounds/) — Terraria-cloud sea & detailed drifting sky islands:
    CoghavenFar.png (640x220), CoghavenMid.png (640x192),
    CoghavenClose.png (640x168), CoghavenClose_Glow.png (640x168),
    CoghavenIslands.png (192x384: 4 detailed floating cloud islands, 192x96 2x each),
    CoghavenIslands_Glow.png (192x384)
3. Westworld / Old Brass Town (Content/OldBrassTown/Backgrounds/) — Dark Mine & Railway + Minecart:
    WestworldUG0..3.png,
    WestworldVistaFar.png (512x288), WestworldVistaMid.png (512x288),
    WestworldVistaClose.png (512x288), WestworldVista_Glow.png (512x288),
    WestworldMinecart.png (48x128: 4 wheel-spin frames, 48x32 2x each),
    WestworldMinecart_Glow.png (48x128)
4. Fundamental Ruins (Content/Secrets/Backgrounds/):
    RuinsUG0..3.png,
    RuinsVistaFar.png (512x288), RuinsVistaMid.png (512x288),
    RuinsVistaClose.png (512x288), RuinsVista_Glow.png (512x288)
"""
import math
import os
from PIL import Image

ROOT = os.getcwd()

# Exact RGB colours from art/palettes/cogpunk.gpl
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]
IRON = [(21, 22, 28), (46, 50, 59), (61, 66, 78), (79, 85, 98), (102, 109, 123), (127, 135, 148), (155, 163, 175), (183, 191, 202)]
VERDIGRIS = [(23, 52, 48), (42, 94, 82), (71, 145, 126), (140, 201, 176)]
LEATHER = [(47, 27, 20), (91, 54, 38), (138, 90, 60)]
HIDE = [(47, 27, 20), (91, 54, 38), (113, 70, 47), (138, 90, 60), (165, 113, 76), (194, 142, 98), (222, 180, 132)]
OAK = [(40, 21, 14), (76, 40, 22), (110, 60, 30), (146, 86, 42), (180, 116, 60), (212, 154, 90)]
STEAM = [(138, 144, 150), (195, 200, 205), (238, 241, 243), (255, 255, 255)]
EMBER = [(77, 20, 10), (163, 48, 26), (236, 113, 40), (255, 199, 90)]
AETHER = [(34, 26, 69), (70, 58, 147), (124, 107, 224), (198, 189, 255)]
CRIMSON = [(44, 12, 18), (84, 20, 28), (126, 30, 36), (168, 44, 42), (206, 74, 56), (236, 122, 88)]
DENIM = [(18, 21, 38), (31, 38, 68), (46, 58, 100), (66, 86, 136), (96, 122, 172), (144, 168, 208)]
GHOST = [(10, 34, 32), (18, 70, 58), (30, 114, 88), (58, 166, 118), (118, 220, 162), (196, 250, 214)]
SAGE = [(24, 52, 34), (54, 116, 74), (100, 158, 106), (150, 192, 144), (192, 220, 174), (228, 241, 206)]
IVORY = [(52, 38, 30), (104, 84, 64), (152, 132, 104), (196, 180, 150), (228, 218, 192), (250, 246, 230)]


def rgba(c):
    return (c[0], c[1], c[2], 255)


def despeckle(im, wrap_x=True):
    w, h = im.size
    px = im.load()
    fixes = []
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if c[3] == 0:
                continue
            nbs = []
            same = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx = (x + dx) % w if wrap_x else (x + dx)
                ny = y + dy
                if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] > 0:
                    nc = px[nx, ny]
                    nbs.append(nc)
                    if nc == c:
                        same = True
                else:
                    nbs.append(None)
            if not same and None not in nbs:
                fixes.append((x, y, max(set(nbs), key=nbs.count)))
    for x, y, col in fixes:
        px[x, y] = col


def save_2x(im, rel_dir, name, clean=True, wrap_x=True):
    if clean:
        despeckle(im, wrap_x=wrap_x)
    out_dir = os.path.join(ROOT, rel_dir)
    os.makedirs(out_dir, exist_ok=True)
    out = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    path = os.path.join(out_dir, name)
    out.save(path)
    print(f"wrote {rel_dir}/{name} ({out.width}x{out.height})")


def make_ug_wrap(period_im):
    pw, ph = period_im.size
    assert pw == 64
    out = Image.new("RGBA", (80, ph), (0, 0, 0, 255))
    src = period_im.load()
    dst = out.load()
    for y in range(ph):
        for x in range(80):
            dst[x, y] = src[(x - 8) % 64, y]
    return out


# ===========================================================================
# 1. THE JUNKYARD — Ocean-Biome Horizon + Scrap Islands + Bobbing Sea Scraps
# ===========================================================================
def draw_scrap_island(px, w, h, cx, water_y, half_w, height, style="hull"):
    """Draw a low, non-invasive Ocean-style island of scrap sitting on the sea at `water_y`."""
    for dx in range(-half_w, half_w + 1):
        u = abs(dx) / max(1.0, half_w)
        prof = max(0, int(round(height * (1.0 - u * u * 0.85) + 1.8 * math.sin(dx * 0.55))))
        top = water_y - prof
        for y in range(top, water_y + 1):
            if not (0 <= y < h):
                continue
            if y == top:
                col = IRON[2] if dx > 0 else COPPER[3]
            elif y < top + 3:
                col = COPPER[2] if (dx // 2) % 3 == 0 else BRASS[2]
            else:
                col = IRON[3] if (dx + y) % 5 == 0 else (COPPER[1] if dx < 0 else IRON[2])
            px[(cx + dx) % w, y] = rgba(col)

        # Subtle reflection under island in the ocean water (2-4 px deep)
        refl_d = min(5, max(1, prof // 3))
        for ry in range(1, refl_d + 1):
            if 0 <= water_y + ry < h and (ry + dx) % 2 == 0:
                px[(cx + dx) % w, water_y + ry] = rgba(DENIM[1])

    # White ocean surf foam line lapping the island's waterline!
    for dx in range(-half_w - 2, half_w + 3):
        if 0 <= water_y < h and abs(dx) % 4 != 3:
            px[(cx + dx) % w, water_y] = rgba(STEAM[2] if abs(dx) < half_w else DENIM[5])

    if style == "hull":
        # Tilted half-beached iron cargo bow & small crooked derrick mast
        for k in range(12):
            hx = (cx - 4 + k) % w
            hy = water_y - height - k // 3 + 2
            for dy in range(0, 6):
                if 0 <= hy + dy < h:
                    px[hx, hy + dy] = rgba(COPPER[2] if dy == 0 else (IRON[3] if dy < 3 else IRON[1]))
        # Small crooked mast
        mx = (cx - 6) % w
        for y in range(water_y - height - 9, water_y - height + 2):
            if 0 <= y < h:
                px[mx, y] = rgba(IRON[2])
        for k in range(9):
            if 0 <= water_y - height - 7 + k // 3 < h:
                px[(mx + k) % w, water_y - height - 7 + k // 3] = rgba(IRON[3])

    elif style == "cog_atoll":
        # Half-buried rusted gear rim & leaning pipe stack on a small salvage reef
        gy_c = water_y - height + 2
        for dy in range(-7, 5):
            for dx in range(-7, 8):
                r = math.hypot(dx, dy)
                if 3.2 <= r <= 6.8 and 0 <= gy_c + dy <= water_y:
                    px[(cx + 3 + dx) % w, gy_c + dy] = rgba(BRASS[3] if dx + dy < 0 else COPPER[1])
        # Leaning rusted pipe
        for k in range(8):
            py = water_y - height - k + 1
            if 0 <= py < h:
                px[(cx - 5 - k // 3) % w, py] = rgba(COPPER[2])
                px[(cx - 4 - k // 3) % w, py] = rgba(IRON[1])


def build_junkyard():
    rel = "Content/Junkyard/Backgrounds"

    # --- 1. JunkyardFar.png (320x120 1x -> 640x240 2x): Open Ocean Horizon + 2 Distant Scrap Islands ---
    w, h_far = 320, 120
    far = Image.new("RGBA", (w, h_far), (0, 0, 0, 0))
    fpx = far.load()
    horizon_y = 54

    # Calm distant ocean sea strip from horizon_y downward
    for y in range(horizon_y, h_far):
        dy = y - horizon_y
        base = DENIM[5] if dy == 0 else (DENIM[4] if dy < 10 else (DENIM[3] if dy < 30 else DENIM[2]))
        for x in range(w):
            col = base
            # Gentle horizontal ocean wave shimmer lines
            if dy in (3, 8, 16, 26) and ((x + dy * 7) % 19) < 6:
                col = STEAM[2] if dy < 6 else DENIM[5]
            fpx[x, y] = rgba(col)

    # Two separated distant scrap islands on the horizon (leaving ~68% pure open ocean horizon!)
    draw_scrap_island(fpx, w, h_far, 68, horizon_y + 2, half_w=24, height=11, style="hull")
    draw_scrap_island(fpx, w, h_far, 228, horizon_y + 3, half_w=19, height=9, style="cog_atoll")
    save_2x(far, rel, "JunkyardFar.png", clean=False)

    # --- 2. JunkyardMid.png (320x100 1x -> 640x200 2x): Mid-Sea Band + 1 Islet + Static Floating Salvage ---
    h_mid = 100
    mid = Image.new("RGBA", (w, h_mid), (0, 0, 0, 0))
    mpx = mid.load()
    mid_sea_y = 46

    for y in range(mid_sea_y, h_mid):
        dy = y - mid_sea_y
        base = DENIM[3] if dy < 14 else DENIM[2]
        for x in range(w):
            wave = int(round(math.sin((x / w) * 8.0 * math.pi) * 0.8))
            if y == mid_sea_y + max(0, wave):
                col = DENIM[4]
            elif dy in (5, 13, 24) and ((x * 3 + dy * 5) % 23) < 7:
                col = DENIM[4] if dy < 14 else DENIM[3]
            else:
                col = base
            mpx[x, y] = rgba(col)

    # One modest mid-distance scrap island + scattered small floating barrels/scrap in open water
    draw_scrap_island(mpx, w, h_mid, 146, mid_sea_y + 5, half_w=22, height=12, style="cog_atoll")

    # Small static floating scraps sitting peacefully on the sea
    for sx, sy, kind in [(38, mid_sea_y + 10, "barrels"), (258, mid_sea_y + 13, "plate"), (302, mid_sea_y + 8, "tire_cog")]:
        if kind == "barrels":
            for dx in range(-4, 5):
                for dy in range(-3, 1):
                    mpx[(sx + dx) % w, sy + dy] = rgba(COPPER[3] if dy == -3 else (COPPER[2] if dx < 0 else IRON[1]))
        elif kind == "plate":
            for dx in range(-5, 6):
                mpx[(sx + dx) % w, sy - 1] = rgba(BRASS[3] if dx < 0 else COPPER[2])
                mpx[(sx + dx) % w, sy] = rgba(IRON[1])
        else:
            for dx in range(-3, 4):
                for dy in range(-3, 1):
                    if abs(dx) + abs(dy) <= 4:
                        mpx[(sx + dx) % w, sy + dy] = rgba(BRASS[2] if dy < -1 else IRON[2])
        # Tiny white foam waterline
        for dx in range(-6, 7):
            if dx % 2 == 0:
                mpx[(sx + dx) % w, sy + 1] = rgba(STEAM[2])

    save_2x(mid, rel, "JunkyardMid.png", clean=False)

    # --- 3. JunkyardClose.png & _Glow.png (320x80 1x -> 640x160 2x): Subtle Near Sea Swells & Channel Buoys ---
    h_close = 80
    close = Image.new("RGBA", (w, h_close), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w, h_close), (0, 0, 0, 0))
    cpx = close.load()
    gpx = glow.load()
    close_sea_y = 42

    for x in range(w):
        ang = (x / w) * 2.0 * math.pi
        wy = close_sea_y + int(round(1.5 * math.sin(ang * 4.0)))
        for y in range(wy, h_close):
            dy = y - wy
            col = DENIM[3] if dy == 0 else (DENIM[2] if dy < 12 else DENIM[1])
            if dy in (4, 11) and ((x + dy * 3) % 17) < 5:
                col = DENIM[3]
            cpx[x, y] = rgba(col)

    # Widely spaced non-invasive floating channel buoys with tiny amber beacons
    for bx, by in [(88, close_sea_y + 6), (248, close_sea_y + 8)]:
        # Floating base hull
        for dx in range(-5, 6):
            for dy in range(-2, 2):
                if abs(dx) + abs(dy) <= 6:
                    cpx[(bx + dx) % w, by + dy] = rgba(COPPER[2] if dy < 0 else IRON[1])
        # Lattice mast + warm beacon
        for my in range(by - 9, by - 1):
            cpx[(bx - 1) % w, my] = rgba(IRON[3])
            cpx[(bx + 1) % w, my] = rgba(IRON[1])
        for dy in (-10, -9):
            for dx in (-1, 0, 1):
                col = EMBER[3] if dy == -10 else EMBER[2]
                cpx[(bx + dx) % w, by + dy] = rgba(col)
                gpx[(bx + dx) % w, by + dy] = rgba(col)
        # Waterline foam
        for dx in range(-7, 8):
            if dx % 2 == 0:
                cpx[(bx + dx) % w, by + 2] = rgba(STEAM[2])

    save_2x(close, rel, "JunkyardClose.png", clean=False)
    save_2x(glow, rel, "JunkyardClose_Glow.png", clean=False)

    # --- 4. JunkyardFloatingScrap.png (48x112 1x -> 96x224 2x: 3 cols x 7 emerge/bob/submerge frames, 16x16 1x) ---
    cw, ch = 16, 16
    sheet = Image.new("RGBA", (cw * 3, ch * 7), (0, 0, 0, 0))
    spx = sheet.load()
    # Emergence heights above waterline (y = 11 in each 16x16 cell) across the 7 lifecycle frames:
    # 0: tiny ripple, 1: breaking surface, 2: half up, 3: full up, 4: bobbing, 5: half sinking, 6: vanishing ripple
    emerge_px = [0, 2, 5, 7, 6, 3, 0]
    ripple_r = [3, 5, 6, 5, 6, 5, 4]

    for col_i in range(3):
        for row_i in range(7):
            ox, oy = col_i * cw, row_i * ch
            water_line = oy + 11
            eh = emerge_px[row_i]
            rr = ripple_r[row_i]

            # Draw scrap object above `water_line` (clipped cleanly at `water_line`!)
            if eh > 0:
                top_y = water_line - eh
                for dy in range(eh):
                    y = top_y + dy
                    if col_i == 0:
                        # Variant 0: Rusted Gear Wheel
                        r_lim = 5.5
                        for dx in range(-6, 7):
                            r = math.hypot(dx, (y - (water_line - eh + 5)))
                            tooth = (int(round(math.atan2(y - (water_line - eh + 5), dx) * 4)) % 2 == 0)
                            if 2.0 <= r <= (5.8 if tooth else 4.5):
                                spx[ox + 8 + dx, y] = rgba(BRASS[3] if dx < 0 and dy < 3 else (COPPER[2] if dx < 2 else IRON[1]))
                    elif col_i == 1:
                        # Variant 1: Tilted Rusted Oil Drum
                        half = 4 if dy > 0 else 3
                        for dx in range(-half, half + 1):
                            rib = (dy == 2 or dy == 5)
                            c = IRON[0] if abs(dx) == half else (BRASS[3] if rib and dx < 0 else (COPPER[3] if dx < -1 else COPPER[1]))
                            spx[ox + 8 + dx, y] = rgba(c)
                    else:
                        # Variant 2: Bent Salvage Periscope / Twin Pipes
                        for px_off in (-2, -1, 0):
                            spx[ox + 7 + px_off, y] = rgba(COPPER[3] if px_off == -2 else IRON[2])
                        if dy <= 1:
                            for px_off in (1, 2, 3):
                                spx[ox + 7 + px_off, y] = rgba(BRASS[4] if px_off == 3 else COPPER[2])

            # Crisp white/pale-blue ocean ripple ring at `water_line`
            for dx in range(-rr, rr + 1):
                if eh == 0:
                    if abs(dx) in (rr - 1, rr):
                        spx[ox + 8 + dx, water_line] = rgba(DENIM[5])
                else:
                    if abs(dx) <= rr and (dx % 2 == 0 or abs(dx) >= rr - 1):
                        spx[ox + 8 + dx, water_line] = rgba(STEAM[2] if abs(dx) < rr else DENIM[5])
                    if abs(dx) in (rr - 2, rr) and water_line + 1 < oy + ch:
                        spx[ox + 8 + dx, water_line + 1] = rgba(DENIM[4])

    save_2x(sheet, rel, "JunkyardFloatingScrap.png", clean=False, wrap_x=False)


# ===========================================================================
# 2. COGHAVEN — Terraria-Cloud Sea + Detailed Drifting Sky-Islands
# ===========================================================================
def stamp_terraria_cloud_bank(px, w, h, base_y, lobes, deep_tint):
    """Multi-lobed Terraria-style fluffy cloud bank with sunlit ivory/white crests, soft pearlescent
    midtones, and cool periwinkle/slate undersides."""
    pts = set()
    for y in range(base_y + 4, h):
        for x in range(w):
            pts.add((x, y))
    for cx, cy, rx, ry in lobes:
        for y in range(max(0, int(cy - ry - 1)), min(h, int(cy + ry + 2))):
            for dx in range(int(-rx - 1), int(rx + 2)):
                if (dx / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    pts.add(((cx + dx) % w, y))

    for (x, y) in pts:
        top1 = (x, y - 1) not in pts
        top2 = not top1 and (x, y - 2) not in pts
        left1 = (x - 1 if x > 0 else w - 1, y) not in pts
        # Sub-lobe internal billow contour
        billow = math.sin((x / w) * 10.0 * math.pi) * 2.5 + math.cos((x / w) * 22.0 * math.pi) * 1.2
        depth = y - (base_y + billow)
        if top1:
            col = IVORY[5] if left1 or depth < 2 else STEAM[3]
        elif top2 or left1:
            col = STEAM[3]
        elif depth < 6:
            col = STEAM[2]
        elif depth < 15:
            col = STEAM[1]
        elif depth < 26:
            col = DENIM[5]
        else:
            col = deep_tint
        px[x, y] = rgba(col)


def draw_detailed_coghaven_island(px, gx, ox, oy, cw, ch, variant):
    """Draw one standalone 96x48 (1x) detailed Coghaven floating island with Terraria-style multi-puff
    clouds, riveted bronze keel, sakura trees, and pagoda/garden architecture (non-wrapping: clean edges!)."""
    cx = ox + cw // 2
    deck_y = oy + 31

    # 1. Bronze clockwork keel under the cloud cushion
    keel_hw = 15 if variant == 0 else (12 if variant in (1, 2) else 9)
    for y in range(deck_y + 5, deck_y + 13):
        span = max(3, int(keel_hw * (1.0 - (y - (deck_y + 5)) / 9.0)))
        for dx in range(-span, span + 1):
            edge = abs(dx) == span or y == deck_y + 12
            col = BRASS[0] if edge else (BRASS[3] if dx < -2 else (BRASS[2] if dx < 3 else BRASS[1]))
            px[cx + dx, y] = rgba(col)
    if variant == 2:
        # Exposed brass gear teeth under clockwork bell island
        for dx in (-6, -2, 2, 6):
            px[cx + dx, deck_y + 13] = rgba(BRASS[3])
            px[cx + dx, deck_y + 14] = rgba(BRASS[1])

    # 2. Lush Terraria-style multi-lobe cloud base (cream/white sunlit top, deep sculpted puffs, trailing wisps!)
    if variant == 0:
        lobes = [(-28, 3, 11, 6), (-17, 1, 15, 9), (-2, 2, 18, 11), (15, 1, 15, 9), (27, 3, 10, 6),
                 (-36, 4, 6, 3), (36, 4, 7, 3)]
    elif variant == 1:
        lobes = [(-22, 3, 10, 6), (-10, 1, 14, 9), (6, 2, 15, 9), (20, 3, 11, 6), (-30, 4, 6, 3)]
    elif variant == 2:
        lobes = [(-19, 3, 10, 6), (-5, 1, 14, 9), (10, 1, 13, 9), (21, 3, 9, 5), (29, 4, 5, 3)]
    else:
        lobes = [(-14, 3, 9, 5), (0, 1, 13, 8), (13, 3, 9, 5), (-21, 4, 5, 3)]

    cloud_pts = set()
    for lx, ly, rx, ry in lobes:
        for dy in range(int(-ry - 1), int(ry + 2)):
            for dx in range(int(-rx - 1), int(rx + 2)):
                if (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0:
                    x, y = cx + lx + dx, deck_y + ly + dy
                    if ox <= x < ox + cw and oy <= y < oy + ch:
                        cloud_pts.add((x, y))

    for (x, y) in cloud_pts:
        top_o = (x, y - 1) not in cloud_pts
        bot_o = (x, y + 1) not in cloud_pts
        left_o = (x - 1, y) not in cloud_pts
        right_o = (x + 1, y) not in cloud_pts
        rel = y - deck_y
        if bot_o:
            col = DENIM[4] if rel > 5 else STEAM[0]
        elif top_o:
            col = IVORY[5] if x <= cx + 6 else STEAM[3]
        elif left_o and rel <= 2:
            col = IVORY[5]
        elif right_o and rel > 3:
            col = STEAM[0]
        elif rel <= 0:
            col = STEAM[3]
        elif rel <= 3:
            col = STEAM[2] if (x + y) % 6 != 0 else STEAM[3]
        elif rel <= 5:
            col = STEAM[1]
        else:
            col = DENIM[5]
        px[x, y] = rgba(col)

    # Jade grass terrace strip on top of cloud cushion
    terrace_hw = 22 if variant == 0 else (18 if variant == 1 else (15 if variant == 2 else 11))
    for dx in range(-terrace_hw, terrace_hw + 1):
        px[cx + dx, deck_y - 1] = rgba(GHOST[3] if dx < 0 else GHOST[2])
        px[cx + dx, deck_y] = rgba(IVORY[3] if abs(dx) % 4 != 0 else BRASS[3])

    def draw_pagoda(pcx, base_y, hw_base, tiers):
        cur_y = base_y
        tw = hw_base
        for _ in range(tiers):
            wh = 4
            ww = max(2, tw - 3)
            for y in range(cur_y - wh, cur_y + 1):
                for dx in range(-ww, ww + 1):
                    c = CRIMSON[0] if abs(dx) == ww else (CRIMSON[4] if dx < 0 else CRIMSON[2])
                    px[pcx + dx, y] = rgba(c)
            # Warm sanctuary paper window
            px[pcx, cur_y - 2] = rgba(EMBER[3])
            gx[pcx, cur_y - 2] = rgba(EMBER[3])
            # Upturned jade roof eaves
            ry = cur_y - wh
            for dx in range(-tw, tw + 1):
                curl = -1 if abs(dx) >= tw - 1 else 0
                px[pcx + dx, ry - 1 + curl] = rgba(GHOST[4] if dx < 0 else GHOST[3])
                px[pcx + dx, ry + curl] = rgba(GHOST[2] if dx < 0 else GHOST[1])
            # Gilt eave tips
            px[pcx - tw, ry - 1] = rgba(BRASS[4])
            px[pcx + tw, ry - 1] = rgba(BRASS[3])
            cur_y = ry - 2
            tw = max(4, tw - 2)
        for sy in range(cur_y - 3, cur_y + 1):
            px[pcx, sy] = rgba(BRASS[5] if sy == cur_y - 3 else BRASS[4])

    def draw_sakura(tcx, base_y, scale_r=4.2):
        for y in range(base_y - 6, base_y + 1):
            px[tcx, y] = rgba(OAK[2])
            px[tcx + 1, y] = rgba(OAK[0])
        for bx, by, br in [(tcx - 3, base_y - 7, scale_r * 0.85), (tcx + 3, base_y - 7, scale_r * 0.85), (tcx, base_y - 10, scale_r)]:
            for dy in range(-5, 6):
                for dx in range(-5, 6):
                    if dx * dx + dy * dy <= br * br:
                        c = CRIMSON[5] if dx + dy < -1 else (CRIMSON[4] if dx + dy < 2 else CRIMSON[2])
                        px[bx + dx, by + dy] = rgba(c)

    if variant == 0:
        draw_pagoda(cx, deck_y - 2, 13, 3)
        draw_sakura(cx - 17, deck_y - 2, 4.0)
        draw_sakura(cx + 16, deck_y - 2, 3.8)
    elif variant == 1:
        # Curved crimson moon-bridge + twin sakura grove + lantern
        for dx in range(-7, 8):
            arch = int(round(3.2 * (1.0 - (dx / 7.5) ** 2)))
            px[cx + dx, deck_y - 2 - arch] = rgba(CRIMSON[4])
            px[cx + dx, deck_y - 1 - arch] = rgba(BRASS[3] if abs(dx) % 3 == 0 else CRIMSON[2])
        draw_sakura(cx - 13, deck_y - 2, 4.3)
        draw_sakura(cx + 12, deck_y - 2, 4.0)
        px[cx, deck_y - 7] = rgba(EMBER[3])
        gx[cx, deck_y - 7] = rgba(EMBER[3])
    elif variant == 2:
        draw_pagoda(cx - 2, deck_y - 2, 11, 2)
        draw_sakura(cx + 11, deck_y - 2, 3.6)
    else:
        draw_pagoda(cx, deck_y - 2, 9, 2)


def build_coghaven():
    rel = "Content/Coghaven/Backgrounds"
    w = 320

    # --- 1. CoghavenFar.png (320x110 1x -> 640x220 2x): Distant Terraria-style cloud horizon ---
    far = Image.new("RGBA", (w, 110), (0, 0, 0, 0))
    far_lobes = [(x, 66 + int(4 * math.sin(x * 0.06)), 18 + (x % 7), 11 + (x % 5)) for x in range(10, w, 24)]
    stamp_terraria_cloud_bank(far.load(), w, 110, 68, far_lobes, DENIM[4])
    save_2x(far, rel, "CoghavenFar.png", clean=False)

    # --- 2. CoghavenMid.png (320x96 1x -> 640x192 2x): Mid billowy cloud sea ---
    mid = Image.new("RGBA", (w, 96), (0, 0, 0, 0))
    mid_lobes = [(x, 56 + int(5 * math.cos(x * 0.05)), 22 + (x % 6), 13 + (x % 4)) for x in range(6, w, 28)]
    stamp_terraria_cloud_bank(mid.load(), w, 96, 58, mid_lobes, STEAM[0])
    save_2x(mid, rel, "CoghavenMid.png", clean=False)

    # --- 3. CoghavenClose.png & _Glow.png (320x84 1x -> 640x168 2x): Close fluffy cloud crests & sky lanterns ---
    close = Image.new("RGBA", (w, 84), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w, 84), (0, 0, 0, 0))
    cpx, gpx = close.load(), glow.load()
    close_lobes = [(x, 52 + int(4 * math.sin(x * 0.08 + 1.2)), 20 + (x % 8), 12 + (x % 5)) for x in range(12, w, 26)]
    stamp_terraria_cloud_bank(cpx, w, 84, 54, close_lobes, STEAM[1])

    for lx, ly in [(54, 26), (174, 20), (278, 28)]:
        for dy in range(-2, 3):
            for dx in range(-1, 2):
                col = EMBER[3] if abs(dy) <= 1 else CRIMSON[3]
                cpx[(lx + dx) % w, ly + dy] = rgba(col)
                if abs(dy) <= 1:
                    gpx[(lx + dx) % w, ly + dy] = rgba(EMBER[3])

    save_2x(close, rel, "CoghavenClose.png", clean=False)
    save_2x(glow, rel, "CoghavenClose_Glow.png", clean=False)

    # --- 4. CoghavenIslands.png & _Glow.png (96x192 1x -> 192x384 2x: 4 detailed floating islands, 96x48 1x each) ---
    iw, ih = 96, 48
    islands = Image.new("RGBA", (iw, ih * 4), (0, 0, 0, 0))
    iglow = Image.new("RGBA", (iw, ih * 4), (0, 0, 0, 0))
    ipx, igx = islands.load(), iglow.load()
    for v in range(4):
        draw_detailed_coghaven_island(ipx, igx, 0, v * ih, iw, ih, v)

    save_2x(islands, rel, "CoghavenIslands.png", clean=False, wrap_x=False)
    save_2x(iglow, rel, "CoghavenIslands_Glow.png", clean=False, wrap_x=False)


# ===========================================================================
# 3. WESTWORLD / OLD BRASS TOWN — Dark Mine & Railway + Passing Minecart
# ===========================================================================
def build_westworld():
    rel = "Content/OldBrassTown/Backgrounds"

    # --- Underground Background Slots (dark cavern-compatible values so foreground tiles pop!) ---
    ug0_p = Image.new("RGBA", (64, 8), (0, 0, 0, 255))
    p = ug0_p.load()
    for y in range(8):
        for x in range(64):
            wave = int(1.5 * math.sin(x / 64.0 * 4 * math.pi))
            p[x, y] = rgba(IRON[0] if y < 2 + wave else (OAK[0] if y < 5 + wave else LEATHER[0]))
    save_2x(make_ug_wrap(ug0_p), rel, "WestworldUG0.png")

    ug1_p = Image.new("RGBA", (64, 48), (0, 0, 0, 255))
    p = ug1_p.load()
    for y in range(48):
        for x in range(64):
            shift = int(2 * math.sin((x / 64.0) * 2.0 * math.pi + y * 0.1))
            b2 = ((y + shift) // 8) % 3
            col = (IRON[0], OAK[0], LEATHER[0])[b2]
            if x % 32 in (0, 1, 2):
                col = IRON[0] if x % 32 == 2 else OAK[1]
            p[x, y] = rgba(col)
    save_2x(make_ug_wrap(ug1_p), rel, "WestworldUG1.png")

    ug2_p = Image.new("RGBA", (64, 8), (0, 0, 0, 255))
    p = ug2_p.load()
    for y in range(8):
        for x in range(64):
            col = IRON[0] if y in (0, 7) else (OAK[1] if y < 4 else OAK[0])
            p[x, y] = rgba(col)
    save_2x(make_ug_wrap(ug2_p), rel, "WestworldUG2.png")

    ug3_p = Image.new("RGBA", (64, 48), (0, 0, 0, 255))
    p = ug3_p.load()
    for y in range(48):
        for x in range(64):
            v = int(2 * math.sin((x / 64.0) * 4.0 * math.pi + y * 0.12))
            row = (y + v) % 12
            col = IRON[0] if row < 4 else (OAK[0] if row < 9 else LEATHER[0])
            if x % 32 in (14, 15, 16):
                col = IRON[0] if x % 32 == 16 else OAK[1]
            if y % 24 == 0:
                col = OAK[1]
            p[x, y] = rgba(col)
    save_2x(make_ug_wrap(ug3_p), rel, "WestworldUG3.png")

    # --- Mine & Railway Parallax Vista (256x144 1x -> 512x288 2x, seamless X) ---
    vw, vh = 256, 144

    # 1. WestworldVistaFar.png: Deep dark mine rock wall, recessed adit tunnels & subtle brass veins
    vfar = Image.new("RGBA", (vw, vh), (0, 0, 0, 255))
    fpx = vfar.load()
    for y in range(vh):
        for x in range(vw):
            v = int(2.5 * math.sin((x / vw) * 6.0 * math.pi + y * 0.14))
            strata = (y + v) % 16
            col = IRON[0] if strata < 6 else (OAK[0] if strata < 12 else LEATHER[0])
            if ((x * 11 + y * 17) % 67 == 0):
                col = BRASS[1]  # subtle deep tarnished ore glint
            fpx[x, y] = rgba(col)

    # Dark arched mine-tunnel entrances recessed into the far rock wall
    for ax in (40, 168):
        aw, ah = 26, 36
        atop = 46
        for y in range(atop, atop + ah):
            dy = y - atop
            span = aw // 2 if dy > 10 else int(math.sqrt(max(0, 100 - (10 - dy) ** 2)) * (aw / 20.0))
            for dx in range(-span - 2, span + 3):
                if abs(dx) >= span:
                    fpx[(ax + dx) % vw, y] = rgba(OAK[1] if dx < 0 else OAK[0])
                else:
                    fpx[(ax + dx) % vw, y] = rgba(IRON[0])

    save_2x(vfar, rel, "WestworldVistaFar.png")

    # 2. WestworldVistaMid.png: Timber mine-gallery beams, ore chute & continuous horizontal Mine Railway!
    # Rail top sits at y = 82 (1x) -> y = 164 (2x) inside the 288-px tall 2x vista!
    vmid = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    mpx = vmid.load()
    rail_y = 82

    # Horizontal overhead mine collar beam at y = 20
    for x in range(vw):
        mpx[x, 20] = rgba(IRON[0])
        mpx[x, 21] = rgba(OAK[2])
        mpx[x, 22] = rgba(OAK[1])
        mpx[x, 23] = rgba(OAK[0])

    # Vertical timber mine shaft bents every 64 px + diagonal knee braces
    for px_c in (16, 80, 144, 208):
        for y in range(24, vh):
            for dx, c in ((-2, IRON[0]), (-1, OAK[2]), (0, OAK[1]), (1, OAK[0]), (2, IRON[0])):
                mpx[(px_c + dx) % vw, y] = rgba(c)
        # Knee braces under top collar
        for k in range(1, 9):
            mpx[(px_c - 2 - k) % vw, 23 + k] = rgba(OAK[1])
            mpx[(px_c + 2 + k) % vw, 23 + k] = rgba(OAK[1])
        # Iron gusset bracket
        for dy in (24, 25):
            for dx in (-2, -1, 0, 1, 2):
                mpx[(px_c + dx) % vw, dy] = rgba(IRON[2] if dx < 0 else IRON[1])

    # Wooden ore-hopper chute & hoist wheel at x = 112 above the rail
    hx = 112
    for y in range(24, rail_y - 16):
        half = 9 - (y - 24) // 8
        for dx in range(-half, half + 1):
            c = IRON[0] if abs(dx) == half else (OAK[2] if dx < 0 and y % 4 != 0 else OAK[1])
            mpx[(hx + dx) % vw, y] = rgba(c)
    # Continuous elevated Mine Railway Track + wooden ties + trestle stringers!
    for x in range(vw):
        # Steel rail head (y = 82..83)
        mpx[x, rail_y] = rgba(IRON[5] if x % 8 != 0 else IRON[6])
        mpx[x, rail_y + 1] = rgba(IRON[2])
        # Wooden crossties every 4 px
        if x % 4 in (0, 1):
            mpx[x, rail_y + 2] = rgba(OAK[3])
            mpx[x, rail_y + 3] = rgba(OAK[1])
        # Heavy horizontal timber trestle stringer beam
        mpx[x, rail_y + 4] = rgba(OAK[2])
        mpx[x, rail_y + 5] = rgba(OAK[1])
        mpx[x, rail_y + 6] = rgba(IRON[0])

        # Trestle bents & X-bracing below the railway
        if x % 16 in (0, 1):
            for y in range(rail_y + 7, vh):
                mpx[x, y] = rgba(OAK[1] if x % 16 == 0 else OAK[0])
        diag = x % 16
        for by in (rail_y + 9 + diag * 2, rail_y + 9 + (15 - diag) * 2):
            if 0 <= by < vh:
                mpx[x, by] = rgba(OAK[0])

    save_2x(vmid, rel, "WestworldVistaMid.png", clean=False)

    # 3. WestworldVistaClose.png & _Glow.png: Sparse foreground mine posts & warm hanging lanterns
    vclose = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    vglow = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    cpx, gpx = vclose.load(), vglow.load()

    # Sparse rock ceiling teeth & draped mine lantern cable
    for x in range(vw):
        ang = (x / vw) * 2.0 * math.pi
        sag = int(6 + 5 * math.sin(ang * 2.0) ** 2)
        cpx[x, sag] = rgba(IRON[1])

    # Hanging mine lanterns at intervals along the cable
    for lx in (48, 128, 208):
        ang = (lx / vw) * 2.0 * math.pi
        ly = int(6 + 5 * math.sin(ang * 2.0) ** 2)
        for cy in range(ly, ly + 6):
            cpx[lx % vw, cy] = rgba(IRON[2])
        # Lantern cap, glass & base
        for dx in (-2, -1, 0, 1, 2):
            cpx[(lx + dx) % vw, ly + 6] = rgba(BRASS[2])
            cpx[(lx + dx) % vw, ly + 10] = rgba(BRASS[1])
        for dy in (7, 8, 9):
            for dx in (-1, 0, 1):
                col = EMBER[3] if dy == 8 and dx == 0 else EMBER[2]
                cpx[(lx + dx) % vw, ly + dy] = rgba(col)
                gpx[(lx + dx) % vw, ly + dy] = rgba(col)

    save_2x(vclose, rel, "WestworldVistaClose.png", clean=False)
    save_2x(vglow, rel, "WestworldVista_Glow.png", clean=False)

    # 4. WestworldMinecart.png & _Glow.png (24x64 1x -> 48x128 2x: 4 frames of 24x16 1x, facing RIGHT)
    mw, mh = 24, 16
    cart = Image.new("RGBA", (mw, mh * 4), (0, 0, 0, 0))
    cglow = Image.new("RGBA", (mw, mh * 4), (0, 0, 0, 0))
    kpx, kgx = cart.load(), cglow.load()

    spoke_offsets = [((0, -2), (0, 2), (-2, 0), (2, 0)),
                     ((1, -2), (-1, 2), (-2, -1), (2, 1)),
                     ((2, -1), (-2, 1), (-1, -2), (1, 2)),
                     ((1, 1), (-1, -1), (-1, 1), (1, -1))]

    for f in range(4):
        oy = f * mh
        bob = 0 if f % 2 == 0 else 0  # steady on rail; wheels spin!

        # Gleaming tarnished-brass ore mound peeking out of top of cart (y = 2..5)
        ore_heights = {
            -6: 4, -5: 3, -4: 3, -3: 2, -2: 2, -1: 2, 0: 3, 1: 2, 2: 2, 3: 3, 4: 3, 5: 4, 6: 4
        }
        for dx, top in ore_heights.items():
            for y in range(oy + top, oy + 5):
                col = BRASS[4] if (y == oy + top and dx <= 1) else (BRASS[3] if y == oy + top or dx < 0 else BRASS[2])
                kpx[11 + dx, y] = rgba(col)

        # Riveted trapezoidal iron & brass minecart tub (y = 5..11)
        for dy in range(5, 12):
            half = 8 if dy < 8 else 7
            for dx in range(-half, half + 1):
                x, y = 11 + dx, oy + dy + bob
                if dy == 5:
                    col = BRASS[3] if dx < 0 else BRASS[2]  # brass top rim
                elif abs(dx) == half or dy == 11:
                    col = IRON[0]
                elif dx == 0:
                    col = BRASS[2] if dy % 2 == 0 else BRASS[1]  # central vertical rivet strap
                else:
                    col = IRON[3] if dx < -2 and dy < 9 else (IRON[2] if dx < 3 else IRON[1])
                kpx[x, y] = rgba(col)

        # Front miner's brass headlamp on right nose (x = 19..21, y = 6..8)
        kpx[19, oy + 6] = rgba(BRASS[2])
        kpx[19, oy + 8] = rgba(BRASS[1])
        for dy in (6, 7, 8):
            col = EMBER[3] if dy == 7 else EMBER[2]
            kpx[20, oy + dy] = rgba(col)
            kgx[20, oy + dy] = rgba(col)
        kgx[21, oy + 7] = rgba(EMBER[3])

        # Two flanged iron wheels sitting on bottom (y = 11..15 -> bottom pixel y = 15 rests flush on rail!)
        for wx in (7, 15):
            wy = oy + 13
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    if dx * dx + dy * dy <= 5:
                        kpx[wx + dx, wy + dy] = rgba(IRON[4] if (dx + dy < 0) else IRON[1])
            kpx[wx, wy] = rgba(BRASS[3])
            for sdx, sdy in spoke_offsets[f]:
                if abs(sdx) <= 2 and abs(sdy) <= 2:
                    kpx[wx + sdx, wy + sdy] = rgba(IRON[6] if sdy <= 0 else IRON[2])

        # Tiny rail friction spark behind rear wheel on alternate frames
        if f in (1, 3):
            sx = 4 if f == 1 else 3
            kpx[sx, oy + 15] = rgba(EMBER[3])
            kgx[sx, oy + 15] = rgba(EMBER[3])

    save_2x(cart, rel, "WestworldMinecart.png", clean=False, wrap_x=False)
    save_2x(cglow, rel, "WestworldMinecart_Glow.png", clean=False, wrap_x=False)


# ===========================================================================
# 4. FUNDAMENTAL RUINS (Underground + Sunken Ancient Temple Vista)
# ===========================================================================
def build_ruins():
    rel = "Content/Secrets/Backgrounds"

    ug0_p = Image.new("RGBA", (64, 8), (0, 0, 0, 255))
    p = ug0_p.load()
    for y in range(8):
        for x in range(64):
            p[x, y] = rgba(IRON[0] if y in (0, 7) else (VERDIGRIS[1] if y < 3 else VERDIGRIS[0]))
    save_2x(make_ug_wrap(ug0_p), rel, "RuinsUG0.png")

    ug1_p = Image.new("RGBA", (64, 48), (0, 0, 0, 255))
    p = ug1_p.load()
    for y in range(48):
        row = y // 8
        for x in range(64):
            off = 8 if (row % 2 == 1) else 0
            if (y % 8 == 0) or ((x + off) % 16 == 0):
                col = IRON[0]
            else:
                col = VERDIGRIS[0] if (row + (x + off) // 16) % 3 == 0 else DENIM[0]
            p[x, y] = rgba(col)
    save_2x(make_ug_wrap(ug1_p), rel, "RuinsUG1.png")

    ug2_p = Image.new("RGBA", (64, 8), (0, 0, 0, 255))
    p = ug2_p.load()
    for y in range(8):
        for x in range(64):
            col = IRON[0] if y in (0, 7) else (AETHER[2] if y == 3 and x % 8 in (2, 3, 4, 5) else (DENIM[1] if y < 4 else DENIM[0]))
            p[x, y] = rgba(col)
    save_2x(make_ug_wrap(ug2_p), rel, "RuinsUG2.png")

    ug3_p = Image.new("RGBA", (64, 48), (0, 0, 0, 255))
    p = ug3_p.load()
    for y in range(48):
        row = y // 8
        for x in range(64):
            off = 8 if (row % 2 == 1) else 0
            if (y % 8 == 0) or ((x + off) % 16 == 0):
                col = IRON[0]
            elif x % 32 in (6, 7, 8, 9):
                col = VERDIGRIS[1] if x % 32 == 7 else VERDIGRIS[0]
            else:
                col = DENIM[1] if (y % 8 == 1) else DENIM[0]
            if row in (2, 5) and (x % 32) in (20, 21) and (y % 8) in (3, 4):
                col = AETHER[2]
            p[x, y] = rgba(col)
    save_2x(make_ug_wrap(ug3_p), rel, "RuinsUG3.png")

    vw, vh = 256, 144
    vfar = Image.new("RGBA", (vw, vh), (0, 0, 0, 255))
    fpx = vfar.load()
    for y in range(vh):
        u = y / (vh - 1)
        base = IRON[0] if u < 0.35 else (DENIM[0] if u < 0.75 else GHOST[0])
        for x in range(vw):
            fpx[x, y] = rgba(base)
    for mx, mw_m, mtop in [(20, 18, 24), (84, 22, 18), (150, 16, 28), (210, 24, 20)]:
        for y in range(mtop, vh):
            for dx in range(mw_m):
                fpx[(mx + dx) % vw, y] = rgba(DENIM[1] if dx < 3 else IRON[0])
    save_2x(vfar, rel, "RuinsVistaFar.png")

    vmid = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    mpx = vmid.load()
    for x in range(vw):
        lx = x % 64
        dx = abs(lx - 32)
        arch_ceil = int(34 + (dx * dx) * 0.032)
        for y in range(0, min(vh, arch_ceil)):
            mpx[x, y] = rgba(VERDIGRIS[1] if y == arch_ceil - 1 else DENIM[0])
        if dx >= 26:
            flute = dx % 2 == 0
            for y in range(arch_ceil, vh):
                mpx[x, y] = rgba(VERDIGRIS[0] if flute else DENIM[0])
    save_2x(vmid, rel, "RuinsVistaMid.png")

    vclose = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    vglow = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    cpx, gpx = vclose.load(), vglow.load()
    for kx in range(8, vw, 19):
        klen = 18 + (kx * 7) % 22
        for y in range(klen):
            sway = int(math.sin(y * 0.35 + kx) * 1.2)
            cpx[(kx + sway) % vw, y] = rgba(GHOST[2] if y % 5 == 0 else VERDIGRIS[0])
    floor_y = 122
    for x in range(vw):
        for y in range(floor_y, vh):
            cpx[x, y] = rgba(VERDIGRIS[1] if y == floor_y else IRON[0])
    for ox_c, oh in [(48, 36), (112, 28), (176, 40), (240, 30)]:
        top_y = floor_y - oh
        for y in range(top_y, floor_y):
            half = 4 if y > top_y + 4 else max(1, (y - top_y) + 1)
            for dx in range(-half, half + 1):
                cpx[(ox_c + dx) % vw, y] = rgba(IRON[0] if abs(dx) == half else (VERDIGRIS[1] if dx < 0 else VERDIGRIS[0]))
        use_aether = (ox_c // 64) % 2 == 0
        r_hi = AETHER[3] if use_aether else GHOST[4]
        r_lo = AETHER[2] if use_aether else GHOST[3]
        for ry in range(top_y + 6, floor_y - 4):
            if (ry - top_y) % 4 != 0:
                col = r_hi if (ry - top_y) % 4 == 1 else r_lo
                cpx[ox_c % vw, ry] = rgba(col)
                gpx[ox_c % vw, ry] = rgba(col)
    save_2x(vclose, rel, "RuinsVistaClose.png")
    save_2x(vglow, rel, "RuinsVista_Glow.png", clean=False)


def main():
    build_junkyard()
    build_coghaven()
    build_westworld()
    build_ruins()


if __name__ == "__main__":
    main()
