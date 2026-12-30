using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>
	/// Cogpunk's custom ID sets. They are tModLoader named ID sets (key <c>"Cogpunk/&lt;Name&gt;"</c>), so other mods can read
	/// and extend them without referencing Cogpunk, and they resize with the content arrays: tModLoader re-runs this
	/// static constructor during ResizeArrays (<see cref="ReinitializeDuringResizeArraysAttribute"/>).
	/// <para>Cogpunk NPCs add themselves in <c>SetStaticDefaults</c>: <c>CogpunkSets.Mechanical[Type] = true;</c></para>
	/// </summary>
	[ReinitializeDuringResizeArrays]
	public static partial class CogpunkSets
	{
		/// <summary>
		/// Robots, machines and mechanical constructs, for effects that hurt machines more (the Metal Wrench). Vanilla
		/// members: the three mechanical bosses with every part and their Probes, the Martian Madness machines, the
		/// Elf Copter and Santa-NK1. Multi-part bosses are listed part by part, so no <c>realLife</c> lookup is needed.
		/// <para>Since 0.85.0 (user: "mech enemies should be imune to tetanus ... Mech enemies should take 20% more lightning/electric damage") they are also immune to Tetanus
		/// (<c>Content/EnemyImmunities</c>) and weak to electricity (<see cref="Combat.Elements"/>). The Cog Cultists are not among them any more ("Cog cultists should not be considered mechs, but
		/// horacio ... and other cultist bosses should"): a boss of the cult is.</para>
		/// </summary>
		public static bool[] Mechanical = NPCID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(Mechanical))
			.Description("Robots, machines and mechanical constructs: effects that hurt machines more treat these NPCs as mechanical.")
			.RegisterBoolSet(false,
				NPCID.TheDestroyer, NPCID.TheDestroyerBody, NPCID.TheDestroyerTail, NPCID.Probe,
				NPCID.Retinazer, NPCID.Spazmatism,
				NPCID.SkeletronPrime, NPCID.PrimeCannon, NPCID.PrimeSaw, NPCID.PrimeVice, NPCID.PrimeLaser,
				NPCID.MartianProbe, NPCID.MartianDrone, NPCID.MartianTurret, NPCID.MartianWalker,
				NPCID.MartianSaucer, NPCID.MartianSaucerCannon, NPCID.MartianSaucerTurret, NPCID.MartianSaucerCore,
				NPCID.ElfCopter, NPCID.SantaNK1, NPCID.DeadlySphere);

		/// <summary>Undead outside vanilla's own zombie and skeleton sets, which miss many (the Dungeon's Armored Bones, the mummies, the ghouls: added in 0.85.0). Mods can register their own
		/// undead here. They take more from holy attacks (<see cref="Combat.Elements"/>).</summary>
		public static bool[] Undead = NPCID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(Undead))
			.Description("Undead enemies outside vanilla's Zombies and Skeletons sets.")
			.RegisterBoolSet(false,
				NPCID.AngryBones, NPCID.AngryBonesBig, NPCID.AngryBonesBigMuscle, NPCID.AngryBonesBigHelmet, NPCID.DarkCaster,
				NPCID.SkeletronHead, NPCID.SkeletronHand, NPCID.BoneLee, NPCID.RaggedCaster, NPCID.RaggedCasterOpenCoat,
				NPCID.Necromancer, NPCID.NecromancerArmored, NPCID.DiabolistRed, NPCID.DiabolistWhite,
				NPCID.Ghost, NPCID.Wraith, NPCID.DungeonSpirit, NPCID.Reaper, NPCID.Poltergeist, NPCID.PirateGhost, NPCID.ShadowFlameApparition,
				NPCID.CursedSkull, NPCID.GiantCursedSkull, NPCID.DungeonGuardian, NPCID.Tim, NPCID.RuneWizard, NPCID.BoneSerpentHead, NPCID.BoneSerpentBody, NPCID.BoneSerpentTail,
				NPCID.RustyArmoredBonesAxe, NPCID.RustyArmoredBonesFlail, NPCID.RustyArmoredBonesSword, NPCID.RustyArmoredBonesSwordNoArmor,
				NPCID.BlueArmoredBones, NPCID.BlueArmoredBonesMace, NPCID.BlueArmoredBonesNoPants, NPCID.BlueArmoredBonesSword,
				NPCID.HellArmoredBones, NPCID.HellArmoredBonesSpikeShield, NPCID.HellArmoredBonesMace, NPCID.HellArmoredBonesSword, NPCID.Paladin,
				NPCID.Mummy, NPCID.DarkMummy, NPCID.LightMummy, NPCID.BloodMummy, NPCID.DesertGhoul, NPCID.DesertGhoulCorruption, NPCID.DesertGhoulCrimson, NPCID.DesertGhoulHallow,
				NPCID.Vampire, NPCID.VampireBat, NPCID.Frankenstein, NPCID.Eyezor, NPCID.HeadlessHorseman, NPCID.PossessedArmor, NPCID.ZombieElf, NPCID.ZombieElfBeard, NPCID.ZombieElfGirl,
				NPCID.MaggotZombie, NPCID.ArmedTorchZombie, NPCID.DD2SkeletonT1, NPCID.DD2SkeletonT3);

		public static bool IsUndead(NPC npc) => !npc.friendly && IsUndeadType(npc.type);

		public static bool IsUndeadType(int type) => type > NPCID.None && type < Undead.Length && (Undead[type] || IsZombie(type) || NPCID.Sets.Skeletons[type]);

		public static bool IsZombie(int type) => type > NPCID.None && type < NPCID.Sets.Zombies.Length
			&& (NPCID.Sets.Zombies[type] || type is NPCID.BloodZombie or NPCID.ZombieMerman);

		/// <summary>
		/// Items that generated Scrappy Trunks can hold as their prize (see <c>Content/Furniture/ScrappyTrunkLoot</c>).
		/// Every Cogpunk trinket or accessory that is neither a boss drop nor Hardmode-only sets this in its
		/// <c>SetStaticDefaults</c>: <c>CogpunkSets.ScrappyTrunkTrinket[Type] = true;</c>
		/// </summary>
		public static bool[] ScrappyTrunkTrinket = ItemID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(ScrappyTrunkTrinket))
			.Description("Pre-Hardmode trinkets and accessories (not boss drops) that can be found in Cogpunk's Scrappy Trunks.")
			.RegisterBoolSet(false);

		/// <summary>
		/// Items no thief takes (the Delivery Drone, <c>DeliveryDroneSystem.CanSteal</c>): what drops only once and
		/// would lock its owner out of content if lost: every manual, and the other once-a-world drops (the Lost Key,
		/// the Combinator's two halves and its Blueprint). Set in the item's <c>SetStaticDefaults</c>:
		/// <c>CogpunkSets.NeverStolen[Type] = true;</c>
		/// </summary>
		public static bool[] NeverStolen = ItemID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(NeverStolen))
			.Description("Items a thieving enemy never takes: one-time drops whose loss would lock content (manuals, keys, parts).")
			.RegisterBoolSet(false);

		/// <summary>
		/// Artifacts: once-per-world rare drops and secrets with the artifact tag (<c>Content/Artifacts</c>): never
		/// combined, never stolen, one artifact accessory worn at a time. Set in the item's <c>SetStaticDefaults</c>
		/// (and list its name in <c>ArtifactSystem.Names</c>): <c>CogpunkSets.Artifact[Type] = true;</c>
		/// </summary>
		public static bool[] Artifact = ItemID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(Artifact))
			.Description("Cogpunk artifacts: once-per-world items that can't be combined or stolen; one artifact accessory at a time.")
			.RegisterBoolSet(false);

		/// <summary>
		/// Debuffs a full cleanse (<see cref="Combat.Cleanse"/>) takes off although the Nurse can't: real harm, not a recharge
		/// timer or a place's effect. Set in the buff's <c>SetStaticDefaults</c>: <c>CogpunkSets.Cleansed[Type] = true;</c>
		/// </summary>
		public static bool[] Cleansed = BuffID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(Cleansed))
			.Description("Debuffs the Nurse can't remove that a full cleanse still takes off (real harm, not cooldowns).")
			.RegisterBoolSet(false, BuffID.PotionSickness);

		/// <summary>
		/// Debuffs that are nobody's attack: only a place, an event, a drink or the player's own item gives them (0.83.0; <see cref="Combat.DebuffOrigin"/>), so what guards
		/// against "the next debuff" leaves them alone. Set in the buff's <c>SetStaticDefaults</c>: <c>CogpunkSets.NoAttack[Type] = true;</c>
		/// </summary>
		public static bool[] NoAttack = BuffID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(NoAttack))
			.Description("Debuffs that come from a place, an event or the player's own doing, never from an attack.")
			.RegisterBoolSet(false,
				BuffID.Tipsy, BuffID.PotionSickness, BuffID.ManaSickness, BuffID.ChaosState, BuffID.BrainOfConfusionBuff,                       // their own
				BuffID.Horrified, BuffID.TheTongue, BuffID.WindPushed, BuffID.Burning, BuffID.Suffocation, BuffID.Shimmer,       // the place's, the fight's
				BuffID.Wet, BuffID.Slimed, BuffID.GelBalloonBuff, BuffID.Lovestruck, BuffID.Stinky);                       // no harm at all

		/// <summary>
		/// NPCs whose own AI applies <see cref="NPCHaste.FactorOf"/>, so <see cref="NPCHaste"/> skips its generic extra
		/// step for them. Set it in <c>SetStaticDefaults</c> only if the AI really reads the factor.
		/// </summary>
		public static bool[] SelfHasting = NPCID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(SelfHasting))
			.Description("NPCs that apply Cogpunk's haste and slow (the Annoy-o-tron's alarm, the Tar Plague) in their own AI instead of the generic step.")
			.RegisterBoolSet(false);

		/// <summary>
		/// Mini-bosses: big event or invasion enemies that aren't bosses, for effects that treat bosses and mini-bosses
		/// alike (the Metal Wrench's riposte). Vanilla members: terraria.wiki.gg's mini-boss list (the event bosses except
		/// the Celestial Pillars) with their parts. Cogpunk's own add themselves (the Jaeger). Bosses need no entry: see
		/// <see cref="IsBossOrMiniboss"/>.
		/// </summary>
		public static bool[] Miniboss = NPCID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(Miniboss))
			.Description("Mini-bosses (event and invasion heavyweights that aren't bosses): effects that single out bosses treat these NPCs the same way.")
			.RegisterBoolSet(false,
				NPCID.DD2DarkMageT1, NPCID.DD2DarkMageT3, NPCID.DD2OgreT2, NPCID.DD2OgreT3, NPCID.DD2Betsy,
				NPCID.PirateShip, NPCID.PirateShipCannon, NPCID.MourningWood, NPCID.Pumpking, NPCID.PumpkingBlade,
				NPCID.Everscream, NPCID.SantaNK1, NPCID.IceQueen,
				NPCID.MartianSaucer, NPCID.MartianSaucerCore, NPCID.MartianSaucerCannon, NPCID.MartianSaucerTurret);

		/// <summary>
		/// NPCs that are really somebody's attack and NPCs only so that players can shoot them (0.82.0, user: "fix a issue were his mushroons could spawn
		/// as elites"): they never roll or take an elite rank, no elite's aura guards them and none feeds on them. Vanilla's own kind
		/// (<c>NPCID.Sets.ProjectileNPC</c>) needs no entry. Set in the NPC's <c>SetStaticDefaults</c>: <c>CogpunkSets.NeverElite[Type] = true;</c>
		/// </summary>
		public static bool[] NeverElite = NPCID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(NeverElite))
			.Description("NPCs that are really an attack (a boss's falling mushroom): they never become elites.")
			.RegisterBoolSet(false);

		/// <summary>Bounds-checked lookup of <see cref="NeverElite"/>.</summary>
		public static bool IsNeverElite(int type) => type > NPCID.None && type < NeverElite.Length && NeverElite[type];

		/// <summary>
		/// Projectiles that keep running at full speed while <see cref="SlowMotion"/> holds everything else back (the effect
		/// that started it, so its flash isn't frozen with the world).
		/// </summary>
		public static bool[] IgnoresSlowMotion = ProjectileID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(IgnoresSlowMotion))
			.Description("Projectiles that keep updating at full speed during Cogpunk's slow motion.")
			.RegisterBoolSet(false);

		/// <summary>
		/// Summon projectiles that roll their own critical strikes (<c>Projectile.CritChance</c> in their <c>ModifyHitNPC</c>):
		/// vanilla's summon damage skips the crit roll (<c>SummonDamageClass.UseStandardCritCalcs</c> is false), so Cogpunk's
		/// minions roll it themselves. Effects that let every minion crit (the Bottle of Lost Souls) skip these, so nothing
		/// rolls twice.
		/// </summary>
		public static bool[] RollsOwnCrit = ProjectileID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(RollsOwnCrit))
			.Description("Summon projectiles that already roll Projectile.CritChance themselves; effects that make minions crit skip them.")
			.RegisterBoolSet(false);

		/// <summary>
		/// Projectiles that are rusted cogs (0.17.0, user: "make so every rusted cog projectile should aply tetanus"): their
		/// hits give Tetanus, to enemies from a player's cog and to players from an enemy's (the Tetanus rules in
		/// <c>Content/Bosses/TrashTr0m/Buffs</c>). Since 0.85.0 also the Enchanted Cog's weapons' cogs, which aren't rusted. Set in the
		/// projectile's <c>SetStaticDefaults</c>: <c>CogpunkSets.RustedCog[Type] = true;</c>
		/// </summary>
		public static bool[] RustedCog = ProjectileID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(RustedCog))
			.Description("Projectiles that are cogs: their hits give Tetanus.")
			.RegisterBoolSet(false);

		/// <summary>
		/// Projectiles a suction (Trash-Tr0m's) never pulls or eats (0.17.1: the Star of Honor's star, "sucked to the middle of
		/// his boddy, redenring it unreachable"): companions that are not shots. Set in the projectile's <c>SetStaticDefaults</c>:
		/// <c>CogpunkSets.SuctionProof[Type] = true;</c>
		/// </summary>
		public static bool[] SuctionProof = ProjectileID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(SuctionProof))
			.Description("Projectiles a suction never pulls or eats: companions that are not shots.")
			.RegisterBoolSet(false);

		/// <summary>
		/// Poisons (0.40.0): debuffs whose damage over time a target's poison factor multiplies (<see
		/// cref="Combat.PoisonDose"/>: The Dose Makes the Poison). Vanilla's Poisoned and Venom are listed here; a Cogpunk poison
		/// adds itself in its <c>SetStaticDefaults</c>, <c>CogpunkSets.Poison[Type] = true;</c>, and multiplies its own damage by
		/// <c>PoisonDose.Factor</c>.
		/// </summary>
		public static bool[] Poison = BuffID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(Poison))
			.Description("Poisons: debuffs whose damage over time a target's poison factor multiplies (The Dose Makes the Poison).")
			.RegisterBoolSet(false, BuffID.Poisoned, BuffID.Venom);

		/// <summary>
		/// Fire burns (0.86.0): debuffs of flame that take life over time. Plants, insects and slimes lose more to them (<see cref="Combat.Burns"/>), and Pyromania makes them last longer. Vanilla's
		/// are listed; a Cogpunk burn adds itself in its <c>SetStaticDefaults</c>, <c>CogpunkSets.Burn[Type] = true;</c>, and multiplies its own damage by <c>Burns.Factor</c>. Frostburn is cold.
		/// </summary>
		public static bool[] Burn = BuffID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(Burn))
			.Description("Fire burns: debuffs of flame whose damage over time plants, insects and slimes take more of, and which Pyromania makes last longer.")
			.RegisterBoolSet(false, BuffID.OnFire, BuffID.OnFire3, BuffID.CursedInferno, BuffID.ShadowFlame, BuffID.Daybreak);

		/// <summary>Bounds-checked lookup of <see cref="Burn"/>.</summary>
		public static bool IsBurn(int type) => type > 0 && type < Burn.Length && Burn[type];

		/// <summary>Bounds-checked lookup of <see cref="Poison"/>.</summary>
		public static bool IsPoison(int type) => type > 0 && type < Poison.Length && Poison[type];

		/// <summary>Bounds-checked lookup of <see cref="SuctionProof"/>.</summary>
		public static bool IsSuctionProof(int type) => type > ProjectileID.None && type < SuctionProof.Length && SuctionProof[type];

		/// <summary>Bounds-checked lookup of <see cref="RustedCog"/>.</summary>
		public static bool IsRustedCog(int type) => type > ProjectileID.None && type < RustedCog.Length && RustedCog[type];

		/// <summary>Bounds-checked lookup of <see cref="RollsOwnCrit"/>.</summary>
		public static bool RollsOwnCritType(int type) {
			return type > ProjectileID.None && type < RollsOwnCrit.Length && RollsOwnCrit[type];
		}

		/// <summary>Bounds-checked lookup: unknown or out-of-range types are simply not mechanical.</summary>
		public static bool IsMechanical(NPC npc) {
			int type = npc.type;
			return type > NPCID.None && type < Mechanical.Length && Mechanical[type];
		}

		/// <summary>
		/// A boss (or a part of one: a worm segment or a part sharing its life, or a type vanilla counts as a boss) or
		/// a <see cref="Miniboss"/>. Bounds-checked.
		/// </summary>
		public static bool IsBossOrMiniboss(NPC npc) {
			if (npc.boss) {
				return true;
			}
			int type = npc.type;
			if (type > NPCID.None && type < Miniboss.Length && (Miniboss[type] || NPCID.Sets.ShouldBeCountedAsBoss[type])) {
				return true;
			}
			if (type == NPCID.EaterofWorldsBody || type == NPCID.EaterofWorldsTail) {
				return true;                                   // separate NPCs with their own life, only the head is counted
			}
			int head = npc.realLife;
			return head >= 0 && head < Main.maxNPCs && head != npc.whoAmI && Main.npc[head].active && Main.npc[head].boss;
		}

		/// <summary>
		/// Objects nothing breaks (the Fundamental Stones, the Metal Cactus, the Brazilian plum tree...): the block right under one
		/// can't be destroyed either (<see cref="UnbreakableGround"/>). Set through <see cref="UnbreakableGround.Register"/> in the
		/// tile's <c>SetStaticDefaults</c>, never by hand (it also sets vanilla's sets for the block under it).
		/// </summary>
		public static bool[] UnbreakableObject = TileID.Sets.Factory.CreateNamedSet("Cogpunk", nameof(UnbreakableObject))
			.Description("Unbreakable objects: the block right under one can't be mined, blown up, hammered, swapped or actuated.")
			.RegisterBoolSet(false);

		/// <summary>Bounds-checked lookup of <see cref="UnbreakableObject"/>.</summary>
		public static bool IsUnbreakableObject(int type) {
			return type >= 0 && type < UnbreakableObject.Length && UnbreakableObject[type];
		}

		/// <summary>Bounds-checked lookup of <see cref="Artifact"/>.</summary>
		public static bool IsArtifactType(int type) {
			return type > ItemID.None && type < Artifact.Length && Artifact[type];
		}

		/// <summary>Bounds-checked lookup of <see cref="IgnoresSlowMotion"/>.</summary>
		public static bool IgnoresSlowMotionType(int type) {
			return type > ProjectileID.None && type < IgnoresSlowMotion.Length && IgnoresSlowMotion[type];
		}
	}
}
