"""Previews for 0.102.0 (D5): the Werewolf of Wall Street, the Puzzling Altar, the new orbs, the Tesla coils and their vault. Run from the repo root:

    python -P tools/sim/update_0_102_0_sim.py --font DIR/mouse --shots DIR --cursor FILE --old FILE --only wolf,altar,ruins,orbs,coil

What is real: every frame of the altar, the ruins, the Ascension Table, the coils and the door is a picture the mod's own drawing code made on the test server, in the world it generated (tools/server-test --only batch102 with
COGTEST_PART=altarseen or coilseen, and batch101 with COGTEST_PART=draw, each with COGTEST_FILM=1; --shots is where their work/save/shots were put together). The mouse in the altar's window is drawn here, where the test held it
(--cursor: vanilla's Images/UI/Cursor_0 as a PNG). The Werewolf's frames are his sheet's, on a street drawn here (--old: his sheet as it was before). What is not: the game's lighting (the server has none: all is evenly lit, and made
a little brighter here), sound, and the wait between two hops of the sleepless piece, which is five seconds and cut short.
"""
import argparse
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_0_101_0_sim import Font, centred, load, put, save  # noqa: E402

DAY = "docs/media/2026-12-31_"
TITLE, PALE, GROUND = (255, 240, 190), (222, 222, 232), (24, 22, 32)


def bright(im, k):
    return im.convert("RGB").point(lambda v: min(255, int(v * k)))


def film(a, name):
    return sorted(os.path.join(a.shots, f) for f in os.listdir(a.shots) if re.fullmatch(re.escape(name) + r"_\d+\.png", f))


# ---- the Werewolf of Wall Street ---------------------------------------------------------------------------------------------------------------------------------------------


def street(w, h, floor):
    """A stone front and a pavement at dusk: dull, so that whoever walks there stands out."""
    rnd = random.Random(11)
    page = Image.new("RGB", (w, h), (52, 50, 62))
    d = ImageDraw.Draw(page)
    for row in range(0, floor, 20):
        off = 0 if row // 20 % 2 else -30
        for x in range(off, w, 60):
            v = rnd.choice(((60, 58, 71), (56, 54, 67), (64, 62, 76)))
            d.rectangle((x, row, x + 57, row + 17), fill=v)
            d.rectangle((x, row, x + 57, row + 1), fill=(74, 72, 88))
    d.rectangle((0, floor, w, h), fill=(70, 70, 82))
    for x in range(0, w, 64):
        d.rectangle((x, floor, x + 61, floor + 11), fill=(112, 112, 126))
        d.rectangle((x, floor, x + 61, floor + 1), fill=(152, 152, 168))
    return page


