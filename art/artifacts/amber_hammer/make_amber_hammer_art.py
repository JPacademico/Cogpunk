"""Amber Hammer (0.62.0): the user's own design (amber_hammer_reference.png, beside this file: "The amber hammer design has to be
EXACTLY as the one on this prompt"), brought to Terraria's size.

The reference is clean pixel art drawn at 4 px a pixel: a 170 x 296 px war maul (its own pixels). In game that would stand five
players tall, so it is shrunk 4 times (the Jade Cursed Glaive's way, the user's art shrunk to 148 px across: "make the glaive huge
to fit"): 38 x 73 px at 1x, 76 x 146 px in game. Read on the reference's own grid and reduced by area with its features first
(dark openings and outlines win a block they cover a third of), the guide rows below; then:

* the amber slab keeps the reference's outline (GUIDE) and is shaded again in its own colours: the red-orange rim, orange, the
  yellow glow round the fossil, a few darker inclusions (bubbles in resin), no per-pixel speckle (D4);
* the fossil (a theropod skull facing left: the snout and its nostril, the antorbital slit, the big orbit, the temporal opening,
  the toothed jaws with the amber showing between the teeth) keeps the reduced cells, outlined in the reference's gold-brown;
* the metalwork is redrawn at that size from the reference: the domed cap with its T ridge, the neck, the horned crossguard curving
  up to its points, the gold ring rivet, the framed gold diamond, the slab with five oval gold studs set in an X, the gold collar,
  the twisted haft, the double gold ring, the plain haft, the gold pommel and its amber gem.

Every colour is the reference's own (four ramps added to the palette, 0.62.0: Amber, Fossil, Fossil Gold, Maul). Lit from the
top-left as the reference is. Writes (all 2x, nearest-neighbour; Content/Secrets/WellPreserved/):

    AmberHammer.png             the item (the head up: the hammer is drawn turned at runtime, as every swung weapon)
    AmberHammer_Headless.png    the hammer with its amber thrown (the right click): the cap and the horns stay
    AmberHammerAmber.png        the thrown amber (the slab and its fossil, the cap's dent filled with amber)
    AmberHammer_Glow.png        the amber's light (its bright cells only, on black) for the full-bright pass
    AncientAmberTile.png        the Ancient Amber in the world: the same slab and fossil on a rubble base, a 4 x 3 tile object
                                (two frames: resting, and shining)
    AncientAmberIcon.png        the research node's icon (the slab, 32 x 32)

    python -P art/artifacts/amber_hammer/make_amber_hammer_art.py [--preview DIR]
"""
import argparse
import math
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Content", "Secrets", "WellPreserved")

# --- the reference's colours (ramps, dark to light) ---------------------------------------------------------------------------
AMBER = [(218, 58, 2), (247, 107, 32), (243, 132, 47), (243, 175, 47), (253, 192, 77), (255, 233, 126)]
FOSSIL = [(101, 61, 0), (121, 84, 27), (142, 107, 54), (204, 155, 81), (230, 199, 129), (251, 204, 131), (255, 219, 164)]
FGOLD = [(191, 133, 24), (220, 144, 0)]
MAUL = [(15, 17, 29), (46, 48, 64), (59, 62, 86), (108, 99, 159), (154, 151, 175)]

CODES = {
    "a": AMBER[0], "b": AMBER[1], "c": AMBER[2], "e": AMBER[3], "f": AMBER[4], "g": AMBER[5],
    "D": FOSSIL[0], "d": FOSSIL[1], "s": FOSSIL[2], "m": FOSSIL[3], "l": FOSSIL[4], "h": FOSSIL[5], "w": FOSSIL[6],
    "O": FGOLD[0], "o": FGOLD[1],
    "K": MAUL[0], "1": MAUL[1], "2": MAUL[2], "3": MAUL[3], "4": MAUL[4],
    # the gold of the studs, rings and rivet: the reference's yellows
    "G": FGOLD[1], "Q": FGOLD[0], "y": AMBER[3], "Y": AMBER[4], "W": AMBER[5], "q": FOSSIL[1],
}

W, H = 42, 73
CX = 21                                     # the haft's middle column

