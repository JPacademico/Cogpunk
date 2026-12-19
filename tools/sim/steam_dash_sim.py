"""Preview cursor-aimed Steam Dash using its game constants and Jaeger armor.

The three examples start with the skill ready. The replay shows open-air velocity and the immunity window.
Steam trails are approximated. The replay leaves out tile collision, flight controls and network latency.
"""
import argparse
from math import hypot
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif, backdrop, TPF  # noqa: E402
import armor_preview as ap  # noqa: E402

KD = consts("Content/Mechanist/SteamDashPlayer.cs")
A = "Content/MechArmy/Armor/"


def jaeger_player():
    h = ap.load_frames(A + "JaegerHelmet_Head.png", 1)[0]
    b = ap.load_frames(A + "JaegerChestplate_Body.png", 1)[0]
    leg = ap.load_frames(A + "JaegerGreaves_Legs.png", 1)[0]
    return ap.compose(h, b, leg, 0, [0] * 20)


def replay(gif, bg, sprite, label, start, cursor):
    x, y = start
    aim_x, aim_y = cursor[0] - x, cursor[1] - (y - 20)
    length = hypot(aim_x, aim_y)
    dx, dy = aim_x / length, aim_y / length
    sprite = sprite if dx >= 0 else sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    speed = KD["DashDistance"] / KD["DashTicks"]
    trail = []
    start_tick = 24
    vx, vy = 0.0, 0.0
    for tick in range(132):
        elapsed = tick - start_tick
        if 0 <= elapsed < KD["DashTicks"]:
            vx = dx * speed
            vy = dy * speed or KD["LevelDashFallSpeed"]
            trail.append((x, y))
        if elapsed == KD["DashTicks"]:
            vx *= KD["EndSpeedFactor"]
            vy *= KD["EndSpeedFactor"]
        if elapsed >= KD["DashTicks"]:
            # The player brakes with movement input between examples.
            vx *= 0.83
            vy *= 0.83
        x, y = x + vx, y + vy
        if tick % TPF:
            continue
        img = bg.copy()
        draw = ImageDraw.Draw(img)
        for i in range(1, int(length // 14)):
            point = (int(start[0] + dx * i * 14), int(start[1] - 20 + dy * i * 14))
            draw.rectangle([point, (point[0] + 2, point[1] + 2)], fill=(111, 141, 169))
        cx, cy = cursor
        draw.line((cx - 8, cy, cx + 8, cy), fill=(235, 188, 88), width=2)
        draw.line((cx, cy - 8, cx, cy + 8), fill=(235, 188, 88), width=2)
        for i, (tx, ty) in enumerate(trail[-4:]):
            alpha = (0.18 + i * 0.12) * max(0.0, 1.0 - max(0, elapsed - KD["DashTicks"]) / 12.0)
            if alpha > 0:
                ghost = sprite.copy()
                ghost.putalpha(ghost.getchannel("A").point(lambda v: round(v * alpha)))
                img.alpha_composite(ghost, (int(tx - ghost.width / 2), int(ty - ghost.height + 2)))
        img.alpha_composite(sprite, (int(x - sprite.width / 2), int(y - sprite.height + 2)))
        if 0 <= elapsed < KD["IFrameTicks"]:
            draw.rectangle([x - 16, y - sprite.height - 6, x + 16, y - sprite.height - 2], fill=(124, 107, 224))
            gif.text(img, (12, 62), "Dodge immunity", fill=(177, 162, 245))
        gif.text(img, (12, 8), "Steam Dash", big=True)
        gif.text(img, (12, 35), label)
        gif.push(img)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="docs/media/2026-12-18_mechanist-steam-dash.gif")
    parser.add_argument("--font", default="C:/Windows/Fonts/arialbd.ttf")
    args = parser.parse_args()
    gif = Gif(args.font)
    bg = backdrop(880, 360, 328)
    sprite = jaeger_player()
    for label, start, cursor in (
        ("Diagonal upward dodge", (210, 328), (530, 110)),
        ("Level dodge in midair", (670, 220), (260, 200)),
        ("Diagonal downward dodge", (285, 123), (650, 310)),
    ):
        replay(gif, bg, sprite, label, start, cursor)
    gif.save(args.out)


if __name__ == "__main__":
    main()
