---
name: cogpunk-dev
description: Mandatory rules and workflow for ALL work on Cogpunk, the steampunk tModLoader (Terraria) content mod. Covers weapons, items, armor, the Mechanist class and Steam Pressure resource, biomes, tiles, world generation, mobs, bosses, AI and attack patterns, projectiles, animations, sprites and pixel art, sounds, netcode, balance, and visual verification (GIFs). Use it before writing, changing, or reviewing any Cogpunk code or asset, and when reporting a finished feature or fix.
---

# Cogpunk development skill

Cogpunk is a steampunk content mod for tModLoader. What is in the mod is in `docs/design/content-overview.md` (a line for every new area, enemy or system; `README.md` is a short presentation for players, no technical detail: user, 2026-12-27), and the toolchain, paths, and scaffolding specs are in `SETUP.md`. This skill is the **operating manual**. Its six Core Directives (D0–D5) apply to **every** feature, fix, and asset. **D0 (no crashes) is the most important and wins every conflict.** A task is not done until all applicable directives are checked off with evidence (§6).

---

## 0. Ground truth (verified 2026-10-20; re-check monthly)

| Fact | Value |
|---|---|
| Target | **tModLoader stable, 1.4.4 line** (monthly `v2026.MM.x`; October 2026 stable = `v2026.08.3.0`) |
| Not a target | The tModLoader `1.4.5` branch / `1.4.5-dev` Steam beta (contributors only, unstable, don't publish) |
| SDK / language | .NET **8** SDK (pinned with `global.json`), C# `LangVersion latest` |
| Repo / mod folder | `C:\tML\ModSources\Cogpunk` (data folder set with `-tmlsavedirectory C:\tML`; see SETUP §3) |
| Build | `dotnet build` in the repo folder, then *Build + Reload* in-game. Close or disable the mod first if `Cogpunk.tmod` is locked. |
| Compile check without Steam | `dotnet msbuild -restore -t:Compile -p:RunAnalyzers=false` against the reference build in `C:\tML\_reference\tModLoader-v2026.08.3.0` (`..\tModLoader.targets` points there until Steam tModLoader is installed, which rewrites it on launch). Output: `obj/Debug/net8.0/Cogpunk.dll`. |
| Decompiler | `ilspycmd` (dotnet global tool, `%USERPROFILE%\.dotnet\tools`). Vanilla source: `ilspycmd -t Terraria.Projectile C:\tML\_reference\tModLoader-v2026.08.3.0\tModLoader.dll`. Decompiled files are cached in `C:\tML\_reference\decomp\` (Main, NPC, Projectile, Item, Dust, Gore, ModContent, Mod...). |
| Architecture | `Core/` = engine (no content), `Content/<Slice>/` = gameplay grouped by feature. See §3.0 and SETUP §8.2. |
| API reference, in priority order | (1) ExampleMod **branch `1.4.4`**: `https://raw.githubusercontent.com/tModLoader/tModLoader/1.4.4/ExampleMod/<path>` (2) the tModLoader wiki (3) DeepWiki MCP, which indexes the **1.4.5** default branch, so cross-check it against 1.4.4 |
| Vanilla numbers | terraria.wiki.gg (1.4.4 values). **Never from memory.** |

**Never invent an API.** If you aren't sure a hook or field exists in 1.4.4, open the matching ExampleMod file (§2.1) or the tModLoader 1.4.4 source before using it.

---

## 1. Core Directives

### D0: No crashes, guaranteed (top priority)

Cogpunk must never crash the game, the server, or world generation, and must never cause a **console loop** (an error or log line repeating every tick). If an implementation *could* crash or loop, check it against the vanilla limits below. Use decompiled vanilla code (`ilspycmd`) when behavior is unclear, then guard, fix, or redesign it **before** it ships. D0 beats every other directive: if a faster or prettier version is riskier, choose the safe one.

**Vanilla limits** (verified by decompiling tModLoader v2026.08.3.0):

| Limit | Value | What vanilla does at the limit |
|---|---|---|
| NPCs | `Main.maxNPCs` = 200 (array of 201) | `NPC.NewNPC` returns **200**, a dummy slot. Treating it as a real NPC corrupts state. |
| Projectiles | `Main.maxProjectiles` = 1000 (array of 1001) | `Projectile.NewProjectile` **never fails: it overwrites the oldest projectile**, which can be a boss attack or a player's minion. |
| Dust | `Main.maxDust` = 6000 | `Dust.NewDust` returns **6000** (dummy) when full, when paused, and in other early-out cases |
| Items | `Main.maxItems` = 400 | `Item.NewItem` returns **400** (dummy) |
| Gore | `Main.maxGore` = 600 | `Gore.NewGore` returns **600** (dummy) |
| Players | `Main.maxPlayers` = 255 (array of 256) | Index 255 is the server / "no player". Never treat it as a real player. |
| Player buffs | 44 + extra slots requested by mods | Further buffs are dropped |
| `NPC.ai` / `localAI` | 4 entries each | Index 4+ throws `IndexOutOfRangeException` |
| `Projectile.ai` / `localAI` | 3 entries each | Index 3+ throws |
| Tiles | `0 ≤ x < Main.maxTilesX`, `0 ≤ y < Main.maxTilesY` | `Main.tile[x, y]` out of range throws. Edits near the edge break framing. |
| Type IDs | `0 < type < ItemLoader.ItemCount / NPCLoader.NPCCount / ProjectileLoader.ProjectileCount` | An invalid id makes `SetDefaults` index out of range and crashes |
| Packet IDs | Cogpunk packets use a byte id (≤ 256 types) | `PacketRegistry` refuses more at load time |
| Server textures | `ModContent.HasAsset` is always false and `Asset.Value` is not loaded on a dedicated server | Touching texture `.Value` on the server crashes or misbehaves |

MUST:
1. **Spawn only through `Core/Safety/SafeSpawn`** (`TryNewNPC`, `TryNewProjectile`, `TryNewDust`, `TryNewItem`) and handle `false`. These validate type ids and NaN, refuse instead of overwriting, keep reserve slots for vanilla (100 projectiles, 20 NPCs), and enforce server-only NPC and item spawns. `critical: true` only for a spawn that must happen, such as the boss itself.
2. **Tiles:** any computed, random or networked coordinate goes through `TileSafety.InWorld` / `TryGetTile` before `Main.tile[x, y]`.
3. **Every loop has a fixed cap.** No `while (!placed)` without an attempt counter, no recursion without a depth limit. That includes world generation, pathfinding and retry logic.
4. **No feedback loops:** an `OnHit` that spawns a projectile that triggers `OnHit` again, or an `OnKill` that spawns copies of itself, needs a generation counter or a cooldown. Exponential spawns are a crash.
5. **Math:** use `SafeNormalize(Vector2.Zero)`, `MathSafety.SafeDivide`, and check `MathSafety.IsFinite` before using computed positions or velocities. `Main.rand.Next(n)` needs `n > 0`, and `Next(min, max)` needs `max > min`, otherwise it throws.
6. **Logging:** only through `Core/Safety/SafeLog`, which reports each key at most 3 times. Never log per tick, and never interpolate strings in a hot path: use the `Warn(key, format, arg)` overloads.
7. **Network:** packets inherit `CogpunkPacket`. `Receive` reads exactly what was written and **validates every index** (player < `Main.maxPlayers` and active, npc < `Main.maxNPCs` and active, tile coordinates in world) before using it. `PacketRegistry` catches exceptions and drops the packet.
8. **World generation:** passes inherit `SafeGenPass`, which catches exceptions so world creation continues, and are inserted with `GenPassUtils.InsertAfter`, which falls back to appending if the anchor pass is missing.
9. **Save data:** read `TagCompound` keys with `ContainsKey` or `Get*`, which return defaults. Never assume a key exists. Older worlds and players must load. Save by name, never by numeric id (as `WorldFlagSystem` does).
10. **Assets:** content inherits `Core/Templates` bases (`CogpunkItem`, `CogpunkNPC`, `CogpunkProjectile`, `CogpunkTile`, `CogpunkWall`, `CogpunkBuff`), whose missing-texture fallback means missing art never blocks loading. Never touch `Texture2D` or `.Value` on a dedicated server (`if (!Main.dedServ)`).
11. **Drawing:** every `SpriteBatch.End()` is matched by a `Begin()` that restores the previous state, even on early return. An unbalanced Begin/End throws every frame.
12. **Unloading:** set static fields to null and clear static collections in `Unload` (`CogpunkMod.Unload`, `ModSystem.Unload`). Reset per-world state in `ClearWorld` / `OnWorldUnload`.
13. **Cross-mod:** only through `CrossMod.TryCall` (try/catch, optional). Never a hard dependency.
14. **No IL edits or detours without a fallback.** If one is unavoidable, wrap the edit in try/catch and log once, so a vanilla or tModLoader update disables the feature instead of crashing the game.
15. **Catch at boundaries, not everywhere.** Use try/catch around packet handlers, world-generation passes, save-data loading, cross-mod calls and IL edits. Never use it inside per-tick loops (exceptions are slow, and swallowing them hides bugs). Fix the root cause instead.

Verify: list each risk this change touches (spawns, loops, indices, tiles, NaN, network, save data, assets, drawing) and how it's guarded. When a vanilla method's behavior matters, decompile it and quote the relevant lines in the report. Then stress-test the worst case, for example a boss attack with the projectile array nearly full, or worldgen on a small and a large world.

### D1: Optimization

**Hot paths** are everything that runs every tick or every frame: `AI`, `PreAI/PostAI`, `Update*`, `PostUpdate*`, `UpdateEquip`, `UpdateAccessory`, `UpdateArmorSet`, `ModifyHit*`, `OnHit*`, `PreDraw/PostDraw`, `FindFrame`, `AnimateTile`, `NearbyEffects`, `ModSystem.PostUpdate*`, UI `Draw`/`Update`.

MUST:
1. **Zero heap allocations in hot paths.** No `new` of classes, arrays or lists, no LINQ, no lambdas or closures, no string concatenation or interpolation, no `params` calls, no boxing. Preallocate in `SetStaticDefaults`/`Load` and reuse.
2. Iterate entities with the allocation-free iterators `foreach (NPC npc in Main.ActiveNPCs)`, `Main.ActiveProjectiles`, `Main.ActivePlayers`. Compare ranges with `Vector2.DistanceSquared(a, b) < r * r`.
3. **Assets:** request once and cache an `Asset<Texture2D>` in a static field during `Load()`/`SetStaticDefaults()`, inside `if (!Main.dedServ)`. Set statics to `null` in `Unload()`. Use `.Value` when drawing. Never use `AssetRequestMode.ImmediateLoad` inside update or draw.
4. **Visual-only work runs on clients only:** dust, gore, particles, screen shake, telegraph drawing and sound go inside `if (!Main.dedServ)`. Throttle dust with `Main.rand.NextBool(n)`, at most about 3 dust per entity per tick unless it's a one-shot burst.
5. **Drawing:** don't `End()`/`Begin()` the `SpriteBatch` per entity. If you change the blend state, restore the exact previous state. Group additive glows together.
6. **Globals:** every `GlobalNPC`/`GlobalItem`/`GlobalProjectile` overrides `AppliesToEntity` to narrow its scope. Use `InstancePerEntity => true` only when it actually stores per-entity data.
7. **Netcode:** set `netUpdate = true` only when state changes, never every tick. Packets carry the minimum: `byte` enums, `WriteFlags` for booleans, no strings.
8. Every projectile has a finite `timeLeft`. Keep boss hostile projectiles at **≤ 100 alive per boss** and `extraUpdates ≤ 2` unless the change report justifies more.
9. World generation uses bounded loops and `WorldGen.genRand`. Tile per-frame hooks are O(1) and allocation-free. Use `ModTileEntity` only for real per-tile state.
10. Cache config objects (`ModContent.GetInstance<T>()`) instead of looking them up repeatedly in hot paths.

Verify: review each touched hot path line by line against 1–10. For new systems that touch many entities, and for every boss, profile a stress scenario with Visual Studio Diagnostic Tools (CPU + .NET Object Allocation) and note the result in the report.

### D2: Co-op compatibility

| Code | Runs on | Guard / owner |
|---|---|---|
| NPC AI decisions, spawning NPCs or hostile projectiles, drops, tile and world changes, downed flags | **Server** (or singleplayer) | `if (Main.netMode != NetmodeID.MultiplayerClient)` |
| `ModSystem.PostUpdateWorld` | Server or singleplayer only | — |
| Player weapons (`Shoot`), held-projectile input, keybinds (`ProcessTriggers`), UI, camera | **Owning client** | `Projectile.owner == Main.myPlayer`, `player.whoAmI == Main.myPlayer` |
| Dust, gore, sound, drawing, `FindFrame` | Clients | `!Main.dedServ`. No gameplay logic here. |

MUST:
1. **Never** use `Main.LocalPlayer` / `Main.myPlayer` in NPC AI, world logic, or tile logic. Use `NPC.TargetClosest()`, `NPC.HasValidTarget`, `Main.player[NPC.target]`.
2. **Synced state:** `NPC.ai[0..3]` and `Projectile.ai[0..2]` are synced automatically. `localAI[]` is **not** synced, so use it only for client-local, visual, or deterministic counters. Never index past `[3]`. Put extra state in `SendExtraAI(BinaryWriter)` / `ReceiveExtraAI(BinaryReader)`, written and read in the same order. Set `netUpdate = true` when state changes.
3. **Gameplay randomness** is rolled on the server (NPCs) or by the owner (player projectiles), stored in synced state, and then synced. Visual randomness can be local.
4. **ModPlayer** fields that other clients can see (auras, visible Pressure effects, set-bonus visuals) need `SyncPlayer` + `CopyClientState` + `SendClientChanges`, plus a `CogpunkPacket` subclass (`Core/Networking`). The server relays it to the other clients with `ignoreClient: sender`.
5. **World flags** go through `Core/Systems/WorldFlagSystem`, which saves by name and syncs on `WorldData`. Register the flag in `Load()`. Boss kills use `NPC.SetEventFlagCleared(ref WorldFlagSystem.Flag(id), -1)` in `OnKill`. For other changes made on the server, call `NetMessage.SendData(MessageID.WorldData)`.
6. **Boss summon items:** in singleplayer use `NPC.SpawnOnPlayer(player.whoAmI, type)`. A multiplayer client sends `NetMessage.SendData(MessageID.SpawnBossUseLicenseStartEvent, number: player.whoAmI, number2: type)`. Set `NPCID.Sets.MPAllowedEnemies[Type] = true`.
7. **Chat:** use `Main.NewText` in singleplayer and `ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key), color)` on the server.
8. **Items:** use `ModifyWeaponDamage` and similar hooks instead of mutating `Item.damage`. Call `Item.NetStateChanged()` after behavior-affecting changes. Custom data goes through `ModItem.NetSend`/`NetReceive`.
9. **Tile entities** are server-owned. Sync them with `MessageID.TileEntitySharing`.
10. **Design bosses for groups:** retarget at the start of every attack, scale health with vanilla scaling plus `ApplyDifficultyAndPlayerScaling(int numPlayers, float balance, float bossAdjustment)`, give per-player loot via `ItemDropRule.BossBag` (Expert and Master only, D3 rule 0), and use `MasterModeDropOnAllPlayers` for pets. **Co-op loot (user, 2026-11-05b: "boss bags should drop for every player like default terraria does"):** `BossBag` makes one item on the server and sends it as an instanced item to every player whose `npc.playerInteraction` is set (decompiled `CommonCode.DropItemLocalPerClientAndSetNPCMoneyTo0`), set when that player strikes the NPC (`NPC.PlayerInteraction`, credited to `realLife` for linked parts; it skips a player already equal to `lastInteraction`). So: never spawn a boss's loot directly (`Item.NewItem`, `TryNewItem`: one shared item), never write `lastInteraction`/`playerInteraction`, link a multi-NPC boss's damageable parts with `realLife`, and finish a boss with `StrikeInstantKill` (`noPlayerInteraction: true` keeps the flags). `python -P tools/check_boss_loot.py` must exit 0.

Verify, using the test matrix in SETUP §8.7:
- [ ] **Singleplayer.**
- [ ] **Host & Play + a 2nd client** (`start-tModLoader.bat` → `localhost`).
- [ ] **Dedicated server** (`TerrariaServer` profile + 2 clients) whenever server-side logic changed.

Check that both clients see the same positions, frames, attacks and phases. There should be no duplicate projectiles or drops and no rubber-banding. A player joining mid-fight gets the current state, and a player leaving or dying doesn't break the fight.

### D3: Balance

MUST:
0. **Expert first (user directive, 2026-10-27).** Cogpunk is meant to be played on **Expert**, so every stat and number we define (and every number the user gives) is the **Expert value**: what a player sees in an Expert world. Compare it with the anchor's **Expert** stats (vanilla x2 life and contact damage for normal enemies; bosses per the wiki's Expert column). Classic and Master follow vanilla's ratios (decompiled `GameModeData`: enemy life and damage x1 / x2 / x3), so Classic gets half and Master 1.5x:
   - **NPCs:** call `SetExpertStats(life, damage, defense)` (`Core/Templates/CogpunkNPC`) in `SetDefaults`. It stores half in `SetDefaults` and snaps Expert onto the exact number in `ApplyDifficultyAndPlayerScaling` (`ExpertStats.Base` / `ExpertStats.Snap`). Defense isn't mode-scaled. Bosses with their own player scaling call `ExpertStats.Snap` in their override (see `TrashTr0m`).
   - **Hostile projectiles:** `ExpertStats.HostileProjectile(NPC, expertDamage)` (hostile hits are x2 in every mode, decompiled `Projectile.Damage`; odd numbers land on the next even one). **Known and open since 0.80.0:** the game multiplies such a hit by the mode once more (decompiled `CombinedHooks.ModifyHitByProjectile`, x1 / x2 / x3), so what is written as 100 takes 50 / 200 / 450 in Classic / Expert / Master (`tools/server-test --only hits`). The user decides whether to change it; until then don't correct single projectiles.
   - **Player-side numbers** (weapons, armor, accessories) aren't mode-scaled, and modded debuffs aren't in `LongerExpertDebuff`, so the written number is the number.
   - **Boss treasure bags drop only in Expert and Master:** `ItemDropRule.BossBag` (decompiled: `DropBasedOnExpertMode(DropNothing(), ...)`); Classic gets the bag's contents through `LeadingConditionRule(new Conditions.NotExpert())`. Never give a bag another source.
1. Every combat-relevant addition or change (weapon, ammo, armor, accessory, buff or debuff, enemy, boss) updates `docs/balance/*.csv` (schema in SETUP §8.8) **in the same change**. Fill in the target numbers **before** coding.
2. Choose a **vanilla anchor** of the same tier and role (table below) and copy its stats from terraria.wiki.gg.
3. **Weapons:** `eff_dps = damage × (60/use_time) × (1 + crit/100) × shots_per_use` must be within **±15%** of the anchor. Up to **+25%** is allowed only with a written trade-off in `tradeoff_note`, such as ramp-up, self-damage, ammo cost or Overheat risk. Count Mechanist Pressure bonuses at their **average** uptime (measured in playtest; assume 50% until measured).
4. **Armor:** total defense within ±2 of the anchor set, with a set-bonus value comparable to the anchor's.
5. **Enemies and bosses:** set life, defense and damage relative to the anchor's Expert stats (rule 0). Measure time-to-kill (TTK) in **Expert** with 1 player and tier gear (loadouts in `docs/balance/loadouts.md`), then check that Classic and Master stay playable, and test at least 2 players.
6. **Progression gates:** nothing beats the next vanilla gate's power, and recipes only use materials available at that tier.
7. **Hostile projectile damage** can end up scaled twice by game mode, so never pass `NPC.damage` blindly. Use `ExpertStats.HostileProjectile(NPC, expertDamage)` (rule 0) and **measure** the damage taken in Expert.
8. Vanilla stretches debuff durations on players in Expert and Master only for buffs in `BuffID.Sets.LongerExpertDebuff` (vanilla ones; modded buffs are not in it), so a modded debuff's written duration is its Expert duration.
9. **Crit by rarity (user rule, 2026-12-03, 0.15.0: "adjust all weapons from the mod to a base crit of 4% - 8% (depending on rarity). Artifact weapons should allways have 8% base crit"; every weapon had vanilla's 4% from 2026-10-23):** a weapon's base crit is 4% at White, +1% a rarity step (Blue 5, Green 6, Orange 7), 8% from Light Red up, and 8% for artifacts, Expert/Master items and modded rarities. `Core/Combat/RarityCrit` (a `GlobalItem` whose `SetDefaults` runs after the item's own, decompiled `GlobalLoaderUtils.SetDefaults`) sets `Item.crit` for every Cogpunk item that deals damage when used, so **no weapon sets `Item.crit`** (the player's Generic 4% is the White step: `Item.crit` = the rarity's crit - 4). The CSV's `crit` column is the rarity's number. Summon damage skips vanilla's crit roll (`SummonDamageClass.UseStandardCritCalcs` is false), so minions roll `Projectile.CritChance` (it starts from the item's crit, decompiled `Projectile.ApplyStatsFromSource`) themselves in `ModifyHitNPC` (`modifiers.SetCrit()`), and the summon item adds the hidden `CritChance` tooltip line back (see `MiceBot`/`MiceBotMinion`). Since 0.41.0 the minion's own roll runs only while `!Projectile.DamageType.UseStandardCritCalcs` (a Builder's summons deal Mechanist damage, which vanilla rolls), and a base crit the user sets apart from the rarity is declared through `Core/Combat/IFixedBaseCrit` (the Cogspring Crossbow's 8%; §3.21).
10. **Mechanist reach classes (user, 2026-11-24: "mechanist weapons should be balanced differently depending if it is a far ranged weapon or a close quarter one since he has access to both variety of weapon styles"):** the anchor is always the tier's **melee** anchor; a **close-quarter** Mechanist weapon (its hits within ~10 tiles: blades, flails, short sprays) sits at it, +-15% (rule 3); a **far-range** one (beyond ~20 tiles, or hitscan, homing or a piercing line) sits **10-25% under** it, its reach being its safety; in between, 5-15% under. Write the class in the CSV's `archetype` and the percentage against the melee anchor in `delta_pct`. First applied to the Jade Refractor (far-range, -12.4%); older far-range Mechanist weapons were balanced against ranged or magic anchors and are checked against this when next touched.
11. **Artifacts grow with the game** (user, 2026-12-29, 0.91.0: "The directive balancing for the artifact weapons should not be only a fixed anchor as they are suposed to evolve with game progression state (as their node upgrade material costs demonstrate)"; and 2026-11-26: "Artifacts should not be bound by normal balancing metrics, being able to be up to 80% better than other itens on its category"). An artifact (`Content/Artifacts`: once per world, the artifact tag) has **an anchor for each step of its research chain**, never one for good:
    - **The stage of a step** is the tier (table below) at which the last of that step's materials can first be had: Bones T3; Souls of Light or Night, Crystal Shards T5; a mechanical boss's souls, Hallowed Bars T6; Ectoplasm T7; what the Golem lets one get T8; Lunar Fragments T9; Luminite T10. The bare artifact's stage is where it is found, and a step is never earlier than the one before it.
    - **At every step** the artifact, with all that is researched up to there, stands between that stage's vanilla anchor of its class and role and **+80%** over it (weapons: effective DPS, a node's effects at their average uptime; accessories and armor: their bonuses' worth). Never hold a late step against the tier the artifact was found at, nor the bare artifact against the end of the game.
    - **Between two steps it stands still while the game goes on**: when the next step's materials come into reach it may be down to that stage's anchor, or up to 15% under. That is what the next node is for, and how much it must give follows from it: what the next stage's anchor has more. A chain whose last node takes T9 materials has to hold up at T9.
    - **Before a chain is coded**, each step gets its row in `docs/balance/artifacts.csv` (node, materials, stage, that stage's anchor, both numbers, the percentage), and after it the numbers are measured beside vanilla's (`tools/server-test --only anchors`). The artifact's own row in the class's sheet says `ARTIFACT` in `archetype` and compares it bare.
    - **+80% is a limit, with every extra caught and every skill used** (user, 2026-12-30, 0.96.0: "nerf it a bit so it does not pass the 80% limit"). Numbers the user sets are built as they are, measured, and reported with how far out they are and which of them makes it so; the user then says which gives way.
12. **Cut explosives explode (user, 2026-12-08: "if a projectile is explosive than destroying with any weapon skill still explodes it and deals damage (so the skill isnt too strong)"):** every weapon skill that destroys enemy projectiles cuts them through `Content/Mechanist/SkillCut` (`GunbladeSlash` does: the Bandit's Dream's and the Hellsparkler's slashes). A cut explosive blows up where it was cut with its full damage, and the blast always reaches the cutter; an explosion itself is never cut. A new Cogpunk hostile explosive implements `ICutDetonation` (its own blow-up) and its blast `IBlastProjectile`.
13. **Either ore (user, 2026-12-08: "Verify if theres other recipes require only one specifique ore and add the counterpart option"):** a recipe never names one ore or bar of a pair (Copper/Tin, Iron/Lead, Silver/Tungsten, Gold/Platinum, Demonite/Crimtane, Cobalt/Palladium, Mythril/Orichalcum, Adamantite/Titanium): use `Core/Systems/VanillaRecipeGroups` (Copper, Silver, Gold, Cobalt, Mythril, Adamantite), `RecipeGroupID.IronBar`, or `AltarRecipes.EvilBar` for Demonite/Crimtane.
14. **Grab attacks (user, 2026-12-24: "attacks like the trashtr0m suck and spit and horacio grab slam should be called "grab attacks" and they render the boss invencible during the animation, they should also deal more damage than normal attacks"):** an attack that takes hold of a player overrides `BossNPC.Grabbing` (true from the catch to the end of its animation, from synced state: the base makes the boss untouchable and gives it `GrabSheen` to draw), deals `GrabAttack.Damage(its hardest normal hit)` (x1.5) and strikes with `GrabAttack.Strike` on the held player's own client (undodgeable, so no parry either). The reach before it (a suction, a leap) can miss: the boss stays vulnerable there and it is telegraphed like any other attack. Two hold somebody without being invincible, by the user's own words: the rouba-brisa (0.75.0) and the Blob (0.79.0, "the player can still attack and damage him from the inside"). **Nothing else hurts whoever is held** (user, 2026-12-28: "during grab attacks animation players should not be able to be damaged by other stuff outside of the grab untill the grab ends (so it does not feel unfair)"): whatever carries them calls `GrabAttack.Hold(player)` every tick (their own client at least); `GrabGuard` then lets no blow through but `GrabAttack.Strike`'s, and holds burns, poisons and breath; a loss written straight into `statLife` asks `GrabAttack.Holds` first. A hit in several parts passes `share`, a current `HitElement.Electric`. Play every grab once in a slow motion (`--only grabs`).

| Tier | Gate (already beaten) | Example anchors (pick the same class or role) | Boss anchor | Initial TTK target |
|---|---|---|---|---|
| T0 | nothing | Gold/Platinum Broadsword · Wand of Sparking · Finch Staff | King Slime · Eye of Cthulhu | 60–90 s |
| T1 | Eye of Cthulhu | Light's Bane / Blood Butcherer · Musket / The Undertaker · Vilethorn / Crimson Rod | Eater of Worlds / Brain of Cthulhu | 60–120 s |
| T2 | Evil boss | Blade of Grass · Bee's Knees · Space Gun · Hornet Staff | Queen Bee · Skeletron | 90–120 s |
| T3 | Skeletron | Muramasa · Handgun · Water Bolt | Deerclops | 90–150 s |
| T4 | Pre-WoF endgame | Night's Edge · Phoenix Blaster · Imp Staff | Wall of Flesh | 90–150 s |
| T5 | Wall of Flesh | Breaker Blade · Clockwork Assault Rifle · Laser Rifle · Spider Staff | Queen Slime · first mech boss | 120–180 s |
| T6 | Mechanical bosses (all four since 0.87.0) | Excalibur · Megashark · Optic Staff | Plantera | 120–180 s |
| T7 | Plantera | Terra Blade · Venus Magnum · Pygmy Staff | Golem · Empress of Light | 150–210 s |
| T8 | Golem | Stynger · Razorblade Typhoon · Tempest Staff | Duke Fishron · Lunatic Cultist | 150–240 s |
| T9 | Lunatic Cultist | Daybreak · Vortex Beater · Nebula Arcanum · Stardust Dragon Staff | Moon Lord | 180–300 s |
| T10 | Moon Lord | Meowmere · S.D.M.G. · Last Prism · (ceiling: Zenith) | — (superboss) | 240–360 s |

Anchor names are examples. Always confirm each one's tier and current stats on the wiki. TTK targets are starting values to be tuned in playtests.

**Attack-pattern fairness** (bosses and minibosses):
- Every damaging attack has a visible telegraph, plus an audible one when possible: **≥ 30 ticks** at T0–T4, **≥ 20 ticks** at T5–T8, **≥ 12 ticks** at T9–T10.
- Every attack can be dodged with tier-appropriate mobility. T0–T4 attacks must be dodgeable **without wings**. T5 and up can assume wings.
- No unavoidable or off-screen damage without an on-screen indicator. Turn off contact damage during spawn and phase transitions (`NPC.damage = 0` / `dontTakeDamage`, as in ExampleMod).
- In multiplayer, spread targeted attacks across players, either by cycling targets or by aiming volleys at each nearby player, so co-op adds pressure rather than guaranteed deaths.
- **Two that attack at once must never leave no way out** (user, 2026-12-29: "it should be harder to dodge when they both are attacking but not impossible"): one of them fills the screen at a time, both give more warning than one alone, and whatever is aimed asks `Core/Combat/WayOut` first (§3.56). Measure it (`tools/server-test --only fair`), with one and with both.
- Boss projectiles set `cooldownSlot = ImmunityCooldownID.Bosses`. Bosses despawn when there's no valid target (`NPC.EncourageDespawn`, as in ExampleMod).
- Color-code by allegiance: **hostile** effects use the Ember and Steam ramps, **friendly** effects use Brass and Aether. Players must be able to read the screen in a 4-player fight.

### D4: Pixel art

MUST:
1. Draw at **1×** and export **200% nearest-neighbor**. Every 2×2 block must be uniform, and dimensions must be even. Never enlarge with `Item.scale` / `NPC.scale` (it creates mixels).
2. Use only colors from `art/palettes/cogpunk.gpl`. A new color counts as a palette change, which must be justified and listed in the report.
3. Light comes from the **top-left**. Use 3–5 shades per material ramp (items, tiles, small props); detailed mobs and bosses use the long ramps (rule 18). The outline is ramp index 0 (the darkest shade of that material). Selective lighter outlining on the lit side is allowed, but no pure-black outlines.
4. Banned: pillow shading, banding, gradients, filters, soft brushes, blur, high-contrast orphan pixels (noise), and jaggy lines (keep line steps consistent). One-shade texture pixels in a part's own space are allowed (vanilla's texture, rule 18).
5. Color caps per sprite: **items ≤ 16, enemies ≤ 32, bosses ≤ 48**.
6. **Terrain sheets** are generated from `art/templates/terrain_exposure.json`, which records which sides of each of the 240 standard frames are exposed (see `tile_frame()` in `art/scrap/make_scrap_art.py`). Never copy vanilla or template pixels.
7. **Seamless blocks (the clump look of vanilla ores and stone).** Tiles of the same block must merge into one clump with no visible grid:
   - No per-tile bevel, seam or border. Outlines only appear on exposed sides, which is the clump's perimeter, and the exposure table already handles that.
   - Details (cogs, rivets, plates) sit at least 1 px inside the tile.
   - Tile edges are plain background texture with the same brightness as the interior, so every variant can sit next to every other.
   - Rim shading on exposed edges stays in the block's own ramp.
   - `python -P tools/check_tile_seams.py <sheet>` must pass (seam ratio ≤ 1.25, edge bias ≤ 0.06). Then preview a mass with `tools/sim/terrain.py`.
   - Applies to every block sheet. Rusted Scrap went from seam ratio 3.25 to 0.71 under this rule.
8. Follow the sheet specs and orientation rules in SETUP §8.4: vertical sheets with equal frames and 2 px padding; tiles on an 18 px stride; walls on a 36 px stride; armor Head/Legs 40×1120 and Body 360×224; NPCs face left; arrows point up; swords and staffs point top-right; guns point right.
9. **No semi-transparent pixels.** Glows go in a `_Glow` texture with additive drawing. Fades happen in code.
10. **Animation:** time frames in game ticks (60 per second), keep volume consistent (no popping), use smears for swings, add anticipation frames before telegraphed attacks, and give small mobs 2–4-frame idle loops.
11. Readability: the silhouette must read at 100% zoom on both dark (cavern) and light (sky) backgrounds.
12. Commit the source (`.aseprite`, or the generator script under `art/`) at `art/<same path as Content>/` and the 2× PNG next to its `.cs`. AI-generated art (SpriteCook and similar) is **concept only** and must be redrawn or cleaned up.

**Art direction for detailed entities (user rule, 2026-10-26).** Applies to bosses, minibosses, detailed mobs and the weapons the user names. Full write-up: `docs/design/art-direction.md`.

13. **Three-quarter view.** Bodies are drawn side-facing and turned towards the viewer (facing left, D4 rule 8): front and near side both visible, top faces lit. Only bosses that are flying heads (Skeletron-like) may face the camera. **A face is in front of its shoulders** (user, 2026-12-26: "the face should be in front of the shoulder in perspective so it does not causes visual disruption"): no epaulette, pauldron or sleeve over a face, also when the head bows, turns or shouts; only a hand that does something there (a whistle, a salute) passes before it. Look at every move for it, not only at rest (§3.48).
14. **Multiplane layers.** Split the sprite into up to **three** layers (far / middle / near, e.g. far arm, torso, near arm). Each layer animates on its own and is drawn with `Core/Visuals/DepthLayers`: one SpriteBatch pass, a parallax shift of at most a few px snapped to the 2 px grid (vanilla's background formula, decompiled `Main.DrawSurfaceBG`), and the far layer baked one ramp step darker. Never rotate or scale these sprites at runtime: render every pose from a generator (rigged parts and two-bone IK, see `art/bosses/trashtr0m/rig.py`), so each frame stays clean pixel art. (One user-made exception, 2026-10-29: Tar Tyrant shrinks 1% per 2% of its life, like vanilla's King Slime, so its layers are drawn at that scale with the game's point sampling and the top-left snapped to whole pixels; its hit strips, AI points and the vent overlay on its back scale with it.) The generator writes the rig data (cell sizes, origins, contact and emitter points) to a `*RigData.cs` file that the AI and drawing read, so art and code can't drift apart. **Weathering must not flicker (user, 2026-10-28):** rust, grime and decals live in each part's own space. Place a moving part by its transform (`Xf.pose(0, (0, 0), joint)` for a part that rides a joint), never by baking the pose into its shape's coordinates; give a part that stretches with the pose a fixed `seed=`; pass the part's transform to `grime(..., xf=...)`. Check it by rendering consecutive frames side by side (Trash-Tr0m's rust swam and re-rolled every frame before this).
15. **Every boss gets a themed death cinematic** that locks the camera like its intro: inherit `Core/Templates/BossNPC` (dying state, death length, finishing strike on the server) and request the camera through `Core/Visuals/CinematicCamera`.
16. **Metal Slug-level detail**: chunky ramp-0 outlines, dense mechanical detail (rivets, plates, hoses, pistons, hazard stripes, weld beads), strong 1 px edge highlights, cast shadows between parts, little or no grime noise on large plates. Big plain areas get panel seams, a part or a decal.

17. **Stable pixels: no colour flicker between frames (user, 2026-10-29; Trash-Tr0m's rust and Tar Tyrant's shading both "changed colour" between frames).** A generator must not let a part's colours crawl over it as it moves:
   - Light each part in its own space: `fixed=True` on `rig.py`'s `face`/`dome`/`cyl` for parts that only wobble (bodies, skulls, plates, rigid bones), `snap=45` for limbs and spin frames (the light follows big turns in 45-degree steps, never small ones). A mass built as a union of posed shapes is shaded with a dome evaluated in its own space (`space_dome` in `art/bosses/tartyrant/make_tartyrant_art.py`), never in rig space.
   - Subtle loops (idle, walk, breathing) move parts by **whole pixels** only (integer offsets); fractional scales and small rotations are for big, deliberate moves, and a lean that turns a whole mass is replaced by an offset where it can be.
   - Highlights, gloss, rust and decals live in the part's space; nothing is derived from the per-frame silhouette.
   - A shake alternates 0 and 1 px, not -1 and +1 (a 2 px jump reads as flicker).
   - Finish each canvas with a despeckle (no lone pixels) and, optionally, a selective outline on the lit side.
   - Check it: `python -P tools/check_flicker.py <RigData.cs> <layer base> --report <deforming sequences>` must exit 0 (packed atlases and, since 2026-11-03, grid sheets; walk and flap cycles are judged at the non-loop limit): loops under 0.5% flashing pixels per frame triple, other sequences under 1.5%; melts, rises and death slumps that deform the whole sprite are reported, not judged. It measures plane by plane (occlusion is not flicker) and tells motion from flicker (a colour that moved a pixel is motion).

18. **Vanilla's detail density (user, 2026-11-05: "not matching the necessary pixel art detail quality, Metal Slug level"; measured in `docs/design/pixel-art-study.md`).** Detailed mobs and bosses:
   - Are built in vanilla's chunky proportions: about 2.5 heads tall, limbs 3+ art px, big hats, boots and guns.
   - Use the long ramps (`steel` 9, `gilt` 10, `hide` 7, `crimson`, `denim`, `ghost`, `oak`, `ivory` 6) over most of their length, with band-edge dither and part-space texture (`rig.texture`).
   - Finish each canvas with `westbots.finish` (`soften_orphans` keeps one-shade texture, `selout` lightens the lit outline).
   - Draw small props as one outlined silhouette with their parts shaded inside it, sized to whole pixel rows.
   - Check: `python -P tools/check_detail.py <RigData.cs> <layer base> --frames 0,...` must exit 0. Hard limits, for new or redrawn sprites (the Beat-Boxer, Cogtuna and Coghawk the user approved before this rule have 14-17 colours): interior L* at least 30, thin pixels at most 3%, no black outlines, at least 18 colours. Its warnings (median L*, edge density, cluster size, neighbour contrast) are vanilla's middle half; get as close as the design allows.
19. **Sprite quality, the 2026-11-23 study (user: "our most impactfull problem ... sprite quality and animation"; measured in `docs/design/sprite-quality-study.md` against vanilla, Calamity, Thorium and Lunar Veil).** Every sprite, prop or effect follows the `cogpunk-pixel-art` skill (`.claude/skills/cogpunk-pixel-art/SKILL.md`): load it before drawing. Its numeric band for detailed entities: edge density at least 0.55 (aim 0.60-0.75), patches at most 3.5 px (aim 2-3), neighbour dL* 16-30, 20-45 colours (bosses up to 60), each material over at least 4 steps of its ramp with no colour on more than half of it, a small highlight, a selective outline from the sprite's own ramps.
20. **The 2x rule holds for every solid sprite** (verified 2026-11-23: Calamity's bosses, items, projectiles, tiles and UI are all strict 2x exports; so are Thorium's and Lunar Veil's). No 1x detail on a sprite, whatever a big mod seems to do: its 1x pixels are effect textures (rule 21).
21. **Effects (glow, bloom, trails, smoke, particles)**: glow and bloom textures may be 1x gradients, opaque on black, drawn with additive blending (black adds nothing; Calamity's bloom set works this way). Translucency by semi-transparent pixels only for a translucent material (jelly, glass) and only on it. Batch effects by blend state (never Begin/End per particle), pool them (fixed capacity, no allocation per tick), and prefer a pixelated pass for soft curves: draw into a half-size render target, then back at 2x with point sampling, so the effect sits on the sprites' 2x2 grid (Calamity's `PrimitivePixelationSystem`; vanilla 1.4.4's `VertexStrip` for trails).
22. **Animation quality**: ease in and out (never linear), anticipation before a big move and follow-through after it, rotating parts at most about 25 degrees a frame (more in-betweens otherwise; vanilla's Demon beats in 5 drawn in-betweens), seamless loops (the last frame next to the first on the proof sheet), small motion stays small. "4 great frames beat 12 mediocre ones": add frames only where the motion needs them.
23. **Ground contact (user, 2026-12-22: "verify if the mod sprites are properly toutching the ground and not have that "floaty" feel (for the ground fixed or waling sprites)")**: every planted frame of a walker (NPC with gravity, walking minion, pet or sentry) ends **2 px under its hitbox**, vanilla's bite (every vanilla walker sheet, decompiled `Main.DrawNPCDirect`); a ground-standing object tile's bottom row ends on the block's top edge or 2 px into it. `python -P tools/check_grounding.py` must exit 0; after drawing or redrawing a walker run it with `--write` (it regenerates `Content/Visuals/GroundContactData.cs`, the px per frame; §3.29). A new walker's draw adds `GroundContact.Sink` (§3.29).
24. **Armor walks like Terraria's (user, 2026-12-24: "update our mod armors walking animations so they match base terraria armor walk animations quality (robes should be compared with robes) and dont feel disruptive")**: legs, sleeves and robe skirts are painted through `art/templates/walkkit.py` (which leg, part and light each pixel of every frame is), never shaded anew from each frame's outline. `python -P tools/check_armor_walk.py` must exit 0: it measures how much a sheet jumps, crawls and pumps through the 14 walk frames against the steadiest three quarters of vanilla's own (§3.37).

Verify: `python -P tools/check_sprite.py <png...> --palette art/palettes/cogpunk.gpl --max-colors <cap>` must exit 0, for generated animations `tools/check_flicker.py` (rule 17), for detailed mobs `tools/check_detail.py` (rule 18), and for armor `tools/check_armor_walk.py` (rule 24). Then check a 2× preview over dark and light backgrounds. For animated sprites, also make the D5 GIF.

### D5: Visual proof (GIF)

**Applies to** any feature or fix with a visible result.
- **A GIF is mandatory when anything moves:** animated sprites, projectiles, held-weapon motion, AI and attack patterns, boss phases, tile animations, dust or particle effects, UI animation.
- Static visuals need a PNG image instead.
- Purely non-visual changes (numbers, netcode) should say "no visual component" and give the test evidence.

**In-game capture is not required.** Build the proof from the animation frames or from the most efficient simulation that shows the behavior.

MUST:
1. **Pick the cheapest method that shows the behavior:**
   - **Animated sprites** (items, projectiles, NPCs, tiles, glows): `python -P tools/sheet2gif.py <sheet> --frames N --ticks T --contact <tmp.png>`, using the same frame count and ticks-per-frame as the code.
   - **Motion and behavior** (projectile paths, attack patterns, boss phases, telegraphs, dust bursts): an offline simulation, for example a Python/Pillow script that composites the real sprites over a plain or biome-colored background. It replays the AI's timing and math tick by tick (60 ticks = 1 s), using the same constants as the C# code.
   - **Blocks:** `tools/sim/terrain.py` assembles real tile frames with Terraria's framing (from `art/templates/terrain_exposure.json`). Use it to show a new block in context.
   - **Static visuals:** a PNG of the sprite at 2× zoom over dark and light backgrounds. Compose several related sprites into one sheet when that's clearer.
   - In-game capture (`tools/record-gif.ps1`, ScreenToGif) is optional. Use it only when a simulation can't represent the behavior faithfully.
2. **Deliver it:** show the GIF or PNG in the response (send it to the user as a file) **and/or** save it to `docs/media/YYYY-MM-DD_<area>-<feature>[-fix].gif|png` (Git LFS for GIFs). Mention the path or attachment in the report.
3. **Specs:** ≤ 10 s, ≤ 10 MB, nearest-neighbor scaling only, looping forever. Use ticks-per-frame values that are multiples of 3 (or 25/50 fps) so timing is exact. For fixes, show the fixed behavior. A `…-before` image is optional.
4. **Faithful:** simulations reuse the real textures and the real constants (speeds, timers, frame counts, telegraph durations). Say in the report that it's a simulation and what it leaves out, such as lighting, tile collision or netcode.
5. **Self-review:** open the contact sheet or PNG with the Read tool and confirm it shows the claimed behavior before reporting.
6. **Clear outdated proofs (user, 2026-10-28: project size).** When a fix or update changes a model, sprite or animation, delete every `docs/media` GIF/PNG that shows the old version (whatever its date), fix any doc that links to one, and regenerate only the proofs the change needs (the sims under `tools/sim/` re-render from the real sheets). Proofs of things the change didn't touch stay. List what was deleted in the report.

Simulation scripts are throwaway unless reusable. Reusable ones go in `tools/sim/`.

---

## 2. Workflow for every task

1. **Classify** the task: content type, tier (T0–T10), archetype (Gunsmith / Brawler / Tinker / vanilla class), and which directives apply.
2. **Context:** read `docs/design/content-overview.md` and the existing code in the area. Check terraria.wiki.gg for **vanilla name collisions**: vanilla already has *Cog*, *Steampunk Boiler*, *Tinkerer's Workshop*, *Steampunk* armor and wings, and *Clockwork Assault Rifle*. Check too whether vanilla already has an item that does the job, and use that one (user, 2026-12-26: "There was no need to create a new item that does the same thing").
3. **API lookup:** open the matching ExampleMod 1.4.4 file (§2.1).
4. **Balance first (D3):** pick the anchor and write the target row in the CSV.
5. **Implement** with the patterns in §3. Add localization for en-US and pt-BR. No hard-coded player-facing strings.
6. **Art (D4):** draw in `.aseprite`, export, then run `check_sprite.py`.
7. **Build:** `dotnet build` must give **0 errors and 0 new warnings**. Then `python -P tools/check_textures.py` and `python -P tools/check_effects.py` (missing art and a shader nobody built make no noise; §3.49), then *Build + Reload*.
8. **Test:** the D2 matrix, plus D3 measurements (DPS Meter, Target Dummy, `CogBal-*` worlds).
9. **Visual proof (D5).**
10. **Report** using the §6 template.

### 2.1 ExampleMod reference map (branch `1.4.4`, paths verified)

| Need | File |
|---|---|
| Mechanist damage class | `Content/DamageClasses/ExampleDamageClass.cs` |
| Steam Pressure resource + bar | `Common/Players/ExampleResourcePlayer.cs`, `Common/UI/ExampleResourceUI/` |
| Vent hotkey | `Common/Systems/KeybindSystem.cs`, `Common/Players/ExampleKeybindPlayer.cs` |
| Armor and set bonus | `Content/Items/Armor/`, `Common/Players/ExampleArmorSetBonusPlayer.cs` |
| Boss: phases, minions, loot, netcode, despawn | `Content/NPCs/MinionBoss/MinionBossBody.cs` |
| Boss summon item / treasure bag | `Content/Items/Consumables/MinionBossSummonItem.cs`, `MinionBossBag.cs` |
| Worm enemy | `Content/NPCs/ExampleWorm.cs`, `Content/NPCs/Worm.cs` |
| Downed flags + sync | `Common/Systems/DownedBossSystem.cs` |
| Boss Checklist / cross-mod | `Common/Systems/ModIntegrationsSystem.cs` |
| Packets | `ExampleMod.Networking.cs` |
| Biomes, backgrounds, water | `Content/Biomes/`, `Common/Systems/ExampleBiomeTileCount.cs` |
| Ore + world-gen pass | `Content/Tiles/ExampleOre.cs` (`ExampleOreSystem`, `ExampleOrePass`) |
| Animated tile / glowmask tile | `Content/Tiles/ExampleAnimatedTile.cs`, `ExampleAnimatedGlowmaskTile.cs` |
| Animated item | `Content/Items/ExampleSoul.cs` |
| Held / swing / homing / animated projectiles | `Content/Projectiles/ExampleHeldProjectileWeaponProjectile.cs`, `ExampleCustomSwingProjectile.cs`, `ExampleHomingProjectile.cs`, `ExampleAdvancedAnimatedProjectile.cs` |
| Sentries (Tinker) / minions | `Content/Projectiles/Minions/ExampleSentry.cs`, `ExampleSimpleMinion.cs` |

---

## 3. Implementation patterns

### 3.0 Architecture (decided 2026-10-20)

The structure was chosen after comparing Calamity (type-based, 60+ top-level folders), Starlight River (`Core/` + type-based `Content/`) and Spirit Reforged (feature-based `Content/<Feature>/`):

- **`Core/`** is the engine, with no player-facing content. It contains `Networking/` (`CogpunkPacket`, `PacketRegistry`), `Safety/` (`SafeSpawn`, `SafeLog`, `TileSafety`, `MathSafety`, `SpawnBudgetSystem`), `Templates/` (abstract bases, `StateMachineNPC`, `BossNPC`, `GridWalkerNPC`, `TextureFallback`), `Systems/` (`WorldFlagSystem`, `CrossMod`, `NPCHaste`, `SlowMotion`), `Events/` (`CogpunkInvasion` and its director, spawn rules, progress bar; see §3.9), `WorldGeneration/` (`SafeGenPass`, `GenPassUtils`), `Visuals/` (`AnimatedEquip`, `DepthLayers`, `CinematicCamera`, `FrameBurst`), `UI/` (`BiomeTitleSystem`, `BossTitleSystem`), `Hooks/` (`SceneOverlayRegistry`: the one reflection touch; `SlowMotionHooks`: the `On_` detours behind `SlowMotion`; see §3.8) and `Configs/`. When a new cross-cutting mechanic is needed (UI framework, particles, primitives), add `Core/<Area>/`.
- **`Content/<Slice>/`** holds one folder per cohesive piece of content: a biome (`Content/Foundry/`), a boss (`Content/Bosses/Boilerheart/`), the class (`Content/Mechanist/`), a shared material set (`Content/Materials/`). Inside a slice, use type subfolders as needed: `Items/`, `Tiles/`, `Walls/`, `NPCs/`, `Projectiles/`, `Buffs/`, `Biome/`, `WorldGen/`, `Gores/`, plus the slice's own `ModSystem`/`ModPlayer` at its root. A slice must not depend on another slice's internals. Shared code moves to `Core/`.
- **`Assets/`** holds only shared assets (placeholder, shared effects, sounds, music). A content texture sits next to its `.cs`.
- A tiny boilerplate companion class may share a file with its main class (a placed tile and its item). Two or more companions means split the file.

### 3.1 Files, namespaces, assets
- Class name = file name = texture name, and the namespace mirrors the folder (`Cogpunk.Content.Items.Weapons.Mechanist`). If they don't match, you get a missing-texture exception.
- Equip textures need `[AutoloadEquip(EquipType.Head)]` with a `_Head` texture (and likewise `_Body`/`_Legs`). Gores go in any `Gores/` folder.
- **Armor that leaves skin bare, and capes** (the Tyrant set, 2026-10-30; decompiled `PlayerDrawLayers` / `PlayerDrawSet`): vanilla draws the wearer's torso, arm and leg skin under armor (`ArmorIDs.Body.Sets.HidesTopSkin` / `Legs.Sets.HidesBottomSkin` default false) and never the shirt or pants, so transparent armor pixels show skin; hands are hidden for modded bodies unless `ArmorIDs.Body.Sets.HidesHands[Item.bodySlot] = false` (ExampleMod 1.4.4's ExampleRobe). A female wearer's torso and shoulders come from rows 2-3 of the body sheet (`CreateCompositeData`: Y += 2 when not Male): a bra goes there, no extra texture. A real cape is a back equip: `EquipLoader.AddEquipTexture(Mod, path, EquipType.Back, name: ...)` in `Load()` (clients only, a fixed path checked with `ModContent.HasAsset`), then `ArmorIDs.Body.Sets.IncludedCapeBack` and `IncludedCapeBackFemale` set to its slot in `SetStaticDefaults`; it is a 20-frame 40x56 strip drawn with the body frame behind everything (`DrawPlayer_10_BackAcc`, centred on the torso), so it carries the walk bob in its frames and animates per player frame. Preview: `tools/sim/armor_preview.py --back <cape> --skin --female`.
- Sounds: `new SoundStyle("Cogpunk/Assets/Sounds/Weapons/SteamVent")` with `.ogg`/`.wav`. Music: `MusicLoader.GetMusicSlot(Mod, "Assets/Music/<Name>")`.
- Never rename a released class without `[LegacyName("OldName")]`.

### 3.2 Mechanist class & Steam (built 2026-10-27, `Content/Mechanist/`)
- **Steam works like mana (user-set 2026-10-27), not the pressure-builds-up idea of the first README.** `MechanistDamage : DamageClass` inherits Generic in full (so its base crit is Generic's 4%) and nothing else. Items set `Item.DamageType = ModContent.GetInstance<MechanistDamage>();`; bonuses use `player.GetCritChance<MechanistDamage>() += 6;` etc.
- `SteamPlayer : ModPlayer` (owner-only state, like the local mana counter): `Steam`, `SteamMax` (= `BaseSteamMax` **0** + `SteamMaxBonus`: only gear grants a tank, user-set 2026-10-27), `SteamRegen` (10), `SteamCostMultiplier` (1). Gear adds to the bonus fields every tick (they reset in `ResetEffects`). The refill waits `RegenDelayTicks` (1.5 s) after the last Mechanist attack, then adds `SteamRegen` every `RegenIntervalTicks` (0.5 s).
- **Steam as mana** (the Serene Tear, Tar Tyrant's Expert item, 2026-10-29): `SteamPlayer.SteamAsMana` zeroes a mana cost the tank covers in `ModifyManaCost` (the true cost measured with the hook switched off) and takes the steam in `OnConsumeMana` (vanilla calls it with 0, decompiled `Player.CheckMana`); `OverheatImmune` makes `TriggerOverheat` a plain refusal; `SteamRegenMultiplier` scales each refill with the fraction carried over.
- **Steam containers** (`Content/Mechanist/Accessories/`) inherit `SteamContainer`: an accessory that adds `SteamCapacity`, one container worn at a time (`CanAccessoryBeEquippedWith`). Glass Container (+10, 10% of plain Wooden Chests via `GlassContainerPass`), Brass Container (+15, +4% mechanist damage; crafted at the Rust Polisher). World-gen chest loot uses `Core/WorldGeneration/WoodenChests.IsPlain`.
- **Only Mechanist weapons cost steam** (user, 2026-12-10, 0.36.0: "remove the steam cost for every weapon that isnt a mechanist class weapon"): a melee, ranged, magic or summon weapon's skill is free (the Jade Cursed Glaives' throw, the Bandit's Dream's slash, the Tar-Shower's charge, the Sheriff's Revolver's fan were made free); `ISteamSkill` is for Mechanist weapons' skills (the Hellsparkler's slash). A free skill needs another limit (one at a time, a recharge, a cylinder): say so in its balance row.
- **Every Mechanist weapon inherits `MechanistWeapon`**, sets `SteamCost`, and overrides `CanUseMechanist` (never `CanUseItem`, which is sealed). It pays in `UseItem` (once per use, decompiled `Player.ApplyItemTime`) and adds the "Uses N steam" tooltip line. Using one without enough steam **overheats** the player (`Overheat` buff mirrors `SteamPlayer.Overheated`): `noItems`, forced movement in `SteamPlayer.SetControls`, until the tank is full. A weapon that costs more than the whole tank (no gear) can't be used and doesn't overheat (`SteamPlayer.NoteNoTank`: a click and a "No steam tank!" hint, at most once a second; a red tooltip line).
- The gauge (`SteamGaugeSystem`, client-only) draws left of the hearts (`Main.screenWidth - 300`), hover shows the numbers; it only shows while steam matters (Mechanist weapon held, Mechanist gear, a tank that isn't full, an overheat).
- A *Vent* keybind, if added later, is a `ModKeybind` handled in `ProcessTriggers` (owner only), and its world effect is an **owner-spawned projectile**, not a direct NPC hit.
- **Permanent steam and the parry** (the steam dash until 0.71.0): the Jaeger's node (`ResearchNodes.Parry`, saved as `SteamDash` before; `ResearchPlayer.LoadData` renames it) adds +5 through `SteamPlayer.SteamMaxInnate` (re-added every tick in `PostUpdateEquips`; it alone doesn't keep the gauge up) and teaches the parry (`Content/Mechanist/Parry/`, §3.37). `ParryPlayer` keeps the old save slot (`[LegacyName("SteamDashPlayer")]`: the flag of characters that read the Cogpunker Manual of 2026-10-28). The Metal Wrench's older parry (`IParryWeapon`) is a weapon's right click, for a weapon to come.
- **Steam paid in mana, mana in steam** (the Serene Tear, 2026-11-12): with `SteamAsMana`, `CanPayAttack` lets mana pay a steam cost the tank can't, at `SteamPlayer.ManaPerSteam` (2) a steam through vanilla's item-less `Player.CheckMana(int)` (no mana hook: no loop with the steam-pays-mana hook); `Spend` remembers how a use was paid, `SteamForUse` halves a mana-paid use for the steam-counting bonuses (the Spring Gloves); `NoteAttack` also holds vanilla's `manaRegenDelay` and `OnConsumeMana` holds the steam refill, so neither refills while either is spent.
- **Mechanist reforges** (2026-11-12, `MechanistPrefix`): twelve `ModPrefix`es in the universal weapon category whose `CanRoll` is Mechanist weapons only, so they roll beside the 14 universal ones as the magic set rolls for spells (decompiled `PrefixLoader.Roll`); vanilla's magic set line for line with steam in mana's place (`docs/balance/prefixes.csv`). `Apply` sets `MechanistWeapon.PrefixSteamMultiplier`; every payment, check and tooltip asks `MechanistWeapon.ItemSteamCost(player)` (prefix and Combinator cost applied, vanilla's mana rounding), never `SteamCost` directly. pt-BR prefix names are masculine in parentheses: vanilla puts a "(...)" prefix after the name (decompiled `Item.AffixName`).
- **Rocket Boots on steam** (2026-11-12, `SteamRocketPlayer`): only `Player.rocketBoots == 1` (the Rocket Boots item; vanilla's last-equipped boots win). `PostUpdateRunSpeeds` runs just before vanilla's jump/wing/rocket code and keeps `rocketTime` full while the tank can pay the next 0.1 s (empty otherwise); `PreUpdateMovement` runs just after and pays 2 steam a 6-tick window of thrust (`rocketFrame`) or of the boots' wing-time bonus above `wingTimeMax`, cutting it when the tank is dry.

### 3.3 Weapons & projectiles
- Player projectiles are created in `Shoot` / `UseItem` on the owner. Any later client-side change goes through `if (Projectile.owner == Main.myPlayer) { …; Projectile.netUpdate = true; }`.
- Animated held weapons use `Item.noUseGraphic = true` + `Item.channel = true` + a held projectile with `Main.projFrames[Type] = n`.
- Projectile frames: `if (++Projectile.frameCounter >= T) { Projectile.frameCounter = 0; Projectile.frame = (Projectile.frame + 1) % Main.projFrames[Type]; }`
- **Trinkets and accessories:** every pre-Hardmode one that isn't a boss drop sets `CogpunkSets.ScrappyTrunkTrinket[Type] = true;` in `SetStaticDefaults`, so the Scrappy Trunks that replace 20% of Wooden Chests can hold it (`Content/Furniture/ScrappyTrunkLoot`). Exception: an accessory with its own user-set chest rate (the Glass Container, 10% of Wooden Chests) stays out of the set, or every trunk would hold one while the set is small.
- **Every enemy joins its groups** (0.85.0, `docs/design/enemy-groups.md`, `Core/Systems/CogpunkSets.Groups.cs`): `Mechanical`, `Undead`, `Naga`, `CogCultist`, `Spirit`, `Construct`, `Plant`, `Insect`, `Slime`, `Beast`, `Demon`. A cog cultist is a person, **a boss of the cult is a machine too** (user, 2026-12-28).
- **Mechanical enemies:** Cogpunk robots and machines set `CogpunkSets.Mechanical[Type] = true;` (the Metal Wrench's +50%; the Screwdriver's too until it was removed in 0.31.0; +10% from electricity (20% before 0.88.0) and no Tetanus since 0.85.0). **Mini-bosses** set `CogpunkSets.Miniboss[Type] = true;` (vanilla's event mini-bosses are listed; `CogpunkSets.IsBossOrMiniboss` also counts bosses, their parts and `ShouldBeCountedAsBoss`).
- **Custom swing curves** (the Metal Wrench's slam, 2026-11-05b; `Core/Combat/SwingPose`; the slam itself is shared since 0.31.0: `Core/Combat/SlamSwing` + `ISlamWeapon` + `SlamTrailLayer` (0.92.0: crescent, glint, copies, and `SlamArt` for the blow on the ground; 3.60), a weapon gives its `SlamShape` (grip, head, shaft, impact dust, `SlamLook`) and calls `TurnToCursor`/`Pose`/`Hitbox`/`Hits` from its hooks: the Metal Wrench, the Macuahuitl and the Jade Macuahuitl): keep `useStyle = Swing` (it stays true melee: flasks, Magma Stone, melee speed) and override `UseStyle` (runs after vanilla's, decompiled `ItemCheck_ApplyUseStyle`; the composite arms are reset just before it, so `SwingPose.Apply` there holds for the tick's drawing), with the curve as a function of `1 - itemAnimation / itemAnimationMax` (attack speed scales it; one-shot effects fire when that fraction crosses a mark: exactly once a swing, on every client, from the synced use). Hits: `UseItemHitbox` (the bounding box, for tile cutting; `noHitbox` outside the hit window) and `CanMeleeAttackCollideWithNPC` with `SwingPose.CapsuleHitsRect` along the drawn blade, swept over the last tick (vanilla's `CheckAABBvLineCollision` with a width allocates; `LineRectangleDistance` misses a blade through a big box). Smears: a `PlayerDrawLayer` before `HeldItem` drawing the item at the last ticks' poses. Directional melee for every blade is studied in docs/design/melee-mechanics-study.md. A sword with its own drawing (the Firesaw, 2026-11-10: a chainsaw greatsword whose chain runs and blade burns): `noUseGraphic` plus a `PlayerDrawLayer` right after `HeldItem` that draws the frame, its overlay and the smear with vanilla's swing transform but pivoting on the grip (`SwingPose.Compute`; origin mirrored for `direction` and `gravDir`), so the hand holds the grip with the pommel behind it; alternating slashes keep a per-player parity flipped in `UseItem` (every client plays the use). A **phantom slash trail** (the Firesaw, 2026-11-10b): pre-rendered crescents (pixel art, opaque, a dark-to-bright ramp, each frame a longer span), the one nearest the blade's sweep over the last few ticks turned onto the blade round the shoulder (vanilla's arm points along the blade, the hand 10 px out at full stretch, decompiled `GetFrontHandPosition`, so the blade's line runs through the shoulder), mirrored for a counter-clockwise sweep, drawn with an alpha-0 colour (premultiplied blending: light added, never a dark smear). **Every melee swing gets a phantom slash** (user, 2026-11-26: "add a phantom slash trail for the swings as it is a visual rule for our melee weapons"): a custom swing as the Firesaw's; vanilla's own swing (`useStyle = Swing`, drawn by the game: the Cogspring Sword since 0.2.2) as `CogspringTrailLayer`: the crescents pivot where vanilla holds the sprite (its bottom corner on the blade's axis, at `itemLocation`), the blade along `SwingPose.HeldBladeDirection(itemRotation)`, the last ticks' `itemRotation` noted in `UseStyle` (it runs after vanilla posed the swing) on every side, drawn `BeforeParent(HeldItem)` so the sword covers it; its lights as vanilla draws a glowmask (same transform, after `HeldItem`).
- **Every melee swing is directional** (user rule, 2026-11-26, 0.2.3: "our melee weapons for the mod must have directional swings that actualy track cursor position (like the diretional melee, and not like base terraria limited left and right locked swing position)"): `Core/Combat/DirectionalSwing`. From the weapon's `UseStyle` (after vanilla's pose, before the hits): `DirectionalSwing.Aim(player)` once a tick (the owner turns to the cursor's side as each swing starts, decompiled vanilla turns a player only for items that shoot; the aim is the cursor's angle in the facing frame, a cursor behind counted by its height, held to +-`MaxAim`, eased by `Follow` through the swing; the side holds until the next swing), the arc plus the aim posed (`VanillaArc` for a vanilla-drawn sword with `PoseHeld`: the arm along the blade, the grip in the hand; a weapon's own curve with `SwingPose.Apply`), then `Note`; hits along the drawn blade swept from the last tick (`HeldBladeSweepHits`), `UseItemHitbox` the blade's bounds (`HeldBladeBounds`). D2: `DirectionalAimPacket` (an sbyte in 1.5 degree steps) at each swing's start and while it turns, the others easing to it; the facing comes with the player's own sync. Done: the Cogspring Sword, the Jade Phaseblade and Phasesaber, the Firesaw; the Jade Cursed Glaives aim their slash projectile the same way. Not turned: the slams (the Metal Wrench's, and the Macuahuitls' since 0.31.0, user: "the macuhatil weapons should use slam attack animation now (like the wrench)") (it turns to the cursor's side; its strike is the foot line) and digging tools (the Jade Claws). A new melee weapon uses it from the start.
- **A projectile that never moves turns back to the right** (the Jade Cursed Glaives' slash, 0.2.3): after `AI` vanilla sets `direction = velocity.X < 0f ? -1 : 1` for every projectile whose `AutomaticallyChangesDirection()` holds (decompiled `Projectile.Update`; aiStyle 0 and -1 included), so a held projectile with zero velocity is forced to face right after its AI turned it left. Set `Projectile.manualDirectionChange = true` in `SetDefaults`, or draw and hit from the projectile's own synced state, never from `Projectile.direction` alone.
- **Animated held guns** (the Cog-launcher, 2026-11-05b): `Item.noUseGraphic = true` (vanilla then draws nothing) and a `PlayerDrawLayer` after `HeldItem` that draws the frame for the use's progress with vanilla's own gun transform (decompiled `DrawPlayer_27_HeldItem` useStyle 5 + `Main.DrawPlayerItemPos`: at `ItemLocation + (0, H/2 + gravDir * HoldoutOffset.Y)`, origin `(-HoldoutOffset.X, H/2)` or `(W + HoldoutOffset.X, H/2)` facing left, `itemRotation`, the item scale, `drawInfo.itemEffect`). The item texture stays the inventory look; every client draws every player's from the synced use.
- **Parries** (the Metal Wrench, 2026-10-30): the guard starts in `ModPlayer.PreItemCheck` on a right click under vanilla's own right-click checks (decompiled `ItemCheck_ManageRightClickFeatures`: not over UI, no tile/NPC interaction, a fresh press; then `Main.mouseRightRelease = false`), so no item use shows; the window is the owner's, a held projectile shows it to everyone (`SetCompositeArmFront` + `GetFrontHandPosition`). The block is `ModPlayer.FreeDodge` (vanilla asks only the hit player's client, before every dodgeable hit), filtered to NPC or hostile-projectile sources, then vanilla's 40-tick hurt immunity so the same enemy can't land a tick later. State other clients should see rides on buffs (vanilla sends the local player's buff list when it changes) and on owner-spawned effect projectiles.
- **Slow motion** (`Core/Systems/SlowMotion`, 2026-10-30): `SlowMotion.Start(ticks, speed)` holds every player, NPC, projectile, item, gore and dust back to `speed` (one update in five at 0.2) through the `On_` detours in `Core/Hooks/SlowMotionHooks`; capped at `MaxTicks` (90 since 0.46.0; every caller but Bezorro's marked dashes asks for 60 or less), a 60-tick refractory, cleared with the world. Start it from something every side runs (an owner-spawned projectile's first update: the server and every client then start their own), and put that projectile in `CogpunkSets.IgnoresSlowMotion` so its flash keeps full speed.
- **Debuffs on enemies with a slow** (the Tar Plague, 2026-10-30): the damage through vanilla's DoT path (`GlobalNPC.UpdateLifeRegen`: `lifeRegen` -2 per life a second, `damage` = the chunk size, decompiled `NPC.UpdateNPC_BuffApplyDOTs`), the slow through `NPCHaste.ApplySlow` (half a step back after the AI; bosses, worms and NPCs counted as bosses refuse it; `SelfHasting` NPCs read the combined `FactorOf`). A ground hazard that applies it (the Tar Stain) runs on the owner's client and re-applies only when the buff is nearly out (one buff packet a second at most). Player weapons inflict the Tar Plague through `TarPlague.InflictOn(npc, player, ticks)` (2026-11-03), which adds the wearer's `TarPlayer.PlagueBonusTicks` (the Tyrant set's +1.5 s), never `AddBuff` directly.
- **Whips** (the Tar Whip, 2026-11-03; ExampleMod 1.4.4 `ExampleWhip`/`ExampleWhipProjectile`/`ExampleWhipDebuff`): `Item.DefaultToWhip(projectile, damage, knockback, shootSpeed)` + `MeleePrefix() => true`; the lash sets `ProjectileID.Sets.IsAWhip` and `Projectile.DefaultToWhip()` with `WhipSettings` (vanilla's AI 165 and collision do the rest); `OnHitNPC` adds the tag buff (`BuffID.Sets.IsATagBuff`), sets `MinionAttackTargetNPC` and applies the multihit penalty to `Projectile.damage`; a `GlobalNPC.ModifyHitByProjectile` adds the tag's `FlatBonusDamage` for `IsMinionOrSentryRelated` projectiles. Draw from `Projectile.FillWhipControlPoints` into one static reused list (D1). Whip speed is the attack speed of `DamageClass.SummonMeleeSpeed` (vanilla's `summonerWeaponSpeedBonus`).
- **Right-click state other clients must see** (the Firesaw's fire, 2026-11-10): vanilla sets `Player.altFunctionUse` only for the local player and never sends it (decompiled `ItemCheck_ManageRightClickFeatures`), so the owner spawns a harmless projectile as a mark in `Shoot` (no damage, no tiles, it rides the hand and dies with the use) and every client reads `player.ownedProjectileCounts[mark] > 0` (kept for every player, `Player.UpdateProjectileCaches`).
- **Saves from death** (the Jade-shaper Pendant, 2026-11-17: "when the player would take lethal damage it petrifies into jade for 2.5 seconds instead ... immune to damage while petrified ... but still takes knockback"): a lethal dodgeable hit in `ModPlayer.ConsumableDodge` (`info.Damage >= statLife`: the final damage; after vanilla's own dodges, so another dodge doesn't spend it); every other death (undodgeable hits, drowning, the Wall's tongue) in `PreKill` (decompiled `Player.KillMe`: the hook comes first; owner only, return false, `statLife` back to at least 1, message 16). A state that takes no damage but keeps knockback: `ImmuneTo` returns true for undodgeable hits, `FreeDodge` returns true for the rest after applying vanilla's knockback by hand (decompiled `Player.Hurt`: `velocity = (kb * dir, -kb * 7/9)`, not on a minecart; message 13), gated to vanilla's 20-tick short immunity (a dodged hit leaves no immunity, so contact would push every tick). The recharge is a debuff with `Main.persistentBuff` (vanilla clears every other buff on death, decompiled `Player.UpdateDead`).
- **Dodges of one kind of hit** (the Red Cloth, 2026-11-10b): `ModPlayer.ConsumableDodge` (the hurt player's own client only, after vanilla's Black Belt, Brain of Confusion and Shadow Dodge, decompiled `Player.Hurt`); an enemy's touch is `PlayerDeathReason.ByNPC` with no projectile (decompiled `Update_NPCCollision`); immunity with `SetImmuneTimeForAllTypes`; the recharge a debuff (synced by vanilla); the dodge's looks to the other clients by a packet.
- **Curses on players** (the jade curse from the Jade Golem, 2026-11-10): `ModNPC.OnHitPlayer` / `ModProjectile.OnHitPlayer` run on the hit player's own client, so its stacks live in that player's `ModPlayer` and its effects ride buffs (synced by vanilla); a hold (petrified) clears the controls in `SetControls` and zeroes `velocity.X` in `PreUpdateMovement`; what it looks like is `JadeStoneArt`'s since 0.93.0 (3.61).
- **Flat damage and flat damage reduction** (the Oxidated and Polished Rings, 0.15.0): "+N to all damage, for attacks and not damage over time" is `player.GetDamage(DamageClass.Generic).Flat += N` (after the multipliers, every class inherits it, the weapon tooltip shows it; DoT is lost life, not weapon damage); "-N damage taken, not DoT" is `ModPlayer.ModifyHurt` with `modifiers.FinalDamage.Flat -= N` (decompiled `Player.HurtModifiers.GetDamage`: after defense and the final multipliers, then at least 1; DoT never reaches `Hurt`).
- **A weapon's attack rhythm** (the Scrap Launcher, 0.15.0: the big ball every third attack): a count on the `ModItem` instance, read by `UseTimeMultiplier`/`UseAnimationMultiplier` and moved on in `Shoot` (owner only). Vanilla applies the use time before the shot (decompiled `Player.ItemCheck_Shoot`: `ApplyItemTime`, then `CombinedHooks.Shoot`), so the hooks read the attack being made. Keep the steam cost the same for every attack of a rhythm, or a small tank overheats on the expensive beat.
- **Thorns accessories** (the Rusted Nail, 2026-11-03): `ModPlayer.OnHitByNPC` on the hit player's client, then `Player.ApplyDamageToNPC` (vanilla's thorns call: it syncs the strike) and `npc.AddBuff`; a flat number, no class (decompiled `cactusThorns`).
- **First-strike bonuses** (the Macuahuitl, 2026-11-11: x2 on the first hit against each enemy): a `GlobalNPC` (`InstancePerEntity`, `AppliesToEntity` = `lateInstantiation && !entity.friendly`) holding one bool per NPC (the root of linked parts, through `realLife`), read in the item's `ModifyHitNPC` (`modifiers.SourceDamage *= 2`: a crit doubles the result again) and set in `OnHitNPC`. Both run where vanilla works out a player's melee hit, that player's own client, so each player gets their own first strike; a new NPC in the slot gets new globals (decompiled `NPCLoader.SetDefaults` -> `GlobalLoaderUtils.SetDefaults`). An NPC without the global gets no bonus.
- **Held continuous beams** (the Jade Refractor, 2026-11-24): the item is `channel` + `autoReuse` with a short use, so each use pays its steam (`MechanistWeapon.UseItem`); the first use spawns one held projectile (`Shoot` spawns nothing while `ownedProjectileCounts` has one), which follows the hand every tick, keeps `timeLeft` at 2, aims at the cursor on the owner (eased, its velocity sent at most every 3 ticks when it turned) and dies on the owner when the button is let go, the item is put away, items lock or no use has run for a few ticks (the steam ran out); the other clients keep it until the owner's kill arrives. Every side re-measures the line each tick for the drawing (`DiamondCutterBeam.Measure`); hits use vanilla's local cooldown (`localNPCHitCooldown`). It draws the gun itself (`noUseGraphic`, rotated at the hand, flipped vertically aiming left) and holds the arm (`SetCompositeArmFront`); the beam leaves the drawn muzzle (the sprite's tip offset rotated, its side flipped with the sprite).
- **Mounts** (Missing Bones, 2026-11-24; ExampleMod 1.4.4 `ExampleMount`): a `ModMount` with `_Back` frames stacked, facing right; vanilla draws a frame's middle at the hitbox's middle plus (`xOffset` x the facing, `yOffset`), grows the hitbox up by `heightBoost`, and raises the rider by `playerYOffsets[frame]` (decompiled `Mount.Draw`, `PlayerDrawSet.HeightOffsetVisual`), so a frame `42 + heightBoost` px tall stands on the ground. Set `textureWidth`/`textureHeight` from constants, never from the texture (a missing sheet must not throw). Its buff calls `mount.SetMount` and can grant immunities (vanilla clears `buffImmune` just before the buffs update and drops immune buffs after the misc effects). Vanilla's `swimSpeed` only works for its own mount types: custom liquid moves go in `ModPlayer.PreUpdateMovement` (after the jump and gravity, before `WaterCollision`, which moves a wet player by half its velocity).
- **Hitscan beams** (the Diamond Cutter, 2026-11-11b: "a precise instantaneous thin laser that can pierce up to 3 enemies"): the owner measures the line in `Shoot` (an Amanatides-Woo walk over the tiles to the first solid, unactuated, non-solid-top block, capped by the range; then one pass over `Main.ActiveNPCs` keeping the three nearest slab-test entries, the line cut inside the Nth) and spawns one projectile with the length in `ai[0]` and the direction as its velocity; `ShouldUpdatePosition` false keeps it in place, `CanDamage` is true only in its first update (vanilla runs `AI` before `Damage` in `Projectile.Update`, decompiled, and a projectile spawned by an item use updates the same tick), `Colliding` is `SwingPose.CapsuleHitsRect` along the line, `localNPCHitCooldown = -1` and a hit count in `CanHitNPC` cap the targets. "Ignore X% of defense" is `modifiers.ScalingArmorPenetration += X` (decompiled `NPC.HitModifiers.GetDamage`: defense x the clamped fraction comes off before the defense counts). Drawn as tiled beam segments and end sparks added onto the scene (alpha-0 colour), fading in code.
- **Stuns** (the Barrel Gun's fish, 2026-11-11b: "only stun basic enemies, not bosses or mini bosses"): a debuff (`Content/Mechanist/Buffs/Stunned`) whose `GlobalNPC` skips the AI on every side (`PreAI` false: vanilla's gravity runs after the AI, so a walker still falls), holds the frame, and refuses contact damage; the buff is the sync (the hitting player's client calls `AddBuff`: decompiled `NPC.AddBuff` sends message 53, the server applies it and sends 54 to all). `StunnedNPC.CanStun` keeps out bosses and mini-bosses (`CogpunkSets.IsBossOrMiniboss`), linked parts (`realLife`), worms, critters, projectile NPCs, town NPCs and immune ones; the roll is the owner's (`OnHitNPC`). Never crits: `modifiers.DisableCrit()` and the tooltip's `CritChance` line removed.
- **Conditional weapon bonuses** (the Barrel Gun in the rain or under water): `ModifyWeaponDamage` (the tooltip shows the live number) plus the condition judged by the owner as it fires and carried in the projectile's `ai[]` (homing, looks).
- **Crate loot** (the Barrel Gun, 5% of Wooden Crates): a `GlobalItem` scoped by `AppliesToEntity` to `ItemID.WoodenCrate` and its Hardmode twin `WoodenCrateHard`, `ModifyItemLoot` adding `ItemDropRule.Common(type, 20)` beside the crate's own rules (vanilla opens crates through the item loot database).
- **Joining a vanilla "one of these" drop** (the Mechanist Emblem in the Wall of Flesh's emblem roll, 0.31.0, `Content/Mechanist/Accessories/MechanistEmblemDrop`): vanilla rolls one emblem with `OneFromOptionsNotScaledWithLuckDropRule`, whose public `dropIds` both the roll and the bestiary read; walk the NPC's and the bag's rules (`npcLoot.Get(false)`/`itemLoot.Get(false)`, through `ChainedRules`, `DropBasedOnExpertMode`, `DropBasedOnMasterMode`, depth-capped), extend the array once (never replace it: other mods' entries stay), and fall back to a rule of its own (logged once) when the roll isn't found.
- **Pickups thrown out of the player** (Calcified's healing bone, 0.31.0, `Content/Research/ResearchEffects.CalcifiedBone`): a pickup that starts inside its player must not be taken at once: it arms after a delay **and** only once it has been clear of its player (a flag on the owner's client), is taken only when it does something (below full life), and a player has a capped number out; judged on the owner, the kill and `Player.Heal` sync.
- **"In combat"** (Usurper, 0.31.0, `Content/Research/ResearchUsurper`): a hit dealt to a real enemy (no critters, friendly NPCs, statue spawns or dummies) or taken within the last 3 s, counted on the player's own client; an effect's own projectiles don't extend it. **"Scales with any damage type"**: the strongest of every loaded `DamageClass` for the base number (`UsurperPlayer.Strongest`), its crit and armor penetration with it, the projectile set to the generic class on the owner.
- **A minion that is an enemy's look** (the Tarmancer's tar slime = the Living Tar, 2026-11-03): override `Texture` with the NPC's sheet path and replay vanilla's frame rule for it in the projectile; extras (flight wings) go in their own small sheet.
- **Evolving minions** (the Jade Coin, 2026-11-24; vanilla's Abigail's Flower, decompiled 1.4.4: counter 970, Abigail 963): every use spawns an invisible counter (`minion`, `minionSlots` 1, `projPet` + `MinionSacrificable`, `hide`, `CanDamage` false, riding its owner) and the visible minions hold no slot (`minionSlots` 0). Each visible one derives its form on every client from `owner.ownedProjectileCounts[counter]` (vanilla counts every player's projectiles each tick, `Player.UpdateProjectileCaches`), so nothing about the form is synced; its number is `ai[0]`. Its `originalDamage` is set in `AI` from the strongest counter's (a `ModPlayer` keeps it, as vanilla's `highestAbigailCounterOriginalDamage`) times the form's multiplier: vanilla turns `originalDamage` into `damage` every tick for minions (`Projectile.Update`). The owner's client spawns missing visible ones (`JadeSpirit.EnsureSpirits`) on use and every 30 ticks, and a duplicate number kills the younger. Balance every form at its slot count (N slots = N anchors).
- **Projectiles that lodge in an enemy** (the Star of Honor, 0.16.0; vanilla's javelins keep the same state, decompiled `Projectile.AI_113`: `Center = npc.Center - velocity * 2f`): the mode and the NPC's index in `ai[]`, the offset from the NPC's centre in `velocity` (synced with the rest; `ShouldUpdatePosition` false while stuck, so it isn't moved by it), the NPC's facing when it struck in `ai[2]` (the offset mirrored when it turns round). The owner's client decides the strike (`OnHitNPC`) and the release (the NPC dead, the owner out of view range) and sets `netUpdate`; every side places it each tick from the NPC. A bonus judged at its spot (the weak spot's +20%) reads each player's index of it (`StarOfHonorPlayer.StarIndex`, written by the projectile on every side): no search per hit.
- **An accessory's projectile** (the Star of Honor): the wearer's `UpdateAccessory` spawns it on the owner when `ownedProjectileCounts` has none (`GetSource_Accessory`); it lives while worn (a flag set in `UpdateAccessory`, reset in `ResetEffects`; `timeLeft` kept at 2, `netImportant`), its damage and crit refreshed from the wearer each tick on the owner (`GetTotalDamage(...).ApplyTo`).
- **Free-turning segmented sprites** (the jade loong, 2026-11-24; drawn anew in 0.92.0 without joints, 3.60): never rotated at runtime (D4 rule 14): the generator renders each segment kind at 32 headings with the sculpt renderer (the parts' `Frame` angle turns, the light stays top-left), a heading with its nose left modelled mirrored so its back stays up; the game picks `round(angle / 2pi x 32)`. The segments follow the head as vanilla's worms (each kept a fixed spacing from the one before), one projectile: `Colliding` tests the head's hitbox and every segment's circle, so one local cooldown covers the whole body.

- **Recoil on held guns** (`Core/Visuals/GunRecoil`, reworked 0.17.0: "turning the weapon completely up 90°"): register a profile in `SetStaticDefaults` (`kickBackPx`, `kickUpRadians` at most about 0.18, `durationTicks`). Vanilla sets a gun's `itemRotation` once a shot (decompiled `Player.ItemCheck_Shoot`) but re-places `itemLocation` every tick, so a per-tick change to `itemLocation` is fine and one to `itemRotation` piles up: change the rotation only through `GunRecoilPlayer.ApplyFlip`, which `PreUpdate` takes back off before the next tick (unless a new shot or a sync set a new rotation).
- **Kicking the shooter** (the Scrap Launcher's ball, 0.17.0): set `player.velocity.X` in `Shoot` (not in a minecart). Vanilla runs `HorizontalMovement` and the move before the item check (decompiled `Player.Update`), and a player who isn't running slows by `runSlowdown` (0.2) a tick on the ground and half that in the air, so on the ground a kick of v slides v^2/0.4 - v/2 px (3.2 -> 24 px, 1.5 tiles).
- **A shader-lit zone round a projectile** (the Star of Honor's weak spot, 0.17.1, `Assets/Effects/StarWeakSpot`): one additive quad (MagicPixel over a destination rectangle: texture coordinates 0..1 across it) drawn in the projectile's `PreDraw`, the batch ended, begun with the effect (`Immediate`, `BlendState.Additive`, `PointClamp`, `GameViewMatrix`) and vanilla's projectile batch restored in a `finally` (`Deferred`, `AlphaBlend`, `Main.DefaultSamplerState`, `GameViewMatrix`), as `PrismVolley` does. The shader samples on the 2 px grid and bands its values in eighths.
- **Hit feedback that can't spam** (the weak spot's ping): a client-local countdown on the entity (`localAI`) restarted by every qualifying hit; the sound plays only when the countdown has run down far enough (`PingCooldown`), with `MaxInstances` and `SoundLimitBehavior.ReplaceOldest`. Synthesised sounds come from a script beside the art (`art/oldbrasstown/make_star_sounds.py`, `art/junkyard/make_tar_weapon_sounds.py`: 22050 Hz 16-bit mono WAV, -6 dBFS, a short fade in and out).
- **Sprites spun at runtime in an even cell** (the Bag of Cogs' cogs, 0.17.0): an odd-sized drawing sits half an art pixel off its cell's centre; turn each about its own centre (`BagOfCogsCog.Pivot`, game px), not `src.Size() * 0.5f`, or it wobbles a game pixel. At 9 art px and under, draw a round part by hand and lock its pixels (`Pix.put(..., lock=True)`): the generic recipe and the outline pass turn it into a blob.

### 3.4 NPC / boss AI state machine (template)

Bosses and complex enemies inherit `Core/Templates/StateMachineNPC`. It owns `ai[0]` (state) and `ai[1]` (timer), seals `AI()`, and recovers from NaN. `ChangeState` is ignored on multiplayer clients and syncs only on change.

```csharp
public class Boilerheart : StateMachineNPC
{
    private enum Phase { Spawn, RivetVolley, VentDash, Overheat }

    private ref float Counter => ref NPC.ai[2];   // ai[2], ai[3] are free; localAI[] is NOT synced

    protected override void UpdateState() {        // runs every tick on every side; allocation-free
        if (!NPC.HasValidTarget) NPC.TargetClosest();
        if (!NPC.HasValidTarget) { NPC.EncourageDespawn(10); return; }

        switch ((Phase)State) {
            case Phase.Spawn:       DoSpawn();       break;
            case Phase.RivetVolley: DoRivetVolley(); break;
            case Phase.VentDash:    DoVentDash();    break;
            case Phase.Overheat:    DoOverheat();    break;
        }
    }

    // Only the server picks the next attack; clients follow the synced ai[].
    private void PickNextAttack() {
        if (!IsAuthority) return;
        NPC.TargetClosest();                         // retarget every attack (co-op)
        ChangeState(Main.rand.Next((int)Phase.RivetVolley, (int)Phase.Overheat)); // max > min (D0)
    }

    private void FireRivet(Vector2 velocity) {
        if (!IsAuthority) return;
        int damage = ExpertStats.HostileProjectile(NPC, RivetDamage);   // D3 rules 0 and 7: the Expert number
        SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Center, velocity,
            ModContent.ProjectileType<RivetBolt>(), damage, 0f, out _);   // D0: never overwrites
    }
}
```

- Telegraphs are drawn in `PreDraw`/`PostDraw`, or with dust inside `!Main.dedServ`. Their **timing** comes from synced `Timer` / `State`.
- Boss setup: `NPC.boss = true`, `NPC.BossBar`, `Music`, `NPCID.Sets.MPAllowedEnemies[Type] = true`, `NPCID.Sets.BossBestiaryPriority.Add(Type)`, and debuff immunities through `NPCID.Sets.SpecificDebuffImmunity`.
- Loot goes in `ModifyNPCLoot` only: `LeadingConditionRule(new Conditions.NotExpert())` for Classic drops, `ItemDropRule.BossBag` (the bag drops **only in Expert and Master**, D3 rule 0), `MasterModeCommonDrop` (relic), `MasterModeDropOnAllPlayers` (pet). Everything else goes in `OnKill`.
- Animate in `FindFrame(int frameHeight)` with `Main.npcFrameCount[Type] = n` set in `SetStaticDefaults`. Keep it purely visual.
- **Bosses inherit `Core/Templates/BossNPC`** (2026-10-26), a `StateMachineNPC` with a scripted death. Put the per-tick logic in `UpdateBoss()`; `UpdateState` is sealed so every boss reports itself for the spawn rule below. `CheckDead` refuses the killing blow, puts life back to 1 and switches to `DyingState`; `UpdateDeath()` (call it every tick while dying) keeps it untouchable and, after `DeathAnimationTicks`, finishes it on the server with `NPC.StrikeInstantKill` + SyncNPC, which runs the loot and `OnKill`. Clients accept the finishing strike within `FinishGrace` ticks of the end.
- **Boss-fight rules (user, 2026-10-26), for every boss:**
  - The **defeat card** shows only the boss's name and "Defeated" (`BossTitleSystem.ShowDefeated`). `BossNPC.UpdateDeath` shows it at `DefeatCardTick` for players within 150 tiles; never add an epithet or flavour line to it.
  - **No natural spawns during a boss fight**: `Core/Systems/BossFightSpawnRule` sets `maxSpawns = 0` (decompiled `NPC.SpawnNPC`: `nearbyActiveNPCs < maxSpawns`) for players within `BossNPC.SpawnBlockRange` (300 tiles) of a living `BossNPC`. Minions a boss spawns itself are not natural spawns and still appear.
  - A **biome boss despawns** with its leaving animation (burrow, fly off...) when no living player has been in its biome for a short grace (Trash-Tr0m: Junkyard, 60 ticks). Check it on the server on an interval, not every tick.
  - **Its summon is sold by the town NPC (the Last Ghedalari; the Friendo-bot until 2026-11-24) after its defeat** (user, 2026-11-17: "make this a rule for every boss that we add"): add the summon item to `Content/Town/Friendobo.AddShops` behind a `Condition` on the boss's downed flag (Junkbait, Scrapworm, Cursed Whistle, Jade Incense). A boss fought in a fixed arena checks the arena in the summon's `CanUseItem` (a bounded search) and asks the server through its own summon packet, which re-checks it (`JadeySummon.RequestByItem`).
  - **Its crafting manual on the first defeat** (user, 2026-11-17; every boss so far has one: the Scrap Manual, the Sticky Pages, the Sheriff's Law Book, the Jade-shaper Manual): a `Content/Manuals/CraftingManual` subclass and `npcLoot.Add(ManualDrop.Of<It>())`: one copy per player who fought (`SafeSpawn.TryDropInstanced`: vanilla's boss-bag delivery without the bag's money reset, so Classic keeps its coins), once per world (a per-manual world flag set as it drops: a world that beat the boss before the manual existed gets it from the next defeat), floating and glowing on the ground; reading it records its knowledge in `ManualPlayer` (saved by name) for the crafting mechanic to come.
  - **Boss life: 10-35% over the tier's vanilla boss** (user, 2026-11-18: "every boss from the mod should have from 10% to 35% (based on boss difficulty) more health than their tiers counterpart so it makes for more challenging fights"): `ExpertLife` = the anchor boss's Expert life (docs/balance/bosses.csv) x 1.10-1.35, more for a boss with more mechanics, less for one whose heals or invulnerable phases already lengthen the fight (2026-11-18: Trash-Tr0m +35%, Tar Tyrant +20%, the Conductor +35%, Jadey +10%).
  - **Floaty bosses** (`BossNPC.Floaty`; user, 2026-11-17: "they should not cause contact damage unless specified and should move from left to right up and down slowly during the fight targeting the players to facilitate melee combat"): no contact damage (`BossNPC.CanHitPlayer` returns `FloatyContactDamage`, false unless the user gives the boss a touch hit), and never a perfect lock-on: the hover spot hangs round `FloatFocus(target)` (the target's centre followed `FocusFollow` of the way a tick; a new target is taken at once) and sways by `DriftSway` (period `DriftPeriodX`, 7 s) and bobs by `DriftBob` (`DriftPeriodY`, 4.5 s) times the boss's own amplitudes (Jadey 3 tiles and 20 px, the Conductor 4 tiles and 24 px; 12 and 8 px in the melee hover so a blade still reaches). Call `TickDrift()` once a tick in the hover state and `WriteDrift`/`ReadDrift` in `SendExtraAI`/`ReceiveExtraAI`. A boss kept in an arena crosses to the roomier side when the wall leaves it less than half its hover distance (`Jadey.RoomySide`), instead of hanging over a cornered player's head. Proof: `docs/media/2026-11-18_floaty-drift.gif`. **Floaty mini-bosses follow it too** (user, 2026-11-18: "yes the mechromancer should follow the floaty rules"): a `GridWalkerNPC` mini-boss copies the drift (the Mechromancer: `Drift`, its clock in its ExtraAI) and `CanHitPlayer` false.
  - **Hitboxes match the art**: the art generator exports silhouette strips per frame (`*Hit` in `*RigData.cs`); contact damage returns the touched strip from `ModifyCollisionData`, and melee (`CanCollideWithPlayerMeleeAttack`) and projectiles (`CanBeHitByProjectile`, only when the projectile's own rectangle overlaps the NPC rectangle) hit only the strips. Attack projectiles get their hitbox measured from their sprite (`TrashTr0m.Hitboxes.cs`, `docs/media/2026-10-28_boss-trashtr0m-hitboxes.png`).
- **Camera locks** (intros and deaths) go through `Core/Visuals/CinematicCamera.Request(focus, strength)` every update on clients, with `CinematicCamera.Envelope(tick, length, easeIn, easeOut)` for the ease. The strongest request of the update wins; no request releases the camera.
- **Layered bosses** draw their far, middle and near layers with `DepthLayers.DrawFrame` (packed atlas pages: every frame cropped to its own pixels and shelf-packed by the generator into pages of at most 2048x2048, with a per-frame rectangle and rig origin; ground-line clip, emergence `buried` clip) from tables in a generated `*RigData.cs`. Grid sheets (`DrawCell`) waste the union of all poses in every cell and ran out of room at 20 body frames; the packed atlas fits more frames in less texture memory. AI points (mouth, hands) come from the same tables through a pose function that depends only on synced state (`TrashTr0m.ResolvePose`), so the server and every client agree.
- **Bosses summoned by fishing** (Tar Tyrant, 2026-10-28: a Scrapworm in the Junkyard's tar, like the Truffle Worm and Duke Fishron): vanilla hard-codes the Truffle Worm, so a modded bait uses `ModPlayer.CatchFish` (runs on the bobber owner's client after vanilla's roll): set `npcSpawn` to the boss (and `itemDrop` to 0) only where the summon is allowed and none is alive, else nothing bites (it must never be a super bait); `CanConsumeBait` returns true for it. Vanilla then pulls the NPC out at the bobber (`NPC.NewNPC` in singleplayer, message 130 to the server), so the boss announces itself ("has awoken") and scales life in `OnSpawn` (server/singleplayer) and rises from that spot.
- **Bosses on liquid**: a boss that glides on a pool treats a tile holding more than a quarter of liquid as a surface in its ground search (`TarTyrant.FindSurface`), so it rides the tar instead of sinking to the bottom; still bounded and through `TileSafety`.
- **Focus on the top damage dealer** (Tar Tyrant, 2026-10-29): the server credits each hit in `HitEffect` to `NPC.lastInteraction` (vanilla sets it to the attacker just before the strike: decompiled `MessageBuffer` case 28, and `NPC.StrikeNPC` in singleplayer), decays the totals on an interval and retargets the top one at every attack, else the closest player. The per-player array is allocated in `SetDefaults` (a `ModNPC` clone shares reference fields with its template).
- **Destroyable boss projectiles are NPCs** (Tar Tyrant's bubbles, like vanilla's Detonating Bubble): a small `CogpunkNPC` with no loot, `CheckActive` false, its own capped count; what it turns into (Living Tar from a burst) is spawned by the server and flagged so it drops nothing (`LivingTar.FromBoss` + `PreKill`).
- **Telegraphs on their own clock** (Trash-Tr0m's cogs, Tar Tyrant's flung bones, 2026-10-29): an automatic volley keeps its own timer through every attack, so its telegraph can't be baked into the body's frames. Every side counts the timer (reset in the phases where it pauses) and the server sends its count in `SendExtraAI`; the telegraph is an overlay sheet (`TarTyrant_Vent.png`: swell frames, then burst frames) drawn at a per-frame rig point the generator writes (`R.Vent`), mirrored and scaled with the body, with the sound and dust keyed to the same count.
- **Animations tweened from key poses** (Tar Tyrant's generator, 2026-10-29): a `Pose` of numbers and points, `tween(a, b, t)` with easing, every sequence built from key poses so no move snaps; tar squashes through one transform while bones are placed rigidly at points of it (`place`), so they stick out of the tar as it slumps.
- **Bosses that move a player** (suction, grabs, launches) never change the player on the server: every side runs the same math from the synced boss state in a `ModPlayer`, and only the owner's result counts (see `TrashTr0mPlayer`). Pulls are a *conveyor*: add the pull to the velocity in `PreUpdateMovement` and take it off again in `PostUpdate`, scaled by how much of it collision let through, so it subtracts from run speed instead of building up. Vanilla only resets `fallStart` on the ground or while jumping, so a launch must track the apex itself and cap the fall if the damage is meant to be bounded.
- **Launching the player an enemy hits** (the Rhino Beetle's horn toss, 2026-11-11): vanilla runs the NPC's `OnHitPlayer` (through `PlayerLoader.OnHurt`) before `Player.Hurt` sets the knockback velocity (decompiled), so a velocity set there is overwritten. Queue it in a `ModPlayer` on the hit player's own client (`target.whoAmI == Main.myPlayer`; the hook also runs on other clients for the synced hurt) and apply it in `PreUpdateMovement` the next tick (`RhinoTossPlayer`). A hit decided on the player's client can land a few ticks after the server ended the attack, so keep the attack's damage for a short window after it (the beetle's `Ramming`).
- **Stuck walkers**: count ticks with no headway (`|velocity.X|` under about 0.3), not `collideX && Grounded`: `GridWalkerNPC.Run` hops at every wall, so a grounded count resets on each hop and never fills (found by the Rhino Beetle's D5 sim, 2026-11-11).
- **An enemy that reacts to its projectile missing** (the Dragonete Miudo, 2026-11-11b: "if it misses it comes flying trying to bite the player"): a hostile projectile hurts a player on that player's client (decompiled `Projectile.Damage`) and its `OnHitPlayer` runs only there (`PlayerLoader.OnHurt` calls `CombinedHooks.OnHitByProjectile` only for `Main.LocalPlayer`), so the server judges the hit by its own overlap with any living player and puts the projectile out a tick later (the client sees the hit first; in singleplayer the hit hook marks it, since `AI` runs before `Damage` and a kill in `AI` would cancel the hit); the hit client puts its own copy out at once. In `OnKill` on the server an untouched one tells its NPC (`ai[0]` = the NPC's index, checked active and of the right type) through a server-only flag that the NPC's state machine reads.
- **Town NPCs at vanilla quality** (the Friendo-bot, 2026-11-11b, remade as the Last Ghedalari 2026-11-24 in `art/town/make_ghedalari_art.py`; a mostly bare blue body read badly at 20x28, so his torso wears a red tunic for contrast: "match default terraria npc pixel density animations/behavior and details"): vanilla's townsfolk are 11-16 x 24 art px in a 20x28 cell (40x56 in game, no gap, the soles on row 50), a head of 9-10 px with the hat, limbs 3 px thick, every part outlined in its own darkest shade; draw them from hand-placed parts (`art/templates/pixkit.py`, `art/town/make_friendobo_art.py`), not a rig. The 25 frames: 0 standing, 1 in the air, 2-15 walking (vanilla's frame rule: `frameCounter += |vx| * 2 + 1` a tick, a frame past 6), 16-17 the chat gestures, 18 sitting, 19 talking, 20 blinking, 21-24 the attack. The extras vanilla's townsfolk have: a shimmered form (`NPCID.Sets.ShimmerTownTransform`, a `StackedNPCProfile` of two `DefaultNPCProfile`s, its head added with `Mod.AddNPCHeadTexture` in `Load` on clients when `ModContent.HasAsset`; a null party texture uses the plain one, decompiled), a face emote (`NPCID.Sets.FaceEmote` = a `ModEmoteBubble` in the Town category; its texture is two 34x28 frames side by side, decompiled `EmoteBubble.Draw`: `Frame(2, 1, frame)`), and `HatOffsetY` for the party hat (added to `NPC.Top`, down; a top hat needs a negative offset, decompiled `Main.DrawNPCHeadFriendly`'s party hat code). A rename keeps the class (saves); only the display name changes.
- **Boss intros** (first used by Trash-Tr0m, 2026-10-23): an `Emerge` state whose synced timer drives everything on each client: the sprite drawn clipped at a ground line in `PreDraw` (even pixel steps), `BossTitleSystem.Show(DisplayName, epithet, hold)` once per client (a `localAI` flag), a camera lock through `CinematicCamera` for players within range, `PunchCameraModifier` shakes behind the `ScreenShake` config, `dontTakeDamage` and no contact damage until it ends. One-shot intro sounds remember the last tick played (`localAI`) so a timer resync never repeats them. A boss summoned by world interaction (a locked chest) or by an item with a custom spawn point sends a `CogpunkPacket` that the server validates and answers with `SafeSpawn.TryNewNPC(..., critical: true)`. A boss that bursts out of terrain clears only its own natural tiles, directly (`Tile.ClearTile`, no drops or per-tile dust), in a few bands over several ticks, each band reframed and sent as one tile square (`TrashTr0mSummon.ClearHeapRows`).

- **Combs of beams** (the Fungimancer's prism, 0.16.0): one projectile a volley (pattern and start across in `ai[]`, rolled by the server); `Colliding` is the comb's math (the target's box projected across the beams, its low edge modulo the period; along the beams, the sweep's front): O(1) a player, no projectile per beam. Drawn by one shader quad over the part of its box on screen (`Assets/Effects/PrismBeams`, the same math, the 2 px grid; since 0.82.0 its technique `Comb`, from `SporeArt`, §3.49), `ProjectileID.Sets.DrawScreenCheckFluff` raised so it draws while its box is in view though its centre isn't. A safe lane is measured across the beams from the player's own projection (20 x 42): a slanted lane must be wider than an upright one.
- **A phase that holds the idle mechanics** (the prism): skip the idle clocks in that phase and drop a queued one-shot (the burp) as it starts (synced with the state change). **A debuff on every player from a phase** (the prism's Confused): a `ModPlayer` on each client reads the boss's synced phase (`FungimancerSystem.TrackedBoss`: the index the AI tracks, no search) and adds the buff to its own player for the phase's ticks left; vanilla's immunities still count.
- **Hostile projectiles that burst on a player** (the mushroom missile, 0.16.0): a hostile hit is seen only on the hit player's client, so the server judges the touch from its own copy (the boxes with a few px of slack) and kills it; `OnKill` on the server spawns the blast (a circle in `Colliding`, hurting only its first ticks; vanilla Dynamite's reach is 250 x 250, decompiled `Projectile.PrepareBombToBlow`) with the projectile's own damage (already the mode's). A timed burst gets a fuse as long as the tier's telegraph that shows the reach (a dashed ring in the hostile colours).
- **Spawns near terrain** (0.16.0): anything a boss spawns where its ring or body may sit in the rock goes through `Core/Safety/SpawnSpots.TryFindClear(bottom, w, h, tiles)` first (the nearest open box over a fixed offset table; refuse when none); a hazard dropped over a player also needs its fall open (`Fungimancer.OpenFall`: climb the column from the head, as wide as its sway, a tile at a time).
- **Aiming arms without snaps** (the Jade Golem, 2026-11-10b): keep the aim a continuous angle (eased towards the goal, the turn capped per tick), draw the arm from its own overlay sheet in fine steps (5 degrees) between the middle and near planes (override `PreDraw` while aiming), and let the generator export the hand's reach from the shoulder so the ray, the aim line and the charge always leave the hand: never quantise the shot to the arm's frames.
- **Thieves** (the Delivery Drone, 2026-11-10b; the Amazonian Drone until 2026-11-11): the server takes the item (`TurnToAir`, `active = false`, `MessageID.SyncItem`, as vanilla's coin thieves do), keeps a clone and drops it back whole on death (`SafeSpawn.TryNewItem(source, rect, Item)`: stack, prefix and modded data kept); clients draw it from its type in an `ai[]` slot. "Out of view" on the server: farther than `Main.maxScreenW` x `maxScreenH` (1920 x 1200, vanilla's biggest view) plus a margin from every player. A system that sends one uses vanilla's `Item.timeSinceItemSpawned`.

### 3.5 Biomes, tiles, world generation
- `ModBiome`: `IsBiomeActive` reads a tile count gathered in `ModSystem.TileCountsAvailable(ReadOnlySpan<int> tileCounts)`. Also set `Music`, backgrounds, `WaterStyle`, and the bestiary icon (`_Icon`).
- Spawns: `SpawnChance(NPCSpawnInfo info) => info.Player.InModBiome<FoundryBiome>() ? 0.25f : 0f;` (tune it in D3).
- World generation: `ModifyWorldGenTasks(List<GenPass> tasks, ref double totalWeight)`. Find the vanilla pass by name (for example `"Shinies"`), insert a `GenPass` after it, and use only `WorldGen.genRand`. Set `progress.Message` from localization.
- Animated tiles use `AnimationFrameHeight` + `AnimateTile(ref int frame, ref int frameCounter)`, kept O(1).
- **Replacing a vanilla region** (the Junkyard replaces the left beach/ocean): insert one late `SafeGenPass` after "Micro Biomes" (Calamity's Sulphurous Sea uses the same slot), rebuild the whole strip (`GenVars.leftBeachEnd` = 300–380 tiles on every world size), unregister `Main.chest`/`Main.sign` entries inside it first. **Keep vanilla's big structures out instead of shrinking around them** (2026-10-22): right after "Reset" mirror a left Dungeon to the right (`JunkyardLayoutPass`: every side-dependent pick is made in Reset, mirroring uses no RNG), right after "Terrain" claim the footprint with `GenVars.structures.AddProtectedStructure` so every `CanPlace`-aware structure stays out (`JunkyardReservePass`), and swap the vanilla "Shimmer" pass for a capped wrapper that places it past the footprint and falls back to vanilla (`ShimmerPlacementPass`, via `GenPassUtils.Replace`); `ShimmerMakeBiome` and the Dungeon never ask the structure map. After reserving, `CanPlace` always fails inside your own area, so the region's last safety net scans tiles (dungeon/temple brick and walls, Shimmer liquid) instead. No custom liquids in 1.4.4 (no ModLiquid; liquid arrays are sized `LiquidID.Count` = 4). **A biome liquid is vanilla water restyled the Calamity way** (2026-10-23, Sulphurous Sea pattern): `ModBiome.WaterStyle` returns a `ModWaterStyle` (client-only; textures: water 48x1360 = 16 frames of 80 px + the calm surface strip at y 1280, `_Block` 306x16, `_Slope` 72x16; waterfall 512x40; droplet gore 18x300; from `art/junkyard/make_tar_art.py`), and a `ModPlayer` applies the liquid's effect while `Player.wet` inside the biome (see `Content/Junkyard/Tar/`). Vanilla draws water opaque in a background pass and at 60% in front of entities, so keep the texture opaque. Only for something that must not behave like water, fall back to non-solid tiles drawn by a vanilla `Overlay` at `RenderLayers.Entities` (register/unregister through `Core/Hooks/SceneOverlayRegistry`). Store the region as rectangles in a `ModSystem` (saved by name, sent in `NetSend`) and test them in `IsBiomeActive`: O(1), no tile counting.
- **Built structures from text blueprints** (Old Brass Town, 2026-11-03, `Content/OldBrassTown/Generation/`): draw each building as ASCII rows (`OldBrassTownBlueprints`, legend in its doc), write blocks and walls straight into the tiles, queue the furniture and place it afterwards with `WorldGen.PlaceObject` (anchored at the tile's `TileObjectData` origin: tables/pianos bottom-middle, chests/kegs bottom-left, chairs bottom with `direction` for the facing, hanging lanterns top) and `PlaceChest`, standing pieces first, then what stands on them (mugs on tables), then lanterns and torches; `RangeFrame` the area at the end (vanilla's `Item.NewItem` returns early while `WorldGen.gen`, so furniture a carve cut through just vanishes). A region carved inside another biome (the desert hive) can't use `CanPlace` either (`DesertBiome.Place` claims its whole area), so it scans for forbidden tiles like the Junkyard; anything it digs *outside* its cleared footprint (tunnels) stops at liquid and at frame-important or `GeneralPlacementTiles`-false tiles, so no chest loses its tile. Mark your own generated blocks `GeneralPlacementTiles` false. `tools/sim/old_brass_town_sim.py` checks the blueprints (`--check`), replays the pass and renders it, and `--sweep N` generates N seeds per world size to prove every building fits.
- **Building over a vanilla feature** (the Fundamental Ruins over a spider nest, 2026-11-10b, `Content/Secrets/Generation/FundamentalRuinsPass`; a fixed 224x120 map since 2026-11-11b, centred on the nest, with random spots and a bounded sweep of the caverns as fallbacks): run after "Final Cleanup"; find the feature by its wall (Spider Wall, `WallID.SpiderUnsafe`), flood-fill each once with a cap; pick with `WorldGen.genRand`; `GenVars.structures.CanPlace(rect, allTrue, pad)` checks only the protected structures (the default tile set refuses pots and cobwebs, which every nest has), plus your own forbidden blocks (dungeon, temple, hive, shimmer); clear objects cell by cell (no `KillTile`: no drops, no chained framing; chests out of `Main.chest` too); fall back to open caverns so it always generates. (Its 2026-11-10b forcefield of solid see-through tiles was replaced on 2026-11-11 by a drawn shield and an unbreakable arena: see **Visual-only gates** and **Unbreakable blocks** below. Generation that must not be cut through fills the footprint solid first and carves its passages, so no old cave opens a way round them.)
- **Unbreakable world objects** (the Fundamental Stones, 2026-11-10, `Content/Secrets/`): a frame-important multi-tile with no anchors (`AnchorData.Empty`), written whole by world generation (`FundamentalStones.TryPlace`: refuses a spot with anything but loose cuttable plants in it), `TileFrame` returning false (never reframed or broken by neighbours), `CanKillTile`/`CanExplode`/`CanReplace` false, lava/water death off, `CanBeClearedDuringGeneration` false and `UnbreakableGround.Register(Type)` so the block under it stays (since 0.63.1, §3.29); read with `RightClick` (local UI drawn in world space, the runes as pixel-art glyphs: the fonts can't draw them). Old Brass Town is shown to players as **Westworld** since 2026-11-10 (localization only; the code and saves keep `OldBrassTown`).
- **Unbreakable blocks** (the Fundamental Ruins' Ancient Brick, 2026-11-11): `CanKillTile` false (vanilla's actuators ask `WorldGen.CanKillTile` too, decompiled `Wiring.DeActive`), `CanExplode`, `CanReplace` and `Slope` false, `TileID.Sets.CanBeClearedDuringGeneration` false. Generation that carves near them tests the tile first (the ruins' `Brick`/`Open`), so a later passage never overwrites them.
- **Visual-only gates over a world object** (the Fundamental Stones' shields, 2026-11-11): no tile and no wall. The object's top-left tile calls `Main.instance.TilesRenderer.AddSpecialPoint(i, j, TileDrawing.TileCounterType.CustomNonSolid)` in `DrawEffects`; `SpecialDraw` then draws the effect after the tiles, in screen space (no `offScreenRange`), with `new Color(255, 255, 255, 0) * opacity` (additive in vanilla's premultiplied batch). The gate is a world flag synced with the world data (`NPC.SetEventFlagCleared` sends `WorldData`), so it falls on every client at once; a one-shot break effect remembers per client whether it saw the gate up (an `sbyte[]` reset in `ClearWorld`), and the object's `MouseOver`/`RightClick` read the same flag.
- **A world object on a townsperson's wall** (the wanted poster, 0.16.0, `Content/Secrets/Wanted`): the server picks a housed townsperson (`!homeless`, `homeTileX/Y`), scans a fixed box round the home tile for a 2x2 of empty, liquid-free tiles over `Main.wallHouse` walls with a floor 2-6 tiles below (a reservoir pick), writes the frame-important tiles itself (no anchors, `TileFrame` false: the Fundamental Stones' rules) and sends a tile square; a `GlobalWall` keeps the wall behind it (`KillWall` fail, `CanExplode` false). A click asks the server (`WantedPosterPacket`: that tile is the poster's top-left, the sender alive within reach), which clears only those tiles and sets the world flag. A marker over it is a special point drawn after the tiles.
- **A quest that moves daily** (the Wanted Bandit, 0.16.0): the place is a byte saved by name and sent in `NetSend`, re-rolled at the server's dawn (`Main.dayTime` turning true, seen in `PostUpdateWorld`). The quest's NPC is a subclass of the enemy it is (its AI, sheets and loot rules; `Texture` pointed at the parent's; hidden from the bestiary) with its own `SpawnChance` (the day's place; never two: a tracked index, no `AnyNPCs`), made elite on its first server update (`EliteNPC.TryMakeInfernal`), its escorts spawned through `EliteEscortSource` (never ranked).
- **Biome intro title:** `BiomeTitleSystem.Show(DisplayName)` from `ModBiome.OnEnter`, guarded by `player.whoAmI == Main.myPlayer` (client-local UI, nothing synced).
- **Metroidvania areas from a text map** (the Fundamental Ruins, 2026-11-11b: "based on hollow knight metroidvania areas"): the area is drawn by hand as rows of characters, one per 2x2-tile cell (`FundamentalRuinsLayout`: rock, air, air before columns, platform, ledge, water, spikes, rubble, the arena's block, glyph and chest anchors, entrances), carved into a footprint filled solid first and mirrored half the time; rock within 2 tiles of a passage turns to the area's brick afterwards (one pass, a Chebyshev distance, no per-room shells), the special rooms (the domed arena) are built by code over their reserved block. Design it as a graph (entries, a hub with the locked door seen early, wings ending in the keys on dead ends, shortcuts behind breakable rubble, a platform or ledge every 2-3 cells up every drop) and render it with the sim, which reads the same rows from the C# file. Pools sit in pits (water spreads over a flat floor and drains down an open shaft).
- **Doors opened by world progress** (the ruins' Sealed Gate and its three Rune Glyphs, 2026-11-11b): the keys are world flags (`WorldFlagSystem`, saved by name, sent with the world data); a click asks the server (directly in singleplayer, else a `CogpunkPacket` the server checks: that tile is that key, the sender's living player within reach); the door is a solid frame-important multi-tile (like vanilla's closed doors) that nothing breaks, removed by the server with its own tiles only (`ClearTile`, `RangeFrame`, `NetMessage.SendTileSquare`) and announced (`ChatHelper.BroadcastChatMessage`). Its sockets and the keys' glows read the flags in `PostDraw`; one-shot effects play on clients that saw the old state ("seen" arrays and flags reset in `ClearWorld`, so a world loaded already open plays nothing).
- **A puzzle of world objects** (the Fundamental Stones, 2026-11-24, `Content/Secrets/`; its rule since 0.78.0): what a reader knows is per character (`GhedalariScript.Knows`: a sigil researched in the Mystery of the Past, or a word the Last Ghedalari has explained in front of them, `GhedalariWords`), what is awake is the world's: a flag per stone and one for the whole (`FundamentalStoneAwakening`, `WorldFlagSystem`), decided on the server; a touch asks through `StoneTouchPacket` (that stone at that spot, the sender alive within reach). Any unsealed stone wakes; the server alone writes down in which order they woke (saved, never sent: a client can't be asked what it was told), and judges when the last one wakes, after a pause everyone can see. A world saved under older rules is brought into line once (`CatchUp`). Clients play a stone's change once, from a per-client "seen" state compared in the stone's `DrawEffects` (as the shields). Test every order there is, not a few: 120 take no time when the test calls the system's own tick.
- **Spawn pools:** a biome that hosts only Cogpunk creatures removes entry 0 (vanilla's own choice) in `GlobalNPC.EditSpawnPool`, tested on the spawn tile, keeping invasions and pillar zones (`JunkyardSpawnRules`).
- **Fishing pools** (the Koi, 2026-11-12): vanilla refuses to fish in fewer than 75 water tiles ("Not Enough Water", decompiled `Projectile.FishingCheck`; 75 is also full power near the top of the sky: 300 x the 0.25 atmosphere floor), so a pond meant for fishing holds 75+ tiles (Coghaven's is 14 x 6). A catch special to a place: `ModPlayer.CatchFish` after vanilla's roll, replacing one rarity tier's catch (the Koi takes the sky's uncommon slot, the Damselfish's) and leaving crates, quest fish and enemies alone.
- **Buff stations last until death** (2026-11-12, `Content/Furniture/BuffStationRules`): vanilla's `BuffID.Sets.TimeLeftDoesNotDecrease` (only the local player's buff time ever counts down) plus `Main.buffNoTimeDisplay`; death clears every non-persistent buff. Vanilla's sets are given back their old values on unload. A new station calls `BuffStationRules.MakeUntilDeath(Type)` from its buff (the Steam Injector).

### 3.6 Animations: quick API
| Object | API |
|---|---|
| Item (inventory and world) | `Main.RegisterItemAnimation(Type, new DrawAnimationVertical(ticksPerFrame, frames));` + `ItemID.Sets.AnimatesAsSoul[Type] = true;` |
| Projectile | `Main.projFrames[Type] = n;` + `frameCounter` in `AI` |
| NPC | `Main.npcFrameCount[Type] = n;` + `FindFrame` |
| Tile | `AnimationFrameHeight`, `AnimateTile`, `AnimateIndividualTile` |
| Glow | `_Glow` texture drawn in `PostDraw` with full brightness or additive blend |
| A part that turns on its own clock (the Cursed Conductor's turbine vanes) | A sheet of its own, its frame from the owner's visual clock (no sync). Since 0.81.0 it is drawn *under* the plane it belongs to, whose sheet has a hole there: so cloth that hangs over the hole covers it, and no per-frame offsets are needed but the sway of the set (`RotorShift`). |
| Layered boss (multiplane rig) | Generator under `art/` renders each layer's poses, packs them into atlas pages (`Name.png`, `Name_Page1.png`...) and writes `*RigData.cs`; `PreDraw` returns false and calls `DepthLayers.DrawFrame` far -> middle (+ `_Glow`) -> near with `DepthLayers.Shift` parallax. **No pose snaps (user, 2026-10-26):** every attack reaches its key poses through in-betweens (lift, rise, cock back, a strike/smear frame, settle, lower; jaw and spit wind-ups and follow-throughs; death tweens), chosen in the pose function from the synced timer. Root motion: move the NPC only on frame changes where a planted part drags, by exactly the art's step (`TrashTr0m.DoCrawl`; the sim checks 0 px hand slip). |
| Small layered enemy (grid planes) | (Flyers too: the Coghawk, 2026-11-03, draws through `GridWalkerNPC` with `noGravity` and its own steering.) Three vertical grid sheets of equal cells (`Name_Far`, `Name` = the NPC texture, `Name_Near`, optional `Name_Glow`) from a generator that also writes the cell sizes and origins to a `*RigData.cs`; inherit `Core/Templates/GridWalkerNPC` (moved out of the Mech Army 2026-10-28; `MechWalker` adds the machines' haste and immunities) or call `DepthLayers.DrawWalker` (horizontal parallax only, so feet stay planted). |
| Armor (worn) | `AnimatedEquip.Register(this, EquipType.X, frames, ticks)` in the item's `Load()`, plus `<Name>_<Type>_<n>.png` copies of the equip sheet (n = 1..frames-1). Frame 0 stays the `[AutoloadEquip]` texture. Swapped in `FrameEffects`; shows frame 0 while paused. Preview: `tools/sim/armor_preview.py`; armor layout shapes: `art/templates/armor_layout.json`. |

### 3.7 Localization & cross-mod
- tModLoader keeps adding keys to `Localization/en-US_Mods.Cogpunk.hjson`. Mirror every new key into `pt-BR_Mods.Cogpunk.hjson` in the same change.
- Cross-mod integration goes only through `ModLoader.TryGetMod("BossChecklist", out Mod bc)` + `bc.Call(...)` in `PostSetupContent` (ExampleMod `ModIntegrationsSystem`). No hard `modReferences` to content mods.
- **Chat tags of our own** (the Ghedalari script, 2026-11-24): `ChatTagRegistry.Register<T>(tag)` on clients in a `ModSystem.Load` and `Unregister` in `Unload` (vanilla has no removal: reflection on `ChatManager._handlers`, wrapped). The handler's `Parse(text, baseColor, options)` returns a `TextSnippet` subclass that overrides `UniqueDraw` (return true; the size even when only measuring; draw nothing for an empty `Text`), `GetStringLength` (vanilla's word wrap measures with it) and `CopyMorph` (the wrap copies and splits snippets with it: keep the glyph). Vanilla parses tags in NPC dialogue (`Main.TextDisplayCache` -> `Utils.WordwrapStringSmart`), chat and mouse text, and calls `OnHover` for the hovered snippet (`CheckForHover`). The shadow pass draws the snippet again in black at offsets (`DrawColorCodedStringWithShadow`).

### 3.9 Invasions and area buffs (built 2026-10-27, `Core/Events/`, first used by `Content/MechArmy/`)
- **An invasion inherits `Core/Events/CogpunkInvasion`** (a `ModSystem`), which re-implements vanilla's goblin-army rules line for line (decompiled `Main.StartInvasion`, `UpdateInvasion_Inner`, `InvasionWarning`, `NPC.SpawnNPC`, `NPC.NPCLoot`, `Main.DrawInvasionProgress`): size 80 + 40 per player with 5 Life Crystals, the approach from a world edge at `desiredWorldEventsUpdateRate` tiles a tick with "approaching from the west/east" (at once, then every 3600 ticks) and "has arrived", surface players within 3000 px of it (or near a town NPC 2 in 3 once it is mid-world) getting only its roster at spawnRate 20 / maxSpawns 5 x (2 + 0.3 x players), kill credit per roster NPC (`KillValue`, vanilla's `InvasionSlotCount`), "has been defeated" plus a `WorldFlagSystem` downed flag. The subclass supplies `FlagName`, `CanHappen` (the progression gate), `NaturalChanceDenominator`, `KillValue`, `FillPool` (the roster: weights, caps, minibosses by `Progress`), `IconPath` and `BarColor`; localization under `Mods.Cogpunk.Events.<ClassName>` (`DisplayName`, `ApproachingWest`, `ApproachingEast`, `Arrived`, `Defeated`).
- **One invasion at a time:** it won't start while any invasion (vanilla or Cogpunk) or the Old One's Army runs; `InvasionItemGuard` refuses the Goblin Battle Standard, Pirate Map and Snow Globe while one of ours runs; `InvasionDirector` cancels a vanilla invasion that starts during ours (or on the dawn ours wins) before vanilla's first warning. The dawn roll skips lunar events, lanterns, a morning Eclipse and the OOA, like vanilla's.
- **D2:** the server owns the state and saves it with the world (by name, clamped on load); clients get `Active`/`Size`/`SizeStart` in `NetSend` (joining players) and `InvasionStatePacket` (start, each kill with a "show the bar" flag, the end). The progress bar (`InvasionProgressBar`) is client UI in vanilla's layout and fade, shown after a kill or while near the invasion in vanilla's "near invasions" mode, and sits above vanilla's bar if a moon event shows one.
- **Spawns** go through `InvasionRules` (global `EditSpawnRate`/`EditSpawnPool`), which decides each player's zone once per tick (`CogpunkInvasion.ZoneOf`, server only) so other rules can defer to it (the Junkyard's rate does). The boss rule still wins: no spawns near a living `BossNPC`. A big NPC that must not spawn inside terrain overrides `ModNPC.SpawnNPC` to search a clear spot and returns `Main.maxNPCs` when there is none (see `Jaeger`, named `Yager` until 2026-10-28: `[LegacyName("Yager")]`).
- **Testing:** a `ModCommand` per invasion (`/mecharmy start|stop|win|status`), singleplayer or the dedicated server console only.
- **Area buffs on enemies** (the Annoy-o-tron's alarm) use `Core/Systems/NPCHaste` (+50% speed, refreshed by the source every few ticks on every side from synced positions, no packets). Cogpunk NPCs set `CogpunkSets.SelfHasting` and read `NPCHaste.FactorOf(NPC)` in their AI (top speed, acceleration, animation rate: root motion stays exact); every other enemy gets a generic extra half step in `PostAI` through `Collision.TileCollision` (horizontal only for walkers). Hasted enemies pulse ember red (`DrawEffects`).
- **Kamikaze enemies** detonate on the server (touch test against player hitboxes with a few px of slack), spawn a synced hostile blast through `SafeSpawn` (a circle in `Colliding`, hurting only in its first ticks), credit the invasion and remove themselves with `SyncNPC`; killed first, they only pop. Vanilla hurts players with knockback 4.5 whatever a hostile projectile's own value is, so a stronger push goes in `ModifyHitPlayer` (`modifiers.Knockback *=`). Mind how fast it grows (decompiled `Player.Hurt`: velocity = knockback sideways and knockback x 7/9 upwards): on flat ground 4.5 carries a player about 5 tiles, x1.5 about 11 and x2 about 20 (the Beat-Boxer's spring punch, 2026-11-03, settled on x1.5).
- **Random mishaps are rolled on the server and replayed from synced state** (the Boombot's trip, 2026-10-28: a 2% roll every 60 ticks of sprinting; stumble, fall, roll on its momentum, fizz for the telegraph, blow up where it stops). The launch velocity rides the state change; friction and wall bounces run the same on every side; a hitbox that changes with the state (the ball while rolling) is fitted every tick on every side, bottom kept in place.
- **Drops:** event enemies drop coins at their goblin anchor's `value` (set `NPC.value` to the anchor's decompiled number, so every mode scales the same) and slice materials through `ModifyNPCLoot`. A drop whose odds change once it has dropped in a world (the Alarm Head: 1 in 10, then 1 in 100) subclasses `CommonDrop`: it picks `chanceDenominator` from a `WorldFlagSystem` flag in `TryDroppingItem` (server), sets the flag on success and sends `WorldData`, and reports the current odds to the bestiary (`AlarmHeadDrop`).
- **Friendly support minions** (the Alarm Head's Alarmobô, 2026-10-28) buff players without packets: every client runs the minion and calls `AlarmPlayer.Hear()` for its own local player when in range; the count is keyed by `Main.GameUpdateCount` and read on the next tick in `PostUpdateEquips` (vanilla updates players before projectiles). Several stack.

### 3.10 The Combinator (built 2026-11-12, `Content/Combinator/`)
- **The product is the augment itself, rebuilt** (`CombinationRules.Rebuild`: an `ItemIO.Save`/`Load` round trip without its prefix, so its `ModItem` and every global's data come along) carrying `CombinedWeapon` (an instanced `GlobalItem` on weapons): the base and the augment kept whole (prefixes and modded data, for taking it apart) and the player's name. Taking it apart rebuilds the augment from the product with its own prefix back (whatever its data gathered while combined stays), the stored copy if that fails. Being the augment's type keeps every vanilla shot keyed on `sItem.type` and every `ModItem` hook of the augment working. Its stats are rebuilt from scratch by `CombinedWeapon.Recompute` (from `ContentSamples` samples: reforges ignored) whenever tModLoader rebuilds the item (decompiled `ItemIO.Load`/`Receive`: `SetDefaults`, `Prefix`, then the globals' data; `ResetPrefix` round-trips through `ItemIO.Send`/`Receive`), writing every field a prefix touches and re-applying the item's prefix once. `NetSend` carries both parts (nested `ItemIO.Send`); `Clone` deep-copies them.
- **The base's passives** are `CombinatorTrait`s from one table (`CombinatorTraits`: vanilla's from the decompiled `Player.IsAmmoFreeThisShot` and `Player.StatusToNPC`, ours from each weapon's constants), run on the product's own hits (`CombinedWeapon`) and on its projectiles (`CombinedProjectile`: tagged in `OnSpawn` by `EntitySource_ItemUse`, one level of `EntitySource_Parent`, the base's type synced in `SendExtraAI`). **Every new weapon decides what it lends** (2026-11-12, "compatibility for all future weapons"): its `ModItem` implements `Core/Combat/ICombinatorPassives` (asked once at load; any mod's weapon may), or it gets a `Register` line in `CombinatorTraits`, or `nameof(It)` goes in `CombinatorTraits.NoPassives`; `python -P tools/check_combinator.py` fails until it does. A weapon in none of them (another mod's) lends what its own projectile tells (`ProjectileID.Sets.CultistIsResistantTo`: homing; `ProjectileID.Sets.Explosive`: a burst).
- **The look** is made at runtime (`CombinedSprites`: the two textures read back with `GetData`, glued on the 2 px grid, cached per pair, disposed on unload); the inventory and the world draw it from the global's draw hooks, the hand through `CombinedHeldItemLayer`, which swaps the texture in the entries vanilla's `HeldItem` layer added and moves the origin by the item's own offset in the glued sprite (mirrored for a flip). A swung blade's hitbox is scaled to it (`UseItemHitbox`).
- **Multiplayer** (D2): vanilla resyncs an inventory slot only when its type, stack, prefix or `NetStateVersion` changed (decompiled `Main.TrySyncingMyPlayer`, `Item.IsNetStateDifferent`), so anything that swaps an item for another of the same type and prefix (a product and its stand-in when a weapon is combined with its own kind, a rename) calls `Item.NetStateChanged()` (`CombinedAltPlayer.MarkReplaced`). The product's data rides `NetSend`, so messages 5, 21 and 32 (inventories, the world, chests) carry it.
- **The base's right click** (`CombinedAltPlayer`): a stand-in of the base's type (a copy of the base inside the product, with its modded data) swapped into the held slot for exactly that use and swapped back when it ends; it is favorited, undone before a death drop (`PreKill`) and a save (`PreSavePlayer`), and any stray one turns back into its product or disappears. A right-click skill that isn't an item use asks `Core/Combat/RightClickOwner` (the Metal Wrench's parry).
- **The window** is drawn and handled in an interface layer after vanilla's inventory, the way vanilla does its reforge slot; the slots belong to `CombinatorPlayer` (saved, handed back on close or next entry). The parts are stocked by `CombinatorSystem` (world gen, then once on older worlds, world flags); the Wall of Flesh's `BlueprintDrop` sets its flag the moment it drops.

### 3.11 Research: knowledge points and the node tree (built 2026-11-18, `Content/Research/`)
- **The rules (user, 2026-11-18):** every character starts with an Ancient Research Book (`ResearchPlayer.AddStartingItems`; older characters get one on their first `OnEnterWorld`), which with wood and clay makes the Ancient Research Table; right-clicking it opens the tree (`ResearchUISystem.Open`: a vanilla fancy UI, `IngameFancyUI.OpenUIState`, closed by the inventory key, death, walking away or losing the table). **Unlocks are per player** and permanent. A node can cost knowledge points, need other nodes (`Requires`), need a step in the world (`Condition` + `ConditionText` for its progress line), take items (`Items`: consumed **left to right, top to bottom**, i.e. inventory slots 0-49 in order), be **hidden** until `Reveal` holds (it then stays seen), give a `Passive` (applied in `PostUpdateEquips` on every side) and/or unlock `Recipes` (`ResearchRecipes` adds a `Condition` to every recipe making those items). **Lines are drawn only for `Links` the user specifies.** Its icon is an item (`IconItem`; a recipe node shows the item it unlocks); its name and text are `Mods.Cogpunk.Research.Nodes.<Name>`.
- **Adding a node:** one `Add(new ResearchNode { ... })` in `ResearchNodes.PostSetupContent`, **appended at the end** (the index is the sync bit), a `Column`/`Row` (row 0 at the bottom), and its two localization keys in both languages; add a balance row to `docs/balance/research.csv`.
- **Knowledge tasks** (`KnowledgeTasks`, one point each, **once per character**, saved by key: never rename one): the owner's client detects individual ones (biomes, chests, coins, angler quests, pickups, purchases, the Combinator, Fundamental Stones) and calls `ResearchPlayer.Grant(key)`; the server detects world ones (the world's first kill of each boss or mini-boss: `ResearchWorld.OnBossKilled`, counted on the part that finishes it; the world's first clear of each event, polled from vanilla's flags and `CogpunkInvasion.Downed`; events already done when a world loads pay nothing) and kills by one player (Pinky, Gnome), and tells clients with `ResearchGrantPacket` (a kind byte and an int, no strings). A new task: a key constant, the detection, `Mods.Cogpunk.Research.Tasks.<Key>` in both languages.
- **Secret nodes** (user, 2026-11-18): a node with a `Reveal` predicate stays hidden (and can't be unlocked: `Blocker.Hidden`) until it holds; `ResearchPlayer.CheckReveals` (owner, every 30 ticks) then keeps it for good and says "Knowledge expanded!" in chat (a manual says it itself and calls `QuietReveals`). Sources so far: a boss's crafting manual read (`ReadManual(p, nameof(TheManual))`: the Scrap Manual's three), a place visited (Just the Tip: the marble task), and a world flag (Bundle Up!: any player of the world has had all seven gem staffs; the owner's client reports it once a session with `GemStaffsPacket`, the server sets `ResearchWorld.AllGemStaffs` in `WorldFlagSystem` and sends WorldData).
- **Teasers and more secrets** (user, 2026-11-19): `Teaser = true` shows a hidden node as a question mark until its `Reveal` holds: Dilated Pupils, Slimed! and Calcified wait for the Eye of Cthulhu, King Slime and Skeletron (`BossDown`: the vanilla flag or the player's own boss task), in column -4. A manual can reveal several nodes: the Sheriff's Law Book reveals Bring a Knife (the Bandit's Dream recipe) and Trigger Finger, in column 4. Heat Management (row 3 of the arch) lets an overheated player stand still (`SteamPlayer.SetControls` skips the forced run; user, 2026-11-23, replacing the first wording's 10% resistance).
- **Where nodes go** (user, 2026-11-18: secret nodes "should not be on top of the main progression arch ... they should always be at the side or down"): the main arch grows up from The Basics in columns -1..1; secret nodes go beside it (columns -3 and 3, rows 0 up: the Scrap Manual's on the right, the world's on the left; a new source gets its own column, +-4 next) or below row 0, never above the arch.
- **The window pans** (user, 2026-11-18: "add draggability on the menu ... left right top and down"): hold the left button anywhere in the field (a node too) and move past 6 px; the release is then not a click; the pan is clamped to the visible nodes' bounds (`ResearchTreeView.ClampPan`), so a far node is always reachable and the tree can't be lost.
- **Links are hand-drawn** (user, 2026-12-03, 0.15.0: "they should look more hand draw"): `ResearchTreeView.DrawLink` draws one pen stroke on the 2 px grid (a blot where it lands, thin as it starts and lifts, a gentle per-link wander from a seed so it never shimmers) and an open head of two strokes of unequal length, every line's dark under-stroke first and then every line's ink; lines off the field are skipped. Proof: `docs/media/2026-12-03_research-hand-drawn-arrows.png` (`tools/sim/update_0_15_0_sim.py` replays the C#).
- **Tabs** (user, 2026-11-24: "a new tab that appears once the player has interacted with a fundamental stone ... called "mystery of the past""): a node's `Tab` (`ResearchNodes.MainTab`/`MysteryTab`); the tab strip shows once `ResearchPlayer.MysteryTab` (a saved flag set by right-clicking any Fundamental Stone, or by an earlier reading) and the field moves down to make room; only the shown tab's nodes are laid out, drawn, hovered and counted for the pan. A node can show a Fundamental Stone glyph instead of an item (`IconGlyph`).
- **More node kinds** (2026-11-24): an item cost of `Distinct` kinds (one each of the first N kinds met in slot order: "5 different potions"); a teaser's own hint (`TeaserHint` -> `Mods.Cogpunk.Research.Hints.<key>`); reveals by a station found (`FoundAlchemyTable`/`FoundCookingPot`: the owner's client scans vanilla's crafting reach every 30 ticks, since vanilla's `AdjTiles` only runs with the inventory open, and the inventory; saved); a link drawn sideways between nodes on one row. Crafting effects go through `ResearchCrafting` (a `GlobalItem.OnCreated` for brews, a consume-ingredient callback on Cooking Pot recipes added in `ResearchRecipes.PostAddRecipes`).
- **Once seen, always seen** (user, 2026-11-24: "when a "?" is revealed or unlocked it should never return to "?" again"): a reveal is remembered on the character (`ResearchPlayer.revealed`, saved), as is every unlocked node; `Visible` checks the memory first, so a condition that stops holding (a robe sold, a station left behind) never hides a node again. The window re-checks the reveals as it opens (`CheckRevealsNow`).
- **Forks** (the Jade Loong and the Jade Behemoth, 0.34.0, `ResearchNodes.AddJadeCoinChain2`: "one blocks when the other is unlocked, then the paths unite on the following node"): each branch's `Condition` is "not the other", its `ConditionText` a warning while it is open and "Sealed" once the other is had (`ForkText`); the node where they meet has no `Requires` but a `Condition` of either, with `Links` to both. A retired node's saved name can't be reused (`ResearchPlayer.LoadData` refunds and drops it on every load): the new Jade Menagerie is saved as `JadeMenagerie2`.
- **Secret quests** (user, 2026-12-03, 0.16.0: "completed secret quests should get a green checked mark on the node"): a `Record` node in the Secrets tab, filled in for every character of a world from a world flag (`ResearchPlayer`'s 30-tick check calls `DiscoverSecret`, so a character joining later gets it too), with `StatusText` (a line in its tooltip: the quest's progress, "Last seen at: ...") and `Completed` (a green check drawn on the node, `ResearchTreeView.DrawCheck`, and "Completed!"). A new artifact's record node is appended at the end (`AddArtifactRecords`).
- **Research-locked recipes** (user, 2026-11-18: "items that i specify that are unlocked via research table should have their crafting locked (dont show) until its node is unlocked, even if it was already created before the research table update"): list the items in the node's `Recipes`; every recipe making them (ours or any mod's, old or new) gets the node's condition, so it doesn't show until the node is unlocked.
- **Progress can't be lost or farmed:** research lives on the character (never on the table or the world: breaking or moving the table changes nothing); every change queues vanilla's own in-game character save a second later (`WorldGen.saveToonWhilePlaying`), the sets locked against that save's thread; each task pays once per character; ore a player placed never gives the double-ore extra (`PlacedOres`, told to the server by the placing client).
- **Multiplayer:** the character's data is the owner's (saved with the player); the unlocked nodes' bits are synced to the server and the others (`ResearchSyncPacket`, the ModPlayer `SyncPlayer`/`CopyClientState`/`SendClientChanges` pattern, no per-tick allocation), because passives act on every side and the server rolls the double-ore drop (`ResearchGlobalTile.Drop`, for the player nearest the block). Item costs are taken on the owner's client; vanilla resyncs the changed inventory slots itself (decompiled `Main.TrySyncingMyPlayer`).

### 3.12 The user's own art (2026-11-18)
When the user hands over a sprite ("just resize to match terraria but keep the detail and style"), use it, don't redraw it: copy the image into `art/<area>/reference/`, read it on its own pixel grid and shrink it by area with `art/bosses/jadey/user_art.py` (`measure_grid` once, write the grid down; `native`, `to_palette` with the ramps the sprite may use, `shrink` with outline/rim weights, `tidy`), then redraw by hand only the details too small to survive the shrink (the glaive's emblem, the mace's links and pierced crosses), keeping their layout and colours. A colour the palette lacks gets a new ramp in `rig.py` and `cogpunk.gpl` (reported as a palette change). Poses of a bitmap are rendered by sampling it back through the pose's affine map from a 4x EPX copy (RotSprite's way: `make_jadey_loot_art.draw_glaive`), never turned at runtime.
**Never swap the user's design for a simpler redraw, and don't hand-finish a faithful trace** (user, 2026-11-18, the jade fox: after a procedural fox, "maintain most of the detail density level of the original i sent just remove the particles and resize without destroying the original design"; shown a hand-finished version and the plain traces, "Use this version as it was the best", the plain trace). A detailed painting (fur strands, scrollwork) shrunk by area turns to noise, so: keep only the image's largest opaque piece (drops the particles), map it to the palette, smooth each ramp's shades with a per-ramp median over ~4 of its pixels, then take each sprite pixel's most common palette colour with outlines weighted down (0.6) and gold up (1.6), and outline the silhouette (`art/coghaven/make_jade_fox_art.py`: `trace`, its settings, cached in a reference text file). Its texture is the detail the user wants: leave it. Size it as asked; animate it by moving region parts by whole pixels (legs sheared row by row, the fire's top waved), never resampled.
**An in-game sprite (another mod's, used with its author's permission) is taken exactly** (user, 2026-11-23, the fennec: "use the exact model just change color and add like 2 golden pixels"): find its grid in the screenshot (the period and phase that make the cells' centres most uniform), sample each cell's centre, snap to the sprite's own few colours, cut only the background; then change only what is asked (colours one for one, the named pixels). **Its animations are the model's own parts moved, nothing added** (user: "a hoping animation does not need to create legs but to add wave motion to its body or tail"): cut it into parts (head, body, tail), bob the head on the body (a squash hides the body's top row, a stretch repeats it), lift the front a pixel, bend the tail in column groups with a lag (a wave from its base to its tip), lean ear tips a pixel; no legs, motes or eyes that the model lacks (`make_jade_fox_art.pose`).
**"The expected 2x2 pixel doubling"** (user, 2026-11-23, the Fungimancer): a reference drawn on a fine grid (125 art px wide) reads as 1x detail in game; the 2x2 version is half its resolution, one art pixel per 2x2 block, reduced by part (each block's commonest material, that material's ramp step by lightness, a 3x3 vote against specks, a coloured outline outside, the rim light dropped: `make_fungimancer_art.half_model`), then the face and other small features drawn by hand at the new size and split into parallax planes (`split_planes`: the far plane carried under its occluder, the middle filled in under the near parts).

### 3.13 The alpha batch's systems (2026-11-25)
- **Slow motion around a point** (`Core/Systems/SlowMotion.StartZone(center, halfSize, ticks)`): entities whose centre is inside one of at most 4 zones update one tick in five (`ZoneSpeed`); all zones share one clock; dust is held while the viewer's screen centre is in a zone; capped at `MaxTicks`, cleared with the world. **Crit kills** (`Core/Combat/CritKillSlowMotion`): a `GlobalNPC` marks a lethal crit in `HitEffect` (message 28 carries `HitInfo.Crit` to every side), the server starts a zone in `OnKill` and sends `CritSlowMotionPacket` (validated coordinates); one **world-wide** 12 s cooldown (user); off through `CogpunkServerConfig.CritKillSlowMotion` (server-side, only the host or a single player may change it).
- **Enemy banners** (`Content/Banners/EnemyBanners`): one `ModBannerTile` with a style per enemy; the names in `Enemies` are the styles' order, so **a new enemy is appended at the end** (never inserted: placed banners keep their style), its NPC calls `EnemyBanners.SetBanner(this)` in `SetDefaults`, its art is a cell of `art/banners/make_banner_art.py`; 50 kills a banner (vanilla), 10 for the rare ones in `Rare`. Bosses and mini-bosses get none (user).
- **The economy** (`docs/balance/economy.csv`): `Content/Economy/ShopPrices` (+60% on every coin price in a town NPC's shop through `ModifyActiveShop`'s `shopCustomPrice`; the Tavernkeep excluded, user), `ReforgePrices` (the value x1.6 in `ReforgePrice`, before vanilla's discount and /3), `Core/Hooks/SellPriceHooks` (a detour on `Player.GetItemExpectedPrice`: x0.4 when selling, never under 1 copper), `Content/QualityOfLife/MaxStack` (every stack of 2-9998 to 9999; coins left alone).
- **The Cogpunk Artifact Slot** (`Content/Equipment/CogpunkAccessorySlot`; user, 2026-12-29, 0.89.0): a `ModAccessorySlot` for artifact accessories only, shown locked (`IsVisibleWhenNotEnabled`) until the character has the secret node "Very Cog, Very Punk" (all four mechanical bosses, 4 points). It has no flag of its own: open is what the research bits say. See §3.56 before touching it: what is in it is saved by the class's name.
- **Polymorph and forced PvP** (`Content/Bosses/Fungimancer/Polymorph`): a debuff that turns the player into another sprite hides every draw layer but its own (`HideDrawLayers` over `PlayerDrawLayerLoader.Layers`) and draws the form (`Toadstool.AddFormDrawData`); other players' hits land on it even with PvP off the way vanilla's PvP does (the attacker's client: `Hurt(..., pvp: true)` then `NetMessage.SendPlayerHurt`, a per-player projectile immunity), checked only while someone is polymorphed (`PolymorphPvP.ToadCount`).
- **Senses** (`Core/Systems/SoundMuffle`, `Core/Visuals/ScreenFlash`): `SoundMuffle.Muffle(ticks)` plays every other sound at 20% (a detour on `ActiveSound.Update`, settings untouched) and dips the music through vanilla's `Main.musicFade`, with the `Tinnitus` ring on top; `ScreenFlash.Flash(ticks)` whitens the screen (halved by the Reduce Flashing option).
- **Floaty bosses' melee approach** (`BossNPC`): `TickMeleeBlend(melee)` slides `MeleeBlend` over `MeleeBlendTicks` (1.5 s), `FloatFocus` follows a melee target at `MeleeFocusFollow`, and the hover steers with `FloatSteer(Vector2.Lerp(far, near, MeleeAmount), ...)`; the blend rides `WriteDrift`/`ReadDrift`. Every floaty boss's hover goes through these.
- **Research additions:** a node can cost coins (`Coins`, paid on unlock), draw its own icon (`IconTexture`) and show a teaser's progress (`TeaserProgress`); world-wide tasks for each new kind of townsfolk (`ResearchWorld` remembers every kind that has lived in the world by name, so a respawn never pays; the Guide, the Travelling Merchant, the Old Man, town pets and town slimes don't count) and the world's first Shadow Orb or Crimson Heart; the Last Ghedalari moves in only once anyone has unlocked "Who is he?" (`ResearchWorld.GhedalariInvited`).
- **Altar recipes generated from the drop database** (`Content/Research/Altar/AltarRecipes`): after every mod's loot is in, each enemy's drops of 5% or less become a recipe from 1 of its banners (2 under 1 in 50) and each crate's non-stackable gear one from 5 of that crate, at a demon or crimson altar or the Demon Table, behind their research nodes.
- **Hitboxes:** `python -P tools/check_hitboxes.py [--png OUT]` must exit 0 for every new NPC and projectile: it places the hitbox on the art as the game does (RigData grid sheets and their `DrawAnchor`, vanilla frame sheets) and fails a hitbox bigger than the art or lying off it. A sprite whose size changes (the channel mushroom's growth) changes its hitbox with it (`FitStage`, the bottom kept), and a projectile that only hurts where it is drawn overrides `Colliding` (the spore cloud's frames).

### 3.14 The 0.2.0 batch's systems (2026-11-26)
- **Artifacts** (`Content/Artifacts`): an artifact is an item whose class name is in `ArtifactSystem.Names` (fixed order: its world flag `Artifact.<Name>` is saved by it) and which sets `CogpunkSets.Artifact[Type]`, `Item.ResearchUnlockCount = 0` and `ModContent.RarityType<ArtifactRarity>()`. Drop it only through `ArtifactDropRule(type, odds, test)` (never twice in a world: `ArtifactSystem.Available`; a dropped one blocks another until picked up or the world closes; secret: no bestiary line). The tag line, the one-artifact-accessory rule (`CanEquipAccessory`, vanilla and modded slots) and the pickup (`OnPickedUp`: the picker's client sends `ArtifactPickupPacket`, the server sets the world flag; the character gets its knowledge task `Artifact:<Name>` and its record in the research window's Artifacts tab) are automatic. The Combinator refuses them (`CombinationRefusal.Artifact`), drones skip them (`DeliveryDroneSystem.CanSteal`). Balance: D3 rule 11 (up to +80%).
- **Artifacts on the ground** (user, 2026-12-03, 0.16.0: "artifact itens should drop floaty (like the manuals) and with a shadder heavy light distorting aura glow effect"): every artifact type floats (`ItemID.Sets.ItemNoGravity`, set in `ArtifactSystem.PostSetupContent`), bobs a whole art pixel at full brightness and sheds sparks (`ArtifactGlobalItem`); `ArtifactAura` draws a banded bloom shader under them (`PostDrawTiles`, one batch, before the items) and runs a scene filter (`Filters.Scene["Cogpunk:ArtifactAura"]`, a `ScreenShaderData` subclass setting `uArtifacts` in `Apply`) that bends the finished scene round them, switched only when one enters or leaves the view. **Shaders** (`art/effects/*.fx` -> `Assets/Effects/*.fxc`): the Windows SDK's `fxc /T fx_2_0` (ps_3_0 inside; in Git Bash `MSYS_NO_PATHCONV=1`, or `/T` becomes a path), loaded with `ModContent.Request<Effect>` on clients only when `HasAsset`; a quad drawn through a SpriteBatch begun with the effect (the previous batch restored exactly), or a scene filter for the whole picture (vanilla applies them only when `!drawToScreen && Lighting.NotRetro`, decompiled `Main.DoDraw`: Retro and Trippy lighting get none, so never put gameplay information in one).
- **The cursor's mirror** (0.17.0: an artifact destroyed on equip, with the "turned to dust" message twice): every tick vanilla copies the local player's cursor item into `inventory[58]` (decompiled `Player.Update`: `inventory[58] = Main.mouseItem.Clone()`; the clone keeps its GlobalItem data, our instance id included). A sweep that counts items over the inventory **and** `Main.mouseItem` skips slot 58 (`ArtifactSystem.CursorMirrorSlot`), or it counts an item on the cursor twice.
- **Research records and tabs:** `ResearchNode.Record` is a node the game fills in (`ResearchPlayer.FoundArtifact`), never a click; its name is its item's and its text `Mods.Cogpunk.Artifacts.Lore.<NodeName>`. Tabs: `ResearchNodes.TabCount` (Main, Mystery, Artifacts); a tab shows when `ResearchTabStrip.TabShown` says the player has it, the strip once there are two. New per-character reveals live in `ResearchPlayer.found2` (saved `Found2`): piggy bank opened, an item reforged, a Crystal Lizard killed. Reforge hooks: `ResearchReforge` (`ReforgePrice`, `PreReforge`/`PostReforge` stamp the tick, `AllowPrefix` rerolls); negative prefixes come from `ResearchPrefixes.IsNegative` (each prefix tried once on a sample item: it lowers the value).
- **Slow motion, smooth** (`Core/Systems/SlowMotion`, `Core/Visuals/SlowMotionSmoothing`): every slow motion follows `SlowMotion.Speed` (a smoothstep down over `EaseInTicks`, the slowest, a smoothstep up over the last `EaseOutTicks`), each zone with its own accumulator; held entities are drawn gliding (`Main.OnPreDraw` moves each by its last update's step x `HeldFraction`, `Main.OnPostDraw` puts it back exactly; the steps are noted by `SlowMotionHooks` only while one runs, per `SlowMotion.Episode`). Nothing is ever updated or synced where it was drawn.
- **A summon's idle form** (`JadeSpirit`): `Morph` (local, from the synced target) runs from the idle form to the creature over `TransformTicks`; only a whole creature fights (`CanDamage`, `MinionContactDamage`); the drawn half flips at the middle under a burst sheet. Reuse this shape for any minion that rests as something else.
- **Variant sheets** (the Crystal Lizard): an NPC's variant (its gem, its tail) rolled by the server in `OnSpawn` and sent in `SendExtraAI`, drawn from one sheet whose columns are the variants (`MiddleColumns`, `GemCount`); a client-side gore with its own `ModGore.Update` (gravity, `Collision.TileCollision`, frames, a whole-sprite fade) for loose parts.
- **Measured arenas** (`Jadey.ArenaFor`): an arena that changes size between world versions is measured from the world (its unbreakable shell) and cached per home, never taken from today's blueprint, so older worlds keep theirs.

### 3.15 The 0.17.0 batch's systems (2026-12-04)
- **Water reflections** (`Core/Visuals/WaterReflection`, `Assets/Effects/WaterReflection`; studied against KZ Luminous Surge, which copies vanilla's water target and the screen into two screen-sized targets every frame and searches for the surface in its shader): a CPU map, one texel per tile over the view plus a margin (r the tile's water, g its depth below its body's surface tile, b that tile's water, a 1 for water; water only), rebuilt every `RebuildTicks` in `PostUpdateEverything` (the main thread: the texture is made and filled there, made again only when the view's size changes), bound as `uImage1` point-sampled; a scene filter switched on only while water is in view. The shader knows the surface per pixel, so it does no search. Tune with `ReachTiles`, `Squash`, `Tint` and the client options (`WaterReflections`, `WaterReflectionStrength`). An effect that needs liquid or tiles per pixel builds a small tile map like this one rather than searching in the shader.
  **Water is not only whole water tiles** (0.17.1, user: "a rectangle of deeper blue colored pixel ... around blocks that are underwater"): vanilla draws water inside slopes and half blocks and behind every block that touches water (decompiled `TileDrawing.DrawTile_LiquidBehindTile`, seen through the gaps in the block's edge), so a map of whole tiles leaves tile-shaped holes. The map marks such tiles *mixed* (pointing at the water tile beside them) and the shader treats a mixed tile's pixel as water only when its colour matches that water (`MatchThreshold`, at the same height or 4 px deeper, past the surface's bright line); water under a block takes its body's open surface (`ScanColumns` carries it down past the block, `LevelCappedWater` levels it along the row), never the block's underside. Verify a liquid effect on slopes, half blocks, submerged blocks and ledges, not just open water.
- **Special tile points** (decompiled `TileDrawing.DrawCustom`): a `CustomNonSolid` point is drawn inside the non-solid tiles' batch (`Deferred`, `AlphaBlend`, `Main.DefaultSamplerState`, `DepthStencilState.None`, `Main.Rasterizer`, no effect, `Main.Transform`: restore exactly that after a shader restart), *before* the solid blocks, which cover it; a `CustomSolid` point is drawn after the solid tiles in a batch of its own. Something that floats over a tile and must never hide behind a block (the wanted poster's marker, 0.18.0) is a `CustomSolid` point. Both are drawn every frame in screen space (no `offScreenRange`).
- **Draw order** (decompiled `Main.DoDraw`): walls, non-solid tiles, solid tiles, NPCs, then `ModSystem.PostDrawTiles` (no batch open), then projectiles and items. Big additive effects round enemies (the elite auras, 0.18.0) go in `PostDrawTiles`, one batch for all of them, kept clear round the enemy's own body so its sprite isn't tinted.
- **Water styles per biome**: `Core/Hooks/WaterStyleHooks.Add(chooser)` (and `Remove` in Unload): each chooser returns a style slot for the local player or -1; the first that answers wins over vanilla's background-based choice (a player's fountain still wins). Coghaven answers `WaterStyleID.Jungle`, the Junkyard its tar.
- **Ponds that look vanilla** (Coghaven's, 0.18.0, `CoghavenPond`): lily pads through `WorldGen.PlaceLilyPad` (decompiled: the first solid under the surface must be grass, hallowed grass or jungle grass, which picks their row; 3-12 tiles of water; no wall but a few vanilla ones; at most three within five tiles); vanilla's jungle plants (61, 74) can stand in water (`WorldGen.PlaceTile` refuses only a short list there); cattails don't grow on jungle grass.
- **Scene filters map the screen to the world with `Core/Visuals/SceneFilterView`** (`uViewTopLeft`, `uViewSize`, zoom included), set in the shader data's `Apply` override before `base.Apply()`. Vanilla's `uScreenPosition` for scene filters is shifted by `Main.offScreenRange` (192 px, decompiled `ScreenShaderData.Apply`): the artifact aura's bend sat 192 px right of and below the item until 0.17.0. A sprite-batch shader sets its own `uScreenPosition` (the prism beams) and is unaffected.
- **Rusted cogs and Tetanus** (user, 0.17.0: "make so every rusted cog projectile should aply tetanus ... all mech enemies aply tetanus on contact (not on projectyles, unless its a rusted cog)"): a projectile that is a rusted cog sets `CogpunkSets.RustedCog[Type] = true` in `SetStaticDefaults`, and `RustedCogTetanus` gives Tetanus on its hits (an enemy for `EnemyTicks` from the owner's client, a player for `TetanusContactNPC.TouchTicks` on that player's client). Every enemy in `CogpunkSets.Mechanical` gives Tetanus on contact (`TetanusContactNPC`): a new machine only has to be in `Mechanical`. Not rusted: the Possessed Cog yoyo and the Soul Fire Cog.
- **Loot in chests the world already made** (the Bag of Cogs in the Dungeon's Locked Gold Chests): a `SafeGenPass` after "Final Cleanup" (vanilla has filled its chests by then) finds the chest by its tile style (`TileID.Containers`, `TileFrameX / 36`; the biome chests are other styles) and puts the item in the first empty slot. Older worlds get the same roll once on their first tick behind a world flag that `PostWorldGen` sets for new ones, in unopened chests only (a Locked Gold Chest turns into a Gold Chest when unlocked).
- **Artifact research chains** (0.18.0, the Jade Cursed Glaives' first): nodes with `Tab = ArtifactsTab` and the artifact's `ArtifactItemType`, rows going *up* from its record at (0, 0) (in that tab row 0 sits near the bottom: `RowOrigin`), each `Requires` and `Links` the one before (the record's name: `ResearchNodes.ArtifactNode(className)`; a found artifact's record is an unlocked bit, so `Requires` works). The tab shows the tree of the artifact picked in its side panel (`ResearchArtifactSelector`: the ones carried). Append new nodes at the end of the registration (a node's index is its sync bit). The effects touch only the artifact's own projectiles, read from the owner's `ResearchPlayer.Has` where vanilla works out the hit (`JadeGlaiveResearch`), so a weapon the Combinator fuses from it doesn't inherit them.
- **Moving content to another tier** (the Mechromancer to Hardmode, 0.18.0): its stats and drops move with it, against the new tier's anchor (D3 rule 5), or it is trivial there; say which numbers were your call.
- **Mana potions** (the Manamaxxing node): `ModPlayer.GetHealMana(item, quickHeal, ref healValue)`, for items with `healMana > 0`; the tooltip and the quick-mana key go through it too.
- **Offerings to the world** (Make a Wish, 0.19.0, `Content/Coghaven/MakeAWish.cs`): the server (or a single player) looks through `Main.item` in `PostUpdateWorld` at an interval (never every tick), reads the water from the tile under the item (`Item.wet` works too: the server runs `UpdateItem` for every world item, decompiled; the tile also gives the water's top), takes one from the stack (`TurnToAir` and `active = false` when it is empty) and sends `MessageID.SyncItem`. Spawn the effect first and take the item only if it spawned, so a full projectile array costs the player nothing. The quest's end is a world flag set on the server and sent with `MessageID.WorldData`; the node's `Completed` reads it.
- **A world's visual projectile** (`WishTransform`): spawned by the server with `owner = Main.myPlayer` (255 there), `netImportant`, its timing read from `timeLeft` (vanilla decrements it and calls `Kill` on every side; it isn't sent with the spawn, so a client's clock lags by its ping), its place set every tick from that timing (`ShouldUpdatePosition` false, the start in a synced `ai` slot), and what it leaves put out in `OnKill` on the server only.
- **Minion forms unlocked by research** (the Jade Coin, 0.19.0, `JadeSpirit.StagesFor`): read the forms from the owner's research on every side (the bits are synced), never from a local flag, so every client draws the same forms; and keep every form worth more a slot than the one before it, or unlocking a form costs damage (the old curve: two bats beat a beetle). Since 0.34.0 a spirit's stage (`StageOf`) and its creature (`FormFor`: the fourth is the Jade Loong or the Jade Behemoth, a research fork) are separate, and Jade Menagerie makes every counter a spirit of its own (`SpiritsFor`, at most `MaxSpirits` 16).
- **A ground minion without pathing** (the Jade Behemoth, 0.34.0, `JadeSpirit.UpdateBehemoth`): it never looks for a way (since 0.93.0 it treads back to its post while it recharges, one block up or down, never off an edge; 3.61). Its coin bursts over the owner, it falls (`tileCollide` only while it is a creature, `TileCollideStyle` its whole body, `OnTileCollide` returning false without touching its cycle) steering for a post behind the owner, lands and fires from there; past a leash from its owner it turns back into its coin, which flies home, and lands again. Its state that other clients draw rides `ai[2]` (synced as each phase starts); its landing, beam angle and length are each side's own.
- **Retiring a research node** (`HeatManagement`, `JadeMenagerie`): remove its registration and constant, refund its knowledge point by name in `ResearchPlayer.LoadData` (`Retired...`, out of `unlocked` and `revealed`), drop its localization keys, and mark its `research.csv` row RETIRED.
- **Shaders must be checked through FNA, not only in Python** (0.19.1: Make a Wish's light was right in the simulation and a flat pale square in game): FNA (MojoShader) mistranslated an fx_2_0 build that combined real `if_` branches (early returns) and a preshader (the maths on the parameters alone). Write new shaders branch-free (selects, no early returns or `out` parameters), compile them with `fxc /T fx_2_0 /Op /Gfa`, and render them through tModLoader's own `FNA.dll` with `FNA3D.dll`, `SDL2.dll` and `FAudio.dll` beside the test program (a small `Game` that draws the effect with `SpriteBatch` `Immediate`/`Additive` into a render target and saves a PNG). Parse its numbers with `CultureInfo.InvariantCulture`: this PC's pt-BR locale reads "0.35" as 35. Without the Windows SDK's `fxc.exe`, `python -P tools/compile_fx.py <fx> <fxc> --op --gfa` calls the same compiler (D3DCompile in Windows' `d3dcompiler_47.dll`; byte-identical to fxc's output, checked on EliteAura and JadeWish, 0.34.0). Since 0.78.0 that program is `tools/fx-bench` (`build.py --work DIR`, a folder outside the repo: `Cogpunk.csproj` compiles every `.cs` under the mod folder, so its source ends in `.txt`; a net8.0 console app on tModLoader's own `FNA.dll` with the three natives beside it).
- **Vanilla's world coins** (decompiled `Main.DrawItem`): a coin on the ground is drawn from `TextureAssets.Coin[type - 71]`, 8 frames of 6 ticks (`_coinOnWorldAnimation`), not from its inventory sprite.

### 3.16 The 0.22.0 batch's systems (2026-12-07)
- **Join-time player sync** (`Core/Networking/PlayerStateSync`): vanilla activates a joining player only in `Player.Spawn` (its message 12), long after the client's join-time `SyncPlayer` (decompiled `MessageBuffer` case 3). A `SyncPlayer` packet's `Receive` must accept the sender's own slot while it is inactive (`TryAccept`) and relay only once it is active (`ShouldRelay`): dropping it left the server without research bits after a rejoin (Rest in Peace dropped graves, because the tombstone is spawned on the server). Every new `ModPlayer` sync packet uses these two.
- **Unrestricted pylons** (`Core/Hooks/PylonHooks`, `Content/QualityOfLife/UnrestrictedPylons`): the server's first teleport check, `TeleportPylonsSystem.IsPlayerNearAPylon`, has no hook and skips every destination check when false, so it is detoured; the nearby-pylon loop is waived in `GlobalPylon.PostValidTeleportCheck` (which must work the destination's error message out again: the loop overwrites it). Server config `UnrestrictedPylons`. The Merchant's pylons go into `MerchantShopPages`' unbounded stock (tModLoader's `PylonShopNPC` adds shared, conditional entries to every shop: never disable those, they are one object for all shops).
- **Shared chests** (`Content/QualityOfLife/SharedChests`, `Core/Hooks/SharedChestHooks`; server config `SharedChests`): the server owns per-slot reservations (or the whole chest for multi-slot actions, `Solo` for a lone viewer) and writes every accepted slot itself in `HijackGetData` (messages 31 and 32); client edits go through the gates in `SharedChestHooks` (slot clicks, Loot All, Deposit All, Quick Stack, Restock, Sort, shift-click from the inventory, crafting with a chest open, the Old One's Army crystal purge) and slots reserved by others are hidden. A new way to change an open chest on the client must be gated there. `python -P tools/sim/shared_chest_protocol.py` must pass after any change to the protocol.
- **Buff icon backdrops** (`Core/UI/BuffBackdrop`, `art/ui/make_buff_backdrop.py`): `CogpunkBuff` draws a vanilla-style field under its icon and the frame over it (blue buffs, red `Main.debuff`). A buff icon stays a bare 32x32 sprite; a buff that overrides `PreDraw`/`PostDraw` calls `base`.
- **Hits that kill** (Tar Tyrant's claw): `modifiers.FinalDamage.Flat += huge` in `ModifyHitPlayer` (after defense and every multiplier, decompiled `Player.HurtModifiers.GetDamage`), so dodges, immunity and death saves still work; never `KillMe` from `OnHitPlayer`.
- **Telegraphed ground waves a player must jump** (the bone row): check the per-spot danger window against vanilla's jump (5.01 px/tick for 16 ticks, then 0.4 px/tick², a 98 px apex) with a simulation before choosing numbers (`tools/sim/tartyrant_bone_row_sim.py`); a hazard that stands longer than about 23 ticks above 64 px can't be jumped without wings.
- **Structures placed by an item** (`Content/QualityOfLife/Construction`): the client checks the plan at the cursor in `CanUseItem` (a refused use isn't consumed: vanilla consumes only when `UseItem` returns true), the server checks it again and builds (`ConstructionPlan.Build`: vanilla's placement-replaceable tiles only, `Collision.EmptyTile` for solid cells, `PlaceDoor`/`PlaceObject` at the `TileObjectData` origin, one tile square), refunding the item as a drop if the world changed. `tools/sim/construction_sim.py` replays vanilla's room check on a house blueprint.
- **Buff station registry** (`BuffStationRules.StationBuffs`, `Stations`): a new station calls `MakeUntilDeath(buff)` and `RegisterStation(tile, item)`; Buffet (research) keeps those buffs through death and looks for those tiles.

### 3.17 The 0.36.0 batch's systems (2026-12-10)
- **An artifact transformed by research** (the Jade Cursed Glaives' Jade Demon and Fellflame forks): the item keeps its type (its artifact flag, record and chain stay); its form is read from the wielder's research on every side (`JadeGlaiveResearch.FormOf`: research bits are synced), so projectiles pick their sheets and skills from it; the owner's copy is renamed in `UpdateInventory` (`Item.SetNameOverride`/`ClearNameOverride`, never saved), the inventory icon swapped in `PreDrawInInventory` (fitted with vanilla's scale times the size ratio), the ground look through `IArtifactLook` (read by `ArtifactGlobalItem`). Forms share the base's swing (`make_jadey_loot_art.GlaiveArt`), with their own cells (`JadeGlaiveFormRigData`).
- **Damage shared to other enemies** (the Jade Demon Glaive): on the attacker's client, a strike of its own per enemy, `npc.StrikeNPC(new NPC.HitInfo { Damage = ... })` then `NetMessage.SendStrikeNPC` in multiplayer (vanilla's `SimpleStrikeNPC` path, decompiled, but with the final damage given, so defense isn't paid twice). It runs no projectile or player hit hooks, so it can't chain; cap the enemies a hit reaches and count a body in parts once (its `realLife` root).
- **Life on hit**: through vanilla's life steal budget (`player.lifeSteal`, refilled 0.5 a tick in Expert to 70; decompiled `vampireHeal`: real damage, `lifeMax > 5`, no `moonLeech`), so a crowd never heals past vanilla.
- **A debuff past immunity** (the Curse of the Fell Omen): set vanilla's effect flag (`Player.onFire2` for Cursed Inferno) in `ModPlayer.PostUpdateBuffs` (after `ResetEffects` cleared it and `UpdateBuffs` set it from buffs, before `UpdateLifeRegen` reads it); show the buff icon by adding it once and topping its time up (dropping and re-adding it sends a buff sync each time).
- **A sprite's glow through a shader** (`Assets/Effects/JadeGlaiveGlow`, `JadeGlaiveArt.DrawGlow`): draw the frame again with the sprite's own transform in an `Immediate`/`Additive` batch begun with the effect, `uFrame` (the frame's UV rectangle) clamping every neighbour sample so the next cell never bleeds in, then restore vanilla's projectile batch exactly (decompiled `DrawProjectiles`/`DrawCachedProjs`: Deferred, AlphaBlend, `DefaultSamplerState`, no depth, `Rasterizer`, `Transform`).
- **Tracing the user's AI-drawn pixel art** (`art/bosses/jadey/make_glaive_forms_art.py`): its grid drifts, so sample each block's commonest colour (not its centre) at the measured block size, then shrink by material (each pixel's commonest material by area, its shade from the material's mean lightness), mirror a symmetric design, recolour the outline to the darkest shade of the material it bounds; cache the trace in a committed text file (references are gitignored).

### 3.18 The 0.37.0 batch's systems (2026-12-12)
- **Projectile-like NPCs** (the Naga Mage's barrier and lightning shield): `NPCID.Sets.ProjectileNPC` keeps them out of vanilla's life scaling, kill counts and elites, so scale their life by hand (`NagaBarrier.ScaledLife`: the Expert number x `GameModeInfo.EnemyMaxLifeMultiplier` / 2); `npcSlots = 0`, `CheckActive() => false`, hidden from the bestiary. Keep their state in synced `ai[]` (tiles, owner, age) so every side fits the box each tick; the server ends them with `active = false` and a `SyncNPC`.
- **A bubble that takes an ally's hits** (`NagaShield`): its box is the ally's grown, placed on the ally every tick (velocity 0, spawned in a slot after the ally's so it moves after it); a GlobalNPC marks the ally guarded for that tick and the next and refuses item, projectile and NPC hits on it. Extra touch damage goes through `ModifyHitPlayer` (`modifiers.SourceDamage.Flat`), so the ally's own on-hit effects (the Raider's poison) still run.
- **Healing the NPC that debuffed a player** (Infused Poison): lay the debuff on the hit player's client; tell the server the source in one small packet (validated: an active NPC of the right type, near the sender) and heal from the server's own update of that player's buffs (vanilla sends a client's buff list to the server whenever it changes: `Main` compares it with `clientPlayer`, message 50).
- **A family of enemies on one rig** (the Nagas): one base class and one RigData; `check_hitboxes.py` follows a size set in the base class. Generated loops can flash where a shading band flips in place: the generator evens out one-frame colour pops (`make_naga_art.deflicker`, the inverse of `check_flicker.py`'s flash test, plane by plane, wrapping round loops).
- **Art bigger than the hitbox** (the 0.37.2 Nagas: 104 x 122 of art on a 40 x 84 box): anything drawn round the NPC (the lightning shield's bubble) is sized from the art's bounds, which the generator measures over every frame and writes into the RigData (`NagaRigData.Bubble*`, one size for all frames so it never jumps), never from the hitbox; check it in the D5 simulation in the widest pose (the leap).

### 3.19 The 0.38.0 batch's systems (2026-12-14)
- **Enemies that fight each other** (the Nagas' feud, `Content/Secrets/Nagas/NagaFeud`): never vanilla's
  `NPCID.Sets.TakesDamageFromHostilesWithoutBeingFriendly` (it adds the critters' slow regeneration and lets a side hurt itself) nor
  its hostile-shot-on-NPC path (decompiled `Projectile.Damage`: in singleplayer an NPC's shot is "owned" by player 0, so
  `CombinedHooks.OnHitNPCWithProj` runs the local player's on-hit hooks and sets the player's immunity slot). Instead the server
  pairs the sides itself in `PostUpdateNPCs` (touch: vanilla's `BeHurtByOtherNPC` line for line, `NPCLoader.CanHitNPC` asked, a
  30-tick `immune[255]`, `StrikeNPC(noPlayerInteraction: true)` + `SendStrikeNPC`) and `PostUpdateProjectiles` (shots tagged by side
  where they spawn, `GlobalProjectile.OnSpawn` reading `EntitySource_Parent`). A fighter's rival rides a synced slot (an `ai` slot or
  the extra AI) set by the server every retarget; every side aims from it (`Core/Templates/AimTarget`: a player or an NPC as one
  struct). "Players first" = no rival while a living player is within range. Loot still drops (vanilla drops items without player
  interaction; banners and bestiary kills need one).
- **A Wanted quest** (the pattern: `Content/Secrets/Wanted/WantedQuest`): subclass `WantedQuest` (its `Key` for
  `Mods.Cogpunk.Secrets.Wanted.<Key>.Taken / Done`, its saved flag names and save-key prefix, its research record `NodeName`, its
  `Places`, `CanPost`), append an instance to `WantedPosterSystem.Quests` (its index is its poster's `Style`: a new column of
  `WantedPosterTile.png`, a portrait in `art/secrets/make_wanted_art.py`'s `PORTRAITS`), give its target NPC
  `SpawnChance => quest.TargetSpawnChance(spawnInfo, Alive)` and `OnKill => quest.Complete()` (the Wanted Bandit, the Emperor
  Scorpion: a subclass of the enemy it is, made Infernal on its first server update), and append its record node to the Secrets
  tab. `ResearchPlayer` discovers every quest's record by itself once its poster is taken.
- **Charged lances** (`Core/Combat/ChargedLanceProjectile`): the Tetanus's moveset as a base (the item spawns it with
  `ai0: Quick/Charging`); a lance gives its item, reach, charge numbers, glow and flash, and `ModifyLanceHit`/`OnLanceHit`;
  `TipHit(target)` tells a hit by its point. Whips: `Core/Combat/WhipTip.Touches` (vanilla's whip box on the lash's last points).
- **Doubling a debuff's damage on enemies a player affects** (The Dose Makes the Poison, `Content/Research/DosePoison`): NPC damage
  over time is worked out on every side and has no owner, so the player's client lays a marker buff (synced by vanilla's buff
  messages) for as long as the debuff lasts, re-laid only when it no longer covers it; a `GlobalNPC.UpdateLifeRegen` doubles while
  the marker lasts. A player's own: `ModPlayer.UpdateBadLifeRegen` (after vanilla's debuffs).
- **Effects on a back equip** (the Tyrant Cape's drips, `TyrantCapeDrips`): a `PlayerDrawLayer` after `PlayerDrawLayers.BackAcc`
  with vanilla's back-equip transform (decompiled `DrawPlayer_10_BackAcc`), `colorArmorBody` and `cBack`; per-frame anchors from the
  generator; the state in a `ModPlayer` whose arrays are made the first time the cape shows (never for the game's player clones).
  The body covers the cape from about x 6 (1x) of a right-facing frame: put anything meant to be seen behind that.
- **"Lower once one exists" catches** (the Cacti Whip): the catcher's client rolls in `CatchFish` against a world flag and tells the
  server when it catches one (a packet: the flag only lowers odds, so no proof is needed).

### 3.20 The 0.40.0 batch's systems (2026-12-14)

- **A hit's on-hit effects can count more than once** (`Core/Combat/HitEffects`; user, of Star Platinum: "it should double all on
  hit effects not just the weak spot hit effects (as we will add more contact effect itens on the future)"). Content that makes a
  projectile hit count N times calls `HitEffects.Arm(projectile, npc, N)` from `ModifyHitByProjectile` on the shooter's client (Star
  Platinum's every third weak-spot hit: 2), and every on-hit effect of a set size reads `HitEffects.Procs` (or `HitEffects.Times`)
  and does itself that many times; the arming is let go after every on-hit hook (`HitEffectsPlayer.OnHitNPCWithProj`, a
  `Cogpunk.Core` player: tModLoader loads a mod's types by full name, so it runs after every `Cogpunk.Content` one). **Since 0.44.0
  debuffs are never multiplied** (0.40.0 to 0.43.0 stretched them; see §3.22).
- **Poisons** (`CogpunkSets.Poison` + `Core/Combat/PoisonDose`; user: "The Dose Makes the Poison should also aply to tar poisoning
  and infused poison (and other future poison effects aswell.)"): a poison is a buff in the set (vanilla's Poisoned and Venom are
  listed; the Tar Plague and Infused Poison add themselves). Every target has a poison factor for the tick (1; `PoisonDose.Dose`
  raises it: The Dose Makes the Poison's passive on its researcher, its `LethalDose` mark's `Update(NPC)` on an enemy). Vanilla's two
  poisons take their extra in `PoisonDoseNPC` / `PoisonDosePlayer`; **a new poison** adds `CogpunkSets.Poison[Type] = true;` and
  multiplies its own damage by `PoisonDose.Factor(target)` where it deals it. The mark lasts as long as the enemy's longest poison
  (`PoisonDose.LongestPoison`). Infused Poison now deals its life in chunks like the Tar Plague (8 every 30 ticks).
- **Star Platinum steers every vanilla homing shot** (`StarPlatinumHoming`): vanilla's own list, `ProjectileID.Sets.
  CultistIsResistantTo`, less minions, sentries, pets, whips, held weapons, cursor-guided missiles and the Baby Spider's walker.
  Their AIs are left whole: `PreAI` turns the velocity back by the angle between the target's centre and the mark, `PostAI` turns it
  forward again (and the sprite, if the AI points it along the velocity), so the AI's own homing steers at the mark at its own rate.
  The target is the one the AI keeps (`ai[1]` for the arrow-style homing) or the nearest chaseable enemy; nothing turns while the
  shot flies away, overlaps the target or crawls (beams, latched shots), and never more than `MaxSteer`. Cogpunk's homing shots
  still ask `AimPoint`. Proof: `tools/sim/update_0_40_0_sim.py homing`.
- **The Nagas' feud scales by side** (`NagaFeud.Strike`): x2 on other enemies, x0.5 on the Nagas (and their shield), after defense.
- **The Fundamental Ruins' water** is a light cyan water style (`Content/Secrets/Water/RuinsWaterStyle`, its waterfall, droplet and
  splash; `art/secrets/make_ruins_water_art.py` recolours the tar water's generator in the new RuinsWater ramp of
  `cogpunk.gpl`), the third chooser of `WaterStyleHooks`. Proof: `tools/sim/update_0_40_0_sim.py water`.

### 3.21 The 0.41.0 batch's systems (2026-12-15)

- **Mechanist summons** (the Builder node, `Content/Mechanist/Summons/`; user: "the player summons deal mechanist damage instead of
  summon damage ... mechanist summons should consume 1 steam every attack and stop attacking when overheated"):
  - `BuilderPlayer` keeps, for every player on every side (research bits are synced), `Builder` (refreshed in `ResetEffects`) and
    `SummonsHeld` (a Builder who is overheated: the owner's `SteamPlayer.Overheated`, the `Overheat` buff for the others; set in
    `PostUpdate`, before the projectiles update).
  - `MechanistSummons` (an instanced `GlobalProjectile` on minions, sentries, `MinionShot`/`SentryShot` and summon-class shots, whips
    excluded) switches a Builder's summon attacks from summon damage to `MechanistDamage` as they spawn and on every update.
    Vanilla rebuilds a minion's damage and crit from its own class every tick (decompiled `Projectile.Update`), so that switch is
    the whole conversion. A summon's shot (spawned from it: `EntitySource_Parent`) is one attack, paid on the owner as it
    spawns. One the tank can't pay is put out on its first update: vanilla sends the spawn after `OnSpawn` (decompiled
    `NewProjectile`), so never deactivate a projectile in `OnSpawn`. A body's strikes pay on the hit, once per `ContactAttackTicks`
    each; the Stardust Dragon pays through its head. `SummonsHeld` skips their AI (`PreAI` false), stops them, keeps a minion's
    `timeLeft` at 2 (its own AI would) and refuses their hits.
  - Summons pay through `SteamPlayer.TrySpendSummonAttack`: from the tank only, no mana, never on credit (no overheat), and no
    `NoteAttack`, so the refill still runs between the player's bursts.
  - **A summon that rolls its own crit** (summon damage skips vanilla's roll) checks `!Projectile.DamageType.UseStandardCritCalcs`
    first: a Builder's summons deal Mechanist damage, which vanilla rolls (decompiled `Projectile.Damage`). A new summon follows this
    too.
- **Tags from weapons** (`BuilderTag`, a per-client `GlobalNPC`): the tagging hit and the summon's hit are both worked out on their
  owner's client, so a hit-dependent tag value lives on that client for its own player only and needs no sync. Fresh globals on
  slot reuse retire it with its enemy. It is added through `FlatBonusDamage` x `ProjectileID.Sets.SummonTagDamageMultiplier`, as
  vanilla adds a whip's tag, and the tagging hit sets `MinionAttackTargetNPC`.
- **Fractional minion slots** (`BuilderPlayer.PostUpdateMiscEffects` + `BuilderMinionSlots`): vanilla compares `slotsMinions` with
  the whole number `maxMinions`, both per tick in `Projectile.Update` and in `Player.FreeUpPetsAndMinions`. A half is therefore
  rounded up in `maxMinions`, and a `ModSystem.PostUpdateProjectiles` on the owner's client trims back to the exact cap in vanilla's
  order: smallest first, oldest of a size first, never `MinionCannotBeFreed` or the Stardust Dragon. Halve after every item and
  buff added its slots: `PostUpdateMiscEffects`, since nothing in vanilla adds minion slots after `PostUpdateEquips`.
- **A user-set base crit** (`Core/Combat/IFixedBaseCrit`): a weapon whose base crit the user names apart from the rarity rule (D3
  rule 9) implements it, and `RarityCrit` sets `Item.crit` from it. Still no weapon sets `Item.crit` itself. First: the Cogspring
  Crossbow's 8% at Orange.
- **Research forks of three** (`ResearchNodes.MechanistPathText`, `NoOtherPath`): each path's `Condition` is "none of the other two"
  and its `ConditionText` names both it would seal (`ForkWarning2`) or the one that sealed it (`ForkSealed`). A node past the fork
  takes any of them (`RequiresAnyOf3`). Research is never taken back: a character who held two paths before the lock keeps them.
- **Bolts drawn on a gun's sprite** (the Cogspring Crossbow): vanilla pivots a held gun on the player's centre at the sprite's
  (-`HoldoutOffset.X`, middle) point (decompiled `ItemCheck_ApplyUseStyle` style 5 and `DrawPlayer_27_HeldItem`). The shot leaves
  from the drawn bolt: along the aim, then up the sprite (`aim.RotatedBy(-PiOver2 * direction * gravDir)`; the sprite flips with
  the facing and the gravity, its top stays its top).

### 3.22 The 0.44.0 batch's systems (2026-12-15)

- **A boss from the user's design at another size** (Bezorro until 0.70.0, `art/bosses/bezorro/previous/make_bezorro_art_0-55-2.py`; now a jointed
  model, 3.36; user: "use the exact
  model/sprite i provided as the base sprite" and "1.5x player size"): the reference was 54 x 87 cells, twice the size asked, so
  its cells were halved by hand (`BASE_RUNS`, read block by block off the reference under a 2 x 2 grid). Majority and point
  sampling both shredded its one-cell outlines, so a 2x reduction of outlined art needs that hand pass. Its own colours went into
  `cogpunk.gpl` (the Bezorro ramps).
  - Poses moved the sprite's parts: a mask function cuts head, shell, torso, sheathed arm and the two legs. `shear` swings a leg from
    the hip. `rotsprite` (scale2x three times, turn, sample back) lifts the shell and lays the kneeling shin, and only the
    generator turns anything. What the reference shows only in part (the drawn katana, the forearm) is drawn in its colours as clean
    pixel lines at any angle (`katana`, `arm`), on an "armless" base (`ARMLESS_RUNS`: what the sheathed arm hid).
- **Wings that ride any pose**: the closed shell has its own sheet (`_Shell`). In flight the lifted shell (`_Far`) and the hind
  wings (`_Wings`) of the wing-beat frame are drawn under whatever body frame he strikes, shifted by its body offset
  (`BezorroRigData.BodyX/BodyY`). Insect membranes are a translucent material (D4 rule 9's exception), but `check_sprite.py`
  refuses semi-transparent pixels, so the wings' sheet is opaque and the code draws it at `WingOpacity`.
- **A boss woken by a world tile** (`BezorroSummon`): the tile's `RightClick` asks; the server checks the tile at that spot, the
  asker alive and in reach, no fight on and the gate's condition, then spawns him at a rift on the arena's far side. The refight
  item (sold after his defeat) sends the same packet with a flag, which checks the arena instead of the reach.
- **NPCs a boss brings for its intro** are marked on the server (`NagaBase.Herald`, `PreKill` false: no coins, no banner count)
  and killed by the boss with `StrikeInstantKill` (sent to the clients).
- **An arena that holds its players** (`BezorroArena`):
  - The owner's client marks a player "locked" while they are inside during the fight. Out through the gate, they are thrown back
    by the ruins' ward curtain laid across it: the `RuinsWard` shader's quad turned a quarter, so its local axes turn too and the
    ripple goes in as (y, -x). Out any other way, they are pulled back to the last free spot inside.
  - Teleport items are refused while locked (`GlobalItem.CanUseItem`). Pylons need nothing: vanilla refuses them while a boss
    lives (`NPC.AnyDanger`).
  - `GlobalTile.CanPlace` (on `GlobalBlockType`) refuses solid blocks there. Builders that place tiles through `WorldGen` (the
    Compacted House) check the arena themselves.
- **A shield that absorbs on every side**: vanilla's `StrikeNPC` takes the life before `HitEffect` and checks death after it
  (decompiled). So `BossHitEffect` moves the hit to the shield and gives the life back. Every side runs it once per hit (the
  striker's client, the server, the relayed clients), so the shield's count agrees everywhere; the server also syncs it on change.
- **A parry that counters**: inside the window, the hit's own client clamps its damage (`SetMaxDamage(1)`, `HideCombatText`). The
  server sees it land in `BossHitEffect`, with `ParryGrace` ticks for latency, and changes state. Each side starts the counter's
  slow motion when it first sees that state (`Once`, from a per-side previous phase and timer; a dedicated server runs it in
  `PostAI`, since it skips the client visuals).
- **Paths for blinks and dashes** are built on the server, clipped where his body would meet a solid block
  (`Collision.SolidCollision`; platforms don't stop him) and synced in ExtraAI. The cut is a hostile projectile that tests the
  boss's synced path (`BezorroCut.Colliding`, sampled every 8 px), so every client checks its own player against the same lines.
  Aim a body at a player's feet, not their middle: a taller body centred on a standing player's middle dips into the floor, and
  the clip stops it at its start (the D5 sim found this in the final dash).
- **The boss cooldown slot of a hostile projectile** is `ModProjectile.CooldownSlot`. 1.4.4 has no `Projectile.cooldownSlot`.
- **On-hit effects count, debuffs don't** (user: "it should not make so debuffs last twice as long it should only make so the on
  hit effects added to a projectile are added twice ... life steall should count as on hit but only if it isnt based on the
  damage done"): `HitEffects.Times(shot, target, amount)` for a fixed heal (fixed life steal included), a spawn count or a flat
  bonus. Debuffs and life steal that is a share of the damage never multiply.
- **A homing hostile shot you can dodge** (`TarTyrantSkull`): a constant speed and a capped turn per tick; its turning circle is
  speed / turn across (6 px a tick at 0.026 rad: about 14 tiles), and a player who crosses its line inside that circle gets past
  it. The server bursts it on overlap (vanilla never ends a hostile projectile on a player hit) and resends it every 15 ticks,
  since its path follows the target.

### 3.23 The 0.46.0 batch's systems (2026-12-16)

- **An NPC that keeps full speed in a slow motion** (Bezorro while he marks his dashes: he is the one who slowed it):
  `SlowMotion.ExemptNPC(whoAmI, ticks)`, called every tick from the NPC's own update on every side. An exempt NPC updates, so it
  renews itself, and an exemption nobody renews runs out within `MaxExemptTicks` (a dead or reused slot keeps nothing; 4 slots,
  a full array refuses). `SlowMotionHooks.SkipNPC` notes no glide step for it, so it is drawn where it is. Its own timer then
  counts real ticks, so its attack's timing doesn't depend on the slow motion running on that side. Keep the exemption a few ticks
  into the next phase: a client's own zone can end a tick or two after the server's.
- **A sequence of marks laid out on the server** (the marked dashes): the points go into the synced path (ExtraAI) one at a time,
  each with `netUpdate`; clients time each mark's stamp from the phase timer and play its sound when they first see it arrive
  (a per-client count, reset as the phase starts), so latency never repeats or drops one. A spot is picked by scoring a fixed set
  of clipped candidates (spread from the earlier points, the stroke hitting the player where they stand, no wall shortfall, no
  doubling back, a little randomness): a bounded search that gives a new shape every time without overlapping numbers.
- **A dash that cuts with the whole body** (`BezorroCut.SweepHits`): the leg against the target's box grown by the dasher's
  half-size (a slab test: exact, O(1)). A body much taller than a player can't pass through a standing player's middle (it
  would dip into the floor), so a thin line round its centre misses players who stand still; its sweep doesn't. Draw the telegraph
  as that sweep (`Bezorro.SweepBand`: as wide as the body across the leg, past both ends by its reach along it).
- **Hits that ignore part of a player's defense**: `Player.HurtModifiers.ScalingArmorPenetration` (decompiled `GetDamage`:
  defense x the clamped share comes off before the mode's defense effectiveness), added in every hit hook of the attacker
  (`ModNPC.ModifyHitPlayer` for contact, `ModProjectile.ModifyHitPlayer` for each of its projectiles). A shot an NPC turns back
  (a reflection) stays the player's own projectile type: mark it on the client that turned it (`BezorroTurnedShots`: by slot,
  type and a time limit; vanilla clears `reflected` in `SetDefaults`) and pierce in `ModPlayer.ModifyHitByProjectile`, since it
  flies back at that client's player and vanilla tests a hostile shot against the local player only.
- **Never the same attack twice** (user: "He also should never use the same attack twice in sequence"): the last attack weighs 0,
  and the roll can only land on an attack with weight (the last candidate keeps the pick when float rounding leaves part of the
  roll unspent). A fallback of "attack 0" breaks the rule whenever attack 0 was the last one.

### 3.24 The 0.47.0 batch's systems (2026-12-16)

- **Boss health bars** (`Core/UI/CogpunkBossBar`, `Content/Bosses/BossBars`, `art/ui/make_boss_bars.py`; user: "make custom
  stylized health bars for the mod bosses (like some mods do). Not convoluted."): a `ModBossBar` per boss whose texture keeps
  vanilla's layout, so tModLoader's own fancy bar draws it (decompiled `BossBarLoader.DrawFancyBar_TML`): 516 x 348, six 58 px
  frames, no gaps. Frame 0 is the housing, drawn over the fluid with the bar's inside left clear. Frames 1 and 2 are the fluid's
  tip and strip (2 px wide at (32, 24), 22 tall, the strip stretched to the life). Frame 3 is the background (drawn at 20%), and
  frames 4 and 5 are the shield's tip and strip. The icon is centred at (17, 34) and drawn last. `ModBossBar`'s own icon
  fallback is `NpcHead[0]`, the Guide, so the base class keeps the boss's head index from `ModifyInfo` and returns
  `NpcHeadBoss[index]`. A boss that implements `IBossBarInfo` can hide its bar (an intro) or show a shield over its life. A new
  boss: a line in `make_boss_bars.py`'s `BOSSES` (five palette colours, dark to light), a sealed subclass in
  `CogpunkBossBars.cs`, and `NPC.BossBar = ModContent.GetInstance<...>()` in its SetDefaults.
- **An exempt NPC that still looks slowed**: its logic keeps full speed (`SlowMotion.ExemptNPC`), its animation runs on its own
  clock advanced by `SlowMotion.SpeedAt(centre)` each update (1 at full speed, the zone's or the world's current speed
  otherwise). Drive idle, flap and stance frames from that clock rather than `Main.GameUpdateCount`: when a slow motion holds the
  NPC, the clock stops with it, where a game-clock cycle kept beating at full speed.
- **A recoloured variant of a generated enemy** (the Emperor Scorpion, `make_cogscorpion_art.py --emperor`): the same frames,
  each colour of one ramp mapped to the same step of another, written to the variant's own sheets and gores (same cells, so the
  base's RigData serves both). The subclass points `Texture` at them and overrides the sheet properties and `LoadSheets` with its
  own static fields: the base's `LoadSheets` writes the base's statics from `Texture`, which would hand the variant's sheets to
  the base. Verify that no colour of the old ramp is left, and compare `check_flicker.py` with the base's result.

### 3.25 The 0.50.0 batch's systems (2026-12-16)

- **An enemy that always spawns in a group** (the Cog Cultists, `CogCultistVariant.SpawnNPC`; user: "allways spawn in 2"):
  override `ModNPC.SpawnNPC(tileX, tileY)`. Vanilla calls it instead of its own `NPC.NewNPC` for natural spawns only, on the
  server (decompiled `NPC.SpawnNPC`: it then reads the returned index, so return `Main.maxNPCs` for "nothing spawned", and syncs
  it). Spawn the first through `SafeSpawn.TryNewNPC` at `(tileX * 16 + 8, tileY * 16)` (on top of the ground tile), then each
  partner on a floor found by a bounded search with `TileSafety` at the edit margin. Statues, commands and other mods' spawns
  never come through it, so a group can't chain. A partner's spawn still counts against `maxSpawns`, which is fine.
- **Variants that wear another generator's body** (`art/cogcultists/make_cog_cultist_variants.py`): import the body's
  generator, never edit it. Re-render its poses through its own `render_frame`, then draw the weapon after its finishing pass,
  in the weapon's own space, and stamp the hand back over the grip. Thin props (a bow, a string, an arrow) push
  `check_detail.py`'s thin-pixel share past 3%: thicken the riser and the fletching, and give the arrow a broadhead barb.
  Re-run the variant generator whenever the body's changes. Code that must live beside another agent's file goes in a sibling
  base (`CogCultistVariant : GridWalkerNPC`), not a subclass of it: that class's private state (the worship cog's fade) and its
  shared statics (`LoadSheets` writes them from `Texture`) don't survive a subclass.
- **A prototype that never spawns is kept out of the bestiary**: set `NPCID.Sets.NPCBestiaryDrawOffset[type] = new() { Hide =
  true }` in a `ModSystem.PostSetupContent`, which runs before tModLoader builds the bestiary (decompiled `ModContent.Load`).
- **A shared banner for related enemies**: set `Banner` to the main enemy's type and `BannerItem` to its banner item in each
  variant's `SetDefaults`. Kills count towards one banner, and its buff covers them all. `EnemyBanners.SetBanner` only sets
  each enemy's own banner by exact name.
- **Hostile projectiles pass the player they hit**: vanilla spends `penetrate` only for a few hostile types (decompiled
  `Projectile.Damage`). An arrow that should vanish on a hit has to do it itself; the Cultist Arrow keeps vanilla's behaviour.

### 3.26 The 0.61.x batches' systems (2026-12-21)

- **A townsperson with a window** (the Broker, `Content/Town/Broker*.cs`): his chat button opens it the way the Goblin
  Tinkerer opens the reforge slot (decompiled `Main.GUIChatDrawInner`: `playerInventory = true`, `npcChatText = ""` hides the
  dialogue box, `talkNPC` kept). Draw it in an interface layer after "Vanilla: Inventory" in UI scale, in vanilla's own panel
  (`Utils.DrawInvBG`: `Inventory_Back13` nine-sliced and tinted), and close it when the inventory closes, `talkNPC` changes, a
  chest opens or he is gone. Make its text again only when the numbers change (D1). Shift-click into it goes through
  `ModPlayer.ShiftClickSlot`/`HoverSlot` (the Combinator's way). Coins show as item tags (`[i/s5:74]`), which the dialogue
  box, the chat and `ChatManager.DrawColorCodedStringWithShadow` all draw; mood lines that start with `{NPCName}` must be
  reworded or quoted (Hjson reads a value starting with `{` as an object).
- **In-game days** (the Broker's dividend): count world time on the owner's client from the clock itself
  (`Main.time` with night after day, 86 400 ticks a day; a step back of more than half a day is the wrap at dawn, a smaller one
  is a client's clock set back by the server and counts nothing), from `OnEnterWorld` on, saved as ticks of progress. Sleeping,
  the Enchanted Sundial and Journey's time speed pass days; time frozen passes none.
- **Money into the piggy bank** (`BrokerBank.TryAdd`): all the bank's coins plus the sum laid out again as the fewest stacks, in
  the slots that held coins first, then empty ones; refuse (nothing changed) when they don't fit. Vanilla re-syncs the local
  player's bank slots by itself (decompiled `Main.TrySyncingMyPlayer`: `TrySyncingItemArray(... bank.item ...,
  PlayerItemSlotID.Bank1_0)`), so no packet. A payment that can't fit waits in the save and is retried, never dropped as items
  (ground items aren't saved with the world).
- **A grid sheet near the texture limit** (Horacio, 95 frames): render every pose in a generous canvas, but export it in a
  smaller cell round a shifted origin (`EXPORT_CELL`, `EXPORT_OX/OY` in `make_horacio_art.py`: 110 px rendered, 100 px exported,
  10 to a row: 100 frames in 2018 x 2018). Measure the union of all frames first, and make the export stop with an error on a
  pixel outside its cell: never crop silently.
- **Townsfolk chats** (0.61.1, `Content/Town/TownChats.cs`). When townsfolk talk, the server picks each emote bubble
  from a list of what is around (decompiled `EmoteBubble.PickNPCEmote`: the townsfolk nearby by `NPCID.Sets.FaceEmote`, the
  biome, the weather, critters, bosses, events; `ProbeExceptions` holds vanilla's pairs), then asks `ModNPC.PickEmote` for the
  speaker and every `GlobalNPC.PickEmote` (null keeps vanilla's random pick; a number forces it; -1 shows none). Add a
  reaction several times over for weight and return null, so vanilla's topics still come up. In a talk, the partner's bubble
  comes at tick 70 for 90 ticks, and the starter's at 216 for 70 and at 320 for 100 (`NPC.FindFrame`). The server sends each
  one (message 91, emote id as a byte: fine while the game has under 256 emotes; vanilla has 151). A townsperson's face emote
  is a `ModEmoteBubble` with 2 frames side by side in 34 x 28 cells, set in `NPCID.Sets.FaceEmote`. **Vanilla mirrors the
  bubble and its emote when the speaker faces right** (`GetPosition`: `direction != -1`; it spares only the "?" and "z"
  emotes). An emote that must not mirror (text, a rising chart) carries a mirrored pair and picks it in `GetFrame` (see
  `StonksEmote`; override `GetFrameInEmoteMenu` too). Its proof places bubbles as vanilla does: above and behind the head,
  at `Top.X - direction * width * 0.75`.

### 3.27 The 0.62.0 batch's systems (2026-12-22)

- **A held melee charge** (the Amber Hammer, `Content/Secrets/WellPreserved/AmberHammer.cs`): vanilla takes a tick off
  `itemAnimation` before `UseStyle` runs and clears `channel` once the button is up (decompiled `Player.ItemCheck_Inner`), so a
  swing can wait at a point of its curve: in `UseStyle`, while `controlUseItem` holds (it reaches other clients with the player's
  controls, so every side poses it alike), set `itemAnimation` back to the hold value (and `itemTime` with it) and count the charge;
  once released, let it run. The damage is the owner's (melee hits are judged there): scale it in `ModifyHitNPC` and `ModifyHitPvp`.
- **A swung sprite drawn head-up** (not pointing to its top right): `noUseGraphic` plus a `PlayerDrawLayer` after `HeldItem` that turns
  the texture along `SwingPose.HeldBladeDirection(player, itemRotation)` (+ pi/2), its bottom middle at the corner `SlamSwing.Pose`
  leaves in `itemLocation`; measure the `SlamShape` from the sprite's bottom along its haft. Draw the smear yourself (the shared
  `SlamTrailLayer` assumes a diagonal sprite for its copies): implement `ISlamWeapon` with `DrawsItself` true and it leaves them to you.
- **A world object only a quest may break** (`AncientAmberTile`): `CanKillTile` false still lets a pickaxe strike it (vanilla gives no
  damage, then calls `WorldGen.KillTile(fail: true)`, which runs `ModTile.KillTile`; `CheckTileBreakability` never refuses a
  non-solid tile first). In multiplayer the striker's tile message (17) makes the server run it too: count strikes there (ignore
  `effectOnly`), judge them on the server's clock, and allow for the round trip in the window. No anchor plus `TileFrame` returning
  false (with `noBreak`) keeps it standing when the floor under it is mined.
- **Unbreakable ground that looks natural** (the Hidden Grotto's shell, `GrottoShellTiles.cs`): a `ModTile` whose `Texture` is a
  vanilla sheet (`"Terraria/Images/Tiles_" + TileID.Stone`), the vanilla tile's merge rows copied both ways and its map colour
  (decompiled `MapHelper`), no conversion set (no spread or Clentaminator turns it breakable), and the Ancient Brick's refusals.
- **A world-trap projectile without an NPC** (`FallingStalactite`): its damage field is `ExpertStats.WorldHazard(expert)`
  (vanilla's mode lerp without an NPC, Journey's slider included). It can draw the vanilla tile it was with `TextureAssets.Tile`,
  after `Main.instance.LoadTiles(type)`.

### 3.28 The 0.63.0 batch's systems (2026-12-22)

- **An unbreakable multi-tile object** (`BrazilianPlumTreeTile`): tModLoader's `TileLoader.CheckModTile`, run from
  `WorldGen.TileFrame` on any piece, tears down a modded multi-tile whose anchor fails or whose piece is missing. It kills every
  piece, then frames the area again, so a piece whose `KillTile` refuses starts it over: an endless recursion (a stack overflow).
  Give such an object no anchor (ask for ground in `CanPlace`, which gets the origin tile: decompiled `Player.PlaceThing_Tiles`),
  return false from `TileFrame` with `noBreak` (vanilla returns before the check), and let `KillTile` through while
  `WorldGen.destroyObject` is set. The ground under it: `UnbreakableGround.Register` (§3.29).
- **Stopping evil spread** (`Core/Hooks/InfectionBarrierHooks.cs`: `InfectionBarrier`, bands of columns): vanilla spreads
  through `SpreadGrass` (evil grass onto dirt and mud, before Hardmode too), `SpreadInfectionToNearbyTile` (Hardmode: one tile
  within 3, again half the time), grass walls in `UpdateWorld_OvergroundTile` and `UpdateWorld_UndergroundTile` (written directly,
  gated by `WorldGen.AllowedToSpreadInfections`, which vanilla resets every world update) and `SpreadDesertWalls`.
  `Content/Research/EvilSpreadSystem.cs` (the slow-spread node) detours the same methods; the two compose. Bands are cleared with
  the world, so a newly generated world never inherits the last one's. 0.63.1 made it exact and added Hardmode's stripe (§3.29).
- **A furniture effect with the Water Candle's range** (`CursedCandle`): `NearbyEffects(closer: false)` comes from the wide biome
  scan (`Main.buffScanAreaWidth` x `Height`: 169 x 124 tiles at the largest screen), `closer: true` from the lit area on screen plus
  28 tiles. Count in the wide pass, zero the count in `ModSystem.ResetNearbyTileEffects` (called as each scan starts), and apply
  the buff every tick from a `ModPlayer` while the count holds. The scan doesn't run every tick, so a 2-tick buff given in
  `NearbyEffects` itself would flicker.
- **A menu where vanilla's crafting list stands** (`UmbuzeiroUI`): set `Main.hidePlayerCraftingMenu = true` every frame in
  `ModifyInterfaceLayers` (vanilla clears it after each inventory draw). Sockets that take one item at once hold nothing, so
  closing the menu can't lose an item. In multiplayer the client takes the item, the server checks it, and a refused one drops at
  the player's feet.
- **A reference from a lossy WebP** (the user's tree): the image had an alpha channel (the white was the viewer's background).
  Its grid comes out of the edge energy (columns and rows of colour jumps) at a whole period (8 px). Sample each block's middle
  4 x 4 by median over the opaque pixels, then cluster the colours per material before reducing: the trunk's own clusters gave
  its peach highlight, which a whole-image median cut had merged into the branches' gold.


### 3.29 The 0.63.1 batch's rules (2026-12-22)

- **The ground under an unbreakable object stays** (user: "like all unbreakable objects blocks right under it should not be able
  to be destroyed aswell"): every unbreakable object calls `UnbreakableGround.Register(Type)` (`Core/Systems/UnbreakableGround.cs`)
  in `SetStaticDefaults`. It sets vanilla's four sets for the block under it (decompiled `WorldGen`:
  `PreventsTileRemovalIfOnTopOfIt` makes `KillTile` refuse a solid block in `CheckTileBreakability`, `PreventsTileReplaceIfOnTopOfIt`
  stops a swap, `PreventsTileHammeringIfOnTopOfIt` a hammer in `CanPoundTile`, `PreventsSandfall` falling sand) and
  `CogpunkSets.UnbreakableObject`, which a `GlobalTile` reads for the rest: `WorldGen.CanKillTile` asks only about chests, trees
  and a few vanilla objects above, so a pickaxe cracked the block for nothing and an actuator could switch it off. Registered:
  the Fundamental Stones, Glyph and Seal, the Metal Cactus, the Ancient Amber, the Brazilian plum tree.
- **Vetoing a biome conversion** (`InfectionBarrierHooks`): this tModLoader asks `TileLoader.Convert` / `WallLoader.Convert`
  before every conversion (`WorldGen.Convert`, `GERunner`'s Hardmode stripes) and skips vanilla's when a delegate registered with
  `RegisterConversion(type, conversionType, ...)` returns false (only after loading: `PostSetupContent`). A veto for the
  Corruption and the Crimson only (the Hallow's conversion never asks it), on every tile and wall type, armed while vanilla's
  natural spread runs (`SpreadInfectionToNearbyTile`, the main thread) or while `GERunner(..., good: false)` runs on its own
  thread (`smCallBack` runs on a worker thread; a thread id, not a bool, so the main thread's player conversions stay free).
  Grass-wall and desert-wall spreads write walls directly: note the 5 x 5 walls a source can reach before its tile update and
  give back a guarded one that turned corrupt or crimson after it. Never gate `AllowedToSpreadInfections` for that: it also
  holds the Hallow's spread from the same tile.
- **Ground contact** (D4 rule 23, `Core/Visuals/GroundContact.cs`): `tools/check_grounding.py --write` measures every walker's
  frames (through tools/check_hitboxes.py's placement; packed atlases and walking projectiles from tables in the tool) and writes
  `Content/Visuals/GroundContactData.cs`: per frame, the px to draw it lower. A planted frame lands its lowest pixel 2 px under the
  hitbox; a frame of a named airborne run (Air, Fly, TakeOff, Hover, Leap, Hop, Slam, Grab, Dissolve, Action) or more than 4 px
  up keeps its lift and moves by the walker's usual amount. The draws: `GridWalkerNPC` and every layered drawer lower the anchor
  by `GroundContact.Sink(Type, frame)` and pass it as `DepthLayers.DrawCell`/`DrawFrame`/`DrawWalker`'s `sink` (the art moves,
  the ground cut-off stays on the true ground line); a walker vanilla draws gets it as `ModNPC.DrawOffsetY` (`GroundContactNPC`,
  after vanilla picks the frame); a walking projectile adds `GroundContact.ProjectileSink`. The 0.63.1 audit: Horacio's idle
  hovered 2-4 px, the Mechanical Bull's trot 2-4, Jaeger 2 in every frame, Bezorro's walk up to 4, the Broker's walk bobbed
  -4..0, and most walkers stood exactly on the line (vanilla bites 2); the Bronze Cog tile floated 2 (`DrawYOffset = 2`).
- **Vanilla's on-table style** (`TileObjectData.StyleOnTable1x1`): its anchor is `AnchorType.Table`, which takes tables and
  platforms but no plain block (decompiled `TileObject.CanPlace`). A candle that also stands on floors sets
  `AnchorBottom = new AnchorData(SolidTile | SolidWithTop | Table, 1, 0)`; world generation that places one drops the sampled
  cell to the floor first.

### 3.30 The 0.64.0 batch (2026-12-22)

- **A robe set with greaves** (the Cog Cultist armor, `Content/CogCultists/Armor`): the robe is vanilla's (ExampleMod 1.4.4's
  ExampleRobe: `SetMatch` sets `robes` and draws the robe's own `_Legs` texture, its skirt, where the legs go), so the greaves
  give their stats but don't show under it; the greaves have their own legs sheet for other bodies. A hood that covers the
  whole head sets `ArmorIDs.Head.Sets.DrawHead[Item.headSlot] = false` (no face under it). Art:
  `art/cogcultists/make_cog_cultist_armor.py` on the shared layout (`art/templates/armor_layout.json`), drawn right-facing and
  lit from the top-left (an NPC's left-facing art mirrored would be lit from the right: redraw it). In a sleeve, leave a bare
  hand only on the long arm pieces (`far >= 4.5`): on the short back-arm pieces the "hand" swallowed the whole sleeve. Preview:
  `tools/sim/armor_preview.py --skin --no-face` (`--no-face` for a head that hides the face).
- **A companion that throws itself** (0.64.1: `CogCultistGhostCog` for the Cog Cultist set, and the same cycle in Horacio's
  `HoracioGhostCog`): one per owner (the set's ModPlayer spawns it again 30 ticks after it is gone, when
  `ownedProjectileCounts` is 0); states in `ai[0]` (the owner or the server decides and sets `netUpdate`): float by the owner,
  spin up 120 ticks (the target picked 36 ticks before the throw, with the aim line), a straight throw with no lead, one bounce
  (off a wall in `OnTileCollide`, off the target: `OnHitNPC` on the owner's client for a friendly one, a hitbox check on the
  server for a hostile one, since a player's hit happens on that player's client), harmless after it, settle, spin up again where
  it stopped (`anchored`, synced in `SendExtraAI`), and back to the owner only when nothing is left to pick. A friendly one takes
  its damage and crit from the owner at each throw.
- **"On the ground" in a walker's tick** (`GridWalkerNPC.Run`): Run jumps on the same tick a blocked walker lands, so a
  `Grounded` check after it misses every landing against a wall. Read the ground before Run (the Crystal Lizard's dig, 0.64.0).
- **A rare kill that pays knowledge** (`ResearchGlobalNPC.OnKill` on the server, `ResearchGrantPacket.Kind` to the killer,
  `KnowledgeTasks` key, `Research.Tasks.<key>` text): retiring one drops the grant and its key; a character that earned it
  keeps the point (0.64.0: the Coghawk out, the Crystal Lizard and the Nymph in).
### 3.31 The 0.65.0 batch (2026-12-23)

- **Needles that stick, stack and burst** (`Core/Combat/StickingNeedle`, the Cak-ti's own rules): a needle inherits it and gives
  `NeedlesToBurst` and `BurstMultiplier`; research changes it through its hooks (`PiercesOnce`, `HoldsOn`, `OnBurst`, `OnFlung`,
  `FlungAI`: `CaktiSpike`, `MechactusCoreSpike`). The owner decides each state and syncs it (`ai[0..2]`); a thrown needle never
  sticks again, so a burst can't feed another (D0). **In a player** (`MechactusNeedlePlayer`): the struck player's client counts
  them (vanilla resolves hostile hits there); the bursting hit itself is multiplied in `ModifyHitPlayer` (a second hit in the same
  tick is swallowed by hurt immunity); a packet tells the server, which takes the spike out of the air and throws the burst.
- **A transformation with stats of its own** (`MechactusFormPlayer`): its armor is set in `UpdateBadLifeRegen`, the last hook before
  vanilla halves the defense for Broken Armor, so nothing adds to it and armor breaking still bites. Boots, wings and the dodge
  chances (`blackBelt`, `brainOfConfusionItem`, `shadowDodge`, `onHitDodge`) go in `PostUpdateEquips`. Extra rocket time is taken
  back every tick (vanilla never resets `rocketTimeMax`). No healing: `lifeRegen` zeroed in `UpdateLifeRegen`, `NaturalLifeRegen`
  at 0, and the life held at its lowest in `PostUpdate` (that catches potions and life steal). Whatever ends it, one place cleans
  up: the first tick without its buff (`Leave`). Research that only changes the form is asked by the form's code
  (`MechactusCoreChain`), never added to the player.
- **A cleanse** (`Core/Combat/Cleanse.Debuffs`, the owner's client): every debuff but those of `NurseCannotRemoveDebuff` (ambient
  effects, recharge timers); a real one from that list goes in `CogpunkSets.Cleansed`. A new recharge buff sets
  `NurseCannotRemoveDebuff`, or a cleanse ends it.
- **An attack beside the fire button**: read the right button from `PlayerInput.Triggers.Current.MouseRight` as well as
  `controlUseTile` (with a gamepad, vanilla holds that one back while the left is down: `ShouldLockTileUsage`), remember a click
  for half a second, and show the reload, so a click during it is neither lost nor a mystery.
- **A small version of a detailed boss is drawn for its size, never halved** (0.64.4's half-scale mech came back as "still below
  average quality"): the head, hat, shoulders and chest as hand-placed pixel maps with the face a size up; plates in flat facets with
  a seam, a lapped lame and a bolt (a smooth dome reads as an egg); guns drawn at 4x and brought to pixels for each aim
  (`art/bosses/mechactus/make_mechactus_form.py`).
- **An explosion at any size** (`MechBlast`, `art/effects/MechBlast.fx`): one shader drawn from the projectile's `PreDraw`, its fire
  opaque on the 2 px grid and its light added, `Reaches` for the hit. The proof renders it through the game's own FNA
  (`tools/sim/update_0_65_0_sim.py --harness`).
- **Nothing hangs between parts that aim on their own** (0.65.1; user, on Mechactus's cables: "visualy disruptive on some attack
  animation (lacking movment and clippin trhough)"): a cable baked into the body can't follow a gun drawn from its own sheet, and a loop
  baked into the gun turns with it like a stick. Leave such cables off the design, whatever the reference shows.
- **A weapon that winds up** (0.65.1, `MechactusFormPlayer.TurnGuns`): one speed from 0 to 1 that every side steps from the synced
  "firing" flag, up while it fires and down as slowly once let go. Lerp the rate, not the interval, and round the interval up, so the
  full rate comes exactly with the full speed; the drum, the whirr and the shots' pitch read the same speed. A drum needs four drawn
  phases to be seen turning: two only flicker.
### 3.32 The 0.66.0 batch (2026-12-23)

- **A visitor that comes every few nights** (`Secrets/Witch/MockingWitchSystem`): count dusks on the server (a flip from day to night
  seen while running, so loading a world at night counts none), save the count, roll the hour at dusk, and try once a second while
  somebody fit is out there. The visit counts from the moment a player has it in view, not from the spawn, so leaving the world can't
  bring it back early. The state the quest log shows goes in the world data; clients never run the clock.
- **An NPC that flies over and leaves** (`MockingWitch`): no `CheckActive`; "nobody sees it" is a box a little wider than the widest
  screen round every living player, held for 90 ticks; it leaves as vanilla despawns (`active = false`, `life = 0`, `netSkip = -1`,
  `SyncNPC`), with no loot. An NPC without contact damage must set `NPCID.Sets.NeedsExpertScaling`, or vanilla skips its life's mode
  scaling (decompiled `NPC.ScaleStats`: `damage == 0` returns early).
- **A drawn effect played once** (`Core/Visuals/FrameBurst`): a `ModDust` with its own one-column sheet: give `Cell`, `Frames`,
  `TicksPerFrame` and `Light`, and spawn it with `FrameBurst.TryPlay<T>(at, ridden)`; it can ride on an entity. Use it for puffs,
  muzzle flashes and impacts instead of a projectile that only draws.
- **An erratic bolt every side flies alike** (`ElderBolt`): its path is a function of three synced numbers (the aim, a seed its owner
  rolled, its age), so nothing is sent on the way. Its corners fall on whole steps, or the drawn stream rounds them off. Only a block on
  the aimed line stops it, and a jump shrinks to what fits (`Fit`): testing the strayed position loses half the shots along flat ground.
  The whole step strikes (`Colliding` from `Center - velocity` to `Center`), or fast sideways steps pass small enemies.
- **A wand in the hand** (`ElderWand`, `ElderWandLayer`): `noUseGraphic`, the arm posed in `UseItemFrame` (vanilla resets the composite
  arms before it), the sprite turned about its grip in a `PlayerDrawLayer` after `HeldItem`. A wand is 22 art px with a two-pixel shaft:
  drafts of 31 and 25 px read as a staff and a rifle in the hand.
- **An artifact dropped high in the sky** sinks by itself (`ElderWand.Update`): artifacts float, and a floating item keeps 0.95 of its
  speed a tick, so it must be let go about three tiles over where it should rest.
### 3.33 The 0.67.0 batch (2026-12-23)

- **A headless server test** (`tools/server-test`, see its README): a throwaway mod drives a real dedicated server, with no client and
  its own save folder, as fast as it goes: a stand-in player in slot 0, the game's own `Main.Update` called in a loop, a script of
  checks. It plays minutes of game time in seconds and catches what a compile can't: load errors, exceptions, stuck states, wrong odds,
  shots that miss. Run it for every new enemy, boss, event or world rule, before the proofs. Its recorder writes every tick down, and the
  D5 GIFs are drawn from that recording (`tools/sim/update_0_69_0_sim.py`), so they show the real AI. It does not test drawing, sounds,
  UI or a client's side.
- **Night events and finales** (`Core/Events/CogpunkInvasion`): `NightEvent` rolls at nightfall, is everywhere on the surface from the
  start and is over at dawn (text `Unfinished`); `FinaleShare` is the part of the bar only the end fills and `UpdateFinale` brings the
  boss and says when it is won; `HoldsDawn` lets a boss who is already falling finish. The bar keeps the start size after the end, so a
  win fades out at 100%.
- **Before vanilla's own night** (`Core/Hooks/NightfallHooks`): vanilla rolls the Eye, a mechanical boss and the Blood Moon inside
  `Main.UpdateTime_StartNight(ref bool stopEvents)` and skips them when the flag is set. Roll first, then set the flag: no message of
  theirs is ever shown. `Main.ShouldNormalEventsBeAbleToStart()` is misnamed: true means events must NOT start.
- **A boss with a deadline**: from the moment day breaks he can't be hurt, and he leaves at once, or a kill in his last seconds would
  still win.
- **A boss who can't come back** has no summon, no bag and no refight (user: "once completed it the invasion should never spawn
  again", which wins over the rule that a town NPC sells every summon). List him in `tools/check_boss_loot.py`'s `ONCE`.
- **A shotgun's pellets start at the player's chest**, on the line of the barrels, and stay unseen until they leave the muzzle (`ai[0]`):
  spawned at a long gun's muzzle they fly past whoever stands against the player.
- **Two barrels and a reload in one item** (`TheShitgun`): the reload is the second blast's own longer use (`UseTimeMultiplier`,
  `UseAnimationMultiplier`), so attack speed, sync and the held animation come free. Set which barrel it is in `UseAnimation`: vanilla
  calls it on every side before it works out the length (decompiled `Player.ApplyItemAnimation`).
- **Under the ground** (the king, the Rat Tunneler): while hidden an NPC is `noTileCollide`, `noGravity` and `dontTakeDamage`, not
  drawn, and shows as thrown earth. Pick the exit on the server where its whole box is clear, keep it still through the warning, and keep
  hidden phases under two seconds: a raging king who burrowed twice spent a third of the fight out of reach.
- **Hand-placed creatures** (`art/templates/partkit.py`): letter maps per part, posed and shaded by the kit, for enemies whose look the
  user judges closely; its header says how. A letter missing from a kit's key draws nothing, so check every map.
- An enemy sets `NPC.width` and `NPC.height` in its own `SetDefaults` (from consts), not through a base's parameters, or the hitbox
  and ground checks can't read them.

### 3.34 The 0.68.0 batch (2026-12-23)

- **"Exactly like X"** (user: "The rat king should look exact like the thief rat ... but with a crown"): build the new creature from X's own
  parts (`art/secrets/ratfever/make_rat_king_art.py` starts from the thief's shapes and colours) and put X beside it on the frame sheet.
- **Shots with one way out** (`RatKingPatterns.LaneVolley`): give the gaps the player's own size across the line of fire (42 px tall from the
  side, 20 px wide from above), fan the shots into parallel lanes so that a gap is as wide far off as near, and let the server retry
  until standing still is hit, the right gap has room to stand in, and the pattern differs from the last. Draw the tell from the same
  numbers the shots fly by. A ring (`StormRing`) puts its next gaps halfway between the last ones.
- **What a player can shoot down is an NPC** (the snack, the wheel: `RatKingCheese`), with life that grows with the players as the boss's
  does, no banner, hidden in the bestiary, and cleared when the boss dies or leaves.
- **An elite of a chosen rank**: spawn it with `EliteRankSource(leader, tier)`.
- **A boss that jumps all the time carries his own weight**: `noGravity`, one `Fall()` a tick and his own `onGround`, so that every side
  flies the same arcs and jump heights can be worked out. List him in `tools/check_grounding.py`'s `OWN_WEIGHT`.
- **A vehicle in parts** (`RatChariot`): the puller and the cart follow the ground on their own (`pullerDrop`, `cartDrop`), the gunner turns
  alone; the hitbox is the middle of the whole.
- **A renamed enemy** keeps `[LegacyName("Old")]`, and its banner item registers the old banner's name (`EnemyBanners`).
- **Constants the tools read** (the hitbox and ground checks, the sims' `consts()`): no `/* */` comment inside a list of constants.
- **Count an attack's promises on the server test** (`CogTest.cs.txt`, `Fight()`): seconds of warning, gaps that fit, repeats, shots alive,
  time out of reach, dozens of times over. It found two volleys in eighty that missed a player standing still.

### 3.35 The 0.69.0 batch (2026-12-24)

- **Which way a foot goes** (user: "the chariot war hat walking animation is backwards"): facing left, a planted foot moves to +x (back) and
  a lifted one to -x (forward). Lift the foot while it swings forward, never the other way round, and make the planted foot cover exactly the
  ground of a frame: `Cycle` px = frames x planted px a frame x 2. Prove it with posts in the ground going by (`update_0_69_0_sim.py`, gallop).
- **A rat, not a horse**: low, long, highest over the hips, head carried low, legs short and folded, long flat hind feet. No bridle, no
  blinkers. Two creatures in one enemy need different fur (the gunner is cream: he has to stand out from wood, brass and steel), and nothing
  goes over the face of a small character.
- **Making a finished creature a bit smaller**: a modelled one through `sculpt.scaled` (its poses stay in the old px), with what is placed by
  hand drawn again smaller, and every small move rounded to a whole pixel of the new size (`step`), or the shading crawls (the king's run
  flashed 13% before that). A hand-typed one gets its maps typed again. Then its hitbox, its rig points and whatever the code offsets from him.
- **Feet on the line in the generator too**: `check_grounding.py` puts a frame's lowest pixel on the ground, and a tail can be it. Look at where
  the boots are, not only at the check.
- **Nothing heals** (`Core/Combat/HealBlock.Block(player)`, every tick on every side): regeneration, potions, hearts, life steal, any mod's
  heal. Use it for any "no healing" debuff.
- **A debuff's time on a player only runs on that player's own client** (decompiled `Player.UpdateBuffs`), so a server test has to count it
  down itself, and hit hooks have to be called with `Main.myPlayer` set to the stand-in (`CogTest.cs.txt`, `As`).

### 3.36 The 0.70.0 batch (2026-12-24)

- **Artifact armor completes any set** (user rule: "Artifact armor pieces should complete any full set ex: if the player has titanium greaves and
  chests and equips an artifact head piece it should give the titanium set bonus, and the class is defined by the class of the artifact piece (if
  the armor isnt already a class specific one ...)"): a new piece implements `IArtifactArmor` (`SetClass`), is added to `ArtifactSystem.Names` and
  has its lore; `ArtifactArmorSets` does the rest for Terraria's sets (its table), Cogpunk's and other mods' (`IsArmorSet` asked, the class read off
  the missing piece). It lends the stand-in's equip slot number inside `UpdateArmorSets` and never swaps the worn item: what vanilla resets when a
  set isn't worn (beetles, solar shields, the leaf crystal) keeps running, and a save on another thread never sees a borrowed item.
- **A worn sprite taller than the head's 40 x 56 frame** (`RhinoHornsLayer`): the bowl in the head sheet, the rest in its own cell drawn by a
  `PlayerDrawLayer` after the head with vanilla's head transform, moved with `Main.OffsetsPlayerHeadgear`, dyed with `cHead`, mirrored and flipped.
- **A find for the Dungeon's chests** is one line in `DungeonChests.Finds` (item, 1 in N, a world flag's name): new worlds in a pass, older ones once
  in the chests still locked.
- **Doing what a vanilla key does** (the Auto-Drinker): call vanilla's own method (`Player.QuickHeal`) and steer it with a hook (`CanUseItem` allows
  only the chosen potion), so the sickness, the Philosopher's Stone, the Void Bag and other mods count by themselves.
- **From one stiff sprite to a body that moves** (Bezorro; it replaces 3.22's cut-and-shear way): the user's sprite measured part by part and
  rebuilt with joints in its own colours (`bezorro_model.py` the body, `bezorro_moves.py` the poses, `bezorro_light.py` cuts, wings, cracks and the
  coming apart, `bezorro_things.py` the shots and icons, `make_bezorro_art.py` packs them). Compare with `art/BeetleKnight.png` at every step.
  - `sculpt.render(..., inked=True)`: dark ink round each part, for a design whose outlines are ink. Edges, rivets, eyes and steel go on as pixels after.
  - Plates turn only in big moves. In the walk they shift by whole pixels, or the shading crawls (2.05% flashing, 0.32% after).
  - A cut's light is a thin crescent along the path the blade's tip really took, frayed at the tail, added to the scene. A fat one reads as a scythe.
  - Coming apart: every piece keeps its pixels, lifts off whole and burns in clumps. Straight to dust reads as noise.
- **Packed sheets** (`BezorroRigData`: seven numbers a frame, `DepthLayers.DrawFrame`): 123 frames in the room of 49 equal cells.
  `check_flicker`, `check_detail` and `check_grounding` read them; `check_hitboxes` skips them, so look by hand.
- **Flicker in a one-off move**: look at the map (`check_flicker.py --out`). Marks along edges are motion, patches inside a plate are flicker.
- **Where a cinematic ends** (`Bezorro.FirmFloor`): a wide pose on Terraria's floors hangs over dips and edges. Slide it, as part of the blow, to the
  nearest floor that holds it.
- **Redrawing keeps the size the user asked for** (the lizard came out 20% longer than 0.28.0's): measure the old frames' boxes first.
- **Resting frames need a rest**: an animal that never stops walking never shows them. Ask the server test which frames were never shown.
- **The server test in parts**: `--only bezorro` (sets, small items, lizard, his fight), `--only lizard`; two runs at once with a second `--work`
  folder and `--port`. Nagas kill whatever wanders into their ruins (`NagaFeud`): keep them out of a test held there.

### 3.37 The 0.71.0 batch (2026-12-24)

- **Making a jointed model smaller** (Bezorro, `S = 0.66` in `bezorro_model.py`): never scale the pixels. The big shapes shrink with `S`; what must be
  counted in pixels is given back in drawn pixels (`U = 1 / S`): line widths, eyes, the blade, rivets, small moves. Then take detail away: fewer, bigger
  plates, thicker horns and limbs. Everything that touches the body follows: hitbox, `RigData`, shots, path widths, shield, haze, foot search,
  `check_grounding --write`. Measure against the user's own low-density sprite (`art/BeetleKnight-LowDensity.png`).
- **Armor that walks well** (`art/templates/walkkit.py`): each of vanilla's leg frames is typed out as near leg, far leg and part (thigh, knee, shin, boot,
  sole), so a colour stays on its part while the leg moves. A set is a table of paints per part (lit, mid, dark; the far leg darker), a sleeve the same
  along the arm (sleeve, elbow, forearm, cuff, hand; `None` shows the skin), a robe a skirt of constant width with a fold over the leg next to us, a
  trim and a hem that sway a pixel. Nothing hangs over the walking leg (the hip cogs moved up behind the breastplate). The preview that tells: whole
  players, all 14 frames side by side with vanilla's sets under them.
- **A rule measured on vanilla** (`check_armor_walk.py --vanilla DIR`): when the user says "like Terraria's", export Terraria's sheets, find a number that
  separates what they like from what they don't, set the limit at vanilla's upper quarter, and check that the old art fails it.
- **The parry** (`Content/Mechanist/Parry/`; user's numbers: 0.33 s window, first hit negated and the window over, no attacking meanwhile, 0.5 s of
  invincibility, very brief slow motion, 30 s cooldown):
  - `ModPlayer.FreeDodge` is asked only on the hurt player's client, only for dodgeable hits, before every dodge chance. `ImmuneTo` is asked on every
    side for every hit: the ward lives there, or undodgeable hits and other cooldown slots slip through `SetImmuneTimeForAllTypes`.
  - Clocks count the player's own updates (`PreUpdate`), so a slow motion that holds the player holds its guard; drawn effects count
    `Main.GameUpdateCount`, so they keep full speed in the slow motion they start.
  - **A key in slow motion**: `ProcessTriggers` runs with the player's update, which a slow motion skips four times in five. Note the press in
    `ModSystem.PostUpdateInput` (every frame), keep it a few frames, and use it up in `ProcessTriggers`.
  - To stop an item in use, do what vanilla does to a stunned player: `channel = false; itemAnimation = itemAnimationMax = 0`. `itemTime` stays, or
    the skill cancels a slow weapon's recovery.
- **Something every side must run alike** (the parry's `ParryPacket`): the owner acts at once and tells the server; the server checks who speaks, that the
  step before it was told, and the cooldown (with some slack: slow motions don't start on the same tick everywhere), runs it on its own copy (the slow
  motion holds its enemies too) and passes it on. A spot in a packet that is too far or not a number becomes the player's own. Vanilla works a PvP hit out
  on the attacker's client: only `ImmuneTo` can stop it there.
- **Testing packets without clients** (`tools/server-test --only parry`): `ModPacket.Send` is detoured to catch the bytes, then handed to `Receive` as each
  side in turn (`Main.netMode` and `Main.myPlayer` set for the call, the copy's state cleared between sides). A hit that lands needs `netMode` 2 there (a
  server has no font for the damage number); a projectile's hit on a player isn't worked out in it, so that one is asked in singleplayer's name.
- **When a node's skill is replaced**, keep the node: rename it in `LoadData`, keep its price and passive, and give the parry to whoever had paid.

### 3.38 The 0.72.0 batch (2026-12-24)

- **"Same rarity as a vanilla enemy"** (the Cog-Hog and the Unicorn): decompile `NPC.SpawnNPC`, find the vanilla enemy's branch, and work out its share of the
  pool for each ground and hour; that share, over vanilla's own weight of 1, is the `SpawnChance` (0.1 for a 1 in 10). Test it by calling `SpawnChance` with a
  `NPCSpawnInfo` made by hand for every ground.
- **A charger that is fair and never looks stuck** (`CogHog`): it needs a run-up (closer than that it backs off, but only for so long: `CorneredTicks`), it
  plants itself for the telegraph, it never turns in the ram, it looks a few columns ahead to hop in time, and a wall is a punish window. Run it against a
  stand-in who stands and one who jumps: the first must always be hit, the second almost never.
- **An enemy with no contact damage keeps its Classic life in Expert** (decompiled `NPC.ScaleStats`: skipped at damage 0) unless
  `NPCID.Sets.NeedsExpertScaling[Type] = true`. The Mechromancer had half its life for a month. `tools/server-test --only mech` ends with the list of
  every enemy with less life than its `SetExpertStats` says.
- **A figure from parts** (`art/bloodmoon/mechromancer_parts.py`, over `partkit`): the head typed by hand as letter maps (cowl, skull, jaw apart so it can
  drop), cloth as a function of the share of its width (so its folds swing with it and never crawl), sleeves and claws from a shoulder, a wrist and an
  angle, one `Pose` a frame. Look at the head alone first, then one pose at 10x, then every pose; fix clutter by taking away, not by adding. Round things that
  turn (a gear, a flame's tongues) are sampled 5 x 5 a pixel and take the commonest letter (`common`): clean teeth at every angle.
- **A part that is also a shot** (the halo): one drawing routine for both (`MechromancerHalo.Draw`), a sheet of its own behind the body with its place in every
  frame in the RigData, and the shot tells its master it is out every tick (`HaloAway`), so neither looks for the other. `OnKill` decides on every side whether
  it was caught or broken, with some slack for where each side has it.
- **A one-shot telegraph that hands over** (the graves): the projectile outlives its telegraph and stays open round what comes out of it; what still counts as
  "to come" is a question on the projectile (`StillToRaise`), or a cap counts it twice.
- **Sparks in the effect's own colour**: look at vanilla's `Dust.png` before picking a torch dust; 302 (`DustID.Terragrim`) is the mint one.
- **Orbits and spins**: add to an angle every tick and ease its speed; an angle worked out from the game clock jumps when the speed changes.
- **A dash on the ground** (Bezorro): aimed down at a target from a floor, a body loses its speed to the floor every tick. Fly level when it starts on one,
  carry on along it when it comes down at a slant.

### 3.39 The 0.72.1 batch (2026-12-24)

- **A machine that must pitch** (`art/oldbrasstown/make_bull_art.py`): write the body as a function of its own space (`skin(x, y)`: which plate is there, how
  lit) and ask it for every pixel, 4 x 4 samples, the commonest answer. For a small pitch (a gallop) **slide its columns by whole pixels** (`slide`) instead of
  turning it: nothing on it crawls (the gallop's flicker fell from 4.7% to 0.6%). Turn it only for the big moves (a rear, a buck), report those in
  `check_flicker` (`--report Rear Kick`), and keep the planted feet still with `held(point, pitch)`. Small details (rivets, tack) are single dots or maps
  put at a point of the body, after it.
- **A face in shadow** (the Mechromancer): fill the hood with its ramp's darkest step, draw only the lights (the glow letters), keep a pixel of dark between
  every light and the hem, and let no more of the glow spill than the lights' own edge: a green wash turns the dark into a mask.
- **A charger's room** (the bull): too close to run, it walks off with its back to the player for a while; give that back a danger of its own (the buck), or
  following it is free. A blow that lands beside the body (hooves, horns) goes in `ModifyCollisionData`, from synced state: each client then checks its own
  player against the box where it is drawn.
- **Someone's own elites**: subclass `EliteRankSource` (the rank is set, never rolled) and let the thrall's `GlobalNPC.OnSpawn` know its master from that
  source. `PreKill` false stops vanilla before `OnKill`, so an elite's death blast and split must be called from `PreKill` (`EliteEffectsNPC.DeathPowers`); the
  halves of a split come with their parent as source: pass the master on.

### 3.40 The 0.73.0 batch (2026-12-24)

- **A small area in an old world and a new one** (`Content/Secrets/GrottoGarden`): plan first, touch nothing until the whole plan fits (`Fits`: every cell natural
  ground, a small natural thing or empty; no wire, no placed wall, no liquid but water), then build. The same rule serves both: a new world's pass after
  "Final Cleanup", an older world's single try in `PostWorldLoad` behind a flag. Clear an object whole (`Clear` floods its joined cells), or half a pot
  stays. Give it a way in that a player fits: 5 tiles high (a step on each side of 3), ending in a cave a 2 x 3 body can walk 700 tiles of (`Room`).
- **What hangs or grows needs a square hold**: `Tile.SmoothSlope` slopes nearly every tile of a steep vault, and a vine on a sloped tile falls. Choose the
  vines' columns in the plan and leave those tiles out of the smoothing. Vanilla's own plants: `PlaceLilyPad` (3 deep over jungle grass, open air above),
  bamboo as plain tiles then framed, `PlaceJunglePlant`; jungle plants' frames 144 and 162 are the spore and Nature's Gift: never pick them by accident.
- **A waterfall** is a half block with water on one side and air on the other (decompiled `WaterfallManager.FindWaterfalls`), and nothing over it.
- **An NPC that is always there** (`MagicalSnail`): not saved, not a town NPC: its area's system puts one back when none is there and takes away a second;
  `CheckActive` false, `dontTakeDamage`, `dontTakeDamageFromHostiles`, `immortal`, no velocity. It talks through vanilla's window with `CanChat`, `GetChat`,
  `SetChatButtons`, `OnChatButtonClicked` and `NPCID.Sets.ActsLikeTownNPC`; its text can hold item tags (`[i:313]`) and colours, ten lines of 460 px at most.
  The window's text is the local player's: refresh it when the world data changes what it says. The ground under it is a `GlobalTile`'s to keep: a pickaxe
  asks `CanKillTile`, a bare `WorldGen.KillTile` does not.
- **Giving items to a quest over the network**: the client takes them out of its own bags and sends the counts; the server adds what fits and drops the rest at the
  sender's feet, whatever the reason (too far, done, two players at once).
- **A wing** (`art/underworld/make_dragonete_art.py`): lay it flat once (arm, forearm, three fingers, the skin's valleys), then turn it by two angles, the outer half a
  beat late. The skin's trailing direction must never run along the bones, or the wing shuts into a stick for a frame: set it per frame (`TRAIL`).
- **A volley that asks "did they all miss?"**: count the bolts in flight and let every bolt say how it ended, hit or not (`BoltSpent`); ask only when none is left.

### 3.41 The 0.74.0 batch (2026-12-24)

- **Mystical, not silly** (the Magical Snail's second drawing; user: "it should look more mystical and cooler ... instead of stupid"): what made the first one silly was
  the cartoon face: white eyeballs with pupils, a grin, a head as big as its shell. What made the second one work: no face to read (lamps for eyes, one small mark on the
  brow), one great shape that carries it (the shell, half of the sprite), a dark body under few, strong lights, three hues at most besides them, and things that
  move without a cause (shards that circle it, light that runs along it). Try the silhouette and the biggest shape alone first.
- **A spiral** (`whorl` in `art/secrets/grottogarden/make_snail_art.py`): one formula tells how many turns in from the mouth a point lies and how far across the whorl it is; the
  shading, the seam, the flutes, the runes and the stars all ask it, so nothing on it can drift apart. Work the stone out once and keep it (`CACHE`).
- **Lights in sheets of their own**: the base sheet holds each light still (nothing to flicker); `_Glow` holds the same lights with their wave running, and a second sheet the same
  frames in another mood (`_Anger`), faded into each other by the code. A soft halo (`Assets/Effects/SoftHalo.png`, white on black, drawn with alpha 0) sits on each.
- **A creature that lights itself gets dyed by its own lights** (one light colour for the whole sprite): give it a floor (`MagicalSnail.OwnLight`), or a violet shell turns brown.
- **Counting what is left of a structure** (`GrottoGardenSystem.Survey`, `Measure`, `Watch`): a byte a cell, taken when the last world pass is over, saved with the world; compared
  once a second on the server; count what must be broken on purpose (blocks, walls), never what is cut by a passing sword or grows back. Warn at half. The flag that ends it is
  set at once, before the scene that shows it: leaving the world can't undo it.
- **A quest that fails for good**: `ResearchNode.Failed` (the red cross and its line in the log), refuse what is still handed in, and say it in the chat, in the log and beforehand.
- **GIFs of a still place** (`save` in `tools/sim/update_0_74_0_sim.py`): each frame holds only the pixels that changed, in a palette made for them alone: true colours at a third of
  the size. Keep the ground's light still between events, or every pixel changes.

### 3.42 The 0.75.0 batch (2026-12-25)

- **Structures ask before they build** (`Core/WorldGeneration/StructureRegistry`): a structure's system calls `Add(name, () => box)` in `Load`; every builder asks `IsFree(box, gap, self)`
  before it takes a place, whether the world is new or old. `Conflicts()` is written to the log when a world is made. Passes hung on "Final Cleanup" run by
  `SafeGenPass.Order` (lower first; the one with the least room goes first), not by their systems' names. `GenVars.structures` is null or another world's on load.
- **"Always one" is a promise about every world, so it is tested on many** (`run.py --only worlds --worlds "seed:size,..."`): `Exists` is the only guard (never a "tried" flag that
  gives up), the search ends in stages that ask less and less of the ground (`GrottoGardenBuilder.Care`), and the test counts what stands, not what was logged. It found a
  third of small worlds without a Hidden Grotto: seaweed, sand bars and other caves had been taken for obstacles.
- **`StructureMap.CanPlace` refuses hearts, chests and evil stone** by its default list of valid tiles: hand it your own.
- **A dungeon as a map** (`art/disposalfacility/make_facility_layout.py` writes `FacilityLayout.cs`, a character a tile): the script checks that what hangs has a ceiling and what stands
  a floor; the builder copies, frames and mirrors; `Mend` puts the shell and the liquid back on every load. Liquid stays only behind rims: a pool higher than its floor runs out.
- **Unbreakable, all of it**: `CanKillTile`, `CanExplode`, `CanReplace`, `Slope`, `KillTile` with `fail` (a bare `WorldGen.KillTile` asks nobody), `KillWall`, `CanBeTeleportedTo` on the walls (rods and
  potions), and **actuators**: decompiled `Wiring.DeActive` asks `CanKillTile` only when something lies on the block, so the top course of a floor opened to a lever. `Core/Systems/ActuatorGuard`
  now asks for every block of ours. Whoever is inside all the same is set down outside (`VineBarrierPlayer`).
- **Light and pictures on walls**: `ModWall.ModifyLight` runs for every scanned tile whatever stands in front of it, so a liquid glows by its wall. `ModWall.PostDraw` with the `SpriteBatch` lies over
  every wall and behind every tile (vanilla draws walls in a batch of their own and flushes it first): the vessel, the sludge's veins. A wall's frame styles 15-19 x 3
  rows make a picture of 5 x 3 tiles (`WallFrame`).
- **An enemy with no damage isn't scaled** by Expert (decompiled `NPC.ScaleStats`): `NPCID.Sets.NeedsExpertScaling[Type] = true`, or it has half the life written for it.
- **Taking over a player** (`BreathStolen`): only their own client may do it: `SetControls` writes the controls every tick (vanilla sends them on), `PreItemCheck`/`PostItemCheck` lend and give back
  the cursor, the hand goes back to their own item afterwards. The server decides who is held; the client only says "it has reached me" and is checked.
- **Letting two players hurt each other without touching their PvP switch** (`StolenPvp`): vanilla asks for `hostile` and `team` in `Projectile.Damage`, `Player.ItemCheck_MeleeHitPVP` and the server's
  message 117: set them for the length of the call, put them back in a `finally`.
- **A second look for every frame of a boss** (`Salamancer_Hot`): render the pose again with one thing changed and keep only the pixels that differ; the code lays them over the rest.
- **A radiation sign with two blades up is a face**: one blade up, two down.
- **A place must be light enough to fight in**: the first hall was lit to look good on a picture and hid the players. Render the real light with a player in it before calling a room done.

### 3.43 The 0.76.0 batch (2026-12-25)

- **A big creature is a relief** (`art/templates/relief.py`; `art/disposalfacility/salamancer_model.py`): limbs drawn one by one, each with its outline, look like balloons tied together. Every round part
  is a height; where parts of one skin meet their surfaces melt into each other, and a line is drawn only where there is air or a real step down. `paint(..., under=field)` makes a limb on its
  own plane grow out of the body on another. Scales, cracks and spots are written in the part's own length (`t x its length at rest`), so they stay on it as it bends.
- **Threat is in the head**: a brow like a shelf, an eye with a slit in its shade, teeth that don't fit the mouth, the head lower than the shoulders. A bright mane beside a small eye wins over it: darken
  everything near the eye.
- **Weight is timing**: slow before, fast through, still after. A walk goes foot by foot: the generator says how far the body goes over the planted foot in each frame (`R.WalkStep`), the AI
  moves exactly that (`RunWalk`: `Step` counts the steps, `StepAt` is when one began, both synced), nothing turns or stops her inside a step, and the footfall has its dust, sound and
  shake. The test measures how far the planted foot ever is from where it came down (9.5 px: one frame's worth).
- **Scattered light is packed as a few boxes a frame** (`split` in the generator, `DepthLayers.DrawParts`): glow and overlay layers took 46 MB of texture as one loose box a frame, 19 MB as at most
  eight tight ones. Count a new boss's megabytes (width x height x 4 over its sheets) against the others'.
- **A slow motion before a blow** (`Salamancer.HoldBreath`): every side starts a zone over the whole arena when its own boss reaches the tick (`SlowMotion.ForceZone`). 50 real ticks pass 18 of the
  entities' own: begin it 18 ticks before the blow, and time runs again just as it lands. The hall goes dark behind her by one black quad drawn before her planes.
- **The line of a sweeping beam shows the sweep**: it runs once along the whole way it will go while she charges, then stands where it begins. Work out where a player is safe from the beam's own
  numbers (its line, its thickness, a player's box) and write that in the balance row, not a guess. Vanilla draws no NPC more than 800 px off the screen (decompiled `Main.DrawNPCs`), so a
  warning that must cross an arena needs `NPCID.Sets.MustAlwaysDraw[Type]` and a distance check of its own in `PreDraw`.
- **A hazard on platforms** (`HallCurrent`, `CatwalkShock`): any run of platform tiles counts, the players' own too, or they would build their way round it; picked with one pass and
  `Main.rand.NextBool(++found)`, nothing kept. Its two sparks run in from the ends and meet: the warning is its own clock.
- **Stunning a player** (`Electrocuted`): a debuff is the sync; `SetControls` empties the controls, `noItems`, hooks and mount let go. No knockback, or it throws them out of what holds them.
- **"Like vanilla's X"**: export X's sheet, measure it (size, frames, stance, where its feet end), stand the new sprite beside it at the same scale, and give it X's box. Draw it from nothing in our palette.
- **A server's projectiles reuse their identity**: a test that counts new ones by `(identity, type)` over a whole fight counts a fraction of them. Compare with the tick before.

### 3.44 The 0.77.0 batch (2026-12-25)

- **Something of a sprite that lights up piece by piece** (`Salamancer`'s back plates): the generator keeps, for every pixel of a plate, whose it is and its colour when it burns (`Coat.lit`), drops what
  is drawn over it, and packs each plate's visible part as a box of its own (`PlateParts`: frame x plates + plate). The code lays them over any pose, by how far each has come. No picture has a lit plate in it.
- **A tighter atlas**: `DrawParts` for whole planes too (a few boxes a frame instead of one loose one: 148 frames in 80 MB where 109 took 74). `tools/packed_boxes.py` reads both kinds for the checks. Scaled (the
  bestiary), pieces must share their edges: `DrawFrame(piece: true)` rounds none of them.
- **A meter on every side, one judge**: the plates count on each side alike, the server's count goes with every message about her (`SendExtraAI`), and what is drawn is one property for every phase (`Burning`).
- **Is a bullet pattern hard, and can it be dodged?** Write it in Python by the same formula and ask: a flood through (place, time) with a player's speeds says from where there is a way without a hit; somebody who
  stands still, runs or flies in circles says how much not looking costs; a greedy dodger with a short look ahead says what a good player pays. The first draft of the shout never hit anybody on the floor.
- **Player-sized gaps**: a fan from one point has none near it. Start its shots on an arc as wide as the weapon that throws them, and let the test print the free px between neighbours at real distances.
- **Whoever a boss holds is drawn a tick late**: vanilla updates the players before the enemies. A slow hand hides it, a shaken head doesn't: put them in place again at the end of the boss's own tick
  (`Salamancer.CarryVictims`). Half in a mouth: the mouth's front is a picture of its own, drawn over them by a `PlayerDrawLayer` with `DrawData.ignorePlayerRotation`, while `Player.fullRotation` lays them along the jaws.
- **"The boss was seen lately" must outlast a slow motion**: under `SlowMotion.ZoneSpeed` (0.2) an NPC updates once in five ticks. A system that asks whether its boss updated within the last two loses it for two of every
  five, and with it a hold or a closed room. Every tracker did until 0.79.0 (§3.46: `Sighting`, `SlowMotion.Lately`). Test every hold once in a slow motion.
- **A thing of a boss that players can shoot** is an NPC with `NPCID.Sets.ProjectileNPC` (no elites, no bestiary, no kill): vanilla then scales its touch with the mode but never its life: set `lifeMax` by the mode. And
  small Hardmode enemies get 10% more life than is written unless `NPCID.Sets.DontDoHardmodeScaling` (decompiled `NPC.ScaleStats_ApplyExpertTweaks`): look at the life the test prints.
- **An attack that kills everybody** (`SalamancerVictim.MeetTheLight`): their own client does it (`KillMe`), as soon as the synced state says it has reached them, again every few ticks while it lasts; never the server. Give a race
  against the clock its sums (life, seconds, what one player of the tier does) before calling it fair.
- **Walls and ceilings for a small enemy** (`RoubaBrisa.Grip`): a synced byte for what it holds on to and a synced spot it goes to; the server changes them, every side moves by them; the box changes with the grip and the
  side it leans on stays where it is. `Collision.CanHitLine` wants a free tile over its start: from under a ceiling, look from a tile lower.
- **A GIF pays for every pixel that changes**: compare each frame with what is shown, not with the last one, and let a pixel stay while it is within a few steps of it (`update_0_77_0_sim.save`).

### 3.45 The 0.78.0 batch (2026-12-26)

- **"Like that mod's boss"**: read how it is made (its public source if there is one, else `ilspycmd`), and render one frame of it beside ours with the bench, privately. Write down in a line each what makes it good, then build that
  from nothing in our own colours and grid: no line, texture or sound of theirs. Mars' beam came down to size, a blazing base, white rims round a dark heart, flow at several speeds, and light that falls far off it.
- **A big beam** (`art/effects/SalamancerOmega.fx`, `SalamancerOmega`): two passes over one quad, the fire opaque (dark between the threads, or nothing in it shows) and its light added, almost none of it on the beam itself. A flat scroll of
  noise reads as a curtain: map x through `asin` and it is a cylinder that turns, with a far side going the other way. Stretch the noise along the flow (a tenth as fine as across it). One hue in steps from near black to white. A hair of
  light a blink before it opens says more than a longer flash.
- **Noise from a texture, not from a hash**: `Assets/Effects/PlasmaNoise.png` (`art/effects/make_plasma_noise.py`: red soft, green veins, blue grain; tiles), bound as `Textures[1]` with `LinearWrap` before `Begin(Immediate)` and taken off after.
  Draw the shader's quad with no source rectangle: vanilla's `MagicPixel` is taller than a pixel, and a 1 x 1 source gives the shader a thousandth of its coordinates.
- **A screen filter that bends** keeps off what must stay sharp (the sun, the beam: a hole in its falloff), fades to nothing within 60 px of the screen's edge (there is nothing past it to bend in), and settles by itself when nobody asks for it
  any more: vanilla fades a filter's opacity, not what it bends.
- **The bench** (`tools/fx-bench`): every new shader is looked at there first, at the size it has in the game; a filter is tried on a finished picture. `update_0_78_0_sim.Bench` runs hundreds of frames in one go for a proof.
- **Something worn that stands out further than a player's frame** (`IrradiatedScalesLayer`): the equip slot keeps an empty 40 x 1120 texture, so slot, vanity, dye and hiding are vanilla's, and a `PlayerDrawLayer` after `BackAcc` draws it from a
  roomier cell where vanilla would (its bob by hand: -2 px in body frames 7-9 and 14-16). At 4 to 8 px a part is drawn by hand as letters: polygons turn to mush. Parts of one colour need a dark seam where one lies over another.
- **A meter only its owner can count** (combat: their client works out their hits): the owner sends when it starts and stops, with the value then; every side counts on from there; the full effect is a buff, whose list vanilla sends to everyone.
- **A balloon of our own** (`GhedalariLesson`): a `ModEmoteBubble` whose `PreDraw` returns false draws the whole of it, any size, its tail where vanilla's is (20 px from its side); one type a topic, made in a loop (`[Autoload(false)]`,
  `CloneNewInstances`), so vanilla's own message says which. `Command` = `LocalizedText.Empty` and `IsUnlocked` false keep it out of the chat commands and the emote menu.
- **A language players learn**: roots that repeat (the mouth in *eat* and *song*, the lid in *sleep* and *tear*), the rune always shown and its meaning under it, never instead of it, or it can't be matched with what somebody says. An order hidden
  in a text must follow from its meaning alone: check that no verse begins as the one before ends.

### 3.46 The 0.79.0 batch (2026-12-26)

- **Is that boss here?** `Core/Templates/Sighting<T>`: the NPC notes itself from its own update, and it is there for as long as its slot holds a living NPC of its kind. Never "it updated in the last two ticks": twelve trackers asked that, and in a
  slow motion grabs let go, arenas opened and natural enemies came in. For what isn't an NPC (a haze's strength, a glow, a mark on a player) ask `SlowMotion.Lately(marked, ticks)`, which waits longer while time is slow.
- **A bug that only shows in one state is measured in that state**: the same test on the build before and on the new one, with the state held on for ever (`Grabs.Slow`), counting ticks. Keep a copy of the test folder that still compiles against
  the old build.
- **A drawing that must go on evenly while time is slow** (the Salamancer's last charge): draw by `Timer + SlowMotion.HeldFraction(NPC.Center)` (`Salamancer.Clock`), not by `Timer`, which then moves once in five ticks. Moments (a sound, a shake) still
  belong to the ticks.
- **A leap that catches somebody in the air** (`Salamancer.PlanLeap`): choose how high her jaws must be and in how many ticks; the pull is then 2h / (n(n+1)) for n whole ticks (not 2h / n²: the game adds the pull before it moves). Measure the free
  height over the way, not over the start. Say what happens when she dies up there: `BossNPC` stops a dying boss, so she has to go on falling.
- **A creature of gel** (`art/disposalfacility/blob_model.py`): one surface, a smooth union of ellipses, so it stays one body whatever it does; each pose is a few lobes. Lit from inside (light falls off from its core, dark towards the edge, a bright rim),
  not from outside. What hangs in it moves by whole pixels and turns in few big steps, or it crawls; parts of one thing (a skull, its jaw, its teeth) are rounded together, once. The web of light in it may move a pixel a frame, no more.
- **Somebody inside something**: list the NPC in two of vanilla's caches (`DrawBehind` with `NPC.hide`: `DrawCacheNPCProjectiles`, just before the shots and the players, and `DrawCacheNPCsOverPlayers`, just after them) and draw it twice: most of the gel
  first, a thin film of it with all it carries last. One pass over them at 40% left them a shadow. Put a light where they are (`Lighting.AddLight`), or the dark round them wins. If a drawing in those caches throws, vanilla removes the NPC.
- **A trap that isn't a stun** (`BlobVictim`): in `SetControls` only what moves or leaves is taken away; the hands and the potions stay. Its damage is their own client's, off their life directly (`statLife`, `KillMe`), so armor and immunity don't touch it;
  `ImmuneTo` keeps everything else out. The ways out (mirrors, potions, rods) are one list: `BezorroArenaItems.IsWayOut`.
- **Teleporting ahead of somebody** (`Blob.Foresee`): their smoothed speed times the time until it is whole, then the nearest place there where it fits and has them in sight, less far ahead when there is none. Somebody who stands still gets it on top
  of them, so it is harmless, and to be seen, for half a second before it is whole. The test asks both ways: somebody who goes on is met, somebody who turns round isn't.
- **A node that gives an item** (`ResearchNode.Reward`): `ResearchPlayer.GiveRewards` gives it once, remembers it by the node's name, waits for a free slot, and so also reaches characters who already had the node. Nothing is dropped on the ground.
- **An item held to the mouth**: vanilla's hold-up turns an item about its lower corner. `UseStyle` runs after it: set `itemRotation` and `itemLocation` so that the part you mean is where you want it, on every side.
- **"The beach"**: vanilla's search (`TeleportHelpers.RequestMagicConchTeleportPosition`) is what the conch uses. In a world with a Junkyard the ocean is on the right (§3.47).
- **`tools/check_flicker.py` reads three planes by name** (`Far`, `Body`, `Near`): for a layer with another name give it a copy of the rig data in which that layer's tables are called `Body...`, or it reads one layer's sheet with another's boxes.

### 3.47 The 0.80.0 batch (2026-12-26)

- **Vanilla's own item first** (user: "There was no need to create a new item that does the same thing"): before a new item, look whether the game has one that does it, and give that one. If something in our worlds is in its way, change that (`Core/Hooks/
  MagicConchHooks`: the conch goes to the ocean that is left), with vanilla's way as the fallback. `ResearchNode.RewardKey` holds the item's name too, so a changed reward reaches those who had the old one, once.
- **A smooth move is more pictures, not faster ones** (the Salamancer's last charge: 12 -> 82). Give each part a delay of its own (`follow`: head, then crest, arms, tail), hold few pictures long and many short (`SagLens`, `GatherLens`), and end a move by
  overshooting a little. In slow motion a picture may stay two of her ticks at most. Watch the texture memory: 231 frames are 123 MB.
- **A slam's wave** is `Core/Templates/SlamWave` (the walk over the ground, the hitbox, rise and fade) with a `SlamWaveLook` (size, nine colours, what it carries); `Core/Visuals/SlamWaveArt` draws all there are in one pass a frame. A new boss's wave is a look
  and a sheet of debris, not a new drawing. In a proof: `tools/sim/slam_waves.py` (`tick` for a made-up one, `follow` or `film` for a recorded one, `--bench`).
  - What gives a wave its shape is its silhouette (a hooked lip round a hollow barrel), then what goes round in it, then light. Its back must lie on the ground it has just crossed, or it hangs in the air over steps.
  - Light round a shape in a shader: measure how far off the shape a pixel is, round (`length` of the two overhangs, not the greater of them, which lights up a box), and let it reach zero before the quad ends.
- **Something instead of a vanilla spawn** (`OrbullomStars`): take the moment vanilla lets it go (a `GlobalProjectile.PreAI` on the spawner), roll once, on the server. An artifact that nobody holds yet is a projectile, never an item on the ground: the audit claims
  an item for the world within a second.
- **What a hit really took** (`BouncedShot`): use `HurtInfo.SourceDamage` in `OnHitByProjectile`, never the projectile's `damage`, which the game multiplies twice. A hostile projectile's hit is worked out on the hit player's own client; that client rolls, and
  the server takes the shot out of the world after checking the word it gets.
- **Giving mana back** (`OrbullomPlayer`): `ModifyManaCost` with `mult = 0` makes the cast free, also with no mana left; `OnConsumeMana` is then called with 0 and gives. Measure the true cost with your own hook switched off, or it is 0.
- **Look at everything on a proof before calling it a drawing**: glows, edges and leftovers from the scene before show there first (the square light round the waves was in the game's shader, not in the picture).

### 3.48 The 0.81.0 batch: redrawing a boss (2026-12-26)

- **Two clocks** (`CursedConductor.Visuals.cs`): what hangs and turns below the belt loops for ever on its own sheets (Tail, Hem), what he does is above it (Stack, Body, Near). Nothing below jumps when a move begins, and a move needs no copies for every
  phase of the coat. The seam is a belt that never moves.
- **Leaning into a movement without turning a sprite**: draw the loop in a few leans (five), and let the game go from one to the next a step at a time, with some hysteresis. The shoulders go forward, the bell swings back, the cloth trails.
- **A mirrored sprite can turn**: give the turn a middle pose that is its own mirror image (his front, the lantern in both hands), mirror there, and play the way in backwards. Hold it until a move is over. This is the client's own (`shownSide`); what the
  server does goes by `spriteDirection`.
- **What must read is typed, what flows is computed** (`conductor_model.py`): face, cap, hands, lantern and turbine are maps typed by hand and moved by whole pixels; a lean shifts their rows (`leaner`), never a rotation; only a cap in the hand is turned
  (`turned`: each pixel the colour that has most of it). Sleeves and the coat are shaped in code. Key poses with an ease between them (`play`), then what hangs from a spring (`hang`).
- **A trembling is one pixel, every other picture, of one part.** Everything shaking each picture reads as flicker, and `check_flicker.py` says so (6% to 0.1% for his shriek).
- **Something long that bends** (the ghost train): many headings (49, 3.75 degrees apart) sampled from shapes in its own space, sixteen samples a pixel, the winner takes it. At 22.5 degrees a loop snaps.
- **A warning that looks like what comes**: the track itself, laid from the gate and glimmering the way the train will run, not dots. One picture a heading does straights, rings and waves.
- **Burning in and out** (`GhostGates.BeginVeil`, `GhostGate.fx`): a shader over packed sheets needs the place of every box on him: set `uPage` and `uShift` before each draw in an Immediate batch. Always with a way back: no shader, a plain fade.
- **A face before its shoulders, with three planes** (0.81.1; D4 rule 13): on the Near plane the shoulder parts leave out what the head covers (`tuck`), with a dark line and a shadow round it, so it needs no fourth plane and no code in the game. A hand
  that is at his face gets its forearm laid over it by itself (`limb`, `AT_FACE`). A hand on its way there swings out beside the face. Count it in the finished sheets (the head drawn alone, against the Near sheet) with a check that the head's own colours
  match: a count from a sheet that is read wrongly is zero as well.
- **A look that moves a muzzle waits for the shot** (0.81.1): the server throws from the lantern at rest and doesn't know what a client draws. So the outburst that flings the lantern out waits while it gathers its light, and brings it home before the next
  throw (`BurstHome`); the suite tries every moment of the attack (`Flung`).
- **Test what a client would show on the server** (`--only conductor`): the choice of a picture is plain code; call it by reflection for every state and tick, and record it for the GIFs, so the proof shows the mod's own choice.

### 3.49 The 0.82.0 batch: a boss's magic redrawn (2026-12-26)

- **An attack that is an NPC is never an elite**: `CogpunkSets.NeverElite[Type] = true` in `SetStaticDefaults` (vanilla's `ProjectileNPC` set does it too, but also changes how the mode scales it). A real enemy that a boss's attack makes: spawn it with `EliteEscortSource`.
- **Prove that new looks change nothing**: `COGTEST_PART=hurts` with `tools/server-test --only fungi` prints in a minute when (ticks) and how far each of his shots hurts. Run it on the old build and the new one and compare the lines.
- **After every shader edit, build it and run `python -P tools/check_effects.py`** (four seconds): each `.fxc` must be, byte for byte, what its `.fx` compiles to, and every parameter the code sets must be in it. `Parameters["uName"]?.SetValue` skips one that isn't there in silence: an edit to `PrismBeams.fx` that kept the light in the laser still as the view moves had never been built, and neither the game nor the proofs said so.
- **After adding content, run `python -P tools/check_textures.py`**: a class without a picture gets the placeholder and one line in the log. The proofs can't show it (they draw the sheet you name), nor can a server test (no textures): the Salamancer's `BloomOrb` was nearly invisible from 0.77.0 to 0.81.1. Try a new check on the version that had the fault: the first draft of this one passed it. The player's own log (`tModLoader-Logs/client.log`, `Texture.Missing`) says it too: read it.
- **A helper that sets `noGravity`** (`Common();`) hid from `check_grounding.py` that a creature floats; the tool follows such calls now. When it says a table doesn't match, look first whether the thing walks at all: `--write` would have made a row for a mushroom in the air.
- **A shot that lives on to be looked at**: longer `Life`, and `CanHitPlayer` / `Colliding` false past its hurt ticks (`HurtTicks`, `Burning`). A big cloud nobody should lose the fight behind: `Projectile.hide = true` with `DrawBehind` into `behindNPCs`, and `DrawScreenCheckFluff` as wide as it is drawn.
- **All of a boss's shader effects in one system** (`SporeArt`): the first shot that is asked to draw itself draws them all, a batch a kind; pools for spores and puffs; what is left when no shot is there is drawn from `PostDrawTiles` (and that must not set the flag that says somebody drew it, or it blinks).
- **A warning as wide as the danger** (`PrismBeams.fx`, `Comb`): the shaft fills from its middle, arrows run the way it will come, the lanes stay dark. For a single beam, strands that close in on the line are a clock everybody reads.
- **A small cloud is a few billows, not grain** (`SporeMist.fx`): twelve puffs that swim round each other, each a lit ball with a depth of its own, so one stands before the other with a round edge. Noise only bends them, with its broad swells. Noise by itself looks like static under about 100 px.
- **A shape somebody knows** beats a finer blob (`SporeBlast.fx`): his explosions are toadstools, so they are his.
- **Round things that turn** (`art/templates/toadstool3d.py`): solids (dome, gills, stalk, eggs), lit in their own space, sixteen samples a pixel, the winner takes it. A face is laid on in px, not in angles. `settle` (`make_mushrooms_art.py`) takes out what `check_flicker.py` would find.

### 3.50 The 0.83.0 batch: a mage's armor, the Enchanted Cog's weapons (2026-12-26)

- **Nothing worn on the head goes below row 13 of its cell** (26 px at 2x): 37 of vanilla's and our 39 chest pieces measured begin there (two at row 12), and the game draws the front arm and shoulder after the head, so whatever hangs lower lies on the robe and is cut
  by the arm (the Orbullom's collar until 0.83.0). A proof has to be put together in the game's layer order to show it: `armor_preview.compose(..., crown=, overlay=)` draws an own layer right after the head, under the arm.
- **A debuff that is taken away before it acts** (`NagaArmorPlayer`, `Core/Combat/DebuffOrigin`): the game has no hook for "a debuff is coming", and a detour on `Player.AddBuff` would cost everybody. The wearer's own client compares its buff list with last tick's in
  `PreUpdateBuffs`, before any buff acts: 0.3 thousandths of a millisecond a tick, only while the set is awake, no memory. `DebuffOrigin.IsAttack` says whether somebody laid it on or a place did: **every new debuff that a place, an item's own cost or a timer gives goes into
  `CogpunkSets.NoAttack`**; one that both a place and an enemy give gets `DebuffOrigin.From(type, inThePlace)` (Corrosive Stain).
- **Life and mana given back in `PreUpdateBuffs` are clamped to the bare maximum**: the equipment hasn't been counted yet. Give them in `PostUpdateMiscEffects`, a tick later.
- **After `OnTileCollide` vanilla moves a projectile by whatever velocity is left, without another look at the blocks** (decompiled `Projectile.HandleMovement`). Never make longer there what the collision cut: the Runewrench's cog climbed into the rock. Set the climb in `AI`.
- **Lit pixels on a held weapon** (`Core/Visuals/HeldGlow`): implement `IHeldGlow`, put `<Name>_Glow.png` beside the sprite. The layer finds vanilla's own entry for the item and adds the glow with its place, turn and flip, whatever the use style; `OtherPicture` / `ShowsOther`
  swap the sprite for a moment (the wrench's empty jaws after the blow).
- **Measure a weapon by using it** (`tools/server-test/Batch83.cs.txt`, `OwnHands`): the stand-in holds the mouse down for 20 s beside its parent and its anchors, against one enemy without armor, one with 20 defense and three abreast. The formula missed that the Runecog
  Launcher's cog strikes again on its way home; its damage went from 47 to 40. Two runs differ by 5-10%: compare means.
- **A critter has 5 life**: `NPC.CanBeChasedBy` lets minions and seeking shots hunt anything with more. Its weight goes by `info.PlayerInTown`. It moves by synced `ai[]` on every side, and only the server decides.
- **A held picture asked for by a path is asked for once, at load**: `path + "_Glow"` in a draw call is a string a frame (D1).

### 3.51 The 0.84.0 batch: a tail with weight, a Hardmode form, a gun that reloads (2026-12-27)

- **Something that hangs from a player is simulated and painted, not posed** (`NagaTail`): a chain of joints stepped once a tick on clients (`PostUpdate`), then drawn as pixel art from where they are, at 1x on the sprite's own 2 px grid, into a small texture of that player's
  (`SetData`, only when it moved). No sprite is turned, nothing is allocated. Reusable for a cape, a scarf, a chain.
  - The root is where the wearer is **drawn**: position + `gfxOffY`, the walk's lift, the side they look to. Without `gfxOffY` it sinks into every step they climb.
  - **Stability first**: clamp what a joint moves a tick, start again when anything isn't finite or is too far off. "It can't fold" is a least distance between a joint and the next but one, pushed apart evenly; turning the outer joint back instead made energy and blew up within seconds.
  - A muscle that eases in when they stand (`calm`) gives it a pose; while they move, weight, drag and a ripple do it. When they turn round it gets short for a moment (it points at us), or it bunches up.
  - It feels the ground once a tick (two tiles a joint): a floor or the side of a wall as a line for the rounds that follow.
- **Such code runs on the test server too** (no texture in it): record its pictures and the proof is what the game paints, pixel for pixel (`--only naga --record`).
- **An armor made of an enemy is that enemy's colours** (`nagascale`, not a nice green), and drafts stand beside the enemy. A round hood with a nose in the middle reads as an ape; the profile reads as a snake.
- **Immune to a debuff for a while**: `player.buffImmune[type] = true` in the buff's `Update`. Vanilla clears it just before the buffs each tick, and every `AddBuff` until the next one asks it. **Half the mana**: `ModPlayer.ModifyManaCost`, `mult *= 0.5f`.
- **An enemy in Hardmode**: vanilla's Expert strengthens every enemy whose base damage + defense + life / 4 is under 80 (100 after Plantera) by itself (decompiled `NPC.ScaleStats_ApplyExpertTweaks`): the Driller's 96 life become 210. Numbers of your own have to add up to more. (The
  Driller's Hardmode look in titanium and adamantite was taken back in 0.84.1, user: "i liked better the pre hardmode design"; only its loot goes by Hardmode. The drawing is in `art/underground/previous/`.)
- **Nothing is cut off**: a held weapon has cells of its own with room round it, its script refuses a picture that touches the edge (`whole` in `cog_gun.py`) and writes the numbers the layer reads (`CogGunLayer`). But **touching the edge isn't being cut**: most enemies' cells are fitted tightly to
  what is drawn. Before calling a sprite cut off, compare it with the script's own canvas (0.84.0 was wrong about the Driller).
- **The near arm goes over what is held** (vanilla's `ArmOverItem`): draw a proof with `armor_preview.compose(..., split=True)`, or a gun that hides its shooter looks fine.

### 3.52 The 0.85.0 batch: groups and weak spots, cogs that leap and bounce, a weapon whose head comes off (2026-12-28)

- **What an attack is made of** (`Core/Combat/Elements`): a set on the projectile (`CogpunkSets.ElectricShot`, `HolyShot`) or on the item for its own swing (`ElectricBlade`, `HolyBlade`), or the `HolyDamageClass`. `ElementalWeakness` multiplies `FinalDamage`, a holy-class hit's
  `SourceDamage` (it is nothing else); `ElementTooltip` writes the line. A strike made by hand asks `Elements.Factor(npc, element)`.
- **An immunity by group** goes into `Content/EnemyImmunities` (`PostSetupContent`, when every `SetStaticDefaults` has run). In `NPCID.Sets.SpecificDebuffImmunity` a plain `false` counts even against an enemy that is immune to every debuff.
- **Keep somebody else's shot and dress it up** (`CogheadArrow`): to change every arrow a bow fires and keep what each does, mark the arrow itself in a `GlobalProjectile` (`OnSpawn`, from the bow it came out of; one bit in `SendExtraAI`) and draw over it. No table of arrows, and other mods' work too.
  - What pierces shares vanilla's 10-tick immunity, so the second arrow of a burst goes through whom the first struck. Give such shots local immunity.
  - Once for each enemy it strikes: 200 bits in four `ulong`, nothing allocated.
- **A shot off a shot** (`LeapingRuneCog`) must be of a type that can't make another, has a most-alive count, and hits only whom it is meant for. The next enemy is another **body** (a worm's segments are one: `RuneCogs.NearestOther`), and a Target Dummy can't be chased but can be fallen back on.
- **Off an enemy as off a wall** (`BouncingCog`): turn the velocity across the side it crossed last (depth along its way / speed, the smaller one), one enemy a tick, and send it (the hit is the owner's). Pierce others add: start with `penetrate = 1`, read what it became on the first tick, then switch it off.
- **Only the shooter** can take something back when the check runs under `Projectile.owner == Main.myPlayer` against that player's box. The others are only told that it is gone, so their effect goes by where it went.
- **A weapon whose head comes off** (`Cogwrench`): the item's picture is the whole; in the hand `IHeldGlow.OtherPicture` is the haft and a layer puts the head's own drawn pictures **into** the draw cache right before the haft's entry, at the head's place on the sprite turned as vanilla turned it. It can spin,
  leave and burn in again without ever being turned. `SlamShape` with start and end a few px apart is a wheel (`Round`).
- **On the ground or in the air**: `SlamSwing.StrikesGround` looks under the head's lower edge; the old probe sat too high for a round one.
- **Curves at this size** (`make_cogwrench_art.py`): hooks and bent spokes drawn as a line of points with a thickness, the lit side known from which side of the line a pixel is. Rings and polar formulas alone gave twigs. Somebody else's picture gives pose, proportions and colours; the metal came from the mod's own
  palette (Horacio's steel).
- **Measuring**: give each kind of weapon the ground it is for. A cog that bounces does 100 a second in the open and 250 in a cave; a whip is nothing without summons out (`--only spells` calls four spiders). A server never puts a vanilla sword in the hand (`Player.itemLocation` stays at the world's
  corner): place it by hand or it hits nobody.
- **Mean of the anchors**: adamantite and titanium make no magic weapon and no whip; take the weapons of their time.

### 3.53 The 0.86.0 batch: fire (2026-12-28)

- **Damage over time by group** (`Core/Combat/Burns`): `GlobalNPC.UpdateLifeRegen` runs right after vanilla has taken its burns off (decompiled `NPC.UpdateNPC_BuffApplyDOTs`), so a share more is that share of vanilla's own numbers, read from the enemy's flags. A fifth of 8 is no whole
  number: carry the rest over to the next tick, or On Fire! would do 12% or 25% more. Frostburn isn't fire; oil belongs to the burn it feeds; Daybreak counts its javelins.
- **What the player puts on an enemy** goes through `NPC.AddBuff` on their own side first (`Content/Research/Pyromania`): the server passes it on `quiet`. In a single player's game the same door also takes lava (`npc.lavaWet`), traps and town folk's shots
  (`PoisonImmunityHooks.StruckByOthers`), which are the server's when others are about: leave them out, or the two differ.
- **"On the server" in such a hook is `Main.myPlayer` 255**, not `Main.netMode`: the test bed plays the owner's side on a server.
- **A new node** is appended at the end of `ResearchNodes.PostSetupContent` (its index is a sync bit), with an icon no other node has, its text in both languages, a row in `docs/balance/research.csv`.

### 3.54 The 0.87.0 batch: a step of the game, a boss that plays with screens, hands and places (2026-12-28)

- **A step of the game** (`Content/Bosses/LethalLearningMechanism/MechProgression`): find every door vanilla hangs on the old condition first (`grep downedMechBoss3` in the decompiled game: the bulb that grows, the bulb that is set, the words, the Guide, `Conditions.DownedAllMechBosses`), then ask
  `MechProgression.Open` at each. A world that is past the door already stays past it. Recipes: one loop in `PostAddRecipes` over all of them, by what they ask for, so that other mods' are in.
- **Calling a boss that flies**: `NPC.SpawnOnPlayer` looks for free ground at the screen's edge and now and then finds none (nothing comes, the item is gone). `SafeSpawn.TryNewNPC` with `critical`, and he takes his place in `OnSpawn`.
- **Turning the world's picture** (`MindScreen`, `art/effects/MindGlitch.fx`). Not by the view's matrix: `Main.DoDraw` picks the rasterizer by `gravDir` after `ModifyTransformMatrix`, so a mirrored matrix culls every sprite. A scene filter lays the finished picture upside down: one pass, nothing about how
  the world is drawn changes. Filters run with Color and White lighting only, so whatever must follow the picture asks whether the pass really ran this frame.
  - The cursor: `PlayerInput.SetZoom_MouseInWorld` is where the mouse becomes a place in the world; mirror `Main.mouseY` there and menus stay as they are.
  - What the interface draws over the world mirrors itself for a player with `gravDir == -1`. Say so from `FilterManager.EndCapture` to the end of `Main.DrawInterface`, take it back in a `finally`, at the frame's end and before the next update.
- **Black over everything**: `Main.OnPostDraw` runs after the interface, the map and the cursor. Give it a limit in seconds of the clock, not ticks: a paused game doesn't count any.
- **Moving a player's items** (`HandShuffle`): exchange the very same objects, never make or copy one; only the hotbar and the bag; only while nothing has a hand on them (`Idle`: no use, no channel, no stand-in of the Combinator, not the cursor's item); make every slot one that vanilla sends (it compares type,
  stack, prefix and `NetStateVersion`); and the button must be let go before the new item is used.
- **What each client does to its own player** needs no packet: a synced number that counts the casts, and the player remembers the last one it obeyed.
- **Players who change places**: the server moves them as vanilla's teleporters do (`RemoteClient.CheckSection`, `Player.Teleport`, message 65), looks at both places first and moves both or neither; a mount is taller than who stood there.
- **A face without frames** (`MindEye`): the lids are two small pictures drawn a column at a time down to an edge that is worked out from a few numbers, each number on a spring; so every look between two moods exists, a pixel at a time. A colour spreads by strips; a sign is swapped behind a blink.
- **Cables without a rope** (`MindWires`): fourteen points follow a curve, the near ones closely, the far ones late. A piece of cable in 32 drawn directions is laid along them. What strikes is drawn through the point where its hit line begins, or it hurts where nothing is seen. A copy of him that goes the
  other way mirrors only what trails (`calm`).
- **One projectile an attack** (`TypedSentence`, `SynapseNet`, `WireGate`): letters, lines and gates are worked out from a seed and the clock, on every side alike.
- **His drawing on a server without a screen** (`MindCanvas` in `tools/server-test/Mind.cs.txt`): catch `SpriteBatch.Draw` with `MonoModHooks` and run the real `PreDraw`: it counts the sprites, finds numbers that are none, and recorded, `tools/fx-bench` (`replay`) lays them down again: the D5 GIFs are the
  mod's own drawing. A look that throws inside the update freezes the fight, so tick it apart from it.
- **Art**: `_Glow` is a mask of the palette's own greys, tinted by the code; the bestiary's picture (`CustomTexturePath`) is all of him in one, shown at `Scale` 0.5: a px of art a px of the page, sharp where 0.4 or 0.7 isn't. New ramp in the palette: **Cortex** (8 steps, his folds).

### 3.55 The 0.88.0 batch: a boss that never repeats himself, two of him, electricity (2026-12-29)

- **No pattern** (`LethalLearningMechanism.Choices`): a list or a bag is learnt. Weigh every attack anew each time: 0 for the last one, a third for the one before, more the longer it has not been seen, what suits the moment; and never what the second boss is doing. Measure it: 60,000 picks, how often two
  take turns, and the bits of doubt left when the last two are known (2 bits of 2.6 here).
- **Things that happen beside an attack** (his idle tricks) get a state, a timer and a counter of their own, synced beside `ai[]`; the attack doesn't know of them. What a side does once a trick compares the counter: a late packet turns a client's clock back a tick or two, and a swap done twice is no swap.
- **A second boss that is the first** (`LethalLearningMechanismCopy : LethalLearningMechanism`): members the base reads on another instance are `internal`, not `protected`; override `Load`, `Unload`, `DisplayName`, `BossHeadTexture` (the same path gives the same slot), the loot, `OnKill` and `SetBestiary`;
  `boss = false`, `BossBar = NeverValid`; join `Miniboss` (no stun, no petrifying) and `NeverElite`, and `ResearchWorld.CanonicalBoss` must answer 0. `Sighting<T>` finds a subclass, too: ask `IsCopy`. What would tell them apart: the life bar (`DrawHealthBar`), the name and life under the cursor
  (`ModifyHoverBoundingBox`), the map.
- **A correction must know an intention**: "they have gone past him, so he takes the side he is on" also undid every change of side he meant himself (in 0.87.0 already), and the duplicate's way to the free side. It counts only once he has been on that side (`arrived`). And of two that must not hang in one place only
  one gives way (`KeepApart`: the duplicate), or the boss is pushed off whoever fights him hand to hand. The trace of a scene shows such things: print who is where, and whom each is after.
- **Grabbing with a claw that flies**: the hit player's own client sees it, asks the server and keeps its player there meanwhile; the server says whom he has (`TryHold`), and every side puts them where the synced state says. The grab waits a few ticks after the strike, or a slow answer comes too late.
- **Knockback drags**: a hostile projectile that crosses a player slowly pushes them along (4.5 px a tick by default). `ModifyHitPlayer`: `modifiers.Knockback *= 0f`, and a flag that lets it strike each player once (`WireGate.struck`, on each client for its own player).
- **Compare blows by what lands** (Expert, before armor), not by their numbers: a shot lands at twice what is written (D3 rule 7), a touch and a grab as written. The first draft's grab, "1.5 times the beam" by the numbers, was less than the beam. `mind`'s part `through` measures a gate; vanilla gives a new shot
  its `ai` only when its owner is `Main.myPlayer`, so a test that makes one for 255 sets `ai[0]` itself.
- **Openings must be in the air**: look at the tiles where players will meet a gate (`Open`); from a player on the ground half of the random ones were in it.
- **Lines of light in any direction** (`LightningFx`, `art/effects/MindArc.fx`, `MindBeam.fx`): the quad stays straight and holds the line; the shader works out along and across for each 2 px square of the screen, so the pixels never turn. Lightning: straight bits between hashed points, new ones twenty times
  a second, each strand at its own moment. Many bolts in one `Begin(Immediate)`: set the parameters before each `Draw`. Fall back to plain lines: what hurts must be seen.
- **Shaders in the proofs**: draw every box through one function that can write it down instead (`LightningFx.Tape`); `tools/fx-bench` (`Q`) lays it in its place among the sprites.
- **Electricity** (`Content/Electric/Shocked`, `Core/Combat/ElectricCharge`): two debuffs for two stacks, so vanilla syncs them; a third one takes them off on every side and keeps new ones away. `BuffID.Sets.IsATagBuff` lets a mark onto enemies that vanilla makes immune to every debuff. `Player.Hurt` tells what
  struck (`PlayerDeathReason`: projectile type, NPC, item): `Elements.OfHurt`. The mod already has a stun for enemies (`StunnedNPC.TryStun`): look before writing a second one.

### 3.56 The 0.89.0 batch: probes, two at once but fair, the artifact slot (2026-12-29)

- **Is there still a way out?** (`Core/Combat/WayOut`): the air round a player as 64 x 48 cells of a tile, a bit a cell; every step what can be reached grows by a cell and what is solid or covered then is taken away. Each shot says where it will hurt over the next ticks (`IMindShot.Foresee`), the boss what he has
  announced (`Foresee`), and whoever is about to throw something adds it and asks (`MindFair.Allows`). No: wait a few ticks and ask again (a synced `wait` that is taken off the attack's clock, so nobody sees a jump); still no: drop it. Hundredths of a millisecond, on the stack.
- **Rules before numbers.** Keeping the two from doing the same was not enough, and letting one fill the screen while the other aims only made the aimed attack, the hardest one, come more often: no fairer at all. What helped was all three together: turns at filling the screen, more warning while both are at work (`ease`, settled as an
  attack begins and synced), and the question above.
- **Measure fairness with somebody who plays fair** (`Fair.cs.txt`): normal speed, a fifth of a second to react, only what is announced, a plan for the next second. A player who knows the future always gets away and proves nothing. Then look at what hits them, by kind of shot: four times it was the stand-in's own fault (as tall across a
  level beam as beside it; a fast bolt looked at every third tick; a claw taken for its tip; the line forgotten as the shot came). Run the old build in the same test, or the numbers mean nothing.
- **Work a dash out on paper first**: who stands still has to walk half the dasher's width plus half their own, across his line (his brain, 216 x 196: 118 px on a level line, 168 on a slanting one), at 6.7 px a tick (Lightning Boots), an eighth of a second late: 26 to 33 ticks from the lock until he is there. Where two of him
  hunt he gives 40 to 45 (`RamLock` to `RamAim` 32 ticks, then his way there): careful stand-ins are hit by one dash in six, and the duplicate rarely has to hold one back (with 28 ticks: every other one). Alone he gives 21 to 25, and each of his dashes hits them: that takes a dash of one's own.
- **A second dasher comes after the first**, not with him (`RamLag`), along the same line where their players stand close (`ComesFrom`), or neither lane has an outside.
- **Vanilla scales nobody who does no contact damage**: `NPCID.Sets.NeedsExpertScaling[Type] = true`, or it has its Classic life in Expert (the probes had 200 for 400; the Mechromancer in 0.72.0).
- **Who isn't a boss is synced once in thirty ticks** (decompiled `NPC.UpdateNetworkCode`: 30 on `netSpam` each time, nothing above 90): an aimed line comes late to the others' screens. Keep `netSpam` at 60 at most, on the server, where an enemy's timing matters (the duplicate, the probes).
- **Hearts at Christmas are candy canes** (and candy apples at Halloween): a test that counts hearts counts them, too. And **a falling star does about 1,000** to any enemy it meets at night: one in three runs a probe was missing until the test cleared the stars away.
- **A modded accessory slot** (decompiled `ModAccessorySlotPlayer`, `AccessorySlotLoader`): what is in it is saved under the slot's `FullName` (never rename the class) and kept aside while the mod is away. `HasEquipmentLoadoutSupport => false`: one slot for all loadouts, so nothing is left behind in one; a conflict only puts it to rest. A shut slot
  still gives back what is in it. `IsEnabled` and `CanAcceptItem` know the player only as `Main.CurrentPlayer`: in a test, `using (new Main.CurrentPlayerOverride(p))`.
- **Whoever looks through all a player has** (the artifacts' audit, the mediumcore death) looks at `player.Loadouts` and the modded slots as well: `Core/Systems/StowedItems`. Until 0.89.0 the audit did not: a second artifact in a spare loadout or a modded slot was never seen.
- **Saving, tested for real** (`Slot.cs.txt`): `Player.InternalSavePlayerFile` and `Player.LoadPlayer` work on the test server; the player who comes back is another object, as after leaving a world.

### 3.57 The 0.89.1 batch: tentacles that don't fold, an eye that means it, notes for the players (2026-12-29)

- **A cable is one curve, from where it is fixed to its claw** (`MindWires.Bend`; user: "users pointed visual disruptive feeling on the tentacle stretch because the stretch from a weird breaking point"). It used to go by way of the place its claw had waited at, and folded there by 90 to 180 degrees. Now two things pull at it: one behind the claw, the way the claw points,
  and one by the collar, and the second only on the side from which the curve then turns to the claw. So it bends one way, and there is nowhere to fold.
  - Blend the curve, not its points: from one pose to the next the two pulls and the claw's direction go over (`pull`, `hand`, `aim`), and the points follow them. Between two smooth curves, points that each go their own way make a cusp.
  - A claw goes round his body, not through it (`Round`), and turns by way of straight on, never by way of backwards.
  - It strikes along the line from the collar to its target (`Drawn`): what hurts is where the tentacle is.
  - The stripes are counted from the claw, so cable comes out of the collar as it stretches; what is spare lies in waves, which go as it gets longer.
  - **One tentacle for each player, all eight at somebody alone** (user, 2026-12-29, 0.89.2: "one for each player instead of 2 so it does not seem like overkill. if singleplayer them all tentacles target the same"; `Volley`). An attack that could throw more at everybody isn't better for it: with others the single line is what can be read.
- **Measure what looks wrong** (`--only mind`, part `bends`): the sharpest turn along each tentacle, in degrees within 28 px of cable, over 24 directions and four distances (part `grab`: in the fight). While it strikes 6 to 11 as a rule in the fight, 62 at worst (0.89.0: 88 to 155, 180 at worst); at somebody who floats right beside him 25 to 51, 79 at worst (measured again in 0.90.0, over nine fights: a limit set from two or three random ones is a guess).
- **What is all there is to see has to be right to the tick.** In the dark there is only his eye. It took 16 ticks to change its colour, and hunting alone he starts 14 after he has fixed on somebody: for the first two ticks he hurt with white still in his eye. It could blink away just before he came, opened half red at a new place, and he turned up as near as
  56 px to somebody else. Now: four ticks to turn red, no blink of its own while he hunts (`MindEye.Hurry`), shut and white at a new place (`Leapt`), 270 px from anybody else (`PlaceBy`). Part `white` puts somebody in the middle of him for whole blackouts.
- **A glitch in a proof: ask first whether the game has it.** Lay out the raw pictures beside the GIF. The third eye in the 0.89.0 preview was the GIF writer's: Pillow drops what looks like the frame before, and a pixel that had turned black looked like the mark for "unchanged", which was black, too. Its mark has a colour of its own now (`update_0_87_0_sim.write`).
- **What Steam shows for an update** is `changelog.txt` in the mod's folder, read as the mod is published (decompiled `WorkshopHelper.PublishMod`, `WorkshopSocialModule.CalculateDescriptionAndChangeNotes`); `{ModVersion}` is filled in. It is left out of the .tmod (`buildIgnore`).

### 3.58 The 0.90.0 batch: a chain on a food, healing in one place, water, a window that bursts (2026-12-29)

- **The Eternal Fruit's chain** (`Content/Secrets/GrottoGarden/EternalFruitChain`): vanilla reads a food off the item (`buffType`, `buffTime`: Quick Buff's choice of the best meal, the tooltip, the buff itself), so the fruit writes there what it is to whoever carries it (`UpdateInventory`, and `CanUseItem`, which Quick Buff asks before it reads the time). Everything else a bite does is
  `EternalFruitPlayer.Eat`, on the eater's own client; the buffs (`EternalFlavour`, `FruitRush`) are the sync, and `ModifyBuffText` says what they are to their reader.
- **An item with a `buffType` whose `UseItem` answers null is used twice in one tick** (decompiled `Player.ItemCheck_Inner`: `UseItem`, then the buff, then `ApplyItemTime`, which calls `UseItem` again while no time is set). Pets and meals don't notice; the fruit healed twice and blew up twice. Answer `true`, and guard what must happen once by what it leaves behind (the cooldown).
- **An artifact's recharge debuff sets `Main.persistentBuff`**, too: death clears every other buff, and the Star of Honor's Shining Star takes every debuff that isn't persistent off its wearer at a kill.
- **A cost that takes "any ..." never takes an artifact** (`ResearchCrafting.IsFood`): the Eternal Fruit gives a fed state, so Seasoning's five foods could be four and the only fruit of the world.
- **How much healing reaches a player is one factor** (`Core/Combat/Healing.Scale`, every tick from a buff's `Update`): potions are scaled in `GetHealLife`, everything else as life gained since the last tick, on their own client. Two effects that each watch `statLife` take each other's corrections for healing; the Salamancer's radiation, which had this to itself, uses it as well.
  A cleanse that heals in the same breath lifts `HealBlock` first (`Cleanse.Debuffs` does).
- **What a kill gives its killer** is worked out where enemies die: `GlobalNPC.OnKill` on the server, `npc.lastInteraction` for whose it is (so burns, minions and explosions count), a packet to that one client for their life and buffs. More coins: `npc.value` there, right before vanilla rolls them.
- **Damage that scales with every class** (`EternalFruitChain.DamageOf`): the sum of each class's own `GetDamage`, not `GetTotalDamage`, which counts what a class inherits again for each. "Any class" (Usurper's bee) is the strongest one instead.
- **What the third shock adds** (30 here, half of its blow since 0.91.0): to an enemy a strike of its own (`Core/Combat/ExtraStrike`: no hooks run, so nothing can set off another; then `SendStrikeNPC`); to a player it is in the very blow (`FinalDamage`: one number, one message, and vanilla deals with a death).
- **Wet** (`Elements.Wet`): `npc.wet` without lava, honey and shimmer, or the Wet buff; what passes through walls never has `wet` set (decompiled `NPC.UpdateNPC_Inner`: no collision), so its tiles are asked. `HitElement.Fire` is for flame itself, `CogpunkSets.Burn` for what goes on burning after it: water takes a tenth from both.
- **An effect as wide as the screen has to let the fight through** (`art/effects/FlavourExplosion.fx`): the first draft was a solid slice of fruit and hid everything for half a second. Now panes of 60% between opaque leads, open for a tenth of a second, then shards that shrink and fly, the middle first.
  - Shards: a jittered grid, the nearest heart (3 x 3), then the pixel mapped back into the unbroken picture round that heart, so each piece carries its part of it. The grid is turned and leans, or its rows show.
  - **A sine hash is not the same number twice.** `frac(sin(x) * 43758)` magnifies the last bit, and two loops that add up the same whole numbers in another order got two hearts for one shard: holes. For anything looked up more than once use a hash without a sine (`Lot`).
  - An AlphaBlend pass puts out premultiplied colour: in a proof it goes on as `colour + behind * (1 - alpha)`, never through alpha a second time (it looked half as bright).

### 3.59 The 0.91.0 batch: water that wets, thin arcs, half a blow that is holy, 5% on the later bosses (2026-12-29)

- **Water weapons** (`CogpunkSets.WaterShot`, `Elements.Drench`): `BuffID.Wet` from the striking client, renewed at most once a second (vanilla sends every debuff given, new or not). Vanilla's drip is the look. The Wet effect is in `BuffID.Sets.IsATagBuff` now (`EnemyImmunities.SetStaticDefaults`, before anybody's `PostSetupContent` asks): it does nothing by itself, so who shrugs off every debuff
  still gets wet. What was hit gets it and so does the whole it is a part of (`ElectricCharge.Bearer`), so all of a worm counts.
- **Extra damage that comes with a blow** goes through `ExtraStrike.Deal` (the hammer's holy half, the third shock's half): no hooks, no defense, credited to the player, counted by the DPS Meter. Give it the part that was **struck**, not the head: the number then shows where the blow landed.
- **Half of a weapon in another kind of damage** (`Content/Dungeon/Weapons/PaladinsHammer`): `modifiers.SourceDamage *= 0.5f` on the hit, then a strike worth `hit.SourceDamage` after it. Both halves come from the same number, so every bonus reaches both, and `hit.Crit` says whether to double the second. Take the projectile out of the element's set, or its weakness counts twice.
- **An effect on bosses keeps to the outline** (`Content/Electric/ShockArcs`; user: "less invasive a bit more discrete ... looks better on big bosses (instead of full covered in electricity rays)"): arcs on an ellipse round the hitbox, never over the body; the same number on a slime and on a boss, only longer and further apart; a quarter of the time with one stack, half of it with two. What scales an
  effect with the area of its bearer covers a boss. Where they are follows from the tick and the NPC's number, so nothing is stored or synced, and `Crawl`/`Round` fill a `stackalloc` span. Sprites for five ways an outline can lie, and flips for the rest: nothing is turned at runtime. For a worm one part in six.
- **Vanilla scales nobody who does no contact damage**, bosses included (decompiled `NPC.ScaleStats`): the Cursed Conductor, Jadey and the Fungimancer have had their Classic life in Expert and Master since they were made. `--only blows`, part `bosses`, lists every enemy Expert doesn't raise; look at it after each new one. Since 0.92.0 `BossLifeGuard` sees to the bosses (3.60); an ordinary enemy without contact damage must still set it.
- **+5% on "all" bosses after Skeletron**: vanilla's in `VanillaBossScaling` (`LateBoost`; Deerclops comes after Skeletron here and on the wiki), the mod's in their own Expert numbers. A shot's number is written as the even one it lands on. Minions keep theirs, as vanilla's do; bodies that are an attack (the Rat King's wheel, the Salamancer's bubble, the Fungimancer's mushrooms) don't.
- **Artifacts measured at every step** (`tools/server-test --only anchors`, `docs/balance/artifacts.csv`): the stand-in holds the mouse down with real items for 15 s. What it takes to measure one: one copy of the artifact kept for all of its steps (the audit takes a second one away), the target at half life (the Breaker Blade hits a fresh one 2.5 times as hard) and a boss (or jade and
  stuns count), four slots for a summon. Paper and practice differ most late in the game: a Terra Blade is 295 by the formula and 604 measured, an Influx Waver 312 and 1,289.

### 3.60 The 0.92.0 batch: full lives, arms on a back, a dragon, a slam worth its name, the Amber Hammer's chain (2026-12-29)

- **Bosses without contact damage look after themselves** (`Core/Systems/BossLifeGuard`; user: "make a security check for bosses that dont deal inate contact damage so they dont suffer from this issue (they should still not deal contact damage but have their full expert health)"): every `BossNPC` goes into `NPCID.Sets.NeedsExpertScaling` as it is loaded, and then each NPC of the mod is made
  once in Classic and once in Expert, and a boss whose life doesn't grow goes in as well, with a line in the log. An ordinary enemy without contact damage still sets it itself; `--only blows`, part `bosses`, lists who isn't raised.
- **A boss's tentacle on a player** (`LethalLearningMechanism/Reassemblers`): the same generator with another radius (`mind_cables`' constants set from outside), so it is the same thing, a size smaller. The arms are lines of points that follow a curve, near ones closely and far ones late, moved along with 62% of their wearer's speed so that they trail but never fly off. They are laid into
  `DrawDataCache` before `BackAcc` as unturned pieces (dyed with the slot, thinned with whoever turns invisible). A claw that strikes is a projectile which reckons its way each tick from where that arm rests and where the enemy is now: nothing to sync but whom it is after, and it doesn't miss. The mining tile is the one thing only its owner knows: a packet when it changes.
- **Reach** for placing and mining is `Player.tileRangeX/Y`, static, the local player's, set anew each tick: add to it in `UpdateAccessory` behind `whoAmI == Main.myPlayer`.
- **"Every class's bonus"**: `StatModifier.CombineWith` over `player.GetDamage(kind)` of all classes (each class's own, without what it inherits), then `ApplyTo`; the projectile is Generic and gets the finished number.
- **A long body of pieces has no joints** if the pieces are never outlined at their ends and everything on them (scales, plates, fins) repeats every spacing (`art/research/make_jade_loong_art.py`, after vanilla's wyvern). A piece drawn turned: paint it once at 8x lying down, sample it at each heading, the commonest colour takes the pixel; heading left it is mirrored across its own length, so its
  back stays up. A wave at drawing time (`JadeSpirit.DrawLoong`) makes it swim without touching what bites.
- **Paws on the ground**: the picture looked right and the far two were still 2 px over the grass, by a check that measured them. (The Behemoth is another since 0.93.0, 3.61.)
- **The slam** (`SlamSwing`, `SlamTrailLayer`, `SlamArt`, `art/effects/make_slam_swing_art.py`): a weapon names a `SlamLook` (crescent, colour, how far the ground jumps). The way down takes five ticks, so the crescent's tail follows 13% of a use behind and shrinks onto the blow after it: that is what makes it visible at all. The ground that jumps is the real one, a second picture of each tile, and so
  are the bits that fly (a few px of that tile's own sheet). A shape has `Lands`: how far under its line the drawn head reaches, where that is more than it hits.
- **Vanilla lets a swing hurt one enemy per third of its length** (decompiled `Player.ApplyAttackCooldown`: `attackCD`), and a slam is down for less than that: only the first enemy under it was ever hit. `player.attackCD = 0` in `UseStyle` lets it strike one of them a tick (each keeps their own immunity); all of them in one blow: 3.61.
- **A throw starts where there is room**: at the head's place it can be in the floor (it bounced back at once) or already past whoever stands close. `SolidCollision` and `CanHitLine` first, else from the thrower's middle.
- **Things that come up along the ground** (`AmberHammerChain.Spikes`): walk every column between two of them with `SlamWave.Surface`, or a wall one tile thick is stepped over. Several of one kind on one enemy: `usesIDStaticNPCImmunity`, so a big boss isn't struck by all ten.
- **Measuring a chain** (`--only batch93`, part `amber`): without luck (no damage spread, no criticals, 8% counted in afterwards) 11 seconds are enough and two builds can be compared; with luck the same weapon came out 20% apart. Measure the best rhythm, not only the plain one: Full Circle's throw, catch and slam is worth a third more than holding the button.

### 3.61 The 0.93.0 batch: the hammer's own chain, a construct of loose stones, claws with weight, a curse one can see (2026-12-29)

- **A slam strikes everybody under it in one blow** (user: "Make so the other slam weapons also hit every enemy on the hit zone otherwise the weapon ins unusable unless on bosses"): `SlamHitsEverybody` leaves vanilla's `Player.ApplyAttackCooldown` out while an `ISlamWeapon` slams (it is asked at the end of each hit, inside the loop over the enemies, so clearing `attackCD` before the
  loop only ever let one more through a tick). A new slam weapon has it by being one.
- **A creature of loose stones** (`JadeBehemothRig`, `art/research/make_jade_behemoth_art.py`; user: "it seems too stiff, and two of his feet still arent touching the ground propperly i believe its a perspective problem"). A sheet of poses can't stand on ground it has not seen. Instead: every stone a picture, whatever turns drawn once for each of 32 angles; the feet are places in the world, found on
  the tiles under them, that move only by a step; a leg is two stones between hip and foot (two-bone, the law of cosines); the body hangs over them on a spring, and moods (rest, brace, fire, cool) only move what the spring pulls to. All four soles on one line: seen from the side, a far foot drawn higher is a foot in the air. Clients only: what hurts (`JadeSpirit.Core`) is reckoned without it, and
  falls back to the body's middle when the lens is in a wall, since its head reaches 47 px past its hitbox.
  Lay it into a `List<DrawData>` rather than drawing it, and the test server can write down what it lays (`--record`), which is the preview.
  **Test what is laid, not what is reckoned**: 1488 of 1488 feet stood by their own numbers while a far one was drawn 2 to 4 px in the air, the leg being too short whenever the beam threw the body back. A body gives way to its planted feet (`Hold`), never the other way round; a foot finds `Room` for its toes before a step; and the test now measures the soles in the list.
- **Arms with weight** (`ReassemblerArms`; user: "like naga armor tail but not so flacid/cloth like, just a bit less stiff"): a spring to each point's place on the curve, stiff at the root and soft at the end, and a share of its speed kept; no gravity, no links. The lag is `speed x (1 - keeps) / (keeps x pull)`: 0.036 and 0.885 at the claw trail 3.6 px for each px a tick. Clamp it, for dashes.
- **Reach as vanilla counts it**: `Player.tileRangeX/Y + blockRange` tiles from the body's edges (`ReassemblersPlayer.Around`); only their owner's client knows it, so what depends on it elsewhere travels with the projectile (`ai[2]`).
- **Looks of any enemy or player made over by a shader** (`JadeStone.fx`, `JadeStoneArt`): an enemy between `End`/`Begin` with the effect in a `GlobalNPC`'s `PreDraw` and back in `PostDraw`; belong to every NPC, close what an exception left open before the next one and after the last (`On_Main.DrawNPCs`, `DrawCachedNPCs` in try/finally), cap the batches a frame, and let a body in parts share one.
  A player's pieces take it as a dye does: `GameShaders.Armor.BindShader` under a number no item has, and `shader` set on every `DrawData` in the last layer. The shader finds the picture's size from `ddx`/`ddy` of its coordinates (the sprite's px whatever sheet, scale or zoom), so patterns lie on the 2 px grid without being told anything. An enemy that draws itself from sheets of its own has no
  frame to climb: the stone takes it patch by patch.
- **Thrown and to be caught** (`AmberHammerAmber.Loose`; user: "a little homming so its easier to catch it back but not baby easy"): aim the arc 5.5 to 8 tiles short of the thrower (from close by, as far behind them) and bend it back by a third of that. `--only batch93`, part `skull`: whoever stands still misses it at every distance, whoever walks to it has it.
- **On the server a player's buffs never run out** (vanilla counts them down on their owner's client only): a test must do it itself, and `velocity.Y == 0` in `PreUpdateMovement` is never true on the ground (gravity is in it by then): ask in `PostUpdate`.
- **A chain whose numbers are the user's** still has some that are mine (here the spikes' and the shatter's): measure first with theirs, then set mine so that every step stands over its stage's weapon and under the +80%, and say so. Early on the same extra is a tenth of the damage and at the end half of it, so it grows with the chain, by a table.

### 3.62 The 0.94.0 batch: the Orbullom's chain, a gate moved, stones in their old colours (2026-12-29)

- **Before choosing an artifact's anchor, read what the artifact already does** (`docs/balance/armor.csv`). An artifact head piece completes whatever set of its class it is worn with (`ArtifactArmorSets`), so its wearer gives up no set bonus: it is held against the best head piece alone (a mage's: 9% before Hardmode, 25% from Adamantite on; the Nebula Helmet's 14% is less). The Orbullom's last steps were
  nearly raised by half to make up for a leaf crystal and Nebula boosters its wearer keeps. What a piece of armor adds is measured as damage a second with it on the head and with nothing (`tools/server-test --only batch94`, part `worth`), and the +80% (D3 rule 11) is counted on that share: 25% becomes 45% at the most, every extra caught and every skill used whenever it can be.
- **A chain grows out of the artifact's own rule.** The orb's is "every fifth magic attack gives its mana back"; every node hung on that attack, so it needed no new counter and no new habit, and the user's own chain (0.95.0, §3.63) kept it so. A fork gives two uses, not two amounts of damage.
- **What is called to strike beside a weapon must not ask vanilla's shared immunity.** Every projectile's hit asks `npc.immune[owner]` (decompiled `Projectile.Damage`), those with a local or a static immunity of their own too; any piercing hit sets it to 10 ticks. A strike whose window is shorter goes by without a hit: the comet did nothing at all beside an Unholy Trident and all it should beside a Laser
  Rifle. `CanHitNPC` returning `true` for whom `CanBeChasedBy` holds strikes all the same, as often as its own cooldown lets it. The other way round, a hit with an own cooldown sets `immune[owner]` back to 0 and gives whatever still sits in the enemy another hit: note it in `ModifyHitNPC`, put it back in `OnHitNPC` (it runs after). `OrbCall` does both. **Test with a piercing weapon in hand as well.**
- **Count shots by `GlobalProjectile.OnSpawn`**, never by `Projectile.identity`: it is the slot's number and comes again (16 stars counted of 48).
- **A player who is a projectile for half a second** (Skyfall, which 0.95.0 took out again): velocity in `PreUpdateMovement` (so tiles stop them as they stop anybody), controls off in `SetControls`, `ImmuneTo` and `CanBeHitBy...`, hooks and mount off first; it ends by time or when less than 0.6 of the step was made. The others get one packet (which way, how many ticks) and replay it, and a second where it
  ended. A `PlayerDrawLayer` of its own, and `HideDrawLayers` hides every other.
- **Moving a gate moves all that hangs on it.** One question (`FundamentalRuinsWards.Opened`, `MechProgression.AllFour`) is asked by the wards, the stone, the sigil's boss, the spawns and the quest; with it go the enemies' anchors, the boss's, the armor made of their drops, the boss's own drop, Boss Checklist's order, the sheets' `tier`, the players' note, and what happens in a world that was already past the
  old gate (say it in the report).
- **"The colours of the previous model"**: open the old sheet and take its ramps, don't guess them. The generator of each design is kept in `previous/`, so what they liked can be put back piece by piece: here the old jadestone, brass and fel green and the crystals, on the new body with its feet and springs.
- **A tail is a chain of angles**: each ring follows the one before it late, by its own speed (stiff at the root, loose at the end), with a share of the body's turn and of the shot that throws it back; its pictures drawn for enough angles that a step between two of them is under 10 degrees, each ring's mouth wider than the end that sits in it, so no gap ever shows. A mace, a tuft or a blade at the end gives it weight.
- **What a row of small hits does must not hang on how wide the enemy is**: a slam's spikes struck a wide boss once more than a zombie. Cap the hits one enemy takes from one swing (`AmberHammerPlayer.SpikesMayStrike`), then tune; and time whole rounds of an attack pattern, or a cut slam makes 7% of difference.

### 3.63 The 0.95.0 batch: the Orbullom's chain is the user's, a hole that draws in every shot (2026-12-30)

- **The user's numbers are the user's, also against a rule of theirs.** The chain they gave (25% a star, 10% to float, 20%, 5% a mark, 6 s and 3 s) goes past the +80% of D3 rule 11 from its third or fourth step on, whatever the rest is. Build it as given, choose what they left open (how long a debuff lasts, how far a hole reaches) on the low side, measure every step with a weapon of its stage, and say in the report how far
  over it is and which of their numbers makes it so. Don't bend theirs, and don't hide it. (The user then chose the rule: §3.64.)
- **Ask whether a loop has an end.** "Picking up a star adds 3 seconds", when every attack in that state drops 0.4 stars: at three and a half attacks a second it feeds itself for ever. Work out what one second of it brings back; over 1, it needs an end (here 15 s in all, and what comes after stacks as before). Say that the end is yours.
- **A debuff's damage is a flat number a second**, and a fast source keeps the common ones on a boss all the time: three seconds each did a quarter of a mage's damage after the mechanical bosses and a tenth at the end of the game. Set durations by measuring at the stage where the node is bought. Celled does nothing without Stardust Cells stuck in the enemy (decompiled `NPC.UpdateNPC_BuffApplyDOTs`): `StarCells` is our own.
- **What is loose in the air** (`Core/Combat/LooseShots`): one rule for whatever drags shots off, a player's or an enemy's: moved by its own velocity, not held, no minion, hook, whip, spear or yoyo, nothing lodged in somebody, no wave or beam (`ShouldUpdatePosition`, `CogpunkSets.SuctionProof`). Vanilla's bombs carry `damage = 0` until they go off (`Projectile.AI_016`), so "damage over 0" misses them: ask for the bombs.
- **Dragging everybody's shots in co-op** (`OrbHole`): every side draws its own copies in, alike, from the same place and clock; a player's shot is taken out of the world by its owner (message 29) and dropped by everybody else without a word, an enemy's by the server through `SkillCut`. Move the position a little as well as the velocity, or whatever steers itself never comes.
- **A screen filter that bends the picture round something** (`OrbLens`, after `BezorroHaze`): it runs on the finished picture, the thing itself included, so leave the thing's own body alone (a radius inside of which nothing moves) and sample further out just outside of it: the world is drawn in. The other way round, as real light goes round a mass, twists the thing into a crescent. Preview it with the shader bench on finished
  frames (`tools/sim/update_0_95_0_sim.py`, `lens`), damage numbers over it.
- **State that everybody must see, from what is synced anyway**: the globe's sky is worked out on every side from the hole that is out, the buff that says a sun is up and the revelation's buff (vanilla sends which buffs a player has), not from a packet.
- **Marks for one attacker only need no netcode**: the attacker's client works out both the stars that lay them and the hit that takes them. A `GlobalNPC` field that means "my own player's" on each client.
- **In the tests**: `cast?.Invoke(++done)` counts nothing when `cast` is null; natural spawns walk into a measurement and take shots; a slot in `Main.projectile` is another shot a tick later, so compare its type, too.

### 3.64 The 0.96.0 batch: the 80% holds, weapons made of weapons, a biome chest, a charge of one's own (2026-12-30)

- **The +80% is a limit** (user: "nerf it a bit so it does not pass the 80% limit", of a chain whose numbers were their own). What has to stay under it is the worst case, not the average: every floating star caught, every skill used when it can be, at the stage where the step is furthest over its anchor. Cut in this order: what the user never set (how long a debuff lasts, a rest between two floating stars), then a ceiling over what they did set
  (a volley shares half of the attack: one star still does the 25% they gave). The node's text says the ceiling. Halving the 25% itself would have left the last node hardly better than the game's own.
- **Near a limit, measure for longer.** Three minutes at a boss gave the same step +46% once and +79% the next time: Nebula Blaze throws a triple shot one time in five, and debuffs are drawn by lot. `COGTEST_SPAN=3` (`--only batch95`, `worth`) plays three times as long. Leave several points between the measured worst case and the limit.
- **A weapon made of weapons keeps something of each, and what is new comes from the new material**: the whip has the tar, the curse and the spikes, and the souls of insight make it learn; the lance has the bite, the sting and twice the reach. Vanilla's anchor of the same stage still rules the numbers: the first ones, added up from the parents', were 46 to 126% over it.
- **What a family of weapons needs from its base is asked of the base**: `ChargedLanceProjectile` got `RestReach`, `LungeTiles` and `TipDistance` for the Lockjaw. (The Firesaw's `SawShape`, made for a second saw, went with it in 0.97.0: the user didn't like it.)
- **Look at a held weapon beside whoever holds it before its reach is measured** (user, 0.97.0, of the Lockjaw: "right now is covers much of the player"). A greatsword of ours is about 1.7 times its wearer, a gun at most 1.4, a lance's grip and guard about 18 px of art long and its butt no more than 12 px behind the middle of the body.
- **A whip that parts** (`ChimeraWhipLash`): one braid to the fork, then three tails, each striking where it is drawn, none further than the braid itself would get. A whip runs two updates a tick: anything that counts its `ai[0]` counts double.
- **A biome chest is vanilla's rules four times over** (`JunkyardChestTile`, `JunkyardKey`): locked while its style says so, the key refused until `NPC.downedPlantBoss`, the key's `ItemID.Sets.UsesCursedByPlanteraTooltip`, 1 in 2,500 from any enemy worth something in Hardmode (`ModifyGlobalLoot`, one rule for everybody). What an older world lacks is placed once, as it is loaded, by whoever runs the world, under a world flag; a place under a liquid has things growing on it
  (seaweed on the tar pool's floor): list what may be cleared, and give up when anything else stands there.
- **A charge the player makes** (`RhinoSkillPlayer`, the ram since 0.97.0): the wearer's own client sets the velocity in `PreUpdateMovement` and tells the others, who only show it; a wall ends it when it has moved less than a third of its speed for two ticks. `CanBeHitByNPC` keeps bodies off.
- **What follows the wearer starts far enough apart**: the herd's beetles, 74 px from one another, ran as one long heap; at 104 each is a beetle.
- **In the tests**: an artifact on the stand-in has to be the same `Item` all along (a second one is a copy and is taken away); a right click does nothing while a use still runs, so let go of the left one before it; somebody without a jump doesn't catch what floats 100 px over them.

### 3.65 The 0.97.0 batch: whips with weight, attacks that go back, a lance its wearer can be seen behind (2026-12-30)

- **All of our whips are `LashProjectile`s** (user: "improve our mod whips animations so they look cooler (like the "Fancy Whips" mod whip animations)"; studied from that mod's own preview, no code or art of it used). A whip gives its `Range`, `Sheen`, `GripLong`, `TipLong` and what its hits do; the rest is one engine: `LashMotion` (one ring over the head that rolls out along the rope, a crack at 60% of the time, a snap back; the
  shape is a formula of the moment, so phantom frames and the tip's trail are just earlier moments), `Hooks/WhipHooks` (answers vanilla's `FillWhipControlPoints`, so hits, cut grass, flasks and drawing share one shape), `LashRibbon` (the sheet laid along it as a strip counted **from the tip**: it comes out of the hand and never stretches). No beads on a cord (user: "so everything dont just look like a buch of conected balls").
  Sheets: `art/whips/make_lashes_art.py`. A new whip needs a strip there, a subclass, and a row in the test's `Lashes`. The reach stays vanilla's to 1%.
- **Spikes a whip leaves** (`WhipNeedle`): `StickingNeedle.Plant` puts a needle straight into somebody by the Cak-ti's rules. Seven of one owner's burst.
- **What a hook sees is not what the hit leaves behind.** `OnHitByNPC` and `OnHitByProjectile` run inside `PlayerLoader.OnHurt`, *before* `Player.Hurt` sets `immuneTime` and `hurtCooldowns`; whoever wants to shorten them does it in `PostHurt` (decompiled `Player.Hurt(HurtInfo, bool)`). A bounce and a parry protect for `Deflect.Immunity`: 30 ticks against a hit's 40 (user: "bounces should give less imunity frames than getting hit. Parry aswell").
- **A throw goes with the strike or it is the server's.** A velocity a client gives an enemy is gone with the next sync; `ExtraStrike.Deal(knockback:)` sends it in the hit. A strike worth less than a fifteenth of the enemy's life *sets* its velocity instead of adding to it, so a small second strike undoes a big throw. The ram's own lift (`HornGore`) is done by the server's copy of the projectile.
- **The game's shield dashes don't parry any more** (`Core/Combat/ShieldDash`; user: "remove the dash parry tech of base terraria shield dashes on our mod"): the 4 ticks of immunity and `eocHit` are taken back between `DashMovement` and `Update_NPCCollision`, and whoever the shield rammed is met by vanilla's own contact check, for the shield strikes from a little further than a body touches.
- **Beams don't bounce** (`Core/Combat/BeamShot`): vanilla's by `aiStyle`, ours by `ShouldUpdatePosition() == false`. A new continuous beam of ours has to answer false there.
- **Phantom frames of something held**: note the pose before it moves on (`LockjawProjectile.was`), draw the notes with an alpha-0 colour under the thing itself, from the hand as it is *now*, and skip any that hardly differ from the present one, or a weapon held out burns white.
- **An armor piece keeps one look at every step of its chain** (user, 2026-12-30, 0.98.0: "Keep the previous design and make it so it does not change independent on what bifurcation the player chooses"): the forms of 0.97.0 (`RhinoLooks`) are gone. A new look for a researched step only if the user asks for one.
- **In the tests**: `WearerHere.Whole` plays the stand-in's *whole* tick as its owner's (its falls, its dash, who touches it), with its immunity kept between ticks, for the driver takes it away. A slot's `identity` is used again: count lashes by the clock that starts over, and tell a shot that is gone by its type. NPC slots are taken by whatever spawns: put the next dummy in after the wait, not before.
- **A preview that redraws a formula is held against the recording**: the sim's `lay` is `LashMotion` in Python, and it stops if it is ever more than a pixel off a recorded whip.

### 3.66 The 0.98.0 batch: a building in hell, a seal, a logo, what the others see (2026-12-30)

- **A building nobody can break into** is made of `Core/Templates/StructureTiles` (`StructureBlock`, `StructureCatwalk`, `StructureThing`, all `GuardedTile`s): the building's system says where they are guarded, anywhere else they are tiles like any other. `CanKillTile` alone is not enough: `WorldGen.KillTile` called by somebody else's code asks nobody, so `KillTile` sets `fail` too. The Fundamental Stones do the same since then.
- **The map is a picture made of letters** (`art/helldatacenter/make_center_layout.py` -> `CenterLayout.cs`): the generator refuses a thing without a floor, a room without a way in, a lamp in the air. The same file is read by the builder, the tests and the previews, so none of them can drift apart.
- **In hell the lava decides the height.** Vanilla settles every liquid again at each load of a world (decompiled `WorldFile.LoadWorld`), so a hall dug under the lava's level is full of it the next time. `CenterBuilder.Place` measures the lava before the building's place (120-140 tiles over the world's lower edge) and puts the causeway three tiles over it, inside limits; where it would still come in, a levee stands; and the pockets in the ceiling before the front are drained (`Drain`), for they fall when the world next settles and lift the lake. `Mend` dries the rooms and puts back what is missing at every load. Test: `--only worlds` lets the lava settle three times and counts wet cells.
- **A place that has to be in every world needs a last resort**, and the test needs enough worlds to meet the bad one: the Hidden Grotto failed in 1 of 19 new worlds, where vanilla had put two protected places (`GenVars.structures`) under the beach. After `NearAttempts` it looks farther inland and deeper. Make a dozen new worlds (`--worlds "a:1,b:1,c:2"`, two lanes) after touching generation, not three.
- **An old world is built on only where nobody built.** `Fits` lets natural blocks, traps and our own loose things go, ignores up to 60 torches, ropes, rails and platforms, and carries a natural locked chest elsewhere with what is in it. Anything else: no building, and a line in the chat says why (`CenterNotice`).
- **A gate that is a picture, not a tile** (`FelGate`): the client that owns the player throws them back, whatever carried them there, and sets down before the gate whoever is behind it all the same; it reaches the others with the player's own position. Try it with a dash, a mount, a hook, a teleport and 34 px a tick. The others hear of a touch through a packet and see the ring; the fall needs none, since the Golem's flag comes with the world's data.
- **Big pictures on a wall**: every wall cell draws the piece of the picture that lies on it (`CenterBackdrops`), by its own light; `BackdropMasks`, written by the generator, says which cells have any. What only shines (the threads the ring draws out of the stone) is a `_Glow` sheet without art. Nothing else hangs in the picture's room (`InRing`: no wall lamps). A `MagicPixel` with a source rectangle gives a shader the wrong coordinates (the whole texture is a strip): draw the whole of it, scaled.
- **Light through a building**: `CorePulse.At(i, j)` is one formula of the clock and the distance from the core, so every lamp, rack and floor line answers it without a word between them, on every client alike.
- **What the others see of a projectile** is tested by the server with no other player there: `COGTEST_MIRROR=1` gives each projectile a copy that hears only what the game sends (messages 27 and 29) and works the rest out for itself; `save/mirror.txt` says where the two part. Any field a drawing reads belongs in `ai`, in `SendExtraAI`, or must be worked out from what is there.
- **`netUpdate` set from outside is lost**: `Projectile.Update` clears it first (decompiled), so a projectile told by another one, by a hit or by an item to tell the others never did. `Core/Networking/OutsideUpdates` turns ours into `netUpdate2`, which survives.
- **Whose clock?** A picture that is drawn by the *owner's* skill clock vanishes for the others when their copy of that clock isn't there (the Kabuto's shell): count from the moment they first saw it.
- **A logo in the menu** (`Content/Menu/CogpunkMenu`): `ModMenu.PreDrawLogo` returns false and draws it on whole screen pixels, never turned; vanilla scales and sways its own and a pixel picture shimmers. A picture sent by the user is often scaled unevenly: `make_menu_logo.py` finds the drawing's own pixels by the runs of equal rows and columns.

### 3.67 The 0.99.0 batch: a saw's heir, a trap that charges, five stones, a chain that counts (2026-12-30)

- **Two weapons, one swing**: the Firesaw's swing, hits, layer and trails are `Content/Mechanist/Weapons/SawSword` now, and a saw says what it is in a record (`SawShape`: damage, reach, grip, steam, trail, what it burns with). An upgrade of a weapon starts by moving what they share up, with the old one's numbers measured before and after. **The guard decides whether one sees the wielder**: the Fel Firesaw's skull hid them until it was made smaller; look at the weapon in hand, on every third frame of its swing, before anything else.
- **A trap with a clock is a tile entity** (`TeslaCoilEntity`): it keeps when it began (`GameUpdateCount`), not a counter, so nothing has to be sent while it charges; `NetSend` gives how far it has come. `GameUpdateCount` stands still while the game is paused. Entities are updated by the server and in singleplayer only; what is seen (`TeslaCoilArt`) asks the coils on the screen, which the tiles' own drawing notes down (`Saw`). Coils that a world is loaded with get different moments (`WakeAll`); one just placed begins at nothing.
- **What strikes from the world itself**: `Projectile.trap`, hostile and friendly at once, `ai[0]` the one it may hurt (`CanHitPlayer`, `CanHitNPC`), its damage field a quarter of the Expert number for players and `ModifyHitNPC` for the rest. A trap has no owner: no luck, no kill, no hooks of a player's.
- **Guarded only where it belongs**: the building's own six coils can't be broken, a player's coil inside the same building can (`CenterSystem.OwnCoil` asks the map's list, not the area).
- **Something beside the spawn point in every world** (`SpawnStoneBuilder`): the nearest level spot at least 7 tiles away, its bricks flush with the ground, nothing hollow under it; in older worlds only on ground nobody has touched, further out, and a line in the chat if there is none. The spawn point itself is never built on.
- **Westworld's last resort** (`OldBrassTownPass.SearchOutwards`): one of a few new worlds had no Westworld at all, and no sun stone with it. Every place a secret needs must be asked for in the worlds test (`Batch99Test.SpawnStone` counts all five stones in every new world).
- **What reaches over a chest's four tiles** is drawn after its last tile (`CoghavenChestTile.PostDraw`), what lies behind it before the first; how far vanilla has opened it is in `drawData.addFrY / 38` (`DrawEffects`).
- **A chain that counts** (0.99.0's Irradiated Scales, replaced in 0.100.0, §3.68): *an effect that is a share of damage already dealt is fair to every weapon*, slow or fast, and is measured once. Its traps, all of them met there: a worm's segments are one body (`ScalesChain.Body`); one blow far too big on a small enemy counts for no more than its life; a target dummy may be tried on but must not hurt anybody beside it; what is handed on is *shared out*, never copied; and the strike itself is an `ExtraStrike`, which no hook hears, so it can't count itself.
- **Accessories are weighed in slots**: the share of a Destroyer Emblem (measured with the same fighter) plus the share of a Worm Scarf (its resistance times how long it lasts): 1.8 together is the +80%. Measure in the gear of the stage: with +70% damage and +25% critical a share of the damage dealt is worth most and flat bonuses least. Don't measure with Daybreak or the Solar Eruption: their debuff takes no bonus and spoils the comparison.
- **A death is refused once** (`Core/Combat/DeathSave`): vanilla asks every `PreKill`, whatever the first has said, so two things that save a life would both be spent on one blow. Whoever refuses says so; whoever is asked later looks first.
- **A cleanse that comes often leaves Potion Sickness** (`Cleanse.OneOf`), or it is a second healing potion.
- **Clouds of smoke are opaque, so they must be few, small and short**: as big as what they hit, four of them hid the whole fight. The ring shows the reach, the cloud is smaller than that, it is gone in a second, and it lies under every other projectile (`Projectile.hide` and `DrawBehind` -> `behindProjectiles`), so an enemy's shot is never lost in it.
- **Previews from the real building**: `tools/sim/center_view.py` draws the coils by their charge; `update_0_99_0_sim.py` has `Lightning` (`MindArc`) and `update_0_100_0_sim.py` `Glow` (the scales' shaders) to lay through `tools/fx-bench`. Vanilla's lava is `Images/Misc/water_1`, not `Liquid_1`.

### 3.68 The 0.100.0 batch: dungeons only a drill opens, a chain for more than one player (2026-12-31)

- **A dungeon's blocks and walls inherit `GuardedTile` / `GuardedWall`** (`Core/Templates/StructureTiles`): `Guarded(i, j)` says where they are the dungeon's (its box, and nobody at work on it; anywhere else they are ordinary, or a player who sets one down never gets it back: the ruins' bricks until now), `Fixed` what not even the drill takes, and the block under it, `Dug` what comes of it (`NoteDug`: from then on nothing mends the building, or a load would build over what a player has made there). What vanilla lends the building (the ruins' platforms and spikes) has a `GlobalTile` of its own (`RuinsKeep`), which asks the map where they belong, so that a player's own platform there stays theirs. **Before a guard is loosened, ask the generators who else builds with that block**: the ruins' brick is the Hidden Grotto's dais and what the stone at spawn stands on as well (`RuinBlock`).
- **Ask how each thing breaks, one by one.** The guards looked complete and were not: `WorldGen.ReplaceWall` (block swap) asks nobody, so a wall item stripped every dungeon from the outside; `WorldGen.KillTile` and a cheat's message 17 ask nobody; an actuator asks only for our own tiles (`ActuatorGuard.Keep` for the rest); meteors look at `AvoidedByMeteorLanding`. `tools/server-test --only batch100`, part `dig`, does all of it at every tile of every dungeon; `ways` walks from outside through everything that gives way, and must come to no room.
- **A lock is the room's, not the wall's**: whoever is in a shut dungeon, however they came there (shimmer sinks through any roof, a drill digs), is set down outside, by the dungeon's own `Within` (a room, not its box: the ruins' box is half rock, and a rod from there counted as from inside).
- **Who is digging** (`Core/Systems/DungeonDrill`): vanilla's drill digs through `Player.PickTile`, which doesn't say so. The rider's client marks `Mount.UseDrill` while it runs; the server and the others learn it from the message being read (`HijackGetData`, message 17) and from who rides what near it. The marks are `[ThreadStatic]`: a client may read messages on another thread. A tile the server refuses is sent back.
- **A debuff an enemy is to have when the blow kills it is given in `ModifyHitNPC`**, before the strike: its message goes first, too. On a server `NPC.AddBuff` sends the enemy's list *before* the buff is on it (decompiled): add it quietly, then send `NPCBuffs`.
- **What comes of a death is the server's** (`OnKill`): one death, one blast, however many players struck; `npc.lastInteraction` says whose kill it is, whatever killed it, and a packet tells that player if their own client keeps the count. Blasts that kill go through a queue emptied once a tick (`IrradiatedBlasts`): never a death inside a death.
- **What a player shares** (`HotZone`): the ally's own client works out whose light they stand in and gives itself the buff; the wearer hears only of what it costs them (`HalfLifePacket`, checked by the server), and until they answer the ally's client takes them for spent (`Shines`). Who is an ally: `Core/Combat/Allies`.
- **A beam in a player's hands** lies under its wearer (`DrawBehind` -> `behindProjectiles`), or its glare hides them; its light still falls on them. It keeps full speed in the slow motion it starts (`CogpunkSets.IgnoresSlowMotion`), so its clock is the real one while the wearer stands almost still. Its others' copies turn to the last heard angle, kept apart from the shown one (the AI writes the velocity every tick, so what was heard is gone a tick later). The push: a force a tick up to a speed, less than what running gives, or nobody can stand.
- **Measure a crowd as well as a boss.** An effect on death is worth nothing at a boss and grows with the square of a crowd: the scales are worth 1.5 slots at one boss, 2 with three enemies close together, 3.7 with six. When the design itself takes it over the 80% (every death explodes, the user's), choose modest numbers where they are mine, write it in the balance row, and tell the user. (0.101.0, the user: "reduce crowd damage for the scales": what a death gives is **shared by all it reaches**, `ScalesChain.BlastShare`: it is then worth the same however many there are, and nothing changes at a boss.)
- The test's stand-in: a blow of its own has to call `PlayerInteraction` first, as the server does for message 28, or nobody is credited; `OwnHands` keeps the mouse for projectiles too (slow motion skips the player's update, where it was set).

### 3.69 The 0.101.0 batch: work on an item that outlives every save, a window with a shader in it (2026-12-31)

- **What is done to an item lies beside it, never in it** (`Content/Ascension/AscendedItem`): tModLoader takes an item apart and puts it together again for every load, sync, reforge and variant (`ItemIO`, `Item.Refresh`), so a changed field is lost or, worse, changed twice. A few lines (a stat's kind and its *whole* new value, not what was added) go through `SaveData`, `NetSend` and `Clone`; what they come to is worked out once for each modifier (`Reckon`) and given by hooks. `NetSend` is used at home as well (`ResetPrefix` -> `Refresh`): whatever isn't in it is lost there, too.
- **`LoadData` never throws, and what it can't read goes back into the save as it came** (`kept`): an exception there keeps a whole character from loading, and a newer version's stat would be gone for good after one evening with an older one. Kinds are saved by name.
- **Lines never written to**: every change makes a new array, so copies of an item may share them, and the cursor's mirror can't change the original.
- **Whatever is swapped or changed on an item of the same type and modifier calls `Item.NetStateChanged()`**, or nobody else is told.
- **What a modifier is made of can be read off the game** (`TierStats`): put each on a sample weapon with huge round stats and look at what it has become; no table to keep, and other mods' modifiers work. An accessory modifier of another mod can't be read: say so in the window.
- **Two of a kind**: a speed is a share of the use time, so ten of 12% would be 120%: what adds up is how much faster each makes the weapon; costs multiply; the rest adds up. One alone must stay exactly what it is, or ascending would take something away (600 random weapons are compared before and after).
- **Traps in the hooks**: swords that shoot (`attackSpeedOnlyAffectsWeaponAnimation`: Meowmere, Star Wrath) take `UseSpeedMultiplier` on the swing only: their shots need `UseTimeMultiplier`. Minions and sentries remember the staff's plain damage (`Projectile.originalDamage`), and most staffs set it again after the call: `AscendedMinions` puts the gain on it with their first tick. A shot's speed has the ammunition's in it: only the weapon's share grows. Whole-number costs round small gains away.
- **Nothing is paid before it is done**: the window's button only starts the show; the price, the change and the sound come in one tick at its end, after asking the rules again. Closing the window, losing the orbs or another item in the slot on the way costs nothing. The rules (`AscensionRules`) know neither windows nor players, so the test server runs them.
- **A shader in an interface layer**: `End`, `Begin(Immediate, Additive, ..., effect, Main.UIScaleMatrix)`, the quad, `End`, and `Begin` with every state null and `Main.UIScaleMatrix`, as vanilla does it (decompiled `GameInterfaceLayer.Draw`). A quad for a shader is `MagicPixel` drawn whole (no source rectangle: its coordinates run 0 to 1). `BlendState.Additive` multiplies by alpha: return 1, not 0.
- **A window's drawing code can be run without the game**: `tools/server-test/Screen.cs.txt` gives the test server a graphics device on a hidden window and the game's own asset services, so the mod loads its packed pictures and effects through its own `Load`, and `Draw` runs as it is and comes out as pictures (`--only batch101`, `COGTEST_PART=draw`; `open` does what a player does with both windows). **Every new window gets such a part**: every state, both languages, the mouse on every spot, the bytes it leaves behind a frame. Pictures drawn again in Python had hidden two faults that the real ones showed at once: a Portuguese line running out of the window, and coins too small to read.
- **Words must fit in both languages** (`AscensionArt.Fit`), and none is put together each frame (D1): look them up as the window opens and as what they speak of changes. `ChatManager.DrawColorCodedString...` takes a text apart for tags on every call; plain words are drawn with `DrawString`, four black ones 2 px off and the text itself. Coins in a price are drawn as icons after their numbers: the game's `[i:73]` tags shrink with the words.
- **The mod's own damage class took no modifiers** for seven weeks: `DamageClass.GetPrefixInheritance` follows `GetEffectInheritance` by default. `--only batch101`, part `table`, now asks every weapon of the mod whether it can be reforged.
- **A note on what was tested says what was run**, no more: write the test first, then the row.

### 3.70 The 0.102.0 batch: a quest of a few bytes, a coil there is only one of, the real world drawn by the test server (2026-12-31)

- **A quest everybody shares is a few bits of the world** (`Content/Secrets/PuzzlingAltar`, `Content/HellDataCenter/Vault`): which pieces lie on the altar and which are in place, which coils have fed. Saved with the world, sent with its data (so whoever joins has it), and the altar's four bytes also in a packet of their own whenever they change and once in a while besides: a lost packet mends itself. A client only compares what it hears with what it last saw and plays what has changed. `LoadWorldData` masks what it reads; a world saved between the last step and its reward ends the quest at the next look (`Settle`, `Look`).
- **Something to be picked up needn't be an item or an NPC until it is**: the sunken piece and the one that never stays are a place and a bit, drawn in `PostDrawTiles`; the server looks who touches them, and only then an item is born at their feet. Nothing to despawn, to fall, to fill a slot or to part between machines. Lost, thrown away or taken to another world, it is simply out there again (`Carried` looks into every bag and on the ground).
- **Items that are spent by a window crumble on their owner's side after the server has said it took them** (`RunicPiece.UpdateInventory`), never before: a client can't lose one to a packet, and two players with the same piece can't count twice.
- **What the game calls rare can be asked for** (`RareFind`): `IItemDropRule.ReportDroprates` gives the final odds of everything an enemy drops, its conditions and chains worked in, for vanilla's, ours and other mods'. The game's own roll is left alone; the server rolls once more at a fifth of the odds. No detour, nothing to go wrong in somebody else's rule. What drops outside those lists asks `RareFind.Chance(npc, odds)`.
- **One roll for things that exclude each other** (`EliteOrbDrop`): one number against three bands, not three rolls and a rule about them.
- **An artifact that can be set down** (the Tesla Coil): while it stands, the tile is the world's one (`ArtifactSystem`, `StandsAsTile`), and `GetItemDrops` gives the item the id the world knows, or the audit would take the one that was picked up for a second one. A new placed artifact needs both.
- **A room that must stay shut**: its blocks, its walls and what stands in it are `Fixed` while it is (`CoilVault.Keeps`: the drill neither; three base classes, `CenterBlock`, `CenterWall`, `CenterThing`: the last two were forgotten until a rider's message was sent at every cell of it), its walls refuse teleports and rods, a chest's reach goes through a wall (so a hand in it is let go), and whoever is inside all the same is set down before the door by their own client. The door is put where it belongs at every load, in older worlds too, and the shell is mended even in a building somebody has dug in.
- **A tile that goes with a show** is gone at once on the server (`ClearTile`, `SendTileSquare`, then the world's data with the flag); its two jaws, or the altar as it crumbles, are drawn by a system afterwards. Nothing waits for an animation.
- **`TileCounterType.CustomSolid`** for what a *solid* tile draws by itself: `CustomNonSolid` never comes for it.
- **Runes on runes turn white**: a hundred small additive sprites in one place are a blob. The altar's end was one until it was looked at: now its own picture crumbles behind an edge, the runes are drawn nearly plain (alpha 120), two a tick, and blow away from what still stands.
- **The test server draws the world, too** (`Screen.World`): the tiles, walls, lights and dust of a box of the real generated world, and over them whatever the code under test draws. It showed what no reading had: that blob, an altar two pixels over its floor, a door whose lamps went out as it opened, and a deleted picture the test's own package still held (`run.py` now forgets what the repo has dropped). **Whatever stands in the world gets such a picture before it ships** (`COGTEST_PART=coilseen,altarseen`; `COGTEST_FILM=1` for a film). `menu` draws the research menu the same way and reads its tooltips: every new node goes past it.
- **Traps of a server that plays a client**: it has no lighting (`Screen` gives it a daylight), no map, no dust of a mod's (registered by hand) and wipes its own dust each tick (kept apart); the game's font code leaves 96 bytes a letter until the runtime has compiled it in earnest, so warm up some 600 frames before counting what a window leaves behind; an enemy set down far from every player is gone in its first tick.

### 3.8 Ready for the 1.4.5 port
Prefer public tModLoader hooks. IL edits, `On_` detours and reflection on vanilla internals are a last resort. If you must use one, put it in `Core/Hooks/` with a comment saying why and which vanilla method it touches.

---

## 4. Anti-patterns → fix

| Anti-pattern | Fix |
|---|---|
| `Main.npc.Where(...)` / `new List<>()` in `AI` | `foreach (NPC n in Main.ActiveNPCs)` with preallocated buffers |
| `Main.LocalPlayer` inside NPC AI | `Main.player[NPC.target]` after `TargetClosest()` |
| `Main.rand` deciding an attack on every side | Roll on the server, store in `ai[]`, `netUpdate = true` |
| `Projectile.NewProjectile` from NPC AI with no netMode guard | `if (Main.netMode != NetmodeID.MultiplayerClient)` |
| Dust or sound spawned on a dedicated server | `if (!Main.dedServ)` |
| `ModContent.Request<Texture2D>(…, ImmediateLoad)` in `PreDraw` | Cached static `Asset<Texture2D>` |
| Mutating `Item.damage` at runtime | `ModifyWeaponDamage` |
| `Item.scale = 2f` to make a sprite bigger | Redraw at the larger size (D4) |
| Semi-transparent pixels for glow | `_Glow` texture + additive draw |
| `Projectile.NewProjectile` / `NPC.NewNPC` called directly | `SafeSpawn.TryNewProjectile` / `TryNewNPC`, and handle `false` |
| `while (!found) { … }` in world generation | `for (int attempt = 0; attempt < MaxAttempts && !found; attempt++)` |
| `Mod.Logger.Warn(...)` inside `AI`/`Update` | `SafeLog.Warn(key, format, arg)` (rate-limited, deferred formatting) |
| `Vector2.Normalize(v)` | `v.SafeNormalize(Vector2.Zero)` |
| Per-tile bevel or seam lines on a block (a visible grid) | D4 rule 7: seamless interior, outline only on exposed sides, `check_tile_seams.py` |
| "Done" without a GIF for an animated change | D5: build a GIF from the frames or a simulation, self-review it, and attach it or save it to `docs/media/` |
| Balance numbers picked by feel | D3: anchor + CSV row |
| Paying, flipping or turning in `UseItem` of a swing that shoots nothing (vanilla calls `UseItem` on **every tick** while `itemTime` is 0, decompiled `Player.ItemCheck_Inner`; such a swing never sets it: the Cogspring paid its steam every tick, 2026-11-26) | Act only on `player.ItemAnimationJustStarted`, and answer `true` from a weapon that does something so vanilla applies its use time (`MechanistWeapon.UseItem`) |
| `UseItem` answering null on an item with a `buffType` that does more than its buff (vanilla calls it twice in the same tick, decompiled `Player.ApplyItemTime`: the Eternal Fruit was bitten twice, 0.90.0) | Answer `true`; guard what must happen once by what it leaves behind (its cooldown) |
| A minion whose own beam or body does the damage while `MinionContactDamage` is false and `CanDamage` answers null: vanilla then refuses every hit (decompiled `Projectile.Damage`; the Jade Behemoth's beam hurt nobody from 0.34.0 to 0.91.0, and its sheet and its preview both said it did) | `CanDamage` answers `true` while it hits. Measure each new weapon and summon once on the test server (`--only anchors`): a number on paper is no hit |
| A boss or enemy with no contact damage and no `NPCID.Sets.NeedsExpertScaling` (vanilla leaves its life as in Classic, decompiled `NPC.ScaleStats`) | Set it (a `BossNPC` has it from `BossLifeGuard` since 0.92.0); `--only blows`, part `bosses`, lists who isn't raised |
| A swung weapon meant to hit a crowd (vanilla lets a swing hurt one enemy per third of its length, `attackCD`) | `player.attackCD = 0` in `UseStyle` while it should strike everybody; each enemy keeps its own immunity to the swing |
| `player.IsInInteractionRangeToMultiTileHitbox` for a modded station (it only builds a box for vanilla's chests, dressers and piggy banks: anything else is "out of reach" at once; it closed the research window as it opened) | `Core/Safety/StationReach.InReach(player, topLeft, w, h)` |
| A `ModBiome.WaterStyle` on a vanilla background (`Main.CalculateWaterStyle` answers the ocean, desert, jungle... backgrounds itself and never asks: the Junkyard's tar never showed) | `Core/Hooks/WaterStyleHooks.Override` (a fountain still wins), or the biome's own surface background |
| An asymmetric sprite on vanilla's slime AI (it never sets `spriteDirection`: the Living Tar always looked left) | Set `NPC.spriteDirection` towards the target in `PostAI` |
| A walk cycle whose planted foot slides **forward** (towards the way it faces: on a left-facing sheet, towards -x; the Cogscorpion "walked backwards") | A planted foot slides back as far as the body moves on, at the rate the frame clock advances (`WalkStep` px a frame) |
| A thief taking a one-time drop (a manual, a key, a Combinator part) | Flag the item in `CogpunkSets.NeverStolen` |
| Fixing a world generation bug only for new worlds when players already have the old structure | A one-time retrofit on the first world tick behind a world flag (set by `PostWorldGen` for new worlds), matching the old layout exactly and touching only those cells (`CoghavenArchRetrofit`) |
| Adding to `player.itemRotation` every tick of a use (vanilla sets it once a shot: it piles up; the guns' barrels flipped to about 99 degrees until 0.17.0) | An offset taken back off before the next tick (`GunRecoilPlayer.ApplyFlip`) |
| A scene filter shader mapping pixels to the world with vanilla's `uScreenPosition` (shifted by `Main.offScreenRange`, 192 px) | `Core/Visuals/SceneFilterView.Set(fx)` in the shader data's `Apply` |
| Counting items over `player.inventory` and `Main.mouseItem` together (vanilla mirrors the cursor into `inventory[58]` every tick) | Skip slot 58 when the cursor is read (`ArtifactSystem.CursorMirrorSlot`) |
| A vanilla debuff given for a phase's length with `AddBuff` (a buff in `BuffID.Sets.LongerExpertDebuff`, such as Confused, lasts 2x in Expert and 2.5x in Master: the prism's 8 s confusion lasted 16 until 0.17.0) | Set `buffTime` to the phase's ticks left after `AddBuff`, and remove the buff if the phase ends early (`PrismPlayer`) |
| Steering every projectile in range by rewriting its `velocity` (a suction, a wind, a magnet): a projectile lodged in an enemy keeps its spot in `velocity` (the Star of Honor, vanilla's stuck javelins: decompiled AI style 113), so Trash-Tr0m's suction dragged the star into his body until 0.17.1 | Skip what is not a free shot: `!ProjectileLoader.ShouldUpdatePosition(p)`, `aiStyle == ProjAIStyleID.StickProjectile && ai[0] == 1`, `CogpunkSets.SuctionProof` (companions), minions, sentries, pets, held projectiles (`TrashTr0m.IsEdible`) |
| A defense that cancels a hit by returning 0 from `NPC.StrikeNPC` with nothing to show (the elite dodge looked like the shot phased through until 0.17.1) | Feedback where the strike is applied, like vanilla's damage numbers: `CombatText` ("Dodged!"), a sound, a little dust (`EliteNPC.DodgeFeedback`) |
| A blueprint centred on an odd width with even-width pieces on its middle (a 6-wide cog, a 2-wide mast): they sit half a tile off it (the pagoda's top until 0.18.0) | Make the whole structure even-width and mirror it about the line between its two middle columns (`make_coghaven_blueprints.py`'s pagoda: `MID`, `roof(cx=MID - 0.5)`) |
| A per-pillar plinth of slopes on a flat floor (reads as a bump in the ground) | Let posts meet the floor; keep slopes for stepped platforms under whole buildings |
| Setting a player's speed for a recoil or kick (`velocity.X = kick`): it cuts a faster run (vanilla rebuilds speed over walking pace at a fifth of its acceleration) | Keep the faster of the current speed and the kick when they point the same way (`ScrapLauncher.Kickback`) |

---

## 5. Definition of Done (copy into the report)

- [ ] **D0** Crash and loop risks listed and guarded (SafeSpawn, TileSafety, loop caps, NaN, packet validation, save defaults, SafeLog). Vanilla behavior checked by decompiling where relevant.
- [ ] **D1** Hot paths reviewed. No allocations, LINQ or uncached assets. Visuals client-only. Profiled if it's a boss or a many-entity system.
- [ ] **D2** Singleplayer ✔ · Host + client ✔ · Dedicated server ✔ or n/a, with sync points listed.
- [ ] **D3** `docs/balance/*.csv` row with anchor, numbers, delta % and modes tested.
- [ ] **D4** `check_sprite.py` passes for every new or changed PNG, `check_tile_seams.py` for every block sheet, `check_flicker.py` for every generated animation (rule 17), and `check_hitboxes.py` for every new NPC or projectile. `.aseprite` source committed.
- [ ] **New weapon:** `check_combinator.py` passes (it says what it lends the Combinator, §3.10).
- [ ] **D5** GIF (from frames or a simulation) or PNG for static visuals, self-reviewed, then shown in the response and/or saved to `docs/media/`. Otherwise, "no visual component". Media of models or animations this change made outdated deleted (D5 rule 6).
- [ ] Builds with 0 errors and 0 new warnings. en-US + pt-BR keys added. No vanilla name collisions. No hard content-mod dependency.

## 6. Report template (end of every feature or fix)

**Versioning (user, 2026-11-26: "every following update batch and implementation should increase the version of our mod so we keep traceability for updates"):** every batch raises `version` in `build.txt` (a content batch the minor number, 0.2.0 -> 0.3.0; fixes and tweaks only the patch, 0.2.0 -> 0.2.1) and adds an entry on top of `CHANGELOG.md`; the report names it.

**The players' update note (user, 2026-12-29: "now every update has to come with a very simple update note ... Simple list of additions or balancing updates (no heavy details)"):** every batch also adds its lines to `changelog.txt`, what Steam shows for the update (CLAUDE.md, Versioning; §3.57). `python -P tools/check_update_note.py` fails when the version went up and the note didn't change.

```markdown
## <Feature / fix name>: done
**Version:** <0.x.y> (CHANGELOG.md)
**Tier / archetype:** T? · <Gunsmith|Brawler|Tinker|vanilla class>
**Changed:** <files>
**Visual proof (D5):** <attached | docs/media/<…>.gif|png> · method: <sprite frames | simulation (omits …) | in-game> | no visual component
**Balance (D3):** docs/balance/<file>.csv → <row> · anchor <vanilla item> · Δ <±x%> · modes <C/E/M> · players <1/2>
**No-crash (D0):** <risks touched → guards used · decompiled checks>
**Co-op (D2):** SP ✔ · Host+client ✔ · Dedicated ✔/n-a · synced via <ai[] / ExtraAI / packet / WorldData>
**Performance (D1):** <hot paths touched + notes / profiler result>
**Pixel art (D4):** check_sprite ✔ (<colors>/<cap>) · palette changes: <none|…>
**Known issues / follow-ups:** <…>
```
