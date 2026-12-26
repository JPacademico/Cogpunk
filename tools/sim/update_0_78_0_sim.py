"""D5 proofs for Cogpunk 0.78.0: the Salamancer's last charge made anew, the Irradiated Scales, the poem on the Fundamental Stones and the Last Ghedalari's lessons.
Run from the repo root:

    python -P tools/sim/update_0_78_0_sim.py --bench EXE [--trace DIR] [--vanilla DIR] [--only charge,beam,...] [--out DIR] [--contacts DIR]

Writes docs/media/2026-12-26_*:
    boss-salamancer-last-charge.gif    a twentieth of her life left: eight seconds (cut), and what comes then
    boss-salamancer-omega-beam.gif     the beam alone, from the last instants of the charge until it has closed
    artifact-irradiated-scales.gif     lighting up in a fight, burning, going out
    artifact-irradiated-scales.png     the item, the buff, the scales worn
    secrets-stone-poem.gif             five stones touched in a wrong order, then in the right one
    secrets-stone-poem.png             each stone's verse as it reads, and the poem as he recites it
    town-ghedalari-lessons.gif         his balloons

Her part (--trace, --vanilla) is drawn as update_0_77_0_sim.py's: every position, state and hit was written down tick by tick by the mod's own code on a dedicated server
(tools/server-test --only facility --record, COGTEST_PART=attacks). The beam, the sun and the bent air are the mod's own compiled shaders, run through the game's own graphics
library by tools/fx-bench (--bench: its fxbench.exe). Left out: sound, the planes' parallax, part of the dust.
"""
import argparse
import math
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SCENES = {}
DATE = "2026-12-26"
OMEGA, HAZE, NOISE = ("Assets/Effects/" + n for n in ("SalamancerOmega.fxc", "SalamancerHaze.fxc", "PlasmaNoise.png"))


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


# ================================================================================================
# the shader bench
# ================================================================================================
class Bench:
    """Runs quads through the mod's compiled effects, many at once: `ask` returns a key, `run` renders whatever was asked for, `get` gives the picture."""

    def __init__(self, exe):
        self.exe, self.dir, self.jobs, self.n = os.path.abspath(exe), tempfile.mkdtemp(prefix="fxbench_"), {}, 0

    def path(self, key):
        return os.path.join(self.dir, key + ".png").replace("\\", "/")

    def ask(self, key, effect, technique, w, h, blend, textures=(), **values):
        if key in self.jobs or os.path.exists(self.path(key)):
            return key
        row = [os.path.abspath(effect), technique, self.path(key), w, h, 255, 255, 255, "blend=" + blend, "bg=" + ("0,0,0,0" if blend == "alpha" else "0,0,0")]
        row += ["@%d=%s" % (k, os.path.abspath(p)) for k, p in textures]
        row += ["%s=%s" % (n, ",".join("%.5f" % q for q in v) if isinstance(v, (tuple, list)) else "%.5f" % v) for n, v in values.items()]
        self.jobs[key] = "\t".join(str(c) for c in row)
        return key

    def run(self):
        if not self.jobs:
            return
        self.n += 1
        names = os.path.join(self.dir, "jobs%d.txt" % self.n)
        with open(names, "w", encoding="utf-8") as out:
            out.write("\n".join(self.jobs.values()))
        done = subprocess.run([self.exe, "quads", names], cwd=os.path.dirname(self.exe), capture_output=True, text=True)
        missing = [k for k in self.jobs if not os.path.exists(self.path(k))]
        if missing:
            sys.exit("the bench left out %d of %d: %s\n%s" % (len(missing), len(self.jobs), missing[:3], done.stderr[-800:]))
        self.jobs = {}

    def get(self, key):
        return Image.open(self.path(key))


# ================================================================================================
# her last charge (Salamancer.CriticalVisuals.cs, SalamancerOmega.cs, SalamancerHaze.cs)
# ================================================================================================
FOOT = 130


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease(a, b, t):
    t = clamp(t)
    return a + (b - a) * t * t * (3 - 2 * t)


class Charge:
    """The numbers of it at a tick, as the code works them out."""

    def __init__(self, s, cv):
        self.ticks, self.beam, self.rest, self.last = (int(s[k]) for k in ("CriticalTicks", "CriticalBeam", "CriticalRest", "CriticalLast"))
        self.wave, self.half, self.climb = s["CriticalWave"], cv["BeamHalf"], cv["BeamClimb"]
        self.pilot, self.close, self.ring = int(cv["PilotTicks"]), cv["CloseTicks"], int(cv["RingTicks"])

    def wide(self, t):
        if t >= self.ticks or t < 70:
            return 0.0
        grown, fall = 18 + 122 * ((t - 70) / (self.ticks - 70)) ** 1.25, clamp((t - self.ticks + 18) / 12)
        return grown + (9 - grown) * fall * fall

    def open(self, after):
        if after < 0 or after >= self.beam:
            return 0.0
        come = 0.16 + (1.18 - 0.16) * after / 6 if after < 6 else ease(1.18, 1.0, (after - 6) / 12) if after < 18 else 1.0
        go = clamp((self.beam - after) / self.close)
        return come * go * go * (3 - 2 * go)

    def thread(self, after):
        return (after + self.pilot + 1) * 240.0 if after < 0 else 4000.0 if after < 14 or self.beam - 9 < after < self.beam + 4 else 0.0

    def dark(self, t):
        if t >= self.ticks:
            return clamp((self.ticks + self.beam + 20 - t) / 40) * 0.58
        k, end = min(1.0, t / 26) * (0.30 + 0.34 * t / self.ticks), clamp((t - self.ticks + self.last) / 24)
        return k + (0.90 - k) * end


