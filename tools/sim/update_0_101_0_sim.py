"""Previews for 0.101.0 (D5): the Ascension Table's window, the Banned Cultist and his crucible, the orbs, an item's tooltips (the goggles: armor_preview.py). Run from the repo root:

    python -P tools/sim/update_0_101_0_sim.py --vanilla DIR --font DIR/mouse --shots DIR --only real,town,orbs,tooltips

What is real: both windows are pictures of the mod's own drawing code, made on the test server (tools/server-test --only batch101 with COGTEST_PART=draw and COGTEST_FILM=1 leaves them in work/save/shots: --shots); the rest is put
together from the mod's own pictures, with words in the game's font (--font: Fonts/Mouse_Text.xnb taken apart by tools/fx-bench, mode font). What is not: the screen behind it all.
"""
import argparse
import math
import os
import random
import re
import sys

from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "art", "ascension"))
import update_0_87_0_sim as gif  # noqa: E402

TABS = ("Improve", "Extract", "Imbue", "Corrupt", "Ascend", "Cleanse")
IMPROVED, CORRUPTED, ASCENDED, ERROR, PALE, TITLE = (255, 200, 84), (150, 236, 52), (150, 208, 255), (236, 122, 88), (246, 231, 161), (255, 240, 190)
W, H, GROUND = 520, 336, (38, 44, 62)


class Font:
    """The game's font as ReLogic's DynamicSpriteFont lays it out (kerning: before, width, after)."""

    def __init__(self, base):
        self.glyphs, self.base, self.pages = {}, base, {}
        for line in open(base + ".txt", encoding="utf-8"):
            q = line.split()
            if q[0] == "L":
                self.tall = int(q[1])
            else:
                self.glyphs[chr(int(q[0]))] = (int(q[1]), tuple(int(v) for v in q[2:6]), (int(q[6]), int(q[7])), tuple(float(v) for v in q[8:11]))

    def page(self, k):
        if k not in self.pages:
            self.pages[k] = Image.open("%s_%d.png" % (self.base, k)).convert("RGBA")
        return self.pages[k]

    def width(self, text):
        best = 0
        for line in text.split("\n"):
            x, first, last = 0.0, True, 0.0
            for ch in line:
                g = self.glyphs.get(ch, self.glyphs["?"])
                x += max(0.0, g[3][0]) if first else g[3][0]
                x += g[3][1] + g[3][2]
                first, last = False, g[3][2]
            best = max(best, x - min(0.0, last))
        return best

    def mask(self, text):
        lines = text.split("\n")
        im = Image.new("L", (int(self.width(text)) + 8, self.tall * len(lines) + 12), 0)
        for n, line in enumerate(lines):
            x, first = 0.0, True
            for ch in line:
                p, (gx, gy, gw, gh), (px, py), k = self.glyphs.get(ch, self.glyphs["?"])
                x += max(0.0, k[0]) if first else k[0]
                cell = self.page(p).crop((gx, gy, gx + gw, gy + gh)).getchannel("A")
                at = (int(round(x)) + px, n * self.tall + py)
                im.paste(ImageChops.lighter(im.crop((at[0], at[1], at[0] + gw, at[1] + gh)), cell), at)
                x += k[1] + k[2]
                first = False
        return im

    def draw(self, page, text, at, color, scale, centred=False):
        if not text:
            return
        x, y = at
        if centred:
            x -= self.width(text) * scale / 2
        m = self.mask(text)
        m = m.resize((max(1, round(m.width * scale)), max(1, round(m.height * scale))), Image.BILINEAR)
        x, y = round(x), round(y)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            page.paste((0, 0, 0), (x + dx, y + dy), m)
        page.paste(tuple(int(v) for v in color), (x, y), m)

    def wrap(self, text, room, scale):
        out = []
        for part in text.split("\n"):
            line = ""
            for word in part.split(" "):
                more = (line + " " + word).strip()
                if self.width(more) * scale > room and line:
                    out.append(line)
                    line = word
                else:
                    line = more
            out.append(line)
        return "\n".join(out)

    def fit(self, text, scale, room):
        w = self.width(text) * scale
        return scale * room / w if w > room else scale


