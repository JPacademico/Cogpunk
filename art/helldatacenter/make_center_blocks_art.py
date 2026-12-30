"""Source for the Hellish Data Center's blocks and walls (D4, 0.98.0). Run from the repo root:

    python -P art/helldatacenter/make_center_blocks_art.py [--preview FILE]

Hell's own iron, hammered and riveted by the cog cult: a dark red-grey plate, brass where it mattered to them, fire under the gratings and fel light in the floors. Everything at 1x from
art/palettes/cogpunk.gpl's ramps, exported at 2x.

Blocks (the standard 16 x 15 frame terrain sheet, three seamless variants, outlined on exposed sides only; tools/check_tile_seams.py):
    InfernalPlatingTile   hammer marks and rivets, here and there a hot crack
    CultBrassTile         brass with studs and a small cog cut into it
    HellGrateTile         bars over fire; _Glow: the fire
    FelConduitTile        plating; FelConduitTile_Line: the channel cut into it and _Glow: what runs in it, by which neighbours it goes on to (16 frames: 1 up, 2 left, 4 right, 8 down)
HellCatwalkTile (vanilla's platform frames): black iron with brass bolts.
Walls (vanilla's wall frames; each sheet holds one picture 5 x 3 tiles large, 4 x 3 for the glass; CenterWall picks the piece by the wall's place in the map):
    InfernalPanelWallTile   riveted plates, a pipe and a run of cable
    ServerRackWallTile      drawers of machines; _Glow: their lamps
    CultMasonryWallTile     dark ashlar between ribs
    LiftShaftWallTile       braced girders and two rails
    ScorchedBrickWallTile   brick with embers in its joints; _Glow: the embers
    HellWindowWallTile      an iron lattice, nothing between it: the Underworld is seen through it
    StainedGlassWallTile    fel green and amber glass in lead; _Glow: the light in it
    WallSconce              the lamps on the walls: an ember behind bars, fel fire in a brass cup (2 pieces); _Glow
    WindowFrame             the brass-edged stone round an opening (9 pieces: 3 x 3, its middle empty)
"""
import argparse
import json
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "disposalfacility"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
import make_facility_blocks_art as fb  # noqa: E402
from make_coghaven_art import WALL_LOOKUP  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/HellDataCenter/"
NAGA, STEEL, GILT, EMBER, FELL, CRIM, COPPER, BONE = (RAMP[k] for k in ("nagascale", "steel", "gilt", "ember", "fellfire", "crimson", "copper", "ivory"))
fb.WHERE.clear()
for _r in (NAGA, STEEL, GILT, EMBER, FELL, CRIM, COPPER):
    for _i, _c in enumerate(_r):
        fb.WHERE.setdefault(tuple(_c), (_r, _i))
export, noise = fb.export, fb.noise
K = {**{str(i): NAGA[i] for i in range(7)}, "e": EMBER[1], "f": EMBER[2], "s": STEEL[3], "S": STEEL[5], "c": CRIM[1],
     "a": GILT[1], "b": GILT[2], "g": GILT[3], "h": GILT[4], "i": GILT[5], "y": GILT[6], "Y": GILT[7], "Z": GILT[8]}


def read(rows):
    assert len(rows) == 8 and all(len(r) == 8 for r in rows), rows
    return [[K[ch] for ch in r] for r in rows]


PLATING = [read(r) for r in (
    ("33333333",
     "33543333",
     "33423334",
     "33333432",
     "43333323",
     "32333333",
     "33335433",
     "33334233"),
    ("33334333",
     "33333233",
     "35433333",
     "34233354",
     "33333342",
     "33343333",
     "43332333",
     "23333333"),
    ("33333333",
     "3433354e",
     "3323342e",
     "33333ce3",
     "3333ce33",
     "3543c333",
     "34233333",
     "33333433"))]
