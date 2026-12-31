using System;
using System.Collections.Generic;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// An item a node takes from the inventory when it is unlocked: any item that <see cref="Matches"/>, up to <see
	/// cref="Count"/> in all.
	/// </summary>
	public sealed class ResearchItemCost
	{
		public readonly Func<Item, bool> Matches;
		public readonly int Count;
		public readonly string LabelKey;                      // Mods.Cogpunk.Research.Costs.<LabelKey>, "{0}" = Count
		/// <summary>
		/// <see cref="Count"/> different kinds, one of each: the first kinds met left to right, top to bottom, one item
		/// taken from each.
		/// </summary>
		public readonly bool Distinct;
		private readonly string doublesAfter;

		public ResearchItemCost(Func<Item, bool> matches, int count, string labelKey, bool distinct = false, string doublesAfter = null) {
			Matches = matches;
			Count = count;
			LabelKey = labelKey;
			Distinct = distinct;
			this.doublesAfter = doublesAfter;
		}

		public int RequiredCount(ResearchPlayer player) => doublesAfter != null && player.Has(doublesAfter) ? Count * 2 : Count;
	}

	/// <summary>
	/// One node of the research tree. Shown at (<see cref="Column"/>, <see cref="Row"/>) with
	/// an item's sprite as its icon (<see cref="IconItem"/>); its name and text are
	/// <c>Mods.Cogpunk.Research.Nodes.&lt;Name&gt;.DisplayName / Description</c>. Unlocked once, for good, per
	/// player, when everything it asks for is met: its <see cref="Cost"/> in knowledge points, the nodes it <see
	/// cref="Requires"/>, its <see cref="Condition"/> (a step in the world) and its <see cref="Items"/> (taken from
	/// the inventory). It may be hidden until <see cref="Reveal"/> holds ("secret" nodes; once seen, it stays). It
	/// gives a <see cref="Passive"/> bonus (every tick while unlocked) and/or unlocks the recipes of <see
	/// cref="Recipes"/> (locked until then: <see cref="ResearchRecipes"/>). Lines are drawn only to the nodes in
	/// <see cref="Links"/>.
	/// </summary>
	public sealed class ResearchNode
	{
		public string Name { get; init; }
		public int Column { get; init; }
		public int Row { get; init; }
		public ResearchBranch Branch { get; init; }
		public int Cost { get; init; }
		public int IconItem { get; init; }
		public string[] Requires { get; init; } = Array.Empty<string>();
		public string[] Links { get; init; } = Array.Empty<string>();
		public ResearchItemCost[] Items { get; init; } = Array.Empty<ResearchItemCost>();
		/// <summary>A step the player must have made (null: none). <see cref="ConditionText"/> describes it with its progress.</summary>
		public Func<Player, bool> Condition { get; init; }
		public Func<Player, string> ConditionText { get; init; }
		/// <summary>Hidden until this holds for the player (null: always shown).</summary>
		public Func<Player, bool> Reveal { get; init; }
		/// <summary>Applied every tick while unlocked (ModPlayer.PostUpdateEquips, every side).</summary>
		public Action<Player> Passive { get; init; }
		public int[] Recipes { get; init; } = Array.Empty<int>();
		/// <summary>An item it gives, once a character (0: none): it is in their bags as soon as there is room for it (<see cref="ResearchPlayer"/>), also for whoever had
		/// the node before it gave anything.</summary>
		public int Reward { get; init; }
		private string rewardKey;
		/// <summary>What a character's save remembers once they have it: node and item, so a node that comes to give something else gives that too.</summary>
		public string RewardKey => rewardKey ??= Name + ">" + ItemID.Search.GetName(Reward);
		/// <summary>
		/// A secret shown as a question mark before <see cref="Reveal"/> holds; other secrets don't show at all until
		/// then.
		/// </summary>
		public bool Teaser { get; init; }
		/// <summary>
		/// The hint a <see cref="Teaser"/> gives while it is a question mark:
		/// <c>Mods.Cogpunk.Research.Hints.&lt;key&gt;</c> (null: the general ).
		/// </summary>
		public string TeaserHint { get; init; }
		/// <summary>A progress line under a teaser's hint; null: none.</summary>
		public Func<Player, string> TeaserProgress { get; init; }
		public int Tab { get; init; }
		/// <summary>For Artifacts nodes, the item type whose tree contains this record or upgrade.</summary>
		public int ArtifactItemType { get; init; }
		/// <summary>A Fundamental Stone glyph (an index into <c>FundamentalRunes.png</c>) drawn as the icon instead of an item
		/// (the Mystery of the Past's sigils); -1: <see cref="IconItem"/>.</summary>
		public int IconGlyph { get; init; } = -1;
		/// <summary>
		/// A texture of its own drawn as the icon (an asset path, 2x art, up to 32 x 32 game px), instead of an item;
		/// null: <see cref="IconItem"/> or <see cref="IconGlyph"/>.
		/// </summary>
		public string IconTexture { get; init; }
		/// <summary>
		/// Money it takes, in copper: paid like a purchase, from the inventory and the banks (vanilla's
		/// <c>Player.BuyItem</c>); 0: none.
		/// </summary>
		public long Coins { get; init; }

		/// <summary>A discovery filled in by the game and displayed as unlocked.</summary>
		public bool Record { get; init; }
		/// <summary>
		/// A secret quest finished (0.16.0, user: "completed secret quests should get a green checked mark on the node"): the
		/// node shows a green check and its tooltip says so; null: not a quest.
		/// </summary>
		public Func<bool> Completed { get; init; }
		/// <summary>A secret quest that can never be finished in this world any more (0.74.0, the Gluttonous Snail's): its icon dims under a
		/// red cross and its tooltip says so; null: it can't fail.</summary>
		public Func<bool> Failed { get; init; }
		/// <summary>A line its tooltip shows once it is had (a quest's progress: "Last seen at: ..."); null or an empty string: none.</summary>
		public Func<Player, string> StatusText { get; init; }
		public bool IsArtifactRecord => Record && Tab == ResearchNodes.ArtifactsTab;

		/// <summary>Index in <see cref="ResearchNodes.All"/> (the sync bit).</summary>
		public int Index { get; internal set; }

		public LocalizedText DisplayName => IsArtifactRecord ? Lang.GetItemName(IconItem) : Language.GetText("Mods.Cogpunk.Research.Nodes." + Name + ".DisplayName");
		public LocalizedText Description => IsArtifactRecord ? Language.GetText("Mods.Cogpunk.Artifacts.Lore." + Name)
			: Language.GetText("Mods.Cogpunk.Research.Nodes." + Name + ".Description");
	}

	public enum ResearchBranch { None, Cactus, Gems, Economics, Sparks, Exploration, Combat, Utility, Alchemy, Skill }

	/// <summary>
	/// The research tree's nodes, registered in a fixed order: a node's index is its sync bit, so the order must be
	/// the same on every side (it is: this list). Saved by name.
	/// </summary>
	public sealed class ResearchNodes : ModSystem
	{
		public const string TheBasics = "TheBasics", MineAndCraft = "MineAndCraft", Jogger = "Jogger", Cogpunker = "Cogpunker",
			GemPower = "GemPower", InACaveWithScraps = "InACaveWithScraps", HitTheJoints = "HitTheJoints",
			CausesAutism = "CausesAutism", Squire = "Squire", JustTheTip = "JustTheTip", BundleUp = "BundleUp",
			BringAKnife = "BringAKnife", TriggerFinger = "TriggerFinger", DilatedPupils = "DilatedPupils",
			Slimed = "Slimed", Calcified = "Calcified",
			Transmute = "Transmute", AlchemyInitiate = "AlchemyInitiate", FulfillingConcoction = "FulfillingConcoction", EfficientFuel = "EfficientFuel",
			Reconstructed = "Reconstructed", Seasoning = "Seasoning", ProperMeal = "ProperMeal", GreenIsGood = "GreenIsGood",
			GreenDiamond = "GreenDiamond", MadScience = "MadScience",
			SigilFleur = "SigilFleur", SigilSun = "SigilSun", SigilMountain = "SigilMountain", SigilCross = "SigilCross", SigilWave = "SigilWave",
			Rgbt = "Rgbt",
			LaceUp = "LaceUp", UnholyCarpentry = "UnholyCarpentry", BadLuckProtection = "BadLuckProtection",
			CrateExpectations = "CrateExpectations", WhoIsHe = "WhoIsHe",
			PassiveIncome = "PassiveIncome", Twinkling = "Twinkling", YouBrokeIt = "YouBrokeIt", BuildTerraria2 = "BuildTerraria2",
			UsefullPets = "UsefullPets", ArmorPlus = "ArmorPlus",
			XRay = "XRay", DrillerPlus = "DrillerPlus", PreHardmodeDrill = "PreHardmodeDrill",
			CanOpener = "CanOpener",
			Sparkling = "Sparkling", BetterSparks = "BetterSparks", InducedCombustion = "InducedCombustion",
			Consumerism = "Consumerism", RealEstateSpeculation = "RealEstateSpeculation", FreeMarket = "FreeMarket",
			WerewolfOfWallstreet = "WerewolfOfWallstreet",
			RestInPeace = "RestInPeace", ThatsPunk = "ThatsPunk";
		public const string Superhot = "Superhot", Frontliner = "Frontliner", Backliner = "Backliner", LooseWires = "LooseWires";
		// 0.41.0 (user, 2026-12-15): the third path of the Mechanist's fork ("add a new node to the mechanist bifurcation (the
		// melee/ranged bifurcation) called "builder" ... Now picking any of the bifurcation option should lock the others"): its effects
		// live in Mechanist.Summons (BuilderPlayer, MechanistSummons, BuilderTag, BuilderMinionSlots)
		public const string Builder = "Builder";
		public const int MechanistPathBars = 10;             // each path's 10 Demonite or Crimtane Bars (no longer doubled: the others seal)
		/// <summary>0.71.0 (user, 2026-12-24): "make so instead of the steam dash the yeager node should unlock a parry mechanic"; saved as
		/// "SteamDash" until then (<see cref="ResearchPlayer.LoadData"/> renames it).</summary>
		public const string Parry = "Parry";
		public const string StopRightThere = "StopRightThere";
		public const string AManOfPrinciples = "AManOfPrinciples";
		public const string EliteSlayer = "EliteSlayer";
		public const string TheCogWays = "TheCogWays";
		// 0.86.0 (user, 2026-12-28): Pyromania.cs
		public const string Pyromania = "Pyromania";
		public const int PyromaniaTicks = 90;                 // "makes so fire burn effects last longer (+1.5 seconds)"
		// 0.89.0 (user, 2026-12-29): "defeating all mech bosses reveal a new secret node called "very cog, very punk" that costs 4 knowledge points and unlocks the cogpunk artifact accessory slot"
		// (Equipment.CogpunkAccessorySlot)
		public const string VeryCogVeryPunk = "VeryCogVeryPunk";
		public const int VeryCogVeryPunkCost = 4;
		public const string CulturalTreasure = "CulturalTreasure", TarTyrantQuest = "TarTyrantQuest";
		public const string WellPreserved = "WellPreserved";
		// 0.63.0: the pre-Hardmode secret quest "Umbuzeiro Sagrado" (Secrets.Umbuzeiro)
		public const string UmbuzeiroSagrado = "UmbuzeiroSagrado";
		// 0.66.0: the secret quest "Shes Mocking You!" (Secrets.Witch)
		public const string ShesMockingYou = "ShesMockingYou";
		public const string TrioParadaDura = "TrioParadaDura";
		// 0.38.0: the second Wanted quest (Secrets.Wanted.EmperorScorpionQuest) and the node its end reveals (DosePoison)
		public const string WantedEmperorScorpion = "WantedEmperorScorpion", TheDoseMakesThePoison = "TheDoseMakesThePoison";
		public const string WantedWhiteFang = "WantedWhiteFang";
		public const string WantedDeadManWalking = "WantedDeadManWalking", YouAreDeadLiterally = "YouAreDeadLiterally";
		public const int UndeadCritBonus = 5;
		public const int TheDoseMakesThePoisonCost = 2;        // "costs 2 knowledge points"
		// 0.29.0: the first secret quest chain, part one (Secrets.RatThief.RatQuestSystem); part two, The King, since 0.67.0
		// (Secrets.RatFever.RatFeverInvasion)
		public const string LootStolen = "LootStolen", TheKing = "TheKing";
		public const string GluttonousSnail = "GluttonousSnail";   // 0.73.0 (Secrets.GrottoGarden.GluttonousSnailSystem)
		// 0.102.0 (user, 2026-12-31): the Fundamental Ruins' secret quest (Secrets.PuzzlingAltar), and the node its end reveals (RareFind)
		public const string PuzzlingAltar = "PuzzlingAltar", KnowledgeLostInTime = "KnowledgeLostInTime";
		public const int KnowledgeLostInTimeCost = 3;          // "costs 3 knowledge points"
		public const string CurrentAffairs = "CurrentAffairs";  // 0.102.0 (user, same day): the Hellish Data Center's secret quest (HellDataCenter.Vault.CoilVault)
		public const string Manamaxxing = "Manamaxxing";
		public const string GoldenHour = "GoldenHour";
		// Usurper (ResearchUsurper): periodically releases a bee in combat after the Queen Bee
		public const string Usurper = "Usurper";
		// 0.34.0: the Jade Coin chain's second half (Summons.JadeSpirit, Summons.JadeNova). The menagerie is saved as "JadeMenagerie2":
		// "JadeMenagerie" is a node retired in 0.19.0 whose point is refunded whenever a character loads (ResearchPlayer).
		public const string HealingProperties = "HealingProperties", JadeLoong = "JadeLoong", JadeBehemoth = "JadeBehemoth",
			JadeNova = "JadeNova", JadeMenagerie = "JadeMenagerie2";
		public const int HealingPropertiesRegen = 1;               // "the bonus increases in +1 for every summon level"
		public const int HealingPropertiesJade = 25, HealingPropertiesShards = 15;   // "costs jade + cristal shards" (my amounts)
		public const int JadeForkCost = 2, JadeForkSouls = 10;     // "costs 2 knowledge points and soul of might" / "of vision" (10: mine)
		public const int JadeNovaCost = 2, JadeNovaEctoplasm = 10; // "costs 2 knowledge points and ectoplasm" (10: mine)
		public const int JadeNovaCooldownTicks = 120 * 60;          // "it should have a 120 seconds cooldown"
		public const float MenagerieBonus = 0.75f;             // 0.92.0: for each different form out (four of them: x4), so the finished chain keeps up with the Lunar Fragments' own weapons
		public const int JadeMenagerieCost = 3, JadeMenagerieFragments = 20;   // "costs 3 knowledge points and stardust fragments" (20: mine)
		public const int UsurperBeeDamage = 11;                // "the bee should deal 11 base damage and scale with any damage type"
		public const int UsurperIntervalTicks = 90;            // 1.5 seconds at 60 ticks per second
		public const int UsurperCombatTicks = 180;             // my call: "in combat" = a hit dealt or taken in the last 3 s
		// 0.18.0: the Jade Cursed Glaives' artifact chain (Bosses.Jadey.Weapons.JadeGlaiveResearch)
		public const string Lapidate = "Lapidate", ThrowProficiency = "ThrowProficiency", JadeTreatment = "JadeTreatment",
			FellEnergy = "FellEnergy", FellLink = "FellLink";
		public const float LapidateBonus = 0.20f;              // "the weapon deals 20% more damage to petrified enemies"
		public const float ThrowProficiencyBonus = 0.20f;      // "increases damage for the right mouse click throw attack by 20%"
		public const int JadeTreatmentHeal = 5, JadeTreatmentKillHeal = 10;   // "heals 5 health per hit on petrified enemies, and heals 10 if it kills a petrified enemy"
		// 0.36.0: the Jade Cursed Glaives' last nodes (Bosses.Jadey.Weapons.JadeGlaiveResearch): a fork ("the player can only choose
		// one and the other gets locked forever") and the node past it
		public const string JadeDemonGlaive = "JadeDemonGlaive", FellflameGlaive = "FellflameGlaive", CurseOfTheFellOmen = "CurseOfTheFellOmen";
		public const int GlaiveForkCost = 2, GlaiveForkEctoplasm = 10;   // "costs 2 knowledge points and ectoplasm" (10: mine, the Jade Nova's)
		public const int FellOmenCost = 3, FellOmenFragments = 20;       // "costs 3 knowledge points and solar fragments" (20: mine, the Menagerie's)
		public const string BlindSpot = "BlindSpot", ThatHitTheSpot = "ThatHitTheSpot", SharedHonor = "SharedHonor",
			BadCop = "BadCop", GoodCop = "GoodCop", ShiningStar = "ShiningStar", StarPlatinum = "StarPlatinum";
		public const string GhedalariMaskShiny = "GhedalariMaskShiny", GhedalariMaskWarming = "GhedalariMaskWarming",
			GhedalariMaskUplifting = "GhedalariMaskUplifting", GhedalariMaskWarding = "GhedalariMaskWarding",
			GhedalariMaskPeacefull = "GhedalariMaskPeacefull", GhedalariMaskChaotic = "GhedalariMaskChaotic";
		// 0.19.0: the Jade Coin's artifact chain (Summons.JadeSpirit.StagesFor, JadeSpirit.GreenTarget) and its quest (Coghaven.MakeAWishSystem)
		public const string Jademancy1 = "Jademancy1", Jademancy2 = "Jademancy2", GreenTarget = "GreenTarget", MakeAWish = "MakeAWish";
		// 0.22.0: Buffet (ResearchBuffet): hidden until every buff station is around the player; station buffs survive death
		public const string Buffet = "Buffet";
		public const int BuffetCost = 3;                       // "it should cost 3 research points"
		public const int Jademancy1Jade = 10, GreenTargetJade = 20, Jademancy2Jade = 20, Jademancy2Bones = 25;
		// 0.65.0 (user, 2026-12-23): the Mechactus Core's chain. Only the mech gets any of it (Bosses.Mechactus.Form.MechactusCoreChain:
		// "all the core node effects should be aplyed to the transformation and are not for the player to keep"). The effects' numbers
		// are the user's; the item amounts are mine, and 3b, which was given no cost, takes 3a's.
		public const string CoreDuration = "MechactusExtendedDuration", CorePlates = "MechactusReinforcedPlates",
			CoreHoming = "MechactusFindTheirTarget", CorePointy = "MechactusPointy", CoreUpgraded = "MechactusUpgraded",
			CoreSpiked = "MechactusSpiked", CoreSelfDestruct = "MechactusSelfDestruction";
		public const int CoreSpikeDamagePerNode = 1;           // "every unlocked node on this artifact chain should increase spike damage by +1"
		public const int CoreDurationSeconds = 10, CoreDurationMeteorite = 10;
		public const int CorePlatesLife = 25, CorePlatesArmor = 5, CorePlatesBones = 15;
		public const int CoreForkWire = 15, CoreForkHellstone = 10;
		public const int CoreHomingNukeDamage = 90;            // "+50% damage" on the missile's 60
		public const float CoreHomingNukeRadiusTiles = 5.5f;   // "slightly bigger explosion area" (4.5 before)
		public const int CorePointyArmorPen = 10;
		public const int CoreUpgradedLife = 25, CoreUpgradedArmor = 5, CoreUpgradedWire = 20, CoreUpgradedCogs = 10;
		public const int CoreUpgradedRocketTime = 7;           // "extends rocket flying time": twice the Lightning Boots'
		public const int CoreSpikedNeedles = 6, CoreSpikedSouls = 10;
		public const double CoreSpikedBurst = 1.2;             // "increased burst damage is only 20% instead of 50%" (0.65.1)
		public const int CoreSpikedCooldownTicks = 60;         // "every burst reduces cooldown for the other attacks by 1 second"
		public const int CoreSelfDestructLife = 50, CoreSelfDestructArmor = 10, CoreSelfDestructWire = 30, CoreSelfDestructFragments = 10;
		// 0.90.0 (user, 2026-12-29): the Eternal Fruit's chain. What each does, and its numbers: Secrets.GrottoGarden.EternalFruitChain. The materials are the user's; the amounts they gave none for are mine.
		public const string Yummers = "Yummers", Glazed = "Glazed", LifeChanging = "LifeChanging", PalateCleanser = "PalateCleanser", FruitOfLife = "FruitOfLife", FruitOfDeath = "FruitOfDeath",
			FlavourExplosion = "FlavourExplosion";
		// 0.93.0 (user, 2026-12-29: "amber hammer node chain rework"): the Amber Hammer's chain, the user's own; Extinction Event's cost, too ("one of each mechanical boss soul (and the 20 amber)"), the others'
		// materials are mine. What each does, and its numbers: Secrets.WellPreserved.AmberHammerChain
		public const string QuickSet = "QuickSet", CaughtInAmber = "CaughtInAmber", FullCircle = "FullCircle", ExtinctionEvent = "ExtinctionEvent", Jadefied = "Jadefied", AmberReliquary = "AmberReliquary",
			Preserved = "Preserved";
		// The Orbullom's chain: what each does is the user's (0.95.0, 2026-12-30: "great but lets update the orbullom chain"), what it takes is mine, by its place in the chain (0.94.0: "build the artifact node chain
		// for orbullom"). Its numbers: Artifacts.Orbullom.OrbullomChain
		public const string ShootingStar = "ShootingStar", WishingStar = "WishingStar", Alignment = "Alignment", Constellation = "Constellation", BlackHole = "BlackHole", SecondSun = "SecondSun",
			CosmicRevelation = "CosmicRevelation";
		// 0.96.0, the user's own since 0.97.0 (HeadFirst is Payback now): what each does, and its numbers: Bosses.Bezorro.Items.RhinoHelmetChain
		public const string ThickSkinned = "ThickSkinned", Rhinoplasty = "Rhinoplasty", HeadFirst = "HeadFirst", Beetlemania = "Beetlemania", Kabuto = "Kabuto", Juggernaut = "Juggernaut", Stampede = "Stampede";
		public const int RhinoMight = 5, RhinoChlorophyte = 10, RhinoShells = 1, RhinoEctoplasm = 10, RhinoForkCost = 2, RhinoHusks = 8, RhinoLastCost = 3, RhinoLastFragments = 20;
		// 0.99.0 (user, 2026-12-30: "build the node chain for the salamancer artifact"), the user's own since 0.100.0 (what they take is mine). What each does, and its numbers: DisposalFacility.Scales.ScalesChain
		public const string GeigerCounter = "GeigerCounter", Decontamination = "Decontamination", ChainReaction = "ChainReaction", HotZone = "HotZone", CriticalMass = "CriticalMass", HalfLife = "HalfLife", OmegaRay = "OmegaRay";
		public const int ScalesChlorophyte = 10, ScalesEctoplasm = 10, ScalesLifeFruit = 3, ScalesHusks = 8, ScalesForkCost = 2, ScalesCells = 5, ScalesLastCost = 3, ScalesFragments = 20;
		public const int OrbMeteorite = 10, OrbCrystals = 15, OrbSight = 5, OrbForkCost = 2, OrbForkEctoplasm = 10, OrbLastCost = 3, OrbLastFragments = 20;
		public const int HammerFossils = 15, HammerSouls = 5, HammerForkCost = 2, HammerForkEctoplasm = 10, HammerForkJade = 15, HammerLastCost = 3, HammerLastFragments = 20;
		public const int GlazedHoney = 5, LifeChangingBones = 15, PalateSouls = 10, FruitForkBars = 10, FlavourExplosionCost = 1, FlavourExplosionFragments = 10;
		public const float GreenTargetBonus = 0.50f;           // "jade summons deal 50% more damage to petrified enemies"
		public const int ManamaxxingMana = 200;               // "reveals after the player reaches 200 max mana"
		public const int ManamaxxingBonus = 20;               // "increase the mana restored by mana potions in 20"
		public const float EliteSlayerBonus = 0.10f;           // "increases damage to elites by 10%"
		public const int RestInPeaceGraves = 5;
		public const int CanOpenerKills = 10;
		public const int CanOpenerArmorPen = 3;
		public const float SparklingIgniteChance = 0.75f;      // Sparkling!: extra 75% roll to set enemies on fire
		public const int SparklingFireTicks = 240;
		public const int BetterSparksExtraTicks = 60;
		public const int CombustionMinSparks = 2, CombustionMaxSparks = 4;
		public const int CombustionSparkDamage = 15;           // generic base damage per death-burst spark
		public const float FreeMarketShopDiscount = 0.20f;
		public const double FreeMarketSellBonus = 0.20;
		public const int PassiveIncomeTicks = 60;
		public const float BrokenReforgeDiscount = 0.40f;
		public const int YouBrokeItCogs = 30;
		public const float NegativeRerollChance = 0.25f;
		public const int PetReforges = 10, ArmorReforges = 25;
		public const int BadLuckKills = 300;
		public const long WhoIsHeCoins = 10L * 100L * 100L;
		public const int MainTab = 0, MechanistTab = 1, MysteryTab = 2, ArtifactsTab = 3, SecretsTab = 4, TabCount = 5;
		public const int AlchemyDaybloom = 5, AlchemyMushrooms = 5;
		public const float PotionDoubleChance = 0.10f;
		public const int ConcoctionPotions = 5;
		public const int ConcoctionWellFedTicks = 5 * 60 * 60;
		public const int EfficientFuelTar = 5, EfficientFuelBones = 10;
		public const float EfficientFuelRegenBonus = 0.05f;
		public const int SeasoningFoods = 5;
		public const float SeasoningChance = 0.10f;
		public const int GreenIsGoodHeal = 20;
		public const float GreenIsGoodResistance = 0.20f;
		public const float MadScienceSpeed = 0.05f;
		public const int SigilFleurRegen = 1, SigilMountainDefense = 2;
		public const float SigilCrossSpeed = 0.05f, SigilWaveBreath = 0.5f;
		public static readonly Microsoft.Xna.Framework.Vector3 SigilSunLight = new(0.45f, 0.40f, 0.22f);
		public const float BasicsMiningSpeed = 0.05f;
		public const float DoubleOreChance = 0.10f;
		public const int MineAndCraftOres = 10;
		public const int CogpunkerSteam = 10;
		public const float SuperhotSpeedMultiplier = 1.20f, MechanistSpecializationDamageMultiplier = 1.05f;
		public const decimal MechanistSpecializationSteamMultiplier = 0.95m;
		public const int LooseWiresIntervalTicks = 30, LooseWiresSparkDamage = 35;
		public const float GemPowerBonus = 0.03f;
		public const float HitTheJointsBonus = 0.10f;
		public const int SquireDefense = 1;
		public const float JustTheTipBonus = 0.25f;
		public const int TipThrustFrames = 3, TipReturnFrames = 1;
		public const float TriggerFingerBonus = 0.25f;
		public const int TriggerFingerStacks = 4;
		public const float DilatedPupilsCrit = 5f;
		public const int SlimedGel = 200;
		public const int SlimedTicks = 300;
		// 0.31.0 (user, 2026-12-09): "the flying bone ... should now hover in the air for 3 seconds and heal the player by 10 health
		// when touched instead of dealing damage to enemies. it should also now come from the player when the player takes damage"
		// (ResearchPlayer.OnHurt, CalcifiedBone); 40 damage to the next enemy, thrown out of every kill, until then
		public const int CalcifiedHeal = 10;
		public const int CalcifiedHoverTicks = 180;
		public const int CalcifiedMaxBones = 3;                // my call: at most this many of a player's bones at once
		// Keep the former recipe node's saved name and position in the sync mask.
		public const string CactusHandling = "Mandacaru", PenetratingThorns = "PenetratingThorns",
			JadeInfusedThorns = "JadeInfusedThorns", SecondWind = "SecondWind", ToxicSpikes = "ToxicSpikes";

		public const int MaxNodes = 256;                       // the sync carries at most this many bits

		private static readonly List<ResearchNode> all = new();
		private static readonly Dictionary<string, ResearchNode> byName = new();

		public static IReadOnlyList<ResearchNode> All => all;

		public static ResearchNode Get(string name) => name != null && byName.TryGetValue(name, out ResearchNode n) ? n : null;

		public override void PostSetupContent() {
			ResearchGlobalTile.BuildOreTable();
			Items.DrillerExtractorGlobalTile.BuildExtractTable();
			ResearchItems.BuildBenchTable();
			Core.Hooks.SellPriceHooks.PlayerSellMultiplier = static p =>
				p.GetModPlayer<ResearchPlayer>().Has(FreeMarket) ? 1.0 + FreeMarketSellBonus : 1.0;
			all.Clear();
			byName.Clear();
			Add(new ResearchNode {
				Name = TheBasics, Column = 0, Row = 0, Cost = 0, IconItem = ItemID.CopperPickaxe,
				Condition = static p => p.GetModPlayer<ResearchPlayer>().HasWorkBench || ResearchWorld.WorkBench,
				ConditionText = static p => ResearchPlayer.WorkBenchText(p),
				Passive = static p => p.pickSpeed -= BasicsMiningSpeed,
			});
			Add(new ResearchNode {
				Name = MineAndCraft, Branch = ResearchBranch.Alchemy, Column = 0, Row = -2, Cost = 1, IconItem = ItemID.IronOre,
				Requires = new[] { TheBasics }, Links = new[] { TheBasics },
				Items = new[] { new ResearchItemCost(static item => ResearchItems.IsOre(item), MineAndCraftOres, "AnyOre") },
			});
			Add(new ResearchNode {
				// 0.80.0 (user: "remove the calling conch and replace it with the "magic conch" that terraria already has as the quest reward"); +5% movement speed until 0.79.0.
				// In a world with a Junkyard it always goes to the ocean that is left (Core/Hooks/MagicConchHooks).
				Name = Jogger, Branch = ResearchBranch.Exploration, Column = -2, Row = -2, Cost = 1, IconItem = ItemID.MagicConch,
				Requires = new[] { TheBasics },
				Condition = static p => p.GetModPlayer<ResearchPlayer>().ReachedBothEdges,
				ConditionText = static p => ResearchPlayer.EdgesText(p),
				Reward = ItemID.MagicConch,
			});
			Add(new ResearchNode {
				Name = Cogpunker, Tab = MechanistTab, Column = 0, Row = 3,
				IconItem = ModContent.ItemType<Mechanist.Accessories.BrassContainer>(),
				Requires = new[] { TheBasics },
				Items = new[] { new ResearchItemCost(static item => item.type == ModContent.ItemType<Scrap.Items.RustedCog>(), 3, "RustedCogs") },
				Passive = static p => p.GetModPlayer<Mechanist.SteamPlayer>().SteamMaxInnate += CogpunkerSteam,
			});
			Add(new ResearchNode {
				Name = GemPower, Branch = ResearchBranch.Gems, Column = -3, Row = 2, Cost = 0, IconItem = ItemID.Diamond,
				Requires = new[] { TheBasics },
				Items = GemCosts(),
				Passive = static p => {
					if (ResearchRecipes.IsGemWeapon(p.HeldItem)) {
						p.GetDamage(DamageClass.Generic) += GemPowerBonus;
						p.GetCritChance(DamageClass.Generic) += GemPowerBonus * 100f;
						p.GetAttackSpeed(DamageClass.Generic) += GemPowerBonus;
						p.manaCost -= GemPowerBonus;
					}
				},
			});
			Add(new ResearchNode {
				Name = CausesAutism, Branch = ResearchBranch.Combat, Column = 3, Row = -2, Cost = 1, IconItem = ModContent.ItemType<Bosses.TrashTr0m.Items.TetanusShot>(),
				Requires = new[] { TheBasics },
				Recipes = new[] { ModContent.ItemType<Bosses.TrashTr0m.Items.TetanusShot>() },
			});
			Add(new ResearchNode {
				Name = InACaveWithScraps, Branch = ResearchBranch.Combat, Column = 4, Row = -4, Cost = 1, IconItem = ModContent.ItemType<Scrap.Armor.ScrapHelmet>(),
				Requires = new[] { TheBasics }, Reveal = static p => ReadManual(p, nameof(Manuals.Items.ScrapManual)),
				Recipes = new[] { ModContent.ItemType<Scrap.Armor.ScrapHelmet>(), ModContent.ItemType<Scrap.Armor.ScrapBreastplate>(),
					ModContent.ItemType<Scrap.Armor.ScrapLeggings>() },
			});
			Add(new ResearchNode {
				Name = HitTheJoints, Branch = ResearchBranch.Combat, Column = 3, Row = -4, Cost = 2, IconItem = ModContent.ItemType<Scrap.Items.RustedCog>(),
				Requires = new[] { TheBasics }, Reveal = static p => ReadManual(p, nameof(Manuals.Items.ScrapManual)),
			});
			Add(new ResearchNode {
				Name = CactusHandling, Branch = ResearchBranch.Cactus, Column = -3, Row = 0, Cost = 1, IconItem = ItemID.Cactus,
				Requires = new[] { TheBasics }, Reveal = static p => p.GetModPlayer<ResearchPlayer>().FoundCactusBlock,
				Passive = CactusResearch.ApplyArmorDefense,
			});
			// Appended (a node's index is its sync bit)
			Add(new ResearchNode {
				Name = Squire, Branch = ResearchBranch.Combat, Column = 2, Row = -2, Cost = 0, IconItem = ItemID.SquireGreatHelm,
				Requires = new[] { TheBasics },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.ZombieBanner || item.type == ItemID.SlimeBanner
					|| item.type == ItemID.DemonEyeBanner, 1, "SquireBanner") },
				Passive = static p => p.statDefense += SquireDefense,
			});
			Add(new ResearchNode {
				Name = JustTheTip, Branch = ResearchBranch.Combat, Column = 2, Row = -3, Cost = 1, IconItem = ItemID.Spear,
				Requires = new[] { TheBasics },
				Reveal = static p => p.ZoneMarble || p.GetModPlayer<ResearchPlayer>().Earned(KnowledgeTasks.Marble),
			});
			Add(new ResearchNode {
				Name = BundleUp, Branch = ResearchBranch.Gems, Column = -3, Row = 4, Cost = 1, IconItem = ModContent.ItemType<Weapons.BundleOfWands>(),
				Requires = new[] { Rgbt }, Links = new[] { Rgbt },
				Recipes = new[] { ModContent.ItemType<Weapons.BundleOfWands>() },
			});
			// Appended (a node's index is its sync bit)
			eyeKey = KnowledgeTasks.Boss(NPCID.EyeofCthulhu);
			slimeKey = KnowledgeTasks.Boss(NPCID.KingSlime);
			skeletronKey = KnowledgeTasks.Boss(NPCID.SkeletronHead);
			queenBeeKey = KnowledgeTasks.Boss(NPCID.QueenBee);
			Add(new ResearchNode {
				Name = BringAKnife, Branch = ResearchBranch.Combat, Column = 3, Row = -5, Cost = 1, IconItem = ModContent.ItemType<Weapons.BanditsDream>(),
				Requires = new[] { TheBasics }, Reveal = static p => ReadManual(p, nameof(Manuals.Items.SheriffsLawBook)),
				Recipes = new[] { ModContent.ItemType<Weapons.BanditsDream>() },
			});
			Add(new ResearchNode {
				Name = TriggerFinger, Branch = ResearchBranch.Combat, Column = 4, Row = -5, Cost = 1, IconItem = ModContent.ItemType<OldBrassTown.Weapons.SheriffsRevolver>(),
				Requires = new[] { TheBasics }, Reveal = static p => ReadManual(p, nameof(Manuals.Items.SheriffsLawBook)),
			});
			Add(new ResearchNode {
				Name = DilatedPupils, Branch = ResearchBranch.Combat, Column = 4, Row = -2, Cost = 0, IconItem = ItemID.BlackLens, Teaser = true,
				Requires = new[] { TheBasics }, Reveal = static p => BossDown(p, NPC.downedBoss1, eyeKey),
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.BlackLens, 1, "BlackLens") },
				Passive = static p => p.GetCritChance(DamageClass.Generic) += Main.dayTime ? -DilatedPupilsCrit : DilatedPupilsCrit,
			});
			Add(new ResearchNode {
				Name = Slimed, Branch = ResearchBranch.Combat, Column = 5, Row = -2, Cost = 0, IconItem = ItemID.Gel, Teaser = true,
				Requires = new[] { TheBasics }, Reveal = static p => BossDown(p, NPC.downedSlimeKing, slimeKey),
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.Gel, SlimedGel, "Gel") },
			});
			Add(new ResearchNode {
				Name = Calcified, Branch = ResearchBranch.Combat, Column = 5, Row = -3, Cost = 1, IconItem = ItemID.Bone, Teaser = true,
				Requires = new[] { TheBasics }, Reveal = static p => BossDown(p, NPC.downedBoss3, skeletronKey),
			});
			// Appended (a node's index is its sync bit)
			Add(new ResearchNode {
				// "requires 5 daybloom and 5 mushroom and makes so the player has 10% chance to double the potion when crafting"
				// (ResearchCrafting.OnCreated)
				Name = AlchemyInitiate, Branch = ResearchBranch.Alchemy, Column = 0, Row = -4, Cost = 0, IconItem = ItemID.LesserHealingPotion,
				Requires = new[] { Transmute }, Links = new[] { Transmute },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ItemID.Daybloom, AlchemyDaybloom, "Daybloom"),
					new ResearchItemCost(static item => item.type == ItemID.Mushroom, AlchemyMushrooms, "Mushroom"),
				},
			});
			Add(new ResearchNode {
				// "connected to this ... an interrogation ... reveals only when the player finds a alchemy table (gets within crafting
				// range, or gets one in the inventory), its called "fulfilling concoction" and makes so after drinking a potion the
				// player gets the well fed buff for 5 minutes, and costs 5 diferent potions" (ResearchCrafting.OnConsumeItem)
				Name = FulfillingConcoction, Branch = ResearchBranch.Alchemy, Column = 0, Row = -5, Cost = 0, IconItem = ItemID.AlchemyTable, Teaser = true,
				TeaserHint = "AlchemyTable", Requires = new[] { AlchemyInitiate }, Links = new[] { AlchemyInitiate },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().FoundAlchemyTable,
				Items = new[] { new ResearchItemCost(static item => ResearchCrafting.IsPotion(item), ConcoctionPotions, "Potions", distinct: true) },
			});
			Add(new ResearchNode {
				Name = EfficientFuel, Tab = MechanistTab, Column = -1, Row = 3, IconItem = ModContent.ItemType<Junkyard.Items.CondensedTar>(),
				Requires = new[] { TheBasics }, Reveal = static p => ReadManual(p, nameof(Manuals.Items.StickyPages)),
				Items = new[] {
					new ResearchItemCost(static item => item.type == ModContent.ItemType<Junkyard.Items.CondensedTar>(), EfficientFuelTar, "CondensedTar"),
					new ResearchItemCost(static item => item.type == ItemID.Bone, EfficientFuelBones, "Bones"),
				},
				Passive = static p => p.GetModPlayer<Mechanist.SteamPlayer>().SteamRegenMultiplier += EfficientFuelRegenBonus,
			});
			Add(new ResearchNode {
				// "reconstructed costs a knowledge point and unlocks the crafting recipe for a new mount called "missing bones""
				Name = Reconstructed, Branch = ResearchBranch.Exploration, Column = -4, Row = -2, Cost = 1, IconItem = ModContent.ItemType<Mounts.MissingBones>(),
				Requires = new[] { TheBasics }, Reveal = static p => ReadManual(p, nameof(Manuals.Items.StickyPages)),
				Recipes = new[] { ModContent.ItemType<Mounts.MissingBones>() },
			});
			Add(new ResearchNode {
				// "an interrogation and gets revealed when the player finds a cooking pot (gets into use range or gets one on the
				// inventory), called "seasoning" it requires a 5 diferent food itens and makes so cooking has a 10% chance to not
				// consume the itens used for the recipe" (ResearchRecipes' cooking callback)
				Name = Seasoning, Branch = ResearchBranch.Utility, Column = 1, Row = 2, Cost = 0, IconItem = ItemID.CookingPot, Teaser = true, TeaserHint = "CookingPot",
				Requires = new[] { TheBasics }, Reveal = static p => p.GetModPlayer<ResearchPlayer>().FoundCookingPot,
				Items = new[] { new ResearchItemCost(static item => ResearchCrafting.IsFood(item), SeasoningFoods, "Foods", distinct: true) },
			});
			Add(new ResearchNode {
				// "connected to the "seasoning" node called "propper meal" that costs a knowledge point and unlocks crafting recipes
				// for 4 new meals"; shown with Seasoning (the same reveal), above it
				Name = ProperMeal, Branch = ResearchBranch.Utility, Column = 1, Row = 3, Cost = 1, IconItem = ModContent.ItemType<Meals.FishOnASpear>(),
				Requires = new[] { Seasoning }, Links = new[] { Seasoning },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().FoundCookingPot,
				Recipes = new[] { ModContent.ItemType<Meals.BlueStarFruit>(), ModContent.ItemType<Meals.FishOnASpear>(),
					ModContent.ItemType<Meals.DeadeyeChili>(), ModContent.ItemType<Meals.FireflyJelly>() },
			});
			Add(new ResearchNode {
				Name = GreenIsGood, Branch = ResearchBranch.Gems, Column = -5, Row = 3, Cost = 1, IconItem = ModContent.ItemType<Gems.Items.Jade>(),
				Requires = new[] { TheBasics }, Reveal = static p => ReadManual(p, nameof(Manuals.Items.JadeShaperManual)),
				Passive = static p => {
					if (p.GetModPlayer<Gems.JadeCursePlayer>().Petrified) {
						p.endurance += GreenIsGoodResistance;
					}
				},
			});
			Add(new ResearchNode {
				// "green diamond costs a knowlegde point and unlocks the "jade refractor" mechanist weapon"
				Name = GreenDiamond, Branch = ResearchBranch.Gems, Column = -4, Row = 3, Cost = 1, IconItem = ModContent.ItemType<Weapons.JadeRefractor>(),
				Requires = new[] { TheBasics }, Reveal = static p => ReadManual(p, nameof(Manuals.Items.JadeShaperManual)),
				Recipes = new[] { ModContent.ItemType<Weapons.JadeRefractor>() },
			});
			Add(new ResearchNode {
				// "a new hardmode node that is an interrogation and reveals when the player first crafts a combined weapon from the
				// combinator, it should be called "mad science" and increase the attack speed of combined weapons by 5% and cost 2
				// reasearch points" (the Combinator's own knowledge task is paid as a weapon is combined)
				Name = MadScience, Branch = ResearchBranch.Combat, Column = 3, Row = -3, Cost = 2, IconItem = ModContent.ItemType<Combinator.Items.TheCombinator>(),
				Teaser = true, TeaserHint = "Combinator", Requires = new[] { TheBasics },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().Earned(KnowledgeTasks.Combinator),
				Passive = static p => {
					if (Combinator.Combination.CombinedWeapon.IsCombined(p.HeldItem)) {
						p.GetAttackSpeed(DamageClass.Generic) += MadScienceSpeed;
					}
				},
			});
			// The Mystery of the Past: one sigil per stone, laid out as the five points of a star, each a question mark
			// until its stone has been read (the reading is the price: no points). Their bonuses are my placeholders
			// (SigilFleurRegen.).
			AddSigil(SigilFleur, FundamentalStonesIndex.Fleur, -1, 0, static p => p.lifeRegen += SigilFleurRegen);
			AddSigil(SigilSun, FundamentalStonesIndex.Sun, 1, 0, static p => {
				if (!Main.dedServ) {
					Lighting.AddLight(p.Center, SigilSunLight);
				}
			});
			AddSigil(SigilMountain, FundamentalStonesIndex.Mountain, 2, 1, static p => p.statDefense += SigilMountainDefense);
			AddSigil(SigilCross, FundamentalStonesIndex.Cross, 0, 2, static p => p.moveSpeed += SigilCrossSpeed);
			AddSigil(SigilWave, FundamentalStonesIndex.Wave, -2, 1, static p => p.breathMax += (int)(p.breathMax * SigilWaveBreath));
			// Appended (a node's index is its sync bit)
			Add(new ResearchNode {
				// "a new node called "rgbt" it should be connected to the gem mage node but show only an "?" until the player has
				// obtained at leat one gem robe (any). and unlocks (one knowledge point) the crafting of the rainbow robe"
				Name = Rgbt, Branch = ResearchBranch.Gems, Column = -3, Row = 3, Cost = 1, IconItem = ModContent.ItemType<Armor.RainbowRobe>(), Teaser = true,
				TeaserHint = "GemRobe", Requires = new[] { GemPower }, Links = new[] { GemPower },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().FoundGemRobe,
				Recipes = new[] { ModContent.ItemType<Armor.RainbowRobe>() },
			});
			// Jade Menagerie (the Jade Coin's recipe) was here until 0.19.0: the coin is an artifact now, made by Make a Wish; the
			// node's point is refunded as a character loads (ResearchPlayer.RetiredJadeMenagerie).
			// Appended (a node's index is its sync bit). The Demon Altar recipes are unlocked by the individual nodes.
			Add(new ResearchNode {
				// "craft for the anklet of the wind and aglet (1 knowledge point, available at any time)": Calamity's two recipes,
				// at the altar. Not through Recipes: another mod's own Aglet recipe (Calamity's, at an anvil) must stay as it is
				Name = LaceUp, Branch = ResearchBranch.Exploration, Column = -3, Row = -2, Cost = 1, IconItem = ItemID.AnkletoftheWind,
				Requires = new[] { TheBasics },
			});
			Add(new ResearchNode {
				// "be able to craft a demon table (demon/crimson altar crafting station but without spreading corruption or scarying
				// npcs) ... add a node for it that costs a voodoo doll and stays "?" until a crimson or corruption heart is broken on
				// the world" (either voodoo doll; vanilla's world flag, synced with the world data)
				Name = UnholyCarpentry, Branch = ResearchBranch.Utility, Column = -1, Row = 2, Cost = 0, IconItem = ModContent.ItemType<Altar.DemonTable>(),
				Teaser = true, TeaserHint = "EvilHeart", Requires = new[] { TheBasics },
				Reveal = static p => WorldGen.shadowOrbSmashed || p.GetModPlayer<ResearchPlayer>().Earned(KnowledgeTasks.EvilHeart),
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.GuideVoodooDoll || item.type == ItemID.ClothierVoodooDoll,
					1, "VoodooDoll") },
				Recipes = new[] { ModContent.ItemType<Altar.DemonTable>() },
			});
			Add(new ResearchNode {
				// "be able to craft a rare drop from the enemy using the enemy banner (add a node for it that is a "?" until you kill
				// 300 enemies and costs 1 knowledge point)" (the kills: ResearchPlayer.Kills)
				Name = BadLuckProtection, Branch = ResearchBranch.Combat, Column = 4, Row = -3, Cost = 1, IconItem = ItemID.ZombieBanner, Teaser = true, TeaserHint = "Kills",
				TeaserProgress = static p => Language.GetTextValue("Mods.Cogpunk.Research.Hints.KillsProgress",
					Math.Min(BadLuckKills, p.GetModPlayer<ResearchPlayer>().Kills), BadLuckKills),
				Requires = new[] { TheBasics }, Reveal = static p => p.GetModPlayer<ResearchPlayer>().Kills >= BadLuckKills,
			});
			Add(new ResearchNode {
				Name = CrateExpectations, Branch = ResearchBranch.Exploration, Column = -3, Row = -3, Cost = 1, IconItem = ItemID.WoodenCrate, Teaser = true, TeaserHint = "Crate",
				Requires = new[] { TheBasics }, Reveal = static p => p.GetModPlayer<ResearchPlayer>().FishedCrate,
			});
			Add(new ResearchNode {
				// "make so our main mod npc the last ghedalari can only appear after unlocking a node on the mystery of the past tab of
				// the research table. this node should be called "who is he?" and reveal after interacting with a fundamental stone
				// (globaly) and the icon for it should be the npc miniature with a red circle and arrow arround it (like the "who is
				// he?" meme). it should cost 10 gold coins to unlock" (ResearchWorld.GhedalariInvited); the middle of the sigils' star
				Name = WhoIsHe, Tab = MysteryTab, Column = 0, Row = 1, Cost = 0, Coins = WhoIsHeCoins,
				IconItem = ModContent.ItemType<Secrets.Ruins.Items.FundamentalRune>(), IconTexture = "Cogpunk/Content/Research/UI/WhoIsHe",
				Teaser = true, TeaserHint = "WhoIsHe", Requires = new[] { TheBasics },
				Reveal = static p => ResearchWorld.StoneTouched || p.GetModPlayer<ResearchPlayer>().TouchedStone,
			});
			// Appended (a node's index is its sync bit).
			Add(new ResearchNode {
				// "a new node called "passive income" that is a "?" until the uses a piggy bank. it should cost 1 knowledge point and
				// makes so the player piggy bank generates a copper coin inside it per second on its own" (ResearchPlayer.PassiveIncome)
				Name = PassiveIncome, Branch = ResearchBranch.Economics, Column = 3, Row = 2, Cost = 1, IconItem = ItemID.PiggyBank, Teaser = true, TeaserHint = "PiggyBank",
				Requires = new[] { TheBasics }, Reveal = static p => p.GetModPlayer<ResearchPlayer>().UsedPiggyBank,
			});
			Add(new ResearchNode {
				// "a new node that is an "?" until a player kills a cristal lizard. it should be called "twinkling" and increase chance
				// for rarer gems and more gold to drop from them" (Underground.NPCs.CrystalLizard; Ruby icon so it doesn't repeat GemPower's Diamond)
				Name = Twinkling, Branch = ResearchBranch.Gems, Column = -5, Row = 2, Cost = 1, IconItem = ItemID.Ruby, Teaser = true, TeaserHint = "CrystalLizard",
				Requires = new[] { TheBasics }, Reveal = static p => p.GetModPlayer<ResearchPlayer>().KilledCrystalLizard,
			});
			Add(new ResearchNode {
				// "a new node that is a "?" until the player reforges an item. it should be called "you broke it!" and makes so itens
				// that are with a negative reforge modifier are 40% cheaper to reforge. costs 30 rusted cogs" (ResearchReforge)
				Name = YouBrokeIt, Branch = ResearchBranch.Economics, Column = 4, Row = 2, Cost = 0, IconItem = ItemID.TinkerersWorkshop, Teaser = true, TeaserHint = "Reforge",
				Requires = new[] { TheBasics }, Reveal = static p => p.GetModPlayer<ResearchPlayer>().Reforged,
				Items = new[] { new ResearchItemCost(static item => item.type == ModContent.ItemType<Scrap.Items.RustedCog>(), YouBrokeItCogs, "RustedCogs") },
			});
			Add(new ResearchNode {
				// "and reveals another node connected to it called "build terraria 2, make no mistakes." that costs a research point
				// and gives slightly less chance for negative reforges" (shown once You broke it! is researched)
				Name = BuildTerraria2, Branch = ResearchBranch.Economics, Column = 5, Row = 2, Cost = 1, IconItem = ItemID.Toolbox,
				Requires = new[] { YouBrokeIt }, Links = new[] { YouBrokeIt },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().Has(YouBrokeIt),
			});
			// The Artifacts tab: each inventory artifact has its own tree rooted in its discovery record. The first artifact's
			// record was registered here; later ones are appended at the end (a node's index is its sync bit).
			AddArtifactRecords(0, 1);
			Add(new ResearchNode {
				Name = XRay, Branch = ResearchBranch.Exploration, Column = -2, Row = -4, Cost = 1, IconItem = ModContent.ItemType<Items.OreGps>(),
				Requires = new[] { TheBasics },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().Earned(KnowledgeTasks.Driller),
				Recipes = new[] { ModContent.ItemType<Items.OreGps>() },
			});
			Add(new ResearchNode {
				Name = DrillerPlus, Branch = ResearchBranch.Exploration, Column = -3, Row = -4, Cost = 1, IconItem = ItemID.GoldOre,
				Requires = new[] { XRay }, Links = new[] { XRay },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().Earned(KnowledgeTasks.Driller),
			});
			Add(new ResearchNode {
				Name = PreHardmodeDrill, Branch = ResearchBranch.Exploration, Column = -4, Row = -4, Cost = 1, IconItem = ModContent.ItemType<Items.DrillerExtractor>(),
				Requires = new[] { DrillerPlus }, Links = new[] { DrillerPlus },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().Earned(KnowledgeTasks.Driller),
				Recipes = new[] { ModContent.ItemType<Items.DrillerExtractor>() },
			});
			Add(new ResearchNode {
				Name = CanOpener, Branch = ResearchBranch.Combat, Column = 2, Row = -4, Cost = 1, IconItem = ItemID.SharkToothNecklace,
				Requires = new[] { TheBasics },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().MechKills >= CanOpenerKills,
				Passive = static p => p.GetArmorPenetration(DamageClass.Generic) += CanOpenerArmorPen,
			});
			Add(new ResearchNode {
				// Spark chain 1/3: "sparkling! that increases chance for sparks to set the enemy on fire"
				Name = Sparkling, Branch = ResearchBranch.Sparks, Column = 3, Row = 0, Cost = 1, IconItem = ItemID.WandofSparking,
				Requires = new[] { TheBasics },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().KilledWithSpark,
			});
			Add(new ResearchNode {
				// Spark chain 2/3: "better sparks that increase spark lifetime/range (so it takes 1 more seconds to vanish)"
				Name = BetterSparks, Branch = ResearchBranch.Sparks, Column = 4, Row = 0, Cost = 1, IconItem = ItemID.Torch,
				Requires = new[] { Sparkling }, Links = new[] { Sparkling },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().KilledWithSpark,
			});
			Add(new ResearchNode {
				// Spark chain 3/3: "induced combustion that makes so enemies burst sparks when killed (2-4 sparks arround it at random)"
				Name = InducedCombustion, Branch = ResearchBranch.Sparks, Column = 5, Row = 0, Cost = 2, IconItem = ItemID.LivingFireBlock,
				Requires = new[] { BetterSparks }, Links = new[] { BetterSparks },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().KilledWithSpark,
			});
			Add(new ResearchNode {
				// Economy chain 1/3 from Passive Income: "consumerism" (LuckyHorseshoe icon so it doesn't repeat Jogger's HermesBoots)
				Name = Consumerism, Branch = ResearchBranch.Economics, Column = 3, Row = 3, Coins = Item.buyPrice(gold: 10), IconItem = ItemID.LuckyHorseshoe,
				Requires = new[] { PassiveIncome }, Links = new[] { PassiveIncome },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().UsedPiggyBank || p.GetModPlayer<ResearchPlayer>().Has(PassiveIncome),
			});
			Add(new ResearchNode {
				// Economy chain 2/3: "real estate speculation"
				Name = RealEstateSpeculation, Branch = ResearchBranch.Economics, Column = 4, Row = 3, Cost = 1, IconItem = ItemID.GoldBrick,
				Requires = new[] { Consumerism }, Links = new[] { Consumerism },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().UsedPiggyBank || p.GetModPlayer<ResearchPlayer>().Has(PassiveIncome),
			});
			Add(new ResearchNode {
				// Economy chain 3/3: "free market"
				Name = FreeMarket, Branch = ResearchBranch.Economics, Column = 5, Row = 3, Cost = 1, IconItem = ItemID.DiscountCard,
				Requires = new[] { RealEstateSpeculation }, Links = new[] { RealEstateSpeculation },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().UsedPiggyBank || p.GetModPlayer<ResearchPlayer>().Has(PassiveIncome),
			});
			Add(new ResearchNode {
				Name = RestInPeace, Branch = ResearchBranch.Utility, Column = -1, Row = 3, Cost = 0, IconItem = ItemID.Tombstone,
				Requires = new[] { TheBasics },
				Items = new[] { new ResearchItemCost(static item => ResearchItems.IsGravestone(item), RestInPeaceGraves, "AnyGravestone") },
			});
			Add(new ResearchNode {
				Name = ThatsPunk, Tab = SecretsTab, Column = 0, Row = 0, Record = true,
				IconTexture = "Cogpunk/Content/Secrets/MetalCactus/MetalCactusIcon", Reveal = static _ => false,
				Completed = static () => Bosses.Mechactus.MechactusSystem.Downed,
			});
			Add(new ResearchNode {
				Name = Superhot, Tab = MechanistTab, Column = 0, Row = 2, IconItem = ModContent.ItemType<Mechanist.Accessories.PolishedCog>(),
				Requires = new[] { Cogpunker }, Links = new[] { Cogpunker },
				Items = new[] { new ResearchItemCost(static item => item.type == ModContent.ItemType<Scrap.Items.RustedMetal>(), 3, "RustedMetal") },
			});
			// The Mechanist's fork (0.41.0: "picking any of the bifurcation option should lock the others"): Frontliner, Builder (appended
			// at the end, column 0: AddBuilderNode) and Backliner; each is sealed once another is had. A character who had both of the
			// first two before 0.41.0 keeps them (research is never taken back).
			Add(new ResearchNode {
				Name = Frontliner, Tab = MechanistTab, Column = -1, Row = 1, IconItem = ModContent.ItemType<Mechanist.Weapons.CogspringSword>(),
				Requires = new[] { Superhot }, Links = new[] { Superhot }, Items = new[] { MechanistBarCost() },
				Condition = static p => NoOtherPath(p, Backliner, Builder),
				ConditionText = static p => MechanistPathText(p, Backliner, Builder),
			});
			Add(new ResearchNode {
				Name = Backliner, Tab = MechanistTab, Column = 1, Row = 1, IconItem = ModContent.ItemType<Mechanist.Weapons.CogLauncher>(),
				Requires = new[] { Superhot }, Links = new[] { Superhot }, Items = new[] { MechanistBarCost() },
				Condition = static p => NoOtherPath(p, Frontliner, Builder),
				ConditionText = static p => MechanistPathText(p, Frontliner, Builder),
			});
			Add(new ResearchNode {
				Name = LooseWires, Tab = MechanistTab, Column = 0, Row = 0, Cost = 1, IconItem = ItemID.Wire,
				Links = new[] { Frontliner, Builder, Backliner },
				Condition = static p => {
					ResearchPlayer research = p.GetModPlayer<ResearchPlayer>();
					return research.Has(Frontliner) || research.Has(Backliner) || research.Has(Builder);
				},
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresAnyOf3", Get(Frontliner).DisplayName.Value,
					Get(Builder)?.DisplayName.Value ?? Builder, Get(Backliner).DisplayName.Value),
			});
			Add(new ResearchNode {
				Name = Transmute, Branch = ResearchBranch.Alchemy, Column = 0, Row = -3, Cost = 1, IconItem = ItemID.PlatinumOre,
				Requires = new[] { MineAndCraft }, Links = new[] { MineAndCraft },
			});
			Add(new ResearchNode {
				Name = Parry, Branch = ResearchBranch.Skill, Column = 1, Row = -1,
				IconTexture = "Cogpunk/Content/MechArmy/Items/CogpunkerManual", Reveal = static _ => ResearchWorld.JaegerDefeated,
				Items = new[] {
					new ResearchItemCost(static item => item.type == ModContent.ItemType<Scrap.Items.RustedCog>(), 20, "RustedCogs"),
					new ResearchItemCost(static item => item.type == ModContent.ItemType<Scrap.Items.RustedMetal>(), 5, "RustedMetal"),
				},
				Passive = static p => p.GetModPlayer<Mechanist.SteamPlayer>().SteamMaxInnate += Mechanist.Parry.ParryNumbers.NodeSteam,
				StatusText = static _ => Mechanist.Parry.ParrySystem.KeyHint(),
			});
			Add(new ResearchNode {
				Name = StopRightThere, Branch = ResearchBranch.Utility, Column = 1, Row = 4, IconItem = ItemID.Sunflower,
			});
			Add(new ResearchNode {
				Name = AManOfPrinciples, Branch = ResearchBranch.Combat, Column = 5, Row = -5, Cost = 1,
				IconItem = ModContent.ItemType<OldBrassTown.Items.LawHat>(),
				Requires = new[] { TheBasics },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().KilledSheriff,
				Recipes = new[] {
					ModContent.ItemType<OldBrassTown.Items.LawHat>(),
					ModContent.ItemType<OldBrassTown.Items.LawVest>(),
					ModContent.ItemType<OldBrassTown.Items.LawBoots>(),
				},
			});
			Add(new ResearchNode {
				// 0.15.0 (user, 2026-12-03): "add a node that reveals after killing an elite called "Elite slayer" that increases
				// damage to elites by 10% and costs a research point". The bonus: ResearchPlayer.ModifyHitNPC. A secret in the
				// combat corner, between Calcified and A Man of Principles; it shows once the character has been credited with
				// an elite kill of any rank (the knowledge tasks the elites already pay, KnowledgeTasks.Elite).
				Name = EliteSlayer, Branch = ResearchBranch.Combat, Column = 5, Row = -4, Cost = 1,
				IconTexture = "Cogpunk/Content/Research/UI/EliteSlayer",
				Requires = new[] { TheBasics },
				Reveal = static p => KilledElite(p),
			});
			AddArtifactRecords(1, 2);   // 0.16.0: the Star of Honor's record (the later ones are appended at the end: an index is a sync bit)
			Add(new ResearchNode {
				// 0.16.0 (user, 2026-12-03): "add a new secret quest for the secrets research menu tab called "Procurado: Trio Parada
				// Dura". It should be revealed and unlocked by finding and interacting (right mouse click) with a wanted poster ...
				// the tooltip for the quest node should allways say the biome of the day (like: last seen at -> coghaven) ...
				// completed secret quests should get a green checked mark on the node". Filled in for every character of the world
				// once the poster is taken (ResearchPlayer, WantedQuest.Taken); done when the Wanted Bandit dies.
				Name = TrioParadaDura, Tab = SecretsTab, Column = 1, Row = 0, Record = true,
				IconTexture = "Cogpunk/Content/Secrets/Wanted/WantedPosterIcon", Reveal = static _ => false,
				Completed = static () => Secrets.Wanted.WantedPosterSystem.TrioParadaDura.Done,
				StatusText = static _ => Secrets.Wanted.WantedPosterSystem.TrioParadaDura.Done ? null
					: Secrets.Wanted.WantedPosterSystem.TrioParadaDura.LastSeenText(),
			});
			Add(new ResearchNode {
				// 0.17.0 (user, 2026-12-04): "add a node called "manamaxxing" that reveals after the player reaches 200 max mana, it
				// should increase the mana restored by mana potions in 20 and cost a knowledge point". The bonus: ResearchPlayer's
				// GetHealMana (every item that restores mana); the reveal reads the max mana with gear (statManaMax2) and, once seen,
				// stays (the character remembers its reveals). Beside the gem mages' corner, on the left of the arch.
				Name = Manamaxxing, Branch = ResearchBranch.Combat, Column = -4, Row = 4, Cost = 1, IconItem = ItemID.ManaCrystal,
				Requires = new[] { TheBasics },
				Reveal = static p => p.statManaMax2 >= ManamaxxingMana,
			});
			// 0.18.0 (user, 2026-12-04): "Now artifact weapons should have their on chain of nodes. When the player selects a
			// available artifact on the artifact tab of the research table, it should bring the selected artifact node chain." An
			// artifact's chain: nodes in the Artifacts tab with its item type, under its record (0, 0), each needing the one before;
			// the tab shows the tree of the artifact picked in its side panel (ResearchArtifactSelector). The first: the Jade
			// Cursed Glaives' (its effects: Bosses.Jadey.Weapons.JadeGlaiveResearch, on the glaives only).
			AddGlaiveChain();
			// 0.19.0 (user, 2026-12-04): "update the jade coin (but keep the design as it is) as now it should be a artifact summon
			// weapon obtained via a new secret quest called "make a wish" ... jade coin artifact node chain: 1 - "jademancy 1"
			// unlocks with 10 jades + any bug critter ... 2 - "jademancy 2" unlocks with 20 jades and a crystal heart ... 3 - "green
			// target" costs a knowledge point". The coin's record, its chain under it, and the quest in the Secrets tab.
			AddArtifactRecords(2, 3);   // the Jade Coin's record (0.24.0: bounded, so a later artifact's record lands at the end)
			AddJadeCoinChain();
			Add(new ResearchNode {
				// "it should unlock after the player finds the coghaven pond and completes when a player throws a platinum coin in
				// the pond ... The tool tip should give a hint saying "offer your riches"". Revealed for the world at the first
				// approach to the koi pond; done for the world when a wish has turned a platinum coin
				// into the Jade Coin (Coghaven.MakeAWishSystem, Coghaven.WishTransform). Its description is the hint.
				Name = MakeAWish, Tab = SecretsTab, Column = 2, Row = 0, Record = true, IconItem = ItemID.PlatinumCoin,
				Reveal = static _ => false,
				Completed = static () => Coghaven.MakeAWishSystem.Done,
			});
			Add(new ResearchNode {
				// 0.29.0 (user, 2026-12-08): "add the first secret quest chain for our mod ... to unlock this quest the player has to
				// find a rat note inside a dungeon chest and use it ... the tootip should say "A rat stole your loot! Maybe you can lure
				// and get him"". Filled in for every character of the world once the note is read (ResearchPlayer,
				// Secrets.RatThief.RatQuestSystem.Unlocked); done when the rat thief is caught. Appended: an index is a sync bit.
				Name = LootStolen, Tab = SecretsTab, Column = 3, Row = 0, Record = true,
				IconItem = ModContent.ItemType<Secrets.RatThief.RatNote>(), Reveal = static _ => false,
				Completed = static () => Secrets.RatThief.RatQuestSystem.Done,
			});
			Add(new ResearchNode {
				Name = GoldenHour, Branch = ResearchBranch.Exploration, Column = -2, Row = -3, Cost = 1,
				IconItem = ItemID.GoldBunny, Requires = new[] { TheBasics },
			});
			Add(new ResearchNode {
				// 0.31.0 (user, 2026-12-09): "add a node that reveals after killing queen bee (globaly) called "Usurper" that costs 2
				// knowledge points". A boss teaser like Dilated Pupils, Slimed! and Calcified, beside them in the combat corner; the
				// world's flag or the character's own Queen Bee task reveals it (BossDown). The bees: ResearchUsurper.
				Name = Usurper, Branch = ResearchBranch.Combat, Column = 6, Row = -2, Cost = 2, IconItem = ItemID.BeeGun, Teaser = true,
				Requires = new[] { TheBasics }, Reveal = static p => BossDown(p, NPC.downedQueenBee, queenBeeKey),
			});
			AddJadeCoinChain2();                             // 0.34.0, appended: an index is a sync bit
			AddFellGlaiveNodes();                            // New research sync bits are always appended.
			AddGlaiveForkNodes();                            // 0.36.0, appended
			AddEmperorScorpionNodes();                       // 0.38.0, appended
			AddStarOfHonorChain();                          // Append to preserve the existing research sync bits.
			AddBuilderNode();                                // 0.41.0, appended: an index is a sync bit
			Add(new ResearchNode {
				Name = TheCogWays, Branch = ResearchBranch.Combat, Column = 6, Row = -4, Cost = 1,
				IconItem = ModContent.ItemType<CogCultists.Items.EnchantedCog>(), Requires = new[] { TheBasics },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().KilledCogCultist,
				Items = new[] { new ResearchItemCost(static item => item.type == ModContent.ItemType<Scrap.Items.RustedCog>(), 10, "RustedCogs") },
			});
			Add(new ResearchNode {
				Name = WantedWhiteFang, Tab = SecretsTab, Column = 5, Row = 0, Record = true,
				IconTexture = "Cogpunk/Content/Secrets/Wanted/WantedWhiteFangIcon", Reveal = static _ => false,
				Completed = static () => Secrets.Wanted.WantedPosterSystem.WhiteFang.Done,
				StatusText = static _ => Secrets.Wanted.WantedPosterSystem.WhiteFang.Done ? null
					: Secrets.Wanted.WantedPosterSystem.WhiteFang.LastSeenText(),
			});
			Add(new ResearchNode {
				Name = WantedDeadManWalking, Tab = SecretsTab, Column = 6, Row = 0, Record = true,
				IconTexture = "Cogpunk/Content/Secrets/Wanted/WantedDeadManWalkingIcon", Reveal = static _ => false,
				Completed = static () => Secrets.Wanted.WantedPosterSystem.DeadManWalking.Done,
				StatusText = static _ => Secrets.Wanted.WantedPosterSystem.DeadManWalking.Done ? null
					: Secrets.Wanted.WantedPosterSystem.DeadManWalking.LastSeenText(),
			});
			Add(new ResearchNode {
				Name = YouAreDeadLiterally, Branch = ResearchBranch.Combat, Column = 6, Row = -5, Cost = 1,
				IconItem = ItemID.ZombieArm, Requires = new[] { TheBasics },
				Reveal = static _ => Secrets.Wanted.WantedPosterSystem.DeadManWalking.Done,
			});
			Add(new ResearchNode {
				Name = CulturalTreasure, Tab = SecretsTab, Column = 7, Row = 0, Record = true,
				IconItem = ModContent.ItemType<Secrets.CulturalTreasure.GhedalarGoldOre>(), Reveal = static _ => false,
				Completed = static () => Secrets.CulturalTreasure.CulturalTreasureSystem.Completed,
				StatusText = static _ => Secrets.CulturalTreasure.CulturalTreasureSystem.StatusText,
			});
			AddArtifactRecords(4, 5);
			AddGhedalariMaskChain();
			Add(new ResearchNode {
				Name = TarTyrantQuest, Tab = SecretsTab, Column = 8, Row = 0, Record = true, Reveal = static _ => false,
				IconItem = ModContent.ItemType<Bosses.TarTyrant.Summon.Scrapworm>(),
				Completed = static () => Bosses.TarTyrant.TarTyrantSystem.Downed,
			});
			// Append the two reforge nodes to keep the older research sync bits in place.
			Add(new ResearchNode {
				Name = UsefullPets, Branch = ResearchBranch.Economics, Column = 6, Row = 2, Cost = 1, IconItem = ItemID.AmberMosquito,
				Teaser = true, TeaserHint = "Reforge", Requires = new[] { BuildTerraria2 }, Links = new[] { BuildTerraria2 },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().ReforgeCount >= PetReforges,
				TeaserProgress = static p => ReforgeProgress(p, PetReforges),
			});
			Add(new ResearchNode {
				Name = ArmorPlus, Branch = ResearchBranch.Economics, Column = 7, Row = 2, Cost = 2, IconItem = ItemID.IronHelmet,
				Teaser = true, TeaserHint = "Reforge", Requires = new[] { UsefullPets }, Links = new[] { UsefullPets },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().ReforgeCount >= ArmorReforges,
				TeaserProgress = static p => ReforgeProgress(p, ArmorReforges),
			});
			// 0.61.0, appended (an index is a sync bit): the economy chain's fourth node, after Free Market (user: "add a new node to the
			// economic node chain after free market called "werewolf of wallstreet" that should cost 1 paltinum coin and unlocks a new
			// town NPC"): the Broker may move in once anyone in the world has it (ResearchWorld.BrokerInvited).
			Add(new ResearchNode {
				Name = WerewolfOfWallstreet, Branch = ResearchBranch.Economics, Column = 6, Row = 3, Coins = Item.buyPrice(platinum: 1),
				IconTexture = "Cogpunk/Content/Town/Broker_Head",
				Requires = new[] { FreeMarket }, Links = new[] { FreeMarket },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().UsedPiggyBank || p.GetModPlayer<ResearchPlayer>().Has(PassiveIncome),
			});
			// 0.62.0, appended (an index is a sync bit): the Hardmode secret quest "Well Preserved" (Secrets.WellPreserved), found with
			// its Ancient Amber, done when the amber breaks; and the Amber Hammer's artifact record (its chain comes later: user, "i will
			// give its artifact node chain on future updates")
			Add(new ResearchNode {
				Name = WellPreserved, Tab = SecretsTab, Column = 9, Row = 0, Record = true, Reveal = static _ => false,
				IconTexture = "Cogpunk/Content/Secrets/WellPreserved/AncientAmberIcon",
				Completed = static () => Secrets.WellPreserved.WellPreservedSystem.Done,
			});
			AddArtifactRecords(5, 6);
			// 0.63.0, appended (an index is a sync bit): the pre-Hardmode secret quest "Umbuzeiro Sagrado" (Secrets.Umbuzeiro), found
			// with its Brazilian plum tree, done when the tree's last socket fills. Its reward, the Muda do Umbuzeiro, is an artifact
			// with no record node (user: "no artifact chain node"), so no AddArtifactRecords for it.
			Add(new ResearchNode {
				Name = UmbuzeiroSagrado, Tab = SecretsTab, Column = 10, Row = 0, Record = true, Reveal = static _ => false,
				IconTexture = "Cogpunk/Content/Secrets/Umbuzeiro/UmbuzeiroIcon",
				Completed = static () => Secrets.Umbuzeiro.UmbuzeiroSystem.Done,
			});
			AddMechactusCoreChain();                          // 0.65.0, appended (an index is a sync bit)
			// 0.66.0, appended (an index is a sync bit): the secret quest "Shes Mocking You!" (Secrets.Witch), found when the witch first
			// gets away, done when she is killed; it says when she flies next. And the Elder Wand's artifact record (its chain comes
			// later: user, "i will give the Elder wand artifact chain on the future")
			Add(new ResearchNode {
				Name = ShesMockingYou, Tab = SecretsTab, Column = 11, Row = 0, Record = true, Reveal = static _ => false,
				IconTexture = "Cogpunk/Content/Secrets/Witch/MockingWitchIcon",
				Completed = static () => Secrets.Witch.MockingWitchSystem.Done,
				StatusText = static _ => Secrets.Witch.MockingWitchSystem.StatusText,
			});
			AddArtifactRecords(7, 8);
			// 0.67.0, appended (an index is a sync bit): "The King", the second and last step of the rat's quest (user: "add the final
			// second step for the rat secret quest called "The king" it is completed once the player defeats the rat king at the end of a
			// new invasion event called "rat fever""), under Loot Stolen: found once the thief is caught, done when the Rat King dies. And
			// The Shitgun's artifact record
			Add(new ResearchNode {
				Name = TheKing, Tab = SecretsTab, Column = 3, Row = 1, Record = true, Reveal = static _ => false, Links = new[] { LootStolen },
				IconTexture = "Cogpunk/Content/Secrets/RatFever/TheKingIcon",
				Completed = static () => Secrets.RatFever.RatFeverInvasion.Won,
				StatusText = static _ => Secrets.RatFever.RatFeverInvasion.StatusText,
			});
			AddArtifactRecords(8, 9);
			// 0.73.0: the secret quest "Gluttonous Snail" (user: "add a new pre hardmode secret quest called "Gluttonous Snail" that is unlocked
			// after a player finds and talks with the Magical Snail"): appended (an index is a sync bit). Then the Eternal Fruit's artifact
			// record, and the Rhino Helmet's, whose lore was written in 0.70.0 and whose record was never added
			Add(new ResearchNode {
				Name = GluttonousSnail, Tab = SecretsTab, Column = 12, Row = 0, Record = true, Reveal = static _ => false,
				IconTexture = "Cogpunk/Content/Secrets/GrottoGarden/GluttonousSnailIcon",
				Completed = static () => Secrets.GrottoGarden.GluttonousSnailSystem.Done,
				Failed = static () => Secrets.GrottoGarden.GluttonousSnailSystem.Failed,
				StatusText = static _ => Secrets.GrottoGarden.GluttonousSnailSystem.StatusText,
			});
			AddArtifactRecords(9, 11);
			// 0.78.0: the Irradiated Scales' artifact record; their chain is the user's to give ("i will give its artifact node chain on the future")
			AddArtifactRecords(11, 12);
			// 0.86.0, appended (an index is a sync bit): Pyromania, beside the sparks but none of their chain: it is there from the start (user: "add a new node to the mais research tab called
			// "pyromania" that costs a knowledge point")
			Add(new ResearchNode {
				Name = Pyromania, Branch = ResearchBranch.Sparks, Column = 2, Row = 0, Cost = 1, IconItem = ItemID.MolotovCocktail,
				Requires = new[] { TheBasics },
			});
			// 0.89.0, appended (an index is a sync bit): Very Cog, Very Punk, right over The Basics, once the four mechanical bosses are beaten; and the Orbullom's artifact record, whose lore was written in 0.80.0
			// and whose record was never added
			destroyerKey = KnowledgeTasks.Boss(NPCID.TheDestroyer);
			twinsKey = KnowledgeTasks.Boss(NPCID.Retinazer);                 // the pair counts under this one (ResearchWorld.CanonicalBoss)
			primeKey = KnowledgeTasks.Boss(NPCID.SkeletronPrime);
			mindKey = KnowledgeTasks.Boss(ModContent.NPCType<Bosses.LethalLearningMechanism.LethalLearningMechanism>());
			Add(new ResearchNode {
				Name = VeryCogVeryPunk, Branch = ResearchBranch.Utility, Column = 0, Row = 2, Cost = VeryCogVeryPunkCost,
				IconTexture = "Cogpunk/Content/Research/UI/VeryCogVeryPunk", Requires = new[] { TheBasics }, Reveal = static p => AllMechsDown(p),
			});
			AddArtifactRecords(12, 13);
			AddEternalFruitChain();                           // 0.90.0, appended (an index is a sync bit)
			AddAmberHammerChain();                            // 0.92.0, appended
			AddArtifactRecords(13, 14);                       // 0.92.0: The Reassemblers' record; their chain is the user's to give ("i will give the artifact node chain on future updates")
			AddOrbullomChain();                               // 0.94.0, appended
			AddRhinoHelmetChain();                            // 0.96.0, appended
			AddIrradiatedScalesChain();                       // 0.99.0, appended
			// 0.102.0, appended (an index is a sync bit): the Fundamental Ruins' secret quest, found with its altar, done when its drawing is whole; and the secret node it reveals, in the combat corner beside the Emperor Scorpion's
			Add(new ResearchNode {
				Name = PuzzlingAltar, Tab = SecretsTab, Column = 13, Row = 0, Record = true, Reveal = static _ => false,
				IconTexture = "Cogpunk/Content/Secrets/PuzzlingAltar/PuzzlingAltarIcon",
				Completed = static () => Secrets.PuzzlingAltar.PuzzlingAltarSystem.Done,
				StatusText = static _ => Secrets.PuzzlingAltar.PuzzlingAltarSystem.StatusText,
			});
			Add(new ResearchNode {
				Name = KnowledgeLostInTime, Branch = ResearchBranch.Combat, Column = 7, Row = -3, Cost = KnowledgeLostInTimeCost,
				IconTexture = "Cogpunk/Content/Secrets/PuzzlingAltar/KnowledgeLostInTime", Requires = new[] { TheBasics },
				Reveal = static _ => Secrets.PuzzlingAltar.PuzzlingAltarSystem.Done,
			});
			// 0.102.0, appended: the Hellish Data Center's secret quest, found with its vault's door (or the first coil that feeds), done as the door goes up; and the Tesla Coil's artifact record (its chain is the user's to give: "I will give the
			// artifact node chain later")
			Add(new ResearchNode {
				Name = CurrentAffairs, Tab = SecretsTab, Column = 14, Row = 0, Record = true, Reveal = static _ => false,
				IconTexture = "Cogpunk/Content/HellDataCenter/Vault/CurrentAffairsIcon",
				Completed = static () => HellDataCenter.Vault.CoilVault.Open,
				StatusText = static _ => HellDataCenter.Vault.CoilVault.StatusText,
			});
			AddArtifactRecords(14, 15);
			ResearchItems.BuildWoodTable();
			VerifyUniqueIcons();
		}

		private static string ReforgeProgress(Player player, int target) => Language.GetTextValue("Mods.Cogpunk.Research.ReforgeProgress",
			Math.Min(player.GetModPlayer<ResearchPlayer>().ReforgeCount, target), target);

		private static ResearchItemCost GlaiveJadeCost(int amount) =>
			new(static item => item.type == ModContent.ItemType<Gems.Items.Jade>(), amount, "Jade");

		private static void AddGlaiveChain() {
			int glaives = ModContent.ItemType<Bosses.Jadey.Weapons.JadeCursedGlaives>();
			string record = ArtifactNode(nameof(Bosses.Jadey.Weapons.JadeCursedGlaives));
			// Keep the original registration order and saved names. Rows and prerequisites set the visible order.
			Add(new ResearchNode {
				Name = Lapidate, Tab = ArtifactsTab, ArtifactItemType = glaives, Column = 0, Row = 3, IconItem = ItemID.Emerald,
				Requires = new[] { JadeTreatment }, Links = new[] { JadeTreatment },
				Items = new[] { GlaiveJadeCost(20), new ResearchItemCost(static item => item.type == ItemID.Bone, 15, "Bones") },
			});
			Add(new ResearchNode {
				Name = ThrowProficiency, Tab = ArtifactsTab, ArtifactItemType = glaives, Column = 0, Row = 1, IconItem = ItemID.NinjaHood,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] {
					GlaiveJadeCost(10),
					new ResearchItemCost(static item => item.type == ItemID.NinjaHood, 1, "NinjaHood"),
					new ResearchItemCost(static item => item.type == ItemID.NinjaShirt, 1, "NinjaShirt"),
					new ResearchItemCost(static item => item.type == ItemID.NinjaPants, 1, "NinjaPants"),
				},
			});
			Add(new ResearchNode {
				Name = JadeTreatment, Tab = ArtifactsTab, ArtifactItemType = glaives, Column = 0, Row = 2, IconItem = ItemID.LifeCrystal,
				Requires = new[] { ThrowProficiency }, Links = new[] { ThrowProficiency },
				Items = new[] { GlaiveJadeCost(15), new ResearchItemCost(static item => item.type == ItemID.LifeCrystal, 1, "LifeCrystal") },
			});
		}

		private static void AddFellGlaiveNodes() {
			int glaives = ModContent.ItemType<Bosses.Jadey.Weapons.JadeCursedGlaives>();
			Add(new ResearchNode {
				Name = FellEnergy, Tab = ArtifactsTab, ArtifactItemType = glaives, Column = 0, Row = 4, IconItem = ItemID.SoulofNight,
				Requires = new[] { Lapidate, JadeTreatment, ThrowProficiency }, Links = new[] { Lapidate },
				Items = new[] { GlaiveJadeCost(25), new ResearchItemCost(static item => item.type == ItemID.SoulofNight, 10, "SoulsOfNight") },
			});
			Add(new ResearchNode {
				Name = FellLink, Tab = ArtifactsTab, ArtifactItemType = glaives, Column = 0, Row = 5, IconItem = ItemID.RodofDiscord,
				Requires = new[] { FellEnergy }, Links = new[] { FellEnergy },
				Items = new[] { GlaiveJadeCost(30), new ResearchItemCost(static item => item.type == ItemID.SoulofMight, 1, "SoulsOfMight") },
			});
		}

		/// <summary>
		/// The Jade Cursed Glaives' last nodes (0.36.0, user, 2026-12-10), up from Fell Link: "1a - "jade demon glaive" costs 2
		/// knowledge points and ectoplasm" or "1b - "fellflame glaive" (same cost as 1a)", a fork ("the player can only choose one
		/// and the other gets locked forever": each branch's condition is "not the other", as the Jade Coin's loong and behemoth),
		/// each transforming the glaives for good (<see cref="Bosses.Jadey.Weapons.GlaiveForm"/>); then "2 - "curse of the fell
		/// omen" costs 3 knowledge points and solar fragments", reached from either branch. The item amounts are mine.
		/// </summary>
		private static void AddGlaiveForkNodes() {
			int glaives = ModContent.ItemType<Bosses.Jadey.Weapons.JadeCursedGlaives>();
			Add(new ResearchNode {
				Name = JadeDemonGlaive, Tab = ArtifactsTab, ArtifactItemType = glaives, Column = -1, Row = 6, Cost = GlaiveForkCost,
				IconTexture = "Cogpunk/Content/Bosses/Jadey/Weapons/JadeDemonGlaive_Node",
				Requires = new[] { FellLink }, Links = new[] { FellLink },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, GlaiveForkEctoplasm, "Ectoplasm") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(FellflameGlaive),
				ConditionText = static p => ForkText(p, FellflameGlaive),
			});
			Add(new ResearchNode {
				Name = FellflameGlaive, Tab = ArtifactsTab, ArtifactItemType = glaives, Column = 1, Row = 6, Cost = GlaiveForkCost,
				IconTexture = "Cogpunk/Content/Bosses/Jadey/Weapons/FellflameGlaive_Node",
				Requires = new[] { FellLink }, Links = new[] { FellLink },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, GlaiveForkEctoplasm, "Ectoplasm") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(JadeDemonGlaive),
				ConditionText = static p => ForkText(p, JadeDemonGlaive),
			});
			Add(new ResearchNode {
				Name = CurseOfTheFellOmen, Tab = ArtifactsTab, ArtifactItemType = glaives, Column = 0, Row = 7, Cost = FellOmenCost,
				IconItem = ItemID.FragmentSolar, Links = new[] { JadeDemonGlaive, FellflameGlaive },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.FragmentSolar, FellOmenFragments, "SolarFragments") },
				Condition = static p => {
					ResearchPlayer research = p.GetModPlayer<ResearchPlayer>();
					return research.Has(JadeDemonGlaive) || research.Has(FellflameGlaive);
				},
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(JadeDemonGlaive).DisplayName.Value,
					Get(FellflameGlaive).DisplayName.Value),
			});
		}

		/// <summary>
		/// "Wanted: Emperor Scorpion" and its reward (0.38.0, user, 2026-12-14: "another "wanted" quest called "wanted: emperor
		/// scorpion" (same stile as the other wanted quest ...) ... once killed it should reveal a secret node called "the dose makes
		/// the poison" that costs 2 knowledge points and makes so poison effects deal 2x damage (also effects the player)"). The quest
		/// is a record in the Secrets tab beside the other quests, filled in for every character of the world once its poster is
		/// taken (ResearchPlayer), done when the Emperor Scorpion dies; the node is a secret of the combat corner (beside Usurper),
		/// hidden until the quest is done in the world (and kept once seen). Its effect: <see cref="DosePoison"/>.
		/// </summary>
		private static void AddEmperorScorpionNodes() {
			Add(new ResearchNode {
				Name = WantedEmperorScorpion, Tab = SecretsTab, Column = 4, Row = 0, Record = true,
				IconTexture = "Cogpunk/Content/Secrets/Wanted/WantedScorpionIcon", Reveal = static _ => false,
				Completed = static () => Secrets.Wanted.WantedPosterSystem.EmperorScorpion.Done,
				StatusText = static _ => Secrets.Wanted.WantedPosterSystem.EmperorScorpion.Done ? null
					: Secrets.Wanted.WantedPosterSystem.EmperorScorpion.LastSeenText(),
			});
			Add(new ResearchNode {
				Name = TheDoseMakesThePoison, Branch = ResearchBranch.Combat, Column = 6, Row = -3, Cost = TheDoseMakesThePoisonCost,
				IconItem = ItemID.FlaskofPoison, Requires = new[] { TheBasics },
				Reveal = static _ => Secrets.Wanted.WantedPosterSystem.EmperorScorpion.Done,
				Passive = static p => p.GetModPlayer<DosePlayer>().Apply(),
			});
		}

		/// <summary>The Jade Coin's chain runs from its record to Jademancy 1, Green Target, then Jademancy 2.</summary>
		private static void AddJadeCoinChain() {
			int coin = ModContent.ItemType<Summons.JadeCoin>();
			string record = ArtifactNode(nameof(Summons.JadeCoin));
			Add(new ResearchNode {
				Name = Jademancy1, Tab = ArtifactsTab, ArtifactItemType = coin, Column = 0, Row = 1, Cost = 0, IconItem = ItemID.BeetleHusk,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ModContent.ItemType<Gems.Items.Jade>(), Jademancy1Jade, "Jade"),
					new ResearchItemCost(static item => ResearchItems.IsBugCritter(item), 1, "BugCritter"),
				},
			});
			// Keep the registration order so the existing research sync bits still identify the same nodes.
			Add(new ResearchNode {
				Name = Jademancy2, Tab = ArtifactsTab, ArtifactItemType = coin, Column = 0, Row = 3, Cost = 0, IconItem = ItemID.GolemFist,
				Requires = new[] { GreenTarget }, Links = new[] { GreenTarget },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ModContent.ItemType<Gems.Items.Jade>(), Jademancy2Jade, "Jade"),
					new ResearchItemCost(static item => item.type == ItemID.Bone, Jademancy2Bones, "Bones"),
				},
			});
			Add(new ResearchNode {
				Name = GreenTarget, Tab = ArtifactsTab, ArtifactItemType = coin, Column = 0, Row = 2, Cost = 0, IconItem = ItemID.TargetDummy,
				Requires = new[] { Jademancy1 }, Links = new[] { Jademancy1 },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ModContent.ItemType<Gems.Items.Jade>(), GreenTargetJade, "Jade"),
					new ResearchItemCost(static item => item.type == ItemID.LifeCrystal, 1, "LifeCrystal"),
				},
			});
			// 0.22.0 (user: "add a hidden node that requires all buff stations to be arround the player, and makes so all buff
			// stattions buff are permanent (keep even after the player dies). it should cost 3 research points"): hidden until
			// every station is around the player (ResearchBuffet: a bounded scan, at most every 30 ticks), the same to unlock;
			// beside Rest in Peace, the other death node, on the utility rows' top (row 4 with Stop Right There).
			Add(new ResearchNode {
				Name = Buffet, Branch = ResearchBranch.Utility, Column = -1, Row = 4, Cost = BuffetCost, IconItem = ItemID.SliceOfCake,
				Requires = new[] { TheBasics },
				Reveal = static p => ResearchBuffet.AllStationsNearby(p),
				Condition = static p => ResearchBuffet.AllStationsNearby(p),
				ConditionText = static p => ResearchBuffet.StationsText(p),
			});
			// 0.24.0: the Mechactus Core's record (Mechactus's artifact), appended at the end: a node's index is its sync bit.
			AddArtifactRecords(3, 4);
			Add(new ResearchNode {
				Name = PenetratingThorns, Branch = ResearchBranch.Cactus, Column = -4, Row = 0, Cost = 1,
				IconItem = ModContent.ItemType<Desert.Weapons.Cakti>(), Requires = new[] { CactusHandling }, Links = new[] { CactusHandling },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().FoundCactusBlock,
			});
			Add(new ResearchNode {
				Name = JadeInfusedThorns, Branch = ResearchBranch.Gems, Column = -6, Row = 3, Cost = 2,
				IconItem = ModContent.ItemType<Manuals.Items.JadeShaperManual>(), Requires = new[] { TheBasics },
				Reveal = static p => ReadManual(p, nameof(Manuals.Items.JadeShaperManual)),
			});
			Add(new ResearchNode {
				Name = SecondWind, Branch = ResearchBranch.Utility, Column = -2, Row = 3, Cost = 0,
				IconItem = ItemID.HeartLantern, Requires = new[] { TheBasics },
				Reveal = static p => Math.Max(p.statLifeMax, p.statLifeMax2) >= ResearchRespawnPlayer.RequiredLife,
				Items = new[] {
					new ResearchItemCost(static item => item.type == ItemID.LifeCrystal, 1, "LifeCrystal"),
					new ResearchItemCost(static item => item.type == ItemID.FallenStar, 1, "FallenStar"),
				},
			});
			Add(new ResearchNode {
				Name = ToxicSpikes, Branch = ResearchBranch.Cactus, Column = -5, Row = 0, Cost = 2, IconItem = ItemID.Stinger,
				Requires = new[] { PenetratingThorns }, Links = new[] { PenetratingThorns },
				Reveal = static p => p.GetModPlayer<ResearchPlayer>().FoundCactusBlock,
			});
		}

		/// <summary>
		/// The Jade Coin's chain, second half (0.34.0, user, 2026-12-10: "add more nodes to the jade coin artifact chain"), up from
		/// Jademancy 2: Healing Properties (25 Jade and 15 Crystal Shards: regeneration with a jade summon, <see
		/// cref="Summons.JadeSpirit.HealingProperties"/>); the fork, the Jade Loong (2 points and Souls of Might) or the Jade Behemoth
		/// (2 points and Souls of Sight), "one blocks when the other is unlocked, then the paths unite on the following node"; the
		/// Jade Nova (2 points and Ectoplasm, <see cref="Summons.JadeNovaPlayer"/>); the Jade Menagerie (3 points and Stardust
		/// Fragments: every form at once, <see cref="Summons.JadeSpirit.Menagerie"/>). The item amounts are mine.
		/// </summary>
		private static void AddJadeCoinChain2() {
			int coin = ModContent.ItemType<Summons.JadeCoin>();
			Add(new ResearchNode {
				Name = HealingProperties, Tab = ArtifactsTab, ArtifactItemType = coin, Column = 0, Row = 4, Cost = 0, IconItem = ItemID.RegenerationPotion,
				Requires = new[] { Jademancy2 }, Links = new[] { Jademancy2 },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ModContent.ItemType<Gems.Items.Jade>(), HealingPropertiesJade, "Jade"),
					new ResearchItemCost(static item => item.type == ItemID.CrystalShard, HealingPropertiesShards, "CrystalShards"),
				},
				Passive = Summons.JadeSpirit.HealingProperties,
			});
			Add(new ResearchNode {
				Name = JadeLoong, Tab = ArtifactsTab, ArtifactItemType = coin, Column = -1, Row = 5, Cost = JadeForkCost, IconItem = ItemID.SoulofMight,
				Requires = new[] { HealingProperties }, Links = new[] { HealingProperties },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.SoulofMight, JadeForkSouls, "SoulsOfMight") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(JadeBehemoth),
				ConditionText = static p => ForkText(p, JadeBehemoth),
			});
			Add(new ResearchNode {
				Name = JadeBehemoth, Tab = ArtifactsTab, ArtifactItemType = coin, Column = 1, Row = 5, Cost = JadeForkCost, IconItem = ItemID.SoulofSight,
				Requires = new[] { HealingProperties }, Links = new[] { HealingProperties },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.SoulofSight, JadeForkSouls, "SoulsOfSight") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(JadeLoong),
				ConditionText = static p => ForkText(p, JadeLoong),
			});
			Add(new ResearchNode {
				Name = JadeNova, Tab = ArtifactsTab, ArtifactItemType = coin, Column = 0, Row = 6, Cost = JadeNovaCost, IconItem = ItemID.Ectoplasm,
				Links = new[] { JadeLoong, JadeBehemoth },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, JadeNovaEctoplasm, "Ectoplasm") },
				Condition = static p => {
					ResearchPlayer research = p.GetModPlayer<ResearchPlayer>();
					return research.Has(JadeLoong) || research.Has(JadeBehemoth);
				},
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(JadeLoong).DisplayName.Value,
					Get(JadeBehemoth).DisplayName.Value),
			});
			Add(new ResearchNode {
				Name = JadeMenagerie, Tab = ArtifactsTab, ArtifactItemType = coin, Column = 0, Row = 7, Cost = JadeMenagerieCost,
				IconItem = ItemID.FragmentStardust, Requires = new[] { JadeNova }, Links = new[] { JadeNova },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.FragmentStardust, JadeMenagerieFragments, "StardustFragments") },
			});
		}

		private static ResearchItemCost HonorBrassCost(int amount) =>
			new(static item => item.type == ModContent.ItemType<OldBrassTown.Items.TarnishedBrassBar>(), amount, "TarnishedBrassBars");

		private static void AddStarOfHonorChain() {
			int star = ModContent.ItemType<OldBrassTown.Accessories.StarOfHonor>();
			string record = ArtifactNode(nameof(OldBrassTown.Accessories.StarOfHonor));
			Add(new ResearchNode {
				Name = BlindSpot, Tab = ArtifactsTab, ArtifactItemType = star, Column = 0, Row = 1, IconItem = ItemID.Blindfold,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] { HonorBrassCost(8), new ResearchItemCost(static item => item.type == ItemID.Bone, 15, "Bones") },
			});
			Add(new ResearchNode {
				Name = ThatHitTheSpot, Tab = ArtifactsTab, ArtifactItemType = star, Column = 0, Row = 2, IconItem = ItemID.ManaPotion,
				Requires = new[] { BlindSpot }, Links = new[] { BlindSpot },
				Items = new[] { HonorBrassCost(10), new ResearchItemCost(static item => item.type == ItemID.LifeCrystal, 1, "LifeCrystal") },
			});
			Add(new ResearchNode {
				Name = SharedHonor, Tab = ArtifactsTab, ArtifactItemType = star, Column = 0, Row = 3, IconItem = ItemID.PalladiumBar,
				Requires = new[] { ThatHitTheSpot }, Links = new[] { ThatHitTheSpot },
				Items = new[] {
					HonorBrassCost(12),
					new ResearchItemCost(static item => item.type is ItemID.CobaltBar or ItemID.PalladiumBar, 10, "EarlyHardmodeBars"),
				},
			});
			ResearchItemCost[] copCost = { HonorBrassCost(15), new(static item => item.type == ItemID.SoulofSight, 10, "SoulsOfSight") };
			Add(new ResearchNode {
				Name = BadCop, Tab = ArtifactsTab, ArtifactItemType = star, Column = -1, Row = 4, IconItem = ItemID.Revolver,
				Requires = new[] { SharedHonor }, Links = new[] { SharedHonor }, Items = copCost,
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(GoodCop),
				ConditionText = static p => ForkText(p, GoodCop),
			});
			Add(new ResearchNode {
				Name = GoodCop, Tab = ArtifactsTab, ArtifactItemType = star, Column = 1, Row = 4, IconItem = ItemID.CobaltShield,
				Requires = new[] { SharedHonor }, Links = new[] { SharedHonor }, Items = copCost,
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(BadCop),
				ConditionText = static p => ForkText(p, BadCop),
			});
			Add(new ResearchNode {
				Name = ShiningStar, Tab = ArtifactsTab, ArtifactItemType = star, Column = 0, Row = 5, IconItem = ItemID.HolyArrow,
				Links = new[] { BadCop, GoodCop },
				Items = new[] { HonorBrassCost(18), new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, 12, "Ectoplasm") },
				Condition = static p => {
					ResearchPlayer research = p.GetModPlayer<ResearchPlayer>();
					return research.Has(BadCop) || research.Has(GoodCop);
				},
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(BadCop).DisplayName.Value,
					Get(GoodCop).DisplayName.Value),
			});
			Add(new ResearchNode {
				Name = StarPlatinum, Tab = ArtifactsTab, ArtifactItemType = star, Column = 0, Row = 6, IconItem = ItemID.FragmentVortex,
				Requires = new[] { ShiningStar }, Links = new[] { ShiningStar },
				Items = new[] { HonorBrassCost(24), new ResearchItemCost(static item => item.type == ItemID.FragmentVortex, 20, "VortexFragments") },
			});
		}

		private static void AddGhedalariMaskChain() {
			int mask = ModContent.ItemType<Secrets.CulturalTreasure.AncientGhedalarGoldBar>();
			string record = ArtifactNode(nameof(Secrets.CulturalTreasure.AncientGhedalarGoldBar));
			Add(new ResearchNode {
				Name = GhedalariMaskShiny, Tab = ArtifactsTab, ArtifactItemType = mask, Column = 0, Row = 1,
				IconItem = ItemID.UltrabrightTorch, Requires = new[] { record }, Links = new[] { record },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.Torch, 10, "Torches") },
				Condition = static p => Secrets.CulturalTreasure.AncientGhedalarGoldBar.FindCarried(p, out _) != null,
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Artifacts.CarryGhedalarGoldBar"),
			});
			Add(new ResearchNode {
				Name = GhedalariMaskWarming, Tab = ArtifactsTab, ArtifactItemType = mask, Column = 0, Row = 2, Cost = 1,
				IconItem = ItemID.Campfire, Requires = new[] { GhedalariMaskShiny }, Links = new[] { GhedalariMaskShiny },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.Campfire, 1, "Campfire") },
			});
			Add(new ResearchNode {
				Name = GhedalariMaskUplifting, Tab = ArtifactsTab, ArtifactItemType = mask, Column = 0, Row = 3, Cost = 1,
				IconItem = ItemID.StarinaBottle, Requires = new[] { GhedalariMaskWarming }, Links = new[] { GhedalariMaskWarming },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ItemID.HeartLantern, 1, "HeartLantern"),
					new ResearchItemCost(static item => item.type == ItemID.StarinaBottle, 1, "StarInABottle"),
				},
			});
			Add(new ResearchNode {
				Name = GhedalariMaskWarding, Tab = ArtifactsTab, ArtifactItemType = mask, Column = 0, Row = 4, Cost = 1,
				IconItem = ItemID.CatBast, Requires = new[] { GhedalariMaskUplifting }, Links = new[] { GhedalariMaskUplifting },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.CatBast, 1, "BastStatue") },
			});
			Add(new ResearchNode {
				Name = GhedalariMaskPeacefull, Tab = ArtifactsTab, ArtifactItemType = mask, Column = -1, Row = 5, Cost = 1,
				IconItem = ItemID.PeaceCandle, Requires = new[] { GhedalariMaskWarding }, Links = new[] { GhedalariMaskWarding },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.PeaceCandle, 1, "PeaceCandle") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(GhedalariMaskChaotic),
				ConditionText = static p => ForkText(p, GhedalariMaskChaotic),
			});
			Add(new ResearchNode {
				Name = GhedalariMaskChaotic, Tab = ArtifactsTab, ArtifactItemType = mask, Column = 1, Row = 5, Cost = 1,
				IconItem = ItemID.WaterCandle, Requires = new[] { GhedalariMaskWarding }, Links = new[] { GhedalariMaskWarding },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.WaterCandle, 1, "WaterCandle") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(GhedalariMaskPeacefull),
				ConditionText = static p => ForkText(p, GhedalariMaskPeacefull),
			});
		}

		/// <summary>
		/// The Mechactus Core's chain (0.65.0, user, 2026-12-23): Extended Duration, Reinforced Plates, the fork "How Do They Find
		/// Their Target?" (3a) or "Pointy" (3b), Upgraded, Spiked, Self Destruction. Items only, no knowledge points: the user named
		/// a material for each.
		/// </summary>
		private static void AddMechactusCoreChain() {
			int core = ModContent.ItemType<Bosses.Mechactus.Items.MechactusCore>();
			string record = ArtifactNode(nameof(Bosses.Mechactus.Items.MechactusCore));
			Add(new ResearchNode {
				Name = CoreDuration, Tab = ArtifactsTab, ArtifactItemType = core, Column = 0, Row = 1, IconItem = ItemID.Stopwatch,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.MeteoriteBar, CoreDurationMeteorite, "MeteoriteBars") },
			});
			Add(new ResearchNode {
				Name = CorePlates, Tab = ArtifactsTab, ArtifactItemType = core, Column = 0, Row = 2, IconItem = ItemID.TitaniumBreastplate,
				Requires = new[] { CoreDuration }, Links = new[] { CoreDuration },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ItemID.Bone, CorePlatesBones, "Bones"),
					new ResearchItemCost(static item => item.type == ItemID.LifeCrystal, 1, "LifeCrystal"),
				},
			});
			ResearchItemCost[] forkCost = {
				WireCost(CoreForkWire), new(static item => item.type == ItemID.HellstoneBar, CoreForkHellstone, "HellstoneBars"),
			};
			Add(new ResearchNode {
				Name = CoreHoming, Tab = ArtifactsTab, ArtifactItemType = core, Column = -1, Row = 3, IconItem = ItemID.MiniNukeI,
				Requires = new[] { CorePlates }, Links = new[] { CorePlates }, Items = forkCost,
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(CorePointy),
				ConditionText = static p => ForkText(p, CorePointy),
			});
			Add(new ResearchNode {
				Name = CorePointy, Tab = ArtifactsTab, ArtifactItemType = core, Column = 1, Row = 3, IconItem = ItemID.Spike,
				Requires = new[] { CorePlates }, Links = new[] { CorePlates }, Items = forkCost,
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(CoreHoming),
				ConditionText = static p => ForkText(p, CoreHoming),
			});
			Add(new ResearchNode {
				Name = CoreUpgraded, Tab = ArtifactsTab, ArtifactItemType = core, Column = 0, Row = 4, IconItem = ItemID.LightningBoots,
				Links = new[] { CoreHoming, CorePointy },
				Items = new[] {
					WireCost(CoreUpgradedWire),
					new ResearchItemCost(static item => item.type == ModContent.ItemType<CogCultists.Items.EnchantedCog>(), CoreUpgradedCogs, "EnchantedCogs"),
				},
				Condition = static p => {
					ResearchPlayer research = p.GetModPlayer<ResearchPlayer>();
					return research.Has(CoreHoming) || research.Has(CorePointy);
				},
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(CoreHoming).DisplayName.Value,
					Get(CorePointy).DisplayName.Value),
			});
			Add(new ResearchNode {
				Name = CoreSpiked, Tab = ArtifactsTab, ArtifactItemType = core, Column = 0, Row = 5, IconItem = ItemID.SpikyBall,
				Requires = new[] { CoreUpgraded }, Links = new[] { CoreUpgraded },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ItemID.SoulofMight, CoreSpikedSouls, "SoulsOfMight"),
					new ResearchItemCost(static item => item.type == ItemID.SoulofSight, CoreSpikedSouls, "SoulsOfSight"),
				},
			});
			Add(new ResearchNode {
				Name = CoreSelfDestruct, Tab = ArtifactsTab, ArtifactItemType = core, Column = 0, Row = 6, IconItem = ItemID.Detonator,
				Requires = new[] { CoreSpiked }, Links = new[] { CoreSpiked },
				Items = new[] {
					WireCost(CoreSelfDestructWire),
					new ResearchItemCost(static item => item.type == ItemID.LunarTabletFragment, CoreSelfDestructFragments, "SolarTabletFragments"),
				},
			});
		}

		/// <summary>
		/// The Eternal Fruit's chain (0.90.0, user, 2026-12-29): Yummers, Glazed, Life Changing, Palate Cleanser, the fork "Fruit of Life" (5a) or "Fruit of Death" (5b), Flavour Explosion. "costs any food
		/// item", "costs 5 honey bottles and a moonglow plant", "costs a heart crystal a mana star and bones", "costs souls of light and dark", "costs clorophyte and light shard", "costs clorophyte and dark
		/// shard", "should cost a knowledge point and solar tablet fragments".
		/// </summary>
		private static void AddEternalFruitChain() {
			int fruit = ModContent.ItemType<Secrets.GrottoGarden.EternalFruit>();
			string record = ArtifactNode(nameof(Secrets.GrottoGarden.EternalFruit));
			const string icons = "Cogpunk/Content/Secrets/GrottoGarden/Nodes/";
			Add(new ResearchNode {
				Name = Yummers, Tab = ArtifactsTab, ArtifactItemType = fruit, Column = 0, Row = 1, IconTexture = icons + Yummers,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] { new ResearchItemCost(static item => ResearchCrafting.IsFood(item), 1, "AnyFood") },
			});
			Add(new ResearchNode {
				Name = Glazed, Tab = ArtifactsTab, ArtifactItemType = fruit, Column = 0, Row = 2, IconTexture = icons + Glazed,
				Requires = new[] { Yummers }, Links = new[] { Yummers },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ItemID.BottledHoney, GlazedHoney, "BottledHoney"),
					new ResearchItemCost(static item => item.type == ItemID.Moonglow, 1, "Moonglow"),
				},
			});
			Add(new ResearchNode {
				Name = LifeChanging, Tab = ArtifactsTab, ArtifactItemType = fruit, Column = 0, Row = 3, IconTexture = icons + LifeChanging,
				Requires = new[] { Glazed }, Links = new[] { Glazed },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ItemID.LifeCrystal, 1, "LifeCrystal"),
					new ResearchItemCost(static item => item.type == ItemID.ManaCrystal, 1, "ManaCrystal"),
					new ResearchItemCost(static item => item.type == ItemID.Bone, LifeChangingBones, "Bones"),
				},
			});
			Add(new ResearchNode {
				Name = PalateCleanser, Tab = ArtifactsTab, ArtifactItemType = fruit, Column = 0, Row = 4, IconTexture = icons + PalateCleanser,
				Requires = new[] { LifeChanging }, Links = new[] { LifeChanging },
				Items = new[] {
					new ResearchItemCost(static item => item.type == ItemID.SoulofLight, PalateSouls, "SoulsOfLight"),
					new ResearchItemCost(static item => item.type == ItemID.SoulofNight, PalateSouls, "SoulsOfNight"),
				},
			});
			Add(new ResearchNode {
				Name = FruitOfLife, Tab = ArtifactsTab, ArtifactItemType = fruit, Column = -1, Row = 5, IconTexture = icons + FruitOfLife,
				Requires = new[] { PalateCleanser }, Links = new[] { PalateCleanser },
				Items = new[] { ChlorophyteCost(), new ResearchItemCost(static item => item.type == ItemID.LightShard, 1, "LightShard") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(FruitOfDeath),
				ConditionText = static p => ForkText(p, FruitOfDeath),
			});
			Add(new ResearchNode {
				Name = FruitOfDeath, Tab = ArtifactsTab, ArtifactItemType = fruit, Column = 1, Row = 5, IconTexture = icons + FruitOfDeath,
				Requires = new[] { PalateCleanser }, Links = new[] { PalateCleanser },
				Items = new[] { ChlorophyteCost(), new ResearchItemCost(static item => item.type == ItemID.DarkShard, 1, "DarkShard") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(FruitOfLife),
				ConditionText = static p => ForkText(p, FruitOfLife),
			});
			Add(new ResearchNode {
				Name = FlavourExplosion, Tab = ArtifactsTab, ArtifactItemType = fruit, Column = 0, Row = 6, Cost = FlavourExplosionCost, IconTexture = icons + FlavourExplosion,
				Links = new[] { FruitOfLife, FruitOfDeath },
				Items = new[] { new ResearchItemCost(static item => item.type == ItemID.LunarTabletFragment, FlavourExplosionFragments, "SolarTabletFragments") },
				Condition = static p => {
					ResearchPlayer research = p.GetModPlayer<ResearchPlayer>();
					return research.Has(FruitOfLife) || research.Has(FruitOfDeath);
				},
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(FruitOfLife).DisplayName.Value, Get(FruitOfDeath).DisplayName.Value),
			});
		}

		/// <summary>The Orbullom's chain (0.95.0): up from its record, a fork, together again. Each step takes Fallen Stars and something of its stage. In the order it was added in: a node's index is a sync bit.</summary>
		private static void AddOrbullomChain() {
			int orb = ModContent.ItemType<Artifacts.Orbullom.Orbullom>();
			string record = ArtifactNode(nameof(Artifacts.Orbullom.Orbullom));
			const string icons = "Cogpunk/Content/Artifacts/Orbullom/Node_";
			static ResearchItemCost Stars(int amount) => new(static item => item.type == ItemID.FallenStar, amount, "FallenStar");
			static ResearchItemCost One(int type, string text) => new(item => item.type == type, 1, text);
			static string SkillKey(Player _) => Artifacts.Orbullom.OrbullomSkill.BoundKey() is string key ? Language.GetTextValue("Mods.Cogpunk.Research.OrbSkillKey", key) : Language.GetTextValue("Mods.Cogpunk.Research.OrbSkillUnbound");
			Add(new ResearchNode {
				Name = ShootingStar, Tab = ArtifactsTab, ArtifactItemType = orb, Column = 0, Row = 1, IconTexture = icons + ShootingStar,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] { Stars(10), new ResearchItemCost(static item => item.type == ItemID.MeteoriteBar, OrbMeteorite, "MeteoriteBars") },
			});
			Add(new ResearchNode {
				Name = WishingStar, Tab = ArtifactsTab, ArtifactItemType = orb, Column = 0, Row = 2, IconTexture = icons + WishingStar,
				Requires = new[] { ShootingStar }, Links = new[] { ShootingStar },
				Items = new[] { Stars(15), new ResearchItemCost(static item => item.type == ItemID.CrystalShard, OrbCrystals, "CrystalShards") },
			});
			Add(new ResearchNode {
				Name = Alignment, Tab = ArtifactsTab, ArtifactItemType = orb, Column = 0, Row = 3, IconTexture = icons + Alignment,
				Requires = new[] { WishingStar }, Links = new[] { WishingStar },
				Items = new[] { Stars(20), new ResearchItemCost(static item => item.type == ItemID.SoulofSight, OrbSight, "SoulsOfSight") },
			});
			Add(new ResearchNode {
				Name = Constellation, Tab = ArtifactsTab, ArtifactItemType = orb, Column = 0, Row = 4, IconTexture = icons + Constellation,
				Requires = new[] { Alignment }, Links = new[] { Alignment },
				Items = new[] {
					Stars(20), One(ItemID.SoulofMight, "SoulsOfMight"), One(ItemID.SoulofSight, "SoulsOfSight"), One(ItemID.SoulofFright, "SoulsOfFright"),
					One(ModContent.ItemType<Bosses.LethalLearningMechanism.Items.SoulOfInsight>(), "SoulsOfInsight"),
				},
			});
			Add(new ResearchNode {
				Name = BlackHole, Tab = ArtifactsTab, ArtifactItemType = orb, Column = -1, Row = 5, Cost = OrbForkCost, IconTexture = icons + BlackHole,
				Requires = new[] { Constellation }, Links = new[] { Constellation },
				Items = new[] { Stars(25), new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, OrbForkEctoplasm, "Ectoplasm") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(SecondSun),
				ConditionText = static p => ForkText(p, SecondSun),
				StatusText = SkillKey,
			});
			Add(new ResearchNode {
				Name = SecondSun, Tab = ArtifactsTab, ArtifactItemType = orb, Column = 1, Row = 5, Cost = OrbForkCost, IconTexture = icons + SecondSun,
				Requires = new[] { Constellation }, Links = new[] { Constellation },
				Items = new[] { Stars(25), new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, OrbForkEctoplasm, "Ectoplasm") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(BlackHole),
				ConditionText = static p => ForkText(p, BlackHole),
				StatusText = SkillKey,
			});
			Add(new ResearchNode {
				Name = CosmicRevelation, Tab = ArtifactsTab, ArtifactItemType = orb, Column = 0, Row = 6, Cost = OrbLastCost, IconTexture = icons + CosmicRevelation, Links = new[] { BlackHole, SecondSun },
				Items = new[] { Stars(40), new ResearchItemCost(static item => item.type == ItemID.FragmentNebula, OrbLastFragments, "NebulaFragments") },
				Condition = static p => p.GetModPlayer<ResearchPlayer>().Has(BlackHole) || p.GetModPlayer<ResearchPlayer>().Has(SecondSun),
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(BlackHole).DisplayName.Value, Get(SecondSun).DisplayName.Value),
				StatusText = SkillKey,
			});
		}

		/// <summary>The Rhino Helmet's (0.96.0), up from its record: four steps, the fork (Beetle Husks), and a last one reached from either side. Every step takes scales of the nagas it was won among, and something of its
		/// stage. In the order it was added in: a node's index is a sync bit.</summary>
		private static void AddRhinoHelmetChain() {
			int helm = ModContent.ItemType<Bosses.Bezorro.Items.RhinoHelmet>();
			string record = ArtifactNode(nameof(Bosses.Bezorro.Items.RhinoHelmet));
			const string icons = "Cogpunk/Content/Bosses/Bezorro/Items/Node_";
			static ResearchItemCost Scales(int amount) => new(static item => item.type == ModContent.ItemType<Secrets.Nagas.NagaScale>(), amount, "NagaScales");
			static string SkillKey(Player _) => Bosses.Bezorro.Items.RhinoSkillSystem.BoundKey() is string key ? Language.GetTextValue("Mods.Cogpunk.Research.RhinoKey", key) : Language.GetTextValue("Mods.Cogpunk.Research.RhinoUnbound");
			Add(new ResearchNode {
				Name = ThickSkinned, Tab = ArtifactsTab, ArtifactItemType = helm, Column = 0, Row = 1, IconTexture = icons + ThickSkinned,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] { Scales(10), new ResearchItemCost(static item => item.type == ItemID.SoulofMight, RhinoMight, "SoulsOfMight") },
			});
			Add(new ResearchNode {
				Name = Rhinoplasty, Tab = ArtifactsTab, ArtifactItemType = helm, Column = 0, Row = 2, IconTexture = icons + Rhinoplasty,
				Requires = new[] { ThickSkinned }, Links = new[] { ThickSkinned },
				Items = new[] { Scales(10), new ResearchItemCost(static item => item.type == ItemID.ChlorophyteBar, RhinoChlorophyte, "ChlorophyteBars") },
			});
			Add(new ResearchNode {
				Name = HeadFirst, Tab = ArtifactsTab, ArtifactItemType = helm, Column = 0, Row = 3, IconTexture = icons + HeadFirst,
				Requires = new[] { Rhinoplasty }, Links = new[] { Rhinoplasty },
				Items = new[] { Scales(15), new ResearchItemCost(static item => item.type == ItemID.TurtleShell, RhinoShells, "TurtleShell") },
			});
			Add(new ResearchNode {
				Name = Beetlemania, Tab = ArtifactsTab, ArtifactItemType = helm, Column = 0, Row = 4, IconTexture = icons + Beetlemania,
				Requires = new[] { HeadFirst }, Links = new[] { HeadFirst },
				Items = new[] { Scales(15), new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, RhinoEctoplasm, "Ectoplasm") },
			});
			Add(new ResearchNode {
				Name = Kabuto, Tab = ArtifactsTab, ArtifactItemType = helm, Column = -1, Row = 5, Cost = RhinoForkCost, IconTexture = icons + Kabuto,
				Requires = new[] { Beetlemania }, Links = new[] { Beetlemania },
				Items = new[] { Scales(20), new ResearchItemCost(static item => item.type == ItemID.BeetleHusk, RhinoHusks, "BeetleHusks") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(Juggernaut),
				ConditionText = static p => ForkText(p, Juggernaut),
				StatusText = SkillKey,
			});
			Add(new ResearchNode {
				Name = Juggernaut, Tab = ArtifactsTab, ArtifactItemType = helm, Column = 1, Row = 5, Cost = RhinoForkCost, IconTexture = icons + Juggernaut,
				Requires = new[] { Beetlemania }, Links = new[] { Beetlemania },
				Items = new[] { Scales(20), new ResearchItemCost(static item => item.type == ItemID.BeetleHusk, RhinoHusks, "BeetleHusks") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(Kabuto),
				ConditionText = static p => ForkText(p, Kabuto),
				StatusText = SkillKey,
			});
			Add(new ResearchNode {
				Name = Stampede, Tab = ArtifactsTab, ArtifactItemType = helm, Column = 0, Row = 6, Cost = RhinoLastCost, IconTexture = icons + Stampede, Links = new[] { Kabuto, Juggernaut },
				Items = new[] { Scales(30), new ResearchItemCost(static item => item.type == ItemID.FragmentSolar, RhinoLastFragments, "SolarFragments") },
				Condition = static p => p.GetModPlayer<ResearchPlayer>().Has(Kabuto) || p.GetModPlayer<ResearchPlayer>().Has(Juggernaut),
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(Kabuto).DisplayName.Value, Get(Juggernaut).DisplayName.Value),
			});
		}

		/// <summary>The Irradiated Scales' (0.99.0; the user's own since 0.100.0), up from their record: four steps, the fork, and a last one reached from either side. Every step asks for Glowing Residue, what the sludge she lived in dries to, and for something
		/// of its own time: Plantera's jungle, the dungeon after her, Golem and the temple's own reactor cells, the pillars.</summary>
		private static void AddIrradiatedScalesChain() {
			int scales = ModContent.ItemType<DisposalFacility.Items.IrradiatedScales>();
			string record = ArtifactNode(nameof(DisposalFacility.Items.IrradiatedScales));
			const string icons = "Cogpunk/Content/DisposalFacility/Scales/Node_";
			static ResearchItemCost Residue(int amount) => new(static item => item.type == ModContent.ItemType<DisposalFacility.Items.GlowingResidue>(), amount, "GlowingResidue");
			Add(new ResearchNode {
				Name = GeigerCounter, Tab = ArtifactsTab, ArtifactItemType = scales, Column = 0, Row = 1, IconTexture = icons + GeigerCounter,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] { Residue(10), new ResearchItemCost(static item => item.type == ItemID.ChlorophyteBar, ScalesChlorophyte, "ChlorophyteBars") },
			});
			Add(new ResearchNode {
				Name = Decontamination, Tab = ArtifactsTab, ArtifactItemType = scales, Column = 0, Row = 2, IconTexture = icons + Decontamination,
				Requires = new[] { GeigerCounter }, Links = new[] { GeigerCounter },
				Items = new[] { Residue(10), new ResearchItemCost(static item => item.type == ItemID.LifeFruit, ScalesLifeFruit, "LifeFruit") },
			});
			Add(new ResearchNode {
				Name = ChainReaction, Tab = ArtifactsTab, ArtifactItemType = scales, Column = 0, Row = 3, IconTexture = icons + ChainReaction,
				Requires = new[] { Decontamination }, Links = new[] { Decontamination },
				Items = new[] { Residue(15), new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, ScalesEctoplasm, "Ectoplasm") },
			});
			Add(new ResearchNode {
				Name = HotZone, Tab = ArtifactsTab, ArtifactItemType = scales, Column = 0, Row = 4, IconTexture = icons + HotZone,
				Requires = new[] { ChainReaction }, Links = new[] { ChainReaction },
				Items = new[] { Residue(15), new ResearchItemCost(static item => item.type == ItemID.BeetleHusk, ScalesHusks, "BeetleHusks") },
			});
			Add(new ResearchNode {
				Name = CriticalMass, Tab = ArtifactsTab, ArtifactItemType = scales, Column = -1, Row = 5, Cost = ScalesForkCost, IconTexture = icons + CriticalMass,
				Requires = new[] { HotZone }, Links = new[] { HotZone },
				Items = new[] { Residue(20), new ResearchItemCost(static item => item.type == ItemID.LihzahrdPowerCell, ScalesCells, "PowerCells") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(HalfLife),
				ConditionText = static p => ForkText(p, HalfLife),
			});
			Add(new ResearchNode {
				Name = HalfLife, Tab = ArtifactsTab, ArtifactItemType = scales, Column = 1, Row = 5, Cost = ScalesForkCost, IconTexture = icons + HalfLife,
				Requires = new[] { HotZone }, Links = new[] { HotZone },
				Items = new[] { Residue(20), new ResearchItemCost(static item => item.type == ItemID.LihzahrdPowerCell, ScalesCells, "PowerCells") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(CriticalMass),
				ConditionText = static p => ForkText(p, CriticalMass),
			});
			Add(new ResearchNode {
				Name = OmegaRay, Tab = ArtifactsTab, ArtifactItemType = scales, Column = 0, Row = 6, Cost = ScalesLastCost, IconTexture = icons + OmegaRay, Links = new[] { CriticalMass, HalfLife },
				Items = new[] {
					Residue(30),
					new ResearchItemCost(static item => item.type is ItemID.FragmentSolar or ItemID.FragmentVortex or ItemID.FragmentNebula or ItemID.FragmentStardust, ScalesFragments, "LunarFragments"),
				},
				Condition = static p => p.GetModPlayer<ResearchPlayer>().Has(CriticalMass) || p.GetModPlayer<ResearchPlayer>().Has(HalfLife),
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(CriticalMass).DisplayName.Value, Get(HalfLife).DisplayName.Value),
			});
		}

		/// <summary>The Amber Hammer's (0.92.0; the user's own since 0.93.0), up from its record: four steps, the fork (Ectoplasm, as the glaives' and the coin's), and a last one reached from either side. Every step
		/// asks for amber.</summary>
		private static void AddAmberHammerChain() {
			int hammer = ModContent.ItemType<Secrets.WellPreserved.AmberHammer>();
			string record = ArtifactNode(nameof(Secrets.WellPreserved.AmberHammer));
			const string icons = "Cogpunk/Content/Secrets/WellPreserved/Node_";
			static ResearchItemCost AmberCost(int amount) => new(static item => item.type == ItemID.Amber, amount, "Amber");
			static bool Forked(Player p) => p.GetModPlayer<ResearchPlayer>().Has(Jadefied) || p.GetModPlayer<ResearchPlayer>().Has(AmberReliquary);
			Add(new ResearchNode {
				Name = QuickSet, Tab = ArtifactsTab, ArtifactItemType = hammer, Column = 0, Row = 1, IconTexture = icons + QuickSet,
				Requires = new[] { record }, Links = new[] { record },
				Items = new[] { AmberCost(10), new ResearchItemCost(static item => item.type == ItemID.FossilOre, HammerFossils, "SturdyFossils") },
			});
			Add(new ResearchNode {
				Name = CaughtInAmber, Tab = ArtifactsTab, ArtifactItemType = hammer, Column = 0, Row = 2, IconTexture = icons + CaughtInAmber,
				Requires = new[] { QuickSet }, Links = new[] { QuickSet },
				Items = new[] { AmberCost(15), new ResearchItemCost(static item => item.type == ItemID.AncientBattleArmorMaterial, 1, "ForbiddenFragment") },
			});
			Add(new ResearchNode {
				Name = FullCircle, Tab = ArtifactsTab, ArtifactItemType = hammer, Column = 0, Row = 3, IconTexture = icons + FullCircle,
				Requires = new[] { CaughtInAmber }, Links = new[] { CaughtInAmber },
				Items = new[] { AmberCost(20), new ResearchItemCost(static item => item.type == ItemID.SoulofMight, HammerSouls, "SoulsOfMight") },
			});
			Add(new ResearchNode {
				Name = ExtinctionEvent, Tab = ArtifactsTab, ArtifactItemType = hammer, Column = 0, Row = 4, IconTexture = icons + ExtinctionEvent,
				Requires = new[] { FullCircle }, Links = new[] { FullCircle },
				Items = new[] {
					AmberCost(20),
					new ResearchItemCost(static item => item.type == ItemID.SoulofMight, 1, "SoulsOfMight"),
					new ResearchItemCost(static item => item.type == ItemID.SoulofSight, 1, "SoulsOfSight"),
					new ResearchItemCost(static item => item.type == ItemID.SoulofFright, 1, "SoulsOfFright"),
					new ResearchItemCost(static item => item.type == ModContent.ItemType<Bosses.LethalLearningMechanism.Items.SoulOfInsight>(), 1, "SoulsOfInsight"),
				},
			});
			Add(new ResearchNode {
				Name = Jadefied, Tab = ArtifactsTab, ArtifactItemType = hammer, Column = -1, Row = 5, Cost = HammerForkCost, IconTexture = icons + Jadefied,
				Requires = new[] { ExtinctionEvent }, Links = new[] { ExtinctionEvent },
				Items = new[] { AmberCost(25), new ResearchItemCost(static item => item.type == ModContent.ItemType<Gems.Items.Jade>(), HammerForkJade, "Jade"), new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, HammerForkEctoplasm, "Ectoplasm") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(AmberReliquary),
				ConditionText = static p => ForkText(p, AmberReliquary),
			});
			Add(new ResearchNode {
				Name = AmberReliquary, Tab = ArtifactsTab, ArtifactItemType = hammer, Column = 1, Row = 5, Cost = HammerForkCost, IconTexture = icons + AmberReliquary,
				Requires = new[] { ExtinctionEvent }, Links = new[] { ExtinctionEvent },
				Items = new[] { AmberCost(25), new ResearchItemCost(static item => item.type == ItemID.Ectoplasm, HammerForkEctoplasm, "Ectoplasm") },
				Condition = static p => !p.GetModPlayer<ResearchPlayer>().Has(Jadefied),
				ConditionText = static p => ForkText(p, Jadefied),
			});
			Add(new ResearchNode {
				Name = Preserved, Tab = ArtifactsTab, ArtifactItemType = hammer, Column = 0, Row = 6, Cost = HammerLastCost, IconTexture = icons + Preserved, Links = new[] { Jadefied, AmberReliquary },
				Items = new[] { AmberCost(40), new ResearchItemCost(static item => item.type == ItemID.FragmentSolar, HammerLastFragments, "SolarFragments") },
				Condition = static p => Forked(p),
				ConditionText = static _ => Language.GetTextValue("Mods.Cogpunk.Research.RequiresEither", Get(Jadefied).DisplayName.Value, Get(AmberReliquary).DisplayName.Value),
				StatusText = static _ => Secrets.WellPreserved.AmberShellSystem.BoundKey() is string key ? Language.GetTextValue("Mods.Cogpunk.Research.PreservedKey", key)
					: Language.GetTextValue("Mods.Cogpunk.Research.PreservedUnbound"),
			});
		}

		private static ResearchItemCost ChlorophyteCost() => new(static item => item.type == ItemID.ChlorophyteBar, FruitForkBars, "ChlorophyteBars");

		private static ResearchItemCost WireCost(int amount) => new(static item => item.type == ItemID.Wire, amount, "Wire");

		/// <summary>The fork's line: a warning that researching this seals the other path, or, once the other was taken, that this one
		/// is sealed.</summary>
		private static string ForkText(Player p, string other) {
			string name = Get(other)?.DisplayName.Value ?? other;
			return p.GetModPlayer<ResearchPlayer>().Has(other)
				? Language.GetTextValue("Mods.Cogpunk.Research.ForkSealed", name)
				: Language.GetTextValue("Mods.Cogpunk.Research.ForkWarning", name);
		}

		public override void PostAddRecipes() {
			ResearchItems.BuildWoodTable();                  // refresh once RecipeGroupID.Wood has every mod's woods
		}

		private static ResearchItemCost MechanistBarCost() =>
			new(static item => item.type is ItemID.CrimtaneBar or ItemID.DemoniteBar, MechanistPathBars, "EvilBars");

		/// <summary>
		/// Builder (0.41.0): the Mechanist fork's third path, between Frontliner and Backliner under Superhot, sealing them as they seal it.
		/// Its effects: <see cref="Mechanist.Summons.BuilderPlayer"/> (half minion slots from items, the tag), <see
		/// cref="Mechanist.Summons.MechanistSummons"/> (summons deal Mechanist damage, 1 steam an attack, halted while overheated). Its
		/// cost is its siblings' (my call); its icon the Mice Bot, the Mechanist's little scrap robot.
		/// </summary>
		private static void AddBuilderNode() {
			Add(new ResearchNode {
				Name = Builder, Tab = MechanistTab, Column = 0, Row = 1, IconItem = ModContent.ItemType<Scrap.Minions.MiceBot>(),
				Requires = new[] { Superhot }, Links = new[] { Superhot }, Items = new[] { MechanistBarCost() },
				Condition = static p => NoOtherPath(p, Frontliner, Backliner),
				ConditionText = static p => MechanistPathText(p, Frontliner, Backliner),
			});
		}

		/// <summary>Neither of the fork's other two paths is had.</summary>
		private static bool NoOtherPath(Player p, string a, string b) {
			ResearchPlayer research = p.GetModPlayer<ResearchPlayer>();
			return !research.Has(a) && !research.Has(b);
		}

		/// <summary>The three-way fork's line: sealed by the path that was chosen, or a warning naming the two this would seal.</summary>
		private static string MechanistPathText(Player p, string a, string b) {
			ResearchPlayer research = p.GetModPlayer<ResearchPlayer>();
			string chosen = research.Has(a) ? a : research.Has(b) ? b : null;
			if (chosen != null) {
				return Language.GetTextValue("Mods.Cogpunk.Research.ForkSealed", Get(chosen)?.DisplayName.Value ?? chosen);
			}
			return Language.GetTextValue("Mods.Cogpunk.Research.ForkWarning2", Get(a)?.DisplayName.Value ?? a, Get(b)?.DisplayName.Value ?? b);
		}

		private static void VerifyUniqueIcons() {
			var seen = new Dictionary<string, string>(all.Count);
			for (int i = 0; i < all.Count; i++) {
				ResearchNode n = all[i];
				string key = n.IconTexture != null ? "tex:" + n.IconTexture
					: n.IconGlyph >= 0 ? "glyph:" + n.IconGlyph
					: "item:" + n.IconItem;
				if (seen.TryGetValue(key, out string first)) {
					Core.Safety.SafeLog.Warn("ResearchNodes.DuplicateIcon", $"Research nodes '{first}' and '{n.Name}' share icon {key}.");
				}
				else {
					seen[key] = n.Name;
				}
			}
		}

		/// <summary>The records of artifacts <paramref name="from"/> to <paramref name="to"/> (exclusive) in <see
		/// cref="Artifacts.ArtifactSystem.Names"/>' order.</summary>
		private static void AddArtifactRecords(int from, int to) {
			for (int k = from; k < to && k < Artifacts.ArtifactSystem.Names.Length; k++) {
				int type = k < Artifacts.ArtifactSystem.Types.Count ? Artifacts.ArtifactSystem.Types[k] : 0;
				if (type <= 0) {
					continue;
				}
				string key = Artifacts.ArtifactSystem.TaskKey(type);
				Add(new ResearchNode {
					Name = ArtifactNode(Artifacts.ArtifactSystem.Names[k]), Tab = ArtifactsTab, ArtifactItemType = type,
					Column = 0, Row = 0, Cost = 0, IconItem = type, Record = true,
					Reveal = p => p.GetModPlayer<ResearchPlayer>().Earned(key),
				});
			}
		}

		/// <summary>An artifact's record node's name (its item's class name with a prefix; saved: never rename).</summary>
		public static string ArtifactNode(string itemName) => "Artifact" + itemName;

		/// <summary>The Fundamental Stones' numbers (their styles: <see cref="Secrets.FundamentalStones"/>) by their sigil.</summary>
		private static class FundamentalStonesIndex
		{
			public const int Fleur = 0, Sun = 1, Mountain = 2, Cross = 3, Wave = 4;
		}

		private static void AddSigil(string name, int stone, int column, int row, Action<Player> passive) {
			Add(new ResearchNode {
				Name = name, Tab = MysteryTab, Column = column, Row = row, Cost = 0, IconGlyph = stone,
				IconItem = ModContent.ItemType<Secrets.Ruins.Items.FundamentalRune>(), Teaser = true, TeaserHint = "Stone",
				Requires = new[] { TheBasics }, Reveal = p => p.GetModPlayer<ResearchPlayer>().Earned(KnowledgeTasks.StoneKey(stone)),
				Passive = passive,
			});
		}

		private static bool ReadManual(Player p, string manual) => p.GetModPlayer<Manuals.ManualPlayer>().Knows(manual);

		// The vanilla bosses' task keys, built once
		private static string eyeKey, slimeKey, skeletronKey, queenBeeKey, destroyerKey, twinsKey, primeKey, mindKey;

		/// <summary>All four mechanical bosses are down for this player, each in this world or in one they were in when it fell.</summary>
		public static bool AllMechsDown(Player p) => BossDown(p, NPC.downedMechBoss1, destroyerKey) && BossDown(p, NPC.downedMechBoss2, twinsKey) && BossDown(p, NPC.downedMechBoss3, primeKey)
			&& BossDown(p, Bosses.LethalLearningMechanism.MindSystem.Downed, mindKey);

		/// <summary>A vanilla boss down for this player: the world has it (<paramref name="downed"/>), or the character was
		/// paid for its first kill somewhere (<see cref="KnowledgeTasks.Boss"/>).</summary>
		private static bool BossDown(Player p, bool downed, string key) => downed || p.GetModPlayer<ResearchPlayer>().Earned(key);

		/// <summary>The character has been credited with an elite kill of any rank (no allocation: the keys are constants).</summary>
		private static bool KilledElite(Player p) {
			ResearchPlayer r = p.GetModPlayer<ResearchPlayer>();
			return r.Earned(KnowledgeTasks.Elite(Elites.EliteTier.Bronze)) || r.Earned(KnowledgeTasks.Elite(Elites.EliteTier.Silver))
				|| r.Earned(KnowledgeTasks.Elite(Elites.EliteTier.Gold)) || r.Earned(KnowledgeTasks.Elite(Elites.EliteTier.Infernal));
		}

		/// <summary>: one of each of vanilla's seven gems and a Jade, taken.</summary>
		private static ResearchItemCost[] GemCosts() {
			int[] gems = { ItemID.Amethyst, ItemID.Topaz, ItemID.Sapphire, ItemID.Emerald, ItemID.Ruby, ItemID.Diamond, ItemID.Amber,
				ModContent.ItemType<Gems.Items.Jade>() };
			string[] labels = { "Amethyst", "Topaz", "Sapphire", "Emerald", "Ruby", "Diamond", "Amber", "Jade" };
			ResearchItemCost[] costs = new ResearchItemCost[gems.Length];
			for (int k = 0; k < gems.Length; k++) {
				int type = gems[k];
				costs[k] = new ResearchItemCost(item => item.type == type, 1, labels[k]);
			}
			return costs;
		}

		private static void Add(ResearchNode node) {
			if (all.Count >= MaxNodes || node.Name == null || byName.ContainsKey(node.Name)) {
				return;
			}
			node.Index = all.Count;
			all.Add(node);
			byName[node.Name] = node;
		}

		public override void Unload() {
			all.Clear();
			byName.Clear();
			ResearchItems.ClearBenchTable();
			ResearchItems.ClearWoodTable();
			ResearchSparks.ClearCache();
			Core.Hooks.SellPriceHooks.PlayerSellMultiplier = null;
		}
	}

	/// <summary>
	/// Which items are ores (any item that places a tile vanilla flags as an ore, <c>TileID.Sets.Ore</c>: vanilla's
	/// and other mods' ores alike), the four base pre-Hardmode tiers (The Basics' old step), crafting tables, and
	/// non-default woods.
	/// </summary>
	public static class ResearchItems
	{
		private static bool[] bench = Array.Empty<bool>();
		private static string[] woodTaskKeys = Array.Empty<string>();
		private static readonly int[] VanillaWoods = {
			ItemID.BorealWood, ItemID.PalmWood, ItemID.RichMahogany, ItemID.Ebonwood,
			ItemID.Shadewood, ItemID.Pearlwood, ItemID.AshWood, ItemID.SpookyWood, ItemID.DynastyWood,
		};

		/// <summary>
		/// "A crafting table": an item that places a Work Bench (any of vanilla's styles, <c>TileID.WorkBenches</c>) or
		/// another mod's bench (a tile that counts as one: its <c>ModTile.AdjTiles</c> holds
		/// <c>TileID.WorkBenches</c>).
		/// </summary>
		public static bool IsWorkBench(int type) => type > 0 && type < bench.Length && bench[type];

		/// <summary>
		/// Precomputed task key (<c>"Wood:&lt;ItemName&gt;"</c>) for any wood item except vanilla default
		/// <c>ItemID.Wood</c>, or null.
		/// </summary>
		public static string WoodTaskKey(int type) => type > 0 && type < woodTaskKeys.Length ? woodTaskKeys[type] : null;

		public static void BuildWoodTable() {
			string[] keys = new string[ItemLoader.ItemCount];
			for (int i = 0; i < VanillaWoods.Length; i++) {
				int t = VanillaWoods[i];
				if (t > 0 && t < keys.Length && t != ItemID.Wood) {
					keys[t] = KnowledgeTasks.Wood(t);
				}
			}
			if (RecipeGroup.recipeGroups != null && RecipeGroup.recipeGroups.TryGetValue(RecipeGroupID.Wood, out RecipeGroup group)
				&& group?.ValidItems != null) {
				foreach (int t in group.ValidItems) {
					if (t > 0 && t < keys.Length && t != ItemID.Wood) {
						keys[t] ??= KnowledgeTasks.Wood(t);
					}
				}
			}
			woodTaskKeys = keys;
		}

		public static void ClearWoodTable() {
			woodTaskKeys = Array.Empty<string>();
		}

		/// <summary>Once, after every mod's content is in (<see cref="ResearchNodes.PostSetupContent"/>).</summary>
		public static void BuildBenchTable() {
			bool[] table = new bool[ItemLoader.ItemCount];
			for (int type = 1; type < table.Length; type++) {
				if (!ContentSamples.ItemsByType.TryGetValue(type, out Item sample)) {
					continue;
				}
				int t = sample.createTile;
				if (t == TileID.WorkBenches) {
					table[type] = true;
				}
				else if (t >= TileID.Count && TileLoader.GetTile(t)?.AdjTiles is int[] adj && Array.IndexOf(adj, (int)TileID.WorkBenches) >= 0) {
					table[type] = true;
				}
			}
			bench = table;
		}

		public static void ClearBenchTable() {
			bench = Array.Empty<bool>();
		}

		public static bool IsOre(Item item) {
			if (item == null || item.IsAir) {
				return false;
			}
			int t = item.createTile;
			return t >= 0 && t < TileID.Sets.Ore.Length && TileID.Sets.Ore[t];
		}

		/// <summary>
		/// Any bug critter (0.19.0, Jademancy 1: "any bug critter"): vanilla's insect critters, gold ones included: fireflies,
		/// lightning bugs, grasshoppers, ladybugs, the butterflies, the dragonflies, water striders, the stinkbug, the lavafly, the
		/// maggot and the jungle's grubby and buggy. Worms, snails, the sluggy and the scorpions aren't insects.
		/// </summary>
		public static bool IsBugCritter(Item item) => item != null && !item.IsAir && item.type switch {
			ItemID.Firefly or ItemID.LightningBug or ItemID.Grasshopper or ItemID.GoldGrasshopper or ItemID.LadyBug or ItemID.GoldLadyBug
				or ItemID.MonarchButterfly or ItemID.PurpleEmperorButterfly or ItemID.RedAdmiralButterfly or ItemID.UlyssesButterfly
				or ItemID.SulphurButterfly or ItemID.TreeNymphButterfly or ItemID.ZebraSwallowtailButterfly or ItemID.JuliaButterfly
				or ItemID.GoldButterfly or ItemID.HellButterfly or ItemID.EmpressButterfly
				or ItemID.BlackDragonfly or ItemID.BlueDragonfly or ItemID.GreenDragonfly or ItemID.OrangeDragonfly or ItemID.RedDragonfly
				or ItemID.YellowDragonfly or ItemID.GoldDragonfly
				or ItemID.WaterStrider or ItemID.GoldWaterStrider or ItemID.Stinkbug or ItemID.Lavafly or ItemID.Maggot or ItemID.Grubby
				or ItemID.Buggy => true,
			_ => false,
		};

		/// <summary>Any gravestone item (all 11 vanilla normal/gold tombstones, markers, crosses, headstones, and obelisks via
		/// <c>TileID.Tombstones</c>, plus any modded tile counting as one).</summary>
		public static bool IsGravestone(Item item) {
			if (item == null || item.IsAir) {
				return false;
			}
			int t = item.createTile;
			if (t == TileID.Tombstones) {
				return true;
			}
			return t >= TileID.Count && TileLoader.GetTile(t)?.AdjTiles is int[] adj && Array.IndexOf(adj, (int)TileID.Tombstones) >= 0;
		}

		/// <summary>The base tier (0 copper/tin, 1 iron/lead, 2 silver/tungsten, 3 gold/platinum) of an ore item, or -1.</summary>
		public static int BaseTier(int type) => type switch {
			ItemID.CopperOre or ItemID.TinOre => 0,
			ItemID.IronOre or ItemID.LeadOre => 1,
			ItemID.SilverOre or ItemID.TungstenOre => 2,
			ItemID.GoldOre or ItemID.PlatinumOre => 3,
			_ => -1,
		};
	}
}
