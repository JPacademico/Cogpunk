"""Draw the Honey Gelly icon at 1x and export the sprite and a comparison preview."""

from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
SPRITE = ROOT / "Content/Jungle/Accessories/HoneyGelly.png"
PREVIEW = ROOT / "docs/media/2026-12-09_accessory-honey-gelly.png"

PIXELS = (
    "..............",
    ".....bggb.....",
    "...bghssgdb...",
    "..bghshhgmbd..",
    ".bghhhggmmgmd.",
    ".ghhgghgmmbmd.",
    "bghhgmbdgmgmbd",
    "bghgmhgdmbgmbd",
    "dgmgbhgmmbdmbd",
    "dmbmggmgbmdmdd",
    ".dmmgbmmgmdd..",
    "..ddmbmbddd...",
    "....ddddd.....",
)


def main():
    palette = {}
    for line in (ROOT / "art/palettes/cogpunk.gpl").read_text(encoding="utf-8").splitlines():
        values = line.split()
        if len(values) >= 6 and all(component.isdigit() for component in values[:3]):
            palette[" ".join(values[3:-1])] = (*map(int, values[:3]), 255)
    shades = {char: palette[f"Brass {index}"] for index, char in enumerate("dbmghs")}
    width, height = len(PIXELS[0]), len(PIXELS)
    assert all(len(row) == width for row in PIXELS)
    artwork = Image.new("RGBA", (width, height))
    for y, row in enumerate(PIXELS):
        for x, pixel in enumerate(row):
            if pixel != ".":
                artwork.putpixel((x, y), shades[pixel])
    artwork.resize((width * 2, height * 2), Image.Resampling.NEAREST).save(SPRITE)

    zoom = artwork.resize((width * 6, height * 6), Image.Resampling.NEAREST)
    panel_width = zoom.width + 32
    preview = Image.new("RGBA", (panel_width * 2, zoom.height + 32), (33, 36, 47, 255))
    preview.paste((203, 218, 230, 255), (panel_width, 0, preview.width, preview.height))
    preview.alpha_composite(zoom, (16, 16))
    preview.alpha_composite(zoom, (panel_width + 16, 16))
    preview.save(PREVIEW)


if __name__ == "__main__":
    main()
