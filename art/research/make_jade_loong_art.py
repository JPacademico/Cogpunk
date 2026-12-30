"""Source for the Jade Loong (D4), the Jade Coin's fourth form on the Loong path. Drawn anew in 0.92.0 (user: "improve jade loong design so it looks more like a jade chinese dragon (like terraria wyverns but smaler)").
Run from the repo root:

    python -P art/research/make_jade_loong_art.py [--preview FILE]

A Chinese dragon in profile: a stag's antlers, a carp's scales, an eagle's claws, a lion's mane, barbels off its nose, pale plates under its belly, a flame at the end of its tail. The old one was eight rounded, outlined
pieces in a row and read as sausages. This one is built as vanilla's wyvern is: only the two sides of a piece are outlined, never its ends, and the scales, the plates and the fins repeat every piece's length, so the
pieces lie on each other as one body.

Every piece is painted once at eight times its size, lying to the right, then turned to HEADINGS ways and pixelated by the commonest colour under each pixel (nothing is turned at runtime); heading left it is mirrored
across its own length, so its back stays up. Writes Content/Research/Summons/:
    JadeLoong.png        the trunk: a column a heading (k x 360/HEADINGS degrees clockwise from right), a row a piece from the neck back (JadeLoongRigData.Rows says which), a row a stroke for the two that have legs
    JadeLoong_Head.png   the head: HEAD_COLUMNS headings a row; mouth shut, then open
    JadeLoong_Glow.png   the head's eye alone, laid out as the head
    JadeLoongRigData.cs  the sizes
"""
import argparse
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Research/Summons/"
JADE, FIN, GOLD, BELLY, RED, BONE, STEAM = RAMP["ghost"], RAMP["emerald"], RAMP["gilt"], RAMP["belly"], RAMP["carmine"], RAMP["ivory"], RAMP["steam"]
HEADINGS, SPACING = 32, 8                                                   # art px between two pieces in the game (JadeSpirit.LoongSpacing / 2)
PIECES = 15                                                                 # the head and the flame at the end included
CELL, HEAD_CELL, HEAD_COLUMNS = 30, 46, 16
LEGS, STROKES = (3, 9), 4                                                   # the pieces with legs; how many ways they paddle
Z = 8                                                                       # master px an art px
# half the body's width at each piece: a slim neck, broadest behind the fore legs, thinning into the tail
WIDTH = (3.6, 3.9, 4.3, 4.6, 4.7, 4.7, 4.6, 4.4, 4.2, 3.9, 3.4, 2.9, 2.3, 1.7, 1.2, 0.9)
TRANSPARENT = (0, 0, 0, 0)


class Master:
    """A picture Z times its size, its middle at (0, 0), +x forward, +y towards the belly."""

    def __init__(self, cell):
        self.c = cell * Z // 2
        self.im = Image.new("RGBA", (cell * Z, cell * Z), TRANSPARENT)
        self.d = ImageDraw.Draw(self.im)

    def at(self, p):
        return self.c + p[0] * Z, self.c + p[1] * Z

    def poly(self, pts, c):
        self.d.polygon([self.at(p) for p in pts], fill=tuple(c) + (255,))

    def ell(self, x, y, rx, ry, c):
        (x0, y0), (x1, y1) = self.at((x - rx, y - ry)), self.at((x + rx, y + ry))
        self.d.ellipse((x0, y0, x1, y1), fill=tuple(c) + (255,))

    def tube(self, pts, radii, c):
        """A round line through the points, its radius running from one to the next."""
        for (p, q), (r, s) in zip(zip(pts, pts[1:]), zip(radii, radii[1:])):
            n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) * 4))
            for k in range(n + 1):
                t = k / n
                w = r + (s - r) * t
                self.ell(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, w, w, c)

    def lit(self, pts, radii, ramp, tones=(1, 2, 3, 4)):
        """A limb: its shade, its body, its light, each narrower and further to the back's side."""
        for k, tone in enumerate(tones):
            f = (1.0, 0.74, 0.48, 0.2)[k]
            self.tube([(x, y - r * (1 - f) * 0.55) for (x, y), r in zip(pts, radii)], [r * f for r in radii], ramp[tone])


