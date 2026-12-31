"""Draws the Hellish Data Center as it stands in a real world: the server test's dump of it (region_center.json and names_center.json, `--only batch98`, part `place`), with vanilla's textures (PNG) and the mod's
own, its lava, its lines of light, what is drawn on its walls, lit by its own lights the way vanilla spreads light. The numbers are the C# files' (CenterBlocks, CenterThings, CenterWalls, CenterBackdrops, CorePulse).

    v = View("region_center.json", "names_center.json", vanilla_dir)
    im = v.shot(x0, y0, w, h, time=0.0)            # map tiles; 16 px each
"""
import json
import math
import os
import re
import sys

from PIL import Image, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from region import Region  # noqa: E402

OWN = "Content/HellDataCenter/"
AMBIENT = (0.030, 0.022, 0.026)
CODE = open(OWN + "Generation/CenterLayout.cs", encoding="utf-8").read()
WHERE = {k: int(v) for k, v in re.findall(r"\b(\w+) = (\d+)", CODE.split("Rows = {")[0])}
FRAMES = {"ServerRackTile": (6, 9, 7), "TapeMainframeTile": (8, 5, 6), "CultConsoleTile": (4, 13, 3), "LogTerminalTile": (3, 20, 3), "HeatPumpTile": (8, 7, 7), "GreatFanTile": (8, 3, 8),
          "PartsConveyorTile": (8, 8, 4), "AscensionPodTile": (6, 11, 7), "OperatingRigTile": (8, 9, 6), "MindShelfTile": (4, 16, 5), "SteamOrganTile": (4, 14, 14), "CultBannerTile": (4, 17, 7), "CandleStandTile": (4, 7, 3)}
SIZE = {"ServerRackTile": 3, "TapeMainframeTile": 5, "CultConsoleTile": 4, "LogTerminalTile": 2, "HeatPumpTile": 6, "PowerPylonTile": 3, "GreatFanTile": 8, "PartsConveyorTile": 7, "AscensionPodTile": 4, "OperatingRigTile": 8,
        "MindShelfTile": 5, "SteamOrganTile": 14, "CultBannerTile": 2, "CandleStandTile": 2, "AscendedIdolTile": 6, "HellCrateTile": 2}
BEAT = {"ServerRackTile": 0.30, "AscensionPodTile": 0.18, "MindShelfTile": 0.35, "AscendedIdolTile": 0.45, "SteamOrganTile": 0.25}
SOLID = ("InfernalPlatingTile", "CultBrassTile", "HellGrateTile", "FelConduitTile")
SECONDS, SPEED, SECOND, FADE = 7.0, 90.0, 0.32, 0.85
# the Tesla coils (0.99.0): the lower left tile of each; TeslaCoilArt's: how a charge of 0 to 1 looks
COILS = [tuple(int(v) for v in q) for q in re.findall(r"new\((\d+), (\d+)\)", re.search(r"Point\[\] Coils = \{(.*?)\};", CODE).group(1))]
HUE = (34, 132, 255)                                                           # TeslaBolt.Hue: blue since 0.102.0; one that has fed is green (118, 228, 0), with TeslaCoil_FedLights.png


def ring(charge, k):
    return max(0.0, min(1.0, charge * 5 - k))


def shine(im, halo, x, y, w, h, colour, k):
    """SoftHalo stretched to w x h round (x, y), added."""
    if k <= 0.01:
        return
    t = halo.resize((int(w), int(h)), Image.BILINEAR)
    a = t.getchannel("A")
    lit = Image.merge("RGB", [ImageChops.multiply(ch, a).point(lambda v, c=c: int(v * c / 255 * k)) for ch, c in zip(t.convert("RGB").split(), colour)])
    x, y = int(x - w / 2), int(y - h / 2)
    box = (max(0, x), max(0, y), min(im.width, x + lit.width), min(im.height, y + lit.height))
    if box[2] > box[0] and box[3] > box[1]:
        im.paste(ImageChops.add(im.crop(box).convert("RGB"), lit.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))), box[:2])


