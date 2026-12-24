"""D5 visual proofs for Cogpunk 0.64.2 (the Mechactus v3 & Saguaro Cactus Missile redesign, faster 9-frame Intro &
10-frame Death animations), re-rendered for 0.64.3 (his face and armour redrawn) and 0.65.1 (no cables; the reloading missile
rises out of its rack). The Mechactus Core's form has its own proofs since 0.65.0 (tools/sim/update_0_65_0_sim.py, which borrows
the boss of this file). Run from the repo root:

    python -P tools/sim/update_0_64_2_sim.py [--out docs/media] [--contact-dir DIR]

Every frame is composited from the real exported sheets in the game's exact draw order (far plane, upright Saguaro back
missile, far double-rail blaster + glow + heat, middle + glow, near plane, near 4-bore rotary Gatling + glow + heat,
flashes, smoke, shield, blast) using the generated rig data (`MechactusRigData.cs`) and C# constants (`Mechactus.cs`,
`Mechactus.Visuals.cs`, `MechactusProjectiles.cs`). Simulation omits world lighting, tile collision (flat desert floor),
netcode, and camera zoom.

Writes:
  docs/media/2026-12-22_boss-mechactus-v3-sweeps.gif    faster 9-frame intro, walk, Saguaro missile launch + reload, sweeps, vent
  docs/media/2026-12-22_boss-mechactus-v3-barrage.gif   spin-up, 140-deg barrage with safe corridors, vent, cactus leap
  docs/media/2026-12-22_boss-mechactus-v3-finale.gif    far-arm rail shot, steam ram, lime shield hover, stun, 10-frame death
  docs/media/2026-12-22_boss-mechactus-v3-frames.png    all 63 body frames with resting guns & Saguaro missile (dark & light)
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif as BaseGif, polished_player, TPF  # noqa: E402


class Gif(BaseGif):
    """Full 255-colour adaptive palette per frame (zero dither) so every Cogpunk sprite keeps its exact palette colours."""

    def save(self, path, contact_path=None):
        pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in self.frames]
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
        print("%s: %d frames, %.1f s, %.2f MB" % (path, len(self.frames), len(self.frames) * TPF / 60, os.path.getsize(path) / 1e6))
        if contact_path:
            cols = 4
            samples = 16
            idxs = [min(len(self.frames) - 1, round(k * (len(self.frames) - 1) / (samples - 1))) for k in range(samples)]
            fw, fh = self.frames[0].size
            tw, th = fw // 2, fh // 2
            rows = (samples + cols - 1) // cols
            sheet = Image.new("RGBA", (cols * tw, rows * th), (24, 26, 32, 255))
            for k, idx in enumerate(idxs):
                thumb = self.frames[idx].resize((tw, th), Image.NEAREST)
                d = ImageDraw.Draw(thumb)
                d.rectangle([2, 2, 44, 15], fill=(20, 22, 28, 220))
                d.text((5, 3), "f%d" % idx, fill=(226, 252, 150, 255))
                sheet.paste(thumb, ((k % cols) * tw, (k // cols) * th))
            os.makedirs(os.path.dirname(contact_path), exist_ok=True)
            sheet.save(contact_path)


FONT_PATH = "C:/Windows/Fonts/consolab.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "C:/Windows/Fonts/arial.ttf"

MB = "Content/Bosses/Mechactus/"
K = consts(MB + "MechactusRigData.cs", MB + "Mechactus.cs", MB + "Mechactus.Visuals.cs", MB + "Projectiles/MechactusProjectiles.cs")


def arrays(path):
    text = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"static readonly (?:short|sbyte|byte|float)\[\] (\w+) = \{([^}]*)\}", text):
        out[m.group(1)] = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", m.group(2))]
    return out


A = arrays(MB + "MechactusRigData.cs")
K["WalkCycleTicks"] = int(sum(A["WalkTicks"]))


def load(p):
    return Image.open(p).convert("RGBA")


S = {n: load(MB + "Mechactus%s.png" % n) for n in ("", "_Far", "_Near", "_Glow", "_GunFar", "_GunFar_Glow", "_GunFar_Heat",
                                                    "_GunNear", "_GunNear_Glow", "_GunNear_Heat", "_Nuke", "_Smoke",
                                                    "_Flash", "_Blast", "_Shield")}
P = {n: load(MB + "Projectiles/%s.png" % n) for n in ("MechactusMissile", "MechactusMissile_Warning",
                                                      "MechactusRollingCactus")}
NEEDLE = load("Content/Desert/Weapons/CaktiSpike.png")      # the Cak-ti's needle: 16 headings of 18 px, 2 px gaps
PL = polished_player(flip=False)
PL_L = polished_player(flip=True)

W, H, GROUND = 640, 360, 310
SAND, SAND_TOP = (196, 160, 104), (222, 190, 128)


def desert():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    bands = 8
    for k in range(bands):
        t = k / (bands - 1)
        c = tuple(int(a + (b - a) * t) for a, b in zip((112, 150, 196), (230, 196, 150)))
        d.rectangle([0, GROUND * k // bands, W, GROUND * (k + 1) // bands], fill=c + (255,))
    d.rectangle([0, GROUND, W, H], fill=SAND + (255,))
    d.rectangle([0, GROUND, W, GROUND + 3], fill=SAND_TOP + (255,))
    for x in range(0, W, 46):
        d.rectangle([x, GROUND + 10 + (x // 46 % 3) * 6, x + 10, GROUND + 12 + (x // 46 % 3) * 6], fill=(184, 146, 92, 255))
    return img


BG = desert()


def cell(sheet, frame, cols, cw, ch):
    c, r = frame % cols, frame // cols
    return sheet.crop((c * (cw + 2), r * (ch + 2), c * (cw + 2) + cw, r * (ch + 2) + ch))


def put_cell(img, sheet, frame, cols, cw, ch, ox, oy, ax, ay, flip, mode="alpha", amount=1.0, tint=None, rows=None):
    """One cell with its origin on (ax, ay); `rows`: only its first px rows (Mechactus.Visuals.cs, DrawGrid)."""
    c = cell(sheet, frame, cols, cw, ch)
    if rows is not None:
        if rows <= 0:
            return
        c = c.crop((0, 0, cw, min(ch, rows)))
    if flip:
        c = ImageOps.mirror(c)
    left = int(round(ax - (cw - ox) if flip else ax - ox))
    top = int(round(ay - oy))
    blit(img, c, left, top, mode, amount, tint=tint)


def blit(img, src, left, top, mode="alpha", amount=1.0, tint=None):
    if mode == "alpha":
        if tint is not None:
            r, g, b, a = src.split()
            src = Image.merge("RGBA", (r.point(lambda v: v * tint[0] // 255), g.point(lambda v: v * tint[1] // 255),
                                       b.point(lambda v: v * tint[2] // 255), a))
        if left >= 0 and top >= 0 and left + src.width <= img.width and top + src.height <= img.height:
            img.alpha_composite(src, (left, top))
        else:
            x0, y0 = max(0, left), max(0, top)
            x1, y1 = min(img.width, left + src.width), min(img.height, top + src.height)
            if x1 > x0 and y1 > y0:
                part = src.crop((x0 - left, y0 - top, x1 - left, y1 - top))
                img.alpha_composite(part, (x0, y0))
        return
    x0, y0 = max(0, left), max(0, top)
    x1, y1 = min(img.width, left + src.width), min(img.height, top + src.height)
    if x1 <= x0 or y1 <= y0:
        return
    region = img.crop((x0, y0, x1, y1))
    part = src.crop((x0 - left, y0 - top, x1 - left, y1 - top))
    r, g, b, a = part.split()
    k = amount
    if tint is not None:
        r, g, b = (ch.point(lambda v, t=t: int(v * t / 255)) for ch, t in zip((r, g, b), tint))
    rgb = Image.merge("RGB", (r, g, b))
    rgb = Image.composite(rgb, Image.new("RGB", rgb.size, (0, 0, 0)), a).point(lambda v: int(v * k))
    out = ImageChops.add(region.convert("RGB"), rgb)
    region = Image.merge("RGBA", (*out.split(), region.split()[3]))
    img.paste(region, (x0, y0))


def aim_index(near, aim):
    lo = K["NearMin"] if near else K["GunMin"]
    n = K["NearGunAngles"] if near else K["FarGunAngles"]
    return max(0, min(int(n) - 1, int(round((aim - lo) / K["GunStep"]))))


def muzzle(near, aim, frame, ox, oy, face):
    i = aim_index(near, aim)
    px = A["NearPivotX" if near else "FarPivotX"][frame]
    py = A["NearPivotY" if near else "FarPivotY"][frame]
    mx = A["NearMuzzleX" if near else "FarMuzzleX"][i]
    my = A["NearMuzzleY" if near else "FarMuzzleY"][i]
    sx = -face
    return ox + (px + mx) * sx, oy + py + my


def sweep_angle(t):
    s1 = K["ArcWindupTicks"]
    s1e = s1 + K["ArcSweepTicks"]
    s2 = s1e + K["ArcPauseTicks"]
    s2e = s2 + K["ArcSweepTicks"]
    h = K["ArcHalfAngleDeg"]
    if t < s1:
        return h
    if t <= s1e:
        return h + (-h - h) * (t - s1) / K["ArcSweepTicks"]
    if t < s2:
        return -h
    if t <= s2e:
        return -h + (h + h) * (t - s2) / K["ArcSweepTicks"]
    return h


def barrage_angle(seed, fire_t, gun):
    shot = fire_t // int(K["BarrageShotInterval"])
    m = 0xFFFFFFFF
    h = ((seed * 2654435761) & m) ^ (((shot * 2 + gun) * 2246822519) & m)
    h ^= h >> 15
    h = (h * 2654435761) & m
    h ^= h >> 13
    u = (h & 0xFFFF) / 65535.0
    half = K["BarrageHalfAngleDeg"]
    c = -half + 2 * half * u
    gap1 = math.sin(shot * K["BarrageShotInterval"] * 0.048) * 36.0
    gap2 = gap1 - 54.0 if gap1 >= 0 else gap1 + 54.0
    for g in (gap1, gap2):
        d = c - g
        if abs(d) < K["BarrageGapHalfDeg"]:
            c = g + (K["BarrageGapHalfDeg"] + 2.0 if d >= 0 else -(K["BarrageGapHalfDeg"] + 2.0))
    return max(-half, min(half, c))


def approach(a, b, step):
    d = b - a
    return b if abs(d) <= step else a + math.copysign(step, d)


def intro_frame(t):
    fall = int(K["IntroFallTicks"])
    crouch_end = int(K["IntroCrouchEnd"])
    eyes_on = int(K["IntroEyesOnTick"])
    base = int(K["Intro"])
    if t < fall:
        return base
    if t < crouch_end:
        ct = t - fall
        return base + 1 + max(0, min(1, ct * 2 // max(1, crouch_end - fall)))
    if t < eyes_on:
        rt = t - crouch_end
        return base + 3 + max(0, min(3, rt * 4 // max(1, eyes_on - crouch_end)))
    et = t - eyes_on
    if et < 16:
        return base + 7 + max(0, min(1, et // 8))
    return int(K["Idle"]) + (((et - 16) // 8) % int(K["IdleFrames"]))


def death_frame(t):
    blast = int(K["DeathBlastTick"])
    base = int(K["Death"])
    if t < blast:
        return base + max(0, min(5, t * 6 // max(1, blast)))
    bt = t - blast
    if bt < 24:
        return base + 6 + max(0, min(2, bt // 8))
    return int(K["Wreck"])


class Boss:
    def __init__(self, x, face=-1):
        self.x, self.y, self.face = x, GROUND, face
        self.far_aim = A["RestAimFar"][0]
        self.near_aim = A["RestAimNear"][0]
        self.spin, self.spin_acc, self.heat = 0, 0.0, 0.0
        self.flash_far = self.flash_near = 0
        self.missile_clock = int(K["MissileInterval"])
        self.puffs = []
        self.lights = True
        self.gun_lights = True
        self.nuke_visible = True
        self.shield = 0.0
        self.surge = False
        self.shake_x = 0.0
        self.halo = False
        self.blast_age = -1
        self.frame = int(K["Idle"])

    def origin(self):
        shift = (K["BodyLeft"] + K["BodyRight"]) * 0.5
        return self.x + shift * self.face, self.y

    def aim_to(self, far, near, snap=False, turn=None):
        near = max(K["NearMin"], min(K["NearMax"], near))
        far = max(K["GunMin"], min(K["GunMax"], far))
        if snap:
            self.far_aim, self.near_aim = far, near
            return
        t = turn or K["AimTurn"]
        self.far_aim = approach(self.far_aim, far, t)
        self.near_aim = approach(self.near_aim, near, t)

    def rest(self, turn=None):
        self.aim_to(A["RestAimFar"][self.frame], A["RestAimNear"][self.frame], turn=turn)

    def tick_fx(self, firing=False, spinup=None):
        if self.flash_far > 0:
            self.flash_far -= 1
        if self.flash_near > 0:
            self.flash_near -= 1
        if spinup is not None:
            rate = 0.08 + 0.42 * spinup
            self.heat = min(0.45, self.heat + 0.008)
        elif firing:
            rate = 0.5
            self.heat = min(1.0, self.heat + 0.025)
        else:
            self.heat = max(0.0, self.heat - 0.012)
            rate = 0.12 if self.heat > 0.3 else 0.0
        self.spin_acc += rate
        if self.spin_acc >= 1.0:
            self.spin_acc -= 1.0
            self.spin = (self.spin + 1) % int(K["Spins"])
        if self.missile_clock < K["NukeReloadTicks"]:
            self.missile_clock += 1
        for p in self.puffs:
            p[4] += 1
            p[0] += p[2]
            p[1] += p[3]
            p[2] *= 0.95
            p[3] = p[3] * 0.95 - 0.02
        self.puffs = [p for p in self.puffs if p[4] < p[5]]
        if self.blast_age >= 0:
            self.blast_age += 1
            if self.blast_age >= 6 * 5:
                self.blast_age = -1

    def puff(self, x, y, vx, vy):
        self.puffs.append([x, y, vx, vy, 0, 6 * 6])

    def vent(self):
        ox, oy = self.origin()
        return ox + A["VentX"][self.frame] * -self.face, oy + A["VentY"][self.frame]

    def nuke_slide(self):
        if self.missile_clock >= K["NukeReloadTicks"]:
            return 0.0
        u = self.missile_clock / K["NukeReloadTicks"]
        e = 1 - (1 - u) ** 3
        return round((48 + (0 - 48) * e) / 2) * 2

    def nuke_launch_point(self):
        f = self.frame
        lean = A["NukeLeanDeg"][int(A["NukeLean"][f])]
        rad = math.radians(K["RackAngle"] + lean)
        ax, ay = math.sin(rad), -math.cos(rad)
        ox, oy = self.origin()
        return ox + (A["NukeX"][f] + ax * 44) * -self.face, oy + A["NukeY"][f] + ay * 44

    def muzzle(self, near):
        ox, oy = self.origin()
        return muzzle(near, self.near_aim if near else self.far_aim, self.frame, ox, oy, self.face)

    def draw(self, img):
        ox, oy = self.origin()
        ox, oy = round(ox / 2) * 2 + self.shake_x, round(oy / 2) * 2
        f = self.frame
        flip = self.face == 1
        sx = -1 if flip else 1
        cw, ch, cx, cy, cols = int(K["CellWidth"]), int(K["CellHeight"]), int(K["OriginX"]), int(K["OriginY"]), int(K["Columns"])
        baked = A["GunsBaked"][f] != 0
        for p in self.puffs:
            if id(p) % 2:
                self.draw_puff(img, p)
        if self.halo:
            for k in (1, 2):
                put_cell(img, S[""], f, cols, cw, ch, cx, cy, ox, oy - k * 8, flip, "add", 0.6 * (1 - k * 0.35), tint=(255, 120, 40))
        put_cell(img, S["_Far"], f, cols, cw, ch, cx, cy, ox, oy, flip, tint=(224, 226, 232))
        if not baked and self.nuke_visible:
            lean = int(A["NukeLean"][f])
            rad = math.radians(K["RackAngle"] + A["NukeLeanDeg"][lean])
            ax, ay = math.sin(rad), -math.cos(rad)
            slide = self.nuke_slide()
            mx, my = ox + A["NukeX"][f] * sx, oy + A["NukeY"][f]
            nx, ny = round((mx - ax * sx * slide) / 2) * 2, round((my - ay * slide) / 2) * 2
            rows = int(K["NukeOriginY"] + K["RackFloor"]) - (ny - round(my / 2) * 2) if slide > 0 else None
            put_cell(img, S["_Nuke"], lean, 3, int(K["NukeCellW"]), int(K["NukeCellH"]), int(K["NukeOriginX"]), int(K["NukeOriginY"]),
                     nx, ny, flip, rows=rows)
        if not baked:
            self.draw_gun(img, False, ox + A["FarPivotX"][f] * sx, oy + A["FarPivotY"][f], flip, far_tint=(228, 232, 236))
        put_cell(img, S[""], f, cols, cw, ch, cx, cy, ox, oy, flip)
        if self.lights:
            put_cell(img, S["_Glow"], f, cols, cw, ch, cx, cy, ox, oy, flip)
        put_cell(img, S["_Near"], f, cols, cw, ch, cx, cy, ox, oy, flip)
        if not baked:
            self.draw_gun(img, True, ox + A["NearPivotX"][f] * sx, oy + A["NearPivotY"][f], flip)
        if self.surge:
            put_cell(img, S[""], f, cols, cw, ch, cx, cy, ox, oy, flip, "add", 0.75, tint=(140, 236, 72))
            put_cell(img, S["_Near"], f, cols, cw, ch, cx, cy, ox, oy, flip, "add", 0.75, tint=(140, 236, 72))
        for near, t in ((False, self.flash_far), (True, self.flash_near)):
            if t > 0:
                fl = S["_Flash"]
                fh = (fl.height - 4) // 3
                k = max(0, min(2, 2 - (t - 1) // 2))
                src = fl.crop((0, k * (fh + 2), fl.width, k * (fh + 2) + fh))
                mx, my = self.muzzle(near)
                blit(img, src, int(round(mx - src.width / 2)), int(round(my - fh / 2)), "add", 1.0)
        for p in self.puffs:
            if not id(p) % 2:
                self.draw_puff(img, p)
        if self.shield > 0:
            sh = S["_Shield"]
            blit(img, sh, int(self.x - sh.width / 2), int(self.y - K["BodyTop"] * -0.45 - sh.height / 2), "add", self.shield,
                 tint=(160, 246, 96))
        if self.blast_age >= 0:
            bt = S["_Blast"]
            fh = (bt.height - 10) // 6
            k = min(5, self.blast_age // 5)
            src = bt.crop((0, k * (fh + 2), bt.width, k * (fh + 2) + fh))
            blit(img, src, int(self.x - src.width / 2), int(self.y - 60 - fh / 2))

    def draw_gun(self, img, near, px, py, flip, far_tint=None):
        aim = self.near_aim if near else self.far_aim
        i = aim_index(near, aim)
        frame = i * int(K["Spins"]) + self.spin
        key = "_GunNear" if near else "_GunFar"
        pre = "Near" if near else "Far"
        cw, ch = int(K[pre + "GunCellW"]), int(K[pre + "GunCellH"])
        ox, oy, cols = int(K[pre + "GunOriginX"]), int(K[pre + "GunOriginY"]), int(K[pre + "GunColumns"])
        px, py = round(px / 2) * 2, round(py / 2) * 2
        put_cell(img, S[key], frame, cols, cw, ch, ox, oy, px, py, flip, tint=far_tint)
        if self.lights and self.gun_lights:
            put_cell(img, S[key + "_Glow"], frame, cols, cw, ch, ox, oy, px, py, flip)
        if self.heat > 0.02:
            put_cell(img, S[key + "_Heat"], frame, cols, cw, ch, ox, oy, px, py, flip, "add", self.heat)

    def draw_puff(self, img, p):
        sm = S["_Smoke"]
        fh = (sm.height - 10) // 6
        k = max(0, min(5, p[4] * 6 // p[5]))
        src = sm.crop((0, k * (fh + 2), sm.width, k * (fh + 2) + fh))
        blit(img, src, int(round(p[0] - src.width / 2)), int(round(p[1] - fh / 2)))


class Shots:
    def __init__(self):
        self.spikes = []
        self.nukes = []
        self.cacti = []
        self.booms = []

    def tick(self):
        for s in self.spikes:
            n = 3 if s[5] else 1
            s[0] += s[2] * n
            s[1] += s[3] * n
            s[4] += 1
        self.spikes = [s for s in self.spikes if s[4] < 180 and -80 < s[0] < W + 80 and -80 < s[1] < GROUND + 2]
        for nk in self.nukes:
            nk[4] += 1
            if nk[4] == K["FlightTicks"]:
                self.booms.append([nk[2], nk[3], 0])
                offs = max(-0.14, min(0.14, nk[5]))
                for deg in (-162, -131, -102, -78, -49, -18):
                    rad = math.radians(deg) + offs
                    self.spikes.append([nk[2], nk[3] - 14, math.cos(rad) * K["DomeSpikeSpeed"], math.sin(rad) * K["DomeSpikeSpeed"], 0, False])
        self.nukes = [nk for nk in self.nukes if nk[4] < K["FlightTicks"]]
        for c in self.cacti:
            c[3] = min(13.0, c[3] + K["Gravity"])
            c[0] += c[2]
            c[1] += c[3]
            if c[1] + 14 >= GROUND and c[3] > 0:
                c[1] = GROUND - 14
                c[5] += 1
                c[3] = -max(4.2, c[3] * 0.62)
            if abs(c[2]) > 0.01:
                c[4] = (c[4] + (1 if c[2] > 0 else -1)) % 4
        for c in [c for c in self.cacti if c[5] >= K["MaxBounces"]]:
            for k in range(int(K["BurstSpikes"])):
                a = c[6] + 2 * math.pi * k / K["BurstSpikes"]
                self.spikes.append([c[0], c[1], math.cos(a) * K["BurstSpikeSpeed"], math.sin(a) * K["BurstSpikeSpeed"], 0, False])
            self.booms.append([c[0], c[1] + 10, 0])
        self.cacti = [c for c in self.cacti if c[5] < K["MaxBounces"]]
        for b in self.booms:
            b[2] += 1
        self.booms = [b for b in self.booms if b[2] < 18]

    def draw(self, img):
        for s in self.spikes:
            ang = math.atan2(s[3], s[2])
            row = round(ang / (2 * math.pi) * 16) % 16
            src = NEEDLE.crop((0, row * 20, 18, row * 20 + 18))
            if s[5]:                        # MechactusPressurizedSpike: 6 additive ember copies, 12 px apart
                for k in range(6, 0, -1):
                    f = 0.9 - k * 0.12
                    x0, y0 = int(s[0] - math.cos(ang) * 12 * k - 9), int(s[1] - math.sin(ang) * 12 * k - 9)
                    for yy in range(18):
                        for xx in range(18):
                            c = src.getpixel((xx, yy))
                            if c[3] and 0 <= x0 + xx < img.width and 0 <= y0 + yy < img.height:
                                b = img.getpixel((x0 + xx, y0 + yy))
                                img.putpixel((x0 + xx, y0 + yy), tuple(min(255, int(b[i] + c[i] * t * f / 255))
                                                                      for i, t in enumerate((255, 90, 40))) + (255,))
            blit(img, src, int(s[0] - 9), int(s[1] - 9))
        for nk in self.nukes:
            u = nk[4] / K["FlightTicks"]
            u2 = min(1.0, (nk[4] + 1) / K["FlightTicks"])

            def arc(v):
                x = nk[0] + (nk[2] - nk[0]) * v
                by = nk[1] + (nk[3] - nk[1]) * v * v
                return x, by - math.sin(v * math.pi) * K["ArcPeakHeight"]
            x0, y0 = arc(u)
            x1, y1 = arc(u2)
            ms = P["MechactusMissile"]
            fh = ms.height // 2 - 2
            fr = (nk[4] // 4) % 2
            src = ms.crop((0, fr * (fh + 2), ms.width, fr * (fh + 2) + fh))
            rot = src.rotate(-(math.degrees(math.atan2(y1 - y0, x1 - x0)) + 90), expand=True, resample=Image.NEAREST)
            blit(img, rot, int(x0 - rot.width / 2), int(y0 - rot.height / 2))
            d = ImageDraw.Draw(img)
            half = K["BlastWidth"] / 2
            d.rectangle([nk[2] - half, nk[3] - 4, nk[2] + half, nk[3] - 1], fill=(255, 120, 60, 255))
            d.rectangle([nk[2] - half, nk[3] - 14, nk[2] - half + 3, nk[3] - 1], fill=(255, 214, 90, 255))
            d.rectangle([nk[2] + half - 4, nk[3] - 14, nk[2] + half - 1, nk[3] - 1], fill=(255, 214, 90, 255))
            wn = P["MechactusMissile_Warning"]
            wfh = (wn.height - 2) // 2
            k = (nk[4] // 6) % 2
            wsrc = wn.crop((0, k * (wfh + 2), wn.width, k * (wfh + 2) + wfh))
            bob = math.sin(nk[4] * 0.25) * 4
            blit(img, wsrc, int(nk[2] - wn.width / 2), int(nk[3] - K["SignHeight"] + bob - wfh / 2))
        rc = P["MechactusRollingCactus"]
        rfh = (rc.height - 6) // 4
        for c in self.cacti:
            src = rc.crop((0, c[4] * (rfh + 2), rc.width, c[4] * (rfh + 2) + rfh))
            blit(img, src, int(c[0] - src.width / 2), int(c[1] - rfh / 2))
        d = ImageDraw.Draw(img)
        for b in self.booms:
            r = 6 + b[2] * 3
            col = (255, 240, 220, 255) if b[2] < 6 else (164, 236, 96, 255)
            d.ellipse([b[0] - r, b[1] - r * 0.7, b[0] + r, b[1] + r * 0.7], outline=col, width=2 if b[2] < 10 else 1)


def scene(gif, boss, shots, players, caption, sub=None, scale=1.0, extra=None):
    img = BG.copy()
    for (px, face) in players:
        pl = PL if face > 0 else PL_L
        img.alpha_composite(pl, (int(px - pl.width / 2), GROUND - pl.height))
    boss.draw(img)
    shots.draw(img)
    if extra:
        extra(img)
    gif.text(img, (8, 6), caption, big=True)
    if sub:
        gif.text(img, (8, 28), sub)
    gif.push(img, scale)


def walk_frame_at(clock):
    t = 0
    for f, n in enumerate(A["WalkTicks"]):
        t += n
        if clock < t:
            return f
    return int(K["WalkFrames"]) - 1


def sim_sweeps(path, contact_path=None):
    gif = Gif(FONT_PATH)
    boss = Boss(470, face=-1)
    shots = Shots()
    player_x = 150
    start_y = GROUND - 260
    boss.lights = False
    for t in range(int(K["IntroTicks"])):
        boss.frame = intro_frame(t)
        if t < K["IntroFallTicks"]:
            u = t / K["IntroFallTicks"]
            boss.y = start_y + (GROUND - start_y) * u * u
            boss.halo = True
        else:
            boss.y = GROUND
            boss.halo = False
            if t == K["IntroCrouchEnd"]:
                boss.puff(*boss.vent(), 0.6, -0.8)
        boss.lights = t >= K["IntroEyesOnTick"]
        snap_intro = (t <= 1) or (t == int(K["IntroFallTicks"]))
        boss.aim_to(A["RestAimFar"][boss.frame], A["RestAimNear"][boss.frame], snap=snap_intro, turn=2.5)
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            cap = "Mechactus v3: fast 9-frame meteor intro" if t < K["IntroEyesOnTick"] else "...cactus visor & lime circuits ignite!"
            scene(gif, boss, shots, [(player_x, 1)], cap, "1.8 s hydraulic rise, cowboy hat, silver plates & Saguaro missile")

    clock = 0
    missile_due = 24
    for t in range(148):
        before = walk_frame_at(clock)
        clock = (clock + 1) % int(K["WalkCycleTicks"])
        after = walk_frame_at(clock)
        if after != before:
            boss.x -= A["WalkAdvance"][after]
        boss.frame = int(K["Walk"]) + after
        boss.rest()
        if t == missile_due:
            sx, sy = boss.nuke_launch_point()
            shots.nukes.append([sx, sy, player_x + 20, GROUND, 0, 0.05])
            boss.missile_clock = 0
            for k in range(3):
                boss.puff(*boss.vent(), (0.4 + k * 0.3), -0.4 - k * 0.2)
        if t % 48 == 0:
            boss.puff(*boss.vent(), 0.5, -0.7)
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            scene(gif, boss, shots, [(player_x, 1)], "Heavy shuffle walk + Saguaro Cactus Missile",
                  "launches from upright back rack & slides a fresh Saguaro up to reload")

    for t in range(int(K["ArcTotalTicks"])):
        a = sweep_angle(t)
        firing = K["ArcWindupTicks"] <= t < K["ArcFireEnd"]
        venting = t >= K["ArcFireEnd"]
        boss.frame = (int(K["Vent"]) + (t // 6) % int(K["VentFrames"])) if venting else (
            (int(K["Brace"]) + (t // 3) % 2) if firing else int(K["BraceIn"]))
        if venting:
            boss.rest()
        else:
            boss.aim_to(a, a)
        s1, s1e = K["ArcWindupTicks"], K["ArcWindupTicks"] + K["ArcSweepTicks"]
        s2 = s1e + K["ArcPauseTicks"]
        s2e = s2 + K["ArcSweepTicks"]
        in1, in2 = s1 <= t <= s1e, s2 <= t <= s2e
        if (in1 or in2) and (t - (s1 if in1 else s2)) % K["ArcShotInterval"] == 0:
            near = ((t // int(K["ArcShotInterval"])) & 1) == 0 and K["NearMin"] <= a <= K["NearMax"]
            mx, my = boss.muzzle(near)
            rad = math.radians(a)
            shots.spikes.append([mx, my, -math.cos(rad) * K["ArcSpikeSpeed"], math.sin(rad) * K["ArcSpikeSpeed"], 0, False])
            if near:
                boss.flash_near = 6
            else:
                boss.flash_far = 6
        if venting and t % 5 == 0:
            boss.puff(*boss.muzzle(False), 0, -0.6)
            if t % 10 == 0:
                boss.puff(*boss.muzzle(True), -0.2, -0.5)
        boss.tick_fx(firing=firing)
        shots.tick()
        if t % TPF == 0:
            cap = "Attack 2: rail-blaster & 4-bore Gatling sweeps" if not venting else "...overheat vent (0.5 s)"
            sub = "pre-rendered every 5 deg; 4-bore muzzle drum spins '+' to 'x'" if not venting else "guns droop and vent steam"
            scene(gif, boss, shots, [(player_x, 1)], cap, sub)
    gif.save(path, contact_path)


def sim_barrage(path, contact_path=None):
    gif = Gif(FONT_PATH)
    boss = Boss(470, face=-1)
    shots = Shots()
    player_x = 170
    seed = 40961
    for t in range(int(K["BarrageTotalTicks"])):
        charging = t < K["BarrageChargeTicks"]
        firing = K["BarrageChargeTicks"] <= t < K["BarrageFireEnd"]
        venting = t >= K["BarrageFireEnd"]
        if venting:
            boss.frame = int(K["Vent"]) + (t // 6) % int(K["VentFrames"])
            boss.rest()
        elif firing:
            boss.frame = int(K["Brace"]) + (t // 3) % 2
            ft = t - int(K["BarrageChargeTicks"])
            boss.aim_to(barrage_angle(seed, ft, 1), barrage_angle(seed, ft, 0), snap=True)
            if ft % K["BarrageShotInterval"] == 0:
                n = 2 if (ft // int(K["BarrageShotInterval"])) % 2 == 0 else 1
                for s in range(n):
                    a = barrage_angle(seed, ft, s)
                    near = s == 0 and K["NearMin"] <= a <= K["NearMax"]
                    mx, my = boss.muzzle(near)
                    rad = math.radians(a)
                    sp = K["BarrageSpikeSpeed"] + ((ft + s * 7) % 5 - 2) * 0.35
                    shots.spikes.append([mx, my, -math.cos(rad) * sp, math.sin(rad) * sp, 0, False])
                    if near:
                        boss.flash_near = 6
                    else:
                        boss.flash_far = 6
        else:
            boss.frame = int(K["Brace"])
            boss.aim_to(-4, 2)
            if t % 8 == 0:
                boss.puff(*boss.vent(), 0.5, -0.7)
        if venting and t % 5 == 0:
            boss.puff(*boss.muzzle(False), 0, -0.6)
        boss.tick_fx(firing=firing, spinup=(t / K["BarrageChargeTicks"]) if charging else None)
        shots.tick()
        if t % TPF == 0:
            cap = ("Attack 4: 1.0 s rotary spin-up" if charging else ("Attack 4: 3.5 s cactus barrage" if firing else "...overheat vent"))
            sub = ("4-bore drum spins faster and barrels glow ember-hot" if charging else
                   ("two drifting 25-deg corridors stay safe; guns snap to every shot" if firing else "smoke curls from both muzzles"))
            scene(gif, boss, shots, [(player_x, 1)], cap, sub)

    jx0, jx1 = boss.x, player_x - 110
    for t in range(int(K["JumpTotalTicks"])):
        if t < K["JumpCrouchTicks"]:
            boss.frame = int(K["Crouch"]) + 1 if t < K["JumpCrouchTicks"] // 2 else int(K["Crouch"])
            boss.y = GROUND
        elif t < K["JumpCrouchTicks"] + K["JumpAirTicks"]:
            at = t - int(K["JumpCrouchTicks"])
            u = at / K["JumpAirTicks"]
            boss.x = jx0 + (jx1 - jx0) * u
            boss.y = GROUND - math.sin(u * math.pi) * K["JumpApexHeight"]
            boss.frame = int(K["Air"]) if at < K["JumpAirTicks"] / 2 else int(K["Air"]) + 1
            if at in (14, 30, 46):
                idx = -1 if at == 14 else (0 if at == 30 else 1)
                boss.face = -1
                shots.cacti.append([boss.x, boss.y - 14, idx * 3.8 - 1.1, 2.5, 0, 0, idx * 0.26])
        else:
            boss.y = GROUND
            boss.frame = int(K["Crouch"]) if t < K["JumpCrouchTicks"] + K["JumpAirTicks"] + 8 else int(K["Crouch"]) + 1
        boss.rest()
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            scene(gif, boss, shots, [(player_x, 1)], "Attack 3: desert leap + 3 rolling cacti",
                  "crouches, vaults past the player, drops bouncing barrel-cactus bombs")
    gif.save(path, contact_path)


def sim_finale(path, contact_path=None):
    gif = Gif(FONT_PATH)
    boss = Boss(470, face=-1)
    shots = Shots()
    player = [180.0, -1.0]
    lock = 0.0
    for t in range(int(K["SniperTotalTicks"])):
        player[0] += player[1] * 1.6
        if player[0] < 120 or player[0] > 260:
            player[1] = -player[1]
        if t < K["SniperTrackTicks"]:
            boss.frame = int(K["Idle"]) + (t // 12) % int(K["IdleFrames"])
            ox, oy = boss.origin()
            pvx = ox + A["FarPivotX"][boss.frame]
            pvy = oy + A["FarPivotY"][boss.frame]
            dx, dy = player[0] - pvx, (GROUND - 21) - pvy
            lock = math.degrees(math.atan2(dy, max(0.05, -dx)))
        else:
            boss.frame = int(K["Brace"]) + (1 if K["SniperFireTick"] <= t < K["SniperFireTick"] + 6 else 0)
        boss.aim_to(lock, A["RestAimNear"][boss.frame], turn=K["AimTurn"] * 1.6)
        if t == K["SniperFireTick"]:
            mx, my = boss.muzzle(False)
            rad = math.radians(boss.far_aim)
            shots.spikes.append([mx, my, -math.cos(rad) * K["PressurizedSpikeSpeed"], math.sin(rad) * K["PressurizedSpikeSpeed"], 0, True])
            boss.flash_far = 6
        boss.tick_fx()
        shots.tick()

        def sight(img, t=t):
            if t >= K["SniperFireTick"]:
                return
            locked = t >= K["SniperTrackTicks"]
            if locked and (t // 2) % 2:
                return
            mx, my = boss.muzzle(False)
            rad = math.radians(boss.far_aim)
            d = ImageDraw.Draw(img)
            col = (255, 240, 140, 255) if locked else (255, 96, 48, 255)
            d.line([mx, my, mx - math.cos(rad) * 700, my + math.sin(rad) * 700], fill=col, width=3 if locked else 1)

        if t % TPF == 0:
            cap = "Attack 6: far double-rail blaster tracks..." if t < K["SniperTrackTicks"] else "...locks 0.3 s & fires pressurized spike"
            scene(gif, boss, shots, [(player[0], -1 if player[1] < 0 else 1)], cap, "lime tracking laser -> blinking gold lock", extra=sight)

    for t in range(int(K["DashChargeTicks"]) + 26):
        if t < K["DashChargeTicks"]:
            boss.frame = int(K["DashCharge"]) + (t // 3) % 2
            if t % 6 == 0:
                boss.puff(*boss.vent(), 1.2, -0.3)
        else:
            boss.frame = int(K["Ram"]) + (t // 3) % 2
            boss.x -= K["DashSpeed"] * 0.5
        boss.rest()
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            scene(gif, boss, shots, [(110, 1)], "Attack 5: steam charge -> one-screen ram",
                  "back thruster jets flare (shown at half speed)")

    boss.x = 460
    boss.missile_clock = int(K["NukeReloadTicks"])
    alt = K["HoverAltitude"]
    for t in range(132):
        boss.frame = int(K["Hover"]) + (t // 3) % 2
        if t < K["HoverRiseTicks"]:
            u = t / K["HoverRiseTicks"]
            boss.y = GROUND - alt * (u * u * (3 - 2 * u))
        else:
            boss.y = GROUND - alt + round(math.sin((t - K["HoverRiseTicks"]) * 0.1) * 2)
        boss.shield = 0.65 + 0.25 * math.sin(t * 0.2)
        ht = t - int(K["HoverRiseTicks"])
        boss.aim_to(10, 10)
        if ht >= 0 and ht % 26 == 0:
            shifted = (ht // 26) % 2 == 1
            count = 6 if shifted else 7
            span = 105.0 if shifted else 126.0
            for i in range(count):
                deg = -span / 2 + span * i / (count - 1) + 10
                near = (i % 2 == 0) and K["NearMin"] <= deg <= K["NearMax"]
                mx, my = boss.muzzle(near)
                rad = math.radians(deg)
                shots.spikes.append([mx, my, -math.cos(rad) * 9.8, math.sin(rad) * 9.8, 0, False])
            boss.flash_far = boss.flash_near = 6
        boss.tick_fx(firing=ht >= 0)
        shots.tick()
        if t % TPF == 0:
            scene(gif, boss, shots, [(150, 1)], "Attack 7: <=30% life overdrive shield hover",
                  "lime hex barrier, boot rockets, alternating 7/6-spike fans")

    boss.shield = 0
    vy = 2.0
    land = 0
    for t in range(60):
        if boss.y < GROUND:
            vy = min(18.0, vy + 0.7)
            boss.y = min(GROUND, boss.y + vy)
            boss.frame = int(K["Air"]) + 1
            land = t
        else:
            boss.frame = int(K["Crouch"]) if t - land < 8 else int(K["Stun"]) + ((t - land) // 14) % 2
        boss.rest()
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            scene(gif, boss, shots, [(150, 1)], "Shield shatters: 3 s stagger", "(shortened here)")

    for t in range(int(K["DeathTicks"])):
        boss.frame = death_frame(t)
        pre_blast = t < K["DeathBlastTick"]
        boss.lights = pre_blast
        boss.gun_lights = pre_blast and ((t // 5) % 3 != 1)
        boss.nuke_visible = pre_blast
        boss.shake_x = ((t // 2) & 1) * 2.0 if pre_blast else 0.0
        if pre_blast:
            boss.surge = (t % 14) < 2
            if t % 12 == 0:
                boss.puff(*boss.vent(), 0.5, -0.9)
        else:
            boss.surge = False
            if t == K["DeathBlastTick"]:
                boss.blast_age = 0
            if t % 6 == 0:
                ox, oy = boss.origin()
                boss.puff(ox + (t * 7 % 48) - 24, oy - 30 + (t * 5 % 20), 0, -0.9)
        boss.rest()
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            cap = "Fast 10-frame death: hydraulic buckling & circuit surges" if pre_blast else "...back Saguaro detonates -> desert collapse & wreck"
            scene(gif, boss, shots, [(150, 1)], cap)
    gif.save(path, contact_path)


def frames_png(path):
    """Every body frame with its guns & Saguaro missile at rest, 2x, over dark and light bands, numbered."""
    n = int(K["Frames"])
    tile_w, tile_h = 216, 196
    per_row = 8
    rows = (n + per_row - 1) // per_row
    out = Image.new("RGBA", (per_row * tile_w, rows * tile_h * 2), (0, 0, 0, 255))
    d = ImageDraw.Draw(out)
    for band, colour in enumerate(((34, 34, 42), (196, 214, 232))):
        d.rectangle([0, band * rows * tile_h, out.width, (band + 1) * rows * tile_h], fill=colour + (255,))
    intro_st, intro_cnt = int(K["Intro"]), int(K["IntroFrames"])
    death_st = int(K["Death"])
    for f in range(n):
        boss = Boss(0, face=-1)
        boss.frame = f
        boss.far_aim = A["RestAimFar"][f]
        boss.near_aim = max(K["NearMin"], min(K["NearMax"], A["RestAimNear"][f]))
        unlit_intro = intro_st <= f < intro_st + 7
        post_blast = f >= death_st + 6
        boss.lights = not (unlit_intro or post_blast)
        boss.nuke_visible = not post_blast
        for band in range(2):
            img = Image.new("RGBA", (tile_w, tile_h), (0, 0, 0, 0))
            boss.x = tile_w / 2 - (K["BodyLeft"] + K["BodyRight"]) * 0.5 * -1 + 10
            boss.y = tile_h - 12
            boss.draw(img)
            out.alpha_composite(img, ((f % per_row) * tile_w, band * rows * tile_h + (f // per_row) * tile_h))
            d.text(((f % per_row) * tile_w + 4, band * rows * tile_h + (f // per_row) * tile_h + 2), str(f),
                   fill=(255, 220, 80, 255) if band == 0 else (24, 28, 36, 255))
    out.save(path)
    print(path, out.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--contact-dir", default=None)
    ap.add_argument("--only", default=None)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    cd = args.contact_dir

    def cp(name):
        return os.path.join(cd, name) if cd else None

    jobs = {
        "sweeps": lambda: sim_sweeps(os.path.join(args.out, "2026-12-22_boss-mechactus-v3-sweeps.gif"), cp("contact_sweeps.png")),
        "barrage": lambda: sim_barrage(os.path.join(args.out, "2026-12-22_boss-mechactus-v3-barrage.gif"), cp("contact_barrage.png")),
        "finale": lambda: sim_finale(os.path.join(args.out, "2026-12-22_boss-mechactus-v3-finale.gif"), cp("contact_finale.png")),
        "frames": lambda: frames_png(os.path.join(args.out, "2026-12-22_boss-mechactus-v3-frames.png")),
    }
    for name, job in jobs.items():
        if args.only and name != args.only:
            continue
        job()


if __name__ == "__main__":
    main()
