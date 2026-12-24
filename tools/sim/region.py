"""Draws a piece of a real world, dumped by the server test (tools/server-test, Garden's `Dump`: every tile's type, frame, wall, liquid and slope), with
vanilla's textures (PNG, --vanilla), lit by its own lights the way vanilla spreads light (its sweeps: x0.91 a tile through the open, x0.56 through blocks).

    r = Region("region_garden.json", vanilla_dir)
    back, front, water, glow = r.draw(x, y, w, h)        # tiles; at 1:1 game px
    r.lightmap(r.light(r.vines() + [(x, y, r, g, b)]), x, y, w, h)
"""
import json
import os

from PIL import Image

PLANT = {61: (20, -2), 71: (20, -2), 82: (20, -2), 83: (20, -2), 84: (20, -2), 74: (32, -14), 3: (20, -2), 73: (32, -14), 110: (20, -2)}
OPEN = {-1, 5, 61, 62, 69, 74, 82, 83, 84, 28, 185, 186, 187, 233, 518, 519, 571, 165, 184, 373, 105, 21, 51, 52, 3, 73, 192, 12, 135, 137, 380}
VINE = "Content/Secrets/GrottoGarden/GlowVineTile"


class Region:
    def __init__(self, path, vanilla):
        d = json.load(open(path))
        self.x, self.y, self.w, self.h, self.cells = d["x"], d["y"], d["w"], d["h"], d["cells"]
        self.stand, self.inside, self.facing, self.glow = d["stand"], d["inside"], d["facing"], d["glow"]
        self.vanilla, self.tex = vanilla, {}

    def at(self, x, y):
        i, j = x - self.x, y - self.y
        return self.cells[j * self.w + i] if 0 <= i < self.w and 0 <= j < self.h else None

    def load(self, path):
        if path not in self.tex:
            self.tex[path] = Image.open(path).convert("RGBA") if os.path.exists(path) else None
        return self.tex[path]

    def solid(self, x, y):
        c = self.at(x, y)
        return c is None or (c[0] not in OPEN and c[0] != self.glow)

    def draw(self, x0, y0, w, h):
        """(walls, tiles, water, the vines' light)."""
        size = (w * 16, h * 16)
        back, tiles = Image.new("RGBA", size, (14, 12, 16, 255)), Image.new("RGBA", size)
        water, glow = Image.new("RGBA", size), Image.new("RGBA", size)
        for j in range(h):
            for i in range(w):
                c = self.at(x0 + i, y0 + j)
                t = self.load("%s/Wall_%d.png" % (self.vanilla, c[3])) if c and c[3] > 0 else None
                if t:
                    ox, oy = min(0, i * 16 - 8), min(0, j * 16 - 8)
                    back.alpha_composite(t.crop((c[4] - ox, c[5] - oy, c[4] + 32, c[5] + 32)), (max(0, i * 16 - 8), max(0, j * 16 - 8)))
        for j in range(h):
            for i in range(w):
                x, y = x0 + i, y0 + j
                c = self.at(x, y)
                if not c:
                    continue
                if c[6] > 0:
                    top = self.at(x, y - 1)
                    fill = Image.new("RGBA", (16, 16), (34, 92, 150, 150))
                    if not (top and top[6] > 0) and not self.solid(x, y - 1):
                        fill = Image.new("RGBA", (16, 16))
                        fill.paste((34, 92, 150, 150), (0, 2, 16, 16))
                        fill.paste((150, 205, 235, 190), (0, 2, 16, 4))
                    water.paste(fill, (i * 16, j * 16))
                k = c[0]
                if k < 0:
                    continue
                if k == self.glow:
                    box = (c[1], c[2], c[1] + 16, c[2] + 16)
                    tiles.alpha_composite(self.load(VINE + ".png").crop(box), (i * 16, j * 16))
                    glow.alpha_composite(self.load(VINE + "_Glow.png").crop(box), (i * 16, j * 16))
                    continue
                t = self.load("%s/Tiles_%d.png" % (self.vanilla, k))
                if not t:
                    continue
                tall, dy = PLANT.get(k, (16, 0))
                tall = 18 if k == 380 else tall
                dy = 3 - c[6] // 16 if k == 518 else 2 if k == 571 else -2 if k == 62 else dy
                s = t.crop((c[1], c[2], c[1] + 16, c[2] + tall))
                if k in (61, 74, 571, 62, 83) and x % 2 == 0:
                    s = s.transpose(Image.FLIP_LEFT_RIGHT)
                if c[7] == 9:                                    # half a block
                    half = Image.new("RGBA", s.size)
                    half.paste(s.crop((0, 0, 16, 8)), (0, 8))
                    s = half
                elif c[7] > 0:                                   # a slope: 2 px steps cut off its corner
                    px = s.load()
                    for v in range(16):
                        for u in range(16):
                            a, b = u // 2, v // 2
                            if {1: b < a, 2: b < 7 - a, 3: b > 7 - a, 4: b > a}[c[7]]:
                                px[u, v] = (0, 0, 0, 0)
                yy = j * 16 + dy
                if yy < 0:
                    s, yy = s.crop((0, -yy, s.width, s.height)), 0
                if s.height > 0:
                    tiles.alpha_composite(s, (i * 16, yy))
        return back, tiles, water, glow

    def vines(self):
        """The glowing vines' lights (GlowVineTile.ModifyLight)."""
        out = []
        for j in range(self.h):
            for i in range(self.w):
                c = self.cells[j * self.w + i]
                if c[0] == self.glow:
                    k = (0.15, 0.6, 1.0)[min(2, c[2] // 18)]
                    out.append((self.x + i, self.y + j, 0.45 * k, 0.92 * k, 0.58 * k))
        return out

    def light(self, sources, ambient=(0.10, 0.10, 0.12)):
        w, h = self.w, self.h
        grid = [[list(ambient) for _ in range(w)] for _ in range(h)]
        for x, y, *rgb in sources:
            i, j = int(x) - self.x, int(y) - self.y
            if 0 <= i < w and 0 <= j < h:
                grid[j][i] = [max(a, c) for a, c in zip(grid[j][i], rgb)]
        keep = [[0.56 if self.solid(self.x + i, self.y + j) else 0.88 if self.cells[j * w + i][6] > 0 else 0.91 for i in range(w)] for j in range(h)]
        lines = [[(i, j) for i in range(w)] for j in range(h)], [[(i, j) for j in range(h)] for i in range(w)]
        for _ in range(3):
            for way in lines:
                for line in way:
                    for order in (line, line[::-1]):
                        r = g = b = 0.0
                        for i, j in order:
                            q, k = grid[j][i], keep[j][i]
                            r, g, b = max(r, q[0]), max(g, q[1]), max(b, q[2])
                            q[0], q[1], q[2] = r, g, b
                            r, g, b = r * k, g * k, b * k
        return grid

    def lightmap(self, grid, x0, y0, w, h):
        im = Image.new("RGB", (w, h))
        px = im.load()
        for j in range(h):
            for i in range(w):
                px[i, j] = tuple(min(255, int(v * 255)) for v in grid[y0 - self.y + j][x0 - self.x + i])
        return im.resize((w * 16, h * 16), Image.BILINEAR)
