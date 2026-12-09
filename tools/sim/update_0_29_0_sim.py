"""D5 proofs for Cogpunk 0.29.0. Run from the repo root:

    python -P tools/sim/update_0_29_0_sim.py [--only cactus|rat]

1. The Metal Cactus after Mechactus (MetalCactusDetonation): the cactus from its own tile sheet heats, shakes and blows
   (ExplodeTick), its pieces fly (the real gores, vanilla gore gravity), and the cloud and its light are a port of
   art/effects/CactusBlast.fx (both techniques, cell for cell on the 2 px grid; the shader itself was rendered through
   tModLoader's FNA to check MojoShader draws it the same); the dust settles from ClearStart and the Mechactus Core (its real
   sprite, bobbing a whole art pixel like every artifact on the ground) floats where the cactus stood from RevealTick, the rays
   breaking out round it. Every tick constant comes from the C#. Left out: the artifact's own aura filter, lighting, sound.
   Writes docs/media/2026-12-09_mechactus-cactus-reveal.gif.
2. The rat thief of Loot Stolen (RatThief): run A, he digs out of the floor beside the bait chest (EmergeTicks, cut off at
   the floor line), sneaks to it (SneakSpeed), rummages, is hit, swears under his grawlix bubble (SwearTicks), digs away
   (DigTicks) and leaves 5 Platinum Coins; run B, nobody hits him, and at StealTicks he lifts the chest's most valuable item
   over his head and digs away with it (the wait shown 4x faster). The player is drawn faint: invisible.
   Writes docs/media/2026-12-09_quest-rat-thief.gif.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif as BaseGif, polished_player, TPF  # noqa: E402


class Gif(BaseGif):
    def save(self, path):
        pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in self.frames]
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
        print("%s: %d frames, %.1f s, %.2f MB" % (path, len(self.frames), len(self.frames) * TPF / 60, os.path.getsize(path) / 1e6))


FONT = "C:/Windows/Fonts/consolab.ttf" if os.path.exists("C:/Windows/Fonts/consolab.ttf") else "C:/Windows/Fonts/arial.ttf"
CD = consts("Content/Secrets/MetalCactus/MetalCactusDetonation.cs", "Content/Secrets/MetalCactus/MetalCactusTile.cs")
RT = consts("Content/Secrets/RatThief/RatThief.cs")
RQ = consts("Content/Secrets/RatThief/RatQuestSystem.cs")


def load(p):
    return Image.open(p).convert("RGBA")


def frac(v):
    return v - math.floor(v)


def sat(v):
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def lerp(a, b, t):
    return a + (b - a) * t


def step(edge, v):
    return 1.0 if v >= edge else 0.0


def add_onto(img, x0, y0, w, h, rgb):
    """Additive blend of one colour (0..1 floats) over a rectangle (BlendState.Additive with alpha 1)."""
    px = img.load()
    for y in range(max(0, y0), min(img.height, y0 + h)):
        for x in range(max(0, x0), min(img.width, x0 + w)):
            r, g, b, a = px[x, y]
            px[x, y] = (min(255, r + int(rgb[0] * 255)), min(255, g + int(rgb[1] * 255)), min(255, b + int(rgb[2] * 255)), a)


def fill(img, x0, y0, w, h, rgb):
    px = img.load()
    c = (int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255), 255)
    for y in range(max(0, y0), min(img.height, y0 + h)):
        for x in range(max(0, x0), min(img.width, x0 + w)):
            px[x, y] = c


# ===================================================================================================================
# CactusBlast.fx, ported
# ===================================================================================================================

def hsh(x, y):
    return frac(math.sin(x * 12.9898 + y * 78.233) * 43758.5453)


def noise(x, y):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = hsh(ix, iy), hsh(ix + 1, iy), hsh(ix, iy + 1), hsh(ix + 1, iy + 1)
    return lerp(lerp(a, b, ux), lerp(c, d, ux), uy)


def fbm(x, y):
    return noise(x, y) * 0.55 + noise(x * 2.03 + 17.1, y * 2.03 + 17.1) * 0.30 + noise(x * 4.10 + 41.7, y * 4.10 + 41.7) * 0.15


def grow(t, k):
    return 1.0 - math.exp(-t * k)


def body(cx, cy, t):
    rise = 22.0 + 92.0 * grow(t, 0.75)
    cap_r = 44.0 + 62.0 * grow(t, 1.4)
    cap = math.hypot(cx / (cap_r * 1.15), (cy + rise) / (cap_r * 0.85))
    stem_r = 16.0 + 12.0 * grow(t, 2.0)
    sy = min(0.0, max(-rise, cy))
    stem = math.hypot(cx, cy - sy) / stem_r
    skirt = math.hypot(cx / (36.0 + 140.0 * grow(t, 2.4)), (cy + 6.0) / (12.0 + 18.0 * grow(t, 1.8)))
    fire = math.hypot(cx, cy + 24.0) / (12.0 + 64.0 * grow(t, 10.0))
    return sat(1.0 - min(cap, stem, skirt, fire))


def density(cx, cy, t, seed, b):
    n = fbm(cx / 26.0 + seed, cy / 26.0 + seed * 0.7 + t * 0.45)
    m = noise(cx / 11.0 - t * 0.6 + seed * 2.0, cy / 11.0 - t * 1.1 + seed * 2.0)
    return b * (0.62 + 0.75 * n) - 0.18 * m


def coarse(cx, cy, t, seed):
    return body(cx, cy, t) * (0.62 + 0.75 * noise(cx / 26.0 + seed, cy / 26.0 + seed * 0.7 + t * 0.45))


S = [(0.204, 0.149, 0.118), (0.408, 0.329, 0.251), (0.596, 0.518, 0.408), (0.769, 0.706, 0.588), (0.894, 0.855, 0.753),
     (0.980, 0.965, 0.902)]
FIRE = [(0.639, 0.188, 0.102), (0.761, 0.173, 0.439), (0.925, 0.443, 0.157), (1.0, 0.780, 0.353), (1.0, 1.0, 1.0)]


def smoke_cell(px_, py_, ox, oy, t, clear, light, core_lift, seed):
    """SmokePS for the cell whose centre is (px_, py_) in quad px: None (empty) or an (r, g, b) in 0..1."""
    cx, cy = px_ - ox, py_ - oy
    b = body(cx, cy, t)
    if b < 0.2:
        return None                                       # Body * 1.37 can't reach the lowest threshold (0.30)
    dc = math.hypot(cx, cy + core_lift)
    open_ = sat((dc - (clear * 170.0 - 26.0)) / 26.0)
    keep = open_ * (1.0 - clear * clear * 0.6)
    if keep <= 0.0:
        return None
    dens = density(cx, cy, t, seed, b) * keep
    thr = 0.30 + 0.85 * clear * clear
    if dens < thr:
        return None
    toward = coarse(cx - 6.0, cy - 6.0, t, seed) * keep
    cellx, celly = math.floor(px_ / 2.0), math.floor(py_ / 2.0)
    bx, by = frac(cellx * 0.5) * 2.0, frac(celly * 0.5) * 2.0
    bayer = (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0
    jitter = (bayer - 0.375) * 0.08
    lit = coarse(cx, cy, t, seed) * keep - toward
    v = sat(0.46 + lit * 1.6 - cy / 520.0 - 0.18 * sat(1.0 - t / 1.6) + jitter)
    dust = S[1]
    for edge, col in ((0.25, S[2]), (0.42, S[3]), (0.60, S[4]), (0.78, S[5])):
        if v >= edge:
            dust = col
    if dens - thr <= 0.07:
        dust = S[2] if lit >= 0.0 else S[0]
    dust = (dust[0] * light[0], dust[1] * light[1], dust[2] * light[2])
    fd = math.hypot(cx, cy + 24.0) / (10.0 + 70.0 * grow(t, 10.0))
    n2 = noise(cx / 9.0 + seed * 3.0, cy / 9.0 - t * 2.0)
    heat = (sat(1.0 - fd) * 1.3 + (n2 - 0.5) * 0.4 + jitter) * sat(1.0 - t / 0.85)
    if heat < 0.20:
        return dust
    fire = FIRE[0]
    for edge, col in ((0.33, FIRE[1]), (0.50, FIRE[2]), (0.70, FIRE[3]), (0.90, FIRE[4])):
        if heat >= edge:
            fire = col
    return fire


def glow_cell(px_, py_, ox, oy, t, reveal, core_lift, calm=0.0):
    cx, cy = px_ - ox, py_ - oy
    k = 1.0 - calm * 0.6
    flash = sat(1.0 - t / 0.2) * sat(1.0 - math.hypot(cx, cy + 24.0) / 120.0) * k
    rr = 12.0 + 168.0 * (sat(t / 0.45) + 0.0001) ** 0.6
    ring = (1.0 if abs(math.hypot(cx, cy + 12.0) - rr) <= 3.0 else 0.0) * sat(1.0 - t / 0.45) * k
    rx, ry = cx, cy + core_lift
    rd = math.hypot(rx, ry)
    sector = (math.atan2(ry, rx) / 6.2831853 + 0.5) * 10.0 + t * 0.04
    ray = (1.0 if frac(sector) <= 0.32 else 0.0) * sat(1.0 - rd / 150.0) * (1.0 if rd >= 14.0 else 0.0)
    halo = sat(1.0 - rd / 46.0)
    shimmer = 0.85 + 0.15 * math.sin(t * 5.0 + rd * 0.08) * (1.0 - calm)
    rev = (ray * 0.55 + halo * 0.6) * reveal * shimmer
    v = math.floor(sat(flash + ring * 0.9 + rev) * 6.0 + 0.5) / 6.0
    if v <= 0.0:
        return None
    odd = 1.0 if frac(math.floor(sector) * 0.5) >= 0.5 else 0.0
    gold, jade = (0.965, 0.906, 0.631), (0.482, 0.851, 0.655)
    w = odd * (1.0 if ray > 0.001 else 0.0)
    col = tuple(lerp(gold[i], jade[i], w) for i in range(3))
    f = sat((flash + ring) * 4.0)
    col = tuple(lerp(col[i], (1.0, 0.839, 0.839)[i], f) for i in range(3))
    return (col[0] * v, col[1] * v, col[2] * v)


# ===================================================================================================================
# 1. The cactus
# ===================================================================================================================

def cactus_scene(out_path):
    W, H, G = 440, 330, 292                              # canvas, ground line (game px)
    FOOT = 220                                           # the cactus's foot, its middle
    tile = load("Content/Secrets/MetalCactus/MetalCactusTile.png")
    core = load("Content/Bosses/Mechactus/Items/MechactusCore.png")
    gore_imgs = {n: load("Content/Secrets/MetalCactus/Gores/MetalCactus_Gore%s.png" % n) for n in ("Crown", "Arm", "Trunk", "Shard")}
    order = ["Crown", "Arm", "Arm", "Trunk", "Trunk", "Shard", "Shard", "Shard"]
    rows, cols = int(CD["Rows"]), int(CD["Columns"])
    occupies = lambda c, r: c == 1 or (c == 0 and r in (2, 3)) or (c == 2 and r in (1, 2, 3))   # MetalCactusTile.Occupies

    bg = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(bg)
    for y0, y1, c in ((0, 70, (144, 168, 208)), (70, 150, (170, 190, 220)), (150, 230, (196, 210, 228))):
        d.rectangle([0, y0, W, y1], fill=c)              # flat sky bands (the GIF's palette stays for the sprites)
    d.polygon([(0, 250), (90, 214), (190, 236), (300, 206), (440, 240), (440, G), (0, G)], fill=(196, 180, 150))
    d.polygon([(0, 270), (130, 248), (250, 262), (360, 244), (440, 258), (440, G), (0, G)], fill=(228, 218, 192))
    d.rectangle([0, G, W, H], fill=(196, 180, 150))
    d.rectangle([0, G, W, G + 1], fill=(250, 246, 230))
    d.rectangle([0, G + 14, W, H], fill=(152, 132, 104))

    rnd = random.Random(29)
    explode, clear_start, clear_ticks = int(CD["ExplodeTick"]), int(CD["ClearStart"]), int(CD["ClearTicks"])
    reveal_tick, glow_ticks, end = int(CD["RevealTick"]), int(CD["RevealGlowTicks"]), int(CD["EndTick"])
    qw, qa, qb, lift = int(CD["QuadHalfWidth"]), int(CD["QuadAbove"]), int(CD["QuadBelow"]), float(CD["CoreLift"])
    gores, sparks = [], []
    gif = Gif(FONT)
    seed = 37 % 97 * 0.37
    total = end + 60
    for tick in range(0, total + 1):
        # the particles move every tick
        if tick == explode:
            for i, n in enumerate(order):
                side = -1 if i % 2 == 0 else 1
                gores.append([FOOT - 8 + rnd.uniform(-12, 12), G - 40 + rnd.uniform(-28, 28), side * rnd.uniform(2.5, 7.0),
                              -rnd.uniform(5.0, 10.0), gore_imgs[n]])
            for i in range(48):
                a = rnd.uniform(0, math.tau)
                s = rnd.uniform(1, 9)
                colour = ((127, 135, 148), (236, 113, 40), (234, 76, 140), (228, 218, 192))[i % 4]
                sparks.append([FOOT + rnd.uniform(-30, 30), G - 40 + rnd.uniform(-30, 30), math.cos(a) * s, math.sin(a) * s - 2,
                               rnd.randint(25, 55), colour, i % 4 in (1, 2)])
        if 0 < tick < explode and rnd.random() < tick / explode * 0.5:
            sparks.append([FOOT + rnd.uniform(-18, 18), G - 78 + rnd.uniform(0, 72), rnd.uniform(-3, 3), rnd.uniform(-4, 1),
                           rnd.randint(12, 24), (236, 113, 40) if rnd.random() < 0.5 else (234, 76, 140), True])
        for g in gores:
            g[3] = min(10.0, g[3] + 0.2)
            g[0] += g[2]
            g[1] += g[3]
            if g[1] + g[4].height >= G:
                g[1] = G - g[4].height
                g[2] *= 0.6
                g[3] = 0.0
        for s in sparks:
            s[2] *= 0.95
            s[3] = s[3] * 0.95 + (0.0 if s[6] else 0.25)
            s[0] += s[2]
            s[1] += s[3]
            s[4] -= 1
        sparks = [s for s in sparks if s[4] > 0 and s[1] < G]
        if tick % TPF:
            continue
        img = bg.copy()
        # the cactus, before it blows: shaking, glowing
        if tick < explode:
            heat = math.floor(min(1.0, tick / explode) * 4.0) / 4.0
            amp = int(heat * 3.0) * 2
            sx = amp * 0.5 if tick // 2 % 2 == 0 else -amp * 0.5
            sy = 0 if tick // 3 % 2 == 0 else -min(2, amp)
            flash = tick > explode - 20 and tick // 3 % 2 == 0
            glow = (1.0, 214 / 255, 214 / 255) if flash else tuple(c / 255 * (0.2 + 0.6 * heat) for c in (236, 113, 40))
            for r in range(rows):
                for c in range(cols):
                    if not occupies(c, r):
                        continue
                    cell = tile.crop((c * 18, r * 18, c * 18 + 16, r * 18 + 16))
                    x, y = int(FOOT - 8 + (c - 1) * 16 + sx), int(G - (rows - r) * 16 + sy)
                    img.alpha_composite(cell, (x, y))
                    if heat > 0:
                        px = cell.load()
                        tgt = img.load()
                        for yy in range(16):
                            for xx in range(16):
                                if px[xx, yy][3] and 0 <= x + xx < W and 0 <= y + yy < H:
                                    q = px[xx, yy]
                                    o = tgt[x + xx, y + yy]
                                    tgt[x + xx, y + yy] = tuple(min(255, o[i] + int(q[i] * glow[i])) for i in range(3)) + (255,)
        # the core, from RevealTick: floating where the cactus stood, bobbing a whole art pixel
        if tick >= reveal_tick:
            bob = 2 if (tick // 60) % 2 else 0
            img.alpha_composite(core, (FOOT - 16, int(G - lift - 16 - bob)))
        for g in gores:
            img.alpha_composite(g[4], (int(g[0]), int(g[1])))
        draw = ImageDraw.Draw(img)
        for s in sparks:
            draw.rectangle([int(s[0]), int(s[1]), int(s[0]) + 1, int(s[1]) + 1], fill=s[5])
        # the cloud and its light, over everything (the shader's two techniques)
        if tick >= explode:
            t = (tick - explode) / 60.0
            clear = sat((tick - clear_start) / clear_ticks)
            rt = tick - reveal_tick
            reveal = 0.0 if rt < 0 or rt > glow_ticks else sat(min(rt / 20.0, (glow_ticks - rt) / 60.0))
            ox, oy = qw, qa
            x0, y0 = FOOT - qw, G - qa
            for cyc in range(0, qa + qb, 2):
                for cxc in range(0, qw * 2, 2):
                    sx_, sy_ = x0 + cxc, y0 + cyc
                    if sx_ < -1 or sy_ < -1 or sx_ >= W or sy_ >= H:
                        continue
                    col = smoke_cell(cxc + 1, cyc + 1, ox, oy, t, clear, (1.0, 1.0, 1.0), lift, seed)
                    if col is not None:
                        fill(img, sx_, sy_, 2, 2, col)
                    if t < 0.45 or reveal > 0.0:
                        g = glow_cell(cxc + 1, cyc + 1, ox, oy, t, reveal, lift)
                        if g is not None:
                            add_onto(img, sx_, sy_, 2, 2, g)
        caption = ("Mechactus is down: the Metal Cactus overheats" if tick < explode else
                   "it blows" if tick < clear_start else
                   "the dust settles..." if tick < reveal_tick + 20 else
                   "...and the Mechactus Core floats where it stood")
        gif.text(img, (8, 6), caption)
        gif.text(img, (W - 120, H - 20), "tick %3d" % tick)
        gif.push(img)
    gif.save(out_path)


# ===================================================================================================================
# 2. The rat thief
# ===================================================================================================================

def coin_stack():
    """Five Platinum Coins in a little stack (palette steam/iron), 2x art."""
    p = Image.new("RGBA", (8, 7), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    for k, y in enumerate((5, 3, 1)):
        x = (0, 1, 0)[k]
        d.rectangle([x, y, x + 6, y + 1], fill=(195, 200, 205))
        d.point([(x + 1, y), (x + 2, y)], fill=(255, 255, 255))
        d.line([x, y + 1, x + 6, y + 1], fill=(127, 135, 148))
    return p.resize((16, 14), Image.NEAREST)


def rat_scene(out_path):
    W, H, FLOOR = 360, 190, 150
    scale = 2
    rat = load("Content/Secrets/RatThief/RatThief.png")
    bub = load("Content/Secrets/RatThief/RatThief_Bubble.png")
    loot = load("Content/Mechanist/Weapons/Hellsparkler.png")
    loot = loot.resize((24, int(loot.height * 24 / loot.width)), Image.NEAREST) if loot.width > 24 else loot
    planks = load("Content/OldBrassTown/Tiles/WeatheredPlankTile.png")
    trunk = load("Content/Furniture/ScrappyTrunkTile.png")
    coins = coin_stack()
    player = polished_player(flip=True)
    cw, ch, gap = int(RT["CellW"]), int(RT["CellH"]), int(RT["Gap"])
    foot_x, head_top = int(RT["FootX"]), int(RT["HeadTop"])
    bw, bh = int(RT["BubbleW"]), int(RT["BubbleH"])
    emerge, dig, steal, swear = int(RT["EmergeTicks"]), int(RT["DigTicks"]), int(RT["StealTicks"]), int(RT["SwearTicks"])
    speed, accel, reach_x = float(RT["SneakSpeed"]), float(RT["SneakAccel"]), float(RT["ReachX"])

    bg = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 0, W, FLOOR], fill=(76, 40, 22))           # a house's plank wall (oak 1), its boards
    for x in range(0, W, 24):
        d.line([x, 0, x, FLOOR], fill=(40, 21, 14))
    for x in range(0, W, 16):                                 # the floor: the planks' top row, then their insides
        bg.alpha_composite(planks.crop((18, 0, 34, 16)), (x, FLOOR))
        for y in range(FLOOR + 16, H, 16):
            bg.alpha_composite(planks.crop((18, 18, 34, 34)), (x, y))
    chest_x = 160                                             # the chest's left edge (a 2 x 2 tile container)
    for (cx, cy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
        bg.alpha_composite(trunk.crop((cx * 18, cy * 18, cx * 18 + 16, cy * 18 + 16)), (chest_x + cx * 16, FLOOR - 32 + cy * 16))
    pl_x = chest_x + 72

    def frame(k):
        return rat.crop((0, k * (ch + gap), cw, k * (ch + gap) + ch))

    gif = Gif(FONT)
    rnd = random.Random(7)

    def draw_rat(img, cx, bottom, k, left, clip=None, item=None, bubble=None):
        cell = frame(k)
        if left:
            cell = cell.transpose(Image.FLIP_LEFT_RIGHT)
        x = int(round(cx - (cw - foot_x if left else foot_x)))
        y = int(round(bottom - ch))
        if clip is not None:
            shown = max(0, min(ch, (int(clip) - y) & ~1))
            if shown <= 0:
                return
            cell = cell.crop((0, 0, cw, shown))
        img.alpha_composite(cell, (x, y))
        if item is not None and (clip is None or y + head_top <= clip):
            img.alpha_composite(item, (int(x + cw / 2 - item.width / 2), int(y + head_top - item.height)))
        if bubble is not None:
            b = bub.crop((0, bubble * (bh + gap), bw, bubble * (bh + gap) + bh))
            bx = x + cw / 2 - bw + 6 if left else x + cw / 2 - 6
            img.alpha_composite(b.transpose(Image.FLIP_LEFT_RIGHT) if left else b, (int(bx), int(y + head_top - bh - 2)))

    def push(img, caption, sub=None):
        big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)     # the captions at full size, after
        gif.text(big, (8, 6), caption)
        if sub:
            gif.text(big, (8, 26), sub)
        gif.push(big)

    def base(dirt, extra=None):
        img = bg.copy()
        faint = player.copy()
        a = faint.split()[3].point(lambda v: v * 0.22)
        faint.putalpha(a)
        img.alpha_composite(faint, (pl_x, FLOOR - player.height))
        if extra:
            extra(img)
        dd = ImageDraw.Draw(img)
        for p in dirt:
            dd.rectangle([int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 1], fill=p[4])
        return img

    for run in ("caught", "stole"):
        spot = chest_x - int(RQ["SpotMin"]) * 16 + 8          # the first spot FindDigSpot tries: SpotMin tiles left of the chest
        goal = chest_x - reach_x - 8                          # RatThief.Sneak: the near side, ReachX away, his half-width
        x, vx = float(spot), 0.0
        dirt = []
        coins_at = None
        tick = 0
        phase, timer, exposed = "emerge", 0, 0
        stolen = None
        hit_tick = 150
        fast = 1
        while True:
            tick += 1
            timer += 1
            if phase in ("sneak", "rummage"):
                exposed += 1
            if phase in ("emerge", "dig", "flee") and timer % 3 == 0:
                for _ in range(2):
                    dirt.append([x + rnd.uniform(-8, 8), FLOOR - 1, rnd.uniform(-1.5, 1.5), -rnd.uniform(1.5, 3.5),
                                 rnd.choice([(146, 86, 42), (110, 60, 30), (180, 116, 60)])])
            for p in dirt:
                p[3] += 0.25
                p[0] += p[2]
                p[1] += p[3]
            dirt = [p for p in dirt if p[1] < FLOOR + 2]
            bottom, clip, k, left, item, bubble = FLOOR, None, 0, False, None, None
            if phase == "emerge":
                u = sat(timer / emerge)
                bottom = FLOOR + RT["Height"] * (1 - u * u * (3 - 2 * u))
                clip, k = FLOOR, int(RT["DigFrame"]) + timer // 6 % 2
                if timer >= emerge:
                    phase, timer = "sneak", 0
            elif phase == "sneak":
                vx = min(speed, vx + accel)
                x += vx
                k = int(RT["SneakFrame"]) + (tick // 6) % int(RT["SneakCount"])
                if x >= goal - 3:
                    x, phase, timer = goal, "rummage", 0
            elif phase == "rummage":
                k = int(RT["RummageFrame"]) + timer // 9 % int(RT["RummageCount"])
                if run == "caught" and exposed >= hit_tick:
                    phase, timer = "swear", 0
                elif run == "stole" and exposed >= steal:
                    stolen = loot
                    phase, timer = "flee", 0
                fast = 4 if run == "stole" and 60 < exposed < steal - 30 else 1
            elif phase == "swear":
                left = False                                   # the hit came from the player, on his right
                k = int(RT["SwearFrame"]) + timer // 6 % int(RT["SwearCount"])
                bubble = (timer // 8) % 4 if timer >= 6 else None
                if timer >= swear:
                    phase, timer = "dig", 0
            elif phase in ("dig", "flee"):
                u = sat(timer / dig)
                bottom = FLOOR + RT["Height"] * u * u * (3 - 2 * u)
                clip = FLOOR
                k = int(RT["CarryFrame"]) + timer // 8 % 2 if phase == "flee" and stolen is not None else int(RT["DigFrame"]) + timer // 6 % 2
                item = stolen if phase == "flee" else None
                if timer >= dig:
                    if phase == "dig":
                        coins_at = (int(x) - 8, FLOOR - 14)
                    phase, timer = "done", 0
            elif phase == "done":
                k = None
                if timer > 50:
                    break
            if tick % (TPF * fast):
                continue

            def extras(img):
                if coins_at:
                    img.alpha_composite(coins, coins_at)

            img = base(dirt, extras)
            if k is not None:
                draw_rat(img, x, bottom, k, left, clip, item, bubble)
            if phase == "swear" and timer < 10:
                dd = ImageDraw.Draw(img)
                dd.line([pl_x + 4, FLOOR - 30, int(x) + 10, FLOOR - 20], fill=(238, 241, 243), width=2)   # the hit
                gif.text(img, (int(x) - 6, FLOOR - 58 - timer), "12", fill=(255, 140, 40))
            if run == "caught":
                cap = ("Loot Stolen: 1 platinum in the chest, every player near it invisible" if phase in ("emerge", "sneak", "rummage")
                       else "hit him: he swears at you..." if phase == "swear"
                       else "...digs away and leaves 5 platinum: quest complete")
            else:
                cap = ("left alone %.1f s (shown 4x)" % (exposed / 60) if fast > 1 else
                       "left alone for 8 s..." if phase in ("emerge", "sneak", "rummage") else
                       "...he takes the chest's most valuable item and digs away")
            push(img, cap, "tick %d" % tick if fast == 1 else None)
    gif.save(out_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=("cactus", "rat"))
    args = ap.parse_args()
    if args.only in (None, "rat"):
        rat_scene("docs/media/2026-12-09_quest-rat-thief.gif")
    if args.only in (None, "cactus"):
        cactus_scene("docs/media/2026-12-09_mechactus-cactus-reveal.gif")


if __name__ == "__main__":
    main()
