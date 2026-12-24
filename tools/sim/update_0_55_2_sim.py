"""NOTE (0.70.0): reads Bezorro's sheets as they were until then (git show b4ede66:Content/Bosses/Bezorro/...); his new ones: update_0_70_0_sim.py.
D5 proofs for 0.55.2 (2026-12-17): Bezorro's far pauldron and his forward blade. Run from the repo root:

    python -P tools/sim/update_0_55_2_sim.py [--only gif,png]

Writes to docs/media/:
    2026-12-17_boss-bezorro-pauldron-sword.gif   before (0.55.1) and after side by side, in place, the sequences where the
                                                 pauldron on his sword shoulder used to vanish behind the hilt or jump: the
                                                 marking stance, the marked strokes, the Z charge and cut, the dashes, the
                                                 shield and the final dash, the parry and counter, a flying dodge. Each frame
                                                 comes from Bezorro.BodyFrame's timings (the C# constants, 60 ticks = 1 s).
    2026-12-17_boss-bezorro-pauldron-sword.png   the frames that changed most, before over after, 1x game px (2x art px).

"Before" is rendered from the archived generator art/bosses/bezorro/previous/make_bezorro_art_2026-12-17_v3.py, "after" from
the real sheets (Content/Bosses/Bezorro/*.png and BezorroRigData.cs), both composed as Bezorro.PreDraw does (shell or the
hover frame's lifted shell and wings, middle, glow, near). A simulation: he stays in place (no travel, no slow motion on the
world, no afterimages, no telegraphs), no lighting.
"""
import argparse
import importlib.util
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_37_0_sim as N  # noqa: E402
import update_0_46_0_sim as M  # noqa: E402  (MarkDashFrame, the marking stance, SlowMotion.Speed)
from update_2026_10_27_sim import Gif  # noqa: E402

OUT = "docs/media/2026-12-17_"
FONT = "C:/Windows/Fonts/arialbd.ttf"
B = "Content/Bosses/Bezorro/"
OLD_GEN = "art/bosses/bezorro/previous/make_bezorro_art_2026-12-17_v3.py"
K = M.K
R = N.consts(B + "BezorroRigData.cs")
SRC = open(B + "BezorroRigData.cs", encoding="utf-8").read()
BODY_X = [int(v) for v in re.search(r"BodyX = \{([^}]*)\}", SRC).group(1).split(",")]
BODY_Y = [int(v) for v in re.search(r"BodyY = \{([^}]*)\}", SRC).group(1).split(",")]
CELL, COLS = int(R["Cell"]), int(R["Columns"])
WING_OPACITY = float(K["WingOpacity"])
NAMES = (["idle%d" % i for i in range(6)] + ["walk%d" % i for i in range(8)] + ["hover%d" % i for i in range(4)]
         + ["flydodge0", "flydodge1", "crouch0", "crouch1", "parrysweep", "guard0", "guard1", "windup0", "windup1", "strike0",
            "strike1", "follow", "rising0", "rising1", "dash0", "dash1", "postslash0", "postslash1", "sheathe0", "sheathe1",
            "charge0", "charge1", "stun0", "stun1", "kneel"] + ["dissolve%d" % i for i in range(6)])
LAYERS = (("far", "_Far"), ("wings", "_Wings"), ("shell", "_Shell"), ("mid", ""), ("near", "_Near"), ("glow", "_Glow"))
PANEL_W, PANEL_H, ORIGIN_X, GROUND = 300, 236, 186, 214    # a panel and the boss's origin in it (game px)


class Version:
    """One version's cells (280 x 280 game px each, by layer) and its origin in the cell."""

    def __init__(self, label, cells, origin):
        self.label, self.cells, self.origin = label, cells, origin

    def cell(self, layer, frame):
        return self.cells[layer](frame)