def wolf(font, a):
    """As he was and as he is, walking on the spot; under them what else he does, and his shimmered form."""
    new, old, shimmer = load("Content/Town/Broker.png"), load(a.old), load("Content/Town/Broker_Shimmer.png")

    def cell(sheet, f, zoom):
        tall = sheet.height // 25
        im = sheet.crop((0, f * tall, sheet.width, (f + 1) * tall))
        return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
    w, h, one, two = 760, 520, 236, 452
    back = street(w, one + 24, one)
    page = Image.new("RGB", (w, h), GROUND)
    page.paste(back, (0, 0))
    page.paste(street(w, two + 24 - one - 24, two - one - 24), (0, one + 24))
    frames = []
    for n in range(56):
        im = page.copy()
        for x, sheet, label in ((190, old, "Before"), (570, new, "Now")):
            c = cell(sheet, 2 + n % 14, 3)
            put(im, c, (x - c.width // 2, one + 4 * 3 - c.height))                    # the game draws a town NPC four px under its foot line
            font.draw(im, label, (x, 14), TITLE, 1.0, True)
        talk = 16 + (n // 6) % 2
        for x, sheet, f, label in ((95, new, 0, "Standing"), (285, new, talk, "Talking"), (475, new, 18, "Sitting"), (665, shimmer, 2 + n % 14, "Shimmered")):
            c = cell(sheet, f, 2)
            put(im, c, (x - c.width // 2, two + 4 * 2 - c.height))
            font.draw(im, label, (x, two + 32), PALE, 0.8, True)
        frames.append(im)
    save(frames, a, DAY + "town-werewolf-of-wall-street.gif")


# ---- the Puzzling Altar ---------------------------------------------------------------------------------------------------------------------------------------------------------


def altar(font, a):
    """Its window, the drawing put together by hand: the test's own hand, with the mouse where it was."""
    mouse = [tuple(int(v) for v in q.split(",")) for q in open(os.path.join(a.shots, "ruin_hand.txt")).read().split(";") if q]
    hand = load(a.cursor)
    frames = []
    for path, (x, y, down) in zip(film(a, "ruin_hand"), mouse):
        im = Image.open(path).convert("RGBA")
        page = Image.new("RGB", (im.width + 16, im.height + 16), (30, 38, 44))
        put(page, im, (8, 8))
        put(page, hand if not down else hand.resize((hand.width * 9 // 10, hand.height * 9 // 10), Image.NEAREST), (8 + x, 8 + y))
        frames.append(page)
    save(frames, a, DAY + "secret-puzzling-altar.gif")


def ruins(font, a):
    """Where the pieces are, and what becomes of the table."""
    pool, dust, four = film(a, "ruin_pool"), film(a, "ruin_dust"), [film(a, "ruin_haunt%d" % k) for k in range(4)]
    frames = []
    for n in range(len(dust)):
        page = Image.new("RGB", (1108, 500), GROUND)
        page.paste(bright(Image.open(pool[n % len(pool)]).crop((0, 0, 384, 240)), 1.35), (10, 34))
        end = Image.open(dust[n])
        page.paste(bright(end.crop((0, 0, 448, 240)), 1.35), (650, 34))
        font.draw(page, "One lies under water", (202, 8), TITLE, 0.8, True)
        font.draw(page, "Whole, the table goes to runic dust", (874, 8), TITLE, 0.8, True)
        k = min(n, len(four[0]) - 1)
        for q in range(4):
            page.paste(bright(Image.open(four[q][k]).resize((266, 172), Image.NEAREST), 1.35), (10 + q * 274, 318))
        font.draw(page, "One is never in the same of four places for long (five seconds; cut short here)", (554, 290), TITLE, 0.8, True)
        font.draw(page, "Another is in the ruins' chest,\nand the last is dropped\nby the ruins' enemies.", (522, 110), PALE, 0.72, True)
        frames.append(page)
    save(frames, a, DAY + "secret-puzzling-altar-ruins.gif")


# ---- the orbs -------------------------------------------------------------------------------------------------------------------------------------------------------------------


def orbs(font, a):
    """The two new Cog Orbs beside the old one, and what each does at the table."""
    page = Image.new("RGB", (3 * 536 + 16, 560), GROUND)
    what = (("CogOrb", "Cog Orb", "Improves a stat by 10 to 40%", "%s_Improve" % a.lang), ("EnchantedCogOrb", "Enchanted Cog Orb", "At least 20%. Elites: 4, 7, 14, 28%", "%s_helped_1" % a.lang),
            ("ExaltedCogOrb", "Exalted Cog Orb", "At least 30%. Elites: 1, 2, 5, 14%", "%s_helped_2" % a.lang))
    for k, (name, label, says, shot) in enumerate(what):
        x = 16 + k * 536
        im = load("Content/Ascension/Items/%s.png" % name)
        centred(page, im.resize((im.width * 5, im.height * 5), Image.NEAREST), (x + 110, 104))
        font.draw(page, label, (x + 200, 70), TITLE, 1.0)
        font.draw(page, says, (x + 200, 106), PALE, 0.8)
        put(page, Image.open(os.path.join(a.shots, shot + ".png")).convert("RGBA"), (x, 212))
    path = DAY + "ascension-enchanted-and-exalted-orbs.png"
    page.save(path)
    print("wrote", path, page.size)


# ---- the coils and the vault ---------------------------------------------------------------------------------------------------------------------------------------------------


def coil(font, a):
    """A coil's first kill, blue into green; the vault's lamps, and its door."""
    one, two = film(a, "coil_film"), film(a, "door_film")
    frames = []
    for n in range(14, len(one)):
        page = Image.new("RGB", (830, 330), GROUND)
        page.paste(bright(Image.open(one[n]), 1.25), (10, 32))
        page.paste(bright(Image.open(two[min(n - 14, len(two) - 1)]), 1.25), (420, 32))
        font.draw(page, "A coil that kills turns green", (210, 7), TITLE, 0.8, True)
        font.draw(page, "When all six have, the vault opens", (620, 7), TITLE, 0.8, True)
        frames.append(page)
    save(frames, a, DAY + "data-center-coils-and-vault.gif")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", required=True)
    ap.add_argument("--shots", required=True)
    ap.add_argument("--cursor")
    ap.add_argument("--old")
    ap.add_argument("--only", default="wolf,altar,ruins,orbs,coil")
    ap.add_argument("--lang", default="en-US")
    ap.add_argument("--contacts")
    a = ap.parse_args()
    font = Font(a.font)
    for name in a.only.split(","):
        globals()[name](font, a)


if __name__ == "__main__":
    main()
