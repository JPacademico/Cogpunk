"""D5 proofs for Cogpunk 0.66.0: the secret quest "Shes Mocking You!" (the witch, her pumpkins, her death) and the Elder Wand.
Everything is drawn from the real sheets with the rig data, and moved by the constants parsed out of the C# files; the witch's
choices, her flight, the pumpkins' arcs and the spell's jumps are the C# code's, ported line by line. Run from the repo root:

    python -P tools/sim/update_0_66_0_sim.py --vanilla DIR [--only pass,killed,wand,frames] [--contacts DIR]

--vanilla: vanilla textures exported to PNG with the FNA harness's xnb mode (Tiles_2, Background_9, Moon_0, Star_0..4, Dust, NPC_3,
NPC_104).

Writes docs/media/2026-12-23_*:
    secret-mocking-witch-pass.gif      a pass: she comes in, throws pumpkins (held up first: the warning), laughs when one lands, and
                                       leaves in a puff when her thirty seconds are up (MockingWitch, WitchPumpkin, WitchPumpkinBlast)
    secret-mocking-witch-killed.gif    shot down: her pieces, her puff, and the wand sinking to where it hovers (ElderWand.Update)
    artifact-elder-wand.gif            the wand casting: the flick, the flash, the erratic bolt, the burst, the knockback (ElderBolt)
    secret-mocking-witch-frames.png    every frame of her, the pumpkin, the blast, the puff, the pieces, the wand and its spell

A simulation: a flat night light, one hill, no trees or walls in the way, a player who only runs, numbers after vanilla's defense
rule without its +-15% roll, vanilla's dust without its turning, no netcode.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_65_0_sim as base  # noqa: E402
from update_0_65_0_sim import Scene, World, blit, load, snap, vanilla  # noqa: E402
from update_2026_10_27_sim import TPF, M as MECH, consts  # noqa: E402

SW = "Content/Secrets/Witch/"
base.DATE = DATE = "2026-12-23"
R = consts(SW + "MockingWitchRigData.cs")
W = consts(SW + "MockingWitchRigData.cs", SW + "MockingWitch.cs")
P = consts(SW + "MockingWitchRigData.cs", SW + "WitchPumpkin.cs")
E = consts(SW + "ElderBolt.cs")
EW = consts(SW + "ElderBolt.cs", SW + "ElderWand.cs")
SYSTEM = consts(SW + "MockingWitchSystem.cs")
for table, names in ((W, ("Life", "FlySpeed", "FlightTicks", "LaughTicks", "ReleaseTick", "HoldTicks")), (P, ("Gravity", "Radius", "LifeTicks")),
                     (E, ("StepLength", "KnotEvery", "Sway", "TrailSteps")), (EW, ("Damage", "UseTime", "Flick", "TipReach"))):
    for n in names:
        assert n in table, n


def table_of(path, name):
    import re
    m = re.search(name + r"(?:\s*=|\[\] =)[^{]*\{([^}]*)\}", open(path, encoding="utf-8").read())
    return [x.strip() for x in m.group(1).split(",") if x.strip()]


THROW_ENDS = [int(W["ReleaseTick"]) if x == "ReleaseTick" else int(W["ThrowEnd"]) if x == "ThrowEnd" else int(x) for x in table_of(SW + "MockingWitch.cs", "ThrowFrameEnds")]
STAMPS = [int(x) for x in table_of(SW + "ElderBolt.cs", "StampSizes")]
ROW_ENDS = [float(x.rstrip("f")) for x in table_of(SW + "ElderBolt.cs", "RowEnds")]
SHEET = {n: load(SW + n + ".png") for n in (
    "MockingWitch", "MockingWitch_Far", "MockingWitch_Near", "MockingWitch_Glow", "WitchPumpkin", "WitchPumpkin_Glow", "WitchPumpkinBlast", "WitchPuff",
    "MockingWitchIcon", "ElderWand", "ElderBolt", "ElderBoltStream", "ElderBoltArc", "ElderBolt_Glow", "ElderFlash", "ElderBurst")}
GORES = {n: load(SW + "Gores/MockingWitch_Gore%s.png" % n) for n in ("Hat", "Cape", "Handle", "Brush", "Boot", "Gourd")}
NIGHT = (112, 118, 160)                                     # a flat night light over the ground and the player
PALE = (206, 164, 236)                                      # the quest's chat colour (Witch 6)
ARTIFACT = (190, 220, 126)                                  # ArtifactRarity, half way between its two colours
CACHE = {}


def shade(img, rgb):
    r, g, b, a = img.split()
    lit = [c.point(lambda v, k=k: v * k // 255) for c, k in zip((r, g, b), rgb)]
    return Image.merge("RGBA", (*lit, a))


def cached(key, make):
    if key not in CACHE:
        CACHE[key] = make()
    return CACHE[key]


# ================================================================================================
# the night
# ================================================================================================
class Night(Scene):
    def __init__(self, w, h, zoom, floor, seed=3):
        super().__init__(w, h, zoom, floor)
        rng = random.Random(seed)
        d = ImageDraw.Draw(self.sky)
        bands = 9
        for k in range(bands):
            t = k / (bands - 1)
            d.rectangle([0, h * k // bands, w, h * (k + 1) // bands], fill=tuple(int(a + (b - a) * t) for a, b in zip((13, 15, 38), (44, 52, 96))) + (255,))
        for _ in range(w * h // 3400):
            star = shade(vanilla("Star_%d" % rng.choice((1, 2, 3, 3, 4, 4))), (170, 175, 205))
            blit(self.sky, star, rng.randrange(w), rng.randrange(int(h * 0.75)))
        moon = vanilla("Moon_0").crop((0, 0, 50, 50))
        blit(self.sky, moon, w - 104, 18)
        self.chat = []

    def start(self, world):
        self.img = self.sky.copy()
        back = cached("forest", lambda: shade(vanilla("Background_9"), (40, 48, 82)))
        shift, y = int(self.cam[0] * 0.2) % back.width, int(self.floor - 210 - self.cam[1] * 0.3)
        for k in range(-1, 2):
            blit(self.img, back, k * back.width - shift, y)
        jolt = snap(self.shake * (1 if len(self.frames) % 2 else -1))
        self.origin = (-snap(self.cam[0]), self.floor - snap(self.cam[1]) + jolt)
        ground = cached(id(world), lambda: shade(world.image, NIGHT))
        blit(self.img, ground, self.origin[0], self.origin[1] - World.TOP * 16)

    def draw_effects(self):
        """Vanilla's dust: the ones that glow added, the others over the picture."""
        sheet = vanilla("Dust")
        for x, y, _, _, kind, variant, life, _, scale in self.dust:
            fx, fy = kind % 100 * 10, kind // 100 * 30 + variant * 10
            src = sheet.crop((fx, fy, fx + 8, fy + 8))
            size = max(2, int(round(8 * scale * min(1.0, 0.4 + life / 22))))
            if size != 8:
                src = src.resize((size, size), Image.NEAREST)
            sx, sy = self.at(x, y)
            blit(self.img, src, sx - size / 2, sy - size / 2, add=0.95 if kind in (6, 27, 57, 15, 66, 91, 279, 62) else 0.0)
        for x, y, _, s, fill, font in self.popups:
            self.say(x, y, s, fill, font)

    def chat_line(self, s, ticks=230):
        self.chat.append([s, ticks])

    def draw_chat(self):
        for line in self.chat:
            line[1] -= TPF
        self.chat = [c for c in self.chat if c[1] > 0]
        for k, (s, _) in enumerate(self.chat[-3:]):
            self.label(12, self.h * self.zoom - 26 - 22 * (len(self.chat[-3:]) - 1 - k), s, PALE)


