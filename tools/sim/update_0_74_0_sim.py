"""D5 proofs for Cogpunk 0.74.0: the Magical Snail drawn again, and what it does when its garden is torn up. Run from the repo root:

    python -P tools/sim/update_0_74_0_sim.py --regions DIR --vanilla DIR --before DIR [--only snail,rage] [--out docs/media] [--contacts DIR]

--regions: the server test's recording (tools/server-test --only garden --record: region_ruin0.json on, a generated garden dumped before and after
each of the real bombs set off in it, and trace_ruin.json). --vanilla: vanilla textures as PNG. --before: a folder with 0.73.0's snail (its sheets).

    grotto-garden.png                      the garden as the world made it, by its own lights and by daylight, and its size beside a hive's
    grotto-garden-magical-snail.gif        a visit: the talk, the last flowers, the reward
    grotto-garden-snail-rage.gif           four bombs in its garden: its lamps turn red, it rears up, it is gone, and the quest with it
    grotto-garden-magical-snail-frames.png before and now beside a player, every frame, the burst, the fruit, the icons, the vines

Left out: sound, most dust. The visit is scripted (the quest itself runs in the server test); the waterfall is drawn from vanilla's texture as the game
would; the light is worked out as vanilla spreads it (tools/sim/region.py).
"""
import argparse
import json
import math
import os
import random
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import region  # noqa: E402
import update_0_72_0_sim as now  # noqa: E402
from update_0_65_0_sim import blit, load, snap, vanilla  # noqa: E402
from update_2026_10_27_sim import TPF, consts  # noqa: E402

base, bz, rf = now.base, now.bz, now.rf
base.DATE = "2026-12-24"
HOME = "Content/Secrets/GrottoGarden/"
SNAIL, FRUIT = HOME + "MagicalSnail", HOME + "EternalFruit"
N, NT = consts(SNAIL + "RigData.cs", SNAIL + ".cs"), base.tables(SNAIL + "RigData.cs")
HERBS = (313, 314, 315, 316, 317, 318, 2358)
HERB_NAMES = ("Daybloom", "Moonglow", "Blinkroot", "Deathweed", "Waterleaf", "Fireblossom", "Shiverthorn")
RED, GREEN, GOLD_TEXT, WHITE = (236, 113, 40), (140, 238, 128), (236, 214, 112), (238, 241, 243)
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


def lit(im, at, light):
    """`im` under a light map (None: full light), its place on the map `at`."""
    if light is None:
        return im
    box = (at[0], at[1], at[0] + im.width, at[1] + im.height)
    out = ImageChops.multiply(im.convert("RGB"), light.crop(box)).convert("RGBA")
    out.putalpha(im.getchannel("A"))
    return out


def strong(im, k):
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0.0, min(1.0, k)))))
    return im


