"""Generator for Cogpunk's custom stylized ModMenu pixel-art assets (0.6.1 update, D4).
Run from the repo root:

    python -P art/ui/make_menu_art.py

Converts the official Cogpunk logo (docs/media/promo/Cogpunk-logo.png) onto the strict 2x pixel-art
grid using art/palettes/cogpunk.gpl colours (with an additive _Glow mask for its left boiler firebox),
removes the old invasive front furnace/gear clutter, and builds an atmospheric multi-depth steampunk
twilight sky, drifting clouds, distant airship aqueduct horizon, and detailed clocktower/observatory
city skyline.
"""
import math
import os
from PIL import Image

ROOT = os.getcwd()
OUT_DIR = os.path.join(ROOT, "Content", "Menu")
PROMO_LOGO = os.path.join(ROOT, "docs", "media", "promo", "Cogpunk-logo.png")
PALETTE_PATH = os.path.join(ROOT, "art", "palettes", "cogpunk.gpl")

# Exact RGB tuples from art/palettes/cogpunk.gpl
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
GILT = [(43, 26, 14), (90, 58, 23), (114, 74, 27), (138, 93, 34), (162, 116, 42),
        (184, 138, 51), (205, 163, 63), (223, 185, 78), (246, 231, 161), (255, 250, 222)]
COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]
IRON = [(21, 22, 28), (46, 50, 59), (61, 66, 78), (79, 85, 98),
        (102, 109, 123), (127, 135, 148), (155, 163, 175), (183, 191, 202)]
DENIM = [(18, 21, 38), (31, 38, 68), (46, 58, 100), (66, 86, 136), (96, 122, 172), (144, 168, 208)]
LEATHER = [(47, 27, 20), (91, 54, 38), (138, 90, 60)]
OAK = [(40, 21, 14), (76, 40, 22), (110, 60, 30), (146, 86, 42)]
EMBER = [(77, 20, 10), (163, 48, 26), (236, 113, 40), (255, 199, 90)]
STEAM = [(138, 144, 150), (195, 200, 205), (238, 241, 243), (255, 255, 255)]
AETHER = [(34, 26, 69), (70, 58, 147), (124, 107, 224), (198, 189, 255)]
CRIMSON = [(44, 12, 18), (84, 20, 28), (126, 30, 36), (168, 44, 42), (206, 74, 56)]


def rgba(rgb):
    return (rgb[0], rgb[1], rgb[2], 255)


def rgb_to_lab(c):
    def lin(u):
        u /= 255.0
        return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4

    r, g, b = lin(c[0]), lin(c[1]), lin(c[2])
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = (0.2126729 * r + 0.7151522 * g + 0.0721750 * b)
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883

    def f(t):
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t + 16.0 / 116.0)

    fx, fy, fz = f(x), f(y), f(z)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def despeckle_image(im, wrap_x=False):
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


def save_2x(im, filename, clean_orphans=True, wrap_x=False):
    if clean_orphans:
        despeckle_image(im, wrap_x=wrap_x)
    os.makedirs(OUT_DIR, exist_ok=True)
    out = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    path = os.path.join(OUT_DIR, filename)
    out.save(path)
    print(f"wrote Content/Menu/{filename} ({out.width}x{out.height})")


