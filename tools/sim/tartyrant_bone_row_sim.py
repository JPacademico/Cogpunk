"""D5 proof for Tar Tyrant's bone row (0.22.0, user: "tar tyrant pike row attack now should cover all the ground (no free
spaces) to force the player to dodge by jumping"). Run from the repo root:

    python -P tools/sim/tartyrant_bone_row_sim.py [--out docs/media/2026-12-07_boss-tartyrant-bone-row.gif]

Two panels, from the real sheets (TarTyrantBoneSpike.png, the boss's summon pose) and the constants read from the C#:
  BEFORE (git HEAD): a bone every 6 tiles, erupting 2 ticks apart, each up 36 ticks: a player standing in a gap is safe
                     without moving (the free spaces the user wanted gone);
  AFTER (0.22.0):    a bone in every tile column (stretches of TarTyrantBoneSpike.Bones), the eruption running out from
                     the boss at SpikeWaveSpeed px/tick, each bone hurting from its 3rd tick until RiseTicks + HoldTicks,
                     its hitbox HitboxWidth x HitboxHeight (the C#'s Colliding): a player who stands still and jumps 12
                     ticks before the bone under them erupts clears it, one who jumps running towards the wave clears it,
                     one who runs away from it without jumping is hit.
The jumps are vanilla's (decompiled Player.JumpMovement: 5.01 px/tick for 16 ticks, then 0.4 px/tick^2 of gravity).
A simulation: flat ground, no lighting, no netcode, players drawn from the polished-armour stand-in.
"""
import argparse
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif, backdrop, TPF  # noqa: E402
import tartyrant_sim as T  # noqa: E402

D = "Content/Bosses/TarTyrant/"
R = consts(D + "TarTyrantRigData.cs")
K = consts(D + "TarTyrant.cs", D + "TarTyrant.Attacks.cs")
KS = consts(D + "TarTyrantRigData.cs", D + "Projectiles/TarTyrantBoneSpike.cs")
OLD = consts(D + "TarTyrantRigData.cs")
OLD.update({"HoldTicks": 36, "HitboxHeight": 72, "Spacing": 96, "Stagger": 2})   # git HEAD's TarTyrantBoneSpike / Attacks
SHEET = Image.open(D + "Projectiles/TarTyrantBoneSpike.png").convert("RGBA")
RISE_REACH = (0.32, 0.78, 1.0, 1.0)
W, H, G = 800, 300, 236                                      # one panel, its ground line
BOSS_X = 70.0
WARN = K["SummonEruptTick"] - K["SummonFieldTick"]


def jump_arc(n=90):
    vy = y = 0.0
    jump = 0
    out = []
    for t in range(n):
        if t == 0:
            vy, jump = -5.01, 15
        elif jump > 0:
            vy, jump = -5.01, jump - 1
        vy = min(vy + 0.4, 10.0)
        y = min(0.0, y + vy)
        if y == 0.0:
            vy = 0.0
        out.append(-y)
    return out


ARC = jump_arc()


