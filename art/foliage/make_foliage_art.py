"""Generator for Cogpunk's thematic small foliage sprites (0.6.0 visual quality update, D4).
Run from the repo root:

    python -P art/foliage/make_foliage_art.py

Generates:
1. Content/Foliage/CogpunkFoliageTile.png (108x72 at 2x = 6 cols x 4 rows of 16x16 + 2px stride):
   Standard tile sheet for map/framing fallback.
2. Content/Foliage/CogpunkFoliageSheet.png (120x576 at 2x = 5 lean cols x 24 rows of 24x24 cells):
   5 pre-baked pixel-art shear/sway frames (-2, -1, 0, +1, +2 art-px lean from rooted base,
   zero mixels!) across 4 biomes x 3 growth stages x 2 shape variants:
   - Biome 0 (Junkyard): Coppercoil Sprout (sage/verdigris stems, coiled copper wire, brass nut buds)
   - Biome 1 (Coghaven): Jade-Blossom Sprig (cinnabar stem, jade leaves, glowing sakura/jade buds)
   - Biome 2 (Westworld): Brass-Thorn Scrub (cactus/sage desert scrub, tarnished brass thorns & gilt tuft)
   - Biome 3 (Fundamental Ruins): Aether-Rune Frond (verdigris sunken fern, glowing aether/ghost pearls)
3. Content/Foliage/CogpunkFoliageSheet_Glow.png (120x576 at 2x):
   Softly glowing petals/spores for Coghaven (Biome 1) and Fundamental Ruins (Biome 3).
"""
import os
from PIL import Image

ROOT = os.getcwd()
OUT_DIR = os.path.join(ROOT, "Content", "Foliage")

# Exact colours from art/palettes/cogpunk.gpl
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]
IRON = [(21, 22, 28), (46, 50, 59), (79, 85, 98), (127, 135, 148)]
VERDIGRIS = [(23, 52, 48), (42, 94, 82), (71, 145, 126), (140, 201, 176)]
SAGE = [(24, 52, 34), (54, 116, 74), (100, 158, 106), (150, 192, 144)]
CACTUS = [(26, 46, 20), (46, 84, 30), (74, 124, 42), (112, 164, 58), (164, 206, 96)]
GHOST = [(10, 34, 32), (18, 70, 58), (30, 114, 88), (58, 166, 118), (118, 220, 162), (196, 250, 214)]
CRIMSON = [(44, 12, 18), (84, 20, 28), (126, 30, 36), (168, 44, 42), (206, 74, 56), (236, 122, 88)]
PINK_BLOSSOM = [CRIMSON[1], CRIMSON[3], CRIMSON[5], (229, 191, 190)]  # Fungimancer 45 #e5bfbe is pale sakura pink!
AETHER = [(34, 26, 69), (70, 58, 147), (124, 107, 224), (198, 189, 255)]
OAK = [(40, 21, 14), (76, 40, 22), (110, 60, 30), (146, 86, 42)]


def rgba(c):
    return (c[0], c[1], c[2], 255)


