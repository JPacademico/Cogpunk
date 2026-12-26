"""D5 proofs for Cogpunk 0.72.0: the Mechromancer drawn and reworked again, the Cog-Hog, the grab attacks. Run from the repo root:

    python -P tools/sim/update_0_72_0_sim.py --trace DIR --vanilla DIR [--before DIR] [--only mechromancer,hog,...] [--contacts DIR]

--trace: the server test's recordings (tools/server-test --record, one run each of --only mech, hog, grabs): trace_mech.jsonl, trace_hog.jsonl,
trace_hogwall.jsonl, trace_grab_tr0m.jsonl, trace_grab_horacio.jsonl: the mod's own code on a server, tick by tick. --vanilla: vanilla textures
as PNG (Tiles_1/2/109, Background_9/29/30/31, NPC_489, Dust...). --before: a folder with the Mechromancer to compare with (0.72.0's sheets and RigData).

    bloodmoon-mechromancer.gif         a volley, the thrown halo, the dead climbing out (0.72.1's: four bronze Blood Zombies)
    bloodmoon-mechromancer-frames.png  before and now, and every frame, the halo, the eyes, the cog, the grave
    hallow-cog-hog.gif                 a ram jumped over, one that lands, one that ends in a wall
    hallow-cog-hog-frames.png          every frame
    boss-grab-attacks.gif              Trash-Tr0m's crush and Horacio's slam: when a boss can be hurt and when it can't
Bezorro's dashes and the Rhino Helmet are update_0_70_0_sim.py's scenes, run again.

Left out: lighting (a flat night light), most dust, sound, the planes' parallax. The held player is put where its own client would pin it, and the
player's jumps are scripted.
"""
import argparse
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_66_0_sim as night  # noqa: E402
import update_0_69_0_sim as rf  # noqa: E402
import update_0_70_0_sim as bz  # noqa: E402
import update_0_71_0_sim as last  # noqa: E402
from update_0_65_0_sim import World, blit, load, snap, vanilla  # noqa: E402
from update_0_66_0_sim import cached, shade  # noqa: E402
from update_2026_10_27_sim import TPF, consts  # noqa: E402

base = bz.base
base.DATE = "2026-12-24"
BM = "Content/BloodMoon/"
MECH, HALO, COG, GRAVE = BM + "NPCs/Mechromancer", BM + "Projectiles/MechromancerHalo", BM + "Projectiles/SoulFireCog", BM + "Projectiles/MechromancerGrave"
M = consts(MECH + "RigData.cs", MECH + ".cs", HALO + ".cs", MECH + "Thrall.cs")
MT = base.tables(MECH + "RigData.cs")
SF = consts(COG + ".cs")
HOG = "Content/CogCultists/NPCs/CogHog"
G = consts(HOG + "RigData.cs", HOG + ".cs")
FLOAT, CAST, SUMMON, LEAVE, HURL = range(5)
SOUL = 302                                                    # Mechromancer.SoulDust (vanilla's Terragrim spark)
GOLD, PALE, RED = (236, 214, 112), (238, 241, 243), (255, 96, 84)
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


def headline(sc, title, *lines):
    sc.label(12, 10, title, GOLD, "huge")
    for j, line in enumerate(lines):
        sc.label(12, 40 + j * 20, line)