# The reference reduced 4x with its features first (rows 0-18: the amber, the fossil, the cap's top). Letters: amber a-g,
# fossil D d s m l h w, its outline O o, the metal K 1-4. Measured once (see the module notes), kept as data.
GUIDE = [
    "........aa..........aaaaa.................",
    ".......aaaaaaaaaaaaaabbbbaa...............",
    "......aabbbbbbbbbbbbbbbbbbbbaa............",
    "......abbbbbbbbbbcbeccccbbbcaaa...........",
    "......abbcccccccccbeeeeeccccbbab..........",
    "......aabeeccecccceewhwhwwhcbbbbb.........",
    "......abbbffeeeeewwhmdDdhhdsccbbaa........",
    "......abbccffffwwhhDmdDDmmDDdccccbb.......",
    ".....abbccfffgohhmmmmmDmdmDDdeecccba......",
    ".....abbcefffghhmmmmmOsddsssddecccbaa.....",
    ".....abcceffggwhhOgOOgggfhmmddffecbbaa....",
    "....abbccfffggOmggggOOfhhmsfgfgfffccaa....",
    "....aaccfffgfffggOOssKmmmsefffffffccbaa...",
    "...aabccfbceeefOOssK232Kdabffefffeecbaa...",
    "...abbccbcccccchmdK23432Kaabfcffceeebba...",
    "...abbbbbbccccccbaK21312Kbbbcceccccccbba..",
    "...aabbbbbbcbbcbbbKKK4KKKabbbbbbbcccbbaa..",
    "....aaaabaabbbbbbbaaK2Kababbbabbbbbbaba...",
    "..........aabaaaaaaaK2Kaaaaaaaaaaabaaa....",
]
SKULL_ROWS = range(5, 13)
SKULL_X = range(13, 31)
GLOW_AT = (21.0, 9.0)                       # the amber's brightest point: behind the fossil


def amber_mask():
    """The slab's cells: every guide cell (amber, fossil and the cap's top alike: the slab runs on behind them)."""
    cells = set()
    for y, row in enumerate(GUIDE):
        for x, ch in enumerate(row):
            if ch != ".":
                cells.add((x, y))
    # the cap's dent: the slab runs behind the cap down to its rim (row 18 at the cap's columns)
    for y in range(12, 19):
        for x in range(18, 25):
            if (x, y - 1) in cells or (x, y + 1) in cells:
                cells.add((x, y))
    return cells


def shade_amber(cells, px, seed=7):
    """The resin as the reference has it: a red-orange rim (its own edge colour), orange, then a yellow glow close round the
    fossil, and a few darker inclusions (2 px bubbles at fixed places: no per-pixel grain)."""
    def edge_dist(x, y):
        for r in range(0, 6):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) == r and (x + dx, y + dy) not in cells:
                        return r
        return 6
    for (x, y) in cells:
        d = edge_dist(x, y)
        g = math.hypot((x - GLOW_AT[0]) * 0.55, (y - GLOW_AT[1]) * 1.0)
        k = 0 if d <= 1 else 1 if d == 2 else 2 if d <= 4 else 3
        glow = 5 if g < 2.0 else 4 if g < 3.6 else 3 if g < 5.6 else 0
        k = max(k, min(glow, k + 2))
        if d == 2 and (x + y) % 2 == 0:
            k = max(k, 2)                                                    # a dither strip between the rim and the body
        px[(x, y)] = AMBER[k]
    # the resin's mottling (the reference's darker red-orange clouds): small patches at fixed places
    for (bx, by) in ((9, 5), (31, 4), (8, 12), (33, 13), (12, 15), (29, 15), (26, 3), (11, 3), (16, 2), (35, 9), (6, 9), (31, 10),
                     (10, 9), (34, 16), (7, 15), (22, 16), (17, 15), (14, 4)):
        for (x, y) in ((bx, by), (bx + 1, by)):
            if (x, y) in cells and edge_dist(x, y) >= 2:
                c = px[(x, y)]
                i = AMBER.index(c) if c in AMBER else 2
                px[(x, y)] = AMBER[max(1, i - 1)]


# The fossil, set by hand on the reduced reference (x 13-31, rows 5-14): a theropod skull facing left. o its gold-brown outline,
# w h l m bone lit from the top-left, s d its shade, D its openings (the antorbital slit, the orbit, the temporal opening, the
# nostril), O the gaps between the teeth, g the resin seen through the mouth.
SKULL = [
    ".........oooooo...",
    ".......oowwwhhho..",
    ".....oowwhhhhhhho.",
    "...oowhDhDDDhhDDho",
    "..owhhhDlDDDlDsDso",
    ".owDllllllllllssso",
    "owOwOwOwOwOwlssddo",
    "ogggggggggggOsdddo",
    ".omOmOmOmOmmsddo..",
    "..ommmmmmmmssdo...",
    "...ooooooooooo....",
]
SKULL_AT = (13, 4)


def skull(px, cells):
    bone = set()
    x0, y0 = SKULL_AT
    for j, row in enumerate(SKULL):
        for i, ch in enumerate(row):
            if ch != ".":
                px[(x0 + i, y0 + j)] = CODES[ch]
                bone.add((x0 + i, y0 + j))
    return bone


