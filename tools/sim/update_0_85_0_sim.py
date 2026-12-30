"""D5 proofs for Cogpunk 0.85.0: the Enchanted Cog's weapons reworked, and who is weak to what. Run from the repo root:

    python -P tools/sim/update_0_85_0_sim.py --vanilla DIR --trace DIR [--only look,wrench,bow,tome,launchers,weak] [--out DIR] [--contacts DIR]

--trace: what `tools/server-test --only runes --record` wrote (trace_rune_*.jsonl): the weapons are the mod's own code on a real server, drawn here tick by tick. --vanilla: vanilla's textures as
PNG (tools/fx-bench, mode xnb; its armor sheets as body_<n>.png or Armor_Body_<n>.png).

Writes docs/media/2026-12-28_*:
    weapon-cogwrench.png             the Runewrench before and the Cogwrench now, its wheel's pictures
    weapon-cogwrench.gif             slams on the ground, the wheel off along it and up a wall; the same in the air, at flying enemies
    weapon-runespring-bow.gif        coghead arrows among three; flaming ones at one alone; unholy ones through a row
    weapon-cogmancer.gif             the one great gear
    weapon-cog-launchers-bounce.gif  the Cog-launcher and the Runecog Launcher in the corner of a cave
    combat-weak-spots.gif            an arrow, lightning and a holy arrow at a slime, a machine and a dead man
Left out: sound, the world's light, part of the dust; the damage numbers rise as the game's do.
"""
import argparse
import importlib.util
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_83_0_sim as p  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_83_0_sim import CULT, RUNE, SL, Field, Sparks, V, add, big, blit, cached, cog, consts, fade, f, g, ghosts, last, load_trace, sheet, shine, turned, words  # noqa: E402

DATE, TPF = "2026-12-28", 3
W = consts(RUNE + "Cogwrench.cs", RUNE + "CogwrenchData.cs")
CREAM = (244, 226, 176)
CELL, SIZE = int(W["WheelCell"]), int(W["Size"])
HELD, LONG = round(CELL * 1.1 / 2) * 2, round(SIZE * 1.1)                       # as they are held: SwingPose.SwordScale
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "")] = fn
    return fn


def phase(x, a, b):
    return max(0.0, min(1.0, (x - a) / (b - a)))


# ---- who holds it ------------------------------------------------------------------------------------------------------------------------------------------------------
def wheel(k, lights=False):
    """A picture of the Cogwrench's wheel at the size it is held at."""
    def make():
        im = sheet(RUNE + "CogwrenchWheel" + ("_Glow" if lights else "")).crop((0, k * (CELL + 2), CELL, k * (CELL + 2) + CELL))
        return im.resize((HELD, HELD), Image.NEAREST)
    return cached(("wheel", k, lights), make)


