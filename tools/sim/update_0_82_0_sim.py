"""D5 proofs for Cogpunk 0.82.0: the Fungimancer's lasers, mushrooms, explosions and spore mist drawn anew. Run from the repo root:

    python -P tools/sim/update_0_82_0_sim.py --trace DIR --vanilla DIR --bench EXE [--only rain,missile,orbit,channel,prism,spores,teleport,death,compare,sheet] [--old DIR] [--out DIR] [--contacts DIR]

--trace: the server test's save folder (tools/server-test --only fungi --record: his attacks tick by tick, played by the mod's own code in a real glowing mushroom cave:
trace_fungi_*.jsonl, region_fungi.json, names_fungi.json). --bench: tools/fx-bench's program (the mod's compiled shaders). --old: a folder with 0.81.1's sheets and
PrismBeams.fxc (for `compare`).

Writes docs/media/2026-12-26_boss-fungimancer-*.gif and -mushrooms.png. Left out: sound, the camera's shakes; the light of the cave is worked out once, his lights laid over it.
"""
import argparse
import json
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import conductor_view as cv  # noqa: E402
import fungi_view as fv  # noqa: E402
import update_0_77_0_sim as g  # noqa: E402
import update_0_81_0_sim as s81  # noqa: E402
from fungi_view import CYAN, LIME, ORCHID, PALE, PINK, RED, SPOT, TEAL, hue, lit  # noqa: E402

DATE, TPF = "2026-12-26", 3
SCENES = {}
F = fv.LIFE


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "")] = fn
    return fn


# ---- what happens each tick besides what was recorded: the spores the code throws, the lights ---------------------------------------------------------------