def grass(columns, hill=()):
    heights = [0] * columns
    for start, end, row in hill:
        for c in range(start, end):
            heights[c] = row
    return World(heights, "Tiles_2")


# ================================================================================================
# the player (the Polished set, vanilla's frames)
# ================================================================================================
def polished():
    return cached("set", lambda: [ap.load_frames(MECH + "Armor/Polished%s.png" % n, 1)[0] for n in ("Helmet_Head", "Chestplate_Body", "Pants_Legs")])


class Runner:
    """A player who runs with vanilla's walk frames; feet at (x, ground)."""

    def __init__(self, x, world):
        self.x, self.world, self.vx, self.face, self.stride, self.hurt = x, world, 0.0, 1, 0.0, 0
        self.y = world.ground(x)
        self.vy = 0.0

    @property
    def box(self):
        return self.x - 10, self.y - 42, self.x + 10, self.y

    @property
    def center(self):
        return self.x, self.y - 21

    def tick(self, want):
        self.vx += max(-0.28, min(0.28, want - self.vx))
        if abs(self.vx) < 0.05 and want == 0:
            self.vx = 0.0
        self.x += self.vx
        if self.vx:
            self.face = 1 if self.vx > 0 else -1
        self.vy = min(10.0, self.vy + 0.4)
        self.y += self.vy
        floor = min(self.world.ground(self.x - 9), self.world.ground(self.x + 9))
        if self.y >= floor:
            self.y, self.vy = floor, 0.0
        self.stride += abs(self.vx) * 1.3
        self.hurt = max(0, self.hurt - 1)

    def draw(self, scene):
        if self.hurt and self.hurt // 4 % 2:
            return
        frame = 5 if self.vy else 0 if not self.vx else 6 + int(self.stride / 8) % 14
        key = ("run", frame)
        img = cached(key, lambda: shade(ap.compose(*polished(), frame, [0] * 20), NIGHT))
        sx, sy = scene.at(self.x, self.y)
        blit(scene.img, img if self.face == 1 else ImageOps.mirror(img), snap(sx) - 20, snap(sy) + 2 - 58)


# ================================================================================================
# the witch: MockingWitch.cs
# ================================================================================================
class Puff:
    """FrameBurst: a drawn effect played once."""

    def __init__(self, sheet, x, y, cell, frames, ticks, ride=None):
        self.sheet, self.x, self.y, self.cell, self.frames, self.ticks, self.t, self.ride = SHEET[sheet], x, y, cell, frames, ticks, 0, ride

    @property
    def gone(self):
        return self.t // self.ticks >= self.frames

    def tick(self):
        self.t += 1
        if self.ride:
            self.x += self.ride.vx

    def draw(self, scene):
        k = self.t // self.ticks
        if k < self.frames:
            sx, sy = scene.at(self.x, self.y)
            blit(scene.img, self.sheet.crop((0, k * (self.cell + 2), self.cell, k * (self.cell + 2) + self.cell)), snap(sx - self.cell / 2), snap(sy - self.cell / 2))


FLY, THROW, LAUGH, VANISH = range(4)


