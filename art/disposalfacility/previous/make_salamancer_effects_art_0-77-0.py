"""Source for what the Salamancer's attacks of 0.77.0 are made of (D4). Run from the repo root:

    python -P art/disposalfacility/make_salamancer_effects_art.py [--preview FILE] [--only NAME,...]

Everything in the Fellfire ramp with a white-hot heart, 1x, exported 2x, a 1 px gutter between frames. What is laid on as light (the inside of the bubble, her
shield, the sign, the sun's rays) has no pixels where there is none, so it can be added as it is.
    Projectiles/PlateShard.png      a burning splinter of her plates, flying 24 ways (row 0 to the right, clockwise)
    RadiationBubble.png, _Inside    what she burps: swelling 5, afloat 8 (two columns of 7): its rim and what is in it, and the light it is full of
    BubbleBurst.png                 6 frames of its skin tearing
    ShieldShell.png                 the shell of light round her when her plates are full
    CriticalTrefoil.png             the sign behind her, 6 steps of a third of a turn
    CriticalSun.png                 what gathers over her mouth: six sizes (columns), four frames
    CriticalOrbits.png              the electrons round it, 12 frames, they close on themselves
    CriticalSplit.png               the floor under her, 5 stages
    CriticalPillar.png              a piece of her last light, 8 frames; pieces join end to end, upwards
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("../bosses/trashtr0m", "../templates", "."):
    sys.path.insert(0, os.path.join(HERE, p))
from rig import RAMP  # noqa: E402
from relief import filled, rolling  # noqa: E402
from make_facility_blocks_art import export, noise  # noqa: E402
from make_facility_props_art import Art  # noqa: E402

FELL, STEEL, JADE, IVORY = (RAMP[k] for k in ("fellfire", "steel", "jadestone", "ivory"))
WHITE = IVORY[5]
OUT = "Content/DisposalFacility/Boss/"


# ---- the shard ----------------------------------------------------------------------------------------------------------------------------------------

SHARD = ((9.5, 0.0), (4.6, -2.7), (1.4, -2.0), (-1.6, -3.7), (-3.4, -1.9), (-7.4, -2.4), (-5.4, 0.2), (-8.0, 1.8), (-3.0, 1.9), (-0.8, 3.3), (2.2, 1.9), (5.0, 2.5))


def shard(way):
    """A torn splinter of horn, white hot along its middle, its point ahead; flames off its broken end."""
    a = Art(22, 22)
    t = way / 24 * math.tau
    ca, sa = math.cos(t), math.sin(t)

    def at(u, v):
        return 11 + u * ca - v * sa, 11 + u * sa + v * ca
    for k in range(7):                                        # what burns off it
        u, v = -7.5 - 0.5 * k, (1.6 if k % 2 else -1.4) * (1 - k / 9)
        x, y = at(u, v)
        a.set(int(x), int(y), FELL[4 if k < 3 else 3 if k < 5 else 2])
    body = filled([at(*p) for p in SHARD], 4)
    for (x, y) in body:
        dx, dy = x + 0.5 - 11, y + 0.5 - 11
        u, v = dx * ca + dy * sa, -dx * sa + dy * ca
        d = abs(v) / (0.9 + 0.30 * max(0.0, 9.5 - abs(u)))
        a.set(x, y, WHITE if d < 0.26 and u > -3 else FELL[7] if d < 0.50 else FELL[6] if d < 0.80 else FELL[5])
    for (x, y) in body:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + i, y + j) not in body:
                a.set(x + i, y + j, FELL[2])
    return a


# ---- the bubble ----------------------------------------------------------------------------------------------------------------------------------------

GROWTH = (6.0, 11.0, 15.5, 19.5, 22.0)


def skin_at(r, an, f):
    """How far its skin is out that way: it wobbles as it floats, and comes back to where it began after 8 frames."""
    p = f / 8 * math.tau
    return r * (1 + 0.040 * math.sin(2 * an + p) + 0.026 * math.sin(3 * an - p) + 0.012 * math.sin(5 * an + 2 * p))


def bubble(f):
    """(what is solid of it, the light in it). Frames 0-4 it swells, 5-12 it floats."""
    a, inside = Art(52, 52), Art(52, 52)
    grow = f < len(GROWTH)
    r, k = (GROWTH[f], f) if grow else (23.0, f - len(GROWTH))
    cx, cy = 26, 26 + (0 if grow else round(0.8 * math.sin(k / 8 * math.tau)))
    for y in range(52):
        for x in range(52):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d, an = math.hypot(dx, dy), math.atan2(dy, dx)
            edge = skin_at(r, an, k)
            if d > edge:
                continue
            v, turn = d / edge, math.cos(an + 2.30)            # 1 towards the lamp, top left
            deep = edge - d
            if deep < 1.0:
                a.set(x, y, FELL[4 if turn > 0.1 else 3])
            elif deep < 2.0:
                a.set(x, y, FELL[6 if turn > 0.72 else 5 if turn > 0.1 else 4])
            elif deep < 3.0 and (turn > 0.80 or turn < -0.86):
                a.set(x, y, FELL[7 if turn > 0 else 5])
            swirl = rolling(x / 7.0 + 2.2 * math.cos(k / 8 * math.tau), y / 5.0 + 2.2 * math.sin(k / 8 * math.tau), 4)
            c = 0 if v < 0.42 else 1 if v < 0.70 else 2 if v < 0.88 else 3
            if swirl > 0.62 and v > 0.25:
                c += 1
            inside.set(x, y, FELL[min(4, c)])
    if r > 14:                                                # a glint as on glass
        for i, j in ((0, 0), (1, 0), (2, -1), (3, -1), (0, 1), (-1, 1), (-1, 2), (-2, 3)):
            a.set(int(cx - r * 0.56) + i, int(cy - r * 0.60) + j, WHITE)
        for i, j in ((0, 0), (1, -1), (2, -2)):
            a.set(int(cx + r * 0.52) + i, int(cy + r * 0.58) + j, FELL[6])
    if not grow:                                              # what is in it: clots that go round, and the sign, afloat
        for n in range(5):
            an = (n / 5 + k / 8 / 5) * math.tau
            q = 14.0 + 2.0 * math.sin(n * 2.1)
            x, y = cx + math.cos(an) * q, cy + math.sin(an) * q * 0.86
            size = 1.2 + 0.7 * (n % 3)
            for j in range(-3, 4):
                for i in range(-3, 4):
                    if math.hypot(i, j) <= size:
                        a.set(int(x) + i, int(y) + j, FELL[6 if i + j < -1 else 4 if i + j < 1 else 3])
        bob = (0, 0, 1, 1, 1, 0, 0, 0)[k]
        for y in range(-9, 10):                               # one blade up and two down: the other way it would be a face
            for x in range(-9, 10):
                d, an = math.hypot(x, y), math.atan2(y, x)
                p = ((an + math.pi / 2) / math.tau * 3) % 1.0
                if d < 1.8 or 3.2 < d < 8.6 and min(p, 1 - p) < 0.26:
                    a.set(cx + x, cy + y + bob, FELL[7 if x + y < 1 else 6])
    return a, inside


def burst(f):
    """Its skin torn into strips that fly apart, and what was in it."""
    a = Art(72, 72)
    t = (f + 1) / 6
    if f == 0:                                                # the instant it goes: a flash with torn edges
        rays = [((k + 0.8 * noise(k, 1, 6)) / 13 * math.tau, 24 + 11 * noise(k, 2, 6), 0.10 + 0.10 * noise(k, 3, 6)) for k in range(13)]
        for y in range(72):
            for x in range(72):
                dx, dy = x + 0.5 - 36, y + 0.5 - 36
                d, an = math.hypot(dx, dy), math.atan2(dy, dx)
                far = 19 + 2.5 * math.sin(an * 3 + 1)
                for ra, long, wide in rays:
                    off = abs((an - ra + math.pi) % math.tau - math.pi)
                    if off < wide:
                        far = max(far, long * (1 - 0.5 * off / wide))
                if d < far:
                    q = d / far
                    a.set(x, y, WHITE if q < 0.50 else FELL[7] if q < 0.70 else FELL[6] if q < 0.86 else FELL[5])
        return a
    for s in range(8):
        a0 = (s + 0.55 * noise(s, 2, 6)) / 8 * math.tau
        wide = (0.24 + 0.24 * noise(s, 3, 6)) * (1.20 - t)
        r = 21 + 14 * t * (0.7 + 0.5 * noise(s, 4, 6))
        for n in range(48):
            an = a0 + (n / 47 - 0.5) * 2 * wide
            curl = 7.0 * t * (abs(n / 47 - 0.5) * 2) ** 2
            for j in range(4 if t < 0.5 else 3 if t < 0.8 else 2):
                x, y = 36 + (r + curl - j) * math.cos(an), 36 + (r + curl - j) * math.sin(an)
                a.set(int(x), int(y), FELL[(7, 6, 5, 3)[j] - (0 if t < 0.5 else 1)])
    for s in range(34):                                       # drops
        an = (s + noise(s, 7, 6)) / 34 * math.tau
        r = (8 + 28 * noise(s, 8, 6)) * (0.4 + 0.75 * t)
        size = 1 if t > 0.7 or s % 3 else 2
        x, y = 36 + r * math.cos(an), 36 + r * math.sin(an) + 5 * t * t
        if noise(s, f, 9) > t * 0.9 - 0.25:
            for j in range(size):
                for i in range(size):
                    a.set(int(x) + i, int(y) + j, FELL[6 if t < 0.4 else 5 if t < 0.7 else 4])
    return a


# ---- her shield ----------------------------------------------------------------------------------------------------------------------------------------

def shell():
    """A shell of hexagons round her, broken off at the floor: bright at its rim, and nothing at all before her: her face and her plates must be seen."""
    a = Art(176, 128)
    cx, cy, rx, ry, floor = 88.0, 64.0, 86.0, 62.0, 119
    side = 9.0
    for y in range(floor):
        for x in range(176):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = math.hypot(u, v)
            if d > 1:
                continue
            z = math.sqrt(1 - d * d)
            bulge = 1 + 0.55 * (1 - z)                         # the cells crowd towards the rim, as on a ball
            hx, hy = (x + 0.5 - cx) * bulge, (y + 0.5 - cy) * bulge
            q, r = (math.sqrt(3) / 3 * hx - hy / 3) / side, (2 / 3 * hy) / side
            s = -q - r
            rq, rr, rs = round(q), round(r), round(s)
            dq, dr, ds = abs(rq - q), abs(rr - r), abs(rs - s)
            if dq > dr and dq > ds:
                rq = -rr - rs
            elif dr > ds:
                rr = -rq - rs
            fq, fr = q - rq, r - rr
            edge = max(abs(fq - fr), abs(fq + 2 * fr), abs(2 * fq + fr))       # 1 on the side of its cell
            cell = noise(rq + 50, rr + 50, 3)
            if d > 0.982:
                a.set(x, y, FELL[5 if v < 0.2 else 4])
            elif d > 0.962:
                a.set(x, y, FELL[3])
            elif edge > 0.86 and d > 0.66 + 0.10 * noise(rq + 9, rr + 70, 5):
                a.set(x, y, FELL[3 if d > 0.88 else 2 if d > 0.78 else 1])
            elif d > 0.82 and cell > 0.62:
                a.set(x, y, FELL[1])
            elif d > 0.92:
                a.set(x, y, FELL[0])
    return a


# ---- her last charge -------------------------------------------------------------------------------------------------------------------------------------

def trefoil(f):
    """The sign of what she is, as light, wider than she is tall: three blades, their edges the brightest, in a broken ring."""
    a = Art(164, 164)
    turn = f / 6 * math.tau / 3 - math.pi / 2
    for y in range(164):
        for x in range(164):
            dx, dy = x + 0.5 - 82, y + 0.5 - 82
            d, an = math.hypot(dx, dy), math.atan2(dy, dx)
            p = ((an - turn) / math.tau * 3) % 1.0               # one blade and one gap to each third
            blade = min(p, 1 - p)
            if d < 12:
                a.set(x, y, FELL[4 if d > 10 else 2])
            elif 19 < d < 66 and blade < 0.25:
                near = min((0.25 - blade) / 3 * math.tau * d, d - 19, 66 - d)
                a.set(x, y, FELL[4 if near < 2 else 3 if near < 3 else 2 if (x + y) % 2 or near < 8 else 1])
            elif 72 < d < 80 and p % 0.125 > 0.03:
                a.set(x, y, FELL[4 if d > 78 else 2 if (x + y) % 2 else 1])
    return a


SUNS = (5.0, 9.0, 14.0, 18.5, 23.0, 27.5)


def sun(size, f):
    """A small sun: a white heart, its face boiling, its edge green, tongues thrown off it. (Art px; 64 across with its rays.)"""
    a = Art(64, 64)
    r = SUNS[size]
    p = f / 4 * math.tau
    tongues = []
    for k in range(3 + size):                                 # few, of every length, never twice in one place
        an = (k + 0.9 * noise(k, f + size * 4, 5)) / (3 + size) * math.tau
        long = r * (0.06 + 0.42 * noise(k, f + 10 + size * 4, 5) ** 2) + 1.0
        tongues.append((an, min(long, 31.0 - r), 0.10 + 1.0 / r))
    for y in range(64):
        for x in range(64):
            dx, dy = x + 0.5 - 32, y + 0.5 - 32
            d, an = math.hypot(dx, dy), math.atan2(dy, dx)
            edge = r + 0.6 * math.sin(an * 5 + p) + 0.5 * math.sin(an * 3 - p)
            for ta, long, wide in tongues:
                off = abs((an - ta + math.pi) % math.tau - math.pi)
                if off < wide:
                    edge = max(edge, r + long * (1 - off / wide) ** 1.5)
            if d > edge:
                continue
            boil = rolling(x / 4.2 + math.cos(p) * 1.1, y / 4.2 + math.sin(p) * 1.1, 8) * 0.6 + rolling(x / 2.2 - math.sin(p), y / 2.2 + math.cos(p), 9) * 0.4
            v = d / r + (0.5 - boil) * 0.55
            c = WHITE if v < 0.42 else FELL[7] if v < 0.62 else FELL[6] if v < 0.80 else FELL[5] if v < 0.94 else FELL[4] if v < 1.10 else FELL[3]
            a.set(x, y, c)
    return a


def orbits(f):
    """Three electrons on their rounds, each with its own track and the light it leaves on it; the near half of a track over the far one."""
    a = Art(80, 80)
    for k in range(3):
        tilt = math.radians(60 * k + 14)
        head = (f / 12 + k / 3) * math.tau
        for s in range(240):
            u = s / 240 * math.tau
            behind = (head - u) % math.tau
            x, y = 37 * math.cos(u), 13 * math.sin(u)
            px, py = 40 + x * math.cos(tilt) - y * math.sin(tilt), 40 + x * math.sin(tilt) + y * math.cos(tilt)
            if behind < 1.5:
                c = FELL[7 if behind < 0.35 else 6 if behind < 0.8 else 5]
            elif s % 6 < 3:
                c = FELL[3]
            else:
                continue
            a.set(int(px), int(py), c)
        x, y = 37 * math.cos(head), 13 * math.sin(head)
        px, py = int(40 + x * math.cos(tilt) - y * math.sin(tilt)), int(40 + x * math.sin(tilt) + y * math.cos(tilt))
        for j in range(-2, 3):
            for i in range(-2, 3):
                if abs(i) + abs(j) < 4:
                    a.set(px + i, py + j, WHITE if abs(i) + abs(j) < 2 else FELL[6])
    return a


def split(f):
    """The floor under her giving way, stage by stage: cracks further out and wider, brighter to the middle."""
    a = Art(220, 14)
    reach = (26, 48, 70, 90, 106)[f]
    for side in (-1, 1):
        for k in range(3 + f):
            x, y = 110.0 + side * (2 + k * 9), 0.5 + k % 3
            n = max(6, reach - k * 9)
            for i in range(n):
                x += side
                y += 0.62 if noise(i // 3, k + (side > 0) * 11, 12) > 0.5 else -0.52
                y = min(12.5, max(0.5, y))
                t = i / n
                c = max(2, 7 - int(4.6 * t))
                px, py = int(x), int(y)
                a.set(px, py, WHITE if t < 0.12 and f > 2 else FELL[c])
                if t < 0.25 + 0.10 * f:
                    a.set(px, py + 1, FELL[max(2, c - 1)])
                if (px, py - 1) not in a.px:
                    a.set(px, py - 1, JADE[0])
                if i % 17 == 9 and t < 0.8:                    # a branch down from it
                    for j in range(2, 6):
                        a.set(px + side * (j // 2), py + j, FELL[max(1, c - j // 2)])
    for x in range(110 - 12 - 3 * f, 110 + 12 + 3 * f):
        a.set(x, 0, FELL[7] if noise(x, f, 3) > 0.35 else FELL[5])
        a.set(x, 1, FELL[6] if noise(x, f, 4) > 0.45 else FELL[4])
    return a


def pillar(f):
    """Her last light, a piece of it: a white river straight up, bands that race in it, two strands wound round it, its edges torn. Closes on itself upwards."""
    a = Art(112, 32)
    run = f * 12

    def wave(y, k, seed):
        t = y / 32 * math.tau
        return math.sin(t * k + seed) * 0.6 + math.sin(t * (k + 1) + seed * 2.3) * 0.4
    for y in range(32):
        up = (y + run) % 32
        core = 20.0 + 1.6 * wave(up, 1, 0.4)
        half = 36.0 + 2.6 * wave(up, 2, 1.7) + 1.4 * wave((y + run * 2) % 32, 3, 0.2)
        strands = []
        for k in (0, 1):
            ends = [41.0 * math.sin((up + q) / 32 * math.tau + k * math.pi) for q in (0.0, 0.5, 1.0)]
            strands.append((min(ends), max(ends)))
        front = [math.cos((up + 0.5) / 32 * math.tau + k * math.pi) > 0 for k in (0, 1)]
        for x in range(112):
            v = x + 0.5 - 56
            d = abs(v)
            c = None
            if d < core:
                c = WHITE
            elif d < core + 4:
                c = FELL[7] if (up + int(d)) % 9 < 6 else WHITE
            elif d < half * 0.80:
                c = FELL[7 if (up * 2 + int(d) * 3) % 17 < 4 else 6]
            elif d < half * 0.93:
                c = FELL[6 if (up + int(d) * 2) % 11 < 4 else 5]
            elif d < half:
                c = FELL[4 if (up + int(d)) % 5 else 5]
            elif d < half + 6 and noise(int(v) + 60, up // 3, 4) > 0.42 + 0.07 * (d - half):
                c = FELL[4 if d < half + 3 else 3]
            elif d < half + 14 and noise((int(v) + 60) // 2, up // 5, 9) > 0.80:
                c = FELL[3 if d < half + 9 else 2]
            for k in (0, 1):
                lo, hi = strands[k]                           # from this row to the next: a strand has no holes
                near = max(0.0, lo - v, v - hi)
                if near < 1.8 and (front[k] or d >= half):
                    c = (FELL[6] if near < 1.0 else FELL[7]) if d < core + 4 else WHITE if near < 0.8 else FELL[7]
            if c is not None:
                a.set(x, y, c)
    return a


# ---- the sheets ----------------------------------------------------------------------------------------------------------------------------------------

def grid(arts, columns=1, down=False):
    """Frames with a 1 px gutter; `down`: a column is filled before the next one begins."""
    w, h, n = arts[0].w + 1, arts[0].h + 1, len(arts)
    rows = -(-n // columns)
    im = Image.new("RGBA", (w * columns, h * rows))
    for k, a in enumerate(arts):
        c, r = (k // rows, k % rows) if down else (k % columns, k // columns)
        im.paste(a.image(), (c * w, r * h))
    return im


SHEETS = {
    "Projectiles/PlateShard": lambda: grid([shard(k) for k in range(24)]),
    "RadiationBubble": lambda: grid([bubble(f)[0] for f in range(13)], 2, True),
    "RadiationBubble_Inside": lambda: grid([bubble(f)[1] for f in range(13)], 2, True),
    "BubbleBurst": lambda: grid([burst(f) for f in range(6)]),
    "ShieldShell": lambda: shell().image(),
    "CriticalTrefoil": lambda: grid([trefoil(f) for f in range(6)]),
    "CriticalSun": lambda: grid([sun(s, f) for f in range(4) for s in range(6)], 6),
    "CriticalOrbits": lambda: grid([orbits(f) for f in range(12)]),
    "CriticalSplit": lambda: grid([split(f) for f in range(5)]),
    "CriticalPillar": lambda: grid([pillar(f) for f in range(8)]),
}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    todo = [k for k in SHEETS if not a.only or k.split("/")[-1] in a.only.split(",")]
    if a.preview:
        ims = [SHEETS[k]() for k in todo]
        big = Image.new("RGBA", (sum(i.width + 6 for i in ims), max(i.height for i in ims) + 6), (24, 28, 34, 255))
        x = 3
        for i in ims:
            big.alpha_composite(i, (x, 3))
            x += i.width + 6
        big.resize((big.width * 3, big.height * 3), Image.NEAREST).convert("RGB").save(a.preview)
        sys.exit()
    for k in todo:
        export(SHEETS[k](), OUT + k + ".png")
