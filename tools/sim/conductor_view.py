"""The Cursed Conductor and his train as the game draws them (0.81.0), from the mod's own sheets and tables: CursedConductor.Visuals.cs, GhostFire.cs, GhostGates.cs and
GhostTrain.cs in Python, for the D5 proofs. What he shows at a tick (picture, lean, side) is not worked out here: the server test writes it down (tools/server-test --only
conductor --record), or a scene says it.

    stage = Stage(w, h)                       # a picture, RGB; world px of its corner in stage.cam
    him(stage, row_b, light)                  # one tick of a recording ("b")
    train(stage, row_train)                   # one of its trains ("tr")
    fire = Fire(); fire.tick(row); fire.draw(stage, "behind" | "front" | "train")
"""
import json
import math
import os
import random
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
HOME = "Content/Bosses/CursedConductor/"
FXC, NOISE = "Assets/Effects/GhostGate.fxc", "Assets/Effects/PlasmaNoise.png"


def tables(path):
    t = open(path, encoding="utf-8").read()
    return {m.group(1): [int(v) for v in re.findall(r"-?\d+", m.group(2))] for m in re.finditer(r"static readonly \w+\[\] (\w+) = \{([^}]*)\};", t)}


def consts(*paths):
    out = {}
    for p in paths:
        for line in re.findall(r"const (?:int|float) ([^;]+);", open(p, encoding="utf-8").read()):
            for k, v in re.findall(r"(\w+) = (-?[\d.]+)f?(?=,|$)", line.strip()):
                out[k] = float(v) if "." in v else int(v)
    return out


R, RT = consts(HOME + "CursedConductorRigData.cs"), tables(HOME + "CursedConductorRigData.cs")
G, GT = consts(HOME + "Projectiles/GhostTrainData.cs"), tables(HOME + "Projectiles/GhostTrainData.cs")
C = consts(HOME + "CursedConductor.cs", HOME + "CursedConductor.Visuals.cs", HOME + "Projectiles/GhostTrain.cs")
FILES = {"Stack": "CursedConductor_Stack", "Body": "CursedConductor", "Near": "CursedConductor_Near", "Glow": "CursedConductor_Glow", "Tail": "CursedConductor_Tail", "Hem": "CursedConductor_Hem",
         "HemGlow": "CursedConductor_HemGlow", "Engine": "Projectiles/GhostTrain", "EngineGlow": "Projectiles/GhostTrain_Glow", "Car": "Projectiles/GhostTrain_Car",
         "CarGlow": "Projectiles/GhostTrain_CarGlow", "Rail": "Projectiles/GhostTrain_Rail"}
CACHE = {}


def cached(key, make):
    if key not in CACHE:
        CACHE[key] = make()
    return CACHE[key]


def sheet(name):
    return cached(("sheet", name), lambda: Image.open(HOME + name + ".png").convert("RGBA"))


def premultiplied(im):
    black = Image.new("RGB", im.size)
    return Image.composite(im.convert("RGB"), black, im.getchannel("A")), im.getchannel("A")


