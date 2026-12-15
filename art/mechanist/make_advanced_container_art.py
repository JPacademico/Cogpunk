"""Draw Advanced Container's 18 px brass-and-steel tank and export it at 2x."""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Content/Mechanist/Accessories/AdvancedContainer.png"
PALETTE = ROOT / "art/palettes/cogpunk.gpl"
MATERIALS = {
    "k": "Iron 0", "i": "Iron 1", "j": "Iron 2", "J": "Iron 3", "I": "Iron 4",
    "B": "Brass 0", "C": "Brass 1", "D": "Brass 2", "E": "Brass 3", "F": "Brass 4", "H": "Brass 5",
    "g": "Verdigris 0", "d": "Verdigris 1", "h": "Verdigris 2", "t": "Verdigris 3",
    "s": "Steam 1", "S": "Steam 2", "v": "Aether 2", "V": "Aether 3",
}
# Nickel valve over a brass shoulder, a verdigris chamber with a left reflection,
# an Aether pressure cell on the right, and a steel foot below the brass rim.
ROWS = (
    (7, "iii"),
    (6, "iIJIik"),
    (7, "jJik"),
    (5, "BCCDEDBB"),
    (3, "CDFHHFEDDBB"),
    (2, "CFFEDDEEEDCB"),
    (2, "CDEECCCCEDCBkkk"),
    (3, "CDgttthdgBCjJik"),
    (3, "CDgtSthdgBCiIik"),
    (3, "CDghSthdgBCivVk"),
    (3, "CDghthddgBCivvk"),
    (3, "CDgdhhtdgBCiJik"),
    (3, "CDggthhdgBCjikk"),
    (2, "BDEEDDDDEDCBkkk"),
    (2, "BCFEEEEEDCCB"),
    (3, "BCDEDDDCCBk"),
    (4, "ijJJjjjkk"),
    (5, "ikkkkkk"),
)


def icon():
    lookup = {}
    for line in PALETTE.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"\s*(\d+)\s+(\d+)\s+(\d+)\s+(.+?)\s+#[0-9a-fA-F]{6}", line)
        if match:
            lookup[match[4]] = tuple(int(match[i]) for i in range(1, 4)) + (255,)
    colors = {key: lookup[name] for key, name in MATERIALS.items()}
    image = Image.new("RGBA", (18, len(ROWS)))
    for y, (left, row) in enumerate(ROWS):
        for x, shade in enumerate(row, left):
            image.putpixel((x, y), colors[shade])
    return image


def preview(image, path):
    badge = image.resize((144, 144), Image.Resampling.NEAREST)
    sheet = Image.new("RGBA", (346, 178), (22, 28, 36))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((176, 0, 345, 177), fill=(192, 205, 217))
    sheet.alpha_composite(badge, (13, 16))
    sheet.alpha_composite(badge, (189, 16))
    sheet.save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", type=Path)
    arguments = parser.parse_args()
    item = icon()
    item.resize((36, 36), Image.Resampling.NEAREST).save(OUT)
    if arguments.preview:
        preview(item, arguments.preview)
