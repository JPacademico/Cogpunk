"""D5 proofs for Cogpunk 0.73.0: the Dragonete Miudo drawn and reworked again. Run from the repo root:

    python -P tools/sim/update_0_73_0_sim.py --trace DIR --vanilla DIR --before DIR [--only dragonete] [--contacts DIR]

--trace: the server test's recording (tools/server-test --only dragon --record: trace_dragon.jsonl). --vanilla: vanilla textures as PNG. --before: a
folder with 0.72.1's Dragonete.

    underworld-dragonete-miudo.gif         a volley dodged, the rear, the dive, the bite
    underworld-dragonete-miudo-frames.png  before and now beside a player, every frame
The Grotto-Garden, its snail and the Eternal Fruit are update_0_74_0_sim.py's (the snail was drawn again).

Left out: sound, most dust, the planes' parallax.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_72_0_sim as now  # noqa: E402
from update_0_65_0_sim import blit, load, snap, vanilla  # noqa: E402
from update_2026_10_27_sim import TPF, consts  # noqa: E402

base, bz, rf = now.base, now.bz, now.rf
base.DATE = "2026-12-24"
DRAG = "Content/Underworld/NPCs/DragoneteMiudo"
BOLT = "Content/Underworld/Projectiles/DragoneteFireBolt"
D, DT = consts(DRAG + "RigData.cs", DRAG + ".cs"), base.tables(DRAG + "RigData.cs")
HOVER, INHALE, SPIT, REAR, SWOOP, BITE, RETREAT = range(7)
PLANES = ("_Far", "", "_Near", "_Glow")
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


# ================================================================================================
# the Dragonete Miudo
# ================================================================================================
class Underworld(base.Scene):
    """The Underworld: vanilla's own backdrop, an ash floor (the recorder's field) and lava light."""
    TOP, DEEP = 19, 5

    def __init__(self, w, h, zoom, floor):
        super().__init__(w, h, zoom, floor)
        rows_of = [0] * rf.COLUMNS
        for a, b, up in rf.HILLS:
            for c in range(a, b):
                rows_of[c] = up
        self.c0, self.c1 = 66, 190
        solid = [[row - self.TOP >= rows_of[c] for c in range(self.c0, self.c1)] for row in range(self.TOP + self.DEEP)]
        self.image = Image.new("RGBA", ((self.c1 - self.c0) * 16, len(solid) * 16))
        self.image.alpha_composite(bz.framed(solid, vanilla("Tiles_57"), (232, 206, 196)))
        self.light = (246, 226, 214)

    def start(self, _=None):
        self.img = Image.new("RGBA", (self.w, self.h), (40, 16, 22, 255))
        for name, k, y in (("Underworld_3", 0.10, -96), ("Underworld_2", 0.22, -84)):
            t = vanilla(name)
            x = -int(self.cam[0] * k) % t.width
            for q in (x - t.width, x):
                blit(self.img, t, q, y)
        jolt = snap(self.shake * (1 if len(self.frames) % 2 else -1))
        self.origin = (-snap(self.cam[0]), self.floor - snap(self.cam[1]) + jolt)
        blit(self.img, self.image, self.origin[0] + self.c0 * 16, self.origin[1] - self.TOP * 16)


def dragonete_at(n):
    """DragoneteMiudo.DrawAnchor."""
    face = 1 if n["d"] == 1 else -1
    return n["x"] - D["AnchorShift"] * face, n["y"] + D["FeetY"] + 2, face


@scene
def scene_dragonete(args):
    sc = Underworld(560, 250, 2, 216)
    tape, was, held, dives = rf.Tape("dragon", args), None, "", 0
    names = {HOVER: "Keeps its distance", INHALE: "Breathes in: the fire climbs from its belly to its throat", SPIT: "A volley of three, 56 each, each at where you stand",
             REAR: "All three missed: it rears up with a cry", SWOOP: "And dives at you, jaws open", BITE: "The bite: 84", RETREAT: "Back up and away"}
    for k, row in enumerate(tape.rows[:330]):
        tape.clocks(row)
        n = next((q for q in row["n"] if q["k"] == "DragoneteMiudo"), None)
        if not n:
            continue
        s, t, f = int(n["a"][0]), int(n["a"][1]), n["fr"]
        ax, ay, face = dragonete_at(n)
        mouth = (ax - DT["MouthX"][f] * face, ay + DT["MouthY"][f])
        if s == INHALE and k % 2 == 0:
            a = sc.rng.random() * math.tau
            sc.spray(mouth[0] + math.cos(a) * 26 - 4, mouth[1] + math.sin(a) * 26 - 4, 8, 8, 6, -math.cos(a) * 1.7, -math.sin(a) * 1.7, life=16, scale=0.9)
        if s == SPIT and t < D["Volley"] * D["VolleyGap"] and t % int(D["VolleyGap"]) == 1:
            for _ in range(5):
                sc.spray(mouth[0] - 4, mouth[1] - 4, 8, 8, 6, face * sc.rng.uniform(1, 4), sc.rng.uniform(-1.2, 1.2), life=18, scale=1.2)
        if s == SWOOP and k % 2 == 0:
            sc.spray(n["x"] - 23, n["y"] - 52, 46, 52, 6, -n["vx"] * 0.2, -n["vy"] * 0.2, life=20, scale=1.2)
        for q in row["q"]:
            if q["k"] == "DragoneteFireBolt" and k % 2 == 0:
                sc.spray(q["x"] - 6, q["y"] - 6, 12, 12, 6, -q["vx"] * 0.2, -q["vy"] * 0.2, life=14, scale=1.0)
        if s == BITE and was != BITE:
            sc.number(row["p"][0], row["p"][1] - 58, "84", now.RED)
            sc.burst(row["p"][0], row["p"][1] - 24, 8, 3, (5, 6), 24)
            sc.shake = 4
        dives += s == SWOOP and was != SWOOP
        was = s
        sc.tick()
        gx, gy = (row["p"][0] + n["x"]) / 2 - sc.w / 2, 0
        sc.cam[0] = gx if k == 0 else sc.cam[0] + (gx - sc.cam[0]) * 0.08
        sc.cam[1] = gy
        if k % TPF:
            continue
        sc.start()
        x, y = (int(round(v)) for v in sc.at(ax, ay))
        if s == SWOOP:                                        # the glow it leaves behind (PreDraw)
            for j in (3, 2, 1):
                now.sheets(sc.img, DRAG, ("_Glow",), f, int(D["Columns"]), D, int(x - n["vx"] * 2.5 * j), int(y - n["vy"] * 2.5 * j), face == 1, None, glow=0.5 - 0.13 * j)
        now.sheets(sc.img, DRAG, PLANES, f, int(D["Columns"]), D, x, y, face == 1, sc.light)
        for q in row["q"]:
            if q["k"] != "DragoneteFireBolt":
                continue
            sheet = load(BOLT + ".png")
            cell = sheet.crop((0, k // 4 % 4 * 20, 28, k // 4 % 4 * 20 + 18))
            pad = Image.new("RGBA", (44, 44))
            pad.alpha_composite(cell, (22 - 18, 22 - 9))
            pad = pad.rotate(-math.degrees(math.atan2(q["vy"], q["vx"])), Image.NEAREST)
            bx, by = sc.at(q["x"], q["y"])
            blit(sc.img, pad, int(bx) - 22, int(by) - 22)
        rf.draw_player(sc, row, tape)
        sc.draw_effects()
        held = "Past you: it rears for one more try" if s == REAR and dives else names.get(s, held)
        now.headline(sc, "Dragonete Miúdo", held)
        sc.push()
    sc.save("underworld-dragonete-miudo")


@scene
def scene_dragonete_frames(args):
    n = lambda name: int(D[name])                              # noqa: E731
    old = os.path.join(args.before, "DragoneteMiudo")
    o = {"CellWidth": 92, "CellHeight": 68, "OriginX": 46, "OriginY": 66}
    man = Image.new("RGBA", (40, 64))
    man.alpha_composite(ap.compose(*rf.polished(), 0, [0] * 20), (0, 6))
    big = lambda im, z=3: im.resize((im.width * z, im.height * z), Image.NEAREST)              # noqa: E731

    def cut(path, frames, columns, k):
        out = []
        for f in frames:
            img = Image.new("RGBA", (240, 200))
            now.sheets(img, path, PLANES, f, columns, k, 110, 160, False, None)
            b = img.getbbox()
            out.append(img.crop((b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2)))
        return out

    def seq(name):
        return cut(DRAG, range(n(name), n(name) + n(name + "Frames")), n("Columns"), D)
    before = [big(man)] + [big(c) for c in cut(old, (0, 5, 12, 16), 1, o)]
    after = [big(man)] + [big(c) for c in cut(DRAG, (n("Fly"), n("Fly") + 4, n("Inhale") + 3, n("Swoop")), n("Columns"), D)]
    bolt = load(BOLT + ".png")
    bz.poster("underworld-dragonete-miudo-frames", [("Dragonete Miúdo", []), ("Before (0.72.1), three times its size in game, beside a player: flying, breathing in, diving", before),
              ("Now: flying (two of eight), breathing in, diving", after), ("A wing beat (8)", seq("Fly")), ("Breathing in: the fire climbs to its throat (4)", seq("Inhale")),
              ("Spitting (3), and its fire bolt (4)", seq("Spit") + [big(bolt.crop((0, k * 20, 28, k * 20 + 18)), 2) for k in range(4)]), ("Missed: rearing up, the dive's warning (3)", seq("Rear")),
              ("The dive (4)", seq("Swoop")), ("The bite (3)", seq("Bite"))], 1500, args)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trace", required=True)
    p.add_argument("--vanilla", required=True)
    p.add_argument("--before", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    base.ARGS = now.night.ARGS = args
    random.seed(1)
    for name in args.only.split(",") if args.only else SCENES:
        SCENES[name](args)


if __name__ == "__main__":
    main()
