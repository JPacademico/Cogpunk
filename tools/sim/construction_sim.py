"""D5 proof and housing check for the compacted structures (0.22.0). Run from the repo root:

    python -P tools/sim/construction_sim.py [--png docs/media/2026-12-07_qol-compacted-house-bridge.png]

1. The housing check: ConstructionPlan.HouseRows (read from the C#) is put on flat ground, both ways round, and vanilla's
   room test is replayed on it (decompiled 1.4.4 WorldGen.StartRoomCheck / CheckRoom: an 8-way flood from inside that
   stops at solid tiles and closed doors and counts them, at least 60 tiles, under 750, every open tile with a house wall
   or a solid tile within 2 tiles each way; RoomNeeds: a table, a chair, a torch and a door among the tiles met;
   ScoreRoom: a floor tile with solid floor either side and no solid tile in the 3x3 above, scoring above 0).
   Exit 1 if either orientation fails.
2. The picture: the two icons, the house and the bridge as the game builds them, and the preview over a hill that cuts
   into a house's footprint (brass cells clear, ember cells blocked: it can't be used there).
"""
import argparse
import re
import sys

from PIL import Image, ImageDraw, ImageFont

SRC = open("Content/QualityOfLife/Construction/ConstructionPlan.cs", encoding="utf-8").read()
ROWS = re.findall(r'^\s*"([#DWTCL]+)",\s*$', SRC[SRC.index("HouseRows"):], re.M)[:6]
BRIDGE = int(re.search(r"BridgeLength = (\d+)", SRC).group(1))
assert len(ROWS) == 6 and all(len(r) == 10 for r in ROWS), ROWS

AIR, DIRT, WOOD, DOOR, TABLE, CHAIR, TORCH, PLATFORM = range(8)
SOLID = {DIRT, WOOD, DOOR, PLATFORM}                        # Main.tileSolid (platforms are solid and solid-top)
SOLID_TOP = {PLATFORM, TABLE}


def build_world(door_right):
    w, h = 40, 30
    tiles = [[AIR] * w for _ in range(h)]
    walls = [[False] * w for _ in range(h)]
    ground = 20
    for y in range(ground + 1, h):
        for x in range(w):
            tiles[y][x] = DIRT
    left, top = 15, ground - 5
    furniture = {}
    for r, row in enumerate(ROWS):
        for c in range(10):
            ch = row[9 - c] if door_right else row[c]
            x, y = left + c, top + r
            if ch == "#":
                tiles[y][x] = WOOD
            elif ch == "D":
                tiles[y][x] = DOOR
            else:
                walls[y][x] = True
                if ch == "T":
                    tiles[y][x] = TABLE
                elif ch == "C":
                    tiles[y][x] = CHAIR
                elif ch == "L":
                    tiles[y][x] = TORCH
    return tiles, walls, (left, top)


def room_check(tiles, walls, sx, sy):
    h, w = len(tiles), len(tiles[0])
    seen, house_tiles, stack = set(), set(), [(sx, sy)]
    ok = True
    while stack and ok:
        x, y = stack.pop()
        if (x, y) in seen:
            continue
        seen.add((x, y))
        if len(seen) >= 750:
            return False, "too big", seen, house_tiles
        t = tiles[y][x]
        if t != AIR:
            house_tiles.add(t)
            if t in SOLID and t not in SOLID_TOP or t == DOOR:
                continue
            if t == PLATFORM:
                continue
        horiz = any(walls[y][x + k] or tiles[y][x + k] in SOLID for k in range(-2, 3) if 0 <= x + k < w)
        vert = any(walls[y + k][x] or tiles[y + k][x] in SOLID for k in range(-2, 3) if 0 <= y + k < h)
        if not (horiz and vert):
            return False, "hole in wall too big at (%d, %d)" % (x, y), seen, house_tiles
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    stack.append((x + dx, y + dy))
    if len(seen) < 60:
        return False, "too small (%d)" % len(seen), seen, house_tiles
    needs = {TABLE: "table", CHAIR: "chair", TORCH: "torch", DOOR: "door"}
    missing = [n for t, n in needs.items() if t not in house_tiles]
    if missing:
        return False, "missing " + ", ".join(missing), seen, house_tiles
    return True, "%d tiles" % len(seen), seen, house_tiles


