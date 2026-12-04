"""D5 proofs for the 0.17.1 batch (2026-12-04), from the real sprites and the constants parsed out of the C# files. Pure PIL.
Run from the repo root:

    python -P tools/sim/update_0_17_1_sim.py [--only water,star,dodge]

Writes to docs/media/:
    2026-12-04_water-reflection.gif   a shoreline like the user's screenshot (a sand slope running down under the waterline, a
              half block, a submerged rock with water under it, a ledge over the water; every block's edge gapped the way
              vanilla's tile frames are, vanilla's water drawn behind any block that touches water, decompiled
              TileDrawing.DrawTile_LiquidBehindTile), the map and the shader re-evaluated per 2 px cell, BEFORE (0.17.0: water
              tiles only, a surface wherever a column's water restarts) and AFTER (0.17.1: Core/Visuals/WaterReflection.cs's
              three passes and WaterReflection.fx's colour match), in turn; the before marks the tiles that went wrong.
    2026-12-04_items-star-of-honor.gif  the Star of Honor lodged in a target: the weak spot's light (StarWeakSpot.fx
              re-evaluated), shots inside it ping and flash it (+20%), shots outside don't; then Trash-Tr0m's suction pulling
              the shots in while the lodged star stays put (before 0.17.1 its offset was steered into the body).
    2026-12-04_enemies-elite-dodge.gif  an elite with the Dodge power: a dodged hit shows "Dodged!", a puff and a whoosh mark;
              the hits that land show their damage.

A simulation: no lighting, stand-in worlds (flat tiles), no netcode; shaders re-evaluated in Python.
"""
import argparse
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_16_0_sim as U  # noqa: E402  (the 0.16 sim's readers and drawing helpers)

OUT = "docs/media/"
TPF = 3

# ---------------------------------------------------------------------------------------------------------------------
# Water: the map and the shader, before and after
# ---------------------------------------------------------------------------------------------------------------------
# '.' air, 'T' leaves, '|' trunk, '#' block, 'o' a submerged rock (a block), 'L' a slope solid at its bottom left (open at
# the top right), 'h' a half block, 'w' water. The slopes and the half block below the waterline hold water.
SHORE = (
    "..........................",
    "..........................",
    ".TTTTTTT..................",
    "TTTTTTTTT.................",
    ".TTTTTTT..................",
    "...|......................",
    "...|......................",
    "#####...............######",
    "#####Lwwwwwwwwwwwww#######",
    "######Lwwwwwoowwwwwwwww###",
    "#######hLwwwwwwwwwwwwww###",
    "#########Lwwwwwwwwwwwww###",
    "##########wwwwwwwwwwwww###",
    "##########################",
    "##########################",
)
SURFACE_ROW, SURFACE_FILL = 8, 200
SKY_TOP, SKY_LOW = (96, 140, 226), (150, 188, 244)
WATER = (12, 78, 192)
SAND, SAND_HI, SAND_SH, SAND_OUT = (211, 198, 111), (223, 219, 147), (186, 168, 84), (58, 49, 18)


def shore_tiles():
    tiles, liquid = {}, {}
    for j, row in enumerate(SHORE):
        for i, ch in enumerate(row):
            tiles[(i, j)] = ch
            if ch == "w" or (ch in "Lh" and j >= SURFACE_ROW):
                liquid[(i, j)] = SURFACE_FILL if j == SURFACE_ROW else 255
    return tiles, liquid


def is_block(ch):
    return ch in "#oLh"


def solid_px(ch, u, v):
    """Is pixel (u, v) of a tile of kind ch solid (0..15 each, v down)?"""
    if ch in "#o":
        return True
    if ch == "L":
        return u <= v
    if ch == "h":
        return v >= 8
    return False


