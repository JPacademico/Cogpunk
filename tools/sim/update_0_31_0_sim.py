"""D5 proofs for 0.31.0 (2026-12-09): offline simulations with the real sprites and the C# constants (read from the sources).

    python -P tools/sim/update_0_31_0_sim.py [--out docs/media] [--only slams,bow,bees,bone,items]

Writes:
    2026-12-09_weapon-macuahuitl-slams.gif   the Macuahuitl (25 ticks) and the Jade Macuahuitl (36 ticks) slamming: the curve,
                                             the pose and the hits of Core/Combat/SlamSwing.cs (vanilla's hand from
                                             Player.GetFrontHandPosition, decompiled), the smear, the Macuahuitl's first cut and
                                             the Jade Macuahuitl's curse stacks, the turn to jade and the +10 heals
    2026-12-09_weapon-cogspring-bow.gif      the Cogspring Bow's bursts: 3 arrows 6 ticks apart, a 14-tick reload, one arrow
                                             spent a burst (arrows: vanilla's aiStyle 1, gravity 0.1 after 15 ticks)
    2026-12-09_research-usurper-bees.gif     Usurper: a bee every 1.5 seconds while fighting, none once 3 s pass without a hit;
                                             the bee's damage from the strongest class
    2026-12-09_research-calcified-bone.gif   Calcified: a hurt throws a bone up; it slows to a hover, arms after 30 ticks and once
                                             clear of the player, and heals 10 when grabbed; an ungrabbed one crumbles after 3 s
    2026-12-09_items-0.31.0.png              the new sprites at 4x over dark and light, the Macuahuitl and the Scrappy Bow beside

Simulations: no lighting, no tile collision beyond a flat floor, no netcode. The bees are a drawn stand-in for vanilla's bee
(vanilla's textures aren't in the repository) with a simple homing flight in place of its aiStyle 36; the enemies are the Rust
Collector's sprite; the player is the sims' mannequin.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "promo"))
import stage as S  # noqa: E402
import make_teaser as M  # noqa: E402
import update_2026_11_25_sim as U  # noqa: E402

SL = S.consts("Core/Combat/SlamSwing.cs")
SP = S.consts("Core/Combat/SwingPose.cs")
MC = S.consts("Content/Junkyard/Weapons/Macuahuitl.cs")
JM = S.consts("Content/Junkyard/Weapons/JadeMacuahuitl.cs")
JC = S.consts("Content/Gems/JadeCurseNPC.cs")
CB = S.consts("Content/Scrap/Weapons/CogspringBow.cs")
RN = S.consts("Content/Research/ResearchNodes.cs")
BONE = S.consts("Content/Research/ResearchEffects.cs")
RC = S.consts("Content/Junkyard/NPCs/RustCollector.cs")

STEP = 3                                               # game ticks a GIF frame (20 fps)
W, H, FLOOR = 480, 220, 196
JADE = (96, 214, 150)
HEAL = (52, 255, 52)
HURT = (255, 70, 70)
GOLD = (255, 224, 150)


def enemy_frame(k=0):
    sheet = S.load("Content/Junkyard/NPCs/RustCollector.png")
    fh = sheet.height // int(RC["FrameCount"])
    return S.mirror(sheet.crop((0, k * fh, sheet.width, (k + 1) * fh)))   # its sheet faces left; turned to face the player


def number(img, x, y, s, age, rgb):
    """A combat number rising and fading, in the game's colours (gold: damage, green: heals, red: hurts)."""
    if 0 <= age < 40:
        dark = tuple(int(c * 0.6) for c in rgb)
        t = S.text(s, 11, "plain", rgb, dark, (21, 22, 28))
        S.blit(img, S.faded(t, min(1.0, (40 - age) / 12.0)), int(x) - t.width // 2, int(y - age * 0.8))


# ================================================================================================
# The slam (Core/Combat/SlamSwing.cs)
# ================================================================================================
def slam_angle(done, ground):
    eo = lambda t: 1 - (1 - t) ** 3                                    # noqa: E731
    ei = lambda t: t ** 3                                              # noqa: E731
    ph = lambda d, a, b: max(0.0, min(1.0, (d - a) / (b - a)))        # noqa: E731
    if done < SL["LiftEnd"]:
        return ground + (SL["RaisedAngle"] - ground) * eo(ph(done, 0, SL["LiftEnd"]))
    if done < SL["HangEnd"]:
        return SL["RaisedAngle"] - SL["HangDrift"] * ph(done, SL["LiftEnd"], SL["HangEnd"])
    if done < SL["ImpactAt"]:
        a = SL["RaisedAngle"] - SL["HangDrift"]
        return a + (ground - a) * ei(ph(done, SL["HangEnd"], SL["ImpactAt"]))
    if done < SL["BounceEnd"]:
        return ground - SL["BounceLift"] * math.sin(math.pi * ph(done, SL["ImpactAt"], SL["BounceEnd"]))
    return ground


def ground_angle(shape, scale):
    reach = 10 + (shape["BladeTo"] - shape["GripFromCorner"]) * scale
    below = 3 + shape["BladeRadius"] * scale
    drop = 21 + 2                                       # a 42 px player: the centre 21 over the feet
    r = math.hypot(reach, below)
    a = math.asin(max(-1, min(1, drop / r))) - math.atan2(below, reach)
    return max(SL["RestMin"], min(SL["RestMax"], a))


def hand_and_corner(cx, cy, facing, shape, scale):
    """Vanilla's front hand (decompiled Player.GetFrontHandPosition, Full stretch, facing right) and the sprite's corner."""
    w = facing
    hand = (cx + math.cos(w) * 10 - 4 - 3 * math.sin(w), cy + math.sin(w) * 10 - 2 + 3 * math.cos(w))
    g = shape["GripFromCorner"] * scale
    return hand, (hand[0] - math.cos(w) * g, hand[1] - math.sin(w) * g)


def capsule_hits(a, b, r, rect):
    x0, y0, x1, y1 = rect
    for k in range(13):
        t = k / 12
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        dx = max(x0 - px, 0, px - x1)
        dy = max(y0 - py, 0, py - y1)
        if dx * dx + dy * dy <= r * r:
            return True
    return False


def slam_hits(corner, facing, shape, scale, rect):
    d = (math.cos(facing), math.sin(facing))
    a = (corner[0] + d[0] * shape["BladeFrom"] * scale, corner[1] + d[1] * shape["BladeFrom"] * scale)
    b = (corner[0] + d[0] * shape["BladeTo"] * scale, corner[1] + d[1] * shape["BladeTo"] * scale)
    return capsule_hits(a, b, shape["BladeRadius"] * scale, rect)


def draw_slammed(img, sprite, corner, facing, alpha=1.0):
    turned, pv = M.rotated(sprite, facing + math.pi / 4, (0, sprite.height))
    if alpha < 1.0:
        turned = S.faded(turned, alpha)
    S.blit(img, turned, int(round(corner[0])) - pv[0], int(round(corner[1])) - pv[1])


def slams_gif(out):
    scale = SP["SwordScale"]
    sides = []
    for name, shape, path, px, ex in (("Macuahuitl", MC, "Content/Junkyard/Weapons/Macuahuitl.png", 64, 160),
                                     ("Jade Macuahuitl", JM, "Content/Junkyard/Weapons/JadeMacuahuitl.png", 296, 400)):
        raw = S.load(path)
        sprite = raw.resize((round(raw.width * scale), round(raw.height * scale)), Image.NEAREST)   # the item scale, as the game draws it
        sides.append(dict(name=name, shape=shape, sprite=sprite, px=px, ex=ex, use=int(shape["UseTime"]), struck=-99, hit_swing=-1,
                          stacks=0, stone_until=-1, ward_until=-1, popups=[], first=True))
    foe = enemy_frame(0)
    total = 330
    frames = []
    for t in range(total):
        for sd in sides:
            use = sd["use"]
            swing, k = divmod(t, use)
            done, prev = k / use, (k - 1) / use if k > 0 else -1
            ground = ground_angle(sd["shape"], scale)
            cx, cy = sd["px"], FLOOR - 21
            rect = (sd["ex"] - foe.width // 2 + 6, FLOOR - foe.height + 8, sd["ex"] + foe.width // 2 - 6, FLOOR)
            for back in (0, 0.5, 1):                       # this tick, halfway back and a tick back
                f = slam_angle(max(0.0, (k - back) / use), ground)
                _, corner = hand_and_corner(cx, cy, f, sd["shape"], scale)
                if SL["HangEnd"] <= done < SL["BounceEnd"] and sd["hit_swing"] != swing and slam_hits(corner, f, sd["shape"], scale, rect):
                    sd["hit_swing"] = swing
                    sd["struck"] = t
                    jade = sd["name"].startswith("Jade")
                    if jade:
                        stone = t < sd["stone_until"]
                        if stone:
                            sd["popups"].append((cx, cy - 34, "+%d" % int(JM["PetrifiedHeal"]), t, HEAL))
                        sd["popups"].append((sd["ex"], rect[1] - 6, str(int(JM["Damage"])), t, GOLD))
                        if not stone and t >= sd["ward_until"]:
                            sd["stacks"] += 1
                            if sd["stacks"] >= JC["Stacks"]:
                                sd["stacks"] = 0
                                sd["stone_until"] = t + int(JC["PetrifyTicks"])
                                sd["ward_until"] = t + int(JC["WardTicks"])
                    else:
                        dmg = int(MC["Damage"] * (MC["FirstHitMultiplier"] if sd["first"] else 1))
                        sd["popups"].append((sd["ex"], rect[1] - 6, str(dmg), t, GOLD))
                        sd["first"] = False
                    break
        if t % STEP:
            continue
        img = U.backdrop(floor=FLOOR, w=W, h=H)
        d = ImageDraw.Draw(img)
        d.line([(W // 2, 30), (W // 2, FLOOR)], fill=(60, 70, 110, 255))
        for sd in sides:
            use = sd["use"]
            k = t % use
            done = k / use
            ground = ground_angle(sd["shape"], scale)
            cx, cy = sd["px"], FLOOR - 21
            fr = foe
            if t < sd["stone_until"]:
                fr = S.tinted(foe, JADE, 0.75)
            elif sd["stacks"] > 0:
                fr = S.tinted(foe, JADE, 0.18 * sd["stacks"])
            if 0 <= t - sd["struck"] < 5:
                fr = S.tinted(fr, (255, 255, 255), 0.6)
            S.blit(img, fr, sd["ex"] - fr.width // 2, FLOOR - fr.height + 2)
            # the smear: three ticks back while it comes down
            if SL["HangEnd"] <= done < SL["ImpactAt"] + 1 / use:
                for g, alpha in enumerate((0.42, 0.26, 0.12)):
                    db = (k - g - 1) / use
                    if db < SL["HangEnd"]:
                        break
                    fb = slam_angle(db, ground)
                    _, cb = hand_and_corner(cx, cy, fb, sd["shape"], scale)
                    draw_slammed(img, sd["sprite"], cb, fb, alpha)
            U.put_player(img, cx, FLOOR, 0, True)
            f = slam_angle(done, ground)
            _, corner = hand_and_corner(cx, cy, f, sd["shape"], scale)
            draw_slammed(img, sd["sprite"], corner, f)
            if 0 <= k - SL["ImpactAt"] * use < 4:                # the strike's puff
                dd = ImageDraw.Draw(img)
                hx = corner[0] + math.cos(f) * sd["shape"]["BladeTo"] * scale * 0.85
                for j in range(6):
                    dd.rectangle([hx - 8 + j * 3, FLOOR - 4 - (j % 3) * 2, hx - 7 + j * 3, FLOOR - 3 - (j % 3) * 2],
                                 fill=(JADE if sd["name"].startswith("Jade") else (40, 36, 52)) + (255,))
            for (x, y, s, born, rgb) in sd["popups"]:
                number(img, x, y, s, t - born, rgb)
            U.label(img, sd["name"], sd["px"] - 40, 22)
            if sd["name"].startswith("Jade"):
                state = ("turned to jade: hits heal +%d" % JM["PetrifiedHeal"]) if t < sd["stone_until"] else \
                    ("curse %d/%d" % (sd["stacks"], JC["Stacks"]) if t >= sd["ward_until"] else "warded (no new stacks)")
                U.label(img, "%d dmg, %d ticks; %s" % (JM["Damage"], use, state), sd["px"] - 40, 34, width=40)
            else:
                U.label(img, "%d dmg, %d ticks; first cut x%d" % (MC["Damage"], use, MC["FirstHitMultiplier"]), sd["px"] - 40, 34, width=40)
        U.label(img, "Both Macuahuitls slam like the Metal Wrench: hits from %d%% to %d%% of a swing"
                % (round(SL["HangEnd"] * 100), round(SL["BounceEnd"] * 100)), 6, 4)
        frames.append(img)
    U.save_gif(frames, out)


# ================================================================================================
# The Cogspring Bow
# ================================================================================================
def bow_gif(out):
    bow = S.load("Content/Scrap/Weapons/CogspringBow.png")
    shot, n, reload = int(CB["ShotTime"]), int(CB["ArrowsPerBurst"]), int(CB["ReloadTicks"])
    cycle = shot * n + reload
    speed = CB["ArrowSpeed"]
    px, cx, cy = 60, 60, FLOOR - 21
    target = (410, FLOOR - 50, 440, FLOOR)
    arrows, popups, frames = [], [], []
    ammo, bursts = 30, 0
    for t in range(cycle * 5 + 40):
        k = t % cycle
        if t < cycle * 5 and k < shot * n and k % shot == 0:
            if k == 0:
                ammo -= 1                                # consumeAmmoOnFirstShotOnly: only the burst's first arrow
                bursts += 1
            aim = math.atan2((target[1] + target[3]) / 2 - cy - 18, target[0] - cx)
            arrows.append(dict(x=cx + 12, y=cy - 2, vx=math.cos(aim) * speed, vy=math.sin(aim) * speed, age=0, live=True))
        for a in arrows:
            if not a["live"]:
                continue
            a["age"] += 1
            if a["age"] >= 15:
                a["vy"] = min(a["vy"] + 0.1, 16.0)
            a["x"] += a["vx"]
            a["y"] += a["vy"]
            if target[0] <= a["x"] <= target[2] and target[1] <= a["y"] <= target[3]:
                popups.append((a["x"], target[1] - 6, str(int(CB["Damage"]) + 5), t, GOLD))
                a["live"] = False
            elif a["y"] >= FLOOR or a["x"] > W:
                a["live"] = False
        if t % STEP:
            continue
        img = U.backdrop(floor=FLOOR, w=W, h=H)
        d = ImageDraw.Draw(img)
        d.rectangle(list(target), fill=(138, 90, 60, 255), outline=(40, 21, 14, 255))
        U.put_player(img, px, FLOOR, 0, True)
        firing = k < shot * n and t < cycle * 5
        aim = math.atan2((target[1] + target[3]) / 2 - cy - 18, target[0] - cx)
        turned, pv = M.rotated(bow, aim, (bow.width // 2 - 2, bow.height // 2))
        S.blit(img, turned, cx + 10 - pv[0], cy - 2 - pv[1])
        for a in arrows:
            if a["live"]:
                ang = math.atan2(a["vy"], a["vx"])
                tail = (a["x"] - math.cos(ang) * 14, a["y"] - math.sin(ang) * 14)
                d.line([tail, (a["x"], a["y"])], fill=(138, 90, 60, 255), width=2)
                d.rectangle([a["x"] - 1, a["y"] - 1, a["x"] + 1, a["y"] + 1], fill=(183, 191, 202, 255))
        for (x, y, s, born, rgb) in popups:
            number(img, x, y, s, t - born, rgb)
        U.label(img, "Cogspring Bow: %d arrows %d ticks apart, %d-tick reload" % (n, shot, reload), 6, 4)
        U.label(img, "%d + ammo damage; %d bursts; ammo left: %d (1 per burst)%s"
                % (CB["Damage"], bursts, ammo, "   firing" if firing else ""), 6, 18)
        frames.append(img)
    U.save_gif(frames, out)


# ================================================================================================
# Usurper
# ================================================================================================
def bee_sprite(frame):
    """A stand-in for vanilla's small bee (its texture isn't in the repository): striped body, a wing beat of 2 frames."""
    im = Image.new("RGBA", (10, 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([2, 3, 8, 6], fill=(240, 200, 40, 255))
    d.rectangle([4, 3, 4, 6], fill=(40, 30, 20, 255))
    d.rectangle([6, 3, 6, 6], fill=(40, 30, 20, 255))
    d.rectangle([8, 4, 9, 5], fill=(40, 30, 20, 255))
    wing = (220, 235, 255, 255)
    if frame:
        d.rectangle([3, 0, 5, 2], fill=wing)
    else:
        d.rectangle([3, 1, 6, 2], fill=wing)
    return im


def bees_gif(out):
    rng = random.Random(3)
    interval, combat_len = int(RN["UsurperIntervalTicks"]), int(RN["UsurperCombatTicks"])
    base = int(RN["UsurperBeeDamage"])
    summon_bonus = 0.30                                 # the player in the proof: a summoner with +30% summon damage
    damage = int(base * (1 + summon_bonus))
    px = 90
    foes = [dict(x=300.0 + 40 * i, hp=200, flash=-99) for i in range(3)]
    bees, popups, frames = [], [], []
    combat, bee_t = 0, 0
    swing_until = 240                                   # the player attacks for 4 s, then stops
    shots = []
    for t in range(480):
        if t < swing_until and t % 30 == 0:             # the player's own shot at the nearest foe every half second
            combat = combat_len if combat > 0 else combat_len
            if t == 0:
                bee_t = 0
            popups.append((foes[0]["x"], FLOOR - 60, "24", t, GOLD))
            foes[0]["flash"] = t
            shots.append(t)
        if combat > 0:
            combat -= 1
            bee_t -= 1
            if bee_t <= 0:
                bee_t = interval
                bees.append(dict(x=px + 4.0, y=FLOOR - 30.0, vx=rng.uniform(-2, 2), vy=rng.uniform(-2.5, -1), life=150, target=rng.randrange(3)))
        for b in bees:
            if b["life"] <= 0:
                continue
            b["life"] -= 1
            f = foes[b["target"]]
            tx, ty = f["x"], FLOOR - 24
            dx, dy = tx - b["x"], ty - b["y"]
            dist = max(1.0, math.hypot(dx, dy))
            b["vx"] += dx / dist * 0.35 + rng.uniform(-0.3, 0.3)
            b["vy"] += dy / dist * 0.35 + rng.uniform(-0.3, 0.3)
            sp = math.hypot(b["vx"], b["vy"])
            if sp > 4.5:
                b["vx"], b["vy"] = b["vx"] / sp * 4.5, b["vy"] / sp * 4.5
            b["x"] += b["vx"]
            b["y"] += b["vy"]
            if dist < 12:
                popups.append((f["x"], FLOOR - 48, str(damage), t, (255, 214, 60)))
                f["flash"] = t
                b["life"] = 0
        if t % STEP:
            continue
        img = U.backdrop(floor=FLOOR, w=W, h=H)
        U.put_player(img, px, FLOOR, 0, True)
        for f in foes:
            fr = enemy_frame(0)
            if 0 <= t - f["flash"] < 5:
                fr = S.tinted(fr, (255, 255, 255), 0.6)
            S.blit(img, fr, int(f["x"]) - fr.width // 2, FLOOR - fr.height + 2)
        for b in bees:
            if b["life"] > 0:
                im = bee_sprite((t // 3) % 2)
                if b["vx"] < 0:
                    im = S.mirror(im)
                S.blit(img, im, int(b["x"]) - 5, int(b["y"]) - 4)
        for (x, y, s, born, rgb) in popups:
            number(img, x, y, s, t - born, rgb)
        d = ImageDraw.Draw(img)
        for born in shots:
            if 0 <= t - born < 4:                       # the shot's tracer
                d.line([(px + 10, FLOOR - 24), (foes[0]["x"] - 14, FLOOR - 24)], fill=(255, 236, 170, 255), width=1)
        bar = int(120 * combat / combat_len)
        d.rectangle([6, 40, 126, 46], outline=(140, 150, 180, 255))
        if bar > 0:
            d.rectangle([7, 41, 6 + bar, 45], fill=(240, 200, 40, 255))
        U.label(img, "Usurper: a bee every %d ticks while in combat (a hit within %d ticks)" % (interval, combat_len), 6, 4)
        U.label(img, "bee: %d x the strongest class (summon +%d%%) = %d   %s" % (base, summon_bonus * 100, damage,
                "IN COMBAT" if combat > 0 else "out of combat: no bees"), 6, 18)
        U.label(img, "combat", 130, 37)
        frames.append(img)
    U.save_gif(frames, out)


# ================================================================================================
# Calcified's bone
# ================================================================================================
def bone_gif(out):
    sheet = S.load("Content/Research/CalcifiedBone.png")
    spins = int(BONE["Spins"])
    cells = [sheet.crop((0, k * 16, 14, k * 16 + 14)) for k in range(spins)]
    launch, arm = int(BONE["LaunchTicks"]), int(BONE["ArmTicks"])
    life = launch + int(RN["CalcifiedHoverTicks"])
    drag, speed = BONE["Drag"], BONE["LaunchSpeed"]
    heal = int(RN["CalcifiedHeal"])
    rng = random.Random(9)
    px, py, vy = 150.0, float(FLOOR), 0.0
    foe_x = 200
    bones, popups, frames = [], [], []
    hp = 300
    hurts = (20, 260)                                   # two hits: the first bone is grabbed, the second left to crumble
    jump_at = 80
    for t in range(520):
        if t in hurts:
            hp -= 18
            popups.append((px, py - 50, "18", t, HURT))
            ang = -math.pi / 2 + rng.uniform(-BONE["LaunchCone"], BONE["LaunchCone"])
            bones.append(dict(x=px, y=py - 21, vx=math.cos(ang) * speed, vy=math.sin(ang) * speed, age=0, cleared=False, gone=False,
                              frame=0, fc=0, born=t))
        # the player: walks under the first bone once it hovers, then hops for it
        if bones and 50 <= t < jump_at and abs(px - bones[0]["x"]) > 2:
            px += 2.0 if bones[0]["x"] > px else -2.0
        if t == jump_at:
            vy = -5.01
        if py < FLOOR or vy < 0:
            vy += 0.4 if t - jump_at > 5 else 0.0         # a short hop: the jump key let go after 5 ticks (vanilla: 5.01 px/tick while held)
            py += vy
            if py >= FLOOR:
                py, vy = float(FLOOR), 0.0
        prect = (px - 10, py - 42, px + 10, py)
        for b in bones:
            if b["gone"]:
                continue
            b["age"] += 1
            if b["age"] < launch:
                b["vx"] *= drag
                b["vy"] *= drag
            else:
                b["vx"] = b["vy"] = 0.0
            b["x"] += b["vx"]
            b["y"] += b["vy"]
            b["fc"] += 1
            if b["fc"] >= (3 if b["age"] < launch else 9):
                b["fc"] = 0
                b["frame"] = (b["frame"] + 1) % spins
            brect = (b["x"] - 7, b["y"] - 7, b["x"] + 7, b["y"] + 7)
            touching = not (brect[2] < prect[0] or brect[0] > prect[2] or brect[3] < prect[1] or brect[1] > prect[3])
            if not touching:
                b["cleared"] = True
            if touching and b["cleared"] and b["age"] >= arm and hp < 400:
                hp = min(400, hp + heal)
                popups.append((px, py - 50, "+%d" % heal, t, HEAL))
                b["gone"] = True
            elif b["age"] >= life:
                b["gone"] = True
                b["crumbled"] = t
        if t % STEP:
            continue
        img = U.backdrop(floor=FLOOR, w=W, h=H)
        fr = enemy_frame(0)
        S.blit(img, fr, foe_x - fr.width // 2, FLOOR - fr.height + 2)
        U.put_player(img, px, py, 0, True)
        for b in bones:
            if b["gone"]:
                if 0 <= t - b.get("crumbled", -99) < 9:
                    d = ImageDraw.Draw(img)
                    for j in range(5):
                        d.rectangle([b["x"] - 6 + j * 3, b["y"] + (t - b["crumbled"]) + j % 2, b["x"] - 5 + j * 3,
                                     b["y"] + 1 + (t - b["crumbled"]) + j % 2], fill=(246, 231, 161, 255))
                continue
            settle = max(0.0, min(1.0, (b["age"] - launch * 0.5) / (launch * 0.5)))
            bob = math.sin(t / 60 * math.tau / BONE["BobSeconds"]) * BONE["BobPixels"] * settle
            armed = min(1.0, b["age"] / arm)
            cell = cells[b["frame"]]
            cell = S.faded(cell, 0.55 + 0.45 * armed)
            S.blit(img, cell, int(round(b["x"] - 7)), int(round(b["y"] - 7 + bob)))
            if armed >= 1.0:
                U.label(img, "armed" if b["cleared"] else "not clear yet", int(b["x"]) - 18, int(b["y"]) - 22)
            else:
                U.label(img, "arming", int(b["x"]) - 16, int(b["y"]) - 22)
        for (x, y, s, born, rgb) in popups:
            number(img, x, y, s, t - born, rgb)
        U.label(img, "Calcified (0.31.0): a hurt throws a bone up; it hovers %d s and heals %d when grabbed (armed after %d ticks "
                "and once clear of you)" % (RN["CalcifiedHoverTicks"] // 60, heal, arm), 6, 4)
        U.label(img, "life %d/400" % hp, 6, 30)
        frames.append(img)
    U.save_gif(frames, out)


# ================================================================================================
def items_png(out):
    pics = (("Jade Macuahuitl", "Content/Junkyard/Weapons/JadeMacuahuitl.png"), ("Macuahuitl", "Content/Junkyard/Weapons/Macuahuitl.png"),
            ("Cogspring Bow", "Content/Scrap/Weapons/CogspringBow.png"), ("Scrappy Bow", "Content/Scrap/Weapons/ScrappyBow.png"),
            ("Mechanist Emblem", "Content/Mechanist/Accessories/MechanistEmblem.png"))
    z = 4
    ims = [(n, S.load(p)) for n, p in pics]
    width = sum(max(im.width * z, 150) + 24 for _, im in ims) + 24
    height = max(im.height * z for _, im in ims) + 40
    sheet = Image.new("RGBA", (width, height * 2), (30, 30, 38, 255))
    x = 24
    for name, im in ims:
        big = im.resize((im.width * z, im.height * z), Image.NEAREST)
        sheet.alpha_composite(big, (x, 28))
        light = Image.new("RGBA", big.size, (190, 205, 225, 255))
        light.alpha_composite(big)
        sheet.alpha_composite(light, (x, height + 28))
        U.label(sheet, "%s %dx%d" % (name, im.width, im.height), x, 8)
        x += max(big.width, 150) + 24
    sheet.save(out)
    print("wrote", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--only", default="slams,bow,bees,bone,items")
    args = ap.parse_args()
    jobs = {
        "slams": (slams_gif, "2026-12-09_weapon-macuahuitl-slams.gif"),
        "bow": (bow_gif, "2026-12-09_weapon-cogspring-bow.gif"),
        "bees": (bees_gif, "2026-12-09_research-usurper-bees.gif"),
        "bone": (bone_gif, "2026-12-09_research-calcified-bone.gif"),
        "items": (items_png, "2026-12-09_items-0.31.0.png"),
    }
    for key in args.only.split(","):
        fn, name = jobs[key.strip()]
        fn(os.path.join(args.out, name))


if __name__ == "__main__":
    main()