BRASS = [read(r) for r in (                                    # a cog cut into it; two bolts; a smaller cog
    ("ggggggga",
     "ggabbagg",
     "gahgghbg",
     "ggggggga",
     "ggggaagg",
     "gggabbbg",
     "ggggggga",
     "gggggggg"),
    ("gggggggg",
     "ggagaggg",
     "gabibagg",
     "ggiyibgg",
     "gabibagg",
     "ggagaggg",
     "gggggggg",
     "ggggghgg"),
    ("gggghggg",
     "gggggggg",
     "giyggggg",
     "gybggiyg",
     "ggggggbg",
     "gggggggg",
     "gghggggg",
     "gggggggg"))]
BRASS[0] = read(("ggggghgg", "gagagagg", "ggbbbggg", "abyibagg", "gbiagbgg", "abbgbagg", "ggbbbggg", "gagagagg"))


def grate(seed):
    out = []
    for y in range(8):
        row = []
        for x in range(8):
            u, v = (x + 3) % 4, (y + 1) % 4                     # the bars stand inside a tile, so no tile's edge is one
            if v == 3:
                row.append(STEEL[2] if u != 1 else STEEL[1])
            elif u == 0:
                row.append(STEEL[3])
            elif u == 1:
                row.append(STEEL[0])
            else:
                row.append(CRIM[2])
        out.append(row)
    if seed == 1:
        out[4][4], out[1][0] = STEEL[4], STEEL[2]
    if seed == 2:
        out[1][4], out[6][0] = STEEL[4], STEEL[2]
    return out


GRATE = [grate(k) for k in range(3)]


def grate_glow(variants):
    """The fire between the bars, where no side is open to the air within two pixels."""
    table = json.load(open("art/templates/terrain_exposure.json"))
    sheet = Image.new("RGBA", (16 * 9, 15 * 9))
    px = sheet.load()
    for key, exposure in table.items():
        fx, fy = (int(v) for v in key.split(","))
        top, right, bottom, left = (ch != "-" for ch in exposure)
        for y in range(8):
            for x in range(8):
                u, v = (x + 3) % 4, (y + 1) % 4
                if v == 3 or u < 2 or top and y < 2 or bottom and y > 5 or left and x < 1 or right and x > 6:
                    continue
                n = noise(x + fx * 8, y + fy * 8, 5)
                px[fx * 9 + x, fy * 9 + y] = tuple(EMBER[3] if v == 2 and n > 0.90 else EMBER[2] if v == 2 or n > 0.78 else EMBER[1]) + (255,)
    return sheet


def conduit_line():
    """(channel, light): 16 frames on a 9 px stride."""
    channel, light = Image.new("RGBA", (16 * 9, 9)), Image.new("RGBA", (16 * 9, 9))
    a, b = channel.load(), light.load()
    for f in range(16):
        up, left, right, down = f & 1, f & 2, f & 4, f & 8
        for y in range(8):
            for x in range(8):
                ax, ay = min(abs(x - 3), abs(x - 4)), min(abs(y - 3), abs(y - 4))
                arms = [ax <= 1 and (y <= 4 and up or y >= 3 and down), ay <= 1 and (x <= 4 and left or x >= 3 and right), ax <= 1 and ay <= 1]
                if not any(arms):
                    continue
                core = ax == 0 and (y <= 4 and up or y >= 3 and down) or ay == 0 and (x <= 4 and left or x >= 3 and right) or ax == 0 and ay == 0
                a[f * 9 + x, y] = tuple(FELL[0] if core else NAGA[0]) + (255,)
                if core:
                    lit = x == 3 and ax == 0 and (up or down) and not (left or right) or y == 3 and ay == 0
                    b[f * 9 + x, y] = tuple(FELL[6] if lit else FELL[4]) + (255,)
        if bin(f).count("1") >= 3 or f == 0:                         # a stud where lines meet or end
            for x, y, c in ((3, 3, FELL[7]), (4, 3, FELL[6]), (3, 4, FELL[6]), (4, 4, FELL[4])):
                b[f * 9 + x, y] = tuple(c) + (255,)
    return channel, light


