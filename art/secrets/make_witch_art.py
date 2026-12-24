"""The mocking witch of "Shes Mocking You!", her pumpkins, their blast, her puff and her gores (D4), 0.66.0. Run from the repo root:

    python -P art/secrets/make_witch_art.py [--preview FILE [--range 0-23] [--scale 5]]

User, 2026-12-23: "add a new secret quest that unlocks after a witch passes flying on her broom on the sky. This witch passes flying
every at night every 3 days and throws explosive pumpkins while passing ... Ensure quality pixel art design for the witch (player size
witch npc on a broom)".

The design (mine): a green-skinned hag with a hooked nose, a long chin and a wicked grin, ginger hair, a bent violet hat with a gold
buckle, a violet cape lined in magenta over an indigo dress (a patch, a belt, a frayed magenta hem), striped stockings, pointed black
boots; a crooked besom with a gold ring and red twine, a brass lantern on its tip (she flies at night: it lights her) and pumpkins
hanging on strings behind her legs. She is drawn at the player's size, her hat on top.

Her hair grows out from under the hat's brim since 0.67.0 (user: "update on the witch hair as it seems to come out only of the back of
the head and not the top making it visualy disruptive, provide a optimized fix for this"): a fringe and the scalp drawn over the face
(LOCKS), the stream starting at the brim. It is part of the same frames, so the game draws and stores nothing more than before.
Since 0.68.0 (user: "the witch hair is good but now is comming out oh her neck aswell which feels visualy ugly fix this little issue") the
stream's lower edge stays above her jaw and it tapers behind her head (HAIR_FLOW), and a bare green neck is drawn under the jaw.

Built with art/templates/sculpt.py (shapes with normals sampled 4 x 4 an art pixel, one light from the top-left, ramp outlines), the
cloth, the hair and the twigs with the Flow shape below, and the face, hands, boots, buckle, lantern and pumpkins placed by hand.
Facing left (D4 rule 8), three planes (Core/Visuals/DepthLayers): far (her far leg and arm), middle (broom, body, cape, head, hat)
and near (her near arm and what it holds, the hanging pumpkins). 2x, in two columns with 2 px beside and under each cell:

    0-7    Fly     the ride: cape, hair, hem and twigs stream, the hat's tip, the legs, the lantern and the pumpkins lag behind
    8-15   Throw   she takes a pumpkin, raises it behind her hat (held: the telegraph), hurls it over her head, grabs the broom
    16-23  Laugh   head back, eyes shut, pointing at you, her shoulders shaking

The thrown pumpkin turns through 16 headings (22.5 degrees each); its blast and her vanishing puff are balls of fire or magic thrown out,
swelling and torn apart by noise, cut into flat bands of heat and then of smoke, with bits of rind and sparkles flying out of them.

Outputs: Content/Secrets/Witch/MockingWitch.png, _Far.png, _Near.png, _Glow.png, MockingWitchRigData.cs, WitchPumpkin.png (+ _Glow),
WitchPumpkinBlast.png, WitchPuff.png, MockingWitchIcon.png and Gores/MockingWitch_Gore*.png.
"""
import argparse
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import export, sheet  # noqa: E402
from rig import RAMP  # noqa: E402
from sculpt import LIGHT, Frame, Part, Tube, render  # noqa: E402

OUT = "Content/Secrets/Witch/"
W, H = 48, 46                                   # art px of a cell
OX, OY = 24.0, 33.0                             # the rig's origin in it: her seat on the broom

AMY, FROG, COP, EMB, OAK, HIDE, GILT, IVORY, STEEL, CRIM, CACTUS, ROBE = (
    [tuple(c) for c in RAMP[k]] for k in ("amethyst", "frog", "copper", "ember", "oak", "hide", "gilt", "ivory", "steel", "crimson",
                                          "cactus", "witch"))
# her dress, duskier: Bezorro 0, BezChitin 1, Rogue 2, BezChitin 2-3, Rogue 4-5
DRESS = [(18, 7, 28), (35, 29, 63), (58, 47, 88), (62, 56, 116), (89, 71, 136), (116, 100, 150), (152, 136, 176)]
HAIR = [COP[0], COP[1], COP[2], COP[3], EMB[2], (243, 132, 47)]
# a pumpkin: Ember 0-1, Amber 0, Ember 2, Amber 2, 4, 5
ORANGE = [(77, 20, 10), (163, 48, 26), (218, 58, 2), (236, 113, 40), (243, 132, 47), (253, 192, 77), (255, 233, 126)]
LIT = ((255, 233, 126), (253, 192, 77))         # what glows: eyes, lantern, a lit pumpkin's face


def smooth(pts, u):
    """Evenly spaced values joined smoothly, u in 0..1."""
    u = max(0.0, min(1.0, u)) * (len(pts) - 1)
    i = min(len(pts) - 2, int(u))
    f = u - i
    f = f * f * (3 - 2 * f)
    return pts[i] + (pts[i + 1] - pts[i]) * f


def lerp(a, b, t):
    return a + (b - a) * t


def curve(p0, p1, p2, n=10):
    out = []
    for k in range(n + 1):
        t = k / n
        out.append(tuple((1 - t) ** 2 * p0[i] + 2 * (1 - t) * t * p1[i] + t * t * p2[i] for i in (0, 1)))
    return out


class Flow:
    """Cloth, hair or twigs streaming from its edge at x = 0 (its own frame): its top and bottom edges over its length, a wave that
    grows towards the free end and travels with `phase` (0..1 a loop), `folds` along it, and `teeth` [(place across, reach)] where it
    frays."""

    def __init__(self, length, top, bottom, amp, waves, phase, folds, teeth, fold_gain=0.8, wave_gain=0.9, fold_ph=0.6, tip=0.9):
        self.L, self.top, self.bottom, self.amp, self.waves, self.ph = length, top, bottom, amp, waves, phase
        self.folds, self.teeth, self.fg, self.wg, self.fp, self.tip = folds, teeth, fold_gain, wave_gain, fold_ph, tip

    def bbox(self):
        return 0.0, min(self.top) - self.amp - 1, self.L + max(t for _, t in self.teeth) + 1, max(self.bottom) + self.amp + 1

    def edges(self, x):
        u = min(1.3, max(0.0, x / self.L))
        g = u ** 1.2
        a = 2 * math.pi * (self.waves * u - self.ph)
        w = self.amp * g * math.sin(a)
        return u, g, a, smooth(self.top, u) + w, smooth(self.bottom, u) + w

    def sample(self, x, y):
        if x < 0:
            return None
        u, g, a, t, b = self.edges(x)
        if not (t <= y <= b) or b - t < 1e-6:
            return None
        v = (y - t) / (b - t)
        end = -99.0
        half = self.tip / len(self.teeth) * 1.25
        for c, reach in self.teeth:
            d = abs(v - c) / half
            if d < 1:
                end = max(end, self.L + reach - d * 5.0)
        if x > end:
            return None
        slope = self.amp * g * math.cos(a) * self.waves * 2 * math.pi / self.L
        nx, ny = -slope * self.wg, -math.cos(2 * math.pi * self.folds * v + self.fp) * self.fg
        m = math.sqrt(nx * nx + ny * ny + 1.0)
        return nx / m, ny / m, 1 / m


