"""Source for Coghaven's chests and the Pagoda Key (D4). Run from the repo root:

    python -P art/coghaven/make_coghaven_chests_art.py [--preview FILE]

Drawn anew in 0.99.0 (user, 2026-12-30: "improve the design of pagoda and coghaven chests so they look cooler. pagoda chest should be the biome chest of coghaven"); the boxes of 2026-11-16 are in
previous/make_coghaven_chests_art_0_98_0.py. Each stands on its 2 x 2 tiles but reaches over them: roofs above, eaves and lanterns to the sides.
    style 0  Pagoda Chest          a two-tiered pagoda: roofs of jade tiles with turned-up eaves, lit windows between them, a gilt finial; red lacquer in gilt corners under it, a cog for a latch. It opens like a lift: the roof
                                    goes up on two brass pistons
    style 1  Locked Pagoda Chest   the same, chained up, a jade padlock on the chains, lanterns lit under its eaves: Coghaven's biome chest
    style 2  Jade Vault            carved jade in gilt bands with Jadey's own mask on the lid: it goes up with it. While she is unbeaten its eyes burn, and her tails stand over the chest
    Pagoda Key                     jade and gilt, its bow a little pagoda with a light in it, a silk tassel

Every picture is a map of letters (KEY has the colours), 22 x 34 art px, the chest's own 16 x 17 box in it at (3, 17). Outputs (2x nearest-neighbour), a column a style and a row a lid (shut, opening, open):
    Content/Coghaven/Tiles/CoghavenChestTile.png, _Highlight.png    the box alone, cut into tiles as vanilla wants it
    Content/Coghaven/Tiles/CoghavenChestTile_Over.png, _OverHighlight.png    what lies outside of it
    Content/Coghaven/Tiles/CoghavenChestTile_Lights.png             what shines, box and all (styles 1 and 2, shut)
    Content/Coghaven/Tiles/CoghavenChestTile_Tails.png              her tails, 8 frames, light only
    Content/Coghaven/Items/PagodaChest.png, PagodaKey.png, PagodaKey_Glow.png
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP  # noqa: E402

CR, GI, GH, IV, ST, AE, SP, EM = (RAMP[k] for k in ("crimson", "gilt", "ghost", "ivory", "steel", "aether", "ghedalar_spirit", "ember"))
CW, CH, BX, BY = 22, 34, 3, 17
KEY = {}
for letters, ramp in (("kqwert", CR), ("QWERTY", GH), ("uiopUI", IV)):
    for n, ch in enumerate(letters):
        KEY[ch] = ramp[n]
for ch, n in (("z", 1), ("x", 3), ("c", 5), ("v", 6), ("b", 7), ("n", 8), ("m", 9)):
    KEY[ch] = GI[n]
for ch, c in (("0", ST[0]), ("1", ST[1]), ("2", ST[3]), ("3", ST[5]), ("4", ST[7]), ("5", ST[8]), ("a", EM[2]), ("A", EM[3])):
    KEY[ch] = c

# ---- the pagoda: its roof (what goes up) and its body -----------------------------------------------------------------------------------------------------------------------
ROOF = (                                                     # rows -12 to 4 of the chest
    "..........nv..........",
    "..........bx..........",
    ".........znbz.........",
    ".........zbvz.........",
    "..........cx..........",
    "........QTTRRQ........",
    ".......QTRETREQ.......",
    "...T..QTRETRETWQ..E...",
    "...QTTTRETRETRETEEQ...",
    "....QzbnbvvvccccxQ....",
    "......krAaewAawk......",
    "......keacwqcaqk......",
    "....QnnbbvvvvcccxQ....",
    "...QTRETRETRETRETWQ...",
    "T..QTRETRETRETRETWQ..E",
    "QTTTRETRETRETRETREEWWQ",
    ".QznbvbvvvvcvcccxcxzQ.",
)
ROOF_TOP = -12
BODY = (                                                     # rows 5 to 16
    "...kqwwwwwwwwwwwqqk...",
    "...knbreezbvzeewvxk...",
    "...kbtrezncxczewwxk...",
    "...ktrreznTRxzewwwk...",
    "...krreezbREczwwwwk...",
    "...krreezxcxzwwwwqk...",
    "...kreeeezxzwwwwqqk...",
    "...kvbnbvvvvcccxxzk...",
    "...kzxzxzxzxzxzxzzk...",
    "...kbewwwwwwwwwqcxk...",
    "...kvcwwwwwwwqqqxzk...",
    "....zbvz......zczz....",
)
BODY_TOP = 5
# ---- its chains, padlock and lanterns ------------------------------------------------------------------------------------------------------------------------------------------
CHAIN = (                                                    # rows 5 to 15: two chains from the corners to a jade padlock
    "....nx..........vz....",
    "...kknxk......kvzkk...",
    "....kknxk....kvzkk....",
    ".....kknxQQQQvzkk.....",
    "......kQnbvvcxQk......",
    ".......QTTRREEQ.......",
    ".......QTRYYREQ.......",
    ".......QRRYYEWQ.......",
    ".......QRRERWWQ.......",
    "........QQQQQQ........",
    "......................",
)
SHACKLE = ((9, 5), (10, 4), (11, 4), (12, 5), (9, 6), (12, 6), (9, 7), (12, 7), (9, 8), (12, 8))
LANTERN = ("zvz", "tar", "rAe", "eaw", "zvz", ".c.")
LANTERNS = ((0, 5), (19, 5))
# ---- the vault -------------------------------------------------------------------------------------------------------------------------------------------------------------------
VLID = (                                                     # rows -3 to 5: a dome of carved jade in gilt bands
    "......QQQQQQQQQQ......",
    "....QQTTTYYTTTRRQQ....",
    "...QTTRRTTTTRRRREEQ...",
    "...QvTRTRRRRERERExQ...",
    "...QnbRRTRRREEREvxQ...",
    "...QvbTRRERREEEWcxQ...",
    "...QvRRTRREEEREWExQ...",
    "...QzbnbvvvvvcccxzQ...",
    "...QzxxxzxxxzxxxzzQ...",
)
VLID_TOP = -3
VBODY = (                                                    # rows 6 to 16
    "...QWEEEEEEEEEEWWWQ...",
    "...QvTRRRRREEEEEExQ...",
    "...QbTRYTRRREEYTWxQ...",
    "...QvRTRTYREETRTWxQ...",
    "...QvRRTTRRREETTWxQ...",
    "...QbRRRRREEEEEWWxQ...",
    "...QvRREEEEEEEWWWxQ...",
    "...QnbbvvvvvccccxxQ...",
    "...QzxxzxxxzxxxzxzQ...",
    "...QQQQQQQQQQQQQQQQ...",
    "....zbvz......zczz....",
)
VBODY_TOP = 6
MASK = (                                                     # 12 x 12, from (5, -6): her mask; e and w her red marks, s an eye
    "zz........zz",
    "znz......zvz",
    "znwz....zwcz",
    "zIeIzYTzIwxz",
    "zIIUIYTUUopz",
    "zIeeIIIUeepz",
    "zIssIIUUssoz",
    "zeIIIIUUUowz",
    ".zeIIkkUowz.",
    "..zIUeqUoz..",
    "...zIUUoz...",
    "....zzzz....",
)
MASK_AT = (5, -6)


def blank():
    return {}


def lay(px, rows, x0, y0, skip="."):
    """A map onto the canvas, its first row at chest row y0, its first letter at canvas column x0."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in skip:
                x, y = x0 + i, y0 + j + BY
                if 0 <= x < CW and 0 <= y < CH:
                    px[(x, y)] = ST[0] if ch == "s" else KEY[ch]


