"""D5 visual proofs for Cogpunk 0.24.0 (the Mechactus redesign and the Mechactus Core). Run from the repo root:

    python -P tools/sim/update_0_24_0_sim.py [--contact-dir DIR]

Every frame is composited from the real sheets in the game's draw order (far plane, back nuke, far Cak-ti gun + heat,
middle + glow, near plane, near Cak-ti gun + heat, flashes, smoke) with the rig data the generator wrote and the
constants of the C# code; the frame choice, the guns' eased aims, the spin and heat, the nuke's reload slide, the walk's
root motion and the projectiles' paths are ports of Mechactus.cs / Mechactus.Visuals.cs / MechactusProjectiles.cs and
MechactusForm.cs. It leaves out lighting, tile collision (a flat floor), netcode and the camera.

Writes:
  docs/media/2026-12-07_boss-mechactus-v2-sweeps.gif    intro, walk, back nuke launch + reload, twin minigun sweeps, vent
  docs/media/2026-12-07_boss-mechactus-v2-barrage.gif   spin-up and barrage with the drifting corridors, vent, cactus leap
  docs/media/2026-12-07_boss-mechactus-v2-finale.gif    far-arm rail shot, steam ram, shield hover, stun, the death blast
  docs/media/2026-12-07_artifact-mechactus-core.gif     the Mechactus Core: transform, walk, Cak-ti fire, nuke, plating break
  docs/media/2026-12-07_boss-mechactus-v2-frames.png    every body frame with its guns at rest, over dark and light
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
    """The shared writer with a full adaptive palette per frame (255 colours, no dither): the sprites keep their own."""

    def save(self, path):
        pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in self.frames]
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
        print("%s: %d frames, %.1f s, %.2f MB" % (path, len(self.frames), len(self.frames) * TPF / 60, os.path.getsize(path) / 1e6))

FONT_PATH = "C:/Windows/Fonts/consolab.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "C:/Windows/Fonts/arial.ttf"

MB = "Content/Bosses/Mechactus/"
MF = MB + "Form/"
K = consts(MB + "MechactusRigData.cs", MB + "Mechactus.cs", MB + "Mechactus.Visuals.cs", MB + "Projectiles/MechactusProjectiles.cs")
KF = consts(MF + "MechactusFormRigData.cs", MB + "Items/MechactusCore.cs", MF + "MechactusFormProjectiles.cs")


def arrays(path):
    text = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"static readonly (?:short|sbyte|byte|float)\[\] (\w+) = \{([^}]*)\}", text):
        out[m.group(1)] = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", m.group(2))]
    return out


A = arrays(MB + "MechactusRigData.cs")
AF = arrays(MF + "MechactusFormRigData.cs")
K["WalkCycleTicks"] = int(sum(A["WalkTicks"]))     # Mechactus.cs re-declares it as R.WalkCycleTicks (a self-reference here)


def load(p):
    return Image.open(p).convert("RGBA")


S = {n: load(MB + "Mechactus%s.png" % n) for n in ("", "_Far", "_Near", "_Glow", "_GunFar", "_GunFar_Glow", "_GunFar_Heat",
                                                    "_GunNear", "_GunNear_Glow", "_GunNear_Heat", "_Nuke", "_Smoke",
                                                    "_Flash", "_Blast", "_Shield")}
P = {n: load(MB + "Projectiles/%s.png" % n) for n in ("MechactusSpike", "MechactusMissile", "MechactusMissile_Warning",
                                                      "MechactusRollingCactus", "MechactusPressurizedSpike")}
FS = {n: load(MF + "MechactusForm%s.png" % n) for n in ("", "_Glow", "_Guns", "_GunsGlow")}
CORE_NUKE = load(MF + "MechactusCoreNuke.png")
PL = polished_player(flip=False)
PL_L = polished_player(flip=True)

W, H, GROUND = 640, 360, 310
SAND, SAND_TOP = (196, 160, 104), (222, 190, 128)


def desert():
    """A banded pixel-art sky (8 flat bands: a gradient would eat the GIF's palette and smear the sprites' colours)."""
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


def put_cell(img, sheet, frame, cols, cw, ch, ox, oy, ax, ay, flip, mode="alpha", amount=1.0):
    c = cell(sheet, frame, cols, cw, ch)
    if flip:
        c = ImageOps.mirror(c)
    left = int(round(ax - (cw - ox) if flip else ax - ox))
    top = int(round(ay - oy))
    blit(img, c, left, top, mode, amount)


def blit(img, src, left, top, mode="alpha", amount=1.0, tint=None):
    if mode == "alpha":
        if tint is not None:
            r, g, b, a = src.split()
            src = Image.merge("RGBA", (r.point(lambda v: v * tint[0] // 255), g.point(lambda v: v * tint[1] // 255),
                                       b.point(lambda v: v * tint[2] // 255), a))
        img.alpha_composite(src, (left, top)) if left >= 0 and top >= 0 else img.paste(src, (left, top), src)
        return
    # additive (the game's alpha-0 colour in premultiplied blending): dst + src * amount where src is opaque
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


# ------------------------------------------------------------------------------------------------------------------
# Ports of the C# (Mechactus.Visuals.cs)
# ------------------------------------------------------------------------------------------------------------------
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
    """BarrageAngle: the same 32-bit hash as the C# (uint arithmetic)."""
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


