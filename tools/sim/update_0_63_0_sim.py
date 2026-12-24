"""Offline proofs of 0.63.0, from the real sprites and the constants parsed out of the C# files. Run from the repo root:

    python -P tools/sim/update_0_63_0_sim.py --vanilla DIR [--only candle,barrier,menu]

DIR holds vanilla textures exported to PNG (Tiles_41, Wall_7, Item_66, Item_4009, Item_4283, Item_4286, Item_4292). Writes
docs/media/2026-12-22_*:

    elites-cursed-candle.gif        a Dungeon corridor (vanilla's blue brick and wall) with two Cursed Candles flickering
                                    (CursedCandleTile: Frames x FrameTicks), their light and embers, and what one does
    secrets-umbuzeiro-barrier.gif   (0.63.0's rule, a try whose square reached a guarded column skipped whole; 0.63.1 vetoes the
                                    guarded tiles alone and blocks the Hardmode stripe: that proof is update_0_63_1_sim.py's now,
                                    so this scene only runs when named: --only barrier)
    secrets-umbuzeiro-menu.gif      the tree's menu: the ghosts in the empty sockets, the powder and three fruits put in, a fruit
                                    refused because another socket holds it, the last fruit, the tree's blessing and the sapling

A simulation: no lighting engine (the candles' light is a soft additive disc), flat colours for the barrier's tiles (stone,
dirt, grass and their corrupt kinds), the spread sped up (thousands of tries a frame, one source picked at random each), the
menu drawn at 100% UI scale with a drawn arrow for the cursor.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import update_0_37_0_sim as N  # noqa: E402

OUT = "docs/media/2026-12-22_"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF = 3
EL = "Content/Elites/"
UM = "Content/Secrets/Umbuzeiro/"
CANDLE = N.consts(EL + "CursedCandle.cs")
SYS = N.consts(UM + "UmbuzeiroSystem.cs")
TREE = N.consts(UM + "BrazilianPlumTreeTile.cs")
UI = N.consts(UM + "UmbuzeiroUI.cs")


def font(size):
    return ImageFont.truetype(FONT, size)


def save_gif(frames, path, tpf=TPF):
    pal = [f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=tpf * 1000 // 60, loop=0, optimize=True, disposal=1)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(frames), len(frames) * tpf / 60, os.path.getsize(path) / 1e6))


def label(img, xy, s, size=14, fill=(238, 241, 243)):
    d = ImageDraw.Draw(img)
    x, y = xy
    d.text((x + 1, y + 1), s, font=font(size), fill=(0, 0, 0))
    d.text((x, y), s, font=font(size), fill=fill)


def glow(img, cx, cy, r, rgb, k):
    """A soft additive disc (the effect pass): brightness falls with the square of the distance."""
    layer = Image.new("RGB", img.size, (0, 0, 0))
    p = layer.load()
    for y in range(max(0, int(cy - r)), min(img.height, int(cy + r) + 1)):
        for x in range(max(0, int(cx - r)), min(img.width, int(cx + r) + 1)):
            d = math.hypot(x - cx, y - cy) / r
            if d < 1:
                f = (1 - d) ** 2 * k
                p[x, y] = (int(rgb[0] * f), int(rgb[1] * f), int(rgb[2] * f))
    base = img.convert("RGB")
    from PIL import ImageChops
    return ImageChops.add(base, layer).convert("RGBA")


# --- the Cursed Candle ------------------------------------------------------------------------------------------------------
def candle_scene(v, out):
    frames_n, ticks = int(CANDLE["Frames"]), int(CANDLE["FrameTicks"])
    sheet = N.load(EL + "CursedCandleTile.png")
    flames = [sheet.crop((0, k * 18, 16, k * 18 + 16)) for k in range(frames_n)]
    buff = N.load(EL + "CursedCandleBuff.png")
    item = N.load(EL + "CursedCandle.png")
    W, H, floor = 640, 300, 224
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    wall = v["Wall_7"].crop((36 + 8, 36 + 8, 36 + 24, 36 + 24))
    for y in range(0, floor, 16):
        for x in range(0, W, 16):
            bg.alpha_composite(wall, (x, y))
    bg = Image.blend(bg.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), 0.45).convert("RGBA")
    brick = v["Tiles_41"]
    for x in range(0, W, 16):
        k = (x // 16) % 3
        bg.alpha_composite(brick.crop((18 + 18 * k, 0, 34 + 18 * k, 16)), (x, floor))
        for y in range(floor + 16, H, 16):
            bg.alpha_composite(brick.crop((18 + 18 * k, 18, 34 + 18 * k, 34)), (x, y))
    spots = [176, 464]
    rng = random.Random(7)
    embers = []
    frames = []
    for t in range(0, 120, TPF):
        img = bg.copy()
        for sx in spots:
            img = glow(img, sx + 8, floor - 10, 70, (64, 190, 56), 0.55)
        f = (t // ticks) % frames_n
        for sx in spots:
            img.alpha_composite(flames[f], (sx, floor - 16))
            if rng.random() < 0.18:
                embers.append([sx + 6 + rng.random() * 4, floor - 16, 0])
        d = ImageDraw.Draw(img)
        for e in embers:
            e[1] -= 0.8 * TPF
            e[2] += TPF
            d.rectangle([int(e[0]), int(e[1]), int(e[0]) + 1, int(e[1]) + 1], fill=(140, 228, 88))
        embers[:] = [e for e in embers if e[2] < 40]
        img.alpha_composite(buff, (12, 44))
        label(img, (12, 10), "Cursed Candles in the Dungeon (3 in each world, 30+ tiles apart)", 15)
        label(img, (52, 48), "Cursed Candle: within the Water Candle's range, an enemy that spawns", 13, (180, 240, 160))
        label(img, (52, 64), "nearest you rolls an elite rank twice as often (7% instead of 3.5%)", 13, (180, 240, 160))
        img.alpha_composite(item.resize((item.width * 2, item.height * 2), Image.NEAREST), (W - 70, floor - 140))
        label(img, (W - 128, floor - 70), "the item (x2)", 12)
        frames.append(img)
    save_gif(frames, out)


# --- the barrier -----------------------------------------------------------------------------------------------------------
COLS, ROWS, PX = 100, 50, 8
SKY, GRASS, DIRT, STONE, CGRASS, EBON = 0, 1, 2, 3, 4, 5
COLOUR = {SKY: (26, 32, 54), GRASS: (54, 156, 62), DIRT: (118, 84, 58), STONE: (104, 104, 114), CGRASS: (128, 96, 178),
          EBON: (84, 64, 120)}
INFECT = {GRASS: CGRASS, STONE: EBON}
EVIL_END, TREE_X, SPAWN_X, RANGE = 22, 25, 92, 3


def world():
    rng = random.Random(1063)
    g = [[SKY] * COLS for _ in range(ROWS)]
    surface = []
    for x in range(COLS):
        h = 13 + int(round(2.2 * math.sin(x * 0.11) + 1.3 * math.sin(x * 0.37 + 1)))
        surface.append(h)
    for x in range(TREE_X - 1, TREE_X + 9):
        surface[x] = surface[TREE_X + 3]                          # the tree's flat spot
    for x in range(COLS):
        s = surface[x]
        for y in range(s, ROWS):
            g[y][x] = GRASS if y == s else DIRT if y < s + 6 + (x % 3 == 0) else STONE
    for _ in range(14):                                           # a few caves
        cx, cy, r = rng.randrange(COLS), rng.randrange(24, ROWS - 3), rng.uniform(1.5, 3.5)
        for y in range(ROWS):
            for x in range(COLS):
                if (x - cx) ** 2 + ((y - cy) * 1.6) ** 2 < r * r:
                    g[y][x] = SKY
    for y in range(ROWS):                                         # the evil biome on the left, at every depth
        for x in range(EVIL_END):
            g[y][x] = INFECT.get(g[y][x], g[y][x])
    return g, surface


def spread(g, guarded, rng, tries):
    evil = [(x, y) for y in range(ROWS) for x in range(COLS) if g[y][x] in (CGRASS, EBON)]
    for _ in range(tries):
        x, y = evil[rng.randrange(len(evil))]
        if guarded and x + RANGE >= TREE_X and x - RANGE <= SPAWN_X:
            continue                                              # InfectionBarrier.Reaches(x - range, x + range): skipped
        again = True
        while again:
            again = False
            tx, ty = x + rng.randint(-RANGE, RANGE), y + rng.randint(-RANGE, RANGE)
            if not (0 <= tx < COLS and 0 <= ty < ROWS):
                break
            to = INFECT.get(g[ty][tx])
            if to is None:
                break
            g[ty][tx] = to
            evil.append((tx, ty))
            again = rng.random() < 0.5


def draw_world(g, surface, tree, guarded, title):
    img = Image.new("RGBA", (COLS * PX, ROWS * PX + 26), (14, 16, 24, 255))
    d = ImageDraw.Draw(img)
    for y in range(ROWS):
        for x in range(COLS):
            c = COLOUR[g[y][x]]
            d.rectangle([x * PX, 26 + y * PX, x * PX + PX - 1, 26 + y * PX + PX - 1], fill=c)
    if guarded:
        tx = TREE_X * PX
        for y in range(26 + surface[TREE_X + 3] * PX, 26 + ROWS * PX, 6):
            d.line([tx, y, tx, y + 3], fill=(252, 208, 46))
        img.alpha_composite(tree, (tx + (8 * PX - tree.width) // 2, 26 + surface[TREE_X + 3] * PX - tree.height + 2))
    sx = SPAWN_X * PX
    sy = 26 + surface[SPAWN_X] * PX
    d.line([sx, sy - 22, sx, sy], fill=(230, 230, 236), width=2)
    d.polygon([(sx + 1, sy - 22), (sx + 14, sy - 17), (sx + 1, sy - 12)], fill=(230, 70, 60))
    label(img, (sx - 34, sy - 40), "spawn", 12)
    label(img, (8, 5), title, 14)
    return img


def barrier_scene(out):
    tree = N.load(UM + "BrazilianPlumTreeTile.png")
    # the tree's 1x art (8 px a tile, as this slice): the sheet's pieces joined, halved
    w, h = int(TREE["Width"]), int(TREE["Height"])
    joined = Image.new("RGBA", (w * 16, (h - 1) * 16 + 18), (0, 0, 0, 0))
    for ty in range(h):
        th = 18 if ty == h - 1 else 16
        for tx in range(w):
            joined.alpha_composite(tree.crop((tx * 18, ty * 18, tx * 18 + 16, ty * 18 + th)), (tx * 16, ty * 16))
    small = joined.resize((joined.width // 2, joined.height // 2), Image.NEAREST)
    a, surface = world()
    b = [row[:] for row in a]
    rng_a, rng_b = random.Random(5), random.Random(5)
    frames = []
    for t in range(80):
        if t >= 6:
            spread(a, False, rng_a, 260)
            spread(b, True, rng_b, 260)
        top = draw_world(a, surface, small, False, "Without the tree: Hardmode's infection spreads to the spawn (sped up)")
        bot = draw_world(b, surface, small, True,
                         "With the umbuzeiro: nothing evil crosses its column, down through the whole underground")
        img = Image.new("RGBA", (top.width, top.height * 2 + 6), (14, 16, 24, 255))
        img.alpha_composite(top, (0, 0))
        img.alpha_composite(bot, (0, top.height + 6))
        frames.append(img)
    frames += [frames[-1]] * 8
    save_gif(frames, out, tpf=6)


# --- the menu --------------------------------------------------------------------------------------------------------------
SOCKETS = [(120, 120), (120, 46), (194, 120), (120, 194), (46, 120)]


def icon_of(v, name):
    im = v[name]
    if im.height > im.width * 2:                                 # food: three frames, the first is the inventory's
        im = im.crop((0, 0, im.width, im.height // 3))
    return im


def cursor(img, x, y, held=None):
    d = ImageDraw.Draw(img)
    d.polygon([(x, y), (x, y + 16), (x + 4, y + 12), (x + 8, y + 19), (x + 10, y + 18), (x + 6, y + 11), (x + 12, y + 11)],
              fill=(240, 240, 240), outline=(20, 20, 20))
    if held is not None:
        img.alpha_composite(held, (x + 10, y + 12))


def faded(im, k):
    out = im.copy()
    a = out.getchannel("A").point(lambda q: int(q * k))
    out.putalpha(a)
    return out


def menu_scene(v, out):
    panel = N.load(UM + "UmbuzeiroPanel.png")
    tree = N.load(UM + "BrazilianPlumTreeTile.png")
    sap = N.load(UM + "MudaDoUmbuzeiro.png")
    w, h = int(TREE["Width"]), int(TREE["Height"])
    joined = Image.new("RGBA", (w * 16, (h - 1) * 16 + 18), (0, 0, 0, 0))
    for ty in range(h):
        th = 18 if ty == h - 1 else 16
        for tx in range(w):
            joined.alpha_composite(tree.crop((tx * 18, ty * 18, tx * 18 + 16, ty * 18 + th)), (tx * 16, ty * 16))
    powder = icon_of(v, "Item_66")
    fruits = [icon_of(v, n) for n in ("Item_4009", "Item_4283", "Item_4286", "Item_4292")]
    names = ["Purification Powder", "Apple", "Banana", "Cherry", "Mango"]
    ghosts = [icon_of(v, n) for n in ("Item_4009", "Item_4283", "Item_4286", "Item_4292")]
    W, H = 720, 360
    ox, oy = 40, 70
    # the script: (tick, socket, icon) puts; a refused try in between
    plan = [(40, 0, powder), (95, 1, fruits[0]), (150, 2, fruits[1]), (205, 3, fruits[2]), (300, 4, fruits[3])]
    refuse_at = 255
    filled = {}
    frames = []
    dust = []
    rng = random.Random(3)
    reply = None
    done_at = None
    for t in range(0, 430, TPF):
        img = Image.new("RGBA", (W, H), (30, 34, 52, 255))
        for k in range(0, W, 40):
            ImageDraw.Draw(img).line([k, 0, k, H], fill=(34, 38, 58))
        img.alpha_composite(joined, (W - joined.width - 30, H - joined.height - 20))
        ImageDraw.Draw(img).rectangle([0, H - 22, W, H], fill=(70, 52, 40))
        label(img, (12, 10), "The umbuzeiro's menu: Purification Powder in the heart, four different fruits around it", 14)
        if done_at is None:
            img.alpha_composite(panel, (ox, oy))
            label(img, (ox + 254, oy + 16), "Umbuzeiro Sagrado", 18, (252, 208, 46))
            label(img, (ox + 254, oy + 44), "Purification Powder in the heart,", 13)
            label(img, (ox + 254, oy + 60), "four different fruits around it.", 13)
            for k, (sx, sy) in enumerate(SOCKETS):
                if k in filled:
                    im = filled[k]
                    img.alpha_composite(im, (ox + sx - im.width // 2, oy + sy - im.height // 2))
                else:
                    g = powder if k == 0 else ghosts[(t // 60 + k * 5) % len(ghosts)]
                    gim = faded(g, UI["GhostAlpha"])
                    img.alpha_composite(gim, (ox + sx - g.width // 2, oy + sy - g.height // 2))
            # the cursor: carries the next item to its socket
            nxt = next((p for p in plan if p[1] not in filled), None)
            if nxt is not None:
                tick, k, im = nxt
                prev_t = max([p[0] for p in plan if p[0] < tick] + [0])
                start = (ox + 330, oy + 200)
                if refuse_at - 45 <= t < refuse_at + 10 and nxt[1] == 4:
                    im_carry, goal_t, start_t = fruits[0], refuse_at, refuse_at - 45   # a second Apple: refused
                else:
                    im_carry, goal_t, start_t = im, tick, prev_t + 12
                    if nxt[1] == 4:
                        start_t = refuse_at + 12
                sx, sy = SOCKETS[k]
                u = max(0.0, min(1.0, (t - start_t) / max(1, goal_t - start_t)))
                u = u * u * (3 - 2 * u)
                cx = int(start[0] + (ox + sx - start[0]) * u)
                cy = int(start[1] + (oy + sy - start[1]) * u)
                cursor(img, cx, cy, im_carry)
                if t >= refuse_at and t < refuse_at + TPF and nxt[1] == 4:
                    reply = (t, "Another socket already holds that fruit.")
                if goal_t <= t < goal_t + TPF and not (nxt[1] == 4 and t < refuse_at + 12):
                    filled[k] = im
                    if len(filled) == 5:
                        done_at = t + 30
            if reply and t - reply[0] < 70:
                label(img, (ox + 254, oy + 96), reply[1], 13, (255, 190, 120))
            for k, (sx, sy) in enumerate(SOCKETS):
                if k in filled:
                    label(img, (ox + 254, oy + 130 + 18 * k), "%s socketed: %s" % ("heart" if k == 0 else "fruit", names[k]), 12,
                          (200, 230, 200))
        if done_at is not None and t >= done_at - 30:
            if t >= done_at:
                if t < done_at + 6:
                    for _ in range(60):
                        dust.append([W - joined.width - 30 + rng.random() * joined.width,
                                     H - joined.height - 20 + rng.random() * joined.height * 0.5,
                                     rng.uniform(-0.6, 0.6), rng.uniform(-2.2, -0.6), 0])
                label(img, (40, 80), "The umbuzeiro takes the offering.", 16, (252, 208, 46))
                label(img, (40, 102), "A sapling drops from its golden branches!", 16, (252, 208, 46))
                label(img, (40, 140), "the menu is gone: the quest is done, the tree no longer opens", 13)
                fall = min(1.0, (t - done_at) / 40)
                img.alpha_composite(sap, (W - joined.width // 2 - 60, int(H - joined.height + (joined.height - 70) * fall)))
                label(img, (W - joined.width - 170, H - 48), "Muda do Umbuzeiro ->", 13, (252, 208, 46))
        d = ImageDraw.Draw(img)
        for p in dust:
            p[0] += p[2] * TPF
            p[1] += p[3] * TPF
            p[4] += TPF
            d.rectangle([int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 1], fill=(252, 208, 46) if p[4] % 12 < 8 else (253, 240, 172))
        dust[:] = [p for p in dust if p[4] < 60]
        frames.append(img)
    save_gif(frames, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--only", default="candle,menu")
    a = ap.parse_args()
    want = set(a.only.split(","))
    names = ("Tiles_41", "Wall_7", "Item_66", "Item_4009", "Item_4283", "Item_4286", "Item_4292")
    v = {n: N.load(os.path.join(a.vanilla, n + ".png")) for n in names if os.path.exists(os.path.join(a.vanilla, n + ".png"))}
    if "candle" in want:
        candle_scene(v, OUT + "elites-cursed-candle.gif")
    if "barrier" in want:
        barrier_scene(OUT + "secrets-umbuzeiro-barrier.gif")
    if "menu" in want:
        menu_scene(v, OUT + "secrets-umbuzeiro-menu.gif")


if __name__ == "__main__":
    main()
