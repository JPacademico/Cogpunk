"""D5 proofs for Cogpunk 0.75.0: the Ancient Disposal Facility. Nothing here moves by itself: the place is a facility the world generator built, and every
position, state, shot and hit was written down tick by tick by the mod's own code on a dedicated server (tools/server-test --only facility --record: stand-in
players moved by vanilla's physics). This draws it, from the real sheets with the rig data, by the C# drawing code's rules. Run from the repo root:

    python -P tools/sim/update_0_75_0_sim.py --trace DIR --vanilla DIR [--only vines,sludge,...] [--contacts DIR]

--trace: the server test's save folder (trace_facility_*.jsonl, region_facility.json, names_facility.json). --vanilla: vanilla textures as PNG.

Writes docs/media/2026-12-25_*:
    facility-overview.png              the whole of it as the world built it, by its own lights, its vines up and its vessel full
    facility-vines.gif                 somebody walks at the vines and is thrown back; Plantera dies, they wither, the way is open
    facility-toxic-sludge.gif          a walk through the sludge: Corrosive Stain, 5 life every half second, until 5 s after
    facility-irradiated-zombie.gif     two irradiated zombies; their heads fly off and spit
    facility-rouba-brisa.gif           the leap, the hold (its victim shoots their friend), the friend shoots it off
    boss-salamancer-intro.gif          the lever, the vessel, her first steps, her tail
    boss-salamancer-walk.gif           her walk, a plate lighting each second
    boss-salamancer-death.gif          her end
                                       (her attacks as they are since 0.77.0: update_0_77_0_sim.py, which draws with this file)
    facility-enemies-frames.png, boss-salamancer-frames.png     every frame

Light is worked out as vanilla spreads it (x0.91 a tile, x0.56 through blocks), the moving lights too. Left out: sound, the planes' parallax, part of the dust.
"""
import argparse
import json
import math
import os
import pickle
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import facility_view as fv  # noqa: E402
import update_0_74_0_sim as last  # noqa: E402
from update_0_65_0_sim import blit, load, snap, vanilla  # noqa: E402
from update_2026_10_27_sim import TPF, consts  # noqa: E402

base = last.base
base.DATE = "2026-12-25"
HOME = "Content/DisposalFacility/"
BOSS, SHOTS, NPCS, VINE = HOME + "Boss/Salamancer", HOME + "Boss/Projectiles/", HOME + "NPCs/", HOME + "Vines/"
S = consts(BOSS + "RigData.cs", BOSS + ".cs", BOSS + ".Fight.cs", BOSS + ".Plates.cs", BOSS + ".Shout.cs")
ST = base.tables(BOSS + "RigData.cs")
V = consts(VINE + "VineBarrier.cs")
BOSS_HOME = HOME + "Boss/"
CS, EL = consts(SHOTS + "CatwalkShock.cs"), consts(BOSS_HOME + "Electrocuted.cs")
RB, RF = consts(NPCS + "RoubaBrisaRigData.cs", NPCS + "RoubaBrisa.cs"), consts(NPCS + "RoubaBrisaFaceRigData.cs")
TOP, HANG = consts(NPCS + "RoubaBrisaTopRigData.cs"), consts(NPCS + "RoubaBrisaHangRigData.cs")
IZ, IH = consts(NPCS + "IrradiatedZombieRigData.cs"), consts(NPCS + "IrradiatedZombieHeadRigData.cs")
GREEN = (0.36, 1.0, 0.18)                                      # the hue of every moving light here
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


def lit(im, rgb):
    """`im` under one light (0-255 a channel)."""
    r, g, b, a = im.split()
    return Image.merge("RGBA", tuple(c.point(lambda v, k=k: v * k // 255) for c, k in zip((r, g, b), rgb)) + (a,))


def faded(im, k):
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0.0, min(1.0, k)))))
    return im


CACHE = {}


def cached(key, make):
    if key not in CACHE:
        CACHE[key] = make()
    return CACHE[key]


def sheet(path):
    return cached(("sheet", path), lambda: load(path + ".png"))


def add(img, tex, at, k=1.0):
    """Additive: `tex` (RGB on black) with its corner at `at`."""
    if k <= 0:
        return
    x, y = int(at[0]), int(at[1])
    box = (max(0, x), max(0, y), min(img.width, x + tex.width), min(img.height, y + tex.height))
    if box[0] >= box[2] or box[1] >= box[3]:
        return
    part = tex.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
    if k < 1:
        part = part.point(lambda v: int(v * k))
    img.paste(ImageChops.add(img.crop(box).convert("RGB"), part), box[:2])


