"""The Fungimancer's fight as the mod draws it (0.82.0): the real glowing mushroom cave the server test recorded, and his things on it: the code of Content/Bosses/Fungimancer
in Python (its constants read from the source), its shaders through tools/fx-bench. Used by update_0_82_0_sim.py."""
import json
import math
import os
import pickle
import random
import re
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import conductor_view as cv  # noqa: E402
import facility_view as fv  # noqa: E402
from conductor_view import Stage, cached, premultiplied, snap  # noqa: E402

HOME = "Content/Bosses/Fungimancer/"
NOISE = "Assets/Effects/PlasmaNoise.png"
GLOW = {70: (0.0, 0.29, 1.0), 71: (0.0, 0.29, 1.0), 72: (0.0, 0.29, 1.0), 190: (0.0, 0.29, 1.0), 528: (0.0, 0.25, 0.85), 4: (1.0, 0.95, 0.8)}
SOFT = {3, 4, 5, 12, 24, 28, 51, 52, 61, 62, 71, 72, 73, 74, 84, 105, 135, 165, 178, 184, 185, 186, 187, 227, 314, 373, 519, 528}


class Cave(fv.View):
    def __init__(self, trace, vanilla):
        super().__init__(os.path.join(trace, "region_fungi.json"), os.path.join(trace, "names_fungi.json"), vanilla)
        self.floor = json.load(open(os.path.join(trace, "names_fungi.json")))["street"]
        path = os.path.join(trace, "light_fungi.pickle")
        if os.path.exists(path) and os.path.getmtime(path) > os.path.getmtime(os.path.join(trace, "region_fungi.json")):
            self.grid = pickle.load(open(path, "rb"))
        else:
            self.grid = self.light(self.sources(), ambient=(0.20, 0.21, 0.30))
            pickle.dump(self.grid, open(path, "wb"))

    def solid(self, x, y):
        c = self.at(x, y)
        return True if c is None else c[0] >= 0 and c[0] not in SOFT

    def sources(self):
        return [(self.x + i, self.y + j, *GLOW[c[0]]) for j in range(self.h) for i in range(self.w) for c in (self.cells[j * self.w + i],) if c[0] in GLOW]

    def ground(self, x0, y0, w, h):
        """What stands there without light (the biome's own cave wall behind it, Main.DrawBackground's style 2), and its light, one px a tile."""
        def behind(back, *_):
            far = self.load("%s/Background_65.png" % self.vanilla).crop((16, 0, 144, 96))
            under = Image.new("RGBA", back.size, (8, 10, 20, 255))
            for y in range(-((y0 * 16 // 2) % 96), h * 16, 96):
                for x in range(-((x0 * 16 // 2) % 128), w * 16, 128):
                    under.paste(far, (x, y))
            open_ = Image.new("L", (w, h))
            open_.putdata([255 if (lambda c: not c or c[3] <= 0)(self.at(x0 + i, y0 + j)) else 0 for j in range(h) for i in range(w)])
            back.paste(under, (0, 0), open_.resize(back.size, Image.NEAREST))
        back, tiles, _, glow = self.layers(x0, y0, w, h, behind)
        back.alpha_composite(tiles)
        back.alpha_composite(glow)
        lm = Image.new("RGB", (w, h))
        inside = lambda i, j: 0 <= y0 - self.y + j < self.h and 0 <= x0 - self.x + i < self.w      # noqa: E731
        lm.putdata([tuple(min(255, int(v * 255)) for v in (self.grid[y0 - self.y + j][x0 - self.x + i] if inside(i, j) else (0, 0, 0))) for j in range(h) for i in range(w)])
        return back.convert("RGB"), lm


SPECTRUM = [tuple(int(v) for v in m) for m in re.findall(r"new\((\d+), (\d+), (\d+)\)", re.search(r"Color\[\] Colors = \{(.*?)\};", open(HOME + "Projectiles/FungimancerProjectiles.cs", encoding="utf-8").read(), re.S).group(1))]
TABLE = tuple(v / 255.0 for c in SPECTRUM for v in c)


# ---- numbers out of the code -------------------------------------------------------------------------------------------------------------------------------

def consts(*paths):
    """`const` ints and floats of C# files, worked out."""
    out = {}
    for p in paths:
        for m in re.finditer(r"const (?:int|float|byte) ([^;]+);", open(p, encoding="utf-8-sig").read()):
            for part in re.split(r",(?![^(]*\))", m.group(1)):
                if "=" in part:
                    k, v = (s.strip() for s in part.split("=", 1))
                    v = re.sub(r"(?<=[\d.])f\b", "", v).replace("MathHelper.Pi", "math.pi").replace("(int)", "int").replace("Math.", "")
                    try:
                        out.setdefault(k, eval(v, {"math": math, "int": int, "Min": min, "Max": max}, out))
                    except Exception:
                        pass
    return out


A = consts(HOME + "MushroomArtData.cs")
B = consts(HOME + "Fungimancer.cs")
R = consts(HOME + "FungimancerRigData.cs")
T = consts(HOME + "NPCs/ToadstoolRigData.cs")
LAS = dict(Telegraph=36, BeamTicks=12, Fade=14, HalfLength=1500.0, Width=14.0)
PRI = dict(Telegraph=45, Sweep=8, BeamTicks=14, Fade=10, HalfWidth=1920.0, HalfHeight=1200.0, BeamWidth=32.0)
CLOUD = [int(v) for v in re.search(r"Width = \{([^}]*)\}", open(HOME + "Projectiles/SporeCloudData.cs").read()).group(1).split(",")], \
    [int(v) for v in re.search(r"Height = \{([^}]*)\}", open(HOME + "Projectiles/SporeCloudData.cs").read()).group(1).split(",")]
LIFE = {"RainbowSpore": 420, "MushroomMissile": 360, "MushroomBlast": 54, "PolymorphBolt": 240, "RainbowLaser": 62, "ChannelBlast": 86, "PrismVolley": 77, "SporeCloud": 90}
for name, path in (("LAS", "FungimancerProjectiles"), ("PRI", "PrismVolley")):      # the numbers above are the code's, or this stops
    text = open(HOME + "Projectiles/%s.cs" % path, encoding="utf-8").read()
    want = "Telegraph = 36, BeamTicks = 12, Fade = 14" if name == "LAS" else "Telegraph = 45, Sweep = 8, BeamTicks = 14, Fade = 10"
    assert want in text, "the lasers' timing has changed: see fungi_view.py"
LIGHT = lambda c, k: tuple(v / 255.0 * k for v in c)                                   # noqa: E731
PINK, ORCHID, CYAN, RED, SPOT, TEAL, PALE, LIME = (248, 184, 248), (228, 112, 230), (67, 221, 248), (206, 74, 56), (250, 246, 230), (4, 155, 157), (196, 250, 214), (140, 228, 88)
FX = "Assets/Effects/"


def hue(i):
    return SPECTRUM[int(i) % 8]


def art(st, name, box, x, y, c=(255, 255, 255, 255), flip=False):
    """A cell of one of his sheets, its corner at (x, y) on the stage, on the 2 px grid."""
    from PIL import ImageOps

    def make():
        im = cached(("sheet", name), lambda: Image.open(HOME + name + ".png").convert("RGBA")).crop(box)
        return premultiplied(ImageOps.mirror(im) if flip else im)
    rgb, a = cached(("art", name, box, flip), make)
    st.put(rgb, a, snap(x), snap(y), c)


def lit(l, k=0.0):
    """The world's light on a sprite, `k` of the way to full."""
    return tuple(min(255, int(v + (255 - v) * k)) for v in l) + (255,)


class Motes:
    """SporeArt's spores, sparks and chips."""

    def __init__(self, seed=5):
        self.rng, self.all, self.puffs = random.Random(seed), [], []

    def circle(self, r, q=None):
        a, d = self.rng.random() * math.tau, math.sqrt(self.rng.random())
        return math.cos(a) * d * r, math.sin(a) * d * (r if q is None else q)

    def edge(self, r):
        a = self.rng.random() * math.tau
        return math.cos(a) * r, math.sin(a) * r

    def add(self, kind, x, y, vx, vy, life, c):
        drag, lift = {"spore": (0.95, 0.012), "spark": (0.93, 0.0), "chip": (0.985, -0.26)}[kind]
        self.all.append([kind, x, y, vx, vy, 0, life, c, drag, lift, self.rng.random() * math.tau])
        del self.all[:-360]

    def burst(self, x, y, n, speed, round_=8):
        for k in range(n):
            (ax, ay), (vx, vy) = self.circle(round_), self.circle(speed)
            self.add("spore", x + ax, y + ay, vx, vy - 0.4, self.rng.randrange(34, 78), CYAN if k % 4 == 3 else PINK if k % 2 == 0 else ORCHID)

    def shatter(self, x, y, n, speed, cap, spot):
        for k in range(n):
            (ax, ay), (vx, vy) = self.circle(9, 7), self.circle(speed, speed * 0.7)
            self.add("chip", x + ax, y + ay, vx, vy - speed * 0.55, self.rng.randrange(26, 46), spot if k % 3 == 2 else cap)

    def puff(self, x, y, hx, hy, life, dense):
        self.puffs.append([x, y, hx, hy, 1, life, dense, self.rng.random()])

    def tick(self):
        for m in self.all:
            m[5] += 1
            m[3] *= m[8]
            m[4] = m[4] * m[8] - m[9]
            if m[0] == "spore":
                m[3] += math.sin(m[5] * 0.11 + m[10]) * 0.035
            m[1] += m[3]
            m[2] += m[4]
        self.all = [m for m in self.all if m[5] < m[6]]
        for p in self.puffs:
            p[4] += 1
        self.puffs = [p for p in self.puffs if p[4] <= p[5]]

    def draw(self, st, light):
        for kind, x, y, _, _, age, life, c, _, _, turn in self.all:
            t = age / life
            px, py = st.at(x, y)
            px, py = snap(px), snap(py)
            if not (-20 < px < st.w + 20 and -20 < py < st.h + 20):
                continue
            if kind == "chip":
                side = 4 if t < 0.6 else 2
                l = lit(light(x, y), 0.35)
                st.put(Image.new("RGB", (side, side), tuple(a * b // 255 for a, b in zip(c, l))), Image.new("L", (side, side), 255), px, py)
                continue
            k = min(1.0, (1 - t) * 2.4)
            if kind == "spore":
                k *= 0.62 + 0.38 * math.sin(age * 0.23 + turn)
                st.halo(px + 1, py + 1, 14, c, k * 0.34)
            side = 4 if kind == "spark" and t < 0.4 else 2
            w = 0.35 * (1 - t)
            st.put(Image.new("RGB", (side, side), tuple(int((v + (255 - v) * w) * k) for v in c)), None, px, py, (255, 255, 255, 0))


class Magic:
    """What SporeArt draws with shaders. `ask` for every picture first, `run` once, then `draw`."""

    def __init__(self, exe):
        import update_0_78_0_sim as later
        self.b = later.Bench(exe)

    def run(self):
        self.b.run()

    def pair(self, key, fx, body, light, w, h, **v):
        for tech, blend in ((body, "alpha"), (light, "add")):
            if tech:
                self.b.ask(key + tech, FX + fx + ".fxc", tech, w, h, blend, ((1, NOISE),), uCalm=0, uColors=TABLE, **v)

    def lay(self, st, key, tech, x, y, add):
        im = self.b.get(key + tech)
        if add:
            st.put(im.convert("RGB"), None, x, y, (255, 255, 255, 0))
        else:
            im = im.convert("RGBA")
            st.put(im.convert("RGB"), im.getchannel("A"), x, y)

    # a cloud of spores (SporeArt.Gas)
    def gas(self, key, hx, hy, age, burst, thin, dense, seed):
        w, h = int(hx * 4.6 + 24) // 4 * 4, int(hy * 4.6 + 24) // 4 * 4
        self.pair(key, "SporeMist", "Mist", "MistLight", w, h, uTime=age / 60, uSeed=seed, uQuad=(w, h), uHalf=(hx, hy), uBurst=burst, uThin=thin, uDense=dense)
        return w, h

    def mist(self, q, st=None):
        age = LIFE["SporeCloud"] - q["left"]
        at = max(0.0, min(12.999, age / 6 - 0.5))
        k = int(at)
        hx, hy = ((c[k] + (c[k + 1] - c[k]) * (at - k)) / 2 for c in CLOUD)
        thin = max(0.0, min(1.0, (age - 58) / 32))
        if thin >= 1:
            return
        key = "mist%d_%d" % (q["i"] % 7, age)
        w, h = self.gas(key, hx, hy, age, 1 - math.exp(-age / 5), thin, 0.60, (q["i"] % 7) * 0.381966 % 1)
        return key, "Mist", "MistLight", w, h

    def puff(self, p):
        x, y, hx, hy, age, life, dense, seed = p
        thin = max(0.0, min(1.0, (age / life - 0.28) / 0.72))
        if thin >= 1:
            return None
        key = "puff%.3f_%d" % (seed, age)
        w, h = self.gas(key, hx, hy, age, 1 - math.exp(-age / 3.2), thin, dense, seed)
        return key, "Mist", "MistLight", w, h

    def blast(self, q, radius, life, rainbow):
        age = life - q["left"]
        seed = q["i"] * 0.381966 % 1
        key = "blast%d_%s_%d" % (q["i"], q["k"], age)
        w, h = int(radius * 2.5) // 4 * 4, int(radius * 2.9) // 4 * 4
        at = (w / 2, round(radius * 1.72))
        v = dict(uAge=(age + 0.5) / 60, uLife=life / 60, uRadius=radius, uSeed=seed, uPrism=int(rainbow), uRing=2300 if rainbow else 0)
        self.pair(key, "SporeBlast", "BlastCloud", None if rainbow else "BlastLight", w, h, uQuad=(w, h), uAt=at, **v)
        if rainbow:
            self.pair(key, "SporeBlast", None, "BlastLight", 2200, 1400, uQuad=(2200, 1400), uAt=(1100, 700), **v)
        return key, w, h, at

    def reach(self, q):
        side = int(125 * 2 + 22) // 4 * 4
        fuse = 1 - q["left"] / 36 + 0.001
        key = "reach%d" % q["left"]
        self.pair(key, "SporeBlast", "Reach", None, side, side, uAge=fuse * 36 / 60, uLife=36 / 60, uRadius=125, uQuad=(side, side), uAt=(side / 2, side / 2), uSeed=0)
        return key, side

    def ray(self, q, st_w, st_h, cam):
        age = LIFE["RainbowLaser"] - q["left"]
        burning, after = age - 36, age - 48
        open_ = 0.0 if burning < 0 or after >= 0 else 1 + 0.55 * max(0.0, 1 - burning / 4)
        if -3 <= after < 0:
            open_ *= 0.7
        gone = 0.0 if after < 0 else max(0.01, min(1.0, (after + 1) / 14))
        a = q["a"][0]
        dx, dy = math.cos(a), math.sin(a)
        cx, cy = q["x"] - cam[0], q["y"] - cam[1]
        # the part of it on the stage, on a quad as long as the stage's diagonal
        length = int(math.hypot(st_w, st_h) + 500) // 64 * 64
        mid = (st_w / 2 - cx) * dx + (st_h / 2 - cy) * dy
        start = mid - length / 2
        key = "ray%d_%d" % (q["i"], age)
        self.pair(key, "PrismBeams", "Ray", "RayLight", length, 200, uTime=age / 60, uSeed=q["i"] * 0.381966 % 1, uQuad=(length, 200), uFrom=1500 + start, uAt=(cx + dx * start, cy + dy * start), uDir=(dx, dy),
                  uWide=16, uClose=min(1, max(0, age / 36)), uOpen=open_, uGone=gone)
        return key, length, (cx + dx * start, cy + dy * start), (dx, dy)

    def draw_ray(self, st, got):
        key, length, (ax, ay), (dx, dy) = got
        for tech, add in (("RayLight", True), ("Ray", False)):
            im = self.b.get(key + tech).convert("RGBA").transform((st.w, st.h), Image.AFFINE, (dx, dy, -(ax * dx + ay * dy), -dy, dx, -(-ax * dy + ay * dx) + 100), Image.NEAREST)
            st.put(im.convert("RGB"), None if add else im.getchannel("A"), 0, 0, (255, 255, 255, 0 if add else 255))

    def comb(self, q, w, h, cam):
        age = LIFE["PrismVolley"] - q["left"]
        p = int(q["a"][0])
        slant = 0 if p < 2 else (-math.pi / 6 if p % 2 == 0 else math.pi / 6)
        down = 1 if p in (0, 2, 3) else -1
        d = (math.sin(slant), math.cos(slant) * down)
        n = (abs(d[1]), -math.copysign(1, d[1]) * d[0])
        period = 32 + abs(n[0]) * 20 + abs(n[1]) * 42 + 20
        reach = abs(d[0]) * 1920 + abs(d[1]) * 1200
        burning, after = age - 45, age - 67
        key = "comb%d_%d_%d_%d" % (q["i"], p, int(q["a"][1] * 10), age)
        self.pair(key, "PrismBeams", "Comb", "CombLight", w, h, uTime=age / 60, uSeed=0, uQuad=(w, h), uCorner=(0, 0), uAt=(q["x"] - cam[0], q["y"] - cam[1]), uDir=d, uNormal=n, uWide=32, uPeriod=period, uOffset=q["a"][1],
                  uSpan=(-reach, 2 * reach * (1 if burning < 0 else min(1, (burning + 1) / 8))), uHalf=(1920, 1200), uClose=min(1, age / 45), uOpen=int(burning >= 0), uGone=0 if after < 0 else min(1, (after + 1) / 10))
        return key

    def halo(self, age, wide):
        key = "halo%d" % age
        self.pair(key, "PrismBeams", None, "Halo", 440, 440, uTime=age / 60, uQuad=(440, 440), uWide=wide, uOpen=min(1, age / 300))
        return key


# ---- his own sheets ------------------------------------------------------------------------------------------------------------------------------------------

def boss(st, b, l, hidden=False):
    if hidden:
        return
    x, y = st.at(b["x"], b["y"])
    f, flip = b["f"], b["flip"] == 1
    lift = [int(v) for v in re.search(r"Lift = \{([^}]*)\}", open(HOME + "FungimancerRigData.cs").read()).group(1).split(",") if v.strip()][f]

    def cell(name, k, cols, w, h, ox, oy, c):
        box = (k % cols * (w + 2), k // cols * (h + 2), k % cols * (w + 2) + w, k // cols * (h + 2) + h)
        art(st, name, box, x - (w - ox if flip else ox), y - oy, c, flip)
    big = (R["Columns"], R["CellWidth"], R["CellHeight"], R["OriginX"], R["OriginY"])
    cell("Fungimancer_Far", f, *big, lit(tuple(int(v * 0.88) for v in l)))
    cell("Fungimancer", f, *big, lit(l))
    if b["burp"] >= 0:
        k = b["burp"]
        cell("Fungimancer_Burp", lift * R["BurpFrames"] + (0 if k < 5 else 1 if k < 10 else 2 if k < 16 else 3 if k < 22 else 4), R["BurpFrames"], R["BurpCellW"], R["BurpCellH"], R["BurpOriginX"], R["BurpOriginY"], lit(l))
    cell("Fungimancer_Glow", f, *big, lit(l, 1))
    for phase, name, lo, hi in (("Channel", "Fungimancer_Eyes", 8, 312), ("Prism", "Fungimancer_PrismEyes", 8, 478)):
        if b["phase"] == phase and lo <= b["time"] < hi:
            cell(name, lift * R["EyeFrames"] + b["clock"] // 4 % R["EyeFrames"], R["EyeFrames"], R["EyeCellW"], R["EyeCellH"], R["EyeOriginX"], R["EyeOriginY"], lit(l, 1))
    cell("Fungimancer_Near", f, *big, lit(l))


def cells(st, name, column, row, w, h, fx, fy, x, y, c, k=1.0):
    box = (column * (w + 2), row * (h + 2), column * (w + 2) + w, row * (h + 2) + h)
    x, y = st.at(x, y)
    art(st, name, box, x - fx, y - fy, c)
    art(st, name + "_Glow", box, x - fx, y - fy, lit((255, 255, 255), 1))


def creature(st, n, l, magic):
    a, x, y = n["a"], n["x"], n["b"]
    if n["k"] == "FloatyMushroom":
        half = A["DriftLeans"] // 2
        lean = half + round(max(-1, min(1, n["vx"] / 1.1)) * half)
        st.halo(*st.at(x, y - 12), 58, ORCHID, 0.24)
        cells(st, "NPCs/FloatyMushroom", int((a[2] + a[1] * 8) * A["DriftSteps"] / 48) % A["DriftSteps"], lean, A["DriftWidth"], A["DriftHeight"], A["DriftX"], A["DriftY"], x, y, lit(l))
    elif n["k"] == "OrbitMushroom":
        age = int(a[2])
        k = (0 if n["vx"] < -1.3 else 2 if n["vx"] > 1.3 else 1) * A["CapTurns"] + (age // 2 + int(a[1] * 9)) % A["CapTurns"] if age < 300 else 3 * A["CapTurns"] + min(A["CapSwell"] - 1, (age - 300) * A["CapSwell"] // 60)
        cells(st, "NPCs/OrbitMushroom", k % A["CapTurns"], k // A["CapTurns"], A["CapWidth"], A["CapHeight"], A["CapX"], A["CapY"], x, y, lit(l, 0.35))
    elif n["k"] == "ChannelMushroom":
        age = int(a[1])
        cx, cy = st.at(x, n["y"] - n["h"] * 0.16)
        magic.lay(st, "halo%d" % age, "Halo", snap(cx) - 220, snap(cy) - 220, True)
        k = min(A["RainPictures"] - 1, int(age / 300 * A["RainPictures"]))
        cells(st, "NPCs/ChannelMushroom", k % 12, k // 12, A["RainWidth"], A["RainHeight"], A["RainX"], A["RainY"], x + (2 if age > 240 and age // 2 % 2 == 0 else 0), y, lit(l, 0.6))
    elif n["k"] == "Toadstool":
        w, h = T["CellWidth"], T["CellHeight"]
        flip = n["d"] == 1
        shift = -(T["BodyLeft"] + T["BodyRight"]) // 2
        px, py = st.at(x + (-shift if flip else shift), y)
        for name, c in (("NPCs/Toadstool_Far", lit(tuple(int(v * 0.88) for v in l))), ("NPCs/Toadstool", lit(l)), ("NPCs/Toadstool_Glow", lit(l, 1))):
            art(st, name, (0, n["f"] * (h + 2), w, n["f"] * (h + 2) + h), px - (w - T["OriginX"] if flip else T["OriginX"]), py - T["OriginY"], c, flip)


def frog(st, n, l, vanilla, clock):
    """What is left of him: vanilla's frog."""
    im = cached("frog", lambda: Image.open(os.path.join(vanilla, "NPC_361.png")).convert("RGBA"))
    h = im.height // 11
    rgb, a = premultiplied(im.crop((0, 0, im.width, h)))
    x, y = st.at(n["x"], n["b"])
    st.put(rgb, a, x - im.width / 2, y - h + 4, lit(l))


def shot(st, q, l, trail):
    age, x, y = LIFE[q["k"]] - q["left"], q["x"], q["y"]
    if q["k"] == "RainbowSpore":
        fired, k0 = age >= q["a"][0], age // 5 + q["i"]
        if fired:
            for k in range(min(8, len(trail) - 1), 0, -1):
                t = 1 - k / 9
                st.halo(*st.at(*trail[-1 - k]), 10 + 22 * t, hue(k0 + k), 0.55 * t)
        st.halo(*st.at(x, y), 46 + 4 * math.sin(age * 0.2), hue(k0), 0.55 if fired else 0.30)
        c = A["SporeCell"]
        k = (age // 3 + q["i"] * 5) % A["SporeTurns"]
        px, py = st.at(x, y)
        art(st, "Projectiles/RainbowSpore", (k * (c + 2), 0, k * (c + 2) + c, c), px - c / 2, py - c / 2)
    elif q["k"] == "PolymorphBolt":
        for k in range(min(7, len(trail) - 1), 0, -1):
            t = 1 - k / 8
            st.halo(*st.at(*trail[-1 - k]), 12 + 26 * t, ORCHID, 0.42 * t)
        st.halo(*st.at(x, y), 60, ORCHID, 0.35)
        c, k = A["BubbleCell"], age // 4 % A["Bubbles"]
        px, py = st.at(x, y)
        art(st, "Projectiles/PolymorphBolt", (k * (c + 2), 0, k * (c + 2) + c, c), px - c / 2, py - c / 2)
    elif q["k"] == "MushroomMissile":
        a, fired, c = q["turn"], age >= q["a"][0], A["MissileCell"]
        wx, wy = math.cos(a), math.sin(a)
        flip = wx < 0
        head = max(0, min(A["MissileHeadings"] - 1, round((math.asin(max(-1, min(1, wy))) / math.pi + 0.5) * (A["MissileHeadings"] - 1))))
        row = 1 + age // 3 % A["MissileFlames"] if fired else 0
        box = (head * (c + 2), row * (c + 2), head * (c + 2) + c, row * (c + 2) + c)
        px, py = st.at(x, y)
        py += 0 if fired else math.sin(age * 0.16) * 2
        if fired:
            st.halo(px - wx * 26, py - wy * 26, 54, ORCHID, 0.55)
        art(st, "Projectiles/MushroomMissile", box, px - c / 2, py - c / 2, lit(l, 0.6), flip)
        art(st, "Projectiles/MushroomMissile_Glow", box, px - c / 2, py - c / 2, (255, 255, 255, 255), flip)
        left = q["left"]
        if fired and left <= 36 and left // (6 if left > 18 else 3) % 2 == 0:
            art(st, "Projectiles/MushroomMissile", box, px - c / 2, py - c / 2, (255, 236, 246, 0), flip)
