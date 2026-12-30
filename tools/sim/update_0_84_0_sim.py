"""D5 proofs for Cogpunk 0.84.0: the Naga Scale armor in the nagas' own scales, its tail, its serpent; the two cog-launchers rebuilt. From the repo root:

    python -P tools/sim/update_0_84_0_sim.py --vanilla DIR --trace DIR [--only naga,serpent,sheet,guns] [--out DIR] [--contacts DIR]

--trace: what the test server recorded (tools/server-test): `--only naga --record` (trace_tail.jsonl: the real player's own legs, and the tail as the mod's own code moved and
painted it, pixel for pixel; trace_tail_idle.jsonl: standing, one whole sway). --vanilla: vanilla's textures as PNG (tools/fx-bench, mode xnb).

Writes docs/media/2026-12-27_*:
    armor-naga-scale.gif             waits, runs over a hill, a jump, a high one and the fall from it, turns, stops
    armor-naga-scale-serpent.gif     a debuff, the strike, the coil while the spells come faster, the skin it leaves
    armor-naga-scale.png             the set beside the Naga Mage whose scales it is made of and beside Hallowed armor; its pieces, the scale before and now
    weapon-cog-launchers.gif         both guns fired as fast as they fire, and their eight pictures eight times slower
Left out: sound, the world's light, dust; the damage numbers rise as the game's do.
"""
import argparse
import json
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_83_0_sim as prev  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_83_0_sim import V, add, big, blit, cached, consts, f, fade, g, halo, last, load_trace, sheet, shine, turned, words  # noqa: E402

DATE, TPF = "2026-12-27", 3
NAGA = "Content/Secrets/Nagas/Armor/"
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "")] = fn
    return fn


# ================================================================================================
# the Naga Scale armor
# ================================================================================================
SP = consts(NAGA + "NagaSpiritData.cs", NAGA + "NagaArmorPlayer.cs", NAGA + "NagaArmorBuffs.cs")
BOB = [int(v) for v in "0,0,0,0,0,0,0,-1,-1,-1,0,0,0,0,-1,-1,-1,0,0,0".split(",")]


def ink():
    """The recorded letters' colours: NagaTailData.cs."""
    text = open(NAGA + "NagaTailData.cs", encoding="utf-8").read()
    import re
    def ramp(name):
        return [tuple(int(v) for v in c) for c in re.findall(r"new\((\d+), (\d+), (\d+)\)", re.search(r"%s =(.*?);" % name, text, re.S).group(1))]
    out = {"0": ramp("Edge")[0]}
    for name, first in (("Scales", "1"), ("Belly", "5"), ("Gold", "a")):
        for k, c in enumerate(ramp(name)):
            out.setdefault(chr(ord(first) + k), c)
    return out


def tail(img, row, x, y):
    """The recorded picture, its hip at (x, y)."""
    colours = cached("ink84", ink)
    rows = row["px"]
    im = Image.new("RGBA", (len(rows[0]), len(rows)))
    for j, line in enumerate(rows):
        for i, ch in enumerate(line):
            if ch != ".":
                im.putpixel((i, j), colours[ch] + (255,))
    blit(img, im.resize((im.width * 2, im.height * 2), Image.NEAREST), round(x) + row["tail"][0], round(y) + row["tail"][1])