def shore_scene():
    tiles, liquid = shore_tiles()
    rows, cols = len(SHORE), len(SHORE[0])
    W, H = cols * 16, rows * 16
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    px = img.load()
    for y in range(H):
        t = y / H
        c = tuple(int(SKY_TOP[k] + (SKY_LOW[k] - SKY_TOP[k]) * t) for k in range(3)) + (255,)
        for x in range(W):
            px[x, y] = c
    d = ImageDraw.Draw(img)
    for cx, cy in ((250, 30), (360, 52)):
        for ox, oy, rr in ((0, 0, 12), (12, 3, 9), (-12, 4, 8)):
            d.ellipse([cx + ox - rr, cy + oy - rr, cx + ox + rr, cy + oy + rr], fill=(236, 242, 248, 255))

    def water_px(x, y):
        k = ((x // 2) * 7 + (y // 2) * 3) % 11 == 0
        return (WATER[0] + 4, WATER[1] + 6, WATER[2] + 4, 255) if k else WATER + (255,)

    # vanilla's water: in its tiles (to their level), behind every block touching water (and in slopes and half blocks)
    for (i, j), ch in tiles.items():
        near = any(tiles.get((i + a, j + b)) == "w" for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        if ch == "w" or (is_block(ch) and (near or (i, j) in liquid)):
            fill = liquid.get((i, j), 255)
            if ch != "w" and (i, j) not in liquid:
                side = [liquid.get((i + a, j), 0) for a in (-1, 1) if tiles.get((i + a, j)) == "w"]
                fill = max(side) if side else 255
            top = j * 16 + int((1 - fill / 255) * 16)
            for y in range(top, j * 16 + 16):
                for x in range(i * 16, i * 16 + 16):
                    px[x, y] = water_px(x, y)
            if ch == "w" and j == SURFACE_ROW:
                for x in range(i * 16, i * 16 + 16):
                    px[x, top] = (150, 190, 255, 255)
                    px[x, top + 1] = (90, 140, 240, 255)
    # the blocks over it: sand, lit from the top, an outline on the open sides with gaps (the tile frames' ragged edges)
    for (i, j), ch in tiles.items():
        if not is_block(ch):
            continue
        open_side = {s: not is_block(tiles.get((i + a, j + b), "#")) for s, (a, b) in
                     {"l": (-1, 0), "r": (1, 0), "u": (0, -1), "d": (0, 1)}.items()}
        for v in range(16):
            for u in range(16):
                if not solid_px(ch, u, v):
                    continue
                col = SAND if ch != "o" else (150, 140, 120)
                if (u * 5 + v * 3 + i * 7 + j * 11) % 13 == 0:
                    col = SAND_SH if ch != "o" else (120, 112, 96)
                edge = ((v < 2 and open_side["u"]) or (u < 2 and open_side["l"]) or (u > 13 and open_side["r"])
                        or (v > 13 and open_side["d"]) or (ch == "L" and v - u < 2) or (ch == "h" and v < 10 and open_side["u"]))
                gap = False
                if edge:
                    col = SAND_OUT
                    along = u if (v < 2 or v > 13 or ch in "Lh") else v
                    gap = along % 6 in (2, 3)                    # gaps in the outline: vanilla's water behind shows through
                elif v < 4 and open_side["u"] and ch != "o":
                    col = SAND_HI
                if not gap:
                    px[i * 16 + u, j * 16 + v] = col + (255,)
    for (i, j), ch in tiles.items():
        x, y = i * 16, j * 16
        if ch == "T":
            d.rectangle([x, y, x + 15, y + 15], fill=(50, 122, 62, 255))
            d.rectangle([x + 2, y + 2, x + 7, y + 5], fill=(78, 160, 74, 255))
        elif ch == "|":
            d.rectangle([x + 4, y, x + 11, y + 15], fill=(112, 72, 42, 255))
    U.put_player(img, 4 * 16 + 8, 7 * 16, True)
    return img, tiles, liquid


def build_map(tiles, liquid, version):
    """The texels as WaterReflection.Build makes them: (r, g, b, a) bytes per tile."""
    rows, cols = len(SHORE), len(SHORE[0])
    kind, fill, surf, sfill, capped = {}, {}, {}, {}, {}
    for i in range(cols):
        body, carried, bfill, cfill, bcap = -1, -1, 0, 0, False
        prev_water, prev_block = False, False
        for j in range(rows):
            ch = tiles[(i, j)]
            f = liquid.get((i, j), 0)
            block = is_block(ch)
            partial = ch in "Lh"
            water = f > 0 and (not block or (partial and version == 1))
            if water and not prev_water:
                if version == 0 or j == 0 or not prev_block:
                    body = carried = j
                    bfill = cfill = f
                    bcap = False
                else:
                    body, bfill, bcap = carried, cfill, True
            elif not water:
                body = -1
                if not block:
                    carried = -1
            prev_water, prev_block = water, block
            kind[(i, j)] = (2 if partial else 1) if water else (3 if block else 0)
            fill[(i, j)] = f
            surf[(i, j)] = body if water else -1
            sfill[(i, j)] = bfill if water else 0
            capped[(i, j)] = water and bcap
    if version == 1:                                        # LevelCappedWater
        for j in range(rows):
            i = 0
            while i < cols:
                if kind[(i, j)] not in (1, 2):
                    i += 1
                    continue
                start, opened, ofill, anyc = i, -1, 0, False
                while i < cols and kind[(i, j)] in (1, 2):
                    if capped[(i, j)]:
                        anyc = True
                    elif surf[(i, j)] > opened:
                        opened, ofill = surf[(i, j)], sfill[(i, j)]
                    i += 1
                if anyc and opened >= 0:
                    for k in range(start, i):
                        if capped[(k, j)] and opened > surf[(k, j)]:
                            surf[(k, j)], sfill[(k, j)] = opened, ofill
    tex = {}
    for j in range(rows):
        for i in range(cols):
            k = kind[(i, j)]
            if k == 1:
                tex[(i, j)] = (fill[(i, j)], 255 if surf[(i, j)] < 0 else min(255, j - surf[(i, j)]), sfill[(i, j)], 255)
            elif version == 1 and k in (2, 3):                  # WriteTexels' mixed tiles
                for dr, (a, b) in enumerate(((-1, 0), (1, 0), (0, -1), (0, 1))):
                    if kind.get((i + a, j + b)) == 1:
                        own = k == 2 and surf[(i, j)] >= 0
                        s = surf[(i, j)] if own else surf[(i + a, j + b)]
                        sf = sfill[(i, j)] if own else sfill[(i + a, j + b)]
                        lv = fill[(i, j)] if k == 2 else (fill[(i + a, j + b)] if dr < 2 else 255)
                        dp = 255 if s < 0 else max(0, min(255, j - s))
                        if s > j:
                            dp, sf = 0, 0
                        tex[(i, j)] = (lv, dp, sf, 64 + dr * 32)
                        break
    return tex


def reflect(base, tex, version, time, strength=0.45, reach=112.0, squash=0.9, tint=(0.80, 0.92, 1.0), match=0.12):
    """WaterReflection.fx per 2 px cell: version 0 the 0.17.0 shader, 1 the 0.17.1 one."""
    W, H = base.size
    sp = base.load()
    img = base.copy()
    dp = img.load()

    def scene_at(x, y):
        return sp[max(0, min(W - 1, int(x))), max(0, min(H - 1, int(y)))]

    def is_water(x, y, color):
        t = tex.get((int(x // 16), int(y // 16)))
        if t is None:
            return False
        a = t[3]
        if a < 32:
            return False
        if y < math.floor(y / 16) * 16 + (1 - t[0] / 255) * 16 - (2.0 if version == 1 else 0.0):
            return False
        if a > 250:
            return True
        dr = round((a - 64) / 32)
        ox, oy = ((-16, 0), (16, 0), (0, -16), (0, 16))[dr]
        ref1, ref2 = scene_at(x + ox, y + oy), scene_at(x + ox, y + oy + 4)     # the same height, and below the bright line
        d1 = max(abs(color[k] - ref1[k]) for k in range(3))
        d2 = max(abs(color[k] - ref2[k]) for k in range(3))
        return min(d1, d2) / 255.0 < match

    for gy in range(0, H, 2):
        for gx in range(0, W, 2):
            wx, wy = gx + 1.0, gy + 1.0
            t = tex.get((int(wx // 16), int(wy // 16)))
            if t is None:
                continue
            cell = [(X, Y) for X, Y in ((gx, gy), (gx + 1, gy), (gx, gy + 1), (gx + 1, gy + 1)) if is_water(wx, wy, sp[X, Y])]
            if not cell:                                     # the shader decides per pixel, by each pixel's own colour
                continue
            row = math.floor(wy / 16)
            surface = (row - t[1]) * 16 + (1 - t[2] / 255) * 16
            below = wy - surface if version == 0 else max(0.0, wy - surface)
            fade = max(0.0, min(1.0, 1 - below / reach))
            if fade <= 0:
                continue
            wob = math.sin(wy * 0.31 + time * 2.1) * math.sin(wx * 0.045 + time * 0.9)
            mx = math.floor((wx + wob * (1 + below * 0.03) * 2.0) / 2) * 2 + 1
            my = math.floor((surface - below * squash - 2.0) / 2) * 2 + 1
            if my < 0 or mx < 0 or mx >= W:
                continue
            r0 = scene_at(mx, my)
            if is_water(mx, my, r0):
                continue
            edge = min(1.0, my / H * 24) * min(1.0, mx / W * 24) * min(1.0, (1 - mx / W) * 24)
            amt = strength * fade * fade * edge
            for X, Y in cell:
                s0 = sp[X, Y]
                dp[X, Y] = tuple(int(s0[k] + (r0[k] * tint[k] - s0[k]) * amt) for k in range(3)) + (255,)
    return img


def scene_water(font, small):
    wr = U.consts("Core/Visuals/WaterReflection.cs")
    reach, squash, match = wr["ReachTiles"] * 16.0, wr["Squash"], wr["MatchThreshold"]
    base, tiles, liquid = shore_scene()
    maps = [build_map(tiles, liquid, 0), build_map(tiles, liquid, 1)]
    marks = [((5, 8), (9, 11)), ((12, 10), (13, 12)), ((19, 9), (22, 12))]   # the slope run, under the rock, under the ledge
    frames = []
    tick = 0
    for rep in range(2):
        for version in (0, 1):
            for _ in range(18):
                img = reflect(base, maps[version], version, tick / 60.0, reach=reach, squash=squash, match=match)
                d = ImageDraw.Draw(img)
                if version == 0:
                    for (i0, j0), (i1, j1) in marks:
                        x0, y0, x1, y1 = i0 * 16 - 1, j0 * 16 - 1, i1 * 16 + 16, j1 * 16 + 16
                        for x in range(x0, x1, 6):
                            d.line([x, y0, min(x + 3, x1), y0], fill=(255, 214, 92, 255))
                            d.line([x, y1, min(x + 3, x1), y1], fill=(255, 214, 92, 255))
                        for y in range(y0, y1, 6):
                            d.line([x0, y, x0, min(y + 3, y1)], fill=(255, 214, 92, 255))
                            d.line([x1, y, x1, min(y + 3, y1)], fill=(255, 214, 92, 255))
                label = ("BEFORE (0.17.0): slopes, block edges and water under blocks go unreflected" if version == 0
                         else "AFTER (0.17.1): the whole water reflects, blocks untouched")
                U.text(img, (6, 4), label, small, (255, 214, 92) if version == 0 else (150, 236, 160))
                U.text(img, (6, 20), "water reflection, default strength 45%", small, (220, 226, 236))
                frames.append(img)
                tick += TPF
    U.save_gif(frames, OUT + "2026-12-04_water-reflection.gif", ms=50, scale=2)


# ---------------------------------------------------------------------------------------------------------------------
# The Star of Honor's weak spot, and Trash-Tr0m's suction
# ---------------------------------------------------------------------------------------------------------------------
GOLD = (255, 211, 92)


def weak_spot(img, cx, cy, time, flash, radius, margin, calm=False):
    """StarWeakSpot.fx over its quad round (cx, cy), added (BlendState.Additive): per 2 px cell, banded in eighths."""
    quad = int((radius + margin) * 2)
    left, top = int(cx - quad / 2), int(cy - quad / 2)
    px = img.load()
    W, H = img.size
    for gy in range(0, quad, 2):
        for gx in range(0, quad, 2):
            x = math.floor((gx + 0.5 - quad / 2) / 2) * 2 + 1
            y = math.floor((gy + 0.5 - quad / 2) / 2) * 2 + 1
            r = math.hypot(x, y)
            glow = 0.0
            if r < radius:
                t = r / radius
                glow = 0.06 if t < 0.5 else (0.09 if t < 0.8 else 0.13)
                glow *= 0.85 + 0.15 * math.sin(time * 3.0) * (0.0 if calm else 1.0)
            rim = abs(r - radius)
            if rim < 1.5:
                dash = (math.atan2(y, x) / 6.2831853 * 12.0 + time * 0.15) % 1.0
                glow = max(glow, 0.75 if dash < 0.62 else 0.25)
            qx, qy = abs(x), abs(y)
            if (qx < 1.5 and radius - 9 < qy < radius - 3) or (qy < 1.5 and radius - 9 < qx < radius - 3):
                glow = max(glow, 0.55)
            if flash > 0:
                if rim < 2.5:
                    glow = max(glow, 0.6 + 0.4 * flash)
                wave = (1.0 - flash) * radius
                if r < radius:
                    glow = max(glow, 0.22 * flash)
                    if abs(r - wave) < 2.0:
                        glow = max(glow, 0.8 * flash)
            if glow <= 0:
                continue
            glow = math.floor(glow * 8 + 0.5) / 8
            for X, Y in ((left + gx, top + gy), (left + gx + 1, top + gy), (left + gx, top + gy + 1), (left + gx + 1, top + gy + 1)):
                if 0 <= X < W and 0 <= Y < H:
                    c = px[X, Y]
                    px[X, Y] = tuple(min(255, int(c[k] + GOLD[k] * glow)) for k in range(3)) + (255,)


def trash_frame(index, size):
    """Trash-Tr0m's body frame `index` (TrashTr0mRigData.BodyFrames: page, x, y, w, h, origin x, y), scaled as the boss is."""
    rig = "Content/Bosses/TrashTr0m/TrashTr0mRigData.cs"
    frames = U.arrays(rig)["BodyFrames"]
    page, x, y, w, h, ox, oy = frames[index * 7:index * 7 + 7]
    sheet = U.load("Content/Bosses/TrashTr0m/TrashTr0m.png" if page == 0 else "Content/Bosses/TrashTr0m/TrashTr0m_Page%d.png" % page)
    img = sheet.crop((x, y, x + w, y + h))
    img = img.resize((round(w * size), round(h * size)), Image.NEAREST)
    return img, (ox * size, oy * size)


def scene_star(font, small):
    k = U.consts("Content/OldBrassTown/Accessories/StarOfHonor.cs", "StarOfHonor")
    ks = U.consts("Content/OldBrassTown/Accessories/StarOfHonor.cs", "StarOfHonorStar")
    kt = U.consts("Content/Bosses/TrashTr0m/TrashTr0m.Attacks.cs")
    rig = U.ints("Content/Bosses/TrashTr0m/TrashTr0mRigData.cs")
    size = U.consts("Content/Bosses/TrashTr0m/TrashTr0m.cs")["Size"]
    radius, bonus = k["WeakSpotRadius"], k["WeakSpotBonus"]
    flash_ticks, cooldown = int(ks["FlashTicks"]), int(ks["PingCooldown"])
    star_sheet = U.load("Content/OldBrassTown/Accessories/StarOfHonorStar.png")
    star = star_sheet.crop((0, 0, star_sheet.width, star_sheet.height // 6 - 2))
    mouths = U.arrays("Content/Bosses/TrashTr0m/TrashTr0mRigData.cs")["Mouth"]
    idle, idle_o = trash_frame(rig["BodyIdle0"], size)
    suck, suck_o = trash_frame(rig["BodySuck0"], size)
    W, H, ground = 900, 420, 392
    origin = (650.0, float(ground))                                   # the rig origin (facing left: no mirror)
    height = -rig["BodyTop"] * size
    center = (origin[0] + 5.4, ground - height / 2)                   # NPC.Center (RigOrigin = Bottom + RigShiftX x direction)
    mouth = (origin[0] + mouths[rig["BodySuck0"] * 2] * size, origin[1] + mouths[rig["BodySuck0"] * 2 + 1] * size)
    lodge = (-96.0, -58.0)                                            # the star's offset from the centre where it struck
    base = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(base)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(70 + 40 * t), int(52 + 30 * t), int(96 + 20 * t), 255))
    d.rectangle([0, ground, W, H], fill=(110, 70, 50, 255))
    d.rectangle([0, ground, W, ground + 4], fill=(150, 96, 64, 255))
    gun = (96.0, ground - 26.0)
    frames, shots, texts = [], [], []
    flash = 0
    rnd = random.Random(5)
    # phase A: shots at the weak spot and beside it; phase B: the suction, before and after
    phases = (("A", 132), ("before", 108), ("after", 96))
    crop = (380, 76, 780, 392)
    tick = 0
    for name, length in phases:
        offset = list(lodge)
        shots.clear()
        texts.clear()
        for t in range(length):
            body, bo = (idle, idle_o) if name == "A" else (suck, suck_o)
            star_at = (center[0] + offset[0], center[1] + offset[1])
            if t % 13 == 0 and t < length - 30:
                if name == "A":
                    inside = (t // 13) % 3 != 2
                    aim = (star_at[0] + rnd.uniform(-22, 22), star_at[1] + rnd.uniform(-22, 22)) if inside else \
                        (center[0] - 120 + rnd.uniform(-20, 20), center[1] + 70 + rnd.uniform(-10, 10))
                else:
                    aim = (center[0] - 60, center[1] + rnd.uniform(-40, 40))
                dx, dy = aim[0] - gun[0], aim[1] - gun[1]
                dist = math.hypot(dx, dy)
                shots.append({"x": gun[0] + 30, "y": gun[1], "vx": dx / dist * 14, "vy": dy / dist * 14, "aim": aim})
            if name != "A":                                           # Trash-Tr0m's PullProjectiles: steer and eat
                for sh in shots:
                    ddx, ddy = mouth[0] - sh["x"], mouth[1] - sh["y"]
                    dist = math.hypot(ddx, ddy)
                    if dist < kt["EatRadius"]:
                        sh["dead"] = True
                        texts.append([mouth[0] - 18, mouth[1] - 30, "eaten", t, (200, 200, 210)])
                        continue
                    pull = 1.0
                    sh["vx"] += (ddx / dist * kt["ProjectilePullSpeed"] - sh["vx"]) * kt["ProjectileSteer"] * pull
                    sh["vy"] += (ddy / dist * kt["ProjectilePullSpeed"] - sh["vy"]) * kt["ProjectileSteer"] * pull
                if name == "before":                                  # 0.17.0: the lodged star's offset (its velocity) steered too
                    sx, sy = center[0] + offset[0], center[1] + offset[1]
                    ddx, ddy = mouth[0] - sx, mouth[1] - sy
                    dist = max(1.0, math.hypot(ddx, ddy))
                    offset[0] += (ddx / dist * kt["ProjectilePullSpeed"] - offset[0]) * kt["ProjectileSteer"]
                    offset[1] += (ddy / dist * kt["ProjectilePullSpeed"] - offset[1]) * kt["ProjectileSteer"]
            for sh in shots:
                if sh.get("dead"):
                    continue
                sh["x"] += sh["vx"]
                sh["y"] += sh["vy"]
                if name == "A" and math.hypot(sh["x"] - sh["aim"][0], sh["y"] - sh["aim"][1]) < 10:
                    sh["dead"] = True
                    near = math.hypot(sh["x"] - star_at[0], sh["y"] - star_at[1]) <= radius + 2
                    dmg = 40
                    if near:
                        texts.append([sh["x"] - 10, sh["y"] - 18, "%d" % round(dmg * (1 + bonus)), t, GOLD])
                        texts.append([sh["x"] + 14, sh["y"] - 18, "+20%", t, GOLD])
                        if flash <= flash_ticks - cooldown:
                            texts.append([star_at[0] - 14, star_at[1] - radius - 22, "ping!", t, (255, 240, 200)])
                        flash = flash_ticks
                    else:
                        texts.append([sh["x"] - 10, sh["y"] - 18, "%d" % dmg, t, (238, 241, 243)])
            shots[:] = [sh for sh in shots if not sh.get("dead") and -20 < sh["x"] < W + 20]
            if flash > 0:
                flash -= 1
            if t % 4 == 0:                                            # a frame every 4 ticks: a big scene, a lighter GIF
                img = base.copy()
                img.alpha_composite(body, (round(origin[0] - bo[0]), round(origin[1] - bo[1])))
                if name != "A":
                    dd = ImageDraw.Draw(img)
                    for n in range(10):                               # the suction's streaks, flowing into the mouth
                        a = n / 10 * math.tau * 0.5 + math.pi * 0.75
                        rr = 60 + ((t * 6 + n * 37) % 220)
                        x0, y0 = mouth[0] + math.cos(a) * rr, mouth[1] + math.sin(a) * rr * 0.6
                        x1, y1 = mouth[0] + math.cos(a) * (rr - 26), mouth[1] + math.sin(a) * (rr - 26) * 0.6
                        dd.line([x0, y0, x1, y1], fill=(190, 200, 220, 255), width=2)
                sx, sy = round((center[0] + offset[0]) / 2) * 2, round((center[1] + offset[1]) / 2) * 2
                weak_spot(img, sx, sy, (tick + t) / 60.0, flash / flash_ticks, radius, ks["ZoneMargin"])
                U.blit(img, star, sx - star.width // 2, sy - star.height // 2)
                U.put_player(img, gun[0] - 16, ground, True)
                dd = ImageDraw.Draw(img)
                for sh in shots:
                    dd.line([sh["x"] - sh["vx"] * 0.5, sh["y"] - sh["vy"] * 0.5, sh["x"], sh["y"]], fill=(255, 236, 150, 255), width=2)
                for tx in texts:
                    age = t - tx[3]
                    if age < 36:
                        U.text(img, (int(tx[0]), int(tx[1]) - age // 2), tx[2], small, tx[4])
                img = img.crop(crop)
                if name == "A":
                    U.text(img, (6, 4), "STAR OF HONOR: the weak spot lit (40 px: +20% there)", small, GOLD)
                    U.text(img, (6, 18), "a hit in it flashes, sparks and pings (every %d+ ticks)" % cooldown, small)
                elif name == "before":
                    U.text(img, (6, 4), "BEFORE (0.17.0): the suction dragged the star in", small, (255, 150, 120))
                    U.text(img, (6, 18), "its spot is kept in velocity; the pull rewrote it", small)
                else:
                    U.text(img, (6, 4), "AFTER (0.17.1): the suction takes only shots", small, (150, 236, 160))
                    U.text(img, (6, 18), "the lodged star stays where it struck", small)
                frames.append(img)
        tick += length
    U.save_gif(frames, OUT + "2026-12-04_items-star-of-honor.gif", ms=66, scale=2)


# ---------------------------------------------------------------------------------------------------------------------
# An elite's dodge
# ---------------------------------------------------------------------------------------------------------------------
def first_frame(sheet):
    """The top frame of a vertical sheet: rows down to the first empty row after content."""
    px = sheet.load()
    started = False
    for y in range(sheet.height):
        empty = all(px[x, y][3] == 0 for x in range(sheet.width))
        if not empty:
            started = True
        elif started:
            return sheet.crop((0, 0, sheet.width, y))
    return sheet


def scene_dodge(font, small):
    ke = U.consts("Content/Elites/EliteNPC.cs")
    percent = int(re.search(r"const uint DodgePercent = (\d+);", U.source("Content/Elites/EliteNPC.cs")).group(1))
    bandit = first_frame(U.load("Content/OldBrassTown/NPCs/BrassBandit.png")).transpose(Image.FLIP_LEFT_RIGHT)
    crowns = U.load("Content/Elites/EliteCrowns.png")
    crown = crowns.crop((0, 40, 26, 60))                              # Gold
    W, H, ground = 520, 220, 196
    base = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(base)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(214 - 40 * t), int(170 - 30 * t), int(110 - 20 * t), 255))
    d.rectangle([0, ground, W, H], fill=(196, 160, 98, 255))
    d.rectangle([0, ground, W, ground + 3], fill=(220, 190, 120, 255))
    enemy = (400, ground)
    gun = (90.0, ground - 26.0)
    rnd = random.Random(3)
    shots, texts, smoke = [], [], []
    frames = []
    seed, hits = rnd.randrange(1 << 32), 0
    for t in range(240):
        if t % 15 == 0 and t < 210:
            shots.append({"x": gun[0] + 28, "y": gun[1] + rnd.uniform(-3, 3)})
        for sh in shots:
            sh["x"] += 16
            if sh["x"] >= enemy[0] - 14 and not sh.get("done"):
                sh["done"] = True
                hits += 1                                             # EliteNPC.RollDodge: the shared sequence
                roll = (seed + hits * 0x9E3779B9) & 0xFFFFFFFF
                roll = ((roll ^ (roll >> 16)) * 0x85EBCA6B) & 0xFFFFFFFF
                roll = ((roll ^ (roll >> 13)) * 0xC2B2AE35) & 0xFFFFFFFF
                dodged = ((roll ^ (roll >> 16)) % 100) < percent
                if dodged:
                    sh["through"] = True                              # the strike returned 0: the bullet flies on
                    texts.append([enemy[0] - 26, ground - 96, "Dodged!", t, (170, 220, 255)])
                    texts.append([enemy[0] + 22, ground - 52, "whoosh", t, (240, 242, 246)])
                    for n in range(ke["DodgeSmoke"]):
                        smoke.append([enemy[0] + rnd.uniform(-14, 14), ground - rnd.uniform(6, 40), rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.2), t])
                else:
                    sh["dead"] = True
                    texts.append([enemy[0] - 22 + (hits % 3) * 14, ground - 84 - (hits % 2) * 8, "%d" % rnd.randint(36, 44), t, (255, 160, 80)])
        shots = [sh for sh in shots if not sh.get("dead") and sh["x"] < W + 20]
        if t % TPF:
            continue
        img = base.copy()
        U.blit(img, bandit, enemy[0] - bandit.width // 2, ground - bandit.height)
        U.blit(img, crown, enemy[0] - crown.width // 2, ground - bandit.height - 12 - crown.height)
        dd = ImageDraw.Draw(img)
        for sm in smoke:
            age = t - sm[4]
            if age < 30:
                x, y = sm[0] + sm[2] * age, sm[1] + sm[3] * age
                r = 3 + age // 6
                shade = 200 - age * 3
                dd.ellipse([x - r, y - r, x + r, y + r], fill=(shade, shade, shade + 6, 255))
        U.put_player(img, gun[0] - 16, ground, True)
        for sh in shots:
            dd.line([sh["x"] - 8, sh["y"], sh["x"], sh["y"]], fill=(255, 236, 150, 255), width=2)
        for tx in texts:
            age = t - tx[3]
            if age < 40:
                U.text(img, (int(tx[0]), int(tx[1]) - age // 2), tx[2], font if tx[2] == "Dodged!" else small, tx[4])
        U.text(img, (8, 6), "ELITE DODGE (%d%%): a dodged hit now shows \"Dodged!\", a whoosh and a puff" % percent, small, (255, 255, 255))
        U.text(img, (8, 22), "before 0.17.1 the shot just passed through, silent", small, (238, 241, 243))
        frames.append(img)
    U.save_gif(frames, OUT + "2026-12-04_enemies-elite-dodge.gif", ms=50, scale=2)


SCENES = {"water": scene_water, "star": scene_star, "dodge": scene_dodge}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(SCENES))
    a = ap.parse_args()
    font = ImageFont.truetype(U.FONT, 14)
    small = ImageFont.truetype(U.FONT, 11)
    for name in a.only.split(","):
        SCENES[name.strip()](font, small)


if __name__ == "__main__":
    main()