def make_plant_1x(biome, stage, variant):
    """Return (body_dict, glow_dict) on a 12x12 1x grid where y=11 is rooted on the ground block,
    centred around x=5..6. Each entry maps (x, y) -> (r, g, b)."""
    px = {}
    gl = {}

    def put(x, y, c, is_glow=False):
        if 0 <= x < 12 and 0 <= y < 12:
            px[(x, y)] = c
            if is_glow:
                gl[(x, y)] = c

    def outline(pts, out_col):
        for (x, y) in list(pts):
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ox, y + oy
                if 0 <= nx < 12 and 0 <= ny <= 11 and (nx, ny) not in px:
                    px[(nx, ny)] = out_col

    cx = 5 if variant == 0 else 6

    if biome == 0:
        # JUNKYARD: Coppercoil Sprout (oxidized verdigris leaves + coiled copper filament + brass nut)
        if stage == 0:
            put(cx, 11, VERDIGRIS[1])
            put(cx, 10, VERDIGRIS[2])
            put(cx - 1 if variant == 0 else cx + 1, 9, COPPER[3])
            put(cx, 9, VERDIGRIS[3])
        elif stage == 1:
            for y, c in [(11, VERDIGRIS[1]), (10, VERDIGRIS[2]), (9, VERDIGRIS[2]), (8, COPPER[2]), (7, COPPER[3])]:
                put(cx, y, c)
            put(cx - 1, 9, VERDIGRIS[3])
            put(cx + 1, 8, VERDIGRIS[2])
            put(cx + (-1 if variant == 0 else 1), 6, BRASS[4])
            put(cx, 6, COPPER[4])
        else:
            # Mature copper-coil fern with curled spiral & brass hex-nut bloom
            for y in range(6, 12):
                put(cx, y, VERDIGRIS[2] if y < 10 else VERDIGRIS[1])
            put(cx - 1, 10, VERDIGRIS[2]); put(cx - 2, 9, VERDIGRIS[3])
            put(cx + 1, 9, VERDIGRIS[2]); put(cx + 2, 8, VERDIGRIS[3])
            # Coiled copper tendril + brass nut tip
            d = -1 if variant == 0 else 1
            put(cx, 5, COPPER[3])
            put(cx + d, 4, COPPER[4])
            put(cx + d * 2, 4, BRASS[4])
            put(cx + d * 2, 5, BRASS[3])
            put(cx - d, 6, COPPER[3])
            put(cx - d, 5, BRASS[5])
        outline(px.keys(), IRON[0])

    elif biome == 1:
        # COGHAVEN: Jade-Blossom Sprig (lacquered cinnabar stem + jade leaves + glowing sakura/jade petals)
        if stage == 0:
            put(cx, 11, CRIMSON[2])
            put(cx, 10, GHOST[3])
            put(cx + (-1 if variant == 0 else 1), 9, GHOST[4])
            put(cx, 9, PINK_BLOSSOM[3], is_glow=True)
        elif stage == 1:
            put(cx, 11, CRIMSON[2]); put(cx, 10, CRIMSON[3]); put(cx, 9, GHOST[3]); put(cx, 8, GHOST[4])
            put(cx - 1, 9, GHOST[4]); put(cx + 1, 9, GHOST[3])
            put(cx, 7, PINK_BLOSSOM[3], is_glow=True)
            put(cx + (-1 if variant == 0 else 1), 7, PINK_BLOSSOM[2], is_glow=True)
            put(cx, 6, GHOST[5], is_glow=True)
        else:
            # Mature blooming sakura-jade sprig with 2 luminous blossom clusters
            for y in range(7, 12):
                put(cx, y, CRIMSON[2] if y >= 10 else CRIMSON[3])
            put(cx - 1, 10, GHOST[3]); put(cx - 2, 9, GHOST[4])
            put(cx + 1, 10, GHOST[2]); put(cx + 2, 9, GHOST[4])
            # Main blossom crown
            put(cx, 6, GHOST[4])
            for dx, dy, col in [
                (0, 5, GHOST[5]), (-1, 5, PINK_BLOSSOM[3]), (1, 5, PINK_BLOSSOM[2]),
                (0, 4, PINK_BLOSSOM[3]), (-1 if variant == 0 else 1, 4, PINK_BLOSSOM[2]),
            ]:
                put(cx + dx, dy, col, is_glow=True)
            # Side jade-spirit bud
            sd = 2 if variant == 0 else -2
            put(cx + sd // 2, 7, GHOST[3])
            put(cx + sd, 6, GHOST[5], is_glow=True)
            put(cx + sd, 7, PINK_BLOSSOM[2], is_glow=True)
        outline(px.keys(), GHOST[0])

    elif biome == 2:
        # WESTWORLD: Brass-Thorn Scrub (arid cactus/sage stems + tarnished brass spines + warm gilt seed tuft)
        if stage == 0:
            put(cx, 11, CACTUS[1])
            put(cx, 10, CACTUS[2])
            put(cx + (-1 if variant == 0 else 1), 10, BRASS[3])
            put(cx, 9, CACTUS[3])
        elif stage == 1:
            for y in range(8, 12):
                put(cx, y, CACTUS[2] if y < 11 else CACTUS[1])
            put(cx - 1, 9, CACTUS[3]); put(cx - 2, 8, BRASS[4])
            put(cx + 1, 9, CACTUS[2]); put(cx + 2, 8, BRASS[3])
            put(cx, 7, BRASS[4])
        else:
            # Mature desert-cavern brass-agave rosette with gilt flower spike
            for y in range(6, 12):
                put(cx, y, CACTUS[2] if y >= 9 else CACTUS[3])
            put(cx - 1, 10, CACTUS[2]); put(cx - 2, 9, CACTUS[3]); put(cx - 3, 8, BRASS[4])
            put(cx + 1, 10, CACTUS[2]); put(cx + 2, 9, CACTUS[3]); put(cx + 3, 8, BRASS[3])
            put(cx - 1, 8, BRASS[3]); put(cx + 1, 8, CACTUS[4])
            # Gilt desert bloom tip
            put(cx, 5, BRASS[4])
            put(cx, 4, BRASS[5])
            put(cx + (-1 if variant == 0 else 1), 5, BRASS[5])
        outline(px.keys(), OAK[0])

    else:
        # FUNDAMENTAL RUINS: Aether-Rune Frond (sunken verdigris sea-fern + glowing aether/ghost spore pearls)
        if stage == 0:
            put(cx, 11, VERDIGRIS[1])
            put(cx, 10, VERDIGRIS[2])
            put(cx, 9, AETHER[3] if variant == 0 else GHOST[4], is_glow=True)
        elif stage == 1:
            for y in range(8, 12):
                put(cx, y, VERDIGRIS[1] if y >= 10 else VERDIGRIS[2])
            put(cx - 1, 9, VERDIGRIS[2])
            put(cx + 1, 9, VERDIGRIS[2])
            put(cx, 7, AETHER[3], is_glow=True)
            put(cx + (-1 if variant == 0 else 1), 8, GHOST[4], is_glow=True)
        else:
            # Mature bioluminescent sunken rune-frond with curled crozier & glowing spore orbs
            for y in range(6, 12):
                put(cx, y, VERDIGRIS[1] if y >= 10 else VERDIGRIS[2])
            put(cx - 1, 10, VERDIGRIS[2]); put(cx - 2, 9, VERDIGRIS[3])
            put(cx + 1, 10, VERDIGRIS[2]); put(cx + 2, 9, VERDIGRIS[3])
            d = -1 if variant == 0 else 1
            put(cx, 5, VERDIGRIS[3])
            put(cx + d, 4, VERDIGRIS[3])
            # Luminous aether & ghost spore pearls
            put(cx, 4, AETHER[3], is_glow=True)
            put(cx + d * 2, 5, AETHER[2], is_glow=True)
            put(cx - d * 2, 8, GHOST[4], is_glow=True)
            put(cx + d, 7, GHOST[5], is_glow=True)
        outline(px.keys(), GHOST[0])

    return px, gl


def shear_plant(px, gl, lean):
    """Apply integer pixel-art sway lean (-2..+2 at 1x) anchored at the root (y=11 stays fixed,
    upper stem bends smoothly without breaking connectivity)."""
    out_px = {}
    out_gl = {}
    for (x, y), col in px.items():
        # Height above root: 0 at y=11, 7 at y=4
        h_rel = max(0.0, (10.5 - y) / 6.0)
        shift = int(round(lean * (h_rel ** 1.15)))
        nx = max(0, min(11, x + shift))
        out_px[(nx, y)] = col
        if (x, y) in gl:
            out_gl[(nx, y)] = gl[(x, y)]
    return out_px, out_gl


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. CogpunkFoliageTile.png (6 cols x 4 rows, 8x8 1x cell + 1px gap = 54x36 1x -> 108x72 2x)
    tile_1x = Image.new("RGBA", (6 * 9, 4 * 9), (0, 0, 0, 0))
    tpx = tile_1x.load()

    # 2. CogpunkFoliageSheet.png & _Glow.png (5 lean cols x 24 rows, 12x12 1x cell = 60x288 1x -> 120x576 2x)
    sheet_1x = Image.new("RGBA", (5 * 12, 24 * 12), (0, 0, 0, 0))
    glow_1x = Image.new("RGBA", (5 * 12, 24 * 12), (0, 0, 0, 0))
    spx = sheet_1x.load()
    gpx = glow_1x.load()

    leans = (-2, -1, 0, 1, 2)
    for biome in range(4):
        for stage in range(3):
            for variant in range(2):
                col_idx = stage * 2 + variant
                row_idx = biome * 6 + col_idx
                base_px, base_gl = make_plant_1x(biome, stage, variant)

                # Copy centre 8x8 (x=2..9, y=4..11) into standard 16x16 tile sheet cell
                for (x, y), c in base_px.items():
                    tx = x - 2
                    ty = y - 4
                    if 0 <= tx < 8 and 0 <= ty < 8:
                        tpx[col_idx * 9 + tx, biome * 9 + ty] = rgba(c)

                # Render all 5 sway lean frames into SpecialDraw sheet
                for l_idx, lean in enumerate(leans):
                    sh_px, sh_gl = shear_plant(base_px, base_gl, lean)
                    for (x, y), c in sh_px.items():
                        spx[l_idx * 12 + x, row_idx * 12 + y] = rgba(c)
                    for (x, y), c in sh_gl.items():
                        gpx[l_idx * 12 + x, row_idx * 12 + y] = rgba(c)

    for im, name in [
        (tile_1x, "CogpunkFoliageTile.png"),
        (sheet_1x, "CogpunkFoliageSheet.png"),
        (glow_1x, "CogpunkFoliageSheet_Glow.png"),
    ]:
        out = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        out.save(os.path.join(OUT_DIR, name))
        print(f"wrote Content/Foliage/{name} ({out.width}x{out.height})")


if __name__ == "__main__":
    main()
