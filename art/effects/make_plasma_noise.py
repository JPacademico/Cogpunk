"""The noise the plasma shaders read (SalamancerOmega.fx): 256 x 256 px, tiles both ways. Not a sprite: nobody sees it as it is. Run from the repo root:

    python -P art/effects/make_plasma_noise.py

    red      soft clouds: four octaves of gradient noise (where the fire bends, where it thins)
    green    veins: thin branching threads, bright on dark: the ridges of a bent noise and the seams between cells
    blue     grain: small and quick (ragged edges)
Pure Python (no numpy here): about ten seconds.
"""
import math
import random

from PIL import Image

N = 256
OUT = "Assets/Effects/PlasmaNoise.png"


def gradients(cells, seed):
    rng = random.Random(seed)
    turns = [rng.random() * math.tau for _ in range(cells * cells)]
    return [(math.cos(t), math.sin(t)) for t in turns]


class Field:
    """Tileable gradient noise, `cells` to a side; about -0.7 to 0.7."""

    def __init__(self, cells, seed):
        self.n, self.g = cells, gradients(cells, seed)

    def __call__(self, u, v):                                # u, v in tiles of the whole picture
        n, g = self.n, self.g
        x, y = u * n, v * n
        i, j = math.floor(x), math.floor(y)
        a, b = x - i, y - j
        i0, j0 = i % n, j % n
        i1, j1 = (i0 + 1) % n, (j0 + 1) % n
        s, t = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10)
        g00, g10, g01, g11 = g[j0 * n + i0], g[j0 * n + i1], g[j1 * n + i0], g[j1 * n + i1]
        p, q = g00[0] * a + g00[1] * b, g10[0] * (a - 1) + g10[1] * b
        r, w = g01[0] * a + g01[1] * (b - 1), g11[0] * (a - 1) + g11[1] * (b - 1)
        p += (q - p) * s
        r += (w - r) * s
        return p + (r - p) * t


def seams(cells, seed):
    """How near a point is to the seam between two of the cells round scattered points: 0 on it, up to about 1."""
    rng = random.Random(seed)
    pts = [(rng.random(), rng.random()) for _ in range(cells * cells)]

    def at(u, v):
        x, y = u * cells, v * cells
        i, j = math.floor(x), math.floor(y)
        best, second = 9.0, 9.0
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                px, py = pts[(j + dj) % cells * cells + (i + di) % cells]
                d = math.hypot(i + di + px - x, j + dj + py - y)
                if d < best:
                    best, second = d, best
                elif d < second:
                    second = d
        return second - best
    return at


def stretch(values):
    lo, hi = min(values), max(values)
    return [(v - lo) / (hi - lo) for v in values]


def main():
    soft = [Field(4, 1), Field(8, 2), Field(16, 3), Field(32, 4)]
    bend, bend2 = [Field(5, 11), Field(10, 12), Field(20, 13)], [Field(5, 21), Field(10, 22), Field(20, 23)]
    ridge, small = [Field(6, 31), Field(12, 32)], [Field(48, 41), Field(24, 42)]
    web, webs = seams(7, 51), seams(15, 52)
    red, green, blue = [], [], []
    for y in range(N):
        for x in range(N):
            u, v = x / N, y / N
            red.append(sum(f(u, v) * 0.5 ** k for k, f in enumerate(soft)))
            du = sum(f(u, v) * 0.55 ** k for k, f in enumerate(bend)) * 0.11
            dv = sum(f(u, v) * 0.55 ** k for k, f in enumerate(bend2)) * 0.11
            a, b = u + du, v + dv
            r = max(0.0, 1.0 - abs(ridge[0](a, b)) * 5.0) ** 2 * 0.8 + max(0.0, 1.0 - abs(ridge[1](a, b)) * 5.5) ** 2 * 0.45
            s = max(0.0, 1.0 - web(a, b) * 5.5) ** 1.6 + max(0.0, 1.0 - webs(a, b) * 5.0) ** 1.6 * 0.5
            green.append(min(1.0, max(r, s) * 0.8 + min(r, s) * 0.6))
            blue.append(small[0](u, v) + 0.6 * small[1](u, v))
    red, blue = stretch(red), stretch(blue)
    im = Image.new("RGB", (N, N))
    im.putdata([(round(255 * r), round(255 * g), round(255 * b)) for r, g, b in zip(red, green, blue)])
    im.save(OUT, optimize=True)
    print(OUT, im.size)


if __name__ == "__main__":
    main()
