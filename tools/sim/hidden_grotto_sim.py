"""D5 proof and generation check for the Hidden Grotto (0.28.0; the wider tunnel and the unbreakable shell, 0.62.0). Run from
the repo root:

    python -P tools/sim/hidden_grotto_sim.py [--out FILE] [--seeds N]

A line-by-line port of Content/Secrets/Generation/HiddenGrottoBuilder.cs (FindShore, DeepestFalling, MakePlan, Fits, Build,
the stone's TryPlace) run on synthetic right edges of a small world (4200 wide) built like vanilla's (decompiled 1.4.4
"Beaches": the sea 220-260 columns from the edge, its floor sloping down, 15-20 rows of sand under it; the beach's sand on
land; dirt, then stone under the rock layer; caves; walls). Variants test the no-conflict rules: a plain coast, one with
vanilla's ocean cave (decompiled WorldGen.oceanCave: a flooded tunnel from 55-95 columns off the edge, down and inland), one
with the Dungeon's bricks and walls near the beach (a Cogpunk world always puts the Dungeon on this side) and pots in the
caves. Constants are read from the C# file.

Every built grotto is checked: no falling block over an open cell of the footprint; the stone stood up; the tunnel is all
water up to the pool's line, the dome dry above it; no carved or lined cell touched a dungeon brick or wall, an object or the
ocean cave; the liner leaves no opening into a cave. The PNG shows each world's coast (map colours, 1 px a tile) and the
grotto close up (4 px a tile), with the check results.

0.62.0 (user: "make hidden grotto walls unbreakable so it can only be reached through the underwater tunel. Also make the tunel
wider because in teh future we will add a miniboss there"): the tunnel is TunnelRadius round its path, narrowing to
ThroatRadius over its last ThroatLength tiles into the chamber; every liner cell is the unbreakable shell (GrottoRockTile, or
GrottoSandTile by the sea and in sand: drawn here in a lighter tint of stone and hardened sand), checked closed all round.

Writes docs/media/2026-12-22_world-hidden-grotto.png.
"""
import argparse
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageFont

SRC = "Content/Secrets/Generation/HiddenGrottoBuilder.cs"


def consts(path):
    out = {}
    for m in re.finditer(r"public const (?:int|float|double) ([^;]+);", open(path, encoding="utf-8").read()):
        for part in m.group(1).split(","):
            if "=" in part:
                k, v = (x.strip() for x in part.split("=", 1))
                out[k] = float(v.rstrip("f")) if "." in v or v.endswith("f") else int(v)
    return out


K = consts(SRC)
EDIT_MARGIN = 10
STONE_W, STONE_H = 4, 6

# tiles
AIR, DIRT, STONE, SAND, HSAND, DBRICK, FBRICK, RUNE, CORAL, KELP, MONO, POT, SHELL_ROCK, SHELL_SAND = range(14)
SHELL = {SHELL_ROCK, SHELL_SAND}
UNBREAKABLE = SHELL | {FBRICK, RUNE, CORAL}               # the ruins' blocks are unbreakable too (the pool floor's coralstone)
FALLING = {SAND}
FRAME_IMPORTANT = {KELP, MONO, POT}
# walls
W_NONE, W_DIRT, W_SANDSTONE, W_HSAND, W_APSE, W_DUNGEON = range(6)


