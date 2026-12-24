# Headless server test

A throwaway tModLoader mod (`CogTest`) that plays Cogpunk's own code on a real dedicated server with no client: a stand-in player in
slot 0, the game's `Main.Update` called as fast as it goes, and a script that looks at what happens. Minutes of game time take seconds.
It catches what a compile can't: load errors, exceptions, stuck states, wrong odds, shots that miss. It does **not** test drawing,
sounds, menus or a client's side.

```
python -P tools/server-test/run.py --work DIR --dll PATH [--only bezorro|lizard|parry|hog|mech|grabs|bull|dragon|garden] [--record] [--fresh [--seed ratfever] [--size 1]] [--port 7999]
```

- `--work`: a folder of its own outside the repo. Everything happens there (a copy of the mod, its own save folder and world); your own
  tModLoader saves and mods are not touched. The server still writes its log to the game's `tModLoader-Logs/server.log`.
- `--dll`: the compiled `Cogpunk.dll` (`obj/Debug/net8.0` of the mod's build).
- `--only`: one part instead of the whole: `bezorro` (0.70.0: the artifact armor's sets, the Auto-Drinker, the ghost cog's heal, the Dungeon's
  chests, the lizard, Bezorro's fight and his two deaths; about 25 s), `lizard` (eight crystal lizards in a row), `parry` (0.71.0: the parry's window, ward
  and recharge, and its packets caught and handed from the owner's client to the server to another client), `hog` (0.72.0: the Cog-Hog's odds, rams, walls and drop), `mech`
  (0.72.0: the Mechromancer's spells, its halo, its dead, dawn, and every enemy with less life than the number written for it), `grabs` (0.72.0: Trash-Tr0m's and
  Horacio's grab attacks, shot at on every tick, and what they take from the player they hold), `bull` (0.72.1: the Mechanical Bull's runs of charges, its
  buck, walls), `dragon` (0.73.0: the Dragonete Miudo's volleys, dives and bites), `garden` (0.73.0: this world's bee hives measured, its Grotto-Garden looked over
  and dumped to `DIR/save/region_garden.json` for `tools/sim/region.py`, its snail, the whole quest, the Eternal Fruit, what the garden stands and
  what the snail does past that, a dozen more gardens).
- `--port`: another port, so that two runs with a `--work` folder each can go at the same time.
- `--fresh`: make a new Expert world first (about 20 s for a small one). The first run always does. `--seed` and `--size` (1 small, 2 medium, 3 large: about
  2 minutes) say which; without `--fresh` the kept world plays an older one, made before the newest build.
- `--record`: instead of the checks, play the set scenes and write every tick of them to `DIR/save/trace_*.jsonl`, which
  `tools/sim/update_0_69_0_sim.py --trace DIR/save` draws the D5 GIFs from; with `--only bezorro`, his own hall and scenes, for
  `tools/sim/update_0_70_0_sim.py`; with `--only hog`, `mech` or `grabs`, those scenes, for `tools/sim/update_0_72_0_sim.py`; with `bull`, for
  `tools/sim/update_0_72_1_sim.py`; with `dragon`, for `tools/sim/update_0_73_0_sim.py`; with `garden`, real bombs in the
  garden and its tiles after each (`region_ruin*.json`, `trace_ruin.json`), for `tools/sim/update_0_74_0_sim.py`.

The results are printed and kept in `DIR/save/cogtest.txt`. Don't run it while the game is open: both would use the same log file.

- `CogTest.cs.txt`: the driver and the Rat Fever's script (the nightfall roll, each rat, the healing gas, the 0.69.0 debuffs, each of the king's attacks many
  times over with its promises counted, the whole event with two players, his death and drop, dawn). For a new feature, add a step to `Script()`.
- `Beetle.cs.txt`: everything `--only bezorro` and `--only lizard` run and record.
- `Parry.cs.txt`: everything `--only parry` runs.
- `Hog.cs.txt`, `Mech.cs.txt`, `Grabs.cs.txt`, `Bull.cs.txt`, `Dragon.cs.txt`, `Garden.cs.txt`: everything `--only hog`, `mech`, `grabs`, `bull`, `dragon` and
  `garden` run and record.
- `Recorder.cs.txt`: the flat field, the stand-in's moves (it dodges each attack the way a player would) and the set scenes: king, event,
  chariot, gas, gun (The Shitgun), boxer (the Beat-Boxer).

They end in `.txt` so that the mod's own project never compiles them; `run.py` copies them out.
