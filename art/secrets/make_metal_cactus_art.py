"""Draw the Metal Cactus tile sheet and research icon at 2x Terraria pixel scale."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scrap"))
from make_scrap_art import Canvas, PAL, export


ROOT = "Content/Secrets/MetalCactus/"


def main():
    PAL.update({"p": (66, 41, 68), "P": (106, 62, 95), "h": (169, 94, 131), "H": (224, 143, 161)})
    plant = Canvas.from_rows([row.replace(" ", "") for row in (
        "........ ...iii.. ........",
        "........ ..irqji. ........",
        "........ .irqkPji ........",
        "........ .iqkqkpi ........",
        "........ .irkiPpi ........",
        "........ .ijkqjpi ........",
        "........ .irkqkji ........",
        "........ .iqHhPpi ........",
        ".iii.... .irPqkji ....iii.",
        "irqji... .irqkPji ...irqji",
        "iqkpi... .iqjkkji ...iqkpi",
        "iqkPji.. .ikqjPji ..irqjpi",
        ".irkqji. iqrqkhpi .irqkpi.",
        ".iqqkqjiiqkqjPji iqkqqpi.",
        "..ijPji. .iqjkPjj irkPjii.",
        "...iiiii .irqqkji iiii....",
        "........ .iqkqkpi ........",
        "........ .iqPhPpi ........",
        "........ .ijkqjpi ........",
        "........ .irqkqji ........",
        "........ .irkkjpi ........",
        "........ .iqjPjpi ........",
        "........ iqkqkjpi ........",
        "........ ijjjppii ........",
    )])
    sheet = Canvas(27, 27)
    for row in range(3):
        for column in range(3):
            for y in range(8):
                for x in range(8):
                    sheet.set(column * 9 + x, row * 9 + y, plant.get(column * 8 + x, row * 8 + y))
    export(sheet, ROOT + "MetalCactusTile.png")

    icon = Canvas.from_rows((
        "......iii.......",
        ".....irqi.......",
        ".....iqki.......",
        ".....ikPi.......",
        ".ii..irki...ii..",
        "irqi.iHhi..irqi.",
        "iqki.iPki..iqki.",
        ".iqkirqki.irqki.",
        ".irqqqkqiirqki..",
        "..iijkPqqkqji...",
        "....iikPjii.....",
        ".....iqki.......",
        ".....ihPi.......",
        ".....irkji......",
        "....iqkkpi......",
        "....iiiiii......",
    ))
    export(icon, ROOT + "MetalCactusIcon.png")


if __name__ == "__main__":
    main()
