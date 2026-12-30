"""D5 proofs for Cogpunk 0.69.0 (the Rat Fever's rats and their king smaller, the war rat and the gunner drawn again; their fight and moves
are 0.68.0's) and for what 0.67.0 left standing (The Shitgun, the Beat-Boxer). Nothing here moves by itself: every position, state, shot, hit
and pattern was written down tick by tick by the mod's own code running on a dedicated server (tools/server-test, its recorder: a flat field, a
stand-in player), and this only draws it, from the real sheets with the rig data, by the C# drawing code's rules ported line by line. Run from
the repo root:

    python -P tools/sim/update_0_69_0_sim.py --trace DIR --vanilla DIR [--only event,intro,...] [--contacts DIR]

--trace: the recorder's trace_*.jsonl. --vanilla: vanilla textures exported to PNG with the FNA harness's xnb mode (Tiles_2, Tiles_41, Wall_7,
Background_9, Moon_0, Star_0..4, Dust, NPC_78, NPC_104, Item_533).

Writes docs/media/2026-12-24_*:
    npcs-rat-fever-smaller.png       every rat before and after, beside a player
    npcs-war-rat-gallop.gif          the war rat's gallop, before and after, over ground that goes by at its speed
    event-rat-fever.gif              the horde: Rabies Ronnie, the Rat Chariot, the Plague Rat, the Tunneler
    npcs-rat-chariot.gif             a chariot alone: it shoots as it drives, turns and comes back
    npcs-plague-gas.gif              the gas closing the rats' wounds
    boss-rat-king-intro.gif          he bursts out, his crown comes down after him; he runs, hops and somersaults
    boss-rat-king-gun-burrow.gif     Double Barrel (the lanes and the one gap that fits), the quick burrow
    boss-rat-king-storm-wheel.gif    Cheese Storm (three rings, three gaps each), the homing wheel
    boss-rat-king-snack.gif          the slice eaten (25% healed), the slice shot down
    boss-rat-king-half-life.gif      the bronze court; at half his life, two silver chariots
    boss-rat-king-death.gif          the end, and the crown's
    event-rat-fever-frames.png, boss-rat-king-frames.png    every frame
    artifact-the-shitgun.gif, dungeon-beat-boxer.gif, dungeon-beat-boxer-frames.png    (0.67.0: their proofs are dated 2026-12-23)

Left out: lighting (a flat night light), the parallax of the planes, most dust (vanilla's, without its turning), sound.
"""
import argparse
import json
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_65_0_sim as base  # noqa: E402
import update_0_66_0_sim as night  # noqa: E402
from update_0_65_0_sim import World, blit, load, snap, vanilla  # noqa: E402
from update_0_66_0_sim import NIGHT, Night, Piece, cached, polished, shade, turned  # noqa: E402
from update_2026_10_27_sim import TPF, consts  # noqa: E402

RF = "Content/Secrets/RatFever/"
DG = "Content/Dungeon/"
base.DATE = "2026-12-24"
COLUMNS = 260
HILLS = ((76, 92, -1), (81, 87, -2), (186, 200, -1))           # the recorder's field
K = consts(RF + "Boss/RatKingRigData.cs", RF + "Boss/RatKing.cs", RF + "Boss/RatKing.Fight.cs")
G = consts(RF + "Weapons/TheShitgunRigData.cs", RF + "Weapons/TheShitgun.cs")
S = consts(RF + "Boss/RatKingShots.cs", RF + "Boss/RatKing.cs", RF + "Boss/RatKingRigData.cs")
PH = "Intro Stalk Burrow Gun Snack Court Storm Wheel Rally Leave Dying".split()
RATS = {n: consts(RF + "NPCs/%sRigData.cs" % n, RF + "NPCs/RatFeverRat.cs", RF + "NPCs/%s.cs" % n) for n in ("RabiesRonnie", "RatChariot", "PlagueRat", "RatTunneler")}
GAS = consts(RF + "Projectiles/RatFlask.cs")
B = consts(DG + "NPCs/BeatBoxerRigData.cs", DG + "Projectiles/SpringPunch.cs", DG + "NPCs/BeatBoxer.cs")


def table(path, name):
    m = re.search(name + r"\s*=\s*(?:new \w+\[\]\s*)?\{([^}]*)\}", open(path, encoding="utf-8").read())
    return [int(eval(x, {}, dict(K))) for x in m.group(1).split(",") if x.strip()]


KT = {n: table(RF + "Boss/RatKingRigData.cs", n) for n in ("RideX", "RideY", "MuzzleX", "MuzzleY")}
KL = {n: table(RF + "Boss/RatKing.cs", n) for n in ("TossLens", "HeaveLens")}
CT = {n: table(RF + "NPCs/RatChariotRigData.cs", n) for n in ("MuzzleX", "MuzzleY")}
V = consts(RF + "Boss/RatKing.Visuals.cs")
LANES = consts(RF + "Boss/RatKingPatterns.cs")
BT = {n: table(DG + "NPCs/BeatBoxerRigData.cs", n) for n in ("NearSocketX", "NearSocketY", "FarSocketX", "FarSocketY", "PipeX", "PipeY")}
SINK = {m.group(1): [int(v) for v in m.group(2).split(",")] for m in
        re.finditer(r'\("(\w+)", \w+, new sbyte\[\] \{([^}]*)\}\)', open("Content/Visuals/GroundContactData.cs", encoding="utf-8").read())}


def sick(c, t=1.0):
    """RatFeverInvasion.Sicken."""
    r, g, b = c
    return (min(255, int(r + (r * 0.2 + 12) * t)), min(255, int(g + (g * 0.3 + 18) * t)), int(b * (1 - 0.45 * t)))


SHEETS = {}
LANTERN = 1.4                                                 # the actors are lit as beside a torch: the plain night hides the drawing
STINK = 1000                                                  # vanilla's smoke (31) in RatDropping.Stink


def sheet(path):
    if path not in SHEETS:
        p = path + ".png"
        SHEETS[path] = load(p) if os.path.exists(p) else None
    return SHEETS[path]


def grid(img, path, frame, columns, cw, ch, ox, oy, x, y, flip, buried=0, light=None, sink=0, alpha=1.0, add=0.0, whole=False):
    """DepthLayers.DrawCell: the cell's origin at (x, y) of the picture."""
    sh = sheet(path)
    if sh is None:
        return
    visible = ch if whole else min(ch, oy + 2 - buried - sink)
    if visible <= 0:
        return
    key = (path, frame, visible, flip, light)

    def make():
        c, r = frame % columns, frame // columns
        src = sh.crop((c * (cw + 2), r * (ch + 2), c * (cw + 2) + cw, r * (ch + 2) + visible))
        if light:
            src = shade(src, light)
        return ImageOps.mirror(src) if flip else src
    blit(img, cached(key, make), x - (cw - ox) if flip else x - ox, y + buried - oy, alpha=alpha, add=add)


def strip(img, path, row, cw, ch, gap, x, y, flip=False, light=None, alpha=1.0, col=0):
    """One cell of a strip with its middle at (x, y)."""
    def make():
        src = sheet(path).crop((col * (cw + gap), row * (ch + gap), col * (cw + gap) + cw, row * (ch + gap) + ch))
        if light:
            src = shade(src, light)
        return ImageOps.mirror(src) if flip else src
    blit(img, cached((path, row, col, flip, light), make), snap(x - cw / 2), snap(y - ch / 2), alpha=alpha)


def heading(vx, vy, n):
    return int(round(math.atan2(vy, vx) / math.tau * n)) % n


def seq(lens, t):
    for k, n in enumerate(lens):
        if t < n:
            return k
        t -= n
    return len(lens) - 1


