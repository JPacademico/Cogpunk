"""D5 proofs for Cogpunk 0.91.0: the new look of Shocked!, water weapons, and the Paladin's Hammer. Run from the repo root:

    python -P tools/sim/update_0_91_0_sim.py --vanilla DIR [--only shocked,water,hammer] [--out DIR] [--contacts DIR]

--vanilla: vanilla's textures as PNG. Writes docs/media/2026-12-29_*:
    effect-shocked.gif                  one shock, two, and the third, on a zombie, on two bosses and on a player: the arcs where the game puts them (shock_arcs.py), its ticks and its dice
    combat-water-then-lightning.gif     two zombies, one of them struck by a Water Bolt first, and the same three bolts at both: every number worked out from the code's own constants
    weapon-paladins-hammer-holy.gif     what a throw does to a slime and to an armored skeleton: the iron half, less their defense, and the holy half
Played out here, not recorded. Left out: sound, the world's light, dust that is vanilla's own (drops and sparks are drawn here).
"""
import argparse
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shock_arcs as sa  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as base  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402

DATE, EVERY = "2026-12-29", 3
CREAM, HURT, SORE, HOLY, SEA = (244, 232, 200), (255, 160, 80), (255, 90, 96), (198, 189, 255), (120, 170, 255)
WATER = ((34, 88, 180), (62, 132, 222), (150, 200, 246))


def const(name, path):
    return float(re.search(r"\b%s = ([\d.]+)" % name, open(path, encoding="utf-8-sig").read()).group(1))


WEAK, WETTER = const("WeaknessPercent", "Core/Combat/Elements.cs"), 10.0
WET_TICKS = 60 * int(re.search(r"WetTicks = (\d+) \* 60", open("Core/Combat/Elements.cs", encoding="utf-8-sig").read()).group(1))
EACH, MORE = const("PercentEach", "Core/Combat/ElectricCharge.cs"), const("DischargePercent", "Core/Combat/ElectricCharge.cs")
STUN = int(const("StunTicks", "Content/Electric/Shocked.cs"))
FLASH = int(const("FlashTicks", "Content/Electric/Electrocuted.cs"))
PARTS = int(const("PartsShown", "Content/Electric/Shocked.cs"))


class Pops:
    """Numbers over who is hurt, as vanilla's: up, then still, then gone."""

    def __init__(self):
        self.p = []

    def add(self, x, y, n, colour, size=19):
        self.p.append([x, y, 0, str(n), colour, size])

    def tick(self):
        for q in self.p:
            q[1] -= 0.9 if q[2] < 20 else 0.15
            q[2] += 1
        self.p = [q for q in self.p if q[2] < 62]

    def draw(self, page):
        for x, y, _, s, c, size in self.p:
            words(page, x, y, s, c, size)


