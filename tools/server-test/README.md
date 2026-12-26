# Headless server test

A throwaway tModLoader mod (`CogTest`) that plays Cogpunk's own code on a real dedicated server with no client: a stand-in player in
slot 0, the game's `Main.Update` called as fast as it goes, and a script that looks at what happens. Minutes of game time take seconds.
It catches what a compile can't: load errors, exceptions, stuck states, wrong odds, shots that miss. It does **not** test drawing,
sounds, menus or a client's side.

```
python -P tools/server-test/run.py --work DIR --dll PATH [--only bezorro|lizard|parry|hog|mech|grabs|bull|dragon|garden|worlds|facility|stones|conch|rhino|orb|waves|hits|conductor|fungi] [--record] [--fresh [--seed ratfever] [--size 1]] [--port 7999]
```

- `--work`: a folder of its own outside the repo. Everything happens there (a copy of the mod, its own save folder and world); your own
  tModLoader saves and mods are not touched. The server still writes its log to the game's `tModLoader-Logs/server.log`.
- `--dll`: the compiled `Cogpunk.dll` (`obj/Debug/net8.0` of the mod's build).
- `--only`: one part instead of the whole: `bezorro` (0.70.0: the artifact armor's sets, the Auto-Drinker, the ghost cog's heal, the Dungeon's
  chests, the lizard, Bezorro's fight and his two deaths; about 25 s), `lizard` (eight crystal lizards in a row), `parry` (0.71.0: the parry's window, ward
  and recharge, and its packets caught and handed from the owner's client to the server to another client), `hog` (0.72.0: the Cog-Hog's odds, rams, walls and drop), `mech`
  (0.72.0: the Mechromancer's spells, its halo, its dead, dawn, and every enemy with less life than the number written for it), `grabs` (0.72.0: Trash-Tr0m's and
  Horacio's grab attacks, shot at on every tick, and what they take from the player they hold; since 0.79.0 also each of them and the rouba-brisa in a slow motion that never
  ends, counting the ticks in which they forget whom they have), `bull` (0.72.1: the Mechanical Bull's runs of charges, its
  buck, walls), `dragon` (0.73.0: the Dragonete Miudo's volleys, dives and bites), `garden` (0.73.0: this world's bee hives measured, its Grotto-Garden looked over
  and dumped to `DIR/save/region_garden.json` for `tools/sim/region.py`, its snail, the whole quest, the Eternal Fruit, what the garden stands and
  what the snail does past that, a dozen more gardens), `worlds` (0.75.0: the folder's own world looked over: one Grotto-Garden, its ways in, the Ancient Disposal
  Facility cell by cell and who can get in while the vines stand, no two structures on each other; with `--worlds "seed:size,seed:size"` those worlds are made too,
  10-15 s for a small one, 50 s for a large one), `facility` (0.75.0: its vines, every way to break its shell, its sludge, its two enemies, the hold on a face with two
  players, the Salamancer's lever, attacks, death and loot, her planted feet and the slow motion before her breath, the current in the hall's catwalks and its stun; `moves` (0.77.0): her plates and shield, what she chooses at which
  distance, the fan's gaps in px, the dive, the bite from the catch to the splash, the bubble, the shout, the last charge; `leap` (0.79.0): her leap at somebody on every catwalk, in the
  air, moving and in slow motion, her death up there, and the slow motion before her last light; `blob` (0.79.0): the Blob's odds, hunt, foresight, hold, ways out and death;
  `COGTEST_PART=vines|sludge|zombie|brisa|boss|current|moves|leap|blob` runs one of them; recorded, `leap`, `blob` and `melts` are the scenes of `tools/sim/update_0_79_0_sim.py`, `boss` also writes her walk and the current, `attacks` each of her attacks, `walls` a
  rouba-brisa up a wall and along a ceiling, for `tools/sim/update_0_77_0_sim.py` and `update_0_78_0_sim.py`), `stones` (0.78.0: the Fundamental Stones' five verses, all 120 orders
  they can wake in, saving in the middle, an older world's stone in the tar pit, a client's touch; 4,000 of the Last Ghedalari's balloons; the Irradiated Scales' cycle, buff,
  packet and drop; a few seconds), `conch` (0.80.0: where the Magic Conch goes from six places of this world, how the Jogger node gives it, also to
  those who had the Calling Conch), `rhino` (0.80.0: the Rhino Helmet's bounce over 8,000 shots, what it lets through, its packet), `orb` (0.80.0: the Orbullom's mana, the sets it completes,
  40,000 stars, its fall, finding and dawn), `waves` (0.80.0: the four slam waves over steps, drops, walls and pits), `hits` (0.80.0: what a hostile projectile takes from somebody without armor
  in Classic, Expert and Master, against the number written for it). The last four take seconds. `conductor` (0.81.0: the Cursed Conductor in his town: which picture a client would show of
  him in every state at every tick, the outburst at half his life at every moment of the lantern's attack, a whole fight, his train's headings; recorded, his scenes and the town itself, `trace_conductor_*.jsonl`, `region_town.json`, `names_town.json`, for
  `tools/sim/update_0_81_0_sim.py`; `COGTEST_PART=intro,hover,loop,whistle,burst,death`). `fungi` (0.82.0: the Fungimancer in a real glowing mushroom cave: 60,000 of his mushrooms and none an elite, when and how far each of
  his shots hurts, to compare with an older `--dll`, a whole fight; recorded, his attacks and the cave, `trace_fungi_*.jsonl`, `region_fungi.json`, `names_fungi.json`, for
  `tools/sim/update_0_82_0_sim.py`; `COGTEST_PART=rain,missile,orbit,channel,prism,spores,teleport,death`; not recorded, `COGTEST_PART=hurts` prints only when and how far his shots hurt).
- `--port`: another port, so that two runs with a `--work` folder each can go at the same time.
- `--fresh`: make a new Expert world first (about 20 s for a small one). The first run always does. `--seed` and `--size` (1 small, 2 medium, 3 large: about
  2 minutes) say which; without `--fresh` the kept world plays an older one, made before the newest build.
- `--record`: instead of the checks, play the set scenes and write every tick of them to `DIR/save/trace_*.jsonl`, which
  `tools/sim/update_0_69_0_sim.py --trace DIR/save` draws the D5 GIFs from; with `--only bezorro`, his own hall and scenes, for
  `tools/sim/update_0_70_0_sim.py`; with `--only hog`, `mech` or `grabs`, those scenes, for `tools/sim/update_0_72_0_sim.py`; with `bull`, for
  `tools/sim/update_0_72_1_sim.py`; with `dragon`, for `tools/sim/update_0_73_0_sim.py`; with `garden`, real bombs in the
  garden and its tiles after each (`region_ruin*.json`, `trace_ruin.json`), for `tools/sim/update_0_74_0_sim.py`; with `facility`, its scenes and the place itself
  (`trace_facility_*.jsonl`, `region_facility.json`, `names_facility.json`), for `tools/sim/update_0_75_0_sim.py`.

The results are printed and kept in `DIR/save/cogtest.txt`. Don't run it while the game is open: both would use the same log file (and start two runs some 20 s apart, for the same reason).

- `CogTest.cs.txt`: the driver and the Rat Fever's script (the nightfall roll, each rat, the healing gas, the 0.69.0 debuffs, each of the king's attacks many
  times over with its promises counted, the whole event with two players, his death and drop, dawn). For a new feature, add a step to `Script()`.