def bend(pts, about, degrees):
    a = math.radians(degrees)
    return [(about[0] + (x - about[0]) * math.cos(a) - (y - about[1]) * math.sin(a), about[1] + (x - about[0]) * math.sin(a) + (y - about[1]) * math.cos(a)) for x, y in pts]


def trunk(m, front, back, x0=-8.0, x1=8.0, fins=True, fade=0):
    """The body between two widths: fins along its back, scales down its side, pale plates below. Everything repeats every SPACING, so a piece carries on where the one before it lies on it."""
    half = lambda x: front + (back - front) * (x1 - x) / (x1 - x0)                                                      # noqa: E731
    if fins:
        for k in range(-3, 3):                                                                                         # flames leaning back, a large and a small one
            for x, tall, long in ((k * 8 + 3.4, 3.7, 4.6), (k * 8 - 0.6, 2.4, 3.6)):
                if x0 - 1 <= x <= x1:
                    w = half(x)
                    s = w / 4.6
                    m.poly([(x, -w + 0.9), (x - long * 0.55 * s, -w - tall * 0.55 * s), (x - long * 1.12 * s, -w - tall * s), (x - long * 0.86 * s, -w - tall * 0.2 * s), (x - long * s, -w + 0.9)], FIN[3])
                    m.poly([(x - 0.4, -w + 0.9), (x - long * 0.55 * s, -w - tall * 0.30 * s), (x - long * 0.95 * s, -w - tall * 0.72 * s), (x - long * 0.80 * s, -w + 0.9)], FIN[4])
    step = 0.5
    x = x0
    while x < x1:                                                                                                       # strips across it: tone by how far round the body it is
        w = half(x + step / 2)
        for lo, hi, c in ((-1.0, -0.82, JADE[3]), (-0.82, -0.26, JADE[4]), (-0.26, 0.20, JADE[3]), (0.20, 0.44, JADE[2]), (0.44, 0.54, JADE[1]), (0.54, 0.86, BELLY[5]), (0.86, 1.0, BELLY[3])):
            m.poly([(x, w * lo), (x + step + 0.1, w * lo), (x + step + 0.1, w * hi), (x, w * hi)], c)
        x += step
    for k in range(-5, 5):                                                                                              # scales: one row of them down the flank, and between each two a glint higher up
        x = k * 4
        if x0 <= x - 1.2 and x + 0.6 <= x1:
            w = half(x)
            m.poly([(x + 0.5, w * -0.24), (x - 0.6, w * 0.0), (x + 0.5, w * 0.26), (x - 0.5, w * 0.26), (x - 1.6, w * 0.0), (x - 0.5, w * -0.24)], JADE[2])
        if x0 <= x + 1.4 and x + 2.7 <= x1:
            w = half(x + 2)
            m.poly([(x + 1.4, w * -0.70), (x + 2.6, w * -0.70), (x + 2.6, w * -0.44), (x + 1.4, w * -0.44)], JADE[5])
    for k in range(-3, 4):                                                                                              # the plates' seams
        x = k * 4 + 1.0
        if x0 <= x and x + 0.9 <= x1:
            w = half(x)
            m.poly([(x, w * 0.54), (x + 0.9, w * 0.54), (x + 0.5, w), (x - 0.4, w)], BELLY[3])


