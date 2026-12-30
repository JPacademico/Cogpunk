"""0.97.0's previews (D5): the whips' new motion, the spikes they leave, the slim Lockjaw and its phantom frames, the Rhino Helmet's rules and skills, its chain, the Junkyard Chest. Run from the repo root:

    python -P tools/sim/update_0_97_0_sim.py --vanilla DIR --trace DIR [--only all,early,chimera,lance,clash,kabuto,juggernaut,nodes,chest] [--out DIR]

--vanilla: vanilla's textures as PNG (tools/fx-bench, mode xnb). --trace: where tools/server-test left its recordings (--only batch97, part film): where everybody and every projectile was, tick by tick; what is drawn
here is the mod's own sheets, as its PreDraws and layers draw them. The whips' phantom frames and trails need moments between two recordings: `lay` is LashMotion.cs line by line, and `Lash` stops if it is ever more than
a pixel off a recorded shape. nodes and chest are pictures.
Left out: sound, the world's light.
"""
import argparse
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../art/bosses/trashtr0m"))
import armor_preview as ap  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as base  # noqa: E402
import update_0_92_0_sim as prev  # noqa: E402
import update_0_93_0_sim as was  # noqa: E402
from terrain import load_frames, render  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402
from update_0_91_0_sim import Pops, Specks  # noqa: E402
from update_0_95_0_sim import Light, beam  # noqa: E402

EVERY = 3
base.DATE = "2026-12-30"
CREAM, GOLD = (244, 232, 200), (255, 214, 110)
V, blit, turned, trace = prev.V, prev.blit, prev.turned, prev.trace
SOUL, HELM = "Content/SoulWeapons/", "Content/Bosses/Bezorro/Items/"


def art(path):
    return Image.open(path + ".png").convert("RGBA")


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def tint(im, colour, k=1.0):
    r, g, b, a = im.split()
    return Image.merge("RGBA", [q.point(lambda v, c=c: int(v * c * k / 255)) for q, c in zip((r, g, b), colour)] + [a])


