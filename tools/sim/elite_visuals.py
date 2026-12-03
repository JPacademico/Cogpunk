"""Offline preview of the elite crowns, their hover, and the scaling bubble shield. Run from the repo root:

    python -P tools/sim/elite_visuals.py

Top: the four ranks over a Rogue Mice-bot, the Infernal crown's fire loop, and the bubble's charges at each rank.
Bottom: the hover before 0.13.0 (two-pixel steps on the 60 Hz tick, the crown pinned to the head) and after it (a
sine of time drawn at sub-pixel positions, the height eased after the head), over an enemy that hops.

It replays EliteVisuals.cs with its own constants (read from the source) on the real sheets, at the game's 2x zoom, so a
half pixel of motion shows. A simulation: no lighting, no world, the hop is a stand-in for any jumpy enemy.
"""

import math
from pathlib import Path
import re

from PIL import Image, ImageDraw


VISUALS = Path("Content/Elites")
SOURCE = (VISUALS / "EliteVisuals.cs").read_text(encoding="utf-8")
NPC = Path("Content/MechArmy/NPCs/RogueMiceBot.png")
OUT = Path("docs/media/2026-12-03_enemies-elite-indicators.gif")
FPS = 50                      # GIF frames a second (20 ms: exact)
OLD_PERIOD, OLD_GAP = 108, 12  # the 0.12 hover: CrownPeriodTicks, CrownGap


def const(name):
    return float(re.search(r"\b" + name + r" = ([\d.]+)f?\b", SOURCE)[1])


def ints(*names):
    return [int(const(n)) for n in names]


CW, CH, IW, IH, IFRAMES, ITICKS, GAP = ints("CrownWidth", "CrownHeight", "InfernalWidth", "InfernalHeight",
                                            "InfernalFrames", "InfernalFrameTicks", "CrownGap")
ISTRIDE = IH + int(re.search(r"InfernalStride = InfernalHeight \+ (\d+)", SOURCE)[1])
BOB_SECONDS, BOB_AMP, FOLLOW, MAX_LAG = const("BobSeconds"), const("BobAmplitude"), const("FollowRate"), const("MaxLag")


