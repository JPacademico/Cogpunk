"""The Amber Hammer's two forms and what its research makes of it (D4), 0.92.0. Run from the repo root:

    python -P art/artifacts/amber_hammer/make_amber_forms_art.py [--preview FILE [--effects]]

User, 2026-12-29: "create the artifact node chain for the amber hammer, it should have a bifurcation that changes its form (like the cursed glaives, without ruining base design) and gain aditional holy damage at
some point." So the base is the user's own hammer, pixel for pixel (make_amber_hammer_art.py, imported here and not touched), and a form only adds to it:

    the PRIMEVAL MAW      the beast in the amber has woken: its jaws of bone, all fangs, round the blunt end that strikes, its spines along the slab's back, a claw at the other end, embers in its sockets
    the AMBER RELIQUARY   the beast was somebody's saint: the slab framed in gold, a halo with rays behind it, small wings where the horns were, light in its sockets, ribbons on the haft

The forms' canvas has PAD more art px on the left, on the right and over the top than the base's: the haft's bottom middle moves with it (the game adds it to AmberHammer.OriginX, OriginY).

Outputs, Content/Secrets/WellPreserved/: <Form>.png, <Form>_Headless.png, <Form>_Glow.png as the base's three; <Form>Amber.png and <Form>Amber_Glow.png, what is thrown (the maw's: open, then shut).
AmberSpike, AmberJaws, AmberPillar, AmberMeteor, AmberMeteor_Blast, AmberBlock: what its slams call up. Node_<Name>.png: the research nodes' icons. AmberArtData.cs: the sizes.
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

PAD = 8
W, H = base.W + 2 * PAD, base.H + PAD
AMBER, FOSSIL, MAUL = base.AMBER, base.FOSSIL, base.MAUL
GILT, IVORY, CARMINE = [tuple(c) for c in RAMP["gilt"]], [tuple(c) for c in RAMP["ivory"]], [tuple(c) for c in RAMP["carmine"]]

BONE = {"D": FOSSIL[0], "d": FOSSIL[1], "s": FOSSIL[2], "m": FOSSIL[3], "l": FOSSIL[4], "h": FOSSIL[5], "w": FOSSIL[6], "W": IVORY[5]}


def stamp(px, x0, y0, rows, key, over=True):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in key and (over or (x0 + i, y0 + j) not in px):
                px[(x0 + i, y0 + j)] = key[ch]


# ---- the Primeval Maw --------------------------------------------------------------------------------------------------------------------------------------------------------------------------
UPPER = (                                                                       # a snout over the slab's blunt end; its fangs hang before it
    "..........DDDDD.....",
    "......DDDDwwhhhDDDD.",
    "....DDwwwhhhhhhlllmD",
    "...DwwhhhhDDhllllmmD",
    "..DwwhhhhDDlllmmmssD",
    ".DwwhhhlllllmmssDDD.",
    ".DwhhhllllmmsDDD....",
    "DwhhhlllmmsDD.......",
    "DwhhllmmsD..........",
    "DwWhwWlhWD..........",
    ".DWD.WWDWD..........",
    ".DW..DWD.W..........",
    "..W...W.............",
)
LOWER = (
    "..W...W.............",
    ".DW..DWD.W..........",
    ".DWD.WWDWD..........",
    "DhWhwWlhWsD.........",
    "DwhhhlllmmsD........",
    ".DhhhlllllmssDDDDD..",
    "..DDhhlllllmmmmmmsD.",
    "....DDhllllmmmmsssdD",
    "......DDDDmmmsssddD.",
    "..........DDDDDDDD..",
)
SPINES = ((14, -6, ("....DD", "...DwD", "..DwhD", ".DwhlD", ".DhllD", "DwhlmD", "DhlmsD")), (21, -6, (".....DD", "...DDwD", "..DwwhD", ".DwhhlD", ".DhhlmD", "DwhllmD", "DhllmsD")),
          (28, -2, ("....DD", "..DDwD", ".DwhhD", "DwhlmD", "DhlmsD")), (33, 3, ("...DD", ".DDwD", "DwhlD", "DhlmD")))
CLAW = (".DDDDD...", "DwwhhhDD.", "DwhhlllmD", "DhlDDllmD", ".DD..DlmD", "......DmsD"[1:], ".....DmsD", "....DsdD.", "...DdDD..", "...DD....")
SOCKETS = ((21, 6), (22, 6), (23, 6), (21, 7), (22, 7), (23, 7), (26, 7), (27, 7))
CRACKS = ((10, 3), (11, 4), (12, 4), (9, 14), (10, 15), (11, 15), (32, 7), (33, 7), (34, 8), (31, 14), (32, 15), (33, 15), (24, 2), (25, 3))


def jaws(px, shut=0):
    stamp(px, -6, -5 + shut, UPPER, BONE)
    stamp(px, -6, 11 - shut - (1 if shut else 0), LOWER, BONE)


def beast(px, cells):
    for q in CRACKS:
        if q in cells:
            px[q] = CARMINE[1]
    for k, q in enumerate(SOCKETS):
        px[q] = AMBER[0] if k in (0, 5, 7) else AMBER[5]


def maw_head(shut=0):
    px = {}
    for x, y, rows in SPINES:
        stamp(px, x, y, rows, BONE)
    head = base.head_only()
    px.update(head)
    beast(px, set(head))
    stamp(px, 34, 9, CLAW, BONE)
    jaws(px, shut)
    return px


def bone_guard(px):
    """The horns' last third in bone: claws."""
    for (x, y), c in list(px.items()):
        if 17 <= y <= 23 and (x <= 12 or x >= 30) and c in MAUL:
            k = MAUL.index(c)
            px[(x, y)] = (FOSSIL[0], FOSSIL[1], FOSSIL[2], FOSSIL[4], FOSSIL[6])[k]


