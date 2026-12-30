"""D5 proofs for Cogpunk 0.92.0. Run from the repo root:

    python -P tools/sim/update_0_92_0_sim.py --vanilla DIR [--only slams,...] [--before DIR] [--out DIR] [--contacts DIR]

--vanilla: vanilla's textures as PNG. Writes docs/media/2026-12-29_*:
    weapon-slams.gif                    the five weapons that slam, their curve, crescent, glint and blow played from SlamSwing's and SlamArt's own constants
    summon-jade-loong.gif               the Jade Loong before and now, led along the same line
    weapon-metal-wrench.png             the Metal Wrench before and now
What it drew of The Reassemblers, the Jade Behemoth and the Amber Hammer's chain is update_0_93_0_sim.py's since those were made anew. Left out: sound, the world's light.
"""
import argparse
import json
import math
import os
import random
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as base  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402

EVERY = 3
base.DATE = "2026-12-29"
CREAM, HURT = (244, 232, 200), (255, 160, 80)
SETS = {"titan": (49, 30, 28), "hallow": (41, 24, 23)}


def V(args, name):
    return Image.open(os.path.join(args.vanilla, name + ".png")).convert("RGBA")


def somebody(args, frame, face, back=None, kit="hallow"):
    """A stand-in in vanilla's armor, 40 x 56; `back`: a back equip's sheet, behind them."""
    key = (frame, face, id(back), kit)
    if key not in somebody.kept:
        for k in (kit, "hallow", "titan"):
            paths = [os.path.join(args.vanilla, "Armor_%s_%d.png" % q) for q in zip(("Head", "Body", "Legs"), SETS[k])]
            if all(os.path.exists(p) for p in paths):
                break
        im = Image.new("RGBA", (40, 56), (0, 0, 0, 0))
        if back is not None:
            im.alpha_composite(back.crop((0, frame * 56, 40, frame * 56 + 56)))
        im.alpha_composite(ap.compose(*[ap.load_frames(p, 1)[0] for p in paths], frame, [0] * 20))
        somebody.kept[key] = im if face > 0 else ImageOps.mirror(im)
    return somebody.kept[key]


somebody.kept = {}


def trace(args, name):
    homes = [os.path.join(d, "trace_%s.jsonl" % name) for d in args.trace]
    homes = [p for p in homes if os.path.exists(p)]
    if not homes:
        sys.exit("no trace of " + name)
    return [json.loads(q) for q in open(max(homes, key=os.path.getmtime), encoding="utf-8")]


SKY = ((86, 130, 196), (170, 204, 234))


def sky(w, h, pair=SKY):
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 8):
        k = y / h
        d.rectangle((0, y, w, y + 7), fill=tuple(int(a + (b - a) * k) for a, b in zip(*pair)) + (255,))
    return im


# ---------------------------------------------------------------- slams (SlamSwing.cs, SlamArt.cs)
def const(path, *names):
    text = open(path, encoding="utf-8-sig").read()
    out = {}
    for n in names:
        m = re.search(r"\b%s = (-?[\d.]+)f?\b" % n, text)
        out[n] = float(m.group(1))
    return out


SL = const("Core/Combat/SlamSwing.cs", "LiftEnd", "HangEnd", "ImpactAt", "BounceEnd", "SettleEnd", "RaisedAngle", "HangDrift", "StuckEnd", "Sunk", "BounceLift", "SecondLift", "RestMin", "RestMax", "TailLag", "Strength", "FirstGlint")
SA = const("Core/Combat/SlamArt.cs", "BlowTicks", "RippleTicks", "RippleStep")
SD = const("Core/Combat/SlamArtData.cs", "Spans", "Step", "BurstFrames", "SmallWide", "SmallHigh", "LargeWide", "LargeHigh", "LargeTop", "GlintFrames", "Glint")
SD = {k: int(v) for k, v in SD.items()}
FRAME_ENDS = [int(v) for v in re.search(r"FrameEnds = \{ ([\d, ]+) \}", open("Core/Combat/SlamArt.cs", encoding="utf-8-sig").read()).group(1).split(",")]