def draw_shield(img, ring, center, color, opacity, zoom):
    width, height = 40 * zoom, 34 * zoom
    shape = ring.resize((width, height), Image.Resampling.NEAREST)
    tinted = Image.new("RGBA", shape.size, color + (255,))
    tinted.putalpha(shape.getchannel("A").point(lambda a: a * opacity))
    img.alpha_composite(tinted, (center[0] - width // 2, center[1] - height // 2))


def main():
    zoom = 2
    width, height, panel = 752, 476, 174
    centers = [115 + n * panel for n in range(4)]
    ground, npc_height = 170, 14
    crowns = Image.open(VISUALS / "EliteCrowns.png").convert("RGBA")
    infernal = Image.open(VISUALS / "EliteCrownInfernal.png").convert("RGBA")
    ring = Image.open(VISUALS / "EliteRings.png").convert("RGBA").crop((4, 4, 124, 124))
    mouse = Image.open(NPC).convert("RGBA").crop((0, 0, 32, 22))
    mouse = mouse.resize((32 * zoom, 22 * zoom), Image.Resampling.NEAREST)
    static = [crowns.crop((0, n * CH, CW, (n + 1) * CH)).resize((CW * zoom, CH * zoom), Image.Resampling.NEAREST)
              for n in range(3)]
    fire = [infernal.crop((0, k * ISTRIDE, IW, k * ISTRIDE + IH)).resize((IW * zoom, IH * zoom), Image.Resampling.NEAREST)
            for k in range(IFRAMES)]

    def crown_image(rank, tick):
        return fire[(tick // ITICKS + rank) % IFRAMES] if rank == 3 else static[rank]

    seconds = BOB_SECONDS * 2
    frames = int(seconds * FPS)
    smooth_y = None
    last_tick = -1
    movie = []
    for f in range(frames):
        t = f / FPS
        tick = int(t * 60)
        image = Image.new("RGBA", (width, height), (25, 28, 41, 255))
        draw = ImageDraw.Draw(image)
        draw.text((width // 2, 12), "Elite crowns and Bubble Shield charges", anchor="mt", fill=(231, 235, 241))
        for n, (label, x) in enumerate(zip(("Bronze", "Silver", "Gold", "Infernal"), centers)):
            draw.rounded_rectangle((x - 74, 30, x + 74, 206), radius=10,
                                   fill=(32, 39, 54) if n % 2 == 0 else (48, 55, 72), outline=(68, 75, 92))
            draw.line((x - 63, ground, x + 63, ground), fill=(86, 97, 113), width=2)
            draw.text((x, 194), label, anchor="mt", fill=(231, 235, 241))
            image.alpha_composite(mouse, (x - mouse.width // 2, ground - 20 * zoom))
            bob = math.sin((t / BOB_SECONDS + n * 0.137) * math.tau) * BOB_AMP
            base = ground - npc_height * zoom - GAP * zoom + round(bob * zoom)
            img = crown_image(n, tick)
            image.alpha_composite(img, (x - img.width // 2, base - img.height))
            hits = max(0, n + 1 - int((t % 2.0) / 0.35))
            if hits:
                shield = (144, 168, 208)
                draw_shield(image, ring, (x, ground - npc_height * zoom // 2), shield, 0.8, zoom)
                for k in range(hits):
                    left = x + (k * 6 - (hits - 1) * 3) * zoom
                    draw.rectangle((left - 4, base + 2 - 2, left + 3, base + 2 + 5), fill=(16, 18, 27))
                    draw.rectangle((left - 2, base + 2, left + 1, base + 2 + 3), fill=shield)

        # before / after over a hopping enemy (a hop every 0.75 s, 16 px high)
        top = 232
        draw.text((width // 2, top - 8), "Hover: 0.12 (left) vs 0.13 (right), over a hopping enemy", anchor="mt",
                  fill=(231, 235, 241))
        hop = lambda ticks: -abs(math.sin(ticks / 45.0 * math.pi)) * 16.0
        for side, x in enumerate((width // 4, 3 * width // 4)):
            draw.rounded_rectangle((x - 170, top + 8, x + 170, height - 26), radius=10, fill=(32, 39, 54), outline=(68, 75, 92))
            floor = height - 52
            draw.line((x - 150, floor, x + 150, floor), fill=(86, 97, 113), width=2)
            draw.text((x, height - 44), "0.12: 2 px steps, pinned" if side == 0 else "0.13: sub-pixel, eased", anchor="mt",
                      fill=(200, 206, 216))
            npc_y = round(hop(tick))                           # the enemy moves on the 60 Hz tick, a whole px
            image.alpha_composite(mouse, (x - mouse.width // 2, floor - 20 * zoom + npc_y * zoom))
            head = floor - npc_height * zoom + npc_y * zoom    # its hitbox top (GIF px)
            if side == 0:
                phase = (tick % OLD_PERIOD) * math.tau / OLD_PERIOD
                bob = round(math.sin(phase) * 2) * 2
                base = head - OLD_GAP * zoom + bob * zoom
            else:
                target = npc_y - GAP                           # game px above the floor line
                if smooth_y is None:
                    smooth_y, last_tick = float(target), tick
                while last_tick < tick:
                    last_tick += 1
                    smooth_y += (round(hop(last_tick)) - GAP - smooth_y) * FOLLOW
                smooth_y = max(target - MAX_LAG, min(target + MAX_LAG, smooth_y))
                bob = math.sin((t / BOB_SECONDS) * math.tau) * BOB_AMP
                base = floor - npc_height * zoom + round((smooth_y + bob) * zoom)
            image.alpha_composite(fire[(tick // ITICKS) % IFRAMES], (x - IW * zoom // 2, base - IH * zoom))
        draw.text((width // 2, height - 6), "Offline simulation with the real sheets and constants (2x zoom)", anchor="mb",
                  fill=(151, 162, 179))
        movie.append(image.convert("RGB"))
    movie[0].save(OUT, save_all=True, append_images=movie[1:], duration=1000 // FPS, loop=0, disposal=2, optimize=True)
    print(f"{OUT}: {len(movie)} frames, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