def maw():
    metal = base.metal_only()
    bone_guard(metal)
    px = maw_head()
    guard = {q for q in base.metal_only() if q[1] >= 17}
    for q, c in metal.items():
        if q in guard or q not in px or q[1] >= 12 and 18 <= q[0] <= 24:
            px[q] = c
    # the lower jaw lies over the horn on its side
    stamp(px, -6, 11, LOWER, BONE)
    return px, metal


# ---- the Amber Reliquary -----------------------------------------------------------------------------------------------------------------------------------------------------------------------
HALO_AT, HALO_R = (20.5, 9.5), 13.6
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


def halo(px):
    """Behind it all: a thin ring of gold with rays, open to what is behind it."""
    for y in range(-PAD, 12):
        for x in range(-PAD, base.W + PAD):
            dx, dy = x + 0.5 - HALO_AT[0], y + 0.5 - HALO_AT[1]
            r = math.hypot(dx, dy)
            if abs(r - HALO_R) <= 0.95:
                px[(x, y)] = GILT[9] if dx + dy < -9 else GILT[7] if dx + dy < 3 else GILT[5]
            elif abs(r - HALO_R) <= 1.75:
                px[(x, y)] = GILT[1]
    for k in range(9):                                                                                                   # the rays, long and short by turns
        a = math.radians(18 + 18 * k)
        for n in range(2 if k % 2 else 4):
            r = HALO_R + 1.9 + n
            x, y = math.floor(HALO_AT[0] + math.cos(a) * r), math.floor(HALO_AT[1] - math.sin(a) * r)
            if y >= -PAD:
                px[(x, y)] = GILT[9] if n < 2 else GILT[7]


