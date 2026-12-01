"""Generator for Cogpunk 0.6.3 Fundamental Ruins Sanctum Main Menu assets & shader maps (D4).
Run from the repo root:

    python -P art/ui/make_menu_art.py

Removes the old city/skyline menu textures and generates:
  Content/Menu/ (strict 2x pixel art using art/palettes/cogpunk.gpl, 0 semi-transparent pixels):
    - CogpunkLogo.png, CogpunkLogo_Glow.png     (official Cogpunk logo + boiler firebox glow)
    - MenuRuinsFar.png, MenuRuinsFar_Glow.png   (abyssal cavern, sunken ziggurat, ring-gate, twin waterfalls)
    - MenuRuinsMid.png, MenuRuinsMid_Glow.png   (vaulted Ghedalari arches, fluted columns, rune friezes, braziers, kelp)
    - MenuRuinsClose.png, MenuRuinsClose_Glow.png (flanking Fundamental Stone monoliths, coral, ashlar quay & water pool)
    - MenuRuinsMote.png                         (3-frame bioluminescent rune/spore motes)
    - MenuSun.png, MenuMoon.png                 (safe ModMenu sun/moon icons)

  Assets/Effects/ (shader auxiliary maps for MenuRuinsLighting.fxc, D4 rule 21):
    - MenuRuinsFar_Normal.png,   MenuRuinsFar_Light.png
    - MenuRuinsMid_Normal.png,   MenuRuinsMid_Light.png
    - MenuRuinsClose_Normal.png, MenuRuinsClose_Light.png
    - MenuCursorHalo.png                        (128x128 1x radial lantern glow on black for cursor aura)
"""
import math
import os
import numpy as np
from PIL import Image

ROOT = os.getcwd()
MENU_DIR = os.path.join(ROOT, "Content", "Menu")
FX_DIR = os.path.join(ROOT, "Assets", "Effects")
PROMO_LOGO = os.path.join(ROOT, "docs", "media", "promo", "Cogpunk-logo.png")

# Old 0.6.1 skyline textures to remove
OLD_MENU_FILES = [
    "CogpunkLogo.png",
    "CogpunkLogo_Glow.png",
    "MenuSky.png",
    "MenuClouds.png",
    "MenuFarHorizon.png",
    "MenuFarCity.png",
    "MenuFarCity_Glow.png",
    "MenuSteamPuff.png",
    "MenuSpark.png",
]

# Exact RGB colours from art/palettes/cogpunk.gpl
ABYSS_0 = (7, 11, 28)       # Fungimancer 1 #070b1c
ABYSS_1 = (5, 32, 51)       # Fungimancer 4 #052033
ABYSS_2 = (10, 47, 71)      # Fungimancer 8 #0a2f47
ABYSS_3 = (6, 67, 88)       # Fungimancer 10 #064358
TEAL_0 = (8, 100, 114)      # Fungimancer 15 #086472
TEAL_1 = (11, 135, 137)     # Fungimancer 22 #0b8789
TEAL_2 = (12, 176, 161)     # Fungimancer 28 #0cb0a1
CYAN_HI = (67, 221, 248)    # Fungimancer 42 #43ddf8
SKY_BLUE = (92, 172, 237)   # Fungimancer 40 #5caced
ROYAL_BL = (74, 136, 244)   # Fungimancer 36 #4a88f4

VERDIGRIS = [(23, 52, 48), (42, 94, 82), (71, 145, 126), (140, 201, 176)]
GHOST = [(10, 34, 32), (18, 70, 58), (30, 114, 88), (58, 166, 118), (118, 220, 162), (196, 250, 214)]
DENIM = [(18, 21, 38), (31, 38, 68), (46, 58, 100), (66, 86, 136), (96, 122, 172), (144, 168, 208)]
IRON = [(21, 22, 28), (46, 50, 59), (61, 66, 78), (79, 85, 98),
        (102, 109, 123), (127, 135, 148), (155, 163, 175), (183, 191, 202)]
AETHER = [(34, 26, 69), (70, 58, 147), (124, 107, 224), (198, 189, 255)]
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
GILT = [(43, 26, 14), (90, 58, 23), (114, 74, 27), (138, 93, 34), (162, 116, 42),
        (184, 138, 51), (205, 163, 63), (223, 185, 78), (246, 231, 161), (255, 250, 222)]
COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]
CRIMSON = [(44, 12, 18), (84, 20, 28), (126, 30, 36), (168, 44, 42), (206, 74, 56)]
AMETHYST = [(36, 12, 40), (78, 22, 88), (128, 36, 140), (184, 58, 190), (228, 112, 230)]
STEAM = [(138, 144, 150), (195, 200, 205), (238, 241, 243), (255, 255, 255)]
EMBER = [(77, 20, 10), (163, 48, 26), (236, 113, 40), (255, 199, 90)]

# Canonical Fundamental Stone sigils (5x7)
SIGIL_FLEUR = [
    "..*..",
    ".***.",
    "*.#.*",
    "..#..",
    ".###.",
    "..#..",
    ".#.#.",
]
SIGIL_WAVE = [
    "#...#",
    ".#.#.",
    "..*..",
    "#...#",
    ".#.#.",
    "..#..",
    ".....",
]
SIGIL_SUN = [
    ".###.",
    "#...#",
    "#.*.#",
    "#...#",
    ".###.",
    "#.#.#",
    ".....",
]

MINI_RUNES = [
    ["#.#", "###", "#.."],
    [".#.", "###", ".#."],
    ["##.", ".#.", ".##"],
    ["#.#", ".#.", "#.#"],
    ["###", ".#.", "#.#"],
    [".##", "##.", ".#."],
]


def rgba(c):
    return (c[0], c[1], c[2], 255)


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


def save_2x(im: Image.Image, out_dir: str, filename: str):
    os.makedirs(out_dir, exist_ok=True)
    out = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    path = os.path.join(out_dir, filename)
    out.save(path)
    print(f"wrote {os.path.relpath(path, ROOT)} ({out.width}x{out.height})")


