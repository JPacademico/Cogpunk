"""D5 proofs for Cogpunk 0.65.0 (the Mechactus Core's redrawn mech, its rules and its research, and the needles that stay in a
player) and 0.65.1 (its miniguns wind up, its armor and its Spiked bursts are weaker; the boss without cables). Everything is drawn from the real sheets with the rig data and the constants parsed out of the C# files; the blasts are
the real shader (MechBlast.fxc) rendered through tModLoader's own FNA. Run from the repo root:

    python -P tools/sim/update_0_65_0_sim.py --vanilla DIR --blast DIR [--harness fxtest.exe] [--only form,needles,...]

--vanilla: vanilla textures exported to PNG with the FNA harness's xnb mode (Tiles_53, Background_21, Dust, Gore_61, Gore_62,
Gore_63, NPC_78, NPC_532, Buff_20, Buff_24, Buff_30 and the items the nodes cost or show). --blast: the shader's frames; with
--harness the missing ones are rendered first (its quadst and quads modes; see the cogpunk memory).

Writes docs/media/2026-12-23_*:
    artifact-mechactus-form.gif              into the mech (the debuffs go), its walk, its rocket flight, its guns and its missile
                                             fired together (MechactusFormPlayer, MechactusFormLayer)
    artifact-mechactus-spin-up.gif           its miniguns wind up and down, their fire rate over time (MechactusFormPlayer.TurnGuns)
    artifact-mechactus-needles.gif           its needles stick, stack and burst; researched, the thrown ones home (StickingNeedle,
                                             MechactusCoreSpike)
    artifact-mechactus-missile-and-rail.gif  the homing missile and the pressurized spike (MechactusCoreNuke, MechactusCoreRail)
    artifact-mechactus-self-destruction.gif  the pilot thrown clear and the blast (MechactusHusk)
    boss-mechactus-needles.gif               the boss's needles stay in the player until they burst (MechactusNeedlePlayer)
    artifact-mechactus-form-frames.png       every frame of the mech, its aims, its rack, its wreck and its icons
    research-mechactus-core-chain.png        the Core's nodes in the Artifacts tab (ResearchNodes.AddMechactusCoreChain)

A simulation: no lighting, a flat floor (one ledge), enemies that only walk, damage before armor, vanilla's dust without its
turning, no netcode.
"""
import argparse
import math
import os
import random
import re
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import TPF, consts, polished_player  # noqa: E402

MB = "Content/Bosses/Mechactus/"
MF = MB + "Form/"
DATE = "2026-12-23"
FONT = "C:/Windows/Fonts/arialbd.ttf"

F = consts(MF + "MechactusFormRigData.cs")
C = consts("Content/Desert/Weapons/CaktiSpike.cs", MB + "Items/MechactusCore.cs")
R = consts("Content/Research/ResearchNodes.cs")
P = consts(MF + "MechactusFormPlayer.cs")
N = consts("Core/Combat/StickingNeedle.cs")
Q = consts(MF + "MechactusFormProjectiles.cs")
U = consts(MF + "MechactusHusk.cs", MB + "Items/MechactusCore.cs")
BLAST_MARGIN = consts(MF + "MechBlast.cs")["Margin"]
BURST_MULT, SPIKED_BURST = 4.0, 1.2                         # doubles: checked against the C# below
for path, name, value in ((MB + "Items/MechactusCore.cs", "BurstMultiplier = CaktiSpike.BurstDamageMultiplier", None),
                          ("Content/Research/ResearchNodes.cs", "CoreSpikedBurst = %g" % SPIKED_BURST, None)):
    assert name in open(path, encoding="utf-8").read(), name
assert C["BurstDamageMultiplier"] == BURST_MULT


def tables(path):
    text = open(path, encoding="utf-8").read()
    return {m.group(1): [int(v) for v in re.findall(r"-?\d+", m.group(2))]
            for m in re.finditer(r"static readonly \w+\[\] (\w+) = \{([^}]*)\}", text)}


T = tables(MF + "MechactusFormRigData.cs")
ARGS = None


def load(path):
    return Image.open(path).convert("RGBA")


SHEET = {n: load(MF + "MechactusForm%s.png" % n) for n in ("", "_Glow", "_Far", "_FarGlow", "_Near", "_NearGlow", "_Rack", "_Husk", "_Flash")}
NUKE = load(MF + "MechactusCoreNuke.png")
NEEDLE = load("Content/Desert/Weapons/CaktiSpike.png")
CACHE = {}


def vanilla(name):
    if name not in CACHE:
        CACHE[name] = load(os.path.join(ARGS.vanilla, name + ".png"))
    return CACHE[name]


# ================================================================================================
# drawing: a 1x canvas over the world, blown up, with the texts at full size on top
# ================================================================================================
def blit(img, src, left, top, add=0.0, alpha=1.0):
    left, top = int(left), int(top)
    x0, y0, x1, y1 = max(0, left), max(0, top), min(img.width, left + src.width), min(img.height, top + src.height)
    if x1 <= x0 or y1 <= y0:
        return
    part = src.crop((x0 - left, y0 - top, x1 - left, y1 - top))
    if add <= 0:
        if alpha < 1:
            part.putalpha(part.split()[3].point(lambda v: int(v * alpha)))
        img.alpha_composite(part, (x0, y0))
        return
    r, g, b, a = part.split()
    rgb = Image.composite(Image.merge("RGB", (r, g, b)), Image.new("RGB", part.size), a).point(lambda v: int(v * add))
    box = (x0, y0, x1, y1)
    img.paste(ImageChops.add(img.crop(box).convert("RGB"), rgb).convert("RGBA"), box)


def snap(v):
    return int(round(v / 2)) * 2


