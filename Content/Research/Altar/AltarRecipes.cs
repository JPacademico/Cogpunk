using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research.Altar
{
	/// <summary>
	/// The quality-of-life recipes of the alpha. Every one is made only at a Demon or Crimson Altar (vanilla's tile
	/// 26, both styles), which the <see cref="DemonTableTile"/> counts as, and only once its research node is
	/// unlocked:
	/// </summary>
	public sealed class AltarRecipes : ModSystem
	{
		public const string AnyCopperBar = "Cogpunk:AnyCopperBar", EvilBar = "Cogpunk:EvilBar", EvilStone = "Cogpunk:EvilStone",
			EvilChunk = "Cogpunk:EvilChunk";
		public const float RareChance = 0.05f;
		public const int TwoBannerOdds = 50;
		public const int CratesPerItem = 5;
		/// <summary>Calamity's Aglet and Anklet of the Wind (calamitymod.wiki.gg).</summary>
		public const int AgletCopper = 5, AnkletSpores = 15, AnkletClouds = 5, AnkletPinkGel = 5;

		/// <summary>How many recipes each generator made (for the log and the report).</summary>
		public static int BannerRecipeCount { get; private set; }
		public static int CrateRecipeCount { get; private set; }

		public override void AddRecipeGroups() {
			// the names are the game's own, in the player's language: vanilla's "Any <item>" (LegacyMisc.37, as its Any Iron Bar),
			// and "<item> or <item>" for the two evils' materials
			RecipeGroup.RegisterGroup(AnyCopperBar, new RecipeGroup(() => Language.GetTextValue("LegacyMisc.37") + " " + Lang.GetItemNameValue(ItemID.CopperBar),
				ItemID.CopperBar, ItemID.TinBar));
			RecipeGroup.RegisterGroup(EvilBar, new RecipeGroup(() => Either(ItemID.DemoniteBar, ItemID.CrimtaneBar), ItemID.DemoniteBar, ItemID.CrimtaneBar));
			RecipeGroup.RegisterGroup(EvilStone, new RecipeGroup(() => Either(ItemID.EbonstoneBlock, ItemID.CrimstoneBlock), ItemID.EbonstoneBlock, ItemID.CrimstoneBlock));
			RecipeGroup.RegisterGroup(EvilChunk, new RecipeGroup(() => Either(ItemID.RottenChunk, ItemID.Vertebrae), ItemID.RottenChunk, ItemID.Vertebrae));
		}

		private static string Either(int a, int b) => Language.GetTextValue("Mods.Cogpunk.Research.Groups.Either", Lang.GetItemNameValue(a), Lang.GetItemNameValue(b));

		public override void AddRecipes() {
			Condition laceUp = ResearchRecipes.NodeCondition(ResearchNodes.LaceUp);
			Recipe.Create(ItemID.Aglet)
				.AddRecipeGroup(AnyCopperBar, AgletCopper)
				.AddTile(TileID.DemonAltar)
				.AddCondition(laceUp)
				.Register();
			Recipe.Create(ItemID.AnkletoftheWind)
				.AddIngredient(ItemID.JungleSpores, AnkletSpores)
				.AddIngredient(ItemID.Cloud, AnkletClouds)
				.AddIngredient(ItemID.PinkGel, AnkletPinkGel)
				.AddTile(TileID.DemonAltar)
				.AddCondition(laceUp)
				.Register();
			try {
				BannerRecipeCount = BannerRecipes(ResearchRecipes.NodeCondition(ResearchNodes.BadLuckProtection));
			}
			catch (Exception e) {
				SafeLog.Error("AltarRecipes.Banners", e);
			}
			try {
				CrateRecipeCount = CrateRecipes(ResearchRecipes.NodeCondition(ResearchNodes.CrateExpectations));
			}
			catch (Exception e) {
				SafeLog.Error("AltarRecipes.Crates", e);
			}
			Mod.Logger.Info($"Altar recipes: {BannerRecipeCount} from banners, {CrateRecipeCount} from crates.");
		}

		/// <summary>Banner -> rare drop recipes (see the class summary); returns how many.</summary>
		private static int BannerRecipes(Condition node) {
			Dictionary<(int banner, int item), Found> best = new();
			List<DropRateInfo> infos = new();
			for (int id = NPCID.NegativeIDCount + 1; id < NPCLoader.NPCCount; id++) {      // -65..: vanilla's variants (Pinky...) too
				if (id == 0) {
					continue;
				}
				int bannerItem = BannerItemOf(id);
				if (bannerItem <= 0) {
					continue;
				}
				infos.Clear();
				DropRateInfoChainFeed feed = new(1f);
				foreach (IItemDropRule rule in Main.ItemDropsDB.GetRulesForNPCID(id, includeGlobalDrops: false)) {
					rule.ReportDroprates(infos, feed);
				}
				foreach (DropRateInfo info in infos) {
					if (!Wanted(info.itemId, equipmentOnly: false) || !(info.dropRate > 0f) || info.dropRate > RareChance
						|| !MapConditions(info.conditions, out Condition[] conditions)) {
						continue;
					}
					var key = (bannerItem, info.itemId);
					if (!best.TryGetValue(key, out Found have) || info.dropRate > have.Rate) {
						best[key] = new Found(info.dropRate, Math.Max(1, info.stackMin), conditions);
					}
				}
			}
			int made = 0;
			foreach (var pair in best) {
				int banner = pair.Key.banner;
				int banners = pair.Value.Rate < 1f / TwoBannerOdds ? 2 : 1;
				Recipe recipe = Recipe.Create(pair.Key.item, pair.Value.Stack)
					.AddIngredient(banner, banners)
					.AddTile(TileID.DemonAltar)
					.AddCondition(node);
				foreach (Condition c in pair.Value.Conditions) {
					recipe.AddCondition(c);
				}
				recipe.Register();
				made++;
			}
			return made;
		}

		/// <summary>Crate -> equipment recipes (see the class summary); returns how many.</summary>
		private static int CrateRecipes(Condition node) {
			HashSet<(int crate, int item)> done = new();
			List<DropRateInfo> infos = new();
			int made = 0;
			for (int crate = 1; crate < ItemLoader.ItemCount; crate++) {
				if (crate >= ItemID.Sets.IsFishingCrate.Length || !ItemID.Sets.IsFishingCrate[crate]) {
					continue;
				}
				infos.Clear();
				DropRateInfoChainFeed feed = new(1f);
				foreach (IItemDropRule rule in Main.ItemDropsDB.GetRulesForItemID(crate)) {
					rule.ReportDroprates(infos, feed);
				}
				foreach (DropRateInfo info in infos) {
					if (!Wanted(info.itemId, equipmentOnly: true) || !(info.dropRate > 0f) || !done.Add((crate, info.itemId))
						|| !MapConditions(info.conditions, out Condition[] conditions)) {
						continue;
					}
					Recipe recipe = Recipe.Create(info.itemId)
						.AddIngredient(crate, CratesPerItem)
						.AddTile(TileID.DemonAltar)
						.AddCondition(node);
					foreach (Condition c in conditions) {
						recipe.AddCondition(c);
					}
					recipe.Register();
					made++;
				}
			}
			return made;
		}

		/// <summary>The banner item that counts kills of <paramref name="npcNetId"/> (vanilla's tables, any mod's banner), or 0.</summary>
		private static int BannerItemOf(int npcNetId) {
			int banner = Item.NPCtoBanner(npcNetId);
			if (banner <= 0) {
				return 0;
			}
			int item = Item.BannerToItem(banner);
			return item > ItemID.None && item < ItemLoader.ItemCount ? item : 0;
		}

		/// <summary>An item worth a recipe: a real item (no coins, hearts or stars), and for crates one that doesn't stack and
		/// isn't used up (equipment).</summary>
		private static bool Wanted(int type, bool equipmentOnly) {
			if (type <= ItemID.None || type >= ItemLoader.ItemCount || !ContentSamples.ItemsByType.TryGetValue(type, out Item sample)) {
				return false;
			}
			if ((type < ItemID.Sets.CommonCoin.Length && ItemID.Sets.CommonCoin[type])
				|| (type < ItemID.Sets.ItemsThatShouldNotBeInInventory.Length && ItemID.Sets.ItemsThatShouldNotBeInInventory[type])) {
				return false;
			}
			return !equipmentOnly || (sample.maxStack == 1 && !sample.consumable);
		}

		/// <summary>A drop's conditions as recipe conditions: game modes, Hardmode, the mechanical bosses, Plantera and the world's
		/// evil carry over; "not from a statue" and "not Expert/Master" need none (banners and crates come from real kills and
		/// catches, and an item's other branch covers the other modes); anything else (events, seeds, moons, specific AIs) makes
		/// the drop unwanted (false).</summary>
		private static bool MapConditions(List<IItemDropRuleCondition> source, out Condition[] mapped) {
			mapped = Array.Empty<Condition>();
			if (source == null || source.Count == 0) {
				return true;
			}
			List<Condition> list = new();
			foreach (IItemDropRuleCondition c in source) {
				switch (c) {
					case null:
					case Conditions.NotFromStatue:
					case Conditions.NotExpert:
					case Conditions.NotMasterMode:
						break;
					case Conditions.IsExpert:
						list.Add(Condition.InExpertMode);
						break;
					case Conditions.IsMasterMode:
						list.Add(Condition.InMasterMode);
						break;
					case Conditions.IsHardmode:
						list.Add(Condition.Hardmode);
						break;
					case Conditions.IsPreHardmode:
						list.Add(Condition.PreHardmode);
						break;
					case Conditions.DownedPlantera:
						list.Add(Condition.DownedPlantera);
						break;
					case Conditions.DownedAllMechBosses:
						list.Add(Condition.DownedMechBossAll);
						break;
					case Conditions.BeatAnyMechBoss:
						list.Add(Condition.DownedMechBossAny);
						break;
					case Conditions.IsCrimson:
					case Conditions.IsCrimsonAndNotExpert:
						list.Add(Condition.CrimsonWorld);
						break;
					case Conditions.IsCorruption:
					case Conditions.IsCorruptionAndNotExpert:
						list.Add(Condition.CorruptWorld);
						break;
					default:
						return false;
				}
			}
			mapped = list.ToArray();
			return true;
		}

		private readonly struct Found
		{
			public readonly float Rate;
			public readonly int Stack;
			public readonly Condition[] Conditions;

			public Found(float rate, int stack, Condition[] conditions) {
				Rate = rate;
				Stack = stack;
				Conditions = conditions;
			}
		}
	}
}
