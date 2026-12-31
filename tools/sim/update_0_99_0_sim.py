"""0.99.0's previews (D5). Run from the repo root:

    python -P tools/sim/update_0_99_0_sim.py --vanilla DIR --dump DIR [--bench EXE] [--only spawn,saw] [--out DIR] [--contacts DIR]

--vanilla: vanilla's textures as PNG (tools/fx-bench, mode xnb). --dump: where tools/server-test left its worlds and recordings (region_*.json, names_*.json, trace_*.jsonl).
--bench: tools/fx-bench's program, for what the mod's own shaders draw.
"""
import argparse
import json
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_87_0_sim as base  # noqa: E402
import update_0_92_0_sim as prev  # noqa: E402
from region import Region  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_91_0_sim import Pops, Specks  # noqa: E402

base.DATE = "2026-12-30"
CREAM = (244, 232, 200)
STONE = "Content/Secrets/FundamentalStoneTile"


class Place(Region):
    """A piece of a real new world out of doors (Batch99's `Picture`): vanilla's tiles and the mod's, trees with their tops, the forest behind."""

    def __init__(self, args, name):
        super().__init__(os.path.join(args.dump, "region_%s.json" % name), args.vanilla)
        self.more = json.load(open(os.path.join(args.dump, "names_%s.json" % name)))
        self.names = {int(k): v.replace("Cogpunk/", "", 1) for k, v in self.more["tiles"].items()}

    def sky(self, w, h, ground, shift=0):
        im = Image.new("RGBA", (w, h))
        d = ImageDraw.Draw(im)
        for y in range(h):
            k = y / h
            d.line((0, y, w, y), fill=(int(66 + 70 * k), int(110 + 60 * k), int(212 + 30 * k), 255))
        for n, up, slow in ((7, 330, 0.1), (8, 250, 0.2), (9, 200, 0.3), (10, 150, 0.45), (11, 110, 0.6)):
            t = self.load("%s/Background_%d.png" % (self.vanilla, n))
            for x in range(-int(shift * slow) % t.width - t.width, w, t.width):
                im.alpha_composite(t.crop((max(0, -x), 0, min(t.width, w - x), min(t.height, max(0, h - ground + up)))), (max(0, x), ground - up))
        return im

    def tiles(self, x0, y0, w, h):
        """The tiles from (x0, y0) on, without the Fundamental Stone (that comes awake while one looks)."""
        im = Image.new("RGBA", (w * 16, h * 16))
        tops = []
        for j in range(h):
            for i in range(w):
                c = self.at(x0 + i, y0 + j)
                if not c or c[0] < 0:
                    continue
                k, px, py = c[0], i * 16, j * 16
                if k in self.names:
                    if self.names[k].endswith("FundamentalStoneTile"):
                        continue
                    im.alpha_composite(self.load(self.names[k] + ".png").crop((c[1], c[2], c[1] + 16, c[2] + 16)), (px, py))
                    lit = self.load(self.names[k] + "_Glow.png")
                    if lit:
                        im.alpha_composite(lit.crop((c[1], c[2], c[1] + 16, c[2] + 16)), (px, py))
                    continue
                t = self.load("%s/Tiles_%d.png" % (self.vanilla, k))
                if not t:
                    continue
                if k == 5:                                                  # a tree: 20 px pieces, and at its end its top
                    if c[1] >= 22 and c[2] >= 198:
                        if c[1] == 22:
                            tops.append((px, py, (c[2] - 198) // 22))
                        continue
                    im.alpha_composite(t.crop((c[1], c[2], c[1] + 20, c[2] + 20)).crop((max(0, 2 - px), max(0, 2 - py), 20, 20)), (max(0, px - 2), max(0, py - 2)))
                    continue
                tall, dy = {3: (20, -2), 73: (32, -14)}.get(k, (16, 0))
                s = t.crop((c[1], c[2], c[1] + 16, c[2] + tall))
                if c[7] == 9:
                    half = Image.new("RGBA", s.size)
                    half.paste(s.crop((0, 0, 16, 8)), (0, 8))
                    s = half
                elif c[7] > 0:
                    q = s.load()
                    for v in range(16):
                        for u in range(16):
                            a, b = u // 2, v // 2
                            if {1: b < a, 2: b < 7 - a, 3: b > 7 - a, 4: b > a}[c[7]]:
                                q[u, v] = (0, 0, 0, 0)
                if py + dy >= 0:
                    im.alpha_composite(s, (px, py + dy))
        t = self.load("%s/Tree_Tops_0.png" % self.vanilla)
        for px, py, k in tops:
            x, y = px + 8 - 40, py + 16 - 80
            im.alpha_composite(t.crop((k % 3 * 82, 0, k % 3 * 82 + 80, 80)).crop((max(0, -x), max(0, -y), 80, 80)), (max(0, x), max(0, y)))
        return im


def added(im, light, x, y, k=1.0):
    """Light laid onto a picture: its colours added, `k` of them."""
    box = (max(0, x), max(0, y), min(im.width, x + light.width), min(im.height, y + light.height))
    if box[2] <= box[0] or box[3] <= box[1]:
        return
    piece = Image.new("RGB", light.size)
    piece.paste(light.convert("RGB").point(lambda c: int(c * k)), (0, 0), light.getchannel("A") if light.mode == "RGBA" else None)
    im.paste(ImageChops.add(im.crop(box).convert("RGB"), piece.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))), box[:2])


HALO = None


def halo(im, x, y, w, h, colour, k):
    """SoftHalo, stretched to w x h round (x, y), added."""
    global HALO
    HALO = HALO or Image.open("Assets/Effects/SoftHalo.png").convert("RGBA")
    if k <= 0.01:
        return
    t = HALO.resize((max(1, int(w)), max(1, int(h))), Image.BILINEAR)
    r, g, b, a = t.split()
    lit = Image.merge("RGB", [ImageChops.multiply(ch, a).point(lambda v, c=c: int(v * c / 255 * k)) for ch, c in zip((r, g, b), colour)])
    added(im, lit, int(x - w / 2), int(y - h / 2))


