"""D5 visual proofs for Cogpunk 0.27.0 (the Hellsparkler and the cut-explosive rule). Run from the repo root:

    python -P tools/sim/update_0_27_0_sim.py [--only gif|png] [--out DIR]

The GIF replays, tick by tick, the Hellsparkler's left click (SparklerLayer's four hammer beats over the 42-tick use, the
glow sheet full-bright, Sparkler.ShowerSparks' fan of five Wand of Sparking sparks with the decompiled spark motion: straight
for 20 ticks, then x0.99 and +0.1 a tick, gone at 60; their Torch dust; local immunity, two pierces) against a dummy, and
its right click (GunbladeSlash: the smoothstep sweep through Arc in Ticks, the swept-blade test against each enemy
projectile's cut box, the Aether crescent, the weapon turned by TipTilt with its lantern glowing) cutting a Mechactus spike
(it just goes) and then the Mechactus cactus nuke (SkillCut + MechactusMissile.DetonateWhenCut: a SkillCutBlast of the
nuke's own damage and radius where it was cut, and its six spikes all round). Every number comes from the C# constants.
It leaves out lighting, tile collision (a flat floor), the dust's exact randomness, netcode and the camera; the nuke flies
the real arc formula (MechactusMissile.EvalArc) towards a landing spot next to the player.

Writes:
  docs/media/2026-12-08_weapon-hellsparkler.gif          left-click bursts, the bayonet slash, a cut spike, a cut nuke
  docs/media/2026-12-08_weapon-hellsparkler-sprites.png  icon, the four held beats (+ glow) and the slash crescents, 4x
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif as BaseGif, polished_player, TPF  # noqa: E402

FONT_PATH = "C:/Windows/Fonts/consolab.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "C:/Windows/Fonts/arial.ttf"


class Gif(BaseGif):
    """The shared writer with a full adaptive palette per frame (255 colours, no dither): the sprites keep their own."""

    def save(self, path):
        pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in self.frames]
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
        print("%s: %d frames, %.1f s, %.2f MB" % (path, len(self.frames), len(self.frames) * TPF / 60, os.path.getsize(path) / 1e6))


MW = "Content/Mechanist/Weapons/"
MB = "Content/Bosses/Mechactus/"
K = consts(MW + "Hellsparkler.cs", MW + "SparklerLayer.cs")
KC = consts("Content/Mechanist/SkillCut.cs", "Content/Underground/Projectiles/BoombatBlast.cs", "Content/Underground/NPCs/BoombatRigData.cs")
KM = consts(MB + "Projectiles/MechactusProjectiles.cs", MB + "Mechactus.cs")
# GunbladeSlash's defaults (virtual properties, not constants): the trail's 12-degree steps, its 3-tick sweep, 0.1..0.9 span
TRAIL_STEP, TRAIL_TICKS, TRAIL_MIN, TRAIL_FULL, TRAIL_ALPHA = math.radians(12), 3, 0.1, 0.9, 0.7
HOLD_X, HOLD_Y = -8, 1                                     # Hellsparkler.Holdout (a static Vector2, not a constant)
SPARK_SPEED = K["ShotSpeed"]


def load(p):
    return Image.open(p).convert("RGBA")


def cells(sheet, w, h, n, gap=2):
    return [sheet.crop((0, k * (h + gap), w, k * (h + gap) + h)) for k in range(n)]


ICON = load(MW + "Hellsparkler.png")
FW, FH = ICON.size
HELD = cells(load(MW + "Hellsparkler_Held.png"), FW, FH, 4)
GLOW = cells(load(MW + "Hellsparkler_Held_Glow.png"), FW, FH, 4)
TRAIL = cells(load(MW + "HellsparklerSlashTrail.png"), K["TrailW"], K["TrailH"], K["TrailFrames"], K["TrailGap"])
SPIKE = load("Content/Desert/Weapons/CaktiSpike.png").crop((0, 0, 18, 18))
NUKE = cells(load(MB + "Projectiles/MechactusMissile.png"), 42, 72, 2)
BLAST_SHEET = load("Content/Underground/Projectiles/BoombatBlast.png")
BLAST_FH = BLAST_SHEET.height // KC["BlastFrames"]
BLAST = [BLAST_SHEET.crop((0, k * BLAST_FH, BLAST_SHEET.width, k * BLAST_FH + BLAST_FH - 2)) for k in range(KC["BlastFrames"])]
PLAYER = polished_player(flip=False)

W, H, GROUND = 480, 250, 204
EM = [(77, 20, 10), (163, 48, 26), (236, 113, 40), (255, 199, 90)]


# ---- drawing helpers ---------------------------------------------------------------------------------------------
def over(img, src, xy, opacity=1.0):
    if opacity >= 1.0:
        img.alpha_composite(src, (int(xy[0]), int(xy[1])) if xy[0] >= 0 and xy[1] >= 0 else (0, 0)) if xy[0] >= 0 and xy[1] >= 0 \
            else paste_clipped(img, src, xy)
        return
    a = src.getchannel("A").point(lambda v: int(v * opacity))
    s = src.copy()
    s.putalpha(a)
    paste_clipped(img, s, xy)


def paste_clipped(img, src, xy):
    x, y = int(xy[0]), int(xy[1])
    l, t = max(0, -x), max(0, -y)
    r, b = min(src.width, img.width - x), min(src.height, img.height - y)
    if r <= l or b <= t:
        return
    img.alpha_composite(src.crop((l, t, r, b)), (x + l, y + t))


def add_light(img, src, xy, opacity=1.0):
    """Additive drawing (alpha 0 in the game): each lit pixel adds its colour."""
    x0, y0 = int(xy[0]), int(xy[1])
    sp, ip = src.load(), img.load()
    for yy in range(src.height):
        y = y0 + yy
        if not 0 <= y < img.height:
            continue
        for xx in range(src.width):
            r, g, b, a = sp[xx, yy]
            if not a:
                continue
            x = x0 + xx
            if 0 <= x < img.width:
                q = ip[x, y]
                ip[x, y] = (min(255, q[0] + int(r * opacity)), min(255, q[1] + int(g * opacity)), min(255, q[2] + int(b * opacity)), 255)


def draw_turned(img, sprite, at, origin, angle, flip_v=False, flip_h=False, opacity=1.0, additive=False):
    """SpriteBatch.Draw with a rotation and an origin, nearest neighbour (the GPU's point sampling)."""
    s = sprite
    if flip_v:
        s = s.transpose(Image.FLIP_TOP_BOTTOM)
    if flip_h:
        s = s.transpose(Image.FLIP_LEFT_RIGHT)
    ox, oy = origin
    r = int(math.ceil(max(math.hypot(cx - ox, cy - oy) for cx in (0, s.width) for cy in (0, s.height)))) + 2
    pad = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    pad.paste(s, (int(round(r - ox)), int(round(r - oy))))
    if abs(angle) > 1e-4:
        pad = pad.rotate(-math.degrees(angle), resample=Image.NEAREST, center=(r, r))
    xy = (int(round(at[0] - r)), int(round(at[1] - r)))
    if additive:
        add_light(img, pad, xy, opacity)
    else:
        over(img, pad, xy, opacity)


def backdrop():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    bands = [(64, 70, 96), (72, 80, 108), (82, 92, 120), (94, 104, 132), (108, 118, 144)]
    for k, c in enumerate(bands):
        d.rectangle([0, k * GROUND // len(bands), W, (k + 1) * GROUND // len(bands)], fill=c + (255,))
    d.rectangle([0, GROUND, W, H], fill=(92, 68, 48, 255))
    d.rectangle([0, GROUND, W, GROUND + 3], fill=(124, 96, 64, 255))
    for x in range(0, W, 16):                                  # tile seams, a block grid to read 16 px tiles by
        d.line([x, GROUND + 4, x, H], fill=(84, 62, 44, 255))
    return img


def dummy(img, x, flash):
    """A straw training dummy standing on the floor (its box: 30 x 46, centre x)."""
    d = ImageDraw.Draw(img)
    c = (236, 200, 120) if flash else (196, 150, 84)
    d.rectangle([x - 2, GROUND - 46, x + 2, GROUND], fill=(110, 76, 44))
    d.rectangle([x - 15, GROUND - 40, x + 15, GROUND - 16], fill=c, outline=(90, 60, 30))
    d.ellipse([x - 9, GROUND - 58, x + 9, GROUND - 40], fill=c, outline=(90, 60, 30))
    d.line([x - 15, GROUND - 32, x + 15, GROUND - 32], fill=(150, 40, 40), width=2)


# ---- the sim ---------------------------------------------------------------------------------------------------
class Pops:
    def __init__(self):
        self.items = []

    def add(self, x, y, text, color):
        self.items.append([x, y, text, color, 0])

    def tick(self):
        for p in self.items:
            p[1] -= 0.7
            p[4] += 1
        self.items = [p for p in self.items if p[4] < 40]

    def draw(self, gif, img):
        for x, y, text, color, age in self.items:
            gif.text(img, (int(x) - 8, int(y)), text, fill=color)


class Spark:
    """ProjectileID.WandOfSparkingSpark (decompiled AI 954): straight for 20 ticks, then x0.99 and +0.1 a tick; gone at 60;
    10 x 10; two pierces; Mechanist damage with its own 15-tick immunity."""

    def __init__(self, pos, vel):
        self.x, self.y = pos
        self.vx, self.vy = vel
        self.ai = 0
        self.pierce = 2
        self.hit_at = -999
        self.alive = True

    def tick(self, dust, rng):
        self.ai += 1
        level = 100
        if self.ai > 20:
            level = int(100 * (1 - (self.ai - 20) / 40))
            if self.ai - 20 >= 40:
                self.alive = False
                return
        if self.ai <= 10:
            level = self.ai * 10
        if self.ai > 3 and rng.randrange(100) < level:
            dust.append([self.x + rng.uniform(-3, 3), self.y + rng.uniform(-3, 3), self.vx * 0.5 + rng.uniform(-0.6, 0.6),
                         self.vy * 0.5 + rng.uniform(-0.6, 0.6), 0])
        if self.ai >= 20:
            self.vx *= 0.99
            self.vy += 0.1
        self.x += self.vx
        self.y += self.vy
        if self.y > GROUND - 2:
            self.alive = False                                  # the floor (tile collision kills it)


def shower(sparks, center, aim, rng):
    """Sparkler.ShowerSparks with the Hellsparkler's numbers."""
    dx, dy = math.cos(aim), math.sin(aim)
    ux, uy = dy, -dx                                            # up for a gun facing right: aim turned by -90 degrees
    pos = (center[0] + dx * K["MuzzleForward"] + ux * K["MuzzleUp"], center[1] + dy * K["MuzzleForward"] + uy * K["MuzzleUp"])
    half = math.radians(K["SpreadDegrees"] * 0.5)
    n = K["SparkCount"]
    for i in range(n):
        frac = (i / (n - 1)) * 2 - 1 if n > 1 else 0
        a = aim + frac * half + rng.uniform(-0.035, 0.035)
        sp = SPARK_SPEED * rng.uniform(0.92, 1.08)
        sparks.append(Spark(pos, (math.cos(a) * sp, math.sin(a) * sp)))
    return pos


def slash_angle(elapsed, aim, side=1):
    t = min(1.0, max(0.0, elapsed / K["Ticks"]))
    return aim - side * K["Arc"] * 0.5 + side * K["Arc"] * (t * t * (3 - 2 * t))


def blade_hits(hand, elapsed, aim, box):
    """GunbladeSlash.SweptBladeHits: four blade lines across this tick's sweep, CutWidth wide, against a box."""
    now, before = slash_angle(elapsed, aim), slash_angle(elapsed - 1, aim)
    for step in range(4):
        a = before + (now - before) * step / 3
        for k in range(25):
            u = k / 24 * K["Reach"]
            x, y = hand[0] + math.cos(a) * u, hand[1] + math.sin(a) * u
            hw = K["BladeWidth"] / 2
            if box[0] - hw < x < box[2] + hw and box[1] - hw < y < box[3] + hw:
                return True
    return False


def draw_slash(img, hand, elapsed, aim):
    """GunbladeSlash.PreDraw (side +1): the crescent added, the weapon turned by TipTilt about its grip, the glow."""
    angle = slash_angle(elapsed, aim)
    span = abs(angle - slash_angle(elapsed - TRAIL_TICKS, aim))
    if span >= TRAIL_MIN and elapsed > 0:
        frame = min(K["TrailFrames"], max(1, int(span / TRAIL_STEP + 0.5))) - 1
        opacity = TRAIL_ALPHA * min(1.0, max(0.35, span / TRAIL_FULL))
        draw_turned(img, TRAIL[frame], hand, (K["TrailPivotX"], K["TrailPivotY"]), angle, opacity=opacity, additive=True)
    rot = angle + K["TipTilt"]
    draw_turned(img, ICON, hand, (K["GripX"], K["GripY"]), rot)
    draw_turned(img, GLOW[K["GlowFrame"]], hand, (K["GripX"], K["GripY"]), rot)


def beat(anim, anim_max):
    """SparklerLayer.FrameFor."""
    done = 1 - anim / max(1, anim_max)
    return 0 if done < K["StrikeUntil"] else 1 if done < K["ReboundUntil"] else 2 if done < K["CockedUntil"] else 3


def draw_held(img, center, aim, frame):
    """SparklerLayer.Draw facing right: the frame's left middle at the item location, the holdout's pivot, turned by aim."""
    at = (center[0] - 2, center[1] + HOLD_Y)
    origin = (-HOLD_X, FH // 2)
    draw_turned(img, HELD[frame], at, origin, aim)
    draw_turned(img, GLOW[frame], at, origin, aim)


def eval_arc(start, dest, u):
    x = start[0] + (dest[0] - start[0]) * u
    base = start[1] + (dest[1] - start[1]) * u * u
    return x, base - math.sin(u * math.pi) * KM["ArcPeakHeight"]


def run_gif(path):
    gif = Gif(FONT_PATH)
    rng = random.Random(27)
    px = 92
    center = (px, GROUND - 21)                                  # the player's 20 x 42 box on the floor
    target_x = 250
    sparks, dust, pops = [], [], Pops()
    spikes = []                                                 # [x, y, vx, vy, cut]
    blasts = []                                                 # [x, y, age, radius]
    steam, steam_max = 45, 45
    anim, anim_max = 0, K["UseTime"]
    shots = [30, 30 + K["UseTime"], 30 + 2 * K["UseTime"], 30 + 3 * K["UseTime"]]
    aims = [0.0, -0.10, 0.06, -0.04]
    slash = None                                                # [start tick, aim]
    slash_plan = []
    dummy_flash = 0
    spike_t0, nuke_t0 = 236, 318
    nuke = None
    nuke_start, nuke_dest = (W + 140, -60), (px + 44, GROUND)
    player_hurt = 0
    since_attack = 999
    caption = ""
    TOTAL = 480
    current_aim = 0.0

    def spike_at(t):
        return 490 - KM["ArcSpikeSpeed"] * (t - spike_t0 + 1), center[1] - 6

    def nuke_at(t):
        return eval_arc(nuke_start, nuke_dest, min(1.0, (t - nuke_t0 + 1) / KM["FlightTicks"]))

    def plan(pos_at, t_from, t_to, half):
        """The first right click (aimed at where the projectile will be three ticks on) whose sweep cuts it."""
        for ts in range(t_from, t_to):
            x, y = pos_at(ts + 3)
            aim = math.atan2(y - center[1], x - center[0])
            for e in range(1, int(K["Ticks"]) + 1):
                bx, by = pos_at(ts + e - 1)
                if blade_hits(center, e, aim, (bx - half, by - half, bx + half, by + half)):
                    return ts, aim
        raise SystemExit("no slash cuts it")

    # the right clicks: the first as the spike closes in; the second as the nuke comes down over the player
    slash_plan = [plan(spike_at, spike_t0 + 10, spike_t0 + 60, 6), plan(nuke_at, nuke_t0 + 60, nuke_t0 + 90, KM["CutHalf"])]
    print("slashes at", [(ts, round(math.degrees(a), 1)) for ts, a in slash_plan])
    for t in range(TOTAL):
        # ---- input
        if t in shots:
            i = shots.index(t)
            anim = anim_max
            steam -= K["Cost"]
            since_attack = 0
            shower(sparks, center, aims[i], rng)
            current_aim = aims[i]
        for (ts, a) in slash_plan:
            if t == ts and steam >= K["SlashSteamCost"]:
                slash = [t, a, False]
                steam -= K["SlashSteamCost"]
                since_attack = 0
        if t == spike_t0:
            spikes.append([W + 10, center[1] - 6, -KM["ArcSpikeSpeed"], 0.0, False])
        if t == nuke_t0:
            nuke = {"age": 0}
        # ---- update
        if anim > 0:
            anim -= 1
        since_attack += 1
        if since_attack > 90 and steam < steam_max and (since_attack - 90) % 30 == 0:
            steam = min(steam_max, steam + 10)
        for s in sparks:
            s.tick(dust, rng)
            box = (target_x - 15, GROUND - 58, target_x + 15, GROUND - 12)
            if s.alive and s.pierce > 0 and t - s.hit_at >= K["LocalImmunityTicks"] and box[0] < s.x + 5 and s.x - 5 < box[2] \
                    and box[1] < s.y + 5 and s.y - 5 < box[3]:
                s.hit_at = t
                s.pierce -= 1
                dummy_flash = 4
                stack = sum(1 for q in pops.items if q[4] < 6)
                pops.add(target_x - 30 + 22 * (stack % 3), GROUND - 74 - 12 * (stack // 3), str(K["Damage"]), (255, 199, 90))
                if s.pierce <= 0:
                    s.alive = False
        sparks = [s for s in sparks if s.alive]
        for d in dust:
            d[0] += d[2]
            d[1] += d[3]
            d[2] *= 0.88
            d[3] *= 0.88
            d[4] += 1
        dust = [d for d in dust if d[4] < 9]
        for s in spikes:
            if not s[4]:
                s[0] += s[2]
                s[1] += s[3]
        if nuke is not None and not nuke.get("gone"):
            nuke["age"] += 1
            u = min(1.0, nuke["age"] / KM["FlightTicks"])
            nuke["pos"] = eval_arc(nuke_start, nuke_dest, u)
        # the slash: sweep, cut
        if slash is not None and not slash[2]:                  # GunbladeSlash.metExplosive stops the cutting
            elapsed = min(K["Ticks"], t - slash[0] + 1)
            for s in spikes:
                if not s[4] and blade_hits(center, elapsed, slash[1], (s[0] - 6, s[1] - 5, s[0] + 6, s[1] + 5)):
                    s[4] = True                                 # a plain projectile: it just goes
                    pops.add(s[0], s[1] - 18, "cut", (198, 189, 255))
            if nuke is not None and not nuke.get("gone") and "pos" in nuke:
                nx, ny = nuke["pos"]
                half = KM["CutHalf"]
                if blade_hits(center, elapsed, slash[1], (nx - half, ny - half, nx + half, ny + half)):
                    nuke["gone"] = True                         # DetonateWhenCut: the blast where it was, its spikes all round
                    slash[2] = True
                    radius = max(KM["BlastWidth"] * 0.5, math.hypot(nx - center[0], ny - center[1]) + KC["CutterMargin"])
                    blasts.append([nx, ny, 0, radius])
                    for i in range(int(KM["DomeSpikes"])):
                        a = i * 2 * math.pi / KM["DomeSpikes"]
                        spikes.append([nx, ny, math.cos(a) * KM["DomeSpikeSpeed"], math.sin(a) * KM["DomeSpikeSpeed"], False])
                    pops.add(nx, ny - 30, "cut: it blows up", (255, 199, 90))
        if slash is not None and t - slash[0] + 1 >= K["Ticks"] + K["PauseTicks"]:
            slash = None
        for b in blasts:
            b[2] += 1
            if b[2] <= KC["HurtTicks"] and player_hurt <= 0:   # BoombatBlast.CanHitPlayer / Colliding: a circle
                cx = min(max(b[0], center[0] - 10), center[0] + 10)
                cy = min(max(b[1], center[1] - 21), center[1] + 21)
                if (cx - b[0]) ** 2 + (cy - b[1]) ** 2 <= b[3] ** 2:
                    player_hurt = 40
                    pops.add(center[0], center[1] - 50, "-%d" % KM["MissileBlastDamage"], (236, 74, 56))
        blasts = [b for b in blasts if b[2] < KC["BlastFrames"] * KC["TicksPerFrame"]]
        spikes = [s for s in spikes if not s[4] and -30 < s[0] < W + 30 and -30 < s[1] < GROUND]
        if player_hurt > 0:
            player_hurt -= 1
        if dummy_flash > 0:
            dummy_flash -= 1
        pops.tick()
        # ---- captions
        if t < 210:
            caption = ("Left click: %d sparks of %d every %d ticks, %d steam" % (K["SparkCount"], K["Damage"], K["UseTime"], K["Cost"]),
                       "(the Sparkler: 3 sparks of 16 every 48 ticks, 2 steam)")
        elif t < 318:
            caption = ("Right click: the bayonet slash, %dx damage, %d steam" % (int(K["SlashMultiplier"]), K["SlashSteamCost"]),
                       "it cuts enemy projectiles (a Mechactus spike)")
        else:
            caption = ("A cut explosive still blows up where it was cut:",
                       "the nuke's %d blast reaches the cutter; its 6 spikes fly" % KM["MissileBlastDamage"])
        # ---- draw (every TPF ticks)
        if t % TPF:
            continue
        img = backdrop()
        dummy(img, target_x, dummy_flash > 0)
        if nuke is not None and not nuke.get("gone") and "pos" in nuke:
            nx, ny = nuke["pos"]
            dx, dy = (eval_arc(nuke_start, nuke_dest, min(1.0, (nuke["age"] + 1) / KM["FlightTicks"]))[0] - nx,
                      eval_arc(nuke_start, nuke_dest, min(1.0, (nuke["age"] + 1) / KM["FlightTicks"]))[1] - ny)
            rot = math.atan2(dy, dx) + math.pi / 2
            draw_turned(img, NUKE[(nuke["age"] // 4) % 2], (nx, ny), (21, 36), rot)
            dd = ImageDraw.Draw(img)                            # the landing zone's bar (MechactusMissile.PreDraw)
            dd.rectangle([nuke_dest[0] - 64, GROUND - 4, nuke_dest[0] + 64, GROUND - 1], fill=(255, 120, 60))
        if player_hurt <= 0 or (player_hurt // 3) % 2 == 0:    # the immune blink
            over(img, PLAYER, (center[0] - 20, GROUND - 56))
        if slash is not None:
            draw_slash(img, center, min(K["Ticks"], t - slash[0] + 1), slash[1])
        else:
            frame = beat(anim, anim_max) if anim > 0 else 3
            draw_held(img, center, current_aim, frame)
        for s in spikes:
            draw_turned(img, SPIKE, (s[0], s[1]), (SPIKE.width / 2, SPIKE.height / 2), math.atan2(s[3], s[2]))
        ip = img.load()
        for d in dust:
            col = EM[3] if d[4] < 3 else EM[2] if d[4] < 6 else EM[1]
            for ox in (0, 1):
                for oy in (0, 1):
                    x, y = int(d[0]) + ox, int(d[1]) + oy
                    if 0 <= x < W and 0 <= y < H:
                        ip[x, y] = col + (255,)
        for b in blasts:
            fr = min(KC["BlastFrames"] - 1, b[2] // KC["TicksPerFrame"])
            life = KC["BlastFrames"] * KC["TicksPerFrame"]
            fade = 1.0 if b[2] < life - 8 else max(0.0, (life - b[2]) / 8)
            sc = b[3] / KC["Radius"]
            big = BLAST[fr].resize((int(BLAST[fr].width * sc), int(BLAST[fr].height * sc)), Image.NEAREST)
            over(img, big, (b[0] - big.width / 2, b[1] - big.height / 2), fade)
        pops.draw(gif, img)
        d = ImageDraw.Draw(img)                                 # the steam gauge: a plain bar
        d.rectangle([8, 8, 8 + 90, 18], outline=(238, 241, 243))
        d.rectangle([10, 10, 10 + int(86 * steam / steam_max), 16], fill=(195, 200, 205))
        gif.text(img, (104, 5), "steam %d/%d" % (steam, steam_max))
        gif.text(img, (8, H - 38), caption[0])
        gif.text(img, (8, H - 20), caption[1])
        gif.push(img, 2.0)
    gif.save(path)


def sprites_png(path):
    """The icon, the four held beats with the glow added on the dark row, and the crescents, 4x over dark and light."""
    sc, gap = 4, 16
    trail = TRAIL[1::2]
    w = gap + (FW * sc + gap) * 5
    h = (FH * sc + gap) * 2 + gap + K["TrailH"] * 2 + gap
    out = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    for row, bg in enumerate(((30, 30, 36), (196, 214, 232))):
        band = Image.new("RGBA", (w, FH * sc + gap), bg + (255,))
        out.alpha_composite(band, (0, row * (FH * sc + gap)))
        for k, im in enumerate([ICON] + HELD):
            x, y = gap + k * (FW * sc + gap), row * (FH * sc + gap) + gap // 2
            out.alpha_composite(im.resize((FW * sc, FH * sc), Image.NEAREST), (x, y))
            if row == 0 and k > 0:
                out.alpha_composite(GLOW[k - 1].resize((FW * sc, FH * sc), Image.NEAREST), (x, y))
    y0 = (FH * sc + gap) * 2 + gap // 2
    band = Image.new("RGBA", (w, K["TrailH"] * 2 + gap), (24, 26, 32, 255))
    out.alpha_composite(band, (0, y0))
    for k, im in enumerate(trail):
        out.alpha_composite(im.resize((im.width * 2, im.height * 2), Image.NEAREST), (gap + k * (K["TrailW"] * 2 + gap), y0 + gap // 2))
    out.save(path)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=("gif", "png"))
    ap.add_argument("--out", default="docs/media")
    a = ap.parse_args()
    if a.only in (None, "gif"):
        run_gif(os.path.join(a.out, "2026-12-08_weapon-hellsparkler.gif"))
    if a.only in (None, "png"):
        sprites_png(os.path.join(a.out, "2026-12-08_weapon-hellsparkler-sprites.png"))


if __name__ == "__main__":
    main()
