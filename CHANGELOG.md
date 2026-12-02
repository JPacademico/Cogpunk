# Cogpunk changelog

Every update batch raises `version` in `build.txt` and adds an entry here, newest first: a content batch the minor number,
fixes and tweaks only the patch (user, 2026-11-26: "every following update batch and implementation should increase the
version of our mod so we keep traceability for updates"). Balance rows: `docs/balance/*.csv`; proofs: `docs/media/`.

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
