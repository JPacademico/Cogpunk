"""D5 visual proof generator for the 0.6.4 WoW Pandaren Jade Spirit pet redesign.

Renders `docs/media/2026-11-30_pet-jade-spirit.gif` (plus optional contact sheet) showcasing all remade
Jade Spirit states side-by-side in a twilight Coghaven veranda scene with soft cyan-jade illumination & glowmask:
  - Panel 1: Idle hover & blink (frames 0..3)
  - Panel 2: Glide / Trot on churning cloud-vortex (frames 4..9)
  - Panel 3: Spirit Float phasing dash (frames 10..13)
  - Panel 4: Settle -> Sleep -> Wake cycle (frames 14..20)
  - Header bar: `JadeToken.png` & `JadeFoxBuff.png` icons at crisp 2x scale
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PET_DIR = os.path.join(ROOT, "Content", "Coghaven", "Pets")
OUT_GIF = os.path.join(ROOT, "docs", "media", "2026-11-30_pet-jade-spirit.gif")

CELL_W, STRIDE_H = 56, 60  # 2x sprite sheet cell


def extract_frame(sheet: Image.Image, idx: int) -> Image.Image:
    return sheet.crop((0, idx * STRIDE_H, CELL_W, idx * STRIDE_H + STRIDE_H - 2))


def composite_spirit(canvas: Image.Image, base_f: Image.Image, glow_f: Image.Image, x: int, y: int, scale: int = 2, alpha: float = 1.0, glow_str: float = 0.85):
    w, h = base_f.width * scale, base_f.height * scale
    b_up = base_f.resize((w, h), Image.NEAREST)
    g_up = glow_f.resize((w, h), Image.NEAREST)

    if alpha < 1.0:
        r, g, b, a = b_up.split()
        a = a.point(lambda v: int(round(v * alpha)))
        b_up = Image.merge("RGBA", (r, g, b, a))

    # Soft cyan-jade point light behind spirit on dark twilight background
    arr = np.asarray(canvas, dtype=np.float32)
    yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]].astype(np.float32)
    cx, cy = x + w * 0.5, y + h * 0.55
    rad = 54.0 * (scale / 2.0)
    fall = np.clip(1.0 - np.hypot(xx - cx, yy - cy) / rad, 0.0, 1.0) ** 2.0
    arr[:, :, 0] = np.clip(arr[:, :, 0] + fall * 14.0, 0, 255)
    arr[:, :, 1] = np.clip(arr[:, :, 1] + fall * 52.0, 0, 255)
    arr[:, :, 2] = np.clip(arr[:, :, 2] + fall * 48.0, 0, 255)
    lit_canvas = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")

    lit_canvas.alpha_composite(b_up, (x, y))

    # Additive glowmask pass
    c_np = np.asarray(lit_canvas, dtype=np.float32)
    g_np = np.asarray(g_up, dtype=np.float32)
    y0, y1 = max(0, y), min(c_np.shape[0], y + h)
    x0, x1 = max(0, x), min(c_np.shape[1], x + w)
    if x0 < x1 and y0 < y1:
        sub_g = g_np[y0 - y:y1 - y, x0 - x:x1 - x]
        mask = (sub_g[:, :, 3:4] / 255.0) * glow_str
        c_np[y0:y1, x0:x1, :3] = np.clip(c_np[y0:y1, x0:x1, :3] + sub_g[:, :, :3] * mask, 0, 255)
    return Image.fromarray(c_np.astype(np.uint8)).convert("RGBA")


def build_background(W: int, H: int) -> Image.Image:
    bg = Image.new("RGBA", (W, H), (16, 22, 34, 255))
    draw = ImageDraw.Draw(bg)
    # Twilight Coghaven sky gradient
    for y in range(H):
        t = y / max(1, H - 1)
        r = int(14 + 14 * t)
        g = int(20 + 24 * t)
        b = int(34 + 28 * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # Ground terrace for panels 1, 2, 4 (panel 3 is mid-air Spirit Float phasing!)
    floor_y = H - 36
    draw.rectangle([0, floor_y, W, H], fill=(32, 26, 22, 255))
    draw.rectangle([0, floor_y, W, floor_y + 4], fill=(71, 145, 126, 255))
    draw.rectangle([0, floor_y + 4, W, floor_y + 8], fill=(42, 94, 82, 255))
    for tx in range(0, W, 32):
        draw.rectangle([tx, floor_y, tx + 2, H], fill=(20, 16, 14, 255))

    # Subtle panel dividers
    pw = W // 4
    for k in range(1, 4):
        draw.line([(k * pw, 48), (k * pw, H - 38)], fill=(40, 56, 72, 255), width=2)

    # Top header bar with JadeToken & JadeFoxBuff icons
    draw.rectangle([0, 0, W, 44], fill=(12, 16, 26, 255))
    draw.line([(0, 44), (W, 44)], fill=(90, 58, 23, 255), width=2)
    token = Image.open(os.path.join(PET_DIR, "JadeToken.png")).convert("RGBA")
    buff = Image.open(os.path.join(PET_DIR, "JadeFoxBuff.png")).convert("RGBA")
    bg.alpha_composite(token, (16, 8))
    bg.alpha_composite(buff, (54, 6))
    return bg


def main():
    contact_out = sys.argv[1] if len(sys.argv) > 1 else None
    sheet = Image.open(os.path.join(PET_DIR, "JadeFoxPet.png")).convert("RGBA")
    glow = Image.open(os.path.join(PET_DIR, "JadeFoxPet_Glow.png")).convert("RGBA")

    W, H = 640, 220
    pw = W // 4
    floor_y = H - 36
    bg_base = build_background(W, H)

    # 24-step cycle (each step = 100ms -> 2.4s smooth loop)
    sleep_wake_seq = [
        14, 14, 15, 15,
        16, 16, 16, 17, 17, 17, 16, 16, 17, 17,
        18, 18, 19, 19, 19, 20, 20,
        0, 1, 2,
    ]

    frames = []
    scale = 2  # 2x over the 2x game asset = crisp 4x pixel magnification for crystal-clear inspection!
    sp_w = CELL_W * scale
    sp_h = (STRIDE_H - 2) * scale

    for step in range(24):
        canvas = bg_base.copy()
        pulse = 0.80 + 0.20 * math.sin(step / 24.0 * 2.0 * math.pi)

        # Panel 0: Idle (0..3, changes every 3 steps)
        f_idle = (step // 3) % 4
        canvas = composite_spirit(
            canvas, extract_frame(sheet, f_idle), extract_frame(glow, f_idle),
            pw * 0 + (pw - sp_w) // 2, floor_y - sp_h + 4, scale=scale, glow_str=0.85 * pulse
        )

        # Panel 1: Glide / Trot (4..9, cycles 4x smoothly)
        f_glide = 4 + (step % 6)
        canvas = composite_spirit(
            canvas, extract_frame(sheet, f_glide), extract_frame(glow, f_glide),
            pw * 1 + (pw - sp_w) // 2, floor_y - sp_h + 4, scale=scale, glow_str=0.90 * pulse
        )

        # Panel 2: Spirit Float (10..13, hovering mid-air with translucent spirit shimmer!)
        f_float = 10 + ((step // 2) % 4)
        bob_y = int(round(math.sin(step / 24.0 * 2.0 * math.pi) * 6.0))
        canvas = composite_spirit(
            canvas, extract_frame(sheet, f_float), extract_frame(glow, f_float),
            pw * 2 + (pw - sp_w) // 2, floor_y - sp_h - 16 + bob_y, scale=scale, alpha=0.88, glow_str=1.05
        )

        # Panel 3: Settle -> Sleep -> Wake (14..20)
        f_sw = sleep_wake_seq[step]
        canvas = composite_spirit(
            canvas, extract_frame(sheet, f_sw), extract_frame(glow, f_sw),
            pw * 3 + (pw - sp_w) // 2, floor_y - sp_h + 4, scale=scale, glow_str=0.85 * pulse
        )

        frames.append(canvas.convert("RGB"))

    os.makedirs(os.path.dirname(OUT_GIF), exist_ok=True)
    pal_frames = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal_frames[0].save(
        OUT_GIF,
        save_all=True,
        append_images=pal_frames[1:],
        duration=100,
        loop=0,
        optimize=False,
    )
    print(f"wrote {OUT_GIF} ({os.path.getsize(OUT_GIF)/1024:.1f} KB, {len(frames)} frames)")

    if contact_out:
        picks = [frames[0], frames[7], frames[14], frames[18]]
        sheet_im = Image.new("RGB", (W + 8, len(picks) * (H + 4) + 4), (10, 12, 18))
        for i, p in enumerate(picks):
            sheet_im.paste(p, (4, 4 + i * (H + 4)))
        os.makedirs(os.path.dirname(contact_out), exist_ok=True)
        sheet_im.save(contact_out)
        print(f"wrote contact sheet {contact_out}")


if __name__ == "__main__":
    main()
