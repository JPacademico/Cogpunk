# Enemy groups

What an enemy is, so that effects can single a kind out (0.85.0, user: "create groups to better categorize enemies so we can aply diferent effects for enemy groups for gameplay and imersion purposes"). An enemy can be in more than one: the
Mechromancer is a machine and undead.

## The groups

| Group | Who (vanilla's by what the game's own Bestiary says of them) | Cogpunk's | What it does today |
|---|---|---|---|
| **Mech** (`Mechanical`) | the mechanical bosses with their parts and Probes, the Martians' machines, the Elf Copter, Santa-NK1, the Deadly Sphere | every robot of the mod, Mechactus, Trash-Tr0m, the Cursed Conductor, the Mechromancer, the Trapper, the Cog-Hog, **Horacio**, the Lethal Learning Mechanism, his duplicate and his Mind Probes | +10% damage from electricity; immune to Tetanus, and gives it by touch; the Metal Wrench's, the Cogwrench's and Hit the Joints' bonus; drops Rusted Cogs; bleeds oil and sparks |
| **Undead** (`Undead`) | zombies and skeletons of every kind, the Dungeon's Armored Bones, the Paladin, mummies, ghouls, vampires, Frankenstein, the Headless Horseman, ghosts | the Mechromancer, the Cursed Conductor and his ghosts, the irradiated zombies, the wanted zombie | +10% damage from holy attacks; You Are Dead (Literally)'s critical strikes |
| **Naga** (`Naga`) | none | the Raider, the Mage, White Fang | the only ones immune to Infused Poison |
| **Cog Cultist** (`CogCultist`) | none | the four cultists and Horacio | people, not machines: they bleed, and poison and Tetanus work on them. Only who gave his soul to become a machine is one, and **every boss of the cult is** |
| **Spirit** (`Spirit`) | ghosts, wraiths, the Reaper, the Desert Spirit | the Conductor's ghosts | leaves a cold light, no blood |
| **Construct** (`Construct`) | stone, ice, snow, armor, weapons, chests and toys that move: the Golem, mimics, snowmen, scarecrows... | the Jade Golem, the Jade Bat | falls to rubble and dust |
| **Plant** (`Plant`) | man-eaters, Plantera, walking trees, pumpkins, mushrooms | the Fungimancer, his toadstools, Mechactus | **+10% damage from fire burns**; leaves and splinters |
| **Insect** (`Insect`) | hornets and bees, antlions, spiders, scorpions, beetles, Mothron | Bezorro, the rhino, jade and armored beetles | **+10% damage from fire burns**; green blood |
| **Slime** (`Slime`) | every slime | the Tar Tyrant, Living Tar, the Blob | **+10% damage from fire burns**; gel in its own colour |
| **Beast** (`Beast`) | bats, wolves, worms, fish, tortoises, dragons... | the Salamancer, the Rat King and his rats, the crystal lizard, the Dragonete Miúdo, the Rouba-brisa | nothing of its own yet |
| **Demon** (`Demon`) | the Underworld's people, the Wall of Flesh, Krampus, the Blood Moon's demons | none | nothing of its own yet |

What an enemy bleeds shows when a slow-motion kill throws it about (`Core/Combat/KillSplatter`).

