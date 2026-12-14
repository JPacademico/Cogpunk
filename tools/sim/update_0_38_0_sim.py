"""D5 proofs for 0.38.0 (2026-12-14). Offline simulations with the real sheets and the C# constants (parsed from the sources).
Run from the repo root:

    python -P tools/sim/update_0_38_0_sim.py [--only feud,whips,spear,cape,png]

Writes to docs/media/:
    2026-12-14_npc-armored-beetle.gif   the Fundamental Ruins' hall (its own brick): 1. a player's bullets at an Armored Beetle,
        every other one glancing off its plates (half the damage taken, the shot flying back at its shooter at half its
        damage); 2. the feud: no player within 50 tiles, a Naga Raider and the beetle go for each other (the Raider runs in at
        2.9 px a tick, coils 24 ticks and leaps; the beetle braces 40 ticks and charges at 7.5), each touch striking the other
        (vanilla's NPC-on-NPC hit: a 30-tick cooldown); 3. a player walks in within 50 tiles and both turn on the player.
    2026-12-14_weapon-desert-whips.gif   the Stingwhip at three enemies (the farthest struck by the tip: x1.5 and a jade crack;
        all poisoned), then the Cacti Whip (the first three enemies of a lash each shed three spikes on through them, 30% of
        the lash's damage, falling after 10 ticks). Vanilla's whip points (tar_weapons_sim.whip_points, line for line).
    2026-12-14_weapon-stingspear.gif   the Tetanus's moveset with the Stingspear: quick thrusts out and back (a tip hit x1.5),
        a full right-click charge and the lunge; green numbers: poisoned.
    2026-12-14_armor-tyrant-cape-drips.gif   the Tyrant Cape on a stand-in body, standing then walking (vanilla's 3 ticks a walk
        frame), its drips swelling under the hem's three columns (TyrantCapeRigData) over 70-150 ticks, falling at 0.22 px a
        tick squared and splashing on the floor.
    2026-12-14_items-0-38-0.png   every new sprite at 2x over dark and light: the Deathsting, both whips (item, lash sheet,
        tag), the Stingspear (item, lance, glow), the Lethal Dose icon, the Armored Beetle's frames, the wanted posters (the
        new scorpion portrait) and the quest's icon, the cape's drip sheet.

A simulation: no lighting, no netcode, flat floors; damage numbers are the Expert values before defense (illustrative).
"""
import argparse
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_37_0_sim as n37  # noqa: E402  (the ruins' hall, the Nagas' sheets, the mannequin)
from tar_weapons_sim import whip_points  # noqa: E402
import armor_preview as ap  # noqa: E402

OUT = "docs/media/"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF = 3
D = "Content/Desert/"


def consts(*paths):
    out = {}
    for p in paths:
        out.update({k: v for k, v in n37.consts(p).items() if k not in out})
    return out


BEETLE = consts("Content/Jungle/NPCs/RhinoBeetle.cs", "Content/Jungle/NPCs/RhinoBeetleRigData.cs")
ARMOR = consts("Content/Secrets/Ruins/NPCs/ArmoredBeetle.cs")
FEUD = consts("Content/Secrets/Nagas/NagaFeud.cs")
RAIDER, RIG, BASE = n37.RAIDER, n37.RIG, n37.BASE
STING = consts(D + "Weapons/Stingwhip.cs", D + "Weapons/StingwhipProjectile.cs")
CACTI = consts(D + "Weapons/CactiWhip.cs", D + "Weapons/CactiWhipProjectile.cs")
SPEAR = consts(D + "Weapons/Stingspear.cs", "Core/Combat/ChargedLanceProjectile.cs")
TAR = consts("Content/Junkyard/Weapons/TarWhip.cs")
CAPE = consts("Content/Bosses/TarTyrant/Armor/TyrantCapeDrips.cs")


def load(p):
    return Image.open(p).convert("RGBA")