def gaussian_blur_wrap_x(arr: np.ndarray, sigma: float) -> np.ndarray:
    """Separable 2D Gaussian blur on (H, W, 3) float32 array with periodic wrap on X and edge clamp on Y."""
    if sigma <= 0.2:
        return arr.copy()
    radius = max(1, int(math.ceil(sigma * 3.0)))
    xs = np.arange(-radius, radius + 1, dtype=np.float32)
    k = np.exp(-0.5 * (xs / sigma) ** 2)
    k /= np.sum(k)

    # Horizontal pass (periodic wrap)
    padded_x = np.pad(arr, ((0, 0), (radius, radius), (0, 0)), mode="wrap")
    tmp = np.zeros_like(arr)
    for i, w in enumerate(k):
        tmp += w * padded_x[:, i:i + arr.shape[1], :]

    # Vertical pass (edge clamp)
    padded_y = np.pad(tmp, ((radius, radius), (0, 0), (0, 0)), mode="edge")
    out = np.zeros_like(arr)
    for i, w in enumerate(k):
        out += w * padded_y[i:i + arr.shape[0], :, :]
    return out


def build_multiscale_lightmap(emit_rgb: np.ndarray, weights=(0.35, 0.55, 0.70, 0.55), sigmas=(2.0, 6.5, 18.0, 42.0)) -> Image.Image:
    """Builds a smooth 4-octave HDR glow/illuminance map (opaque RGB on black, D4 rule 21) at 2x resolution."""
    acc = np.zeros_like(emit_rgb, dtype=np.float32)
    for w, s in zip(weights, sigmas):
        acc += w * gaussian_blur_wrap_x(emit_rgb, s)
    # Soft tone-map so intense rune clusters saturate richly without harsh clipping
    acc = 1.0 - np.exp(-acc * 1.45)
    u8 = np.clip(np.round(acc * 255.0), 0, 255).astype(np.uint8)
    alpha = np.full((u8.shape[0], u8.shape[1], 1), 255, dtype=np.uint8)
    rgba_arr = np.concatenate([u8, alpha], axis=2)
    im1x = Image.fromarray(rgba_arr)
    return im1x.resize((im1x.width * 2, im1x.height * 2), Image.BILINEAR)


