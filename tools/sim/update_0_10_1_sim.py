"""D5 proofs for Cogpunk 0.10.1 (2026-12-02), built from the real sprite sheets. Run from the repo root:

    python -P tools/sim/update_0_10_1_sim.py [--out docs/media] [--only strongbox,open,town]

Writes:
    2026-12-02_oldbrasstown-strongbox.png       the Brass Strongbox redrawn: 0.9.0's frames over 0.10.1's (both styles, the
                                                three lid frames), each put together as the game draws its 2x2 tiles, at 3x
                                                over dark and light; the item; the vault's loot (the Sheriff's Revolver and
                                                the Cursed Whistle, which replaced the Broken Whistle).
    2026-12-02_oldbrasstown-strongbox-open.gif  the locked strongbox, the Sheriff's Key turning it to style 0 (Chest.Unlock:
                                                its frame 36 px left), then the lid opening and shutting on vanilla's timing
                                                (decompiled Chest.UpdateChestFrames: the counter climbs a tick while a player
                                                has it open and falls a tick after; frame 1 between 1 and 9, frame 2 at 10),
                                                at 4x.
    2026-11-04_oldbrasstown-town.png            re-rendered by old_brass_town_sim.town_png: the town with the new strongbox
                                                in its bank vault.

The 0.9.0 sprites are read from the last commit before 0.10.0 (d50919d). Leaves out: lighting, the gold dust of the
unlock (drawn as a few sparks), the player.
"""
import argparse
import io
import os
import random
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from trashtr0m_loot_sim import Gif, TPF, load  # noqa: E402

BEFORE = "d50919d"
TOWN = "Content/OldBrassTown/"
SHEET = TOWN + "Tiles/BrassStrongboxTile.png"
ITEM = TOWN + "Items/BrassStrongbox.png"
LOOT = ((TOWN + "Weapons/SheriffsRevolver.png", "Sheriff's Revolver"),
        ("Content/Bosses/CursedConductor/Items/CursedWhistle.png", "Cursed Whistle"))
OPEN_FULL = 10                                             # Chest.UpdateChestFrames: frame 2 at frameCounter 10
GOLD = (255, 199, 90)
STEAM = (195, 200, 205)


def old_png(path):
    data = subprocess.run(["git", "show", BEFORE + ":" + path], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert("RGBA")


def assembled(sheet, locked, lid):
    """A frame as the game draws it: the 2x2 tiles 16 px apart (the sheet's 2 px gutters dropped), the bottom ones 18
    tall, so it sinks 2 px into the floor."""
    fx, fy = (36 if locked else 0), lid * 38
    out = Image.new("RGBA", (32, 34), (0, 0, 0, 0))
    for dx in range(2):
        for dy in range(2):
            h = 16 if dy == 0 else 18
            out.alpha_composite(sheet.crop((fx + dx * 18, fy + dy * 18, fx + dx * 18 + 16, fy + dy * 18 + h)), (dx * 16, dy * 16))
    return out


def frame_of(counter):
    return 0 if counter <= 0 else 2 if counter >= OPEN_FULL else 1


def floor(img, x0, x1, y, scale):
    """A strip of floor under a chest (plain: the town's blocks are framed tiles)."""
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y, x1, y + 6 * scale], fill=(132, 104, 66, 255))
    d.rectangle([x0, y, x1, y + scale - 1], fill=(170, 136, 88, 255))


