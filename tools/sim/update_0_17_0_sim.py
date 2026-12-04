"""D5 proofs for the 0.17.0 batch (2026-12-04), from the real sprites and the constants parsed out of the C# files. Pure PIL.
Run from the repo root:

    python -P tools/sim/update_0_17_0_sim.py [--only recoil,bag,water,items]

Writes to docs/media/:
    2026-12-04_weapons-gun-recoil.gif       the Sheriff's Revolver firing at its use time: before (0.16: the flip added to the
              held rotation every tick of the use, as GunRecoilGlobalItem.UseStyle did, so it piled up) and after (0.17: the flip
              an offset taken back off before the next tick, GunRecoilPlayer.PreUpdate, with the gentler profile); the curve is
              GunRecoilPlayer.CurrentAmount, the profiles the ones each weapon registers.
    (the Scrap Launcher's kick: tools/sim/trashtr0m_loot_sim.py --date 2026-12-04 --only launcher, one proof a weapon)
    2026-12-04_weapon-bag-of-cogs.gif       bursts of five cogs of random sizes (BagOfCogsCog: its sheet, sizes, damage and speed
              factors, gravity, bounces), bouncing off the floor and a wall, breaking on a dummy with their damage and "Tetanus".
    2026-12-04_water-reflection.gif         a lakeshore built of tiles: WaterReflection's map built from the tiles as the C# builds
              it (water only: the lava pool beside it gets nothing) and WaterReflection.fx re-evaluated per 2 px cell (the
              surface from the map, the squash, the ripples, the depth fade, the edge fade, the tint).
    2026-12-04_items-0-17-0.png             the Bag of Cogs and its five cogs at 4x over a dark and a light background.

A simulation: no lighting, a stand-in world (flat tiles), no netcode; the shader is re-evaluated in Python.
"""
import argparse
import math
import os
import random
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_16_0_sim as U  # noqa: E402  (the 0.16 sim's readers and drawing helpers)

OUT = "docs/media/"
TPF = 3


def recoil_curve(u):
    """GunRecoilPlayer.CurrentAmount's curve (kickScale 1)."""
    snap = 0.18
    if u < snap:
        s = u / snap
        return 1 - (1 - s) ** 3
    w = (u - snap) / (1 - snap)
    return (1 - w) ** 2 * (1 + 0.6 * w)


PROFILE_RE = r"GunRecoil\.Register\(Type, kickBackPx: ([\d.]+)f, kickUpRadians: ([\d.]+)f, durationTicks: (\d+)\)"


def registered_profile(text):
    m = re.search(PROFILE_RE, text)
    return float(m.group(1)), float(m.group(2)), int(m.group(3))


def git_source(path):
    return subprocess.run(["git", "show", "HEAD:" + path], capture_output=True, check=True).stdout.decode("utf-8")


def rotate_about(img, pivot, deg):
    """img turned `deg` degrees counter-clockwise (the barrel up, facing right) and where `pivot` lands in the result."""
    out = img.rotate(deg, resample=Image.NEAREST, expand=True)
    a = math.radians(deg)
    dx, dy = pivot[0] - img.width / 2, pivot[1] - img.height / 2
    return out, (out.width / 2 + dx * math.cos(a) + dy * math.sin(a), out.height / 2 - dx * math.sin(a) + dy * math.cos(a))