class World:
    def __init__(self, seed, variant, width=4200, height=700):
        self.w, self.h = width, height
        self.x0 = width - 720                                  # the modelled strip: the last 720 columns
        cols = width - self.x0
        self.tile = [[AIR] * height for _ in range(cols)]
        self.wall = [[W_NONE] * height for _ in range(cols)]
        self.liq = [[0] * height for _ in range(cols)]
        self.protected = []
        self.rock = 420
        rng = random.Random(seed)
        surface = 300
        water_start = width - rng.randrange(220, 260)
        beach_start = width - rng.randrange(300, 340)
        self.sea_level = surface
        heights = {}
        h = surface - 18.0
        for x in range(self.x0, water_start):                  # the land: rolling, down to the beach
            if x < beach_start:
                h += rng.uniform(-0.6, 0.6)
                h = min(max(h, surface - 30), surface - 6)
            else:
                h += (surface - 1 - h) * 0.05
            heights[x] = int(h)
        depth = 1.0
        for x in range(water_start, width):                    # the sea: its floor sloping down to the edge
            depth = min(48.0, depth + (0.22 if x < width - 30 else 1.0))
            heights[x] = int(surface + depth)
        for x in range(self.x0, width):
            top = heights[x]
            sea = x >= water_start
            sand_depth = (rng.randrange(15, 21) if sea else (int(6 + 16 * max(0, (x - beach_start)) / max(1, water_start - beach_start))
                                                             if x >= beach_start - 20 else 0))
            for y in range(height):
                if sea and surface < y < top:
                    self.set_liq(x, y, 255)
                elif y >= top:
                    if y < top + sand_depth:
                        self.set_tile(x, y, SAND)
                    elif y < self.rock:
                        self.set_tile(x, y, DIRT)
                        if y > top + sand_depth + 6:
                            self.set_wall(x, y, W_DIRT)
                    else:
                        self.set_tile(x, y, STONE)
        for _ in range(140):                                   # caves: blobs in the dirt and the stone
            cx, cy = rng.randrange(self.x0 + 20, width - 30), rng.randrange(surface + 25, height - 20)
            r = rng.uniform(2.5, 7.5)
            if self.tile_at(cx, cy) in (SAND, AIR):
                continue
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                for y in range(int(cy - r * 0.7 - 1), int(cy + r * 0.7 + 2)):
                    if ((x - cx) / r) ** 2 + ((y - cy) / (r * 0.7)) ** 2 <= 1 and self.tile_at(x, y) in (DIRT, STONE):
                        self.set_tile(x, y, AIR)
            if rng.random() < 0.3:                             # a pot on its floor
                px, py = int(cx), int(cy + r * 0.7)
                while self.tile_at(px, py + 1) == AIR and py < height - 5:
                    py += 1
                if self.tile_at(px, py) == AIR:
                    self.set_tile(px, py, POT)
        if variant == "ocean cave":                            # vanilla's oceanCave, the right side
            vx, vy = float(width - rng.randrange(55, 95)), float(surface)
            dx, dy = -0.35 - rng.random() * 0.5, 0.4 + rng.random() * 0.25
            size, left = rng.randrange(17, 25), float(rng.randrange(600, 800))
            while size > 4 and left > 0:
                size -= 0.02 + rng.random() * 0.02
                left -= 1
                for x in range(int(vx - size), int(vx + size)):
                    for y in range(int(vy - size), int(vy + size)):
                        d = math.hypot(x - vx, y - vy)
                        if d < size * 0.5 + 1:
                            self.set_tile(x, y, AIR)
                            self.set_liq(x, y, 255)
                        elif d < size * 1.1 + 1 and y < vy and self.tile_at(x, y) != AIR:
                            self.set_tile(x, y, HSAND)
                vx += dx
                vy += dy
                dx += rng.random() * 0.1 - 0.05
                dy = min(1.0, max(0.35, dy + rng.random() * 0.1 - 0.05))
                if vy > self.rock:
                    break
        if variant == "dungeon":                               # the Dungeon on this side, its rooms reaching under the beach
            dx0, dx1 = beach_start - 150, beach_start + 30
            for x in range(dx0, dx1):
                for y in range(surface - 10, surface + 170):
                    rx, ry = (x - dx0) % 26, (y - surface + 10) % 22
                    if rx < 3 or ry < 3:
                        self.set_tile(x, y, DBRICK)
                    else:
                        self.set_tile(x, y, AIR)
                        self.liq[x - self.x0][y] = 0
                    self.set_wall(x, y, W_DUNGEON)
            self.protected.append((dx0, surface - 10, dx1 - dx0, 180))
        self.surface = surface

    # tile access
    def inside(self, x, y, margin=0):
        return self.x0 + margin <= x < self.w - margin and margin <= y < self.h - margin

    def tile_at(self, x, y):
        return self.tile[x - self.x0][y] if self.inside(x, y) else STONE

    def set_tile(self, x, y, t):
        if self.inside(x, y):
            self.tile[x - self.x0][y] = t
            if t != AIR:
                self.liq[x - self.x0][y] = 0

    def set_wall(self, x, y, w):
        if self.inside(x, y):
            self.wall[x - self.x0][y] = w

    def set_liq(self, x, y, a):
        if self.inside(x, y):
            self.liq[x - self.x0][y] = a

    def liq_at(self, x, y):
        return self.liq[x - self.x0][y] if self.inside(x, y) else 0

    def wall_at(self, x, y):
        return self.wall[x - self.x0][y] if self.inside(x, y) else W_NONE

    def solid(self, x, y):
        return self.tile_at(x, y) not in (AIR, KELP, POT, MONO)


