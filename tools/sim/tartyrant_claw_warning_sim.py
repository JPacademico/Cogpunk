"""D5 proof for Tar Tyrant's enrage claw (0.22.0, user: "Make so his special attack does hitkill and increase the
exclamation size but lower a bit the telegraph time"). Run from the repo root:

    python -P tools/sim/tartyrant_claw_warning_sim.py [--out docs/media/2026-12-07_boss-tartyrant-claw-warning.gif]

Two panels from the real sheets (TarTyrantClaw.png, TarTyrantClaw_Warning.png now and at git HEAD) and the C# constants:
BEFORE: the old 10x16 "!" over the boiling patch for 90 ticks, then the claw: a player still in the patch takes 125;
AFTER: the 16x28 "!" for TarTyrantClaw.WarnTicks (72), then the claw: a player still in the patch is killed outright,
one who stepped out of the patch's width (the hitbox) is safe. A simulation: no lighting, a stand-in player.
"""
import argparse
import io
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif, backdrop, TPF  # noqa: E402
import tartyrant_sim as T  # noqa: E402

D = "Content/Bosses/TarTyrant/"
R = consts(D + "TarTyrantRigData.cs")
KC = consts(D + "TarTyrantRigData.cs", D + "Projectiles/TarTyrantClaw.cs")
CLAW = Image.open(D + "Projectiles/TarTyrantClaw.png").convert("RGBA")
NEW_SIGN = Image.open(D + "Projectiles/TarTyrantClaw_Warning.png").convert("RGBA")
OLD_SIGN = Image.open(io.BytesIO(subprocess.run(["git", "show", "HEAD:" + D + "Projectiles/TarTyrantClaw_Warning.png"],
                                                capture_output=True, check=True).stdout)).convert("RGBA")
W, H, G = 520, 330, 280


def claw_cell(k):
    x = k // R["ClawRows"] * (R["ClawWidth"] + 2)
    y = k % R["ClawRows"] * (R["ClawHeight"] + 2)
    return CLAW.crop((x, y, x + R["ClawWidth"], y + R["ClawHeight"]))


def claw_frame(age, warn):
    if age < warn:
        return R["ClawWarn0"] + min(R["ClawWarnFrames"] - 1, age * R["ClawWarnFrames"] // warn)
    e = age - warn
    rise = R["ClawRiseFrames"] * KC["RiseFrameTicks"]
    if e < rise:
        return R["ClawRise0"] + min(R["ClawRiseFrames"] - 1, e // KC["RiseFrameTicks"])
    e -= rise
    grab = R["ClawGrabFrames"] * KC["GrabFrameTicks"]
    if e < grab:
        return R["ClawGrab0"] + min(R["ClawGrabFrames"] - 1, e // KC["GrabFrameTicks"])
    e -= grab
    return R["ClawSink0"] + min(R["ClawSinkFrames"] - 1, e // KC["SinkFrameTicks"])


def panel(gif, age, warn, sign, sw, sh, outcome, title, players):
    img = backdrop(W, H, G)
    cx = W // 2
    if age < warn + R["ClawRiseFrames"] * KC["RiseFrameTicks"] + R["ClawGrabFrames"] * KC["GrabFrameTicks"] + R["ClawSinkFrames"] * KC["SinkFrameTicks"]:
        img.alpha_composite(claw_cell(claw_frame(age, warn)), (cx - R["ClawWidth"] // 2, G - R["ClawHeight"] + 2))
    if age < warn:
        k = age // 4 % 4
        cell = sign.crop((0, k * (sh + 2), sw, k * (sh + 2) + sh))
        bob = round(((age * 0.2) % 6.283 > 3.14) * 2) * 2
        img.alpha_composite(cell, (cx - sw // 2, G - 112 - sh + bob))
    struck = age >= warn + KC["RiseFrameTicks"]
    for (x, label) in players:
        inside = abs(x - cx) < KC["HitboxWidth"] / 2 + 10
        T.draw_player(img, x, G, flip=x > cx, hurt=struck and inside)
        if struck and inside:
            gif.text(img, (x - 30, G - 80), outcome, fill=(236, 113, 40), big=True)
        else:
            gif.text(img, (x - 40, G - 66), label)
    gif.text(img, (10, 6), title, big=True)
    gif.text(img, (10, 30), "warning %d ticks (%.1f s), the patch = the hitbox (%d tiles)" % (warn, warn / 60.0, KC["HitboxWidth"] // 16))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media/2026-12-07_boss-tartyrant-claw-warning.gif")
    ap.add_argument("--font", default="C:/Windows/Fonts/arialbd.ttf")
    a = ap.parse_args()
    gif = Gif(a.font)
    old_warn = 90
    players = [(W // 2 - 10, "stays in it"), (W // 2 + 110, "stepped out")]
    total = old_warn + 60
    for t in range(0, total):
        top = panel(gif, t, old_warn, OLD_SIGN, OLD_SIGN.width, (OLD_SIGN.height + 2) // 4 - 2, "-125",
                    "BEFORE (0.21.4): a small '!', 1.5 s", players)
        bottom = panel(gif, t, KC["WarnTicks"], NEW_SIGN, R["WarnWidth"], R["WarnHeight"], "KILLED",
                       "AFTER (0.22.0): a 1.6x '!', %.1f s, a hit kills" % (KC["WarnTicks"] / 60.0), players)
        if t % TPF:
            continue
        frame = Image.new("RGBA", (W * 2 + 4, H), (21, 22, 28, 255))
        frame.alpha_composite(top, (0, 0))
        frame.alpha_composite(bottom, (W + 4, 0))
        gif.push(frame, scale=0.9)
    gif.save(a.out)


if __name__ == "__main__":
    main()