class Naga:
    """The wearer: NagaArmorPlayer's clocks, its lights, its serpent, drawn as NagaArmorLayers does; the tail as it was recorded."""

    def __init__(self, args):
        self.parts = [sheet(NAGA + n) for n in ("NagaScaleHood_Head", "NagaScaleVestments_Body", "NagaScaleGreaves_Legs")]
        self.idle = load_trace(args, "tail_idle")
        self.strike, self.haste, self.shed, self.turn, self.kick, self.recharge, self.t = 0, 0, 0, 0.0, 0.0, 0, 0

    def tick(self, cast=False):
        self.t += 1
        self.kick = max(0.0, self.kick - 0.05)
        if cast and self.haste > 0:
            self.kick = 1.0
        self.recharge = max(0, self.recharge - 1)
        if self.strike:
            self.strike += 1
            if self.strike > SP["StrikeFrames"] * SP["PictureTicks"]:
                self.strike = 0
        elif self.haste:
            self.turn = (self.turn + (1 + 1.2 * self.kick) / SP["CoilTicks"]) % SP["CoilFrames"]
        if self.haste:
            self.haste -= 1
            if not self.haste:
                self.shed = 1
        elif self.shed:
            self.shed = self.shed + 1 if self.shed <= SP["ShedFrames"] * 4 else 0

    def eat(self, haste):
        self.strike, self.haste, self.recharge, self.turn = 1, haste, int(SP["RechargeTicks"]), 0.0

    def bars(self):
        """NagaLightsLayer: the three bars, as (image, x, y) for the preview's overlay."""
        out, ready, full = [], not self.recharge, 3 * (1 - self.recharge / SP["RechargeTicks"])
        for bar in range(3):
            lit = max(0.0, min(1.0, full - (2 - bar)))
            k = 0.82 + 0.18 * math.sin(self.t / 60 * 2.4 - bar * 0.9) if ready else 0.72 if lit >= 1 else 0 if lit <= 0 else 0.16 + 0.24 * (0.5 + 0.5 * math.sin(self.t / 12))
            if k > 0:
                y = 30 + bar * 4
                out.append((fade(sheet(NAGA + "NagaScaleVestments_Bars").crop((20, y, 26, y + 2)), k), 20, y))
        return out

    def eyes(self, bob, lift):
        lights = sheet(NAGA + "NagaScaleHood_Eyes").crop((0, 0, 40, 56))
        return [(lights, 0, 2 * bob - lift)] if not self.recharge or self.haste or self.strike else []

    def spirit(self, img, x, y, near):
        if self.strike:
            k, strength, light = min(int(SP["StrikeFrames"]) - 1, self.strike // int(SP["PictureTicks"])), min(0.88, self.strike / 6), 0.30
        elif self.haste:
            k, strength, light = int(SP["Coil"]) + int(self.turn) % int(SP["CoilFrames"]), 0.74 + 0.14 * self.kick, 0.24 + 0.40 * self.kick
        elif self.shed:
            k, strength, light = int(SP["Shed"]) + min(int(SP["ShedFrames"]) - 1, self.shed // 4), 0.85 * (1 - self.shed / (SP["ShedFrames"] * 4) * 0.5), 0
        else:
            return
        if not near and light:
            shine(img, x, y, 130, 0.26 + 0.24 * self.kick, (40, 190, 120))
        cw, ch, cols = int(SP["CellWidth"]), int(SP["CellHeight"]), int(SP["Columns"])
        name = NAGA + ("NagaSpirit_Front" if near else "NagaSpirit_Back")
        pic = cached(("spirit", near, k), lambda: sheet(name).crop((k % cols * (cw + 2), k // cols * (ch + 2), k % cols * (cw + 2) + cw, k // cols * (ch + 2) + ch)))
        if not near:
            pic = cached(("spirit dim", k), lambda: f.lit(pic, (170, 200, 190)))
        at = (round(x) - int(SP["OriginX"]), round(y) - int(SP["OriginY"]))
        blit(img, fade(pic, strength), *at)
        if light:
            glow = cached(("spirit glow", near, k), lambda: ImageChops.multiply(Image.composite(pic.convert("RGB"), Image.new("RGB", pic.size), pic.getchannel("A")), Image.new("RGB", pic.size, (120, 255, 190))))
            add(img, glow, at, light * strength)

    def man(self, frame):
        lift = ap.HEADGEAR_OFFSET[frame] - 2
        return ap.compose(*self.parts, frame, BOB, skin=True, face=False, overlay=self.bars(), crown=self.eyes(BOB[frame], lift))

    def draw(self, img, x, feet, frame=0, icon=None, row=None, face=1):
        """`x`: their middle, `feet`: the ground under them (the game stands them 2 px into it); `row`: the tail's record, else it stands and sways."""
        x, feet = round(x), round(feet)
        mx, my, top = x, feet - 21, feet - 52
        self.spirit(img, mx, my, False)
        row = row or self.idle[self.t % len(self.idle)]
        tail(img, row, x - 20 + (14 if face == 1 else 26), top + 38 + ap.HEADGEAR_OFFSET[frame] - 2)
        man = self.man(frame)
        from_ = (SP["Bite"] + 2) * SP["PictureTicks"]
        if self.strike > from_:
            k = math.sin(math.pi * min(1.0, (self.strike - from_) / 16))
            r, gg, b, a = man.split()
            man = Image.merge("RGBA", (r.point(lambda v: int(v * (1 - 0.3 * k))), gg.point(lambda v: min(255, int(v + 70 * k))), b.point(lambda v: min(255, int(v + 24 * k))), a))
        blit(img, man if face == 1 else ImageOps.mirror(man), x - 20, top - 2)
        if self.strike and icon is not None:
            bite = SP["Bite"] * SP["PictureTicks"]
            tx, ty = mx + SP["PreyX"], my + SP["PreyY"]
            if self.strike < bite:
                t = min(1.0, self.strike / 10)
                w = 1 - (1 - t) ** 2
                ix, iy = mx + (tx - mx) * w + (self.strike // 2 % 2 * 2 - 1 if self.strike > 10 else 0), my + (ty - my) * w
                shine(img, ix, iy, 78, 0.55 * t, (190, 60, 210))
                blit(img, fade(icon, t), round(ix) - 16, round(iy) - 16)
            elif self.strike < bite + 12:
                t = (self.strike - bite) / 12
                shine(img, tx, ty, 50 + 110 * t, 0.95 * (1 - t), (150, 255, 200))
        self.spirit(img, mx, my, True)


@scene
def scene_naga(args):
    """The recorder's own field, the real player's own legs, the tail as the mod's code moved and painted it."""
    rows = load_trace(args, "tail")
    Z, W, H = 3, 236, 176
    left0 = min(r["p"][0] for r in rows) - W
    base = rows[0]["p"][1]                                                        # the flat ground (world px)
    first = math.floor(left0 / 16)
    cols = math.ceil((max(r["p"][0] for r in rows) + W - left0) / 16) + 2
    x0 = rows[0]["p"][0]
    column = lambda c: 58 + round((c * 16 + 8 - x0) / 16)                          # noqa: E731    the recorder's columns: it stands on 58
    up = lambda c: 2 if 81 <= c < 87 else 1 if 76 <= c < 92 else 0                 # noqa: E731    Recorder.Height
    deep = 8
    land = last.Land([deep - up(column(first + k)) for k in range(cols)], deep + 12, V(args, "Tiles_2"), V(args, "Tiles_0"), 0.62)
    back = last.sky(W, H, (44, 40, 86), (150, 104, 128), 9)
    who, shots, cx, cy = Naga(args), [], x0, base - 40.0
    for t, row in enumerate(rows):
        x, bottom, face, frame = row["p"][:4]
        who.tick()
        cx += (x + row["p"][5] * 6 - cx) * 0.12
        cy += (min(base - 34, bottom - 26 + row["p"][6] * 5) - cy) * 0.20
        if t % TPF:
            continue
        left, top = round(cx - W / 2), round(cy - H * 0.60)
        im = back.copy()
        gx, gy = first * 16 - left, round(base) - deep * 16 - top
        im.paste(land.img, (gx, gy), land.img)
        who.draw(im, x - left, bottom - top, int(frame), row=row, face=int(face))
        shots.append(big(im, Z))
    g.SLACK["armor-naga-scale"] = 6
    g.save(shots, "armor-naga-scale", args, (180, 120, 540, 440))


@scene
def scene_serpent(args):
    """Venom comes, is held up, struck and swallowed; spells a fifth faster for half the mana while it is wound round them (6 of its 15 seconds), more venom does nothing; its skin
    falls."""
    Z, W, H = 3, 300, 150
    floor = 7 * 16
    back = last.sky(W, H, (24, 26, 44), (52, 58, 78), 8)
    land = last.Land([7] * (W // 16 + 1), 10, V(args, "Tiles_1"), None, 0.5)
    who, shots, x = Naga(args), [], 96
    life, mana, pops, bolts, icon = 212, 58, [], [], V(args, "Buff_70")
    use, wait, note = 26, 0, "ready: the bars, the crown and the eyes alight"
    for t in range(560):
        darts = [60 - t, 252 - t]
        if t == 62:
            who.eat(330)
            note = "a debuff: the serpent takes it"
            pops.append([x, 40, 0, "-38", (255, 80, 70)])
            life -= 38
        if t == 64:
            life, mana = life + 75, mana + 75
            pops += [[x - 14, 56, 0, "+75", (90, 255, 110)], [x + 14, 50, 0, "+75", (110, 160, 255)]]
        if t == 120:
            note = "spells 20% faster for half the mana, 15 seconds (six of them here)"
        if t == 236:
            note = "venom again: they are immune to it meanwhile"
        if t == 254:
            life -= 38
            pops.append([x, 40, 0, "-38", (255, 80, 70)])
        if t == 396:
            note = "it leaves its skin; two minutes, a bar at a time, and it is back"
        cast = False
        if (20 <= t < 50 or t > 118) and t < 540:
            wait -= 1
            if wait <= 0:
                wait = use if not who.haste else round(use / (1 + SP["CastingSpeed"] / 100))
                bolts.append([x + 24, floor - 27, 0])
                mana -= 5 if who.haste else 10
                cast = True
        if t % 9 == 0 and mana < 190:
            mana += 1
        who.tick(cast)
        for b in bolts:
            b[0], b[2] = b[0] + 5.2, b[2] + 1
        bolts = [b for b in bolts if b[0] < W + 20]
        for p in pops:
            p[1], p[2] = p[1] - 0.45, p[2] + 1
        pops = [p for p in pops if p[2] < 46]
        if t % TPF:
            continue
        im = back.copy()
        im.alpha_composite(land.img.crop((0, 0, W, H)), (0, 0))
        busy = (20 <= t < 50 or t > 118) and t < 540
        for dart in darts:                                                        # what hits them
            if -1 < dart < 30:
                dx = x + dart * 7.5
                for n in range(5, -1, -1):
                    shine(im, dx + n * 5, floor - 25, 16 - n * 2, 0.8 - n * 0.12, (170, 60, 220))
        who.draw(im, x, floor, 3 if busy else 0, icon=icon)
        if busy:
            blit(im, V(args, "Item_165").resize((21, 24), Image.NEAREST), x + 8, floor - 38)
        for bx, by, age in bolts:
            for n in range(6, -1, -1):
                s = 18 - n * 2
                add(im, halo(s, s, (40, 90, 230)), (bx - n * 5 - s / 2, by + math.sin((age - n) * 0.5) * 3 - s / 2), 0.9 - n * 0.12)
        out = big(im, Z).convert("RGBA")
        for px, py, age, s, c in pops:
            words(out, px * Z, py * Z, s, c, 22)
        words(out, 14, 10, "Life %d   Mana %d" % (life, mana), (214, 224, 236), 18, centre=False)
        words(out, 14, H * Z - 30, note, (150, 240, 196), 17, centre=False)
        shots.append(out.convert("RGB"))
    g.SLACK["armor-naga-scale-serpent"] = 8
    g.save(shots, "armor-naga-scale-serpent", args, (120, 60, 620, 380))


@scene
def scene_sheet(args):
    """The set, the naga it is made of, Hallowed armor, its pieces, and the scale as it was."""
    Z, W, H, foot = 4, 340, 184, 138
    page = Image.new("RGBA", (W, H), (58, 66, 88, 255))
    ImageDraw.Draw(page).rectangle((0, foot + 8, W, H), fill=(44, 50, 68, 255))
    mage = Image.new("RGBA", (132, 140))
    for p in ("_Far", "", "_Near", "_Glow"):
        mage.alpha_composite(sheet("Content/Secrets/Nagas/NagaMage" + p).crop((0, 0, 132, 140)))
    blit(page, ImageOps.mirror(mage), 4, foot - 134)
    who = Naga(args)
    who.t = 40
    who.draw(page, 174, foot, 0)
    rows = load_trace(args, "tail")
    k = max((i for i, r in enumerate(rows) if r["p"][3] in (8, 9, 10) and r["p"][2] == 1 and i < 100), key=lambda i: rows[i]["p"][5])
    who.draw(page, 254, foot, int(rows[k]["p"][3]), row=rows[k])
    parts = [V(args, "Armor_Head_42"), V(args, "Armor_Body_24"), V(args, "Armor_Legs_23")]
    blit(page, ap.compose(*parts, 0, [0] * 20, skin=True), 312 - 20, foot - 54)
    x = 14
    for n in ("Armor/NagaScaleHood", "Armor/NagaScaleVestments", "Armor/NagaScaleGreaves", "NagaScale", "Armor/SerpentsHaste"):
        im = sheet("Content/Secrets/Nagas/" + n)
        page.alpha_composite(im, (x, foot + 11 + (32 - im.height) // 2))
        x += im.width + 14
    out = big(page, Z).convert("RGBA")
    for px, s in ((78, "Naga Mage"), (174, "Naga Scale armor"), (254, "running"), (312, "Hallowed")):
        words(out, px * Z, 10, s, (232, 226, 200), 20)
    path = "%s/%s_armor-naga-scale.png" % (args.out, DATE)
    out.convert("RGB").save(path, optimize=True)
    print(path, out.size)


# ================================================================================================
# the launchers
# ================================================================================================
@scene
def scene_guns(args):
    """Both, fired as fast as they fire; beside each its eight pictures, eight times slower."""
    Z, W, H, use, slow = 3, 300, 206, 24, 8
    back = last.sky(W, H, (58, 66, 92), (96, 104, 128), 7)
    guns = (("Content/Mechanist/Weapons/CogLauncher", "Cog-launcher", 13.0, 34.0, [ap.load_frames(p, 1)[0] for p in f.SETS["Brass"]], None),
            ("Content/CogCultists/Weapons/RunecogLauncher", "Runecog Launcher", 14.5, 38.0, [ap.load_frames(p, 1)[0] for p in prev.CULT], 38))
    rusted = sheet("Content/Scrap/Items/RustedCog")
    flying, shots = [[], []], []
    for t in range(use * slow):
        im = back.copy()
        for n, (gun, name, speed, muzzle, parts, _) in enumerate(guns):
            cx, cy = 34, 62 + n * 100
            ImageDraw.Draw(im).rectangle((0, cy + 21, 146, cy + 25), fill=(74, 62, 56, 255))
            if t % use == 0:
                flying[n].append([cx + muzzle, cy - 2.0, 0.0])
            for c in flying[n]:
                c[0], c[2] = c[0] + speed, c[2] + 0.36
            flying[n] = [c for c in flying[n] if c[0] < 150]
            if t % TPF:
                continue
            for x, y, a in flying[n]:
                if n:
                    prev.cog(im, x, y, a, "Middle")
                else:
                    turned(im, rusted, (12, 12), (x, y), a)
            prev.gunner(im, parts, gun, 3, (t % use) / use, cx, cy, 0.0)
        if t % TPF:
            continue
        ImageDraw.Draw(im).rectangle((146, 0, W, H), fill=(40, 46, 66, 255))
        out = big(im, Z).convert("RGBA")
        for n, (gun, name, *_) in enumerate(guns):
            d = consts(gun + "Data.cs")
            w, h, k = int(d["Width"]), int(d["Height"]), t // slow // 3 % int(d["Frames"])
            pic = sheet(gun + "_Held").crop((0, k * (h + 2), w, k * (h + 2) + h)).resize((w * 5, h * 5), Image.NEAREST)
            blit(out, pic, 146 * Z + (154 * Z - w * 5) // 2, 26 + n * 100 * Z - (10 if n else 14))
            words(out, 12, 12 + n * 100 * Z, name, (244, 226, 176), 20, centre=False)
        words(out, 146 * Z + 12, H * Z - 26, "the reload, eight times slower", (176, 186, 210), 16, centre=False)
        shots.append(out.convert("RGB"))
    g.SLACK["weapon-cog-launchers"] = 5
    g.save(shots, "weapon-cog-launchers", args, (40, 40, 860, 580))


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
