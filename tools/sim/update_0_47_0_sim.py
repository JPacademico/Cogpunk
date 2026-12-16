"""D5 proofs for 0.47.0 (2026-12-16). Run from the repo root:

    python -P tools/sim/update_0_47_0_sim.py [--only bars,emperor]

Writes to docs/media/:
    2026-12-16_ui-boss-bars.png              every Cogpunk boss's health bar as tModLoader draws it (decompiled
                                             BossBarLoader.DrawFancyBar_TML: the background at 20%, the fluid strip stretched to
                                             the life, its tip, the shield over it, the housing, the head icon centred at (17, 34),
                                             the numbers), at 100%, 62% and 9% life, over a cavern and a sky; Bezorro's also with
                                             his shield up (it shows in steam over his life).
    2026-12-16_npc-emperor-scorpion.png      the Emperor Scorpion's new black chitin beside the Cogscorpion it is, every frame,
                                             over dark and light, 2x.

Bezorro's marked dashes (their slash and his slowed stance) are in tools/sim/update_0_46_0_sim.py.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_37_0_sim as N  # noqa: E402
from update_2026_10_27_sim import Gif  # noqa: E402

OUT = "docs/media/2026-12-16_"
FONT = "C:/Windows/Fonts/arialbd.ttf"
BARS = "Content/Bosses/BossBars/"
BOSSES = ("TrashTr0m", "TarTyrant", "CursedConductor", "Jadey", "Fungimancer", "Mechactus", "Bezorro")
FRAME_W, FRAME_H = 516, 58
BAR_W, BAR_H, BAR_OFF = 456, 22, (32, 24)
ICON_AT = (17, 34)


def frame(sheet, k):
    return sheet.crop((0, k * FRAME_H, FRAME_W, (k + 1) * FRAME_H))


def strip(sheet, k):
    x, y = BAR_OFF
    return sheet.crop((x, k * FRAME_H + y, x + 2, k * FRAME_H + y + BAR_H))


def draw_bar(img, origin, sheet, icon, life, life_max, shield=0.0, shield_max=0.0, gif=None):
    """BossBarLoader.DrawFancyBar_TML, line for line, at origin (the frame's top-left: the bar's top-left less (32, 24))."""
    ox, oy = origin
    bg = frame(sheet, 3).copy()
    bg.putalpha(bg.getchannel("A").point(lambda a: int(a * 0.2)))
    img.alpha_composite(bg, (ox, oy))
    bx, by = ox + BAR_OFF[0], oy + BAR_OFF[1]
    n = int(BAR_W * life / life_max)
    n -= n % 2
    if n > 0:
        img.alpha_composite(strip(sheet, 2).resize((n, BAR_H), Image.NEAREST), (bx, by))
    img.alpha_composite(strip(sheet, 1), (bx + n - 2, by))
    if shield > 0:
        m = int(BAR_W * shield / shield_max)
        m -= m % 2
        if m > 0:
            img.alpha_composite(strip(sheet, 5).resize((m, BAR_H), Image.NEAREST), (bx, by))
        img.alpha_composite(strip(sheet, 4), (bx + m - 2, by))
    img.alpha_composite(frame(sheet, 0), (ox, oy))
    img.alpha_composite(icon, (ox + ICON_AT[0] - icon.width // 2, oy + ICON_AT[1] - icon.height // 2))
    if gif is not None:
        txt = "%d/%d" % (shield, shield_max) if shield > 0 else "%d/%d" % (life, life_max)
        gif.text(img, (bx + BAR_W // 2 - 4 * len(txt), by + 2), txt)


def bars_png(out):
    gif = Gif(FONT)
    lives = {name: int(N.consts("Content/Bosses/%s/%s.cs" % (name, name))["ExpertLife"]) for name in BOSSES}   # each boss's Expert life
    rows = []
    for name in BOSSES:
        rows.append((name, 1.0, 0.0))
        rows.append((name, 0.62, 0.0))
        rows.append((name, 0.09, 0.0))
    rows.append(("Bezorro", 0.74, 0.55))
    col_w = FRAME_W + 40
    row_h = FRAME_H + 22
    per_col = 11
    cols = (len(rows) + per_col - 1) // per_col
    img = Image.new("RGBA", (cols * col_w * 2 + 20, per_col * row_h + 60), (30, 30, 38, 255))
    cave = N.backdrop(None)
    for half in range(2):
        for c in range(cols):
            x0 = 10 + (half * cols + c) * col_w
            panel = Image.new("RGBA", (col_w - 10, per_col * row_h + 10), (0, 0, 0, 255))
            if half == 0:
                for yy in range(0, panel.height, cave.height):
                    panel.alpha_composite(cave.crop((0, 0, panel.width, min(cave.height, panel.height - yy))), (0, yy))
            else:
                d = ImageDraw.Draw(panel)
                for yy in range(panel.height):
                    t = yy / panel.height
                    d.line([0, yy, panel.width, yy], fill=(int(140 - 40 * t), int(180 - 40 * t), int(220 - 30 * t), 255))
            img.alpha_composite(panel, (x0, 40))
    for i, (name, frac, shield) in enumerate(rows):
        sheet = N.load(BARS + name + "BossBar.png")
        icon = N.load("Content/Bosses/%s/%s_Head_Boss.png" % (name, name))
        life_max = lives[name]
        for half in range(2):
            c = i // per_col
            x0 = 10 + (half * cols + c) * col_w + 6
            y0 = 40 + (i % per_col) * row_h + 4
            sh_max = round(life_max * 0.1) if shield > 0 else 0
            draw_bar(img, (x0, y0), sheet, icon, round(life_max * frac), life_max, round(sh_max * shield), sh_max, gif)
            if half == 0:
                gif.text(img, (x0 + 40, y0 + FRAME_H - 6), "%s  %d%%%s" % (name, round(frac * 100), "  + shield" if shield else ""))
    gif.text(img, (10, 10), "0.47.0: Cogpunk's boss bars as tModLoader draws them (its fancy bar, our textures 516 x 348): a brass gauge round"
             " the head icon, riveted rails, quarter notches, the gem and the fluid in each boss's colour; left a cavern, right a sky")
    img.convert("RGB").save(out)
    print(out, img.size)


def emperor_png(out):
    gif = Gif(FONT)
    rig = N.consts("Content/Coghaven/NPCs/CogscorpionRigData.cs")
    cw, ch, frames = int(rig["CellWidth"]), int(rig["CellHeight"]), int(rig["Frames"])

    def cells(base):
        layers = [N.load(base + s + ".png") for s in ("_Far", "", "_Near")]
        out = []
        for k in range(frames):
            cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            for lay in layers:
                cell.alpha_composite(lay.crop((0, k * (ch + 2), cw, k * (ch + 2) + ch)))
            out.append(cell)
        return out

    normal = cells("Content/Coghaven/NPCs/Cogscorpion")
    emperor = cells("Content/Secrets/Wanted/EmperorScorpion")
    sc = 2
    pad = 8
    img = Image.new("RGBA", (frames * (cw * sc + pad) + pad, 4 * (ch * sc + pad) + 70), (30, 30, 38, 255))
    for row, (label, seq, bg) in enumerate((("Cogscorpion", normal, (44, 40, 34)), ("Emperor Scorpion", emperor, (44, 40, 34)),
                                            ("Cogscorpion", normal, (196, 178, 136)), ("Emperor Scorpion", emperor, (196, 178, 136)))):
        y = 50 + row * (ch * sc + pad)
        for k, cell in enumerate(seq):
            tile = Image.new("RGBA", (cw, ch), bg + (255,))
            tile.alpha_composite(cell)
            img.alpha_composite(tile.resize((cw * sc, ch * sc), Image.NEAREST), (pad + k * (cw * sc + pad), y))
        gif.text(img, (pad, y + 2), label)
    gif.text(img, (10, 10), "0.47.0: the Emperor Scorpion (the Wanted poster's Infernal elite) in black chitin with a teal sheen (new Emperor ramp),"
             " its legs a step darker; the Cogscorpion's model, frames and red lacquer unchanged; 2x, every frame")
    img.convert("RGB").save(out)
    print(out, img.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    jobs = [("bars", lambda: bars_png(OUT + "ui-boss-bars.png")),
            ("emperor", lambda: emperor_png(OUT + "npc-emperor-scorpion.png"))]
    for name, job in jobs:
        if only is None or name in only:
            job()


if __name__ == "__main__":
    main()