def load(path):
    return Image.open(path).convert("RGBA")


def tinted(im, color, strong=1.0):
    r, g, b, a = im.split()
    return Image.merge("RGBA", tuple(ch.point(lambda v, c=c: int(v * c / 255 * strong)) for ch, c in zip((r, g, b), color)) + (a,))


def add(page, im, at):
    """Light: added to what is there."""
    box = (at[0], at[1], at[0] + im.width, at[1] + im.height)
    page.paste(ImageChops.add(page.crop(box), im.convert("RGB")), box)


def put(page, im, at, dim=1.0):
    if dim < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * dim)))
    page.paste(im, (int(at[0]), int(at[1])), im)


def centred(page, im, at, dim=1.0):
    put(page, im, (at[0] - im.width // 2, at[1] - im.height // 2), dim)


def real(font, a):
    """Both windows as they are: pictures the mod's own drawing code made on the test server (--only batch101, COGTEST_PART=draw, COGTEST_FILM=1; work/save/shots)."""
    def shot(name):
        return Image.open(os.path.join(a.shots, name + ".png")).convert("RGBA")
    page = Image.new("RGB", (W * 3 + 40, H * 2 + 30), GROUND)
    for k, tab in enumerate(TABS):
        put(page, shot("%s_%s" % (a.lang, tab)), (10 + k % 3 * (W + 10), 10 + k // 3 * (H + 10)))
    name = "docs/media/2026-12-31_ascension-table-tabs.png"
    page.save(name)
    print("wrote", name, page.size)
    for film, name in (("table", "2026-12-31_ascension-table-at-work.gif"), ("pot", "2026-12-31_town-banned-cultist-disenchanting.gif")):
        frames = []
        for f in sorted(q for q in os.listdir(a.shots) if q.startswith("film_%s_" % film)):
            im = Image.open(os.path.join(a.shots, f)).convert("RGBA")
            out = Image.new("RGB", (im.width + 16, im.height + 16), GROUND)
            put(out, im, (8, 8))
            frames.append(out)
        save(frames, a, "docs/media/" + name)


def town(font, a):
    """The Banned Cultist at home beside an Ascension Table: he walks in, talks, holds up an orb."""
    w, h, floor = 640, 300, 244
    man, table, lit = load("Content/Town/BannedCultist.png"), load("Content/Ascension/Tiles/AscensionTableTile.png"), load("Content/Ascension/Tiles/AscensionTableTile_Glow.png")
    rnd = random.Random(5)
    back = Image.new("RGB", (w, h), (46, 32, 26))
    d = ImageDraw.Draw(back)
    for row in range(0, floor, 16):                                   # a plank wall, dim
        off = rnd.randrange(0, 80)
        for x in range(-off, w, 96):
            v = rnd.choice(((58, 40, 30), (54, 37, 28), (62, 43, 32)))
            d.rectangle((x, row, x + 94, row + 13), fill=v)
            d.rectangle((x, row, x + 94, row + 1), fill=(72, 51, 38))
    d.rectangle((0, floor, w, h), fill=(76, 40, 22))
    for x in range(0, w, 32):
        d.rectangle((x, floor, x + 29, floor + 13), fill=(146, 86, 42))
        d.rectangle((x, floor, x + 29, floor + 1), fill=(212, 154, 90))
        d.rectangle((x + 16, floor + 16, x + 45, floor + 29), fill=(110, 60, 30))
        d.rectangle((x + 16, floor + 16, x + 45, floor + 17), fill=(146, 86, 42))
    tx = 396

    def tablecell(sheet, f):
        cell = Image.new("RGBA", (64, 50), (0, 0, 0, 0))
        for i in range(4):
            for j, tall in enumerate((16, 16, 18)):
                cell.paste(sheet.crop((i * 18, f * 56 + j * 18, i * 18 + 16, f * 56 + j * 18 + tall)), (i * 16, j * 16))
        return cell

    halo = Image.new("RGB", (260, 260))
    hp = halo.load()
    for y in range(260):
        for x in range(260):
            r = math.hypot(x - 130, y - 130) / 130
            v = max(0.0, 1 - r) ** 2
            hp[x, y] = (int(74 * v), int(58 * v), int(112 * v))
    scale, frames, x = 2, [], 40.0
    for t in range(0, 540, 3):
        page = back.copy()
        add(page, halo, (tx + 64 - 130, floor - 60 - 130))
        f = t // 6 % 8
        cell = tablecell(table, f)
        cell.alpha_composite(tablecell(lit, f))
        page.paste(cell.resize((128, 100), Image.NEAREST), (tx, floor - 96), cell.resize((128, 100), Image.NEAREST))
        face = 1                                                       # walks right; his sheet faces left
        if x < 300:
            x += 3.0 * 1.0
            k = 2 + int(x / 9) % 14
        elif t < 400:
            k = 19 if t // 14 % 2 else 0
            if 318 < t < 372:
                k = 16 if t < 336 else 17
        elif t < 470:
            k = 20 if 430 < t < 440 else 0
        else:
            k = (21, 22, 23, 24)[min(3, (t - 470) // 10)] if t < 510 else 0
        body = man.crop((0, k * 56, 40, k * 56 + 56)).transpose(Image.FLIP_LEFT_RIGHT).resize((80, 112), Image.NEAREST)
        page.paste(body, (int(x), floor - 104), body)
        frames.append(page)
    save(frames, a, "docs/media/2026-12-31_town-banned-cultist.gif")


def orbs(font, a):
    """The orbs and the table, large, with their names, on dark and on light."""
    text = open("Localization/%s_Mods.Cogpunk.hjson" % a.lang, encoding="utf-8").read()
    names = ["CogOrb", "FelOrb", "HollowOrb", "FilledHollowOrb", "CleansingOrb", "DivinationOrb"]
    cell, tall = 172, 196
    page = Image.new("RGB", (cell * 6 + 20, tall * 2 + 250), (38, 44, 62))
    ImageDraw.Draw(page).rectangle((0, tall, page.width, tall * 2), fill=(176, 198, 222))
    for row in range(2):
        for k, n in enumerate(names):
            im = load("Content/Ascension/Items/" + n + ".png")
            if n == "FilledHollowOrb":
                im.alpha_composite(tinted(load("Content/Ascension/Items/FilledHollowOrb_Core.png"), (236, 84, 60)))
            big = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
            centred(page, big, (10 + k * cell + cell // 2, row * tall + 78))
            label = re.search(r"\n\t%s: \{\n\t\tDisplayName: (.+)" % n, text).group(1)
            font.draw(page, label, (10 + k * cell + cell // 2, row * tall + 156), (255, 255, 255), font.fit(label, 0.85, cell - 12), True)
    table = load("Content/Ascension/Tiles/AscensionTableTile.png")
    lit = load("Content/Ascension/Tiles/AscensionTableTile_Glow.png")
    for f in range(4):
        out = Image.new("RGBA", (64, 50), (0, 0, 0, 0))
        for sheet in (table, lit):
            one = Image.new("RGBA", (64, 50), (0, 0, 0, 0))
            for i in range(4):
                for j, h in enumerate((16, 16, 18)):
                    one.paste(sheet.crop((i * 18, f * 2 * 56 + j * 18, i * 18 + 16, f * 2 * 56 + j * 18 + h)), (i * 16, j * 16))
            out.alpha_composite(one)
        put(page, out.resize((192, 150), Image.NEAREST), (48 + f * 252, tall * 2 + 36))
    name = "docs/media/2026-12-31_ascension-orbs-and-table.png"
    page.save(name)
    print("wrote", name, page.size)


def tooltips(font, a):
    """What an item says of itself: the lines are those the test server read off the game (--only batch101, part words)."""
    white, good, lock = (255, 255, 255), (120, 190, 120), (190, 150, 140)
    base = ["%s", "Very fast speed", "75% benefit from attack speed boosts", "Very strong knockback"]
    cards = [
        ("Reforged", "Legendary Terra Blade", (255, 40, 100), ["98 melee damage", "9% critical strike chance"], [("+15% damage", good), ("+11% speed", good), ("+5% critical strike chance", good), ("+10% size", good), ("+15% knockback", good)]),
        ("Two stats improved, then corrupted", "Legendary Terra Blade", (255, 40, 100), ["101 melee damage", "11% critical strike chance"], [("+19.1% damage (improved 27%)", IMPROVED), ("+11% speed", good), ("+7% critical strike chance (improved 34%)", IMPROVED), ("+10% size", good),
                                                                                                                             ("+15% knockback", good), ("+18% size (corrupted)", CORRUPTED), ("Can't be reforged or sold", lock)]),
        ("Ascended, and reforged again", "Godly Terra Blade", (255, 40, 100), ["114 melee damage", "16% critical strike chance"], [("+15% damage", good), ("+5% critical strike chance", good), ("+15% knockback", good), ("Ascended I", ASCENDED), ("  +19.1% damage", ASCENDED),
                                                                                                                       ("  +12.4% speed", ASCENDED), ("  +7% critical strike chance", ASCENDED), ("  +13.2% size", ASCENDED), ("  +18.3% knockback", ASCENDED), ("Can't be sold", lock)]),
    ]
    wide, step, scale = 372, 26, 0.88
    page = Image.new("RGB", (wide * 3 + 40, 520), (38, 44, 62))
    d = ImageDraw.Draw(page)
    for k, (what, name, rare, first, rest) in enumerate(cards):
        x = 10 + k * (wide + 10)
        font.draw(page, what, (x + wide // 2, 10), TITLE, 0.9, True)
        lines = [(name, rare)] + [(t, white) for t in first + base[1:]] + [("Material", white)] + rest
        d.rectangle((x, 40, x + wide, 52 + len(lines) * step), fill=(23, 25, 81), outline=(63, 65, 151))
        for j, (text, color) in enumerate(lines):
            font.draw(page, text, (x + 12, 48 + j * step), color, font.fit(text, scale, wide - 24))
    name = "docs/media/2026-12-31_ascension-item-tooltips.png"
    page.save(name)
    print("wrote", name, page.size)


def save(frames, a, name):
    path = name
    day, thing = os.path.basename(name)[:10], os.path.basename(name)[11:-4]
    gif.DATE = day
    gif.write(argparse.Namespace(out=os.path.dirname(name), contacts=None), frames, thing, tpf=3, keep=(IMPROVED, CORRUPTED, ERROR, PALE, (255, 255, 255)))
    print("wrote", path, len(frames), "frames,", round(len(frames) * 0.05, 2), "s,", round(os.path.getsize(path) / 1e6, 2), "MB")
    if a.contacts:
        picks = [frames[int((k + 0.5) * len(frames) / 9)] for k in range(9)]
        w, h = picks[0].size
        sheet = Image.new("RGB", (w * 3 + 12, h * 3 + 12), (90, 90, 90))
        for k, im in enumerate(picks):
            sheet.paste(im, ((k % 3) * (w + 6), (k // 3) * (h + 6)))
        sheet.save(os.path.join(a.contacts, os.path.basename(path)[:-4] + "_contact.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--font", required=True)
    ap.add_argument("--shots")
    ap.add_argument("--only", default="real")
    ap.add_argument("--lang", default="en-US")
    ap.add_argument("--contacts")
    a = ap.parse_args()
    font = Font(a.font)
    for name in a.only.split(","):
        globals()[name](font, a)


if __name__ == "__main__":
    main()