def scaled(rgb, c):
    if c == (255, 255, 255):
        return rgb
    return Image.merge("RGB", [ch.point(lambda v, k=k: v * k // 255) for ch, k in zip(rgb.split(), c)])


class Stage:
    def __init__(self, w, h, cam=(0, 0), ground=None):
        self.img = ground.copy() if ground else Image.new("RGB", (w, h), (24, 26, 38))
        self.w, self.h, self.cam = w, h, cam

    def at(self, x, y):
        return x - self.cam[0], y - self.cam[1]

    def put(self, rgb, a, x, y, c=(255, 255, 255, 255)):
        """A premultiplied sprite under a colour, as SpriteBatch blends it (AlphaBlend: source + ground x (1 - source alpha)); alpha 0 in `c`: light."""
        x, y = int(x), int(y)
        box = (max(0, -x), max(0, -y), min(rgb.width, self.w - x), min(rgb.height, self.h - y))
        if box[0] >= box[2] or box[1] >= box[3]:
            return
        rgb = scaled(rgb.crop(box), tuple(int(v) for v in c[:3]))
        at = (x + box[0], y + box[1])
        under = self.img.crop((at[0], at[1], at[0] + rgb.width, at[1] + rgb.height))
        if a is not None and c[3] > 0:
            m = a.crop(box)
            m = m if c[3] >= 255 else m.point(lambda v, k=int(c[3]): v * k // 255)
            under = Image.composite(Image.new("RGB", under.size), under, m)
        self.img.paste(ImageChops.add(under, rgb), at)

    def halo(self, x, y, size, c, k=1.0):
        """SoftHalo, added."""
        size = max(2, int(size) // 2 * 2)
        if k <= 0.01:
            return
        im = cached(("halo", size, c), lambda: scaled(Image.merge("RGB", [soft(size)] * 3), c))
        self.put(im if k >= 1 else im.point(lambda v, k=min(1.0, k): int(v * k)), None, round(x - size / 2), round(y - size / 2), (255, 255, 255, 0))


def soft(size):
    im = cached("softhalo", lambda: Image.open("Assets/Effects/SoftHalo.png").convert("RGBA"))
    a = im.getchannel("A")
    base = a if a.getextrema()[0] < 250 else im.convert("L")
    return base.resize((size, size), Image.BILINEAR)


def snap(v):
    return round(v / 2.0) * 2


def lay(st, name, picture, x, y, c=(255, 255, 255, 255), flip=False, table=None):
    """DepthLayers.DrawParts."""
    t = table or (GT if name in ("Engine", "EngineGlow", "Car", "CarGlow", "Rail") else RT)
    at, parts = t[name + "At"], t[name + "Parts"]
    for k in range(at[picture], at[picture + 1]):
        page, px, py, w, h, ox, oy = parts[k * 7:k * 7 + 7]
        rgb, a = cached(("part", name, k, flip), lambda: premultiplied((lambda q: ImageOps.mirror(q) if flip else q)(sheet(FILES[name] + ("_Page%d" % page if page else "")).crop((px, py, px + w, py + h)))))
        st.put(rgb, a, x - (w - ox) if flip else x - ox, y - oy, c)


def cell(st, name, box, x, y, c=(255, 255, 255, 255), flip=False):
    rgb, a = cached(("cell", name, box, flip), lambda: premultiplied((lambda q: ImageOps.mirror(q) if flip else q)(sheet(name).crop(box))))
    st.put(rgb, a, x, y, c)


def times(c, k):
    return tuple(int(v * k) for v in c)


def body(st, b, x, y, light, k=1.0, veil=False):
    """CursedConductor.DrawHim."""
    flip, u, low = b["flip"] == 1, b["u"], b["set"] * R["LowerPhases"] + b["ph"]
    li = times((*light, 255), k)
    dim, full = times((*[v * 0.86 for v in light], 255), k), times((255, 255, 255, 255), k)
    lay(st, "Tail", low, x, y, dim, flip)
    lay(st, "Stack", u, x, y, dim, flip)
    f, sx = b["clock"] % R["RotorFrames"], R["RotorX"] + RT["RotorShift"][b["set"]]
    cell(st, "CursedConductor_Rotor", (0, f * (R["RotorHeight"] + 2), R["RotorWidth"], f * (R["RotorHeight"] + 2) + R["RotorHeight"]), x + (-sx - R["RotorWidth"] if flip else sx), y + R["RotorY"], li, flip)
    lay(st, "Hem", low, x, y, li, flip)
    lay(st, "HemGlow", low, x, y, full, flip)
    lay(st, "Body", u, x, y, li, flip)
    lay(st, "Near", u, x, y, li, flip)
    lay(st, "Glow", u, x, y, full, flip)


def seen(b, name):
    x, y = RT[name + "AtX"][b["u"]], RT[name + "AtY"][b["u"]]
    return (-x if b["flip"] else x), y


def jet(st, b, x, y, k=1.0):
    shift = RT["BellShift"][b["set"]]
    x += R["ExhaustX"] + (-shift if b["flip"] else shift)
    st.halo(x, y + R["ExhaustY"] + 8, 84, (30, 114, 88), 0.75 * k)
    f, w, h = b["clock"] // 3 % R["JetFrames"], R["JetWidth"], R["JetHeight"]
    sx = b["thrust"] * (w + 2)
    cell(st, "CursedConductor_Jet", (sx, f * (h + 2), sx + w, f * (h + 2) + h), x - w // 2, y + R["ExhaustY"], times((255, 255, 255, 110), k), b["flip"] == 1)


def turned_rays(size, angle, c):
    def make():
        im = Image.open(HOME + "CursedConductor_Rays.png").convert("L").resize((size, size), Image.BILINEAR).rotate(-math.degrees(angle), Image.BILINEAR)
        return scaled(Image.merge("RGB", [im] * 3), c)
    return make()


def lights(st, b, x, y, k=1.0):
    """CursedConductor.DrawLights."""
    t, dying = b["time"], b["phase"] == "Dying"
    if dying and 64 < t < C["FarewellTick"] + 10:
        return
    call = 1 - b["pas"][0] / 18 if 0 <= b["pas"][0] < 18 else 0.0
    anger, beat = 1.0 if b["fury"] else 0.6 if b["mad"] else 0.0, 0.85 + 0.15 * math.sin(b["clock"] * 0.09)
    u = b["u"]
    for name in ("Eye", "FarEye"):
        ex, ey = seen(b, name)
        st.halo(x + ex, y + ey, 22 + 10 * anger + 34 * call, (118, 220, 162), (0.42 + 0.25 * anger + 0.5 * call) * k)
    loud = R["Blow"] <= u < R["Blow"] + R["BlowFrames"] or R["Points"] <= u < R["Points"] + R["PointsFrames"] or R["Burst"] + 7 <= u < R["Burst"] + 14
    jx, jy = seen(b, "Jaw")
    st.halo(x + jx, y + jy, 70 if loud else 40, (58, 166, 118), (0.55 if loud else 0.22) * beat * k)
    gx, gy = seen(b, "Lantern")
    gx, gy = gx + x, gy + y
    st.halo(gx, gy, 74, (58, 166, 118), 0.60 * beat * k)
    n = b["throw"]
    if n < 0:
        return
    wind, whole = C["ThrowWindup"], C["ThrowWindup"] + C["ThrowRelease"] + C["ThrowRecover"]
    swell = max(0.0, min(1.0, n / wind))
    after = 0.0 if n <= wind else (n - wind) / (whole - wind)
    burn = swell * swell * (3 - 2 * swell) if n <= wind else (1 - min(1.0, after)) ** 1.6
    if burn > 0.03:
        for q, spin, c in ((0.85, 0.016, (118, 220, 162)), (0.65, -0.0224, (58, 166, 118))):
            size = int((0.35 + 0.85 * burn) * 192 * (1.25 if spin < 0 else 1)) // 2 * 2
            im = turned_rays(size, b["clock"] * spin + (1 if spin < 0 else 0), c)
            st.put(im.point(lambda v, m=min(1.0, q * burn * k): int(v * m)), None, gx - size / 2, gy - size / 2, (255, 255, 255, 0))
    st.halo(gx, gy, 60 + 130 * burn, (58, 166, 118), 0.95 * burn * k)
    st.halo(gx, gy, 26 + 44 * burn, (196, 250, 214), 0.80 * burn * k)
    if burn > 0.16:
        f = b["clock"] // 4 % 2
        cell(st, "CursedConductor_Wail", (0, f * 14, 16, f * 14 + 12), gx + (-10 if b["flip"] else -6), gy - 6, times((255, 255, 255, 255), min(1.0, burn * 2) * k), b["flip"] == 1)
    if n > wind and after < 0.5:
        st.halo(gx, gy, 90 + 260 * after, (196, 250, 214), (0.5 - after) * 1.6 * k)


class Shaders:
    """GhostGate.fxc through tools/fx-bench: ask for everything first, then `run` once."""

    def __init__(self, exe):
        import update_0_78_0_sim as later
        self.b = later.Bench(exe)

    def veil(self, key, b, gone, seconds):
        """Him on a sheet of his own, burning."""
        w, h, ox, oy = 240, 220, 120, 196
        path = os.path.join(self.b.dir, "him_%s.png" % key).replace("\\", "/")
        if not os.path.exists(path):
            a, c = Stage(w, h), Stage(w, h, ground=Image.new("RGB", (w, h), (255, 255, 255)))
            a.img = Image.new("RGB", (w, h))
            for s in (a, c):
                body(s, b, ox, oy, (235, 235, 240))
            alpha = ImageOps.invert(ImageChops.difference(c.img, a.img).convert("L")).point(lambda v: 255 if v > 127 else 0)      # on black and on white: what is the same is him
            im = a.img.convert("RGBA")
            im.putalpha(alpha)
            im.save(path)
        self.b.ask("veil" + key, FXC, "Veil", w, h, "alpha", ((0, path), (1, NOISE)), uTime=seconds, uSeed=0.37, uPage=(w, h), uShift=(ox, oy), uGone=gone, uHigh=float(-R["BodyTop"]))
        return "veil" + key, ox, oy

    def gate(self, key, size, open_, flat, seed, seconds):
        w, h = int(size * 3.1) // 4 * 4, int(size * 3.1 / flat) // 4 * 4
        v = dict(uTime=seconds, uSeed=seed, uQuad=(w, h), uSize=size, uOpen=max(0.0, min(1.0, open_)), uFlat=flat, uCalm=0)
        self.b.ask("gate" + key, FXC, "Gate", w, h, "alpha", ((1, NOISE),), **v)
        self.b.ask("glow" + key, FXC, "GateLight", w, h, "add", ((1, NOISE),), **v)
        return key, w, h

    def draw_gate(self, st, got, x, y):
        key, w, h = got
        px, py = snap(x - w / 2), snap(y - h / 2)
        st.put(self.b.get("glow" + key).convert("RGB"), None, px, py, (255, 255, 255, 0))
        a = self.b.get("gate" + key).convert("RGBA")
        st.put(a.convert("RGB"), a.getchannel("A"), px, py)

    def draw_veil(self, st, got, x, y):
        key, ox, oy = got
        a = self.b.get(key).convert("RGBA")
        st.put(a.convert("RGB"), a.getchannel("A"), x - ox, y - oy)


# ---- the tracks ---------------------------------------------------------------------------------------------------------------------------------------

def heading_frame(hx, hy):
    """GhostTrain.HeadingFrame."""
    a = math.degrees(math.atan2(hy, hx))
    flip = a > 90.5 or a < -90.5
    if flip:
        a = 180 - a if a > 0 else -180 - a
    return max(0, min(G["Headings"] - 1, round((a + 90) * (G["Headings"] - 1) / 180))), flip


def laid(t, length, px):
    return px * max(0.0, min(1.2, t / (max(1, length) * 0.4)))


def strength_of(t, length):
    if t <= 0:
        return 0.0
    return max(0.0, min(1.0, t / (length / 3))) if t <= length else max(0.0, min(1.0, 1 - (t - length) / 12))


def shine(k, past, strength, clock):
    if past < 0:
        return 0.0
    run = 0.5 + 0.5 * math.cos((k - clock * 0.55) * 0.42)
    return strength * (0.42 + 0.34 * run ** 3 + 0.55 * max(0.0, min(1.0, 1 - past / 260)))


def track(st, x, y, hx, hy, s):
    if s <= 0.02 or not (-40 < x < st.w + 40 and -40 < y < st.h + 40):
        return
    if hx < 0:
        hx, hy = -hx, -hy
    f, _ = heading_frame(hx, hy)
    s = min(1.0, s)
    lay(st, "Rail", f, snap(x), snap(y), times((255, 255, 255, 115), s))


def warnings(st, b):
    """CursedConductor.DrawTelegraphs: the tracks; the gates it opens: [(x, y, open, seed)]."""
    gates, clock, t, piece = [], b["clock"], b["time"], 16
    tick, length, kind, ex, ey, xx, xy, s = b["pas"]
    if s > 0:
        dx, dy = xx - ex, xy - ey
        ln = math.hypot(dx, dy)
        ux, uy = dx / ln, dy / ln
        far = laid(tick, length, ln)
        for k in range(min(140, int(ln / piece)) + 1):
            track(st, *st.at(ex + ux * k * piece, ey + uy * k * piece), ux, uy, shine(k, far - k * piece, s, clock))
        gates.append((ex, ey, s, ex * 0.013 % 1))
    lx, ly = b["lock"]
    if b["phase"] == "Loop" and (lx or ly):
        ring = strength_of(t, 60 + int(960 / 21))
        if ring > 0:
            side, far = 1 if b["side"] >= 0 else -1, laid(t, 60, 960 + math.tau * 352)
            for k in range(60):
                track(st, *st.at(lx + side * (960 - k * piece), ly - 352), -side, 0, shine(k, far - k * piece, ring, clock))
            for k in range(138):
                a = -math.pi / 2 - side * math.tau * k / 138
                ox, oy = math.cos(a), math.sin(a)
                track(st, *st.at(lx + ox * 352, ly + oy * 352), -oy * -side, ox * -side, shine(60 + k, far - 960 - k * piece, ring, clock))
            gates.append((lx + side * 960, ly - 352, ring, lx * 0.013 % 1))
    if b["phase"] == "Whistle" and (lx or ly) and t >= 30:
        n = 1 if t >= 225 else 0
        local = t - (225 if n else 30)
        wave = strength_of(local, 45)
        if wave > 0:
            d, far, step, run, k = (1 if n == 0 else -1), laid(local, 45, 1920), math.tau / 576, 0.0, 0
            while run <= 1920 and k < 200:
                a = b["wave"] + step * run
                hx, hy = d, 96 * step * math.cos(a)
                m = math.hypot(hx, hy)
                track(st, *st.at(lx - d * 960 + d * run, ly + 96 * math.sin(a)), hx / m, hy / m, shine(k, far - run, wave, clock))
                run += piece * abs(hx / m)
                k += 1
            gates.append((lx - d * 960, ly + 96 * math.sin(b["wave"]), wave, b["wave"] * 0.16))
    return gates


# ---- the train ----------------------------------------------------------------------------------------------------------------------------------------

CONSIST = (0, 0, 1, 0, 0, 1, 2)


def train(st, tr):
    """GhostTrain.PreDraw."""
    for k in range(len(tr["seg"]) - 1, -1, -1):
        x, y, hx, hy, vis = tr["seg"][k]
        vis *= tr["fade"]
        if vis <= 0.02:
            continue
        px, py = st.at(x, y)
        if not (-100 < px < st.w + 100 and -100 < py < st.h + 100):
            continue
        f, flip = heading_frame(hx, hy)
        c, full = times((255, 255, 255, 255), 0.82 * vis), times((255, 255, 255, 255), vis)
        if k == 0:
            f += tr["age"] // 2 % G["Phases"] * G["Headings"]
            lay(st, "Engine", f, round(px), round(py), c, flip)
            lay(st, "EngineGlow", f, round(px), round(py), full, flip)
        else:
            f += (CONSIST[(k - 1) % 7] * G["CarPhases"] + (tr["age"] // 5 + k) % G["CarPhases"]) * G["Headings"]
            lay(st, "Car", f, round(px), round(py), c, flip)
            lay(st, "CarGlow", f, round(px), round(py), full, flip)


# ---- what comes off them ------------------------------------------------------------------------------------------------------------------------------

class Fire:
    """GhostFire.cs, and who feeds it."""

    def __init__(self, seed=3):
        self.bits, self.gores, self.rng = [], [], random.Random(seed)

    def add(self, plane, kind, x, y, vx, vy, life):
        self.bits.append([plane, kind, x, y, vx, vy, 0, int(life), self.rng.random() < 0.5])
        self.bits = self.bits[-420:]

    def pieces(self, st, light):
        """His gores, as vanilla lets one fly (decompiled Gore.Update: pulled down 0.2 a tick, turned by how fast it goes)."""
        for name, x, y, vx, vy, a in self.gores:
            im = sheet("Gores/CursedConductor_" + name).rotate(-math.degrees(a), Image.NEAREST, expand=True)
            rgb, al = premultiplied(im)
            px, py = st.at(x, y)
            st.put(rgb, al, px - im.width / 2, py - im.height / 2, (*light, 255))

    def move(self):
        for q in self.gores:
            q[1] += q[3]
            q[2] += q[4]
            q[4] += 0.2
            q[5] += q[3] * 0.05
        for b in self.bits:
            drag, lift = {"soot": (0.94, 0.05), "wisp": (0.95, 0.045), "spark": (1.0, 0.0)}[b[1]]
            b[6] += 1
            b[4] *= drag
            b[5] = b[5] * drag - lift
            b[2] += b[4]
            b[3] += b[5]
        self.bits = [b for b in self.bits if b[6] < b[7]]

    def lids(self, b, count, speed):
        u = self.rng.uniform
        for _ in range(count):
            for name in ("Lid", "FarLid"):
                x, y = seen(b, name)
                out = (1 if (name == "Lid") == (b["flip"] == 1) else -1)
                vx, vy = out * u(0.2, 0.9) + b["vx"] * 0.4, -speed * u(0.6, 1.1) + b["vy"] * 0.4
                self.add("behind", "soot", b["x"] + x, b["y"] + y, vx, vy, u(34, 50))
                if self.rng.random() < 0.5:
                    self.add("front", "wisp", b["x"] + x, b["y"] + y, vx * 1.1, vy * 1.1, u(16, 28))

    def blast(self, b, count):
        x, y = seen(b, "Jaw")
        for k in range(count):
            a, s = math.tau * k / count, self.rng.uniform(2.5, 6)
            self.add("front", "wisp", b["x"] + x + math.cos(a) * s * 2, b["y"] + y + math.sin(a) * s * 2, math.cos(a) * s, math.sin(a) * s, self.rng.uniform(20, 34))
            self.add("front", "spark", b["x"] + x, b["y"] + y, math.cos(a) * s * 1.5, math.sin(a) * s * 1.5, self.rng.uniform(16, 30))
        self.lids(b, 8, 6)

    def tick(self, row, was=None):
        rng, u = self.rng, self.rng.uniform
        self.move()
        b, old = row.get("b"), (was or {}).get("b")
        if b:
            t, phase, X, Y = b["time"], b["phase"], b["x"], b["y"]
            cold = phase == "Dying" and 64 < t < C["FarewellTick"] + 10
            there = t >= 42 if phase == "Intro" else t < 5 or t >= 31 if phase == "PhaseShift" else t < 30 if phase == "Leaving" else t < 136 if phase == "Dying" else True
            if there and b["clock"] % (7 if phase == "Dying" else 2 if b["fury"] else 3) == 0:
                s = RT["BellShift"][b["set"]] * (-1 if b["flip"] else 1)
                self.add("behind", "soot", X + s + u(-7, 7), Y + 14, u(-0.6, 0.6) + s * 0.16 + b["vx"] * 0.4, u(2.5, 3.4) + b["vy"] * 0.4, u(42, 56))
            if b["fade"] >= 1 and not cold and there:
                gx, gy = seen(b, "Lantern")
                if (b["mad"] or b["fury"]) and rng.random() < (0.5 if b["fury"] else 0.25):
                    ex, ey = seen(b, "Eye" if rng.random() < 0.5 else "FarEye")
                    self.add("front", "wisp", X + ex, Y + ey, b["vx"] * 0.35, -u(0.6, 1.4), u(14, 22))
                if rng.random() < 1 / 16:
                    self.add("front", "wisp", X + gx + u(-8, 8), Y + gy - 16, b["vx"] * 0.3, -u(0.4, 1), u(16, 26))
                n = b["throw"]
                if 0 <= n < 24 and n % 2 == 0:
                    a, far = u(0, math.tau), u(48, 86)
                    self.add("front", "spark", X + gx + math.cos(a) * far, Y + gy + math.sin(a) * far, -math.cos(a) * far / 18 + b["vx"], -math.sin(a) * far / 18 + b["vy"], 18)
                if n == 30:
                    for _ in range(14):
                        self.add("front", "spark", X + gx, Y + gy, u(-5, 5), u(-5, 5), u(14, 26))
                k = b["u"]
                loud = R["Blow"] <= k < R["Blow"] + R["BlowFrames"] or R["Points"] <= k < R["Points"] + R["PointsFrames"] or R["Burst"] + 7 <= k < R["Burst"] + 14
                if loud and b["clock"] % 3 == 0:
                    self.lids(b, 1, 3.4)
                elif not loud and b["clock"] % 5 == 0 and b["ph"] in (4, 12) and phase != "Dying":
                    x, y = seen(b, "Lid" if b["ph"] == 4 else "FarLid")
                    self.add("behind", "soot", X + x, Y + y, b["vx"] * 0.3, -1.4, 34)
            if b["pas"][0] == 1:
                self.lids(b, 3, 2.4)
            if phase == "Loop" and t == 14:
                self.lids(b, 6, 4)
            if phase == "Whistle" and t in (14, 215):
                self.lids(b, 10, 5)
            if b["burst"] == 14 and (not old or old["burst"] != 14):
                self.blast(b, 26)
            if phase == "Intro" and t == 90:
                self.lids(b, 8, 4.5)
            if RT["CrownAtY"][b["u"]] > -400 and t % 2 == 0:
                x, y = seen(b, "Crown")
                self.add("front", "wisp", X + x + u(-9, 9), Y + y - 6, u(-0.4, 0.4), -u(1, 2.2), u(16, 28))
            if phase == "Dying":
                if t == 1:
                    self.blast(b, 18)
                if t == 136:
                    push = -1 if b["side"] >= 0 else 1
                    for _ in range(34):
                        vx, vy = u(-8, 8) + push * 4, u(-6, 6) - 1
                        self.add("front", "wisp", X + u(-24, 24), Y - 78 + u(-60, 60), vx, vy, u(24, 44))
                        self.add("front", "spark", X, Y - 78, vx * 1.6, vy * 1.6, u(20, 40))
                    self.gores = [[n, X, Y - 78 + 160 * (-0.42 + 0.2 * k), push * u(4, 8), -u(3, 6), 0.0] for k, n in enumerate(("GoreCap", "GoreHead", "GoreCoat", "GoreLantern", "GoreTurbine"))]
                    self.gores += [["Bit%d" % (k % 6), X + u(-26, 26), Y - 78 + u(-80, 80), u(-6, 6) + push * u(3, 9), u(-6, 6) - u(1, 4), 0.0] for k in range(40)]
                if t == 64:
                    x, y = seen(b, "Lantern")
                    for _ in range(6):
                        self.add("front", "wisp", X + x, Y + y, u(-0.5, 0.5), -u(0.8, 1.8), u(24, 38))
            gone = 1 - b["fade"]
            if 0.02 < gone < 0.98:
                for _ in range(3):
                    up = max(0.0, min(1.0, gone * 1.25 - 0.15 + u(-0.12, 0.12)))
                    self.add("front", "wisp", X + u(-28, 28), Y + R["BodyTop"] * up, u(-0.5, 0.5), -u(0.8, 2), u(16, 28))
        for tr in row.get("tr", ()):
            x, y, hx, hy, vis = tr["seg"][0]
            speed = 21
            if vis * tr["fade"] >= 0.4:
                side = -1 if hx < 0 else 1
                ux, uy = hy * side, -hx * side
                cx, cy = x + hx * 22 + ux * 38, y + hy * 22 + uy * 38
                if tr["age"] % 2 == 0:
                    k = u(0.8, 1.8)
                    self.add("train", "soot", cx, cy, ux * k - hx * speed * 0.04 + u(-0.4, 0.4), uy * k - hy * speed * 0.04 + u(-0.4, 0.4), u(30, 44))
                k = u(1, 2.4)
                self.add("train", "wisp", cx, cy, ux * k + hx * speed * 0.1, uy * k + hy * speed * 0.1, u(16, 26))
                x, y, hx, hy, vis = rng.choice(tr["seg"])
                if vis * tr["fade"] >= 0.4:
                    side = 1 if hx < 0 else -1
                    dx, dy, q = hy * side, -hx * side, u(-34, 34)
                    wx, wy = x + hx * q + dx * 18, y + hy * q + dy * 18
                    self.add("train", "wisp", wx, wy, -hx, -hy, u(14, 24))
                    if rng.random() < 1 / 3:
                        s, d = u(1, 5), u(0, 2)
                        self.add("train", "spark", wx, wy, -hx * s + dx * d, -hy * s + dy * d, u(10, 20))
        for x, y, open_, _ in row.get("ri", ()):
            if rng.random() < 0.12 + 0.4 * open_:
                self.add("train", "wisp", x + u(-18, 18) * open_, y + 2, u(-0.3, 0.3), -u(0.6, 1.6), u(18, 30))

    def draw(self, st, plane, light=(150, 150, 160)):
        for p, kind, x, y, _, _, age, life, flip in self.bits:
            if p != plane:
                continue
            px, py = st.at(x, y)
            if not (-60 < px < st.w + 60 and -60 < py < st.h + 60):
                continue
            t = age / life
            if kind == "soot":
                n, f = R["SmokeCell"], min(R["SmokeFrames"] - 1, int(t * R["SmokeFrames"]))
                a = 0.85 * (1 if t < 0.6 else 1 - (t - 0.6) / 0.4) * (0.55 if plane == "train" else 1)
                li = (150, 220, 190) if plane == "train" else tuple(int(v + (255 - v) * (0.35 if t < 0.3 else 0)) for v in light)
                cell(st, "CursedConductor_Smoke", (0, f * (n + 2), n, f * (n + 2) + n), snap(px - n / 2), snap(py - n / 2), times((*li, 255), a), flip)
            elif kind == "wisp":
                n, f = R["WispCell"], min(R["WispFrames"] - 1, int(t * R["WispFrames"]))
                cell(st, "CursedConductor_Wisp", (0, f * (n + 2), n, f * (n + 2) + n), snap(px - n / 2), snap(py - n / 2), (255, 255, 255, 60), flip)
            else:
                size, k = 4 if t < 0.5 else 2, min(1.0, (1 - t) * 2)
                c = tuple(int((a + (b - a) * t) * k) for a, b in zip((196, 250, 214), (58, 166, 118)))
                st.put(Image.new("RGB", (size, size), c), None, snap(px), snap(py), (255, 255, 255, 0))


def flames(st, row, was=()):
    """ConductorFlame.PreDraw: its trail, itself, its light."""
    before = {f[5]: f for f in was} if was else {}
    for x, y, vx, vy, frame, i in row["fl"]:
        px, py = st.at(x, y)
        n = R["FlameTrailCell"]
        for k in range(R["FlameTrailFrames"] - 1, -1, -1):
            tx, ty = px - vx * (2 + k), py - vy * (2 + k)
            if i in before or True:
                cell(st, "Projectiles/ConductorFlame_Trail", (0, k * (n + 2), n, k * (n + 2) + n), math.floor(tx - n / 2), math.floor(ty - n / 2), times((255, 255, 255, 255), (0.8, 0.65, 0.5, 0.35)[k]))
        n = R["FlameCell"]
        cell(st, "Projectiles/ConductorFlame", (0, frame * (n + 2), n, frame * (n + 2) + n), math.floor(px - n / 2), math.floor(py - n / 2), (224, 224, 224, 224))
        st.halo(px, py, 44, (30, 114, 88), 0.6)