def encode_normal_map(nx: np.ndarray, ny: np.ndarray, nz: np.ndarray, height_field: np.ndarray,
                      water_mask: np.ndarray, bevel_strength: float = 0.55) -> Image.Image:
    """Combines analytic 3D surface normals (nx, ny, nz) with height-field bevel gradients at 1x,
    normalizes to unit vectors, encodes to RGB (0..255) and stores water flag in Alpha (80=water, 255=stone),
    then upscales 2x nearest so normals align strictly with the 2x2 pixel-art blocks."""
    # Central difference on height_field (wrap X, edge Y)
    dh_dx = 0.5 * (np.roll(height_field, -1, axis=1) - np.roll(height_field, 1, axis=1))
    hp = np.pad(height_field, ((1, 1), (0, 0)), mode="edge")
    dh_dy = 0.5 * (hp[2:, :] - hp[:-2, :])

    # Surface height gradient tilts normal toward (-dh/dx, -dh/dy)
    fx = nx - dh_dx * bevel_strength
    fy = ny - dh_dy * bevel_strength
    fz = np.maximum(0.15, nz)
    norm = np.sqrt(fx * fx + fy * fy + fz * fz + 1e-8)
    fx /= norm
    fy /= norm
    fz /= norm

    r = np.clip(np.round((fx * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    g = np.clip(np.round((fy * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    b = np.clip(np.round((fz * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    a = np.where(water_mask, 80, 255).astype(np.uint8)
    im1x = Image.fromarray(np.stack([r, g, b, a], axis=2))
    return im1x.resize((im1x.width * 2, im1x.height * 2), Image.NEAREST)


# ---------------------------------------------------------------------------
# 1. Sun/Moon + Cursor Halo
# ---------------------------------------------------------------------------
def make_sun_moon_and_cursor_halo():
    # Minimal 32x32 1x -> 64x64 2x rune-orb sun & crescent moon for ModMenu properties
    for name, ramp in [("MenuSun.png", [AETHER[0], AETHER[1], AETHER[2], CYAN_HI, STEAM[3]]),
                       ("MenuMoon.png", [DENIM[0], DENIM[1], DENIM[3], DENIM[5], STEAM[2]])]:
        im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        px = im.load()
        for y in range(32):
            for x in range(32):
                d = math.hypot(x - 15.5, y - 15.5)
                if d <= 11.5:
                    if name == "MenuMoon.png" and math.hypot(x - 19.0, y - 13.5) < 8.5:
                        continue
                    idx = 0 if d > 10.2 else (4 if d < 3.5 else (3 if d < 6.5 else (2 if x + y < 31 else 1)))
                    px[x, y] = rgba(ramp[idx])
        save_2x(im, MENU_DIR, name)

    # 128x128 1x smooth radial lantern/aether halo on black (D4 rule 21) for cursor atmospheric glow
    sz = 128
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    r = np.hypot(xx - (sz - 1) * 0.5, yy - (sz - 1) * 0.5) / (sz * 0.5)
    fall = np.clip(1.0 - r, 0.0, 1.0)
    core = fall ** 3.2
    mid = (fall ** 1.8) * 0.55
    rgb = np.zeros((sz, sz, 3), dtype=np.float32)
    # Warm golden-aether lantern core fading to soft teal-blue outer mist
    rgb[:, :, 0] = core * 1.00 + mid * 0.52
    rgb[:, :, 1] = core * 0.90 + mid * 0.76
    rgb[:, :, 2] = core * 0.72 + mid * 0.95
    u8 = np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)
    alpha = np.full((sz, sz, 1), 255, dtype=np.uint8)
    os.makedirs(FX_DIR, exist_ok=True)
    halo_path = os.path.join(FX_DIR, "MenuCursorHalo.png")
    Image.fromarray(np.concatenate([u8, alpha], axis=2)).save(halo_path)
    print(f"wrote {os.path.relpath(halo_path, ROOT)} ({sz}x{sz})")


# ---------------------------------------------------------------------------
# 2. Plane 0: MenuRuinsFar (480x270 1x -> 960x540 2x)
#    Deep subterranean cavern, sunken Ghedalari stepped ziggurat, broken celestial
#    ring-gate with faint shield lattice, ancient aqueducts, and twin glowing waterfalls.
# ---------------------------------------------------------------------------
def make_ruins_far():
    w, h = 480, 270
    im = Image.new("RGBA", (w, h), rgba(ABYSS_0))
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px, gx = im.load(), gl.load()

    nx = np.zeros((h, w), dtype=np.float32)
    ny = np.zeros((h, w), dtype=np.float32)
    nz = np.ones((h, w), dtype=np.float32)
    hf = np.zeros((h, w), dtype=np.float32)
    emit = np.zeros((h, w, 3), dtype=np.float32)
    water = np.zeros((h, w), dtype=bool)

    # 1. Subterranean abyssal cavern gradient + distant stratified stone cliff walls
    for y in range(h):
        u = y / (h - 1)
        for x in range(w):
            ang = (x / w) * 2.0 * math.pi
            wave = math.sin(ang * 3.0 + y * 0.04) * 3.0 + math.cos(ang * 7.0 - y * 0.03) * 1.5
            v = u + wave / h
            if v < 0.22:
                col = IRON[0] if (y + int(wave)) % 11 == 0 else ABYSS_0
            elif v < 0.48:
                col = DENIM[0] if (x + y * 2) % 17 < 4 else ABYSS_1
            elif v < 0.74:
                col = ABYSS_2 if (y % 14 != 0) else VERDIGRIS[0]
            else:
                col = GHOST[0] if v > 0.86 else ABYSS_3
            px[x, y] = rgba(col)
            hf[y, x] = 0.15 if (y % 12 == 0) else 0.0

    # Distant cavern roof stalactite silhouettes (top 48 px)
    for sx in range(6, w, 14):
        slen = 16 + ((sx * 37) % 30)
        shw = 3 + ((sx * 13) % 4)
        for dy in range(slen):
            span = max(1, int(round(shw * (1.0 - dy / slen))))
            for dx in range(-span, span + 1):
                xx = (sx + dx) % w
                px[xx, dy] = rgba(IRON[0] if abs(dx) == span else DENIM[0])
                nx[dy, xx] = dx / max(1.0, span + 0.5) * 0.65
                ny[dy, xx] = 0.35
                nz[dy, xx] = 0.68
                hf[dy, xx] = 0.35

    # 2. Distant tiered stone aqueducts on left & right horizons
    for x in range(w):
        if 18 <= x <= 176 or 304 <= x <= 462:
            deck_y = 148
            # Upper roadway & parapet
            for y in range(deck_y, deck_y + 8):
                px[x, y] = rgba(IRON[0] if y == deck_y + 7 else (VERDIGRIS[1] if y == deck_y else VERDIGRIS[0]))
                hf[y, x] = 0.45
            # Arched piers below deck
            lx = x % 28
            adx = abs(lx - 14)
            arch_top = deck_y + 8 + int((10 - min(10, adx)) ** 1.35 * 0.8)
            for y in range(deck_y + 8, 240):
                if adx >= 9 or y < deck_y + 11:
                    col = DENIM[1] if adx == 9 and lx < 14 else (IRON[0] if adx == 13 else DENIM[0])
                    px[x, y] = rgba(col)
                    nx[y, x] = -0.35 if lx < 14 else 0.35
                    nz[y, x] = 0.90
                    hf[y, x] = 0.40
                elif y == arch_top:
                    px[x, y] = rgba(VERDIGRIS[1])

    # 3. Twin subterranean waterfalls (x=104 and x=376): dark moody abyssal teal water with delicate foam threads,
    #    emitting soft bioluminescent mist primarily where they plunge into the lower basin!
    for wx in (104, 376):
        for y in range(56, 245):
            sway = int(round(math.sin(y * 0.11 + wx) * 1.0))
            half = 3 + (y - 56) // 80
            for dx in range(-half, half + 1):
                xx = (wx + sway + dx) % w
                edge = abs(dx) == half
                foam = ((y + dx * 5) % 13 == 0) and abs(dx) <= 1
                thread = ((y + dx * 3) % 7 < 2)
                if edge:
                    col = ABYSS_1
                elif foam:
                    col = VERDIGRIS[3]
                elif thread:
                    col = TEAL_0 if abs(dx) <= 1 else ABYSS_3
                else:
                    col = ABYSS_2
                px[xx, y] = rgba(col)
                if foam and y % 26 == 0:
                    gx[xx, y] = rgba(TEAL_1)
                emit[y, xx] += np.array([0.02, 0.10, 0.14], dtype=np.float32) * (1.0 - abs(dx) / (half + 1.5))
                nx[y, xx] = (dx / max(1.0, half)) * 0.25
                nz[y, xx] = 0.95
        # Soft glowing bioluminescent mist pool at waterfall base
        for dy in range(-4, 5):
            for dx in range(-13, 14):
                r2 = (dx / 13.0) ** 2 + (dy / 4.5) ** 2
                if r2 <= 1.0:
                    xx, yy = (wx + dx) % w, 241 + dy
                    if 0 <= yy < h:
                        px[xx, yy] = rgba(TEAL_0 if abs(dy) <= 1 else ABYSS_3)
                        emit[yy, xx] += np.array([0.08, 0.36, 0.48], dtype=np.float32) * (1.0 - r2)

    # 4. Central Sunken Ghedalari Stepped Ziggurat (x=174..306, y=136..245)
    cx = 240
    for y_top, half_w in [(196, 66), (174, 52), (154, 38), (136, 25)]:
        for y in range(y_top, 245):
            course = (y - y_top) % 6
            for dx in range(-half_w, half_w + 1):
                xx = cx + dx
                battlement = (y == y_top) and (abs(dx) > 7) and ((abs(dx) % 8) in (4, 5))
                if battlement:
                    continue
                if abs(dx) == half_w or y == y_top:
                    col = VERDIGRIS[1] if y == y_top and dx < 0 else (DENIM[1] if y == y_top else IRON[0])
                elif abs(dx) <= 6:
                    # Grand carved central stair with flanking stone balustrades (abs(dx) in (5,6))
                    if abs(dx) in (5, 6):
                        col = VERDIGRIS[1] if dx < 0 else VERDIGRIS[0]
                    else:
                        col = DENIM[2] if y % 3 == 0 else DENIM[1]
                elif course == 0 or (dx + (y // 6) * 5) % 10 == 0:
                    col = IRON[0]
                else:
                    col = VERDIGRIS[0] if dx < -4 else (ABYSS_2 if dx < 12 else DENIM[0])
                px[xx, y] = rgba(col)
                nx[y, xx] = np.clip(dx / (half_w * 1.4), -0.55, 0.55)
                ny[y, xx] = -0.45 if y == y_top else (-0.25 if abs(dx) < 5 and y % 3 == 0 else 0.0)
                nz[y, xx] = 0.82
                hf[y, xx] = 0.55 if course != 0 else 0.30

    # Glowing Sanctum Portal Shrine at the summit of the Ziggurat stairs (cx=240, y=126..140)
    for y in range(126, 141):
        hw = 5 if y >= 129 else (4 if y >= 127 else 2)
        for dx in range(-hw, hw + 1):
            xx = cx + dx
            frame = abs(dx) == hw or y == 126
            if frame:
                px[xx, y] = rgba(GILT[3] if dx <= 0 else GILT[1])
                hf[y, xx] = 0.78
            else:
                core = abs(dx) <= 1 and 131 <= y <= 137
                col = AETHER[3] if core else AETHER[2]
                px[xx, y] = rgba(col)
                gx[xx, y] = rgba(col)
                emit[y, xx] = np.array([0.52, 0.46, 1.00], dtype=np.float32) * (1.35 if core else 0.85)

    # 5. Colossal Broken Celestial Stone Ring-Gate crowning the Ziggurat (center 240, 108, R=30..37)
    rcx, rcy = 240, 108
    for y in range(rcy - 40, rcy + 36):
        for x in range(rcx - 40, rcx + 41):
            dx, dy = x - rcx, y - rcy
            r = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            # Broken gap at top-right (-0.95 .. -0.35 rad) for ancient ruin silhouette!
            if -0.95 < ang < -0.32:
                continue
            if 28.0 <= r <= 36.5:
                edge = r < 29.2 or r > 35.3
                notch = int(round((ang + math.pi) * 9.0)) % 3 == 0
                if edge:
                    col = IRON[0]
                elif 31.3 <= r <= 33.0 and notch:
                    col = AETHER[3]
                    gx[x, y] = rgba(AETHER[3])
                    emit[y, x] = np.array([0.55, 0.52, 1.00], dtype=np.float32) * 1.15
                else:
                    col = DENIM[2] if dx + dy < 0 else DENIM[1]
                px[x, y] = rgba(col)
                radial = (r - 32.25) / 4.25
                nx[y, x] = (dx / max(1.0, r)) * radial * 0.7
                ny[y, x] = (dy / max(1.0, r)) * radial * 0.7
                nz[y, x] = 0.72
                hf[y, x] = 0.70
            elif r < 28.0:
                # Faint ancient aether diamond-lattice portal veil inside the ring
                if (abs(dx) + abs(dy)) % 9 == 0 and (dx + dy) % 2 == 0:
                    px[x, y] = rgba(AETHER[1])
                    gx[x, y] = rgba(AETHER[2])
                    emit[y, x] += np.array([0.32, 0.28, 0.75], dtype=np.float32) * 0.45

    save_2x(im, MENU_DIR, "MenuRuinsFar.png")
    save_2x(gl, MENU_DIR, "MenuRuinsFar_Glow.png")
    encode_normal_map(nx, ny, nz, hf, water, bevel_strength=0.45).save(os.path.join(FX_DIR, "MenuRuinsFar_Normal.png"))
    build_multiscale_lightmap(emit).save(os.path.join(FX_DIR, "MenuRuinsFar_Light.png"))


# ---------------------------------------------------------------------------
# 3. Plane 1: MenuRuinsMid (480x270 1x -> 960x540 2x)
#    Grand vaulted Ghedalari colonnade: sweeping stone arches, 4 cylindrical fluted
#    columns framing the central cathedral bay, carved rune friezes, coral & hanging kelp,
#    and suspended bronze rune-braziers.
# ---------------------------------------------------------------------------
def make_ruins_mid():
    w, h = 480, 270
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px, gx = im.load(), gl.load()

    nx = np.zeros((h, w), dtype=np.float32)
    ny = np.zeros((h, w), dtype=np.float32)
    nz = np.ones((h, w), dtype=np.float32)
    hf = np.zeros((h, w), dtype=np.float32)
    emit = np.zeros((h, w, 3), dtype=np.float32)
    water = np.zeros((h, w), dtype=bool)

    col_xs = [46, 134, 346, 434]
    arch_spans = [(46, 134, 58), (134, 346, 36), (346, 434, 58), (-46, 46, 62), (434, 526, 62)]

    # 1. Upper vaulted masonry spandrels & gothic/stepped arches connecting the columns
    for x in range(w):
        # Find highest arch ceiling at this x
        ceil_y = 66
        arch_nx = 0.0
        for x0, x1, crown_y in arch_spans:
            if x0 <= x <= x1 or (x0 < 0 and x <= x1) or (x1 > w and x >= x0):
                mid = 0.5 * (x0 + x1)
                half = max(1.0, 0.5 * (x1 - x0))
                u = (x - mid) / half
                if abs(u) <= 1.0:
                    # Pointed temple arch curve
                    drop = (abs(u) ** 1.75) * (92 - crown_y)
                    cy = int(round(crown_y + drop))
                    ceil_y = cy
                    arch_nx = -math.copysign(min(0.65, abs(u) * 0.65), u)
                    break

        for y in range(0, min(h, ceil_y)):
            row = y // 8
            off = 8 if (row % 2 == 1) else 0
            mortar = (y % 8 == 0) or ((x + off) % 16 == 0)
            arch_rim = (y >= ceil_y - 3)
            frieze_band = (18 <= y <= 26)
            if y == ceil_y - 1:
                col = IRON[0]
            elif arch_rim:
                col = VERDIGRIS[2] if arch_nx <= 0 else VERDIGRIS[1]
            elif frieze_band:
                if y in (18, 26):
                    col = GILT[2] if (x % 4 != 0) else IRON[0]
                else:
                    col = DENIM[1] if not mortar else IRON[0]
            elif mortar:
                col = IRON[0]
            else:
                # Alternating dark Verdigris and Denim ashlar blocks
                hs = ((x + off) // 16 + row * 3) % 5
                col = VERDIGRIS[1] if (y % 8 == 1 and hs < 2) else (VERDIGRIS[0] if hs < 3 else DENIM[0])
            px[x, y] = rgba(col)
            nx[y, x] = arch_nx * 0.6 if arch_rim else 0.0
            ny[y, x] = 0.55 if arch_rim else (-0.15 if y % 8 == 1 else 0.0)
            nz[y, x] = 0.80
            hf[y, x] = 0.25 if mortar else (0.75 if arch_rim else 0.55)

    # Carved glowing rune bricks along the upper frieze (y=20..24)
    for rx in range(12, w, 24):
        glyph = MINI_RUNES[(rx // 24) % len(MINI_RUNES)]
        is_gold = ((rx // 24) % 5 == 2)
        c_lit = GILT[7] if is_gold else SKY_BLUE
        c_hot = GILT[9] if is_gold else CYAN_HI
        e_col = np.array([1.0, 0.78, 0.28] if is_gold else [0.18, 0.82, 1.0], dtype=np.float32)
        for gy in range(3):
            for gx_i in range(3):
                if glyph[gy][gx_i] == "#":
                    xx, yy = (rx + gx_i) % w, 21 + gy
                    if px[xx, yy][3] > 0:
                        col = c_hot if (gx_i == 1 and gy == 1) else c_lit
                        px[xx, yy] = rgba(col)
                        gl.putpixel((xx, yy), rgba(col))
                        emit[yy, xx] = e_col * 1.15
                        hf[yy, xx] = 0.20

    # 2. Four Towering Fluted Cylindrical Temple Columns (x = 46, 134, 346, 434)
    col_hw = 15
    for cx in col_xs:
        top_y = 58
        bot_y = 246
        # Stepped stone & tarnished-brass capital (y = 56..68) and base plinth (y = 232..246)
        for y in range(top_y, bot_y):
            in_cap = (y < top_y + 11)
            in_base = (y >= bot_y - 14)
            hw = col_hw + (4 if (y < top_y + 4 or y >= bot_y - 5) else (2 if (in_cap or in_base) else 0))
            for dx in range(-hw, hw + 1):
                xx = (cx + dx) % w
                u = dx / max(1.0, hw)  # -1 .. +1 across cylinder
                cyl_z = math.sqrt(max(0.08, 1.0 - u * u))
                # Concave flutes along the shaft (5 flutes across width)
                flute_phase = math.sin(u * 5.0 * math.pi)
                flute_nx = math.cos(u * 5.0 * math.pi) * 0.28 if not (in_cap or in_base) else 0.0

                drum_joint = ((y - top_y) % 22 == 0) and not (in_cap or in_base)
                rune_band = (118 <= y <= 130 or 182 <= y <= 192) and not (in_cap or in_base)

                if abs(dx) == hw:
                    col = IRON[0]
                elif in_cap or in_base:
                    brass_trim = y in (top_y + 4, top_y + 9, bot_y - 13, bot_y - 6)
                    if brass_trim:
                        col = GILT[5] if u < -0.2 else (GILT[3] if u < 0.35 else GILT[1])
                    else:
                        col = VERDIGRIS[2] if u < -0.25 else (VERDIGRIS[1] if u < 0.3 else VERDIGRIS[0])
                elif drum_joint:
                    col = IRON[0]
                elif rune_band:
                    if y in (118, 130, 182, 192):
                        col = GILT[3] if u < 0 else GILT[1]
                    else:
                        col = DENIM[2] if u < -0.15 else (DENIM[1] if u < 0.35 else DENIM[0])
                else:
                    # Shaded cylindrical Verdigris fluted drum (top-left default key, relit dynamically in shader!)
                    shade = -u * 0.55 + cyl_z * 0.45 + flute_phase * 0.18
                    if shade > 0.62:
                        col = VERDIGRIS[2]
                    elif shade > 0.22:
                        col = VERDIGRIS[1]
                    elif shade > -0.15:
                        col = VERDIGRIS[0]
                    else:
                        col = GHOST[0]

                px[xx, y] = rgba(col)
                nx[y, xx] = np.clip(u * 0.88 + flute_nx, -0.96, 0.96)
                ny[y, xx] = -0.25 if drum_joint else 0.0
                nz[y, xx] = cyl_z
                hf[y, xx] = 0.35 if drum_joint else (0.75 + 0.12 * flute_phase)

        # Glowing carved runes wrapped on each column's two Denim rune bands!
        for band_y in (121, 185):
            for dx in (-8, -3, 2, 7):
                for dy in range(5):
                    if (dx + dy) % 2 == 0 or dy == 2:
                        xx, yy = (cx + dx) % w, band_y + dy
                        col = CYAN_HI if (dy == 2 and abs(dx) <= 3) else SKY_BLUE
                        px[xx, yy] = rgba(col)
                        gx[xx, yy] = rgba(col)
                        emit[yy, xx] = np.array([0.16, 0.80, 1.00], dtype=np.float32) * 1.25
                        hf[yy, xx] = 0.40

        # Organic branching Staghorn Sea-Coral fans growing from column lower base (replaces round blobs!)
        coral_side = 1 if cx < 240 else -1
        root_x, root_y = cx + coral_side * (col_hw - 2), 231
        branches = [
            (coral_side * 0.85, -1.0, 14),
            (coral_side * 1.25, -0.55, 11),
            (coral_side * 0.35, -1.15, 10),
            (coral_side * 1.05, -0.85, 8),
        ]
        for b_idx, (vx, vy, blen) in enumerate(branches):
            for step in range(blen):
                t = step / max(1, blen - 1)
                bx_p = int(round(root_x + vx * step + math.sin(step * 0.6 + b_idx) * 0.8)) % w
                by_p = int(round(root_y + vy * step))
                thick = 1 if t > 0.55 else 2
                for oy in range(-thick + 1, thick):
                    for ox in range(-thick + 1, thick):
                        xx, yy = (bx_p + ox) % w, by_p + oy
                        if 0 <= yy < h:
                            is_tip = (step >= blen - 2)
                            if is_tip and ox == 0 and oy == 0:
                                col = AMETHYST[4] if b_idx % 2 == 0 else CRIMSON[4]
                                px[xx, yy] = rgba(col)
                                gx[xx, yy] = rgba(col)
                                emit[yy, xx] += np.array([0.82, 0.30, 0.88], dtype=np.float32) * 0.75
                            else:
                                col = CRIMSON[3] if (ox + oy <= 0 and t > 0.3) else (CRIMSON[2] if t > 0.15 else CRIMSON[0])
                                px[xx, yy] = rgba(col)
                            nx[yy, xx] = coral_side * 0.55
                            ny[yy, xx] = -0.45
                            nz[yy, xx] = 0.70
                            hf[yy, xx] = 0.85

    # 3. Suspended Bronze Aether-Braziers hanging in the left & right side bays (x=90, x=390)
    for bx in (90, 390):
        chain_top = 56
        bowl_y = 108
        for y in range(chain_top, bowl_y - 6):
            px[bx, y] = rgba(IRON[3] if y % 3 == 0 else IRON[1])
            hf[y, bx] = 0.65
        # Tripod chains
        for y in range(bowl_y - 6, bowl_y):
            span = (y - (bowl_y - 6)) + 1
            px[bx - span, y] = rgba(GILT[3])
            px[bx + span, y] = rgba(GILT[2])
        # Bronze brazier bowl
        for dy in range(0, 6):
            hw = 7 - dy
            for dx in range(-hw, hw + 1):
                xx, yy = bx + dx, bowl_y + dy
                col = BRASS[0] if abs(dx) == hw or dy == 5 else (GILT[6] if dx < -1 and dy == 0 else (GILT[4] if dx < 2 else GILT[1]))
                px[xx, yy] = rgba(col)
                nx[yy, xx] = dx / max(1.0, hw) * 0.7
                ny[yy, xx] = 0.45
                nz[yy, xx] = 0.65
                hf[yy, xx] = 0.80
        # Cold cyan/jade soul-aether flame in the brazier!
        for dy in range(-7, 0):
            hw = max(1, 5 + dy // 2)
            for dx in range(-hw, hw + 1):
                if abs(dx) <= hw and ((dx + dy) % 3 != 0 or abs(dx) <= 1):
                    xx, yy = bx + dx, bowl_y + dy
                    hot = abs(dx) <= 1 and dy >= -4
                    col = STEAM[3] if hot else (CYAN_HI if dy >= -4 else GHOST[4])
                    px[xx, yy] = rgba(col)
                    gx[xx, yy] = rgba(col)
                    emit[yy, xx] = np.array([0.28, 0.92, 1.00], dtype=np.float32) * (1.8 if hot else 1.2)

    # 4. Hanging Sea-Kelp strands with bioluminescent spore nodes from the arches
    for kx in (22, 72, 112, 162, 318, 368, 408, 458):
        start_y = 48
        while start_y < 95 and px[kx % w, start_y][3] > 0:
            start_y += 1
        klen = 22 + ((kx * 19) % 28)
        for i in range(klen):
            yy = start_y + i
            if yy >= h:
                break
            sway = int(round(math.sin(i * 0.28 + kx * 0.5) * 1.4))
            xx = (kx + sway) % w
            bulb = (i % 7 == 4)
            if bulb:
                col = GHOST[4]
                px[xx, yy] = rgba(col)
                gx[xx, yy] = rgba(GHOST[4])
                emit[yy, xx] += np.array([0.22, 0.88, 0.62], dtype=np.float32) * 0.75
            else:
                px[xx, yy] = rgba(VERDIGRIS[1] if i % 3 == 0 else GHOST[1])
            hf[yy, xx] = 0.50

    save_2x(im, MENU_DIR, "MenuRuinsMid.png")
    save_2x(gl, MENU_DIR, "MenuRuinsMid_Glow.png")
    encode_normal_map(nx, ny, nz, hf, water, bevel_strength=0.55).save(os.path.join(FX_DIR, "MenuRuinsMid_Normal.png"))
    build_multiscale_lightmap(emit).save(os.path.join(FX_DIR, "MenuRuinsMid_Light.png"))


# ---------------------------------------------------------------------------
# 4. Plane 2: MenuRuinsClose (480x270 1x -> 960x540 2x)
#    Framing foreground stalactite/masonry vignette corners, flanking Fundamental
#    Stone Monoliths (Fleur & Wave sigils + ancient brass astrolabe rings),
#    stepped ashlar temple quay, and dark reflective subterranean mirror-pool!
# ---------------------------------------------------------------------------
def stamp_fundamental_monolith(px, gx, nx, ny, nz, hf, emit, w, h, cx, base_y, sigil, awake_gold=False):
    """Draws a canon 34x52 (1x) Fundamental Stone monolith on a 2-step pedestal with brass plaque,
    pierced crown ring, central carved diamond sigil, and 12 surrounding rune cuts, backed by an
    ancient tarnished-brass cog/astrolabe halo ring."""
    # 0. Ancient tarnished-brass cogwork astrolabe halo behind the tablet
    rcx, rcy = cx, base_y - 31
    for dy in range(-22, 23):
        for dx in range(-22, 23):
            r = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            tooth = (int(round((ang + math.pi) * 8.0)) % 2 == 0)
            if 17.5 <= r <= (21.5 if tooth else 19.6):
                xx, yy = (cx + dx) % w, rcy + dy
                if 0 <= yy < h:
                    edge = r < 18.3 or r > (20.7 if tooth else 19.0)
                    col = BRASS[0] if edge else (GILT[5] if dx + dy < 0 else GILT[2])
                    px[xx, yy] = rgba(col)
                    nx[yy, xx] = (dx / r) * 0.55
                    ny[yy, xx] = (dy / r) * 0.55
                    nz[yy, xx] = 0.80
                    hf[yy, xx] = 0.65

    # 1. Two-step grey stone pedestal (height 10 px) + riveted brass front plaque
    for step_i, (sy0, sy1, shw) in enumerate([(base_y - 4, base_y, 19), (base_y - 9, base_y - 4, 16)]):
        for y in range(sy0, sy1):
            for dx in range(-shw, shw + 1):
                xx = (cx + dx) % w
                edge = abs(dx) == shw or y == sy1 - 1
                top = y == sy0
                col = IRON[0] if edge else (IRON[4] if top else (IRON[3] if dx < -3 else (IRON[2] if dx < 5 else IRON[1])))
                px[xx, y] = rgba(col)
                nx[y, xx] = np.clip(dx / (shw * 1.2), -0.6, 0.6)
                ny[y, xx] = -0.55 if top else 0.0
                nz[y, xx] = 0.82
                hf[y, xx] = 0.82
    # Riveted brass plaque on upper pedestal step
    for y in range(base_y - 8, base_y - 5):
        for dx in range(-6, 7):
            xx = (cx + dx) % w
            rivet = abs(dx) == 5 and y in (base_y - 8, base_y - 6)
            px[xx, y] = rgba(GILT[7] if rivet else (GILT[4] if y == base_y - 8 else GILT[2]))
            hf[y, xx] = 0.90

    # 2. Arched dark-blue Denim slate tablet (width 26, height 42 above pedestal) with pierced crown ring
    tab_top = base_y - 51
    tab_bot = base_y - 9
    for y in range(tab_top, tab_bot):
        rel_y = y - tab_top
        if rel_y < 12:
            hw = int(round(math.sqrt(max(0.0, 13.0 ** 2 - (12 - rel_y) ** 2))))
        else:
            hw = 13
        for dx in range(-hw, hw + 1):
            # Pierced circular hole in the crown (center cx, tab_top + 7, r = 3.2)
            hole_d = math.hypot(dx, rel_y - 7.0)
            if hole_d < 2.8:
                continue
            xx = (cx + dx) % w
            outline = (abs(dx) == hw) or (rel_y == 0) or (2.8 <= hole_d <= 3.9)
            bevel_lit = not outline and ((dx == -hw + 1) or (rel_y == 1))
            crack = (dx == 5 and 14 <= rel_y <= 22) or (dx == 4 and 22 <= rel_y <= 27)
            if outline or crack:
                col = DENIM[0]
            elif bevel_lit:
                col = DENIM[3]
            else:
                col = DENIM[2] if (dx * 0.7 + (rel_y - 20) * 0.3) < 0 else DENIM[1]
            px[xx, y] = rgba(col)
            nx[y, xx] = np.clip(dx / 15.0, -0.7, 0.7)
            ny[y, xx] = -0.45 if rel_y < 4 else 0.0
            nz[y, xx] = 0.85
            hf[y, xx] = 0.45 if crack else 0.88

    # 3. Carved diamond frame + central sigil + 12 rune marks around it
    dcx, dcy = cx, tab_top + 24
    c_lit = GILT[7] if awake_gold else CYAN_HI
    c_hot = GILT[9] if awake_gold else STEAM[3]
    c_mid = GILT[5] if awake_gold else SKY_BLUE
    e_rgb = np.array([1.00, 0.80, 0.28] if awake_gold else [0.20, 0.88, 1.00], dtype=np.float32)

    # Diamond border (Manhattan radius 7)
    for dy in range(-7, 8):
        for dx in range(-7, 8):
            if abs(dx) + abs(dy) == 7:
                xx, yy = (dcx + dx) % w, dcy + dy
                px[xx, yy] = rgba(c_mid)
                gx[xx, yy] = rgba(c_lit)
                emit[yy, xx] = e_rgb * 1.15
                hf[yy, xx] = 0.50

    # 5x7 Sigil inside diamond
    for sy in range(7):
        for sx in range(5):
            ch = sigil[sy][sx]
            if ch in ("#", "*"):
                xx, yy = (dcx - 2 + sx) % w, dcy - 3 + sy
                col = c_hot if ch == "*" else c_lit
                px[xx, yy] = rgba(col)
                gx[xx, yy] = rgba(col)
                emit[yy, xx] = e_rgb * (1.85 if ch == "*" else 1.35)
                hf[yy, xx] = 0.45

    # Ring of 10 rune ticks around the diamond
    for k in range(10):
        ang = k * (2.0 * math.pi / 10.0)
        rx = int(round(dcx + math.cos(ang) * 10.2)) % w
        ry = int(round(dcy + math.sin(ang) * 10.2))
        if tab_top + 11 <= ry < tab_bot - 2:
            px[rx, ry] = rgba(c_mid)
            gx[rx, ry] = rgba(c_mid)
            emit[ry, rx] = e_rgb * 0.95


def make_ruins_close():
    w, h = 480, 270
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px, gx = im.load(), gl.load()

    nx = np.zeros((h, w), dtype=np.float32)
    ny = np.zeros((h, w), dtype=np.float32)
    nz = np.ones((h, w), dtype=np.float32)
    hf = np.zeros((h, w), dtype=np.float32)
    emit = np.zeros((h, w, 3), dtype=np.float32)
    water = np.zeros((h, w), dtype=bool)

    # 1. Framing top-left & top-right foreground cavern arch spandrels & stalactites (keeping center x=115..365 open for CogpunkLogo!)
    for x in range(w):
        dist_edge = min(x, w - 1 - x)
        if dist_edge < 118:
            # Smooth corner arch overhang
            overhang = int(round(48.0 * ((1.0 - dist_edge / 118.0) ** 1.65))) + 4
            # Add rugged stalactite teeth
            tooth = int(max(0.0, math.sin(x * 0.42) * 9.0 + math.cos(x * 0.95) * 4.0) * (1.0 - dist_edge / 118.0))
            lim_y = overhang + tooth
            slope_dir = 1.0 if x < w // 2 else -1.0
            for y in range(0, min(h, lim_y)):
                edge = (y >= lim_y - 2)
                col = IRON[0] if y == lim_y - 1 else (VERDIGRIS[0] if edge else ABYSS_0)
                px[x, y] = rgba(col)
                nx[y, x] = slope_dir * (0.55 if edge else 0.25)
                ny[y, x] = 0.45 if edge else 0.15
                nz[y, x] = 0.72
                hf[y, x] = 0.92 if not edge else 0.60

    # 2. Stepped Verdigris Ashlar Temple Quay (y = 226..240) with central sunken pool step-down (x=148..332)
    for x in range(w):
        in_basin = (144 <= x <= 336)
        quay_top = 234 if in_basin else 226
        water_top = 240
        for y in range(quay_top, water_top):
            mortar = ((y - quay_top) % 6 == 0 and y != quay_top) or ((x + ((y - quay_top) // 6) * 8) % 16 == 0)
            top_lip = (y == quay_top)
            basin_step = (x in (144, 336))
            if mortar or basin_step:
                col = IRON[0]
            elif top_lip:
                col = VERDIGRIS[2] if (x % 8 != 0) else VERDIGRIS[3]
            else:
                col = VERDIGRIS[1] if (y == quay_top + 1) else VERDIGRIS[0]
            px[x, y] = rgba(col)
            nx[y, x] = (0.55 if x == 144 else (-0.55 if x == 336 else 0.0))
            ny[y, x] = -0.65 if top_lip else 0.0
            nz[y, x] = 0.78
            hf[y, x] = 0.35 if mortar else 0.88

        # Glowing inlaid rune strip along the outer quay step (y = 230)
        if not in_basin and (x % 16) in (5, 6, 7, 8, 9, 10):
            px[x, 230] = rgba(SKY_BLUE if x % 2 == 0 else DENIM[4])
            gx[x, 230] = rgba(CYAN_HI if x % 4 == 0 else SKY_BLUE)
            emit[230, x] = np.array([0.15, 0.75, 0.98], dtype=np.float32) * 0.85

    # 3. Left & Right Flanking Fundamental Stone Monoliths on the outer quays (x = 82 and x = 398)
    stamp_fundamental_monolith(px, gx, nx, ny, nz, hf, emit, w, h, cx=82, base_y=226, sigil=SIGIL_FLEUR, awake_gold=False)
    stamp_fundamental_monolith(px, gx, nx, ny, nz, hf, emit, w, h, cx=398, base_y=226, sigil=SIGIL_WAVE, awake_gold=True)

    # 4. Bioluminescent Aether-Rune Fronds & Coral flanking the monolith bases
    frond_spots = [(40, 226, False), (118, 226, True), (362, 226, False), (440, 226, True)]
    for fx_c, fy_b, is_aether in frond_spots:
        for blade in (-4, 0, 4):
            bh = 11 if blade == 0 else 8
            for dy in range(1, bh + 1):
                lean = int(round((blade * 0.35) * (dy / bh)))
                xx, yy = (fx_c + blade + lean) % w, fy_b - dy
                tip = dy >= bh - 1
                if tip:
                    col = AETHER[3] if is_aether else CYAN_HI
                    px[xx, yy] = rgba(col)
                    gx[xx, yy] = rgba(col)
                    emit[yy, xx] += (np.array([0.62, 0.52, 1.0], dtype=np.float32) if is_aether else np.array([0.20, 0.90, 0.95], dtype=np.float32)) * 1.1
                else:
                    px[xx, yy] = rgba(AETHER[1] if is_aether else VERDIGRIS[2])
                ny[yy, xx] = -0.35
                nz[yy, xx] = 0.92
                hf[yy, xx] = 0.75

    # 5. Subterranean Mirror-Water Pool across the entire sanctum floor (y = 240..270)
    for y in range(240, h):
        depth = (y - 240) / max(1, h - 1 - 240)
        for x in range(w):
            water[y, x] = True
            # Crisp waterline shimmer & subtle horizontal water bands
            if y == 240:
                col = TEAL_1 if (x % 7 < 4) else VERDIGRIS[2]
            elif depth < 0.32:
                col = ABYSS_3 if ((x + y * 5) % 13 < 4) else ABYSS_2
            elif depth < 0.68:
                col = ABYSS_2 if ((x - y * 3) % 17 < 4) else ABYSS_1
            else:
                col = ABYSS_0
            px[x, y] = rgba(col)
            nx[y, x] = 0.0
            ny[y, x] = -0.42   # tilted upward toward scene/cursor!
            nz[y, x] = 0.907
            hf[y, x] = 0.10

            # Mirror vertical reflection of the monoliths & braziers into the water's lightmap!
            src_y = 240 - (y - 240) * 2
            if 0 <= src_y < 240:
                emit[y, x] += emit[src_y, x] * (0.55 * (1.0 - depth * 0.7))
            # Subtle glowing water-lily / rune-shimmer flecks on the waterline
            if y in (242, 248, 255) and (abs(x - 82) <= 10 or abs(x - 398) <= 10) and (x + y) % 5 == 0:
                is_right = x > 240
                rcol = GILT[6] if is_right else TEAL_2
                px[x, y] = rgba(rcol)
                gx[x, y] = rgba(rcol)

    save_2x(im, MENU_DIR, "MenuRuinsClose.png")
    save_2x(gl, MENU_DIR, "MenuRuinsClose_Glow.png")
    encode_normal_map(nx, ny, nz, hf, water, bevel_strength=0.60).save(os.path.join(FX_DIR, "MenuRuinsClose_Normal.png"))
    build_multiscale_lightmap(emit).save(os.path.join(FX_DIR, "MenuRuinsClose_Light.png"))


# ---------------------------------------------------------------------------
# 5. MenuRuinsMote.png (8x24 1x -> 16x48 2x: 3 frames of 8x8 1x bioluminescent spores)
# ---------------------------------------------------------------------------
def make_ruins_mote():
    im = Image.new("RGBA", (8, 24), (0, 0, 0, 0))
    px = im.load()
    # Frame 0: crisp diamond rune-spore; Frame 1: glowing cross; Frame 2: small orb
    patterns = [
        [(3, 2, TEAL_2), (4, 2, TEAL_2), (2, 3, TEAL_2), (3, 3, STEAM[3]), (4, 3, CYAN_HI), (5, 3, TEAL_2),
         (2, 4, TEAL_1), (3, 4, CYAN_HI), (4, 4, CYAN_HI), (5, 4, TEAL_1), (3, 5, TEAL_1), (4, 5, TEAL_1)],
        [(3, 1, SKY_BLUE), (3, 2, CYAN_HI), (1, 3, SKY_BLUE), (2, 3, CYAN_HI), (3, 3, STEAM[3]), (4, 3, CYAN_HI), (5, 3, SKY_BLUE),
         (3, 4, CYAN_HI), (3, 5, SKY_BLUE)],
        [(3, 3, STEAM[3]), (4, 3, CYAN_HI), (3, 4, CYAN_HI), (4, 4, TEAL_2)],
    ]
    for f, pts in enumerate(patterns):
        oy = f * 8
        for x, y, col in pts:
            px[x, oy + y] = rgba(col)
    save_2x(im, MENU_DIR, "MenuRuinsMote.png")


def main():
    for old_fn in OLD_MENU_FILES:
        old_p = os.path.join(MENU_DIR, old_fn)
        if os.path.exists(old_p):
            os.remove(old_p)
            print(f"removed old Content/Menu/{old_fn}")

    make_sun_moon_and_cursor_halo()
    make_ruins_far()
    make_ruins_mid()
    make_ruins_close()
    make_ruins_mote()


if __name__ == "__main__":
    main()