class Drape:
    """A dress over a lap: everything between a top line and a hem, both given as [(x, y)...] in the part's frame; the hem swings with
    `phase` more the further back it is, and is frayed; folds run from the lap down to the hem, deeper towards it."""

    def __init__(self, top, hem, phase, folds=0.21, sway=1.2, fray=0.9):
        self.top, self.hem, self.ph, self.folds, self.sway, self.fray = top, hem, phase, folds, sway, fray

    @staticmethod
    def along(pts, x):
        if x <= pts[0][0]:
            return pts[0][1]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x <= x1:
                f = (x - x0) / (x1 - x0)
                return y0 + (y1 - y0) * f * f * (3 - 2 * f)
        return pts[-1][1]

    def bbox(self):
        ys = [p[1] for p in self.top + self.hem]
        return self.top[0][0], min(ys) - 1, self.top[-1][0], max(ys) + self.sway + self.fray + 1

    def lines(self, x):
        back = max(0.0, min(1.0, (x - self.top[0][0]) / (self.top[-1][0] - self.top[0][0])))
        swing = self.sway * back * math.sin(2 * math.pi * (0.9 * back - self.ph))
        teeth = self.fray * (abs((x * 0.31) % 1.0 - 0.5) * 2 - 0.5)
        return self.along(self.top, x) + swing * 0.4, self.along(self.hem, x) + swing + teeth

    def sample(self, x, y):
        if not self.top[0][0] <= x <= self.top[-1][0]:
            return None
        t, h = self.lines(x)
        if not t <= y <= h or h - t < 1e-6:
            return None
        v = (y - t) / (h - t)
        nx = math.sin(2 * math.pi * (x * self.folds + 0.05 * y)) * (0.1 + 0.8 * v * v) - 0.2
        ny = -1.1 * (1 - v) ** 1.5 + 0.12
        m = math.sqrt(nx * nx + ny * ny + 1.0)
        return nx / m, ny / m, 1 / m


class Cut:
    """A shape without what lies under a line through two points (a hat's crown on its brim)."""

    def __init__(self, shape, a, b):
        self.shape, self.a, self.b = shape, a, b

    def bbox(self):
        return self.shape.bbox()

    def sample(self, x, y):
        (x0, y0), (x1, y1) = self.a, self.b
        if y > y0 + (y1 - y0) * (x - x0) / (x1 - x0):
            return None
        return self.shape.sample(x, y)


# small parts by hand -------------------------------------------------------------------------------------------------------------

FACE_KEY = {str(k): FROG[k] for k in range(8)}
FACE_KEY.update(B=COP[0], b=COP[1], Y=LIT[0], P=ROBE[0], K=CRIM[0], T=IVORY[5], R=CRIM[2])
GRIN = [
    "....2333332...",
    "...bB355bbB2..",
    "...PY45PYY32..",
    "..15555Y4432..",
    ".157665444432.",
    ".16655444K432.",
    ".1511KKKKK432.",
    "..1.1TKTTK321.",
    "...1665544321.",
    "...156543211..",
    "....1111......",
]
EFFORT = GRIN[:6] + [
    ".1511TKTKT432.",
    "..1.1KTKTK321.",
] + GRIN[8:]
LAUGH = [
    "...13333332...",
    "..15bb55bb32..",
    ".1576P55PPB2..",
    ".166555554432.",
    ".151.15554432.",
    "..1..1TKTTK32.",
    ".....1KKKKK32.",
    ".....1KRRRK32.",
    ".....15TKK432.",
    "....166544321.",
    "....15543211..",
    ".....1111.....",
]
HAIR_KEY = {str(k): HAIR[k] for k in range(6)}
LOCKS = [                                               # over the face, from under the brim: a fringe, a sideburn, the scalp
    "...45.245..134541",
    "....2..14..0245542",
    "...........0135454",
    "...........0024.5.",
    "............0145..",
    "............0134..",
    ".............024..",
    ".............01...",
]
HAIR_FLOW = (14.5, [-3.4, -4.4, -3.6, -0.8], [2.4, 3.2, 3.6, 2.6]), 0.33            # its length, top and bottom edges; how far down it streams
HAND_KEY = {str(k): FROG[k] for k in range(8)}
GRIP = [".7575.", "165651", "143431", ".2121."]          # round the handle, knuckles up
PALM = [".575.", "16541", "15431", ".111."]              # under a pumpkin
OPEN = ["7.6..", "16545", "15431", ".111."]              # just let go
POINT = ["....11.", "..15541", ".155431", "7751211", "7..1..."]        # at you, down below
BOOT_KEY = {"0": STEEL[0], "1": STEEL[1], "2": STEEL[2], "3": STEEL[3], "4": STEEL[4], "5": STEEL[6], "g": GILT[5], "G": GILT[8]}
BOOT = [
    "...0320",
    "0..0gG0",
    "04.4320",
    "0543320",
    ".033210",
    "..0000.",
]
LAMP_KEY = {"o": GILT[0], "g": GILT[4], "G": GILT[7], "r": GILT[1], "Y": LIT[0], "A": LIT[1], "E": EMB[2]}
LANTERN = ["..r..", ".oGo.", "ogGgo", "oYAEo", "oAYEo", "ogggo", ".ooo."]
GOURD_KEY = {str(k): ORANGE[k] for k in range(7)}
GOURD_KEY.update(s=CACTUS[1], S=CACTUS[3], r=HIDE[1])
GOURD = ["...S..", ".00s0.", "035430", "154321", "154321", ".0210."]
GOURD_SMALL = ["..S..", ".0s0.", "05430", "15321", ".010."]


