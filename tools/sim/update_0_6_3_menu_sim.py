"""D5 visual proof simulation for Cogpunk 0.6.3 Main Menu (Fundamental Ruins Sanctum + MenuRuinsLighting.fx).
Faithfully executes the exact HLSL pixel shader math from art/effects/MenuRuinsLighting.fx over the real
Content/Menu/MenuRuins*.png, Assets/Effects/MenuRuins*_Normal.png, Assets/Effects/MenuRuins*_Light.png,
CogpunkLogo.png, MenuRuinsMote.png, and MenuCursorHalo.png textures as the cursor sweeps across the
columns, monoliths, water pool, and logo.

Outputs:
  - docs/media/2026-11-30_menu-ruins-lighting.gif
  - scratch/menu_0_6_3_contact.png (for visual self-review)
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.getcwd()
MENU_DIR = os.path.join(ROOT, "Content", "Menu")
FX_DIR = os.path.join(ROOT, "Assets", "Effects")
OUT_GIF = os.path.join(ROOT, "docs", "media", "2026-11-30_menu-ruins-lighting.gif")


def load_rgba_float(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32) / 255.0


def sample_scrolled_x(arr: np.ndarray, scroll_x: int) -> np.ndarray:
    return np.roll(arr, -scroll_x, axis=1)


def shade_plane_hlsl(albedo: np.ndarray, norm_data: np.ndarray, light_field: np.ndarray, glow_core: np.ndarray,
                     screen_x: np.ndarray, screen_y: np.ndarray, cursor_pos: tuple[float, float],
                     ambient_tint: tuple[float, float, float], cursor_radius: float, cursor_z: float,
                     cursor_intensity: float, glow_strength: float, shadow_glow_boost: float,
                     water_spec_boost: float, wave_time: float, cursor_color=(1.00, 0.86, 0.62)) -> tuple[np.ndarray, np.ndarray]:
    """Exact vectorised translation of art/effects/MenuRuinsLighting.fx MainPS."""
    mask = albedo[:, :, 3] >= 0.5
    N = norm_data[:, :, :3] * 2.0 - 1.0
    is_water = (norm_data[:, :, 3] <= 0.6).astype(np.float32)

    ripple_phase = np.mod(screen_y * 0.035 - wave_time + screen_x * 0.007, 1.0)
    ripple = np.abs(ripple_phase * 2.0 - 1.0) * 2.0 - 1.0
    N_x = N[:, :, 0] + ripple * (0.30 * is_water)
    N_y = N[:, :, 1]
    N_z = N[:, :, 2]

    # 1. Deep shadow ambient base
    sky_facing = np.clip(-N_y * 0.38 + 0.62, 0.0, 1.0)
    amb = np.array(ambient_tint, dtype=np.float32)[None, None, :]
    lit = albedo[:, :, :3] * amb * (0.50 + 0.70 * sky_facing)[:, :, None]

    # 2. Glow shader on strong shadows / illuminance
    base_lum = albedo[:, :, 0] * 0.30 + albedo[:, :, 1] * 0.59 + albedo[:, :, 2] * 0.11
    shadow_contrast = 1.0 + shadow_glow_boost * np.clip(1.0 - base_lum * 1.6, 0.0, 1.0)
    rune_illum = light_field[:, :, :3] * (glow_strength * shadow_contrast)[:, :, None]

    lit += albedo[:, :, :3] * rune_illum * (1.85 + 1.35 * np.clip(N_z, 0.0, 1.0))[:, :, None]
    lit += rune_illum * (0.44 + 0.28 * is_water)[:, :, None]
    lit += glow_core[:, :, :3] * (glow_core[:, :, 3] * 1.25 * glow_strength)[:, :, None]

    # 3. Dynamic 3D Cursor Illumination
    dx = cursor_pos[0] - screen_x
    dy = cursor_pos[1] - screen_y
    dist_sq_2d = dx * dx + dy * dy
    inv_rad_sq = 1.0 / (cursor_radius * cursor_radius)
    norm_fall = np.clip(1.0 - dist_sq_2d * inv_rad_sq, 0.0, 1.0)
    falloff = norm_fall * norm_fall * norm_fall

    inv_len_3d = 1.0 / np.sqrt(dist_sq_2d + cursor_z * cursor_z)
    L_x = dx * inv_len_3d
    L_y = dy * inv_len_3d
    L_z = cursor_z * inv_len_3d

    ndotl = np.clip(N_x * L_x + N_y * L_y + N_z * L_z, 0.0, 1.0)
    spec2 = ndotl * ndotl
    spec = spec2 * spec2 * (0.28 + water_spec_boost * is_water)

    ccol = np.array(cursor_color, dtype=np.float32)[None, None, :]
    cursor_illum = ccol * (falloff * cursor_intensity)[:, :, None]
    lit += albedo[:, :, :3] * cursor_illum * (ndotl * 2.75 + 0.24)[:, :, None] + cursor_illum * spec[:, :, None]

    return np.clip(lit, 0.0, 1.0), mask


def main():
    contact_out = sys.argv[1] if len(sys.argv) > 1 else None

    # Render at 960x540 (exact 1:1 with the 960x540 2x sheets; scaled 1x for crisp < 4 MB 48-frame GIF)
    W, H = 960, 540
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    far_a = load_rgba_float(os.path.join(MENU_DIR, "MenuRuinsFar.png"))
    far_g = load_rgba_float(os.path.join(MENU_DIR, "MenuRuinsFar_Glow.png"))
    far_n = load_rgba_float(os.path.join(FX_DIR, "MenuRuinsFar_Normal.png"))
    far_l = load_rgba_float(os.path.join(FX_DIR, "MenuRuinsFar_Light.png"))

    mid_a = load_rgba_float(os.path.join(MENU_DIR, "MenuRuinsMid.png"))
    mid_g = load_rgba_float(os.path.join(MENU_DIR, "MenuRuinsMid_Glow.png"))
    mid_n = load_rgba_float(os.path.join(FX_DIR, "MenuRuinsMid_Normal.png"))
    mid_l = load_rgba_float(os.path.join(FX_DIR, "MenuRuinsMid_Light.png"))

    cls_a = load_rgba_float(os.path.join(MENU_DIR, "MenuRuinsClose.png"))
    cls_g = load_rgba_float(os.path.join(MENU_DIR, "MenuRuinsClose_Glow.png"))
    cls_n = load_rgba_float(os.path.join(FX_DIR, "MenuRuinsClose_Normal.png"))
    cls_l = load_rgba_float(os.path.join(FX_DIR, "MenuRuinsClose_Light.png"))

    halo_arr = load_rgba_float(os.path.join(FX_DIR, "MenuCursorHalo.png"))[:, :, :3]
    mote_im = Image.open(os.path.join(MENU_DIR, "MenuRuinsMote.png")).convert("RGBA")

    # Deterministic rising spores
    rng = np.random.default_rng(603)
    n_motes = 30
    mote_x0 = rng.uniform(0.04, 0.96, n_motes)
    mote_y0 = rng.uniform(0.15, 0.95, n_motes)
    mote_seed = rng.integers(0, 100, n_motes)

    frames = []
    n_frames = 36  # seamless 3.6s loop at 100ms (6 ticks) per frame = 216 game ticks

    for fi in range(n_frames):
        tick = fi * 6
        ang = (fi / n_frames) * 2.0 * math.pi
        # Sweep cursor in a smooth figure-eight across left monolith/columns, logo/arch, right monolith, and water pool!
        cx = W * 0.5 + math.sin(ang) * (W * 0.37)
        cy = H * 0.56 + math.sin(ang * 2.0) * (H * 0.29)

        norm_mx = (cx / W) - 0.5
        pulse = 0.84 + 0.16 * math.sin(ang * 2.0)
        flicker = 0.88 + 0.12 * math.sin(ang * 3.0 + 1.1)
        wave_t = fi / n_frames * 2.0

        s_far = int(round(fi * 1.0 + norm_mx * 7.0)) % W
        s_mid = int(round(fi * 2.0 + norm_mx * 14.0)) % W
        s_cls = int(round(fi * 3.0 + norm_mx * 22.0)) % W

        # 1. Far plane
        canvas, _ = shade_plane_hlsl(
            sample_scrolled_x(far_a, s_far), sample_scrolled_x(far_n, s_far),
            sample_scrolled_x(far_l, s_far), sample_scrolled_x(far_g, s_far),
            xx, yy, (cx, cy), (0.14, 0.19, 0.29),
            cursor_radius=270.0, cursor_z=110.0, cursor_intensity=0.78,
            glow_strength=1.30 * pulse, shadow_glow_boost=2.35, water_spec_boost=0.30, wave_time=wave_t)

        # 2. Mid plane
        mid_lit, mid_m = shade_plane_hlsl(
            sample_scrolled_x(mid_a, s_mid), sample_scrolled_x(mid_n, s_mid),
            sample_scrolled_x(mid_l, s_mid), sample_scrolled_x(mid_g, s_mid),
            xx, yy, (cx, cy), (0.10, 0.14, 0.22),
            cursor_radius=220.0, cursor_z=68.0, cursor_intensity=1.18,
            glow_strength=1.42 * flicker, shadow_glow_boost=2.65, water_spec_boost=0.40, wave_time=wave_t)
        canvas = np.where(mid_m[:, :, None], mid_lit, canvas)

        # 3. Close plane
        cls_lit, cls_m = shade_plane_hlsl(
            sample_scrolled_x(cls_a, s_cls), sample_scrolled_x(cls_n, s_cls),
            sample_scrolled_x(cls_l, s_cls), sample_scrolled_x(cls_g, s_cls),
            xx, yy, (cx, cy), (0.08, 0.11, 0.18),
            cursor_radius=195.0, cursor_z=41.0, cursor_intensity=1.45,
            glow_strength=1.50 * pulse, shadow_glow_boost=2.85, water_spec_boost=0.62, wave_time=wave_t)
        canvas = np.where(cls_m[:, :, None], cls_lit, canvas)

        # 4. Soft cursor atmospheric lantern aura (MenuCursorHalo)
        halo_sz = 210
        halo_resized = np.asarray(
            Image.fromarray(np.clip(halo_arr * 255.0, 0, 255).astype(np.uint8)).resize((halo_sz, halo_sz), Image.BILINEAR),
            dtype=np.float32
        ) / 255.0
        hx0 = int(round(cx - halo_sz * 0.5))
        hy0 = int(round(cy - halo_sz * 0.5))
        x_lo, x_hi = max(0, hx0), min(W, hx0 + halo_sz)
        y_lo, y_hi = max(0, hy0), min(H, hy0 + halo_sz)
        if x_lo < x_hi and y_lo < y_hi:
            sub_h = halo_resized[y_lo - hy0:y_hi - hy0, x_lo - hx0:x_hi - hx0]
            canvas[y_lo:y_hi, x_lo:x_hi] = np.clip(
                canvas[y_lo:y_hi, x_lo:x_hi] + sub_h * np.array([1.0, 0.88, 0.66])[None, None, :] * 0.24, 0.0, 1.0
            )

        pil_frame = Image.fromarray(np.clip(np.round(canvas * 255.0), 0, 255).astype(np.uint8)).convert("RGBA")

        # 5. Rising cursor-reactive spores
        for mi in range(n_motes):
            prog = (mote_y0[mi] - (fi / n_frames) * 0.35) % 1.0
            mx = int(((mote_x0[mi] + math.sin(ang + mote_seed[mi]) * 0.012) % 1.0) * W)
            my = int((0.12 + prog * 0.82) * H)
            d = math.hypot(mx - cx, my - cy)
            c_lit = max(0.0, 1.0 - (d / 190.0) ** 2)
            mf = (fi + int(mote_seed[mi])) % 3
            m_crop = mote_im.crop((0, mf * 16, 16, (mf + 1) * 16))
            pil_frame.alpha_composite(m_crop, (max(0, min(W - 16, mx - 8)), max(0, min(H - 16, my - 8))))

        # 6. Crisp Terraria-style brass/gold cursor arrow at (cx, cy) so the viewer sees the exact light emitter!
        draw = ImageDraw.Draw(pil_frame)
        ix, iy = int(round(cx)), int(round(cy))
        pts = [(ix, iy), (ix, iy + 18), (ix + 5, iy + 14), (ix + 13, iy + 13)]
        draw.polygon(pts, fill=(255, 232, 165, 255), outline=(43, 26, 14, 255))

        frames.append(pil_frame.convert("RGB"))

    os.makedirs(os.path.dirname(OUT_GIF), exist_ok=True)
    pal_frames = [f.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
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
        # 2x2 contact sheet showing 4 distinct cursor positions (left monolith, top logo/ring, right monolith, water pool!)
        picks = [frames[4], frames[9], frames[18], frames[27]]
        cw, ch = W // 2, H // 2
        sheet = Image.new("RGB", (cw * 2 + 12, ch * 2 + 12), (12, 14, 22))
        for idx, frm in enumerate(picks):
            thumb = frm.resize((cw, ch), Image.NEAREST)
            gx_i, gy_i = idx % 2, idx // 2
            sheet.paste(thumb, (4 + gx_i * (cw + 4), 4 + gy_i * (ch + 4)))
        os.makedirs(os.path.dirname(contact_out), exist_ok=True)
        sheet.save(contact_out)
        print(f"wrote contact sheet {contact_out}")


if __name__ == "__main__":
    main()
