"""Brazilian plum tree (Umbuzeiro), 0.63.0: the user's own design (umbuzeiro_reference.png, beside this file: "both trees should
look EXACTLY like the image model on this prompt"; "a new small unbreakable tree").

The reference is clean pixel art drawn at 8 px a pixel (1292 x 1218 px); umbuzeiro_reference.png is it at its own grid, 151 x 132
of its pixels (each block's median, its transparent background kept). In game a "small tree" is about eight tiles across, so it is
reduced 2.5x by area (each art pixel the colour with the most area in its footprint, the dark crevices and outline and the
branches' gold weighted up so thin lines survive; lone pixels tidied), 61 x 53 px at 1x, 122 x 106 in game. Every colour is the
reference's own (two ramps added to the palette, 0.63.0: Umbu Bark, eight steps from its crevices to the peach of its lit side;
Umbu Gold, five from the branches' orange edge to their cream tips). Lit from the top-left as the reference is.

Writes (all 2x, nearest-neighbour; Content/Secrets/Umbuzeiro/):
    BrazilianPlumTreeTile.png   the tree: 8 x 7 tiles on the 18 px stride, the bottom row 18 px tall (the roots sink 2 px in)
    MudaDoUmbuzeiro.png         the sapling (the artifact): a little twisted trunk and gold twigs over a burlap root ball
    UmbuzeiroIcon.png           the research node's icon: the tree once more, reduced to 16 x 16
    UmbuzeiroPanel.png          the quest's menu: a slice of umbu wood, its rings, gold branches running out from the central
                                socket (the Purification Powder's) to the four fruit sockets

    python -P art/secrets/umbuzeiro/make_umbuzeiro_art.py [--proof docs/media/<file>.png]
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Content", "Secrets", "Umbuzeiro")
sys.path.insert(0, os.path.join(ROOT, "art", "bosses", "jadey"))
import user_art as U  # noqa: E402

# --- the reference's colours (ramps, dark to light) -----------------------------------------------------------------------
BARK = [(50, 28, 21), (72, 44, 33), (91, 60, 45), (112, 78, 60), (135, 98, 77), (168, 127, 99), (212, 163, 119), (251, 201, 140)]
GOLD = [(182, 104, 10), (192, 128, 48), (252, 208, 46), (250, 214, 116), (253, 240, 172)]

SCALE = 2.5
# crevices and the outline up (they are one pixel wide in the reference), the branches' gold up, the peach highlight down
KEEP = {BARK[0]: 2.2, BARK[1]: 1.4, BARK[2]: 1.2, BARK[6]: 0.9, BARK[7]: 0.8,
        GOLD[0]: 0.8, GOLD[1]: 0.9, GOLD[2]: 1.5, GOLD[3]: 1.4, GOLD[4]: 1.5}

TILES_W, TILES_H = 8, 7
BOTTOM_ROW = 18


def reference_pixels():
    ref = Image.open(os.path.join(HERE, "umbuzeiro_reference.png")).convert("RGBA")
    labs = [(U.lab(c), c) for c in BARK + GOLD]
    pix = {}
    for y in range(ref.height):
        for x in range(ref.width):
            c = ref.getpixel((x, y))
            if c[3] < 128:
                continue
            lc = U.lab(c)
            pix[(x, y)] = min(labs, key=lambda t: sum((a - b) ** 2 for a, b in zip(t[0], lc)))[1]
    return pix


def tree_art(pix):
    """The tree at 1x: 61 x 53."""
    return U.to_image(U.tidy(U.shrink(pix, SCALE, fill=0.34, keep=KEEP), lum_keep=10.0))


def tile_sheet(art):
    """The 2x tree on the tile grid: 8 x 7 tiles, its roots at the bottom (2 px into the ground), centred across."""
    big = art.resize((art.width * 2, art.height * 2), Image.NEAREST)
    w, h = TILES_W * 16, (TILES_H - 1) * 16 + BOTTOM_ROW
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ox = ((w - big.width) // 2) & ~1
    oy = (h - big.height) & ~1
    canvas.alpha_composite(big, (ox, oy))
    sheet = Image.new("RGBA", (TILES_W * 18, (TILES_H - 1) * 18 + BOTTOM_ROW), (0, 0, 0, 0))
    for ty in range(TILES_H):
        th = BOTTOM_ROW if ty == TILES_H - 1 else 16
        for tx in range(TILES_W):
            piece = canvas.crop((tx * 16, ty * 16, tx * 16 + 16, ty * 16 + th))
            sheet.alpha_composite(piece, (tx * 18, ty * 18))
    return sheet, canvas


# --- the sapling ------------------------------------------------------------------------------------------------------------
def line(px, a, b, col):
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0))
    for k in range(n + 1):
        t = k / n if n else 0
        px[(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t))] = col


def sapling():
    """16 x 24 at 1x: a burlap root ball tied with twine, a short trunk twisting once (the tree's), two gold limbs and a leader
    forking into twigs with cream tips (the tree's own colours, its gold edge orange, its bark's darkest round the rest)."""
    px = {}
    gold = []
    # gold limbs and twigs: two limbs and a leader, each forking once (one pixel wide, as the tree's)
    for a, b in [((8, 10), (5, 7)), ((5, 7), (3, 4)), ((3, 4), (2, 2)), ((3, 4), (5, 2)),
                 ((9, 10), (12, 7)), ((12, 7), (14, 4)), ((14, 4), (15, 2)), ((14, 4), (12, 2)),
                 ((8, 9), (8, 5)), ((8, 5), (7, 1)), ((8, 5), (10, 3))]:
        line(px, a, b, GOLD[2])
    for q in [(2, 2), (5, 2), (15, 2), (12, 2), (7, 1), (10, 3)]:
        px[q] = GOLD[4]                                     # the cream tips
    for q in [(4, 5), (13, 5), (8, 7), (6, 8), (11, 8)]:
        px[q] = GOLD[3]
    gold = set(px)
    # the trunk: two pixels wide, lit on the left, twisting once (rows 11-16)
    for y, x0 in [(11, 8), (12, 8), (13, 9), (14, 9), (15, 8), (16, 8)]:
        px[(x0, y)] = BARK[6] if y < 15 else BARK[5]
        px[(x0 + 1, y)] = BARK[3]
    px[(9, 12)] = BARK[4]
    # the root ball: burlap, a band of twine round it, crossed once, the soil showing at its top
    cx, cy, rx, ry = 8.5, 20.0, 5.6, 3.8
    for y in range(16, 24):
        for x in range(0, 17):
            d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
            if d <= 1.0:
                lit = (x + 0.5 - cx) / rx * -0.6 + (y + 0.5 - cy) / ry * -0.8
                px[(x, y)] = BARK[7] if lit > 0.5 else BARK[6] if lit > -0.15 else BARK[5] if lit > -0.6 else BARK[4]
    for x in range(3, 15):
        if (x, 20) in px:
            px[(x, 20)] = BARK[3]
    for q in [(7, 18), (8, 19), (10, 21), (11, 22), (10, 18), (9, 19), (7, 21), (6, 22)]:
        if q in px:
            px[q] = BARK[3]
    for x in range(6, 12):
        px[(x, 17)] = BARK[2]
    px[(8, 17)] = BARK[1]
    px[(9, 17)] = BARK[1]
    # the outline: gold's orange edge on its shadow side (down and right of each line), the bark's darkest all round the rest
    out = dict(px)
    for (x, y), c in px.items():
        sides = ((1, 0), (0, 1)) if (x, y) in gold else ((1, 0), (-1, 0), (0, 1), (0, -1))
        for dx, dy in sides:
            q = (x + dx, y + dy)
            if q in px or q in out or q[0] < 0 or q[1] < 0:
                continue
            out[q] = GOLD[0] if (x, y) in gold else BARK[0]
    return U.to_image(out)


def icon(art):
    """16 x 16 at 1x: the game tree reduced once more, centred on its square."""
    pix = {(x, y): art.getpixel((x, y))[:3] for y in range(art.height) for x in range(art.width) if art.getpixel((x, y))[3]}
    keep = {BARK[0]: 1.6, GOLD[2]: 1.6, GOLD[3]: 1.4, GOLD[4]: 1.6}
    small = U.to_image(U.tidy(U.shrink(pix, art.width / 16.0, fill=0.3, keep=keep), lum_keep=10.0))
    sq = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    sq.alpha_composite(small, ((16 - small.width) // 2, 16 - small.height))
    return sq


# --- the menu ---------------------------------------------------------------------------------------------------------------
PANEL = 120
CENTRE = (60, 60)
SOCKETS = [(60, 23), (97, 60), (60, 97), (23, 60)]           # top, right, bottom, left (the order the code uses)
SOCKET_R, CENTRE_R = 12, 15


def panel():
    """A slice of umbu wood (rings, bark rim lit from the top-left), gold branches from the centre to each socket, the sockets
    carved in with gold rims; 120 x 120 at 1x."""
    img = Image.new("RGBA", (PANEL, PANEL), (0, 0, 0, 0))
    p = img.load()
    cx, cy = CENTRE
    R = 58
    for y in range(PANEL):
        for x in range(PANEL):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            r = math.hypot(dx, dy)
            if r > R:
                continue
            lit = (-dx - dy) / (R * 1.42)                    # +1 at the top-left rim
            if r > R - 1.2:
                c = BARK[0]
            elif r > R - 5:
                c = BARK[3] if lit > 0.35 else BARK[2] if lit > -0.3 else BARK[1]   # the bark rim
                if (x * 7 + y * 3) % 11 == 0:
                    c = BARK[1]                              # its fissures, fixed places
            else:
                ring = (r + 1.6 * math.sin(math.atan2(dy, dx) * 3)) % 7.0
                c = BARK[4] if ring < 1.0 else BARK[5]       # the growth rings on the light wood
                if lit < -0.3 and r > R - 14 and ring >= 1.0:
                    c = BARK[4]                              # the wood darker towards the bottom-right rim
                if r < 22 and ring >= 1.0:
                    c = BARK[6]                              # the heartwood, paler
            p[x, y] = c + (255,)
    # gold branches: a fan towards each diagonal (the tree's crown, forking twice), a short bough out to each fruit socket
    def bough(x, y, ang, length, depth, cells):
        ex, ey = x + math.cos(ang) * length, y + math.sin(ang) * length
        n = max(1, int(round(length)))
        for i in range(n + 1):
            cells.append((round(x + (ex - x) * i / n), round(y + (ey - y) * i / n)))
        if depth > 0:
            bough(ex, ey, ang - 0.5, length * 0.62, depth - 1, cells)
            bough(ex, ey, ang + 0.45, length * 0.58, depth - 1, cells)
        else:
            tips.append((round(ex), round(ey)))
    cells, tips = [], []
    for k in range(4):
        ang = math.radians(45 + 90 * k)
        bough(cx + math.cos(ang) * (CENTRE_R + 2), cy + math.sin(ang) * (CENTRE_R + 2), ang, 13, 2, cells)
    for (sx, sy) in SOCKETS:
        ux, uy = (sx - cx), (sy - cy)
        n = math.hypot(ux, uy)
        for i in range(CENTRE_R + 2, int(n) - SOCKET_R):
            cells.append((round(cx + ux / n * i), round(cy + uy / n * i)))
    for q in cells:
        for dx, dy in ((1, 0), (0, 1), (1, 1)):
            r = (q[0] + dx, q[1] + dy)
            if 0 <= r[0] < PANEL and 0 <= r[1] < PANEL and p[r][3] and p[r][:3] not in GOLD:
                p[r] = GOLD[0] + (255,)                      # its orange edge, down-right of the line
    for i, q in enumerate(cells):
        if 0 <= q[0] < PANEL and 0 <= q[1] < PANEL:
            p[q] = (GOLD[3] if i % 7 == 3 else GOLD[2]) + (255,)
    for q in tips:
        if 0 <= q[0] < PANEL and 0 <= q[1] < PANEL:
            p[q] = GOLD[4] + (255,)
    # the sockets: a hole carved in, a gold rim lit from the top-left
    def socket(sx, sy, rad, double):
        for y in range(sy - rad - 2, sy + rad + 3):
            for x in range(sx - rad - 2, sx + rad + 3):
                dx, dy = x + 0.5 - sx, y + 0.5 - sy
                r = math.hypot(dx, dy)
                lit = (-dx - dy) / (max(r, 0.01) * 1.42)
                if r <= rad - 2:
                    shade = BARK[1] if lit > 0.3 else BARK[0]   # the hole: its far wall lit, the near one in shadow
                    p[x, y] = shade + (255,)
                elif r <= rad:
                    p[x, y] = (GOLD[4] if lit > 0.6 else GOLD[2] if lit > -0.2 else GOLD[0]) + (255,)
                elif r <= rad + 1 and double:
                    p[x, y] = BARK[0] + (255,)
                elif r <= rad + 2.4 and double:
                    p[x, y] = (GOLD[3] if lit > 0.3 else GOLD[1]) + (255,)
    for (sx, sy) in SOCKETS:
        socket(sx, sy, SOCKET_R, False)
    socket(cx, cy, CENTRE_R, True)
    return img


def x2(im):
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


def main():
    os.makedirs(OUT, exist_ok=True)
    pix = reference_pixels()
    art = tree_art(pix)
    sheet, canvas = tile_sheet(art)
    sheet.save(os.path.join(OUT, "BrazilianPlumTreeTile.png"))
    x2(sapling()).save(os.path.join(OUT, "MudaDoUmbuzeiro.png"))
    x2(icon(art)).save(os.path.join(OUT, "UmbuzeiroIcon.png"))
    x2(panel()).save(os.path.join(OUT, "UmbuzeiroPanel.png"))
    print("tree", art.size, "-> sheet", sheet.size)
    if "--proof" in sys.argv:
        proof(sys.argv[sys.argv.index("--proof") + 1], canvas)


def proof(path, canvas):
    """The reference beside the game sprite (both over a dusk sky and a cave), with the sapling, the icon and the menu."""
    ref = Image.open(os.path.join(HERE, "umbuzeiro_reference.png")).convert("RGBA")
    k = 3
    tree = canvas.resize((canvas.width * k, canvas.height * k), Image.NEAREST)
    refbig = ref.resize((ref.width * tree.height // ref.height, tree.height), Image.NEAREST)
    pan = Image.open(os.path.join(OUT, "UmbuzeiroPanel.png"))
    sap = Image.open(os.path.join(OUT, "MudaDoUmbuzeiro.png"))
    ico = Image.open(os.path.join(OUT, "UmbuzeiroIcon.png"))
    W = refbig.width + tree.width * 2 + 80
    H = tree.height + pan.height + 60
    out = Image.new("RGBA", (W, H), (24, 26, 36, 255))
    out.alpha_composite(refbig, (20, 20))
    for i, bg in enumerate([(132, 170, 214), (34, 30, 44)]):
        box = Image.new("RGBA", tree.size, bg + (255,))
        box.alpha_composite(tree)
        out.alpha_composite(box, (refbig.width + 40 + i * (tree.width + 20), 20))
    y = tree.height + 40
    out.alpha_composite(pan, (20, y))
    out.alpha_composite(sap.resize((sap.width * 3, sap.height * 3), Image.NEAREST), (pan.width + 60, y + 20))
    out.alpha_composite(ico.resize((ico.width * 3, ico.height * 3), Image.NEAREST), (pan.width + 60 + sap.width * 3 + 40, y + 20))
    out.save(os.path.join(ROOT, path))
    print("proof", path, out.size)


if __name__ == "__main__":
    main()
