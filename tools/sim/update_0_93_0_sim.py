"""D5 proofs for Cogpunk 0.93.0. Run from the repo root:

    python -P tools/sim/update_0_93_0_sim.py --vanilla DIR --trace DIR [--trace DIR] [--bench fxbench.exe] [--before DIR] [--work DIR] [--only behemoth,...] [--out DIR] [--contacts DIR]

--vanilla: vanilla's textures as PNG. --trace: where tools/server-test (--only batch93, --record) left its recordings. --bench: tools/fx-bench's program (the jade shader is the game's own, through its own
graphics library). --work: a folder for its pictures. --before: the behemoth's sheet as it was. Writes docs/media/2026-12-29_*:
    summon-jade-behemoth.gif            recorded: out of its coin, a brace, the beam, the recharge while its owner goes on up two steps. Every stone is where the mod's own code laid it (JadeBehemothRig.Lay)
    artifact-the-reassemblers.gif       recorded: The Reassemblers at rest, running, jumping, building near and far, laying a wall with both claws, fighting (ReassemblerArms.Lay)
    combat-jade-curse.gif               the jade curse and its statues on four targets, before and now
    artifact-jadefied-hammer.gif        recorded: the Amber Hammer's whole chain on the jade side: thrown, the skull caught, a charged slam; into the amber, a blow, two slams that are charged by themselves
    artifact-amber-reliquary.gif        recorded: the same on the reliquary's side
    combat-slams-on-a-crowd.gif         six zombies under each of the four weapons that struck only one of them, before and now
    research-amber-hammer-chain.png     the chain: its nodes, what they ask for, what they do, and what each step was measured at
Left out: sound, the world's light.
"""
import argparse
import hashlib
import math
import os
import random
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../art/bosses/trashtr0m"))
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as base  # noqa: E402
import update_0_92_0_sim as prev  # noqa: E402
from rig import RAMP  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402
from update_0_91_0_sim import Pops, Specks  # noqa: E402

EVERY = 3
base.DATE = "2026-12-29"
CREAM, HURT, GREEN = (244, 232, 200), (255, 160, 80), (150, 240, 170)
V, blit, turned, sky, somebody, trace = prev.V, prev.blit, prev.turned, prev.sky, prev.somebody, prev.trace