class Boss:
    """The drawn state of Mechactus: position, facing, frame, aims, spin, heat, flashes, nuke reload, puffs."""

    def __init__(self, x, face=-1):
        self.x, self.y, self.face = x, GROUND, face
        self.far_aim = A["RestAimFar"][0]
        self.near_aim = A["RestAimNear"][0]
        self.spin, self.spin_acc, self.heat = 0, 0.0, 0.0
        self.flash_far = self.flash_near = 0
        self.missile_clock = int(K["MissileInterval"])
        self.puffs = []
        self.lights = True
        self.shield = 0.0
        self.pink = False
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

    def rest(self):
        self.aim_to(A["RestAimFar"][self.frame], A["RestAimNear"][self.frame])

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
        return round((34 + (0 - 34) * e) / 2) * 2

    def nuke_launch_point(self):
        f = self.frame
        lean = A["NukeLeanDeg"][int(A["NukeLean"][f])]
        rad = math.radians(K["RackAngle"] + lean)
        ax, ay = math.sin(rad), -math.cos(rad)
        ox, oy = self.origin()
        return ox + (A["NukeX"][f] + ax * 22) * -self.face, oy + A["NukeY"][f] + ay * 22

    def muzzle(self, near):
        ox, oy = self.origin()
        return muzzle(near, self.near_aim if near else self.far_aim, self.frame, ox, oy, self.face)

    def draw(self, img):
        ox, oy = self.origin()
        ox, oy = round(ox / 2) * 2, round(oy / 2) * 2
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
                put_cell(img, S[""], f, cols, cw, ch, cx, cy, ox, oy - k * 8, flip, "add", 0.6 * (1 - k * 0.35))
        put_cell(img, S["_Far"], f, cols, cw, ch, cx, cy, ox, oy, flip)
        if not baked and not (self.blast_age >= 0 or not self.lights and self.frame == int(K["Wreck"])):
            lean = int(A["NukeLean"][f])
            rad = math.radians(K["RackAngle"] + A["NukeLeanDeg"][lean])
            ax, ay = math.sin(rad), -math.cos(rad)
            slide = self.nuke_slide()
            mx, my = ox + A["NukeX"][f] * sx, oy + A["NukeY"][f]
            nx, ny = mx - ax * sx * slide, my - ay * slide
            put_cell(img, S["_Nuke"], lean, 3, int(K["NukeCellW"]), int(K["NukeCellH"]), int(K["NukeOriginX"]), int(K["NukeOriginY"]),
                     round(nx / 2) * 2, round(ny / 2) * 2, flip)
        if not baked:
            self.draw_gun(img, False, ox + A["FarPivotX"][f] * sx, oy + A["FarPivotY"][f], flip)
        put_cell(img, S[""], f, cols, cw, ch, cx, cy, ox, oy, flip)
        if self.lights:
            put_cell(img, S["_Glow"], f, cols, cw, ch, cx, cy, ox, oy, flip)
        put_cell(img, S["_Near"], f, cols, cw, ch, cx, cy, ox, oy, flip)
        if not baked:
            self.draw_gun(img, True, ox + A["NearPivotX"][f] * sx, oy + A["NearPivotY"][f], flip)
        if self.pink:
            put_cell(img, S[""], f, cols, cw, ch, cx, cy, ox, oy, flip, "add", 1.0)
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
            blit(img, sh, int(self.x - sh.width / 2), int(self.y - K["BodyTop"] * -0.5 - sh.height / 2 - 0), "add", self.shield,
                 tint=(255, 150, 190))
        if self.blast_age >= 0:
            bt = S["_Blast"]
            fh = (bt.height - 10) // 6
            k = min(5, self.blast_age // 5)
            src = bt.crop((0, k * (fh + 2), bt.width, k * (fh + 2) + fh))
            blit(img, src, int(self.x - src.width / 2), int(self.y - 50 - fh / 2))

    def draw_gun(self, img, near, px, py, flip):
        aim = self.near_aim if near else self.far_aim
        i = aim_index(near, aim)
        frame = i * int(K["Spins"]) + self.spin
        key = "_GunNear" if near else "_GunFar"
        pre = "Near" if near else "Far"
        cw, ch = int(K[pre + "GunCellW"]), int(K[pre + "GunCellH"])
        ox, oy, cols = int(K[pre + "GunOriginX"]), int(K[pre + "GunOriginY"]), int(K[pre + "GunColumns"])
        px, py = round(px / 2) * 2, round(py / 2) * 2
        put_cell(img, S[key], frame, cols, cw, ch, ox, oy, px, py, flip)
        if self.lights:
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
    """Spikes, rail spikes, cactus nukes and rolling cacti on a flat floor (ports of the projectile AI)."""

    def __init__(self):
        self.spikes = []      # [x, y, vx, vy, age, rail]
        self.nukes = []       # [sx, sy, gx, gy, age]
        self.cacti = []       # [x, y, vx, vy, frame, bounces]
        self.booms = []       # [x, y, age]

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
        sp = P["MechactusSpike"]
        rs = P["MechactusPressurizedSpike"]
        for s in self.spikes:
            src = rs if s[5] else sp
            rot = src.rotate(-math.degrees(math.atan2(s[3], s[2])), expand=True, resample=Image.NEAREST)
            blit(img, rot, int(s[0] - rot.width / 2), int(s[1] - rot.height / 2))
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
            col = (255, 240, 220, 255) if b[2] < 6 else (250, 150, 178, 255)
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


# ------------------------------------------------------------------------------------------------------------------
# GIF A: intro, walk, back nuke, sweeps, vent
# ------------------------------------------------------------------------------------------------------------------
def walk_frame_at(clock):
    t = 0
    for f, n in enumerate(A["WalkTicks"]):
        t += n
        if clock < t:
            return f
    return int(K["WalkFrames"]) - 1


def sim_sweeps(path):
    gif = Gif(FONT_PATH)
    boss = Boss(470, face=-1)
    shots = Shots()
    player_x = 150
    tick = 0
    # intro: the meteor falls (eye dark), the crater crouch, the rise, the eye lights
    start_y = GROUND - 300
    boss.lights = False
    for t in range(int(K["IntroTicks"])):
        if t < K["IntroFallTicks"]:
            u = t / K["IntroFallTicks"]
            boss.y = start_y + (GROUND - start_y) * u * u
            boss.frame = int(K["Air"]) + 1
            boss.halo = True
        else:
            boss.y = GROUND
            boss.halo = False
            boss.frame = int(K["Crouch"]) if t < K["IntroCrouchEnd"] else (int(K["Crouch"]) + 1 if t < K["IntroEyesOnTick"] else
                                                                            int(K["Idle"]) + (t // 10) % int(K["IdleFrames"]))
            if t == K["IntroCrouchEnd"]:
                boss.puff(*boss.vent(), 0.6, -0.8)
        boss.lights = t >= K["IntroEyesOnTick"]
        boss.aim_to(A["RestAimFar"][boss.frame], A["RestAimNear"][boss.frame], snap=True)
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            cap = "Mechactus v2: meteor-fall intro" if t < K["IntroEyesOnTick"] else "...and the visor eye lights"
            scene(gif, boss, shots, [(player_x, 1)], cap, "60% of v1's size, 3/4 view, multiplane")
    # walk towards the player; the back nuke launches (passive) and a new one rises into the rack
    clock = 0
    missile_due = 30
    for t in range(150):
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
            scene(gif, boss, shots, [(player_x, 1)], "Heavy shuffle walk (root motion, 20 frames)",
                  "the back cactus nuke launches and a new one reloads")
    # Attack 2: the twin sweeps, the near gun taking every other shot it can reach, then the vent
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
            cap = "Attack 2: Cak-ti minigun sweeps" if not venting else "...overheat vent (0.5 s)"
            sub = "both arms follow the 120-deg sweep; spikes leave the drawn muzzles" if not venting else "guns droop and smoke"
            scene(gif, boss, shots, [(player_x, 1)], cap, sub)
    gif.save(path)


# ------------------------------------------------------------------------------------------------------------------
# GIF B: spin-up, barrage, vent, leap with rolling cacti
# ------------------------------------------------------------------------------------------------------------------
def sim_barrage(path):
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
            cap = ("Attack 4: 1.0 s spin-up" if charging else ("Attack 4: 3.5 s barrage" if firing else "...overheat vent"))
            sub = ("barrels spin faster and glow pink" if charging else
                   ("two drifting 25-deg corridors stay safe; both guns point where each spike goes" if firing else "smoke from both muzzles"))
            scene(gif, boss, shots, [(player_x, 1)], cap, sub)
    # Attack 3: crouch, leap past the player dropping 3 rolling cacti, land
    jx0, jx1 = boss.x, player_x - 150 * 1 + 40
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
            scene(gif, boss, shots, [(player_x, 1)], "Attack 3: cactus leap", "crouch, hop past the player, 3 rolling cacti burst into spikes")
    gif.save(path)


# ------------------------------------------------------------------------------------------------------------------
# GIF C: far-arm rail shot, ram, shield hover, stun, death
# ------------------------------------------------------------------------------------------------------------------
def sim_finale(path):
    gif = Gif(FONT_PATH)
    boss = Boss(470, face=-1)
    shots = Shots()
    player = [180.0, -1.0]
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
            pitch = math.degrees(math.atan2(dy, max(0.05, -dx)))
            lock = pitch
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
            col = (255, 240, 140, 255) if locked else (255, 70, 130, 255)
            d.line([mx, my, mx - math.cos(rad) * 700, my + math.sin(rad) * 700], fill=col, width=3 if locked else 1)
        if t % TPF == 0:
            cap = "Attack 6: the far Cak-ti arm tracks..." if t < K["SniperTrackTicks"] else "...locks 0.3 s, fires the rail spike (hitkill)"
            scene(gif, boss, shots, [(player[0], -1 if player[1] < 0 else 1)], cap, "the arm turns in 5-deg pre-rendered steps", extra=sight)
    # Attack 5: the steam charge and the ram (the first 40 ticks of it on screen)
    for t in range(int(K["DashChargeTicks"]) + 26):
        if t < K["DashChargeTicks"]:
            boss.frame = int(K["DashCharge"]) + (t // 3) % 2
            if t % 6 == 0:
                boss.puff(*boss.vent(), 1.2, -0.3)
        else:
            boss.frame = int(K["Ram"]) + (t // 3) % 2
            boss.x -= K["DashSpeed"] * 0.5      # half speed on screen so the ram stays in view
        boss.rest()
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            scene(gif, boss, shots, [(110, 1)], "Attack 5: steam charge, then the one-screen ram",
                  "shown at half speed (32 px/tick in game)")
    # Attack 7: shield hover (rise + fans), break, stun, death
    boss.x = 460
    boss.missile_clock = int(K["NukeReloadTicks"])
    alt = K["HoverAltitude"]
    for t in range(150):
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
            scene(gif, boss, shots, [(150, 1)], "Attack 7: 30% life - shield hover", "90% damage reduction, foot rockets, spike fans")
    boss.shield = 0
    vy = 2.0
    for t in range(70):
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
            scene(gif, boss, shots, [(150, 1)], "Shield breaks: falls, staggers 3 s", "(shortened here)")
    for t in range(int(K["DeathTicks"])):
        boss.lights = t < K["DeathBlastTick"]
        if t < K["DeathBlastTick"]:
            boss.frame = int(K["Stun"]) + (t // 4) % 2
            boss.pink = t % 18 < 2
            if t % 15 == 0:
                boss.puff(*boss.vent(), 0.5, -0.9)
        else:
            boss.pink = False
            boss.frame = int(K["Kneel"]) if t < K["DeathBlastTick"] + 16 else int(K["Wreck"])
            if t == K["DeathBlastTick"]:
                boss.blast_age = 0
            if t % 6 == 0:
                ox, oy = boss.origin()
                boss.puff(ox + (t * 7 % 48) - 24, oy - 30 + (t * 5 % 20), 0, -0.9)
        boss.rest()
        boss.tick_fx()
        shots.tick()
        if t % TPF == 0:
            cap = "Death: the damaged loop (sparks, pink flashes)" if t < K["DeathBlastTick"] else "...the back nuke goes off; the wreck"
            scene(gif, boss, shots, [(150, 1)], cap)
    gif.save(path)


# ------------------------------------------------------------------------------------------------------------------
# GIF D: the Mechactus Core
# ------------------------------------------------------------------------------------------------------------------
def form_cell(name, frame, cols, cw, ch):
    return cell(FS[name], frame, cols, cw, ch)


def draw_form(img, x, face, frame, aim, spin, flash, mech_life):
    flip = face == 1
    cw, ch, ox, oy, cols = (int(KF[k]) for k in ("CellWidth", "CellHeight", "OriginX", "OriginY", "Columns"))
    for name in ("", "_Glow"):
        c = form_cell(name, frame, cols, cw, ch)
        if flip:
            c = ImageOps.mirror(c)
        left = int(x - (cw - ox) if flip else x - ox)
        blit(img, c, left, GROUND - oy)
    gw, gh, gox, goy, gcols = (int(KF[k]) for k in ("GunCellW", "GunCellH", "GunOriginX", "GunOriginY", "GunColumns"))
    i = max(0, min(int(KF["Aims"]) - 1, int(round((aim - KF["AimMin"]) / KF["AimStep"]))))
    for name in ("_Guns", "_GunsGlow"):
        c = form_cell(name, i * int(KF["Spins"]) + spin, gcols, gw, gh)
        if flip:
            c = ImageOps.mirror(c)
        left = int(x - (gw - gox) if flip else x - gox)
        blit(img, c, left, int(GROUND - goy + AF["GunDY"][frame]))
    if flash:
        fl = S["_Flash"]
        fh = (fl.height - 4) // 3
        src = fl.crop((0, 0, fl.width, fh))
        for near in (False, True):
            mx = x + AF["NearMuzzleX" if near else "FarMuzzleX"][i] * -face
            my = GROUND + AF["NearMuzzleY" if near else "FarMuzzleY"][i] + AF["GunDY"][frame]
            blit(img, src, int(mx - src.width / 2), int(my - fh / 2), "add", 1.0)
    if mech_life > 0:
        d = ImageDraw.Draw(img)
        filled = int(round(40 * mech_life / KF["MechLife"] / 2)) * 2
        d.rectangle([x - 20, GROUND + 6, x + 19, GROUND + 9], fill=(42, 14, 36, 255))
        if filled > 0:
            d.rectangle([x - 20, GROUND + 6, x - 20 + filled - 1, GROUND + 9], fill=(234, 76, 140, 255))


def sim_core(path):
    gif = Gif(FONT_PATH)
    shots = Shots()
    x = 160.0
    face = 1
    life = 0
    walk = 0.0
    target = (520, GROUND - 60)
    dummy_hp = []
    texts = []
    core_nukes = []       # [sx, sy, tx, ty, age, flight]: MechactusCoreNuke's arc (ArcHeight), then its blast
    booms = []
    burst = []
    # before: the player, the key pressed (the puff)
    for t in range(40):
        img = BG.copy()
        img.alpha_composite(PL, (int(x - PL.width / 2), GROUND - PL.height))
        if t > 24:
            d = ImageDraw.Draw(img)
            for k in range(10):
                a = k * 0.63 + t * 0.2
                r = (t - 24) * 2.5
                d.rectangle([x + math.cos(a) * r - 2, GROUND - 24 + math.sin(a) * r - 2, x + math.cos(a) * r + 1,
                             GROUND - 24 + math.sin(a) * r + 1], fill=(234, 76, 140, 255) if k % 2 else (196, 180, 150, 255))
        gif.text(img, (8, 6), "Mechactus Core (artifact accessory)", big=True)
        gif.text(img, (8, 28), "the player presses their own bound key (Settings > Controls)")
        gif.push(img)
    life = int(KF["MechLife"])
    fire_clock = 0
    gun = 0
    nuke_clock = 0
    for t in range(330):
        firing = 40 <= t < 170 or 250 <= t < 300
        launching = t in (175, 260)
        moving = t < 40 or 200 <= t < 240
        vx = 2.2 if moving else 0.0
        x += vx
        if vx:
            walk += abs(vx) * 0.32
        frame = (int(KF["Walk"]) + int(walk % KF["WalkFrames"])) if vx else (int(KF["Idle"]) + (t // 24) % int(KF["IdleFrames"]))
        aim = 10.0
        if firing or launching:
            dx = target[0] - x
            dy = target[1] - (GROUND - 21 - 6)
            aim = max(KF["AimMin"], min(KF["AimMax"], math.degrees(math.atan2(dy, max(1.0, dx)))))
        fire_clock += 1
        flash = False
        if firing and fire_clock >= KF["SpikeInterval"]:
            fire_clock = 0
            gun ^= 1
            i = max(0, min(int(KF["Aims"]) - 1, int(round((aim - KF["AimMin"]) / KF["AimStep"]))))
            near = gun == 0
            mx = x + AF["NearMuzzleX" if near else "FarMuzzleX"][i] * -face
            my = GROUND + AF["NearMuzzleY" if near else "FarMuzzleY"][i] + AF["GunDY"][frame]
            rad = math.radians(aim)
            shots.spikes.append([mx, my, math.cos(rad) * KF["SpikeSpeed"], math.sin(rad) * KF["SpikeSpeed"], 0, False])
            flash = True
        if nuke_clock > 0:
            nuke_clock -= 1
        if launching and nuke_clock <= 0:
            nuke_clock = int(KF["NukeCooldownTicks"])
            sx, sy = x + 10 * -face, GROUND - 46
            flight = max(24.0, min(72.0, math.hypot(target[0] - sx, target[1] - sy) / 9.0))
            core_nukes.append([sx, sy, target[0], target[1], 0, flight])
        if t in (120, 140, 160, 215, 232, 245, 275, 290):
            hit = 28 if t < 240 else 22
            before = life
            life = max(0, life - hit)
            texts.append([x, GROUND - 70, 0, str(hit)])
            if before > 0 and life == 0:                       # MechactusFormBurst: the wreck flies apart
                for k in range(18):
                    a = k * 0.35
                    burst.append([x, GROUND - 24, math.cos(a) * (1.5 + k % 4), math.sin(a) * (1.5 + k % 3) - 2.0, 0,
                                  (234, 76, 140) if k % 3 == 0 else ((138, 144, 150) if k % 3 == 1 else (112, 164, 58))])
        for nk in core_nukes:
            nk[4] += 1
            if nk[4] >= nk[5]:
                booms.append([nk[2], nk[3], 0])
                for k in range(6):                             # its six spikes, thrown upwards
                    deg = -160 + k * (140 / 5)
                    rad = math.radians(deg)
                    shots.spikes.append([nk[2], nk[3] - 8, math.cos(rad) * 9, math.sin(rad) * 9, 0, False])
        core_nukes = [nk for nk in core_nukes if nk[4] < nk[5]]
        for b in booms:
            b[2] += 1
        booms = [b for b in booms if b[2] < 16]
        for bp in burst:
            bp[0] += bp[2]
            bp[1] += bp[3]
            bp[3] += 0.25
            bp[4] += 1
        burst = [bp for bp in burst if bp[4] < 30]
        for s in shots.spikes:
            if abs(s[0] - target[0]) < 18 and abs(s[1] - target[1]) < 26:
                s[4] = 999
                dummy_hp.append([target[0] + (len(dummy_hp) * 7 % 20) - 10, target[1] - 34, 0])
        shots.tick()
        img = BG.copy()
        d = ImageDraw.Draw(img)
        d.rectangle([target[0] - 12, target[1] - 24, target[0] + 12, GROUND], fill=(150, 112, 70, 255), outline=(90, 58, 23, 255))
        d.ellipse([target[0] - 16, target[1] - 40, target[0] + 16, target[1] - 8], fill=(214, 186, 120, 255), outline=(90, 58, 23, 255))
        if life > 0:
            spin = (t // 2) % 2 if firing else 0
            draw_form(img, x, face, frame, aim, spin, flash, life)
        else:
            img.alpha_composite(PL, (int(x - PL.width / 2), GROUND - PL.height))
        shots.draw(img)
        nfh = CORE_NUKE.height // 2 - 2
        for nk in core_nukes:
            u = nk[4] / nk[5]
            u2 = min(1.0, (nk[4] + 1) / nk[5])

            def arc(v, nk=nk):
                return (nk[0] + (nk[2] - nk[0]) * v, nk[1] + (nk[3] - nk[1]) * v - math.sin(v * math.pi) * KF["ArcHeight"])
            x0, y0 = arc(u)
            x1, y1 = arc(u2)
            fr = (nk[4] // 4) % 2
            src = CORE_NUKE.crop((0, fr * (nfh + 2), CORE_NUKE.width, fr * (nfh + 2) + nfh))
            rot = src.rotate(-(math.degrees(math.atan2(y1 - y0, x1 - x0)) + 90), expand=True, resample=Image.NEAREST)
            blit(img, rot, int(x0 - rot.width / 2), int(y0 - rot.height / 2))
        d2 = ImageDraw.Draw(img)
        for b in booms:
            r = min(KF["BlastRadius"], 8 + b[2] * 6)
            d2.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], outline=(255, 240, 220, 255) if b[2] < 8 else (250, 150, 178, 255),
                       width=3 if b[2] < 8 else 1)
        for bp in burst:
            d2.rectangle([bp[0] - 1, bp[1] - 1, bp[0] + 2, bp[1] + 2], fill=bp[5] + (255,))
        for tx in texts:
            tx[2] += 1
            gif.text(img, (int(tx[0]) - 8, int(tx[1] - tx[2] * 0.6)), tx[3], fill=(250, 150, 178))
        texts = [tx for tx in texts if tx[2] < 40]
        for h in dummy_hp:
            h[2] += 1
        dummy_hp = [h for h in dummy_hp if h[2] < 20]
        cap = "Transformed: 150 plating, 30 s" if life > 0 else "Plating broken: the form ends, 60 s recharge"
        sub = "left click: Cak-ti miniguns - right click: cactus nuke - hits drain the plating"
        gif.text(img, (8, 6), cap, big=True)
        gif.text(img, (8, 28), sub)
        if t % TPF == 0:
            gif.push(img)
        if life <= 0 and t > 300:
            break
    gif.save(path)


def frames_png(path):
    """Every body frame with its guns at rest, 2x, over a dark and a light band, numbered."""
    cw, ch, cx, cy, cols = int(K["CellWidth"]), int(K["CellHeight"]), int(K["OriginX"]), int(K["OriginY"]), int(K["Columns"])
    n = int(K["Frames"])
    tile_w, tile_h = 200, 140
    per_row = 8
    rows = (n + per_row - 1) // per_row
    out = Image.new("RGBA", (per_row * tile_w, rows * tile_h * 2), (0, 0, 0, 255))
    d = ImageDraw.Draw(out)
    for band, colour in enumerate(((34, 34, 42), (196, 214, 232))):
        d.rectangle([0, band * rows * tile_h, out.width, (band + 1) * rows * tile_h], fill=colour + (255,))
    for f in range(n):
        boss = Boss(0, face=-1)
        boss.frame = f
        boss.far_aim = A["RestAimFar"][f]
        boss.near_aim = max(K["NearMin"], min(K["NearMax"], A["RestAimNear"][f]))
        boss.lights = A["GunsBaked"][f] == 0
        for band in range(2):
            img = Image.new("RGBA", (tile_w, tile_h), (0, 0, 0, 0))
            boss.x = tile_w / 2 - (K["BodyLeft"] + K["BodyRight"]) * 0.5 * -1 + 8
            boss.y = tile_h - 14
            boss.draw(img)
            out.alpha_composite(img, ((f % per_row) * tile_w, band * rows * tile_h + (f // per_row) * tile_h))
            d.text(((f % per_row) * tile_w + 4, band * rows * tile_h + (f // per_row) * tile_h + 2), str(f),
                   fill=(255, 220, 80, 255))
    out.save(path)
    print(path, out.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--only", default=None)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    jobs = {
        "sweeps": lambda: sim_sweeps(os.path.join(args.out, "2026-12-07_boss-mechactus-v2-sweeps.gif")),
        "barrage": lambda: sim_barrage(os.path.join(args.out, "2026-12-07_boss-mechactus-v2-barrage.gif")),
        "finale": lambda: sim_finale(os.path.join(args.out, "2026-12-07_boss-mechactus-v2-finale.gif")),
        "core": lambda: sim_core(os.path.join(args.out, "2026-12-07_artifact-mechactus-core.gif")),
        "frames": lambda: frames_png(os.path.join(args.out, "2026-12-07_boss-mechactus-v2-frames.png")),
    }
    for name, job in jobs.items():
        if args.only and name != args.only:
            continue
        job()


if __name__ == "__main__":
    main()
