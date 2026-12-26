"""The Orbullom (D4; 0.80.0, user, with a picture of Mysterio's helmet: "add a new artifact mage head armor piece called "Orbullom" it should look like an astral orb (like
mysterio helmet, ensure cool effect)"). The picture gave the idea (a glass globe for a head, green mist and stars in it, a violet collar with gold on it), none of its
pixels. Run from the repo root:

    python -P art/artifacts/orbullom/make_orbullom_art.py [--preview FILE]

A globe with a piece of another sky in it. Two shells of mist, one inside the other, turn against each other about a leaning axis; the stars hang in them at both depths, so
the near ones pass the far ones; the glass over them never moves. One turn in FRAMES pictures, and the last leads into the first. Drawn at 1x, exported 2x.
    Content/Artifacts/Orbullom/Orbullom.png        globe and collar, FRAMES pictures under each other: the item (it turns in the bags too) and what is worn (OrbullomLayer)
    Content/Artifacts/Orbullom/Orbullom_Head.png   empty: the slot, the dye and vanity are vanilla's, the picture isn't
    Content/Artifacts/Orbullom/OrbullomStar.png    the globe alone: what falls from the sky
    Content/Artifacts/Orbullom/OrbullomMote.png    the little stars that go round it: unlit, lit (two pictures)
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bosses", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
GH, SP, WI, RO, GI, AM, EM = (R[k] for k in ("ghost", "ghedalar_spirit", "witch", "rogue", "gilt", "amethyst", "emerald"))
FRAMES, SIZE, OUT = 48, 14, "Content/Artifacts/Orbullom/"
MIST = [RO[0], SP[0], GH[1], EM[1], GH[2], GH[3], GH[4], GH[5]]       # the dark between the stars, then the mist, then its heart
HAZE = [RO[0], WI[0], WI[1], WI[2], WI[3], WI[4]]                      # the violet at its edges
WHITE = (255, 255, 255)
COLLAR = (                                                            # as wide as the globe; its first row is the globe's third from its foot
    ".G..........G.",
    "GhG........GhG",
    "PGhGGGGGGGGhGp",
    "PPgGhhhhhhGgpp",
    "oQpqgGGGGgqppo",
    ".oqppqggqppqo.",
    "..ooooooooooo.",
)
CKEY = {"o": WI[0], "q": WI[1], "p": WI[2], "P": WI[3], "Q": WI[4], "d": GI[2], "g": GI[4], "G": GI[6], "h": GI[8]}
MOTES = ((
    "..a..",
    ".aba.",
    "abcba",
    ".aba.",
    "..a..",
), (
    "..d..",
    ".dwd.",
    "dwwwd",
    ".dwd.",
    "..d..",
))
MKEY = {"a": SP[1], "b": SP[2], "c": GH[4], "d": GH[4], "w": WHITE}


def lattice(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 362437) & 0xFFFFFFFF
    n = ((n ^ n >> 13) * 1103515245) & 0xFFFFFFFF
    return ((n ^ n >> 16) & 0xFFFF) / 65535


def noise(x, y, z, s=0):
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    u, v, w = (q * q * (3 - 2 * q) for q in (x - i, y - j, z - k))
    t = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                t += (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w) * lattice(i + a, j + b, k + c, s)
    return t


def clouds(p, s):
    x, y, z = p
    b = noise(x * 1.3 + 7, y * 1.3, z * 1.3, s + 9) - 0.5             # bent, so that it curls instead of lying in blobs
    x, y, z = x + b * 0.9, y + b * 0.6, z - b * 0.8
    return noise(x, y, z, s) * 0.74 + noise(x * 2.1, y * 2.1, z * 2.1, s + 1) * 0.26


LEAN = 0.42


def spun(p, a):
    """Turned by `a` about an axis that leans to the right."""
    x, y, z = p
    c, s = math.cos(LEAN), math.sin(LEAN)
    x, y = x * c + y * s, -x * s + y * c
    ca, sa = math.cos(a), math.sin(a)
    x, z = x * ca + z * sa, -x * sa + z * ca
    return x * c - y * s, x * s + y * c, z


def stars():
    rng = random.Random(41)
    out = []
    for k in range(22):
        z, a = rng.uniform(-0.92, 0.92), rng.uniform(0, math.tau)
        r = math.sqrt(1 - z * z)
        out.append(((r * math.cos(a), z, r * math.sin(a)), 0.96 if k % 3 else 0.62, 1 if k % 3 else -1, rng.randrange(FRAMES), k % 6 == 0))
    return out


STARS = stars()


def globe(f):
    """One picture of it (SIZE x SIZE)."""
    a, im, half = f / FRAMES * math.tau, Image.new("RGBA", (SIZE, SIZE)), SIZE / 2
    rad = half - 0.35
    px = im.load()
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = (x + 0.5 - half) / rad, (y + 0.5 - half) / rad
            r = math.hypot(dx, dy)
            if r > 1.0:
                continue
            z = math.sqrt(max(0.0, 1 - r * r))
            near = clouds([1.30 * q + 3 for q in spun((dx, dy, z), -a)], 3)
            ix, iy = dx * 1.18, dy * 1.18
            iz = math.sqrt(max(0.0, 1 - ix * ix - iy * iy))
            far = clouds([1.55 * q + 9 for q in spun((ix, iy, iz), a)], 17)
            glow = (near - 0.50) * 2.7 + (far - 0.50) * 1.5 + 0.35 - 0.30 * r * r
            glow += 0.34 * math.exp(-((dx - 0.16) ** 2 + (dy - 0.06) ** 2) * 5.0)          # a heart of light in the middle of it
            edge = 0.035 if (x + y) % 2 else -0.015
            if glow + edge > 0.12:
                c = MIST[max(1, min(7, 1 + int((glow + edge - 0.12) * 6.6)))]
            else:
                c = HAZE[max(0, min(4, int(1.4 + (far - near) * 7.0 + edge * 6)))]
            px[x, y] = c + (255,)
    for at, shell, way, beat, big in STARS:                              # the stars, the far ones first
        sx, sy, sz = spun([q * shell for q in at], a * way)
        if sz < 0.10:
            continue
        x, y = int(math.floor(half + sx * rad)), int(math.floor(half + sy * rad))
        if math.hypot((x + 0.5 - half) / rad, (y + 0.5 - half) / rad) > 0.86:
            continue
        shine = (f + beat) % 24
        px[x, y] = (WHITE if way > 0 or shine < 8 else GH[5]) + (255,)
        if big and shine < 7:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if math.hypot((x + i + 0.5 - half) / rad, (y + j + 0.5 - half) / rad) < 0.88:
                    px[x + i, y + j] = GH[4] + (255,)
    for y in range(SIZE):                                                # the glass: it stands still
        for x in range(SIZE):
            if not px[x, y][3]:
                continue
            dx, dy = (x + 0.5 - half) / rad, (y + 0.5 - half) / rad
            r, light = math.hypot(dx, dy), -(dx * 0.60 + dy * 0.80)
            out = any(not (0 <= x + i < SIZE and 0 <= y + j < SIZE) or not px[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if out:
                px[x, y] = (GH[3] if light > 0.62 else GH[2] if light > 0.15 else GH[1] if light > -0.45 else GH[0]) + (255,)
            elif r > 0.74 and -0.98 < light / max(r, 0.01) < -0.80:
                px[x, y] = GH[4] + (255,)                                # the light it lets out again at the far side
            elif r > 0.80 and light > 0.55:
                px[x, y] = GH[4] + (255,)
    for i, j, c in ((4, 2, WHITE), (5, 2, GH[5]), (3, 3, WHITE), (4, 3, WHITE), (2, 4, GH[5]), (3, 4, GH[4]), (2, 5, GH[4])):
        px[i, j] = c + (255,)
    return im


def letters(rows, key):
    im = Image.new("RGBA", (max(len(r) for r in rows), len(rows)))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in key:
                im.putpixel((x, y), key[ch] + (255,))
    return im


def whole(orb, w, h, x, y):
    """Collar and globe: the collar's sides stand up round it, its front over it."""
    im = Image.new("RGBA", (w, h))
    collar = letters(COLLAR, CKEY)
    im.alpha_composite(orb, (x, y))
    im.alpha_composite(collar, (x, y + SIZE - 3))
    return im


