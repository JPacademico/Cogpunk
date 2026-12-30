"""D5 proofs for Cogpunk 0.94.0. Run from the repo root:

    python -P tools/sim/update_0_94_0_sim.py --vanilla DIR --trace DIR [--trace DIR] [--bench fxbench.exe] [--work DIR] [--only behemoth,...] [--out DIR] [--contacts DIR]

--vanilla: vanilla's textures as PNG (tools/fx-bench, mode xnb). --trace: where tools/server-test left its recordings (--only batch93, parts beastly and film). Writes docs/media/2026-12-29_*:
    summon-jade-behemoth.gif            recorded: as in update_0_93_0_sim.py, in its new stone, with its crystals and its tail
    artifact-jadefied-hammer.gif, artifact-amber-reliquary.gif, research-amber-hammer-chain.png     as in update_0_93_0_sim.py: the new meteor, and what the steps are measured at now
The Orbullom's chain, made in the same version, is another one since 0.95.0: update_0_95_0_sim.py.
Left out: sound, the world's light.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../art/bosses/trashtr0m"))
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as base  # noqa: E402
import update_0_93_0_sim as was  # noqa: E402
from terrain import load_frames  # noqa: E402

base.DATE = "2026-12-29"
PARTS = {
    "hammer": was.chain,
    "behemoth": was.behemoth,
    "jadefied": lambda a: was.hammer(a, "Jadefied"),
    "reliquary": lambda a: was.hammer(a, "AmberReliquary"),
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--vanilla", required=True)
    p.add_argument("--trace", action="append", default=[])
    p.add_argument("--bench")
    p.add_argument("--work", default=".")
    p.add_argument("--only")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    args.before = None
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for name in args.only.split(",") if args.only else PARTS:
        PARTS[name](args)


if __name__ == "__main__":
    main()
