"""NOTE (0.70.0): reads Bezorro's sheets as they were until then (git show b4ede66:Content/Bosses/Bezorro/...); his new ones: update_0_70_0_sim.py.
D5 proofs for 0.46.0 (2026-12-16): Bezorro's marked dashes (each stroke a real cut and his stance slowed with the world
since 0.47.0). An offline simulation from the real sheets
(Content/Bosses/Bezorro/*.png, BezorroMark.png from art/bosses/bezorro/make_bezorro_art.py) and the constants parsed out of
the C# files (Bezorro*.cs, Core/Systems/SlowMotion.cs), replayed tick by tick (60 ticks = 1 s) in the ruins' hall. Run from
the repo root:

    python -P tools/sim/update_0_46_0_sim.py [--only marks,dashes]

Writes to docs/media/:
    2026-12-16_boss-bezorro-marks.png          the marks' sheet at 2x over dark and light: the stamp (flash, ring coming in,
                                               settling), the steady and hot rings, the digits, and each number on its ring.
    2026-12-16_boss-bezorro-marked-dashes.gif  the attack twice: with one player (who runs and jumps), then with two (one
                                               stands, one runs). 1.5 s of slow motion (the world at the zone's speed curve,
                                               he at full speed: his exemption) while he sets four numbered marks past the
                                               players, each leg growing in ember; then four strokes 0.3 s apart along the
                                               legs (afterimages, the cut's trail, the marks shattering), the hits (160,
                                               Expert, before defense; vanilla's 40-tick immunity after a hit), the sheathe.

A simulation: no lighting, no netcode, a flat hall (its floor, ceiling and side walls clip his path as Collision.SolidCollision
does), the players are the sims' mannequin running and jumping on a script (vanilla-like run, jump and gravity numbers); the
marks are placed by PlaceMark's maths with the sim's own random numbers.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_44_0_sim as S  # noqa: E402
import update_0_37_0_sim as N  # noqa: E402
from update_2026_10_27_sim import Gif  # noqa: E402

OUT = "docs/media/2026-12-16_"
K, R = S.K, S.R
SM = N.consts("Core/Systems/SlowMotion.cs")
W, H, G, CEIL = S.W, S.H, S.G, S.CEIL
BW, BH = S.BW, S.BH
TPF = S.TPF
MARK_SIZE = int(K["MarkSize"])
MARK_SHEET = N.load("Content/Bosses/Bezorro/BezorroMark.png")
MARK = [MARK_SHEET.crop((0, k * (MARK_SIZE + 2), MARK_SIZE, k * (MARK_SIZE + 2) + MARK_SIZE)) for k in range(int(K["MarkFrames"]))]
EMBER, GOLD, BAND = (236, 113, 40), (255, 199, 90), (163, 48, 26)
VIOLET, LILAC, WHITE = S.VIOLET, S.LILAC, S.WHITE
PW, PH = 20, 42                                   # a player's box
RUN_MAX, RUN_ACC, JUMP, GRAV, FALL = 4.5, 0.16, 7.6, 0.4, 10.0
IMMUNE = 40                                       # vanilla's immunity after a hit (the bosses' cooldown slot)
MARK_DIGIT = int(K["MarkDigitFrame"])


def speed(tick, total, lo):
    """SlowMotion.Speed, line for line."""
    if total <= 0 or tick >= total:
        return 1.0
    ease_in = min(int(SM["EaseInTicks"]), total // 3)
    ease_out = min(int(SM["EaseOutTicks"]), total - ease_in)
    if tick < ease_in:
        t = 1.0 - (tick + 1.0) / (ease_in + 1.0)
    elif tick >= total - ease_out:
        t = (tick - (total - ease_out) + 1.0) / (ease_out + 1.0)
    else:
        return lo
    t = t * t * (3.0 - 2.0 * t)
    return lo + (1.0 - lo) * t


def body_free(c):
    """His 48 x 114 body at centre c fits the hall (the floor, the ceiling and the side walls are solid)."""
    return 16 <= c[0] - BW / 2 and c[0] + BW / 2 <= W - 16 and CEIL <= c[1] - BH / 2 and c[1] + BH / 2 <= G


def clip(a, b):
    """Bezorro.Clip: march from a towards b in 4 px steps while his body fits."""
    d = (b[0] - a[0], b[1] - a[1])
    n = math.hypot(*d)
    if n <= 1:
        return a
    st = (d[0] / n * 4, d[1] / n * 4)
    last = a
    for k in range(1, min(400, int(n / 4)) + 1):
        p = (a[0] + st[0] * k, a[1] + st[1] * k)
        if not body_free(p):
            return last
        last = p
    return last if not body_free(b) else b


def sweep_hits(a, b, box):
    """BezorroCut.SweepHits: his body (half-size BW/2 x BH/2) slid from a to b touches the box (the slab test)."""
    hx, hy = BW / 2, BH / 2
    lo_hi = ((box[0] - hx, box[2] + hx), (box[1] - hy, box[3] + hy))
    t0, t1 = 0.0, 1.0
    for p, dp, (lo, hi) in ((a[0], b[0] - a[0], lo_hi[0]), (a[1], b[1] - a[1], lo_hi[1])):
        if abs(dp) < 1e-6:
            if p < lo or p > hi:
                return False
            continue
        ta, tb = (lo - p) / dp, (hi - p) / dp
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 > t1:
            return False
    return True


def place_mark(path, player, rng):
    """Bezorro.PlaceMark: MarkCandidates spots evenly round the spot his body would stand beside the player, each clipped;
    scored by spread (up to MarkSpacing), the stroke cutting the player where they stand (+60), the clip's shortfall (-0.5 a px),
    doubling back (-40) and a little randomness."""
    frm = path[-1]
    spot = (player.x, player.bottom - BH / 2)
    box = player.box()
    back = (0.0, 0.0)
    if len(path) >= 2:
        d = (path[-2][0] - frm[0], path[-2][1] - frm[1])
        n = math.hypot(*d)
        back = (d[0] / n, d[1] / n) if n > 1e-6 else (0.0, 0.0)
    start = rng.uniform(0, math.tau)
    best, best_s = None, -1e18
    cands = int(K["MarkCandidates"])
    for c in range(cands):
        ang = start + c * math.tau / cands
        reach = rng.uniform(K["MarkNearMin"], K["MarkNearMax"])
        want = (spot[0] + math.cos(ang) * reach, spot[1] + math.sin(ang) * reach)
        at = clip(frm, want)
        stroke = math.dist(frm, at)
        if stroke < K["MarkMinStroke"]:
            continue
        spread = min([K["MarkSpacing"]] + [math.dist(at, q) for q in path])
        score = spread - 0.5 * math.dist(at, want) + rng.uniform(0, 10)
        if sweep_hits(frm, at, box):
            score += 60
        if ((at[0] - frm[0]) * back[0] + (at[1] - frm[1]) * back[1]) / stroke > 0.9:
            score -= 40
        if score > best_s:
            best, best_s = at, score
    if best is not None:
        path.append(best)


class Runner:
    """A player on a script: run left or right (vanilla-like acceleration), jump; updates only when the slow motion lets it."""

    def __init__(self, x, script, name):
        self.x, self.bottom = float(x), float(G)
        self.vx = self.vy = 0.0
        self.script = script                      # list of (from_tick, run_dir, jump)
        self.name = name
        self.step = (0.0, 0.0)
        self.immune = 0
        self.hurt = -99
        self.hits = 0
        self.face = True

    def box(self):
        return (self.x - PW / 2, self.bottom - PH, self.x + PW / 2, self.bottom)

    def update(self, tick):
        run, jump = 0, False
        for frm, r, j in self.script:
            if tick >= frm:
                run = r
                jump = j and tick == frm
        bx, bb = self.x, self.bottom
        if run:
            self.vx += max(-RUN_ACC, min(RUN_ACC, run * RUN_MAX - self.vx))
            self.face = run > 0
        else:
            self.vx *= 0.8
        grounded = self.bottom >= G - 0.01
        if jump and grounded:
            self.vy = -JUMP
        self.vy = min(FALL, self.vy + GRAV)
        self.x = min(max(self.x + self.vx, 16 + PW / 2), W - 16 - PW / 2)
        self.bottom += self.vy
        if self.bottom >= G:
            self.bottom, self.vy = float(G), 0.0
        self.step = (self.x - bx, self.bottom - bb)
        if self.immune > 0:
            self.immune -= 1


def draw_band(img, a, b, share, rgb, k):
    """Bezorro.SweepBand: the band his body sweeps along the leg (as wide as his body across it, past both ends)."""
    n = math.dist(a, b)
    if n < 1 or share <= 0 or k <= 0:
        return
    d = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
    hx, hy = BW / 2, BH / 2
    across = hx * abs(d[1]) + hy * abs(d[0])
    along = hx * abs(d[0]) + hy * abs(d[1])
    p0 = (a[0] - d[0] * along, a[1] - d[1] * along)
    length = n * share + along * (1 + share)
    p1 = (p0[0] + d[0] * length, p0[1] + d[1] * length)
    S.line(img, p0, p1, across * 2, rgb, k)


def draw_leg(img, a, b, share, width, rgb, k):
    end = (a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share)
    if share > 0:
        S.line(img, a, end, width, rgb, k)


def draw_mark(img, c, ring, glow, number):
    x, y = c[0] - MARK_SIZE / 2, c[1] - MARK_SIZE / 2
    x, y = round(x / 2) * 2, round(y / 2) * 2
    N.blit(img, MARK[ring], x, y)
    N.blit_add(img, MARK[ring], x, y, glow, GOLD)
    if ring >= 1:
        N.blit(img, MARK[MARK_DIGIT + number - 1], x, y)


def mark_dash_frame(t, strokes):
    """Bezorro.MarkDashFrame (0.47.0): each stroke a real cut, Strike and Rising by turns, out of the low coil (Windup + 1)."""
    if t < K["MarkDashWindup"]:
        return int(R["Windup"] + 1)
    local = t - int(K["MarkDashWindup"])
    every = int(K["MarkDashEvery"])
    k, into = local // every, local % every
    if k < strokes:
        rising = k % 2 == 1
        if into < 2:
            return int(R["Rising"] if rising else R["Strike"])
        if into < K["MarkDashTicks"]:
            return int(R["Rising"] + 1 if rising else R["Strike"] + 1)
        if k + 1 < strokes and into >= every - 3:
            return int(R["Windup"] + 1)
        if k + 1 < strokes and into >= every - 7:
            return int(R["Sheathe"])
        return int(R["Follow"])
    after = local - ((strokes - 1) * every + int(K["MarkDashTicks"]))
    if after < K["MarkHold"]:
        return int(R["Follow"])
    return int(R["Sheathe"] if after < K["MarkHold"] + K["MarkSheathe"] / 2 else R["Sheathe"] + 1)


def marking_frame(t, anim):
    """Bezorro's marking frames (0.47.0): his stance on his own clock, slowed with the world; the draw on the real timer."""
    if t >= K["MarkSlowTicks"] - 8:
        return int(R["Windup"] + 1)
    if anim < 6:
        return int(R["Windup"])
    return int(R["Crouch"] + int((anim - 6) / 12) % 2)