def scene_recoil(font, small):
    path = "Content/OldBrassTown/Weapons/SheriffsRevolver.cs"
    gun = U.load("Content/OldBrassTown/Weapons/SheriffsRevolver.png")
    use = int(U.consts(path)["UseTime"])
    new_profile = registered_profile(U.source(path))
    old_profile = registered_profile(git_source(path))               # 0.16's registration, as committed
    W, H, floor = 440, 170, 140
    frames = []
    shots = 4
    rot_old = 0.0
    peak_old = sum(old_profile[1] * recoil_curve(t / old_profile[2]) for t in range(min(use, old_profile[2])))
    for tick in range(use * shots + 12):
        t_in = tick % use
        shooting = tick < use * shots
        if t_in == 0:
            rot_old = 0.0                                           # vanilla sets the aim again at each shot (ItemCheck_Shoot)
        amt_old = recoil_curve(t_in / old_profile[2]) if t_in < old_profile[2] else 0.0
        rot_old += old_profile[1] * amt_old                         # 0.16: added to itemRotation every tick of the use
        amt_new = recoil_curve(t_in / new_profile[2]) if t_in < new_profile[2] else 0.0
        rot_new = new_profile[1] * amt_new                          # 0.17: an offset over the aim, taken off before the next tick
        if tick % TPF:
            continue
        img = Image.new("RGBA", (W, H), (40, 52, 80, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([0, floor, W, H], fill=(70, 50, 38, 255))
        d.rectangle([0, floor, W, floor + 3], fill=(84, 150, 60, 255))
        for k, (title, rot, amt, prof, lift) in enumerate((("BEFORE (0.16): the flip piled up", rot_old, amt_old, old_profile, 1.25),
                                                           ("AFTER (0.17): an offset, gentler", rot_new, amt_new, new_profile, 1.0))):
            cx = 70 + k * 220
            U.put_player(img, cx, floor, True)
            if shooting:
                g, piv = rotate_about(gun, (4 + 4, gun.height / 2), math.degrees(rot))   # the grip: HoldoutOffset 4 px in
                kick = prof[0] * amt
                hx = cx + 4 - math.cos(rot) * kick
                hy = floor - 26 + math.sin(rot) * kick - lift * amt
                U.blit(img, g, round(hx - piv[0]), round(hy - piv[1]))
            U.text(img, (cx - 60, 8), title, small, (223, 185, 78))
            U.text(img, (cx - 60, 24), "barrel up %2.0f deg" % math.degrees(rot), small)
        U.text(img, (8, H - 16), "Sheriff's Revolver, a shot every %d ticks (before: up to %.0f deg)" % (use, math.degrees(peak_old)), small,
               (190, 196, 205))
        frames.append(img)
    U.save_gif(frames, OUT + "2026-12-04_weapons-gun-recoil.gif", ms=50, scale=2)


def scene_bag(font, small):
    ck = U.consts("Content/Dungeon/Weapons/BagOfCogsCog.cs")
    bk = U.consts("Content/Dungeon/Weapons/BagOfCogs.cs")
    sheet = U.load("Content/Dungeon/Weapons/BagOfCogsCog.png")
    item = U.load("Content/Dungeon/Weapons/BagOfCogs.png")
    cells = [sheet.crop((s * int(ck["Stride"]), 0, s * int(ck["Stride"]) + int(ck["Cell"]), int(ck["Cell"]))) for s in range(int(ck["Sizes"]))]
    src = U.source("Content/Dungeon/Weapons/BagOfCogsCog.cs")
    diam = [int(v) for v in re.search(r"Diameter = \{([^}]*)\}", src).group(1).split(",")]
    piv = [float(v.strip().rstrip("f")) for v in re.search(r"Pivot = \{([^}]*)\}", src).group(1).split(",")]
    W, H, floor, wall = 520, 220, 190, 470
    base = Image.new("RGBA", (W, H), (34, 40, 58, 255))
    d = ImageDraw.Draw(base)
    d.rectangle([0, floor, W, H], fill=(70, 66, 78, 255))
    d.rectangle([wall, 0, W, H], fill=(70, 66, 78, 255))
    for yy in range(0, floor, 16):
        d.line([wall, yy, W, yy], fill=(56, 52, 64, 255))
    dummy = (330, floor)
    rnd = random.Random(17)
    tet = U.consts("Content/Bosses/TrashTr0m/Weapons/Tetanus.cs") if os.path.exists("Content/Bosses/TrashTr0m/Weapons/Tetanus.cs") else {"DebuffTicks": 120}
    cogs, texts = [], []
    hits, tetanus_until = 0, -1
    frames = []
    px, hand = 60, (80, floor - 26)
    for tick in range(int(bk["UseTime"]) * 3 + 70):
        if tick % int(bk["UseTime"]) == 0 and tick < int(bk["UseTime"]) * 3:
            aim = math.atan2(-0.35, 1.0)
            for c in range(int(bk["Cogs"])):
                s = rnd.randrange(int(ck["Sizes"]))
                scale = 0.5 + 0.25 * s
                speed = bk["ShootSpeed"] * (1.25 - 0.5 * (scale - 0.5)) * rnd.uniform(0.93, 1.07)
                a = aim + (c - (bk["Cogs"] - 1) * 0.5) * (bk["Spread"] / (bk["Cogs"] - 1)) + rnd.uniform(-0.04, 0.04)
                cogs.append({"x": hand[0] + math.cos(aim) * 18, "y": hand[1] + math.sin(aim) * 18, "vx": math.cos(a) * speed, "vy": math.sin(a) * speed, "s": s, "b": 0, "rot": 0.0})
        for c in cogs:
            c["vy"] = min(c["vy"] + ck["Gravity"], ck["MaxFallSpeed"])
            c["x"] += c["vx"]
            c["y"] += c["vy"]
            r = diam[c["s"]] * 0.4
            c["rot"] += ck["SpinSpeed"] / (0.5 + 0.25 * c["s"]) * (1 if c["vx"] >= 0 else -1)
            hit_wall = False
            if c["y"] + r > floor:
                c["y"], c["vy"], hit_wall = floor - r, -c["vy"] * ck["BounceDamping"], True
            if c["x"] + r > wall:
                c["x"], c["vx"], hit_wall = wall - r, -c["vx"] * ck["BounceDamping"], True
            if hit_wall:
                c["b"] += 1
                if c["b"] > ck["MaxBounces"]:
                    c["dead"] = True
            if abs(c["x"] - dummy[0]) < 12 + r and dummy[1] - 44 < c["y"] < dummy[1]:
                dmg = round(bk["Damage"] * (0.5 + 0.25 * c["s"]))     # BagOfCogsCog.DamageFor (vanilla's +-15% spread aside)
                texts.append([dummy[0] - 34 + (hits % 5) * 16, dummy[1] - 58 - (hits % 2) * 12, "%d" % dmg, tick])
                hits += 1
                tetanus_until = tick + int(tet["DebuffTicks"])
                c["dead"] = True
        cogs = [c for c in cogs if not c.get("dead") and c["x"] > -40]
        if tick % TPF:
            continue
        img = base.copy()
        U.put_player(img, px, floor, True)
        U.blit(img, item, hand[0] - 8, hand[1] - 16)
        dd = ImageDraw.Draw(img)
        dd.rectangle([dummy[0] - 10, dummy[1] - 44, dummy[0] + 10, dummy[1]], fill=(150, 120, 80, 255), outline=(90, 58, 23, 255))
        for c in cogs:
            pv = piv[c["s"]]                                       # BagOfCogsCog.PreDraw: turned about the cog's own centre
            spr = cells[c["s"]].rotate(-math.degrees(c["rot"]), resample=Image.NEAREST, center=(pv, pv))
            U.blit(img, spr, round(c["x"] - pv), round(c["y"] - pv))
        for t in texts:
            age = tick - t[3]
            if age < 40:
                U.text(img, (int(t[0]), int(t[1]) - age // 3), t[2], small)
        if tick < tetanus_until:
            U.text(img, (dummy[0] - 26, dummy[1] - 96), "TETANUS %.1fs" % ((tetanus_until - tick) / 60), small, (255, 150, 90))
        U.text(img, (8, 6), "BAG OF COGS: 5 rusted cogs a burst (15 mana), sizes x0.5-x1.5: damage up, speed down", small)
        U.text(img, (8, 22), "gravity, 3 bounces, Tetanus on every hit", small, (223, 185, 78))
        frames.append(img)
    U.save_gif(frames, OUT + "2026-12-04_weapon-bag-of-cogs.gif", ms=50, scale=2)


# --- the water reflection (the C#'s map and the shader re-evaluated) ----------------------------------------------------
LAKE = (
    "..............................",
    "..............................",
    "..............................",
    "..............................",
    "..............................",
    "..............................",
    "...............TTTTTTTT.......",
    "..............TTTTTTTTTT......",
    "....................|.........",
    "##########====......##.....###",
    "##########wwwwwwwwww##lllll###",
    "###########wwwwwwwww##lllll###",
    "############wwwwwwww###lll####",
    "############wwwwwww###########",
    "#############wwwww############",
    "##############################",
)


def lake_scene():
    """The world image a scene filter would get (no reflections) and the liquid per tile (255: water fill, -1: lava)."""
    rows, cols = len(LAKE), len(LAKE[0])
    W, H = cols * 16, rows * 16
    scene = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(scene)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(96 + 70 * t), int(150 + 50 * t), int(214 + 20 * t), 255))
    for cx, cy in ((90, 70), (300, 96), (410, 60)):
        for ox, oy, rr in ((0, 0, 14), (14, 4, 11), (-14, 5, 10), (6, -6, 10)):
            d.ellipse([cx + ox - rr, cy + oy - rr, cx + ox + rr, cy + oy + rr], fill=(236, 242, 248, 255))
    fill = {}
    for j, row in enumerate(LAKE):
        for i, ch in enumerate(row):
            x, y = i * 16, j * 16
            if ch == "#":
                d.rectangle([x, y, x + 15, y + 15], fill=(118, 84, 54, 255))
                d.rectangle([x + 3, y + 9, x + 5, y + 11], fill=(96, 66, 44, 255))
                if j == 0 or LAKE[j - 1][i] != "#":
                    d.rectangle([x, y, x + 15, y + 3], fill=(84, 156, 62, 255))
            elif ch == "T":
                d.rectangle([x, y, x + 15, y + 15], fill=(50, 122, 62, 255))
                d.rectangle([x + 2, y + 2, x + 7, y + 5], fill=(78, 160, 74, 255))
            elif ch == "|":
                d.rectangle([x + 4, y, x + 11, y + 15], fill=(112, 72, 42, 255))
                d.rectangle([x + 4, y, x + 5, y + 15], fill=(140, 96, 58, 255))
            elif ch == "=":
                d.rectangle([x, y, x + 15, y + 5], fill=(164, 112, 64, 255))
                d.rectangle([x, y + 5, x + 15, y + 5], fill=(110, 70, 40, 255))
                if i % 2 == 0:
                    d.rectangle([x + 6, y + 6, x + 9, y + 15], fill=(110, 70, 40, 255))
            elif ch == "w":
                fill[(i, j)] = 200 if (j == 0 or LAKE[j - 1][i] != "w") else 255
            elif ch == "l":
                fill[(i, j)] = -1
    U.put_player(scene, 12 * 16, 9 * 16, True)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(layer)
    for (i, j), f in fill.items():
        x, y = i * 16, j * 16
        if f < 0:
            top = y + 3 if LAKE[j - 1][i] != "l" else y
            wd.rectangle([x, top, x + 15, y + 15], fill=(236, 104, 36, 255))
            if top != y:
                wd.rectangle([x, top, x + 15, top + 1], fill=(255, 176, 64, 255))
        else:
            top = y + int((1 - f / 255) * 16)
            wd.rectangle([x, top, x + 15, y + 15], fill=(40, 92, 204, 128))
    scene.alpha_composite(layer)
    return scene, fill


def reflect(base, fill, strength, time, reach, squash, tint):
    """WaterReflection.fx per 2 px cell: the map (water only, the depth below the surface tile, that tile's fill) as
    WaterReflection.Build makes it, then the mirror, ripples, fades and tint."""
    W, H = base.size

    def water_at(px, py):
        i, j = int(px // 16), int(py // 16)
        f = fill.get((i, j), 0)
        if f <= 0:
            return None
        depth, jj = 0, j
        while fill.get((i, jj - 1), 0) > 0:
            jj -= 1
            depth += 1
        return f / 255.0, depth, fill[(i, jj)] / 255.0

    img = base.copy()
    sp, dp = base.load(), img.load()
    for (i, j) in fill:
        for gy in range(j * 16, j * 16 + 16, 2):
            for gx in range(i * 16, i * 16 + 16, 2):
                wx, wy = gx + 1.0, gy + 1.0
                w = water_at(wx, wy)
                if w is None:
                    continue
                f, depth, top_fill = w
                row = math.floor(wy / 16)
                surface = (row - depth) * 16 + (1 - top_fill) * 16
                if wy < row * 16 + (1 - f) * 16:
                    continue
                below = wy - surface
                fade = max(0.0, min(1.0, 1 - below / reach))
                if fade <= 0:
                    continue
                wob = math.sin(wy * 0.31 + time * 2.1) * math.sin(wx * 0.045 + time * 0.9)
                mx = math.floor((wx + wob * (1 + below * 0.03) * 2.0) / 2) * 2 + 1
                my = math.floor((surface - below * squash - 2.0) / 2) * 2 + 1
                if my < 0 or mx < 0 or mx >= W or water_at(mx, my) is not None:
                    continue
                edge = min(1.0, my / H * 24) * min(1.0, mx / W * 24) * min(1.0, (1 - mx / W) * 24)
                a = strength * fade * fade * edge
                r0 = sp[int(mx), int(my)]
                for X, Y in ((gx, gy), (gx + 1, gy), (gx, gy + 1), (gx + 1, gy + 1)):
                    s0 = sp[X, Y]
                    dp[X, Y] = tuple(int(s0[c] + (r0[c] * tint[c] - s0[c]) * a) for c in range(3)) + (255,)
    return img


def scene_water(font, small):
    wr = U.consts("Core/Visuals/WaterReflection.cs")
    reach, squash = wr["ReachTiles"] * 16.0, wr["Squash"]
    m = re.search(r"Tint = new\(([\d.]+)f, ([\d.]+)f, ([\d.]+)f\)", U.source("Core/Visuals/WaterReflection.cs"))
    tint = tuple(float(v) for v in m.groups())
    m = re.search(r"DefaultValue\(([\d.]+)f\)\][^;]*?public float WaterReflectionStrength;", U.source("Core/Configs/CogpunkClientConfig.cs"), re.S)
    default = float(m.group(1))
    base, fill = lake_scene()
    frames = []
    phases = (("OFF", 0.0, 8), ("ON: the default strength, %d%%" % round(default * 100), default, 36),
              ("ON: the slider at 100%", 1.0, 36))
    tick = 0
    for label, strength, n in phases:
        for _ in range(n):
            img = reflect(base, fill, strength, tick / 60.0, reach, squash, tint) if strength > 0 else base.copy()
            U.text(img, (6, 4), "WATER REFLECTIONS: the world above mirrored in the water, rippling, fading with depth", small)
            U.text(img, (6, 20), "water only: the lava pool on the right gets none", small, (190, 196, 205))
            U.text(img, (6, 36), label, small, (223, 185, 78))
            frames.append(img)
            tick += TPF
    U.save_gif(frames, OUT + "2026-12-04_water-reflection.gif", ms=50, scale=2)


def scene_items(font, small):
    parts = [("Bag of Cogs", U.load("Content/Dungeon/Weapons/BagOfCogs.png")),
             ("its cogs (x0.5 to x1.5)", U.load("Content/Dungeon/Weapons/BagOfCogsCog.png"))]
    sc = 4
    W = sum(p.width * sc + 30 for _, p in parts) + 30
    Hh = max(p.height for _, p in parts) * sc + 44
    img = Image.new("RGBA", (W, Hh * 2), (0, 0, 0, 255))
    for row, bg in enumerate(((30, 30, 36), (196, 214, 232))):
        img.paste(Image.new("RGBA", (W, Hh), bg + (255,)), (0, row * Hh))
        x = 30
        for name, p in parts:
            img.alpha_composite(p.resize((p.width * sc, p.height * sc), Image.NEAREST), (x, row * Hh + 34))
            if row == 0:
                U.text(img, (x, 8), name, small)
            x += p.width * sc + 30
    img.save(OUT + "2026-12-04_items-0-17-0.png")
    print("wrote", OUT + "2026-12-04_items-0-17-0.png")


SCENES = {"recoil": scene_recoil, "bag": scene_bag, "water": scene_water, "items": scene_items}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(SCENES))
    a = ap.parse_args()
    font = ImageFont.truetype(U.FONT, 14)
    small = ImageFont.truetype(U.FONT, 11)
    for name in a.only.split(","):
        SCENES[name.strip()](font, small)


if __name__ == "__main__":
    main()
