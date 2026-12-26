"""D5 proofs for the 0.16.0 batch (2026-12-03), from the real sprites and the constants parsed out of the C# files. Pure PIL
(no numpy on this machine). Run from the repo root:

    python -P tools/sim/update_0_16_0_sim.py [--only prism,missile,cloud,spawns,poster,research,star,aura,items]

Writes to docs/media/:
    2026-12-03_boss-fungimancer-prism.gif     the prism, Fungimancer.UpdateBoss's Prism branch replayed: he stops, raises his arms
              (BodyFrame), his rainbow eyes (Fungimancer_PrismEyes.png) run; four PrismVolley combs (pattern, start across)
              at 1, 3, 5 and 7 s: the telegraph's dashed lines flowing from the beams' side, the sweep, the burn, the fade; two
              players, one stepping into a safe lane each telegraph, one standing still and hit where PrismVolley.HitsBox
              says (ported). The beams are drawn as the shader does (three flat bands on the 2 px grid, added).
    2026-12-03_boss-fungimancer-missile-blast.gif  the mushroom missile: hung at the hand, fired, bursting on the player it
              meets (the server's touch test with HitSlack), then a second one bouncing off three walls and bursting on the
              fourth, then a third's fuse (FuseTicks: slowing, flashing, the dashed ember ring of the blast's reach); the
              blast is MushroomBlast.png's six frames at Dynamite's 250 x 250 reach.
    2026-12-03_boss-fungimancer-spore-cloud.gif  the spore cloud before (the 0.15 sheet from git: 6 frames of 15 ticks at
              85%) and after (15 frames of 6 ticks at 55%), over the mushroom biome with a player behind each (the gas).
    2026-12-03_boss-fungimancer-spawn-fixes.gif  a cave: the rain's columns climbed from the player's head (Fungimancer.OpenFall
              ported, tile by tile: rejected where the ceiling is too low or the rock is in the way, accepted where it opens
              RainMinFall tiles), the mushrooms appearing in open air and drifting down to burst; and an orbit ring through the
              rock hatching toads, each set down in the nearest open box (SpawnSpots.TryFindClear ported).
    2026-12-03_secrets-wanted-poster.gif    a town NPC's house: the poster on its wall, the brass marker bobbing over it (its
              frames and bob as WantedPosterTile.SpecialDraw), the player walking up and taking it down, the chat lines.
    2026-12-03_research-trio-parada-dura.png  the Secrets tab's node: discovered ("Last seen at: Coghaven") and completed
              (the green check of ResearchTreeView.DrawCheck, the "Completed!" line).
    2026-12-03_items-star-of-honor.gif      the Star of Honor: floating behind the head, flying at a bandit (its spin frames and
              trail), lodging where it struck, shots near it doing 20% more, the bandit's death, the star coming back.
    2026-12-03_artifact-aura.gif            an artifact on the ground: floating (its bob), its bloom (ArtifactBloom.fx) and the
              scene filter's bend (ArtifactAura.fx), both evaluated per 2 px cell in Python from the shaders' own formulas.
    2026-12-03_items-0-16-0.png             the new sprites at 4x over a dark and a light background.

A simulation: no lighting, a stand-in world (flat tiles, rectangles), no netcode; the shaders are re-evaluated in Python.
"""
import argparse
import io
import math
import os
import random
import re
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = "docs/media/"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF = 3
FB = "Content/Bosses/Fungimancer/"


# --- reading the C# -----------------------------------------------------------------------------------------------------
def source(path):
    return open(path, encoding="utf-8").read()


def class_body(text, name):
    m = re.search(r"class\s+" + name + r"\b", text)
    body = text[m.start():]
    nxt = re.search(r"\n\s*public\s+(?:sealed\s+|static\s+)?class\s+", body[10:])
    return body[:nxt.start() + 10] if nxt else body


def consts(path, cls=None, seed=None):
    """`const int/float NAME = value` (comma lists too) from a file or one class of it, evaluated in order (`seed`: names
    another file defines, such as a generated data file's)."""
    text = source(path)
    if cls:
        text = class_body(text, cls)
    out = {"Pi": math.pi}
    out.update(seed or {})
    for m in re.finditer(r"const (?:int|float|double) ([^;]+);", text):
        for part in m.group(1).split(","):
            if "=" not in part:
                continue
            k, v = (x.strip() for x in part.split("=", 1))
            v = re.sub(r"//.*", "", v)
            v = re.sub(r"(\d+(?:\.\d+)?)f\b", r"\1", v)
            v = re.sub(r"\b[A-Za-z_]\w*\.([A-Za-z_]\w*)\b", r"\1", v)
            try:
                out[k] = eval(v, {}, dict(out))
            except Exception:
                pass
    return out


def ints(path):
    return {k: int(v) for k, v in re.findall(r"\b(\w+) = (-?\d+)\b", source(path))}


def arrays(path):
    out = {}
    for m in re.finditer(r"static readonly (?:int|short|sbyte|byte)\[\] (\w+) = \{([^}]*)\};", source(path)):
        out[m.group(1)] = [int(v) for v in m.group(2).split(",") if v.strip()]
    return out


def spectrum():
    body = re.search(r"Colors = \{([^}]*)\}", source(FB + "Projectiles/FungimancerProjectiles.cs")).group(1)
    return [tuple(int(v) for v in t) for t in re.findall(r"new\((\d+), (\d+), (\d+)\)", body)]