def inside(px, top, low, jade):
    """What shows between the lid and the box: dark, a heap that glints."""
    for y in range(top, low + 1):
        for x in range(BX + 1, BX + 15):
            px[(x, y + BY)] = ST[0] if y == top else ST[1]
    glint = ((3, 0, GH[5] if jade else GI[8]), (4, 0, GI[7]), (5, -1, GI[7]), (6, 0, GI[8]), (7, -1, GI[8]), (7, 0, GI[6]), (8, 0, GI[7]), (9, -1, GH[4]), (9, 0, GI[8]), (10, 0, GI[6]), (11, 0, GI[7]), (12, 0, GI[5]))
    for x, up, c in glint:
        if low + up > top:
            px[(BX + x, low + up + BY)] = c


def pistons(px, top, low):
    for x in (BX + 1, BX + 13):
        for y in range(top, low + 1):
            px[(x, y + BY)], px[(x + 1, y + BY)] = GI[8 if x < 10 else 6], GI[3 if x < 10 else 2]


def pagoda(frame, locked=False):
    lift = (0, 3, 5)[frame]
    px = blank()
    lay(px, BODY, 0, BODY_TOP)
    if lift:
        inside(px, 5 - lift, 5, False)
        pistons(px, 5 - lift, 5)
    lay(px, ROOF, 0, ROOF_TOP - lift)
    if locked and not frame:
        lay(px, CHAIN, 0, 5)
        for x, y in SHACKLE:
            px[(x, y + BY)] = ST[8 if x < 11 else 5]
        for x, y in LANTERNS:
            lay(px, LANTERN, x, y)
    return px