def run_attack(gif, spr, bg, boss_x, players, seed, title, lead=24, tail=30):
    """One marked dash, tick by tick: the lead-in, the marking (his ticks are real ticks, the world's follow the zone), the
    strokes, the tail."""
    rng = random.Random(seed)
    order = list(range(len(players)))
    rng.shuffle(order)
    slow_ticks = int(K["MarkSlowTicks"])
    boss = [float(boss_x), float(G) - BH / 2]          # his centre
    face = players[0].x > boss[0]
    flying = False                                   # his wings out (C#: flying = !OnGround() as he stops, and as each stroke lands)
    path = []
    ghosts, numbers = [], []
    acc = 0.0                                        # the zone's accumulator
    zone_age = None
    end_dash = None
    strokes = 0
    total_dash = None
    phase, t = "lead", 0
    tick = 0
    anim, mark_anim = 0.0, 0.0                      # his animation clocks (Bezorro.animClock / markAnim)
    while True:
        # --- the phase clock ---
        t += 1
        if phase == "lead" and t > lead:
            phase, t = "marking", 1
            zone_age = 0
            path = [tuple(boss)]
            flying = boss[1] + BH / 2 < G - 2
        elif phase == "marking" and t > slow_ticks + 1:
            phase, t = "dash", 1
            strokes = len(path) - 1
            total_dash = int(K["MarkDashWindup"]) + (strokes - 1) * int(K["MarkDashEvery"]) + int(K["MarkDashTicks"]) \
                + int(K["MarkHold"]) + int(K["MarkSheathe"])
        elif phase == "dash" and t > total_dash:
            phase, t = "tail", 1
        elif phase == "tail" and t > tail:
            break
        # --- the slow motion (the zone started on marking's first tick applies from the next) ---
        world_update, held, now = True, 0.0, 1.0
        if zone_age is not None and zone_age < slow_ticks and not (phase == "marking" and t == 1):
            now = speed(zone_age, slow_ticks, SM["ZoneSpeed"])
            acc += now
            zone_age += 1
            world_update = acc >= 1.0
            if world_update:
                acc -= 1.0
            held = acc
        # --- the players ---
        if world_update:
            for p in players:
                p.update(tick)
        # --- the boss (his logic at full speed: exempt; his animation as fast as the world: SlowMotion.SpeedAt) ---
        anim = (anim + now) % 7200.0
        mark_anim = 0.0 if (phase == "marking" and t == 1) else mark_anim + now
        frame = int(R["Idle"] + int(anim / 8) % 6)
        airborne = False
        if phase == "marking":
            local = t - int(K["MarkFirst"])
            if local >= 0 and local % int(K["MarkEvery"]) == 0 and local // int(K["MarkEvery"]) < K["Marks"]:
                who = players[order[(local // int(K["MarkEvery"])) % len(order)]]
                place_mark(path, who, rng)
            if len(path) >= 2 and abs(path[1][0] - path[0][0]) > 2:
                face = path[1][0] > path[0][0]
            frame = marking_frame(t, mark_anim)
        elif phase == "dash":
            frame = mark_dash_frame(t, strokes)
            local = t - int(K["MarkDashWindup"])
            every = int(K["MarkDashEvery"])
            k, into = (local // every, local % every) if local >= 0 else (-1, -1)
            if local >= 0 and k < strokes and into < K["MarkDashTicks"]:
                a, b = path[k], path[k + 1]
                f = (into + 1.0) / K["MarkDashTicks"]
                boss = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]
                if abs(b[0] - a[0]) > 2:
                    face = b[0] > a[0]
                if tick % 2 == 0:
                    ghosts.append([boss[0], boss[1] + BH / 2, frame, face, 0])
                if into == K["MarkDashTicks"] - 1:
                    flying = boss[1] + BH / 2 < G - 2
            elif local >= 0 and k + 1 < strokes and into >= every - 3:
                if abs(path[k + 2][0] - path[k + 1][0]) > 2:
                    face = path[k + 2][0] > path[k + 1][0]
            # the cuts: leg k hurts for MarkDashTicks + MarkCutLinger ticks from its stroke's start
            for leg in range(1, strokes + 1):
                start = int(K["MarkDashWindup"]) + (leg - 1) * every
                if start <= t < start + K["MarkDashTicks"] + K["MarkCutLinger"]:
                    for p in players:
                        if p.immune <= 0 and sweep_hits(path[leg - 1], path[leg], p.box()):
                            p.immune = IMMUNE
                            p.hurt = tick
                            p.hits += 1
                            numbers.append([p.x, p.bottom - 64, 0, "%d" % K["MarkDamage"]])
        if phase in ("marking", "dash"):
            airborne = flying
        for gh in ghosts:
            gh[4] += 1
        ghosts = [gh for gh in ghosts if gh[4] < 14]
        numbers = [[x, y - 0.6, a + 1, s] for x, y, a, s in numbers if a < 45]
        tick += 1
        if tick % TPF:
            continue
        # --- the frame ---
        fr = bg.copy()
        n_marks = len(path) - 1 if phase in ("marking", "dash") else 0
        for k in range(1, n_marks + 1):
            a, b = path[k - 1], path[k]
            if phase == "marking":
                grow = max(0.0, min(1.0, (t - (K["MarkFirst"] + (k - 1) * K["MarkEvery"]) + 1) / K["MarkLineGrow"]))
                pulse = 0.62 + 0.38 * math.sin(t * 0.22 + k * 1.7)
                draw_band(fr, a, b, grow, BAND, 0.12)
                draw_leg(fr, a, b, grow, 2, EMBER, pulse)
            else:
                age = t - (K["MarkDashWindup"] + (k - 1) * K["MarkDashEvery"])
                if age < 0:
                    hot = max(0.0, min(1.0, 1 + age / (2 * K["MarkDashEvery"])))
                    pulse = 0.6 + 0.4 * math.sin(t * (0.25 + 0.65 * hot) + k * 1.7)
                    col = tuple(int(e + (g - e) * hot) for e, g in zip(EMBER, GOLD))
                    draw_band(fr, a, b, 1.0, BAND, 0.1 + 0.12 * hot)
                    draw_leg(fr, a, b, 1.0, 2 + 2 * hot, col, pulse)
                elif age < K["TrailTicks"]:
                    f = 1 - age / K["TrailTicks"]
                    draw_leg(fr, a, b, 1.0, 10 * f + 2, VIOLET, 0.6 * f)
                    draw_leg(fr, a, b, 1.0, 2 + 2 * f, WHITE, f)
        for k in range(1, n_marks + 1):
            if phase == "marking":
                age = max(0, t - int(K["MarkFirst"] + (k - 1) * K["MarkEvery"]))
                stamp = int(K["MarkStampFrames"] * K["MarkStampTicks"])
                ring = age // int(K["MarkStampTicks"]) if age < stamp else int(K["MarkSteadyFrame"])
                glow = 0.6 if age < stamp else 0.2 + 0.12 * math.sin(t * 0.22 + k * 1.7)
            else:
                left = int(K["MarkDashWindup"] + (k - 1) * K["MarkDashEvery"] + K["MarkDashTicks"] - 1) - t
                if left < 0:
                    continue
                hot = left <= K["MarkDashEvery"] and t // 3 % 2 == 0
                ring = int(K["MarkHotFrame"] if hot else K["MarkSteadyFrame"])
                glow = 0.45 if hot else 0.25
            draw_mark(fr, path[k], ring, glow, k)
        S.ghost_draw(spr, fr, ghosts)
        spr.draw(fr, frame, boss[0], boss[1] + BH / 2, face, airborne=airborne, clock=int(anim))
        if phase == "marking":
            local = t if t < K["MarkFirst"] else (t - K["MarkFirst"]) % K["MarkEvery"]
            if local < 12 and (t < K["MarkFirst"] or (t - K["MarkFirst"]) // K["MarkEvery"] < K["Marks"]):
                ex = boss[0] + (-R["EyeX"] if face else R["EyeX"])
                S.gleam(fr, ex, boss[1] + BH / 2 + R["EyeY"] + 4, int(local // 3))
        for p in players:
            gx, gy = p.x, p.bottom
            if phase == "marking" and t > 1 and held > 0:                   # the drawn glide (SlowMotionSmoothing)
                gx += p.step[0] * held
                gy += p.step[1] * held
            S.draw_player(fr, gx, gy, face_right=p.face, hurt=tick - p.hurt < IMMUNE and (tick // 4) % 2 == 0)
        for x, y, a, s in numbers:
            S.text(gif, fr, (int(x) - 14, int(y)), s, fill=(255, 90, 100), big=True)
        S.text(gif, fr, (10, 8), title)
        if phase == "lead":
            S.text(gif, fr, (10, 26), "downtime: he picks the marked dashes (never the attack he just used)")
        elif phase == "marking":
            spd = speed(max(0, (zone_age or 1) - 1), slow_ticks, SM["ZoneSpeed"])
            S.text(gif, fr, (10, 26), "SLOW MOTION %.2f s / %.1f s: the world at %.0f%% speed, he at full speed; mark %d of %d set"
                   % ((t - 1) / 60.0, slow_ticks / 60.0, spd * 100, max(0, len(path) - 1), K["Marks"]), fill=LILAC)
        elif phase == "dash" and t < K["MarkDashWindup"]:
            S.text(gif, fr, (10, 26), "the world back to full speed: he draws (%d ticks), the legs turning gold as their strokes near"
                   % K["MarkDashWindup"], fill=GOLD)
        elif phase == "dash":
            done = min(strokes, (t - int(K["MarkDashWindup"])) // int(K["MarkDashEvery"]) + 1)
            S.text(gif, fr, (10, 26), "full speed: stroke %d of %d, %.1f s apart, cutting all his body passes through (%d, Expert;"
                   " ignores 50%% of defense)" % (done, strokes, K["MarkDashEvery"] / 60.0, K["MarkDamage"]), fill=GOLD)
        else:
            hits = ", ".join("%s hit %dx" % (p.name, p.hits) for p in players)
            S.text(gif, fr, (10, 26), "he sheathes: " + hits)
        gif.push(fr)
    return [p.hits for p in players]


def scene_dashes(out):
    gif = Gif(S.FONT)
    spr = S.Sprite()
    bg = N.backdrop(None)
    # 1. one player: still while the first marks fall, then runs right during the slow motion (slowed), jumps after it
    p1 = Runner(520, [(0, 0, False), (60, 1, False), (126, 1, True), (150, -1, False), (172, -1, True), (200, 0, False)], "the player")
    hits1 = run_attack(gif, spr, bg, 170, [p1], seed=7,
                       title="Bezorro's marked dashes (0.46.0), one player: 4 marks past them, numbered, laid out in the slowed moment")
    # 2. two players: one stands his ground, one runs
    pa = Runner(430, [(0, 0, False)], "left player (stands)")
    pb = Runner(700, [(0, 0, False), (40, 1, False), (110, -1, False), (150, 1, True), (178, 0, False)], "right player (moves)")
    hits2 = run_attack(gif, spr, bg, 150, [pa, pb], seed=11, lead=12,
                       title="two players: the marks go round them in a shuffled order (1 by one, 2 by the other...)")
    gif.save(out)
    print("hits:", hits1, hits2)


def marks_png(out):
    gif = Gif(S.FONT)
    sc = 2
    cell = MARK_SIZE * sc
    names = ["0 flash", "1 ring in", "2 settle", "3 steady", "4 hot", "5 digit 1", "6 digit 2", "7 digit 3", "8 digit 4"]
    sheet = Image.new("RGBA", (len(MARK) * (cell + 10) + 10, 3 * (cell + 26) + 40), (30, 30, 38, 255))
    for row, bgc in enumerate(((44, 46, 60), (176, 190, 206))):
        for i, im in enumerate(MARK):
            c = Image.new("RGBA", (cell, cell), bgc + (255,))
            c.alpha_composite(im.resize((cell, cell), Image.NEAREST))
            sheet.alpha_composite(c, (10 + i * (cell + 10), 34 + row * (cell + 26)))
            if row == 0:
                gif.text(sheet, (10 + i * (cell + 10), 14), names[i])
    hall = N.backdrop(None)
    for i in range(4):
        for j, ring in enumerate((int(K["MarkSteadyFrame"]), int(K["MarkHotFrame"]))):
            c = hall.crop((200 + i * 60, 200, 200 + i * 60 + MARK_SIZE, 200 + MARK_SIZE)).copy()
            c.alpha_composite(MARK[ring])
            c.alpha_composite(MARK[MARK_DIGIT + i])
            c = c.resize((cell, cell), Image.NEAREST)
            sheet.alpha_composite(c, (10 + (i * 2 + j) * (cell + 10), 34 + 2 * (cell + 26)))
    gif.text(sheet, (10, sheet.height - 22), "BezorroMark.png (64 x 64 game px a cell, shown 2x): the stamp, steady and hot rings, the digits;"
             " bottom: each number on its ring (steady, hot) over the ruins' wall, as drawn in game")
    sheet.convert("RGB").save(out)
    print(out, sheet.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    jobs = [("marks", lambda: marks_png(OUT + "boss-bezorro-marks.png")),
            ("dashes", lambda: scene_dashes(OUT + "boss-bezorro-marked-dashes.gif"))]
    for name, job in jobs:
        if only is None or name in only:
            job()


if __name__ == "__main__":
    main()