# ---------------------------------------------------------------------------
# 1. Official Cogpunk Logo (docs/media/promo/Cogpunk-logo.png -> 252x98 1x -> 504x196 2x)
# ---------------------------------------------------------------------------
def make_official_logo():
    # Curated 32-color subset from cogpunk.gpl faithfully covering all materials in Cogpunk-logo.png:
    # dark iron/bronze outlines, slate/denim steel letters, copper pipes, gilt gears/rivets, white/grey steam & gauge, fiery firebox
    logo_pal = list(dict.fromkeys([
        IRON[0], COPPER[0], BRASS[0],
        IRON[1], IRON[2], IRON[3], IRON[4], IRON[5], IRON[6], IRON[7],
        DENIM[1], DENIM[2], DENIM[3], DENIM[4],
        COPPER[1], COPPER[2], COPPER[3], COPPER[4],
        GILT[1], GILT[2], GILT[3], GILT[4], GILT[5], GILT[6], GILT[7], GILT[8],
        STEAM[0], STEAM[1], STEAM[2], STEAM[3],
        EMBER[1], EMBER[3],
    ]))
    assert len(logo_pal) <= 32
    pal_labs = [rgb_to_lab(c) for c in logo_pal]

    src = Image.open(PROMO_LOGO).convert("RGBA")
    # Un-premultiply / clean semi-transparent fringe before Lanczos resize so dark outlines stay crisp
    sw, sh = src.size
    w1, h1 = 252, 98
    small = src.resize((w1, h1), Image.LANCZOS)
    spx = small.load()

    im = Image.new("RGBA", (w1, h1), (0, 0, 0, 0))
    gl = Image.new("RGBA", (w1, h1), (0, 0, 0, 0))
    px = im.load()
    gx = gl.load()

    cache = {}
    for y in range(h1):
        for x in range(w1):
            r, g, b, a = spx[x, y]
            if a < 118:
                continue
            key = (r >> 1, g >> 1, b >> 1)
            best = cache.get(key)
            if best is None:
                L, A, B = rgb_to_lab((r, g, b))
                best_d = 1e18
                for c, (cL, cA, cB) in zip(logo_pal, pal_labs):
                    d = (L - cL) ** 2 * 1.15 + (A - cA) ** 2 + (B - cB) ** 2
                    if d < best_d:
                        best_d = d
                        best = c
                cache[key] = best
            px[x, y] = rgba(best)

            # Left boiler furnace grate glow (x in [4..20], y in [58..78])
            if 4 <= x <= 20 and 58 <= y <= 78 and best in (EMBER[1], EMBER[3], GILT[7], GILT[8], COPPER[3], COPPER[4]):
                gx[x, y] = rgba(EMBER[3] if best in (EMBER[3], GILT[8]) else EMBER[2])

    # Remove any completely isolated 1-px transparent-surrounded dust specks
    for y in range(h1):
        for x in range(w1):
            if px[x, y][3] == 0:
                continue
            if all(not (0 <= x + dx < w1 and 0 <= y + dy < h1 and px[x + dx, y + dy][3] > 0)
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))):
                px[x, y] = (0, 0, 0, 0)

    save_2x(im, "CogpunkLogo.png", clean_orphans=False)
    save_2x(gl, "CogpunkLogo_Glow.png", clean_orphans=False)


