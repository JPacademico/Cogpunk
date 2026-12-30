"""The Cog-launcher (D4), rebuilt in 0.84.0 (user: "improve the design of the cog launcher as it is cropping some cogs on the "reload animation""). Run from the repo root:

    python -P art/mechanist/make_cog_launcher_art.py [--preview FILE]

Until then its next cog dropped into the cup from above and the top of its picture cut it off (previous/make_cog_launcher_art_0-83-0.py; the one before that, a rebuilt musket,
is there too). Now it is what cog_gun.py describes: a brass drum with the next Rusted Cog turning in its window, steel rails, and a pair of brass claws that hold the cog to be
shot; on a reload the slide runs back, fetches the next one and rolls it out into them. A small copper boiler behind, a grip wrapped in leather, a gauge on top. Still a steam gun
and not a gunpowder one (user, 2026-11-05b: "it should look like a brass gun with a clocked cog that is shot with a piston, and not a classic gunpowder gun").

Outputs, Content/Mechanist/Weapons/: CogLauncher.png (loaded: the item), CogLauncher_Held.png (the eight pictures of a use, CogLauncherLayer), CogLauncherData.cs.
The cog that flies is Content/Scrap/Items/RustedCog.png (CogLauncherCog); this one is drawn turning, in the same rust and the same size.
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
import cog_gun  # noqa: E402
from gear2d import Gear  # noqa: E402
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
B, ST, C, L, TAR = (R[k] for k in ("brass", "steel", "copper", "leather", "tar"))
OUT = "Content/Mechanist/Weapons/"
RUSTED = Gear(8, 6.0, 4.5, 2.1, tooth=0.54, flat=0.85)                           # 12 px, as the Rusted Cog


def cog(angle):
    return {(x - 6, y - 6): c for (x, y), c in RUSTED.frame(12, angle, C, C).items()}


STYLE = cog_gun.Style(6.0, cog, case=B, trim=B, tank=C, steel=ST[1:], grip=[L[0], C[1], L[1], L[2]], dark=[TAR[0]], vent=R["steam"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    sheet, _, item, _ = cog_gun.images(STYLE)
    if a.preview:
        page = Image.new("RGB", sheet.size, (70, 82, 110))
        page.paste(sheet, (0, 0), sheet)
        page.resize((page.width * 6, page.height * 6), Image.NEAREST).save(a.preview)
        return
    export(sheet, OUT + "CogLauncher_Held.png")
    export(item, OUT + "CogLauncher.png")
    cog_gun.data(OUT + "CogLauncherData.cs", "Cogpunk.Content.Mechanist.Weapons", "CogLauncherData", "Cog-launcher", "art/mechanist/make_cog_launcher_art.py", STYLE, item)


if __name__ == "__main__":
    main()