def bone_frame(e, age, k, hold):
    if e < 0:
        return R["SpikeWarn0"] + (age // KS["WarnFrameTicks"] + k) % R["SpikeWarnFrames"]
    rise = KS["RiseTicks"]
    if e < rise:
        return R["SpikeRise0"] + min(R["SpikeRiseFrames"] - 1, e // KS["RiseFrameTicks"])
    if e < rise + hold:
        return R["SpikeHold0"] + ((e - rise) // KS["HoldFrameTicks"] + k) % R["SpikeHoldFrames"]
    return R["SpikeSink0"] + min(R["SpikeSinkFrames"] - 1, (e - rise - hold) // KS["SinkFrameTicks"])


def reach(e, hold):
    rise = KS["RiseTicks"]
    if e < 0:
        return 0.0
    if e < rise:
        return RISE_REACH[min(e // KS["RiseFrameTicks"], 3)]
    return 1.0 if e < rise + hold else 0.0


def cell(k):
    return SHEET.crop((0, k * (R["SpikeHeight"] + 2), R["SpikeWidth"], k * (R["SpikeHeight"] + 2) + R["SpikeHeight"]))


class Runner:
    """A player: x (centre), speed, and the tick it presses jump (None: never)."""

    def __init__(self, name, x, vx, press=None):
        self.name, self.x, self.vx, self.press = name, x, vx, press
        self.hit_at = None

    def feet(self, t):
        if self.press is None or t < self.press or t - self.press >= len(ARC):
            return 0.0
        return ARC[t - self.press]


def bones_after():
    # every tile column across the view, erupting when the wave from the boss reaches it
    return [(8 + 16 * c, WARN + int(abs(8 + 16 * c - BOSS_X) / K["SpikeWaveSpeed"])) for c in range(W // 16)]


def bones_before():
    return [(BOSS_X + 40 + k * OLD["Spacing"], WARN + min(40, int(abs(BOSS_X + 40 + k * OLD["Spacing"] - BOSS_X) / OLD["Spacing"])) * OLD["Stagger"])
            for k in range(W // OLD["Spacing"] + 1)]


def erupt_under(bones, x):
    """The eruption tick of the bone column under x (the nearest bone)."""
    return min(bones, key=lambda b: abs(b[0] - x))[1]


def panel(gif, t, bones, hold, hitbox_h, runners, title, sub):
    img = backdrop(W, H, G)
    T.draw_boss(img, R["Summon0"] + min(R["SummonFrames"] - 1, max(0, t + K["SummonFieldTick"]) * R["SummonFrames"] // K["SummonTicks"]),
                round(BOSS_X), G, True, W, scale=0.55)
    d = ImageDraw.Draw(img)
    for k, (bx, delay) in enumerate(bones):
        e = t - delay
        if t < 0 or e >= KS["RiseTicks"] + hold + KS["SinkTicks"]:
            continue
        im = cell(bone_frame(e, t, k, hold))
        img.alpha_composite(im, (int(bx - R["SpikeWidth"] / 2), G - R["SpikeHeight"] + 2))
    for r in runners:
        x = r.x + r.vx * max(0, t)
        feet = r.feet(t)
        top = G - feet - 42
        if r.hit_at is None and t >= 0:
            for (bx, delay) in bones:
                e = t - delay
                if 3 <= e < KS["RiseTicks"] + hold:
                    h = int(hitbox_h * reach(e, hold))
                    if h > 0 and bx - 8 < x + 10 and bx + 8 > x - 10 and G - h < G - feet:
                        r.hit_at = t
                        break
        hurt = r.hit_at is not None and t - r.hit_at < 40
        T.draw_player(img, round(x), round(G - feet), flip=r.vx < 0, hurt=hurt)
        label = r.name + ("  HIT" if r.hit_at is not None else "")
        gif.text(img, (int(x) - 40, int(top) - 34), label, fill=(236, 113, 40) if r.hit_at is not None else (238, 241, 243))
    gif.text(img, (10, 6), title, big=True)
    gif.text(img, (10, 30), sub)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media/2026-12-07_boss-tartyrant-bone-row.gif")
    ap.add_argument("--font", default="C:/Windows/Fonts/arialbd.ttf")
    a = ap.parse_args()
    gif = Gif(a.font)
    after = bones_after()
    before = bones_before()
    gap_x = (before[2][0] + before[3][0]) / 2                  # the middle of a gap in the old row
    still_x, toward_x, away_x = 330.0, 640.0, 470.0
    run_after = [Runner("stands, jumps on time", still_x, 0.0, erupt_under(after, still_x) - 12),
                 Runner("runs at it, jumps", toward_x, -3.0, None),
                 Runner("runs away, no jump", away_x, 3.0, None)]
    # the one running towards the wave presses 12 ticks before the column under where it will be erupts
    r = run_after[1]
    for t in range(0, 220):
        if erupt_under(after, r.x + r.vx * (t + 12)) <= t + 12:
            r.press = t
            break
    run_before = [Runner("stands in a gap", gap_x, 0.0, None)]
    start, end = -12, WARN + int((W - BOSS_X) / K["SpikeWaveSpeed"]) + 40
    for t in range(start, end):
        top = panel(gif, t, before, OLD["HoldTicks"], OLD["HitboxHeight"], run_before,
                    "BEFORE (0.21.4): a bone every 6 tiles, each up 36 ticks",
                    "the gaps are safe: no need to dodge")
        bottom = panel(gif, t, after, KS["HoldTicks"], KS["HitboxHeight"], run_after,
                       "AFTER (0.22.0): a bone in every tile column, a wave at %d px/tick" % K["SpikeWaveSpeed"],
                       "each spot hurts %d ticks: jump it (press %d-%d ticks before it erupts under you)" % (
                           KS["RiseTicks"] + KS["HoldTicks"] - 3, 7, 18))
        if (t - start) % TPF:
            continue
        frame = Image.new("RGBA", (W, 2 * H + 4), (21, 22, 28, 255))
        frame.alpha_composite(top, (0, 0))
        frame.alpha_composite(bottom, (0, H + 4))
        gif.push(frame, scale=0.9)
    gif.save(a.out)
    for r in run_after + run_before:
        print("%-24s %s" % (r.name, "hit at tick %d" % r.hit_at if r.hit_at is not None else "unhurt"))


if __name__ == "__main__":
    main()