In no group: people (goblins, pirates, Martians, Lihzahrds, vanilla's own cultists, the Mocking Witch, Jadey), Demon Eyes and the flesh of Cthulhu and the evil biomes, what the Celestial Pillars and the Moon Lord send, and what is really somebody's
attack (mushrooms, bubbles, shields). The whole list, name by name, is what `tools/server-test --only groups` prints.

## Weak spots

`Core/Combat/Elements.cs`: an attack is **electric**, **holy**, **fire** or none of them. Machines take 10% more from the first, the undead from the second, after their defense (user, 0.88.0: "mech enemies and bosses should take 10% more electric damage ... change the other situational damage weakness to 10% aswell instead
of 20%"; a fifth before). The weapon's tooltip says so.

- **Electric**: the Thunder Zapper, the Storm Spear, the Magnet Sphere, the Electrosphere Launcher, the Influx Waver, the Charged Blaster Cannon, the Lightning Auras, the Zapinators. A Naga's lightning too, when it strikes a machine.
- **Holy**: everything of the mod's Holy damage class (the Shining Star), the Incense Mace's censer; Excalibur and True Excalibur, Gungnir, the Light Disc, the Hallowed Jousting Lance, the Pwnhammer, Holy Arrows and their stars, Holy Water, the
  Rainbow Rod, and the Empress of Light's weapons (her Bestiary entry has her cleanse the land in the Hallow's name). Of the **Paladin's Hammer** half (0.91.0, user: "make so the paladin hammer deals half of its damage as holy damage (scaling with melee damage)"): half of its blow is melee as ever, the other half a holy
  strike of its own that ignores defense and takes 10% more from the undead (`Content/Dungeon/Weapons/PaladinsHammer.cs`). Melee damage raises both halves; a critical blow doubles both.

- **Fire** (0.90.0): flame itself: flamethrowers, fire and cursed flame magic, flaming, Hellfire and cursed ammo, shadowflame weapons, flares, meteors, the Solar Eruption and Daybreak, the Volcano, the Brand of the Inferno, the molten tools; the Sparkler, the Hellsparkler, and the Firesaw and the Fel Firesaw while they burn. A weapon that merely gives a burn (the Dark Lance) isn't.

**Water** (0.90.0, user: "make so enemies on water or with the wet effect recieve 10% extra electric damage and -10% fire damage"; `Elements.Wet`): an enemy in water, or with the Wet effect on it, takes 10% more from electricity, added to a machine's weakness and to its shocks, and 10% less from fire, the blow and the burning after it: a wet slime burns like anybody else.
Lava, honey and shimmer are no water. Players get neither.

**Water weapons** leave whoever they hit wet for 10 seconds (0.91.0, user: "yes water weapons should make enemies wet"; `CogpunkSets.WaterShot`, `Elements.Drench`): the Aqua Scepter, the Water Bolt, the Nimbus Rod, the Bubble Gun, the Razorblade Typhoon, the Flairon, the Tempest Staff's sharks, wet rockets and the
Wet Bomb, thrown Holy, Unholy and Blood Water, and the mod's own Barrel Gun. The Water Gun, which does no damage, wets for 25 seconds, as in vanilla. Their tooltips say so. It is no harm by itself, so machines and bosses that shrug off every debuff (the Destroyer, Probes, Martian machines) get wet as well; hit one part of
a worm and all of it counts as wet. What takes no effect whatever (shields, barriers) stays dry, and so does an elite that is immune to debuffs.

**Fire burns** (0.86.0, user: "make so plants insects and slime enemies take more damage from fire burn effects (20%)"; `Core/Combat/Burns.cs`): On Fire!, Hellfire, Cursed Inferno, Shadowflame and Daybreak take a tenth more life (a fifth before 0.88.0) from plants, insects and slimes, once, however many of the
three an enemy is. It is the burning that counts, not the blow that lit them; Frostburn is cold. The research node Pyromania makes the player's own burns last 1.5 seconds longer on everybody.

## Shocked!

`Content/Electric/Shocked.cs` (0.88.0, user: "Add a new debuff effect called "Shocked!" it should increase electric damage taken by 5% and can stack up to 3 times, o the third stack it should briefly stun (1.5s) and consume all stacks ... Shocked debuff on bosses should not stun but still
consume the stacks"): every electric hit puts a stack on whoever it hurts, **enemies and players alike**. A stack is 5% more electric damage, on top of a machine's weakness, for 8 seconds; the third stuns for 1.5 seconds and takes all of them away. Bosses and mini-bosses, and worms, only lose them. The third also takes half of what its blow took once more, from bosses, too (0.91.0, user: "instead of a fixed 30 damage for the lightning proc make it 50% of the damage that caused the
proc as bonus damage"): on an enemy a second number beside the first, on a player part of the blow. Two stacks are at
least half a second apart, and for 5 seconds after a discharge nothing charges its victim again (my calls: a fast weapon would stun without end).

- **How it looks** (0.91.0, user: "it needs to be better looking and less invasive a bit more discrete so it does not appera too atention grabing and looks better on big bosses (instead of full covered in electricity rays)"; `Content/Electric/ShockArcs.cs`): thin arcs that keep to the outline of the body and leave the body itself alone. One stack: about a quarter of the time a
  spark runs a few arcs' length along it; two stacks: two sparks. The discharge runs once round it, both ways from one point, in a third of a second. A big boss gets as few as a slime, only longer ones; of a worm's parts one in six shows any.
- **On enemies**: the electric weapons above; a Naga Mage's lightning on the nagas' rivals.
- **On players**: vanilla's Martian Turrets and Gigazappers, the Lunatic Cultist's lightning, the Vortex's, the Etherian Lightning Bug (its touch and its zap), a jellyfish while it discharges; the Naga Mage's rays and whoever is under her lightning shield; the Lethal Learning Mechanism's net and gates. Vanilla's
  Electrified takes more life from somebody who is charged. A live catwalk of the disposal facility stuns at once, as before, and takes the stacks with it; so does the current in the Lethal Learning Mechanism's tentacles.

## For new content

- **A new enemy joins its groups** in its `SetStaticDefaults`: `CogpunkSets.Beast[Type] = true;` (`Core/Systems/CogpunkSets.Groups.cs`). A new boss of the Cog Cult is `CogCultist` and `Mechanical`; a new cultist is `CogCultist` alone.
- **A new electric or holy weapon** sets it on its projectile, `CogpunkSets.ElectricShot[Type] = true;` or `CogpunkSets.HolyShot[Type] = true;`, or, if its own swing is, on the item (`ElectricBlade`, `HolyBlade`). An enemy's shot goes into `ElectricShot` as well: it then shocks players by itself. An enemy whose touch is electric goes into `ElectricTouch`, or, if it is so only at times, says when: `ElectricCharge.LiveWhile`. A holy projectile that should also go through defense takes
  `HolyDamageClass` instead.
- **A new water weapon** sets `CogpunkSets.WaterShot[Type] = true;` on its projectile: it then wets whoever it hits, and its weapon's tooltip says so.
- **A new weapon of flame** sets `CogpunkSets.FireShot[Type] = true;` on its projectile, or `FireBlade` on the item if its own swing is; one that is so only at times says when (`IElementAtTimes`, the saw swords).
- **A new fire burn** sets itself in its buff's `SetStaticDefaults`, `CogpunkSets.Burn[Type] = true;`, and multiplies the life it takes by `Burns.Factor(npc)`. Pyromania then lengthens it by itself.
- **Ask** with `CogpunkSets.Is(npc, EnemyGroup.Plant)`, or for several groups at once with `CogpunkSets.GroupsOf(type)`. They are named tModLoader sets, so other mods can read them and add their own enemies.
- **An immunity that goes by group** belongs in `Content/EnemyImmunities.cs`, which runs when every mod's enemies are there.