class Witch:
    def __init__(self, x, course, player, world, rng):
        self.x, self.course, self.world, self.rng = x, course, world, rng
        self.y = self.goal = self.cruise(player)
        self.vx = self.vy = 0.0
        self.act, self.timer, self.clock = FLY, 0, 0
        self.flight, self.unseen, self.next_throw, self.since_laugh = 0, 0, int(W["FirstThrow"]), int(W["LaughEvery"])
        self.seen = self.gloat = self.leaving = self.gone = False
        self.life = int(W["Life"])
        self.pumpkins, self.sounds = [], []
        self.target = player

    # heights in tiles above (rows, negative up): the C# scans, on the sim's height map
    def cruise(self, player):
        foot = self.world.ground(player.x)
        column = int(self.x // 16)
        rows = [self.world.heights[max(0, min(len(self.world.heights) - 1, column + self.course * k * int(W["ScanStep"])))] for k in range(-2, int(W["ScanColumns"]))]
        ground = min(rows) * 16
        height = min(ground - W["ClearAbove"] * 16, foot - W["FeetAbove"] * 16)
        height = max(height, foot - W["MaxAbove"] * 16)
        return min(height, ground - W["HillClear"] * 16)

    def change(self, act):
        self.act, self.timer = act, 0

    def laugh(self):
        self.since_laugh, self.gloat = 0, False
        self.change(LAUGH)
        self.sounds.append("laugh")

    def at(self, rx, ry):
        return self.x - rx * self.course, self.y + ry

    def tick(self, player, scene):
        self.timer += 1
        self.decide(player, scene)
        if self.gone:
            return
        if self.act == VANISH:
            self.vx *= 0.82
            self.vy *= 0.82
        else:
            self.vx = self.course * W["FlySpeed"]
            self.clock += 1
            bob = W["BobHeight"] * math.sin(self.clock * math.tau / W["BobTicks"])
            want = max(-W["ClimbSpeed"], min(W["ClimbSpeed"], (self.goal + bob - self.y) * 0.06))
            self.vy += max(-W["ClimbAccel"], min(W["ClimbAccel"], want - self.vy))
            if scene.rng.random() < 0.6:
                bx, by = self.at(R["BrushX"], R["BrushY"])
                scene.spray(bx - 6, by - 8, 12, 16, 57 if scene.rng.random() < 0.33 else 27, self.vx * 0.25, scene.rng.uniform(-0.6, 0.8), life=24, scale=1.2)
            if self.act == THROW and THROW_ENDS[1] < self.timer <= THROW_ENDS[3] and scene.rng.random() < 0.33:
                hx, hy = self.at(R["HeldX"], R["HeldY"])
                scene.spray(hx - 8, hy - 8, 16, 16, 6, self.vx * 0.6, -1.2, life=22, scale=1.2)
        self.x += self.vx
        self.y += self.vy

    def decide(self, player, scene):
        self.flight += 1
        self.since_laugh += 1
        dx, dy = abs(player.x - self.x), abs(player.y - 21 - (self.y - W["Height"] / 2))
        if self.flight % int(W["HeightEvery"]) == 1:
            height = self.cruise(player)
            if abs(height - self.goal) >= W["HeightStep"]:
                self.goal = height
        if self.act == VANISH:
            if self.timer >= W["VanishTicks"]:
                self.gone = True
            return
        if dx <= W["SeenX"] and dy <= W["SeenY"] and not self.seen:
            self.seen = True
            scene.chat_line("A shrill cackle rings across the night sky...")
            self.laugh()
            return
        if self.act == FLY:
            if self.flight >= W["FlightTicks"]:
                self.leaving = True
                self.laugh()
            elif self.gloat and self.since_laugh >= W["LaughEvery"]:
                self.laugh()
            elif self.timer >= self.next_throw:
                if dx <= W["ThrowRangeX"] and 0 < player.y - 21 - (self.y - 32) <= W["ThrowRangeY"]:
                    self.change(THROW)
                else:
                    self.timer = self.next_throw - 10
        elif self.act == THROW:
            if self.timer == W["ReleaseTick"]:
                self.release(player)
            if self.timer >= W["ThrowEnd"]:
                self.next_throw = self.rng.randint(int(W["ThrowGapMin"]), int(W["ThrowGapMax"]))
                self.change(FLY)
        elif self.act == LAUGH and self.timer >= W["LaughTicks"]:
            self.next_throw = int(W["FirstThrow"])
            self.change(VANISH if self.leaving else FLY)
            if self.leaving:
                burst_puff(scene, self.x, self.y - W["Height"] / 2)

    def release(self, player):
        fx, fy = self.at(R["ReleaseX"], R["ReleaseY"])
        tx, ty = player.center
        time = max(40, min(78, 34 + math.hypot(tx - fx, ty - fy) * 0.05))
        tx += player.vx * time * 0.5 + self.rng.uniform(-W["ThrowSpread"], W["ThrowSpread"])
        self.pumpkins.append(Pumpkin(fx, fy, max(-12, min(12, (tx - fx) / time)), max(-7, min(9, (ty - fy) / time - 0.5 * P["Gravity"] * time)), self))

    @property
    def frame(self):
        if self.act == THROW:
            k = 0
            while k < len(THROW_ENDS) - 1 and self.timer > THROW_ENDS[k]:
                k += 1
            return int(R["Throw"]) + k
        if self.act == LAUGH:
            return int(R["Laugh"]) + max(0, min(int(R["LaughFrames"]) - 1, int(self.timer // W["LaughFrameTicks"])))
        return int(R["Fly"]) + int(self.clock // W["FlyFrameTicks"]) % int(R["FlyFrames"])

    def draw(self, scene):
        if self.gone or self.act == VANISH and self.timer > W["HiddenAfter"]:
            return
        sx, sy = scene.at(self.x, self.y)
        draw_witch(scene.img, round(sx), round(sy), self.frame, self.course == 1, scene.w)


def witch_plane(plane, frame, flip, light):
    def make():
        cw, ch = int(R["CellWidth"]), int(R["CellHeight"])
        c, r = frame % int(R["Columns"]), frame // int(R["Columns"])
        src = SHEET["MockingWitch" + plane].crop((c * (cw + 2), r * (ch + 2), c * (cw + 2) + cw, r * (ch + 2) + ch))
        if light:
            src = shade(src, light)
        return ImageOps.mirror(src) if flip else src
    return cached(("witch", plane, frame, flip, light), make)


def draw_witch(img, x, y, frame, flip, view=None, light=(150, 146, 170)):
    """GridWalkerNPC.PreDraw: far (darker), middle, near, a parallax of at most 2 px, then what glows."""
    cw = int(R["CellWidth"])
    left = x - (cw - int(R["OriginX"])) if flip else x - int(R["OriginX"])
    top = y - int(R["OriginY"])
    k = 0 if not view else max(-1.5, min(1.5, (x - view / 2) / (view / 2)))
    dark = tuple(int(v * 0.88) for v in light) if light else None
    blit(img, witch_plane("_Far", frame, flip, dark), left - snap(k * 2), top)
    blit(img, witch_plane("", frame, flip, light), left, top)
    blit(img, witch_plane("_Near", frame, flip, light), left + snap(k * 2), top)
    blit(img, witch_plane("_Glow", frame, flip, None), left, top)


def burst_puff(scene, x, y):
    scene.puffs.append(Puff("WitchPuff", x, y, int(R["PuffCell"]), int(R["PuffFrames"]), 4))
    for k in range(18):
        a, s = scene.rng.random() * math.tau, 6 * math.sqrt(scene.rng.random())
        scene.spray(x - 10, y - 10, 20, 20, 57 if k % 3 == 0 else 27, math.cos(a) * s, math.sin(a) * s, life=34, scale=1.4)


class Pumpkin:
    def __init__(self, x, y, vx, vy, witch):
        self.x, self.y, self.vx, self.vy, self.spin, self.age, self.witch, self.gone = x, y, vx, vy, 0.0, 0, witch, False

    def tick(self, scene, player):
        self.age += 1
        self.vy = min(self.vy + P["Gravity"], P["MaxFall"])
        self.spin += P["SpinStep"] if self.vx >= 0 else -P["SpinStep"]
        half = 12 + P["TouchMargin"]
        x0, y0, x1, y1 = player.box
        touch = self.x + half > x0 and self.x - half < x1 and self.y + half > y0 and self.y - half < y1
        self.x += self.vx
        self.y += self.vy
        if scene.rng.random() < 0.5:
            scene.spray(self.x - 8, self.y - 8, 16, 16, 6, self.vx * -0.15, self.vy * -0.15, life=20, scale=1.2)
        if touch or self.y + 12 >= self.witch.world.ground(self.x):
            self.gone = True
            self.y = min(self.y, self.witch.world.ground(self.x) - 12)
            scene.blasts.append(Boom(self.x, self.y, self.witch, player, scene))

    def draw(self, scene):
        n = int(R["PumpkinFrames"])
        k = int(round(self.spin / math.tau * n)) % n
        c = int(R["PumpkinCell"])
        box = (0, k * (c + 2), c, k * (c + 2) + c)
        sx, sy = scene.at(self.x, self.y)
        blit(scene.img, shade(SHEET["WitchPumpkin"].crop(box), (190, 192, 212)), snap(sx - c / 2), snap(sy - c / 2))
        blit(scene.img, SHEET["WitchPumpkin_Glow"].crop(box), snap(sx - c / 2), snap(sy - c / 2))


class Boom:
    def __init__(self, x, y, witch, player, scene):
        self.x, self.y, self.t, self.gone = x, y, 0, False
        x0, y0, x1, y1 = player.box
        near = math.hypot(max(x0, min(x1, x)) - x, max(y0, min(y1, y)) - y) <= P["Radius"]
        scene.shake = 3
        scene.burst(x, y, 16, 6, (6, 6, 6, 31), 26)
        for _ in range(2):
            scene.pieces.append(Piece(GORES["Gourd"], x, y, scene.rng.uniform(-4, 4), scene.rng.uniform(-6, -1), scene.rng, 60))
        if near and not player.hurt:
            hit = int(W["PumpkinDamage"])
            player.hurt = 40
            player.vx, player.vy = (4.0 if player.x >= x else -4.0) + player.vx * 0.3, -3.1
            scene.number(player.x, player.y - 60, hit, (255, 90, 70))
            witch.gloat = True

    def tick(self):
        self.t += 1
        self.gone = self.t >= P["LifeTicks"] if P["LifeTicks"] < 100 else self.t >= R["BlastFrames"] * 3

    def draw(self, scene):
        c, k = int(R["BlastCell"]), min(int(R["BlastFrames"]) - 1, self.t // 3)
        sx, sy = scene.at(self.x, self.y)
        life = R["BlastFrames"] * 3
        fade = 1.0 if self.t < life - 8 else max(0.0, (life - self.t) / 8)
        blit(scene.img, SHEET["WitchPumpkinBlast"].crop((0, k * (c + 2), c, k * (c + 2) + c)), snap(sx - c / 2), snap(sy - c / 2), alpha=fade)


class Piece:
    """A gore: vanilla's fall and bounce, without the turning."""

    def __init__(self, sprite, x, y, vx, vy, rng, life=170):
        self.sprite, self.x, self.y, self.vx, self.vy, self.life, self.angle, self.spin = sprite, x, y, vx, vy, life, 0.0, rng.uniform(-0.12, 0.12)

    def tick(self, world):
        self.vy = min(self.vy + 0.2, 10)
        self.x += self.vx
        self.y += self.vy
        self.angle += self.spin
        floor = world.ground(self.x) - self.sprite.height / 2
        if self.y >= floor:
            self.y, self.vy, self.vx, self.spin = floor, -self.vy * 0.2 if self.vy > 2 else 0.0, self.vx * 0.9, self.spin * 0.6
        self.life -= 1

    def draw(self, scene):
        img = shade(self.sprite, (170, 170, 196)).rotate(-math.degrees(self.angle), Image.NEAREST, expand=True)
        sx, sy = scene.at(self.x, self.y)
        blit(scene.img, img, sx - img.width / 2, sy - img.height / 2, alpha=min(1.0, self.life / 40))


def bar(scene, x, y, share):
    """Vanilla's life bar over an enemy."""
    sx, sy = scene.at(x, y)
    x0, y0, w = snap(sx) - 18, snap(sy), 36
    d = ImageDraw.Draw(scene.img)
    d.rectangle([x0 - 2, y0, x0 + w + 1, y0 + 7], fill=(20, 22, 30, 255))
    full = max(2, snap(w * share))
    d.rectangle([x0, y0 + 2, x0 + full - 1, y0 + 5], fill=(60, 190, 70, 255) if share > 0.5 else (230, 190, 50, 255) if share > 0.25 else (220, 60, 50, 255))


def stage(w, h, zoom, floor, seed=3):
    scene = Night(w, h, zoom, floor, seed)
    scene.puffs, scene.blasts, scene.pieces = [], [], []
    return scene


# ================================================================================================
# the pass
# ================================================================================================
def scene_pass():
    world = grass(330, [(92, 122, -1), (98, 114, -2)])
    scene = stage(464, 436, 2, 396)
    player = Runner(1000, world)
    rng = random.Random(8)
    witch = Witch(player.x - W["SeenX"] - 1, 1, player, world, rng)
    scene.cam[0] = player.x - 250
    skipped, end = False, None
    t = 0
    while t < 760:
        t += 1
        ahead = witch.x - player.x
        run = 0.0 if ahead < -40 or witch.act == VANISH or witch.gone else 6.75 if ahead > -30 else 4.0
        player.tick(run)
        if not witch.gone:
            witch.tick(player, scene)
            if t == 455 and not skipped:
                skipped = t
                witch.flight = int(W["FlightTicks"]) - 70
        for group in (witch.pumpkins, scene.blasts, scene.puffs, scene.pieces):
            for q in group:
                q.tick(scene, player) if isinstance(q, Pumpkin) else q.tick(world) if isinstance(q, Piece) else q.tick()
        witch.pumpkins = [q for q in witch.pumpkins if not q.gone]
        scene.blasts = [q for q in scene.blasts if not q.gone]
        scene.puffs = [q for q in scene.puffs if not q.gone]
        scene.pieces = [q for q in scene.pieces if q.life > 0]
        scene.tick()
        focus = player.x + max(-90, min(120, (witch.x - player.x) * 0.5)) if not witch.gone else player.x + 60
        scene.cam[0] += (focus - scene.w / 2 - scene.cam[0]) * 0.12 + player.vx * 0.88 * (abs(player.vx) > 1)
        scene.cam[1] += (min(0.0, (witch.goal + W["ClearAbove"] * 16) * 0.6) - scene.cam[1]) * 0.06
        if witch.gone and end is None:
            end = t + 66
            scene.chat_line("The witch flies off, laughing at you... Secret quest unlocked: Shes Mocking You!", 400)
        if end and t > end:
            break
        if t < 72 or t % TPF:
            continue
        scene.start(world)
        player.draw(scene)
        for q in scene.pieces:
            q.draw(scene)
        witch.draw(scene)
        for q in witch.pumpkins + scene.blasts + scene.puffs:
            q.draw(scene)
        scene.draw_effects()
        left = max(0, (W["FlightTicks"] - witch.flight) / 60)
        if witch.gone:
            title, sub = "Gone for three nights", "from the right next time"
        elif witch.act == THROW and witch.timer <= W["ReleaseTick"]:
            title, sub = "She holds up a pumpkin first", "%.1f s of warning, then an arc at you" % (W["ReleaseTick"] / 60)
        elif witch.act == LAUGH:
            title, sub = "She laughs", "when she shows up, when a pumpkin gets you, and before she goes"
        else:
            title, sub = "Every third night, at Lightning Boots speed", "%s health, 30 seconds in the sky" % format(int(W["Life"]), ",")
        scene.label(12, 10, title, (226, 200, 246), "huge")
        scene.label(12, 40, sub)
        if not witch.gone:
            later = "(20 seconds later)  " if skipped and t < skipped + 75 else ""
            scene.label(12, 62, "%s%d s left" % (later, math.ceil(left)), (255, 214, 120), "big")
        scene.draw_chat()
        scene.push()
    scene.save("secret-mocking-witch-pass")


# ================================================================================================
# the Elder Wand: ElderWand.cs, ElderBolt.cs
# ================================================================================================
def hash01(seed, k):
    m = 0xFFFFFFFF
    h = ((seed & m) * 374761393 + (k & m) * 668265263) & m
    h = ((h ^ (h >> 13)) * 1274126177) & m
    return ((h ^ (h >> 16)) & 0xFFFF) / 65536.0


def knot_age(seed, k):
    return 0 if k <= 0 else 2 * k + int(k * 0.5 + hash01(seed, k + 500) * 0.999)


def knot(seed, k):
    if k <= 0:
        return 0.0
    side = (1 if k % 2 == 0 else -1) * (1 if hash01(seed, 97) < 0.5 else -1)
    reach = 0.35 + 0.65 * hash01(seed, k)
    if hash01(seed, k + 1000) < 0.2:
        reach *= -0.3
    return side * reach * E["Sway"] * min(1.0, k * E["KnotEvery"] / E["EaseSteps"])


def offset(seed, age):
    if age <= 0:
        return 0.0
    k = max(0, int(age / E["KnotEvery"]) - 1)
    for _ in range(3):
        if knot_age(seed, k + 1) > age:
            break
        k += 1
    a, b = knot_age(seed, k), knot_age(seed, k + 1)
    along = max(0.0, min(1.0, (age - a) / max(1, b - a)))
    phase = math.tau * hash01(seed, 7)
    drift = E["Wander"] * (math.sin(math.tau * age / E["WanderSteps"] + phase) - math.sin(phase)) * min(1.0, age / 12)
    return knot(seed, k) + (knot(seed, k + 1) - knot(seed, k)) * along + drift


class Bolt:
    """ElderBolt: two steps a tick, the trail from the steps it took."""

    def __init__(self, x, y, aim, seed):
        self.x, self.y, self.aim, self.seed = x, y, aim, seed
        self.age, self.rest, self.landed, self.struck, self.gone, self.clock = 0, 0, False, False, False, 0
        self.trail, self.astray = [], 0.0

    def step(self, scene, foes, world):
        if self.gone:
            return
        if self.landed or self.age >= E["LifeSteps"]:
            self.landed = True
            if self.rest == 0 and self.struck:
                scene.puffs.append(Puff("ElderBurst", self.x, self.y, 102, 8, 3))
                scene.burst(self.x, self.y, 16, 6.5, (66, 66, 66, 91), 28)
            self.rest += 1
            self.gone = self.rest > E["TrailSteps"]
        else:
            c, s = math.cos(self.aim), math.sin(self.aim)
            half, x0, y0 = E["LineHalf"], self.x, self.y

            def blocked(x, y):
                return world is not None and y + half > min(world.ground(x - half), world.ground(x + half))
            lx, ly = self.x + s * self.astray, self.y - c * self.astray      # its line, from where it is
            nx, ny = lx + c * E["StepLength"], ly + s * E["StepLength"]
            want = offset(self.seed, self.age + 1)
            wall = blocked(nx, ny)
            if wall:
                self.astray = 0.0
            else:                                           # Fit: all of the jump, half of it or none
                self.astray = 0.0 if blocked(nx - s * want / 2, ny + c * want / 2) else want / 2 if blocked(nx - s * want, ny + c * want) else want
            self.x, self.y = (lx, ly) if wall else (nx - s * self.astray, ny + c * self.astray)
            self.age += 1
            if wall:
                self.landed = self.struck = True
            if scene.rng.random() < 0.33:
                scene.spray(self.x - 8, self.y - 8, 16, 16, 66, scene.rng.uniform(-1.6, 1.6) + c, scene.rng.uniform(-1.6, 1.6) + s, life=20, scale=1.0)
            for foe in foes:
                if not self.landed and any(foe.touches(x0 + (self.x - x0) * k / 5, y0 + (self.y - y0) * k / 5, 8) for k in range(6)):
                    foe.struck(scene, int(EW["Damage"]), EW["Knockback"], 1 if c >= 0 else -1)
                    self.landed = self.struck = True
        self.trail.insert(0, (self.x, self.y))
        del self.trail[int(E["TrailSteps"]) + 1:]

    def age_at(self, i):
        return self.age - max(0, i - self.rest)

    def place(self, i, strand):
        if i >= len(self.trail):
            return None
        x, y = self.trail[i]
        if strand:
            a = self.age_at(i)
            off = E["TwistWidth"] * math.sin(a * E["TwistTurn"] + math.tau * hash01(self.seed, 11)) * max(0.0, min(1.0, a / 8))
            x, y = x - math.sin(self.aim) * off, y + math.cos(self.aim) * off
        return x, y

    def lay(self, scene, tone, strand):
        a = self.place(0, strand)
        if not a:
            return
        gone, rows, cell = 0.0, int(E["StampRows"]), int(E["StampCell"])
        for i in range(int(E["TrailSteps"])):
            b = self.place(i + 1, strand)
            if not b:
                return
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            if length > 0.01:
                while gone < length:
                    t = (i + gone / length) / E["TrailSteps"]
                    row = 0
                    if strand:
                        if t >= (E["StrandEnd"] if tone == 0 else E["StrandThin"]):
                            return
                        row = 3 if t < E["StrandThin"] else 5
                    else:
                        while row < rows - 1 and t >= ROW_ENDS[row]:
                            row += 1
                    size = STAMPS[tone * rows + row]
                    if size == 0:
                        return
                    shown = row - 1 if not strand and row > 0 and hash01(self.seed, int(self.age_at(i)) * 13 + 77) < 0.3 else row
                    x, y = scene.at(a[0] + (b[0] - a[0]) * gone / length, a[1] + (b[1] - a[1]) * gone / length)
                    src = cached(("stamp", tone, shown), lambda: SHEET["ElderBoltStream"].crop((tone * (cell + 2), shown * (cell + 2), tone * (cell + 2) + cell, shown * (cell + 2) + cell)))
                    blit(scene.img, src, snap(x - cell / 2), snap(y - cell / 2))
                    gone += 2 if size == 1 else max(4, size * 0.8)
                gone -= length
            a = b

    def arcs(self, scene):
        c, now = int(E["ArcCell"]), self.age + self.rest
        last = int(self.age / E["KnotEvery"]) + 1
        for k in range(max(1, last - int(E["ArcSteps"] / E["KnotEvery"]) - 2), last + 1):
            turned = knot_age(self.seed, k)
            old = now - turned
            if turned > self.age or old < 1 or old >= E["ArcSteps"] or hash01(self.seed, k + 300) < 0.12:
                continue
            p = self.place(int(round(old)), False)
            if not p:
                continue
            side = 1 if knot(self.seed, k) > 0 else -1
            way = self.aim + math.pi / 2 * side + (hash01(self.seed, k + 200) - 0.5) * 1.4 - side * 0.5
            h = int(round((way - 0.2) / math.tau * 8)) % 8
            q = h * math.tau / 8 + 0.2
            row = 0 if old < E["ArcBright"] else c + 2
            x, y = scene.at(p[0] + math.cos(q) * c / 2, p[1] + math.sin(q) * c / 2)
            blit(scene.img, SHEET["ElderBoltArc"].crop((h * (c + 2), row, h * (c + 2) + c, row + c)), snap(x - c / 2), snap(y - c / 2))

    def draw(self, scene):
        self.clock += 1
        if not self.trail:
            return
        x, y = scene.at(self.x, self.y)
        if not self.landed:
            blit(scene.img, SHEET["ElderBolt_Glow"], x - 48, y - 48, add=0.8)
        self.arcs(scene)
        for tone, strand in ((0, True), (1, True), (0, False), (1, False), (2, False)):
            self.lay(scene, tone, strand)
        if not self.landed:
            k = (self.clock * TPF // int(E["HeadTicks"])) % int(E["HeadFrames"])
            c = int(E["HeadCell"])
            blit(scene.img, SHEET["ElderBolt"].crop((0, k * (c + 2), c, k * (c + 2) + c)), snap(x - c / 2), snap(y - c / 2))


class Caster(Runner):
    """A player casting the wand: ElderWand.Upright and Hand, ElderWandLayer, the composite arm (decompiled
    DrawPlayer_28_ArmOverItemComposite: the arm's cell turned about the shoulder)."""

    def __init__(self, x, world):
        super().__init__(x, world)
        self.aim, self.anim = 0.0, 0

    def upright(self):
        done = max(0.0, min(1.0, 1 - self.anim / EW["UseTime"]))
        peak = EW["FlickPeak"]
        if done < peak:
            up = 1 - (1 - done / peak) ** 3
        else:
            q = (done - peak) / (1 - peak)
            up = 1 - q * q * (3 - 2 * q)
        return self.aim - self.face * EW["Flick"] * up

    def hand(self, upright):
        """Player.GetFrontHandPosition, Full."""
        cx, cy = self.x, self.y - 21
        r = upright - math.pi / 2
        hx, hy = 10 * math.cos(upright), 10 * math.sin(upright)
        hx += -4 * self.face
        hy += -2
        ox, oy = 0.0, 3.0 * self.face
        c, s = math.cos(r + math.pi / 2), math.sin(r + math.pi / 2)
        return cx + hx + ox * c - oy * s, cy + hy + ox * s + oy * c

    def cast(self, tx, ty, scene, bolts, rng):
        cx, cy = self.x, self.y - 21
        self.aim = math.atan2(ty - cy, tx - cx)
        self.face = 1 if math.cos(self.aim) >= 0 else -1
        self.anim = int(EW["UseTime"])
        hx, hy = self.hand(self.aim)
        tip = hx + math.cos(self.aim) * EW["TipReach"], hy + math.sin(self.aim) * EW["TipReach"]
        bolts.append(Bolt(*tip, self.aim, rng.randrange(1, int(E["Seeds"]))))
        scene.puffs.append(Puff("ElderFlash", *tip, 50, 5, 2, self))

    def draw(self, scene):
        if self.anim <= 0:
            super().draw(scene)
            return
        frame = 0 if not self.vx else 6 + int(self.stride / 8) % 14
        head, body, legs = polished()
        lift = ap.HEADGEAR_OFFSET[frame] - 2
        img = Image.new("RGBA", (160, 180), (0, 0, 0, 0))
        ox, oy = 60, 60                                     # the 40 x 56 frame's place on the canvas
        mirror = self.face == -1
        (fa_col, fa_row), _ = ap.FRONT_ARM[frame]
        for layer, dy in ((ap.cell(body, fa_col, fa_row + 2), lift), (ap.strip_frame(legs, frame), 0), (ap.cell(body, 0, 0), lift), (ap.cell(body, 1, 1), lift),
                          (ap.stand_in_head(0), 0), (ap.strip_frame(head, frame), 0)):
            img.alpha_composite(layer, (ox, oy + dy))
        if mirror:                                          # the canvas is mirrored about the frame's middle, then what turns is drawn on it
            img = ImageOps.mirror(img)
            ox = img.width - ox - 40
        img = shade(img, NIGHT)
        # world point of the frame's top left: (x - 20, y - 54 + 2)
        sx, sy = scene.at(self.x, self.y)
        left, top = snap(sx) - 20 - ox, snap(sy) + 2 - 56 - oy
        blit(scene.img, img, left, top)
        up = self.upright()
        hx, hy = self.hand(up)
        px, py = scene.at(hx, hy)
        wand = shade(SHEET["ElderWand"], (168, 170, 200))
        size = wand.width
        if mirror:
            wand = ImageOps.mirror(wand)
        drawn = -3 * math.pi / 4 if mirror else -math.pi / 4
        origin = (size - EW["GripX"] if mirror else EW["GripX"], size - EW["GripY"])
        turned(scene.img, wand, origin, (int(px), int(py)), up - drawn)
        arm = shade(ap.cell(body, 7, 0), NIGHT)
        if mirror:
            arm = ImageOps.mirror(arm)
        pivot = (20 - 5 * self.face, 28)
        turned(scene.img, arm, pivot, (snap(sx) - 20 + pivot[0], snap(sy) + 2 - 56 + pivot[1] + lift), up - math.pi / 2)
        shoulder = Image.new("RGBA", (40, 56))
        shoulder.alpha_composite(ap.cell(body, 0, 1))
        shoulder = shade(ImageOps.mirror(shoulder) if mirror else shoulder, NIGHT)
        blit(scene.img, shoulder, snap(sx) - 20, snap(sy) + 2 - 56 + lift)


def turned(img, sprite, origin, at, theta):
    """SpriteBatch.Draw with a rotation: point-sampled, about the origin."""
    reach = int(math.hypot(sprite.width, sprite.height)) + 2
    c, s = math.cos(-theta), math.sin(-theta)
    x0, y0 = int(at[0]) - reach, int(at[1]) - reach
    out = Image.new("RGBA", (2 * reach, 2 * reach), (0, 0, 0, 0))
    src, dst = sprite.load(), out.load()
    for y in range(2 * reach):
        for x in range(2 * reach):
            dx, dy = x + 0.5 - reach, y + 0.5 - reach
            u, v = dx * c - dy * s + origin[0], dx * s + dy * c + origin[1]
            if 0 <= u < sprite.width and 0 <= v < sprite.height:
                p = src[int(u), int(v)]
                if p[3]:
                    dst[x, y] = p
    blit(img, out, x0, y0)


class Prey:
    """A vanilla walker with vanilla's knockback (decompiled NPC.StrikeNPC: a hard hit lifts it too)."""
    KIND = {"zombie": ("NPC_3", 3, 90, 14, 0.45, 18, 40, 10, 0.7), "werewolf": ("NPC_104", 16, 800, 40, 0.36, 24, 44, 5, 1.6)}

    def __init__(self, x, world, kind):
        self.name, self.count, self.life, self.defense, self.resist, self.w, self.h, self.ticks, self.speed = self.KIND[kind]
        self.full, self.x, self.world, self.kind = self.life, x, world, kind
        self.y, self.vx, self.vy, self.t, self.gone = world.ground(x), 0.0, 0.0, random.Random(x).randrange(30), False

    def touches(self, x, y, half):
        return not self.gone and abs(x - self.x) < self.w / 2 + half and self.y - self.h - half < y < self.y + half

    def struck(self, scene, damage, knockback, way):
        dealt = max(1, round(damage - self.defense * 0.5))
        self.life -= dealt
        scene.number(self.x + scene.rng.uniform(-12, 12), self.y - self.h - 12, dealt, (255, 160, 80), "huge")
        kb = knockback * self.resist
        kb = 8 + (kb - 8) * 0.9 if kb > 8 else kb
        if dealt * 10 >= self.full:
            self.vy = -kb * 0.75
            self.vx = kb * way
        else:
            self.vx += kb * way
        scene.burst(self.x, self.y - self.h / 2, 5, 3, (5,), 24)
        if self.life <= 0:
            self.gone = True
            scene.burst(self.x, self.y - self.h / 2, 18, 4.5, (5, 5, 5), 34)

    def tick(self, player):
        self.t += 1
        way = -1 if self.x > player.x else 1
        if self.y >= self.world.ground(self.x) - 0.5 and self.vy >= 0:
            self.y, self.vy = self.world.ground(self.x), 0.0
            self.vx += max(-0.08, min(0.08, way * self.speed - self.vx))
        else:
            self.vy = min(10, self.vy + 0.3)
        self.x += self.vx
        self.y = min(self.world.ground(self.x), self.y + self.vy)
        self.way = way

    def draw(self, scene):
        if self.gone:
            return
        sheet = cached(("prey", self.name), lambda: shade(vanilla(self.name), NIGHT))
        h = sheet.height // self.count
        if self.kind == "zombie":
            k = (0, 1, 0, 2)[self.t // self.ticks % 4]
        else:
            k = 1 + self.t // self.ticks % (self.count - 1) if self.vy == 0 else 0
        src = sheet.crop((0, k * h, sheet.width, (k + 1) * h))
        low = sheet.crop((0, 0, sheet.width, h)).getbbox()[3]
        sx, sy = scene.at(self.x, self.y)
        blit(scene.img, ImageOps.mirror(src) if self.way == 1 else src, snap(sx) - sheet.width // 2, snap(sy) + 2 - low)
        if self.life < self.full:
            bar(scene, self.x, self.y + 8, self.life / self.full)


def scene_wand():
    world = grass(60, ((40, 60, -5),))
    scene = stage(520, 250, 2, 216, seed=12)
    player, rng = Caster(96, world), random.Random(21)
    foes = [Prey(400, world, "zombie"), Prey(520, world, "werewolf"), Prey(680, world, "werewolf"), Prey(760, world, "zombie"), Prey(860, world, "werewolf")]
    bolts = []
    for t in range(590):
        player.tick(0.0)
        player.anim -= 1 if player.anim > 0 else 0
        alive = [f for f in foes if not f.gone and f.x < 560]
        if player.anim <= 0 and t > 14 and alive:
            f = min(alive, key=lambda q: abs(q.x - player.x))
            player.cast(f.x, f.y - f.h / 2, scene, bolts, rng)
        for f in foes:
            f.tick(player)
        for _ in range(2):
            for b in bolts:
                b.step(scene, foes, world)
        bolts = [b for b in bolts if not b.gone]
        for q in scene.puffs:
            q.tick()
        scene.puffs = [q for q in scene.puffs if not q.gone]
        scene.tick()
        if t % TPF:
            continue
        scene.start(world)
        for f in foes:
            f.draw(scene)
        player.draw(scene)
        for b in bolts:
            b.draw(scene)
        for q in scene.puffs:
            q.draw(scene)
        scene.draw_effects()
        scene.label(12, 10, "Elder Wand", (238, 241, 243), "huge")
        scene.label(12, 40, "%d magic damage, %g knockback, %d mana a cast" % (EW["Damage"], EW["Knockback"], EW["Mana"]))
        scene.push()
        if all(f.gone for f in foes) and t > 200:
            break
    scene.save("artifact-elder-wand")


# ================================================================================================
# the kill
# ================================================================================================
def scene_killed():
    world = grass(330)
    scene = stage(464, 436, 2, 396, seed=5)
    player, rng = Runner(1000, world), random.Random(4)
    witch = Witch(player.x - 330, 1, player, world, rng)
    witch.seen, witch.flight, witch.life = True, 600, 2600
    witch.next_throw = 60
    scene.cam[0] = player.x - 250
    shots, wand, dead, end, rest = [], None, False, None, 0
    for t in range(1, 560):
        ahead = witch.x - player.x
        rest += 1 if wand and abs(wand[3]) < 0.1 else 0
        reach = 0 if rest > 24 else 74                         # it waits for the wand to come down, then takes it
        run = (6.75 if ahead > -30 else 0.0) if not dead else 0.0 if not wand or abs(wand[0] - player.x) <= reach + 4 else math.copysign(3.0, wand[0] - player.x)
        player.tick(run)
        if not dead:
            witch.tick(player, scene)
            if t > 24 and t % 7 == 0:
                a = math.atan2(witch.y - 34 - (player.y - 26), witch.x + witch.vx * 14 - player.x)
                shots.append([player.x, player.y - 26, math.cos(a) * 21, math.sin(a) * 21, 60])
        for q in shots:
            q[0] += q[2]
            q[1] += q[3]
            q[4] -= 1
            if not dead and abs(q[0] - witch.x) < 30 and abs(q[1] - (witch.y - 32)) < 34:
                q[4] = 0
                dealt = rng.randint(96, 128)
                witch.life -= dealt
                scene.number(witch.x + rng.uniform(-24, 24), witch.y - 78, dealt, (255, 160, 80), "big")
                scene.burst(q[0], q[1], 3, 2.4, (5, 5, 27), 18)
        shots = [q for q in shots if q[4] > 0]
        if not dead and witch.life <= 0:
            dead = True
            burst_puff(scene, witch.x, witch.y - 32)
            scene.burst(witch.x, witch.y - 32, 22, 5, (5, 5, 27), 34)
            for n in ("Hat", "Cape", "Handle", "Brush", "Boot", "Boot", "Gourd"):
                a, s = rng.random() * math.tau, math.sqrt(rng.random())
                scene.pieces.append(Piece(GORES[n], witch.x + rng.uniform(-18, 18), witch.y - 32 + rng.uniform(-20, 20), 2.5 + math.cos(a) * s * 3.5, -2 + math.sin(a) * s * 3, rng))
            wand = [witch.x, witch.y - 32, 1.2, -1.0]
            scene.chat_line("The witch falls out of the sky! Secret quest complete: Shes Mocking You!", 600)
            end = t + 400
        if wand:
            if int(world.ground(wand[0]) // 16) - int((wand[1] + 16) // 16) >= EW["BrakeTiles"]:
                wand[3] = EW["SinkSpeed"] / 0.95
            wand[2] *= 0.95
            wand[3] *= 0.95
            wand[0] += wand[2]
            wand[1] += wand[3]
            if rest > 24 and abs(wand[0] - player.x) < 40:
                wand = None
                scene.number(player.x, player.y - 62, "Elder Wand", ARTIFACT)
                end = t + 48
        for group in (witch.pumpkins, scene.blasts, scene.puffs, scene.pieces):
            for q in group:
                q.tick(scene, player) if isinstance(q, Pumpkin) else q.tick(world) if isinstance(q, Piece) else q.tick()
        witch.pumpkins = [q for q in witch.pumpkins if not q.gone]
        scene.blasts = [q for q in scene.blasts if not q.gone]
        scene.puffs = [q for q in scene.puffs if not q.gone]
        scene.pieces = [q for q in scene.pieces if q.life > 0]
        scene.tick()
        focus = player.x + max(-90, min(120, (witch.x - player.x) * 0.5)) if not dead else (player.x + wand[0]) / 2 if wand else player.x
        scene.cam[0] += (focus - scene.w / 2 - scene.cam[0]) * 0.12 + player.vx * 0.88 * (abs(player.vx) > 1)
        if end and t > end:
            break
        if t < 21 or t % TPF:
            continue
        scene.start(world)
        player.draw(scene)
        for q in scene.pieces:
            q.draw(scene)
        d = ImageDraw.Draw(scene.img)
        for q in shots:
            x0, y0 = scene.at(q[0], q[1])
            d.line([x0 - q[2] * 0.9, y0 - q[3] * 0.9, x0, y0], fill=(255, 236, 160, 255), width=2)
        if not dead:
            witch.draw(scene)
            bar(scene, witch.x, witch.y + 8, max(0, witch.life) / W["Life"])
        for q in witch.pumpkins + scene.blasts + scene.puffs:
            q.draw(scene)
        if wand:
            sx, sy = scene.at(*wand[:2])                    # vanilla draws a dropped item on its box's bottom
            sprite = shade(SHEET["ElderWand"], (210, 210, 230))
            blit(scene.img, sprite, snap(sx) - sprite.width // 2, snap(sy + 16) + 2 - sprite.height)
        scene.draw_effects()
        if not dead:
            title, sub = "Bring her down before she gets away", "%s of %s health left" % (format(max(0, witch.life), ","), format(int(W["Life"]), ","))
        else:
            title, sub = "She drops the Elder Wand and never comes back", "the wand sinks from the sky and hovers over the ground"
        scene.label(12, 10, title, (226, 200, 246), "huge")
        scene.label(12, 40, sub)
        scene.draw_chat()
        scene.push()
    scene.save("secret-mocking-witch-killed")


# ================================================================================================
# the sheets
# ================================================================================================
def frames_png():
    font, big = ImageFont.truetype(base.FONT, 15), ImageFont.truetype(base.FONT, 21)
    cw, ch, z = int(R["CellWidth"]), int(R["CellHeight"]), 2
    cols = 8
    width = 24 + cols * (cw * z + 8)
    sheet = Image.new("RGBA", (width, 2060), (24, 27, 56, 255))
    d = ImageDraw.Draw(sheet)

    def paste(img, x, y, zoom=2, ground=None):
        cell = Image.new("RGBA", img.size, ground or (36, 41, 82, 255))
        cell.alpha_composite(img)
        sheet.paste(cell.resize((img.width * zoom, img.height * zoom), Image.NEAREST), (x, y))
        return x + img.width * zoom + 8

    y = 12
    for name, first, count, note in (("Fly", R["Fly"], 8, "her cape, hair and twigs in the wind"), ("Throw", R["Throw"], 8, "out it comes, held over the hat (the warning), away"),
                                     ("Laugh", R["Laugh"], 8, "when she shows up, when a pumpkin lands, before she goes")):
        d.text((14, y), name, font=big, fill=(226, 200, 246))
        d.text((90, y + 5), note, font=font, fill=(200, 205, 220))
        y += 30
        x = 14
        for k in range(count):
            cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            draw_witch(cell, int(R["OriginX"]), int(R["OriginY"]), int(first) + k, False, None, None)
            x = paste(cell, x, y, 2, (36, 41, 82, 255) if k % 2 == 0 else (118, 156, 206, 255))
        y += ch * z + 12

    def strip(title, names, cell, frames, zoom, tones=2):
        nonlocal y
        d.text((14, y), title, font=big, fill=(226, 200, 246))
        y += 30
        x, tall = 14, 0
        for k in frames:
            img = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
            for n in names:
                img.alpha_composite(SHEET[n].crop((0, k * (cell + 2), cell, k * (cell + 2) + cell)))
            if x + cell * zoom > width - 10:
                x, y = 14, y + cell * zoom + 8
            x = paste(img, x, y, zoom, (36, 41, 82, 255) if k % 2 == 0 else (118, 156, 206, 255))
            tall = cell * zoom
        y += tall + 12

    strip("The pumpkin: 16 headings as it tumbles", ("WitchPumpkin", "WitchPumpkin_Glow"), int(R["PumpkinCell"]), range(16), 2)
    strip("Its blast", ("WitchPumpkinBlast",), int(R["BlastCell"]), range(10), 1)
    strip("Her puff", ("WitchPuff",), int(R["PuffCell"]), range(10), 1)
    d.text((14, y), "The Elder Wand and its spell: head, flash, burst; her pieces; the quest's icon", font=big, fill=(226, 200, 246))
    y += 30
    x = paste(SHEET["ElderWand"], 14, y, 5)
    x = paste(SHEET["ElderWand"], x, y, 5, (118, 156, 206, 255))
    top, x0 = y, x
    for k in range(6):
        x = paste(SHEET["ElderBolt"].crop((0, k * 40, 38, k * 40 + 38)), x, y, 2)
    for k in range(5):
        x = paste(SHEET["ElderFlash"].crop((0, k * 52, 50, k * 52 + 50)), x, y, 2)
    x, y = x0, y + 112
    for k in range(8):
        x = paste(SHEET["ElderBurst"].crop((0, k * 104, 102, k * 104 + 102)), x, y, 1)
    y += 110
    x = x0
    for n in ("Hat", "Cape", "Handle", "Brush", "Boot", "Gourd"):
        x = paste(GORES[n], x, y, 2)
    paste(SHEET["MockingWitchIcon"], x, y, 2)
    y = max(y + 72, top + 262)
    sheet = sheet.crop((0, 0, width, y + 6))
    path = "%s/%s_secret-mocking-witch-frames.png" % (base.ARGS.out, DATE)
    sheet.convert("RGB").save(path, optimize=True)
    print(path, sheet.size)


SCENES = {"pass": scene_pass, "killed": scene_killed, "wand": scene_wand, "frames": frames_png}


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--vanilla", required=True)
    ap_.add_argument("--out", default="docs/media")
    ap_.add_argument("--contacts")
    ap_.add_argument("--only")
    base.ARGS = ap_.parse_args()
    for name in (base.ARGS.only.split(",") if base.ARGS.only else SCENES):
        SCENES[name]()


if __name__ == "__main__":
    main()