def leg(m, w, stroke, far):
    """A bird's leg off the belly: thigh, shin and a foot of gold claws, paddling; a flame at the elbow. The far one half a stroke behind and in the shade."""
    swing = (0, 26, 0, -24)[(stroke + 2 * far) % 4]
    curl = (10, 34, 40, 8)[(stroke + 2 * far) % 4]
    ramp, tones = (JADE, (1, 1, 2, 2)) if far else (JADE, (1, 2, 3, 4))
    hip = (2.4 if far else 0.0, w * 0.35)
    knee = bend([(hip[0] - 3.2, hip[1] + 4.4)], hip, swing)[0]
    ankle = bend([(knee[0] + 2.8, knee[1] + 3.4)], knee, swing * 0.4 + curl)[0]
    m.poly([(knee[0] + 0.8, knee[1] - 1.0), (knee[0] - 4.2, knee[1] - 2.4), (knee[0] - 1.8, knee[1] - 0.2), (knee[0] - 3.6, knee[1] + 1.5), (knee[0] + 0.6, knee[1] + 1.1)], FIN[1 if far else 3])
    m.lit([hip, knee], [2.5, 1.5], ramp, tones)
    m.lit([knee, ankle], [1.45, 1.0], ramp, tones)
    for a in (-58, 0, 58):                                                                                              # an eagle's three claws, spread, their hooks turned in
        root = bend([(ankle[0] + 0.9, ankle[1])], ankle, a + swing * 0.4 + curl * 0.4)[0]
        tip = bend([(ankle[0] + 3.9, ankle[1] + 0.2)], ankle, a + swing * 0.4 + curl * 0.4)[0]
        hook = bend([(tip[0] + 0.9, tip[1] + 1.1)], tip, swing * 0.4 + curl * 0.4 + a * 0.6)[0]
        m.tube([root, tip, hook], [0.62, 0.52, 0.36], GOLD[3 if far else 7])
    m.ell(ankle[0], ankle[1], 1.25, 1.15, JADE[2 if far else 3])