class Sprite:
    """Pixel layers over one another, plus the pixels that glow."""

    def __init__(self):
        self.px, self.glow = {}, {}

    def add(self, px):
        for q, c in px.items():
            self.px[q] = c
            self.glow.pop(q, None)

    def parts(self, parts, after=None):
        px, _, owner = render(parts, W, H, OX, OY)
        if after:
            after(px, owner)
        self.add(px)

    def stamp(self, rows, key, x, y, glow=(), dim=0):
        """Hand-placed rows with their top-left at the rig point (x, y), whole pixels; `dim`: steps down their ramp (far plane)."""
        x0, y0 = int(math.floor(OX + x)), int(math.floor(OY + y))
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch not in key:
                    continue
                if dim and ch.isdigit():
                    ch = str(max(1 if ch != "0" else 0, int(ch) - dim))
                q = (x0 + dx, y0 + dy)
                self.px[q] = tuple(key[ch])
                if key[ch] in glow or ch in glow:
                    self.glow[q] = tuple(key[ch])
                else:
                    self.glow.pop(q, None)

    def put(self, px, glow, x, y):
        """Another sprite's pixels {(x, y): colour} with its (0, 0) at the rig point."""
        x0, y0 = int(math.floor(OX + x)), int(math.floor(OY + y))
        for (dx, dy), c in px.items():
            q = (x0 + dx, y0 + dy)
            self.px[q] = c
            self.glow.pop(q, None)
            if (dx, dy) in glow:
                self.glow[q] = glow[(dx, dy)]

    def dot(self, x, y, colour):
        q = (int(math.floor(OX + x)), int(math.floor(OY + y)))
        self.px[q] = tuple(colour)
        self.glow.pop(q, None)

    def image(self, glow=False):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for (x, y), c in (self.glow if glow else self.px).items():
            if 0 <= x < W and 0 <= y < H:
                img.putpixel((x, y), tuple(c) + (255,))
        return img


def stripes(px, owner, name, a, b, base, other, width=2.0, off=0.0):
    """Rings round a limb from a to b: every other `width` px of it goes over to the same step of another ramp."""
    vx, vy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(vx, vy)
    for q, n in owner.items():
        if n == name and px[q] in base:
            t = ((q[0] + 0.5 - OX - a[0]) * vx + (q[1] + 0.5 - OY - a[1]) * vy) / ln
            if int(math.floor((t + off) / width)) % 2:
                px[q] = other[min(len(other) - 1, base.index(px[q]))]


# the pumpkin ---------------------------------------------------------------------------------------------------------------------

PW, PH = 18, 18                                 # its cell; its middle at (9, 9.4)
SPIN = 16                                       # headings: 22.5 degrees a frame (D4 rule 22: at most ~25)
RIBS = ((-4.4, 2.2, 3.9, 0), (4.4, 2.2, 3.9, 0), (-2.4, 2.6, 4.8, 1), (2.4, 2.6, 4.8, 1), (0.0, 2.3, 5.1, 2))    # x, radii, depth
EYES = ([(-4.7, -3.1), (-1.0, -1.0), (-1.4, 0.1), (-4.3, -0.2)], [(4.7, -3.1), (1.0, -1.0), (1.4, 0.1), (4.3, -0.2)])       # a scowl
MOUTH = [(-4.9, 0.7), (-2.4, 1.6), (2.4, 1.6), (4.9, 0.7), (3.4, 3.6), (0.0, 4.4), (-3.4, 3.6)]
TEETH = ((-2.1, -1.0, 0.0, 2.9), (0.9, 2.0, 0.0, 2.9), (-0.6, 0.5, 3.2, 9.0))          # x from, x to, y from, y to: left standing in it


def inside(poly, x, y):
    hit, j = False, len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def carved(x, y):
    """Whether a point of the pumpkin's own space is cut through."""
    if inside(EYES[0], x, y) or inside(EYES[1], x, y):
        return True
    return inside(MOUTH, x, y) and not any(a <= x <= b and c <= y <= d for a, b, c, d in TEETH)


