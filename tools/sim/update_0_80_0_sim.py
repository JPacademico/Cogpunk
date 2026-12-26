"""D5 proofs for Cogpunk 0.80.0: the bosses' slam waves, the Orbullom, the Rhino Helmet's bounce; and, run again with it, the Salamancer's last charge with her new movement.
Run from the repo root:

    python -P tools/sim/update_0_80_0_sim.py --bench EXE --vanilla DIR [--trace DIR] [--old DIR] [--only waves,orb,star,bounce,motion,charge,beam] [--out DIR] [--contacts DIR]

Writes docs/media/2026-12-26_*:
    boss-slam-waves.gif             Trash-Tr0m's, Horacio's, the Salamancer's and the Scrapmancer's, over steps
    artifact-orbullom.gif           worn: its sky turning, its stars counting the casts, the fifth that gives the mana back
    artifact-orbullom-star.gif      one star in a hundred
    artifact-rhino-bounce.gif       a shot that comes back
    boss-salamancer-charge-movement.gif    her alone, the whole charge in one take, beside 0.79.0's (--trace, --old)
    boss-salamancer-last-charge.gif, boss-salamancer-omega-beam.gif, boss-salamancer-dive.gif, boss-salamancer-frames.png    (--only charge,beam,dive,boss-frames: the older
                                    scripts' drawing of a new recording: --trace: tools/server-test --only facility --record, COGTEST_PART=attacks)
And with the new waves: boss-horacio-attacks.gif (update_0_58_0_sim.py --bench), boss-grab-attacks.gif (update_0_72_0_sim.py --bench), boss-grab-in-slow-motion.gif
(update_0_79_0_sim.py --only grab --bench).

The waves are slam_waves.py's: the game's own numbers and its own compiled shader. Everything else is drawn from the real sheets by the code's own formulas and constants. Left
out: sound, the world's light, part of the dust.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import slam_waves as sw  # noqa: E402
import update_0_75_0_sim as f  # noqa: E402
import update_0_77_0_sim as g  # noqa: E402
import update_0_78_0_sim as h  # noqa: E402
from terrain import load_frames, render  # noqa: E402
from update_0_75_0_sim import add, blit, consts, halo, sheet, vanilla, words  # noqa: E402

DATE, TPF = "2026-12-26", 3
ORB = "Content/Artifacts/Orbullom/"
SCENES = {}
FRAMES = None


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "")] = fn
    return fn


def sky(w, hh, top, foot, bands=9):
    """A night in few bands: a GIF has few colours."""
    im = Image.new("RGBA", (w, hh))
    d = ImageDraw.Draw(im)
    for k in range(bands):
        t = k / (bands - 1)
        d.rectangle((0, hh * k // bands, w, hh), fill=tuple(int(a + (b - a) * t) for a, b in zip(top, foot)) + (255,))
    return im


class Land:
    """A strip of ground: the height (tiles) of each column, one block for its skin and one for what is under it, framed as the game frames them."""

    def __init__(self, heights, rows, skin, under=None, shade=1.0):
        self.h, self.rows, self.cols = heights, rows, len(heights)
        solid = ["".join("#" if r >= heights[c] else "." for c in range(self.cols)) for r in range(rows)]
        self.grid = [r + "" for r in solid]
        ext = [r[0] + r + r[-1] for r in solid] + ["#" * (self.cols + 2)]      # it goes on past the picture
        self.img = render(ext, {"#": skin}, FRAMES).crop((16, 0, 16 + self.cols * 16, rows * 16))
        if under is not None:
            deep = render(ext, {"#": under}, FRAMES).crop((16, 0, 16 + self.cols * 16, rows * 16))
            for c in range(self.cols):
                for r in range(heights[c] + 1, rows):
                    edge = any(0 <= c + i < self.cols and r <= heights[c + i] - 0 and heights[c + i] > r for i in (-1, 1))
                    if not edge:
                        self.img.paste(deep.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16)), (c * 16, r * 16))
        if shade != 1.0:
            r_, g_, b_, a_ = self.img.split()
            self.img = Image.merge("RGBA", [q.point(lambda v: int(v * shade)) for q in (r_, g_, b_)] + [a_])

    def solid(self, c, r):
        return r >= self.h[max(0, min(self.cols - 1, c))]

    def surface(self, c, bottom, up, down):
        row = int((bottom - 1) // 16) + 1
        if self.solid(c, row):
            return next((y for y in range(row, row - up - 1, -1) if not self.solid(c, y - 1)), None)
        return next((y for y in range(row + 1, row + down + 1) if self.solid(c, y)), None)

    def tile(self, c, r):
        return self.img.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16)) if 0 <= c < self.cols and 0 <= r < self.rows and self.solid(c, r) else None


def steps(cols, base, *changes):
    out, k = [], base
    marks = dict(changes)
    for c in range(cols):
        k = marks.get(c, k)
        out.append(k)
    return out


def person(sets, frame, face=1, light=None):
    parts = [ap.load_frames(p, 1)[0] for p in sets]
    im = ap.compose(*parts, frame, [0] * 20)
    return ImageOps.mirror(im) if face < 0 else im


@scene
def scene_waves(args):
    """Four strips, two waves at a time where the boss sends two."""
    bench = h.Bench(args.bench)
    V = lambda n: Image.open(os.path.join(args.vanilla, n + ".png")).convert("RGBA")      # noqa: E731
    cols, rows, base = 38, 14, 10
    W, H = cols * 16, rows * 16
    shapes = steps(cols, base, (9, base - 1), (14, base), (25, base - 1), (29, base - 2), (34, base - 1))
    panels = (
        ("Trash-Tr0m", "TrashTr0mShockwave", 12.0, Land(shapes, rows, Image.open("Content/Scrap/Tiles/RustedScrapTile.png").convert("RGBA"), V("Tiles_0"), 0.72), ((52, 40, 46), (92, 66, 58)), ((-40, 1, 4), (-40, 1, 62))),
        ("Horacio", "HoracioShockwave", 8.0, Land(shapes, rows, V("Tiles_2"), V("Tiles_0"), 0.55), ((14, 18, 38), (34, 44, 74)), ((W // 2 + 4, 1, 6), (W // 2 - 4, -1, 6), (W // 2 + 4, 1, 68), (W // 2 - 4, -1, 68))),
        ("The Salamancer", "StompWave", 8.0, Land([base] * cols, rows, Image.open("Content/DisposalFacility/Tiles/RepositoryConcreteTile.png").convert("RGBA"), None, 0.75), ((12, 22, 20), (22, 40, 34)), ((W // 2 + 60, 1, 8), (W // 2 - 60, -1, 8), (W // 2 + 60, 1, 66), (W // 2 - 60, -1, 66))),
        ("The Scrapmancer (yours)", "ScrapmancerWave", 10.0, Land(shapes, rows, V("Tiles_1"), None, 0.62), ((26, 22, 48), (52, 44, 78)), ((-30, 1, 10), (-30, 1, 72))),
    )
    TICKS = 126
    fields, states = [], []
    for name, kind, speed, land, _, begin in panels:
        field = sw.Waves(bench, 11)
        frames = []
        for t in range(TICKS):
            for x, way, at in begin:
                if t == at:
                    ground = land.h[max(0, min(cols - 1, x // 16))] * 16
                    field.add(kind, x, ground, way, speed, 118 if kind != "StompWave" else 60)
            field.tick(land.surface)
            if t % TPF == 0:
                frames.append(field.ask())
        fields.append(field)
        states.append(frames)
    bench.run()
    shots = []
    for k in range(TICKS // TPF):
        page = Image.new("RGB", (W * 2 + 6, H * 2 + 6), (12, 12, 16))
        for n, (name, kind, speed, land, night, _) in enumerate(panels):
            im = f.cached(("night", n), lambda night=night: sky(W, H, *night)).copy()
            im.alpha_composite(land.img)
            fields[n].draw(im, (0, 0), states[n][k], land.tile, (205, 200, 205))
            words(im, 10, 8, name, (236, 226, 190), 15, centre=False)
            page.paste(im.convert("RGB"), (n % 2 * (W + 6), n // 2 * (H + 6)))
        shots.append(page)
    g.SLACK["boss-slam-waves"] = 8
    g.save(shots, "boss-slam-waves", args, (0, 0, W * 2 + 6, H * 2 + 6))


# ================================================================================================
# the Orbullom (OrbullomLayer, OrbullomPlayer, OrbullomStar)
# ================================================================================================
O = consts(ORB + "Orbullom.cs", ORB + "OrbullomStar.cs")


def globe(img, x, y, t, lit, flash, face=1, worn=True):
    """OrbullomLayer.Draw: `x`, `y`: the globe's middle."""
    if worn:
        beat = 0.85 + 0.15 * math.sin(t / 60 * 1.7)
        size = int(62 + 54 * flash) // 2 * 2
        add(img, halo(size, size, (30, 170, 120)), (x - size / 2, y - size / 2), min(1.0, 0.42 * beat + 0.55 * flash))
        add(img, halo(96, 96, (90, 40, 170)), (x - 48, y - 48), 0.24 * beat)
        stars(img, x, y, t, lit, flash, face, False)
    pic = sheet(ORB + "Orbullom")
    cell = pic.height // int(O["Frames"])
    k = int(t / O["FrameTicks"]) % int(O["Frames"])
    im = pic.crop((0, k * cell, pic.width, k * cell + cell - 2))
    im = ImageOps.mirror(im) if face < 0 else im
    blit(img, im, x - 14, y - 14)
    if flash > 0:
        mask = Image.composite(im.convert("RGB"), Image.new("RGB", im.size), im.getchannel("A"))
        add(img, ImageChops.multiply(mask, Image.new("RGB", im.size, (150, 255, 210))), (x - 14, y - 14), flash)
    if worn:
        stars(img, x, y, t, lit, flash, face, True)


