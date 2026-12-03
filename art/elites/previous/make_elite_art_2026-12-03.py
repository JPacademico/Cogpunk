"""Draw four small royal markers and two reusable effect rings. Run from the repo root."""

import math
from pathlib import Path

from PIL import Image


OUT = Path("Content/Elites")
PALETTE = Path("art/palettes/cogpunk.gpl")
WIDTH, HEIGHT = 16, 12
RING_SIZE, RING_RADIUS = 64, 30

# All silhouettes are 1x. The crown band carries the metal's brightest stripe on its upper left.
BRONZE = (
    "................",
    "................",
    ".......01.......",
    "..01...230..01..",
    "..120.0340.023..",
    "..034044230340..",
    "...0343322340...",
    "...0234223210...",
    "....14433310....",
    "....13432210....",
    "....00000000....",
    "................",
)

SILVER = (
    "................",
    ".......01.......",
    "......0340......",
    "..01..0340..10..",
    "..130023430031..",
    "..044344443440..",
    "...044aabb430...",
    "...023abbb210...",
    "....34433320....",
    "....13432210....",
    "....00000000....",
    "................",
)

GOLD = (
    ".......01.......",
    "......0340......",
    ".01...0450...10.",
    ".130..0340..031.",
    ".04400125300240.",
    "..04543ab34440..",
    "..0344acbb4320..",
    "...0454bb3430...",
    "...1444533320...",
    "....13443210....",
    "....00000000....",
    "................",
)

ELDRITCH = (
    ".01..........10.",
    ".130...01...031.",
    "..340.0240.043..",
    "..034002400430..",
    "...0344324430...",
    "...023aabb320...",
    "....23acbb10....",
    "....01333210....",
    ".....044320.....",
    ".....013210.....",
    "......0000......",
    "................",
)


def load_colors():
    colors = {}
    for row in PALETTE.read_text(encoding="utf-8").splitlines():
        words = row.split()
        if len(words) >= 6 and all(word.isdigit() for word in words[:3]):
            colors[" ".join(words[3:-1])] = tuple(int(word) for word in words[:3]) + (255,)
    return colors


def write_crowns(colors):
    sheet = Image.new("RGBA", (WIDTH, HEIGHT * 4))
    crowns = (
        (BRONZE, dict(zip("01234", (f"Copper {i}" for i in range(5))))),
        (SILVER, dict(zip("01234ab", ("Iron 0", "Steel 2", "Iron 3", "Steel 6", "Steel 8", "Denim 3", "Denim 5")))),
        (GOLD, dict(zip("012345abc", ("Brass 0", "Brass 1", "Brass 3", "Gilt 6", "Brass 5", "Gilt 9",
                                       "Crimson 2", "Crimson 4", "Crimson 5")))),
        (ELDRITCH, dict(zip("01234abc", ("Aether 0", "Denim 2", "Aether 1", "Aether 2", "Aether 3",
                                         "Ghost 2", "Ghost 4", "Ghost 5")))),
    )
    for i, (rows, key) in enumerate(crowns):
        assert len(rows) == HEIGHT and all(len(row) == WIDTH for row in rows)
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                if char != ".":
                    sheet.putpixel((x, i * HEIGHT + y), colors[key[char]])
    sheet.resize((WIDTH * 2, HEIGHT * 8), Image.Resampling.NEAREST).save(OUT / "EliteCrowns.png")


def write_rings(colors):
    sheet = Image.new("RGBA", (RING_SIZE * 2, RING_SIZE))
    for y in range(RING_SIZE):
        for x in range(RING_SIZE):
            dx, dy = x + 0.5 - RING_SIZE / 2, y + 0.5 - RING_SIZE / 2
            distance = math.hypot(dx, dy)
            phase = (math.atan2(dy, dx) + math.pi) / math.tau
            if RING_RADIUS - 1.35 <= distance <= RING_RADIUS:
                band = "Steel 6" if dy + dx * 0.6 > 15 else "Steam 2"
                sheet.putpixel((x, y), colors[band])
            if RING_RADIUS - 1.0 <= distance <= RING_RADIUS and phase * 32 % 1 < 0.59:
                sheet.putpixel((x + RING_SIZE, y), colors["Steam 3"])
    sheet.resize((RING_SIZE * 4, RING_SIZE * 2), Image.Resampling.NEAREST).save(OUT / "EliteRings.png")


if __name__ == "__main__":
    palette = load_colors()
    OUT.mkdir(parents=True, exist_ok=True)
    write_crowns(palette)
    write_rings(palette)