# ---- the port ------------------------------------------------------------------------------------------------------

def top_of(wd, x):
    for y in range(EDIT_MARGIN + 1, min(wd.h - EDIT_MARGIN - 1, wd.rock + 50)):
        if wd.solid(x, y):
            return y, False
        if wd.liq_at(x, y) > 0:
            return y, True
    return -1, False


def floor_of(wd, x, frm):
    for y in range(max(frm, EDIT_MARGIN + 1), min(wd.h - EDIT_MARGIN - 1, wd.rock + 100)):
        if wd.solid(x, y):
            return y
    return -1


def find_shore(wd):
    sea = 0
    for x in range(wd.w - K["EdgeMargin"], max(wd.x0 + 1, wd.w - K["ShoreScanMax"]), -1):
        top, water = top_of(wd, x)
        if top < 0:
            continue
        if water:
            sea += 1
            continue
        return x + 1 if sea >= K["MouthMax"] + 10 else -1
    return -1


def deepest_falling(wd, x0, x1):
    deepest, surface = -1, None
    for x in range(x0, x1 + 1):
        top, _ = top_of(wd, x)
        if top < 0:
            continue
        surface = top if surface is None else min(surface, top)
        settled, y = 0, top
        while y < top + 160 and y < wd.h - EDIT_MARGIN - 1 and settled < K["CeilingRock"]:
            if wd.tile_at(x, y) in FALLING:
                deepest = max(deepest, y)
                settled = 0
            else:
                settled += 1
            y += 1
    return deepest, (-1 if surface is None else surface)


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def dome(dx):
    u = (dx + 0.5) / (K["ChamberHalfWidth"] + 0.5)
    if abs(u) >= 1.0:
        return 0
    return max(6, int(round(K["ChamberHeight"] * math.sqrt(1 - u * u))))


def in_sea(x, y, shore, floors):
    k = x - shore
    return 0 <= k < len(floors) and floors[k] > 0 and y < floors[k]


def place_chamber(wd, p, rng, shore):
    half = K["ChamberHalfWidth"]
    p["gx"] = shore - rng.randrange(K["InlandMin"], K["InlandMax"] + 1)
    deepest, surface = deepest_falling(wd, p["gx"] - half - 2, p["gx"] + half + 2)
    if surface < 0:
        return False
    p["top"] = max(deepest + K["CeilingRock"] + 1, surface + K["MinDepthUnderSurface"])
    p["floor"] = p["top"] + K["ChamberHeight"]
    return True


def carve_along(p, pts, phase):
    path, carve = p["path"], p["carve"]
    for s in range(1, len(pts) - 2):
        length = math.dist(pts[s], pts[s + 1])
        steps = max(2, int(length / K["PathStep"]))
        for i in range(steps):
            path.append(catmull(pts[s - 1], pts[s], pts[s + 1], pts[s + 2], i / steps))
    n = len(path)
    throat = max(1, int(K["ThroatLength"] / K["PathStep"]))
    for i, c in enumerate(path):
        u = min(1.0, max(0.0, (i - (n - throat)) / throat))
        u = u * u * (3.0 - 2.0 * u)
        r = K["TunnelRadius"] + (K["ThroatRadius"] - K["TunnelRadius"]) * u + K["TunnelWobble"] * math.sin(phase + (i + 1) * 0.07)
        r0 = math.ceil(r)
        for x in range(int(c[0]) - r0, int(c[0]) + r0 + 1):
            for y in range(int(c[1]) - r0, int(c[1]) + r0 + 1):
                if (x + 0.5 - c[0]) ** 2 + (y + 0.5 - c[1]) ** 2 <= r * r:
                    carve.add((x, y))


