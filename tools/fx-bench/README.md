# Shader bench

Renders the mod's compiled effects (`Assets/Effects/*.fxc`) through the game's own graphics library (tModLoader's `FNA.dll`), without the game. A shader that looks right in
a Python copy of it can still break in the game (0.19.1: FNA's translator turned Make a Wish's light into a flat square), so this is where every new effect is looked at first, and
what the D5 proofs of shaders are made of (`tools/sim/update_0_78_0_sim.py --bench`).

```
python -P tools/fx-bench/build.py --work DIR        # DIR: a folder outside the repo; prints the program's path
DIR/bin/Release/net8.0/fxbench.exe quads jobs.txt
DIR/bin/Release/net8.0/fxbench.exe xnb "<Terraria>/Content" Images/Extra_48 out.png
DIR/bin/Release/net8.0/fxbench.exe font "<Terraria>/Content" Fonts/Mouse_Text DIR/mouse     # its pages and a table of glyphs: the game's own words in a preview (tools/sim/update_0_101_0_sim.py, class Font)
```

`jobs.txt` holds one picture a line, tab separated:

```
effect.fxc  Technique  out.png  width  height  r  g  b  [name=value ...]
```

- `name=1`, `name=1,2`, up to four numbers: one of the effect's parameters. A table (`float3 uColors[8]`) takes all its rows' numbers, one after another.
- `@0=picture.png` is what is drawn (a white pixel if left out: the shader only needs its coordinates); `@1=picture.png`, `@2=...` are the effect's other textures, wrapped.
- `blend=add` (as light, on black; the default) or `blend=alpha` (its colours come out multiplied by their alpha already, as the game's `AlphaBlend` wants them: over a picture that is `colour + behind * (1 - alpha)`); `bg=r,g,b`, or `bg=0,0,0,0` for a see-through ground.

`fxbench.exe replay film.txt` puts pictures together out of recorded sprites (0.87.0: what a boss's own drawing code laid down on the test server, `tools/server-test/Mind.cs.txt`), one command a line, tab separated: `T id file` a sheet;
`F width height ground.png` a new picture; `D id x y sx sy sw sh r g b a kx ky` a sprite as `SpriteBatch.Draw` had it; `P file` a picture over it; `A name effect.fxc`, `N noise.png` and `Q name Technique add|alpha x y w h name=value ...` a box on it that a shader fills (0.88.0: his lightning and his beam, `LightningFx`); `X effect.fxc Technique name=value ...` a screen effect over everything so far; `K cover` the dark, 0 to 1; `E out.png` done.

A screen filter is tried by giving it a finished picture as `@0` with `blend=alpha`, `uViewTopLeft=0,0` and `uViewSize=<the picture's size>`.
The source ends in `.txt` so that the mod's own project never compiles it.