def pumpkin(k, spark=True):
    """Frame k: a squat pumpkin of five ribs turned k steps clockwise, the light staying at the top-left; its carved face glows and
    so does the spark on its stem. Returns (pixels, glow), keyed from the cell's top-left."""
    spin = Frame(9.0, 9.4, 2 * math.pi * k / SPIN)
    own, face = {}, {}
    for y in range(PH):
        for x in range(PW):
            votes, lit = {}, 0
            for j in range(4):
                for i in range(4):
                    lx, ly = spin.to_local(x + (i + 0.5) / 4, y + (j + 0.5) / 4)
                    best = None
                    for n, (cx, rx, ry, z) in enumerate(RIBS):
                        if ((lx - cx) / rx) ** 2 + ((ly - 0.3) / ry) ** 2 <= 1 and (best is None or z > RIBS[best][3]):
                            best = n
                    if best is not None:
                        votes[best] = votes.get(best, 0) + 1
                        lit += carved(lx, ly)
            if sum(votes.values()) >= 8:
                own[(x, y)] = max(votes, key=votes.get)
                face[(x, y)] = lit >= 8
    px, glow = {}, {}
    for (x, y), n in own.items():
        cx, rx, ry, z = RIBS[n]
        lx, ly = spin.to_local(x + 0.5, y + 0.5)
        # the whole's dome, and its own rib's bulge
        u, v = lx / 6.6, (ly - 0.3) / 5.2
        nx, ny = spin.rot(0.62 * u + 0.42 * (lx - cx) / rx, 0.8 * v)
        nz = math.sqrt(max(0.05, 1 - min(0.95, nx * nx + ny * ny)))
        i = 1 + int(max(0.0, min(3.999, (0.30 + 0.85 * (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2])) * 4)))
        sides = [(dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) not in own]
        if sides:
            i = 1 if all(dx + dy < 0 for dx, dy in sides) else 0          # its outline, a step up towards the light
        elif any(RIBS[own[(x + dx, y + dy)]][3] > z for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            i = max(1, i - 2)                                             # the crease beside a rib in front
        if face[(x, y)]:
            px[(x, y)] = glow[(x, y)] = LIT[0 if ly > 0 or lx < 0 else 1]
        else:
            px[(x, y)] = ORANGE[i]
    stem, _, _ = render([Part("stem", Tube([(0.0, -4.4), (0.2, -6.0), (1.4, -7.0)], [1.2, 1.0, 0.8]), CACTUS, 0, spin, lo=1, hi=4)], PW, PH, 0, 0)
    for q, c in stem.items():
        px.setdefault(q, c)
    if spark:
        sx, sy = spin.to_world(1.9, -7.4)
        q = (int(math.floor(sx)), int(math.floor(sy)))
        arms = ((0, 0, LIT[0]), (1, 0, EMB[2]), (0, -1, LIT[1])) if k % 2 == 0 else ((0, 0, LIT[0]), (-1, 0, LIT[1]), (0, 1, EMB[2]))
        for dx, dy, c in arms:
            t = (q[0] + dx, q[1] + dy)
            if 0 <= t[0] < PW and 0 <= t[1] < PH and (t not in px or (dx, dy) == (0, 0)):
                px[t] = glow[t] = c
    return px, glow


# the rig -------------------------------------------------------------------------------------------------------------------------

def pose(phase=0.0, body=(0, 0), head=(0, 0), tip=(0, 0), legs=0, swing=0, face=None, face_dy=0, arm=None, hand=None, held=None, hair=0.0,
         strings=2):
    """One frame. phase: the cloth's loop; body, head: whole-pixel offsets (the head's on top of the body's); tip: the hat's tip; legs:
    the feet's swing; swing: the lantern's and the pumpkins'; arm: the near arm's elbow and wrist (rig px); hand: (rows, x, y);
    held: where the raised pumpkin's top-left is; strings: hanging pumpkins left."""
    far, mid, near = Sprite(), Sprite(), Sprite()
    bx, by = body
    hx, hy = bx + head[0], by + head[1]

    # far: the far leg and the far arm, one tone, a step down
    knee2, foot2 = (-7.4 + bx, 1.4 + by), (-8.6 + legs, 6.2)
    far.parts([Part("shin2", Tube([knee2, foot2], [1.4, 1.3]), IVORY, 0, lo=1, hi=3),
               Part("thigh2", Tube([(-3 + bx, 0.6 + by), knee2], [2.2, 1.9]), DRESS, 1, lo=1, hi=2),
               Part("arm2", Tube([(-5 + bx, -7 + by), (-10 + bx * 0.5, -2.6 + by * 0.5), (-15.0, -3.0)], [1.7, 1.7, 1.9]), DRESS, 2, lo=1, hi=2)],
              lambda px, ow: stripes(px, ow, "shin2", knee2, foot2, IVORY, AMY))
    far.stamp(BOOT, BOOT_KEY, -13 + legs, 5, dim=1)
    far.stamp(GRIP, HAND_KEY, -19, -5, dim=2)

    mid.parts(cape_parts(phase, bx, by))
    mid.parts(broom_parts(phase))
    mid.dot(-18, -4, OAK[1])                                         # a knot in the wood

    # her: the near shin, the skirt streaming back, the lap, the torso
    knee, foot = (-5.0 + bx, 2.4 + by), (-3.8 + legs, 7.4)
    skirt = Part("skirt", Drape([(-8.6, 0.8), (-6.4, -1.0), (-3.2, -2.4), (2.2, -2.4), (5.8, -0.9), (8.8, 1.3), (11.6, 4.6)],
                                [(-8.6, 2.6), (-6.8, 3.4), (-2.8, 3.2), (0.8, 4.4), (5.0, 4.4), (8.8, 5.4), (11.6, 5.9)], phase + 0.25),
                 DRESS, 5, Frame(bx, by, 0.0), lo=1, hi=5, gain=1.0, ambient=0.05, dither=0.0)
    torso = Part("torso", Tube([(0.2 + bx, -1.4 + by), (-2.4 + bx, -6.6 + by)], [3.4, 2.9]), DRESS, 4, lo=1, hi=5)
    neck = Part("neck", Tube([(-8.4 + hx, -8.6 + hy), (-5.0 + bx, -5.0 + by)], [2.3, 2.2]), FROG, 5.5, lo=1, hi=3)
    collar = Part("collar", Tube([(-7.4 + bx, -5.4 + by), (-2.0 + bx, -7.6 + by)], [1.6, 2.1]), ROBE, 6, lo=1, hi=5)

    def dress(px, owner):
        stripes(px, owner, "shin", knee, foot, IVORY, AMY)
        for (x, y), n in owner.items():                               # the hem: two rows of magenta over the last one, its outline
            if n != "skirt":
                continue
            lx, ly = skirt.frame.to_local(x + 0.5 - OX, y + 0.5 - OY)
            left = skirt.shape.lines(lx)[1] - ly
            if 0.7 < left <= 2.2 and px[(x, y)] != DRESS[0]:
                px[(x, y)] = AMY[3 if DRESS.index(px[(x, y)]) >= 4 else 2]
    mid.parts([Part("shin", Tube([knee, foot], [1.6, 1.5]), IVORY, 2, lo=2, hi=5), skirt, torso, neck, collar], dress)
    mid.dot(-7.4 + bx, -5.4 + by, GILT[8])                                                              # its clasp
    mid.dot(-7.4 + bx, -4.4 + by, GILT[5])
    mid.stamp(["2332", "3443", "2332"], {"2": COP[1], "3": COP[2], "4": COP[3]}, -4 + bx, -0.4 + by)       # a patch on her knee
    mid.stamp(["0ggGg0"], {"0": HIDE[0], "g": HIDE[2], "G": GILT[7]}, -4 + bx, -2.6 + by)               # the belt
    mid.stamp(BOOT, BOOT_KEY, -8 + legs, 6)

    # hair, head, hat: the hair grows from under the brim (LOCKS, over the face) and streams back from there (behind it); its lower
    # edge leaves the head at her ear, so the nape and the neck under the jaw stay bare
    mid.parts([Part("hair", Flow(*HAIR_FLOW[0], 1.3, 0.9, phase + 0.4 + hair, 3.4,
                                 [(0.08, -3), (0.26, 1), (0.44, -1), (0.62, 3), (0.8, 0), (0.95, -3)], fold_gain=1.7), HAIR, 0,
                    Frame(-8.2 + hx, -13.0 + hy, HAIR_FLOW[1]), lo=1, hi=5, gain=1.0, ambient=0.02)])
    mid.stamp(face or GRIN, FACE_KEY, -19 + hx, -16.5 + hy + face_dy, glow=("Y",))
    mid.stamp(LOCKS, HAIR_KEY, -19 + hx, -16.5 + hy)
    mid.parts(hat_parts(hx, hy, tip[0] + hx, tip[1] + hy))
    mid.stamp(BUCKLE, BUCKLE_KEY, -13 + hx, -22 + hy)

    # the lantern on the tip
    mid.stamp(LANTERN, LAMP_KEY, -22 + swing, -2, glow=("Y", "A", "E"))

    # near: the pumpkins on their strings, her near arm and what it holds
    if strings > 1:
        near.stamp(["r"] * 2, {"r": HIDE[1]}, 10, 3)
        near.stamp(GOURD_SMALL, GOURD_KEY, 8 + swing, 5)
    if strings > 0:
        near.stamp(["r"] * 2, {"r": HIDE[1]}, 5, 4)
        near.stamp(GOURD, GOURD_KEY, 2 + swing, 6)
    elbow, wrist = arm or ((-6.0 + bx, -2.2 + by), (-10.6, -1.8))
    if held:
        near.put(*pumpkin(0), held[0], held[1])
    ex, ey = wrist[0] - elbow[0], wrist[1] - elbow[1]
    el = math.hypot(ex, ey) or 1.0

    def cuffs(px, owner):                                                 # a magenta ring round the sleeve's mouth
        for (x, y), n in owner.items():
            t = ((x + 0.5 - OX - wrist[0]) * ex + (y + 0.5 - OY - wrist[1]) * ey) / el
            if n == "sleeve" and 0.2 <= t < 1.6 and px[(x, y)] != DRESS[0]:
                px[(x, y)] = AMY[max(1, min(4, DRESS.index(px[(x, y)]) - 1))]
    near.parts([Part("sleeve", Tube([(-3.0 + bx, -6.2 + by), elbow, wrist], [2.3, 2.0, 2.5]), DRESS, 0, lo=1, hi=5)], cuffs)
    rows, px_, py_ = hand or (GRIP, -16, -4)
    near.stamp(rows, HAND_KEY, px_, py_)
    return far, mid, near


def fly(k, n=8):
    bob = (0, 0, 0, -1, -1, -1, 0, 0)[k]
    lag = (0, 0, 1, 1, 1, 0, 0, 0)[k]
    return pose(k / n, body=(0, bob), tip=(lag, -bob), legs=(0, 1, 1, 1, 0, 0, 0, 0)[k], swing=(0, 1, 1, 0, 0, -1, -1, 0)[k])


# frame: (elbow, wrist), hand rows and place, the held pumpkin's place, the body's and the head's offsets, the face
THROW = [
    (((-1.0, -1.8), (1.8, 2.2)), (PALM, 0, 3), None, (0, 0), (0, 0), GRIN, 2),                    # reaches back for one
    (((2.4, -4.0), (6.0, -5.4)), (PALM, 5, -8), (-1, -21), (0, 0), (0, 0), GRIN, 1),               # up it comes
    (((2.0, -8.0), (5.6, -11.6)), (PALM, 4, -15), (-2, -28), (1, 0), (0, 0), EFFORT, 1),           # wound up behind her hat
    (((2.4, -8.0), (7.0, -11.2)), (PALM, 6, -14), (0, -27), (1, 0), (1, 0), EFFORT, 1),            # and held: the telegraph
    (((-1.0, -11.6), (-5.4, -16.6)), (PALM, -8, -20), (-14, -33), (0, 0), (0, 0), EFFORT, 1),      # over the top
    (((-7.4, -4.0), (-14.0, -4.2)), (OPEN, -20, -6), None, (-1, 0), (-1, 0), LAUGH, 1),            # let go
    (((-6.6, -3.0), (-11.6, 0.6)), (OPEN, -16, 1), None, (-1, 1), (-1, 0), GRIN, 1),               # follows through
    (((-5.8, -2.0), (-10.2, -1.2)), (GRIP, -16, -3), None, (0, 0), (0, 0), GRIN, 2),               # back on the broom
]
HOLD, RELEASE = 3, 5                            # the frame she holds it up in, the frame it leaves her hand in


def throw(k, n=8):
    arm, hand, held, body, head, face, strings = THROW[k]
    lag = (0, 0, 1, 1, 1, 0, -1, 0)[k]
    return pose(k / n, body=body, head=head, tip=(lag, 0), legs=(0, 0, 1, 1, 0, -1, 0, 0)[k], swing=(0, 0, 1, 1, 0, -1, -1, 0)[k], face=face,
                face_dy=-1 if face is LAUGH else 0, arm=arm, hand=hand, held=held, strings=strings)


def laugh(k, n=8):
    up = (0, 0, -1, -1, 0, 0, -1, -1)[k]                             # her shoulders shake, two frames up and two down
    jab = (0, -1, -1, 0, 0, -1, -1, 0)[k]
    return pose(k / n, body=(0, up), head=(1, 0), tip=((1, 1, 2, 2, 1, 1, 2, 2)[k], -up), legs=(0, 0, 0, 1, 1, 1, 0, 0)[k],
                swing=(0, 1, 1, 0, 0, -1, -1, 0)[k], face=LAUGH, face_dy=-1, arm=((-6.0, -2.4 + up), (-9.4 + jab, 2.0 - jab)),
                hand=(POINT, -15 + jab, 1 - jab))


SEQUENCES = (("Fly", 8, fly), ("Throw", 8, throw), ("Laugh", 8, laugh))


def frame(i):
    for _, n, fn in SEQUENCES:
        if i < n:
            return fn(i)
        i -= n
    raise IndexError(i)


def frames(which=None, jobs=6):
    """The frames, each rendered in its own process (a few seconds apiece)."""
    which = list(which if which is not None else range(sum(n for _, n, _ in SEQUENCES)))
    if jobs < 2 or len(which) < 2:
        return [frame(i) for i in which]
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(frame, which))


