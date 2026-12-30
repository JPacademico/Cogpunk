using System;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>What an enemy is (0.85.0, user: "create groups to better categorize enemies so we can aply diferent effects for enemy groups for gameplay and imersion purposes"). One can be of several:
	/// the Mechromancer is a machine and undead.</summary>
	[Flags]
	public enum EnemyGroup : ushort
	{
		None = 0,
		Mech = 1 << 0,
		Undead = 1 << 1,
		Spirit = 1 << 2,
		Naga = 1 << 3,
		CogCultist = 1 << 4,
		Slime = 1 << 5,
		Insect = 1 << 6,
		Plant = 1 << 7,
		Beast = 1 << 8,
		Demon = 1 << 9,
		Construct = 1 << 10,
	}

	/// <summary>
	/// The enemies' groups (0.85.0), beside <see cref="Mechanical"/> and <see cref="Undead"/>, which are older. Vanilla's members are sorted by what the game's own Bestiary says they are;
	/// Cogpunk's add themselves in their <c>SetStaticDefaults</c> (<c>CogpunkSets.Insect[Type] = true;</c>), and so can any mod's. Ask with <see cref="Is"/> or <see cref="GroupsOf"/>.
	/// What each group is good for and who is in it: <c>docs/design/enemy-groups.md</c>. In none of them are people (goblins, pirates, Martians, Lihzahrds, vanilla's own cultists), the eyes
	/// and the flesh of Cthulhu and the evil biomes, what the Celestial Pillars and the Moon Lord send, and what is really somebody's attack.
	/// </summary>
	public static partial class CogpunkSets
	{
		private static bool[] Group(string name, string what, params int[] vanilla) {
			return NPCID.Sets.Factory.CreateNamedSet("Cogpunk", name).Description(what).RegisterBoolSet(false, vanilla);
		}

		/// <summary>Nagas: the only ones whom Infused Poison does nothing.</summary>
		public static bool[] Naga = Group(nameof(Naga), "Nagas: serpent warriors, immune to Infused Poison.");

		/// <summary>The Cog Cult's people. They worship machines and are none: only who gave his soul to become one is (<see cref="Mechanical"/>: Horacio, and every boss of the cult).</summary>
		public static bool[] CogCultist = Group(nameof(CogCultist), "The Cog Cult's faithful: people, not machines, except its ascended bosses, who are both.");

		/// <summary>Ghosts and bodiless things: nothing in them to bleed.</summary>
		public static bool[] Spirit = Group(nameof(Spirit), "Ghosts and other bodiless spirits.",
			NPCID.Ghost, NPCID.Wraith, NPCID.DungeonSpirit, NPCID.Reaper, NPCID.Poltergeist, NPCID.PirateGhost, NPCID.ShadowFlameApparition, NPCID.DesertDjinn);

		public static bool[] Slime = Group(nameof(Slime), "Slimes and other living goo.",
			NPCID.BlueSlime, NPCID.MotherSlime, NPCID.KingSlime, NPCID.LavaSlime, NPCID.DungeonSlime, NPCID.CorruptSlime, NPCID.Slimer, NPCID.IlluminantSlime, NPCID.ToxicSludge,
			NPCID.IceSlime, NPCID.Crimslime, NPCID.SpikedIceSlime, NPCID.SpikedJungleSlime, NPCID.UmbrellaSlime, NPCID.RainbowSlime, NPCID.SlimeMasked, NPCID.SlimeRibbonWhite,
			NPCID.SlimeRibbonYellow, NPCID.SlimeRibbonGreen, NPCID.SlimeRibbonRed, NPCID.SlimeSpiked, NPCID.SandSlime, NPCID.WindyBalloon, NPCID.QueenSlimeBoss, NPCID.QueenSlimeMinionBlue,
			NPCID.QueenSlimeMinionPink, NPCID.QueenSlimeMinionPurple, NPCID.GoldenSlime, NPCID.ShimmerSlime);

		public static bool[] Insect = Group(nameof(Insect), "Insects, spiders, scorpions and the like.",
			NPCID.Hornet, NPCID.HornetFatty, NPCID.HornetHoney, NPCID.HornetLeafy, NPCID.HornetSpikey, NPCID.HornetStingy, NPCID.MossHornet, NPCID.Bee, NPCID.BeeSmall, NPCID.QueenBee,
			NPCID.Antlion, NPCID.WalkingAntlion, NPCID.FlyingAntlion, NPCID.LarvaeAntlion, NPCID.GiantWalkingAntlion, NPCID.GiantFlyingAntlion, NPCID.BlackRecluse, NPCID.BlackRecluseWall,
			NPCID.WallCreeper, NPCID.WallCreeperWall, NPCID.JungleCreeper, NPCID.JungleCreeperWall, NPCID.BloodCrawler, NPCID.BloodCrawlerWall, NPCID.DesertScorpionWalk, NPCID.DesertScorpionWall,
			NPCID.Moth, NPCID.Derpling, NPCID.CochinealBeetle, NPCID.CyanBeetle, NPCID.LacBeetle, NPCID.MushiLadybug, NPCID.Mothron, NPCID.MothronSpawn, NPCID.DD2LightningBugT3,
			NPCID.StardustSpiderBig, NPCID.StardustSpiderSmall, NPCID.VortexHornetQueen, NPCID.VortexHornet, NPCID.VortexLarva);

		public static bool[] Plant = Group(nameof(Plant), "Plants, trees, pumpkins and mushrooms that walk or bite.",
			NPCID.ManEater, NPCID.Snatcher, NPCID.AngryTrapper, NPCID.Plantera, NPCID.PlanterasHook, NPCID.PlanterasTentacle, NPCID.FungiBulb, NPCID.GiantFungiBulb, NPCID.AnomuraFungus,
			NPCID.FungoFish, NPCID.MushiLadybug, NPCID.ZombieMushroom, NPCID.ZombieMushroomHat, NPCID.SporeBat, NPCID.SporeSkeleton, NPCID.HoppinJack, NPCID.MourningWood, NPCID.Splinterling,
			NPCID.Pumpking, NPCID.PumpkingBlade, NPCID.Everscream, NPCID.Tumbleweed, NPCID.Dandelion);

		public static bool[] Beast = Group(nameof(Beast), "Animals and monsters of flesh and blood that are nobody's soldier.",
			NPCID.GiantWormHead, NPCID.GiantWormBody, NPCID.GiantWormTail, NPCID.DiggerHead, NPCID.DiggerBody, NPCID.DiggerTail, NPCID.DuneSplicerHead, NPCID.DuneSplicerBody, NPCID.DuneSplicerTail,
			NPCID.TombCrawlerHead, NPCID.TombCrawlerBody, NPCID.TombCrawlerTail, NPCID.WyvernHead, NPCID.WyvernLegs, NPCID.WyvernBody, NPCID.WyvernBody2, NPCID.WyvernBody3, NPCID.WyvernTail,
			NPCID.CaveBat, NPCID.JungleBat, NPCID.Hellbat, NPCID.GiantBat, NPCID.IlluminantBat, NPCID.IceBat, NPCID.Lavabat, NPCID.GiantFlyingFox, NPCID.SporeBat,
			NPCID.Piranha, NPCID.Shark, NPCID.Crab, NPCID.AnglerFish, NPCID.Arapaima, NPCID.SeaSnail, NPCID.Squid, NPCID.FlyingFish, NPCID.BloodFeeder, NPCID.FungoFish, NPCID.EyeballFlyingFish,
			NPCID.BlueJellyfish, NPCID.PinkJellyfish, NPCID.GreenJellyfish, NPCID.BloodJelly, NPCID.SandShark, NPCID.SandsharkCorrupt, NPCID.SandsharkCrimson, NPCID.SandsharkHallow,
			NPCID.DukeFishron, NPCID.Sharkron, NPCID.Sharkron2, NPCID.Vulture, NPCID.Raven, NPCID.Parrot, NPCID.Harpy, NPCID.FlyingSnake, NPCID.Wolf, NPCID.Werewolf, NPCID.Hellhound, NPCID.Unicorn,
			NPCID.GiantTortoise, NPCID.IceTortoise, NPCID.SnowFlinx, NPCID.Yeti, NPCID.Deerclops, NPCID.PigronCorruption, NPCID.PigronHallow, NPCID.PigronCrimson, NPCID.Herpling, NPCID.Gastropod,
			NPCID.DesertBeast, NPCID.Crawdad, NPCID.Crawdad2, NPCID.GiantShelly, NPCID.GiantShelly2, NPCID.Salamander, NPCID.Salamander2, NPCID.Salamander3, NPCID.Salamander4, NPCID.Salamander5,
			NPCID.Salamander6, NPCID.Salamander7, NPCID.Salamander8, NPCID.Salamander9, NPCID.CorruptBunny, NPCID.CrimsonBunny, NPCID.CorruptGoldfish, NPCID.CrimsonGoldfish, NPCID.CorruptPenguin,
			NPCID.CrimsonPenguin, NPCID.Scutlix, NPCID.DD2Betsy, NPCID.DD2WyvernT1, NPCID.DD2WyvernT2, NPCID.DD2WyvernT3, NPCID.DD2DrakinT2, NPCID.DD2DrakinT3, NPCID.DD2WitherBeastT2,
			NPCID.DD2WitherBeastT3);

		public static bool[] Demon = Group(nameof(Demon), "The Underworld's people, the Wall of Flesh, and the demons a Blood Moon or a feast brings.",
			NPCID.FireImp, NPCID.Demon, NPCID.VoodooDemon, NPCID.RedDevil, NPCID.DemonTaxCollector, NPCID.WallofFlesh, NPCID.WallofFleshEye, NPCID.TheHungry, NPCID.TheHungryII, NPCID.LeechHead,
			NPCID.LeechBody, NPCID.LeechTail, NPCID.Krampus, NPCID.BloodNautilus, NPCID.BloodSquid, NPCID.BloodEelHead, NPCID.BloodEelBody, NPCID.BloodEelTail);

		public static bool[] Construct = Group(nameof(Construct), "Lifeless matter made to move: stone, ice, snow, armor, weapons, chests and toys. No machines among them.",
			NPCID.MeteorHead, NPCID.CursedHammer, NPCID.EnchantedSword, NPCID.CrimsonAxe, NPCID.PossessedArmor, NPCID.SnowmanGangsta, NPCID.MisterStabby, NPCID.SnowBalla, NPCID.IceElemental,
			NPCID.IceGolem, NPCID.IceQueen, NPCID.Flocko, NPCID.Golem, NPCID.GolemHead, NPCID.GolemFistLeft, NPCID.GolemFistRight, NPCID.GolemHeadFree, NPCID.GraniteGolem, NPCID.GraniteFlyer,
			NPCID.RockGolem, NPCID.SandElemental, NPCID.Scarecrow1, NPCID.Scarecrow2, NPCID.Scarecrow3, NPCID.Scarecrow4, NPCID.Scarecrow5, NPCID.Scarecrow6, NPCID.Scarecrow7, NPCID.Scarecrow8,
			NPCID.Scarecrow9, NPCID.Scarecrow10, NPCID.GingerbreadMan, NPCID.Nutcracker, NPCID.NutcrackerSpinning, NPCID.Mimic, NPCID.PresentMimic, NPCID.IceMimic, NPCID.BigMimicCorruption,
			NPCID.BigMimicCrimson, NPCID.BigMimicHallow, NPCID.BigMimicJungle, NPCID.SolarCorite);

		/// <summary>Whether a type is in a set (out of range: no).</summary>
		private static bool In(bool[] set, int type) => type > NPCID.None && type < set.Length && set[type];

		/// <summary>Every group a type is in.</summary>
		public static EnemyGroup GroupsOf(int type) {
			if (type <= NPCID.None || type >= Mechanical.Length) {
				return EnemyGroup.None;
			}
			EnemyGroup all = EnemyGroup.None;
			all |= Mechanical[type] ? EnemyGroup.Mech : 0;
			all |= IsUndeadType(type) ? EnemyGroup.Undead : 0;
			all |= Spirit[type] ? EnemyGroup.Spirit : 0;
			all |= Naga[type] ? EnemyGroup.Naga : 0;
			all |= CogCultist[type] ? EnemyGroup.CogCultist : 0;
			all |= Slime[type] ? EnemyGroup.Slime : 0;
			all |= Insect[type] ? EnemyGroup.Insect : 0;
			all |= Plant[type] ? EnemyGroup.Plant : 0;
			all |= Beast[type] ? EnemyGroup.Beast : 0;
			all |= Demon[type] ? EnemyGroup.Demon : 0;
			all |= Construct[type] ? EnemyGroup.Construct : 0;
			return all;
		}

		/// <summary>Whether an enemy is in a group (or in any of several).</summary>
		public static bool Is(NPC npc, EnemyGroup group) => (GroupsOf(npc.type) & group) != 0;

		// ---- what an attack is made of ----------------------------------------------------------------------------------------------------------------------------------

		private static bool[] Shots(string name, string what, params int[] vanilla) {
			return ProjectileID.Sets.Factory.CreateNamedSet("Cogpunk", name).Description(what).RegisterBoolSet(false, vanilla);
		}

		private static bool[] Blades(string name, string what, params int[] vanilla) {
			return ItemID.Sets.Factory.CreateNamedSet("Cogpunk", name).Description(what).RegisterBoolSet(false, vanilla);
		}

		/// <summary>Lightning and electricity: machines take more from it (<see cref="Combat.Elements"/>), and it shocks whoever it hits, enemy or player (<c>Content/Electric/Shocked</c>). Set in the
		/// projectile's <c>SetStaticDefaults</c>. Vanilla's: everything whose own dust is electricity (decompiled, dust 226) or that is lightning by name, the players' and the enemies'.</summary>
		public static bool[] ElectricShot = Shots(nameof(ElectricShot), "Projectiles of lightning or electricity: machines take more damage from them.",
			ProjectileID.MagnetSphereBall, ProjectileID.MagnetSphereBolt, ProjectileID.ElectrosphereMissile, ProjectileID.Electrosphere, ProjectileID.InfluxWaver, ProjectileID.ThunderSpear,
			ProjectileID.ThunderSpearShot, ProjectileID.ThunderStaffShot, ProjectileID.DD2LightningAuraT1, ProjectileID.DD2LightningAuraT2, ProjectileID.DD2LightningAuraT3, ProjectileID.ZapinatorLaser,
			ProjectileID.ChargedBlasterOrb, ProjectileID.ChargedBlasterCannon, ProjectileID.ChargedBlasterLaser,
			ProjectileID.DD2LightningBugZap, ProjectileID.GigaZapperSpear, ProjectileID.MartianTurretBolt, ProjectileID.CultistBossLightningOrb, ProjectileID.CultistBossLightningOrbArc,
			ProjectileID.VortexLightning, ProjectileID.VortexVortexLightning);

		/// <summary>Weapons whose own blade is electric (their shots are <see cref="ElectricShot"/>'s).</summary>
		public static bool[] ElectricBlade = Blades(nameof(ElectricBlade), "Weapons whose own swing is electric: machines take more damage from it.", ItemID.InfluxWaver);

		/// <summary>Enemies whose very touch is electric (0.88.0). Those that are so only at times say when: <see cref="Combat.ElectricCharge.LiveWhile"/>.</summary>
		public static bool[] ElectricTouch = Group(nameof(ElectricTouch), "Enemies whose touch is electric: it shocks the player it hurts.", NPCID.DD2LightningBugT3);

		/// <summary>Blessed and hallowed: the undead take more from it, as from the mod's own <see cref="Combat.HolyDamageClass"/>. The Empress of Light's are among them: she cleanses the land
		/// in the Hallow's name (her Bestiary entry). The Paladin's Hammer is not: half of its blow is a holy strike of its own (<c>Content/Dungeon/Weapons/PaladinsHammer</c>).</summary>
		public static bool[] HolyShot = Shots(nameof(HolyShot), "Holy projectiles: the undead take more damage from them.",
			ProjectileID.HolyWater, ProjectileID.HolyArrow, ProjectileID.HallowStar, ProjectileID.Gungnir, ProjectileID.LightDisc, ProjectileID.LightBeam, ProjectileID.RainbowRodBullet,
			ProjectileID.HallowJoustingLance, ProjectileID.Excalibur, ProjectileID.TrueExcalibur, ProjectileID.RainbowWhip, ProjectileID.PiercingStarlight,
			ProjectileID.FairyQueenMagicItemShot, ProjectileID.FairyQueenRangedItemShot, ProjectileID.EmpressBlade);

		public static bool[] HolyBlade = Blades(nameof(HolyBlade), "Weapons whose own swing is holy: the undead take more damage from it.",
			ItemID.Excalibur, ItemID.TrueExcalibur, ItemID.Pwnhammer);

		/// <summary>Flame itself (0.90.0): whoever is wet takes less from it (<see cref="Combat.Elements"/>). Vanilla's: what sets fire to what it hits (decompiled <c>Projectile.StatusNPC</c>: On Fire!,
		/// Hellfire, Cursed Inferno, Shadowflame, Daybreak) and is flame to look at, and the fires that only explode (Hellfire Arrows, meteors, the Hellwing Bow's bats); the enemies' and the traps', too.
		/// A blade that merely gives a burn (the Dark Lance) is not; its burn is (<see cref="Burn"/>).</summary>
		public static bool[] FireShot = Shots(nameof(FireShot), "Projectiles of flame: wet enemies take less damage from them.",
			ProjectileID.FireArrow, ProjectileID.HellfireArrow, ProjectileID.CursedArrow, ProjectileID.CursedBullet, ProjectileID.CursedDart, ProjectileID.CursedDartFlame, ProjectileID.ShadowFlameArrow, ProjectileID.Hellwing, ProjectileID.DD2PhoenixBowShot,
			ProjectileID.Flames, ProjectileID.Flare, ProjectileID.BlueFlare, ProjectileID.SpelunkerFlare, ProjectileID.CursedFlare, ProjectileID.RainbowFlare, ProjectileID.ShimmerFlare, ProjectileID.FlamingJack,
			ProjectileID.MolotovCocktail, ProjectileID.MolotovFire, ProjectileID.MolotovFire2, ProjectileID.MolotovFire3,
			ProjectileID.BallofFire, ProjectileID.Flamelash, ProjectileID.CursedFlameFriendly, ProjectileID.ClingerStaff, ProjectileID.InfernoFriendlyBolt, ProjectileID.InfernoFriendlyBlast, ProjectileID.ShadowFlame, ProjectileID.WandOfSparkingSpark, ProjectileID.Spark,
			ProjectileID.Meteor1, ProjectileID.Meteor2, ProjectileID.Meteor3,
			ProjectileID.Flamarang, ProjectileID.Sunfury, ProjectileID.FlamingMace, ProjectileID.Cascade, ProjectileID.HelFire, ProjectileID.ShadowFlameKnife, ProjectileID.Volcano, ProjectileID.SolarWhipSword, ProjectileID.SolarWhipSwordExplosion, ProjectileID.Daybreak,
			ProjectileID.DaybreakExplosion, ProjectileID.SolarCounter,
			ProjectileID.ImpFireball, ProjectileID.FireWhip, ProjectileID.FireWhipProj, ProjectileID.DD2FlameBurstTowerT1Shot, ProjectileID.DD2FlameBurstTowerT2Shot, ProjectileID.DD2FlameBurstTowerT3Shot,
			ProjectileID.FlyingImp, ProjectileID.DD2FlameBurstTowerT1, ProjectileID.DD2FlameBurstTowerT2, ProjectileID.DD2FlameBurstTowerT3, ProjectileID.DD2PhoenixBow,       // who shoots it, for their weapons' tooltips
			ProjectileID.FlamethrowerTrap, ProjectileID.FlamesTrap, ProjectileID.FlamingArrow, ProjectileID.CursedFlameHostile, ProjectileID.EyeFire, ProjectileID.Fireball, ProjectileID.InfernoHostileBolt, ProjectileID.InfernoHostileBlast, ProjectileID.Shadowflames,
			ProjectileID.FlamingWood, ProjectileID.GreekFire1, ProjectileID.GreekFire2, ProjectileID.GreekFire3, ProjectileID.FlamingScythe, ProjectileID.CultistBossFireBall, ProjectileID.CultistBossFireBallClone, ProjectileID.DD2BetsyFireball, ProjectileID.DD2BetsyFlameBreath);

		/// <summary>Water (0.91.0, user: "yes water weapons should make enemies wet"): whoever it hurts is wet for a while (<see cref="Combat.Elements.Drench"/>), and then takes more from electricity and
		/// less from fire. It is no element: Holy Water is holy, and wets. Vanilla's: the Water Gun's, which wets by itself and longer, the watery spells, Duke Fishron's weapons (the Tsunami's arrows are
		/// just arrows), what the wet rockets and the Wet Bomb are, and the thrown waters. Last, what sheds it without hurting anybody, for its weapon's tooltip.</summary>
		public static bool[] WaterShot = Shots(nameof(WaterShot), "Projectiles of water: they leave whoever they hit wet.",
			ProjectileID.WaterGun, ProjectileID.WaterStream, ProjectileID.WaterBolt, ProjectileID.RainFriendly, ProjectileID.Bubble, ProjectileID.Typhoon, ProjectileID.Flairon, ProjectileID.FlaironBubble,
			ProjectileID.MiniSharkron, ProjectileID.WetRocket, ProjectileID.WetGrenade, ProjectileID.WetMine, ProjectileID.WetSnowmanRocket, ProjectileID.WetBomb, ProjectileID.HolyWater,
			ProjectileID.UnholyWater, ProjectileID.BloodWater,
			ProjectileID.RainCloudMoving, ProjectileID.RainCloudRaining, ProjectileID.Tempest);

		/// <summary>Weapons whose own blade burns. One that does so only at times says when (<see cref="Combat.IElementAtTimes"/>).</summary>
		public static bool[] FireBlade = Blades(nameof(FireBlade), "Weapons whose own swing is fire: wet enemies take less damage from it.",
			ItemID.FieryGreatsword, ItemID.DD2SquireDemonSword, ItemID.MoltenPickaxe, ItemID.MoltenHamaxe, ItemID.WaffleIron);
	}
}
