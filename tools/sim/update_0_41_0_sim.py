"""D5 proofs for the 0.41.0 batch (2026-12-15), from the real sprites and the constants parsed out of the C# files. Run from the
repo root:

    python -P tools/sim/update_0_41_0_sim.py [--only sprite,crossbow,builder,research]

Writes to docs/media/:
    2026-12-15_weapon-cogspring-crossbow.png   the Cogspring Crossbow at 4x over a dark and a light background, beside the
              Cogspring Sword and Bow it is drawn after.
    2026-12-15_weapon-cogspring-crossbow.gif   the crossbow held the way vanilla holds a gun (the pivot on the player's centre
              at the sprite's (-HoldoutOffset.X, middle), CogspringCrossbow.Holdout) firing at its use time: one shot tick by
              tick at a third of the speed, then in real time until a 100-steam tank runs dry and the player overheats
              (SteamPlayer: 12 steam a shot, the last one on credit). The arrow leaves the drawn bolt (MuzzleDistance,
              BoltRise) at ShotSpeed + a Wooden Arrow's 3 and falls as vanilla's arrows do (decompiled Projectile.AI_001: after
              15 ticks, +0.1 a tick).
    2026-12-15_mechanist-builder-summons.gif   a Builder with two Mice Bots and a 48-steam tank: the bites cost a steam each
              (one payment per ContactAttackTicks a bot) and the refill keeps running; the crossbow's hits tag the dummy for
              TagFraction of the hit (the bites add it); the tank runs dry, the player overheats and the bots seize up venting
              steam until the tank is full again (90 ticks' wait, then 20 a second), then bite again.
    2026-12-15_research-mechanist-fork.png   the Mechanist tab's fork: Frontliner, Builder and Backliner under Superhot, Loose
              Wires below any of them; before a choice (each warns that it seals the other two) and after Builder was chosen
              (the other two sealed). Node frames, icons and the hand-drawn links replayed from ResearchUIState
              (tools/sim/update_0_15_0_sim.py).

A simulation: no lighting, no world collision, a stand-in player (the Scrap armor) and dummy, a stand-in arrow (vanilla's
sprite isn't ours), the Mice Bots' path scripted (their AI isn't replayed), damage numbers before defense.
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import Gif, backdrop  # noqa: E402
import update_0_15_0_sim as rt  # noqa: E402  (the research field: node frames, links)

OUT = "docs/media/"
FONT = "C:/Windows/Fonts/arialbd.ttf"
M = "Content/Mechanist/"
XBOW = M + "Weapons/CogspringCrossbow.png"
TPF = 3


def const(path, name):
    m = re.search(r"\b" + name + r"\s*=\s*(-?[\d.]+)[fm]?\b", open(path, encoding="utf-8").read())
    if not m:
        raise SystemExit(f"{name} not found in {path}")
    return float(m.group(1))


def vec(path, name):
    m = re.search(name + r"\s*=\s*new\(\s*(-?[\d.]+)f,\s*(-?[\d.]+)f\s*\)", open(path, encoding="utf-8").read())
    return float(m.group(1)), float(m.group(2))


CS = M + "Weapons/CogspringCrossbow.cs"
K = {
    "Damage": const(CS, "Damage"), "UseTime": int(const(CS, "UseTime")), "Steam": const(CS, "Steam"),
    "ShotSpeed": const(CS, "ShotSpeed"), "Muzzle": const(CS, "MuzzleDistance"), "Rise": const(CS, "BoltRise"),
    "Crit": const(CS, "CritChance"), "Holdout": vec(CS, "Holdout"),
    "RegenDelay": int(const(M + "SteamPlayer.cs", "RegenDelayTicks")), "RegenInterval": int(const(M + "SteamPlayer.cs", "RegenIntervalTicks")),
    "Regen": int(const(M + "SteamPlayer.cs", "BaseRegenAmount")), "SummonSteam": const(M + "SteamPlayer.cs", "SummonAttackSteam"),
    "ContactTicks": int(const(M + "Summons/MechanistSummons.cs", "ContactAttackTicks")),
    "TagFraction": const(M + "Summons/BuilderPlayer.cs", "TagFraction"), "TagTicks": int(const(M + "Summons/BuilderPlayer.cs", "TagTicks")),
    "BotDamage": const("Content/Scrap/Minions/MiceBot.cs", "Damage") if re.search(r"\bDamage\s*=", open("Content/Scrap/Minions/MiceBot.cs", encoding="utf-8").read()) else 8,
}
ARROW_SPEED = 3.0                      # a Wooden Arrow's own shootSpeed, added by vanilla's PickAmmo
ARROW_DAMAGE = 5                       # a Wooden Arrow's damage
GRAVITY_AFTER, GRAVITY, FALL_CAP = 15, 0.1, 16.0


def font(size):
    return ImageFont.truetype(FONT, size)


def label(img, xy, s, f, fill=(238, 241, 243)):
    d = ImageDraw.Draw(img)
    for ox, oy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        d.text((xy[0] + ox, xy[1] + oy), s, fill=(21, 22, 28), font=f)
    d.text(xy, s, fill=fill, font=f)


class Steam:
    """SteamPlayer's tank, line for line for what these scenes use (owner side): Spend with the on-credit last attack and the
    queued overheat, the summons' TrySpendSummonAttack (no NoteAttack), the per-tick refill after the delay, the overheat's end."""

    def __init__(self, cap):
        self.max, self.steam, self.since, self.carry = cap, float(cap), K["RegenDelay"], 0.0
        self.overheated, self.pending = False, False

    def can_attack(self, cost):
        if self.pending or self.overheated:
            return False
        return self.steam >= cost or self.max >= cost     # a tank large enough allows the last use on credit

    def spend(self, cost):
        if self.steam >= cost:
            self.steam -= cost
        else:
            self.steam = 0
            self.pending = True                          # the overheat starts once the attack is over
        self.since = 0

    def summon_attack(self):
        if self.overheated or self.pending or self.steam < K["SummonSteam"]:
            return False
        self.steam -= K["SummonSteam"]
        return True

    def tick(self, attacking):
        if attacking:
            self.since = 0
        if self.since < K["RegenDelay"]:
            self.since += 1
        elif self.steam < self.max:
            amount = K["Regen"] / K["RegenInterval"] + self.carry
            whole = int(amount)
            self.carry = amount - whole
            self.steam = min(self.max, self.steam + whole)
        if self.overheated and self.steam >= self.max:
            self.overheated = False


def gauge(img, x, y, st, f):
    d = ImageDraw.Draw(img)
    w = 160
    d.rectangle((x - 2, y - 2, x + w + 2, y + 14), fill=(21, 22, 28))
    fill = (236, 113, 40) if st.overheated else (195, 200, 205)
    d.rectangle((x, y, x + int(w * st.steam / st.max), y + 12), fill=fill)
    label(img, (x + w + 10, y - 3), ("OVERHEATED  " if st.overheated else "") + "steam %d/%d" % (st.steam, st.max), f,
          (236, 113, 40) if st.overheated else (238, 241, 243))


def arrow(d, x, y, vx, vy):
    """A stand-in arrow, 26 px, along its velocity: an oak shaft, a steel head, a pale fletching."""
    n = math.hypot(vx, vy) or 1.0
    ux, uy = vx / n, vy / n
    tail = (x - ux * 20, y - uy * 20)
    d.line((tail, (x, y)), fill=(146, 86, 42), width=2)
    d.line(((x, y), (x + ux * 6, y + uy * 6)), fill=(183, 191, 202), width=3)
    d.line((tail, (tail[0] - ux * 5 - uy * 2, tail[1] - uy * 5 + ux * 2)), fill=(238, 241, 243), width=2)


def held(img, player_center, sprite):
    """Vanilla's gun hold (decompiled ItemCheck_ApplyUseStyle style 5, DrawPlayer_27_HeldItem): the sprite's (-X, H/2) on the
    player's centre, Y lower; facing right, level aim (no rotation)."""
    hx, hy = K["Holdout"]
    img.alpha_composite(sprite, (int(player_center[0] + hx), int(player_center[1] + hy - sprite.height / 2)))


