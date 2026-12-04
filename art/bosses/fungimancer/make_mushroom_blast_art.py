"""The mushroom missile's blast (D4), 0.16.0 (user: "the pink missile mushroom attack should explode (dont break blocks) in a huge
area (dynamite size) once it expires or hits a player"). Run from the repo root:

    python -P art/bosses/fungimancer/make_mushroom_blast_art.py [--preview FILE]

Vanilla Dynamite's reach is 250 x 250 px (decompiled Projectile.PrepareBombToBlow), so each frame is 128 x 128 art px (256 game
px) round the blast's middle: 6 frames of 3 ticks (MushroomBlast.cs). Built, not drawn (the smoke-and-fire rule of the
pixel-art skill): a value per pixel from a shock ring that runs out to the reach, a hot core that flashes and dies, and puffs
of spores (blobs times a soft noise) that billow and thin; cut into flat bands of the missile's violet (amethyst) with the
steam whites for the hot parts and a checker only where bands meet; teal glowing spores scattered in it (the mushroom's own).
The brightest part is small and in the middle; the last frames are wisps. Opaque pixels only (the C# fades the whole sprite).

Output: Content/Bosses/Fungimancer/Projectiles/MushroomBlast.png (2 columns x 3 rows, 2 px right of and under each frame).
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402

OUT = "Content/Bosses/Fungimancer/Projectiles/MushroomBlast.png"
CELL = 128
FRAMES, COLUMNS = 6, 2
REACH = 62.5                                                # art px: 125 game px, Dynamite's 250 x 250 / 2
AM, SM = RAMP["amethyst"], RAMP["steam"]
BANDS = (AM[1], AM[2], AM[3], AM[4], AM[5], SM[1], SM[2], SM[3])
TEAL = ((67, 221, 248), (12, 176, 161))

# per frame: the ring's radius (fraction of the reach), its width (art px), the core's radius, the puffs' growth, the thinning
RING = (0.30, 0.62, 0.88, 0.99, 1.0, 1.0)
RING_W = (9.0, 7.0, 5.5, 4.0, 2.5, 1.5)
CORE = (20.0, 15.0, 8.0, 0.0, 0.0, 0.0)
GROW = (0.45, 0.75, 0.95, 1.05, 1.1, 1.12)
THIN = (0.0, 0.0, 0.08, 0.24, 0.42, 0.62)


def frame(k, seed=16):
    rnd = random.Random(seed)
    puffs = [(rnd.uniform(0, math.tau), rnd.uniform(0.2, 0.8), rnd.uniform(11.0, 19.0), rnd.uniform(0, math.tau)) for _ in range(16)]
    c = CELL / 2
    px = {}
    for y in range(CELL):
        for x in range(CELL):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            r = math.hypot(dx, dy)
            v = 0.0
            a = math.atan2(dy, dx)
            wobble = 1.0 + 0.045 * math.sin(5 * a + k * 0.7) + 0.03 * math.sin(11 * a - k * 1.3) + 0.02 * math.sin(17 * a + 2.1)
            ring_r = min(REACH - 1.0, RING[k] * REACH * wobble)
            torn = 0.75 + 0.25 * math.sin(9 * a + k) * math.sin(4 * a - 0.6 * k)     # the ring tears as it thins
            v = max(v, (1.0 - abs(r - ring_r) / RING_W[k]) * (torn if k >= 3 else 1.0)) * (1.0 if r <= REACH else 0.0)
            if CORE[k] > 0:
                v = max(v, 1.25 * (1.0 - r / CORE[k]))
            for (a, d, pr, ph) in puffs:
                pa = a + 0.12 * k
                pd = d * REACH * (0.35 + 0.65 * GROW[k] / 1.12)
                cx, cy = c + math.cos(pa) * pd, c + math.sin(pa) * pd - 1.2 * k
                q = 1.0 - math.hypot(x + 0.5 - cx, y + 0.5 - cy) / (pr * GROW[k])
                v = max(v, 0.78 * q)
            n = 0.5 + 0.5 * math.sin(x * 0.31 + y * 0.23 + k * 0.9) * math.cos(x * 0.17 - y * 0.37 - k * 0.6)
            v = v * (0.84 + 0.16 * n) - THIN[k]
            if v <= 0.05 or r > REACH + 2:
                continue
            f = v * len(BANDS) * 0.9
            band = min(len(BANDS) - 1, int(f))
            if (x + y) % 2 == 0 and f - int(f) > 0.78 and band < len(BANDS) - 1:
                band += 1
            if band == 0 and (x + y) % 2:
                continue                                    # the faintest band only on a checker: an edge that frays
            px[(x, y)] = BANDS[band]
    spr = random.Random(seed + 5)
    for i in range(36):                                     # glowing spores flung out
        a = spr.uniform(0, math.tau)
        d = spr.uniform(0.2, 1.0) * REACH * min(1.0, 0.3 + 0.25 * k)
        q = (int(c + math.cos(a) * d), int(c + math.sin(a) * d - 1.2 * k))
        if q in px and (i + k) % 3:
            px[q] = TEAL[i % 2]
    return px


def sheet():
    out = Image.new("RGBA", ((CELL + 1) * COLUMNS - 1, (CELL + 1) * ((FRAMES + COLUMNS - 1) // COLUMNS) - 1), (0, 0, 0, 0))
    for k in range(FRAMES):
        ox, oy = k % COLUMNS * (CELL + 1), k // COLUMNS * (CELL + 1)
        for (x, y), col in frame(k).items():
            out.putpixel((ox + x, oy + y), tuple(col) + (255,))
    return out


def preview(path, sc=2):
    w = FRAMES * (CELL * sc + 8) + 8
    out = Image.new("RGBA", (w, 2 * (CELL * sc + 8) + 8), (0, 0, 0, 255))
    for row, bg in enumerate(((24, 20, 36), (170, 190, 210))):
        for k in range(FRAMES):
            im = Image.new("RGBA", (CELL, CELL), bg + (255,))
            for (x, y), col in frame(k).items():
                im.putpixel((x, y), tuple(col) + (255,))
            out.alpha_composite(im.resize((CELL * sc, CELL * sc), Image.NEAREST), (8 + k * (CELL * sc + 8), 8 + row * (CELL * sc + 8)))
    out.save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    export(sheet(), OUT)
    if a.preview:
        preview(a.preview)
