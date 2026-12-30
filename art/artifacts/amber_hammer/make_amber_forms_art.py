"""The Amber Hammer's two forms, what its slams and its throw call up, and the amber that keeps its wielder (D4), 0.93.0. Run from the repo root:

    python -P art/artifacts/amber_hammer/make_amber_forms_art.py [--preview FILE [--part forms|effects|meteor|shell|icons]]

User, 2026-12-29 (0.93.0): ""Jadefyed" instead of "primeval maw" transforms the amber into jade"; ""Amber Reliquary" keep the handle sacred design but instead of the angelic plating arround the amber make it just
a cool faint holy aura arround the stone"; "right click attacks shatter on impact ... (the skull should still return)"; "a burning amber meteor"; ""Preserved" ... encases the player in amber". The base is the
user's own hammer, pixel for pixel (make_amber_hammer_art.py, imported here and not touched). The forms of 0.92.0, a maw of bone and a gold shrine, are in previous/make_amber_forms_art_0-92-0.py.

Everything the hammer does is drawn three times over, a column each: in AMBER, in JADE, and (the reliquary's) in LIGHT.

Outputs, Content/Secrets/WellPreserved/:
    JadefiedHammer.png, _Headless, _Glow; JadefiedHammerAmber.png, _Glow      the slab in jade, veined and polished, and the gem on the pommel; on the base's own canvas
    AmberReliquary.png, _Headless, _Glow; AmberReliquaryAmber.png, _Glow      the base's slab with a light in its sockets, the haft with small wings and ribbons
    AmberReliquary_Aura.png       AURA_FRAMES frames of the light that lies round the stone; drawn as light (added), turned with the hammer
    AmberSkull.png                the fossil out of the amber, a row a form
    AmberSpike.png, AmberMeteor.png, AmberMeteor_Blast.png, AmberShatter.png, AmberShard.png      a column a form (the meteor and its blast two)
    AmberShell.png                the amber round a player: skin, then body (the game draws that thin); SHELL_FRAMES rows: it grows, stands, cracks; a pair of columns for amber, one for jade
    Node_<Name>.png               the research nodes' icons; AmberWrath.png, AmberRest.png: the two buffs'
    AmberArtData.cs               the sizes
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for d in ("../../templates", "../../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
import make_amber_hammer_art as base  # noqa: E402
from rig import RAMP  # noqa: E402

AMBER, FOSSIL, MAUL = base.AMBER, base.FOSSIL, base.MAUL
GILT, IVORY, CARMINE, JADE, FEL, EMERALD, CHAR = ([tuple(c) for c in RAMP[k]] for k in ("gilt", "ivory", "carmine", "jadey_jade", "fel", "emerald", "charcoal"))
WHITE = (255, 255, 255)
CLEAR = (0, 0, 0, 0)
Z = 8


class Look:
    """One of the three: `stone` six steps from its edge to its light, `edge` its outline, `fire` five steps from the tail's hem to its heart, `smoke` what is left."""

    def __init__(self, stone, edge, fire, smoke, bone, holy=False):
        self.stone, self.edge, self.fire, self.smoke, self.bone, self.holy = stone, edge, fire, smoke, bone, holy


BONE = [FOSSIL[0], FOSSIL[1], FOSSIL[2], FOSSIL[3], FOSSIL[4], FOSSIL[5], FOSSIL[6]]
LOOKS = (
    Look(AMBER, CARMINE[1], (CARMINE[1], AMBER[0], AMBER[2], AMBER[4], IVORY[5]), (CHAR[2], CHAR[1]), BONE),
    Look([JADE[1], JADE[2], JADE[3], JADE[4], JADE[5], (255, 255, 255)][:6], JADE[0], (EMERALD[1], EMERALD[2], EMERALD[4], FEL[6], IVORY[5]), (EMERALD[1], JADE[0]), BONE),
    Look([GILT[4], GILT[6], GILT[7], GILT[8], IVORY[5], WHITE], GILT[2], (GILT[4], GILT[6], GILT[8], GILT[9], WHITE), (GILT[5], GILT[3]), [GILT[1], GILT[3], IVORY[2], IVORY[3], IVORY[4], IVORY[5], WHITE], holy=True),
)


def stamp(px, x0, y0, rows, key, over=True):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in key and (over or (x0 + i, y0 + j) not in px):
                px[(x0 + i, y0 + j)] = key[ch]


# ---- the forms -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
SOCKETS = ((21, 6), (22, 6), (23, 6), (21, 7), (22, 7), (23, 7), (26, 7), (27, 7))
TO_JADE = {AMBER[0]: JADE[1], AMBER[1]: JADE[2], AMBER[2]: JADE[3], AMBER[3]: JADE[4], AMBER[4]: JADE[5], AMBER[5]: JADE[5]}
# clouds and veins of the stone, in the slab's own px: pale ones over the dark side, dark ones over the light; each a pixel-perfect line
PALE = (((8, 3), (9, 4), (10, 4), (11, 5)), ((6, 9), (7, 9), (8, 10)), ((29, 3), (30, 4), (31, 4), (32, 5), (33, 6)), ((33, 12), (34, 13), (35, 13)), ((10, 15), (11, 16), (12, 16)), ((28, 15), (29, 15), (30, 16)))
DARK = (((13, 2), (14, 3), (15, 3)), ((9, 7), (10, 8), (11, 8)), ((31, 8), (32, 9), (32, 10)), ((7, 13), (8, 13), (9, 12)), ((26, 16), (27, 16)), ((36, 15), (37, 15)))
GLOSS = ((9, 1), (10, 1), (11, 1), (12, 1), (13, 1), (7, 3), (6, 4), (6, 5), (6, 6), (5, 8), (5, 9), (4, 11), (22, 1), (23, 1), (24, 1))


def jadefied(px, cells):
    """The very slab, turned to jade: its rim dark, its light green and milky, veins through it, a polish along its upper left."""
    out = {q: TO_JADE.get(c, c) if q in cells or q[1] >= 68 else c for q, c in px.items()}
    for (x, y), c in px.items():                                                                                          # the fossil's gold rim, and the resin between its teeth
        if (x, y) in cells and 12 <= x <= 31 and 3 <= y <= 15 and tuple(c) in (base.FGOLD[0], base.FGOLD[1]):
            out[(x, y)] = JADE[1] if tuple(c) == base.FGOLD[0] else JADE[2]
    ramp = JADE
    for lines, by in ((PALE, 1), (DARK, -1)):
        for line in lines:
            for q in line:
                if q in cells and out.get(q) in ramp:
                    out[q] = ramp[min(5, max(1, ramp.index(out[q]) + by))]
    for q in GLOSS:
        if q in cells and out.get(q) in ramp:
            out[q] = JADE[5]
    return out


WING = (                                                                        # the left one, off the hub: three rows of feathers
    "KK..........",
    "KWWKK.......",
    ".KWWWWKKK...",
    "..KKwWWWWWKK",
    ".KWWWwwWWWWW",
    "..KKWWWwwwWW",
    "....KKWWWwww",
    "......KKKwww",
    ".........KKK",
)
FEATHER = {"K": IVORY[0], "w": IVORY[3], "W": IVORY[5]}


def saint(px):
    for k, q in enumerate(SOCKETS):
        px[q] = AMBER[5] if k in (0, 5, 7) else WHITE


def wings(px):
    for (x, y) in [q for q in px if 17 <= q[1] <= 24 and not 18 <= q[0] <= 24]:
        del px[(x, y)]
    for j, row in enumerate(WING):
        for i, ch in enumerate(row):
            if ch in FEATHER:
                px[(7 + i, 18 + j)] = FEATHER[ch]
                px[(35 - i, 18 + j)] = {"W": IVORY[4], "w": IVORY[2], "K": IVORY[0]}[ch]


def ribbons(px):
    for side, xs in ((-1, (18, 18, 17, 17, 16, 16, 17, 17, 16, 15, 15, 16)), (1, (23, 23, 24, 24, 24, 25, 25, 24, 24, 25, 26, 26))):
        for k, x in enumerate(xs):
            y = 37 + k
            px[(x, y)] = IVORY[5] if k % 5 else IVORY[4]
            px[(x + side, y)] = IVORY[3] if k < 11 else IVORY[1]


LIGHTS = {AMBER[3], AMBER[4], AMBER[5], WHITE}


def lights(px, among=LIGHTS):
    return {q: c for q, c in px.items() if tuple(c) in among}


