"""D5 proofs for Cogpunk 0.72.1: the Mechanical Bull drawn and reworked again. Run from the repo root:

    python -P tools/sim/update_0_72_1_sim.py --trace DIR --vanilla DIR --before DIR [--only bull,bull-frames] [--contacts DIR]

--trace: the server test's recordings (tools/server-test --only bull --record: trace_bull.jsonl, trace_bullkick.jsonl). --vanilla: vanilla textures as PNG.
--before: a folder with 0.72.0's bull (its sheets).

    westworld-mechanical-bull.gif         a run of three charges, jumped over, till it is blown; the buck
    westworld-mechanical-bull-frames.png  before and now beside a player, and every frame
The Mechromancer without its face, and its four bronze Blood Zombies, are update_0_72_0_sim.py's scenes, run again.

Left out: lighting (a flat cave light), most dust, sound, the planes' parallax. The player's jumps are scripted, and the buck's push is put on it by hand.
"""
import argparse
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_72_0_sim as now  # noqa: E402
from update_0_65_0_sim import blit, load, snap, vanilla  # noqa: E402
from update_0_66_0_sim import cached  # noqa: E402
from update_2026_10_27_sim import TPF, consts  # noqa: E402

base, bz, rf = now.base, now.bz, now.rf
base.DATE = "2026-12-24"
BULL = "Content/OldBrassTown/NPCs/MechanicalBull"
B = consts(BULL + "RigData.cs", BULL + ".cs")
T = base.tables(BULL + "RigData.cs")
TROT, PAW, CHARGE, SKID, REAR, WINDED, STUNNED, KICK = range(8)
PLANES = ("_Far", "", "_Near", "_Glow")
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


class Westworld(base.Scene):
    """A gallery of Westworld: its own Brass Sandstone, the recorder's field for a floor."""
    TOP, DEEP = 19, 5

    def __init__(self, w, h, zoom, floor):
        super().__init__(w, h, zoom, floor)
        tex, rng = load("Content/OldBrassTown/Tiles/BrassSandstoneTile.png"), random.Random(8)
        rows_of = [0] * rf.COLUMNS
        for a, b, up in rf.HILLS:
            for c in range(a, b):
                rows_of[c] = up
        roof, r = [], -15
        for c in range(rf.COLUMNS):
            if c % 5 == 0:
                r = max(-17, min(-13, r + rng.choice((-1, 0, 0, 1))))
            roof.append(r)
        self.c0, self.c1 = 78, 182                               # the stretch the scene uses
        solid = [[row - self.TOP >= rows_of[c] or row - self.TOP < roof[c] for c in range(self.c0, self.c1)] for row in range(self.TOP + self.DEEP)]
        self.image = Image.new("RGBA", ((self.c1 - self.c0) * 16, len(solid) * 16))
        wall = bz.framed([[True] * 20 for _ in range(len(solid))], tex, (74, 66, 66))
        for x in range(0, self.image.width, wall.width):
            self.image.alpha_composite(wall, (x, 0))
        self.image.alpha_composite(bz.framed(solid, tex, (206, 196, 184)))
        self.light = (236, 228, 216)

    def start(self, _=None):
        self.img = Image.new("RGBA", (self.w, self.h), (24, 18, 18, 255))
        jolt = snap(self.shake * (1 if len(self.frames) % 2 else -1))
        self.origin = (-snap(self.cam[0]), self.floor - snap(self.cam[1]) + jolt)
        blit(self.img, self.image, self.origin[0] + self.c0 * 16, self.origin[1] - self.TOP * 16)


def effects(sc, n, was):
    """MechanicalBull.Effects."""
    s, t, f, face, r = int(n["a"][0]), int(n["a"][1]), n["fr"], 1 if n["d"] == 1 else -1, sc.rng
    at = lambda x, y: (n["x"] - x * face, n["y"] + y)                                                     # noqa: E731
    stack, snout, rump = at(T["StackX"][f], T["StackY"][f]), at(T["SnoutX"][f], T["SnoutY"][f]), at(40, -30)

    def puff(q, kind, count, vx, vy, scale, floats, spread=1.0):
        for _ in range(count):
            sc.spray(q[0] - 4, q[1] - 4, 8, 8, kind, vx + r.uniform(-spread, spread), vy + r.uniform(-spread, spread), float_=floats, life=26, scale=scale)
    hot = s in (PAW, CHARGE, REAR, KICK)
    if r.random() < (1 if s == CHARGE else 0.33 if hot else 0.11):
        puff(stack, 31, 1, -n["vx"] * 0.1, -1.6, 1.5 if s == CHARGE else 1.1, True, 0.5)
        if hot and r.random() < 0.25:
            puff(stack, 6, 1, -n["vx"] * 0.1, -2, 1.1, True, 0.8)
    if s == PAW:
        if t % 14 == 9:
            puff(at(-18, -4), 32, 4, -face * 2.6, -1.8, 1.1, False)
        if t % 15 < 5:
            puff(snout, 31, 1, face * 2.2, 0.8, 1.2, True, 0.4)
    elif s == CHARGE and t % 3 == 0:
        puff(at(20, -4), 32, 1, -face * 2.5, -1.6, 1.2, False)
    elif s == SKID and t % 2 == 0 and abs(n["vx"]) > 1:
        puff(at(-34, -4), 6 if t % 6 == 0 else 32, 1, n["vx"] * 0.4, -1.6, 1.1, False)
    elif s == REAR:
        if t == 4:
            puff(snout, 31, 4, face * 1.8, -0.6, 1.3, True)
        if t == B["RearTicks"] - 3:
            puff(at(-22, -4), 32, 6, 0, -1.6, 1.2, False, 2.2)
            sc.shake = max(sc.shake, 3)
    elif s == KICK:
        if t < B["KickWarning"] and t % 6 == 0:
            puff(rump, 31, 1, -face * 1.6, -0.8, 1.2, True, 0.6)
        if t == B["KickWarning"]:
            puff(rump, 6, 6, -face * 4, -1.4, 1.3, True, 1.6)
    elif s == WINDED:
        if was != WINDED:
            puff(stack, 31, 10, 0, -3, 1.7, True, 1.6)
        if t % 5 == 0:
            puff(snout if t % 10 == 0 else at(-6, -50), 31, 1, face * 1.2 if t % 10 == 0 else 0, -1.4, 1.4, True, 0.6)