def charge_scene(args, cuts, file, note, focus, slack, zoom=1.0, cross=False):
    """Stretches of the recorded charge: (from, to, left column, top row, columns, rows), ticks of the charge itself."""
    import update_0_75_0_sim as f
    import update_0_77_0_sim as g
    from update_0_75_0_sim import S, TPF, Place, Shot, Walker, add, bar, blit, boss_lights, cached, consts, draw_boss, draw_jaw, events, halo, light_of, moments, rows_of, sheet, shot_lights, snap, words
    f.base.DATE = DATE
    f.base.ARGS = f.last.now.night.ARGS = args
    cv, bench = consts(f.BOSS + ".CriticalVisuals.cs"), Bench(args.bench)
    c, place, who = Charge(S, cv), Place(args), Walker()
    rows = rows_of("critical", args)
    t0 = next(k for k, r in enumerate(rows) if r["n"] and r["n"][0]["phase"] == "Critical")
    home, white_heat, green = f.BOSS_HOME, (235, 255, 190), (178, 240, 0)
    lay, ring, shade = g.lay, g.ring, g.shade
    todo, seconds = [], []

    def now(n):
        """Her clock as it is drawn (Salamancer.Clock, 0.79.0): in the slow motion before the beam it goes on evenly between two of her own ticks."""
        return n["a"][1] + (n.get("held", 0.0) if n["phase"] == "Critical" else 0.0)

    def line(d, a, b, thick, colour):
        d.line((*a, *b), fill=colour, width=max(1, int(thick)))

    def jagged(d, a, b, seed, thick, strength, twig):
        n = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        sx, sy, last, swing = -(b[1] - a[1]) / n, (b[0] - a[0]) / n, a, clamp(n * 0.12, 6, 34)
        if sx * 0 + sy < 0 and False:
            sx, sy = -sx, -sy
        for k in range(1, 9):
            p = k / 8
            off = 0 if k == 8 else math.sin(seed * 12.9898 + k * 78.233) * swing * (0.45 + 0.55 * math.sin(p * math.pi))
            q, thin = (snap(a[0] + (b[0] - a[0]) * p + sx * off), snap(a[1] + (b[1] - a[1]) * p + sy * off)), thick * (1 - 0.45 * p)
            line(d, last, q, thin * 2.6 + 2, shade((60, 190, 8), 0.42 * strength))
            line(d, last, q, thin, shade((232, 255, 176), strength))
            if twig and k == 3 + seed % 3:
                at, way = q, ((b[0] - a[0]) * 0.10 + sx * swing * 0.8 * (1 if math.sin(seed * 3.7) > 0 else -1), (b[1] - a[1]) * 0.10 + sy * swing * 0.8 * (1 if math.sin(seed * 3.7) > 0 else -1))
                for m in range(1, 4):
                    w = math.sin(seed * 5.1 + m * 31.7) * swing * 0.3
                    tip = snap(at[0] + way[0] + sx * w), snap(at[1] + way[1] + sy * w)
                    line(d, at, tip, thin * (0.8 - 0.2 * m), shade((170, 250, 80), strength * (1 - 0.22 * m)))
                    at = tip
            last = q

    def step(sh, n):
        """What moves, once a tick."""
        t, rng = int(n["a"][1]), sh.rng
        after, level, end = t - c.ticks, clamp(t / c.ticks), t >= c.ticks - c.last
        m = sh.__dict__.setdefault("made", {"streaks": [], "bits": [], "rings": [], "bolts": [], "wait": 0})
        for b in m["bolts"]:
            b[5] += 1
        m["bolts"] = [b for b in m["bolts"] if b[5] <= b[4]]
        mx, my = n["mouth"][0], n["mouth"][1] - 14 - c.wide(t) / 2
        ceiling, floor = (place.ay + 60) * 16, n["y"]
        if after >= 0:
            open0 = c.open(after)
            if after == 0:
                sh.shake, sh.white = 24, 26
                f.leave(sh, "crack", n["x"], n["y"], n["d"])
                f.leave(sh, "landing", n["x"], n["y"], n["d"])
            if after < c.beam:
                if after % 6 == 0:
                    sh.shake = max(sh.shake, 4 + 8 * open0 * (1 - 0.5 * after / c.beam))
                for _ in range(5):
                    side = rng.choice((-1, 1))
                    sh.mote(n["mouth"][0] + side * (c.half * open0 + rng.uniform(0, 46)), n["mouth"][1] - rng.uniform(30, 640), side * rng.uniform(0.5, 3.5), -rng.uniform(5, 14))
                if after > 3 and open0 > 0.5:
                    for _ in range(1 + rng.randrange(2)):
                        side, far = rng.choice((-1, 1)), 36 + 330 * rng.random() ** 3.4
                        fx, fy = n["mouth"][0] + side * c.half * open0 * 0.97, n["mouth"][1] - rng.uniform(70, 700)
                        m["bolts"].append([(fx, fy), (fx + side * far, fy + rng.uniform(-0.7, 0.5) * far), rng.randrange(1, 9999), 2 + far * 0.008, rng.randrange(5, 12), 0])
                if after % 4 == 0:
                    f.grit(sh, n["x"], n["y"], 210, 5, 7)
            elif after % 3 == 0:
                sh.dust(31, n["mouth"][0] + rng.uniform(-8, 8), n["mouth"][1], rng.uniform(-0.8, 0.8), -rng.uniform(0.8, 2.4), 1.9, 44, -0.01)
            m["bits"] = [b for b in m["bits"] if b[7]]
            if 2 < after < c.beam - 20 and len(m["bits"]) < 44:
                for _ in range(2):
                    if rng.random() < 0.6:
                        side = rng.choice((-1, 1))
                        m["bits"].append([n["mouth"][0] + side * rng.uniform(c.half * 0.9, c.half + 70), ceiling + 4, side * rng.uniform(0.4, 4), rng.uniform(0, 2), 0, 0, rng.randrange(1, 5), True])
            for b in m["bits"]:
                b[3] = min(b[3] + 0.34, 13)
                b[0] += b[2]
                b[1] += b[3]
            m["bits"] = [b for b in m["bits"] if b[1] < floor - 4]
            if 4 < after < c.beam + 60 and rng.random() < 0.5:
                sh.mote(n["mouth"][0] + rng.uniform(-1, 1) * (c.half + 16), ceiling + 6, rng.uniform(-0.4, 0.4), rng.uniform(2, 6))
            return
        for s in m["streaks"]:
            s[4] += 1
        m["streaks"] = [s for s in m["streaks"] if s[4] < s[3]]
        want = 0 if end else 12 + int(cv["MaxStreaks"] * level * 0.95)
        while len(m["streaks"]) < want and t > 24 and rng.random() < 0.8:
            m["streaks"].append([rng.uniform(0, math.tau), rng.uniform(240, 820), rng.uniform(0.6, 1.5), rng.randrange(34, 62) - int(16 * level), 0])
        for b in m["bits"]:
            if end:
                d = math.hypot(mx - b[0], my - b[1]) or 1
                b[2] += ((mx - b[0]) / d * 9 - b[2]) * 0.12
                b[3] += ((my - b[1]) / d * 9 - b[3]) * 0.12
            elif n["y"] - b[1] > b[4]:
                b[3] += (math.sin(t * 0.09 + b[5]) * 0.35 - b[3]) * 0.12
            b[0] += b[2]
            b[1] += b[3]
        m["bits"] = [b for b in m["bits"] if not (end and math.hypot(mx - b[0], my - b[1]) < 20)]
        if not end and len(m["bits"]) < 6 + int(34 * level) and rng.random() < 0.6:
            m["bits"].append([n["x"] + rng.uniform(-230, 230), n["y"] - 2, 0.0, -rng.uniform(0.6, 2.2), rng.uniform(24, 210), rng.randrange(9), rng.randrange(1, 4), False])
        m["rings"] = [r + 1 for r in m["rings"] if r < c.ring]
        m["wait"] -= 1
        if t > 60 and not end and m["wait"] <= 0 and len(m["rings"]) < 4:
            m["wait"] = 46 - int(30 * level)
            m["rings"].append(1)
        if t % 15 == 0 and not end and t > 60:
            sh.shake = max(sh.shake, 1 + 6 * level * level)
        if t > 90 and not end and rng.random() < 0.03 + 0.30 * level * level:
            a, far = rng.uniform(0, math.tau), rng.uniform(170, 330 + 330 * level)
            fx, fy = mx + math.cos(a) * far, min(floor - 2, max(ceiling, my + math.sin(a) * far))
            m["bolts"].append([(fx, fy), (mx + math.cos(a) * c.wide(t) * 0.42, my + math.sin(a) * c.wide(t) * 0.42), rng.randrange(1, 9999), 2 + 2 * level, rng.randrange(6, 13), 0])
        if rng.random() < 0.15 + 0.5 * level:
            sh.dust(1, n["x"] + rng.uniform(-600, 600), ceiling + 20, 0, rng.uniform(1, 4), 1.0, 60, 0.1)

    def bolts(sh, d):
        for a, b, seed, thick, life, age in sh.made["bolts"]:
            jagged(d, sh.at(*a), sh.at(*b), seed + age // 2 * 37, thick, min(1.0, (1 - age / life) * 2), True)

    def behind(sh, n):
        t = now(n)
        level, after, m = clamp(t / c.ticks), t - c.ticks, sh.made
        fade = min(1.0, t / 40) if after < 0 else clamp(1 - after / 30)
        x, y = sh.at(n["x"], n["y"])
        if fade > 0:
            turned = int(t * t * 0.00042 + t * 0.03) % 6
            add(sh.img, light_of(home + "CriticalTrefoil", (0, turned * 330, 328, turned * 330 + 328)), (snap(x) - 164, snap(y - 190) - 164),
                (0.14 + 0.40 * level) * (0.7 + 0.3 * math.sin(t * (0.07 + 0.30 * level * level))) * fade)
        q, hot = max(0, min(4, int(level * 5))), min(1.0, t / 60) if after < 0 else clamp(1 - (after - c.beam) / c.rest)
        blit(sh.img, cached(("split", q), lambda: sheet(home + "CriticalSplit").crop((0, q * 30, 440, q * 30 + 28))), snap(x) - 220, snap(y) - 2, alpha=hot)
        if after < 0:
            mx, my = sh.at(n["mouth"][0], n["mouth"][1] - 14 - c.wide(t) / 2)

            def streaks(d):
                for s in m["streaks"]:
                    p, tone = s[4] / s[3], shade((120 + int(100 * s[4] / s[3]), 240, 40), 0.25 + 0.65 * s[4] / s[3])
                    head = g.along(s, p, mx, my)
                    for k in (1, 2, 3):
                        tail = g.along(s, max(0.0, p - 0.035 * k), mx, my)
                        line(d, tail, head, (4 if p > 0.5 else 3) if k == 1 else 3 - k + 1, shade(tone, (1, 0.7, 0.45)[k - 1]))
                        head = tail
                for r in m["rings"]:
                    p = r / c.ring
                    ring(d, mx, my, 430 + (c.wide(t) / 2 - 430) * p * p, 2 + 2 * p, shade((110, 230, 20), 0.08 + 0.42 * p))
            lay(sh, streaks)
        falls = [b for b in m["bits"] if b[7]]
        if falls:
            def tails(d):
                for b in falls:
                    px, py = sh.at(b[0], b[1])
                    line(d, (px + 4, py + 4), (px + 4 - b[2] * 3.5, py + 4 - b[3] * 3.5), 2 + b[6], shade((90, 220, 10), 0.45))
            lay(sh, tails)
        d = ImageDraw.Draw(sh.img)
        for b in m["bits"]:
            px, py = sh.at(b[0], b[1])
            px, py, size = snap(px), snap(py), 2 + b[6] * 2
            d.rectangle((px, py, px + size - 1, py + size - 1), fill=(24, 34, 30, 255))
            d.rectangle((px, py, px + size - 3, py + size - 3), fill=tuple(int(u + (v - u) * (0.75 if b[7] else 0.5 * level)) for u, v in zip((64, 84, 74), green)) + (255,))

    def orbits(sh, x, y, wide, level, t, front):
        if level < 0.22 or t >= c.ticks - c.last:
            return
        radius, come, clock = wide * 0.86 + 26, min(1.0, (level - 0.22) * 6), t * (0.10 + 0.12 * level)

        def draw(d):
            for k in range(3):
                tilt, turn = math.pi / 3 * k + 0.35, clock + k * 2.1
                u, v = (math.cos(tilt) * radius, math.sin(tilt) * radius), (-math.sin(tilt) * radius * 0.36, math.cos(tilt) * radius * 0.36)
                spot = lambda a: (x + u[0] * math.cos(a) + v[0] * math.sin(a), y + u[1] * math.cos(a) + v[1] * math.sin(a))
                last = spot(turn)
                for q in range(1, 15):
                    a = turn - q * 0.17
                    now = spot(a)
                    if (math.sin(a) > 0) == front:
                        fade = 1 - q / 15
                        line(d, last, now, 4 if fade > 0.6 else 2, shade((130, 240, 20), come * fade * (1 if front else 0.5)))
                    last = now
                if (math.sin(turn) > 0) == front:
                    ex, ey = spot(turn)
                    d.rectangle((snap(ex) - 3, snap(ey) - 3, snap(ex) + 2, snap(ey) + 2), fill=shade((250, 255, 222), come))
        lay(sh, draw)

    def fire(sh, key, x, y):
        a, b = bench.get(key + "a").convert("RGBA"), bench.get(key + "b").convert("RGB")
        return a, b

    def beam(sh, n, after):
        x, y = (snap(v) for v in sh.at(*n["mouth"]))
        key = "beam%.2f" % after
        a, b = fire(sh, key, x, y)
        at = (x - a.width // 2, y + FOOT - a.height)
        sh.img.paste(a.convert("RGB"), at, a.getchannel("A"))
        add(sh.img, b, at)

    def front(sh, n):
        t = now(n)
        level, after, end = clamp(t / c.ticks), t - c.ticks, t >= c.ticks - c.last
        if after >= -c.pilot and (c.open(after) > 0 or c.thread(after) > 0):
            beam(sh, n, after)
        if after >= 0:
            x, y = sh.at(*n["mouth"])
            hole, top = min(1.0, after / 6) * clamp((c.beam + 60 - after) / 60), sh.at(0, (place.ay + 60) * 16)[1]
            if hole > 0:
                w = int(c.half * 4.4)
                add(sh.img, halo(w, 150, (90, 220, 20)), (x - w / 2, top - 75), 0.85 * hole)
                for side in (-1, 1):
                    add(sh.img, halo(96, 40, (250, 255, 190)), (x + side * (c.half * max(0.35, c.open(after)) + 6) - 48, top - 20), 0.9 * hole)
            fx, fy = sh.at(n["x"], n["y"])
            if c.open(after) > 0:
                add(sh.img, halo(1000, 120, (90, 220, 20)), (fx - 500, fy - 60), 0.60 * min(1.0, c.open(after)))
            r = (after + 1) * c.wave

            def walls(d):
                bolts(sh, d)
                if r < 2600:
                    ring(d, fx, fy - 90, r, max(4, 26 - after), shade(white_heat, max(0.2, 1 - after / 22)))
                    ring(d, fx, fy - 90, r * 0.86, max(2, 14 - after * 0.5), shade(green, max(0.1, 0.7 - after / 30)))
                for k in (1, 2, 3, 4):
                    r2 = (after - k * 14) * 24
                    if 0 < r2 < 1500:
                        ring(d, fx, fy - 4, r2, 4, shade((120, 230, 30), 0.55 * (1 - r2 / 1500)), 0.16)
            lay(sh, walls)
            return
        lit0 = int(n["burn"])
        if not end and lit0 > 1 and int(t) % 6 < 4:
            def sparks(d):
                for k in range(1 + int(3 * level)):
                    seed = int(t) // 6 * 7 + k * 13
                    a, b = sh.at(*f.plate_at(n, seed % lit0)), sh.at(*f.plate_at(n, (seed * 3 + 5) % lit0))
                    jagged(d, a, (b[0], b[1] - 14), seed, 2, 1.0, False)
            lay(sh, sparks)
        wide = c.wide(t)
        if wide <= 0:
            return
        x, y = sh.at(n["mouth"][0], n["mouth"][1] - 14 - wide / 2)
        x, y = snap(x) + (0 if end or int(t) // 2 % 2 == 0 else 2 * round(level)), snap(y)
        orbits(sh, x, y, wide, level, t, False)
        lay(sh, lambda d: bolts(sh, d))
        a, b = fire(sh, "sun%.2f" % t, x, y)
        at = (x - a.width // 2, y - a.height // 2)
        add(sh.img, b, at)
        sh.img.paste(a.convert("RGB"), at, a.getchannel("A"))
        orbits(sh, x, y, wide, level, t, True)
        if end:
            k = (t - c.ticks + c.last) / c.last
            ray = 40 + 330 * k ** 3

            def star(d):
                for q, (reach, thick, s) in enumerate(((ray, 2, 0.45 * k), (ray * 0.5, 4, k))):
                    line(d, (x - reach, y), (x + reach, y), thick, shade((170, 255, 90), s))
                    line(d, (x, y - reach * 0.55), (x, y + reach * 0.55), thick, shade((170, 255, 90), s))
            lay(sh, star)

    # first, everything the shaders have to draw
    for a, b, x0, y0, w, h in cuts:
        high = (int((h * 16) + FOOT + 60)) // 2 * 2
        for k in range(a, b, TPF):
            t = now(rows[t0 + k]["n"][0]) if rows[t0 + k]["n"] else None
            if t is None:
                continue
            after, level, wide = t - c.ticks, clamp(t / c.ticks), c.wide(t)
            if after >= -c.pilot and (c.open(after) > 0 or c.thread(after) > 0):
                qw = (int(c.half * 3.2) + 380) // 4 * 4
                v = dict(uQuad=(qw, high), uTime=max(0, after) / 60, uHalf=c.half, uOpen=c.open(after), uCalm=0, uBase=FOOT, uHead=(after + 1) * c.climb, uPilot=c.thread(after))
                bench.ask("beam%.2fa" % after, OMEGA, "OmegaBeam", qw, high, "alpha", ((1, NOISE),), **v)
                bench.ask("beam%.2fb" % after, OMEGA, "OmegaLight", qw, high, "add", ((1, NOISE),), **v)
            if wide > 0:
                radius = wide * 0.58
                size = (int(radius * 5) + 260) // 4 * 4
                v = dict(uQuad=(size, size), uTime=t / 60, uHalf=radius, uOpen=1, uCalm=0, uHeat=1.0 if t >= c.ticks - c.last else level * level)
                bench.ask("sun%.2fa" % t, OMEGA, "OmegaSun", size, size, "alpha", ((1, NOISE),), **v)
                bench.ask("sun%.2fb" % t, OMEGA, "OmegaSunLight", size, size, "add", ((1, NOISE),), **v)
    bench.run()

    # then the hall, tick by tick
    for a, b, x0, y0, w, h in cuts:
        sh = Shot(place, x0, y0, w, h)
        sh.floor, sh.behind, sh.front, place.broken = (place.ay + 96) * 16, behind, front, True
        old, was = rows[t0 + a - 1], None
        for k in range(max(0, a - 60), b):                          # a minute's run-up, unseen, so that the air is as full as it would be
            row = rows[t0 + k]
            n = next((q for q in row["n"] if q["k"] == "Salamancer"), None)
            still = n and was and n["phase"] == was["phase"] == "Critical" and n["a"][1] == was["a"][1]      # a tick on which time holds everything back
            if n and n["phase"] == "Critical":
                sh.made = getattr(sh, "made", None) or {"streaks": [], "bits": [], "rings": [], "bolts": [], "wait": 0}
                if not still:
                    step(sh, n)
            if n:
                moments(sh, n, was, row)
            if not still:
                events(sh, row, old)
            sh.white = max(0, getattr(sh, "white", 0) - 1)
            if row.get("note") == "consumed":
                p = row["p"][0]
                for q in range(46):
                    x, y = p[0] + sh.rng.uniform(-10, 10), p[1] - sh.rng.uniform(0, 42)
                    if q % 3 == 0:
                        sh.dust(36, x, y, sh.rng.uniform(-2, 2), -sh.rng.uniform(1, 4), 1.2, 50, 0.0)
                    else:
                        sh.mote(x, y, sh.rng.uniform(-1.5, 1.5), -sh.rng.uniform(1.5, 6), 60)
            if still:
                sh.clock += 1
            else:
                who.tick(row["p"][0])
                sh.tick()
            if k >= a and (k - a) % TPF == 0:
                lights = shot_lights(row) + (boss_lights(n) if n else [])
                t = now(n) if n else 0
                if n and n["phase"] == "Critical" and c.open(t - c.ticks) > 0:
                    lights += [(n["mouth"][0], n["mouth"][1] - 64 * q, 1.0) for q in range(12)] + [(n["x"] + side * 260, n["y"] - 40, 0.9) for side in (-1, 1)]
                sh.begin(lights)
                if n:
                    draw_boss(sh, n, sh.clock)
                who.draw(sh, row["p"][0])
                for q in row["q"]:
                    f.draw_shot(sh, q, sh.clock, n)
                sh.sludge()
                sh.shake, keep = 0.0, sh.shake
                sh.end()
                sh.shake = keep
                picture, after = sh.frames.pop(), t - c.ticks
                level = clamp(t / c.ticks)
                mx, my = sh.at(*n["mouth"])
                pull = 0.0 if after >= 0 else 0.72 + 0.28 * (after + c.last) / c.last if t >= c.ticks - c.last else 0.0 if t < 70 else 0.06 + 0.62 * level * level
                sy, key = my - 14 - c.wide(t) / 2, "haze%d" % len(todo)
                if n["phase"] == "Critical" and after < c.beam + 10:
                    raw = bench.path("raw%d" % len(todo))
                    picture.save(raw)
                    bench.ask(key, HAZE, "Technique1", picture.width, picture.height, "alpha", ((0, raw),), uColor=(178 / 255, 240 / 255, 40 / 255), uOpacity=1, uIntensity=1, uTime=sh.clock / 60,
                              uViewTopLeft=(0, 0), uViewSize=picture.size, uSun=(mx, sy, 230 + 330 * level, pull), uShock=(mx, sy, (after + 1) * c.wave * 0.55, 0.0 if after < 0 else clamp(1 - after / 44)),
                              uBeam=(mx, my, c.half * c.open(after), 0.85 * min(1.0, c.open(after))))
                    picture = None
                todo.append((key, picture, sh.shake, sh.white, n, row, k))
            old, was = row, n
    bench.run()
    frames = []
    for m, (key, picture, shake, white, n, row, k) in enumerate(todo):
        im = picture if picture is not None else bench.get(key).convert("RGB")
        if shake > 0.5:
            still = im.copy()
            im.paste(still, (0, snap(shake * (1 if m % 2 else -1))))      # what comes in at the edge is what was there
        im = im.convert("RGBA")
        if white > 0:
            im.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, int(255 * round(0.95 * (white / 26) ** 2 / 0.08) * 0.08))))
        note(im, n, n["a"][1], c, words)
        if n and not cross:
            class Holder:
                img = im
            bar(Holder, n["l"], n["m"], n["shield"])
        im = im.convert("RGB")
        frames.append(im if zoom == 1 else im.resize((int(im.width * zoom), int(im.height * zoom)), Image.LANCZOS))
    g.SLACK[file] = slack
    g.save(frames, file, args, focus)


@scene
def scene_charge(args):
    def note(im, n, t, c, words):
        if n["phase"] == "Critical" and t < c.ticks:
            left = (c.ticks - t) / 60
            slow = t >= c.ticks - 18                              # Salamancer.SlowLead (0.79.0)
            words(im, im.width / 2, 12, "time slows" if slow else "%.1f s left to kill her" % left, (255, 255, 255) if slow else (178, 240, 0) if left > 2 else (255, 90, 90), 18)
    view = (52, 62, 48, 35)
    charge_scene(args, [(30, 84, *view), (250, 304, *view), (396, 545, *view)], "boss-salamancer-last-charge", note, (40, 30, 740, 540), 16)


@scene
def scene_beam(args):
    charge_scene(args, [(440, 691, 59, 53, 34, 44)], "boss-salamancer-omega-beam", lambda *a: None, (20, 20, 520, 690), 22, cross=True)


# ================================================================================================
# the scales, the stones, the lessons: nothing recorded, the code's own numbers and the real sheets
# ================================================================================================
TPF = 3
CACHE = {}


def cached(key, make):
    if key not in CACHE:
        CACHE[key] = make()
    return CACHE[key]


def sheet(path):
    return cached(path, lambda: Image.open(path + ".png").convert("RGBA"))


def numbers_of(path):
    """The integer constants of a C# file, sums and products of them too."""
    import re
    out = {}
    for line in re.findall(r"const (?:int|float) ([^;]+);", open(path, encoding="utf-8").read()):
        for name, value in re.findall(r"(\w+) = ([-\d. f*+]+)", line):
            out[name] = eval(value.replace("f", ""))
    return out


def label(img, x, y, text, colour=(235, 238, 244), size=13, centre=False):
    from PIL import ImageFont
    d, f = ImageDraw.Draw(img), cached(("font", size), lambda: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size))
    x -= d.textlength(text, font=f) / 2 if centre else 0
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        d.text((x + dx, y + dy), text, fill=(16, 14, 20), font=f)
    d.text((x, y), text, fill=tuple(colour), font=f)