def git_image(path):
    data = subprocess.run(["git", "show", "HEAD:" + path], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert("RGBA")


# --- drawing ------------------------------------------------------------------------------------------------------------
def load(path):
    return Image.open(path).convert("RGBA")


def blit(dst, src, x, y):
    x, y = int(x), int(y)
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(src.width, dst.width - x), min(src.height, dst.height - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    dst.alpha_composite(src.crop((sx0, sy0, sx1, sy1)), (x + sx0, y + sy0))


def faded(img, a):
    if a >= 0.999:
        return img
    r, g, b, al = img.split()
    al = al.point(lambda v: int(v * max(0.0, a)))
    return Image.merge("RGBA", (r, g, b, al))


def darkened(img, k):
    r, g, b, a = img.split()
    f = lambda v: int(v * k)  # noqa: E731
    return Image.merge("RGBA", (r.point(f), g.point(f), b.point(f), a))


def tinted(img, rgb, amount):
    flat = Image.new("RGBA", img.size, rgb + (255,))
    mixed = Image.blend(img, flat, amount)
    mixed.putalpha(img.split()[3])
    return mixed


def add_layer(dst, layer, strength=1.0):
    """Adds an RGB layer (black adds nothing) onto dst, as an additive blend does."""
    if strength < 0.999:
        layer = layer.point(lambda v: int(v * strength))
    rgb = ImageChops.add(dst.convert("RGB"), layer.convert("RGB"))
    out = rgb.convert("RGBA")
    out.putalpha(dst.split()[3])
    dst.paste(out)


def text(img, xy, s, font, fill=(238, 241, 243)):
    d = ImageDraw.Draw(img)
    for ox, oy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        d.text((xy[0] + ox, xy[1] + oy), s, fill=(21, 22, 28), font=font)
    d.text(xy, s, fill=fill, font=font)


def save_gif(frames, path, ms=50, scale=1):
    big = [f.convert("RGB").resize((f.width * scale, f.height * scale), Image.NEAREST) for f in frames]
    sample = Image.new("RGB", (big[0].width, big[0].height * 4))
    for i, k in enumerate(range(0, len(big), max(1, len(big) // 4))):
        if i < 4:
            sample.paste(big[k], (0, i * big[0].height))
    pal = sample.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in big]
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, optimize=False, disposal=1)
    print("wrote", path, len(frames), "frames", os.path.getsize(path) // 1024, "KB")


def mushroom_backdrop(w, h, floor):
    img = Image.new("RGBA", (w, h), (12, 18, 40, 255))
    d = ImageDraw.Draw(img)
    for i, col in enumerate(((14, 22, 50), (18, 28, 62), (22, 34, 74), (26, 40, 86))):
        d.rectangle([0, floor * i // 4, w, floor * (i + 1) // 4], fill=col + (255,))
    d.rectangle([0, floor, w, h], fill=(38, 44, 70, 255))
    for x in range(0, w, 16):
        d.rectangle([x, floor, x + 15, floor + 3], fill=(60, 110, 170, 255))
        d.rectangle([x + 4, floor + 7, x + 6, floor + 9], fill=(48, 56, 84, 255))
    return img


_player = None


def player_img(facing_right=True):
    global _player
    if _player is None:
        import armor_preview as ap
        heads = ap.load_frames("Content/Scrap/Armor/ScrapHelmet_Head.png", 4)
        bodies = ap.load_frames("Content/Scrap/Armor/ScrapBreastplate_Body.png", 4)
        legs = ap.load_frames("Content/Scrap/Armor/ScrapLeggings_Legs.png", 4)
        _player = ap.compose(heads[0], bodies[0], legs[0], 0, [0] * 20)
    return _player if facing_right else _player.transpose(Image.FLIP_LEFT_RIGHT)


def put_player(img, x, feet, facing_right=True):
    p = player_img(facing_right)
    bb = p.getbbox()
    blit(img, p, int(x) - p.width // 2, int(feet) - bb[3])


# --- the Fungimancer ----------------------------------------------------------------------------------------------------
class Fung:
    def __init__(self):
        rig = FB + "FungimancerRigData.cs"
        self.r, self.a = ints(rig), arrays(rig)
        self.c = consts(FB + "Fungimancer.cs")
        ld = lambda s: load(FB + "Fungimancer%s.png" % s)  # noqa: E731
        self.far = darkened(ld("_Far"), 0.88)
        self.mid, self.near, self.glow, self.prism = ld(""), ld("_Near"), ld("_Glow"), ld("_PrismEyes")
        src = source(FB + "Fungimancer.cs")
        self.cycle = [int(v) for v in re.search(r"IdleCycle = \{([^}]*)\}", src).group(1).split(",")]

    @staticmethod
    def cell(sheet, k, cw, ch, cols):
        x, y = (k % cols) * (cw + 2), (k // cols) * (ch + 2)
        return sheet.crop((x, y, x + cw, y + ch))

    def draw(self, img, k, ax, ay, prism_eye=-1):
        r = self.r
        k = max(0, min(r["Frames"] - 1, k))
        lift = self.a["Lift"][k]
        cw, ch, cols = r["CellWidth"], r["CellHeight"], r["Columns"]
        x0, y0 = int(ax) - r["OriginX"], int(ay) - r["OriginY"]
        blit(img, self.cell(self.far, k, cw, ch, cols), x0, y0)
        blit(img, self.cell(self.mid, k, cw, ch, cols), x0, y0)
        blit(img, self.cell(self.glow, k, cw, ch, cols), x0, y0)
        if prism_eye >= 0:
            blit(img, self.cell(self.prism, lift * r["EyeFrames"] + prism_eye, r["EyeCellW"], r["EyeCellH"], r["EyeFrames"]),
                 int(ax) - r["EyeOriginX"], int(ay) - r["EyeOriginY"])
        blit(img, self.cell(self.near, k, cw, ch, cols), x0, y0)

    def idle(self, clock):
        if clock % 200 < 8:
            return self.r["Idle"] + 5
        return self.r["Idle"] + self.cycle[clock // 10 % len(self.cycle)]

    def cast(self, t, clock):
        r, c = self.r, self.c
        if t < 3:
            return r["Raise"]
        if t < 6:
            return r["Raise"] + 1
        if t < c["ConjureTick"]:
            return r["Shake"] + (t - 6) // 3 % r["ShakeFrames"]
        if t < c["ConjureTick"] + 4:
            return r["Release"]
        if t < c["ConjureTick"] + 10:
            return r["Lower"]
        return self.idle(clock)

    def prism_frame(self, t):
        r, c = self.r, self.c
        if t < 4:
            return r["ArmsUp"]
        if t < 8:
            return r["ArmsUp"] + 1
        if t < 12:
            return r["ArmsUp"] + 2
        if t < c["PrismTicks"] - c["PrismLower"]:
            return r["Hold"] + t // 6 % r["HoldFrames"]
        return r["ArmsDown"] + min(r["ArmsDownFrames"] - 1, (t - c["PrismTicks"] + c["PrismLower"]) // 4)

    def hand(self, k, ax, ay):
        return ax + self.a["NearX"][k], ay + self.a["NearY"][k]


# --- the prism (PrismVolley ported) -------------------------------------------------------------------------------------
class Prism:
    def __init__(self):
        self.k = consts(FB + "Projectiles/PrismVolley.cs")
        assert "DiagonalAngle = MathHelper.Pi / 6f" in source(FB + "Projectiles/PrismVolley.cs")
        self.k["DiagonalAngle"] = math.pi / 6
        self.colors = spectrum()

    def geometry(self, pattern):
        k = self.k
        slant = 0.0 if pattern < 2 else (-k["DiagonalAngle"] if pattern % 2 == 0 else k["DiagonalAngle"])
        down = 1.0 if pattern in (0, 2, 3) else -1.0
        d = (math.sin(slant), math.cos(slant) * down)
        n = (abs(d[1]), -math.copysign(1.0, d[1]) * d[0])
        lane = abs(n[0]) * k["PlayerWidth"] + abs(n[1]) * k["PlayerHeight"] + k["PlayerWidth"]
        return d, n, lane, k["BeamWidth"] + lane

    def span(self, d):
        reach = abs(d[0]) * self.k["HalfWidth"] + abs(d[1]) * self.k["HalfHeight"]
        return -reach, reach * 2

    def hits_box(self, pattern, offset, center, box, sweep):
        """PrismVolley.HitsBox: box = (left, top, w, h)."""
        d, n, lane, period = self.geometry(pattern)
        cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
        rel = (cx - center[0], cy - center[1])
        if abs(rel[0]) > self.k["HalfWidth"] + box[2] / 2 or abs(rel[1]) > self.k["HalfHeight"] + box[3] / 2:
            return False
        along_min, length = self.span(d)
        half_along = 0.5 * (abs(d[0]) * box[2] + abs(d[1]) * box[3])
        if rel[0] * d[0] + rel[1] * d[1] - half_along - along_min > length * sweep:
            return False
        half = 0.5 * (abs(n[0]) * box[2] + abs(n[1]) * box[3])
        lo = rel[0] * n[0] + rel[1] * n[1] - offset - half
        r = lo - math.floor(lo / period) * period
        return r < self.k["BeamWidth"] or r + 2 * half > period

    def draw(self, img, view, center, pattern, offset, age, tick):
        """The comb on the view (view = world x, y of the image's top-left): drawn at half size and doubled (the 2 px grid),
        added onto the scene, as PrismBeams.fx does."""
        k = self.k
        d, n, lane, period = self.geometry(pattern)
        along_min, length = self.span(d)
        beam = age >= k["Telegraph"]
        if beam:
            burn_end = k["Telegraph"] + k["Sweep"] + k["BeamTicks"]
            strength = 1.0 if age < burn_end else 1.0 - (age - burn_end) / k["Fade"]
            front = length * min(1.0, (age - k["Telegraph"] + 1) / k["Sweep"])
        else:
            strength = 0.25 + 0.6 * age / k["Telegraph"]
            front = length
        if strength <= 0:
            return
        w, h = img.width // 2, img.height // 2
        layer = Image.new("RGB", (w, h), (0, 0, 0))
        dr = ImageDraw.Draw(layer)
        cx, cy = center[0] - view[0], center[1] - view[1]
        corners = [(0, 0), (img.width, 0), (0, img.height), (img.width, img.height)]
        ss = [(x - cx) * n[0] + (y - cy) * n[1] - offset for (x, y) in corners]
        first, last = int(math.floor(min(ss) / period)) - 1, int(math.ceil(max(ss) / period)) + 1
        shift = int(tick / 60.0 * 6.0)
        hw, hh = k["HalfWidth"], k["HalfHeight"]

        def pt(s, a):
            x = cx + n[0] * s + d[0] * a
            y = cy + n[1] * s + d[1] * a
            return (x / 2.0, y / 2.0)

        for b in range(first, last + 1):
            col = self.colors[(b + shift) % len(self.colors)]
            s0 = b * period + offset
            if beam:
                a0, a1 = along_min, along_min + front
                bands = ((0.0, 1.0, tuple(int(v * 0.55) for v in col)), (0.12, 0.88, col),
                         (0.30, 0.70, tuple(int(v + (255 - v) * 0.55) for v in col)))
                for (f0, f1, c) in bands:
                    c = tuple(int(v * strength) for v in c)
                    q0, q1 = s0 + k["BeamWidth"] * f0, s0 + k["BeamWidth"] * f1
                    dr.polygon([pt(q0, a0), pt(q1, a0), pt(q1, a1), pt(q0, a1)], fill=c)
                if front < length:
                    c = tuple(int(v * strength) for v in (255, 247, 235))
                    dr.polygon([pt(s0, a1 - 24), pt(s0 + k["BeamWidth"], a1 - 24), pt(s0 + k["BeamWidth"], a1),
                                pt(s0, a1)], fill=c)
            else:
                mid = s0 + k["BeamWidth"] / 2
                phase = (tick / 60.0 * 220.0) % 28.0
                c = tuple(int(v * strength) for v in col)
                a = along_min - 28 + phase
                while a < along_min + length:
                    a2 = a + 28 * 0.55
                    p0, p1 = pt(mid, max(a, along_min)), pt(mid, min(a2, along_min + length))
                    dr.line([p0, p1], fill=c, width=1)
                    a += 28
        # the box's edge: nothing outside it
        box = Image.new("L", (w, h), 0)
        ImageDraw.Draw(box).rectangle([(cx - hw) / 2, (cy - hh) / 2, (cx + hw) / 2, (cy + hh) / 2], fill=255)
        layer = Image.composite(layer, Image.new("RGB", (w, h), (0, 0, 0)), box)
        add_layer(img, layer.resize((img.width, img.height), Image.NEAREST))


def scene_prism(font, small):
    sys.exit("The Fungimancer's mushrooms, spells and mist were drawn anew in 0.82.0: tools/sim/update_0_82_0_sim.py")
    fung, prism = Fung(), Prism()
    c, k = fung.c, prism.k
    W, H, floor = 480, 270, 236
    view = (0, 0)
    boss = (240, 132)                                    # the rig origin (under his seat), world px
    center = (boss[0], boss[1] - 50)                     # NPC.Center: about his middle
    base = mushroom_backdrop(W, H, floor)
    volleys = [(0, 14.0), (4, 30.0), (1, 52.0), (3, 8.0)]          # (pattern, start across) as the server might roll them
    p1 = {"x": 120.0, "hit": -99, "hits": 0}
    p2 = {"x": 352.0, "hit": -99, "hits": 0}
    total = c["PrismTicks"] + 30
    frames = []
    for tick in range(total):
        t = tick
        live = []
        for v, (pat, off) in enumerate(volleys):
            start = c["PrismFirstFire"] - k["Telegraph"] + v * c["PrismVolleyEvery"]
            age = t - start
            if 0 <= age < k["Life"]:
                live.append((pat, off, age))
        # the dodger steps into the nearest lane while it is telegraphed (left and right swapped by the confusion: the
        # player presses the other way; the sim shows where they end up)
        for (pat, off, age) in live:
            if age < k["Telegraph"]:
                d, n, lane, period = prism.geometry(pat)
                box_c = (p1["x"] - center[0], floor - 21 - center[1])
                s = box_c[0] * n[0] + box_c[1] * n[1] - off
                target = math.floor((s - k["BeamWidth"]) / period) * period + k["BeamWidth"] + lane / 2
                if abs(target + period - s) < abs(target - s):
                    target += period
                dx = (target - s) / n[0]
                p1["x"] += max(-3.0, min(3.0, dx))
        for p in (p1, p2):
            box = (p["x"] - 10, floor - 42, 20, 42)
            for (pat, off, age) in live:
                if k["Telegraph"] <= age < k["Telegraph"] + k["Sweep"] + k["BeamTicks"] and t - p["hit"] > 40:
                    sweep = min(1.0, (age - k["Telegraph"] + 1) / k["Sweep"])
                    if prism.hits_box(pat, off, center, box, sweep):
                        p["hit"], p["hits"] = t, p["hits"] + 1
        if t % TPF:
            continue
        img = base.copy()
        body = fung.prism_frame(min(t, c["PrismTicks"] - 1)) if t < c["PrismTicks"] else fung.idle(t)
        eye = (t // 4) % fung.r["EyeFrames"] if c["PrismEyesIn"] <= t < c["PrismTicks"] - 2 else -1
        fung.draw(img, body, boss[0], boss[1], prism_eye=eye)
        for p, right in ((p1, True), (p2, False)):
            put_player(img, p["x"], floor, right)
            if t - p["hit"] < 12:
                flash = Image.new("RGB", (24, 46), (160, 30, 20))
                add_layer_region(img, flash, int(p["x"]) - 12, floor - 44)
            if t - p["hit"] < 40:
                text(img, (int(p["x"]) - 12, floor - 70 - (t - p["hit"]) // 3), "110", small, (255, 120, 80))
            if t < c["PrismTicks"]:
                text(img, (int(p["x"]) - 26, floor - 56), "CONFUSED", small, (198, 189, 255))
        for (pat, off, age) in live:
            prism.draw(img, view, center, pat, off, age, t)
        if t < c["PrismTicks"]:
            text(img, (boss[0] + 64, boss[1] - 96), "-90% DAMAGE", small, (255, 211, 92))
            names = ("COLUMNS FROM THE TOP", "COLUMNS FROM BELOW", "DIAGONAL FROM THE TOP", "DIAGONAL FROM THE TOP",
                     "DIAGONAL FROM BELOW", "DIAGONAL FROM BELOW")
            if live:
                text(img, (boss[0] + 64, boss[1] - 80), names[live[-1][0]], small, (223, 185, 78))
        text(img, (6, floor + 4), "PRISM: 8 s, 90% less damage, everyone Confused, a comb every 2 s (lanes 2x a player's width)", small)
        text(img, (6, floor + 18), "t = %.2f s   hits: the dodger %d, the one standing still %d" % (t / 60, p1["hits"], p2["hits"]), small,
             (190, 196, 205))
        frames.append(img)
    save_gif(frames, OUT + "2026-12-03_boss-fungimancer-prism.gif", ms=50)


def add_layer_region(img, layer, x, y):
    region = img.crop((x, y, x + layer.width, y + layer.height))
    add_layer(region, layer)
    img.paste(region, (x, y))


# --- the missile and its blast ------------------------------------------------------------------------------------------
class Blast:
    def __init__(self):
        self.k = consts(FB + "Projectiles/FungimancerProjectiles.cs", "MushroomBlast")
        sheet = load(FB + "Projectiles/MushroomBlast.png")
        cell, cols = int(self.k["Cell"]), int(self.k["Columns"])
        self.frames = [sheet.crop((f % cols * (cell + 2), f // cols * (cell + 2), f % cols * (cell + 2) + cell, f // cols * (cell + 2) + cell))
                       for f in range(int(self.k["Frames"]))]

    def draw(self, img, x, y, age):
        k = self.k
        if age >= k["Life"]:
            return
        f = min(int(k["Frames"]) - 1, age // int(k["FrameTicks"]))
        fade = (k["Life"] - age) / 4 if age >= k["Life"] - 4 else 1.0
        cell = int(k["Cell"])
        blit(img, faded(self.frames[f], fade), x - cell // 2, y - cell // 2)


def dashed_ring(img, x, y, radius, progress, t):
    d = ImageDraw.Draw(img)
    strength = 0.35 + 0.65 * progress
    hot = tuple(int(v * strength) for v in (255, 132, 64))
    dim = tuple(int(v * strength * 0.7) for v in (206, 74, 56))
    count = int(math.tau * radius / 6)
    turn = t / 60.0 * 1.6
    layer = Image.new("RGB", img.size, (0, 0, 0))
    dl = ImageDraw.Draw(layer)
    for i in range(count):
        if i % 4 == 3:
            continue
        a = i * math.tau / count + turn
        px, py = int(x + math.cos(a) * radius) & ~1, int(y + math.sin(a) * radius) & ~1
        dl.rectangle([px, py, px + 1, py + 1], fill=hot if i % 4 == 0 else dim)
    add_layer(img, layer)


def scene_missile(font, small):
    sys.exit("The Fungimancer's mushrooms, spells and mist were drawn anew in 0.82.0: tools/sim/update_0_82_0_sim.py")
    fung, blast = Fung(), Blast()
    c = fung.c
    mk = consts(FB + "Projectiles/FungimancerProjectiles.cs", "MushroomMissile")
    sheet = load(FB + "Projectiles/MushroomMissile.png")
    heads = [sheet.crop((h * int(mk["Stride"]), 0, h * int(mk["Stride"]) + int(mk["Cell"]), int(mk["Cell"]))) for h in range(int(mk["Headings"]))]
    W, H, floor, ceil, left_wall, right_wall = 480, 270, 236, 30, 8, 472
    base = mushroom_backdrop(W, H, floor)
    d = ImageDraw.Draw(base)
    d.rectangle([0, 0, W, ceil], fill=(30, 34, 58, 255))
    boss = (360, 150)
    frames = []
    runs = [("A PLAYER MET: it bursts on them (the server's touch test)", (150.0, floor), "hit", 0),
            ("NO ONE MET: three bounces, the fourth wall bursts it", (96.0, floor), "walls", 0),
            ("ITS FUSE (the last 0.6 s of its 6 s life): it slows, flashes and shows the blast's reach", (60.0, floor), "fuse", 0)]
    for title, (px, feet), mode, _ in runs:
        m = None
        blasts = []
        bounces = 0
        clock = 0
        total = {"hit": 150, "walls": 190, "fuse": 90}[mode]
        if mode == "fuse":
            m = {"x": 230.0, "y": 150.0, "vx": -6.0, "vy": 3.5, "left": int(mk["FuseTicks"]) + 18, "angle": 2.6, "fired": True}
        for tick in range(total):
            clock += 1
            t = tick
            if mode != "fuse" and t == c["ConjureTick"]:
                hx, hy = fung.hand(fung.cast(t, clock), boss[0], boss[1])
                m = {"x": hx, "y": hy, "vx": 0.0, "vy": 0.0, "age": 0, "angle": math.pi, "fired": False, "left": int(mk["Life"])}
            if m:
                pc = (px, feet - 21)
                if mode != "fuse":
                    m["age"] += 1
                    if m["age"] < c["MissileDelay"]:
                        m["angle"] = math.atan2(pc[1] - m["y"], pc[0] - m["x"])
                    elif m["age"] == c["MissileDelay"]:
                        m["fired"] = True
                        aim = (pc[0] - m["x"], pc[1] - m["y"]) if mode == "hit" else (-1.0, 0.55)
                        ln = math.hypot(*aim)
                        m["vx"], m["vy"] = aim[0] / ln * mk["Speed"], aim[1] / ln * mk["Speed"]
                if m["fired"]:
                    m["left"] -= 1
                    if m["left"] <= mk["FuseTicks"]:
                        m["vx"] *= 0.86
                        m["vy"] *= 0.86
                    m["x"] += m["vx"]
                    m["y"] += m["vy"]
                    hitwall = False
                    if m["y"] > floor - 10:
                        m["y"], m["vy"], hitwall = floor - 10, -m["vy"], True
                    if m["y"] < ceil + 10:
                        m["y"], m["vy"], hitwall = ceil + 10, -m["vy"], True
                    if m["x"] < left_wall + 10:
                        m["x"], m["vx"], hitwall = left_wall + 10, -m["vx"], True
                    if m["x"] > right_wall - 10:
                        m["x"], m["vx"], hitwall = right_wall - 10, -m["vx"], True
                    if math.hypot(m["vx"], m["vy"]) > 0.2:
                        m["angle"] = math.atan2(m["vy"], m["vx"])
                    if hitwall:
                        bounces += 1
                    touch = abs(m["x"] - pc[0]) < 10 + 10 + mk["HitSlack"] and abs(m["y"] - pc[1]) < 21 + 10 + mk["HitSlack"]
                    if (mode == "hit" and touch) or bounces > mk["MaxBounces"] or m["left"] <= 0:
                        blasts.append([m["x"], m["y"], 0])
                        m = None
            for b in blasts:
                b[2] += 1
            if t % TPF:
                continue
            img = base.copy()
            body = fung.cast(t, clock) if mode != "fuse" and t < c["ConjureTick"] + 12 else fung.idle(clock)
            fung.draw(img, body, boss[0], boss[1])
            hurt = any(b[2] < blast.k["HurtTicks"] + 30 and math.hypot(b[0] - px, b[1] - (feet - 21)) < blast.k["Radius"] + 12 for b in blasts)
            put_player(img, px, feet, True)
            if m:
                hd = int(round(m["angle"] / math.tau * len(heads))) % len(heads)
                cell = int(mk["Cell"])
                blit(img, heads[hd], int(m["x"]) - cell // 2, int(m["y"]) - cell // 2)
                if m["fired"] and m["left"] <= mk["FuseTicks"]:
                    beat = 6 if m["left"] > mk["FuseTicks"] / 2 else 3
                    if m["left"] // beat % 2 == 0:
                        glow = Image.new("RGB", (cell, cell), (0, 0, 0))
                        mask = heads[hd].split()[3]
                        glow.paste((255, 236, 246), (0, 0), mask)
                        add_layer_region(img, glow, int(m["x"]) - cell // 2, int(m["y"]) - cell // 2)
                    dashed_ring(img, m["x"], m["y"], blast.k["Radius"], 1 - m["left"] / mk["FuseTicks"], t)
            for b in blasts:
                blast.draw(img, int(b[0]), int(b[1]), b[2])
            if hurt:
                text(img, (int(px) - 12, feet - 76), "180", small, (255, 120, 80))
            text(img, (8, 6), "MUSHROOM MISSILE: bursts into a 250 px blast (Dynamite's reach), no blocks broken", small)
            text(img, (8, 20), title, small, (223, 185, 78))
            text(img, (8, 34), "bounces: %d" % bounces, small, (190, 196, 205))
            frames.append(img)
    save_gif(frames, OUT + "2026-12-03_boss-fungimancer-missile-blast.gif", ms=50)


# --- the spore cloud ----------------------------------------------------------------------------------------------------
def scene_cloud(font, small):
    sys.exit("The Fungimancer's mushrooms, spells and mist were drawn anew in 0.82.0: tools/sim/update_0_82_0_sim.py")
    k = consts(FB + "Projectiles/SporeCloud.cs", seed=consts(FB + "Projectiles/SporeCloudData.cs"))
    new = load(FB + "Projectiles/SporeCloud.png")
    old = git_image(FB + "Projectiles/SporeCloud.png")
    cell = int(k["Cell"])
    new_frames = [new.crop((0, f * (cell + 2), cell, f * (cell + 2) + cell)) for f in range(int(k["Frames"]))]
    old_frames = [old.crop((0, f * (cell + 2), cell, f * (cell + 2) + cell)) for f in range(6)]
    W, H, floor = 360, 180, 150
    base = mushroom_backdrop(W, H, floor)
    life, fade_ticks = int(k["Lifetime"]), int(k["FadeTicks"])
    frames = []
    for loop in range(2):
        for age in range(0, life + 21):
            if age % TPF:
                continue
            img = base.copy()
            for (cx, fr, ticks, alpha, title) in ((90, old_frames, 15, 0.85, "BEFORE|6 frames x 15 ticks, 85%"),
                                                  (270, new_frames, int(k["FrameTicks"]), k["Opacity"], "AFTER|15 frames x 6 ticks, 55%")):
                put_player(img, cx + 6, floor, True)
                if age < life:
                    f = min(len(fr) - 1, age // ticks)
                    left = life - age
                    fade = left / fade_ticks if left < fade_ticks else 1.0
                    blit(img, faded(fr[f], fade * alpha), cx - cell // 2, floor - 30 - cell // 2)
                head, sub = title.split("|")
                text(img, (cx - 70, 8), head, small, (223, 185, 78))
                text(img, (cx - 70, 22), sub, small, (238, 241, 243))
            text(img, (8, H - 20), "the confusion spore cloud (1.5 s)", small, (190, 196, 205))
            frames.append(img)
    save_gif(frames, OUT + "2026-12-03_boss-fungimancer-spore-cloud.gif", ms=50, scale=2)


# --- the spawn fixes ----------------------------------------------------------------------------------------------------
CAVE = (
    "##############################",
    "##############################",
    "###....#######################",
    "###....#######......##########",
    "#############.......##########",
    "#############.......##########",
    "##.....######.......##########",
    "##.....######.......##########",
    "#####.#######.......##########",
    "#####.#######.......##########",
    "#####...............##########",
    "#####...............######.###",
    "#####...............#####...##",
    "#####.......................##",
    "#####.......................##",
    "##############################",
    "##############################",
)


def solid(i, j):
    if j < 0 or j >= len(CAVE) or i < 0 or i >= len(CAVE[0]):
        return True
    return CAVE[j][i] == "#"


def open_fall(x, head_y, want, half, min_fall):
    """Fungimancer.OpenFall ported (tile coords from world px, 16 px tiles)."""
    left, right = int((x - half) // 16), int((x + half) // 16)
    row = int((head_y - 1) // 16)
    climbed = 0
    j = row
    while j >= row - want and climbed <= want:
        if any(solid(i, j) for i in range(left, right + 1)):
            break
        climbed += 1
        j -= 1
    if climbed < min_fall:
        return None, (left, right, row, climbed)
    return (row - climbed + 1) * 16 + 20 + 2, (left, right, row, climbed)


def solid_box(x0, y0, w, h):
    for j in range(int(y0 // 16), int((y0 + h - 1) // 16) + 1):
        for i in range(int(x0 // 16), int((x0 + w - 1) // 16) + 1):
            if solid(i, j):
                return True
    return False


def find_clear(want, w, h, max_tiles):
    """SpawnSpots.TryFindClear ported: nearest first, upwards first on a tie."""
    offs = [(dx, dy) for dy in range(-6, 7) for dx in range(-6, 7)]
    offs.sort(key=lambda o: (o[0] * o[0] + o[1] * o[1], o[1], abs(o[0])))
    for (dx, dy) in offs:
        if dx * dx + dy * dy > max_tiles * max_tiles:
            break
        bx, by = want[0] + dx * 16, want[1] + dy * 16
        if not solid_box(bx - w / 2, by - h, w, h):
            return (bx, by)
    return None


def scene_spawns(font, small):
    sys.exit("The Fungimancer's mushrooms, spells and mist were drawn anew in 0.82.0: tools/sim/update_0_82_0_sim.py")
    fung = Fung()
    c = fung.c
    mush = consts(FB + "NPCs/FungimancerMushrooms.cs", "FloatyMushroom")
    floaty = load(FB + "NPCs/FloatyMushroom.png")
    fglow = load(FB + "NPCs/FloatyMushroom_Glow.png")
    fl = [floaty.crop((0, f * 26, floaty.width, f * 26 + 24)) for f in range(3)]
    for f in range(3):
        fl[f].alpha_composite(fglow.crop((0, f * 26, fglow.width, f * 26 + 24)))
    cloud_k = consts(FB + "Projectiles/SporeCloud.cs", seed=consts(FB + "Projectiles/SporeCloudData.cs"))
    cs = load(FB + "Projectiles/SporeCloud.png")
    cell = int(cloud_k["Cell"])
    clouds = [cs.crop((0, f * (cell + 2), cell, f * (cell + 2) + cell)) for f in range(int(cloud_k["Frames"]))]
    toad_r = ints(FB + "NPCs/ToadstoolRigData.cs")
    tw, th = toad_r["BodyRight"] - toad_r["BodyLeft"], -toad_r["BodyTop"]
    toad_sheet = load(FB + "NPCs/Toadstool.png")
    toad = toad_sheet.crop((0, 0, toad_r["CellWidth"], toad_r["CellHeight"]))
    orbit = load(FB + "NPCs/OrbitMushroom.png").crop((0, 0, 28 + 4, 32))
    W, H = len(CAVE[0]) * 16, len(CAVE) * 16
    base = Image.new("RGBA", (W, H), (20, 18, 22, 255))
    d = ImageDraw.Draw(base)
    for j, row in enumerate(CAVE):
        for i, ch in enumerate(row):
            if ch == "#":
                d.rectangle([i * 16, j * 16, i * 16 + 15, j * 16 + 15], fill=(74, 66, 58, 255))
                d.rectangle([i * 16, j * 16, i * 16 + 15, j * 16 + 1], fill=(92, 82, 70, 255))
    px_x, feet = 9.5 * 16, 15 * 16                      # the player in the low tunnel's mouth
    rnd = random.Random(16)
    shrooms, cl, tries, toads, marks = [], [], [], [], []
    frames = []
    for tick in range(300):
        if tick % 40 == 4:
            for k in range(int(c["RainTries"])):
                x = px_x + rnd.uniform(-18, 18) * 16 * 0.55
                want = rnd.randint(int(c["RainMinHeight"]), int(c["RainMaxHeight"]))
                bottom, info = open_fall(x, feet - 42, want, c["RainColumnHalf"], c["RainMinFall"])
                tries.append([info, bottom is not None, 30])
                if bottom is not None:
                    shrooms.append({"x": x, "y": bottom - 10, "age": 0, "ph": rnd.uniform(0, math.tau)})
                    break
        for s in shrooms:
            s["age"] += 1
            sway = math.cos(s["age"] * mush["SwayRate"] + s["ph"]) * mush["SwayX"]
            s["x"] += sway
            s["y"] += mush["FallSpeed"]
            s["vx"] = sway
            if s["age"] > mush["Grace"] and solid_box(s["x"] - 10, s["y"] + 10 - 6, 20, 8):
                cl.append([s["x"], s["y"], 0])
                s["dead"] = True
        shrooms = [s for s in shrooms if not s.get("dead")]
        for x in cl:
            x[2] += 1
        cl = [x for x in cl if x[2] < cloud_k["Lifetime"]]
        for t in tries:
            t[2] -= 1
        tries = [t for t in tries if t[2] > 0]
        if tick in (150, 190):                          # the ring passes through the rock: a toad hatches there
            want = (17.5 * 16, 4 * 16) if tick == 150 else (6 * 16, 13 * 16)
            got = find_clear(want, tw, th, 6)
            marks.append([want, got, 60])
            if got:
                toads.append({"x": got[0], "y": got[1], "vy": -3.0})
        for t in toads:
            t["vy"] = min(10.0, t["vy"] + 0.3)
            ny = t["y"] + t["vy"]
            if solid_box(t["x"] - tw / 2, ny - th, tw, th):
                t["vy"] = 0
            else:
                t["y"] = ny
        for m in marks:
            m[2] -= 1
        marks = [m for m in marks if m[2] > 0]
        if tick % TPF:
            continue
        img = base.copy()
        for (info, ok, life) in tries:
            left, right, row, climbed = info
            layer = Image.new("RGB", img.size, (0, 0, 0))
            col = (20, 90, 40) if ok else (90, 24, 20)
            shown = max(1, climbed)
            ImageDraw.Draw(layer).rectangle([left * 16, (row - shown + 1) * 16, (right + 1) * 16 - 1, (row + 1) * 16 - 1], fill=col)
            add_layer(img, layer, life / 30)
        put_player(img, px_x, feet, True)
        for x in cl:
            f = min(len(clouds) - 1, x[2] // int(cloud_k["FrameTicks"]))
            left_t = cloud_k["Lifetime"] - x[2]
            fade = left_t / cloud_k["FadeTicks"] if left_t < cloud_k["FadeTicks"] else 1.0
            blit(img, faded(clouds[f], fade * cloud_k["Opacity"]), int(x[0]) - cell // 2, int(x[1]) - cell // 2)
        for s in shrooms:
            vx = s.get("vx", 0)
            fr = 0 if vx < -0.45 else 2 if vx > 0.45 else 1
            blit(img, fl[fr], int(s["x"]) - fl[fr].width // 2, int(s["y"]) - 12)
        for t in toads:
            blit(img, toad, int(t["x"]) - toad_r["OriginX"] - (toad_r["BodyLeft"] + toad_r["BodyRight"]) // 2, int(t["y"]) - toad_r["OriginY"])
        for (want, got, life) in marks:
            dd = ImageDraw.Draw(img)
            wx, wy = int(want[0]), int(want[1]) - th // 2
            dd.line([wx - 6, wy - 6, wx + 6, wy + 6], fill=(236, 113, 40), width=2)
            dd.line([wx - 6, wy + 6, wx + 6, wy - 6], fill=(236, 113, 40), width=2)
            blit(img, faded(orbit, life / 60), wx - 14, wy - 16)
            if got:
                dd.rectangle([got[0] - tw / 2, got[1] - th, got[0] + tw / 2, got[1]], outline=(140, 228, 88), width=1)
        text(img, (6, 4), "RAIN: a column climbed from the head; only 6+ tiles of open fall", small)
        text(img, (6, 18), "green: used, red: refused   TOADS: X the ring's spot, box the open spot", small, (190, 196, 205))
        frames.append(img)
    save_gif(frames, OUT + "2026-12-03_boss-fungimancer-spawn-fixes.gif", ms=50)


# --- the wanted poster --------------------------------------------------------------------------------------------------
def scene_poster(font, small):
    k = consts("Content/Secrets/Wanted/WantedPosterTile.cs")
    tile = load("Content/Secrets/Wanted/WantedPosterTile.png")
    poster = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for ty in range(2):
        for tx in range(2):
            poster.alpha_composite(tile.crop((tx * 18, ty * 18, tx * 18 + 16, ty * 18 + 16)), (tx * 16, ty * 16))
    marker = load("Content/Secrets/Wanted/QuestMarker.png")
    mw, mh = int(k["MarkerW"]), int(k["MarkerH"])
    marks = [marker.crop((0, f * (mh + 2), mw, f * (mh + 2) + mh)) for f in range(int(k["MarkerFrames"]))]
    W, H = 400, 220
    floor = 192
    base = Image.new("RGBA", (W, H), (40, 60, 98, 255))
    d = ImageDraw.Draw(base)
    d.rectangle([40, 48, 360, floor], fill=(92, 58, 34, 255))           # the house's wall (wood planks)
    for y in range(48, floor, 12):
        d.line([40, y, 360, y], fill=(76, 46, 26, 255))
    d.rectangle([32, 40, 368, 48], fill=(110, 60, 30, 255))
    d.rectangle([32, floor, 368, floor + 10], fill=(110, 60, 30, 255))
    d.rectangle([0, floor + 10, W, H], fill=(70, 50, 38, 255))
    d.rectangle([300, floor - 26, 336, floor - 22], fill=(146, 86, 42, 255))   # a table
    d.rectangle([304, floor - 22, 308, floor], fill=(110, 60, 30, 255))
    d.rectangle([328, floor - 22, 332, floor], fill=(110, 60, 30, 255))
    px0, px1 = 64.0, 178.0
    poster_at = (176, floor - 100)
    taken = 999
    frames = []
    for tick in range(240):
        x = px0 + min(1.0, tick / 90) * (px1 - px0)
        if tick == 110:
            taken = tick
        if tick % TPF:
            continue
        img = base.copy()
        if tick < taken:
            blit(img, poster, poster_at[0], poster_at[1])
            f = tick // int(k["MarkerFrameTicks"]) % (int(k["MarkerFrames"]) * 3)
            f = f if f < k["MarkerFrames"] else 0
            wave = math.sin(tick * math.tau / k["BobTicks"])
            bob = int(round(wave * k["BobPixels"] * 0.5)) * 2
            blit(img, marks[f], poster_at[0] + 16 - mw // 2, poster_at[1] - k["MarkerGap"] - mh + bob)
        elif tick - taken < 30:
            rnd = random.Random(tick)
            dd = ImageDraw.Draw(img)
            for _ in range(8):
                ax = poster_at[0] + rnd.randint(0, 30)
                ay = poster_at[1] + rnd.randint(0, 30) + (tick - taken) // 2
                dd.rectangle([ax, ay, ax + 1, ay + 1], fill=(228, 218, 192))
        put_player(img, x, floor, True)
        if 96 <= tick < taken:
            text(img, (poster_at[0] - 70, poster_at[1] + 36), "Wanted Poster (right-click to take it down)", small)
        if tick >= taken:
            text(img, (8, H - 38), "Player tore down a wanted poster: Procurado: Trio Parada Dura!", small, (223, 185, 78))
        if tick >= taken + 30:
            text(img, (8, H - 22), "Secret discovered: Procurado: Trio Parada Dura", small, (223, 185, 78))
        text(img, (8, 6), "WANTED POSTER: a town house wall, after Skeletron; it stays until taken", small)
        frames.append(img)
    save_gif(frames, OUT + "2026-12-03_secrets-wanted-poster.gif", ms=50, scale=2)


def scene_research(font, small):
    frames = load("Content/Research/UI/ResearchNode.png")
    icon = load("Content/Secrets/Wanted/WantedPosterIcon.png")
    src = source("Content/Research/UI/ResearchUIState.cs")
    cells = [tuple(int(v) for v in m) for m in re.findall(r"new\((\d+), (\d+)\)", re.search(r"CheckCells = \{([^}]*)\}", src).group(1))]
    W, H = 640, 220
    img = Image.new("RGBA", (W, H), (18, 16, 30, 255))
    rnd = random.Random(4)
    d = ImageDraw.Draw(img)
    for _ in range(90):
        x, y = rnd.randrange(W), rnd.randrange(H)
        d.rectangle([x, y, x + 1, y + 1], fill=(70, 58, 147))
    for col, (title, done) in enumerate((("DISCOVERED", False), ("COMPLETED", True))):
        x0, y0 = 40 + col * 310, 50
        node = frames.crop((0, 2 * 58, 56, 2 * 58 + 56))                # state 2: researched
        img.alpha_composite(node, (x0, y0))
        img.alpha_composite(icon, (x0 + 12, y0 + 12))
        if done:
            ox, oy = (x0 + 56 - 6 - 14) & ~1, (y0 + 56 - 6 - 12) & ~1
            for (cx, cy) in cells:
                d.rectangle([ox + cx * 2 - 2, oy + cy * 2 - 2, ox + cx * 2 + 3, oy + cy * 2 + 3], fill=(21, 22, 28))
            for (cx, cy) in cells:
                d.rectangle([ox + cx * 2, oy + cy * 2, ox + cx * 2 + 1, oy + cy * 2 + 1], fill=(140, 228, 88))
        text(img, (x0, 18), title, small, (223, 185, 78))
        lines = [("Procurado: Trio Parada Dura", (223, 185, 78)),
                 ("A wanted poster torn from a wall...", (238, 241, 243))]
        lines += [("Completed!", (140, 228, 88))] if done else [("Last seen at: Coghaven", (238, 210, 110)), ("Discovered", (140, 228, 88))]
        for i, (s, colr) in enumerate(lines):
            text(img, (x0 + 66, y0 + 4 + i * 16), s, small, colr)
    text(img, (8, H - 22), "Secrets tab: the quest's record, its 'last seen' line (the day's place) and the green check once done", small,
         (190, 196, 205))
    big = img.resize((W * 2, H * 2), Image.NEAREST)
    big.save(OUT + "2026-12-03_research-trio-parada-dura.png")
    print("wrote", OUT + "2026-12-03_research-trio-parada-dura.png")


# --- the Star of Honor --------------------------------------------------------------------------------------------------
def scene_star(font, small):
    sk = consts("Content/OldBrassTown/Accessories/StarOfHonor.cs", "StarOfHonorStar")
    item = consts("Content/OldBrassTown/Accessories/StarOfHonor.cs", "StarOfHonor")
    m = re.search(r"IdleOffset = new\((-?[\d.]+)f, (-?[\d.]+)f\)", source("Content/OldBrassTown/Accessories/StarOfHonor.cs"))
    idle_off = (float(m.group(1)), float(m.group(2)))
    sheet = load("Content/OldBrassTown/Accessories/StarOfHonorStar.png")
    fh = sheet.height // int(sk["Frames"])
    spin = [sheet.crop((0, f * fh, sheet.width, f * fh + fh - 2)) for f in range(int(sk["Frames"]))]
    br = ints("Content/OldBrassTown/NPCs/BrassBanditRigData.cs")
    bmid = load("Content/OldBrassTown/NPCs/BrassBandit.png")
    bfar = load("Content/OldBrassTown/NPCs/BrassBandit_Far.png")
    bnear = load("Content/OldBrassTown/NPCs/BrassBandit_Near.png")

    def bandit_frame(k):
        cw, ch = br["CellWidth"], br["CellHeight"]
        im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        for s in (darkened(bfar, 0.88), bmid, bnear):
            im.alpha_composite(s.crop((0, k * (ch + 2), cw, k * (ch + 2) + ch)))
        return im

    walk = [bandit_frame(br["Walk"] + f) for f in range(br["WalkFrames"])]
    W, H, floor = 480, 240, 210
    base = Image.new("RGBA", (W, H), (96, 140, 190, 255))
    d = ImageDraw.Draw(base)
    d.rectangle([0, floor, W, H], fill=(120, 84, 52, 255))
    d.rectangle([0, floor, W, floor + 3], fill=(84, 150, 60, 255))
    px = 100.0
    head = (px, floor - 42)
    star = {"x": head[0] + idle_off[0], "y": head[1] + idle_off[1], "vx": 0.0, "vy": 0.0, "mode": "idle", "off": (0, 0), "t": None}
    bandits = [{"x": 330.0, "life": 360, "alive": True, "id": 0}, {"x": 440.0, "life": 360, "alive": True, "id": 1}]
    bullets, texts = [], []
    frames = []
    for tick in range(420):
        live = [b for b in bandits if b["alive"]]
        for b in live:
            b["x"] -= 0.35
        spot = (head[0] + idle_off[0], head[1] + idle_off[1] + (2 if math.sin(tick * math.tau / 120) > 0.5 else 0))
        if star["mode"] == "idle":
            star["x"] += (spot[0] - star["x"]) * sk["Follow"]
            star["y"] += (spot[1] - star["y"]) * sk["Follow"]
            if tick % int(sk["SearchInterval"]) == 0 and live and tick > 30:
                tgt = min(live, key=lambda b: abs(b["x"] - px))
                star["mode"], star["t"] = "seek", tgt
                star["vx"], star["vy"] = 6.0, -2.0
        elif star["mode"] == "seek":
            tgt = star["t"]
            tx, ty = tgt["x"], floor - 24
            dx, dy = tx - star["x"], ty - star["y"]
            dist = math.hypot(dx, dy) or 1
            star["vx"] += (dx / dist * sk["SeekSpeed"] - star["vx"]) * sk["SeekTurn"]
            star["vy"] += (dy / dist * sk["SeekSpeed"] - star["vy"]) * sk["SeekTurn"]
            star["x"] += star["vx"]
            star["y"] += star["vy"]
            if abs(star["x"] - tx) < 10 + 10 and abs(star["y"] - ty) < 21 + 10:
                ox = max(-4.0, min(4.0, star["x"] - tx))
                oy = max(-15.0, min(15.0, star["y"] - ty))
                star["mode"], star["off"] = "lodged", (ox, oy - 6)
                tgt["life"] -= item["StarDamage"]
                texts.append([tgt["x"], floor - 60, "%d" % item["StarDamage"], tick, (255, 211, 92)])
        elif star["mode"] == "lodged":
            tgt = star["t"]
            if not tgt["alive"]:
                star["mode"] = "return"
            else:
                star["x"], star["y"] = tgt["x"] + star["off"][0], floor - 24 + star["off"][1]
        elif star["mode"] == "return":
            dx, dy = spot[0] - star["x"], spot[1] - star["y"]
            dist = math.hypot(dx, dy)
            if dist < sk["ReturnSpeed"] + 4:
                star["mode"], star["x"], star["y"] = "idle", spot[0], spot[1]
            else:
                star["x"] += dx / dist * sk["ReturnSpeed"]
                star["y"] += dy / dist * sk["ReturnSpeed"]
        if tick % 12 == 0 and live and tick > 40:
            tgt = min(live, key=lambda b: abs(b["x"] - px))
            aim_y = floor - 24 + (star["off"][1] if star["mode"] == "lodged" and star["t"] is tgt else -10 if tick % 24 else 10)
            bullets.append({"x": px + 14, "y": floor - 26.0, "ty": aim_y, "t": tgt})
        for b in bullets:
            b["x"] += 14
            b["y"] += (b["ty"] - b["y"]) * 0.25
            tgt = b["t"]
            if tgt["alive"] and b["x"] >= tgt["x"] - 8:
                near = star["mode"] == "lodged" and star["t"] is tgt and math.hypot(star["x"] - b["x"], star["y"] - b["y"]) <= item["WeakSpotRadius"] + 2
                dmg = 30 * (1 + item["WeakSpotBonus"]) if near else 30
                tgt["life"] -= dmg
                texts.append([tgt["x"] + random.Random(tick).randint(-6, 6), floor - 66, "%d" % round(dmg), tick, (255, 150, 90) if near else (238, 241, 243)])
                b["dead"] = True
                if tgt["life"] <= 0:
                    tgt["alive"] = False
        bullets = [b for b in bullets if not b.get("dead") and b["x"] < W]
        if tick % TPF:
            continue
        img = base.copy()
        put_player(img, px, floor, True)
        for b in bandits:
            if b["alive"]:
                fr = walk[(tick // 8) % len(walk)]
                blit(img, fr, int(b["x"]) - br["OriginX"], floor - br["OriginY"])
        dd = ImageDraw.Draw(img)
        for b in bullets:
            dd.rectangle([b["x"] - 4, b["y"] - 1, b["x"] + 3, b["y"]], fill=(255, 226, 120))
        flying = star["mode"] in ("seek", "return")
        fr = spin[(tick // int(sk["SpinTicks"])) % len(spin)] if flying else spin[0]
        if star["mode"] == "lodged":
            ring = Image.new("RGB", img.size, (0, 0, 0))
            ImageDraw.Draw(ring).ellipse([star["x"] - item["WeakSpotRadius"], star["y"] - item["WeakSpotRadius"],
                                          star["x"] + item["WeakSpotRadius"], star["y"] + item["WeakSpotRadius"]], outline=(70, 54, 18))
            add_layer(img, ring)
        blit(img, fr, int(star["x"]) - fr.width // 2, int(star["y"]) - fr.height // 2)
        for t_ in texts:
            age = tick - t_[3]
            if age < 40:
                text(img, (int(t_[0]) - 8, int(t_[1]) - age // 3), t_[2], small, t_[4])
        text(img, (8, 6), "STAR OF HONOR: 50 ranged on arrival, then lodged; shots within 40 px of it +20%", small)
        text(img, (8, 20), "star: " + {"idle": "floating behind the head", "seek": "flying at a target", "lodged": "lodged (its weak spot)",
                                       "return": "back for a new target"}[star["mode"]], small, (223, 185, 78))
        frames.append(img)
    save_gif(frames, OUT + "2026-12-03_items-star-of-honor.gif", ms=50, scale=2)


# --- the artifact aura (the two shaders re-evaluated) -------------------------------------------------------------------
def scene_aura(font, small):
    ak = consts("Content/Artifacts/ArtifactAura.cs")
    item = load("Content/OldBrassTown/Accessories/StarOfHonor.png")
    W, H = 320, 200
    scene = Image.new("RGBA", (W, H), (60, 82, 120, 255))
    d = ImageDraw.Draw(scene)
    for x in range(0, W, 16):                            # a brick wall behind: something for the bend to bend
        for y in range(0, 150, 16):
            off = 8 if (y // 16) % 2 else 0
            d.rectangle([x + off, y, x + off + 14, y + 14], fill=(84, 96, 120, 255))
    d.rectangle([0, 150, W, H], fill=(110, 78, 50, 255))
    d.rectangle([0, 150, W, 153], fill=(84, 150, 60, 255))
    jade, gold = (126, 230, 160), (255, 211, 92)
    centre_base = (160.0, 118.0)
    radius, bloom = ak["AuraRadius"], ak["BloomSize"]
    frames = []

    def noise(x, y):
        def h(px, py):
            v = math.sin(px * 127.1 + py * 311.7) * 43758.5453
            return v - math.floor(v)
        ix, iy = math.floor(x), math.floor(y)
        fx, fy = x - ix, y - iy
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a, b, c_, d_ = h(ix, iy), h(ix + 1, iy), h(ix, iy + 1), h(ix + 1, iy + 1)
        return (a + (b - a) * fx) + ((c_ + (d_ - c_) * fx) - (a + (b - a) * fx)) * fy

    def smooth(e0, e1, x):
        t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
        return t * t * (3 - 2 * t)

    for tick in range(0, 150, TPF):
        time = tick / 60.0
        bob = round(math.sin(tick * math.tau / ak["BobTicks"]) * (ak["BobPixels"] / 2)) * 2
        cx, cy = centre_base[0], centre_base[1] + bob
        img = scene.copy()
        # the bloom (ArtifactBloom.fx) under the item, additive
        tint_t = (math.sin(time * 2.4) + 1) * 0.5
        tint = tuple(int(jade[i] + (gold[i] - jade[i]) * tint_t) for i in range(3))
        pulse = 0.8 + 0.2 * math.sin(time * 2.2)
        alpha = 130 * pulse / 255
        cells = bloom * 0.25
        layer = Image.new("RGB", (W, H), (0, 0, 0))
        lp = layer.load()
        x0, y0 = int(cx - bloom / 2) & ~1, int(cy - bloom / 2) & ~1
        for gy in range(0, int(bloom), 2):
            for gx in range(0, int(bloom), 2):
                u, v = (gx + 1) / bloom, (gy + 1) / bloom
                p = ((math.floor((u * 2 - 1) * cells) + 0.5) / cells, (math.floor((v * 2 - 1) * cells) + 0.5) / cells)
                r = math.hypot(*p)
                if r >= 1:
                    continue
                ang = math.atan2(p[1], p[0])
                halo = max(0.0, 1 - r) ** 2.4
                core = max(0.0, min(1.0, 1 - r * 2.6)) ** 2
                rays = max(0.0, math.cos(ang * 4 + time * 0.6)) ** 16 * (1 - r)
                rays2 = max(0.0, math.cos(ang * 6 - time * 0.9 + 1.3)) ** 22 * (1 - r) * 0.7
                ring = math.exp(-((r - 0.62 - 0.04 * math.sin(time * 2.1)) * 12) ** 2) * 0.45
                val = halo * 0.5 + core * 0.7 + (rays + rays2) * 0.65 + ring
                val = math.floor(max(0.0, min(1.0, val)) * 6) / 6
                if val <= 0:
                    continue
                col = tuple(min(255, int(tint[i] * val * alpha)) for i in range(3))
                for oy in range(2):
                    for ox in range(2):
                        X, Y = x0 + gx + ox, y0 + gy + oy
                        if 0 <= X < W and 0 <= Y < H:
                            lp[X, Y] = col
        add_layer(img, layer)
        # the item, floating, full bright
        blit(img, item, int(cx) - item.width // 2, int(cy) - item.height // 2)
        # the scene filter (ArtifactAura.fx): the bend and its light, per 2 px cell
        src = img.copy()
        sp, dp = src.load(), img.load()
        for gy in range(max(0, int(cy - radius)) & ~1, min(H, int(cy + radius) + 2), 2):
            for gx in range(max(0, int(cx - radius)) & ~1, min(W, int(cx + radius) + 2), 2):
                cell = (gx + 1.0, gy + 1.0)
                dx, dy = cell[0] - cx, cell[1] - cy
                r = math.hypot(dx, dy)
                t = r / radius
                if t > 1:
                    continue
                ang = math.atan2(dy, dx)
                dirx, diry = (dx / r, dy / r) if r > 0.001 else (0.0, 0.0)
                inner = smooth(0.2, 0.36, t)
                outer = 1 - smooth(0.7, 1.0, t)
                band = inner * outer
                n = noise(cell[0] * 0.045 + time * 0.9, cell[1] * 0.045 - time * 0.7)
                swirl = math.sin(ang * 3 + time * 1.8 - t * 6)
                ox = (-dirx * (5 + 7 * n) + -diry * (6 * swirl)) * band
                oy = (-diry * (5 + 7 * n) + dirx * (6 * swirl)) * band
                ox, oy = round(ox * 0.5) * 2, round(oy * 0.5) * 2
                ring = math.exp(-((t - 0.56 - 0.05 * math.sin(time * 2.3)) * 10) ** 2)
                rays = max(0.0, math.cos(ang * 5 + time * 0.8 + n * 1.5)) ** 10 * (1 - t) * inner
                mix = 0.5 + 0.5 * math.sin(time * 2.4 + ang * 2)
                glow = tuple((jade[i] + (gold[i] - jade[i]) * mix) * (ring * 0.24 + rays * 0.32) for i in range(3))
                for oy2 in range(2):
                    for ox2 in range(2):
                        X, Y = gx + ox2, gy + oy2
                        if not (0 <= X < W and 0 <= Y < H):
                            continue
                        sx, sy = min(W - 1, max(0, int(X + ox))), min(H - 1, max(0, int(Y + oy)))
                        rx = min(W - 1, max(0, int(sx + ox * 0.45)))
                        bx = min(W - 1, max(0, int(sx - ox * 0.45)))
                        cr = sp[rx, sy][0]
                        cg = sp[sx, sy][1]
                        cb = sp[bx, sy][2]
                        dp[X, Y] = (min(255, int(cr + glow[0])), min(255, int(cg + glow[1])), min(255, int(cb + glow[2])), 255)
        text(img, (6, 4), "ARTIFACT ON THE GROUND: floating, bloom, the light bent round it", small)
        text(img, (6, 18), "(both shaders re-evaluated in Python per 2 px cell)", small, (190, 196, 205))
        frames.append(img)
    save_gif(frames, OUT + "2026-12-03_artifact-aura.gif", ms=50, scale=2)


# --- the sprites --------------------------------------------------------------------------------------------------------
def scene_items(font, small):
    parts = [
        ("Star of Honor", load("Content/OldBrassTown/Accessories/StarOfHonor.png")),
        ("its star", load("Content/OldBrassTown/Accessories/StarOfHonorStar.png")),
        ("poster tiles", load("Content/Secrets/Wanted/WantedPosterTile.png")),
        ("its icon", load("Content/Secrets/Wanted/WantedPosterIcon.png")),
        ("marker", load("Content/Secrets/Wanted/QuestMarker.png")),
        ("the Fungimancer's prism eyes (8 frames, 2 breath rows)", load(FB + "Fungimancer_PrismEyes.png")),
    ]
    sc = 3
    W = sum(p.width * sc + 24 for _, p in parts) + 24
    Hh = max(p.height for _, p in parts) * sc + 40
    img = Image.new("RGBA", (W, Hh * 2), (0, 0, 0, 255))
    for row, bg in enumerate(((30, 30, 36), (196, 214, 232))):
        img.paste(Image.new("RGBA", (W, Hh), bg + (255,)), (0, row * Hh))
        x = 24
        for name, p in parts:
            img.alpha_composite(p.resize((p.width * sc, p.height * sc), Image.NEAREST), (x, row * Hh + 30))
            if row == 0:
                text(img, (x, 8), name, small)
            x += p.width * sc + 24
    img.save(OUT + "2026-12-03_items-0-16-0.png")
    print("wrote", OUT + "2026-12-03_items-0-16-0.png")


SCENES = {"prism": scene_prism, "missile": scene_missile, "cloud": scene_cloud, "spawns": scene_spawns, "poster": scene_poster,
          "research": scene_research, "star": scene_star, "aura": scene_aura, "items": scene_items}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(SCENES))
    a = ap.parse_args()
    font = ImageFont.truetype(FONT, 14)
    small = ImageFont.truetype(FONT, 11)
    for name in a.only.split(","):
        SCENES[name.strip()](font, small)


if __name__ == "__main__":
    main()
