"""D5 proofs for the 0.19.0 batch (2026-12-04): the Jade Coin, an artifact, and its secret quest Make a Wish. From the real
sprites and the constants parsed out of the C# files. Pure PIL. Run from the repo root:

    python -P tools/sim/update_0_19_0_sim.py [--only wish,research] [--vanilla FOLDER]

FOLDER holds decompressed vanilla textures (*.bin, the format tools/sim/update_0_18_0_sim.py reads: Coin_3, Tiles_60,
Tiles_61, Tiles_74, Tiles_518, Liquid_3, Item_74, Item_2218, Item_1297, Item_3202); nothing in the repo holds them. Without
it the platinum coin, the pond's plants and the node icons are flat stand-ins.

Writes to docs/media/:
    2026-12-04_secrets-make-a-wish.gif   a Platinum Coin thrown into Coghaven's koi pond at dusk: the server takes it, it rises
              out of the water (RiseTicks) spinning as vanilla's world coins do, gathers jade light (JadeWish.fx re-evaluated:
              the core, the turning rays, the ripples running along the water and the light's reflection under it; the dynamic
              light on the tiles round it, per tile as vanilla lights them), flashes into the Jade Coin (FlashTick), settles,
              and is put out where it hung (Lifetime).
    2026-12-04_research-jade-coin-chain.png  the Artifacts tab with the Jade Coin picked (its record, Jademancy 1, Jademancy 2,
              Green Target; Jademancy 1's tooltip and its costs) and the Secrets tab with Make a Wish and its hint.

A simulation: stand-in lighting (vanilla's per-tile light, roughly), no netcode; the shader re-evaluated in Python.
"""
import argparse
import math
import os
import random
import re
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_16_0_sim as U  # noqa: E402  (the 0.16 sim's readers and drawing helpers)
import update_0_18_0_sim as S18  # noqa: E402  (the vanilla texture reader)

OUT = "docs/media/"
TPF = 3
EMERALD = [(8, 34, 22), (12, 70, 42), (20, 110, 62), (38, 160, 80), (78, 212, 106), (140, 238, 128), (200, 250, 160)]
IVORY4 = (228, 218, 192)


def vanilla(name):
    return S18.vanilla(name)


# ---------------------------------------------------------------------------------------------------------------------
# JadeWish.fx, re-evaluated (art/effects/JadeWish.fx: the same steps, the same numbers)
# ---------------------------------------------------------------------------------------------------------------------
def core(qx, qy, glow_u, time, calm):
    radius = 5.0 + 19.0 * glow_u
    breath = 1.0 + 0.06 * math.sin(time * 5.0) * (1.0 - calm)
    t = math.hypot(qx, qy) / (radius * breath)
    if t < 0.4:
        return 0.95, 1.0
    strength = 0.4 + 0.6 * glow_u
    if t < 0.7:
        return 0.6 * strength, 0.0
    if t < 1.0:
        return 0.32 * strength, 0.0
    if t < 1.35:
        return 0.12 * glow_u, 0.0
    if t < 1.6 and math.fmod(math.floor(qx / 2.0) + math.floor(qy / 2.0), 2.0) == 0.0:
        return 0.12 * glow_u, 0.0                                  # the halo's rim, dithered
    return 0.0, 0.0