# ---------------------------------------------------------------------------
# 2. MenuSky.png (320x270 1x -> 640x540 2x, smooth atmospheric dusk sky, NO grid!)
# ---------------------------------------------------------------------------
def make_sky():
    w, h = 320, 270
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    px = im.load()

    # Smooth horizontal twilight bands with gentle organic wave transitions (zero checkerboard!)
    stops = [
        (0.00, IRON[0]),
        (0.18, DENIM[0]),
        (0.38, DENIM[1]),
        (0.56, AETHER[0]),
        (0.71, LEATHER[0]),
        (0.83, COPPER[0]),
        (0.92, COPPER[1]),
        (1.00, BRASS[1]),
    ]

    for y in range(h):
        for x in range(w):
            ang = (x / w) * 2.0 * math.pi
            # Subtle seamless wave so atmospheric bands breathe naturally like painted pixel skies
            wave = (math.sin(ang * 2.0 + y * 0.03) * 1.8 + math.cos(ang * 5.0 - y * 0.02) * 1.0) / h
            u = max(0.0, min(1.0, (y / (h - 1)) + wave))
            idx = 0
            while idx + 2 < len(stops) and u > stops[idx + 1][0]:
                idx += 1
            u0, c0 = stops[idx]
            u1, c1 = stops[idx + 1]
            t = (u - u0) / max(1e-5, u1 - u0)
            # Crisp 2-band horizon ribbon transition near boundary instead of noisy dither
            ribbon = 0.5 + 0.12 * math.sin(ang * 9.0 + idx * 1.7)
            col = c1 if t > ribbon else c0
            px[x, y] = rgba(col)

    # Delicate twinkling stars in the upper twilight vault
    for k in range(44):
        sx = (k * 53 + 17) % (w - 4)
        sy = (k * 29 + 7) % 108
        if k % 9 == 0:
            # Tiny 3x3 cross star
            c_core = STEAM[2] if k % 2 == 0 else BRASS[5]
            c_arm = DENIM[4] if k % 2 == 0 else BRASS[3]
            px[sx, sy] = rgba(c_core)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px[sx + dx, sy + dy] = rgba(c_arm)
        else:
            sc = DENIM[4] if k % 3 == 0 else (AETHER[2] if k % 4 == 0 else IRON[5])
            px[sx, sy] = rgba(sc)
            if k % 2 == 0:
                px[sx + 1, sy] = rgba(sc)

    save_2x(im, "MenuSky.png", clean_orphans=False)


