"""D5 proofs for Cogpunk 0.95.0, the Orbullom's chain as the user gave it. Run from the repo root:

    python -P tools/sim/update_0_95_0_sim.py --vanilla DIR --trace DIR [--trace DIR] --bench fxbench.exe --work DIR [--only hole,...] [--out DIR] [--contacts DIR]

--vanilla: vanilla's textures as PNG (tools/fx-bench, mode xnb). --trace: where tools/server-test left its recordings (--only batch95, part film). --bench: tools/fx-bench's program (the black hole's lens is the game's own
shader, through its own graphics library). --work: a folder for its pictures. Writes docs/media/2026-12-30_*:
    artifact-orbullom-black-hole.gif    recorded: four shooting stars, the black hole that draws in a boss's lasers, the player's own and the enemies, its implosion, the revelation
    artifact-orbullom-second-sun.gif    recorded: the elements, a floating star caught, three big stars, the revelation
    artifact-orbullom-elements.png      the ten elements: their stars, what each leaves, how often it comes
    research-orbullom-chain.png         the chain: its nodes, what they ask for, what they do, and what each step was measured at
Left out: sound, the world's light. Everything is drawn as OrbullomLayer, OrbStar, OrbWish, OrbSun, OrbHole, OrbFoe and OrbLens draw it.
"""
import argparse
import math
import os
import random
import re
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../art/bosses/trashtr0m"))
import armor_preview as ap  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as base  # noqa: E402
import update_0_92_0_sim as prev  # noqa: E402
import update_0_93_0_sim as was  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_91_0_sim import Pops, Specks  # noqa: E402

EVERY = 3
BEND = 0.34                                     # OrbHole.Bend (0.96.0)
base.DATE = "2026-12-30"
CREAM = (244, 232, 200)
ORB = "Content/Artifacts/Orbullom/"
V, blit, turned, sky, trace = prev.V, prev.blit, prev.turned, prev.sky, prev.trace


def numbers(path):
    """The integer constants of a C# file (N or N * M)."""
    text, out = open(path, encoding="utf-8-sig").read(), {}
    for k, v in re.findall(r"(\w+) = (-?\d+(?: \* \d+)*)[,;]", text):
        out.setdefault(k, eval(v))
    return out


A, C = numbers(ORB + "OrbullomArtData.cs"), numbers(ORB + "OrbullomChain.cs")
GLOW = {0: (30, 170, 120), 1: (150, 60, 210), 2: (230, 130, 30)}
HEM = {0: (90, 40, 170), 1: (60, 30, 130), 2: (200, 50, 10)}
PALE = {0: (130, 240, 200), 1: (236, 150, 244), 2: (255, 220, 130)}


def elements():
    """OrbElements' table: name, weight, ticks, buff, glow, hem."""
    text = open(ORB + "OrbElements.cs", encoding="utf-8-sig").read()
    names = re.search(r"enum OrbElement : byte\s*\{(.*?)\}", text, re.S).group(1).replace("\n", "").replace("\t", "").strip(", ").split(",")
    rows = re.findall(r"new\((\d+), (\S+), \S+, new Color\((\d+), (\d+), (\d+), 0\), new Color\((\d+), (\d+), (\d+), 0\)\)", text)
    ticks = int(re.search(r"int Ticks = (\d+)", text).group(1))                                         # one length for all of them since 0.97.0; a shock and a stack of the curse have none
    return [(n, int(q[0]) / 10, 0 if n in ("None", "Shocked", "JadeCurse") else ticks, q[1], tuple(int(v) for v in q[2:5]), tuple(int(v) for v in q[5:8])) for n, q in zip(names, rows)]


KINDS = elements()


class Light:
    """OrbullomArt.Glow: the mod's own soft halo, added."""

    def __init__(self):
        self.halo, self.kept = Image.open("Assets/Effects/SoftHalo.png").convert("L"), {}

    def __call__(self, page, x, y, colour, k, wide, high=None):
        wide, high, k = int(wide) // 2 * 2, int(high or wide) // 2 * 2, max(0.0, min(1.6, k))
        if wide < 4 or high < 4 or k <= 0.02:
            return
        key = (wide, high, colour, round(k * 16))
        if key not in self.kept:
            soft = self.halo.resize((wide, high), Image.BICUBIC)
            self.kept[key] = Image.merge("RGB", [soft.point(lambda v, c=c: int(min(255, v / 255 * c * round(k * 16) / 16))) for c in colour]).convert("RGBA")
        blit(page, self.kept[key], x - wide / 2, y - high / 2, 1.0, True)


