"""D5 proofs for 0.37.0 (2026-12-12): the Nagas of the Fundamental Ruins, redrawn in 0.37.2 (the redesigned model and frames,
art/secrets/naga/make_naga_art.py). Offline simulations with the real sheets and the C# constants (parsed from the sources);
every shader frame is rendered through tModLoader's own FNA. Run from the repo root:

    python -P tools/sim/update_0_37_0_sim.py --jobs JOBS --shader-dir DIR       # 1. the shader renders to ask FNA for
    fxtest.exe quads JOBS                                                       # 2. the FNA harness (see the cogpunk memory)
    fxtest.exe xnb "<Terraria>/Content" Images/Projectile_732 DIR/Projectile_732.png   #    and vanilla's Storm Spear bolt
    python -P tools/sim/update_0_37_0_sim.py --shader-dir DIR [--only gif,png]  # 3. the proofs

Writes to docs/media/:
    2026-12-12_npc-nagas.gif   three scenes in a Fundamental Ruins hall (the ruins' own brick tile and wall):
        1. A Naga Mage shimmers in (40 ticks), its target far: it casts (36 ticks, the conjuring at 15), the orb
           (NagaStorm.fxc, Orb) charges 45 ticks, then fires three rays 20 ticks apart, each after its 20-tick aim line (the
           aim locked 6 ticks ahead of the player); the rays are the Storm Spear's own bolt (vanilla's Projectile_732) at
           14 px an update, two updates a tick, through the stone pillar; the player's 40-tick immunity lets the second
           ray through.
        2. The target within 30 tiles: the Mage raises a barrier between them, floor to ceiling (RuinsWard.fxc, the
           ruins' ward look; 12 ticks in, a ring from the floor); the player walks in and is thrown back twice (6 px a
           tick, a ring where they touch); 8 s later it fades out over 30 ticks and breaks.
        3. The Mage shields a wounded Naga Raider (NagaStorm.fxc, Shield, 16 ticks in): the player's shots hit the bubble
           (it flares; 700 life), not the Raider. The Raider runs in (2.9 px a tick), coils 24 ticks, leaps to land
           32 px past the player (gravity 0.3). Its touch deals the Raider's contact damage plus the shield's bonus and lays
           Infused Poison: the player tinted,
           venom sparks, 8 life and 8 mana a second gone, the Raider healed 8 a second.
    2026-12-12_npc-nagas.png   every frame of both Nagas (idle 0-3, walk 4-11, action 12-17) over dark; the planes apart
        (far, middle, near, glow) over light; the orb's charge, the shield, the barrier, the ray, the debuff icon, the
        banners.

A simulation: no lighting, no netcode; the player is the sims' mannequin; the numbers are the Expert values before defense
(illustrative).
"""
import argparse
import hashlib
import math
import os
import random
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = "docs/media/"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF = 3
N = "Content/Secrets/Nagas/"
WARD_FX = "Assets/Effects/RuinsWard.fxc"
STORM_FX = "Assets/Effects/NagaStorm.fxc"
STORM = (150, 240, 225)                        # NagaEffects.Storm
WARD = (198, 189, 255)                         # the ruins' ward tint
SW, SH = 720, 300                              # wide enough for a Mage 30+ tiles from its target, its tail in frame
GROUND = 268                                   # the floor's top
CEIL = GROUND - 12 * 16                        # the ceiling's underside: a 12-tile hall
PILLAR = (21, 22)                              # tile columns of the stone pillar in scene 1


# ---------------------------------------------------------------------------------------------------------------------
# constants from the C#
# ---------------------------------------------------------------------------------------------------------------------
def consts(path):
    out = {}
    src = open(path, encoding="utf-8").read()
    for m in re.finditer(r"const\s+(?:int|float|double)\s+([^;]+);", src):
        for part in m.group(1).split(","):
            if "=" not in part:
                continue
            name, expr = (s.strip() for s in part.split("=", 1))
            expr = re.sub(r"(\d)f\b", r"\1", expr)
            try:
                out.setdefault(name, float(eval(expr, {}, dict(out))))
            except Exception:
                pass
    return out


RIG = consts(N + "NagaRigData.cs")
BASE = consts(N + "NagaBase.cs")
MAGE = consts(N + "NagaMage.cs")
RAIDER = consts(N + "NagaRaider.cs")
ORB = consts(N + "NagaLightning.cs")
BAR = consts(N + "NagaBarrier.cs")
SHIELD = consts(N + "NagaShield.cs")
POISON = consts(N + "InfusedPoison.cs")
WARDS = consts("Content/Secrets/FundamentalRuinsWards.cs")
NPC_GRAVITY, NPC_MAX_FALL = 0.3, 10.0          # vanilla NPC defaults
PLAYER_GRAVITY, PLAYER_MAX_FALL = 0.4, 10.0
IMMUNE = 40                                    # vanilla's immunity after a hit (ticks)


# ---------------------------------------------------------------------------------------------------------------------
# drawing helpers
# ---------------------------------------------------------------------------------------------------------------------
def load(path):
    return Image.open(path).convert("RGBA")


def blit(dst, src, x, y, alpha=1.0):
    x, y = int(round(x)), int(round(y))
    if alpha <= 0.0 or x >= dst.width or y >= dst.height or x + src.width <= 0 or y + src.height <= 0:
        return
    if alpha < 1.0:
        src = src.copy()
        src.putalpha(src.getchannel("A").point(lambda a: int(a * alpha)))
    dst.alpha_composite(src, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def blit_add(dst, src, x, y, k=1.0, tint=(255, 255, 255)):
    """Added like vanilla's alpha-0 colours: the source's colour (where opaque) times the tint and k onto the scene."""
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.width, x + src.width), min(dst.height, y + src.height)
    if x1 <= x0 or y1 <= y0 or k <= 0.0:
        return
    part = src.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    rgb = Image.new("RGB", part.size, (0, 0, 0))
    if part.mode == "RGBA":
        rgb.paste(part.convert("RGB"), (0, 0), part.getchannel("A"))
    else:
        rgb.paste(part.convert("RGB"), (0, 0))
    if k != 1.0 or tint != (255, 255, 255):
        r, g, b = rgb.split()
        rgb = Image.merge("RGB", (r.point(lambda v: min(255, int(v * k * tint[0] / 255))),
                                  g.point(lambda v: min(255, int(v * k * tint[1] / 255))),
                                  b.point(lambda v: min(255, int(v * k * tint[2] / 255)))))
    region = dst.crop((x0, y0, x1, y1))
    a = region.getchannel("A")
    region = ImageChops.add(region.convert("RGB"), rgb).convert("RGBA")
    region.putalpha(a)
    dst.paste(region, (x0, y0))