def home_spot(tiles, seen):
    xs = [x for x, _ in seen]
    ys = [y for _, y in seen]
    for x in range(min(xs) + 1, max(xs)):
        for y in range(min(ys) + 2, max(ys) + 2):
            if y >= len(tiles) or tiles[y][x] not in SOLID or tiles[y][x] in SOLID_TOP:
                continue
            if tiles[y][x - 1] not in SOLID or tiles[y][x + 1] not in SOLID:
                continue
            above = [tiles[yy][xx] for xx in (x - 1, x, x + 1) for yy in (y - 3, y - 2, y - 1)]
            if any(a in SOLID and a not in SOLID_TOP for a in above):
                continue
            if all((x, y - m) in seen for m in (1, 2, 3)):
                return x, y
    return None


COL = {DIRT: (120, 92, 60), WOOD: (146, 86, 42), DOOR: (76, 40, 22), TABLE: (180, 116, 60), CHAIR: (212, 154, 90),
       TORCH: (255, 199, 90), PLATFORM: (180, 116, 60)}
WALL = (110, 60, 30)


def draw_tiles(d, tiles, walls, ox, oy, s):
    for y, row in enumerate(tiles):
        for x, t in enumerate(row):
            r = [ox + x * s, oy + y * s, ox + x * s + s - 1, oy + y * s + s - 1]
            if walls[y][x]:
                d.rectangle(r, fill=WALL)
            if t != AIR:
                d.rectangle(r if t != PLATFORM else [r[0], r[1], r[2], r[1] + s // 3], fill=COL[t])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", default="docs/media/2026-12-07_qol-compacted-house-bridge.png")
    a = ap.parse_args()
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 15)
    results = []
    worlds = []
    for door_right in (False, True):
        tiles, walls, (left, top) = build_world(door_right)
        ok, why, seen, _ = room_check(tiles, walls, left + 5, top + 3)
        spot = home_spot(tiles, seen) if ok else None
        valid = ok and spot is not None
        results.append(valid)
        print("door %-5s: %s (%s), home spot %s" % ("right" if door_right else "left", "VALID HOUSING" if valid else "INVALID", why, spot))
        worlds.append((tiles, walls, left, top, valid, why))
    s = 10
    out = Image.new("RGB", (900, 430), (128, 178, 236))
    d = ImageDraw.Draw(out)

    def label(x, y, text, fill=(238, 241, 243)):
        for ox, oy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            d.text((x + ox, y + oy), text, fill=(21, 22, 28), font=font)
        d.text((x, y), text, fill=fill, font=font)

    for i, (tiles, walls, left, top, valid, why) in enumerate(worlds):
        ox, oy = 10 + i * 300, 40
        sub = [row[left - 3:left + 13] for row in tiles[top - 2:top + 9]]
        subw = [row[left - 3:left + 13] for row in walls[top - 2:top + 9]]
        draw_tiles(d, sub, subw, ox, oy, s * 2)
        label(ox, oy - 30, "house, door %s: %s" % ("right" if i else "left", "valid housing" if valid else "INVALID"))
        label(ox, oy + 225, why + ", table/chair/torch/door")
    # the bridge
    bx, by = 620, 60
    label(bx, by - 30, "bridge: %d platforms (%d tiles)" % (BRIDGE, BRIDGE))
    for k in range(BRIDGE):
        x = bx + (k % 25) * 10
        y = by + (k // 25) * 20
        d.rectangle([x, y, x + 9, y + 3], fill=COL[PLATFORM])
    # the preview over a hill
    px, py = 620, 160
    label(px, py - 30, "preview over a hill: it can't be used")
    hill = lambda c: 3 if c >= 7 else 0                    # columns 7+ have ground 3 tiles higher
    for r in range(6):
        for c in range(10):
            ground_here = r >= 6 - hill(c)
            col = (236, 113, 40) if ground_here else (223, 185, 78)
            role = ROWS[r][c]
            solid = role in "#D"
            x0, y0 = px + c * 20, py + r * 20
            d.rectangle([x0, y0, x0 + 19, y0 + 19], fill=tuple(int(v * (0.55 if solid else 0.35) + b * (0.45 if solid else 0.65))
                                                                   for v, b in zip(col, (128, 178, 236))))
            if ground_here:
                d.rectangle([x0 + 2, y0 + 2, x0 + 17, y0 + 17], outline=(120, 92, 60))
    for k, name in enumerate(("CompactedHouse", "CompactedBridge")):
        icon = Image.open("Content/QualityOfLife/Construction/%s.png" % name).convert("RGBA").resize((64, 64), Image.NEAREST)
        out.paste(icon, (620 + k * 80, 330), icon)
    label(620, 400, "51 Wood + 2 Torches / 25 Wood")
    out.save(a.png)
    print("wrote", a.png)
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
