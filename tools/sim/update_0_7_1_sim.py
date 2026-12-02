"""D5 visual proof simulations for Cogpunk 0.7.1:
  1. `docs/media/2026-12-01_pet-jade-spirit.gif`: 36-frame Asian cat mask + S-curving gaseous spirit body
     across Idle (0..7), Glide (8..15), Stream Float (16..21), and Settle -> Sleep -> Wake (22..31).
  2. `docs/media/2026-12-01_combat-kill-splatter.gif`: slow-motion flesh kill showcasing `BloodGushSystem`
     pressurized arterial fountain, bleeding `KillBitFlesh*` chunks, background-wall splashes, floor/wall/ceiling
     splatter decals (`BloodSplatters.png`), ceiling drips, and smooth fade-out over several seconds.
  3. `docs/media/2026-12-01_secrets-metal-cactus.png`: tall 3x5-tile `MetalCactusTile` on desert sand (day & night)
     alongside `MetalCactusIcon.png`.
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MEDIA = os.path.join(ROOT, "docs", "media")


# ---------------------------------------------------------------------------
# 1. Jade Spirit D5 GIF (`2026-12-01_pet-jade-spirit.gif`)
# ---------------------------------------------------------------------------
def render_jade_spirit_proof(contact_path=None):
    pet_dir = os.path.join(ROOT, "Content", "Coghaven", "Pets")
    sheet = Image.open(os.path.join(pet_dir, "JadeFoxPet.png")).convert("RGBA")
    glow = Image.open(os.path.join(pet_dir, "JadeFoxPet_Glow.png")).convert("RGBA")
    token = Image.open(os.path.join(pet_dir, "JadeToken.png")).convert("RGBA")
    buff = Image.open(os.path.join(pet_dir, "JadeFoxBuff.png")).convert("RGBA")

    cw, stride_h = 52, 54
    W, H = 640, 210
    pw = W // 4

    def get_f(im, idx):
        return im.crop((0, idx * stride_h, cw, idx * stride_h + stride_h - 2))

    def stamp_spirit(canvas, idx, x, y, sc=2, glow_mul=0.65):
        b = get_f(sheet, idx).resize((cw * sc, (stride_h - 2) * sc), Image.NEAREST)
        g = get_f(glow, idx).resize((cw * sc, (stride_h - 2) * sc), Image.NEAREST)
        # Soft jade halo when awake
        if glow_mul > 0.02:
            arr = np.asarray(canvas, dtype=np.float32)
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            cx, cy = x + b.width * 0.5, y + b.height * 0.45
            fall = np.clip(1.0 - np.hypot(xx - cx, yy - cy) / 52.0, 0.0, 1.0) ** 2.0
            arr[:, :, 0] = np.clip(arr[:, :, 0] + fall * 16.0 * glow_mul, 0, 255)
            arr[:, :, 1] = np.clip(arr[:, :, 1] + fall * 54.0 * glow_mul, 0, 255)
            arr[:, :, 2] = np.clip(arr[:, :, 2] + fall * 46.0 * glow_mul, 0, 255)
            canvas = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        canvas.alpha_composite(b, (x, y))
        if glow_mul > 0.02:
            c_np = np.asarray(canvas, dtype=np.float32)
            g_np = np.asarray(g, dtype=np.float32)
            y0, y1 = max(0, y), min(H, y + g.height)
            x0, x1 = max(0, x), min(W, x + g.width)
            sub = g_np[y0 - y:y1 - y, x0 - x:x1 - x]
            c_np[y0:y1, x0:x1, :3] = np.clip(
                c_np[y0:y1, x0:x1, :3] + sub[:, :, :3] * (sub[:, :, 3:4] / 255.0) * glow_mul, 0, 255
            )
            canvas = Image.fromarray(c_np.astype(np.uint8)).convert("RGBA")
        return canvas

    bg = Image.new("RGBA", (W, H), (16, 22, 34, 255))
    dr = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / (H - 1)
        dr.line([(0, y), (W, y)], fill=(int(14 + 14 * t), int(20 + 24 * t), int(34 + 28 * t), 255))
    dr.rectangle([0, 0, W, 42], fill=(12, 16, 26, 255))
    dr.line([(0, 42), (W, 42)], fill=(90, 58, 23, 255), width=2)
    bg.alpha_composite(token, (16, 7))
    bg.alpha_composite(buff, (54, 5))
    for k in range(1, 4):
        dr.line([(k * pw, 48), (k * pw, H - 12)], fill=(40, 56, 72, 255), width=2)

    # 24 steps (80ms per step -> 1.92s seamless cycle; 3x8 Idle/Glide, 4x6 Stream, full Settle->Sleep->Wake!)
    sw_seq = [22, 23, 24, 25, 26, 26, 26, 27, 27, 27, 26, 26, 27, 27, 28, 29, 30, 31, 0, 1, 2, 3, 4, 5]
    sw_glow = [0.7, 0.45, 0.2, 0.05, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.3, 0.6, 0.9, 0.8, 0.75, 0.75, 0.75, 0.75, 0.75, 0.75]

    frames = []
    sp_w = cw * 2
    y_top = 64
    for step in range(24):
        c = bg.copy()
        pulse = 0.85 + 0.15 * math.sin(step / 24.0 * 2.0 * math.pi)
        # Panel 0: 8-frame Idle S-wave
        c = stamp_spirit(c, step % 8, pw * 0 + (pw - sp_w) // 2, y_top, sc=2, glow_mul=0.72 * pulse)
        # Panel 1: 8-frame Glide S-wave
        c = stamp_spirit(c, 8 + (step % 8), pw * 1 + (pw - sp_w) // 2, y_top, sc=2, glow_mul=0.75 * pulse)
        # Panel 2: 6-frame Fast Stream Float
        bob = int(round(math.sin(step / 24.0 * 2.0 * math.pi) * 4.0))
        c = stamp_spirit(c, 16 + (step % 6), pw * 2 + (pw - sp_w) // 2, y_top + bob, sc=2, glow_mul=0.82)
        # Panel 3: Settle -> Sleep (dark mask!) -> Wake
        c = stamp_spirit(c, sw_seq[step], pw * 3 + (pw - sp_w) // 2, y_top, sc=2, glow_mul=sw_glow[step])
        frames.append(c.convert("RGB"))

    out_gif = os.path.join(MEDIA, "2026-12-01_pet-jade-spirit.gif")
    pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(out_gif, save_all=True, append_images=pal[1:], duration=80, loop=0, optimize=False)
    print(f"wrote {out_gif} ({os.path.getsize(out_gif)/1024:.1f} KB)")

    if contact_path:
        picks = [frames[0], frames[3], frames[8], frames[16]]
        sh = Image.new("RGB", (W + 8, len(picks) * (H + 4) + 4), (10, 12, 18))
        for i, p in enumerate(picks):
            sh.paste(p, (4, 4 + i * (H + 4)))
        sh.save(contact_path)


# ---------------------------------------------------------------------------
# 2. Dynamic Blood Gush & Wall/Floor Painting D5 GIF (`2026-12-01_combat-kill-splatter.gif`)
# ---------------------------------------------------------------------------
def render_blood_gush_proof(contact_path=None):
    splat_sheet = Image.open(os.path.join(ROOT, "Assets", "Effects", "BloodSplatters.png")).convert("RGBA")
    flesh0 = Image.open(os.path.join(ROOT, "Assets", "Gores", "KillBitFlesh0.png")).convert("RGBA")
    flesh1 = Image.open(os.path.join(ROOT, "Assets", "Gores", "KillBitFlesh1.png")).convert("RGBA")
    bone = Image.open(os.path.join(ROOT, "Assets", "Gores", "KillBitBone.png")).convert("RGBA")

    W, H = 480, 272  # 30 x 17 tiles of 16x16 px
    TX, TY = W // 16, H // 16

    # Define solid dungeon/stone room (floor y>=13, ceiling y<=2, right wall x>=25, step ledge x=18..24 y=11..12)
    def is_solid(tx, ty):
        if ty <= 2 or ty >= 13 or tx <= 1 or tx >= 26:
            return True
        if 19 <= tx <= 25 and ty >= 11:
            return True
        return False

    def has_wall(tx, ty):
        return 1 <= tx <= 26 and 2 <= ty <= 13 and not is_solid(tx, ty)

    # Pre-render stone room background (walls + solid bricks)
    room_wall = Image.new("RGBA", (W, H), (14, 16, 24, 255))
    wdr = ImageDraw.Draw(room_wall)
    for ty in range(TY):
        for tx in range(TX):
            if has_wall(tx, ty):
                x0, y0 = tx * 16, ty * 16
                c = (38, 42, 54, 255) if (tx + ty) % 2 == 0 else (34, 38, 49, 255)
                wdr.rectangle([x0, y0, x0 + 15, y0 + 15], fill=c)
                wdr.line([(x0, y0 + 7), (x0 + 15, y0 + 7)], fill=(26, 29, 38, 255))

    room_solid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdr = ImageDraw.Draw(room_solid)
    for ty in range(TY):
        for tx in range(TX):
            if is_solid(tx, ty):
                x0, y0 = tx * 16, ty * 16
                sdr.rectangle([x0, y0, x0 + 15, y0 + 15], fill=(66, 72, 86, 255), outline=(32, 36, 46, 255))
                if not is_solid(tx, ty - 1):
                    sdr.rectangle([x0, y0, x0 + 15, y0 + 3], fill=(102, 109, 123, 255))

    crimson = [(206, 74, 56), (168, 44, 42), (126, 30, 36), (84, 20, 28)]
    rng = np.random.default_rng(71)

    kill_x, kill_y = 136.0, 168.0
    blow_ang = -0.18
    dir_x, dir_y = math.cos(blow_ang), math.sin(blow_ang)

    droplets = []
    wall_stains = {}   # (wx, wy) -> [variant, age]
    tile_stains = {}   # (tx, ty, face) -> [variant, age]
    gores = []

    def add_wall(wx, wy):
        if has_wall(wx, wy) and (wx, wy) not in wall_stains:
            wall_stains[(wx, wy)] = [int(rng.integers(8, 16)), 0]

    def add_tile(tx, ty, face):
        if is_solid(tx, ty) and (tx, ty, face) not in tile_stains:
            v = int(rng.integers(0, 4)) if face == 0 else (int(rng.integers(4, 6)) if face == 1 else (6 if face == 2 else 7))
            tile_stains[(tx, ty, face)] = [v, 0]

    # Initial arterial burst + close wall spray + 7 gore chunks (matching BloodGushSystem.TriggerGush)
    for i in range(88):
        tight = i < 58
        cone = 0.42 if tight else 1.05
        spd = float(rng.uniform(5.5, 14.8) if tight else rng.uniform(2.2, 7.8))
        a = blow_ang + float(rng.uniform(-cone, cone))
        vx = math.cos(a) * spd
        vy = math.sin(a) * spd - float(rng.uniform(0.8, 3.4))
        droplets.append([
            kill_x + float(rng.uniform(-10, 10)),
            kill_y + float(rng.uniform(-12, 12)),
            vx, vy, 4 if i % 3 == 0 else 2, i % 3, True
        ])
    for _ in range(12):
        dist = float(rng.uniform(-0.5, 3.2))
        a = blow_ang + float(rng.uniform(-0.65, 0.65))
        wx = int((kill_x + math.cos(a) * dist * 16.0) // 16)
        wy = int((kill_y + math.sin(a) * dist * 16.0) // 16)
        add_wall(wx, wy)

    for i in range(8):
        a = blow_ang + float(rng.uniform(-0.55, 0.55))
        spd = float(rng.uniform(3.5, 8.2))
        tex = bone if i % 4 == 3 else (flesh0 if i % 2 == 0 else flesh1)
        gores.append([kill_x, kill_y, math.cos(a) * spd, math.sin(a) * spd - float(rng.uniform(1.6, 3.6)), tex, i % 4 != 3, 120])

    emitter_left = 16
    frames = []
    # Simulate 360 ticks (6.0 seconds: slow-motion gush -> full room painted -> drying & smooth fade-out!), capture 45 frames
    slow_accum = 0.0
    for tick in range(360):
        # First 42 ticks run CritKillSlowMotion (0.2x speed smoothstep!)
        speed = 0.22 if 4 <= tick <= 32 else (0.55 if tick < 42 else 1.0)
        slow_accum += speed
        do_step = slow_accum >= 1.0
        if do_step:
            slow_accum -= 1.0

        if do_step:
            if emitter_left > 0:
                emitter_left -= 1
                for k in range(4):
                    a = blow_ang + float(rng.uniform(-0.46, 0.46))
                    spd = float(rng.uniform(4.5, 11.5))
                    droplets.append([kill_x, kill_y, math.cos(a) * spd, math.sin(a) * spd - 1.5, 4 if k == 0 else 2, k % 3, True])

            # Update gores
            for g in gores:
                if g[6] <= 0:
                    continue
                g[6] -= 1
                g[3] = min(g[3] + 0.26, 10.0)
                nx, ny = g[0] + g[2], g[1] + g[3]
                tx, ty = int(nx // 16), int(ny // 16)
                if g[5] and (g[2] ** 2 + g[3] ** 2) > 2.5 and rng.random() < 0.5:
                    droplets.append([g[0], g[1], g[2] * 0.35, g[3] * 0.35, 2, 1, False])
                if is_solid(tx, int(g[1] // 16)):
                    if g[5]:
                        add_tile(tx, int(g[1] // 16), 2 if g[2] > 0 else 3)
                    g[2] *= -0.4
                    nx = g[0]
                if is_solid(int(nx // 16), ty):
                    if g[5]:
                        add_tile(int(nx // 16), ty, 0 if g[3] >= 0 else 1)
                    g[3] = -g[3] * 0.32 if abs(g[3]) > 1.8 else 0.0
                    g[2] *= 0.72
                    ny = g[1]
                g[0], g[1] = nx, ny

            # Update droplets
            alive_d = []
            for d in droplets:
                d[2] *= 0.986
                d[3] = min(d[3] + 0.28, 12.0)
                px0, py0 = d[0], d[1]
                nx, ny = px0 + d[2], py0 + d[3]
                tx, ty = int(nx // 16), int(ny // 16)
                if not (0 <= tx < TX and 0 <= ty < TY):
                    continue
                if has_wall(tx, ty) and rng.random() < 0.07:
                    add_wall(tx, ty)
                    continue
                if is_solid(tx, ty):
                    ptx, pty = int(px0 // 16), int(py0 // 16)
                    face = 0 if pty < ty else (1 if pty > ty else (2 if ptx < tx else 3))
                    add_tile(tx, ty, face)
                    if d[6] and (d[2] ** 2 + d[3] ** 2) > 18.0:
                        alive_d.append([px0, py0, d[2] * 0.35, -abs(d[3]) * 0.32, 2, 2, False])
                    continue
                d[0], d[1] = nx, ny
                alive_d.append(d)
            droplets = alive_d

        # Stains age in real ticks and fade out smoothly over the end of the clip
        max_life = 330
        fade_len = 85
        for key in list(wall_stains.keys()):
            wall_stains[key][1] += 1
            if wall_stains[key][1] >= max_life:
                del wall_stains[key]
        for key in list(tile_stains.keys()):
            tile_stains[key][1] += 1
            # Occasional ceiling drip!
            if tile_stains[key][1] in (65, 135) and key[2] in (1, 2):
                droplets.append([key[0] * 16 + 8.0, key[1] * 16 + 15.0, 0.0, 0.6, 2, 2, False])
            if tile_stains[key][1] >= max_life:
                del tile_stains[key]

        if tick % 8 == 0:
            frame = room_wall.copy()
            # 1. RenderLayers.Walls: background wall blood stains BEHIND foreground solid blocks!
            for (wx, wy), (var, age) in wall_stains.items():
                fade = min(1.0, (max_life - age) / fade_len) * 0.88
                crop = splat_sheet.crop(((var % 4) * 16, (var // 4) * 16, (var % 4) * 16 + 16, (var // 4) * 16 + 16))
                r, g_c, b_c, a_c = crop.split()
                a_c = a_c.point(lambda v, f=fade: int(v * f))
                frame.alpha_composite(Image.merge("RGBA", (r, g_c, b_c, a_c)), (wx * 16, wy * 16))

            # 2. Foreground solid tiles
            frame.alpha_composite(room_solid, (0, 0))

            # 3. PostDrawTiles: solid floor/wall/ceiling blood stains!
            for (tx, ty, _face), (var, age) in tile_stains.items():
                fade = min(1.0, (max_life - age) / fade_len) * 0.95
                crop = splat_sheet.crop(((var % 4) * 16, (var // 4) * 16, (var % 4) * 16 + 16, (var // 4) * 16 + 16))
                r, g_c, b_c, a_c = crop.split()
                a_c = a_c.point(lambda v, f=fade: int(v * f))
                frame.alpha_composite(Image.merge("RGBA", (r, g_c, b_c, a_c)), (tx * 16, ty * 16))

            # 4. Gore chunks & airborne pressurized blood droplets
            for g in gores:
                if g[6] > 0:
                    frame.alpha_composite(g[4], (int(round(g[0])) - 6, int(round(g[1])) - 6))
            fdr = ImageDraw.Draw(frame)
            for d in droplets:
                ix = int(round(d[0])) & ~1
                iy = int(round(d[1])) & ~1
                sz = d[4]
                fdr.rectangle([ix, iy, ix + sz - 1, iy + sz - 1], fill=(*crimson[d[5]], 255))

            frames.append(frame.convert("RGB"))

    out_gif = os.path.join(MEDIA, "2026-12-01_combat-kill-splatter.gif")
    pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(out_gif, save_all=True, append_images=pal[1:], duration=90, loop=0, optimize=False)
    print(f"wrote {out_gif} ({os.path.getsize(out_gif)/1024:.1f} KB)")

    if contact_path:
        picks = [frames[1], frames[5], frames[16], frames[38]]
        sh = Image.new("RGB", (W * 2 + 12, H * 2 + 12), (10, 12, 18))
        for i, p in enumerate(picks):
            sh.paste(p, (4 + (i % 2) * (W + 4), 4 + (i // 2) * (H + 4)))
        sh.save(contact_path)


# ---------------------------------------------------------------------------
# 3. Tall Metal Cactus D5 PNG (`2026-12-01_secrets-metal-cactus.png`)
# ---------------------------------------------------------------------------
def render_metal_cactus_proof():
    tile_dir = os.path.join(ROOT, "Content", "Secrets", "MetalCactus")
    sheet = Image.open(os.path.join(tile_dir, "MetalCactusTile.png")).convert("RGBA")
    icon = Image.open(os.path.join(tile_dir, "MetalCactusIcon.png")).convert("RGBA")

    # Reassemble 3x5 tiles (each 16x16 on 18px stride) -> 48x80 game px
    plant = Image.new("RGBA", (48, 80), (0, 0, 0, 0))
    for r in range(5):
        for c in range(3):
            cell = sheet.crop((c * 18, r * 18, c * 18 + 16, r * 18 + 16))
            plant.alpha_composite(cell, (c * 16, r * 16))

    W, H = 280, 140
    canvas = Image.new("RGBA", (W, H), (18, 22, 32, 255))
    dr = ImageDraw.Draw(canvas)

    # Left half: Desert Day; Right half: Desert Night
    dr.rectangle([0, 0, W // 2, H], fill=(210, 202, 134, 255))
    dr.rectangle([W // 2, 0, W, H], fill=(24, 30, 48, 255))

    # Sand ground along bottom 28 px
    sand_y = H - 28
    dr.rectangle([0, sand_y, W // 2, H], fill=(214, 186, 110, 255))
    dr.rectangle([0, sand_y, W // 2, sand_y + 4], fill=(234, 212, 142, 255))
    dr.rectangle([W // 2, sand_y, W, H], fill=(104, 88, 56, 255))
    dr.rectangle([W // 2, sand_y, W, sand_y + 4], fill=(136, 118, 76, 255))

    canvas.alpha_composite(plant, (46, sand_y - 80))
    canvas.alpha_composite(plant, (W // 2 + 36, sand_y - 80))
    canvas.alpha_composite(icon, (W - 44, 12))

    out_png = os.path.join(MEDIA, "2026-12-01_secrets-metal-cactus.png")
    canvas.resize((W * 2, H * 2), Image.NEAREST).save(out_png)
    print(f"wrote {out_png}")


def main():
    scratch = sys.argv[1] if len(sys.argv) > 1 else None
    old_cam = os.path.join(MEDIA, "2026-12-01_boss-kill-camera.gif")
    if os.path.exists(old_cam):
        os.remove(old_cam)
        print("removed outdated", old_cam)
    render_jade_spirit_proof(os.path.join(scratch, "d5_jade_spirit_contact.png") if scratch else None)
    render_blood_gush_proof(os.path.join(scratch, "d5_blood_gush_contact.png") if scratch else None)
    render_metal_cactus_proof()


if __name__ == "__main__":
    main()
