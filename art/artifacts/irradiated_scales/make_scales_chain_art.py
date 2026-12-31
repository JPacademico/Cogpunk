"""The Irradiated Scales' artifact chain (D4), 0.99.0; the user's own steps since 0.100.0 (2026-12-30: "irradiated scales node chain adjustments: ..."). Run from the repo root:

    python -P art/artifacts/irradiated_scales/make_scales_chain_art.py [--preview FILE] [--no-export]

The scales themselves are make_irradiated_scales_art.py's, one look whatever their chain has become; this draws what the chain does. The clouds and the ray are shaders (art/effects/Fallout.fx, OmegaRay.fx).

Outputs, Content/DisposalFacility/Scales/:
    Node_<Name>.png        the seven nodes' icons, 16 x 16 (Hot Zone's is its buff's as well)
    ColdScales.png         the icon of the time they stay cold after Half-Life
    OmegaSpent.png         the icon of the time until the next Omega Ray: hers, gone out
    HalfLifeShell.png      the shell of hexagons that snaps shut round whoever Half-Life saves, and flies apart: 11 frames of 64 x 64
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from pixkit import export, preview, sheet  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/DisposalFacility/Scales/"
R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
FE, EM, ST, GI, JA, CR, DE = (R[k] for k in ("fellfire", "emerald", "steel", "gilt", "jadestone", "crimson", "denim"))
W = (255, 255, 255)
KEY = {"K": ST[0], "a": ST[1], "b": ST[3], "c": ST[5], "d": ST[7], "e": ST[8], "k": EM[0], "w": GI[9], "W": W, "p": GI[2], "q": GI[4], "r": GI[6], "s": GI[7], "t": GI[8],
       "n": JA[0], "h": JA[1], "i": JA[2], "l": JA[3], "m": JA[4], "x": CR[1], "y": CR[3], "z": CR[4], "u": DE[3], "v": DE[4], "o": DE[5]}
KEY.update({str(k): FE[k] for k in range(1, 8)})

ICONS = {
    # a yellow box with a dial, its probe on a cable, ticking
    "GeigerCounter": ("................",
                      "...KKKKKK.......",
                      "..KtttssrK...5..",
                      "..KsKKKKrK.5..6.",
                      ".KKsK..KrKK.6...",
                      "KttsssssssrK..5.",
                      "KtKKKKKKKKrK....",
                      "KsKeeezedKrKKKK.",
                      "KsKeezeedKqKdebK",
                      "KsKdzdddcKqKcdbK",
                      "KrKKKKKKKKqKKKKK",
                      "KrrrrqqqqqqK.b..",
                      "KrK6KqKbKbqKbb..",
                      "KqK5KqqqqqpKK...",
                      ".KKKKKKKKKKK....",
                      "................"),
    # one who shines, and two who have it from them
    "HotZone": ("......kkkk......",
                "..5..k6776k..5..",
                "....k67WW76k....",
                ".KKKk67WW76kKKK.",
                "KdedKk6776kKdecK",
                "KdccKkk66kkKdcbK",
                "KcccKk7776kKccbK",
                ".KKKk776676kKKK.",
                "Kuo5k76ww67k5ovK",
                "Kvo6k66WW66k6ovK",
                "Kvo6k66WW65k6ovK",
                "Kuv5k56ww65k5vuK",
                "KuvKk555555kKvuK",
                "KuvKk455554kKvuK",
                ".KKKkkkkkkkkKKK.",
                "................"),
    # a shower, and what comes off under it
    "Decontamination": ("..KKKKK.........",
                        ".KdeedcK........",
                        ".KeKKKKcK.......",
                        ".KdK..KKcKKK....",
                        ".KdK.KdeeddcK...",
                        ".KcK.KKKKKKKKK..",
                        ".KcK.o..o..o..o.",
                        ".KcK..v..o..v...",
                        ".KcK.o.kkk.v..o.",
                        ".KcK..k676k..o..",
                        ".KbK.vk555k.v...",
                        ".KbK..k2k2k..o..",
                        ".KbK.o.k5k.v....",
                        ".KbK..v.k.o..v..",
                        ".KKK...v...v....",
                        "................"),
    # two halves of a sphere, brought too close
    "CriticalMass": (".....KKKKKK.....",
                     "...KKeeddcKK....",
                     "..KdeedddccbK...",
                     ".KdeddddcccbbK..",
                     ".KddddcccccbbK.5",
                     "5KKKKKKKKKKKKK..",
                     "..5677wWWw7765.5",
                     "5.567wWWWWw765..",
                     "..5677wWWw7765.5",
                     "5KKKKKKKKKKKKK..",
                     ".KcccccbbbbbaK.5",
                     ".KbcccbbbbbaaK..",
                     "..KbbbbbbaaaK...",
                     "...KKbbaaaKK....",
                     ".....KKKKKK.....",
                     "................"),
    # half a heart, still burning
    "HalfLife": ("................",
                 "..kkkk....KKKK..",
                 ".k6667k..KcbbbK.",
                 "k67ww76kKcbaaabK",
                 "k67w7766kKbaaaaK",
                 "k677776kKbaaaaaK",
                 "k5677766kKaaaaaK",
                 "k456776kKaaaaaaK",
                 ".k456665kKaaaaK.",
                 "..k4565kKaaaaK..",
                 "...k4565kKaaK...",
                 "....k45kKaaK....",
                 ".....k45kKK.....",
                 "......k4kK......",
                 ".......kK.......",
                 "................"),
    # her last word
    "OmegaRay": ("................",
                 ".....kkkkkk.....",
                 "...kk567765kk...",
                 "..k5677777765k..",
                 "..k567kkkk765k..",
                 ".k567k.55.k765k.",
                 ".k567k.77.k765k.",
                 ".k567k7WW7k765k.",
                 ".k456k7WW7k654k.",
                 "..k456kWWk654k..",
                 "..k456kWWk654k..",
                 ".kkk46kWWk64kkk.",
                 "k45666kWWk66654k",
                 "k34555kWWk55543k",
                 ".kkkkk5WW5kkkkk.",
                 "......5ww5......"),
    # three of them, gone out
    "ColdScales": ("..KKKKKKKKKKKK..",
                   ".KaaaaaaaaaaaaK.",
                   "KaaaaaamaaaaaaaK",
                   "KaaaaaamlaaaaaaK",
                   "KaaamaamlaamaaaK",
                   "KaaamlmllhaiaaaK",
                   "KaaalmmlliiihaaK",
                   "KamaalmlliihaanK",
                   "KalmilmliihhhnhK",
                   "KaalmimliihnhhaK",
                   "KaaillmliihhnaaK",
                   "KaaaiilliihnaaaK",
                   "KoaaaniihhnaaoaK",
                   "KaoaaaannaaaoaaK",
                   ".KaaaaaaaaaaaaK.",
                   "..KKKKKKKKKKKK.."),
}


def chain():
    """One sets off the next: three bursts, each smaller than the one that lit it, a spark on its way from each."""
    im = Image.new("RGBA", (16, 16))

    def star(cx, cy, r):
        cells = {}
        for y in range(16):
            for x in range(16):
                u = (abs(x - cx) ** 0.62 + abs(y - cy) ** 0.62) / r ** 0.62
                if u <= 1:
                    cells[(x, y)] = W if u < 0.36 else GI[9] if u < 0.55 else FE[7] if u < 0.78 else FE[5]
        for (x, y) in list(cells):
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cells.setdefault((x + i, y + j), EM[0])
        for (x, y), c in cells.items():
            if 0 <= x < 16 and 0 <= y < 16:
                im.putpixel((x, y), c + (255,))
    for (x, y), c in {(8, 6): FE[5], (9, 6): FE[6], (12, 7): FE[5], (12, 8): FE[6], (7, 13): FE[4], (9, 13): FE[5]}.items():
        im.putpixel((x, y), c + (255,))
    star(5, 9, 5.4)
    star(12, 3, 3.4)
    star(12, 12, 2.6)
    return im


def icon(rows):
    im = Image.new("RGBA", (16, 16))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row[:16]):
            if ch in KEY:
                im.putpixel((x, y), KEY[ch] + (255,))
    return im


# --- the shell of hexagons -------------------------------------------------------------------------------------------------------------------------------------------------------
def hexagons():
    """The middles of a honeycomb over a disc, nearest first."""
    s, out = 5.2, []
    for r in range(-5, 6):
        for q in range(-5, 6):
            x, y = s * math.sqrt(3) * (q + r / 2), s * 1.5 * r
            if math.hypot(x, y) < 25:
                out.append((x, y))
    return sorted(out, key=lambda p: math.hypot(*p))


def hex_dist(dx, dy, s):
    """How far inside a pointy hexagon of radius `s` a point lies (> 0: inside)."""
    dx, dy = abs(dx), abs(dy)
    return min(s * math.sqrt(3) / 2 - dx, (s * math.sqrt(3) / 2) - (dx * 0.5 + dy * math.sqrt(3) / 2))


def comb(x, y, s):
    """How far a point is from the nearest edge of a honeycomb of cells of radius `s` (px)."""
    r = y / (1.5 * s)
    q = x / (math.sqrt(3) * s) - r / 2
    best = None
    for i in (math.floor(q), math.floor(q) + 1):
        for j in (math.floor(r), math.floor(r) + 1):
            d = hex_dist(x - math.sqrt(3) * s * (i + j / 2), y - 1.5 * s * j, s)
            best = d if best is None or d > best else best
    return best


def shell(k):
    """0-2 it snaps shut, from a loose ring to a ball of honeycomb whose cells show where one looks through most of it, at the rim; 3-4 the blow runs out over it; 5-10 every plate flies its own way, smaller and smaller."""
    im, mid = Image.new("RGBA", (64, 64)), 31.5
    px = im.load()
    if k <= 4:
        big = (31.0, 29.5, 28.0, 28.4, 28.0)[k]
        for y in range(64):
            for x in range(64):
                dx, dy = x - mid, y - mid
                d = math.hypot(dx, dy)
                if d > big:
                    continue
                u, lit = d / big, dx + dy < -4
                turn = (math.atan2(dy, dx) + math.pi) / (2 * math.pi)
                bulge = 1.0 / max(0.45, math.sqrt(max(0.0, 1 - (u * 0.86) ** 2)))                   # the cells crowd together towards the rim, as on a ball
                edge = comb(dx * bulge, dy * bulge, 6.4)
                c = None
                if d > big - 1.6:
                    if not (k == 0 and int(turn * 24) % 3 == 0) and not (k == 1 and int(turn * 24) % 6 == 0):
                        c = GI[9] if k in (2, 3) and lit else FE[7] if lit else FE[5]
                elif k >= 1:
                    front = (None, None, None, 0.34, 0.74)[k]
                    near = front is not None and abs(u - front) < 0.15
                    if edge < 0.85 and (u > (0.72, 0.62, 0.40, 0.0, 0.30)[k] or near):
                        c = GI[9] if near else FE[6] if lit and u > 0.6 else FE[4] if u > 0.6 else FE[3]
                    elif near and (x + y) % 2 == 0:
                        c = FE[6]
                    elif u > 0.80 and (x + y) % 2 == 0:
                        c = FE[2]
                if c:
                    px[x, y] = c + (255,)
        return im

    def plate(cx, cy, s, bright, filled):
        for y in range(int(mid + cy - s) - 1, int(mid + cy + s) + 3):
            for x in range(int(mid + cx - s) - 1, int(mid + cx + s) + 3):
                if not (0 <= x < 64 and 0 <= y < 64):
                    continue
                d = hex_dist(x - mid - cx, y - mid - cy, s)
                if d < 0:
                    continue
                if d < 1.0:
                    px[x, y] = FE[min(7, bright + (1 if (x - mid - cx) + (y - mid - cy) < 0 else 0))] + (255,)
                elif filled and (x + y) % 2 == 0:
                    px[x, y] = FE[max(1, bright - 4)] + (255,)

    t = k - 4
    for n, (cx, cy) in enumerate(hexagons()):
        spin = 1.0 + 0.15 * t * (1 - 0.05 * t) + 0.10 * ((n * 7) % 5) * t / 4.0
        s = 5.4 - 0.70 * t - 0.12 * ((n * 3) % 4)
        if s >= 1.2:
            plate(cx * spin, cy * spin + 0.10 * t * t, s, max(3, 7 - t // 2 - (n % 2)), t < 3 and n % 3 == 0)
    return im


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--preview")
    a.add_argument("--no-export", action="store_true")
    args = a.parse_args()
    icons = {name: icon(rows) for name, rows in ICONS.items()}
    icons["ChainReaction"] = chain()
    icons["OmegaSpent"] = icon([row.translate(str.maketrans("k1234567wW", "Kaaabbccde")) for row in ICONS["OmegaRay"]])
    frames = [shell(k) for k in range(11)]
    if not args.no_export:
        for name, im in icons.items():
            export(im, OUT + (name if name in ("ColdScales", "OmegaSpent") else "Node_" + name) + ".png")
        export(sheet(frames), OUT + "HalfLifeShell.png")
    if args.preview:
        preview(list(icons.values()), args.preview, scale=9)
        preview(frames, args.preview.replace(".png", "_fx.png"), scale=3)


if __name__ == "__main__":
    main()