def metal(px):
    """The cap, the neck, the crossguard and its horns, the rivet, the diamond, the studded slab, the collar, the twisted haft,
    the double ring, the haft, the pommel and its gem (rows and columns read off the reduced reference)."""
    def put(x, y, ch):
        if 0 <= x < W and 0 <= y < H:
            px[(x, y)] = CODES[ch]

    def rows(x0, y0, lines):
        for j, line in enumerate(lines):
            for i, ch in enumerate(line):
                if ch != ".":
                    put(x0 + i, y0 + j, ch)

    # the domed cap with its T ridge (the bar across its top, the stem down its middle), set into the fossil's jaw
    rows(18, 12, [
        "..KKK..",
        ".K343K.",
        "K23432K",
        "K21312K",
        "K12321K",
        ".K131K.",
    ])
    rows(19, 18, ["K232K", "K232K"])
    # the horns (the reference's flukes, read off it column by column): thick where they leave the hub, sweeping out and up to
    # sharp points; a dark outline, a light edge along the top (brighter on the left, the lit side), the body beneath
    horn = {19: (21, 24), 18: (21, 24), 17: (21, 24), 16: (22, 24), 15: (22, 24), 14: (22, 24), 13: (22, 24), 12: (22, 23),
            11: (21, 23), 10: (20, 22), 9: (19, 21), 8: (18, 19)}                  # a crescent: dipping, then up to the point
    for side in (-1, 1):
        for xl, (top, bot) in horn.items():
            x = xl if side < 0 else 2 * CX - xl
            for y in range(top, bot + 1):
                if y == top:
                    ch = "4" if side < 0 else "3"                    # the lit top edge
                elif y == bot:
                    ch = "1" if side < 0 else "K"                    # the shaded underside
                else:
                    ch = "3" if side < 0 else "2"
                put(x, y, ch)
    # the crossguard's hub and its gold ring rivet (a ring round a dark centre)
    rows(19, 20, ["K232K", "K121K", "KGWGK", "K111K"])
    # the slab: a dark plate with a lit left rim, the framed gold diamond, five oval gold studs set in an X
    rows(18, 24, [
        "K21Y11K",
        "K2YQG1K",
        "K21G11K",
        "KWY2WYK",
        "KyG1yGK",
        "K21112K",
        "K2YWG1K",
        "K21112K",
        "KWY1WYK",
        "KyG1yGK",
        ".KKKKK.",
    ])
    # the gold collar under the slab
    rows(19, 35, ["GYYYG"])
    # the twisted haft: a light spiral running round it (a diagonal stripe, a column further each row)
    for y in range(36, 44):
        r = (y - 36) % 3
        line = ["4", "1", "K"] if r == 0 else ["2", "3", "K"] if r == 1 else ["2", "1", "3"]
        for i, ch in enumerate(line):
            put(20 + i, y, ch)
    # the double gold ring
    rows(19, 44, ["GYYYG", "QGQGQ", "GYyyG"])
    # the plain haft: a dark rod lit on its left
    for y in range(47, 68):
        rows(20, y, ["31K"])
    # the pommel's gold cap and the amber gem under it, pointing down, glowing
    rows(19, 68, ["GYYYG", "QGGGQ"])
    rows(19, 70, ["abfba", ".cgc.", "..b.."])


def build():
    px = {}
    cells = amber_mask()
    shade_amber(cells, px)
    bone = skull(px, cells)
    metal(px)
    return px, cells, bone


def head_only():
    """The amber and its fossil alone (the cap's dent filled with resin): the thrown amber and the Ancient Amber's slab."""
    px = {}
    cells = amber_mask()
    shade_amber(cells, px)
    skull(px, cells)
    return px


def metal_only():
    px = {}
    metal(px)
    return px


def glow_of(px):
    """The amber's light: its yellow cells (the glow round the fossil) and the gem, for an additive full-bright pass."""
    out = {}
    for q, c in px.items():
        if c in (AMBER[3], AMBER[4], AMBER[5]):
            out[q] = c
    return out


def to_image(px, scale=2, size=None, offset=(0, 0)):
    w, h = size or (W, H)
    img = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    for (x, y), c in px.items():
        x2, y2 = x - offset[0], y - offset[1]
        if 0 <= x2 < w and 0 <= y2 < h:
            img.paste(tuple(c) + (255,), (x2 * scale, y2 * scale, x2 * scale + scale, y2 * scale + scale))
    return img


def bbox(px):
    xs = [x for x, _ in px]
    ys = [y for _, y in px]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


# --- the Ancient Amber in the world: the slab on a mound of rubble, a 5 x 3 tile object (80 x 48 px) -------------------------
TILE_COLS, TILE_ROWS = 5, 3
ROCK = [(21, 22, 28), (46, 50, 59), (79, 85, 98), (127, 135, 148)]     # the palette's Iron ramp: cave rubble