def stone_cells(sheet, style):
    """Fundamental Stone `style`, whole, out of its tiles."""
    t = Image.open(sheet).convert("RGBA")
    im = Image.new("RGBA", (64, 96))
    for i in range(4):
        for j in range(6):
            im.paste(t.crop((style * 72 + i * 18, j * 18, style * 72 + i * 18 + 16, j * 18 + 16)), (i * 16, j * 16))
    return im


def spawn(args):
    """The stone by the spawn point: sealed; the Moon Lord falls and its shield breaks; a touch, and it wakes."""
    p = Place(args, args.world)
    sx, sy = p.more["stone"]
    px, py = p.more["spawn"]
    w, h = 46, 25
    x0, y0 = min(sx, px) - 16, sy - 13
    ground = (sy + 6 - y0) * 16
    back = p.sky(w * 16, h * 16, ground, x0 * 16)
    back.alpha_composite(p.tiles(x0, y0, w, h))
    body, blue, gold = (stone_cells(STONE + s + ".png", 3) for s in ("", "_Glow", "_Awake"))
    shield = Image.open("Content/Secrets/FundamentalShield.png").convert("RGBA")
    guide = Image.open("%s/NPC_22.png" % args.vanilla).convert("RGBA").crop((0, 0, 40, 56))
    at = ((sx - x0) * 16, (sy - y0) * 16)
    feet = (px - x0) * 16 + 8
    side = 1 if sx > px else -1
    beat, touch, end = 170, 330, 510
    rng, sparks, frames = random.Random(5), [], []
    goal = at[0] + 32 - side * 44
    for t in range(0, end, 3):
        im = back.copy()
        awake = max(0.0, min(1.0, (t - touch) / 24)) if t >= touch else 0.0
        im.alpha_composite(body, at)
        k = 0.85 + 0.15 * math.sin(t / 60 * 1.57 + 3.9)
        for lit, a in ((blue, 1 - awake), (gold, awake)):
            if a > 0:
                q = lit.copy()
                q.putalpha(q.getchannel("A").point(lambda v, a=a: int(v * a * k)))
                im.alpha_composite(q, at)
        halo(im, at[0] + 32, at[1] + 44, 190, 190, (40, 80, 170) if awake < 0.5 else (190, 140, 50), 0.30 * k + (0.5 * max(0, 1 - (t - touch) / 30) if t >= touch else 0))
        step = max(0.0, min(1.0, (t - beat - 40) / 90))
        who = feet + (goal - feet) * step
        walking = 0 < step < 1
        man = base.person(args, 0, side, 7 + t // 5 % 12 if walking else 5)
        im.alpha_composite(guide if side > 0 else ImageOps.mirror(guide), (int(feet - side * 90 - 20), ground - 54))
        im.alpha_composite(man, (int(who - man.width / 2), ground - man.height + (4 if man.height == 56 else 2)))
        if t < beat:
            f = shield.crop((0, t // 6 % 6 * 138, 132, t // 6 % 6 * 138 + 136))
            added(im, f, at[0] - 34, at[1] - 40, 0.55 * (0.8 + 0.2 * math.sin(t / 60 * 2.4)) * 1.5)
        elif t < beat + 3:
            for _ in range(60):
                a = rng.uniform(0, math.tau)
                sparks.append([at[0] + 32 + 60 * math.cos(a), at[1] + 48 + 68 * math.sin(a), math.cos(a) * rng.uniform(2, 6), math.sin(a) * rng.uniform(2, 6), rng.randrange(20, 44), (198, 189, 255)])
        if touch <= t < touch + 3:
            for _ in range(36):
                sparks.append([at[0] + rng.uniform(-6, 70), at[1] + rng.uniform(0, 96), rng.uniform(-1, 1), -rng.uniform(1, 4), rng.randrange(26, 54), (255, 214, 110)])
        d = ImageDraw.Draw(im)
        for s in sparks:
            s[0], s[1], s[4] = s[0] + s[2] * 1.5, s[1] + s[3] * 1.5, s[4] - 3
            if s[4] > 0:
                x, y = int(s[0]) // 2 * 2, int(s[1]) // 2 * 2
                d.rectangle((x, y, x + 3, y + 3), fill=s[5])
        sparks = [s for s in sparks if s[4] > 0]
        if beat <= t < beat + 9:
            halo(im, at[0] + 32, at[1] + 48, 300, 300, (190, 180, 255), 0.9 * (1 - (t - beat) / 9))
        frames.append(im.convert("RGB"))
    said = lambda k: "A new world: the fifth stone stands by the spawn point, sealed" if k * 3 < beat else "The Moon Lord has fallen: its shield breaks" if k * 3 < touch else "Touched, it wakes. All five, in the poem's order"  # noqa: E731
    base.write(args, base.strip(frames, said, 15), "stone-at-spawn", 6)


# ---- the Fel Firesaw (SawSword, FiresawLayer, FelFiresaw) ----------------------------------------------------------------------------------------------------------------------------------------
WEAPONS = "Content/Mechanist/Weapons/"


def numbers(path):
    """The constants of a C# file: `Name = 1.5f`."""
    import re
    return {k: float(v) for k, v in re.findall(r"\b([A-Z]\w+) = (-?[\d.]+)f?\b", open(path, encoding="utf-8-sig").read())}


def swing(done, up, K):
    """SawSword.SwingAngle."""
    phase = lambda a, b: min(1.0, max(0.0, (done - a) / (b - a)))          # noqa: E731
    out = lambda q: 1 - (1 - q) ** 3                                       # noqa: E731
    both = lambda q: 4 * q ** 3 if q < 0.5 else 1 - (-2 * q + 2) ** 3 / 2    # noqa: E731
    a, b, s = (K["Low"], K["High"], -1) if up else (K["High"], K["Low"], 1)
    start, over = a - s * K["PullBack"], b + s * K["Overshoot"]
    if done < K["WindEnd"]:
        return a + (start - a) * out(phase(0, K["WindEnd"]))
    if done < K["SlashEnd"]:
        return start + (b - start) * both(phase(K["WindEnd"], K["SlashEnd"]))
    if done < K["OverEnd"]:
        return b + (over - b) * out(phase(K["SlashEnd"], K["OverEnd"]))
    return over + (b - over) * both(phase(K["OverEnd"], K["SettleEnd"]))


def cells(name, high):
    im = Image.open(WEAPONS + name + ".png").convert("RGBA")
    return [im.crop((0, y, im.width, y + high)) for y in range(0, im.height - high + 1, high + 2)]


def laid(page, im, pivot, at, angle, scale=1.0, alpha=1.0, add=False):
    """prev.turned, at a scale."""
    if scale != 1.0:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.NEAREST)
        pivot = (pivot[0] * scale, pivot[1] * scale)
    prev.turned(page, im, pivot, at, angle, alpha, add)


def saw(args):
    """Two plain cuts, then two of cursed fire, at two suits of armor."""
    K, F = numbers(WEAPONS + "SawSword.cs"), numbers(WEAPONS + "FelFiresaw.cs")
    size, hot_size, use = int(F["Size"]), int(F["FireSize"]), int(F["UseTime"])
    body, glow, fire = cells("FelFiresawSwing", size), cells("FelFiresawSwing_Glow", size), cells("FelFiresawFire", hot_size)
    trail, trail_hot, burn = cells("FelFiresawTrail", 112), cells("FelFiresawTrailFire", 146), cells("FelFiresawBurn", 146)
    w, h, floor, x = 560, 330, 270, 190
    who, ground = prev.Fighter(args), prev.Ground(args, w, h, floor)
    back = prev.sky(w, h, ((20, 24, 46), (62, 58, 92)))
    sheet = Image.open("%s/NPC_140.png" % args.vanilla).convert("RGBA")
    foe = [sheet.crop((0, k * sheet.height // 15, sheet.width, (k + 1) * sheet.height // 15)) for k in range(15)]
    pops, specks, frames, foes = Pops(), Specks(9), [], [[290.0, 0, 0.0], [336.0, 0, 0.0]]
    scale, rng, left = 1.1, random.Random(4), None
    cuts = [False, False, False, True, True, True]
    pose = lambda f: (who.hand(x, floor, f), f)                             # noqa: E731
    for t in range(len(cuts) * use):
        n, k = divmod(t, use)
        burning, up, done = cuts[n], n % 2 == 1, k / use
        angle = lambda q: swing(max(0.0, q / use), up, K)                   # noqa: E731,B023
        f = angle(k)
        page = back.copy()
        ground.tick()
        ground.draw(page)
        for i, e in enumerate(foes):                                        # the suits of armor: thrown back a little, burning
            e[0], e[2] = e[0] + e[2], e[2] * 0.82
            e[1] = max(0, e[1] - 1)
            im = foe[1 + (t // 9 + i * 3) % 14]
            page.alpha_composite(im, (int(e[0] - im.width / 2), floor - im.height + 4))
            if e[1]:
                halo(page, e[0], floor - 24, 70, 80, (90, 230, 20), 0.35)
                for _ in range(2):
                    specks.add(e[0] + rng.uniform(-14, 14), floor - rng.uniform(4, 44), rng.uniform(-0.4, 0.4), -rng.uniform(0.8, 2.4), 18, rng.choice(((178, 240, 0), (118, 228, 0), (62, 214, 2))), 0.0, 3)
                if e[1] % 30 == 0:
                    pops.add(e[0], floor - 58, 12, (150, 235, 60), 14)
        who.draw_under(page, x, floor)
        frame = t // 2 % 6
        if left and t - left[0] < 18:
            q = burn[min(7, (t - left[0]) * 8 // 18)]
            size_of = (10 + 123 * scale) / 133
            laid(page, q if left[3] else ImageOps.flip(q), (114, 140 if left[3] else 6), left[1], left[2], size_of, 0.62, True)
        if K["WindEnd"] <= done < K["OverEnd"]:
            old = angle(k - 3)
            span = abs(f - old)
            if span >= 0.2:
                j = min(6, max(1, int(span / math.radians(24) + 0.5))) - 1
                (hx, hy), _ = pose(f)
                at = (hx - 10 * math.cos(f), hy - 10 * math.sin(f))
                down = f > old
                sheet, px, py, high, far = (trail_hot, 114, 140, 146, 123) if burning else (trail, 88, 106, 112, 90)
                q = sheet[j]
                laid(page, q if down else ImageOps.flip(q), (px, py if down else high - py), at, f, (10 + far * scale) / (10 + far), 0.5 * min(1, max(0.35, span / 1.4)), True)
            for g in (3, 2, 1):
                if (k - g) / use < K["WindEnd"] - 0.05:
                    continue
                o = angle(k - g)
                laid(page, body[frame], (F["GripX"], F["GripY"]), who.hand(x, floor, o), o + math.pi / 4, scale, (0.45, 0.28, 0.13)[g - 1])
                if burning:
                    laid(page, fire[frame], (F["GripX"], F["FireGripY"]), who.hand(x, floor, o), o + math.pi / 4, scale, (0.45, 0.28, 0.13)[g - 1])
        hand = who.hand(x, floor, f)
        if burning:
            halo(page, hand[0] + 60 * math.cos(f), hand[1] + 60 * math.sin(f), 230, 230, (80, 220, 20), 0.30)
        for sheet, py in ((body, F["GripY"]), (glow, F["GripY"])) + (((fire, F["FireGripY"]),) if burning else ()):
            laid(page, sheet[frame], (F["GripX"], py), hand, f + math.pi / 4, scale)
        who.draw_arm(page, x, floor, f)
        was = (k - 1) / use
        if burning and was < K["SlashEnd"] <= done:
            left = (t, (hand[0] - 10 * math.cos(f), hand[1] - 10 * math.sin(f)), f, not up)
        if was < 0.42 <= done:                                              # the blade is among them
            reach = 10 + (F["FireReach"] if burning else F["Reach"]) * scale
            for i, e in enumerate(foes):
                if e[0] - 12 < x + reach:
                    pops.add(e[0] + 10 * i, floor - 62 - 20 * i, round(92 * rng.uniform(0.88, 1.12)) - 14, CREAM)
                    e[1], e[2] = 150 if burning else e[1], 2.2
                    for _ in range(9):
                        specks.add(e[0] + rng.uniform(-8, 8), floor - 26 + rng.uniform(-12, 12), rng.uniform(-3, 3), rng.uniform(-3.4, 1), 16, rng.choice(((224, 230, 236), (178, 240, 0) if burning else (159, 163, 175))), 0.14, 2)
        pops.tick()
        specks.tick()
        specks.draw(page)
        pops.draw(page)
        if t % 3 == 0:
            frames.append(page.convert("RGB"))
    said = lambda k: "Left click: 4 steam a cut" if k * 3 < use * 3 else "Right click: cursed fire, 2.5 tiles further, 10 steam"       # noqa: E731
    base.write(args, base.strip(frames, said, 15), "mechanist-fel-firesaw", 5)


# ---- the Irradiated Scales (what 0.100.0's previews of their chain are drawn with) ----------------------------------------------------------------------------------------------------------
SCALES, ITEMS = "Content/DisposalFacility/Scales/", "Content/DisposalFacility/Items/"
SEAT = ((10, 44), (8, 38), (6, 29), (6, 18), (9, 9))
KEPT = {}


def kept(key, make):
    if key not in KEPT:
        KEPT[key] = make()
    return KEPT[key]


def faded(im, k):
    out = im.copy()
    out.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    return out


def crest(page, x, floor, lit, flash=0.0, burning=False, step=False):
    """IrradiatedScalesLayer: behind their wearer's back, who faces right."""
    worn = kept("worn", lambda: Image.open(ITEMS + "IrradiatedScales_Worn.png").convert("RGBA"))
    row, x0, y0 = 2 if burning else 1 if step else 0, int(round(x)) - 20, int(round(floor)) - 54
    page.alpha_composite(worn.crop((0, row * 66, 52, row * 66 + 64)), (x0 - 12, y0 - 8))
    for q, a in enumerate(lit):
        if a > 0:
            size = (46 if burning else 34) + 46 * flash
            halo(page, x0 + SEAT[q][0], y0 + SEAT[q][1], size, size, (80, 210, 10), a * (0.42 if burning else 0.30))
            page.alpha_composite(faded(worn.crop(((q + 1) * 54, row * 66, (q + 1) * 54 + 52, row * 66 + 64)), a), (x0 - 12, y0 - 8))


def gutter(left, clock, q):
    """IrradiatedScalesPlayer.Lit while they burn."""
    if left > 90:
        return 1.0
    gone = 1 - max(0, left) / 90
    return max(0.0, min(1.0, 1 - gone * 0.75 + 0.25 * math.sin(clock * 0.55 + q * 1.9)))


def hall(w, h, floor):
    """The repository's concrete, its seams, a hazard line, the slab they stand on."""
    im = Image.new("RGBA", (w, h), (24, 30, 32, 255))
    d = ImageDraw.Draw(im)
    for j in range(floor // 48 + 1):
        for i in range(-1, w // 96 + 2):
            x = i * 96 + (48 if j % 2 else 0)
            y = floor - (j + 1) * 48
            d.rectangle((x, y, x + 93, y + 45), fill=(28, 36, 37) if (i * 7 + j * 3) % 5 else (31, 40, 40))
            d.rectangle((x, y, x + 93, y + 1), fill=(37, 47, 47))
    for i in range(-1, w // 32 + 2):
        d.polygon([(i * 32, floor - 58), (i * 32 + 16, floor - 58), (i * 32 + 8, floor - 50), (i * 32 - 8, floor - 50)], fill=(66, 60, 26))
    d.rectangle((0, floor, w, h), fill=(46, 58, 53))
    d.rectangle((0, floor, w, floor + 3), fill=(96, 124, 108))
    d.rectangle((0, floor + 4, w, floor + 5), fill=(30, 38, 35))
    for i in range(w // 48 + 1):
        d.rectangle((i * 48, floor + 6, i * 48 + 1, h), fill=(30, 38, 35))
    return im


class Glow:
    """What the mod's own shaders draw, asked of the bench beforehand and laid on where it belongs."""

    def __init__(self, args):
        from update_0_78_0_sim import Bench, NOISE, OMEGA
        self.b, self.tex, self.omega = Bench(args.bench), ((1, NOISE),), OMEGA

    def sun(self, radius, heat, age):
        size = (int(radius * 5) + 260) // 4 * 4
        key = "sun%d_%d_%d" % (radius * 10, heat * 100, age)
        for tech, blend in (("OmegaSun", "alpha"), ("OmegaSunLight", "additive")):
            self.b.ask(key + tech, self.omega, tech, size, size, blend, self.tex, uQuad=(size, size), uTime=age / 60, uHalf=max(1, radius), uOpen=1, uCalm=0, uHeat=heat)
        return key, "OmegaSun", "OmegaSunLight", (size / 2, size / 2)

    def lay(self, page, got, x, y, solid=True, light=True):
        key, fire, lit, at = got
        x, y = int(round((x - at[0]) / 2)) * 2, int(round((y - at[1]) / 2)) * 2
        if light:
            added(page, self.b.get(key + lit).convert("RGB"), x, y)
        if solid:
            im = self.b.get(key + fire).convert("RGBA")
            page.alpha_composite(im.crop((max(0, -x), max(0, -y), im.width, im.height)), (max(0, x), max(0, y)))

    def lay_ray(self, page, got):
        key, (ax, ay), (dx, dy) = got
        sx, sy = ax - dx * 80, ay - dy * 80
        for tech, add in (("RayLight", True), ("Ray", False)):
            im = self.b.get(key + tech).convert("RGBA").transform(page.size, Image.AFFINE, (dx, dy, -(sx * dx + sy * dy), -dy, dx, -(-sx * dy + sy * dx) + 100), Image.NEAREST)
            if add:
                added(page, im.convert("RGB"), 0, 0)
            else:
                page.alpha_composite(im)


def gunner(args, page, who, x, floor, aim, kick, lit, flash, burning):
    """Somebody in the light of their scales, with a Chain Gun."""
    crest(page, x, floor, lit, flash, burning)
    who.draw_under(page, x, floor)
    gun = kept("gun", lambda: Image.open("%s/Item_1929.png" % args.vanilla).convert("RGBA"))
    hx, hy = who.hand(x, floor, aim)
    prev.turned(page, gun, (18, gun.height // 2 + 2), (hx - kick * math.cos(aim), hy - kick * math.sin(aim)), aim)
    who.draw_arm(page, x, floor, aim)
    return hx + 44 * math.cos(aim), hy + 44 * math.sin(aim)


def beetle(k, face=-1):
    def make():
        im = Image.new("RGBA", (120, 68))
        for plane in ("_Far", "", "_Near", "_Glow"):
            im.alpha_composite(Image.open("Content/Jungle/NPCs/RhinoBeetle%s.png" % plane).convert("RGBA").crop((0, k * 70, 120, k * 70 + 68)))
        return im
    return kept(("beetle", k), make)


# ---- Coghaven's chests and the hook -----------------------------------------------------------------------------------------------------------------------------------------------------
CHEST = "Content/Coghaven/Tiles/CoghavenChestTile"


def chest(style, lid, tick, awake):
    """CoghavenChestTile as the game puts it together: her tails behind, vanilla's box of 2 x 2 tiles, what reaches over it, its lights. 96 x 84, the box at (32, 50)."""
    im = Image.new("RGBA", (96, 84))
    sheet = lambda n="": kept(("chest", n), lambda: Image.open(CHEST + n + ".png").convert("RGBA"))              # noqa: E731
    if style == 2 and awake:
        f = tick // 8 % 8
        t = faded(sheet("_Tails").crop((0, f * 62, 88, f * 62 + 60)), 0.62 + 0.10 * math.sin(tick * 0.05))
        im.alpha_composite(t, (32 + 16 - 44, 50 + 12 - 60))
    for c in (0, 1):
        for r in (0, 1):
            im.alpha_composite(sheet().crop((style * 36 + c * 18, lid * 38 + r * 18, style * 36 + c * 18 + 16, lid * 38 + r * 18 + (18 if r else 16))), (32 + c * 16, 50 + r * 16))
    cell = (style * 46, lid * 70, style * 46 + 44, lid * 70 + 68)
    im.alpha_composite(sheet("_Over").crop(cell), (26, 16))
    if lid == 0 and awake:
        im.alpha_composite(faded(sheet("_Lights").crop(cell), 0.86 + 0.14 * math.sin(tick * 0.07)), (26, 16))
    return im


def chests(args):
    """The three of them, three times their size: the plain one, the one Plantera's death and the Pagoda Key open, the vault Jadey sleeps on."""
    big, wide, h = 3, 256, 300
    w = wide * 3
    floor_ = Image.open("Content/Coghaven/Tiles/%s.png" % args.brick).convert("RGBA").crop((18, 18, 34, 34)).resize((48, 48), Image.NEAREST)
    top = Image.open("Content/Coghaven/Tiles/%s.png" % args.brick).convert("RGBA").crop((18, 0, 34, 16)).resize((48, 48), Image.NEAREST)
    back = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(back)
    for y in range(h):
        k = y / h
        d.line((0, y, w, y), fill=(int(30 + 20 * k), int(20 + 12 * k), int(30 + 10 * k), 255))
    wall = Image.open("Content/Coghaven/Walls/CinnabarPanelWallTile.png").convert("RGBA")
    for y in range(0, h, 48):                                                   # the palace's own panels, in the dark
        for x in range(0, w, 48):
            q = wall.crop((36 + 8, 36 + 8, 36 + 24, 36 + 24)).resize((48, 48), Image.NEAREST)
            back.paste(ImageChops.multiply(q.convert("RGB"), Image.new("RGB", q.size, (104, 88, 92))), (x, y))
    ground = h - 62
    for x in range(0, w, 48):
        back.alpha_composite(top, (x, ground))
        back.alpha_composite(floor_, (x, ground + 48))
    key, shine_ = (Image.open("Content/Coghaven/Items/PagodaKey%s.png" % n).convert("RGBA") for n in ("", "_Glow"))
    lid = lambda t, on, off: 0 if t < on or t >= off + 8 else 1 if t < on + 5 or t >= off else 2                 # noqa: E731
    unlock, wake, end = 168, 252, 372
    specks, rng, frames = Specks(2), random.Random(4), []
    for t in range(end):
        if t == unlock:
            for _ in range(34):
                specks.add(wide * 1.5 + rng.uniform(-40, 40), ground - 60 + rng.uniform(-40, 40), rng.uniform(-4, 4), rng.uniform(-5, 1), 34, rng.choice(((255, 214, 110), (118, 220, 162), (155, 163, 175))), 0.16, 4)
        if t == wake:
            for _ in range(40):
                a = rng.uniform(0, math.tau)
                specks.add(wide * 2.5 + 70 * math.cos(a), ground - 80 + 60 * math.sin(a), 3 * math.cos(a), 3 * math.sin(a) - 1, 36, rng.choice(((118, 220, 162), (196, 250, 214))), 0.0, 4)
        specks.tick()
        if t % 3:
            continue
        page = back.copy()
        states = ((0, lid(t, 48, 130), False), ((1, 0, True) if t < unlock else (0, lid(t, unlock + 14, 340), False)), (2, lid(t, wake + 24, 356), t < wake))
        for k, (style, open_, awake) in enumerate(states):
            x = int(wide * (k + 0.5))
            if awake:
                halo(page, x, ground - 60, 300, 260, (190, 110, 46) if style == 1 else (50, 170, 120), 0.45 + 0.08 * math.sin(t * 0.08))
            if open_ == 2:
                halo(page, x, ground - 70, 190, 130, (255, 206, 110) if k < 2 else (118, 220, 162), 0.5)
            im = chest(style, open_, t, awake)
            page.alpha_composite(im.resize((96 * big, 84 * big), Image.NEAREST), (x - 48 * big, ground - 82 * big))
        if 84 <= t < unlock:                                                    # the key comes down to its lock
            q = min(1.0, (t - 84) / 60)
            q = q * q * (3 - 2 * q)
            y = 60 + (ground - 96 - 60) * q
            halo(page, wide * 1.5, y, 120, 120, (255, 214, 110), 0.5)
            for im, a in ((key, 1.0), (shine_, 0.7 + 0.3 * math.sin(t * 0.2))):
                f = faded(im.resize((60, 100), Image.NEAREST), a * min(1.0, (t - 84) / 12))
                page.alpha_composite(f, (int(wide * 1.5 - 30), int(y - 50)))
        specks.draw(page)
        d = ImageDraw.Draw(page)
        for k, name in enumerate(("Pagoda Chest", "Coghaven's biome chest", "Jade Vault")):
            from PIL import ImageFont
            face = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 16)
            d.text((wide * (k + 0.5) + 1, 19), name, font=face, fill=(10, 8, 12), anchor="mm")
            d.text((wide * (k + 0.5), 18), name, font=face, fill=CREAM, anchor="mm")
        frames.append(page.convert("RGB"))
    said = lambda n: "The Pagoda Chest's roof goes up on its pistons" if n * 3 < 84 else "The Pagoda Key, once Plantera has fallen" if n * 3 < unlock + 40 else "The vault: her mask awake and her tails over it, until Jadey is beaten"       # noqa: E731
    base.write(args, base.strip(frames, said, 15), "coghaven-chests", 6)


def hook(args):
    """RustedHookProjectile: out at 13.5 px a tick, shut where it takes hold, and its owner after it at 13."""
    K = numbers("Content/MechArmy/Items/RustedHook.cs")
    w, h, floor = 520, 400, 360
    who, ground = prev.Fighter(args), prev.Ground(args, w, h, floor)
    back = prev.sky(w, h, ((20, 24, 46), (62, 58, 92)))
    stone = Image.open("%s/Tiles_1.png" % args.vanilla).convert("RGBA").crop((18, 18, 34, 34))
    ledges = ((372, 84), (70, 150))                                             # the lower left corner of a ledge three tiles wide
    for lx, ly in ledges:
        for i in range(5):
            for j in range(2):
                back.alpha_composite(stone, (lx - 32 + i * 16, ly - 32 + j * 16))
    claw = Image.open("Content/MechArmy/Items/RustedHookProjectile.png").convert("RGBA")
    claws = [claw.crop((0, k * 38, 34, k * 38 + 36)) for k in (0, 1)]
    link = Image.open("Content/MechArmy/Items/RustedHookChain.png").convert("RGBA")
    links = [link.crop((k * 14, 0, k * 14 + 12, 14)) for k in (0, 1)]
    specks, rng, frames, x, y, vy = Specks(3), random.Random(6), [], 150.0, float(floor), 0.0
    shots = [(20, ledges[0]), (118, ledges[1])]
    grab, state, holds = None, "none", 0
    for t in range(222):
        for at, (lx, ly) in shots:
            if t == at:
                grab, state, target = [x, y - 21], "out", (lx + 8, ly)
        if state == "out":
            dx, dy = target[0] - grab[0], target[1] - grab[1]
            n = math.hypot(dx, dy)
            step = min(n, K["LaunchSpeed"])
            grab[0], grab[1] = grab[0] + dx / n * step, grab[1] + dy / n * step
            if n <= K["LaunchSpeed"]:
                state = "holds"
                for _ in range(10):
                    specks.add(grab[0], grab[1] + 4, rng.uniform(-3, 3), rng.uniform(-1, 3), 18, rng.choice(((196, 104, 58), (183, 191, 202), (255, 199, 90))), 0.16, 2)
        elif state == "holds":
            dx, dy = grab[0] - x, grab[1] + 24 - (y - 21)
            n = math.hypot(dx, dy)
            if n > 14:
                x, y = x + dx / n * min(n, K["Pull"]), y + dy / n * min(n, K["Pull"])
                holds = t
            elif t - holds > 34:
                state, vy = "none", 0.0
        if state == "none" and y < floor:
            vy = min(10.0, vy + 0.4)
            y = min(float(floor), y + vy)
        specks.tick()
        if t % 3:
            continue
        page = back.copy()
        ground.tick()
        ground.draw(page)
        who.draw_under(page, x, y)
        if state != "none":
            hx, hy = x, y - 21
            dx, dy = hx - grab[0], hy - grab[1]
            n = max(1.0, math.hypot(dx, dy))
            turn = math.atan2(dy, dx) - math.pi / 2
            for k in range(int((n - 14) / 10) + 1):
                prev.turned(page, links[k % 2], (6, 7), (grab[0] + dx / n * (16 + k * 10), grab[1] + dy / n * (16 + k * 10)), turn)
            prev.turned(page, claws[1 if state == "holds" else 0], (17, 18), tuple(grab), turn)
            who.draw_arm(page, x, y, math.atan2(-dy, -dx))
        else:
            who.draw_arm(page, x, y, math.pi / 2)
        specks.draw(page)
        frames.append(page.convert("RGB"))
    icon = Image.open("Content/MechArmy/Items/RustedHook.png").convert("RGBA").resize((72, 84), Image.NEAREST)
    for f in frames:
        f.paste(icon, (w - 84, floor - 100), icon.getchannel("A"))
    base.write(args, base.strip(frames, lambda n: "Rusted Hook: 27 tiles of chain, one claw, 13 px a tick", 15), "mech-army-rusted-hook", 6)


# ---- the Tesla coils (TeslaCoilEntity, TeslaCoilArt, TeslaBolt) -------------------------------------------------------------------------------------------------------------------------
def dice(a, b):
    """TeslaCoilArt.Dice."""
    u = 0xFFFFFFFF
    h = ((2166136261 ^ (a & u)) * 16777619) & u
    h = ((h ^ (b & u)) * 16777619) & u
    h = ((h ^ (h >> 15)) * 2246822519) & u
    return h ^ (h >> 13)


class Lightning:
    """LightningFx.Arc through the mod's own shader."""

    def __init__(self, args, w, h):
        from update_0_78_0_sim import Bench, NOISE
        self.b, self.noise, self.w, self.h = Bench(args.bench), NOISE, w, h

    def ask(self, a, b, look, clock):
        sway, wide, glow, strands, forks, front, power, seed = look
        if power <= 0.01:
            return None
        m = sway + glow * 2.6 + (46 if forks > 0 else 12)
        x, y = int(math.floor(max(min(a[0], b[0]) - m, -60) / 2)) * 2, int(math.floor(max(min(a[1], b[1]) - m, -60) / 2)) * 2
        w, h = int(math.ceil((min(max(a[0], b[0]) + m, self.w + 60) - x) / 2)) * 2, int(math.ceil((min(max(a[1], b[1]) + m, self.h + 60) - y) / 2)) * 2
        key = "arc%s" % abs(hash((round(a[0], 1), round(a[1], 1), round(b[0], 1), round(b[1], 1), look, round(clock, 3))))
        self.b.ask(key, "Assets/Effects/MindArc.fxc", "Arc", w, h, "additive", ((1, self.noise),), uQuad=(w, h), uFrom=(a[0] - x, a[1] - y), uTo=(b[0] - x, b[1] - y), uTime=clock, uSeed=seed, uSway=sway, uWide=wide, uGlow=glow,
                   uStrands=strands, uForks=forks, uFront=front, uTail=1, uPower=power, uCalm=0, uHue=tuple(c / 255 for c in (118, 228, 0)), uCore=tuple(c / 255 for c in (246, 255, 214)))
        return key, x, y

    def lay(self, page, got):
        if got:
            added(page, self.b.get(got[0]).convert("RGB"), got[1], got[2])


def coil(args):
    """A coil of the data center, where it stands: ten seconds to charge (four times as fast here), somebody who comes too near, the stroke, and from the beginning again."""
    from center_view import COILS, View, coil_lights, ring
    v = View(os.path.join(args.dump, "region_center.json"), os.path.join(args.dump, "names_center.json"), args.vanilla)
    v.charge = None
    k = 2
    cx, cy = COILS[k]
    wide, high = 34, 19
    x0, y0 = cx - 13, cy - 15
    back = v.shot(x0, y0, wide, high, time=0.4).convert("RGB")
    w, h = back.size
    left, top = (cx - x0) * 16, (cy - 8 - y0) * 16
    crown, floor, who = (left + 24, top + 18), (cy + 1 - y0) * 16, cx * 131 + cy
    sheet = Image.open("Content/HellDataCenter/Coils/TeslaCoil_Lights.png").convert("RGBA")
    soft = Image.open("Assets/Effects/SoftHalo.png").convert("RGBA")
    devil = Image.open("%s/NPC_156.png" % args.vanilla).convert("RGBA")
    wings = [devil.crop((0, n * 100, 104, n * 100 + 100)) for n in range(5)]
    full, comes, struck, end = 150, 190, 262, 400
    box = (left, top, left + 48, top + 144)

    def where(t):
        """The devil's middle: in from the right; it stops within the coil's reach; thrown back by the stroke."""
        q = max(0.0, min(1.0, (t - comes) / 46))
        x = w + 70 + (left + 48 + 62 - w - 70) * (1 - (1 - q) ** 2)
        if t >= struck:
            x += 90 * (1 - math.exp(-(t - struck) / 14))
        return x, top + 52 + 6 * math.sin(t * 0.11)
    gap = lambda p: math.hypot(max(box[0] - p[0] - 26, 0, p[0] - 26 - box[2]), max(box[1] - p[1] - 26, 0, p[1] - 26 - box[3]))          # noqa: E731
    near = next(t for t in range(comes, struck) if gap(where(t)) <= 80)
    struck = near + 31
    charge = lambda t: min(1.0, t * 4 / 600) if t < struck else min(1.0, (t - struck) * 4 / 600)                                       # noqa: E731
    fx = Lightning(args, w, h)

    def arcs(t):
        """What lightning there is at a tick: (from, to, look), as TeslaCoilArt has it."""
        out, c, clock = [], charge(t), t / 60
        if c < 0.2 and not struck <= t < struck + 26:
            return out
        if c < 1:
            age, turn, at = t % 26, t // 26, min(4, int(c * 5))
            d = dice(who, turn)
            if at >= 1 and age < 9 and d & 3:
                q, side = (d >> 4) % at, 14 if d & 8 else -14
                y = lambda n: top + 103 - 16 * n                                  # noqa: E731
                out.append(((left + 24 + side, y(q)), (left + 24 + side * 0.9, y(q + 1)), (7, 1, 8, 1, 0, 1, 0.9 * (1 - age / 9), d % 89)))
        else:
            for n in range(3):
                lasts = 13 + n * 3
                turn, age = divmod(t + n * 7, lasts)
                d = dice(who + n * 977, turn)
                a, far = -math.pi * (0.04 + 0.92 * (d % 1000) / 1000), 34 + (d >> 10) % 40
                way = (math.cos(a), math.sin(a) * 0.85)
                root, q = (crown[0] + way[0] * 21, crown[1] + way[1] * 9), age / lasts
                out.append((root, (root[0] + way[0] * far, root[1] + way[1] * far), (12, 1.2, 11, 1, 0.5, min(1, q * 5 + 0.2), 1.15 * (1 - q * q), d % 97)))
            if near <= t < struck:
                f, p = min(1.0, (t - near) / 30), where(t)
                for n in range(2):
                    out.append((crown, p, (26, 0.7, 8, 1, 0.25, min(0.96, f * (0.85 + 0.15 * n)), 0.35 + 0.55 * f, who % 53 + n * 19)))
        if struck <= t < struck + 26:
            age, fade, p = t - struck + 1, 1 - (t - struck) / 26, where(t)
            out.append((crown, p, (24, 3 if age < 7 else 1.6, 24, 3 if age < 9 else 2, 1, min(1, age / 2), 1.7 * fade, 41)))
        return out
    drawn = {t: [fx.ask(*q, t / 60) for q in arcs(t)] for t in range(0, end, 3)}
    fx.b.run()
    pops, specks, rng, frames = Pops(), Specks(4), random.Random(7), []
    for t in range(end):
        if t >= full and t < struck and rng.random() < 0.5:                      # drawn in from the edge of its reach
            a = rng.uniform(0, math.tau)
            o = (math.cos(a), math.sin(a))
            p = ((box[2] if o[0] > 0 else box[0]) + o[0] * 80, rng.uniform(top, top + 144) if abs(o[1]) < 0.7 else (box[3] if o[1] > 0 else box[1]) + o[1] * 80)
            if p[1] < floor:
                n = max(1.0, math.hypot(crown[0] - p[0], crown[1] - p[1]))
                specks.add(p[0], p[1], (crown[0] - p[0]) / n * 1.8, (crown[1] - p[1]) / n * 1.8, 26, (118, 228, 0), 0.0, 2)
        p = where(t)
        if t == struck:
            pops.add(p[0], p[1] - 50, 519, (255, 160, 60), 40)
            for _ in range(26):
                specks.add(p[0] + rng.uniform(-24, 24), p[1] + rng.uniform(-24, 24), rng.uniform(-4, 4), rng.uniform(-5, 2), 24, rng.choice(((178, 240, 0), (246, 255, 214))), 0.1, 2)
        if struck < t < struck + 80 and t % 5 == 0:
            specks.add(crown[0] + rng.uniform(-10, 10), top + rng.uniform(20, 90), rng.uniform(-0.4, 0.4), -rng.uniform(0.6, 1.5), 40, (96, 104, 100), 0.0, 4)
        specks.tick()
        pops.tick()
        if t % 3:
            continue
        page = back.copy()
        heat = max(0.0, 1 - (t - struck) / 100) if t >= struck else 0.0
        lit = Image.new("RGB", back.size)                                        # its light on the room
        c = charge(t)
        halo(lit, crown[0], top + 80, 460, 340, (30, 66, 8), 0.75 * sum(ring(c, n) for n in range(5)) / 5 + (0.9 if c >= 1 else 0))
        if struck <= t < struck + 26:
            halo(lit, (crown[0] + p[0]) / 2, crown[1] + 30, 760, 560, (120, 200, 60), 0.9 * (1 - (t - struck) / 26))
        page = ImageChops.add(page, ImageChops.multiply(ImageChops.add(page, page), lit))
        page = page.convert("RGBA")
        coil_lights(page, sheet, soft, left, top, c, t / 60, t, heat, cx)
        page = page.convert("RGBA")
        if t >= comes and p[0] < w + 60:
            im = wings[t // 6 % 5]
            if struck <= t < struck + 10:
                im = Image.merge("RGBA", (*Image.new("RGB", im.size, (246, 255, 214)).split(), im.getchannel("A")))
            page.alpha_composite(im.crop((0, 0, min(104, max(1, int(w - p[0] + 52))), 100)), (int(p[0] - 52), int(p[1] - 50)))
        if struck <= t < struck + 26:
            fade = 1 - (t - struck) / 26
            halo(page, crown[0], crown[1], 170, 170, (118, 228, 0), 0.7 * fade)
            halo(page, p[0], p[1], 150, 150, (118, 228, 0), 0.8 * fade)
        for got in drawn[t]:
            fx.lay(page, got)
        specks.draw(page)
        pops.draw(page)
        frames.append(page.convert("RGB"))
    said = lambda n: "Ten seconds to charge, a ring of glass every two (shown x4)" if n * 3 < full else "Full: it waits for whoever comes within 5 tiles" if n * 3 < near else "It feels its way to them for half a second" if n * 3 < struck else "The stroke, then from the beginning again (x4)"          # noqa: E731
    base.write(args, base.strip(frames, said, 15), "hell-data-center-tesla-coil", 6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--dump", required=True)
    ap.add_argument("--bench")
    ap.add_argument("--world", default="spawn_valesize1madei")
    ap.add_argument("--brick", default="PalaceFlagstoneTile")
    ap.add_argument("--only", default="spawn")
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--contacts")
    args = ap.parse_args()
    prev.last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for name in args.only.split(","):
        globals()[name](args)


if __name__ == "__main__":
    main()
