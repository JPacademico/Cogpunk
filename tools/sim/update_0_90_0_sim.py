"""D5 proofs for Cogpunk 0.90.0: the Eternal Fruit's chain and its explosion (the third shock and the water: update_0_91_0_sim.py). Run from the repo root:

    python -P tools/sim/update_0_90_0_sim.py --vanilla DIR --trace DIR --bench PATH [--only boom,chain] [--out DIR] [--contacts DIR]

--trace: what `tools/server-test --only fruit --record` wrote (trace_fruit_life.jsonl, trace_fruit_death.jsonl: two bites amid a crowd on a real server, tick by tick). --vanilla: vanilla's textures as PNG, --bench: the
shader bench's program (tools/fx-bench): the explosion is the mod's own compiled shader, drawn by the game's own library.

Writes docs/media/2026-12-29_*:
    artifact-eternal-fruit-explosion.gif    a bite of the Fruit of Life and the run after it; a bite of the Fruit of Death and what its kills give
    research-eternal-fruit-chain.png        the seven nodes as the Artifacts tab lays them out, with what each costs
Left out: sound, the world's light, the buffs' icons; dust is drawn here, not vanilla's own.
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_15_0_sim as rt  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as base  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402

DATE, EVERY = "2026-12-29", 3
GARDEN = "Content/Secrets/GrottoGarden/"
CREAM, HOLY, HEAL, GOLD = (244, 232, 200), (198, 189, 255), (100, 255, 100), (255, 214, 96)
W, H, FLOOR = 480, 300, 236                                                          # art px: half of the game's


def const(name, path):
    return float(re.search(r"\b%s = ([\d.]+)f?[,;]" % name, open(path, encoding="utf-8-sig").read()).group(1))


def ramp(name):
    line = re.search(name + r" = Ramp\((.*)\);", open(GARDEN + "FlavourExplosion.cs", encoding="utf-8-sig").read()).group(1)
    return [tuple(int(v) for v in m) for m in re.findall(r"new\((\d+), (\d+), (\d+)\)", line)]


class Boom:
    """The explosion at every age, through its own shader."""

    def __init__(self, args, death, seed):
        path = GARDEN + "FlavourExplosion.cs"
        text = open(path, encoding="utf-8-sig").read()
        gather, opens, life = (int(v) for v in re.search(r"Gather = (\d+), Open = (\d+), Life = (\d+)", text).groups())
        cracks, margin, radius = const("CracksAt", path), const("Margin", path), const("ExplosionTiles", GARDEN + "EternalFruitChain.cs") * 16
        self.half = math.ceil((radius + margin) / 2) * 2
        self.dir = tempfile.mkdtemp(prefix="fruit_")
        table = "uRamp=" + ",".join("%.4f" % (v / 255) for c in ramp("deathRamp" if death else "lifeRamp") for v in c)
        jobs, fx = [], os.path.abspath("Assets/Effects/FlavourExplosion.fxc")
        for age in range(1, life):
            opened, gone = min(1.0, max(0.0, (age - gather) / opens)), min(1.0, max(0.0, (age - cracks) / (life - cracks)))
            p = "uGather=%.4f\tuOpen=%.4f\tuBreak=%.4f\tuRadius=%d\tuQuad=%d\tuSeed=%.3f\tuTurn=%.4f\tuCalm=0\t%s" % (min(1.0, age / gather), opened, gone, radius, self.half * 2, seed, -math.pi / 2 + 0.35 * opened + 0.4 * gone, table)
            for tech, how in (("Glass", "blend=alpha\tbg=0,0,0,0"), ("Light", "blend=add\tbg=0,0,0")):
                jobs.append("\t".join((fx, tech, "%s/%s_%d.png" % (self.dir, tech, age), str(self.half * 2), str(self.half * 2), "255", "255", "255", p, how)))
        with open(self.dir + "/jobs.txt", "w") as fh:
            fh.write("\n".join(jobs) + "\n")
        subprocess.run([args.bench, "quads", self.dir + "/jobs.txt"], check=True, capture_output=True)
        self.kept = {}

    def draw(self, im, age, x, y):
        if age not in self.kept:
            pics = [Image.open("%s/%s_%d.png" % (self.dir, n, age)) for n in ("Glass", "Light")]
            self.kept[age] = [q.resize((self.half, self.half), Image.NEAREST) for q in (pics[0].convert("RGBA"), pics[1].convert("RGB"))]
        glass, light = self.kept[age]
        box = (int(x) - self.half // 2, int(y) - self.half // 2)
        # what a shader puts out is its colour already times how solid it is, plus the light that falls through: over = colour + behind * (1 - solid)
        spot = (box[0], box[1], box[0] + self.half, box[1] + self.half)
        behind, solid = im.crop(spot), glass.getchannel("A")
        through = ImageChops.multiply(behind, Image.merge("RGB", [ImageChops.invert(solid)] * 3))
        im.paste(ImageChops.add(ImageChops.add(through, glass.convert("RGB")), light), box)


class Dust:
    def __init__(self):
        self.p, self.rng = [], random.Random(5)

    def add(self, x, y, vx, vy, life, colour, size=2, fall=0.0, to=None):
        self.p.append([x, y, vx, vy, life, life, colour, size, fall, to])

    def tick(self):
        for q in self.p:
            q[3] += q[8]
            q[0], q[1], q[4] = q[0] + q[2], q[1] + q[3], q[4] - 1
        self.p = [q for q in self.p if q[4] > 0]

    def draw(self, im):
        d = ImageDraw.Draw(im)
        for x, y, _, _, left, life, c, s, _, _ in self.p:
            s = max(1, round(s * min(1.0, left / life * 1.6)))
            d.rectangle((int(x), int(y), int(x) + s - 1, int(y) + s - 1), fill=c)


def night(args):
    """A plain by night, as the recording's field: flat here. The sky, and the land that goes by."""
    sky, dice = last.sky(W, H, (16, 18, 40), (50, 48, 90), 8), random.Random(4)
    d = ImageDraw.Draw(sky)
    for k in range(90):
        d.point((dice.randrange(W), dice.randrange(int(H * 0.66))), fill=(170, 176, 214, 255) if k % 5 == 0 else (96, 100, 142, 255))
    wide = W + 640
    land = Image.new("RGBA", (wide, H))
    d = ImageDraw.Draw(land)
    for x in range(0, wide, 2):
        top = FLOOR - 26 - int(13 * math.sin(x / 48.0) + 8 * math.sin(x / 20.0 + 1.3)) // 2 * 2
        d.rectangle((x, top, x + 1, FLOOR), fill=(30, 32, 62, 255))
    turf = last.Land([FLOOR // 8] * (wide // 8 + 3), H // 8 + 2, base.V(args, "Tiles_2"), base.V(args, "Tiles_0"), 0.5).img
    turf = turf.resize((turf.width // 2, turf.height // 2), Image.NEAREST)
    land.alpha_composite(turf.crop((0, 0, min(turf.width, wide), H)), (0, FLOOR % 8))
    return sky, land


def half(im):
    return im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.NEAREST)


def over(im, pic, x, y, strength=1.0):
    if strength < 1.0:
        pic = pic.copy()
        pic.putalpha(pic.getchannel("A").point(lambda v: int(v * strength)))
    im.paste(pic, (int(x), int(y)), pic)


def play(args, name, boom, captions):
    rows = [json.loads(q) for q in open(os.path.join(args.trace, "trace_fruit_%s.jsonl" % name), encoding="utf-8")]
    (sky, land), dust, pops, frames = night(args), Dust(), [], []
    fruit = half(Image.open(GARDEN + "EternalFruit.png").convert("RGBA"))
    zombie, eye = base.V(args, "NPC_3"), base.V(args, "NPC_2")
    zf, ef = zombie.height // 3, eye.height // 2
    was, life, told, trail, fell, eaten, kills = {}, rows[0]["life"], 0, [], {}, None, 0
    leaf = ((120, 200, 90), (223, 185, 78), (200, 250, 160)) if name == "life" else ((234, 76, 140), (223, 185, 78), (180, 30, 60))
    for row in rows:
        t = row["t"]
        px, py = row["p"][0] / 2, row["p"][1] / 2
        cam = W / 2 - max(0.0, px - 60)
        foot = lambda wx, wy: (wx / 2 + cam, FLOOR + wy / 2)                         # noqa: E731
        if eaten is None and row["eat"]:
            eaten = t
        rush = name == "life" and eaten is not None and t - eaten < 120
        # what happened since the last tick
        if row["life"] - life >= 5:
            pops.append([px + cam, FLOOR - 34, 0, "+%d" % (row["life"] - life), HEAL])
        life = row["life"]
        for k, kind, x, y, face, left, vx, vy, rot in row["npcs"]:
            before = was.get(k, left)
            sx, sy = foot(x, y)
            if before - left >= 100 or (left == 0 and before > 0):
                pops.append([sx, sy - (30 if kind == 3 else 18), 0, "%d" % (before - left), HOLY])
            if left == 0 and before > 0:
                fell[k] = (t, x, y)
                for _ in range(14):
                    dust.add(sx + dust.rng.uniform(-6, 6), sy - 12 + dust.rng.uniform(-10, 8), dust.rng.uniform(-1.4, 1.4), -dust.rng.uniform(0.3, 1.8), 26, (150, 24, 30), 2, 0.09)
                if name == "death":                                                  # EternalFruitPlayer.Reap: what was left of it comes over, in 22 ticks
                    for j in range(9):
                        q = dust.rng.uniform(0.85, 1.1) / 22
                        dust.add(sx, sy - 12, (px + cam - sx) * q + dust.rng.uniform(-0.35, 0.35), (FLOOR - 11 - sy + 12) * q + dust.rng.uniform(-0.35, 0.35), 21, (255, 214, 96) if j % 3 == 0 else (236, 60, 70), 2)
            was[k] = left
        if row["told"] > told:
            kills, told = row["told"], row["told"]
        if row["boom"] and row["boom"][2] == 22:                                     # Splinters
            for k in range(40):
                a, r = k * math.tau / 40 + dust.rng.uniform(0, 0.1), dust.rng.uniform(0.15, 0.95) * 160
                v = dust.rng.uniform(1, 3)
                dust.add(px + cam + math.cos(a) * r, FLOOR - 11 + math.sin(a) * r, math.cos(a) * v, math.sin(a) * v - dust.rng.uniform(0, 1), 34, leaf[k % 3], 2, 0.0 if k % 3 == 0 else 0.07)
        if rush and t % 2 == 0:
            dust.add(px + cam + dust.rng.uniform(-6, 6), FLOOR - dust.rng.uniform(2, 20), -0.4, dust.rng.uniform(-0.4, 0.4), 18, leaf[t // 2 % 3], 2)
        dust.tick()
        for q in pops:
            q[1] -= 0.42 if q[2] < 22 else 0.1
            q[2] += 1
        pops = [q for q in pops if q[2] < 52]
        moving = abs(row["p"][0] - (trail[-1][0] if trail else row["p"][0])) > 0.4
        trail.append((row["p"][0], row["dir"]))
        if t % EVERY or t < 14:
            continue
        im, gone = sky.copy(), int(W / 2 - cam)
        im.alpha_composite(land.crop((gone, 0, gone + W, H)))
        im = im.convert("RGB")
        for k, kind, x, y, face, left, vx, vy, rot in row["npcs"]:
            if left == 0:
                continue
            sx, sy = foot(x, y)
            if kind == 3:
                step = (0, 1, 2, 1)[(t + k * 5) // 7 % 4] if vy == 0 else 2
                pic = half(zombie.crop((0, step * zf, zombie.width, step * zf + zf)))
                pic = pic if face < 0 else ImageOps.mirror(pic)
                over(im, pic, sx - pic.width / 2, sy + 2 - pic.height)
            else:
                pic = eye.crop((0, (t + k * 3) // 6 % 2 * ef, eye.width, (t + k * 3) // 6 % 2 * ef + ef))
                pic = half(ImageOps.mirror(pic) if face > 0 else pic)
                pic = pic.rotate(-math.degrees(rot) + (0 if abs(rot) < 1.6 else 180), Image.NEAREST, expand=True)
                over(im, pic, sx - pic.width / 2, sy - 8 - pic.height / 2)
        if row["boom"]:
            boom.draw(im, max(1, min(65, row["boom"][2])), row["boom"][0] / 2 + cam, FLOOR + row["boom"][1] / 2)
        frame = 3 if row["eat"] > 4 else 2 if row["eat"] else (7 + int(row["p"][0] / 9) % 13 if moving else 0)
        me = half(base.person(args, 0, row["dir"], frame))
        if rush and moving:                                                          # armorEffectDrawShadow: their own likeness behind them
            for j, s in ((9, 0.22), (6, 0.34), (3, 0.5)):
                if len(trail) > j:
                    over(im, me, trail[-1 - j][0] / 2 + cam - me.width / 2, FLOOR + 2 - me.height, s)
        over(im, me, px + cam - me.width / 2, FLOOR + 2 - me.height)
        if row["eat"]:
            over(im, fruit, px + cam + row["dir"] * 5 - fruit.width / 2, FLOOR - 28)
        dust.draw(im)
        page = im.resize((W * 2, H * 2), Image.NEAREST)
        for x, y, age, s, c in pops:
            words(page, x * 2, y * 2, s, c, 22 if c == HOLY else 24)
        words(page, W, 10, captions[0], CREAM, 20)
        line = captions[1] if eaten is None or t < eaten + 4 else captions[2](t - eaten, kills)
        if line:
            words(page, W, 38, line, GOLD, 17)
        frames.append(page)
    return frames


def explosion(args):
    minutes = "5 minutes"
    life = play(args, "life", Boom(args, False, 3.7), ("Fruit of Life", "one bite", lambda n, _: "all health back, 500 holy damage (more with your bonuses)" if n < 34 else "for 2 seconds nothing hurts you, and you run" if n < 120 else ""))
    death = play(args, "death", Boom(args, True, 9.1), ("Fruit of Death", "one bite", lambda n, k: "150 health back, the same explosion" if n < 14 else "%d kills: +%d health, +%d seconds on its %s" % (k, k * 10, k * 10, minutes) if k else "the same explosion"))
    base.DATE = DATE
    if args.contacts:
        for k in (8, 11, 15, 22):
            life[k].save("%s/life_%d.png" % (args.contacts, k))
            death[k].save("%s/death_%d.png" % (args.contacts, k))
    base.write(args, life[:46] + death[:40], "artifact-eternal-fruit-explosion", colours=220)


# ---- the chain ---------------------------------------------------------------------------------------------------------------------------------------------------------------
STEP = {"Yummers": "1", "Glazed": "2", "LifeChanging": "3", "PalateCleanser": "4", "FruitOfLife": "5a", "FruitOfDeath": "5b", "FlavourExplosion": "6"}
WHAT = {"AnyFood": 2425, "BottledHoney": 1134, "Moonglow": 314, "LifeCrystal": 29, "ManaCrystal": 109, "Bones": 154, "SoulsOfLight": 520, "SoulsOfNight": 521, "ChlorophyteBars": 1006, "LightShard": 528, "DarkShard": 527, "SolarTabletFragments": 2766}


def chain(args):
    """As the Artifacts tab lays it out: node frames, icons and hand-drawn links; beside each what it does and what it costs, all read from the code and the texts."""
    ui = open(rt.UI, encoding="utf-8").read()
    k = {n: float(re.search(r"\b" + n + r"\s*=\s*([\d.]+)f?", ui).group(1)) for n in ("LinkWander", "LinkMargin", "LinkHeadAngle", "LinkHeadLength", "LinkMaxSteps", "LinkTaperIn", "LinkTaperOut")}
    code = open("Content/Research/ResearchNodes.cs", encoding="utf-8-sig").read()
    texts = open("Localization/en-US_Mods.Cogpunk.hjson", encoding="utf-8-sig").read().replace("\r\n", "\n")
    amounts = dict(re.findall(r"\b(GlazedHoney|LifeChangingBones|PalateSouls|FruitForkBars|FlavourExplosionCost|FlavourExplosionFragments) = (\d+)", code))
    page = Image.new("RGBA", (1180, 900), (12, 26, 22, 255))
    d, rng = ImageDraw.Draw(page), random.Random(12)
    for _ in range(300):
        x, y, s = rng.randrange(page.width) & ~1, rng.randrange(page.height) & ~1, rng.choice((2, 2, 2, 4))
        d.rectangle((x, y, x + s - 1, y + s - 1), fill=rng.choice(((46, 50, 59), (70, 58, 147), (127, 135, 148))))
    sheet = Image.open("Content/Research/UI/ResearchNode.png").convert("RGBA")
    node = [sheet.crop((0, s * 58, 56, s * 58 + 56)) for s in range(3)]
    middle = 590
    pos, cost = {"record": (middle - 28, 900 - 76)}, {}
    for n in STEP:
        body = re.search(r"Name = %s, Tab = ArtifactsTab.*?\n\t\t\t\}\);" % n, code, re.S).group(0)
        column, row = (int(re.search(r"%s = (-?\d+)" % w, body).group(1)) for w in ("Column", "Row"))
        pos[n] = (middle - 28 + column * 132, 900 - 76 - row * 116)
        cost[n] = [(int(amounts.get(a, a)), WHAT[b]) for a, b in re.findall(r", (\w+), \"(\w+)\"\)", body)]
        if "ChlorophyteCost()" in body:
            cost[n].insert(0, (int(amounts["FruitForkBars"]), WHAT["ChlorophyteBars"]))
    links = [("Yummers", "record"), ("Glazed", "Yummers"), ("LifeChanging", "Glazed"), ("PalateCleanser", "LifeChanging"), ("FruitOfLife", "PalateCleanser"), ("FruitOfDeath", "PalateCleanser"), ("FlavourExplosion", "FruitOfLife"), ("FlavourExplosion", "FruitOfDeath")]
    for shadow in (True, False):
        for i, (a, b) in enumerate(links):
            rt.new_link(d, pos[b], pos[a], rt.LINK_LIT if b == "record" else rt.LINK_DIM, i * 257 + 5, shadow, k)
    big, small, mid = ImageFont.truetype(rt.FONT, 17), ImageFont.truetype(rt.FONT, 13), ImageFont.truetype(rt.FONT, 22)

    def put(icon, cx, cy, most):
        s = min(1.0, most / max(icon.size))
        if s < 1:
            icon = icon.resize((max(2, int(icon.width * s)), max(2, int(icon.height * s))), Image.NEAREST)
        page.alpha_composite(icon, (int(cx - icon.width / 2), int(cy - icon.height / 2)))

    def item(n):
        im = base.V(args, "Item_%d" % n)
        return im.crop((0, 0, im.width, im.height // 3)) if n == 2425 else im.crop((0, 0, im.width, im.height // 4)) if im.height > im.width * 1.9 else im

    def fold(s, wide):
        lines = [""]
        for w in s.split():
            if d.textlength(lines[-1] + " " + w, font=small) > wide:
                lines.append("")
            lines[-1] = (lines[-1] + " " + w).strip()
        return lines

    buffs = {"WellFed": "Well Fed", "WellFed2": "Plenty Satisfied", "WellFed3": "Exquisitely Stuffed"}
    page.alpha_composite(node[2], pos["record"])
    put(Image.open(GARDEN + "EternalFruit.png").convert("RGBA"), pos["record"][0] + 28, pos["record"][1] + 28, 40)
    rt.text(page, (pos["record"][0] + 70, pos["record"][1] + 18), "Eternal Fruit", big, (223, 185, 78))
    for n, (x, y) in pos.items():
        if n == "record":
            continue
        page.alpha_composite(node[1 if n == "Yummers" else 0], (x, y))
        put(Image.open(GARDEN + "Nodes/%s.png" % n).convert("RGBA"), x + 28, y + 28, 48)
        m = re.search(r"\n\t\t%s: \{\n\t\t\tDisplayName: (.*)\n\t\t\tDescription: (.*)\n" % n, texts)
        about = re.sub(r"\{\$BuffName\.(\w+)\}", lambda q: buffs[q.group(1)], m.group(2).strip().strip('"'))
        title, lines = "%s. %s" % (STEP[n], m.group(1).strip()), fold(about, 372 if n not in ("FruitOfLife", "FruitOfDeath") else 340)
        left = n in ("FruitOfLife", "LifeChanging")                                   # beside its node, clear of the links
        tx, ty = (x - 14 - 372 if left else x + 72), y - 4 - 6 * (len(lines) - 2)
        if n == "FruitOfLife":
            tx = x - 14 - 350
        rt.text(page, (tx, ty), title, big, (223, 185, 78))
        for i, s in enumerate(lines):
            rt.text(page, (tx, ty + 22 + i * 16), s, small, (228, 232, 236))
        cx, cy = tx + 2, ty + 28 + len(lines) * 16
        for amount, what in cost[n]:
            put(item(what), cx + 13, cy + 10, 26)
            rt.text(page, (cx + 30, cy + 3), "x%d" % amount, small, (238, 241, 243))
            cx += 76
        if n == "FlavourExplosion":
            rt.text(page, (cx + 2, cy + 3), "+ %s knowledge point" % amounts["FlavourExplosionCost"], small, (140, 228, 88))
    rt.text(page, (16, 12), "Artifacts: the Eternal Fruit's research", mid, (235, 250, 190))
    rt.text(page, (16, 44), "5a and 5b seal each other", small, (238, 241, 243))
    path = "%s/%s_research-eternal-fruit-chain.png" % (args.out, DATE)
    page.convert("RGB").save(path, optimize=True)
    print(path, page.size)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--vanilla", required=True)
    a.add_argument("--trace", default="")
    a.add_argument("--bench", default="")
    a.add_argument("--only", default="boom,chain")
    a.add_argument("--out", default="docs/media")
    a.add_argument("--contacts", default="")
    args = a.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for n in args.only.split(","):
        {"boom": explosion, "chain": chain}[n](args)


if __name__ == "__main__":
    main()