def strongbox_png(out, font):
    gif = Gif(font, (1, 1))                                 # its text helper
    S, cw, ch = 3, 32 * 3 + 18, 34 * 3 + 30
    sheets = (("0.9.0", old_png(SHEET)), ("0.10.1", load(SHEET)))
    W = 20 + cw * 6
    H = 40 + len(sheets) * 2 * ch + 150
    img = Image.new("RGBA", (W, H), (24, 22, 30, 255))
    gif.text(img, (10, 10), "Brass Strongbox, 3x: shut, ajar, open (style 0), then the locked style 1 (it never opens)")
    y = 40
    for label, sheet in sheets:
        for bg in ((36, 40, 48), (150, 180, 210)):
            panel = Image.new("RGBA", (W - 20, ch), bg + (255,))
            for k, (locked, lid) in enumerate([(False, 0), (False, 1), (False, 2), (True, 0), (True, 1), (True, 2)]):
                x = 10 + k * cw
                floor(panel, x - 4, x + 32 * S + 4, 12 + 32 * S, S)
                f = assembled(sheet, locked, lid).resize((32 * S, 34 * S), Image.NEAREST)
                panel.alpha_composite(f, (x, 12))
            img.paste(panel, (10, y))
            gif.text(img, (16, y + ch - 22), label, fill=GOLD if label != "0.9.0" else (238, 241, 243))
            y += ch
    y += 10
    gif.text(img, (10, y), "the item (0.9.0, 0.10.1) and the vault's loot since 0.10.1, 2x:")
    y += 26
    x = 10
    for pic in (old_png(ITEM), load(ITEM)) + tuple(load(p) for p, _ in LOOT):
        big = pic.resize((pic.width * 2, pic.height * 2), Image.NEAREST)
        img.alpha_composite(big, (x, y))
        x += big.width + 30
    gif.text(img, (x, y + 12), " + ".join(n for _, n in LOOT), fill=STEAM)
    gif.text(img, (x, y + 32), "(the Broken Whistle is gone)", fill=STEAM)
    img.convert("RGB").save(out)
    print("%s: %dx%d" % (out, W, H))


def open_gif(out, font):
    S = 4
    W, H = 660, 300
    sheet = load(SHEET)
    loot = [load(p) for p, _ in LOOT]
    gif = Gif(font, (W, H), scale=1.0)
    rng = random.Random(5)
    cx, top = 70, 60                                          # the chest's top left at 4x
    unlock_at, open_at, close_at, total = 45, 75, 165, 215
    locked, counter, sparks = True, 0, []
    for tick in range(total):
        if tick == unlock_at:
            locked = False                                    # Chest.Unlock: style 1 -> 0
            for _ in range(14):
                sparks.append([cx + 64 + rng.uniform(-30, 30), top + 70 + rng.uniform(-20, 30), rng.uniform(-1, 1),
                               rng.uniform(-2.5, -0.5), 0])
        if not locked:
            counter += 1 if open_at <= tick < close_at else -1
            counter = max(0, min(OPEN_FULL, counter))
        for s in sparks:
            s[0] += s[2]
            s[1] += s[3]
            s[3] += 0.08
            s[4] += 1
        sparks = [s for s in sparks if s[4] < 30]
        if tick % TPF:
            continue
        img = Image.new("RGBA", (W, H), (40, 36, 52, 255))
        floor(img, cx - 20, cx + 32 * S + 20, top + 32 * S, S)
        lid = frame_of(counter)
        img.alpha_composite(assembled(sheet, locked, lid).resize((32 * S, 34 * S), Image.NEAREST), (cx, top))
        d = ImageDraw.Draw(img)
        for s in sparks:
            d.rectangle([s[0], s[1], s[0] + 3, s[1] + 3], fill=GOLD + (255,))
        if lid == 2:
            for k, pic in enumerate(loot):
                big = pic.resize((pic.width * 2, pic.height * 2), Image.NEAREST)
                img.alpha_composite(big, (250 + k * 120, 110))
            gif.text(img, (250, 190), "inside: " + " + ".join(n for _, n in LOOT), fill=STEAM)
        state = ("locked (style 1): the Sheriff's Key opens it" if locked else
                 "unlocked: the key is used up" if tick < open_at else
                 "open: frame %d (counter %d of 10)" % (lid, counter) if tick < close_at else
                 "shut again: frame %d (counter %d)" % (lid, counter))
        gif.text(img, (10, 8), "Brass Strongbox (0.10.1), 4x, vanilla's lid timing")
        gif.text(img, (10, H - 24), state, fill=GOLD)
        gif.push(img)
    gif.save(out)


def town(out, font):
    import old_brass_town_sim as town_sim
    town_sim.town_png(out, font, 7)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", default="docs/media")
    a.add_argument("--only")
    a.add_argument("--font", default="C:/Windows/Fonts/arialbd.ttf")
    args = a.parse_args()
    o = lambda name: os.path.join(args.out, name)
    jobs = [("strongbox", lambda: strongbox_png(o("2026-12-02_oldbrasstown-strongbox.png"), args.font)),
            ("open", lambda: open_gif(o("2026-12-02_oldbrasstown-strongbox-open.gif"), args.font)),
            ("town", lambda: town(o("2026-11-04_oldbrasstown-town.png"), args.font))]
    only = set(args.only.split(",")) if args.only else None
    for name, job in jobs:
        if only is None or name in only:
            job()


if __name__ == "__main__":
    main()
