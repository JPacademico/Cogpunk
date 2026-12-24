"""D5 proofs for 0.61.0 (2026-12-21): the Broker (the werewolf townsperson and his investment window) and the Hidden Grotto's
stone asking for a Truffle Worm. Offline, from the real sheets and the C# constants (parsed from the sources). Run from the repo
root:

    fxtest.exe xnb "<Terraria>/Content" Images/<name> DIR/<name>.png      # vanilla's textures, through the FNA harness (see the
                                                                          # cogpunk memory): Inventory_Back13, Inventory_Back,
                                                                          # Item_71..74, Projectile_160, NPC_1
    python -P tools/sim/update_0_61_0_sim.py --vanilla DIR [--only gif,png,grotto,chats]

Writes to docs/media/:
    2026-12-21_town-broker.gif     the Broker in a house: he walks in (vanilla's town walk: the frame counter gains |vx| x 2 + 1 a
                                   tick and turns a frame past 6, frames 2-15), stands, blinks and talks, then throws gold coins
                                   at a slime (vanilla's throw, decompiled NPC.VanillaFindFrame ai[0] 10: standing for 10 ticks,
                                   then frames 21-24 for 6 each; the Coin Gun's shot, 10 px an update, two updates a tick); then
                                   his shimmered look walks out
    2026-12-21_town-broker.png     every frame of both looks over dark and light, the map heads, the gores, a mock of his window
                                   in vanilla's panel (Utils.DrawInvBG: Inventory_Back13 nine-sliced, tinted) with a fund's
                                   numbers worked out as BrokerPlayer does, and three funds over 30 in-game days
    2026-12-21_secrets-grotto-truffle-worm.png   the Hidden Grotto stone's inscription before (a happy one: a pet) and after
                                   (one worm: a Truffle Worm), as runes and translated
    2026-12-21_town-emote-chats.gif  0.61.1: four townsfolk talks at once on vanilla's timeline (decompiled NPC.FindFrame: the
                                   partner's bubble at tick 70 for 90, the starter's at 216 for 70 and at 320 for 100) with
                                   vanilla's bubble placement and flip (EmoteBubble.GetPosition/Draw), one possible pick each
                                   from Content/Town/TownChats.cs: the Arms Dealer and the Broker (fear; a silver bullet; a
                                   laugh), the Broker and the Tax Collector (gold; stonks, kept rising by its mirrored frames;
                                   love), the Last Ghedalari and the Witch Doctor (love; love; her face), the Merchant and the
                                   Broker under a full moon (the moon; his face; fear). Also needs NPC_17, NPC_19, NPC_228,
                                   NPC_441 and Extra_48 from the harness.
A simulation: no lighting, no tiles but a floor, a flat wall; the window's text in Arial, not Terraria's font.
"""
import argparse
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_37_0_sim as N  # noqa: E402

T = "Content/Town/"
OUT = "docs/media/2026-12-21_"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF = 3
FW, FH = 40, 56
SCALE = 2


def consts(path):
    """The C# constants (N.consts reads int, float and double; the fund's sums are longs)."""
    out = N.consts(path)
    for name, value in re.findall(r"const long (\w+) = (\d+)L?;", open(path, encoding="utf-8").read()):
        out.setdefault(name, float(value))
    return out


def green(im):
    """Vanilla tints the grey slime texture by the NPC's colour at draw time: the Green Slime's (0, 220, 40)."""
    r, g, b, a = im.split()
    return Image.merge("RGBA", (r.point(lambda v: 0), g.point(lambda v: int(v * 220 / 255)), b.point(lambda v: int(v * 40 / 255)), a))


def whiten(im, k):
    """A sprite flashed towards white by k (a hit's flash)."""
    r, g, b, a = im.split()
    f = lambda v: int(v + (255 - v) * k)  # noqa: E731
    return Image.merge("RGBA", (r.point(f), g.point(f), b.point(f), a))