class Air:
    """The effects of his things' own updates (clients' code), from the recorded rows."""

    def __init__(self):
        self.m, self.seen, self.trail, self.flash = fv.Motes(), set(), {}, 0

    def tick(self, row):
        m, rng = self.m, self.m.rng
        b = row.get("b")
        if b:
            y = b["y"] - 47
            if b["phase"] == "Teleport" and b["time"] == 1:
                m.burst(b["x"], y, 22, 5, 10)
                m.puff(b["x"], y, 80, 70, 48, 0.98)
            if b["phase"] == "Teleport" and b["time"] == 8:
                m.burst(b["x"], y, 26, 5.5, 10)
                m.puff(b["x"], y, 80, 70, 48, 0.98)
            if b["phase"] == "Dying" and b["time"] == 100:
                m.puff(b["x"], y, 92, 80, 64, 0.98)
            if b["phase"] == "Dying" and b["time"] == 112:
                m.burst(b["x"], y, 50, 6, 10)
            if b["phase"] == "Orbit" and b["time"] == 24:
                m.burst(b["x"], y, 20, 5, 10)
            if b["burp"] == 16:
                m.burst(b["x"] + (16 if b["flip"] else -16), b["y"] - 78, 8, 2.5, 10)
        for n in row["n"]:
            a, x, y = n["a"], n["x"], n["y"]
            if n["k"] == "FloatyMushroom" and rng.random() < 1 / 9:
                m.add("spore", x + rng.uniform(-9, 9), n["b"] - 8, n["vx"] * 0.3, rng.uniform(0.2, 0.7), rng.randrange(26, 54), ORCHID)
            if n["k"] == "OrbitMushroom" and rng.random() < (1 / 14 if a[2] < 300 else 1 / 4):
                m.add("spore", x + rng.uniform(-14, 14), y + 4, 0, 0.5, rng.randrange(24, 48), PINK if a[2] < 300 else LIME)
            if n["k"] == "ChannelMushroom":
                fed = a[1] / 300
                for k in range(1 + int(fed * 2.2)):
                    (wx, wy), far, life = m.edge(1), rng.uniform(80, 150), rng.randrange(20, 30)
                    m.add("spark", x + wx * far, y + wy * far, -wx * far * 1.9 / life, -wy * far * 1.9 / life, life, hue(a[1] // 3 + k))
            if n["k"] == "Toadstool" and a[3] == 1 and ("toad", n["i"]) not in self.seen:
                self.seen.add(("toad", n["i"]))
                m.shatter(x, y, 16, 4.2, RED, SPOT)
                m.burst(x, y, 10, 3)
                m.puff(x, y, 20, 17, 34, 0.55)
        for q in row["q"]:
            age, x, y = F[q["k"]] - q["left"], q["x"], q["y"]
            self.trail.setdefault((q["k"], q["i"]), []).append((x, y))
            del self.trail[(q["k"], q["i"])][:-10]
            if q["k"] == "SporeCloud":
                if age == 1:
                    m.burst(x, y, 14, 3.4)
                if rng.random() < 1 / 7:
                    (ax, ay), (vx, vy) = m.circle(26, 24), m.circle(0.4, 0.3)
                    m.add("spore", x + ax, y + ay, vx, vy - 0.35, rng.randrange(34, 70), CYAN if rng.random() < 1 / 3 else PINK)
            if q["k"] == "MushroomMissile":
                wx, wy = math.cos(q["turn"]), math.sin(q["turn"])
                if age >= q["a"][0]:
                    for k in range(2):
                        (ax, ay), (vx, vy) = m.circle(4), m.circle(2.6 if q["left"] <= 36 else 0.9)
                        m.add("spore", x - wx * 24 + ax, y - wy * 24 + ay, vx - wx * 0.8, vy - wy * 0.8, rng.randrange(20, 44), PINK if k == 0 else ORCHID)
                elif rng.random() < 1 / 4:
                    (vx, vy), s = m.circle(0.5), rng.uniform(0.4, 1.6)
                    m.add("spore", x - wx * 20, y - wy * 20, vx - wx * s, vy - wy * s, rng.randrange(16, 30), ORCHID)
            if q["k"] == "MushroomBlast":
                if age == 1:
                    m.burst(x, y, 26, 7, 20)
                    for _ in range(14):
                        s = rng.uniform(6, 15)
                        vx, vy = m.edge(s)
                        m.add("spark", x, y, vx, vy, rng.randrange(14, 26), PINK)
                elif age < 30 and age % 2 == 0:
                    m.add("spore", x + rng.uniform(-0.7, 0.7) * 125, y - 125 * (0.05 + 0.9 * (1 - math.exp(-age / 14))), rng.uniform(-0.8, 0.8), rng.uniform(0.4, 1.6), rng.randrange(36, 70), CYAN if rng.random() < 1 / 3 else PINK)
            if q["k"] == "ChannelBlast":
                if age == 1:
                    self.flash = 36
                    for k in range(60):
                        vx, vy = m.edge(rng.uniform(8, 26))
                        m.add("spark", x, y, vx, vy, rng.randrange(24, 50), hue(k))
                elif 4 < age < 60:
                    m.add("spore", x + rng.uniform(-0.75, 0.75) * 250, y - 250 * (0.1 + 0.9 * (1 - math.exp(-age / 23))), rng.uniform(-1.2, 1.2), rng.uniform(0.6, 2.4), rng.randrange(50, 100), hue(age))
            if q["k"] == "RainbowLaser" and age in (36, 46):
                a = q["a"][0]
                for k in range(30):
                    d, (vx, vy), s = rng.uniform(-520, 520), m.circle(1.3), rng.uniform(-1.2, 1.2)
                    m.add("spore", x + math.cos(a) * d, y + math.sin(a) * d, vx + math.cos(a) * s, vy + math.sin(a) * s, rng.randrange(18, 46), hue(k))
            if q["k"] == "RainbowSpore" and rng.random() < (1 / 2 if age >= q["a"][0] else 1 / 7):
                (ax, ay), (vx, vy) = m.circle(6), m.circle(0.6)
                m.add("spore", x + ax, y + ay, vx - q["vx"] * 0.12, vy - q["vy"] * 0.12, rng.randrange(18, 34), hue(age // 5 + q["i"]))
            if q["k"] == "PolymorphBolt" and rng.random() < 1 / 3:
                ax, ay = m.circle(9)
                m.add("spore", x + ax, y + ay, -q["vx"] * 0.15, -q["vy"] * 0.15, rng.randrange(18, 36), LIME if rng.random() < 1 / 3 else PINK)
        gone = [n for n in getattr(self, "caps", []) if n["i"] not in {q["i"] for q in row["n"] if q["k"] == n["k"]}]
        for n in gone:
            if n["k"] == "FloatyMushroom" and n.get("shot"):
                m.shatter(n["x"], n["y"], 10, 3, TEAL, PALE)
        self.caps = row["n"]
        self.flash = max(0, self.flash - 1) if not any(q["k"] == "ChannelBlast" and F[q["k"]] - q["left"] == 1 for q in row["q"]) else 36
        m.tick()


def lights(row):
    out, b = [(row["p"][0], row["p"][1] - 24, 0.8, 0.95, 1.0)], row.get("b")      # whoever fights him has a Shine Potion in them
    L = fv.LIGHT
    if b and not (b["phase"] == "Dying" and b["time"] >= 112):
        out.append((b["x"], b["y"] - 20, 0.15, 0.3, 0.7))
        if b["phase"] == "Prism":
            out.append((b["x"], b["y"] - 90, *L(hue(b["time"] // 4), 0.6)))
    for n in row["n"]:
        if n["k"] == "FloatyMushroom":
            out.append((n["x"], n["y"] + 6, 0.24, 0.20, 0.36))
        elif n["k"] == "OrbitMushroom":
            out.append((n["x"], n["y"], 0.42, 0.20, 0.18))
        elif n["k"] == "ChannelMushroom":
            fed = n["a"][1] / 300
            c = L(hue(n["a"][1] // 9), 1)
            out.append((n["x"], n["y"], *(((v0 + (v1 - v0) * 0.45) * (0.7 + 0.7 * fed)) for v0, v1 in zip((0.6, 0.4, 0.6), c))))
        elif n["k"] == "Toadstool":
            out.append((n["x"], n["y"] - 14, 0.05, 0.18, 0.24))
    for q in row["q"]:
        age, x, y = F[q["k"]] - q["left"], q["x"], q["y"]
        if q["k"] == "SporeCloud":
            k = min(1, q["left"] / 24)
            out.append((x, y, 0.38 * k, 0.13 * k, 0.42 * k))
        elif q["k"] == "MushroomBlast":
            k = math.exp(-age / 9)
            out += [(x, y, 1.3 * k, 0.6 * k, 1.25 * k), (x, y - 100 * (1 - k), 0.75 * k, 0.3 * k, 0.75 * k)]
        elif q["k"] == "ChannelBlast":
            k, w = math.exp(-age / 26), max(0, min(0.7, age / 14))
            c = tuple(1 + (v - 1) * w for v in L(hue(age // 9), 1))
            out += [(x, y, *(v * 1.6 * k for v in c)), (x, y - 225 * (1 - math.exp(-age / 23)), *(v * 1.3 * k for v in c))]
        elif q["k"] == "RainbowSpore":
            out.append((x, y, *L(hue(age // 5 + q["i"]), 0.4)))
        elif q["k"] == "PolymorphBolt":
            out.append((x, y, 0.5, 0.15, 0.45))
        elif q["k"] == "MushroomMissile" and age >= q["a"][0]:
            out.append((x - 18 * math.cos(q["turn"]), y - 18 * math.sin(q["turn"]), 0.55, 0.22, 0.55))
        elif q["k"] == "RainbowLaser" and age >= 36:
            k = 1 if age < 48 else 1 - (age - 48) / 14
            for d in range(-560, 561, 90):
                out.append((x + math.cos(q["a"][0]) * d, y + math.sin(q["a"][0]) * d, 0.62 * k, 0.44 * k, 0.66 * k))
    return out


# ---- a scene ----------------------------------------------------------------------------------------------------------------------------------------------

def ask(magic, row, air, w, h, cam):
    got = {"q": {}, "p": [], "comb": [], "ray": []}
    for q in row["q"]:
        k = (q["k"], q["i"])
        if q["k"] == "SporeCloud":
            got["q"][k] = magic.mist(q)
        elif q["k"] == "MushroomBlast":
            got["q"][k] = magic.blast(q, 125, F["MushroomBlast"], False)
        elif q["k"] == "ChannelBlast":
            got["q"][k] = magic.blast(q, 250, F["ChannelBlast"], True)
        elif q["k"] == "MushroomMissile" and F[q["k"]] - q["left"] >= q["a"][0] and q["left"] <= 36:
            got["q"][k] = magic.reach(q)
        elif q["k"] == "RainbowLaser":
            got["ray"].append(magic.ray(q, w, h, cam))
        elif q["k"] == "PrismVolley":
            got["comb"].append(magic.comb(q, w, h, cam))
    for p in air.m.puffs:
        got["p"].append((list(p), magic.puff(p)))
    for n in row["n"]:
        if n["k"] == "ChannelMushroom":
            magic.halo(int(n["a"][1]), n["w"])
    return got


def paint(st, row, got, magic, air_state, light, trail, who, vanilla):
    b = row.get("b")
    t = b["time"] if b else 0
    # behind everybody: the big cloud
    for q in row["q"]:
        if q["k"] == "ChannelBlast":
            key, _, _, at = got["q"][(q["k"], q["i"])]
            x, y = st.at(q["x"], q["y"])
            magic.lay(st, key, "BlastCloud", snap(x - at[0]), snap(y - at[1]), False)
            magic.lay(st, key, "BlastLight", snap(x) - 1100, snap(y) - 700, True)
    for n in reversed(row["n"]):
        if n["k"] == "Frog":
            fv.frog(st, n, light(n["x"], n["y"]), vanilla, t)
        else:
            fv.creature(st, n, light(n["x"], n["y"]), magic)
    if b:
        hidden = b["phase"] == "Dying" and t >= 112 or b["phase"] == "Teleport" and 7 <= t < 14
        fv.boss(st, b, light(b["x"], b["y"] - 50), hidden)
        for p, pic in got["p"]:
            if pic:
                gas(st, magic, pic, p[0], p[1])
    for q in row["q"]:
        if q["k"] == "SporeCloud" and got["q"][(q["k"], q["i"])]:
            gas(st, magic, got["q"][(q["k"], q["i"])], q["x"], q["y"])
    for q in row["q"]:
        k = (q["k"], q["i"])
        x, y = st.at(q["x"], q["y"])
        if q["k"] == "MushroomMissile" and k in got["q"]:
            key, side = got["q"][k]
            magic.lay(st, key, "Reach", snap(x - side / 2), snap(y - side / 2), False)
        if q["k"] == "MushroomBlast":
            key, _, _, at = got["q"][k]
            magic.lay(st, key, "BlastCloud", snap(x - at[0]), snap(y - at[1]), False)
            magic.lay(st, key, "BlastLight", snap(x - at[0]), snap(y - at[1]), True)
    air_state.draw(st, light)
    for key in got["comb"]:
        magic.lay(st, key, "CombLight", 0, 0, True)
        magic.lay(st, key, "Comb", 0, 0, False)
    for ray in got["ray"]:
        magic.draw_ray(st, ray)
    for q in row["q"]:
        fv.shot(st, q, light(q["x"], q["y"]), trail.get((q["k"], q["i"]), []))
    who.draw(st, row["p"], light(row["p"][0], row["p"][1] - 24))


snap = cv.snap


def gas(st, magic, pic, x, y):
    key, body, glow, w, h = pic
    x, y = st.at(x, y)
    magic.lay(st, key, body, snap(x - w / 2), snap(y - h / 2), False)
    magic.lay(st, key, glow, snap(x - w / 2), snap(y - h / 2), True)


class Still:
    """The pool as it was at a tick."""

    def __init__(self, motes):
        self.all, self.m = [list(m) for m in motes.all], motes

    def draw(self, st, light):
        keep, self.m.all = self.m.all, self.all
        self.m.draw(st, light)
        self.m.all = keep


def load(args, name):
    return [json.loads(line) for line in open(os.path.join(args.trace, "trace_fungi_%s.jsonl" % name), encoding="utf-8")]


def save(shots, file, args, slack, focus, screen):
    """g.save, but what the first picture's few colours got wrong is put right by the second."""
    from PIL import ImageChops
    if screen:
        shots = [q.resize((q.width // 2, q.height // 2), Image.NEAREST) for q in shots]
        focus = tuple(v // 2 for v in focus)
    path = "%s/%s_%s.gif" % (args.out, DATE, file)
    out = [shots[0].quantize(palette=g.table_of((shots[0].crop(focus), 150), (shots[0], 105)), dither=Image.Dither.NONE)]
    shown = out[0].convert("RGB")
    for k, q in enumerate(shots[1:]):
        r, gr, b = ImageChops.difference(q, shown).split()
        same = ImageChops.lighter(ImageChops.lighter(r, gr), b).point(lambda v, s=slack: 255 if v <= s else 0)
        other = ImageChops.invert(same)
        box = other.getbbox() or (0, 0, 1, 1)
        moved = q.crop(box)
        moved.paste((0, 0, 0), (0, 0), same.crop(box))
        step = q.quantize(palette=g.table_of((moved, 255)), dither=Image.Dither.NONE)
        step.paste(255, (0, 0), same)
        out.append(step)
        shown.paste(q, (0, 0), other)
    out[0].save(path, save_all=True, append_images=out[1:], duration=TPF * 1000 // 60, loop=0, optimize=False, disposal=1, transparency=255)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(out), len(out) * TPF / 60, os.path.getsize(path) / 1e6))
    if args.contacts:
        im, pics = Image.open(path), []
        for k in range(20):
            im.seek(round(k * (im.n_frames - 1) / 19))
            pics.append(im.convert("RGB").resize((im.width // 2, im.height // 2), Image.BOX) if not screen else im.convert("RGB").resize((im.width * 2 // 3, im.height * 2 // 3), Image.BOX))
        w, h = pics[0].size
        page = Image.new("RGB", (4 * (w + 4), 5 * (h + 4)), (90, 90, 90))
        for k, q in enumerate(pics):
            page.paste(q, (k % 4 * (w + 4), k // 4 * (h + 4)))
        page.save(os.path.join(args.contacts, file + ".png"))


def play(args, name, a, b, view, file, slack=9, focus=None, screen=False):
    shots = film(args, name, a, b, view)
    save(shots, file, args, slack, focus or (60, 40, shots[0].width - 60, shots[0].height - 40), screen)


def film(args, name, a, b, view, old=False):
    """The pictures of a recorded stretch; `old`: as 0.81.1 drew it."""
    cave = cv.cached("cave", lambda: fv.Cave(args.trace, args.vanilla))
    rows = load(args, name)[:b]
    x0, y0, w, h = view(cave, rows)
    cam = s81.Set(cave, x0, y0, w, h)
    magic, air, who = fv.Magic(args.bench), Air(), s81.Walker()
    ready = []
    for k, row in enumerate(rows):
        air.tick(row)
        if k >= a and (k - a) % TPF == 0:
            ready.append((row, (before.ask if old else ask)(magic, row, air, w * 16, h * 16, cam.cam), Still(air.m), {q: list(v) for q, v in air.trail.items()}, air.flash))
    magic.run()
    shots = []
    for row, got, still, trail, flash in ready:
        st = cam.stage(lights(row))
        (before.paint if old else paint)(st, row, got, magic, still, lambda x, y: cam.light_at(st, x, y), trail, who, args.vanilla)
        if flash:
            k = (flash / 36) ** 2 * 0.95
            st.img = Image.blend(st.img, Image.new("RGB", st.img.size, (255, 255, 255)), k)
        shots.append(st.img)
    return shots


def round_(cx, cy, w, h):
    """A view `w` x `h` tiles whose middle is (cx, cy) tiles from the floor he is fought on."""
    def view(cave, rows):
        return int(cave.floor[0] // 16) + cx - w // 2, int(cave.floor[1] // 16) + cy - h // 2, w, h
    return view


class before:
    """How 0.81.1 drew the same things (its code, its sheets, its shader): for `compare`."""
    dir = ""

    @staticmethod
    def sheet(st, name, box, x, y, c=(255, 255, 255, 255)):
        rgb, a = cv.cached(("old", name, box), lambda: cv.premultiplied(Image.open(os.path.join(before.dir, name + ".png")).convert("RGBA").crop(box)))
        st.put(rgb, a, snap(x), snap(y), c)

    @staticmethod
    def ask(magic, row, air, w, h, cam):
        got = {}
        for q in row["q"]:
            if q["k"] != "PrismVolley":
                continue
            age, p = F["PrismVolley"] - q["left"], int(q["a"][0])
            slant = 0 if p < 2 else (-math.pi / 6 if p % 2 == 0 else math.pi / 6)
            d = (math.sin(slant), math.cos(slant) * (1 if p in (0, 2, 3) else -1))
            n = (abs(d[1]), -math.copysign(1, d[1]) * d[0])
            reach = abs(d[0]) * 1920 + abs(d[1]) * 1200
            beam = age >= 45
            strength = (1 if age < 67 else 1 - (age - 67) / 10) if beam else 0.25 + 0.6 * age / 45
            front = 2 * reach * min(1, (age - 44) / 8) if beam else 2 * reach
            key = "oldcomb%d_%d" % (q["i"], age)
            magic.b.ask(key, os.path.join(before.dir, "PrismBeams.fxc"), "Technique1", w, h, "add", (), uQuadTopLeft=cam, uQuadSize=(w, h), uScreenPosition=cam, uCenter=(q["x"], q["y"]), uHalf=(1920, 1200), uDir=d, uNormal=n,
                        uPeriod=32 + abs(n[0]) * 20 + abs(n[1]) * 42 + 20, uWidth=32, uOffset=q["a"][1], uAlongMin=-reach, uFront=front, uHead=int(beam and front < 2 * reach), uMode=int(beam), uStrength=max(0, strength),
                        uTime=age / 60, uColors=fv.TABLE)
            got[q["i"]] = (key, max(0, strength))
        return got

    @staticmethod
    def paint(st, row, got, magic, air_state, light, trail, who, vanilla):
        b, s = row.get("b"), before.sheet
        for n in reversed(row["n"]):
            x, y = st.at(n["x"], n["y"])
            l, a = lit(light(n["x"], n["y"])), n["a"]
            if n["k"] == "FloatyMushroom":
                f, w, h = 0 if n["vx"] < -0.45 else 2 if n["vx"] > 0.45 else 1, 24, 24
            elif n["k"] == "OrbitMushroom":
                f, w, h = int(a[2]) // 15 % 2 if a[2] < 300 else 2 + (int(a[2]) - 300) // 8 % 2, 32, 32
            elif n["k"] == "ChannelMushroom":
                f, w, h = min(5, int(a[1] * 6 / 300)), 84, 72
                y, l = st.at(0, n["b"])[1] - 36, lit(l[:3], 0.5)
            else:
                fv.creature(st, n, l[:3], magic)
                continue
            for name, c in ((n["k"], l), (n["k"] + "_Glow", (255, 255, 255, 255))):
                s(st, name, (0, f * (h + 2), w, f * (h + 2) + h), x - w / 2, y - h / 2, c)
        if b:
            fv.boss(st, b, light(b["x"], b["y"] - 50), b["phase"] == "Teleport" and 7 <= b["time"] < 14)
        for q in row["q"]:
            age, (x, y) = F[q["k"]] - q["left"], st.at(q["x"], q["y"])
            if q["k"] == "SporeCloud":
                f, k = min(14, age // 6), 0.55 * min(1, q["left"] / 24)
                s(st, "SporeCloud", (0, f * 66, 64, f * 66 + 64), x - 32, y - 32, (int(255 * k),) * 4)
            elif q["k"] == "MushroomBlast" and age < 20:
                f, k = min(5, age // 3), (20 - age) / 4 if age >= 16 else 1
                s(st, "MushroomBlast", (f % 2 * 258, f // 2 * 258, f % 2 * 258 + 256, f // 2 * 258 + 256), x - 128, y - 128, (int(255 * k),) * 4)
            elif q["k"] == "MushroomMissile":
                f = round(q["turn"] / math.tau * 16) % 16
                s(st, "MushroomMissile", (f * 34, 0, f * 34 + 32, 32), x - 16, y - 16, lit(light(q["x"], q["y"]), 0.6))
                if age >= q["a"][0] and q["left"] <= 36:
                    k = 0.35 + 0.65 * (1 - q["left"] / 36)
                    for i in range(130):
                        if i % 4 != 3:
                            an = i * math.tau / 130 + row["t"] / 60 * 1.6
                            st.put(Image.new("RGB", (2, 2), tuple(int(v * k) for v in ((255, 132, 64) if i % 4 == 0 else (144, 52, 39)))), None, int(x + math.cos(an) * 125) & ~1, int(y + math.sin(an) * 125) & ~1, (255, 255, 255, 0))
            elif q["k"] == "PrismVolley":
                key, k = got[q["i"]]
                st.put(magic.b.get(key).convert("RGB"), None, 0, 0, (int(255 * k),) * 3 + (0,))
            elif q["k"] == "RainbowLaser" and age < 48:
                before.laser(st, x, y, q["a"][0], age, row["b"]["clock"])
        who.draw(st, row["p"], light(row["p"][0], row["p"][1] - 24))

    @staticmethod
    def laser(st, x, y, a, age, clock):
        beam = age >= 36
        k = 1 - (age - 36) / 12 * 0.6 if beam else 0.25 + 0.55 * age / 36
        dx, dy = math.cos(a), math.sin(a)
        over = Image.new("RGB", (st.w, st.h))
        d = ImageDraw.Draw(over)
        step, wide = (32, 14) if beam else (20, 2)
        if beam:                                                   # its bloom, roughly
            for w0, m in ((34, 0.10), (26, 0.13), (20, 0.16)):
                for i in range(-40, 41):
                    c = hue(i + 47 + clock // 6)
                    d.line((x + dx * i * step, y + dy * i * step, x + dx * (i + 1) * step, y + dy * (i + 1) * step), fill=tuple(int(v * k * m) for v in c), width=w0)
        for i in range(-60, 61):
            far = i * step + (1500 % step)
            c = tuple(int(v * k * 0.7) for v in hue(int((far + 1500) / step) + clock // 6))
            to = far + (step if beam else 8)
            d.line((x + dx * far, y + dy * far, x + dx * to, y + dy * to), fill=c, width=wide)
        if beam:
            d.line((x - dx * 1500, y - dy * 1500, x + dx * 1500, y + dy * 1500), fill=(int(255 * k),) * 3, width=2)
        st.put(over, None, 0, 0, (255, 255, 255, 0))


@scene
def scene_compare(args):
    """0.81.1 beside it, the same recorded moments."""
    before.dir = args.old
    shots = []
    for title, name, a, b, (cx, cy) in (("Falling mushrooms, their spore mist", "rain", 330, 408, (17, 0)), ("The laser", "rain", 330, 396, (7, 2)), ("The toadstools that hatch", "orbit", 342, 426, (21, -9)),
                                        ("The mushroom missile", "missile", 126, 216, (18, -11)), ("The prism", "prism", 66, 154, (16, -3)), ("The rainbow mushroom", "channel", 250, 404, (22, -18))):
        view = round_(cx, cy, 28, 26)
        for p, q in zip(film(args, name, a, b, view, old=True), film(args, name, a, b, view)):
            page = Image.new("RGB", (p.width * 2 + 6, p.height + 52), (20, 20, 28))
            page.paste(p, (0, 26))
            page.paste(q, (p.width + 6, 26))
            s81.say(page, p.width // 2, 4, "Before", (240, 150, 130), 16, True)
            s81.say(page, p.width + 6 + q.width // 2, 4, "Now", (150, 235, 180), 16, True)
            s81.say(page, page.width // 2, page.height - 22, title, size=16, centre=True)
            shots.append(page)
    save(shots, "boss-fungimancer-before-after", args, 12, (30, 30, shots[0].width - 30, shots[0].height - 40), False)


@scene
def scene_rain(args):
    play(args, "rain", 300, 620, round_(16, -6, 56, 32), "boss-fungimancer-rain-and-laser")


@scene
def scene_missile(args):
    play(args, "missile", 40, 250, round_(16, -10, 52, 36), "boss-fungimancer-missile")


@scene
def scene_orbit(args):
    play(args, "orbit", 262, 560, round_(17, -6, 52, 32), "boss-fungimancer-orbit-and-toads")


@scene
def scene_channel(args):
    play(args, "channel", 110, 420, round_(14, -14, 100, 56), "boss-fungimancer-rainbow-mushroom", slack=12, screen=True)


@scene
def scene_prism(args):
    play(args, "prism", 30, 330, round_(10, -8, 100, 56), "boss-fungimancer-prism", slack=12, screen=True)


@scene
def scene_spores(args):
    play(args, "spores", 20, 190, round_(14, -7, 56, 32), "boss-fungimancer-spores-and-burp")


@scene
def scene_teleport(args):
    play(args, "teleport", 5, 90, round_(16, -5, 46, 28), "boss-fungimancer-teleport")


@scene
def scene_death(args):
    play(args, "death", 60, 220, round_(19, -8, 40, 24), "boss-fungimancer-death")


@scene
def scene_sheet(args):
    """Every sprite of it at twice its size: what he rains, what circles him, what he grows, his missile, his spores and what he burps."""
    A = fv.A

    def cells(name, w, h, cols, ks):
        im = Image.open(fv.HOME + name + ".png").convert("RGBA")
        return [im.crop((k % cols * (w + 2), k // cols * (h + 2), k % cols * (w + 2) + w, k // cols * (h + 2) + h)) for k in ks]
    turns, steps, heads = A["CapTurns"], A["DriftSteps"], A["MissileHeadings"]
    rows = [("What he rains: it opens and closes as it sinks, and leans into its sway", cells("NPCs/FloatyMushroom", A["DriftWidth"], A["DriftHeight"], steps, [2 * steps + k for k in range(0, 16, 2)] + [k for k in range(0, 16, 4)] + [4 * steps + k for k in range(0, 16, 4)])),
            ("What circles him: it turns; in its last second the toad in it wakes", cells("NPCs/OrbitMushroom", A["CapWidth"], A["CapHeight"], turns, [turns + k for k in range(0, 16, 3)] + [3 * turns + k for k in (0, 5, 7, 9, 10, 12, 14, 17, 19)])),
            ("The rainbow one: five seconds", cells("NPCs/ChannelMushroom", A["RainWidth"], A["RainHeight"], A["RainColumns"], [1, 7, 14, 21, 28, 38, 48, 58])),
            ("His missile: waiting, then on its way (25 headings, mirrored)", cells("Projectiles/MushroomMissile", A["MissileCell"], A["MissileCell"], heads, [12] + [heads * (1 + k % 4) + k for k in (0, 3, 6, 9, 12, 15, 18, 21, 24)])),
            ("His spores, and what he burps", cells("Projectiles/RainbowSpore", A["SporeCell"], A["SporeCell"], A["SporeTurns"], range(0, 16, 2)) + cells("Projectiles/PolymorphBolt", A["BubbleCell"], A["BubbleCell"], A["Bubbles"], range(0, 12, 2)))]
    z = 2
    w = max(sum(c.width * z + 6 for c in q) for _, q in rows) + 16
    page = Image.new("RGB", (w, sum(max(c.height for c in q) * z + 32 for _, q in rows) + 8), (30, 33, 54))
    y = 6
    for title, q in rows:
        s81.say(page, 10, y, title, (232, 205, 120), 15)
        x, high = 8, max(c.height for c in q) * z
        for c in q:
            big = c.resize((c.width * z, c.height * z), Image.NEAREST)
            page.paste(big, (x, y + 22 + high - big.height), big)
            x += big.width + 6
        y += high + 32
    path = "%s/%s_boss-fungimancer-mushrooms.png" % (args.out, DATE)
    page.save(path, optimize=True)
    print(path, page.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace", required=True)
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--bench", required=True)
    ap.add_argument("--old", default="")
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--contacts", default="")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    for name, fn in SCENES.items():
        if not args.only or name in args.only.split(","):
            fn(args)


if __name__ == "__main__":
    main()