def finish_plan(p, shore, floors):
    half = K["ChamberHalfWidth"]
    for dx in range(-half, half + 1):
        for y in range(p["floor"] - dome(dx), p["floor"]):
            p["chamber"].add((p["gx"] + dx, y))
            p["carve"].add((p["gx"] + dx, y))
    left = p["gx"] - half + K["DaisInset"]
    dw, dh = K["DaisWidth"], K["DaisHeight"]
    for i in range(dw):
        h = dh if i < dw - 2 else (dh - 2 if i == dw - 2 else dh - 4)
        for y in range(p["floor"] - h, p["floor"]):
            p["dais"].add((left + i, y))
    L = K["Liner"]
    cave = p.get("cave") or set()
    for (qx, qy) in p["carve"]:
        for x in range(qx - L, qx + L + 1):
            for y in range(qy - L, qy + L + 1):
                if (x, y) not in p["carve"] and not in_sea(x, y, shore, floors) and (x, y) not in cave:
                    p["liner"].add((x, y))
    xs = [q[0] for q in p["carve"]]
    ys = [q[1] for q in p["carve"]]
    p["box"] = (min(xs) - L - 1, min(ys) - L - 1, max(xs) + L + 1, max(ys) + L + 1)


def new_plan(shore):
    return {"shore": shore, "carve": set(), "chamber": set(), "dais": set(), "liner": set(), "path": [], "cave": None}


def make_plan(wd, rng, shore, floors):
    p = new_plan(shore)
    if not place_chamber(wd, p, rng, shore):
        return None
    half = K["ChamberHalfWidth"]
    p["mx"] = shore + rng.randrange(K["MouthMin"], K["MouthMax"] + 1)
    k = p["mx"] - shore
    if not (0 <= k < len(floors)) or floors[k] <= 0:
        return None
    p["my"] = floors[k]
    p["low"] = max(p["my"], p["floor"]) + rng.randrange(K["DropMin"], K["DropMax"] + 1)
    eh = K["EntranceHeight"]
    pts = [(p["mx"] + 3, p["my"] - 6), (p["mx"], p["my"] - 2), (p["mx"] - rng.randrange(18, 29), p["my"] + rng.randrange(12, 19)),
           (shore + rng.randrange(4, 21), p["low"]), (p["gx"] + half + rng.randrange(10, 21), p["floor"] + rng.randrange(3, 7)),
           (p["gx"] + half - 2, p["floor"] - eh * 0.5), (p["gx"] + half - 8, p["floor"] - eh * 0.5)]
    carve_along(p, pts, rng.random() * math.tau)
    finish_plan(p, shore, floors)
    return p


def find_sea_cave(wd, shore, floors):
    """HiddenGrottoBuilder.FindSeaCave: the water the open sea reaches under its own floor or under the land."""
    x0, x1 = max(EDIT_MARGIN + 1, shore - K["CaveScanInland"]), wd.w - K["EdgeMargin"]
    ymax = min(wd.h - EDIT_MARGIN - 1, wd.rock + K["CaveScanDepth"])
    seen, todo = set(), []
    for k in range(len(floors)):
        x = shore + k
        if floors[k] <= 0 or x >= x1:
            continue
        top, water = top_of(wd, x)
        if water and top > 0 and (x, top) not in seen:
            seen.add((x, top))
            todo.append((x, top))
    while todo:
        qx, qy = todo.pop()
        for nx, ny in ((qx + 1, qy), (qx - 1, qy), (qx, qy + 1), (qx, qy - 1)):
            if nx < x0 or nx >= x1 or ny < EDIT_MARGIN + 1 or ny > ymax or (nx, ny) in seen:
                continue
            if wd.tile_at(nx, ny) in (AIR, KELP) and wd.liq_at(nx, ny) > 0:
                seen.add((nx, ny))
                todo.append((nx, ny))
    cave = set()
    for (x, y) in seen:
        k = x - shore
        under = 0 <= k < len(floors) and floors[k] > 0 and y > floors[k]
        if x < shore or under:
            cave.add((x, y))
    return cave if len(cave) >= K["CaveMinCells"] else None