class Gif:
    def __init__(self, scale=1):
        self.font = ImageFont.truetype(FONT, 14)
        self.big = ImageFont.truetype(FONT, 18)
        self.frames, self.scale = [], scale

    def text(self, img, xy, s, fill=(238, 241, 243), big=False):
        d = ImageDraw.Draw(img)
        f = self.big if big else self.font
        for ox, oy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            d.text((xy[0] + ox, xy[1] + oy), s, fill=(21, 22, 28), font=f)
        d.text(xy, s, fill=fill, font=f)

    def push(self, img):
        if self.scale != 1:
            img = img.resize((img.width * self.scale, img.height * self.scale), Image.NEAREST)
        self.frames.append(img.convert("RGB"))

    def save(self, path):
        pal = [f.quantize(colors=160, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in self.frames]
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
        print("%s: %d frames, %.1f s, %.2f MB" % (path, len(self.frames), len(self.frames) * TPF / 60, os.path.getsize(path) / 1e6))


# ---------------------------------------------------------------------------------------------------------------------
# the beetle (its three planes, grid cells: RhinoBeetleRigData)
# ---------------------------------------------------------------------------------------------------------------------
class Beetle:
    def __init__(self, x, face=-1, stem="Content/Secrets/Ruins/NPCs/ArmoredBeetle"):
        self.sheets = [load(stem + s) for s in ("_Far.png", ".png", "_Near.png")]
        self.x, self.y, self.vx, self.vy, self.face = float(x), float(n37.GROUND), 0.0, 0.0, face
        self.state, self.timer, self.fc, self.cooldown = "crawl", 0, 0.0, 60
        self.charge_dir, self.target_x = -1, 0.0
        self.flash = 0

    def cell(self, layer, frame):
        cw, ch = int(BEETLE["CellWidth"]), int(BEETLE["CellHeight"])
        im = self.sheets[layer].crop((0, frame * (ch + 2), cw, frame * (ch + 2) + ch))
        if layer == 0:
            im = n37.scale_rgb(im, 0.88)
        return im.transpose(Image.FLIP_LEFT_RIGHT) if self.face > 0 else im

    def frame(self, tick):
        if self.state == "brace":
            return int(BEETLE["Brace"]) + (0 if self.timer < 8 else 1 + (self.timer // 8) % 2)
        if self.state == "charge":
            return int(BEETLE["Charge"]) + int(self.fc / BEETLE["ChargeStep"]) % int(BEETLE["ChargeFrames"])
        if self.state == "toss":
            return int(BEETLE["Toss"]) + min(2, self.timer // 8)
        if self.state == "skid":
            return int(BEETLE["Skid"])
        if abs(self.vx) > 0.15:
            return int(BEETLE["Walk"]) + int(self.fc / BEETLE["WalkStep"]) % int(BEETLE["WalkFrames"])
        return int(BEETLE["Walk"])

    def box(self):
        w, h = BEETLE["Width"], BEETLE["Height"]
        return (self.x - w / 2, self.y - h, self.x + w / 2, self.y)

    def damage(self):
        ram = self.state == "charge" or (self.state == "toss" and self.timer <= BEETLE["TossTicks"] / 2)
        return int(BEETLE["CrawlDamage"] * (BEETLE["ChargeDamageMultiplier"] if ram else 1))

    def draw(self, img, tick):
        f = self.frame(tick)
        cw, ox, oy = int(BEETLE["CellWidth"]), int(BEETLE["OriginX"]), int(BEETLE["OriginY"])
        left = int(self.x) - (cw - ox if self.face > 0 else ox)
        for layer in range(3):
            c = self.cell(layer, f)
            if self.flash > 0 and layer == 1:
                c = n37.tint_rgb(c, 1.25, 1.25, 1.25)
            n37.blit(img, c, left, int(self.y) - oy)

    def run(self, direction, speed, accel):
        want = direction * speed
        self.vx = min(want, self.vx + accel) if self.vx < want else max(want, self.vx - accel)

    def step(self, tx):
        """RhinoBeetle.UpdateState's ground states at a target x on the same floor (crawl, brace, charge, toss or skid)."""
        self.timer += 1
        self.cooldown = max(0, self.cooldown - 1)
        self.flash = max(0, self.flash - 1)
        d = 1 if tx >= self.x else -1
        if self.state == "brace":
            self.run(0, 0.0, BEETLE["CrawlAccel"] * 4)
            self.face = d
            if self.timer >= BEETLE["BraceTicks"]:
                self.charge_dir, self.target_x, self.state, self.timer = d, tx, "charge", 0
        elif self.state == "charge":
            self.run(self.charge_dir, BEETLE["ChargeSpeed"], BEETLE["ChargeAccel"])
            past = self.x > self.target_x + BEETLE["Overshoot"] if self.charge_dir > 0 else self.x < self.target_x - BEETLE["Overshoot"]
            if past or self.timer >= BEETLE["ChargeMaxTicks"]:
                self.state, self.timer = "skid", 0
        elif self.state in ("toss", "skid"):
            self.vx *= 0.85 if self.state == "toss" else 0.9
            if self.timer >= (BEETLE["TossTicks"] if self.state == "toss" else BEETLE["SkidTicks"]):
                self.state, self.timer, self.cooldown = "crawl", 0, int(BEETLE["ChargeCooldown"])
        else:
            self.run(d, BEETLE["CrawlSpeed"], BEETLE["CrawlAccel"])
            if abs(self.vx) > 0.15:
                self.face = 1 if self.vx > 0 else -1
            if self.cooldown <= 0 and abs(tx - self.x) < BEETLE["ChargeRange"]:
                self.face, self.state, self.timer = d, "brace", 0
        self.x += self.vx
        if abs(self.vx) > 0.15:
            self.fc += abs(self.vx)


class Target:
    """What Raider.step aims at (n37.Raider reads x, y and H)."""
    def __init__(self, x, y, h):
        self.x, self.y, self.H = x, y, h


def floating(gif, img, numbers, tick):
    for (x, y, s, col, born) in numbers:
        if 0 <= tick - born < 40:
            gif.text(img, (int(x) - 10, int(y) - (tick - born) // 2), s, fill=col, big=True)


def strike(damage, defense):
    """Vanilla's NPC hit: half the defense off in Expert (decompiled NPC.HitModifiers.GetDamage), at least 1."""
    return max(1, int(damage - defense * 0.5))


def scene_feud():
    gif = Gif()
    hall = n37.backdrop(None)
    W = hall.width
    numbers = []
    tick = 0
    # 1. bullets at the beetle: every other one glances off
    beetle = Beetle(W - 170, face=-1)
    shooter_x = 90
    man = n37.mannequin()
    shots = []
    for t in range(150):
        if t in (10, 50, 90, 130):
            shots.append({"x": shooter_x + 24.0, "y": n37.GROUND - 28.0, "vx": 11.0, "reflect": (t // 40) % 2 == 0, "back": False})
        for s in shots:
            s["x"] += s["vx"]
            bx = beetle.box()
            if not s["back"] and s["vx"] > 0 and s["x"] >= bx[0]:
                base = 70                                           # a Hardmode bullet (illustrative)
                if s["reflect"]:                                    # FinalDamage x0.5: after the defense
                    taken = max(1, int((base - ARMOR["ArmoredDefense"] * 0.5) * ARMOR["ReflectedDamageTaken"]))
                    numbers.append((beetle.x, beetle.y - 64, "%d (50%%)" % taken, (198, 189, 255), tick))
                    s["vx"], s["back"] = -11.0, True
                    beetle.flash = 6
                else:
                    numbers.append((beetle.x, beetle.y - 64, str(strike(base, ARMOR["ArmoredDefense"])), (255, 199, 90), tick))
                    s["x"] = 99999.0
            if s["back"] and s["x"] <= shooter_x + 20:
                numbers.append((shooter_x + 10, n37.GROUND - 60, "%d" % (base // 2), (236, 122, 88), tick))
                s["x"] = -99999.0
        if tick % TPF == 0:
            img = hall.copy()
            n37.blit(img, man, shooter_x - 20, n37.GROUND - man.height + 2)
            beetle.draw(img, tick)
            d = ImageDraw.Draw(img)
            for s in shots:
                if -50 < s["x"] < W + 50:
                    col = (236, 122, 88) if s["back"] else (223, 185, 78)
                    d.rectangle([s["x"] - 3, s["y"] - 1, s["x"] + 3, s["y"] + 1], fill=col)
            floating(gif, img, numbers, tick)
            gif.text(img, (12, 8), "Armored Beetle: 55 defense; half the bullets glance off its plates", big=True)
            gif.text(img, (12, 32), "a glancing shot: 50% damage taken, and it flies back at its shooter at half damage (red)")
            gif.push(img)
        tick += 1
    # 2. the feud: no player within 50 tiles; a Naga Raider and the beetle go for each other
    raider = n37.Raider(150, face=1)
    raider.chase = True
    naga = n37.Naga("NagaRaider")
    beetle = Beetle(W - 140, face=-1)
    beetle.cooldown = 30
    immune_r = immune_b = 0
    r_life, b_life = int(RAIDER["Life"]), int(BEETLE["Life"])
    for t in range(300):
        raider.step(Target(beetle.x, beetle.y, BEETLE["Height"]))
        if raider.state == "walk" and not raider.chase:
            raider.chase = True
        beetle.step(raider.x)
        immune_r, immune_b = max(0, immune_r - 1), max(0, immune_b - 1)
        rb, bb = raider.box(), beetle.box()
        if n37.boxes_touch(rb, bb):
            if immune_r == 0:
                dmg = strike(beetle.damage(), RAIDER["Defense"])
                r_life -= dmg
                numbers.append((raider.x, raider.y - 100, str(dmg), (255, 199, 90), tick))
                immune_r = int(FEUD["ContactCooldown"])
                raider.vx += 6.0 * (1 if raider.x > beetle.x else -1) * (1 - RAIDER["KnockbackResist"])
            if immune_b == 0:
                dmg = strike(int(RAIDER["ContactDamage"]), ARMOR["ArmoredDefense"])
                b_life -= dmg
                numbers.append((beetle.x, beetle.y - 64, str(dmg), (255, 199, 90), tick))
                immune_b = int(FEUD["ContactCooldown"])
                beetle.flash = 6
            if beetle.state == "charge":
                beetle.state, beetle.timer = "toss", 0
        if tick % TPF == 0:
            img = hall.copy()
            beetle.draw(img, tick)
            naga.draw(img, raider.frame(tick), int(raider.x), int(raider.y), raider.face > 0)
            n37.health_bar(img, int(raider.x), int(raider.y) - 132, max(0.0, r_life / RAIDER["Life"]))
            n37.health_bar(img, int(beetle.x), int(beetle.y) - 52, max(0.0, b_life / BEETLE["Life"]))
            floating(gif, img, numbers, tick)
            gif.text(img, (12, 8), "The feud: no player within 50 tiles, the Naga and the beetle fight", big=True)
            gif.text(img, (12, 32), "each touch strikes the other (vanilla's NPC-on-NPC hit, 30-tick cooldown); players come first")
            gif.push(img)
        tick += 1
    # 3. a player walks in within 50 tiles: both turn on the player
    px = -40.0
    for t in range(150):
        px = min(px + 2.2, 70.0)
        player = Target(px, n37.GROUND, 42)
        raider.step(player)
        if raider.state == "walk" and not raider.chase:
            raider.chase = True
        beetle.step(px)
        if tick % TPF == 0:
            img = hall.copy()
            n37.blit(img, man, int(px) - 20, n37.GROUND - man.height + 2)
            beetle.draw(img, tick)
            naga.draw(img, raider.frame(tick), int(raider.x), int(raider.y), raider.face > 0)
            gif.text(img, (12, 8), "A player within 50 tiles: both turn on the player", big=True)
            gif.text(img, (12, 32), "prioritize the players: the rival is dropped at the next retarget (every 20 ticks)")
            gif.push(img)
        tick += 1
    gif.save(OUT + "2026-12-14_npc-armored-beetle.gif")


# ---------------------------------------------------------------------------------------------------------------------
# the whips
# ---------------------------------------------------------------------------------------------------------------------
JOINT = (7, 8)
FRAMES = {"handle": (0, 24), "tip": (72, 22)}


def draw_lash(img, sheet, pts, cord):
    d = ImageDraw.Draw(img)
    for a, b in zip(pts, pts[1:]):
        d.line([a, b], fill=cord + (255,), width=2)
    for i in range(len(pts) - 1):
        if i == 0:
            y0, h = FRAMES["handle"]
        elif i == len(pts) - 2:
            y0, h = FRAMES["tip"]
        elif i % 2 == 1:
            continue
        else:
            y0, h = 24 + (i // 2 % 3) * 16, 16
        seg = sheet.crop((0, y0, 14, y0 + h)).transpose(Image.FLIP_LEFT_RIGHT)
        a, b = pts[i], pts[i + 1]
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) - math.pi / 2
        pad = Image.new("RGBA", (64, 64))
        pad.alpha_composite(seg, (32 - JOINT[0], 32 - JOINT[1]))
        r = pad.rotate(-math.degrees(ang), resample=Image.NEAREST)
        img.alpha_composite(r, (int(a[0] - 32), int(a[1] - 32)))


def touches(pt, box, half=9):
    return box[0] - half < pt[0] < box[2] + half and box[1] - half < pt[1] < box[3] + half


def scene_whips():
    gif = Gif(scale=2)
    W, H, G = 420, 220, 190
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(214 - 60 * t), int(180 - 60 * t), int(130 - 50 * t), 255))     # a desert dusk
    d.rectangle([0, G, W, H], fill=(196, 164, 104, 255))
    d.rectangle([0, G, W, G + 2], fill=(222, 196, 132, 255))
    man = n37.mannequin()
    arm = (52, G - 28)
    foe = load("Content/Junkyard/NPCs/RustCollector.png").crop((0, 0, 40, 40)).transpose(Image.FLIP_LEFT_RIGHT)
    spike_sheet = load(D + "Weapons/CaktiSpike.png")
    spikes_img = [spike_sheet.crop((0, k * 20, 18, k * 20 + 18)) for k in range(16)]
    tick = 0
    for name, sheet_path, cord, kind in (("Stingwhip", D + "Weapons/StingwhipProjectile.png", (90, 58, 23), "sting"),
                                         ("Cacti Whip", D + "Weapons/CactiWhipProjectile.png", (46, 84, 30), "cacti")):
        sheet = load(sheet_path)
        targets = [(x - 18, G - 40, x + 18, G) for x in ((140, 230, 338) if kind == "sting" else (125, 165, 205))]
        poisoned = {}
        numbers, spikes = [], []
        for lash in range(3):
            hit = set()
            lash_damage = float(TAR["Damage"])
            spiked = 0
            for t in range(36):
                pts = None
                if t < 30:
                    for sub in range(2):
                        pts = whip_points(t * 2 + sub + 1, 60, (TAR["ShootSpeed"], 0), arm, 1, int(STING["Segments"]), STING["RangeMultiplier"], 30)
                        for i, box in enumerate(targets):
                            if i in hit or not any(touches(p, box) for p in pts):
                                continue
                            hit.add(i)
                            cx = (box[0] + box[2]) / 2
                            if kind == "sting":
                                tip = any(touches(p, box) for p in pts[-int(STING["TipPoints"]):])
                                dmg = int(lash_damage * (1 + STING["TipBonusPercent"] / 100 if tip else 1))
                                numbers.append((cx, box[1] - 20, ("%d TIP" % dmg) if tip else str(dmg), (140, 238, 128) if tip else (223, 185, 78), tick))
                                poisoned[i] = tick + int(STING["PoisonTicks"])
                            else:
                                numbers.append((cx, box[1] - 20, str(int(lash_damage)), (223, 185, 78), tick))
                                if spiked < CACTI["SpikeHits"]:
                                    spiked += 1
                                    sd = max(1, round(lash_damage * CACTI["SpikeDamagePercent"] / 100))
                                    away = math.atan2((box[1] + box[3]) / 2 - arm[1], cx - arm[0])
                                    for k in range(int(CACTI["SpikeCount"])):
                                        a = away + (-CACTI["SpikeSpread"] + 2 * CACTI["SpikeSpread"] * k / (CACTI["SpikeCount"] - 1))
                                        spikes.append({"x": cx, "y": (box[1] + box[3]) / 2, "vx": math.cos(a) * CACTI["SpikeSpeed"],
                                                       "vy": math.sin(a) * CACTI["SpikeSpeed"], "age": 0, "from": i, "dmg": sd, "hit": False})
                            lash_damage *= STING["MultihitFactor"]
                for s in spikes:
                    s["age"] += 1
                    if s["age"] > 10:
                        s["vy"] = min(s["vy"] + 0.2, 12.0)
                    s["x"] += s["vx"]
                    s["y"] += s["vy"]
                    for i, box in enumerate(targets):
                        if not s["hit"] and i != s["from"] and box[0] < s["x"] < box[2] and box[1] < s["y"] < box[3]:
                            s["hit"] = True
                            numbers.append(((box[0] + box[2]) / 2 + 8, box[1] - 34, str(s["dmg"]), (164, 206, 96), tick))
                spikes = [s for s in spikes if not s["hit"] and s["y"] < G and s["age"] < 50]
                if tick % TPF == 0:
                    img = bg.copy()
                    n37.blit(img, man, arm[0] - 24, G - man.height + 2)
                    for i, box in enumerate(targets):
                        f = foe if poisoned.get(i, -1) < tick else n37.tint_rgb(foe, 0.7, 1.15, 0.7)   # poisoned: tinted green
                        img.alpha_composite(f, (int((box[0] + box[2]) / 2) - 20, G - 40))
                    if pts:
                        draw_lash(img, sheet, pts, cord)
                    for s in spikes:
                        k = int(round(math.atan2(s["vy"], s["vx"]) / (2 * math.pi) * 16)) % 16
                        img.alpha_composite(spikes_img[k], (int(s["x"]) - 9, int(s["y"]) - 9))
                    floating(gif, img, numbers, tick)
                    if kind == "sting":
                        gif.text(img, (8, 6), "Stingwhip: 35 damage, +7 tag, poison", big=True)
                        gif.text(img, (8, 28), "the farthest enemy, struck by the tip: x1.5 (green); poisoned: tinted")
                    else:
                        gif.text(img, (8, 6), "Cacti Whip: 35 damage, +7 tag", big=True)
                        gif.text(img, (8, 28), "the first 3 enemies a lash strikes each shed 3 spikes (30%)")
                    gif.push(img)
                tick += 1
    gif.save(OUT + "2026-12-14_weapon-desert-whips.gif")


# ---------------------------------------------------------------------------------------------------------------------
# the Stingspear (the Tetanus's moveset, trashtr0m_loot_sim.scene_tetanus's timeline)
# ---------------------------------------------------------------------------------------------------------------------
def scene_spear():
    import trashtr0m_loot_sim as tl
    K = dict(SPEAR)
    K["ReachMax"] = K["ReachTiles"] * 16
    L = 112.0
    lance = load(D + "Weapons/StingspearProjectile.png")
    glow = [load(D + "Weapons/StingspearProjectile_Glow.png").crop((0, k * 20, 112, k * 20 + 18)) for k in range(6)]
    flash = tl.frames("Content/Bosses/TrashTr0m/Weapons/TetanusFlash.png", 48, 48, 50, 5)
    W, H, ground = 760, 380, 330
    bg = tl.backdrop(W, H, ground, sky=((214, 180, 130), (150, 120, 84)), dirt=(196, 164, 104))
    gif = tl.Gif(FONT, (W, H))
    pc = (380.0, ground - 21.0)
    reach = K["ReachMax"]
    near = tl.Enemy(tl.collector_sprite(), pc[0] + reach - 50, ground, name="tip")
    close = tl.Enemy(tl.collector_sprite(), pc[0] - 92, ground, name="body")
    fly = tl.frames("Content/Junkyard/NPCs/RustCollector.png", 40, 40, 40, 11)[9]
    high = tl.Enemy(fly, pc[0] + reach * 0.68 - 20, 0, name="high")
    high.y = pc[1] - reach * 0.70 - 20
    high.ground = high.y + 40
    foes = [near, close, high]
    use = K["UseTime"]
    step_ticks, step_pct, max_steps = K["ChargeStepTicks"], K["ChargeStepPercent"], K["MaxChargeSteps"]
    up = math.atan2(high.y + 20 - pc[1], high.x + 20 - pc[0])
    timeline = [("quick", use, 0.0), ("pause", 12, 0.0), ("quick", use, math.radians(180)), ("pause", 16, math.radians(180)),
                ("charge", max_steps * step_ticks + 16, up), ("thrust", K["ThrustTicks"], up), ("pause", 45, up)]
    tick, charge_ticks = 0, 0
    rng = random.Random(5)
    for mode, length, aim in timeline:
        length = int(length)
        hit_set, returning = set(), False
        d = (math.cos(aim), math.sin(aim))
        for t in range(length):
            tip = K["ReachMin"]
            mult = 1.0
            if mode == "charge":
                charge_ticks = min(t + 1, max_steps * step_ticks)
                tip = K["ReachMin"] - K["DrawBack"] * min(1.0, (t + 1) / 12.0)
            elif mode == "quick":
                charge_ticks = 0
                p = (t + 1) / use
                if p >= K["QuickOut"] + K["QuickHold"] and not returning:
                    returning, hit_set = True, set()
                tip = K["ReachMin"] + (K["ReachMax"] - K["ReachMin"]) * tl.extension(p, K["QuickOut"], K["QuickHold"])
            elif mode == "thrust":
                p = (t + 1) / K["ThrustTicks"]
                if p >= K["ThrustOut"] + K["ThrustHold"] and not returning:
                    returning, hit_set = True, set()
                tip = K["ReachMin"] - K["DrawBack"] + (K["ReachMax"] - K["ReachMin"] + K["DrawBack"]) * tl.extension(p, K["ThrustOut"], K["ThrustHold"])
                mult = 1 + min(max_steps, charge_ticks // step_ticks) * step_pct / 100
            if mode in ("quick", "thrust"):
                a = (pc[0] + d[0] * (tip - L + 14), pc[1] + d[1] * (tip - L + 14))
                b = (pc[0] + d[0] * tip, pc[1] + d[1] * tip)
                t0 = (pc[0] + d[0] * (tip - 24), pc[1] + d[1] * (tip - 24))
                for f in foes:
                    if f.name not in hit_set and tl.seg_hits(f.box, a, b, 10):
                        hit_set.add(f.name)
                        at_tip = tl.seg_hits(f.box, t0, b, 10)
                        dmg = int(K["Damage"] * mult * (1 + K["TipBonusPercent"] / 100 if at_tip else 1))
                        f.hit(tick, ("%d TIP" % dmg) if at_tip else str(dmg), (140, 238, 128) if at_tip else (223, 185, 78))
                        f.tetanus = tick + 40
            if tick % TPF == 0:
                img = bg.copy()
                dr = ImageDraw.Draw(img)
                dr.ellipse([pc[0] - reach, pc[1] - reach, pc[0] + reach, pc[1] + reach], outline=(140, 238, 128))
                title = {"quick": "Thrusts out and back; the point (its last 24 px) deals x1.5", "pause": "",
                         "charge": "Hold right click: charging +%d%%" % (step_pct * min(max_steps, charge_ticks // step_ticks)),
                         "thrust": "Release: the lunge x%.1f (x1.5 more at the point)" % mult}[mode]
                gif.text(img, (14, 10), title, font=gif.big)
                gif.text(img, (14, 38), "Stingspear: 27 damage, the Tetanus's moveset; every hit poisons 4 s")
                for f in foes:
                    f.draw(img, gif, tick)
                left = d[0] < 0
                pl = tl.player_sprite(flip=left)
                img.alpha_composite(pl, (int(pc[0] - 20), int(pc[1] - 35)))
                centre = (pc[0] + d[0] * (tip - L / 2), pc[1] + d[1] * (tip - L / 2))
                shake = rng.choice((-2, 0, 2)) if mode == "charge" and charge_ticks > max_steps * step_ticks / 2 else 0
                spr = tl.rotated(lance, aim, left)
                pos = (int(centre[0] - spr.width / 2), int(centre[1] - spr.height / 2 + shake))
                img.alpha_composite(spr, pos)
                g = min(1.0, charge_ticks / (max_steps * step_ticks)) if mode == "charge" else (0.4 + 0.6 * min(max_steps, charge_ticks // step_ticks) / max_steps if mode == "thrust" else 0)
                if g > 0:
                    tl.glow_over(img, tl.rotated(glow[(tick // 4) % 6], aim, left), g, pos)
                if mode == "thrust":
                    fi = (t - (int(K["ThrustTicks"] * K["ThrustOut"]) - 2)) // 2
                    if 0 <= fi < 5:
                        tl.glow_over(img, flash[fi], 1.0, (pc[0] + d[0] * tip - 24, pc[1] + d[1] * tip - 24))
                gif.push(img)
            tick += 1
    gif.save(OUT + "2026-12-14_weapon-stingspear.gif")


# ---------------------------------------------------------------------------------------------------------------------
# the Tyrant Cape's drips
# ---------------------------------------------------------------------------------------------------------------------
def cape_rig():
    src = open("Content/Bosses/TarTyrant/Armor/TyrantCapeRigData.cs", encoding="utf-8").read()
    cols = [int(v) for v in re.search(r"ColumnX = \{([^}]*)\}", src).group(1).split(",")]
    tops = [int(v) for v in re.search(r"DripTop = \{([^}]*)\}", src).group(1).split(",")]
    runs = [int(v) for v in re.search(r"RunTop = \{([^}]*)\}", src).group(1).split(",")]
    return cols, tops, runs


def scene_cape():
    gif = Gif(scale=3)
    W, H, G = 150, 100, 82
    bg = Image.new("RGBA", (W, H), (46, 50, 59, 255))
    d = ImageDraw.Draw(bg)
    d.rectangle([0, G, W, H], fill=(91, 54, 38, 255))
    d.rectangle([0, G, W, G + 1], fill=(138, 90, 60, 255))
    A = "Content/Bosses/TarTyrant/Armor/"
    head = load(A + "TyrantSkull_Head.png")
    body, legs, back = load(A + "TyrantCape_Body.png"), load(A + "TyrantSandals_Legs.png"), load(A + "TyrantCape_Back.png")
    bob = [0] * 20
    drip = load(A + "TyrantCapeDrip.png")
    cell = 10
    dcell = [drip.crop((0, k * (cell + 2), cell, k * (cell + 2) + cell)) for k in range(8)]
    cols, tops, runs = cape_rig()
    share = CAPE["RunShare"]
    rng = random.Random(9)
    swell = [k / 3 for k in range(3)]
    rate = [1 / 110] * 3
    drops = []
    x = 40.0
    for t in range(300):
        walking = 110 <= t < 250
        frame = 6 + (t // 3) % 14 if walking else 0
        if walking:
            x += 0.5
        img = None
        top_left = (int(x) - 20, G - 58)                       # the 40 x 60 composite: the frame drawn 2 px down
        for k in range(3):
            swell[k] += rate[k]
            if swell[k] >= 1:
                swell[k], rate[k] = 0.0, 1 / rng.randint(int(CAPE["SwellMin"]), int(CAPE["SwellMax"]))
                top = tops[frame * 3 + k]
                drops.append({"x": top_left[0] + cols[k] + 1.0, "y": top_left[1] + 2 + top, "vy": 0.0, "age": 1})
        for dr in drops:
            if dr["age"] > 0:
                dr["vy"] = min(dr["vy"] + CAPE["Gravity"], CAPE["MaxFall"])
                dr["y"] += dr["vy"]
                dr["age"] += 1
                if dr["y"] >= G:
                    dr["y"], dr["age"] = G, -int(CAPE["SplashTicks"])
            else:
                dr["age"] += 1
        drops = [dr for dr in drops if dr["age"] != 0]
        if t % TPF == 0:
            img = bg.copy()
            comp = ap.compose(head, body, legs, frame, bob, back=back, skin=True)
            img.alpha_composite(comp, top_left)
            for k in range(3):
                top, run = tops[frame * 3 + k], runs[frame * 3 + k]
                if swell[k] < share and 0 <= run < top - 8:            # TyrantCapeDripLayer: the run, then the bead
                    y = round((run + (top - 8 - run) * swell[k] / share) / 2) * 2
                    f = 7
                else:
                    y = top
                    f = max(0, min(3, int((swell[k] - share) / (1 - share) * 4)))
                img.alpha_composite(dcell[f], (top_left[0] + cols[k] + 1 - cell // 2, top_left[1] + 2 + y))
            for dr in drops:
                if dr["age"] > 0:
                    img.alpha_composite(dcell[4], (int(dr["x"]) - cell // 2, int(dr["y"])))
                else:
                    f = 5 + min(1, (int(CAPE["SplashTicks"]) + dr["age"]) * 2 // int(CAPE["SplashTicks"]))
                    img.alpha_composite(dcell[f], (int(dr["x"]) - cell // 2, G - cell))
            gif.push(img)
    gif.save(OUT + "2026-12-14_armor-tyrant-cape-drips.gif")


# ---------------------------------------------------------------------------------------------------------------------
# the static sheet
# ---------------------------------------------------------------------------------------------------------------------
def items_png():
    paths = [D + "Items/Deathsting.png", D + "Weapons/Stingwhip.png", D + "Weapons/StingwhipDebuff.png", D + "Weapons/StingwhipProjectile.png",
             D + "Weapons/CactiWhip.png", D + "Weapons/CactiWhipDebuff.png", D + "Weapons/CactiWhipProjectile.png",
             D + "Weapons/Stingspear.png", "Content/Research/LethalDose.png",
             "Content/Secrets/Wanted/WantedPosterTile.png", "Content/Secrets/Wanted/WantedScorpionIcon.png",
             "Content/Bosses/TarTyrant/Armor/TyrantCapeDrip.png", "Content/Banners/Items/ArmoredBeetleBanner.png"]
    ims = [load(p) for p in paths]
    lance = load(D + "Weapons/StingspearProjectile.png")
    beetle = Beetle(0)
    frames_ = []
    for f in (0, 3, 9, 12, 15, 24):
        c = Image.new("RGBA", (int(BEETLE["CellWidth"]), int(BEETLE["CellHeight"])))
        for layer in range(3):
            c.alpha_composite(beetle.sheets[layer].crop((0, f * (int(BEETLE["CellHeight"]) + 2), int(BEETLE["CellWidth"]),
                                                          f * (int(BEETLE["CellHeight"]) + 2) + int(BEETLE["CellHeight"]))))
        frames_.append(c)
    pad = 8
    row1_w = sum(im.width for im in ims) + pad * (len(ims) + 1)
    row2_w = sum(im.width for im in frames_) + lance.width + pad * (len(frames_) + 2)
    w = max(row1_w, row2_w)
    h1 = max(im.height for im in ims)
    h2 = max(int(BEETLE["CellHeight"]), lance.height)
    font = ImageFont.truetype(FONT, 12)
    out = Image.new("RGBA", (w, (h1 + h2 + pad * 3 + 16) * 2), (0, 0, 0, 255))
    for half, bg in ((0, (34, 40, 46, 255)), (1, (170, 185, 200, 255))):
        y0 = half * (h1 + h2 + pad * 3 + 16)
        ImageDraw.Draw(out).rectangle([0, y0, w, y0 + h1 + h2 + pad * 3 + 16], fill=bg)
        x = pad
        for im in ims:
            out.alpha_composite(im, (x, y0 + pad))
            x += im.width + pad
        x = pad
        for im in frames_ + [lance]:
            out.alpha_composite(im, (x, y0 + h1 + pad * 2))
            x += im.width + pad
    ImageDraw.Draw(out).text((pad, out.height - 16), "0.38.0: Deathsting, Stingwhip, Cacti Whip, Stingspear, Lethal Dose, posters, cape drips, banner; Armored Beetle",
                             fill=(21, 22, 28), font=font)
    out = out.resize((out.width * 2, out.height * 2), Image.NEAREST)
    out.save(OUT + "2026-12-14_items-0-38-0.png")
    print("wrote", OUT + "2026-12-14_items-0-38-0.png", out.size)


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--only", default="feud,whips,spear,cape,png")
    a = ap_.parse_args()
    jobs = set(a.only.split(","))
    if "png" in jobs:
        items_png()
    if "cape" in jobs:
        scene_cape()
    if "whips" in jobs:
        scene_whips()
    if "spear" in jobs:
        scene_spear()
    if "feud" in jobs:
        scene_feud()


if __name__ == "__main__":
    main()