# ================================================================================================
# the Mechromancer
# ================================================================================================
class BloodNight(rf.Fever):
    """A Blood Moon: the sky and the woods red, the moon too."""

    def __init__(self, w, h, zoom, floor):
        super().__init__(w, h, zoom, floor, 0.0)
        d = ImageDraw.Draw(self.sky)
        for k in range(9):
            t = k / 8
            d.rectangle([0, h * k // 9, w, h * (k + 1) // 9], fill=tuple(int(a + (b - a) * t) for a, b in zip((22, 8, 20), (98, 26, 38))) + (255,))
        rng = random.Random(5)
        for _ in range(w * h // 3400):
            blit(self.sky, shade(vanilla("Star_%d" % rng.choice((1, 2, 3, 3, 4, 4))), (190, 130, 140)), rng.randrange(w), rng.randrange(int(h * 0.7)))
        blit(self.sky, shade(vanilla("Moon_0").crop((0, 0, 50, 50)), (255, 104, 84)), w - 96, 16)

    def recolour(self):
        self.ground, self.light = (150, 104, 118), (222, 188, 206)

    def start(self, world):
        self.img = self.sky.copy()
        back = cached("red forest", lambda: shade(vanilla("Background_9"), (84, 30, 48)))
        shift, y = int(self.cam[0] * 0.2) % back.width, int(self.floor - 210 - self.cam[1] * 0.3)
        for k in range(-1, 2):
            blit(self.img, back, k * back.width - shift, y)
        self.origin = (-snap(self.cam[0]), self.floor - snap(self.cam[1]))
        blit(self.img, cached(("red ground", id(world)), lambda: shade(world.image, self.ground)), self.origin[0], self.origin[1] - World.TOP * 16)

    def draw_effects(self):
        """The soul fire's dust glows."""
        sheet = vanilla("Dust")
        for x, y, _, _, kind, variant, life, _, scale in self.dust:
            fx, fy = kind % 100 * 10, kind // 100 * 30 + variant * 10
            size = max(2, int(round(8 * scale * min(1.0, 0.4 + life / 22))))
            src = sheet.crop((fx, fy, fx + 8, fy + 8))
            sx, sy = self.at(x, y)
            blit(self.img, src if size == 8 else src.resize((size, size), Image.NEAREST), sx - size / 2, sy - size / 2, add=0.95 if kind in (6, SOUL) else 0.0)
        for x, y, _, s, fill, font in self.popups:
            self.say(x, y, s, fill, font)


def sheets(img, path, planes, frame, columns, k, x, y, flip, light, glow=1.0, sink=0):
    for plane in planes:
        rf.grid(img, path + plane, frame, columns, int(k["CellWidth"]), int(k["CellHeight"]), int(k["OriginX"]), int(k["OriginY"]), x, y, flip,
                light=None if plane == "_Glow" else light, sink=sink, alpha=glow if plane == "_Glow" else 1.0, whole=True)


def halo_at(img, x, y, frame, hot, light, flip, trail=0.0):
    n, c = int(M["HaloFrames"]), int(M["HaloCell"])
    f = int(frame) % n + (n if hot else 0)
    if not trail:
        rf.grid(img, HALO, f, 6, c, c, c // 2, c // 2, x, y, flip, light=light, whole=True)
    rf.grid(img, HALO + "_Glow", f, 6, c, c, c // 2, c // 2, x, y, flip, whole=True, add=trail)


class Mech:
    """What the Mechromancer's clients count for themselves (Mechromancer.Effects), and its drawing (PreDraw, DrawHalo, DrawEyes)."""

    def __init__(self):
        self.spin, self.eye, self.speed, self.worn = 0.0, 0.0, math.tau / M["EyeLapTicks"], True

    def tick(self, sc, n):
        s, t = int(n["a"][0]), n["a"][1]
        self.spin += min(1.0, 0.2 + 0.8 * t / M["HurlLock"]) if s == HURL else 0.5 if s in (CAST, SUMMON) else 0.2
        self.speed += (math.tau / (M["SummonEyeLapTicks"] if s == SUMMON else M["EyeLapTicks"]) - self.speed) * 0.08
        self.eye += self.speed
        side = 1 if n["d"] == 1 else -1
        at = lambda name, f: (n["x"] - MT[name + "X"][f] * side, n["y"] + MT[name + "Y"][f])                                  # noqa: E731
        if s == HURL and t < M["HurlTelegraph"]:
            for _ in range(1 if t >= M["HurlLock"] or sc.rng.random() < 0.5 else 0):
                rim(sc, *at("Halo", n["fr"]), 0, 0, 4.0 if t >= M["HurlLock"] else 2.0)
        if s == CAST and t < M["CastTelegraph"] and sc.rng.random() < 0.5:
            x, y = at("Fire", int(M["Cast"]) + 2)
            sc.spray(x - 6, y - 6, 12, 12, SOUL, sc.rng.uniform(-1.5, 1.5), sc.rng.uniform(-2.4, 0.4), life=22, scale=1.1)
        if s == SUMMON and t < M["SummonTelegraph"] and sc.rng.random() < 0.5:
            for name in ("Fire", "Low"):
                x, y = at(name, n["fr"])
                sc.spray(x - 6, y - 6, 12, 12, SOUL, sc.rng.uniform(-0.6, 0.6), sc.rng.uniform(-2.6, -1.2), life=22)

    def draw(self, sc, n, target):
        s, t, f, right = int(n["a"][0]), n["a"][1], n["fr"], n["d"] == 1
        side = 1 if right else -1
        bob = round(math.sin((n["clock"] + n["i"] * 31) % 112 * math.tau / 112) * 2) * 2 + 2
        x, y = (int(round(v)) for v in sc.at(n["x"], n["y"] - bob))
        if n["halo"]:
            hot = s == HURL and t >= 9 or s == CAST and 16 <= t < M["CastTelegraph"] + 11 or s == SUMMON and 18 <= t < M["SummonTelegraph"] + 14
            halo_at(sc.img, x - MT["HaloX"][f] * side, y + MT["HaloY"][f], self.spin, hot, sc.light, right)
        self.eyes(sc, n, target, x, y, side, False)
        sheets(sc.img, MECH, ("_Far", "", "_Near", "_Glow"), f, int(M["Columns"]), M, x, y, right, sc.light)
        self.eyes(sc, n, target, x, y, side, True)

    def eyes(self, sc, n, target, x, y, side, front):
        flare = 1.0 if int(n["a"][0]) in (HURL, SUMMON, CAST) else 0.55
        for k in range(int(M["EyeCount"])):
            a = self.eye + k * math.tau / M["EyeCount"]
            depth = math.sin(a)
            if (depth > 0) != front:
                continue
            ex = x - M["HeadX"] * 0.5 * side + math.cos(a) * M["EyeOrbitX"]
            ey = y + M["HeadY"] + M["EyeDrop"] + depth * M["EyeOrbitY"] + (n["clock"] // 14 + k) % 2 * 2
            tx, ty = sc.at(*target)
            look = 1 + int(round(math.atan2(ty - ey, tx - ex) / (math.pi / 4))) % 8
            light = sc.light if front else tuple(int(v * 0.8) for v in sc.light)
            c = int(M["EyeCell"])
            rf.strip(sc.img, MECH + "_Eye", look, c, c, 2, ex, ey, light=light)
            rf.strip(sc.img, MECH + "_EyeGlow", look, c, c, 2, ex, ey, alpha=flare)


def rim(sc, x, y, vx, vy, speed):
    """MechromancerHalo.RimSpark."""
    a = sc.rng.random() * math.tau
    ox, oy = math.cos(a), math.sin(a)
    sc.spray(x + ox * M["HaloRadius"] - 4, y + oy * M["HaloRadius"] - 4, 8, 8, SOUL, -oy * speed + vx, ox * speed + vy, life=20, scale=1.1)


def zombie(sc, n, tape):
    """Vanilla's Blood Zombie (NPC 489: nine frames, the first two in the air) and the crown of its rank."""
    sheet = vanilla("NPC_489")
    h, rise = sheet.height // 9, n.get("rise", 0)
    frame = 0 if rise or n["vy"] else 2 + int(tape.walks.get((n["i"], n["k"]), 0.0) / 9) % 7
    src = cached(("zombie", frame, n["d"]), lambda: (lambda c: ImageOps.mirror(c) if n["d"] == 1 else c)(shade(sheet.crop((0, frame * h, sheet.width, (frame + 1) * h)), sc.light)))
    x, y = sc.at(n["x"], n["y"])
    top, floor = snap(y) + 4 - h, sc.at(0, 0)[1] + 2
    show = min(h, int(floor - top)) if rise else h
    if show > 0:
        blit(sc.img, src.crop((0, 0, src.width, show)), snap(x) - sheet.width // 2, top)
    if show > 14 and n.get("r"):
        rf.crown_over(sc, n)


def grave_frame(left):
    """MechromancerGrave.AI."""
    life = int(M["SummonTelegraph"] + M["RiseTicks"])
    age, frames, open_, closing = life - left, 10, 4, 12
    if age < M["SummonTelegraph"]:
        return min(frames - 1, age // int(M["SummonTelegraph"] / frames))
    if left <= closing:
        return max(0, min(open_ - 1, left * open_ // closing))
    return open_ + age // 6 % 2


@scene
def scene_mechromancer(args):
    tape = rf.Tape("mech", args)
    sc, world, boss = BloodNight(480, 300, 2, 266), rf.field(), Mech()
    title, trail, past = None, {}, {}
    texts = {"Float": ("Mechromancer", "Only the light of its eyes and its grin shows in the hood"), "Cast": ("Soul fire cogs", "3 a volley, 70 each"),
             "Hurl": ("The halo", "Thrown as a saw: 90, once out and once back"), "Summon": ("The dead", "4 graves burn open, a bronze Blood Zombie climbs out of each")}
    texts = {k: v for k, v in texts.items()}
    for k, row in enumerate(tape.rows):
        tape.clocks(row)
        n = next((q for q in row["n"] if q["k"] == "Mechromancer"), None)
        if not n:
            continue
        title = texts.get(row.get("note"), title)
        boss.tick(sc, n)
        now = {}
        for q in row["q"]:
            key = (q["i"], q["k"])
            now[key] = q
            trail.setdefault(key, []).insert(0, (q["x"], q["y"]))
            del trail[key][8:]
            if q["k"] == "SoulFireCog" and sc.rng.random() < 0.5:
                sc.spray(q["x"] - 9, q["y"] - 9, 18, 18, SOUL, -q["vx"] * 0.2, -q["vy"] * 0.2, life=18, scale=1.1)
            if q["k"] == "MechromancerHalo" and sc.rng.random() < 0.6:
                rim(sc, q["x"], q["y"], q["vx"] * 0.2, q["vy"] * 0.2, 3.2)
            if q["k"] == "MechromancerGrave" and sc.rng.random() < 0.5:
                sc.spray(q["x"] - 22, q["y"], 44, 6, SOUL, sc.rng.uniform(-0.4, 0.4), sc.rng.uniform(-2.4, -0.8), life=20)
        for key, q in past.items():
            if key not in now:
                trail.pop(key, None)
                if key[1] == "SoulFireCog":
                    sc.burst(q["x"], q["y"], 10, 3, (SOUL, SOUL, 9), 22)
        past = now
        sc.effects(world)
        share = 0.12 if title == texts["Summon"] else 0.45        # the graves open round the player
        goal = (row["p"][0] * (1 - share) + n["x"] * share - sc.w / 2, max(-18, min(0, n["y"] - 160 + 260)))
        sc.cam = list(goal) if k == 0 else [a + (b - a) * 0.06 for a, b in zip(sc.cam, goal)]
        if k % TPF:
            continue
        sc.start(world)
        for z in row["n"]:
            if z["k"] == "NPC_489":
                z["tick"] = k
                zombie(sc, z, tape)
        boss.draw(sc, n, (row["p"][0], row["p"][1] - 24))
        rf.draw_player(sc, row, tape)
        for q in row["q"]:
            x, y = sc.at(q["x"], q["y"])
            old = trail[(q["i"], q["k"])]
            if q["k"] == "MechromancerGrave":
                f = grave_frame(q["left"])
                rf.strip(sc.img, GRAVE, f, 56, 34, 2, x, y, light=sc.light)
                rf.strip(sc.img, GRAVE + "_Glow", f, 56, 34, 2, x, y)
            elif q["k"] == "SoulFireCog":
                f, c = q["left"] // int(SF["FrameTicks"]) % 6, int(SF["Cell"])
                for j in (4, 2):
                    if j < len(old):
                        ox, oy = sc.at(*old[j])
                        src = rf.sheet(COG + "_Glow").crop((0, f * (c + 2), c, f * (c + 2) + c))
                        blit(sc.img, src, int(ox - c / 2), int(oy - c / 2), add=0.44 - j * 0.07)
                rf.strip(sc.img, COG, f, c, c, 2, x, y, light=tuple(int(v + (255 - v) * 0.55) for v in sc.light))
                rf.strip(sc.img, COG + "_Glow", f, c, c, 2, x, y)
            elif q["k"] == "MechromancerHalo":
                flip, f = q["vx"] > 0, int(q["a"][1])
                for j in (6, 4, 2):
                    if j < len(old):
                        halo_at(sc.img, *(int(v) for v in sc.at(*old[j])), f - j, True, None, flip, trail=0.5 - j * 0.06)
                halo_at(sc.img, int(x), int(y), f, True, tuple(int(v + (255 - v) * 0.4) for v in sc.light), flip)
        sc.draw_effects()
        if title:
            headline(sc, *title)
        sc.push()
    sc.save("bloodmoon-mechromancer")


def cells(path, planes, frames, columns, k, light=None, box=None, glow=True):
    """Frames cut to what they fill, their feet on one line."""
    out = []
    for f in frames:
        img = Image.new("RGBA", (260, 260))
        if box:
            box(img, f)
        sheets(img, path, planes, f, columns, k, 130, 220, False, light)
        b = img.getbbox()
        out.append(img.crop((b[0] - 2, b[1] - 2, b[2] + 2, 226)))
    return out


@scene
def scene_mechromancer_frames(args):
    planes = ("_Far", "", "_Near", "_Glow")
    old = os.path.join(args.before, "Mechromancer")
    text = open(old + "RigData.cs", encoding="utf-8").read()
    o = {m.group(1): int(m.group(2)) for m in re.finditer(r"(\w+) = (-?\d+)[,;]", text)}
    n = lambda name: int(M[name])                              # noqa: E731

    def with_halo(img, f):
        hurled = f >= n("Hurl") + 4
        if not hurled:
            hot = f > n("Hurl") or n("Cast") + 2 <= f <= n("Cast") + 4 or n("Summon") + 2 <= f <= n("Summon") + 5
            halo_at(img, 130 + MT["HaloX"][f], 218 + MT["HaloY"][f], f, hot, None, False)

    def seq(name):
        return cells(MECH, planes, range(n(name), n(name) + n(name + "Frames")), n("Columns"), M, box=with_halo)
    big = lambda im, z=2: im.resize((im.width * z, im.height * z), Image.NEAREST)              # noqa: E731
    before = [big(c) for c in cells(old, planes, (o["Float"], o["Cast"] + 3, o["Hurl"] + 2, o["Summon"] + 4), o.get("Columns", 1), o)]
    now = [big(c) for c in cells(MECH, planes, (n("Float"), n("Cast") + 3, n("Hurl") + 2, n("Summon") + 4), n("Columns"), M, box=with_halo)]

    def row(path, w, h, count, columns=1, first=0, z=2):
        out = []
        for f in range(first, first + count):
            img = Image.new("RGBA", (w, h))
            for p in (path, path + ("Glow" if path.endswith("Eye") else "_Glow")):
                sh = rf.sheet(p)
                img.alpha_composite(sh.crop((f % columns * (w + 2), f // columns * (h + 2), f % columns * (w + 2) + w, f // columns * (h + 2) + h)))
            out.append(big(img, z))
        return out
    bz.poster("bloodmoon-mechromancer-frames", [("Mechromancer", []), ("Before (0.72.0), twice its size in game (without its halo): floating, casting, throwing, summoning", before),
              ("Now: floating, casting, taking its halo back to throw it, summoning", now), ("Floating (8)", seq("Float")), ("A volley of soul fire cogs (7)", seq("Cast")),
              ("Raising the dead (8)", seq("Summon")), ("Throwing its halo (7)", seq("Hurl")),
              ("The halo: a quarter turn (12), and the same as it casts and flies", row(HALO, 124, 124, 12, 6, z=1) + row(HALO, 124, 124, 12, 6, 12, z=1)),
              ("The soul fire cog (6)", row(COG, 44, 44, 6)), ("The floating eyes (9)", row(MECH + "_Eye", n("EyeCell"), n("EyeCell"), 9)),
              ("A grave: it burns open, a hand comes through; it stays open while the dead climb out (10)", row(GRAVE, 56, 34, 10))], 1600, args)


# ================================================================================================
# the Cog-Hog
# ================================================================================================
TROT, PAW, RAM, SKID, DAZED = range(5)


class HallowDay(base.Scene):
    def __init__(self, w, h, zoom, floor):
        super().__init__(w, h, zoom, floor)
        self.light = (255, 255, 255)
        d = ImageDraw.Draw(self.sky)
        for k in range(8):
            t = k / 7
            d.rectangle([0, h * k // 8, w, h * (k + 1) // 8], fill=tuple(int(a + (b - a) * t) for a, b in zip((120, 142, 232), (232, 206, 244))) + (255,))

    def start(self, world):
        self.img = self.sky.copy()
        for name, share, lift in (("Background_29", 0.10, 300), ("Background_30", 0.18, 250), ("Background_31", 0.28, 200)):
            back = vanilla(name)
            shift, y = int(self.cam[0] * share) % back.width, int(self.floor - lift)
            for k in range(-1, 2):
                blit(self.img, back, k * back.width - shift, y)
        jolt = snap(self.shake * (1 if len(self.frames) % 2 else -1))
        self.origin = (-snap(self.cam[0]), self.floor - snap(self.cam[1]) + jolt)
        blit(self.img, world.image, self.origin[0], self.origin[1] - World.TOP * 16)


def hallow_field():
    heights = [0] * rf.COLUMNS
    for start, end, up in rf.HILLS:
        for c in range(start, end):
            heights[c] = up
    return World(heights, "Tiles_109")


def hog_effects(sc, n, was):
    """CogHog.Effects."""
    s, t, face = int(n["a"][0]), int(n["a"][1]), 1 if n["d"] == 1 else -1
    gear, snout = (n["x"] - G["GearX"] * face, n["y"] + G["GearY"]), (n["x"] - G["SnoutX"] * face, n["y"] + G["SnoutY"])
    r = sc.rng

    def spit(at, kind, count, vx, vy, scale, floats):
        for _ in range(count):
            sc.spray(at[0] - 4, at[1] - 4, 8, 8, kind, vx + r.uniform(-1, 1), vy + r.uniform(-1, 1), float_=floats, life=24, scale=scale)
    if s == PAW:
        if t % 12 == 8:
            spit((n["x"] + face * 14, n["y"] - 4), 0, 3, -face * 2.5, -2, 1.0, False)
        if t % 12 < 4:
            spit(snout, 31, 1, face * 2.4, 0.6, 1.2, True)
        if t % 3 == 0:
            spit((gear[0], gear[1] - 16), 6, 1, -face * 3, -1.5, 1.1, True)
    elif s == RAM:
        if t % 2 == 0:
            spit((gear[0] - face * 6, gear[1] - 14), 6, 1, -face * 4, -1, 1.3, True)
        if n["vy"] == 0 and t % 3 == 0:
            spit((n["x"] - face * 12, n["y"] - 4), 31, 1, -face * 1.5, -1, 1.1, True)
    elif s == SKID:
        if t % 3 == 0 and abs(n["vx"]) > 1:
            spit((n["x"] + face * 18, n["y"] - 4), 6 if t % 6 == 0 else 31, 1, n["vx"] * 0.4, -1.5, 1.1, False)
    elif s == DAZED:
        if was != DAZED:
            spit(snout, 6, 8, -face * 2, -2, 1.3, False)
            spit(snout, 31, 6, -face, -1, 1.4, True)
            sc.shake = 5
        if t % 8 == 0:
            spit((n["x"] + face * 10, n["y"] - 36), 31, 1, 0, -1.2, 1.1, True)


@scene
def scene_hog(args):
    world = hallow_field()
    sc = HallowDay(448, 240, 2, 196)
    stone = vanilla("Tiles_1")
    for part, wall in (("hog", None), ("hogwall", 109)):
        tape = rf.Tape(part, args)
        was, struck = None, 0
        for k, row in enumerate(tape.rows):
            tape.clocks(row)
            n = next((q for q in row["n"] if q["k"] == "CogHog"), None)
            if not n:
                continue
            s = int(n["a"][0])
            hog_effects(sc, n, was)
            was = s
            if row.get("note") == "Hit":
                struck = 60
                sc.number(row["p"][0], row["p"][1] - 58, "136", RED)
                sc.burst(row["p"][0], row["p"][1] - 24, 8, 3, (5, 6), 24)
                sc.shake = 4
            struck = max(0, struck - 1)
            sc.tick()
            goal = ((row["p"][0] + n["x"]) / 2 if not wall else (row["p"][0] * 0.6 + n["x"] * 1.4) / 2) - sc.w / 2
            sc.cam[0] = goal if k == 0 else sc.cam[0] + (goal - sc.cam[0]) * 0.08
            if k % TPF:
                continue
            sc.start(world)
            if wall:
                for r in range(5):
                    x, y = sc.at(wall * 16, -(r + 1) * 16)
                    top = r == 4
                    blit(sc.img, stone.crop((162 if top else 90, 0 if top else 0, (162 if top else 90) + 16, 16)) if not top else stone.crop((108, 0, 124, 16)), int(x), int(y))
            x, y = (int(round(v)) for v in sc.at(n["x"], n["y"]))
            sink = rf.SINK.get("CogHog", [0] * 40)
            drop = sink[n["fr"]] if n["fr"] < len(sink) else sink[0]
            sheets(sc.img, HOG, ("_Far", "", "_Near", "_Glow"), n["fr"], int(G["Columns"]), G, x, y + drop, n["d"] == 1, None)
            if not (struck and struck // 4 % 2):
                rf.draw_player(sc, row, tape)
            sc.draw_effects()
            if wall:
                headline(sc, "Cog-Hog", "A wall it can't hop stops it dazed for 1.3 s: that is when to hit it")
            else:
                headline(sc, "Cog-Hog", {TROT: "Trots off to take a run-up", PAW: "Paws the ground for 0.6 s: the warning", RAM: "Rams: 136, and tosses whoever it hits",
                                         SKID: "Skids past and turns round"}.get(s, ""))
            sc.push()
    sc.save("hallow-cog-hog")


@scene
def scene_hog_frames(args):
    planes = ("_Far", "", "_Near", "_Glow")
    n = lambda name: int(G[name])                              # noqa: E731

    def seq(name):
        return cells(HOG, planes, range(n(name), n(name) + n(name + "Frames")), n("Columns"), G)
    big = [c.resize((c.width * 3, c.height * 3), Image.NEAREST) for c in cells(HOG, planes, (n("Idle"), n("Paw") + 3, n("Ram") + 1), n("Columns"), G)]
    import armor_preview as ap
    man = Image.new("RGBA", (40, 58))
    man.alpha_composite(ap.compose(*rf.polished(), 0, [0] * 20), (0, 0))
    big.append(man.resize((120, 174), Image.NEAREST))
    bz.poster("hallow-cog-hog-frames", [("Cog-Hog", []), ("Three times its size in game: standing, pawing the ground, ramming; a player beside it", big), ("Standing (4)", seq("Idle")),
              ("Trotting (8)", seq("Trot")), ("The warning before a ram (6)", seq("Paw")), ("Ramming (6)", seq("Ram")), ("Skidding (2), dazed (4), in the air (1)", seq("Skid") + seq("Dazed") + seq("Air"))], 1180, args)


# ================================================================================================
# the grab attacks
# ================================================================================================
def sheen(ticks):
    """BossNPC.GrabSheen."""
    return 0.0 if ticks <= 0 else min(1.0, ticks / 8) * (0.26 + 0.10 * math.sin(ticks * 0.22))


@scene
def scene_grabs(args):
    grabs(args)


def grabs(args, parts=("grab_tr0m", "grab_horacio"), file="boss-grab-attacks", slow=""):
    """`slow`: what to say while time is slow (0.79.0)."""
    import trashtr0m_sim as tr
    import update_0_58_0_sim as hz
    W, H, floor = 900, 500, 420
    frames, small, huge, big = [], last.font(17), last.font(26), last.font(22)
    book = tr.Sheets()
    world = rf.field()
    crush_tick = int(re.search(r"CrushTick = (\d+)", open("Content/Bosses/TrashTr0m/TrashTr0m.Attacks.cs", encoding="utf-8").read()).group(1))

    def word(d, x, y, s, fill, f):
        for ox, oy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            d.text((x + ox, y + oy), s, fill=(18, 18, 24), font=f)
        d.text((x, y), s, fill=fill, font=f)

    for part in parts:
        tape, stood, old = rf.Tape(part, args), 0, -1
        name = "TrashTr0m" if part == "grab_tr0m" else "Horacio"
        sc = rf.Fever(W, H, 1, floor, 0.0)
        cam, held, grabbed_at, hits, holding, pop, tide = None, 0, None, 0, False, None, None
        if name == "Horacio":                                         # his slam's waves (0.80.0)
            import slam_waves
            tide = slam_waves.film(slam_waves.bench_at(args.bench), [slam_waves.recorded(row, "HoracioShockwave") for row in tape.rows], TPF)
        for k, row in enumerate(tape.rows):
            tape.clocks(row)
            n = next((q for q in row["n"] if q["k"] == name), None)
            if not n or name == "TrashTr0m" and k < 24:
                continue
            s, t = int(n["a"][0]), int(n["a"][1])
            stood, old = 6 if t == old else max(0, stood - 1), t      # a tick on which time held him back
            right = n["d"] == 1
            px, py = row["p"][0], row["p"][1]
            if name == "TrashTr0m":
                grab = s in (6, 7)
                state = {4: "suckwind", 5: "suck", 6: "swallow", 7: "spitplayer"}.get(s, "crawl")
                body, arm = tr.resolve_pose(state, t, k)
                if s == 6 and crush_tick - 5 <= t < crush_tick:
                    body = tr.RIG["BodyJawOpen1"]
                hidden = s == 6 or s == 7 and t < tr.K["SpitReleaseTick"]
                strike, amount = s == 6 and t == crush_tick, 90
            else:
                step, sub = int(n["a"][2]), int(n["a"][3])
                near = abs(px - n["x"]) < 70 and step in (1, 2) and py < -40
                if step == 1 and near and grabbed_at is None:
                    grabbed_at = sub
                holding = s == 3 and (step == 1 and grabbed_at is not None or step == 2 and sub < 29)
                grab, hidden = s == 3 and (holding or step == 2), False
                strike, amount = s == 3 and step == 2 and sub == 27, 225
                R = hz.ri
                if s != 3:
                    frame = R("Idle")
                elif step == 0:
                    frame = R("Leap")
                elif step == 1:
                    frame = (R("Leap") + R("LeapLaunch") if sub < hz.K["LeapLaunchTicks"] else R("Grab") + R("GrabClutch") if grabbed_at and sub < grabbed_at + hz.K["ClutchTicks"]
                             else R("Slam") + R("SlamApex") if grabbed_at else R("Grab") + R("GrabReach") if n["vy"] < 3 else R("Leap") + R("LeapFall"))
                else:
                    frame = R("Slam") + R("SlamApex") + hz.seq(hz.L["GrabSlamLens"], sub)
            held = held + 1 if grab else 0
            if strike:
                pop, sc.shake = [px, py - 60, 0, "-%d" % amount], 9
                sc.burst(px, py - 20, 14, 4, (6, 9), 26)
            if pop:
                pop[1] -= 0.8
                pop[2] += 1
            sc.effects(world)
            goal = ((px + n["x"] * 1.6) / 2.6 - W / 2, 0)
            cam = goal[0] if cam is None else cam + (goal[0] - cam) * 0.07
            sc.cam[0] = cam
            if k % TPF:
                continue
            sc.start(world)
            sc.light = (236, 236, 246)                               # the night's own light hides the player
            x, y = sc.at(n["x"], n["y"])
            layer = Image.new("RGBA", (W, H))
            if name == "TrashTr0m":
                ox, oy = tr.rig_origin((x, y), 1 if right else -1)
                tr.draw_boss(layer, book, body, arm, (ox, oy), flip=right, use_parallax=False)
            else:
                hz.draw_boss(layer, frame, x, y + 2, 1 if right else -1)
            sc.img.alpha_composite(layer)
            if held:
                blit(sc.img, shade(layer, (255, 236, 190)), 0, 0, add=sheen(held))
            if tide:
                x1, y1 = sc.at(0, 0)
                tide[0].draw(sc.img, (-round(x1), -round(y1)), tide[1][k // TPF], lambda c, r: None)
            if not hidden:
                rf.draw_player(sc, row, tape)
            sc.draw_effects()
            out = sc.img.convert("RGB")
            d = ImageDraw.Draw(out)
            word(d, 16, 12, "Trash-Tr0m: suck, crush, spit" if name == "TrashTr0m" else "Horacio: leap, catch, slam", GOLD, huge)
            if grab:
                word(d, 16, 46, "Grab attack: nothing can hurt it until the animation ends" if name == "TrashTr0m" else "Grab attack: nothing can hurt him until the animation ends", (255, 236, 190), small)
            elif held == 0 and (name == "TrashTr0m" and s in (4, 5) or name == "Horacio" and s == 3):
                word(d, 16, 46, "It can still miss, and still be hurt" if name == "TrashTr0m" else "He can still miss, and still be hurt", PALE, small)
            else:
                word(d, 16, 46, "Let go: it can be hurt again" if name == "TrashTr0m" else "Let go: he can be hurt again", PALE, small)
            if slow and stood and grab:
                word(d, 16, 74, slow, (178, 240, 255), small)
            if pop and pop[2] < 60:
                qx, qy = sc.at(pop[0], pop[1])
                word(d, qx - 24, qy, pop[3], RED, big)
            frames.append(out)
    last.save(frames, file, args, contact=[int(i * (len(frames) - 1) / 15) for i in range(16)])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trace", required=True)
    p.add_argument("--vanilla", required=True)
    p.add_argument("--before", default="")
    p.add_argument("--only", default="")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    p.add_argument("--bench")
    args = p.parse_args()
    base.ARGS = night.ARGS = args
    random.seed(1)
    for name in args.only.split(",") if args.only else SCENES:
        SCENES[name](args)


if __name__ == "__main__":
    main()