def scale_rgb(img, k):
    r, g, b, a = img.split()
    f = lambda v: int(v * k)  # noqa: E731
    return Image.merge("RGBA", (r.point(f), g.point(f), b.point(f), a))


def tint_rgb(img, kr, kg, kb):
    r, g, b, a = img.split()
    return Image.merge("RGBA", (r.point(lambda v: int(v * kr)), g.point(lambda v: int(v * kg)), b.point(lambda v: int(v * kb)), a))


def text(img, xy, s, font, fill=(238, 241, 243)):
    d = ImageDraw.Draw(img)
    for ox, oy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        d.text((xy[0] + ox, xy[1] + oy), s, fill=(21, 22, 28), font=font)
    d.text(xy, s, fill=fill, font=font)


# ---------------------------------------------------------------------------------------------------------------------
# the shaders: renders asked of the FNA harness (pass 1), read back (pass 3)
# ---------------------------------------------------------------------------------------------------------------------
class Shaders:
    def __init__(self, folder, jobs=None):
        self.dir, self.jobs, self.cache = folder, jobs, {}

    def get(self, fx, technique, w, h, tint, params):
        key = "%s|%s|%d|%d|%s|%s" % (fx, technique, w, h, tint, "|".join("%s=%s" % (k, fmt(v)) for k, v in sorted(params.items())))
        name = hashlib.md5(key.encode()).hexdigest()[:16] + ".png"
        path = os.path.join(self.dir, name)
        if self.jobs is not None:
            if name not in self.jobs:
                fields = [os.path.abspath(fx), technique, os.path.abspath(path), str(w), str(h)] + [str(c) for c in tint]
                fields += ["%s=%s" % (k, fmt(v)) for k, v in sorted(params.items())]
                self.jobs[name] = "\t".join(fields)
            return None
        if name not in self.cache:
            self.cache[name] = Image.open(path).convert("RGB") if os.path.exists(path) else None
        return self.cache[name]

    def orb(self, time, charge, flash):
        s = int(ORB["Size"])
        return self.get(STORM_FX, "Orb", s, s, STORM, {"uTime": time, "uSize": (s, s), "uCharge": charge, "uFlash": flash})

    def shield(self, time, w, h, fade, flash):
        return self.get(STORM_FX, "Shield", w, h, STORM, {"uTime": time, "uSize": (w, h), "uFade": fade, "uFlash": flash})

    def ward(self, time, w, h, half, ripple_y, ripple, fade):
        return self.get(WARD_FX, "Technique1", w, h, WARD, {"uTime": time, "uQuad": (w, h), "uHalfOpen": half,
                                                            "uRipple": (0.0, ripple_y, ripple, 0.0), "uFade": fade, "uCalm": 0.0})