def vault(frame):
    lift = (0, 3, 6)[frame]
    px = blank()
    lay(px, VBODY, 0, VBODY_TOP)
    if lift:
        inside(px, 6 - lift, 6, True)
        pistons(px, 6 - lift, 6)
    lay(px, VLID, 0, VLID_TOP - lift)
    lay(px, MASK, MASK_AT[0], MASK_AT[1] - lift)
    return px


def chest(style, frame):
    return vault(frame) if style == 2 else pagoda(frame, style == 1)


def lights(style):
    """What shines on it by itself, shut: windows, lanterns and padlock; her eyes and the stone on her brow."""
    px = {}
    if style == 1:
        for (x, y), c in pagoda(0, True).items():
            if c in (EM[2], EM[3]):
                px[(x, y)] = c
        for x, y in ((10, 11), (11, 11), (10, 12), (11, 12)):
            px[(x, y + BY)] = GH[5]
        for x, y in ((9, 11), (12, 11), (10, 13), (11, 10)):
            px[(x, y + BY)] = GH[4]
    if style == 2:
        for j, row in enumerate(MASK):
            for i, ch in enumerate(row):
                if ch == "s":
                    px[(MASK_AT[0] + i, MASK_AT[1] + j + BY)] = SP[4] if row[i - 1] != "s" or i > 6 else GH[5]
                elif ch in "YT":
                    px[(MASK_AT[0] + i, MASK_AT[1] + j + BY)] = KEY[ch]
    return px


TW, TH, TF = 44, 30, 8


def tails(f):
    """Five of her tails, light, from behind the lid: out and then up, thin at the root, full near the end, a pale tip that curls; each its own sway."""
    im = Image.new("RGB", (TW, TH))
    px = im.load()
    turn = f / TF * math.tau
    for n in (0, 4, 1, 3, 2):                                   # the outer ones first
        lean = (n - 2) / 2
        long, steps = (27, 26, 25)[2 - abs(n - 2)] if n != 2 else 25, 220
        x, y = TW / 2 + lean * 5, TH + 1.0
        for k in range(steps):
            u = k / (steps - 1)
            way = math.radians(lean * (78 - 92 * u) + (16 * math.sin(turn + n * 1.7 - u * 3.0) * u) + (18 * math.cos(u * math.pi) if n == 2 else 0))
            x += math.sin(way) * long / steps
            y -= math.cos(way) * long / steps
            wide = 0.7 + 3.1 * math.sin(math.pi * min(1.0, u ** 1.5 * 1.02)) ** 0.85 if u < 0.98 else 0.6
            for j in range(math.floor(y - wide), math.ceil(y + wide) + 1):
                for i in range(math.floor(x - wide), math.ceil(x + wide) + 1):
                    d = math.hypot(i + 0.5 - x, j + 0.5 - y) / max(0.6, wide)
                    if d > 1 or not (0 <= i < TW and 0 <= j < TH):
                        continue
                    heat = 0.95 - 0.55 * d - 0.16 * (i + 0.5 - x) / max(0.6, wide) + (0.55 if u > 0.70 else 0.0)
                    c = GH[5] if heat > 1.0 else GH[4] if heat > 0.74 else GH[3] if heat > 0.46 else GH[2]
                    if d > 0.84 and wide > 1.6 and u < 0.97:
                        c = GH[1]                                   # one tail stands out from the next
                    if d <= 0.84 or sum(px[i, j]) == 0:
                        px[i, j] = c
    out = Image.new("RGBA", (TW, TH))
    q = out.load()
    for y in range(TH):
        for x in range(TW):
            if sum(px[x, y]):
                q[x, y] = px[x, y] + (255,)
    return out


# ---- the key ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
PKEY = (
    ".......nb......",
    ".......bx......",
    ".....QTRREQ....",
    "...T.QRTRREQ.E.",
    "..cQTTRRTRREEQ.",
    "..x.zbnbvvcxz..",
    "..c.zA0aAa0az..",
    ".zbzzbAaAaacz..",
    ".tew.QTRRREQ...",
    ".rewQTRRTRREEQ.",
    ".tew.zbbvvccz..",
    ".rew...QTEQ....",
    ".r.w...znvz....",
    ".e.w...QTEQ....",
    ".......QTEQ....",
    ".......QTEQ....",
    ".......QTEQ....",
    ".......QTEQQQ..",
    ".......QTRTREQ.",
    ".......QTEQQTQ.",
    ".......QTEQ.Q..",
    ".......QTRTRQ..",
    ".......QTEQTEQ.",
    "........QEQ.Q..",
    ".........Q.....",
)


