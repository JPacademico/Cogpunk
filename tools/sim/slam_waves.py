"""The bosses' slam waves (0.80.0) as the game draws them, for the D5 proofs: Core/Templates/SlamWave.cs (how one goes over the ground, rises and ends),
Core/Visuals/SlamWaveArt.cs (what is drawn, in which order) and art/effects/SlamWave.fx, the mod's own compiled shader, run through the game's graphics library by
tools/fx-bench. Every number of a look is read from the wave's own .cs file.

    field = Waves(bench)                             # update_0_78_0_sim.Bench
    w = field.add("HoracioShockwave", x, ground, way=1, speed=8)
    field.tick(surface)                              # once a tick; surface(column, bottom px, up, down) -> row or None (a wall, a pit)
    field.ask()                                      # what the shader has to draw for this picture; bench.run() when all are asked
    field.draw(picture, camera, state, tile, light)  # `state`: what `ask` returned; `tile(column, row)` -> the ground's 16 x 16 picture there

Something already simulated or recorded: `field.follow(shots)` once a tick instead of `tick`; `film(...)` for a whole stretch of it.
"""
import math
import os
import random
import re

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
FXC, NOISE = "Assets/Effects/SlamWave.fxc", "Assets/Effects/PlasmaNoise.png"
FILES = {"TrashTr0mShockwave": "Content/Bosses/TrashTr0m/Projectiles/TrashTr0mShockwave.cs", "HoracioShockwave": "Content/Bosses/Horacio/Projectiles/HoracioShockwave.cs",
         "ScrapmancerWave": "Content/Bosses/TrashTr0m/Weapons/ScrapmancerWave.cs", "StompWave": "Content/DisposalFacility/Boss/Projectiles/SalamancerShots.cs"}
ART = open("Core/Visuals/SlamWaveArt.cs", encoding="utf-8").read()
WAVE = open("Core/Templates/SlamWave.cs", encoding="utf-8").read()


def number(text, name):
    return float(re.search(r"\b%s = (-?[\d.]+)f?\b" % name, text).group(1))


REAR, FORE, OVER, UNDER, CELL, WAYS, ROUND, SCAR = (int(number(ART, n)) for n in ("Rear", "Fore", "Over", "Under", "Cell", "Ways", "RoundTicks", "ScarTicks"))
WIDE = {"TrashTr0mShockwave": 76, "HoracioShockwave": 26, "ScrapmancerWave": 76, "StompWave": 36}      # their hitboxes (TrashTr0mShockwave.HitboxWidth ...)
TALL = {"TrashTr0mShockwave": 40, "HoracioShockwave": 100, "ScrapmancerWave": 40, "StompWave": 38}
RISE, FADE = int(number(WAVE, "RiseTicks")), int(number(WAVE, "FadeTicks"))


def bench_at(exe):
    """tools/fx-bench's program (a simulation's --bench)."""
    if not exe:
        raise SystemExit("the slam waves are drawn by the mod's shader: --bench EXE (tools/fx-bench)")
    import update_0_78_0_sim as later
    return later.Bench(exe)


def film(bench, ticks, every, seed=5):
    """A whole stretch, so that the bench starts once: `ticks`: what `follow` takes, for each tick. The field, and a state for every `every`-th picture."""
    field, states = Waves(bench, seed), []
    for k, shots in enumerate(ticks):
        field.follow(shots)
        if k % every == 0:
            states.append(field.ask())
    bench.run()
    return field, states


def recorded(row, name):
    """The waves in a row of a test server's recording."""
    return [(q["i"], name, q["x"], q["y"] + q.get("h", TALL[name]) / 2, q["vx"], q["left"]) for q in row["q"] if q["k"] == name]


