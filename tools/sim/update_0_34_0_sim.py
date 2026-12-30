"""D5 proof for 0.34.0 (2026-12-10): an offline simulation with the real sprites and the C# constants (read from the sources).

    python -P tools/sim/update_0_34_0_sim.py --nova-frames DIR [--out docs/media]

Writes:
    2026-12-10_research-jade-nova.gif      the Jade Nova cast by a player with a jade summon: the shader's frames rendered through
                                           tModLoader's own FNA (--nova-frames: one PNG per tick of the burst's 36, from the
                                           JadeNova.fxc the mod loads) added onto the scene; every enemy the front reaches within 20
                                           tiles turns to jade, the ones beyond stay; the recharge's icon after

Simulation: no lighting, a flat floor, no netcode; the enemies are the Rust Collector's sprite, tinted green as statues were until 0.93.0
(JadeStoneArt since); the player is the sims' mannequin. The Jade Behemoth it also drew was made anew in 0.93.0 (update_0_93_0_sim.py).
"""
import argparse
import math
import os
import sys

from PIL import ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "promo"))
import stage as S  # noqa: E402
import update_2026_11_25_sim as U  # noqa: E402

JS = S.consts("Content/Research/Summons/JadeSpirit.cs")
JC = S.consts("Content/Gems/JadeCurseNPC.cs")
JN = S.consts("Content/Research/Summons/JadeNova.cs")
RADIUS = S.consts("Content/Elites/EliteEffects.cs")["AuraRadius"]
RC = S.consts("Content/Junkyard/NPCs/RustCollector.cs")

STEP = 3
JADE = (96, 214, 150)
GOLD = (255, 224, 150)


def number(img, x, y, s, age, rgb):
    if 0 <= age < 40:
        dark = tuple(int(c * 0.6) for c in rgb)
        t = S.text(s, 11, "plain", rgb, dark, (21, 22, 28))
        S.blit(img, S.faded(t, min(1.0, (40 - age) / 12.0)), int(x) - t.width // 2, int(y - age * 0.8))


def enemy():
    sheet = S.load("Content/Junkyard/NPCs/RustCollector.png")
    fh = sheet.height // int(RC["FrameCount"])
    return sheet.crop((0, 0, sheet.width, fh))           # faces left (towards a player on its left)


def cells(path, cell_w, cell_h, stride, n):
    sheet = S.load(path)
    return [sheet.crop((0, k * stride, cell_w, k * stride + cell_h)) for k in range(n)]


# ================================================================================================
# The behemoth
# ================================================================================================
def nova_gif(out, frames_dir):
    W, H, FLOOR = 800, 420, 380
    life = int(JN["Life"])
    burst = [S.load(os.path.join(frames_dir, "f%03d.png" % k)) for k in range(life + 1)]
    quad = burst[0].width
    foe = enemy()
    body = cells("Content/Research/Summons/JadeSpirit_Coin.png", 32, 32, 34, 8)
    px = 400
    foes = [dict(x=px + dx, stone=-1) for dx in (-360, -250, -140, 120, 230, 300, 390)]
    cast = 24
    icon = S.load("Content/Research/Summons/JadeNovaCooldown.png")
    frames = []
    for tick in range(cast + life + 90):
        age = tick - cast
        if 0 <= age <= life:
            v = 1 - min(1.0, age / life * 1.15)
            front = RADIUS * (1 - v * v * v) + 8
            centre = (px, FLOOR - 21)
            for f in foes:
                if f["stone"] < 0:
                    nx = min(max(centre[0], f["x"] - foe.width / 2), f["x"] + foe.width / 2)
                    ny = min(max(centre[1], FLOOR - foe.height), FLOOR)
                    if math.hypot(nx - centre[0], ny - centre[1]) <= front:
                        f["stone"] = tick
        if tick % STEP:
            continue
        img = U.backdrop(floor=FLOOR, w=W, h=H)
        S.blit(img, body[0], px - 84 - body[0].width // 2, FLOOR - body[0].height - 60)      # the jade summon out: its coin
        U.put_player(img, px, FLOOR, 0, True)
        for f in foes:
            fr = foe if f["x"] > px else S.mirror(foe)
            if f["stone"] >= 0:
                fr = S.tinted(fr, JADE, 0.75)
            S.blit(img, fr, f["x"] - fr.width // 2, FLOOR - fr.height + 2)
        if 0 <= age <= life:
            S.blit_add(img, burst[age], px - quad // 2, FLOOR - 21 - quad // 2, 1.0)
        if age >= 0:
            S.blit(img, icon, W - 44, 40)
            U.label(img, "%d s" % max(0, 120 - age // 60), W - 46, 76)
        ring = ImageDraw.Draw(img)
        if age < 0:
            ring.ellipse([px - RADIUS, FLOOR - 21 - RADIUS, px + RADIUS, FLOOR - 21 + RADIUS], outline=(90, 110, 160, 255))
        U.label(img, "Jade Nova (its key, a jade summon out): enemies within 20 tiles (%d px) turn to jade" % RADIUS, 6, 4)
        U.label(img, "the burst: JadeNova.fxc rendered through tModLoader's own FNA; 120 s recharge (top right)", 6, 18)
        frames.append(img)
    U.save_gif(frames, out, scale=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--nova-frames")
    args = ap.parse_args()
    nova_gif(os.path.join(args.out, "2026-12-10_research-jade-nova.gif"), args.nova_frames)


if __name__ == "__main__":
    main()