HIGH = SIZE + len(COLLAR) - 3                                          # globe and collar


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    orbs = [globe(f) for f in range(FRAMES)]
    if a.preview:
        page = Image.new("RGB", (12 * 26, 4 * 32), (44, 48, 62))
        for k, o in enumerate(orbs):
            im = whole(o, 22, 28, 4, 4)
            page.paste(im, (k % 12 * 26 + 2, k // 12 * 32 + 2), im)
        page.resize((page.width * 6, page.height * 6), Image.NEAREST).save(a.preview)
        return
    item = Image.new("RGBA", (SIZE, FRAMES * (HIGH + 1)))                # DrawAnimationVertical: equal frames, 2 px (one here) under each of them, the last too
    for k, o in enumerate(orbs):
        item.paste(whole(o, SIZE, HIGH, 0, 0), (0, k * (HIGH + 1)))
    export(item, OUT + "Orbullom.png")
    export(Image.new("RGBA", (20, 20 * 28)), OUT + "Orbullom_Head.png")
    star = Image.new("RGBA", (SIZE, FRAMES * (SIZE + 1)))
    for k, o in enumerate(orbs):
        star.paste(o, (0, k * (SIZE + 1)))
    export(star, OUT + "OrbullomStar.png")
    motes = Image.new("RGBA", (11, 5))
    for k, m in enumerate(MOTES):
        motes.paste(letters(m, MKEY), (k * 6, 0))
    export(motes, OUT + "OrbullomMote.png")


if __name__ == "__main__":
    main()