def after_version():
    sheets = {k: N.load(B + "Bezorro" + s + ".png") for k, s in LAYERS}

    def getter(layer):
        cache = {}

        def get(f):
            if f not in cache:
                col, row = f % COLS, f // COLS
                cache[f] = sheets[layer].crop((col * (CELL + 2), row * (CELL + 2), col * (CELL + 2) + CELL, row * (CELL + 2) + CELL))
            return cache[f]
        return get

    return Version("after (0.55.2)", {k: getter(k) for k, _ in LAYERS}, (int(R["OriginX"]), int(R["OriginY"])))


def before_version():
    spec = importlib.util.spec_from_file_location("bezorro_art_v3", OLD_GEN)
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    cells, _, _, _ = gen.build_all_frames()

    def getter(layer):
        cache = {}

        def get(f):
            if f not in cache:
                cache[f] = gen.render_cell(cells[layer][f], gen.CELL, gen.CELL, scale=2)
            return cache[f]
        return get

    return Version("before (0.55.1)", {k: getter(k) for k, _ in LAYERS}, (gen.OX * 2, gen.OY * 2))


def compose(ver, frame, airborne=False, wing_frame=None):
    """Bezorro.PreDraw's order at 1x game px, the origin at (ORIGIN_X, GROUND) of a transparent panel."""
    img = Image.new("RGBA", (PANEL_W, PANEL_H), (0, 0, 0, 0))
    ox, oy = ver.origin
    left, top = ORIGIN_X - ox, GROUND - oy
    if airborne:
        wf = frame if R["Hover"] <= frame < R["Hover"] + R["HoverFrames"] else wing_frame
        dx, dy = BODY_X[frame] - BODY_X[wf], BODY_Y[frame] - BODY_Y[wf]
        N.blit(img, N.scale_rgb(ver.cell("far", wf), 0.88), left + dx, top + dy)
        N.blit(img, N.scale_rgb(ver.cell("wings", wf), 0.88), left + dx, top + dy, WING_OPACITY)
    else:
        N.blit(img, ver.cell("shell", frame), left, top)
    for layer in ("mid", "glow", "near"):
        N.blit(img, ver.cell(layer, frame), left, top)
    return img


# ---------------------------------------------------------------------------------------------------------------------
# Bezorro.BodyFrame, phase by phase (only what these sequences need), from the C# constants
# ---------------------------------------------------------------------------------------------------------------------
def k(name):
    return int(K[name])


def r(name):
    return int(R[name])


def seq_marking():
    """Phase.Marking: his stance on his own clock, slowed with the world (MarkSlowTicks of slow motion)."""
    out, anim = [], 0.0
    total = k("MarkSlowTicks")
    for t in range(total):
        now = M.speed(t, total, M.SM["ZoneSpeed"])
        anim = 0.0 if t == 1 else anim + now
        out.append((M.marking_frame(t, anim), False, None))
    return out


def seq_strokes(strokes=4):
    end = k("MarkDashWindup") + (strokes - 1) * k("MarkDashEvery") + k("MarkDashTicks") + k("MarkHold") + k("MarkSheathe")
    return [(M.mark_dash_frame(t, strokes), False, None) for t in range(end)]