def look(name):
    m = re.search(r"SlamLook %s = new\(\) \{(.*?)\};" % name, open("Core/Combat/SlamArt.cs", encoding="utf-8-sig").read()).group(1)
    num = lambda k, d: float(re.search(k + r" = ([\d.]+)", m).group(1)) if re.search(k + r" = ([\d.]+)", m) else d                 # noqa: E731
    return {"trail": Image.open("Assets/Effects/SlamTrail_%s.png" % re.search(r'Trail = "(\w+)"', m).group(1)).convert("RGBA"), "burst": int(num("Burst", 0)), "large": "Large = true" in m,
            "tint": tuple(int(v) for v in re.search(r"Tint = new Color\((\d+), (\d+), (\d+)\)", m).groups()), "reach": num("Reach", 3), "heave": num("Heave", 7), "bits": int(num("Bits", 9))}


def turned(page, sprite, pivot, at, angle, alpha=1.0, add=False, flip=False):
    """The sprite turned by `angle` (radians, clockwise) round its pivot, laid with it at `at`: as the game draws it."""
    if flip:
        sprite, pivot = ImageOps.flip(sprite), (pivot[0], sprite.height - pivot[1])
    r = int(math.hypot(max(pivot[0], sprite.width - pivot[0]), max(pivot[1], sprite.height - pivot[1]))) + 2
    c = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    c.paste(sprite, (r - int(round(pivot[0])), r - int(round(pivot[1]))))
    c = c.rotate(-math.degrees(angle), Image.NEAREST)
    blit(page, c, at[0] - r, at[1] - r, alpha, add)


def blit(page, im, x, y, alpha=1.0, add=False):
    x, y = int(round(x)), int(round(y))
    box = (max(0, -x), max(0, -y), min(im.width, page.width - x), min(im.height, page.height - y))
    if box[2] <= box[0] or box[3] <= box[1]:
        return
    im = im.crop(box)
    if alpha < 1:
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    at = (x + box[0], y + box[1])
    if not add:
        page.alpha_composite(im, at)
        return
    under = page.crop((at[0], at[1], at[0] + im.width, at[1] + im.height)).convert("RGB")
    light = Image.new("RGB", im.size)
    light.paste(im.convert("RGB"), (0, 0), im.getchannel("A"))
    page.paste(ImageChops.add(under, light), at)


