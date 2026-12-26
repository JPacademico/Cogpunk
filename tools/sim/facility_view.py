"""Draws the Ancient Disposal Facility as it stands in a real world: the server test's dump of it (region_facility.json and names_facility.json, `--only worlds`),
with vanilla's textures (PNG) and the mod's own, its sludge, falls and lamps, lit by its own lights the way vanilla spreads light.

    v = View("region_facility.json", "names_facility.json", vanilla_dir)
    im = v.shot(x0, y0, w, h)            # tiles; 16 px each
"""
import json
import math
import os
import sys

from PIL import Image, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from region import Region  # noqa: E402

OWN = "Content/DisposalFacility/"
AMBIENT = (0.045, 0.05, 0.06)
FRAMES = {"SpecimenTankTile": 5 * 18, "FacilityConsoleTile": 2 * 18}


class View(Region):
    def __init__(self, path, names, vanilla):
        raw = json.load(open(path))
        for k in ("stand", "inside"):
            raw.setdefault(k, [0, 0, 0, 0])
        super().__init__(path, vanilla)
        n = json.load(open(names))
        self.names = {int(k): v.replace("Cogpunk/", "", 1) for k, v in n["tiles"].items()}
        self.walls = {int(k): v.replace("Cogpunk/", "", 1) for k, v in n["walls"].items()}
        self.flip, self.area = n["flip"], n["area"]
        self.tick, self.withered = 0, False

    def name(self, k):
        return os.path.basename(self.names.get(k, ""))

    def solid(self, x, y):
        c = self.at(x, y)
        if c is None:
            return True
        n = self.name(c[0])
        if n:
            return n in ("RepositoryConcreteTile", "LeadPlatingTile", "HazardStripeTile", "RustedScrapTile", "JadeTile")
        return super().solid(x, y) and c[0] not in (21, 467, 135, 141, 105, 42, 4)

    def sources(self):
        out = []
        for j in range(self.h):
            for i in range(self.w):
                c = self.cells[j * self.w + i]
                x, y, n = self.x + i, self.y + j, self.name(c[0])
                w = os.path.basename(self.walls.get(c[3], ""))
                rgb = [0.0, 0.0, 0.0]
                if w == "ContainmentWallTile" and x % 5 == 1 and y % 3 != 2 and not self.solid(x, y):
                    rgb = [0.52, 0.76, 0.46]
                if c[6] > 0 and w:
                    rgb = [max(a, b) for a, b in zip(rgb, (0.20, 0.70, 0.13))]
                if n == "CageLampTile":
                    rgb = [1.06, 0.76, 0.44]
                elif n == "SpecimenTankTile":
                    kind, row = c[1] // 54, c[2] // 18
                    if row in (1, 2, 3) if kind < 2 else row == 4:
                        rgb = [0.13, 0.50, 0.08]
                elif n == "FacilityConsoleTile" and c[2] == 0:
                    rgb = [0.12, 0.42, 0.12]
                elif n == "WasteCaskTile" and c[1] // 18 == 6:
                    rgb = [0.14, 0.46, 0.04]
                elif n == "ContainmentLeverTile" and c[2] == 36:
                    rgb = [0.16, 0.30, 0.06]
                if max(rgb) > 0:
                    out.append((x, y, *rgb))
        for x, y0, y1 in self.falls():
            out += [(x, y, 0.12, 0.44, 0.05) for y in range(y0, y1 + 1)]
        return out

    def falls(self):
        """(column, from, to) of each fall of sludge: off a lip (half a block with sludge on one side and air on the other)."""
        out = []
        ax, ay, aw, ah = self.area
        for y in range(ay, ay + ah):
            for x in range(ax, ax + aw):
                c = self.at(x, y)
                if c and c[7] == 9 and self.name(c[0]) in ("RepositoryConcreteTile", "LeadPlatingTile"):
                    for d in (-1, 1):
                        s, o = self.at(x - d, y), self.at(x + d, y)
                        if s and s[6] > 0 and o and not self.solid(x + d, y):
                            y1 = y
                            while not self.solid(x + d, y1 + 1) and self.at(x + d, y1 + 1)[6] <= 0:
                                y1 += 1
                            out.append((x + d, y, y1))
        return out

    def sludge(self, x, y):
        top = self.at(x, y - 1)
        t = self.load(OWN + "Sludge/SludgeWaterStyle.png")
        f = (self.tick // 8) % 16
        if not (top and top[6] > 0) and not self.solid(x, y - 1):
            return t.crop((16, f * 80, 32, f * 80 + 16))
        return t.crop((16, f * 80 + 48 + (y % 2) * 16, 32, f * 80 + 64 + (y % 2) * 16))

    def layers(self, x0, y0, w, h, over=None):
        """(walls, tiles, sludge, the tiles' own light), unlit."""
        size = (w * 16, h * 16)
        back, tiles, water, glow = Image.new("RGBA", size, (8, 8, 12, 255)), Image.new("RGBA", size), Image.new("RGBA", size), Image.new("RGBA", size)
        for j in range(h):
            for i in range(w):
                c = self.at(x0 + i, y0 + j)
                if not c or c[3] <= 0:
                    continue
                t = self.load(self.walls[c[3]] + ".png") if c[3] in self.walls else self.load("%s/Wall_%d.png" % (self.vanilla, c[3]))
                if t:
                    ox, oy = min(0, i * 16 - 8), min(0, j * 16 - 8)
                    back.alpha_composite(t.crop((c[4] - ox, c[5] - oy, c[4] + 32, c[5] + 32)), (max(0, i * 16 - 8), max(0, j * 16 - 8)))
        if over:
            over(back, x0, y0)
        for j in range(h):
            for i in range(w):
                x, y = x0 + i, y0 + j
                c = self.at(x, y)
                if not c:
                    continue
                if c[6] > 0:
                    water.paste(self.sludge(x, y), (i * 16, j * 16))
                k = c[0]
                if k < 0 or k == 373:
                    continue
                n = self.names.get(k)
                if n:
                    dy = 36 if self.withered and n.endswith("OvergrowthTile") else FRAMES.get(os.path.basename(n), 0) * (self.tick // 14 % (4 if "Tank" in n else 2))
                    box = (c[1], c[2] + dy, c[1] + 16, c[2] + dy + 16)
                    t = self.load(n + ".png")
                    if t:
                        s = t.crop(box)
                        if c[7] == 9:
                            half = Image.new("RGBA", s.size)
                            half.paste(s.crop((0, 0, 16, 8)), (0, 8))
                            s = half
                        up = 8 if n.endswith("CageLampTile") and self.name((self.at(x, y - 1) or [-1])[0]) == "CatwalkTile" and j > 0 else 0
                        tiles.alpha_composite(s, (i * 16, j * 16 - up))
                    g = self.load(n + "_Glow.png")
                    if g:
                        glow.alpha_composite(g.crop(box), (i * 16, j * 16 - up))
                    continue
                t = self.load("%s/Tiles_%d.png" % (self.vanilla, k))
                if t:
                    s = t.crop((c[1], c[2], c[1] + 16, c[2] + 16))
                    if 0 < c[7] < 9:
                        px = s.load()
                        for v in range(16):
                            for u in range(16):
                                a, b = u // 2, v // 2
                                if {1: b < a, 2: b < 7 - a, 3: b > 7 - a, 4: b > a}[c[7]]:
                                    px[u, v] = (0, 0, 0, 0)
                    tiles.alpha_composite(s, (i * 16, j * 16 + (2 if k == 21 else 0)))
        for x, a, b in self.falls():
            t = self.load(OWN + "Sludge/SludgeWaterfallStyle.png")
            f = (self.tick // 4) % 16
            for y in range(a, b + 1):
                if x0 <= x < x0 + w and y0 <= y < y0 + h:
                    water.alpha_composite(t.crop((f * 32, 24 if y > a else 8, f * 32 + 16, 40 if y > a else 24)).resize((16, 16)), ((x - x0) * 16, (y - y0) * 16))
        water.putalpha(water.getchannel("A").point(lambda v: v * 6 // 10))
        return back, tiles, water, glow

    def shot(self, x0, y0, w, h, grid=None, over=None):
        im, tiles, water, glow = self.layers(x0, y0, w, h, over)
        grid = grid or self.light(self.sources(), ambient=AMBIENT)
        lm = self.lightmap(grid, x0, y0, w, h)
        im.alpha_composite(tiles)
        im.alpha_composite(water)
        im = ImageChops.multiply(im.convert("RGB"), lm).convert("RGBA")
        im.alpha_composite(glow)
        return im
