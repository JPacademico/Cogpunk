"""Source for the Crystal Lizard and the Tearstone (D4). Run from the repo root (about 15 s):

    python -P art/underground/make_crystal_lizard_art.py [--preview FILE] [--no-export]

2026-11-25 (user: "add a new enemy that can spawn on the underground called "cristal lizard" its a small rare underground enemy that runs from the
player when takes damage or comes close and if not killed in 5 seconds it dugs away and despawns"); its crystals the gem it drops and its tail let
go since 2026-11-26; "a bit" smaller since 0.28.0. Those versions are in art/underground/previous/.

Redrawn in 0.70.0 (user: "improve the design of the crystal lizards"), as big as it was (78 px from snout to tail, 0.28.0's
76): a cave gecko. A flat wedge of a head with a lipped mouth,
a brow over a big eye, a pale throat; a low body with a flank stripe of scales, elbows and knees out to the sides, toes spread on the rock; a long
tail with rings. Out of its back grow cut crystals: six-sided columns with three facets seen and a point each, one tall in the middle, smaller
ones leaning away from it towards the head and down the tail. The gem colours its eye and the flecks along its flank too. It breathes, flicks its
tongue and blinks; startled it rears up on its forelegs; it runs in a real scuttle, the back swinging and the tail whipping after it; it digs
itself in nose first, earth flying.

Sculpted at 4 x 4 samples a pixel (art/templates/sculpt.py, inked), what must read at this size (eye, mouth, toes, crystals) set by hand on top.
Two planes: far (the far legs) and middle; the glow sheet holds the crystals' lit facets, the flecks and the eye.

Outputs (Content/Underground/): NPCs/CrystalLizard.png (16 columns: gem k with its tail in column k, without it in column 8 + k), _Far.png (the far
legs: one column), _Glow.png (8 columns, one per gem), NPCs/CrystalLizardRigData.cs, Gores/CrystalLizard_Tail.png, Items/Tearstone.png (a silver
ring with a tear of the first version's teal crystal, unchanged).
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
from sculpt import Ell, Frame, Part, Poly, Tube, render  # noqa: E402
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402
from pixkit import Pix  # noqa: E402

OUT = "Content/Underground/"
IV, DN, STM, ST = RAMP["ivory"], RAMP["denim"], RAMP["steam"], RAMP["steel"]
CRYSTAL = ((10, 47, 71), (8, 100, 114), (11, 135, 137), (12, 176, 161), (67, 221, 248), STM[1], STM[2])      # the Tearstone's teal
GT, CP, EM, CR, AM, GH, EB, BR = (RAMP["gilt"], RAMP["copper"], RAMP["emerald"], RAMP["crimson"], RAMP["amethyst"], RAMP["ghost"], RAMP["ember"], RAMP["brass"])
# The gems it can grow (and drop), in the C#'s order (CrystalLizard.GemItems): seven steps each, darkest first
GEMS = (
    ("Amethyst", (AM[0], AM[1], AM[2], AM[3], AM[4], AM[5], STM[2])),
    ("Topaz", (GT[1], GT[3], GT[5], GT[6], GT[7], GT[8], GT[9])),
    ("Sapphire", ((7, 11, 28), DN[1], DN[2], (36, 80, 141), (74, 136, 244), (92, 172, 237), STM[2])),
    ("Emerald", (EM[0], EM[1], EM[2], EM[3], EM[4], EM[5], EM[6])),
    ("Ruby", (CR[0], CR[1], CR[2], CR[3], CR[4], CR[5], STM[2])),
    ("Diamond", (ST[1], ST[3], ST[5], ST[7], ST[8], STM[2], STM[3])),
    ("Amber", (CP[0], CP[1], EB[1], EB[2], EB[3], BR[5], GT[9])),
    ("Jade", (GH[0], GH[1], GH[2], GH[3], GH[4], GH[5], STM[2])),
)
SKIN = [(15, 17, 29), (34, 42, 78), (51, 62, 101), (72, 91, 124), (98, 124, 150), (126, 152, 181), (178, 192, 210)]      # slate: Maul 0, Wolf 1-6
PALE = [(15, 17, 29), IV[1], IV[2], IV[3], IV[4], IV[5]]
W, H, OX, OY = 52, 26, 23, 24
TAIL_W, TAIL_H, TAIL_OX, TAIL_OY = 26, 10, 2, 7                       # the dropped tail's cell (art px) and its base point


class Pose:
    """One frame, art px and degrees, facing left. body: its middle's offset; pitch: nose down; head: its offset, nod: its snout up; feet: how far
    each is from its rest and how high (near front, near hind, far front, far hind); tail: (the way it leaves the body, degrees up; how it curls on;
    its wave's phase, None: still); tongue: 0-2; eye: 0 shut, 1 open, 2 wide; dig: 0-1, how deep; dirt: the clods' step or None."""

    def __init__(self, name, body=(0, 0), pitch=0.0, head=(0, 0), nod=0.0, feet=((0, 0), (0, 0), (0, 0), (0, 0)), tail=(-9.0, 14.0, None), tongue=0, eye=1, dig=0.0, dirt=None):
        self.__dict__.update(locals())
        del self.__dict__["self"]


REST = (-8.4, 4.6, -4.8, 8.2)                                         # the feet at rest: near front, near hind, far front, far hind
RUN = 8


def scuttle(k):
    """Four feet for step k of the run: diagonal pairs, 2.5 px a frame while they push."""
    out = []
    for off in (0, 4, 4, 0):
        i = (k + off) % RUN
        out.append(((-3.7 + 2.5 * i, 0) if i < 4 else ((1.9, -1.3, -4.0, -4.7)[i - 4], (1.3, 2.4, 2.2, 1.0)[i - 4])))
    return tuple(out)


FRAMES = (
    [Pose("Idle0"), Pose("Idle1", body=(0, -1), head=(0, 1)), Pose("Idle2", body=(0, -1), tongue=1), Pose("Idle3", body=(0, -1), tongue=2, tail=(-9.0, 26.0, None)),
     Pose("Idle4", head=(0, -1), tail=(-9.0, 26.0, None)), Pose("Idle5", eye=0)]
    + [Pose("Alert0", body=(0, -1), pitch=-7, head=(0, -1), nod=8, eye=2, tail=(-14.0, 26.0, None)), Pose("Alert1", body=(1, -2), pitch=-13, head=(1, -2), nod=14, eye=2, tail=(-14.0, 44.0, None))]
    + [Pose("Run%d" % k, body=(0, -1 if k % 4 in (1, 2) else 0), pitch=(2, 0, -3, -1)[k % 4], head=(-1, 1 if k % 4 == 2 else 0), nod=4, feet=scuttle(k), eye=2, tail=(4.0, 0.0, 2 * math.pi * k / RUN))
       for k in range(RUN)]
    + [Pose("Dig%d" % k, body=(0, (0, 1, 1, 2, 2, 2)[k]), pitch=(10, 18, 24, 27, 30, 30)[k], head=(1, 1), nod=-(8, 16, 22, 26, 28, 28)[k], dig=(k + 1) / 6.0, eye=0 if k > 2 else 1, dirt=k,
            feet=((-2 + 3 * (k % 2), 1.5 * (k % 2)), (0, 0), (1 - 3 * (k % 2), 1.5 * ((k + 1) % 2)), (1, 0)), tail=(12.0 + 4 * k, 20.0, 1.4 * k)) for k in range(6)]
)
INDEX = {p.name: k for k, p in enumerate(FRAMES)}
RUNS = (("Idle", 6), ("Alert", 2), ("Run", RUN), ("Dig", 6))


def bones(p):
    B = Frame(p.body[0], -5.0 + p.body[1], math.radians(-p.pitch))
    nx, ny = B.to_world(-6.4, -0.7)
    H = Frame(nx + p.head[0], ny + p.head[1], math.radians(p.nod - p.pitch * 0.5) if p.dig <= 0 else math.radians(p.nod))
    return B, H, B.to_world(6.1, -0.1)


def tail_line(root, p, n=8, step=1.75):
    """The tail's middle: out of the body, down to the rock and along it, waving in the run."""
    lean, curl, phase = p.tail
    pts = [root]
    for k in range(1, n + 1):
        a = math.radians(lean + curl * k / n)
        if phase is not None:
            a += 0.42 * math.sin(phase - k * 0.8) * (0.3 + 0.7 * k / n)
        x, y = pts[-1]
        pts.append((x + math.cos(a) * step, min(-0.9, y - math.sin(a) * step)))
    return pts


TAIL_R = [1.9, 1.75, 1.6, 1.4, 1.2, 1.05, 0.95, 0.8, 0.7]

# the head, facing left, its joint to the neck at (HX, HY): digits: the skin's steps, p q: the pale jaw, E e W: the eye, k: dark
HEAD = (
    "....465.....",
    "..45kkk54...",
    ".465EWk554..",
    "4555EEek5443",
    "5k5555554432",
    "kkkkmm544332",
    ".rrppqkk432.",
    "...qppqq2...",
)
# r: the lip's lit edge, m: the corner of its mouth
SHUT = {(4, 2): "5", (5, 2): "5", (6, 2): "5", (4, 3): "k", (5, 3): "k", (6, 3): "k", (7, 3): "5", (4, 1): "5", (5, 1): "5", (6, 1): "5"}
WIDE = {(6, 2): "E", (7, 2): "k", (1, 4): "5"}
HX, HY = 9.7, 4.6


def limb(hip, foot, lift, z, name, lo, hi, side, plane="mid"):
    """A lizard's leg: out to the side and down to its foot."""
    fx, fy = foot, -1.0 - lift
    kx, ky = (hip[0] + fx) / 2 + side * 1.7, hip[1] + 0.34 * (fy - hip[1])
    return Part(name, Tube([hip, (kx, ky), (fx + 0.6, fy)], [1.65, 1.25, 0.9]), SKIN, z, lo=lo, hi=hi, dither=0.0, plane=plane, outline=False)


def parts(p, with_tail):
    B, HF, root = bones(p)
    feet = [(REST[k] + p.feet[k][0], p.feet[k][1]) for k in range(4)]
    out = [limb(B.to_world(-3.0, 1.3), feet[2][0], feet[2][1], 0.0, "legff", 1, 3, -1, "far"), limb(B.to_world(4.9, 1.1), feet[3][0], feet[3][1], 0.0, "legfh", 1, 3, 1, "far")]
    soft = dict(gain=1.0, ambient=0.06, dither=0.0, outline=False)
    if with_tail:
        out.append(Part("tail", Tube([B.to_world(3.5, -0.2)] + tail_line(root, p), [2.3] + TAIL_R), SKIN, 1.0, lo=2, hi=5, **soft))
    out.append(Part("body", Tube([(-7.3, -0.9), (-2.6, -0.7), (2.3, -0.8), (5.9, -0.2)], [2.2, 3.5, 3.5, 2.3]), SKIN, 2.0, B, lo=2, hi=5, **soft))
    out.append(Part("belly", Tube([(-6.2, 0.9), (-2.1, 2.5), (2.6, 2.4), (5.7, 1.4)], [0.75, 0.9, 0.85, 0.55]), PALE, 2.1, B, lo=2, hi=4, gain=0.9, dither=0.0, outline=False))
    out.append(limb(B.to_world(-4.0, 0.5), feet[0][0], feet[0][1], 3.4, "legnf", 3, 5, -1))
    out.append(limb(B.to_world(3.6, 0.4), feet[1][0], feet[1][1], 3.4, "legnh", 3, 5, 1))
    return out, B, HF, root


# the crystals: (where on the back; lean, degrees to the right; length; width), drawn in this order, the tall one in front of all
SHARDS = ((-5.8, -2.1, -48, 4.2, 2.1), (6.0, -1.8, 46, 4.4, 2.1), (-3.4, -2.8, -25, 7.4, 2.8), (3.6, -2.8, 24, 7.0, 2.8), (0.1, -3.0, 1, 9.4, 3.7))
TAIL_SHARDS = ((5, 30, 2.6, 1.7), (3, 26, 3.3, 1.8))


def crystal(cv, foot, lean, length, width, gem, lit):
    """A six-sided column with a point, seen on an edge: three facets (the left one catching the light, the right one in shadow), a dark line round
    it, darker where it grows out of the skin, a glint under its point."""
    a = math.radians(lean)
    ux, uy = math.sin(a), -math.cos(a)                         # along it
    ex, ey = math.cos(a), math.sin(a)                           # across it, to the right
    half, neck = width / 2, length - width * 1.3
    body = {}
    r = int(length + width) + 2
    for y in range(int(foot[1]) - r, int(foot[1]) + r):
        for x in range(int(foot[0]) - r, int(foot[0]) + r):
            votes = {}
            for j in range(4):
                for i in range(4):
                    dx, dy = x + (i + 0.5) / 4 - foot[0], y + (j + 0.5) / 4 - foot[1]
                    s, w = dx * ux + dy * uy, dx * ex + dy * ey
                    if s < -0.6 or s > length:
                        continue
                    room = half if s < neck else half * (1 - (s - neck) / (length - neck))
                    if abs(w) > room:
                        continue
                    f = w / half
                    c = 5 if f < -0.30 else 4 if f < 0.34 else 2
                    if s > neck and c > 2:
                        c = 5 if c == 4 else 6 if f < -0.1 and width > 3.5 else 5
                    if s < length * 0.24:
                        c -= 1
                    votes[c] = votes.get(c, 0) + 1
            if sum(votes.values()) >= 8:
                body[(x, y)] = max(votes, key=lambda c: (votes[c], c))
    for (x, y) in body:
        for dx, dy in ((1, 0), (-1, 0), (0, -1)):
            q = (x + dx, y + dy)
            if q not in body:
                cv[q] = gem[0]
                lit.discard(q)
    for q, c in body.items():
        cv[q] = gem[c]
        if c >= 4:
            lit.add(q)
        else:
            lit.discard(q)
    if width > 3:                                              # the glint
        q = int(math.floor(foot[0] + ux * neck - ex * half * 0.45)), int(math.floor(foot[1] + uy * neck - ey * half * 0.45))
        if q in body:
            cv[q] = gem[6]
            lit.add(q)


def head_pixels(p, gem, HF):
    """The head's map turned with the neck: each pixel takes the letter that covers most of it."""
    rows = [list(r) for r in HEAD]
    for (x, y), ch in (SHUT if not p.eye else WIDE if p.eye > 1 else {}).items():
        rows[y][x] = ch
    key = {**{str(i): SKIN[i] for i in range(7)}, "k": SKIN[0], "p": PALE[4], "q": PALE[3], "r": PALE[5], "m": CR[1], "E": gem[5], "e": gem[4], "W": STM[2]}
    out, eyes = {}, set()
    n = 5
    for y in range(-12, 12):
        for x in range(-18, 8):
            wx, wy = int(math.floor(HF.x)) + x, int(math.floor(HF.y)) + y
            votes = {}
            for j in range(n):
                for i in range(n):
                    lx, ly = HF.to_local(wx + (i + 0.5) / n, wy + (j + 0.5) / n)
                    gx, gy = int(math.floor(lx + HX)), int(math.floor(ly + HY))
                    ch = rows[gy][gx] if 0 <= gy < len(rows) and 0 <= gx < len(rows[0]) else "."
                    votes[ch] = votes.get(ch, 0) + 1
            if (n * n - votes.get(".", 0)) * 2 >= n * n:
                votes.pop(".", None)
                ch = max(votes, key=lambda c: (votes[c], c))
                out[(wx + OX, wy + OY)] = key[ch]
                if ch in "EeW":
                    eyes.add((wx + OX, wy + OY))
    return out, eyes


def edge(cv, dark):
    """A dark line round everything drawn."""
    for (x, y) in list(cv):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in cv and q[1] < OY:
                dark[q] = SKIN[0]
    for q in dark:
        cv.setdefault(q, SKIN[0])


def toes(cv, foot, lift, near):
    """The foot flat on the rock, its toes spread forward."""
    x, y = int(math.floor(foot)) + OX, int(math.floor(-lift)) + OY - 1
    if near:
        for dx, c in ((-3, 5), (-2, 4), (-1, 6), (0, 5), (1, 4)):
            cv[(x + dx, y)] = SKIN[c]
    else:
        for dx, c in ((-2, 3), (-1, 2), (0, 3)):
            cv[(x + dx, y)] = SKIN[c]


def frame(job):
    """(far, middle, glow) pixels of a frame, by cell coordinates."""
    p, gem, with_tail = FRAMES[job[0]], GEMS[job[1]][1], job[2]
    ps, B, HF, root = parts(p, with_tail)
    far, _, _ = render([q for q in ps if q.plane == "far"], W, H, OX, OY)
    body = [q for q in ps if q.plane != "far" and not q.name.startswith("leg")]
    mid, _, owner = render(body, W, H, OX, OY)
    lit = set()

    def at(F, x, y):
        wx, wy = F.to_world(x, y)
        return int(math.floor(wx)) + OX, int(math.floor(wy)) + OY
    # the flank: dark scales in a row along the back's edge, flecks of the gem under them; rings round the tail
    for k in range(7):
        for dy in (0, 1) if k % 2 else (0,):
            q = at(B, -5.8 + k * 1.85, -2.0 + dy + abs(k - 3) * 0.25)
            if owner.get(q) == "body":
                mid[q] = SKIN[2]
    for x, y in ((-3.5, 0.5), (0.0, 0.7), (6.1, 0.3)):
        q = at(B, x, y)
        if owner.get(q) == "body":
            mid[q] = gem[4]
            lit.add(q)
    if with_tail:
        line = tail_line(root, p)
        for k in (1, 3, 5, 7):
            (ax, ay), (bx, by) = line[k], line[min(len(line) - 1, k + 1)]
            n = math.hypot(bx - ax, by - ay) or 1.0
            for s in (-2, -1, 0, 1, 2):
                q = int(math.floor(ax - (by - ay) / n * s)) + OX, int(math.floor(ay + (bx - ax) / n * s)) + OY
                if owner.get(q) == "tail" and mid[q] in SKIN:
                    mid[q] = SKIN[max(2, SKIN.index(mid[q]) - 2)]
        edge(mid, {})
        for k, lean, length, width in TAIL_SHARDS:
            x, y = line[k]
            crystal(mid, (x + OX, y - TAIL_R[k] * 0.6 + OY), lean, length, width, gem, lit)
    else:
        edge(mid, {})
    for x, y, lean, length, width in SHARDS:
        wx, wy = B.to_world(x, y)
        crystal(mid, (wx + OX, wy + OY), lean - p.pitch * 1.0, length, width, gem, lit)
    # the head over the neck, then the near legs, each with its own dark line where it lies on the body
    face, eyes = head_pixels(p, gem, HF)
    for (x, y) in face:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in face and (q not in mid or dy > 0 or dx < 0) and q[1] < OY:
                mid[q] = SKIN[0]
                lit.discard(q)
    for q, c in face.items():
        mid[q] = c
        lit.discard(q)
    lit |= eyes
    for k, name in ((1, "legnh"), (0, "legnf")):
        leg, _, _ = render([q for q in ps if q.name == name], W, H, OX, OY)
        toes(leg, REST[k] + p.feet[k][0], p.feet[k][1], True)
        for (x, y) in leg:
            for dx, dy in ((1, 0), (-1, 0), (0, 1)):
                q = (x + dx, y + dy)
                if q not in leg and q[1] < OY:
                    mid[q] = SKIN[1] if q in mid and mid[q] != SKIN[0] else SKIN[0]
                    lit.discard(q)
        for q, c in leg.items():
            mid[q] = c
            lit.discard(q)
    for k in (2, 3):
        toes(far, REST[k] + p.feet[k][0], p.feet[k][1], False)
    edge(far, {})
    if p.tongue:
        q = at(HF, -HX - 0.6, 5.4 - HY)
        for dx in range(p.tongue + 1):
            mid[(q[0] - dx, q[1] + (1 if dx == 2 else 0))] = CR[4 if dx < 2 else 5]
    if p.dirt is not None:
        oak, k = RAMP["oak"], p.dirt
        for i, (dx, dy) in enumerate(((-15, -2), (-18, -4), (-13, -6), (-20, -2), (-17, -8), (-21, -6), (-12, -3))):
            if (i + k) % 3 != 0:
                q = (OX + dx - (k + i) % 2, OY + dy - (k * 2 + i) % 4)
                for j, c in enumerate((q, (q[0] + 1, q[1]), (q[0], q[1] + 1), (q[0] + 1, q[1] + 1))):
                    if c not in mid and c[1] < OY:
                        mid[c] = oak[min(len(oak) - 1, 1 + (i + k) % 3 + (1 if j == 0 else 0))]
    for px in (far, mid):
        for q in [q for q in px if q[1] >= OY]:
            del px[q]
    return far, mid, {q: mid[q] for q in lit if q in mid}


def to_image(px, w=W, h=H):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def grid(images, columns=1):
    """Cells of W x H, 1 px apart (2 in game); image k goes to column k % columns, row k // columns."""
    rows = (len(images) + columns - 1) // columns
    out = Image.new("RGBA", ((W + 1) * columns - 1, (H + 1) * rows), (0, 0, 0, 0))
    for k, im in enumerate(images):
        out.alpha_composite(im, ((k % columns) * (W + 1), (k // columns) * (H + 1)))
    return out


def tail_frames():
    """The dropped tail lying on the ground (its base at TAIL_OX, TAIL_OY), its tip curling up in four steps (the twitch), its cut end raw."""
    out = []
    for c in (0.0, 0.35, 0.7, 1.0):
        pts, a = [(0.0, 0.0)], 0.0
        for k in range(1, 9):
            a = math.radians(-2 + 62 * c * (k / 8) ** 2)
            pts.append((pts[-1][0] + math.cos(a) * 1.75, pts[-1][1] - math.sin(a) * 1.75 + (0.12 if c < 0.1 else 0.0)))
        px, _, owner = render([Part("tail", Tube(pts, TAIL_R), SKIN, 1, lo=2, hi=5, gain=1.05, ambient=0.06, dither=0.0)], TAIL_W, TAIL_H, TAIL_OX, TAIL_OY, inked=True)
        for k in (2, 4, 6):
            for s in (-2, -1, 0, 1, 2):
                q = int(math.floor(pts[k][0])) + TAIL_OX, int(math.floor(pts[k][1])) + TAIL_OY + s
                if px.get(q) in SKIN[2:]:
                    px[q] = SKIN[SKIN.index(px[q]) - 1]
        left = min(x for x, _ in px)
        for (x, y) in list(px):
            if x == left and px[(x, y)] == SKIN[0]:
                px[(x, y)] = CR[1]
            elif x == left + 1 and px[(x, y)] != SKIN[0]:
                px[(x, y)] = CR[3]
        out.append(px)
    return out


def tail_sheet():
    """Two columns (as drawn, and mirrored for a lizard facing right), four rows, each cell followed by 1 px (2 in game: vanilla's
    SpriteFrame padding, which a gore's frame is cut by)."""
    frames = tail_frames()
    sheet = Image.new("RGBA", ((TAIL_W + 1) * 2, (TAIL_H + 1) * len(frames)), (0, 0, 0, 0))
    for k, px in enumerate(frames):
        im = to_image(px, TAIL_W, TAIL_H)
        sheet.alpha_composite(im, (0, k * (TAIL_H + 1)))
        sheet.alpha_composite(im.transpose(Image.FLIP_LEFT_RIGHT), (TAIL_W + 1, k * (TAIL_H + 1)))
    return sheet


def write_rig(path):
    root = bones(FRAMES[0])[2]
    names = ", ".join("%s = %d, %sFrames = %d" % (n, INDEX[n + "0"], n, count) for n, count in RUNS)
    text = """// <auto-generated> by art/underground/make_crystal_lizard_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Underground.NPCs
{
	/// <summary>The Crystal Lizard's grid sheets (game px, facing left): far and middle planes and the glow, equal cells with
	/// 2 px under each; the origin is the ground point under its body. Body*: its hitbox from the origin (head and body,
	/// the tail left out). RunStep: game px a foot slides back per run frame.</summary>
	public static class CrystalLizardRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d;
		public const int %s;
		public const int BodyLeft = %d, BodyRight = %d, BodyTop = %d;
		public const int RunStep = %d;
		/// <summary>The gems (2026-11-26): the middle sheet's column k is gem k with its tail, column GemCount + k without it;
		/// the glow sheet's column k is gem k's.</summary>
		public const int GemCount = %d, MiddleColumns = %d;
		/// <summary>The dropped tail (Gores/CrystalLizard_Tail.png): cells, its base point in the cell, and where it joins the
		/// body, game px from the origin (facing left, the Idle frame).</summary>
		public const int TailCellWidth = %d, TailCellHeight = %d, TailFrames = 4, TailBaseX = %d, TailBaseY = %d;
		public const int TailJoinX = %d, TailJoinY = %d;
	}
}
""" % (W * 2, H * 2, OX * 2, OY * 2, len(FRAMES), names, BOX[0], BOX[1], BOX[2], 5, len(GEMS), 2 * len(GEMS), TAIL_W * 2, TAIL_H * 2, TAIL_OX * 2, TAIL_OY * 2, round(root[0] * 2), round(root[1] * 2))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", path)


BOX = (-32, 20, -20)                                                    # its hitbox, as big as it was (52 x 20): snout to haunch


def tearstone():
    """16 x 16: a silver ring (steel, lit from the top-left) set with a tear-shaped crystal, a glint."""
    p = Pix(16, 16)
    cx, cy, r_out, r_in = 8.0, 10.2, 5.8, 2.7
    for y in range(16):
        for x in range(16):
            d = math.hypot(x + 0.5 - cx, (y + 0.5 - cy) * 1.15)
            if r_in < d <= r_out and y >= 5:
                lit = -((x + 0.5 - cx) + (y + 0.5 - cy)) / (r_out * 1.4)
                p.put(x, y, ST, 6 + round(lit * 2))
    drop = ((7, 1), (8, 1), (7, 2), (8, 2), (6, 3), (7, 3), (8, 3), (9, 3), (6, 4), (7, 4), (8, 4), (9, 4), (5, 5), (6, 5), (7, 5),
            (8, 5), (9, 5), (10, 5), (5, 6), (6, 6), (7, 6), (8, 6), (9, 6), (10, 6), (6, 7), (7, 7), (8, 7), (9, 7))
    for (x, y) in drop:
        lit = -((x - 7.5) * 0.7 + (y - 4.5) * 0.7) / 3.5
        p.put(x, y, CRYSTAL, max(1, min(6, 3 + round(lit * 2.2))))
    for (x, y) in ((5, 7), (10, 7)):
        p.put(x, y, ST, 4)                                             # the claws of the setting
    p.outline()
    p.put(7, 3, STM, 3, lock=True)                                     # the glint
    p.put(6, 5, CRYSTAL, 6, lock=True)
    return p.image()


def all_frames(gems=range(len(GEMS)), tails=(True, False)):
    """{(frame, gem, with its tail): (far, middle, glow)}."""
    jobs = [(k, g, t) for k in range(len(FRAMES)) for g in gems for t in tails]
    with ProcessPoolExecutor() as ex:
        return dict(zip(jobs, ex.map(frame, jobs, chunksize=8)))


def export_all():
    got = all_frames()
    n, g = len(FRAMES), len(GEMS)
    export(grid([to_image(got[(k, 0, True)][0]) for k in range(n)]), OUT + "NPCs/CrystalLizard_Far.png")
    export(grid([to_image(got[(k, j, t)][1]) for k in range(n) for t in (True, False) for j in range(g)], 2 * g), OUT + "NPCs/CrystalLizard.png")
    export(grid([to_image(got[(k, j, False)][2]) for k in range(n) for j in range(g)], g), OUT + "NPCs/CrystalLizard_Glow.png")
    write_rig(OUT + "NPCs/CrystalLizardRigData.cs")
    export(tail_sheet(), OUT + "Gores/CrystalLizard_Tail.png")
    export(tearstone(), OUT + "Items/Tearstone.png")
    return got


def preview(path, got, sc=9, cols=4):
    keys = [k for k in got if k[2]][:len(FRAMES) * 9]
    rows = -(-len(keys) // cols)
    out = Image.new("RGB", (cols * W * sc, rows * H * sc), (70, 74, 92))
    for i, k in enumerate(keys):
        t = Image.new("RGBA", (W, H), (70, 74, 92, 255))
        t.alpha_composite(to_image(got[k][0]))
        t.alpha_composite(to_image(got[k][1]))
        out.paste(t.resize((W * sc, H * sc), Image.NEAREST).convert("RGB"), (i % cols * W * sc, i // cols * H * sc))
    out.save(path)
    print("preview", path, out.size)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = all_frames((1,), (True,)) if a.no_export else export_all()
    if a.preview:
        preview(a.preview, fr)