def frame(px, cells):
    """A band of gold round the slab, two px of it, outlined; a pearl at each of its corners."""
    ring1 = {(x + i, y + j) for x, y in cells for i in (-1, 0, 1) for j in (-1, 0, 1)} - cells
    ring2 = {(x + i, y + j) for x, y in ring1 for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - ring1 - cells
    for x, y in ring2:
        px[(x, y)] = GILT[0]
    for x, y in ring1:
        up, left = (x, y + 1) in cells or (x, y + 2) in cells, (x + 1, y) in cells
        px[(x, y)] = GILT[8] if up and (x // 2) % 5 else GILT[9] if up else GILT[7] if left else GILT[3] if (x, y - 1) in cells else GILT[4]
    for x, y in cells:                                                                                                   # the slab's rim is the frame's inner edge now
        if any((x + i, y + j) not in cells for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            px[(x, y)] = GILT[5] if (x, y - 1) not in cells or (x - 1, y) not in cells else GILT[2]
    pearl = (".KK.", "KWwK", "KwsK", ".KK.")
    for x, y in ((6, 0), (30, 1), (2, 15), (37, 15)):
        stamp(px, x, y, pearl, {"K": GILT[1], "W": (255, 255, 255), "w": IVORY[5], "s": IVORY[3]})


def saint(px):
    for k, q in enumerate(SOCKETS):
        px[q] = AMBER[5] if k in (0, 5, 7) else (255, 255, 255)


def reliquary_head():
    px, cells = {}, base.amber_mask()
    halo(px)
    px.update({q: c for q, c in base.head_only().items()})
    frame(px, cells)
    head = base.head_only()
    for x in range(13, 31):                                                                                              # the fossil over the frame again
        for y in range(4, 15):
            if (x, y) in head:
                px[(x, y)] = head[(x, y)]
    saint(px)
    return px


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


def reliquary():
    metal = base.metal_only()
    wings(metal)
    ribbons(metal)
    px = reliquary_head()
    for q, c in metal.items():
        px[q] = c
    return px, metal


# ---- written ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
LIGHTS = {tuple(AMBER[3]), tuple(AMBER[4]), tuple(AMBER[5]), (255, 255, 255), tuple(GILT[8]), tuple(GILT[9])}


def lights(px, holy):
    """What of it shines by itself: the resin's glow, the sockets, the gem; the reliquary's halo, too."""
    return {q: c for q, c in px.items() if tuple(c) in LIGHTS and (holy or tuple(c) not in ((255, 255, 255), tuple(GILT[8]), tuple(GILT[9])))}


def sheet(px, size=(W, H), offset=(-PAD, -PAD)):
    return base.to_image(px, 2, size, offset)


def forms():
    out = {}
    for name, (whole, metal), heads, holy in (("PrimevalMaw", maw(), [maw_head(0), maw_head(3)], False), ("AmberReliquary", reliquary(), [reliquary_head()], True)):
        out[name] = sheet(whole)
        out[name + "_Headless"] = sheet(metal)
        out[name + "_Glow"] = sheet(lights(whole, holy))
        x0, y0, x1, y1 = -PAD, -PAD, base.W + PAD, 22                                                                     # what is thrown: the slab's middle in the middle of it
        w, h = x1 - x0, y1 - y0
        for suffix, take in (("Amber", lambda q: q), ("Amber_Glow", lambda q: lights(q, holy))):
            im = Image.new("RGBA", (w * 2, (h * 2 + 2) * len(heads) - 2 + 2), (0, 0, 0, 0))
            for k, q in enumerate(heads):
                im.paste(base.to_image(take(q), 2, (w, h), (x0, y0)), (0, k * (h * 2 + 2)))
            out[name + suffix] = im
    return out


# ---- what the slams call up --------------------------------------------------------------------------------------------------------------------------------------------------------------------
EMBER = [tuple(c) for c in RAMP["ember"]]
Z = 8


class Big:
    """Painted Z times its size, made small by the commonest colour, outlined in `edge`. (0, 0) is the middle of the bottom edge, y up."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * Z, h * Z), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def at(self, x, y):
        return (x + self.w / 2) * Z, (self.h - y) * Z

    def poly(self, pts, c):
        self.d.polygon([self.at(*p) for p in pts], fill=tuple(c) + (255,))

    def disc(self, x, y, r, c, ry=None):
        (x0, y0), ry = self.at(x, y), ry or r
        self.d.ellipse((x0 - r * Z, y0 - ry * Z, x0 + r * Z, y0 + ry * Z), fill=tuple(c) + (255,))

    def small(self, edge=None, least=0.42):
        src, px = self.im.load(), {}
        for y in range(self.h):
            for x in range(self.w):
                votes = {}
                for j in range(0, Z, 2):
                    for i in range(0, Z, 2):
                        c = src[x * Z + i, y * Z + j]
                        votes[c] = votes.get(c, 0) + 1
                solid = {c: n for c, n in votes.items() if c[3]}
                if sum(solid.values()) >= least * (Z // 2) ** 2:
                    px[(x, y)] = max(solid.items(), key=lambda q: q[1])[0]
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        for q, c in px.items():
            im.putpixel(q, c)
        if edge is not None:
            for y in range(self.h):
                for x in range(self.w):
                    if (x, y) not in px and any((x + i, y + j) in px for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        im.putpixel((x, y), tuple(edge) + (255,))
        return im


def column(cells):
    w, h = cells[0].size
    im = Image.new("RGBA", (w * 2, (h * 2 + 2) * len(cells)), (0, 0, 0, 0))
    for k, c in enumerate(cells):
        im.paste(c.resize((w * 2, h * 2), Image.NEAREST), (0, k * (h * 2 + 2)))
    return im


SPIKE = (20, 32)
SPIKES = (((0, 29, 7.6, -1.5), (-6.4, 15, 4.6, -3.4), (6.2, 18, 5.0, 3.2)), ((-1.5, 24, 6.8, 2.4), (5.6, 21, 5.6, 3.8), (-6.6, 12, 4.2, -3.0)), ((1.6, 30, 7.2, 3.4), (-5.2, 22, 5.8, -2.6)),
          ((0, 20, 6.6, -2.8), (6.0, 13, 4.6, 2.8), (-6.0, 17, 5.0, -4.0)))


def spike(shards):
    """Shards of amber out of the ground: a facet in the light, one in the shade, the ridge between them, an air bubble."""
    b = Big(*SPIKE)
    for x, tall, wide, lean in sorted(shards, key=lambda q: -q[1]):
        l, r, tip, ridge = (x - wide / 2, -1), (x + wide / 2, -1), (x + lean, tall), (x + wide * 0.08, -1)
        kl, kr, km = (l[0] + lean * 0.62 + 0.3, tall * 0.66), (r[0] + lean * 0.66 - 0.2, tall * 0.60), (ridge[0] + lean * 0.70, tall * 0.70)
        b.poly([l, kl, tip, kr, r], AMBER[2])
        b.poly([ridge, km, tip, kr, r], AMBER[1])
        b.poly([l, kl, (kl[0] + 1.1, kl[1] - 1.5), (l[0] + 1.3, -1)], AMBER[4])
        b.poly([kl, tip, km], AMBER[5])
        b.poly([km, tip, (tip[0] + 0.2, tip[1] - 3), kr], AMBER[3])
        b.disc(x + lean * 0.3 - wide * 0.12, tall * 0.34, 0.8, AMBER[5])
        b.poly([(l[0], -1), (r[0], -1), (r[0], 1.6), (l[0], 2.6)], AMBER[0])
    return b.small(edge=CARMINE[1])


JAWS, JAW_FRAMES = (112, 58), 12


def jaw(b, side, open_, up):
    """One side of the trap: a mandible hinged under the ground, `open_` degrees off upright, `up` px of it out."""
    a = math.radians(open_)
    px, py = side * 17.0, up - 50.0

    def at(u, v):                                                                                                        # u along the jaw from its hinge, v towards the other one
        x, y = -v * side, u
        return px + x * math.cos(a) + y * math.sin(a) * side, py + y * math.cos(a) - x * math.sin(a) * side
    for n, (u, wide, long) in enumerate(((43.0, 2.6, 9.0), (36.0, 3.0, 12.5), (28.4, 2.7, 9.5), (21.0, 2.7, 11.0), (13.6, 2.4, 7.5))):   # the fangs, curving in; every other one longer
        v = 1.2 - (43 - u) * 0.10
        b.poly([at(u + wide, v - 2), at(u - wide, v - 2), at(u - wide * 0.7, v + long * 0.45), at(u + 1.2, v + long), at(u + wide * 0.75, v + long * 0.4)], IVORY[4])
        b.poly([at(u - wide * 0.1, v - 2), at(u - wide, v - 2), at(u - wide * 0.7, v + long * 0.45), at(u + 1.2, v + long)], IVORY[2])
    b.poly([at(*q) for q in ((0, -13), (13, -16.5), (28, -15.5), (40, -9.5), (48.5, 1.5), (45.5, 4.0), (37, 1.0), (28, -1.6), (14, -2.0), (0, 0))], FOSSIL[3])
    b.poly([at(*q) for q in ((0, -13), (13, -16.5), (28, -15.5), (40, -9.5), (48.5, 1.5), (40, -5.6), (28, -11.4), (14, -12.6), (0, -9))], FOSSIL[6 if side < 0 else 2])
    b.poly([at(*q) for q in ((0, -9), (14, -12.6), (28, -11.4), (40, -5.6), (40, -3.6), (28, -8.4), (14, -9.4), (0, -6))], FOSSIL[4 if side < 0 else 3])
    b.poly([at(*q) for q in ((0, -4), (14, -5.6), (28, -5.0), (38, -1.6), (45.5, 4.0), (37, 1.0), (28, -1.6), (14, -2.0), (0, 0))], FOSSIL[1 if side < 0 else 5])
    for u, v in ((10, -9), (20, -10), (31, -8)):                                                                          # holes the nerves went through
        b.disc(*at(u, v), 1.1, FOSSIL[0])


def bite(frame):
    """Out of the ground wide open, shut with a clash, and down again."""
    open_, up = ((50, 12), (48, 26), (44, 40), (22, 46), (-8, 48), (-13, 47), (-10, 47), (-11, 46), (-11, 40), (-10, 30), (-9, 18), (-8, 8))[frame]
    b = Big(*JAWS)
    for side in (1, -1):
        jaw(b, side, open_, up)
    im = b.small(edge=FOSSIL[0])
    if frame in (4, 5):                                                                                                  # the clash
        for k in range(18):
            a = math.tau * k / 18 + frame
            for n in range(3 + (k * 7) % 5 + frame):
                r = 9 + n + (frame - 4) * 5
                x, y = int(JAWS[0] / 2 + math.cos(a) * r * 1.2), int(JAWS[1] - 34 - math.sin(a) * r)
                if 0 <= x < JAWS[0] and 0 <= y < JAWS[1]:
                    im.putpixel((x, y), (AMBER[5] if n < 2 else AMBER[3]) + (255,))
    return im


PILLAR, PILLAR_FRAMES = (22, 72), 9


def pillar(frame):
    """A pillar of light off the ground: a thread, a shaft, then it opens from its middle and is gone. Drawn as light (added)."""
    w, h = PILLAR
    im = Image.new("RGBA", PILLAR, (0, 0, 0, 0))
    wide = (0.6, 2.2, 5.2, 7.4, 7.0, 6.2, 5.0, 3.6, 2.2)[frame]
    tall = (30, 60, 72, 72, 72, 70, 66, 58, 46)[frame]
    hollow = (0, 0, 0, 0, 0.12, 0.42, 0.62, 0.78, 0.86)[frame]
    for y in range(h):
        up = h - 1 - y
        if up > tall:
            continue
        thin = min(1.0, (tall - up) / 26.0) ** 0.6
        flare = 1 + 0.9 * max(0.0, 1 - up / 7.0) ** 2
        half = max(0.6, wide * thin * flare)
        for x in range(w):
            d = abs(x + 0.5 - w / 2)
            if d > half or d < half * hollow * (1 if up > 5 else 0.6):
                continue
            k = d / half
            run = (up - frame * 11 + x * x * 7) % 41                                                                        # strands that run up it, long ones, with gaps between them
            if k > 0.45 and run < 9 and frame > 1:
                continue
            lit = (255, 255, 255) if k < 0.40 and frame < 6 else IVORY[5] if k < 0.60 else GILT[9] if k < 0.80 else GILT[7]
            im.putpixel((x, y), tuple(lit) + (255,))
    return im


METEOR, METEOR_FRAMES = (48, 72), 4


def meteor(frame):
    """A lump of burning amber coming down to the right; its tail back up to the left."""
    b = Big(*METEOR)
    cx, cy = 9.0, 13.0
    dx, dy = -0.50, 0.866                                                                                                # back up its way
    for layer, (c, wide, long) in enumerate(((CARMINE[1], 11.0, 58), (AMBER[0], 9.4, 50), (AMBER[2], 7.0, 40), (AMBER[4], 4.6, 29), (IVORY[5], 2.4, 18))):
        for k in range(-2, 3):
            sway = math.sin(frame * math.tau / METEOR_FRAMES + k * 1.7 + layer) * 2.2
            far = long * (1 - abs(k) * 0.17) + sway * 1.6
            ox, oy = -dy * k * wide * 0.36, dx * k * wide * 0.36
            b.poly([(cx + ox - dy * wide * 0.36, cy + oy + dx * wide * 0.36), (cx + dx * far + ox * 0.6 + sway * 0.4, cy + dy * far + oy * 0.6), (cx + ox + dy * wide * 0.36, cy + oy - dx * wide * 0.36)], c)
    lump = [(-8.5, 0.5), (-6.4, 6.0), (-0.5, 8.6), (5.6, 6.4), (8.4, 0.8), (6.2, -5.8), (0.4, -8.6), (-6.2, -6.0)]
    b.poly([(cx + x, cy + y) for x, y in lump], AMBER[1])
    b.poly([(cx + x * 0.80 - 0.6, cy + y * 0.80 + 0.8) for x, y in lump], AMBER[2])
    b.poly([(cx + x * 0.52 - 1.4, cy + y * 0.52 + 1.8) for x, y in lump], AMBER[4])
    b.poly([(cx - 4.4, cy + 4.6), (cx - 0.6, cy + 6.2), (cx + 1.4, cy + 4.4), (cx - 2.6, cy + 2.6)], AMBER[5])
    b.poly([(cx + 7.8, cy + 0.6), (cx + 6.0, cy - 5.4), (cx + 0.4, cy - 8.2), (cx + 1.6, cy - 5.6), (cx + 4.6, cy - 3.4)], AMBER[0])
    b.disc(cx + 2.4, cy - 1.0, 1.3, FOSSIL[1])                                                                             # something is in this one, too
    b.poly([(cx + 0.6, cy - 2.6), (cx + 4.4, cy - 2.8), (cx + 3.2, cy - 3.8), (cx + 1.0, cy - 3.6)], FOSSIL[1])
    return b.small(edge=CARMINE[0])


BLAST, BLAST_FRAMES = (124, 76), 9


def blast(frame):
    """Where it comes down: a flash, a dome of fire that rolls open from its middle, shards of amber flying off it, smoke."""
    rng = random.Random(9)
    b = Big(*BLAST)
    t = frame / (BLAST_FRAMES - 1)
    r = (12, 26, 36, 42, 46, 48, 50, 51, 52)[frame]
    layers = (((255, 255, 255), AMBER[5], AMBER[4]), (AMBER[2], AMBER[4], (255, 255, 255)), (AMBER[0], AMBER[2], AMBER[5]), (CARMINE[1], AMBER[1], AMBER[4]), (CARMINE[0], AMBER[0], AMBER[2]),
              (tuple(RAMP["charcoal"][2]), CARMINE[1], AMBER[1]), (tuple(RAMP["charcoal"][2]), CARMINE[0], CARMINE[1]), (tuple(RAMP["charcoal"][1]), tuple(RAMP["charcoal"][2]), CARMINE[0]),
              (tuple(RAMP["charcoal"][1]), tuple(RAMP["charcoal"][1]), tuple(RAMP["charcoal"][2])))[frame]
    puffs = [(math.pi * (k + 0.5) / 13, rng.uniform(0.84, 1.08), rng.uniform(0.17, 0.30)) for k in range(13)]
    shrink = 1.0 if frame < 4 else (0.92, 0.74, 0.54, 0.36, 0.2)[frame - 4]
    if frame < 4:
        b.disc(0, 0, r * 0.94, layers[0], r * 0.86)
    for n, (c, less) in enumerate(zip(layers, (1.0, 0.72, 0.40))):
        for a, far, size in puffs:
            b.disc(math.cos(a) * r * far * 0.86, math.sin(a) * r * far * 0.80 + 1.5 * n, r * size * less * shrink * 1.15, c)
        if frame < 3 and n:
            b.disc(0, 0, r * (0.94 - 0.26 * n), c, r * (0.86 - 0.24 * n))
    if frame == 3:
        b.disc(0, 0, r * 0.52, AMBER[1], r * 0.46)
    im = b.small(edge=None)
    px = im.load()
    if frame >= 3:                                                                                                       # it opens from its middle
        hole = r * (0.36, 0.58, 0.70, 0.80, 0.88, 0.94)[frame - 3]
        for y in range(BLAST[1]):
            for x in range(BLAST[0]):
                if math.hypot((x + 0.5 - BLAST[0] / 2), (BLAST[1] - y - 0.5) * 1.12) < hole * (0.92 + 0.10 * math.sin(math.atan2(BLAST[1] - y, x - BLAST[0] / 2) * 9 + frame)):
                    px[x, y] = (0, 0, 0, 0)
    for k in range(26):                                                                                                  # the shards
        a, v = math.radians(rng.uniform(12, 168)), rng.uniform(30, 66)
        q = min(1.0, t * 1.25 + 0.06)
        x, y = BLAST[0] / 2 + math.cos(a) * v * q, BLAST[1] - math.sin(a) * v * q * 1.12 + 26 * q * q
        size = 3 if k % 3 == 0 else 2
        if frame < 8:
            for j in range(size):
                for i in range(size):
                    u, w = int(x) + i, int(y) + j
                    if 0 <= u < BLAST[0] and 0 <= w < BLAST[1]:
                        px[u, w] = (AMBER[5] if i + j == 0 else AMBER[3] if i + j < size else AMBER[0]) + (255,)
    return im


BLOCK, CORNER = 26, 9


def block():
    """What somebody caught in amber is seen through: a lump of resin, in nine parts in the game (its corners CORNER px, the rest drawn out): its skin, then what is inside it (the game draws that thin)."""
    skin, body = Image.new("RGBA", (BLOCK, BLOCK), (0, 0, 0, 0)), Image.new("RGBA", (BLOCK, BLOCK), (0, 0, 0, 0))
    for y in range(BLOCK):
        for x in range(BLOCK):
            cut = min(x, BLOCK - 1 - x) + min(y, BLOCK - 1 - y)
            if cut < 4:
                continue
            d = min(x, y, BLOCK - 1 - x, BLOCK - 1 - y, cut - 4)
            lit = x + y < BLOCK - 1
            if d == 0:
                skin.putpixel((x, y), CARMINE[1] + (255,))
            elif d == 1:
                skin.putpixel((x, y), (AMBER[4] if lit else AMBER[0]) + (255,))
            elif d == 2 and (x + y) % 2 == 0:
                skin.putpixel((x, y), (AMBER[3] if lit else AMBER[1]) + (255,))
            if d >= 1:
                body.putpixel((x, y), (AMBER[3] if d > 3 else AMBER[2]) + (255,))
    for x, y in ((5, 6), (6, 5), (7, 4), (5, 7), (7, 5)):
        skin.putpixel((x, y), (255, 255, 255, 255))
    return [skin, body]


# ---- the nodes' icons, 16 x 16 ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
ICON_KEY = dict({k: AMBER[int(k)] for k in "012345"}, K=CARMINE[0], k=CARMINE[1], B=FOSSIL[0], b=FOSSIL[2], w=FOSSIL[4], W=IVORY[5], g=GILT[3], G=GILT[6], Y=GILT[9], X=(255, 255, 255), s=MAUL[1], S=MAUL[3],
                E=tuple(RAMP["charcoal"][1]), e=tuple(RAMP["charcoal"][2]), M=MAUL[0])
ICONS = {
    "QuickSet": ("......kk........", ".....k32k.......", ".....k32k.......", "....k3221k......", "....k3221k..kk..", "...k322211kk42k.", "...k3222211k42k.", "..k432222111321k",
                 "..k4532221111k1k", "..k4552221110kk.", "..k4532221110k..", "..k4322211100k..", "...k42211100k...", "...k1111000k....", "....kk000kk.....", "......kkk......."),
    "CaughtInAmber": ("...kkkkkkkkkk...", "..k4444433331k..", ".k453333333321k.", "k45323332233321k", "k432sSSSs333221k", "k43sS5s5Ss32221k", "k43sSSSSSs32210k", "k433sMSMs332210k",
                      "k4323sSs2sS2210k", "k432sSSSSSs2210k", "k33s2sSSs2s2100k", "k3322sSsSs22100k", ".k222sM.Ms1100k.".replace(".M", "2M"), "..k22111110000k.", "...kkkkkkkkkkk..", "................"),
    "FullCircle": ("......kkkk......", "...kk553221k....", "..k5533kkk21k...", ".k553kk...k21k..", ".k53k......k21k.", "k532k.......k1k.", "k43k..kkk...kkk.", "k43k.k532k.k221k",
                   "k43k.k3221k.k1k.", "k32k..k11k...k..", ".k32k..kk.......", ".k321k......kk..", "..k221kk..kk11k.", "...k1221kk111k..", "....kk111110k...", "......kkkkk....."),
    "HolyRelic": (".......Y........", "....Y..Y..Y.....", ".....YGGGY......", "...YGG...GGY....", "....G.kkk.G.....", ".YYG.k555k.GYY..", "...Gk55X55kG....", "....k5XXX5k.....",
                  "...k455X554k....", "...k345X543k....", "...k334X433k....", "....k33X33k.....", "....gk323kg.....", "...gGGkkkGGg....", "...gGYGGGGGg....", "....ggggggg....."),
    "PrimevalMaw": ("...BBBBBB.......", ".BBwwwwwbBB.....", "BwwwBBwwwbbB.BB.", "BwwwwwwwbbbBBwbB", "BWwWwWwbbBBB2bB.", "BWBWBWbB43322kB.", ".W.W.WB4553321k.", "......k4555321k.",
                    "......k4553321k.", ".W.W.WB4333221k.", "BWBWBWbB332211k.", "BWwWwWwbbBBB11k.", "BwwwwwwbbbbbB0k.", ".BwwwwbbbbbbBkk.", "..BBBbbbBBBB....", ".....BBB........"),
    "AmberReliquary": (".....YYYYYY.....", "...YYggggggYY...", "..YggYYYYYYggY..", ".YgYggggggggYgY.", "YgYgkkkkkkkkgYgY", "YgYgk453333kgYgY", "gYgk45WWW332kgYg", "GgGk4WXWXW32kGgG",
                       "GgGk3WWWWb21kGgG", "gGgk32WbWb11kgGg", ".gGgk221111kgGg.", "WWgGgkkkkkkgGgWW", "WWWWggGGGGggWWWW", ".WWWWWggggWWWWW.", "..WWWW....WWWW..", "...WW......WW..."),
    "FaultLine": ("................", ".........kk.....", "...k....k52k....", "..k5k...k52k....", "..k42k.k5321k...", "..k42k.k4321k.k.", ".k5321kk4321kk5k", ".k4321kk43211k4k",
                  ".k43211k43211432", "k543211k43211432", "k443211443211332", "eEEk11EE11EEE1Ee", "EeeEEeeEEeeEEeeE", ".EeeEEeeeEEeEEE.", "..EE.EEEE.EE.E..", "................"),
    "ExtinctionEvent": ("kk..............", "k1kk............", ".k21kk..........", ".k3221kk........", "..k43221kk......", "..k5433221kk....", "...k55433221k...", "...k5554432210k.",
                        "....k55444422k..", "....k455442211k.", ".....k45442110k.", ".....k34422100k.", "......k3221000k.", ".......k21000k..", "e.e.e...kkkk..e.", "EeEeEeEeEEeEeEeE"),
}


def icon(rows):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for j, row in enumerate(rows):
        for i, ch in enumerate(row[:16]):
            if ch in ICON_KEY:
                im.putpixel((i, j), tuple(ICON_KEY[ch]) + (255,))
    return im.resize((32, 32), Image.NEAREST)


def effects():
    return {"AmberSpike": column([spike(q) for q in SPIKES]), "AmberJaws": column([bite(k) for k in range(JAW_FRAMES)]), "AmberPillar": column([pillar(k) for k in range(PILLAR_FRAMES)]),
            "AmberMeteor": column([meteor(k) for k in range(METEOR_FRAMES)]), "AmberMeteor_Blast": column([blast(k) for k in range(BLAST_FRAMES)]), "AmberBlock": column(block())}


def icons():
    return {"Node_" + n: icon(rows) for n, rows in ICONS.items()}


DATA = """// <auto-generated> by art/artifacts/amber_hammer/make_amber_forms_art.py: do not edit by hand.
namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>The Amber Hammer's forms and what its slams call up: the sheets' sizes (game px; each a column of cells, 2 px between them).</summary>
	internal static class AmberArtData
	{
		public const int Pad = %d;
		public const int ThrownWide = %d, ThrownHigh = %d;
		public const int SpikeWide = %d, SpikeHigh = %d, Spikes = %d;
		public const int JawsWide = %d, JawsHigh = %d, JawFrames = %d;
		public const int PillarWide = %d, PillarHigh = %d, PillarFrames = %d;
		public const int MeteorWide = %d, MeteorHigh = %d, MeteorFrames = %d, MeteorX = %d, MeteorY = %d;
		public const int BlastWide = %d, BlastHigh = %d, BlastFrames = %d;
		public const int Block = %d, BlockCorner = %d;
	}
}
"""


def data():
    return DATA % (PAD * 2, (base.W + 2 * PAD) * 2, (22 + PAD) * 2, SPIKE[0] * 2, SPIKE[1] * 2, len(SPIKES), JAWS[0] * 2, JAWS[1] * 2, JAW_FRAMES, PILLAR[0] * 2, PILLAR[1] * 2, PILLAR_FRAMES,
                   METEOR[0] * 2, METEOR[1] * 2, METEOR_FRAMES, int(METEOR[0] + 18), int(METEOR[1] * 2 - 26), BLAST[0] * 2, BLAST[1] * 2, BLAST_FRAMES, BLOCK * 2, CORNER * 2)


def preview(path):
    made = forms()
    plain = base.to_image(base.build()[0], 2)
    page = Image.new("RGBA", (1680, 1000), (44, 46, 66, 255))
    page.paste((150, 190, 232, 255), (1180, 0, 1680, 1000))
    x = 0
    for im in (plain, made["PrimevalMaw"], made["AmberReliquary"]):
        page.alpha_composite(im.resize((im.width * 3, im.height * 3), Image.NEAREST), (x + 10, 500 - im.height * 3 + 10 if False else 10))
        x += im.width * 3 + 10
    for k, n in enumerate(("PrimevalMawAmber", "AmberReliquaryAmber")):
        im = made[n]
        page.alpha_composite(im.resize((im.width * 3, im.height * 3), Image.NEAREST), (10 + k * 420, 560))
    page.alpha_composite(made["PrimevalMaw"].resize((made["PrimevalMaw"].width * 2, made["PrimevalMaw"].height * 2), Image.NEAREST), (1190, 10))
    page.alpha_composite(made["AmberReliquary"].resize((made["AmberReliquary"].width * 2, made["AmberReliquary"].height * 2), Image.NEAREST), (1430, 10))
    for k, n in enumerate(("PrimevalMaw_Glow", "AmberReliquary_Glow", "PrimevalMaw_Headless", "AmberReliquary_Headless")):
        page.alpha_composite(made[n], (1190 + k * 120, 400))
    page.convert("RGB").save(path)


def preview_effects(path):
    made, x, y = effects(), 10, 10
    page = Image.new("RGBA", (1900, 1300), (44, 46, 66, 255))
    page.paste((150, 190, 232, 255), (1300, 0, 1900, 1300))
    im = made["AmberSpike"]
    for k in range(4):
        page.alpha_composite(im.crop((0, k * 66, 40, k * 66 + 64)).resize((120, 192), Image.NEAREST), (10 + k * 125, 10))
        page.alpha_composite(im.crop((0, k * 66, 40, k * 66 + 64)), (1310 + k * 50, 10))
    im = made["AmberMeteor"]
    for k in range(2):
        page.alpha_composite(im.crop((0, k * 146, 96, k * 146 + 144)).resize((192, 288), Image.NEAREST), (540 + k * 200, 10))
    page.alpha_composite(im.crop((0, 0, 96, 144)), (1550, 10))
    im = made["AmberPillar"]
    for k in range(9):
        page.alpha_composite(im.crop((0, k * 146, 44, k * 146 + 144)).resize((66, 216), Image.NEAREST), (960 + k % 5 * 66, 10 + k // 5 * 220))
    im = made["AmberJaws"]
    for k in range(12):
        page.alpha_composite(im.crop((0, k * 118, 224, k * 118 + 116)), (10 + k % 4 * 230, 310 + k // 4 * 122))
    page.alpha_composite(im.crop((0, 4 * 118, 224, 4 * 118 + 116)), (1320, 320))
    im = made["AmberMeteor_Blast"]
    for k in range(9):
        page.alpha_composite(im.crop((0, k * 154, 248, k * 154 + 152)), (10 + k % 5 * 256, 700 + k // 5 * 160))
    page.alpha_composite(im.crop((0, 2 * 154, 248, 2 * 154 + 152)), (1320, 700))
    page.alpha_composite(made["AmberBlock"].resize((104, 212), Image.NEAREST), (1320, 460))
    for k, q in enumerate(icons().values()):
        page.alpha_composite(q.resize((128, 128), Image.NEAREST), (10 + k * 136, 1060))
        page.alpha_composite(q, (1320 + k * 40, 1060))
    page.convert("RGB").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--effects", action="store_true", help="preview the effects and the icons instead of the forms")
    a = ap.parse_args()
    if a.preview:
        (preview_effects if a.effects else preview)(a.preview)
    else:
        for made in (forms(), effects(), icons()):
            for name, im in made.items():
                im.save(os.path.join(base.OUT, name + ".png"))
                print("wrote", name, im.size)
        with open(os.path.join(base.OUT, "AmberArtData.cs"), "w", encoding="utf-8", newline="\r\n") as f:
            f.write(data())