def fmt(v):
    if isinstance(v, tuple):
        return ",".join(fmt(c) for c in v)
    return ("%.3f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


# ---------------------------------------------------------------------------------------------------------------------
# the art
# ---------------------------------------------------------------------------------------------------------------------
class Naga:
    """A Naga's sheets (far, middle, near, glow), cut and mirrored as DepthLayers.DrawCell does (the far plane 12% darker)."""

    def __init__(self, name):
        self.name = name
        self.sheets = {k: load(N + name + s) for k, s in (("far", "_Far.png"), ("mid", ".png"), ("near", "_Near.png"), ("glow", "_Glow.png"))}
        self.cache = {}

    def cell(self, layer, frame, flip):
        key = (layer, frame, flip)
        if key not in self.cache:
            cw, ch, cols = int(RIG["CellWidth"]), int(RIG["CellHeight"]), int(RIG["Columns"])
            col, row = frame % cols, frame // cols
            visible = min(ch, int(RIG["OriginY"]) + 2)        # GroundOverlap: planted parts sink one art pixel, no more
            im = self.sheets[layer].crop((col * (cw + 2), row * (ch + 2), col * (cw + 2) + cw, row * (ch + 2) + visible))
            if layer == "far":
                im = scale_rgb(im, 0.88)
            if flip:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            self.cache[key] = im
        return self.cache[key]

    def draw(self, img, frame, bx, by, face_right, alpha=1.0, glow=1.0, tint=None):
        cw, ox, oy = int(RIG["CellWidth"]), int(RIG["OriginX"]), int(RIG["OriginY"])
        left = bx - (cw - ox) if face_right else bx - ox
        top = by - oy
        for layer in ("far", "mid", "near"):
            c = self.cell(layer, frame, face_right)
            if tint:
                c = tint_rgb(c, *tint)
            blit(img, c, left, top, alpha)
        if glow > 0.0:
            blit(img, self.cell("glow", frame, face_right), left, top, alpha * glow)


def tile_frames():
    sheet = load("Content/Secrets/Ruins/Tiles/FundamentalBrickTile.png")
    f = lambda fx, fy: sheet.crop((fx, fy, fx + 16, fy + 16))  # noqa: E731
    return {"top": [f(18 + 18 * k, 0) for k in range(3)], "mid": [f(18 + 18 * k, 18) for k in range(3)],
            "bottom": [f(18 + 18 * k, 36) for k in range(3)], "left": [f(0, 18 * k) for k in range(3)],
            "right": [f(72, 18 * k) for k in range(3)]}


def wall_tile():
    sheet = load("Content/Secrets/Ruins/Walls/FundamentalBrickWallTile.png")
    return scale_rgb(sheet.crop((36 + 8, 36 + 8, 36 + 24, 36 + 24)), 0.55)


def backdrop(pillar):
    t, wall = tile_frames(), wall_tile()
    img = Image.new("RGBA", (SW, SH), (0, 0, 0, 255))
    for y in range(0, SH, 16):
        for x in range(0, SW, 16):
            img.paste(wall, (x, y))
    rng = random.Random(7)
    for y in range(CEIL - 16, -16, -16):
        for x in range(0, SW, 16):
            img.paste(t["bottom" if y == CEIL - 16 else "mid"][rng.randrange(3)], (x, y))
    for y in range(GROUND, SH, 16):
        for x in range(0, SW, 16):
            img.paste(t["top" if y == GROUND else "mid"][rng.randrange(3)], (x, y))
    if pillar:
        for y in range(CEIL, GROUND, 16):
            img.paste(t["left"][rng.randrange(3)], (pillar[0] * 16, y))
            img.paste(t["right"][rng.randrange(3)], (pillar[1] * 16, y))
        for x in (pillar[0] * 16, pillar[1] * 16):                # the pillar joins the floor and the ceiling
            img.paste(t["mid"][1], (x, GROUND))
            img.paste(t["mid"][2], (x, CEIL - 16))
    return img


def mannequin():
    import armor_preview as ap
    heads = ap.load_frames("Content/Scrap/Armor/ScrapHelmet_Head.png", 4)
    bodies = ap.load_frames("Content/Scrap/Armor/ScrapBreastplate_Body.png", 4)
    legs = ap.load_frames("Content/Scrap/Armor/ScrapLeggings_Legs.png", 4)
    return ap.compose(heads[0], bodies[0], legs[0], 0, [0] * 20)


# ---------------------------------------------------------------------------------------------------------------------
# the actors
# ---------------------------------------------------------------------------------------------------------------------
class Number:
    def __init__(self, x, y, s, rgb, born, small=False):
        self.x, self.y, self.s, self.rgb, self.born, self.small = x, y, s, rgb, born, small


class Dust:
    def __init__(self, x, y, vx, vy, rgb, life, size=2):
        self.x, self.y, self.vx, self.vy, self.rgb, self.life, self.age, self.size = x, y, vx, vy, rgb, life, 0, size


class Player:
    W, H = 20, 42

    def __init__(self, x, face=1):
        self.x, self.y, self.vx, self.vy = float(x), float(GROUND), 0.0, 0.0
        self.face, self.walk, self.speed = face, 0, 2.2
        self.immune = self.stun = self.poison = 0
        self.life = self.life_max = 500
        self.mana = self.mana_max = 200.0
        self.mana_owed = 0.0

    def box(self):
        return (self.x - self.W / 2, self.y - self.H, self.x + self.W / 2, self.y)

    def centre(self):
        return (self.x, self.y - self.H / 2)

    def update(self):
        grounded = self.y >= GROUND and self.vy >= 0
        if self.stun > 0:
            self.stun -= 1
        elif grounded:
            want = self.walk * self.speed
            self.vx += max(-0.2, min(0.2, want - self.vx))
            if self.walk:
                self.face = self.walk
        if grounded and self.stun > 0:
            self.vx *= 0.9
        elif not grounded:
            self.vx *= 0.97
        self.vy = min(PLAYER_MAX_FALL, self.vy + PLAYER_GRAVITY)
        self.x += self.vx
        self.y += self.vy
        if self.y >= GROUND:
            self.y, self.vy = float(GROUND), 0.0
        if self.immune > 0:
            self.immune -= 1

    def hurt(self, dmg, direction, numbers, tick, knock=1.0):
        self.life = max(1, self.life - dmg)
        self.immune = IMMUNE
        self.vx, self.vy = 4.5 * direction * knock, -3.5
        self.stun = 18
        numbers.append(Number(self.x, self.y - self.H - 6, str(dmg), (255, 80, 90), tick))


class Mage:
    def __init__(self, x, face=-1):
        self.x, self.y, self.face = float(x), float(GROUND), face
        self.state, self.timer, self.age = "walk", 0, 999
        self.naga = None

    def frame(self, tick):
        if self.state != "walk":
            return int(RIG["Action"]) + max(0, min(int(RIG["ActionFrames"]) - 1, int(self.timer * RIG["ActionFrames"] / MAGE["CastTicks"])))
        return int(RIG["Idle"]) + (tick // 10) % int(RIG["IdleFrames"])

    def hand(self):
        return (self.x + RIG["CastHandX"] * -self.face, self.y + RIG["CastHandY"])

    def cast(self, state):
        self.state, self.timer = state, 0


class Raider:
    def __init__(self, x, face=-1):
        self.x, self.y, self.vx, self.vy, self.face = float(x), float(GROUND), 0.0, 0.0, face
        self.state, self.timer, self.fc = "walk", 0, 0.0
        self.life_max = int(RAIDER["Life"])
        self.life = self.life_max
        self.chase = True

    def grounded(self):
        return self.vy == 0.0 and self.y >= GROUND

    def box(self):
        return (self.x - BASE["Width"] / 2, self.y - BASE["Height"], self.x + BASE["Width"] / 2, self.y)

    def frame(self, tick):
        a = int(RIG["Action"])
        if self.state == "windup":
            return a + (0 if self.timer < RAIDER["WindupTicks"] / 2 else 1)
        if self.state == "leap":
            return a + (2 if self.vy < 0 else 3)
        if self.state == "recover":
            return a + (4 if self.timer < RAIDER["RecoverTicks"] / 2 else 5)
        if not self.grounded():
            return int(RIG["Walk"]) + 1
        if abs(self.vx) > 0.15:                                 # the distance walked (physics()) picks the frame
            return int(RIG["Walk"]) + int(self.fc / RIG["WalkStep"]) % int(RIG["WalkFrames"])
        return int(RIG["Idle"]) + (tick // 10) % int(RIG["IdleFrames"])

    def run(self, direction, speed, accel):
        want = direction * speed
        if self.vx < want:
            self.vx = min(want, self.vx + accel)
        elif self.vx > want:
            self.vx = max(want, self.vx - accel)

    def physics(self):
        self.vy = min(NPC_MAX_FALL, self.vy + NPC_GRAVITY)
        self.x += self.vx
        self.y += self.vy
        if self.y >= GROUND:
            self.y, self.vy = float(GROUND), 0.0
        if abs(self.vx) > 0.15 and self.grounded():
            self.fc = (self.fc + abs(self.vx)) % (RIG["WalkStep"] * RIG["WalkFrames"])
        elif self.grounded():
            self.fc = 0.0

    def step(self, player):
        dx = player.x - self.x
        direction = 1 if dx >= 0 else -1
        self.timer += 1
        if self.state == "windup":
            self.run(0, 0.0, RAIDER["RunAccel"] * 2)
            self.face = direction
            if self.timer >= RAIDER["WindupTicks"]:
                speed = max(RAIDER["LungeSpeedMin"], min(RAIDER["LungeSpeed"], (abs(dx) + RAIDER["LungeOvershoot"]) / RAIDER["LungeAirTicks"]))
                dy = (player.y - player.H / 2) - (self.y - BASE["Height"] / 2)
                self.vx, self.vy = direction * speed, -RAIDER["LungeLift"] + max(-3.0, min(2.0, dy / 40.0))
                self.state, self.timer = "leap", 0
        elif self.state == "leap":
            if (self.timer > 6 and self.grounded()) or self.timer >= RAIDER["MaxLeapTicks"]:
                self.vx *= RAIDER["LandingSkid"]
                self.state, self.timer = "recover", 0
        elif self.state == "recover":
            self.run(0, 0.0, RAIDER["RunAccel"] * 2)
            if self.timer >= RAIDER["RecoverTicks"]:
                self.state, self.timer = "walk", 0
                self.chase = False                            # the sim: it stays (the scene is about the poison)
        else:
            if self.chase:
                self.run(direction, RAIDER["RunSpeed"], RAIDER["RunAccel"])
                if abs(self.vx) > 0.15:
                    self.face = 1 if self.vx > 0 else -1
                ax = abs(dx)
                if self.grounded() and RAIDER["LungeMin"] <= ax <= RAIDER["LungeMax"] and self.timer > 10:
                    self.face = direction
                    self.state, self.timer = "windup", 0
            else:
                self.run(0, 0.0, RAIDER["RunAccel"])
                self.face = direction
        self.physics()


def boxes_touch(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# ---------------------------------------------------------------------------------------------------------------------
# the scene runner
# ---------------------------------------------------------------------------------------------------------------------
class Scene:
    def __init__(self, ctx, pillar=False):
        self.ctx = ctx
        self.bg = backdrop((PILLAR[0], PILLAR[1]) if pillar else None)
        self.numbers, self.dust = [], []
        self.rng = random.Random(37)
        self.caption = ("", "")

    def sparks(self, x, y, count, speed, rgb=(170, 230, 255), life=14):
        for _ in range(count):
            a = self.rng.uniform(0, math.tau)
            v = self.rng.uniform(0, speed)
            self.dust.append(Dust(x, y, math.cos(a) * v, math.sin(a) * v, rgb, life + self.rng.randrange(6)))

    def tick_effects(self):
        for d in self.dust:
            d.x += d.vx
            d.y += d.vy
            d.vx *= 0.92
            d.vy *= 0.92
            d.age += 1
        self.dust = [d for d in self.dust if d.age < d.life]

    def draw_effects(self, img, tick, font, small):
        layer = Image.new("RGB", img.size, (0, 0, 0))
        dr = ImageDraw.Draw(layer)
        for d in self.dust:
            k = 1.0 - d.age / d.life
            c = tuple(int(v * k) for v in d.rgb)
            x, y = int(d.x) & ~1, int(d.y) & ~1
            dr.rectangle([x, y, x + d.size - 1, y + d.size - 1], fill=c)
        add_layer(img, layer)
        for n in self.numbers:
            age = tick - n.born
            if age < 0 or age > 50:
                continue
            a = 1.0 if age < 30 else 1.0 - (age - 30) / 20.0
            c = tuple(int(v * a + 30 * (1 - a)) for v in n.rgb)
            text(img, (n.x - 8, n.y - age * 0.6), n.s, small if n.small else font, c)

    def hud(self, img, player, font):
        x0, y0 = SW - 150, 10
        d = ImageDraw.Draw(img)
        d.rectangle([x0, y0, x0 + 120, y0 + 7], fill=(40, 16, 20))
        d.rectangle([x0, y0, x0 + int(120 * player.life / player.life_max), y0 + 7], fill=(214, 52, 62))
        d.rectangle([x0, y0 + 12, x0 + 120, y0 + 19], fill=(16, 20, 48))
        d.rectangle([x0, y0 + 12, x0 + int(120 * player.mana / player.mana_max), y0 + 19], fill=(64, 104, 230))
        text(img, (x0 + 124, y0 - 3), "%d" % player.life, font, (255, 200, 200))
        text(img, (x0 + 124, y0 + 9), "%d" % int(player.mana), font, (200, 210, 255))

    def draw_player(self, img, player, man):
        im = man if player.face >= 0 else man.transpose(Image.FLIP_LEFT_RIGHT)
        if player.poison > 0:
            im = tint_rgb(im, 0.72, 0.95, 0.8)
        alpha = 0.45 if player.immune > 0 and (player.immune // 4) % 2 == 0 else 1.0
        blit(img, im, player.x - 20, player.y - 56, alpha)


def add_layer(img, layer):
    rgb = ImageChops.add(img.convert("RGB"), layer)
    a = img.getchannel("A")
    out = rgb.convert("RGBA")
    out.putalpha(a)
    img.paste(out)


def health_bar(img, cx, y, frac, width=36):
    d = ImageDraw.Draw(img)
    x0 = int(cx - width / 2)
    d.rectangle([x0 - 1, y - 1, x0 + width, y + 4], fill=(20, 20, 24))
    c = (int(255 * min(1.0, 2 * (1 - frac))), int(255 * min(1.0, 2 * frac)), 40)
    d.rectangle([x0, y, x0 + max(1, int(width * frac)) - 1, y + 3], fill=c)


# ---------------------------------------------------------------------------------------------------------------------
# rays (vanilla's Storm Spear bolt)
# ---------------------------------------------------------------------------------------------------------------------
class Bolt:
    def __init__(self, sheet):
        self.frames = [sheet.crop((0, k * sheet.height // 4, sheet.width, (k + 1) * sheet.height // 4)) for k in range(4)]
        self.cache = {}

    def get(self, frame, angle):
        deg = int(round(math.degrees(angle))) % 360
        key = (frame, deg)
        if key not in self.cache:
            self.cache[key] = self.frames[frame].rotate(-deg, resample=Image.NEAREST, expand=True)
        return self.cache[key]


class Ray:
    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.old = []
        self.updates, self.frame, self.fc, self.alive = 0, 0, 0, True

    def update(self):
        self.old.insert(0, (self.x, self.y))
        del self.old[8:]
        self.x += self.vx
        self.y += self.vy
        self.updates += 1
        self.fc += 1
        if self.fc >= 4:
            self.fc = 0
            self.frame = (self.frame + 1) % 4
        if self.updates >= 130 or not (-200 < self.x < SW + 200):
            self.alive = False

    def box(self):
        return (self.x - 7.5, self.y - 7.5, self.x + 7.5, self.y + 7.5)

    def draw(self, img, bolt):
        if bolt is None:
            return
        angle = math.atan2(self.vy, self.vx)
        n = len(self.old)
        for k in range(n - 1, 0, -1):
            t = 1.0 - k / 8.0
            c0, c1 = (120, 200, 255), (40, 80, 255)
            c = tuple(int(c0[i] + (c1[i] - c0[i]) * (1.0 - t)) for i in range(3))
            im = bolt.get(self.frame, angle)
            ox, oy = self.old[k]
            blit_add(img, im, ox - im.width / 2, oy - im.height / 2, 0.7 * t, c)
        im = bolt.get(self.frame, angle)
        blit_add(img, im, self.x - im.width / 2, self.y - im.height / 2)


class Orb:
    """NagaLightningOrb: charge, three aimed rays, fade."""

    def __init__(self, x, y, ident):
        self.x, self.y, self.age, self.aim, self.fired, self.ident = x, y, 0, None, 0, ident

    def fire_tick(self, k):
        return int(ORB["ChargeTicks"] + k * ORB["RayInterval"])

    def life(self):
        return int(ORB["Life"])

    def step(self, player, rays, scene):
        self.age += 1
        for k in range(int(ORB["Rays"])):
            if self.age == self.fire_tick(k) - ORB["AimTicks"]:
                cx, cy = player.centre()
                tx, ty = cx + player.vx * 6 - self.x, cy + player.vy * 6 - self.y
                self.aim = math.atan2(ty, tx)
            if self.age == self.fire_tick(k) and self.aim is not None:
                dx, dy = math.cos(self.aim), math.sin(self.aim)
                rays.append(Ray(self.x + dx * 12, self.y + dy * 12, dx * ORB["RaySpeed"], dy * ORB["RaySpeed"]))
                self.fired = k + 1
                scene.sparks(self.x, self.y, 6, 3.5)
        if self.age % 5 == 0:
            scene.sparks(self.x, self.y, 1, 2.0 * min(1.0, self.age / ORB["ChargeTicks"]))
        return self.age < self.life()

    def aiming(self):
        for k in range(int(ORB["Rays"])):
            f = self.fire_tick(k)
            if f - ORB["AimTicks"] <= self.age < f and self.aim is not None:
                return (self.age - (f - ORB["AimTicks"])) / ORB["AimTicks"]
        return None

    def draw(self, img, shaders, tick):
        t = self.aiming()
        if t is not None:
            layer = Image.new("RGB", img.size, (0, 0, 0))
            d = ImageDraw.Draw(layer)
            c = tuple(int(v * (0.25 + 0.6 * t)) for v in STORM)
            crawl = (tick / 60.0 * 90.0) % 16.0
            dx, dy = math.cos(self.aim), math.sin(self.aim)
            dd = 20.0 + crawl
            while dd < ORB["LineLength"]:
                x0, y0 = self.x + dx * dd, self.y + dy * dd
                x1, y1 = x0 + dx * 8, y0 + dy * 8
                d.line([(round(x0 / 2) * 2, round(y0 / 2) * 2), (round(x1 / 2) * 2, round(y1 / 2) * 2)], fill=c, width=2)
                dd += 16.0
            add_layer(img, layer)
        charge = min(1.0, self.age / ORB["ChargeTicks"])
        fade = min(1.0, (self.life() - self.age) / ORB["FadeTicks"])
        flash = max(0.0, 1.0 - (self.age - self.fire_tick(self.fired - 1)) / 8.0) if self.fired > 0 else 0.0
        im = shaders.orb(round(tick / 60.0 + self.ident * 0.37, 3), round(charge * fade, 3), round(flash, 3))
        if im is not None:
            s = int(ORB["Size"])
            blit_add(img, im, (int(round(self.x)) - s // 2) & ~1, (int(round(self.y)) - s // 2) & ~1)


# ---------------------------------------------------------------------------------------------------------------------
# scene 1: the Mage's lightning orb
# ---------------------------------------------------------------------------------------------------------------------
def scene_orb(ctx, frames):
    sc = Scene(ctx, pillar=True)
    naga, man, font, small = ctx["mage"], ctx["man"], ctx["font"], ctx["small"]
    player = Player(110)
    player.walk, player.speed = 0, 1.4                          # it stands till the orb is out (the cast is at 30+ tiles)
    mage = Mage(640)
    mage.age = 0
    orbs, rays = [], []
    cast_at = int(BASE["ArrivalTicks"]) + 6
    for tick in range(cast_at + 36 + int(ORB["Life"]) + 7):
        mage.age += 1
        if mage.age == 1:
            for i in range(16):
                a = i * math.tau / 16
                rx, ry = math.cos(a) * BASE["Width"], math.sin(a) * BASE["Height"] * 0.6
                c = (90, 210, 120) if i % 2 == 0 else (170, 80, 255)
                sc.dust.append(Dust(mage.x + rx, mage.y - BASE["Height"] / 2 + ry, -rx * 0.06, -ry * 0.06, c, 26))
        if tick == cast_at:
            mage.cast("orb")
        if mage.state != "walk":
            mage.timer += 1
            if mage.timer == MAGE["ConjureTick"]:
                hx, hy = mage.hand()
                orbs.append(Orb(hx + mage.face * MAGE["OrbAhead"], hy - MAGE["OrbAbove"], len(orbs) + 1))
                sc.sparks(hx, hy, 8, 3.0)
                player.walk = 1
            if mage.timer >= MAGE["CastTicks"]:
                mage.state, mage.timer = "walk", 0
        orbs = [o for o in orbs if o.step(player, rays, sc)]
        for r in rays:
            for _ in range(2):                                    # extraUpdates 1: two updates a tick
                r.update()
                if r.alive and player.immune == 0 and boxes_touch(r.box(), player.box()):
                    player.hurt(int(MAGE["RayDamage"]), 1 if r.vx > 0 else -1, sc.numbers, tick)
                    sc.sparks(*player.centre(), 8, 3.0)
                    r.alive = False
                if not r.alive:
                    break
        rays = [r for r in rays if r.alive]
        player.update()
        sc.tick_effects()
        if tick < 12 or tick % TPF:
            continue
        img = sc.bg.copy()
        arrive = min(1.0, mage.age / BASE["ArrivalTicks"])
        naga.draw(img, mage.frame(tick), mage.x, mage.y, mage.face > 0, arrive, arrive)
        sc.draw_player(img, player, man)
        for o in orbs:
            o.draw(img, ctx["shaders"], tick)
        for r in rays:
            r.draw(img, ctx["bolt"])
        sc.draw_effects(img, tick, font, small)
        sc.hud(img, player, small)
        text(img, (10, 8), "Naga Mage: a lightning orb, three rays through walls", font)
        text(img, (10, 26), "charges 45 ticks, then a 20-tick aim line before each ray (%d Expert)" % MAGE["RayDamage"], small)
        frames.append(img)


# ---------------------------------------------------------------------------------------------------------------------
# scene 2: the barrier
# ---------------------------------------------------------------------------------------------------------------------
class Barrier:
    def __init__(self, x):
        self.x = x                                              # its plane (the column's centre)
        self.age, self.ring_y, self.ring_age, self.broken = 0, 0.0, 99, False
        self.top, self.bottom = CEIL, GROUND
        self.life = self.life_max = int(BAR["Life"])

    def fade(self):
        a = self.age
        f = min(1.0, a / BAR["FadeInTicks"]) * min(1.0, (BAR["LifeTicks"] - a) / BAR["FadeOutTicks"])
        return max(0.0, min(1.0, f * (0.55 + 0.45 * self.life / self.life_max)))

    def ring(self, y):
        self.ring_y, self.ring_age = y, 0

    def draw(self, img, shaders, tick):
        hw, m = WARDS["QuadHalfWidth"], WARDS["QuadMargin"]
        qx, qy = int(self.x - hw), int(self.top - m)
        qw, qh = int(hw * 2), int(self.bottom - self.top + m * 2)
        ripple = 1.0 - self.ring_age / BAR["RippleTicks"] if self.ring_age < BAR["RippleTicks"] else 0.0
        im = shaders.ward(round(tick / 60.0 + 3.1, 3), qw, qh, (self.bottom - self.top) * 0.5,
                          round(self.ring_y - (qy + qh * 0.5), 1), round(ripple, 3), round(self.fade(), 3))
        if im is not None:
            blit_add(img, im, qx, qy)


def scene_barrier(ctx, frames):
    sc = Scene(ctx)
    naga, man, font, small = ctx["mage"], ctx["man"], ctx["font"], ctx["small"]
    player = Player(300)
    player.walk = 1
    mage = Mage(640)
    barrier = None
    cut, total = 150, 186
    for tick in range(total):
        if tick == 8:
            mage.cast("barrier")
        if mage.state != "walk":
            mage.timer += 1
            if mage.timer == MAGE["ConjureTick"]:
                gap = max(48.0, min(112.0, abs(player.x - mage.x) * 0.5))
                col = int((mage.x - gap) / 16)
                barrier = Barrier(col * 16 + 8)
                hx, hy = mage.hand()
                sc.sparks(hx, hy, 8, 3.0)
            if mage.timer >= MAGE["CastTicks"]:
                mage.state, mage.timer = "walk", 0
        if tick == cut:                                          # 8 seconds later: its last 44 ticks
            barrier.age = int(BAR["LifeTicks"]) - 44
            player.walk, player.vx, player.stun = 0, 0.0, 0
            player.x = barrier.x - 90
        before = player.x
        player.update()
        if barrier is not None:
            barrier.age += 1
            if barrier.age == 1:
                barrier.ring(barrier.bottom - 8)
            barrier.ring_age += 1
            side = -1 if before < barrier.x else 1
            hw = BAR["HalfThick"]
            reached = player.x + player.W / 2 > barrier.x - hw if side < 0 else player.x - player.W / 2 < barrier.x + hw
            if reached:
                player.x = barrier.x - hw - player.W / 2 - 1 if side < 0 else barrier.x + hw + player.W / 2 + 1
                player.vx = side * BAR["RepelSpeed"]
                player.vy = min(player.vy, -BAR["RepelLift"])
                player.stun = 26
                barrier.ring(player.centre()[1])
                sc.sparks(barrier.x, player.centre()[1], 6, 2.5, (198, 189, 255))
            if barrier.age >= BAR["LifeTicks"] - 4 and not barrier.broken:
                barrier.broken = True
                for _ in range(12):
                    sc.dust.append(Dust(barrier.x + sc.rng.uniform(-8, 8), sc.rng.uniform(barrier.top, barrier.bottom),
                                        sc.rng.uniform(-3, 3), sc.rng.uniform(-2, 2), (150, 220, 255), 22))
            if barrier.age >= BAR["LifeTicks"]:
                barrier = None
        sc.tick_effects()
        if tick % TPF or 111 <= tick < cut:                         # Cut from the first rebound to the fade.
            continue
        img = sc.bg.copy()
        if barrier is not None:
            barrier.draw(img, ctx["shaders"], tick)
        naga.draw(img, mage.frame(tick), mage.x, mage.y, mage.face > 0)
        sc.draw_player(img, player, man)
        sc.draw_effects(img, tick, font, small)
        sc.hud(img, player, small)
        if tick < cut:
            text(img, (10, 8), "Naga Mage: a barrier when the target is within 30 tiles", font)
            text(img, (10, 26), "floor to ceiling, the ruins' ward look; %d life, gone after 8 s; it throws players back" % BAR["Life"], small)
        else:
            text(img, (10, 8), "8 seconds later: it fades and breaks", font)
        frames.append(img)


# ---------------------------------------------------------------------------------------------------------------------
# scene 3: the lightning shield, the Raider's lunge, Infused Poison
# ---------------------------------------------------------------------------------------------------------------------
class Shot:
    def __init__(self, x, y, tx, ty):
        a = math.atan2(ty - y, tx - x)
        self.x, self.y, self.vx, self.vy, self.alive = x, y, math.cos(a) * 14, math.sin(a) * 14, True


def scene_shield(ctx, frames):
    sc = Scene(ctx)
    mage_art, raider_art, man, font, small = ctx["mage"], ctx["raider"], ctx["man"], ctx["font"], ctx["small"]
    player = Player(220)
    mage = Mage(640)
    raider = Raider(500)
    raider.life = int(raider.life_max * 0.78)                   # wounded before the shield goes up
    raider.chase = False
    shield = None                                                # [age, life, flash]
    shots = []
    shoot_at = (52, 66, 80, 94)
    run_at = 112
    poisoned_at = None
    total = 268                                                 # Through the first poison and healing tick.
    for tick in range(total):
        if tick == 10:
            mage.cast("shield")
        if mage.state != "walk":
            mage.timer += 1
            if mage.timer == MAGE["ConjureTick"]:
                shield = {"age": 0, "life": int(SHIELD["Life"]), "flash": 0}
                hx, hy = mage.hand()
                sc.sparks(hx, hy, 8, 3.0)
                sc.sparks(raider.x, raider.y - 42, 14, 4.0)
            if mage.timer >= MAGE["CastTicks"]:
                mage.state, mage.timer = "walk", 0
        if tick in shoot_at:
            cx, cy = player.centre()
            shots.append(Shot(cx + 10, cy - 4, raider.x, raider.y - BASE["Height"] / 2))
        if tick == run_at:
            raider.chase = True
            raider.timer = 0
        was_leaping = raider.state == "leap"
        raider.step(player)
        if raider.state == "leap" and player.immune == 0 and boxes_touch(raider.box(), player.box()):
            extra = int(SHIELD["ExtraContact"]) if shield else 0
            player.hurt(int(RAIDER["ContactDamage"]) + extra, raider.face, sc.numbers, tick, 1.3)
            player.poison = int(RAIDER["PoisonTicks"])
            poisoned_at = tick
            sc.sparks(*player.centre(), 10, 3.0, (151, 82, 201))
        if shield is not None:
            shield["age"] += 1
            if shield["flash"] > 0:
                shield["flash"] -= 1
        for s in shots:
            s.x += s.vx
            s.y += s.vy
            if shield is not None:
                bx0, by0, bx1, by1 = raider.box()
                m = SHIELD["Margin"]
                if bx0 - m < s.x < bx1 + m and by0 - m < s.y < by1 + m:
                    s.alive = False
                    dmg = 46
                    shield["life"] -= dmg
                    shield["flash"] = int(SHIELD["FlashTicks"])
                    sc.numbers.append(Number(s.x - 4, s.y - 12, str(dmg), (255, 160, 80), tick))
                    sc.sparks(s.x, s.y, 3, 2.5)
            if s.x > SW:
                s.alive = False
        shots = [s for s in shots if s.alive]
        player.update()
        if player.poison > 0:
            player.poison -= 1
            player.mana_owed += POISON["ManaPerSecond"] / 60.0
            take = int(player.mana_owed)
            if take:
                player.mana_owed -= take
                player.mana = max(0.0, player.mana - take)
            if poisoned_at is not None and (tick - poisoned_at) % 60 == 59:
                lose = int(POISON["LifePerSecond"])
                player.life = max(1, player.life - lose)
                sc.numbers.append(Number(player.x + 4, player.y - player.H - 2, str(lose), (200, 60, 120), tick, True))
                heal = min(lose, raider.life_max - raider.life)
                if heal > 0:
                    raider.life += heal
                    sc.numbers.append(Number(raider.x - 6, raider.y - 118, "+%d" % heal, (100, 255, 120), tick, True))
            if tick % 6 == 0:
                bx0, by0, bx1, by1 = player.box()
                c = (151, 82, 201) if sc.rng.random() < 0.5 else (90, 210, 120)
                sc.dust.append(Dust(sc.rng.uniform(bx0, bx1), sc.rng.uniform(by0, by1), 0.0, -0.8, c, 30))
        sc.tick_effects()
        if tick % TPF:
            continue
        img = sc.bg.copy()
        mage_art.draw(img, mage.frame(tick), mage.x, mage.y, mage.face > 0)
        raider_art.draw(img, raider.frame(tick), raider.x, raider.y, raider.face > 0)
        sc.draw_player(img, player, man)
        if shield is not None:
            bw, bh = int(RIG["BubbleWidth"]), int(RIG["BubbleHeight"])   # NagaShield: round a Naga's whole art (0.37.2)
            fade = min(1.0, shield["age"] / 16.0) * (0.6 + 0.4 * shield["life"] / SHIELD["Life"])
            flash = shield["flash"] / SHIELD["FlashTicks"]
            im = ctx["shaders"].shield(round(tick / 60.0 + 1.7, 3), bw, bh, round(fade, 3), round(flash, 3))
            if im is not None:
                cx, cy = raider.x + RIG["BubbleX"] * (-1 if raider.face > 0 else 1), raider.y + RIG["BubbleY"]
                blit_add(img, im, (int(round(cx - bw / 2))) & ~1, (int(round(cy - bh / 2))) & ~1)
        layer = Image.new("RGB", img.size, (0, 0, 0))
        d = ImageDraw.Draw(layer)
        for s in shots:
            d.line([(s.x - s.vx * 0.5, s.y - s.vy * 0.5), (s.x, s.y)], fill=(255, 230, 150), width=2)
        add_layer(img, layer)
        health_bar(img, raider.x, GROUND + 6, raider.life / raider.life_max)
        if shield is not None:
            health_bar(img, raider.x, GROUND + 16, max(0, shield["life"]) / SHIELD["Life"], 44)
        sc.draw_effects(img, tick, font, small)
        sc.hud(img, player, small)
        if poisoned_at is None:
            text(img, (10, 8), "Lightning shield on a wounded Naga Raider: %d life, +%d contact" % (SHIELD["Life"], SHIELD["ExtraContact"]), font)
            text(img, (10, 26), "shots strike the bubble, not the Raider; then it lunges", small)
        else:
            text(img, (10, 8), "Infused Poison: %d life and %d mana a second, healing the Raider" % (POISON["LifePerSecond"], POISON["ManaPerSecond"]), font)
            text(img, (10, 26), "the lunge: %d + %d (the shield's) contact" % (RAIDER["ContactDamage"], SHIELD["ExtraContact"]), small)
        frames.append(img)


# ---------------------------------------------------------------------------------------------------------------------
# outputs
# ---------------------------------------------------------------------------------------------------------------------
def context(shaders, folder):
    bolt_path = os.path.join(folder, "Projectile_732.png") if folder else None
    if shaders.jobs is None and (not bolt_path or not os.path.exists(bolt_path)):
        sys.exit("missing %s: export vanilla's Storm Spear bolt with the harness's xnb mode first" % bolt_path)
    return {"mage": Naga("NagaMage"), "raider": Naga("NagaRaider"), "man": mannequin(), "shaders": shaders,
            "bolt": Bolt(load(bolt_path)) if bolt_path and os.path.exists(bolt_path) else None,
            "font": ImageFont.truetype(FONT, 13), "small": ImageFont.truetype(FONT, 11)}


def gif(ctx):
    frames = []
    scene_orb(ctx, frames)
    scene_barrier(ctx, frames)
    scene_shield(ctx, frames)
    if ctx["shaders"].jobs is not None:
        return
    path = OUT + "2026-12-12_npc-nagas.gif"
    pal = [f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(frames), len(frames) * TPF / 60, os.path.getsize(path) / 1e6))


def png(ctx):
    sh = ctx["shaders"]
    font, small = ctx["font"], ctx["small"]
    cw, ch = int(RIG["CellWidth"]), int(RIG["CellHeight"])
    ox, oy = int(RIG["OriginX"]), int(RIG["OriginY"])
    pad = 6
    width = 9 * (cw + pad) + pad
    dark, light = (34, 34, 42, 255), (196, 192, 178, 255)
    rows = []

    def band(title, h, bg):
        im = Image.new("RGBA", (width, h + 22), bg)
        text(im, (pad, 3), title, font)
        return im

    for v in ("mage", "raider"):
        art = ctx[v]
        b = band("%s: frames 0-17 (idle 0-3, walk 4-11, %s 12-17), game size" % (art.name, "cast" if v == "mage" else "lunge"), 2 * (ch + 16), dark)
        for f in range(int(RIG["Frames"])):
            x = pad + (f % 9) * (cw + pad)
            y = 22 + (f // 9) * (ch + 16)
            art.draw(b, f, x + ox, y + oy, False)
            text(b, (x + 2, y + ch - 2), str(f), small, (150, 150, 160))
        rows.append(b)
    b = band("planes apart (far, middle, near, glow) over light: the Mage casting, the Raider leaping", ch + 8, light)
    x = pad
    for v, f in (("mage", 14), ("raider", 15)):
        art = ctx[v]
        cells = {layer: art.cell(layer, f, False) for layer in ("far", "mid", "near", "glow")}
        boxes = [c.getchannel("A").getbbox() for c in cells.values() if c.getchannel("A").getbbox()]
        x0, x1 = min(bx[0] for bx in boxes), max(bx[2] for bx in boxes)   # the frame's own width: nothing cropped
        for layer, c in cells.items():
            if x + (x1 - x0) > width:
                break
            blit(b, c.crop((x0, 0, x1, c.height)), x, 22)
            x += x1 - x0 + 2
        x += 8
    rows.append(b)
    fx = band("the storm shader (FNA renders): orb charging 0.2 / 0.6 / 1.0 / a ray leaving; shield; barrier; the ray; Infused Poison; banners",
              236, dark)
    x = pad
    for i, (c, f) in enumerate(((0.2, 0.0), (0.6, 0.0), (1.0, 0.0), (1.0, 1.0))):
        im = sh.orb(0.9 + i * 0.4, c, f)
        if im is not None:
            blit_add(fx, im.resize((112, 112), Image.NEAREST), x, 40)
        x += 118
    for i, (fade, flash) in enumerate(((1.0, 0.0), (0.7, 1.0))):
        bw, bh = int(RIG["BubbleWidth"]), int(RIG["BubbleHeight"])
        im = sh.shield(0.5 + i, bw, bh, fade, flash)
        if im is not None:
            blit_add(fx, im, x, 30)
        x += bw + 6
    im = sh.ward(1.3, 56, 204, 86.0, 30.0, 0.7, 1.0)
    if im is not None:
        blit_add(fx, im, x, 26)
    x += 62
    if ctx["bolt"] is not None:
        for k in range(4):
            blit_add(fx, ctx["bolt"].frames[k].resize((68, 32), Image.NEAREST), x, 40 + k * 36)
        x += 76
    icon = load(N + "InfusedPoison.png")
    blit(fx, icon, x, 40)
    blit(fx, icon.resize((128, 128), Image.NEAREST), x, 80)
    x += 136
    for n in ("NagaMage", "NagaRaider"):
        ban = load("Content/Banners/Items/%sBanner.png" % n)
        blit(fx, ban.resize((ban.width * 3, ban.height * 3), Image.NEAREST), x, 40)
        x += ban.width * 3 + 8
    rows.append(fx)
    if sh.jobs is not None:
        return
    out = Image.new("RGBA", (width, sum(r.height for r in rows)), dark)
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    path = OUT + "2026-12-12_npc-nagas.png"
    out.save(path)
    print("%s: %dx%d" % (path, out.width, out.height))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs")
    ap.add_argument("--shader-dir", required=True)
    ap.add_argument("--only", default="gif,png")
    args = ap.parse_args()
    os.makedirs(args.shader_dir, exist_ok=True)
    jobs = {} if args.jobs else None
    shaders = Shaders(args.shader_dir, jobs)
    ctx = context(shaders, args.shader_dir)
    only = args.only.split(",")
    if "gif" in only:
        gif(ctx)
    if "png" in only:
        png(ctx)
    if jobs is not None:
        with open(args.jobs, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(jobs.values()) + "\n")
        print("wrote %d shader jobs to %s" % (len(jobs), args.jobs))


if __name__ == "__main__":
    main()
