"""What the jade curse leaves about whoever it turns to stone (D4), 0.93.0. Run from the repo root:

    python -P art/gems/make_jade_stone_art.py [--preview FILE]

User, 2026-12-29: "improve/rework the visual effects for jade curse and jade petrification so it looks cooler and not just a green paint on the target." The target itself is made over by a shader
(art/effects/JadeStone.fx); these are the pictures round it (Content/Gems/JadeStoneArt.cs draws them):

    Content/Gems/JadeBloom.png   raw jade that grows out of the ground at a statue's feet: BLOOMS clusters side by side, standing on the cell's lower edge (the game lets them up out of it)
    Content/Gems/JadeSeal.png    the seal that is stamped on whoever turns: SEALS frames one under the other: it comes down, burns, and breaks up. Drawn as light (added)
    Content/Gems/JadeBits.png    what flies off as a statue breaks: BITS splinters
    Content/Gems/JadeStoneData.cs    the sizes
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP  # noqa: E402

OUT = os.path.join(ROOT, "Content", "Gems")
JADE, EMERALD, FEL = ([tuple(c) for c in RAMP[k]] for k in ("jadey_jade", "emerald", "fel"))
CLEAR, WHITE, Z = (0, 0, 0, 0), (255, 255, 255), 8
STONE = [JADE[0], JADE[1], RAMP["ghost"][2], JADE[2], JADE[3], JADE[4], JADE[5]]


class Big:
    def __init__(self, w, h, mid=False):
        self.w, self.h, self.low = w, h, h / 2 if mid else 0
        self.im = Image.new("RGBA", (w * Z, h * Z), CLEAR)
        self.d = ImageDraw.Draw(self.im)

    def at(self, x, y):
        return (x + self.w / 2) * Z, (self.h - self.low - y) * Z

    def poly(self, pts, c):
        self.d.polygon([self.at(*p) for p in pts], fill=tuple(c) + (255,))

    def small(self, edge=None, least=0.44):
        src, px = self.im.load(), {}
        for y in range(self.h):
            for x in range(self.w):
                votes = {}
                for j in range(1, Z, 2):
                    for i in range(1, Z, 2):
                        c = src[x * Z + i, y * Z + j]
                        votes[c] = votes.get(c, 0) + 1
                solid = {c: n for c, n in votes.items() if c[3]}
                if sum(solid.values()) >= least * 16:
                    px[(x, y)] = max(solid.items(), key=lambda q: q[1])[0]
        im = Image.new("RGBA", (self.w, self.h), CLEAR)
        for q, c in px.items():
            im.putpixel(q, c)
        if edge:
            for y in range(self.h):
                for x in range(self.w):
                    if (x, y) not in px and any((x + i, y + j) in px for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        im.putpixel((x, y), tuple(edge) + (255,))
        return im


BLOOM, BLOOMS = (22, 24), 5
CLUSTERS = (                                                                      # x at the foot, tall, wide, degrees it leans
    ((0.5, 20, 6.0, 4), (-4.6, 13, 4.8, -22), (5.0, 11, 4.4, 24)),
    ((-1.0, 16, 5.6, -14), (4.0, 19, 5.4, 10), (-6.0, 8, 4.0, -36)),
    ((0.0, 13, 5.2, 16), (-4.4, 17, 5.2, -8), (5.8, 7, 3.8, 40)),
    ((-2.0, 10, 4.8, -26), (2.6, 14, 5.0, 14)),
    ((0.0, 9, 4.6, -6), (4.4, 6.5, 3.8, 32), (-4.2, 6, 3.6, -34)),
)


def bloom(k):
    b = Big(*BLOOM)
    for x, tall, wide, lean in sorted(CLUSTERS[k], key=lambda q: q[1]):
        a = math.radians(lean)
        up, side = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))

        def at(u, v):
            return x + side[0] * u + up[0] * v, -1.5 + side[1] * u + up[1] * v
        w, ridge = wide / 2, -wide * 0.10 if lean >= 0 else wide * 0.12
        l, r, kl, kr, tip = at(-w, 0), at(w, 0), at(-w * 0.94, tall * 0.72), at(w * 0.94, tall * 0.64), at(0.15 * wide * (1 if lean < 0 else -1), tall)
        m0, m1 = at(ridge, 0), at(ridge, tall * 0.60)
        out = [(at(-w - 0.9, 0)), at(-w * 0.94 - 0.9, tall * 0.72), at(0.15 * wide * (1 if lean < 0 else -1), tall + 1.2), at(w * 0.94 + 0.9, tall * 0.64), at(w + 0.9, 0)]
        b.poly(out, STONE[0])
        b.poly([l, kl, tip, m1, m0], STONE[4])
        b.poly([m0, m1, tip, kr, r], STONE[2])
        b.poly([kl, tip, m1], STONE[6])
        b.poly([l, kl, at(-w * 0.94 + 1.1, tall * 0.70), at(-w + 1.1, 0)], STONE[5])
        b.poly([m1, tip, kr, at(w * 0.4, tall * 0.60)], STONE[3])
        b.poly([l, r, at(w, 2.2), at(-w, 3.0)], STONE[1])
    return b.small()


SEAL, SEALS = 52, 9
# a sign nobody reads: a square seal's four, cut as the construct's and the ruins' are, in right angles
GLYPHS = ((0, 0, 9, 0), (0, 0, 0, 9), (3, 3, 9, 3), (3, 3, 3, 9), (6, 6, 9, 6), (6, 6, 6, 9),
          (14, 0, 23, 0), (23, 0, 23, 5), (14, 0, 14, 9), (14, 9, 20, 9), (20, 9, 20, 4), (17, 4, 20, 4),
          (0, 14, 9, 14), (4, 14, 4, 23), (0, 23, 9, 23), (0, 18, 0, 23), (9, 18, 9, 23),
          (14, 14, 23, 14), (14, 18, 23, 18), (14, 14, 14, 23), (23, 18, 23, 23), (18, 22, 23, 22), (18, 18, 18, 22))


def seal(frame):
    """Down on them from a little larger than it is, white where it strikes, then green, then it goes to pieces from its middle."""
    rng = random.Random(3)
    im = Image.new("RGBA", (SEAL, SEAL), CLEAR)
    size = (1.42, 1.16, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0)[frame]
    tones = ((EMERALD[3], EMERALD[4]), (EMERALD[4], FEL[7]), (FEL[7], WHITE), (FEL[7], WHITE), (EMERALD[5], FEL[7]), (EMERALD[4], EMERALD[5]), (EMERALD[4], EMERALD[4]), (EMERALD[3], EMERALD[3]), (EMERALD[2], EMERALD[2]))[frame]
    m, half = SEAL / 2, 18.0 * size
    px = {}

    def line(x0, y0, x1, y1, c, wide=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            for j in range(wide):
                for i in range(wide):
                    px[(int(math.floor(x)) + i, int(math.floor(y)) + j)] = c
    a, b, cut = m - half, m + half - 1, 4 * size
    for d, c, w in ((0, tones[0], 2), (4.2, tones[1], 1)):
        p, q, k = a + d, b - d + (0 if d else -1), cut
        for l in ((p + k, p, q - k, p), (q, p + k, q, q - k), (q - k, q, p + k, q), (p, q - k, p, p + k), (p + k, p, p, p + k), (q - k, p, q, p + k), (q, q - k, q - k, q), (p, q - k, p + k, q)):
            line(*l, c, w)
    if frame >= 1:
        for x0, y0, x1, y1 in ((23 - q[0], q[1], 23 - q[2], q[3]) for q in GLYPHS):
            u = size
            line(m - 11.5 * u + x0 * u, m - 11.5 * u + y0 * u, m - 11.5 * u + x1 * u, m - 11.5 * u + y1 * u, tones[1] if frame < 5 else tones[0])
    if frame == 2:                                                                 # the blow: rays off its corners
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            for k in range(6):
                px[(int(m + i * (17 + k)), int(m + j * (17 + k)))] = WHITE if k < 3 else FEL[7]
    gone = max(0.0, (frame - 4) / 4.4)
    for (x, y), c in px.items():
        if not (0 <= x < SEAL and 0 <= y < SEAL):
            continue
        if gone > 0:                                                                 # by little squares, drifting up as they go
            r = random.Random((x // 3) * 71 + (y // 3) * 131 + 5).random()
            if r < gone * 1.02:
                continue
            y -= int((frame - 4) * (0.4 + r))
            if y < 0:
                continue
        im.putpixel((x, y), tuple(c) + (255,))
    return im


BIT, BITS = 9, 6


def bit(k):
    rng = random.Random(20 + k)
    b = Big(BIT, BIT, mid=True)
    n = 3 + k % 3
    r = (3.8, 3.0, 3.4, 2.4, 2.8, 2.0)[k]
    pts = [(math.cos(math.tau * i / n + 0.4 * k) * r * rng.uniform(0.7, 1.05), math.sin(math.tau * i / n + 0.4 * k) * r * rng.uniform(0.7, 1.05)) for i in range(n)]
    b.poly(pts, STONE[3])
    b.poly((pts[0], pts[1], (0, 0)), STONE[5])
    b.poly((pts[1], pts[2], (0, 0)), STONE[6] if k % 2 else STONE[4])
    return b.small(edge=STONE[1])


def row(cells):
    w, h = cells[0].size
    im = Image.new("RGBA", ((w + 1) * len(cells), h), CLEAR)
    for k, c in enumerate(cells):
        im.paste(c, (k * (w + 1), 0))
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


def column(cells):
    w, h = cells[0].size
    im = Image.new("RGBA", (w, (h + 1) * len(cells)), CLEAR)
    for k, c in enumerate(cells):
        im.paste(c, (0, k * (h + 1)))
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


DATA = """// <auto-generated> by art/gems/make_jade_stone_art.py: do not edit by hand.
namespace Cogpunk.Content.Gems
{
	/// <summary>The sheets round whoever the jade curse has (game px): the raw jade and the splinters side by side, the seal's frames one under the other, 2 px after each.</summary>
	internal static class JadeStoneData
	{
		public const int BloomWide = %d, BloomHigh = %d, Blooms = %d;
		public const int Seal = %d, SealFrames = %d;
		public const int Bit = %d, Bits = %d;
	}
}
"""


def make():
    return {"JadeBloom": row([bloom(k) for k in range(BLOOMS)]), "JadeSeal": column([seal(k) for k in range(SEALS)]), "JadeBits": row([bit(k) for k in range(BITS)])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    made = make()
    if a.preview:
        page = Image.new("RGBA", (1500, 620), (44, 46, 66, 255))
        page.paste((150, 190, 232, 255), (0, 210, 700, 330))
        im = made["JadeBloom"]
        page.alpha_composite(im.resize((im.width * 3, im.height * 3), Image.NEAREST), (6, 20))
        page.alpha_composite(im, (6, 240))
        im = made["JadeBits"]
        page.alpha_composite(im.resize((im.width * 4, im.height * 4), Image.NEAREST), (800, 30))
        for k in range(SEALS):
            c = made["JadeSeal"].crop((0, k * (SEAL + 1) * 2, SEAL * 2, k * (SEAL + 1) * 2 + SEAL * 2))
            page.alpha_composite(c.resize((c.width * 3 // 2, c.height * 3 // 2), Image.NEAREST), (k * 164, 340))
        page.convert("RGB").save(a.preview)
    else:
        for n, im in made.items():
            im.save(os.path.join(OUT, n + ".png"))
            print("wrote", n, im.size)
        with open(os.path.join(OUT, "JadeStoneData.cs"), "w", encoding="utf-8", newline="\r\n") as f:
            f.write(DATA % (BLOOM[0] * 2, BLOOM[1] * 2, BLOOMS, SEAL * 2, SEALS, BIT * 2, BITS))