# ---------------------------------------------------------------------------
# 3. MenuClouds.png (320x96 1x -> 640x192 2x, seamless X, Terraria-style dusk clouds)
# ---------------------------------------------------------------------------
def stamp_dusk_cloud(px, w, h, cx, cy, lobes):
    pts = set()
    for lx, ly, rx, ry in lobes:
        for y in range(max(0, int(cy + ly - ry - 1)), min(h, int(cy + ly + ry + 2))):
            for dx in range(int(-rx - 1), int(rx + 2)):
                nx = (cx + int(lx) + dx) % w
                dy = y - (cy + ly)
                if (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0:
                    pts.add((nx, y))
    if not pts:
        return
    min_y = min(y for _, y in pts)
    max_y = max(y for _, y in pts)
    span_y = max(1, max_y - min_y)
    for (x, y) in pts:
        top_open = ((x, y - 1) not in pts)
        bot_open = ((x, y + 1) not in pts)
        v = (y - min_y) / span_y
        # Lit from BELOW by the warm amber steampunk city glow!
        if bot_open:
            col = COPPER[3] if v > 0.7 else COPPER[2]
        elif top_open:
            col = DENIM[1]
        elif v > 0.78:
            col = BRASS[3] if (x + y) % 5 != 0 else COPPER[3]
        elif v > 0.52:
            col = LEATHER[1]
        elif v > 0.25:
            col = DENIM[2]
        else:
            col = DENIM[1]
        px[x, y] = rgba(col)


def make_clouds():
    w, h = 320, 96
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()

    stamp_dusk_cloud(px, w, h, 52, 42, [
        (-22, 4, 16, 7), (-8, -2, 20, 11), (14, 0, 18, 9), (30, 5, 13, 6), (2, 5, 28, 7)
    ])
    stamp_dusk_cloud(px, w, h, 168, 28, [
        (-16, 3, 13, 6), (0, -2, 17, 9), (16, 2, 14, 7), (0, 4, 22, 5)
    ])
    stamp_dusk_cloud(px, w, h, 266, 54, [
        (-26, 4, 15, 6), (-10, -1, 19, 10), (10, -3, 21, 11), (28, 3, 15, 7), (2, 5, 32, 6)
    ])
    save_2x(im, "MenuClouds.png", clean_orphans=True, wrap_x=True)


# ---------------------------------------------------------------------------
# 4. MenuFarHorizon.png (320x110 1x -> 640x220 2x, distant ridge, aqueduct & airships)
# ---------------------------------------------------------------------------
def draw_dirigible(px, w, h, cx, cy, rx, ry):
    # Envelope
    for dy in range(-ry, ry + 1):
        for dx in range(-rx, rx + 1):
            if (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0:
                x, y = (cx + dx) % w, cy + dy
                if 0 <= y < h:
                    rib = (dx % 5 == 0)
                    col = LEATHER[1] if dy > ry * 0.4 else (IRON[2] if dy < -ry * 0.3 and not rib else IRON[1])
                    px[x, y] = rgba(col)
    # Tail fins
    for dy in (-ry, ry - 1, ry):
        for dx in range(rx - 3, rx + 3):
            if 0 <= cy + dy < h:
                px[(cx + dx) % w, cy + dy] = rgba(COPPER[1])
    # Rigging & tiny lit gondola underneath
    for dx in range(-rx // 3, rx // 3 + 1):
        if dx % 3 == 0 and 0 <= cy + ry + 1 < h:
            px[(cx + dx) % w, cy + ry + 1] = rgba(IRON[1])
        for gy in (cy + ry + 2, cy + ry + 3):
            if 0 <= gy < h:
                col = BRASS[4] if gy == cy + ry + 2 and abs(dx) <= 2 else IRON[0]
                px[(cx + dx) % w, gy] = rgba(col)


def make_far_horizon():
    w, h = 320, 110
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()

    # Distant misty mountain range
    for x in range(w):
        ang = (x / w) * 2.0 * math.pi
        m_top = int(62 + 9 * math.sin(ang * 2.0) + 5 * math.cos(ang * 5.0) + 2 * math.sin(ang * 9.0))
        for y in range(m_top, h):
            col = LEATHER[0] if y == m_top else (DENIM[1] if y < m_top + 8 else DENIM[0])
            px[x, y] = rgba(col)

    # Distant multi-arch grand aqueduct spanning the valley
    aq_y = 56
    for x in range(w):
        px[x, aq_y] = rgba(COPPER[1])
        px[x, aq_y + 1] = rgba(IRON[1])
        lx = x % 16
        dx = lx - 8.0
        arch_h = int(math.sqrt(max(0.0, 30.0 - dx * dx)))
        for y in range(aq_y + 2, h):
            if abs(dx) >= 5.2 or y < aq_y + 3:
                px[x, y] = rgba(IRON[1] if dx < -3.5 else DENIM[0])
            elif y < aq_y + 3 + arch_h:
                pass

    # Two distant cruising steampunk airships
    draw_dirigible(px, w, h, 78, 24, 15, 5)
    draw_dirigible(px, w, h, 238, 34, 11, 4)

    save_2x(im, "MenuFarHorizon.png", clean_orphans=True, wrap_x=True)


# ---------------------------------------------------------------------------
# 5. MenuFarCity.png & MenuFarCity_Glow.png (320x104 1x -> 640x208 2x, rich distant skyline)
# ---------------------------------------------------------------------------
def make_far_city():
    w, h = 320, 104
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    gx = gl.load()

    def put(p, x, y, col):
        if 0 <= y < h:
            p[x % w, y] = rgba(col)

    # Lower tiered city base silhouette
    for x in range(w):
        base_y = 74 + ((x // 12) % 3) * 2
        for y in range(base_y, h):
            put(px, x, y, IRON[0])

    # Rich steampunk architectural skyline (anchored low so upper screen stays open!)
    buildings = [
        (6, 40, 18, "clocktower"),
        (26, 56, 20, "gable_hall"),
        (48, 48, 12, "twin_stacks"),
        (62, 44, 24, "observatory"),
        (88, 58, 18, "factory"),
        (108, 36, 16, "gear_spire"),
        (126, 54, 24, "bridge_span"),
        (152, 46, 20, "pagoda_tower"),
        (174, 56, 22, "gable_hall"),
        (198, 38, 18, "clocktower"),
        (218, 52, 24, "factory"),
        (244, 44, 14, "twin_stacks"),
        (260, 42, 26, "observatory"),
        (288, 54, 30, "bridge_span"),
    ]

    for bx, top_y, bw, kind in buildings:
        if kind == "bridge_span":
            # Suspension truss bridge connecting towers
            deck_y = top_y + 10
            for dx in range(bw):
                x = bx + dx
                put(px, x, deck_y, COPPER[2])
                put(px, x, deck_y + 1, IRON[1])
                put(px, x, deck_y + 2, IRON[0])
                # Suspension parabola cable
                u = (dx - bw / 2.0) / max(1.0, bw / 2.0)
                cy = int(top_y + 8 * (1.0 - u * u))
                put(px, x, cy, IRON[2])
                if dx % 4 == 0:
                    for vy in range(cy, deck_y):
                        put(px, x, vy, IRON[1])
                    # Tiny bridge streetlamp
                    put(px, x, deck_y - 1, EMBER[3])
                    put(gx, x, deck_y - 1, EMBER[3])
            continue

        # Building body with warm left rim highlight catching dusk sky
        for dx in range(bw):
            x = bx + dx
            col = COPPER[1] if dx == 0 else (IRON[2] if dx == 1 else (IRON[1] if dx < bw - 3 else IRON[0]))
            for y in range(top_y, h):
                put(px, x, y, col)
            put(px, x, top_y, COPPER[2] if dx < bw // 2 else IRON[2])

        cx = bx + bw // 2
        if kind == "clocktower":
            # Steep copper spire + finial + glowing clock face
            for sy in range(top_y - 18, top_y):
                half = max(0, (sy - (top_y - 18)) * (bw // 2 + 1) // 18)
                for dx in range(-half, half + 1):
                    c = COPPER[3] if dx == -half else (COPPER[2] if dx < 0 else COPPER[1])
                    put(px, cx + dx, sy, c)
            for fy in range(top_y - 22, top_y - 18):
                put(px, cx, fy, BRASS[4])
            # Illuminated clock dial
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    r2 = dx * dx + dy * dy
                    if r2 <= 16:
                        if r2 >= 11:
                            put(px, cx + dx, top_y + 8 + dy, BRASS[3])
                        else:
                            c = GILT[8] if dx + dy <= 0 else GILT[7]
                            put(px, cx + dx, top_y + 8 + dy, c)
                            put(gx, cx + dx, top_y + 8 + dy, c)
            # Clock hands
            for hx, hy in ((0, 0), (0, -1), (0, -2), (1, 0), (2, 0)):
                put(px, cx + hx, top_y + 8 + hy, IRON[0])
                put(gx, cx + hx, top_y + 8 + hy, BRASS[1])

        elif kind == "observatory":
            r = bw // 2
            for dy in range(-r, 1):
                span = int(math.sqrt(max(0, r * r - dy * dy)))
                for dx in range(-span, span + 1):
                    rib = (dx == 0 or abs(dx) == span // 2)
                    c = BRASS[3] if rib and dx <= 0 else (COPPER[3] if dx < -span // 2 else (COPPER[2] if dx < 2 else COPPER[1]))
                    put(px, cx + dx, top_y + dy, c)
            # Telescope barrel jutting from dome
            for k in range(7):
                put(px, cx + 3 + k, top_y - r // 2 - k // 2, BRASS[3])
                put(px, cx + 3 + k, top_y - r // 2 - k // 2 + 1, IRON[1])

        elif kind == "gear_spire":
            # Industrial lattice spire crowned with a decorative cog wheel
            for dy in range(-12, 0):
                half = max(2, (bw // 2) + dy // 3)
                for dx in range(-half, half + 1):
                    if abs(dx) == half or dy % 3 == 0:
                        put(px, cx + dx, top_y + dy, IRON[2] if dx < 0 else IRON[1])
            # Crown cog
            gcy = top_y - 15
            for dy in range(-5, 6):
                for dx in range(-5, 6):
                    r = math.hypot(dx, dy)
                    if 2.0 <= r <= 5.2:
                        put(px, cx + dx, gcy + dy, BRASS[3] if dx + dy < 0 else BRASS[1])
            put(px, cx, gcy, EMBER[3])
            put(gx, cx, gcy, EMBER[3])

        elif kind == "twin_stacks":
            for sx in (bx + 2, bx + bw - 5):
                for sy in range(top_y - 16, top_y):
                    put(px, sx, sy, COPPER[2])
                    put(px, sx + 1, sy, IRON[2])
                    put(px, sx + 2, sy, IRON[0])
                for dx in range(-1, 4):
                    put(px, sx + dx, top_y - 16, BRASS[3] if dx < 2 else BRASS[1])

        elif kind == "gable_hall":
            for dy in range(-7, 0):
                span = (bw // 2) + dy
                if span > 0:
                    for dx in range(-span, span + 1):
                        put(px, cx + dx, top_y + dy, COPPER[2] if dx < 0 else COPPER[0])

        elif kind == "pagoda_tower":
            for ty, tw in [(top_y - 3, bw + 4), (top_y - 9, bw - 2), (top_y - 15, bw - 8)]:
                for dx in range(-tw // 2, tw // 2 + 1):
                    curl = -1 if abs(dx) >= tw // 2 - 1 else 0
                    put(px, cx + dx, ty + curl, COPPER[3] if dx < 0 else COPPER[1])
                    put(px, cx + dx, ty + 1 + curl, IRON[1])
                for sy in range(ty + 2, ty + 6):
                    for dx in range(-(tw // 2 - 2), tw // 2 - 1):
                        put(px, cx + dx, sy, IRON[1])

        # Warm glowing city windows across building facades
        if kind in ("gable_hall", "factory", "observatory", "pagoda_tower", "clocktower"):
            y_start = top_y + (16 if kind == "clocktower" else 5)
            for wy in range(y_start, h - 8, 6):
                for wx in range(bx + 3, bx + bw - 4, 4):
                    if ((wx * 7 + wy * 3) % 5) != 0:
                        wcol = EMBER[3] if (wx + wy) % 3 == 0 else (BRASS[4] if (wx + wy) % 2 == 0 else EMBER[2])
                        put(px, wx, wy, wcol)
                        put(px, wx, wy + 1, wcol)
                        put(gx, wx, wy, wcol)
                        put(gx, wx, wy + 1, wcol)

    save_2x(im, "MenuFarCity.png", clean_orphans=False)
    save_2x(gl, "MenuFarCity_Glow.png", clean_orphans=False)


# ---------------------------------------------------------------------------
# 6. Celestial & Delicate Particle Strips
# ---------------------------------------------------------------------------
def stamp_gear_disc(px, cx, cy, n_teeth, r_out, r_root, r_in, ramp):
    period = 2.0 * math.pi / n_teeth
    pts = set()
    for y in range(int(cy - r_out - 2), int(cy + r_out + 3)):
        for x in range(int(cx - r_out - 2), int(cx + r_out + 3)):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy)
            ph = (math.atan2(dy, dx) % period) / period
            lim = r_out if 0.2 <= ph <= 0.7 else r_root
            if r_in <= r <= lim:
                pts.add((x, y))
    for (x, y) in pts:
        edge = any((x + ox, y + oy) not in pts for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        dx, dy = x - cx, y - cy
        light = (-dx * 0.6 - dy * 0.8) / max(1.0, r_out)
        if edge:
            px[x, y] = rgba(ramp[1] if light > 0.3 else ramp[0])
        else:
            idx = max(1, min(len(ramp) - 1, int(round((light + 1.0) * 0.5 * (len(ramp) - 2))) + 1))
            px[x, y] = rgba(ramp[idx])


def make_celestial_and_particles():
    # MenuSun.png (28x28 -> 56x56)
    sun = Image.new("RGBA", (28, 28), (0, 0, 0, 0))
    spx = sun.load()
    stamp_gear_disc(spx, 13.5, 13.5, 12, 12.5, 9.6, 0.0, GILT)
    for y in range(28):
        for x in range(28):
            r = math.hypot(x - 13.5, y - 13.5)
            if r <= 6.2:
                spx[x, y] = rgba(EMBER[3] if r < 3.2 else (EMBER[2] if r < 5.0 else BRASS[1]))
    save_2x(sun, "MenuSun.png", clean_orphans=True)

    # MenuMoon.png (28x28 -> 56x56)
    moon = Image.new("RGBA", (28, 28), (0, 0, 0, 0))
    mpx = moon.load()
    stamp_gear_disc(mpx, 15.5, 14.0, 8, 7.5, 5.8, 2.2, BRASS)
    cres = set()
    for y in range(28):
        for x in range(28):
            if math.hypot(x - 13.0, y - 13.5) <= 11.2 and math.hypot(x - 17.2, y - 11.8) > 8.4:
                cres.add((x, y))
    for (x, y) in cres:
        edge = any((x + ox, y + oy) not in cres for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        mpx[x, y] = rgba(AETHER[0] if edge else (STEAM[2] if x + y < 25 else (AETHER[3] if x + y < 31 else AETHER[2])))
    save_2x(moon, "MenuMoon.png", clean_orphans=True)

    # MenuSteamPuff.png (4-frame strip, 12x12 -> 24x24 per frame: subtle chimney steam!)
    puff = Image.new("RGBA", (12, 48), (0, 0, 0, 0))
    ppx = puff.load()
    blobs = [
        [(5.5, 6.0, 3.0), (7.0, 6.8, 2.4)],
        [(4.8, 5.8, 3.4), (7.5, 6.4, 2.9), (6.0, 7.8, 2.5)],
        [(4.2, 5.4, 3.7), (7.8, 6.0, 3.2), (6.0, 8.0, 2.9)],
        [(4.0, 5.0, 3.1), (8.0, 5.6, 2.8), (6.0, 8.2, 2.4)],
    ]
    for f, circles in enumerate(blobs):
        pts = set()
        for y in range(12):
            for x in range(12):
                if any(math.hypot(x - cx, y - cy) <= r for cx, cy, r in circles):
                    pts.add((x, y))
        for (x, y) in pts:
            edge = any((x + ox, y + oy) not in pts for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            col = IRON[3] if edge else (STEAM[2] if x + y < 11 else STEAM[1])
            ppx[x, f * 12 + y] = rgba(col)
    save_2x(puff, "MenuSteamPuff.png", clean_orphans=False)

    # MenuSpark.png (3-frame strip, 6x6 -> 12x12 per frame)
    spark = Image.new("RGBA", (6, 18), (0, 0, 0, 0))
    kpx = spark.load()
    for f in range(3):
        cy = f * 6 + 3
        kpx[3, cy] = rgba(EMBER[3])
        if f in (0, 1):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                kpx[3 + dx, cy + dy] = rgba(EMBER[2] if f == 0 else BRASS[4])
        else:
            kpx[2, cy] = rgba(EMBER[2])
            kpx[3, cy - 1] = rgba(EMBER[2])
    save_2x(spark, "MenuSpark.png", clean_orphans=False)


def remove_obsolete():
    for old in ("MenuMidFoundry.png", "MenuMidFoundry_Glow.png",
                "MenuGearLarge.png", "MenuGearMedium.png", "MenuGearSmall.png"):
        p = os.path.join(OUT_DIR, old)
        if os.path.exists(p):
            os.remove(p)
            print(f"removed obsolete Content/Menu/{old}")


def main():
    remove_obsolete()
    make_official_logo()
    make_sky()
    make_clouds()
    make_far_horizon()
    make_far_city()
    make_celestial_and_particles()


if __name__ == "__main__":
    main()