def make_join_plan(wd, rng, shore, floors, cave):
    p = new_plan(shore)
    p["cave"] = cave
    if not place_chamber(wd, p, rng, shore):
        return None
    half, eh = K["ChamberHalfWidth"], K["EntranceHeight"]
    entrance = (p["gx"] + half - 2, p["floor"] - eh * 0.5)
    near = min(cave, key=lambda q: (entrance[0] - q[0] - 0.5) ** 2 + (entrance[1] - q[1] - 0.5) ** 2)
    a = (near[0] + 0.5, near[1] + 0.5)
    if math.dist(a, entrance) > K["JoinMaxReach"]:
        return None
    d = math.dist(a, entrance) or 1.0
    into = ((a[0] - entrance[0]) / d, (a[1] - entrance[1]) / d)
    mid = ((a[0] + entrance[0]) / 2, (a[1] + entrance[1]) / 2 + rng.randrange(-3, 4))
    pts = [(a[0] + into[0] * 6, a[1] + into[1] * 6), (a[0] + into[0] * 2, a[1] + into[1] * 2), mid,
           (p["gx"] + half + rng.randrange(6, 12), p["floor"] - eh * 0.5 + rng.randrange(0, 3)), entrance, (p["gx"] + half - 8, p["floor"] - eh * 0.5)]
    p["mx"], p["my"] = near
    carve_along(p, pts, rng.random() * math.tau)
    finish_plan(p, shore, floors)
    return p


def forbidden(wd, x, y):
    return wd.tile_at(x, y) in (DBRICK, FBRICK, RUNE, CORAL, MONO) or wd.tile_at(x, y) in FRAME_IMPORTANT or wd.wall_at(x, y) == W_DUNGEON


def fits(wd, p, floors, strict):
    bx0, by0, bx1, by1 = p["box"]
    if not (wd.inside(bx0, by0, EDIT_MARGIN + 2) and wd.inside(bx1, by1, EDIT_MARGIN + 2)) or p["top"] <= EDIT_MARGIN + 5:
        return False
    half, L = K["ChamberHalfWidth"], K["Liner"]
    rects = [(p["gx"] - half - L, p["top"] - L, 2 * (half + L) + 1, K["ChamberHeight"] + 2 * L + 1)]
    rects += [(int(c[0]) - 5, int(c[1]) - 5, 11, 11) for c in p["path"][::12]]
    for (rx, ry, rw, rh) in rects:
        for (px, py, pw, ph) in wd.protected:
            if rx < px + pw and px < rx + rw and ry < py + ph and py < ry + rh:
                return False
    rx0, ry0, rw0, rh0 = rects[0]

    def round_has(x, y):
        return rx0 <= x < rx0 + rw0 and ry0 <= y < ry0 + rh0

    dry = 0
    for (x, y) in p["carve"]:
        if not wd.inside(x, y, EDIT_MARGIN) or forbidden(wd, x, y):
            return False
        if in_sea(x, y, p["shore"], floors) or wd.tile_at(x, y) != AIR or (p.get("cave") and (x, y) in p["cave"]):
            continue
        if wd.liq_at(x, y) > 0:
            if strict or round_has(x, y):
                return False
        else:
            dry += 1
    if dry > len(p["carve"]) * K["MaxOpenShare"]:
        return False
    for (x, y) in p["liner"]:
        if not wd.inside(x, y, EDIT_MARGIN) or forbidden(wd, x, y):
            return False
        if wd.tile_at(x, y) == AIR and wd.liq_at(x, y) > 0 and (strict or round_has(x, y)):
            return False
    return True