class Specks:
    """Drops and sparks, 2 px of the game each."""

    def __init__(self, seed):
        self.p, self.rng = [], random.Random(seed)

    def add(self, x, y, vx, vy, life, colour, fall=0.0, size=2):
        self.p.append([x, y, vx, vy, life, life, colour, fall, size])

    def tick(self):
        for q in self.p:
            q[3] += q[7]
            q[0], q[1], q[4] = q[0] + q[2], q[1] + q[3], q[4] - 1
        self.p = [q for q in self.p if q[4] > 0]

    def draw(self, page):
        d = ImageDraw.Draw(page)
        for x, y, _, _, left, life, c, _, size in self.p:
            s = size if left > life * 0.3 else 2
            d.rectangle((int(x) // 2 * 2, int(y) // 2 * 2, int(x) // 2 * 2 + s - 1, int(y) // 2 * 2 + s - 1), fill=c)

    def sparks(self, arcs, x, y):
        """ShockArcs.Live: where an arc breaks, one spark off."""
        for q in arcs:
            if q["throws"] and q["age"] == 3:
                v = self.rng.uniform(0.8, 2.0)
                self.add(x + q["x"], y + q["y"], q["out"][0] * v + self.rng.uniform(-0.5, 0.5), q["out"][1] * v + self.rng.uniform(-0.5, 0.5), 16, (150, 226, 255), 0.06)


def plain(args, w, h, floor, dark=(15, 17, 38), pale=(44, 44, 84)):
    sky, dice = last.sky(w, h, dark, pale, 8).convert("RGBA"), random.Random(9)
    d = ImageDraw.Draw(sky)
    for _ in range(w // 9):
        x, y = dice.randrange(w // 2) * 2, dice.randrange(int(floor * 0.36)) * 2
        d.rectangle((x, y, x + 1, y + 1), fill=(96, 100, 142, 255))
    land = last.Land([floor // 16] * (w // 16 + 3), h // 16 + 2, base.V(args, "Tiles_2"), base.V(args, "Tiles_0"), 0.6)
    sky.alpha_composite(land.img.crop((0, 0, min(land.img.width, w), h)), (0, floor % 16))
    return sky


def cell(im, frames, k):
    h = im.height // frames
    return im.crop((0, k * h, im.width, k * h + h))


def stars(page, sheet, x, top, tick):
    for k in range(3):
        a = tick * 0.12 + k * math.tau / 3
        s = sheet.crop((0, (tick // 8 + k) % 2 * 12, 10, (tick // 8 + k) % 2 * 12 + 10))
        base.paste(page, s, int(x + math.cos(a) * 12 - 5), int(top - 6 + math.sin(a) * 12 * 0.35 - 5))


def held(im, bones, since):
    """ElectrocutedPlayer.DrawEffects and ElectrocutedLayer: black over white bones by turns in the first instants."""
    if since < FLASH and since // 4 % 2 == 0:
        dark = Image.new("RGBA", im.size, (10, 10, 14, 255))
        dark.putalpha(im.getchannel("A"))
        dark.alpha_composite(bones, ((im.width - bones.width) // 2, (im.height - bones.height) // 2))
        return dark
    return im


def shocked(args):
    w, h, floor = 760, 376, 304
    back, pops, specks, frames = plain(args, w, h, floor), Pops(), Specks(3), []
    zombie, twin = base.V(args, "NPC_3"), cell(base.V(args, "NPC_125"), 6, 0)
    head, body = base.V(args, "NPC_134"), cell(base.V(args, "NPC_135"), 2, 0)
    star, bones = Image.open("Content/Mechanist/Buffs/StunStars.png").convert("RGBA"), Image.open("Content/Electric/Electrocuted_Bones.png").convert("RGBA")
    icons = [Image.open("Content/Electric/%s.png" % n).convert("RGBA") for n in ("Shocked", "ShockedTwice", "Electrocuted")]
    hits, blow, sore = (24, 150, 276), 60, 40
    walked = 0.0
    for tick in range(0, 420):
        stacks = sum(tick >= t for t in hits)
        since = tick - hits[2]
        loose = stacks == 3 and since >= STUN                                                     # all over: nothing left on anybody
        stunned = stacks == 3 and since < STUN
        walked += 0 if stunned else 0.5
        zx, px = 84 + walked, 690 - walked * 0.8
        tx, ty = 196 + 12 * math.sin(tick * 0.03), 168 + 8 * math.cos(tick * 0.041)
        worm = []
        for k in range(15):                                                                       # the Destroyer, along a wave
            u = tick * 0.42 - k * 34 + 330
            worm.append((760 - u * 0.86, 132 + 58 * math.sin(u * 0.0105 + 0.2)))
        them = [("zombie", zx, floor - 20, 18, 40, 3, False), ("twin", tx, ty, 100, 110, 11, False), ("man", px, floor - 21, 20, 42, 0, False)]
        them += [("worm%d" % k, x, y, 38, 38, 40 + k, k > 0) for k, (x, y) in enumerate(worm)]
        if tick in hits:
            n = hits.index(tick)
            for who, x, y, bw, bh, _, _ in them:
                if who.startswith("worm") and who != "worm5":
                    continue
                machine = who in ("twin", "worm5")
                took = (sore if who == "man" else blow) * ((100 + WEAK if machine else 100) + n * EACH) / 100
                colour = SORE if who == "man" else HURT
                if who == "man" and n == 2:
                    took *= 1 + MORE / 100                                                       # one number: it is part of the blow
                pops.add(x, y - bh / 2 - 22, round(took), colour)
                if n == 2 and who != "man":
                    pops.add(x + 34, y - bh / 2 - 34, round(round(took) * MORE / 100), colour)
        arcs = []
        for who, x, y, bw, bh, me, part in them:
            half = sa.outline(bw, bh)
            if stacks in (1, 2):
                got = sa.crawl(half, me, stacks, sa.PERIOD, tick, PARTS if part else 1)
            elif stacks == 3 and who == "man" and stunned:
                got = sa.lap(half, me, since, tick) if since < sa.ROUND_TICKS else sa.crawl(half, me, 2, sa.HELD_PERIOD, tick)
                got = [] if since < FLASH and since // 4 % 2 == 0 else got
            elif stacks == 3 and since < sa.ROUND_TICKS:
                got = [] if part and me % PARTS else sa.lap(half, me, since, tick)
            elif stunned and who == "zombie":
                got = sa.crawl(half, me, 1, sa.STUN_PERIOD, tick)
            else:
                got = []
            specks.sparks(got, x, y)
            arcs.append((x, y, half, got))
        pops.tick()
        specks.tick()
        if tick % EVERY:
            continue
        page = back.copy()
        for k, (x, y) in reversed(list(enumerate(worm))):
            nx, ny = worm[k - 1] if k else (x - 34 * 0.86, y + 58 * 0.0105 * 34 * math.cos((tick * 0.42 + 330) * 0.0105 + 0.2))
            turn = math.degrees(math.atan2(ny - y, nx - x)) + 90
            im = (head if k == 0 else body).rotate(-turn, Image.NEAREST, expand=True)
            base.paste(page, im, int(x - im.width / 2), int(y - im.height / 2))
        base.paste(page, twin, int(tx - twin.width / 2), int(ty - 107))
        z = ImageOps.mirror(cell(zombie, 3, 0 if stunned else (0, 1, 2, 1)[tick // 10 % 4]))
        base.paste(page, z, int(zx - z.width / 2), floor - z.height + 2)
        man = base.person(args, 0, -1, 0 if stunned else 6 + tick // 5 % 13)
        man = held(man, ImageOps.mirror(bones), since) if stunned else man
        base.paste(page, man, int(px - man.width / 2), floor - man.height + 2)
        for x, y, half, got in arcs:
            sa.draw(page, x, y, half, got)
        specks.draw(page)
        if stunned:
            stars(page, star, zx, floor - 40, tick)
        pops.draw(page)
        d = ImageDraw.Draw(page)
        for k, icon in enumerate(icons):
            on = (stacks == k + 1) and not loose
            pic = icon if on else Image.blend(icon, Image.new("RGBA", icon.size, (24, 20, 30, 255)), 0.72)
            page.alpha_composite(pic, (16 + k * 128, h - 48))
            words(page, 54 + k * 128, h - 42, ("+%d%%" % EACH, "+%d%%" % (EACH * 2), "stunned")[k], (255, 214, 96) if on else (112, 106, 124), 16, centre=False)
        frames.append(page.convert("RGB"))

    def say(k):
        t = k * EVERY
        return "" if t < hits[0] else "one shock: now and then a spark runs along the outline" if t < hits[1] else "two shocks: two sparks. A boss gets no more than a zombie" if t < hits[2] \
            else "the third: once round, and gone. It deals %d%% of its blow again; bosses aren't stunned" % MORE
    return frames, say, "effect-shocked"


def bolt_at(page, dice, a, b):
    pts = [a] + [(a[0] + (b[0] - a[0]) * j / 11 + dice.uniform(-6, 6), a[1] + (b[1] - a[1]) * j / 11 + dice.uniform(-9, 9)) for j in range(1, 11)] + [b]
    d = ImageDraw.Draw(page)
    d.line(pts, fill=(92, 172, 237), width=5)
    d.line(pts, fill=(236, 250, 255), width=2)


def water(args):
    w, h, floor = 800, 300, 224
    back, pops, specks, frames, dice = plain(args, w, h, floor), Pops(), Specks(6), [], random.Random(8)
    zombie, star = base.V(args, "NPC_3"), Image.open("Content/Mechanist/Buffs/StunStars.png").convert("RGBA")
    ball = base.V(args, "Projectile_27")
    cast, land, bolts, blow = 30, 48, (120, 204, 288), 60
    them = [dict(x=150.0, face=1, wet=0, who=3), dict(x=650.0, face=-1, wet=0, who=8)]
    me = 400
    for tick in range(0, 420):
        n = sum(tick >= b for b in bolts)
        since = tick - bolts[2]
        stunned = 0 <= since < STUN
        for z in them:
            z["x"] += 0 if stunned or tick < 0 else z["face"] * 0.32
            z["wet"] = max(0, z["wet"] - 1)
            if z["wet"] and tick % 2 == 0:                                                        # vanilla's own drip (NPC.UpdateNPC_BuffSetFlags, dust 211)
                specks.add(z["x"] + dice.uniform(-13, 13), floor - dice.uniform(4, 42), dice.uniform(-0.15, 0.15), 0.4, 20, dice.choice(WATER), 0.09)
        if tick == land:
            them[1]["wet"] = WET_TICKS
            pops.add(them[1]["x"], floor - 66, 19, HURT)
            for _ in range(26):
                specks.add(them[1]["x"] - 6, floor - 24, dice.uniform(-3.2, 2.2), dice.uniform(-3.4, 0.6), 26, dice.choice(WATER), 0.16, 4)
        if tick in bolts:
            k = bolts.index(tick)
            for z in them:
                took = round(blow * (100 + k * EACH + (WETTER if z["wet"] else 0)) / 100)
                pops.add(z["x"], floor - 66, took, HURT)
                if k == 2:
                    pops.add(z["x"] + 32, floor - 78, round(took * MORE / 100), HURT)
        arcs = []
        for z in them:
            half = sa.outline(18, 40)
            got = [] if n == 0 else sa.crawl(half, z["who"], n, sa.PERIOD, tick) if n < 3 else sa.lap(half, z["who"], since, tick) if since < sa.ROUND_TICKS else sa.crawl(half, z["who"], 1, sa.STUN_PERIOD, tick) if stunned else []
            specks.sparks(got, z["x"], floor - 20)
            arcs.append((z["x"], floor - 20, half, got))
        pops.tick()
        specks.tick()
        if tick % EVERY:
            continue
        page = back.copy()
        for z in them:
            im = cell(zombie, 3, 0 if stunned else (0, 1, 2, 1)[tick // 10 % 4])
            im = ImageOps.mirror(im) if z["face"] > 0 else im
            base.paste(page, im, int(z["x"] - im.width / 2), floor - im.height + 2)
        near = min((abs(tick - t - 5), t) for t in (cast, *bolts))
        aim = near[0] <= 8
        man = base.person(args, 0, 1 if near[1] == cast or tick // 3 % 2 else -1, 3 if aim else 0)
        base.paste(page, man, me - man.width // 2, floor - man.height + 2)
        if cast <= tick < land:
            j = (tick - cast) / (land - cast)
            x, y = me + 20 + (them[1]["x"] - me - 26) * j, floor - 28 + 3 * math.sin(j * 9)
            base.paste(page, ball, int(x) - 8, int(y) - 8)
            for _ in range(5):
                specks.add(x - dice.uniform(0, 14), y + dice.uniform(-5, 5), dice.uniform(-0.6, 0.4), dice.uniform(-0.5, 0.5), 16, dice.choice(WATER), 0.03, 4)
        for x, y, half, got in arcs:
            sa.draw(page, x, y, half, got)
        specks.draw(page)
        for b in bolts:
            if 0 <= tick - b < 6:
                for z in them:
                    bolt_at(page, dice, (me + (12 if z["x"] > me else -12), floor - 28), (z["x"], floor - 24))
        if stunned:
            for z in them:
                stars(page, star, z["x"], floor - 40, tick)
        pops.draw(page)
        words(page, them[0]["x"], 16, "dry", CREAM, 18)
        words(page, them[1]["x"], 16, "wet" if tick >= land else "", SEA, 18)
        frames.append(page.convert("RGB"))

    def say(k):
        t = k * EVERY
        return "" if t < cast else "a Water Bolt, like any water weapon, leaves its victim wet for %d seconds" % (WET_TICKS // 60) if t < bolts[0] \
            else "electricity: +%d%% on the wet, +%d%% a shock" % (WETTER, EACH) if t < bolts[2] else "third shock: stunned, and %d%% of the blow on top" % MORE
    return frames, say, "combat-water-then-lightning"


def hammer(args):
    w, h, floor = 800, 300, 224
    back, pops, specks, frames = plain(args, w, h, floor), Pops(), Specks(6), []
    slime, bones = cell(base.V(args, "NPC_1"), 2, 0), base.V(args, "NPC_77")
    slime = Image.merge("RGBA", [c.point([int(v * t / 255) for v in range(256)]) for c, t in zip(slime.split(), (70, 130, 255, 235))])          # a Blue Slime's own colour over the grey sheet
    art = base.V(args, "Projectile_301")
    # vanilla: the hammer 90; a Blue Slime 2 defense, an Armored Skeleton 36 (Hardmode's own 28 + 8 in Expert); half of it off a hit
    iron = 90 * (1 - const("HolyShare", "Content/Dungeon/Weapons/PaladinsHammer.cs"))
    them = [dict(x=420.0, w=32, h=24, armor=2, undead=False), dict(x=640.0, w=18, h=40, armor=36, undead=True)]
    me, throws, trail = 110, (20, 100, 180), []
    for tick in range(0, 270):
        start = max([t for t in throws if t <= tick], default=None)
        at = None
        if start is not None:
            age = tick - start                                                                     # 14 px, three times a tick; out for 20 of those steps, then home ever faster (aiStyle 3)
            out = min(age * 42.0, 600.0)
            home = max(0.0, age - 15) * 34.0
            x = out - home
            if age < 40 and x > 0:
                at = me + 14 + x
                for z in them:
                    if abs(at - z["x"]) < 34 and age <= 15 and z.get("last") != start:
                        z["last"] = start
                        top = floor - z["h"] - 26
                        pops.add(z["x"] - 14, top, round(max(1, iron - z["armor"] / 2)), HURT)
                        pops.add(z["x"] + 18, top - 14, round(iron * (1 + (WEAK if z["undead"] else 0) / 100)), HOLY)
                        for _ in range(9):
                            specks.add(z["x"], floor - z["h"] / 2, specks.rng.uniform(-2.4, 2.4), specks.rng.uniform(-2.8, 0.8), 18, specks.rng.choice(((255, 250, 222), HOLY, (223, 185, 78))), 0.08)
        trail = ([(at, tick * 36 % 360)] + trail)[:4] if at else trail[:-1]
        pops.tick()
        specks.tick()
        if tick % 2:
            continue
        page = back.copy()
        base.paste(page, slime, int(them[0]["x"] - slime.width / 2), floor - slime.height + 2)
        im = cell(bones, 15, 0)
        base.paste(page, im, int(them[1]["x"] - im.width / 2), floor - im.height + 2)
        swing = start is not None and tick - start < 12
        man = base.person(args, 1, 1, (1, 2, 3, 4)[min(3, (tick - start) // 3)] if swing else 0)
        base.paste(page, man, me - man.width // 2, floor - man.height + 2)
        for k, (x, turn) in reversed(list(enumerate(trail))):
            pic = art.rotate(-turn, Image.NEAREST, expand=True)
            if k:
                pic.putalpha(pic.getchannel("A").point(lambda v, k=k: int(v * (0.5 - k * 0.13))))
            base.paste(page, pic, int(x - pic.width / 2), int(floor - 30 - pic.height / 2))
        specks.draw(page)
        pops.draw(page)
        words(page, them[0]["x"], floor + 22, "2 defense", CREAM, 15)
        words(page, them[1]["x"], floor + 22, "36 defense, undead", CREAM, 15)
        frames.append(page.convert("RGB"))
    return frames, lambda k: "half of the hammer's 90 is holy: it ignores defense, and hurts the undead 10% more", "weapon-paladins-hammer-holy"


SCENES = {"shocked": shocked, "water": water, "hammer": hammer}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--contacts")
    args = ap.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    base.DATE = DATE
    for d in (args.out, args.contacts):
        if d:
            os.makedirs(d, exist_ok=True)
    for name, scene in SCENES.items():
        if args.only and name not in args.only.split(","):
            continue
        frames, say, file = scene(args)
        frames = base.strip(frames, say)
        base.write(args, frames, file, tpf=2 if name == "hammer" else EVERY)
        if args.contacts:
            for k in range(0, len(frames), max(1, len(frames) // 24)):
                frames[k].save("%s/%s_%03d.png" % (args.contacts, name, k))


if __name__ == "__main__":
    main()