class Snail:
    """MagicalSnail as a client draws it (Live, PreDraw)."""

    def __init__(self, flip):
        self.flip, self.circle, self.haste, self.temper, self.clock, self.shine = flip, 0.6, 0.011, 0.0, 0, 0.9

    def tick(self, state, upset, n=1):
        for _ in range(n):
            self.clock += 1
            self.haste += ({"Rage": 0.085, "Blaze": 0.05, "Feed": 0.024}.get(state, 0.011) - self.haste) * 0.04
            self.circle = (self.circle + self.haste) % math.tau
            self.temper = max(0.0, min(1.0, self.temper + (0.04 if state == "Rage" or upset else -0.02)))
        self.shine = 1.0 if state in ("Blaze", "Rage") else 0.84 + 0.13 * math.sin(self.clock / 60 * 1.4)

    @staticmethod
    def frame(state, t):
        if state == "Rage":
            k = t // int(N["RageTicks"])
            return int(N["Rage"]) + (k if k < N["RageFrames"] else 4 + t // 4 % int(N["RageFrames"] - 4))
        ticks = {"Idle": "IdleTicks", "Feed": "FeedTicks", "Blaze": "BlazeTicks"}[state]
        return int(N[state]) + t // int(N[ticks]) % int(N[state + "Frames"])

    def cell(self, path, frame):
        w, h, c = int(N["CellWidth"]), int(N["CellHeight"]), int(N["Columns"])
        im = load(path).crop((frame % c * (w + 2), frame // c * (h + 2), frame % c * (w + 2) + w, frame // c * (h + 2) + h))
        return im.transpose(Image.FLIP_LEFT_RIGHT) if self.flip else im

    def at(self, x, y):
        return (x if self.flip else x) * (-1 if self.flip else 1), y

    def halo(self, img, x, y, size, colour, k):
        tex = load("Assets/Effects/SoftHalo.png").convert("RGB")
        n = int(tex.width * size)
        tex = tex.resize((n, n), Image.NEAREST)
        add = ImageChops.multiply(tex, Image.new("RGB", (n, n), tuple(int(v * k) for v in colour)))
        x, y = int(x - n / 2), int(y - n / 2)
        box = (max(0, x), max(0, y), min(img.width, x + n), min(img.height, y + n))
        if box[0] < box[2] and box[1] < box[3]:
            part = img.crop(box)
            out = ImageChops.add(part.convert("RGB"), add.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y)))
            img.paste(out, box[:2])

    def shards(self, img, x, y, behind):
        sheet, c = load(SNAIL + "_Shard.png"), int(N["ShardCell"])
        mx, my = x + self.at(N["CrestX"], 0)[0], y + N["HeartY"] - N["CircleHigh"]
        for k in range(int(N["Circling"])):
            a = self.circle + k * math.tau / N["Circling"]
            if (math.sin(a) < 0) != behind:
                continue
            q = snap(mx + math.cos(a) * N["CircleWide"]), snap(my + math.sin(a) * N["CircleDeep"] + 4 * math.sin(self.clock * 0.03 + k * 1.7))
            bit = sheet.crop((0, k % int(N["Shards"]) * (c + 2), c, k % int(N["Shards"]) * (c + 2) + c))
            if behind:
                a_ = bit.getchannel("A")
                bit = ImageChops.multiply(bit.convert("RGB"), Image.new("RGB", bit.size, (150, 130, 160))).convert("RGBA")
                bit.putalpha(a_)
            blit(img, strong(bit, self.shine), int(q[0] - c / 2), int(q[1] - c / 2))

    def draw(self, img, light, frame, x, y):
        s, t = self.shine, self.temper
        y += 2
        px = lambda name, f=None: x + self.at(N[name] if f is None else NT[name][f], 0)[0]       # noqa: E731
        mix = lambda a, b: tuple(int(u + (v - u) * t) for u, v in zip(a, b))                       # noqa: E731
        self.halo(img, px("CrestX"), y + N["CrestY"] + 20, 2.3, (200, 40, 70), 0.42 * s)
        self.shards(img, x, y, True)
        left, top = x - (int(N["CellWidth"] - N["OriginX"]) if self.flip else int(N["OriginX"])), y - int(N["OriginY"])
        own = (255, 255, 255)
        if light is not None:                                    # the game's one light for the whole of it, and its own (OwnLight)
            own = tuple(max(a, b) for a, b in zip(light.getpixel((min(light.width - 1, max(0, x)), max(0, y - 48))), (168, 166, 200)))
        body = self.cell(SNAIL + ".png", frame)
        dyed = ImageChops.multiply(body.convert("RGB"), Image.new("RGB", body.size, own)).convert("RGBA")
        dyed.putalpha(body.getchannel("A"))
        blit(img, dyed, left, top)
        blit(img, strong(self.cell(SNAIL + "_Glow.png", frame), s * (1 - t)), left, top)
        blit(img, strong(self.cell(SNAIL + "_Anger.png", frame), s * t), left, top)
        lamp = mix((60, 190, 230), (255, 110, 40))
        self.halo(img, px("LampX", frame), y + NT["LampY"][frame], 0.75, lamp, 0.8 * s)
        self.halo(img, px("Lamp2X", frame), y + NT["Lamp2Y"][frame], 0.75, lamp, 0.65 * s)
        self.halo(img, px("HeartX"), y + N["HeartY"], 1.1, mix((220, 170, 70), (255, 110, 30)), 0.38 * s)
        self.shards(img, x, y, False)

    def lights(self, seat, frame):
        """MagicalSnail.Live's lights, for region.light: (tile x, tile y, r, g, b)."""
        s, t, c = 0.9, round(self.temper * 4) / 4, 1 - round(self.temper * 4) / 4                  # (its breath left out: the ground's light holds still)
        at = lambda x, y: ((seat[0] + self.at(x, 0)[0]) / 16, (seat[1] + y) / 16)                 # noqa: E731
        return [at(N["CrestX"], N["CrestY"]) + (1.05 * s, 0.36 * s, 0.44 * s), at(N["HeartX"], N["HeartY"]) + (0.85, 0.55 + 0.12 * c, 0.18 + 0.12 * c),
                at(NT["LampX"][frame], NT["LampY"][frame]) + (0.35 + 0.75 * t, 0.42 + 0.36 * c, 0.12 + 0.80 * c),
                at(NT["Lamp2X"][frame], NT["Lamp2Y"][frame]) + (0.28 + 0.65 * t, 0.36 + 0.30 * c, 0.10 + 0.68 * c)]


def waterfall(img, g, x0, y0, t):
    """Vanilla's waterfall off the half block by the spring: its texture's strip, sliding, down to the pool."""
    ix, iy, iw, ih = g.inside
    lip = next(((x, y) for y in range(iy, iy + ih) for x in range(ix, ix + iw) if g.at(x, y)[7] == 9 and any((g.at(x + s, y) or [0] * 8)[6] > 0 for s in (-1, 1))), None)
    if not lip:
        return
    way = 1 if g.at(lip[0] - 1, lip[1])[6] > 0 else -1          # it falls on the side away from the spring
    x, y = lip[0] + way, lip[1]
    while y < g.y + g.h and not g.solid(x, y) and g.at(x, y)[6] == 0:
        f = 32 * (t // 4 % 16)
        strip = vanilla("Waterfall_0").crop((f, 24, f + 32, 32 if y == lip[1] else 40))
        strip = strong(strip.transpose(Image.FLIP_LEFT_RIGHT) if way > 0 else strip, 0.7)
        blit(img, strip, (x - x0) * 16 - (16 if way > 0 else 0), (y - y0) * 16 + (8 if y == lip[1] else 0))
        y += 1


class Place:
    """A stretch of a dumped garden, drawn under its lights."""

    def __init__(self, g, x0, y0, w, h):
        self.g, self.x0, self.y0, self.w, self.h = g, x0, y0, w, h
        back, front, self.water, self.glow = g.draw(x0, y0, w, h)
        self.still = back
        self.still.alpha_composite(front)

    def map(self, lights, ambient):
        return self.g.lightmap(self.g.light(self.g.vines() + lights, ambient), self.x0, self.y0, self.w, self.h)

    def ground(self, light, t):
        img = self.still.copy()
        waterfall(img, self.g, self.x0, self.y0, t)
        return ImageChops.multiply(img.convert("RGB"), light).convert("RGBA")

    def over(self, img, light):
        wet = ImageChops.multiply(self.water.convert("RGB"), light).convert("RGBA")
        wet.putalpha(self.water.getchannel("A"))
        img.alpha_composite(wet)
        img.alpha_composite(self.glow)


def montage(frames, box=None):
    pics = [f.crop(box) if box else f for f in frames]
    w, h = pics[0].width // 2, pics[0].height // 2
    out = Image.new("RGB", (4 * w, -(-len(pics) // 4) * h))
    for k, f in enumerate(pics):
        out.paste(f.resize((w, h), Image.NEAREST), (k % 4 * w, k // 4 * h))
    return out


def table_of(*parts):
    """A palette image of the colours of (picture, how many) pairs."""
    colours = []
    for part, n in parts:
        q = part.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()[:3 * n]
        colours += q + [0] * (3 * n - len(q))
    table = Image.new("P", (1, 1))
    table.putpalette(colours + [0] * (768 - len(colours)))
    return table


def save(sc, name, args, focus):
    """Each frame holds only the pixels that changed, in a palette made for them alone: true colours, and what stands still costs nothing. The first
    frame gives most of its palette to what is inside `focus` (px of the frame)."""
    path, frames = "%s/%s_%s.gif" % (args.out, base.DATE, name), sc.frames
    out = [frames[0].quantize(palette=table_of((frames[0].crop(focus), 150), (frames[0], 105)), dither=Image.Dither.NONE)]
    for last, f in zip(frames, frames[1:]):
        same = ImageChops.difference(f, last).convert("L", (1, 1, 1, 0)).point(lambda v: 255 if v == 0 else 0)
        box = ImageChops.invert(same).getbbox() or (0, 0, 1, 1)
        moved = f.crop(box)
        moved.paste((0, 0, 0), (0, 0), same.crop(box))
        step = f.quantize(palette=table_of((moved, 255)), dither=Image.Dither.NONE)
        step.paste(255, (0, 0), same)
        out.append(step)
    out[0].save(path, save_all=True, append_images=out[1:], duration=TPF * 1000 // 60, loop=0, optimize=False, disposal=1, transparency=255)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(out), len(out) * TPF / 60, os.path.getsize(path) / 1e6))
    if args.contacts:
        im, pics = Image.open(path), []
        for k in range(20):
            im.seek(round(k * (len(out) - 1) / 19))
            pics.append(im.convert("RGB"))
        montage(pics).save(os.path.join(args.contacts, name + ".png"))


def garden(args, k=0):
    return region.Region(os.path.join(args.regions, "region_ruin%d.json" % k), args.vanilla)


def seat_of(g):
    return (g.stand[0] + g.stand[2] / 2) * 16, g.stand[1] * 16


@scene
def scene_garden(args):
    g = garden(args)
    ix, iy, iw, ih = g.inside
    x0, y0, w, h = ix - 13, iy - 4, iw + 26, ih + 8
    place, seat, snail = Place(g, x0, y0, w, h), seat_of(g), Snail(g.facing > 0)
    snail.tick("Idle", False, 40)
    sx, sy = int(seat[0] - x0 * 16), int(seat[1] - y0 * 16)
    panes = []
    for m in (place.map(snail.lights(seat, 0), (0.08, 0.08, 0.10)), Image.new("RGB", (w * 16, h * 16), (255, 255, 255))):
        img = place.ground(m, 0)
        snail.draw(img, m, 0, sx, sy)
        place.over(img, m)
        panes.append(img)
    font, big = ImageFont.truetype(base.FONT, 16), ImageFont.truetype(base.FONT, 24)
    out = Image.new("RGB", (w * 16 + 32, h * 32 + 330), (30, 32, 38))
    d = ImageDraw.Draw(out)
    d.text((16, 12), "The Grotto-Garden", fill=GOLD_TEXT, font=big)
    d.text((16, 44), "As a new world made it, lit by its own vines and its snail (every tile read back from the generated world)", fill=WHITE, font=font)
    out.paste(panes[0].convert("RGB"), (16, 68))
    d.text((16, 78 + h * 16), "The same, fully lit: the snail's mound, a planter box for each of the seven herbs, the pool and its waterfall, the way in", fill=WHITE, font=font)
    out.paste(panes[1].convert("RGB"), (16, 102 + h * 16))
    y = 118 + h * 32
    d.text((16, y), "Its size, against vanilla's bee hives (51 measured in six test worlds: 54 x 55 tiles on average)", fill=WHITE, font=font)
    x = 16
    for name, bw, bh, col in (("bee hive, 54 x 55", 54, 55, (206, 150, 40)), ("Grotto-Garden, 37 x 33 with its walls", iw + 4, ih + 4, (78, 212, 106))):
        d.rectangle([x, y + 28, x + bw * 2, y + 28 + bh * 2], outline=col, width=3, fill=tuple(v // 4 for v in col))
        d.text((x + bw * 2 + 10, y + 28), name, fill=col, font=font)
        x += bw * 2 + 260
    path = "%s/%s_grotto-garden.png" % (args.out, base.DATE)
    out.crop((0, 0, out.width, y + 28 + 122)).save(path, optimize=True)
    print(path, out.size)


def person(sc, place, light, px, py, k, way):
    """The player, at a walking frame `k` (0 standing), lit."""
    man = ap.compose(*rf.polished(), k, [0] * 20)
    if way > 0:
        man = man.transpose(Image.FLIP_LEFT_RIGHT)
    sx, sy = int(px - place.x0 * 16) - man.width // 2, int(py - place.y0 * 16) - man.height + 2
    blit(sc.img, lit(man, (sx, sy), light), sx, sy)


@scene
def scene_snail(args):
    g = garden(args)
    way, seat = g.facing, seat_of(g)
    w, h = 27, 17
    x0 = g.stand[0] - 4 if way > 0 else g.stand[0] + g.stand[2] + 4 - w
    y0 = g.stand[1] + 4 - h
    place, snail, maps = Place(g, x0, y0, w, h), Snail(way > 0), {}

    def light(man_x, frame):
        k = (int(man_x // 16), 0)
        if k not in maps:
            maps[k] = place.map(snail.lights(seat, frame) + [(k[0], g.stand[1] - 1, 1.15, 1.08, 0.9)], (0.12, 0.12, 0.14))   # and the torch the player carries
        return maps[k]
    sc = base.Scene(w * 16, h * 16, 2, 0)
    sc.origin = (-x0 * 16, -y0 * 16)
    item = lambda t: vanilla("Item_%d" % t)                      # noqa: E731
    given, start, stop = [20, 20, 14, 20, 8, 20, 17], seat[0] + way * 300, seat[0] + way * 122
    ground = lambda x: (g.stand[1] if abs(x - seat[0]) < 82 else g.stand[1] + 1 if abs(x - seat[0]) < 98 else g.stand[1] + 2) * 16       # noqa: E731
    px, talk, give, full, end = start, 66, 200, 380, 590
    for t in range(0, end, TPF):
        walking = px * way > stop * way
        if walking:
            px -= way * 3.0 * TPF
        state, k = ("Idle", t) if t < give else ("Feed", t - give) if t < full else ("Blaze", t - full) if t < full + 210 else ("Idle", t)
        snail.tick(state, False, TPF)
        f = snail.frame(state, k)
        m = light(px, f)
        heart, mouth = (seat[0] - N["HeartX"] * way, seat[1] + N["HeartY"]), (seat[0] - N["MouthX"] * way, seat[1] + N["MouthY"])
        if state == "Feed" and 18 <= k % 60 <= 42:
            for _ in range(2):
                mx, my = mouth[0] + sc.rng.uniform(-8, 8), mouth[1] + sc.rng.uniform(-8, 8)
                sc.spray(mx, my, 1, 1, 89 if sc.rng.random() < 0.4 else 57, (heart[0] - mx) * 0.06, (heart[1] - my) * 0.06 - 1.5, life=26, scale=1.1)
        if state == "Blaze" and t % 6 == 0 or t % 15 == 0:
            j = sc.rng.randrange(len(NT["TipX"]))
            sc.spray(seat[0] - NT["TipX"][j] * way - 8, seat[1] + NT["TipY"][j], 16, 24, 90, sc.rng.uniform(-0.4, 0.4), sc.rng.uniform(-1.2, -0.3), life=30, scale=0.9)
        for _ in range(TPF):
            sc.tick()
        sc.img = place.ground(m, t)
        snail.draw(sc.img, m, f, int(seat[0] - x0 * 16), int(seat[1] - y0 * 16))
        if state == "Feed" and k % 60 < 24:
            u = min(1.0, k % 60 / 15)
            rise = 34 * (1 - u * u * (3 - 2 * u))
            herb = item(HERBS[(2, 4, 6)[k // 60 % 3]])
            hx, hy = snap(mouth[0] - x0 * 16), snap(mouth[1] + rise - y0 * 16)
            snail.halo(sc.img, hx, hy, 0.7, (150, 220, 130), 0.55)
            blit(sc.img, herb, int(hx - herb.width // 2), int(hy - herb.height // 2))
        person(sc, place, m, px, ground(px), 6 + int((start - px) * way / 9) % 14 if walking else 0, way)
        place.over(sc.img, m)
        if t >= full + 24:
            fruit, u = load(FRUIT + ".png"), t - full - 24
            blit(sc.img, fruit, int(px + way * -36 - x0 * 16 - 16), int(snap(ground(px) - 34 + 3 * math.sin(u / 20) - y0 * 16) - 20))
        sc.draw_effects()
        if t < talk:
            words, counts = None, None
        elif t < give:
            words, counts = ("I can smell petals on the wind, even down here.", "There is room in this shell yet."), given
        elif t < full:
            words, counts = ("Ahh... 21 flowers. I can feel each one light up", "in here. More..."), [min(20, v + (t - give) // 12) for v in given]
        else:
            words, counts = ("...Quiet. For the first time in a century, quiet.", "I am full. Take my fruit: I have eaten it for a", "hundred years, and it always grows back."), None
        push(sc, words, counts, item, ("The snail's crystals blaze: it is full at last! Secret quest complete: Gluttonous Snail!", GREEN) if t >= full + 24 else None,
             ("Eternal Fruit: Well Fed for 10 minutes, never runs out, grows back in 10 minutes", GOLD_TEXT) if t >= full + 24 else None)
    cx = int(seat[0] - x0 * 16) * 2
    save(sc, "grotto-garden-magical-snail", args, (max(0, cx - 260), 110, min(sc.w * 2, cx + 230), sc.h * 2 - 60))


def push(sc, words, counts, item, *lines):
    """The frame, with vanilla's chat window as the game lays it out (its colours; two herbs a line) and lines of chat at the bottom."""
    sc.push()
    out, d = sc.frames[-1], ImageDraw.Draw(sc.frames[-1])
    if words:
        x, y, wide = 12, 12, 400
        rows = len(words) + (4 if counts else 0)
        d.rounded_rectangle([x, y, x + wide, y + 24 + rows * 20 + 18], 10, fill=(38, 46, 92), outline=(16, 20, 44), width=3)
        for k, line in enumerate(words):
            d.text((x + 14, y + 10 + k * 20), line, fill=WHITE, font=sc.small)
        if counts:
            for k, name in enumerate(HERB_NAMES):
                cx, cy = x + 14 + k % 2 * 190, y + 12 + (len(words) + k // 2) * 20
                icon = item(HERBS[k])
                icon = icon.resize((max(1, int(icon.width * 0.9)), max(1, int(icon.height * 0.9))), Image.NEAREST)
                out.paste(icon.convert("RGB"), (cx + 10 - icon.width // 2, cy + 10 - icon.height // 2), icon.getchannel("A"))
                d.text((cx + 26, cy), name, fill=WHITE, font=sc.small)
                d.text((cx + 122, cy), "%d/20" % counts[k], fill=GREEN if counts[k] >= 20 else (246, 231, 161), font=sc.small)
        d.text((x + 14, y + 14 + rows * 20), "Give flowers        Close" if counts else "Chat        Close", fill=(250, 214, 90), font=sc.small)
    lines = [q for q in lines if q]
    for k, (line, colour) in enumerate(lines):
        y = out.height - 10 - 26 * (len(lines) - k)
        for ox, oy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            d.text((14 + ox, y + oy), line, fill=(18, 18, 24), font=sc.small)
        d.text((14, y), line, fill=colour, font=sc.small)


def blast(sc, x, y, u):
    """Vanilla's bomb, near enough: a flash, smoke and sparks."""
    if u == 0:
        sc.shake = 4
        for _ in range(26):
            a, v = sc.rng.random() * math.tau, sc.rng.uniform(0.6, 4.2)
            sc.spray(x - 20, y - 20, 40, 40, 31, math.cos(a) * v, math.sin(a) * v, life=34, scale=1.8)
        for _ in range(20):
            a, v = sc.rng.random() * math.tau, sc.rng.uniform(1.0, 6.0)
            sc.spray(x - 12, y - 12, 24, 24, 6, math.cos(a) * v, math.sin(a) * v, life=24, scale=1.6)


@scene
def scene_rage(args):
    trace = json.load(open(os.path.join(args.regions, "trace_ruin.json")))
    g0 = garden(args)
    way, seat = g0.facing, seat_of(g0)
    ix, iy, iw, ih = g0.inside
    x0, y0, w, h = (ix + 1 if way < 0 else ix + iw - 33), iy + 5, 32, 25
    places = [Place(garden(args, k), x0, y0, w, h) for k in range(len(trace) + 1)]
    snail, sc = Snail(way > 0), base.Scene(w * 16, h * 16, 2, 0)
    booms, gap = [], 66
    for k, q in enumerate(trace):
        booms.append(40 + gap * k)
    rage = booms[-1] + 24                                      # the server looks once a second
    lasts, hides, end = int(N["RageLasts"]), int(N["HidesAfter"]), rage + int(N["RageLasts"]) + 100
    puff, cell = load(HOME + "SnailPuff.png"), int(N["PuffCell"])
    maps = {}
    font = ImageFont.truetype(base.FONT, 14)
    for t in range(0, end, TPF):
        stage = sum(t >= b for b in booms)
        upset = any(q["upset"] for q in trace[:stage]) and t > booms[max(0, stage - 1)] + 18 or stage > 1 and trace[stage - 2]["upset"]
        state, k = ("Rage", t - rage) if t >= rage else ("Idle", t)
        snail.tick(state, bool(upset), TPF)
        there = state != "Rage" or k < lasts + hides
        f = snail.frame(state, min(k, lasts + hides)) if there else 0
        key = (stage, round(snail.temper * 4), there)
        if key not in maps:
            maps[key] = places[stage].map(snail.lights(seat, f) if there else [], (0.20, 0.20, 0.23))
        m = maps[key]
        for b, q in zip(booms, trace):
            if 0 <= t - b < TPF:
                blast(sc, q["bomb"][0] * 16 + 8, q["bomb"][1] * 16 + 8, 0)
        if state == "Rage" and k < lasts:
            for _ in range(2):
                dx, dy = sc.rng.uniform(-60, 60), sc.rng.uniform(-92, 0)
                sc.spray(seat[0] + dx, seat[1] + dy, 2, 2, 90 if sc.rng.random() < 0.4 else 6, dx * 0.04, (dy + 46) * 0.04 - 1.5, life=24, scale=1.3)
        for _ in range(TPF):
            sc.tick()
        jolt = snap(sc.shake * (1 if len(sc.frames) % 2 else -1)) if sc.shake > 1.4 else 0
        img = places[stage].ground(m, t)
        if there:
            snail.draw(img, m, f, int(seat[0] - x0 * 16), int(seat[1] - y0 * 16))
        places[stage].over(img, m)
        sc.img = Image.new("RGBA", (sc.w, sc.h), (8, 8, 10, 255))
        sc.origin = (-x0 * 16, -y0 * 16 + jolt)
        blit(sc.img, img, 0, jolt)
        for b, q in zip(booms, trace):                          # the bomb, and its flash
            bx, by = sc.at(q["bomb"][0] * 16 + 8, q["bomb"][1] * 16 + 8)
            if b - 36 <= t < b:
                blit(sc.img, vanilla("Item_166"), int(bx - 11), int(by - 15))
            elif 0 <= t - b < 9:
                snail.halo(sc.img, bx, by, 2.4 - (t - b) * 0.14, (255, 210, 140), 1.0 - (t - b) / 12)
        if state == "Rage" and 0 <= k - lasts < int(N["PuffFrames"]) * 4:
            n = (k - lasts) // 4
            blit(sc.img, puff.crop((0, n * (cell + 2), cell, n * (cell + 2) + cell)), int(seat[0] - x0 * 16 - cell / 2), int(seat[1] - y0 * 16 - 58 - cell / 2) + jolt)
        sc.draw_effects()
        ruin = trace[stage - 1]["ruin"] if stage and t >= booms[stage - 1] else 0
        line = None if t < booms[1] + 24 else (("The Magical Snail's lamps turn red. Somebody is tearing up its garden...", RED),) if t < rage + lasts + int(N["GoneAfter"]) else (
            ("The Magical Snail has seen enough: its garden lies in ruins. It is gone in a burst of magic, and it will not be back.", RED), ("Secret quest failed: Gluttonous Snail.", RED))
        push(sc, None, None, None, *(line or ()))
        out, d = sc.frames[-1], ImageDraw.Draw(sc.frames[-1])   # what the quest log says
        d.rectangle([12, 12, 332, 60], fill=(22, 24, 32), outline=(90, 58, 23), width=2)
        d.text((22, 17), "Its garden: %d%% torn up (past 30%% it leaves)" % ruin, fill=RED if ruin >= 15 else GOLD_TEXT, font=font)
        d.rectangle([22, 40, 322, 50], fill=(46, 50, 59))
        d.rectangle([22, 40, 22 + int(300 * min(1.0, ruin / 60.0)), 50], fill=RED if ruin >= 15 else GOLD_TEXT)
        d.line([22 + 150, 36, 22 + 150, 54], fill=WHITE, width=2)
    cx, cy = int(seat[0] - x0 * 16) * 2, int(seat[1] - y0 * 16) * 2
    save(sc, "grotto-garden-snail-rage", args, (max(0, cx - 220), cy - 290, min(sc.w * 2, cx + 210), cy + 10))


@scene
def scene_frames(args):
    big = lambda im, z: im.resize((im.width * z, im.height * z), Image.NEAREST)                 # noqa: E731

    def shot(f, temper=0.0, shards=False, clock=30):
        img, s = Image.new("RGBA", (240, 190)), Snail(False)
        s.tick("Idle", False, clock)
        s.temper, s.shine = temper, 1.0
        left, top = 124 - int(N["OriginX"]), 178 - int(N["OriginY"])
        if shards:
            s.shards(img, 124, 178, True)
        blit(img, s.cell(SNAIL + ".png", f), left, top)
        blit(img, s.cell(SNAIL + ("_Anger.png" if temper else "_Glow.png"), f), left, top)
        if shards:
            s.shards(img, 124, 178, False)
        b = img.getbbox()
        return img.crop((b[0], b[1], b[2], 178))

    def seq(name, temper=0.0):
        return [shot(f, temper) for f in range(int(N[name]), int(N[name]) + int(N[name + "Frames"]))]
    man = Image.new("RGBA", (40, 64))
    man.alpha_composite(ap.compose(*rf.polished(), 0, [0] * 20), (0, 6))
    src = open(os.path.join(args.before, "MagicalSnailRigData.cs"), encoding="utf-8").read()
    o = {k: int(v) for k, v in re.findall(r"(\w+) = (-?\d+)", src)}
    old = Image.new("RGBA", (170, 130))
    for part in (".png", "_Glow.png"):
        blit(old, Image.open(os.path.join(args.before, "MagicalSnail" + part)).convert("RGBA").crop((0, 0, o["CellWidth"], o["CellHeight"])), 10, 10)
    pupil = Image.open(os.path.join(args.before, "MagicalSnail_Pupil.png")).convert("RGBA")
    for a, b in (("EyeX", "EyeY"), ("Eye2X", "Eye2Y")):
        ex, ey = (int(re.search(r"%s = \{ (-?\d+)" % n, src).group(1)) for n in (a, b))
        blit(old, pupil, 10 + o["OriginX"] + ex - 2 - 3, 10 + o["OriginY"] + ey - 3)
    old = old.crop(old.getbbox())
    vine, glow = load(HOME + "GlowVineTile.png"), load(HOME + "GlowVineTile_Glow.png")
    strands = []
    for c in range(3):
        s = Image.new("RGBA", (16, 96))
        for k, p in enumerate((0, 1, 0, 0, 1, 2)):
            for t in (vine, glow):
                s.alpha_composite(t.crop((c * 18, p * 18, c * 18 + 16, p * 18 + 16)), (0, k * 16))
        strands.append(big(s, 2))
    puff, c = load(HOME + "SnailPuff.png"), int(N["PuffCell"])
    bz.poster("grotto-garden-magical-snail-frames", [("The Magical Snail", []), ("Before (0.73.0), three times its size in game, beside a player", [big(man, 3), big(old, 3)]),
              ("Now: at rest, and with its garden torn up", [big(man, 3), big(shot(0, shards=True), 3), big(shot(int(N["Rage"]) + 6, 1.0, shards=True, clock=90), 3)]), ("At rest (12)", seq("Idle")),
              ("Feeding: it bows to a flower, and the flower's light runs into the shell (10)", seq("Feed")), ("Full at last (10)", seq("Blaze")), ("Its garden ruined (10)", seq("Rage", 1.0)),
              ("Gone (11)", [puff.crop((0, k * (c + 2), c, k * (c + 2) + c)) for k in range(int(N["PuffFrames"]))]),
              ("Eternal Fruit, its recharge, the quest's new icon (four times their size), the glowing vines", [big(load(FRUIT + ".png"), 4), big(load(FRUIT + "Cooldown.png"), 4), big(load(HOME + "GluttonousSnailIcon.png"), 4)] + strands)],
              1560, args)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--regions", required=True)
    p.add_argument("--vanilla", required=True)
    p.add_argument("--before", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    base.ARGS = now.night.ARGS = args
    random.seed(1)
    for name in args.only.split(",") if args.only else SCENES:
        SCENES[name](args)


if __name__ == "__main__":
    main()