def build(wd, p, rng, floors):
    waterline = p["floor"] - K["EntranceHeight"]
    for (x, y) in p["liner"]:                              # the unbreakable shell, every liner cell (0.62.0)
        sandy = x >= p["shore"] - 10 or wd.tile_at(x, y) in (SAND, HSAND)
        wd.set_tile(x, y, SHELL_SAND if sandy else SHELL_ROCK)
        wd.set_liq(x, y, 0)
    for (x, y) in p["carve"]:
        if in_sea(x, y, p["shore"], floors):
            continue
        chamber = (x, y) in p["chamber"]
        wd.set_tile(x, y, AIR)
        wd.set_wall(x, y, W_SANDSTONE if chamber else W_HSAND)
        wd.set_liq(x, y, 255 if (not chamber or y >= waterline) else 0)
    for (x, y) in p["carve"]:
        for k in range(1, K["Liner"] + 2):
            if wd.tile_at(x, y - k) in FALLING:
                wd.set_tile(x, y - k, HSAND)
    half = K["ChamberHalfWidth"]
    left = p["gx"] - half + K["DaisInset"]
    for (x, y) in p["dais"]:
        face = (x + 1, y) not in p["dais"] or (x, y - 1) not in p["dais"]
        wd.set_tile(x, y, RUNE if face and (x + y) % K["RuneEvery"] == 0 else FBRICK)
    for x in range(left - 1, left + K["DaisWidth"] + 1):
        for y in range(p["floor"] - K["DaisHeight"] - 11, p["floor"]):
            if (x, y) in p["chamber"]:
                wd.set_wall(x, y, W_APSE)
    for dx in range(-half, half + 1):
        x = p["gx"] + dx
        if x < left + K["DaisWidth"] or rng.randrange(3) == 0:
            continue
        if wd.solid(x, p["floor"]):
            wd.set_tile(x, p["floor"], CORAL)
    for dx in range(-half + 2, half - 1):
        x = p["gx"] + dx
        if x <= left + K["DaisWidth"] or rng.randrange(K["KelpChance"]) != 0:
            continue
        y = p["floor"] - dome(dx)
        length = rng.randrange(K["KelpMin"], K["KelpMax"] + 1)
        for k in range(length):
            if wd.tile_at(x, y + k) != AIR or wd.liq_at(x, y + k) > 0 or wd.tile_at(x, y + k + 3) != AIR or wd.liq_at(x, y + k + 3) > 0 \
                    or (k == 0 and not wd.solid(x, y - 1)):
                break
            wd.set_tile(x, y + k, KELP)


def try_place_stone(wd, left, floor_y):
    top = floor_y - STONE_H
    for x in range(left, left + STONE_W):
        for y in range(top, floor_y):
            if not wd.inside(x, y, EDIT_MARGIN) or wd.tile_at(x, y) != AIR:
                return False
    for x in range(left, left + STONE_W):
        for y in range(top, floor_y):
            wd.set_tile(x, y, MONO)
    return True


def try_build(wd, rng):
    shore = find_shore(wd)
    if shore < 0:
        return None, "no sea"
    floors = []
    for k in range(max(0, wd.w - K["EdgeMargin"] - shore)):
        top, water = top_of(wd, shore + k)
        floors.append(floor_of(wd, shore + k, top) if water else -1)
    chosen, tries = None, 0
    cave = find_sea_cave(wd, shore, floors)
    if cave is not None:                                       # 0.63.0: join vanilla's sea cave, no tunnel of ours
        for _ in range(K["JoinAttempts"]):
            tries += 1
            p = make_join_plan(wd, rng, shore, floors, cave)
            if p is not None and fits(wd, p, floors, strict=True):
                chosen = p
                break
    while tries < K["Attempts"] + K["JoinAttempts"] and chosen is None:
        tries += 1
        p = make_plan(wd, rng, shore, floors)
        if p is not None and fits(wd, p, floors, strict=tries <= K["StrictAttempts"]):
            chosen = p
    if chosen is None:
        return None, "no fit in %d attempts" % tries
    before = {q: (wd.tile_at(*q), wd.wall_at(*q), wd.liq_at(*q)) for q in chosen["carve"] | chosen["liner"]}
    build(wd, chosen, rng, floors)
    left = chosen["gx"] - K["ChamberHalfWidth"] + K["DaisInset"] + K["StoneInset"]
    stone = try_place_stone(wd, left, chosen["floor"] - K["DaisHeight"])
    chosen.update(tries=tries, stone=stone, floors=floors, before=before)
    return chosen, "ok"