def head(m, wide):
    """The head in profile. The mouth opens about its hinge."""
    neck = WIDTH[0]
    trunk(m, neck + 0.6, neck, -8.0, 3.0)
    # the far antler
    for pts, r in (([(4.0, -4.4), (-0.6, -9.0), (-6.4, -10.4)], (1.2, 1.0, 0.6)), ([(0.2, -8.4), (0.6, -12.0)], (0.8, 0.5))):
        m.tube(pts, r, GOLD[3])
    # the mane: locks of flame streaming back, the dark ones under the bright
    for tip, root, c in (((-13.4, -6.4), (1.0, -5.0, 0.6), FIN[2]), ((-12.6, 5.8), (1.0, 1.4, 4.6), FIN[2]), ((-15.0, -2.2), (0.4, -4.4, 1.0), FIN[3]), ((-13.8, 2.6), (0.6, -1.4, 3.6), FIN[3]),
                         ((-10.2, -0.4), (1.4, -3.6, 1.8), FIN[4]), ((-8.6, 5.0), (1.4, 1.0, 4.4), FIN[4]), ((-7.4, -5.6), (2.0, -5.2, -2.0), FIN[4]), ((-6.0, 1.6), (2.0, -1.6, 2.6), FIN[5])):
        x, a, b = root
        mid = (tip[0] * 0.45 + x * 0.55, (a + b) / 2 * 0.6 + tip[1] * 0.4)
        m.poly([(x, a), (mid[0], mid[1] - 1.5), tip, (mid[0] + 0.8, mid[1] + 1.4), (x, b)], c)
    # the lower jaw, with its beard
    hinge = (4.4, 1.6)
    drop = 25 if wide else 0
    jaw = lambda pts: bend(pts, hinge, drop)                                                                            # noqa: E731
    m.poly(jaw([(5.0, 3.4), (4.4, 9.4), (7.0, 6.2), (8.2, 9.6), (9.8, 5.4), (12.0, 7.6), (12.2, 3.6)]), FIN[3])
    m.poly(jaw([(6.4, 3.4), (6.6, 7.2), (8.6, 5.0), (9.6, 7.2), (10.8, 3.8)]), FIN[4])
    if wide:
        m.poly([(4.0, 0.0), (17.6, 0.6)] + jaw([(16.4, 2.6), (5.0, 3.2)]), RED[0])                                     # the throat, and a tongue that curls
        m.tube(jaw([(6.0, 1.6), (11.0, 0.6), (14.6, -1.2)]), (1.1, 0.9, 0.5), RED[2])
    m.poly(jaw([(2.6, 0.6), (9.0, 1.7), (16.0, 1.2), (17.2, 2.1), (15.8, 3.6), (9.0, 4.4), (3.4, 4.6)]), JADE[2])
    m.poly(jaw([(3.6, 1.6), (9.0, 2.0), (15.6, 1.5), (15.4, 2.5), (9.0, 3.1), (3.8, 3.4)]), JADE[3])
    m.poly(jaw([(5.0, 3.5), (10.0, 3.3), (15.2, 2.8), (14.6, 3.6), (9.0, 4.3), (5.0, 4.4)]), BELLY[3])
    if wide:
        for x in (8.2, 11.0, 13.8, 16.0):
            m.poly(jaw([(x - 0.8, 1.8), (x + 0.8, 1.8), (x + 0.2, -0.9)]), BONE[5])
    # skull and muzzle: a long upper jaw that rises to a round nose
    m.ell(4.2, -1.6, 5.4, 4.7, JADE[2])
    m.poly([(2.6, -5.6), (8.6, -5.0), (12.4, -3.6), (16.0, -4.4), (19.0, -4.0), (20.4, -2.0), (19.6, 0.2), (17.4, 1.2), (12.0, 1.0), (6.0, 1.9), (2.0, 2.4)], JADE[2])
    m.poly([(2.4, -5.0), (8.4, -4.4), (12.4, -2.9), (16.2, -3.7), (18.8, -3.3), (19.6, -1.8), (18.4, -0.7), (12.0, -0.6), (6.0, 0.1), (2.6, 0.6)], JADE[3])
    m.poly([(3.2, -4.9), (8.2, -4.2), (12.2, -2.6), (11.2, -2.0), (7.0, -3.2), (3.4, -3.8)], JADE[4])                     # light along the ridge and on the nose
    m.ell(17.4, -2.9, 1.7, 1.1, JADE[4])
    m.ell(17.0, -3.3, 0.8, 0.5, JADE[5])
    m.ell(18.7, -1.8, 0.75, 0.6, JADE[0])                                                                              # a nostril
    m.poly([(6.0, 1.1), (12.0, 0.3), (17.6, 0.6), (17.2, 1.3), (12.0, 1.1), (6.0, 2.0)], JADE[1])                         # the lip
    for x in ((9.4, 12.2, 15.0) if not wide else (8.6, 11.2, 13.8, 16.4)):
        m.poly([(x - 0.8, 0.8), (x + 0.8, 0.8), (x - 0.1, 3.3 if wide else 2.6)], BONE[5])
    # the cheek: a fan of spines over the hinge
    for tip in ((-3.6, 5.2), (-4.6, 2.4), (-3.4, -0.4)):
        m.poly([(4.6, -1.4), tip, (4.8, 3.2)], JADE[1])
        m.poly([(4.8, -0.4), (tip[0] + 1.6, tip[1]), (4.8, 1.8)], JADE[4])
    m.ell(4.6, 1.0, 1.9, 2.1, JADE[3])
    m.ell(4.2, 0.4, 1.0, 1.1, JADE[4])
    # the brow over the eye, a flame off it
    m.poly([(10.8, -3.5), (7.4, -6.2), (0.6, -8.0), (3.8, -5.4), (4.8, -3.9), (9.2, -3.0)], FIN[2])
    m.poly([(9.8, -3.9), (7.0, -5.7), (2.6, -7.1), (5.2, -5.0), (8.6, -3.9)], FIN[5])
    # the near antler, a stag's, over everything behind it
    for pts, r in (([(3.6, -5.0), (-1.4, -10.2), (-8.4, -12.4), (-11.4, -11.6)], (1.45, 1.2, 0.85, 0.5)), ([(-1.2, -9.8), (0.6, -14.2)], (0.95, 0.5)), ([(-5.6, -11.6), (-6.0, -15.2)], (0.8, 0.45))):
        m.tube(pts, r, GOLD[4])
        m.tube([(x - 0.25, y - 0.35) for x, y in pts], [q * 0.55 for q in r], GOLD[7])


# two barbels off its nose: a pixel wide, no outline, laid over the finished head (through these points, along the muzzle and across it)
BARBELS = (((17.8, 0.8), (17.4, 3.4), (15.2, 6.2), (11.4, 8.0), (7.0, 8.6), (2.6, 7.6), (-1.0, 8.4), (-4.4, 10.2)), ((19.4, -4.2), (19.4, -6.8), (17.0, -9.0), (13.4, -9.8), (10.0, -9.2)))


