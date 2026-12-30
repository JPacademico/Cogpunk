"""The serpent of the Naga Scale armor (D4), 0.83.0 (user: "the next debuff aplyed to the player in nullified restoring 75 health and mana and increasing casting speed for
the next 20 seconds ... Ensure cool look and cool absorption and buff visual effect"). Run from the repo root:

    python -P art/secrets/naga/make_naga_spirit_art.py [--preview FILE]

It rears up behind the wearer, opens its jaws and strikes the debuff out of the air (Strike); swallows it, and winds itself round them, round and round, for as long as the
quickness lasts (Coil, a loop); then it is gone out of its skin, and the pale empty coil crumbles (Shed).
A solid, not a drawing of one: a spine in space (x the way the wearer looks, y down, z towards us), a round body with rows of scales on its back and plates on its belly, a
cobra's neck, a head with two jaws and two eyes, lit from the top-left, sixteen samples a pixel, the one nearest to us takes each. What is before the wearer goes on one sheet,
what is behind them on the other, so it really goes round.

Outputs, Content/Secrets/Nagas/Armor/: NagaSpirit_Front.png, NagaSpirit_Back.png (COLUMNS across), NagaSpiritData.cs (which picture is what, where it bites).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ART, "templates"))
sys.path.insert(0, os.path.join(ART, "bosses", "trashtr0m"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
GH, IV, HI, EM, AE = (R[k] for k in ("ghost", "ivory", "hide", "ember", "aether"))
WHITE = (255, 255, 255)
OUT = "Content/Secrets/Nagas/Armor/"
W, H, CX, CY = 54, 54, 25, 31                                                    # a cell in art px, and the wearer's middle in it
STRIKE, COIL, SHED, COLUMNS = 20, 24, 10, 9
BITE = 11                                                                       # the picture of Strike in which the jaws shut
PREY = (19.0, -9.0, 5.0)                                                        # where the debuff hangs
JOINTS, S = 52, 4
THICK, TURNS, WIDE, HIGH = 2.15, 1.55, 13.0, 25.0


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def through(points, t):
    """A smooth line through points (Catmull-Rom), t 0..1."""
    n = len(points) - 1
    k = min(n - 1, int(t * n))
    u = t * n - k
    p = [points[max(0, min(n, k + i))] for i in (-1, 0, 1, 2)]
    return tuple(0.5 * (2 * p[1][a] + (p[2][a] - p[0][a]) * u + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * u * u
                        + (3 * p[1][a] - p[0][a] - 3 * p[2][a] + p[3][a]) * u ** 3) for a in range(3))


def coil(phase):
    """The spine, tail first: round the wearer from their feet to over their shoulder, the head leading."""
    out = []
    for k in range(JOINTS + 1):
        s = k / JOINTS
        a = math.tau * (phase + TURNS * (s - 1)) + 0.75
        r = WIDE * (0.86 + 0.20 * math.sin(math.pi * s)) - 1.6 * (1 - s) ** 3
        x, z = r * math.cos(a), r * math.sin(a)
        y = 13.0 - HIGH * s + 0.30 * z + 0.7 * math.sin(math.tau * (phase * 2 + s * 1.5))
        out.append((x, y, z))
    return out


ROOT = (-3.0, 5.0, -7.0)                                                         # out of the small of their back
POSES = (                                                                       # when (0..1), how much of it is out, its line from the root to the head, how wide the jaws are
    (0.00, 0.05, (ROOT, (-5, 3, -8), (-7, 0, -8), (-8, -3, -7)), 0.0),
    (0.22, 0.55, (ROOT, (-12, 1, -8), (-14, -10, -6), (-8, -20, -3), (1, -22, 2)), 0.0),
    (0.40, 0.62, (ROOT, (-13, 1, -8), (-17, -10, -6), (-13, -20, -3), (-5, -24, 1), (1, -21, 4)), 1.0),
    (0.52, 0.72, (ROOT, (-11, 0, -8), (-13, -11, -5), (-6, -20, 0), (6, -19, 5), (15.5, -11.5, 6)), 1.0),
    (0.58, 0.74, (ROOT, (-11, 0, -8), (-12, -11, -5), (-5, -19, 0), (7, -18, 5), (17.5, -9.5, 6)), 0.0),
    (0.72, 0.80, (ROOT, (-11, 1, -7), (-12, -9, -5), (-6, -18, 0), (4, -20, 5), (12, -16, 8)), 0.0),
)


def pose(t):
    """Strike at 0..1: between two of the poses; at the end into the first picture of the coil."""
    def line(p):
        out_, pts = p[1], p[2]
        return [ROOT if k / JOINTS < 1 - out_ else through(pts, (k / JOINTS - 1 + out_) / out_) for k in range(JOINTS + 1)]
    last = POSES[-1]
    if t >= last[0]:
        u = ease((t - last[0]) / (1 - last[0]))
        a, b = line(last), coil(0.0)
        return [tuple(lerp(p, q, u) for p, q in zip(i, j)) for i, j in zip(a, b)], lerp(last[1], 1.0, u), 0.0
    for p, q in zip(POSES, POSES[1:]):
        if t <= q[0]:
            u = ease((t - p[0]) / (q[0] - p[0]))
            a, b = line(p), line(q)
            return [tuple(lerp(i, j, u) for i, j in zip(m, n)) for m, n in zip(a, b)], lerp(p[1], q[1], u), lerp(p[3], q[3], u)
    raise ValueError(t)


def norm(v):
    n = math.sqrt(sum(c * c for c in v)) or 1e-6
    return tuple(c / n for c in v)


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def serpent(spine, out_=1.0, jaws=0.0, flow=0.0, lump=None, ramp=GH, belly=GH, eyes=True, keep=None):
    """{(x, y): (z, colour)} of it. `flow`: how far its scales have run along; `lump`: where on it something swallowed is (0..1)."""
    best = {}

    def ball(cx, cy, cz, r, paint):
        for j in range(int((cy - r) * S) - 1, int((cy + r) * S) + 2):
            for i in range(int((cx - r) * S) - 1, int((cx + r) * S) + 2):
                ex, ey = ((i + 0.5) / S - cx) / r, ((j + 0.5) / S - cy) / r
                q = 1 - ex * ex - ey * ey
                if q <= 0:
                    continue
                ez = math.sqrt(q)
                z = cz + ez * r
                if (i, j) not in best or z > best[(i, j)][0]:
                    best[(i, j)] = (z, paint(ex, ey, ez))

    def tone(ex, ey, ez, up=0.0):
        lit = -ex * 0.50 - ey * 0.66 + ez * 0.56 + up
        return max(0, min(5, int(1.5 + lit * 3.6)))
    n = len(spine) - 1
    for k in range(n + 1):
        s = k / n
        if s < 1 - out_ or keep and not keep(s):
            continue
        along = (s - (1 - out_)) / max(1e-6, out_)                               # of what is out: a thin tail, then a body
        a, b = spine[max(0, k - 1)], spine[min(n, k + 1)]
        way = norm(tuple(q - p for p, q in zip(a, b)))
        r = THICK * min(1.0, 0.22 + along * 2.4)
        hood = math.exp(-((s - 0.90) / 0.042) ** 2)
        r *= 1 + 0.78 * hood                                                     # the cobra's neck
        if lump is not None:
            r *= 1 + 0.75 * math.exp(-((s - lump) / 0.035) ** 2)
        down = norm((0.12, 1.0, 0.10))                                            # its belly: down, square to the way it goes
        d = sum(p * q for p, q in zip(down, way))
        down = norm(tuple(p - q * d for p, q in zip(down, way)))
        ring = (s * 46 + flow) % 3.0

        def paint(ex, ey, ez, ring=ring, down=down, hood=hood):
            under = ex * down[0] + ey * down[1] + ez * down[2]
            t = tone(ex, ey, ez)
            if under > 0.34:
                return belly[max(1, min(5, t + 1 - (1 if ring < 1.0 else 0)))]
            if ring < 1.0 and under > -0.6:
                t -= 1                                                           # between two rows of scales
            if hood > 0.5 and abs(under) < 0.25:
                t += 1
            return ramp[max(0, min(5, t))]
        # joints lie closer than half its width, so the balls make a smooth tube
        x, y, z = spine[k]
        ball(CX + x, CY + y, z, r, paint)
        if k < n:
            m = tuple((p + q) / 2 for p, q in zip(spine[k], spine[k + 1]))
            ball(CX + m[0], CY + m[1], m[2], r, paint)
    if keep is None or keep(1.0):
        head = spine[n]
        way = norm(tuple(q - p for p, q in zip(spine[n - 3], head)))
        side = norm(cross(way, (0.0, 1.0, 0.0)))
        up = cross(side, way)
        if up[1] > 0:
            up = tuple(-c for c in up)

        def at(f, u, l=0.0):
            return tuple(h + w * f + p * u + q * l for h, w, p, q in zip(head, way, up, side))
        skull = lambda ex, ey, ez: ramp[max(1, min(5, tone(ex, ey, ez, 0.12)))]      # noqa: E731
        jaw = lambda ex, ey, ez: belly[max(1, min(5, tone(ex, ey, ez, -0.05)))]      # noqa: E731
        for f, r in ((0.8, 3.1), (2.2, 3.0), (3.7, 2.5), (5.1, 1.95), (6.2, 1.4)):
            p = at(f, 0.5 + jaws * f * 0.36)
            ball(CX + p[0], CY + p[1], p[2], r, skull)
        for f, r in ((1.0, 2.2), (2.4, 1.9), (3.8, 1.5), (5.2, 1.1)):
            p = at(f, -1.25 - jaws * f * 0.66)
            ball(CX + p[0], CY + p[1], p[2], r, jaw)
        if jaws > 0.35:
            for l in (-1.0, 1.0):                                                 # fangs
                for g in range(5):
                    p = at(5.2 - g * 0.12, 0.5 + jaws * 1.85 - 1.5 - g * 0.6, l)
                    ball(CX + p[0], CY + p[1], p[2] + 1.2, 0.62, lambda *_: WHITE)
        if eyes:
            for l in (-2.0, 2.0):
                p = at(3.2, 1.5 + jaws * 1.15, l)
                ball(CX + p[0], CY + p[1], p[2] + 0.5, 1.0, lambda *_: EM[3])
    cells = {}
    for (i, j), v in best.items():
        cells.setdefault((i // S, j // S), []).append(v)
    px = {}
    for (x, y), votes in cells.items():
        if len(votes) * 2 < S * S or not (0 <= x < W and 0 <= y < H):
            continue
        votes.sort(key=lambda v: -v[0])
        near = [v for v in votes if v[0] > votes[0][0] - 2.5]
        count = {}
        for _, c in near:
            count[c] = count.get(c, 0) + 1
        px[(x, y)] = (near[len(near) // 2][0], max(count, key=count.get))
    return px


def edged(px, dark):
    """A dark edge where it ends or passes before itself."""
    out = {}
    for (x, y), (z, c) in px.items():
        e = 0
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = px.get((x + i, y + j))
            if q is None and (i, j) in ((1, 0), (0, 1)) or q is not None and q[0] > z + 4.0:
                e += 1
        out[(x, y)] = (z, dark if e and c not in (WHITE, EM[3]) else c)
    return out


def frames():
    out = []
    for k in range(STRIKE):
        t = k / STRIKE
        spine, o, jaws = pose(t)
        lump = lerp(0.95, 0.52, (k - BITE) / (STRIKE - BITE)) if k > BITE else None
        out.append(edged(serpent(spine, o, jaws, flow=-k * 0.5, lump=lump), GH[0]))
    for k in range(COIL):
        out.append(edged(serpent(coil(k / COIL), flow=-(k + STRIKE) * 0.5), GH[0]))
    old = [IV[1], IV[2], IV[3], IV[4], IV[4], IV[5]]
    for k in range(SHED):                                                         # its skin: where the coil stood, and it goes to pieces and falls
        t = (k + 1) / SHED
        whole = serpent([(x * (1 + 0.10 * t), y + 5.0 * t * t, z) for x, y, z in coil(0.0)], flow=-STRIKE * 0.5, ramp=old, belly=old, eyes=False)
        left = {}
        for (x, y), (z, c) in whole.items():
            grain = ((x // 2 * 7349 + y // 2 * 9151) ^ (x // 2 * y // 2 * 31)) % 97 / 97
            if grain > t * 1.08 - 0.10:
                left[(x, y + round(grain * t * 3))] = (z, c)
        out.append(edged(left, IV[0]) if k < 3 else left)
    return out


def sheet(fs, front):
    rows = (len(fs) + COLUMNS - 1) // COLUMNS
    im = Image.new("RGBA", (COLUMNS * (W + 1), rows * (H + 1)))
    for k, px in enumerate(fs):
        for (x, y), (z, c) in px.items():
            if (z >= 0) == front and 0 <= x < W and 0 <= y < H:
                im.putpixel((k % COLUMNS * (W + 1) + x, k // COLUMNS * (H + 1) + y), c + (255,))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    fs = frames()
    front, back = sheet(fs, True), sheet(fs, False)
    if a.preview:
        page = Image.new("RGB", front.size, (52, 58, 78))
        dim = Image.blend(Image.new("RGB", back.size, (52, 58, 78)), back.convert("RGB"), 0.6)
        page.paste(dim, (0, 0), back)
        for k in range(len(fs)):                                                  # a stand-in for the wearer
            x, y = k % COLUMNS * (W + 1) + CX, k // COLUMNS * (H + 1) + CY
            page.paste((96, 88, 120), (x - 5, y - 12, x + 5, y + 12))
        page.paste(front, (0, 0), front)
        page.resize((page.width * 3, page.height * 3), Image.NEAREST).save(a.preview)
        front.resize((front.width * 2, front.height * 2), Image.NEAREST).save(a.preview.replace(".png", "_Front.png"))
        back.resize((back.width * 2, back.height * 2), Image.NEAREST).save(a.preview.replace(".png", "_Back.png"))
        print(page.size)
        return
    export(front, OUT + "NagaSpirit_Front.png")
    export(back, OUT + "NagaSpirit_Back.png")
    with open(OUT + "NagaSpiritData.cs", "w", encoding="utf-8", newline="\n") as out:
        out.write("namespace Cogpunk.Content.Secrets.Nagas.Armor\n{\n\t/// <summary>Written by art/secrets/naga/make_naga_spirit_art.py: the serpent's pictures (px, facing right, from the wearer's middle).</summary>\n"
                  "\tpublic static class NagaSpiritData\n\t{\n"
                  "\t\tpublic const int CellWidth = %d, CellHeight = %d, Columns = %d, OriginX = %d, OriginY = %d;\n" % (W * 2, H * 2, COLUMNS, CX * 2, CY * 2)
                  + "\t\tpublic const int Strike = 0, StrikeFrames = %d, Bite = %d, Coil = %d, CoilFrames = %d, Shed = %d, ShedFrames = %d;\n" % (STRIKE, BITE, STRIKE, COIL, STRIKE + COIL, SHED)
                  + "\t\tpublic const int PreyX = %d, PreyY = %d;\n\t}\n}\n" % (PREY[0] * 2, PREY[1] * 2))
    print("wrote", OUT + "NagaSpiritData.cs")


if __name__ == "__main__":
    main()