def muzzle(center):
    return center[0] + K["Muzzle"], center[1] - K["Rise"]


# ---------------------------------------------------------------------------------------------------------------------
def scene_sprite():
    f = font(15)
    items = [(XBOW, "Cogspring Crossbow"), (M + "Weapons/CogspringSword.png", "Cogspring Sword"),
             ("Content/Scrap/Weapons/CogspringBow.png", "Cogspring Bow")]
    z = 4
    imgs = [Image.open(p).convert("RGBA") for p, _ in items]
    w = sum(i.width * z for i in imgs) + 40 * (len(imgs) + 1)
    h = max(i.height * z for i in imgs) * 2 + 90
    out = Image.new("RGBA", (w, h), (34, 36, 46, 255))
    x = 40
    for img, (_, name) in zip(imgs, items):
        big = img.resize((img.width * z, img.height * z), Image.NEAREST)
        out.alpha_composite(big, (x, 34))
        light = Image.new("RGBA", big.size, (150, 190, 230, 255))
        light.alpha_composite(big)
        out.alpha_composite(light, (x, h // 2 + 30))
        label(out, (x, 8), name + ("  (new)" if name.endswith("Crossbow") else ""), f, (223, 185, 78))
        x += big.width + 40
    path = OUT + "2026-12-15_weapon-cogspring-crossbow.png"
    out.save(path)
    print("wrote", path)


# ---------------------------------------------------------------------------------------------------------------------
def scene_crossbow():
    W, H, G = 640, 230, 200
    gif = Gif(FONT)
    f = font(13)
    bg = backdrop(W, H, G)
    me = rt.player()
    xbow = Image.open(XBOW).convert("RGBA")
    center = (90.0, G - me.height / 2 - 2)
    speed = K["ShotSpeed"] + ARROW_SPEED
    damage = K["Damage"] + ARROW_DAMAGE

    def frame(arrows, st, tick, note, recoil):
        img = bg.copy()
        img.alpha_composite(me, (int(center[0] - me.width / 2), int(center[1] - me.height / 2)))
        held(img, (center[0] - recoil, center[1]), xbow)
        d = ImageDraw.Draw(img)
        for a in arrows:
            arrow(d, a[0], a[1], a[2], a[3])
        for k in range(10):                          # a tile ruler along the ground: 16 px a tile, every 5 tiles marked
            d.line((center[0] + k * 80, G + 6, center[0] + k * 80, G + 14), fill=(60, 40, 22), width=2)
        gauge(img, 12, 12, st, f)
        label(img, (12, 34), "Cogspring Crossbow: %d + arrow damage, %d ticks, %d steam a shot, %d%% crit; arrow %.0f + %.0f px a tick" % (
            K["Damage"], K["UseTime"], K["Steam"], K["Crit"], K["ShotSpeed"], ARROW_SPEED), f)
        label(img, (12, H - 22), note, f, (223, 185, 78))
        return img

    # one shot, tick by tick (shown at a third of the speed), then real time until the overheat
    for slow, ticks in ((True, 36), (False, K["UseTime"] * 9 + 80)):
        st = Steam(100)
        arrows, use = [], 0
        for tick in range(ticks):
            attacking = use > 0
            if use == 0 and (slow and tick == 0 or not slow) and st.can_attack(K["Steam"]):
                st.spend(K["Steam"])
                use = K["UseTime"]
                mx, my = muzzle(center)
                arrows.append([mx, my, speed, 0.0, 0])
            if use > 0:
                use -= 1
                if use == 0 and st.pending:
                    st.pending, st.overheated = False, True
            st.tick(attacking)
            for a in arrows:
                a[4] += 1
                if a[4] >= GRAVITY_AFTER:
                    a[3] = min(FALL_CAP, a[3] + GRAVITY)
                a[0] += a[2]
                a[1] += a[3]
            arrows = [a for a in arrows if a[0] < W + 30 and a[1] < G]
            since = K["UseTime"] - use
            recoil = 3.0 * (6 - since) / 6 if use > 0 and since < 6 else 0.0   # GunRecoil's kick back, eased out
            if slow:
                note = "slow motion (1/3): one shot, tick %d: %d px from the player" % (tick, (arrows[0][0] - center[0]) if arrows else 0)
                gif.push(frame(arrows, st, tick, note, recoil), 2)
            elif tick % TPF == 0:
                note = "real time: a shot every %d ticks; the tank pays 12 a shot, the last on credit" % K["UseTime"]
                if st.overheated:
                    note = "overheated: no items until the tank is full again"
                gif.push(frame(arrows, st, tick, note, recoil), 2)
    path = OUT + "2026-12-15_weapon-cogspring-crossbow.gif"
    gif.save(path)


# ---------------------------------------------------------------------------------------------------------------------
def scene_builder():
    W, H, G = 640, 240, 205
    gif = Gif(FONT)
    f = font(13)
    bg = backdrop(W, H, G)
    me = rt.player()
    xbow = Image.open(XBOW).convert("RGBA")
    sheet = Image.open("Content/Scrap/Minions/MiceBotMinion.png").convert("RGBA")
    fh = sheet.height // 8
    bot_frames = [sheet.crop((0, k * fh, sheet.width, (k + 1) * fh)) for k in range(8)]
    center = (90.0, G - me.height / 2 - 2)
    dummy_x = 470
    st = Steam(48)
    bots = [{"x": 300.0, "phase": 0, "next_pay": 0, "frame": 0, "cd": 0}, {"x": 380.0, "phase": 25, "next_pay": 0, "frame": 3, "cd": 7}]
    arrows, popups, puffs = [], [], []
    tag, tag_until, use = 0, -1, 0
    speed = K["ShotSpeed"] + ARROW_SPEED
    shot_damage = K["Damage"] + ARROW_DAMAGE
    fire_from, fire_to = 90, 90 + K["UseTime"] * 5
    paid = 0
    total = fire_to + K["RegenDelay"] + int(48 * K["RegenInterval"] / K["Regen"]) + 75
    recovered = False
    for tick in range(total):
        held_now = st.overheated                 # BuilderPlayer.SummonsHeld: the state the projectiles see this tick
        attacking = use > 0
        # the player: fires from fire_from while it can
        if fire_from <= tick < fire_to and use == 0 and st.can_attack(K["Steam"]):
            st.spend(K["Steam"])
            use = K["UseTime"]
            mx, my = muzzle(center)
            arrows.append([mx, my - 18, speed, 0.0, 0])
        if use > 0:
            use -= 1
            if use == 0 and st.pending:
                st.pending, st.overheated = False, True
        # the bots: hop round the dummy and bite every 15 ticks (their local hit cooldown); a payment at most once per
        # ContactAttackTicks; seized while overheated
        for b in bots:
            if held_now:
                if tick % 9 == 0:
                    puffs.append([b["x"] + 8, G - 26, 0])
                continue
            target = dummy_x - 30 + 24 * math.sin((tick + b["phase"]) / 14.0)
            b["x"] += max(-3.0, min(3.0, (target - b["x"]) * 0.2))
            if tick % 4 == 0:
                b["frame"] = (b["frame"] + 1) % 8
            b["cd"] = max(0, b["cd"] - 1)
            if abs(b["x"] - (dummy_x - 16)) < 22 and b["cd"] == 0:
                pays = tick >= b["next_pay"]
                if not pays or st.summon_attack():
                    if pays:
                        b["next_pay"] = tick + K["ContactTicks"]
                        paid += 1
                    b["cd"] = 15
                    extra = tag if tick < tag_until else 0
                    popups.append([dummy_x - 4 + (len(popups) % 3) * 6, G - 70, "%d+%d" % (K["BotDamage"], extra) if extra else "%d" % K["BotDamage"],
                                   (150, 220, 170) if extra else (238, 241, 243), 30])
        st.tick(attacking)
        recovered |= held_now and not st.overheated
        for a in arrows:
            a[4] += 1
            if a[4] >= GRAVITY_AFTER:
                a[3] = min(FALL_CAP, a[3] + GRAVITY)
            a[0] += a[2]
            a[1] += a[3]
            if a[0] >= dummy_x - 6 and a[4] >= 0:
                a[4] = -999                       # hit: the tag
                tag = max(1, round(shot_damage * K["TagFraction"]))
                tag_until = tick + K["TagTicks"]
                popups.append([dummy_x - 10, G - 96, "%d  tag +%d" % (shot_damage, tag), (223, 185, 78), 40])
        arrows = [a for a in arrows if a[4] >= 0 and a[0] < W]
        for p in popups:
            p[1] -= 0.6
            p[4] -= 1
        popups = [p for p in popups if p[4] > 0]
        for p in puffs:
            p[1] -= 0.8
            p[2] += 1
        puffs = [p for p in puffs if p[2] < 24]
        if tick % TPF:
            continue
        img = bg.copy()
        d = ImageDraw.Draw(img)
        # the dummy: a post and a straw body
        d.rectangle((dummy_x - 3, G - 40, dummy_x + 3, G), fill=(110, 60, 30))
        d.rectangle((dummy_x - 12, G - 52, dummy_x + 12, G - 22), fill=(212, 154, 90))
        if tick < tag_until:
            d.rectangle((dummy_x - 14, G - 54, dummy_x + 14, G - 20), outline=(223, 185, 78), width=2)
        img.alpha_composite(me, (int(center[0] - me.width / 2), int(center[1] - me.height / 2)))
        held(img, center, xbow)
        for b in bots:
            fr = bot_frames[b["frame"]]
            img.alpha_composite(fr, (int(b["x"]), int(G - fr.height)))
        for a in arrows:
            arrow(d, a[0], a[1], a[2], a[3])
        for p in puffs:
            r = 2 + p[2] // 6
            d.rectangle((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=(238, 241, 243) if p[2] < 16 else (195, 200, 205))
        for p in popups:
            label(img, (int(p[0]), int(p[1])), p[2], f, p[3])
        gauge(img, 12, 12, st, f)
        if st.overheated:
            note = "overheated: the bots seize up, venting steam, until the tank is full"
        elif recovered:
            note = "the tank is full again: the bots bite again"
        elif tick < fire_from:
            note = "bites: 1 steam each (one a bot every %d ticks); the refill keeps running" % K["ContactTicks"]
        else:
            note = "crossbow hits tag the dummy for %d%% of the hit: the bites add it" % round(K["TagFraction"] * 100)
        label(img, (12, 34), "Builder: two Mice Bots deal mechanist damage; a 48-steam tank; steam paid by the bites: %d" % paid, f)
        label(img, (12, H - 22), note, f, (223, 185, 78))
        gif.push(img, 2)
    path = OUT + "2026-12-15_mechanist-builder-summons.gif"
    gif.save(path)


# ---------------------------------------------------------------------------------------------------------------------
def scene_research():
    src = open(rt.UI, encoding="utf-8").read()
    k = {}
    for name in ("LinkWander", "LinkMargin", "LinkHeadAngle", "LinkHeadLength", "LinkMaxSteps", "LinkTaperIn", "LinkTaperOut"):
        k[name] = float(re.search(r"\b" + name + r"\s*=\s*([\d.]+)f?", src).group(1))
    sx, sy = const(rt.UI, "SpacingX"), const(rt.UI, "SpacingY")
    frames_img = Image.open("Content/Research/UI/ResearchNode.png").convert("RGBA")
    node_frames = [frames_img.crop((0, s * 58, 56, s * 58 + 56)) for s in range(3)]
    # the Mechanist tab (ResearchNodes: column, row; row 0 at the bottom) and its icons
    nodes = {
        "Cogpunker": ((0, 3), "Content/Mechanist/Accessories/BrassContainer.png"),
        "Superhot": ((0, 2), "Content/Mechanist/Accessories/PolishedCog.png"),
        "Frontliner": ((-1, 1), "Content/Mechanist/Weapons/CogspringSword.png"),
        "Builder": ((0, 1), "Content/Scrap/Minions/MiceBot.png"),
        "Backliner": ((1, 1), "Content/Mechanist/Weapons/CogLauncher.png"),
        "Loose Wires": ((0, 0), None),
    }
    links = [("Superhot", "Cogpunker"), ("Frontliner", "Superhot"), ("Builder", "Superhot"), ("Backliner", "Superhot"),
             ("Loose Wires", "Frontliner"), ("Loose Wires", "Builder"), ("Loose Wires", "Backliner")]
    W, H = 470, 540
    f, fs = font(15), font(12)

    def panel(title, state, tips):
        img = Image.new("RGBA", (W, H), (18, 16, 30, 255))
        d = ImageDraw.Draw(img)
        import random
        rnd = random.Random(11)
        for _ in range(150):
            shade = rnd.randrange(4)
            col = ((46, 50, 59), (70, 58, 147), (127, 135, 148), (198, 189, 255))[shade]
            x, y, s = rnd.randrange(W), rnd.randrange(H), 4 if shade == 3 else 2
            d.rectangle((x & ~1, y & ~1, (x & ~1) + s - 1, (y & ~1) + s - 1), fill=col)
        pos = {n: (int(W / 2 - 28 + c * sx), int(H - 110 - r * sy)) for n, ((c, r), _) in nodes.items()}
        names = list(nodes)
        for shadow in (True, False):
            for a, b in links:
                lit = state[b] == 2                      # a researched source draws a gold line (ResearchUIState.DrawLink)
                rt.new_link(d, pos[b], pos[a], rt.LINK_LIT if lit else rt.LINK_DIM, names.index(b) * 257 + names.index(a), shadow, k)
        for n, ((c, r), icon) in nodes.items():
            x, y = pos[n]
            img.alpha_composite(node_frames[state[n]], (x, y))
            if icon:
                ic = Image.open(icon).convert("RGBA")
                if ic.width > 44 or ic.height > 44:
                    s = min(44 / ic.width, 44 / ic.height)
                    ic = ic.resize((max(2, int(ic.width * s) // 2 * 2), max(2, int(ic.height * s) // 2 * 2)), Image.NEAREST)
                img.alpha_composite(ic, (x + (56 - ic.width) // 2, y + (56 - ic.height) // 2))
            else:
                label(img, (x + 12, y + 20), "wire", fs, (195, 200, 205))
            label(img, (x + 28 - d.textlength(n, font=fs) / 2, y + 58), n, fs)
        for n, tip in tips.items():
            x, y = pos[n]
            label(img, (max(6, min(W - 6 - d.textlength(tip, font=fs), x + 28 - d.textlength(tip, font=fs) / 2)), y + 74), tip, fs, (236, 122, 88))
        label(img, (12, 10), title, f, (223, 185, 78))
        return img

    before = panel("Before a choice: three paths, each seals the other two",
                   {"Cogpunker": 2, "Superhot": 2, "Frontliner": 1, "Builder": 1, "Backliner": 1, "Loose Wires": 0},
                   {"Builder": "seals Frontliner and Backliner"})
    after = panel("Builder chosen: the other two are sealed",
                  {"Cogpunker": 2, "Superhot": 2, "Frontliner": 0, "Builder": 2, "Backliner": 0, "Loose Wires": 1},
                  {"Frontliner": "Sealed: Builder", "Backliner": "Sealed: Builder"})
    out = Image.new("RGBA", (2 * W + 8, H), (0, 0, 0, 255))
    out.alpha_composite(before, (0, 0))
    out.alpha_composite(after, (W + 8, 0))
    path = OUT + "2026-12-15_research-mechanist-fork.png"
    out.save(path)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="sprite,crossbow,builder,research")
    args = ap.parse_args()
    todo = set(args.only.split(","))
    if "sprite" in todo:
        scene_sprite()
    if "crossbow" in todo:
        scene_crossbow()
    if "builder" in todo:
        scene_builder()
    if "research" in todo:
        scene_research()


if __name__ == "__main__":
    main()
