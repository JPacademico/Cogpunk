"""Offline simulation of Horacio's fight and animations, from the real sheets (Content/Bosses/Horacio/*.png from
art/bosses/horacio/make_horacio_art.py) and the constants parsed out of the C# files (Horacio*.cs, HoracioRigData.cs, the
projectiles), replayed tick by tick (60 ticks = 1 s). Run from the repo root:

    python -P tools/sim/update_0_58_0_sim.py [--only sprite,cogs,attacks,cinematics]

0.61.0 (2026-12-21): the 95-frame sheets (a heavier 8-frame run, an 11-frame slam with its wind-up, two swing frames, the
impact's hit-stop and rebound, an 18-frame death), the camera's punch on the slams (Horacio.Punch: a PunchCameraModifier,
replayed as a shake of the whole frame), and the proofs renamed to their date.

Writes to docs/media/:
    2026-12-21_boss-horacio-sprite.png    every frame of the sheets over dark and light, the attack sequences marked, and the
                                          sprites: the ghost cog's spin, the fel orb's sizes and swirl, the rusted cog, the
                                          high shockwave
    2026-12-21_boss-horacio-cogs.gif      the opening summon of a ghost cog (it takes shape over his raised hand, glides to its
                                          station, spins up for 2 s with its aim line, throws itself at the player, bounces
                                          once and drifts back), the run at the player, then the leap: the crouch with its
                                          landing marked, the catch out of the air, the landing's two high shockwaves and the
                                          slam of the held player
    2026-12-21_boss-horacio-attacks.gif   the fel orb (gathering in his palms, then homing, slowing and growing for 2.5 s),
                                          three aimed fel dash punches and their finishing slam, a six-cog burst,
                                          and a flurry of punches that fire ricocheting cogs
    2026-12-21_boss-horacio-cinematics.gif: the awakening and the death in the revised armor
    2026-12-22_boss-horacio-cogs-solo.gif (0.63.0; 0.64.1: the cog stays out and throws again): singleplayer: the cog holds its throw while the player is within 20 tiles
                                          of Horacio, then throws itself at the player once they are farther

A simulation: no lighting, no netcode, flat ground with walls at the frame's edges, the player is the sims' mannequin on a
script (red when hit); the shield he gains per hit is shown as a number; the glow layer and the ghost cog's translucency are
drawn as the game draws them; the parallax shift is left out (the planes are drawn stacked).
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_37_0_sim as N  # noqa: E402
from update_2026_10_27_sim import Gif  # noqa: E402

B = "Content/Bosses/Horacio/"
P = B + "Projectiles/"
OUT = "docs/media/2026-12-22_"
TPF = 3                                                     # ticks a GIF frame (exact at 20 fps)


def consts(*paths):
    out = {}
    for path in paths:
        out.update(N.consts(path))
    return out


K = consts(B + "Horacio.cs", B + "Horacio.Fight.cs", B + "Horacio.Visuals.cs")
R = consts(B + "HoracioRigData.cs")
GC = consts(P + "HoracioGhostCog.cs")
FO = consts(P + "HoracioFelOrb.cs")
RC = consts(P + "HoracioRustedCog.cs")
SW = consts(P + "HoracioShockwave.cs")
SW.setdefault("Lifetime", int(SW["RangePx"] / K["ShockwaveSpeed"]) + 1)
K.setdefault("HitboxWidth", R["BodyWidth"])                                   # = HoracioRigData.BodyWidth
K.setdefault("HitboxHeight", R["BodyHeight"])
K.setdefault("GrabSlamDamage", round(K["DashPunchDamage"] * consts("Core/Templates/GrabAttack.cs")["DamageScale"]))     # 0.72.0: a grab attack


def int_arrays(path, kind):
    src = open(path, encoding="utf-8").read()
    return {m.group(1): [int(v) for v in m.group(2).split(",")]
            for m in re.finditer(r"static readonly %s\[\] (\w+) = \{([^}]*)\};" % kind, src)}


A = int_arrays(B + "HoracioRigData.cs", "short")
L = int_arrays(B + "Horacio.Fight.cs", "int")
ORB_PX = int_arrays(P + "HoracioFelOrb.cs", "int")["SizePx"]
CELL, OXR, OYR, COLS, PAD = int(R["Cell"]), int(R["OriginX"]), int(R["OriginY"]), int(R["Columns"]), int(R["Padding"])
NF = int(R["Frames"])


def ki(name, table=None):
    return int((table or K)[name])


def ri(name):
    return int(R[name])


def sheet_frames(path):
    im = N.load(path)
    return [im.crop(((f % COLS) * (CELL + PAD), (f // COLS) * (CELL + PAD), (f % COLS) * (CELL + PAD) + CELL,
                     (f // COLS) * (CELL + PAD) + CELL)) for f in range(NF)]


FAR, MID, NEAR, GLOW = (sheet_frames(B + n) for n in ("Horacio_Far.png", "Horacio.png", "Horacio_Near.png", "Horacio_Glow.png"))


def strip(path, w, h, n, stride):
    im = N.load(path)
    return [im.crop((0, k * stride, w, k * stride + h)) for k in range(n)]


COG = strip(P + "HoracioGhostCog.png", ki("Cell", GC), ki("Cell", GC), ki("Frames", GC), ki("Stride", GC))
RUST = strip(P + "HoracioRustedCog.png", ki("Cell", RC), ki("Cell", RC), ki("Frames", RC), ki("Stride", RC))
BENCH = None                                                  # --bench: his slam's waves are drawn by the mod's shader (0.80.0: slam_waves.py)
ORB_SHEET = N.load(P + "HoracioFelOrb.png")
MARK = strip(B + "HoracioMark.png", 64, 20, 4, 22)
SOUL = strip(B + "HoracioSoul.png", 32, 48, 6, 50)
MAN = N.mannequin()


def orb_img(size, frame):
    s, c = ki("Stride", FO), ki("Cell", FO)
    return ORB_SHEET.crop((frame * s, size * s, frame * s + c, size * s + c))


W, H, G = 960, 420, 360
NIGHT = ((22, 24, 42), (46, 40, 64))
DIRT, TOP = (60, 48, 40), (84, 70, 56)
RED = (255, 70, 70)
FEL = (120, 255, 90)


def backdrop():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=tuple(int(a + (b - a) * t) for a, b in zip(*NIGHT)) + (255,))
    d.rectangle([0, G, W, H], fill=DIRT + (255,))
    d.rectangle([0, G, W, G + 3], fill=TOP + (255,))
    return img


def draw_boss(img, frame, x, bottom, face, glow=1.0, alpha=1.0, tint=None, add=False):
    """The planes far, middle (+ glow added), near; the cell's origin on (x, bottom); mirrored facing right."""
    left = x - OXR if face < 0 else x - (CELL - OXR)
    top = bottom - OYR
    flip = (lambda im: im) if face < 0 else (lambda im: im.transpose(Image.FLIP_LEFT_RIGHT))
    if add:                                                 # afterimages: light added in fel green
        for layer in (MID, NEAR):
            N.blit_add(img, flip(layer[frame]), left, top, alpha, tint or (80, 255, 100))
        return
    for layer in (FAR, MID):
        N.blit(img, flip(layer[frame]), left, top, alpha)
    if glow > 0.01:
        N.blit_add(img, flip(GLOW[frame]), left, top, glow * alpha)
    N.blit(img, flip(NEAR[frame]), left, top, alpha)