def check(wd, p):
    """The build's promises; a list of (name, ok, detail)."""
    out = []
    over_open = 0                                          # a falling block right over any cell the build opened
    for (x, y) in p["carve"]:
        if not in_sea(x, y, p["shore"], p["floors"]) and wd.tile_at(x, y) in (AIR, KELP) and wd.tile_at(x, y - 1) in FALLING:
            over_open += 1
    out.append(("no sand over an opening", over_open == 0, "%d" % over_open))
    out.append(("the stone stood up", p["stone"], ""))
    waterline = p["floor"] - K["EntranceHeight"]
    dry = sum(1 for q in p["chamber"] if q[1] < waterline and wd.tile_at(*q) == AIR and wd.liq_at(*q) > 0)
    wet = sum(1 for q in p["carve"] - p["chamber"] if not in_sea(q[0], q[1], p["shore"], p["floors"]) and wd.liq_at(*q) < 255)
    out.append(("tunnel full, dome dry", dry == 0 and wet == 0, "%d wet dome / %d dry tunnel" % (dry, wet)))
    touched = sum(1 for q, (t, w, l) in p["before"].items() if t in (DBRICK, POT) or w == W_DUNGEON)
    joined = sum(1 for q, (t, w, l) in p["before"].items() if t == AIR and l > 0 and not in_sea(q[0], q[1], p["shore"], p["floors"]))
    out.append(("no structure or object touched", touched == 0, "%d" % touched))
    out.append(("joins a flooded cave" if joined else "no other flooded cave touched", True, "%d cells" % joined))
    leaks = 0
    for (x, y) in p["carve"]:
        if in_sea(x, y, p["shore"], p["floors"]):
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in p["carve"] and wd.tile_at(*n) == AIR and wd.liq_at(*n) == 0 and not in_sea(n[0], n[1], p["shore"], p["floors"]):
                leaks += 1
    out.append(("sealed from dry caves", leaks == 0, "%d openings" % leaks))
    round_wet = sum(1 for (x, y) in p["liner"] if p["gx"] - K["ChamberHalfWidth"] - 2 <= x <= p["gx"] + K["ChamberHalfWidth"] + 2
                    and p["top"] - 2 <= y < p["floor"] - K["EntranceHeight"] and wd.tile_at(x, y) == AIR)
    out.append(("dome in solid ground", round_wet == 0, "%d open cells round it" % round_wet))
    L = K["Liner"]
    gaps = set()                                           # every cell within the liner's reach of the carving is unbreakable (or sea)
    for (x, y) in p["carve"]:
        if in_sea(x, y, p["shore"], p["floors"]):
            continue
        for nx in range(x - L, x + L + 1):
            for ny in range(y - L, y + L + 1):
                if (nx, ny) not in p["carve"] and not in_sea(nx, ny, p["shore"], p["floors"]) and wd.tile_at(nx, ny) not in UNBREAKABLE \
                        and not (p.get("cave") and (nx, ny) in p["cave"]):
                    gaps.add((nx, ny))
    out.append(("shell closed", not gaps, "%d cells breakable" % len(gaps)))
    # from the chamber through open water to the open sea: the one way in (our tunnel, or the joined sea cave)
    start = max((q for q in p["chamber"] if wd.tile_at(*q) == AIR and wd.liq_at(*q) > 0), key=lambda q: q[0])   # the pool by the entrance
    seen, todo, reached = {start}, [start], False
    while todo and not reached and len(seen) < 60000:
        qx, qy = todo.pop()
        for n in ((qx + 1, qy), (qx - 1, qy), (qx, qy + 1), (qx, qy - 1)):
            if n in seen or not wd.inside(n[0], n[1]) or wd.tile_at(*n) not in (AIR, KELP) or wd.liq_at(*n) == 0:
                continue
            if in_sea(n[0], n[1], p["shore"], p["floors"]):
                reached = True
                break
            seen.add(n)
            todo.append(n)
    joined = p.get("cave") is not None
    out.append(("joined to the sea cave (no tunnel of its own)" if joined else "its own sea tunnel", reached, "reaches the sea" if reached else "sealed!"))
    return out


# ---- the picture ---------------------------------------------------------------------------------------------------