# ---------------------------------------------------------------- the Jade Behemoth
def behemoth(args):
    rows = [r for r in trace(args, "behemoth")]
    first = next(k for k, r in enumerate(rows) if r.get("b") and r["b"][3])
    rows = rows[max(0, first - 40):]
    RD = "Content/Research/Summons/"
    stone, shine = (Image.open(RD + n + ".png").convert("RGBA") for n in ("JadeBehemoth", "JadeBehemoth_Glow"))
    coin, burst = (Image.open(RD + n + ".png").convert("RGBA") for n in ("JadeSpirit_Coin", "JadeSpirit_Burst"))
    beam, spark = (Image.open(RD + n + ".png").convert("RGBA") for n in ("JadeBehemothBeam", "JadeBehemothSpark"))
    eye = V(args, "NPC_133")
    w, h = 720, 400
    p0 = rows[0]["p"]
    col0 = int((p0[0] + 10) // 16)                                                  # the field: two steps, 4 and 8 tiles ahead of where the player stood
    ground = p0[1] + 42
    left = (col0 - 30) * 16
    land = last.Land([8 if c < 34 else 7 if c < 38 else 6 if c < 60 else 8 for c in range(100)], 16, V(args, "Tiles_2"), V(args, "Tiles_0"))
    cam, frames, pops, specks, walk, shown, flash, foot = None, [], Pops(), Specks(6), 0.0, 0, 99, {}
    was = Image.open(os.path.join(args.before, "JadeBehemoth.png")).convert("RGBA") if args.before else None
    for r in rows:
        t = r["t"]
        x, y, face, vx = r["p"]
        b = r.get("b")
        want = x + 10 + 60
        cam = want if cam is None else cam + (want - cam) * 0.05
        walk += abs(vx)
        if b and b[3] != shown:
            shown, flash = b[3], 0
        flash += 1
        for k, n in enumerate(r["n"]):
            if n[2] > 0 and t % 3 == 0:
                pops.add(n[0] + 20 + specks.rng.uniform(-12, 12), n[1] - 8, n[2], GREEN)
        if r.get("l") and r["l"][3] > 0:
            lx, ly, a, long = r["l"]
            ex, ey = lx + math.cos(a) * long, ly + math.sin(a) * long
            for n in r["n"]:
                if t % 2 == 0:
                    q = specks.rng.uniform(0, math.tau)
                    specks.add(n[0] + 20, n[1] + 20, math.cos(q) * 3, math.sin(q) * 3, 16, (120, 240, 120), 0.1)
        pops.tick()
        specks.tick()
        if t % EVERY:
            continue
        ox, oy = int(round((cam - w / 2) / 2)) * 2, int(round((ground - 322) / 2)) * 2
        page = sky(w, h)
        page.alpha_composite(land.img.crop((ox - left, 0, ox - left + w, land.img.height)).crop((0, 0, w, min(land.img.height, h - int(ground - 8 * 16 - oy)))), (0, int(ground - 8 * 16 - oy)))
        for k, n in enumerate(r["n"]):
            f = eye.crop((0, (t // 6 + k) % (eye.height // 32 if eye.height > 60 else 1) * 32, eye.width, 0)) if False else eye.crop((0, 0, eye.width, eye.height // 2))
            a = math.atan2(y - n[1], x - n[0])
            turned(page, f, (f.width / 2, f.height / 2), (n[0] + 20 - ox, n[1] + 20 - oy), a + math.pi if False else a, flip=math.cos(a) < 0)
        body = 6 + int(walk / 11) % 14 if vx else 0
        if b and not b[3]:                                                            # its coin
            f = t // 6 % 8
            blit(page, coin.crop((0, f * 34, 32, f * 34 + 32)), b[0] - 16 - ox, b[1] - 28 - oy)
        if r.get("d"):
            sx, sy = b[0] - ox, b[1] - oy
            sx, sy = round(sx / 2) * 2, round(sy / 2) * 2
            for dx, dy, cx, cy, cw, ch, kx, ky, flip, alpha, red in r["d"]:
                im = (stone if alpha else shine).crop((cx, cy, cx + cw, cy + ch))
                if flip:
                    im = ImageOps.mirror(im)
                if alpha:
                    if red < 255:
                        k = red / 255
                        im = Image.merge("RGBA", [q.point(lambda v: int(v * k)) for q in im.split()[:3]] + [im.getchannel("A")])
                    blit(page, im, sx + dx - kx, sy + dy - ky)
                else:
                    blit(page, im, sx + dx - kx, sy + dy - ky, red / 255, True)
            lx, ly, a, long = r["l"]
            if long > 1 and b[5]:
                lx, ly = lx - ox, ly - oy
                strip = Image.new("RGBA", (int(min(long, 900)) // 2 * 2, 22), (0, 0, 0, 0))
                for k in range(0, strip.width, 24):
                    f = (t // 2 - k // 24) % 6
                    strip.paste(beam.crop((0, f * 24, 24, f * 24 + 22)), (k, 0))
                for wide, s in ((58, 0.10), (40, 0.16), (28, 0.22)):                        # LaserShaderSystem's light round it, roughly
                    glow = Image.new("RGBA", (strip.width, wide), (52, 150, 66, 255))
                    turned(page, glow, (0, wide / 2), (lx, ly), a, s, True)
                turned(page, strip, (0, 11), (lx, ly), a, 1, True)
                f = t // 3 % 4
                s = spark.crop((0, f * 40, 38, f * 40 + 38))
                blit(page, s, lx - 19, ly - 19, 0.78, True)
            elif b[5] and r["b"][4] < 18 and r["b"][4] > 0:
                f = 4 + (r["b"][4] >= 9)
                blit(page, spark.crop((0, f * 40, 38, f * 40 + 38)), lx - ox - 19, ly - oy - 19, 0.35 + 0.65 * r["b"][4] / 18, True)
        if b and flash < 10:
            f = flash * 5 // 10
            blit(page, burst.crop((0, f * 50, 48, f * 50 + 48)), b[0] - 24 - ox, b[1] - 40 - oy)
        page.alpha_composite(somebody(args, body, face), (int(x + 10 - 20 - ox), int(y + 42 - 56 + 4 - oy)))
        for q in specks.p:
            px, py = (int(q[0]) - ox) // 2 * 2, (int(q[1]) - oy) // 2 * 2
            if 0 <= px < w - 4 and 0 <= py < h - 4:
                page.paste(tuple(q[6]) + (255,), (px, py, px + q[8], py + q[8]))
        kept = [q[:] for q in pops.p]
        for q in pops.p:
            q[0], q[1] = q[0] - ox, q[1] - oy
        pops.draw(page)
        pops.p = kept
        if was is not None:                                                          # what it was
            box = Image.new("RGBA", (172, 122), (20, 18, 27, 255))
            box.paste(sky(168, 100).convert("RGBA"), (2, 20))
            f = t // 8 % 6
            box.alpha_composite(was.crop((0, f * 100, 144, f * 100 + 98)), (14, 20))
            words(box, 86, 2, "Before", CREAM, 14)
            page.paste(box, (w - 178, 6))
        frames.append((t, page.convert("RGB"), r))
    # five seconds of beam are two and a half here
    cut = [q for q in frames if not (q[2].get("b") and 80 < q[2]["b"][4] < 236)]
    pics = [q[1] for q in cut]

    def say(k):
        b = cut[k][2].get("b")
        if not b or not b[3]:
            return "The Jade Behemoth: carved stones that jade holds together"
        if not b[5]:
            return "It drops from its coin and lands on all four feet"
        c = b[4]
        return "It crouches, its rune stones rise" if c < 18 else "The beam throws it back; its runes race to the lens" if c < 318 else "Spent, it slumps and steams, and treads after its owner, step by step"
    base.write(args, base.strip(pics, say, 15), "summon-jade-behemoth", 5)


# ---------------------------------------------------------------- The Reassemblers
MINE = "Content/Bosses/LethalLearningMechanism/Reassemblers/"


def arms(args):
    rows = trace(args, "arms")
    w, h = 720, 400
    cable, claw = (Image.open(MINE + n + ".png").convert("RGBA") for n in ("ReassemblerCable", "ReassemblerClaw"))
    back = Image.open(MINE + "TheReassemblers_Back.png").convert("RGBA")
    eye = V(args, "NPC_2")
    land = last.Land([5] * 160, 14, V(args, "Tiles_2"), V(args, "Tiles_0"))
    brick, wall = V(args, "Tiles_38"), V(args, "Wall_5") if os.path.exists(os.path.join(args.vanilla, "Wall_5.png")) else None
    floor = rows[0]["p"][1] + 42                                                   # his feet
    cam = rows[0]["p"][0] + 10
    foot = None
    built, papered, frames, pops, specks, life, walk = [], [], [], Pops(), Specks(3), {}, 0.0
    for q in rows:
        t = q["t"]
        x, y, face, vx, vy = q["p"]
        cam += (x + 10 + (110 if 250 < t < 430 else 0) - cam) * 0.09
        if t == 262:
            foot = (int((x + 10) // 16), int((y + 41) // 16) + 0)
        if 262 <= t < 340 and (t - 262) % 13 == 12:
            built.append((foot[0] + 2 + (t - 262) // 13 * 2, int((floor + 1) // 16) - 1))
        if 352 <= t < 424 and (t - 352) % 4 == 3:
            k = (t - 352) // 4
            papered.append((int((x + 10) // 16) + 7 + k % 3, int((floor + 1) // 16) - 3 - k // 3))
        for n in q["n"]:                                                            # what each has lost since the last tick
            best = min(life, key=lambda k: abs(k[0] - n[1]) + abs(k[1] - n[2]), default=None)
            if best is not None and abs(best[0] - n[1]) + abs(best[1] - n[2]) < 12 and life[best] > n[6]:
                pops.add(n[1] + n[3] / 2, n[2] - 6, life[best] - n[6], HURT)
                for _ in range(8):
                    a = specks.rng.uniform(0, math.tau)
                    specks.add(n[1] + n[3] / 2, n[2] + n[4] / 2, math.cos(a) * 3, math.sin(a) * 3 - 1, 20, (240, 170, 70), 0.12)
        for k in [k for k in life if all(abs(k[0] - n[1]) + abs(k[1] - n[2]) >= 12 for n in q["n"])]:
            pops.add(k[0] + 14, k[1] - 6, life[k], HURT)
            for _ in range(22):
                a = specks.rng.uniform(0, math.tau)
                specks.add(k[0] + 14, k[1] + 14, math.cos(a) * 4, math.sin(a) * 4 - 1.5, 30, (170, 30, 40), 0.16, 4)
        life = {(n[1], n[2]): n[6] for n in q["n"]}
        pops.tick()
        specks.tick()
        walk += abs(vx)
        if t % EVERY:
            continue
        ox, oy = int(round((cam - w / 2) / 2)) * 2, int(round((floor - 316) / 2)) * 2
        page = sky(w, h)
        gy = int(floor - oy)
        page.alpha_composite(land.img.crop((640 + ox % 16, 80, 640 + ox % 16 + w, 80 + h - gy)), (0, gy))
        for tx, ty in papered:
            at = (tx * 16 - ox - 8, ty * 16 - oy - 8)
            if wall is not None:
                blit(page, wall.crop((324, 108, 356, 140)) if False else wall.crop((36, 36, 68, 68)), *at)
            else:
                ImageDraw.Draw(page).rectangle((at[0] + 8, at[1] + 8, at[0] + 23, at[1] + 23), fill=(70, 72, 80, 255))
        for tx, ty in built:
            blit(page, brick.crop((162, 54, 178, 70)), tx * 16 - ox, ty * 16 - oy)
        body = 5 if abs(vy) > 0.3 else 6 + int(walk / 11) % 14 if abs(vx) > 0.3 else 1 + (t // 4) % 4 if 262 <= t < 424 else 0
        for n in q["n"]:
            fr = eye.crop((0, (t // 8 % 2) * eye.height // 2, eye.width, (t // 8 % 2 + 1) * eye.height // 2))
            a = math.degrees(math.atan2(y - n[2], x - n[1]))
            fr = fr.rotate(-(a - 180), Image.NEAREST, expand=True) if n[5] < 0 else ImageOps.mirror(fr).rotate(-a, Image.NEAREST, expand=True)
            blit(page, fr, n[1] + n[3] / 2 - fr.width / 2 - ox, n[2] + n[4] / 2 - fr.height / 2 - oy)
        for dx, dy, sx, sy, size in q["d"]:
            blit(page, (cable if size == 20 else claw).crop((sx, sy, sx + size, sy + size)), int(round(dx)) - ox, int(round(dy)) - oy)
        page.alpha_composite(somebody(args, body, face, back), (int(x + 10 - 20 - ox), int(y + 42 - 56 + 4 - oy)))
        for q_ in specks.p:
            px, py = (int(q_[0]) - ox) // 2 * 2, (int(q_[1]) - oy) // 2 * 2
            if 0 <= px < w - 4 and 0 <= py < h - 4:
                page.paste(tuple(q_[6]) + (255,), (px, py, px + q_[8], py + q_[8]))
        kept = [r[:] for r in pops.p]
        for r in pops.p:
            r[0], r[1] = r[0] - ox, r[1] - oy
        pops.draw(page)
        pops.p = kept
        frames.append(page.convert("RGB"))
    said = ((0, "At rest: both arms alike, both looking ahead"), (60, "They have weight: they trail as you run and swing on as you stop"), (146, "They dip as you jump and float up as you fall"), (190, "They trail as you run and swing on as you stop"),
            (262, "In reach of your own hands they stay where they are"), (301, "Further out, a claw lays the block"), (352, "Walls go up with both claws, by turns"), (432, "They spear only as far as you can build"))
    base.write(args, base.strip(frames, lambda k: [s for a, s in said if a <= k * EVERY][-1], 15), "artifact-the-reassemblers", 4)


# ---------------------------------------------------------------- the jade shader, through the game's own graphics library
JADE = [tuple(c) for c in RAMP["jadey_jade"]]
STONE_RAMP = (JADE[0], JADE[1], (30, 114, 88), JADE[2], JADE[3], JADE[4], JADE[5])


class Bench:
    """Pictures of a target gone to stone: asked for first, rendered all at once, read back."""

    def __init__(self, args):
        self.args, self.dir, self.jobs, self.kept = args, os.path.join(args.work, "stone"), {}, {}
        os.makedirs(self.dir, exist_ok=True)

    def path(self, sprite):
        key = hashlib.md5(sprite.tobytes() + repr(sprite.size).encode()).hexdigest()[:12]
        path = "%s/s_%s.png" % (self.dir, key)
        if not os.path.exists(path):
            sprite.save(path)
        return key, path

    def ask(self, sprite, amount, time, seed=0.3, crack=0.0, flash=0.0, light=255):
        key, src = self.path(sprite)
        name = "%s/%s_%03d_%05d_%03d_%03d_%02d_%d.png" % (self.dir, key, round(amount * 200), round(time * 60), round(crack * 100), round(flash * 100), round(seed * 50), light)
        if name not in self.jobs:
            par = dict(uTime=time, uSeed=seed, uAmount=amount, uCrack=crack, uFlash=flash, uZoom=1, uDown=0, uCalm=0, uFrame="0,0,1,1")
            for k, c in enumerate(STONE_RAMP):
                par["uC%d" % k] = ",".join("%.4f" % (v / 255) for v in c)
            par["uHot"], par["uVein"] = ",".join("%.4f" % (v / 255) for v in (226, 252, 210)), ",".join("%.4f" % (v / 255) for v in (96, 240, 140))
            self.jobs[name] = "\t".join(["Assets/Effects/JadeStone.fxc", "Stone", name, str(sprite.width), str(sprite.height)] + [str(light)] * 3 + ["@0=" + src, "@1=Assets/Effects/PlasmaNoise.png", "blend=alpha", "bg=0,0,0,0"]
                                         + ["%s=%s" % q for q in par.items()])
        return name

    def run(self):
        todo = [j for n, j in self.jobs.items() if not os.path.exists(n)]
        if todo:
            with open(self.dir + "/jobs.txt", "w") as f:
                f.write("\n".join(todo))
            r = subprocess.run([self.args.bench, "quads", self.dir + "/jobs.txt"], capture_output=True, text=True)
            if r.returncode:
                sys.exit(r.stderr[-800:])
            print("rendered", len(todo))

    def get(self, name):
        if name not in self.kept:
            self.kept[name] = Image.open(name).convert("RGBA")
        return self.kept[name]


SD = prev.data("Content/Gems/JadeStoneData.cs")


class Look:
    """JadeLook.Tick."""

    def __init__(self):
        self.amount, self.flash, self.age, self.left = 0.0, 0.0, -1, 0

    def tick(self, share, stone, left=0):
        broke = False
        if stone:
            self.age += 1
            self.left = left
            self.amount = min(1.0, self.amount + 0.12)
            if self.age == 0:
                self.flash = 1.0
        else:
            broke = self.age >= 0
            self.age = -1
            if broke:
                self.amount = share
            self.amount += min(0.035, max(-0.02, min(0.95, share) - self.amount))
        self.flash = max(0.0, self.flash - 0.07)
        return broke

    @property
    def crack(self):
        return 1 - max(0, self.left) / 36 if self.age >= 0 and self.left < 36 else 0.0


def grown(page, bloom, fx, fy, wide, high, age, seed, front, hangs=False):
    """JadeStoneArt.Bloom."""
    if front and hangs:
        return
    if hangs:
        wide, fy = wide * 2 // 3, fy - high * 0.3
    count, most = max(3, min(12, wide // 17 + 1)), max(12, min(SD["BloomHigh"], int(high * 0.5 + 6 if hangs else high * 0.40 + 4 if front else high * 0.80 + 8)))
    for k in range(count):
        if (k & 1 == 0) != front and not hangs:
            continue
        along = k / (count - 1) * 2 - 1
        t = min(1.0, max(0.0, (age - 2 - abs(along) * 5) / 7))
        if t <= 0:
            continue
        t = 1 + 1.7 * (t - 1) ** 3 + 0.7 * (t - 1) ** 2
        kind = ((seed * 7 + k * 3) % 5 + (2 if abs(along) > 0.6 else 0)) % SD["Blooms"]
        up = int(max(0, min(SD["BloomHigh"], round(t * most / 2) * 2)))
        im = bloom.crop((kind * (SD["BloomWide"] + 2), 0, kind * (SD["BloomWide"] + 2) + SD["BloomWide"], up)) if up else None
        if im:
            im = ImageOps.flip(im) if hangs else im
            blit(page, ImageOps.mirror(im) if (seed + k) & 1 == 0 else im, round((fx + along * (wide / 2 + (0 if hangs else 5)) - SD["BloomWide"] / 2) / 2) * 2, round(fy / 2) * 2 + (-2 if hangs else 2 - up))


def seal(page, sheet, x, y, age):
    if 0 <= age < 30:
        f = 0 if age < 2 else 1 if age < 4 else 2 if age < 7 else 3 if age < 12 else 4 if age < 17 else min(5 + (age - 17) // 4, SD["SealFrames"] - 1)
        s = SD["Seal"]
        blit(page, sheet.crop((0, f * (s + 2), s, f * (s + 2) + s)), round((x - s / 2) / 2) * 2, round((y - s / 2) / 2) * 2, 0.95 * (1 if age < 17 else 1 - (age - 17) / 18), True)


class Splinters:
    """JadeStoneArt.Shatter and its pool."""

    def __init__(self, floor):
        self.sheet, self.p, self.rng, self.floor = Image.open("Content/Gems/JadeBits.png").convert("RGBA"), [], random.Random(8), floor

    def burst(self, x, y, w, h):
        for _ in range(max(10, min(40, w * h // 90))):
            px, py = x + self.rng.uniform(0, w), y + self.rng.uniform(0, h)
            a = math.atan2(py - y - h / 2, px - x - w / 2)
            v = self.rng.uniform(1.2, 4.6)
            self.p.append([px, py, math.cos(a) * v, math.sin(a) * v - self.rng.uniform(0.6, 3), 0.0, self.rng.uniform(-0.35, 0.35), self.rng.randrange(34, 62), self.rng.randrange(SD["Bits"])])

    def tick(self):
        for b in self.p:
            b[6] -= 1
            b[3] += 0.28
            b[2] *= 0.985
            if b[3] > 0 and b[1] + b[3] > self.floor - 3:
                b[2], b[3], b[5] = b[2] * 0.5, -b[3] * 0.32, b[5] * 0.5
            else:
                b[0], b[1] = b[0] + b[2], b[1] + b[3]
            b[4] += b[5]
        self.p = [b for b in self.p if b[6] > 0]

    def draw(self, page, ox=0, oy=0):
        s = SD["Bit"]
        for x, y, _, _, turn, _, life, kind in self.p:
            turned(page, self.sheet.crop((kind * (s + 2), 0, kind * (s + 2) + s, s)), (s / 2, s / 2), (x - ox, y - oy), turn, min(1.0, life / 12))


def painted(im, light=1.0):
    """As it was: everything times one green."""
    r, g, b, a = im.split()
    return Image.merge("RGBA", (r.point(lambda v: v * 96 // 255), g.point(lambda v: v * 214 // 255), b.point(lambda v: v * 150 // 255), a))


def curse(args):
    """Four targets under three stacks and what comes of them; over them the same as it was."""
    w, h, floor = 360, 196, 164                                                        # shown twice as large
    bench = Bench(args)

    def cell(name, frames, k):
        im = V(args, name)
        q = im.height // frames
        return im.crop((0, k * q, im.width, k * q + q))
    walkers = [("zombie", [cell("NPC_3", 3, k) for k in (0, 1, 2, 1)], 34, 46, 50), ("eye", [cell("NPC_2", 2, k) for k in (0, 1)], 30, 30, 136), ("armor", [cell("NPC_140", 15, k) for k in range(1, 15)], 20, 44, 220),
               ("player", None, 20, 42, 306)]
    land = last.Land([4] * 60, 12, V(args, "Tiles_2"), V(args, "Tiles_0"))
    ground = land.img.crop((64, 64, 64 + w, 64 + h - floor))
    bloom, stamp = (Image.open("Content/Gems/%s.png" % n).convert("RGBA") for n in ("JadeBloom", "JadeSeal"))
    hits, turns, wakes, total = (30, 74, 118), 118, 118 + 120, 330
    plan = []
    for pas in range(2):                                                               # what is to be rendered; then the pictures
        if pas:
            bench.run()
        looks, splinters, frames = [Look() for _ in walkers], Splinters(floor), []
        for t in range(total):
            for n, (name, pics, nw, nh, x) in enumerate(walkers):
                late = t - n * 5
                stacks = sum(late >= q for q in hits)
                stone = turns <= late < wakes
                if looks[n].tick(0 if late >= turns else stacks / 3, stone, wakes - late):
                    if pas:
                        splinters.burst(x - nw / 2, (floor if name != "eye" else 138) - nh, nw, nh)
            splinters.tick()
            if t % EVERY:
                continue
            page = sky(w, h, ((34, 40, 70), (92, 104, 142))) if pas else None
            if pas:
                page.alpha_composite(ground, (0, floor))
            for n, (name, pics, nw, nh, x) in enumerate(walkers):
                late, look = t - n * 5, looks[n]
                held = max(0, min(late, turns))
                clock = held if turns <= late < wakes else late if late < turns else late - 120
                if name == "player":
                    pic = somebody(args, 0, -1, kit="hallow")
                else:
                    pic = pics[max(0, clock) // (7 if name == "armor" else 9) % len(pics)]
                cx = x - (0 if name == "eye" else 0)
                bottom = floor if name != "eye" else 138
                if look.amount > 0.01 or look.age >= 0:
                    q = bench.ask(pic, look.amount, t / 60, seed=0.21 + n * 0.17, crack=look.crack, flash=look.flash, light=235)
                    pic_ = bench.get(q) if pas else None
                else:
                    pic_ = pic
                if not pas:
                    continue
                if look.age >= 0:
                    grown(page, bloom, cx, bottom, nw if name != "player" else nw + 8, nh, look.age, n + 3, False, name == "eye")
                foot = bottom + (4 if name != "eye" else 0)
                blit(page, pic_, cx - pic_.width / 2, foot - pic_.height)
                if look.age >= 0:
                    grown(page, bloom, cx, bottom, nw if name != "player" else nw + 8, nh, look.age, n + 3, True, name == "eye")
                    seal(page, stamp, cx, bottom - nh / 2, look.age)
                old = painted(pic) if turns <= late < wakes else pic                        # as it was: a small picture over each
                box = Image.new("RGBA", (60, 64), (20, 18, 27, 255))
                box.paste(sky(56, 60, ((34, 40, 70), (92, 104, 142))), (2, 2))
                box.alpha_composite(old, (30 - old.width // 2, 62 - old.height - (10 if name == "eye" else 0)))
                page.paste(box, (int(cx) - 30, 14))
            if pas:
                splinters.draw(page)
                big = page.resize((w * 2, h * 2), Image.NEAREST)
                for _, _, _, _, x in walkers:
                    words(big, x * 2, 8, "Before", CREAM, 14)
                frames.append(big.convert("RGB"))

    def say(k):
        t = k * EVERY - 8
        return "The jade curse" if t < hits[0] else "Every stack climbs higher: stone from the feet up, veins running ahead of it" if t < turns else "The last one stamps the seal: a statue of veined jade, raw stone at its feet" if t < wakes - 36 else \
            "Before it wakes it cracks" if t < wakes else "And the shell flies off in splinters"
    base.write(args, base.strip(frames, say, 15), "combat-jade-curse", 5)


# ---------------------------------------------------------------- the Amber Hammer, either way
WP = "Content/Secrets/WellPreserved/"
AD = prev.data(WP + "AmberArtData.cs")
SL = prev.SL


def hammer(args, form):
    rows = [r for r in trace(args, "hammer_" + form) if r["t"] < 594]
    w, h, floor, seen_ = 880, 400, 318, 720                                                 # drawn wider than it is shown: the camera goes with them (`side`)
    holy = form == "AmberReliquary"
    col = 2 if holy else 1
    file = "AmberReliquary" if holy else "JadefiedHammer"
    whole, bare, glow, thrown, light = (Image.open(WP + file + n + ".png").convert("RGBA") for n in ("", "_Headless", "_Glow", "Amber", "Amber_Glow"))
    aura = Image.open(WP + "AmberReliquary_Aura.png").convert("RGBA")
    m = [ImageOps.mirror(q) for q in (whole, bare, glow)]
    s = prev.Slammer(m[0], prev.look("AmberInLight" if holy else "AmberInJade"), 32, 128, 35, 1, up=(whole.width - 43, 146), copies=(0.4, 0.24, 0.11))
    sheets = {n: Image.open(WP + n + ".png").convert("RGBA") for n in ("AmberSpike", "AmberMeteor", "AmberMeteor_Blast", "AmberShatter", "AmberSkull", "AmberShell", "AmberShard")}
    bloom, stamp = (Image.open("Content/Gems/%s.png" % n).convert("RGBA") for n in ("JadeBloom", "JadeSeal"))
    foe = V(args, "NPC_140")
    tint = (255, 240, 196) if holy else (150, 240, 190)
    dark = ((30, 28, 54), (112, 96, 120)) if holy else ((22, 34, 46), (74, 112, 112))
    x0, y0 = rows[0]["p"][0] + 10 - 230, rows[0]["p"][1] + 42 - floor
    bench = Bench(args)

    def side(t):
        """How far from the left edge the place where they began is shown."""
        ease = lambda a, b: (lambda u: u * u * (3 - 2 * u))(max(0, min(1, (t - a) / (b - a))))                                              # noqa: E731
        return int(120 + 80 * ease(150, 206) - 34 * ease(250, 306)) // 2 * 2

    def cut(name, x, y, wide, high):
        return sheets[name].crop((x, y, x + wide, y + high))

    for pas in range(2):
        if pas:
            bench.run()
        who, g, pops, specks, splinters = prev.Fighter(args), prev.Ground(args, w, h, floor), Pops(), Specks(4), Splinters(floor)
        frames, before, shake, seen, looks, lastn, walk = [], 0.0, 0, set(), {}, [], 0.0
        for r in rows:
            t = r["t"]
            anim, most, alt, charge, away, ix, iy, rot = r["use"]
            away = any(q[0] == "AmberHammerAmber" for q in r["q"])                          # as the game knows it by the time it draws
            closed, wrath = r["s"]
            x, feet = r["p"][0] + 10 - x0, r["p"][1] + 42 - y0
            walk += abs(r["p"][3])
            done = 1 - anim / most if anim > 0 else 1.0
            slams_ = anim > 0 and alt != 2
            if slams_ and before < SL["ImpactAt"] <= done:
                g.strike(s.lk, s.head(x, feet, s.ground, 127)[0], 0.8 + 0.9 * charge)
                shake = 12
            before = done if slams_ else 0.0
            for q in r["q"]:
                if q[0] == "AmberMeteor" and int(q[6]) == 33 and ("m", q[10], q[3]) not in seen:
                    seen.add(("m", q[10], q[3]))
                    g.strike(s.lk, q[3] - x0, 1.9)
                    shake = 20
                if q[0] == "AmberShatter" and int(q[6]) <= 1:
                    shake = max(shake, 8)
            if wrath == 0 and "w" not in seen:
                seen.add("w")
                shake = 18
                for _ in range(40):
                    a = specks.rng.uniform(0, math.tau)
                    specks.add(x, feet - 24, math.cos(a) * 6, math.sin(a) * 6 - 1, 34, tint, 0.18, 4)
            for n in r["n"]:
                if n[6] > 0:
                    pops.add(n[2] + n[4] / 2 - x0 + specks.rng.uniform(-14, 14), n[3] - 10 - y0, n[6], CREAM if holy else HURT)
                look = looks.setdefault(n[0], Look())
                left = getattr(look, "wait", 0)
                look.wait = 120 if n[7] == 9 and look.age < 0 else max(0, left - 1)
                if look.tick(0 if n[7] == 9 else n[7] / 3, n[7] == 9, look.wait) and pas:
                    splinters.burst(n[2] - x0, n[3] - y0, n[4], n[5])
            alive = {n[0] for n in r["n"]}
            for n in lastn:
                if n[0] not in alive:
                    if looks[n[0]].age >= 0:
                        splinters.burst(n[2] - x0, n[3] - y0, n[4], n[5])
                        looks[n[0]] = Look()
                    else:
                        for _ in range(24):
                            a = specks.rng.uniform(0, math.tau)
                            specks.add(n[2] + 9 - x0, n[3] + 20 - y0, math.cos(a) * 4, math.sin(a) * 4 - 2, 36, (70, 52, 110), 0.18, 4)
            lastn = r["n"]
            pops.tick()
            specks.tick()
            splinters.tick()
            g.tick()
            shake = max(0, shake - 1)
            if t % EVERY:
                continue
            page = sky(w, h, dark)
            g.draw(page)
            for q in r["q"]:
                name, cx, cy, a0, a1, a2, clock, turn, low, vx, _ = q
                if name == "AmberSpike":
                    c = int(clock) - 1 - int(a0)
                    if c < 0:
                        continue
                    u = 1.12 * math.sin(math.pi / 2 * (c + 1) / 5) if c < 5 else 1.12 - 0.12 * (c - 5) / 4 if c < 9 else 1 if c < 23 else 1 - (c - 23) / 8
                    k, up = abs(int(a1)), int(max(0, min(64, round(min(1, u) * 32) * 2)))
                    if up:
                        im = cut(name, col * 42, (k * 7 + 1) % 4 * 66, 40, up)
                        im = ImageOps.mirror(im) if k % 2 == 0 else im
                        blit(page, im, cx - x0 - 20, low - y0 + 2 - up)
                        if holy or c < 8:
                            blit(page, im, cx - x0 - 20, low - y0 + 2 - up, 0.55 * max(0, 1 - c / 8) + (0.22 if holy else 0), True)
            for n in r["n"]:
                who_, kind, nx, ny, nw, nh, lost, jade, life = n
                look = looks[who_]
                f = foe.crop((0, (1 + t // 7 % 14) * 56, foe.width, (2 + t // 7 % 14) * 56)) if jade != 9 else foe.crop((0, 3 * 56, foe.width, 4 * 56))
                bx, by = nx + nw / 2 - x0, ny + nh - y0
                if look.amount > 0.01 or look.age >= 0:
                    q = bench.ask(f, look.amount, t / 60, seed=0.2 + who_ % 7 * 0.11, crack=look.crack, flash=look.flash, light=215)
                    f = bench.get(q) if pas else f
                if look.age >= 0 and pas:
                    grown(page, bloom, bx, by, nw, nh, look.age, who_, False)
                blit(page, f, bx - f.width / 2, by - 56 + 4)
                if look.age >= 0 and pas:
                    grown(page, bloom, bx, by, nw, nh, look.age, who_, True)
                    seal(page, stamp, bx, by - nh / 2, look.age)
            if not pas:
                continue

            def shards(front):
                if wrath < 0:
                    return
                left = max(0, min(5, math.ceil((600 - wrath) * 5 / 600)))
                for k in range(left):
                    a = wrath * 0.055 + k * math.tau / 5
                    if (math.sin(a) >= 0) != front:
                        continue
                    o = min(1, wrath / 14)
                    px, py = x + math.cos(a) * 34 * o, feet - 21 + (math.sin(a) * 9 - 2 + math.sin(wrath * 0.08 + k * 1.9) * 3) * o
                    im = cut("AmberShard", col * 22, k % 4 * 22, 20, 20)
                    blit(page, im, round((px - 10) / 2) * 2, round((py - 10) / 2) * 2)
                    blit(page, im, round((px - 10) / 2) * 2, round((py - 10) / 2) * 2, 0.25 + 0.2 * math.sin(wrath * 0.2 + k), True)
            shards(False)
            if anim > 0:                                                                   # the wielder: as SlamTrailLayer and AmberHammerLayer draw them
                a = rot - math.pi / 4
                who.draw_under(page, x, feet, 17 if slams_ and 0.06 < done < 0.72 else 0)
                if slams_:
                    s.crescent(page, x, feet, done)
                    if SL["HangEnd"] <= done < SL["ImpactAt"] + 0.05:
                        for k in (2, 1, 0):
                            then = done - (k + 1) / most
                            if then >= SL["HangEnd"]:
                                s.weapon(page, x, feet, prev.slam_angle(then, s.ground), s.copies[k])
                at = (ix - x0, iy - y0)
                if holy and not away:
                    f = int(t / 5) % AD["AuraFrames"]
                    q = ImageOps.mirror(aura.crop((0, f * (AD["AuraHigh"] + 2), AD["AuraWide"], f * (AD["AuraHigh"] + 2) + AD["AuraHigh"])))
                    turned(page, q, (AD["AuraWide"] - (43 + AD["AuraPad"]), 146 + AD["AuraPad"]), at, a + math.pi / 2, 0.42 + 0.38 * charge, True)
                turned(page, m[1] if away else m[0], s.up, at, a + math.pi / 2)
                if not away:
                    turned(page, m[2], s.up, at, a + math.pi / 2, 0.3 + 0.7 * charge, True)
                who.draw_arm(page, x, feet, a)
            else:
                moving = abs(r["p"][3]) > 0.1 and closed < 0
                who.draw_under(page, x, feet, 6 + int(walk / 11) % 14 if moving else 0)
                who.draw_arm(page, x, feet, math.pi / 2)
            for q in r["q"]:
                name, cx, cy, a0, a1, a2, clock, turn, low, vx, _ = q
                fx, fy = cx - x0, cy - y0
                if name == "AmberHammerAmber":
                    if int(a2) & 1:
                        im = cut("AmberSkull", 0, col * 38, 52, 36)
                        im = ImageOps.mirror(im) if vx > 0 else im
                        if a0 == 2:
                            glow_ = Image.composite(Image.new("RGBA", im.size, tint + (255,)), Image.new("RGBA", im.size, (0, 0, 0, 0)), im.getchannel("A"))
                            for i, j in ((4, 0), (-4, 0), (0, 4), (0, -4)):
                                turned(page, glow_, (26, 18), (fx + i, fy + j), turn, 0.30 + 0.16 * math.sin(a1 * 0.35), True)
                        turned(page, im, (26, 18), (fx, fy), turn)
                    else:
                        mid = (thrown.width / 2, thrown.height / 2)
                        if holy:
                            f = int(t / 5) % AD["AuraFrames"]
                            turned(page, aura.crop((0, f * (AD["AuraHigh"] + 2), AD["AuraWide"], f * (AD["AuraHigh"] + 2) + AD["AuraHigh"])), (mid[0] + AD["SlabX"] + AD["AuraPad"], mid[1] + AD["AuraPad"]), (fx, fy), turn, 0.55, True)
                        turned(page, thrown, mid, (fx, fy), turn)
                        turned(page, light, mid, (fx, fy), turn, 0.7, True)
                elif name == "AmberShatter":
                    f, z = min((int(clock) - 1) // 3, AD["ShatterFrames"] - 1), AD["Shatter"]
                    im = cut(name, col * (z + 2), max(0, f) * (z + 2), z, z)
                    blit(page, im, round(fx / 2) * 2 - z / 2, round(fy / 2) * 2 - z / 2)
                    if holy:
                        blit(page, im, round(fx / 2) * 2 - z / 2, round(fy / 2) * 2 - z / 2, 0.5, True)
                elif name == "AmberMeteor":
                    c = int(clock) - 1
                    if c < 32:
                        k = c // 3 % AD["MeteorFrames"]
                        im = cut(name, (col * 2 + k // AD["MeteorRows"]) * (AD["MeteorWide"] + 2), k % AD["MeteorRows"] * (AD["MeteorHigh"] + 2), AD["MeteorWide"], AD["MeteorHigh"])
                        blit(page, im, fx - AD["MeteorX"], fy - AD["MeteorY"])
                    else:
                        f, z = min((c - 32) // 4, AD["BlastFrames"] - 1), AD["Blast"]
                        low_ = abs(a1 - y0 - floor) < 3
                        im = cut("AmberMeteor_Blast", (col * 2 + f // AD["BlastRows"]) * (z + 2), f % AD["BlastRows"] * (z + 2), z, z // 2 + 6 if low_ else z)
                        blit(page, im, round((a0 - x0) / 2) * 2 - z / 2, round((a1 - y0) / 2) * 2 - z / 2)
                        if holy:
                            blit(page, im, round((a0 - x0) / 2) * 2 - z / 2, round((a1 - y0) / 2) * 2 - z / 2, 0.14, True)
            splinters.draw(page)
            shards(True)
            if closed >= 0:
                f = closed // 2 if closed < 10 else 7 if closed >= 52 else 6 if closed >= 44 else 5
                for part, alpha, add in ((1, 0.44, False), (1, 0.26 if holy else 0.14, True), (0, 1.0, False)):
                    im = cut("AmberShell", ((0 if holy else 2) + part) * (AD["ShellWide"] + 2), f * (AD["ShellHigh"] + 2), AD["ShellWide"], AD["ShellHigh"])
                    blit(page, im, round(x) - AD["ShellWide"] / 2, round(feet) + 2 - AD["ShellHigh"], alpha, add)
            elif 0 <= wrath < 24:
                z = AD["Shatter"]
                blit(page, cut("AmberShatter", col * (z + 2), min(wrath * 8 // 24, 7) * (z + 2), z, z), round(x) - z / 2, round(feet) - 21 - z / 2)
            for q in specks.p:
                px, py, c, size = int(q[0]) // 2 * 2, int(q[1]) // 2 * 2, q[6], q[8]
                if 0 <= px < w - size and 0 <= py < h - size:
                    page.paste(tuple(c) + (255,), (px, py, px + size, py + size))
            pops.draw(page)
            if shake:
                dy = round(math.cos(t * 2.1) * shake * 0.35)
                moved = Image.new("RGBA", page.size, dark[0] + (255,))
                moved.paste(page, (0, dy))
                page = moved
            frames.append((t, page.crop((230 - side(t), 0, 230 - side(t) + seen_, h)).convert("RGB")))
    shell = next((r["t"] for r in rows if r["s"][0] >= 0), 999)
    broke = next((r["t"] for r in rows if r["s"][1] >= 0), 999)
    caught = next((a["t"] for a, b in zip(rows[1:], rows) if any(q[0] == "AmberHammerAmber" for q in b["q"]) and not any(q[0] == "AmberHammerAmber" for q in a["q"])), 60)
    told = ((0, "Amber Reliquary: a faint holy light round the stone" if holy else "Jadefied: the amber turned to jade"), (22, "Thrown, it shatters in a burst of holy light; catch the skull" if holy else "Thrown, it shatters and lays the jade curse; catch the skull"),
            (caught, "Caught: the next slam is charged. Spikes run out, a meteor falls on somebody far off"), (shell - 4, "Preserved: into the amber, still sliding"), (broke, "A blow breaks it: for 10 seconds every attack is a charged one"))
    base.write(args, base.strip([q[1] for q in frames], lambda k: [q for a, q in told if a <= frames[k][0]][-1], 15), "artifact-amber-reliquary" if holy else "artifact-jadefied-hammer", 6)


# ---------------------------------------------------------------- slams on a crowd
def crowd(args):
    """Six zombies under each of the four weapons, before and now: who stands where the weapon lands (its haft to its head's far edge), and what each of them is told."""
    w, h, floor, cycle, begin = 236, 182, 142, 84, 10
    glint, who, foe = Image.open("Assets/Effects/SlamGlint.png").convert("RGBA"), prev.Fighter(args), V(args, "NPC_3")
    high = foe.height // 3
    set_, damage = prev.slammers()[:4], (34, 60, 61, 56)                                      # the Macuahuitl's first blow on each is twice its 30
    fields, pops, frames = [prev.Ground(args, w, h, floor) for _ in range(8)], [Pops() for _ in range(8)], []
    away = [[0.0] * 6 for _ in range(8)]
    for t in range(cycle * 3):
        u = t % cycle
        page = Image.new("RGBA", (w * 4 + 12, h * 2 + 4), (18, 16, 26, 255))
        for n in range(8):
            now, k = n >= 4, n % 4
            name, use, s = set_[k]
            x, g = 56, fields[n]
            done = min(1.0, max(0.0, (u - begin) / use))
            if u == 0:
                away[n] = [0.0] * 6
            spots = [x + 34 + 13 * i for i in range(6)]
            far = s.head(x, floor, s.ground)[0] + s.radius * s.scale * 0.6
            if (u - 1 - begin) / use < SL["ImpactAt"] <= (u - begin) / use:
                g.strike(s.lk, s.head(x, floor, s.ground)[0], 1.0)
                struck = [i for i, q in enumerate(spots) if q - 9 < far]
                for j, i in enumerate(struck if now else struck[:1]):
                    pops[n].add(spots[i] + (i % 2) * 4 - 2, floor - 62 - 13 * (j % 3), damage[k], HURT, 14)
                    away[n][i] = 0.01
            pops[n].tick()
            g.tick()
            cell = sky(w, h, prev.NIGHT if now else prev.SKY)
            g.draw(cell)
            for i, q in enumerate(spots):
                since = away[n][i]
                if since > 0:
                    away[n][i] = since = since + 1
                back = 26 * (1 - math.exp(-since / 9)) if since > 0 else 0
                hop = max(0, 15 * math.sin(math.pi * min(1, since / 16))) if since > 0 else 0
                f = foe.crop((0, (2 if since > 0 and since < 18 else (t // 8 + i) % 2) * high, foe.width, ((2 if since > 0 and since < 18 else (t // 8 + i) % 2) + 1) * high))
                blit(cell, f, q + back - f.width / 2, floor - high + 4 - hop)
            s.draw(cell, who, x, floor, done if u >= begin else 0.0, 1 / use, glint) if u >= begin and done < 1 else s.draw(cell, who, x, floor, 1.0, 1 / use, None)
            pops[n].draw(cell)
            words(cell, w / 2, 6, name if not now else "", CREAM, 14)
            words(cell, w - 44, h - 22, "now" if now else "before", CREAM, 14)
            page.paste(cell, (k * (w + 4), (h + 4) if now else 0))
        if t % 2 == 0:
            frames.append(page.convert("RGB"))
    base.write(args, frames, "combat-slams-on-a-crowd", 6, 2, 160)


# ---------------------------------------------------------------- the Amber Hammer's chain on a sheet
# measured with tools/server-test --only batch93, COGTEST_PART=amber (docs/balance/artifacts.csv), damage a second at one boss: the slam held to its full charge, from the least of the runs to the most; and with
# the skull: thrown, caught, and the slam that charges. Beside the stage's own melee weapon
MIGHT, SIGHT, FRIGHT, SOUL, JADE = 548, 549, 547, "Content/Bosses/LethalLearningMechanism/Items/SoulOfInsight", "Content/Gems/Items/Jade"
# (as of 0.94.0: the last step's spikes; from then on whole rounds of four slams are timed)
STEPS = (("", "T5", "Breaker Blade", 117.7, (136, 136), None, (0, 0), ()), ("QuickSet", "T5", "Breaker Blade", 117.7, (169, 169), None, (0, 1), ((10, 999), (15, 3380))),
         ("CaughtInAmber", "T5", "Breaker Blade", 117.7, (200, 200), None, (0, 2), ((15, 999), (1, 3783))), ("FullCircle", "T6", "Excalibur", 246.4, (261, 261), (364, 374), (0, 3), ((20, 999), (5, MIGHT))),
         ("ExtinctionEvent", "T6", "True Night's Edge", 349.6, (400, 402), (490, 518), (0, 4), ((20, 999), (1, MIGHT), (1, SIGHT), (1, FRIGHT), (1, SOUL))),
         ("Jadefied", "T7", "Terra Blade", 603.8, (723, 725), (996, 1014), (-1, 5), ((25, 999), (15, JADE), (10, 1508), "2 points")),
         ("AmberReliquary", "T7", "Terra Blade", 603.8, (719, 754), (971, 1050), (1, 5), ((25, 999), (10, 1508), "2 points")),
         ("Preserved", "T9", "Daybreak", 1864.7, (1895, 2025), (2538, 2790), (0, 6), ((40, 999), (20, 3458), "3 points")))
NAMES = {"BuffName.Frostburn": "Frostburn", "BuffName.OnFire3": "Hellfire", "BuffName.ShadowFlame": "Shadowflame", "BuffName.CursedInferno": "Cursed Inferno", "BuffName.Ichor": "Ichor", "BuffName.Venom": "Acid Venom",
         "BuffName.StardustMinionBleed": "Celled", "BuffName.Daybreak": "Daybroken", "Mods.Cogpunk.Buffs.JadeCurse.DisplayName": "Jade Curse"}                # what the game puts in their place
FRAMES = {75: 8}                                                                            # items that are a strip of pictures (a soul's four are told by their shape)


def chain(args):
    """The Amber Hammer's."""
    tree(args, "The Amber Hammer's chain", STEPS, ("Damage a second, against the vanilla weapon of each stage", "slams held to the full", "with the skull caught"),
         lambda name: Image.open("Content/Secrets/WellPreserved/%s.png" % ("Node_" + name if name else "AmberHammer")).convert("RGBA"),
         ("Amber Hammer", "As it falls out of the Ancient Amber: hold to charge the slam up to 400%, right click to throw its amber"), "research-amber-hammer-chain")


def tree(args, named, steps, heads, icon, bare, file, sides=((93, 201, 140), (255, 246, 200)), worth=False, marks=((0, "same"), (0.4, "+40%"), (0.8, "+80%, the most"))):
    """A chain of artifact nodes: what each asks for (their own texts), and what each step is measured at against its stage. `worth`: the numbers are what a piece of armor adds, in %. `marks`: the scale, how far over the stage's own thing."""
    text = open("Localization/en-US_Mods.Cogpunk.hjson", encoding="utf-8-sig").read().replace("\r\n", "\n")
    text = text[text.index("\t\t%s: {" % steps[1][0]):]
    top, w, row, x0, x1, second = 100, 1248, 104, 846, 1196, 188
    page = Image.new("RGBA", (w, top + len(steps) * row + 4), (30, 27, 42, 255))
    d = ImageDraw.Draw(page)
    fonts = {n: ImageFont.truetype("C:/Windows/Fonts/%s.ttf" % f, n) for n, f in ((20, "georgiab"), (17, "georgiab"), (14, "segoeui"), (13, "segoeui"))}
    quiet, plain, gold, held_, best_ = (176, 168, 196), (214, 206, 226), (255, 214, 130), (196, 128, 52), (255, 206, 96)
    d.text((40, 16), named, gold, fonts[20])
    least, most = min([-0.10] + [q[4][0] / q[3] - 1 for q in steps if q[3] and q[4]]), marks[-1][0]
    share = lambda v: x0 + (x1 - x0) * (min(most, max(least, v)) - least) / (most - least)                                                      # noqa: E731
    # one scale for all of them: how much more it does than the vanilla thing of the stage its materials come from
    d.text((x0, 14), heads[0], plain, fonts[14])
    for k, (colour, said) in enumerate(((held_, heads[1]), (best_, heads[2]))):
        if not said:
            continue                                                                      # one number only
        d.rounded_rectangle((x0 + k * second, 42, x0 + k * second + 12, 49), 3, colour)
        d.text((x0 + k * second + 18, 37), said, quiet, fonts[13])
    for v, said in marks:
        d.text((share(v), top - 32), said, quiet, fonts[13], anchor="ma" if v < most else "ra")
    spot = {step[0]: (92 + step[6][0] * 44, top + n * row + 32) for n, step in enumerate(steps)}
    for a in steps:
        for b in steps:
            if b[6][1] == a[6][1] + 1:
                d.line((spot[a[0]], spot[b[0]]), (214, 160, 66), 3)
    for name, tier, theirs, low, held, best, at, cost in steps:
        x, y = spot[name]
        d.rectangle((x - 26, y - 26, x + 25, y + 25), (52, 44, 66), (214, 160, 66) if at[0] == 0 else sides[0] if at[0] < 0 else sides[1], 2)
        im = icon(name)
        im = im.resize((44, 44), Image.NEAREST) if name else im.resize((max(1, im.width * 44 // max(im.size)), max(1, im.height * 44 // max(im.size))), Image.NEAREST)
        page.alpha_composite(im, (x - im.width // 2, y - im.height // 2))
        if name:
            m = re.search(r"%s: \{\n\t*DisplayName: (.*?)\n\t*Description: \"(.*?)\"\n" % name, text)
            title, what = m.group(1), re.sub(r"\{\$([\w.]+)\}", lambda q: NAMES.get(q.group(1), q.group(1)), m.group(2))
        else:
            title, what = bare
        d.text((178, y - 36), title, (255, 236, 196), fonts[17])
        cx = 178 + d.textlength(title, fonts[17]) + 18
        for c in cost:
            if isinstance(c, str):
                d.text((cx, y - 33), c, (150, 214, 255), fonts[14])
                continue
            d.text((cx, y - 33), str(c[0]), plain, fonts[14])
            cx += d.textlength(str(c[0]), fonts[14]) + 3
            it = Image.open(c[1] + ".png").convert("RGBA") if isinstance(c[1], str) else V(args, "Item_%d" % c[1])
            if it.height >= 3 * it.width:                                                       # a soul: its first picture of four
                it = it.crop((0, 0, it.width, it.height // FRAMES.get(c[1], 4)))
            k = min(1, 22 / max(it.size))
            it = it.resize((max(1, round(it.width * k)), max(1, round(it.height * k))), Image.NEAREST if k == 1 else Image.BOX)
            page.alpha_composite(it, (int(cx), int(y - 23 - it.height / 2)))
            cx += it.width + 12
        line, ly = "", y - 12
        for word in what.split(" "):
            if d.textlength(line + word, fonts[13]) > 632:
                d.text((178, ly), line, (190, 184, 206), fonts[13])
                line, ly = "", ly + 16
            line += word + " "
        d.text((178, ly), line, (190, 184, 206), fonts[13])
        by = y - 1
        d.line((x0, by, x1, by), (62, 55, 80), 1)
        for v, _ in marks:
            d.line((share(v), by - 8, share(v), by + 8), (62, 55, 80) if v == 0.4 else (150, 142, 174), 1)
        for (lo, hi), colour in ((held, held_),) + (((best, best_),) if best else ()):
            a, b = share(lo / low - 1), share(hi / low - 1)
            if b - a < 8:
                a, b = (a + b) / 2 - 4, (a + b) / 2 + 4
            d.rounded_rectangle((a, by - 4, b, by + 4), 4, colour, (30, 27, 42), 0)
        said = (lambda v: "+%d%%" % round(v)) if worth else (lambda v: format(round(v), ","))                                                            # noqa: E731
        both = lambda pair: said(pair[0]) if pair[0] == pair[1] else ("+%d to %d%%" % tuple(round(v) for v in pair) if worth else "%s to %s" % (said(pair[0]), said(pair[1])))         # noqa: E731
        part = lambda pair: "%+d%%" % round((pair[0] / low - 1) * 100) if pair[0] == pair[1] else ("%+d to %d%%" if worth else "%+d to %+d%%") % tuple(round((v / low - 1) * 100) for v in pair)      # noqa: E731
        d.text((x0, by - 30), "%s  %s: %s" % (tier, theirs, said(low)), quiet, fonts[13])
        for k, (pair, colour) in enumerate(((held, held_), (best, best_))):
            if pair:
                d.rounded_rectangle((x0 + k * second, by + 18, x0 + k * second + 12, by + 25), 3, colour)
                d.text((x0 + k * second + 18, by + 12), "%s (%s)" % (both(pair), part(pair)), plain, fonts[13])
    page.convert("RGB").save("%s/%s_%s.png" % (args.out, base.DATE, file))


PARTS = {"behemoth": behemoth, "arms": arms, "curse": curse, "jadefied": lambda a: hammer(a, "Jadefied"), "reliquary": lambda a: hammer(a, "AmberReliquary"), "crowd": crowd, "chain": chain}

if __name__ == "__main__":
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--vanilla", required=True)
    ap_.add_argument("--trace", action="append", default=[])
    ap_.add_argument("--only", default=",".join(PARTS))
    ap_.add_argument("--before", help="where the behemoth's sheet as it was until 0.92.0 is (JadeBehemoth.png)")
    ap_.add_argument("--bench", help="tools/fx-bench's program")
    ap_.add_argument("--work", default=".")
    ap_.add_argument("--out", default="docs/media")
    ap_.add_argument("--contacts")
    a = ap_.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for part in a.only.split(","):
        PARTS[part](a)