def rig(name, frame, bx, by, face):
    """Horacio.RigPoint: a rig point for the boss as drawn (facing right mirrors x)."""
    sx = A[name + "X"][frame]
    return bx + (-sx if face > 0 else sx), by + A[name + "Y"][frame]


def hands(frame, bx, by, face):
    a, b = rig("FarFist", frame, bx, by, face), rig("NearFist", frame, bx, by, face)
    return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2


def seq(lens, t):
    for f, n in enumerate(lens):
        if t < n:
            return f
        t -= n
    return len(lens) - 1


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def box_at(c, w, h):
    return (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2)


# --- the shots ---

class Wave:
    def __init__(self, x, dirn):
        self.x, self.dir, self.age = x, dirn, 0

    def step(self):
        self.x += self.dir * K["ShockwaveSpeed"]
        self.age += 1
        return self.age < SW["Lifetime"] and -60 < self.x < W + 60

    def box(self):
        return (self.x - SW["Width"] / 2, G - SW["Height"], self.x + SW["Width"] / 2, G)

    def shot(self):
        return id(self), "HoracioShockwave", self.x, G, self.dir * K["ShockwaveSpeed"], int(SW["Lifetime"]) - self.age


class Cog:
    """A rusted cog in the flat preview arena, with one ricochet."""

    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy, self.age, self.frame = x, y, vx, vy, 0, 0
        self.bounces = 0

    def step(self):
        if self.age > RC["StraightTicks"] and self.vy < RC["MaxFall"]:
            self.vy += RC["Gravity"]
        self.x += self.vx
        self.y += self.vy
        if self.y >= G - 9 and self.vy > 0:
            if self.bounces >= RC["MaxBounces"]:
                return False
            self.bounces += 1
            self.y = G - 9
            self.vy = -max(RC["MinFloorBounce"], self.vy * RC["BounceKeep"])
        self.age += 1
        if self.age % ki("FrameTicks", RC) == 0:
            self.frame = (self.frame + (1 if self.vx >= 0 else len(RUST) - 1)) % len(RUST)
        return -20 < self.x < W + 20 and self.age < RC["Lifetime"]

    def box(self):
        return box_at((self.x, self.y), 18, 18)

    def draw(self, img):
        im = RUST[self.frame]
        N.blit(img, im, self.x - im.width / 2, self.y - im.height / 2)


class Orb:
    """HoracioFelOrb.AI, line for line: slows, grows, homes for its first ticks, gone at 2.5 s."""

    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy, self.age = x, y, vx, vy, 0

    def diameter(self):
        u = min(1.0, self.age / FO["Lifetime"])
        return FO["StartSize"] + (FO["EndSize"] - FO["StartSize"]) * (1 - (1 - u) * (1 - u))

    def step(self, target):
        u = min(1.0, self.age / FO["Lifetime"])
        speed = K["OrbSpeed"] + (FO["EndSpeed"] - K["OrbSpeed"]) * math.sqrt(u)
        now = math.atan2(self.vy, self.vx)
        if self.age < FO["HomingTicks"]:
            want = math.atan2(target[1] - self.y, target[0] - self.x)
            turn = (want - now + math.pi) % (2 * math.pi) - math.pi
            now += max(-FO["TurnRate"], min(FO["TurnRate"], turn))
        self.vx, self.vy = math.cos(now) * speed, math.sin(now) * speed
        self.x += self.vx
        self.y += self.vy
        self.age += 1
        return self.age < FO["Lifetime"]

    def alpha(self):
        return max(0.0, min(1.0, (FO["Lifetime"] - self.age) / FO["FadeTicks"]))

    def harmful(self):
        return FO["Lifetime"] - self.age > FO["FadeTicks"]

    def box(self):
        d = self.diameter() * FO["HitShare"]
        return box_at((self.x, self.y), d, d)

    def draw(self, img):
        d = self.diameter()
        size = max(i for i, px in enumerate(ORB_PX) if px <= d + 0.5) if d >= ORB_PX[0] else 0
        frame = self.age // ki("FrameTicks", FO) % ki("SwirlFrames", FO)
        halo = min(len(ORB_PX) - 1, size + 2)
        c = ki("Cell", FO)
        if halo != size:
            N.blit_add(img, orb_img(halo, (frame + 2) % 4), self.x - c / 2, self.y - c / 2, 0.28 * self.alpha(), (80, 255, 100))
        N.blit(img, orb_img(size, frame), self.x - c / 2, self.y - c / 2, self.alpha())