def wish_glow(px, py, u):
    """(glow banded in eighths, pale 0/1) at p px from the coin; u: the uniforms."""
    time, quad, glow_u, rays_u, flash, surface, calm = (u[k] for k in ("time", "quad", "glow", "rays", "flash", "surface", "calm"))
    r = math.hypot(px, py)
    g, pale = core(px, py, glow_u, time, calm)
    if rays_u > 0.0:
        s = math.atan2(py, px) / (2 * math.pi) * 8.0 + time * 0.15 * (1.0 - 0.5 * calm)
        ray = math.floor(s + 0.5)
        off = (s - ray) * 2 * math.pi / 8.0
        length = (1.0 if math.fmod(abs(ray), 2.0) < 1.0 else 0.6) * (8.0 + 66.0 * rays_u)
        start = 6.0 + 6.0 * glow_u
        if start <= r <= length:
            half = 2.6 + (0.6 - 2.6) * (r / length)
            if abs(r * math.sin(off)) <= half:
                k = (r - start) / max(length - start, 1.0)
                g = max(g, (0.7 if k < 0.35 else (0.42 if k < 0.7 else 0.2)) * min(1.0, 0.3 + rays_u))
    depth = py - surface
    if 0.0 <= depth <= 3.0:
        reach = quad * 0.5 - 8.0
        for i in range(3):
            run = (time * 0.45 * (1.0 - 0.6 * calm) + i / 3.0) % 1.0
            if abs(abs(px) - run * reach) < 5.0:
                g = max(g, 0.45 * (1.0 - run) * (0.3 + 0.7 * glow_u))
    if depth > 1.0 and surface >= 2.0:
        waver = math.sin(depth * 0.5 + time * 3.0) * 2.0 * (1.0 - calm)
        rg = core(px + waver, depth - surface, glow_u, time, calm)[0] * 0.35
        if math.fmod(math.floor(depth / 2.0), 2.0) >= 1.0:
            rg *= 0.5
        g = max(g, rg)
    if flash > 0.0:
        ring = (1.0 - flash) * (quad * 0.5 - 4.0)
        if abs(r - ring) < 3.0:
            g = max(g, 0.9 * flash)
        disc = 20.0 + 48.0 * (1.0 - flash)
        checker = math.fmod(math.floor(px / 2.0) + math.floor(py / 2.0), 2.0) == 0.0
        if r < disc - 4.0 or (r < disc and checker):
            g = max(g, 0.9 * flash * flash)
            pale = max(pale, 1.0 if flash >= 0.5 else 0.0)
    if g <= 0.0:
        return 0.0, 0.0
    return math.floor(g * 8.0 + 0.5) / 8.0, pale


def draw_quad(img, cx, cy, u, tint, core_rgb):
    """The shader quad, additively, round (cx, cy) (screen px, even): one value per 2 x 2 cell, as the shader's grid."""
    q = int(u["quad"])
    left, top = cx - q // 2, cy - q // 2
    px = img.load()
    for qy in range(0, q, 2):
        py = math.floor((qy + 0.5 - q / 2) / 2.0) * 2.0 + 1.0
        for qx in range(0, q, 2):
            pxx = math.floor((qx + 0.5 - q / 2) / 2.0) * 2.0 + 1.0
            g, pale = wish_glow(pxx, py, u)
            if g <= 0.0:
                continue
            col = core_rgb if pale >= 1.0 else tint
            for oy in (0, 1):
                for ox in (0, 1):
                    x, y = left + qx + ox, top + qy + oy
                    if 0 <= x < img.width and 0 <= y < img.height:
                        c = px[x, y]
                        px[x, y] = (min(255, int(c[0] + col[0] * g)), min(255, int(c[1] + col[1] * g)),
                                    min(255, int(c[2] + col[2] * g)), 255)


# ---------------------------------------------------------------------------------------------------------------------
# The koi pond at dusk (CoghavenPass.Pond: PondLeft..PondRight, PondDepth rows of water; its 0.18.0 jungle look)
# ---------------------------------------------------------------------------------------------------------------------
AIR_ROWS = 8