def stars(img, x, y, t, lit, flash, face, front):
    motes, wide, lean = sheet(ORB + "OrbullomMote"), 25 * (1 - math.sin(min(1, flash) * math.pi) * 0.75), -0.30 * face
    for k in range(int(O["Every"]) - 1):
        a = t / 60 * 1.35 + k * math.pi / 2
        if (math.sin(a) > 0) != front:
            continue
        ox, oy = math.cos(a) * wide, math.sin(a) * wide * 0.30
        ox, oy = ox * math.cos(lean) - oy * math.sin(lean), ox * math.sin(lean) + oy * math.cos(lean)
        px, py, on = round((x + ox) / 2) * 2, round((y + oy) / 2) * 2, k < lit or flash > 0
        if on:
            add(img, halo(26, 26, (90, 230, 180)), (px - 13, py - 13), 0.55)
        blit(img, motes.crop((12 if on else 0, 0, 22 if on else 10, 10)), px - 5, py - 5, alpha=1.0 if on else 0.8)


@scene
def scene_orb(args):
    """Worn over a mage's robe: twelve casts of a spell of 10 mana."""
    Z, W, H = 3, 250, 128
    body, legs = os.path.join(args.vanilla, "Armor_Body_%d.png"), os.path.join(args.vanilla, "Armor_Legs_%d.png")
    parts = [ap.load_frames(p, 1)[0] for p in (ORB + "Orbullom_Head.png", body % 58, legs % 14)]
    back = sky(W, H, (16, 14, 38), (40, 34, 74))
    rng = random.Random(4)
    d = ImageDraw.Draw(back)
    for _ in range(46):
        x, y = rng.randrange(W) // 2 * 2, rng.randrange(H - 40) // 2 * 2
        d.rectangle((x, y, x + 1, y + 1), fill=rng.choice(((120, 118, 170, 255), (170, 170, 210, 255), (90, 84, 140, 255))))
    land = Land([6] * (W // 16 + 1), 8, Image.open(os.path.join(args.vanilla, "Tiles_2.png")).convert("RGBA"), Image.open(os.path.join(args.vanilla, "Tiles_0.png")).convert("RGBA"), 0.5)
    mana, lit, flash, pops, bolts, shots = 140, 0, 0, [], [], []
    px, floor = 78, 96
    for t in range(330):
        cast = t % 26
        if cast == 12 and t < 320:
            if lit >= O["Every"] - 1:
                mana, lit, flash = min(200, mana + 10), 0, int(O["FlashTicks"])
                pops.append([px, floor - 62, 0, "+10", (120, 190, 255)])
            else:
                mana, lit = mana - 10, lit + 1
                pops.append([px, floor - 62, 0, "-10", (90, 110, 210)])
            bolts.append([px + 26, floor - 27, 0])
        flash = max(0, flash - 1)
        for p in pops:
            p[1] -= 0.45
            p[2] += 1
        for b in bolts:
            b[0] += 4.6
            b[2] += 1
        pops, bolts = [p for p in pops if p[2] < 40], [b for b in bolts if b[0] < W + 20]
        if t % TPF:
            continue
        im = back.copy()
        im.alpha_composite(land.img.crop((0, 0, W, H)), (0, 0))
        frame = 3 if cast >= 8 and cast < 22 else 0
        man = ap.compose(*parts, frame, [0] * 20, skin=True, face=False)
        blit(im, man, px - 20, floor + 2 - 58)
        if frame:
            book = sheet_vanilla(args, "Item_165")
            blit(im, book.resize((21, 24), Image.NEAREST), px + 8, floor - 40)
        globe(im, px, floor + 2 - 56 + 14, t, lit, flash / O["FlashTicks"])
        for x, y, age in bolts:
            for n in range(6, -1, -1):
                s = 18 - n * 2
                add(im, halo(s, s, (40, 90, 230)), (x - n * 5 - s / 2, y + math.sin((age - n) * 0.5) * 3 - s / 2), 0.9 - n * 0.12)
        big = im.convert("RGB").resize((W * Z, H * Z), Image.NEAREST).convert("RGBA")
        for x, y, age, s, c in pops:
            words(big, x * Z, y * Z, s, c, 22)
        words(big, 14, 10, "Mana %d" % mana, (120, 160, 255), 20, centre=False)
        words(big, W * Z - 14 - 300, 10, "" if lit < 4 else "four lit: the next one gives it back", (150, 240, 200), 16, centre=False)
        shots.append(big.convert("RGB"))
    g.SLACK["artifact-orbullom"] = 6
    g.save(shots, "artifact-orbullom", args, (60, 40, 520, 340))


def sheet_vanilla(args, name):
    return f.cached(("v", name), lambda: Image.open(os.path.join(args.vanilla, name + ".png")).convert("RGBA"))


@scene
def scene_star(args):
    """It falls; its pillar; somebody runs to it."""
    W, H, floor = 640, 420, 356
    V = lambda n: Image.open(os.path.join(args.vanilla, n + ".png")).convert("RGBA")      # noqa: E731
    land = Land([22 + (1 if 9 < c < 15 else 0) for c in range(W // 16)], 27, V("Tiles_2"), V("Tiles_0"), 0.5)
    back, rng = sky(W, H, (10, 10, 30), (40, 40, 82), 12), random.Random(9)
    d = ImageDraw.Draw(back)
    for _ in range(120):
        x, y = rng.randrange(W) // 2 * 2, rng.randrange(H - 120) // 2 * 2
        d.rectangle((x, y, x + 1, y + 1), fill=rng.choice(((120, 118, 170, 255), (170, 170, 210, 255), (90, 84, 140, 255), (220, 220, 250, 255))))
    pic, motes, trail, shots = sheet(ORB + "OrbullomStar"), [], [], []
    cell = pic.height // int(O["Frames"])
    jaeger = [ap.load_frames(p, 1)[0] for p in f.SETS["Jaeger"]]
    worn = [ap.load_frames(ORB + "Orbullom_Head.png", 1)[0]] + jaeger[1:]
    lx, ly = 452.0, 22 * 16 - 14.0
    speed = (2.0, 11.8)
    land_at = 34
    x0, y0 = lx - speed[0] * land_at, ly - speed[1] * land_at
    shake, man, took = 0.0, -30.0, None
    for t in range(258):
        if t < land_at:
            x, y = x0 + speed[0] * t, y0 + speed[1] * t
            trail = ([(x, y)] + trail)[:22]
            motes.append([x + rng.uniform(-12, 12), y + rng.uniform(-12, 12), -speed[0] * 0.12 + rng.uniform(-1, 1), -speed[1] * 0.12 + rng.uniform(-1, 1), 30, rng.random() < 0.33])
        elif t == land_at:
            x, y, shake = lx, ly, 9.0
            for k in range(40):
                a = math.tau * k / 40
                motes.append([lx, ly, math.cos(a) * 7, math.sin(a) * 3.2 - 1.6, 34, k % 3 == 0])
        elif took is None and rng.random() < 0.25:
            motes.append([lx + rng.uniform(-14, 14), ly - 10 + rng.uniform(-14, 14), rng.uniform(-0.3, 0.3), -rng.uniform(0.8, 2.4), 36, rng.random() < 0.33])
        if t > 70 and took is None:
            man = min(man + 4.2, lx - 30)
            if lx - man <= 34 + 4 and t > land_at + 30:
                took = t
        for m in motes:
            m[0] += m[2]
            m[1] += m[3]
            m[2] *= 0.95
            m[3] *= 0.95
            m[4] -= 1
        motes = [m for m in motes if m[4] > 0]
        shake *= 0.88
        if t % TPF:
            continue
        im = back.copy()
        im.alpha_composite(land.img.crop((0, 0, W, H)), (0, 0))
        lies = t >= land_at
        if took is None:
            my = y + (-10 + round(math.sin(t / 60 * 2) * 1.5) * 2 if lies else 0)
            if lies:
                up, beat = min(1.0, (t - land_at) / 40), 0.85 + 0.15 * math.sin(t / 60 * 2.3)
                for wide, tone, k in ((110, (30, 170, 120), 0.34), (30, (170, 255, 215), 0.42)):
                    high = int((1900 if wide == 110 else 1800) * up) // 2 * 2
                    if high > 8:
                        pillar = halo(wide, high, tone)
                        top = int(my - 780 * up - high / 2)
                        add(im, pillar.crop((0, max(0, -top), wide, min(high, H - top))), (int(x - wide / 2), max(0, top)), k * beat)
            else:
                for n in range(len(trail) - 1, -1, -1):
                    p = 1 - (n + 1) / 23
                    s = int(14 + 46 * p) // 2 * 2
                    tone = tuple(int(a + (b - a) * p) for a, b in zip((110, 50, 200), (60, 230, 160)))
                    add(im, halo(s, s, tone), (trail[n][0] - s / 2, trail[n][1] - s / 2), 0.5 * p)
            add(im, halo(120, 120, (40, 200, 140)), (x - 60, my - 60), 0.70)
            add(im, halo(190, 190, (110, 60, 210)), (x - 95, my - 95), 0.35)
            k = int(t / O["FrameTicks"]) % int(O["Frames"])
            blit(im, pic.crop((0, k * cell, 28, k * cell + 28)), round(x) - 14, round(my) - 14)
        if man > -30:
            foot = land.h[max(0, min(land.cols - 1, int(man // 16)))] * 16
            moving = took is None
            fr = 6 + int(man * 1.3 / 8) % 14 if moving else 0
            blit(im, ap.compose(*(jaeger if took is None else worn), fr, [0] * 20), int(man) - 20, foot + 2 - 58)
            if took is not None:
                globe(im, int(man), foot + 2 - 56 + 14, t, 0, max(0.0, 1 - (t - took) / 40))
        for mx, my2, _, _, life, violet in motes:
            s = 4 if life > 14 else 2
            c = (190, 120, 255) if violet else (110, 240, 180)
            add(im, Image.new("RGB", (s, s), c), (int(mx) // 2 * 2, int(my2) // 2 * 2), min(1.0, life / 14))
        if 4 < t < 104:
            words(im, W / 2, 14, "Something that is no star is falling in the east...", (120, 230, 180), 15)
        out = im.convert("RGB")
        if shake > 0.6:
            still = out.copy()
            out.paste(still, (0, int(shake * (1 if t // 3 % 2 else -1)) // 2 * 2))
        shots.append(out)
    g.SLACK["artifact-orbullom-star"] = 8
    g.save(shots, "artifact-orbullom-star", args, (300, 100, 620, 400))


# ================================================================================================
# the Rhino Helmet's bounce (RhinoHelmetPlayer, BouncedShot)
# ================================================================================================
@scene
def scene_bounce(args):
    R = consts("Content/Bosses/Bezorro/Items/BouncedShot.cs", "Content/Bosses/Bezorro/Items/RhinoHelmet.cs")
    Z, W, H, floor = 2, 360, 150, 112
    V = lambda n: sheet_vanilla(args, n)      # noqa: E731
    land = Land([7] * (W // 16 + 1), 10, V("Tiles_1"), None, 0.6)
    back = sky(W, H, (24, 20, 30), (52, 42, 54))
    RH = "Content/Bosses/Bezorro/Items/RhinoHelmet"
    parts = [ap.load_frames(p, 1)[0] for p in (RH + "_Head.png", os.path.join(args.vanilla, "Armor_Body_24.png"), os.path.join(args.vanilla, "Armor_Legs_2.png"))]
    horns, star, probe, laser = sheet(RH + "_Horns"), sheet("Content/Mechanist/Parry/ParryStar"), V("NPC_139"), V("Projectile_100")
    px, ex, ey = 84, 296, floor - 62
    shots, flying, backs, pops, sparks, clang, life, foe = [], [], [], [], [], None, 500, 400
    rng = random.Random(2)
    for t in range(228):
        ey = floor - 62 + math.sin(t * 0.05) * 7
        if t % 44 == 20 and t < 200:
            n = t // 44
            dx, dy = px + 6 - ex, floor - 30 - ey
            ln = math.hypot(dx, dy)
            flying.append([ex - 14, ey + 4, dx / ln * 9, dy / ln * 9, n in (1, 3)])
        for q in list(flying):
            q[0] += q[2]
            q[1] += q[3]
            if q[0] <= px + 14:
                flying.remove(q)
                life -= 30 if q[4] else 60
                pops.append([px - 6, floor - 60, 0, "30" if q[4] else "60", (255, 110, 100)])
                if q[4]:
                    dx, dy = ex - px, ey - (floor - 27)
                    ln = math.hypot(dx, dy)
                    v = min(R["MostSpeed"], max(R["LeastSpeed"], 9 * 1.15))
                    backs.append([px + 14, floor - 27 + 2, dx / ln * v, dy / ln * v, []])
                    clang = [px + 16, floor - 30, 0]
                    for _ in range(14):
                        a, s = math.atan2(dy, dx) + rng.uniform(-1.1, 1.1), rng.uniform(2, 6)
                        sparks.append([px + 14, floor - 28, math.cos(a) * s, math.sin(a) * s, 22])
        for b in list(backs):
            b[4] = ([(b[0], b[1])] + b[4])[:int(R["TrailLength"])]
            b[0] += b[2]
            b[1] += b[3]
            if b[0] >= ex - 10:
                backs.remove(b)
                foe -= 30                                                # 40 of the shot's 80, before its 20 armor
                pops.append([ex, ey - 22, 0, "30", (255, 200, 90)])
                for _ in range(10):
                    sparks.append([b[0], b[1], rng.uniform(-4, 4), rng.uniform(-4, 4), 18])
        for s in sparks:
            s[0] += s[2]
            s[1] += s[3]
            s[2] *= 0.92
            s[3] = s[3] * 0.92 + 0.05
            s[4] -= 1
        sparks = [s for s in sparks if s[4] > 0]
        for p in pops:
            p[1] -= 0.5
            p[2] += 1
        pops = [p for p in pops if p[2] < 40]
        if clang:
            clang[2] += 1
            clang = clang if clang[2] < R["ClangTicks"] else None
        if t % TPF:
            continue
        im = back.copy()
        im.alpha_composite(land.img.crop((0, 0, W, H)), (0, 0))
        blit(im, ap.compose(*parts, 0, [0] * 20), px - 20, floor + 2 - 58)
        blit(im, horns, px - 20 - 16, floor + 2 - 56 - 34)
        blit(im, probe.rotate(-math.degrees(math.atan2(floor - 30 - ey, px - ex)) + 180, Image.NEAREST), ex - 16, int(ey) - 16)
        for x, y, vx, vy, _ in flying:
            f.turned(im, laser, (1, 10), (x, y), math.atan2(vy, vx) + math.pi / 2)
            add(im, halo(24, 24, (230, 40, 60)), (x - 12, y - 12), 0.8)
        for x, y, vx, vy, was in backs:
            for n in range(len(was) - 1, -1, -1):
                p = 1 - (n + 1) / (len(was) + 1)
                s = int(14 + 26 * p) // 2 * 2
                add(im, halo(s, s, (255, 190, 70)), (was[n][0] - s / 2, was[n][1] - s / 2), 0.42 * p)
            add(im, halo(58, 58, (255, 190, 70)), (x - 29, y - 29), 0.75)
            f.turned(im, laser, (1, 10), (x, y), math.atan2(vy, vx) + math.pi / 2)
        if clang:
            k = int(clang[2] * R["StarFrames"] / R["ClangTicks"])
            blit(im, star.crop((k * 82, 0, k * 82 + 80, 80)), clang[0] - 40, clang[1] - 40)
        for x, y, _, _, left in sparks:
            s = 4 if left > 12 else 2
            add(im, Image.new("RGB", (s, s), (255, 200, 90)), (int(x) // 2 * 2, int(y) // 2 * 2), min(1.0, left / 12))
        big = im.convert("RGB").resize((W * Z, H * Z), Image.NEAREST).convert("RGBA")
        for x, y, age, s, c in pops:
            words(big, x * Z, y * Z, s, c, 20)
        words(big, 12, 10, "Life %d" % life, (255, 130, 120), 16, centre=False)
        shots.append(big.convert("RGB"))
    g.SLACK["artifact-rhino-bounce"] = 6
    g.save(shots, "artifact-rhino-bounce", args, (60, 60, 660, 280))


# ================================================================================================
# her last charge, her alone (Salamancer.CriticalFrame)
# ================================================================================================
def before(t):
    """The picture 0.79.0 showed at a tick of her charge."""
    return 119 + min(4, t // 22) if t < 106 else 124 + (t // 7 if t < 436 else t // 4) % 4 if t < 480 else 128 + (t - 480) // 3 % 3


def her(folder, tables, frame, plates):
    """All her layers, facing right, from the sheets in `folder`."""
    keep = f.BOSS, f.ST
    f.BOSS, f.ST = folder, tables
    try:
        im = Image.new("RGBA", (560, 400))
        for name in ("Far", "Body", "Near", "Glow", "Hot"):
            if name != "Hot" or plates:
                f.plane(im, name, frame, 280, 340, True, k=plates / f.PLATES if name == "Hot" else 1.0)
        for k in range(plates):
            f.plane(im, "Plate", frame, 280, 340, True, plate=k)
        return im
    finally:
        f.BOSS, f.ST = keep


@scene
def scene_motion(args):
    """The whole of it in one take, tick by tick from the recording: 0.79.0's pictures (--old: a folder with its sheets and rig data, as
    art/disposalfacility/previous/make_salamancer_art_0-79-0.py makes them) and these."""
    C = consts(f.BOSS + ".cs", f.BOSS + ".Fight.cs", f.BOSS + ".Plates.cs", f.BOSS + ".CriticalVisuals.cs")
    ticks = int(C["CriticalTicks"])
    rows = [(int(n["a"][1]), n["f"]) for r in f.rows_of("critical", args) for n in r["n"] if n["k"] == "Salamancer" and n["phase"] == "Critical"]
    rows = rows[:next(k for k, (t, _) in enumerate(rows) if t >= ticks + 24)]
    kinds = ([("Before", args.old + "/Salamancer", f.base.tables(args.old + "/SalamancerRigData.cs"), before)] if args.old else []) + [("Now", f.BOSS, f.ST, None)]
    cast, box, shown = [], None, [set() for _ in kinds]
    for t, frame in rows[::TPF]:
        plates = min(f.PLATES, t * f.PLATES // (ticks - 40))
        pair = []
        for n, (_, folder, tables, rule) in enumerate(kinds):
            q = rule(t) if rule else frame
            shown[n].add(q)
            im = f.cached(("her", n, q, plates), lambda: her(folder, tables, q, plates))
            b = im.getbbox()
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
            pair.append(im)
        cast.append((t, pair))
    x0, y0, x1 = (box[0] - 12) // 2 * 2, (box[1] - 30) // 2 * 2, (box[2] + 13) // 2 * 2
    W, H, floor = (x1 - x0) // 16 * 16 + 16, 340 - y0 + 34, 340 - y0
    land = Land([1] * (W // 16), 4, Image.open("Content/DisposalFacility/Tiles/RepositoryConcreteTile.png").convert("RGBA"), None, 0.6)
    back = sky(W, H, (10, 18, 17), (18, 32, 28), 6)
    back.alpha_composite(land.img, (0, floor - 18))
    shots = []
    for t, pair in cast:
        page = Image.new("RGB", (W * len(kinds) + 6 * (len(kinds) - 1), H), (12, 12, 16))
        for n, im in enumerate(pair):
            pic = back.copy()
            pic.alpha_composite(im.crop((x0, y0, x0 + W, y0 + H)))
            words(pic, 10, 8, kinds[n][0] if args.old else "", (236, 226, 190), 16, centre=False)
            words(pic, W - 10 - 84, 10, "time slows" if ticks - 18 <= t < ticks else "the light" if t >= ticks else "", (178, 240, 0), 14, centre=False)
            page.paste(pic.convert("RGB"), (n * (W + 6), 0))
        shots.append(page)
    print("pictures of her:", " / ".join("%s %d" % (k[0], len(s)) for k, s in zip(kinds, shown)), "in", len(rows), "ticks")
    g.SLACK["boss-salamancer-charge-movement"] = 5
    g.save(shots, "boss-salamancer-charge-movement", args, (0, 0, page.width, H))


def main():
    global FRAMES
    p = argparse.ArgumentParser()
    p.add_argument("--trace")
    p.add_argument("--vanilla", required=True)
    p.add_argument("--bench")
    p.add_argument("--only")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    p.add_argument("--old")
    args = p.parse_args()
    FRAMES = load_frames("art/templates/terrain_exposure.json")
    f.base.DATE = DATE
    f.base.ARGS = f.last.now.night.ARGS = args
    for name in (args.only.split(",") if args.only else ("waves", "orb", "star", "bounce")):
        (SCENES.get(name) or h.SCENES.get(name) or g.SCENES.get(name) or f.SCENES[name])(args)      # the older scenes too, with today's sheets


if __name__ == "__main__":
    main()