def forms():
    out, cells = {}, base.amber_mask()
    whole, head, metal = base.build()[0], base.head_only(), base.metal_only()
    x0, y0, x1, y1 = base.bbox(head)
    box = ((x1 - x0, y1 - y0), (x0, y0))
    jade_cells = {q for q in cells if tuple(whole[q]) in TO_JADE or q in head and tuple(whole[q]) == tuple(head[q])}     # not the metal over it
    jw, jh, jm = jadefied(whole, jade_cells), jadefied(head, cells), jadefied(metal, set())
    green = {JADE[4], JADE[5]}
    holy = dict(metal)
    wings(holy)
    ribbons(holy)
    rh = dict(head)
    saint(rh)
    rw = {q: c for q, c in rh.items()}
    rw.update(holy)
    for name, w, m, h, shine in (("JadefiedHammer", jw, jm, jh, green), ("AmberReliquary", rw, holy, rh, LIGHTS)):
        out[name] = base.to_image(w)
        out[name + "_Headless"] = base.to_image(m)
        out[name + "_Glow"] = base.to_image(lights(w, shine))
        out[name + "Amber"] = base.to_image(h, 2, *box)
        out[name + "Amber_Glow"] = base.to_image(lights(h, shine), 2, *box)
    return out


AURA, AURA_FRAMES, AURA_PAD = (66, 45), 12, 13
HOLY = (255, 240, 196)


def lit(v, c=HOLY):
    """Light on black, `v` 0..1 of it: the game adds it."""
    return tuple(int(round(c[k] * v + (255 - c[k]) * max(0.0, v - 0.75) * 1.6)) if v < 1 else 255 for k in range(3))