class Look:
    def __init__(self, name):
        t = open(FILES[name], encoding="utf-8").read()
        t = t[t.index("class " + name):]
        t = t[:t.index("CooldownSlot") if "CooldownSlot" in t else len(t)]
        body = re.search(r"look = new\(\) \{(.*?)\n\t\t\};", t, re.S).group(1)
        self.n = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)f?[,\s]", body)}
        self.fire, self.souls = "Fire = true" in body, "Souls = true" in body
        ramp, hot = re.findall(r"Colours\(([^)]*)\)", body)
        rgb = lambda s: [tuple(int(h, 16) >> k & 255 for k in (16, 8, 0)) for h in re.findall(r"0x[0-9a-f]+", s)]      # noqa: E731
        self.ramp, self.hot = rgb(ramp), rgb(hot)
        self.sheet = Image.open("Assets/Effects/%s.png" % re.search(r'Sheet = "(\w+)"', body).group(1)).convert("RGBA")
        self.light = tuple(float(v) for v in re.search(r"Light = new Vector3\(([\d.]+)f, ([\d.]+)f, ([\d.]+)f", body).groups())
        self.spark = tuple(int(v) for v in re.search(r"Spark = new Color\((\d+), (\d+), (\d+)", body).groups())
        num = lambda k, d: int(re.search(r"\b%s = (\d+)" % k, t).group(1)) if re.search(r"\b%s = (\d+)" % k, t) else d      # noqa: E731
        self.up, self.down = num("MaxStepUp", 1), num("MaxDrop", 0)

    def __getattr__(self, k):
        try:
            return self.__dict__["n"][k[0].upper() + k[1:]]
        except KeyError:
            raise AttributeError(k)


def even(v):
    return int(round(v / 2.0)) * 2


def turned_round(look, high, p, thrown):
    """SlamWaveArt.Round."""
    rx, ry = look.bite, high * 0.385
    ex, ey = look.lean - look.bite, high * 0.965 - high * 0.385 * 1.14
    on = lambda a, f: (ex + math.sin(a * math.pi) * rx * f, ey + math.cos(a * math.pi) * ry * f)      # noqa: E731
    mix = lambda a, b, t: a + (b - a) * t      # noqa: E731
    if thrown:
        if p < 0.62:
            return on(mix(-0.84, 0.56, p / 0.62), 1.14)
        tx, ty = on(0.56, 1.14)
        if p < 0.82:
            q = (p - 0.62) / 0.20
            return tx + 5 * q, mix(ty, 3, q * q)
        u, v = on(-0.84, 1.14)
        q = (p - 0.82) / 0.18
        return mix(tx + 5, u, q), mix(3, v, q)
    if p < 0.36:
        return on(mix(-0.84, -0.14, p / 0.36), 1.24)
    tx, ty = on(-0.14, 1.24)
    r = (p - 0.36) / 0.64
    back = r * look.back * 1.75
    return tx - back, mix(ty, high * math.exp(-(back / look.back) ** 1.25) + 4, min(1.0, r * 5)) - 16 * max(0.0, min(1.0, (r - 0.82) / 0.18))


class One:
    def __init__(self, look, x, ground, way, speed, life, seed, width):
        self.look, self.x, self.ground, self.way, self.speed, self.left, self.seed, self.width, self.age, self.live = look, x, ground, way, speed, life, seed, width, 0, True
        self.behind = (0.0, 0.0, 0.0, 0.0)

    @property
    def rise(self):
        t = self.age / RISE
        return 1.12 * t * (2 - t) if t < 1 else 1 + 0.12 * math.exp(-(t - 1) * 2.4)

    @property
    def fade(self):
        return max(0.0, min(1.0, 1 - (self.left - 1) / FADE))


def under(behind, past):
    """SlamWave.Under."""
    g, clamp = 0.0, lambda v: max(0.0, min(1.0, v))
    for h, a, b in zip(behind, (6, 24, 56, 92), (18, 32, 36, 40)):
        g += (h - g) * clamp((past - a) / b)
    return g