class Stage:
    """A strip of grass, whoever stands on it, damage numbers and sparks."""

    def __init__(self, args, what, w=780, h=400, left=140):
        self.args, self.rows, self.w, self.h, self.floor = args, trace(args, "97_" + what), w, h, h - 64
        p = self.rows[0]["p"]
        self.x0, self.y0 = p[0] + 10 - left, p[1] + 42 - self.floor
        self.back = prev.sky(w, h, ((34, 40, 84), (112, 104, 150)))
        d, rng = ImageDraw.Draw(self.back), random.Random(3)
        for _ in range(60):
            x, y = rng.randrange(w) // 2 * 2, rng.randrange(h - 150) // 2 * 2
            d.rectangle((x, y, x + 1, y + 1), fill=rng.choice(((150, 150, 200, 255), (200, 200, 230, 255), (110, 110, 170, 255))))
        self.ground, self.light, self.pops, self.specks, self.frames, self.told = prev.Ground(args, w, h, self.floor), Light(), Pops(), Specks(4), [], []
        self.sheets = {n: (V(args, "NPC_%d" % n), k) for n, k in ((140, 15), (104, 15), (75, 4), (21, 15), (3, 3))}
        self.ray, self.star, self.spike = V(args, "Projectile_100"), art("Content/Mechanist/Parry/ParryStar"), art("Content/Desert/Weapons/CaktiSpike")
        self.hurt, self.old, self.first, self.walk, self.shake = {}, {}, {}, 0.0, 0

    def at(self, x, y):
        return x - self.x0, y - self.y0

    def tick(self, r):
        for n in r["n"]:
            self.hurt[n[0]] = self.hurt.get(n[0], 0) + n[6]
            if self.hurt[n[0]] and ((r["t"] + n[0] * 5) % 16 == 0 or n[6] > 60):
                x, y = self.at(n[2] + n[4] / 2, n[3] - 8)
                self.pops.add(x + self.specks.rng.uniform(-8, 8), y, self.hurt.pop(n[0]), CREAM)
        now = {(q[0], q[1]) for q in r["q"]}
        for q in r["q"]:
            key = (q[0], q[1])
            self.first.setdefault(key, (r["t"], q[2] - self.x0, q[3] - self.y0))
            self.old.setdefault(key, []).insert(0, (q[2] - self.x0, q[3] - self.y0, q[6]))
            del self.old[key][12:]
        for key in [k for k in self.old if k not in now]:
            self.first.pop(key, None)
            self.gone(key, *self.old.pop(key)[0][:2])
        self.pops.tick()
        self.specks.tick()
        self.ground.tick()
        self.shake = max(0, self.shake - 1)

    def gone(self, key, x, y):
        colour = {"DeathLaser": (255, 90, 60), "BouncedShot": GOLD, "WhipNeedle": (112, 164, 58)}.get(key[0])
        for _ in range(7 if colour else 0):
            self.specks.add(x, y, self.specks.rng.uniform(-3, 3), self.specks.rng.uniform(-3, 3), 18, colour, 0.08, 2)

    def page(self):
        page = self.back.copy()
        self.ground.draw(page)
        return page

    def foes(self, page, r):
        t = r["t"]
        for who, kind, nx, ny, nw, nh, lost in r["n"]:
            cx, by, (sheet, n) = nx + nw / 2 - self.x0, ny + nh - self.y0, self.sheets[kind]
            high = sheet.height // n
            if kind == 75:
                self.light(page, cx, by - nh / 2, (90, 80, 50), 0.6, 60)
                blit(page, sheet.crop((0, (t // 5 + who) % 4 * high, sheet.width, ((t // 5 + who) % 4 + 1) * high)), cx - sheet.width / 2, by - nh / 2 - high / 2)
                continue
            k = min(n - 1, 1 + who % 3)
            blit(page, sheet.crop((0, k * high, sheet.width, (k + 1) * high)), cx - sheet.width / 2, by - high + 4)

    def needles(self, page, r):
        """WhipNeedle: stuck in somebody, or flung out of them (the Cak-ti's spike by its heading)."""
        for q in r["q"]:
            if q[0] == "WhipNeedle":
                x, y = self.at(q[2], q[3])
                k = max(0, min(15, int(q[9])))
                blit(page, self.spike.crop((0, k * 20, 18, k * 20 + 18)), x - 9, y - 9)

    def shots(self, page, r):
        """What is shot at them, and what they bounced (BouncedShot's PreDraw)."""
        for q in r["q"]:
            if q[0] not in ("DeathLaser", "BouncedShot"):
                continue
            x, y = self.at(q[2], q[3])
            if q[0] == "BouncedShot":
                for i, (ox, oy, _) in reversed(list(enumerate(self.old.get((q[0], q[1]), [])[:9]))):
                    p = 1 - (i + 1) / 10
                    self.light(page, ox, oy, (255, 190, 70), 0.42 * p, 14 + 26 * p)
                self.light(page, x, y, (255, 190, 70), 0.75, 58)
                age, fx, fy = self.first[(q[0], q[1])]
                k = (r["t"] - age) * 6 // 18
                if k < 6:
                    blit(page, self.star.crop((k * 82, 0, k * 82 + 80, 80)), fx - 40, fy - 40)
            turned(page, self.ray, (self.ray.width / 2, self.ray.height / 2), (x, y), math.atan2(q[5], q[4]) + math.pi / 2, 0.95)

    def done(self, page, t):
        self.specks.draw(page)
        self.pops.draw(page)
        if self.shake:
            moved = Image.new("RGBA", page.size, (34, 40, 84, 255))
            moved.paste(page, (0, round(math.cos(t * 2.1) * self.shake * 0.3)))
            page = moved
        self.frames.append(page.convert("RGB"))
        self.told.append(t)

    def strip(self, lines):
        return base.strip(self.frames, lambda k: [q for a, q in lines if a <= self.told[k]][-1], 15)

    def write(self, lines, name, slack=6):
        base.write(self.args, self.strip(lines), name, slack)


# ---- the whips (LashMotion, LashProjectile, LashRibbon) -----------------------------------------------------------------------------------------------------------------------------------------
CRACK, FAR = 0.60, 0.9147


def pose(t):
    if t < CRACK:
        u = t / CRACK
        return (mix(0.24, 1, smooth(0, 0.72, u)), mix(-2.5, 0, smooth(0, 0.62, u)), 0.80 * max(0.0, min(1.0, (u - 0.5) / 0.5)) ** 1.25, mix(math.tau, 1.75, smooth(0.52, 1, u)), -0.42 * smooth(0.62, 1, u), smooth(0.60, 0.95, u))
    v = (t - CRACK) / (1 - CRACK)
    return mix(1, 0.12, v ** 1.35), 0.0, mix(0.80, 0.55, smooth(0, 0.5, v)), mix(1.75, -0.75, smooth(0, 0.32, v)), mix(-0.42, -2.7, smooth(0, 0.75, v)), 1 - smooth(0, 0.45, v)


def lay(hand, aim, over, reach, t, parts=32):
    long, spin, straight, turn, lift, level = pose(max(0.0, min(1.0, t)))
    step, x, y, laid, lean, most = reach / FAR * long / parts, 0.0, 0.0, (1.0, 0.0), min(1.0, straight * 1.6), max(0.35, straight)
    pts = [(0.0, 0.0)]
    for k in range(parts):
        s = (k + 0.5) / parts
        bend = max(0.0, (s - straight) / (1 - straight))
        a = spin + lift * (1 - smooth(0, 0.62, s)) - turn * mix(bend, bend * bend * (3 - 2 * bend), lean)
        x, y = x + math.cos(a) * step, y + math.sin(a) * step
        pts.append((x, y))
        if s <= most:
            laid = (x, y)
    r = -math.atan2(laid[1], laid[0]) * level if level > 0 else 0.0
    c, n = math.cos(r), math.sin(r)
    ahead = (math.cos(aim), math.sin(aim))
    down = (-ahead[1], ahead[0]) if over >= 0 else (ahead[1], -ahead[0])
    return [(hand[0] + ahead[0] * (px * c - py * n) + down[0] * (px * n + py * c), hand[1] + ahead[1] * (px * c - py * n) + down[1] * (px * n + py * c)) for px, py in pts]


class Run:
    """LashRibbon's line: how far along it anything is."""

    def __init__(self, pts):
        self.pts, self.run = pts, [0.0]
        for a, b in zip(pts, pts[1:]):
            self.run.append(self.run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.way, now = [], 0.0
        for k in range(len(pts)):
            a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
            if (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 > 0.001:
                now = math.atan2(b[1] - a[1], b[0] - a[0])
            self.way.append(now)

    def at(self, e):
        k = 0
        while k < len(self.pts) - 2 and self.run[k + 1] < e:
            k += 1
        p = max(0.0, min(1.0, (e - self.run[k]) / max(0.001, self.run[k + 1] - self.run[k])))
        off = math.remainder(self.way[k + 1] - self.way[k], math.tau)
        a, b = self.pts[k], self.pts[k + 1]
        return (mix(a[0], b[0], p), mix(a[1], b[1], p)), self.way[k] + off * p


KINDS = {                                                                                             # sheet, grip, tip, sheen: each whip's own (its *Projectile.cs)
    "CogwhipProjectile": ("Content/Scrap/Weapons/CogwhipProjectile", 10, 14, (232, 176, 104)), "CogspringWhipProjectile": ("Content/Scrap/Weapons/CogspringWhipProjectile", 10, 18, (190, 208, 232)),
    "TarWhipProjectile": ("Content/Junkyard/Weapons/TarWhipProjectile", 14, 32, (150, 160, 190)), "CactiWhipProjectile": ("Content/Desert/Weapons/CactiWhipProjectile", 14, 18, (150, 224, 84)),
    "StingwhipProjectile": ("Content/Desert/Weapons/StingwhipProjectile", 14, 18, (255, 196, 96)), "JadeShaperWhipProjectile": ("Content/Bosses/Jadey/Weapons/JadeShaperWhipProjectile", 16, 22, (96, 236, 172)),
    "RunespringWhipLash": ("Content/CogCultists/Weapons/RunespringWhipLash", 14, 0, (255, 176, 76)), "ChimeraWhipLash": (SOUL + "ChimeraWhipLash", 22, 0, (196, 226, 120))}


class Lash:
    """Any of the eight at one recorded moment, drawn as LashProjectile.PreDraw draws it."""
    WIDE, BODY, OUTER, STRIDE = 24, 96, 128, 26
    worst = 0.0

    def __init__(self, s):
        self.s, self.sheets, self.crack = s, {}, art("Assets/Effects/LashCrack")
        self.cog, self.cog_lit = art("Content/CogCultists/Weapons/RuneCogSmall"), art("Content/CogCultists/Weapons/RuneCogSmall_Glow")

    def look(self, kind):
        if kind not in self.sheets:
            path = KINDS[kind][0]
            self.sheets[kind] = art(path), art(path + "_Glow") if os.path.exists(path + "_Glow.png") else None
        return self.sheets[kind]

    def draw(self, page, q, x, feet):
        self.kind, flat = q[0], q[12]
        self.done, self.side, points = flat[0], 1 if flat[1] >= 0 else -1, [self.s.at(flat[k], flat[k + 1]) for k in range(2, len(flat), 2)]
        self.aim, self.identity = math.atan2(q[5], q[4]), int(q[1])
        ahead = self.aim if self.side > 0 else math.pi - self.aim
        self.hand = lambda t: self.held(x, feet, ahead + pose(t)[1] + pose(t)[4])
        unit = lay((0, 0), self.aim, self.side, 1.0, self.done, len(points) - 1)
        self.reach = Run(points).run[-1] / Run(unit).run[-1]
        mine = self.shape(self.done)
        Lash.worst = max(Lash.worst, max(math.dist(a, b) for a, b in zip(mine, points)))
        if Lash.worst > 1.0:
            sys.exit("the preview's whip is %.1f px off the game's (%s at %.3f)" % (Lash.worst, self.kind, self.done))
        self.trail(page)
        for k, seen in ((3, 0.10), (2, 0.19), (1, 0.30)):
            if self.done - k * 0.028 > 0.10:
                self.whip(page, self.shape(self.done - k * 0.028), self.done - k * 0.028, seen, 0.42)
        self.whip(page, mine, self.done, 1.0, 0.0)
        age = (self.done - CRACK) / 0.13
        if 0 <= age < 1:
            at, k = self.shape(CRACK)[-1], int(age * 5)
            im = self.crack.crop((0, k * 66, 64, k * 66 + 64))
            blit(page, tint(im, KINDS[self.kind][3]), at[0] - 32, at[1] - 32, 1.0, True)
            blit(page, tint(im, (255, 255, 255), 0.6 * (1 - age)), at[0] - 32, at[1] - 32, 1.0, True)

    def held(self, x, feet, facing):
        """SwingPose.Compute's hand: Player.GetFrontHandPosition, 10 px along the arm and 3 beside it."""
        return x + self.side * (-4 + math.cos(facing) * 10 - math.sin(facing) * 3), feet - 23 + math.sin(facing) * 10 + math.cos(facing) * 3

    def shape(self, t):
        return lay(self.hand(t), self.aim, self.side, self.reach, t)

    def trail(self, page):
        d = self.done
        if not 0.30 <= d <= 0.86:
            return
        seen = min(1, (d - 0.30) / 0.12, (0.86 - d) / 0.12)
        tips = [self.shape(d - (9 - k) * 0.011)[-1] for k in range(10)]
        for k in range(1, 10):
            p = k / 9
            beam(page, tips[k - 1], tips[k], KINDS[self.kind][3], 0.55 * p * seen, max(1, round(1 + 5 * p)))

    def lay_strip(self, page, sheet, run, strip, first, to, seen, step, add=False):
        e = first
        while e < to:
            y = self.BODY + self.OUTER - (to - e)
            if y < self.BODY:
                y = self.BODY - (self.BODY - y) % self.BODY
            row = max(0, min(self.BODY + self.OUTER - step - 2, int(y) // 2 * 2))
            at, way = run.at(e)
            turned(page, sheet.crop((strip * self.STRIDE, row, strip * self.STRIDE + self.WIDE, row + step + 2)), (12, 0), at, way - math.pi / 2, seen, add)
            e += step

    def piece(self, page, sheet, box, pivot, run, along, seen=1.0):
        at, way = run.at(max(0, along))
        turned(page, sheet.crop(box), pivot, at, way - math.pi / 2, seen)

    def drops(self, page, sheet, strips, run):
        whole = run.run[-1]
        for k in range(7):
            along = whole - 46 - 34 * k - (self.identity * 7 + k * 13) % 11
            if along > 30:
                (x, y), _ = run.at(along)
                size = (int(self.done * 7 + (self.identity + k * 5) % 3)) % 3
                blit(page, sheet.crop((strips * 26 + 2 + 10 * size, 204, strips * 26 + 8 + 10 * size, 224)), x - 3, y)

    def whip(self, page, pts, t, seen, skip):
        sheet, glow = self.look(self.kind)
        _, grip, tip, _ = KINDS[self.kind]
        run, step = Run(pts), 6 if skip else 4
        whole = run.run[-1]
        if self.kind == "RunespringWhipLash":
            k = 0
            while whole - k * 8 >= max(14, whole * skip):
                for cell, middle in ((1, 5), (2, 6))[:2 if k % 5 == 4 else 1]:
                    self.piece(page, sheet, (0, cell * 28, 16, cell * 28 + 28), (8, middle), run, whole - k * 8, seen)
                k += 1
            if not skip:
                self.piece(page, sheet, (0, 0, 16, 28), (8, 8), run, 0)
                self.s.light(page, *pts[-1], (255, 176, 76), 0.5, 56)
                size = self.cog.width
                k = int((self.s.now * 0.42 / math.tau * 8) % 1 * (self.cog.height // (size + 2)))
                for im in (self.cog, self.cog_lit):
                    blit(page, im.crop((0, k * (size + 2), size, k * (size + 2) + size)), pts[-1][0] - size / 2, pts[-1][1] - size / 2)
            return
        if self.kind == "ChimeraWhipLash":
            return self.chimera(page, sheet, glow, pts, t, seen, skip)
        self.lay_strip(page, sheet, run, 0, max(grip, whole * skip), whole - tip, seen, step)
        if glow and not skip:
            self.lay_strip(page, tint(glow, (255, 255, 255), 0.85), run, 0, grip, whole - tip, 1.0, step)
        self.piece(page, sheet, (26, 50, 58, 94), (16, 4), run, whole - tip, seen)
        if not skip:
            self.piece(page, sheet, (26, 0, 58, 48), (16, 12), run, 0)
            if self.kind == "TarWhipProjectile":
                self.drops(page, sheet, 1, run)

    def tail(self, which, lash, t):
        """ChimeraWhipLash.Tail."""
        open_ = smooth(0.24, 0.44, t) * (1 - smooth(0.80, 0.98, t))
        fork, end = int(len(lash) * 0.40), len(lash) - 1
        other = self.shape(max(0.0, min(1.0, t + (which - 1) * 0.036 * open_)))
        drawn = min(1.0, max(24.0, self.reach - math.dist(lash[0], lash[fork])) / max(1.0, math.dist(other[fork], other[end])))
        out = []
        for k in range(fork, end + 1):
            wx, wy = other[k][0] - other[k - 1][0], other[k][1] - other[k - 1][1]
            n = math.hypot(wx, wy) or 1
            off = (which - 1) * 20 * open_ * math.sqrt((k - fork) / max(1, end - fork))
            out.append((lash[fork][0] + (other[k][0] - other[fork][0]) * drawn - wy / n * off, lash[fork][1] + (other[k][1] - other[fork][1]) * drawn + wx / n * off))
        return out

    def chimera(self, page, sheet, glow, pts, t, seen, skip):
        step = 6 if skip else 4
        for which in (0, 2, 1):
            run = Run(self.tail(which, pts, t))
            whole = run.run[-1]
            self.lay_strip(page, sheet, run, 1 + which, 2, whole - 18, seen, step)
            if which == 1 and not skip:
                self.lay_strip(page, tint(glow, (255, 255, 255), 0.85), run, 2, 2, whole - 18, 1.0, step)
            self.piece(page, sheet, (104, 50 + which * 46, 136, 94 + which * 46), (16, 4), run, whole - 18, seen)
            if which == 0 and not skip:
                self.drops(page, sheet, 4, run)
        if skip:
            return
        run = Run(pts)
        fork = run.run[int(len(pts) * 0.40)]
        self.lay_strip(page, sheet, run, 0, 22, fork, 1.0, step)
        self.piece(page, sheet, (110, 188, 130, 202), (9.4, 7), run, fork)
        self.piece(page, sheet, (104, 0, 136, 48), (16, 12), run, 0)


def whips(args, what, w, h, left, lines, name, some=None, shown=None):
    """`some`: only the rows of these ticks; `shown`: what a moment is called."""
    s, who = Stage(args, what, w, h, left), None
    who, lash = prev.Fighter(args), Lash(s)
    for r in s.rows:
        s.tick(r)
        s.now = t = r["t"]
        if t % EVERY:
            continue
        page = s.page()
        s.foes(page, r)
        x, feet = r["p"][0] + 10 - s.x0, r["p"][1] + 42 - s.y0
        out = next((q for q in r["q"] if q[0] in KINDS), None)
        who.draw_under(page, x, feet)
        facing = 1.2
        if out:
            lash.draw(page, out, x, feet)
            facing = lash.aim + pose(lash.done)[1] + pose(lash.done)[4]
        who.draw_arm(page, x, feet, facing)
        s.needles(page, r)
        s.done(page, t)
    print("   the drawn whip is never more than %.2f px off the recorded one" % Lash.worst)
    if name:
        s.write(lines, name)
    return s, lines


def all_whips(args):
    names = ("Cogwhip", "Cogspring Whip", "Tar Whip", "Cacti Whip", "Stingwhip", "Jade-shaper Whip", "Runespring Whip", "Chimera Whip")
    whips(args, "all", 620, 340, 130, tuple((k * 62, n + (": over the head, out, and the crack" if k == 0 else "")) for k, n in enumerate(names)), "weapon-whips-new-motion")


def early(args):
    a, la = whips(args, "tar", 520, 300, 120, ((0, "Tar Whip: a spine in wet tar, a bone hook at its end"),), None)
    b, lb = whips(args, "cacti", 520, 300, 120, ((0, "Cacti Whip: every hit leaves 2 spikes; the 7th makes them all burst"),), None)
    k = 60                                                                                           # two lashes of the one, all of the other
    a.frames, a.told = a.frames[:k], a.told[:k]
    base.write(args, a.strip(la) + b.strip(lb), "weapon-tar-and-cacti-whip", 6)


def chimera(args):
    whips(args, "chimera", 640, 340, 120, ((0, "Chimera Whip: tar, jade curse and 2 spikes with every hit"),), "weapon-chimera-whip")


# ---- the lance (LockjawProjectile) --------------------------------------------------------------------------------------------------------------------------------------------------------------
def lance(args):
    s, sheet, glow, who = Stage(args, "lance", 640, 260, 110), art(SOUL + "LockjawParts"), art(SOUL + "LockjawParts_Glow"), prev.Fighter(args)
    flash, was_, rings = art("Content/Bosses/TrashTr0m/Weapons/TetanusFlash"), [], (38, 38, 56, 56, 74, 74)
    for r in s.rows:
        s.tick(r)
        t = r["t"]
        q = next((q for q in r["q"] if q[0] == "LockjawProjectile"), None)
        x, feet = r["p"][0] + 10 - s.x0, r["p"][1] + 42 - s.y0
        now = None
        if q:
            a, (long, steps, snapped), mode = math.atan2(q[5], q[4]), q[12], q[7]
            cx, cy = s.at(q[2], q[3])
            tip = (cx - x) * math.cos(a) + (cy - (feet - 21)) * math.sin(a) + long / 2
            jaws = (1 if snapped < 5 else 0) if snapped >= 0 else (2 if steps > 3 else 1 if steps else 0) if mode == 1 else 2 if mode == 2 else 1
            now = (a, tip, jaws)
        if t % EVERY == 0:
            page = s.page()
            s.foes(page, r)
            who.draw_under(page, x, feet)
            if q:
                ux, uy = math.cos(a), math.sin(a)

                def part(im, along, box, px, k=1.0, add=False, way=a):
                    turned(page, im.crop(box), (px, 22), (x + math.cos(way) * along, feet - 21 + math.sin(way) * along), way, k, add)
                if mode != 1:
                    strength = 0.70 + 0.08 * steps if mode == 2 else 0.75
                    for k in range(len(was_) - 1, -1, -1):                                       # its phantoms
                        w_, far, shut = was_[k]
                        if math.dist((math.cos(w_) * far, math.sin(w_) * far), (ux * tip, uy * tip)) < 10:
                            continue
                        fade = strength * (1 - (k + 1) / 8)
                        light = tuple(int(mix(p, n, k / 7) * fade) for p, n in zip((150, 214, 255), (74, 110, 244)))
                        lit, begin, end = tint(sheet, light), min(31, far - 46), far - 45
                        e = begin
                        while e < end + 4:
                            part(lit, e, (92, 0, 92 + int(min(16, end + 4 - e)) + 1, 44), 0, 1.0, True, w_)
                            e += 16
                        for n in range(6):
                            part(tint(lit, (178, 178, 178)), mix(begin, end, (n + 0.5) / 6), (rings[n], 0, rings[n] + 16, 44), 8, 1.0, True, w_)
                        part(lit, far, (110 + shut * 52, 0, 160 + shut * 52, 44), 48, 1.0, True, w_)
                butt = tip - long
                f0, f1, e = 31, long - 45, 25.0
                while e < f1 + 6:
                    part(sheet, butt + e, (92, 0, 92 + int(min(16, f1 + 6 - e)) + 1, 44), 0)
                    e += 16
                for im in (sheet, glow):
                    part(im, tip, (110 + jaws * 52, 0, 160 + jaws * 52, 44), 48)
                for k in range(5, -1, -1):
                    m = butt + mix(f0, f1, (k + 0.5) / 6)
                    part(sheet, m, (rings[k], 0, rings[k] + 16, 44), 8)
                    part(glow, m, (rings[k], 0, rings[k] + 16, 44), 8, 0.35 + 0.65 * (max(0, min(1, steps - k)) if mode else 0))
                part(sheet, butt, (0, 0, 36, 44), 0)
                part(glow, butt, (0, 0, 36, 44), 0, 0.6)
                if mode == 2 and steps and 0 <= (int(q[9]) - 3) // 2 < 5:
                    size, k = flash.width, (int(q[9]) - 3) // 2
                    blit(page, flash.crop((0, k * (size + 2), size, k * (size + 2) + size)), x + ux * tip - size / 2, feet - 21 + uy * tip - size / 2, 0.55 + 0.09 * steps)
                if mode == 1 and steps and t % 6 == 0:
                    s.specks.add(x + ux * tip, feet - 21 + uy * tip, s.specks.rng.uniform(-2, 2), s.specks.rng.uniform(-2, 2), 14, (124, 170, 236), 0, 2)
                who.draw_arm(page, x, feet, a)
            else:
                who.draw_arm(page, x, feet, 1.2)
            s.done(page, t)
        was_ = [now] + was_[:6] if now else []
    s.write(((0, "Lockjaw: two thirds of its old size, the same 17 tiles of reach"), (130, "Right click, held: the jaws open as it is charged"), (216, "A full lunge reaches 22 tiles, its phantoms brighter"), (264, "Lockjaw: two thirds of its old size, the same 17 tiles of reach")),
            "weapon-lockjaw")


# ---- the helm (RhinoHelmet.cs, RhinoSkills.cs, RhinoCalls.cs) -------------------------------------------------------------------------------------------------------------------------------
GLOWS = {"": ((255, 205, 110), (110, 80, 190)), "Kabuto": ((255, 214, 120), (130, 100, 230)), "Juggernaut": ((255, 140, 50), (160, 50, 15))}


class Wearer:
    """The helm on a vanilla melee set, in a cell of 96 x 104: whoever stands there has their feet at (48, 94). It looks the same whatever the chain has become (0.98.0)."""

    def __init__(self, args, body=24, legs=23):
        one = lambda n: ap.load_frames(os.path.join(args.vanilla, "Armor_%s.png" % n), 1)[0]                   # noqa: E731
        self.sheets = [ap.load_frames(HELM + "RhinoHelmet_Head.png", 1)[0], one("Body_%d" % body), one("Legs_%d" % legs)]
        self.over = [art(HELM + "RhinoHelmet_Horns")]
        self.kept = {}

    def __call__(self, frame=0):
        if frame not in self.kept:
            cell, bob = Image.new("RGBA", (96, 104)), ap.HEADGEAR_OFFSET[frame] - 2
            cell.alpha_composite(ap.compose(*self.sheets, frame, bob, face=False), (28, 40))
            for im in self.over:
                cell.alpha_composite(im, (12, 6 + bob + 2))
            self.kept[frame] = cell
        return self.kept[frame]


def helm(args, what, form, lines, name, left=300, w=820):
    s, wearer = Stage(args, what, w, 330, left), Wearer(args)
    clash, shell, bow, beetle = art(HELM + "HornClash"), art(HELM + "KabutoShell"), art(HELM + "HornCharge"), art(HELM + "StampedeBeetle")
    near, hem = GLOWS[form]
    ghosts, opened, hot, known, blade = [], 0, 0, set(), V(args, "Item_368")
    for r in s.rows:
        s.tick(r)
        t = r["t"]
        on, way, done, lean, anger, owed, guard = r["horns"]
        x, feet, face = r["p"][0] + 10 - s.x0, r["p"][1] + 42 - s.y0, r["p"][2]
        opened, hot = opened + 1 if guard else 0, max(0, hot - 1)
        for q in r["q"]:
            if q[0] in ("HornClash", "BouncedShot") and (q[0], q[1], s.first[(q[0], q[1])][0]) not in known:
                known.add((q[0], q[1], s.first[(q[0], q[1])][0]))
                hot = 12
                if q[0] == "HornClash":
                    s.shake = 9
                    cx, cy = s.at(q[2], q[3])
                    for k in range(20):
                        to = (1 if q[4] >= 0 else -1) * (1 if k % 2 else -1)
                        s.specks.add(cx, cy, to * s.specks.rng.uniform(2, 8), s.specks.rng.uniform(-5, 2), 20, (190, 150, 255) if k % 3 == 0 else GOLD, 0.1, 2)
        ghosts.insert(0, (x, feet, lean, on))
        del ghosts[12:]
        if on:
            s.specks.add(x - way * 8, feet - 3, -way * 3, -s.specks.rng.uniform(0.4, 2.6), 18, (255, 150, 60) if t % 2 else (150, 140, 130), 0.0, 4)
        if t % EVERY:
            s.walk += abs(r["p"][5])
            continue
        page = s.page()
        s.foes(page, r)
        s.shots(page, r)
        s.walk += abs(r["p"][5])
        anim, whole = r["p"][3], max(1, r["p"][4])
        frame = 5 if on or feet < s.floor - 4 else 6 + int(s.walk / 11) % 14 if abs(r["p"][5]) > 0.6 else 1 + min(3, int((1 - anim / whole) * 4)) if anim else 0
        person = wearer(frame)
        person = person if face > 0 else ImageOps.mirror(person)
        if on:
            for i, k in ((9, 0.16), (6, 0.26), (3, 0.38)):
                if len(ghosts) > i and ghosts[i][3]:
                    turned(page, tint(person, tuple(min(255, c // 2 + 60) for c in near)), (48, 83.5), (ghosts[i][0], ghosts[i][1] - 10.5), ghosts[i][2], k, True)
        if anim and not on:                                                                  # the sword, as vanilla swings it
            a = mix(-2.0, 1.1, 1 - anim / whole)
            turned(page, blade, (2, blade.height - 2), (x - 4 + math.cos(a) * 12, feet - 23 + math.sin(a) * 12), a + math.pi / 4)
        turned(page, person, (48, 83.5), (x, feet - 10.5), lean if abs(lean) > 0.01 else 0.0)
        if on:
            k = max(0, min(1, min(done * 6, (1 - done) * 5)))
            for n in (2, 1, 0):
                im = bow.crop((0, (t // 2 + n) % 4 * 90, 72, (t // 2 + n) % 4 * 90 + 88))
                im = im if way > 0 else ImageOps.mirror(im)
                blit(page, tint(im, near if n == 0 else hem, k * (1 - 0.28 * n)), x + way * 34 - (58 if way > 0 else 14) - way * 14 * n, feet - 25 - 44, 1.0, True)
        if guard:
            shut = smooth(0, 1, min(1, opened / 12)) * smooth(0, 1, min(1, guard / 14))
            breath, flare = math.sin(t * 0.09), hot / 12
            gold, dark = (0.55 + 0.06 * breath + 0.5 * flare) * shut, (0.24 + 0.4 * flare) * shut
            for cell, fl, ox, oy, turn in ((0, False, -10 * (1 - shut) - breath, -14 * (1 - shut), -(1 - shut) * 0.9), (0, True, 10 * (1 - shut) + breath, -14 * (1 - shut), (1 - shut) * 0.9), (1, False, 0, -10 * (1 - shut), 0)):
                im = shell.crop((0, cell * 106, 104, cell * 106 + 104))
                im = ImageOps.mirror(im) if fl else im
                wide = im.resize((110, 110), Image.NEAREST)
                turned(page, tint(wide, (150, 60, 170), dark), (55, 55), (x + ox, feet - 25 + oy), turn, 1.0, True)
                turned(page, tint(im, (255, 186, 74), gold), (52, 52), (x + ox, feet - 25 + oy), turn, 1.0, True)
            if flare:
                blit(page, tint(shell.crop((0, 212, 104, 316)), (255, 250, 230), flare * shut), x - 52, feet - 25 - 52, 1.0, True)
        for q in r["q"]:
            qx, qy = s.at(q[2], q[3])
            if q[0] == "StampedeBeetle":
                k = max(0, min(1, min((q[10] + 1) / 5, q[11] / 12)))
                im = beetle.crop((0, int(q[10] / 3) % 4 * 70, 120, int(q[10] / 3) % 4 * 70 + 68))
                im = ImageOps.mirror(im) if q[4] > 0 else im
                for i in (5, 3, 1):
                    trail = s.old.get((q[0], q[1]), [])
                    if len(trail) > i:
                        blit(page, tint(im, (90, 70, 200), 0.5 * k * (1 - i / 8)), trail[i][0] - 60, trail[i][1] + 26 - 66, 1.0, True)
                blit(page, im, qx - 60, qy + 26 - 66, 0.72 * k)
                blit(page, tint(im, (150, 130, 255), 0.45 * k), qx - 60, qy + 26 - 66, 1.0, True)
            elif q[0] == "HornClash":
                age, paid = q[10], q[7] == 1
                size = 0.75 + 0.10 * max(1, min(5, q[8])) if paid else 1.0
                s.light(page, qx, qy, near, 0.6 * (1 - age / 21), 150 * size)
                im = clash.crop((0, min(6, int(age / 3)) * 114, 112, min(6, int(age / 3)) * 114 + 112))
                blit(page, im if q[4] >= 0 else ImageOps.mirror(im), qx - 56, qy - 56)
        s.done(page, t)
    s.write(lines, name)


def clash(args):
    helm(args, "clash", "", ((0, "Bounced attacks clash: whoever runs into the horns is thrown off"), (150, "Payback: the next blow after a bounce hits harder"), (205, "Bounced attacks clash: whoever runs into the horns is thrown off")), "artifact-rhino-clash")


def kabuto(args):
    helm(args, "kabuto", "Kabuto", ((0, "Kabuto: for 5 seconds every attack bounces"), (120, "Stampede: every bounce sends a spectral beetle"), (324, "The shell opens again; 2 minutes until the next")), "artifact-rhino-kabuto")


def juggernaut(args):
    helm(args, "juggernaut", "Juggernaut", ((0, "Juggernaut: ram through everybody, and bounce whatever is in the way"),), "artifact-rhino-juggernaut", 170, 860)


# ---- pictures -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def fonts(big=17, small=13):
    return ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", big), ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", small)


SCALES, MIGHT, CHLORO, SHELL, ECTO, HUSK, SOLAR = "Content/Secrets/Nagas/NagaScale", 548, 1006, 1328, 1508, 2218, 3458


def measured():
    """The chain's steps as they were measured (docs/balance/artifacts.csv): struck every 3 seconds, and as often as can be."""
    import csv
    cost = {1: ((10, SCALES), (5, MIGHT)), 2: ((10, SCALES), (10, CHLORO)), 3: ((15, SCALES), (1, SHELL)), 4: ((15, SCALES), (10, ECTO)), 5: ((20, SCALES), (8, HUSK), "2 points"), 6: ((30, SCALES), (20, SOLAR), "3 points")}
    name, out = {"Thick Skinned": "ThickSkinned", "Payback": "HeadFirst"}, {}
    for r in csv.DictReader(open("docs/balance/artifacts.csv", encoding="utf-8-sig")):
        if r["name"] != "RhinoHelmet" or r["kind"] != "step":
            continue
        (low, high), theirs = [float(v) for v in re.findall(r"\+([\d.]+)%", r["eff_dps"])], float(re.search(r"\+([\d.]+)%", r["anchor_dps"]).group(1))
        node = r["node"].split(" (")[0]
        key, step = "" if node == "bare" else name.get(node, node), int(r["step"])
        if key in out:
            for k, v in ((4, low), (5, high)):
                out[key][k] = (min(out[key][k][0], v), max(out[key][k][1], v))
        else:
            out[key] = [key, r["stage"].split()[0], r["stage_anchor"], theirs, (low, low), (high, high), (-1 if key == "Kabuto" else 1 if key == "Juggernaut" else 0, step), cost.get(step, ())]
    return tuple(tuple(q) for q in out.values())


def nodes(args):
    was.tree(args, "The Rhino Helmet's chain", measured(), ("Added to a swordsman's damage, against the best head piece's", "struck every 3 s", "struck as often as can be"),
             lambda name: art(HELM + ("Node_" + name if name else "RhinoHelmet")).crop((0, 0, 32 if name else 40, 32 if name else 44)),
             ("Rhino Helmet", "As Bezorro leaves it: 12% more melee damage and critical strikes, 10% more speed, and 15% of the projectiles that hit you bounce back at half their damage"), "research-rhino-helmet-chain",
             ((255, 206, 110), (255, 150, 70)), True, ((0, "same"), (0.4, "+40%"), (0.8, "+80%, the most")))


def chest(args):
    """The floor of the tar pool, the chest on its heap; the key; the residue."""
    page = Image.new("RGB", (900, 440), (28, 26, 38)).convert("RGBA")
    frames = load_frames("art/templates/terrain_exposure.json")
    pit = Image.new("RGBA", (420, 300), (30, 20, 18, 255))
    d, rng = ImageDraw.Draw(pit), random.Random(4)
    for _ in range(70):
        x, y = rng.randrange(420) // 2 * 2, rng.randrange(240) // 2 * 2
        d.rectangle((x, y, x + rng.choice((1, 3, 5)), y + 1), fill=rng.choice(((47, 27, 20, 255), (60, 38, 28, 255), (40, 28, 26, 255))))
    grid = ["." * 28] * 13 + ["............####............", "..........########..........", "#" * 28, "#" * 28, "#" * 28, "#" * 28, "#" * 28]
    top = render([g if k in (13, 14) else "." * 28 if k < 15 else g.replace("#", "s") for k, g in enumerate(grid)], {"#": art("Content/Scrap/Tiles/RustedScrapTile"), "s": V(args, "Tiles_53")}, frames)
    pit.alpha_composite(top.crop((14, 0, 14 + 420, 300)), (0, 0))
    tile, glow = art("Content/Junkyard/Tiles/JunkyardChestTile"), art("Content/Junkyard/Tiles/JunkyardChestTile_Glow")
    cx, cy = 14 * 16 - 14 - 16, 13 * 16 - 32
    Light()(pit, cx + 16, cy + 18, (240, 122, 36), 0.9, 210)
    for im in (tile, glow):
        for i in range(2):
            for j, high in ((0, 16), (1, 18)):
                pit.alpha_composite(im.crop((36 + i * 18, j * 18, 52 + i * 18, j * 18 + high)), (cx + i * 16, cy + j * 16))
    page.paste(pit.resize((840, 600), Image.NEAREST).crop((130, 200, 630, 580)), (24, 46))
    words(page, 274, 12, "At the bottom of the tar pool", CREAM, 20)
    d, (big, small) = ImageDraw.Draw(page), fonts()
    rows = (("Junkyard Key", "Content/Junkyard/Items/JunkyardKey", "1 in 2500 from enemies there, in Hardmode;\nopens the chest once Plantera has fallen"), ("Junkyard Chest", "Content/Junkyard/Items/JunkyardChest", "tar, metal, cogs, potions and gold for now:\nits weapon is still to come"),
            ("Glowing Residue", "Content/DisposalFacility/Items/GlowingResidue", "from the facility's enemies; no use yet"))
    for k, (name, path, said) in enumerate(q for q in rows if os.path.exists(q[1] + ".png")):
        y, im = 70 + k * 100, art(path)
        page.alpha_composite(im, (590 - im.width // 2, y + 30 - im.height // 2))
        d.text((636, y + 4), name, (255, 224, 150), big)
        d.multiline_text((636, y + 28), said, (200, 192, 214), small, spacing=4)
    path = "%s/%s_junkyard-chest.png" % (args.out, base.DATE)
    page.convert("RGB").save(path)
    print(path)


PARTS = {"all": all_whips, "early": early, "chimera": chimera, "lance": lance, "clash": clash, "kabuto": kabuto, "juggernaut": juggernaut, "nodes": nodes, "chest": chest}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--vanilla", required=True)
    p.add_argument("--trace", action="append", default=[])
    p.add_argument("--only")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for name in args.only.split(",") if args.only else PARTS:
        PARTS[name](args)


if __name__ == "__main__":
    main()