class GhostCog:
    """HoracioGhostCog.AI, line for line (one cog, slot 0): appear, glide to its station and spin up for 2 s with the aim
    line, throw itself at the player, bounce once (off the ground, a wall or a player it touches), settle, and (0.64.1) spin up
    again where it stopped; with nobody to throw at it glides back to its station and spins up there."""
    STATION = (0.0, -140.0)

    def __init__(self, x, y):
        self.x, self.y, self.vx, self.vy = x, y, 0.0, 0.0
        self.state, self.clock, self.bounced, self.anchored, self.spin = "appear", 0, False, False, 0.0
        self.aim = None

    def station(self, boss_c, tick):
        bob = math.sin(tick * 0.05) * 6.0
        return boss_c[0] + self.STATION[0], boss_c[1] + self.STATION[1] + bob

    def glide(self, boss_c, tick, speed, ease):
        sx, sy = self.station(boss_c, tick)
        wx, wy = (sx - self.x) * 0.1, (sy - self.y) * 0.1
        n = math.hypot(wx, wy)
        if n > speed:
            wx, wy = wx / n * speed, wy / n * speed
        self.vx += (wx - self.vx) * ease
        self.vy += (wy - self.vy) * ease

    def no_target(self):
        """NoTarget: out in the field it goes home; at its station it looks again."""
        self.aim = None
        if self.anchored:
            self.anchored = False
            self.state, self.clock = "return", 0
        else:
            self.clock = GC["ChargeTicks"] - GC["AimTicks"] - 30

    def step(self, boss_c, target, tick, bodies=()):
        self.clock += 1
        st = self.state
        if st == "appear":
            self.vx *= 0.9
            self.vy = self.vy * 0.9 - 0.02
            if self.clock >= GC["AppearTicks"]:
                self.state, self.clock = "charge", 0
        elif st == "charge":
            if self.anchored:
                self.vx, self.vy = self.vx * 0.85, self.vy * 0.85        # after a throw: it spins up where it stopped
            else:
                self.glide(boss_c, tick, GC["GlideSpeed"], 0.2)
            if self.clock == GC["ChargeTicks"] - GC["AimTicks"]:
                self.aim = target                                  # never Horacio's target (0.62.0): None when nobody else is in range
                if target is None:
                    self.no_target()
            if self.state == "charge" and self.clock >= GC["ChargeTicks"] and self.aim is not None and target is None:
                self.no_target()                                   # Launch's check again (0.63.0: alone and back within 20 tiles)
            if self.state == "charge" and self.clock >= GC["ChargeTicks"] and self.aim is not None:
                target = self.aim
                dx, dy = target[0] - self.x, target[1] - self.y
                n = math.hypot(dx, dy) or 1.0
                self.vx, self.vy = dx / n * GC["LaunchSpeed"], dy / n * GC["LaunchSpeed"]
                self.state, self.clock, self.bounced = "fly", 0, False
        elif st == "fly":
            if not self.bounced:
                for b in bodies:                                    # BounceOffPlayers: straight back off a player it touches
                    if overlaps(self.box(), b):
                        self.vx, self.vy = -self.vx * GC["BounceKeep"], -self.vy * GC["BounceKeep"]
                        self.bounced, self.state, self.clock = True, "settle", 0
                        break
            if self.state == "fly" and self.clock >= GC["FlyMax"]:
                self.state, self.clock = "settle", 0
        elif st == "settle":
            self.vx, self.vy = self.vx * GC["SettleDrag"], self.vy * GC["SettleDrag"]
            if self.clock >= GC["SettleTicks"]:
                if target is not None:
                    self.anchored, self.state, self.clock = True, "charge", 0
                else:
                    self.anchored, self.state, self.clock = False, "return", 0
        elif st == "return":
            self.glide(boss_c, tick, GC["ReturnSpeed"], 0.12)
            sx, sy = self.station(boss_c, tick)
            if math.hypot(sx - self.x, sy - self.y) < 24 or self.clock >= GC["ReturnMax"]:
                self.anchored, self.state, self.clock = False, "charge", 0
        nx, ny = self.x + self.vx, self.y + self.vy
        half = GC["Size"] / 2
        if self.state in ("fly", "settle"):                    # tile collision: the ground and the side walls
            hit_x = nx - half < 0 or nx + half > W
            hit_y = ny + half > G
            if hit_x or hit_y:
                if self.state == "fly" and not self.bounced:
                    if hit_x:
                        self.vx = -self.vx * GC["BounceKeep"]
                    if hit_y:
                        self.vy = -self.vy * GC["BounceKeep"]
                    self.bounced, self.state, self.clock = True, "settle", 0
                else:
                    self.vx = self.vy = 0.0                   # settling: a wall just stops it
                nx, ny = self.x + self.vx, self.y + self.vy
        self.x, self.y = nx, ny
        progress = min(1.0, self.clock / GC["ChargeTicks"]) if self.state == "charge" else 0.0
        speed = {"appear": 0.15, "charge": 0.15 + 1.45 * progress * progress, "fly": 1.4, "settle": 0.7, "return": 0.45}[self.state]
        self.spin = (self.spin + speed) % 1024

    def harmful(self):
        return self.state == "fly" and not self.bounced

    def box(self):
        return box_at((self.x, self.y), GC["Size"], GC["Size"])

    def draw(self, img, target):
        im = COG[int(self.spin) % len(COG)]
        c = GC["Cell"]
        a = {"appear": min(1.0, self.clock / GC["AppearTicks"]), "return": 0.6}.get(self.state, 1.0)
        if self.state == "charge" and self.clock > GC["ChargeTicks"] - GC["AimTicks"] and target is not None:
            k = (self.clock - (GC["ChargeTicks"] - GC["AimTicks"])) / GC["AimTicks"]
            d = ImageDraw.Draw(img, "RGBA")
            dx, dy = target[0] - self.x, target[1] - self.y
            n = math.hypot(dx, dy)
            for i in range(1, min(120, int(n / 12))):
                if (i + self.clock // 2) % 3 == 0:
                    continue
                px, py = int(self.x + dx / n * i * 12) & ~1, int(self.y + dy / n * i * 12) & ~1
                d.rectangle([px, py, px + 3, py + 3], fill=FEL + (int(255 * (0.2 + 0.5 * k)),))
        N.blit(img, im, self.x - c / 2, self.y - c / 2, 0.72 * a)
        glow = 0.45 if self.state == "fly" else (min(1.0, self.clock / GC["ChargeTicks"]) ** 2 * 0.7 if self.state == "charge" else 0.0)
        if glow > 0.02:
            N.blit_add(img, im, self.x - c / 2, self.y - c / 2, glow * a, (110, 255, 120))


# --- one fight scene ---

class Scene:
    def __init__(self, gif, title, bx, px):
        self.gif, self.title = gif, title
        self.bg = backdrop()
        self.bx, self.by, self.bvx, self.bvy, self.face = float(bx), float(G), 0.0, 0.0, 1
        self.px, self.py, self.pvy, self.pvx, self.pface = float(px), float(G), 0.0, 0.0, -1
        self.waves, self.cogs, self.orbs, self.ghosts, self.after = [], [], [], [], []
        self.tide = None
        self.ghost = None
        self.p2 = None                                           # a second (co-op) player standing still: the cogs' only target
        self.solo = False                                        # 0.63.0: alone, Horacio's target past SoloTiles is fair game
        self.tick, self.hurt, self.shield, self.held = 0, 0, 0, False
        self.immune = 0
        self.hover = None                                        # wings: the height (bottom y) the player holds
        self.punch = None                                        # (strength, frames, age, direction): the camera's punch

    def shake(self, strength, frames):
        """Horacio.Punch: vanilla's PunchCameraModifier (10 cycles a second, fading over its frames), as a shift of the picture."""
        a = (self.tick * 2.399963) % (2 * math.pi)                # a fixed spread of directions (the game picks one at random)
        self.punch = (strength, frames, 0, (math.cos(a), math.sin(a)))

    def stage(self, bx, px):
        """A clean start for the next attack (the demo's cut between attacks)."""
        self.bx, self.by, self.bvx, self.bvy = float(bx), float(G), 0.0, 0.0
        self.px, self.py, self.pvy, self.pvx = float(px), float(G), 0.0, 0.0
        self.face = 1 if px > bx else -1
        self.waves, self.cogs, self.orbs, self.after = [], [], [], []
        self.tide = None
        self.hover = None

    def player_box(self):
        return (self.px - 10, self.py - 42, self.px + 10, self.py)

    def player_center(self):
        return self.px, self.py - 21

    def jump(self, v=8.2):
        if self.py >= G and not self.held:
            self.pvy = -v

    def player_physics(self):
        if self.held:
            return
        if self.hover is not None:                               # wings: up to the height, then hold it
            self.pvy = max(-4.0, min(4.0, (self.hover - self.py) * 0.2))
            self.py += self.pvy
            self.px = max(20.0, min(W - 20.0, self.px + self.pvx))
            return
        self.pvy = min(10.0, self.pvy + 0.4)
        self.py = min(float(G), self.py + self.pvy)
        if self.py >= G:
            self.pvy = 0.0
        self.px = max(20.0, min(W - 20.0, self.px + self.pvx))

    def hit(self):
        """One hit on the player: vanilla's 40-tick immunity, and his shield grows (Horacio.GainShield)."""
        if self.immune > 0:
            return
        self.immune, self.hurt = 40, 20
        self.shield = min(int(K["ExpertLife"] * K["ShieldCapFraction"]), self.shield + int(K["ShieldPerHit"]))

    def shots(self):
        self.waves = [w for w in self.waves if w.step()]
        if self.waves and not self.tide:
            import slam_waves
            self.tide = slam_waves.Waves(slam_waves.bench_at(BENCH))
        if self.tide:
            self.tide.follow([w.shot() for w in self.waves])
        self.cogs = [c for c in self.cogs if c.step()]
        self.orbs = [o for o in self.orbs if o.step(self.player_center())]
        if self.ghost:
            boss_c = (self.bx, self.by - K["HitboxHeight"] / 2)
            if self.p2:
                target = (self.p2[0], self.p2[1] - 21)           # never player 1 while another may be picked: Horacio's target
            elif self.solo:
                pc = self.player_center()                         # HoracioGhostCog.SoloTarget / FarFromBoss
                target = pc if math.hypot(pc[0] - boss_c[0], pc[1] - boss_c[1]) > GC["SoloTiles"] * 16 else None
            else:
                target = None
            bodies = [self.player_box()]
            if self.p2:
                bodies.append(box_at((self.p2[0], self.p2[1] - 21), 20, 42))
            self.ghost.step(boss_c, target, self.tick, bodies)
        box = self.player_box()
        if self.held:
            return
        for w in self.waves:
            if overlaps(w.box(), box):
                self.hit()
        for c in self.cogs:
            if overlaps(c.box(), box):
                self.hit()
        for o in self.orbs:
            if o.harmful() and overlaps(o.box(), box):
                self.hit()
        if self.ghost and self.ghost.harmful() and overlaps(self.ghost.box(), box):
            self.hit()

    def frame(self, boss_frame, glow=1.0, boxes=(), mark=None, note="", lines=(), extra=None, soul=None, under=None, alpha=1.0):
        img = self.bg.copy()
        if under is not None:
            under(img)
        if mark is not None:
            m = MARK[(self.tick // 5) % 4]
            N.blit(img, m, mark - m.width / 2, G - m.height + 4)
        for (x, y, f, face, age) in self.after:
            draw_boss(img, f, x, y, face, alpha=(1 - age / K["AfterimageLife"]) * 0.5, add=True)
        d = ImageDraw.Draw(img, "RGBA")
        for (a, direction, k) in lines:
            for i in range(int(K["DashLine"] // 16)):
                if (i + self.tick // 3) % 3 == 0:
                    continue
                x = int(a[0] + i * 16 * direction[0]) & ~1
                y = int(a[1] + i * 16 * direction[1]) & ~1
                d.rectangle([x, y, x + 3, y + 3], fill=FEL + (int(255 * k),))
        if boss_frame is not None:
            draw_boss(img, boss_frame, self.bx, self.by, self.face, glow, alpha=alpha)
        if extra is not None:
            extra(img)
        if soul is not None:
            N.blit(img, SOUL[(self.tick // 6) % 6], soul[0] - 16, soul[1] - 24, soul[2])
        if self.shield > 0:
            draw_boss(img, boss_frame, self.bx, self.by, self.face, alpha=0.18, add=True, tint=(90, 255, 110))
        if self.p2:
            im2 = MAN if self.p2[0] < self.bx else MAN.transpose(Image.FLIP_LEFT_RIGHT)
            N.blit(img, im2, self.p2[0] - im2.width / 2, self.p2[1] - im2.height + 2)
            self.gif.text(img, (int(self.p2[0]) - 30, int(self.p2[1]) - 64), "player 2")
        if self.ghost:
            self.ghost.draw(img, self.ghost.aim)
        if self.tide:
            self.tide.draw(img, (0, 0), self.tide.ask(), lambda c, r: None)
        for c in self.cogs:
            c.draw(img)
        for o in self.orbs:
            o.draw(img)
        im = MAN if self.pface > 0 else MAN.transpose(Image.FLIP_LEFT_RIGHT)
        N.blit(img, im, self.px - im.width / 2, self.py - im.height + 2)
        if self.hurt > 0:
            d.rectangle(list(map(int, self.player_box())), outline=RED, width=2)
        for b in boxes:
            d.rectangle(list(map(int, b)), outline=RED, width=2)
        self.gif.text(img, (12, 10), self.title, big=True)
        if note:
            self.gif.text(img, (12, 34), note)
        self.gif.text(img, (W - 200, 10), "shield %d" % self.shield, fill=(150, 255, 140))
        if self.punch is not None:
            strength, frames, age, (ux, uy) = self.punch
            k = math.cos(2 * math.pi * 10.0 * age / 60.0) * strength * (1.0 - age / frames)
            dx, dy = int(round(ux * k)), int(round(uy * k))
            if dx or dy:
                shifted = Image.new("RGBA", img.size, (0, 0, 0, 255))
                shifted.paste(img, (dx, dy))
                img = shifted
            self.punch = (strength, frames, age + 1, (ux, uy)) if age + 1 < frames else None
        if self.tick % TPF == 0:
            self.gif.push(img)
        self.tick += 1
        self.hurt = max(0, self.hurt - 1)
        self.immune = max(0, self.immune - 1)
        self.after = [(x, y, f, face, age + 1) for (x, y, f, face, age) in self.after if age + 1 < K["AfterimageLife"]]

    def face_player(self):
        if abs(self.px - self.bx) >= 8:
            self.face = 1 if self.px > self.bx else -1


def run_chase(s, ticks, note, kite=False):
    run_clock = 0.0
    for _ in range(ticks):
        if kite and s.hover is None and s.py >= G:
            d = s.px - s.bx
            if abs(d) < 170:                                     # the player hops over him (boots and a high jump)
                s.pvx = -3.6 if d > 0 else 3.6
                s.pvy = -11.0
                s.py -= 1
            else:
                s.pvx = 0.0
        s.face_player()
        want = s.face * K["RunSpeed"] if abs(s.px - s.bx) > K["ChaseDeadZone"] else 0.0
        s.bvx += max(-K["RunAccel"], min(K["RunAccel"], want - s.bvx))
        s.bx = max(60.0, min(W - 60.0, s.bx + s.bvx))
        run_clock += min(abs(s.bvx), R["RunStep"] / 2)
        frame = ri("Run") + int(run_clock / R["RunStep"]) % ri("RunFrames") if abs(s.bvx) > 0.5 else ri("Idle") + (s.tick // 9) % 6
        if overlaps((s.bx - K["HitboxWidth"] / 2, s.by - K["HitboxHeight"], s.bx + K["HitboxWidth"] / 2, s.by), s.player_box()):
            s.hit()
        s.player_physics()
        s.shots()
        s.frame(frame, note=note)


def run_summon(s):
    lens = L["SummonLens"]
    for t in range(sum(lens)):
        s.bvx *= 0.75
        s.bx += s.bvx
        if t == ki("SummonCogTick"):
            hand = rig("NearFist", ri("Summon") + ri("SummonHold"), s.bx, s.by, s.face)
            s.ghost = GhostCog(hand[0], hand[1] - K["CogRise"])
        s.player_physics()
        s.shots()
        s.frame(ri("Summon") + seq(lens, t), note="the summon: a ghost cog takes shape over his raised hand")


def run_leap(s, player_jumps=True):
    """Horacio.RunLeap: the crouch (the landing marked), the launch at the player, the catch, the landing's two high
    shockwaves, the slam of the held player."""
    g = K["LeapGravity"]
    reach = ri("Grab") + ri("GrabReach")
    # the mark: the arc he would jump now (PredictLanding)
    def arc(px, py):
        hx, hy = hands(reach, s.bx, s.by, s.face)
        dx, dy = px - hx, py - hy
        flight = max(K["LeapMinFlight"], min(K["LeapMaxFlight"], int(abs(dx) / 9) + 14))
        vx = max(-K["LeapMaxSpeedX"], min(K["LeapMaxSpeedX"], dx / flight))
        vy = max(-18.0, min(-6.0, (dy - 0.5 * g * flight * flight) / flight))
        return vx, vy
    vx, vy = arc(*s.player_center())
    mark = s.bx + vx * max(1.0, -2 * vy / g)
    for t in range(ki("LeapCrouch")):
        s.bvx *= 0.75
        if player_jumps and t == ki("LeapCrouch") - 8:
            s.jump()                                             # the player jumps as he springs
        s.player_physics()
        s.shots()
        s.frame(ri("Leap"), mark=mark, note="the leap: a crouch, its landing marked")
    s.face_player()
    vx, vy = arc(*s.player_center())
    mark = s.bx + vx * max(1.0, -2 * vy / g)
    s.bvx, s.bvy = vx, vy
    sub, grabbed_at, held = 0, None, False
    while True:
        sub += 1
        s.bvy = min(s.bvy + g, K["LeapMaxFall"])
        s.bx = max(60.0, min(W - 60.0, s.bx + s.bvx))
        s.by = s.by + s.bvy
        landed = s.by >= G and sub > K["LeapLaunchTicks"]
        if landed:
            s.by = float(G)
        if sub < K["LeapLaunchTicks"]:
            frame = ri("Leap") + ri("LeapLaunch")
        elif held:
            frame = ri("Grab") + ri("GrabClutch") if sub < grabbed_at + K["ClutchTicks"] else ri("Slam") + ri("SlamApex")
        else:
            frame = ri("Grab") + ri("GrabReach") if s.bvy < 3 else ri("Leap") + ri("LeapFall")
        if not held and sub >= K["LeapLaunchTicks"] and s.bvy < 5:
            box = box_at(hands(reach, s.bx, s.by, s.face), K["GrabBoxW"], K["GrabBoxH"])
            if overlaps(box, s.player_box()):
                held, grabbed_at = True, sub
                s.held = True
        if held:
            hx, hy = hands(frame, s.bx, s.by, s.face)
            s.px, s.py, s.pvy, s.hover = hx, hy + 21, 0.0, None
        s.player_physics()
        s.shots()
        s.frame(frame, mark=None if held else mark, note="caught out of the air: held overhead" if held else "the jump at the player: hands reaching")
        if landed or sub >= K["LeapMaxAir"]:
            break
    s.bvx = s.bvy = 0.0
    for side in (-1, 1):
        s.waves.append(Wave(s.bx + side * 18, side))
    s.shake(11.0, 30)
    lens = L["GrabSlamLens"] if held else L["LandLens"]
    base = ri("Slam") + (ri("SlamApex") if held else ri("SlamImpact"))
    for t in range(sum(lens)):
        frame = base + seq(lens, t)
        if held:
            hx, hy = hands(frame, s.bx, s.by, s.face)
            if t >= ki("GrabImpactTick"):
                s.px, s.py = hx, float(G)
            else:
                s.px, s.py = hx, hy + 21
            if t == ki("GrabImpactTick"):
                s.immune = 0
                s.hit()                                          # the slam: its own heavy hit
                s.shake(15.0, 40)
            if t == ki("GrabImpactTick") + 2:
                s.held = held = False
        s.player_physics()
        s.shots()
        note = "the landing: a high shockwave each way" if t < 12 else ""
        if lens is L["GrabSlamLens"] and L["GrabSlamLens"][0] <= t < ki("GrabSwingTick"):
            note = "the wind-up: the held player swung back behind his hood"
        elif t >= ki("GrabSwingTick") and lens is L["GrabSlamLens"]:
            note = "slammed into the ground (%d Expert): a hit-stop, then the rebound" % K["GrabSlamDamage"]
        s.frame(frame, note=note)


def run_orb(s):
    lens = L["OrbLens"]
    start, throw = ki("OrbChargeStart"), ki("OrbThrowTick")
    for t in range(sum(lens)):
        f = seq(lens, t)
        frame = ri("Hadouken") + (1 + (t - start) // 6 % 2 if f == 1 else (0 if f == 0 else f + 1))
        if t == throw:
            px, py = hands(ri("Hadouken") + ri("HadoukenThrust"), s.bx, s.by, s.face)
            px += s.face * 16
            cx, cy = s.player_center()
            n = math.hypot(cx - px, cy - py) or 1.0
            s.orbs.append(Orb(px, py, (cx - px) / n * K["OrbSpeed"], (cy - py) / n * K["OrbSpeed"]))
        img_note = "the fel orb: it gathers in his palms" if t < throw else "thrown: it homes, slows and grows for 2.5 s"
        extra = None
        if start <= t < throw:                                   # Horacio.DrawChargingOrb: the orb gathering in his palms
            u = (t - start) / (throw - start)
            pf = ri("Hadouken") + (ri("HadoukenCharge") if t < throw - 4 else 3)
            hx, hy = hands(pf, s.bx, s.by, s.face)
            c = ki("Cell", FO)

            def extra(img, hx=hx, hy=hy, u=u, t=t):
                N.blit(img, orb_img(min(3, int(u * 4)), t // 4 % 4), hx - c / 2, hy - c / 2, 0.35 + 0.65 * u)
        if t in (60, 96):
            s.jump()
        s.pvx = 2.2 if 70 < t < 82 else 0.0
        s.player_physics()
        s.shots()
        s.frame(frame, note=img_note, extra=extra)


def run_dashes(s):
    for k in range(int(K["Dashes"])):
        far = k % 2 == 0
        s.face_player()
        dx, dy = s.px - s.bx, s.py - s.by
        if abs(dy) <= K["DashLevelTolerance"]:
            dy = 0
        length = math.hypot(dx, dy)
        direction = (dx / length, dy / length) if length else (s.face, 0)
        coil = ri("DashPunch") + (ri("DashCoilFar") if far else ri("DashCoilNear"))
        lunge = ri("DashPunch") + (ri("DashLungeFar") if far else ri("DashLungeNear"))
        fist_name = "FarFist" if far else "NearFist"
        for t in range(ki("DashCoil")):
            fist = rig(fist_name, lunge, s.bx, s.by, s.face)
            s.player_physics()
            s.shots()
            line = (fist, direction, 0.25 + 0.55 * t / K["DashCoil"])
            s.frame(coil, note="fel dash %d of 3: Horacio locks onto the player" % (k + 1), lines=(line,))
        for t in range(ki("DashRun")):
            ease = min(1.0, (K["DashRun"] - t) / 4.0)
            s.bx += direction[0] * K["DashSpeed"] * ease
            s.by = min(G, s.by + direction[1] * K["DashSpeed"] * ease)
            if k == 0 and t == 4:
                s.hover = G - 150
            elif k == 1 and t == 5:
                s.pvx = 2.5
            if t % 2 == 0:
                s.after.append((s.bx, s.by, lunge, s.face, 0))
            fist_box = box_at(rig(fist_name, lunge, s.bx, s.by, s.face), K["DashFistW"], K["DashFistH"])
            body = (s.bx - K["HitboxWidth"] / 2, s.by - K["HitboxHeight"], s.bx + K["HitboxWidth"] / 2, s.by)
            if overlaps(fist_box, s.player_box()) or overlaps(body, s.player_box()):
                s.hit()
            if s.py >= G:
                s.pvx = 0.0
            s.player_physics()
            s.shots()
            s.frame(lunge, boxes=(fist_box,), note="fel dash punch %d of 3 (%d Expert)" % (k + 1, K["DashPunchDamage"]))
        for _ in range(ki("DashGap") if k < K["Dashes"] - 1 else 0):
            s.player_physics()
            s.shots()
            s.frame(ri("DashPunch") + ri("DashRecover"))
    s.bvy = -K["DashSlamLift"]
    s.pvx = 0.0
    for t in range(1, ki("DashSlamWindup") + 1):
        s.by += s.bvy
        s.bvy *= K["DashSlamLiftBrake"]
        s.player_physics()
        s.shots()
        local = t - 1
        s.frame(ri("Slam") + (1 if local < 6 else ri("SlamApex") if local < 14 else ri("SlamWindup")),
                note="after the third dash: Horacio winds up for the slam")
    for k in range(ki("DashSlamMaxFall")):
        s.by = min(G, s.by + K["DashSlamSpeed"])
        s.player_physics()
        s.shots()
        local = ki("DashSlamWindup") + 1 + k
        s.frame(ri("Slam") + (ri("SlamSwing") if local <= ki("DashSlamWindup") + 3 else ri("SlamSwing2")), note="Horacio dives to the ground")
        if s.by >= G:
            for side in (-1, 1):
                s.waves.append(Wave(s.bx + side * 18, side))
            s.shake(11.0, 30)
            for t in range(sum(L["LandLens"])):
                s.player_physics()
                s.shots()
                s.frame(ri("Slam") + ri("SlamImpact") + seq(L["LandLens"], t),
                        note="the slam sends a high shockwave in both directions")
            break


def run_burst(s):
    lens = L["BurstLens"]
    s.face_player()
    for t in range(sum(lens)):
        if t == ki("BurstFireTick"):
            vx, vy = rig("Vent", ri("Burst") + ri("BurstThrust"), s.bx, s.by, s.face)
            cx, cy = s.player_center()
            n = math.hypot(cx - vx, cy - vy) or 1.0
            ax, ay = (cx - vx) / n, (cy - vy) / n
            for k in range(int(K["BurstCogs"])):
                a = -K["BurstSpread"] + 2 * K["BurstSpread"] * k / (K["BurstCogs"] - 1)
                c, sn = math.cos(a), math.sin(a)
                s.cogs.append(Cog(vx, vy, (ax * c - ay * sn) * K["BurstSpeed"], (ax * sn + ay * c) * K["BurstSpeed"]))
        if t == ki("BurstFireTick") + 4:
            s.jump()
        s.player_physics()
        s.shots()
        note = "the rusted cogs ricochet once" if any(c.bounces for c in s.cogs) else (
            "a burst of six rusted cogs from his grille" if t >= ki("BurstFireTick") else "the cog burst: the grille blazes")
        s.frame(ri("Burst") + seq(lens, t), note=note)


def run_flurry(s):
    total = ki("FlurryGuardTicks") + ki("FlurryPunches") * ki("FlurryEvery") + ki("FlurryEndTicks")
    for t in range(total):
        local = t - ki("FlurryGuardTicks")
        punch = -1 if local < 0 else min(ki("FlurryPunches"), local // ki("FlurryEvery"))
        local -= max(0, punch) * ki("FlurryEvery")
        if punch < 0:
            frame = ri("Flurry") + ri("FlurryGuard")
        elif punch >= K["FlurryPunches"]:
            frame = ri("Flurry") + ri("FlurryEnd")
        else:
            far = punch % 2 == 0
            if local < K["FlurryOut"]:
                frame = ri("Flurry") + (ri("FlurryFar") if far else ri("FlurryNear"))
            else:
                frame = ri("Flurry") + (ri("FlurryMid") if far else ri("FlurryMid2"))
            if local == 0:
                s.face_player()
                fx, fy = rig("FarFist" if far else "NearFist", frame, s.bx, s.by, s.face)
                fx += s.face * 10
                cx, cy = s.player_center()
                n = math.hypot(cx - fx, cy - fy) or 1.0
                a = (-1 if far else 1) * K["FlurrySpread"]
                ax, ay = (cx - fx) / n, (cy - fy) / n
                c, sn = math.cos(a), math.sin(a)
                s.cogs.append(Cog(fx, fy, (ax * c - ay * sn) * K["FlurryCogSpeed"], (ax * sn + ay * c) * K["FlurryCogSpeed"]))
        if t in (40, 74, 104):
            s.jump(9.0)
        s.pvx = -1.6 if 30 < t < 90 else (1.4 if t >= 90 else 0.0)
        s.player_physics()
        s.shots()
        n = "the flurry: ten punches, a rusted cog each" if punch >= 0 else "the flurry: he plants his feet"
        s.frame(frame, note=n)


def scene_cogs(out):
    gif = Gif("C:/Windows/Fonts/arialbd.ttf")
    s = Scene(gif, "Horacio: the ghost cog, the run, the leap that grabs (co-op)", 260, 720)
    s.face = 1
    s.p2 = (96.0, float(G))                                      # 0.62.0: the cog never goes for the player Horacio targets
    run_summon(s)
    run_chase(s, 150, "he runs at his target; the cog spins up for 2 s, then throws itself at the OTHER player", kite=True)
    s.pvx = 0.0
    s.hover = G - 128                                            # the player takes to the air on wings
    run_chase(s, 24, "the player takes to the air")
    run_leap(s, player_jumps=False)
    run_chase(s, 18, "")
    gif.save(out)


def run_hold(s, ticks, note, pvx=0.0):
    """Horacio holds still (the sim leaves his chase out, to show the cog's rule alone); the player walks at pvx."""
    s.pvx = pvx
    for _ in range(ticks):
        s.face_player()
        s.bvx *= 0.8
        s.bx += s.bvx
        if s.px >= W - 40:
            s.pvx = 0.0
        s.player_physics()
        s.shots()
        d = math.hypot(s.px - s.bx, (s.py - 21) - (s.by - K["HitboxHeight"] / 2)) / 16
        s.frame(ri("Idle") + (s.tick // 9) % 6, note=note.format(d))
    s.pvx = 0.0


def scene_cogs_solo(out):
    """0.63.0 (user: "the ghost cogs should target the same target on single player but only when it is more than 20 blocks
    from the boss"): alone, the cog's only possible target is Horacio's; it holds while that player is within SoloTiles tiles of
    him, and throws once they are farther."""
    gif = Gif("C:/Windows/Fonts/arialbd.ttf")
    s = Scene(gif, "Horacio's ghost cog, singleplayer: it throws only past 20 tiles from him", 300, 470)
    s.solo = True
    run_summon(s)
    run_hold(s, 110, "you stand {0:.0f} tiles from him: within 20, the cog spins and holds its throw")
    run_hold(s, 90, "you walk away: {0:.0f} tiles", pvx=3.0)
    run_hold(s, 300, "{0:.0f} tiles, past 20: it throws, bounces, settles and spins up again where it stopped")
    gif.save(out)


def scene_attacks(out):
    gif = Gif("C:/Windows/Fonts/arialbd.ttf")
    s = Scene(gif, "Horacio: the fel orb, the dash punches, the cog burst, the flurry", 240, 720)
    run_orb(s)
    run_chase(s, 56, "the orb keeps homing, slowing and growing until 2.5 s", kite=True)
    s.stage(260, 640)
    run_dashes(s)
    s.stage(280, 660)
    run_burst(s)
    run_chase(s, 10, "")
    s.stage(300, 640)
    run_flurry(s)
    gif.save(out)


def scene_cinematics(out):
    """The entrance and the death, from the rig frames, the glow and the soul's path in Horacio.Visuals. The entrance (0.62.0):
    Horacio.RunIntro and DrawPortal line for line: hidden while the fel portal opens, the run out of it (EmergeSpeed up to his
    run speed in 8 ticks, the run cycle by distance, his fel silhouette fading over EmergeTicks), the skid's speed falling to
    nothing, the brace / slide / plant / rise / gather / swing / roar / settle frames, the portal closing once he is clear."""
    portal = strip(B + "HoracioPortal.png", ki("PortalW"), ki("PortalH"), ki("PortalFrames"), ki("PortalH") + 2)
    po, skid0 = ki("PortalOpen"), ki("PortalOpen") + ki("IntroRun")
    lens = [ki(n) for n in ("SkidBrace", "SkidSlide", "SkidPlant", "IntroRise", "IntroGather", "IntroSwing", "IntroRoar", "IntroSettle")]
    skid_ticks = sum(lens[:3])
    roar = skid0 + sum(lens[:6])
    close_at, close_t, loop_t = ki("PortalCloseAt"), ki("PortalCloseTicks"), ki("PortalLoopTicks")
    death = [ki(n) for n in ("DeathStagger", "DeathReel", "DeathKnee", "DeathSlump", "DeathOut", "DeathFall1", "DeathFall2", "DeathHeap")]
    falls = ki("DeathFall1") + ki("DeathFall2") - ki("DeathTip") - ki("DeathTopple") - ki("DeathTumble")
    frames18 = [ki("DeathRecoil"), death[0] - ki("DeathRecoil"), ki("DeathReelIn"), death[1] - ki("DeathReelIn"),
                ki("DeathBuckle"), ki("DeathDrop"), death[2] - ki("DeathBuckle") - ki("DeathDrop"), ki("DeathSag"),
                death[3] - ki("DeathSag"), ki("DeathGutter"), death[4] - ki("DeathGutter"), ki("DeathTip"), ki("DeathTopple"),
                ki("DeathTumble"), falls, ki("DeathLand"), ki("DeathSettle"), death[7] - ki("DeathLand") - ki("DeathSettle")]
    assert sum(frames18) == sum(death) and len(frames18) == ri("DeathFrames")
    gif = Gif("C:/Windows/Fonts/arialbd.ttf")
    s = Scene(gif, "Horacio: the entrance through his fel portal (2.3 s)", 260, 760)
    pfx = s.bx
    run_clock = 0.0
    for t in range(skid0 + sum(lens) + 24):
        frame = None
        if po <= t < skid0:
            speed = K["RunSpeed"] * (K["EmergeSpeed"] + (1.0 - K["EmergeSpeed"]) * min(1.0, (t - po) / 8.0))
            s.bx += s.face * speed
            run_clock += min(speed, R["RunStep"] / 2)
            frame = ri("Run") + int(run_clock / R["RunStep"]) % ri("RunFrames")
        elif t >= skid0:
            if t < skid0 + skid_ticks:
                u = (t - skid0 + 1) / skid_ticks
                s.bx += s.face * K["RunSpeed"] * (1 - u) * (1 - u * 0.5)
            frame = ri("Intro") + seq(lens, min(t - skid0, sum(lens) - 1))

        def under(img, t=t):
            if t < po:
                f = min(3, t * 4 // po)
            elif t < close_at:
                f = 4 + (t // loop_t) % 6
            elif t < close_at + close_t:
                f = 3 - min(3, (t - close_at) * 4 // close_t)
            else:
                return
            N.blit(img, portal[f], pfx - portal[f].width / 2, G - portal[f].height)
        emerge = 1.0 if t >= po + ki("EmergeTicks") else max(0.0, (t - po) / ki("EmergeTicks"))
        extra = None
        if frame is not None and emerge < 1.0:
            extra = (lambda img, f=frame, e=emerge: draw_boss(img, f, s.bx, s.by, s.face, alpha=0.9 * (1 - e), add=True, tint=(90, 255, 110)))
        if t == roar:
            s.shake(7.0, 34)                                      # Horacio.IntroEffects: the roar's punch
        s.player_physics()
        note = "Horacio, Co'ghuun Prelate" if roar <= t < roar + ki("TitleHold") else ("the fel portal opens" if t < po else "")
        s.frame(frame, glow=0.0 if t < po else 1.0, alpha=emerge, under=under, extra=extra, note=note)
    s.title = "Horacio: the death"
    heap = sum(death[:7])
    for t in range(sum(death)):
        glow = max(0.0, min(1.0, 1 - (t - (death[0] + death[1] + death[2])) / (death[3] + death[4])))
        soul = None
        if t >= heap:
            u = min(1.0, (t - heap) / death[7])
            rise = u * u * (3 - 2 * u) * 150
            alpha = u / 0.15 if u < 0.15 else 1 - max(0.0, min(1.0, (u - 0.6) / 0.4))
            soul = (s.bx + math.sin(u * 9) * 8 * -s.face, G - 30 - rise, alpha)
        if t == heap:
            s.shake(6.0, 18)                                      # the heap lands (Horacio.DeathEffects)
        s.player_physics()
        s.frame(ri("Death") + seq(frames18, t), glow=glow, soul=soul)
    gif.save(out)


def sprite_png(out):
    gif = Gif("C:/Windows/Fonts/arialbd.ttf")
    seqs = [(name, ri(name), ri(name + "Frames")) for name in ("Idle", "Walk", "Run", "Slam", "Leap", "Grab", "Summon", "Hadouken",
                                                               "DashPunch", "Flurry", "Burst", "Intro", "Death")]
    new = {"Intro"}                                                  # the sequence 0.62.0 redrew (green labels)
    bounds = [box for layer in (FAR, MID, NEAR, GLOW) for frame in layer if (box := frame.getbbox())]
    crop = (max(0, min(box[0] for box in bounds) - 4), max(0, min(box[1] for box in bounds) - 4),
            min(CELL, max(box[2] for box in bounds) + 4), min(CELL, max(box[3] for box in bounds) + 4))
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    cols = 10
    rows = (NF + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * (cw + 4) + 8, 2 * rows * (ch + 18) + 40 + 420), (24, 22, 32, 255))
    gif.text(sheet, (8, 8), "Horacio: all %d frames in atlas order on dark and light backgrounds (green: the intro's skid-to-roar"
                            " frames, redrawn in 0.62.0)." % NF)
    y0 = 36
    for pass_, bg in enumerate(((40, 42, 56), (172, 184, 200))):
        for f in range(NF):
            name = next(n for (n, st, c) in seqs if st <= f < st + c)
            x = 4 + (f % cols) * (cw + 4)
            y = y0 + pass_ * rows * (ch + 18) + (f // cols) * (ch + 18)
            cell = Image.new("RGBA", (CELL, CELL), bg + (255,))
            for layer in (FAR, MID):
                N.blit(cell, layer[f], 0, 0)
            N.blit_add(cell, GLOW[f], 0, 0, 1.0)
            N.blit(cell, NEAR[f], 0, 0)
            sheet.alpha_composite(cell.crop(crop), (x, y + 16))
            gif.text(sheet, (x + 2, y), "%d %s %d" % (f, name, f - ri(name)), fill=(150, 255, 140) if name in new else (255, 230, 140))
    y = y0 + 2 * rows * (ch + 18) + 10
    gif.text(sheet, (8, y), "The ghost cog (54 px, 16 frames over 90 degrees; drawn translucent in game), the fel orb (12 sizes, 24 to 92 px,"
                            " 4 swirl frames), the rusted cog (8 frames), the high shockwave (48 x 112, 4 frames). 2x.")
    y += 26
    x = 8
    for i in (0, 4, 8, 12):
        big = COG[i].resize((COG[i].width * 2, COG[i].height * 2), Image.NEAREST)
        tile = Image.new("RGBA", big.size, (40, 42, 56, 255))
        tile.alpha_composite(big)
        sheet.alpha_composite(tile, (x, y))
        x += big.width + 6
    for i in range(0, 8, 2):
        big = RUST[i].resize((RUST[i].width * 2, RUST[i].height * 2), Image.NEAREST)
        tile = Image.new("RGBA", big.size, (40, 42, 56, 255))
        tile.alpha_composite(big)
        sheet.alpha_composite(tile, (x, y + 30))
        x += big.width + 6
    y += 130
    x = 8
    for size in (0, 2, 4, 6, 8, 10, 11):
        im = orb_img(size, 0)
        tile = Image.new("RGBA", im.size, (40, 42, 56, 255))
        tile.alpha_composite(im)
        sheet.alpha_composite(tile, (x, y))
        x += im.width + 6
    for f in range(4):
        im = orb_img(8, f)
        tile = Image.new("RGBA", im.size, (40, 42, 56, 255))
        tile.alpha_composite(im)
        sheet.alpha_composite(tile, (x, y))
        x += im.width + 6
    sheet = sheet.crop((0, 0, sheet.width, y + 110))
    sheet.convert("RGB").save(out)
    print("%s: %dx%d" % (out, sheet.width, sheet.height))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--bench")
    ap.add_argument("--out", default="docs/media/2026-12-22_", help="where the files go, with what their names start with")
    a = ap.parse_args()
    global BENCH, OUT
    BENCH, OUT = a.bench, a.out
    want = set(a.only.split(",")) if a.only else {"sprite", "cogs", "attacks", "cinematics"}
    if "sprite" in want:
        sprite_png(OUT + "boss-horacio-sprite.png")
    if "cogs" in want:
        scene_cogs(OUT + "boss-horacio-cogs.gif")
        scene_cogs_solo(OUT + "boss-horacio-cogs-solo.gif")
    if "attacks" in want:
        scene_attacks(OUT + "boss-horacio-attacks.gif")
    if "cinematics" in want:
        scene_cinematics(OUT + "boss-horacio-cinematics.gif")


if __name__ == "__main__":
    main()