def tail(m, w):
    """The end of it: the flame it whips out into."""
    for tip, a, b, c in (((-11.5, -6.2), (3.0, -1.4), (0.6, 1.0), FIN[2]), ((-11.0, 5.8), (3.0, 1.4), (0.2, -0.8), FIN[2]), ((-14.0, -1.0), (5.0, -2.0), (5.0, 2.0), FIN[3]), ((-9.0, -3.4), (4.0, -1.2), (2.4, 1.0), FIN[4]),
                         ((-10.0, 2.6), (4.0, 1.0), (2.0, -0.8), FIN[4]), ((-7.4, -0.4), (5.0, -0.8), (5.0, 0.8), FIN[5])):
        mid = ((tip[0] + a[0]) / 2, tip[1] * 0.95)
        m.poly([a, (mid[0] - 0.4, mid[1] - 1.2), tip, (mid[0] + 0.8, mid[1] + 1.2), b], c)
    trunk(m, w, w * 0.7, 1.0, 8.0, fins=False)


# ---- turned, and pixelated -----------------------------------------------------------------------------------------------------------------------------------------------
DARK = {tuple(c): JADE[0] for c in JADE}
for ramp in (FIN, GOLD, RED, BONE):
    DARK.update({tuple(c): ramp[0] for c in ramp})
DARK.update({tuple(c): JADE[0] for c in BELLY})
SOFT = {tuple(JADE[0]): JADE[1], tuple(FIN[0]): FIN[1], tuple(GOLD[0]): GOLD[1]}                # the lit side's outline


def turned(master, cell, heading, open_ends):
    """One heading of it at 1x: each pixel the commonest colour of 5 x 5 places in it, then its outline (not across its ends where the next piece joins on)."""
    a = heading * math.tau / HEADINGS
    mirror = math.cos(a) < -1e-6 or abs(math.cos(a)) <= 1e-6 and math.sin(a) < 0
    ca, sa, src, size = math.cos(a), math.sin(a), master.im.load(), master.im.width
    px = {}
    for y in range(cell):
        for x in range(cell):
            votes = {}
            for j in range(5):
                for i in range(5):
                    wx, wy = x + (i + 0.5) / 5 - cell / 2, y + (j + 0.5) / 5 - cell / 2
                    u, v = wx * ca + wy * sa, -wx * sa + wy * ca
                    sx, sy = int(master.c + u * Z), int(master.c + (-v if mirror else v) * Z)
                    c = src[sx, sy] if 0 <= sx < size and 0 <= sy < size else TRANSPARENT
                    votes[c] = votes.get(c, 0) + 1
            solid = {c: n for c, n in votes.items() if c[3]}
            if sum(solid.values()) >= 11:
                px[(x, y)] = max(solid.items(), key=lambda q: q[1])[0][:3]
    out = dict(px)
    for y in range(cell):
        for x in range(cell):
            if (x, y) in px:
                continue
            near = [(i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) in px]
            if not near:
                continue
            wx, wy = x + 0.5 - cell / 2, y + 0.5 - cell / 2
            u, v = wx * ca + wy * sa, abs(-wx * sa + wy * ca)
            if open_ends and any(edge is not None and (u - edge) * sign > -0.9 and v < wide + 0.3 for edge, sign, wide in open_ends):
                continue
            i, j = near[0]
            c = DARK[px[(x + i, y + j)]]
            lit = (1, 0) in near and (x - 1, y) not in px or (0, 1) in near and (x, y - 1) not in px                                       # nothing up or left of it: it faces the light
            out[(x, y)] = SOFT.get(tuple(c), c) if lit else c
    return out


def picture(px, cell):
    im = Image.new("RGBA", (cell, cell), TRANSPARENT)
    for (x, y), c in px.items():
        im.putpixel((x, y), tuple(c) + (255,))
    return im


ROWS = []                                                                   # (piece, stroke)
for piece in range(1, PIECES):
    ROWS += [(piece, k) for k in range(STROKES)] if piece in LEGS else [(piece, 0)]


