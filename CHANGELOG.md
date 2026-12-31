# Cogpunk changelog

Every update batch raises `version` in `build.txt` and adds an entry here, newest first: a content batch the minor number,
fixes and tweaks only the patch (user, 2026-11-26: "every following update batch and implementation should increase the
version of our mod so we keep traceability for updates"). Balance rows: `docs/balance/*.csv`; proofs: `docs/media/`.

## 0.102.0 (2026-12-31)

- **The Werewolf of Wall Street, drawn anew** (user: "improve werewolf of wall stree design, his suitcase is going bellow his feet and it fell bwllow average in quality for our town npcs"): a real wolf's head now, with a long muzzle, a scowl and a spiky mane; an open charcoal pinstripe jacket over a burgundy waistcoat with a gold chain, white cuffs and spats, a tail. His case hangs from his hand and ends above the ground, and lies on his lap when he sits. His shimmered form is a white wolf in navy.
- **Every boss after Horacio +5% life and damage** (user: "increase health and damage for all bosses after horacio by 5%"): the four mechanical bosses, the Rat King, Plantera, Bezorro, the Salamancer, the Golem, Duke Fishron, the Empress, the Fungimancer, the Lunatic Cultist and the Moon Lord, their attacks included. The Queen Slime comes before Horacio and is as she was.
- **The Puzzling Altar**, a secret quest in the Fundamental Ruins (user: "a interactable that opens a menu were the player have to finish off a Jigsaw puzzle of a runic drawing, but theres only one piece on the table and the players have to find the other 4 pieces scattered arround the ruins"). Its window has the drawing's bed and the pieces: drag one, turn it with a right click, let it go near its place and it stays. The missing ones are shadows, each with a hint.
  - The four: 1% from any enemy of the ruins (elites 3, 6, 12 and 25%: mine); under water in the drowned hall; one that goes to another of four places every five seconds; and in the ruins' chest. A piece that is lost comes back where it was, and nobody has to have all of them: whatever each player carries goes on the altar as they open it.
  - The last piece turns the table to **runic dust**, from one end to the other, and shows the research **Knowledge Lost in Time** (3 points): whatever an enemy you kill drops less than one time in ten falls a fifth more often, 1% becoming 1.2%. "Under one in ten" is my line for what is rare. It counts for vanilla's enemies and other mods' too, and leaves every other drop alone.
- **Enchanted and Exalted Cog Orbs** (user: "enchanted orbs can be used when improving to increase the minimal margin of the buff to 20%-40% and ealted to 30%-40%"): two small sockets beside the Ascension Table's own on the Improve tab; the orb chosen there is used up on top of the Cog Orbs (mine). Elites drop them, higher ranks more often, and never two of the three orbs at once: Fel 4, 8, 17 and 50% (as before), Enchanted 4, 7, 14 and 28%, Exalted 1, 2, 5 and 14%.
- **The Divination Orb has a source** (user: "Make so bezorro, salamancer, fungimancer, and moonlord drops a single divination orb on first kill"): one from each of the four, once in a world. Where one of them had already fallen, his next defeat gives it (mine).
- **Current Affairs**, a secret quest in the Hellish Data Center (user: "the room with the chest only opens when the player makes so all coils on the facility kill at least one enemy, coils that already did infuse get a visual queue effect"): the room over the lift is a vault now. The Tesla coils are blue, and one that has killed an enemy turns green, its rings, its lightning and its light; the vault's door has a lamp for each, and slides open with the sixth. Nothing gets past it before: no tool, no drill, no teleport, no hand through the wall. Worlds that have the building already get the door as they load.
- **The Tesla Coil is an artifact** (user: "make so the tesla coil of the data center chest is now an artifact placeable item"): one to a world, set down and taken up as often as you like, and still the same one. Its chain is yours to give.
- **Co-op** (user: "verify coop compatibility and ensure no desync glitches"): the server alone decides what drops, who caught which piece, where the sleepless one is, which coil has fed and when the door goes; whoever joins in the middle is told all of it, and what is told is checked before it is believed.
- **Found and mended on the way**: looking at the real thing for once, the altar's end was a white blob of runes, the altar stood two pixels over its floor, the vault's lamps went out as its door began to move, and the drill could still take the vault's walls.
- Checked on the test server: the altar's quest from its first piece to its last, with pieces lost and found again and the drawing put together by a mouse; each of the six coils fed by a stroke of its own, and the vault's door against picks, bombs, the drill, teleports and a hand through the wall; the Tesla Coil set down, copied and taken up; 60,000 kills for the rare drops (948 more with the node, 937 due); every orb's odds; what the server sends of all that and what somebody who joins is told; and a coil's stroke followed tick by tick as another player's machine works it out. Both quests were set up right in an older world, where they were played to the end, and in two fresh ones, a small and a large. The altar, its pieces, the coils, the door, the Improve tab and the research menu were drawn there by their own code. Every older suite was run again. **Nobody has seen any of it in the game yet, and no two real players have tried it.**
- Proofs: `docs/media/2026-12-31_town-werewolf-of-wall-street.gif`, `_secret-puzzling-altar.gif`, `_secret-puzzling-altar-ruins.gif`, `_ascension-enchanted-and-exalted-orbs.png`, `_data-center-coils-and-vault.gif` (`tools/sim/update_0_102_0_sim.py`); made anew with the new looks: `_ascension-table-tabs.png`, `_ascension-table-at-work.gif`, `2026-12-30_hell-data-center.png`, `-rooms.png`, `-gate.gif`, `-core.gif`, `2026-12-21_town-broker.gif`, `.png` and `_town-emote-chats.gif`; the film of the green coils is gone.

## 0.101.0 (2026-12-31)

- **The Ascension Table** (user: "serves to improve/modify/cleanse a reforged tiered equipment using cog-orbs"), with a window of six tabs. It works on what a modifier (Legendary, Warding, a Mechanist's Overclocked...) is made of: its single stats.
  - **Improve**: a stat at random gets 10 to 40% of its own value better, turns gold in the tooltip and can't be improved again. It costs Cog Orbs: more for a rarer item and a better modifier, and more for every stat already improved. A drawback gets smaller instead (mine).
  - **Extract**: the improved stat you choose goes into a Hollow Orb and the item is destroyed. A filled orb says what is in it and doesn't stack.
  - **Imbue**: a filled orb's stat goes on another item, for Cog Orbs, over the one it has of that kind. It fits where one of the item's own possible modifiers has that stat (mine).
  - **Corrupt**: a Fel Orb adds one more stat of any modifier the item could have, good or bad, in fel green. Once, until the item ascends.
  - **Ascend**: with every stat improved, a Divination Orb makes them the item's own for good, in blue, and it can be reforged again, up to 10 times. The corruption stays with it (mine). There is no way to get that orb yet, as you said.
  - **Cleanse**: a Cleansing Orb takes everything off.
  - An improved or corrupted item can't be reforged or sold; an ascended one can be reforged, but not sold until it is cleansed.
  - **Nothing is paid before it is done**: the orbs go and the change comes in the same moment, and a window that closes on the way costs nothing.
- **Banned Cultist** (user: "add a new town npc to our mod called "Banned cultist" it can appear after horacio is defeated"): a bald old engraver with a white beard, half of his broken mask still on, one brass arm, and their sign on his apron crossed out in red. He sells the table (15 gold before the shops' 60%) and **disenchants**: an item with a modifier becomes Cog Orbs, by its rarity and its modifier, for 20 silver an orb. An improved item gives as many as before. He won't take artifacts apart, there is one to a world.
- **Orbs**: Cog Orb; Fel Orb, dropped by elites alone (1 in 25 bronze, 12 silver, 6 gold, 2 infernal); Hollow Orb (10 Cog Orbs and a Dark Shard) and Cleansing Orb (10 and a Light Shard), made at the table; Divination Orb.
- **Hallowed Goggles** (user: "add a hallowed bar armor for the mechanist class. inspect the other hallowed bar armors for the design as it should not diferentiate much from them"): vanilla's Hallowed armor is one plate and one pair of greaves with a head for each class, so this is the Mechanist's head: 16 defense, 12% damage, 10% critical chance, 90 steam, and the same set bonus. 12 Hallowed Bars.
- **Irradiated Scales** (user: "reduce crowd damage for the scales"): an explosion's 150 damage is shared by all it reaches, no longer given to each. With six enemies close together the scales are worth 1.7 accessory slots now, not 3.1. Critical Mass comes to 2.2 there (3.7 before): what is left is the time it burns with so many kills. At a boss nothing changes.
- **Jadey** (user: "increase down time for jadey a bit, while above half health"): two thirds of a second more rest after each attack until half of her life is gone.
- **Found and mended**: no Mechanist weapon could ever be reforged, or came with a modifier: one line was missing in their damage class. They take the universal modifiers and their own twelve now.
- **The Combinator**: an improved weapon goes in and comes out as it was. A combined weapon that was itself improved, corrupted or ascended has to be cleansed before it can be taken apart, or that work would be lost.
- Checked on the test server: every modifier's stats, 3000 items improved, 4000 corrupted, ten ascensions; 1500 items of all kinds saved, sent, copied and refreshed without a change, and a whole character's file saved and loaded; what becomes of a broken or a newer save; the windows' work tick by tick, and both opened, filled, left and shut as a player does it; the goggles' set; the drop odds. Both windows were drawn there by their own code, on a graphics device the server has been given: every tab and refusal in both languages, the mouse on every spot. **Nobody has seen any of it in the game yet, and no two real players have tried it.**

## 0.100.0 (2026-12-31)

- **Nothing breaks a dungeon but the Drill Containment Unit** (user: "data center should be unbreakable so players cant destroy it to bypass the golem requirement. our other dungeons area should aswell like fundamental ruins and the disposal facility. Only the drill containment unity should be able to mine the dungeons"): the Hellish Data Center, the Ancient Disposal Facility, the Fundamental Ruins and the Jade Vault: blocks, walls, catwalks and what stands in them.
  - **What did break them until now**: a wall in your hand swapped any wall of theirs (vanilla asks nobody about that), a hammer took the ruins' walls, an actuator and dynamite their platforms and spikes. A meteor no longer lands on any of them, nor on the Hidden Grotto or the tar pit.
  - **No way round the ruins' wards either**: with a Rod of Discord one got into the ruins from the rock between their rooms, and by sinking through the roof in shimmer. No teleport lands in a room while they are shut now, and whoever is in one all the same is set down outside, as in the other two.
  - **The drill** digs all of it, at any time, for everybody to see. It leaves what a dungeon can't do without: the Fundamental Stones, the glyphs and the sealed gate, the Salamancer's lever, the data center's six coils, and the floor under them. What it has dug stays dug: from then on the game no longer mends that dungeon as the world is loaded. The data center's blocks drop nothing yet.
  - The Hidden Grotto, the tar pit and the bricks under the stone at spawn stay closed to it as well: the grotto's and the pit's one way in was the user's wish.
  - The ruins' bricks, runes and coral can be taken up again when you have set them down in a house of your own (nothing could until now).
- **Tesla coils** take 500 from an enemy, not 800 (user: "reduce the damage on enemies to 500 for the tesla coil"). A player still loses 200 in Expert.
- **Irradiated Scales** burn for 10 seconds, not 15 (user: "irradiated scales should now lit up for 10 seconds without node upgrades. so its 10 seconds charging and 10 seconds lit").
- **Their chain, the user's own now** ("irradiated scales node chain adjustments: ..."). Three nodes have new names or places, so that each is called what it does; whoever had some of 0.99.0's has as many now.
  - 1 **Geiger Counter**: "should light up faster when the player takes damage, -1.5 seconds of charging time when takes damage".
  - 2 **Decontamination**: "should cleanse a random debuff upon activation (except potion sickness), adds 5 seconds to the duration".
  - 3 **Chain Reaction**: "All attacks while active aply irradiated (dot damage, explode when dies) and if they die with the debuff they explode dealing area damage (6 blocks) and spreading the debuff, debuff should last 2 seconds". 50 damage a second and 150 an explosion, whatever the enemy's armor (mine). Enemies glow green while they have it.
  - 4 **Hot Zone**: "alies in a area arround you get the positive effects of the scales when it is active (except active skill and duration extending effects)". 50 blocks (mine). An ally has scales of light down their back as long as it lasts. Half-Life counts: the first of you who would have died is saved, and the scales are out for all.
  - 5a **Critical Mass**: "it lasts only 5 seconds but every kill and git taken while active increases duration by 2 seconds up to 1 minute, player gain increased regeneration while active". 5b **Half-Life**: "a hit that would be fatal while the scales are active puts them out and heals 120 health instead, they cant charge again for 3 minutes after that, player gain increased regeneration while inactive". 4 more life a second on either side (mine).
  - 6 **Omega Ray**: "gains a active skill that can be used while the scales are active and fires a high damage continuous beam ray for 2.5 seconds, the scales are depleted after the skill and need to charge again. the player suffes a bit os continuous knockback force while it fires and it has a brief slow motion effect before firing, it should have a 3 minute cooldown and should track the cursor slowly so its a bit hard to manage the aim while firing". Her sun gathers in both your hands while time slows, then her beam: 4000 damage a second before the bonuses of the class you are best at, through everybody up to the first wall (mine). It turns 62 degrees a second. No weapon meanwhile. Its key is set in the controls, like every skill's.
  - **What it is worth** (docs/balance/artifacts.csv): at one boss 1.1 to 1.5 accessory slots with everything researched, inside the 80%. **In a crowd it goes over**: every death explodes, so with three enemies close together it comes to about 2 slots, with six to 3.7.
- Checked on the test server only: every way to break a dungeon at every tile of the four, the drill through the game's own messages, every step of the chain, an ally's side with a second player, and what other players see of the beam and the clouds. Nobody has seen it on a real screen yet.

## 0.99.0 (2026-12-30)

- **Fel Firesaw** (user: "add the firesaw upgrade it should be caled "Fel Firesaw" and crafted with cursed flames a firesaw and titanium/adamantine. it should be slightly stronger than other weapons from this tier and should aply cursed flames on right click but consume more steam (ensure cool design based on the original fire saw but with the cursed flame aspect)"): the Firesaw, 12 Adamantite or Titanium Bars and 15 Cursed Flames at a Mythril or Orichalcum Anvil. The same saw grown up: a horned skull bites a bar of dark titanium with fire in its slots, a brass engine with green hazard stripes and a hose that glows, a caged flame for a pommel. Its swing is the Firesaw's own; right click sets the bar in cursed fire: 2.5 tiles longer, Cursed Inferno for 5 seconds, and the cut goes on burning in the air for a moment. 92 damage: 232 a second, 258 burning, beside 203 for the Titanium Sword, 190 for the Adamantite one, 236 for Frostbrand and 246 for Excalibur, the next tier's. 4 steam a cut and 10 a burning one (3 and 6). The amounts, the damage and the steam are mine.
  - The Combinator takes it, too: its fire goes over to the other weapon.
- **Dragonete Miúdo** (user: "should only spawn from the left side of hell for lore purposes and it should have a chance to drop soul of light on hardmode"): the left half of the Underworld, and a Soul of Light one time in five in Hardmode (as often as vanilla's own enemies leave a soul; mine). The bestiary says so.
- **Coghaven's chests** (user: "improve the design of pagoda and coghaven chests so they look cooler. pagoda chest should be the biome chest of coghaven (add a post plantera biome key like the other biome chests). No specific weapon yet"):
  - **Pagoda Chest**: a two-tiered pagoda of red lacquer and jade tiles whose roof goes up on pistons when it opens. **Jade Vault**: Jadey's fox mask on the lid, its eyes open and five tails swaying over it as long as she is unbeaten.
  - **The biome chest** is the locked one at the top of the pagoda: chains, a jade padlock, two lanterns. The **Pagoda Key** opens it, once Plantera has fallen, and is used up. In Hardmode anything worth a coin in Coghaven leaves the key 1 time in 2,500, as vanilla's biome keys. (The key had no source and the chest no such rule before.)
  - Until its weapon exists it holds jade, Souls of Flight, a Life Fruit, Gravitation Potions, healing potions and gold (mine). In worlds you already have it is filled once, if it hasn't been opened.
- **Tesla coils of the Hellish Data Center** (user: "Improve the effects of the tesla coils towers from the data center area they should charge with time (10 seconds) and deal eletric damage to the closest target (player or npc) when charged (5 blocks range only) then recharging again, make it unbreakable like a enviromental trap but the top chest should contain one for the player to place were he wants"):
  - **How it looks**: drawn anew. Five rings of glass light up from the foot, one every two seconds, and sparks climb from one to the next; full, the crown burns, lightning leaps off it and motes are drawn in from as far as it reaches. It feels its way to whoever is near for half a second, thin light growing longer with a whine, then strikes: real lightning, the Lethal Learning Mechanism's, in green. After that the winding is red-hot and smokes.
  - **How it works**: the nearest player or enemy within 5 tiles of the tower and in sight; behind a wall nobody. 200 damage to a player in Expert before armor (100 in Classic, 300 in Master), between the two worst traps of the Lihzahrd Temple, 800 to an enemy, and it shocks. It stays charged until somebody comes. Townsfolk and critters are spared. All these numbers are mine but the ten seconds and the five tiles.
  - **The building's own six** can't be broken, nor the floor under them. The highest locker holds a **Tesla Coil** to put wherever you like, one a building; in worlds that have the building already it is laid in there. Yours can be picked up again.
- **The fifth Fundamental Stone** (user: "the fifth fundamental stone should be allways located on spawn and looses its shield when moonlord is defeated. Now all stones have a place and requirement just work on the puzzle for the activation order (if not already working)"): the cross stands on a few of its bricks beside the spawn point, a few steps away on level ground, in every new world, and its shield falls with the Moon Lord. In worlds you already have it is put on the nearest ground nobody has built on; if there is none the chat says so.
  - **The puzzle worked already**: all five touched in the poem's order stay awake for good, in any other they fall asleep again. Tested by touching each where it stands. **It can't be finished yet**: the stone in the data center waits for that area's boss, which is the user's to give.
  - Found on the way: one of the new test worlds had no Westworld, so no sun stone and no Cursed Conductor either. It now looks further out when the desert's middle is full.
- **Rusted Hook** (user: "add a pre hardmode hook called rusted hook that can rarely drop from enemies on the mech invasion"): a three-fingered grab off some dead machine on 27 tiles of chain, its claws shutting where it takes hold. Shorter than a Diamond Hook, but it pulls faster (13 px a tick to 11). 1 in 200 from the Mech Army's machines and 1 in 20 from a Jaeger, only while the army is here. The odds and numbers are mine.
- **The Irradiated Scales' chain** (user: "build the node chain for the salamancer artifact"): seven nodes, all of it mine. They grow out of the scales' own round, which is untouched: they light up, they burn, they go out. Every step costs Glowing Residue, which had no use until now.
  - **Geiger Counter**: they light up 5% faster for each enemy near, up to 25%; a boss is enough for all of it. They tick.
  - **Fallout**: while they burn they count what each enemy takes from you (a small trefoil over it, in a ring that shows the time left). As they go out all of it goes off: a little mushroom cloud on each, 5% of its count, and half of that to whoever stands near.
  - **Decontamination**: as they catch, every debuff burns off you, but Potion Sickness.
  - **Chain Reaction**: a counted enemy that dies while they burn goes off at once, and its count goes over to those it catches.
  - The fork. **Critical Mass**: they burn 10 seconds instead of 15, and the clouds are three times as strong. **Half-Life**: a blow that would kill puts them out instead ("Scram!"), her shell of hexagons snaps shut round you, and you keep half of your life; they stay cold for 2 minutes.
  - **Omega Ray**: a sun gathers over your head in the last second and a half, and as the scales go out her last light leaves in one beam at whoever you hurt the most, through walls and everybody.
  - **Measured** as shares of a Destroyer Emblem and a Worm Scarf added up: 0.96 of an accessory slot bare, 1.03, 1.30 with Fallout, 1.53 at Critical Mass, 1.75 at the end (1.57 on the other path, and a life saved); the limit is 1.8. The ray had 6% first, which came to 1.81: 5% now. Since everything is a share of damage you have dealt, slow and fast weapons get the same out of it.
- **Tested** on a dedicated server without clients (`tools/server-test --only batch99`, in two older worlds, and `worlds`, in 14 new ones of all three sizes), and all the older suites. What the others see of the new projectiles was held against their owner's (`COGTEST_MIRROR=1`): nothing apart.
- **Not seen in game**: nobody has looked at any of this on a real screen or heard it, and two real players have not tried it together.
- Lightning is the engine's now (`Core/Visuals/LightningFx`), since two things use it.
- Proofs: `docs/media/2026-12-30_mechanist-fel-firesaw.gif`, `_coghaven-chests.gif`, `_stone-at-spawn.gif`, `_mech-army-rusted-hook.gif`, `_artifact-irradiated-scales-chain.gif`, `_artifact-irradiated-scales-chain-reaction-and-half-life.gif`, `_research-irradiated-scales-chain.png` (`tools/sim/update_0_99_0_sim.py`); made anew with the new coils: `_hell-data-center.png`, `-rooms.png`, `-gate.gif`, `-core.gif`.

## 0.98.0 (2026-12-30), the first Beta

- **Beta** (user: "Lets start Beta version take it out of Alpha since theres already a great ammount of polished content"): the mod is called "Cogpunk (Beta)" now, in the game's list, on Steam and in the README. The two descriptions (user: "update the mod description to accomodate recent updates") name the new area, the Lethal Learning Mechanism, the chains of the artifacts, the weapons for every class and the elements. The advice to back up worlds and characters stays.
- **The Orbullom as it was** (user: "undo these you did "Each enemy carries one star debuff at a time." and "Cosmic Revelation ends after 12 seconds at most (it was 15)." and keep it dont try to rebalance again"): both undone. Every shooting star leaves its debuff again, however many an enemy has, and a Cosmic Revelation lasts up to 15 seconds. It is written down in CLAUDE.md that its numbers are to be left alone. Measured once for the record, beside the stage's best headpiece: 12% over it at Alignment, 60% at Constellation, 68 and 72% at the fork, 18 to 25% at the end; with every floating star caught 35, 97, 108 to 113 and 79 to 91%.
- **Rhino Helmet**
  - **10% melee speed** (user: "keep the melee speed to the rhino helmet but make it 10% now instead of 12%"), at every step. Measured beside the best head the game has: bare it adds 40% to a swordsman's damage (the Hallowed Mask 32%), 43 to 50% at Payback, 41 to 54% at Beetlemania (36%), 44 to 62% at the fork, 24 to 31% at the end (the Solar Flare Helmet 25%): 73% over its anchor's bonus at the most.
  - **One look** (user: "i did not like the rhino helmet version. Keep the previous design and make it so it does not change independent on what bifurcation the player chooses"): Bezorro's horns, whatever is researched. The Kabuto's and the Juggernaut's helms are gone, and so are their pictures; the two nodes have new icons (a shell and a horn), since the old ones showed those helms.
- **New area: the Hellish Data Center** (user: "add a new area called "Hellish data center" to the right of hell biome. its suposed to be a hellish facility of the cog cultists powered by the energy of a fundamental stone were they researched a way to use fel infernal energy to "ascend" into mechanical beings. This area should have one of the fundamental stones and should only be available after golem is defeated (build cool ifernal barrier effect). I will give enemies and boss on future updates, focus on ambience and level design").
  - **The place**: 284x142 tiles at the right end of the Underworld, one a world, drawn by hand on a map. A causeway over the lava, a front with the cult's sigil and the gate; an intake hall with an idol; a lift shaft between an operating theatre, a gallery of people in pods, halls of server racks, a cable loft, the works with their furnaces and a reservoir of lava; then three ways, through a choir of empty robes before an organ of steam pipes, through an archive of minds in jars, or through a duct, into the core. There the fleur's Fundamental Stone stands in a turning ring that draws the light out of it, blue where it leaves the stone, green where the ring takes it, and sends it up a trunk of pipes: the stone that lost its place in the tar pit in 0.78.0 (which stone is my choice).
  - **The seal**: a sheet of green fire between two rows of nozzles, the cult's seal burning in it and an eye that follows whoever comes near. It throws back whoever touches it, on foot, dashing, mounted or on a hook, and a ring runs through the fire from there; it burns nobody (mine). When the Golem falls it cracks and burns away before your eyes. Until then there is no way round it: nothing the building is made of breaks, blows up or can be switched off, and no teleport lands behind the gate.
  - **The ambience**: once every seven seconds the stone beats, and a line of fel light runs from the core through the floors to the gate; every rack, lamp and pod it passes answers. Servers hum, fire roars, embers rise; windows look out on hell; four signs and seven logs tell what was done here, in English and Portuguese. Music: the game's own Otherworldly Underworld until the area has its own.
  - **Nothing spawns inside yet**: its enemies, its boss and what they leave are the user's to give, and the stone stays sealed until that boss exists. The six lockers hold what the Underworld's chests hold (mine).
  - **In worlds you already have** it is built when the world is loaded, if nobody has built at the right end of the Underworld; if somebody has, nothing is touched and the chat says so. A natural locked chest in the way is carried elsewhere in the Underworld with what is in it.
  - Its height follows the lava of each world, three tiles over it, and each time a world is loaded it is dried and mended.
- **The Cogpunk logo in the main menu** (user: "chance the main menu logo to be the cogpunk logo i give on this prompt"), every pixel of it as it was sent, at a whole size on any screen, never swaying. The steam from its chimney and the glow of its firebox are mine.
- **Multiplayer visuals** (user: "verify multiplayer visual compatibility for the new weapons and effects"): the test server now gives every projectile a double that hears only what the game tells other players, and compares the two on every tick. Run over all eight whips, the lance, both artifact chains, the Amber Hammer, the Eternal Fruit, the bosses' shots and every weapon of the mod. Four things were wrong for the others and are fixed:
  - spikes that burst off an enemy (cactus, Chimera Whip, Mechactus Core), fading souls and the ghost train's wagons went on standing there: the game forgets an update asked for from outside a projectile's own turn (`Core/Networking/OutsideUpdates`);
  - the Lockjaw's jaws never shut on a hit;
  - the Orbullom's stars didn't light up inside somebody else's globe;
  - the Kabuto's shell vanished without opening.
  - One older thing is left: the Mice Bot's bite, which others see as its idle picture.
- **Every new world has its Hidden Grotto** (found while making test worlds): in one of 19 two of the game's own protected places lay right under the right beach, no attempt fitted, and the world had one Fundamental Stone too few. It now looks farther inland and deeper when the beach is full.
- **What the disposal facility and the data center are made of** shares one set of bases now (`Core/Templates/StructureTiles`), and the Fundamental Stones can't be broken by other mods' code either.
- Tested on a dedicated server without clients (`tools/server-test --only batch98` and `worlds`): the area cell by cell in 19 new worlds, one of them large, and in two older ones, no way round the gate, the seal against walking, dashing, mounts, hooks and teleports, its fall with the Golem, what breaks tiles, saving and mending, and the lava settling three times over; and all the older suites. In one of the new worlds lava fell from the ceiling and ran over the causeway into the halls: what hangs higher than the causeway before the front is drained since.
- **Not seen in game**: nobody has looked at the area, the seal or the logo on a real screen or heard it, and two real players have not been in it. The previews are drawn from the mod's own sheets, its own shader and the tiles the test server really placed.
- Proofs: `docs/media/2026-12-30_hell-data-center.png` (the whole place), `-rooms.png`, `-gate.gif`, `-core.gif`, `-stacks.gif`, `2026-12-30_menu-logo.gif` (`tools/sim/update_0_98_0_sim.py`); made anew: `artifact-rhino-clash.gif`, `artifact-rhino-kabuto.gif`, `artifact-rhino-juggernaut.gif`, `research-rhino-helmet-chain.png`, `artifact-orbullom-elements.png`, `research-orbullom-chain.png`. Deleted: `artifact-rhino-forms.png`.

## 0.97.0 (2026-12-30)

- **All eight whips move anew** (user: "Improve our mod whips animations so they look cooler (like the "Fancy Whips" mod whip animations)"): a ring that comes up over your head, rolls out along the ground and opens, a crack at the far end with a flash, and back to a raised arm. Phantom frames of the outer half trail behind it, the tip draws a line of light, and your arm swings along. I studied the other mod's own preview; no code or art of it is used. They reach as far as before and strike once a lash, near and far: measured
  for each of the eight in three directions.
  - **No more beads on a cord** (user: "improve the design for the tar whip and quimera whip tar segment (so everything dont just look like a buch of conected balls)"): each whip is one body now. The Tar Whip is a spine sunk in wet tar, ribs sticking out, drops hanging off it, a bone hook at its end; the cactus a ribbed vine with thorns; the scorpion's tail plate over plate; rope, chain links and blades of jade for the others.
  - **Cacti Whip and Chimera Whip** (user: "cactus and quimera whip should stick 2 spikes on the enemy (like the cak-ti spike mechanic) per hit instead of launching spikes"): two spikes stay in everybody a lash strikes, eight enemies at the most; the seventh in the same enemy makes them all burst and fly off, as the Cak-ti's do. 15% of the lash each and 10 seconds until one works loose are mine.
  - **Chimera Whip** (user: "Quimera whip should deal less base damage but aply tar posoning, jade curse and the 2 stick spikes on hit enemy ... rebalance it because 671 dps seems a bit too much for this stage of the game"): 38 damage (52), and what it learns is worth 1 more tag damage a lash, up to 5 (2, up to 10). With four spiders out 601, 476 and 952 a second (671, 554 and 1,265); the Durendal 629, 502 and 1,070. The four spiders alone do 352 of that; the whip by itself does about 100.
- **Lockjaw** (user: "lockjaw lance should be a bis smaller (not in range) right now is covers much of the player. Also add some phanton frames so the motion looks cooler"): drawn at two thirds of its size, its butt by your hand instead of behind your back, the same 17 tiles and 22 with a full lunge. Its last seven poses trail it in blue light, brighter the longer it was charged. The point of the smaller lance stands closer to you at rest and strikes more often there, so it has 44 damage (46): 222, 180 and 762 a second at
  hand, 270 with the point.
- **The Rhino Helmet** (user: "bounced off attacks on the rhino helm sould still deal full damage to the player. remove the base melee attack speed that the helmet adds. it cant bounce 2 attacks in a row naturally"): so it is. 15% and never twice in a row come to 13% of all shots.
- **Its chain is the user's now** (user: "rhino helm node chain rework: ..."; the one of 0.96.0 was mine), at the same prices; a save keeps the nodes it had.
  - **Thick Skinned**: "should make so now bounced off attacks deal only 50% of the damage to the player and it can now bounce contact damage aswell (cool clash animation when it happens)". Horn on steel: a star that bursts at the horns, two arcs of sparks, your head goes into it, and whoever ran in gets their own blow back and is thrown off.
  - **Rhinoplasty**: "should make so bounced off damage increases to 100% and bounced projectyles seek enemies".
  - **Payback**: "next succesfull melee weapon attack after a bounce deals 50% more damage (stacks), also increases bounce chance to 20%". Five bounces' worth at the most is mine.
  - **Beetlemania**: "bouncing an attack increases armor by 3 and attack speed by 2% for 8 seconds (stacks up to 5 times)".
  - The fork, a skill each on one key (unbound until it is set), 2 minutes apart. **Kabuto**: "gives a skill that makes so for the next 5 seconds all attacks are bounced"; a beetle's two wing cases of golden light close round you. **Juggernaut**: "gives a dash skill that ram through deals damage, knocks up enemies and bounces every attack on the way (contact and projectyles)"; 32 tiles, 1000% of your weapon's damage to everybody once, and nobody it meets can hurt you (mine). The Horn Charge, its double tap, the
    three cuts and the quake are gone.
  - **Stampede**: "bounced attacks generate a quick ramming spectral beetle that pierces through enemies (1 for every bounce, no cooldown)"; 300% of your weapon's damage (mine).
  - **New forms** (user: "improve the different versions of the rhino helmet so they look cooler and does not feel to disconected to other melee amor sets. They can be more diferent than the default rhino helmet if necessary but has to keep the beetle idea"): the Kabuto is a samurai's helm of black steel with a gilt, forked rhino beetle's horn and lights for eyes; the Juggernaut an iron ram's helm with a Hercules beetle's two bronze horns and embers behind its visor. Looked at on Hallowed, Turtle, Beetle and
    Solar Flare armor. (Gone again since 0.98.0, and their picture with them.)
  - **Measured** at every step against the best head the game has for a swordsman, struck by a boss every 3 seconds and every two thirds of a second: as Bezorro leaves it 25 to 27% more damage against the Hallowed Mask's 32%, 26 to 36% with Rhinoplasty, 27 to 51% against 36% at Beetlemania, 33 to 51% at the fork, 24 to 32% against the Solar Flare Helmet's 25% at the end. Far from the 80% an artifact may have; what the chain adds beyond damage is half the harm from what bounces and up to 15 defense.
- **What bounces or parries protects for less time than a hit** (user: "bounces should give less imunity frames than getting hit. Parry aswell"): half a second against two thirds (a full second against one and a third with the Cross Necklace). The Parry key's half second was that already.
- **Continuous beams can't be bounced** (user: "continuous beam attacks cant be bounced"): 16 of the enemies' attacks, from the Moon Lord's and the Saucer's death rays to our own bosses' beams; 162 others can.
- **Falls** (user: "fall damage should be able to be parryed"): the Parry key stops them, tested with a real fall of 45 tiles (200 life without it, none with it). It did so already; its text says so now.
- **No more parry with a shield dash** (user: "remove the dash parry tech of base terraria shield dashes on our mod, the dash should still bounce and deal damage but it should not ignore contact damage"): the Shield of Cthulhu still strikes and bounces you off as fast as before, and the enemy you ram hurts you if its touch does. The Solar Flare armor's dash, too: it still goes through everybody.
- **Orbullom** (user: "debuffs should last 1.5 seconds and floating stars should not have this timer cap since they are already probability related"): both done. Left at that alone the chain would pass the 80% again, so these are mine: an enemy carries one shooting star's debuff at a time until a stronger one comes, the strongest are rarer (Celled 0.8%, Daybroken 0.4%), a volley of three or four stars shares a third of the attack (half before), and a Cosmic Revelation ends after 12 seconds at the latest (15). A big
  star still leaves all of its four debuffs. With every floating star caught it now stands 1% over the stage's best headpiece at Alignment, 74% at Constellation, 63 to 65% at the fork and 62 to 65% at the end; on one spot 12% under to 31% over.
- **Gone**: the Holy See-Saw (user: "remove holy see-saw i did not like the style and idea implementation, i will provide a new idea for a firesaw upgrade later") and the Strange Attractor (user: "Also remove strange atracktor i will give a mechanist weapon idea for the junkyad biome chest on future updates"). The Junkyard Chest holds tar, polished metal, cogs, potions and gold until then. Who has one of the two keeps an "Unloaded Item".
- Tested on a dedicated server without clients (`tools/server-test --only batch97`): the whips, the spikes, the lance, 3,000 attacks on the helmet at each step, both skills, a worm, the herd, every hostile projectile there is for what bounces, the shield dashes from six distances in the game's own order of a tick, falls and touches with and without a parry, damage beside the game's own weapons; and all the older suites. A hit's immunity turned out to be set after the hooks that see the hit: the first version of the
  shorter one did nothing, and only the test showed it.
- **Not played in game**: nobody has seen any of it on a real screen or heard it, and two real players have not tried it. The previews are drawn from the mod's own sheets and from recordings of the test server; the whips in them are never more than a fifth of a pixel off the recorded ones.
- Proofs, all `docs/media/2026-12-30_*` (`tools/sim/update_0_97_0_sim.py`): `weapon-whips-new-motion.gif`, `weapon-tar-and-cacti-whip.gif`, `weapon-chimera-whip.gif`, `weapon-lockjaw.gif`, `artifact-rhino-clash.gif`, `artifact-rhino-kabuto.gif`, `artifact-rhino-juggernaut.gif`, `research-rhino-helmet-chain.png`, `junkyard-chest.png`; and the Orbullom's `artifact-orbullom-elements.png` and `research-orbullom-chain.png`, made anew. Deleted, since they showed what is gone or
  drawn anew: the See-Saw's, the Attractor's, `2026-12-30_junkyard-chest-and-new-items.png`, the older whips' (`2026-12-08_weapon-cogwhip.gif`, `2026-12-09_weapon-cogspring-whip.gif`, `2026-12-14_weapon-desert-whips.gif`, `2026-12-28_weapon-runespring-whip.gif`) and the bounce of 0.80.0 (`2026-12-26_artifact-rhino-bounce.gif`).

## 0.96.0 (2026-12-30)

- **The Orbullom keeps to the 80%** (user: "nerf it a bit so it does not pass the 80% limit"), also with every floating star caught and the skill used whenever it can be: at the most 67% over the game's best headpiece of the stage, at the fork (82% before), 40 to 58% at Constellation, and 35 to 55% at the end. What gave way is mine to answer for:
  - One star still does 25% of the attack, two do 50% together, and that is now the most a volley does: three and four stars share it (16.7% and 12.5% each). The debuffs last two fifths of what they did (Frostburn and Hellfire 0.8 seconds; Shadowflame, Cursed Inferno, Acid Venom and Celled 0.6; Ichor 1.2; Daybroken 0.4), and from the fourth star on three quarters of that; shocks and stacks of the jade curse count as before.
  - Shooting stars leave a floating star every 3 seconds at the most, however many strike.
  - **The black hole** (user: "decrese black hole distortion effect as it is too strong, also reduce the enemy pull force"): the screen bends about a third as much, the wave of its implosion moves 12 pixels instead of 34, and enemies come at 2.4 to 6 pixels a tick instead of 5 to 13. An ordinary enemy 16 tiles away still ends up in the middle of it.
  - **Cosmic Revelation** (user: "make so collecting stars while the cosmic revelation effect lasts makes so the next voley is also a second sun star (if the player chose second sun instead of black hole), make the chance 40% instead of 50%"): each star caught in it is one more big star, up to six waiting, and a big star leaves a floating one 40% of the time. It adds its 3 seconds as before.
- **Three weapons out of a mechanical boss's souls**, each at a Mythril or Orichalcum Anvil with 20 of them. Names and numbers are mine; Excalibur does 237 a second to one enemy on the test server, 204 to one with 20 defense, 711 to three side by side.
  - **Chimera Whip** (user: "add a new hardmode whip weapon crafted using the tar whip the jadey whip and the cactus whip and souls of insight"): 52 damage, +8 tag damage. The braid parts into three tails: tar's plague, a stack of the jade curse, and cactus spikes off the first three enemies. The souls make it learn: each lash at the same enemy is worth 2 more tag damage, up to 10. With four spiders out it does 671, 554 and 1,265 a second; the Durendal 626, 502 and 1,070.
  - **Lockjaw** (user: "add a new hardmode lance with big range crafted using the tetanus and the scorpion sting lance and souls of might"): 46 damage, and it slides out to 17 tiles, twice the Tetanus. Tetanus and venom, half as much again with the point, and a lunge of up to 22 tiles on the right button, which bites and holds small enemies for a second. 230, 186 and 790 at hand, 280 a second with the point.
  - **Holy See-Saw** (user: "add a new mechanist weapon crafted using firesaw hallowed bars and souls of insight"; 12 bars): 68 damage, 4 steam. The Firesaw's swing, always alight and with holy fire; every other slash looses a saw disc that finds its own way (40%), and the right button whirls it twice round you for 14 steam, through enemies and projectiles. 286, 228 and 359.
- **The Junkyard Chest** (user: "at the botton of the tar pool should be the new junkyard biome chest that requires the hardmode key for it (like the other hardmode biome chests that require key). add a cool mechanist item for it to be worth it"): on a heap of scrap on the pool's floor, one a world. Its key works as the game's own do: any enemy in the Junkyard in Hardmode, one time in 2,500, and no use until Plantera is dead. **Older worlds get the chest once**, as they are loaded, if nothing has been built down there.
  - **Strange Attractor**: hold it, and up to ten pieces of junk come flying out of nowhere to circle your cursor, a gear and a wrench and somebody's boot; let go, and all of them go at the nearest enemies. 48 damage, 4 steam three times a second. 534, 399 and 936 a second when let go every two seconds: under the Terra Blade's 587 as a far-ranged Mechanist weapon should be, over the Vampire Knives (365) and the Piranha Gun (327) out of the game's own chests, under the Scourge of the Corruptor (644).
- **The Rhino Helmet's artifact chain** (user: "build the rhino helmet artifact node chain"). Seven nodes, all mine, grown out of what it does already (15% of all projectiles bounce) and of how Bezorro and his beetles fight; each asks for 10 to 30 Naga Scales and something of its stage:
  - **Thick Skinned** (5 Souls of Might): 25%, and enemies who run into you bounce, too. **Rhinoplasty** (10 Chlorophyte Bars): what bounces keeps all of its damage instead of half, looks for a target and goes through two more.
  - **Head First** (a Turtle Shell): the Horn Charge, on a key or by tapping a direction twice with no other dash on: 24 tiles, everybody in the way gored for 100% of your weapon's damage and thrown up, every projectile in front of you bounced, 4 seconds apart. **Beetlemania** (10 Ectoplasm): whatever bounces and whoever is gored makes you angrier, 2% melee damage and 3 defense, five times.
  - The fork (2 knowledge points, 8 Beetle Husks), and the crest goes with it: **Kabuto**, a longer charge in which nothing can hurt you, and three cuts for everybody you went through; or **Juggernaut**, a quake both ways as the charge ends, and two seconds in which everything bounces and you take 25% less.
  - **Stampede** (3 knowledge points, 20 Solar Fragments): every third charge, six spectral rhino beetles run with you.
  - **Measured** at every step beside the best the game has for a warrior's head: 43% over the Hallowed Mask bare, 14% as Head First comes into reach (by then a stronger sword has made less of its bonuses), 43% at Beetlemania, 59 and 57% at the fork, 39 and 37% over the Solar Flare Helmet at the end.
- The **Runecog Launcher** also asks for a Bag of Cogs (user: "make so crafting the runecog launcher also uses bag of cogs weapon as material").
- **Glowing Residue** (user: "make so enemies of the facility area drop glowing residue a new material item (no use yet)"): from irradiated zombies and rouba-brisas half of the time, and from the Blob always. Not from the Salamancer, who has her own bag.
- Tested on a dedicated server without clients: every rule of the new weapons, the chest and the helmet (`tools/server-test --only batch96`), the Orbullom's again (`batch95`), damage side by side with the game's own weapons, new worlds (one chest in each), and all the older suites.
- **Not played in game**: nobody has seen any of it on a real screen or heard it, and two real players have not tried it. The previews are drawn from the mod's own sheets and from recordings of the test server.
- Proofs, all `docs/media/2026-12-30_*` (`tools/sim/update_0_96_0_sim.py`): `weapon-chimera-whip.gif`, `weapon-lockjaw.gif`, `weapon-holy-see-saw.gif`, `weapon-strange-attractor.gif`, `artifact-rhino-kabuto.gif`, `artifact-rhino-juggernaut.gif`, `research-rhino-helmet-chain.png`, `junkyard-chest-and-new-items.png`, `artifact-orbullom-black-hole-bend.png` (before and now); and the Orbullom's four of 0.95.0, made anew.

## 0.95.0 (2026-12-30)

- **The Orbullom's chain is the user's now** (user: "great but lets update the orbullom chain: ..."; the one of 0.94.0 was mine). Seven nodes in the user's order, at the prices of the places they stand in; a save of 0.94.0 keeps as many of them as it had. "Fifth attack": the one of five that gives its mana back.
  - **Shooting Star**: "remove the defense ignored and it should target a diferent enemy if possible, shooting stars should deal 25% of the attack damage each". One star, at another enemy than the one you aim at.
  - **Wishing Star**: "add another shooting star to the fifth attack and make so stars ignore defense, also every shooting star now have 10% chance to drop a floating star (lasts 5 seconds) on hit that makes so the next attack count as a fifth attack (stacks)". The star floats a little way towards you and comes to your hand from 6 tiles on.
  - **Alignment**: "one more shooting star to the fifth attack and now every star should come infused with a random element (diferent star color for every debuff) that aply a debuff (shocked, hell fire, cursed inferno, jade curse, frostburn, shadowflame, daybroken, celled, acid venom, ichor. the more powerfull ones should be rarer)". Ten stars in ten colours, and shapes of their own; how rare each is and how long it lasts, one to three
    seconds, are mine (`docs/media/2026-12-30_artifact-orbullom-elements.png`). A volley never has two alike. Celled counts as three Stardust Cells: without cells the debuff does nothing in the game.
  - **Constellation**: "the final fourth shooting star to the fifth attack, also makes so the fifth attack deals 20% more damage and enemies hit by shooting stars take 5% extra damage from the next attack (stacks)". The marks show as a small constellation over the enemy, and your next hit takes them all.
  - The fork gives a skill, on one key for both, unbound until it is set, 3 minutes apart. **Black Hole**: "summons a black hole were the cursor was aiming, it drags in a area (not global) all projectiles (including players and bosses projectyles) and enemies for 2.5 seconds and them implodes (cool effect) dealing high area damage that increases with every projectyle sucked. the black hole itself should not deal damage
    only the implosion, projectyles being sucked that hit enemies or players on the trajectory should still deal damage". It reaches 22 tiles and implodes 14 tiles round for 1000% of your weapon's damage, 50% more for each projectile up to 40 (my numbers). It moves no bosses and nothing that stands rooted; a heavy enemy that knockback doesn't move comes slower than the others. An enemy's explosive goes off in it, as whenever a skill destroys one. The screen itself bends towards it, and a wave runs out through
    everything as it bursts.
  - **Second Sun**: "the next 3 shooting stars voley are condensed into a bigger star that deals 130% of the fifth attack damage in area and aply 4 off the random debuffs. this bigger star should deal holy damage and have more chance to drop a wishing star". Within 8 tiles; it leaves a floating star half of the time (my numbers).
  - **Cosmic Revelation**: "after using a orbullon skill (black hole or second sun) for the next 6 seconds all attacks count as fifth attack, picking up a floating wishing star adds 3 seconds to the duration instead of stacking additional fifth attacks". At most 15 seconds in all: that end is mine, for four stars an attack leave more than one floating star a second, and it would never stop. What you catch beyond it stacks as before.
  - "black hole or seconds sun should only change the orbullon appearence while the skill is active, then it comes back to normal orbullon": the globe's sky turns with the skill, and back when the hole is closed, the third big star is out, or the revelation is over. The item itself always looks like itself.
  - Gone with my chain: its lines of light, its comets and Skyfall.
- **Measured** at every step (`docs/balance/artifacts.csv`, `docs/media/2026-12-30_research-orbullom-chain.png`): what the head piece adds to a mage's damage with a weapon of each stage; the second number with every floating star
  caught. Bare 9%, then 14.5%, 18 to 20%, 41 to 48% (Alignment), 60 to 73% (Constellation), 64 to 82% (the fork, after Plantera) and 45 to 72% at the end, where a stronger weapon makes less of the debuffs. The best vanilla headpiece adds 25% from the mechanical bosses on, so the 80% over it that an artifact may have would be 45%: on one spot the chain keeps to that at Alignment, passes it at Constellation and the fork, and
  comes back near it at the end. The numbers the user gave come to 40% by themselves; the debuffs, whose length is mine, do the rest. A trial with stars of 12% and debuffs half as long would keep it under the 80% on one spot (57% over at Constellation, 71% at the fork), but leave the last node only 16% over the best headpiece. Left as the user gave it.
- Tested on a dedicated server without clients (`tools/server-test --only batch95`): how many stars go at whom and how hard; 8,000 hits for the floating stars, 20,000 stars for the elements, and what each debuff takes; the marks; the hole with 0, 12 and 60 shots of both sides round it, a boss beside it, enemies in the shots' way, light, heavy and rooted ones, a bomb, a minion and a hook; the big stars; the revelation with 0, 2 and 7 stars caught; every
  text; and all the older suites.
- **Not played in game**: nobody has seen it on a real screen or heard it, and two real players have not tried it. The previews are drawn from the mod's own sheets, from recordings of the test server, and with the game's own graphics library for the bending screen.
- Proofs, all `docs/media/2026-12-30_*` (`tools/sim/update_0_95_0_sim.py`): `artifact-orbullom-black-hole.gif`, `artifact-orbullom-second-sun.gif`, `artifact-orbullom-elements.png`, `research-orbullom-chain.png`. Deleted, since they showed the chain of 0.94.0: `2026-12-29_artifact-orbullom-hollow.gif`, `2026-12-29_artifact-orbullom-radiant.gif`, `2026-12-29_research-orbullom-chain.png`.

## 0.94.0 (2026-12-29)

- **The Orbullom's artifact chain** (user: "build the artifact node chain for orbullom"). Seven nodes, all mine, grown out of the orb's own rule (the user's): every fifth magic attack gives its mana back. Each asks for Fallen Stars and something of its stage.
  - **Shooting Star** (10 Meteorite Bars): that attack also sends one of the orb's four stars at the enemy nearest your cursor, 25% of its damage, through walls and any defense. **Constellation** (15 Crystal Shards): all four go, 20% each, each at somebody else if it can; lines of light join whom they strike and burn whoever stands on them.
  - **Wishing Star** (5 Souls of Sight): every fourth volley leaves a star on the ground for 5 seconds; catch it, and your next attack is the fifth. **Alignment** (a soul of each of the four mechanical bosses): every fourth volley brings a comet down on the strongest enemy, 130% within 8 tiles.
  - The fork (2 knowledge points, 10 Ectoplasm); one seals the other, and the globe changes its sky and its colours. It gives another use, not more damage. The **Hollow Orbullom**: the comet opens a black hole that drags enemies in for 2.5 seconds, tears at them through any defense and swallows their shots. The **Radiant Orbullom**: stars and comets are holy, the comet burns, and it heals you and your team for 25 life.
  - **Skyfall** (3 knowledge points, 20 Nebula Fragments): a key of its own, unbound until it is set. With a magic weapon in hand you become the falling star and fly where you point, up to 53 tiles or until something solid; nothing hurts you on the way, and no boss's grab can take hold of you. A comet of 300% comes down with you, and for 8 seconds every magic attack is the fifth. 3 minutes to the next.
  - **Measured** at every step: what the head piece adds to a mage's damage beside the best the game has at that stage. The Meteor Helmet's 9% and the Hallowed Headgear's 25%, for the orb completes whatever set it is worn with, so only the piece itself counts. It goes from 9% bare to 33 to 40% after the four mechanical
    bosses and, with every star caught and Skyfall whenever it can be, 44% at the end: 77% over the Hallowed Headgear, inside the 80% an artifact may have.
- **The Jade Behemoth in its old colours** (user: "the new design and animations is great but needs some adjustments. The colors of the previous model were better looking (a darker stone and darker golden and darker green), the jade crystals on the back are better than just inscribed stone pillars, also the tail feels strange and could use improvement"): dark jadestone, aged brass and deep green again, and at rest
  its runes barely glow. Its back carries jade crystals in brass sockets, which light up from the root as it charges. The tail is new: four rings of stone that sit in one another and a mace of jade, a chain with weight that sways as it walks, is thrown up by the beam, and hangs when it is spent. How it stands and walks, and its damage, are as they were.
- **The Amber Hammer's meteor drawn anew** (user: "the amber meteor design could use improvements"): a lump of amber as big as a man, cut in facets, that tumbles as it falls, a claw of the beast caught in it; a tail of flame in tongues that tear off; and a burst in rolling clouds with splinters and a broken ring of shock. The same in jade and in holy gold.
- **Held slams alone barely beat Daybreak at the hammer's last step** (user: "held slams alone should only marginaly beat daybreak at last step"): 2 to 9% over it, against anything from a zombie's width to King Slime's; with the skull caught 36 to 50%. The last step's spikes do 125% of the hammer (100%), and a slam's spikes strike one enemy at most three times: until now that hung on how wide it was. The other
  steps are 6 to 70% over their weapon held, 40 to 74% with the skull.
- **The Fundamental Ruins open after all four mechanical bosses** (user: "make so the ruins now only open after all 4 mech bosses are defeated"): the wards at both entries, the Fundamental Stone that wakes Bezorro, and the ruins' own enemies wait for the last of the four. In a world where Plantera is dead already they stay open; in one where only some of the four are, the wards stand again until the rest fall.
- **Its enemies, and the Naga Scale armor, for that stage** (user: "buff the enemies of the area and the naga armor set to match the progression level"). In Expert:
  - Naga Raider: 1,900 life, 44 defense, 184 by touch (1,480, 40, 160). Naga Mage: 1,650 life, 38 defense, 130 a ray (1,280, 34, 112). Armored Beetle: 1,350 life, 60 defense, 144, and 230 as it charges (800, 55, 120, 192). The Mage's barrier has 650 life (500), its shield 900 and 92 more touch (700, 80). White Fang follows the Raider.
  - **Bezorro** too, since he lives there (my reading): 48,510 life, 30 defense, and every hit a sixth harder (33,285, 26). Plantera is his anchor now, Queen Slime until 0.93.0.
  - Naga Scale armor: 35 defense (28); +35% magic damage, +24% magic crit, +120 mana, 15% cheaper spells, 10% faster on foot (+25%, +18%, +100, 12%, 8%). Beside Chlorophyte's mage set: 3 defense less, 20% more a spell, which is about what that set's leaf crystal does. The recipe and the serpent stay.
- Tested on a dedicated server without clients: the sixteen mixes of the four bosses at the gate, and who spawns behind it; every node of the orb with a real weapon in hand, both forks, what each star, line, comet and hole does and to whom; Skyfall in the open, into a wall and into the ground, under a blow a tick; each step's damage; the hammer's again; the Behemoth's soles in every tick; and all the older suites.
- **Not played in game**: nobody has seen it on a real screen or heard it, and two real players have not tried it. The previews are drawn from the mod's own sheets and from recordings of the test server.
- Proofs, all `docs/media/2026-12-29_*` (`tools/sim/update_0_94_0_sim.py`): `artifact-orbullom-hollow.gif`, `artifact-orbullom-radiant.gif`, `research-orbullom-chain.png` (deleted in 0.95.0, with the chain they showed); made again: `summon-jade-behemoth.gif`, `artifact-jadefied-hammer.gif`, `artifact-amber-reliquary.gif`, `research-amber-hammer-chain.png`, and `2026-12-08_ruins-ward.gif` (its words only: when the ward shatters).

## 0.93.0 (2026-12-29)

- **Every slam strikes everybody under it** (user: "Make so the other slam weapons also hit every enemy on the hit zone otherwise the weapon ins unusable unless on bosses"): the Metal Wrench, the Macuahuitl, the Jade Macuahuitl and the Cogwrench, as the Amber Hammer; each enemy once a slam, all of them in the same blow. To one enemy it is what it was.
- **The Amber Hammer's chain is the user's now** (user: "amber hammer node chain rework: ..."; the one of 0.92.0 was mine). Seven nodes; a save that had some of the old ones keeps them under their new names.
  - **Quick Set** (+5): "every fouth slam its a fully charged slam from the start (its wasted if the player also procs with the "full circle" charged effect)".
  - **Caught in Amber** (+4): "slams send spikes of amber from the ground (charged attacks sends further and with more damage) and right click attacks shatter on impact dealing bonus area damage (the skull should still return)". Four spikes, twelve at full charge (19 tiles) and twice as hard; the shatter reaches 6 tiles.
  - **Full Circle** (+20): "the player has to grab the skull ... make it so it has a little homming so its easier to catch it back but not baby easy". The skull flies up out of the burst and comes down 5.5 to 8 tiles short of you (from close by, as far behind you), leaning your way. Stand still and it is missed; take a few steps and it is yours.
  - **Extinction Event** (no damage; a soul of each of the four mechanical bosses and 20 Amber): "fully charged attacks calls a burning amber meteor that deals 50% of a charged attack damage in a area (in a distant enemy if possible, if not it aims on the same target the attack hit)". 8 tiles round, on somebody 12 to 60 tiles off, a boss first.
  - The fork, +50 each. **Jadefied** (the user's "Jadefyed"): "transforms the amber into jade and make so all attacks inflict jade curse (including the charged extra effects like amber ground spikes) and charged attacks deal 50% more damage to jade petrified enemies"; 15 Jade more is mine. **Amber Reliquary**: "keep the handle sacred design but instead of the
    angelic plating arround the amber make it just a cool faint holy aura arround the stone, it should now make so charged attacks extra effects (the spikes, meteor, etc) deal holy damage instead of normal melee damage (still scales with melee) also the shatter from the right click should be a holy cool explosion that deals holy damage".
  - **Preserved** (+100): "a skill (player defined key/button) that encases the player in amber for 1 second (unable to moove or attack, keeps momentum and slides on the ground), if hit by an enemy during this it shatters (the attack is nullifyed like a parry) and for the next 10 seconds all attacks count as charged attacks, it should have a 3 minute cooldown". With the hammer
    in hand; its key is unbound until it is set in the controls. A throw counts, too: four times its damage, twice its shatter, a meteor.
  - **Measured** at every step beside the vanilla weapon of the stage its materials come from (user: "Verify the balancing table with this new chain and return on the response"; `docs/balance/artifacts.csv`, `docs/media/2026-12-29_research-amber-hammer-chain.png`): held to the full 8 to 73% over it, with the skull 50 to 78%; the last step 7% under to 11% over Daybreak held, 40 to 54% over
    it with the skull, before the ten seconds of Preserved. How hard spikes and shatters are was mine to say: with fixed numbers the last step fell to 30% under Daybreak held and 33% over it with the skull, so they grow with every node (spikes 25 to 100% of the hammer, the shatter 50 to 400%).
- **The Jade Behemoth made anew** (user: "redesign/rework jade behemoth as the sprite animations are not matching our quality level (it seems too stiff, and two of his feet still arent touching the ground propperly i believe its a perspective problem). Ensure cool look and keep core idea of a four legged hade powered ancient construct with kinda carved runic/abstract details").
  It was perspective: the far feet were drawn higher. Now it is seen straight from the side, all four soles on one line, a beast of carved stones with runes and a mask with a lens, held together by jade. It is no longer a sheet of poses: its feet stand on the ground that is really under them and move by steps; its body hangs over them, breathes, crouches, is thrown back by its
  beam, slumps when it is spent, and gives way before a foot that stands would leave the ground; the mask follows the aim, light runs through the runes, and the stones of its back rise with the charge. While it recharges it walks after you. Its damage is as it was.
- **The jade curse and its statues** (user: "improve/rework the visual effects for jade curse and jade petrification so it looks cooler and not just a green paint on the target"), on enemies and on players: the curse climbs, and what it has taken is carved, veined jade in the target's own shapes, with a burning edge where it ends. As they turn, a seal comes down on them and raw jade
  grows at their feet; they crack before they wake, and the shell flies off in splinters. A shader; without it, or for more than 28 at once, they are tinted as before.
- **The Reassemblers** (user: "the reassemblers claws should react a bit more to player movement (like naga armor tail but not so flacid/cloth like, just a bit less stiff)"): the arms have weight. They trail behind you, swing past as you stop, dip as you jump and float up as you fall.
  - "make so their building and mining animation only is used when the extra range it gives is being used and when placing wall both claws should place": so it is. Within your own reach they leave your hands to it; walls go up by both, in turns.
  - "Reduce the attacking range to match the block placing range ... reduce the damage to 55 and make so they cant crit": 55 (was 60), no criticals, and as far as you can place a block (10 tiles to either side, 9 up and down; it was 20): 136 to 139 a second at one enemy, 39% over the Volatile Gelatin.
  - "Chance a bit their idle positioning as right now its a bit silly with one arm smaller the the other and looking backwards": both as long as each other, both looking ahead, one over your head and one behind your shoulder.
- Tested on a dedicated server without clients: eight enemies under each of the five weapons that slam; every node of the hammer, both forks, a save of 0.92.0 and each step's damage; the skull thrown from four distances to somebody who stands, comes and goes; Preserved running, falling, standing, under a blow of 5,000 and over spikes; whom the arms reach, how hard they strike and which
  claw works when; the Behemoth's four soles in every tick, on level ground, over a step, at a wall and at a pit; and all the older suites.
- **Not played in game**: nobody has seen it on a real screen or heard it, and two real players have not tried it. The previews are drawn from the mod's own sheets, code and shader.
- Proofs, all `docs/media/2026-12-29_*` (`tools/sim/update_0_93_0_sim.py`): `summon-jade-behemoth.gif`, `artifact-the-reassemblers.gif`, `artifact-jadefied-hammer.gif` and `artifact-amber-reliquary.gif` (recorded on the test server), `combat-jade-curse.gif` (the shader, run by the game's own graphics library), `combat-slams-on-a-crowd.gif`, `research-amber-hammer-chain.png`. Deleted, since they showed the old
  designs: `2026-12-29_artifact-primeval-maw.gif` and `2026-12-10_weapon-jade-glaive-forms.gif` (statues as green paint).

## 0.92.0 (2026-12-29)

- **The Cursed Conductor, Jadey and the Fungimancer have their full Expert life** (user: "Give the Conductor, Jadey and the Fungimancer their full Expert life. Also make a security check for bosses that dont deal inate contact damage so they dont suffer from this issue (they should still not deal contact damage but have their full expert health)"): 13,091, 17,325 and 119,410, twice what they
  had, and half as much again in Master. Their touch still does nothing. The check (`Core/Systems/BossLifeGuard`): as the mod loads, every boss is marked for the game's Expert scaling, then each creature is made once in Classic and once in Expert, and a boss whose life doesn't grow is marked as well and named in the log.
- **The last nodes of the Jade Cursed Glaives and the Jade Coin** (user: "buff jade coin and cursed glaives final nodes so they stay at least 30% better than their anchors at that stage of progression (lunar fragments)"). Measured beside Daybreak and the Stardust Dragon Staff.
  - **Curse of the Fell Omen**: +50 base damage (was +10), and all the glaives do to an enemy comes true once more a fifth of a second later, 150% of it, in a cut of dark green fire. The Jade Demon Glaive is 36% over Daybreak, the Fellflame Glaive 63%. That is with Fell Link's leap used whenever it is ready: its key is not bound until you set it, and without the infusion they do little more than half.
  - **Jade Menagerie**: every spirit that is out makes all of them 75% stronger, up to four of them. The Jade Loong is 43% over the Stardust Dragon Staff a slot, the Jade Behemoth 73%.
- **The Jade Behemoth stands on the ground** (user: "verify if jade behemoth foot is actualy toutching the ground so it does not look disruptive. update its animation if necessary"): it did not. Its paws hung 2 to 10 px over the grass, and slid as it braced. They have flat soles now, stand still, and the near two bite into the grass as any walker's do; and it comes down on the most level ground within 6 tiles.
- **The Jade Loong is a Chinese dragon** (user: "improve jade loong design so it looks more like a jade chinese dragon (like terraria wyverns but smaler)"): a stag's antlers, barbels, a mane of green flame, fins down its back, pale plates under its belly, four clawed legs that paddle and a flame for a tail, in one body without joints, nearly twice as long. It swims in waves and opens its jaws at whoever it goes for. Its damage is as it was
  (the longer body is worth 5%).
- **The Reassemblers, a new artifact accessory** (user: "This accessory should give the equiped player 2 mechanical arms (exactly like the boss tentacles) that extend block placing and mining range and also attack enemies spearing them (scales with all damage classes)"). The Lethal Learning Mechanism's duplicate drops it half of the times it is killed before him, once per world.
  - They are his own tentacles a size smaller, out of a pack on your back with a small eye of his. At rest they sway over your shoulders, their claws opening and shutting; they trail behind you as you run; whatever you mine or build at, a claw is there.
  - Blocks, tools and hands reach 5 tiles further each way, on top of the Extendo Grip. The claws take turns at the nearest enemy in sight within 20 tiles: 60 damage, 2.5 times a second, through everybody on the line, raised by the damage bonuses of every class (the numbers are mine: 64% over the Volatile Gelatin's). Dyes work; hidden, an arm shows only while it does something.
  - Its node chain is the user's to give.
- **The Amber Hammer's node chain** (user: "lets check if you have the capability of creatinga cool artifact node chain that isnt too weak and simple or too convoluted and strong (inside the 80% limits). create the artifact node chain for the amber hammer, it should have a bifurcation that changes its form (like the cursed glaives, without ruining base design) and gain aditional holy damage at some point"). Eight nodes, all mine. Each asks for
  amber and something of its stage, adds base damage, and makes the fully charged slam matter more:
  - **Quick Set** (15 Sturdy Fossils): charges a third sooner. **Caught in Amber** (a Forbidden Fragment): a full slam sets common enemies in amber for 2 seconds, and leaves sap on all it strikes, 10% more damage from the hammer. **Full Circle** (5 Souls of Might): catch the amber you threw, and the next slam is charged at once. **Holy Relic** (10 Hallowed Bars): 20% of all it does once more as holy damage.
  - The fork (2 knowledge points, 10 Ectoplasm); one seals the other. **Primeval Maw**: the beast in the amber wakes; the thrown amber bites and gnaws 5 times, and a full slam snaps jaws shut out of the ground. **Amber Reliquary**: the relic gets its shrine; half of its damage once more as holy, and a full slam raises six pillars of light. The hammer as the user drew it is under both, pixel for pixel; the forms only add to it.
  - **Fault Line** (8 Beetle Husks): a full slam raises spikes of amber along the ground ahead. **Extinction Event** (3 knowledge points, 20 Solar Fragments): it calls down a meteor.
  - Measured at every step, held to the full and thrown and caught: between 9% and 75% over the weapon of its stage, never under it and never over the 80% (`docs/media/2026-12-29_research-amber-hammer-chain.png`).
- **Fixed on the Amber Hammer**, all since it was made: its slam hurt only one enemy, however many stood under it; its thrown amber, let go over flat ground, started in the floor and bounced straight back, and thrown at somebody close it started behind them; and its head landed 16 px in the ground.
- **The Metal Wrench drawn anew** (user: "improve the design of the meatl wrench as it is bellow average"): still the pipe wrench of the user's picture, now with toothed jaws, a knurled brass nut, red enamel, a grip of tarred leather and a copper spring. The same reach.
- **Slams look like slams** (user: "Also improve slam attack animation for weapons that use it so it looks a bit cooler if possible"), all five weapons: heaved further back, a glint at the top, a crescent in the weapon's own colours on the way down, then a flash in blades of light, dust rolling both ways, cracks that glow, and the ground itself jumping, with bits of it flying. The weapon sticks for a moment and bounces twice; whoever stands
  still plants their feet. When it hits, and how hard, is as it was.
- **Found, not changed**: the other four weapons that slam hurt one enemy a swing, too, as every swung weapon in Terraria does that is through its swing so fast.
- Tested on a dedicated server without clients: 24 duplicates killed for the drop (11 left it) and 5 fights in which he died first (none did); the arms' strikes on enemies that stand, fly by and hide; every node, both forks and all their rules; every step's damage; the three bosses' life; and all the older suites. **Not played in game**: the effects on a real screen, sounds, and a session of two real players are not tested.
- Proofs, all `docs/media/2026-12-29_*` (`tools/sim/update_0_92_0_sim.py`): `artifact-the-reassemblers.gif`, `artifact-primeval-maw.gif` and `artifact-amber-reliquary.gif` (recorded on the test server), `research-amber-hammer-chain.png`, `summon-jade-loong.gif`, `summon-jade-behemoth.gif`, `weapon-slams.gif`, `weapon-metal-wrench.png`. Deleted, since they showed the old designs: `2026-12-09_weapon-macuahuitl-slams.gif`,
  `2026-12-10_summon-jade-behemoth.gif` and `-frames.png`, `2026-12-10_research-jade-nova.gif`, `2026-12-22_weapon-amber-hammer.gif`, `2026-12-28_weapon-cogwrench.gif`.

## 0.91.0 (2026-12-29)

- **Water weapons make enemies wet** (user: "yes water weapons should make enemies wet"), for 10 seconds (my number): 10% more electric damage, 10% less from fire, as in water. The Aqua Scepter, the Water Bolt, the Nimbus Rod, the Bubble Gun, the Razorblade Typhoon, the Flairon, the Tempest Staff, wet rockets and the Wet Bomb, thrown Holy, Unholy and Blood Water, and the mod's own
  Barrel Gun; the Water Gun keeps vanilla's 25 seconds. Their tooltips say so. Machines and bosses that shrug off every debuff (the Destroyer, Probes, Martian machines) get wet as well: it does nothing by itself. Hit one part of a worm, and all of it counts.
- **The third shock deals half of its blow once more** (user: "instead of a fixed 30 damage for the lightning proc make it 50% of the damage that caused the proc as bonus damage"). An enemy shows it as a second number, where it was hit; for a player it is part of the blow, 1.65 times the bare hit with the two stacks.
- **Shocked! looks different** (user: "it needs to be better looking and less invasive a bit more discrete so it does not appera too atention grabing and looks better on big bosses (instead of full covered in electricity rays)"): thin arcs that keep to the outline of the body and leave the body alone. One shock: now and then a spark runs a little way along it. Two: two sparks. The third
  runs once round it, in a third of a second, and is gone. A big boss gets as few as a slime; of a worm's parts one in six shows any. Less dust and light, too. The stun on players (the third shock, a live catwalk, the current in the Lethal Learning Mechanism's tentacles) keeps its flash of bones and has the same arcs.
- **The Paladin's Hammer**: half of its damage is holy (user: "make so the paladin hammer deals half of its damage as holy damage (scaling with melee damage)"). 45 and 45 of its 90: the holy half ignores defense and does 10% more to the undead, melee damage raises both, and a critical blow doubles both (my call). Two numbers a hit.
- **Every boss after Skeletron has 5% more life and damage** (user: "increase life and damage of all post skeletron bosses by 5%"): Deerclops, the Wall of Flesh and all of Hardmode's, this time the Destroyer and Moon Lord, too; the Tar Tyrant, the Cursed Conductor, Jadey, Mechactus, Bezorro, Horacio, the Rat King, the Fungimancer, the Lethal Learning Mechanism and the Salamancer, their touch,
  their shots and their grabs. Minions keep their numbers.
- **The Cursed Lantern** deals 48 instead of 42 (user: "Also increase cursed lantern damage"; the amount is mine, as far over its anchor as a weapon goes).
- **The balance rule for artifacts** (user: "The directive balancing for the artifact weapons should not be only a fixed anchor as they are suposed to evolve with game progression state (as their node upgrade material costs demonstrate)"): each step of an artifact's research is held against the weapons of the stage its materials come from, and may be up to 80% better than those. Every artifact weapon was
  measured at every step beside vanilla's of each stage (`docs/balance/artifacts.csv`). The finished Jade Cursed Glaives and Jade Coin, whose last nodes take Lunar Fragments, do 26 to 49% less than the weapons of that stage, and the Glaives' early nodes run ahead of theirs. The nodes' numbers are the user's and stay as they were.
- **Fixed: the Jade Behemoth's beam hurt nobody**, from the day it was added (0.34.0): the game lets no summon do damage that does none by touch unless it is told to. It does now what its node always said, about 290 a second with four slots.
- **Found, not changed**: the Cursed Conductor, Jadey and the Fungimancer have had only half of their written life in Expert and Master since they were made (6,546, 8,663 and 59,705 now, for 13,091, 17,325 and 119,410): the game doesn't raise the life of an enemy whose touch does no damage. Giving it to them would double three fights, so that is the user's to say.
- Tested on a dedicated server without clients: all 21 water shots and who gets wet; the bonus on enemies, on a worm, critically and on players in all three difficulties; the hammer against armor, the undead and in a kill; all 23 parts of vanilla's bosses and the 11 of the mod with their 59 hits; where the arcs are on bodies of seven sizes; and all the older suites. No error. **Not played in
  game**: the arcs in motion on a real screen, sounds, and a session of two real players are not tested.
- Proofs: `docs/media/2026-12-29_effect-shocked.gif`, `2026-12-29_combat-water-then-lightning.gif` and `2026-12-29_weapon-paladins-hammer-holy.gif` (`tools/sim/update_0_91_0_sim.py`); drawn again with the new arcs: `2026-12-29_boss-lethal-learning-mechanism-grab.gif` and `-two-of-him.gif`, `2026-12-25_facility-electrified-catwalks.gif` and `2026-12-25_facility-enemies-frames.png`.

## 0.90.0 (2026-12-29)

- **The Eternal Fruit's node chain**, seven nodes in the Artifacts tab (user, 2026-12-29). What every bite is worth is on the fruit's tooltip, line by line, as far as its owner has researched it. Where the user named a material without an amount, the amount is mine.
  - **Yummers** (any food): Plenty Satisfied instead of Well Fed. **Glazed** (5 Bottled Honey, a Moonglow): honey's regeneration and 10% more movement speed for as long. **Life Changing** (a Life Crystal, a Mana Crystal, 15 Bones): 150 health and all mana and steam back. **Palate Cleanser** (10 Souls of Light, 10 Souls of Night):
    Exquisitely Stuffed, 15 minutes instead of 10, and every debuff gone as you eat.
  - **Fruit of Life** (10 Chlorophyte Bars, a Light Shard): healing gives 20% more for as long, regeneration included; a bite gives all health back, and for 2 seconds nothing can hurt you and you run 50% faster (the 50% is mine). **Fruit of Death** (10 Chlorophyte Bars, a Dark Shard): 5 minutes instead of 15, with 5% less damage taken, 10% more damage from
    critical hits and 20% more coins from what you kill; each kill gives 10 health and 10 more seconds, up to an hour (my cap). One seals the other. A kill is yours however the enemy died: a shot, a minion, a burn; a statue's enemies don't count.
  - **Flavour Explosion** (a knowledge point, 10 Solar Tablet Fragments): 500 holy damage to every enemy within 20 tiles (my radius: the mech's Self Destruction's), plus your damage bonuses of every class, each counted once. It stays round you as you run. An enemy of many parts takes it once.
  - What it looks like (user: "cool effect"): cut across, an apple shows five petals round a star of five seeds, and so does a church's rose window. The bite draws light in, throws open a window of coloured glass as wide as what it hits, green for Life and violet for Death, with the snail's golden spiral unwinding out of it, and that bursts. The fight shows again after a
    third of a second. Reduce Flashing dims it.
  - The fruit takes 10 minutes to grow back, as before. That now outlasts death, too, and the Star of Honor's Shining Star, which takes every passing debuff off its wearer, can't cut it short any more.
- **The third shock hurts** (user: "make so when the stacked shock stun procs the target takes extra 30 damage (including players)"): 30 more, past any armor. On enemies it comes with the usual weaknesses: 33 for a machine or a wet enemy, 36 for a wet machine. Bosses can't be stunned, but their stacks go as well, and so does the 30 (my reading). On players it is the Expert
  number, as every number that hurts them: 15 in Classic, 45 in Master; the debuff says which.
- **Water** (user: "make so enemies on water or with the wet effect recieve 10% extra electric damage and -10% fire damage"): the blows of whatever is flame itself and the burning after them, both. 44 of vanilla's weapons and 3 of the mod's now say on their tooltip that they are fire; the Firesaw is only while it burns. In vanilla only the Water Gun gives enemies the Wet effect.
  Lava, honey and shimmer are no water.
- **Fixed**: the node Seasoning, which takes five different foods, could take the Eternal Fruit for one of them, and the world has only one. No node takes an artifact for a food any more.
- Tested on a dedicated server without clients: every node's price and order; every step of the chain by hand and with Quick Buff; healing, kills, coins and the word of a kill from the server to the killer's client; the explosion through walls, on a worm, on a boss and on the run; the 30 in all three difficulties; electricity, fire and burns in water, honey, shimmer and lava; and all the
  older suites. No error; one measure of the Lethal Learning Mechanism's tentacles missed its limit, which was mine and too tight for somebody right beside him (nothing of his has changed). **Not played in game**: sounds, the glass on a real screen, and a session of two real players are not tested.
- Proofs: `docs/media/2026-12-29_artifact-eternal-fruit-explosion.gif` (`tools/sim/update_0_90_0_sim.py`: recorded on the test server, drawn with the mod's own shader) and `docs/media/2026-12-29_research-eternal-fruit-chain.png`. The third shock and the water were made anew in 0.91.0.

## 0.89.2 (2026-12-29)

- **One tentacle for each player** (user: "make it so the grab spear tentacle is one for each player instead of 2 so it does not seem like overkill. if singleplayer them all tentacles target the same"): the Lethal Learning Mechanism's grab.
  - **With others**: one for each of the four nearest, at where they stand or, every other time, where they are running to (my call: or nobody who keeps moving would ever be caught). The tentacles he doesn't need stay raised. His duplicate does the same with those he isn't after.
  - **Alone**: all eight go for you, one just after the other: at where you stand, at where you run to, and in between. Only when that would leave you no way out are there fewer, and one when you are out of his reach (my calls). Whoever watches the lines gets away from nearly all of them: 1 of 84 throws caught them in the test.
  - Warning, range and damage are as they were.
- Tested on a dedicated server without clients: 128 throws at two to six players, his and the duplicate's, never two at one; 120 throws at somebody alone who stands, runs or circles, in the air and on the ground; and all the older suites. No error. Not played in game.
- Proofs: `docs/media/2026-12-29_boss-lethal-learning-mechanism-grab.gif` (three players, then somebody alone) and `-two-of-him.gif`, drawn anew. The comparison of 0.89.1 (`-tentacles.gif`) is gone: it showed two for each.

## 0.89.1 (2026-12-29)

- **The Lethal Learning Mechanism's tentacles stretch in one sweep** (user: "users pointed visual disruptive feeling on the tentacle stretch because the stretch from a weird breaking point. Make it so the tentacles stretch dinamically from the botton of the brain (were they are connected) seamlessly without generating weird angles"). A striking tentacle used to
  climb to where its claw had waited beside his head and fold back there. Now it leaves the collar under the brain and goes straight for you.
  - Before the strike the claws gather under him, drawn back on the line they will take, the spare cable in waves. As they shoot out, the waves go and cable comes out of the collar; at full stretch it is taut. On the way back it goes slack again.
  - Holding somebody, the cable runs round his body. Raised (as he roars, before a beam), the claws open like a crown, without the hooks they had.
  - The line that warns you starts at the claw and is gone behind it.
  - At full stretch a tentacle ends a sixth less far from him (its claw starts closer to him and goes 540 px, not 620); warning, range and damage are as they were.
  - Measured in fights on the test server: along a striking tentacle the sharpest turn within two tiles of cable is 6 to 11 degrees as a rule and 62 at worst. It was 88 to 155 as a rule, and 180 at worst.
- **The blackout preview's glitches** (user: "there was some visual glitches, could they be happening in game or its just a simulated generation problem?"): both.
  - **Only in the preview**: the third white eye that hung still at the top the whole time, and the rings and scraps that stayed behind. The program that wrote the GIF took what had turned black for unchanged. The game draws every picture anew.
  - **In the game, too, and fixed**: his eye opened half red and half white at a new place; it took a quarter of a second to turn red; it could blink away while red, right before he came; the light behind him was a flight of steps; and he could turn up right on top of another player (56 px in the test). Now he opens it white, it turns red in four ticks and stays
    open, one smooth streak runs behind it, and he keeps 270 px from everybody he isn't after.
- **In the blackout he hurts only while he dashes** (user: "make so the bran only deals damage on this attack during the dash and not while its eye is white (pre-targeting)"): the user was right. Hunting alone, he hurt for the first two ticks of every dash with white still in his eye. Tested with somebody in the very middle of him for 18 whole blackouts, him and
  his duplicate: hurt in the 20 ticks of each dash, his eye all red, and never otherwise.
- **The mod's description** (user: "update mod description since it is outdated"), in the game and on Steam, counted in the game itself: 258 items, 11 bosses and 5 mini-bosses, 35 enemies, 6 areas, 2 invasions, 13 artifacts.
- **An update note for the players** (user: "now every update has to come with a very simple update note so it does not stay black on the steam update notes for the players to see what changed. Simple list of additions or balancing updates (no heavy details)"): `changelog.txt`. tModLoader puts it on Steam by itself when the mod is published. This first one covers
  everything since 0.81.1, the last version on Steam. From now on every version adds its lines, and `tools/check_update_note.py` says so when one is missing.
- Tested on a dedicated server without clients: all of the above and all the older suites. No error. **Not played in game**: the tentacles, the dark and the sounds on a real client, and a session of two real players are not tested.
- Proofs: every `docs/media/2026-12-29_boss-lethal-learning-mechanism-*` is drawn anew (`tools/sim/update_0_88_0_sim.py`, `update_0_89_0_sim.py`), with a GIF writer that no longer leaves anything behind.

## 0.89.0 (2026-12-29)

- **The Lethal Learning Mechanism's probes** (user: "make so he summons 2 probes every 10% health lost and he also start the fight with 2 probes"): two as he roars, two more for every tenth of his life he loses, twenty in a whole fight at the most. **Mind Probes**: his eye in a steel ring on three claws. The Destroyer's
  Probe's numbers (400 life, 20 defense, a bolt for 88 before armor, a heart every other time), but touching them doesn't hurt (your rule for him).
  - A probe shows its line first, which follows you for half a second, then stands still for a quarter, and then it fires. Walls stop the bolt, and a weapon skill can cut it.
  - My call: all probes over a player share **one clock**: a bolt every two seconds with two of them, every second with twenty, at most 66 a minute (twenty of the Destroyer's would fire about 600). They hold their fire upside down and in the dark, and none comes then or while he holds somebody; those he owes come right after it.
  - They spread evenly over the players, and fall when he does. With the duplicate about, one of each pair comes out of either of the two, so they don't tell which is he.
- **The two of him leave you a way out** (user: "make modifications and security measures so when there is the duplicate their attacks dont overlap and turn into a impossible to dodge set up, it should be harder to dodge when they both are attacking but not impossible"):
  - **Only one of the two fills the screen at a time** (the words, the net, the beam that follows, the turning beams), and they take turns at it. The other one aims at somebody: its tentacles, its short shots.
  - **Both give more warning than one alone**: 12 ticks more between two lines of words, 8 more before the tentacles strike and between the look and a short shot, one tentacle fewer at somebody, beams 10% slower (two turning ones at the most), a little more rest.
  - **Whatever is aimed asks first** whether everybody near it still has a way out, through all that is in the air or announced, at a slow walk, a moment late and a little clear of everything. If not, it waits up to a second; if that doesn't help, it isn't thrown at all. The probes' shots ask, too, also when he is alone.
  - **Measured** on the test server, with two careful stand-ins in boots and wings (a fifth of a second to react, no dash): with both of him they are hit 6.0 times a minute (12.4 in 0.88.0), with him alone 5.3; moments without any way out 4.2 a minute (9.8 in 0.88.0), with him alone 3.6.
- **In the blackout the duplicate dashes as well** (user: "also make so during black out the duplicate also dashes but at a different player (if available)"): his five dashes and its five, never two at once: he comes, a third of a second later it does, always at somebody else. Both eyes can be seen. Alone, a player has only his
  dashes to dodge, as before.
  - With two of them, each fixes on its player half a second before it starts (a quarter of a second for him alone): enough to run out of the way in Lightning Boots, wherever it comes from. Where the two players stand close, the second comes along the same line from the other end; and if there is still no way out, it only
    looks (2 to 4 times in 20). In the dark it takes half damage, as he does.
  - Measured with careful stand-ins in Lightning Boots, who don't dash: one dash in six hits somebody. **Where he hunts alone every dash does**, as in 0.88.0: those take a dash of one's own, and are as they were.
- **Upside down the duplicate does nothing** (user: "the duplicate should not attack during the upside down attack"): it waits beside the gates and begins again three quarters of a second after the last one. Tested three times each with one, two and three players: not one attack, and nothing of its in the air.
- **"Very Cog, Very Punk" and the Cogpunk Artifact Slot** (user: "make so defeating all mech bosses reveal a new secret node called "very cog, very punk" that costs 4 knowledge points and unlocks the cogpunk artifact accessory slot this slot should only accept artifact tier accessories"): a node that shows itself in the Ancient Research tab,
  above The Basics, once the Destroyer, the Twins, Skeletron Prime and the Lethal Learning Mechanism are beaten (my call: each counts where the character was there for it, in this world or another). 4 points open the padlocked slot under the accessories.
  - It takes the **Star of Honor**, the **Mechactus Core** and the **Irradiated Scales** and nothing else, dye beside them. A right click on one puts it there. The rule that only one artifact accessory is worn at a time still holds: the slot spares you a normal one.
  - **Nothing in it gets lost** (user: "Verify for bugs like itens vanishing on this slot when reloading or reentering the world"): 150 trips out of a world and back through real character files, with the item, its reforge and the dye the same every time; a session without the mod; loadouts (the slot is one for all three); a mediumcore death; a second
    copy of an artifact; a client's word to the server.
  - Found and fixed on the way: the check that no artifact exists twice never looked into modded slots or into the loadouts not in use (`Core/Systems/StowedItems`).
- **Fixed on the way**: the Orbullom's page in the Artifacts tab was written in 0.80.0 but never put there; it is there now.
- Tested on a dedicated server without clients: everything above, whole fights alone and with three players, and all the older suites. No error. **Not played in game**: the shaders, the dark, the sounds and the slot's own window on a real client, and a session of two real players are not tested.
- Proofs: `docs/media/2026-12-29_boss-lethal-learning-mechanism-*` (`arrival`, `probes`, `two-of-him`, `blackout-two` are new) and `2026-12-29_equipment-artifact-slot.png` (`tools/sim/update_0_89_0_sim.py`). The arrival of 0.87.0 without probes is gone.

## 0.88.0 (2026-12-29)

- **The Lethal Learning Mechanism's fight, rebuilt** from the user's playtest ("its almost perfect! Forget optimization lets improve this boss effects and attacks more"):
  - **Tricks at any moment** ("the position swap and item swap are iddle tricks that the boss can do on the middle off any attack or during down time at random times, so no obligatory "spears" after swap"): swapping two players, shuffling a hand and a new one, **blinking away** in a storm of torn
    picture and out again behind somebody ("so he can also glitch teleport sometimes to catch players off guard"), every 5 to 9 seconds at first, 2.5 to 5 at the end, also in the middle of any attack, upside down and in the dark. A swap needs no tentacles, only two marks that close in on the two, and
    **both keep their speed** ("swapping should mantain their inertia/movement").
  - **Words** ("a bit faster or has more horizontal projectyles so the player cant just go arround"): lines of 26 to 36 letters, as wide as the screen, which keep over their player while he writes; three to five lines, 0.8 to 1.2 seconds apart, falling in one of four orders. They **come up from below at
    somebody who flies**, and now and then from a side. The spaces between the words are the way through.
  - **The tentacles grab** ("the spear attack should be a grab attack and should try to target up to 4 enemies if possible (if they are in range"): up to four players within 40 tiles, each by a tentacle that shows its line first; drawn in, then the current runs down the tentacles in three shocks, 270 in all
    before armor, 1.5 times his hardest blow, and he throws them away. Held, a player can do nothing at all, nothing else can hurt them, and nothing can hurt him.
  - **The net** ("should cover a bigger area so it has more chance to affet multiple players"): 118 by 48 tiles, 45 neurons, laid over as many players as it can cover. A signal runs along each line first, and lightning follows it.
  - **The beam** ("should be able to perform on any direction ... like salamancer laser, but not so big and not green") in three ways, never the same twice running: one that turns after somebody, from any side; two, at the end three, that turn round him like a lighthouse's; and four to six short shots, each from
    wherever he turns up, each at somebody else.
  - **Upside down** is an attack of its own, and rarer ("The trick attacks should be less common than normal atttacks"): **everybody is brought to one place** first, then **five gates**, each with its opening somewhere else, shown by lights running ahead of it. A gate goes through a player: 180 before
    armor, once, no dragging. New: the gates are lightning between two rails of wire.
  - **Blackout** likewise: six seconds and **five dashes**, each at another player, 180 before armor (150 before), **as big as his whole brain** without the tentacles, though only his eye shows. The players' own eyes shine in the dark. He takes half damage meanwhile. Touching him hurts nowhere else ("he should not deal contact damage except on the blackout attack").
  - **Two of him** ("on his second phase (half health) he summons a duplicate (with 2 less tentacles so observative players can catch)"), in place of the four echoes: at half his life his skin tears off and there are two, shuffled like cups. The duplicate has the life he had at that moment, as its own; takes 25%
    less damage; has six tentacles; no life bar or name under the cursor, and then he has none either, so nothing tells them apart (the bar on top of the screen is his). It attacks, never the player he is after (he takes another every 5 seconds, and so does it), never the same attack as he, keeps to the free side of its own player, and stands aside while he turns the screen or the lights off. Alone, a player is only fooled by it: it
    makes his faces and gestures and does nothing. While it lives, **the two change places** every 5 to 9 seconds, at the end every 4 to 7. When he dies, it goes; when it dies, he goes on.
  - **No pattern** ("ensure that the Lethal Learning Mechanism boss is not looping the same attacks or looping the same pattern"): every attack is chosen anew, by how long it hasn't been seen and what suits the moment, never the one before; and it is done another way than last time. Over 60,000 choices no order
    repeats: whoever remembers his last two attacks still has about four equally likely ones before them.
- **Shocked!** (user: "Add a new debuff effect called "Shocked!" it should increase electric damage taken by 5% and can stack up to 3 times, o the third stack it should briefly stun (1.5s) and consume all stacks"): every electric hit puts a stack on whoever it hurts, enemies and players, for 8 seconds; the third stuns
  for 1.5 seconds, bosses only lose their stacks. Two stacks are at least half a second apart, and for 5 seconds after a discharge nothing charges its victim again (my calls: a fast weapon would stun without end). Mini-bosses and worms aren't stunned either (my call).
  - Enemies get it from vanilla's electric weapons: the Thunder Zapper, the Storm Spear, the Magnet Sphere, the Electrosphere Launcher, the Influx Waver, the Charged Blaster Cannon (new in the list), the Lightning Auras and the Zapinators.
  - Players get it from Martian Turrets and Gigazappers, the Lunatic Cultist's and the Vortex's lightning, the Etherian Lightning Bug, a jellyfish while it discharges, the Naga Mage's rays and shield, and this boss's net and gates. A live catwalk of the disposal facility and the current in his tentacles stun at once and take the stacks along.
- **Weak spots are 10%** (user: "mech enemies and bosses should take 10% more electric damage ... change the other situational damage weakness to 10% aswell instead of 20%"): machines to electricity, the undead to the holy, plants, insects and slimes to burns.
- **Nobody is hurt by anything else while a grab has them** (user: "during grab attacks animation players should not be able to be damaged by other stuff outside of the grab untill the grab ends"): one guard for Trash-Tr0m, Horacio (who had none), the Salamancer, the Blob and this boss. Burns, poisons and drowning wait, too.
- Fixed on the way: a current no longer gives Tetanus, which machines give by touch; and he does fly round to the other side of somebody now and then, as he was meant to since 0.87.0.
- Tested on a dedicated server without clients: every attack against four ways to move, whole fights alone (176 s) and with three players (107 s), every trick in the middle of every attack, one to six players against the tentacles, the duplicate with one to three players, the five gates and five dashes, every electric
  shot and touch on enemies and players, every grab with something else striking meanwhile, and all the older suites. No error. Not played in game: the shaders, the turned picture, the dark and the sounds on a real client, and a session of two real players are not tested.
- Proofs: `docs/media/2026-12-29_boss-lethal-learning-mechanism-*` (`words`, `net`, `beam`, `grab`, `upside-down`, `blackout`, `tricks`, `duplicate`, `two-of-him`, `eye`, `end`) and `2026-12-29_effect-shocked.gif` (`tools/sim/update_0_88_0_sim.py`), drawn by the mod's own code and shaders from fights on the
  test server. Those of 0.87.0 that showed the old fight are gone.

## 0.87.0 (2026-12-28)

- **The Lethal Learning Mechanism, the fourth mechanical boss** (user: "it is suposed to be the missing mechanical brain boss ... should be the hardest mechanical boss and Look like a mechanical AI brain mastermind with wire tentacles and a very expressive eye that also
  changes color"): a great brain of pink folds behind a visor with one eye, gun barrels behind its crown, eight wire tentacles with claws under it. At two thirds of his life his skin tears off, as the Twins' does, and the steel beneath glows in the colour of his eye; under a
  third he is in a hurry. A **Mechanical Brain** calls him at night (5 iron or lead bars, 3 Souls of Light, 3 of Night, 20 wire and 10 Rusted Cogs at a Mythril or Orichalcum Anvil; the Last Ghedalari sells it for 12 gold and 80 silver once he is beaten), or he comes by himself as the other
  three do, one night in ten after an altar is broken. He leaves at dawn.
- **His eye** has twelve moods and every look between any two of them, a pixel at a time; nine colours that spread from the pupil and say what he is about to do; and signs in the pupil's place: dots while he thinks, a question mark, arrows, a ":(" at his end.
- **His four tricks**, all the user's:
  - **Swap** ("he can switch players positions (like player a to player b and player b to player a, to cause confusion)"): marks run between two players, then each stands where the other stood, with two spears waiting there. Of four players two pairs. Somebody alone changes places
    with him (my call). Nobody ends up in a wall: without room for both, neither moves. Nothing hurts them for the first moment.
  - **Upside down** ("the players screen turns upside down for a time (like the gravity potion but without the reverse gravity effect) and they have to dodge while inverted"): eight to nine seconds, while gates of live wire come from both sides. The cursor points at what is under it,
    life bars and damage numbers stand where they belong, menus stay as they are. It needs Color or White lighting; with Retro or Trippy the gates come and the picture stays.
  - **Your hand** ("switches the player hand equiped item/weapon to another random item from his inventory and puts the previouly hand equiped item/weapon on another random slot of the player inventory (security measures for no item vanishing and artifact itens related bugs)"):
    the hotbar and the bag only, never armor, accessories, coins, ammunition or what is on the cursor, and never in the middle of a use. Nothing is made, copied or thrown away: the very same items change places. A small picture over your head shows what you hold now.
  - **Blackout** ("make the whole scree black except for his eye for a brief time during the fight (anything cant be seen not even menus only his eye), all interactions should still be possible"): three seconds and two hunts, four and a half and three in his last third. His eye opens
    somewhere, looks at you, turns red and comes; only the eye can hurt you then, and it sounds from where it is.
- **Five attacks** (my call), one or two between two tricks: words he types in the air, whose letters fall in turn (the gaps between the words are the way through); his tentacles as spears; a net of neurons round you whose lines light up before a signal runs through them; and in his
  second half a beam that turns after you, and four of him, of whom only the real one looks at you.
- **The numbers** (my call): 84,000 life in Expert, the Twins' 64,500 and 30%, and a third more for every further player; 58 to 88 damage a hit, 150 when he rushes; floating beside you he does none.
- **Plantera waits for all four** (user: "required for progression alongside the other mechanical bosses (so now the player has to defeat all 4 mechanical bosses)"): no pink bulb grows before he is beaten, one from before can't be broken, and "The jungle grows restless..." comes when
  the last of the four falls, whichever it is. The Guide says who is missing. What enemies drop after "all mechanical bosses" (the Reaper's Death Sickle) waits too. A world that has already beaten Plantera goes on as it was.
- **Souls of Insight** (user: "add this new soul material to craft recipes that required all previous souls to be made"): 25 to 40 from him, with 20 to 35 Hallowed Bars. Every recipe that asks for Might, Sight and Fright now asks for as many of Insight: True Night's Edge (20), the Avenger
  Emblem (5), the Drax, the Pickaxe Axe and the Advanced Container (1), and any other mod's.
- **Kept light** (user: "Verify optimized ways to implement this update"): a whole attack is one projectile, at most eight of them at once; all his pictures are 7 MB (the Salamancer's 123), drawn in one batch; his eye's moods are two small lids drawn to an edge that is worked out, not
  pictures; the turned screen is one pass over the finished picture, only while it is needed; his hand trick and the screens send nothing over the network.
- Tested on a dedicated server without clients: every attack against four ways to stand about, whole fights alone (161 s) and with three players (98 s), 21,000 shuffles of bags with each of the 5,778 items there are and all 13 artifacts (none lost, none doubled), swaps with one to four
  players, what waits for him in three states of a world, his nights, the turned cursor and the end of the black screen, every sprite his own drawing code lays down, and all 28 suites. No error. Not played in game: the turned picture, the black screen and the sounds on a real client, and a
  session of two players are not tested.
- Proofs: `docs/media/2026-12-28_boss-lethal-learning-mechanism-*` (`arrival`, `soul`; those of his fight went with 0.88.0, which rebuilt it).

## 0.86.0 (2026-12-28)

- **Plants, insects and slimes burn harder** (user: "make so plants insects and slime enemies take more damage from fire burn effects (20%)"): exactly a fifth more from On Fire!, Hellfire, Cursed Inferno, Shadowflame and Daybreak, oil included, and taller flames on them. That is every
  enemy of those three groups (`docs/design/enemy-groups.md`): Plantera, the Queen Bee, King and Queen Slime, the Fungimancer, Bezorro and the Tar Tyrant too. Frostburn is cold and stays as it was (my call), and so does the blow that sets them alight.
- **Pyromania**, a new node on the main research tab (user: "that costs a knowledge point and makes so fire burn effects last longer (+1.5 seconds)"): 1 point after The Basics, between them and the sparks, there from the start. Every burn you put on an enemy lasts 1.5 seconds longer,
  from whatever: weapons, arrows, flasks, summons, sparks, a combination's passive. What isn't your doing stays as it was: lava, traps, the shots of town folk.
- Tested on a dedicated server without clients: ten seconds of each burn on fourteen kinds of enemy, the node bought, refused without a point, saved and loaded, 180 flaming arrows of the player's, a town NPC's and a trap's, and all 27 suites. No error. Not played in game: the new
  flames, the node in the window and a session of two players are not tested.
- Proofs: `docs/media/2026-12-28_combat-fire-burns.gif` and `_research-pyromania.png` (`tools/sim/update_0_86_0_sim.py`).

## 0.85.0 (2026-12-28)

- **The Runewrench is the Cogwrench** (user: "instead of rune wrench it should be Cogwrench, the cog that it launches should deal more damage and knockback and it should launch even while hitting on the air aswell. Also rework the design tso it is less
  silly and more cooler (like prompt image)"): a long haft of braided bone whose end grips the hub of a great saw wheel of dark steel, Horacio's own, with hooked claws, bent spokes and ember runes in its ring. The wheel runs up as the blow comes round and
  **every swing tears it loose**: off the ground it saws ahead, over steps and up walls, in the air it flies at the cursor and rolls on from where it lands; the next one burns in on the hub. It does 80% of the blow's damage (45% before) with 1.25 times its
  knockback (half before), and the 50% more against machines counts for it too. A Runewrench you already have turns into it.
- **The Runespring Bow fires coghead arrows** (user: "should fire coghead arrows while consuming normal arrows and keeping their added damage and arrow effects"): whatever arrow it is given, of the game or of any mod, stays that arrow (its damage, fire, pierce, blast), with
  a steel point through a spinning cog. **Off every enemy it strikes a cog leaps at another for 70% of the damage** ("if it pierces it should proc on all pierced targets on hit"), or back at the same one if it is alone. The cog of the third shot is gone. All 15 arrows there
  are were tried. An arrow and its cog are nearly two hits, so the pause after a burst is longer.
- **The Runespring Whip's cogs leap** (user: "when a summon procs its tag effect on a enemy it launches a cog that leaps to another enemy instead of this circling cog effect"): exactly that, at most one every third of a second for each marked enemy, and back at the same one if
  there is nobody else, as with the bow (my call).
- **The Cogmancer makes one great gear**, of the size it had, without the small ones.
- **The Cog-launcher's cog bounces off enemies as off walls** (user: "should not pierce enemies but bounce on the like walls, any added pierce effect should turn into extra bounces for it"): five bounces in all, the three off walls it had and one for each of the two enemies it
  went through; pierce that something adds becomes bounces. **The Runecog Launcher's does too, and picks its next target at every bounce** ("not exactly "homing", but targeted bounce"): four bounces, each straight at the nearest enemy it can see. It no longer comes home by
  itself: **whoever shot it, and nobody else, takes it back by touching it, with half of the steam it cost**.
- **All five are measured against adamantite and titanium now** (user: "their anchors should be adamantium and titanium gear and not mythril ... balance out slightly above the anchors and consider not just raw base dps but also debuff (and steam/mana on the weapons taht use
  it)"), and **all their cogs give Tetanus**. Damage: Cogwrench 52 to 56, Runespring Bow 26 to 31, Cogmancer 28 to 45 (18 mana, 14 before), Runecog Launcher 40 to 60; the whip hits as before and its cogs for 20. Averaged over a bare and an armored enemy they do
  6 to 19% more than their anchors, Tetanus counted (`docs/balance/weapons.csv`).
- **Enemies have groups** (user: "create groups to better categorize enemies so we can aply diferent effects for enemy groups for gameplay and imersion purposes"): machines, undead, nagas, cog cultists, spirits, constructs, plants, insects, slimes, beasts and demons, the game's
  own enemies sorted by what its Bestiary says of them (`docs/design/enemy-groups.md`).
  - **Machines can't get Tetanus and take 20% more damage from electricity; the undead take 20% more from holy attacks; only nagas are immune to Infused Poison**, as asked. Which of the game's weapons are electric or holy is my call (the Thunder Zapper, the Influx Waver, Excalibur,
    Holy Arrows...); their tooltips say so.
  - **Cog Cultists are people now, Horacio is a machine**, and so will every boss of the cult be. The cultists bleed, sound like people, can be poisoned, and still drop their Rusted Cogs. Horacio takes the Metal Wrench's and the Cogwrench's bonus and gives Tetanus by touch.
  - The undead had gaps (the Dungeon's Armored Bones, mummies, ghouls, vampires, Zombie Elves and more were missing), so You Are Dead (Literally) works on them now too. Santa-NK1 counts as a machine.
  - A slow-motion kill throws about what the enemy is made of: leaves, rubble, green blood, a cold light.
- Tested on a dedicated server without clients: every number above, a wheel for each of 82 swings on the ground and in the air, every arrow, the whip with four spiders, the bounces with and without added pierce, the catch by the shooter and not by another player, every enemy's
  immunities, and all 26 suites. No error. Not played in game: the drawing in motion, the sounds and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-28_weapon-cogwrench.png` and `.gif`, `_weapon-runespring-bow.gif`, `_weapon-cogmancer.gif`, `_weapon-runespring-whip.gif`, `_weapon-cog-launchers-bounce.gif`, `_combat-weak-spots.gif` (`tools/sim/update_0_85_0_sim.py`). Deleted, as they showed what is gone:
  the five weapons' clips of 2026-12-26 and 2026-12-27.

## 0.84.1 (2026-12-27)

- **The old Driller is back** (user: "keep the old driller just change the loot to hardmode ores, i liked better the pre hardmode design"): its look, its numbers and how it hunts are what they were before 0.84.0. What stays is the loot: in Hardmode it drops Cobalt,
  Palladium, Mythril or Orichalcum Ore, with Driller+ researched Mythril, Orichalcum, Adamantite or Titanium Ore and the gems. In an Expert world the game itself makes weak enemies stronger in Hardmode, this one too, as always: 210 life, 16 defense, 34 contact damage.
- **Correction**: 0.84.0 said here that the drilling Driller's tip used to be cut off. It wasn't: compared pixel by pixel, it only touched the edge of its picture. Its original pictures are back.
- Tested on a dedicated server without clients: its numbers and 400 drops of each kind before and in Hardmode, a minute's hunt of each, and all 23 suites. No error. Not played in game.

## 0.84.0 (2026-12-27)

- **The Cog Pigeon is gone** (user: "remove the cog pigeons, it was a bad idea"), with its item and everything about it.
- **The Naga Scale armor, designed anew** (user: "it should have the same color of the actual naga enemy scales ... rework this armor with the new colors and a better design using more of the be the golden belts and ornaments that the naga uses and a
  ancient/tribal style"): whoever wears it is a small naga. Dark mauve scales, the snake's flat head for a hood with the ribs of its inside showing, a gold crown with a jade stone, and two lights in the dark under it; a gold collar with fangs strung under it,
  scale rows between gold bands on the shoulders, gold round the arms, a gold belt and the nagas' long tabard. The Naga Scale itself has the nagas' colour too.
- **Its tail has weight** (user: "its too stiff while running and jumping/falling it should have a more smooth gravity affecteted cloth like motion"): fifteen joints dragged through the air by whoever wears it. It streams out behind a run and ripples, hangs under
  a jump, flies up over a fall, drapes over steps and leans on walls, swings round behind them when they turn, and lifts itself back into an S when they stand.
- **The armor is worth its place now** (user: "it is only available after one mech boss is deafeated so make it comparable to hallowed bar mage armor with a bit more damage but a bit less defense"): 28 defense (Hallowed 31), +25% magic damage, +18% magic critical
  strike chance, +100 mana, -12% mana cost, +8% movement speed: a cast is worth 4% more than in Hallowed armor.
- **Its serpent gives more** (user: "it should give 20% cast speed and - 50% mana consumption for 15 seconds after swalow a debuff and the player becomes imune to that swallowed debuff for this duration"): exactly that, and still 75 life and mana at once and
  2 minutes until it is back. The buff says what you are immune to.
- **Drillers in Hardmode** (all but the loot was taken back in 0.84.1; user: "drillers should start to drop hardmode ores on hardmode, but they also get stronger with adamantine drill tip and titanium plating"): those that spawn there wear titanium plates and an adamantite bit. 420 life, 26 defense, 78
  contact damage (between the Digger and the Armored Skeleton), harder to push, faster on the ground and in the rock. They drop Cobalt, Palladium, Mythril or Orichalcum Ore; with Driller+ researched Mythril, Orichalcum, Adamantite or Titanium, and the gems as before.
- **The Cog-launcher, rebuilt** (user: "improve the design of the cog launcher as it is cropping some cogs on the "reload animation""): a brass drum with the next cog turning in its window, steel rails, a pair of claws. On a reload the slide runs back, fetches the
  next cog and rolls it out into them: eight pictures instead of three, and no cog is cut off any more. The Runecog Launcher is built the same way, in indigo enamel. No number of theirs changed.
- **The readme is a short presentation** (user: "keep only necessary non technical information so it is a brief apresentation of the mod"). The list of what is in the mod moved to `docs/design/content-overview.md`; what else it said is in SETUP.md, SKILL.md or this
  file, or was an old plan.
- Tested on a dedicated server without clients: nine mage's sets worn, 89 debuffs, the immunity and the mana, the tail thrown about for 200,000 ticks, 1,600 drillers' drops and a minute's hunt of each kind, and every earlier suite again: 23 in all, no error. Not
  played in game: the drawing in motion, the sounds and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-27_armor-naga-scale.gif` (the tail as the mod's own code moved and painted it), `-serpent.gif`, `.png`, `_weapon-cog-launchers.gif`, `_weapon-runecog-launcher.gif` (`tools/sim/update_0_84_0_sim.py`).

## 0.83.0 (2026-12-26)

- **The Orbullom sits on a ring** (user: "the pieces under the orb are cropping into chest piece area and does not look great with other robes or mage armors. Provide a fix"): its collar is gone. 37 of 39 chest pieces measured begin right under the head, and
  the game draws the near arm over the head, so whatever hung below the globe lay on the robe and was cut by the arm. Now it ends in a thin gold ring at the neck, with a glint that runs along it. The globe, its sky and its stars are the same, pixel for pixel.
- **The Rat King's shots fly 15% faster** (user: "increase speed of rat king projectyles a bit"; 15% is my number): droppings, clods, the storm's slices, the wheel and what it bursts into. Same paths, reach, warnings and damage; in 80 of 80 volleys there was still
  exactly one gap that fits you.
- **The Cog Pigeon** (user: "add a new critter passive small creature on the game called "cog pigeon" they are actualy surveilance drones of the cog cult"): by day it walks about towns, now and then the forest, nods, pecks, and is off when somebody runs at it. When
  it thinks nobody minds it runs a lens out on a tube and takes somebody's picture. After two, or at dusk, it leaves. A bug net catches it; half of them drop a Rusted Cog. It has 5 life like every small critter, so your summons leave it alone.
- **Five weapons of the Enchanted Cog, one for each class** (user: "add one weapon for each class for enchanted cog tier made with enchanted cog and a previous pre hardmode weapon"), each made of the weapon it comes from and 6 Enchanted Cogs at a Mythril or
  Orichalcum Anvil:
  - **Runewrench** (melee, from the Metal Wrench): the slam drives the cog out of its jaws; it rolls off through everybody and up walls.
  - **Runespring Bow** (ranged, from the Cogspring Bow): with the third arrow of a burst a cog flies out that ignores armor and leaps between three enemies.
  - **Cogmancer** (magic, from the Scrapmancer): sets a great gear in the air at the cursor, two smaller ones running in its teeth.
  - **Runespring Whip** (summon, from the Cogspring Whip): 9 summon tag damage, and a cog stays with whoever it strikes. When they die it finds the next one and marks them too.
  - **Runecog Launcher** (Mechanist, from the Cog-launcher): off a wall its cog goes for the nearest enemy, 20% stronger each time, and then it comes home. Caught, it gives 3 of its 6 steam back.
  - Against one enemy three of them do what vanilla's weapon of that anvil does, within 4%. The bow does 55% more than the Mythril Repeater, because the Cogspring Bow already does 29% more; the whip lies between the Firecracker and the Cool Whip.
- **The Naga Scale armor**, for mages (user: "Add a new armour for mage class made with naga scales and mythril/orichalcum"): a cobra's open jaws for a hood, its tail trailing behind you. 45 bars of either metal and 18 Naga Scales, about nine nagas. 28 defense, +22%
  magic damage, +13% magic critical strike chance, +80 mana, -12% mana cost, +8% movement speed: a cast is worth 3% more than in Mythril or Orichalcum armor (user: "slightly better than other mage armors on the same progression tier"), 3% less than in Adamantite.
  - **Its set bonus**: a serpent sleeps in the scales. The next debuff somebody lays on you never acts: the serpent rears up, strikes it out of the air and swallows it. You get 75 life and 75 mana and cast 25% faster (my number) for 20 seconds while it winds round
    you; then it sheds its skin, and it is back 2 minutes after the bite. Three bars on your chest light up as it recovers.
  - **What it leaves alone** (user: "not work for area global debuffs"): what a place does to you (lava's fire, an icy lake, toxic sludge, tar) and what your own items cost (Potion Sickness, Mana Sickness, Overheat). The same fire from an enemy's blow is eaten.
  - **What it costs the game** (user: "Verify optimized way to implement"): your own game compares your buffs with last tick's just before they act. 0.0003 ms a tick while the serpent is awake, nothing worth measuring otherwise, no memory.
- Tested on a dedicated server without clients: the five weapons used for 20 seconds each beside the ones they come from and vanilla's, seven mage's sets worn, 89 debuffs, fourteen pigeons for 9,000 ticks, and every earlier suite again: 23 in all, no error. Not
  played in game: the drawing in motion, the sounds and a real session of two players are not tested.
- Proofs, drawn from what the mod's own code did on that server: `docs/media/2026-12-26_artifact-orbullom.gif`, `_weapon-*.gif` (`tools/sim/update_0_83_0_sim.py`); the pigeon's, the first armor's
  and the first Runecog Launcher's went in 0.84.0.
  Redrawn: `_artifact-orbullom-star.gif`, `2026-12-24_boss-rat-king-gun-burrow.gif`, `-storm-wheel.gif`.

## 0.82.0 (2026-12-26)

- **The Fungimancer's magic, drawn anew** (user: "now improve fungimancer lasers mushroons and explosion visuals"):
  - **The laser** is light from a prism. Its warning is a thin line and eight coloured strands that close in on it; where they meet it burns, white at its heart, the whole spectrum across it, and then the strands part again.
  - **The prism's volleys**: the warning is as wide as the beam will be. It fills from its middle to its edges and arrows run the way the light will come, so you see the safe lanes from the start. The beams race with threads of light round a white heart.
  - **What he rains** is a glowing cap that opens and closes like a jellyfish as it sinks, its gills full of the spores it carries. **What circles him** are red toadstools that spin; in their last second the toad inside opens its eyes, and then the cap bursts.
  - **The rainbow mushroom** grows in spurts, its colours running down over it faster and faster, rays of light turning behind it, and cracks before it goes.
  - **The missile** has a shark's mouth on its nose and spores burning out of its stalk. Before it goes off by itself a circle fills up as far as it will hit.
  - **His explosions are toadstools**: a flash, a ring to the very edge of what it hits, and a cloud on a stem with a spotted cap that rolls over its lit gills. The rainbow mushroom's stands more than a third of the screen tall, with every colour in it. It is drawn behind everybody, so you still see the fight.
  - My calls, so they don't look out of place beside the rest: his rainbow spores and the bubble he burps (there is a toad in it), and the cloud he teleports and dies in.
- **The spore mist** of toadstools and falling mushrooms is a gas now (user: "Also rework/improve the spore mist effect from toadstools and falling mushrooms to better match our current quality"): puffs that swim round each other, lit, spores drifting in them. It hurts at the same moments
  and as far as before; the thin haze round it doesn't.
- **His mushrooms are never elites** (user: "fix a issue were his mushroons could spawn as elites"): every hostile creature rolls for a rank as it appears, and they are creatures so that you can shoot them. About one in thirty was an elite, the rainbow one as well (up to 75% more life
  in the race against its five seconds). Now none is, nor the toadstools that hatch from his caps (my call). Wild toadstools still can be. Other mods can mark their own with the set `Cogpunk/NeverElite`.
- Damage, timing and reach of his attacks are as they were: compared tick by tick with 0.81.1. The hitboxes of what he rains (30 x 28, was 20 x 20) and of what circles him (34 x 34, was 28 x 28) follow the bigger drawings, so they are a little easier to hit, and to run into.
- **The Salamancer's wreaths can be seen** (found in the log of a real play session, not asked for): the lights she throws out in wreaths when she shouts had no picture of their own, so since 0.77.0 the game drew a sliver of the placeholder, 3 px high. They are
  the same lights as in the rest of her shout now, as `docs/media/2026-12-25_boss-salamancer-shout.gif` always showed them. What they do is unchanged.
- Two new checks for faults that make no noise: `tools/check_textures.py` (everything has its picture) and `tools/check_effects.py` (every shader is what its source compiles to). The second found that the light in his new laser would have slid along it as
  you ran; it was built again.
- Tested on a dedicated server without clients: 60,000 of his mushrooms, a whole fight in a real glowing mushroom cave, and every earlier suite again. No error. Not played in game: the drawing in motion, the sounds and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-26_boss-fungimancer-*` (`tools/sim/update_0_82_0_sim.py`: his attacks as the mod's own code played them in that cave, drawn with its own shaders; `-before-after.gif` has the old look beside it).

## 0.81.1 (2026-12-26)

- **The Cursed Conductor's face is in front of his shoulders** (user: "on some of his animations his shoulder layer in getting in front of his face but the face should be in front of the shoulder in perspective so it does not causes visual disruption"):
  both his arms, shoulders and all, were drawn over his head. In about half of his 238 pictures above the belt a shoulder covered some of his face, most of all when he bowed, slumped, stood up to salute or sent a train. Now it does in none. A dark line
  and a small shadow part his head from the shoulder behind it.
- His hands keep clear of his face too (my call): his cap swings past beside it, the whistle no longer dangles before his eye when he salutes, the lantern goes aside when his jaw drops, and when he bows his head goes down on his chest, not over his
  shoulder. Before his face there is only what belongs there: the whistle he blows, the hand at his visor, the cap as it comes off.
- At half his life the arm with the lantern is flung out. If the lantern is about to throw just then, that outburst waits until it has (half a second at most), so its flames never leave from empty air. What he does in the fight is as before.
- Damage, timing, attacks and hitbox are those of 0.81.0.
- Tested: every one of the 238 pictures measured in the finished sheets, the outburst at 131 moments of the lantern's attack, a whole fight, and every earlier suite again on a dedicated server without clients. No error. Not played in game.
- Proof: `docs/media/2026-12-26_boss-cursed-conductor-face-fix.gif` (before and now, side by side). His other proofs are drawn again.

## 0.81.0 (2026-12-26)

- **The Cursed Conductor, drawn anew** (user: "now redesign/improve cursed conductor sprites and animations so it cooler and smoother"): a dark greatcoat lined with crimson over broad shoulders, gilt epaulettes, a pressure gauge on his breast, a pocket
  watch swinging from his belt. A face of steel in the shadow of his cap, with eyes that burn there, a walrus moustache, and for a jaw a locomotive's cowcatcher with ghost fire behind its slats. Two exhaust stacks behind his shoulders. The turbine is a
  jet now, and there is a small ghost in his lantern. What was settled before stays: the robot, the smoking turbine, his torso to the screen, the lantern before his chest, no arm in the lantern's attack.
- **He moves in 350 pictures, not 25.**
  - He breathes, leans into the way he floats, and his coat streams out behind him. Below the belt he has a clock of his own, so his coat never jumps when an arm does something else.
  - When you get past him he turns: the lantern goes into both hands, and out on the other side. He used to flip.
  - The whistle goes up, is blown till his stacks blow with it, and comes down. To send a train he draws back, throws his arm out, holds it there, and lets it fall.
  - New: at half his life he is torn open, fire out of his jaw and his stacks (for the eye only: he goes on fighting meanwhile). In his entrance he takes off his cap, and fire stands out of his open skull. At his end he hears the last train and salutes it.
  - He comes and goes in ghost fire that eats him from the bell up, instead of fading.
- **The lantern's warning** is still only light: it swells, shafts turn in it, sparks are drawn in, and the ghost in the glass cries out.
- **The ghost train** has the size and the ways it had. Its engine is a skull with an ember eye, he is at its window, the dead look out of its carriages, two of them are hearses, and the last has a red lamp. It is drawn at 49 angles, not 9, so it bends
  round a loop or a wave without snapping. Its wheels turn, and it trails smoke and fire.
- **You see the track before the train**: real rails, laid from the gate it will come out of. The ring and the wave were rows of dots; the way in to the ring had no warning at all. The rifts his ghosts rise from are small gates now, and the ghosts have
  his green.
  - A bug on the way: the game doesn't draw a boss who is far off your screen, and his warnings are drawn with him. In co-op a train goes for whoever is farthest from him, so that player could be hit without a warning. Now it is always drawn.
- Two things aren't only looks. He is taller, and what can be hit of him with him: 160 px, not 138 (as wide as before). And the ring's train can hurt you only once it is out of its gate; it used to be there at once, off your screen.
- Tested on a dedicated server without clients: 193,200 moments of his moves (every one has its picture), a whole fight, and every earlier suite again. No error. Colours hold still between his pictures. Not played in game: the drawing in motion, the sounds
  and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-26_boss-cursed-conductor-*` (`tools/sim/update_0_81_0_sim.py`: his fight as the mod's own code played it in the town of a real world; `-before-after.gif` has the old one beside him).

## 0.80.0 (2026-12-26)

- **The Jogger node gives a Magic Conch** (user: "remove the calling conch and replace it with the "magic conch" that terraria already has as the quest reward. There was no need to create a new item that does the same thing"): the Calling Conch, its
  sound and its texts are gone. Whoever had one finds a Magic Conch instead.
  - My call: Terraria's conch takes you to the beach on the other half of the world, and the Junkyard has the left one's place. So in our worlds it goes to the ocean that is left, from wherever you blow it. The Shellphone's conch too.
- **The Salamancer moves smoothly through her last charge** (user: "improve smoothness for the salamancer charging frames for the omega laser (for her movements, the laser is already perfect)"): 82 pictures instead of 12. She sags, heaves
  herself up with her crest, arms and tail coming after, breathes quicker and quicker, draws herself in as time slows, throws her head up as the beam bursts out, and slumps when it is over. Her timing, her hits and the laser are as they were.
- **Orbullom, a new artifact for mages** (user: "add a new artifact mage head armor piece called "Orbullom" it should look like an astral orb (like mysterio helmet, ensure cool effect) and it has a 1% chance to fall from the sky in the place of a
  fallen star. remenber Only one per world since it is an artifact. It should give 8 armor +10% mage damage and makes so every fifth attack restores mana instead of consuming it. I will give its node chain later"): a globe of green glass with
  another sky turning in it, on a violet collar with a gold rim. Four little stars go round it; each cast lights one, and with all four lit the next cast gives you its mana instead of taking it, also when you have none left.
  - It falls in place of one star in a hundred, about one night in three in a small world and one in two in a large one, until somebody has it. It lies under a pillar of green light, and whoever comes to it gets it.
  - My calls: everybody reads whether it fell in the west, the middle or the east. Like a star it is gone at dawn if nobody came, and then another can fall. A weapon that is held down counts each time it takes mana. It completes a mage's set, or one of
    no class, as every artifact armor does.
- **The Rhino Helmet bounces shots** (user: "rhino helm now should give 15% chance to bounce back enemy projectyles (takes only 50% of the damage but the bounced projectyle also does only 50% of its damage to enemies)"): the shot flies back in a gold
  comet at the enemy nearest to the way it came. It hurts you half as much, and hurts them for the other half.
  - My call: only what flies can be bounced, 172 of the 204 enemy projectiles there are. Ground waves, beams, puddles, blasts, explosives and traps go through.
- **Every slam wave, made anew** (user: "improve the design/effects of every wave slam projectyle (trashtr0m, horacio) becouse currently it is bellow average, ensure cool look"): a breaker with a hooked lip that rolls round itself, drawn by one new
  shader. It lifts the real tiles it runs over, carries things round with it, throws sparks, and leaves light in the ground's cracks. It lies on steps and drops as water would, and falls to pieces against a wall.
  - **Trash-Tr0m's** is the ground itself, with scrap, cogs and tyres in it and embers burning in its cracks. **Horacio's** is fel fire, as high as his slam deserves, with stones and bones in it and souls leaving it.
  - My call: the Salamancer's landing and your own Scrapmancer sent out waves of the same old kind, so they have new ones too: sludge and slabs of floor; and scrap over violet light.
  - What hits, how hard, how fast and how far is as it was.
- **Found, not changed:** enemy projectiles hit harder than the numbers written for them. The game multiplies their damage by the difficulty once more than our numbers allow for, so what is written as 100 takes 50 in Classic (as meant), 200 in Expert
  (not 100) and 450 in Master (not 150), before armor. Measured on five of ours and one of the game's. Touching an enemy and being grabbed do what is written. Everything was played with it, so whether to change it is the user's to say.
- Tested on a dedicated server without clients: 8,000 shots at the helmet and what it lets through; the mana of every fifth cast, with full and empty mana; 40,000 stars, the fall, the finding, the dawn; each wave over steps, drops, walls and pits; the
  conch from six places of a world; every earlier suite again. No error. Not played in game: the drawing in motion, the sounds and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-26_*` (`tools/sim/update_0_80_0_sim.py`; `boss-salamancer-charge-movement.gif` shows her beside how she was). Every older one that showed an old wave or her old charge is drawn again, and those of the Calling Conch are gone.

## 0.79.0 (2026-12-26)

- **Time slows before the omega laser** (user: "add a brief slom mo before the omega laser comes out"): the last 0.3 s of the Salamancer's charge take 0.8 s, down to a fifth of the speed. The sun over her mouth shrinks to a point, the music
  sinks away, and time is at full speed again as the beam bursts open. My call: she can still be killed in that moment, and that still stops it.
- **Grabs hold in slow motion** (user: "fix the slow motion grab bug"): in a slow motion an enemy moves once in five ticks, and the game asked whether a boss had moved in the last two. So it kept forgetting that somebody was held: they
  fell out, were caught again, and fell out again. Now it asks whether the boss is alive and has them. Counted in a slow motion that never ends: Trash-Tr0m lost whom it had in 206 of 268 ticks, Horacio in 59 of 182, the rouba-brisa in 122
  of 394; now in 2 (the catch itself), 0 and 0.
  - The same question ("is a boss here?") was asked in twelve places, so in slow motion natural enemies could also spawn into a boss fight, and a boss' haze and closed arena came and went. All of them are changed (`Core/Templates/Sighting`).
- **The Salamancer's lunge can be a leap** (user: "make so salamancer lunge grab can be made higher like a jump to catch players on plataforms"): when whoever she is after is higher than her jaws reach from the floor, she sits down for half a
  second while dots run up the way she will go and two rows of teeth close on the spot. Then she springs, as high as 510 px (every catwalk of the hall, and somebody flying between them), catches them in the air, comes down with them, shakes them
  and throws them into the sludge: 225, as from the floor.
  - My calls: she aims at where they will be, so somebody who changes their mind as she springs is not caught; until she has somebody she can be hurt; a miss drops her heavily and leaves her open for almost a second.
- **The Blob, a rare mini boss of the Ancient Disposal Facility** (user: "add a new rare mini boss enemy that can spawn on this area called "Blob" a caustic slime creature that traps the player inside him on contact (grab attack) dealing
  continuous damage, the player can still attack and damage him from the inside but he takes reduced damage from the trapped player. blob should be able to teleport sometimes (quickly melting and reconstructing predicting player movement)"):
  caustic gel with what it ate still in it: a keeper's bones, a drum, and a coal that burns where the heart was.
  - **Who touches it is in it.** They hang in the gel for up to 4 seconds and lose 180 in all, armor or not. They can't walk, hook or teleport out, but whatever is in their hands works, and so do their potions. What they do to it from inside counts
    half; what their friends do counts whole; 600 damage in all makes it throw them out. Nothing else can hurt them in there, and it can't take them again for 4 seconds.
  - **It melts** into a puddle, runs over in drops, and draws itself together where you will be if you go on as you go. Turn round and you are clear. It does so about every ten seconds, and whenever it can't get at you.
  - It also creeps and leaps; where it comes down, drops of Corrosive Stain fly up. A leap can be run under.
  - 12,000 life, 24 defense, 120 by touch in Expert. One at a time, about one spawn in 46 in the facility's rooms, after Plantera, never in the containment hall. It drops Ectoplasm, Chlorophyte Ore, Gel, about 6 gold and now and then a Life Fruit; the
    first one killed in a world gives a knowledge point.
  - My calls: every number, the look, the loot. Your words go over the rule for grab attacks here: it is not invincible while it has somebody.
- **Calling Conch, what the Jogger node gives now** (user: "the jogger node should now reward a "calling conch" a usable item that teleports the player to the beach of the ocean biome (like the mirror teleports to the spawn, infinite uses) instead
  of the previous reward"): it takes the Magic Mirror's time and works as often as you like. The +5% movement speed is gone.
  - My calls: it is always the ocean on the right, because the Junkyard has the left coast (in a world from before the Junkyard, the left one if the right has no beach); it sets you down a few steps up the sand; it is refused wherever the mirror
    is; characters who already have the node get theirs too, and with full bags it waits for a free slot.
- Tested on a dedicated server without clients: every grab in a slow motion, on the build before and on this one; the leap at somebody on every catwalk, in the air, walking, flying past and changing their mind; the Blob's hunt, its foresight against
  every way of moving, the hold with and without armor, every way out of it, its death with somebody inside; the conch's beach and its gift; and every earlier suite again. No error. Not played in game: the drawing in motion, the sounds and a real
  session of two players are not tested.
- Proofs: `docs/media/2026-12-26_*` (`tools/sim/update_0_79_0_sim.py`). The two of the last charge are drawn again with the slow motion, and her frame sheet has the leap.

## 0.78.0 (2026-12-26)

- **Salamancer's last charge at 5% of her life** (user: "make so she uses at 5% max health instead"): she has her armor and takes the damage she always takes; the 1.5x is gone. One player needs about 413 damage a
  second past her armor to stop her.
- **The last charge, made anew** (user: "compare it with "XG-07 Mars" boss from the "wrath of the gods" mod and update it to reach similar levels of quality"): his beam's source was read and one frame of it rendered beside ours.
  What makes it: sheer size, a base that blazes, white-hot rims round a dark heart so that what races through it shows, and light that falls off it far over the scene. Ours is written from nothing on those ideas:
  - **The beam** is 250 px wide (180 before), a turning cylinder of plasma with a near and a far side round a white-hot thread. Threads of light race up it at several speeds, flames tear off its rims, rings of electrons climb round
    it, bolts leap out of it. First a hair of light goes up; then the beam bursts open along it, and at the end closes to that hair again. It burns through the ceiling, which drips and sheds burning rubble. It lasts 2.6 s (2.2).
  - **The sun over her mouth** boils, throws flames and rays, and has three electrons going round behind it and before it; bolts strike into it from the walls, the floor and the ceiling, more and more of them.
  - **The air bends**: drawn in towards the sun, then a wall of bent light runs out along the hall, and heat shimmers beside the beam (Color or White lighting, as every screen effect of the game). Reduce Flashing halves it.
- **Irradiated Scales, a new artifact accessory** (user: "salamancer drop should be a new artifact accessory called "Irradiated Scales" that gives her back scales ... that slowly light up while in combat and when fully activated gives the
  player +10% damage, crit, movespeed and damage resistance for 15 seconds. it should take 10 seconds to fully light up and after the buff ends it should take 2 seconds before starting to charge again"): dropped the first time she dies in
  a world. Five jagged scales down your back, cold slate until they light one by one from the hips up; burning, they stand on end, glow and shed sparks, and in the last second and a half they gutter.
  - My calls: in combat means a hit dealt or taken in the last 5 seconds (a target dummy counts, so you can try them on); out of combat they go out as slowly as they lit; taking them off ends the buff.
  - Its record is in the Artifacts tab, waiting for its node chain.
- **The Fundamental Stones hold a poem** (user: "they should not need an item to activate. they should only need their guardian defeated and they activate when interacted with. create a Ghedalari poem about tragedy each stone should
  now give a part of the poem (in runes), to complete it the player has to activate all 5 stones in order (if it activates all 5 but in the wrong order they just deactivate again)"):
  - Any stone whose guardian is dead wakes at a touch and stays awake; nothing says whether it was its turn. When the fifth wakes they hold for a moment: in the poem's order they stay awake for good, in any other all five fall asleep.
    No more Honeyfin, no more Truffle Worm.
  - The poem, a verse a stone: *The sun. Golden stone. Many Ghedalari, happy. / Many songs to the stone. The stone sleeps no more. / The stone ate the sun. The night ate the joy. / Many tears, and then a lake. The lake ate the
    Ghedalari. / Many sleep in the lake. One does not sleep. One song.* The order is in the meaning, or in the Last Ghedalari's mouth.
  - Three new words, each with its rune and its picture: song, tear and night.
  - **The Last Ghedalari recites it whole** in one of his lines (user: "should recite the full poem in one of his dialogs"). Two of his old lines are gone: one asked for the fish, the other gave the order away.
  - **He explains his words** (user: "Make so on some of his baloon interaction with other npcs he compares a rune with its corresponding human meaning"): about half of his balloons to other townsfolk show a rune, a sign for "is" and
    its picture. My call: whoever sees one to the end has learned the word: it is written in the chat once, and from then on its picture shows under the rune on the stones and in his lines when pointed at.
  - A stone always shows its runes now; the pictures come under them (a researched sigil used to put them in the runes' place, and then they couldn't be matched with what he recites).
  - **The tar pit's stone is gone** (user: "Remove the stone on the botton of the tar pit, i will build another place for it on the future"), from new worlds and from old ones the next time they load. Until it and the cross's stone have
    their places, three of the five can be woken and the poem can't be completed; the first stone a player can touch for "Who is he?" is Westworld's.
- `tools/fx-bench`: renders the mod's shaders through the game's own graphics library, for looking at them and for proofs.
- Tested on a dedicated server without clients: all 120 orders of the stones (one right), saving in the middle, a world from before, a client's touch, 4,000 of his balloons, the scales' whole cycle and what they give, their drop, the last charge
  from 5%, four new worlds, and every earlier suite again. No error. Not played in game: the drawing in motion, the sounds and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-26_*` (`tools/sim/update_0_78_0_sim.py`; the beam and the sun in them are the mod's own shaders). Those that showed the old charge and the grotto's old inscription are deleted.

## 0.77.0 (2026-12-25)

- **The floating head has nothing behind it any more** (user: "remove the green effect from the back of the floating head it is feeling disruptive"): the green fire, the specks and the light that
  came with them are gone; a torn collar and a stump of spine are left.
- **Rouba-brisa on walls and ceilings** (user: "Make so the rouba-brisa can walk on the ceiling and background walls"): it goes up any background wall, seen from its back and drawn for sixteen ways of
  looking, and along the ceiling upside down. My call: three hunts in four it does so on purpose, to a spot over its target, and leaps from there. Where the wall ends, it falls.
  - Its life was 330, not the 300 written for it (the game gives small Hardmode enemies a tenth more); it is 300 now.
- **Salamancer: a new fight** (the user's list):
  - **Tail** (user: "she should shoot a fan burst off 6 projectyle with player sized gaps beetween then, instead of the current heavy gravity projectyle burst"): six burning shards, straight, 90 each. Their
    six ways are drawn just before. There is room for a player between any two from 14 tiles off, more beyond. The lowest runs along the floor or passes over your head: look which.
  - **Dive** (user: "remove the default slam ... use this dive into pool only when she is targeting a far away player"): only when her target is 34 tiles away or more and on the other side of the hall's
    middle. Into the near pool, out of the far one, onto where they stand. The plain leap is gone.
  - **Bite** (user: "remove the triple spit and replace with a lunge bite grab attack (bites, quickly shakes then throw into a pool)"): she draws back, a line on the floor shows how far she will come,
    and lunges low, level or up, at wherever her target is. Whoever is in the way hangs in her jaws, is shaken, and flies into the nearer pool. 225 (1.5 times her slam, as every grab of ours), and she can't
    be hurt from the catch to the throw. If she misses she needs a moment: hit her.
  - **Bubble** (user: "She should burp a big radioactive bubble that floats randomly and bursts sending projectyles arround after 4 seconds, it can be bursted early with damage (still sends projectyles)"): 500
    life, 12 lights. At most two at once.
  - **Her back plates** (user: "the scale plates on her back should light up one at a time every second, once all light up she gains 5% of her max health as shield and perform one of the two attacks"): fourteen
    of them, lit from the tail up, in every pose; one every 0.6 s under half her life. Full, she has a shield of 3,300, which her health bar shows, and then her laser or her shout, which use the
    plates up. My calls: at most two shields' worth at once; the same attack twice in a row only one time in four.
  - **Shout** (user: "she should send 4 hard to dodge bullet hell patterns while shouting"): closed rings with one wandering gap, spirals that turn against each other, fans aimed at each player in turn, and wreaths that
    hang in the air and then all leave at once; a new order every time. Tuned with a solver: whoever stands still is hit about six times, a good dodger once or twice, and there is a way
    through from nine places in ten.
  - **Last charge** (user: "reaching 10% health left she should start to charge a devastating concentrated atomic laser for 8 seconds if not killed she should let out the laser upwards killing intantly any players on the
    fight (ensure a very cool effect for this attack)"): everything in her goes dark at once; then plate by plate it comes back, a small sun grows over her open mouth out of light torn from the whole
    hall, the floor splits, a counter ticks faster and faster, all of it falls in to a point, and a pillar of light goes up through the ceiling. Whoever is in the hall dies; whoever is upstairs doesn't.
    - My call: while she charges she has no armor and takes half again as much damage. A tenth of her life in 8 seconds would need about 825 damage a second otherwise, twice what one
      player of that tier does; now it is about 480.
    - If somebody is left or comes back, she fights on for 10 seconds and then charges again.
  - Her faster half begins at 50% (55% before), with the plates.
  - In a slow motion the hall lost sight of her two ticks in five: whoever she held would have fallen out of her jaws, and the hall's way out was open for as long. It keeps track of her now.
- Tested on a dedicated server without clients: each of these by itself (every plate's tick, the shield's sums, what she chooses at which distance, the gaps of the fan in pixels, bites at three heights and one
  in slow motion from the catch to the splash, twelve more to count the blows (one each), the bubble left alone and shot, who the last charge kills), a whole fight, and every earlier suite again. No error. Not played in game: the drawing in motion, the sounds and a real session of
  two players are not tested.
- Proofs: `docs/media/2026-12-25_boss-salamancer-*.gif|png` and `2026-12-25_facility-*.gif|png`, drawn from what the test server recorded (`tools/sim/update_0_77_0_sim.py`, `update_0_75_0_sim.py`); those that showed
  what is gone are deleted.

## 0.76.0 (2026-12-25)

- **Salamancer, redesigned** (user: "improve the design of salamancer she should be a bit bigger and more threatening (make her pink colars green instead so it matches)"):
  - Drawn again from nothing, a quarter taller and a third longer: her body is 198 px high (158 before), 248 with her mane. Hunched, all shoulders and thighs, her head low before her under a heavy
    brow, a slit eye that burns in its shade, fangs that don't fit in her mouth. Her black scales have split over the light inside her; bigger, torn plates down her back.
  - **No pink left**: her gills are a mane of green fronds with their ends alight, and her mouth is green inside. What sleeps in the vessel, her map icon and the bestiary show the new one.
- **Her movements have weight** (user: "Polish some of her animations to feel impactfull (she should walk slower so it feels heavy)"):
  - She walks at 1.2 px a tick, 2 past the meltdown (it was 2.2 and 3), foot by foot in 16 frames: she drops onto a foot, stands on it, heaves herself over; the foot stays where it came down,
    with dust, a thud and a shake.
  - Her tail is wound up, held, and round in six ticks on a sheet of light; a leap leaves dust where she kicks off and the floor cracked and glowing where she lands; her roar pushes the air
    before it; her eye leaves a line in the dark. After a leap and after her breath she needs longer to recover.
- **The mega laser** (user: "add a brief slow motion before firing the mega laser (it also should deal 400 damage)"): it deals **400**, and is nearly twice as thick. As she draws the last of her
  breath time slows for everyone in the hall for 0.8 s and the hall goes dark round her; then it goes off with a flash and throws her back.
  - Because of what it deals, it warns better: a line runs once along the whole way it will sweep, then stands where it begins, and it shows across the whole hall
    whatever your window's size. On the floor within 19 tiles before her, or behind her, the beam never comes.
  - 400 is the Expert number, as always: 200 in Classic and **600 in Master, which kills nearly anyone at once**.
- **Electrified platforms** (user: "make so the plataforms on the arena eletrocute at random, one plataform every 5 seconds, dealing heavy damage and stun to player on it (ensure cool effect)"):
  - Every 5 seconds of her fight the current runs into one of the hall's platforms, any of them. Two sparks run in from its ends for 1.25 s; when they meet it is live for half a second:
    lightning leaps along it, and whoever is on it takes **200** and is **stunned for 1.25 s**, their bones showing in the first flashes. Nobody under it or on the floor is hurt.
  - My calls: those numbers; the platforms players put up count too, a long one in pieces of 20 tiles, or they would be the way round it; blue-white, so nobody takes it for hers.
    Reduce Flashing keeps the arcs and drops the flicker.
- **Irradiated Zombie, redrawn** (user: "irradiated zombies should look like deafult terraria zombies but with a hazmat suit"): vanilla's zombie's size, stance and shuffle, in a torn yellow hazmat suit with a
  hood, a visor without its glass and a filter at the chin. Its box is the default zombie's too. Its flying head wears the hood.
- **Rouba-brisa, redrawn** (user: "the face hugger alien should be smaller so it propperly fits in player face and look more like a head crafb from half life 2"): a plump, pale thing on four claws, two thirds of
  its old size. On a head it is a cap pulled down over the eyes, its claws round jaw and nape; its box there is what is drawn, 26 x 26 px.
- Tested on a dedicated server without clients: every part of the facility again, 98 seconds of her fight, 4,000 picks of a platform, who the current reaches, the stun; and every earlier suite again. No error. Not played in game: the
  drawing in motion, the sounds and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-25_boss-salamancer-*.gif|png` and `2026-12-25_facility-*.gif|png`, drawn from what the test server recorded (`tools/sim/update_0_75_0_sim.py`); those of 0.75.0 that showed the old
  designs are gone. The old drawings' sources are kept in `art/disposalfacility/previous/`.

## 0.75.0 (2026-12-25)

- **One Grotto-Garden in every world, never two** (user: "make sure that one grotto garden allways generate on the world and verify security measures for generation conflict.
  Only one garden grotto per world"):
  - The search no longer gives up. It goes on in four stages that ask less and less of the ground (mostly mud beside a big cave; then a smaller one; then any natural
    jungle ground; then any natural ground), and a world without a garden is tried again each time it is loaded. A world that has one never gets a second.
  - **Every structure of ours now asks the others before it builds** (`StructureRegistry`): Coghaven, the Junkyard and its tar pool, Westworld, the Fundamental Ruins, the
    Hidden Grotto, the Grotto-Garden, the umbuzeiro, the amber and the new facility, in new worlds and in older ones. An overlap would be written in the log.
  - Found on the way: **a third of small worlds had no Hidden Grotto**, because seaweed, a sand bar or a crossing cave was taken for an obstacle. Every world gets it now, older
    ones when they are loaded. And in one world of twenty the garden's tunnel met its cave one tile too low for a player: the search now follows a player's body through it.
- **The Ancient Disposal Facility** (user: "a new area/dungeon that can generate at the ice underground biome called "Ancient disposal facility" (only one per world) a abandoned
  nuclear waste repository ... Ensure cool level design for the whole area"): 152 x 106 tiles, in the ice under every world, mirrored in half of them. A portal and a low airlock, a
  control room two floors high, a lift shaft with landings, a store, a laboratory of specimen tanks (one broken from inside), a gallery of waste casks, a cooling basin, a flooded
  drain, and under its hatch the containment hall with a great vessel, something asleep in it. Older worlds get one too, in natural ground only, never through what somebody built.
  - **Toxic sludge** (user: "a faint green glow with some radioactive particle cool effects"): it glows, veins of light drift through it, bubbles and specks rise off it, and now and
    then an atom. It gives **Corrosive Stain** as you set it: 5 damage every 0.5 s, 80% less armor, 5 s after you leave it.
  - **Plantera's vines** close the way in until she is dead (user: "protective vines barrier (cool effect anbd knockback like our other barrier for the fundamental ruins)"): they
    throw you back and lash after you; when she dies the chat says so, and they wither and fall. **No way round** (user: "ensure breaking blocks security"): no pickaxe, hammer,
    explosive, block swap or actuator opens it, no rod or potion lands inside, and whoever is in there all the same is set down outside.
  - The actuators were a real gap, and not only here: the top row of every unbreakable floor of ours (the ruins' arena, the Jade Vault, the tar pit) could be switched off with a wire.
    Closed everywhere (`ActuatorGuard`).
  - Six lockers with chlorophyte or ectoplasm, potions and gold; the best one lies on the bottom of the cooling basin, under the sludge.
- **Rouba-brisa** (user: "a face hugger like small creature that try to jump at the player and controlls the player for 8 seconds if it gets in contact"): it gathers itself, its sac
  brightening, and leaps. On a face it runs its victim at the nearest other player with their own weapon out; the two can hurt each other whatever their PvP switches and teams say, and
  nobody's switch changes. Its box on the face is what is drawn of it, 22 x 24 px: a shot there hits it and not the player under it. A friend who kills it frees them at once. My
  calls: its victim can't hit it themselves; with nobody else about it runs them at the nearest enemy; nobody can be taken again for 10 s.
- **Irradiated Zombie** (user: "a faster zombie that on death summons its flying zombie head that spits corrosive projectiles"): it runs at 5.2 px a tick (armored bones do about
  3). Its head tears loose on a tail of green fire, keeps its distance and spits sludge that stains. Banners for both enemies.
- **Salamancer, the Failed Experiment** (user: "a godzilla inspired irradiated salamander"): 66,000 life in Expert (Golem +10%). The hall's lever lets it out, as often as you like.
  - It sweeps its tail, spits sludge that lies where it falls, leaps onto a marked place with waves along the floor and concrete from the ceiling, and breathes: its plates light one
    after another from the tail up, then a beam sweeps the hall. Past 55% of its life its plates never go out: it is faster, dives into one basin and bursts out of the other, and
    throws off rings of light with a gap to stand in.
  - **Irradiated** on everyone in the fight, as you set it: 20% slower, 20% less flight time, every heal halved. The hall holds whoever is in it until it or they are dead.
  - It breaks its vessel to come out, and it dies with one last breath at the ceiling before it runs away to sludge. Its bag (one a player, Expert and Master) holds chlorophyte,
    ectoplasm, the facility's blocks and coins. **It has no special prize yet**: that is yours to choose.
- Every number is in `docs/balance` (`bosses.csv`, `npcs.csv`, `hazards.csv`) against the Golem and the Dungeon's armored bones; all of them but the ones quoted here are my calls.
- Tested on a dedicated server without clients: 20 new worlds of all sizes (12 of them made again after the last fix) and three older ones, each looked over cell by cell; every way of breaking in; the sludge, both enemies, the
  hold with two players, every attack of the boss, its death and its leaving; every earlier suite again. No error. Not played in game: the drawing in motion, the sounds and a real
  session of two players are not tested.
- Proofs: `docs/media/2026-12-25_facility-*.png|gif` (the whole place, the vines, the sludge, both enemies) and `2026-12-25_boss-salamancer-*.gif|png`, drawn from what the test server
  recorded (`tools/sim/update_0_75_0_sim.py`).

## 0.74.0 (2026-12-24)

- **The Magical Snail, redesigned** (user: "rework/redesign the magical snail as it is bellow average in quality, it should look more mystical and cooler with a bigger
  shell instead of stupid"):
  - Drawn again from nothing. The ball eyes, the grin and the small shell are gone. Now an old spirit under a **great spiral shell** of indigo stone, half of the
    whole animal: fluted round its rim, its seam and the runes on it inlaid with glowing gold, a light at its heart, flecks like stars deep in the stone, moss
    and strands of the grotto's glowing vine hanging off its back. A crest of red crystals grows out of it and lights the stone around it.
  - Under it a dark, slender body with lights along its flank, a swan's neck, long whiskers, a golden mark on its brow, and **a lamp on each stalk** where a snail has
    eyes. Shards of crystal circle its crest. It stands 126 px tall with its crystals, about 80 to the top of its head (a player is 42).
  - It moves: a slow breath, its lamps and whiskers adrift, light running along its body. It no longer munches: a flower hangs in the air before it, comes apart, and
    its light streams into the heart of the shell. Full at last, every crystal blazes. Its words, and the quest's icon, were redone to match.
- **Tear up its garden and the quest fails for good** (user: "if more than 30% of the garden grotto is destroied the snail gets pissed and puffs with magic making the
  quest failed forever"):
  - The world remembers how the garden was made and counts what is gone. **Past 30% of its blocks, or 30% of its walls, whichever is worse**, the snail's lights burn
    orange, it rears up shaking, and it vanishes in a burst of magic. It never comes back, even if the garden is mended, and the quest can't be finished in that
    world: the log shows it with a red cross.
  - My calls: at 15% everyone gets a warning and its lamps turn red until the garden is mended; cutting plants and vines, picking the herbs and draining the pool never
    count; blocks put back count again; if the quest was already done, the snail still leaves but the quest stays done and the fruit stays yours. With the
    snail gone, enemies can spawn in the garden again. Four ordinary bombs were enough in the test.
  - A garden made by 0.73.0 is counted from how it stands the first time this version loads the world.
- For later content: a quest node can now fail (`ResearchNode.Failed`); `Assets/Effects/SoftHalo.png` is a soft banded light for any colour; `GrottoGardenSystem.Survey` and
  `Measure` show how to count what is left of a structure.
- Tested on a dedicated server without clients, in an older world and two new ones: 10%, 16%, 30% and 32% of the blocks and of the walls gone, every plant cut, the garden
  mended before and after; the rage, the burst, no snail afterwards, flowers brought to nobody given back; after a finished quest; saved, loaded, and a 0.73.0 save;
  real bombs. Every earlier suite again. No error. Not played in game: the drawing in motion, the sounds and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-24_grotto-garden-snail-rage.gif` (a garden blown up by real bombs on the test server), `2026-12-24_grotto-garden-magical-snail.gif`, `-frames.png`
  (before and now), `2026-12-24_grotto-garden.png` (`tools/sim/update_0_74_0_sim.py`); the three of 0.73.0 that showed the old snail are gone.

## 0.73.0 (2026-12-24)

- **Dragonete Miúdo, redesigned and reworked** (user: "rework/redesign the "dragonete miudo" enemy as it is bellow average quality"):
  - Drawn again from nothing. The old one was a red ball under two leaves with its head hanging in the air beside it. Now a baby dragon with a neck: a big
    horned head with a golden eye, a belly plated in gold, bat's wings with veins and edges that glow like coals, claws, a spined tail that ends in a spade.
    24 frames, 21 before, and bigger: its hitbox is 46 x 52 px, 44 x 40 before.
  - Still your baby dragon that spits fire from afar and comes flying in to bite when it misses. It spits **three bolts a breath** instead of one, each at
    where you stand at that moment; you see the fire climb from its belly to its throat first. **Only if all three miss** does it rear up with a cry, climb,
    and dive, leaving its glow behind; a dive that goes past you gets one more try.
  - The same: 200 life, 12 defense, 60 by touch, 84 a bite, 56 a bolt (a volley can hurt you once: a hit's own immunity outlasts it), its odds and coins. My
    calls: the volley, the second try. New fire bolt, gores and banner.
- **"Gluttonous Snail"**, a pre-Hardmode secret quest ("Caracol Guloso" in Portuguese) (user: "add a new pre hardmode secret quest called "Gluttonous Snail" that is
  unlocked after a player finds and talks with the Magical Snail (with cristals on his back) on a new underground jungle small area of our mod called
  "Grotto-Garden""):
  - **The Grotto-Garden** ("kind like an undergound jungle small oasis grotto ... 40% smaller than a bee hive for reference"): one in every world, somewhere in the
    underground jungle. About 37 x 33 tiles with its walls; the 51 bee hives I measured in six worlds average 54 x 55. A mound for the snail, a pool with
    lilies and bamboo under a small waterfall, a planter box for each of the seven herbs, jungle and flower walls, vines, and a way in from the caves. All
    vanilla's blocks and plants, but for one new thing: **glowing vines** that light it. Its name shows as you walk in, and no enemy spawns while you are inside.
  - **A world you already have gets its garden** the first time it loads, only in natural ground: never through a player's blocks or walls, a chest, a hive or
    the temple.
  - **The Magical Snail** ("2x player size"): 84 px of height to your 42. A teal snail with a mossy spiral shell split open by glowing red crystals. Its eyes follow
    you. Nothing can hurt it, move it or take the ground from under it. Your picture gave the idea; the animal is our own, not a copy of that art.
  - **The quest**: talking to it unlocks the quest for the whole world. It wants 20 each of Daybloom, Moonglow, Blinkroot, Deathweed, Waterleaf, Fireblossom and
    Shiverthorn. Bring them all at once or a few at a time, from any player: "Give flowers" takes what it still needs from your bags, and its window
    and the quest log show the count (my call).
- **Eternal Fruit** ("Fruta Eterna"), an artifact, the quest's reward, one per world (user: "a food that gives well fed buff but is not consumed when eaten (having a 10 minute
  cooldown instead, thats why its eternal)"): Well Fed for 10 minutes (my number: as long as its cooldown), never used up. Quick Buff eats it too. The
  cooldown is saved with your character. No node chain: that is yours to give.
- Fixed: the **Rhino Helmet's record** was missing from the quest log's artifacts tab since 0.70.0 (its text was written, its entry never added).
- For later content: `Content/Secrets/GrottoGarden` is a whole small area to copy (a plan checked before a tile changes, an older world's one try, an NPC that
  is always there and talks); `tools/sim/region.py` draws a real generated world, lit; `tools/server-test --only garden|dragon`, `--seed`, `--size`.
- Tested on a dedicated server without clients: gardens in small worlds of four seeds, a medium and a large world, and in an older world, plus twelve more built
  in each (every one open to the caves, with a whole mound; about a tenth of a second at most in most worlds); the snail struck, removed and doubled; the quest from afar and beside it, too many flowers,
  saving, loading and sending it, its reward given once; the fruit eaten, refused while it grows back, and eaten again; the Dragonete against a player who stands
  and players who run. Every earlier suite again. No error. Not played in game: the drawing in motion, the sounds, the waterfall, the chat window and a real session
  of two players are not tested.
- Proofs: `docs/media/2026-12-24_underworld-dragonete-miudo.gif` and `-frames.png` (before and now) (`tools/sim/update_0_73_0_sim.py`); the garden's, the snail's and the
  fruit's were made again in 0.74.0.

## 0.72.1 (2026-12-24)

- **The Mechanical Bull, redesigned and reworked** (user: "rework/redesign the mechanical bull enemy as it is bellow average in quality"):
  - Drawn again from nothing: an iron longhorn, all of it in the shoulders. Its hump is a riveted copper boiler with a furnace door burning in the side and
    two smokestacks; a worn saddle over a crimson blanket, ivory horns in gilt sockets, a ring through the nose. 40 frames, 19 before, and bigger: its
    hitbox is 76 x 46 px, 56 x 40 before.
  - **Up to three charges in a row**: one that misses ends in a skid, and it rears up, wheels round (0.6 seconds: the next warning) and comes back. After the
    third it stands blown for 1.7 seconds and can't hurt you: that is when to hit it. A wall still stuns it.
  - It needs room to run: too close to you, it turns its rump and trots off first. **Stay behind it and it bucks**: half a second's warning, then both hind
    legs, 70 damage, up and away.
  - Its horns hurt as far as they are drawn. Its banner shows the new head.
  - The same: 450 life, 18 defense, 50 by touch, 100 and double knockback by a charge, its speeds, where it appears, its Red Cloth. My calls: everything new
    above.
- **Mechromancer** (user: "mechromancer design is great but the full face should not appear only appearing the light of his eyes and mouth on the shadow of its
  hood, also remove the horns and make so the zombies that he spawn are blood zombies bronze tier and he should spawn 4 instead of 2"):
  - No skull, no horns: a deep peaked hood with a gilt hem, and in the dark of it only two eyes and a jagged grin of soul fire. The grin opens as it chants, the
    eyes flare as it casts.
  - Every summon opens four graves, two each side of you, and a bronze elite Blood Zombie climbs out of each: 205 life in a Hardmode Expert world (164 for the
    night's own), 25% more damage and two random elite powers.
  - My calls: up to 8 at a time (4 before), and it summons only when there is room for four. As before they leave nothing and fall with their master; an elite's
    blast or split at its death still comes, and the halves serve it too.
- For later content: `MechromancerGraveSource` shows how to spawn someone's own elite of a set rank; `EliteEffectsNPC.DeathPowers` runs an elite's last act for a
  body whose loot is refused; `tools/server-test --only bull`.
- Tested on a dedicated server without clients: the bull against a player who stands, one who jumps (24 charges, three in a row, none caught them) and one who
  follows its rump, and against walls; the Mechromancer's summons (four at once every time, all bronze), 240 of its dead killed; the grab attacks, the Cog-Hog,
  the parry, Bezorro's fight, the whole Rat Fever. No error. Not played in game: the drawing in motion, the sounds, the feel and a real session of two players
  are not tested.
- Proofs: `docs/media/2026-12-24_westworld-mechanical-bull.gif` and `-frames.png` (before and now) (`tools/sim/update_0_72_1_sim.py`); made again:
  `2026-12-24_bloodmoon-mechromancer.gif` and `-frames.png`.

## 0.72.0 (2026-12-24)

- **Cog-Hog**, a new enemy of the Hallow ("Javali-Engrenagem" in Portuguese) (user: "add a new enemy to the hallow biome called "Cog-Hog" a player sized
  mechanical hog that rams at the player. as it is a creation of the cog cult it should drop 1-2 enchanted cogs 50% of the time. same rarity as unicorn"):
  - The cult's indigo lacquer, a gilt mask with tusks, and a giant Enchanted Cog for a razorback. It trots off to take a run-up, paws the ground for 0.6
    seconds while the cog spins up, then rams in a straight line. It hops over 2 or 3 tiles; a taller wall leaves it dazed for 1.3 seconds.
  - My numbers, beside the Unicorn's: 800 life and 30 defense (the same), 84 damage by touch, 136 by a ram, which also tosses you up. In the test it caught
    a player who stood still every time (18 of 18) and one who jumped once in 15.
  - It appears where and when Unicorns do, at their exact odds, and leaves 1 or 2 Enchanted Cogs half the time. It has a banner.
- **The Mechromancer, redesigned and reworked** (user: "redesign/rework the mechromancer so it looks cooler and better quality"):
  - Drawn again from nothing: a gaunt machine in a torn violet robe, seen from the side, ram's horns, a brass skull whose jaw drops when it chants, a
    furnace of soul fire behind its ribs, long brass claws. 30 frames, 18 before. A broken gear turns behind its head like a halo, soul fire burning where
    its teeth are missing. New floating eyes, fire cogs and graves; its sparks are the fire's own mint green, not lime.
  - **A new spell (my idea): it throws the halo.** One claw points at you, the other winds the halo up over its shoulder; it screams, and a third of a
    second later the halo flies to where you were: 90 damage, 24 tiles out, a short stop, and back to its shoulders, so step aside twice. A weapon skill that
    cuts projectiles breaks it, and it goes 8 seconds without one.
  - Its graves burn open, a dead hand comes through, and they stay open while the zombies climb out.
  - **Its life was wrong**: 3,000 in Expert instead of the 6,000 written for it, since it stopped hurting by touch in November (Terraria doesn't scale an
    enemy that does no contact damage). It has its 6,000 now.
  - The cogs (70, three a volley), the zombies, its timing, its drops and where it appears are the same.
- **Grab attacks** (user: "attacks like the trashtr0m suck and spit and horacio grab slam should be called "grab attacks" and they render the boss invencible
  during the animation, they should also deal more damage than normal attacks"):
  - From the moment Trash-Tr0m or Horacio has hold of a player to the end of the animation, nothing can hurt the boss; a pale gold sheen shows it. My call:
    the suction and the leap before it can still miss, so the boss can still be hurt then (the suction keeps its 60% less from projectiles).
  - They deal one and a half times the boss's hardest normal hit (my number): Horacio's slam 225 (180 before), Trash-Tr0m's jaws 90 as they close on you
    (new). The landing after the spit hurts less for it: 40 at most, 100 before. Once you are caught there is no dodge and no parry.
- **Rhino Helmet** (user: "the rhino healm looks cooler but it is too big, decrease its size a bit. also lower the armor it gives to 20 and the damage and
  crit buffs to 12%"): about a fifth smaller, the same design. 20 defense, +12% melee damage and critical strike chance (28, 15% and 15% before); its melee
  speed was 12% already.
- **Bezorro's ground dashes** (user: "also fix bezorro slow ground dashes you precisely pointed"): 17 px a tick along the floor, 4 before; the same as in the
  air. A dash that comes down on the floor goes on along it, and he steps up single blocks on the way.
- For later content: `Core/Templates/GrabAttack.cs` and `BossNPC.Grabbing` (a new grab only says when it holds someone and what it strikes with);
  `tools/server-test --only hog`, `mech` and `grabs`.
- Found, not changed: four more enemies have half the life written for them in Expert, for the Mechromancer's reason: the Fungimancer's channelling mushroom
  (1,800 for 3,600), the Crystal Lizard (80 for 160), the Delivery Drone (15 for 30) and the rat thief (40 for 80, but he never dies).
- Tested on a dedicated server without clients: the hog's odds, rams, walls and drop; the Mechromancer's three spells, its halo cut and left without a
  master, dawn; both grabs shot at on every tick, and what they take from the player they hold; Bezorro's fight, the parry, the whole Rat Fever. No error.
  Not played in game: the drawing in motion, the sounds, the feel and a real session of two players are not tested.
- Proofs: `docs/media/2026-12-24_hallow-cog-hog.gif` and `-frames.png`, `2026-12-24_bloodmoon-mechromancer.gif` and `-frames.png` (before and now),
  `2026-12-24_boss-grab-attacks.gif` (`tools/sim/update_0_72_0_sim.py`); made again: `2026-12-24_artifact-rhino-helmet.gif`,
  `2026-12-24_boss-bezorro-z-and-dashes.gif`, `2026-12-22_boss-horacio-cogs.gif`.

## 0.71.0 (2026-12-24)

- **Bezorro is 34% smaller** (user: "bezorro needs to be smaller (at least 32% smaller) so the fight is more balanced for his fast moves"): 110 px
  tall, 166 before. Drawn again at that size, not shrunk: fewer and bigger plates, thicker horns and limbs, the same colours. His hitbox (32 x 76,
  48 x 114 before), slash waves, cuts, shield and haze went down with him. His life, damage, speeds and timing are the same.
- **Rhino Helmet, redesigned** (user, with a picture: "redesign rhino helmet, it should look a bit more cooler"): two horns like blades, the long one
  sweeping forward and up to a needle, its edge catching the light, the short one leaning over it from behind; a pale plate between them; a slanted
  slit of gold light under the brow; silver-edged plates fanning down the neck. Bezorro's colours. Same stats.
- **The armors' walks, drawn again** (user: "update our mod armors walking animations so they match base terraria armor walk animations quality (robes
  should be compared with robes) and dont feel disruptive"): all ten, legs, sleeves and robes. The colours used to be worked out anew in every
  frame, so knees, cuffs and folds jumped about as you walked. Now each leg, knee, boot and cuff is followed from step to step and keeps its colours.
  How much the picture jumps from one step to the next, beside Terraria's own 33 armors, 28 bodies and 21 robes:
  - legs: 5.4 to 12.5 before, 4.4 to 8.2 now (Terraria's middle one 8.1);
  - sleeves: 3.2 to 8.2 before, 0.4 to 0.8 now (Terraria 0.9);
  - robes: 4.5 to 6.6 before, 2.8 to 6.2 now (Terraria 5.8). They keep one width, a fold swings with the leg under it and a raised foot lifts the hem.
  The Scrap and Spare sets' hip cog hangs half under the breastplate instead of over the walking leg.
- **Parry, in place of the steam dash** (user: "make so instead of the steam dash the yeager node should unlock a parry mechanic were the player can set
  a buton to activate a 0.33 seconds parry window that negates the first damage (ends early right when the first attack is negated) with a cool effect
  and very brief slow motion (30 seconds cooldown) the player cannot attack while on the parry window, and a 0.5s invencibility right after a sucessfull
  parry. Ensure coop compatbility"):
  - The key is "Parry" in Settings > Controls, F unless you change it. A gear snaps shut round you, a line of light in it burning down with the window.
  - The first hit does nothing and ends the window there and then: the gear's teeth fly off, time slows for 0.4 seconds, and for 0.5 seconds nothing can
    hurt you. You can attack again at once.
  - While the window is open, what you were using stops and no item can be used.
  - My calls: the 30 seconds count from the press, hit or miss; any hit counts (enemies, shots, traps, falls, lava, other players), burns and poison
    don't; a few attacks that can't be dodged at all still land (Horacio's slam); no parry as a Mechactus, a toad, a jade statue or while frozen.
  - The node keeps its price and its +5 steam. Whoever had the steam dash has the parry.
  - Co-op: the hurt player's game decides, the server checks and passes it on, and every side shows the same gear and slows the same enemies. It works
    against other players too.
- For later content: `art/templates/walkkit.py` (an armor's legs, sleeves and robe painted part by part) and `tools/check_armor_walk.py` (fails an armor
  that jumps more than three in four of Terraria's), `tools/server-test --only parry`.
- Found, not changed: with his feet on a floor, Bezorro's three dashes go about 4 px a tick instead of 17 (he aims down at you and the floor brakes him);
  in the air they go at full speed. The same as before this version. Mending it would make him faster.
- Tested on a dedicated server without clients: the parry's window, ward, recharge, refusals and its packets handed from the owner's game to the server to
  another player's; Bezorro's whole fight and two deaths; the whole Rat Fever. No error. Not played in game: the drawing in motion, the sounds and the
  feel are not tested, nor is a real session of two players.
- Proofs: `docs/media/2026-12-24_mechanist-parry.gif`, `-parry-close.gif`, `2026-12-24_armor-walks.gif`, `2026-12-24_boss-bezorro-frames.png` (both sizes)
  (`tools/sim/update_0_71_0_sim.py`); made again with the new art: Bezorro's seven GIFs, the Rhino Helmet, the Auto-Drinker, the ghost cog, the Tyrant
  Cape's drips. Deleted: the steam dash's of 2026-12-18 and its script, the Cog Cultist armor's two of 2026-12-22.

## 0.70.0 (2026-12-24)

- **Bezorro, drawn again** (user: "improve the design of bezorro since some animations of him are visualy disruptive and below average quality.
  including his death animation"). Still the user's own beetle samurai, part for part and colour for colour, but with joints now: his whole
  body moves, where one stiff picture used to be cut up and pushed about. 123 frames, 49 before:
  - He breathes, his plates and tassels hang and lag behind him, and he walks backwards when he backs away.
  - Every cut is a real draw: hand on the grip, out of the scabbard, up in one sweep, and back into it. The cut's light follows the blade's own
    path instead of hanging in front of him like a scythe.
  - His wing cases swing open before the wings come out.
  - **The death**: struck, he reels, tries to stand, plants his sword and kneels behind it; light breaks through the armor, he comes apart piece
    by piece and burns away on the wind, and his helmet falls to the floor. 3.8 seconds, 38 frames. The last blow also throws him onto firm floor,
    so that he never ends hovering over a dip of his hall.
  - His life, damage and attacks are the same.
- **Rhino Helmet** ("Elmo do Rinoceronte" in Portuguese), a melee artifact (user: "make so defeating bezorro rewards a new melee artifact head
  armor piece called "Rhino Helmet""): his first defeat in a world leaves it behind. 28 defense, +15% melee damage, +15% melee critical strike
  chance, +12% melee speed (my numbers). Its horns stand over the wearer's head. Its node chain is still to come.
- **Artifact armor completes any set** (user: "Artifact armor pieces should complete any full set ... and the class is defined by the class of the
  artifact piece (if the armor isnt already a class specific one ...)"):
  - A set with a helmet for each class gives the artifact's class (Titanium, Hallowed, Chlorophyte, Cobalt...).
  - A set of no class gives its one bonus (wood to platinum, Molten, Frost...).
  - A set that belongs to another class stays incomplete (Spider, Shroomite, Spectre, the Brass and Cog Cultist sets...).
  - The tooltip says so. Other mods' sets work too.
- **Auto-Drinker**, a new accessory (user: "makes so the player automaticaly drinks health potions from his inventory when needed (if theres a
  potion that heals 100 and he is missing 100 health it automaticaly drinks) still respecting potion cooldowns"): 1 in 7 of the Dungeon's locked
  gold chests. It takes the strongest potion that wouldn't be wasted. My calls: it leaves alone what heals under 50 (mushrooms, water); in a world
  you already have, the chests you haven't unlocked yet get it.
- **The crystal lizards, drawn again** (user: "improve the design of the crystal lizards"): a cave gecko with cut crystals growing out of its back,
  as big as it was. 22 frames, 13 before. It rests between its steps now (it used to walk without a stop), breathing, tasting the air, blinking;
  it rears up when it sees you, runs in a real scuttle and digs itself in nose first.
- **Bubonic Plague replaces Rat Fever** (user: "yeah it should replace the old rat fever debuff"): the rats and their king give only the plague.
  The Shitgun's droppings give it to enemies for 3 seconds: the same 24 life a second, and they don't heal meanwhile.
- **Cog Cultist** (user: "buff the cog cultist robes so it gives 15% steam regen instead of 10%. and the ghost cog should heal the player for 5%
  the damage it causes"): both done; the cog's 120 damage gives back 6 life.
- **The flying witch** has 36,000 health (user), 42,000 before.
- For later content: `Content/Artifacts/ArtifactArmor.cs` (`IArtifactArmor`: one line makes an artifact armor piece), `Content/Dungeon/
  DungeonChests.cs` (one line a find), `art/templates/sculpt.py`'s inked mode, `tools/server-test --only` and `--port`.
- Tested on a dedicated server without clients (`tools/server-test`): 549,000 combinations of vanilla armor with and without the helmet, every
  potion at its mark, the ghost cog's heal, 300 rolls of the chests, 225 seconds of Bezorro's fight, two deaths and the drop, the lizard, and the
  whole Rat Fever again. No error. Not played in game: the drawing, the sounds and the feel are not tested.
- Proofs: `docs/media/2026-12-24_boss-bezorro-*` (intro, moves, parry and flurry, Z and dashes, marks, shield, death, and every frame beside the
  old ones), `2026-12-24_underground-crystal-lizard.gif` and `-frames.png`, `2026-12-24_artifact-rhino-helmet.gif`,
  `2026-12-24_dungeon-auto-drinker.gif`, `2026-12-24_armor-cog-cultist-ghost-cog.gif` (`tools/sim/update_0_70_0_sim.py`). Deleted, as they showed
  the old ones: Bezorro's two of 2026-12-17, the lizard's of 2026-12-08 and 2026-12-22, the ghost cog's of 2026-12-22.

## 0.69.0 (2026-12-24)

- **The Rat Fever's rats are smaller** (user: "all rat enemies from the invasion should be a bit smaller (including the boss)"): about
  14% off all four and the Rat King, their hitboxes with them. Same life, damage and moves.
- **The Rat Chariot, drawn again**:
  - The war rat (user: "the chariot war hat walking animation is backwards and also his legs are high and looking more like a horse than a
    rat"): a long low body highest over the hips, a pointed head carried low, short legs, long pink feet, a thick tail under the cart. His
    gallop is new, and a foot on the ground now goes back exactly as fast as the ground does.
  - The gunner (user: "visualy confusing and does not look like a rat"): a cream rat with his face in the open, both ears up, a long snout,
    red eyes and a red headband, well behind a shorter gun. The helmet, the goggles and the flag are gone.
- **The Rat King's run** had the same mistake in its feet and is mended too. He also stood with his boots 4 px off the ground, his tail
  holding him up: his feet are down now.
- **Bubonic Plague**, a new debuff (user: "rats from the rat fever should aply a new debuff called bubonic plague for 5 seconds that reduces
  attack speed by 20% and inhibits healing/regen"): every hit of the four rats and their king gives it, touch or shot. While it lasts nothing
  heals you: no regeneration, no life steal; healing potions can't be drunk and hearts stay on the ground, so neither is wasted. The Nurse
  cures it. The Rat Fever debuff (10 life a second) stays next to it.
- **The king's cheese slice** has 380 health (user), 340 before.
- **Bag of Cogs** (user: "make the bag of cogs a mechanist weapon instead of a mage one"): Mechanist damage, 8 steam a burst in the place of
  15 mana, Mechanist reforges and bonuses. Its 34 damage and its speed stay.
- **Infused Poison**:
  - The Nagas' lasts 10 seconds (user), 6 before: 160 life and 80 mana a bite.
  - "infused poison should heal 50% of the damage it causes instead of 100% (for players, enemies keep the 100%)": a Naga gets back all the life
    its poison takes, the part The Dose Makes the Poison doubles included. No weapon of the players' lays it yet; one that will calls
    `InfusedPoison.Infect(npc, player, ticks)`, and half the life it takes comes back to that player.
- **Jaeger** drops a piece of its armor 1 time in 2 (user: "increase the chance for yeager to drop one piece of armor"), 1 in 4 before.
- For later content: `Core/Combat/HealBlock` (nothing heals a player while something holds it), `art/templates/sculpt.py`'s `scaled` (a
  modelled creature a bit smaller or bigger before it becomes pixels), `tools/check_hitboxes.py` counts a vehicle's parts together.
- **Balance** (`docs/balance/hazards.csv`, `npcs.csv`, `bosses.csv`, `weapons.csv`, `armor.csv`): the Bag of Cogs is weighed against the
  Muramasa now, +30% for as long as the steam lasts and about 20% under it over a long fight.
- Tested on a dedicated server without clients (`tools/server-test`): who gives the plague and for how long, attack speed of five classes,
  refused heals, both ways of the poison, the bag's class and cost, Jaeger's odds, and again every rat, the whole event and the king's fight.
  No error. Not played in game: the drawing, the sounds and the feel are not tested.
- Proofs: `docs/media/2026-12-24_npcs-rat-fever-smaller.png` and `2026-12-24_npcs-war-rat-gallop.gif` (before and after), and every proof of the
  rats and the king rendered again as `2026-12-24_*` (`tools/sim/update_0_69_0_sim.py`); the eleven of 2026-12-23 showed the old ones and are
  gone.

## 0.68.0 (2026-12-23)

- **The Rat King, redesigned** (user: "The rat king should look exact like the thief rat for the first part of the quest but with a
  crown, Redesign it. Also lets change his attacks"). He is the rat thief with a crown now: the same head, tooth, ears, violet cloak
  and tail, at twice the thief's size (one and a half times the player's height), 117 frames.
  - **He never stands still** ("he should be a fast running and jumpy boss, remove his slam and rat wave attacks"): he runs past you,
    skids round, hops, and somersaults over your head. The Royal Leap, the Rat Tide, the reload and the rage are gone.
  - **Burrow** ("keep his tuneling attack but make it faster since he is smaller now"): 2.4 s from the dive to the landing (3.5 before),
    out of reach for 0.8 of them.
  - **Double Barrel** ("quickly aim (0.45 seconds doted line tell, delimited gaps) and fire a burst of 5 projectiles with small bait
    gaps (smaller than player size) and a single bigger gap (just a bit more than a player size, the correct gap to dodge the attack)
    and repeat the attack one more time right after firing the first (different gap pattern)"): five dotted lanes, three gaps of about
    half a player and one of a player and a tile; standing still always gets hit, and the second shot never repeats the first.
  - **Royal Snack** ("throw a cheese slice on the air and wait for it to fall (2 seconds falling time) if the players dont destroy the
    slice before it falls on his mouth he heals for 25% max health, he should gain 50% damage resist during this"): the slice has 340
    health. Only under 80% of his health, and 22 s apart.
  - **Court** ("summon 2 randon bronze elite rat enemies"): any two of the horde's four, only with fewer than two rats about.
  - **Cheese Storm** ("jump and hover in the air channeling (0.65s doted line tell arround him) some sharp cheese slices then firing
    them in a burst arround him (3 possible gaps) then repeat 2 more times (diferent gaps)"): three rings; the next one's gaps are
    never where the last one's were.
  - **Cheese Wheel** ("throw a flying homing cheese well (slower them his other projectiles) that explodes into chese slices when
    destroied or on contact"): 300 health, ten slices.
  - **At half health** ("two silver elite rat chariot should spawn (happens only once, in case he heals)"): he swears, whistles, and
    they drive in from both sides. From then on he runs faster and pauses less.
  - A new intro (he bursts out of the ground head over heels and his crown lands on him after) and a new death (knocked flat, carried
    off by his own little rats; the last one comes back for the crown).
  - 46,500 health in Expert (51,000 before): he is a small, fast target now and can heal.
- **The horde** (user: "Rat fever enemies should be: 1 - rabies ronnie ... 2 - plague rat ... 3 - rat chariot ... Keep the tunneler"):
  - **Rabies Ronnie** ("taking the place of fever rat ... should look like a sewer rat with rabies"): foaming, red-eyed, sewage down its
    back, a tin can stuck on its tail. The Fever Rat's numbers and leap.
  - **Plague Rat** ("in the place of rat doctor, just a name change ... now the gas cloud should also heal other rat enemies"): 36
    health every half second to each hurt rat in the cloud, not to the king.
  - **Rat Chariot** ("taking the place of rat thug ... a carriage with a rat and a gatling gun (low acuracy) being dragged by a big rat
    instead of a horse (it should be the strongest basic enemy of the event, and it does not need to stop to shoot)"): 1,400 health. It
    drives past, swings round and comes back, and the gunner fires all the while, backwards too, up to 11 degrees off.
  - 35 rats and 20 more a player (55 alone, 60 before), so that a horde with chariots in it still leaves time for the king. A softer
    green light over the night: the old one greyed the king's cloak.
  - The old rats' banners turn into the new ones'.
- **The witch's hair** (user: "the witch hair is good but now is comming out oh her neck aswell which feels visualy ugly"): it flows
  from the hat over the back of her head and tapers behind it; her neck is bare. Only her sprite changed.
- The Shitgun stays as it is, one a world; its node chain comes later (user: "i will give his artifact node chain later").
- For later content: `Content/Elites/EliteRankSource` (an NPC spawned with it is an elite of exactly that rank).
- **Balance** (`docs/balance/npcs.csv`, `bosses.csv`, `events.csv`): the king +11% over Skeletron Prime's health; the chariot between
  the Pirate Corsair and the Pirate Captain.
- Tested on a dedicated server without clients (`tools/server-test`): the nightfall roll, every rat, the whole event, each of
  the king's attacks (80 shots of the double barrel, 36 rings of the storm), his fight with two players, his death, the drop, dawn.
  No error. Not played in game: the
  drawing, the sounds and the feel are not tested.
- Proofs: `docs/media/2026-12-23_boss-rat-king-intro.gif`, `-gun-burrow.gif`, `-storm-wheel.gif`, `-snack.gif`, `-half-life.gif`,
  `-death.gif` and `-frames.png`, `2026-12-23_event-rat-fever.gif` and `-frames.png`, `2026-12-23_npcs-rat-chariot.gif`,
  `2026-12-23_npcs-plague-gas.gif` (drawn from that server's recording; rendered again under 2026-12-24 in 0.69.0); the witch's three are
  re-rendered. `2026-12-23_boss-rat-king-attacks.gif` and `-rage.gif` showed the old king and are gone.

## 0.67.0 (2026-12-23)

- **"The King"**, the last step of the rat's quest (user: "add the final second step for the rat secret quest called "The king" it
  is completed once the player defeats the rat king at the end of a new invasion event called "rat fever""). It shows up under
  Loot Stolen in the quest log once the rat thief is caught and says what it is waiting for.
- **Rat Fever** ("Febre do Rato"), a new night event:
  - **When** (user: "can spawn at nightime (event roll, but with priority over other events) after at least one mech boss is
    defeated"): 1 in 3 at every nightfall, rolled before the Blood Moon, the Eye and the mechanical bosses, so a night it wins has
    none of them. Only once the rat thief was caught, since it is the quest's second step.
  - **The horde**: 40 rats and 20 more a player (60 alone), all over the surface at once: the **Fever Rat** (fast, cowers, then leaps; its bite
    gives the fever), the **Rat Thug** (a slow, heavy wrench), the **Rat Doctor** (lobs flasks that leave a cloud of gas) and the
    **Rat Tunneler** (digs under you and comes up drill first). Each has a banner.
  - **Rat Fever**, the debuff: 10 life a second and no regeneration. It counts as a poison, so The Dose Makes the Poison works on it.
  - **The end** (user: "should have a boss at the end and only completes 100% when this boss is defeated (if invasion time runs out
    it does not complete)"): the last kill leaves the bar at 99% and the Rat King digs himself up. If day breaks first it is over
    unfinished, he can't be killed any more, and another night can bring it back.
  - "once completed it the invasion should never spawn again": his death ends it for good in that world, so he has no summon, no
    treasure bag and no refight.
- **The Rat King**, its boss: 51,000 health in Expert. Double Barrel (he shows the cone first; after two shots he has to reload, the
  moment to hit him), Royal Leap, Burrow, Rat Tide, Cheese Wheel and Court; he rages at half life. An intro with his title and a
  death of his own: he loses the gun, sits down with the crown over his eyes and his own rats drag him under. When he dies he also
  gives back everything the rat thief ever took from you.
- **The Shitgun**, a ranged artifact he drops (user: "a playword on shotgun ... should look like a double barrel shotgun"): any
  bullet becomes seven rat droppings a barrel, 32 damage each, and what they hit gets the Rat Fever. Two blasts, then the gun breaks
  open, throws its empties out, takes two new shells and snaps shut. It is in the artifact records; it has no chain yet.
- **The Beat-Boxer** redrawn (user: "rework/redesign the beatboxer enemy as it is bellow average in quality and does not propper look
  like a boxing robot"): a heavyweight boxing robot with headgear, a champion's belt, trunks, laced boots and red gloves on spring
  arms, 29 frames. The speaker is in its chest now and beats three times before the one-two. Same life, damage, reach and timing;
  its hit area is as tall as the new body (62 px, 48 before). The Spring Gloves, its banner and its bestiary text follow.
- **The witch's hair** (user: "seems to come out only of the back of the head and not the top making it visualy disruptive"): it
  starts under the hat's brim now, with a fringe and a lock over the temple. Only her sprite changed, so it costs nothing.
- For later content: invasions can be night events and can end in a boss (`Core/Events/CogpunkInvasion`: `NightEvent`,
  `FinaleShare`, `UpdateFinale`), with a nightfall roll of ours before vanilla's (`Core/Hooks/NightfallHooks`); the art generators
  share `art/templates/partkit.py`. A won invasion's bar now fades out at 100% (it dropped to 0%).
- **Balance** (`docs/balance/npcs.csv`, `bosses.csv`, `weapons.csv`, `events.csv`): the rats against the Pirate Invasion's crew; the
  king +21% over Skeletron Prime's health; The Shitgun 421 effective DPS with a Musket Ball, +48% over the Megashark (an artifact may
  go up to +80%).
- Tested on a dedicated server without clients (`tools/server-test`, new: a stand-in player and the mod's real code): the nightfall
  roll, every rat, the whole event, the king alone and with two players, his death, the drop, dawn. No error. Not played in game: the
  drawing, the sounds and the feel are not tested.
- Proofs: `docs/media/2026-12-23_event-rat-fever.gif`, `2026-12-23_boss-rat-king-*.gif`, `2026-12-23_artifact-the-shitgun.gif`,
  `2026-12-23_dungeon-beat-boxer.gif` and the frame sheets are new (`tools/sim/update_0_69_0_sim.py` since 0.69.0, drawn from that server's
  recording); the witch's three are re-rendered.

## 0.66.0 (2026-12-23)

- **"Shes Mocking You!"**, a new secret quest (user: "add a new secret quest that unlocks after a witch passes flying on her broom
  on the sky. This witch passes flying every at night every 3 days and throws explosive pumpkins while passing, the quest is
  simply to manage to kill her before she goes away"):
  - **The pass**: every third night, at a random hour between 8 PM and 1 AM, a witch crosses the sky over a player on the surface
    (or in the sky), at the Lightning Boots' speed, from the left one time and from the right the next. She lasts 30 seconds and
    goes in a puff of magic, or leaves quietly once she is out of everybody's sight; three nights later she is back. With everybody
    underground or asleep, or a boss about, she waits.
  - **Her pumpkins**: one every second and a half or so. She holds it up over her hat first (the warning), then lobs it at whoever
    is under her; it explodes on the ground or on a player for 24 damage and breaks no blocks. She laughs when one lands.
  - **42,000 health** and no touch damage ("more like a dps check"): in Expert 1,400 damage a second for the whole 30 seconds, as
    much life as Plantera has.
  - **The quest** unlocks for the whole world the first time she gets away and is done when she is killed (a kill on her first
    pass does both). The quest log says in how many nights she is back. Once it is done she never comes again.
  - **Her drawing**: a witch of the player's size on a broom with a lantern and two spare pumpkins, in three depth planes, 24
    frames (flying, throwing, laughing), her hat, cape and broom falling when she is shot down. She adds a ramp of seven violets,
    `witch`, to the palette (`art/palettes/cogpunk.gpl`, `art/bosses/trashtr0m/rig.py`).
- **The Elder Wand** ("Varinha das Varinhas"), a magic artifact she drops (user: "that shoots a fast erratic high damage and
  knockback white silver colored harry potter like projectile"):
  - 210 damage, 9.5 knockback, a cast every 24 ticks for 16 mana. The bolt jumps from side to side but keeps crossing the line it
    was aimed along, strikes the first enemy there and follows floors and walls instead of ending in them.
  - Held in one hand like a wand, it flicks up after every cast. Dropped high in the sky, it sinks and waits just over the ground.
  - Its artifact record is in the research menu; its chain comes later (user: "i will give the Elder wand artifact chain on the
    future").
- **The Mechactus Core's mech** lasts 20 seconds (user: "lower mechactus tranformation base duration to 20 seconds"), 30 before;
  Extended Duration still adds 10.
- New for effects: `Core/Visuals/FrameBurst`, a drawn effect that plays once where it is spawned (her puff, the wand's flash and
  burst).
- **Balance** (`docs/balance/npcs.csv`, `weapons.csv`, `research.csv`, `accessories.csv`): the Elder Wand 567 effective DPS on one
  enemy, +46% over the Staff of Earth (an artifact may go up to +80%), which leaves room for its chain. The plain Core averages
  +14% over the Clockwork Assault Rifle over a whole recharge (+21% before).
- Proofs: `docs/media/2026-12-23_secret-mocking-witch-pass.gif`, `-killed.gif`, `-frames.png` and
  `docs/media/2026-12-23_artifact-elder-wand.gif` are new (`tools/sim/update_0_66_0_sim.py`);
  `docs/media/2026-12-23_artifact-mechactus-form.gif` is re-rendered. Not tested in game.

## 0.65.1 (2026-12-23)

- **Mechactus without cables** (user: "improve the mechactus boss design by removint those chains/wires conected from his guns to
  his legs as they are feeling visualy disruptive on some attack animation (lacking movment and clippin trhough)"):
  - The two cables from his guns to his legs are gone, and so are the two short loops under the guns themselves, which turned with
    the barrels like sticks. All 63 body frames, both guns at every aim, the minigun his death throws off.
  - Two things the cables had been hiding: the racked missile's right fin showed as a scrap under the minigun's tail (left off while it
    is on his back; the missile in flight keeps it), and during a reload the next missile's tail hung between his legs (it now rises
    out of its rack).
  - His hitbox, aims, muzzles and timings are the same. His contact damage follows the drawing, so the cables no longer hurt.
- **The Mechactus Core's mech** (user):
  - "nerf the base armor of the mech transformation to 10" (20 before): 30 with the finished chain.
  - "make so spiked increased burst damage is only 20% instead of 50%".
  - "make it so the fire rate does not already start at full speed but instead increase at the course of 1.25 seconds (to give the
    spinning machine gun feel)": from 2.5 spikes a second to 10. The first spike leaves at once, and once let go the guns wind down
    over the same 1.25 s, so a short pause keeps most of the speed.
  - The minigun's drum has four drawn phases (it had two, which only flickered), so it can be seen turning, slowly at first. The motors
    whirr up and down with it and the shots rise in pitch. Other players see and hear the same.
- **Balance** (`docs/balance/accessories.csv`, `research.csv`): the plain Core about 298 effective DPS while transformed (302 before),
  still +21% over the Clockwork Assault Rifle averaged with its recharge. The finished chain about 714 with 3a and 973 with 3b on one
  enemy without defense (771 and 1,030 before).
- `tools/check_hitboxes.py` counts a near arm drawn from its own sheet (Mechactus's shoulder and minigun) as part of the art.
- Proofs: `docs/media/2026-12-23_artifact-mechactus-spin-up.gif` is new; Mechactus's (`docs/media/2026-12-22_boss-mechactus-v3-*`,
  `docs/media/2026-12-23_boss-mechactus-needles.gif`) and the mech's (`docs/media/2026-12-23_artifact-mechactus-form.gif`,
  `-form-frames.png`, `-needles.gif`, `-self-destruction.gif`) are re-rendered.

## 0.65.0 (2026-12-23)

- **The Mechactus Core's mech, redrawn** (user: "improve its design as it is still below average quality"). It was the boss's art at
  half scale, whose shapes fell between pixels; it is now drawn for its size, from the user's reference mech:
  - **The look**: a bigger head and hat, so the saguaro face reads at once; layered shoulders, a chest with lime seams and gilt bolts,
    faceted thigh guards with a knee plate; a four-bored minigun and a long rifle redrawn for each of 16 aims; the cactus missile on a
    rack on its back.
  - **18 body frames** (was 12): idle 4, a walk of 8 whose planted feet don't slide, jump, fall, a landing, and 3 with its boots'
    jets lit. The guns kick and flash as they fire.
  - **The reload shows**: the rack is empty after a launch and the next missile rises onto it; a thin bar under the plating's
    shows the same.
  - The Core's icon and its two buff icons are redrawn to match.
  - Detail (check_detail, idle): 29 colours, edge density 0.60, patches 3.4 px. check_flicker: idle 0.38%, walk 1.01%.
- **The mech's rules** (user):
  - "20 base armor": it stands in for the wearer's own armor. Ichor and Broken Armor still bite.
  - "rocket flying (just like lightning boots) but not wing flying (even if it has wings equiped)".
  - "increase the cooldown to 3 minutes" (was 1). It is saved with the character, so leaving the world doesn't skip it.
  - "cant dodge attacks with dodge chance while transformed and cant use itens except for the mecha arsenal": no Black Belt, Brain
    of Confusion or Hallowed dodge. Items were already off; the quick heal, mana and buff keys are now too.
  - "able to fire the missile without having to stop shotting the spikes": both buttons work together. A right click during the
    missile's 4 s reload is remembered for half a second.
  - "should not be able heal or regen heath": nothing heals the plating or the player inside it; hearts stay on the ground.
  - "transforming into the mech should clear all debuff, leaving the mech should also clear debufs": Potion Sickness and an overheat
    go too; recharge timers and ambient effects stay.
- **The spikes stick, stack and burst like the Cak-ti's** (user: "they should stick like cak-ti"), the mech's and the boss's:
  - **The mech's** follow the Cak-ti's own code, now shared in `Core/Combat/StickingNeedle`: 7 in one enemy burst for 4x.
  - **Mechactus's** stay in the player they hit. The seventh bursts them: that hit is worth 3x (96 on Expert) and the spikes fly out at
    the other players near. They come out on death, on turning into the mech, and when he is gone. A dodged spike leaves none.
- **The Core's research**, seven nodes in the Artifacts tab (user's names, effects and materials; the amounts are mine). They only
  change the mech, and each also adds 1 to its spikes' damage:
  - **1. Extended Duration** (10 Meteorite Bars): +10 s.
  - **2. Reinforced Plates** (15 Bones, 1 Life Crystal): +25 health, +5 armor.
  - **3a. How Do They Find Their Target?** (15 Wire, 10 Hellstone Bars): the missile homes, 60 -> 90 damage, blast 4.5 -> 5.5 tiles.
  - **3b. Pointy** (the same cost): +10 armor penetration, and the spikes a burst throws home on another enemy, or back on the same
    one. 3a and 3b seal each other.
  - **4. Upgraded** (20 Wire, 10 Enchanted Cogs): +25 health, +5 armor, twice the rocket flight, and the pressurized spike on its own
    key: 250 damage through 5 enemies, every 5 s.
  - **5. Spiked** (10 Souls of Might, 10 Souls of Sight): 6 spikes burst instead of 7, bursts deal 50% more, and each takes 1 s off
    the other attacks' cooldowns.
  - **6. Self Destruction** (30 Wire, 10 Solar Tablet Fragments): +50 health, +10 armor. Out of time, out of health or on its own key,
    the mech throws its pilot clear and blows up for 500 damage within 20 tiles: a fuse that beeps and flashes, a green and gold
    fireball, a ring of spikes, its parts flying, a shake and a flash (both follow the mod's settings).
  - The two new keys are in Settings > Controls, unbound until set, like the transformation's.
- **Balance** (`docs/balance/accessories.csv`, `research.csv`, `bosses.csv`): the plain Core deals about 302 effective DPS while
  transformed (204 before), +148% over the Clockwork Assault Rifle and so above the +80% artifact band. Averaged with the 3-minute
  recharge it is +21%, as before. The finished chain: about 771 (3a) or 1,030 (3b) on one enemy without defense.
- **Files**: `MechactusForm_Guns.png` and `MechactusForm_GunsGlow.png` are removed (each gun has its own sheets now). The mech has its
  own generator (`art/bosses/mechactus/make_mechactus_form.py`). The Amber Hammer is listed as having no Combinator passive, which
  `tools/check_combinator.py` asked for (no change in game).
- Proofs: `docs/media/2026-12-23_artifact-mechactus-form.gif`, `-form-frames.png` (both replace 0.64.4's), `-needles.gif`,
  `-missile-and-rail.gif`, `-self-destruction.gif`, `docs/media/2026-12-23_boss-mechactus-needles.gif` and
  `docs/media/2026-12-23_research-mechactus-core-chain.png` (simulations: `tools/sim/update_0_65_0_sim.py`).
  `docs/media/2026-12-09_mechactus-cactus-reveal.gif` is re-rendered with the Core's new icon.

## 0.64.5 (2026-12-23)

- **Mechactus and his Core's form fire the Cak-ti's needle** (user: "make so the mechactus transformation and boss spike projectiles
  are our spike projectiles that we already made for Cak-ti instead of this big grotesque spikes"). Every spike uses
  `CaktiSpike.png`, its 16 pre-drawn headings (no runtime rotation) and its small break dust:
  - **The boss's spikes** (minigun sweeps, barrage, hover fans, missile domes, rolling cacti): the hit area follows the smaller
    sprite, 12 to 8 px as on the Cak-ti. The dust trail is gone, and they are drawn at least half lit so they read in the dark.
  - **The pressurized spike** (the lethal shot): the same needle, always full bright, with a longer ember streak (6 copies, was 3)
    so it stands apart from the others. Its hit area (16 px) is unchanged.
  - **The form's spikes** (miniguns and the nuke's 6): hit area 10 to 8 px.
  - **Unchanged**: damage, speeds, fire rates and patterns. The needles don't embed or burst as the Cak-ti's do.
  - The heading drawing is shared in `Core/Visuals/HeadingSprite` (the Cak-ti uses it too). The two old spike sprites and their
    generator code are removed. Proofs re-rendered: the three `boss-mechactus-v3` GIFs and `artifact-mechactus-form.gif`.

## 0.64.4 (2026-12-23)

- **The Mechactus Core's form, drawn from the new model** (user, on 0.64.3: "now update the acessory tarnsformation so it also uses
  the new model"). Until now the form was the boss's finished frames shrunk to half size by a 2x2 filter, so the saguaro face, the
  plates and their bolts blurred into noise. The generator now draws it from the boss's own parts at half scale (every bone and part
  transform starts at a root scale that is off for the boss), so the form follows his design with crisp edges:
  - **What changes at this size**: the head and hat are 1.25x the half scale, with the face stamped as an 8-pixel lime saguaro on a
    dark visor plate. The gun bodies and the back missile are 1.25x too (big guns and a missile that towers over the hat, as on the
    boss). The thigh pads, shins and feet are 1.2x round their own centres.
  - **Edges**: plates 2 px thick have no outline of their own and one outline runs round the silhouette. Where one plate overlaps
    another, its top/left edge is a lit rim and its bottom/right edge a dark seam, as light from the top-left shows it, instead of
    a dark outline all round (at half scale that took half of each plate).
  - **Left off at this size**: the boss's grooves, vent slits, brushed texture, lower shoulder lames, most bolts and the denser
    lime trims (2 px apart on him, they fall on neighbouring pixels and make dark blocks).
  - **Frames** (12, was 10): a 4-frame idle breath (the head dips, the body follows, the head rises, the body rises) where 0.64.3
    bobbed on 2 frames; a 6-frame walk whose upper body moves by whole pixels; a jump and a fall without the boss's lean, so the
    gun overlay stays on the shoulders. check_flicker: idle 0.00%, walk 1.05%.
  - **The gun overlay** leaves out the far rifle where the body covers it, as the boss draws it behind his body (0.64.3's overlay
    drew it over the chest).
  - **The form's missile and buff icon** are drawn the same way. The missile gets chunkier tail fins, because the boss's 2-px fins
    left lone tip pixels at half scale.
  - **Detail** (check_detail, frame 0): 26 colours, edge density 0.59, patches 3.2 px, neighbour contrast 29.8, thin pixels 2.3%;
    all inside the vanilla band.
  - **Unchanged**: the hitbox (the player's), damage, fire rates, the plating and the recharge. The sprite is 104 game px tall with
    its missile (was 92), and the rifle's muzzle sits 8 px further out with the longer barrel. The boss's own sprites are byte for
    byte the same.
  - Proofs: `docs/media/2026-12-23_artifact-mechactus-form.gif` and `docs/media/2026-12-23_artifact-mechactus-form-frames.png`;
    the outdated `docs/media/2026-12-22_artifact-mechactus-core.gif` is deleted.

## 0.64.3 (2026-12-22)

- **Mechactus's face and armour, redrawn** (user, on 0.64.2: "it still needs improvments first the face was better when the cactus
  pattern on it was more visible (example on the prompt). redesign The chest and shoulder they are too geometrical and inflated it
  does not look like a propper mech boddy (the legs are fine) lacking detail density and color density for it to be on par to our
  other designs"):
  - **The face** is back to the one in the user's example: the five-pixel lime saguaro on a grey visor plate. The head sits 2.4 art
    px higher, so six rows of face show between the hat brim and the collar (0.64.2 hid half of it behind the chest). The chest is
    notched under the neck, so the face keeps a clear row when the head bobs.
  - **The chest** is one armoured hull instead of two pillow plates. Each side folds from a bright upper facet to a darker lower
    one along a lit ridge, with a dark near side. It has a three-slot vent, a collar, gilt and copper bolts, and the reference's
    lime lines down the keel and under the far side. The belly is three bands over a waist ring.
  - **The shoulders** are layered mech pauldrons instead of round pads. Each has a faceted cap with a lit top and a ridge glint
    over two lames: the upper lame painted cactus green like the guns, the lower one trimmed in lime. The near cap has a
    four-slit vent, and both sit over a dark ball joint.
  - **The near arm's plates** on the minigun are two taller angular shells, each with a lit top facet, a seam, a bolt and the
    reference's lime trace along its top.
  - **The hips** get a steel belt plate with copper bolts and an armoured codpiece over the ribbed black core.
  - **The plates' edges** read as one seam where they overlap, not two outlines side by side. Their brushed texture follows each
    plate but not its small leans, so the intro's rise doesn't flicker.
  - **Detail**: the body has 30 colours (was 20), edge density 0.49 (was 0.44) and mean patch size 5.2 px (was 6.3)
    (check_detail, frame 0).
  - **The intro and death** keep their 9 and 10 frames and timings; their hips now step by whole pixels (check_flicker: intro
    1.58%, death 1.87%, reported as a rise and a slump; idle 0.00%, walk 0.36%).
  - **Rebuilt**: all 63 body frames, the near gun at every aim, the half-size Mechactus Core form, the head gore and the map
    icon. The legs, both guns' barrels and the missile are unchanged.
  - **A slightly taller NPC box**: the higher hat makes his rectangle 106 x 152 px (was 106 x 146). Life, defense, damage and
    attacks are unchanged.

## 0.64.2 (2026-12-22)

- **Mechactus and his missile, redesigned** (user: "update/redesign mechactus boss and its missile so it looks exaxtly like the
  image references of this prompt (just a bit more terraria style). Make sure to rework all animations to match the new design. Also
  make the starting and death animation a bit faster and smoother with some more frames"). He is drawn from the user's two reference
  sprites at half their size, in the Cogpunk palette with Terraria's ramp outlines and banded shading:
  - **The body** follows the reference part by part. A brown ten-gallon hat with an upturned brim sits on a silver head with the
    glowing lime saguaro emblem. Below it are a broad silver chest with a big rounded shoulder on each side, lime trim and a black
    waist.
  - **The legs** stand in the reference's wide stance. Each one has a rounded thigh pad over a shin plate with a lime seam, black
    ribbed ankles and a wide two-clawed silver foot.
  - **The guns**: the far arm holds the long two-tone green rifle, and the near arm the big green minigun with its four-bore drum,
    the arm's silver plates lying over it. Dark cables with lime nodes hang from both.
  - **The missile** is the reference's saguaro rocket: a pointed tip over a seam, two cactus arms, swept fins and speckles. It
    stands on his back and flies as his passive missile.
  - **Every sprite is rebuilt** from the new design: all 63 body frames, both guns at every aim, the gores, map icon and boss bar,
    and the half-size Mechactus Core form (its item and buff icons too).
  - **Faster, smoother intro**: 9 frames in 1.8 s (was 3 frames in 2.5 s). The meteor falls, slams into a crouch, rises in four
    steps and lights its visor.
  - **Faster, smoother death**: 10 frames in 2 s (was 4 frames in 2.8 s). He buckles over six frames with lime surges, then the
    back missile blows, he collapses and the wreck smokes.
  - **A bigger NPC box**: the art is taller and wider, so his rectangle is 106 x 146 px (was 74 x 90). Contact still hurts only
    where he is drawn. Life, defense, damage and attacks are unchanged.
  - **Ember warnings**: the sniper's aim beam and the pressurized spike's trail stay orange (the hostile colour code); his own
    lights, shield and surges are lime.

## 0.64.1 (2026-12-22)

- **The Cog Cultist set bonus, reworked** (user: "now it should give the player a single ghost cog that shoots at enemies (like
  horacio ghost cog, green but smaller) dealing 120 mechanist damage boucing once then charge spin for 2 seconds to shoot again (if
  theres no enemies it returns to the player)"): the ring of small homing cogs is gone. The set now gives one ghost cog, Horacio's
  own in his green soul fire, smaller (30 px; his is 42). It floats by your shoulder. When an enemy is within 40 tiles and in its
  sight, it spins up for 2 seconds, showing the aim line for the last moment, then throws itself at that enemy for 120 Mechanist
  damage, raised by your Mechanist damage and crit. It bounces once, off the enemy or off a wall it meets first, settles where it
  stops, and spins up there for the next throw. With no enemy left, it flies back to you. It keeps the extra minion slot, and it
  goes for the target a summon weapon has marked first.
- **Horacio's ghost cogs** (user: "make this the new behavior for the horacio boss ghost cogs aswell (instead of allways returning
  to the boss)"): a cog no longer flies back to him after every throw. After its one bounce, off a wall, a floor or the player it
  hits, it settles and spins up for its next throw right there, so it stays near the players and throws more often. It goes back to
  its place by Horacio only when it has nobody to throw at. The co-op and singleplayer targeting rules from 0.62.0 and 0.63.0 are
  unchanged.

## 0.64.0 (2026-12-22)

- **The Cog Cultist armor**, a new Hardmode Mechanist set (user: "add a new hardmode mechanist armor set crafted with enchanted
  cogs and cobalt/paladium ... the set should give a total of 29 armor"): the Cog Cultists' own garb.
  - **Cog Cultist Hood** (11 defense): +12% Mechanist damage and +12% Mechanist critical strike chance. The indigo cowl swept back
    to its ritual peak and the brass clockwork mask with its ember lens; it hides the whole head.
  - **Cog Cultist Robes** (10 defense): +10% steam regeneration and +70 maximum steam. A robe like vanilla's: its skirt, with the
    crimson stole and the cultists' boots under its gilt hem, takes the legs' place, so the greaves don't show under it.
  - **Cog Cultist Greaves** (8 defense): +7% Mechanist attack speed and 10% less steam a use. Indigo leg wraps, gilt knee guards
    and steel-toed boots.
  - **Set bonus**: one more minion slot. Every 3 seconds a small ghost cog forms and circles you, up to 5 while no enemy is near.
    When an enemy comes within 36 tiles they fly at it one after another, homing and passing through blocks, each breaking on its
    hit for 65 Mechanist damage (raised by your Mechanist damage and crit).
  - 29 defense in all, as set. Crafted at a Mythril or Orichalcum Anvil from Cobalt or Palladium Bars (10/20/15, Cobalt armor's
    counts) and Enchanted Cogs (3/5/4).
- **Knowledge** (user: "killing a coghawk should not rewarda knowledge point anymore but killing a crystal lizard and nymph
  should"): the first Coghawk a character kills no longer pays a knowledge point; one that already got it keeps it. The first
  Crystal Lizard and the first Nymph (or the Lost Girl it disguises itself as) each pay one, once per character. Statue spawns
  don't count.
- **Crystal Lizards** (user: "when cristal lizards gue stuck on terrain and start jumping it should still counf for his timer to
  dig away"): a lizard stuck against a wall it can't jump jumped again on the very tick it landed, so its 5-second flee never
  ended and it never dug away. Now it digs away on its first landing after the 5 seconds, and in any case 1.5 seconds later (a pit
  it can't climb out of, deep water).

## 0.63.1 (2026-12-22)

- **The ground under unbreakable objects** (user: "like all unbreakable objects blocks right under it should not be able to be
  destroyed aswell"): the block right under an unbreakable object can't be mined, blown up, hammered, swapped or switched off with
  an actuator, and sand there doesn't fall. A pickaxe no longer cracks it for nothing. That covers the Brazilian plum tree (and every
  planted sapling), the Ancient Amber, the Fundamental Stones, Glyphs and Seal, and the Metal Cactus.
- **The umbuzeiro's barrier** (user: "the tree should also block hardmode evil stripe but it should not affect hallow biome only
  crimson and corruption"):
  - Hardmode's first evil stripe, made when the Wall of Flesh dies, now leaves the tree's columns (to the spawn's, at every
    depth) as they were. The Hallow's stripe goes through as before.
  - The barrier is exact now: evil next to the line still spreads away from it, and only a tile in a protected column refuses
    to turn. Before, an evil block within three tiles of the line couldn't spread at all.
  - Nothing in it holds the Hallow back any more: 0.63.0's wall guard paused all spread from a block that had an evil wall behind it,
    a hallowed one included.
- **Ore GPS** (user: "verify if the ore gps also tracks the ghedalar gold from the quest. ore gps should stop showing the option to
  track a quest objective once the quest is completed"): checked, no change needed. The GPS tracks the buried Ghedalar Gold Ore
  while it is buried (in multiplayer the server finds it), and both quest options (that ore and the Ancient Amber) leave its menu
  when their quest is completed.
- **Quests for the whole world** (user: "verify if the quest unlocks and completes globaly"): checked, no change needed. The
  Umbuzeiro Sagrado's found and done states belong to the world and reach every player. The research node unlocks for every
  player in the world within half a second, players who join later included, and shows completed for all of them once anyone
  completes it. Well Preserved and the Cultural Treasure work the same way.
- **Feet on the ground** (user: "verify if the mod sprites are properly toutching the ground and not have that "floaty" feel (for
  the ground fixed or waling sprites)"):
  - Vanilla draws every walker's feet one art pixel (2 px) into the block. Most Cogpunk walkers stood exactly on top of it, and
    some hovered. Horacio's idle floated 2-4 px, the Mechanical Bull's trot 2-4 px, Jaeger 2 px in every frame, and Bezorro's walk
    up to 4 px. The Broker's walk bobbed between 4 px in and level with the ground.
  - Every walking frame of all 38 walkers now lands 2 px into the ground. The 5 walking minions, pets and sentries do too (the
    Alarmobô, the Mice Bot, the Scrappybot, the Tar Slime, the Tr0mhead). Jumps, hops, leaps and flights keep their lift.
  - The Bronze Cog tile floated 2 px and now rests on its block. Every other ground object already touched the ground.
  - A new check, `tools/check_grounding.py`, measures this from the sheets, so a redrawn walker can't float again unnoticed.
- **The Cursed Candle** (found during that check): it could only stand on tables and platforms, so the Dungeon's brick floors
  refused it and most Dungeons got fewer than two. It now also stands on floors, and the Dungeon placement looks for the floor under
  each spot. A world made with 0.63.0 that got fewer than two is topped up to three once, on load.

## 0.63.0 (2026-12-22)

- **The Amber Hammer** (user: "the amber hammer is hitting with the wrong side, it should hit with the more blunt side instead of
  the sharper one. Increase its base damage to 71. the charge should deal up to 400% now"): it now strikes with the blunt end of
  its amber slab (the slab is drawn mirrored; the sprite is unchanged). 71 damage (was 60), and the held slam charges up to 400%
  (was 300%): 284 at full charge. Its thrown amber hits for 89.
- **The Hidden Grotto's way in** (user: "the grotto tunnel conection should not generate the extra tunnel on seeds where the
  underwater tunel already is there, it should only have a allways free opening connected to the tunel"): when vanilla's flooded
  sea cave is on the grotto's coast, the grotto no longer digs a tunnel of its own. A short passage joins its entrance to the
  sea cave, so the way in is always open. Coasts without a sea cave keep the grotto's own tunnel. New worlds only.
- **Horacio's ghost cogs** (user: "the ghost cogs should target the same target on single player but only when it is more than 20
  blocks from the boss. also make the ghost cogs smaller"): when no other player is in a cog's reach (singleplayer, or the only
  player nearby), the cog throws itself at Horacio's own target, but only while that player is more than 20 tiles from him. In
  co-op the cogs still go for the other players. The cogs are drawn smaller (42 px, was 54), with a 30 px hitbox (was 40).
- **Well Preserved** (user: "once the ancient amber spawns the ore radar item of our mod should be able to track it. and the quest
  tooltip should only say "it shines at you, there must be a way to break it""): the Ore GPS lists the Ancient Amber once it has
  appeared, until it breaks, and its arrow points at it. The quest's tooltip says only "It shines at you, there must be a way to
  break it."
- **The Cursed Candle**, a new decoration (user: "add a new decoration to our mod called cursed candle that increases spawn chance
  of elites on a area (like water candle). make so at least 2 spawn in the dungeon in diferent places"):
  - A black-violet candle with a green flame.
  - Like the Water Candle, it works across the wide area the game scans round you (about 169 x 124 tiles on the largest
    screen), shown by a debuff. While it lasts, an enemy that spawns nearest you rolls an elite rank twice as often (7% instead
    of 3.5%; each rank's requirements are unchanged). Candles don't stack.
  - Every Dungeon has three, at least 30 tiles apart. Worlds made before get them once, on load.
  - A mined candle drops itself, so it can be moved.
- **Umbuzeiro Sagrado**, a new pre-Hardmode secret quest (user: "add a new pre hardmode secret quest called "Umbuzeiro sagrado"
  ..."; "both trees should look EXACTLY like the image model on this prompt"):
  - **The Brazilian plum tree** (the umbuzeiro): a small tree, 8 x 7 tiles, drawn from the user's image (reduced 2.5x, its
    colours kept). It grows at the right-hand edge of the evil biome left of the spawn; a world with no evil on the left gets it
    at the left-hand edge of the right one. It can't be cut, mined or blown up, and the ground under it can't be mined. Worlds
    made before get it once, on load.
  - **The barrier**: no corruption or crimson spreads into the columns between the tree and the world's spawn, at any depth.
    That covers grass, Hardmode's infection, and grass and sand walls. Player conversions (powders, the Clentaminator) and the
    Hallow are unaffected. Hardmode's first evil stripe, made when the Wall of Flesh dies, is a world event rather than spread,
    and is not blocked.
  - **The quest**: getting within 30 tiles of the tree unlocks it in everyone's Secrets tab. Right-clicking the tree opens its
    menu: a slice of umbu wood with a socket in the middle and four around it. Purification Powder goes in the middle and four
    different fruits around it (click with the item on the cursor, or shift-click it in the inventory). Each socket takes one
    item at once, so nothing can be lost by closing the menu. The last socket completes the quest, and the tree stops opening.
  - **The reward, Muda do Umbuzeiro**: an artifact with no research record, as asked. It plants another Brazilian plum tree
    where it is placed (it needs solid ground under the trunk). The new tree looks the same, is just as unbreakable and guards
    its own columns towards the spawn, but has no menu.
- Palette: two ramps from the user's tree (Umbu Bark, Umbu Gold).
- Proofs, all in `docs/media/`:
  - New: `2026-12-22_secrets-umbuzeiro-tree.png` (the user's tree beside the game sprite, the menu, the sapling, the icon),
    `2026-12-22_secrets-umbuzeiro-barrier.gif`, `2026-12-22_secrets-umbuzeiro-menu.gif`, `2026-12-22_elites-cursed-candle.gif`
    and `2026-12-22_boss-horacio-cogs-solo.gif`.
  - Rendered again: `2026-12-22_weapon-amber-hammer.gif` / `.png`, `2026-12-22_boss-horacio-cogs.gif` and `-sprite.png`,
    `2026-12-22_world-hidden-grotto.png`.
- Balance: `docs/balance/weapons.csv` (Amber Hammer), `bosses.csv` (Horacio's cogs), `elites.csv` (Cursed Candle), `research.csv`
  (Umbuzeiro Sagrado). Not tested in game.

## 0.62.0 (2026-12-22)

- **Horacio's entrance** (user: "now make horacio introduction animation faster and more smoother, also it should be different:
  he should come running from a green portal"): a fel-green portal opens where he stands, and he runs out of it at the reader. He
  leaves it as a green silhouette that fades into his colours, skids to a stop, then gathers and roars as the portal closes
  behind him. The whole intro takes 2.3 s (the kneeling awakening took 4.3 s). His eight intro frames were redrawn: a brace out
  of the run, a skid with the heels dug in, a plant, a rise, and in-betweens into and out of the roar.
- **Horacio's ghost cogs** (user: "update his ghost cogs as they should never focus the same target that horacio is currently
  focusing"): a cog never aims at, or throws itself at, the player Horacio is targeting. It checks again as it launches, in case
  he turned to that player during its aim. **In singleplayer the only player is always his target, so the cogs only spin at their
  stations and never throw.**
- **Alarmobôs** (user: "alarmobots should be a bit smaller"): the Alarm Head's minion is redrawn at 0.8 of its old size with a
  matching hitbox. The hostile Annoy-o-tron is unchanged (checked pixel for pixel).
- **Falling stalactites** (user: "make so all stalactites and icicles have a small chance to drop from the ceiling when a player
  is passing dealing 60 damage if it hits like its a natural trap"): any hanging stalactite or icicle straight above a player can
  break off. While one hangs over a player there is a 1 in 50 chance every quarter second (about 12 s standing under it, a few percent
  walking past). It falls from rest, hits players for 60 in Expert (30 Classic, 90 Master), and shatters on the floor. It looks
  exactly like the tile it was.
- **The Hidden Grotto** (user: "make hidden grotto walls unbreakable so it can only be reached through the underwater tunel. Also
  make the tunel wider because in teh future we will add a miniboss there"):
  - The rock round the chamber and the tunnel, two tiles all round, cannot be mined, blown up or actuated.
  - It looks exactly like the stone and hardened sand it replaced, so the grotto stays hidden.
  - The tunnel is now about 8 tiles wide (it was 5). It narrows back to its old width just before the chamber, so the pool, the
    dais and the stone are unchanged.
  - Worlds where the grotto already exists get the unbreakable shell once, on load. Their tunnel keeps its old width: widening
    it there would carve into an existing world's ground.
- **The Fundamental Ruins' water** (user: "make so the waters on fundamental ruins increase mana regen"): standing in it gives
  Fundamental Spring. That is the Mana Regeneration Potion's effect plus the Mana Regeneration Band's, and it lasts 2 s after
  leaving the water.
- **Well Preserved**, a new Hardmode secret quest (user: "add a new hardmode secret quest called "well preserved"..."):
  - Once any altar has been smashed, an **Ancient Amber** appears once somewhere in the plain, snowy, jungle or desert
    underground. It is a slab of amber with a dinosaur skull inside, never in or near liquid, never in hell or an evil, hallowed,
    mushroom or Cogpunk area, and never in view of a player. It never goes away.
  - Getting within 30 tiles of it unlocks the quest in everyone's Secrets tab.
  - It shines for 0.4 s every 3 to 6 s. To finish the quest, strike it with a pickaxe once on each of three shines in a row.
    Any of these starts the count over: a strike between shines, a second strike in the same shine, or a shine passing without a
    strike once the count has begun.
  - The third strike shatters it and drops the **Amber Hammer**.
- **The Amber Hammer**, a melee artifact (user: "chargeable slam attack animation (like iron wrench but bigger because the weapon
  is bigger) ... 60 base damage and a one attack per second base attack speed"; "The amber hammer design has to be EXACTLY as the
  one on this prompt"):
  - **The slam**: hold the attack and the slam waits at the top of its wind-up, charging for 1.25 s. Let go and it comes down
    for up to 300% damage and twice the knockback. A tap slams at once.
  - **The throw**: right click throws the amber at the cursor. It hits for 125%, turns back at the first enemy or wall, and flies
    home through everything. The hammer stays headless until its amber is back.
  - **The sprite**: the user's 170 x 296 px art, reduced 4x to 76 x 146 px. Its skull, horns, studs and twisted haft were redrawn at
    that size, and its colours kept. The artifact's research chain will come later, as the user said.
- Palette: four ramps from the user's hammer colours (Amber, Fossil, Fossil Gold, Maul).
- Proofs, all in `docs/media/`:
  - New: `2026-12-22_boss-horacio-cinematics.gif`, `-cogs.gif` (now co-op: the cog goes for the other player) and `-sprite.png`,
    replacing the 2026-12-21 ones; `2026-12-22_world-hidden-grotto.png`, replacing the 2026-12-08 one.
  - Also new: `2026-12-22_weapon-amber-hammer.gif` / `.png`, `2026-12-22_secrets-well-preserved.gif`,
    `2026-12-22_world-falling-stalactites.gif`, `2026-12-22_mecharmy-alarmobo-smaller.png` and `2026-12-22_secrets-ruins-spring.png`.
- Balance: `docs/balance/weapons.csv` (Amber Hammer), `hazards.csv` (falling stalactite, Fundamental Spring), `research.csv`
  (Well Preserved), `bosses.csv` (Horacio). Not tested in game.

## 0.61.1 (2026-12-21)

Fine-tuning of 0.61.0 (user: "ok needs fine tunning: horacio death animation needs to be a bit faster. broker walk animation
is currently backwards, feeling visualy disruptive. also the suiticase should be in his other hand not the back hand (also his
arms does not seem correctly positioned and arealmost on his backl). Add new talking balloons sunny interactions beetween the
mod town npcs and other town npcs").

- **Horacio's death** is faster: 190 ticks, 3.2 s (was 4 s). His collapse takes 110 ticks (was 148) and the soul's rise 80
  (was 92), over the same 18 frames; the thuds, the camera lock and the finishing strike follow the new timings.
- **The Broker**:
  - His **walk** no longer runs backwards. Each foot used to lift while it swung back; now it lifts as it swings forward.
  - His **arms** hang at the two sides of his jacket (both used to hang at his back), and the **briefcase** is in his front
    hand (it was in the back one). His jump, sitting, gesture and throw poses were redrawn to match.
- **Townsfolk chats** ("talking balloons": vanilla's emote bubbles, taken to be the funny interactions the user asked for).
  When townsfolk stop to talk, our townsfolk and vanilla's now react to each other with their own emotes. The game still
  picks at random, so vanilla's usual topics come up too:
  - **The Broker** talks stonks to everyone, fears the Arms Dealer's silver bullets, loves the Tax Collector, winks at the
    Merchant over gold, scowls at the Nurse (she wants a blood sample) and flees from her, eyes the Last Ghedalari's gold and
    is confused by the Dryad. On a full-moon night he shows the full moon.
  - **The others about him**: the Arms Dealer laughs and waves a silver bullet, the Tax Collector and the Merchant talk
    money, the Nurse asks for that blood sample, the town dog growls and the town cat runs. Under a full moon, everyone is
    afraid of him.
  - **The Last Ghedalari** loves the Witch Doctor's masks and the Dryad's trees, and scowls at the Arms Dealer's guns and at
    the Broker eyeing his gold. Everyone but the Witch Doctor and the Dryad is confused by him: nobody speaks Ghedalari.
  - **Four new emotes**:
    - The Broker's face: others show it when they talk about him.
    - Stonks: a green chart jumping up off a pile of gold. It still rises when the game mirrors the bubble.
    - A silver bullet.
    - A full moon.
  - All four are in the emote menu, with chat commands: `/broker`, `/stonks`, `/silverbullet`, `/fullmoon` (pt-BR:
    `/corretor`, `/lucros`, `/balaprata`, `/luacheia`).
- Proofs, rendered again: `docs/media/2026-12-21_boss-horacio-cinematics.gif` and `2026-12-21_town-broker.gif` / `.png`.
  New: `2026-12-21_town-emote-chats.gif`. Balance: `docs/balance/bosses.csv` (Horacio's death length). Not tested in game.

## 0.61.0 (2026-12-21)

- **Horacio's animations** (user: "add more frames to horacio death animation so it is more seamless (follow the current design
  deatils). Also to his slam animation as it has to feel more impactfull instead of feeling like he is casualy puting the
  player down. His walk/running animation should also be a bit slower (just the animation not the speed, so he feels a bit
  heavier and not cartoonishly fast walking)"):
  - The **slam** now winds up: he arches back and swings the held player behind his hood, brings them down in two smeared
    frames, and buries his fists at his feet in a deep crouch. The impact frame holds for a 10-tick hit-stop, then the hit
    shakes back up through him. The camera punch is stronger and chips of the floor fly. The grab slam's hit lands 27 ticks
    into the slam (was 17); the finishing slam of the dash punches and his landings use the same impact.
  - The **run** is a heavier jog: 8 frames with longer strides, so his legs move 36% slower at the same 4.6 px a tick, and
    the planted feet don't slide. He only ever runs in game; the 8 walk frames in his sheet are unused.
  - The **death** has 18 frames (was 8): a recoil from the killing blow, the stagger easing into the reel, the knees
    buckling before he kneels, the flame guttering out, the topple, and the heap landing while its loose armour settles.
    Its 4 s length, camera lock and rising soul are unchanged.
  - His sheets now use 100 px cells, 10 to a row, so all 95 frames still fit in one 2018 x 2018 px texture. The generator
    stops with an error instead of cropping a pixel. Every sequence passes `check_flicker` at 0.00%.
- **The Hidden Grotto's Fundamental Stone** (user: "make so the groto fundamental stone does not requires a sacrifice anymore,
  it should only require a thruffle worm now"): it wakes when a Truffle Worm is dropped beside it, instead of any pet item.
  Its inscription now reads "one worm to the stone", with a new Ghedalari word: a worm under a glowing mushroom cap.
- **Werewolf of Wallstreet** (user: "add a new node to the economic node chain after free market called "werewolf of
  wallstreet" that should cost 1 paltinum coin and unlocks a new town NPC"): a new economy research node after Free Market,
  for 1 platinum coin. Once anyone in the world has it, **the Broker** can move in: a werewolf in a grey suit and red tie
  with a briefcase (vanilla's Werewolf head on a townsperson; he throws gold coins at danger, and has a shimmered form).
  - His **Investments** button opens a window under the inventory. Put any amount of coins in its slot, or shift-click
    coins, to invest them. Every 3 in-game days, 10% of the invested sum goes straight into your piggy bank; a payment
    that finds the piggy bank full waits until there is room.
  - **Withdraw** takes everything out for 90%, after a second press to confirm, into the piggy bank (the inventory if the
    bank is full). The fund belongs to the character and is saved with it.
  - Palette: a Wolf ramp (vanilla's Werewolf fur).
- Proofs: `docs/media/2026-12-21_boss-horacio-sprite.png`, `-cogs.gif`, `-attacks.gif` and `-cinematics.gif` (the outdated
  2026-12-18 ones were deleted), `2026-12-21_town-broker.gif` / `.png` and `2026-12-21_secrets-grotto-truffle-worm.png`.
  Balance rows: `docs/balance/economy.csv` (BrokerFund), `research.csv` (WerewolfOfWallstreet), `bosses.csv` (Horacio's
  timings). Not tested in game.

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
  The replay went with the dash in 0.71.0.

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