def phase(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def slam_angle(done, ground):
    raised = SL["RaisedAngle"]
    if done < SL["LiftEnd"]:
        u = phase(done, 0, SL["LiftEnd"]) - 1
        return ground + (raised - ground) * (1 + 1.9 * u ** 3 + 0.9 * u * u)
    if done < SL["HangEnd"]:
        return raised - SL["HangDrift"] * phase(done, SL["LiftEnd"], SL["HangEnd"])
    if done < SL["ImpactAt"]:
        a = raised - SL["HangDrift"]
        return a + (ground - a) * phase(done, SL["HangEnd"], SL["ImpactAt"]) ** 3
    if done < SL["StuckEnd"]:
        return ground + SL["Sunk"]
    if done < SL["BounceEnd"]:
        return ground - SL["BounceLift"] * math.sin(math.pi * phase(done, SL["StuckEnd"], SL["BounceEnd"]))
    if done < SL["SettleEnd"]:
        return ground - SL["SecondLift"] * math.sin(math.pi * phase(done, SL["BounceEnd"], SL["SettleEnd"]))
    return ground


class Fighter:
    """Somebody in vanilla's armor, facing right, their front arm along any angle (a composite arm); (x, feet) where they stand."""
    SHOULDER, FRONT = (15, 28), (15, 28)

    def __init__(self, args, kit="hallow"):
        self.sheets = [ap.load_frames(os.path.join(args.vanilla, "Armor_%s_%d.png" % q), 1)[0] for q in zip(("Head", "Body", "Legs"), SETS[kit])]
        self.kept = {}

    def under(self, legs=0):
        if ("u", legs) not in self.kept:
            head, body, leg = self.sheets
            im = Image.new("RGBA", (40, 56), (0, 0, 0, 0))
            for layer in (ap.skin_from_mask(ap._layout()["legs"][0]), ap.strip_frame(leg, legs), ap.skin_cell(0, 0), ap.cell(body, 0, 0), ap.cell(body, 1, 1), ap.stand_in_head(0), ap.strip_frame(head, 0)):
                im.alpha_composite(layer)
            self.kept[("u", legs)] = im
        return self.kept[("u", legs)]

    def draw_under(self, page, x, feet, legs=0):
        page.alpha_composite(self.under(legs), (int(round(x)) - 20, int(round(feet)) - 54))

    def draw_arm(self, page, x, feet, facing):
        x0, y0 = round(x) - 20, round(feet) - 54
        for cell in (ap.skin_cell(7, 0), ap.cell(self.sheets[1], 7, 0)):
            turned(page, cell, self.FRONT, (x0 + self.FRONT[0], y0 + self.FRONT[1]), facing - math.pi / 2)
        page.alpha_composite(ap.cell(self.sheets[1], 0, 1), (x0, y0))

    @staticmethod
    def hand(x, feet, facing):
        """Player.GetFrontHandPosition at full stretch."""
        a = facing - math.pi / 2
        return x - 4 + math.cos(a + math.pi / 2) * 10, feet - 21 - 2 + math.sin(a + math.pi / 2) * 10


class Ground:
    """A strip of the game's own grass and what SlamArt does to it."""

    def __init__(self, args, w, h, floor):
        land = last.Land([4] * (w // 16 + 4), 12, V(args, "Tiles_2"), V(args, "Tiles_0"))
        self.strip, self.w, self.h, self.floor = land.img.crop((16, 64, 16 + w, 64 + h - floor)), w, h, floor
        self.blows, self.bits, self.dice = [], [], random.Random(5)
        self.burst, self.cracks = Image.open("Assets/Effects/SlamBurst.png").convert("RGBA"), Image.open("Assets/Effects/SlamScar.png").convert("RGBA")

    def strike(self, lk, x, power=1.0):
        self.blows.append([lk, x, power, 1, self.dice.randrange(256)])
        for _ in range(int(lk["bits"] * power)):
            size = self.dice.choice((4, 4, 6, 6, 8, 8))
            col = int(x // 16) + self.dice.randrange(-2, 3)
            sx = min(self.strip.width - size, max(0, col * 16 + 2 * self.dice.randrange(5)))
            side = 1 if col * 16 + 8 >= x else -1
            k = 0.75 + 0.25 * power
            self.bits.append([col * 16 + self.dice.randrange(16), self.floor - 4.0, side * self.dice.uniform(0.4, 3.4) * k, -self.dice.uniform(2.6, 6.4) * k, 0.0, self.dice.uniform(-0.3, 0.3), self.strip.crop((sx, 0, sx + size, size))])

    def tick(self):
        for b in self.blows:
            b[3] += 1
        self.blows = [b for b in self.blows if b[3] <= SA["BlowTicks"]]
        for b in self.bits:
            b[3] = min(12, b[3] + 0.32)
            b[0], b[1], b[4] = b[0] + b[2], b[1] + b[3], b[4] + b[5]
        self.bits = [b for b in self.bits if b[1] < self.floor + 8 or b[3] < 1]

    def draw(self, page, ox=0):
        page.alpha_composite(self.strip, (0, self.floor))
        for lk, x, power, age, seed in self.blows:
            reach = max(1, min(9, round(lk["reach"] * (0.6 + 0.4 * power))))
            mid = int(x // 16)
            for k in range(-reach, reach + 1):
                t = (age - abs(k) * SA["RippleStep"]) / SA["RippleTicks"]
                lift = 0 if t <= 0 or t >= 1 else lk["heave"] * power * math.sin(math.sqrt(t) * math.pi) * max(0, 1 - abs(k) / (reach + 1))
                c = mid + k
                if lift < 1.5 or not 0 <= c * 16 < self.w - 16:
                    continue
                tile = self.strip.crop((c * 16, 0, c * 16 + 16, 16))
                turned(page, tile, (8, 8), (c * 16 + 8, self.floor + 8 - round(lift / 2) * 2), (0 if k == 0 else math.copysign(0.05, k)) * lift / 4)
            left = 1 - age / SA["BlowTicks"]
            high, wide = (self.cracks.height + 2) // 3, (reach + 1) // 2
            for k in range(-wide, wide + 1):
                if age > abs(k) * 2:
                    piece = self.cracks.crop((0, (seed + k + 9) % 3 * high, self.cracks.width, (seed + k + 9) % 3 * high + high - 2))
                    tint = Image.new("RGBA", piece.size, lk["tint"] + (255,))
                    piece = Image.composite(ImageChops.multiply(piece, tint), Image.new("RGBA", piece.size, (0, 0, 0, 0)), piece.getchannel("A"))
                    blit(page, piece, x + k * 26 - 16, self.floor + 2, left * left * 0.9 * (1 - abs(k) / (wide + 1)), True)
        for b in self.bits:
            turned(page, b[6], (b[6].width / 2, b[6].height / 2), (b[0], b[1]), b[4])
        for lk, x, power, age, seed in self.blows:
            f = next((n for n, e in enumerate(FRAME_ENDS) if age <= e), None)
            if f is None:
                continue
            large = lk["large"] or power > 1.5
            w, h, top = (SD["LargeWide"], SD["LargeHigh"], SD["LargeTop"]) if large else (SD["SmallWide"], SD["SmallHigh"], 0)
            y = top + lk["burst"] * (h + 2)
            im = self.burst.crop((f * (w + 2), y, f * (w + 2) + w, y + h))
            blit(page, im if seed & 1 == 0 else ImageOps.mirror(im), x - w / 2, self.floor + 2 - h)


class Slammer:
    """One weapon's slam: its sprite (pointing to its top right, held by the corner; or the hammer's, head up), measured as its SlamShape says."""

    def __init__(self, sprite, lk, grip, head_end, radius, scale, up=None, copies=(0.36, 0.18)):
        self.im, self.lk, self.grip, self.end, self.radius, self.scale, self.up, self.copies = sprite, lk, grip, head_end, radius, scale, up, copies
        if scale != 1:
            self.im = sprite.resize((round(sprite.width * scale), round(sprite.height * scale)), Image.NEAREST)
        reach, below = 10 + (head_end - grip) * scale, 3 + radius * scale
        self.ground = max(SL["RestMin"], min(SL["RestMax"], math.asin(min(1, 23 / math.hypot(reach, below))) - math.atan2(below, reach)))

    def corner(self, x, feet, a):
        hx, hy = Fighter.hand(x, feet, a)
        return hx - math.cos(a) * self.grip * self.scale, hy - math.sin(a) * self.grip * self.scale

    def head(self, x, feet, a, along=None):
        cx, cy = self.corner(x, feet, a)
        d = (along if along is not None else self.end) * self.scale
        return cx + math.cos(a) * d, cy + math.sin(a) * d

    def weapon(self, page, x, feet, a, alpha=1.0, sprite=None, add=False):
        at = self.corner(x, feet, a)
        im = sprite if sprite is not None else self.im
        if self.up is None:
            turned(page, im, (0, im.height), at, a + math.pi / 4, alpha, add)
        else:
            turned(page, im, self.up, at, a + math.pi / 2, alpha, add)

    def crescent(self, page, x, feet, done):
        if done < SL["HangEnd"] or done >= SL["ImpactAt"] + SL["TailLag"]:
            return
        head, tail = slam_angle(min(done, SL["ImpactAt"] - 1e-6), self.ground), slam_angle(max(SL["HangEnd"], done - SL["TailLag"]), self.ground)
        if done >= SL["ImpactAt"]:
            head = self.ground
        span = min(SD["Spans"], round(math.degrees(head - tail) / SD["Step"]))
        if span < 1:
            return
        sheet = self.lk["trail"]
        pitch = sheet.height // SD["Spans"]
        im = sheet.crop((0, (span - 1) * pitch, sheet.width - 2, span * pitch - 2))
        hx, hy = Fighter.hand(x, feet, head)
        left = 1 if done <= SL["ImpactAt"] else 1 - (done - SL["ImpactAt"]) / SL["TailLag"]
        turned(page, im, (im.width / 2, im.height - 8), (hx - math.cos(head) * 10, hy - math.sin(head) * 10), head, SL["Strength"] * left, True)

    def draw(self, page, who, x, feet, done, step, glint=None):
        """Everything of one tick of it; `step`: how much of the use a tick is."""
        a = slam_angle(done, self.ground)
        who.draw_under(page, x, feet, 17 if 0.06 < done < 0.72 else 0)
        self.crescent(page, x, feet, done)
        if SL["HangEnd"] <= done < SL["ImpactAt"] + step:
            for k in reversed(range(len(self.copies))):
                then = done - (k + 1) * step
                if then >= SL["HangEnd"]:
                    self.weapon(page, x, feet, slam_angle(then, self.ground), self.copies[k])
        self.weapon(page, x, feet, a)
        if glint is not None and SL["FirstGlint"] <= done < SL["HangEnd"]:
            f = min(SD["GlintFrames"] - 1, int((done - SL["FirstGlint"]) / (SL["HangEnd"] - SL["FirstGlint"]) * SD["GlintFrames"]))
            hx, hy = self.head(x, feet, a, self.end * 0.94)
            star = glint.crop((0, f * (SD["Glint"] + 2), SD["Glint"], f * (SD["Glint"] + 2) + SD["Glint"]))
            blit(page, star, hx - SD["Glint"] / 2, hy - SD["Glint"] / 2, 1, True)
        who.draw_arm(page, x, feet, a)


NIGHT = ((20, 24, 52), (66, 74, 120))


def slammers():
    """The weapons that slam: name, ticks a use, how it slams."""
    J = "Content/Junkyard/Weapons/"
    amber = ImageOps.mirror(Image.open("Content/Secrets/WellPreserved/AmberHammer.png").convert("RGBA"))
    cog = Image.open("Content/CogCultists/Weapons/Cogwrench.png").convert("RGBA")
    return [("Metal Wrench", 30, Slammer(Image.open(J + "MetalWrench.png").convert("RGBA"), look("Steel"), 0, 78, 14, 1.1)),
            ("Macuahuitl", 25, Slammer(Image.open(J + "Macuahuitl.png").convert("RGBA"), look("Ember"), 12, 91, 15, 1.1)),
            ("Jade Macuahuitl", 36, Slammer(Image.open(J + "JadeMacuahuitl.png").convert("RGBA"), look("Jade"), 15, 103, 14, 1.1)),
            ("Cogwrench", 32, Slammer(cog, look("Soul"), 20, 82.3, 28, 1.1)),
            ("Amber Hammer, fully charged", 60, Slammer(amber, look("Amber"), 32, 128, 35, 1, up=(amber.width - 43, 146), copies=(0.4, 0.24, 0.11)))]


def slams(args):
    w, h, floor = 316, 226, 178
    glint = Image.open("Assets/Effects/SlamGlint.png").convert("RGBA")
    who = Fighter(args)
    set_ = slammers()
    old = {"Metal Wrench": Slammer(Image.open(args.before + "/MetalWrench.png").convert("RGBA"), look("Steel"), 0, 78, 14, 1.1, copies=(0.42, 0.26, 0.12))} if args.before else {}
    fields = [Ground(args, w, h, floor) for _ in range(6)]
    marks = {}
    frames = []
    total = 300
    olds = const_old()
    for t in range(total):
        page = Image.new("RGBA", (w * 3 + 8, h * 2 + 4), (18, 16, 26, 255))
        for n in range(6):
            cell = sky(w, h, NIGHT if n >= 3 else SKY)
            g = fields[n]
            if n == 0:
                name, use, s = "Metal Wrench, before", 30, old.get("Metal Wrench", set_[0][2])
            else:
                name, use, s = set_[n - 1]
            cycle = use + (18 if n < 5 else 24)
            hold = 40 if n == 5 else 0
            u = t % (cycle + hold)
            at = int(use * 0.235)
            u = u if u < at or not hold else at if u < at + hold else u - hold
            u = min(u, use)
            done, x, feet = u / use, 122 if n < 5 else 132, floor
            if n == 0:
                a = old_angle(done, s.ground, olds)
                who.draw_under(cell, x, feet)
                g.draw(cell)
                if olds["HangEnd"] <= done < olds["ImpactAt"] + 1 / use:
                    for k in (2, 1, 0):
                        then = done - (k + 1) / use
                        if then >= olds["HangEnd"]:
                            s.weapon(cell, x, feet, old_angle(then, s.ground, olds), s.copies[k])
                who.draw_under(cell, x, feet)
                s.weapon(cell, x, feet, a)
                who.draw_arm(cell, x, feet, a)
            else:
                prev = marks.get(n, 0)
                prev = 0 if done < prev else prev                                      # a new swing
                if prev < SL["ImpactAt"] <= done:
                    g.strike(s.lk, min(w - 20, s.head(x, feet, s.ground)[0]), 1.7 if n == 5 else 1.0)
                marks[n] = done
                g.tick()
                g.draw(cell)
                s.draw(cell, who, x, feet, done, 1 / use, None if n == 5 else glint)
            words(cell, w / 2, 8, name, CREAM, 14)
            page.paste(cell, (n % 3 * (w + 4), n // 3 * (h + 4)))
        if t % 2 == 0:
            frames.append(page.convert("RGB"))
    base.write(args, frames, "weapon-slams", 6, 2, 160)


def const_old():
    """The curve as it was until 0.91.0."""
    return {"LiftEnd": 0.2, "HangEnd": 0.26, "ImpactAt": 0.42, "BounceEnd": 0.54, "RaisedAngle": -2.7, "HangDrift": 0.06, "BounceLift": 0.14}


def old_angle(done, ground, o):
    if done < o["LiftEnd"]:
        return ground + (o["RaisedAngle"] - ground) * (1 - (1 - phase(done, 0, o["LiftEnd"])) ** 3)
    if done < o["HangEnd"]:
        return o["RaisedAngle"] - o["HangDrift"] * phase(done, o["LiftEnd"], o["HangEnd"])
    if done < o["ImpactAt"]:
        a = o["RaisedAngle"] - o["HangDrift"]
        return a + (ground - a) * phase(done, o["HangEnd"], o["ImpactAt"]) ** 3
    if done < o["BounceEnd"]:
        return ground - o["BounceLift"] * math.sin(math.pi * phase(done, o["ImpactAt"], o["BounceEnd"]))
    return ground


# ---------------------------------------------------------------- a generated data file's numbers
def data(path):
    return {k: int(v) for k, v in re.findall(r"(\w+) = (-?\d+)[,;]", open(path, encoding="utf-8-sig").read())}


# ---------------------------------------------------------------- the Jade Loong, before and now
LD = data("Content/Research/Summons/JadeLoongRigData.cs")


def loong(args):
    w, h = 470, 330
    rows_ = [int(v) for v in re.search(r"Row = \{ ([\d, ]+) \}", open("Content/Research/Summons/JadeLoongRigData.cs", encoding="utf-8-sig").read()).group(1).split(",")]
    body, heads, glow = (Image.open("Content/Research/Summons/JadeLoong%s.png" % n).convert("RGBA") for n in ("", "_Head", "_Glow"))
    before = Image.open(args.before + "/JadeLoong.png").convert("RGBA")
    neck, sway = (const("Content/Research/Summons/JadeSpirit.cs", n)[n] for n in ("LoongNeck", "LoongSway"))
    foe = V(args, "NPC_2")

    def way(t):                                                                        # the head's line: a long loop, then a pass at an enemy
        a = t / 240 * math.tau
        return w / 2 + math.cos(a) * 150, h / 2 + 10 + math.sin(a * 2) * 84 + math.sin(a) * 18

    class Worm:
        def __init__(self, count, gap, lead):
            self.gap, self.lead = gap, lead
            self.p = [way(-k * 2.2) for k in range(count)]

        def step(self, t):
            (x1, y1), (x0, y0) = way(t), way(t - 1)
            d = math.hypot(x1 - x0, y1 - y0) or 1
            self.v = ((x1 - x0) / d, (y1 - y0) / d)
            self.head = (x1, y1)
            self.p[0] = (x1 - self.v[0] * self.lead, y1 - self.v[1] * self.lead)
            for k in range(1, len(self.p)):
                dx, dy = self.p[k][0] - self.p[k - 1][0], self.p[k][1] - self.p[k - 1][1]
                d = math.hypot(dx, dy) or 1
                self.p[k] = (self.p[k - 1][0] + dx / d * self.gap, self.p[k - 1][1] + dy / d * self.gap)

    new, old = Worm(LD["Pieces"], LD["Spacing"], neck), Worm(8, 16, 0)
    ox, oy = way(150)
    frames = []
    for t in range(-300, 480):
        new.step(t)
        old.step(t)
        if t < 0 or t % 3:
            continue
        page = Image.new("RGBA", (w * 2 + 4, h), (18, 16, 26, 255))
        for side in range(2):
            c = sky(w, h, ((58, 92, 160), (150, 190, 226)))
            e = foe.crop((0, 0, foe.width, foe.height // 2))
            blit(c, e, ox + 10 - e.width / 2, oy - e.height / 2)
            heading = lambda dx, dy: round(math.atan2(dy, dx) / math.tau * 32) % 32                                                      # noqa: E731
            if side == 0:
                for k in range(7, -1, -1):
                    f = old.v if k == 0 else (old.p[k - 1][0] - old.p[k][0], old.p[k - 1][1] - old.p[k][1])
                    kind = 0 if k == 0 else 3 if k == 7 else 2 if k in (2, 5) else 1
                    n = heading(*f)
                    blit(c, before.crop((n * 62, kind * 62, n * 62 + 60, kind * 62 + 60)), old.p[k][0] - 30, old.p[k][1] - 30)
            else:
                swim, last_, swum = t * 0.17, new.head, []
                for k, p in enumerate(new.p):
                    dx, dy = last_[0] - p[0], last_[1] - p[1]
                    d = math.hypot(dx, dy) or 1
                    last_ = p
                    s_ = math.sin(swim - k * 0.72) * sway * min(1, k / 5)
                    swum.append((p[0] - dy / d * s_, p[1] + dx / d * s_))
                for k in range(len(swum) - 1, 0, -1):
                    n = heading(swum[k - 1][0] - swum[k][0], swum[k - 1][1] - swum[k][1])
                    row = rows_[k] + ((t // 7 + (2 if k == LD["Hind"] else 0)) % LD["Strokes"] if k in (LD["Fore"], LD["Hind"]) else 0)
                    st, ce = LD["Stride"], LD["Cell"]
                    blit(c, body.crop((n * st, row * st, n * st + ce, row * st + ce)), swum[k][0] - ce / 2, swum[k][1] - ce / 2)
                n = heading(*new.v)
                bites = math.hypot(swum[0][0] - ox, swum[0][1] - oy) < 110
                line = (32 // LD["HeadColumns"] if bites else 0) + n // LD["HeadColumns"]
                st, ce = LD["HeadStride"], LD["HeadCell"]
                box = (n % LD["HeadColumns"] * st, line * st, n % LD["HeadColumns"] * st + ce, line * st + ce)
                blit(c, heads.crop(box), swum[0][0] - ce / 2, swum[0][1] - ce / 2)
                blit(c, glow.crop(box), swum[0][0] - ce / 2, swum[0][1] - ce / 2, 1, True)
            words(c, w / 2, 8, ("Before", "Now")[side], CREAM, 16)
            page.paste(c, (side * (w + 4), 0))
        frames.append(page.convert("RGB"))
    base.write(args, frames, "summon-jade-loong", 6)


# ---------------------------------------------------------------- the Metal Wrench
def wrench(args):
    new, old = Image.open("Content/Junkyard/Weapons/MetalWrench.png").convert("RGBA"), Image.open(args.before + "/MetalWrench.png").convert("RGBA")
    page = Image.new("RGB", (900, 420), (44, 46, 66))
    page.paste((150, 190, 232), (450, 0, 900, 420))
    for side in range(2):
        for im, x, name in ((old, 20, "before"), (new, 180, "now")):
            z = 3 if im is new else 2
            big = im.resize((im.width * z, im.height * z), Image.NEAREST)
            page.paste(big, (x + 450 * side, 70 + (216 - big.height) // 2), big)
            words(page, x + 450 * side + big.width / 2, 24, name, CREAM, 16)
            page.paste(im, (x + 450 * side + big.width // 2 - 34, 320), im)
    page.save("%s/%s_weapon-metal-wrench.png" % (args.out, base.DATE))


PARTS = {"slams": slams, "loong": loong, "wrench": wrench}

if __name__ == "__main__":
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--vanilla", required=True)
    ap_.add_argument("--trace", action="append", default=[])
    ap_.add_argument("--only", default=",".join(PARTS))
    ap_.add_argument("--before", help="where the sprites as they were until 0.91.0 are (MetalWrench.png, JadeLoong.png)")
    ap_.add_argument("--out", default="docs/media")
    ap_.add_argument("--contacts")
    a = ap_.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for part in a.only.split(","):
        PARTS[part](a)