def halo(w, h, rgb):
    def make():
        t = load("Assets/Effects/SoftHalo.png").convert("L").resize((max(1, int(w)), max(1, int(h))), Image.BILINEAR)
        return Image.merge("RGB", tuple(t.point(lambda v, k=k: v * k // 255) for k in rgb))
    return cached(("halo", int(w), int(h), rgb), make)


# ================================================================================================
# the place, its lights still and moving
# ================================================================================================
class Place:
    def __init__(self, args, vines=0):
        self.v = fv.View(os.path.join(args.trace, "region_facility.json"), os.path.join(args.trace, "names_facility.json"), args.vanilla)
        self.ax, self.ay, self.aw, self.ah = self.v.area
        self.flip = bool(self.v.flip)
        self.vines, self.broken = vines, False                  # vines: 1 up, 0 gone, -1 dying (their own light)
        self.stills = {}
        self.keep = {}
        self.trace = args.trace

    def col(self, c):
        return self.ax + (self.aw - 1 - c if self.flip else c)

    def still(self):
        """The light of everything that stands (the whole region), worked out once and kept beside the trace."""
        key = (self.vines > 0, self.broken)
        if key not in self.stills:
            path = os.path.join(self.trace, "light_%d%d.pickle" % key)
            src = os.path.join(self.trace, "region_facility.json")
            if os.path.exists(path) and os.path.getmtime(path) > max(os.path.getmtime(src), os.path.getmtime(fv.__file__)):
                self.stills[key] = pickle.load(open(path, "rb"))
            else:
                out = self.v.sources()
                if self.vines > 0:
                    gx = self.col(5) + (0.5 if not self.flip else -0.5)
                    for k in range(0, 11, 2):
                        bud = 1.0 if abs(k - 5) < 3 else 0.45
                        out.append((int(gx), self.ay + 8 + k, 0.62 * bud, 0.30, 0.40 * bud))
                if not self.broken:
                    out.append((self.col(75), self.ay + 88, 0.20, 0.66, 0.12))
                grid = self.v.light(out, ambient=fv.AMBIENT)
                self.stills[key] = grid
                pickle.dump(grid, open(path, "wb"))
        return self.stills[key]


class Shot:
    """A still camera on part of the place: x0, y0, w, h in the facility's own tiles."""

    def __init__(self, place, x0, y0, w, h, seed=5):
        self.p, self.v = place, place.v
        self.x0 = place.ax + (place.aw - x0 - w if place.flip else x0)
        self.y0, self.w, self.h = place.ay + y0, w, h
        self.frames, self.motes, self.rng, self.shake, self.jolt = [], [], random.Random(seed), 0.0, 0
        self.clock = 0
        self.keep = [0.56 if self.v.solid(self.x0 + i, self.y0 + j) else 0.88 if (self.v.at(self.x0 + i, self.y0 + j) or [0] * 8)[6] > 0 else 0.91 for j in range(h) for i in range(w)]
        self.stillmap = {}
        self.floor = None
        self.numbers = []
        self.rattle = 0

    def at(self, x, y):
        """World px -> the picture's."""
        return x - self.x0 * 16, y - self.y0 * 16 + self.jolt

    # --- light ---
    def small(self):
        if 0 < self.p.vines < 1:                                  # they are dying: their light goes with them
            k, self.p.vines = self.p.vines, 1
            a = self.small()
            self.p.vines = 0
            b = self.small()
            self.p.vines = k
            return Image.blend(b, a, round(k, 1))
        key = (self.p.vines > 0, self.p.broken)
        if key not in self.stillmap:
            grid, im = self.p.still(), Image.new("RGB", (self.w, self.h))
            im.putdata([tuple(min(255, int(c * 255)) for c in grid[self.y0 - self.v.y + j][self.x0 - self.v.x + i]) for j in range(self.h) for i in range(self.w)])
            self.stillmap[key] = im
        return self.stillmap[key]

    def light(self, dyn):
        """`dyn`: (world px x, y, strength) of the moving lights."""
        im = self.small()
        w, h = self.w, self.h
        g = [0.0] * (w * h)
        for x, y, k in dyn:
            i, j = int(x // 16) - self.x0, int(y // 16) - self.y0
            if 0 <= i < w and 0 <= j < h and k > g[j * w + i]:
                g[j * w + i] = k
        if any(g):
            keep = self.keep
            for _ in range(2):
                for j in range(h):
                    r = 0.0
                    for q in range(j * w, j * w + w):
                        r = g[q] = r if r > g[q] else g[q]
                        r *= keep[q]
                    r = 0.0
                    for q in range(j * w + w - 1, j * w - 1, -1):
                        r = g[q] = r if r > g[q] else g[q]
                        r *= keep[q]
                for i in range(w):
                    r = 0.0
                    for q in range(i, w * h, w):
                        r = g[q] = r if r > g[q] else g[q]
                        r *= keep[q]
                    r = 0.0
                    for q in range((h - 1) * w + i, -1, -w):
                        r = g[q] = r if r > g[q] else g[q]
                        r *= keep[q]
            m = Image.new("L", (w, h))
            m.putdata([min(255, int(v * 28) * 9) for v in g])          # in steps: the picture's far corners stay still
            im = ImageChops.lighter(im, Image.merge("RGB", tuple(m.point(lambda v, k=k: int(v * k)) for k in GREEN)))
        self.map = im
        return im

    def colour(self, x, y):
        i, j = int(x // 16) - self.x0, int(y // 16) - self.y0
        return self.map.getpixel((max(0, min(self.w - 1, i)), max(0, min(self.h - 1, j))))

    def lift(self, rgb, k):
        return tuple(int(c + (255 - c) * k) for c in rgb)

    # --- a frame ---
    def vessel(self, back, *_):
        """SalamancerSystem.DrawVessel: over the hall's wall, behind the rest."""
        x, y = (self.p.col(70) if not self.p.flip else self.p.col(81)) - self.x0, self.p.ay + 80 - self.y0
        name = HOME + "Tiles/ContainmentVessel" + ("_Broken" if self.p.broken else "")
        blit(back, sheet(name), x * 16 + self.rattle, y * 16)

    def begin(self, dyn=(), tick=None):
        tick = self.clock if tick is None else tick
        v = self.v
        v.tick = tick
        key = ("albedo", id(self), tick // 14 % 4, self.p.broken, self.rattle, v.withered)

        def make():
            back, tiles, _, glow = v.layers(self.x0, self.y0, self.w, self.h, over=self.vessel)
            back.alpha_composite(tiles)
            return back.convert("RGB"), glow, ImageChops.invert(tiles.getchannel("A"))
        albedo, glow, open_ = cached(key, make)
        self.light(dyn)
        big = self.map.resize((self.w * 16, self.h * 16), Image.BILINEAR)
        self.jolt = 0
        img = ImageChops.multiply(albedo, big).convert("RGBA")
        veins = self.veins(tick // 11 % 12)
        if veins:
            img.paste(veins, (0, 0), ImageChops.multiply(veins.getchannel("A"), open_))
        img.alpha_composite(glow)
        x, y = (self.p.col(70) if not self.p.flip else self.p.col(81)) - self.x0, self.p.ay + 80 - self.y0
        k = 0.8 if self.p.broken else 0.72 + 0.10 * math.sin(tick / 60 * 1.1)
        if -12 < x < self.w and -16 < y < self.h:
            own = faded(sheet(HOME + "Tiles/ContainmentVessel" + ("_Broken_Glow" if self.p.broken else "_Glow")), round(k, 1))
            blit(img, own, x * 16 + self.rattle, y * 16)
        self.img, self.big = img, big
        return img

    def veins(self, frame):
        """FacilityWall.PostDraw: the light in the sludge, over the walls."""
        def make():
            out, tex = Image.new("RGBA", (self.w * 16, self.h * 16)), sheet(HOME + "Sludge/SludgeGlow")
            any_ = False
            for j in range(self.h):
                for i in range(self.w):
                    x, y = self.x0 + i, self.y0 + j
                    c = self.v.at(x, y)
                    if c and c[6] > 0 and c[3] in self.v.walls:
                        out.paste(tex.crop((x % 8 * 16, frame * 64 + y % 4 * 16, x % 8 * 16 + 16, frame * 64 + y % 4 * 16 + 16)), (i * 16, j * 16))
                        any_ = True
            out.putalpha(out.getchannel("A").point(lambda v: v * 8 // 10))
            return out if any_ else None
        return cached(("veins", id(self), frame), make)

    def sludge(self):
        """The sludge over whoever is in it, and its falls."""
        water = cached(("water", id(self), self.clock // 4 % 32), lambda: self.water())
        if water.getbbox():
            self.img.alpha_composite(lit_by(water, self.big))

    def water(self):
        self.v.tick = self.clock
        return self.v.layers(self.x0, self.y0, self.w, self.h)[2]

    def end(self):
        self.draw_motes()
        for n in self.numbers:
            x, y = self.at(n[0], n[1])
            words(self.img, x, y, n[3], n[4], 15)
        im = self.img.convert("RGB")
        flash = getattr(self, "flash", 0)
        if flash > 0:
            im = Image.blend(im, Image.new("RGB", im.size, (255, 255, 255)), 0.95 * (flash / 9) ** 2)
        if self.shake > 0.5:
            j = snap(self.shake * (1 if len(self.frames) % 2 else -1))
            im = ImageChops.offset(im, 0, j)
        self.frames.append(im)

    def tick(self):
        self.clock += 1
        self.shake *= 0.9
        self.flash = max(0, getattr(self, "flash", 0) - 1)
        self.numbers = [(x, y - 0.7, n - 1, t, c) for x, y, n, t, c in self.numbers if n > 1]
        out = []
        for m in self.motes:
            x, y, vx, vy, life, full, kind, var, scale, grav = m
            x, y, vy, life = x + vx, y + vy, vy + grav, life - 1
            if life > 0:
                out.append([x, y, vx * 0.97, vy, life, full, kind, var, scale, grav])
        self.motes = out[-420:]

    # --- dust ---
    def mote(self, x, y, vx=0.0, vy=0.0, life=None):
        life = life or self.rng.randrange(24, 52)
        self.motes.append([x, y, vx, vy, life, life, "mote", self.rng.randrange(3), 1.0, -0.01])

    def dust(self, kind, x, y, vx, vy, scale=1.0, life=34, grav=0.16):
        self.motes.append([x, y, vx, vy, life, life, kind, self.rng.randrange(3), scale, grav])

    def burst(self, x, y, n, speed, spread=6.0):
        for _ in range(n):
            a, r, s = self.rng.uniform(0, math.tau), self.rng.random() ** 0.5, self.rng.random() ** 0.5
            b = self.rng.uniform(0, math.tau)
            self.mote(x + math.cos(a) * spread * r, y + math.sin(a) * spread * r, math.cos(b) * speed * s, math.sin(b) * speed * s)

    def draw_motes(self):
        for x, y, _, _, life, full, kind, var, scale, _ in self.motes:
            px, py = self.at(x, y)
            if not (-20 < px < self.img.width + 20 and -20 < py < self.img.height + 20):
                continue
            if kind == "mote":
                src = cached(("mote", var), lambda var=var: sheet(HOME + "Sludge/SludgeMote").crop((0, var * 12, 10, var * 12 + 10)))
                blit(self.img, src, px - 5, py - 5, alpha=min(1.0, life / 14))
            elif kind == "splash":
                f = min(3, (full - life) * 4 // full)
                src = cached(("splash", f), lambda f=f: sheet(HOME + "Sludge/SludgeSplash").crop((0, 0, 8, 28)))
                blit(self.img, src, px - 4, py - 14, alpha=min(1.0, life / 10))
            else:
                n = max(2, int(8 * scale * min(1.0, 0.35 + life / full)))
                src = cached(("dust", kind, var, n), lambda kind=kind, var=var, n=n: vanilla("Dust").crop((kind % 100 * 10, kind // 100 * 30 + var * 10, kind % 100 * 10 + 8, kind // 100 * 30 + var * 10 + 8)).resize((n, n), Image.NEAREST))
                blit(self.img, src, px - n / 2, py - n / 2, alpha=min(1.0, life / 10))


def lit_by(layer, big):
    out = ImageChops.multiply(layer.convert("RGB"), big).convert("RGBA")
    out.putalpha(layer.getchannel("A"))
    return out


def font(size):
    return cached(("font", size), lambda: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size))


def words(img, x, y, text, colour, size=13, centre=True):
    d, f = ImageDraw.Draw(img), font(size)
    d.fontmode = "1"
    x -= d.textlength(text, font=f) / 2 if centre else 0
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        d.text((x + dx, y + dy), text, fill=(16, 14, 20, 255), font=f)
    d.text((x, y), text, fill=tuple(colour) + (255,), font=f)


# ================================================================================================
# the players
# ================================================================================================
SETS = {"Jaeger": ("Content/MechArmy/Armor/JaegerHelmet_Head.png", "Content/MechArmy/Armor/JaegerChestplate_Body.png", "Content/MechArmy/Armor/JaegerGreaves_Legs.png"),
        "Brass": ("Content/Mechanist/Armor/BrassHelmet_Head.png", "Content/Mechanist/Armor/BrassChestplate_Body.png", "Content/Mechanist/Armor/BrassGreaves_Legs.png")}


class Walker:
    """Somebody recorded: vanilla's frames for how they move, their gun in hand while they shoot."""

    def __init__(self, armour="Jaeger"):
        self.set = armour
        self.stride = 0.0

    def tick(self, row):
        self.stride += abs(row[2]) * 1.3

    def frame(self, row):
        return 5 if abs(row[3]) > 0.01 else 0 if abs(row[2]) < 0.3 else 6 + int(self.stride / 8) % 14

    def draw(self, sh, row, rgb=None, brisa=None):
        x, y, vx, vy, face, shooting, ax, ay, since = row[:9]
        light = rgb or sh.lift(sh.colour(x, y - 24), 0.10)
        light = tuple(v // 8 * 8 + 7 for v in light)
        sx, sy = sh.at(x, y)
        frame = self.frame(row)
        parts = cached(("set", self.set), lambda: [ap.load_frames(p, 1)[0] for p in SETS[self.set]])
        whole = cached(("man", self.set, frame), lambda: ap.compose(*parts, frame, [0] * 20))
        stun = int(row[12]) if len(row) > 12 else 0
        through = 0 < stun < EL["FlashTicks"] and stun // 4 % 2 == 0
        if through:
            light = (10, 10, 10)
        elif 0 < stun < EL["FlashTicks"]:
            light = (204, 224, 255)
        img = cached(("lit", self.set, frame, light, face), lambda: ImageOps.mirror(lit(whole, light)) if face < 0 else lit(whole, light))
        if len(row) > 15 and row[15]:                             # her last light took them
            return
        if len(row) > 13 and row[13]:                             # SalamancerVictim: turned about their middle
            turned(sh.img, img, (20, 58 - 2 - 21), (snap(sx), snap(sy) - 21), math.radians(row[14]))
            return
        blit(sh.img, img, snap(sx) - 20, snap(sy) + 2 - 58)
        if through:                                              # ElectrocutedLayer: their bones, then arcs round them
            bones = sheet(BOSS_HOME + "Electrocuted_Bones")
            blit(sh.img, ImageOps.mirror(bones) if face < 0 else bones, snap(sx) - 20, snap(sy) + 2 - 58)
        elif stun > 0:
            arcs, f = sheet(BOSS_HOME + "Electrocuted_Arcs"), stun // 3 % 6
            blit(sh.img, cached(("arcs", f), lambda: arcs.crop((0, f * 66, 48, f * 66 + 64))), snap(sx) - 24, snap(sy) - 21 - 32, alpha=max(0.25, min(1.0, (EL["Ticks"] - stun) / 14)))
        if brisa:
            brisa(sh, sx, sy, face, frame, light)
        if shooting:
            cx, cy = sx, sy - 24
            tx, ty = sh.at(ax, ay)
            a = math.atan2(ty - cy, tx - cx)
            left = math.cos(a) < 0
            kick = 3 if since < 3 else 0
            gun = cached(("gun", light, left), lambda: ImageOps.flip(lit(vanilla("Item_533"), light)) if left else lit(vanilla("Item_533"), light))
            turned(sh.img, gun, (14 + kick, gun.height // 2), (cx + math.cos(a) * 2, cy + math.sin(a) * 2), a)
            if since < 2:
                add(sh.img, halo(56, 56, (255, 190, 90)), (cx + math.cos(a) * 44 - 28, cy + math.sin(a) * 44 - 28), 0.8)


def turned(img, src, pivot, at, a, scale=(1.0, 1.0)):
    """`src` with its `pivot` on `at`, turned by `a` (SpriteBatch.Draw with a rotation: point sampled)."""
    c, s = math.cos(a), math.sin(a)
    w, h = src.width * scale[0], src.height * scale[1]
    px, py = pivot[0] * scale[0], pivot[1] * scale[1]
    xs = [(-px) * c - (-py) * s, (w - px) * c - (-py) * s, (-px) * c - (h - py) * s, (w - px) * c - (h - py) * s]
    ys = [(-px) * s + (-py) * c, (w - px) * s + (-py) * c, (-px) * s + (h - py) * c, (w - px) * s + (h - py) * c]
    x0, y0 = math.floor(min(xs) + at[0]), math.floor(min(ys) + at[1])
    n, m = math.ceil(max(xs) - min(xs)) + 2, math.ceil(max(ys) - min(ys)) + 2
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(img.width, x0 + n), min(img.height, y0 + m)
    if x0c >= x1c or y0c >= y1c:
        return
    dx, dy = x0c + 0.5 - at[0], y0c + 0.5 - at[1]
    data = (c / scale[0], s / scale[0], (dx * c + dy * s) / scale[0] + pivot[0] - (c + s) * 0.5 / scale[0],
            -s / scale[1], c / scale[1], (-dx * s + dy * c) / scale[1] + pivot[1] - (c - s) * 0.5 / scale[1])
    out = src.transform((x1c - x0c, y1c - y0c), Image.AFFINE, data, Image.NEAREST)
    img.alpha_composite(out, (x0c, y0c))


# ================================================================================================
# the Salamancer
# ================================================================================================
PLANES = {"Far": "_Far", "Body": "", "Near": "_Near", "Glow": "_Glow", "Hot": "_Hot", "Plate": "_Plates", "Jaw": "_Jaw"}
PLATES = int(S["Plates"])


def plane(img, name, frame, x, y, flip, light=None, sunk=0, whole=True, k=1.0, extra=0.0, tint=(120, 230, 0), plate=None):
    """DepthLayers.DrawParts: a few boxes a frame (or DrawFrame: one of her plates)."""
    if plate is not None:
        rows = [("PlateParts", frame * PLATES + plate)]
    elif name + "At" in ST:
        at = ST[name + "At"]
        rows = [(name + "Parts", j) for j in range(at[frame], at[frame + 1])]
    else:
        rows = [(name + "Frames", frame)]
    for table, row in rows:
        page, px, py, w, h, ox, oy = ST[table][row * 7:row * 7 + 7]
        high = h if whole else min(h, oy + 2 - sunk)
        if w <= 0 or high <= 0:
            continue

        def make():
            im = sheet(BOSS + PLANES[name] + ("_Page%d" % page if page else "")).crop((px, py, px + w, py + high))
            im = lit(im, light) if light else im
            return ImageOps.mirror(im) if flip else im
        im = cached(("plane", table, row, high, flip, light), make)
        left = x - (w - ox) if flip else x - ox
        if extra:
            glow = cached(("air", table, row, high, flip, tint), lambda: ImageChops.multiply(Image.composite(im.convert("RGB"), Image.new("RGB", im.size), im.getchannel("A")), Image.new("RGB", im.size, tint)))
            add(img, glow, (left, y + sunk - oy), extra)
        else:
            blit(img, im, left, y + sunk - oy, alpha=k)


def beam(sh, x, y, wx, wy, reach, wide, clock):
    """AtomicBreath.DrawBeam."""
    a, f = math.atan2(wy, wx), clock // 2 % 8
    sx, sy = sh.at(x, y)
    n = int(reach) + 6

    def strip():
        src = sheet(SHOTS + "AtomicBreath").crop((0, f * 78, 64, f * 78 + 76))
        im = Image.new("RGBA", (30 * 64, 76))
        for k in range(30):
            im.paste(src, (k * 64, 0))
        return im
    long = cached(("beam", f), strip)
    air = halo(256, 48, (60, 214, 20))
    layer = Image.new("RGBA", (256, 48))
    layer.paste(air, (0, 0))
    layer.putalpha(255)
    glow = Image.new("RGBA", sh.img.size, (0, 0, 0, 255))
    turned(glow, layer, (128, 24), (sx + wx * reach / 2, sy + wy * reach / 2), a, ((reach + 240) / 256, 330 * wide / 48))
    sh.img.paste(ImageChops.add(sh.img.convert("RGB"), glow.convert("RGB").point(lambda v: int(v * 0.30))), (0, 0))
    turned(sh.img, long.crop((0, 0, min(n, long.width), 76)), (0, 38), (sx, sy), a, (1.0, wide))
    for name, frames, ex, ey, size in (("_Muzzle", 4, sx, sy, 1.0), ("_Burst", 5, sx + wx * reach, sy + wy * reach, 1.0)):
        t = sheet(SHOTS + "AtomicBreath" + name)
        h = t.height // frames
        k = clock // 3 % frames
        src = cached(("blaze", name, k), lambda: t.crop((0, k * h, t.width, k * h + h - 2)))
        turned(sh.img, src, (src.width / 2, src.height / 2), (ex, ey), 0.0, (size * wide, size * wide))


def boss_lights(n):
    if n["hidden"] or n["phase"] == "Dive" and n["a"][2] == 3:
        out = []
    else:
        heat = max(0.6 if n["melt"] else 0.35, 0.3 + 0.8 * n["burn"] / PLATES)
        out = [(n["x"], n["y"] - 110, 0.72 * heat), (n["x"] - n["d"] * 90, n["y"] - 50, 0.36 * heat)]
    line = n["beam"] if n["fire"] >= 0 else n.get("cry")
    if line:
        out += [(line[0] + line[2] * d, line[1] + line[3] * d, 0.95) for d in range(0, int(line[4]), 56)]
    if "bubble" in n:
        out.append((n["bubble"][0], n["bubble"][1] - 20, n["bubble"][2]))
    return out


LASTS = {"foot": 28, "landing": 40, "crack": 130, "roar": 20}


def marks(sh, front):
    """Salamancer.DrawMarks: the dust, the waves of a roar (over her), the cracked floor (under her)."""
    for kind, x, y, way, age in getattr(sh, "left", ()):
        if (kind != "crack") != front:
            continue
        px, py = sh.at(x, y)
        if kind == "crack":
            t = sheet(SHOTS + "FloorCrack")
            f = min(4, age // 22)
            blit(sh.img, cached(("crack", f), lambda: t.crop((0, f * 20, t.width, f * 20 + 18))), snap(px - t.width / 2), snap(py) - 2, alpha=min(1.0, (130 - age) / 30))
        elif kind == "roar":
            t, f = sheet(SHOTS + "RoarWave"), min(4, age // 4)
            im = cached(("roar", f, way), lambda: ImageOps.mirror(t.crop((0, f * 158, t.width, f * 158 + 156))) if way > 0 else t.crop((0, f * 158, t.width, f * 158 + 156)))
            px += way * age * 4
            blit(sh.img, im, snap(px if way > 0 else px - t.width), snap(py) - 78, alpha=min(1.0, (24 - age) / 12))
        else:
            t = sheet(SHOTS + ("GroundPuff" if kind == "landing" else "GroundPuffSmall"))
            high = t.height // 8
            f = min(7, age * 8 // (LASTS[kind] + 1))
            light = tuple(v // 12 * 12 + 8 for v in sh.lift(sh.colour(x, y - 16), 0.12))
            blit(sh.img, cached(("puff", kind, f, light), lambda: lit(t.crop((0, f * high, t.width, f * high + high - 2)), light)), snap(px - t.width / 2), snap(py) + 2 - (high - 2))


def dots(sh, x, y, wx, wy, reach, k, thick, every=36, size=18):
    """Salamancer.Dots: a line that runs the way it will go."""
    d = ImageDraw.Draw(sh.img, "RGBA")
    q = 30 + sh.clock * 5 % every
    while q < reach:
        cx, cy = sh.at(x + wx * q, y + wy * q)
        d.line((cx - wx * size / 2, cy - wy * size / 2, cx + wx * size / 2, cy + wy * size / 2), fill=(178, 240, 0, int(255 * k)), width=thick)
        q += every


def plate_at(n, k):
    """Salamancer.PlateAt: the middle of one of her plates."""
    page, px, py, w, h, ox, oy = ST["PlateParts"][(n["f"] * PLATES + k) * 7:(n["f"] * PLATES + k) * 7 + 7]
    if w <= 0:
        return n["x"] - n["d"] * 60, n["y"] - 90
    return n["x"] + (w / 2 - ox) * (1 if n["d"] < 0 else -1), n["y"] + h / 2 - oy


def draw_plates(sh, n, x, y, flip, sunk, whole):
    """Salamancer.DrawPlates: each over her as it burns; its light on the air; the newest flashes."""
    for k in range(PLATES):
        a = max(0.0, min(1.0, n["burn"] - k))
        if a <= 0:
            break
        plane(sh.img, "Plate", n["f"], x, y, flip, None, sunk, whole, k=round(a, 1), plate=k)
        since = sh.clock - getattr(sh, "caught", {}).get(k, -99)
        if since < 14:
            plane(sh.img, "Plate", n["f"], x, y, flip, None, sunk, whole, extra=0.9 * (1 - since / 14), tint=(200, 255, 120), plate=k)
        if not sunk:
            w, h = ST["PlateParts"][(n["f"] * PLATES + k) * 7 + 3:(n["f"] * PLATES + k) * 7 + 5]
            if w > 0:
                size = (max(w, h) + 46) // 8 * 8
                px, py = sh.at(*plate_at(n, k))
                add(sh.img, halo(size, size, (80, 210, 10)), (px - size / 2, py - size / 2), 0.20 * a)


def light_of(path, box=None, k=1.0):
    """A sheet (or a part of it) as light to be added: black where it has nothing."""
    def make():
        im = sheet(path).crop(box) if box else sheet(path)
        return Image.composite(im.convert("RGB"), Image.new("RGB", im.size), im.getchannel("A"))
    return cached(("light", path, box), make)


def draw_shield(sh, n):
    """Salamancer.DrawShield."""
    if n["shield"] <= 0 or n["phase"] == "Dive" and n["a"][2] == 3:
        return
    up = getattr(sh, "shell", 0)
    hit = max(0.0, 1 - (sh.clock - getattr(sh, "rung", -99)) / 10)
    come, full = min(1.0, up / 16), min(1.0, n["shield"] / (n["m"] * S["ShieldShare"]))
    shell = light_of(BOSS_HOME + "ShieldShell")
    x, y = sh.at(n["x"] + n["d"] * 14, n["y"] - 112)
    x, y = round(x) - shell.width // 2, round(y) - shell.height // 2
    add(sh.img, shell, (x, y), min(1.0, come * (0.38 + 0.34 * full + 0.08 * math.sin(sh.clock / 20)) + 0.5 * hit))
    a = int(sh.clock / 60 * 150) % (shell.width + 220) - 34
    a, b = max(0, min(shell.width, a)), max(0, min(shell.width, a + 34))
    if b > a:
        add(sh.img, shell.crop((a, 0, b, shell.height)), (x + a, y), 0.7 * come)


def leap_warning(sh, n, soon, follows):
    """Salamancer.DrawLeapWarning: dots up the way her jaws will go, two rows of teeth that close on where they will be (on her target, while she makes up her mind)."""
    fx, fy = sh.at(*grip_of(n))
    tx, ty = sh.at(*(sh.prey if follows and getattr(sh, "prey", None) else n["there"]))
    d, run, k = ImageDraw.Draw(sh.img, "RGBA"), sh.clock % 12 / 12, 0.20 + 0.55 * soon
    for q in range(11):
        p = (q + run) / 11 * 0.92
        down = (1 - p) ** 2
        cx, cy, wx, wy = fx + (tx - fx) * p, ty + (fy - ty) * down, tx - fx, 2 * (1 - p) * (ty - fy)
        ln = math.hypot(wx, wy) or 1
        d.line((cx - wx / ln * 8, cy - wy / ln * 8, cx + wx / ln * 8, cy + wy / ln * 8), fill=(178, 240, 0, int(255 * k * (0.4 + 0.6 * p))), width=6)
    tx, ty, gap = snap(tx), snap(ty), int(34 + (13 - 34) * soon * soon) * 2
    for side in (-1, 1):
        for q in range(-2, 3):
            x, y, big = tx + q * 18, ty + side * (gap - abs(q) * 4), 1 if q == 0 else 0
            for row in range(4 + big):
                wide, at = max(2, 10 + big * 2 - row * 3 // 2 * 2), y - side * row * 4
                top = at if side < 0 else at - 4
                d.rectangle((x - wide // 2, top, x - wide // 2 + wide - 1, top + 3), fill=(178, 240, 0, int(255 * k)))


def draw_boss(sh, n, t):
    phase, step, timer = n["phase"], n["a"][2], int(n["a"][1])
    since = int(n["a"][1] - n["a"][3])
    if n["hidden"] or phase == "Dive" and step == 3:
        marks(sh, False)
        marks(sh, True)
        return
    x, y = sh.at(n["x"], n["y"])
    x, y, flip = round(x), round(y), n["d"] > 0
    if n["dark"] > 0.01:                                         # the hall goes dark, not her nor anybody in it
        k = 1 - round(n["dark"] / 0.06) * 0.06                    # in steps: a GIF pays for every pixel that changes
        r_, g_, b_, a_ = sh.img.split()
        sh.img.paste(Image.merge("RGBA", (r_.point(lambda v: int(v * k + 2 * (1 - k))), g_.point(lambda v: int(v * k + 12 * (1 - k))), b_.point(lambda v: int(v * k + 4 * (1 - k))), a_)), (0, 0))
    marks(sh, False)
    behind = getattr(sh, "behind", None)
    if behind and phase == "Critical":
        behind(sh, n)
    if phase == "Dive" and step == 4:
        mark = sheet(SHOTS + "LandingMark").crop((0, t // 5 % 4 * 20, sheet(SHOTS + "LandingMark").width, t // 5 % 4 * 20 + 18))
        w = int(mark.width * 1.9)
        mx, my = sh.at(n["leap"], sh.floor - 2)
        blit(sh.img, mark.resize((w, 18), Image.NEAREST), snap(mx - w / 2), snap(my - 9))
    if phase == "Sweep" and S["FanTick"] - S["FanWarn"] <= timer < S["FanTick"] + 4:
        k = max(0.0, min(1.0, (timer - S["FanTick"] + S["FanWarn"]) / S["FanWarn"]))
        for q in range(int(S["FanShots"])):                      # Salamancer.FanLine
            a = math.radians((S["FanHigh"] if n["high"] else S["FanLow"]) + q * S["FanStep"])
            wx, wy = n["d"] * math.cos(a), -math.sin(a)
            dots(sh, n["x"] + wx * S["FanFrom"], n["y"] - S["FanUp"] + wy * S["FanFrom"], wx, wy, 90 + 260 * k, 0.55 * k, 4, 30, 14)
    if phase == "Bite" and step == 0 and n.get("aimed") == 3:
        leap_warning(sh, n, min(1.0, since / S["CoilTicks"]), since < S["CoilTicks"] - S["AimLock"])
    elif phase == "Bite" and step == 0:
        k = min(1.0, since / S["CoilTicks"])
        dots(sh, n["x"] + n["d"] * 60, sh.floor - 4, n["d"], 0.0, 330 * min(1.0, k * 1.6), 0.20 + 0.5 * k, 6, 34, 20)
    charge = timer if phase == "Breath" and timer < S["ChargeTicks"] else -1
    if charge >= 0:
        stands = charge >= S["ChargeTicks"] - S["SlowLead"] - 4      # the line runs the whole sweep once, then stands where the beam begins
        bx, by, wx, wy, reach = n["beam"] if stands else n["aim"]
        dots(sh, bx, by, wx, wy, reach, 0.85 if stands else min(1.0, charge / 8) * 0.38, 6 if stands else 4)
    shut_ = phase == "Dying" and timer >= S["MeltTick"] or phase == "Leave" or phase == "Dive" and step == 2
    trail = [] if shut_ else getattr(sh, "eyes", [])               # the line her eye leaves, under her
    d = ImageDraw.Draw(sh.img, "RGBA")
    for k in range(len(trail) - 1, 0, -1):
        (ax, ay), (bx, by) = trail[k], trail[k - 1]
        if 2.5 <= math.hypot(ax - bx, ay - by) <= 90:
            fade = 1 - k / 9
            d.line((*sh.at(ax, ay), *sh.at(bx, by)), fill=(150, 240, 0, int(255 * 0.75 * fade)), width=max(2, int(2 + 4 * fade)))
    if phase == "Dive" and step in (1, 4) and n["vy"] > 4 or phase == "Bite" and step == 1:
        for k in (3, 2, 1):
            plane(sh.img, "Glow", n["f"], round(x - n["vx"] * k * 1.6), round(y - n["vy"] * k * 1.6), flip, extra=0.42 - 0.10 * k, tint=(110, 220, 20))
    light = tuple(v // 6 * 6 + 5 for v in sh.lift(sh.colour(n["x"], n["y"] - 80), 0.28))
    cut = phase == "Dive" and step == 2
    sunk = min(40, since * 40 // int(S["SwimTicks"])) if cut else 0
    plane(sh.img, "Far", n["f"], x, y, flip, tuple(int(v * 0.88) for v in light), sunk, not cut)
    plane(sh.img, "Body", n["f"], x, y, flip, light, sunk, not cut)
    plane(sh.img, "Near", n["f"], x, y, flip, light, sunk, not cut)
    beat = 0.86 + 0.14 * math.sin(t / 60 * (7 if n["melt"] else 2.6))
    out = 1.0
    if phase == "Critical":                                      # CriticalGlow
        out = 1 - timer / 14 if timer < 14 else max(0.06, min(1.0, (timer - 40) / 90))
    plane(sh.img, "Glow", n["f"], x, y, flip, None, sunk, not cut, k=round(beat * out, 2))
    heat = 0.0 if phase == "Dying" else max(0.55 if n["melt"] and phase != "Critical" else 0.0, n["burn"] / PLATES)
    if heat > 0:
        plane(sh.img, "Hot", n["f"], x, y, flip, None, sunk, not cut, k=round(heat * (0.80 + 0.20 * beat), 2))
    draw_plates(sh, n, x, y, flip, sunk, not cut)
    if n["grab"]:                                                # BossNPC.GrabSheen
        k = 0.26 + 0.10 * math.sin(t * 0.22)
        for name in ("Far", "Body", "Near"):
            plane(sh.img, name, n["f"], x, y, flip, extra=round(k, 2), tint=(255, 236, 190))
    if not shut_:                                                # her eye's own light
        size = int((78 if n["melt"] or phase == "Breath" else 54) * beat * out * (1 + 0.9 * since / S["CoilTicks"] if phase == "Bite" and step == 0 else 1)) // 4 * 4
        if size > 4:
            ex, ey = sh.at(*n["eye"])
            add(sh.img, halo(size, size, (130, 230, 0)), (ex - size / 2, ey - size / 2), 0.42)
    draw_shield(sh, n)
    marks(sh, True)
    front = getattr(sh, "front", None)
    if front and phase == "Critical":
        front(sh, n)
    if charge >= 0:
        k = charge / S["ChargeTicks"]
        size = int((0.35 + 0.85 * k * k) * 210)
        mx, my = sh.at(*n["mouth"])
        add(sh.img, halo(size, size, (118, 228, 0)), (mx - size / 2, my - size / 2), 0.80 * k)
    if "cry" in n:
        cx, cy, wx, wy, reach, clock = n["cry"]
        beam(sh, cx, cy, wx, wy, reach, min(1.0, min((clock + 1) / 8, (S["CryTicks"] - clock) / 12)), clock)


def draw_jaw(sh, n):
    """SalamancerJawLayer: over whoever is between her teeth."""
    x, y = sh.at(n["x"], n["y"])
    plane(sh.img, "Jaw", n["f"], round(x), round(y), n["d"] > 0, tuple(v // 6 * 6 + 5 for v in sh.lift(sh.colour(n["x"], n["y"] - 80), 0.28)))


def strip_at(sh, name, frame, high, x, y, scale=(1.0, 1.0), a=None, flip=False, foot=False, k=1.0):
    """A frame of one of its shots: its middle (or its foot) on a point of the world."""
    t = sheet(SHOTS + name)
    src = cached(("shot", name, frame, flip), lambda: ImageOps.mirror(t.crop((0, frame * (high + 2), t.width, frame * (high + 2) + high))) if flip else t.crop((0, frame * (high + 2), t.width, frame * (high + 2) + high)))
    px, py = sh.at(x, y)
    if k < 1:
        src = faded(src, k)
    if a is not None:
        turned(sh.img, src, (src.width / 2, src.height / 2), (px, py), a, scale)
        return
    w, h = max(1, int(src.width * scale[0])), max(1, int(src.height * scale[1]))
    if (w, h) != src.size:
        src = src.resize((w, h), Image.NEAREST)
    blit(sh.img, src, snap(px - w / 2), snap(py - (h if foot else h / 2)))


C = consts(SHOTS + "SalamancerShots.cs")


def high_of(name, frames):
    return sheet(SHOTS + name).height // frames - 2


def draw_shot(sh, q, t, boss):
    k, x, y, left = q["k"], q["x"], q["y"], q["left"]
    if k == "SludgeGlob":
        strip_at(sh, k, q["f"], high_of(k, 4), x, y, a=math.atan2(q["vy"], q["vx"]) + math.pi)
    elif k == "SludgePuddle":
        strip_at(sh, k, q["f"], 14, x, y + q["h"] / 2 + 2, scale=(min(1.0, (270 - left) / 8), 1.0), foot=True, k=min(1.0, left / 40))
    elif k == "Fallout":
        strip_at(sh, k, q["f"], 44, x, y + q["h"] / 2 + 4, scale=(1.0, max(0.05, min(1.0, min((150 - left) / 10, left / 20)))), foot=True)
    elif k == "FissionOrb":
        strip_at(sh, k, q["f"], high_of(k, 6), x, y)
    elif k == "BloomOrb":
        age = int(C["Life"]) - left
        hangs = C["Out"] <= age < C["Out"] + C["Hang"]
        if hangs:
            p = (age - C["Out"]) / C["Hang"]
            size = int(34 + 40 * p) // 4 * 4
            px, py = sh.at(x, y)
            add(sh.img, halo(size, size, (120, 230, 10)), (px - size / 2, py - size / 2), 0.65 * p)
        strip_at(sh, "FissionOrb", age // 4 % 6, high_of("FissionOrb", 6), x + (2 if hangs and age // 2 % 2 else 0), y)
    elif k == "PlateShard":
        way = round(math.atan2(q["vy"], q["vx"]) / math.tau * 24) % 24
        px, py = sh.at(x, y)
        tail = light_of(SHOTS + "PlateShard", (0, way * 46, 44, way * 46 + 44))
        dim = cached(("shard", way), lambda: ImageChops.multiply(tail, Image.new("RGB", tail.size, (70, 170, 10))))
        for m in (5, 4, 3, 2, 1):
            add(sh.img, dim, (px - q["vx"] * m - 22, py - q["vy"] * m - 22), 0.55 * (1 - m / 6))
        blit(sh.img, cached(("shard0", way), lambda: sheet(SHOTS + "PlateShard").crop((0, way * 46, 44, way * 46 + 44))), round(px) - 22, round(py) - 22)
    elif k == "CeilingChunk":
        strip_at(sh, k, max(0, min(2, int(q["a"][1]))), high_of(k, 3), x + ((1 if q["a"][0] % 4 < 2 else -1) if q["a"][0] > 0 else 0), y, a=q["r"])
    elif k == "AtomicBreath" and boss and boss["fire"] >= 0:
        bx, by, wx, wy, reach = boss["beam"]
        beam(sh, bx, by, wx, wy, reach, min(1.0, (boss["fire"] + 1) / 6), boss["fire"])
    elif k == "Bullet":
        px, py = sh.at(x, y)
        a = math.atan2(q["vy"], q["vx"])
        src = vanilla("Projectile_242")
        turned(sh.img, src, (src.width / 2, src.height / 2), (px, py), a + math.pi / 2)
    elif k == "CorrosiveSpit":
        t2 = sheet(NPCS + "CorrosiveSpit")
        src = t2.crop((0, q["f"] * 14, t2.width, q["f"] * 14 + 12))
        turned(sh.img, src, (7, 6), sh.at(x, y), q["r"])


LIGHTS = {"PlateShard": 0.62, "BloomOrb": 0.55, "SludgeGlob": 0.55, "SludgePuddle": 0.30, "Fallout": 0.55, "FissionOrb": 0.55, "StompWave": 0.55, "CorrosiveSpit": 0.36}


def shot_lights(row):
    return [(q["x"], q["y"], LIGHTS[q["k"]]) for q in row["q"] if q["k"] in LIGHTS]


def splash(sh, x, y, n):
    for _ in range(n):
        sh.motes.append([x + sh.rng.uniform(-70, 70), y, sh.rng.uniform(-3, 3), sh.rng.uniform(-9, -2), 40, 40, "splash", 0, 1.6, 0.3])
        sh.mote(x + sh.rng.uniform(-80, 80), y, sh.rng.uniform(-2, 2), sh.rng.uniform(-5, -1))


def gather(sh, x, y, r):
    for _ in range(2):
        a, k = sh.rng.uniform(0, math.tau), sh.rng.uniform(0.6, 1.0)
        dx, dy = math.cos(a) * r * k, math.sin(a) * r * k
        sh.mote(x + dx, y + dy, -dx * 0.05, -dy * 0.05, 22)


def leave(sh, kind, x, y, way):
    sh.left = (getattr(sh, "left", []) + [[kind, x, y, way, 1]])[-10:]


def grit(sh, x, y, half, count, speed):
    for _ in range(count):
        sh.dust(82, x + sh.rng.uniform(-half, half), y - 5, sh.rng.uniform(-speed, speed), -sh.rng.uniform(0.5, 1) * speed, sh.rng.uniform(0.9, 1.4))


def roars(sh, n, t, strength):
    if t == S["RoarOut"]:
        sh.shake = max(sh.shake, strength)
    if S["RoarOut"] <= t < S["RoarOut"] + 46:
        sh.shake = max(sh.shake, strength * 0.35)
        if (t - S["RoarOut"]) % 9 == 0:
            leave(sh, "roar", *n["mouth"], n["d"])
            grit(sh, n["x"] + n["d"] * 60, n["y"], 90, 3, 2.4)


def grip_of(n):
    """The end of her jaws in this frame."""
    return n["x"] + ST["GripX"][n["f"]] * (1 if n["d"] < 0 else -1), n["y"] + ST["GripY"][n["f"]]


def moments(sh, n, was, row):
    """Salamancer.UpdateVisuals: the sparks and shakes of each tick; on a tick time holds still for her, nothing."""
    phase, t, step, d, x, y, rng = n["phase"], int(n["a"][1]), n["a"][2], n["d"], n["x"], n["y"], sh.rng
    since = int(n["a"][1] - n["a"][3])
    held = was is not None and was["phase"] == phase and was["a"][1] == n["a"][1]
    if held:
        return
    sh.left = [[k, a, b, w, age + 1] for k, a, b, w, age in getattr(sh, "left", ()) if age + 1 <= LASTS[k]]
    sh.eyes = ([tuple(n["eye"])] + getattr(sh, "eyes", []))[:9]
    sh.shell = getattr(sh, "shell", 0) + 1 if n["shield"] > 0 else 0
    if was and n["shield"] < was["shield"]:
        sh.rung = sh.clock
        if n["shield"] <= 0:
            for _ in range(60):
                a = rng.uniform(0, math.tau)
                sh.mote(x + math.cos(a) * 160, y - 112 + math.sin(a) * 118, math.cos(a) * rng.uniform(1, 5), math.sin(a) * rng.uniform(1, 5))
    if was and phase in ("Walk", "Sweep", "Bite", "Burp", "Dive", "Critical") and int(n["burn"]) >= int(was["burn"]) and math.ceil(n["burn"]) > math.ceil(was["burn"]) and n["burn"] > 0:
        k = min(PLATES - 1, math.ceil(n["burn"]) - 1)              # PlateMoment
        sh.caught = {**getattr(sh, "caught", {}), k: sh.clock}
        sh.burst(*plate_at(n, k), 3 + k // 4, 2.4, 5)
        if phase == "Critical":
            sh.shake = max(sh.shake, 2 + 6 * t / S["CriticalTicks"])
        elif k == PLATES - 1:
            sh.shake = max(sh.shake, 5)
            for q in range(PLATES):
                sh.burst(*plate_at(n, q), 3, 4.5, 6)
    part = n["f"] - int(S["Sweep"])
    new = was is None or was["f"] != n["f"]
    if n["melt"] and not n["hidden"] and rng.random() < 0.33:
        sh.mote(x - d * rng.uniform(0, 110), y - rng.uniform(60, 160), 0, -rng.uniform(0.8, 2))
    if phase == "Intro":
        gx, gy = sh.p.col(75) * 16 + 16, sh.p.ay * 16 + 80 * 16 + 122
        if t in (int(S["IntroCrack"]), int(S["IntroCrack2"])):
            sh.shake = max(sh.shake, 4 if t == S["IntroCrack"] else 7)
            shards(sh, gx, gy, 10)
        if t == S["IntroBreak"]:
            sh.shake = 11
            shards(sh, gx, gy, 70)
            splash(sh, x, y - 10, 60)
            sh.burst(gx, gy, 50, 8, 60)
            leave(sh, "landing", x, y, d)
            leave(sh, "crack", x, y, d)
        roars(sh, n, t - int(S["IntroRoar"]), 9)
    elif phase == "Walk":
        before = was["a"][2] if was and was["phase"] == "Walk" else 0
        if step != before:
            side = (int(max(step, before + 1)) - 1) % 2
            fx = x + d * (46 if side == 0 else 34)
            sh.shake = max(sh.shake, 4 if n["melt"] else 3.4)
            leave(sh, "foot", fx, y, d)
            grit(sh, fx, y, 30, 6, 3)
    elif phase == "Sweep" and new:
        reach = {5: 132, 6: 188}.get(part)
        if reach:
            sh.shake = max(sh.shake, 7 if part == 6 else 4)
            grit(sh, x + d * reach / 2, y, reach / 2, 18 if part == 6 else 8, 5)
            if part == 6:
                leave(sh, "foot", x + d * 150, y, d)
    elif phase == "Bite":
        gx, gy = grip_of(n)
        leaps = n.get("aimed") == 3                             # 0.79.0: somebody up on a catwalk
        if leaps and step in (2, 5) and n["thud"] == 1:
            sh.shake = max(sh.shake, 12)
            leave(sh, "crack", x, y, d)
            leave(sh, "landing", x, y, d)
            grit(sh, x, y, 100, 22, 5.5)
        if since == 1 and step == 1:
            leave(sh, "landing", x if leaps else x - d * 40, sh.floor if leaps else y, d)
            sh.shake = max(sh.shake, 9 if leaps else 6)
            if leaps:
                grit(sh, x, sh.floor, 80, 18, 5)
        if step == 1 and since % 3 == 0 and not leaps:
            grit(sh, x, y, 40, 5, 4)
        if step == 2 and since == 1 or step == 3 and since % 9 == 1:
            sh.shake = max(sh.shake, 9 if step == 2 else 5)
            for _ in range(16 if step == 2 else 6):
                sh.dust(5, gx + rng.uniform(-12, 12), gy + rng.uniform(-12, 12), rng.uniform(-4, 4), rng.uniform(-4, 3) - 1, rng.uniform(1, 1.6), 30, 0.2)
        if step == 4 and since == S["ThrowAt"]:
            sh.shake = max(sh.shake, 5)
        if step == 5 and since == 1 and not leaps:
            leave(sh, "foot", x + d * 60, y, d)
            sh.shake = max(sh.shake, 4)
    elif phase == "Burp":
        if t < S["BurpOpen"]:
            gather(sh, x + (n["mouth"][0] - x) * 0.6, n["mouth"][1] + 34, 60 + t)
        elif t == S["BurpOpen"]:
            sh.burst(*n["mouth"], 14, 3)
            sh.shake = max(sh.shake, 4)
    elif phase == "Breath":
        fire = t - int(S["ChargeTicks"])
        if fire < 0:
            for _ in range(1 if t < S["ChargeTicks"] - S["SlowLead"] else 3):
                gather(sh, *n["mouth"], 90 + 90 * t / S["ChargeTicks"])
        elif fire == 0:
            sh.shake = 14
            sh.flash = 9
            leave(sh, "landing", x - d * 20, y, d)
            leave(sh, "roar", *n["mouth"], d)
            grit(sh, x, y, 90, 16, 5)
        elif n["fire"] >= 0:
            if fire % 12 == 0:
                sh.shake = max(sh.shake, 4.5)
            bx, by, wx, wy, reach = n["beam"]
            for _ in range(6):
                sh.mote(bx + wx * reach + rng.uniform(-26, 26), by + wy * reach + rng.uniform(-26, 26), -wx * rng.uniform(1, 5) + rng.uniform(-4, 4), -wy * rng.uniform(1, 5) + rng.uniform(-4, 4))
            k = rng.uniform(0, reach)
            sh.mote(bx + wx * k + rng.uniform(-24, 24), by + wy * k + rng.uniform(-24, 24), wx * 3, wy * 3)
        elif fire % 3 == 0:
            sh.dust(31, n["mouth"][0] + rng.uniform(-8, 8), n["mouth"][1], d * rng.uniform(0.3, 1.2), -rng.uniform(0.8, 2), 1.6, 40, -0.01)
    elif phase == "Dive":
        dive = True
        if since == 1 and step in (1, 4):
            if step == 4:
                splash(sh, x, y, 46)
            else:
                leave(sh, "landing", x, y, d)
                grit(sh, x, y, 70, 14, 4)
            sh.shake = max(sh.shake, 6)
        elif since == 1 and step == (5 if dive else 2):
            sh.shake = 15
            leave(sh, "crack", x, y, d)
            leave(sh, "landing", x, y, d)
            grit(sh, x, y, 110, 30, 6.5)
        elif since == 1 and dive and step == 2:
            splash(sh, x, y, 40)
            sh.shake = 4
        if "bubble" in n:
            bx, by, near = n["bubble"]
            for _ in range(1 + int(near * 5)):
                sh.motes.append([bx + rng.uniform(-80, 80), by, rng.uniform(-0.6, 0.6), -rng.uniform(1, 3 + near * 5), 30, 30, "splash", 0, 1.5, 0.3])
    elif phase == "Shout":
        roars(sh, n, t, 8)
        f = t - int(S["ShoutWarn"])
        if f < 0:
            gather(sh, x, y - 122, 170)
        elif f < S["ShoutParts"] * S["ShoutPart"]:
            if f % int(S["ShoutPart"]) == 0:
                sh.burst(x, y - 122, 24, 8)
                sh.shake = max(sh.shake, 6)
            if f % 9 == 0:
                leave(sh, "roar", *n["mouth"], d)
                sh.shake = max(sh.shake, 2.4)
    elif phase == "Shift":
        roars(sh, n, t - int(S["StaggerTicks"]), 9)
        if t > S["StaggerTicks"]:
            sh.burst(x - d * 40, y - 100, 2, 6, 50)
    elif phase == "Dying":
        if t in (2, 34, 60):
            sh.burst(x, y - 80, 16, 5, 40)
        if t == 70:
            sh.shake = 8
            leave(sh, "landing", x, y, d)
            grit(sh, x, y, 80, 14, 4)
        if t == S["CryTick"]:
            sh.shake = 9
        if S["MeltTick"] < t < S["MeltTick"] + 70 and t % 3 == 0:
            sh.burst(x + rng.uniform(-90, 90), y - rng.uniform(0, 60), 3, 1.6)
        if "cry" in n:
            bx, by, wx, wy, reach, _ = n["cry"]
            sh.burst(bx + wx * reach, by + wy * reach, 4, 5, 14)
            sh.shake = max(sh.shake, 2.5)


def shards(sh, x, y, count):
    for _ in range(count):
        a, r = sh.rng.uniform(0, math.tau), sh.rng.uniform(1, 6)
        sh.dust(13, x + sh.rng.uniform(-62, 62), y + sh.rng.uniform(-80, 80), math.cos(a) * r, math.sin(a) * r - 1.5, sh.rng.uniform(1, 1.6), 44, 0.2)


def events(sh, row, old):
    """What shots do as they go: motes on the globs, dust under a ceiling piece, what a gone one leaves."""
    rng = sh.rng
    now = {(q["i"], q["k"]) for q in row["q"]}
    for q in row["q"]:
        if q["k"] in ("SludgeGlob", "CorrosiveSpit") and rng.random() < 0.33:
            sh.mote(q["x"] + rng.uniform(-6, 6), q["y"] + rng.uniform(-6, 6), q["vx"] * 0.2, q["vy"] * 0.2)
        elif q["k"] == "CeilingChunk" and q["a"][0] > 0 and rng.random() < 0.5:
            sh.dust(1, q["x"] + rng.uniform(-16, 16), q["y"] - 14, rng.uniform(-0.4, 0.4), rng.uniform(1.5, 4), 1.0, 40, 0.1)
    for q in (old["q"] if old else ()):
        if (q["i"], q["k"]) in now:
            continue
        if q["k"] in ("SludgeGlob", "CorrosiveSpit"):
            sh.burst(q["x"], q["y"], 9 if q["k"] == "SludgeGlob" else 7, 3)
        elif q["k"] in ("FissionOrb", "BloomOrb", "PlateShard"):
            sh.burst(q["x"], q["y"], 5, 2.6)
        elif q["k"] == "CeilingChunk":
            for _ in range(14):
                sh.dust(1, q["x"] + rng.uniform(-13, 13), q["y"] + rng.uniform(-10, 13), rng.uniform(-3, 3), rng.uniform(-3.5, 0), 1.2)
        elif q["k"] == "Bullet":
            for _ in range(2):
                sh.dust(6, q["x"], q["y"], rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), 0.8, 12, 0)


def save(frames, name, args, focus=(200, 60, 900, 480), cells=20, across=4, zoom=1):
    """The GIF, and twenty of its pictures on one sheet to look it over (--contacts)."""
    if zoom > 1:
        frames = [f.resize((f.width * zoom, f.height * zoom), Image.NEAREST) for f in frames]
        focus = tuple(v * zoom for v in focus)
    out = type("Out", (), {"frames": frames})
    plain = argparse.Namespace(**{**vars(args), "contacts": None})
    last.save(out, name, plain, focus)
    if args.contacts:
        im, pics = Image.open("%s/%s_%s.gif" % (args.out, base.DATE, name)), []
        n = im.n_frames
        for k in range(cells):
            im.seek(round(k * (n - 1) / (cells - 1)))
            pics.append(im.convert("RGB").resize((im.width // 2, im.height // 2), Image.BOX))
        w, h = pics[0].size
        page = Image.new("RGB", (across * (w + 4), -(-len(pics) // across) * (h + 4)), (90, 90, 90))
        for k, q in enumerate(pics):
            page.paste(q, (k % across * (w + 4), k // across * (h + 4)))
        page.save(os.path.join(args.contacts, name + ".png"))


def rows_of(name, args):
    return [json.loads(line) for line in open(os.path.join(args.trace, "trace_facility_%s.jsonl" % name), encoding="utf-8")]


def title(img, t, name, epithet, hold=100):
    """BossTitleSystem, near enough: it slams in, stays, fades."""
    if t < 0 or t > 14 + hold + 36:
        return
    op = min(1.0, t / 14, (150 + hold - 100 - t) / 36)
    scale = 1.6 - 0.6 * min(1.0, t / 14)
    layer = Image.new("RGBA", img.size)
    words(layer, img.width / 2, img.height * 0.17 - 26, epithet, (198, 203, 209), 18)
    words(layer, img.width / 2, img.height * 0.17 + 4 - 26 * (scale - 1), name, (190, 244, 40), int(46 * scale) // 2 * 2)
    blit(img, faded(layer, op), 0, 0)


def bar(sh, life, full, shield=0):
    """tModLoader's fancy boss bar with the Salamancer's sheet (BossBarLoader.DrawFancyBar_TML), at its place: the middle of the bottom."""
    from update_0_47_0_sim import draw_bar
    img = Image.new("RGBA", (520, 60))
    draw_bar(img, (0, 0), sheet("Content/Bosses/BossBars/SalamancerBossBar"), sheet(BOSS + "_Head_Boss"), life, full, shield, full * S["ShieldCapShare"])
    blit(sh.img, img, sh.img.width // 2 - 260, sh.img.height - 54)


def fight(name, args, cuts, file, place=None, titles=None, focus=(200, 60, 900, 480), setup=None, each=None, over=None):
    """Recorded stretches one after another, each from its own still camera: (from, to, left column, top row, columns, rows[, another recording]). `setup(sh)` once a stretch, `each(sh, n, was,
    row)` once a tick, `over(sh, n, row)` on every picture, under the bar."""
    place = place or Place(args)
    frames, rows, who, last_shot = [], rows_of(name, args), Walker(), None
    for a, b, x0, y0, w, h, *other in cuts:
        rows = rows_of(other[0] if other else name, args)
        sh = Shot(place, x0, y0, w, h)
        sh.floor = (place.ay + 96) * 16
        if setup:
            setup(sh)
        old, was = rows[a - 1] if a else None, None
        tide = None
        if any(q["k"] == "StompWave" for row in rows[a:b] for q in row["q"]):      # her landing's waves (0.80.0)
            import slam_waves
            tide = slam_waves.film(slam_waves.bench_at(getattr(args, "bench", None)), [slam_waves.recorded(row, "StompWave") for row in rows[a:b]], TPF)
        for k in range(a, min(b, len(rows))):
            row = rows[k]
            n = next((q for q in row["n"] if q["k"] == "Salamancer"), None)
            if n:
                moments(sh, n, was, row)
                sh.rattle = n["rattle"]
                place.broken = not (n["phase"] == "Intro" and n["a"][1] < S["IntroBreak"])
            events(sh, row, old)
            if each:
                each(sh, n, was, row)
            who.tick(row["p"][0])
            sh.tick()
            if (k - a) % TPF == 0:
                lights = shot_lights(row) + (boss_lights(n) if n else [])
                sh.begin(lights)
                if n:
                    draw_boss(sh, n, sh.clock)
                for q in row["q"]:
                    if q["k"] in ("SludgePuddle", "Fallout"):
                        draw_shot(sh, q, sh.clock, n)
                who.draw(sh, row["p"][0])
                if n and len(row["p"][0]) > 13 and row["p"][0][13] == 1:
                    draw_jaw(sh, n)
                for q in row["q"]:
                    if q["k"] not in ("SludgePuddle", "Fallout"):
                        draw_shot(sh, q, sh.clock, n)
                if tide:
                    x1, y1 = sh.at(0, 0)

                    def tile(c, r):
                        return sh.img.crop((int(c * 16 + x1), int(r * 16 + y1), int(c * 16 + x1) + 16, int(r * 16 + y1) + 16)) if sh.v.solid(c, r) else None
                    tide[0].draw(sh.img, (-x1, -y1), tide[1][(k - a) // TPF], tile)
                if over:
                    over(sh, n, row)
                sh.sludge()
                if titles:
                    titles(sh, row, n, k)
                if n:
                    bar(sh, n["l"], n["m"], n["shield"])
                sh.end()
            old, was = row, n
        frames += sh.frames
    save(frames, file, args, focus)


@scene
def scene_intro(args):
    def titles(sh, row, n, k):
        if n:
            t = int(n["a"][1]) - int(S["IntroRoar"]) - int(S["RoarOut"]) if n["phase"] == "Intro" else 999
            title(sh.img, t if t < 999 else -1, "Salamancer", "The Failed Experiment", 100)
    fight("intro", args, [(70, 540, 50, 71, 52, 28)], "boss-salamancer-intro", titles=titles, focus=(60, 40, 780, 400))


@scene
def scene_walk(args):
    fight("walk", args, [(24, 400, 48, 78, 48, 21)], "boss-salamancer-walk", focus=(60, 40, 680, 300))


def shock(sh, q):
    """CatwalkShock.PreDraw."""
    age, seed = int(CS["Life"]) - q["left"], int(q["a"][1])
    half, warn, live = q["a"][0] * 8, int(CS["WarnTicks"]), int(CS["LiveTicks"])
    x, y = q["x"], q["y"]

    def glow(gx, gy, w, h, k):
        px, py = sh.at(gx, gy)
        w, h = int(w) // 8 * 8, int(h) // 8 * 8
        add(sh.img, halo(w, h, (96, 110, 255)), (px - w / 2, py - h / 2), k)

    def strip(name, frames, clock, left, length, top, k=1.0):
        t = sheet(SHOTS + name)
        high = t.height // frames
        at, n = 0, 0
        while at < length:
            f, w = (clock + seed + n * 5) % frames, int(min(64, length - at))
            px, py = sh.at(left + at, y)
            blit(sh.img, cached(("current", name, f, w), lambda f=f, w=w: t.crop((0, f * high, w, f * high + high - 2))), int(px), int(py) - top, alpha=k)
            at, n = at + 64, n + 1

    def cell(name, frames, f, gx, gy):
        t = sheet(SHOTS + name)
        high = t.height // frames
        f = max(0, min(frames - 1, f))
        px, py = sh.at(gx, gy)
        blit(sh.img, cached(("cell", name, f), lambda: t.crop((0, f * high, t.width, f * high + high - 2))), int(px - t.width / 2), int(py - (high - 2) / 2))
    if age <= warn:
        p = age / warn
        run = half * p
        glow(x, y, half * 2 + 60, 40 + 40 * p, 0.18 + 0.30 * p)
        wide = int(run) // 2 * 2
        if wide >= 2:
            strip("CatwalkShock_Creep", 4, age // 3, x - half, wide, 10)
            strip("CatwalkShock_Creep", 4, age // 3 + 2, x + half - wide, wide, 10)
        for side in (-1, 1):
            glow(x + side * (half - run), y - 2, 74, 74, 0.55)
            cell("CatwalkShock_Spark", 4, (age // 3 + side + 1) % 4, x + side * (half - run), y - 2)
    elif age < warn + live:
        n = age - warn
        power = 0.35 if live - n < 10 and n // 2 % 2 == 1 else 1.0
        glow(x, y - 8, half * 2 + 150, 130, 0.62 * power)
        strip("CatwalkShock", 8, n // 2, x - half, half * 2, 42, power)
        if n < 15:
            for gx, gy in ((x, y - 4), (x - half, y - 2), (x + half, y - 2)):
                cell("CatwalkShock_Burst", 5, n // 3, gx, gy)
    else:
        n = age - warn
        cool = max(0.0, 1 - (n - live) / CS["FadeTicks"])
        glow(x, y, half * 2 + 60, 40, 0.28 * cool)
        if n // 3 % 2 == 0:
            strip("CatwalkShock_Creep", 4, n // 3, x - half, half * 2, 10, 0.8 * cool)


def shock_moments(sh, q):
    """CatwalkShock.AI: its sparks and its clap."""
    age, half, rng = int(CS["Life"]) - q["left"], q["a"][0] * 8, sh.rng
    warn = int(CS["WarnTicks"])

    def fleck(x, y, speed, scale):
        a, r_ = rng.uniform(0, math.tau), rng.random() ** 0.5 * speed
        sh.dust(226, x + rng.uniform(-4, 4), y + rng.uniform(-4, 4), math.cos(a) * r_, math.sin(a) * r_ - speed * 0.4, scale * rng.uniform(0.5, 0.9), 30, 0.0 if rng.random() < 0.33 else 0.12)
    if age <= warn:
        for side in (-1, 1):
            if rng.random() < 0.33:
                fleck(q["x"] + side * half * (1 - age / warn), q["y"] - 2, 1.6, 0.8)
        if age == warn:
            sh.shake = max(sh.shake, 5)
            for _ in range(26):
                fleck(q["x"] + rng.uniform(-half, half), q["y"], 5, 1.2)
    elif age < warn + CS["LiveTicks"]:
        for _ in range(2):
            fleck(q["x"] + rng.uniform(-half, half), q["y"] + rng.uniform(-6, 6), 3.4, 1.0)
    elif rng.random() < 0.33:
        sh.dust(31, q["x"] + rng.uniform(-half, half), q["y"] - 5, rng.uniform(-0.3, 0.3), -rng.uniform(0.4, 1.2), 1.1, 40, 0.0)


@scene
def scene_current(args):
    """The hall's current: they jump clear of the first platform it picks; the next one catches them."""
    place = Place(args)
    place.broken = True
    sh, who, rows = Shot(place, 38, 66, 46, 31), Walker(), rows_of("current", args)
    sh.floor = (place.ay + 96) * 16
    old, was, life = None, None, 400
    for k, row in enumerate(rows[8:600]):
        p = row["p"][0]
        n = next((q for q in row["n"] if q["k"] == "Salamancer"), None)
        if n:
            moments(sh, n, was, row)
        for q in row["q"]:
            if q["k"] == "CatwalkShock":
                shock_moments(sh, q)
        if row.get("note") == "shocked":
            life -= 155                                          # 200 through 60 defense, in Expert
            sh.numbers.append((p[0], p[1] - 62, 60, "155", (255, 80, 90)))
        if p[12] and sh.rng.random() < 0.5:
            a = sh.rng.uniform(0, math.tau)
            sh.dust(226, p[0] + sh.rng.uniform(-10, 10), p[1] - sh.rng.uniform(0, 42), math.cos(a) * 1.8, math.sin(a) * 1.8, 0.6, 24, 0.0)
        events(sh, row, old)
        who.tick(p)
        sh.tick()
        old, was = row, n
        if k % TPF:
            continue
        sh.begin((boss_lights(n) if n else []))
        for q in row["q"]:
            if q["k"] == "CatwalkShock":                           # its light on what is round it
                age = int(CS["Life"]) - q["left"]
                if CS["WarnTicks"] <= age < CS["WarnTicks"] + CS["LiveTicks"]:
                    x, y = sh.at(q["x"], q["y"])
                    w, h = int(q["a"][0] * 16 + 320), 300
                    add(sh.img, halo(w, h, (60, 70, 150)), (x - w / 2, y - h / 2), 0.55 if (age // 2) % 2 else 0.4)
        if n:
            draw_boss(sh, n, sh.clock)
        for q in row["q"]:
            if q["k"] == "CatwalkShock":
                shock(sh, q)
            else:
                draw_shot(sh, q, sh.clock, n)
        who.draw(sh, p)
        words(sh.img, 14, 10, "Life %d" % life, (255, 120, 120), 16, centre=False)
        if p[12]:
            words(sh.img, sh.img.width / 2, 12, "stunned", (198, 189, 255), 18)
        sh.end()
    save(sh.frames, "facility-electrified-catwalks", args, (20, 60, 700, 420))


@scene
def scene_death(args):
    fight("death", args, [(10, 374, 48, 64, 54, 35)], "boss-salamancer-death", focus=(40, 60, 800, 500))


# ================================================================================================
# the vines
# ================================================================================================
def draw_vines(sh, frame, flare, lashes):
    """VineBarrier.PostDrawTiles."""
    p, cw, ch, stride = sh.p, int(V["CellWidth"]), int(V["CellHeight"]), int(V["Stride"])
    gx, gy = (p.col(4) if not p.flip else p.col(7)) * 16, (p.ay + 8) * 16
    x, y = sh.at(gx + 32 - cw // 2, gy - V["LintelInCell"])
    shake = 2 if flare > 12 and flare % 4 < 2 else 0

    def cell(name):
        im = sheet(VINE + name).crop((frame * stride, 0, frame * stride + cw, ch))
        return ImageOps.mirror(im) if p.flip else im
    body, glow = cached(("vines", frame), lambda: cell("VineBarrier")), cached(("vineglow", frame), lambda: cell("VineBarrier_Glow"))
    px, py = int(x + shake), int(y)
    light = sh.big.crop((px, py, px + cw, py + ch))
    out = ImageChops.multiply(body.convert("RGB"), light).convert("RGBA")
    out.putalpha(body.getchannel("A"))
    blit(sh.img, out, px, py)
    k = min(1.0, 0.75 + 0.25 * math.sin(sh.clock / 60 * 1.9) + flare * 0.02)
    blit(sh.img, faded(glow, round(k, 1)), px, py)
    if flare > 0:
        air = cached(("vineair", frame), lambda: ImageChops.multiply(Image.composite(glow.convert("RGB"), Image.new("RGB", glow.size), glow.getchannel("A")), Image.new("RGB", glow.size, (255, 200, 220))))
        add(sh.img, air, (x, y), flare / 24)
    out_ = 1 if p.flip else -1
    for lx, ly, age in lashes:
        f = age // int(V["LashTicks"])
        if f >= V["LashFrames"]:
            continue
        whip = sheet(VINE + "VineLash").crop((0, f * int(V["LashStride"]), int(V["LashWidth"]), f * int(V["LashStride"]) + int(V["LashHeight"])))
        whip = whip if out_ > 0 else ImageOps.mirror(whip)
        rx, ry = sh.at(lx - out_ * 10, ly)
        blit(sh.img, lit(whip, sh.lift(sh.colour(lx, ly), 0.35)), rx if out_ > 0 else rx - whip.width, ry - whip.height / 2)


@scene
def scene_vines(args):
    place = Place(args, vines=1)
    sh, who, rows = Shot(place, -16, 2, 48, 23), Walker(), rows_of("vines", args)
    face = (place.col(4) if not place.flip else place.col(4) + 1) * 16
    out_, lashes, flare, wither, said = 1 if place.flip else -1, [], 0, -1, None
    for k, row in enumerate(rows[:596]):
        note, p = row.get("note"), row["p"][0]
        if note == "lash":
            y = p[1] - 24
            lashes, flare = (lashes + [[face, y, 0]])[-4:], 24
            for j in range(16):
                sh.dust(72 if j % 4 == 0 else 40, face + sh.rng.uniform(-6, 6), y + sh.rng.uniform(-22, 22), out_ * sh.rng.uniform(1.5, 5), sh.rng.uniform(-2.5, 1.5), 1.1, 34, 0.0 if j % 4 == 0 else 0.12)
            if said is None or k - said >= 120:
                said = k
                sh.numbers.append((face, y - 50, 70, "Plantera's vines throw you back", (250, 150, 178)))
        if note == "plantera":
            wither = 0
        who.tick(p)
        sh.tick()
        lashes = [[x, y, a + 1] for x, y, a in lashes]
        flare = max(0, flare - 1)
        total = int(V["Wither"] * V["WitherTicks"])
        if wither >= 0:
            wither += 1
            place.vines = max(0.0, 1 - wither / total)
            sh.v.withered = True                                     # the overgrowth of the airlock goes brown with them
            if wither < total:
                for j in range(3):
                    sh.dust(72 if j == 0 else 7, place.col(5) * 16 + sh.rng.uniform(-24, 40), (place.ay + 8) * 16 + sh.rng.uniform(0, 176), sh.rng.uniform(-0.8, 0.8), sh.rng.uniform(0.2, 1.1), 1.1, 40, 0.06)
        elif sh.rng.random() < 1 / 26:
            sh.dust(72, place.col(5) * 16 + sh.rng.uniform(-24, 40), (place.ay + 8) * 16 + sh.rng.uniform(0, 176), sh.rng.uniform(-0.8, 0.8), sh.rng.uniform(0.2, 1.1), 0.8, 60, 0.0)
        if k % TPF:
            continue
        sh.begin()
        if wither < total:
            frame = sh.clock // int(V["BreathTicks"]) % int(V["Breath"]) if wither < 0 else int(V["Breath"]) + min(int(V["Wither"]) - 1, wither // int(V["WitherTicks"]))
            draw_vines(sh, frame, flare, lashes)
        who.draw(sh, p)
        if 0 <= wither < 230:
            words(sh.img, 12, sh.img.height - 30, "The vines that choke the Ancient Disposal Facility wither and fall.", (164, 206, 96), 14, centre=False)
        sh.end()
    save(sh.frames, "facility-vines", args, (100, 40, 660, 340))


# ================================================================================================
# the sludge
# ================================================================================================
def hud(sh, life, armour, stain):
    """The health and the armor somebody has left, and the debuff's icon with its seconds."""
    words(sh.img, 14, 10, "Life %d" % life, (255, 120, 120), 16, centre=False)
    words(sh.img, 14, 32, "Armor %d" % armour, (206, 212, 226), 16, centre=False)
    if stain > 0:
        blit(sh.img, sheet(HOME + "Sludge/CorrosiveStain"), 120, 14)
        words(sh.img, 136, 48, "%d s" % -(-stain // 60), (255, 255, 255), 12)


@scene
def scene_toxic_sludge(args):
    place = Place(args)
    sh, who, rows = Shot(place, 20, 42, 52, 18), Walker(), rows_of("sludge", args)
    life, stain, clock, wet = 400, 0, 0, False
    for k, row in enumerate(rows[:597]):
        p = row["p"][0]
        if p[11]:
            stain = 300
            if not wet:
                splash(sh, p[0], p[1] - 16, 8)
        wet = bool(p[11])
        if stain > 0:
            clock += 1
            if clock >= 30:
                clock = 0
                life -= 5
                sh.numbers.append((p[0], p[1] - 58, 40, "5", (255, 60, 70)))
            if not wet:
                stain -= 1
            if sh.rng.random() < 0.2:
                sh.mote(p[0] + sh.rng.uniform(-10, 10), p[1] - sh.rng.uniform(0, 42), p[2] * 0.3, sh.rng.uniform(0.2, 0.9))
        else:
            clock = 0
        ambient_sludge(sh)
        who.tick(p)
        sh.tick()
        if k % TPF:
            continue
        sh.begin()
        draw_things(sh)
        light = sh.lift(sh.colour(p[0], p[1] - 24), 0.16)
        who.draw(sh, p, (int(light[0] * 0.72), light[1], int(light[2] * 0.62)) if stain > 0 else light)
        sh.sludge()
        hud(sh, life, 62 if stain <= 0 else 12, stain)
        sh.end()
    save(sh.frames, "facility-toxic-sludge", args, (100, 60, 860, 270))


def ambient_sludge(sh):
    """SludgeSystem: what rises off the sludge in sight: motes, bubbles, now and then an atom."""
    tops = cached(("tops", id(sh)), lambda: [(sh.x0 + i, sh.y0 + j) for j in range(1, sh.h) for i in range(sh.w)
                                             if (sh.v.at(sh.x0 + i, sh.y0 + j) or [0] * 8)[6] > 0 and sh.v.at(sh.x0 + i, sh.y0 + j)[3] in sh.v.walls and not (sh.v.at(sh.x0 + i, sh.y0 + j - 1) or [0] * 8)[6] and not sh.v.solid(sh.x0 + i, sh.y0 + j - 1)])
    if not tops:
        return
    if not hasattr(sh, "things"):
        sh.things = []
    if sh.rng.random() < 0.16:
        x, y = sh.rng.choice(tops)
        sh.mote(x * 16 + sh.rng.uniform(0, 16), y * 16 + 2, sh.rng.uniform(-0.2, 0.2), -sh.rng.uniform(0.3, 0.9), 60)
    if sh.rng.random() < 0.07:
        x, y = sh.rng.choice(tops)
        sh.things.append(["bubble", x * 16 + sh.rng.uniform(2, 14), y * 16 + 1, 0])
    if sh.rng.random() < 0.012 and sum(t[0] == "atom" for t in sh.things) < 3 or sh.clock == 20:
        x, y = sh.rng.choice(tops)
        sh.things.append(["atom", x * 16 + 8, y * 16 - 6, 0])
    for t in sh.things:
        t[3] += 1
        if t[0] == "atom":
            t[1] += math.sin((150 - t[3]) * 0.05) * 0.25
            t[2] -= 0.45
    sh.things = [t for t in sh.things if t[3] < (150 if t[0] == "atom" else 27)]


def draw_things(sh):
    for kind, x, y, age in getattr(sh, "things", ()):
        px, py = sh.at(x, y)
        if kind == "atom":
            k = min(1.0, min(age, 150 - age) / 30) * 0.85
            f = (150 - age) // 5 % 8
            blit(sh.img, cached(("atom", f), lambda: sheet(HOME + "Sludge/SludgeAtom").crop((0, f * 36, 34, f * 36 + 34))), px - 17, py - 17, alpha=k)
        else:
            f = min(2, age // 9)
            blit(sh.img, cached(("bubble", f), lambda: sheet(HOME + "Sludge/SludgeBubble").crop((0, f * 14, 12, f * 14 + 12))), px - 6, py - 8)


# ================================================================================================
# the two enemies
# ================================================================================================
def cell_at(sh, path, frame, cw, ch, ox, oy, x, y, flip, light=None, turn=0.0):
    """DepthLayers.DrawCell (one column, 2 px apart), whole; or turned about its origin."""
    def make():
        im = sheet(path).crop((0, frame * (ch + 2), cw, frame * (ch + 2) + ch))
        im = lit(im, light) if light else im
        return ImageOps.mirror(im) if flip else im
    im = cached(("cell", path, frame, flip, light), make)
    px, py = sh.at(x, y)
    if turn:
        turned(sh.img, im, (cw - ox if flip else ox, oy), (px, py), turn)
    else:
        blit(sh.img, im, snap(px - (cw - ox if flip else ox)), snap(py - oy))


class Piece:
    """A gore: thrown, falling, lying, fading."""

    def __init__(self, path, x, y, vx, vy, floor):
        self.im, self.x, self.y, self.vx, self.vy, self.floor, self.a, self.age = sheet(path), x, y, vx, vy, floor, 0.0, 0

    def tick(self):
        self.age += 1
        self.vy = min(12, self.vy + 0.35)
        self.x, self.y, self.a = self.x + self.vx, self.y + self.vy, self.a + self.vx * 0.06
        if self.y > self.floor - 6:
            self.y, self.vy, self.vx = self.floor - 6, -self.vy * 0.25, self.vx * 0.8

    def draw(self, sh, light):
        turned(sh.img, faded(lit(self.im, light), min(1.0, (150 - self.age) / 40)), (self.im.width / 2, self.im.height / 2), sh.at(self.x, self.y), self.a)


@scene
def scene_irradiated_zombie(args):
    place = Place(args)
    sh, who, rows = Shot(place, 41, 4, 44, 17), Walker(), rows_of("zombie", args)
    old, pieces, life, stain, clock = None, [], 400, 0, 0
    floor = (place.ay + 19) * 16
    for k, row in enumerate(rows[:480]):
        p = row["p"][0]
        here = {(n["i"], n["k"]) for n in row["n"]}
        for n in (old["n"] if old else ()):
            if (n["i"], n["k"]) in here:
                continue
            body = n["k"] == "IrradiatedZombie"
            for g in range(1, 5 if body else 3):
                pieces.append(Piece(NPCS + "Gores/%s_Gore%d" % (n["k"], g), n["x"], n["y"] - n["h"] + 6 * g + 6, sh.rng.uniform(-3, 3), -sh.rng.uniform(1, 4), floor))
            sh.burst(n["x"], n["y"] - n["h"] / 2, 16, 3.5, 12)
        for q in (old["q"] if old else ()):
            if q["k"] == "CorrosiveSpit" and all(m["i"] != q["i"] or m["k"] != q["k"] for m in row["q"]) and math.hypot(q["x"] - p[0], q["y"] - p[1] + 21) < 44:
                stain, life = 300, life - 50
                sh.numbers.append((p[0], p[1] - 62, 44, "50", (255, 80, 90)))
        for n in row["n"]:
            was = next((m for m in (old["n"] if old else ()) if m["i"] == n["i"]), None)
            if was and was["l"] > n["l"]:
                sh.numbers.append((n["x"] + sh.rng.uniform(-10, 10), n["y"] - n["h"] - 14, 30, str(int(was["l"] - n["l"])), (255, 160, 80)))
            if not n["k"].endswith("Head") and sh.rng.random() < 0.09:      # nothing trails behind the head since 0.77.0
                sh.mote(n["x"] - n["d"] * 12, n["y"] - n["h"] / 2 + sh.rng.uniform(-6, 6), -n["d"] * 1.0, 0.2)
        if stain > 0:
            stain, clock = stain - 1, clock + 1
            if clock % 30 == 0:
                life -= 5
                sh.numbers.append((p[0] + 14, p[1] - 52, 36, "5", (255, 60, 70)))
        events(sh, row, old)
        for g in pieces:
            g.tick()
        pieces = [g for g in pieces if g.age < 150]
        who.tick(p)
        sh.tick()
        old = row
        if k % TPF:
            continue
        lights = shot_lights(row) + [(n["x"] + (n["d"] * 12 if n["k"].endswith("Head") else 0), n["y"] - n["h"] / 2, 0.14 if n["k"].endswith("Head") else 0.26) for n in row["n"]]
        sh.begin(lights)
        for g in pieces:
            g.draw(sh, sh.lift(sh.colour(g.x, g.y - 8), 0.1))
        for n in row["n"]:
            head = n["k"].endswith("Head")
            c, path = IH if head else IZ, NPCS + n["k"]
            y = n["y"] - n["h"] / 2 if head else n["y"]
            light = tuple(v // 6 * 6 + 5 for v in sh.lift(sh.colour(n["x"], n["y"] - n["h"] / 2), 0.2 if head else 0.06))
            for s, l in (("", light), ("_Glow", None)):
                cell_at(sh, path + s, int(n["f"]), int(c["CellWidth"]), int(c["CellHeight"]), int(c["OriginX"]), int(c["OriginY"]), n["x"], y, n["d"] > 0, l, n["r"] if head else 0.0)
        who.draw(sh, p)
        for q in row["q"]:
            draw_shot(sh, q, sh.clock, None)
        hud(sh, life, 62 if stain <= 0 else 12, stain)
        sh.end()
    save(sh.frames, "facility-irradiated-zombie", args, (40, 60, 660, 260), zoom=2)


def crab(sh, b):
    """A rouba-brisa where it is: on the floor from its side, on a wall from its back (RoubaBrisa.DrawClinging), under a ceiling upside down."""
    light = tuple(v // 6 * 6 + 5 for v in sh.lift(sh.colour(b["x"], b["y"] - 11), 0.12))
    for s, l in (("", light), ("_Glow", None)):
        if b.get("clings") and b["grip"] == 1:
            im = sheet(NPCS + "RoubaBrisa_Top" + s).crop((b["wall"] % 16 * 66, b["wall"] // 16 * 66, b["wall"] % 16 * 66 + 64, b["wall"] // 16 * 66 + 64))
            x, y = sh.at(b["x"], b["y"] - b["h"] / 2)
            blit(sh.img, lit(im, l) if l else im, round(x) - int(TOP["OriginX"]), round(y) - int(TOP["OriginY"]))
        elif b.get("clings"):
            cell_at(sh, NPCS + "RoubaBrisa_Hang" + s, min(int(b["f"]), 15), int(HANG["CellWidth"]), int(HANG["CellHeight"]), int(HANG["OriginX"]), int(HANG["OriginY"]), b["x"], b["y"] - b["h"] - 2, b["d"] > 0, l)
        else:
            cell_at(sh, NPCS + "RoubaBrisa" + s, int(b["f"]), int(RB["CellWidth"]), int(RB["CellHeight"]), int(RB["OriginX"]), int(RB["OriginY"]), b["x"], b["y"], b["d"] > 0, l)


@scene
def scene_rouba_brisa(args):
    place = Place(args)
    sh, two, rows = Shot(place, 45, 9, 38, 12), (Walker(), Walker("Brass")), rows_of("brisa", args)
    old, stride, clock, lives, bullets = None, 0.0, 0, [400, 400], set()
    rows = rows[:420]
    for k, row in enumerate(rows[:597]):
        b = row["n"][0] if row["n"] else None
        was = old["n"][0] if old and old["n"] else None
        for j, w in enumerate(two):
            w.tick(row["p"][j])
        if b:
            stride += abs(b["vx"])
            if was and was["l"] > b["l"]:
                sh.numbers.append((b["x"], b["y"] - 40, 30, str(int(was["l"] - b["l"])), (255, 160, 80)))
        elif was:
            for g in range(1, 4):
                place.gores = getattr(place, "gores", []) + [Piece(NPCS + "Gores/RoubaBrisa_Gore%d" % g, was["x"], was["y"] - 10, sh.rng.uniform(-3, 3), -sh.rng.uniform(1, 4), (place.ay + 19) * 16)]
            sh.burst(was["x"], was["y"] - 12, 22, 3.5, 10)
        for q in (old["q"] if old else ()):                          # what of theirs lands on their friend
            f = row["p"][1]
            if q["k"] == "Bullet" and q["o"] == 0 and all(m["i"] != q["i"] for m in row["q"]) and abs(q["x"] - f[0]) < 60 and abs(q["y"] - f[1] + 21) < 40 and q["i"] not in bullets:
                bullets.add(q["i"])
                lives[1] -= 14
                sh.numbers.append((f[0] + sh.rng.uniform(-8, 8), f[1] - 60, 34, "14", (255, 80, 90)))
        for g in getattr(place, "gores", []):
            g.tick()
        place.gores = [g for g in getattr(place, "gores", []) if g.age < 150]
        events(sh, row, old)
        sh.tick()
        old = row
        if k % TPF:
            continue
        on = b and b["a"][0] == 3
        sh.begin([(b["x"], b["y"] - 12, 0.6 if on or b["a"][0] in (1, 2) else 0.35)] if b else [])
        for g in place.gores:
            g.draw(sh, sh.lift(sh.colour(g.x, g.y - 8), 0.1))
        if b and not on:
            crab(sh, b)

        def mask(sh_, sx, sy, face, frame, l):
            """RoubaBrisaFaceLayer."""
            f, bob = int(b["a"][1]) // 5 % int(RF["HoldFrames"]), ap.HEADGEAR_OFFSET[frame] - 2
            w, h, ox, oy = (int(RF[q]) for q in ("CellWidth", "CellHeight", "OriginX", "OriginY"))
            for s, c in (("", tuple(int(v + (255 - v) * 0.2) for v in l)), ("_Glow", None)):
                im = sheet(NPCS + "RoubaBrisa_Face" + s).crop((0, f * (h + 2), w, f * (h + 2) + h))
                im = lit(im, c) if c else im
                blit(sh_.img, ImageOps.mirror(im) if face > 0 else im, int(sx) - (w - ox if face > 0 else ox), int(sy) - 42 + int(RB["HeadDrop"]) + bob - oy)
        two[1].draw(sh, row["p"][1])
        two[0].draw(sh, row["p"][0], brisa=mask if on else None)
        for q in row["q"]:
            draw_shot(sh, q, sh.clock, None)
        for j, name in enumerate(("Player 1", "Player 2")):
            px, py = sh.at(row["p"][j][0], row["p"][j][1])
            words(sh.img, px, py + 4, name, (255, 255, 255), 12)
        if on:
            words(sh.img, sh.img.width / 2, 12, "Player 1 is held: %.1f s" % ((480 - b["a"][1]) / 60), (178, 240, 0), 16)
        sh.end()
    save(sh.frames, "facility-rouba-brisa", args, (20, 20, 590, 180), zoom=2)


# ================================================================================================
# stills
# ================================================================================================
@scene
def scene_overview(args):
    """All of it at once, a pixel of the art to a pixel of the picture."""
    place = Place(args, vines=1)
    sh = Shot(place, -26, -16, place.aw + 52, place.ah + 32)
    for _ in range(200):
        ambient_sludge(sh)
        sh.tick()
    sh.begin(tick=40)
    draw_vines(sh, 2, 0, [])
    draw_things(sh)
    sh.draw_motes()
    sh.sludge()
    path = "%s/%s_facility-overview.png" % (args.out, base.DATE)
    sh.img.convert("RGB").resize((sh.img.width // 2, sh.img.height // 2), Image.NEAREST).save(path, optimize=True)
    print(path, (sh.img.width // 2, sh.img.height // 2))


def poster(name, groups, width, args):
    """Named rows of cells on a dark ground, wrapped at `width` px."""
    out, y = Image.new("RGB", (width, 12000), (46, 50, 62)), 12
    d = ImageDraw.Draw(out)
    for head, cells in groups:
        d.text((14, y), head, fill=(236, 214, 112), font=font(22 if not cells else 15))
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


def salamancer(frame, small=True, plates=0):
    im = Image.new("RGBA", (520, 360))
    for name in ("Far", "Body", "Near", "Glow") + (("Hot",) if plates else ()):
        plane(im, name, frame, 230, 290, False, k=plates / PLATES if name == "Hot" else 1.0)
    for k in range(plates):
        plane(im, "Plate", frame, 230, 290, False, plate=k)
    box = im.getbbox() or (0, 0, 2, 2)
    im = im.crop((box[0] & ~1, box[1] & ~1, box[2] + 1 & ~1, max(292, box[3] + 1 & ~1)))
    return im.resize((im.width // 2, im.height // 2), Image.NEAREST) if small else im


def cells_of(path, c, frames, k=1, glow=True):
    cw, ch = int(c["CellWidth"]), int(c["CellHeight"])
    out = []
    for f in frames:
        im = Image.new("RGBA", (cw, ch))
        for s in ("", "_Glow") if glow else ("",):
            im.alpha_composite(sheet(path + s).crop((0, f * (ch + 2), cw, f * (ch + 2) + ch)))
        out.append(im.resize((cw * k, ch * k), Image.NEAREST))
    return out


def top_of(row, way):
    """A rouba-brisa on a wall: a row of its sheet, one of the ways it looks."""
    im = Image.new("RGBA", (64, 64))
    for s in ("", "_Glow"):
        im.alpha_composite(sheet(NPCS + "RoubaBrisa_Top" + s).crop((way * 66, row * 66, way * 66 + 64, row * 66 + 64)))
    return im.resize((128, 128), Image.NEAREST)


@scene
def scene_boss_frames(args):
    seq = lambda n: [salamancer(int(S[n]) + k) for k in range(int(S[n + "Frames"]))]            # noqa: E731
    man = ap.compose(*[ap.load_frames(p, 1)[0] for p in SETS["Jaeger"]], 0, [0] * 20)
    beside = Image.new("RGBA", (420, 230))
    big = salamancer(int(S["Idle"]), False)
    beside = Image.new("RGBA", (big.width + 72, big.height + 8))
    beside.alpha_composite(big, (60, beside.height - 4 - big.height))
    beside.alpha_composite(man, (6, beside.height - 4 - 58))
    poster("boss-salamancer-frames", [("Salamancer, the Failed Experiment", []), ("Beside a player, at her size in the game; her breath charging; her last charge", [beside, salamancer(int(S["Charge"]) + 5, False, PLATES), salamancer(int(S["Hold"]), False, PLATES)]),
           ("Every frame, a pixel of the art to a pixel here: at rest, her plates filling", [salamancer(int(S["Idle"]) + k, plates=2 * k) for k in range(8)]), ("Walking", seq("Walk")), ("Her roar", seq("Roar")), ("The light climbing her, for her breath", seq("Charge")),
           ("Her breath at six heights, and what it leaves of her", seq("Breath") + seq("Spent")), ("The bubble coming up", seq("Burp")), ("Her tail", seq("Sweep")), ("Her lunge: drawn back; low, level, up; shut; missed", seq("Coil") + seq("Lunge") + seq("Snap") + seq("Miss")),
           ("Her leap at somebody higher up: down; up; caught; coming down; on the floor", seq("Squat") + seq("Spring") + seq("Nab") + seq("Drop") + seq("Thud")),
           ("Somebody between her teeth: shaken, thrown", seq("Shake") + seq("Throw")), ("The dive", seq("Crouch") + seq("Leap") + seq("Swim") + seq("Land")), ("Staggered; her last charge, plate by plate, and the end of it", seq("Stagger") + seq("Sink") + [salamancer(int(S["Rise"]) + k, plates=k // 4) for k in range(int(S["RiseFrames"]))] + [salamancer(int(S["Hold"]) + k, plates=5 + k // 2) for k in range(int(S["HoldFrames"]))]
            + [salamancer(int(S["Gather"]) + k, plates=11 + k // 5) for k in range(int(S["GatherFrames"]))] + [salamancer(int(S[n]) + k, plates=PLATES) for n in ("Burst", "Fire") for k in range(int(S[n + "Frames"]))] + seq("Slump")),
           ("Her end", seq("Dying"))], 1180, args)


@scene
def scene_enemies_frames(args):
    z, h, b, f = NPCS + "IrradiatedZombie", NPCS + "IrradiatedZombieHead", NPCS + "RoubaBrisa", NPCS + "RoubaBrisa_Face"
    men = [ap.compose(*[ap.load_frames(p, 1)[0] for p in SETS[k]], 0, [0] * 20) for k in ("Jaeger", "Brass")]

    def worn(man):
        """RoubaBrisaFaceLayer on somebody who stands still, facing right."""
        out = Image.new("RGBA", (64, 72))
        out.alpha_composite(man, (12, 12))
        w, hh, ox, oy = (int(RF[q]) for q in ("CellWidth", "CellHeight", "OriginX", "OriginY"))
        for s_ in ("", "_Glow"):
            im = ImageOps.mirror(sheet(f + s_).crop((0, 0, w, hh)))
            out.alpha_composite(im, (12 + 20 - (w - ox), 12 + 58 - 2 - 42 + int(RB["HeadDrop"]) - oy))
        return out.resize((128, 144), Image.NEAREST)
    row = Image.new("RGBA", (330, 72))
    row.alpha_composite(vanilla("NPC_3").crop((0, 0, 38, 48)), (4, 72 - 50 + 2))
    row.alpha_composite(vanilla("NPC_223").crop((0, 96, 34, 144)), (52, 72 - 50 + 2))
    for k, i in enumerate((0, 2, 5)):
        row.alpha_composite(cells_of(z, IZ, [i])[0], (100 + 42 * k, 72 - 50))
    row.alpha_composite(men[0], (232, 72 - 58))
    row.alpha_composite(cells_of(b, RB, [4])[0], (274, 72 - 34))
    icons = [sheet(p).resize((sheet(p).width * 2, sheet(p).height * 2), Image.NEAREST) for p in
             (HOME + "Sludge/CorrosiveStain", HOME + "Sludge/Irradiated", BOSS_HOME + "Electrocuted", HOME + "FacilityBiome_Icon", BOSS + "_Head_Boss", HOME + "Items/SalamancerBag", "Content/Banners/Items/RoubaBrisaBanner", "Content/Banners/Items/IrradiatedZombieBanner")]
    strips = lambda path, w, hh, n, gap=2: [sheet(path).crop((0, k * (hh + gap), w, k * (hh + gap) + hh)).resize((w * 2, hh * 2), Image.NEAREST) for k in range(n)]      # noqa: E731
    poster("facility-enemies-frames", [("The Ancient Disposal Facility's own", []), ("Terraria's zombie and its Raincoat Zombie; the Irradiated Zombie; a player; a rouba-brisa", [row.resize((990, 216), Image.NEAREST)]),
           ("A rouba-brisa on two heads", [worn(m) for m in men]), ("Rouba-brisa: at rest, crawling, gathering itself, leaping", cells_of(b, RB, range(int(RB["Frames"])), 2)), ("Under a ceiling; on a wall, from its back (8 of the 16 ways it looks), crawling and gathering itself", cells_of(b + "_Hang", consts(b + "HangRigData.cs"), (0, 4, 6, 13, 15), 2) + [top_of(k, w) for k, w in ((0, 0), (0, 2), (0, 4), (0, 6), (0, 8), (0, 10), (0, 12), (0, 14), (1, 14), (3, 14), (5, 14), (6, 14), (8, 14))]), ("On a head", cells_of(f, RF, range(8), 2)),
           ("Irradiated Zombie: its shuffle, reeling", cells_of(z, IZ, range(int(IZ["Frames"])), 2)), ("Its head: flying, spitting", cells_of(h, IH, range(10), 2)), ("What it spits; an atom over the sludge", strips(NPCS + "CorrosiveSpit", 20, 12, 3) + strips(HOME + "Sludge/SludgeAtom", 34, 34, 8)),
           ("The current in a catwalk", strips(SHOTS + "CatwalkShock", 64, 56, 4) + strips(SHOTS + "CatwalkShock_Spark", 34, 34, 4) + strips(SHOTS + "CatwalkShock_Burst", 80, 80, 3) + strips(BOSS_HOME + "Electrocuted_Arcs", 48, 64, 4) + [sheet(BOSS_HOME + "Electrocuted_Bones").resize((80, 112), Image.NEAREST)]),
           ("Corrosive Stain, Irradiated, Electrocuted, the biome's icon, her map icon, the treasure bag, the banners", icons)], 1180, args)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trace", required=True)
    p.add_argument("--vanilla", required=True)
    p.add_argument("--only")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    base.ARGS = last.now.night.ARGS = args
    for name in (args.only.split(",") if args.only else SCENES):
        SCENES[name](args)


if __name__ == "__main__":
    main()