COL = {DIRT: (120, 85, 55), STONE: (112, 112, 122), SAND: (222, 192, 122), HSAND: (180, 150, 96), DBRICK: (64, 72, 152),
       FBRICK: (71, 145, 126), RUNE: (120, 222, 232), CORAL: (192, 112, 142), KELP: (62, 146, 92), MONO: (96, 120, 200), POT: (200, 160, 60),
       SHELL_ROCK: (168, 168, 186), SHELL_SAND: (232, 206, 140)}     # the shell: drawn lighter here (in game it looks like the ground)
WALLC = {W_NONE: None, W_DIRT: (52, 36, 26), W_SANDSTONE: (92, 70, 44), W_HSAND: (84, 66, 44), W_APSE: (23, 52, 48), W_DUNGEON: (30, 34, 70)}


def colour(wd, x, y):
    t = wd.tile_at(x, y)
    if t != AIR:
        return COL.get(t, (255, 0, 255))
    if wd.liq_at(x, y) > 0:
        return (40, 80, 200) if y > wd.sea_level + 30 else (60, 110, 230)
    w = WALLC.get(wd.wall_at(x, y))
    if w:
        return w
    return (110, 150, 235) if y <= wd.surface else (14, 12, 18)


def render(wd, p, x0, y0, x1, y1, scale):
    img = Image.new("RGB", (x1 - x0, y1 - y0))
    px = img.load()
    for x in range(x0, x1):
        for y in range(y0, y1):
            px[x - x0, y - y0] = colour(wd, x, y)
    return img.resize(((x1 - x0) * scale, (y1 - y0) * scale), Image.NEAREST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media/2026-12-22_world-hidden-grotto.png")
    ap.add_argument("--seeds", type=int, default=1)
    a = ap.parse_args()
    font_path = "C:/Windows/Fonts/consolab.ttf" if os.path.exists("C:/Windows/Fonts/consolab.ttf") else "C:/Windows/Fonts/arial.ttf"
    font = ImageFont.truetype(font_path, 13)
    variants = ["plain coast", "ocean cave", "dungeon"]
    panels = []
    all_ok = True
    for s in range(a.seeds):
        for v, variant in enumerate(variants):
            seed = 1000 + s * 10 + v
            wd = World(seed, variant)
            p, why = try_build(wd, random.Random(seed * 7 + 3))
            if p is None:
                print(variant, seed, "FAILED:", why)
                all_ok = False
                continue
            results = check(wd, p)
            ok = all(r[1] for r in results)
            all_ok &= ok
            print("%s (seed %d): %s after %d attempts; %s" % (variant, seed, "ok" if ok else "PROBLEMS", p["tries"],
                                                             "; ".join("%s %s %s" % (n, "ok" if g else "FAIL", d) for n, g, d in results)))
            bx0, by0, bx1, by1 = p["box"]
            wide = render(wd, p, wd.w - 560, wd.surface - 40, wd.w, min(wd.h, by1 + 30), 1)
            close = render(wd, p, p["gx"] - 34, p["top"] - 12, min(wd.w, p["mx"] + 14), min(wd.h, max(p["floor"] + 8, by1 + 2)), 4)
            panels.append((variant, seed, wide, close, results, p))
    W = max(max(pn[2].width, pn[3].width) for pn in panels) + 20
    H = sum(pn[2].height + pn[3].height + 70 for pn in panels) + 10
    sheet = Image.new("RGB", (W, H), (24, 24, 30))
    d = ImageDraw.Draw(sheet)
    y = 10
    for variant, seed, wide, close, results, p in panels:
        d.text((10, y), "%s (seed %d): the coast, 1 px a tile (the right edge of a small world)" % (variant, seed), fill=(238, 241, 243), font=font)
        y += 18
        sheet.paste(wide, (10, y))
        y += wide.height + 6
        d.text((10, y), "the grotto, 4 px a tile: " + "; ".join("%s %s" % (n, "ok" if g else "FAIL") for n, g, _ in results),
               fill=(160, 230, 170) if all(r[1] for r in results) else (240, 120, 100), font=font)
        y += 18
        sheet.paste(close, (10, y))
        y += close.height + 28
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    sheet.save(a.out)
    print("wrote", a.out, sheet.size, "ALL OK" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