def pond_layers(cols, depth):
    """(sky, tiles, water, front) layers in game px: the garden's flagstone either side, the lining, the jungle grass floor,
    jungle plants and lily pads (CoghavenPond.Decorate's odds, a fixed seed)."""
    flag = U.load("Content/Coghaven/Tiles/PalaceFlagstoneTile.png")
    top_f, inner_f = flag.crop((18, 0, 34, 16)), flag.crop((18, 18, 34, 34))
    W, H = (cols + 2) * 16, (AIR_ROWS + depth + 2) * 16
    surface = AIR_ROWS * 16
    sky = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(sky)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(34 + 50 * t), int(30 + 40 * t), int(78 + 50 * t), 255))   # dusk
    tiles = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for c in (0, cols + 1):                                         # the garden and the pond's lining
        tiles.alpha_composite(top_f, (c * 16, surface))
        for r in range(1, depth + 2):
            tiles.alpha_composite(inner_f, (c * 16, surface + r * 16))
    floor_y = surface + depth * 16
    grass = vanilla("Tiles_60")
    for c in range(1, cols + 1):
        x = c * 16
        if grass is not None:
            tiles.alpha_composite(grass.crop((18, 0, 34, 16)), (x, floor_y))
        else:
            ImageDraw.Draw(tiles).rectangle([x, floor_y, x + 15, floor_y + 15], fill=(60, 150, 60, 255))
        tiles.alpha_composite(inner_f, (x, floor_y + 16))
    rnd = random.Random(4)
    plants, tall, pads = vanilla("Tiles_61"), vanilla("Tiles_74"), vanilla("Tiles_518")
    for c in range(1, cols + 1):
        x = c * 16
        if rnd.random() < 0.5:
            if rnd.random() < 1 / 3 and tall is not None:
                f = rnd.randrange(tall.width // 18)
                tiles.alpha_composite(tall.crop((f * 18, 0, f * 18 + 16, 34)), (x, floor_y - 32))
            elif plants is not None:
                f = rnd.randrange(plants.width // 18)
                tiles.alpha_composite(plants.crop((f * 18, 0, f * 18 + 16, 22)), (x, floor_y - 20))
    jungle_water = (40, 128, 96)
    tex = vanilla("Liquid_3")
    if tex is not None:
        p = tex.load()
        cs = [p[x, y] for x in range(tex.width) for y in range(tex.height) if p[x, y][3] > 200]
        if cs:
            jungle_water = tuple(sum(c[k] for c in cs) // len(cs) for k in range(3))
    water = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(water)
    wd.rectangle([16, surface + 3, (cols + 1) * 16 - 1, floor_y - 1], fill=jungle_water + (150,))
    wd.rectangle([16, surface + 3, (cols + 1) * 16 - 1, surface + 4], fill=tuple(min(255, v + 60) for v in jungle_water) + (200,))
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if pads is not None:
        placed = []
        for c in range(1, cols + 1):
            if c in (7, 8):
                continue                                           # the coin's way out kept clear
            if rnd.random() < 0.5 and sum(1 for q in placed if abs(q - c) <= 5) <= 3:
                f = rnd.randrange(3) if rnd.random() < 0.5 else 3 + rnd.randrange(12)
                front.alpha_composite(pads.crop((f * 18, 36, f * 18 + 16, 52)), (c * 16, surface - 13))
                placed.append(c)
    return sky, tiles, water, front, surface, jungle_water


def light_layer(layer, lights, ambient=0.45, decay=0.88):
    """Vanilla-ish per-tile light: each 16 x 16 tile multiplied by ambient + the lights (rgb x intensity x decay^tiles)."""
    out = layer.copy()
    px = out.load()
    W, H = out.size
    for ty in range(H // 16):
        for tx in range(W // 16):
            cx, cy = tx * 16 + 8, ty * 16 + 8
            mul = [ambient, ambient, ambient]
            for (lx, ly), rgb in lights:
                dist = math.hypot(cx - lx, cy - ly) / 16.0
                f = decay ** dist
                for k in range(3):
                    mul[k] += rgb[k] * f
            mul = [min(1.0, m) for m in mul]
            for y in range(ty * 16, ty * 16 + 16):
                for x in range(tx * 16, tx * 16 + 16):
                    c = px[x, y]
                    if c[3]:
                        px[x, y] = (int(c[0] * mul[0]), int(c[1] * mul[1]), int(c[2] * mul[2]), c[3])
    return out


def light_at(lights, x, y, ambient=0.45, decay=0.88):
    mul = [ambient] * 3
    for (lx, ly), rgb in lights:
        f = decay ** (math.hypot(x - lx, y - ly) / 16.0)
        for k in range(3):
            mul[k] += rgb[k] * f
    return [min(1.0, m) for m in mul]


def sprite_lit(sprite, mul):
    out = sprite.copy()
    p = out.load()
    for y in range(out.height):
        for x in range(out.width):
            c = p[x, y]
            if c[3]:
                p[x, y] = (int(c[0] * mul[0]), int(c[1] * mul[1]), int(c[2] * mul[2]), c[3])
    return out


def add_sprite(img, sprite, x, y, rgb, a):
    """A colour x alpha-0 draw (vanilla's additive look): the sprite's own colour times rgb, added."""
    sp, ip = sprite.load(), img.load()
    for yy in range(sprite.height):
        for xx in range(sprite.width):
            c = sp[xx, yy]
            if c[3] < 128:
                continue
            X, Y = x + xx, y + yy
            if 0 <= X < img.width and 0 <= Y < img.height:
                d = ip[X, Y]
                ip[X, Y] = tuple(min(255, int(d[k] + c[k] * rgb[k] / 255 * a)) for k in range(3)) + (255,)


def scene_wish(font, small):
    C = U.consts("Content/Coghaven/MakeAWish.cs")
    depth = int(U.consts("Content/Coghaven/Generation/CoghavenPass.cs")["PondDepth"])
    B = U.ints("Content/Coghaven/Generation/CoghavenBlueprints.cs")
    cols = B["PondRight"] - B["PondLeft"] + 1
    rise, flash_tick, flash_ticks, life = int(C["RiseTicks"]), int(C["FlashTick"]), int(C["FlashTicks"]), int(C["Lifetime"])
    quad, height = int(C["Quad"]), C["RiseHeight"]
    frames_n, frame_ticks = int(C["CoinFrames"]), C["CoinFrameTicks"]
    sky, tiles, water, front, surface, jungle_water = pond_layers(cols, depth)
    W, H = sky.size
    jade_coin = U.load("Content/Research/Summons/JadeCoin.png")
    coin_sheet = vanilla("Coin_3")
    if coin_sheet is not None:
        fh = coin_sheet.height // frames_n
        coin_frames = [coin_sheet.crop((0, f * fh, coin_sheet.width, f * fh + fh)) for f in range(frames_n)]
    else:                                                          # a stand-in: a flat disc narrowing as it turns
        coin_frames = []
        for f in range(frames_n):
            im = Image.new("RGBA", (14, 18), (0, 0, 0, 0))
            w = max(1, int(6 * abs(math.cos(f / frames_n * math.pi))))
            ImageDraw.Draw(im).ellipse([7 - w, 2, 7 + w, 15], fill=(200, 205, 220, 255))
            coin_frames.append(im)
    cx = (1 + cols // 2) * 16                                      # the pond's middle (an even px)
    start_y = surface + 14                                         # taken just under the top (the server looks every CheckTicks)
    jade = [v / 255 for v in EMERALD[4]]
    rnd = random.Random(19)
    particles = []                                                 # [x, y, vx, vy, life, colour, gravity]

    def charge_of(t):
        if t < rise or t >= flash_tick:
            return 0.0
        v = (t - rise) / (flash_tick - rise)
        return v * v * (3 - 2 * v)

    def flash_of(t):
        return 0.0 if t < flash_tick else max(0.0, min(1.0, 1 - (t - flash_tick) / flash_ticks))

    pre, hold = 26, 30
    spin = 0.0
    out_frames = []
    for tick in range(-pre, life + hold):
        t = max(0, min(life, tick))
        lights = []
        coin_pos, coin_img, overlay, caption = None, None, 0.0, ""
        u = None
        if tick < 0:                                               # the throw: an arc from the garden into the water
            k = tick + pre
            fly = 14
            if k < fly:
                s = k / fly
                coin_pos = (int(-8 + (cx + 8) * s), int(surface - 70 + 140 * s * s - 40 * s))
            else:
                coin_pos = (cx, min(start_y, surface - 70 + 140 - 40 + int((k - fly) * 2.2)))
            if k == fly:
                for _ in range(10):
                    particles.append([cx + rnd.uniform(-8, 8), surface + 2, rnd.uniform(-1.6, 1.6), rnd.uniform(-3.2, -1.2), 22,
                                      tuple(min(255, v + 70) for v in jungle_water), True])
            coin_img = coin_frames[(k // int(frame_ticks)) % frames_n]
            caption = "a Platinum Coin thrown into Coghaven's koi pond (the server looks every %d ticks)" % int(C["CheckTicks"])
        else:
            charge, flash = charge_of(t), flash_of(t)
            if t < rise:
                v = t / rise
                v = 1 - (1 - v) ** 3
                y = start_y + (surface - height - start_y) * v
                caption = "the server takes it: it rises out of the water (%d ticks), spinning" % rise
            else:
                y = surface - height + math.sin((t - rise) * 0.07) * 3 * (1.0 if t >= flash_tick else 0.5)
                caption = ("jade light gathers: the core, turning rays, ripples, its reflection; the tiles' light pulses"
                           if t < flash_tick else "the flash: it is the Jade Coin" if t < flash_tick + flash_ticks
                           else "the light settles" if tick < life else "put out where it hung: the Jade Coin (an artifact: it floats)")
            coin_pos = (cx, int(round(y / 2) * 2))
            light = (0.15 if t < rise else 0.2 + 0.9 * charge + 0.1 * math.sin(t * 0.3) * charge if t < flash_tick
                     else 0.45 + 1.15 * flash + 0.06 * math.sin(t * 0.12))
            if tick < life:
                lights = [((cx, coin_pos[1]), [c * light for c in jade]), ((cx, surface + 8), [c * light * 0.5 for c in jade])]
            frame_t = 1.0 + (frame_ticks - 1.0) * (1 - charge * charge)
            if t < flash_tick:
                spin += 1.0 / frame_t
                coin_img = coin_frames[int(spin) % frames_n]
                overlay = charge
            else:
                coin_img = jade_coin
            glow = 0.12 + 0.1 * t / rise if t < rise else 0.22 + 0.78 * charge if t < flash_tick else 0.35
            if tick < life:
                u = {"time": t / 60.0, "quad": quad, "glow": glow, "rays": charge if t < flash_tick else flash, "flash": flash,
                     "surface": surface - coin_pos[1], "calm": 0.0}
            if t == 1 and tick == 1:
                for _ in range(int(C["SplashDust"])):
                    particles.append([cx + rnd.uniform(-10, 10), surface - 2, rnd.uniform(-2, 2), rnd.uniform(-3.5, -1), 24,
                                      tuple(min(255, v + 70) for v in jungle_water), True])
            if charge > 0 and t % int(C["SparkEvery"]) == 0 and tick < life:
                a = rnd.uniform(0, 2 * math.pi)
                dist = C["SparkMaxDistance"] * (0.5 + 0.5 * rnd.random())
                fx, fy = cx + math.cos(a) * dist, coin_pos[1] + math.sin(a) * dist
                sp = 0.06 + 0.04 * charge
                particles.append([fx, fy, (cx - fx) * sp, (coin_pos[1] - fy) * sp, 26, EMERALD[5 + rnd.randrange(2)], False])
            if t == flash_tick and tick == flash_tick:
                n = int(C["FlashSparks"])
                for k in range(n):
                    a = k * 2 * math.pi / n
                    s = rnd.uniform(3, 6)
                    particles.append([cx, coin_pos[1], math.cos(a) * s, math.sin(a) * s, 30, EMERALD[5 + rnd.randrange(2)], False])
            if tick == life:
                for _ in range(int(C["EndSparks"])):
                    particles.append([cx + rnd.uniform(-8, 8), coin_pos[1] + rnd.uniform(-8, 8), rnd.uniform(-1, 1),
                                      rnd.uniform(-1, 1), 20, EMERALD[5], False])
        # the frame: sky, lit tiles and water, light, the coin, the lily pads in front, dust
        if tick % TPF:
            for p in particles:
                p[0] += p[2]
                p[1] += p[3]
                p[3] += 0.18 if p[6] else 0.0
                if not p[6]:
                    p[2] *= 0.94
                    p[3] *= 0.94
                p[4] -= 1
            particles[:] = [p for p in particles if p[4] > 0]
            continue
        img = sky.copy()
        img.alpha_composite(light_layer(tiles, lights))
        img.alpha_composite(light_layer(water, lights))
        if u is not None:
            draw_quad(img, cx, coin_pos[1], u, EMERALD[4], EMERALD[6])
        if coin_img is not None:
            mul = light_at(lights, coin_pos[0], coin_pos[1])
            if coin_img is jade_coin:
                sprite = coin_img
            else:
                white = min(1.0, 0.3 + overlay) if tick >= 0 else 0.0
                sprite = sprite_lit(coin_img, [m + (1 - m) * white for m in mul])
            x0, y0 = coin_pos[0] - sprite.width // 2, coin_pos[1] - sprite.height // 2
            img.alpha_composite(sprite, (x0, y0))
            if overlay > 0:
                add_sprite(img, coin_img, x0, y0, EMERALD[4], 0.85 * overlay)
            if tick >= 0 and coin_img is jade_coin and flash_of(t) > 0:
                add_sprite(img, coin_img, x0, y0, EMERALD[6], flash_of(t))
        img.alpha_composite(light_layer(front, lights))
        d = ImageDraw.Draw(img)
        for p in particles:
            d.rectangle([int(p[0]) // 2 * 2, int(p[1]) // 2 * 2, int(p[0]) // 2 * 2 + 1, int(p[1]) // 2 * 2 + 1], fill=p[5] + (255,))
        for p in particles:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.18 if p[6] else 0.0
            if not p[6]:
                p[2] *= 0.94
                p[3] *= 0.94
            p[4] -= 1
        particles[:] = [p for p in particles if p[4] > 0]
        big = img.resize((W * 2, H * 2), Image.NEAREST)
        canvas = Image.new("RGBA", (W * 2, H * 2 + 34), (16, 16, 24, 255))
        canvas.alpha_composite(big, (0, 34))
        U.text(canvas, (6, 3), "Make a Wish", font, (140, 238, 128))
        U.text(canvas, (6, 19), caption, small, (238, 241, 243))
        U.text(canvas, (W * 2 - 96, 3), "tick %d / %d" % (max(0, tick), life) if tick >= 0 else "the throw", small, (190, 190, 200))
        out_frames.append(canvas.convert("RGB"))
    path = OUT + "2026-12-04_secrets-make-a-wish.gif"
    out_frames[0].save(path, save_all=True, append_images=out_frames[1:], duration=int(1000 * TPF / 60), loop=0, optimize=True)
    print("wrote", path, len(out_frames), "frames", os.path.getsize(path) // 1024, "KB")


# ---------------------------------------------------------------------------------------------------------------------
# The research window: the Jade Coin's chain and Make a Wish
# ---------------------------------------------------------------------------------------------------------------------
def node_text(name):
    text = U.source("Localization/en-US_Mods.Cogpunk.hjson")
    m = re.search(r"\n\t\t" + name + r": \{\n\t\t\tDisplayName: (.*)\n\t\t\tDescription: (.*)\n", text)
    return m.group(1).strip(), m.group(2).strip()


def cost_text(key, count):
    text = U.source("Localization/en-US_Mods.Cogpunk.hjson")
    m = re.search(r"\n\t\t" + key + r': "(.*)"\n', text)
    return m.group(1).replace("{0}", str(count)).replace("{$ItemName.LifeCrystal}", "Life Crystal")


def frame_tab(d, img, W, small, font, selected):
    d.rectangle([10, 10, W - 10, img.height - 10], fill=(24, 20, 40, 255), outline=(201, 160, 64, 255), width=3)
    U.text(img, (W // 2 - 70, 18), "Ancient Research", font, (223, 185, 78))
    x = 22
    for name in ("Ancient Research", "Mechanist", "Secrets", "Artifacts"):
        tw = 10 + int(d.textlength(name, font=small))
        sel = name == selected
        d.rectangle([x, 44, x + tw, 60], fill=(48, 40, 64, 255), outline=(223, 185, 78, 255) if sel else (90, 84, 110, 255))
        U.text(img, (x + 5, 46), name, small, (223, 185, 78) if sel else (190, 190, 200))
        x += tw + 6


def icon_into(img, icon, x, y, size=32):
    if icon is None:
        return
    ic = icon.copy()
    ic.thumbnail((size, size), Image.NEAREST)
    img.alpha_composite(ic, (x - ic.width // 2, y - ic.height // 2))


def tooltip(img, d, x, y, lines, small, width):
    h = 8 + 15 * len(lines)
    d.rectangle([x, y, x + width, y + h], fill=(18, 16, 30, 240), outline=(90, 84, 110, 255))
    for k, line in enumerate(lines):
        U.text(img, (x + 6, y + 4 + k * 15), line, small, (223, 185, 78) if k == 0 else (220, 220, 230))


def scene_research(font, small):
    frames = U.load("Content/Research/UI/ResearchNode.png")
    node = [frames.crop((0, s * 58, 56, s * 58 + 56)) for s in range(3)]   # locked, available, researched
    glaives = U.load("Content/Bosses/Jadey/Weapons/JadeCursedGlaives.png")
    star = U.load("Content/OldBrassTown/Accessories/StarOfHonor.png")
    coin = U.load("Content/Research/Summons/JadeCoin.png")
    R = U.consts("Content/Research/ResearchNodes.cs")
    W, H = 640, 600
    img = Image.new("RGBA", (W * 2 + 10, H), (12, 12, 20, 255))
    # the Artifacts tab, the coin picked
    left = Image.new("RGBA", (W, H), (12, 12, 20, 255))
    d = ImageDraw.Draw(left)
    frame_tab(d, left, W, small, font, "Artifacts")
    field = (20, 66, W - 20 - 88, H - 20)
    rnd = random.Random(3)
    for _ in range(90):
        d.point((rnd.randrange(field[0], field[2]), rnd.randrange(field[1], field[3])), fill=(200, 200, 230, 255))
    px0 = W - 20 - 88
    d.rectangle([px0, field[1], W - 20, field[3]], fill=(21, 34, 30, 255))
    d.line([px0, field[1], px0, field[3]], fill=(62, 97, 79, 255), width=2)
    for k, (icon, picked) in enumerate(((glaives, False), (star, False), (coin, True))):
        y0 = field[1] + 10 + k * 62
        d.rectangle([px0 + 17, y0, px0 + 17 + 54, y0 + 54], fill=(126, 230, 160, 255) if picked else (62, 97, 79, 255))
        d.rectangle([px0 + 19, y0 + 2, px0 + 17 + 52, y0 + 52], fill=(15, 25, 22, 255))
        icon_into(left, icon, px0 + 17 + 27, y0 + 27)
    cx, origin, step = (field[0] + field[2]) // 2, field[3] - 64, 108
    chain = [("record", 2, coin, "Jade Coin"),
             ("Jademancy1", 1, vanilla("Item_2218"), node_text("Jademancy1")[0] + " (10 Jade + a bug critter)"),
             ("Jademancy2", 0, vanilla("Item_1297"), node_text("Jademancy2")[0] + " (20 Jade + a Life Crystal)"),
             ("GreenTarget", 0, vanilla("Item_3202"), node_text("GreenTarget")[0] + " (1 knowledge point)")]
    centres = [(cx, origin - row * step) for row in range(len(chain))]
    for i, (a, b) in enumerate(zip(centres, centres[1:])):
        d.line([a[0], a[1] - 30, b[0], b[1] + 30], fill=(21, 22, 28, 255), width=5)
        d.line([a[0], a[1] - 30, b[0], b[1] + 30], fill=(223, 185, 78, 255) if i == 0 else (127, 135, 148, 255), width=2)
    for k, ((name, state, icon, label), (x0, y0)) in enumerate(zip(chain, centres)):
        left.alpha_composite(node[state], (x0 - 28, y0 - 28))
        icon_into(left, icon, x0, y0)
        lx = x0 - 36 - int(d.textlength(label, font=small)) if k == 0 else x0 + 36    # the record's name on its left
        U.text(left, (lx, y0 - 8), label, small, (238, 241, 243))
    title, desc = node_text("Jademancy1")
    takes = "Takes: " + cost_text("Jade", int(R["Jademancy1Jade"])) + ", " + cost_text("BugCritter", 1)
    lines = [title] + textwrap.wrap(desc, 36) + textwrap.wrap(takes, 36) + ["Needs: Jade Coin"]
    tooltip(left, d, cx + 36, centres[1][1] + 22, lines, small, px0 - cx - 42)
    U.text(left, (22, H - 32), "the Artifacts tab with the Jade Coin picked: its record and its chain (the loong waits for a future node)",
           small, (160, 160, 180))
    img.alpha_composite(left, (0, 0))
    # the Secrets tab: the three quests, Make a Wish's hint
    right = Image.new("RGBA", (W, H), (12, 12, 20, 255))
    d = ImageDraw.Draw(right)
    frame_tab(d, right, W, small, font, "Secrets")
    for _ in range(90):
        d.point((rnd.randrange(20, W - 20), rnd.randrange(66, H - 20)), fill=(200, 200, 230, 255))
    icons = [U.load("Content/Secrets/MetalCactus/MetalCactusIcon.png"), U.load("Content/Secrets/Wanted/WantedPosterIcon.png"),
             vanilla("Item_74")]
    names = [node_text("ThatsPunk")[0], node_text("TrioParadaDura")[0], node_text("MakeAWish")[0]]
    y0 = H // 2 - 40
    for k in range(3):
        x0 = W // 2 + (k - 1) * 116
        right.alpha_composite(node[2], (x0 - 28, y0 - 28))
        icon_into(right, icons[k], x0, y0)
        U.text(right, (x0 - int(d.textlength(names[k], font=small)) // 2, y0 + 32), names[k], small, (238, 241, 243))
    title, desc = node_text("MakeAWish")
    tooltip(right, d, W // 2 + 116 - 60, y0 + 54, [title, desc, "Secret quest"], small, 170)
    U.text(right, (22, H - 32), "the Secrets tab: Make a Wish, found at the koi pond; its description is the hint", small, (160, 160, 180))
    img.alpha_composite(right, (W + 10, 0))
    path = OUT + "2026-12-04_research-jade-coin-chain.png"
    img.save(path)
    print("wrote", path)


SCENES = {"wish": scene_wish, "research": scene_research}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(SCENES))
    ap.add_argument("--vanilla")
    a = ap.parse_args()
    S18.VANILLA = a.vanilla
    font = ImageFont.truetype(U.FONT, 14)
    small = ImageFont.truetype(U.FONT, 11)
    for name in a.only.split(","):
        SCENES[name.strip()](font, small)


if __name__ == "__main__":
    main()