def key(lit=False):
    im = Image.new("RGBA", (len(PKEY[0]), len(PKEY)))
    for y, row in enumerate(PKEY):
        for x, ch in enumerate(row):
            if ch != "." and (not lit or ch in "aA"):
                im.putpixel((x, y), KEY[ch] + (255,))
    return im


# ---- out ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def image(px, w=CW, h=CH):
    im = Image.new("RGBA", (w, h))
    for (x, y), c in px.items():
        im.putpixel((x, y), tuple(c) + (255,))
    return im


def in_box(x, y):
    return BX <= x < BX + 16 and BY <= y < BY + 17


def rim(px):
    return {p: (255, 255, 255) for p in px if any((p[0] + i, p[1] + j) not in px for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))}


def cut(px, sheet, ox, oy):
    """The box -> its 18 x 19 cell of the tile sheet (1 px gutters after column 8 and row 8)."""
    for (x, y), c in px.items():
        if in_box(x, y):
            u, v = x - BX, y - BY
            sheet.putpixel((ox + u + (u >= 8), oy + v + (v >= 8)), tuple(c) + (255,))


def export(im, rel):
    os.makedirs(os.path.dirname(rel), exist_ok=True)
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(rel)
    print("wrote %s (%dx%d)" % (rel, im.width * 2, im.height * 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        return show(a.preview)
    tile, high = Image.new("RGBA", (54, 57)), Image.new("RGBA", (54, 57))
    over, over_high, lit = (Image.new("RGBA", (3 * (CW + 1) - 1, 3 * (CH + 1) - 1)) for _ in range(3))
    for style in range(3):
        for f in range(3):
            px = chest(style, f)
            cut(px, tile, style * 18, f * 19)
            cut(rim(px), high, style * 18, f * 19)
            out = {p: c for p, c in px.items() if not in_box(*p)}
            at = (style * (CW + 1), f * (CH + 1))
            over.paste(image(out), at)
            over_high.paste(image({p: c for p, c in rim(px).items() if p in out}), at)
        lit.paste(image(lights(style)), (style * (CW + 1), 0))
    export(tile, "Content/Coghaven/Tiles/CoghavenChestTile.png")
    export(high, "Content/Coghaven/Tiles/CoghavenChestTile_Highlight.png")
    export(over, "Content/Coghaven/Tiles/CoghavenChestTile_Over.png")
    export(over_high, "Content/Coghaven/Tiles/CoghavenChestTile_OverHighlight.png")
    export(lit, "Content/Coghaven/Tiles/CoghavenChestTile_Lights.png")
    fan = Image.new("RGBA", (TW, TF * (TH + 1) - 1))
    for f in range(TF):
        fan.paste(tails(f), (0, f * (TH + 1)))
    export(fan, "Content/Coghaven/Tiles/CoghavenChestTile_Tails.png")
    icon = {(x - BX, y - BY): c for (x, y), c in pagoda(0).items() if in_box(x, y)}
    export(image(icon, 16, 17), "Content/Coghaven/Items/PagodaChest.png")
    export(key(), "Content/Coghaven/Items/PagodaKey.png")
    export(key(True), "Content/Coghaven/Items/PagodaKey_Glow.png")


def show(path, s=7):
    """All three, shut, opening, open; the locked and the sealed one alight; the key; on the palace's dark and on a light wall."""
    page = Image.new("RGB", (9 * 26 * s, 2 * 42 * s), (26, 30, 38))
    page.paste((116, 124, 140), (0, 42 * s, page.width, page.height))
    for r in range(2):
        cells = [chest(0, 0), chest(0, 1), chest(0, 2), chest(1, 0), chest(2, 0), chest(2, 0), chest(2, 1), chest(2, 2)]
        for n, px in enumerate(cells):
            cell = Image.new("RGBA", (30, 42))
            if n == 5:
                t = tails(2)
                cell.alpha_composite(t.crop((7, 0, 37, 30)), (0, 1))
            cell.alpha_composite(image(px), (4, 7))
            if n == 5:
                cell.alpha_composite(image(lights(2)), (4, 7))
            big = cell.resize((30 * s, 42 * s), Image.NEAREST)
            page.paste(big, (n * 26 * s, r * 42 * s), big)
        k = key().resize((15 * s, 25 * s), Image.NEAREST)
        page.paste(k, (8 * 26 * s + 20, r * 42 * s + 60), k)
    page.save(path)
    print("preview", path, page.size)


if __name__ == "__main__":
    main()