@scene
def scene_bull(args):
    sc = Westworld(440, 236, 2, 196)
    names = {PAW: "Lowers its horns and rakes the ground: the warning", REAR: "Missed: it rears up and wheels round for another", KICK: "The buck, 70: don't stay behind it",
             WINDED: "Three charges and it is blown: 1.7 s to hit it", SKID: "Skids to a stop"}
    for part, first, final in (("bull", 258, 599), ("bullkick", 0, 84)):
        tape, was, run, struck, held = rf.Tape(part, args), None, 0, 0, ""
        for k, row in enumerate(tape.rows[:final]):
            tape.clocks(row)
            n = next((q for q in row["n"] if q["k"] == "MechanicalBull"), None)
            if not n or k < first:
                continue
            s = int(n["a"][0])
            run = run + 1 if s == CHARGE and was != CHARGE else run
            effects(sc, n, was)
            was = s
            if row.get("note") == "Hit":
                struck = 60
                sc.number(row["p"][0], row["p"][1] - 58, "70", now.RED)
                sc.burst(row["p"][0], row["p"][1] - 24, 8, 3, (5, 6), 24)
                sc.shake = 5
            struck = max(0, struck - 1)
            sc.tick()
            goal = (row["p"][0] + n["x"]) / 2 - sc.w / 2
            sc.cam[0] = goal if k == first else sc.cam[0] + (goal - sc.cam[0]) * 0.07
            if k % TPF:
                continue
            sc.start()
            x, y = (int(round(v)) for v in sc.at(n["x"], n["y"]))
            sink = rf.SINK.get("MechanicalBull", [0])
            now.sheets(sc.img, BULL, PLANES, n["fr"], int(B["Columns"]), B, x, y + sink[n["fr"] if n["fr"] < len(sink) else 0], n["d"] == 1, sc.light)
            if not (struck and struck // 4 % 2):
                rf.draw_player(sc, row, tape)
            sc.draw_effects()
            held = "Charge %d of 3: 100, straight on, a jump clears it" % run if s == CHARGE else names.get(s, held)
            now.headline(sc, "Mechanical Bull", held)
            sc.push()
    sc.save("westworld-mechanical-bull")


@scene
def scene_bull_frames(args):
    n = lambda name: int(B[name])                              # noqa: E731
    old = os.path.join(args.before, "MechanicalBull")
    o = {"CellWidth": 124, "CellHeight": 66, "OriginX": 62, "OriginY": 64}
    man = Image.new("RGBA", (40, 64))
    man.alpha_composite(ap.compose(*rf.polished(), 0, [0] * 20), (0, 6))
    big = lambda im, z=3: im.resize((im.width * z, im.height * z), Image.NEAREST)              # noqa: E731

    def cut(path, frames, columns, k):
        out = []
        for f in frames:
            img = Image.new("RGBA", (300, 200))
            now.sheets(img, path, PLANES, f, columns, k, 150, 160, False, None)
            b = img.getbbox()
            out.append(img.crop((b[0] - 2, b[1] - 2, b[2] + 2, 164)))
        return out

    def seq(name):
        return cut(BULL, range(n(name), n(name) + n(name + "Frames")), n("Columns"), B)
    before = [big(man)] + [big(c) for c in cut(old, (0, 10, 12), 1, o)]
    after = [big(man)] + [big(c) for c in cut(BULL, (n("Idle"), n("Paw") + 3, n("Charge") + 2), n("Columns"), B)]
    bz.poster("westworld-mechanical-bull-frames", [("Mechanical Bull", []), ("Before (0.72.0), three times its size in game, beside a player: walking, raking the ground, charging", before),
              ("Now: standing, raking the ground, charging", after), ("Standing (4)", seq("Idle")), ("Trotting (8)", seq("Trot")), ("Raking the ground, the warning (6)", seq("Paw")),
              ("Charging (6)", seq("Charge")), ("Skidding (2), rearing up and wheeling round (3), in the air (1)", seq("Skid") + seq("Rear") + seq("Air")), ("The buck (6)", seq("Kick")),
              ("Blown, or stunned by a wall (4)", seq("Winded"))], 1560, args)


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