def coil_lights(im, sheet, halo, x, y, charge, clock, tick, heat=0.0, who=0):
    """TeslaCoilArt.Draw without its lightning: the coil whose upper left corner is at (x, y) on the picture."""
    cell = lambda k: sheet.crop((k * 50, 0, k * 50 + 48, 144))                 # noqa: E731

    def lay(k, a):
        if a > 0.01:
            c = cell(k)
            c.putalpha(c.getchannel("A").point(lambda v: int(v * min(1.0, a))))
            page = Image.new("RGBA", im.size)
            page.paste(c, (x, y))
            im.paste(Image.alpha_composite(im.convert("RGBA"), page).convert(im.mode))
    lay(9, heat)
    shine(im, halo, x + 24, y + 76, 90, 150, (255, 110, 30), 0.35 * heat)
    for k in range(5):
        lit = ring(charge, k) ** 2
        shine(im, halo, x + 24, y + 103 - 16 * k, 86, 44, HUE, 0.34 * lit * (0.88 + 0.12 * math.sin(clock * 4 + k)))
        lay(k, lit)
    if charge >= 1:
        shine(im, halo, x + 24, y + 18, 150, 100, HUE, 0.55 * (0.72 + 0.28 * math.sin(clock * 9 + who)))
        lay(5 + tick // 4 % 4, 1.0)


class View(Region):
    def __init__(self, path, names, vanilla):
        super().__init__(path, vanilla)
        n = json.load(open(names))
        self.names = {int(k): v.replace("Cogpunk/", "", 1) for k, v in n["tiles"].items()}
        self.walls = {int(k): v.replace("Cogpunk/", "", 1) for k, v in n["walls"].items()}
        self.ax, self.ay, self.aw, self.ah = n["area"]
        self.line = n["hell"]                                              # Main.UnderworldLayer
        self.masks = {m[0]: re.findall(r'"([.ag]+)"', m[1]) for m in re.findall(r"string\[\] (\w+) = \{(.*?)\};", open(OWN + "Core/BackdropMasks.cs", encoding="utf-8").read(), re.S)}
        self.time, self.grids, self.shut = 0.0, None, True
        self.charge = lambda k, time: min(1.0, (time * 60 + (k * 251 + 90) % 690) % 690 / 600)      # each coil's own moment (TeslaCoilEntity.WakeAll); None: they are drawn by somebody else

    def name(self, k):
        return os.path.basename(self.names.get(k, ""))

    def wall(self, x, y):
        c = self.at(x, y)
        return os.path.basename(self.walls.get(c[3], "")) if c else ""

    def solid(self, x, y):
        c = self.at(x, y)
        if c is None:
            return True
        n = self.name(c[0])
        return n in SOLID if n else c[0] >= 0 and c[0] not in (21, 467, 637, 638, 634, 4, 19, 28, 185, 186, 187, 165, 373, 374, 443, 72)

    # ---- the clock ------------------------------------------------------------------------------------------------------------------------------------------

    def pulse(self, x, y):
        far = abs(x - self.ax - WHERE["RingX"]) + abs(y - self.ay - WHERE["RingY"])
        t = ((self.time - far / SPEED) / SECONDS) % 1 * SECONDS
        a, b = max(0.0, 1 - t / FADE), 0.0 if t < SECOND else max(0.0, 1 - (t - SECOND) / FADE) * 0.7
        return max(a * a, b * b)

    def flicker(self, x, y, speed=9.0):
        return 0.86 + 0.14 * math.sin(self.time * speed + x * 1.7 + y * 0.9) * math.sin(self.time * speed * 0.43 + x)

    @staticmethod
    def lamp(w, x, y):
        """CenterWall.Lamp."""
        if x < WHERE["Front"]:
            return 0
        if w == "InfernalPanelWallTile":
            return int(x % 12 == 4 and y % 8 == 2)
        if w == "CultMasonryWallTile":
            return 0 if x % 10 or y % 9 != 3 or (x - WHERE["RingX"]) ** 2 + (y - WHERE["RingY"]) ** 2 < 196 else 2 if x >= WHERE["CoreLeft"] and (x // 10 + y // 9) % 3 else 1
        if w == "LiftShaftWallTile":
            return int(x == 115 and y % 14 == 4 or x == 120 and y % 14 == 11)
        return 0

    # ---- light ------------------------------------------------------------------------------------------------------------------------------------------------

    def sources(self, beat):
        """Every light, the beat's part of it at `beat` (0 or 1) everywhere."""
        out = []
        for j in range(self.h):
            for i in range(self.w):
                c = self.cells[j * self.w + i]
                x, y, n, w = self.x + i, self.y + j, self.name(c[0]), self.wall(self.x + i, self.y + j)
                mx, my = x - self.ax, y - self.ay
                q = [0.0, 0.0, 0.0]

                def add(r, g, b, k=1.0):
                    q[0], q[1], q[2] = max(q[0], r * k), max(q[1], g * k), max(q[2], b * k)
                if c[6] < 0:                                               # lava (vanilla's own light), and the Underworld's where nothing is in its way
                    add(0.60, 0.36, 0.12)
                elif not self.solid(x, y) and (c[3] == 0 or w == "HellWindowWallTile") and y > self.line:
                    add(0.55, 0.33, 0.11)
                if n in SIZE:
                    kind, col, row = c[1] // 18 // SIZE[n], c[1] // 18 % SIZE[n], c[2] // 18
                else:
                    kind = col = 0
                    row = c[2] // 18
                if n == "HellGrateTile":
                    add(0.78, 0.32, 0.09, 0.85)
                elif n == "FelConduitTile":
                    add(0.20, 0.62, 0.09, 0.42 + 0.58 * beat)
                elif n == "FundamentalStoneTile" and c[2] // 18 < 5:
                    add(0.14, 0.30, 0.62)
                elif n == "ServerRackTile":
                    if kind == 2 and row in (3, 4):
                        add(0.14, 0.50, 0.08)
                    elif kind != 3 and col == 1 and 1 <= row <= 5:
                        add(0.12, 0.30, 0.07, 0.6 + 0.4 * beat)
                elif n == "TapeMainframeTile" and row in (2, 4):
                    add(0.12, 0.26, 0.07)
                elif n == "CultConsoleTile" and row < 2:
                    add(0.13, 0.44, 0.09)
                elif n == "LogTerminalTile" and row == 0:
                    add(0.18, 0.55, 0.10)
                elif n == "HeatPumpTile" and col < 3 and 3 <= row <= 5:
                    add(0.72, 0.30, 0.07)
                elif n == "PowerPylonTile" and col == 1 and row <= 6 and self.charge:
                    full = self.charge(min(range(len(COILS)), key=lambda q: abs(COILS[q][0] + 1 - mx) + abs(COILS[q][1] - my)), 0.3)
                    if row >= 2:
                        add(0.26, 0.60, 0.06, ring(full, 6 - row))
                    elif full >= 1:
                        add(0.55, 1.05, 0.20, 0.86)
                elif n == "GreatFanTile" and 2 <= col <= 5 and 2 <= row <= 5:
                    add(0.60, 0.22, 0.06, 0.86)
                elif n == "PartsConveyorTile" and col == 3 and row == 0:
                    add(0.16, 0.48, 0.10)
                elif n == "AscensionPodTile" and (1 <= row <= 5 if kind < 3 else row == 6):
                    add(0.15, 0.58, 0.09, 0.8 + 0.2 * beat if kind < 3 else 0.4)
                elif n == "OperatingRigTile" and row == 1 and col in (3, 4):
                    add(0.86, 0.82, 0.62)
                elif n == "MindShelfTile" and row in (1, 3) and 1 <= col <= 3:
                    add(0.14, 0.48, 0.08, 0.6 + 0.4 * beat)
                elif n == "AscendedIdolTile" and (row in (2, 3) and col in (0, 5) or row == 4 and col in (2, 3)):
                    add(0.32, 0.66, 0.16, 0.55 + 0.45 * beat)
                elif n == "SteamOrganTile":
                    if row == 7 or row == 1 and col in (6, 7):
                        add(0.22, 0.56, 0.10, 0.65 + 0.35 * beat)
                    elif row in (11, 12) and col in (1, 2, 11, 12):
                        add(0.62, 0.25, 0.07, 0.86)
                elif n == "CandleStandTile" and row == 0:
                    add(0.44, 0.88, 0.18, 0.86)
                elif n == "HellCrateTile" and kind == 2 and row == 1:
                    add(0.09, 0.32, 0.05)
                elif n == "FelLanternTile" and row == 0:
                    add(0.52, 0.98, 0.34, 0.86)
                elif n == "EmberLampTile" and row == 0:
                    add(1.02, 0.60, 0.28, 0.6 if (x * 7 + y * 13) % 6 == 0 else 0.86)
                elif n == "HellStrandTile" and c[1] >= 90:
                    add(0.10, 0.34, 0.05, 0.35 + 0.65 * beat)
                if w and not self.solid(x, y):
                    if w == "ServerRackWallTile" and (x + y * 2) % 4 == 0:
                        add(0.26, 0.44, 0.24, 0.7 + 0.3 * beat)
                    elif w == "ScorchedBrickWallTile" and (x * 3 + y) % 5 == 0:
                        add(0.46, 0.24, 0.13)
                    elif w == "StainedGlassWallTile":
                        add(0.42, 0.62, 0.16, 0.72 + 0.28 * beat)
                    if self.lamp(w, mx, my):
                        add(*((1.00, 0.64, 0.36) if self.lamp(w, mx, my) == 1 else (0.58, 0.98, 0.42)))
                    if mx < WHERE["Front"]:
                        if (mx - WHERE["SigilX"] - 6) ** 2 + (my - WHERE["SigilY"] - 6) ** 2 < 22:
                            add(0.72, 0.60, 0.16, 0.6 + 0.4 * beat)
                    elif mx >= WHERE["CoreLeft"]:
                        cx, cy = mx - WHERE["RingX"], my - WHERE["RingY"]
                        if 92 <= cx * cx + cy * cy <= 132 or -8 <= cx <= 7 and cy == -14:
                            add(0.26, 0.74, 0.12, 0.55 + 0.45 * beat)
                        elif cx in (-1, 0) and cy < -14 and cy % 3 == 0:
                            add(0.18, 0.52, 0.09, 0.62)
                        elif 20 <= cx * cx + cy * cy < 60 and (cx + cy * 2) % 3 == 0:
                            add(0.16, 0.34, 0.36)
                if self.shut and WHERE["GateLeft"] <= mx <= WHERE["GateRight"] and WHERE["GateTop"] <= my <= WHERE["GateBottom"]:
                    add(0.80, 0.95, 0.20, 0.9)
                if max(q) > 0:
                    out.append((x, y, *q))
        return out

    def lit(self, x0, y0, w, h):
        """The light map: between the beat's dark and its bright, by where it is now."""
        if self.grids is None:
            self.grids = [self.light(self.sources(b), ambient=AMBIENT) for b in (0.0, 1.0)]
        im = Image.new("RGB", (w, h))
        px = im.load()
        for j in range(h):
            for i in range(w):
                x, y = x0 + i, y0 + j
                if not (0 <= x - self.x < self.w and 0 <= y - self.y < self.h):
                    continue
                a, b, k = self.grids[0][y - self.y][x - self.x], self.grids[1][y - self.y][x - self.x], self.pulse(x, y)
                px[i, j] = tuple(min(255, int((p + (q - p) * k) * 255)) for p, q in zip(a, b))
        return im.resize((w * 16, h * 16), Image.BILINEAR)

    # ---- pictures -----------------------------------------------------------------------------------------------------------------------------------------------

    def hell(self, x0, y0, w, h):
        """The Underworld's own background as vanilla lays it (decompiled Main.DrawUnderworldBackgroudLayer, the first set): five planes, the farther the slower; the picture is the screen."""
        im = Image.new("RGBA", (w * 16, h * 16), (0, 0, 0, 255))
        sw, sh = im.size
        left, top = x0 * 16, y0 * 16
        cx, cy = left + sw // 2, top + sh // 2
        line = self.line * 16
        for layer in (4, 3, 2, 1, 0):
            t = self.load("%s/UW_%d.png" % (self.vanilla, layer))
            if t is None:
                continue
            if layer == 1:
                f = int(self.time * 8) % 4
                t = t.crop(((f >> 1) * (t.width // 2), f % 2 * (t.height // 2), (f >> 1) * (t.width // 2) + t.width // 2, f % 2 * (t.height // 2) + t.height // 2))
            scale = 0.5 if layer == 4 else 1.3
            zero = {1: 175, 2: 100, 3: 75}.get(layer, 0)
            deep = 1 / (layer * 2 + 3)
            key = ("scaled", layer, int(self.time * 8) % 4 if layer == 1 else 0)
            if key not in self.tex:
                self.tex[key] = t.resize((round(t.width * scale), round(t.height * scale)), Image.BILINEAR)
            t = self.tex[key]
            ox, oy = t.width // 2, t.height // 2
            y = math.floor((line + oy - cy) * deep + cy - top - oy + zero)
            x = math.floor((ox - cx) * deep + cx - left - ox) % t.width - t.width
            while x < sw:
                box = (max(0, -x), max(0, -y), min(t.width, sw - x), min(t.height, sh - y))
                if box[2] > box[0] and box[3] > box[1]:
                    im.alpha_composite(t.crop(box), (max(0, x), max(0, y)))
                x += t.width
            if layer == 0 and y + t.height < sh:
                im.paste((11, 3, 7, 255), (0, max(0, y + t.height), sw, sh))
        return im

    def frame_row(self, n, tick):
        many, ticks, rows = FRAMES[n]
        return tick // ticks % many * rows * 18

    def shot(self, x0, y0, w, h, time=0.0, over=None, light=None):
        """A picture of w x h tiles from the map's (x0, y0) (it may begin outside it); over(im, x0, y0): what else is there, under the light."""
        self.time, tick = time, int(time * 60)
        x0, y0 = x0 + self.ax, y0 + self.ay
        size = (w * 16, h * 16)
        back, glow = Image.new("RGBA", size), Image.new("RGBA", size)
        for j in range(h):
            for i in range(w):
                c = self.at(x0 + i, y0 + j)
                if not c or c[3] <= 0:
                    continue
                t = self.load(self.walls[c[3]] + ".png") if c[3] in self.walls else self.load("%s/Wall_%d.png" % (self.vanilla, c[3]))
                if t:
                    ox, oy = min(0, i * 16 - 8), min(0, j * 16 - 8)
                    piece = t.crop((c[4] - ox, c[5] - oy, c[4] + 32, c[5] + 32))
                    back.alpha_composite(piece, (max(0, i * 16 - 8), max(0, j * 16 - 8)))
        for j in range(h):
            for i in range(w):
                self.on_wall(back, glow, x0 + i, y0 + j, i * 16, j * 16, tick)
        tiles, lava = Image.new("RGBA", size), Image.new("RGBA", size)
        for j in range(h):
            for i in range(w):
                self.tile(tiles, glow, lava, x0 + i, y0 + j, i * 16, j * 16, tick)
        if over:
            over(tiles, x0 - self.ax, y0 - self.ay)
        lm = light or self.lit(x0, y0, w, h)
        ground = self.hell(x0, y0, w, h)
        for layer in (back, tiles):
            rgb = ImageChops.multiply(layer.convert("RGB"), lm)
            ground.paste(rgb, (0, 0), layer.getchannel("A"))
            if layer is back:
                ground.alpha_composite(self.behind(glow))
        ground.alpha_composite(lava)
        ground.alpha_composite(glow)
        self.shield(ground, x0, y0, tick)
        for k, (cx, cy) in enumerate(COILS if self.charge else ()):
            px, py = (cx + self.ax - x0) * 16, (cy + self.ay - 8 - y0) * 16
            if -48 < px < size[0] and -144 < py < size[1]:
                coil_lights(ground, self.load(OWN + "Coils/TeslaCoil_Lights.png"), self.load("Assets/Effects/SoftHalo.png"), px, py, self.charge(k, time), time, tick, who=cx)
        return ground

    def shield(self, im, x0, y0, tick):
        """The bubble round the sealed stone (FundamentalStoneTile.SpecialDraw): added onto what is there."""
        left, top = self.ax + WHERE["StoneX"], self.ay + WHERE["StoneFloor"] - 6
        px, py = (left - x0) * 16 - 34, (top - y0) * 16 - 40
        art = self.load("Content/Secrets/FundamentalShield.png")
        if not art or px + 132 <= 0 or py + 136 <= 0 or px >= im.width or py >= im.height:
            return
        f = art.crop((0, tick // 6 % 6 * 138, 132, tick // 6 % 6 * 138 + 136))
        k = 0.55 * (0.8 + 0.2 * math.sin(self.time * 2.4 + left * 0.31))
        add = Image.new("RGB", im.size)
        add.paste(f.convert("RGB").point(lambda c: int(c * k)), (px, py), f.getchannel("A"))
        im.paste(ImageChops.add(im.convert("RGB"), add))

    def behind(self, glow):
        """What shines on the walls lies under the tiles: kept apart while they are drawn."""
        w, self.wall_glow = self.wall_glow, None
        return w

    def on_wall(self, back, glow, x, y, px, py, tick):
        if getattr(self, "wall_glow", None) is None:
            self.wall_glow = Image.new("RGBA", back.size)
        w = self.wall(x, y)
        if not w:
            return
        mx, my = x - self.ax, y - self.ay
        wide = 4 if w == "StainedGlassWallTile" else 5
        t = self.load(OWN + "Walls/%s_Glow.png" % w)
        if t:
            k = 1.0
            if w == "ServerRackWallTile":
                own = x * 7919 + y * 104729
                s = math.floor((self.time * (0.9 + (own & 7) * 0.13) + (own & 63) * 0.31) * 2) * 12.9898 + (own & 1023)
                n = math.sin(s) * 43758.547 % 1
                k = min(1.0, 0.30 + 0.55 * n + 0.5 * self.pulse(x, y))
            elif w == "ScorchedBrickWallTile":
                k = 0.55 + 0.45 * math.sin(self.time * 1.1 + x * 0.61 + y * 0.37)
            elif w == "StainedGlassWallTile":
                k = 0.72 + 0.28 * self.pulse(x, y)
            self.lay(self.wall_glow, t, (mx % wide * 16, my % 3 * 16), px, py, k)
        if w in ("HellWindowWallTile", "StainedGlassWallTile"):
            a = 0 if self.wall(x - 1, y) != w else 2 if self.wall(x + 1, y) != w else 1
            b = 0 if self.wall(x, y - 1) != w else 2 if self.wall(x, y + 1) != w else 1
            if (a, b) != (1, 1):
                self.lay(back, self.load(OWN + "Walls/WindowFrame.png"), (a * 18, b * 18), px, py)
        beat = self.pulse(x, y)
        if mx < WHERE["Front"]:
            self.picture(back, "Sigil", "FrontSigil", mx - WHERE["SigilX"], my - WHERE["SigilY"], px, py, 0, 0, 0.70 + 0.30 * beat)
        elif mx >= WHERE["RingX"] - 24:
            trunk = mx - WHERE["RingX"] in (-1, 0) and my < WHERE["RingY"] - 14
            self.picture(back, "Cradle", "CoreCradle", mx - WHERE["RingX"] + 24, my - WHERE["RingY"] + 52, px, py, 0, 0, max(beat, 0.62 + 0.38 * math.sin((my + self.time * 9) * math.tau / 7)) if trunk else 0.55 + 0.45 * beat)
            f = tick // 5 % 12
            self.picture(back, "Draw", "CoreDraw", mx - WHERE["RingX"] + 8, my - WHERE["RingY"] + 8, px, py, f % 4 * 256, f // 4 * 256, 0.75 + 0.25 * beat)
            f = tick // 7 % 12
            self.picture(back, "Ring", "CoreRing", mx - WHERE["RingX"] + 13, my - WHERE["RingY"] + 13, px, py, f % 4 * 416, f // 4 * 416, 0.62 + 0.38 * beat)
        lamp = self.lamp(w, mx, my)
        if lamp:
            self.lay(back, self.load(OWN + "Walls/WallSconce.png"), ((lamp - 1) * 18, 0), px, py)
            self.lay(self.wall_glow, self.load(OWN + "Walls/WallSconce_Glow.png"), ((lamp - 1) * 18, 0), px, py, 0.9)

    def picture(self, back, mask, name, col, row, px, py, left, top, shine):
        m = self.masks[mask]
        if not (0 <= row < len(m) and 0 <= col < len(m[0])) or m[row][col] == ".":
            return
        at = (left + col * 16, top + row * 16)
        if name != "CoreDraw":
            self.lay(back, self.load(OWN + "Core/%s.png" % name), at, px, py)
        if m[row][col] == "g":
            self.lay(self.wall_glow, self.load(OWN + "Core/%s_Glow.png" % name), at, px, py, shine)

    @staticmethod
    def lay(im, t, at, px, py, k=1.0):
        s = t.crop((at[0], at[1], at[0] + 16, at[1] + 16))
        if k < 1:
            s.putalpha(s.getchannel("A").point(lambda v: int(v * k)))
        im.alpha_composite(s, (px, py))

    def tile(self, tiles, glow, lava, x, y, px, py, tick):
        c = self.at(x, y)
        if not c:
            return
        if c[6] < 0:
            top = self.at(x, y - 1)
            t = self.load("%s/Misc_water_1.png" % self.vanilla)                        # Images/Misc/water_1: 16 moments of 80 px, the surface first, what lies under it from 48 px on (LiquidRenderer)
            f = (tick // 12) % 16 * 80
            s = t.crop((16, f, 32, f + 16) if not (top and top[6] < 0) and not self.solid(x, y - 1) else (16, f + 48 + y % 2 * 16, 32, f + 64 + y % 2 * 16)).convert("RGBA")
            lava.alpha_composite(s, (px, py))
        k = c[0]
        if k < 0 or k == 373:
            return
        n = self.names.get(k)
        if not n:
            t = self.load("%s/Tiles_%d.png" % (self.vanilla, k))
            if t and k != 634:
                s = t.crop((c[1], c[2], c[1] + 16, c[2] + 16))
                if 0 < c[7] < 9:
                    q = s.load()
                    for v in range(16):
                        for u in range(16):
                            a, b = u // 2, v // 2
                            if {1: b < a, 2: b < 7 - a, 3: b > 7 - a, 4: b > a}[c[7]]:
                                q[u, v] = (0, 0, 0, 0)
                tiles.alpha_composite(s, (px, py + (2 if k == 21 and py + 18 <= tiles.height else 0)))
            return
        b = os.path.basename(n)
        fx, fy = c[1], c[2] + (self.frame_row(b, tick) if b in FRAMES else 0)
        if b == "LogTerminalTile":
            fx %= 36
        if b == "FundamentalStoneTile":
            fy = c[2]
        up = 8 if b in ("FelLanternTile", "EmberLampTile") and self.name((self.at(x, y - 1 - c[2] // 18) or [-1])[0]) == "HellCatwalkTile" and py >= 8 else 0
        self.lay(tiles, self.load(n + ".png"), (fx, fy), px, py - up)
        if b == "FelConduitTile":
            m = sum(bit for bit, (dx, dy) in ((1, (0, -1)), (2, (-1, 0)), (4, (1, 0)), (8, (0, 1))) if self.name((self.at(x + dx, y + dy) or [-1])[0]) == b)
            self.lay(tiles, self.load(n + "_Line.png"), (m * 18, 0), px, py)
            self.lay(glow, self.load(n + "_Glow.png"), (m * 18, 0), px, py, 0.42 + 0.58 * self.pulse(x, y))
            return
        g = self.load(n + "_Glow.png")
        if g:
            s = 1 - BEAT.get(b, 0) + BEAT.get(b, 0) * self.pulse(x, y)
            if b in ("FelLanternTile", "EmberLampTile"):
                s = self.flicker(x, y, 5.0)
            elif b == "HellStrandTile":
                s = 0.35 + 0.65 * self.pulse(x, y)
            self.lay(glow, g, (fx, fy), px, py - up, s)