def beam(page, a, b, colour, k, thick):
    """MagicPixel drawn as a line, added."""
    if k <= 0.02:
        return
    x0, y0, x1, y1 = int(min(a[0], b[0])) - 8, int(min(a[1], b[1])) - 8, int(max(a[0], b[0])) + 8, int(max(a[1], b[1])) + 8
    im = Image.new("RGB", (x1 - x0, y1 - y0))
    ImageDraw.Draw(im).line((a[0] - x0, a[1] - y0, b[0] - x0, b[1] - y0), fill=tuple(int(c * min(1, k)) for c in colour), width=thick)
    blit(page, im.convert("RGBA"), x0, y0, 1.0, True)


def bar(page, x, y, wide, high, colour, k):
    """MagicPixel as an upright box round (x, y), added."""
    if k > 0.02 and wide >= 1 and high >= 1:
        blit(page, Image.new("RGBA", (max(1, int(wide)), max(1, int(high))), tuple(int(c * min(1, k)) for c in colour) + (255,)), x - wide / 2, y - high / 2, 1.0, True)


def dice(k, salt):
    """OrbHole.Dice."""
    q = (k * 73856093 ^ salt * 19349663) & 0xFFFFFFFF
    q = ((q ^ q >> 13) * 1274126177) & 0xFFFFFFFF
    return (q >> 8 & 0xFFFF) / 65536


def lens(args, pages, asked):
    """OrbLens: the finished pictures through the mod's own filter. `asked`: {k: (x, y, strength, body, ring, wave)}."""
    work = os.path.abspath(os.path.join(args.work, "lens"))
    os.makedirs(work, exist_ok=True)
    jobs = []
    for k, (x, y, strength, body, ring, wave) in asked.items():
        w, h = pages[k].size
        pages[k].convert("RGB").save("%s/in_%03d.png" % (work, k))
        jobs.append("\t".join([os.path.abspath("Assets/Effects/OrbLens.fxc"), "Technique1", "%s/out_%03d.png" % (work, k), str(w), str(h), "255", "255", "255", "@0=%s/in_%03d.png" % (work, k), "blend=alpha", "bg=0,0,0",
                               "uViewTopLeft=0,0", "uViewSize=%d,%d" % (w, h), "uOpacity=1", "uIntensity=1", "uTime=0", "uColor=%.4f,%.4f,%.4f" % (150 / 255, 60 / 255, 210 / 255),
                               "uHole=%.3f,%.3f,%d,%.4f" % (x, y, C["HoleTiles"] * 16, strength), "uShock=%.3f,%.3f,%.3f,%.3f" % (ring, 46 + ring * 0.12, 12 * wave, body)]))
    with open(work + "/jobs.txt", "w") as f:
        f.write("\n".join(jobs))
    done = subprocess.run([args.bench, "quads", work + "/jobs.txt"], capture_output=True, text=True)
    if done.returncode:
        sys.exit(done.stderr[-800:])
    for k in asked:
        pages[k] = Image.open("%s/out_%03d.png" % (work, k)).convert("RGBA")
    print("bent", len(asked), "pictures")