class Waves:
    def __init__(self, bench, seed=5):
        self.bench, self.rng, self.waves, self.sparks, self.scars, self.looks, self.made, self.known = bench, random.Random(seed), [], [], [], {}, 0, {}
        self.souls = Image.open("Assets/Effects/SlamSoul.png").convert("RGBA")
        self.cracks = Image.open("Assets/Effects/SlamScar.png").convert("RGBA")

    def look(self, name):
        if name not in self.looks:
            self.looks[name] = Look(name)
        return self.looks[name]

    def add(self, name, x, ground, way, speed, life=220, width=26):
        """`x`: where the foot of its front is."""
        self.made += 1
        w = One(self.look(name), x, ground, way, speed, life, self.made * 0.381966 % 1, width)
        self.waves.append(w)
        return w

    def tick(self, surface):
        self.fly()
        for w in self.waves:
            row = surface(int(w.x // 16), w.ground, w.look.up, w.look.down)
            if row is None or w.left <= 0:
                self.end(w, row is None)
                continue
            w.ground = row * 16
            w.age += 1
            w.left -= 1
            lies = []
            for mark in (24, 56, 92, 132):
                r = surface(int((w.x - w.way * mark) // 16), w.ground, 5, 3)
                lies.append(0.0 if r is None else max(-48.0, min(80.0, w.ground - r * 16)))
            w.behind = tuple(lies) if w.age <= 1 else tuple(a + (b - a) * 0.4 for a, b in zip(w.behind, lies))
            self.shed(w)
            w.x += w.way * w.speed
        self.waves = [w for w in self.waves if w.live]

    def follow(self, shots):
        """Once a tick, from a recording: `shots`: (its slot, class name, centre x, foot of it y, x speed, ticks left) of every wave there is."""
        known, there = self.known, set()
        self.fly()
        for slot, name, x, y, vx, left in shots:
            way = 1 if vx >= 0 else -1
            foot = x + way * WIDE[name] / 2
            w = known.get((slot, name, way))
            if w is None or left > w.left:
                w = known[(slot, name, way)] = self.add(name, foot, y, way, abs(vx), left)
                w.trail = []
            w.x, w.ground, w.left, w.speed = foot, y, left, abs(vx)
            w.age += 1
            w.trail = (w.trail + [(foot, y)])[-40:]
            lies = []
            for mark in (24, 56, 92, 132):                      # the ground behind it is the ground it has been on
                was = [g for f, g in w.trail if (foot - f) * way >= mark]
                lies.append(max(-48.0, min(80.0, y - was[-1])) if was else 0.0)
            w.behind = tuple(lies)
            there.add((slot, name, way))
            self.shed(w)
        for key in [k for k in known if k not in there]:
            w = known.pop(key)
            self.end(w, w.left > 2)
        self.waves = [w for w in self.waves if w.live]

    def fly(self):
        """The sparks and the light in the ground, one tick on."""
        for s in self.sparks:
            s["life"] -= 1
            s["x"] += s["vx"]
            s["y"] += s["vy"]
            if s["kind"] == 1:
                s["vx"] *= 0.965
                s["vy"] = s["vy"] * 0.965 - 0.05
            else:
                s["vy"] += 0.34 if s["kind"] == 2 else 0.16
                s["vx"] *= 0.985
        self.sparks = [s for s in self.sparks if s["life"] > 0][-320:]
        self.scars = [[x, y, a + 1, k, c] for x, y, a, k, c in self.scars if a < SCAR][-160:]

    def spark(self, look, x, y, vx, vy, life, kind=0, row=0):
        self.sparks.append(dict(look=look, x=x, y=y, vx=vx, vy=vy, life=life, full=life, kind=kind, row=row, turn=self.rng.randrange(WAYS)))

    def shed(self, w):
        look, rng, way = w.look, self.rng, w.way
        if w.age % 2 == 0:
            self.scars.append([w.x - way * (look.bite + 12), w.ground, 1, rng.randrange(3), tuple(min(255, int(255 * v)) for v in look.light)])
        if w.fade > 0.4:
            return
        u = rng.uniform
        if rng.random() < 0.5:
            self.spark(look, w.x - way * look.bite * u(0.4, 1.8), w.ground - look.high * u(0.55, 1), way * w.speed * u(0.2, 0.7), -u(0.6, 3.4), rng.randrange(16, 34))
        if rng.random() < 0.5:
            self.spark(look, w.x + way * u(-6, 8), w.ground - 3, way * w.speed * u(0.9, 1.35), -u(1, 4.4), rng.randrange(12, 24))
        if look.souls and w.age % 9 == 4:
            self.spark(look, w.x - way * (look.bite * 1.4 + u(0, 22)), w.ground - look.high * u(0.55, 0.95), way * w.speed * u(0.10, 0.35), -u(1.2, 2.8), rng.randrange(34, 50), 1)

    def end(self, w, broke):
        look, rng, u, way = w.look, self.rng, self.rng.uniform, w.way
        w.live = False
        for _ in range(9 if broke else 4):
            self.spark(look, w.x - way * u(0, look.back), w.ground - u(6, look.high * 0.8), way * u(-4 if broke else 1, 2.5 if broke else 5), -u(2, 8 if broke else 4), rng.randrange(38, 60), 2, rng.randrange(int(look.kinds)))
        for _ in range(26 if broke else 10):
            self.spark(look, w.x - way * u(0, 30), w.ground - u(2, look.high), way * u(-5, 3), -u(1, 7), rng.randrange(18, 40))

    # --- the picture ---

    def ask(self):
        """Everything the picture of this tick needs, frozen; the shader's part asked for."""
        state = []
        c3 = lambda c: tuple(v / 255 for v in c)      # noqa: E731
        for w in self.waves:
            if w.age <= 0:
                continue
            k = w.look
            wide, high = int(k.back * 2.6 + REAR + FORE) // 4 * 4, int(k.high + OVER + UNDER) // 4 * 4
            key = "slam%d_%d_%d" % (id(k) % 99991, round(w.seed * 1e4), w.age)
            v = dict(uTime=w.age / 60, uSeed=w.seed, uFlip=0 if w.way > 0 else 1, uFront=wide - FORE, uBase=UNDER, uHigh=k.high, uBack=k.back, uLean=k.lean, uBite=k.bite, uTorn=k.torn, uSpin=k.spin,
                     uRise=w.rise, uFade=w.fade, uGround=w.behind, uDip=10 if sum(v * v for v in w.behind) > 1 else 0, uGlow=k.glow, uCalm=0, uQuad=(wide, high), **{"uC%d" % i: c3(c) for i, c in enumerate(k.ramp)}, **{"uE%d" % i: c3(c) for i, c in enumerate(k.hot)})
            self.bench.ask(key + "a", FXC, "TideFire" if k.fire else "TideEarth", wide, high, "alpha", ((1, NOISE),), **v)
            self.bench.ask(key + "b", FXC, "TideLight", wide, high, "add", ((1, NOISE),), **v)
            state.append((key, wide, high, k, w.x, w.ground, w.way, w.age, w.seed, w.rise, w.fade, w.behind))
        return state, [dict(s) for s in self.sparks], [list(s) for s in self.scars]

    def draw(self, img, camera, state, tile, light=(255, 255, 255)):
        """Onto `img` (RGBA); `camera`: the world px of its top left corner; `tile(column, row)`: that tile as it is drawn (lit), or None."""
        waves, sparks, scars = state
        self.bench.run()                                         # whatever was asked for and isn't there yet
        cx, cy = camera
        for x, y, age, kind, colour in scars:
            c = self.cracks.crop((0, kind * 12, 32, kind * 12 + 10)).getchannel("A")
            glow(img, Image.merge("RGB", [c.point(lambda v, q=q: v * q // 255) for q in colour]), even(x - 16 - cx), even(y + 2 - cy), 1 - age / SCAR)
        for w in waves:
            self.heave(img, camera, w, tile)
            self.pieces(img, camera, w, True, light)
        for w in waves:
            key, wide, high, k, x, ground, way = w[:7]
            left, top = (even(x - cx) + FORE - wide if way > 0 else even(x - cx) - FORE), even(ground + 2 - cy) + UNDER - high
            a = self.bench.get(key + "a").convert("RGBA")
            img.paste(a.convert("RGB"), (left, top), a.getchannel("A"))
        for w in waves:
            key, wide, high, k, x, ground, way = w[:7]
            left, top = (even(x - cx) + FORE - wide if way > 0 else even(x - cx) - FORE), even(ground + 2 - cy) + UNDER - high
            glow(img, self.bench.get(key + "b").convert("RGB"), left, top, 1)
        for w in waves:
            self.pieces(img, camera, w, False, light)
        for s in sparks:
            self.one(img, camera, s, light)

    def heave(self, img, camera, w, tile):
        _, _, _, k, x, ground, way, _, _, rise, fade, _ = w
        most = k.heave * min(1, rise) * (1 - fade)
        if most < 2:
            return
        for n in range(-2, 7):
            col = math.floor((x - way * n * 16) / 16)
            behind = (x - (col * 16 + 8)) * way
            share = 1 + behind / 34 if behind < 0 else math.exp(-behind / 46)
            lift = most * share
            if share <= 0 or lift < 1.5:
                continue
            row = next((r for r in range(int(ground // 16) - 4, int(ground // 16) + 5) if tile(col, r) and not tile(col, r - 1)), None)
            if row is None:
                continue
            turn = way * (0.16 if col & 1 == 0 else -0.10) * share * (0.6 if behind < 0 else 1)
            p = tile(col, row).rotate(-math.degrees(turn), Image.NEAREST, expand=True)
            over(img, p, round(col * 16 + 8 - camera[0] - p.width / 2), round(row * 16 + 8 - even(lift) - camera[1] - p.height / 2))

    def pieces(self, img, camera, w, behind, light):
        _, _, _, k, x, ground, way, age, seed, rise, fade, back = w
        if rise < 0.35:
            return
        high = k.high * min(1, rise)
        for n in range(0 if behind else 1, int(k.pieces), 2):
            p = age / (ROUND + n % 3 * 5) + n * 0.6180340 + seed
            turn = int(p)
            p -= turn
            ax, ay = turned_round(k, high, p, n % 5 < 3)
            lies = under(back, -ax)
            ay += lies
            row, face = (n * 5 + turn * 3 + int(seed * 97)) % int(k.kinds), int(p * WAYS + n * 3) % WAYS
            face = face if way > 0 else (WAYS - face) % WAYS
            mx, my = x + way * ax - camera[0], ground + 2 - ay - camera[1]
            shows = int(min(CELL, ground + 4 - lies - camera[1] - (my - CELL / 2))) // 2 * 2
            if shows >= 4:
                over(img, tint(k.sheet.crop((face * (CELL + 2), row * (CELL + 2), face * (CELL + 2) + CELL, row * (CELL + 2) + shows)), light), even(mx - CELL / 2), even(my - CELL / 2), 1 - fade)

    def one(self, img, camera, s, light):
        x, y, left = s["x"] - camera[0], s["y"] - camera[1], s["life"] / s["full"]
        if not (-40 < x < img.width + 40 and -40 < y < img.height + 40):
            return
        if s["kind"] == 1:
            age = s["full"] - s["life"]
            c = self.souls.crop((0, age // 4 % 4 * 30, 36, age // 4 % 4 * 30 + 28))
            over(img, c.transpose(Image.FLIP_LEFT_RIGHT) if s["vx"] > 0 else c, even(x) - 18, even(y) - 14, 0.8 * min(1, age / 5, left * 2.2))
        elif s["kind"] == 2:
            face = (s["turn"] + (s["full"] - s["life"]) // 3) % WAYS
            over(img, tint(s["look"].sheet.crop((face * (CELL + 2), s["row"] * (CELL + 2), face * (CELL + 2) + CELL, s["row"] * (CELL + 2) + CELL)), light), even(x - CELL / 2), even(y - CELL / 2), min(1, left * 3))
        else:
            c = [q + (255 - q) * left * left * 0.7 for q in s["look"].spark]
            k = min(1, left * 2)
            for n in (2, 1, 0):
                size = (4 if left > 0.5 else 2) if n == 0 else 2
                glow(img, Image.new("RGB", (size, size), tuple(int(q * k * (1 - n * 0.3)) for q in c)), even(x - s["vx"] * n * 0.9), even(y - s["vy"] * n * 0.9), 1)


def tint(im, light):
    if light == (255, 255, 255):
        return im
    r, g, b, a = im.split()
    return Image.merge("RGBA", [c.point(lambda v, q=q: v * q // 255) for c, q in zip((r, g, b), light)] + [a])


def over(img, im, x, y, alpha=1.0):
    if alpha <= 0:
        return
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    box = (max(0, -x), max(0, -y), min(im.width, img.width - x), min(im.height, img.height - y))
    if box[0] < box[2] and box[1] < box[3]:
        img.alpha_composite(im.crop(box), (x + box[0], y + box[1]))


def glow(img, im, x, y, k):
    box = (max(0, -x), max(0, -y), min(im.width, img.width - x), min(im.height, img.height - y))
    if k <= 0 or box[0] >= box[2] or box[1] >= box[3]:
        return
    im = im.crop(box)
    if k < 1:
        im = im.point(lambda v: int(v * k))
    at = (x + box[0], y + box[1])
    img.paste(ImageChops.add(img.crop((*at, at[0] + im.width, at[1] + im.height)).convert("RGB"), im), at)