class World:
    """Sand on vanilla's own tiles and framing: heights[c] = the row of column c's surface (0 = the floor, negative = higher)."""
    DEEP, TOP = 7, 26

    def __init__(self, heights, tiles="Tiles_53"):
        self.heights = heights
        sand, rng = vanilla(tiles), random.Random(5)
        w, h = len(heights) * 16, (self.TOP + self.DEEP) * 16
        self.image = Image.new("RGBA", (w, h))
        for c, top in enumerate(heights):
            left = heights[c - 1] if c else top
            right = heights[c + 1] if c + 1 < len(heights) else top
            for r in range(top, self.DEEP):
                v, up, lf, rt = rng.randrange(3), r == top, r < left, r < right
                if up and lf:
                    fx, fy = 36 * v, 54
                elif up and rt:
                    fx, fy = 18 + 36 * v, 54
                elif up:
                    fx, fy = 18 + 18 * v, 0
                elif lf:
                    fx, fy = 0, 18 * v
                elif rt:
                    fx, fy = 72, 18 * v
                else:
                    fx, fy = 18 + 18 * v, 18
                self.image.alpha_composite(sand.crop((fx, fy, fx + 16, fy + 16)), (c * 16, (r + self.TOP) * 16))

    def ground(self, x):
        c = max(0, min(len(self.heights) - 1, int(x // 16)))
        return self.heights[c] * 16

    def solid(self, x, y):
        return y >= self.ground(x)


class Scene:
    """Collects a GIF's frames: draw at 1x on `img` (world point -> at()), texts queued for the blown-up frame."""

    def __init__(self, w, h, zoom, floor):
        self.w, self.h, self.zoom, self.floor = w, h, zoom, floor
        self.cam = [0.0, 0.0]
        self.frames, self.texts = [], []
        self.small, self.big, self.huge = (ImageFont.truetype(FONT, s) for s in (14, 18, 24))
        self.dust, self.popups, self.rng = [], [], random.Random(11)
        self.shake, self.flash = 0.0, 0.0
        self.sky = Image.new("RGBA", (w, h))
        d = ImageDraw.Draw(self.sky)
        for k in range(8):
            t = k / 7
            d.rectangle([0, h * k // 8, w, h * (k + 1) // 8], fill=tuple(int(a + (b - a) * t) for a, b in zip((92, 138, 204), (186, 214, 236))) + (255,))

    def start(self, world):
        self.img = self.sky.copy()
        dunes = vanilla("Background_21")
        shift = int(self.cam[0] * 0.15) % dunes.width
        y = int(self.floor - 118 - self.cam[1] * 0.25)
        for k in range(-1, 2):
            blit(self.img, dunes, k * dunes.width - shift, y)
        jolt = snap(self.shake * (1 if len(self.frames) % 2 else -1))
        self.origin = (-snap(self.cam[0]), self.floor - snap(self.cam[1]) + jolt)
        blit(self.img, world.image, self.origin[0], self.origin[1] - World.TOP * 16)

    def at(self, x, y):
        return x + self.origin[0], y + self.origin[1]

    def say(self, x, y, s, fill, font="big"):
        """A text over a world point."""
        sx, sy = self.at(x, y)
        self.texts.append((sx * self.zoom, sy * self.zoom, s, fill, font, True))

    def label(self, x, y, s, fill=(238, 241, 243), font="small"):
        self.texts.append((x, y, s, fill, font, False))

    def icon(self, image, x, y):
        self.texts.append((x, y, image, None, None, False))

    def push(self):
        out = self.img.resize((self.w * self.zoom, self.h * self.zoom), Image.NEAREST).convert("RGB")
        if self.flash > 0:
            out = Image.blend(out, Image.new("RGB", out.size, (255, 255, 255)), min(0.95, self.flash))
        d = ImageDraw.Draw(out)
        for x, y, s, fill, font, centred in self.texts:
            if isinstance(s, Image.Image):
                out.paste(s.convert("RGB"), (int(x), int(y)), s.split()[3])
                continue
            f = getattr(self, font)
            if centred:
                x -= d.textlength(s, font=f) / 2
            for ox, oy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                d.text((x + ox, y + oy), s, fill=(18, 18, 24), font=f)
            d.text((x, y), s, fill=fill, font=f)
        self.texts = []
        self.frames.append(out)

    def save(self, name):
        path = "%s/%s_%s.gif" % (ARGS.out, DATE, name)
        pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in self.frames]
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
        print("%s: %d frames, %.1f s, %.2f MB" % (path, len(pal), len(pal) * TPF / 60, os.path.getsize(path) / 1e6))
        if ARGS.contacts:
            pick = [self.frames[round(k * (len(self.frames) - 1) / 19)] for k in range(20)]
            w, h = pick[0].width // 2, pick[0].height // 2
            sheet = Image.new("RGB", (4 * w, 5 * h))
            for k, f in enumerate(pick):
                sheet.paste(f.resize((w, h), Image.LANCZOS), (k % 4 * w, k // 4 * h))
            sheet.save(os.path.join(ARGS.contacts, name + ".png"))

    # -------------------------------------------------------------------------------- vanilla's dust and the damage numbers
    def spray(self, x, y, w, h, kind, vx=0.0, vy=0.0, float_=True, life=26, scale=1.0):
        self.dust.append([x + self.rng.random() * w, y + self.rng.random() * h, vx, vy, kind, self.rng.randrange(3), life, float_, scale])

    def burst(self, x, y, count, speed, kinds, life=26):
        for i in range(count):
            a, k = self.rng.random() * math.tau, 0.35 + 0.65 * self.rng.random()
            self.spray(x - 4, y - 4, 8, 8, kinds[i % len(kinds)], math.cos(a) * speed * k, math.sin(a) * speed * k, kinds[i % len(kinds)] != 291, life)

    def number(self, x, y, s, fill=(255, 160, 80), font="big"):
        self.popups.append([x, y, 0, str(s), fill, font])

    def tick(self):
        for p in self.dust:
            p[0] += p[2]
            p[1] += p[3]
            if p[7]:
                p[2] *= 0.94
                p[3] *= 0.94
            else:
                p[3] += 0.14
            p[6] -= 1
        self.dust = [p for p in self.dust if p[6] > 0]
        for p in self.popups:
            p[2] += 1
            p[1] -= 0.9 if p[2] < 26 else 0.3
        self.popups = [p for p in self.popups if p[2] < 46]
        self.shake *= 0.9
        self.flash = 0.0 if self.flash < 0.01 else self.flash

    def draw_effects(self):
        sheet = vanilla("Dust")
        for x, y, _, _, kind, variant, life, _, scale in self.dust:
            fx, fy = kind % 100 * 10, kind // 100 * 30 + variant * 10
            src = sheet.crop((fx, fy, fx + 8, fy + 8))
            size = max(2, int(round(8 * scale * min(1.0, 0.4 + life / 22))))
            if size != 8:
                src = src.resize((size, size), Image.NEAREST)
            sx, sy = self.at(x, y)
            blit(self.img, src, sx - size / 2, sy - size / 2, add=0.9 if kind in (6, 61, 226) else 0.0)
        for x, y, _, s, fill, font in self.popups:
            self.say(x, y, s, fill, font)


# ================================================================================================
# the shader's frames
# ================================================================================================
class Blast:
    """MechBlast.Draw at every tick of a blast."""

    def __init__(self, radius, ticks, seed):
        self.radius, self.ticks, self.seed = radius, ticks, seed
        self.half = int(math.ceil((radius + BLAST_MARGIN) / 2)) * 2
        self.dir = os.path.join(ARGS.blast, "r%g_%d_%g" % (radius, ticks, seed))

    def path(self, kind, t):
        return os.path.join(self.dir, "%s%d.png" % (kind, t))

    def missing(self):
        """The harness jobs still to run, by mode."""
        jobs, size = {"quadst": [], "quads": []}, self.half * 2
        for t in range(self.ticks):
            for mode, kind, technique in (("quadst", "c", "MechCloud"), ("quads", "l", "MechLight")):
                if not os.path.exists(self.path(kind, t)):
                    jobs[mode].append("\t".join(str(v) for v in (
                        os.path.abspath("Assets/Effects/MechBlast.fxc"), technique, os.path.abspath(self.path(kind, t)), size, size, 255, 255, 255,
                        "uProgress=%.4f" % (t / self.ticks), "uRadius=%g" % self.radius, "uQuad=%d" % size, "uSeed=%g" % self.seed, "uCalm=0")))
        return jobs

    def draw(self, scene, x, y, t):
        t = int(t)
        if not 0 <= t < self.ticks:
            return
        sx, sy = scene.at(x, y)
        left, top = snap(sx) - self.half, snap(sy) - self.half
        for kind in "cl":
            key = self.path(kind, t)
            if key not in CACHE:
                CACHE[key] = load(key)
        blit(scene.img, CACHE[self.path("c", t)], left, top)
        light = CACHE[self.path("l", t)].copy()
        light.putalpha(255)
        blit(scene.img, light, left, top, add=1.0)


def render_blasts(blasts):
    os.makedirs(ARGS.blast, exist_ok=True)
    jobs = {"quadst": [], "quads": []}
    for b in blasts:
        os.makedirs(b.dir, exist_ok=True)
        for mode, lines in b.missing().items():
            jobs[mode] += lines
    if not any(jobs.values()):
        return
    if not ARGS.harness:
        sys.exit("%d shader frames are missing from %s: name the FNA harness with --harness" % (sum(map(len, jobs.values())), ARGS.blast))
    running = []
    for mode, lines in jobs.items():
        if lines:
            path = os.path.abspath(os.path.join(ARGS.blast, mode + ".txt"))
            open(path, "w", encoding="utf-8").write("\n".join(lines))
            running.append(subprocess.Popen([ARGS.harness, mode, path], stdout=subprocess.DEVNULL))
    for p in running:
        if p.wait():
            sys.exit("the FNA harness failed")


# ================================================================================================
# the Core's research (MechactusCoreChain) and the mech (MechactusFormPlayer, MechactusFormLayer)
# ================================================================================================
DURATION, PLATES, HOMING, POINTY, UPGRADED, SPIKED, BLOW = range(7)


class Chain:
    def __init__(self, *nodes):
        self.nodes = nodes

    def has(self, node):
        return node in self.nodes

    @property
    def spike(self):
        return int(C["SpikeDamage"] + len(self.nodes) * R["CoreSpikeDamagePerNode"])

    @property
    def life(self):
        return int(C["MechLife"] + self.has(PLATES) * R["CorePlatesLife"] + self.has(UPGRADED) * R["CoreUpgradedLife"] + self.has(BLOW) * R["CoreSelfDestructLife"])

    @property
    def armor(self):
        return int(C["MechArmor"] + self.has(PLATES) * R["CorePlatesArmor"] + self.has(UPGRADED) * R["CoreUpgradedArmor"] + self.has(BLOW) * R["CoreSelfDestructArmor"])

    @property
    def needles(self):
        return int(R["CoreSpikedNeedles"] if self.has(SPIKED) else C["BurstCount"])

    @property
    def burst(self):
        return int(round(self.spike * BURST_MULT * (SPIKED_BURST if self.has(SPIKED) else 1)))

    @property
    def nuke(self):
        return int(R["CoreHomingNukeDamage"] if self.has(HOMING) else C["NukeDamage"])

    @property
    def nuke_radius(self):
        return (R["CoreHomingNukeRadiusTiles"] if self.has(HOMING) else C["NukeRadiusTiles"]) * 16


def cell(sheet, frame, columns, w, h):
    x, y = frame % columns * (w + 2), frame // columns * (h + 2)
    return sheet.crop((x, y, x + w, y + h))


class Mech:
    def __init__(self, x, chain, face=1):
        self.x, self.y, self.vx, self.vy, self.face, self.chain = x, 0.0, 0.0, 0.0, face, chain
        self.aim, self.firing, self.fire_clock = P["RestAim"], False, C["SlowestSpikeInterval"]
        self.near, self.flash, self.walk = False, 0, 0.0
        self.spin = self.drum = 0.0                          # the miniguns' speed, 0 to 1, and their drum's turn in phases
        self.nuke = self.rail = 0
        self.land, self.air, self.rocket, self.rocket_time, self.rocket_delay = 0, False, False, 0, 0
        self.life, self.t = chain.life, 0

    # vanilla's movement (decompiled Player.Update): a run of 3 px a tick, a 15-tick jump, the Lightning Boots' thrust
    def move(self, world, want, jump=False, thrust=False):
        self.vx += max(-0.12, min(0.12, want - self.vx))
        self.x += self.vx
        if self.y >= world.ground(self.x) and not jump and self.vy >= 0:
            self.y, self.vy = world.ground(self.x), 0.0
            self.rocket_time, self.rocket_delay, self.rocket = F_ROCKET, 0, False
            return
        if jump:
            self.vy = -5.01
        elif thrust and self.rocket_delay == 0 and self.rocket_time > 0:
            self.rocket_time -= 1
            self.rocket_delay = 10
        self.rocket = self.rocket_delay > 0
        if self.rocket:
            self.rocket_delay -= 1
            self.vy -= 0.1
            if self.vy > 0:
                self.vy -= 0.5
            elif self.vy > -5.01 * 0.5:
                self.vy -= 0.1
            self.vy = max(self.vy, -5.01 * 1.5)
        elif not jump:
            self.vy = min(10.0, self.vy + 0.4)
        self.y += self.vy
        if self.vy > 0 and self.y >= world.ground(self.x):
            self.y, self.vy = world.ground(self.x), 0.0

    def tick(self):
        self.t += 1
        if self.vy != 0:
            self.air, self.land = True, 0
        else:
            if self.air:
                self.air, self.land = False, int(P["LandTicks"])
            elif self.land > 0:
                self.land -= 1
            self.walk = (self.walk + min(abs(self.vx) * F["WalkFrames"] / F["WalkCycle"], P["MaxStep"])) % F["WalkFrames"]
        self.flash = max(0, self.flash - 1)
        self.nuke, self.rail = max(0, self.nuke - 1), max(0, self.rail - 1)

    def aim_at(self, x, y):
        self.face = 1 if x >= self.x else -1
        dy, dx = y - (self.y - 27), max(1.0, (x - self.x) * self.face)
        self.aim = max(F["AimMin"], min(F["AimMax"], math.degrees(math.atan2(dy, dx))))

    @property
    def frame(self):
        if self.vy != 0:
            if self.rocket:
                return int(F["Rocket"] + self.t // 3 % F["RocketFrames"])
            return int(F["Jump"] if self.vy < 0 else F["Fall"])
        if self.land > 0:
            return int(F["Land"])
        if abs(self.vx) > 0.4:
            return int(F["Walk"]) + min(int(self.walk), int(F["WalkFrames"]) - 1)
        return int(F["Idle"] + self.t // F["IdleTicks"] % F["IdleFrames"])

    def aim_index(self):
        return max(0, min(int(F["Aims"]) - 1, int(round((self.aim - F["AimMin"]) / F["AimStep"]))))

    def rig(self, x, y):
        f = self.frame
        return self.x - self.face * (x + T["RideX"][f]), self.y + y + T["RideY"][f]

    def muzzle(self, near):
        i, side = self.aim_index(), "Near" if near else "Far"
        return self.rig(T[side + "MuzzleX"][i], T[side + "MuzzleY"][i])

    def direction(self, spread=0.0):
        a = math.radians(self.aim + spread)
        return self.face * math.cos(a), math.sin(a)

    @property
    def rate(self):
        """Spikes a tick at the guns' present speed."""
        return 1 / C["SlowestSpikeInterval"] + (1 / C["SpikeInterval"] - 1 / C["SlowestSpikeInterval"]) * self.spin

    def shoot(self):
        """Once a tick (TurnGuns): the guns wind up or down; the owner's next spike if one is due: (x, y, vx, vy)."""
        self.spin = max(0.0, min(1.0, self.spin + (1 if self.firing else -1) / C["SpinUpTicks"]))
        if self.spin > 0:
            self.drum = (self.drum + P["SlowestTurn"] + (P["FullTurn"] - P["SlowestTurn"]) * self.spin) % F["Spins"]
        self.fire_clock = min(C["SlowestSpikeInterval"], self.fire_clock + 1)
        if not self.firing or self.fire_clock < math.ceil(1 / self.rate - 0.01):
            return None
        self.fire_clock = 0
        self.near = not self.near
        self.flash = int(P["ShotFlashTicks"])
        (x, y), (dx, dy) = self.muzzle(self.near), self.direction(RNG.uniform(-2, 2))
        return x, y, dx * C["SpikeSpeed"], dy * C["SpikeSpeed"]

    def rack_frame(self):
        if self.nuke <= 0:
            return 0
        rise = P["RackRiseTicks"]
        return -1 if self.nuke > rise else int(1 + (self.nuke - 1) * (F["RackFrames"] - 1) // rise)

    def draw(self, scene, bars=True):
        sx, sy = scene.at(self.x, self.y)
        ax, ay, f, flip = snap(sx), snap(sy), self.frame, self.face == 1
        rx, ry = ax + T["RideX"][f] * -self.face, ay + T["RideY"][f]

        def layer(name, frame, columns, pre, at, glow=False):
            w, h, ox, oy = (int(F[pre + k]) for k in (("CellW", "CellH", "OriginX", "OriginY") if pre else ("CellWidth", "CellHeight", "OriginX", "OriginY")))
            c = cell(SHEET[name], frame, columns, w, h)
            blit(scene.img, ImageOps.mirror(c) if flip else c, at[0] - (w - ox if flip else ox), at[1] - oy)

        def kick(near):
            if self.flash <= 2 or near != self.near:
                return rx, ry
            a = math.radians(self.aim)
            return rx + round(-math.cos(a)) * 2 * self.face, ry + round(-math.sin(a)) * 2

        rack, i = self.rack_frame(), self.aim_index()
        if rack >= 0:
            layer("_Rack", rack, int(F["RackFrames"]), "Rack", (rx, ry))
        for name in ("_Far", "_FarGlow"):
            layer(name, i, int(F["FarColumns"]), "Far", kick(False))
        for name in ("", "_Glow"):
            layer(name, f, int(F["Columns"]), "", (ax, ay))
        for name in ("_Near", "_NearGlow"):
            layer(name, int(i * F["Spins"] + int(self.drum)), int(F["NearColumns"]), "Near", kick(True))
        if self.flash > 0:
            sheet, k = SHEET["_Flash"], 2 - (self.flash - 1) // 2
            h = (sheet.height - 4) // 3
            mx, my = scene.at(*self.muzzle(self.near))
            blit(scene.img, sheet.crop((0, k * (h + 2), sheet.width, k * (h + 2) + h)), snap(mx - sheet.width // 2), snap(my - h // 2), add=1.0)
        if bars:
            self.draw_bars(scene, ax - 20, ay + 6)

    def draw_bars(self, scene, x, y):
        d, back = ImageDraw.Draw(scene.img), (12, 40, 22, 255)

        def bar(x, y, w, h, share, fill):
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=back)
            filled = int(round(w * max(0.0, min(1.0, share)) / 2)) * 2
            if filled:
                if share < 1 and h == 2:
                    fill = tuple(int(a + (b - a) * 0.55) for a, b in zip(back, fill))
                d.rectangle([x, y, x + filled - 1, y + h - 1], fill=tuple(fill[:3]) + (255,))

        bar(x, y, 40, 4, self.life / self.chain.life, (140, 228, 88))
        rail = self.chain.has(UPGRADED)
        bar(x, y + 6, 18 if rail else 40, 2, 1 - self.nuke / C["NukeCooldownTicks"], (255, 199, 90))
        if rail:
            bar(x + 22, y + 6, 18, 2, 1 - self.rail / C["RailCooldownTicks"], (212, 255, 138))


F_ROCKET = 7                                                 # vanilla's rocketTimeMax, ten ticks of thrust each
RNG = random.Random(3)


# ================================================================================================
# enemies and shots
# ================================================================================================
class Foe:
    """A vanilla walker: Mummy (NPC_78) or Basilisk (NPC_532)."""
    KIND = {"mummy": ("NPC_78", 16, 18, 40, 2, 15, 5), "basilisk": ("NPC_532", 8, 44, 26, 0, 8, 6)}

    def __init__(self, x, kind="mummy", speed=0.0, face=-1, life=400):
        self.x, self.speed, self.face, self.life, self.kind = x, speed, face, life, kind
        self.t, self.gone, self.push = RNG.randrange(40), False, 0.0
        self.world = None

    @property
    def y(self):
        return self.world.ground(self.x) if self.world else 0

    @property
    def box(self):
        _, _, w, h, *_ = self.KIND[self.kind]
        return self.x - w / 2, self.y - h, self.x + w / 2, self.y

    @property
    def center(self):
        x0, y0, x1, y1 = self.box
        return (x0 + x1) / 2, (y0 + y1) / 2

    def touches(self, x, y, half=4):
        x0, y0, x1, y1 = self.box
        return not self.gone and x0 - half < x < x1 + half and y0 - half < y < y1 + half

    def tick(self):
        self.t += 1
        self.push *= 0.85
        self.x += self.speed * self.face + self.push

    def draw(self, scene):
        if self.gone:
            return
        name, count, _, _, first, last, ticks = self.KIND[self.kind]
        sheet = vanilla(name)
        h = sheet.height // count
        k = first + (self.t // ticks) % (last - first) if self.speed else (0 if self.kind == "mummy" else 0)
        src = sheet.crop((0, k * h, sheet.width, (k + 1) * h))
        bottom = sheet.crop((0, 0, sheet.width, h)).getbbox()[3]
        sx, sy = scene.at(self.x, self.y)
        blit(scene.img, ImageOps.mirror(src) if self.face == 1 else src, snap(sx) - sheet.width // 2, snap(sy) + 2 - bottom)

    def hit(self, scene, damage, big=False):
        x0, y0, _, _ = self.box
        if big:
            scene.number(self.x + RNG.uniform(-14, 14), y0 - 30 - RNG.uniform(0, 10), damage, (255, 90, 30), "huge")
        else:
            scene.number(self.x + RNG.uniform(-20, 20), y0 - 4, damage, (255, 170, 90), "small")
        self.life -= damage
        if self.life <= 0 and not self.gone:
            self.gone = True
            scene.burst(*self.center, 16, 3.5, (32, 31, 32), 30)


def heading(vx, vy):
    return int(round(math.atan2(vy, vx) / math.tau * N["Headings"])) % int(N["Headings"])


def needle_cell(row):
    step = int(N["Cell"] + N["Gap"])
    return NEEDLE.crop((0, row * step, int(N["Cell"]), row * step + int(N["Cell"])))


class Needles:
    """StickingNeedle and MechactusCoreSpike, line for line: fly, stick, burst, and (Pointy) home."""

    def __init__(self, chain, world, foes, mech=None):
        self.chain, self.world, self.foes, self.mech, self.all = chain, world, foes, mech, []

    def fire(self, x, y, vx, vy):
        self.all.append({"s": 0, "x": x, "y": y, "vx": vx, "vy": vy, "left": 90, "host": None, "skip": None, "age": 0, "row": heading(vx, vy)})

    def stuck_in(self, foe):
        return [n for n in self.all if n["s"] == 1 and n["host"] is foe]

    def fling(self, n, angle):
        n.update(s=2, vx=math.cos(angle) * N["FlingSpeed"], vy=math.sin(angle) * N["FlingSpeed"], age=0, skip=n["host"],
                 left=(Q["PopTicks"] + Q["HomeTicks"]) if self.chain.has(POINTY) else N["FlingTicks"])
        n["prey"] = self.pick(n["host"]) if self.chain.has(POINTY) else None

    def pick(self, host):
        others = [f for f in self.foes if f is not host and not f.gone and math.dist(f.center, host.center if host else (0, 0)) < Q["HomeReach"]]
        return RNG.choice(others) if others else (host if host and not host.gone else None)

    def tick(self, scene):
        homing = self.chain.has(POINTY)
        for n in list(self.all):
            if n["s"] == 1:
                foe = n["host"]
                if foe.gone:
                    self.fling(n, RNG.random() * math.tau)
                    continue
                n["x"], n["y"] = foe.center[0] + n["vx"], foe.center[1] + n["vy"]
                continue
            if n["s"] == 2 and homing:
                n["age"] += 1
                if n["age"] < Q["PopTicks"]:
                    n["vx"] *= 0.93
                    n["vy"] *= 0.93
                elif n["prey"] and not n["prey"].gone:
                    if n["age"] == Q["PopTicks"]:
                        n["skip"] = None if n["prey"] is n["skip"] else n["skip"]
                    cx, cy = n["prey"].center
                    far = math.hypot(cx - n["x"], cy - n["y"]) or 1.0
                    k = 0.22 if n["age"] < Q["PopTicks"] + 6 else 0.4
                    n["vx"] += ((cx - n["x"]) / far * Q["HomeSpeed"] - n["vx"]) * k
                    n["vy"] += ((cy - n["y"]) / far * Q["HomeSpeed"] - n["vy"]) * k
            n["x"] += n["vx"]
            n["y"] += n["vy"]
            n["row"] = heading(n["vx"], n["vy"])
            n["left"] -= 1
            if n["left"] <= 0 or (self.world.solid(n["x"], n["y"]) and not (n["s"] == 2 and homing)):
                self.all.remove(n)
                scene.spray(n["x"] - 2, n["y"] - 4, 4, 4, 40, float_=False, life=12)
                continue
            for foe in self.foes:
                if foe is n["skip"] or not foe.touches(n["x"], n["y"]):
                    continue
                foe.hit(scene, self.chain.spike)
                if n["s"] == 2 or foe.gone:
                    self.all.remove(n)
                else:
                    self.stick(scene, n, foe)
                break

    def stick(self, scene, n, foe):
        cx, cy = foe.center
        n.update(s=1, host=foe, vx=(n["x"] - cx) * N["Embed"], vy=(n["y"] - cy) * N["Embed"])
        mine = self.stuck_in(foe)
        if len(mine) < self.chain.needles:
            return
        base = RNG.random() * math.tau
        for i, m in enumerate(mine):
            self.fling(m, base + i / len(mine) * math.tau + RNG.uniform(-0.22, 0.22))
        scene.burst(*foe.center, 7, 3.2, (40,), 20)
        foe.hit(scene, self.chain.burst, big=True)
        if self.chain.has(SPIKED) and self.mech:
            cool = R["CoreSpikedCooldownTicks"]
            self.mech.nuke, self.mech.rail = max(0, self.mech.nuke - cool), max(0, self.mech.rail - cool)

    def draw(self, scene):
        for n in self.all:
            sx, sy = scene.at(n["x"], n["y"])
            blit(scene.img, needle_cell(n["row"]), round(sx) - 9, round(sy) - 9)


class Missile:
    """MechactusCoreNuke: the arc, the homing, the blast and its six needles."""

    def __init__(self, mech, target, foes, blast, needles):
        self.start = mech.rig(F["RackX"], F["RackY"])
        self.goal, self.foes, self.chain, self.blast, self.needles = list(target), foes, mech.chain, blast, needles
        self.flight = max(24.0, min(72.0, math.dist(self.start, target) / 9))
        self.x, self.y = self.start
        self.age, self.boom, self.angle = 0, 0, 0.0
        near = [f for f in foes if not f.gone and math.dist(f.center, target) < Q["LockReach"]]
        self.quarry = min(near, key=lambda f: math.dist(f.center, target)) if near and self.chain.has(HOMING) else None

    @property
    def done(self):
        return self.boom > Q["BoomTicks"]

    def tick(self, scene, world):
        if self.boom:
            self.boom += 1
            return
        if self.quarry and not self.quarry.gone:
            for k in (0, 1):
                self.goal[k] += (self.quarry.center[k] - self.goal[k]) * 0.25
        self.age += 1
        u = min(1.0, self.age / self.flight)
        x = self.start[0] + (self.goal[0] - self.start[0]) * u
        y = self.start[1] + (self.goal[1] - self.start[1]) * u - math.sin(u * math.pi) * Q["ArcHeight"]
        self.angle = math.degrees(math.atan2(y - self.y, x - self.x)) + 90
        if self.age % 2 == 0:
            scene.spray(self.x - 3, self.y - 3, 6, 6, 6 if self.age % 4 == 0 else 31, -(x - self.x) * 0.2, -(y - self.y) * 0.2, life=20)
        self.x, self.y = x, y
        if u >= 1 or (u > 0.25 and world.solid(x, y + 4)):
            self.boom = 1
            r = self.chain.nuke_radius
            scene.burst(x, y, 16, 3 + r / 26, (291, 61, 6), 28)
            scene.shake = max(scene.shake, 4)
            for f in self.foes:
                x0, y0, x1, y1 = f.box
                if not f.gone and math.dist((x, y), (max(x0, min(x1, x)), max(y0, min(y1, y)))) <= r:
                    f.hit(scene, self.chain.nuke, big=True)
            for i in range(int(Q["Spikes"])):
                a = math.radians(-160 + i * 140 / (Q["Spikes"] - 1))
                self.needles.fire(x, y - 8, math.cos(a) * 9, math.sin(a) * 9)

    def draw(self, scene):
        if self.boom:
            self.blast.draw(scene, self.x, self.y, self.boom - 1)
            return
        h = NUKE.height // 2 - 2
        k = self.age // 4 % 2
        src = NUKE.crop((0, k * (h + 2), NUKE.width, k * (h + 2) + h)).rotate(-self.angle, expand=True, resample=Image.NEAREST)
        sx, sy = scene.at(self.x, self.y)
        blit(scene.img, src, round(sx) - src.width // 2, round(sy) - src.height // 2)


def tinted(src, rgb):
    r, g, b, a = src.split()
    return Image.merge("RGBA", tuple(c.point(lambda v, k=k: v * k // 255) for c, k in zip((r, g, b), rgb)) + (a,))


def const_of(path, name):
    return float(re.search(r"\b" + name + r"\s*=\s*([\d.]+)f?", open(path, encoding="utf-8").read()).group(1))


class Rail:
    """MechactusCoreRail: 66 px a tick, five enemies, stopped by blocks."""

    def __init__(self, scene, mech, foes):
        self.x, self.y = mech.muzzle(False)
        dx, dy = mech.direction()
        self.vx, self.vy, self.foes = dx * Q["Speed"], dy * Q["Speed"], list(foes)
        self.left, self.live = int(C["RailTargets"]), True
        mech.rail, mech.near, mech.flash = int(C["RailCooldownTicks"]), False, int(P["ShotFlashTicks"])
        for _ in range(14):
            k = scene.rng.uniform(1, 7)
            scene.spray(self.x - 4, self.y - 4, 8, 8, 61 if _ % 2 else 31, dx * k + scene.rng.uniform(-1.6, 1.6), dy * k + scene.rng.uniform(-1.6, 1.6))
        scene.shake = max(scene.shake, 4)

    def tick(self, scene, world, updates=3):
        if not self.live:
            return
        for _ in range(updates):
            self.x += self.vx
            self.y += self.vy
            scene.spray(self.x - 2, self.y - 2, 4, 4, 61, self.vx * 0.04, self.vy * 0.04, life=30, scale=1.5)
            for f in list(self.foes):
                if f.touches(self.x, self.y, 11):
                    self.foes.remove(f)
                    f.hit(scene, int(C["RailDamage"]), big=True)
                    self.left -= 1
                    if self.left <= 0:
                        self.live = False
                        break
            if world.solid(self.x, self.y):
                self.live = False
            if not self.live:
                scene.burst(self.x, self.y, 8, 3, (40, 61), 20)
                return

    def draw(self, scene):
        if not self.live:
            return
        src, n = needle_cell(heading(self.vx, self.vy)), math.hypot(self.vx, self.vy)
        sx, sy = scene.at(self.x, self.y)
        lime = tinted(src, (140, 255, 90))
        for k in range(int(Q["TrailCopies"]), 0, -1):
            fade = 1 - k / (Q["TrailCopies"] + 1)
            x, y = round(sx - self.vx / n * Q["TrailStep"] * k) - 9, round(sy - self.vy / n * Q["TrailStep"] * k) - 9
            blit(scene.img, src, x, y, alpha=fade)
            blit(scene.img, lime, x, y, add=fade)
        blit(scene.img, src, round(sx) - 9, round(sy) - 9)


class Husk:
    """MechactusHusk: the fuse, the blast, the ring of needles, the parts and the smoke."""

    def __init__(self, mech, blast):
        self.x, self.y, self.vx, self.vy, self.face = mech.x, mech.y, mech.vx * 0.35, 0.0, mech.face
        self.age, self.blast, self.parts, self.smoke = 0, blast, [], []

    def part(self, name, vx, vy):
        self.parts.append([self.x + RNG.uniform(-8, 8), self.y - 21 + RNG.uniform(-16, 16), vx, vy, load(MB + "Gores/%s.png" % name), RNG.uniform(-9, 9), 0.0])

    def tick(self, scene, world, foes):
        self.age += 1
        fuse = U["FuseTicks"]
        if self.age == 1:
            self.part("MechForm_GoreHat", -self.face * 1.6, -7)
        if self.age < fuse:
            self.vy = min(12, self.vy + 0.4)
            self.vx *= 0.97
            self.x += self.vx
            self.y = min(world.ground(self.x), self.y + self.vy)
            scene.spray(self.x - 18, self.y - 72, 36, 52, 61 if RNG.random() < 0.33 else 31, RNG.uniform(-1, 1), -RNG.uniform(1, 2.6))
        elif self.age == fuse:
            r, cy = U["SelfDestructRadiusTiles"] * 16, self.y - 21
            scene.burst(self.x, cy, 66, 3 + r / 26, (291, 61, 6), 34)
            scene.shake = 15
            for k, name in enumerate(("Head", "Chest", "Shoulder", "Shoulder", "Gun", "Rifle", "Leg", "Leg")):
                self.part("MechForm_Gore" + name, (-1 if k % 2 == 0 else 1) * RNG.uniform(0.3, 1) * 9, -RNG.uniform(0.5, 1.1) * 9)
            for i in range(14):
                a = i * math.tau / 14 + RNG.uniform(-0.2, 0.2)
                far, k = r * RNG.uniform(0.15, 0.6), RNG.uniform(0.8, 2.4)
                self.smoke.append([self.x + math.cos(a) * far, cy + math.sin(a) * far, math.cos(a) * k, math.sin(a) * k - 0.8, RNG.choice(("Gore_61", "Gore_62", "Gore_63")), 0])
            for f in foes:
                x0, y0, x1, y1 = f.box
                if not f.gone and math.dist((self.x, cy), (max(x0, min(x1, self.x)), max(y0, min(y1, cy)))) <= r:
                    f.hit(scene, int(U["SelfDestructDamage"]), big=True)
        scene.flash = 0.95 * max(0.0, 1 - (self.age - fuse) / 14) ** 2 if self.age >= fuse else 0.0
        for p in self.parts:
            p[3] = min(16, p[3] + 0.2)
            p[0] += p[2]
            p[1] += p[3]
            p[6] += p[5]
            if p[1] > world.ground(p[0]) - 8 and p[3] > 0:
                p[1], p[2], p[3], p[5] = world.ground(p[0]) - 8, p[2] * 0.6, 0.0, p[5] * 0.4
        for s in self.smoke:
            s[0] += s[2]
            s[1] += s[3]
            s[2] *= 0.97
            s[5] += 1

    def draw(self, scene):
        fuse = U["FuseTicks"]
        for x, y, _, _, src, _, turn in self.parts:
            piece = src.rotate(-turn, expand=True, resample=Image.NEAREST)
            sx, sy = scene.at(x, y)
            blit(scene.img, piece, sx - piece.width / 2, sy - piece.height / 2)
        if self.age < fuse:
            burnt = self.age / fuse
            flashing = self.age > fuse - 4 or (self.age * (0.10 + 0.007 * self.age)) % 1 < 0.5
            k = 0 if not flashing else min(1 + int(burnt * (F["HuskFrames"] - 1)), int(F["HuskFrames"]) - 1)
            w, h = int(F["HuskCellW"]), int(F["HuskCellH"])
            c = SHEET["_Husk"].crop((k * (w + 2), 0, k * (w + 2) + w, h))
            flip = self.face == 1
            sx, sy = scene.at(self.x, self.y)
            shake = 2 if burnt > 0.4 and self.age // 2 % 2 == 0 else 0
            blit(scene.img, ImageOps.mirror(c) if flip else c, snap(sx) - (w - F["HuskOriginX"] if flip else F["HuskOriginX"]) + shake, snap(sy) - F["HuskOriginY"])
            return
        after = self.age - fuse
        for x, y, _, _, name, age in self.smoke:
            sx, sy = scene.at(x, y)
            if age < 60:
                blit(scene.img, vanilla(name), sx - 17, sy - 17, alpha=0.75 * (1 - age / 60))
        self.blast.draw(scene, self.x, self.y - 21, after)
        if after < U["NeedleTicks"]:
            k = 1 - after / U["NeedleTicks"]
            reach = U["SelfDestructRadiusTiles"] * 16 * 1.06 * (1 - k * k)
            for i in range(16):
                a = i * math.tau / 16
                for copy in (2, 1, 0):
                    far = reach - copy * 14
                    sx, sy = scene.at(self.x + math.cos(a) * far, self.y - 21 + math.sin(a) * far)
                    src = needle_cell(i)
                    blit(scene.img, src if copy == 0 else tinted(src, (140, 255, 90)), round(sx) - 9, round(sy) - 9, add=0.0 if copy == 0 else 0.7 - copy * 0.2)


def draw_player(scene, x, y, face=1, alpha=1.0):
    if "player" not in CACHE:
        CACHE["player"] = polished_player()
    src = CACHE["player"]
    sx, sy = scene.at(x, y)
    bottom = src.getbbox()[3]
    blit(scene.img, src if face == 1 else ImageOps.mirror(src), snap(sx) - src.width // 2, snap(sy) + 2 - bottom, alpha=alpha)


def buff_row(scene, icons, y=64):
    """Vanilla's buff bar: (icon, time)."""
    for k, (icon, left) in enumerate(icons):
        scene.icon(icon, 12 + k * 46, y)
        scene.label(12 + k * 46, y + 34, left)


# ================================================================================================
# the scenes
# ================================================================================================
def scene_form(blasts):
    """Into the mech, its walk, its flight onto a ledge, then both weapons at once."""
    ledge = 33
    world = World([0] * ledge + [-9] * 60)
    scene, chain = Scene(400, 240, 2, 200), Chain()
    mech = Mech(120, chain)
    foes = [Foe(ledge * 16 + 330, speed=0.55, life=900), Foe(ledge * 16 + 392, speed=0.5, life=900)]
    for f in foes:
        f.world = world
    needles, missile = Needles(chain, world, foes, mech), None
    form_buff, recharge = load(MF + "MechactusFormBuff.png"), 0
    into, scene.cam = 34, [0.0, 0.0]
    for t in range(588):
        if t == into:
            scene.burst(mech.x, -24, 26, 4.5, (61, 31, 291), 26)
        if t > into:
            jump = 200 <= t < 209
            thrust = 209 <= t < 238
            mech.move(world, 3.0 if 78 <= t < 292 else 0.0, jump, thrust)
            mech.firing = 338 <= t < 560
            target = next((f for f in foes if not f.gone), None)
            if mech.firing and target:
                mech.aim_at(*target.center)
            shot = mech.shoot()
            if shot:
                needles.fire(*shot)
            if t == 424 and target:
                missile = Missile(mech, target.center, foes, blasts["nuke"], needles)
                mech.nuke = int(C["NukeCooldownTicks"])
            if mech.rocket and t % 2 == 0:
                foot = t // 2 % 2
                x, y = mech.x - mech.face * T["JetX"][foot], mech.y + T["JetY"][foot]
                scene.spray(x - 3, y - 3, 6, 6, 61 if RNG.random() < 0.67 else 31, RNG.uniform(-0.7, 0.7), 3.4, life=20)
            mech.tick()
        for f in foes:
            if t > 300 and not f.gone and f.x > mech.x + 120:
                f.tick()
        needles.tick(scene)
        if missile:
            missile.tick(scene, world)
        scene.tick()
        want = (max(0.0, mech.x - 120), min(0.0, mech.y + 8)) if t <= 292 else (ledge * 16 - 30, world.heights[-1] * 16)
        for k, ease in ((0, 0.09), (1, 0.09 if t < 200 or t > 292 else 0.28)):
            scene.cam[k] += (want[k] - scene.cam[k]) * ease
        if t % TPF:
            continue
        scene.start(world)
        for f in foes:
            f.draw(scene)
        if t <= into:
            draw_player(scene, mech.x, 0)
        else:
            mech.draw(scene)
        needles.draw(scene)
        if missile and not missile.done:
            missile.draw(scene)
        scene.draw_effects()
        if t <= into:
            title, sub = "Mechactus Core, 0.66.0", "the player, with On Fire!, Poisoned and Bleeding"
            buff_row(scene, [(vanilla("Buff_%d" % b), "%d s" % s) for b, s in ((24, 5), (20, 8), (30, 11))])
        else:
            left = int(C["FormSeconds"]) - (t - into) // 60
            buff_row(scene, [(form_buff, "%d s" % left)])
            if t < 200:
                title, sub = "Transformed: every debuff is gone", "%d health, %d armor of its own" % (chain.life, chain.armor)
            elif t < 330:
                title, sub = "Rocket flight, like Lightning Boots", "no wings, even when some are worn"
            elif t < 338 + C["SpinUpTicks"]:
                title, sub = "The miniguns wind up", "%.1f spikes a second" % (mech.rate * 60 if mech.firing else 0)
            else:
                title, sub = "Spikes and missile at the same time", "hold left click, right click any time; the thin bar is its reload"
        scene.label(12, 10, title, (235, 250, 190), "huge")
        scene.label(12, 40, sub)
        scene.push()
    scene.save("artifact-mechactus-form")


def scene_spin(blasts):
    """The miniguns' wind-up: held, let go for a moment, held again, let go; the rate over time and every spike under it."""
    scene, world, chain = Scene(320, 166, 3, 146), World([0] * 60), Chain()
    held = ((18, 168), (204, 258))
    total, panel = 330, 172
    mech, shots, rates, spikes = Mech(66, chain), [], [], []
    ink, dim, faint, lime = (238, 241, 243), (127, 135, 148), (52, 54, 64), (212, 255, 138)
    font = ImageFont.truetype(FONT, 14)
    full = held[0][0] + int(C["SpinUpTicks"]) - 1            # the first tick at full speed
    left, right, top, base = 78, 936, scene.h * 3 + 38, scene.h * 3 + 122

    def spot(t, v=0.0):
        return left + (right - left) * t / total, base - (base - top) * v / 10

    for t in range(total):
        mech.move(world, 0.0)
        mech.firing = any(a <= t < b for a, b in held)
        mech.aim = 0.0
        shot = mech.shoot()
        if shot:
            shots.append(list(shot))
            spikes.append(t)
        mech.tick()
        rates.append((mech.firing, mech.rate * 60))
        for s in shots:
            s[0] += s[2]
            s[1] += s[3]
        shots = [s for s in shots if s[0] < scene.w + 20]
        scene.tick()
        if t % TPF:
            continue
        scene.start(world)
        mech.draw(scene, bars=False)
        for x, y, vx, vy in shots:
            sx, sy = scene.at(x, y)
            blit(scene.img, needle_cell(heading(vx, vy)), round(sx) - 9, round(sy) - 9)
        scene.label(250, 12, "The miniguns wind up over %.2f s" % (C["SpinUpTicks"] / 60), (235, 250, 190), "huge")
        scene.label(250, 44, "left click held" if mech.firing else "let go: they wind down as slowly, so a short pause keeps the speed"
                    if spikes else "")
        scene.push()
        # the rate under the scene: a quiet scale, the line so far (grey: let go, the rate they would go on at), a mark for every spike
        whole = Image.new("RGB", (scene.w * 3, scene.h * 3 + panel), (18, 18, 24))
        whole.paste(scene.frames[-1], (0, 0))
        d = ImageDraw.Draw(whole)
        d.text((left, top - 28), "spikes a second (simulated)", fill=ink, font=font)
        for v in (0, 5, 10):
            d.line([spot(0, v), spot(total, v)], fill=faint if v else (92, 96, 108))
            d.text((left - 10 - d.textlength(str(v), font=font), spot(0, v)[1] - 9), str(v), fill=dim, font=font)
        for y, s in ((base + 5, "spikes"), (base + 24, "held")):
            d.text((left - 10 - d.textlength(s, font=font), y), s, fill=dim, font=font)
        if t >= full:
            x = spot(full)[0]
            for y in range(top, base, 8):
                d.line([x, y, x, y + 3], fill=dim)
            d.text((x + 8, base - 24), "full speed after %.2f s" % (C["SpinUpTicks"] / 60), fill=ink, font=font)
        begin = held[0][0]
        while begin <= t:                                    # stretches of the line: held (lime) or let go (grey)
            end = begin
            while end + 1 <= t and rates[end + 1][0] == rates[begin][0]:
                end += 1
            on = rates[begin][0]
            if end > begin:
                d.line([spot(k, rates[k][1]) for k in range(begin, end + 1)], fill=lime if on else (92, 96, 108), width=3 if on else 2)
            if on:
                d.rectangle([spot(begin)[0], base + 31, spot(end)[0], base + 34], fill=dim)
            begin = end + 1
        if t >= held[0][0]:
            x, y = spot(t, rates[t][1])
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=lime if mech.firing else dim, outline=(18, 18, 24))
        for k in spikes:
            d.line([spot(k)[0], base + 8, spot(k)[0], base + 20], fill=lime, width=2)
        scene.frames[-1] = whole
    print("  spikes at", [k - held[0][0] for k in spikes if k < held[1][0]], "after the pause", [k - held[1][0] for k in spikes if k >= held[1][0]])
    scene.save("artifact-mechactus-spin-up")


def scene_needles(blasts):
    """The needles stick and burst: the plain Core, then Pointy and Spiked with a second enemy near, then alone."""
    scene = Scene(400, 220, 2, 178)
    world = World([0] * 60)
    acts = (
        (Chain(), 176, "They stick and stack like the Cak-ti's", (276,)),
        (Chain(DURATION, PLATES, POINTY, UPGRADED, SPIKED), 200, "Pointy + Spiked: %d burst, and they home", (232, 356)),
        (Chain(DURATION, PLATES, POINTY, UPGRADED, SPIKED), 176, "Alone, they come back to the same one", (276,)),
    )
    for chain, length, title, places in acts:
        mech = Mech(74, chain)
        foes = [Foe(x, life=99999) for x in places]
        needles = Needles(chain, world, foes, mech)
        for t in range(length):
            mech.move(world, 0.0)
            mech.firing = 14 <= t < length - 44
            mech.aim_at(*foes[0].center)
            shot = mech.shoot()
            if shot:
                needles.fire(*shot)
            mech.tick()
            needles.tick(scene)
            scene.tick()
            if t % TPF:
                continue
            scene.start(world)
            for f in foes:
                f.draw(scene)
            mech.draw(scene)
            needles.draw(scene)
            scene.draw_effects()
            held = len(needles.stuck_in(foes[0]))
            x, y = scene.at(foes[0].x, 6)
            scene.texts.append((x * 2, y * 2 + 4, "%d / %d" % (held, chain.needles), (190, 240, 120), "big", True))
            scene.label(12, 10, title % chain.needles if "%" in title else title, (235, 250, 190), "huge")
            scene.label(12, 40, "%d a spike; the %dth bursts them all for %d" % (chain.spike, chain.needles, chain.burst))
            scene.push()
        scene.dust, scene.popups = [], []
    scene.save("artifact-mechactus-needles")


def scene_missile(blasts):
    """Node 3a's homing missile on a runner, then node 4's pressurized spike through a line of six."""
    scene = Scene(480, 230, 2, 188)
    world = World([0] * 60)
    chain = Chain(DURATION, PLATES, HOMING, UPGRADED)
    mech = Mech(70, chain)
    foes = [Foe(300, "basilisk", speed=1.15, face=1, life=9999)]
    needles, missiles = Needles(chain, world, foes, mech), []
    click = (232, -40)
    for t in range(330):
        mech.move(world, 0.0)
        if 20 <= t < 40 or 200 <= t < 214:
            mech.aim_at(*click)
        if t in (22, 200):
            if t == 200:
                click = (404, -96)
            missiles.append(Missile(mech, click, foes, blasts["homing"], needles))
            mech.nuke = int(C["NukeCooldownTicks"])
        if t == 40:
            mech.aim = P["RestAim"]
        mech.tick()
        if t == 199:
            mech.nuke = 0
        for f in foes:
            if f.x > 430 or (f.x < 250 and f.face == -1):
                f.face = -f.face
            f.tick()
        needles.tick(scene)
        for m in missiles:
            m.tick(scene, world)
        scene.tick()
        if t % TPF:
            continue
        scene.start(world)
        for f in foes:
            f.draw(scene)
        mech.draw(scene)
        needles.draw(scene)
        for m in missiles:
            if not m.done:
                m.draw(scene)
            if not m.boom:
                x, y = scene.at(*click)
                d = ImageDraw.Draw(scene.img)
                for dx, dy in ((-8, 0), (4, 0), (0, -8), (0, 4)):
                    d.rectangle([x + dx, y + dy, x + dx + (3 if dy == 0 else 1), y + dy + (3 if dx == 0 else 1)], fill=(255, 90, 90, 255))
        scene.draw_effects()
        scene.label(12, 10, "3a. How Do They Find Their Target?", (235, 250, 190), "huge")
        scene.label(12, 40, "clicked at the red cross; it flies to the enemy: %d damage, a %g-tile blast" % (chain.nuke, chain.nuke_radius / 16))
        scene.push()
    scene.dust, scene.popups = [], []
    mech = Mech(56, chain)
    foes = [Foe(150 + k * 56, life=99999) for k in range(6)]
    rail, tick, frame = None, 0, 0
    while tick < 108:
        slow = rail is not None and rail.live
        if not slow:
            tick += TPF
            for _ in range(TPF):
                mech.move(world, 0.0)
                mech.aim = 0.0
                mech.tick()
                scene.tick()
            if tick == 36 and rail is None:
                rail = Rail(scene, mech, foes)
        else:                                            # one frame for each of its 3 updates a tick: 9 times slower
            rail.tick(scene, world, 1)
            frame += 1
            if frame % 3 == 0:
                mech.tick()
                scene.tick()
        scene.start(world)
        for f in foes:
            f.draw(scene)
        mech.draw(scene)
        if rail:
            rail.draw(scene)
        scene.draw_effects()
        scene.label(12, 10, "4. Upgraded: the pressurized spike", (235, 250, 190), "huge")
        scene.label(12, 40, "%d damage through %d enemies, every %d s, on its own key%s"
                    % (C["RailDamage"], C["RailTargets"], C["RailCooldownTicks"] / 60, "   (its flight slowed 9x)" if slow else ""))
        scene.push()
    scene.save("artifact-mechactus-missile-and-rail")


def scene_blow(blasts):
    """Self Destruction: the plating breaks under a hit, the pilot is thrown clear, the mech blows."""
    scene = Scene(840, 470, 1, 372)
    world = World([0] * 80)
    chain = Chain(DURATION, PLATES, HOMING, UPGRADED, SPIKED, BLOW)
    mech = Mech(600, chain)
    mech.life = 62
    scene.cam = [180.0, 0.0]
    foes = [Foe(x, kind, speed=v, face=face, life=life) for x, kind, v, face, life in (
        (648, "mummy", 0.5, -1, 260), (716, "mummy", 0.6, -1, 260), (806, "basilisk", 0.7, -1, 420), (880, "mummy", 0.5, -1, 260),
        (512, "mummy", 0.6, 1, 260), (440, "basilisk", 0.7, 1, 420), (340, "mummy", 0.5, 1, 260), (990, "mummy", 0.2, -1, 260))]
    needles = Needles(chain, world, foes, mech)
    husk, pilot, broke, hit = None, None, None, int(100 - chain.armor * 0.75)
    blow_buff = load(MF + "MechactusCooldownBuff.png")
    for t in range(234):
        for f in foes:
            if not f.gone and abs(f.x - (husk or mech).x) > 26:
                f.tick()
        if not husk:
            mech.move(world, 0.0)
            mech.firing = 8 <= t
            mech.aim_at(*foes[0].center)
            shot = mech.shoot()
            if shot:
                needles.fire(*shot)
            mech.tick()
            if t == 58:
                mech.life = 0
                scene.number(mech.x, -104, hit, (164, 236, 96))
                husk, broke = Husk(mech, blasts["blow"]), t
                pilot = [mech.x, 0.0, -P["EjectSpeed"]]
                scene.burst(mech.x, -24, 24, 4, (61, 31, 291), 26)
        else:
            husk.tick(scene, world, foes)
            pilot[2] = min(10, pilot[2] + 0.4)
            pilot[1] = min(0.0, pilot[1] + pilot[2])
        needles.tick(scene)
        scene.tick()
        if t % TPF:
            continue
        scene.start(world)
        for f in foes:
            f.draw(scene)
        if husk:
            husk.draw(scene)
            if (t - broke) // 4 % 2 == 0 or t - broke > P["EjectImmunity"]:
                draw_player(scene, pilot[0], pilot[1])
        else:
            mech.draw(scene)
        needles.draw(scene)
        scene.draw_effects()
        scene.label(12, 10, "6. Self Destruction", (235, 250, 190), "huge")
        scene.label(12, 40, "out of time, out of health or at the press of its key: the pilot is thrown clear, then %d damage within %d tiles"
                    % (U["SelfDestructDamage"], U["SelfDestructRadiusTiles"]))
        if husk:
            buff_row(scene, [(blow_buff, "%d:%02d" % divmod(int(C["CooldownSeconds"]) - (t - broke) // 60, 60))])
        else:
            buff_row(scene, [(load(MF + "MechactusFormBuff.png"), "14 s")])
        scene.push()
    scene.save("artifact-mechactus-self-destruction")


def scene_boss(blasts):
    """The boss's sweeps and barrage at a player who stands in them: his needles stay, and the seventh bursts them."""
    import update_0_64_2_sim as old
    K, NP = old.K, consts(MB + "Projectiles/MechactusNeedles.cs")
    burst_mult, limit = NP["BurstMultiplier"], int(C["BurstCount"])
    scene, world = Scene(470, 250, 2, 214), World([0] * 60)
    old.GROUND, old.W = 0, 480
    boss = old.Boss(356, face=-1)
    boss.y = 0
    spikes, thrown, stuck = [], [], []
    player, immune, fade, turn = 224.0, 0, 0, 1        # a spot where a player who stands still is hit seven times
    hits, seed = 0, 40992

    def fire(near, angle, speed):
        mx, my = boss.muzzle(near)
        a = math.radians(angle)
        spikes.append([mx, my, -math.cos(a) * speed, math.sin(a) * speed])
        if near:
            boss.flash_near = 6
        else:
            boss.flash_far = 6

    total = 24 + int(K["BarrageFireTicks"]) + 30 + 108
    for t in range(total):
        ft = t - 24
        sweep = t - (24 + int(K["BarrageFireTicks"]) + 30)
        firing = False
        if t < 24:
            boss.frame = int(K["Brace"])
            boss.aim_to(-4, 2)
        elif ft < K["BarrageFireTicks"]:
            firing = True
            boss.frame = int(K["Brace"]) + (t // 3) % 2
            boss.aim_to(old.barrage_angle(seed, ft, 1), old.barrage_angle(seed, ft, 0), snap=True)
            if ft % K["BarrageShotInterval"] == 0:
                shot = ft // int(K["BarrageShotInterval"])
                for s in range(2 if shot % 2 == 0 else 1):
                    a = old.barrage_angle(seed, ft, s)
                    fire(s == 0 and K["NearMin"] <= a <= K["NearMax"], a, K["BarrageSpikeSpeed"] + ((ft + s * 7) % 5 - 2) * 0.35)
        elif sweep < 0 or sweep >= K["ArcFireEnd"]:
            boss.frame = int(K["Vent"]) + (t // 6) % int(K["VentFrames"])
            boss.rest()
        else:
            a = old.sweep_angle(sweep)
            s1, s2 = K["ArcWindupTicks"], K["ArcWindupTicks"] + K["ArcSweepTicks"] + K["ArcPauseTicks"]
            on = [s for s in (s1, s2) if s <= sweep <= s + K["ArcSweepTicks"]]
            firing = bool(on)
            boss.frame = int(K["Brace"]) + (t // 3) % 2 if on else int(K["BraceIn"])
            boss.aim_to(a, a)
            if on and (sweep - on[0]) % K["ArcShotInterval"] == 0:
                fire(((sweep // int(K["ArcShotInterval"])) & 1) == 0 and K["NearMin"] <= a <= K["NearMax"], a, K["ArcSpikeSpeed"])
        boss.tick_fx(firing=firing)
        immune = max(0, immune - 1)
        if immune:                                       # vanilla's immuneAlpha
            fade += turn * 50
            turn = 1 if fade <= 50 else -1 if fade >= 205 else turn
        else:
            fade = 0
        for s in list(spikes):
            s[0] += s[2]
            s[1] += s[3]
            if s[1] >= 0 or not -40 < s[0] < 520:
                spikes.remove(s)
            elif immune == 0 and abs(s[0] - player) < 14 and -46 < s[1] < 4:
                spikes.remove(s)
                hits += 1
                damage, immune = K["SpikeDamage"], 40
                if len(stuck) + 1 >= limit:
                    damage *= burst_mult
                    base = RNG.random() * math.tau
                    for i in range(limit):
                        a = base + i * math.tau / limit + RNG.uniform(-0.22, 0.22)
                        thrown.append([player, -21, math.cos(a) * N["FlingSpeed"], math.sin(a) * N["FlingSpeed"], int(N["FlingTicks"])])
                    stuck = []
                    scene.burst(player, -21, 10, 3.2, (40,), 22)
                    scene.number(player, -72, int(damage), (255, 60, 40), "huge")
                else:
                    stuck.append(((s[0] - player) * N["Embed"], (s[1] + 21) * N["Embed"], heading(s[2], s[3])))
                    scene.number(player, -60, int(damage), (255, 80, 60))
        for s in list(thrown):
            s[0] += s[2]
            s[1] += s[3]
            s[4] -= 1
            if s[4] <= 0 or s[1] >= 0:
                thrown.remove(s)
        scene.tick()
        if t % TPF:
            continue
        scene.start(world)
        # the boss is drawn by the 0.64.2 sim at its own floor (0): on a canvas of its own, then laid on the scene's
        layer = Image.new("RGBA", (scene.w, scene.h + 200))
        keep = boss.y
        boss.y = scene.floor + 200
        boss.draw(layer)
        boss.y = keep
        blit(scene.img, layer, 0, -200)
        seen = 1 - max(0, min(205, fade)) / 255
        draw_player(scene, player, 0, alpha=seen)
        for dx, dy, row in stuck:
            sx, sy = scene.at(player + dx, -21 + dy)
            blit(scene.img, needle_cell(row), snap(sx) - 9, snap(sy) - 9, alpha=seen)
        for x, y, vx, vy, *_ in spikes + thrown:
            sx, sy = scene.at(x, y)
            blit(scene.img, needle_cell(heading(vx, vy)), round(sx) - 9, round(sy) - 9)
        scene.draw_effects()
        x, _ = scene.at(player, 0)
        scene.texts.append((x * 2, scene.floor * 2 + 12, "%d / %d" % (len(stuck), limit), (255, 170, 150), "big", True))
        scene.label(12, 10, "Mechactus: his spikes stay in you", (255, 214, 200), "huge")
        scene.label(12, 40, "%d a hit on Expert; the %dth bursts them for %d and throws them at the others near"
                    % (K["SpikeDamage"], limit, K["SpikeDamage"] * burst_mult))
        scene.push()
    scene.save("boss-mechactus-needles")
    print("  the player was hit %d times" % hits)


def frames_png(blasts):
    """The mech's sheet: its frames with guns and missile, its aims, its rack, its wreck, its flash, missile and icons."""
    tw, th = 112, 124
    chain = Chain()

    class Still:
        """A Scene to draw one mech on."""

        def __init__(self):
            self.img, self.zoom = Image.new("RGBA", (tw, th)), 1

        def at(self, x, y):
            return x + 58, y + th - 8

    def tile(frame, aim=P["RestAim"], nuke=0, spin=0):
        still, mech = Still(), Mech(0, chain, face=-1)
        mech.aim, mech.nuke, mech.drum = aim, nuke, spin
        mech.__class__ = type("Posed", (Mech,), {"frame": frame})
        mech.draw(still, bars=False)
        return still.img

    names = [(k, n) for n in ("Idle", "Walk", "Jump", "Fall", "Land", "Rocket") for k in range(int(F.get(n + "Frames", 1)))]
    rows = [("the body's frames, guns at rest", [(tile(int(F[n]) + k), "%s %d" % (n.lower(), k) if n + "Frames" in F else n.lower()) for k, n in names]),
            ("the guns' aims (every 10 degrees)", [(tile(0, a, spin=k % int(F["Spins"])), "%d" % a) for k, a in enumerate(range(int(F["AimMin"]), int(F["AimMax"]) + 1, int(F["AimStep"])))])]
    rows.append(("the minigun's drum, a quarter turn", [(tile(0, 0, spin=k), "%g deg" % (k * 90 / F["Spins"])) for k in range(int(F["Spins"]))]))
    rise = int(P["RackRiseTicks"])
    reload = [(tile(0, nuke=rise + 1), "fired")] + [(tile(0, nuke=n), "rising") for n in range(rise, 0, -4)] + [(tile(0), "ready")]
    w, h = int(F["HuskCellW"]), int(F["HuskCellH"])
    for k in range(int(F["HuskFrames"])):
        img = Image.new("RGBA", (tw, th))
        blit(img, SHEET["_Husk"].crop((k * (w + 2), 0, k * (w + 2) + w, h)), 58 - F["HuskOriginX"], th - 8 - F["HuskOriginY"])
        reload.append((img, ("ejected", "overheating", "about to blow")[k]))
    rows.append(("the missile's reload; the empty mech about to blow", reload))
    small = [NUKE.crop((0, 0, NUKE.width, NUKE.height // 2 - 2)), load(MB + "Items/MechactusCore.png"), load(MF + "MechactusFormBuff.png"), load(MF + "MechactusCooldownBuff.png")]
    small += [load(MB + "Gores/MechForm_Gore%s.png" % n) for n in ("Hat", "Head", "Shoulder", "Chest", "Gun", "Rifle", "Leg")]
    per, font = 9, ImageFont.truetype(FONT, 11)
    count = sum(-(-len(r[1]) // per) for r in rows)
    band = count * th + len(rows) * 18 + 96
    out = Image.new("RGBA", (per * tw + 8, band * 2))
    d = ImageDraw.Draw(out)
    for b, (back, ink) in enumerate((((34, 34, 42), (235, 250, 190)), ((176, 200, 224), (24, 28, 36)))):
        y = b * band
        d.rectangle([0, y, out.width, y + band], fill=back + (255,))
        for title, tiles in rows:
            d.text((6, y + 3), title, fill=ink + (255,), font=font)
            y += 18
            for k, (img, name) in enumerate(tiles):
                out.alpha_composite(img, (k % per * tw + 4, y + k // per * th))
                d.text((k % per * tw + 10, y + k // per * th + 2), name, fill=ink + (255,), font=font)
            y += -(-len(tiles) // per) * th
        x = 10
        for img in small:
            out.alpha_composite(img, (x, y + 88 - img.height))
            x += img.width + 22
    out = out.resize((out.width * 2, out.height * 2), Image.NEAREST).convert("RGB")
    path = "%s/%s_artifact-mechactus-form-frames.png" % (ARGS.out, DATE)
    out.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
    print(path, out.size, "%.2f MB" % (os.path.getsize(path) / 1e6))


def chain_png(blasts):
    """The Core's chain as the Artifacts tab lays it out: node frames, icons and hand-drawn links, with each node's costs."""
    import update_0_15_0_sim as rt
    src = open(rt.UI, encoding="utf-8").read()
    k = {n: float(re.search(r"\b" + n + r"\s*=\s*([\d.]+)f?", src).group(1)) for n in (
        "LinkWander", "LinkMargin", "LinkHeadAngle", "LinkHeadLength", "LinkMaxSteps", "LinkTaperIn", "LinkTaperOut")}
    code = open("Content/Research/ResearchNodes.cs", encoding="utf-8").read()
    names = dict(re.findall(r"(Core\w+) = \"(Mechactus\w+)\"", code))
    place = {}
    for m in re.finditer(r"Name = (Core\w+), Tab = ArtifactsTab, ArtifactItemType = core, Column = (-?\d), Row = (\d)", code):
        place[m.group(1)] = int(m.group(2)), int(m.group(3))
    texts = open("Localization/en-US_Mods.Cogpunk.hjson", encoding="utf-8").read()

    def text_of(name):
        m = re.search(r"\n\t\t" + names[name] + r": \{\n\t\t\tDisplayName: (.*)\n\t\t\tDescription: (.*)\n", texts)
        return m.group(1).strip(), m.group(2).strip()

    item = lambda n: vanilla("Item_%d" % n)  # noqa: E731
    soul = lambda n: vanilla("Item_%d" % n).crop((0, 0, 22, 28))  # noqa: E731
    core, cog = load(MB + "Items/MechactusCore.png"), load("Content/CogCultists/Items/EnchantedCog.png")
    if cog.height > cog.width * 1.5:
        cog = cog.crop((0, 0, cog.width, cog.width))
    n = {key: int(v) for key, v in R.items() if key.startswith("Core")}
    icons = {"CoreDuration": item(3099), "CorePlates": item(1218), "CoreHoming": item(4457), "CorePointy": item(147), "CoreUpgraded": item(898),
             "CoreSpiked": item(161), "CoreSelfDestruct": item(3545)}
    fork = [(n["CoreForkWire"], item(530)), (n["CoreForkHellstone"], item(175))]
    costs = {"CoreDuration": [(n["CoreDurationMeteorite"], item(117))], "CorePlates": [(n["CorePlatesBones"], item(154)), (1, item(29))],
             "CoreHoming": fork, "CorePointy": fork, "CoreUpgraded": [(n["CoreUpgradedWire"], item(530)), (n["CoreUpgradedCogs"], cog)],
             "CoreSpiked": [(n["CoreSpikedSouls"], soul(548)), (n["CoreSpikedSouls"], soul(549))],
             "CoreSelfDestruct": [(n["CoreSelfDestructWire"], item(530)), (n["CoreSelfDestructFragments"], item(2766))]}
    sheet = load("Content/Research/UI/ResearchNode.png")
    node = [sheet.crop((0, s * 58, 56, s * 58 + 56)) for s in range(3)]
    big, small = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 12)
    W, H, sx, sy = 860, 900, int(const_of(rt.UI, "SpacingX")), int(const_of(rt.UI, "SpacingY"))
    img = Image.new("RGBA", (W, H), (18, 16, 30, 255))
    d, rng = ImageDraw.Draw(img), random.Random(11)
    for _ in range(260):
        x, y, s = rng.randrange(W) & ~1, rng.randrange(H) & ~1, rng.choice((2, 2, 2, 4))
        d.rectangle((x, y, x + s - 1, y + s - 1), fill=rng.choice(((46, 50, 59), (70, 58, 147), (127, 135, 148))))

    def spot(column, row):
        return W // 2 - 28 + column * sx, H - 76 - row * sy

    pos = {"record": spot(0, 0), **{name: spot(*at) for name, at in place.items()}}
    links = [("CoreDuration", "record"), ("CorePlates", "CoreDuration"), ("CoreHoming", "CorePlates"), ("CorePointy", "CorePlates"),
             ("CoreUpgraded", "CoreHoming"), ("CoreUpgraded", "CorePointy"), ("CoreSpiked", "CoreUpgraded"), ("CoreSelfDestruct", "CoreSpiked")]
    for shadow in (True, False):
        for i, (a, b) in enumerate(links):
            rt.new_link(d, pos[b], pos[a], rt.LINK_LIT if b == "record" else rt.LINK_DIM, i * 257 + 5, shadow, k)

    def write(x, y, s, font, fill):
        rt.text(img, (x, y), s, font, fill)

    def put(icon, cx, cy, most=36):
        s = min(1.0, most / max(icon.size))
        if s < 1:
            icon = icon.resize((max(2, int(icon.width * s)), max(2, int(icon.height * s))), Image.NEAREST)
        img.alpha_composite(icon, (int(cx - icon.width / 2), int(cy - icon.height / 2)))

    x, y = pos["record"]
    img.alpha_composite(node[2], (x, y))
    put(core, x + 28, y + 28)
    write(x + 66, y + 18, "Mechactus Core", big, (223, 185, 78))
    step = {"CoreDuration": "1", "CorePlates": "2", "CoreHoming": "3a", "CorePointy": "3b", "CoreUpgraded": "4", "CoreSpiked": "5", "CoreSelfDestruct": "6"}
    for name, (x, y) in pos.items():
        if name == "record":
            continue
        img.alpha_composite(node[1 if name == "CoreDuration" else 0], (x, y))
        put(icons[name], x + 28, y + 28)
        title, about = text_of(name)
        title = "%s. %s" % (step[name], title)
        # beside its node, clear of the links; 3a's on its left
        tx, ty = x + 66, y + {"CorePlates": 22, "CoreUpgraded": -18}.get(name, 4)
        if name == "CoreHoming":
            tx = x - 10 - int(d.textlength(title, font=big))
        write(tx, ty, title, big, (223, 185, 78))
        cx = tx + 2
        for amount, icon in costs[name]:
            put(icon, cx + 13, ty + 32, 26)
            write(cx + 28, ty + 25, "x%d" % amount, small, (238, 241, 243))
            cx += 72
    write(14, 12, "Artifacts: the Mechactus Core's research", ImageFont.truetype(FONT, 20), (235, 250, 190))
    write(14, 40, "every node also adds +%d spike damage; only the mech gets any of it" % n["CoreSpikeDamagePerNode"], small, (238, 241, 243))
    write(14, 58, "3a and 3b seal each other", small, (238, 241, 243))
    path = "%s/%s_research-mechactus-core-chain.png" % (ARGS.out, DATE)
    img.convert("RGB").save(path, optimize=True)
    print(path, img.size)


SCENES = {"form": scene_form, "spin": scene_spin, "needles": scene_needles, "missile": scene_missile, "blow": scene_blow, "boss": scene_boss,
          "frames": frames_png, "chain": chain_png}


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--blast", required=True)
    ap.add_argument("--harness")
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--contacts", help="a folder for each GIF's contact sheet")
    ap.add_argument("--only", default=",".join(SCENES))
    ap.add_argument("--render-only", action="store_true", help="only render the shader's frames")
    ARGS = ap.parse_args()
    if ARGS.contacts:
        os.makedirs(ARGS.contacts, exist_ok=True)
    ticks = int(Q["BoomTicks"])
    blasts = {"nuke": Blast(Chain().nuke_radius, ticks, 4.1), "homing": Blast(Chain(HOMING).nuke_radius, ticks, 7.3),
              "blow": Blast(U["SelfDestructRadiusTiles"] * 16, int(U["BoomTicks"]), 4.1)}
    render_blasts(blasts.values())
    if ARGS.render_only:
        return
    for name in ARGS.only.split(","):
        RNG.seed(3)
        SCENES[name.strip()](blasts)


if __name__ == "__main__":
    main()