def slammer(img, parts, done, amax, anim, cx, cy):
    """The Cogwrench in its slam: the wheel under the haft (CogwrenchWheelLayer), the arm over it, the smear behind."""
    ground = p.slam_ground()
    a = p.slam_angle(done, ground)
    frame = 1 if a < -1.6 else 2 if a < -0.5 else 3 if a < 0.35 else 4
    under, over = cached(("cult2", frame), lambda: ap.compose(*parts, frame, [0] * 20, face=False, split=True))
    blit(img, under, round(cx) - 20, round(cy) + 21 + 2 - 58)
    size = lambda n: cached(("cw", n), lambda: sheet(RUNE + n).resize((LONG, LONG), Image.NEAREST))      # noqa: E731
    if SL["HangEnd"] <= done < SL["ImpactAt"] + 1 / amax:
        for n, k in ((0.12, 3), (0.26, 2), (0.42, 1)):
            b = p.slam_angle(max(0.0, 1 - (anim + k) / amax), ground)
            if 1 - (anim + k) / amax >= SL["HangEnd"]:
                turned(img, size("Cogwrench"), (0, LONG), p.slam_corner(cx, cy, b), b + math.pi / 4, n)
    x, y = p.slam_corner(cx, cy, a)
    hx, hy = x + math.cos(a) * W["Hub"] * 1.1, y + math.sin(a) * W["Hub"] * 1.1
    away = done >= SL["ImpactAt"]
    runes, steel = (phase(done, W["RunesAt"], W["SteelAt"]), phase(done, W["SteelAt"], W["WholeAt"])) if away else (1.0, 1.0)
    k = 0 if away else int((34 * done ** 3 / W["WheelTurn"]) % 1 * 12)
    shine(img, hx, hy, 110, 0.20 * runes)
    if steel > 0:
        blit(img, fade(wheel(k), steel), round(hx) - HELD // 2, round(hy) - HELD // 2)
    if runes > 0:
        blit(img, fade(wheel(k, True), runes), round(hx) - HELD // 2, round(hy) - HELD // 2)
    turned(img, size("Cogwrench_Haft"), (0, LONG), (x, y), a + math.pi / 4)
    blit(img, over, round(cx) - 20, round(cy) + 21 + 2 - 58)


def wielder(img, kind, row, sx, sy):
    x, feet, _, anim, amax, rot = row["p"]
    cx, cy = sx(x), sy(feet) - 21
    parts = cached("cult", lambda: [ap.load_frames(q, 1)[0] for q in CULT])
    done = 1 - anim / max(1, amax)
    if anim > 0 and kind == "wrench":
        return slammer(img, parts, done, amax, anim, cx, cy)
    if anim > 0 and kind in ("launcher", "coglauncher"):
        gun = RUNE + "RunecogLauncher" if kind == "launcher" else "Content/Mechanist/Weapons/CogLauncher"
        return p.gunner(img, parts, gun, 2 if rot < -0.6 else 3, done, cx, cy, rot)
    frame = 0
    if anim > 0:
        frame = (1 if done < 0.33 else 2 if done < 0.55 else 3) if kind == "whip" else 2 if rot < -0.75 else 4 if rot > 0.6 else 3
    under, over = cached(("cult2", frame), lambda: ap.compose(*parts, frame, [0] * 20, face=False, split=True))
    blit(img, under, round(cx) - 20, round(cy) + 21 + 2 - 58)
    if anim > 0 and kind in ("bow", "tome"):
        name, pivot = ("RunespringBow", (4, 30)) if kind == "bow" else ("Cogmancer", (-6, 20))
        turned(img, sheet(RUNE + name), pivot, (cx, cy - 2), rot)
    blit(img, over, round(cx) - 20, round(cy) + 21 + 2 - 58)


# ---- what flies --------------------------------------------------------------------------------------------------------------------------------------------------------
ARROWS = {"WoodenArrowFriendly": None, "FireArrow": (255, 120, 30), "UnholyArrow": (150, 70, 220)}
SPIDERS = {"VenomSpider": "Projectile_390", "JumperSpider": "Projectile_391", "DangerousSpider": "Projectile_392"}


def draw_shot(img, args, q, trail, sx, sy, t, floor=9999):
    name, x, y, vx, vy, rot, a0, a1, l0, l1, left, me = q[:12]
    x, y = sx(x), sy(y)
    if name == "CogwrenchCog":
        k = min(1.0, left / 14)
        shine(img, x, y, 150, 0.36 * k)
        ghosts(img, trail, "Saw", 7, 0.22 * k)
        cog(img, x, y, rot, "Saw", k)
    elif name in ("RunespringCog", "RunespringTagCog"):
        shine(img, x, y, 60, 0.40)
        ghosts(img, trail, "Small", 9, 0.34)
        cog(img, x, y, rot, "Small")
    elif name in ARROWS:                                                          # CogheadArrow.PreDraw
        n = math.hypot(vx, vy) or 1
        ax, ay, turn = x - vx / n * 10, y - vy / n * 10, math.atan2(vy, vx) + math.pi / 2
        shine(img, ax, ay, 48, 0.30)
        if ARROWS[name]:
            shine(img, ax, ay, 40, 0.55, ARROWS[name])
        for k in (3, 2, 1):
            turned(img, sheet(RUNE + "CogheadArrow"), (7, 19), (ax - vx * 0.55 * k, ay - vy * 0.55 * k), turn, 0.26 - 0.07 * k)
        turned(img, sheet(RUNE + "CogheadArrow"), (7, 19), (ax, ay), turn)
        cog(img, ax, ay, (t + me * 7) * 0.42 * (1 if vx >= 0 else -1), "Head")
    elif name == "RunecogLauncherCog":
        hot = min(a0, 4) / 4
        shine(img, x, y, 78 + 26 * hot + 60 * l1, 0.34 + 0.16 * hot + 0.35 * l1)
        ghosts(img, trail, "Middle", 8, 0.24 + 0.12 * hot)
        cog(img, x, y, rot, "Middle")
    elif name == "CogLauncherCog":
        turned(img, sheet("Content/Scrap/Items/RustedCog"), (12, 12), (x, y), rot)
    elif name == "CogmancerGear":
        p.great_gear(img, x, y, a0, left)
    elif name in SPIDERS and y < floor:
        pic = V(args, SPIDERS[name])
        h = pic.height // 11
        k = 4 + t // 4 % 4 if abs(vx) + abs(vy) > 0.6 else 0
        im = cached(("spider", name, k, vx < 0), lambda: (lambda c: c if vx < 0 else c.transpose(Image.FLIP_LEFT_RIGHT))(pic.crop((0, k * h, pic.width, k * h + h - 2))))
        blit(img, im, round(x) - pic.width // 2, round(y) - h // 2)
    elif name == "RunespringWhipLash" and len(q) > 13:
        p.lash(img, [(sx(q[13][i]), sy(q[13][i + 1])) for i in range(0, len(q[13]), 2)], left)


def clip(args, kind, trace, view, note, walls=(), roof=None, start=0, length=None):
    """The pictures of one recorded scene: `view`: px left of the wielder, wide, high, px of ground under their feet; `roof`: (from, to) columns, how high its underside is."""
    rows = load_trace(args, "rune_" + trace)
    west, w, h, under = view
    x0, base = rows[0]["p"][0], rows[0]["p"][1]
    floor, left = h - under, int(x0) - west
    sx, sy = (lambda x: x - left), (lambda y: y - base + floor)
    field = Field(args, [{"p": [west]}], 0, w, h, floor, walls)
    sparks, trails, life, pops, shots, seen, old = Sparks(), {}, {}, [], [], {}, None
    zombie = V(args, "NPC_3").crop((0, 0, 38, 46))
    top = None
    if roof:
        a, b, high = roof
        x1, x2 = round((a - 100) * 16 + west - 8), round((b - 100) * 16 + west - 8)
        top = Image.new("RGBA", (w, max(1, floor - high * 16)))
        dirt = V(args, "Tiles_0").crop((18, 18, 34, 34)).point([int(v * 0.62) for v in range(256)] * 3 + list(range(256)))
        for x in range(max(-16, x1), min(w, x2), 16):
            for y in range(top.height - 16, -17, -16):
                top.paste(dirt, (x, y))
        ImageDraw.Draw(top).rectangle((max(0, x1), top.height - 2, x2, top.height), fill=(58, 40, 30, 255))
    for t, row in enumerate(rows):
        now = {(q[0], q[11]): q for q in row["q"]}
        px, py = sx(row["p"][0]), sy(row["p"][1]) - 21
        for key, q in seen.items():
            if key not in now and q[0] in ("CogwrenchCog", "RunespringCog", "RunespringTagCog", "RunecogLauncherCog", "CogLauncherCog"):
                if q[0] == "RunecogLauncherCog" and old is not None and row["steam"] > old:            # caught
                    for n in range(10):
                        c = math.tau * n / 10
                        sparks.burst(px + math.cos(c) * 34, py + math.sin(c) * 34, 1, 0.3, (-math.cos(c) * 3, -math.sin(c) * 3), 12)
                else:
                    sparks.burst(sx(q[1]), sy(q[2]), 14, 3.2)
        for key, q in now.items():
            trails[key] = ([(sx(q[1]), sy(q[2]))] + (trails.get(key, []) if key in seen else []))[:10]
            was = seen.get(key)
            if q[0] == "CogwrenchCog" and q[12] <= 0 and (q[8] > 0 or q[9] > 0):
                wall = q[8] > 0
                sparks.burst(sx(q[1]) + (22 if wall else 0), sy(q[2]) + (0 if wall else 22), 2, 0.9, (-1, 2.8) if wall else (-3.4, -1.8), 15)
            if q[0].endswith("LauncherCog") and was and q[6] > was[6]:
                sparks.burst(sx(q[1]), sy(q[2]), 10, 3.0)
            if q[0] in ("RunespringCog", "RunespringTagCog") and not was:
                sparks.burst(sx(q[1]), sy(q[2]), 8, 3.0)
            if ARROWS.get(q[0]) and t % 2 == 0:
                sparks.burst(sx(q[1]), sy(q[2]), 1, 0.7, (q[3] * 0.1, q[4] * 0.1 - 0.4), 16)
            if q[0] == "CogmancerGear" and 15 < q[10] < 61 and t % 2 == 0:
                c = sparks.rng.uniform(0, math.tau)
                sparks.burst(sx(q[1]) + math.cos(c) * 64, sy(q[2]) + math.sin(c) * 64, 1, 1.0, (-math.sin(c) * 2.8, math.cos(c) * 2.8), 16)
        seen = now
        row["n"] = [n for n in row["n"] if n[8] in {q[8] for q in rows[0]["n"]} and abs(n[1] - x0) < 2000]        # not what the wild sent by
        for n in row["n"]:
            was = life.get(n[8], n[4])
            if n[4] > was:
                pops.append([sx(n[1]) + (len(pops) % 3 - 1) * 9, sy(n[2]) - 52, 0, str(n[4] - was), (255, 196, 90)])
                sparks.burst(sx(n[1]), sy(n[2]) - 24, 6, 3.0)
            life[n[8]] = n[4]
        if old is not None and kind == "launcher" and 2.5 < row["steam"] - old < 4:
            pops.append([px, py - 40, 0, "+3 steam", (226, 232, 240)])
        old = row["steam"]
        sparks.tick()
        for q in pops:
            q[1] -= 0.7 if q[2] < 26 else 0
            q[2] += 1
        pops = [q for q in pops if q[2] < 40]
        if t % TPF or t < start or length and t >= start + length:
            continue
        im = field.frame()
        if top:
            im.alpha_composite(top, (0, 0))
        order = sorted(row["q"], key=lambda q: 0 if q[0] == "CogmancerGear" else 1)
        for q in order:
            if q[0] == "CogmancerGear":
                draw_shot(im, args, q, trails[(q[0], q[11])], sx, sy, t)
        for n in row["n"]:
            blit(im, zombie, round(sx(n[1])) - 19, round(sy(n[2])) + 4 - 46)
        for q in order:
            if q[0] == "RunespringWhipLash" or q[0] in SPIDERS:
                draw_shot(im, args, q, trails[(q[0], q[11])], sx, sy, t, floor)
        wielder(im, kind, row, sx, sy)
        for q in order:
            if q[0] not in ("CogmancerGear", "RunespringWhipLash") and q[0] not in SPIDERS:
                draw_shot(im, args, q, trails[(q[0], q[11])], sx, sy, t)
        sparks.draw(im)
        out = big(im, 2).convert("RGBA")
        for x, y, age, s, c in pops:
            words(out, x * 2, y * 2, s, c if age < 30 else tuple(v * 3 // 4 for v in c), 19)
        words(out, 16, 10, note, CREAM, 17, centre=False)
        shots.append(out.convert("RGB"))
    return shots


def stacked(clips):
    n = max(len(c) for c in clips)
    w, hs = max(c[0].width for c in clips), [c[0].height for c in clips]
    out = []
    for k in range(n):
        im, y = Image.new("RGB", (w, sum(hs) + 4 * (len(clips) - 1)), (18, 16, 24)), 0
        for c, h in zip(clips, hs):
            im.paste(c[min(k, len(c) - 1)], (0, y))
            y += h + 4
        out.append(im)
    return out


def write(args, shots, file, slack=9):
    g.SLACK[file] = slack
    g.save(shots, file, args, (20, 40, shots[0].width - 20, shots[0].height - 20))


@scene
def scene_wrench(args):
    write(args, stacked([clip(args, "wrench", "wrench", (80, 520, 200, 44), "Cogwrench: every blow tears its wheel loose, and it saws along the ground", ((126, 142, 5),)),
                         clip(args, "wrench", "wrench_air", (80, 520, 290, 30), "in the air it flies at the cursor instead")]), "weapon-cogwrench", 14)


@scene
def scene_bow(args):
    write(args, stacked([clip(args, "bow", "bow", (50, 500, 190, 40), "Runespring Bow, Wooden Arrows: a cog leaps off everybody they strike"),
                         clip(args, "bow", "bow_fire", (50, 500, 190, 40), "Flaming Arrows still burn; with nobody else about, the cog falls back on the same one"),
                         clip(args, "bow", "bow_unholy", (50, 500, 190, 40), "Unholy Arrows go through all three: a cog off each")]), "weapon-runespring-bow", 14)


@scene
def scene_tome(args):
    write(args, clip(args, "tome", "tome", (60, 460, 210, 46), "Cogmancer: one great gear"), "weapon-cogmancer")


@scene
def scene_launchers(args):
    corner = dict(walls=((122, 126, 11),), roof=(104, 126, 12))
    write(args, stacked([clip(args, "coglauncher", "coglauncher", (70, 460, 256, 26), "Cog-launcher: off enemies as off walls", **corner),
                         clip(args, "launcher", "launcher", (70, 460, 256, 26), "Runecog Launcher: aimed anew at every bounce, and yours to catch", **corner)]), "weapon-cog-launchers-bounce", 14)


# ---- the Cogwrench, still ----------------------------------------------------------------------------------------------------------------------------------------------
@scene
def scene_look(args):
    path = "art/cogcultists/runecog/previous/make_runecog_weapons_art_0-84-1.py"
    spec = importlib.util.spec_from_file_location("runewrench", path)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    n1 = SIZE // 2
    was, now = old.wrench().image(), sheet(RUNE + "Cogwrench").resize((n1, n1), Image.NEAREST)
    im = Image.new("RGBA", (1180, 760), (34, 32, 46, 255))
    ImageDraw.Draw(im).rectangle((0, 470, 1180, 760), fill=(150, 178, 205, 255))
    blit(im, was.resize((was.width * 5, was.height * 5), Image.NEAREST), 40, 200)
    blit(im, now.resize((n1 * 8, n1 * 8), Image.NEAREST), 330, 70)
    blit(im, now.resize((SIZE, SIZE), Image.NEAREST), 800, 70)
    haft = sheet(RUNE + "Cogwrench_Haft")
    blit(im, haft.resize((haft.width * 2, haft.height * 2), Image.NEAREST), 920, 200)
    for n, (x, s, size) in enumerate(((135, "the Runewrench", 20), (526, "the Cogwrench", 24), (849, "at the game's size", 15), (1018, "its haft alone", 15))):
        words(im, x, (20, 20, 40, 180)[n], s, CREAM, size)
    for k in range(6):
        pic = sheet(RUNE + "CogwrenchWheel").crop((0, k * 2 * (CELL + 2), CELL, k * 2 * (CELL + 2) + CELL))
        blit(im, pic.resize((CELL * 2, CELL * 2), Image.NEAREST), 48 + k * 188, 550)
    words(im, 590, 490, "its wheel, six of the twelve pictures it spins and rolls in", CREAM, 18)
    out = os.path.join(args.out, "%s_weapon-cogwrench.png" % DATE)
    im.convert("RGB").save(out, optimize=True)
    print("wrote", out, im.size)


# ---- weak spots --------------------------------------------------------------------------------------------------------------------------------------------------------
@scene
def scene_weak(args):
    Z, w, h = 3, 300, 150
    back = last.sky(w, h, (40, 44, 78), (104, 96, 124), 5)
    ImageDraw.Draw(back).rectangle((0, h - 26, w, h), fill=(70, 58, 52, 255))
    slime = V(args, "NPC_1")
    slime = slime.crop((0, 0, slime.width, slime.height // 2 - 2))
    slime = Image.merge("RGBA", [c.point([int(v * k) for v in range(256)]) for c, k in zip(slime.split()[:3], (0.42, 0.66, 1.0))] + [slime.getchannel("A")])
    foes = ((slime, "a slime", ()), (V(args, "NPC_139"), "a machine", (1,)), (V(args, "NPC_3").crop((0, 0, 38, 46)), "the undead", (2,)))
    bolt = V(args, "Projectile_731")
    shots = [(V(args, "Projectile_1"), "an arrow", None), (bolt.crop((0, 0, bolt.width, bolt.height // max(1, round(bolt.height / 20)))), "Thunder Zapper", (110, 210, 255)), (V(args, "Projectile_91"), "Holy Arrow", (226, 220, 255))]
    sparks, pops, out = [], [], []
    rng = p.random.Random(4)
    for t in range(3 * 66):
        n, k = divmod(t, 66)
        im = back.copy()
        for i, (pic, _, weak) in enumerate(foes):
            x = 52 + i * 98
            y = h - 26 - pic.height // 2 - (22 if i == 1 else 0)
            blit(im, pic, x - pic.width // 2, y - pic.height // 2)
            if k < 24:
                s, c = shots[n][0], shots[n][2]
                d = (24 - k) * 5
                sx, sy = x - d * 0.62, y - d * 0.78
                if c:
                    shine(im, sx, sy, 34, 0.7, c)
                turned(im, s, (s.width / 2, 6), (sx, sy), math.atan2(0.78, 0.62) + math.pi / 2)
            if k == 24:
                more = n in weak
                pops.append([x, y - pic.height // 2 - 12, 0, "120" if more else "100", (150, 226, 255) if more and n == 1 else (214, 206, 255) if more else (255, 196, 90), more])
                for _ in range(26 if more else 5):
                    a, v = rng.uniform(0, math.tau), rng.uniform(0.5, 3.4)
                    sparks.append([x + rng.uniform(-10, 10), y + rng.uniform(-12, 12), math.cos(a) * v, math.sin(a) * v, rng.uniform(12, 26), (110, 214, 255) if n == 1 else (236, 232, 255) if n == 2 else (200, 180, 160)])
        for s in sparks:
            s[0], s[1], s[2], s[3], s[4] = s[0] + s[2], s[1] + s[3], s[2] * 0.92, s[3] * 0.92, s[4] - 1
            if s[4] > 0:
                add(im, Image.new("RGB", (2, 2), s[5]), (int(s[0]) // 2 * 2, int(s[1]) // 2 * 2), min(1.0, s[4] / 10))
        sparks = [s for s in sparks if s[4] > 0]
        for q in pops:
            q[1] -= 0.45 if q[2] < 24 else 0
            q[2] += 1
        pops = [q for q in pops if q[2] < 40]
        if t % TPF:
            continue
        pic = big(im, Z).convert("RGBA")
        for x, y, age, s, c, more in pops:
            words(pic, x * Z, y * Z, s, c, 34 if more else 24)
        for i, (_, name, _) in enumerate(foes):
            words(pic, (52 + i * 98) * Z, h * Z - 44, name, (226, 214, 190), 19)
        words(pic, w * Z // 2, 12, shots[n][1], CREAM, 24)
        out.append(pic.convert("RGB"))
    write(args, out, "combat-weak-spots", 6)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--vanilla", required=True)
    a.add_argument("--trace", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--out", default="docs/media")
    a.add_argument("--contacts", default="")
    args = a.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    f.base.DATE = DATE
    for n in (args.only.split(",") if args.only else SCENES):
        SCENES[n](args)


if __name__ == "__main__":
    main()