- `Beetle.cs.txt`: everything `--only bezorro` and `--only lizard` run and record.
- `Parry.cs.txt`: everything `--only parry` runs.
- `Hog.cs.txt`, `Mech.cs.txt`, `Grabs.cs.txt`, `Bull.cs.txt`, `Dragon.cs.txt`, `Garden.cs.txt`: everything `--only hog`, `mech`, `grabs`, `bull`, `dragon` and
  `garden` run and record.
- `Stones.cs.txt`: everything `--only stones` checks.
- `Worlds.cs.txt`, `Facility.cs.txt`: everything `--only worlds` and `facility` check; `SalamancerMoves.cs.txt`: its part `moves`; `SalamancerLeap.cs.txt`: `leap`; `Blob.cs.txt`: `blob`, and everything `--only conch` checks; `Batch80.cs.txt`: `rhino`, `orb`, `waves` and `hits`; `Conductor.cs.txt`: `conductor`; `Fungi.cs.txt`: `fungi`; `FacilityScenes.cs.txt`: what `--only facility --record` plays.
- `Recorder.cs.txt`: the flat field, the stand-in's moves (it dodges each attack the way a player would) and the set scenes: king, event,
  chariot, gas, gun (The Shitgun), boxer (the Beat-Boxer).

They end in `.txt` so that the mod's own project never compiles them; `run.py` copies them out.