class Flick:
    """FrameBurst: a drawn effect played once."""

    def __init__(self, path, x, y, cell, frames, ticks=3, lit=None):
        self.path, self.x, self.y, self.cell, self.frames, self.ticks, self.t, self.lit = path, x, y, int(cell), int(frames), ticks, 0, lit

    @property
    def gone(self):
        return self.t // self.ticks >= self.frames

    def tick(self):
        self.t += 1

    def draw(self, scene):
        if not self.gone:
            x, y = scene.at(self.x, self.y)
            strip(scene.img, self.path, self.t // self.ticks, self.cell, self.cell, 2, x, y, light=self.lit)


# ================================================================================================
# the night, and a recording played back
# ================================================================================================
class Fever(Night):
    """The night in its fever: the sky, the woods and the light turn yellow by `tint`."""

    def __init__(self, w, h, zoom, floor, tint=1.0, seed=3):
        super().__init__(w, h, zoom, floor, seed)
        self.tint = tint
        self.clear = self.sky
        self.bursts, self.pieces = [], []
        self.light = self.ground = NIGHT
        self.recolour()

    def recolour(self):
        t = round(self.tint, 1)
        self.ground = sick(NIGHT, consts(RF + "RatFeverInvasion.cs")["GroundTint"] * t)
        self.light = tuple(min(255, int(v * LANTERN)) for v in self.ground)
        if t <= 0:
            self.sky = self.clear
            return

        def make():
            r, g, b, a = self.clear.split()
            return Image.merge("RGBA", (r.point(lambda v: min(255, int(v + (v * 0.2 + 12) * t))), g.point(lambda v: min(255, int(v + (v * 0.3 + 18) * t))),
                                        b.point(lambda v: int(v * (1 - 0.45 * t))), a))
        self.sky = cached(("sky", id(self), t), make)

    def start(self, world):
        self.recolour()
        self.img = self.sky.copy()
        t = round(self.tint, 1)
        back = cached(("forest", t), lambda: shade(vanilla("Background_9"), sick((40, 48, 82), t)))
        shift, y = int(self.cam[0] * 0.2) % back.width, int(self.floor - 210 - self.cam[1] * 0.3)
        for k in range(-1, 2):
            blit(self.img, back, k * back.width - shift, y)
        jolt = snap(self.shake * (1 if len(self.frames) % 2 else -1))
        self.origin = (-snap(self.cam[0]), self.floor - snap(self.cam[1]) + jolt)
        ground = cached((id(world), t), lambda: shade(world.image, self.ground))
        blit(self.img, ground, self.origin[0], self.origin[1] - World.TOP * 16)

    def draw_effects(self):
        dust, self.dust = self.dust, [p for p in self.dust if p[4] != STINK]
        smoke = cached("stink", lambda: shade(vanilla("Dust"), (176, 206, 96)))
        for x, y, _, _, kind, variant, life, _, scale in dust:
            if kind == STINK:
                src = smoke.crop((310, variant * 10, 318, variant * 10 + 8))
                size = max(2, int(round(8 * scale * min(1.0, 0.4 + life / 22))))
                sx, sy = self.at(x, y)
                blit(self.img, src.resize((size, size), Image.NEAREST) if size != 8 else src, sx - size / 2, sy - size / 2, alpha=0.75)
        super().draw_effects()
        self.dust = dust

    def effects(self, world):
        for q in self.bursts:
            q.tick()
        self.bursts = [q for q in self.bursts if not q.gone]
        for q in self.pieces:
            q.tick(world)
        self.pieces = [q for q in self.pieces if q.life > 0]
        self.tick()

    def dirt(self, x, y, count, spread, up):
        """RatGround.Dirt."""
        for _ in range(count):
            dx = self.rng.uniform(-spread, spread)
            self.spray(x + dx - 4, y - 8, 8, 6, 0, dx * 0.05 + self.rng.uniform(-0.6, 0.6), -self.rng.uniform(0.4, 1.0) * up, float_=False, life=30,
                       scale=self.rng.uniform(0.9, 1.4))

    def gore(self, name, x, y, vx, vy, life=150):
        self.pieces.append(Piece(sheet(RF + "Gores/" + name) or sheet(DG + "Gores/" + name), x, y, vx, vy, self.rng, life))

    def bar_at(self, x, y, share):
        night.bar(self, x, y, share)


def field():
    return cached("field", lambda: night.grass(COLUMNS, HILLS))


class Tape:
    """A recording: its ticks, in the field's own px (x from its left end, y from its floor), and what each creature's own clocks say."""

    def __init__(self, name, args):
        self.rows = [json.loads(line) for line in open(os.path.join(args.trace, "trace_%s.jsonl" % name), encoding="utf-8")]
        for r in self.rows:
            dx, dy = r["left"], r["floor"]
            r["n"] = [n for n in r["n"] if n["k"] != "MagicalSnail"]              # a newer world has one of its own, at home far off
            r["p"][0] -= dx
            r["p"][1] -= dy
            for q in r["n"] + r["q"]:
                q["x"] -= dx
                q["y"] -= dy
                if "at" in q:
                    q["at"] = [q["at"][0] - dx, q["at"][1] - dy]
                if "volley" in q:
                    q["volley"][0] -= dx
                    q["volley"][1] -= dy
                if q["k"] == "RatCheeseSlice":
                    q["a"][2] -= dx
                    q["a"][3] -= dy
            if "aim" in r:
                r["aim"][0] -= dx
                r["aim"][1] -= dy
            for g in r["g"]:
                g[0] -= dx
                g[1] -= dy
            if "gun" in r:
                for k in (2, 6, 8):
                    r["gun"][k] -= dx
                    r["gun"][k + 1] -= dy
        self.walks, self.stride = {}, 0.0
        self.run, self.air, self.echo, self.spin = 0.0, 0, [], {}

    def index(self, note):
        return next(k for k, r in enumerate(self.rows) if r.get("note") == note)

    def clocks(self, row):
        """What the clients count for themselves: the px walked."""
        for n in row["n"]:
            key = (n["i"], n["k"])
            if n["vy"] == 0:
                self.walks[key] = self.walks.get(key, 0.0) + abs(n["vx"])
            if n["k"] == "RatKing":                                      # RatKing.Feet
                self.air = self.air + 1 if n["up"] else 0
                if not n["up"] and PH[int(n["a"][0])] == "Stalk":
                    self.run = (self.run + abs(n["vx"])) % K["RunCycle"]
            if n["k"] == "RatChariot":                                   # RatChariot.Shoot: the barrels' turn
                turn, speed = self.spin.get(key, (0.0, 0.0))
                speed = max(0.0, min(1.0, speed + (1 / RATS["RatChariot"]["SpinUpTicks"] if n["a"][2] > 0 else -0.02)))
                self.spin[key] = (turn + speed * 0.7, speed)
        self.stride += abs(row["p"][2]) * 1.3


# ================================================================================================
# the player: vanilla's frames; the gun as TheShitgunLayer and the composite arm draw it
# ================================================================================================
def draw_player(scene, row, tape):
    x, y, vx, vy, face = row["p"]
    light = scene.light
    sx, sy = scene.at(x, y)
    frame = 5 if abs(vy) > 0.01 else 0 if abs(vx) < 0.3 else 6 + int(tape.stride / 8) % 14
    if "gun" not in row:
        img = cached(("run", frame, light), lambda: shade(ap.compose(*polished(), frame, [0] * 20), light))
        blit(scene.img, img if face == 1 else ImageOps.mirror(img), snap(sx) - 20, snap(sy) + 2 - 58)
        if "aim" in row:
            ax, ay = scene.at(*row["aim"][:2])
            cx, cy = sx, sy - 24
            a = math.atan2(ay - cy, ax - cx)
            gun = shade(vanilla("Item_533"), light)
            left = math.cos(a) < 0
            turned(scene.img, ImageOps.flip(gun) if left else gun, (8, gun.height // 2), (int(cx + math.cos(a) * 4), int(cy + math.sin(a) * 4)), a)
        return
    t, upright, hx, hy, gun_frame, second = row["gun"][:6]
    head, body, legs = polished()
    lift = ap.HEADGEAR_OFFSET[frame] - 2
    mirror = face == -1
    img = Image.new("RGBA", (160, 180))
    ox, oy = 60, 60
    for layer, dy in ((ap.strip_frame(legs, frame), 0), (ap.cell(body, 0, 0), lift), (ap.cell(body, 1, 1), lift), (ap.stand_in_head(0), 0), (ap.strip_frame(head, frame), 0)):
        img.alpha_composite(layer, (ox, oy + dy))
    if mirror:
        img = ImageOps.mirror(img)
        ox = img.width - ox - 40
    kick = kick_of(t)
    row_of = 2 if kick > 0.45 else 1                              # CompositeArmStretchAmount: Quarter, ThreeQuarters
    top = snap(sy) + 2 - 56
    pivot = (20 - 5 * face, 28)
    if second and G["OpenAt"] < t < G["CloseAt"]:                  # the other hand brings the shells (UseItemFrame)
        early = t < G["LoadAt"] - 6
        back = shade(ap.cell(body, 8, 2 if early else 1), light)
        back_pivot = (20 + 6 * face, 28)
        turned(scene.img, ImageOps.mirror(back) if mirror else back, back_pivot, (snap(sx) - 20 + back_pivot[0], top + back_pivot[1] + lift),
               upright - math.pi / 2 + face * (0.9 if early else 0.35))
    blit(scene.img, shade(img, light), snap(sx) - 20 - ox, top - oy)
    cw, ch = int(G["CellWidth"]), int(G["CellHeight"])
    gun = shade(sheet(RF + "Weapons/TheShitgun_Held").crop((0, gun_frame * (ch + 2), cw, gun_frame * (ch + 2) + ch)), tuple(min(255, int(v * 1.25)) for v in light))
    if mirror:
        gun = ImageOps.mirror(gun)
    back_px = kick_px(t)
    px, py = scene.at(hx - math.cos(upright) * back_px, hy - math.sin(upright) * back_px)
    turned(scene.img, gun, (cw - G["GripX"] if mirror else G["GripX"], G["GripY"]), (int(px), int(py)), upright - (math.pi if mirror else 0.0))
    arm = shade(ap.cell(body, 7, row_of), light)
    turned(scene.img, ImageOps.mirror(arm) if mirror else arm, pivot, (snap(sx) - 20 + pivot[0], top + pivot[1] + lift), upright - math.pi / 2)
    shoulder = shade(ap.cell(body, 0, 1), light)
    blit(scene.img, ImageOps.mirror(shoulder) if mirror else shoulder, snap(sx) - 20, top + lift)


def kick_of(t):
    if t < G["KickPeak"]:
        return 1 - (1 - t / G["KickPeak"]) ** 3
    if t < G["KickEnd"]:
        q = (t - G["KickPeak"]) / (G["KickEnd"] - G["KickPeak"])
        return 1 - q * q * (3 - 2 * q)
    return 0.0


def kick_px(t):
    if t < G["KickPeak"]:
        return G["KickBack"] * t / G["KickPeak"]
    return G["KickBack"] * (1 - (t - G["KickPeak"]) / (G["KickEnd"] - G["KickPeak"])) if t < G["KickEnd"] else 0.0


def blast(scene, x, y, wx, wy):
    """TheShitgun.Blast."""
    scene.bursts.append(Flick(RF + "Weapons/ShitgunFlash", x + wx * 16, y + wy * 16, G["FlashCell"], G["FlashFrames"]))
    for k in range(9):
        a, s = scene.rng.uniform(-0.5, 0.5), scene.rng.uniform(1.5, 6)
        c, n = math.cos(a), math.sin(a)
        scene.spray(x - 5, y - 5, 10, 10, (STINK, 322, 31)[k % 3], (wx * c - wy * n) * s, (wx * n + wy * c) * s, float_=k % 3 != 1, life=26, scale=1.1)


# ================================================================================================
# the rats: PickRatFrame, GaitFrame, Buried; the chariot's three things (RatChariot.PreDraw)
# ================================================================================================
def rat_frame(n, tape):
    r, k = RATS[n["k"]], n["k"]
    state, t = int(n["a"][0]), int(n["a"][1])
    walked = tape.walks.get((n["i"], k), 0.0)

    def gait():
        first, count = (int(r["Run"]), int(r["RunFrames"])) if "Run" in r else (int(r["Walk"]), int(r["WalkFrames"]))
        if abs(n["vx"]) > 0.2 or n["vy"]:
            return first + int(walked % r["Cycle"] * count / r["Cycle"]) % count
        return int(r["Idle"]) + (n["tick"] // 9) % int(r["IdleFrames"])
    if k == "RatChariot":
        if state != r["FleeState"] and n["a"][3]:
            return int(r["Turn"]) + (0 if n["a"][3] > 0 else 1)
        return gait() if n["vy"] == 0 else int(r["Air"]) + (0 if n["vy"] < 0 else 1)
    if state == r["FleeState"]:
        return gait()
    if k == "RabiesRonnie":
        if state == 1:
            return int(r["Crouch"]) + (0 if t < r["CrouchTicks"] // 2 else 1)
        return int(r["Leap"]) + (0 if n["vy"] < 1 else 1) if state == 2 else gait()
    if k == "PlagueRat":
        if state == 1:
            return int(r["Windup"]) + (0 if t <= 6 else 1 if t <= 13 else 2)
        if state == 2:
            return int(r["Throw"]) + (0 if t < r["ReleaseTick"] else 1 if t <= 10 else 2)
        return gait() if n["vy"] == 0 else int(r["Air"])
    if state == 1:
        return int(r["Dig"]) + (0 if t <= 5 else 1 if t <= 9 else 2 + t // 3 % 2)
    if state == 4:
        return int(r["Burst"]) + (t // 3 % 2 if n["vy"] < -1.5 else 2 if n["vy"] < 2.5 else 3)
    return gait() if n["vy"] == 0 else int(r["Burst"]) + 3


def crown_over(scene, n):
    """EliteVisuals: the rank's crown over its head."""
    if n["r"] <= 0:
        return
    src = cached(("crown", n["r"]), lambda: sheet("Content/Elites/EliteCrowns").crop((0, (n["r"] - 1) * 20, 26, n["r"] * 20)))
    x, y = scene.at(n["x"], n["y"] - n["h"][1] - 12 + math.sin(n["tick"] / 120 * math.tau + n["i"]) * 3)
    blit(scene.img, src, int(x) - 13, int(y) - 20)


def draw_rat(scene, n, tape):
    k, r = n["k"], RATS[n["k"]]
    state, t = int(n["a"][0]), int(n["a"][1])
    fleeing = state == r["FleeState"]
    if k == "RatTunneler" and state in (2, 3) and not fleeing:
        return
    light = tuple(min(255, int(v * 1.12)) for v in scene.light)
    if k == "RatChariot":
        draw_chariot(scene, n, tape, light)
    else:
        ch, buried = int(r["CellHeight"]), 0
        if fleeing:
            buried = int(max(0, min(1, n["s"] / r["FleeDigTicks"])) * ch) & ~1
        elif k == "RatTunneler" and state == 1:
            buried = int(max(0, min(1, (t - r["DigTicks"] * 0.4) / (r["DigTicks"] * 0.6))) * ch) & ~1
        frame = rat_frame(n, tape)
        sx, sy = scene.at(n["x"], n["y"])
        sink = SINK[k][frame]
        cell = (frame, int(r["Columns"]), int(r["CellWidth"]), ch, int(r["OriginX"]), int(r["OriginY"]), snap(sx), snap(sy) + sink, n["d"] == 1, buried)
        for plane, lit in (("_Far", tuple(int(v * 0.88) for v in light)), ("", light), ("_Near", light), ("_Glow", None)):
            grid(scene.img, RF + "NPCs/" + k + plane, *cell, light=lit, sink=sink)
    crown_over(scene, n)
    if n["l"] < n["m"]:
        scene.bar_at(n["x"], n["y"] + 8, n["l"] / n["m"])


def draw_chariot(scene, n, tape, light):
    r = RATS["RatChariot"]
    I = lambda name: int(r[name])                                                # noqa: E731, E741
    side, aim, pull_drop, cart_drop = n["gun"]
    frame, m, flip = rat_frame(n, tape), -1 if n["d"] == 1 else 1, n["d"] == 1
    sink = SINK["RatChariot"][frame]
    sx, sy = scene.at(n["x"], n["y"])
    rolled = tape.walks.get((n["i"], n["k"]), 0.0)
    bounce = -2 if n["vy"] == 0 and abs(n["vx"]) > 3 and int(rolled / 30) % 2 else 0
    px, py = snap(sx + I("PullerX") * m), snap(sy + pull_drop + sink)
    cx, cy = snap(sx + I("CartX") * m), snap(sy + cart_drop + I("CartSink") + bounce)
    cart = (I("CartColumns"), I("CartCellWidth"), I("CartCellHeight"), I("CartOriginX"), I("CartOriginY"), cx, cy, flip)
    rat = (frame, I("Columns"), I("CellWidth"), I("CellHeight"), I("OriginX"), I("OriginY"), px, py, flip)
    grid(scene.img, RF + "NPCs/RatChariot_CartBack", n["tick"] // 6 % I("CartFrames"), *cart, light=light, whole=True)
    turn = tape.spin.get((n["i"], n["k"]), (0, 0))[0]
    cell = max(0, min(I("Aims") - 1, round((aim - I("AimMin")) / I("AimStep"))))
    grid(scene.img, RF + "NPCs/RatChariot_Gunner", int(turn) % I("Spins") * I("Aims") + cell, I("Aims"), I("GunnerCellWidth"), I("GunnerCellHeight"), I("GunnerOriginX"), I("GunnerOriginY"),
         cx + I("PivotX") * m, cy + I("PivotY"), side == 1, light=light, whole=True)
    grid(scene.img, RF + "NPCs/RatChariot_Far", *rat, light=tuple(int(v * 0.88) for v in light), sink=sink)
    grid(scene.img, RF + "NPCs/RatChariot", *rat, light=light, sink=sink)
    a, b = (px + I("ShaftRatX") * m, py + I("ShaftRatY")), (cx + I("ShaftCartX") * m, cy + I("ShaftCartY"))
    if a[0] > b[0]:
        a, b = b, a
    for q in range(0, max(1, int(b[0] - a[0])), 4):
        y = round((a[1] + (b[1] - a[1]) * q / max(1, b[0] - a[0])) / 2) * 2
        for dy, rgb in ((-2, (40, 21, 14)), (0, (180, 116, 60)), (2, (110, 60, 30)), (4, (40, 21, 14))):
            dots(scene.img, a[0] + q, y + dy, 4, 2, tuple(int(c * v / 255) for c, v in zip(rgb, light)), 1.0)
    grid(scene.img, RF + "NPCs/RatChariot_CartFront", (-int(math.floor(rolled / r["WheelStep"]))) % I("CartFrames"), *cart, light=light, whole=True)
    grid(scene.img, RF + "NPCs/RatChariot_Near", *rat, light=light, sink=sink)
    fired = int(n["a"][2]) - I("SpinUpTicks")
    if n["a"][2] > 0 and fired >= 0 and fired % I("ShotEvery") < 2:                # its light on the muzzle
        mx, my = cx + I("PivotX") * m + CT["MuzzleX"][cell] * -side, cy + I("PivotY") + CT["MuzzleY"][cell]
        for w, h, rgb in ((14, 6, (255, 120, 48)), (6, 14, (255, 120, 48)), (8, 8, (255, 214, 90)), (4, 4, (255, 250, 222))):
            dots(scene.img, mx - w // 2, my - h // 2, w, h, rgb, 0.9)


def rat_effects(scene, n):
    k, state, t = n["k"], int(n["a"][0]), int(n["a"][1])
    r = RATS[k]
    if state == r["FleeState"] and n["s"] > 0:
        scene.dirt(n["x"], n["y"], 2, 16, 3)
    if k == "RatTunneler":
        if state == 1:
            scene.dirt(n["x"] + n["d"] * 14, n["y"], 2, 14, 4.5)
        elif state == 2 and t % 2 == 0:
            scene.dirt(n["x"], field().ground(n["x"]), 2, 8, 3)
        elif state == 3:
            scene.dirt(n["x"], n["y"], 1 + t // 14, 10 + t * 0.35, 3 + t * 0.08)
        elif state == 4 and t == 1:
            scene.dirt(n["x"], n["y"], 14, 20, 7)
    if k == "RabiesRonnie" and scene.rng.random() < 1 / 7:
        scene.spray(n["x"] - n["d"] * r["MouthX"] - 3, n["y"] + r["MouthY"] - 3, 6, 4, 16, n["vx"] * 0.3, 0.8, float_=False, life=18, scale=0.8)
    if k == "RatChariot":
        m = -n["d"]
        if n["tick"] % 7 == 0:
            scene.spray(n["x"] + (r["CartX"] + r["StackX"]) * m - 4, n["y"] + r["StackY"] - 6, 8, 6, 31, n["vx"] * 0.2, -scene.rng.uniform(0.6, 1.4), life=30, scale=1.1)
        if n["vy"] == 0 and abs(n["vx"]) > 2.5 and scene.rng.random() < 0.33:
            scene.dirt(n["x"] + r["CartX"] * m, n["y"], 1, 8, 1.8)
        if n["a"][3] > 0 and scene.rng.random() < 0.5:
            scene.dirt(n["x"] + (r["PullerX"] - 16) * m, n["y"], 2, 12, 2.4)


# ================================================================================================
# the king: RatKing.Visuals.cs
# ================================================================================================
def dots(img, x, y, w, h, rgb, a):
    if a > 0:
        q = Image.new("RGBA", (w, h), rgb + (int(255 * min(1, a)),))
        img.alpha_composite(q, (int(x), int(y))) if 0 <= x < img.width - w and 0 <= y < img.height - h else None


F = {k: int(K[k]) for k in ("Idle Run Skid Crouch Rise Flip Fall Land Draw Aim AimUp AimDown Fire Twirl Stow Toss Gape Gulp Shock Whistle Hover Cast Heave Dive Burst Preen Swear "
                            "Hurt Tumble Down Carried").split()}
STORM, FALLS = 2, 2 + int(K["StormBursts"]) * 2


def volley_of(n):
    """LaneVolley: the way, the way to its right, the lanes, the muzzle and how far they fan."""
    x, y, angle, gap, before, spread = n["volley"]
    way, right = (math.cos(angle), math.sin(angle)), (-math.sin(angle), math.cos(angle))
    player, shot = abs(way[1]) * 20 + abs(way[0]) * 42, LANES["ShotSize"] * (abs(way[0]) + abs(way[1]))
    pitch, half = player * LANES["Bait"] + shot, (player + LANES["SafeMargin"] + shot) / 2
    lanes = [gap - half - (before - 1 - k) * pitch if k < before else gap + half + (k - before) * pitch for k in range(5)]
    return (x, y), way, right, lanes, spread, gap, player


def fan(along, spread):
    t = max(0.0, min(1.0, along / max(1.0, spread)))
    return t * t * (3 - 2 * t)


def ring_open(n, k):
    a = math.tau * k / LANES["Slices"]
    return any(abs((a - m + math.pi) % math.tau - math.pi) < LANES["GapHalf"] for m in n["ring"])


def flip_frame(n, air, back=False):
    if air < 5:
        return F["Rise"] + (0 if air < 3 else 1)
    k, turns = (air - 5) // 2, int(K["FlipFrames"])
    if k >= turns * 2 or k >= turns and n["vy"] > 8 and k % turns < 2:
        return F["Fall"] + air // 4 % 2
    k %= turns
    return F["Flip"] + ((turns - k) % turns if back else k)


def king_frame(n, tape):
    s, t = PH[int(n["a"][0])], int(n["a"][1])
    step, sub = int(n["a"][2]), int(n["a"][3])
    ground = not n["up"]
    air = tape.air
    if s == "Intro":
        if t < K["IntroLandTick"] and not (ground and t > K["IntroRumble"] + 12):
            up = t - int(K["IntroRumble"])
            return F["Burst"] + (0 if up < 3 else 1) if up < 5 else flip_frame(n, up)
        if t < K["IntroLandTick"] + 4:
            return F["Land"]
        if t < K["IntroPreenTick"]:
            return F["Preen"]
        if t < K["IntroSwearTick"]:
            return F["Preen"] + 1 + seq((7, 10, K["IntroPreen"] - 17), t - K["IntroPreenTick"])
        return F["Swear"] + int(t - K["IntroSwearTick"]) // 6 % 4
    if s == "Burrow":
        if step == 0:
            return F["Dive"] + (0 if sub < 4 else 1 if sub < 8 else 2 if sub < 12 else 3)
        if step == 1:
            return F["Dive"] + 3 + sub // 3 % 2
        if step == 4:
            return F["Burst"] + (0 if sub < 3 else 1) if sub < 5 else flip_frame(n, sub)
        return F["Land"] + seq((3, 3, 4), sub) if step == 5 else F["Dive"] + 3
    if s == "Gun":
        if step == 0:
            return F["Draw"] + (0 if sub < 7 else 1) if ground else flip_frame(n, air, True) if air < 27 else F["Draw"] + 1
        if step in (1, 3):
            _, way, _, _, _, _, _ = volley_of(n)
            down = math.degrees(math.atan2(way[1], way[0] * n["d"]))
            return (F["AimUp"] if down < -28 else F["AimDown"] if down > 22 else F["Aim"]) + sub // 7 % 2
        if step in (2, 4):
            return F["Fire"] + (0 if sub < 4 else 1 if sub < 8 else 2)
        return F["Twirl"] + sub // 3 % 4 if sub < K["TwirlTicks"] - 10 else F["Stow"]
    if s == "Snack":
        return (F["Toss"] + seq(KL["TossLens"], sub) if step == 0 else F["Gape"] + sub // 7 % 4 if step == 1 else F["Gulp"] + seq((8, 14, 12, K["GulpTicks"] - 34), sub) if step == 2
                else F["Shock"] + seq((10, 14, K["ShockTicks"] - 24), sub))
    if s == "Court":
        return F["Whistle"] + seq((9, 23, K["CourtTicks"] - 32), t)
    if s == "Storm":
        if step == 0:
            return F["Crouch"] + (0 if sub < 5 else 1)
        if step == 1 and sub < 12:
            return F["Rise"] + (0 if sub < 7 else 1)
        if step == FALLS:
            return F["Fall"] + sub // 4 % 2
        if step > FALLS:
            return F["Land"] + seq((3, 3, 4), sub)
        return F["Hover"] + n["tick"] // 5 % 6 if step == 1 or step % 2 == 0 else F["Cast"] + (0 if sub < 4 else 1)
    if s == "Wheel":
        return F["Heave"] + seq(KL["HeaveLens"], sub)
    if s == "Rally":
        return F["Swear"] + t // 6 % 4 if t < K["SwearTicks"] else F["Whistle"] + seq((6, 20, K["RallyTicks"] - K["SwearTicks"] - 26), t - K["SwearTicks"])
    if s == "Leave":
        return F["Dive"] + (0 if t < 5 else 1 if t < 9 else 2 if t < 13 else 3 + t // 3 % 2)
    if s == "Dying":
        if t < 4:
            return F["Hurt"] + t // 2 % 2
        if t < K["DeathDownTick"]:
            return F["Tumble"] + int((t - 4) * 15 // (K["DeathFlight"] - 4)) % 12
        if t < K["DeathCarryTick"]:
            d = t - K["DeathDownTick"]
            return F["Down"] + (0 if d < 6 else 2 if d % 15 < 4 else 1)
        return F["Carried"] + t // 6 % 2
    if not ground:
        return flip_frame(n, air) if n["vault"] else F["Rise"] + (0 if air < 5 else 1) if n["vy"] < 0 else F["Fall"] + air // 4 % 2
    vx = abs(n["vx"])
    if n["vx"] * n["d"] < -1:
        return F["Skid"] + (0 if vx > 3.6 else 1)
    return F["Run"] + int(tape.run * 8 / K["RunCycle"]) % 8 if vx > 1 else F["Idle"] + n["tick"] // 8 % 6


def airborne(f):
    return F["Rise"] <= f < F["Land"] or F["Hover"] <= f < F["Heave"] or F["Dive"] <= f < F["Preen"] or F["Tumble"] <= f < F["Down"]


def king_hidden(n):
    s, t = PH[int(n["a"][0])], n["a"][1]
    return s == "Intro" and t < K["IntroRumble"] or s == "Burrow" and int(n["a"][2]) in (2, 3)


def king_buried(n):
    s, t, sub = PH[int(n["a"][0])], n["a"][1], n["a"][3]
    under = 0.0
    if s == "Burrow" and int(n["a"][2]) == 1:
        under = sub / K["SinkTicks"]
    elif s == "Leave":
        under = (t - 12) / (K["LeaveTicks"] - 12)
    elif s == "Dying" and t >= K["DeathCarryTick"]:
        under = (t - K["DeathCarryTick"] - 12) / (K["DeathCarry"] - 12) * 0.62
    return int(max(0, min(1, under)) * (K["OriginY"] - 6)) & ~1


def draw_king(scene, n, tape):
    s, t, step, sub = PH[int(n["a"][0])], n["a"][1], int(n["a"][2]), n["a"][3]
    light = tuple(min(255, int(v * 1.12)) for v in scene.light)
    if s == "Dying" and t >= K["DeathGoneTick"]:
        last_rat(scene, n, light)
        return
    if king_hidden(n):
        return
    frame = king_frame(n, tape)
    buried, sink = king_buried(n), SINK["RatKing"][frame]
    whole = airborne(frame) and not buried
    sx, sy = scene.at(n["x"], n["y"])
    if s == "Storm" and STORM <= step < FALLS:
        sy += math.sin(n["tick"] * 0.09) * 4
    x, y, flip = snap(sx), snap(sy) + sink, n["d"] == 1
    cell = (int(K["Columns"]), int(K["CellWidth"]), int(K["CellHeight"]), int(K["OriginX"]), int(K["OriginY"]))
    for k in range(3, -1, -1):                                       # DrawEchoes
        if k < len(tape.echo) and tape.echo[k] and math.dist(tape.echo[k][:2], (n["x"], n["y"])) >= 8:
            ex, ey, ef = tape.echo[k]
            es = SINK["RatKing"][ef]
            px, py = scene.at(ex, ey)
            grid(scene.img, RF + "Boss/RatKing", ef, *cell, snap(px), snap(py) + es, flip, 0, (136, 104, 190), es, alpha=0.42 - k * 0.09, whole=airborne(ef))
    if s == "Dying" and t >= K["DeathDownTick"]:
        carriers(scene, n, light, False)
    for plane, lit in (("_Far", tuple(int(v * 0.88) for v in light)), ("", light), ("_Near", light)):
        grid(scene.img, RF + "Boss/RatKing" + plane, frame, *cell, x, y, flip, buried, lit, sink, whole=whole)
    if s == "Gun" and 1 <= step <= 4:
        (mx, my), way, right, lanes, spread, gap, _ = volley_of(n)
        down = math.degrees(math.atan2(way[1], way[0] * n["d"]))
        cell_ = max(0, min(int(K["Aims"]) - 1, round((down - K["AimMin"]) / K["AimStep"])))
        ride = KT["RideX"][frame] * (-1 if flip else 1)
        grid(scene.img, RF + "Boss/RatKing_Gun", cell_, int(K["GunColumns"]), int(K["GunCellWidth"]), int(K["GunCellHeight"]), int(K["GunOriginX"]), int(K["GunOriginY"]),
             x + ride, y + KT["RideY"][frame], flip, 0, light, whole=True)
        if step in (1, 3):                                           # DrawLanes
            k = min(1, sub / K["AimTicks"])
            rgb = (255, 120, 48) if k > 0.72 else (255, 214, 90)
            shown, run = 760 * min(1, k * 5), sub * 5 % 16
            for lane in lanes:
                along = 10 + run
                while along < shown:
                    side = lane * fan(along, spread)
                    px, py = scene.at(mx + way[0] * along + right[0] * side, my + way[1] * along + right[1] * side)
                    dots(scene.img, snap(px) - 2, snap(py) - 2, 4, 4, rgb, (0.55 + 0.45 * min(1, k * 3)) * (1 - along / 760 * 0.55))
                    along += 16
    elif s == "Storm" and STORM <= step < FALLS and step % 2 == 0:   # DrawRing
        k, grown = min(1, sub / K["ChannelTicks"]), min(1, sub / 12)
        rgb = (255, 120, 48) if k > 0.76 else (255, 214, 90)
        run, shown = sub * 3 % 18, V["RayFrom"] + 440 * min(1, k * 4)
        radius = K["RingRadius"] * (0.5 + 0.5 * grown) - ((k - 0.8) * 40 if k > 0.8 else 0)
        mid = n["y"] - K["BodyHeight"] / 2
        for j in range(int(LANES["Slices"])):
            if ring_open(n, j):
                continue
            a = math.tau * j / LANES["Slices"]
            along = V["RayFrom"] + run
            while along < shown:
                px, py = scene.at(n["x"] + math.cos(a) * along, mid + math.sin(a) * along)
                dots(scene.img, snap(px) - 1, snap(py) - 1, 4, 4, rgb, (0.45 + 0.4 * k) * (1 - (along - V["RayFrom"]) / 440 * 0.75))
                along += 18
            px, py = scene.at(n["x"] + math.cos(a) * radius, mid + math.sin(a) * radius)
            strip(scene.img, RF + "Boss/RatCheeseWedge", heading(math.cos(a), math.sin(a), int(K["WedgeHeadings"])), 36, 36, 2, px, py, light=(236, 236, 236), alpha=grown)
    elif s == "Intro" and K["IntroLandTick"] + 4 <= t < K["IntroPreenTick"]:                    # DrawFallingCrown
        off = K["IntroLandTick"] + 4
        length, q = K["IntroPreenTick"] - off, t - off
        cy = n["y"] + K["CrownY"] - 0.42 * length * 0.5 * q + 0.5 * 0.42 * q * q
        loose(scene, n["x"] - n["d"] * K["CrownX"], cy, n["d"] * math.tau * q / length, light)
    if s == "Intro" and t >= K["IntroSwearTick"] or s == "Rally" and t < K["SwearTicks"]:       # DrawBubble
        src = cached(("bubble", int(t) // 8 % 4, flip), lambda: (lambda c: c if flip else ImageOps.mirror(c))(sheet("Content/Secrets/RatThief/RatThief_Bubble").crop((0, int(t) // 8 % 4 * 28, 40, int(t) // 8 % 4 * 28 + 26))))
        blit(scene.img, src, snap(sx + (12 if flip else -52)), snap(sy - 124))
    if s == "Dying":
        if t > 1 and scene.crown:
            loose(scene, scene.crown[0], scene.crown[1], scene.crown[4], light)
        if t >= K["DeathDownTick"]:
            carriers(scene, n, light, True)


def loose(scene, x, y, turn, light):
    sx, sy = scene.at(x, y)
    n = int(K["CrownTurns"])
    strip(scene.img, RF + "Boss/RatKing_Crown", round(turn / math.tau * n) % n, int(K["CrownCell"]), int(K["CrownCell"]), 2, sx, sy, light=tuple(min(255, int(v * 1.3)) for v in light))


def tiny(scene, x, y, coat, step, under, left, light):
    w, h = int(K["TinyWidth"]), int(K["TinyHeight"])
    visible = h - under
    if visible <= 0:
        return
    f = step % int(K["TinyFrames"])
    src = shade(sheet(RF + "Boss/RatKing_Court").crop((coat * (w + 2), f * (h + 2), coat * (w + 2) + w, f * (h + 2) + visible)), light)
    sx, sy = scene.at(x - w / 2, y + 2 - visible)
    blit(scene.img, src if left else ImageOps.mirror(src), snap(sx), snap(sy))


def carriers(scene, n, light, front):
    """DrawCarriers."""
    t = n["a"][1] - K["DeathDownTick"]
    for k in range(9):
        if (k % 2 == 0) != front:
            continue
        side = 1 if k % 4 < 2 else -1
        place, start = -34 + k * 8.5, side * (340 + k * 53 % 170)
        run = max(0, min(1, (t - k * 2) / (K["DeathDown"] - 10 - k)))
        x, late = start + (place - start) * run, n["a"][1] - K["DeathCarryTick"]
        under = 0 if late < 12 else int(max(0, min(1, (late - 22) / (K["DeathCarry"] - 24))) * K["TinyHeight"]) & ~1
        hop = (k + int(n["a"][1] / 5)) % 3 * 2 if run >= 1 else 0
        tiny(scene, n["x"] + x, n["y"] - hop, k % 3, int(n["a"][1] / 3 + k if run >= 1 else x / 9), under, k % 2 == 0 if run >= 1 else side > 0, light)


def last_rat(scene, n, light):
    """DrawLastRat."""
    if not scene.crown:
        return
    pick, dig = 18, 34
    t = n["a"][1] - K["DeathGoneTick"]
    cx, cy = scene.crown[:2]
    side = 1 if cx >= n["x"] else -1
    x = side * 210 * (1 - t / pick) if t < pick else -side * max(0, min(1, (t - pick - 5) / (dig - pick - 5))) * 74
    under = 0 if t < dig else int(max(0, min(1, (t - dig) / (K["DeathCrown"] - dig - 2))) * (K["TinyHeight"] + 30)) & ~1
    lift = 0 if t < pick else min(1, (t - pick) / 5) * 12
    tiny(scene, cx + x, cy + CROWN_BOX, 0, int(x / 9), min(under, int(K["TinyHeight"])), side > 0, light)
    c = int(K["CrownCell"])
    ride = 0 if t < pick else x
    ax, ay = scene.at(cx + ride - c / 2, cy - lift + under - c / 2)
    ground = scene.at(0, cy + CROWN_BOX)[1]
    visible = max(0, min(c, int(ground - snap(ay)) + 2 & ~1))
    if visible:
        blit(scene.img, shade(sheet(RF + "Boss/RatKing_Crown").crop((0, 0, c, visible)), tuple(min(255, int(v * 1.3)) for v in light)), snap(ax), snap(ay))


CROWN_BOX = 12                                                 # RatKing.Visuals: half of CrownBox
CROWN = []                                                     # where it has rolled to (the last shot looks there)


def crown_tick(scene, n):
    """LooseCrown: its own flight, on this field's ground."""
    x, y, vx, vy, turn = scene.crown
    vy = min(vy + 0.32, 12)
    floor = field().ground(x)
    if y + CROWN_BOX + vy >= floor:
        y = floor - CROWN_BOX
        vy = -vy * 0.42 if vy > 1.4 else 0.0
        vx *= 0.72
    else:
        y += vy
    x += vx
    speed = abs(vx) + abs(vy)
    if speed > 0.8:
        turn += (1 if vx >= 0 else -1) * (0.12 + speed * 0.022)
    else:
        turn += (round(turn / math.tau) * math.tau - turn) * 0.25
    scene.crown = [x, y, vx, vy, turn]
    CROWN[:] = [x]


def king_effects(scene, n, prev, tape):
    s, t, step, sub = PH[int(n["a"][0])], int(n["a"][1]), int(n["a"][2]), int(n["a"][3])
    ps, pstep = (PH[int(prev["a"][0])], int(prev["a"][2])) if prev else (None, None)
    fresh = s != ps or step != pstep
    x, y = n["x"], n["y"]
    if n["tick"] % 3 == 0:                                           # the echoes' ring buffer
        fast = n["vx"] ** 2 + n["vy"] ** 2 > 5.5 ** 2 and not king_hidden(n) and s != "Dying"
        tape.echo = ([(x, y, king_frame(n, tape)) if fast else None] + tape.echo)[:4]

    def erupt():
        scene.shake = max(scene.shake, 8)
        scene.dirt(x, y, 28, 34, 9)
    if prev and not king_hidden(n) and s != "Dying":
        if prev["up"] == 0 and n["up"] and n["vy"] < -4:
            scene.dirt(x, y, 6, 18, 2.6)
        elif prev["up"] and not n["up"] and s != "Intro":
            scene.dirt(x, y, 8, 22, 2.4)
        if s == "Stalk" and not n["up"] and n["vx"] * n["d"] < -1 and n["tick"] % 2 == 0:
            scene.dirt(x + math.copysign(14, n["vx"]), y, 2, 8, 2.4)
    if s == "Intro":
        if t < K["IntroRumble"]:
            scene.shake = max(scene.shake, 1 + t * 0.06)
            scene.dirt(x, y, 1 + t // 9, 10 + t * 0.5, 3 + t * 0.09)
        if t == K["IntroRumble"]:
            erupt()
        if t == K["IntroLandTick"]:
            scene.shake = 5
            scene.dirt(x, y, 14, 34, 3.5)
        if t == K["IntroPreenTick"]:
            gold(scene, n, 7)
        if t == K["IntroSwearTick"]:
            scene.shake = 5
    elif s == "Gun":
        if step in (2, 4) and fresh:
            (mx, my), way = volley_of(n)[:2]
            blast(scene, mx, my, *way)
            scene.shake = max(scene.shake, 4)
        if step == 5 and sub == 6:
            for k in range(2):
                scene.gore("Shitgun_GoreShell", x + n["d"] * 17, y - 29 - k * 5, -n["d"] * (2.2 + k * 0.7), -4 - k * 0.6, 90)
    elif s == "Burrow":
        if step == 1:
            scene.dirt(x, y, 3, 22, 5.5)
        elif step == 2:
            scene.dirt(x, y, 3, 14, 4.5)
        elif step == 3:
            scene.shake = max(scene.shake, 1.5 + sub * 0.08)
            scene.dirt(n["at"][0], n["at"][1], 2 + sub // 7, 14 + sub * 0.6, 3.5 + sub * 0.14)
        elif step == 4 and fresh:
            erupt()
    elif s == "Snack":
        if step == 2 and fresh:
            scene.burst(x, y - 58, 14, 3, (153,), 24)
        if step == 2 and sub == K["HealTick"]:
            for _ in range(16):
                scene.spray(x - 20, y - 62, 40, 62, 271, scene.rng.uniform(-1, 1), -scene.rng.uniform(1, 2.6), life=34, scale=1.2)
        if step <= 1 and scene.rng.random() < 0.33:
            scene.spray(x - 27, y - 66, 54, 70, 246, 0, -0.6, life=20, scale=0.9)
    elif s == "Storm" and STORM <= step < FALLS:
        if step % 2 == 0 and scene.rng.random() < 0.5:
            gold(scene, n, 1)
        if step % 2 and fresh:
            scene.shake = max(scene.shake, 3)
            scene.burst(x, y - 31, 10, 4, (153,), 22)
    elif s == "Rally" and t == K["ChariotTick"]:
        scene.shake = 5
    elif s == "Dying":
        if t == 1:
            scene.crown = [x - n["d"] * K["CrownX"], y + K["CrownY"], n["d"] * 1.2, -9.4, 0.0]
            scene.shake = 6
        elif scene.crown:
            crown_tick(scene, n)
        if t == K["DeathDownTick"]:
            scene.shake = 7
            scene.dirt(x, y, 18, 34, 3.5)
        if K["DeathCarryTick"] + 10 <= t < K["DeathGoneTick"]:
            scene.dirt(x, y, 4, 30, 5)
        if t == K["DeathGoneTick"]:
            scene.shake = 4
            scene.dirt(x, y, 20, 30, 7)
        if t >= K["DeathGoneTick"] + 34 and scene.crown:
            scene.dirt(scene.crown[0] - (1 if scene.crown[0] >= x else -1) * 74, scene.crown[1] + CROWN_BOX, 2, 12, 4)


def gold(scene, n, count):
    scene.spray(n["x"] - n["d"] * K["CrownX"] - 16, n["y"] + K["CrownY"] - 8, 32, 14, 246, 0, -0.3, life=22) if count == 1 else [gold(scene, n, 1) for _ in range(count)]


def draw_cheese(scene, n):
    """RatCheeseSlice, RatCheeseWheel."""
    sx, sy = scene.at(n["x"], n["y"] - n["h"][1] / 2)
    age, turns = n["a"][1], int(K["WheelTurns"])
    lit = tuple(min(255, int(v * 1.6)) for v in scene.light)
    if n["k"] == "RatCheeseSlice":
        u = max(0, min(1, (age - S["RiseTicks"]) / S["FallTicks"]))
        strip(scene.img, RF + "Boss/RatCheeseSlice", int(age / (2 if age < S["RiseTicks"] else 5)) % turns, 40, 40, 2, sx, sy, light=lit)
        if u > 0 and int(age * (0.12 + u * 0.32) / math.pi) % 2:
            strip(scene.img, RF + "Boss/RatCheeseSlice", int(age / 5) % turns, 40, 40, 2, sx, sy, light=(255, 190, 140), alpha=0.5)
    else:
        n.setdefault("rolled", 0)
        strip(scene.img, RF + "Boss/RatCheeseWheel", int(round(scene.rolled / (math.pi * 44) * turns)) % turns, 44, 44, 2, sx, sy, light=lit)
    if n["l"] < n["m"]:
        scene.bar_at(n["x"], n["y"] + 8, n["l"] / n["m"])


# ================================================================================================
# the shots
# ================================================================================================
def draw_shot(scene, q):
    k = q["k"]
    x, y = scene.at(q["x"], q["y"])
    lit = tuple(min(255, int(v * 1.35)) for v in scene.light)
    bright = tuple(min(255, int(v * 1.6)) for v in scene.light)
    if k in ("RatDropping", "RatKingDropping", "RatKingClod"):
        if k == "RatDropping" and (110 - q["left"]) * math.hypot(q["vx"], q["vy"]) < q["a"][0]:
            return
        c = int(G["DroppingCell"])
        strip(scene.img, RF + "Weapons/RatDropping", heading(q["vx"], q["vy"], int(G["DroppingHeadings"])), c, c, 2, x, y, light=lit)
    elif k == "RatFlask":
        turn = int(q["o"][0] / 5) % 8
        strip(scene.img, RF + "Projectiles/RatFlask", turn if q["vx"] >= 0 else (8 - turn) % 8, 28, 28, 2, x, y, light=lit)
    elif k == "RatGas":
        age = 240 - q["left"]
        frame = age * 3 // 18 if age < 18 else 3 + (age - 18) // 9 % 4 if q["left"] > 24 else 7 if q["left"] > 12 else 8
        strip(scene.img, RF + "Projectiles/RatGas", frame, 88, 60, 2, x, y, q["i"] % 2 == 1, lit, 0.62)
    elif k == "RatCheeseWedge":
        for j in (3, 2, 1):
            strip(scene.img, RF + "Boss/RatCheeseWedge", heading(q["vx"], q["vy"], int(K["WedgeHeadings"])), 36, 36, 2, x - q["vx"] * j, y - q["vy"] * j, light=bright, alpha=0.34 - j * 0.08)
        strip(scene.img, RF + "Boss/RatCheeseWedge", heading(q["vx"], q["vy"], int(K["WedgeHeadings"])), 36, 36, 2, x, y, light=bright)
    elif k == "RatBullet":
        strip(scene.img, RF + "Projectiles/RatBullet", heading(q["vx"], q["vy"], 16), 18, 18, 2, x, y, light=bright)
    elif k == "P_14":                                                 # the stand-in's bullets
        s = math.hypot(q["vx"], q["vy"]) or 1
        for j in range(5):
            dots(scene.img, snap(x - q["vx"] / s * j * 4), snap(y - q["vy"] / s * j * 4), 2, 2, (255, 226, 140) if j < 2 else (214, 150, 70), 1 - j * 0.16)


def shot_ended(scene, q):
    k, x, y = q["k"], q["x"] + q["vx"], q["y"] + q["vy"]
    if k in ("RatDropping", "RatKingDropping", "RatKingClod"):
        scene.bursts.append(Flick(RF + "Weapons/DroppingSplat", x, y, G["SplatCell"], G["SplatFrames"], lit=tuple(min(255, int(v * 1.35)) for v in scene.light)))
        scene.burst(x, y, 3, 2, (322,), 20)
    elif k == "RatFlask":
        scene.burst(x, y, 10, 3.5, (13, 46), 26)
    elif k == "RatCheeseWedge":
        scene.burst(x, y, 3, 1.6, (153,), 18)
    elif k == "RatBullet" and q["left"] > 3:
        scene.burst(x, y, 2, 1.5, (213,), 12)


# ================================================================================================
# playing a stretch of a recording
# ================================================================================================
def play(name, tape, stretches, size, texts, args, focus, armed=False, tint=1.0, bars=True, extra=None, hud=False):
    """stretches: (first, last) rows; texts: row -> (title, line); focus(row, king) -> the camera's (x, y) aim, px."""
    w, h, zoom, floor = size
    scene, world = Fever(w, h, zoom, floor, tint), field()
    scene.focus, scene.crown, scene.rolled = 0.0, None, 0.0
    first = True
    king_prev, count, title = None, 0, None
    for a, b in stretches:
        shots, lives, gun_t = {}, {}, None
        for k in range(a, min(b, len(tape.rows))):
            row = tape.rows[k]
            tape.clocks(row)
            count += 1
            king = next((n for n in row["n"] if n["k"] == "RatKing"), None)
            for n in row["n"]:
                n["tick"] = k
            scene.focus = row["p"][0]
            # effects from what changed since the last tick
            now = {(q["i"], q["k"]): q for q in row["q"]}
            for key, q in shots.items():
                if key not in now or now[key]["left"] > q["left"]:
                    shot_ended(scene, q)
            shots = now
            for q in row["q"]:
                if q["k"] in ("RatFlask", "RatDropping", "RatKingDropping", "RatKingClod") and scene.rng.random() < 0.2:
                    scene.spray(q["x"] - 5, q["y"] - 5, 10, 10, 46 if q["k"] == "RatFlask" else STINK, q["vx"] * 0.1, q["vy"] * 0.1, life=18, scale=0.9)
            seen = {}
            for n in row["n"]:
                key = (n["i"], n["k"])
                seen[key] = n
                old = lives.get(key)
                if n["k"] == "RatCheeseWheel":
                    scene.rolled += n["vx"] * 1.2 + (2 if n["vx"] >= 0 else -2)
                    if scene.rng.random() < 0.33:
                        scene.burst(n["x"], n["y"] - 18, 1, 0.8, (153,), 16)
                if old and n["l"] > old["l"]:                            # NPC.HealEffect
                    scene.number(n["x"], n["y"] - n["h"][1] - 12, int(n["l"] - old["l"]), (100, 255, 100))
                if old and n["l"] < old["l"] and n["l"] > 0 and old["l"] - n["l"] > 12:      # the fever's own 6 a tick aren't shown
                    if n["k"] != "RatKing":
                        scene.number(n["x"] + scene.rng.uniform(-14, 14), n["y"] - n["h"][1] - 14, int(old["l"] - n["l"]))
                    scene.burst(n["x"], n["y"] - 30, 4, 3, (153,) if "Cheese" in n["k"] else (5,), 24)
                if n["k"] in RATS:
                    rat_effects(scene, n)
            for key, old in lives.items():
                if key not in seen and old["l"] < old["m"] and old["k"] in RATS and int(old["a"][0]) != 9:
                    rat_death(scene, old)
                elif key not in seen and old["k"].startswith("NPC_") and old["l"] < old["m"]:
                    scene.burst(old["x"], old["y"] - 24, 18, 4.5, (5,), 34)
                elif key not in seen and old["k"] in ("RatCheeseSlice", "RatCheeseWheel") and (old["k"] == "RatCheeseWheel" or old["a"][1] < S["RiseTicks"] + S["FallTicks"] - 2):
                    scene.burst(old["x"], old["y"] - 18, 24, 5.5, (153,), 30)
                    scene.shake = max(scene.shake, 3)
            lives = seen
            if king:
                king_effects(scene, king, king_prev, tape)
            king_prev = king
            if "gun" in row:
                g = row["gun"]
                if gun_t is None or g[0] < gun_t:
                    aim = g[1]
                    blast(scene, g[6], g[7], math.cos(aim), math.sin(aim))
                    scene.shake = max(scene.shake, 2)
                if g[5] and gun_t is not None and gun_t < G["OpenAt"] <= g[0]:
                    for j in range(2):
                        scene.gore("Shitgun_GoreShell", g[8], g[9], -row["p"][4] * (1.6 + j * 0.9), -3.2 - j * 0.7, 80)
                gun_t = g[0]
            else:
                gun_t = None
            scene.effects(world)
            fx, fy = focus(row, king)
            goal = (fx - w / 2, fy)
            if first:
                scene.cam = [goal[0], goal[1]]
                first = False
            scene.cam[0] += (goal[0] - scene.cam[0]) * 0.09
            scene.cam[1] += (goal[1] - scene.cam[1]) * 0.09
            scene.cam[0] = max(0, min(COLUMNS * 16 - w, scene.cam[0]))
            for at, text in texts:
                if at == k:
                    title = text
            if count % TPF:
                continue
            scene.start(world)
            for q in scene.pieces:
                q.draw(scene)
            for g in row["g"]:
                gx, gy = scene.at(g[0], g[1] + math.sin(k * 0.08) * 2)
                item = sheet(RF + "Weapons/TheShitgun")
                blit(scene.img, item, snap(gx - item.width / 2), snap(gy - item.height / 2))
            for n in row["n"]:
                if n["k"] in RATS:
                    draw_rat(scene, n, tape)
                elif n["k"].startswith("NPC_"):
                    draw_vanilla(scene, n, tape)
            if king:
                draw_king(scene, king, tape)
            for n in row["n"]:
                if n["k"] in ("RatCheeseSlice", "RatCheeseWheel"):
                    draw_cheese(scene, n)
            draw_player(scene, row, tape)
            for q in row["q"]:
                draw_shot(scene, q)
            for q in scene.bursts:
                q.draw(scene)
            scene.draw_effects()
            if title:
                scene.label(12, 10, title[0], (236, 214, 112), "huge")
                for j, line in enumerate(title[1:]):
                    scene.label(12, 40 + j * 20, line)
            if hud:
                progress_bar(scene, row["ev"])
            if extra:
                extra(scene, row, k, king)
            scene.push()
    scene.save(name)


def rat_death(scene, n):
    scene.burst(n["x"], n["y"] - 26, 16, 3.5, (5, 5, 5, 46), 30)
    pieces = {"RabiesRonnie": ("RabiesRonnie_GoreHead", "RabiesRonnie_GoreBody"), "RatChariot": ("RatChariot_GoreHead", "RatChariot_GoreWheel", "RatChariot_GoreGun", "RatChariot_GoreGunner"),
              "PlagueRat": ("PlagueRat_GoreMask", "PlagueRat_GoreHat"), "RatTunneler": ("RatTunneler_GoreHead", "RatTunneler_GoreDrill")}[n["k"]]
    push = 1 if n["vx"] >= 0 else -1
    for j, p in enumerate(pieces + ("RatFever_GoreTail",)):
        scene.gore(p, n["x"] + scene.rng.uniform(-10, 10), n["y"] - (44 if j == 0 else 24), -push * scene.rng.uniform(1, 3), -scene.rng.uniform(1.5, 4), 110)


def draw_vanilla(scene, n, tape):
    kind = {"NPC_104": 16, "NPC_78": 16}.get(n["k"])
    if not kind:
        return
    sh = vanilla(n["k"])
    h = sh.height // kind
    walked = tape.walks.get((n["i"], n["k"]), 0.0)
    frame = 1 if n["vy"] else (2 if n["k"] == "NPC_104" else 2) + int(walked / 7) % (kind - 2)
    lit = scene.light if not n.get("f") else (scene.light[0], int(scene.light[1] * 0.9), int(scene.light[2] * 0.62))
    src = cached((n["k"], frame, n["d"], lit), lambda: (lambda c: ImageOps.mirror(c) if n["d"] == 1 else c)(shade(sh.crop((0, frame * h, sh.width, (frame + 1) * h)), lit)))
    sx, sy = scene.at(n["x"], n["y"])
    blit(scene.img, src, snap(sx) - sh.width // 2, snap(sy) + 4 - h)
    if n["l"] < n["m"]:
        scene.bar_at(n["x"], n["y"] + 8, n["l"] / n["m"])


def life_bar(scene, king):
    """The boss's life, as his bar shows it (its frame left out)."""
    w, x0, y0 = 200, scene.w // 2 - 100, scene.h - 16
    d = ImageDraw.Draw(scene.img)
    d.rectangle([x0 - 2, y0 - 2, x0 + w + 1, y0 + 7], fill=(40, 24, 12, 255), outline=(184, 138, 51, 255))
    share = king["l"] / king["m"]
    d.rectangle([x0, y0, x0 + max(1, int(w * share)) - 1, y0 + 5], fill=(243, 175, 47, 255))
    d.rectangle([x0, y0, x0 + max(1, int(w * share)) - 1, y0 + 1], fill=(255, 233, 126, 255))
    scene.label((x0 + w + 8) * scene.zoom, (y0 - 4) * scene.zoom, "%d%%" % round(share * 100))


def progress_bar(scene, ev):
    """InvasionProgressBar, at the corner of the picture."""
    if not ev[0]:
        return
    img, W2, H2 = scene.img, scene.w, scene.h
    d = ImageDraw.Draw(img)
    x0, y0 = W2 - 112, H2 - 26
    d.rectangle([x0, y0, x0 + 103, y0 + 21], fill=(50, 51, 118, 255), outline=(24, 26, 60, 255))
    share = ev[3] / 100
    d.rectangle([x0 + 9, y0 + 15, x0 + 94, y0 + 18], fill=(8, 8, 12, 255))
    if share > 0:
        d.rectangle([x0 + 9, y0 + 15, x0 + 9 + max(1, int(85 * share)), y0 + 18], fill=(255, 241, 51, 255))
    d.rectangle([x0, y0 - 22, x0 + 103, y0 - 3], fill=(61, 52, 22, 255), outline=(30, 26, 12, 255))
    icon = cached("icon", lambda: sheet(RF + "RatFeverIcon").resize((16, 16), Image.NEAREST))
    blit(img, icon, x0 + 6, y0 - 20)
    z = scene.zoom
    scene.label((x0 + 28) * z, (y0 - 20) * z + 2, "Rat Fever", (238, 241, 243), "big")
    scene.label((x0 + 16) * z, (y0 + 1) * z + 2, "Cleared %d%%" % int(ev[3]))


# ================================================================================================
# the scenes
# ================================================================================================
def scene_event(args):
    tape = Tape("event", args)
    say = {"RabiesRonnie": ("Rabies Ronnie", "cowers, then leaps; the bite gives the fever"), "RatChariot": ("Rat Chariot", "the strongest: drives, turns and shoots without stopping"),
           "PlagueRat": ("Plague Rat", "his gas burns you and heals the other rats"), "RatTunneler": ("Rat Tunneler", "the ground shakes, then the drill comes up")}
    texts, seen, last = [(20, ("Rat Fever", "1 night in 3 after a mechanical boss, once the rat thief is caught"))], set(), 0
    for k, r in enumerate(tape.rows):
        for n in r["n"]:
            near = abs(n["x"] - r["p"][0]) < 230
            if n["k"] in say and n["k"] not in seen and near and k > last + 70:
                seen.add(n["k"])
                last = k
                texts.append((k, say[n["k"]]))
    print("event: shown", texts)
    x0 = tape.rows[0]["p"][0]
    play("event-rat-fever", tape, [(20, 610)], (540, 280, 2, 236), texts, args, lambda r, k: (x0 * 0.4 + r["p"][0] * 0.6 + 14, 0), hud=True)


def unarmed(tape):
    """The stand-in only watches in this one."""
    for row in tape.rows:
        row.pop("aim", None)


def scene_chariot(args):
    tape = Tape("chariot", args)
    unarmed(tape)
    x0 = tape.rows[0]["p"][0]
    first = next(k for k, r in enumerate(tape.rows) if r["n"] and abs(r["n"][0]["x"] - x0) < 420)
    play("npcs-rat-chariot", tape, [(first, first + 420)], (600, 220, 2, 176), [(first, ("Rat Chariot", "it never stops to shoot, and the gunner aims badly (11 degrees either way)"))], args,
         lambda r, k: (x0 * 0.35 + (r["n"][0]["x"] if r["n"] else x0) * 0.65, 0))


def scene_gas(args):
    tape = Tape("gas", args)
    unarmed(tape)
    burst = next(k for k, r in enumerate(tape.rows) for q in r["q"] if q["k"] == "RatGas")
    x0 = tape.rows[0]["p"][0] + 130
    play("npcs-plague-gas", tape, [(max(0, burst - 70), burst + 250)], (480, 210, 2, 170), [(max(0, burst - 70), ("Plague Rat", "36 life every half second for each hurt rat in the gas"))], args, lambda r, k: (x0, 0))


def both(row, king, low=0.0):
    """Between the player and the king, never losing the player."""
    x, y = row["p"][0], 0.0
    if king:
        x = (x + king["x"]) / 2
        y = min(0.0, (min(king["y"], row["p"][1]) + 40) * 0.36)
    return x, y + low


def fight(scene, row, k, king):
    if king:
        life_bar(scene, king)


def scene_intro(args):
    tape = Tape("king", args)
    run = tape.index("RunBefore")

    def focus(row, king):
        return (king["x"], -20.0) if king and PH[int(king["a"][0])] == "Intro" else both(row, king)

    def card(scene, row, k, king):
        if king and PH[int(king["a"][0])] == "Intro" and king["a"][1] > K["IntroSwearTick"] + 4:
            for j, (s, rgb, font) in enumerate((("The Rat King", (255, 199, 90), "huge"), ("His Filthiness", (195, 200, 205), "big"))):
                f = getattr(scene, font)
                scene.label(scene.w * scene.zoom / 2 - ImageDraw.Draw(scene.img).textlength(s, font=f) / 2, 60 + j * 30, s, rgb, font)
    texts = [(0, ("The horde is done", "the bar stops at 99% and he digs himself up")), (run, ("He never stands still", "he gallops past you, skids round and somersaults over your head"))]
    play("boss-rat-king-intro", tape, [(0, run + 250)], (540, 300, 2, 254), texts, args, focus, extra=card)


def scene_gun_burrow(args):
    tape = Tape("king", args)
    gun, burrow = tape.index("Gun"), tape.index("Burrow")
    second = next(k for k in range(gun, len(tape.rows)) if int(tape.rows[k]["n"][0]["a"][2]) == 3 and PH[int(tape.rows[k]["n"][0]["a"][0])] == "Gun")
    texts = [(gun, ("Double Barrel", "0.45 s of dotted lanes: three gaps too small for you, one that fits")), (second, ("... and again, another pattern", "0.45 s of dotted lanes: three gaps too small for you, one that fits")),
             (burrow, ("Burrow", "faster than before: 2.4 s from the dive to the landing"))]
    play("boss-rat-king-gun-burrow", tape, [(gun - 16, gun + 170), (burrow - 14, burrow + 160)], (560, 310, 2, 264), texts, args, both, extra=fight)


def scene_storm_wheel(args):
    tape = Tape("king", args)
    storm, wheel = tape.index("Storm"), tape.index("Wheel")
    texts = [(storm, ("Cheese Storm", "0.65 s of dotted lines, three gaps; three times, never the same gaps")), (wheel, ("Cheese Wheel", "it flies after you, slowly; shoot it down or it bursts on you"))]
    play("boss-rat-king-storm-wheel", tape, [(storm - 4, storm + 212), (wheel - 6, wheel + 236)], (560, 400, 2, 352), texts, args, lambda r, k: (both(r, k)[0], both(r, k)[1] * 0.45), extra=fight)


def scene_snack(args):
    tape = Tape("king", args)
    eaten, shot = tape.index("SnackEaten"), tape.index("SnackShot")
    over = next(k for k in range(shot, len(tape.rows)) if int(tape.rows[k]["n"][0]["a"][2]) == 3 and PH[int(tape.rows[k]["n"][0]["a"][0])] == "Snack")
    texts = [(eaten, ("Royal Snack", "2 s for the slice to fall; he takes half damage meanwhile")), (eaten + 150, ("Eaten: 25% of his life back", "2 s for the slice to fall; he takes half damage meanwhile")),
             (shot, ("Royal Snack", "shoot the slice, not the king")), (over, ("Shot down: he goes hungry", "shoot the slice, not the king"))]
    play("boss-rat-king-snack", tape, [(eaten - 6, eaten + 206), (shot - 6, over + 52)], (540, 400, 2, 352), texts, args, lambda r, k: (both(r, k)[0], -20), extra=fight)


def scene_half(args):
    tape = Tape("king", args)
    court, rally = tape.index("Court"), tape.index("Rally")
    texts = [(court, ("Court", "two random rats, bronze elites")), (rally, ("Half his life gone", "two silver Rat Chariots, once, even if he heals"))]
    play("boss-rat-king-half-life", tape, [(court - 6, court + 100), (rally - 6, rally + 330)], (600, 270, 2, 226), texts, args, both, extra=fight)


def scene_death(args):
    tape = Tape("king", args)
    d = tape.index("Death")
    texts = [(d - 20, ("The end of the Rat Fever", "his own little rats carry him off")), (d + int(K["DeathGoneTick"]), ("The King: done", "100%, the quest is complete, and it never comes back"))]

    def focus(row, king):
        if king and not (PH[int(king["a"][0])] == "Dying" and king["a"][1] >= K["DeathGoneTick"]):
            scene_death.x = king["x"]
            return king["x"], 0.0
        return (scene_death.x + CROWN[0]) / 2 if CROWN else scene_death.x, 0.0
    scene_death.x = 0
    play("boss-rat-king-death", tape, [(d - 20, d + 300)], (460, 270, 2, 224), texts, args, focus)


def scene_gun(args):
    tape = Tape("gun", args)
    texts = [(10, ("The Shitgun", "32 ranged damage, 7 droppings a barrel, any bullet", "two blasts, then the reload"))]
    x0 = tape.rows[0]["p"][0]
    play("artifact-the-shitgun", tape, [(10, 490)], (500, 240, 2, 200), texts, args, lambda r, k: (x0 + 170, 0), tint=0.0)


# ---- the Beat-Boxer, in his dungeon ---------------------------------------------------------------------------------------------------
class Dungeon(Fever):
    def __init__(self, w, h, zoom, floor):
        super().__init__(w, h, zoom, floor, 0.0)
        self.light = (176, 176, 196)

    def recolour(self):
        self.sky = self.clear

    def start(self, world):
        self.img = Image.new("RGBA", (self.w, self.h), (10, 12, 22, 255))
        jolt = snap(self.shake * (1 if len(self.frames) % 2 else -1))
        self.origin = (-snap(self.cam[0]), self.floor - snap(self.cam[1]) + jolt)
        wall = cached("wall", lambda: shade(vanilla("Wall_7"), (88, 90, 122)))
        brick = cached("brick", lambda: shade(vanilla("Tiles_41"), (150, 152, 184)))
        for c in range(int(self.cam[0]) // 16 - 1, int(self.cam[0] + self.w) // 16 + 2):
            v = (c * 7) % 3
            for r in range(-14, 6):
                x, y = self.origin[0] + c * 16, self.origin[1] + r * 16
                if r < 0 and r > -14:
                    blit(self.img, wall.crop((36 + 36 * ((c + r) % 3) + 8, 36 + 8, 36 + 36 * ((c + r) % 3) + 24, 36 + 24)), x, y)
                elif r == 0:
                    blit(self.img, brick.crop((18 + 18 * v, 0, 34 + 18 * v, 16)), x, y)
                else:
                    blit(self.img, brick.crop((18 + 18 * ((c + r) % 3), 18, 34 + 18 * ((c + r) % 3), 34)), x, y)


def boxer_frame(n, tape):
    s, t = int(n["a"][0]), int(n["a"][1])
    ends = (5, 8, 13, 16, int(B["WindupTicks"]))
    if s == 1:
        k = 0
        while k < 4 and t > ends[k]:
            k += 1
        return int(B["Windup"]) + k
    if s == 2:
        d = B["SecondPunchDelay"]
        if t < d:
            return int(B["PunchNear"]) + (0 if t < 3 else 1 if t < 7 else 2)
        return int(B["PunchFar"]) + (0 if t < d + 2 else 1 if t < B["Lifetime"] else 2)
    if s == 3:
        return int(B["Recover"]) + max(0, min(int(B["RecoverFrames"]) - 1, int(t * B["RecoverFrames"] // B["RecoverTicks"])))
    if n["vy"]:
        return int(B["Air"]) + (0 if n["vy"] < -2 else 1 if n["vy"] < 2 else 2)
    if abs(n["vx"]) > 0.15:
        walked = tape.walks.get((n["i"], n["k"]), 0.0)
        return int(B["Walk"]) + int(walked % B["WalkCycle"] * 8 / B["WalkCycle"]) % 8
    return int(B["Idle"]) + t // 9 % 4


def scene_boxer(args):
    tape = Tape("boxer", args)
    scene, world = Dungeon(420, 210, 2, 172), World([0] * COLUMNS, "Tiles_2")
    start = next(k for k, r in enumerate(tape.rows) for n in r["n"] if n["k"] == "BeatBoxer" and int(n["a"][0]) == 1) - 90
    prev, first = {}, True
    for k in range(max(0, start), min(len(tape.rows), start + 560)):
        row = tape.rows[k]
        tape.clocks(row)
        n = next((q for q in row["n"] if q["k"] == "BeatBoxer"), None)
        if n:
            n["tick"] = k
            t = int(n["a"][1]) - 1
            f = boxer_frame(n, tape)
            if int(n["a"][0]) == 1 and 0 <= t < B["WindupTicks"] and t % B["BeatTicks"] == 0:
                scene.bursts.append(Flick(DG + "NPCs/BeatRing", n["x"] - n["d"] * B["SpeakerX"], n["y"] + B["SpeakerY"], 56, 5))
                for _ in range(2):
                    scene.spray(n["x"] - n["d"] * BT["PipeX"][f] - 4, n["y"] + BT["PipeY"][f] - 6, 8, 4, 31, scene.rng.uniform(-0.4, 0.4), scene.rng.uniform(-2.2, -1.2), life=26, scale=1.1)
        elif prev:
            scene.shake = 4
            scene.burst(prev["x"], prev["y"] - 30, 18, 4, (6, 31), 30)
            for j, g in enumerate(("Head", "Chest", "Glove", "Glove", "Boot", "Boot")):
                scene.gore("BeatBoxer_Gore" + g, prev["x"] + scene.rng.uniform(-10, 10), prev["y"] - 52 + j * 8, scene.rng.uniform(-3, 3), -scene.rng.uniform(2, 5), 140)
        prev = n
        scene.effects(world)
        x = (row["p"][0] + (n["x"] if n else row["p"][0])) / 2
        goal = x - scene.w / 2
        scene.cam[0] = goal if first else scene.cam[0] + (goal - scene.cam[0]) * 0.07
        first = False
        if (k - start) % TPF:
            continue
        scene.start(world)
        for q in scene.pieces:
            q.draw(scene)
        row["p"][1] = min(row["p"][1], 0)
        if n:
            f = boxer_frame(n, tape)
            sx, sy = scene.at(n["x"], n["y"])
            sink = SINK["BeatBoxer"][f]
            cell = (f, int(B["Columns"]), int(B["CellWidth"]), int(B["CellHeight"]), int(B["OriginX"]), int(B["OriginY"]), snap(sx), snap(sy) + sink, n["d"] == 1)
            punches = [q for q in row["q"] if q["k"] == "SpringPunch"]
            for plane, lit in (("_Far", tuple(int(v * 0.88) for v in scene.light)), ("", scene.light), ("_Near", scene.light), ("_Glow", None)):
                grid(scene.img, DG + "NPCs/BeatBoxer" + plane, *cell, light=lit, sink=sink)
            for q in punches:
                arm = "Far" if q["a"][1] == 1 else "Near"
                lit = tuple(int(v * 0.88) for v in scene.light) if arm == "Far" else scene.light
                way = 1 if n["d"] == 1 else -1
                shx, shy = scene.at(n["x"] - n["d"] * BT[arm + "SocketX"][f], n["y"] + BT[arm + "SocketY"][f])
                fx, fy = scene.at(q["x"], q["y"])
                length, coil = abs(fx - shx) - 14, shade(sheet(DG + "Projectiles/SpringPunch_Spring"), lit)
                for j in range(int(max(0, length) // 8) + 1):
                    w = 8 if (j + 1) * 8 <= length else int(length - j * 8)
                    if w > 0:
                        src = coil.crop((0, 0, w, 10))
                        blit(scene.img, ImageOps.mirror(src) if way == 1 else src, int(shx + j * 8 if way == 1 else shx - j * 8 - w), int(shy - 5))
                fist = shade(sheet(DG + "Projectiles/SpringPunch"), lit)
                blit(scene.img, ImageOps.mirror(fist) if way == 1 else fist, int(fx - 14), int(fy - 12))
            if n["l"] < n["m"]:
                scene.bar_at(n["x"], n["y"] + 8, n["l"] / n["m"])
        draw_player(scene, row, tape)
        for q in scene.bursts:
            q.draw(scene)
        scene.draw_effects()
        scene.label(12, 10, "Beat-Boxer", (236, 214, 112), "huge")
        scene.label(12, 40, "three beats of the speaker in its chest, then the one-two")
        scene.push()
    scene.save("dungeon-beat-boxer")


# ================================================================================================
# the sheets
# ================================================================================================
def frame_cells(path, r, planes=("_Far", "", "_Near", "_Glow")):
    cw, ch, cols = int(r["CellWidth"]), int(r["CellHeight"]), int(r["Columns"])
    out = []
    for f in range(int(r["Frames"])):
        img = Image.new("RGBA", (cw, ch))
        for p in planes:
            sh = sheet(path + p)
            if sh:
                x, y = f % cols * (cw + 2), f // cols * (ch + 2)
                img.alpha_composite(sh.crop((x, y, x + cw, y + ch)))
        out.append(img)
    return out


def rows_of(path, cw, ch, count, cols=1, gap=2):
    sh = sheet(path)
    return [sh.crop((c * (cw + gap), k * (ch + gap), c * (cw + gap) + cw, k * (ch + gap) + ch)) for c in range(cols) for k in range(count)]


def poster(name, groups, width, args):
    """Named rows of cells on a dark ground, wrapped at `width` px, over the light half of the same picture's sky colour."""
    from PIL import ImageFont
    font, big = ImageFont.truetype(base.FONT, 15), ImageFont.truetype(base.FONT, 22)
    out, y = Image.new("RGB", (width, 6000), (46, 50, 62)), 12
    d = ImageDraw.Draw(out)
    for title, cells in groups:
        d.text((14, y), title, fill=(236, 214, 112), font=big if not cells else font)
        y += 32 if not cells else 22
        x, tall = 14, 0
        for c in cells:
            if x + c.width > width - 10:
                x, y, tall = 14, y + tall + 8, 0
            out.paste(c.convert("RGB"), (x, y), c.split()[3])
            x += c.width + 6
            tall = max(tall, c.height)
        y += tall + (14 if cells else 0)
    path = "%s/%s_%s.png" % (args.out, base.DATE, name)
    out.crop((0, 0, width, y)).save(path, optimize=True)
    print(path, (width, y))


def chariot_whole(k, aim, side):
    """The chariot put together, for the sheet."""
    r = RATS["RatChariot"]
    img = Image.new("RGBA", (220, 116))

    class Still:
        light, rng = (255, 255, 255), random.Random(1)

        def at(self, x, y):
            return x + 104, y + 112
    still = Still()
    still.img = img
    n = {"i": 0, "k": "RatChariot", "x": 0, "y": 0, "vx": -5.0, "vy": 0, "d": -1, "a": [0, 0, 0, 0], "tick": k * 6, "gun": (side, aim, 0, 0)}

    class Reel:
        rows, walks, spin = [{"t": 0}], {(0, "RatChariot"): k * r["Cycle"] / 8 + 0.1}, {(0, "RatChariot"): (k, 0)}
    draw_chariot(still, n, Reel, (255, 255, 255))
    return img


def scene_frames(args):
    groups = [("Rat Fever: the horde", [])]
    names = {"RabiesRonnie": "Rabies Ronnie", "PlagueRat": "Plague Rat", "RatTunneler": "Rat Tunneler"}
    groups.append(("Rat Chariot, put together: the gallop, the gun at any angle, backwards too", [chariot_whole(k, a, s) for k, a, s in
                                                                                       ((0, -5, -1), (1, -30, -1), (2, -60, -1), (3, 10, -1), (4, 25, -1), (5, -10, 1), (6, -40, 1), (7, 0, 1))]))
    groups.append(("Its war rat", frame_cells(RF + "NPCs/RatChariot", RATS["RatChariot"])))
    for k, label in names.items():
        groups.append((label, frame_cells(RF + "NPCs/" + k, RATS[k])))
    gores = [sheet(RF + "Gores/" + g) for g in ("RabiesRonnie_GoreHead", "RabiesRonnie_GoreBody", "RatChariot_GoreHead", "RatChariot_GoreWheel", "RatChariot_GoreGun", "RatChariot_GoreGunner",
                                                "PlagueRat_GoreMask", "PlagueRat_GoreHat", "RatTunneler_GoreHead", "RatTunneler_GoreDrill", "RatFever_GoreTail")]
    groups += [("Flask, gas, gatling rounds", rows_of(RF + "Projectiles/RatFlask", 28, 28, 8) + rows_of(RF + "Projectiles/RatGas", 88, 60, 9) + rows_of(RF + "Projectiles/RatBullet", 18, 18, 16)),
               ("Pieces, banners, icons", gores + [sheet("Content/Banners/Items/%sBanner" % k) for k in RATS] + [sheet(RF + "RatFeverIcon"), sheet(RF + "TheKingIcon"), sheet(RF + "Buffs/BubonicPlague")]),
               ("The Shitgun: in the hand, its droppings, the splat, the flash", [sheet(RF + "Weapons/TheShitgun")] + rows_of(RF + "Weapons/TheShitgun_Held", 64, 46, 5)
                + rows_of(RF + "Weapons/RatDropping", 18, 18, 16) + rows_of(RF + "Weapons/DroppingSplat", 36, 36, 5) + rows_of(RF + "Weapons/ShitgunFlash", 60, 60, 6) + [sheet(RF + "Gores/Shitgun_GoreShell")])]
    poster("event-rat-fever-frames", groups, 1160, args)
    thief = sheet("Content/Secrets/RatThief/RatThief").crop((0, 0, 48, 40))
    thief = ImageOps.mirror(thief).resize((96, 80), Image.NEAREST)
    cells = frame_cells(RF + "Boss/RatKing", K)
    guns = rows_of(RF + "Boss/RatKing_Gun", int(K["GunCellWidth"]), int(K["GunCellHeight"]), 3, 5)
    groups = [("The Rat King", []), ("The rat thief (shown at twice his size: the king is 1.7 times) and his king", [thief, cells[0].resize((cells[0].width, cells[0].height), Image.NEAREST)]),
              ("%d frames (while he aims, his arms and the gun are a sheet of their own)" % len(cells), cells), ("The gun at every 10 degrees", guns),
              ("The crown on its own, the slice, the wheel, the sharp slices, his little rats", rows_of(RF + "Boss/RatKing_Crown", int(K["CrownCell"]), int(K["CrownCell"]), 12)
               + rows_of(RF + "Boss/RatCheeseSlice", 40, 40, 16) + rows_of(RF + "Boss/RatCheeseWheel", 44, 44, 16) + rows_of(RF + "Boss/RatCheeseWedge", 36, 36, 16) + rows_of(RF + "Boss/RatKing_Court", 36, 16, 4, 3)),
              ("What he leaves", [sheet(RF + "Gores/RatKing_Gore" + g) for g in ("Crown", "Gun")] + [sheet(RF + "Boss/RatKing_Head_Boss")])]
    poster("boss-rat-king-frames", groups, 1760, args)
    if "BeatBoxer" not in args.also:
        return
    groups = [("Beat-Boxer", []), ("29 frames", frame_cells(DG + "NPCs/BeatBoxer", B)),
              ("Its glove, the beat, the Spring Gloves, its pieces, its banner", [sheet(DG + "Projectiles/SpringPunch")] + rows_of(DG + "NPCs/BeatRing", 56, 56, 5) + [sheet(DG + "Items/SpringGloves")]
               + [sheet(DG + "Gores/BeatBoxer_Gore" + g) for g in ("Head", "Chest", "Glove", "Boot")] + [sheet("Content/Banners/Items/BeatBoxerBanner")])]
    poster("dungeon-beat-boxer-frames", groups, 900, args)


def old_and_new():
    """The generators of 0.68.0 (previous/) and of now, side by side."""
    import importlib
    root = os.path.join(HERE, "..", "..", "art")
    for d in ("bosses/trashtr0m", "templates", "secrets", "secrets/ratfever", "secrets/ratfever/previous"):
        sys.path.insert(0, os.path.join(root, d))
    import chariot
    import make_rat_king_art as king
    import make_rats_art as rats
    import ronnie
    old = {n: importlib.import_module(n + "_0-68-0") for n in ("chariot", "ronnie", "make_rats_art", "make_rat_king_art")}
    return old, dict(chariot=chariot, ronnie=ronnie, make_rats_art=rats, make_rat_king_art=king)


def cell_of(planes, zoom=1, low=None):
    """Stacked planes as an image at 2x, and its ground row (`low`, or its own lowest pixel) and middle column in it."""
    from partkit import bounds, flat, image
    cv = planes if hasattr(planes, "px") else flat(planes)
    low = max(y for _, y in cv.px) if low is None else low
    x0, y0, x1, y1 = bounds([cv])
    im = image(cv, x1 - x0 + 1, y1 - y0 + 1, -x0, -y0)
    return im.resize((im.width * 2 * zoom, im.height * 2 * zoom), Image.NEAREST), (low - y0 + 1) * 2 * zoom, -x0 * 2 * zoom


def scene_size(args):
    """Every rat before and after beside a player, all on one floor."""
    from PIL import ImageFont
    old, new = old_and_new()
    head, small, big = (ImageFont.truetype(base.FONT, n) for n in (24, 15, 18))
    z = 2
    man = ap.compose(*polished(), 0, [0] * 20)
    man = man.resize((man.width * z, man.height * z), Image.NEAREST)

    def rows():
        for m in (old, new):
            r = m["make_rats_art"]
            yield (("The Rat King", m["make_rat_king_art"].king(m["make_rat_king_art"].frames()[0])), ("Rabies Ronnie", m["ronnie"].ronnie(m["ronnie"].frames()[6])),
                   ("Plague Rat", r.doctor(r.doctor_frames()[8])), ("Rat Tunneler", r.tunneler(r.tunneler_frames()[8])), ("Rat Chariot", m["chariot"].together(m["chariot"].frames()[0], 0, -10, 1)))
    out = Image.new("RGB", (1310, 586), (46, 50, 62))
    d = ImageDraw.Draw(out)
    d.text((18, 12), "Rat Fever: a bit smaller, and a chariot pulled by a rat", fill=(236, 214, 112), font=head)
    for j, row in enumerate(rows()):
        floor, x = 280 + j * 250, 120
        d.text((18, floor - 200), ("0.68.0", "0.69.0")[j], fill=(236, 214, 112), font=big)
        d.rectangle([0, floor, out.width, floor + 6], fill=(74, 118, 66))
        d.rectangle([0, floor + 7, out.width, floor + 20], fill=(84, 60, 44))
        out.paste(man.convert("RGB"), (x - 90, floor - 56 * z + 2), man.split()[3])
        for name, planes in row:
            im, foot, _ = cell_of(planes, z)
            out.paste(im.convert("RGB"), (x + 20, floor + 2 * z - foot), im.split()[3])
            if j:
                d.text((x + 20 + im.width // 2 - len(name) * 4, floor + 24), name, fill=(200, 206, 216), font=small)
            x += (190, 230, 160, 200, 0)[[r[0] for r in row].index(name)]
    path = "%s/%s_npcs-rat-fever-smaller.png" % (args.out, base.DATE)
    out.save(path, optimize=True)
    print(path, out.size)


def scene_gallop(args):
    """The war rat's gallop before and after: posts in the ground go by at its own speed, so a planted foot must go with them."""
    from PIL import ImageFont
    old, new = old_and_new()
    big, small = ImageFont.truetype(base.FONT, 20), ImageFont.truetype(base.FONT, 14)
    z, w, h, ground = 3, 900, 300, 244
    sets = []
    for m, cycle in ((old, 104), (new, int(RATS["RatChariot"]["Cycle"]))):
        c = m["chariot"]
        fr = c.frames()
        cells = [c.puller(fr[k]) for k in range(8)]
        low = max(y for pl in cells for cv in pl for _, y in cv.px)          # the ground: where the lowest foot of the gallop stands
        sets.append(([cell_of(pl, z, low) for pl in cells], cycle))
    frames = []
    speed = 2.0                                                          # game px a frame of the picture: slowed about three times
    length = 104 * 80 // math.gcd(104, 80)
    for f in range(int(length / speed / 5)):
        img = Image.new("RGB", (w, h), (46, 50, 62))
        d = ImageDraw.Draw(img)
        at = f * speed
        d.rectangle([0, ground, w, ground + 6], fill=(74, 118, 66))
        d.rectangle([0, ground + 7, w, h], fill=(84, 60, 44))
        for q in range(-1, 20):
            x = q * 60 + int(at * z) % 60
            d.rectangle([x, ground + 10, x + 8, ground + 22], fill=(140, 104, 70))
        for j, (cells, cycle) in enumerate(sets):
            im, top, ox = cells[int(at % cycle * 8 / cycle) % 8]
            img.paste(im.convert("RGB"), (210 + j * 430 - ox, ground + 2 * z - top), im.split()[3])
            d.text((60 + j * 440, 14), ("Before", "Now")[j], fill=(236, 214, 112), font=big)
            d.text((60 + j * 440, 40), ("high legs; the feet that touch the ground swing forward", "low and long; planted feet go back with the ground")[j], fill=(214, 220, 228), font=small)
        frames.append(img)
    pal = frames[len(frames) // 2].quantize(128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out = [q.quantize(palette=pal, dither=Image.Dither.NONE) for q in frames]
    path = "%s/%s_npcs-war-rat-gallop.gif" % (args.out, base.DATE)
    out[0].save(path, save_all=True, append_images=out[1:], duration=50, loop=0, optimize=False)
    print(path, len(out), "frames", round(len(out) * 0.05, 1), "s", round(os.path.getsize(path) / 1e6, 2), "MB")
    if args.contacts:
        sheet_ = Image.new("RGB", (w, h * 4))
        for k in range(4):
            sheet_.paste(frames[k * 5], (0, k * h))
        sheet_.save("%s/npcs-war-rat-gallop.png" % args.contacts)


SCENES = {"size": scene_size, "gallop": scene_gallop, "event": scene_event, "chariot": scene_chariot, "gas": scene_gas, "intro": scene_intro, "gun-burrow": scene_gun_burrow, "storm-wheel": scene_storm_wheel, "snack": scene_snack, "half-life": scene_half,
          "death": scene_death, "frames": scene_frames, "shitgun": scene_gun, "boxer": scene_boxer}


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--trace", required=True)
    ap_.add_argument("--vanilla", required=True)
    ap_.add_argument("--only", default=",".join(k for k in SCENES if k not in ("shitgun", "boxer")))
    ap_.add_argument("--also", default="", help="BeatBoxer: the 0.67.0 Beat-Boxer's frame sheet too")
    ap_.add_argument("--out", default="docs/media")
    ap_.add_argument("--contacts")
    args = ap_.parse_args()
    base.ARGS = args
    random.seed(1)
    for name in args.only.split(","):
        SCENES[name](args)


if __name__ == "__main__":
    main()
