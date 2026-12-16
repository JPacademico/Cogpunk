"""D5 visual proofs for 0.49.1: Hardmode Cog Cultist enemy — smooth 8-frame walk & translucent spinning worship cog (2026-12-16).
Run from the repo root:

    python -P tools/sim/update_0_49_0_sim.py [--extract-dir DIR]

Writes to docs/media/:
    2026-12-16_npc-cog-cultist.png    All 22 multiplane frames (Idle 4, Worship 8, Walk 8, Air 2) from the real
                                      exported sheets at 2x over dark and light backgrounds, plus hitbox overlay,
                                      translucent ritual cog preview, banner, and death gores.
    2026-12-16_npc-cog-cultist.gif    Animated offline simulation matching CogCultist.cs:
                                        - A worshipping pair sharing one translucent slowly spinning cog in mid-air
                                        - A lone worshipping cultist projecting its translucent spinning cog ahead/above
                                        - An alerted cultist striding smoothly at 1.35 px/tick (8 frames, WalkStep = 5)
                                          and stepping/jumping across a raised dais.
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import Gif  # noqa: E402

FONT = "C:/Windows/Fonts/arialbd.ttf"
PNG_OUT = "docs/media/2026-12-16_npc-cog-cultist.png"
GIF_OUT = "docs/media/2026-12-16_npc-cog-cultist.gif"
BASE = "Content/CogCultists/NPCs/CogCultist"
RIG_PATH = "Content/CogCultists/NPCs/CogCultistRigData.cs"


def parse_consts(path):
    txt = open(path, encoding="utf-8").read()
    return {k: int(v) for k, v in re.findall(r"(\w+)\s*=\s*(-?\d+)\b", txt)}


def load_cells():
    rig = parse_consts(RIG_PATH)
    cw, ch, frames = rig["CellWidth"], rig["CellHeight"], rig["Frames"]
    sheets = []
    for s in ("_Far", "", "_Near", "_Glow"):
        p = BASE + s + ".png"
        if os.path.exists(p):
            sheets.append((s, Image.open(p).convert("RGBA")))
    cells = []
    for k in range(frames):
        y0 = k * (ch + 2)
        cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        for _, sh in sheets:
            cell.alpha_composite(sh.crop((0, y0, cw, y0 + ch)))
        cells.append(cell)

    cog_sheet = Image.open(BASE + "_RitualCog.png").convert("RGBA")
    cs, cpad, cn = rig["RitualCogSize"], rig["RitualCogPadding"], rig["RitualCogFrames"]
    cog_frames = [cog_sheet.crop((0, i * (cs + cpad), cs, i * (cs + cpad) + cs)) for i in range(cn)]
    return rig, cells, cog_frames


def draw_translucent_cog(canvas, cog_im, cx, cy, opacity=0.45):
    """Composite `cog_im` centered at (cx, cy) with warm ethereal hologram translucency."""
    overlay = cog_im.copy()
    r, g, b, a = overlay.split()
    a = a.point(lambda v: int(round(v * opacity)))
    r = r.point(lambda v: min(255, int(round(v * 1.06))))
    g = g.point(lambda v: min(255, int(round(v * 1.02))))
    overlay = Image.merge("RGBA", (r, g, b, a))
    canvas.alpha_composite(overlay, (int(round(cx)) - overlay.width // 2, int(round(cy)) - overlay.height // 2))


def render_sheet_png(out_path):
    gif = Gif(FONT)
    rig, cells, cog_frames = load_cells()
    cw, ch = rig["CellWidth"], rig["CellHeight"]
    ox, oy = rig["OriginX"], rig["OriginY"]
    sc = 2
    pad = 10

    cols = 11
    tile_w, tile_h = cw * sc, ch * sc
    panel_w = cols * (tile_w + pad) + pad
    panel_h = 2 * (tile_h + 26) + 16
    img_w = panel_w + 270
    img_h = 54 + panel_h * 2 + 16

    img = Image.new("RGBA", (img_w, img_h), (24, 26, 34, 255))
    gif.text(img, (12, 12), "0.49.1 Cog Cultist (22 frames: smooth 8-frame Walk + translucent spinning worship cog)")

    labels = (
        ["Idle %d" % i for i in range(rig["IdleFrames"])]
        + ["Worsh %d" % i for i in range(rig["WorshipFrames"])]
        + ["Walk %d" % i for i in range(rig["WalkFrames"])]
        + ["Air %d" % i for i in range(rig["AirFrames"])]
    )

    for half, (title, bg) in enumerate([("Dark dungeon backdrop (2x)", (34, 38, 50)),
                                        ("Daylight sky backdrop (2x)", (166, 188, 214))]):
        py = 48 + half * (panel_h + 8)
        panel = Image.new("RGBA", (panel_w, panel_h), bg + (255,))
        img.alpha_composite(panel, (10, py))
        gif.text(img, (16, py + 4), title)
        for idx, cell in enumerate(cells):
            c = idx % cols
            r = idx // cols
            tx = 10 + pad + c * (tile_w + pad)
            ty = py + 22 + r * (tile_h + 22)
            scaled = cell.resize((tile_w, tile_h), Image.NEAREST)
            img.alpha_composite(scaled, (tx, ty))
            gif.text(img, (tx + 2, ty + tile_h + 2), labels[idx])

    # Right sidebar: Hitbox alignment, Translucent Ritual Cog over dark & light, Banner, and Gores
    sx = panel_w + 24
    side = Image.new("RGBA", (236, panel_h * 2 + 8), (34, 38, 50, 255))
    img.alpha_composite(side, (sx, 48))
    gif.text(img, (sx + 10, 56), "Hitbox 20x42")

    hb_x, hb_y = sx + 18, 80
    img.alpha_composite(cells[0].resize((tile_w, tile_h), Image.NEAREST), (hb_x, hb_y))
    d = ImageDraw.Draw(img)
    ax, ay = hb_x + ox * sc, hb_y + oy * sc
    d.rectangle([ax - 10 * sc, ay - 42 * sc, ax + 10 * sc, ay], outline=(240, 70, 70, 255), width=2)

    # Translucent ritual cog preview boxes (dark & light)
    gif.text(img, (sx + 114, 56), "Ritual Cog")
    dark_box = Image.new("RGBA", (92, 54), (24, 28, 40, 255))
    for by in range(4, 54, 14):
        ImageDraw.Draw(dark_box).line([0, by, 92, by], fill=(40, 45, 62, 255))
    draw_translucent_cog(dark_box, cog_frames[0], 46, 27, opacity=0.48)
    img.alpha_composite(dark_box, (sx + 124, 80))

    light_box = Image.new("RGBA", (92, 54), (166, 188, 214, 255))
    draw_translucent_cog(light_box, cog_frames[5], 46, 27, opacity=0.48)
    img.alpha_composite(light_box, (sx + 124, 140))

    gif.text(img, (sx + 10, 218), "Banner & Death Gores")
    banner_p = "Content/Banners/Items/CogCultistBanner.png"
    if os.path.exists(banner_p):
        b_im = Image.open(banner_p).convert("RGBA")
        img.alpha_composite(b_im.resize((b_im.width * 2, b_im.height * 2), Image.NEAREST), (sx + 20, 246))

    gx = sx + 88
    for gi, gname in enumerate(("CogCultist_GoreHead", "CogCultist_GoreArm", "CogCultist_GoreCog")):
        gp = "Content/CogCultists/Gores/%s.png" % gname
        if os.path.exists(gp):
            g_im = Image.open(gp).convert("RGBA")
            img.alpha_composite(g_im.resize((g_im.width * 2, g_im.height * 2), Image.NEAREST), (gx, 248 + gi * 50))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.convert("RGB").save(out_path)
    print("wrote", out_path, img.size)


def draw_cultist(canvas, cells, rig, frame_idx, foot_x, foot_y, facing_right=False):
    ox, oy = rig["OriginX"], rig["OriginY"]
    cw = rig["CellWidth"]
    spr = cells[frame_idx]
    if facing_right:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
        draw_ox = cw - ox
    else:
        draw_ox = ox
    canvas.alpha_composite(spr, (int(round(foot_x)) - draw_ox, int(round(foot_y)) - oy))


def render_sim_gif(out_path, extract_dir=None):
    gif = Gif(FONT)
    rig, cells, cog_frames = load_cells()
    W, H = 640, 250
    floor_y = 198
    step_y = 174

    banner_im = Image.open("Content/Banners/Items/CogCultistBanner.png").convert("RGBA")

    # 192 ticks (divisible by 96-tick 90-deg cog spin and close to 3.4 worship cycles), sampled every 2 ticks = 96 frames
    total_ticks = 192
    walk_speed = 1.35
    walker_x = 590.0
    walker_y = float(floor_y)
    walker_vy = 0.0
    walker_fc = 0.0
    walker_dir = -1

    snapshots = []
    gif_frames = []
    for tick in range(total_ticks):
        # Alerted cultist on right: smooth unhurried walk left (ticks 0..108), guard Idle pause (108..140), walk right (140..192)
        if tick < 108:
            vx = -walk_speed
            walker_dir = -1
        elif tick < 140:
            vx = 0.0
            walker_dir = -1
        else:
            vx = walk_speed
            walker_dir = 1

        prev_x = walker_x
        walker_x += vx
        target_floor = step_y if 430 <= walker_x <= 510 else floor_y

        if prev_x > 510 and walker_x <= 510 and walker_y >= floor_y - 0.1:
            walker_vy = -6.4

        walker_vy += 0.32
        walker_y += walker_vy
        grounded = False
        if walker_y >= target_floor:
            walker_y = float(target_floor)
            walker_vy = 0.0
            grounded = True

        if not grounded:
            w_frame = rig["Air"] if walker_vy < 0 else rig["Air"] + 1
        elif abs(vx) > 0.15:
            walker_fc += abs(vx)
            period = rig["WalkStep"] * rig["WalkFrames"]
            while walker_fc >= period:
                walker_fc -= period
            w_frame = rig["Walk"] + int(walker_fc / rig["WalkStep"]) % rig["WalkFrames"]
        else:
            w_frame = rig["Idle"] + (tick // 12) % rig["IdleFrames"]

        if tick % 2 != 0:
            continue

        sc = Image.new("RGBA", (W, H), (22, 25, 36, 255))
        d = ImageDraw.Draw(sc)

        # Back stone brick wall so the translucent spinning cogs clearly show the bricks behind them
        for by in range(34, floor_y, 16):
            offset = 12 if (by // 16) % 2 else 0
            for bx in range(-16 + offset, W, 24):
                d.rectangle([bx, by, bx + 22, by + 14], fill=(34, 39, 54, 255), outline=(24, 27, 38, 255))

        sc.alpha_composite(banner_im, (34, 52))
        sc.alpha_composite(banner_im, (346, 52))

        # Floor & raised stone dais
        d.rectangle([0, floor_y, W, H], fill=(46, 50, 59, 255))
        d.line([0, floor_y, W, floor_y], fill=(162, 116, 42, 255), width=2)
        d.rectangle([430, step_y, 510, floor_y], fill=(56, 61, 72, 255), outline=(138, 93, 34, 255))

        # 1. Left ritual group: two worshipping Cog Cultists sharing one translucent slowly spinning cog in mid-air!
        w_idx_left = (tick // 7) % rig["WorshipFrames"]
        w_idx_right = ((tick + 14) // 7) % rig["WorshipFrames"]
        draw_cultist(sc, cells, rig, rig["Worship"] + w_idx_left, 82, floor_y, facing_right=True)
        draw_cultist(sc, cells, rig, rig["Worship"] + w_idx_right, 178, floor_y, facing_right=False)

        cog_idx = (tick // 6) % rig["RitualCogFrames"]
        bob_px = round(math.sin(tick * 0.045) * 1.3) * 2
        pulse = 0.42 + 0.07 * math.sin(tick * 0.07)
        draw_translucent_cog(sc, cog_frames[cog_idx], 130, floor_y - 72 + bob_px, opacity=pulse)

        # 2. Middle solo worshipping Cog Cultist projecting its own translucent slowly spinning cog ahead/above!
        w_idx_solo = ((tick + 28) // 7) % rig["WorshipFrames"]
        solo_x = 304
        draw_cultist(sc, cells, rig, rig["Worship"] + w_idx_solo, solo_x, floor_y, facing_right=False)
        cog_idx_solo = ((tick + 24) // 6) % rig["RitualCogFrames"]
        bob_solo = round(math.sin((tick + 20) * 0.045) * 1.3) * 2
        draw_translucent_cog(sc, cog_frames[cog_idx_solo], solo_x - 18, floor_y - 68 + bob_solo, opacity=pulse)

        # 3. Right alerted Cog Cultist: smooth 8-frame Walk (1.35 px/tick, WalkStep = 5) + Air + Idle
        draw_cultist(sc, cells, rig, w_frame, walker_x, walker_y, facing_right=(walker_dir == 1))

        gif.text(sc, (10, 8), "Cog Cultists (0.49.1): translucent spinning worship cog + smooth 8-frame Walk")
        gif.text(sc, (46, floor_y + 10), "Group Worship (shared cog)")
        gif.text(sc, (250, floor_y + 10), "Solo Worship")
        gif.text(sc, (414, floor_y + 10), "Smooth 8-frame Walk & Jump")

        gif_frames.append(sc.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
        if len(snapshots) < 4 and tick in (0, 24, 60, 114):
            snapshots.append((tick, sc.copy()))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    gif_frames[0].save(out_path, save_all=True, append_images=gif_frames[1:], duration=33, loop=0)
    print("wrote", out_path, len(gif_frames), "frames")

    if extract_dir:
        os.makedirs(extract_dir, exist_ok=True)
        for t, frame_im in snapshots:
            fp = os.path.join(extract_dir, "gif_v2_tick_%03d.png" % t)
            frame_im.save(fp)
            print("extracted", fp)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--extract-dir")
    a = ap.parse_args()
    render_sheet_png(PNG_OUT)
    render_sim_gif(GIF_OUT, a.extract_dir)
