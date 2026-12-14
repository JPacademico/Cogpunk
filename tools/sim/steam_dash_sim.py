"""Offline proof for the Steam Dash research skill (0.40.0 rules), replaying the dash tick by tick with the constants parsed
out of the C# file and the player wearing the real Jaeger armor sheets.

    python -P tools/sim/steam_dash_sim.py --out docs/media/2026-12-14_mechanist-steam-dash.gif

Shows a free dash (DashDistance pixels over DashTicks ticks, then it slows to a run; no steam) whose first IFrameTicks ticks
let nothing hit (SteamDashPlayer.CanBeHitByNPC / CanBeHitByProjectile): it passes through a volley of hostile bolts and
through an enemy's body. Then a dash refused while it cools down (CooldownTicks), and a dash that meets a second enemy only in
its last ticks, after the i-frames: the contact hit lands, knocks the player back and ends the dash. Leaves out: lighting,
tile collision (flat floor), vanilla's real afterimage draw (three faded copies here), dust physics (simple puffs), network
latency.
"""
import argparse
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


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", default="docs/media/2026-12-14_mechanist-steam-dash.gif")
    a.add_argument("--font", default="C:/Windows/Fonts/arialbd.ttf")
    args = a.parse_args()
    W, H, G = 960, 300, 260
    gif = Gif(args.font)
    bg = backdrop(W, H, G)
    me = jaeger_player()
    dash_speed = KD["DashDistance"] / KD["DashTicks"]
    x, vx = 150.0, 0.0
    dash, iframes, cooldown, hurt = 0, 0, 0, 0
    trail, puffs, bolts, notes = [], [], [], []
    enemies = [205.0, 600.0]                           # the first is dashed through; the second is met after the i-frames
    script = {60: "dash", 150: "dash", 420: "dash"}    # the second is refused (cooldown)
    hit_from = {}                                       # enemy -> last tick it touched the player (one note per touch)
    dodged = 0
    for tick in range(1, 9 * 60):
        if tick == 50:                                  # a volley of hostile bolts from the right, met 2, 4 and 6 ticks into the dash
            for bx in (261.0, 303.0, 344.0):
                bolts.append([bx, G - 24.0, True])
        want = script.get(tick)
        if want and dash == 0:
            if cooldown > 0:
                notes.append([x, "cooldown %.1f s" % (cooldown / 60), 60])
            else:
                dash, iframes, cooldown = KD["DashTicks"], KD["IFrameTicks"], KD["CooldownTicks"]
                for k in range(14):
                    puffs.append([x, G - 22, k, 0])
        if dash > 0:
            vx = dash_speed
        elif hurt > 0:
            vx *= 0.92
        else:
            vx *= 0.8
            if 200 < tick < 400 and x < 420:
                vx = 1.5                                 # walks on towards the second enemy
        x += vx
        if dash > 0:
            trail.append(x)
            trail = trail[-4:]
            puffs.append([x - 12, G - 22 + (tick % 3) * 8 - 8, -1, 0])
            dash -= 1
            if dash == 0:
                vx *= KD["EndSpeedFactor"]
        else:
            trail = trail[1:] if trail else trail
        if hurt > 0:
            hurt -= 1
        # bodies (checked in the player's update with this tick's i-frames; PostUpdate counts them down after): i-frames let the dash run through; after them the contact hit lands and ends the dash
        for e in enemies:
            if abs(x - e) < 24 and hurt == 0:
                if iframes > 0:
                    if tick - hit_from.get(e, -99) > 1:
                        notes.append([x, "i-frames: through the enemy", 50])
                    hit_from[e] = tick
                else:
                    dash, hurt = 0, 40
                    vx = -8.0
                    notes.append([x, "after the i-frames: hit, dash over", 80])
        for b in bolts:
            if not b[2]:
                continue
            b[0] -= 7
            if abs(b[0] - x) < 10:
                if iframes > 0:
                    if b[2] is True:
                        dodged += 1
                        notes = [n for n in notes if not n[1].startswith("bolt passes")]
                        notes.append([x, "bolt passes through (%d)" % dodged, 40])
                    b[2] = "through"
                else:
                    b[2] = False
                    notes.append([x, "hit", 40])
            if b[0] < -20:
                b[2] = False
        if iframes > 0:
            iframes -= 1
        if cooldown > 0:
            cooldown -= 1
        puffs = [[px - 0.6 * (1 if k < 0 else 0) + (0 if k < 0 else (k % 7 - 3) * 0.5), py - 0.4, k, age + 1] for px, py, k, age in puffs if age < 24]
        notes = [[nx, s, t - 1] for nx, s, t in notes if t > 0]
        if tick % TPF:
            continue
        img = bg.copy()
        dd = ImageDraw.Draw(img)
        for e in enemies:
            dd.rectangle([e - 14, G - 36, e + 14, G], fill=(79, 85, 98, 255), outline=(21, 22, 28, 255))
            gif.text(img, (int(e) - 22, G - 54), "enemy")
        for px, py, k, age in puffs:
            r = 3 + age // 3
            col = (238, 241, 243, 255) if age < 12 else (195, 200, 205, 255)
            dd.ellipse([px - r, py - r, px + r, py + r], outline=col, width=2)
        for k, tx in enumerate(trail[:-1]):
            ghost = me.copy()
            al = ghost.getchannel("A").point(lambda v, k=k: int(v * (0.2 + 0.15 * k)))
            ghost.putalpha(al)
            img.alpha_composite(ghost, (int(tx - ghost.width / 2), G - ghost.height + 2))
        img.alpha_composite(me, (int(x - me.width / 2), G - me.height + 2))
        if iframes > 0:                                 # the i-frame window, marked over the player
            dd.rectangle([x - 16, G - me.height - 6, x + 16, G - me.height - 2], fill=(124, 107, 224, 255))
        for b in bolts:
            if b[2]:
                dd.line([b[0], b[1], b[0] + 12, b[1]], fill=(236, 113, 40, 255), width=4)
        for k, (nx, s, t) in enumerate(notes):
            gif.text(img, (int(nx) - 60, G - 96 - 18 * k), s, fill=(255, 199, 90))
        dd.rectangle([12, 56, 212, 64], outline=(21, 22, 28, 255), fill=(46, 50, 59, 255))
        dd.rectangle([12, 56, 12 + 200 * (1 - cooldown / KD["CooldownTicks"]), 64], fill=(184, 138, 51, 255))
        gif.text(img, (220, 50), "ready" if cooldown == 0 else "cooldown %.1f s" % (cooldown / 60))
        gif.text(img, (12, 8), "Steam Dash skill (0.40.0) | %d px over %d ticks | free | %d s cooldown | +%d max steam" % (
            KD["DashDistance"], KD["DashTicks"], KD["CooldownTicks"] // 60, KD["SkillSteamMax"]))
        gif.text(img, (12, 28), "i-frames (violet bar) for the first %d of %d ticks: enemies and shots pass through" % (
            KD["IFrameTicks"], KD["DashTicks"]))
        gif.push(img)
    gif.save(args.out)
    print("bolts dodged:", dodged)


if __name__ == "__main__":
    main()