def catwalk():
    """27 frames on a 9 px stride, as vanilla's platforms (see the facility's)."""
    sheet = Image.new("RGBA", (27 * 9, 9))
    px = sheet.load()
    for f in range(27):
        left_end, right_end = f in (2, 5, 7), f in (1, 5, 6)
        wall_left, wall_right = f in (3, 6), f in (4, 7)
        for x in range(8):
            col = [NAGA[5], NAGA[3], NAGA[2] if x % 4 != 3 else STEEL[0], STEEL[0]]
            if x % 8 == 2:
                col[0], col[1] = GILT[7], GILT[4]
            if x % 4 == 1:
                col[2] = NAGA[4]
            for y, c in enumerate(col):
                px[f * 9 + x, y] = tuple(c) + (255,)
        if left_end or right_end:
            for y in range(4):
                px[f * 9 + (0 if left_end else 7), y] = tuple(STEEL[0] if y else NAGA[3]) + (255,)
            if f == 5:
                px[f * 9 + 7, 0], px[f * 9 + 7, 1] = tuple(NAGA[3]) + (255,), tuple(STEEL[0]) + (255,)
        for on, x0, step in ((wall_left, 0, 1), (wall_right, 7, -1)):
            if on:
                for k in range(4):
                    for y in range(4, 8 - k):
                        px[f * 9 + x0 + step * k, y] = tuple(NAGA[4] if y == 7 - k else STEEL[0]) + (255,)
    return sheet


# ---- the walls: one picture of 40 x 24 px (5 x 3 tiles); a function gives (colour, lit) ---------------------------------------------------------------------------------------