BROKER = consts(T + "Broker.cs")
FUND = consts(T + "BrokerFund.cs")
UI = consts(T + "BrokerUI.cs")
PLATINUM, GOLD, SILVER = 1000000, 10000, 100


def frames_of(path):
    im = N.load(path)
    return [im.crop((0, k * FH, FW, k * FH + FH)) for k in range(im.height // FH)]


def save_gif(frames, path):
    pal = [f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(frames), len(frames) * TPF / 60, os.path.getsize(path) / 1e6))


def text(img, xy, s, font, fill=(238, 241, 243)):
    d = ImageDraw.Draw(img)
    for ox, oy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        d.text((xy[0] + ox, xy[1] + oy), s, fill=(21, 22, 28), font=font)
    d.text(xy, s, fill=fill, font=font)


# ---------------------------------------------------------------------------------------------------------------------
# the house scene
# ---------------------------------------------------------------------------------------------------------------------
SW, SH, FLOOR = 360, 150, 128


def room():
    img = Image.new("RGBA", (SW, SH), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, FLOOR, 16):                              # a planked wall
        for x in range(0 if (y // 16) % 2 == 0 else -8, SW, 16):
            d.rectangle([x, y, x + 15, y + 15], fill=(92, 62, 40), outline=(70, 46, 30))
    for x in range(0, SW, 16):                                 # the floor
        d.rectangle([x, FLOOR, x + 15, FLOOR + 15], fill=(124, 86, 54), outline=(96, 64, 40))
        d.rectangle([x, FLOOR + 16, x + 15, SH], fill=(96, 64, 40))
    return img


class Walker:
    """A town NPC on vanilla's frame rule for its walk and throw."""

    def __init__(self, sheet, x, face):
        self.sheet, self.x, self.face = sheet, float(x), face
        self.counter, self.frame = 0.0, 0

    def walk(self, vx):
        self.x += vx
        self.face = -1 if vx < 0 else 1
        self.counter += abs(vx) * 2 + 1
        if self.counter > 6:
            self.counter = 0
            self.frame = self.frame + 1 if 2 <= self.frame < 15 else 2

    def stand(self, frame=0):
        self.counter, self.frame = 0.0, frame

    def draw(self, img, tint=None):
        im = self.sheet[self.frame]
        if self.face > 0:                                     # the art faces left
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        N.blit(img, im, int(self.x) - FW // 2, FLOOR - FH + 6)   # the soles on row 50 of the frame


def throw_frame(t):
    """Vanilla's throw (NPC.VanillaFindFrame, ai[0] 10): standing for 10 ticks, then the four attack frames for 6 ticks each."""
    if t < 10:
        return 0
    k = (t - 10) // 6
    return 21 + k if k < 4 else 0


def scene_gif(v, out):
    font = ImageFont.truetype(FONT, 9)
    normal, shimmer = frames_of(T + "Broker.png"), frames_of(T + "Broker_Shimmer.png")
    coin = v["Projectile_160"]
    slime_sheet = v["NPC_1"]
    slime_frames = [green(slime_sheet.crop((0, k * 26, 32, k * 26 + 24))) for k in range(2)]   # the Green Slime's colour
    bg = room()
    frames = []
    caption = ""
    b = Walker(normal, 330, -1)
    slime = None
    coins = []

    def push(tick):
        img = bg.copy()
        if slime is not None:
            sx, flash = slime["x"], slime["flash"]
            im = slime_frames[(tick // 10) % 2]
            if flash > 0:
                im = whiten(im, 0.6)
            N.blit(img, im, int(sx) - 16, FLOOR - 24)
        b.draw(img)
        for c in coins:
            N.blit(img, coin.rotate(-90 if c["vx"] < 0 else 90, expand=True), int(c["x"]) - 8, int(c["y"]) - 3)
        big = img.resize((SW * SCALE, SH * SCALE), Image.NEAREST)
        text(big, (10, 8), "The Broker (Werewolf of Wallstreet)", ImageFont.truetype(FONT, 16))
        text(big, (10, 30), caption, ImageFont.truetype(FONT, 12))
        if tick % TPF == 0:
            frames.append(big)

    tick = 0
    caption = "he walks in (vanilla's town walk: frames 2-15)"
    for _ in range(120):
        b.walk(-1.0)
        push(tick)
        tick += 1
    caption = "stands, blinks, talks"
    for t in range(80):
        b.stand(20 if 20 <= t < 26 else 19 if 40 <= t < 80 and (t // 8) % 2 == 0 else 0)
        push(tick)
        tick += 1
    caption = "a slime comes near: he throws gold coins (the Coin Gun's shot, %d damage)" % 20
    slime = {"x": -20.0, "flash": 0, "hp": 2}
    for throw in range(2):
        for t in range(34):
            slime["x"] = min(110.0, slime["x"] + 1.2)
            slime["flash"] = max(0, slime["flash"] - 1)
            b.face = -1
            b.stand(throw_frame(t))
            if t == 22:
                coins.append({"x": b.x - 10, "y": FLOOR - 34.0, "vx": -20.0})
            for c in coins:
                c["x"] += c["vx"]
                if slime is not None and abs(c["x"] - slime["x"]) < 16:
                    c["dead"] = True
                    slime["flash"] = 8
                    slime["hp"] -= 1
            coins = [c for c in coins if not c.get("dead") and -20 < c["x"] < SW + 20]
            push(tick)
            tick += 1
    caption = "the slime is gone; his shimmered look (a white wolf in a navy suit) walks out"
    slime = None
    b = Walker(shimmer, b.x, 1)
    for _ in range(110):
        b.walk(1.0)
        push(tick)
        tick += 1
    save_gif(frames, out)


# ---------------------------------------------------------------------------------------------------------------------
# the sheet: frames, heads, gores, the window mock, three funds
# ---------------------------------------------------------------------------------------------------------------------
def nine_slice(src, w, h, tint):
    """Utils.DrawInvBG: Inventory_Back13's 10 px corners, edges and middle stretched, tinted (premultiplied: the colour and its
    alpha 0.785 multiply the texture)."""
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sw, sh = src.size
    cuts_x = ((0, 10, 0, 10), (10, sw - 10, 10, w - 10), (sw - 10, sw, w - 10, w))
    cuts_y = ((0, 10, 0, 10), (10, sh - 10, 10, h - 10), (sh - 10, sh, h - 10, h))
    for (sx0, sx1, dx0, dx1) in cuts_x:
        for (sy0, sy1, dy0, dy1) in cuts_y:
            piece = src.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.NEAREST)
            out.paste(piece, (dx0, dy0))
    r, g, b, a = out.split()
    k = 0.785
    out = Image.merge("RGBA", (r.point(lambda v: int(v * tint[0] / 255)), g.point(lambda v: int(v * tint[1] / 255)),
                               b.point(lambda v: int(v * tint[2] / 255)), a.point(lambda v: int(v * k))))
    return out


def split(copper):
    p = copper // PLATINUM
    copper -= p * PLATINUM
    g = copper // GOLD
    copper -= g * GOLD
    s = copper // SILVER
    return [copper - s * SILVER, s, g, p]


def money(img, xy, copper, icons, font):
    """BrokerBank.CoinText as the game draws it: each coin's icon with its count (item tags)."""
    x, y = xy
    parts = split(copper)
    if copper <= 0:
        parts = [0, 0, 0, 0]
    shown = False
    for d in (3, 2, 1, 0):
        if parts[d] > 0 or (d == 0 and not shown):
            N.blit(img, icons[d], x, y + 1)
            x += icons[d].width + 1
            text(img, (x, y), str(parts[d]), font)
            x += int(font.getlength(str(parts[d]))) + 6
            shown = True
    return x


def window_mock(v, invested, progress):
    """BrokerUISystem.Draw, laid out as the code lays it out (UI px), for a fund of `invested` copper `progress` ticks into its
    three days."""
    w, h = int(UI["Width"]), int(UI["Height"])
    font = ImageFont.truetype(FONT, 14)
    small = ImageFont.truetype(FONT, 12)
    img = Image.new("RGBA", (w + 20, h + 20), (34, 40, 58, 255))
    panel = nine_slice(v["Inventory_Back13"], w, h, (63, 65, 151))
    img.alpha_composite(panel, (10, 10))
    icons = [v["Item_71"], v["Item_72"], v["Item_73"], v["Item_74"]]
    ox, oy = 10, 10
    text(img, (ox + 12, oy + 8), "Broker's fund", font, (223, 185, 78))
    x = ox + 12
    text(img, (x, oy + 34), "Invested:", small)
    money(img, (x + 62, oy + 34), invested, icons, small)
    dividend = invested // int(FUND["DividendDivisor"])
    text(img, (x, oy + 58), "Pays", small)
    x2 = money(img, (x + 32, oy + 58), dividend, icons, small)
    text(img, (x2, oy + 58), "(10%) every 3 days", small)
    hours = -(-(FUND["PayoutTicks"] - progress) // 3600)
    text(img, (x, oy + 82), "Next payment in %dd %dh" % (hours // 24, hours % 24), small, (190, 200, 215))
    slot = v["Inventory_Back"]
    sx, sy = ox + w - int(UI["SlotSize"]) - 14, oy + 14
    img.alpha_composite(slot, (sx, sy))
    ghost = icons[2].copy()
    ghost.putalpha(ghost.getchannel("A").point(lambda a: int(a * 0.35)))
    big = ghost.resize((ghost.width * 2, ghost.height * 2), Image.NEAREST)
    img.alpha_composite(big, (sx + 26 - big.width // 2, sy + 26 - big.height // 2))
    button = nine_slice(v["Inventory_Back13"], 106, 26, (73, 80, 160))
    bx, by = ox + w - 120, oy + 88
    img.alpha_composite(button, (bx, by))
    text(img, (bx + 26, by + 6), "Withdraw", small, (220, 220, 230))
    return img


def fund_curve(deposit, days):
    """BrokerPlayer over `days` in-game days: a dividend every 3, into the piggy bank (the fund itself stays)."""
    bank, out = 0, []
    progress = 0.0
    for day in range(days + 1):
        out.append(bank)
        progress += FUND["DayTicks"]
        while progress >= FUND["PayoutTicks"]:
            progress -= FUND["PayoutTicks"]
            bank += deposit // int(FUND["DividendDivisor"])
    return out


def sheet_png(v, out):
    font = ImageFont.truetype(FONT, 13)
    small = ImageFont.truetype(FONT, 11)
    normal, shimmer = frames_of(T + "Broker.png"), frames_of(T + "Broker_Shimmer.png")
    cols = 25
    z = 2
    width = cols * (FW * z + 4) + 8
    img = Image.new("RGBA", (width, 1100), (24, 22, 32, 255))
    text(img, (8, 6), "The Broker: 25 frames (0 stand, 1 air, 2-15 walk, 16-17 gestures, 18 sit, 19 talk, 20 blink, 21-24 throw),"
                      " his look and his shimmered look, over dark and light; 2x", font)
    y = 28
    for sheet_ in (normal, shimmer):
        for bg in ((40, 42, 56), (150, 180, 210)):
            for k, fr in enumerate(sheet_):
                cell = Image.new("RGBA", fr.size, bg + (255,))
                cell.alpha_composite(fr)
                img.alpha_composite(cell.resize((FW * z, FH * z), Image.NEAREST), (8 + k * (FW * z + 4), y))
                if bg[0] < 100:
                    text(img, (10 + k * (FW * z + 4), y), str(k), small, (255, 220, 120))
            y += FH * z + 4
    y += 6
    text(img, (8, y), "Map heads, the research node's icon (Werewolf of Wallstreet), the gores; 4x", font)
    y += 22
    x = 8
    for name in ("Broker_Head", "Broker_Shimmer_Head", "Gores/Broker_GoreHead", "Gores/Broker_GoreArm", "Gores/Broker_GoreLeg"):
        im = N.load(T + name + ".png")
        cell = Image.new("RGBA", im.size, (40, 42, 56, 255))
        cell.alpha_composite(im)
        img.alpha_composite(cell.resize((im.width * 2, im.height * 2), Image.NEAREST), (x, y))
        x += im.width * 2 + 16
    y += 80
    text(img, (8, y), "His window (a mock, in vanilla's panel): 10 platinum invested, 1 day 19 hours into its 3 days", font)
    mock = window_mock(v, 10 * PLATINUM, FUND["DayTicks"] + 19 * 3600)
    img.alpha_composite(mock.resize((mock.width * 2, mock.height * 2), Image.NEAREST), (8, y + 22))
    gx = 8 + mock.width * 2 + 30
    text(img, (gx, y), "In the piggy bank over 30 in-game days (12 real hours), the fund itself kept:", font)
    yy = y + 26
    for deposit in (50 * GOLD, 10 * PLATINUM, 50 * PLATINUM):
        curve = fund_curve(deposit, 30)
        withdraw = deposit - deposit // int(FUND["WithdrawFeeDivisor"])
        p, g = split(curve[-1])[3], split(curve[-1])[2]
        text(img, (gx, yy), "%s invested: +%d platinum %d gold by day 30; withdrawing returns %s" % (
            "50 gold" if deposit == 50 * GOLD else "%d platinum" % (deposit // PLATINUM), p, g,
            ("%d gold" % (withdraw // GOLD)) if withdraw < PLATINUM else ("%d platinum" % (withdraw // PLATINUM))), small)
        yy += 22
    img = img.crop((0, 0, width, y + 22 + mock.height * 2 + 10))
    img.save(out)
    print("%s: %dx%d" % (out, img.width, img.height))


def grotto_png(out):
    src = open("Content/Secrets/GhedalariScript.cs", encoding="utf-8").read()
    words = re.search(r"enum Word : byte \{([^}]*)\}", src).group(1).replace(" ", "").split(",")
    glyphs = N.load("Content/Secrets/GhedalariGlyphs.png")
    sx, sy, cw, ch = 20, 24, 18, 22

    def word(w, row):
        k = words.index(w)
        return glyphs.crop((k * sx, row * sy, k * sx + cw, row * sy + ch))
    font = ImageFont.truetype(FONT, 13)
    img = Image.new("RGBA", (560, 250), (14, 20, 46, 255))
    text(img, (10, 8), "The Hidden Grotto's Fundamental Stone: its inscription, as runes and translated (3x)", font)
    rows = (("before (0.28.0): a happy one (a pet) to the stone", ("Happy", "One", "Arrow", "Stone")),
            ("now (0.61.0): one worm (a Truffle Worm) to the stone", ("One", "Worm", "Arrow", "Stone")))
    y = 34
    for label, line in rows:
        text(img, (10, y), label, font, (223, 185, 78))
        for r in range(2):
            for k, w in enumerate(line):
                g = word(w, r)
                img.alpha_composite(g.resize((cw * 3, ch * 3), Image.NEAREST), (10 + r * 270 + k * (cw * 3 + 4), y + 20))
        y += 20 + ch * 3 + 22
    img.save(out)
    print("%s: %dx%d" % (out, img.width, img.height))


# ---------------------------------------------------------------------------------------------------------------------
# 0.61.1: the emote chats
# ---------------------------------------------------------------------------------------------------------------------
# decompiled NPC.FindFrame, two townsfolk talking (ai[0] 3, the one who started it, and 4): frameCounter runs to 420; the
# starter's frame code makes the bubbles (on the server): the partner's at 70 for 90 ticks, the starter's at 216 for 70 and
# at 320 for 100. Each is a fresh EmoteBubble.NewBubbleNPC, so a fresh pick from PickNPCEmote (and TownChats).
TALK_TICKS = 420
TALK_BUBBLES = ((70, 90, 1), (216, 70, 0), (320, 100, 0))       # (start, ticks, speaker: 0 the starter, 1 the partner)
POP_TICKS = 6                                                   # EmoteBubble.Draw: the small bubble, no emote, at each end
FRAME_TICKS = 8                                                 # EmoteBubble.frameSpeed
UNFLIPPED = (87, 89)                                            # vanilla spares the "?" and "z" emotes the flip (+4 px)
HIT_W, HIT_H = 18, 40                                           # a town NPC's hitbox
PW, PH, PFLOOR, HEAD = 180, 112, 96, 16                         # a panel, its floor, the header band
EMOTE_IDS = {"EmotionLove": 0, "EmoteLaugh": 15, "EmoteFear": 16, "ItemGoldpile": 85, "TownWitchDoctor": 119}


def vanilla_emote(sheet, e, frame):
    """Vanilla's emote e (Extra_48: Frame(8, 39, e * 2 % 8 + frame, 1 + e / 4), 34 x 28 cells)."""
    c, r = e * 2 % 8 + frame, 1 + e // 4
    return sheet.crop((c * 34, r * 28, c * 34 + 34, r * 28 + 28))


def mod_emote(name, frame, flipped):
    """A Cogpunk emote as its GetFrame picks it: Frame(2, 1, frame), or StonksEmote's mirrored pair when vanilla flips."""
    im = N.load(T + name + ".png")                                  # exported at 2x already
    k = frame + (2 if flipped and im.width >= 4 * 34 else 0)
    return im.crop((k * 34, 0, k * 34 + 34, 28))


def npc_frame(path, frames=25):
    im = N.load(path)
    h = im.height // frames
    return im.crop((0, 0, im.width, h))


def draw_bubble(img, sheet, top, direction, emote, age, life):
    """EmoteBubble.Draw for an NPC anchor: at (Top.X - direction * width * 0.75, Top.Y + 2), floored, origin the frame's
    bottom middle, flipped (bubble and emote) when direction != -1; the first and last POP_TICKS the small bubble alone."""
    px, py = int((top[0] - direction * HIT_W * 0.75) // 1), top[1] + 2
    flip = direction != -1
    left = life - age
    pop = left < POP_TICKS or age < POP_TICKS
    bub = sheet.crop((0, 0, 34, 28)) if pop else sheet.crop((34, 0, 68, 28))
    N.blit(img, bub.transpose(Image.FLIP_LEFT_RIGHT) if flip else bub, px - 17, py - 28)
    if pop:
        return
    frame = (age // FRAME_TICKS) % 2
    kind, e = emote
    x = px
    if kind == "v":
        cell = vanilla_emote(sheet, e, frame)
        eflip = flip and e not in UNFLIPPED
        if flip and e in UNFLIPPED:
            x += 4
    else:
        cell = mod_emote(e, frame, flip)
        eflip = flip
    N.blit(img, cell.transpose(Image.FLIP_LEFT_RIGHT) if eflip else cell, x - 17, py - 28)


def scene_chats(v, out):
    """Four talks at once, each on vanilla's timeline, the bubbles one possible pick each from TownChats' lists (vanilla adds
    its own topics to every list: faces of the townsfolk around, the biome, the weather...)."""
    font = ImageFont.truetype(FONT, 15)
    small = ImageFont.truetype(FONT, 12)
    sheet = v["Extra_48"]
    broker, ghedalari = npc_frame(T + "Broker.png"), npc_frame(T + "Friendobo.png")
    arms, tax, witch, merchant = v["NPC_19"].crop((0, 0, 40, 56)), v["NPC_441"].crop((0, 0, 42, 56)), \
        v["NPC_228"].crop((0, 0, 50, 56)), v["NPC_17"].crop((0, 0, 40, 56))
    E = EMOTE_IDS
    talks = (   # (title, starter, partner, (partner's pick, starter's first, starter's second), night)
        ("Arms Dealer + Broker", arms, broker, (("v", E["EmoteFear"]), ("m", "SilverBulletEmote"), ("v", E["EmoteLaugh"])), False),
        ("Broker + Tax Collector", broker, tax, (("v", E["ItemGoldpile"]), ("m", "StonksEmote"), ("v", E["EmotionLove"])), False),
        ("Last Ghedalari + Witch Doctor", ghedalari, witch,
         (("v", E["EmotionLove"]), ("v", E["EmotionLove"]), ("v", E["TownWitchDoctor"])), False),
        ("Merchant + Broker, full moon", merchant, broker, (("m", "FullMoonEmote"), ("m", "BrokerEmote"), ("v", E["EmoteFear"])), True),
    )
    panels = []
    for title, starter, partner, picks, night in talks:
        bg = Image.new("RGBA", (PW, PH), (0, 0, 0, 255))
        d = ImageDraw.Draw(bg)
        for y in range(0, PFLOOR, 16):
            for x in range(0 if (y // 16) % 2 == 0 else -8, PW, 16):
                d.rectangle([x, y, x + 15, y + 15], fill=(92, 62, 40), outline=(70, 46, 30))
        for x in range(0, PW, 16):
            d.rectangle([x, PFLOOR, x + 15, PFLOOR + 15], fill=(124, 86, 54), outline=(96, 64, 40))
        if night:
            r, g, b, a = bg.split()
            bg = Image.merge("RGBA", (r.point(lambda q: q // 3), g.point(lambda q: q // 3), b.point(lambda q: int(q / 2.2)), a))
        panels.append((title, bg, starter, partner, picks))
    centres = (72, 112)                                             # the starter faces right, the partner left, 2.5 tiles apart
    frames = []
    for t in range(0, TALK_TICKS, TPF):
        canvas = Image.new("RGBA", (PW * 2, HEAD + PH * 2), (24, 26, 34, 255))
        for k, (title, bg, starter, partner, picks) in enumerate(panels):
            img = bg.copy()
            tops = []
            for who, (spr, cx, direction) in enumerate(((starter, centres[0], 1), (partner, centres[1], -1))):
                bb = spr.getbbox()
                im = spr.transpose(Image.FLIP_LEFT_RIGHT) if direction == 1 else spr
                N.blit(img, im, cx - im.width // 2, PFLOOR - bb[3])     # feet on the floor
                tops.append((cx, PFLOOR - HIT_H))
            for (start, life, who), pick in zip(TALK_BUBBLES, (picks[0], picks[1], picks[2])):
                if start <= t < start + life:
                    draw_bubble(img, sheet, tops[who], 1 if who == 0 else -1, pick, t - start, life)
            canvas.alpha_composite(img, ((k % 2) * PW, HEAD + (k // 2) * PH))
        big = canvas.resize((canvas.width * SCALE, canvas.height * SCALE), Image.NEAREST)
        text(big, (8, 6), "Townsfolk chats (0.61.1): tick %d of a talk" % t, font)
        for k, (title, *_rest) in enumerate(panels):
            text(big, ((k % 2) * PW * SCALE + 8, (HEAD + (k // 2) * PH) * SCALE + 6), title, small)
        frames.append(big)
    save_gif(frames, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--only", default="gif,png,grotto,chats")
    a = ap.parse_args()
    names = ("Inventory_Back13", "Inventory_Back", "Item_71", "Item_72", "Item_73", "Item_74", "Projectile_160", "NPC_1", "NPC_17", "NPC_19",
             "NPC_228", "NPC_441", "Extra_48")
    v = {n: N.load(os.path.join(a.vanilla, n + ".png")) for n in names if os.path.exists(os.path.join(a.vanilla, n + ".png"))}
    only = a.only.split(",")
    if "gif" in only:
        scene_gif(v, OUT + "town-broker.gif")
    if "png" in only:
        sheet_png(v, OUT + "town-broker.png")
    if "grotto" in only:
        grotto_png(OUT + "secrets-grotto-truffle-worm.png")
    if "chats" in only:
        scene_chats(v, OUT + "town-emote-chats.gif")


if __name__ == "__main__":
    main()