def flat(rig):
    """The three planes and the glow as one image (previews)."""
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for s in rig:
        out.alpha_composite(s.image())
    return out


# fire and smoke ------------------------------------------------------------------------------------------------------------------

def noise(x, y, seed):
    """Smooth value noise, one cell a unit."""
    def h(ix, iy):
        n = (ix * 374761393 + iy * 668265263 + seed * 144269) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = h(x0, y0), h(x0 + 1, y0), h(x0, y0 + 1), h(x0 + 1, y0 + 1)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


HOT = [(255, 250, 222), LIT[0], LIT[1], ORANGE[4], ORANGE[3], ORANGE[2], ORANGE[1]]            # a pumpkin's fire, hottest first
MAGIC = [AMY[5], AMY[4], AMY[3], ROBE[5], AMY[2]]                                             # her own


def cloud(size, radius, t, seed, hot, cooling, smoke, rise=0.0, puffs=11, squash=1.0, torn=0.62):
    """One frame (t 0..1) of a burst: `puffs` balls thrown out from the middle, swelling, then torn apart by noise. Hot colours by heat
    (hottest in the middle, falling with t), then the smoke's ramp shaded ball by ball from the top-left; its rim the darkest step."""
    out = 1 - (1 - min(1.0, t * 1.25)) ** 2.4
    grow = min(1.0, (t + 0.05) / 0.32) ** 0.6 * (1 - 0.30 * max(0.0, t - 0.55) / 0.45)
    balls = [(0.0, -rise * t * 0.6, radius * 0.58 * grow, 0.0)]
    for i in range(puffs):
        a = 2 * math.pi * (i + 0.5 * noise(i * 3.1, 7.7, seed)) / puffs
        far = radius * (0.50 + 0.22 * noise(i * 5.3, 1.1, seed)) * out
        r = radius * (0.26 + 0.16 * noise(i * 2.7, 4.2, seed)) * grow
        balls.append((math.cos(a) * far, math.sin(a) * far * squash - rise * t, r, 0.12 + 0.2 * noise(i * 1.9, 9.4, seed)))
    c = size / 2.0
    val = {}
    for y in range(size):
        for x in range(size):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            best = None
            for bx, by, r, cold in balls:
                q = 1 - math.hypot(dx - bx, dy - by) / max(0.5, r)
                if best is None or q > best[0]:
                    best = (q, (dx - bx) / max(0.5, r), (dy - by) / max(0.5, r), cold)
            q, nx, ny, cold = best
            wob = noise(dx * 0.22 + 40 - nx * 0.4, dy * 0.22 + 40 + t * 2.2, seed) - 0.5
            fine = noise(dx * 0.5 + 90, dy * 0.5 + 90 + t * 3.0, seed + 5) - 0.5
            edge = q + 0.55 * wob + 0.22 * fine
            if edge < 0.03 + max(0.0, t - 0.45) / 0.55 * torn:
                continue
            heat = 1.18 - cooling * t - cold + 0.42 * min(1.0, q) + 0.5 * wob
            val[(x, y)] = (heat, nx, ny, wob)
    px = {}
    for (x, y), (heat, nx, ny, wob) in val.items():
        rim = sum((x + dx, y + dy) not in val for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if heat > 0.42:
            i = int((1.42 - heat) / 1.0 * len(hot))
            i = max(0, min(len(hot) - 1, i + (1 if rim else 0)))
            px[(x, y)] = hot[i]
        else:
            lit_ = -(nx * 0.62 + ny * 0.78) + 0.5 * wob
            k = 2 + (1 if lit_ > 0.12 else 0) + (1 if lit_ > 0.52 else 0) - (1 if lit_ < -0.42 else 0)
            if rim:
                k = 1 if nx + ny < -0.4 else 0
            px[(x, y)] = smoke[max(0, min(len(smoke) - 1, k))]
    return px


SHARD = ([".0110", "03421", "0554.", ".05.."], ["..00.", ".0331", "04450", "5..40"], ["0110.", ".4430", "..541", "...50"], ["05.0", "0541", "0432", ".010"])
STAR = (["Y"], [".Y.", "YWY", ".Y."], ["..Y..", "..Y..", "YYWYY", "..Y..", "..Y.."])


def scatter(px, size, t, seed, count, reach, gravity, rows, key, rise=0.0):
    """Little things thrown out of the burst on ballistic paths; `rows(i, t)` gives each one's look."""
    c = size / 2.0
    for i in range(count):
        a = 2 * math.pi * (i + 0.6 * noise(i * 7.7, 2.3, seed)) / count
        v = reach * (0.72 + 0.5 * noise(i * 3.3, 8.1, seed))
        x = c + math.cos(a) * v * (1 - (1 - t) ** 1.8)
        y = c + math.sin(a) * v * (1 - (1 - t) ** 1.8) + gravity * t * t - rise * t
        look = rows(i, t)
        if not look:
            continue
        x0, y0 = int(round(x - len(look[0]) / 2)), int(round(y - len(look) / 2))
        for dy, row in enumerate(look):
            for dx, ch in enumerate(row):
                if ch in key and 0 <= x0 + dx < size and 0 <= y0 + dy < size:
                    px[(x0 + dx, y0 + dy)] = key[ch]


BLAST, BLAST_R, BLAST_FRAMES = 68, 27.5, 10                     # its fire reaches 22 art px (44 game px) from the middle
PUFF, PUFF_R, PUFF_FRAMES = 56, 21.0, 10


def blast(k):
    t = (k + 0.35) / BLAST_FRAMES
    px = cloud(BLAST, BLAST_R, t, 11, HOT, 1.55, ROBE[1:5], rise=3.0)
    key = {str(i): ORANGE[i] for i in range(7)}
    if 1 < k < 9:
        scatter(px, BLAST, t, 3, 9, 28.0, 11.0, lambda i, u: SHARD[(i + int(u * 9)) % 4], key)
        scatter(px, BLAST, t, 5, 13, 31.0, 4.0, lambda i, u: STAR[0] if (i + k) % 3 else STAR[1], {"Y": LIT[1], "W": LIT[0]})
    return px


def puff(k):
    t = (k + 0.35) / PUFF_FRAMES
    px = cloud(PUFF, PUFF_R, t, 29, MAGIC, 1.75, ROBE[1:6], rise=5.0, puffs=9, torn=0.7)
    gold = {"Y": LIT[1], "W": (255, 250, 222)}
    fel = {"Y": FROG[6], "W": FROG[7]}
    if k > 0:
        scatter(px, PUFF, t, 17, 8, 24.0, -2.0, lambda i, u: STAR[(2 if u < 0.45 else 1) if (i + k) % 2 else 0], gold)
        scatter(px, PUFF, t, 23, 7, 19.0, 3.0, lambda i, u: STAR[1 if (i + k) % 3 else 0], fel)
    return px


def cell(px, w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            img.putpixel((x, y), tuple(c) + (255,))
    return img


# what is left of her, and her quest's icon ---------------------------------------------------------------------------------------

def hat_parts(hx=0, hy=0, tx=0, ty=0):
    """The hat over a head moved by (hx, hy), its tip by (tx, ty): the brim, the bent crown cut off at the brim, the band."""
    axis = curve((-11.0 + hx, -18.0 + hy), (-10.6 + hx, -24.0 + hy), (-4.8 + tx, -26.4 + ty)) \
        + curve((-4.8 + tx, -26.4 + ty), (-0.8 + tx, -27.6 + ty), (0.8 + tx, -24.0 + ty), 5)[1:]
    n = len(axis)
    brim = curve((-20.0 + hx, -16.4 + hy), (-11 + hx, -20.4 + hy), (-1.4 + hx, -15.8 + hy), 12)
    m = len(brim)
    creases = [[(-14.0 + hx, -22.8 + hy), (-10.7 + hx, -21.8 + hy), (-7.6 + hx, -23.2 + hy)],
               [(-10.8 + hx, -25.8 + hy), (-8.4 + hx, -24.4 + hy), (-6.0 + hx, -24.8 + hy)]]
    crown = Cut(Tube(axis, [lerp(4.4, 0.8, (k / (n - 1)) ** 0.85) for k in range(n)]), (-20 + hx, -17.4 + hy), (0 + hx, -17.0 + hy))
    return [Part("brim", Tube(brim, [lerp(0.8, 1.5, math.sin(math.pi * k / (m - 1))) for k in range(m)]), ROBE, 2, lo=1, hi=5, gain=1.05),
            Part("cone", crown, ROBE, 1, lo=1, hi=6, lines=creases),
            Part("band", Tube([(-15.4 + hx, -19.6 + hy), (-11 + hx, -20.6 + hy), (-6.6 + hx, -19.2 + hy)], [1.2] * 3), AMY, 1.5, lo=2, hi=4)]


BUCKLE = ["GGGg", "G00g", "G00g", "gggd"]
BUCKLE_KEY = {"G": GILT[8], "g": GILT[5], "d": GILT[3], "0": ROBE[0]}


def cape_parts(phase, bx=0, by=0):
    """Its magenta lining behind, the violet outside in front, both held at her shoulders."""
    place = Frame(-2.5 + bx, -7.8 + by, 0.08)
    return [Part("lining", Flow(15.5, [-1.2, -3.2, -5.6, -6.2], [2.6, 4.2, 5.0, 5.0], 2.2, 0.85, phase - 0.06, 1.5,
                                [(0.12, 2), (0.4, 0), (0.7, 1)]), AMY, 0, place, lo=1, hi=3),
            Part("cape", Flow(16.5, [-0.6, -1.7, -3.3, -3.8], [3.4, 5.2, 6.4, 5.9], 2.2, 0.85, phase, 1.8,
                              [(0.10, 1), (0.36, 4), (0.60, 0), (0.86, 4)], tip=1.0), ROBE, 1, place, lo=1, hi=5, gain=1.1, ambient=0.1,
                 lines=[[(4, 0.9), (10, 0.2), (15, 0.5)], [(3, 2.6), (8, 3.4), (13, 3.2)]])]


TWIG_ENDS = [(0.08, -1), (0.24, 2.6), (0.42, 0), (0.6, 3.4), (0.78, 1), (0.94, 1.6)]


def broom_parts(phase, handle=True, brush=True):
    """The besom: a crooked handle; a gold ring, red twine and frayed twigs."""
    line = curve((-20.5, -4.8), (-12.5, 0.6), (8, 0.8), 14)
    parts = []
    if handle:
        parts.append(Part("handle", Tube(line if brush else line[:7], [1.4] * (len(line) if brush else 7)), OAK, 0, lo=1, hi=5, gain=1.2))
    if brush:
        parts += [Part("twigs", Flow(10.5, [-1.2, -3.2, -4.6, -4.0], [1.8, 3.8, 5.0, 4.4], 0.5, 0.8, phase, 3.8, TWIG_ENDS, fold_gain=1.5, tip=1.0),
                       HIDE, 1, Frame(9.4, 0.8, 0.07), lo=1, hi=6, ambient=0.1),
                  Part("twine", Tube([(10.7, -1.3), (10.3, 2.7)], [0.9, 0.9]), CRIM, 2, lo=2, hi=4),
                  Part("ring", Tube([(8.5, -1.1), (8.1, 2.4)], [1.1, 1.1]), GILT, 3, lo=2, hi=8)]
    return parts


def cropped(sprite):
    img = sprite.image()
    return img.crop(img.getbbox())


def gores():
    hat, cape, front, brush, boot, gourd = (Sprite() for _ in range(6))
    hat.parts(hat_parts())
    hat.stamp(BUCKLE, BUCKLE_KEY, -13, -22)
    cape.parts(cape_parts(0.3))
    front.parts(broom_parts(0.0, brush=False))
    front.dot(-18, -4, OAK[1])
    brush.parts(broom_parts(0.0, handle=False))
    boot.stamp(BOOT, BOOT_KEY, 0, 0)
    gourd.stamp(GOURD, GOURD_KEY, 0, 0)
    return {"Hat": cropped(hat), "Cape": cropped(cape), "Handle": cropped(front), "Brush": cropped(brush), "Boot": cropped(boot), "Gourd": cropped(gourd)}


ICON = [
    "................",
    ".......vVVVv....",
    "......vVVuuvv...",
    ".....vVVuu..vv..",
    ".....vVVuu......",
    "....vVVVuuv.....",
    "....mGGdmmv.....",
    "vvVVVGGdVVuuvv..",
    ".vvvvvvvvvvvvv..",
    "...fYkfFfoOOo...",
    "..fFFfFFfOOoOO..",
    ".fFffFFffoOOoOo.",
    ".f.fktktfOoOOo..",
    "..fFfkkffoOo.o..",
    "..fFFFff.o......",
    "...fff..........",
]


def icon():
    """Her head under the hat, before the full moon (16 x 16 art px: the research tree's icons are 32 px)."""
    px = {}
    for y in range(16):
        for x in range(16):
            r = math.hypot(x - 9.0, y - 6.5)
            if r <= 6.9:
                px[(x, y)] = IVORY[5 if x + y < 11 else 4] if r < 6.0 else IVORY[3 if x + y < 17 else 2]
    for x, y in ((12, 4), (13, 5), (12, 5), (4, 3), (11, 12)):
        if (x, y) in px:
            px[(x, y)] = IVORY[3]
    key = {"v": ROBE[1], "V": ROBE[4], "u": ROBE[2], "m": AMY[3], "G": GILT[8], "d": GILT[4], "f": FROG[1], "F": FROG[5], "Y": LIT[0],
           "k": ROBE[0], "t": IVORY[5], "o": COP[1], "O": EMB[2]}
    for y, row in enumerate(ICON):
        for x, ch in enumerate(row):
            if ch in key:
                px[(x, y)] = key[ch]
    return cell(px, 16, 16)


RIG = """// <auto-generated> by art/secrets/make_witch_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Secrets.Witch
{
	/// <summary>The mocking witch's grid sheets (game px, facing left): her far, middle and near planes and what glows, equal cells in
	/// columns with 2 px beside and under each; the origin is her hitbox's bottom centre, under her boots. The points are from the origin,
	/// facing left (mirror X when she faces right).</summary>
	public static class MockingWitchRigData
	{
		public const int CellWidth = %(cw)d, CellHeight = %(ch)d, OriginX = %(ox)d, OriginY = %(oy)d, Columns = %(cols)d, Frames = %(frames)d;
		public const int %(seq)s;
		/// <summary>The throw's frame with the pumpkin held behind her hat (the warning), the one that lets it go, and the pumpkin's middle
		/// in both.</summary>
		public const int HoldFrame = %(hold)d, HeldX = %(heldx)d, HeldY = %(heldy)d, ReleaseFrame = %(release)d, ReleaseX = %(relx)d, ReleaseY = %(rely)d;
		/// <summary>The lantern (her light) and the ends of the twigs (her sparkles).</summary>
		public const int LanternX = %(lampx)d, LanternY = %(lampy)d, BrushX = %(brushx)d, BrushY = %(brushy)d;
		/// <summary>The thrown pumpkin's spin (one cell a heading, clockwise from upright), its blast (its fire reaches BlastReach) and her
		/// puff: square cells, one column, 2 px under each.</summary>
		public const int PumpkinCell = %(pc)d, PumpkinFrames = %(pf)d;
		public const int BlastCell = %(bc)d, BlastFrames = %(bf)d, BlastReach = 44;
		public const int PuffCell = %(uc)d, PuffFrames = %(uf)d;
	}
}
"""
MOST = 48                                       # colours a detailed sprite may use (D4 rule 5)
BODY, SOLES = -4, 12                            # the hitbox's middle and bottom edge, from her seat


def settle(planes, keep=()):
    """One palette for every frame: the colours that show least go to their nearest neighbour in it until `MOST` are left."""
    count = {}
    for sp in planes:
        for c in sp.px.values():
            count[c] = count.get(c, 0) + 1

    def far(a, b):                                                   # "redmean", close to how different two colours look
        m = (a[0] + b[0]) / 2
        return (2 + m / 256) * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + (2 + (255 - m) / 256) * (a[2] - b[2]) ** 2
    to = {c: c for c in count}
    while len(count) > MOST:
        _, c, d = min((n * far(c, d), c, d) for c, n in count.items() if c not in keep for d in count if d != c)
        count[d] += count.pop(c)
        for k, v in to.items():
            if v == c:
                to[k] = d
    for sp in planes:
        sp.px = {q: to[c] for q, c in sp.px.items()}
        sp.glow = {q: to.get(c, c) for q, c in sp.glow.items()}


COLUMNS = 2                                     # 24 cells of 94 px in one column would pass the 2048 px a texture may have
KEPT = LIT + (STEEL[2], STEEL[3], STEEL[4], STEEL[6], CRIM[2], CRIM[3]) + tuple(HAIR[2:])   # small but telling: what glows, her boots, her tongue, the twine, her hair


def grid(cells):
    """The cells left to right, then down, 1 art px beside and under each (DepthLayers.DrawCell)."""
    rows = (len(cells) + COLUMNS - 1) // COLUMNS
    out = Image.new("RGBA", ((W + 1) * COLUMNS, (H + 1) * rows), (0, 0, 0, 0))
    for k, im in enumerate(cells):
        out.paste(im, (k % COLUMNS * (W + 1), k // COLUMNS * (H + 1)))
    return out


def write_rig():
    seq, at = [], 0
    for name, n, _ in SEQUENCES:
        seq.append("%s = %d, %sFrames = %d" % (name, at, name, n))
        at += n

    def spot(x, y):                                                  # a point from her seat, from the origin in game px
        return int(round((x - BODY) * 2)), int(round((y - SOLES) * 2))
    hold, let = THROW[HOLD][2], THROW[RELEASE][1]
    heldx, heldy = spot(hold[0] + 9, hold[1] + 9.4)
    relx, rely = spot(let[1] - 2, let[2] + 1)
    lampx, lampy = spot(-19.5, 1.5)
    brushx, brushy = spot(20, 2)
    text = RIG % dict(cw=W * 2, ch=H * 2, ox=int((OX + BODY) * 2), oy=int((OY + SOLES) * 2), cols=COLUMNS, frames=at, seq=", ".join(seq),
                      hold=HOLD, release=RELEASE, heldx=heldx, heldy=heldy, relx=relx, rely=rely, lampx=lampx, lampy=lampy, brushx=brushx,
                      brushy=brushy, pc=PW * 2, pf=SPIN, bc=BLAST * 2, bf=BLAST_FRAMES, uc=PUFF * 2, uf=PUFF_FRAMES)
    path = OUT + "MockingWitchRigData.cs"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="a sheet of frames instead of the game's files")
    ap.add_argument("--scale", type=int, default=5)
    ap.add_argument("--range", default="0-23")
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    if args.preview:
        a, b = (int(v) for v in args.range.split("-"))
        fr = frames(jobs=args.jobs)
        settle([sp for rig in fr for sp in rig], keep=KEPT)
        fr = fr[a:b + 1]
        s = args.scale
        cols = max(1, min(len(fr), 1560 // (W * s + 6)))
        rows = (len(fr) + cols - 1) // cols
        out = Image.new("RGBA", (cols * (W * s + 6), rows * (H * s + 6)), (24, 28, 58, 255))
        for k, rig in enumerate(fr):
            im = flat(rig).resize((W * s, H * s), Image.NEAREST)
            out.alpha_composite(im, (k % cols * (W * s + 6), k // cols * (H * s + 6)))
        out.save(args.preview)
        return
    fr = frames(jobs=args.jobs)
    settle([sp for rig in fr for sp in rig], keep=KEPT)
    for plane, name in enumerate(("_Far", "", "_Near")):
        export(grid([rig[plane].image() for rig in fr]), OUT + "MockingWitch%s.png" % name)
    glows = []
    for far, mid, near in fr:                                        # what glows on a plane, unless a nearer one covers it
        g = dict(mid.glow)
        for q in near.px:
            g.pop(q, None)
        g.update(near.glow)
        glows.append(cell(g, W, H))
    export(grid(glows), OUT + "MockingWitch_Glow.png")
    spin = [pumpkin(k) for k in range(SPIN)]
    export(sheet([cell(px, PW, PH) for px, _ in spin]), OUT + "WitchPumpkin.png")
    export(sheet([cell(glow, PW, PH) for _, glow in spin]), OUT + "WitchPumpkin_Glow.png")
    export(sheet([cell(blast(k), BLAST, BLAST) for k in range(BLAST_FRAMES)]), OUT + "WitchPumpkinBlast.png")
    export(sheet([cell(puff(k), PUFF, PUFF) for k in range(PUFF_FRAMES)]), OUT + "WitchPuff.png")
    for name, img in gores().items():
        export(img, OUT + "Gores/MockingWitch_Gore%s.png" % name)
    export(icon(), OUT + "MockingWitchIcon.png")
    write_rig()


if __name__ == "__main__":
    main()
