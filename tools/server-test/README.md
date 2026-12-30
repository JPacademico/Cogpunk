# Headless server test

A throwaway tModLoader mod (`CogTest`) that plays Cogpunk's own code on a real dedicated server with no client: a stand-in player in
slot 0, the game's `Main.Update` called as fast as it goes, and a script that looks at what happens. Minutes of game time take seconds.
It catches what a compile can't: load errors, exceptions, stuck states, wrong odds, shots that miss. It does **not** test drawing,
sounds, menus or a client's side.

```
python -P tools/server-test/run.py --work DIR --dll PATH [--only bezorro|lizard|parry|hog|mech|grabs|bull|dragon|garden|worlds|facility|stones|conch|rhino|orb|waves|hits|conductor|fungi|naga|runes|blades|spells|groups|fire|driller|mind|shock|fair|slot|fruit|blows|anchors|batch93|batch94|batch95|batch96|batch97|batch98] [--record] [--fresh [--seed ratfever] [--size 1]] [--port 7999]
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
  `naga` (0.83.0: nine mage's sets worn and what a cast is worth in each, every debuff the serpent eats and leaves, the immunity and the cheaper spells after it, its recharge, its cost a tick, its packet; 0.84.0: the tail
  thrown about for 200,000 ticks; recorded, the stand-in's run, jumps and turns with the tail's own pictures, `trace_tail.jsonl` and `trace_tail_idle.jsonl`, for `tools/sim/update_0_84_0_sim.py`), `blades` and `spells` (0.85.0: damage a second of the
  Enchanted Cog's weapons beside adamantite's, titanium's and their time's, the mouse held down as a player would for 20 s: melee, bows and the launchers on flat ground, in the open air and in a cave; magic, and whips with four spiders out; a minute
  each), `runes` (what each of those weapons does: a wheel for every swing on the ground and in the air, a burst of every arrow there is, the whip's marks, the bounces, the catch; 45 s), `groups` (0.85.0: who is in which enemy group, every enemy's
  immunity to Tetanus and Infused Poison, the same shot at a slime, a machine and the undead, every electric and holy item; 20 s), `fire` (0.86.0: ten seconds of each burn on fourteen kinds of enemy, the node Pyromania and what it makes last longer; recorded, `trace_fire.jsonl` for `tools/sim/update_0_86_0_sim.py`; 30 s). `driller` (0.84.0: the Driller before and in
  Hardmode: its numbers, 400 drops of each with and without Driller+, a minute's hunt of each). `runes` recorded plays the weapons for `tools/sim/update_0_85_0_sim.py` (`trace_rune_*.jsonl`).
  `shock` (0.88.0: Shocked!: what a stack is worth on a slime, a zombie, a Probe and a boss, how stacks come and go, whom the third stuns and for how long, a worm; every electric shot and touch there is on a player; the
  electric weapons; and what reaches somebody from outside while Trash-Tr0m, Horacio or the Blob has them; since 0.90.0 `jolt`, what the third stack adds (half of its blow since 0.91.0) on enemies and on players in Classic, Expert and Master, and `water`, electricity, fire and burns on the wet in a real pool of every liquid;
  `COGTEST_PART=enemies,players,items,guard,jolt,water`; half a minute in two lanes).
  `mind` (0.87.0, 0.88.0: the Lethal Learning Mechanism: the recipes with his soul, the bulbs, words and drops that wait for him, the nights he comes by himself; 21,000 shuffles of bags with every item there is, each artifact among them; who changes places
  with whom; the cursor, the gravity the interface sees, how long a screen stays turned or black; hits a cast for four ways to stand about; whole fights alone and with three; since 0.88.0 also his swaps and blinks in the middle of any attack, whom his tentacles catch and what is done to them, 180,000 choices of what comes next, his
  duplicate, the five gates' openings and what one takes (`through`), the five hunts in the dark; six minutes, or in two lanes with `COGTEST_PART=gate,hand,swap,through,grab,screen` and `attacks`, `fight,choices,copy`; `COGTEST_PHASE=Blackout,Net`: only those attacks). His own drawing code runs there as well: `MindCanvas` catches the game's `SpriteBatch.Draw`, so a server without a screen counts his sprites and finds a
  number that is none. Recorded (`COGTEST_PART=words,net,follow,spin,snipe,grab,invert,dark,swap,blink,hand,split,two,trade,copyend,intro,death,eye`), what it caught, his shaders' boxes too, is written to `mind_*.cmd` beside the `trace_mind_*.jsonl`, and `tools/fx-bench` (`replay`)
  lays the same down again for `tools/sim/update_0_88_0_sim.py` (0.87.0's scenes went with that fight; `update_0_87_0_sim.py` keeps what both share). Since 0.89.0 also `probes` (how many have come at every twentieth of his life, how often they shoot, what a shot takes, that they hold still upside down and in the dark, that they
  fall with him, 200 hearts) and `together` (four blackouts and three times upside down with one, two and three players: whom each of the two is after, whether they ever come at once, what the duplicate does meanwhile, and what goes over the wire); its scenes `intro,probes,together,hunt` are those of `update_0_89_0_sim.py`. Since 0.89.2 `claws` (how many tentacles go for whom, with two to six players and alone) and the scene `graball`; since 0.89.1 `bends` (the sharpest turn along each tentacle, for every direction and pose; seconds) and `white` (somebody stands in the middle of him through whole blackouts: when he hurts
  them, and what his eye shows then); `grab` measures the bends in the fight.
  `fair` (0.89.0: is there always a way out? Two careful stand-ins, with boots and wings, a fifth of a second to take anything in and no knowledge but what is announced, play against both of him: how often each is hit, by what, and how often they saw no way at all. It says a number, not right or wrong: to be
  compared with him alone and with an older `--dll`; `COGTEST_PART=near,far,alone,dark`, `COGTEST_TICKS`, `COGTEST_SEED`, `COGTEST_PACE` (how fast they are, px a tick: 5.3 plain boots, 6.7 Lightning Boots); a minute a part). `slot` (0.89.0: the Cogpunk Artifact Slot: the node with all sixteen mixes of beaten bosses, every item in the game held to it, 150 trips out of a world and back through real character files, the
  loadouts, the mod away, deaths, a client's word to the server, a second copy of an artifact; 25 s).
  `fruit` (0.90.0: the Eternal Fruit's seven nodes: what each takes and refuses, the fork; a bite at every step of the chain by hand and with Quick Buff; the two seconds after it; healing a fifth more, alone and in the Salamancer's radiation; the Fruit of Death's kills, coins and hours, and the server's word to the killer's client; the explosion: whom it reaches, when, how hard;
  `COGTEST_PART=nodes,eat,rush,heal,kills,boom,words`; 20 s; recorded, `trace_fruit_life.jsonl` and `trace_fruit_death.jsonl` for `tools/sim/update_0_90_0_sim.py`).
  `blows` (0.91.0: every water weapon there is and whom it wets, for how long and with how many messages, a worm by its parts, the tooltips; the Paladin's Hammer's two halves against armor, on the undead, critically, raised by melee damage; the bosses after Skeletron, vanilla's against the game's own numbers and the mod's as they are sent out, every hit of theirs beside what it was, and a list of
  every enemy whose life Expert doesn't raise; where the arcs of electricity are on bodies from 1 x 1 to 900 x 700; the Jade Behemoth's beam; `COGTEST_PART=wet,tips,hammer,bosses,arcs,beam`; 12 s).
  `anchors` (0.91.0: no right or wrong, only numbers: what each artifact weapon does a second at every step of its research, beside vanilla's weapons of each stage of the game, for `docs/balance/artifacts.csv`; `COGTEST_PART=melee,ranged,magic,summon`; a minute and a half in all).
  `batch93` (0.93.0; `batch92` until then. `slams`: eight enemies under each of the five weapons that slam; `drop`: The Reassemblers from 24 of his duplicates and from 5 that outlive him; `spear`: their reach, whom they strike and how hard, walls, every class's bonus, when a claw is at the tile and when both; `rules`: the Amber Hammer's chain, what is charged, spikes, shatter, meteor, the curse,
  holy blows, slams in the air and by a wall, the fork, the nodes' texts; `skull`: thrown from four distances, whoever stands still, goes to it or away; `shell`: Preserved; `behemoth`: the Jade Behemoth's feet, its walk over level ground, a step, before a wall and a pit, its beam; `amber`: each step's damage a second, `COGTEST_FORK` and `COGTEST_STEPS` for some of them; `arms`, `beastly` and `film`
  write what the previews play: `trace_arms.jsonl`, `trace_behemoth.jsonl`, `trace_hammer_<Fork>.jsonl` for `tools/sim/update_0_93_0_sim.py`).
  `batch94` (0.94.0. `gate`: are the Fundamental Ruins open, and who spawns there, with each of the sixteen mixes of the four mechanical bosses, and when Bezorro wakes; `ruins`: their enemies' numbers in Expert, and the mages' sets of the game beside the Naga Scale armor on a wearer).
  `batch95` (0.95.0: the Orbullom's chain, rule by rule, with a real weapon in the stand-in's hands. `stars`: how many, at whom, how hard; `wish`: how often one floats, how long, what it gives; `elements`: how often each comes over 20,000 stars, and what each takes; `marks`: the fifth attack's 20% and the 5% a star; `hole`: what the black hole draws in, swallows and leaves alone, and its burst;
  `sun`, `reveal`: the other skill and the last node; `nodes`: the fork, the texts, a save of 0.94.0; `worth`: what the head piece adds to a mage's damage at every step with a weapon of its stage, from the fork on over whole three minutes, `COGTEST_FORK=BlackHole` or `SecondSun`, `COGTEST_STEPS=3,4`, up to a minute a step, `COGTEST_SPAN=3` for three times as long; `film`: `trace_orb_<Fork>.jsonl` for
  `tools/sim/update_0_95_0_sim.py`).
  `batch96` (0.96.0. `small`: the recipes, who leaves Glowing Residue; `chest`: the Junkyard Chest in the kept world, what is in it, its lock before and after Plantera, the key's odds and conditions),
  `batch97` (0.97.0. `whips`: all eight, in three directions: how far the tip gets, one blow a lash near and at 92% of the reach, none beyond it, what the shape costs; `needles`: two a hit, the seventh bursts, eight enemies a lash; `chimera`, `lance`; `bounce`: how often the Rhino Helmet bounces a shot or a body, never twice in a row, for how much, whom a bounced shot seeks, how long each protects; `skills`:
  Payback, Beetlemania, both skills, the herd; `nodes`: prices, fork, texts, tooltip; `beams`: every hostile projectile that is one; `dash`: the shield dashes as vanilla has them and as we do, from six distances; `parry`: a real fall and a touch, parried and not; `weapons`: damage a second beside vanilla's of its stage, `COGTEST_STEPS=lance,early,whip,bare`; `worth`: what the helmet adds at every step, struck every 3 s
  and as often as can be; `film`: `trace_97_*.jsonl` for `tools/sim/update_0_97_0_sim.py`).
  `batch98` (0.98.0: the Hellish Data Center in the kept world. `place`: every cell as drawn, its stone, its rooms reached from the door, no way round the gate; `gate`: the seal against walking, dashing, a mount and 26-34 px a tick, its fall with the Golem; `keep`: put out, teleports, picks, hammers, actuators, swaps, dynamite, who spawns there, saving, loading and mending; `sea`: the lava settled three times;
  `older`: an old world with chests, traps and somebody's house in the way; `logo`; `arsenal`: every weapon of the mod used once, for the mirror; `told`: the new packets with right and wrong values; `missing`: no right or wrong, a list of items without a source or a use).
  **The mirror** (0.98.0): with `COGTEST_MIRROR=1` any suite also writes `DIR/save/mirror.txt`: what another player would see of every projectile and by how much it parts from its owner's. `COGTEST_TRACE=Name` writes one kind's differences tick by tick.
- `--port`: another port, so that two runs with a `--work` folder each can go at the same time.
- `--fresh`: make a new Expert world first (about 20 s for a small one). The first run always does. `--seed` and `--size` (1 small, 2 medium, 3 large: about
  2 minutes) say which; without `--fresh` the kept world plays an older one, made before the newest build.
- `--record`: instead of the checks, play the set scenes and write every tick of them to `DIR/save/trace_*.jsonl`, which
  `tools/sim/update_0_69_0_sim.py --trace DIR/save` draws the D5 GIFs from; with `--only bezorro`, his own hall and scenes, for
  `tools/sim/update_0_70_0_sim.py`; with `--only hog`, `mech` or `grabs`, those scenes, for `tools/sim/update_0_72_0_sim.py`; with `bull`, for
  `tools/sim/update_0_72_1_sim.py`; with `dragon`, for `tools/sim/update_0_73_0_sim.py`; with `garden`, real bombs in the
  garden and its tiles after each (`region_ruin*.json`, `trace_ruin.json`), for `tools/sim/update_0_74_0_sim.py`; with `facility`, its scenes and the place itself
  (`trace_facility_*.jsonl`, `region_facility.json`, `names_facility.json`), for `tools/sim/update_0_75_0_sim.py`.

The results are printed and kept in `DIR/save/cogtest.txt`. It ends with 1 where anything was WRONG, threw an exception or left no result. Don't run it while the game is open: both would use the same log file (and start two runs some 20 s apart, for the same reason).

- `CogTest.cs.txt`: the driver and the Rat Fever's script (the nightfall roll, each rat, the healing gas, the 0.69.0 debuffs, each of the king's attacks many
  times over with its promises counted, the whole event with two players, his death and drop, dawn). For a new feature, add a step to `Script()`.
- `Beetle.cs.txt`: everything `--only bezorro` and `--only lizard` run and record.
- `Parry.cs.txt`: everything `--only parry` runs.
- `Hog.cs.txt`, `Mech.cs.txt`, `Grabs.cs.txt`, `Bull.cs.txt`, `Dragon.cs.txt`, `Garden.cs.txt`: everything `--only hog`, `mech`, `grabs`, `bull`, `dragon` and
  `garden` run and record.
- `Stones.cs.txt`: everything `--only stones` checks.
- `Batch98.cs.txt`: everything `--only batch98` checks; `Mirror.cs.txt`: the mirror. `Worlds.cs.txt` looks the data center over in every new world, too.
- `Worlds.cs.txt`, `Facility.cs.txt`: everything `--only worlds` and `facility` check; `SalamancerMoves.cs.txt`: its part `moves`; `SalamancerLeap.cs.txt`: `leap`; `Blob.cs.txt`: `blob`, and everything `--only conch` checks; `Batch80.cs.txt`: `rhino`, `orb`, `waves` and `hits`; `Conductor.cs.txt`: `conductor`; `Fungi.cs.txt`: `fungi`; `Batch83.cs.txt`: `naga`, and the stand-in's own hands (`OwnHands`: it fires and swings real items); `Batch85.cs.txt`: `runes`, `blades`, `spells` and `groups`; `Fire.cs.txt`: `fire`; `Mind.cs.txt`: `mind`, `MindScenes.cs.txt`: its scenes; `Fair.cs.txt`: `fair`; `Slot.cs.txt`: `slot`; `Shock.cs.txt`: `shock`; `Fruit.cs.txt`: `fruit`; `Blows.cs.txt`: `blows`; `Anchors.cs.txt`: `anchors`; `Batch84.cs.txt`: `driller`, and the tail of `naga`; `FacilityScenes.cs.txt`: what `--only facility --record` plays.
- `Recorder.cs.txt`: the flat field, the stand-in's moves (it dodges each attack the way a player would) and the set scenes: king, event,
  chariot, gas, gun (The Shitgun), boxer (the Beat-Boxer).

They end in `.txt` so that the mod's own project never compiles them; `run.py` copies them out.