def aura():
    """The light round the reliquary's stone, faint: a soft bloom that hugs it and breathes, a fine line of light a step off its edge, thin rays that turn slowly, and motes that rise from it. Light on
    black, in flat steps on the sprites' own px. The slab's px (0, 0) is at (AURA_PAD, AURA_PAD) here."""
    cells = base.amber_mask()
    rim = [(cx, cy) for cx, cy in cells if any((cx + i, cy + j) not in cells for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    far = {}
    for y in range(AURA[1]):
        for x in range(AURA[0]):
            sx, sy = x - AURA_PAD, y - AURA_PAD
            if (sx, sy) in cells:
                continue
            far[(x, y)] = (math.sqrt(min((sx - cx) ** 2 + (sy - cy) ** 2 for cx, cy in rim)), math.atan2((sy - 9) * 1.35, sx - 21))
    out = []
    for f in range(AURA_FRAMES):
        im = Image.new("RGBA", AURA, (0, 0, 0, 255))
        t = math.tau * f / AURA_FRAMES
        for (x, y), (d, a) in far.items():
            breath = 0.5 + 0.5 * math.sin(t)
            v = 0.50 * math.exp(-((d / (4.0 + 0.7 * breath)) ** 1.5))                                                        # the bloom
            ray = max(0.0, math.cos(a * 6 + t)) ** 10 + 0.6 * max(0.0, math.cos(a * 6 + math.pi + t * 2)) ** 14              # six long, six short, turning a sixth and a third of the way
            v += 0.42 * ray * math.exp(-((d / 7.4) ** 2.2))
            v += (0.34 + 0.12 * math.sin(a * 5 - 2 * t)) * math.exp(-(((d - 3.0) / 0.62) ** 2))                               # the line
            step = 1 / 9.0
            v = math.floor(v / step + (0.28 if (x + y) % 2 else -0.28) + 0.5) * step
            if v > 0.04:
                im.putpixel((x, y), lit(min(1.0, v)) + (255,))
        for k in range(7):
            p = (f / AURA_FRAMES + k * 0.619) % 1
            a = k * 2.399 + 0.7
            x, y = AURA_PAD + 21 + math.cos(a) * (18 + 8 * p), AURA_PAD + 9 + math.sin(a) * (10 + 7 * p)
            glow = math.sin(math.pi * p) ** 0.7
            for i, j, w in ((0, 0, 1.0), (1, 0, 0.42), (-1, 0, 0.42), (0, 1, 0.42), (0, -1, 0.42)):
                u, w_ = (int(x) + i, int(y) + j), w * glow
                if (i, j) != (0, 0) and k % 3:
                    continue
                if u in far and w_ > 0.15:
                    im.putpixel(u, lit(w_) + (255,))
        out.append(im)
    return out


# ---- painted large, made small ----------------------------------------------------------------------------------------------------------------------------------------------------------------
class Big:
    """Painted Z times its size, made small by the commonest colour, outlined in `edge`. (0, 0) is the middle of the bottom edge, y up; `mid`: the middle of it all."""

    def __init__(self, w, h, mid=False):
        self.w, self.h, self.low = w, h, h / 2 if mid else 0
        self.im = Image.new("RGBA", (w * Z, h * Z), CLEAR)
        self.d = ImageDraw.Draw(self.im)

    def at(self, x, y):
        return (x + self.w / 2) * Z, (self.h - self.low - y) * Z

    def poly(self, pts, c):
        self.d.polygon([self.at(*p) for p in pts], fill=tuple(c) + (255,) if c else CLEAR)

    def disc(self, x, y, r, c, ry=None):
        (x0, y0), ry = self.at(x, y), ry or r
        self.d.ellipse((x0 - r * Z, y0 - ry * Z, x0 + r * Z, y0 + ry * Z), fill=tuple(c) + (255,) if c else CLEAR)

    def line(self, pts, c, wide):
        self.d.line([self.at(*p) for p in pts], fill=tuple(c) + (255,), width=max(1, int(wide * Z)), joint="curve")

    def small(self, edge=None, least=0.42):
        src, px = self.im.load(), {}
        for y in range(self.h):
            for x in range(self.w):
                votes = {}
                for j in range(1, Z, 2):
                    for i in range(1, Z, 2):
                        c = src[x * Z + i, y * Z + j]
                        votes[c] = votes.get(c, 0) + 1
                solid = {c: n for c, n in votes.items() if c[3]}
                if sum(solid.values()) >= least * (Z // 2) ** 2:
                    px[(x, y)] = max(solid.items(), key=lambda q: q[1])[0]
        im = Image.new("RGBA", (self.w, self.h), CLEAR)
        for q, c in px.items():
            im.putpixel(q, c)
        if edge is not None:
            for y in range(self.h):
                for x in range(self.w):
                    if (x, y) not in px and any((x + i, y + j) in px for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        im.putpixel((x, y), tuple(edge) + (255,))
        return im


def grid(columns):
    """Columns of cells, all of a size, at 2x, 2 px after each."""
    w, h = columns[0][0].size
    im = Image.new("RGBA", ((w * 2 + 2) * len(columns), (h * 2 + 2) * len(columns[0])), CLEAR)
    for i, cells in enumerate(columns):
        for k, c in enumerate(cells):
            im.paste(c.resize((w * 2, h * 2), Image.NEAREST), (i * (w * 2 + 2), k * (h * 2 + 2)))
    return im


# ---- the skull, out of the amber ----------------------------------------------------------------------------------------------------------------------------------------------------------------
SKULL = (26, 18)


def skull(look, eyes):
    """The fossil by itself, looking left: a hunter's skull, all windows and teeth, its jaw a little open."""
    b, B = Big(*SKULL, mid=True), look.bone
    b.poly([(-12.0, -1.6), (-12.2, 1.2), (-10.6, 3.2), (-6.6, 4.4), (-2.6, 5.2), (0.6, 7.2), (4.2, 7.9), (8.2, 7.4), (11.4, 5.0), (12.2, 1.6), (11.2, -1.8), (8.6, -3.0), (6.6, -2.2), (-3.0, -2.0), (-9.6, -2.4)], B[4])
    b.poly([(-12.0, 0.6), (-10.6, 3.2), (-6.6, 4.4), (-2.6, 5.2), (0.6, 7.2), (4.2, 7.9), (8.2, 7.4), (6.6, 6.4), (3.4, 6.6), (0.6, 5.8), (-2.2, 3.9), (-6.6, 3.0), (-10.2, 1.6)], B[6])
    b.poly([(12.2, 1.6), (11.2, -1.8), (8.6, -3.0), (6.6, -2.2), (-3.0, -2.0), (-9.6, -2.4), (-12.0, -1.6), (-11.8, -0.8), (-4.0, -0.7), (6.0, -0.9), (9.4, 0.6), (10.6, 3.4), (11.6, 4.0)], B[2])
    b.poly([(-10.6, 1.9), (-8.8, 2.4), (-9.2, 0.9)], B[0])                                                              # the nostril, the window before the orbit, the orbit, the one behind it
    b.poly([(-5.6, 0.4), (-2.6, 3.4), (-0.4, 3.0), (-0.8, 0.4)], B[0])
    b.disc(3.4, 3.2, 2.3, B[0], 2.5)
    b.poly([(7.4, 0.2), (7.8, 5.2), (9.8, 3.8), (9.8, 0.6)], B[0])
    b.poly([(-11.2, -1.8), (9.8, -1.6), (10.0, -4.0), (-10.8, -5.6)], B[0])                                                  # the dark of its mouth
    b.poly([(-12.0, -1.6), (-3.0, -2.0), (6.6, -2.2), (6.4, -1.2), (-4.0, -0.9), (-11.8, -0.8)], B[2])
    b.poly([(-11.4, -6.4), (-9.8, -4.9), (-2.0, -5.0), (5.0, -4.2), (9.6, -2.4), (10.6, -4.4), (8.6, -7.0), (2.0, -8.0), (-6.0, -8.2), (-10.8, -7.9)], B[3])          # the jaw
    b.poly([(-11.4, -6.4), (-9.8, -4.9), (-2.0, -5.0), (5.0, -4.2), (9.6, -2.4), (9.2, -3.6), (4.0, -5.4), (-3.0, -6.0), (-9.6, -5.9)], B[5])
    for k in range(6):                                                                                                    # teeth, every other one longer
        x, long = -11.0 + k * 2.5, 2.6 if k % 2 == 0 else 1.7
        b.poly([(x, -2.0), (x + 1.7, -2.0), (x + 0.7, -2.0 - long)], WHITE if k % 2 == 0 else B[6])
    for k in range(5):
        x = -9.7 + k * 2.5
        b.poly([(x, -5.2), (x + 1.5, -5.2), (x + 0.8, -3.4)], B[6])
    im = b.small(edge=B[0])
    x, y = int(SKULL[0] / 2 + 3.4), int(SKULL[1] / 2 - 3.4)
    for q, c in (((x, y), eyes[0]), ((x - 1, y), eyes[1]), ((x, y + 1), eyes[1])):
        im.putpixel(q, tuple(c) + (255,))
    return im


# ---- spikes, meteor, blast ------------------------------------------------------------------------------------------------------------------------------------------------------------------------
SPIKE = (20, 32)
SPIKES = (((0, 29, 7.6, -1.5), (-6.4, 15, 4.6, -3.4), (6.2, 18, 5.0, 3.2)), ((-1.5, 24, 6.8, 2.4), (5.6, 21, 5.6, 3.8), (-6.6, 12, 4.2, -3.0)), ((1.6, 30, 7.2, 3.4), (-5.2, 22, 5.8, -2.6)),
          ((0, 20, 6.6, -2.8), (6.0, 13, 4.6, 2.8), (-6.0, 17, 5.0, -4.0)))


def spike(shards, look):
    """Shards out of the ground: a facet in the light, one in the shade, the ridge between them, an air bubble."""
    b, S = Big(*SPIKE), look.stone
    for x, tall, wide, lean in sorted(shards, key=lambda q: -q[1]):
        l, r, tip, ridge = (x - wide / 2, -1), (x + wide / 2, -1), (x + lean, tall), (x + wide * 0.08, -1)
        kl, kr, km = (l[0] + lean * 0.62 + 0.3, tall * 0.66), (r[0] + lean * 0.66 - 0.2, tall * 0.60), (ridge[0] + lean * 0.70, tall * 0.70)
        b.poly([l, kl, tip, kr, r], S[2])
        b.poly([ridge, km, tip, kr, r], S[1])
        b.poly([l, kl, (kl[0] + 1.1, kl[1] - 1.5), (l[0] + 1.3, -1)], S[4])
        b.poly([kl, tip, km], S[5])
        b.poly([km, tip, (tip[0] + 0.2, tip[1] - 3), kr], S[3])
        b.disc(x + lean * 0.3 - wide * 0.12, tall * 0.34, 0.8, S[5])
        b.poly([(l[0], -1), (r[0], -1), (r[0], 1.6), (l[0], 2.6)], S[0])
    return b.small(edge=look.edge)


# the meteor (0.94.0, user: "the amber meteor design could use improvements"; the ball with a cone behind it is in previous/make_amber_forms_art_0-93-0.py): a rough lump of the stone that tumbles, a claw in it, white hot
# where it meets the air; its fire is torn back over it in tongues, with chips of the stone and sparks among them
METEOR, METEOR_FRAMES, METEOR_ROWS = (74, 108), 12, 6                                                                         # two columns a form
ROCK, ROCK_R = (52.0, 86.0), 14.2
FRONT = (0.50, 0.866)                                                                                                        # the way it falls, y down


class Flow:
    """Value noise that closes after `n` cells along the wind."""

    def __init__(self, seed, n, m=64):
        rng = random.Random(seed)
        self.n, self.m = n, m
        self.v = [[rng.random() for _ in range(n)] for _ in range(m)]

    def at(self, x, y):
        x, y = x % self.n, y % self.m
        i, j = int(x), int(y)
        u, w = x - i, y - j
        u, w = u * u * (3 - 2 * u), w * w * (3 - 2 * w)
        k, h = (i + 1) % self.n, (j + 1) % self.m
        return (self.v[j][i] * (1 - u) + self.v[j][k] * u) * (1 - w) + (self.v[h][i] * (1 - u) + self.v[h][k] * u) * w


GUST, LICK = Flow(21, 24), Flow(22, 48)


def solid():
    """A rough lump: the flat sides round a handful of points thrown about a ball. [corner], [side]."""
    rng, corners = random.Random(14), []
    while len(corners) < 12:
        z, a = rng.uniform(-1, 1), rng.uniform(0, math.tau)
        r = math.sqrt(1 - z * z)
        q = (r * math.cos(a), r * math.sin(a), z)
        if all(sum((u - v) ** 2 for u, v in zip(q, p)) > 0.60 for p in corners):
            corners.append(q)
    corners = [tuple(c * k * m for c, m in zip(q, (1.12, 0.96, 1.0))) for q in corners for k in (rng.uniform(0.82, 1.20),)]
    sides, n = [], len(corners)
    for i in range(n):
        for j in range(i + 1, n):
            for h in range(j + 1, n):
                a, b, c = corners[i], corners[j], corners[h]
                u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
                m = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                over = [sum(m[k] * (p[k] - a[k]) for k in range(3)) for q, p in enumerate(corners) if q not in (i, j, h)]
                if all(o < 0 for o in over) or all(o > 0 for o in over):
                    sides.append((i, j, h))
    return corners, sides


CORNERS, SIDES = solid()


def rolled(p, a):
    """Turned by `a` about an axis that leans out of the picture (y down)."""
    ux, uy, uz = 0.30, -0.36, 0.883
    x, y, z = p
    c, s = math.cos(a), math.sin(a)
    dot = (ux * x + uy * y + uz * z) * (1 - c)
    return x * c + (uy * z - uz * y) * s + ux * dot, y * c + (uz * x - ux * z) * s + uy * dot, z * c + (ux * y - uy * x) * s + uz * dot


def rock(frame, look):
    """The lump itself, art px: flat sides, each as light as it faces the light, white hot where it faces the wind, burnt where it doesn't."""
    b, S, turn = Big(*METEOR), look.stone, math.tau * frame / METEOR_FRAMES
    cx, cy = ROCK[0] - METEOR[0] / 2, METEOR[1] - ROCK[1]
    pts = [rolled(q, turn) for q in CORNERS]
    lit = {}
    for k, (i, j, h) in enumerate(SIDES):
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = pts[i], pts[j], pts[h]
        nx, ny, nz = (y1 - y0) * (z2 - z0) - (z1 - z0) * (y2 - y0), (z1 - z0) * (x2 - x0) - (x1 - x0) * (z2 - z0), (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        n = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
        if (nx * (x0 + x1 + x2) + ny * (y0 + y1 + y2) + nz * (z0 + z1 + z2)) < 0:
            n = -n
        nx, ny, nz = nx / n, ny / n, nz / n
        if nz <= 0.02:
            continue
        sun, wind = max(0.0, nx * -0.62 + ny * -0.50 + nz * 0.60), nx * FRONT[0] + ny * FRONT[1]
        tone = -0.3 + 4.4 * sun ** 1.3 + (4.6 * wind ** 2 if wind > 0 else 0.9 * wind)
        lit[k] = (tone, nz, [(cx + x * ROCK_R, cy - y * ROCK_R) for x, y, _ in (pts[i], pts[j], pts[h])])
    for tone, _, poly in sorted(lit.values(), key=lambda q: q[1]):
        b.poly(poly, S[max(0, min(5, int(tone + 0.5)))])
    edge = tuple(look.edge if not look.holy else GILT[3])
    im = b.small(edge=edge)
    px = im.load()
    if look.bone is None:
        return ridges(im, lit, S, edge)
    # something that lived is in it, a dark shape deep in the stone: a claw
    B = look.bone if not look.holy else [GILT[2], GILT[3], GILT[5], GILT[7]]
    claw = Big(*METEOR)
    c_, s_ = math.cos(turn + 0.6), math.sin(turn + 0.6)

    def put(pts, c):
        claw.poly([(cx + (x * c_ - y * s_), cy - (x * s_ + y * c_)) for x, y in pts], c)
    arc = [(math.cos(a) * 6.4 - 1.6, math.sin(a) * 6.4 + 2.2, 2.9 * (1 - k / 9) ** 0.8) for k in range(10) for a in (math.radians(150 + 19 * k),)]
    outer = [(x * (1 + w / 13) - 0.2, y * (1 + w / 13)) for x, y, w in arc]
    inner = [(x * (1 - w / 7), y * (1 - w / 7)) for x, y, w in arc]
    put(outer + inner[::-1], B[0])
    put([(x * 0.99, y * 0.99) for x, y in outer[1:7]] + [(x * 1.05, y * 1.05) for x, y in inner[1:6]][::-1], B[2])
    put([(-8.6, 6.2), (-5.2, 7.4), (-3.4, 4.8), (-6.4, 3.0)], B[0])
    inside = claw.small()
    q_ = inside.load()
    for y in range(METEOR[1]):
        for x in range(METEOR[0]):
            if q_[x, y][3] and px[x, y][3] and px[x, y][:3] != edge:
                px[x, y] = q_[x, y]
    return ridges(im, lit, S, edge)


def ridges(im, lit, S, edge):
    """The edges between its sides."""
    px = im.load()
    for tone, nz, poly in lit.values():
        c = S[max(0, min(5, int(tone + 1.6)))]
        for (x0, y0), (x1, y1) in ((poly[0], poly[1]), (poly[1], poly[2]), (poly[2], poly[0])):
            if (y1 - y0) * 0.5 + (x1 - x0) < 0:
                continue
            n = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
            for k in range(1, n):
                q = (int(METEOR[0] / 2 + x0 + (x1 - x0) * k / n), int(METEOR[1] - (y0 + (y1 - y0) * k / n)))
                if 0 <= q[0] < METEOR[0] and 0 <= q[1] < METEOR[1] and px[q][3] and px[q][:3] != edge:
                    px[q] = tuple(c) + (255,)
    return im


TONGUES = tuple(zip((-1.0, -0.66, -0.34, 0.0, 0.32, 0.66, 1.0), (40, 60, 74, 92, 78, 58, 38), (4.6, 6.0, 7.2, 8.2, 7.2, 6.0, 4.6), (0.4, 2.9, 5.1, 1.2, 3.8, 0.0, 2.2)))      # from which side of it, how long, how wide, when


def meteor(frame, look):
    """All of it: the fire that streams back over the lump in tongues, the lump, the heat before it, what comes off it."""
    F, S = look.fire, look.stone
    dark, gone = look.smoke
    w, h = METEOR
    im = Image.new("RGBA", METEOR, CLEAR)
    px = im.load()
    cx, cy = ROCK
    bx, by, beat = -FRONT[0], -FRONT[1], math.tau * frame / METEOR_FRAMES                                                    # back, the way the wind goes
    for y in range(h):
        for x in range(w):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            s, t = dx * bx + dy * by, dx * -by + dy * bx
            r = math.hypot(dx, dy)
            gust, lick = GUST.at(s / 9.0 - frame * 2, t / 5.0 + 20), LICK.at(s / 5.0 - frame * 4, t / 2.4 + 31)
            wild = gust * 0.55 + lick * 0.45 - 0.5
            if s < 1:                                                                                                          # before it: a thin hot bow
                edge = ROCK_R + 2.6 + 2.0 * wild
                if r > edge:
                    continue
                v = 0.56 + 0.60 * max(0.0, -s / ROCK_R) ** 1.4 - 0.18 * abs(t) / ROCK_R + 0.20 * wild
            else:
                best = more = 0.0
                for side, long, wide, when in TONGUES:
                    far = s / long
                    if far >= 1:
                        continue
                    at = side * (ROCK_R - 2.4) * (1 - 0.42 * far) + (0.4 + 5.0 * far) * math.sin(s * 0.105 - beat * 2 + when)
                    q = 1 - abs(t - at) / (wide * (1 - far) ** 0.7 * (0.86 + 0.8 * (wild + 0.3) * far))
                    if q <= 0:
                        continue
                    q *= 1.16 - 0.92 * far
                    best, more = (q, best) if q > best else (best, max(more, q))
                v = best + 0.35 * more + wild * (0.30 + 0.75 * min(1.0, s / 70)) - 0.02
                if best <= 0:
                    v = min(v, 0.0) - 0.05
            v += 0.03 if (x + y) % 2 else -0.03
            c = WHITE if v > 1.06 else F[4] if v > 0.90 else F[3] if v > 0.68 else F[2] if v > 0.46 else F[1] if v > 0.26 else F[0] if v > 0.10 else None
            if c is not None:
                px[x, y] = tuple(c) + (255,)
    im.alpha_composite(rock(frame, look))
    rng = random.Random(33)
    for k in range(26):                                                                                                        # sparks, and chips of the stone, on their way back over it
        speed, s0, t0 = rng.choice((1, 1, 2)), rng.random(), rng.uniform(-1, 1)
        p = (s0 + speed * frame / METEOR_FRAMES) % 1.0
        s, t = 6 + p * 88, t0 * (ROCK_R + 6) * (1.05 - 0.30 * p) + 2.0 * math.sin(p * 9 + k)
        x, y = int(cx + bx * s - by * t), int(cy + by * s + bx * t)
        chip = k % 4 == 0 and p < 0.85
        for i, j, c in (((0, 0, S[5]), (1, 0, S[4]), (2, 1, S[2]), (0, 1, S[3]), (1, 1, S[1])) if chip else ((0, 0, F[4] if p < 0.4 else F[3] if p < 0.75 else F[2]),)):
            if 0 <= x + i < w and 0 <= y + j < h:
                px[x + i, y + j] = tuple(c) + (255,)
    return im


BLAST, BLAST_FRAMES, BLAST_ROWS = 124, 10, 5                                                                                # two columns a form: no sheet over 2048 px


class Noise:
    """Value noise on a lattice that closes round a circle."""

    def __init__(self, seed, around, out):
        rng = random.Random(seed)
        self.n, self.m = around, out
        self.v = [[rng.random() for _ in range(around)] for _ in range(out)]

    def at(self, a, r):
        x, y = a / math.tau * self.n % self.n, min(max(r, 0.0), self.m - 1.001)
        i, j = int(x), int(y)
        u, w = x - i, y - j
        u, w = u * u * (3 - 2 * u), w * w * (3 - 2 * w)
        p, q = self.v[j], self.v[j + 1]
        k = (i + 1) % self.n
        return (p[i] * (1 - u) + p[k] * u) * (1 - w) + (q[i] * (1 - u) + q[k] * u) * w


COARSE, FINE = Noise(5, 13, 12), Noise(6, 29, 24)


def lobes():
    rng = random.Random(12)
    out = []
    for ring, (count, far, size) in enumerate(((11, 1.0, 1.0), (7, 0.60, 1.08), (3, 0.22, 1.0))):
        for k in range(count):
            out.append((math.tau * (k + rng.uniform(-0.26, 0.26)) / count + ring * 0.4, far * rng.uniform(0.86, 1.08), size * rng.uniform(0.82, 1.2), rng.uniform(-0.08, 0.10)))
    return out


LOBES = lobes()


def blast(frame, look):
    """Where it comes down (0.94.0): a flash with rays, then a ball of fire made of rolling heads, darker in the creases between them and away from its heart; it cools from outside in, tears open and goes up in smoke.
    A thin wave runs out before it, and the lump's own pieces fly off. Round: on the ground the game shows the upper half of it. The reliquary's is light: no smoke, it thins out in gold."""
    rng, F, S = random.Random(9), look.fire, look.stone
    dark, gone = look.smoke
    holy, m, t = look.holy, BLAST / 2, frame / (BLAST_FRAMES - 1)
    im = Image.new("RGBA", (BLAST, BLAST), CLEAR)
    px = im.load()
    grown = 1 - (1 - min(1.0, (frame + 1.2) / BLAST_FRAMES)) ** 2.6
    reach, size = 41 * grown, 6 + 13.5 * grown * (1 - 0.30 * t * t)
    heat = (1.40, 1.12, 0.98, 0.88, 0.78, 0.67, 0.56, 0.45, 0.35, 0.26)[frame]
    bands = ((1.02, WHITE), (0.84, F[4]), (0.66, F[3]), (0.48, F[2]), (0.32, F[1]), (0.18, F[0]), (0.09, dark), (0.02, gone))
    if holy:
        bands = ((1.18, WHITE), (0.92, IVORY[5]), (0.70, GILT[9]), (0.50, GILT[8]), (0.32, GILT[7]), (0.18, GILT[6]), (0.09, GILT[4]))
    heads = [(m + math.cos(a) * d * reach, m - math.sin(a) * d * reach - 7 * t * t, size * z, off) for a, d, z, off in LOBES]
    for y in range(BLAST):
        for x in range(BLAST):
            dx, dy = x + 0.5 - m, m - y - 0.5
            r, a = math.hypot(dx, dy), math.atan2(dy, dx)
            first = second = -9.0
            warm = 0.0
            for hx, hy, hr, off in heads:
                u = 1 - math.hypot(x + 0.5 - hx, y + 0.5 - hy) / hr
                if u > first:
                    first, second, warm = u, first, off
                elif u > second:
                    second = u
            boil = COARSE.at(a, r / 12 - frame * 0.5 + 6) * 0.5 + FINE.at(a, r / 5 - frame * 0.8 + 9) * 0.5
            first += (boil - 0.5) * (0.34 + 0.9 * t)
            if first <= 0:
                continue
            torn = max(0.0, t - 0.50) * 1.5 * (0.45 + 1.1 * boil)                                                               # it comes apart
            crease = (0.24 - 0.12 * t) * max(0.0, 1 - (first - second) / 0.15)
            v = heat * (0.58 + 0.70 * min(1.0, first * 1.4)) + warm - crease - 0.26 * (r / 60) - torn * (1 - 0.6 * min(1.0, first * 1.6)) + (boil - 0.5) * 0.26
            v += (0.8 - 0.4 * frame) * max(0.0, 1 - r / 26) if frame < 2 else 0
            v += 0.03 if (x + y) % 2 else -0.03
            for least, c in bands:
                if v >= least:
                    px[x, y] = tuple(c) + (255,)
                    break
    if 1 <= frame <= 4:                                                                                                        # the wave, in pieces
        ring = (0, 40, 51, 57.5, 61)[frame]
        for k in range(900):
            a = math.tau * k / 900
            if FINE.at(a * 1.0, 11.3) + 0.12 * (frame - 1) > 0.66:
                continue
            for wide in range(2 if frame < 3 else 1):
                x, y = int(m + math.cos(a) * (ring - wide)), int(m - math.sin(a) * (ring - wide))
                if 0 <= x < BLAST and 0 <= y < BLAST and px[x, y][3] == 0:
                    px[x, y] = tuple(F[4] if frame < 2 and wide == 0 else F[3] if frame < 3 else F[2]) + (255,)
    if frame < 2:                                                                                                              # the flash
        b = Big(BLAST, BLAST, mid=True)
        for k in range(12):
            a, far, thin = math.tau * (k + 0.25) / 12, (58 if k % 2 else 42) * (0.86 if frame == 0 else 1.04), (3.4 if frame == 0 else 1.6)
            b.poly([(math.cos(a) * far, math.sin(a) * far), (-math.sin(a) * thin, math.cos(a) * thin), (math.sin(a) * thin, -math.cos(a) * thin)], F[4] if k % 2 else F[3])
        rays = b.small()
        rays.alpha_composite(im)
        im = rays
        px = im.load()
    # the pieces of it, a light side and a dark one, turning as they go; crumbs between them
    b, q = Big(BLAST, BLAST, mid=True), min(1.0, t * 1.15 + 0.08)
    way = 1 - (1 - q) ** 1.9
    for k in range(17):
        a, v = math.tau * (k * 0.618 % 1.0) + rng.uniform(-0.2, 0.2), rng.uniform(47, 61)
        long, wide, spin, less = rng.uniform(8, 15), rng.uniform(3.4, 6.2), rng.uniform(-2.4, 2.4), 1 - max(0.0, t - 0.55) * 1.8
        if frame < 2 or less <= 0.2:
            continue
        turn, x, y = a + spin * max(0.0, t - 0.2), math.cos(a) * v * (0.50 + 0.50 * way), math.sin(a) * v * (0.50 + 0.50 * way) - 22 * max(0.0, q - 0.2) ** 2
        ux, uy, long, wide = math.cos(turn), math.sin(turn), long * less, wide * less
        p0, p1 = (x + ux * long / 2, y + uy * long / 2), (x - ux * long / 2, y - uy * long / 2)                                  # its point first
        l, r = (x - uy * wide / 2 - ux * long * 0.18, y + ux * wide / 2 - uy * long * 0.18), (x + uy * wide / 2 - ux * long * 0.18, y - ux * wide / 2 - uy * long * 0.18)
        day, night = (S[5] if k % 3 == 0 else S[4]), (S[1] if k % 2 else S[2])
        if -uy + ux * 0.4 < 0:
            day, night = night, day
        b.poly([p0, l, p1], day)
        b.poly([p0, p1, r], night)
    im.alpha_composite(b.small(edge=look.edge if not holy else GILT[3]))
    if frame > 1:
        fly(im.load(), BLAST, look, rng, 26, min(1.0, t * 1.0 + 0.30), (40, 61), 18, frame < 9)
    return im


def fly(px, size, look, rng, count, q, far, drop, alive):
    """Shards of the stone on their way out, slowing down, then down."""
    m, S = size / 2, look.stone
    for k in range(count):
        a, v = math.tau * (k + rng.uniform(-0.3, 0.3)) / count, rng.uniform(*far)
        if not alive:
            continue
        way = 1 - (1 - q) ** 1.8
        x, y = m + math.cos(a) * v * way, m - math.sin(a) * v * way + drop * q * q
        big = 3 if k % 3 == 0 else 2
        for j in range(big):
            for i in range(big):
                u, w = int(x) + i, int(y) + j
                if 0 <= u < size and 0 <= w < size and not (big == 3 and i + j == 0 and k % 2):
                    px[u, w] = (S[5] if i + j == 0 else S[3] if i + j < big else S[1] if k % 2 else S[0]) + (255,)


SHATTER, SHATTER_FRAMES = 100, 8


def shatter(frame, look):
    """What the thrown stone does where it strikes. Amber and jade: a white crack through it, a star of splinters, then all of it on its way out: big pieces, small ones, a cloud of its dust behind them."""
    rng, S, m = random.Random(4), look.stone, SHATTER / 2
    b = Big(SHATTER, SHATTER, mid=True)
    t = frame / (SHATTER_FRAMES - 1)
    out_ = 1 - (1 - t) ** 2.4
    if frame < 4:                                                                                                          # the star
        for c, far, n, thin in ((look.edge, 37, 15, 4.4), (S[1], 34, 15, 3.4), (S[4], 27, 15, 2.2), (WHITE, 18, 15, 1.4)):
            grown, fade = (0.44, 0.86, 1.0, 1.04)[frame], (1.0, 1.0, 0.62, 0.26)[frame]
            for k in range(n):
                a = math.tau * k / n + 0.2 * math.sin(k * 5)
                r = far * grown * (0.62 + 0.62 * ((k * 7) % 5) / 4)
                px, py, w = math.cos(a), math.sin(a), thin * fade
                b.poly([(px * r, py * r), (px * r * 0.3 - py * w, py * r * 0.3 + px * w), (0, 0), (px * r * 0.3 + py * w, py * r * 0.3 - px * w)], c)
        b.disc(0, 0, (13, 11, 7, 3)[frame], WHITE if frame < 3 else S[5])
    im = b.small()
    px = im.load()
    if 1 <= frame <= 6:                                                                                                    # the dust of it: a ragged ring, thinning
        r1, thick = 10 + 35 * out_, (9, 9, 8, 6.5, 5, 3.4)[frame - 1]
        for y in range(SHATTER):
            for x in range(SHATTER):
                dx, dy = x + 0.5 - m, m - y - 0.5
                r, a = math.hypot(dx, dy), math.atan2(dy, dx)
                n = COARSE.at(a, 3 + frame * 0.3) * 0.5 + FINE.at(a, r / 5 - frame * 0.7 + 6) * 0.5
                q = 1 - abs(r - r1 * (0.90 + 0.18 * n)) / (thick * (0.35 + 0.9 * n))
                q -= 0.09 * frame + (0.12 if (x + y) % 2 else 0)
                if q > 0 and px[x, y][3] == 0:
                    px[x, y] = tuple(S[4] if q > 0.52 else S[2] if q > 0.24 else S[1]) + (255,)
    b = Big(SHATTER, SHATTER, mid=True)
    for k in range(17):                                                                                                    # the pieces: a light face and a dark one, turning as they go
        a, v = math.tau * (k + rng.uniform(-0.35, 0.35)) / 17, rng.uniform(26, 45)
        long, wide, spin = rng.uniform(7.0, 13.5), rng.uniform(3.4, 6.0), rng.uniform(-2.2, 2.2)
        turn, less = a + rng.uniform(-0.6, 0.6) + t * spin, 1 - max(0, t - 0.42) * 1.25
        if frame == 0 or less <= 0.24:
            continue
        x, y = math.cos(a) * v * out_, math.sin(a) * v * out_ - 13 * t * t
        ux, uy, long, wide = math.cos(turn), math.sin(turn), long * less, wide * less
        p, q = (x + ux * long / 2, y + uy * long / 2), (x - ux * long / 2, y - uy * long / 2)
        l, r = (x - uy * wide / 2 - ux * long * 0.12, y + ux * wide / 2 - uy * long * 0.12), (x + uy * wide / 2 + ux * long * 0.08, y - ux * wide / 2 + uy * long * 0.08)
        lit_side, dark_side = (S[5] if k % 3 == 0 else S[4]), (S[1] if k % 2 else S[2])
        if -uy + ux * 0.4 < 0:
            lit_side, dark_side = dark_side, lit_side
        b.poly([p, l, q], lit_side)
        b.poly([p, q, r], dark_side)
    pieces = b.small(edge=look.edge)
    im.alpha_composite(pieces)
    px = im.load()
    for k in range(20):                                                                                                    # crumbs
        a, v = math.tau * k / 20 + rng.uniform(-0.15, 0.15), rng.uniform(30, 49)
        x, y = int(m + math.cos(a) * v * out_), int(m - math.sin(a) * v * out_ + 15 * t * t)
        if 0 < frame < 7 and 0 <= x < SHATTER - 1 and 0 <= y < SHATTER - 1:
            px[x, y] = tuple(S[5 if k % 3 == 0 else 3]) + (255,)
            if k % 3 == 0 and frame < 5:
                px[x + 1, y] = tuple(S[3]) + (255,)
    return im


def light_burst(frame):
    """The reliquary's: a cross of light, taller than it is wide, two rings running out of it and splinters of light that rise."""
    S, rng, m = LOOKS[2].stone, random.Random(11), SHATTER / 2
    t = frame / (SHATTER_FRAMES - 1)
    out_ = 1 - (1 - t) ** 2.2
    b = Big(SHATTER, SHATTER, mid=True)
    grown, thin = (0.55, 0.92, 1.0, 1.0, 0.98, 0.9, 0.78, 0.6)[frame], (1.0, 1.0, 0.86, 0.66, 0.46, 0.3, 0.18, 0.1)[frame]
    for k in range(8):                                                                                                     # short rays between the arms
        a = math.tau * (k + 0.5) / 8
        r = (25 if k % 2 else 21) * grown
        w = 2.6 * thin
        px, py = math.cos(a), math.sin(a)
        b.poly([(px * r, py * r), (-py * w, px * w), (py * w, -px * w)], GILT[7])
        b.poly([(px * r * 0.7, py * r * 0.7), (-py * w * 0.5, px * w * 0.5), (py * w * 0.5, -px * w * 0.5)], IVORY[5])
    for c, by, more in ((GILT[6], 1.0, 2.6), (GILT[9], 0.86, 1.4), (WHITE, 0.72, 0.5)):                                      # the cross
        up, side, w = 48 * grown * by, 33 * grown * by, (3.4 + more) * thin
        b.poly([(0, up), (w, 4.5), (0, 0), (-w, 4.5)], c)
        b.poly([(0, -up * 0.92), (w, -4.5), (0, 0), (-w, -4.5)], c)
        b.poly([(side, 0), (4.5, w), (0, 0), (4.5, -w)], c)
        b.poly([(-side, 0), (-4.5, w), (0, 0), (-4.5, -w)], c)
    if frame < 5:
        b.disc(0, 0, (10, 12, 8, 5, 3)[frame], WHITE)
    for start, far, wide in ((0, 45, 1.9), (0.16, 34, 1.3)):
        q = (t - start) / (0.86 - start)
        if 0.08 < q < 1:
            r = 8 + (far - 8) * (1 - (1 - q) ** 2)
            c = WHITE if q < 0.34 else GILT[9] if q < 0.62 else GILT[7]
            n = 60
            for k in range(n):
                if q > 0.6 and k % 4 == 0:
                    continue
                a0, a1 = math.tau * k / n, math.tau * (k + 1) / n
                b.line([(math.cos(a0) * r, math.sin(a0) * r), (math.cos(a1) * r, math.sin(a1) * r)], c, wide * (1.15 - q))
    im = b.small(least=0.36)
    px = im.load()
    for k in range(22):                                                                                                    # little crosses that rise
        a, v = math.tau * k / 22 + rng.uniform(-0.1, 0.1), rng.uniform(16, 44)
        x, y = int(m + math.cos(a) * v * out_), int(m - math.sin(a) * v * out_ - 9 * t)
        life = 1 - t * rng.uniform(0.75, 1.2)
        if life < 0.12 or frame == 0:
            continue
        for i, j in ((0, 0),) + (((1, 0), (-1, 0), (0, 1), (0, -1)) if life > 0.42 and k % 2 else ()):
            if 0 <= x + i < SHATTER and 0 <= y + j < SHATTER:
                px[x + i, y + j] = (WHITE if i == j == 0 else GILT[8]) + (255,)
    return im


SHARD, SHARDS = 10, 4


def shard(k, look):
    b, S = Big(SHARD, SHARD, mid=True), look.stone
    pts = (((0.4, 4.4), (2.4, 0.4), (0.6, -4.2), (-2.2, -0.6)), ((-1.4, 4.0), (1.8, 2.2), (2.0, -2.4), (-0.6, -3.8), (-2.2, 0.4)), ((-3.0, 2.2), (1.4, 3.4), (3.2, -0.4), (0.2, -3.2)), ((0.2, 3.4), (1.8, -0.4), (-0.2, -3.2), (-1.8, 0.2)))[k]
    b.poly(pts, S[2])
    b.poly((pts[0], pts[1], (0.1, 0.2)), S[4])
    b.poly((pts[0], pts[-1], (0.1, 0.2)), S[5])
    b.poly((pts[1], pts[2], (0.1, 0.2)), S[1])
    return b.small(edge=look.edge)


# ---- the amber round a player ------------------------------------------------------------------------------------------------------------------------------------------------------------------------
SHELL, SHELL_GROW, SHELL_FRAMES = (34, 38), 5, 8
LUMP = ((-10.5, 0), (-14.6, 5.5), (-13.4, 14), (-15.2, 21), (-11.8, 29.5), (-5.4, 35.0), (1.6, 36.8), (8.4, 33.6), (13.2, 27.0), (14.8, 18.0), (13.6, 9.0), (15.2, 3.2), (11.0, 0))
FACETS = (((-13.4, 14), (-7.4, 17.4), (-5.4, 35.0)), ((-7.4, 17.4), (-8.4, 5.6), (-10.5, 0)), ((8.4, 33.6), (7.6, 21.4), (14.8, 18.0)), ((7.6, 21.4), (9.6, 8.6), (11.0, 0)), ((9.6, 8.6), (13.6, 9.0)), ((-8.4, 5.6), (-14.6, 5.5)))
BREAKS = (((-2.0, 36.0), (0.6, 28.0), (-3.4, 23.4), (0.4, 17.0), (-1.6, 11.4)), ((0.4, 17.0), (6.4, 14.2), (8.4, 8.6), (12.8, 6.4)), ((-3.4, 23.4), (-9.0, 21.0), (-14.0, 22.4)), ((-1.6, 11.4), (-6.8, 7.0), (-7.4, 1.0)), ((0.6, 28.0), (6.4, 27.4), (11.4, 29.6)))


def shell(frame, look):
    """[skin, body]: what is drawn as it is (its edge, the light on its edges, cracks) and what is seen through. Frames 0..4 it closes from the feet up, 5 whole, 6 and 7 cracked."""
    S = look.stone
    b = Big(*SHELL)
    b.poly(LUMP, S[2])
    b.poly((LUMP[1], LUMP[2], LUMP[3], LUMP[4], LUMP[5], FACETS[0][1], (-8.4, 5.6), (-10.5, 0)), S[3])
    b.poly((LUMP[7], LUMP[8], LUMP[9], (7.6, 21.4)), S[1])
    b.poly((LUMP[9], LUMP[10], LUMP[11], LUMP[12], (9.6, 8.6), (7.6, 21.4)), S[1])
    body = b.small()
    solid = {(x, y) for x in range(SHELL[0]) for y in range(SHELL[1]) if body.getpixel((x, y))[3]}
    if frame < SHELL_GROW:                                                                                               # a jagged edge on its way up
        top = SHELL[1] - (9, 17, 26, 33, 38)[frame]
        keep = {(x, y) for x, y in solid if y >= top + (0, 3, 1, 5, 2, 4, 1, 6)[(x // 2 + frame * 3) % 8] - 2}
    else:
        keep = solid
    skin = Image.new("RGBA", SHELL, CLEAR)
    for x in range(SHELL[0]):
        for y in range(SHELL[1]):
            if (x, y) not in keep:
                body.putpixel((x, y), CLEAR)
    m = SHELL[0] / 2

    def at(p):
        return p[0] + m, SHELL[1] - p[1]
    for (x, y) in keep:
        out4 = [(x + i, y + j) not in keep for i, j in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        if any(out4):
            skin.putpixel((x, y), look.edge + (255,))
    for (x, y) in keep:                                                                                                  # the light inside its edge, upper left; a dimmer one lower right
        if skin.getpixel((x, y))[3]:
            continue
        if skin.getpixel((max(0, x - 1), y))[:3] == look.edge and skin.getpixel((max(0, x - 1), y))[3] or skin.getpixel((x, max(0, y - 1)))[:3] == look.edge and skin.getpixel((x, max(0, y - 1)))[3]:
            skin.putpixel((x, y), (S[5] if x + y < 34 else S[4]) + (254 // 254 * 255,))
        elif (x + 1, y) in keep and skin.getpixel((x + 1, y))[:3] == look.edge and skin.getpixel((x + 1, y))[3]:
            skin.putpixel((x, y), S[1] + (255,))

    def draw(line, c, dots=0):
        for p, q in zip(line, line[1:]):
            (x0, y0), (x1, y1) = at(p), at(q)
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n + 1):
                x, y = int(round(x0 + (x1 - x0) * k / n)), int(round(y0 + (y1 - y0) * k / n))
                if (x, y) in keep and skin.getpixel((x, y))[:3] != look.edge and not (dots and k % dots == 0):
                    skin.putpixel((x, y), tuple(c) + (255,))
    for k, line in enumerate(FACETS):
        draw(line, S[4] if k < 2 or k == 5 else S[3], 4)
    for (x, y) in ((8, 7), (9, 6), (10, 5), (8, 8), (9, 7), (6, 12), (6, 13), (7, 11)):                                       # a gleam
        if (x, y) in keep:
            skin.putpixel((x, y), WHITE + (255,))
    for k in range(6):                                                                                                    # air bubbles
        x, y = (11, 24, 9, 26, 20, 13)[k], (18, 12, 28, 24, 32, 9)[k]
        if (x, y) in keep and frame >= SHELL_GROW:
            skin.putpixel((x, y), S[5] + (255,))
    if frame > SHELL_GROW:
        for line in BREAKS[:3 if frame == SHELL_GROW + 1 else 5]:
            draw(line, WHITE)
    return [skin, body]


# ---- the nodes' icons, 16 x 16 ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
ICON_KEY = dict({k: AMBER[int(k)] for k in "012345"}, K=CARMINE[0], k=CARMINE[1], B=FOSSIL[0], b=FOSSIL[2], w=FOSSIL[4], W=IVORY[5], g=GILT[3], G=GILT[6], Y=GILT[9], X=WHITE, s=MAUL[1], S=MAUL[3],
                E=CHAR[1], e=CHAR[2], M=MAUL[0])
ICON_KEY.update({"o": JADE[0], "p": JADE[1], "q": JADE[2], "r": JADE[3], "t": JADE[4], "u": JADE[5]})
ICONS = {
    # three blows, and the fourth
    "QuickSet": ("......kkkk......", ".....k5554k.....", "....k554433k....", "...k55433322k...", "...k54333221k...", "...k43332211k...", "...k33322110k...", "....k322110k....",
                 ".....k1110k.....", "......kkkk......", "................", "..kk...kk...kk..", ".k42k.k42k.k42k.", ".k31k.k31k.k31k.", "..kk...kk...kk..", "................"),
    "CaughtInAmber": ("................", ".........kk.....", "...k....k52k....", "..k5k...k52k....", "..k42k.k5321k...", "..k42k.k4321k.k.", ".k5321kk4321kk5k", ".k4321kk43211k4k",
                      ".k43211k43211432", "k543211k43211432", "k443211443211332", "eEEk11EE11EEE1Ee", "EeeEEeeEEeeEEeeE", ".EeeEEeeeEEeEEE.", "..EE.EEEE.EE.E..", "................"),
    # the skull, on its way round and back
    "FullCircle": ("......kkkk......", "...kk553221k....", "..k5533kkk21k...", ".k553kk...k21k..", ".k53k.......k1k.", "k532k.BBBBB.kkk.", "k43k.BwWWwwB.k..", "k43kBwBBwBBwBk21",
                   "k32kBwBBwBBwBk1k", "k32k.BwwwwbB..k.", ".k32kBWbWbbB....", ".k321kBBBBB.kk..", "..k221kk..kk11k.", "...k1221kk111k..", "....kk111110k...", "......kkkkk....."),
    "ExtinctionEvent": ("kk..............", "k1kk............", ".k21kk..........", ".k3221kk........", "..k43221kk......", "..k5433221kk....", "...k55433221k...", "...k5554432210k.",
                        "....k55444422k..", "....k455442211k.", ".....k45442110k.", ".....k34422100k.", "......k3221000k.", ".......k21000k..", "e.e.e...kkkk..e.", "EeEeEeEeEEeEeEeE"),
    "Jadefied": ("....oooooooo....", "..oottttrrrqoo..", ".outttrrrrrrqqo.", ".outrrBBBBrrrqo.", "outrrBwWwwBrrqpo", "otrrBwBBwBBBrqpo", "otrBwwwwBBwBrqpo", "orrBWwWwwwwBrqpo",
                 "orrBwbwbwbbBqqpo", "orrrBBBBBBBrqqpo", "opqrrrturrrrqppo", ".opqrrrtrrrqqpo.", ".opqqqrrrqqqppo.", "..opppqqqpppoo..", "...oooooooooo...", "................"),
    "AmberReliquary": ("......YYYY......", "...YYggggggYY...", "..Yggkkkkkkgg...", ".Ygkk554443kkg..", ".Ygk5533333k2gY.", "Yg.k5BWWWWB2k.gY", "Yg.k4WXWWXW1k.gY", "Yg.k4WWBWWW1k.gY",
                       ".gY.k3WBWB1k.Yg.", "W.gY.k2211k.Yg.W", "WWW.gYkkkkYg.WWW", ".WWWWWGYYGWWWWW.", "..bWWWkGGkWWWb..", "...bbWWkkWWbb...", ".....bbkkbb.....", ".......kk......."),
    # somebody in a lump of it
    "Preserved": (".....kkkkkk.....", "...kk554443kk...", "..k5543333332k..", ".k554sssss3321k.", ".k543sSSSs3321k.", ".k43SSsSsSS321k.", "k543.SSSSS.3321k".replace(".", "3"), "k433sSSSSSs3321k",
                  "k43sSsSSSsSs321k", "k43sSsSSSsSs221k", "k333ssSSSss2211k", ".k33sSSsSSs221k.", ".k32sSs3sSs211k.", "..k2sss2sss11k..", "..kk22111110kk..", "....kkkkkkkk...."),
}
BUFFS = {
    # awake: a shard of it, burning
    "AmberWrath": (".......k........", "......k5k..k....", "..k...k5k.k4k...", ".k4k.k53k.k3k...", ".k3k.k532k.k....", "..k.k5432k...k..", "....k5432k..k4k.", ".k.k55332k..k3k.",
                   "k4kk54X321k..k..", "k3kk5XX321kk....", ".k.k5XX321k4k...", "...k4X3211k3k...", "...k433211kk....", "....k32110k.....", ".....k110k......", "......kkk......."),
    # the resin, still wet
    "AmberRest": (".......ee.......", "......e32e......", "......e32e......", ".....e3221e.....", ".....e3221e..ee.", "....e322211ee32e", "....e3222211e32e", "...e33222111121e",
                  "...e34322111101e", "...e34422111100e", "...e3432211100e.", "...e3322111000e.", "....e322110000e.", "....e11110000e..", ".....ee0000ee...", ".......eeee....."),
}


DULL = dict({k: c for k, c in zip("012345", (FOSSIL[0], FOSSIL[1], FOSSIL[2], (158, 93, 10), FOSSIL[3], FOSSIL[4]))}, e=CHAR[1])


def icon(rows, key=None):
    im = Image.new("RGBA", (16, 16), CLEAR)
    key = dict(ICON_KEY, **(key or {}))
    for j, row in enumerate(rows):
        for i, ch in enumerate(row[:16]):
            if ch in key:
                im.putpixel((i, j), tuple(key[ch]) + (255,))
    return im.resize((32, 32), Image.NEAREST)


def effects():
    eyes = ((AMBER[4], AMBER[1]), (FEL[7], EMERALD[4]), (WHITE, AMBER[5]))
    return {
        "AmberReliquary_Aura": grid([aura()]),
        "AmberSkull": grid([[skull(l, e) for l, e in zip(LOOKS, eyes)]]),
        "AmberSpike": grid([[spike(q, l) for q in SPIKES] for l in LOOKS]),
        "AmberMeteor": grid([[meteor(k, l) for k in range(c * METEOR_ROWS, (c + 1) * METEOR_ROWS)] for l in LOOKS for c in (0, 1)]),
        "AmberMeteor_Blast": grid([[blast(k, l) if k < BLAST_FRAMES else Image.new("RGBA", (BLAST, BLAST), CLEAR) for k in range(c * BLAST_ROWS, (c + 1) * BLAST_ROWS)] for l in LOOKS for c in (0, 1)]),
        "AmberShatter": grid([[shatter(k, l) for k in range(SHATTER_FRAMES)] for l in LOOKS[:2]] + [[light_burst(k) for k in range(SHATTER_FRAMES)]]),
        "AmberShard": grid([[shard(k, l) for k in range(SHARDS)] for l in LOOKS]),
    }


def shells():
    made = [[shell(f, l) for f in range(SHELL_FRAMES)] for l in LOOKS[:2]]
    return {"AmberShell": grid([[q[part] for q in m] for m in made for part in (0, 1)])}


def icons():
    return dict({"Node_" + n: icon(rows) for n, rows in ICONS.items()}, **{n: icon(rows, DULL if n == "AmberRest" else None) for n, rows in BUFFS.items()})


DATA = """// <auto-generated> by art/artifacts/amber_hammer/make_amber_forms_art.py: do not edit by hand.
namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>The sheets of what the Amber Hammer does (game px): cells in columns, 2 px after each; a column for each of <see cref="HammerForm"/> where there are three.</summary>
	internal static class AmberArtData
	{
		public const int AuraWide = %d, AuraHigh = %d, AuraFrames = %d, AuraPad = %d;
		public const int SlabX = %d, SlabY = %d;
		public const int SkullWide = %d, SkullHigh = %d;
		public const int SpikeWide = %d, SpikeHigh = %d, Spikes = %d;
		public const int MeteorWide = %d, MeteorHigh = %d, MeteorFrames = %d, MeteorRows = %d, MeteorX = %d, MeteorY = %d;
		public const int Blast = %d, BlastFrames = %d, BlastRows = %d;
		public const int Shatter = %d, ShatterFrames = %d;
		public const int Shard = %d, Shards = %d;
		public const int ShellWide = %d, ShellHigh = %d, ShellGrow = %d, ShellFrames = %d;
	}
}
"""


def data():
    x0, y0, _, _ = base.bbox(base.head_only())
    return DATA % (AURA[0] * 2, AURA[1] * 2, AURA_FRAMES, AURA_PAD * 2, x0 * 2, y0 * 2, SKULL[0] * 2, SKULL[1] * 2, SPIKE[0] * 2, SPIKE[1] * 2, len(SPIKES), METEOR[0] * 2, METEOR[1] * 2, METEOR_FRAMES, METEOR_ROWS,
                   int(ROCK[0] * 2), int(ROCK[1] * 2), BLAST * 2, BLAST_FRAMES, BLAST_ROWS, SHATTER * 2, SHATTER_FRAMES, SHARD * 2, SHARDS, SHELL[0] * 2, SHELL[1] * 2, SHELL_GROW, SHELL_FRAMES)


# ---- looked at -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def add(page, im, at, strength=1.0):
    """As the game adds light."""
    x0, y0 = at
    p, q = page.load(), im.convert("RGBA").load()
    for y in range(im.height):
        for x in range(im.width):
            c = q[x, y]
            if c[3] and 0 <= x0 + x < page.width and 0 <= y0 + y < page.height:
                d = p[x0 + x, y0 + y]
                p[x0 + x, y0 + y] = tuple(min(255, int(d[k] + c[k] * strength)) for k in range(3)) + (255,)


def preview(path, part):
    night, day = (44, 46, 66, 255), (150, 190, 232, 255)
    if part == "forms":
        made, ef = forms(), effects()
        page = Image.new("RGBA", (1700, 900), night)
        page.paste(day, (1150, 0, 1700, 900))
        plain = base.to_image(base.build()[0], 2)
        for k, im in enumerate((plain, made["JadefiedHammer"], made["AmberReliquary"])):
            if k == 2:
                a = ef["AmberReliquary_Aura"].crop((0, 0, AURA[0] * 2, AURA[1] * 2))
                add(page, a.resize((a.width * 3, a.height * 3), Image.NEAREST), (10 + k * 300 - AURA_PAD * 6 + 30, 60 - AURA_PAD * 6), 0.5)
            page.alpha_composite(im.resize((im.width * 3, im.height * 3), Image.NEAREST), (40 + k * 300, 60))
            page.alpha_composite(im, (1180 + k * 120, 60))
        for k, n in enumerate(("JadefiedHammerAmber", "AmberReliquaryAmber")):
            im = made[n]
            page.alpha_composite(im.resize((im.width * 3, im.height * 3), Image.NEAREST), (20 + k * 260, 560))
        for k in range(3):
            im = ef["AmberSkull"].crop((0, k * (SKULL[1] * 2 + 2), SKULL[0] * 2, k * (SKULL[1] * 2 + 2) + SKULL[1] * 2))
            page.alpha_composite(im.resize((im.width * 3, im.height * 3), Image.NEAREST), (20 + k * 180, 720))
            page.alpha_composite(im, (1180 + k * 70, 720))
        for k in range(5):
            a = ef["AmberReliquary_Aura"].crop((0, k * 2 * (AURA[1] * 2 + 2), AURA[0] * 2, k * 2 * (AURA[1] * 2 + 2) + AURA[1] * 2))
            add(page, a, (560 + k * 118, 560), 0.6)
            page.alpha_composite(made["AmberReliquaryAmber"], (560 + k * 118 + AURA_PAD * 2 + 6, 560 + AURA_PAD * 2))
            add(page, a.resize((a.width, a.height)), (1160 + k * 106, 560), 0.6)
            page.alpha_composite(made["AmberReliquaryAmber"], (1160 + k * 106 + AURA_PAD * 2 + 6, 560 + AURA_PAD * 2))
    elif part == "effects":
        ef = effects()
        page = Image.new("RGBA", (1900, 1500), night)
        page.paste(day, (0, 900, 1900, 1500))
        for f in range(3):
            for k in range(SHATTER_FRAMES):
                s = SHATTER * 2
                c = ef["AmberShatter"].crop((f * (s + 2), k * (s + 2), f * (s + 2) + s, k * (s + 2) + s))
                (add if f == 2 else lambda p, i, a: p.alpha_composite(i, a))(page, c, (k * 205, f * 205))
            for k in range(4):
                c = ef["AmberSpike"].crop((f * 42, k * 66, f * 42 + 40, k * 66 + 64))
                page.alpha_composite(c.resize((80, 128), Image.NEAREST), (10 + f * 190 + k * 45, 640))
            c = ef["AmberMeteor"].crop((f * 98, 0, f * 98 + 96, 144))
            page.alpha_composite(c, (600 + f * 110, 625))
            for k in range(SHARDS):
                c = ef["AmberShard"].crop((f * 22, k * 22, f * 22 + 20, k * 22 + 20))
                page.alpha_composite(c.resize((60, 60), Image.NEAREST), (960 + k * 62, 630 + f * 64))
        for f in range(3):
            for k in range(5):
                n = (0, 1, 3, 5, 7)[k]
                x, y = (f * 2 + n // BLAST_ROWS) * 250, n % BLAST_ROWS * 250
                c = ef["AmberMeteor_Blast"].crop((x, y, x + 248, y + 248)).crop((0, 0, 248, 132))
                (add if f == 2 else lambda p, i, a: p.alpha_composite(i, a))(page, c, (k * 250, 910 + f * 140))
        c = ef["AmberMeteor_Blast"].crop((0, 750, 248, 998))
        page.alpha_composite(c, (1300, 920))
        c = ef["AmberMeteor_Blast"].crop((500, 750, 748, 998))
        page.alpha_composite(c, (1560, 920))
    elif part == "meteor":
        page = Image.new("RGBA", (1500, 1400), night)
        page.paste(day, (900, 0, 1500, 440))
        for f, l in enumerate(LOOKS):
            for k in range(2):
                c = meteor(k * 5, l)
                page.alpha_composite(c.resize((c.width * (4 if k == 0 else 2), c.height * (4 if k == 0 else 2)), Image.NEAREST), (f * 500 + (0 if k == 0 else 310), 4))
        for k in range(BLAST_FRAMES):
            c = blast(k, LOOKS[0]).resize((248, 248), Image.NEAREST)
            page.alpha_composite(c, (k % 6 * 250, 440 + k // 6 * 250))
        for f in (1, 2):
            for k in range(3):
                page.alpha_composite(blast((2, 4, 7)[k], LOOKS[f]).resize((248, 248), Image.NEAREST), ((f - 1) * 750 + k * 250, 1150))
    elif part == "shell":
        sh = shells()["AmberShell"]
        page = Image.new("RGBA", (1700, 760), night)
        page.paste(day, (0, 380, 1700, 760))
        w, h = SHELL[0] * 2, SHELL[1] * 2
        for row in range(2):
            for f in range(SHELL_FRAMES):
                skin, body = (sh.crop(((row * 2 + p) * (w + 2), f * (h + 2), (row * 2 + p) * (w + 2) + w, f * (h + 2) + h)) for p in (0, 1))
                cell = Image.new("RGBA", (w, h), night if row == 0 else day)
                d = ImageDraw.Draw(cell)
                d.rectangle((24, 18, 43, 75), fill=(90, 60, 110, 255))
                d.rectangle((24, 18, 43, 34), fill=(224, 170, 140, 255))
                thin = body.copy()
                thin.putalpha(body.getchannel("A").point(lambda v: int(v * 0.5)))
                cell.alpha_composite(thin)
                cell.alpha_composite(skin)
                page.alpha_composite(cell.resize((w * 3, h * 3), Image.NEAREST), (f * 210, 10 + row * 380))
    else:
        page = Image.new("RGBA", (1500, 420), night)
        page.paste(day, (0, 210, 1500, 420))
        for k, (n, im) in enumerate(icons().items()):
            page.alpha_composite(im.resize((160, 160), Image.NEAREST), (10 + k * 164, 20))
            page.alpha_composite(im, (10 + k * 164, 300))
    page.convert("RGB").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--part", default="forms", choices=("forms", "effects", "meteor", "shell", "icons"))
    a = ap.parse_args()
    if a.preview:
        preview(a.preview, a.part)
    else:
        for made in (forms(), effects(), shells(), icons()):
            for name, im in made.items():
                im.save(os.path.join(base.OUT, name + ".png"))
                print("wrote", name, im.size)
        with open(os.path.join(base.OUT, "AmberArtData.cs"), "w", encoding="utf-8", newline="\n") as f:
            f.write(data())
