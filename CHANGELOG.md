# Cogpunk changelog

Every update batch raises `version` in `build.txt` and adds an entry here, newest first: a content batch the minor number,
fixes and tweaks only the patch (user, 2026-11-26: "every following update batch and implementation should increase the
version of our mod so we keep traceability for updates"). Balance rows: `docs/balance/*.csv`; proofs: `docs/media/`.

## 0.60.0 (2026-12-20)

- **Hypercritical** converts a player's crit chance above 100% into a chance for a stronger crit with a gleaming red damage number.
  A Hypercritical deals 1.5 times the corresponding normal critical damage. The visual replay is
  `docs/media/2026-12-20_combat-hypercritical.gif`.
- **Ice Skates** can be crafted at an Anvil with 5 Iron or Lead Bars, 3 Silk, and 10 Ice Blocks.
- **Usefull Pets** reveals after 10 reforges and costs 1 Knowledge Point. The Goblin Tinkerer can give pets and light pets
  accessory prefixes. **Armor+** reveals after 25 reforges and costs 2 Knowledge Points. It extends the same reforges to armor.
  Equip the prefixed item in its functional slot to receive the bonus.

## 0.59.0 (2026-12-19)

- Enemy hits and enemy-fired projectiles can crit for double damage after defense. Regular enemies have 4% crit chance,
  minibosses have 6%, bosses have 8%, and Bezorro has 10%. Each elite tier adds 2 percentage points.
- Scrappy Trunks can roll the **Portable Pylon**. While worn, it offers other players a map destination that follows
  its wearer and uses Universal Pylon rules.
- Nagas drop 1–3 **Naga Scales**. The scales are a material for future recipes.
- Discovering the Junkyard tar pool now reveals the **Tar Tyrant** secret quest for everyone in the world. Its record
  hints at fishing with a Scrapworm, and the quest completes when the boss is defeated. The existing rewards stay.

## 0.58.3 (2026-12-18)

- **Steam Dash** dodges toward the cursor in any direction. The key and horizontal double-tap both use cursor aim.
  A level dash in midair no longer refills wing or rocket-boot flight time.
  The current replay is `docs/media/2026-12-18_mechanist-steam-dash.gif`.

## 0.58.2 (2026-12-18)

- **Horacio** aims all three dash punches at the player, including in midair. Each dash telegraphs its locked direction.
  After the third dash he winds up overhead, slams into the ground, and sends his existing high shockwave both ways.
- His rusted cogs from the burst and flurry ricochet once off terrain before breaking. See the updated
  `docs/media/2026-12-18_boss-horacio-attacks.gif` preview.

## 0.58.1 (2026-12-18)

- **Horacio** has new rose-grey armor, a crimson hood and tabard, and a green soul flame based on the supplied reference
  poses. All 80 frames, the glow layers, and the boss icon use the new design. The rig's fist and emitter anchors follow
  the new poses.
- **Ghedalari Mask** fire trails behind its movement, draws into the crown as the mask dozes, goes out during sleep, and
  rekindles when it wakes. The Shiny upgrade's light fades and returns with the flame.
- Animation previews are under `docs/media/` in the December 18 Horacio and Ghedalari Mask files.

## 0.58.0 (2026-12-18)

- **Horacio's fight remade** around six attacks (user: "lets remake the horacio boss fight and attack animations"):
  - **Ghost cogs** ("first he must allways start by summoning a ghost cog (like the cultists cog that appears when they
    worship) ... every time the boss loses 20% health another ghost cog appears"): after his awakening he raises a hand and a
    ghost cog takes shape over it, the cultists' worship cog in his green soul fire, translucent. It glides to a station
    round him and spins up for 2 s, drawing a line to the player it picked for the last 0.6 s. Then it throws itself at that
    player (100 Expert), bounces once off the ground or a wall, drifts back and starts again, for the whole fight. He summons
    another at 80%, 60%, 40% and 20% life (five at most), and takes turns between players in co-op. A cog cut by a weapon
    skill is summoned again at his next pause.
  - **The run and the grab**: between attacks he runs at his target (contact 104). Sometimes he jumps at a player,
    usually one who is airborne or above him; a mark shows where he will land while he crouches. A player caught in his
    reaching hands is held overhead, then slammed into the ground in front of him for 180. Every landing sends a high
    shockwave each way (96, 100 px tall: wings, a double jump or a high jump clear it).
  - **Fel orb**: he cups his hands at his hip while a fel orb gathers between them, then thrusts it out. It homes,
    slows from 11 to 2.5 px a tick and grows from 24 to 92 px across, then bursts after 2.5 s (130).
  - **Three fel dash punches** (150 each): before each one he coils with a fist back, and a dotted line marks the run. The
    punches alternate fists and leave fel afterimages; a wall stops a run.
  - **Cog burst**: six rusted cogs blast from the grille in his belly in a fan (80 each).
  - **Punch flurry**: he plants his feet and throws ten straight punches, each firing a rusted cog at the target (64 each;
    the fists hit for 110 up close). His rusted cogs give Tetanus.
  - **Shield** ("he should gain 500 shield every time he hits an player"): every hit he lands on a player, from any of his
    attacks, adds 500 shield, capped at a tenth of his max life (3,200 solo Expert). The shield absorbs damage before his
    life, shows on his boss bar and gives him a fel sheen.
  - The jabs and haymaker, the overhead slam, the leaping slam, the shoulder charge, the soul breath and the half-life rage
    are gone, along with the Soul Fire and Soul Eruption projectiles.
  - **Animations**: 26 new frames (the grab's reach and catch, a six-frame summon, a seven-frame fel blast, five dash-punch
    frames, a six-frame flurry); the cog burst uses the soul breath's frames, and the slam's frames carry the grab's slam.
    The sheets hold 80 frames. New sprites: the ghost cog (16 spin frames), the fel orb (12 sizes, 4 swirl frames each), the
    rusted cog (8 frames) and the high shockwave. Every sequence passes `check_flicker` at 0.00%, the new frames pass
    `check_detail`, and `check_sprite` passes on every sheet. The 0.55.0 generator is archived in
    `art/bosses/horacio/previous/`.
- **Every Cog Cultist gives Tetanus** (user: "all cultists should aply tetanus"): by touch (the Assassin's dagger) and with
  their shots (the Archer's arrows and the Mage's spirit cogs).
- Proofs: `docs/media/2026-12-18_boss-horacio-sprite.png`, `-cogs.gif` and `-attacks.gif` (`tools/sim/update_0_58_0_sim.py`).
  The outdated `2026-12-17_boss-horacio-attacks.gif`, `-rage.gif`, `-moves.gif` and `-sprite.png` were deleted, along with
  their sim (`tools/sim/update_0_55_0_sim.py`). The current sim also renders the awakening and death.
  Balance row: `docs/balance/bosses.csv`. Not tested in game.

## 0.57.2 (2026-12-17)

- The first player to discover Coghaven's koi pond or the Metal Cactus reveals **Make a Wish** or **That's Punk**
  for the whole world. Both quests retain their shared completion.

## 0.57.1 (2026-12-17)

- Equipping the **Ancient Ghedalar Gold Bar** in the pet slot summons the Ghedalari Mask. The bar uses its original
  inventory sprite and name. Mask upgrades are saved on the bar and sync with it in co-op, including on reconnect.
  Previously purchased mask upgrades move from the character to their bar.

## 0.57.0 (2026-12-17)

- **Ghedalari Mask** replaces the gold bar from Cultural Treasure. Existing bars become the artifact pet. It follows and
  dozes like the Jade Spirit, turns between front and side poses, and murmurs in a runic speech balloon every three minutes
  it spends awake.
- **Shiny** makes the mask shine brighter than a torch. **Warming**, **Uplifting**, and **Warding** provide the normal
  Campfire, Heart Lantern and Star in a Bottle, and Bast Statue effects to nearby players. The final **Peacefull** or
  **Chaotic** node adds the corresponding candle effect. See the animation in `docs/media/2026-12-18_pet-ghedalari-mask.gif`.

## 0.56.0 (2026-12-17)

- **Cultist Flyer** replaces Horacio's Knight's Oath and its crafting recipe. Every Cog Cultist has a 1% base chance to drop
  a flyer. Read it at night in Hardmode to summon Horacio. The Last Ghedalari sells flyers after the first defeat, and saved
  copies of the Knight's Oath load as flyers.

## 0.55.2 (2026-12-17)

- **Bezorro's pauldron and forward blade** (user: "currently in some of the animations of bezorro his shoulder armor is
  vanishing then reapearing making it visualy disruptive also his sword whould be longer on the animations were he is pointing
  the sword foward"):
  - **Pauldron**: the teal pauldron with the gold rivet on his sword shoulder now keeps one place on the torso in every frame
    and is never covered. Before, the sheathed hilt hid half to three quarters of it in the stances, the walk, the hover and
    above all the crouch and the flying dodge; the sheathe's grip hid it between the marked strokes and after every attack; and
    the sword poses rooted the arm at a fixed spot that ignored the torso's lean, so the pauldron jumped 4-8 px each time the
    blade came out. The sword arm now hangs from under it, and the sheathed hilt turns about the scabbard's mouth so the hand
    stays under the shoulder as he leans (the crouch lowers the hand into a draw stance instead of the shoulder sinking onto
    the hilt).
  - **Blade**: the thrust (`Dash`) and the blink-cut hold (`PostSlash`) show a 40 art px blade (80 px in game; it was 29), the
    length the base sprite's scabbard implies. The other poses keep 29. The sheets' origin moved 16 px right to make room
    (`OriginX` 152 -> 168, cell size unchanged).
  - Gameplay unchanged: the slash waves spawn from the regenerated blade tips (the strike's 2 px and the rising cut's 8 px
    further out). The 0.44.2 generator is archived as `art/bosses/bezorro/previous/make_bezorro_art_2026-12-17_v3.py`.
  - Checks: `check_sprite` on the six sheets, `check_flicker` (Idle 0.17%, Walk 0.37%, Hover 0.00%), `check_detail`,
    `check_hitboxes` and the generator's connectivity gate pass; `dotnet build` 0 warnings, 0 errors. Proofs:
    `docs/media/2026-12-17_boss-bezorro-pauldron-sword.gif` and `.png` (before and after, `tools/sim/update_0_55_2_sim.py`).
    The outdated `2026-12-16_boss-bezorro-sprite.png` and `-intro`, `-moves`, `-attacks`, `-shield`, `-death` and
    `-marked-dashes` GIFs were deleted (`tools/sim/update_0_44_0_sim.py` and `update_0_46_0_sim.py` re-render them from the
    current sheets). Not tested in game.

## 0.55.1 (2026-12-17)

- **Horacio, Co'ghuun Prelate** is an early-Hardmode boss. The Knight's Oath now uses 5 Cobalt or Palladium Bars, 5 Silk and
  10 Rusted Cogs at an anvil. Read it at night in a Hardmode world. Boss Checklist lists him after Queen Slime and before
  the mechanical bosses.
- Horacio has 32,000 Expert life, 24 defense and 104 base contact damage. His Bestiary entry identifies Co'ghuun as the
  eldritch cog god who turned the Ghedalar people into hostile mechs.

## 0.55.0 (2026-12-17)

- **Horácio, the Oathbound Armour** is a new T2 boss built from the user's own sprites (user: "Add a new boss caled "Horácio"
  build perfect animations based on this sprites"). He is a hollow suit of rose-grey plate walked by a green soul flame under a
  crimson hood, with a face of soul light on his breastplate, a spiked pauldron, a cog pauldron and a crimson tabard.
  - **Art**: the user's sheet is a soft downscale with no clean pixel grid, so a plain trace comes out as noise. The model was
    rebuilt on its measured layout and colours at 64 art px tall (128 px in game; new HoracioSteel and HoracioCloth ramps), in
    three parallax planes and a soul-fire glow layer, and posed on a skeleton: 75 frames in 11 sequences (idle, walk, run, jab,
    haymaker, slam, leap, charge, soul breath, awakening, death). The walk and the charge's run follow the user's walking and
    running poses. Every sequence passes `check_flicker` at 0.00% and every frame passes `check_detail`.
  - **Summon**: the Knight's Oath (at an anvil: 5 Demonite or Crimtane Bars, 5 Silk, 10 Rusted Cogs), read at night anywhere. He
    awakens kneeling about 22 tiles to the reader's side and leaves at dawn. The Last Ghedalari sells the Oath after his first
    defeat.
  - **Fight** (Expert): 14,300 life (Skeletron's head and hands +20%), defense 14, contact 70. Between attacks he walks at his
    target, and he never uses the same attack twice in a row:
    - a combo of two jabs (64) and a spiked haymaker (88); his fists hurt only in their strike frames;
    - an overhead slam (80) that sends a shockwave (60) along the ground each way;
    - a leaping slam onto a spot marked in soul fire while he crouches;
    - a shoulder charge (90) that a wall stops short;
    - a soul breath: a fan of five gently homing soul fires (52).
  - **Rage**: below half life he roars, then fights harder. Soul fire erupts along the ground after each slam (70, a 32-tick
    warning), the combo gains a second haymaker, the breath fans seven fires, and his pauses shorten.
  - **Cinematics**: the awakening (the soul fire catches in his hood, he rises and roars, then his title card) and the death (he
    falls to a knee, the flame goes out, the empty armour falls apart and the soul rises from it), both locking the camera.
  - **Loot**: his bag (Expert and Master) holds Rusted Cogs, Silk, Iron or Lead Bars and his coins; Classic drops the same. He has
    no unique loot yet.
  - His boss bar is soul-fire green. Bestiary entry, en-US and pt-BR text.
  - Proofs: `docs/media/2026-12-17_boss-horacio-sprite.png`, `-moves.gif`, `-attacks.gif`, `-rage.gif`, `-cinematics.gif`.

## 0.54.0 (2026-12-17)

- **Cultural Treasure** is a pre-Hardmode quest revealed by the Last Ghedalari's runic dialogue about his people's gold.
  One underground stone block at least 400 tiles away becomes Ghedalar Gold Ore. The Ore GPS can track that block while
  the quest is active. Returning the ore completes the world's Secrets record and gives the player an Ancient Ghedalar
  Gold Bar, an artifact material reserved for future use.

## 0.53.0 (2026-12-16)

- **Wanted: Dead Man Walking** can appear in town after ten zombie kills in the world. The Infernal zombie roams surface
  biomes with two regular zombies. Completing the bounty reveals **You Are Dead (Literaly)!** for everyone in the world.
  Poster preview: `docs/media/2026-12-16_quest-dead-man-walking.gif`.
- **You Are Dead (Literaly)!** costs 1 Knowledge Point and grants 5 percentage points of critical strike chance against
  undead enemies. The Cursed Conductor and the Mechromancer count as both undead and mechanical.

## 0.52.0 (2026-12-16)

- **Wanted: White Fang** is a secret bounty available after the Fundamental Ruins gate opens. Take the poster from a
  townsperson's wall to hunt an albino Infernal Naga Raider and her Naga Mage escort in the Underground Jungle, the
  Fundamental Ruins, or the Underground Desert. Defeating White Fang completes the Secrets record. The bounty has no reward.
  Combat preview: `docs/media/2026-12-16_npc-white-fang.gif`.
- **The Dose Makes the Poison**, revealed by defeating the Emperor Scorpion, lets the researcher inflict poisons on immune
  enemies. It still doubles poison damage on afflicted enemies and on the researcher.

## 0.51.0 (2026-12-16)

- **The Cog Ways** appears in the Combat branch of Ancient Research after the character's first Cog Cultist kill of any kind.
  It costs 10 Rusted Cogs and 1 Knowledge Point after The Basics. Cog-named weapons and loose cog projectiles gain 5% damage
  once per attack. The Bag of Cogs, Cogspring Whip, Cog-launcher and Scrap armor cogs ricochet one extra time.

## 0.50.0 (2026-12-16)

- **Cog Cultists roam Hardmode in pairs, in three kinds** (user: "make so they start to spawn on hardmode on surface and
  underground and allways spawn in 2. they should have 3 variants a mage that casts spirit cogs a archer that shoots arrows
  and a melee that is a bit faster and deals contact damage (small dagger)"). All three wear the Cog Cultist's body and
  animations (0.49.x); the prototype itself never spawns and is now hidden from the bestiary.
  - **Spawning** (`CogCultistSpawnRules`): Hardmode, on the surface and in the underground and cavern layers, day or night.
    Not in the Dungeon, the Temple, the ocean, the mushroom fields, the Aether, a pillar's zone, Coghaven, the Junkyard,
    Westworld or the Fundamental Ruins. Never in water, a town or an invasion, and not on the surface during a Pumpkin Moon,
    a Frost Moon or an eclipse. Each kind weighs 0.025, so about 1 natural spawn in 14 is a pair where vanilla's pool
    weighs 1.
  - **Always two**: every natural spawn brings a partner of one of the other two kinds, on a floor 2-6 tiles beside it
    (`CogCultistVariant.SpawnNPC`, bounded and edge-safe). Statues and commands spawn one, so pairs can't chain.
  - **Worship, then notice**: a pair stands face to face and bows round one shared floating ritual cog (the 0.49.1 visual).
    They break off when a player comes into sight within 24 x 14 tiles, when one is hurt, or when another cultist within
    30 tiles is already fighting. After 5 s with no player within 50 tiles they go back to prayer.
  - **Cog Cultist Mage**: the plain cultist, which always wears the body's latest drawing.
    - It keeps 8-18 tiles away and casts within 26 tiles in sight.
    - Telegraph (45 ticks): it raises both hands, its gauntlets lit, while three spirit cogs gather over its hood one by one.
    - Then it sweeps its arms forward and sends the cogs 8 ticks apart. They deal 80 each and pass through walls, homing
      gently for 0.67 s before flying straight and fading.
  - **Cog Cultist Archer**: carries a recurve bow on every frame.
    - It keeps 7-20 tiles away and shoots within 32 tiles in sight, up to 60 degrees off level.
    - Telegraph (36 ticks): it raises the bow and holds a full draw (level, 30 up or 30 down), the arrow's ember tip lit.
    - Then it looses a straight arrow for 120.
  - **Cog Cultist Assassin**: carries a small brass-hilted dagger on every frame. It runs at 2.0 px/tick (the others walk
    1.35) and hurts by touch for 100, but only once it fights.
    - Within 10 x 3 tiles it crouches for 24 ticks, the blade drawn back and lit.
    - Then it lunges along the ground at 8.5 px/tick for 14 ticks, about 7 tiles, stopped by a wall.
  - **Stats** (Expert, against the wiki's vanilla anchors): Mage 380 life / 12 defense, Archer 420 / 14 (the Skeleton
    Archer's), Assassin 460 / 20 / 100 contact. The Mage and the Archer deal no contact damage. All three share the
    Cog Cultist banner. Rows in `docs/balance/npcs.csv`.
- **Enchanting Residue and the Enchanted Cog** (user: "they should have a chance to drop 1-2 enchanting residue (hardmode
  crafting material) that can be used with 10 rusted cogs to craft a enchanted cog (hardmode crafting material)"):
  - Every Cog Cultist drops 1-2 Enchanting Residue one time in 3: a heap of gilt dust shot with ember that glimmers in the
    inventory and glows on the ground.
  - 1 Enchanting Residue + 10 Rusted Cogs make an Enchanted Cog at a Mythril or Orichalcum Anvil: the Rusted Cog's own gear
    in clean brass, with a burning hub and an ember rune on each quarter of its rim.
- **Art** (`art/cogcultists/make_cog_cultist_variants.py`): it imports the body's generator (`make_cog_cultist_art.py`, read
  only) and adds the bow, the dagger and the attack poses, drawn after the body's finishing pass.
  - Its outputs: the Archer's and the Assassin's sheets with their rig data, the 8-frame Spirit Cog (13 art px, in the
    hostile Ember ramp, spun by its frames), the Cultist Arrow and both items.
  - A later redraw of the body reaches the Archer and the Assassin when this file is run again after the body's generator.
    The Mage reads the body's own sheets.
- Cleanup in the prototype (`CogCultist.cs`, after its agent finished 0.49.1): its worship-grouping loop now has a fixed
  cap of 8 passes (D0). Its summary now names the variants it serves as the body for.
- Proofs: `docs/media/2026-12-16_npc-cog-cultist-variants.gif` (a simulation of both pairs' attacks, timings read from the
  C#) and `2026-12-16_npc-cog-cultist-variants.png` (`tools/sim/update_0_50_0_sim.py`). Not tested in game.

## 0.49.1 (2026-12-16)

- **Cog Cultist walk polish & worship cog** (user: "great but their walk animations are too quick and not smooth. also make so
  while they worship a translucent cog appears slowly spinning on the air () just for visual)"):
  - **Slower, smooth 8-frame walk cycle**: expanded `Walk` from 6 frames (`12` px per stride at `1.6` px/tick = 8 cycles/s) to
    8 smooth glide-stride frames (`WalkStep = 5` → `40` px per stride at `1.35` px/tick = ~2 cycles/s) with 1-art-px per-frame
    boot progression, steady gliding cowl, smooth sinusoidal bell-sleeve counter-swing, and quadratic lower-hem sway (cutting
    walk interior pixel toggles from `44.9%` down to `3.8%`).
  - **Translucent spinning worship cog (`CogCultist_RitualCog.png`)**: pre-rendered 16 crisp 2× rotation frames across `90°`
    (`38 × 38` game px, 8 gear teeth and 4 open clockwork spokes; 1 full `360°` revolution every `6.4` s) drawn translucently in
    the air during `Phase.Worship`, shared in mid-air at the centre of nearby worshipping cultists (who bow towards it like
    vanilla's Moon Cultists round the Mysterious Tablet) or projected ahead and above a lone cultist, fading smoothly when
    disturbed. Purely visual.
  - Proofs updated: `docs/media/2026-12-16_npc-cog-cultist.png` and `docs/media/2026-12-16_npc-cog-cultist.gif`
    (`tools/sim/update_0_49_0_sim.py`). Not tested in game.

## 0.49.0 (2026-12-16)

- **Cog Cultists** (user: "add a new hard mode enemy type called \"Cog cultists\" heu should look like moon cultists but cogpunk
  themed. Make no attacks or spawn location yet, only design and base animations (based on moon cultis animations)"):
  - Multiplane pixel-art design (`art/cogcultists/make_cog_cultist_art.py`, 20 frames across `_Far`, middle, `_Near` and `_Glow`,
    3 death gores and `CogCultistBanner`): a player-scale Hardmode clockwork zealot in gilt-trimmed deep indigo Moon-Cultist
    robes and a swept-back pointed cowl, wearing a tarnished-brass mask with glowing ember lenses, a glowing chest cogwheel
    medallion, a crimson-and-gilt gear-embroidered front stole, wide gilt-cuffed bell sleeves, and an 8-tooth brass ritual
    cogwheel mounted behind its shoulders.
  - Base Moon-Cultist animations and non-attack behaviour (`Content/CogCultists/NPCs/CogCultist.cs`): defaults to a passive
    8-frame Moon-Cultist ritual worship bow and arm-raising chant loop (`Phase.Worship`); once hit, breaks worship into
    `Phase.Alert` using 4-frame guard `Idle`, 6-frame planted-boot robed `Walk` and 2-frame `Air` animations without attacking.
    `SpawnChance` returns `0f` (no natural spawn location yet); Expert stats `500` life / `18` defense / `0` contact damage
    (`NeedsExpertScaling`), localized in `en-US` and `pt-BR`.
  - Proofs: `docs/media/2026-12-16_npc-cog-cultist.png` and `docs/media/2026-12-16_npc-cog-cultist.gif`
    (`tools/sim/update_0_49_0_sim.py`). Balance: `docs/balance/npcs.csv` (`CogCultist`). Not tested in game.

## 0.48.0 (2026-12-16)

- Town NPCs are protected during boss and miniboss fights and hostile events, including the Mech Army invasion. The protection blocks combat hits and damage over time, and the server syncs NPCs that survive other lethal damage.

## 0.47.0 (2026-12-16)

- **Boss health bars for every Cogpunk boss** (user: "make custom stylized health bars for the mod bosses (like some mods do).
  Not convoluted."): one shared design in each boss's colours. A brass pressure gauge houses the head icon, riveted brass rails
  run along the bar with notches at its quarters, and a rounded end cap holds a gem. The fluid is lit like a glass tube, with a
  bright meniscus at its tip. Colours: rust for Trash-Tr0m, tar with an amber sheen for Tar Tyrant, ghost blue for the Cursed
  Conductor, jade for Jadey, the toad's green for the Fungimancer, cactus-flower pink for Mechactus, violet chitin for Bezorro.
  - tModLoader draws them with its own fancy bar from the textures (vanilla's 516 x 348 layout, `art/ui/make_boss_bars.py`), so
    the health-number option and other mods' boss bar styles keep working.
  - `Core/UI/CogpunkBossBar` supplies the boss's head icon (the fallback would have been the Guide's), the life, and, through
    `IBossBarInfo`, a hidden state and a shield. Bezorro's bar stays hidden until he shows himself in his intro, and his shield
    shows over his life as pale steam, with its own numbers, while it is up.
- **Bezorro's marked dashes cut for real** (user: "bezorro should perform a slash animation on the sequencial dodge attack not
  just a straight sword point movement"): each stroke is now an iaido draw. Strokes take turns between his crescent cut (Strike)
  and his rising reverse cut (Rising), smear and all, while he crosses. At each mark he holds the follow-through, slides the
  blade back into its scabbard and coils low at its mouth before the next draw (in-betweens, no snap). The point-first dash
  frames are gone from this attack.
- **His stance slows with the world** (user: "he should be affected by the slow motion aswell (not slowing his attack marking but
  only his animation)"): his logic keeps full speed in his own slow motion, so the marks still land every 0.3 s. His animation
  (the draw stance, his breathing, his wings) now runs on its own clock at the slow motion's speed round him
  (`SlowMotion.SpeedAt`). The same clock drives his idle, hover and flying frames at any other time, so a slow motion that holds
  him no longer leaves his wings beating at full speed.
- **The Emperor Scorpion looks like one** (user: "the infernal elite scorpion should have a darker color (so it looks like a
  emperor scorpion)"): the Wanted poster's Infernal elite now wears glossy black chitin with a teal sheen. Its own sheets, gores
  and dark dust are the Cogscorpion's frames recoloured step for step (`make_cogscorpion_art.py --emperor`). The legs are a shade
  darker; the red lacquer, the jade eyes and the sting's glow are unchanged.
  - Palette change: a new 10-step **Emperor** ramp (violet-black to sea-glass, L* 4 to 81) in `cogpunk.gpl` and `rig.RAMP`. It
    sits under the detail check's interior-lightness floor (L* 21 against 30) on purpose, as asked.
- Proofs: `docs/media/2026-12-16_ui-boss-bars.png`, `2026-12-16_npc-emperor-scorpion.png` (`tools/sim/update_0_47_0_sim.py`) and
  the re-rendered `2026-12-16_boss-bezorro-marked-dashes.gif` (`tools/sim/update_0_46_0_sim.py`). Not tested in game.

## 0.46.2 (2026-12-16)

- Mechactus's pressurized sniper spike kills on a landed hit again.

## 0.46.1 (2026-12-16)

- Mechactus now sits between Jadey and the Cursed Conductor in Boss Checklist. In Expert, he has 9,600 HP, 10 defense, and a hover shield that reduces damage by 35%. Contact and projectile damage are lower, and the sniper spike deals 120 damage before armor.

## 0.46.0 (2026-12-16)

- **Bezorro's marked dashes, a seventh attack** (user: "it trigers a 1.5 second slow mo while he sequencialy marks 4 places next
  to players in numbered sequence (it shows the numbers) then the slow motion ends and he quickly sequentialy dash slashes (0.3
  seconds between dashes) to the marked points one after the other in straight lines dealing high damage to every player on the
  path (use existing bezorro animations when needed)"):
  - He drops into his draw stance and the arena slows for 1.5 s (a slow-motion zone over the whole arena). He keeps full speed:
    he slowed it. Every 0.3 s from 0.2 s in, his eye flashes and a numbered mark (an ember brush ring with 1, 2, 3 or 4 in it,
    `BezorroMark.png`) stamps in 5-7 tiles from a player. Its leg grows in ember from the last point, over the faint band his body
    will sweep. Each mark is the best of 12 spots round the player (spread at least 6 tiles from the others so the numbers never
    pile up, its stroke cutting the player where they stand, never doubling back). The marks follow the players as they move in the
    slowed moment, and with more players they go round them in a shuffled order.
  - Eight ticks after the world is back to speed he strikes: four straight strokes, 0.3 s apart (each 5 ticks long, existing Dash
    and PostSlash frames, the dodge's afterimages). Each cuts everyone his body passes through along its leg (160, Expert;
    `BezorroCut` on one leg, `BezorroCut.SweepHits`). The legs turn gold and pulse faster as their stroke nears, the marks shatter
    as he reaches them, the cuts leave his white and violet trail, then he holds the last cut and sheathes with a click. He hangs
    on his wings at a mark in the air.
  - Core: `SlowMotion.MaxTicks` 60 -> 90 (every other caller asks for 60 or less) and `SlowMotion.ExemptNPC`, a per-NPC exemption
    renewed every tick from the NPC's own update, so his timing never depends on a side's slow motion.
- **Every hit of his ignores 50% of the player's defense** (user: "bezorro should ignore 50% of player defense in every attack"):
  his body, the slash waves, the cuts and the shots he turns back (`Player.HurtModifiers.ScalingArmorPenetration` 0.5; the turned
  shots are marked on the client that turned them, `BezorroTurnedShots`). At 60 defense in Expert a 160 hit now deals 137 instead
  of 115.
- **Never the same attack twice in a row** (user: "He also should never use the same attack twice in sequence"): the roll could
  fall back to the parry when float rounding left part of it unspent, even right after a parry. Now it can only land on an attack
  with weight, and the last one weighs nothing.
- Proofs: `docs/media/2026-12-16_boss-bezorro-marked-dashes.gif` and `2026-12-16_boss-bezorro-marks.png`
  (`tools/sim/update_0_46_0_sim.py`, a simulation). Balance: `docs/balance/bosses.csv` (Bezorro). Not tested in game.

## 0.45.5 (2026-12-16)

- The Fundamental Ruins open after the world defeats any one of the three mechanical bosses. Bezorro's Boss Checklist entry now appears at the first mechanical boss tier.

## 0.45.4 (2026-12-16)

- The Fundamental Ruins open after the world defeats the Destroyer, the Twins, and Skeletron Prime. The wards also block pylon arrivals until all three are defeated. Bezorro's Boss Checklist entry now appears after the mechanical bosses.

## 0.45.3 (2026-12-16)

- Boss Checklist masks secret encounter names and portraits until the character discovers the encounter. The Metal Cactus research record, touching the ruins' stone, and finding a Rainbow Mushroom reveal their respective entries. Prior character boss victories also count.

## 0.45.2 (2026-12-16)

- **Bezorro animation, wing, dodge, and intro polish** (user: "his wings should flap faster and be a bit more thiner like the
  rhino beetle wings. his boddy needs some slight more movement so he does not seem to stiff (seamless boddy leaning and
  position movements, no visual disruptions). Also parry a.d basic slashes have to come from his sheated sword in a diagonal
  bottom -> up motion so it makes more sense. Ensure correct arm motion and no floaty unconnected limbs. when he kills the nagas
  they cant just fade out but actualy dismenber like default enemies. his projectyle dodges also have to be flying dashes not
  normal ground backsteps"):
  - **Slender, rapid-flapping rhino-beetle hind-wings**: reshaped the hind-wings to a slender `3.6:1` veined rhinoceros-beetle
    profile matching `RhinoBeetle` and accelerated the beat from an 18-tick cycle to an 8-tick 4-frame buzz (`WingFlapTicks = 2`,
    and `1` tick/frame during burst dodge dashes; `0.00%` `Hover` flicker).
  - **Fluid full-body motion & gap-proof IK arm chains**: added seamless torso leaning, knee flex, double-bob walk weight
    transfer, shoulder/scabbard counter-swing, and aerial hover counter-pitch across the 49-frame rig (previous generator
    archived in `art/bosses/bezorro/previous/make_bezorro_art_2026-12-16_v2.py`). Rebuilt drawn-sword arms as clamped 2-bone IK
    shaded armor capsules with co-planar `sode` pauldrons and an automated connected-component gate verifying zero disconnected
    pixels across `+-1` art-px parallax on every non-dissolve frame.
  - **Diagonal `bottom -> up` sheath-draw parry and slashes**: `Windup` now coils low at the hip scabbard mouth (`koiguchi`),
    `Parry` whips the blade diagonally upward out of the sheath (`Windup+1 -> ParrySweep -> Guard`), and basic/flurry slashes
    (`Strike` and `Rising`) rip diagonally `bottom -> up` from the hip sheath with tip-locked upward crescent smears.
  - **Winged flying-dash projectile dodges**: projectile dodges during downtime now snap open his carapace and hind-wings and
    launch him into a 2D airborne flying dash (`FlyDodge`, `DodgeSpeed = 10`, `DodgeTicks = 14`) with violet afterimages instead
    of a grounded hop, seamlessly continuing in hind-wing hover while airborne.
  - **Naga intro dismemberment**: `KillHeralds` now strikes each herald Naga with directional knockback and broadcasts
    `NetMessage.SendStrikeNPC` on dedicated servers so every client runs `NagaBase.HitEffect` and flings their `Head`, `Arm`, and
    `Tail` gores and blood apart instead of vanishing or fading; `update_0_44_0_sim.py` now renders the real tumbling Naga gore
    textures in `2026-12-16_boss-bezorro-intro.gif`. Not tested in game.

## 0.45.1 (2026-12-16)

- The Boss Checklist summon pages for Mechactus, Bezorro, and Fungimancer give a generic secret quest hint.
- Boss Cursor can track Jaeger, the Sheriff, and Mechromancer when installed. Cogpunk's full bosses already use the boss head icons that Boss Cursor detects.

## 0.45.0 (2026-12-16)

- Boss Checklist lists all seven Cogpunk bosses, its three minibosses, and the Mech Army at their intended progression steps. Entries include localized encounter hints and use saved world defeats.

## 0.44.1 (2026-12-16)

- **Bezorro redrawn and re-animated at 1:1 scale** (user: "analize and perform a rework/improvement using the exact sprite that
  i provide on this prompt as base model (mas identical as possible) then rebuild/update seamless animation sprites to match the
  updated model ensuring quality and no visual disruptions or glitches. make sure to reinforce the cool motion aspect of the
  attack animation like some impact frames"):
  - **Base model rebuilt 1:1 from the user's reference** (`53 x 84` art px -> `106 x 168` in game, replacing the half-scale
    `27 x 44` art-px reduction from `0.44.0`; previous generator archived in
    `art/bosses/bezorro/previous/make_bezorro_art_2026-12-15_v1.py`): preserves every horn notch, gold crest inlay, fierce
    glowing eye, 3-ribbed silver cuirass, 3-tiered studded teal `sode` pauldron, individual violet gauntlet fingers on hilt and
    scabbard, partially-drawn `iaido` blade gleam, lilac `shimenawa` waist rope and hanging tassels, `kusazuri` tassets, round
    knee guards, teal greaves, 3-clawed feet, and curved dark-violet beetle carapace.
  - **Articulated 48-frame multiplane rig** (`280 x 280` cells in 7 columns -> `1972 x 1972` sheets across `_Far`, `_Wings`,
    `_Shell`, `Bezorro`, `_Near`, and `_Glow`, rotated by 3x EPX edge-preserving transforms with zero blended colours and
    clamped 2-bone IK legs): smooth 6-frame `Idle` breathing (`0.00%` loop flicker), 8-frame planted `Walk` (`WalkStep = 6`),
    6-frame `Hover` with dual veined translucent beetle hind-wings under the lifted carapace, deep `Crouch`, two-handed `morote`
    `Guard` and `Charge`, seamless scabbard-aligned `noto` `Sheathe`, staggered `Stun`, one-knee samurai `Kneel` on his planted
    katana, and 6-frame bottom-to-top light `Dissolve`.
  - **Attack impact frames and motion smears**: 2-stage overhead `Jodan` `Windup` with pre-strike eye glint, tip-locked
    124-degree razor-white and violet crescent smear + blade-tip star flash on `Strike` (`strike0 -> strike1 -> follow`),
    114-degree upward reverse-cut crescent smear on `Rising` (`rising0 -> rising1`), supersonic piercing V-shock cone on `Dash`
    (`dash0 -> dash1`), and horizontal anime cut-wake flash on `PostSlash` (`postslash0 -> postslash1`).
  - **Companion visuals and hurtbox**: `BezorroShield.png` enlarged to `156 x 200` and `BezorroRift.png` to `76 x 180` to fit
    the 1:1 boss silhouette; `BezorroSlash.png` and `Bezorro_Head_Boss.png` sharpened to match; body hurtbox matched to the
    armored body (`48 x 114`, excluding horns and outstretched blade) and Bestiary framing scaled (`0.56` / `0.72`). Gameplay
    stats, damage, life, AI timings, and netcode unchanged.
  - Checks: `check_sprite` passes on all 13 PNGs; `check_flicker` `0.00%` on `Idle`, `0.30%` max (`0.05%` mean) on `Walk`,
    `0.06%` max on `Hover`; `check_detail`, `check_hitboxes`, `check_boss_loot`, and `dotnet msbuild` all pass cleanly.
    Outdated `2026-12-15_boss-bezorro-*` proofs replaced by `docs/media/2026-12-16_boss-bezorro-{sprite.png,intro.gif,moves.gif,attacks.gif,shield.gif,death.gif}`. Not tested in game.

## 0.44.0 (2026-12-15)

A new boss, the Fundamental Ruins' guardian, and three changes (user, 2026-12-15).

- **Bezorro** ("add the boss of the fundamental ruins called "Bezorro" it should be a beetle knight/swordmaster (1.5x player
  size)"): a rhinoceros-beetle samurai in teal and violet plate with a katana at his hip, drawn from the user's own design
  ("use the exact model/sprite i provided as the base sprite"): the reference redrawn at half its cells (54 x 88 in game, 1.5
  times a player), its layout, shapes and colours kept (its colours added to the palette as the Bezorro ramps), every pose
  made by moving its own parts (43 frames: idle, walk, flight, the stances, the cuts, stun, the last bow and its dissolve).
  T5, 31,700 life (Queen Slime's +10%), 26 defense, 100 contact; the "o_bezorro" track.
  - **His wake and his intro** ("he should spawn once the player try to interact with the fundamental stone of the ruin and his
    intro should be two nagas comming from a rift portal (cool effect) to attack the player but then bezorro comes with a very
    quick anime slash (cool effect) that kills both nagas then the battle starts"): a touch on the ruins' sealed Fundamental
    Stone (once a Hardmode guardian has opened the ruins) tears a rift open across the arena; a Naga Raider and a Naga Mage come
    through it at the intruder (real Nagas, no loot); the rift flares and he is through both in one stroke, standing past them,
    blade out, while the world slows; he sheathes, the click, they fall apart; his name. Nobody can be hurt meanwhile. His death
    breaks the stone's shield for good.
  - **Attacks** (one every 1.5 s): (1) a 1 s parry guard: a hit on it deals nothing and triggers a brief slow motion and a
    counter slash wave (150) at the striker; (2) sheathed, 0.6 s marking a Z through his target in ember, then he is at its end
    and everything along it is cut (150); (3) three dashes at his target like the Eye of Cthulhu's (140); (4) a 3 s flurry of 9
    slash waves (96), each at a different player when there are more; (5) while idle, 1 in 5 shots turned back at 70% of their
    speed and damage (he takes half of that hit); (6) blade raised behind a shield of 10% of his life, 4 s of charge with a haze
    that bends the world round him harder and harder, then the path through every player (shown 0.4 s) and an almost instant
    dash along it (230); breaking the shield stuns him 2 s and cancels it.
  - **Between attacks** ("he should have 1.5 seconds of downtime beetween attacks and try to dodge projectiles with some not so
    quick small dashes (brief after image effect like full set ninja armor) while on downtime. if he lands in the air with any of
    his dashes or attacks he keeps flying/hovering with his back wings (like rhino beetles) but if lands on ground or platform he
    should walk. he should not be able to go through walls"): he walks (or, left in the air, hovers on his hind wings under his
    lifted shell), dashes aside from shots that would hit him (violet afterimages), lands when a hover brings him down on a floor
    or platform, takes off when his target is far above; every blink and dash stops at walls.
  - **The arena** ("the arena should be locked during bezorro fight (so players cant leave) and blocks cannot be placed inside
    the arena unless its platforms"): while he fights, a ward of the ruins' light seals the gate and throws back anyone climbing
    out; mirrors, recall and teleport potions, conches and the shellphones are refused, and anyone who ends up outside anyway is
    pulled back (pylons are already refused while a boss lives). No solid block can be placed in the arena, ever (platforms,
    furniture, torches and ropes can); the Compacted House can't be built there.
  - The Last Ghedalari sells the **Rift Sigil** after his defeat (used in the arena, it calls him back the same way). His bag
    (Expert and Master) holds Fundamental Bricks and Runes and his coins; he has no unique loot yet.
- **The Tar Tyrant throws a skull** ("tar tyrant should shoot a slightly homing dodgeable skull (like the weapon he drops)
  instead of a bone volley now (same frequency)"): every 3.5 s its hump heaves and a tyrant skull (the Tar Bone Staff's) flies
  out of its back, rises, then turns towards its target at most 1.5 degrees a tick at 6 px a tick: it follows a player who
  stands, one who keeps running across its line gets past it. 52 damage (the three bones dealt 30 each) and the Tar Plague.
- **Star Platinum's doubled hit no longer stretches debuffs** ("it should not make so debuffs last twice as long it should only
  make so the on hit effects added to a projectile are added twice (like a "heal 3 on hit" or "deal 20% more damage on hit" or
  "aply a spike on the enemy on hit"). in the future i will add more on hit effects. also life steall should count as on hit but
  only if it isnt based on the damage done"): every third weak-spot hit applies each on-hit effect twice: fixed heals and fixed
  life steal (That Hit the Spot's 3, the Jade Demon Glaive's 5, Jade Treatment's, the jade loong's), the weak spot's damage
  bonus, the Cacti Whip's spikes; debuffs last as usual, and life steal that is a share of the damage (the Vampire Knives',
  Spectre's) doesn't count. New on-hit effects read `HitEffects.Times`.
- **The Cog-launcher** ("add bone to the recipe of cog launcher and make it a bit stronger"): 15 Bones join its recipe and it
  hits for 35 (was 31).
- Balance rows: `bosses.csv` (Bezorro; the Tar Tyrant's skull), `weapons.csv` (Cog-launcher: +12.5% against the Muramasa now
  that Bones make it T3), `research.csv` (Star Platinum). Proofs: `docs/media/2026-12-15_boss-bezorro-sprite.png`, `_intro.gif`,
  `_moves.gif`, `_attacks.gif`, `_shield.gif`, `_death.gif` (`tools/sim/update_0_44_0_sim.py`) and
  `_boss-tartyrant-skull.gif` (`tools/sim/tartyrant_sim.py`). Not tested in game.

## 0.43.0 (2026-12-15)

- Efficient Fuel costs 5 Condensed Tar and 10 Bones.
- Scroll over the Ancient Research graph to zoom from 50% to 150% around the cursor. The artifact list keeps its own scrolling.

## 0.42.2 (2026-12-15)

- Efficient Fuel now increases Steam regeneration by 5%.

## 0.42.1 (2026-12-15)

- Efficient Fuel now appears in the Mechanist tab after the player reads the Tar Tyrant's Sticky Pages.

## 0.42.0 (2026-12-15)

- Advanced Container is a Hardmode Steam tank with +25 maximum Steam, +15% Mechanist damage, and +10% Steam regeneration. Combine a Brass Container, Polished Cog, Mechanist Emblem, and one each of the Souls of Sight, Might, and Fright at a Rust Polisher.
- Incense Mace flail attacks now cost 6 Steam. Hellsparkler primary blasts now cost 8 Steam.
- The Hellsparkler bayonet and Bandit's Dream slash share a 5-second cooldown. Their short firing recovery still ends after the swing and its existing pause.

## 0.41.0 (2026-12-15)

A new Mechanist weapon, and the Mechanist's third path: summons (user, 2026-12-15).

- **Cogspring Crossbow** ("add a new mechanist weapon called "cogspring crossbow" crafted with rusted cogs tarnished brass and
  chain. it should shoot a high speed arrow (consumes arrow) and cost 12 steam per attack. it should have a 32 use time deal 37
  damage (+arrow damage) and 8% base crit"): a brass steam crossbow whose steel bow ends in two cog cams, the Cogspring Sword's
  ranged sibling. It fires the arrow you load at 16 plus the arrow's own speed (the Cogspring Bow's is 9), from the drawn bolt;
  37 damage plus the arrow's, a shot every 32 ticks, 12 steam a shot, 8% base crit (the user's, over the Orange step's 7%:
  `Core/Combat/IFixedBaseCrit`). 12 Tarnished Brass Bars, 18 Rusted Cogs and 8 Chains at an Anvil. Backliner counts it. Without
  arrows it doesn't fire or spend steam.
- **Builder** ("add a new node to the mechanist bifurcation (the melee/ranged bifurcation) called "builder" that makes so the player
  summons deal mechanist damage instead of summon damage and all mechanist weapon aply tag effect (10% of the weapon damage) but
  the player only gains half of the minion slots from itens (so if an item gives +1 minion slot it gives only +0.5 instead)"): a
  new node between Frontliner and Backliner, under Superhot, for 10 Demonite or Crimtane Bars like its siblings.
  - A Builder's minions, sentries and their shots deal Mechanist damage: Mechanist bonuses and crits count, summon bonuses don't.
    Summoning items show the Mechanist damage, crit and steam in their tooltip.
  - A Mechanist weapon's hit tags the enemy for 10% of the hit (before defense) for 4 seconds; the Builder's summons add it to their
    hits as a whip's tag does and turn to the tagged enemy.
  - Minion slots from items and buffs count half: one +1 item gives +0.5. A half slot holds half-slot minions (the Mice Bot, the
    Optic Staff's twins); whole-slot minions need a whole slot.
- **Mechanist summons** ("mechanist summons should consume 1 steam every attack and stop attacking when overheated"): each attack
  of a Builder's summon uses 1 steam: a shot as it fires, a body's strikes once every 20 ticks (the Stardust Dragon pays through
  its head). They pay from the tank only: they never overheat you, never pay in mana, and never hold back the refill, so the tank
  still refills between your own bursts while they fight. When the tank can't pay, their attacks fizzle. While you are overheated
  they seize up where they stand, venting steam, until the tank is full again.
- **The fork locks** ("Now picking any of the bifurcation option should lock the others"): Frontliner, Builder and Backliner each
  seal the other two, so each now costs 10 bars (the second was 20). A character who already had both Frontliner and Backliner
  keeps them. Loose Wires opens after any of the three.
- Cogpunk's own summons (the Mice Bot, the Tar Slime's shots, the Ghost Train, Tr0mhead, the Jade spirits) roll their own crit only
  while they deal summon damage, so a Builder's don't crit twice.
- Balance rows: `weapons.csv` (Cogspring Crossbow: -10.0% against the Muramasa, the top of the far-range band), `research.csv`
  (Builder; Frontliner and Backliner). Proofs: `docs/media/2026-12-15_weapon-cogspring-crossbow.png` and `.gif`,
  `_mechanist-builder-summons.gif`, `_research-mechanist-fork.png` (`tools/sim/update_0_41_0_sim.py`). Not tested in game.

## 0.40.2 (2026-12-15)

- Frontliner and Backliner reduce the Steam cost of their respective Mechanist weapons by 5%.
- Firesaw uses 3 Steam for a normal swing and 6 for a fiery swing, up from 2 and 5.

## 0.40.1 (2026-12-15)

- The full Brass armor set now reduces damage taken while overheated by 30%.
- The full Polished armor set now also increases Mechanist damage by 6%.

## 0.40.0 (2026-12-14)

Eight updates (user, 2026-12-14).

- **The Nagas hit harder in their feud** ("make so nagas deal double damage to other enemies and only recieve 50% of the damage
  from other enemies"): a Naga's touches and shots deal other enemies double, and other enemies' touches and shots deal the Nagas
  (and a Naga's shield) half, after defense. Players' numbers are unchanged.
- **Star Platinum** ("make so star platinum works with all vanilla homing projectiles too, not just chlorophyte bullets and book of
  skulls. keep the 50% chance per shot ... Also it should double all on hit effects not just the weak spot hit effects (as we will
  add more contact effect itens on the future)"):
  - Every vanilla homing shot (vanilla's own list of homing projectiles, less minions, sentries, held weapons and cursor-guided
    missiles) has its 50% roll to steer at a mark. Each keeps its own homing: its velocity is turned by the angle between the
    target's centre and the mark around its AI, so it curves at its own rate.
  - Its doubled hit doubles every on-hit effect: any debuff the hit inflicts lasts twice as long, whatever inflicted it (vanilla's
    debuffs, flasks, the Magma Stone, the Deathsting, a future contact item), and other on-hit effects count twice (the Cacti
    Whip's spikes: 6). New contact items get this through `Core/Combat/HitEffects`.
- **Infused Poison** ("now deals 8 damage every 0.5 seconds instead of 1, so it is more dangerous"): 8 life every half second (16 a
  second, shown as 8s like the Tar Plague's), the Raider that bit drinking 16 a second; mana drain unchanged.
- **The Steam Dash** ("should now dont cost steam but have a cooldown of 5 seconds. make so it gives i frames and can go through
  projectiles and enemies (the eye frames end before the ending of the dash, so it isnt broken)"): free, a 5 s cooldown, and for
  its first 8 of 12 ticks no enemy or projectile can hit, so it passes through them; a body met in its last ticks still hits and
  ends it. It still refuses while overheated, and the skill keeps its +5 steam.
- **The Dose Makes the Poison** ("should also aply to tar poisoning and infused poison (and other future poison effects aswell.)"):
  every poison now counts (Poisoned, Venom, the Tar Plague, Infused Poison, and any future poison through `CogpunkSets.Poison`),
  double on the enemies you strike and on you.
- **The Cacti Whip can be fished before Skeletron** ("its kind of a secret weapon so it makes sense that it is stronger, like the
  shark pickaxe being stronger than other pre hardmod pickaxes"): from a world's start, same odds.
- **Deathsting** ("too rare, make it 1 in 10"): 1 in 10 from Cogscorpions (was 1 in 25).
- **The Fundamental Ruins' water is light cyan** ("add a light shader cyan color to fundamental ruins area water so it looks a bit
  different from regular water"): its own water style, waterfall, drips and splashes in a new light cyan ramp (RuinsWater, added
  to the palette) while you are in the ruins; a water fountain still wins.
- Balance rows: `npcs.csv` (the Nagas, the Cogscorpion's drop), `hazards.csv` (Infused Poison), `research.csv` (Steam Dash, The Dose
  Makes the Poison, Star Platinum; the Steam Dash row's unquoted comma fixed), `weapons.csv` (Cacti Whip, Stingwhip),
  `accessories.csv` (Deathsting). Proofs: `docs/media/2026-12-18_mechanist-steam-dash.gif` (`tools/sim/steam_dash_sim.py`),
  `_biome-ruins-water.gif` and `_accessory-star-platinum-homing.gif` (`tools/sim/update_0_40_0_sim.py`). Not tested in game.

## 0.39.0 (2026-12-14)

- The Star of Honor's weak spot starts wearer-only. Its new artifact chain adds Blind Spot, That Hit the Spot, Shared Honor, and the mutually exclusive Bad Cop and Good Cop upgrades, followed by Shining Star and Star Platinum.
- Good Cop adds two stars that seek different enemies when possible. Shining Star bursts within eight tiles on a weak-spot kill and grants Honored. Star Platinum doubles every third qualifying hit and can steer supported homing shots toward existing marks.
- Holy damage bypasses defense and damage reduction and uses light-violet combat text.

## 0.38.0 (2026-12-14)

Eight updates and additions (user, 2026-12-14).

- **The Nagas fight other enemies** ("naga enemies should also attack other non naga enemies since they are territorialist, but
  priotitize the players if possible. Other enemies also attack nagas"): with no living player within 50 tiles, a Naga goes for
  the nearest other enemy within 30 tiles (the Raider runs and lunges at it, the Mage keeps its distance and casts its orbs at it;
  the barrier stays for players); a player within 50 tiles is always the target. Every touch between a Naga and another enemy
  strikes whichever has contact damage, both ways (vanilla's NPC-on-NPC hit: knockback 6, a 30-tick cooldown, no player credit),
  and an enemy's shots hurt the Nagas they pass through as the Mage's rays hurt other enemies (once per enemy every 10 ticks).
  Bosses, mini-bosses, critters, town NPCs and body parts stay out of it. The Mage's lightning shield now guards only Nagas. The
  ruins' beetles hunt the Nagas the same way while no player is near (`NagaFeud`).
- **Armored Beetle** ("a variant of the rhino beetle with some armor plates ... should spawn on the fundamental ruins. it should
  have 50% chance to reflect ranged projectiles (it only takes 50% of the damage from the reflected shot) and a bit more armor than
  the original"): the Rhino Beetle under riveted steel lamellae with gilt rims, a steel cap and horn collar, a glyph glowing the
  ruins' violet; 55 defense (the beetle's 45), everything else the Rhino Beetle's. Half the ranged shots that vanilla's own
  reflection can turn (arrows, bullets and the like) glance off: it takes half that hit and the shot flies back at its shooter at
  half damage. Hardmode, in the Fundamental Ruins only (weight 0.4, at most 2 at once); its own banner.
- **Cacti Whip** ("a small chance to be fished from the oasis ... (the chance is lower when one has already been fished). it
  should be as strong as tar whip and shoot cactus spikes when hitting an enemy"): the Tar Whip's numbers (35 damage, +7 tag);
  each of the first three enemies a lash strikes sheds three cactus spikes on through it (30% of the lash's damage each). Fished
  from the Desert's surface water after Skeletron: 1 in 30 catches, 1 in 150 once one has been fished in the world.
- **Tarnished brass armor needs bones**: the Brass Helmet, Chestplate and Greaves take 10, 20 and 15 Bones beside their bars.
- **The Tyrant Cape drips tar**: a glossy run of tar slides down the cape, beads under its hem, stretches and falls, splashing
  where it lands (visual only, every client; the cape's dye and light). The static drip the cape's frames carried is gone.
- **Deathsting** ("a new rare drop from cogscorpion ... an accessory that makes so all user attacks aply poison. but also it
  should be a material to craft two weapons"): 1 in 25 from Cogscorpions; worn, every hit of every class poisons for 5 s.
  - **Stingwhip** ("as strong as tar whip and cause poison, it should also deal 50% more damage when hitting with the tip"): the
    Tar Whip's numbers, 4 s of poison a lash, +50% when the lash's tip strikes.
  - **Stingspear** ("aply poison and when hitting with the tip it deals 50% more damage, same moveset as "tetanus" spear (also
    the charged attack)"): the Tetanus's moveset and numbers (27 damage, out and back, the x5 charge), 4 s of poison a hit, +50%
    when its point strikes. The lance moveset now lives in `Core/Combat/ChargedLanceProjectile` (the Tetanus is unchanged).
- **Cogscorpions only after Skeletron.**
- **Wanted: Emperor Scorpion** ("another "wanted" quest ... make it a pattern since we are gonna add more of this quest tipe"): the
  Wanted quests are a pattern now (`Secrets/Wanted/WantedQuest`: a quest names its flags, its poster's portrait, its places and
  its target; `WantedPosterSystem` does the posters, the dawn rolls, saving and syncing for all). Once the world has seen a
  Cogscorpion die, a poster with a scorpion's portrait can go up on a townsperson's wall; taking it down gives the world the quest
  and the Emperor Scorpion (an Infernal Cogscorpion) roams one of eight places a day. Its death completes the quest and reveals
  **The Dose Makes the Poison** (2 knowledge points): Poisoned and Venom on enemies you strike deal double damage, and your own
  Poisoned, Venom and Infused Poison deal double to you. The first quest keeps its saves (its flags and keys by their 0.16.0 names).
- Balance rows: `weapons.csv` (CactiWhip, Stingwhip, Stingspear), `accessories.csv` (Deathsting), `npcs.csv` (ArmoredBeetle,
  EmperorScorpion, the Cogscorpion row's biome corrected), `armor.csv` (Brass), `research.csv`. Proofs:
  `docs/media/2026-12-14_npc-armored-beetle.gif`, `_weapon-desert-whips.gif`, `_weapon-stingspear.gif`,
  `_armor-tyrant-cape-drips.gif`, `_items-0-38-0.png` (`tools/sim/update_0_38_0_sim.py`).

## 0.37.5 (2026-12-14)

- Lava Slimes no longer spill lava when they die.
- The Cogspring Sword recipe now consumes one Flintsword with the existing ingredients.
- Nearby Mech Army invasions use Trash-Tr0m's music.

## 0.37.4 (2026-12-14)

- Jadey can be summoned before Skeletron, either at the sealed Jade Vault or with Jade Incense for a rematch. Her increased stats remain in effect.

## 0.37.3 (2026-12-14)

- Tar Whip moves to T4 power with 35 base damage. Jade-shaper Whip rises to 36 base damage.
- Jadey now requires Skeletron's defeat. Her solo Expert life rises to 16,500, defense to 16, rope dart damage to 100, and jade laser damage to 32 per beam.

## 0.37.2 (2026-12-12)

- **The Nagas redrawn** (user: "rework the design to match the prompt model as close as possible as a base model and then
  redesign/rebuild the animation frames to match. Ensure good quality and no visual disruption, glitches or cropping. dont
  change any other propperty of the enemy this is a visual update"): a new base model rebuilt pixel for pixel from the
  user's reference (52 x 61 art px, 104 x 122 in game, in the Cogpunk palette): the jutting cobra snout and glowing eye, the
  swept mauve hood with its ribbed tan inside, the segmented throat and chest with three glowing bars, bare shoulders with
  gold arm bands and wrapped bracers, the V belt with its gem, the long gold-bordered tabard with a glowing crystal,
  digitigrade legs in greaves, and a tall S-curved tail. It is rigged in 17 parts over the far, middle and near planes and
  posed by edge-preserving rotation (no blended colours); every frame is rebuilt: idle, walk (a 6 px planted step), the
  Mage's cast with an open conjuring palm and the Raider's coil, two-claw leap, raking strike and skid. Gores and banners
  redrawn from it. Stats, hitbox and behaviour unchanged.
- **The lightning shield round a Naga** (found in the release check: the new art reaches well past the 40 x 84 hitbox, so
  the hood, the tail and the leaping head poked out of the bubble): round a Naga the bubble is now drawn round its whole
  sprite, the ellipse the art generator measures over every frame (`NagaRigData.Bubble*`: 164 x 174, one size so it never
  jumps); other enemies keep the hitbox-sized bubble. The shield's hitbox is unchanged.
- Checks: `check_sprite` passes on every sheet, gore and icon; `check_flicker` 0.00% on every sequence; `check_hitboxes`
  passes (noting the art is over twice the hitbox's width: the tail); `check_detail` in band (the Raider's neighbour
  contrast, 32.3 against a 16-32 target, is a warning). Proofs regenerated in a wider hall so the Mage's tail stays in
  frame: `docs/media/2026-12-12_npc-nagas.gif` / `.png`.

## 0.37.1 (2026-12-12)

- The Fundamental Ruins' Nagas are stronger than typical post-mechanical-boss enemies. In Expert, the **Naga Mage** now has
  1,280 life, 34 defense, and 112 damage per lightning ray. The **Naga Raider** goes from 800 to
  1,480 life, 34 to 40 defense, and 110 to 160 contact damage. The Mage now gets the normal life multipliers for Expert
  and Master, which Terraria was skipping because its contact damage is zero.

## 0.37.0 (2026-12-12)

The Fundamental Ruins get their own enemies: the **Nagas** (user: "Nagas are the ancestrals of the lizhard and are serpent
ancestral warriors with great magical affinity and resistance due to their magic absorbing scales. They are comming to the
present world through time distorting propperties of the ruins fundamental stone. They are very territorialists and devout
to their queen."). Hardmode only, in the ruins only; the ruins' spawn rule now keeps them in its pool.

- **Both Nagas** ("50% magic resistance and resist most debuffs (except tar and tetanus), they should be 2x the player in
  size"): magic hits deal half; every debuff of every mod is refused except the Tar Plague and Tetanus (whip tags still
  land); a 40 x 84 box and a 112 px sprite, modelled on the user's reference (cobra hood, ridged tan throat, gold pauldrons,
  bracers and belt, the dark panel with its jade gem, digitigrade legs, the curling tail). Far, middle and near planes, a
  glow, 18 frames (idle, walk, the action); they shimmer in through the stones' time distortion. Banners at 50 kills.
- **Naga Mage** (760 life, 26 defense, no contact damage; targets through walls): far off, it conjures a **lightning orb**
  that charges, then fires three rays (vanilla's Storm Spear bolt, 80 each in Expert, through walls), each after a 20-tick
  aim line. Within 30 tiles it raises a **barrier** between itself and its target, floor to ceiling, with the ruins' ward
  look: 500 life, gone after 8 s, players thrown back from either side. Once in its life it puts a **lightning shield** on
  another enemy nearby (a Naga first): a 700 life bubble that takes every hit meant for the ally, whose touch deals 80 more.
- **Naga Raider** (800 life, 34 defense, 110 contact): runs its target down and lunges: a 24-tick coil with a hiss, then a
  leap that lands just past the target. The lunge lays **Infused Poison** for 6 s: 8 life and 8 mana a second, mana refill
  held, and the life it takes heals the Raider (the server learns who bit from one validated message).
- **Shaders** (user: "aply shader effects when necessary (coolnes purpose)"): `NagaStorm.fx` draws the orb (a core, banded
  halo and zigzag bolts reaching out as it charges) and the shield (a film, a rim and bolts crawling under it, flaring on
  hits); the barrier uses the ruins' `RuinsWard` shader. Both checked through tModLoader's own FNA.
- **Tools**: `check_hitboxes.py` follows a size set in a base class (the Nagas share `NagaBase`); the naga generator evens out
  one-frame colour pops so every sequence passes `check_flicker.py` with 0.00%.
- Balance rows: `docs/balance/npcs.csv` (NagaMage, NagaRaider, NagaBarrier, NagaShield), `docs/balance/hazards.csv` (Infused
  Poison). Proofs: `docs/media/2026-12-12_npc-nagas.gif` / `.png`.

## 0.36.2 (2026-12-10)

- All seven vanilla gem robes, the Jade Robe, and the Rainbow Robe can substitute for the chest piece of a Terraria mage
  set or Cogpunk's Tyrant set. Equip the matching head and legs to get the original set bonus with the robe's own stats.
  Wizard Hat and Magic Hat still give their usual two-piece bonuses.

## 0.36.1 (2026-12-10)

- **Fellflame Glaive** (user: "should only shoot the beam when infused, without infusion it should throw like the others"): it
  throws its glaive when not infused (Throw Proficiency, the fan and Fell Link work as on the other forms) and fires the jade
  beam only while infused. The tooltip shows both.
- **Fell Link** (user: "should not activate on beam only on throw"): it only teleports to a thrown glaive.
- **Glaive node damage** (user: "hardmode nodes should increase damage by 10 instead of 4, and the transformation should
  increase in 20"): +4 for Throw Proficiency, Terapeutic Stones and Lapidate; +10 for Fell Energy, Fell Link and the Curse of
  the Fell Omen; +20 for the Jade Demon or Fellflame Glaive. 36 base, 98 with every node.
- **Transformation reach** (user: "verify if you increased the range since you increased the size"): it hadn't been; the bigger
  blades' tips went past the hits. Each form now cuts as far past its tips as the base glaive does (x1.19, +18 px), with its own
  phantom slash drawn at that reach, and its thrown glaive hits with a 120 px box (96 for the base).
- Preview regenerated: `docs/media/2026-12-10_weapon-jade-glaive-forms.gif` / `.png`.

## 0.36.0 (2026-12-10)

- **Jade Cursed Glaives damage** (user: "the initial base damage of the weapon should be 36 and it should increase in 4 points
  every unlocked node"): 36 base (41 before), +4 for every node of its research chain, up to 64 with all seven. Fell Energy's
  flat +25 is replaced by this rule, so a character with the first four nodes goes from 66 to 52.
- **Fell Energy's slashes** (user: "decrease the size of the slash projectiles (also make them cooler, and make so they pierce
  once) to match the phanton slash effect"): the infused swing's crescent is now pixel art in the phantom slash's own style
  (fel bands, one bright cutting edge, pointed tips; 32 headings, so it is never rotated in game), two thirds the size (48 px
  across, was 66), with a fading wake and sparks. It pierces once: the second enemy ends it.
- **The throw's fan** (user: "improve the slash fan aura visuals"): three jade crescents chasing round the thrown glaive in its
  own tilted spin plane, turning with it, instead of the old drawn arcs. Same hits.
- **Infused glow** (user: "when the glaive is infused it has a cool faint shader glow on the blades"): a new shader
  (`JadeGlaiveGlow.fx`) gives the blades a faint halo and a band of light sweeping across them while infused, on the swings
  and the thrown glaive. Checked through tModLoader's own FNA.
- **New research nodes**, the end of the glaives' chain:
  - **Jade Demon Glaive** or **Fellflame Glaive** (2 Knowledge Points and 10 Ectoplasm each; a fork: the other is sealed for
    good). Each transforms the glaives into the user's design (name, inventory icon, swing and throw sprites, research icon),
    keeping the 3D swing.
    - **Jade Demon Glaive**: when a hit lands on a jade-cursed enemy, every other cursed enemy within a screen of it takes 50%
      of that damage. Every hit steals 5 life (through vanilla's life-steal limit). The throw passes through terrain.
    - **Fellflame Glaive**: hits inflict Cursed Inferno, infusions last 2.5 seconds longer, and while infused the right click
      fires a quick jade beam instead of the throw: 45 tiles, pierces one enemy, triple damage to enemies turned to jade,
      recharging in 0.6 seconds. Fell Link teleports to where the last beam stopped.
  - **Curse of the Fell Omen** (3 Knowledge Points and 20 Solar Fragments; after either fork): while infused you burn with
    Cursed Inferno even if immune; when the infusion ends you heal 5% of all the damage you dealt during it.
- **No steam for non-Mechanist weapons** (user: "remove the steam cost for every weapon that isnt a mechanist class weapon"):
  the Jade Cursed Glaives' throw, the Bandit's Dream's slash, the Tar-Shower's charge and the Sheriff's Revolver's fan are
  free. Mechanist weapons keep their costs (the Hellsparkler's slash too).
- **Palette**: two ramps from the user's references, Olive (the demon glaive's horns) and Fellfire (the fellflame glaive's fire).
- **Art pipeline**: `art/bosses/jadey/make_glaive_forms_art.py` traces the two references (cached in `glaive_forms_trace.txt`)
  and renders the forms through the base glaive's own 3D swing; `make_jadey_loot_art.py` now runs without its gitignored
  reference.
- **Previews**: `docs/media/2026-12-10_weapon-jade-glaive-forms.gif` and `2026-12-10_weapon-jade-glaive-forms.png`. The 0.35.0
  Fell Energy preview showed the old crescent and fan and was removed.

## 0.35.0 (2026-12-10)

- The Jade Cursed Glaives research order is Throw Proficiency, Terapeutic Stones, Lapidate, Fell Energy, and Fell Link. Existing unlocks carry over.
- Lapidate keeps its bonus against petrified enemies and now infuses the glaives after a petrified kill for 5 seconds of 10% more damage and attack speed.
- Fell Energy adds 25 permanent base damage. Infused swings emit a jade cursing slash for 80% weapon damage, and infused throws gain a spinning aura that hits each enemy for 50% once every half second.
- Fell Link adds an unbound control to teleport to the thrown glaive and infuse the blades, with an 8-second cooldown.

## 0.34.4 (2026-12-10)

- With Consumerism, finding a Magic Mirror or Ice Mirror permanently adds the reusable Magic Mirror to the Merchant's shop for everyone in that world. It costs 26 gold.

## 0.34.3 (2026-12-10)

- Royal Gel and Honey Gelly now pacify Living Tar. Wearers are protected from slime contact and tar globs, including those from the Tar Tyrant's slimes.

## 0.34.2 (2026-12-10)

- **Jade Behemoth visual & animation rework** (user: "reduce 'bluryness' feel of its current sprite model and rework animations so they are good quality (seamless) and dont cause visual disruption (no curved pixels or cropping animations). also make so its laser is thicker and comes from the middle of his glowing core face"):
  - Replaced the 2×-downsampled JPEG trace with a structured, layered 1× pixel-art model (`144×98` game px, 24 Cogpunk palette colours): crisp selective outlines, 7 beveled Jadestone armor plates with carved meander reliefs, gleaming gold sockets/cuffs/brackets, 6 faceted dorsal Fel-jade crystal pillars, 4 articulated sweeping legs with perspective-stepped 3-clawed paws, and a symmetrical `15×15` recessed glowing core seal.
  - Replaced the 4-frame scanline-cropped animation with 20 seamless articulated frames (6-frame idle breath, airborne leap tuck, 3-frame siege brace charge-up, 6-frame anchored firing loop with hydraulic recoil & plasma pulse, and 4-frame cooldown recovery) with 0.00% loop flicker and no scanline cuts or curved pixels.
  - Added dedicated heavy core-laser sheets (`JadeBehemothBeam.png` at `22` game px tall, `JadeBehemothSpark.png` at `38×38` with brace charge orbs), widened the laser capsule radius (`8` → `12` px) and shader aura (`40` → `68` px), and moved beam drawing over the Behemoth sprite locked to `CoreX + CoreDX[frame]` / `CoreY + CoreDY[frame]` so the beam visibly blasts straight from the middle of the glowing core face.

## 0.34.1 (2026-12-10)

- Doubled the Jade Loong's bite damage from 75 to 150 and the Jade Behemoth's beam damage from 30 to 60 per hit.

## 0.34.0 (2026-12-10)

- **The Jade Coin's chain grows** (user: "add more nodes to the jade coin artifact chain") — five nodes up from Jademancy 2 in
  the Artifacts tab:
  - **Healing Properties** (25 Jade, 15 Crystal Shards; the amounts are my call) — while the Jade Coin's summon is out, +1 life
    regeneration per level of its strongest form: bat +1, beetle +2, golem arm +3, the fourth form +4.
  - **Jade Loong** or **Jade Behemoth** (2 Knowledge Points and 10 Souls of Might, or of Sight) — a fork (user: "one blocks
    when the other is unlocked, then the paths unite on the following node"): the coin's fourth form after the golem arm. Each
    node's tooltip warns that researching it seals the other path, and the sealed one says so.
    - The **loong** (drawn since 0.19.0, now reachable) bites with its whole body and heals 20 for every bite on an enemy turned
      to jade; it lays no curse (user). Its bite goes from 58 to 75 so it is worth more per slot than the arm (my call).
    - The **Jade Behemoth** (new, from the user's reference image) is a jade construct. Its coin bursts over the player; it leaps
      to a spot behind them, lands, braces and holds a jade beam on its target for 5 seconds, then recharges for 1.5 (user). It
      finds targets within 60 tiles ("one screen") and keeps a locked one to 75 tiles. The beam runs to the first block through
      every enemy on it, 30 a hit six times a second, and lays the jade curse every third hit. Its heat carries over from one
      target to the next. If the player gets more than 35 tiles away it turns back into its coin and follows.
  - **Jade Nova** (2 Knowledge Points, 10 Ectoplasm) — a skill on its own key, unbound until set in Settings > Controls (user:
    "has to choose button on mod controll config"). With the Jade Coin's summon out, it bursts a jade shockwave to 20 tiles (the
    elites' aura range). Every enemy the wave reaches turns to jade at once, bosses included, past their wards; a boss's counts
    towards its limit of five. It recharges for 120 seconds (a buff that survives death). The burst is a new shader
    (`JadeNova.fx`), checked through tModLoader's own FNA as the skill asks.
  - **Jade Menagerie** (3 Knowledge Points, 20 Stardust Fragments) — each use of the Jade Coin summons the next form beside the
    others instead of evolving them (bat, beetle, arm, the fourth form, then a bat again), so every form fights at once (user).
    The spirits' cap rises from 10 to 16. Saved as `JadeMenagerie2`: the 0.19.0 node of that name is retired and refunded on
    load.
- **Palette**: a new "Jadestone" ramp for the Behemoth's grey-green stone, taken from the user's reference.
- **Tools**: `tools/compile_fx.py` compiles `.fx` shaders with Windows' own `d3dcompiler_47.dll`, giving output byte-identical to
  `fxc.exe`, which this machine doesn't have.
- **Previews**: `docs/media/2026-12-10_summon-jade-behemoth.gif`, `2026-12-10_research-jade-nova.gif`,
  `2026-12-10_summon-jade-behemoth-frames.png` (simulations: `tools/sim/update_0_34_0_sim.py`; the nova's frames rendered
  through FNA).

## 0.33.1 (2026-12-09)

- **Jade Coin research** — After Jademancy 1, Green Target costs 20 Jade and 1 Life Crystal. Jademancy 2 follows and costs 20 Jade and 25 Bones. Characters keep nodes they already researched.

## 0.33.0 (2026-12-09)

- **Honey Gelly** — Combine Royal Gel and Hive Pack at a Tinkerer's Workshop. Keeps Hive Pack's bee buffs and makes Royal Gel's slimes, ordinary bees, and hornets docile toward the wearer.

## 0.32.2 (2026-12-09)

- Fixed four tModLoader analyzer warnings by naming the existing tile, wall, and projectile ID boundaries.
- The boss-loot check now recognizes the Trash-Tr0m bag's existing custom gold payout.
- Kept the December 7–9 visual previews in `docs/media` and removed older exports. Older changelog entries may still name the previews they originally shipped with.

## 0.32.1 (2026-12-09)

- **Cogspring Whip** — Base damage rises from 23 to 28. Its cogs scale with the stronger lash.
- **Tar Whip** — Base damage drops from 29 to 23 after rounding a 20% reduction. Each lash still applies Tar Plague for 2 seconds.

## 0.32.0 (2026-12-09)

- **Cogspring Whip** — After defeating Skeletron, combine the Cogwhip, 8 Tarnished Brass Bars and 25 Bones at an Anvil. The whip fires one randomly sized bouncing cog for every enemy struck.
- **Smoker Book** — Base damage rises from 36 to 50 after rounding the 40% increase. Steam cost rises from 4 to 5 per cast.

## 0.31.3 (2026-12-09)

- **Just the Tip** — Whip hits that connect with the final segment now get the same 25% damage bonus as spear-tip hits.

## 0.31.2 (2026-12-09)

- **Tyrant armor** — The full set grants 5 percentage points of magic and summon crit and loses the Tar Plague duration bonus. The automatic tar claw scales with both magic and summon damage, counting generic damage bonuses once.

## 0.31.1 (2026-12-09)

- **Cogspring Bow** — Base damage per arrow rises from 18 to 25. The balance-sheet DPS is 150.5, 39.1% above the Handgun. With Wooden Arrows against Musket Balls, the lead is 31.5%.
- **Jade Macuahuitl** — Base damage per slam rises from 52 to 61. The balance-sheet DPS is 108.8, 30.7% above the Muramasa on the same base-hit comparison.
- **Usurper** — Releases a bee every 1.5 seconds in combat.

## 0.31.0 (2026-12-09)

- **Cogspring Bow** (user: "add two new weapons: 1 - "cogspring bow" it should be a evolution of scrappy bow (scrappy bow + brass
  bar + bones) and shoot a sequence burst of 3 arrows per attack (consuming only one)", with a reference render of a gold
  compound bow) — A brass compound bow on two cog cams, drawn from the reference. Each use fires 3 arrows 6 ticks apart, each
  aimed at the cursor as it leaves, then reloads for 14 ticks; only the first arrow is taken (vanilla's own burst, the Clockwork
  Assault Rifle's). 18 damage an arrow, Orange, auto-fire; crafted from the Scrappy Bow, 8 Tarnished Brass Bars and 25 Bones at
  an Anvil (the amounts are my call). Balanced against the Handgun (+0.1%).
- **Jade Macuahuitl** (user: ""Jade Macuhatil" evolution of macuhatil (makuhatil + jade + bones) dealing heavy damage with slightly
  bigger range, aplying jade curse and healing when it hits a jade petrified enemy (10 health per hit). design referance on image
  of the prompt") — The Macuahuitl rebuilt from the reference: jade teeth on a brass and blued-steel paddle, a red-wrapped grip
  with a trailing ribbon, a lotus pommel. 52 damage a slam over 36 ticks (the Macuahuitl's 30 over 25), Orange; its head ends
  88 px from the hand (the Macuahuitl's 79: +11%). Every hit lays a jade curse stack (three turn an enemy to jade, six a boss);
  hitting an enemy already turned to jade heals 10. It doesn't keep the Macuahuitl's first-cut doubling (my call). Crafted from
  the Macuahuitl, 12 Jade and 25 Bones at an Anvil (my call). Balanced against the Muramasa (+11.4%).
- **The Macuahuitls slam** (user: "the macuhatil weapons should use slam attack animation now (like the wrench)") — The Macuahuitl
  and the Jade Macuahuitl now swing as the Metal Wrench does: lifted overhead and brought down to the ground in front, turning to
  the cursor's side as each swing starts, with the wrench's smear, thud and whiff. The slam moved out of the wrench into one
  shared piece (`Core/Combat/SlamSwing`); the wrench plays exactly as before. The Macuahuitl's numbers are unchanged.
- **Screwdriver removed** (user: "remove the screwdriver weapon.") — Its item, thrust, recipe and Combinator passive are gone;
  copies already owned load as unloaded items. Its sprites and proofs were deleted.
- **Usurper** (user: "add a node that reveals after killing queen bee (globaly) called "Usurper" that costs 2 knowledge points and
  makes so every second while in combat the player generates a small bee to attack enemies (same bee of the bee gun, but just one
  per second), the bee should deal 11 base damage and scale with any damage type (so every class can use)") — A new combat node
  beside the other boss teasers, a question mark until the Queen Bee has been killed in the world (or by the character), 2
  Knowledge Points. While in combat (a hit dealt or taken in the last 3 s: my reading of "in combat"; the bees' own hits don't
  count) a vanilla bee flies out every second. Its 11 damage is scaled by the player's strongest damage class (any class, other
  mods' included), with that class's crit chance and armor penetration.
- **Calcified reworked** (user: "the flying bone on kill effect that the skeleton node unlocks should now hover in the air for 3
  seconds and heal the player by 10 health when touched instead of dealing damage to enemies. it should also now come from the
  player when the player takes damage (make security measures so it isnt instanteneouly touched by the player on spawn, to
  prevent instant heal on hit) instead of on enemy kill") — Taking a hit throws a bone up out of the player; it slows to a
  stop, hovers 3 s and heals 10 when grabbed, then crumbles if nobody took it. It deals no damage. Guards: it can be taken only
  0.5 s after the throw and once it has been clear of the player, only below full life, and at most 3 of a player's bones are
  out at once.
- **Mechanist Emblem** (user: "add the mechanist emblem to drop from the wall of flesh (just like all other classes)") — +15%
  mechanist damage, Light Red, sells for 2 gold, like vanilla's four. It joins the Wall of Flesh's own emblem roll (Classic) and
  its Treasure Bag's (Expert and Master), so one emblem still drops and each of the five comes 1 time in 5. It makes the Avenger
  Emblem like the other emblems (5 Souls of Might, Sight and Fright at a Tinkerer's Workshop).
- **Previews**: `docs/media/2026-12-09_weapon-macuahuitl-slams.gif`, `2026-12-09_weapon-cogspring-bow.gif`,
  `2026-12-09_research-usurper-bees.gif`, `2026-12-09_research-calcified-bone.gif`, `2026-12-09_items-0.31.0.png`
  (simulations: `tools/sim/update_0_31_0_sim.py`).

## 0.30.1 (2026-12-09)

- **Golden Hour** — The relative gold critter chance bonus rises from 10% to 50%.
- **Incense Mace** — Restored to 38 base damage.

## 0.30.0 (2026-12-09)

- **Golden Hour** — An Exploration node that costs 1 Knowledge Point after The Basics. Gold critter rolls for the character are 10% more likely, including those from shaking trees and breaking vegetation.
- **Incense Mace** — Base damage drops from 38 to 30 after rounding a 20% reduction.

## 0.29.1 (2026-12-09)

- **The Mechactus Core comes only from the cactus** (user: "the boss should not drop it anymore since it is a artifact
  (only one per world). it now should only drop from the cactus explosion after defeating mechactus") — Mechactus no longer
  drops the core in any case; it only floats out of the Metal Cactus's explosion after his defeat. It can't be lost on the
  way: a drop that fails is tried again, and if the world closes before the dust settles, the cactus grows back and blows
  again when a player next comes near. Worlds where Mechactus was beaten before the core existed get it the same way.
- **Mechactus comes only from the cactus** (user: "mechactus should still only spawn after hitting the cactus with a
  meteorite axe, also if the players loose he should just despawn and need to be summoned again (hiting the metal cactus
  again)") — Striking the Metal Cactus with the Meteor Hamaxe is the one way to call him. The **Meteor Cactus Pod** (the
  Last Ghedalari's Desert refight after his defeat) is removed; pods already owned load as unloaded items. A party that
  loses sees him fly off and despawn as before (every player dead or more than 250 tiles away); the cactus still stands, so
  they strike it again. Once beaten he is gone for that world: the cactus blows up. Striking it while it overheats calls
  nothing.

## 0.29.0 (2026-12-09)

- **Mysterious Map** (user: "make so the misterious map now points to the fundamental ruins instead of westworld") — Its
  arrow now reads the Fundamental Ruins' own saved area. Outside them it points at the nearer of their two entrances (the
  wards' doorways), so the way leads to a door and not into their unbreakable walls; inside, at the sealed gate over the
  arena. Before, any world without a saved map target fell back to a placeholder in the caverns, often Westworld's spot. In a
  world without the ruins the arrow now turns slowly round the dial, lost.
- **The Metal Cactus blows up after Mechactus** (user: "make so the metal cactus explodes after mechactus is defeated, and
  when the smoke of the explosion settles it reveals the mechactus artifact accessory (ensure cool sharder animation for
  this). this scene should happen right after mechactus defeat scene") — Striking the cactus with the Meteor Hamaxe no
  longer chops it down: the meteor lands 12 tiles beside it, away from the striker, and the cactus stands through the
  fight. When the death cinematic ends, the camera glides to the cactus; it heats from grey to glowing, shakes and beeps
  faster for 1.6 s, then blows: a flash, a ring, its metal pieces flying (new gores cut from its own tile sheet) and a
  pixel-art cloud of fire turning into desert dust (a new shader, `CactusBlast.fx`, drawn over everything so nothing shows
  through it). The dust settles from the middle out, the Mechactus Core floats where the cactus stood, and rays of gold
  and jade break out round it. The boss drops the core itself only when no cactus is standing (pod refights, older worlds).
  A scene cut short by closing the world replays when a player next comes near.
- **Secret quest chain, part one: Loot Stolen** (user: "add the first secret quest chain for our mod, one part on pre
  hardmode, and last part on hardmode") —
  - **The Rat Note**: one per world, alone in one untouched Locked Gold Chest of the Dungeon (never a biome chest, never the
    chest holding the Shadow Key). Older worlds get it once, in a chest nobody has unlocked yet. Reading it (a consumable)
    unlocks the quest for the world; its tooltip: "A rat stole your loot! Maybe you can lure and get him". The quest
    appears in the Secrets tab of every character's research.
  - **The lure**: a chest worth 1 platinum or more (coins at face value, items at their sell price) with every player
    within 20 tiles invisible (the Invisibility buff, or vanilla stealth from Shroomite or Vortex armor or the Psycho
    Knife). Held 3 s, it brings the **Rat Thief** (new, 0.75 of a player, drawn from the user's reference) digging out of
    the floor beside the chest. He sneaks over and rummages.
  - **Caught**: hit him within 8 s and he spins on you, stamps and shakes his fist under a bubble of grawlix, then digs
    away and leaves 5 Platinum Coins: the quest is done and part two, **The Rat King** (Hardmode, a later update), is
    unlocked. **Not caught**: he takes the chest's most valuable stack over his head and digs away with it; it is kept
    in the rat's stash (saved, 40 at most) for The Rat King. The lure can be set again 20 s later.
- **Palette**: a new "Rogue" ramp (the rat's dusky violet cloak).
- **Previews**: `docs/media/2026-12-09_mechactus-cactus-reveal.gif`, `2026-12-09_quest-rat-thief.gif`,
  `2026-12-09_quest-rat-thief-frames.png`.

## 0.28.2 (2026-12-08)

- **Mechactus** — The pressurized sniper spike is lethal on a landed hit again.

## 0.28.1 (2026-12-08)

- **Mechactus** — Reduced to 10,687 base Expert HP and 13 defense. The hover shield blocks 50% of incoming
  damage, putting effective HP near 11,221 before defense, about 10% below the Cursed Conductor's 12,468.
  Regular contact and rolling cacti deal 66 Expert damage, minigun spikes deal 42, and the ram deals 135.
  The nuke and pressurized sniper spike deal 134 Expert damage, with the sniper hit now respecting armor.

## 0.28.0 (2026-12-08)

- **Hidden Grotto** (user: "add a new structure for our mod called "hidden grotto" it should allways spawn under the right
  ocean biome ... a long underwater tunel that ends in a grotto under the beach (after the sand layer so no sand falls on
  the grotto). Inside of this grotto there should be a fundamental stone ... Verify for seamless generation with no
  conflict") — A long, water-filled tunnel dives from the right ocean's floor under the shore and rises into a domed grotto
  under the beach, below its sand. The grotto holds a pool, kelp, coralstone and a dais of the ruins' unbreakable brick with
  the fifth Fundamental Stone, the wave sigil (stones 4 and 5 were missing; the wave suits the sea). Every falling block
  over the carving turns to its hardened kind, and solid rock seals the tunnel from dry caves so the sea never drains.
  Generation avoids protected structures, the Dungeon (always on this side in Cogpunk worlds), objects, other liquids and
  dry caves. It joins vanilla's ocean cave only when no other spot fits. Older worlds get the grotto once on load, and
  only in natural ground. The generator was ported to a simulation and checked on nine synthetic coasts.
- **The grotto's Fundamental Stone** (user: "For this fundamental stone shield disable the player has to first defeat duke
  fishroom and then to activate it the player has to give it one of any pet iten") — Its shield falls with Duke Fishron.
  It takes any vanity or light pet's item dropped beside it, and wakes, when its turn in the stones' order comes, as
  Westworld's stone takes a Honeyfin. Its runes read "happy one -> stone".
- **Fundamental Ruins: a Hardmode place** (user: "make so the fundamental ruins are a hard mode intended place now, add a
  shader light (cool repel effect) forcefield that blocks the entrances until a hardmode boss is killed") — A curtain of
  aether light (a new shader, `RuinsWard.fx`) stands in both entrances and throws anyone coming in back out with a ripple.
  It is one-way, so players already inside can leave. The Rod of Discord and the Rod of Harmony can't jump in. The wards
  shatter for good once a Hardmode boss is down: Queen Slime, a mechanical boss, Plantera, Golem, Duke Fishron, the
  Empress of Light, the Lunatic Cultist, Moon Lord, Mechactus or the Fungimancer.
- **Boss life +8%** (user: "increase all bosses health by 8% (except worm bosses and moonlord)") — Vanilla bosses now
  have x1.2096 of their base life (x1.12 before); the Eater of Worlds, the Destroyer and Moon Lord keep x1.12. Damage is
  unchanged. Cogpunk's six bosses gain 8% Expert life: Trash-Tr0m 6372, Tar Tyrant 16988, the Cursed Conductor 12468,
  Jadey 14612, Mechactus 34214, the Fungimancer 113724.
- **Crystal Lizard** (user: "decrease the size of the cristal lizards a bit") — Drawn 14% smaller (hitbox 52 x 20 px), with
  a shaded belly and 2 x 2 dirt clods so the smaller sprite keeps its detail.
- **Preview** — `docs/media/2026-12-08_world-hidden-grotto.png`, `docs/media/2026-12-08_ruins-ward.gif`,
  `docs/media/2026-12-08_mob-crystal-lizard-size.png` (the old lizard proofs were removed).

## 0.27.2 (2026-12-08)

- **Hellsparkler** — Each spark deals 26 base damage, up from 24, and each burst costs 5 Steam, up from 3.
  Its bayonet slash scales to 78 base damage through the existing 3× multiplier.
- **Trapper Chain** — Base Steam cost dropped from 5 to 4 per throw.

## 0.27.1 (2026-12-08)

- **Hellsparkler redesign** (user: "redesign hellsparkler weapon as it is bellow average in quality when compared to other base terraria weapons, also reduce the size a bit") — Redrawn pixel by pixel at `34x16` art px (`68x32` game px, down from `84x42`, ~20% shorter and ~24% trimmer vertically so it sits naturally in the player's hands like vanilla Hardmode guns): angled blued-slate grip with diagonal gilt wire bands, trigger guard and sculpted gold pommel; ornate gilt flintlock lockplate with teal scroll inlay, bezel-set blazing Hellstone gem, upturned steel frizzen and 4-beat animated S-curved striker hammer; deep royal cobalt-violet pressure sleeve under a low-profile slotted steel heat shroud; compact beveled brass furnace lantern cradling a glowing molten hellstone core; cylindrical brass barrel with two diagonal heat-vent louvers (flaring hot on strike) widening into an 8-px trumpet blunderbuss bell; and a forward-sweeping curved steel gunblade bayonet bound under the double gold collar by a tight 3-turn teal cord wrap. Upgraded `HellsparklerSlashTrail.png` (`76x68`) with a richer 5-step Aether-Amethyst phantom crescent and updated `Hellsparkler.cs` / `SparklerLayer.cs` holdout, muzzle and slash pivots. Proofs re-rendered in place: `docs/media/2026-12-08_weapon-hellsparkler.gif`, `docs/media/2026-12-08_weapon-hellsparkler-sprites.png`.

## 0.27.0 (2026-12-08)

- **Hellsparkler** (user: "add a new weapon that is a direct upgrade of the sparkler for hardmode. it should be crafted
  using sparkler + cobalt and hellbars. It should shoot a burst of 5 sparks with a slightly better fire rate (and hardmode
  intended damage) than sparkler and perform a slash with the right click (just like bandit's dream) that destroy enemy
  projectiles and cost 10 steam") — A Mechanist spark blunderbuss with a bayonet, drawn from the user's reference picture
  (`art/mechanist/make_hellsparkler_art.py`): a flared brass barrel, a purple sleeve under a slotted shroud, a gem, a
  glowing hellstone lantern and a teal-wrapped bayonet. Made from the Sparkler, 10 Cobalt or Palladium Bars and 10
  Hellstone Bars at an Anvil. Its flintlock cock strikes like the Sparkler's hammer: each blast throws 5 sparks of 24
  damage in a 30-degree cone every 42 ticks for 3 steam (the Sparkler: 3 of 16 every 48, 2 steam). Right click is the
  Bandit's Dream's slash made with the bayonet: 3x the weapon's damage for 10 steam, cutting down enemy projectiles.
  Balanced against the Breaker Blade (+3.8% at middle range) and the vanilla Shotgun for the spread.
- **Cut explosives still explode** (user: "if a projectile is explosive than destroying with any weapon skill still
  explodes it and deals damage (so the skill isnt too strong)") — When a weapon skill cuts an explosive enemy projectile,
  it blows up where it was cut with its full damage, and the blast always reaches the player who cut it. This covers
  vanilla bombs, rockets, cannonballs, saucer missiles and the Lunatic Cultist's fireballs, the Fungimancer's mushroom
  missile, and the Mechactus cactus nuke, which also throws its 6 spikes. Explosions themselves can no longer be cut. The
  Bandit's Dream's slash now shares one implementation with the Hellsparkler's, with its numbers unchanged.
- **Recipes take either ore** (user: "make so the glass container does not require specifically tin, and could use copper
  aswell. Verify if theres other recipes require only one specifique ore and add the counterpart option") — The Glass
  Container takes any Copper Bar (Copper or Tin). It was the only recipe naming one ore of a pair.
- **Preview** — `docs/media/2026-12-08_weapon-hellsparkler.gif` (bursts, the bayonet slash, a cut spike and a cut cactus
  nuke) and `docs/media/2026-12-08_weapon-hellsparkler-sprites.png`.

## 0.26.0 (2026-12-08)

- **Alarmobô** — Each aura scales with its summoner's summon damage. The extra aura strength has diminishing returns
  and is capped at 25% of the base bonus. At +50% summon damage, one Alarmobô grants 21.6% movement and 10.8% attack speed.
- **Research** — Toxic Spikes follows Penetrating Thorns and costs 2 Knowledge Points. Cactus spikes apply Poisoned for
  2 seconds. Induced Combustion now costs 2 Knowledge Points.
- **Cogwhip** — Early summon whip made with 8 Rusted Cogs and 20 Rope at a Work Bench. It hits for 15 base damage and
  uses the Leather Whip's 4-point summon tag, range and swing speed.
- **Weapon balance** — Tar-Shower base damage rises from 8 to 24. Firework Cannon base damage rises from 30 to 39.
  Cogspring Sword's charged attack deals 20% more damage at every charge level, up to 144 base damage at full charge.
- **Jadey** — Expert base life rises from 12,300 to 13,530. The Jade-shaper Pendant restores up to 50 life when its statue breaks.
- **Preview** — `docs/media/2026-12-08_weapon-cogwhip.gif` shows the Cogwhip using tModLoader's whip motion.

## 0.25.1 (2026-12-07)

- **Jadey boss redesign & animation rework** (user: "implement the Redesign of Jadey boss base sprite and style to the ones i made (the sprites are on this prompt), then adapt/rework all her animations to fit the new jadey design i provided. You can add/build intermediary frames and create more to ensure animation quality and properly and integrate seamlessly to jadey attack animations but has to ensure no visual glitchs and follow the new design for every complementary frame") — Replaced Jadey's base sprite and style with the user's exact 1:1 pixel-art redesign (`53x96` art px -> `106x192` game px; hitbox `84x170` px): jade-beaded top bun, golden tiara with bezel-set brow gem, expressive panda face with eyelashes and rosy blush, charcoal-black qipao with diagonal carmine frog buttons, gold stardust and mint-jade dragon brocade, woven red/dark-jade/gold obi sash and lap tab, long charcoal sleeves with gravity-draped woven brocade cuffs, slender white panda forearms and articulated hands, lotus-crossed legs with white toe-bean feet, and floating carmine-and-gold silk cushion with swaying golden tassels. Registered Jadey's neutral charcoal, carmine, antique gold, and mint-jade shades in `art/palettes/cogpunk.gpl`. Reworked and expanded every boss animation (`49` body frames + `6` far-arm coin-flick frames) with smooth intermediary transitions, foreshortened hip sweeps, overhead spin orbits, outstretched whip throw & follow-through hold, ritual wingspan & ground slam, wide meditative channel, two-finger brow-laser mudra, sculpted closed-lid intro awakening, unified multiplane jade petrification wave, new `Jadey_Head_Boss` map icon, and full-statue gores. Updated `Jadey.Visuals.cs` so both foreground arm planes draw cleanly over her torso without parallax hand-tearing or darkening mismatch. Proofs: `docs/media/2026-12-07_boss-jadey-animations.gif`, `docs/media/2026-12-07_boss-jadey-whip.gif`, `docs/media/2026-12-07_boss-jadey-redesign-frames.png` (removed outdated `2026-11-23_boss-jadey-*` proofs).

## 0.25.0 (2026-12-07)

- **Cak-ti** — Craft it directly at a Work Bench with 20 Cactus and 7 Rusted Cogs.
- **Cactus research** — Collecting Cactus reveals Cactus Handling and its follow-up, Penetrating Thorns. They cost one
  Knowledge Point each. Cactus Handling adds 10% cactus projectile damage and 10% defense from worn cactus armor,
  rounded up across the worn pieces. Penetrating Thorns adds one target to piercing shots and 5 armor penetration.
  Characters that unlocked Mandacaru already have Cactus Handling.
- **Jade Infused Thorns** — The Jade-shaper Manual reveals this two-point node. Every second cactus spike hit on
  the same enemy adds a Jade Curse stack.
- **Second Wind** — At 400 max life, this node becomes visible. Spend one Life Crystal and one Fallen Star to
  respawn with full life and mana.
- **Respawn timer** — Deaths outside nearby boss encounters and active invasions have a five-second countdown.
- **Preview** — `docs/media/2026-12-07_weapon-cakti-piercing.gif` shows a Cak-ti shot with and without Penetrating Thorns.

## 0.24.0 (2026-12-07)

- **Mechactus redesign** (user: "Redesign Mechactus boss based on the video of this prompt (perform frame-analisis to ensure good animation quality) make it as similar as possible. it should be a mecha with Cak-ti minuguns (instead of normal miniguns) and a Cactus nuke missile on its back. Cactus as the plant not the military color. Lower his size in 40%") — Redrawn after a frame-by-frame study of the user's reference animation (design, proportions, colours and timing only; nothing traced): a hunched white-armoured walker with cactus-flower pink lights (new `Bloom` palette ramp), `52` art px tall (60% of v1; NPC box `74x90` px, was `112x156`) with art-matched hit strips. Two **Cak-ti miniguns** (ribbed cactus barrels, brass bands, spines, a blossom, the Cak-ti's oak stock and rusted cog) are arm overlays pre-rendered every `5°`, so every spike leaves a drawn muzzle; the **cactus nuke** (a saguaro with a warhead and a hazard band) rides a rack on the back, launches as the passive missile, and a new one rises into the rack. Animations from the reference: idle breath with back exhaust, a 20-frame heavy shuffle walk with exact root motion, braced firing with a 1 px recoil shudder, barrel spin-up and pink heat, a `0.5 s` overheat vent that now ends Attacks 2 and 4 (guns droop and smoke), crouch-hop-land, steam charge / ram / brake skid, foot-rocket hover inside a pink hex shield, the stagger with sparks, and a death that loops sparks and pink flashes until the back nuke goes off (rings, fire, gores) and leaves a wreck. The shoulder railgun is now the far Cak-ti arm (same `1.2 s` track, `0.3 s` lock, hitkill). Leap apex `250` -> `180` px, hover altitude `112` -> `76` px. Life, defense, damage and attack timings unchanged. Proofs: `docs/media/2026-12-07_boss-mechactus-v2-sweeps.gif`, `-barrage.gif`, `-finale.gif`, `-frames.png`.
- **Mechactus Core (artifact accessory)** (user: "once it is killed it should drop the mechactus artifact accessory that transform the player into a mechactus for 30 seconds or until it breaks (150 health mechactus). The button to activate has to be defined by the player on config") — Mechactus drops it, once per world. Worn, the new *Mechactus Transform* key (unbound until set in Settings > Controls; the tooltip names the bound key) turns the player into a half-size Mechactus for `30 s` or until its `150` plating breaks: dodgeable hits drain the plating instead of the player; left click fires the twin Cak-ti miniguns at the cursor (`16` generic damage, `10` a second), right click launches a cactus nuke (`60` generic damage in a `4.5`-tile blast, then `6` spikes, every `4 s`); no items, hooks or mounts while transformed; `60 s` recharge afterwards. Co-op: the form rides its buff, the guns' aim a small packet, the shots are the owner's projectiles. Its record is in the research table's Artifacts tab. Proof: `docs/media/2026-12-07_artifact-mechactus-core.gif`.

## 0.23.1 (2026-12-07)

- **Last Ghedalari** — His dialogue always displays in Ghedalari runes, including after completing *Who is he?*.

## 0.23.0 (2026-12-07)

- **Mechactus (Tier 5 Desert secret boss — `thats punk!`)** — Striking the Desert's Metal Cactus with a Meteor Hamaxe now calls down **Mechactus** (`31,680` Expert HP, `38` defense, ~4x player height): crashes from the sky like a blazing meteor and ignites its visor eyes for battle, walks deliberately one step at a time during its `2.0 s` downtime and mobile attacks, lobs passive back Cactus Missiles every `4 s` onto an `8`-tile `!` zone (`1.5 s` impact, brief slow-motion gap-read pulse, `6` upper-dome spikes; paused during minigun sweeps and barrages, active during shield hover), fires sequential `120°` bottom-up / `0.7 s` / top-down minigun sweeps, leaps around players dropping `3` bursting Rolling Cacti, spin-charges `1.0 s` into a `3.5 s` `140°` rapid spike barrage with shifting safe corridors, charges `0.8 s` into a full-screen (`1920 px`) steam ram, deploys a pop-up shoulder railgun (`1.2 s` perfect tracking + `0.3 s` locked aim -> piercing hitkill pressurized spike), and at `30%` life hovers on foot rockets inside a `90%` DR shield that shatters after losing `5%` max life into a `3.0 s` ground stun. Completes the `thats punk!` secret quest, regrows the Metal Cactus if the party wipes before defeating him, drops `MechactusBag` + `CactusSchematic`, and unlocks `MeteorCactusPod` at the Last Ghedalari for refights. Proofs: `docs/media/2026-12-07_boss-mechactus-intro-fight.gif` (removed in 0.24.0 with the v1 model).
- **Tar Tyrant 3-attack behind-player teleport** — Every `3` main attacks (`Burp`, `Spit`, `Summon`), Tar Tyrant melts into the ground and regrows `12` tiles behind the targeted player (flipping sides if already behind them). Proof: `docs/media/2026-12-07_boss-teleports.gif`.
- **Fungimancer 3-attack spore-puff teleport** — Every `3` main spells (idle mushroom rain, lasers, and burps excluded), Fungimancer vanishes in a `Fungimancer_Puff` spore cloud and reappears in another clear air spot around the target. Proof: `docs/media/2026-12-07_boss-teleports.gif`.
- **Boss-fight player death slow motion** — Whenever a player is killed while any boss is active, triggers the local slow-motion zone + splatter chime without checking or consuming the critical-kill slow-motion cooldown (`Core/Combat/CritKillSlowMotion`).
- **Boss death cutscenes without defeat labels** — Removed `BossTitleSystem.ShowDefeated` from `BossNPC.UpdateDeath` so boss intros display their title card while death cutscenes play cleanly without text overlays.

## 0.22.1 (2026-12-07)

- Shared chests let players edit different slots concurrently. A server reservation hides one slot while it is being edited. Bulk transfers and crafting from the chest reserve all slots for the duration of the action. The offline chest protocol check passed 10,000 randomized runs with two to four players.
- Unrestricted pylons work without nearby town NPCs. Vanilla biomes retain their matching-pylon rules, and Cogpunk biomes accept any pylon.
- The first Jaeger defeat reveals Steam Dash for everyone in the world, including players who join later. Characters still purchase it with Rusted Cogs and Rusted Metal.

## 0.22.0 (2026-12-07)

- **Unrestricted pylons** (server setting, on by default) — Teleport to any pylon from the map without standing near another pylon. No town NPCs are needed at the destination, and any pylon inside a Cogpunk biome (Junkyard, Coghaven, Westworld, Fundamental Ruins) passes the biome check; danger and early Lihzahrd Temple access still block it. The Merchant always sells every pylon townsfolk can sell; the Universal Pylon once the Bestiary is complete (vanilla's gate). Detour on `IsPlayerNearAPylon` (Core/Hooks/PylonHooks) plus `GlobalPylon` checks (Content/QualityOfLife/UnrestrictedPylons).
- **Shared chests** (server setting, on by default) — Several players can open the same chest and see each other's changes live. The server reserves slots: players can move different stacks at once, a slot another player has reserved is hidden until it is free, and multi-slot actions (Loot All, Deposit All, Quick Stack, Restock, Sort, crafting from the chest) take turns with the whole chest. The server writes every accepted slot itself, refuses writes outside a player's reservation and sends the truth back; an open chest can't be broken. `tools/sim/shared_chest_protocol.py` (directed contention, bulk and switch checks, 10,000 random runs with 2–4 clients) passes.
- **Tar Tyrant** — The pike row covers every tile column (23 stretches of 6 bones) and erupts as a wave from the boss at 1 tile/tick; each bone stands 9 ticks (was 36), so a jump timed 7–18 ticks before it erupts clears it (proof: `docs/media/2026-12-07_boss-tartyrant-bone-row.gif`, `tools/sim/tartyrant_bone_row_sim.py`). The enrage claw kills on hit, its "!" is 1.6x bigger and its warning 72 ticks, was 90 (`docs/media/2026-12-07_boss-tartyrant-claw-warning.gif`).
- **Buff icons** — Every Cogpunk buff icon sits on a vanilla-style backdrop (blue buffs, red debuffs): `Core/UI/BuffBackdrop`. Proof: `docs/media/2026-12-07_ui-buff-icon-backdrops.png`.
- **Jade Coin golem arm** — Idle, it points ahead the way its owner faces instead of hanging down, floating behind and above them so the hand clears their head (`docs/media/2026-12-07_summon-jade-coin-arm-idle.png`).
- **Research: Buffet** (hidden, 3 points) — Revealed and unlockable with every buff station around you; station buffs are kept through death.
- **Rest in Peace fix** — In multiplayer the server dropped the research bits a client sends while joining, so after a rejoin it dropped graves. Join-time syncs are now accepted (`Core/Networking/PlayerStateSync`; also fixes the Cogpunk slot and melee focus after a rejoin).
- **Compacted House / Compacted Bridge** — A valid 10x6 wooden NPC house (51 Wood + 2 Torches at a Work Bench) and 50 wood platforms (25 Wood). Built by the server only where nothing blocks them; never breaks blocks or natural walls; a brass/ember preview shows blocked cells, and a blocked use doesn't consume the item. `tools/sim/construction_sim.py` replays vanilla's room check on the house both ways round: valid housing (`docs/media/2026-12-07_qol-compacted-house-bridge.png`).

## 0.21.4 (2026-12-07)

- **Serene Tear** — Paying for a steam attack with mana triggers Overheat. The player can continue attacking with mana while the boiler vents. Mana-powered attacks delay steam recovery.

## 0.21.3 (2026-12-07)

- **Serene Tear** — Fallback mana cost rises from 5 to 8 mana per steam.

## 0.21.2 (2026-12-07)

- **Weapons** — Bundle of Wands base damage drops from 31 to 27. The Jade-shaper Whip applies Jade Curse on hit.
  The Jade Refractor spends 1.5 steam per firing use. Firework Cannon rockets fly up to 32 tiles and cover three times
  the previous blast area. Possessed Cog base damage doubles to 56.
- **Accessories and curse** — When the tank cannot cover a steam cost, Serene Tear can pay the full cost at 5 mana per steam. Fractional mana
  rounds up to whole mana. Old Plating has a shorter tooltip. Jade Curse petrifies for 2 seconds.
- **Bosses** — Tar Tyrant has 15,730 Expert health. Jadey's coin summons have 20% more health before rounding.
  Jadey spends 0.7 seconds winding up the whip, locks aim 0.3 seconds before release and throws a slower dart.
- **Previews** — Added `docs/media/2026-12-07_boss-jadey-whip.gif`. Re-rendered the Firework Cannon and Jade Refractor previews.

## 0.21.1 (2026-12-06)

- **Rocket Boots** — Restored vanilla flight behavior and tooltips. Flying uses no steam.
- **Firesaw** — Co-op players can see and hear both normal and burning swings. The wielder syncs the swing's duration,
  direction, slash and fire mode.
- **Glass Container** — Craft one with 8 Glass and 2 Tin Bars at a Work Bench. It can still be found in Wooden Chests.
- **Scrap armor** — The helmet grants 5% damage and 5 percentage points of critical strike chance. The chest grants
  20 max mana, 20 max steam and one minion slot. The boots grant a Cloud in a Bottle-style jump with steam jets.
  The set still grants 12% movement speed and periodically throws a bouncing cog while moving.
- **Sword reach** — Flintsword, Macuahuitl, Metal Wrench, Jade Phaseblade, Jade Phasesaber, Firesaw and Cogspring Sword
  reach 10% farther. This includes the Firesaw's burning swing and the Cogspring Sword's charged swing.
- **Previews** — `docs/media/2026-12-06_firesaw-coop-swings.gif`, `docs/media/2026-12-06_scrap-steam-jump.gif` and
  `docs/media/2026-12-06_sword-reach.gif` show the updated effects and blade lengths.

## 0.21.0 (2026-12-06)

- **Bundle of Wands** — Damage rises from 17 to 31 (+80%, rounded) and mana from 25 to 29. The recipe adds the Jade Staff,
  and every cast adds a jade bolt to its five vanilla bolts. Only the diamond bolt pierces. Bundle Up! is visible in the
  gem research chain after Rainbow Robe.
- **Weapons** — Sparkler fires three sparks per attack. The Cogspring Sword's charged attack tracks the cursor and locks
  its aim on release. Cak-ti's seventh embedded spike adds a hit equal to four times weapon damage before defense.
  Macuahuitl rises from 23 to 30 damage. Scrappy Wand's converted sparks deal 80% of the bolt's damage.
- **Westworld** — Brass Bandits, Dinamitroms and Mechanical Bulls gain 25% life, rounded to whole hit points.
  The Sheriff and Cursed Conductor retain their current life. Wanted Bandits inherit the Brass Bandit increase.
- **Secret quest markers** — The Metal Cactus and Coghaven pond draw the shared oxidized marker in the world layer.
  The pond marker sits over the pond's rim.
- **Trash-Tr0m** — His hands can take damage without hurting on contact. Each slam sends a shockwave in both directions.
  Every Trash-Tr0m Treasure Bag contains Old Plating, which reduces damage from mechanical enemies by 10% after armor.
- **Research and economy** — Jogger gives 5% movement speed. Hostile NPCs pay half their base coin value. Cogpunk's fixed
  gold rolls also pay half, using silver for half-gold amounts.
- **Previews** — `docs/media/2026-12-06_weapon-fire-and-cogspring-aim.gif` shows the weapon changes.
  `docs/media/2026-12-06_quest-marker-anchors.gif` shows the stabilized quest markers.
  `docs/media/2026-12-06_trashtr0m-slam-waves.gif` shows the two shockwaves.

## 0.20.1 (2026-12-05)

- **Jade Coin** — The golem arm's damage multiplier rises 20%, from 3.4 to 4.08. A base Jade Coin now gives the arm 61
  damage per laser, up from 51. Beetle ram knockback rises from 2 to 4. Bats and beetles stop at solid tiles and require a
  clear line to their targets. Their long-distance recall places them in open space by the summoner.
- **Jade Refractor** — Base damage rises from 16 to 20.
- **Boss petrification** — Susceptible bosses and mini-bosses can be petrified five times per encounter. The cooldown begins
  when they thaw and runs for 15, 20, 25 and 30 seconds before the next petrification. The Twins share one limit, as do
  the Eater of Worlds' segments and split heads.
- **Last Ghedalari** — Three conversations introduce his youth, the taller adults of his people, their extinct Ghedalar
  gold, and their warrior and spirit-magic traditions. Players who complete *Who is he?* can read the new translations.
- **Verification** — Compiled against tModLoader, checked the boss ward transitions and both language files, and exercised
  Terraria's tile collision at both dash speeds. The collision preview is `docs/media/2026-12-05_jade-summon-wall-collision.gif`.

## 0.20.0 (2026-12-05)

- **Laser effects** — Fixed the beam renderer's client config access and additive blending. Jade Ray, Jade Refractor,
  Diamond Cutter, and the Fungimancer's Rainbow Laser share one bloom batch and capped on-screen lighting. The Jade Ray's
  visible band covers its damage width. The Fungimancer's prism volleys keep their telegraphs and safe lanes.
- **Jade Coin** — The summoned golem arm fires a wall-clipped Jade Ray from its palm. Each shot can damage one enemy.
  Its damage, 40-tick firing interval, artifact crit, and Green Target bonus carry over from the bolt.
- **Coghawk** — The server syncs the side the hawk hovers on. The hawk faces the player from that side and switches sides
  when it crosses far enough past the player.
- **Verification** — C# compile check and an FNA shader render. `docs/media/2026-12-05_lasers-fna.gif` shows the shader
  output. `docs/media/2026-12-05_coghawk-hover.gif` compares the interrupted hover behavior on the left with the fix on
  the right in an offline simulation.

## 0.19.1 (2026-12-05)

A fix (patch number):
- **Make a Wish's light** (user: "the jade coin transforming animation is rendering a blank white square instead of the propper effects"):
  - The cause: the shader worked in the offline simulation but not in the game. tModLoader draws through FNA, whose shader translator (MojoShader) mistranslated the compiled 0.19.0 shader. fxc had built it with real runtime branches (the early returns) plus a "preshader" (the maths that uses the parameters alone), and as soon as the rays came on the quad came out as one flat pale square.
  - Found by rendering the shader through tModLoader's own FNA, outside the game, the way the game's sprite batch draws it. The 0.19.0 build gave the square; the fixed one gives the core, the rays, the ripples, the reflection and the flash.
  - The fix: `art/effects/JadeWish.fx` is rewritten without branches (every choice a select) and compiled with `/Op /Gfa` (no preshader, no flow control). Either change alone already fixed it; both are kept. The look is unchanged.
- **Proof:** `docs/media/2026-12-05_secrets-make-a-wish-shader-fix.png` (the FNA renders, before and after). `2026-12-04_secrets-make-a-wish.gif` still shows the intended look.

## 0.19.0 (2026-12-04)

A content batch (minor number):
- **New content:** the secret quest Make a Wish and the Jade Coin's artifact chain (three nodes).
- **Reworked:** the Jade Coin is an artifact (its sprite unchanged); its spirits grow only through the forms its chain has taught.

- **The Jade Coin, an artifact** (user: "update the jade coin (but keep the design as it is) as now it should be a artifact summon weapon obtained via a new secret quest called "make a wish""):
  - One per world, as the other artifacts: it can't be dropped, trashed or sold, its rarity is the artifacts', and it gets their 8% base crit. The first one a character holds pays a knowledge point and fills its record in the Artifacts tab.
  - Its recipe is gone, and so is the research node that unlocked it (Jade Menagerie): a character who had it gets the knowledge point back as it loads. A coin crafted before this update becomes the world's artifact; a second copy in the same world turns to dust, as for every artifact.
  - It calls only jade bats until its chain teaches more (user: "now jade coin should only summon jade bats until unlocking the other creatures via node upgrades on its artifact tab"): with the bat alone every use calls a new bat; after Jademancy 1 a spirit grows bat -> beetle, then a new bat; after Jademancy 2 bat -> beetle -> golem's arm. The loong is kept for a future node (user: "save the jade loong for future nodes").
  - My call on the numbers: the coin 18 -> 15 damage and the forms' multipliers x1 / x2.4 / x3.4 (hits of 15, 36 and 51). Each form is now worth more a slot than the one before (24.3, 25.9, 27.5 effective DPS a slot against the Imp Staff's 15.6: +56%, +66%, +76%, inside the artifacts' +80%), so unlocking a form never costs damage. With the old multipliers two bats (56.2) would have beaten a beetle (36.1).
- **The Jade Coin's chain** (user: "jade coin artifact node chain: 1 - "jademancy 1" unlocks with 10 jades + any bug critter, and unlocks the jade beetle to be summoned (after a bat). 2 - "jademancy 2" unlocks with 20 jades and a crystal heart, and unlocks the jade golem arm to be summoned (after a beetle). 3 - "green target" costs a knowledge point and makes so jade summons deal 50% more damage to petrified enemies"):
  - **Jademancy 1** (10 Jade and any bug critter): the jade beetle after the bat. "Any bug critter" is read as vanilla's insects, gold ones included (fireflies, lightning bugs, grasshoppers, ladybugs, butterflies, dragonflies, water striders, the stinkbug, the lavafly, the maggot, grubby, buggy); worms, snails, the sluggy and scorpions don't count.
  - **Jademancy 2** (20 Jade and a Life Crystal, my reading of "crystal heart"): the floating jade golem arm after the beetle.
  - **Green Target** (1 knowledge point): the spirits and the arm's bolts deal +50% to enemies turned to jade.
  - The forms are read from the owner's research on every side, so every player sees the same spirits; unlocking a node while the spirits are out regroups them at once.
- **Make a Wish**, a secret quest (user: "it should unlock after the player finds the coghaven pond and completes when a player throws a platinum coin in the pond, which transforms the coin into The jade coin artifact (add cool tranform animation using dinamic shadder light) and completes the quest. The tool tip should give a hint saying "offer your riches""):
  - Found by a character that comes within 10 tiles of Coghaven's koi pond; its node in the Secrets tab says "Offer your riches."
  - A Platinum Coin dropped into the pond's water is taken by the server (one from a stack), and the wish begins:
    - The coin rises out of the water, spinning as vanilla's coins do.
    - Jade light gathers round it: a swelling core, turning rays, ripples running along the water and the light's reflection in it (a new shader, `Assets/Effects/JadeWish`, banded on the 2 px grid). Sparks are drawn in, and its light pulses on everything round it.
    - A flash and a ring of light, and the coin is the Jade Coin. It settles and is put out where it hangs (artifacts float).
    - It takes 200 ticks (3.3 s). Reduce Flashing halves the flash.
  - The quest is then done for the world (a green check) and said in the chat. One wish at a time; once done, the pond takes no more coins.
  - If the world's Jade Coin is already out (crafted before this update), the pond gives the platinum coin back and the quest is done all the same.
- **Proofs** (offline simulations with the real sprites and constants, in `docs/media/`; `tools/sim/update_0_19_0_sim.py`, with vanilla textures read from a scratch folder for the platinum coin, the pond and the icons):
  - `2026-12-04_secrets-make-a-wish.gif`: the throw, the rise, the light, the flash and the Jade Coin, at dusk, with the shader re-evaluated and the tiles' light per tile.
  - `2026-12-04_research-jade-coin-chain.png`: the Artifacts tab with the Jade Coin picked (its chain and Jademancy 1's costs) and the Secrets tab with Make a Wish.
  - The Jade Coin's older proofs stay: its sprite and its spirits' change are unchanged.

## 0.18.0 (2026-12-04)

A content batch (minor number):
- **New content:** artifact research chains (the Jade Cursed Glaives' first, three nodes).
- **Visual reworks:** the Fundamental Stones' shield, the elite auras and the wanted poster's marker.
- **Coghaven fixes:** the gate's bumps, the pagoda's top and a jungle pond.
- **Balance:** the Possessed Cog and the Mechromancer moved to Hardmode, the Glaives' curse reworked, the Star of Honor's weak spot shrunk, the Bandit's Dream's slash cut, and the Scrap Launcher's kick spares a run away from the aim.

- **Star of Honor** (user: "reduce the radius of the "star of honor" damage bonus area so it is harder to hit"): the weak spot's reach 40 -> 24 px, about a third of the area (my call on the size). Its light shows the new reach.
- **Fundamental Stones' shield** (user: "remove the internal lines grid from the shield of the fundamental stones, so they look more like a bubble visualy pleasing shield. Also improve the shield visuals adding shadder light effects and reflection to it (like a mirror reflection, but weaker like water reflection)"):
  - The lattice dome is now a bubble: an ellipse standing on the floor, cut flat there.
  - With the Color or White lighting modes a new scene filter draws it (`Assets/Effects/BubbleShield`, `Content/Secrets/FundamentalShieldFilter.cs`):
    - What's behind it shimmers a little, more towards the rim.
    - The world round it is mirrored through its centre, as a convex mirror would show it: weak, 10% in the middle to 42% at the rim, like the water's reflection.
    - A soap film's rim, its hue drifting round it, and a curved highlight and a glint from the top-left.
  - With Retro or Trippy lighting (where vanilla runs no filters), the redrawn lattice-free sprite shows instead. The two cross-fade as the filter fades.
- **Possessed Cog and the Mechromancer** (user: "make so "possessed cog" is a hardmode drop from mechromancer who should now spawn only on hardmode bloodmoon. Also increase the damage to fit better with the state of the game"):
  - The Mechromancer spawns only in Hardmode Blood Moons.
  - The Possessed Cog: 17 -> 28 damage, Green -> Light Red, sold for 4 gold. My call on the anchor: the Amarok, an early Hardmode yoyo. Its single-target pace is matched (-1.0%); the grind through a crowd stays the Cog's edge.
  - The Mechromancer's numbers went up with it, my call so it isn't trivial in Hardmode: 1500 -> 6000 life, 18 -> 24 defense, soul fire cogs 44 -> 70 (all in Expert). The anchor is the Dreadnautilus, the Hardmode Blood Moon's mini-boss (14000 life, 24 defense, 100 projectile damage in Expert), at 43% of its life since the Mechromancer roams instead of being fished up. Its raised zombies stay vanilla Zombies, as vanilla's own Hardmode Blood Moon keeps them.
- **Bandit's Dream** (user: "reduce damage for the right click of bandits dream weapon"): the slash x4.2 -> x3 (126 -> 90 a hit, about 420 -> 300 a second while the steam lasts). My call on the size: another 30% cut, like the user's own in 0.10.0.
- **Scrap Launcher** (user: "the knockback effect that the player gets from the third shot of the scraplauncher is interrupting the running speed from the player. It should only interrupt if the player shoots in the same direction he is walking (since it pushes back), but if is on contrary directions it should not cancel running speed"):
  - The cause: the kick set the speed outright, so a runner with boots (6 px a tick) dropped to the kick's 3.2. Vanilla then rebuilds speed above walking pace at a fifth of its acceleration (decompiled `Player.HorizontalMovement`), taking about 3 s.
  - Now, running away from the aim, the speed is never lowered: the faster of the run and the kick. Running at the aim or standing, the ball still throws the shooter back.
- **Jade Cursed Glaives** (user: "increase jade cursed blade weapon damage to 41 but remove the 50% increased damage to jade cursed enemies. make so the right click throw also aply jade curse. the weapon should aly jade curse at half efficiency (1 stack every 2 hits) since it attacks fast"):
  - 35 -> 41 damage, and no x1.5 on enemies turned to jade.
  - Slashes and throws both lay the curse, a stack every second hit on an enemy (`JadeCurseNPC.HalfHit`). It's counted per enemy on the hitter's client, so a common enemy turns to jade in 6 hits (3 before).
  - 166.1 effective DPS: +66.4% on the Night's Edge, inside the artifacts' +80%.
- **Artifact research chains** (user: "Now artifact weapons should have their on chain of nodes. When the player selects a available artifact on the artifact tab of the research table, it should bring the selected artifact node chain"):
  - The Artifacts tab shows the tree of the artifact picked in its side panel, among those you carry. An artifact's chain grows up from its record, each node needing the one before.
  - The first chain is the Jade Cursed Glaives' (user: "should only affect this weapon, like an updgrade"):
    - **Lapidate** (1 knowledge point): +20% damage to enemies turned to jade.
    - **Throw Proficiency** (a full set of Ninja armor: hood, shirt, pants): the thrown glaive deals +20%.
    - **Jade Treatment** (1 knowledge point): each hit on an enemy turned to jade heals 5 life; a hit that kills it heals 10.
  - The effects touch only the glaives' own slash and throw (`JadeGlaiveResearch`), so a weapon the Combinator fuses from the glaives doesn't get them.
- **The wanted poster's marker** (user: "rework the design for the exclamation mark for the wanted posters. It is not good quality and it clips under blocks while floating. it should look like a exidated exclamation mark"):
  - Redrawn as oxidised copper, 10 x 20 art (10 x 17 before): a tapered bar over a round dot, crusted in verdigris, with the copper rubbed bare on its top and lit edge, and a glint running down it.
  - The clipping's cause: it was a custom non-solid tile point, which vanilla draws before the solid blocks (decompiled `TileDrawing.DrawCustom`), so a ceiling hid it as it bobbed. It's now a custom solid point, drawn after the blocks.
- **Coghaven** (user: "improve coghaven generation as it has some problems like some bumps on the ground that generates and is visualy disruptive, the top of pagoda tower isnt generating simetrically, and the small pond water should look like jungle waters and spawn with some details (lily pads, water plants)"):
  - The bumps were the gate's plinths, a sloped flagstone mound under each pillar. They're gone; the pillars meet the flat floor.
  - The pagoda's top: the 6-wide cog and its 2-wide mast can't be centred on an odd-width pagoda. They stood half a tile off its middle, the mast on the left two of the ridge's three gilt tiles. The pagoda is now even-width (34 columns, 33 before), every storey, roof and post mirrored about one line.
  - The pond:
    - Its water is drawn as the jungle's while you are in Coghaven (vanilla's jungle style, through `WaterStyleHooks`, which now takes several choosers; the Junkyard's tar is one).
    - Its floor is jungle grass, with vanilla's jungle plants on it (water doesn't refuse them, decompiled `WorldGen.PlaceTile`) and lily pads on its surface (`WorldGen.PlaceLilyPad`: the jungle grass makes them the jungle's).
  - Worlds made before 0.18.0 get the gate and pond fixes once (`CoghavenGardenRetrofit`), only where the old layout still matches exactly. The pagoda isn't touched there: centring it means rebuilding the tower one column wider, which would cut into what players built. New worlds get the symmetric one.
  - The blueprint generator's previous version is in `art/coghaven/previous/`.
- **Elite auras** (user: "rework the aura visual effect of the elite enemies, it is stiff and ugly currently. make it more visualy appealing but not overwelming"):
  - The cause of the stiffness: a dashed ring sprite scaled five times up, in one flat colour.
  - Now a shader (`Assets/Effects/EliteAura`): a thin rim of the aura's colour with two brighter arcs sweeping slowly round it, a soft glow just inside it, and a faint field with thin pulses running outward, clear round the enemy itself. Reduce Flashing stills the arcs and pulses.
  - All auras are drawn in one batch after the NPCs, at most 8 a frame. The old rings remain as the fallback.
- **Proofs** (offline simulations with the real sprites and constants, in `docs/media/`; `tools/sim/update_0_18_0_sim.py`, with vanilla textures read from a scratch folder for the pond and the icons):
  - `2026-12-04_weapon-scrap-launcher-run.gif`, `2026-12-04_secrets-stone-bubble-shield.gif`, `2026-12-04_secrets-wanted-marker.gif`, `2026-12-04_enemies-elite-aura.gif`, `2026-12-04_coghaven-gate-pagoda-pond.png`, `2026-12-04_research-glaive-chain.png`.
  - Re-rendered: `2026-12-04_items-star-of-honor.gif` (the 24 px weak spot), `2026-12-02_research-bandits-dream-slash.gif` (90 a hit), `2026-12-04_coghaven-palace.png` (the new blueprints; replaces `2026-11-26_coghaven-palace.png`).
  - Removed as outdated: `2026-11-11_secrets-stone-shield.gif` (the lattice dome), `2026-12-03_secrets-wanted-poster.gif` (the brass marker), `2026-11-26_coghaven-arches.png` (the plinths).
- Not tested in game: compile-checked only.

## 0.17.1 (2026-12-04)

A fixes-and-tweaks batch (patch number). It fixes the water reflection's deeper-blue rectangles, makes the Star of Honor's weak spot visible and audible and keeps the star out of Trash-Tr0m's suction, adds "Dodged!" to elite dodges, nerfs the Bag of Cogs and shortens the Workshop description.

- **Water reflections, the deeper-blue rectangles** (user: "a rectangle of deeper blue colored pixel that is visible around blocks that are underwater ... verify whats is causing and provide a fix").
  - The cause, measured on the user's screenshot: the patch is exactly the unreflected water colour, (12, 78, 192) against (44, 104, 207) around it, and it fills one sloped sand tile. The map knew only whole water tiles, but vanilla also draws water inside slopes and half blocks and behind any block that touches water (decompiled `TileDrawing.DrawTile_LiquidBehindTile`), seen through the gaps in a block's edge. That water got no reflection: a slope's open half stayed darker than its neighbours, and block edges were speckled. Water under a block also took the block's underside for its surface and mirrored the block.
  - The fix: the map is built in three passes (`ScanColumns`, `LevelCappedWater`, `WriteTexels`).
    - Water inside slopes and half blocks counts as water.
    - Water under a block takes the open surface its column had above that block, or else the surface of the water it joins in the same row (a body's water stands level).
    - Slopes, half blocks and blocks touching water become mixed texels that point at the water beside them. The shader reflects only their pixels whose colour matches that water's, within 0.12 a channel, at the same height or 4 px deeper, so it reflects vanilla's water behind the block and never the block.
    - The waterline has 2 px of slack, because vanilla draws its water in 2 px steps.
- **Bag of Cogs** (user: "nerf bag of cogs damage to 34"): 37 -> 34 (17 to 51 by size). 108.1 effective DPS at the 2.5-cog estimate, +8.9% against Magic Missile: inside the +-15% band now (+18.5% before).
- **Star of Honor, the weak spot made visible** (user: "the lodged star of honor need a sharder light visual queue to show the player the area that has to be hit for the damage increase bonus").
  - A lodged star draws its weak spot with a new additive shader (`Assets/Effects/StarWeakSpot`): a faint lens of gold over the bonus's exact 40 px reach, brighter in bands toward a dashed rim that turns slowly, plus four reticle ticks.
  - Every player sees it. Reduce Flashing stills its breathing and halves its flash.
- **Star of Honor, the hit** (user: "add a diferent sound queue for when the player hits the area so its gives more sensorial pleasure").
  - A shot that earns the bonus flashes the rim, sends a ring out from the star, throws a few gold sparks and plays a new chime: a click, then E6 and B6 a fifth apart, shimmering. The chime is `Assets/Sounds/Weapons/WeakSpotPing.wav`, synthesised by `art/oldbrasstown/make_star_sounds.py`.
  - At most one chime every 6 ticks, however fast the weapon fires. The shooter hears it.
- **Trash-Tr0m's suction and the Star of Honor** (user: "if theres a star lodged in him it gets sucked to the middle of his boddy, redenring it unreachable").
  - The cause: a lodged star keeps its spot on the enemy in its velocity, as vanilla's javelins do (decompiled `Projectile.AI` style 113: `Center = npc.Center - velocity * 2f`). The suction steers every projectile it can eat by rewriting its velocity, so it dragged the star's spot into the middle of his body. It could even eat a flying star.
  - The fix: the suction never takes the star (`CogpunkSets.SuctionProof`), nor anything stuck in an enemy or not moved by its velocity (`ProjectileLoader.ShouldUpdatePosition`). Vanilla's stuck javelins (Daybreak, the Bone Javelin and the like) had the same bug and are fixed too.
- **Elite dodges** (user: "add a "dodged!" for when a elite enemy dodges a attack when it has the dodge bonus effect, currently nothing happens and it just looks like it phased without sound or visual queue").
  - The cause: the dodge returns 0 from `NPC.StrikeNPC` before vanilla's code runs, so no damage number, sound or effect appeared.
  - A dodged hit now pops "Dodged!" in pale steel blue over the enemy, where its damage number would be ("Esquivou!" in Portuguese). It also plays a quick whoosh and puffs a little smoke off the enemy, a small cut of vanilla's own dodge puff (decompiled `Player.NinjaDodge`). Every player sees it.
- **Workshop description** (user: "it should not say heavy details only briefly listing some new mechanics and upgraded progression, also it should say the ammount of itens added ... Also include a image of the reserach menu, new boss, and new area").
  - `description_workshop.txt` and `description.txt` are rewritten short: "+186 new items!" (162 items plus 24 enemy banners), then a brief list of the new mechanics and the upgraded progression.
  - The Workshop description shows the user's three screenshots (Trash-Tr0m, the research window and Westworld). They are saved in `docs/workshop/` and linked from the public GitHub repository, so they appear once that folder is pushed to `main`. The build already skips `docs`.
- **Proofs** (offline simulations with the real sprites and constants, in `docs/media/`; `tools/sim/update_0_17_1_sim.py`):
  - `2026-12-04_water-reflection.gif`, re-rendered as before and after on a shore like the user's: a sand slope under the waterline, a half block, a submerged rock with water under it, a ledge over the water, and gapped block edges with water behind them. The map and the shader are re-evaluated per pixel.
  - `2026-12-04_items-star-of-honor.gif`: the weak spot, hits inside and outside it, and the suction before and after, with Trash-Tr0m's own frames.
  - `2026-12-04_enemies-elite-dodge.gif`.
  - `2026-12-04_weapon-bag-of-cogs.gif`, re-rendered at 34 damage.
  - Removed as outdated: `2026-12-03_items-star-of-honor.gif` (no weak spot).
- Not tested in game: compile-checked only.

## 0.17.0 (2026-12-04)

A content batch (minor number): a new mage weapon (the Bag of Cogs), a new research node (Manamaxxing), water reflections, Tetanus from every rusted cog and every machine's touch, four bug fixes (the prism's confusion, an artifact destroyed on equip, the artifact aura's stray copy, the gun recoil), the Scrap Launcher's kick, the Sheriff Badge's removal and three balance changes.

- **Fungimancer, the prism's confusion** (user: "is lasting after the attack ends but it should end as the attack ends"). The cause: Confused is in vanilla's `BuffID.Sets.LongerExpertDebuff`, so `AddBuff` doubles its time in Expert and multiplies it by 2.5 in Master (decompiled `Player.AddBuff_DetermineBuffTimeToAdd`): the prism's last 8 s became 16. Now each refresh (every 10 ticks) sets the buff's time to the prism's ticks left, so it runs out with the attack. If the attack is cut short (the boss dies, leaves or changes phase), the confusion it gave is taken away at once, unless something else has since given a longer one.
- **An artifact destroyed on equip** (user: the Star of Honor "vanished when i tried to equip, with a duplicated message "turned to dust..." (even though it was the only one that droped on the world), it happened when i tried to drag the item to the accessory slot"). The cause: every tick, vanilla copies the local player's cursor item into inventory slot 58 (decompiled `Player.Update`: `inventory[58] = Main.mouseItem.Clone()`), and the copy keeps the item's Cogpunk instance id. The once-per-world sweep read the whole inventory and the cursor, so an artifact held on the cursor counted twice and the cursor's copy was purged as a duplicate. The sweep has two passes (the world's and the player's own), each able to purge a copy and post the message: the likely source of the doubled text. Both passes now skip slot 58 whenever they read the cursor (`ArtifactSystem.CursorMirrorSlot`). Checked for similar cases: no other Cogpunk code counts items across the inventory and the cursor (the Combinator's alternate-weapon swap touches the cursor but counts nothing).
- **The artifact aura's stray copy** (user: "spawned duplicated one on the item and one away from the item on another place inside a wall"). The cause: vanilla gives scene-filter shaders a `uScreenPosition` shifted by `Main.offScreenRange` (192 px; decompiled `ScreenShaderData.Apply`). The light-bending filter mapped pixels to the world with it, so the bend landed 192 px right of and below the item, while the bloom (drawn in world space) sat on the item. Scene filters now get the view from `Core/Visuals/SceneFilterView` (`uViewTopLeft`, `uViewSize`, zoom included). Checked the other shaders: the prism beams set their own screen position (a sprite batch, not a filter) and were right.
- **Water reflections** (new; user: "Add a optimized water reflection feature to our mod, and ensure no visual disruptive glitches"; `Core/Visuals/WaterReflection.cs`, `Assets/Effects/WaterReflection`). The water mirrors the world above it, a little squashed, rippling slowly, tinted cool, fading with depth and toward the screen's edges.
  - Studied first: KZ Luminous Surge, from the mods the user downloaded. Every frame it detours `FilterManager.EndCapture` and `Main.RenderWater`, copies vanilla's water target and the screen into two extra screen-sized render targets, and its shader searches up the screen for the surface.
  - Ours is cheaper, with no detours and no extra render target. Every 3 ticks the CPU builds a map with one texel per tile over the view plus 4 tiles (about 10 000 tile reads at 1080p, no allocation). Each water tile stores its fill, its depth below its body's surface tile and that tile's fill, so the shader knows the surface at each pixel and does no search. The shader is a vanilla scene filter that reads the scene twice and the map twice per pixel, on the sprites' 2 px grid.
  - No glitches: only water reflects (lava, honey and shimmer never do), nothing is mirrored onto water, it fades out over 7 tiles of depth and at the screen's edges, and it uses its own view mapping (the shift above). It runs only while water is in view and filters can run (vanilla runs scene filters only with the Color or White lighting modes), fading in and out with vanilla's filter fade. A missing shader leaves the water as it was.
  - Client options: Water Reflections (on) and Water Reflection Strength (0.45, 0 to 1). My calls: the 0.45 strength, the 7-tile reach, the 0.9 squash and the tint.
- **Gun recoil** (user: "too exagerated (turning the weapon completely up 90°)"). The cause: vanilla sets a gun's rotation once a shot (decompiled `Player.ItemCheck_Shoot`), but the flip was added to it on every tick of the use, so it piled up: the Sheriff's Revolver's barrel reached about 99 degrees and stayed there until the next shot. Now the flip is an offset taken back off before the next tick (`GunRecoilPlayer.PreUpdate`); a new shot's or a synced rotation is kept. The kicks are gentler too, at most about 10 degrees:
  - Sheriff's Revolver: 5.5 px and 0.30 rad -> 4 px and 0.18 rad.
  - Bandit's Dream: 6 px and 0.26 rad -> 4.5 px and 0.16 rad.
  - Hand-Made Gun: 4.5 px and 0.24 rad -> 3.5 px and 0.15 rad.
  - Cakti: 2.5 px and 0.11 rad -> 2 px and 0.08 rad.
- **Scrap Launcher** (user: "the third stronger attack of the scraplauncher should knockback the player when fired to add more impact. 1,5 block knockback"). The ball throws its shooter back at 3.2 px a tick, away from the aim (not in a minecart), with a short camera punch when Screen Shake is on. On the ground vanilla slows a player who isn't running by 0.2 a tick, and moves them before the item check that fires (decompiled `Player.Update`). So the slide is 3.0 + 2.8 + ... + 0.2 = 24 px, 1.5 tiles: farther in the air (half the slowdown), shorter while running at the target. No damage change.
- **Sheriff's Revolver and Bandit's Dream** (user: "nerf sheriff revolver and badits dream so the ricochet bulets only add 20% damage. the spray skill from sheriff revolver should cost 15 steam now"). A ricochet's hit x1.5 -> x1.2 (the shared Sheriff's Bullet). The revolver's fan 20 -> 15 steam. Their one-target numbers never counted the ricochet (it hits another enemy), so those stand.
- **Sheriff Badge removed** (user: "remove the sherif badge item (the summon weapon). it will not be used anymore"). Removed: the item, its star minion and buff (code, sprites, translations), the Sheriff's drop of it, its balance row and its sprites in `art/oldbrasstown/make_sheriff_art.py`. A badge already in a save loads as tModLoader's unloaded-item placeholder, which does no harm.
- **Law Boots** (user: "should give 20% chance to not consume instead of 10%"): 10% -> 20%.
- **Bag of Cogs** (new mage weapon, `Content/Dungeon/Weapons`; user: "shoot a burst of 5 bouncing rusted cog projectiles at once (with gravity/drop off) with varying sizes (50% bigger or 50% smaller, at random). It should cost 15 mana and deal 37 damage ... chance to spawn on dungeon chests (not on the biome key hardmode ones) ... it should aply tetanus").
  - A leather sack of rusted cogs, held out like a tome. Each use throws five cogs in a 0.36 rad fan. Each cog is one of five sizes at random: x0.5, x0.75, x1, x1.25 or x1.5 (6 to 18 art px).
  - Damage scales with size (18, 28, 37, 46 or 56) and speed against it (x1.25 for the smallest to x0.75 for the biggest; 8.5 px a tick for the middle one).
  - The cogs fall under gravity (0.3) and bounce three times, keeping 0.8 of their speed, then break on the next wall or the first enemy. Every hit gives 2 s of Tetanus.
  - 37 damage, 15 mana, 50 use time, Green (6% crit), 1 gold 75 silver.
  - Balance: 117.7 effective DPS at 2.5 cogs a target, +18.5% against Magic Missile, within the +25% a written trade-off allows: the drop-off and spread waste cogs past a few tiles, and a burst costs 15 mana.
  - Found in 1 in 7 of the Dungeon's Locked Gold Chests (not the biome-key chests), in the chest's first empty slot. Worlds made before 0.17.0 get theirs once, the first time they load (unopened chests only). My calls: the 50-tick use, the five drawn sizes, the fan, the speed, the three bounces, the 1 in 7 chance (each of the vanilla chests' main items has it) and the retrofit.
  - The two smallest cogs are drawn by hand: the round recipe made them a spool and a blob. Odd-sized cogs turn about their own centre (`BagOfCogsCog.Pivot`), so they don't wobble.
  - In the Combinator its passive is its Tetanus (2 s on every hit).
- **Every rusted cog gives Tetanus** (user: "make so every rusted cog projectile should aply tetanus"; `CogpunkSets.RustedCog`, `RustedCogTetanus`). The rusted cogs:
  - The Scrap armor's cogs, the Cog Launcher's and the Bag of Cogs' give an enemy they hit 2 s of Tetanus (the Tetanus lance's time).
  - Trash-Tr0m's cogs and the elites' bouncing cogs give a player they hit 4 s (the contact time).
  - My call: the Possessed Cog yoyo and the Soul Fire Cog are not rusted.
- **Machines' touch gives Tetanus** (user: "make so all mech enemies aply tetanus on contact (not on projectyles, unless its a rusted cog)"). Every enemy in `CogpunkSets.Mechanical` gives 4 s of Tetanus on contact: Cogpunk's machines, plus vanilla's mechanical bosses and their parts and Probes, the Martians' machines, the Elf Copter and the Deadly Sphere. Their projectiles don't, unless they are rusted cogs.
- **Manamaxxing** (new secret research node; user: "reveals after the player reaches 200 max mana, it should increase the mana restored by mana potions in 20 and cost a knowledge point"). Shown once the character has 200 max mana (gear counted) and remembered after. 1 point: every item that restores mana restores 20 more. My calls: its place (column -4, row 4, linked from The Basics) and its icon (the Mana Crystal).
- **Balance sheets**: rows for the Bag of Cogs and Manamaxxing; notes on the Sheriff's Revolver, Bandit's Dream, Scrap Launcher, Law set, Tetanus and the Fungimancer; the Sheriff Badge's row removed. Also two older rows with unquoted commas fixed: the Bottle of Lost Souls in `accessories.csv` and Pre-Hardmode Drill in `research.csv`.
- **Proofs** (offline simulations with the real sprites and constants, in `docs/media/`):
  - From `tools/sim/update_0_17_0_sim.py`:
    - `2026-12-04_weapons-gun-recoil.gif`: before and after, the Sheriff's Revolver at its use time.
    - `2026-12-04_weapon-bag-of-cogs.gif`.
    - `2026-12-04_water-reflection.gif`: the map and the shader re-evaluated in Python; off, the default, the slider's top; a lava pool beside the lake.
    - `2026-12-04_items-0-17-0.png`.
  - `2026-12-04_weapon-scrap-launcher.gif` (`tools/sim/trashtr0m_loot_sim.py --date 2026-12-04 --only launcher`): the rhythm, now with the ball's kick in vanilla's order and tile marks.
  - Removed as outdated: `2026-12-02_weapons-gun-recoil.gif` (the piled-up flip) and `2026-12-03_weapon-scrap-launcher.gif` (no kick).
- Not tested in game: compile-checked only.

## 0.16.0 (2026-12-03)

A content batch (minor number): a new Fungimancer attack and four Fungimancer fixes, the secret quest "Procurado: Trio Parada Dura" with its wanted poster and its bandit, the Star of Honor artifact, floating artifact drops with a light-bending aura, and two balance changes.

- **Scrap armor** (user: "revert scrap armor nerf, back to 16 total armor"): 4/5/4 -> 5/6/5, 16 defense again.
- **Scrap Launcher** (user: "reduce the damage of the third shot to 3x instead of 3.5x"): the ball x3.5 -> x3 (91 -> 78). Sustained 122.2 effective DPS (134.5 before).
- **Fungimancer, his toads and frog** (user: "spawned frogs are getting stuck inside blocks when spawning to close to terrains, provide an optimized fix"): the toadstools his orbiting caps hatch, and the frog he turns into, are set down in the nearest open air round their spot (`Core/Safety/SpawnSpots`: a fixed table of offsets, nearest first, at most 169 boxes checked once per hatch), else round him, else not at all.
- **Fungimancer, his falling mushrooms** (user: "constantly spawning inside blocks and blowing up instanteneously"): a mushroom only appears where the air is open all the way down to the player it falls on. Each try climbs the column from the player's head, as wide as the mushroom's sway, a tile at a time (`Fungimancer.OpenFall`: at most 23 rows of 5 tiles); under a ceiling it starts just below it if that leaves 6 tiles of fall, else that column is skipped. Before, a spot was only checked for blocks round itself, so over a cave it was often a pocket in the rock whose floor it burst on.
- **Fungimancer, the mushroom missile** (user: "should explode (dont break blocks) in a huge area (dynamite size) once it expires or hits a player"): it bursts into a blast of vanilla Dynamite's reach (250 x 250 px, decompiled) when it meets a player, when it hits its fourth wall, or when its life runs out. The last 0.6 s are a fuse: it slows to a hover, flashes and shows the blast's reach as a dashed ember ring. No block is touched. My call: its touch no longer hurts by itself, the blast carries its 180 (one hit, not two).
- **Fungimancer, the spore cloud** (user: "should have more animation frames so it does not look "laggy", also make a bit more translucent so it actualy looks like a gas"): 15 frames of 6 ticks (6 of 15 before), its blobs swirling and drifting every frame, a dithered fringe instead of an outline, drawn at 55% (85% before). Its hurt box follows each frame.
- **Fungimancer, the prism** (new attack; user: "fungimancer stops and gains 90% damage reduction for 8 seconds, during this his eyes becomes rainbow colored and all players get confusion debuff (inverted controls) while rows/colums of rainbow lasers shoot every 2 seconds ... safezones ... 2x of player whidth ... from top or bottom, linear or diagonaly ... (2x screen size). During this attack all his others iddle attacks should disable"):
  - He stops, raises his arms, his eyes turn to a running rainbow; 90% less damage for 8 s; every player within the fight's reach is Confused until it ends (vanilla's Confused: left and right swap; its immunities still count). His rain, lasers and burp wait.
  - Four combs of rainbow beams, at 1, 3, 5 and 7 s, over a box twice vanilla's largest view round him: columns or 30-degree diagonals, from the top or from below, never the same pattern twice in a row, the safe lanes moved each time. 0.75 s of dashed lines flowing from the beams' side, a sweep, a burn; 110 a beam.
  - The lanes: 40 px between columns (2x a player's 20 px width); between diagonals a standing player's own width across them plus one more width (a slanted 40 px lane can't hold a 20 x 42 player).
  - One projectile a comb, its hits from the comb's own math; drawn by a new shader (`Assets/Effects/PrismBeams`) on the 2 px grid. At most once in four attacks, never right after the channel (my calls).
- **"Procurado: Trio Parada Dura"** (new secret quest, `Content/Secrets/Wanted`):
  - After Skeletron, each dawn has a 1 in 2 chance (my call) of nailing a small wanted poster to a wall inside a town NPC's house. A brass exclamation mark with a cog for its dot bobs over it. Nothing breaks it, nor the wall behind it; it stays until someone right-clicks it, then it is gone (the wall stays) and never comes back.
  - Taking it gives the quest to the whole world: every character in the world finds it in the research window's Secrets tab, joining later too. Its tooltip always says where the bandit was last seen (the day's place, rolled each dawn: eleven pre-Hardmode places, Coghaven, the Junkyard and Westworld among them).
  - In the day's place the Wanted Bandit spawns at 10%, never two at once: a Brass Bandit made Infernal, with two plain Brass Bandits beside him. His death finishes the quest for the world: he never spawns again, and the node shows a green check (every finished secret quest does).
- **Star of Honor** (new artifact accessory, the Wanted Bandit's sure drop): a sheriff's star floats behind your head and flies into enemies for 50 ranged damage, lodging where it struck. Your shots (anyone's) that hit within 40 px of it deal 20% more to that enemy. It comes back for a new target when the enemy dies or you leave it out of view.
- **Artifacts on the ground** (user: "should drop floaty (like the manuals) and with a shadder heavy light distorting aura glow effect"): they float and bob like the manuals, at full brightness, shedding jade and gold sparks, in a banded bloom (`Assets/Effects/ArtifactBloom`) and a scene filter (`Assets/Effects/ArtifactAura`) that bends the light round them: the scene pulled in and twisted, its colours parting a little, a breathing ring and slow rays. Vanilla runs scene filters only in the Color and White lighting modes; with Retro or Trippy lighting the bloom alone shows.
- **Proofs** (offline simulations with the real sprites and constants, in `docs/media/`; `tools/sim/update_0_16_0_sim.py`):
  - `2026-12-03_boss-fungimancer-prism.gif`, `2026-12-03_boss-fungimancer-missile-blast.gif`, `2026-12-03_boss-fungimancer-spore-cloud.gif` (before and after), `2026-12-03_boss-fungimancer-spawn-fixes.gif`.
  - `2026-12-03_secrets-wanted-poster.gif`, `2026-12-03_research-trio-parada-dura.png`, `2026-12-03_items-star-of-honor.gif`, `2026-12-03_artifact-aura.gif` (both shaders re-evaluated in Python), `2026-12-03_items-0-16-0.png`.
  - Re-rendered: `2026-12-03_weapon-scrap-launcher.gif` (the 3x ball).
  - Removed as outdated: `2026-11-25_boss-fungimancer-spells.gif` (the missile without its blast) and `2026-11-25_mob-toadstool.gif` (the old cloud).

## 0.15.0 (2026-12-03)

A content batch (minor number): two new rings, the Elite Slayer research node, the Scrap Launcher's three-beat rhythm, the Scrapmancer as a tome, smaller symmetric elite crowns, hand-drawn research arrows, a base crit by rarity for every weapon, and a round of balance changes.

- **Scrap Launcher** (user: "make so scrap launcher shoots a big scrap ball on every third attack instead of on right mouse click (remove the right mouse click skill)"): no right click. Two lumps of scrap, then the big ball with its x3.5 damage, x1.6 knockback and 31-tick recoil.
  - My calls: every attack costs 3 steam, so a 15-steam tank doesn't overheat on the ball (3 + 3 + 10 would). The ball is lobbed on the low arc through the cursor: it now follows the lumps' aim, and fired level it would hit the floor at the muzzle and break.
  - Sustained 134.5 effective DPS (5% crit), between the old left click (90.1) and right-click spam (183.1).
- **Scrapmancer** (user: "should be a book instead of a hand ... the wave from it should be slower and pierce up to 5 enemies now. reduce mana cost to 10 and increase damage by 6"): a tome of riveted scrap plates with Trash-Tr0m's face on the cover, held out like vanilla's spell tomes. The wave runs at 10 px a tick (16 before; my call), still a whole screen, and hits up to 5 enemies. 12 -> 10 mana, 33 -> 39 damage.
- **Smoker Book** (user: "reduce smoker book steam cost to 4 and make the smoke bigger (almost player hight)"): 8 -> 4 steam. The puffs are redrawn as billowing clusters, laid small and swelling to full in two drawn steps (never scaled): about 40 px tall on screen, was about 28. The hit band is 40 px (38 before; a player is 42).
- **Numbers** (user-set): Scrappy Wand 22 -> 20 damage, Cursed Lantern 38 -> 42, Scrap armor 5/6/5 -> 4/5/4 defense, Red Cloth recharge 12 -> 40 s (the user wrote "armored red cloth"; the Red Cloth is the mod's only one).
- **Polished Cog** (user: "should cost 40 rusted cogs and 5 polished metal now, but give +7% steam regen instead of the speed while overheated"): +7% steam regeneration; 40 Rusted Cogs + 5 Polished Metal at the Rust Polisher (60 cogs before).
- **Oxidated Ring** (new, `Content/Scrap/Accessories`): a verdigris-crusted copper ring in the Scrappy Trunks (the "rusted chests"; a trunk holds one of four trinkets now). +1 damage to every attack, flat, never to damage over time. Trunk loot is rolled with the world, so it shows up in new worlds.
- **Polished Ring** (new): the Oxidated Ring scoured with 3 of any sand at the Rust Polisher. +1 damage to every attack and 5 less damage from every hit (after defense, at least 1; not damage over time).
- **Base crit by rarity** (user: "adjust all weapons from the mod to a base crit of 4% - 8% (depending on rarity). Artifact weapons should allways have 8% base crit"): one rule for every Cogpunk weapon (`Core/Combat/RarityCrit`): White 4%, Blue 5%, Green 6%, Orange 7%, Light Red and up 8%, artifacts 8%. No weapon sets its own crit any more.
  - Down: Diamond Cutter 16 -> 5, Macuahuitl 12 -> 6, Firesaw and Jade Refractor 12 -> 7, Jade Cursed Glaives 12 -> 8, Scrappy Wand 8 -> 5.
  - Up: most others gain 1-4 points (Sparkler 3 -> 4; the Light Red and Pink weapons 4 -> 8). Every row in `docs/balance/weapons.csv` notes its change.
- **Trash-Tr0m** (user: "while on the suck attack trashtr0m should recieve 60% less damage from projectiles"): projectile hits deal 40% during its 5 s suction (not the wind-up); swings are unaffected.
- **Elite crowns** (user: "a bit smaller and more simetric, Except for the infernal tier crown"): Bronze, Silver and Gold redrawn as chunky mirror-symmetric crowns, 11x8, 11x9 and 13x10 art px (16x12 cells before). The Infernal crown is unchanged. The previous generator is kept in `art/elites/previous/make_elite_art_2026-12-03b.py`.
- **Elite Slayer** (user: "a node that reveals after killing an elite called "Elite slayer" that increases damage to elites by 10% and costs a research point"): a secret node in the research tree's combat corner, shown once the character is credited with an elite kill of any rank. 1 point, +10% damage to elites. Its icon is the Gold crown cut by a slash.
- **Research arrows** (user: "they should look more hand draw"): each link is one pen stroke on the UI's 2 px grid instead of a dotted curve: a blot where it starts, thin at both ends, a gentle wander of its own, an open head of two quick strokes and a dark under-stroke.
- **Proofs** (offline simulations with the real sprites and constants, in `docs/media/`):
  - `2026-12-03_weapon-scrap-launcher.gif` and `2026-12-03_weapon-scrapmancer.gif` (`tools/sim/trashtr0m_loot_sim.py`, which now keeps one constant table per weapon: two files sharing a name like `UseTime` used to give the last file's value).
  - `2026-12-03_weapon-smoker-book-smoke.gif`, `2026-12-03_research-hand-drawn-arrows.png` and `2026-12-03_items-0-15-0.png` (`tools/sim/update_0_15_0_sim.py`).
  - `2026-12-03_enemies-elite-indicators.gif` and `2026-12-03_enemies-elite-powers.gif` re-rendered with the new crowns.
  - Removed as outdated: `2026-10-27_weapon-scrap-launcher.gif` (the right click) and `2026-10-26_weapon-scrapmancer.gif` (the palm).

## 0.14.1 (2026-12-03)

- Renamed the Cogbat to **Boombat** across the Underground, the Mech Army, elite bat summons, and its bestiary, banner and blast. The previous internal names resolve to the renamed content and placed banners keep their tile style.
- Re-rendered the Boombat animation and sprite sheet under their new names. Refreshed the Junkyard title animation with the current backdrop and the jade item sheet with the current Law Hat and other item sprites.
- Removed 21 superseded files from `docs/media`.
  - Junkyard liquid and terrain — `2026-10-22_junkyard-petroleum-overview.png`, `2026-10-22_junkyard-petroleum-surface.png`, `2026-10-22_junkyard-petroleum.gif`, `2026-10-22_junkyard-sludge.gif`, `2026-10-23_junkyard-tar-overview.png`, `2026-10-23_junkyard-tar-surface.png`.
  - Scrap and Rust Polisher previews — `2026-10-21_scrap-tile-recolor.png`, `2026-10-22_scrap-screwdriver.gif`, `2026-10-26_junkyard-creatures.png`, `2026-10-26_junkyard-rust-collector.gif`, `2026-10-26_junkyard-rust-polisher.gif`, `2026-10-26_weapon-scrap-launcher.gif`, `2026-10-26_weapon-tr0mhead.gif`.
  - Westworld and research — `2026-11-05_weapon-sheriffs-revolver.gif`, `2026-11-05_weapons-cog-launcher-magnum.png`, `2026-11-24_research-tabs.png`, `2026-11-26_research-nodes-artifacts.png`, `2026-11-28_westworld-revolvers-anim.gif`, `2026-11-28_westworld-revolvers-redesign.png`.
  - Former bat proofs — `2026-12-03_underground-cogbat.gif`, `2026-12-03_underground-cogbat.png`.

## 0.14.0 (2026-12-03)

- Bosses and minibosses are excluded from natural elite rolls. Bronze is available from the start, Silver unlocks after Skeletron, Gold unlocks in Hardmode, and Infernal remains quest-only.
- Bronze, Silver, Gold and Infernal roll 2, 3, 4 and 5 distinct powers respectively. The Bubble Shield replaces the Golden Shield and absorbs one hit per rank.
- Added eight elite powers covering splitting into two enemies one rank lower, 5% max-life regeneration per second, a block-safe death blast, 50% lifesteal, 30% dodge, tier-specific bats every 7 seconds, up to three flying imps, and a bouncing cog every 2.5 seconds.
- Each character earns one knowledge point for their first credited kill of each rank.

## 0.13.0 (2026-12-03)

A content batch (minor number): a new enemy, the Boombat, and the elite ranks' fourth crown remade as the Infernal crown, with every crown's hover smoothed.

- **Boombat (`Content/Underground/NPCs/Boombat`, `BoombatBlast`, `art/underground/make_boombat_art.py`)**: a rusted clockwork bat that explodes when it touches a player and never breaks blocks (user: "add a new enemy that spaws on the underground and on the mech army invasion. It should be a new bat type called "cogbat" (analyze base terraria bats for reference on design), a rusted colored bat that explodes in contact with the player (dont break blocks)").
  - **Design, from vanilla's bats** (Cave, Jungle, Giant and Ice Bat sheets and the decompiled code): a round body with two big eyes and pointed ears, turned a little towards the viewer, so the near wing is bigger and folds over the body on the downstroke. The wings are membrane between finger bones with a scalloped edge, and they beat on vanilla's 24-tick cycle: 6 frames of 4 ticks (up, half down, edge-on, down, wrapped, rising).
  - **Look**: a riveted sphere of rusted iron with an iron visor, two ember lenses for eyes, a grille mouth with steel fangs, sheet-metal ears and a lit fuse between them. The wings are rust-dark sheet on iron bones with a brass knuckle at each wrist.
  - **Flight**: it flies exactly like the Cave Bat (decompiled AI 14 for type 49). It steers twice a tick, accelerating 0.1 px/tick² sideways up to 4 px/tick and 0.04 vertically up to 1.5, and brakes at half rate when it turns, so it swoops past and loops back. It bounces off walls at half speed, rises out of water, and wanders in vanilla's loop after 200 ticks without a clear line to its target.
  - **Warning**: its fuse flares with a tick every 42 ticks at 24 tiles, speeding up to every 6 ticks at point blank.
  - **Detonation**: on touching a player it deals 44 (Expert) to every player within 2 tiles, knockback 6, during its first 3 ticks only. It then counts towards the Mech Army like a kill and drops nothing. Shot down first, it only pops into its three gores and drops 1-2 Rusted Cogs (50%).
  - **Stats**: 36 life, 4 defense, no contact damage. Anchors are the Cave Bat (32 life, 26 contact in Expert) and the Boombot (row in `docs/balance/npcs.csv`).
  - **Spawning**: it spawns in the underground and cavern layers (weight 0.08, the Driller's) and joins the Mech Army's roster (weight 0.15, about 13% of its spawns; the Jaeger's 1 in 30 kept). It is a machine, so the Annoy-o-tron's alarm speeds it up.
  - **Banner**: it has its own banner (50 kills). Regenerating the banners also updated the **Brass Bandit's banner** to match its 0.11.0 redesign.
- **Infernal elite rank (`EliteNPC`, `EliteVisuals`, `art/elites/make_elite_art.py`)**: the quest-only fourth rank, Eldritch, is now **Infernal** (same value; `EliteNPC.TryMakeInfernal`), and its crown is redrawn (user: "i did not liked the eldritch tier crown. Rename this tier to "infernal" and redesign the crown so it looks like a small infernall crown and has some fire effect animation").
  - **The crown**: a small crown of blackened iron with two devil horns hooked outwards and up, a low middle point, a molten seam round the band and an ember eye. Red-hot metal shows wherever it faces the fire.
  - **The fire**: it burns inside the crown in an 8-frame loop at 4 ticks a frame (`EliteCrownInfernal.png`). Three tongues lick up and sway out of step, from a white-hot core through the ember ramp to a dark crimson rim. The crown also sheds embers and a little light.
  - The previous generator is kept in `art/elites/previous/make_elite_art_2026-12-03.py`. Bronze, Silver and Gold are unchanged (`EliteCrowns.png` now holds those three rows).
- **Smoother crown hover, every rank** (user: "improve smoothness for the hover animation of every crown"):
  - **Before**: the crown moved in 2-pixel steps on the 60 Hz tick and held still between steps, up to 25 ticks at the top of each bob.
  - **Now**: it bobs on a sine of real time (3 px, 2 s, paused with the game), read on every drawn frame and drawn at sub-pixel positions, so it glides a screen pixel at a time.
  - **Following the enemy**: its height eases after the head (35% a tick, never more than 8 px behind), which smooths hops, flaps and steps.
  - **Alignment**: all crowns sit on one baseline, 12 px above the hitbox.
- **Proofs** (offline simulations with the real sheets and constants, in `docs/media/`):
  - `2026-12-03_underground-boombat.gif` (`tools/sim/boombat_sim.py`): it closes in, ticking, and detonates; another is shot down and pops.
  - `2026-12-03_underground-boombat.png`: frames, glow, blast, gores and banner.
  - `2026-12-03_enemies-elite-indicators.gif` (`tools/sim/elite_visuals.py`): re-rendered with the Infernal crown and the 0.12 vs 0.13 hover over a hopping enemy. This replaces the version that showed the Eldritch crown.

## 0.12.1 (2026-12-03)

- Added **Damage Resistance** to the elite power pool. It reduces incoming hit damage by 25% and combines multiplicatively with Guard Aura.

## 0.12.0 (2026-12-03)

- **Elite enemies** can spawn as Bronze (1 in 50), Silver (1 in 100), or Gold (1 in 200). Each rank adds 25% health and damage, 50% more eligible loot, and one distinct power. Floating crowns indicate rank.
- Elite powers include hit-absorbing shields, knockback or debuff immunity, faster movement, sparks, and three auras that protect allies, slow players, or absorb enemy souls. Eldritch uses a fourth rank reserved for future secret quests.

## 0.11.0 (2026-12-03)

A minor content and visual overhaul batch: the Old West **Law** ranged armor set and **"A Man of Principles"** secret node, seamless gun recoil motion, player-sized **Brass Bandit** and **Sheriff** redesigns, batched **DeepIlluminance** shader lighting across Coghaven, Westworld, Fundamental Ruins, and the Fundamental Stones, unbreakable Fundamental Ruins blocks with the fixed sequential 3-rune rubble puzzle and immune gate cutscene, and seamless **Junkyard** and **Trash-Tr0m** music tracks.

- **Law Ranged Armor Set (`LawHat`, `LawVest`, `LawBoots`) & `"A Man of Principles"` Secret Node**: `LawHat` is converted from a Sheriff-dropped accessory into the head piece of a crafted Old West ranged armor set (`4/6/4 = 14` total defense, crafted at an Anvil from `TarnishedBrassBar` + `Feather` + `Silk`):
  - **Law Hat**: `+5%` ranged damage and `+5%` ranged critical strike chance.
  - **Law Vest**: `+25%` reload speed for reloadable weapons (`GunCylinderPlayer.ReloadSpeedBonus`).
  - **Law Boots**: `10%` chance not to consume ammo.
  - **Set Bonus**: `+10%` critical strike chance for weapons that consume bullets (`useAmmo == AmmoID.Bullet`).
  - **Research Gate**: Defeating a `Sheriff` reveals the secret 1-KP node **"A Man of Principles"** (`AManOfPrinciples`), which unlocks crafting of all three pieces.
- **Sheriff's Revolver & Reusable Gun Recoil (`Core/Visuals/GunRecoilPlayer.cs`)**: Verified `SheriffsRevolver` bullet consumption (`Item.useAmmo = AmmoID.Bullet`) and compatibility with Law Boots ammo conservation and Law Armor bullet crit. Added `GunRecoil.Register` + `GunRecoilPlayer` / `GunRecoilGlobalItem` driving crisp axial kickback, upward barrel kick, and smooth return with composite front-arm follow-through on `SheriffsRevolver` (including per-round kicks when fanning the cylinder), `BanditsDream`, `HandMadeGun`, `Cakti`, and future registered guns.
- **Brass Bandit & Sheriff Rework (`art/oldbrasstown/make_bandit_art.py`, `make_sheriff_art.py`)**: Redesigned both Westworld gunslingers at Terraria player proportions (`20x42` and `20x44` hitboxes, ~`46–48` game px tall) with hand-sculpted multiplane pixel art, updated rig muzzle/hat offsets, and matching gores (previous generators archived in `art/oldbrasstown/previous/`).
- **Deep Shader Dynamic Lighting / Illuminance (`Core/Visuals/DeepIlluminanceSystem.cs`, `Assets/Effects/DeepIlluminance.fxc`)**: Added a throttled-scan, zero-allocation, single-pass HLSL `ps_3_0` shader illuminance and biome shadow-depth system with four UV-encoded lighting profiles + upgraded `LightMap` bounce tinting for Coghaven Paper Lanterns & Dynasty lamps, Westworld hooded metal cage lights & iron streetlamps, all five Fundamental Stones (cobalt-aether asleep/sealed vs golden-amber awake), Fundamental Ruins bioluminescent foliage, and Fundamental Ruins puzzle glyphs, rune bricks, and sealed gate.
- **Fundamental Ruins Unbreakable Blocks, Sequential Rubble Puzzle & Gate Cutscene (`FundamentalRuinsLayout.cs`, `FundamentalRuinsSystem.cs`, `FundamentalSealTile.cs`)**: Made `FundamentalBrickTile`, `FundamentalCoralTile`, `FundamentalRuneTile`, and `FundamentalRubbleTile` unbreakable so the dungeon cannot be bypassed by mining. Cleared catacombs/ossuary rubble above the **Bottom Rune** so it is always reachable first, enforced strict **Bottom → Right → Left** activation where lighting Bottom clears the East rubble blocking Right and lighting Right clears the West rubble blocking Left, and added a synchronized camera-locked cutscene upon lighting all three runes where the closed gate lights up sequentially and shatters open while players have full damage immunity.
- **Junkyard & Trash-Tr0m Seamless Music (`Assets/Music/junkyard_track.ogg`, `Assets/Music/lixotr0m.ogg`)**: Built bar-locked Ogg Vorbis streams with second-pass decay tails and `LOOPSTART` Vorbis tags via `tools/make_music_loops.py`, wired to `JunkyardBiome` and `TrashTr0m`.
- **Proofs** (`tools/sim/update_0_11_0_sim.py`, in `docs/media/`): `2026-12-02_oldbrasstown-law-armor.png`, `2026-12-02_oldbrasstown-law-armor.gif`, `2026-12-02_weapons-gun-recoil.gif`, `2026-12-02_oldbrasstown-bandit-sheriff.png`, `2026-12-02_oldbrasstown-bandit-sheriff.gif`, `2026-12-02_visuals-deep-illuminance.png`, `2026-12-02_secrets-fundamental-ruins.png`, and `2026-12-02_secrets-ruins-puzzle-cutscene.gif` (outdated `2026-11-04_oldbrasstown-sheriff-badge.gif`, `2026-11-11_secrets-fundamental-ruins.png`, and `2026-11-11_secrets-ruins-glyphs-gate.gif` removed).

## 0.10.1 (2026-12-02)

A tweak batch (patch number): one summon item instead of two, the Cursed Conductor weaker, and the bank vault's strongbox redrawn.

- **Cursed Whistle** is now the only summon item. The bank vault's locked Brass Strongbox holds it, and it is never used up (user: "there should be only the cursed whistle so the boss summon is simplified. remove broken whistle and make so its the cursed whistle that is found on the brass chest. Also make it a infinite use istead of a consumable"). The **Broken Whistle** and its altar recipe are gone. A Broken Whistle already in a save loads as a Cursed Whistle (`[LegacyName("BrokenWhistle")]`). The Friendo-bot still sells the whistle once the Conductor is beaten, in case it gets lost.
- **Cursed Conductor** has 11,544 Expert health, down from 15,100: the Wall of Flesh's 12,544 (with Cogpunk's +12%) less 1,000 (user: "nerf cursed conductor as it should have a bit less health than wall of flesh (1000 less health)"). His ghost flames deal 48, down from 60, and his ghosts 30 on contact, down from 36. The train stays at 150, so it is the main threat (user: "reduce a bit the damage from the projectiles and ghost as the train has to be the main threat").
- **Brass Strongbox** is redrawn by hand as an antique sheriff's strongbox (user: "redesign the brass sheriff chest as it is under quality. make it antique designed and follow base terraria chest art quality"): dark oak planks bound in aged brass, a barrel-top lid with riveted straps, corner brackets, a brass sheriff's star on the front and little brass feet. The locked one hangs an iron padlock on the star. The lid opens over three frames, with coins glinting inside. The previous generator is in `art/oldbrasstown/previous/make_strongbox_art_2026-11-04.py`.
- **Proofs** (`tools/sim/update_0_10_1_sim.py`, in `docs/media/`): `2026-12-02_oldbrasstown-strongbox.png` (the old and new strongbox side by side) and `2026-12-02_oldbrasstown-strongbox-open.gif` (unlocking it and the lid opening on vanilla's timing). The town overview (`2026-11-04_oldbrasstown-town.png`) was re-rendered with the new strongbox. `2026-12-02_items-whistles.png` now shows the Cursed Whistle only.

## 0.10.0 (2026-12-02)

A content batch (minor number): the vanilla bosses get stronger, every reloading gun keeps its own cylinder and tops itself up, and the Cursed Conductor's ghost flames and the two whistles are redrawn.

- **Cursed Conductor** is back to 15,100 base Expert health, undoing 0.9.0's 9,700 (user: "recently i reduced the health of cursed conductor boss, return it back as it was a mistake"). He can now be hurt during the ghost-train whistle attack (user: "make so cursed conductor does not become immune during the wavemotion train attack").
- **Ghost flames (`ConductorFlame`)** are redrawn as small wailing ghosts with a trail of four fading puffs (`ConductorFlame_Trail.png`), and fly slower: 8.5 to 7 pixels a tick (user: "give his projectiles (the ghost flames) a rework so it looks visualy better (more ghostly, small trail) and make them a bit slower"). A flame passes through blocks until it has left the ones it was thrown inside, and it can only land while falling. A shot near the ceiling no longer bursts on it but still lands on the ground (user: "add a security fix to ensure that his projectiles cant hit the ceiling ... or a more optimized way"). This costs one collision check a tick instead of a timer. New generator: `art/bosses/cursedconductor/make_ghost_flame_art.py`; the previous one is in `art/bosses/cursedconductor/previous/make_conductor_art_2026-12-01.py`.
- **Vanilla bosses (`Content/Bosses/VanillaBossScaling.cs`)** have 12% more life and damage, from King Slime to Moon Lord (user: "increase the health and damage at expert dificulty for the base terraria bosses by 12% in our mod"). This covers every part that takes or deals their damage and every projectile they fire. The boost is applied before vanilla's difficulty scaling, so Expert is exactly +12% and Classic and Master keep their usual ratios to it. Minions and event bosses are unchanged.
- **Reloading guns (`GunCylinderPlayer`, was `SheriffsRevolverPlayer`)**: each gun has its own cylinder (user: "diferent guns are sharing the same bullet count, provide a optimized fix making the bullet count of each reloadable gun independent"). A gun not fired for 1.5 seconds with rounds missing tops itself up, one round every 0.25 seconds (user: "the weapons that reload like sheriff's revolver and bandit's dream should start reloading automatically after 1.5 seconds without firing if theres bullets missing"). Firing stops the top-up, and an emptied gun still takes the full 1.5-second reload.
- **Bandit's Dream** deals 30 damage, down from 34. The right-click slash deals 4.2x the gun's damage, down from 6x (204 to 126 a hit). It sweeps in 8 ticks instead of 12, eased, and leaves a gold phantom slash (user: "increase the speed (motion speed, not use time) of the bandit's dream weapon right click slash and add a slash phanton trail effect to it. Also reduce the damage of the right click slash by 30%. Decrease the base damage of the weapon by 4 points"). A slash still comes every 18 ticks.
- **Cursed Train Whistle** deals 34 damage, down from 50. The ghost train picks new enemies within 850 pixels of its owner, down from 1,000, and keeps chasing one it already has out to 1,000 (user: "reduce cursed train whistle base damage to 34. reduce the initial agro range slightly").
- **Cursed Lantern** deals 38 damage, down from 40, and costs 12 mana, down from 16. Its souls pass through walls, and a soul chasing an enemy never fades or runs out (for up to 15 seconds); the limit of 4 souls counts drifting souls only (user: "reduce cursed lantern damage to 38 but reduce the mana cost to 12 and make so the projectiles can go through walls. also make so projectiles that are currently hoaming on an enemy cant vanish during it").
- **Broken Whistle and Cursed Whistle** are redrawn by hand at 16x16, replacing the 14x14 drawing: a conductor's pea whistle with an iron lanyard ring and chain. The broken one is cracked and chipped with its chain snapped; the cursed one has gone green with verdigris, has an iron staple across the crack and ghost light shining out of it (user: "redesign and improve the broken whistle and cursed whistle as they are currently ugly and bellow the average when compared to terraria item sprite quality"). The previous generator is in `art/oldbrasstown/previous/make_revolver_art_2026-11-05b.py`.
- **Proofs** (`tools/sim/update_0_10_0_sim.py`, in `docs/media/`): `2026-12-02_boss-cursed-conductor-ghost-flames.gif`, `2026-12-02_research-bandits-dream-slash.gif`, `2026-12-02_weapons-gun-cylinders.gif`, `2026-12-02_weapon-cursed-lantern-souls.gif` and `2026-12-02_items-whistles.png`. The whistle-phase GIF (`2026-11-09_boss-cursed-conductor-whistle.gif`) and the Cursed Train Whistle GIF (`2026-11-10_weapon-cursed-train-whistle.gif`) were re-rendered with the new values. Three proofs that showed the old ghost flames or the old Broken Whistle were deleted: `2026-11-09_boss-cursed-conductor-targeting.gif`, `2026-11-10_boss-cursed-conductor-lantern-ghost.gif` and `2026-11-04_oldbrasstown-chests.png`.

## 0.9.0 (2026-12-02)

- **Cursed Conductor** has 9,700 base Expert health. Existing multiplayer scaling still applies.
- **Stop Right There!** starts unlocked and enabled. This Utility node reduces natural Corruption and Crimson spread by 80% until all connected players turn it off.

## 0.8.1 (2026-12-02)

- **Steam Dash research** costs 20 Rusted Cogs and 5 Rusted Metal. Participating in a Jaeger kill reveals the node for purchase. Characters who already learned the skill keep it.

## 0.8.0 (2026-12-02)

- **Steam Dash** is a hidden Skill node in the main research tree and uses the former Cogpunker Manual icon. Participating in a Jaeger kill discovers it. Characters who read the manual receive the node on load. It grants 5 maximum steam, and the dash now costs 5 steam and covers 164 pixels in open space, one tile less than before. The Jaeger no longer drops the manual.
- **Alchemy research** now runs from Mine and Craft through Transmute, Alchemy Initiate, and Fulfilling Concoction. Transmute costs 1 Knowledge Point and unlocks ore and gem upgrades from the tier below. Research categories are kept in code.

## 0.7.1 (2026-12-01)

Coghaven enemy health reduction (-30%), removal of boss-kill slow motion, reworked Jade Spirit Asian cat mask & 36-frame S-curving gaseous body, dynamic arterial blood gush with floor/wall/ceiling splatter painting on slow-motion kills, tall vanilla-style Metal Cactus redesign, and Research UI cleanup.

### Added
- **Dynamic blood gush & surface splatter painting (`Core/Combat/BloodGushSystem`, `KillSplatter`, `Assets/Effects/BloodSplatters.png`)**: slow-motion kills on living flesh enemies now launch a pressurized directional fountain of pooled crimson droplets + a short sustained arterial spurt emitter, track spawned flesh gore chunks (`KillBitFlesh0`, `KillBitFlesh1`) so they trail droplets in flight and smear surfaces on impact, and dynamically paint hit floors, vertical walls, ceilings (`PostDrawTiles`), and background walls (`RenderLayers.Walls` via `SceneOverlayRegistry`) with wet crimson splatters that occasionally drip and smoothly darken and vanish over 5–7.5 seconds.

### Changed
- **Coghaven enemy health (`JadeGolem`, `FlyingBuddhaHead`, `JadeBeetle`, `JadeBat`, `docs/balance/npcs.csv`)**: reduced health by **30%** across all Coghaven enemies (`Jade Golem` `720 → 504`, `Buddha Head` `640 → 448`, `Jade Beetle` `340 → 238`, `Jade Bat` `80 → 56`), leaving **Jadey** unchanged.
- **Jade Spirit rework (`JadeFoxPet`, `art/coghaven/make_jade_fox_art.py`)**: redesigned the Asian Kitsune/Bakeneko porcelain cat mask (pointed cinnabar-and-gold ears, glazed ivory cheeks, kumadori cinnabar markings, slanted glowing cyan-jade spirit eyes, tapered feline chin) and expanded the animation sheet to **36 frames** (`52×1944` at 2×, maintaining the compact pet size) with a procedural S-curving gaseous spirit body (`8` idle, `8` glide, `6` fast stream, `4` settle, `2` sleep, `4` wake, `4` vertical). Previous generator archived at `art/coghaven/previous/make_jade_fox_art_2026-12-01.py`.
- **Metal Cactus redesign (`MetalCactusTile`, `MetalCactusSystem`, `art/secrets/make_metal_cactus_art.py`)**: redesigned `MetalCactusTile` and `MetalCactusIcon` to match a tall 5-tile (`3×5`) vanilla Terraria saguaro cactus in Cogpunk's 9-step steel/iron ramp, with automatic world-load shape upgrading for existing worlds.
- **Research tree UI cleanup (`ResearchNodes`, `ResearchUIState`)**: removed outgoing link arrows from `TheBasics` (`GemPower`, `Mandacaru`, `PassiveIncome`, `Sparkling`) since `TheBasics` is already obligatory, and removed the drawn branch panels/headers from `ResearchUIState` while keeping `ResearchBranch` code grouping intact on the starry background.

### Removed
- **Boss-kill slow motion (`Core/Combat/BossKillSlowMotion.cs`, `BossNPC.CheckDead`, `CritKillSlowMotion.Counts`)**: removed the 1-second slow-motion trigger on boss lethal hits since bosses already play their dedicated death cinematic.

## 0.7.0 (2026-12-01)

Slow-motion kills now splatter along the blow (machines spark and leak oil instead of bleeding), and their bits float on water; artifacts can no longer be dropped, trashed or sold; the boss treasure bags are redrawn on vanilla's pattern and the Tetanus Shot as a vaccine syringe; the Driller hides inside the rock; the Jade Spirit's body vanishes into its mask as it sleeps; the main menu scrolls smoothly; the boss-kill screen shake is fixed; the Scrap Launcher and the Cursed Train Whistle are rebalanced. A minor version: the batch adds mechanics (kill gore, floating bits, kept artifacts).

### Added
- **Kill splatter (`Core/Combat/KillSplatter`, `CritKillSlowMotion`, `Assets/Gores/KillBit*.png`, `art/effects/make_kill_bits_art.py`)**: a slow-motion kill of a non-boss enemy throws a spray of 34 particles and 3-6 bits along the blow, from the killer through the enemy (0.6 rad either side, lifted a little), sized to the enemy (user: "the slow motion non boss enemy kills should have increased gore to increase the coolness, with directional splatter based on the attack"). What flies follows what the enemy is: blood, flesh and bone splinters for most enemies; gel in its own colour for slimes (dark gel for a slime with no colour of its own, such as Living Tar); bone dust and splinters for skeletons; sparks, black oil, smoke, nuts, plates and springs for mechanical enemies, which never bleed (user: "mech enemies should not bleed normal blood particles"). The server sends the blow's direction and the enemy's kind, size and colour in the slow motion's packet; it runs on clients only and respects the Reduce Effects option. Six new gore sprites.
- **Floating bits (`Core/Hooks/GoreFloatHooks`)**: plain body gores, vanilla's and mods', that land in water or honey rise to the surface and bob there instead of sinking (user: "make so enemy bits float on water"). Lava still swallows them; vanilla's special gores (leaves, bubbles, smoke rings, clouds, coins, droplets) keep their own behaviour; during a slow motion the float waits for the gore's own slowed updates.
- **Artifacts can't be lost (`Core/Hooks/KeepItemHooks`, `KeepItemPlayer`)**: artifacts can no longer be thrown, dropped off the cursor, trashed or sold, and a mediumcore death keeps them in the inventory; to give one to another player, put it in a chest (user: "the way to give to another player is putting on a chest and the other player takes it. this is to ensure no lost artifacts since theres no way to obtain a copy"). A gold notice says why (*Artifacts can't be dropped, trashed or sold: use a chest to pass one on*; *Artefatos não podem ser largados, jogados no lixo nem vendidos: use um baú para passá-los adiante* in `pt-BR`). A hardcore death still drops them: the character is gone, and another player can pick them up.

### Changed
- **Boss treasure bags (`art/bosses/make_boss_bags.py`, the five `*Bag.png`)**: redrawn on vanilla 1.4's bag pattern, studied from every vanilla boss bag (user: "analise and learn base terraria boss bags design and pattern, then redesign our mod boss bags so it matches and dont feel out of place"): one plump round sack under a cinched, rope-tied neck with a ruffled top, lit from the top left, 32x32 like vanilla's, each in its boss's colours with its face across the front (Trash-Tr0m's eye slits and grill, Tar Tyrant's horned skull, the Cursed Conductor's cap badge and teal eyes, Jadey's porcelain face and jade gem, the Fungimancer's spotted cap and mushroom eyes). Vanilla already gives them a boss bag's glow, sparkles and ground aura (`ItemID.Sets.BossBag`). The boss generators export the shared bags and keep their old bag functions, unexported.
- **Tetanus Shot (`art/bosses/trashtr0m/make_tetanus_shot_art.py`, `TetanusShot`)**: redrawn as a vaccine syringe (user: "redesign the tetanus shot so it looks more like a vaccine seringe for tetanus"): a steel thumb press, plunger and finger flanges, a glass barrel with graduation marks, the pale vaccine behind a rubber stopper, a brass hub and a thin needle; 32x32, its hitbox to match (it was a 24x24 green tube, kept unexported in `art/research/make_research_art.py`).
- **Driller underground (`Driller`, `DrillerGlowSystem`)**: while drilling it is drawn behind the tiles, so the rock hides whatever part is buried, and once it is fully inside blocks its body isn't drawn at all: only its drill glow shows through the rock, dimmer and flickering (user: "while drilling underground (inside a block) the driller enemy full model should not be visible but only some shading light points (like drill glow)"). The check is a few tile reads a tick on clients, and the glow pass runs only while a Driller is drilling.
- **Jade Spirit asleep (`JadeFoxPet`, `JadeSpiritGlow`, `art/coghaven/make_jade_fox_art.py`)**: as it settles, its mist body draws up into the mask; asleep, the mask hangs alone with its eyes shut and its brow gem dark, and it gives no light at all (no light, glow sheet or halo); waking, the body flows back out (user: "when it sleeps its spirit boddy vanishes into the mask and stops emmiting light"). 25 frames (settle 3, sleep 2, wake 3); the 2026-11-30 generator is kept in `art/coghaven/previous/`.
- **Main menu scroll (`CogpunkMenu`, `MenuRuinsLighting.fx/.fxc`)**: the background planes keep their speeds but now move on real time, at sub-pixel positions, every drawn frame, and the shader samples them "sharp bilinear" (now `ps_3_0`) so the pixel art stays crisp while it glides (user: "speed is fine it just has to have more frames so the momentum does not feel clunky"). Before, they moved on the 60 Hz game tick in whole pixels: the far plane stepped one pixel every third of a second.
- **Scrap Launcher (`ScrapLauncher`)**: damage 20 -> **26** (+30%), use time 20 -> **18**; the right-click scrap ball costs **10** steam (was 8) and deals **3.5x** (was 2.5x) (user: "increase scrap launcher damage by 30% but reduce use time a little (just a little). Also increase its right mouse button attack to consume 10 steam but deal 3.5x the damage"). Balance row updated.
- **Cursed Train Whistle (`CursedTrainWhistle`)**: damage 57 -> **50** per segment (-12%; user: "decrease cursed train whistle summon damage by 12%"). Balance row updated.

### Fixed
- **Screen shake on boss kills (`CinematicCamera`)**: every boss kill starts a 1-second slow motion round the boss just as its death cinematic locks the camera, and the slow motion runs the boss's update only about one tick in five. A camera lock lasted one update, so between the boss's updates it lapsed, the screen snapped back to the player and then grabbed the boss again: the shake (user: "our slow motion effect feature is sometimes cousing the screen to abruptly shake once killing a boss"). During a slow motion a lock now holds for 12 ticks, and the camera glides to the focus between the boss's updates.

### Verified
- **Flintsword**: it already swings directionally. Every swing, auto-reused ones included, re-aims at the cursor and turns the player to it (`DirectionalSwing`), so it never stays stuck swinging one way (user: "veridy if flintsword has the directional updating attack, if not implement it"). No change.

### Proofs
- `docs/media/2026-12-01_items-boss-bags.png`, `_items-tetanus-shot.png`, `_pet-jade-spirit.gif`, `_mob-driller-underground.gif`, `_menu-scroll-smooth.gif`, `_combat-kill-splatter.gif`, `_boss-kill-camera.gif`: offline simulations with the real sprites and constants (`tools/sim/update_0_7_0_sim.py`). Removed the proofs that showed the outdated bags, Tetanus Shot, Driller and pet: `2026-10-26_boss-trashtr0m-loot.png`, `2026-10-27_boss-trashtr0m-loot.png`, `2026-10-30_boss-tartyrant-loot.png`, `2026-11-18_items.png`, `2026-11-18_items-c.png`, `2026-11-25_mob-driller.gif`, `2026-11-30_pet-jade-spirit.gif`.

## 0.6.4 (2026-11-30)

Codebase-wide AI comment cleanup, WoW Pandaren Spirit redesign and full animation remake for the Jade Spirit pet, and removal of the custom main menu logo in favor of the default logo.

### Changed
- **Jade Spirit pet redesign & remade animations (`JadeFoxPet`, `JadeFoxBuff`, `JadeToken`, `art/coghaven/make_jade_fox_art.py`)**: redesigned the Coghaven Jade Token pet from a four-legged fox into a **WoW Pandaren Elemental Spirit** (three-crested carved lotus/cat mask head with forehead jade crescent and glowing cyan-jade third-eye gem, large luminous cyan-jade almond spirit eyes, `:3` smile, swirling jade-mist upper torso with elemental waist flame, dangling spirit arms, and a churning bronze-stone & emerald-jade cloud-vortex base), with all 24 frames (`Idle`, `Glide`, `Spirit Float`, `Settle`, `Sleep`, `Wake`, `Jump`) plus `JadeFoxBuff.png` and `JadeToken.png` remade from scratch and display names updated to **Jade Spirit** (*Espírito de Jade* in `pt-BR`).
- **Main menu logo (`CogpunkMenu`)**: removed the custom `CogpunkLogo` override and textures so the main menu uses the default Terraria/tModLoader logo cleanly lit (`drawColor = Color.White`) over the Fundamental Ruins sanctum shader background.
- **Codebase comment cleanup (`Core/`, `Content/`)**: removed over 2,100 lines of unnecessary AI-generated comments (quoted user prompts, session dates, `my call` / `user-set` / `D0..D5` meta-commentary, balance-sheet/script echoes, ASCII banners, and obvious restatements) across 500+ C# files while preserving genuine engine-quirk, multiplayer-sync, and architectural documentation.

## 0.6.3 (2026-11-30)

Upgraded Fundamental Ruins main menu screen with HLSL shadow-glow & dynamic 3D cursor illumination, seamless `fundamental_echos` and `o_bezorro` soundtracks, and 1-second slow motion on every boss lethal hit.

### Added
- **Music soundtracks (`Assets/Music/fundamental_echos.ogg`, `Assets/Music/o_bezorro.ogg`, `tools/make_music_loops.py`)**:
  - **`fundamental_echos`**: set as the soundtrack for both the **Cogpunk Main Menu** (`CogpunkMenu.Music`) and the **Fundamental Ruins** (`FundamentalRuinsBiome.Music`), using beat-locked second-pass remainder-tail wrapping + Vorbis `LOOPSTART` for gapless, click-free looping in `OGGAudioTrack` (replacing the old procedural `CogpunkTheme.wav`).
  - **`o_bezorro`**: autoloaded and exposed via `FundamentalRuinsBiome.OBezorroMusicPath` / `OBezorroMusicSlot` for the upcoming Fundamental Ruins boss *O Bezorro*, bar-locked across 48 measures at `100.0 BPM` with seamless crash-tail wraparound and Vorbis `LOOPSTART`.
- **1-second slow motion on boss lethal hits (`BossKillSlowMotion`, `BossNPC.CheckDead`, `SlowMotion.ForceZone`)**: landing the killing blow on any boss triggers a guaranteed 1-second (`60`-tick) smooth `SlowMotion` zone around the fight — firing at the exact lethal hit on Cogpunk `BossNPC`s (as the death cinematic begins), Moon Lord Core, Eater of Worlds' final segment, and all other bosses, synced server-to-clients via `BossKillSlowMotionPacket`.

### Changed
- **Main menu screen rework (`CogpunkMenu`, `Assets/Effects/MenuRuinsLighting.fxc`, `art/effects/MenuRuinsLighting.fx`, `art/ui/make_menu_art.py`)**: removed the old custom skyline menu background and built a dedicated multi-plane **Fundamental Ruins Sanctum** scene (abyssal cavern & sunken Ghedalari ziggurat with broken celestial ring-gate and twin glowing waterfalls; vaulted fluted colonnade with rune friezes, coral, kelp, and bronze aether-braziers; flanking Fundamental Stone monoliths and reflective subterranean mirror-water pool), lit per-pixel by `MenuRuinsLighting.fxc` (`ps_2_0`) with strong shadow-amplified multi-scale rune glow/illuminance and real-time 3D normal-mapped cursor lantern illumination.

## 0.6.2 (2026-11-29)

Balance and naming update across Mechanist, melee, and magic weapons and Coghaven common enemies.

### Changed
- **Diamond Cutter & Jade Refractor (`DiamondCutterBeam.ArmorIgnore`)**: increased armor penetration from `20%` to **`50%`** (shared across both weapons, tooltips, and their Combinator `ArmorPierce` trait).
- **Sparkler (`Sparkler`)**: increased damage per spark from `14` to **`16`**.
- **Trapper Chain (`TrapperChain`)**: increased damage by `10%`, from `32` to **`35`**.
- **Coghaven common enemies (`Cogscorpion`, `FlyingBuddhaHead`, `JadeGolem`)**: reduced defense across all common Coghaven enemies (`Cogscorpion` `16 → 10`, `Buddha Head` `22 → 14`, `Jade Golem` `22 → 14`), leaving `Jadey` and her `Jade Bat` / `Jade Beetle` minions unchanged.
- **Tetanus (`Tetanus`, `TetanusProjectile`)**: increased right-click charged lunge maximum damage from `2x` (`+100%`) to **`5x`** (`+400%`, `+80%` per `0.25 s` step) at the same `1.25 s` full-charge time, while keeping knockback scaling capped at `2x` so both outward and return hits connect reliably.
- **Scrappy Wand (`ScrappyWand`)**: increased damage per bolt from `18` to **`22`**.
- **Buddha Head (`FlyingBuddhaHead` localization)**: shortened display name from *Flying Buddha Head* to **Buddha Head** (*Cabeça de Buda* in `pt-BR`), preserving internal class/banner identifiers.

## 0.6.1 (2026-11-28)

Main menu rework with official Cogpunk logo & distant skyline, Ocean-style Junkyard background with emerging/submerging scraps, Westworld visibility fix & mine-railway background with passing minecarts, drifting Terraria-cloud Coghaven islands, reduced ambient leaf/tumbleweed rates, Scrappy Bow & Cak-ti reworks, Artifact anti-duplication security, and the *Rest in Peace* gravestone research node.

### Added
- **Rest in Peace (`ResearchNodes.RestInPeace`, `TombstoneHooks`)**: new research node unlocked using **5 gravestones of any kind** (normal or golden tombstones, markers, crosses, headstones, or obelisks) that prevents player deaths from spawning gravestones (`On_Player.DropTombstone`).
- **Artifact anti-duplication security (`ArtifactSystem`, `ArtifactPlayer`, `ArtifactGlobalItem`)**: assigns persistent 64-bit `InstanceId` tokens to every artifact item and tracks each world's canonical oldest instance (`ArtifactOwners`); audits world containers, racks/frames/mannequins, ground items, and entering players (`OnEnterWorld` + 1-second sweeps + multiplayer entry handshake) so if a duplicate or foreign-world copy enters, the oldest existing copy stays and the new copy vanishes.
- **Dynamic background motion**:
  - **The Junkyard**: floating scrap pieces (rusted gears, oil drums, salvage pipes) periodically emerge with sea-foam ripples, bob on the waves, and submerge back into the ocean.
  - **Coghaven**: four richly detailed Terraria-cloud sky islands (pagoda sanctuaries, moon-bridge sakura gardens, clockwork bell pavilions) slowly drift left and right across the sky and smoothly fade out at Coghaven's area borders.
  - **Westworld**: an animated ore minecart with spinning flanged wheels and a warm miner's headlamp periodically zips along the background mine railway trestle.

### Changed
- **Main menu (`CogpunkMenu`, `art/ui/make_menu_art.py`)**: replaced the procedural plaque with the official pixel-art `CogpunkLogo` (with breathing boiler firebox glow), removed the invasive front furnace and corner-gear layers, and upgraded the twilight sky, drifting dusk clouds, distant airship/aqueduct ridge, and distant clocktower/observatory skyline.
- **Junkyard background (`JunkyardBackgroundStyle`)**: redesigned in an airy Ocean-biome layout with open sky, calm coastal sea bands, separated distant scrap islands, and bobbing salvage.
- **Westworld background & visibility fix (`UndergroundVistaSystem`, `art/backgrounds/make_biome_backgrounds.py`)**: moved subterranean vistas out of cached `Main.DrawBackground` (`backgroundTarget`) into a 60-FPS `RenderLayers.Background` scene overlay strictly clipped/feathered to each biome's `Area`, skipping occluded cells and modulating by `Lighting.GetColor(tx, ty)` so surrounding caves and foreground blocks remain 100% readable; redesigned Westworld's vista as a dark timber mine gallery with a railway trestle.
- **Ambient frequencies (`CoghavenLeavesSystem`, `WestworldTumbleweedSystem`)**: substantially reduced spawn rate and active caps for Coghaven falling cherry leaves and Westworld passing tumbleweeds.
- **Scrappy Bow (`ScrappyBow`)**: nerfed volley from `1–5` uniform arrows to **`1–4` arrows** with a lower `15%` chance for 4 arrows (`28.3%` each for `1–3`, mean `2.30`).
- **Cak-ti & Mandacaru (`Cakti`, `CaktiSpike`, `ResearchNodes`, `ResearchPlayer`)**: `Mandacaru` now reveals upon obtaining a **Cactus** block instead of reading Trash-Tr0m's *Scrap Manual*; embedded Cak-ti spikes no longer vanish after 5 seconds and now radially **burst out at 7 stacks on the same enemy** even while the enemy lives (while still bursting out early if the enemy dies below 7 stacks).

## 0.6.0 (2026-11-28)

Visual quality update: Cogpunk main theme & stylized foundry `ModMenu`, custom multi-layer backgrounds for all four biomes, swaying 3-stage thematic foliage with Coghaven/Ruins dark-glow, Coghaven sakura petals & Jadey vault/biome rules, Westworld rolling tumbleweeds & Bandit/Sheriff revolver redesigns, Cursed Conductor 12-second phase-shift retargeting, Merchant shop multi-tab arrow pagination, and concise qualitative tooltips.

### Added
- **Cogpunk main theme & stylized main menu (`Assets/Music/CogpunkTheme.wav`, `CogpunkMenu`)**: custom 32-second stereo clockwork/brass main theme and multi-plane steampunk foundry title screen with scrolling skyline/boiler parallax, frame-animated interlocking gears, pooled steam/ember particles, and sculpted brass `COGPUNK` plaque logo, auto-selected when Cogpunk loads.
- **Custom backgrounds for all four biomes**:
  - **The Junkyard (`JunkyardBackgroundStyle`)**: multi-plane rusted scrap peaks, gantry cranes, refinery smokestacks, riveted pipelines, and pulsing amber warning beacons.
  - **Coghaven (`CoghavenBackgroundStyle`)**: altitude-anchored cloud sea, floating bronze-keel jade pagodas, sakura groves, and glowing sky lanterns.
  - **Westworld (`OldBrassTownBackgroundStyle`, `UndergroundVistaSystem`)**: sandstone/brass underground strata paired with a subterranean canyon, ghost-rail trestle bridge, water tower, and lantern-lit frontier vista visible through open cavern sky arches.
  - **Fundamental Ruins (`FundamentalRuinsBackgroundStyle`, `UndergroundVistaSystem`)**: sea-worn temple masonry paired with sunken Ghedalari colonnade arches and bioluminescent aether/jade rune obelisks visible through gallery window bays.
- **Thematic small foliage (`CogpunkFoliageTile`, `FoliageSwaySystem`, `BiomeVisualRetrofitSystem`)**: four biome-specific small plants (Coppercoil Sprout, Jade-Blossom Sprig, Brass-Thorn Scrub, Aether-Rune Frond) with 3 natural growth stages (`RandomUpdate`), 5 pre-baked pixel-art sway frames driven by wind and entity pass-through spring physics, worldgen + existing-world retrofit seeding, and soft bioluminescent dark-glow in Coghaven and the Fundamental Ruins.
- **Ambient biome effects (`CoghavenLeavesSystem`, `WestworldTumbleweedSystem`)**: fluttering sakura leaves falling from Coghaven's cherry trees and rolling/bouncing tumbleweeds crossing Westworld's streets and rustling scrub foliage.
- **Cursed Conductor phase-shift (`Phase.PhaseShift`)**: every 12 seconds (between passive train and lantern actions), the Cursed Conductor turns intangible/invincible, quickly fades out over 0.3 s, switches to a different living player when available (or flips flanks solo), and fades back in over 0.3 s.
- **Merchant shop multi-tab pagination (`MerchantShopPages`)**: expands the Merchant's shop across 3+ navigable 36-item tabs (`<` `[1] [2] [3]` `>` brass bar positioned cleanly at `x=264, y=invBottom+172`, clear of Trash, Savings, Bestiary, and Crafting) so all `Consumerism` exploration accessories fit while preserving sellback slots.

### Changed
- **Jadey spawn & despawn rules (`JadeySummon`, `Jadey`)**: Jadey can now only be awakened while standing inside Coghaven's Jade Vault (both sealed chest interaction and Jade Incense, plus external-spawn guard), and stays active anywhere inside Coghaven (`FightRange` expanded to 260 tiles), despawning only when all living players leave Coghaven.
- **Brass Bandit & Sheriff revolvers (`art/oldbrasstown/westbots.py`)**: redesigned with sleek stepped half-lug barrels, raised brass front sights, distinct fluted cylinders (tarnished brass ring on the Bandit's rusted iron six-shooter; gleaming gilt cylinder & ventilated silver rib on the Sheriff's Peacekeeper), spurred hammers, and flared bird's-head grips.
- **Concise tooltips & qualitative Research Node text (`en-US`, `pt-BR`)**: trimmed overly explicative item/armor visual descriptions and replaced raw numbers/percentages across Research Node descriptions with qualitative wording (`slightly`, `moderately`, `greatly`, etc.).

## 0.5.0 (2026-11-28)

Trash-Tr0m direct scrap-ball attack, wood-type knowledge rewards, Spare construction-worker armor & Sparkler striker redesigns, spark projectile conversions, Induced Combustion chaining, Junkyard mound/cache cleanup, Research UI polish, and a technical study on advanced visual effects across tModLoader mods.

### Added
- **Trash-Tr0m direct Scrap Ball Spit**: Trash-Tr0m can now crunch scrap in its furnace throat (36-tick telegraph) and lob its big `TrashTr0mScrapBall` directly at any range without needing to inhale first.
- **Knowledge tasks (`Wood:<kind>`)**: obtaining each non-default wood type for the first time (Boreal, Palm, Rich Mahogany, Ebonwood, Shadewood, Pearlwood, Ash Wood, Spooky Wood, Dynasty Wood, or modded `Wood`-group woods) rewards 1 knowledge point per character.
- **Sparkler held striker animation (`SparklerLayer`)**: firing the redesigned Sparkler animates its mechanical striker hammer slamming onto the metal tip anvil to strike sparks.
- **Technical visual study (`docs/design/visual-techniques-study.md`)**: decompiled analysis of shader illumination, fluid motion/procedural animation, glowing outlines/effects, and interactive small-plant vegetation across Starlight River, Luminance, Calamity, Terraria Overhaul, LogSpiralLibrary, and vanilla 1.4.4.

### Changed
- **Hand-made Gun (`HandMadeBullet`)**: bouncing off a wall now shatters the slug into a live `WandOfSparkingSpark` (keeping full ranged damage).
- **Scrappy Wand (`ScrappyWandBolt`)**: bolts now turn into normal Terraria sparks (`WandOfSparkingSpark`) after traveling 15 blocks (240 px).
- **Induced Combustion**: killing an enemy with an Induced Combustion spark now chain-triggers another 2–4 spark burst (guarded with a 24-generation depth cap and per-tick deduplication).
- **Spare Armor (`SpareHelmet`, `SpareVest`, `SpareBoots`)**: redesigned as a Cogpunk construction worker outfit (safety-yellow ribbed hard hat with headlamp & side ratchet cog, high-vis orange reflective vest over blue denim work shirt & leather work gloves, and blue denim carpenter pants with steel-toe tan work boots).
- **Sparkler**: redesigned with a pivoting small striker hammer poised over an exposed hardened metal piece at the tip; base damage increased from **13** to **14**.
- **Junkyard world generation (`JunkyardPass`, `ScrapMoundPass`, `TrashTr0mSummon`)**: removed secondary scrap mounds so only the main central Trash-Tr0m mound spawns in the Junkyard, and placed the locked Scrappy Trunk cache flush on ground level.
- **Research UI (`ResearchQuestion.png`, `ResearchNodes`)**: replaced the off-center plain white font `?` on teaser nodes with a pixel-centered Cogpunk-stylized brass-and-cog question mark sprite, and deduplicated node icons (`Twinkling` -> Ruby, `Consumerism` -> Lucky Horseshoe) with an automatic uniqueness check.

## 0.4.0 (2026-11-27)

Jade Golem size adjustment, Life Crystal progression guarantees, and seven new research nodes across mechanical combat, spark builds, and co-op economy.

### Added
- **Knowledge task (`LifeCrystal`)**: obtaining a Crystal Heart for the first time grants 1 knowledge point per character.
- **Can Opener** (secret node, 1 knowledge point): reveals after defeating 10 mechanical enemies and grants **+3 armor penetration** across all classes.
- **Spark secret research chain** (1 knowledge point each, connected 1 -> 2 -> 3, revealed after defeating an enemy with a spark projectile):
  1. **Sparkling!**: adds an extra 75% ignite roll (4 s *On Fire!* / *Frostburn*) to spark projectiles, raising Wand of Sparking sparks from 50% to 87.5% and non-igniting sparks to 75%.
  2. **Better Sparks**: increases spark range and extends spark lifetime by +1.0 second (+60 ticks) before vanishing.
  3. **Induced Combustion**: enemies defeated by the player burst into 2–4 random non-chaining sparks around them (15 base generic damage each).
- **Economy research chain** (1 knowledge point each, connected from **Passive Income** -> 1 -> 2 -> 3):
  1. **Consumerism**: obtaining must-have/rare non-boss exploration accessories (Hermes/Flurry/Sailfish/Dunerider Boots, Cloud/Blizzard/Sandstorm/Tsunami in a Bottle, Lucky Horseshoe, Shiny Red Balloon, Black Belt, Tabi, Climbing Claws, Shoe Spikes, Aglet, Anklet of the Wind, Water Walking Boots, Ice Skates, Lava Charm, Feral Claws, Band of Regeneration, Cobalt Shield, or their tinkered upgrades) permanently adds them to the Merchant's shop in that world so other players can buy them.
  2. **Real Estate Speculation**: your Piggy Bank generates +1 extra Copper Coin per second per housed resident town NPC (Guide, Traveling Merchant, Old Man, town pets, and town slimes excluded).
  3. **Free Market**: reduces coin shop prices by 20% and increases item sell prices by 20%.

### Changed
- **Jade Golem**: redrawn 25% smaller (`46×104` -> `34×78` hitbox, multiplane sheets, arm sheets, gores, and banner regenerated at 75% scale).
- **Underground chests**: underground Golden Chests (including Dead Man's Chests) and underground Scrappy Trunks now always contain a guaranteed Crystal Heart (`LifeCrystal`).

## 0.3.0 (2026-11-27)

Early-game progression batch (user: "after some testing with some friends i think the early game needs more resources to speed progression"): three T0 Rusted Cog weapons, the Spare armor set, clearer onboarding for The Basics in the research tree, knowledge rewards for Driller and Coghawk kills, and the 3-node Driller research chain (`X-Ray` -> `Driller+` -> `Pre-Hardmode Drill?!`).

### Added
- **Sparkler** (Mechanist, T0): 2 steam per blast, fires a shotgun cone of 4 Wand of Sparking sparks at 13 damage each and 3% base crit; crafted with 3 Rusted Cogs + 3 Copper/Tin Bars at an Anvil.
- **Flintsword** (Melee, T0): Platinum Broadsword-tier directional broadsword with a warm flint phantom slash trail that strikes off a live spark on every enemy hit; crafted with 2 Rusted Cogs + 4 Iron/Lead Bars at an Anvil.
- **Hand-made Gun** (Ranged, T0): fires a fast, zero-spread slug (18 damage + bullet) that bounces once off walls, with a 10% misfire chance to sputter out a short-range spark instead; crafted with 1 Rusted Cog + 4 Copper/Tin Bars at an Anvil.
- **Spare Armor** (`Spare Helmet`, `Spare Vest`, `Spare Boots`, T0): 3/3/3 = 9 defense (matching Iron armor's total), crafted at a Work Bench from Wood armor + 2/4/3 Rusted Cogs with spinning brass cogs; helmet +3% damage & crit, vest +10 max mana & +10 max steam (an immediate starter steam tank), boots +12% movement speed; full set releases a 5-spark damaging burst when taking damage.
- **Knowledge tasks**: first kill of a **Driller** and first kill of a **Coghawk** each grant 1 knowledge point per character.
- **Driller research chain** (1 knowledge point each, connected 1 -> 2 -> 3, revealed after killing a Driller):
  1. **X-Ray**: unlocks **Ore GPS** (4 Rusted Cogs + 2 Copper/Tin Bars at an Anvil), which opens an icon picker for any pre-Hardmode ore or gem (including Tarnished Brass and Jade) and points the Mysterious Map's compass arrow at the nearest clump of 6+ connected blocks.
  2. **Driller+**: upgrades Drillers killed by the player to drop 4-7 Silver/Tungsten/Gold/Platinum Ore instead of Copper/Tin/Iron/Lead, plus a 50% chance for 1-2 random gems.
  3. **Pre-Hardmode Drill?!**: unlocks **Driller Extractor** (4 Gold/Platinum Bars + 6 Rusted Cogs at an Anvil), the fastest pre-Hardmode mining tool (use time 8, 59% Platinum pickaxe power) which automatically extracts Silt, Slush, Desert Fossil, Rusted Scrap, and any extractable block as you mine it.

### Changed
- **Research UI (`The Basics`)**: given a double-rimmed brass root pedestal with corner brackets, pulsing aura, tooltip notice, and a bouncing `START HERE — UNLOCK FIRST` callout badge while locked so players immediately see it unlocks access to the rest of the tree.

## 0.2.5 (2026-11-27)

### Changed
- **Driller**: defense 8 (14) in Expert, -43% (user: "reduce armor of the 'driller' enemy").
- **Coghawk**: 80 life (100) in Expert, -20%, and desert surface spawn weight 0.12 (0.15), -20% (user: "reduce health and spawn chance (slightly) of the 'coghawk' enemy").

## 0.2.4 (2026-11-26)

### Changed
- **Driller**: 96 life (240) and 19 contact damage (48) in Expert, -60% (user: "its too tanky", then "reduce by 60% as cut by 60%"); it spawns a third less often underground (weight 0.12 -> 0.08; user: "too common ... reduce his spawn chance a bit", the amount my call).

## 0.2.3 (2026-11-26)

Fixes from the user's in-game test of 0.2.2 (a recording: the glaive slashes always faced right; the Cogspring Sword swung
only to the side the player faced), and the user's rule: "our melee weapons for the mod must have directional swings that
actualy track cursor position (like the diretional melee, and not like base terraria limited left and right locked swing
position)".

### Fixes
- **Jade Cursed Glaives** finally slash to the left. The cause, found by decompiling: after a projectile's AI, the game sets
  its facing from its speed (right when it isn't moving left), and the slash never moves, so it was put back to facing
  right every tick after it had turned left. That is why 0.2.0's and 0.2.2's aiming changes showed nothing. The slash now
  keeps its own facing and is drawn from its aim. The same latent bug is fixed on the Metal Wrench's parry guard (unused for
  now).

### Changed
- **Directional melee** (`Core/Combat/DirectionalSwing`): each swing turns the player to the cursor's side as it starts,
  and its arc turns toward the cursor's height and follows it through the swing (up to 75 degrees up or down). The hits
  follow the drawn blade. In multiplayer the aim is sent with each swing.
  - **Cogspring Sword**: vanilla's arc and timing turned to the cursor, the grip in the hand, its lights and phantom slash
    with it.
  - **Macuahuitl, Jade Phaseblade, Jade Phasesaber**: the same (the Phasesaber no longer turns with the movement keys in
    mid-swing).
  - **Firesaw**: its own alternating slashes, turned to the cursor.
  - Not turned: the Metal Wrench's ground slam (it already faces the cursor's side; its strike is the ground at your feet)
    and the Jade Claws (a digging tool).

## 0.2.2 (2026-11-26)

Fixes and tweaks from the user's playtest list (a patch: no new items).

### Fixes
- **Jade Cursed Glaives**: the slashes follow the cursor through the whole swing, on either side, and the wielder turns to
  face them (user: "the jade cursed glaive attacks are still not full dinamic tracking the player cursor (for example its
  never properly attacking for the left)"). The aim was taken once as each slash started and the body kept facing wherever
  it walked, so a slash behind the player swung out of the wrong shoulder. The throw turns the player to its side too.
- **Overheated players** keep their speed when they turn (user: "remove speed deceleration from turning left or right when a
  player is overheated so he cannot bypass the obligatory moving by switching direction quickly"): a new direction pressed
  while overheated turns the speed round at once (at most the run speed), so quick turns no longer keep a player still.
  Heat Management (standing still allowed) is unchanged.
- **Trash-Tr0m's slam wave** climbs 8 tiles (3) and drops 10 (6) to the nearest surface, and runs 1920 px, a screen's
  width (1008 before) (user: "so it does not vanishes and actualy reaches a full screen of range").

### Changed
- **Cogspring Sword**: its basic attack is vanilla's sword swing, drawn by the game, with its lights on it and a green
  phantom slash behind it (user: "normal sword terraria animations ... a bit quicker use time ... add a phantom slash trail
  for the swings as it is a visual rule for our melee weapons"); use time 30 (34). The hits follow the drawn blade. Its
  swings now match the Volcano's DPS (62.4) instead of sitting 12% under it. The charged slam is unchanged.
- **Jade Refractor**: a 1 second wind-up before the laser comes out (user: "jade refractor is to instant ... no steam cost
  for the wind up"): jade motes drawn into the lens, its star growing, a rising whine, the beam's line flickering in its
  last fifth of a second, then a flash. No hits and no steam during it; it only starts when the tank could pay a shot.
- **The Basics** (research): unlocked by obtaining any crafting table, and the step is met for everyone in a world once
  anyone there has one (user: "the player has to just to obtain a crafting table, and make it global"). One ore of each base
  tier until now. Still unlocked at the research table, for free.
- **Cog-launcher**: 4 steam a shot (7) (user: "decrease steam cost for the cog launcher by 3").
- **Trash-Tr0m**: 5900 life in Expert (4900; Classic 2950, Master 7522) (user: "increase trashtr0m boss health"; +20%, my
  call on the amount).
- **Jade Coin**: every form +20% (the coin 15 -> 18: bat 18, beetle 26, golem's arm 36, loong 41) (user: "increase jade
  coin summons damage"; the amount my call).

## 0.2.1 (2026-11-26)

### Changed
- **Bundle of Wands**: 25 mana a shot (28).
- **Cursed Lantern**: 16 mana a cast (7 since 0.2.0, 10 before).

## 0.2.0 (2026-11-26)

### New
- **Artifacts**: once-per-world rare drops and secret items with the artifact tag and a jade-gold rarity. They can't be
  combined at the Combinator or stolen by Delivery Drones, can't be duplicated in Journey mode, and only one artifact
  accessory can be worn at a time. A character's first pickup of each artifact gives a knowledge point and opens the
  research window's new **Artifacts** tab (a record per artifact, "?" until found). Balance: up to 80% over their
  category's anchor (D3 rule 11).
- **Jade Cursed Glaives** are now an artifact: no longer from Jadey, 1% from any enemy killed while turned to jade (once
  per world), +30% damage (27 -> 35).
- **Research nodes**: Passive Income ("?" until a piggy bank is opened; 1 point: the piggy bank makes a copper coin a
  second), Twinkling ("?" until a Crystal Lizard is killed; 1 point: rarer gems on lizards, 1-3 more gold), You Broke It!
  ("?" until an item is reforged; 30 Rusted Cogs: reforging an item with a negative modifier costs 40% less) and, under it,
  Build Terraria 2, make no mistakes. (1 point: negative modifiers rolled at the Goblin Tinkerer are rolled again a
  quarter of the time).
- **Cogfish**, caught in the Junkyard's tar pit, and the **Tar Immunity Potion** (Bottled Water, a Cogfish and 2 Tar Drops
  at a bottle: 4 minutes of immunity to the Tar Plague).

### Changed
- **Jade Golem** redrawn sideways (version 3, from the user's two references: the jade golem's look, the Ice Golem's
  side-on stance): emerald stone plates, a profile Moai head with one glowing eye, rune bands on the wrists, a bronze belt
  with its glowing core in the disc, a skirt of stone leaves; its aiming arm (37 angles), its ray and its charge in the
  emerald glow. Hitbox 46 x 104 (72 x 104 facing the screen).
- **Jade Coin**: between fights each spirit is a jade coin floating over its owner's head; with an enemy in range it spins
  up and bursts into its creature (0.23 s), and back into a coin 0.75 s after its last target.
- **Crystal Lizard**: its back's crystals are the gem it drops (eight gems, the rarer ones less often), and now and then a
  hit makes it drop its tail, which lies twitching for 4 seconds while it runs.
- **Slow motion** (crit kills, the wrench's riposte): 0.7 s, eased in quickly and out smoothly over its last quarter
  second, and held entities glide between their updates instead of stuttering.
- **Boss music**: each boss its own vanilla boss track until its own exists (Trash-Tr0m Boss 1, Tar Tyrant Boss 3, Cursed
  Conductor Boss 5, Jadey Queen Slime, Fungimancer Boss 4).
- **Jadey's arena**: the Jade Vault is 60 x 19 tiles inside (48 x 16) in new worlds; her arena is measured from the vault
  itself, so older worlds keep theirs.
- **Cogscorpion**: 85% of its size, 320 life (380).
- **Cursed Lantern**: 7 mana a cast (10; 16 since 0.2.1).
- **Rusted Cogs and Rusted Metal**: every recipe that takes them takes 20% more (rounded).

### Fixes (the 2026-11-26 playtest)
- The Ancient Research Table and the Combinator no longer close as they open; the Cogspring Sword's swing no longer drains
  the steam; Metal Wrench and Jade Cursed Glaives aim at the cursor; Rust Collectors jump; Living Tar faces the player;
  the Junkyard's water is tar; Cogscorpions walk forwards; Coghaven's arches can be walked through; the Tar Tyrant's claw
  is no longer cut by the ground; the steam gauge fills smoothly; drones never steal manuals.
- Balance: Trash-Tr0m slams more and never sucks twice in a row (and no longer leaves or enrages outside the Junkyard);
  Metal Wrench 34 and its parry removed; Jade Refractor 1 steam, Diamond Cutter 3 steam; Jade Coin's golem became a
  floating arm; Serene Tear lost its steam regeneration; +5 max steam on every item that gives it.

## 0.1.0 (2026-11-25)

The alpha: quality-of-life recipes at the demon altar and the Demon Table, banners for every enemy, knowledge-point tasks,
the economy pass, crit-kill slow motion, the Fungimancer, the Crystal Lizard, the Driller and the Toadstool, the Cogpunk
slot (locked), and the alpha description.