def panels(x, y):
    u = x % 20
    pipe = {5: 3, 6: 2, 7: 0}.get(y)
    if pipe is not None:
        if x in (12, 13, 14):
            return GILT[[3, 2, 1][x - 12]] if y < 7 else NAGA[0]             # a clamp
        return NAGA[pipe]
    cable = y - 17 - (1 if 6 < x % 40 < 30 else 0)
    if cable in (0, 1, 2) and x not in (33, 34):
        return (STEEL[1], NAGA[0], STEEL[0])[cable] if (x + cable) % 7 else STEEL[0]
    if x in (33, 34) and 16 <= y <= 21:
        return GILT[2] if x == 33 else GILT[1]
    if u == 0:
        return STEEL[0]
    if u == 1:
        return NAGA[2]
    if (u, y) in ((4, 1), (16, 1), (4, 12), (16, 12), (4, 22), (16, 22)):
        return NAGA[4]
    if (u, y) in ((5, 2), (17, 2), (5, 13), (17, 13), (5, 23), (17, 23)):
        return NAGA[0]
    if y == 11 and u > 1:
        return NAGA[0]
    if y == 12 and u > 1:
        return NAGA[2]
    n = noise(x // 2, y, 3)
    return NAGA[1] if n < 0.93 else NAGA[0]


def racks(x, y):
    """Two cabinets of 20 x 24: a frame, five drawers of 4 px with a grille, a handle and lamps."""
    u, cab = x % 20, x // 20
    if u in (0, 19):
        return STEEL[0]
    if u in (1, 18):
        return STEEL[2] if u == 1 else STEEL[1]
    if y in (0, 1):
        return STEEL[0] if y == 0 else NAGA[1]
    if y == 23:
        return STEEL[0]
    d, v = (y - 2) // 4, (y - 2) % 4
    if v == 3:
        return STEEL[0]
    if v == 0:
        return STEEL[2] if u not in (2, 17) else STEEL[1]
    if u in (2, 17):
        return STEEL[0]
    if 11 <= u <= 15:
        return STEEL[0] if (u + v) % 2 else STEEL[1]                          # the grille
    if u in (3, 4):
        return GILT[2] if v == 1 else GILT[1]                                 # the handle
    return STEEL[1]


def rack_lamps(x, y):
    u, cab = x % 20, x // 20
    d, v = (y - 2) // 4, (y - 2) % 4
    if v != 1 or not 0 <= d < 5 or u not in (6, 7, 9):
        return None
    k = (d * 3 + cab * 2 + u) % 7
    if u == 9:
        return EMBER[2] if k in (1, 4) else FELL[5] if k == 2 else None
    return FELL[4] if k in (0, 2, 3, 5) else FELL[6] if k == 6 else None


def masonry(x, y):
    u = x % 40
    rib = {0: 0, 1: 2, 2: 3, 3: 2, 4: 1, 5: 0}.get(u)
    if rib is not None:
        if y in (10, 11, 12) and u in (1, 2, 3, 4):
            return GILT[[2, 1, 0][y - 10]] if u < 4 else GILT[0]              # a brass ring round each rib
        return NAGA[rib]
    course, v = y // 8, y % 8
    off = (0, 6, 3)[course]
    a = (u - 6 + off) % 12
    if v == 7 or a == 0:
        return NAGA[0]
    if v == 0 or a == 1:
        return NAGA[2] if noise((u - 6 + off) // 12, course, 8) > 0.35 else NAGA[1]
    n = noise(x, y, 4)
    return NAGA[0] if n > 0.95 else NAGA[2] if n < 0.025 else NAGA[1]


def shaft(x, y):
    u = x % 20
    if u in (0, 1, 2, 3):                                                        # a rail, toothed
        if u == 3 and y % 4 < 2:
            return STEEL[2]
        return STEEL[[0, 3, 2, 0][u]]
    a = (u - 4)                                                                   # an X of braces 16 wide, 24 tall
    p, q = a * 24 / 16, 24 - a * 24 / 16
    for k, line in enumerate((p, q)):
        if abs(y + 0.5 - line) < 1.3:
            return STEEL[2] if k == 0 else STEEL[1]
        if abs(y - 0.8 - line) < 1.0:
            return STEEL[0]
    if y in (0, 23):
        return STEEL[2] if y == 0 else STEEL[0]
    return NAGA[0] if noise(x, y, 6) < 0.8 else STEEL[0]


def brick(x, y):
    course, v = y // 4, y % 4
    a = (x + (course % 2) * 5) % 10
    if v == 3 or a == 9:
        return CRIM[0] if noise(x // 3, y, 12) > 0.4 else NAGA[0]
    n = noise((x + (course % 2) * 5) // 10, course, 13)
    base = 2 if n > 0.8 else 1 if n > 0.25 else 0
    if v == 0:
        base = min(2, base + 1)
    return (NAGA[0], NAGA[1], NAGA[2])[base]


def brick_embers(x, y):
    course, v = y // 4, y % 4
    a = (x + (course % 2) * 5) % 10
    hot = noise(x // 5, y // 5, 21)
    if (v == 3 or a == 9) and hot > 0.80:
        return EMBER[2] if noise(x, y, 22) > 0.72 else EMBER[1] if noise(x, y, 23) > 0.3 else EMBER[0]
    return None


def lattice(x, y):
    """Iron between the panes, nothing in them."""
    u = x % 20
    if u in (0, 1):
        return NAGA[3] if u == 0 else NAGA[0]
    if y in (0, 1):
        return NAGA[2] if y == 0 else NAGA[0]
    if u == 10 or y == 12:
        return NAGA[1]
    return None


def pane(x, y):
    """(colour, lit) of the glass: windows of 16 x 24. A rose, a cog round an eye, over a flame, in a lattice of green panes; every other window has them the other way up."""
    k, u = x // 16 % 2, x % 16
    v = y % 24
    if u in (0, 15) or u in (1, 14) and v % 6 == 0:
        return STEEL[0], None
    cx, cy = u - 7.5, v - (7.5 if k == 0 else 8.5)
    d, a = math.hypot(cx, cy), math.degrees(math.atan2(cy, cx)) % 360
    tooth = (a + 22.5) % 45 < 24
    if d <= 1.3:
        return CRIM[0], None
    if d <= 2.6:
        return GILT[8], GILT[9]
    if d <= 3.4:
        return STEEL[0], None
    if d <= 5.0:
        return (GILT[6], GILT[7]) if cy < 0 else (GILT[5], GILT[6])
    if d <= 6.4 and tooth:
        return GILT[4], GILT[5]
    if d <= 7.2:
        return STEEL[0], None
    fy = v - 23.5
    wide = 4.6 * math.sin(min(1.0, max(0.0, -fy / 8.5)) * math.pi) ** 0.8 * (1.0 if -fy < 3.4 else 0.86)
    if -8.0 < fy and abs(cx) <= wide + 0.3:
        if abs(cx) > wide - 0.7:
            return STEEL[0], None
        return ((GILT[8], GILT[8]) if abs(cx) < wide - 2.4 and fy > -5 else (EMBER[2], EMBER[2]))
    p, q = (u + v) % 8, (u - v) % 8
    if p == 7 or q == 7:
        return STEEL[0], None
    n = noise((u + v) // 8 + k * 9, (u - v) // 8, 31)
    m = 1 if n < 0.35 else 2 if n < 0.75 else 3
    return FELL[m], FELL[m + 1]


def glass(x, y):
    return pane(x, y)[0]


def glass_light(x, y):
    return pane(x, y)[1]


def wall_sheet(texture, wide=40, edges=True):
    """The whole ones (styles 15-19 x three variants) hold the picture's pieces; an edge can't know its column: it takes the third one's, a plain one, and only its own tile (what it would lay over its
    neighbours would not be theirs: a row of ribs along every floor). A texture may leave a pixel empty (None)."""
    sheet = Image.new("RGBA", (13 * 18, 5 * 18))
    px = sheet.load()
    for style, frames in WALL_LOOKUP.items():
        bits = 15 if style >= 15 else style
        up, left, right, down = bool(bits & 1), bool(bits & 2), bool(bits & 4), bool(bits & 8)
        for variant, (fx, fy) in enumerate(frames):
            a, b = style - 15 if style >= 15 else 2, variant
            for y in range(0 if up else 4, 16 if down else 12):
                for x in range(0 if left else 4, 16 if right else 12):
                    if style < 15 and not (4 <= x < 12 and 4 <= y < 12):
                        continue
                    edge = edges and (not up and y == 4 or not down and y == 11 or not left and x == 4 or not right and x == 11)
                    c = NAGA[0] if edge else texture((a * 8 + x - 4) % wide, (b * 8 + y - 4) % 24)
                    if c is not None:
                        px[fx * 18 + x, fy * 18 + y] = tuple(c) + (255,)
    return sheet


def light_sheet(texture, wide=40):
    """The lights of a wall's picture alone, a plain picture of 5 (4) x 3 tiles (CenterWall draws the piece itself, one tile of it)."""
    im = Image.new("RGBA", (wide, 24))
    for y in range(24):
        for x in range(wide):
            c = texture(x, y)
            if c is not None:
                im.putpixel((x, y), tuple(c) + (255,))
    return im


def window_frame():
    """9 pieces of a tile each, 3 x 3 on a 9 px stride: what lies along an opening's left, top, right and bottom sides and in its corners, 4 px of stone with a brass lip."""
    im = Image.new("RGBA", (27, 27))
    px = im.load()
    band = (NAGA[1], NAGA[3], NAGA[2], GILT[2])                                    # from the wall to the opening
    dark = (NAGA[0], NAGA[2], NAGA[1], GILT[0])
    for j in range(3):
        for i in range(3):
            for y in range(8):
                for x in range(8):
                    dx = x if i == 0 else 7 - x if i == 2 else 9
                    dy = y if j == 0 else 7 - y if j == 2 else 9
                    d = min(dx, dy)
                    if d > 3:
                        continue
                    lit = (dx <= dy and i == 0) or (dy < dx and j == 0)
                    c = (band if lit else dark)[d]
                    if d in (0, 1, 2) and ((x if dy < dx else y) + (j if dy >= dx else i) * 8) % 8 == 5 and d == 1:
                        c = NAGA[0]                                                  # a joint between its stones
                    px[i * 9 + x, j * 9 + y] = tuple(c) + (255,)
    return im


def sconces():
    """(lamp, its light): two of a tile each on a 9 px stride."""
    key = {**{str(i): NAGA[i] for i in range(7)}, "g": GILT[5], "G": GILT[7], "h": GILT[3], "k": NAGA[0], "e": EMBER[2], "E": EMBER[3], "w": GILT[9], "f": FELL[4], "F": FELL[6], "W": FELL[7], "d": FELL[3]}
    rows = (("..6543..", ".5keEk3.", ".5EwEe3.", ".5keEk3.", ".54k432.", "..5432..", "...hg...", "...h...."), ("...F....", "..fWf...", "..FWFd..", "..dFf...", ".GGggghh", "..Ggggh.", "...gh...", "...h...."))
    art, light = Image.new("RGBA", (18, 9)), Image.new("RGBA", (18, 9))
    for n, r in enumerate(rows):
        for y, line in enumerate(r):
            for x, ch in enumerate(line):
                if ch in key:
                    art.putpixel((n * 9 + x, y), tuple(key[ch]) + (255,))
                    if ch in "eEwfFWd":
                        light.putpixel((n * 9 + x, y), tuple(key[ch]) + (255,))
    return art, light


BLOCKS = {"InfernalPlating": (PLATING, NAGA[0]), "CultBrass": (BRASS, GILT[0]), "HellGrate": (GRATE, STEEL[0]), "FelConduit": (PLATING[:2] + PLATING[:1], NAGA[0])}
WALLS = {"InfernalPanelWall": (panels, 40), "ServerRackWall": (racks, 40), "CultMasonryWall": (masonry, 40), "LiftShaftWall": (shaft, 40), "ScorchedBrickWall": (brick, 40),
         "HellWindowWall": (lattice, 40), "StainedGlassWall": (glass, 32)}
LIGHTS = {"ServerRackWall": (rack_lamps, 40), "ScorchedBrickWall": (brick_embers, 40), "StainedGlassWall": (glass_light, 32)}


def preview(path, scale=5):
    im = Image.new("RGBA", (90 * 4, 54 * 2 + 64), (120, 44, 16, 255))
    for k, (name, (t, wide)) in enumerate(WALLS.items()):
        ox, oy = k % 4 * 90, k // 4 * 54
        for y in range(48):
            for x in range(84 if wide == 40 else 32):
                c = t(x % wide, y % 24)
                if name in LIGHTS:
                    c = LIGHTS[name][0](x % wide, y % 24) or c
                if c:
                    im.putpixel((ox + x, oy + y), tuple(c) + (255,))
    glow = grate_glow(GRATE)
    for k, (v, o) in enumerate(BLOCKS.values()):
        for ty in range(5):
            for tx in range(8):
                cell = v[(tx * 7 + ty * 5 + tx * ty) % 3]
                for y in range(8):
                    for x in range(8):
                        im.putpixel((k * 90 + tx * 8 + x, 112 + ty * 8 + y), tuple(cell[y][x]) + (255,))
                if k == 2:
                    im.alpha_composite(glow.crop((9, 9, 17, 17)), (k * 90 + tx * 8, 112 + ty * 8))
        im.alpha_composite(fb.block_item(v, o), (k * 90 + 68, 116))
    ch, li = conduit_line()
    for n, f in enumerate((6, 6, 6, 14, 6, 6, 10)):
        for s in (ch, li):
            im.alpha_composite(s.crop((f * 9, 0, f * 9 + 8, 8)), (270 + n * 8, 128))
    im.alpha_composite(catwalk().crop((0, 0, 72, 9)), (0, 158))
    im.alpha_composite(window_frame(), (80, 156))
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
        sys.exit()
    for name, (v, o) in BLOCKS.items():
        export(fb.block_sheet(v, o), OUT + "Tiles/%sTile.png" % name)
    export(grate_glow(GRATE), OUT + "Tiles/HellGrateTile_Glow.png")
    for im, n in zip(conduit_line(), ("Line", "Glow")):
        export(im, OUT + "Tiles/FelConduitTile_%s.png" % n)
    export(catwalk(), OUT + "Tiles/HellCatwalkTile.png")
    for name, (t, wide) in WALLS.items():
        export(wall_sheet(t, wide), OUT + "Walls/%sTile.png" % name)
    for name, (t, wide) in LIGHTS.items():
        export(light_sheet(t, wide), OUT + "Walls/%sTile_Glow.png" % name)
    export(window_frame(), OUT + "Walls/WindowFrame.png")
    for im, n in zip(sconces(), ("", "_Glow")):
        export(im, OUT + "Walls/WallSconce%s.png" % n)