def sheets(headings=range(HEADINGS)):
    body = Image.new("RGBA", (HEADINGS * (CELL + 1), len(ROWS) * (CELL + 1)), TRANSPARENT)
    for row, (piece, stroke) in enumerate(ROWS):
        last = piece == PIECES - 1
        m = Master(CELL)
        front, back = WIDTH[piece], WIDTH[piece + 1]
        if last:
            tail(m, front + 0.3)
        else:
            if piece in LEGS:
                leg(m, front, stroke, 1)
            trunk(m, front + (front - back), back)                          # its middle is as wide as WIDTH says, its end as the next one's middle
            if piece in LEGS:
                leg(m, front, stroke, 0)
        for k in headings:
            body.paste(picture(turned(m, CELL, k, [(8.0, 1, front + 1), (None if last else -8.0, -1, back)]), CELL), (k * (CELL + 1), row * (CELL + 1)))
    rows = 2 * HEADINGS // HEAD_COLUMNS
    heads = Image.new("RGBA", (HEAD_COLUMNS * (HEAD_CELL + 1), rows * (HEAD_CELL + 1)), TRANSPARENT)
    glow = Image.new("RGBA", heads.size, TRANSPARENT)
    for wide in range(2):
        m = Master(HEAD_CELL)
        head(m, bool(wide))
        for k in headings:
            px = turned(m, HEAD_CELL, k, [(-8.0, -1, WIDTH[0])])
            a = k * math.tau / HEADINGS
            mirror = math.cos(a) < -1e-6 or abs(math.cos(a)) <= 1e-6 and math.sin(a) < 0
            lit = {}

            def stamp(u, v, c, shine=False):
                v = -v if mirror else v
                q = (math.floor(HEAD_CELL / 2 + u * math.cos(a) - v * math.sin(a)), math.floor(HEAD_CELL / 2 + u * math.sin(a) + v * math.cos(a)))
                px[q] = c
                if shine:
                    lit[q] = c
            for line in BARBELS:                                                                                       # every pixel it goes through, the corners taken out
                run = []
                for (x0, y0), (x1, y1) in zip(line, line[1:]):
                    for n in range(12):
                        u, v = x0 + (x1 - x0) * n / 12, y0 + (y1 - y0) * n / 12
                        v = -v if mirror else v
                        q = (math.floor(HEAD_CELL / 2 + u * math.cos(a) - v * math.sin(a)), math.floor(HEAD_CELL / 2 + u * math.sin(a) + v * math.cos(a)))
                        if not run or q != run[-1]:
                            run.append(q)
                        while len(run) >= 3 and max(abs(run[-1][0] - run[-3][0]), abs(run[-1][1] - run[-3][1])) <= 1:
                            del run[-2]
                for n, q in enumerate(run):
                    if 0 <= q[0] < HEAD_CELL and 0 <= q[1] < HEAD_CELL:
                        px[q] = GOLD[8 if n < len(run) * 0.35 else 6 if n < len(run) * 0.75 else 4]
            for u, v in ((5.4, -2.8), (6.4, -3.0), (7.4, -3.0), (8.4, -2.7), (5.2, -1.8), (8.6, -1.6), (6.4, -0.9), (7.4, -0.9)):   # the eye: gold in a dark lid, its pupil forward
                stamp(u, v, JADE[0])
            stamp(6.4, -1.9, GOLD[9], True)
            stamp(7.4, -1.9, RED[0])
            at = ((k % HEAD_COLUMNS) * (HEAD_CELL + 1), (wide * HEADINGS // HEAD_COLUMNS + k // HEAD_COLUMNS) * (HEAD_CELL + 1))
            heads.paste(picture(px, HEAD_CELL), at)
            glow.paste(picture(lit, HEAD_CELL), at)
    return body, heads, glow


RIG = """// <auto-generated> by art/research/make_jade_loong_art.py: do not edit by hand.
namespace Cogpunk.Content.Research.Summons
{
	/// <summary>The Jade Loong's sheets, game px (2x art). JadeLoong.png: a column a heading, a row a piece (<see cref="Row"/>; the pieces with legs have <see cref="Strokes"/> rows); JadeLoong_Head.png and
	/// JadeLoong_Glow.png: <see cref="HeadColumns"/> headings a row, the mouth shut, then open. Every cell turns about its middle.</summary>
	internal static class JadeLoongRigData
	{
		public const int Headings = %d, Pieces = %d, Spacing = %d;
		public const int Cell = %d, Stride = %d, HeadCell = %d, HeadStride = %d, HeadColumns = %d;
		public const int Strokes = %d, Fore = %d, Hind = %d;
		/// <summary>The first row of each piece (0, the head: none).</summary>
		public static readonly byte[] Row = { %s };
	}
}
"""


def write():
    body, heads, glow = sheets()
    export(body, OUT + "JadeLoong.png")
    export(heads, OUT + "JadeLoong_Head.png")
    export(glow, OUT + "JadeLoong_Glow.png")
    first = [0] + [next(r for r, (p, _) in enumerate(ROWS) if p == piece) for piece in range(1, PIECES)]
    text = RIG % (HEADINGS, PIECES, SPACING * 2, CELL * 2, CELL * 2 + 2, HEAD_CELL * 2, HEAD_CELL * 2 + 2, HEAD_COLUMNS, STROKES, LEGS[0], LEGS[1], ", ".join(map(str, first)))
    with open(OUT + "JadeLoongRigData.cs", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)


def laid(body, heads, pts, wide=0, stroke=0, size=(200, 90), ground=(60, 64, 90, 255)):
    """The loong along a line of points (the head first), art px, as JadeSpirit.DrawLoong lays it."""
    im = Image.new("RGBA", size, ground)
    for k in range(PIECES - 1, -1, -1):
        ax, ay = pts[k - 1] if k else (pts[0][0] * 2 - pts[1][0], pts[0][1] * 2 - pts[1][1])
        h = round(math.atan2(ay - pts[k][1], ax - pts[k][0]) / math.tau * HEADINGS) % HEADINGS
        if k == 0:
            r = wide * HEADINGS // HEAD_COLUMNS + h // HEAD_COLUMNS
            c, s = heads.crop(((h % HEAD_COLUMNS) * (HEAD_CELL + 1), r * (HEAD_CELL + 1), (h % HEAD_COLUMNS) * (HEAD_CELL + 1) + HEAD_CELL, r * (HEAD_CELL + 1) + HEAD_CELL)), HEAD_CELL
        else:
            r = next(n for n, q in enumerate(ROWS) if q[0] == k) + (stroke % STROKES if k in LEGS else 0)
            c, s = body.crop((h * (CELL + 1), r * (CELL + 1), h * (CELL + 1) + CELL, r * (CELL + 1) + CELL)), CELL
        im.alpha_composite(c, (int(pts[k][0] - s / 2), int(pts[k][1] - s / 2)))
    return im


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    q = ap.parse_args()
    if not q.preview:
        write()
        sys.exit()
    body, heads, glow = sheets()
    page = Image.new("RGBA", (1600, 1120), (60, 64, 90, 255))
    wave = [(150 - 8 * k, 45 + 9 * math.sin(k * 0.62)) for k in range(PIECES)]
    page.paste(laid(body, heads, wave).resize((1000, 450), Image.NEAREST), (0, 0))
    up = [(52 + 26 * math.sin(k * 0.34), 30 + 7.0 * k * 0.8) for k in range(PIECES)]
    page.paste(laid(body, heads, up, 1, 1, (110, 120), (110, 150, 210, 255)).resize((550, 600), Image.NEAREST), (1010, 0))
    left = [(50 + 8 * k, 40 + 8 * math.sin(k * 0.7 + 1)) for k in range(PIECES)]
    page.paste(laid(body, heads, left, 1, 3, (200, 90), (200, 210, 226, 255)).resize((1000, 450), Image.NEAREST), (0, 460))
    for k in range(8):
        page.alpha_composite(heads.crop((k * 2 * 47, 0, k * 2 * 47 + 46, 46)).resize((184, 184), Image.NEAREST), (k * 190, 925))
    page.convert("RGB").save(q.preview)