# ---------------------------------------------------------------- the recordings
def orb(args, fork):
    rows = [r for r in trace(args, "orb_" + fork) if r["t"] < (438 if fork == "BlackHole" else 597)]
    sheets = {n: Image.open(ORB + n + ".png").convert("RGBA") for n in ("Orbullom", "OrbullomHollow", "OrbullomRadiant", "OrbullomMotes", "OrbStar", "OrbWish", "OrbSun", "OrbSun_Burst", "OrbHole", "OrbHole_Implosion")}
    globes = [sheets[n] for n in ("Orbullom", "OrbullomHollow", "OrbullomRadiant")]
    kit = [Image.new("RGBA", (40, 1120))] + [V(args, "Armor_%s_%d" % q) for q in zip(("Body", "Legs"), prev.SETS["hallow"][1:])]
    gun, bolt, ray, knight, pixie, eye = (V(args, n) for n in ("Item_514", "Projectile_88", "Projectile_100", "NPC_140", "NPC_75", "NPC_125"))
    light, w, h, floor = Light(), 780, 440, 372
    x0, y0 = rows[0]["p"][0] + 10 - 100, rows[0]["p"][1] + 42 - floor
    dark = ((14, 16, 40), (46, 42, 84))
    back, rng = sky(w, h, dark), random.Random(5)
    d = ImageDraw.Draw(back)
    for _ in range(90):
        x, y = rng.randrange(w) // 2 * 2, rng.randrange(h - 150) // 2 * 2
        d.rectangle((x, y, x + 1, y + 1), fill=rng.choice(((120, 118, 170, 255), (170, 170, 210, 255), (90, 84, 140, 255))))
    land = last.Land([(floor + 8) // 16] * (w // 16 + 2), h // 16 + 2, V(args, "Tiles_2"), V(args, "Tiles_0"), 0.6)
    pops, specks, pages, frames, trails, walk, shake, ages, seen, hurt, bent, spent = Pops(), Specks(8), [], [], {}, 0.0, 0, {}, set(), {}, {}, {}
    bursts, life = C["HoleTicks"] + 15, C["HoleTicks"] + 15 + A["ImplosionFrames"] * 4

    def cell(name, x, y, wide, high):
        return sheets[name].crop((x, y, x + wide, y + high))

    def star(page, x, y, kind, clock, k=1.0):
        z = A["Star"]
        blit(page, cell("OrbStar", kind * (z + 2), clock // 3 % A["StarFrames"] * (z + 2), z, z), round(x / 2) * 2 - z / 2, round(y / 2) * 2 - z / 2, k)

    for r in rows:
        t, (px, py, face, moved, anim, rot), (lit, gold, flash, reveal, form) = r["t"], r["p"], r["o"]
        x, feet = px + 10 - x0, py + 42 - y0
        walk += abs(moved)
        for n in r["n"]:
            hurt[n[0]] = hurt.get(n[0], 0) + n[6]                                       # their damage summed up, or there would be nothing else to see
            if hurt[n[0]] and ((t + n[0] * 9) % 40 == 0 or n[6] > 250):
                pops.add(n[2] + n[4] / 2 - x0 + specks.rng.uniform(-6, 6), n[3] - 8 - y0, hurt.pop(n[0]), CREAM)
            if len(spent) and spent.get(n[0], 0) > n[7]:
                spent[(n[0], "f")] = 10
            spent[n[0]] = n[7]
            spent[(n[0], "f")] = max(0, spent.get((n[0], "f"), 0) - 1)
        now = set()
        for q in r["q"]:
            key, qx, qy = (q[0], q[10]), q[1] - x0, q[2] - y0
            now.add(key)
            ages[key] = ages.get(key, -1) + 1
            if q[0] in ("OrbStar", "OrbSun") and q[6] > (q[4] if q[0] == "OrbStar" else 24):
                trails.setdefault(key, []).insert(0, (qx, qy, int(q[5])))
                del trails[key][9 if q[0] == "OrbStar" else 12:]
                if t % 3 == 0:
                    specks.add(qx, qy, specks.rng.uniform(-0.8, 0.8), specks.rng.uniform(-0.8, 0.8), 18, KINDS[int(q[5])][4] if q[0] == "OrbStar" else (255, 200, 100), 0.02, 2)
            if q[0] == "OrbSun" and q[5] > 0 and ("b", key, "x") not in seen:
                seen.add(("b", key, "x"))
                shake = 14
                for e in range(1, 11):
                    if int(q[4]) >> e & 1:
                        for _ in range(9):
                            a = specks.rng.uniform(0, math.tau)
                            specks.add(qx, qy, math.cos(a) * 9, math.sin(a) * 9 - 1, 30, KINDS[e][4], 0.06, 4)
            if q[0] == "OrbHole":
                c = int(q[6]) - 1
                if c < bursts:
                    for _ in range(2):
                        a, o = specks.rng.uniform(0, math.tau), specks.rng.uniform(90, 300)
                        specks.add(qx + math.cos(a) * o, qy + math.sin(a) * o, -math.cos(a) * o * 0.05 - math.sin(a) * o * 0.022, -math.sin(a) * o * 0.05 + math.cos(a) * o * 0.022, 20, (196, 110, 240), 0, 2)
                elif c == bursts:
                    shake = 30
                    for _ in range(60):
                        a, v = specks.rng.uniform(0, math.tau), specks.rng.uniform(4, 16)
                        specks.add(qx, qy, math.cos(a) * v, math.sin(a) * v, 34, specks.rng.choice(((196, 110, 240), (250, 150, 178), (255, 255, 255))), 0.03, 4)
            if q[0] == "OrbWish" and t % 6 == 0:
                specks.add(qx + specks.rng.uniform(-10, 10), qy + 8, 0, -1.0, 24, (255, 214, 110), 0, 2)
        for key in [k for k in ages if k not in now]:
            if key[0] == "OrbStar" and key in trails:
                sx, sy, e = trails[key][0]
                for _ in range(8):
                    specks.add(sx, sy, specks.rng.uniform(-3, 3), specks.rng.uniform(-3, 3), 20, KINDS[e][4], 0.04, 2)
            if key[0] == "OrbWish":
                for k in range(16):
                    specks.add(x, feet - 24, math.cos(k * math.tau / 16) * 3.6, math.sin(k * math.tau / 16) * 3.6, 22, (255, 214, 110), 0, 2)
            del ages[key]
            trails.pop(key, None)
        pops.tick()
        specks.tick()
        shake = max(0, shake - 1)
        if t % EVERY:
            continue
        page = back.copy()
        page.alpha_composite(land.img.crop((0, 0, w, h)), (0, 4))
        # the enemies
        for who, kind, nx, ny, nw, nh, lost, marks in r["n"]:
            cx, by = nx + nw / 2 - x0, ny + nh - y0
            if kind == 140:
                f = knight.crop((0, (1 + (t // 7 + who) % 14) * 56, knight.width, (2 + (t // 7 + who) % 14) * 56))
                blit(page, f, cx - f.width / 2, by - 56 + 4)
            elif kind == 125:
                high = eye.height // 6
                f = eye.crop((0, (t // 6 % 3) * high, eye.width, (t // 6 % 3 + 1) * high))
                a = math.atan2(feet - 21 - (by - nh / 2), x - cx)
                turned(page, f, (f.width / 2, high * 0.62), (cx, by - nh / 2), a - math.pi / 2)
            else:
                high = pixie.height // 4
                f = pixie.crop((0, (t // 5 + who) % 4 * high, pixie.width, ((t // 5 + who) % 4 + 1) * high))
                light(page, cx, by - nh / 2, (90, 80, 50), 0.6, 60)
                blit(page, f, cx - f.width / 2, by - nh / 2 - high / 2)
            up, glow = (cx, ny - y0 - 16), spent.get((who, "f"), 0)                      # OrbFoe.PostDraw: its marks
            if glow:
                light(page, up[0], up[1], (130, 240, 200), glow / 10, 40 + (10 - glow) * 12)
            n, wide, was_ = min(marks, 8), max(18, min(64, nw * 0.5 + 10)), None
            spots = []
            for k in range(n):
                along = 0 if n == 1 else k / (n - 1) * 2 - 1
                spots.append((up[0] + along * wide, up[1] - 10 + 12 * along * along - (0 if k % 2 == 0 else 9) + 2 * round(math.sin(t / 60 * 3 + k * 1.7))))
            for a, b in zip(spots, spots[1:]):
                beam(page, a, b, (90, 200, 160), 0.7, 2)
            for sx, sy in spots:
                blit(page, cell("OrbullomMotes", 12, 0, 10, 10), round(sx / 2) * 2 - 5, round(sy / 2) * 2 - 5)
        # the black hole
        for q in r["q"]:
            if q[0] != "OrbHole":
                continue
            qx, qy, c, full = q[1] - x0, q[2] - y0, int(q[6]) - 1, min(q[12], C["HoleMostShots"])
            k_ = len(pages)
            if c > bursts:
                since, gone = c - bursts - 1, min(1, (c - bursts - 1) / (life - bursts))
                spark = max(0, 1 - since / 14)
                light(page, qx, qy, (255, 215, 255), spark * spark, 700 + 500 * full / 40)
                light(page, qx, qy, (170, 60, 230), (1 - gone) * 0.9, 620 + 260 * full / 40)
                if since < 16:
                    bar(page, qx, qy, 900 + 500 * full / 40, 6 * spark + 2, (255, 230, 255), spark)
                f, z = min(since // 4, A["ImplosionFrames"] - 1), A["Implosion"]
                blit(page, cell("OrbHole_Implosion", f // A["ImplosionRows"] * (z + 2), f % A["ImplosionRows"] * (z + 2), z, z), round(qx / 2) * 2 - z / 2, round(qy / 2) * 2 - z / 2)
                g_ = (c - bursts) / (life - bursts)
                bent[k_] = (qx, qy, 0, 1, 110 + 470 * (1 - (1 - g_) ** 2.2), (1 - g_) ** 2)
                continue
            grown, falls = min(1, c / 18), max(0, min(1, (c - C["HoleTicks"]) / 15))
            light(page, qx, qy, (60, 20, 120), 0.75 * grown, 760 * (1 - 0.5 * falls))
            light(page, qx, qy, (150, 50, 200), 0.6 * grown, 340 + 14 * math.sin(c * 0.2))
            reach = C["HoleTiles"] * 16
            for k in range(40):
                p = (c / (26 + 20 * dice(k, 1)) + dice(k, 2)) % 1
                in_ = p ** 1.7
                far = (reach * (0.6 + 0.38 * dice(k, 3)) * (1 - in_) + 40 * in_) * (1 - 0.6 * falls)
                turn = dice(k, 4) * math.tau + 1.5 * in_ + c * 0.004
                a, long = turn + math.pi - 0.5 * (1 - in_), 12 + 46 * in_
                sx, sy = qx + math.cos(turn) * far, qy + math.sin(turn) * far
                tone = tuple(int(u + (v - u) * p) for u, v in zip((80, 40, 160), (236, 150, 244)))
                beam(page, (sx, sy), (sx + math.cos(a) * long, sy + math.sin(a) * long), tone, math.sin(p * math.pi) * 0.85 * grown, 2)
            open_ = A["HoleOpen"] * 4
            f = c // 4 if c < open_ else A["HoleOpen"] + (c - open_) // 3 % A["HoleLoop"] if c < C["HoleTicks"] else A["HoleOpen"] + A["HoleLoop"] + min(A["HoleClose"] - 1, (c - C["HoleTicks"]) * A["HoleClose"] // 15)
            z = A["Hole"]
            blit(page, cell("OrbHole", f // A["HoleRows"] * (z + 2), f % A["HoleRows"] * (z + 2), z, z), round(qx / 2) * 2 - z / 2, round(qy / 2) * 2 - z / 2)
            for k in range(min(q[12], 20)):
                turn, far = c * (0.09 + 0.08 * dice(k, 5)) + dice(k, 6) * math.tau, (56 + 42 * dice(k, 7)) * (1 - falls)
                ox, oy = math.cos(turn) * far, math.sin(turn) * 0.42 * far
                ox, oy = ox * math.cos(-0.30) - oy * math.sin(-0.30), ox * math.sin(-0.30) + oy * math.cos(-0.30)
                light(page, qx + ox, qy + oy, (230, 120, 240), 0.8, 26)
                sx, sy = round((qx + ox) / 2) * 2, round((qy + oy) / 2) * 2
                blit(page, Image.new("RGBA", (4, 4), (255, 255, 255, 255)), sx - 2, sy - 2)
            if falls > 0:
                light(page, qx, qy, (255, 220, 255), falls, 60 + 160 * falls)
                bar(page, qx, qy, 40 + 620 * falls * falls, 4, (255, 230, 255), falls)
                bar(page, qx, qy, 4, 30 + 160 * falls * falls, (200, 110, 240), falls)
            bent[k_] = (qx, qy, BEND * min(1.6, grown * (0.8 + 0.08 * math.sin(c * 0.16) + 0.7 * falls)), A["Hole"] * 0.5 * (1 - falls) + 14 * falls, 0, 0)
        # the shots, the stars
        for q in r["q"]:
            name, qx, qy, a0, a1, a2, clock, more, vx, vy, ident, left, _ = q
            qx, qy, clock = qx - x0, qy - y0, int(clock)
            if name in ("v88", "v100"):
                if -20 < qx < w + 20 and -20 < qy < h:
                    im = bolt if name == "v88" else ray
                    turned(page, im, (im.width / 2, im.height / 2), (qx, qy), math.atan2(vy, vx) + math.pi / 2, 0.9)
            elif name == "OrbStar":
                age, e = clock - 1 - int(a1), int(a2)
                if age < 0:
                    continue
                k = min(1, left / 12)
                for i, (sx, sy, _) in reversed(list(enumerate(trails.get((name, ident), [])))):
                    p = 1 - (i + 1) / 10
                    light(page, sx, sy, tuple(int(u + (v - u) * p) for u, v in zip(KINDS[e][5], KINDS[e][4])), 0.75 * p * k, 8 + 22 * p)
                light(page, qx, qy, KINDS[e][4], 0.8 * k, 78 if e >= 9 else 56)
                star(page, qx, qy, e, clock, k)
            elif name == "OrbWish":
                k = min(1, left / 60)
                k = k * 0.45 if k < 1 and clock // 4 % 2 == 0 else k
                up = 2 * round(math.sin(t / 60 * 3 + ident) * 1.5)
                light(page, qx, qy + up, (230, 180, 70), 0.30 * k, 20, 190)
                light(page, qx, qy + up, (230, 170, 60), 0.7 * k, 70)
                z = A["Wish"]
                blit(page, cell(name, 0, clock // 5 % A["WishFrames"] * (z + 2), z, z), round(qx / 2) * 2 - z / 2, round((qy + up) / 2) * 2 - z / 2, k)
            elif name == "OrbSun":
                if a2 > 0:
                    since, z = max(0, int(more) - 1), A["Burst"]
                    light(page, qx, qy, (230, 130, 30), 0.8 * (1 - since / 40), 440)
                    i = min(since // 4, A["BurstFrames"] - 1)
                    blit(page, cell("OrbSun_Burst", i // A["BurstRows"] * (z + 2), i % A["BurstRows"] * (z + 2), z, z), round(qx / 2) * 2 - z / 2, round(qy / 2) * 2 - z / 2)
                    continue
                grown = min(1, clock / 24)
                for i, (sx, sy, _) in reversed(list(enumerate(trails.get((name, ident), [])))):
                    p = 1 - (i + 1) / 13
                    light(page, sx, sy, (int(200 + 40 * p), int(50 + 110 * p), int(10 + 40 * p)), 0.7 * p, 26 + 70 * p)
                light(page, qx, qy, (230, 130, 30), 0.9 * grown, 70 + 110 * grown)
                z = A["Sun"]
                if grown > 0.35:
                    blit(page, cell("OrbSun", 0, clock // 4 % A["SunFrames"] * (z + 2), z, z), round(qx / 2) * 2 - z / 2, round(qy / 2) * 2 - z / 2, min(1, (grown - 0.35) * 3))
                n = 0
                for e in range(1, 11):
                    if int(a1) >> e & 1:
                        turn, far = clock * 0.13 + n * math.pi / 2, 64 - 30 * grown
                        n += 1
                        light(page, qx + math.cos(turn) * far, qy + math.sin(turn) * 0.8 * far, KINDS[e][4], 0.9, 40)
                        star(page, qx + math.cos(turn) * far, qy + math.sin(turn) * 0.8 * far, e, clock)
        # its wearer
        air = feet < floor - 4
        frame = 3 if anim > 0 else 5 if air else 6 + int(walk / 11) % 14 if abs(moved) > 0.1 else 0
        mx, my, beat, k, more = x, feet + 2 - 56 + 14 - (2 if frame in (7, 8, 9, 14, 15, 16) else 0), 0.85 + 0.15 * math.sin(t / 60 * 1.7), flash / 34, 0.35 if reveal > 0 else 0
        light(page, mx, my, GLOW[form], 0.42 * beat + 0.55 * k + more, 62 + 54 * k + 30 * more)
        light(page, mx, my, HEM[form], 0.24 * beat + 0.5 * more, 96)
        ring = globes[form]
        high = ring.height // 48
        pic = ring.crop((0, t // 4 % 48 * high, ring.width, t // 4 % 48 * high + high - 2))
        if k > 0:
            pic = Image.merge("RGBA", ImageChops.add(pic.convert("RGB"), Image.new("RGB", pic.size, tuple(int(c * k) for c in PALE[form]))).split() + (pic.getchannel("A"),))

        def ringed(front):
            wide = 25 * (1 - math.sin(min(1, k) * math.pi) * 0.75)
            for i in range(4):
                a = t / 60 * 1.35 + i * math.pi / 2
                if (math.sin(a) > 0) != front:
                    continue
                ox, oy, lean = math.cos(a) * wide, math.sin(a) * wide * 0.30, -0.30 * face
                ox, oy = ox * math.cos(lean) - oy * math.sin(lean), ox * math.sin(lean) + oy * math.cos(lean)
                rich = i < gold
                on = rich or i < lit or k > 0 or reveal > 0
                sx, sy = round((mx + ox) / 2) * 2, round((my + oy) / 2) * 2
                if on:
                    light(page, sx, sy, (230, 190, 90) if rich else PALE[form], 0.55, 26)
                blit(page, cell("OrbullomMotes", (2 if rich else 1 if on else 0) * 12, form * 12, 10, 10), sx - 5, sy - 5, 1.0 if on else 0.8)
        ringed(False)
        body = ap.compose(*[ap.load_frames(p, 1)[0] if isinstance(p, str) else p for p in kit], frame, [0] * 20, face=False, crown=[(pic, 4, 0)], split=True)
        under, over = body if isinstance(body, tuple) else (body, None)
        blit(page, under if face > 0 else ImageOps.mirror(under), x - 20, feet + 2 - 58)
        if anim > 0:                                                                   # decompiled DrawPlayer_27_HeldItem, useStyle 5, and DrawPlayerItemPos (514: 3 px down)
            turned(page, gun if face > 0 else ImageOps.mirror(gun), (0 if face > 0 else gun.width, gun.height / 2), (x - face * 2, feet - 18), rot)
        if over is not None:
            blit(page, over if face > 0 else ImageOps.mirror(over), x - 20, feet + 2 - 58)
        ringed(True)
        for q in specks.p:
            sx, sy = int(q[0]) // 2 * 2, int(q[1]) // 2 * 2
            if 0 <= sx < w - q[8] and 0 <= sy < h - q[8]:
                page.paste(tuple(q[6]) + (255,), (sx, sy, sx + q[8], sy + q[8]))
        late = Image.new("RGBA", page.size, (0, 0, 0, 0))                                # damage numbers go over the filter, as the game's do
        pops.draw(late)
        pages.append(page)
        frames.append((t, late, round(math.cos(t * 2.1) * shake * 0.35) if shake else 0))
    if bent and args.bench:
        lens(args, pages, bent)
    done = []
    for page, (t, late, dy) in zip(pages, frames):
        page = page.convert("RGBA")
        page.alpha_composite(late)
        if dy:
            shaken = Image.new("RGBA", page.size, dark[0] + (255,))
            shaken.paste(page, (0, dy))
            page = shaken
        done.append(page.convert("RGB"))
    press = next(r["t"] for r in rows if r["o"][4] > 0)
    if fork == "BlackHole":
        told = ((0, "The fifth attack sends four shooting stars, each infused with a random element"), (press - 3, "Black Hole: it drags in enemies and every shot, the boss's and your own"),
                (press + C["HoleTicks"] - 6, "Then it implodes, harder for each shot it swallowed"), (press + bursts + 60, "Cosmic Revelation: for 6 seconds every attack is the fifth; caught stars add more"),
                (next((r["t"] for r in rows if r["t"] > press and r["o"][4] == 0), 9999), "The skill is over: the globe is itself again"))
    else:
        wish = next((r["t"] for r in rows if any(q[0] == "OrbWish" for q in r["q"])), 9999)
        told = ((0, "Shooting stars: a colour for each element, and each leaves its debuff"), (wish, "A floating star: touched, the next attack counts as the fifth"), (wish + 110, "Shooting stars: a colour for each element, and each leaves its debuff"),
                (press - 3, "Second Sun: the next three volleys are one big star each, holy, with four of the elements"), (press + 100, "Cosmic Revelation: every attack is the fifth; each star caught adds 3 seconds and one more big star"),
                (next((r["t"] for r in rows if r["t"] > press and r["o"][4] == 0), 9999), "The skill is over: the globe is itself again"))
    base.write(args, base.strip(done, lambda k: [q for a, q in told if a <= frames[k][0]][-1], 15), "artifact-orbullom-black-hole" if fork == "BlackHole" else "artifact-orbullom-second-sun", 6)


# ---------------------------------------------------------------- the ten elements
LEAVES = {"Frostburn": "8 life a second", "Hellfire": "15 life a second", "Shocked": "a third shock stuns and deals half as much again", "Shadowflame": "15 life a second", "CursedInferno": "24 life a second", "Ichor": "15 less defense",
          "AcidVenom": "30 life a second", "JadeCurse": "one stack; at three (bosses six) it turns to jade", "Celled": "60 life a second", "Daybroken": "100 life a second"}


def sheet(args):
    page = Image.new("RGB", (1000, 92 + 5 * 92), (30, 27, 42))
    d, light = ImageDraw.Draw(page), Light()
    fonts = {n: ImageFont.truetype("C:/Windows/Fonts/%s.ttf" % f, n) for n, f in ((20, "georgiab"), (17, "georgiab"), (14, "segoeui"))}
    d.text((40, 22), "Alignment: the ten elements of a shooting star", (255, 214, 130), fonts[20])
    d.text((40, 52), "The stronger, the rarer. A volley never has two alike.", (176, 168, 196), fonts[14])
    stars = Image.open(ORB + "OrbStar.png").convert("RGBA")
    page = page.convert("RGBA")
    d = ImageDraw.Draw(page)
    for k, (name, weight, ticks, buff, glow, hem) in enumerate(KINDS[1:]):
        x, y = 40 + k // 5 * 480, 92 + k % 5 * 92
        light(page, x + 36, y + 40, hem, 0.9, 120)
        light(page, x + 36, y + 40, glow, 0.9, 84)
        blit(page, stars.crop(((k + 1) * 32, 0, (k + 1) * 32 + 30, 30)).resize((60, 60), Image.NEAREST), x + 6, y + 10)
        d.text((x + 92, y + 14), re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name), (255, 236, 196), fonts[17])
        d.text((x + 92, y + 38), LEAVES[name] + (" for %s s" % ("%.1f" % (ticks / 60)).rstrip("0").rstrip(".") if ticks else ""), (190, 184, 206), fonts[14])
        d.text((x + 430, y + 15), "%g%%" % weight, (150, 214, 255), fonts[17], anchor="ra")
    page.convert("RGB").save("%s/%s_artifact-orbullom-elements.png" % (args.out, base.DATE))


# ---------------------------------------------------------------- the chain on a sheet
# measured with tools/server-test --only batch95, COGTEST_PART=worth (docs/balance/artifacts.csv): how much more damage a second a mage does with it on their head than with nothing, at one boss without armor, with a weapon of
# the stage: on one spot, and fetching every star that floats; from the fork on over whole three minutes, the skill whenever it can be
STARS, SOULS = 75, ((1, 548), (1, 549), (1, 547), (1, "Content/Bosses/LethalLearningMechanism/Items/SoulOfInsight"))
COSTS = {"": (), "ShootingStar": ((10, STARS), (10, 117)), "WishingStar": ((15, STARS), (15, 502)), "Alignment": ((20, STARS), (5, 549)), "Constellation": ((20, STARS),) + SOULS, "BlackHole": ((25, STARS), (10, 1508), "2 points"),
         "SecondSun": ((25, STARS), (10, 1508), "2 points"), "CosmicRevelation": ((40, STARS), (20, 3457), "3 points")}


def measured():
    """The chain's steps as they were measured last (docs/balance/artifacts.csv): on one spot, and with every star caught."""
    import csv
    out = {}
    for r in csv.DictReader(open("docs/balance/artifacts.csv", encoding="utf-8-sig")):
        if r["name"] != "Orbullom" or r["kind"] != "step":
            continue
        gains, theirs = [float(v) for v in re.findall(r"\+([\d.]+)%", r["eff_dps"])], float(re.search(r"\+([\d.]+)%", r["anchor_dps"]).group(1))
        node = r["node"].split(" (")[0]
        key = "" if node == "bare" else node.replace(" ", "")
        low, high = gains[0], gains[-1] if len(gains) > 1 else None
        if key in out:                                                                    # the last node, one row for each side of the fork
            out[key][4] = (min(out[key][4][0], low), max(out[key][4][1], low))
            out[key][5] = (min(out[key][5][0], high), max(out[key][5][1], high))
        else:
            out[key] = [key, r["stage"].split()[0], r["stage_anchor"], theirs, (low, low), (high, high) if high else None, (-1 if key == "BlackHole" else 1 if key == "SecondSun" else 0, int(r["step"])), COSTS[key]]
    return tuple(tuple(q) for q in out.values())


def chain(args):
    was.tree(args, "The Orbullom's chain", measured(), ("Added to a mage's damage, against vanilla's headpieces", "on one spot", "with its stars caught"),
             lambda name: Image.open(ORB + ("Node_%s.png" % name if name else "Orbullom.png")).convert("RGBA").crop((0, 0, 32, 32 if name else 28)),
             ("Orbullom", "As it falls from the sky: 10% more magic damage, and every fifth magic attack gives its mana instead of taking it"), "research-orbullom-chain", ((186, 120, 240), (255, 190, 90)), True, ((0, "same"), (0.4, "+40%"), (0.8, "+80%"), (1.2, "+120%")))


PARTS = {"hole": lambda a: orb(a, "BlackHole"), "sun": lambda a: orb(a, "SecondSun"), "elements": sheet, "nodes": chain}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--vanilla", required=True)
    p.add_argument("--trace", action="append", default=[])
    p.add_argument("--bench")
    p.add_argument("--work", default=".")
    p.add_argument("--only")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for name in args.only.split(",") if args.only else PARTS:
        PARTS[name](args)


if __name__ == "__main__":
    main()