def seq_z():
    out = [(r("Crouch") + t // 6 % 2, False, None) for t in range(k("ZChargeTicks"))]
    for t in range(k("ZHoldTicks") + k("ZSheatheTicks")):
        if t < 6:
            f = r("PostSlash")
        elif t < k("ZHoldTicks"):
            f = r("PostSlash") + 1
        else:
            f = r("Sheathe") if t < k("ZHoldTicks") + k("ZSheatheTicks") // 2 else r("Sheathe") + 1
        out.append((f, False, None))
    return out + idle(12)


def seq_dashes(count=1):
    out = []
    for step in range(count):
        windup = k("DashFirstWindup") if step == 0 else k("DashWindup")
        for t in range(windup + k("DashTicks") + k("DashRecover")):
            if t < windup:
                f = r("Windup") if t < windup - 6 else r("Windup") + 1
            elif t < windup + 4:
                f = r("Dash")
            elif t < windup + k("DashTicks"):
                f = r("Dash") + 1
            elif t < windup + k("DashTicks") + 4:
                f = r("Strike")
            else:
                f = r("Strike") + 1 if t < windup + k("DashTicks") + 8 else r("Follow")
            out.append((f, False, None))
    return out


def seq_final(charge=20):
    out = []
    for t in range(k("ShieldDraw") + charge):
        if t < k("ShieldDraw") // 2:
            f = r("Windup") + 1
        else:
            f = r("Charge") if t < k("ShieldDraw") else r("Charge") + t // 10 % 2
        out.append((f, False, None))
    pt, fd, fh, fs = k("PathTelegraph"), k("FinalDashTicks"), k("FinalHold"), k("FinalSheathe")
    for t in range(pt + fd + fh + fs):
        if t < pt:
            f = r("Charge") + 1
        elif t < pt + 3:
            f = r("Dash")
        elif t < pt + fd:
            f = r("Dash") + 1
        elif t < pt + fd + 7:
            f = r("PostSlash")
        elif t < pt + fd + fh:
            f = r("PostSlash") + 1
        else:
            f = r("Sheathe") if t < pt + fd + fh + fs // 2 else r("Sheathe") + 1
        out.append((f, False, None))
    return out


def seq_parry(guard=28):
    out = []
    for t in range(k("ParryRaise") + guard):
        if t < 4:
            f = r("Windup") + 1
        elif t < k("ParryRaise"):
            f = r("ParrySweep")
        else:
            f = r("Guard") + t // 7 % 2
        out.append((f, False, None))
    cw, cr = k("CounterWindup"), k("CounterRecover")
    for t in range(cw + cr):
        if t < cw:
            f = r("Windup") if t < cw // 2 else r("Windup") + 1
        elif t < cw + 5:
            f = r("Strike")
        elif t < cw + 10:
            f = r("Strike") + 1
        elif t < cw + cr - 8:
            f = r("Follow")
        else:
            f = r("Sheathe") if t < cw + cr - 4 else r("Sheathe") + 1
        out.append((f, False, None))
    return out + idle(10)


def seq_dodge():
    out = idle(10)
    for t in range(k("DodgeTicks")):
        ticks = k("DodgeTicks") - t                           # dodgeTicks counts down
        out.append((r("FlyDodge") + ticks // 5 % 2, True, r("Hover") + t % r("HoverFrames")))
    for t in range(18):
        out.append((r("Hover") + t // k("WingFlapTicks") % r("HoverFrames"), True, None))
    return out + idle(8)


def idle(n, start=0):
    return [(r("Idle") + (start + t) // 8 % r("IdleFrames"), False, None) for t in range(n)]


SEQUENCES = (
    ("Marking: the draw stance, slowed with the world", seq_marking),
    ("Marked strokes: cut, re-sheathe, coil, cut", seq_strokes),
    ("Z charge (crouch), the blink cut, the sheathe", seq_z),
    ("Dash: coil, thrust (the longer blade), upswing", seq_dashes),
    ("Shield charge, final dash, blink-cut hold", seq_final),
    ("Parry guard, counter slash, sheathe", seq_parry),
    ("A flying dodge", seq_dodge),
)


def backdrop():
    img = Image.new("RGBA", (PANEL_W, PANEL_H), (44, 40, 58, 255))
    d = ImageDraw.Draw(img)
    for y in range(PANEL_H):
        v = int(38 + 18 * y / PANEL_H)
        d.line([0, y, PANEL_W, y], fill=(v, v - 4, v + 14, 255))
    d.rectangle([0, GROUND, PANEL_W, PANEL_H], fill=(62, 54, 74, 255))
    d.line([0, GROUND, PANEL_W, GROUND], fill=(104, 96, 128, 255), width=2)
    return img


def gif_proof(out, before, after):
    gif = Gif(FONT)
    bg = backdrop()
    margin, top_bar = 8, 30
    width = margin * 3 + PANEL_W * 2
    height = top_bar + PANEL_H + 26
    for title, make in SEQUENCES:
        frames = make()
        for i in range(0, len(frames), M.TPF):
            f, airborne, wing = frames[i]
            img = Image.new("RGBA", (width, height), (24, 22, 32, 255))
            gif.text(img, (margin, 6), title, big=True)
            for col, ver in enumerate((before, after)):
                x = margin + col * (PANEL_W + margin)
                panel = bg.copy()
                panel.alpha_composite(compose(ver, f, airborne, wing if wing is not None else r("Hover") + i // 2 % r("HoverFrames")))
                img.alpha_composite(panel, (x, top_bar))
                gif.text(img, (x + 6, top_bar + PANEL_H + 4), ver.label + "   " + NAMES[f],
                         fill=(255, 214, 140) if col == 0 else (170, 240, 190))
            gif.push(img)
    gif.save(out)


def png_proof(out, before, after):
    frames = [r("Idle") + 1, r("FlyDodge") + 1, r("Crouch") + 1, r("Windup") + 1, r("Strike"), r("Follow"),
              r("Sheathe"), r("Sheathe") + 1, r("Dash"), r("PostSlash") + 1, r("Charge") + 1, r("Stun") + 1]
    close = [r("Crouch") + 1, r("FlyDodge") + 1, r("Sheathe") + 1, r("Windup") + 1, r("Strike"), r("Charge") + 1]
    gif = Gif(FONT)
    crop = (14, 30, PANEL_W - 30, GROUND + 6)           # the boss and his forward blade
    zoom = (ORIGIN_X - 70, GROUND - 130, ORIGIN_X - 4, GROUND - 60)   # his sword shoulder, shown 3x
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    zw, zh = (zoom[2] - zoom[0]) * 3, (zoom[3] - zoom[1]) * 3
    per_row = 6
    label_h = 18
    blocks = (len(frames) + per_row - 1) // per_row
    height = blocks * 2 * (ch + label_h) + blocks * 10 + 40 + 2 * (zh + label_h) + 34
    img = Image.new("RGBA", (per_row * (cw + 6) + 6, height), (24, 22, 32, 255))
    gif.text(img, (8, 8), "Bezorro 0.55.2: the far pauldron in one place and never covered; the thrust and blink-cut hold "
                          "with a 40 art px blade (was 29). 1x game px; top row of each pair before, bottom row after.")
    y = 36
    bg = backdrop()
    for b in range(blocks):
        for row, ver in enumerate((before, after)):
            for c, f in enumerate(frames[b * per_row:(b + 1) * per_row]):
                x = 6 + c * (cw + 6)
                panel = bg.copy()
                panel.alpha_composite(compose(ver, f, f in (r("FlyDodge"), r("FlyDodge") + 1), r("Hover")))
                img.alpha_composite(panel.crop(crop), (x, y + label_h))
                gif.text(img, (x + 2, y + 1), ("before " if row == 0 else "after ") + NAMES[f],
                         fill=(255, 214, 140) if row == 0 else (170, 240, 190))
            y += ch + label_h
        y += 10
    gif.text(img, (8, y + 4), "The sword shoulder, 3x: the teal pauldron with its gold rivet, left of the chest.")
    y += 28
    for row, ver in enumerate((before, after)):
        for c, f in enumerate(close):
            x = 6 + c * (cw + 6)
            panel = bg.copy()
            panel.alpha_composite(compose(ver, f, f in (r("FlyDodge"), r("FlyDodge") + 1), r("Hover")))
            img.alpha_composite(panel.crop(zoom).resize((zw, zh), Image.NEAREST), (x, y + label_h))
            gif.text(img, (x + 2, y + 1), ("before " if row == 0 else "after ") + NAMES[f],
                     fill=(255, 214, 140) if row == 0 else (170, 240, 190))
        y += zh + label_h
    img.convert("RGB").save(out)
    print("%s: %dx%d" % (out, img.width, img.height))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    args = ap.parse_args()
    only = set(args.only.split(",")) if args.only else {"gif", "png"}
    before, after = before_version(), after_version()
    if "gif" in only:
        gif_proof(OUT + "boss-bezorro-pauldron-sword.gif", before, after)
    if "png" in only:
        png_proof(OUT + "boss-bezorro-pauldron-sword.png", before, after)


if __name__ == "__main__":
    main()