def faded(im, k):
    out = im.copy()
    out.putalpha(im.getchannel("A").point(lambda v: int(v * clamp(k))))
    return out


def lay_on(img, src, x, y, k=1.0):
    """alpha_composite that may hang over the edge."""
    x, y = int(x), int(y)
    box = (max(0, -x), max(0, -y), min(src.width, img.width - x), min(src.height, img.height - y))
    if box[2] > box[0] and box[3] > box[1]:
        img.alpha_composite((src if k >= 1 else faded(src, k)).crop(box), (x + box[0], y + box[1]))


def glow(img, x, y, size, colour, k):
    """The soft halo, added."""
    size = max(4, int(size) // 2 * 2)
    disc = cached(("halo", size), lambda: sheet("Assets/Effects/SoftHalo").getchannel("A").resize((size, size), Image.BILINEAR) if sheet("Assets/Effects/SoftHalo").getchannel("A").getextrema()[0] < 250
                  else sheet("Assets/Effects/SoftHalo").convert("L").resize((size, size), Image.BILINEAR))
    x0, y0 = int(x - size / 2), int(y - size / 2)
    layer = Image.new("RGB", (size, size))
    layer = Image.merge("RGB", tuple(disc.point(lambda v, c=c: int(v * c / 255 * k)) for c in colour))
    whole = Image.new("RGB", img.size)
    whole.paste(layer, (x0, y0))
    a = img.getchannel("A")
    img.paste(ImageChops.add(img.convert("RGB"), whole), (0, 0))
    img.putalpha(a)


def write(frames, name, args, colours=255):
    path = "%s/%s_%s.gif" % (args.out, DATE, name)
    pal = [q.convert("RGB").quantize(colors=colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for q in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(pal), len(pal) * TPF / 60, os.path.getsize(path) / 1e6))
    if args.contacts:
        im, w, h = Image.open(path), frames[0].width, frames[0].height
        page = Image.new("RGB", (4 * (w // 2 + 4), 4 * (h // 2 + 4)), (90, 90, 90))
        for k in range(16):
            im.seek(round(k * (im.n_frames - 1) / 15))
            page.paste(im.convert("RGB").resize((w // 2, h // 2), Image.BOX), (k % 4 * (w // 2 + 4), k // 4 * (h // 2 + 4)))
        page.save(os.path.join(args.contacts, name + ".png"))


# --- the scales ---
ITEMS = "Content/DisposalFacility/Items/"
SETS = {"Jaeger": ["Content/MechArmy/Armor/Jaeger" + q for q in ("Helmet_Head", "Chestplate_Body", "Greaves_Legs")],
        "Brass": ["Content/Mechanist/Armor/Brass" + q for q in ("Helmet_Head", "Chestplate_Body", "Greaves_Legs")],
        "Law": None}


class Wearer:
    """IrradiatedScalesPlayer and IrradiatedScalesLayer: the same counting, the same placing."""

    def __init__(self, armour="Jaeger"):
        self.k = numbers_of(ITEMS + "IrradiatedScales.cs")
        self.charge, self.power, self.rest, self.flash, self.clock, self.set, self.stride = 0.0, 0, 0, 0, 0, armour, 0.0
        self.at = ((10, 44), (8, 38), (6, 29), (6, 18), (9, 9))

    def tick(self, fighting, vx):
        k = self.k
        self.stride += abs(vx) * 1.3
        self.flash = max(0, self.flash - 1)
        if self.power > 0:
            self.power -= 1
            self.clock += 1
            if self.power == 0:
                self.charge, self.rest = 0.0, k["RestTicks"]
            return
        if self.rest > 0:
            self.rest -= 1
            return
        self.charge = clamp(self.charge + (1 if fighting else -1) / k["LightTicks"])
        if self.charge >= 1:
            self.power, self.clock, self.flash = k["PowerTicks"], 0, 18

    def lit(self, q):
        if self.power <= 0:
            return clamp(self.charge * 5 - q)
        if self.power > 90:
            return 1.0
        gone = 1 - self.power / 90
        return clamp(1 - gone * 0.75 + 0.25 * math.sin(self.clock * 0.55 + q * 1.9))

    def body(self, frame):
        import armor_preview as ap
        parts = cached(("set", self.set), lambda: [ap.load_frames(p + ".png", 1)[0] for p in SETS[self.set]])
        return cached(("man", self.set, frame), lambda: ap.compose(*parts, frame, [0] * 20))

    def draw(self, img, x, floor, vx=0.0, air=False, left=False, dark=0.0):
        frame = 5 if air else 0 if abs(vx) < 0.3 else 6 + int(self.stride / 8) % 14
        step, worn = frame in (7, 8, 9, 14, 15, 16), sheet(ITEMS + "IrradiatedScales_Worn")
        pose = 2 if self.power > 0 or frame == 5 else 1 if frame >= 6 and frame // 2 % 2 == 1 else 0
        cell = Image.new("RGBA", (52, 64))
        cell.alpha_composite(worn.crop((0, pose * 66, 52, pose * 66 + 64)))
        x0, y0, bob = x - 20, floor + 2 - 58 + 2, -2 if step else 0
        for q in range(5):
            a = self.lit(q)
            if a > 0:
                cell.alpha_composite(faded(worn.crop(((q + 1) * 54, pose * 66, (q + 1) * 54 + 52, pose * 66 + 64)), a))
        man = self.body(frame)
        if left:
            cell, man = cell.transpose(Image.FLIP_LEFT_RIGHT), man.transpose(Image.FLIP_LEFT_RIGHT)
        for q in range(5):
            a = self.lit(q)
            if a > 0:
                px = 40 - self.at[q][0] if left else self.at[q][0]
                glow(img, x0 + px, y0 + self.at[q][1] + bob, (46 if self.power > 0 else 34) + 46 * self.flash / 18, (80, 210, 10), a * (0.42 if self.power > 0 else 0.30))
        lay_on(img, cell, x0 - (52 - 12 - 40 if left else 12), y0 - 8 + bob)
        lay_on(img, man, x0, floor + 2 - 58)


@scene
def scene_scales(args):
    import random
    rng, w = random.Random(4), Wearer()
    k = w.k
    # (ticks, how many of the player's own ticks each of the picture's stands for, what they do, the caption)
    parts = ((26, 1, "stand", "worn, cold"), (150, 4, "fight", "in combat: one after another, ten seconds in all (x4)"), (150, 1, "run", "all of them: 15 seconds of +10% damage, critical chance, speed and resistance"),
             (0, 0, "skip", ""), (78, 1, "run", "and they go out; two seconds, and they start again"), (40, 1, "stand", "and they go out; two seconds, and they start again"))
    frames, scroll, motes, tick, W, H, FLOOR = [], 0.0, [], 0, 250, 118, 92
    for ticks, rate, what, note in parts:
        if what == "skip":
            while w.power > 70:
                w.tick(True, 0)
        for n in range(ticks):
            vx = 0.0 if what == "stand" else 3.4 if what == "fight" else 5.2
            for _ in range(rate):
                w.tick(what != "stand", vx / rate)
            scroll += vx
            tick += 1
            if w.power > 0 and rng.random() < 0.35 or w.flash == 17:
                for _ in range(14 if w.flash == 17 else 1):
                    q = rng.randrange(5)
                    motes.append([W / 2 - 20 + w.at[q][0], FLOOR - 54 + w.at[q][1], -rng.uniform(0.6, 2.4) - vx * 0.5, -rng.uniform(0.3, 1.6), rng.randrange(16, 34)])
            for m in motes:
                m[0], m[1], m[4] = m[0] + m[2], m[1] + m[3], m[4] - 1
            motes = [m for m in motes if m[4] > 0]
            if tick % TPF:
                continue
            img = Image.new("RGBA", (W, H), (14, 20, 22, 255))
            d = ImageDraw.Draw(img)
            for j in range(0, FLOOR, 16):                         # the hall's wall going by
                for i in range(-1, W // 48 + 2):
                    x = i * 48 - int(scroll * 0.6) % 48 + (24 if j // 16 % 2 else 0)
                    d.rectangle((x, j, x + 45, j + 13), fill=(20, 28, 30))
            d.rectangle((0, FLOOR, W, H), fill=(46, 58, 60))
            d.rectangle((0, FLOOR, W, FLOOR + 1), fill=(98, 118, 112))
            for i in range(-1, W // 32 + 2):
                x = i * 32 - int(scroll) % 32
                d.rectangle((x, FLOOR + 2, x + 1, H), fill=(30, 38, 40))
            jump = what == "fight" and tick % 96 < 34
            y = FLOOR - (int(26 * math.sin(tick % 96 / 34 * math.pi)) if jump else 0)
            w.draw(img, W // 2, y, vx, air=jump)
            for m in motes:
                src = cached(("mote", int(m[4]) % 3), lambda m=m: sheet("Content/DisposalFacility/Sludge/SludgeMote").crop((0, int(m[4]) % 3 * 12, 10, int(m[4]) % 3 * 12 + 10)))
                lay_on(img, src, m[0] - 5, m[1] - 5, min(1.0, m[4] / 10))
            if what == "fight" and tick % 12 < 3 and not jump:
                glow(img, W // 2 + 34, y - 24, 40, (255, 190, 90), 0.8)
            big = img.resize((W * 3, H * 3), Image.NEAREST)
            label(big, big.width / 2, 8, note, (178, 240, 0) if w.power > 0 else (235, 238, 244), 15, True)
            if w.power > 0:
                icon = sheet(ITEMS + "IrradiatedScalesBuff")
                field = sheet("Core/UI/BuffBackdrop")
                for src in (field.crop((0, 0, 32, 32)), icon, field.crop((0, 68, 32, 100))):
                    big.alpha_composite(src.resize((48, 48), Image.NEAREST), (14, 34))
                label(big, 38, 86, "%d s" % math.ceil(w.power / 60), size=13, centre=True)
            frames.append(big)
    write(frames, "artifact-irradiated-scales", args)
    # the still: the item, the buff, and the scales as they light, both ways and on two suits
    page = Image.new("RGBA", (980, 470), (24, 28, 34, 255))
    d = ImageDraw.Draw(page)
    d.rectangle((0, 235, 980, 470), fill=(150, 190, 214))
    for row in (0, 1):
        page.alpha_composite(sheet(ITEMS + "IrradiatedScales").resize((114, 108), Image.NEAREST), (18, 40 + row * 235))
        icon, field = sheet(ITEMS + "IrradiatedScalesBuff"), sheet("Core/UI/BuffBackdrop")
        for src in (field.crop((0, 0, 32, 32)), icon, field.crop((0, 68, 32, 100))):
            page.alpha_composite(src.resize((64, 64), Image.NEAREST), (42, 160 + row * 235))
        strip = Image.new("RGBA", (280, 76), (24, 28, 34, 255) if row == 0 else (150, 190, 214, 255))
        for n, charge in enumerate((0.0, 0.3, 0.7, 1.0)):
            man = Wearer("Jaeger" if row == 0 else "Brass")
            man.charge, man.power = min(charge, 0.999), 400 if charge == 1 else 0
            man.stride = 16.0
            man.draw(strip, 36 + n * 70, 66, vx=0.0 if n % 2 == 0 else 1.0, left=row == 1)
        page.alpha_composite(strip.resize((840, 228), Image.NEAREST), (138, 4 + row * 235))
    for x, t in ((255, "cold"), (465, "three seconds in"), (675, "seven seconds in"), (885, "burning")):
        label(page, x - 6, 214, t, size=12, centre=True)
    path = "%s/%s_artifact-irradiated-scales.png" % (args.out, DATE)
    page.convert("RGB").save(path)
    print("wrote", path)


# --- the stones ---
SEC = "Content/Secrets/"
NAMES = ("fleur", "sun", "mountain", "cross", "wave")


def script():
    """The words' numbers, the verses by stone, their order: read from the code."""
    import re
    src, wake = (open(SEC + f, encoding="utf-8").read() for f in ("GhedalariScript.cs", "FundamentalStoneAwakening.cs"))
    order = re.search(r"enum Word : byte \{([^}]*)\}", src).group(1).replace(" ", "").split(",")
    block = re.search(r"Verses = \{(.*?)\n\t\t\};", src, re.S).group(1)
    verses = [[-1 if gap else order.index(word) for word, gap in re.findall(r"W\(Word\.(\w+)\)|(Gap)", b)] for b in re.findall(r"new\[\] \{(.*?)\}", block, re.S)]
    glosses = re.findall(r'// the \w+\'s: "(.*?)"', block)
    where = {"Fleur": 0, "Westworld": 1, "Ruins": 2, "Cross": 3, "Grotto": 4}
    return order, verses, glosses, [where[q] for q in re.findall(r"FundamentalStones\.(\w+)", re.search(r"Order = \{([^}]*)\}", wake).group(1))]


def glyph(i, row):
    return cached(("glyph", i, row), lambda: sheet(SEC + "GhedalariGlyphs").crop((i * 20, row * 24, i * 20 + 18, row * 24 + 22)))


def panel_of(verse, known, shown=99):
    """FundamentalStoneReading: the dark panel, the runes, the pictures under those the reader knows."""
    places, x = [], 0
    for t in verse:
        if t < 0:
            x += 10
        else:
            places.append((t, x))
            x += 22
    some = any(known(t) for t, _ in places)
    out = Image.new("RGBA", (x - 4 + 24, 22 * (2 if some else 1) + (6 if some else 0) + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, out.width - 1, out.height - 1), 8, fill=(14, 20, 46, 236), outline=(66, 86, 136, 255), width=2)
    for n, (t, px) in enumerate(places):
        if n < shown:
            out.alpha_composite(glyph(t, 0), (12 + px, 12))
            if known(t):
                out.alpha_composite(glyph(t, 1), (12 + px, 40))
    return out


def stone(style, gold):
    """The slate and its cuts, `gold` 0 to 1."""
    def make():
        out = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
        for name, a in (("", 1.0), ("_Glow", 1 - gold), ("_Awake", gold)):
            tex = sheet(SEC + "FundamentalStoneTile" + name)
            for q in range(24):
                x, y = q % 4, q // 4
                if a > 0:
                    lay_on(out, tex.crop((style * 72 + x * 18, y * 18, style * 72 + x * 18 + 16, y * 18 + 16)), x * 16, y * 16, a)
        return out
    return cached(("stone", style, round(gold, 2)), make)


@scene
def scene_stones(args):
    order, verses, glosses, right = script()
    frames, W, H, FLOOR, tick = [], 900, 262, 226, 0
    gold, dust, reading = [0.0] * 5, [], None
    spots = [90 + k * 180 for k in range(5)]
    wrong = [0, 2, 1, 4, 3]
    acts = [(24 + k * 28, wrong[k]) for k in range(5)]
    verdict = acts[-1][0] + 72                                  # (VerdictTicks is 100: cut a little here)
    acts += [(verdict + 60 + k * 28, right[k]) for k in range(5)]
    done = acts[-1][0] + 72
    import random
    rng, awake, message = random.Random(6), set(), ("", 0)
    for tick in range(done + 90):
        for when, who in acts:
            if when == tick:
                awake.add(who)
                reading = (who, tick)
                dust += [[spots[who] + rng.uniform(-28, 28), FLOOR - rng.uniform(10, 90), rng.uniform(-1.2, 1.2), -rng.uniform(0.5, 2.0), 34, (250, 214, 100)] for _ in range(24)]
        if tick == verdict:
            for who in awake:
                dust += [[spots[who] + rng.uniform(-28, 28), FLOOR - rng.uniform(10, 90), rng.uniform(-1.2, 1.2), rng.uniform(0.2, 1.0), 30, (110, 116, 130)] for _ in range(14)]
            awake, reading, message = set(), None, ("The Fundamental Stones fall back asleep...", 130)
        if tick == done:
            reading, message = None, ("All five Fundamental Stones are awake.", 200)
        for k in range(5):
            gold[k] = min(1.0, gold[k] + 0.2) if k in awake else max(0.0, gold[k] - 1 / 45)
        for m in dust:
            m[0], m[1], m[4] = m[0] + m[2], m[1] + m[3], m[4] - 1
        dust = [m for m in dust if m[4] > 0]
        message = (message[0], message[1] - 1)
        if tick % TPF:
            continue
        img = Image.new("RGBA", (W, H), (17, 20, 30, 255))
        d = ImageDraw.Draw(img)
        d.rectangle((0, FLOOR, W, H), fill=(38, 44, 60))
        d.rectangle((0, FLOOR, W, FLOOR + 1), fill=(70, 80, 104))
        for k in range(5):
            glow(img, spots[k], FLOOR - 54, 190, (int(36 + 130 * gold[k]), int(70 + 62 * gold[k]), int(150 - 100 * gold[k])), 0.5)
            lay_on(img, stone(k, round(gold[k] * 5) / 5), spots[k] - 32, FLOOR - 96)
            lay_on(img, sheet(SEC + "FundamentalRunes").crop((k * 16, 0, k * 16 + 14, 18)), spots[k] - 7, FLOOR + 9)
        for m in dust:
            d.rectangle((int(m[0]) // 2 * 2, int(m[1]) // 2 * 2, int(m[0]) // 2 * 2 + 3, int(m[1]) // 2 * 2 + 3), fill=tuple(int(v * min(1, m[4] / 14)) for v in m[5]))
        if reading:
            card = panel_of(verses[reading[0]], lambda t: False, (tick - reading[1]) // 2 + 1)
            x = max(6, min(W - 6 - card.width, spots[reading[0]] - card.width // 2))
            lay_on(img, card, x, FLOOR - 96 - 10 - card.height)
        note = "touched in any order..." if tick < verdict else "" if tick < verdict + 60 else "...and in the order of the poem" if tick < done else ""
        label(img, W / 2, 10, note, size=15, centre=True)
        if message[1] > 0:
            label(img, 14, 10, message[0], (223, 185, 78), 15)
        frames.append(img)
    write(frames, "secrets-stone-poem", args)
    # the still: what each stone says, what it means, and the poem in his mouth
    teller = [verses[k] for k in right]
    page = Image.new("RGBA", (1010, 800), (22, 24, 32, 255))
    label(page, 16, 10, "THE STONES, in the order of the poem: the verse as it reads; the pictures show once the reader knows the words", size=14)
    cards = [panel_of(verses[k], lambda t: t != 0) for k in right]
    for n, k in enumerate(right):
        y = 38 + n * 84
        page.alpha_composite(sheet(SEC + "FundamentalRunes").crop((k * 16, 0, k * 16 + 14, 18)).resize((28, 36), Image.NEAREST), (18, y + 18))
        label(page, 58, y + 26, "the " + NAMES[k], size=13)
        page.alpha_composite(cards[n], (150, y))
        label(page, 470, y + 26, glosses[k], (214, 206, 180), 14)
    label(page, 16, 470, "THE LAST GHEDALARI, asked to talk: one of his lines is the whole poem", size=14)
    d = ImageDraw.Draw(page)
    d.rounded_rectangle((60, 498, 560, 498 + 30 * 5 + 76), 10, fill=(43, 56, 118, 255), outline=(92, 112, 190, 255), width=2)
    for n, verse in enumerate(teller):
        x, y = 80, 516 + n * 30
        for t in verse:
            if t < 0:
                x += 6
            else:
                page.alpha_composite(glyph(t, 0), (x, y + 1))
                x += 20
    label(page, 80, 516 + 156, "Shop", (190, 170, 100), 14)
    label(page, 150, 516 + 156, "Close", (190, 170, 100), 14)
    man = sheet("Content/Town/Friendobo").crop((0, 0, 40, 56))
    page.alpha_composite(man.resize((160, 224), Image.NEAREST), (640, 510))
    path = "%s/%s_secrets-stone-poem.png" % (args.out, DATE)
    page.convert("RGB").save(path)
    print("wrote", path)


# --- the lessons ---
@scene
def scene_lessons(args):
    order, _, _, _ = script()
    k = numbers_of("Content/Town/GhedalariLesson.cs")
    extra = Image.open(os.path.join(args.vanilla, "Extra_48.png")).convert("RGBA")
    others = [Image.open(os.path.join(args.vanilla, "NPC_%d.png" % n)).convert("RGBA").crop((0, 0, 40, 56)) for n in (22, 17, 228)]
    he, balloon = sheet("Content/Town/Friendobo").crop((0, 0, 40, 56)), sheet("Content/Town/GhedalariLesson")
    W, H, FLOOR, LIFE = 250, 128, 108, 130

    def tinted(im, c):
        r, g, b, a = im.split()
        return Image.merge("RGBA", (r.point(lambda v: v * c[0] // 255), g.point(lambda v: v * c[1] // 255), b.point(lambda v: v * c[2] // 255), a))

    def lesson(img, top, direction, word, age, life):
        """GhedalariLesson.PreDraw over EmoteBubble.GetPosition."""
        px, py, right = math.floor(top[0] - direction * 18 * 0.75), top[1] + 2, direction != -1
        if age < 6 or life - age < 6:
            small = extra.crop((0, 0, 34, 28))
            lay_on(img, small.transpose(Image.FLIP_LEFT_RIGHT) if right else small, px - 17, py - 28)
            return
        x0, y0 = px - (balloon.width - 20 if right else 20), py - balloon.height
        lay_on(img, balloon.transpose(Image.FLIP_LEFT_RIGHT) if right else balloon, x0, y0)
        lay_on(img, tinted(glyph(word, 0), (74, 92, 150)), x0 + k["RuneX"], y0 + k["GlyphY"])
        if age >= k["PictureAt"]:
            x, y, edge = x0 + k["PictureX"], y0 + k["GlyphY"] - (2 if age < k["PictureAt"] + 5 else 0), tinted(glyph(word, 1), (31, 38, 68))
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                lay_on(img, edge, x + dx, y + dy)
            lay_on(img, glyph(word, 1), x, y)

    def reply(img, top, direction, emote, age, life):
        px, py, right = math.floor(top[0] - direction * 18 * 0.75), top[1] + 2, direction != -1
        small = age < 6 or life - age < 6
        b = extra.crop((0, 0, 34, 28) if small else (34, 0, 68, 28))
        lay_on(img, b.transpose(Image.FLIP_LEFT_RIGHT) if right else b, px - 17, py - 28)
        if not small:
            c, r = emote * 2 % 8 + age // 8 % 2, 1 + emote // 4
            lay_on(img, extra.crop((c * 34, r * 28, c * 34 + 34, r * 28 + 28)), px - 17 + (4 if right else 0), py - 28)
    frames = []
    for n, (word, answer) in enumerate((("Tear", 87), ("Song", 0), ("Night", 87))):
        for t in range(0, LIFE + 10, TPF):
            img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            d = ImageDraw.Draw(img)
            for y in range(0, FLOOR, 16):
                for x in range(0 if y // 16 % 2 == 0 else -8, W, 16):
                    d.rectangle((x, y, x + 15, y + 15), fill=(92, 62, 40), outline=(70, 46, 30))
            d.rectangle((0, FLOOR, W, H), fill=(124, 86, 54))
            d.rectangle((0, FLOOR, W, FLOOR + 1), fill=(160, 116, 74))
            for spr, cx, face in ((others[n], 88, 1), (he, 126, -1)):
                bb = spr.getbbox()
                lay_on(img, spr.transpose(Image.FLIP_LEFT_RIGHT) if face == 1 else spr, cx - 20, FLOOR - bb[3])
            if t < LIFE:
                lesson(img, (126, FLOOR - 40), -1, order.index(word), t, LIFE)
            if 70 <= t < LIFE:
                reply(img, (88, FLOOR - 40), 1, answer, t - 70, LIFE - 70)
            frames.append(img.resize((W * 3, H * 3), Image.NEAREST))
    write(frames, "town-ghedalari-lessons", args)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bench")
    p.add_argument("--trace")
    p.add_argument("--vanilla")
    p.add_argument("--only", default="")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    a = p.parse_args()
    for name, fn in SCENES.items():
        if not a.only or name in a.only.split(","):
            fn(a)


if __name__ == "__main__":
    main()