def ancient_amber():
    """The slab and its fossil, centred over a low mound of rubble it is half sunk in (lit from the top-left)."""
    head = head_only()
    x0, y0, x1, y1 = bbox(head)
    W2, H2 = TILE_COLS * 8, TILE_ROWS * 8                                # 40 x 24 at 1x
    ox = (W2 - (x1 - x0)) // 2 - x0
    oy = 1 - y0
    px = {}
    for (x, y), c in head.items():
        px[(x + ox, y + oy)] = c
    # the rubble mound along the bottom: rounded stones (each pixel belongs to its nearest stone; a stone is outlined where it
    # meets another or the air, lit on its top-left), over the slab's foot
    stones = [(4, 21), (9, 20), (14, 21), (19, 20), (24, 21), (29, 20), (34, 21), (7, 23), (17, 23), (27, 23), (36, 23), (12, 23), (22, 23), (31, 23)]
    mound = {}
    for y in range(H2 - 6, H2):
        half = (W2 / 2 - 0.5) * math.sqrt(max(0.0, 1.0 - ((y - (H2 - 0.5)) / 6.2) ** 2))
        for x in range(W2):
            if abs(x + 0.5 - W2 / 2) <= half:
                mound[(x, y)] = min(range(len(stones)), key=lambda k: (x - stones[k][0]) ** 2 * 0.8 + (y - stones[k][1]) ** 2)
    for (x, y), k in mound.items():
        sx, sy = stones[k]
        edge = any(mound.get((x + dx, y + dy)) != k for (dx, dy) in ((1, 0), (0, 1))) or (x, y - 1) not in mound and (x, y - 1) not in px
        lit = (x - sx) + (y - sy) < -1.5
        px[(x, y)] = ROCK[0] if edge else ROCK[3] if lit else ROCK[2] if (x - sx) + (y - sy) < 1.0 else ROCK[1]
    return px, (W2, H2)


def tile_sheet(px, size):
    """Vanilla's multi-tile layout: 16 x 16 px tiles with 2 px after each (the 2x image cut on the tile grid)."""
    img = to_image(px, 2, size)
    sheet = Image.new("RGBA", (TILE_COLS * 18, TILE_ROWS * 18), (0, 0, 0, 0))
    for r in range(TILE_ROWS):
        for c in range(TILE_COLS):
            sheet.alpha_composite(img.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16)), (c * 18, r * 18))
    return sheet


def icon():
    """The research node's icon: the amber slab and its fossil, 16 x 16 at 1x (a rough cut of the hammer's head)."""
    head = head_only()
    x0, y0, x1, y1 = bbox(head)
    small = {}
    for (x, y), c in head.items():
        tx, ty = (x - x0) * 16 // (x1 - x0), (y - y0) * 16 // (x1 - x0) + 3
        small.setdefault((tx, ty), []).append(c)
    out = {}
    for q, cs in small.items():
        out[q] = max(set(cs), key=cs.count)
    for (x, y) in list(out):
        if any((x + dx, y + dy) not in out for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1))) and out[(x, y)] in AMBER:
            out[(x, y)] = AMBER[0]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    px, cells, bone = build()
    img = to_image(px)
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        ref = Image.open(os.path.join(HERE, "amber_hammer_reference.png")).convert("RGBA")
        sheet = Image.new("RGBA", (img.width * 3 + 20 + 300, max(img.height * 3, 600)), (40, 44, 60, 255))
        sheet.alpha_composite(img.resize((img.width * 3, img.height * 3), Image.NEAREST), (0, 0))
        sheet.alpha_composite(ref.resize((300, 300)).convert("RGBA"), (img.width * 3 + 20, 0))
        sheet.save(os.path.join(a.preview, "amber_hammer_preview.png"))
        print("preview", os.path.join(a.preview, "amber_hammer_preview.png"))
        return
    os.makedirs(OUT, exist_ok=True)

    def save(im, name):
        im.save(os.path.join(OUT, name))
        print("wrote", name, im.size)

    save(img, "AmberHammer.png")
    save(to_image(metal_only()), "AmberHammer_Headless.png")
    head = head_only()
    hx0, hy0, hx1, hy1 = bbox(head)
    save(to_image(head, 2, (hx1 - hx0, hy1 - hy0), (hx0, hy0)), "AmberHammerAmber.png")
    save(to_image(glow_of(head), 2, (hx1 - hx0, hy1 - hy0), (hx0, hy0)), "AmberHammerAmber_Glow.png")
    save(to_image(glow_of(px)), "AmberHammer_Glow.png")
    amb, size = ancient_amber()
    save(tile_sheet(amb, size), "AncientAmberTile.png")
    save(tile_sheet(glow_of(amb), size), "AncientAmberTile_Glow.png")
    save(to_image(icon(), 2, (16, 16)), "AncientAmberIcon.png")
    print("the amber in the hammer's sprite: 1x box (%d, %d)-(%d, %d)" % (hx0, hy0, hx1, hy1))


if __name__ == "__main__":
    main()
