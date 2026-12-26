# Shader bench

Renders the mod's compiled effects (`Assets/Effects/*.fxc`) through the game's own graphics library (tModLoader's `FNA.dll`), without the game. A shader that looks right in
a Python copy of it can still break in the game (0.19.1: FNA's translator turned Make a Wish's light into a flat square), so this is where every new effect is looked at first, and
what the D5 proofs of shaders are made of (`tools/sim/update_0_78_0_sim.py --bench`).

```
python -P tools/fx-bench/build.py --work DIR        # DIR: a folder outside the repo; prints the program's path
DIR/bin/Release/net8.0/fxbench.exe quads jobs.txt
DIR/bin/Release/net8.0/fxbench.exe xnb "<Terraria>/Content" Images/Extra_48 out.png
```

`jobs.txt` holds one picture a line, tab separated:

```
effect.fxc  Technique  out.png  width  height  r  g  b  [name=value ...]
```

- `name=1`, `name=1,2`, up to four numbers: one of the effect's parameters. A table (`float3 uColors[8]`) takes all its rows' numbers, one after another.
- `@0=picture.png` is what is drawn (a white pixel if left out: the shader only needs its coordinates); `@1=picture.png`, `@2=...` are the effect's other textures, wrapped.
- `blend=add` (as light, on black; the default) or `blend=alpha`; `bg=r,g,b`, or `bg=0,0,0,0` for a see-through ground.

A screen filter is tried by giving it a finished picture as `@0` with `blend=alpha`, `uViewTopLeft=0,0` and `uViewSize=<the picture's size>`.
The source ends in `.txt` so that the mod's own project never compiles it.
