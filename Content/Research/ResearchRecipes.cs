using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// Recipes a research node unlocks: every recipe that makes an item in a node's <see
	/// cref="ResearchNode.Recipes"/> gets a condition (tModLoader's <c>Recipe.AddCondition</c>) that the crafting
	/// player has unlocked that node, shown in the recipe's tooltip as the node's name. None of the first three
	/// nodes unlocks a recipe; the hook is here for the ones to come.
	/// </summary>
	public sealed class ResearchRecipes : ModSystem
	{
		private static bool[] gemWeapons;
		public const int GemWeaponPasses = 6;                  // the "made from a gem weapon" chain is followed this deep

		/// <summary>
		/// "Gem Power": a weapon: a gem or a gem weapon in any of its recipes (vanilla's gem staves, phaseblades and
		/// phasesabers, the Jade Staff.).
		/// </summary>
		public static bool IsGemWeapon(Item item) {
			return item != null && !item.IsAir && gemWeapons != null && item.type > ItemID.None && item.type < gemWeapons.Length && gemWeapons[item.type];
		}

		public override void Unload() {
			gemWeapons = null;
			nodeConditions.Clear();
		}

		private static readonly System.Collections.Generic.Dictionary<string, Condition> nodeConditions = new();

		/// <summary>
		/// A recipe condition "Researched: &lt;node&gt;" for recipes added one by one, built once per node: the
		/// crafting player has unlocked <paramref name="nodeName"/>. Call after <see cref="ResearchNodes"/> is set up
		/// (in <c>AddRecipes</c>).
		/// </summary>
		public static Condition NodeCondition(string nodeName) {
			if (nodeConditions.TryGetValue(nodeName, out Condition existing)) {
				return existing;
			}
			ResearchNode node = ResearchNodes.Get(nodeName);
			Condition c = new(Language.GetText("Mods.Cogpunk.Research.RecipeCondition").WithFormatArgs(node?.DisplayName ?? Language.GetText(nodeName)),
				() => Main.LocalPlayer.GetModPlayer<ResearchPlayer>().Has(nodeName));
			nodeConditions[nodeName] = c;
			return c;
		}

		public const string GemRobes = "Cogpunk:GemRobes";
		private static readonly int[][] PreHardmodeOreTiers = {
			new int[] { ItemID.CopperOre, ItemID.TinOre },
			new int[] { ItemID.IronOre, ItemID.LeadOre },
			new int[] { ItemID.SilverOre, ItemID.TungstenOre },
			new int[] { ItemID.GoldOre, ItemID.PlatinumOre },
		};
		private static readonly int[][] HardmodeOreTiers = {
			new int[] { ItemID.CobaltOre, ItemID.PalladiumOre },
			new int[] { ItemID.MythrilOre, ItemID.OrichalcumOre },
			new int[] { ItemID.AdamantiteOre, ItemID.TitaniumOre },
		};

		// Jade shares Emerald's value and rarity. Amber shares Ruby's staff tier.
		private static int[][] GemTiers() => new[] {
			new int[] { ItemID.Amethyst },
			new int[] { ItemID.Topaz },
			new int[] { ItemID.Sapphire },
			new int[] { ItemID.Emerald, ModContent.ItemType<Gems.Items.Jade>() },
			new int[] { ItemID.Ruby, ItemID.Amber },
			new int[] { ItemID.Diamond },
		};

		public static readonly int[] VanillaGemRobes = { ItemID.AmethystRobe, ItemID.TopazRobe, ItemID.SapphireRobe, ItemID.EmeraldRobe,
			ItemID.RubyRobe, ItemID.DiamondRobe, ItemID.AmberRobe };

		/// <summary>A gem robe (vanilla's seven or the Jade Robe).</summary>
		public static bool IsGemRobe(int type) {
			if (type == ModContent.ItemType<Gems.Items.JadeRobe>()) {
				return true;
			}
			foreach (int robe in VanillaGemRobes) {
				if (robe == type) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Gem robes that can stand in for a mage chest piece, including the crafted Rainbow Robe.</summary>
		public static bool IsGemRobeForArmorSet(int type) =>
			type != ItemID.None && (IsGemRobe(type) || type == ModContent.ItemType<Armor.RainbowRobe>());

		public override void AddRecipeGroups() {
			int[] robes = new int[VanillaGemRobes.Length + 1];
			VanillaGemRobes.CopyTo(robes, 0);
			robes[^1] = ModContent.ItemType<Gems.Items.JadeRobe>();
			RecipeGroup.RegisterGroup(GemRobes, new RecipeGroup(
				() => Language.GetTextValue("Mods.Cogpunk.Research.GemRobeGroup"), robes));
			RegisterTransmutationGroups(PreHardmodeOreTiers);
			RegisterTransmutationGroups(HardmodeOreTiers);
			RegisterTransmutationGroups(GemTiers());
		}

		public override void AddRecipes() {
			Condition unlock = NodeCondition(ResearchNodes.Transmute);
			AddTransmutationRecipes(PreHardmodeOreTiers, 4, 2, unlock);
			AddTransmutationRecipes(HardmodeOreTiers, 4, 2, unlock);
			AddTransmutationRecipes(GemTiers(), 2, 1, unlock);
		}

		private static string TransmutationGroup(int item) => "Cogpunk:Transmute:" + item;

		private static void RegisterTransmutationGroups(int[][] tiers) {
			for (int i = 0; i < tiers.Length - 1; i++) {
				int[] materials = tiers[i];
				if (materials.Length == 2) {
					RecipeGroup.RegisterGroup(TransmutationGroup(materials[0]), new RecipeGroup(
						() => Language.GetTextValue("Mods.Cogpunk.Research.Groups.Either",
							Lang.GetItemNameValue(materials[0]), Lang.GetItemNameValue(materials[1])), materials));
				}
			}
		}

		private static void AddTransmutationRecipes(int[][] tiers, int inputStack, int outputStack, Condition unlock) {
			for (int i = 1; i < tiers.Length; i++) {
				int[] materials = tiers[i - 1];
				foreach (int result in tiers[i]) {
					Recipe recipe = Recipe.Create(result, outputStack);
					if (materials.Length == 1) {
						recipe.AddIngredient(materials[0], inputStack);
					}
					else {
						recipe.AddRecipeGroup(TransmutationGroup(materials[0]), inputStack);
					}
					recipe.AddCondition(unlock).DisableDecraft().Register();
				}
			}
		}

		private static void FindGemWeapons() {
			gemWeapons = new bool[ItemLoader.ItemCount];
			bool[] gem = new bool[ItemLoader.ItemCount];
			int[] gems = { ItemID.Amethyst, ItemID.Topaz, ItemID.Sapphire, ItemID.Emerald, ItemID.Ruby, ItemID.Diamond, ItemID.Amber,
				ItemID.LargeAmethyst, ItemID.LargeTopaz, ItemID.LargeSapphire, ItemID.LargeEmerald, ItemID.LargeRuby, ItemID.LargeDiamond,
				ItemID.LargeAmber, ModContent.ItemType<Gems.Items.Jade>(), ModContent.ItemType<Gems.Items.LargeJade>() };
			foreach (int g in gems) {
				if (g > 0 && g < gem.Length) {
					gem[g] = true;
				}
			}
			for (int pass = 0; pass < GemWeaponPasses; pass++) {
				bool changed = false;
				for (int k = 0; k < Recipe.numRecipes; k++) {
					Recipe recipe = Main.recipe[k];
					Item result = recipe?.createItem;
					if (result == null || result.IsAir || result.type >= gemWeapons.Length || gemWeapons[result.type] || !IsWeapon(result)) {
						continue;
					}
					foreach (Item part in recipe.requiredItem) {
						int t = part?.type ?? 0;
						if (t > 0 && t < gem.Length && (gem[t] || gemWeapons[t])) {
							gemWeapons[result.type] = true;
							changed = true;
							break;
						}
					}
				}
				if (!changed) {
					break;
				}
			}
		}

		private static bool IsWeapon(Item item) => item.damage > 0 && item.useStyle != ItemUseStyleID.None && item.ammo == 0 && item.pick == 0 && item.axe == 0
			&& item.hammer == 0 && !item.accessory;

		public override void PostAddRecipes() {
			FindGemWeapons();
			// Seasoning: every recipe made at a Cooking Pot (ours, vanilla's, any mod's) may keep its ingredients
			for (int k = 0; k < Recipe.numRecipes; k++) {
				Recipe recipe = Main.recipe[k];
				if (recipe?.requiredTile != null && recipe.requiredTile.Contains(TileID.CookingPots)) {
					recipe.AddConsumeIngredientCallback(ResearchCrafting.SeasonIngredient);
				}
			}
			foreach (ResearchNode node in ResearchNodes.All) {
				if (node.Recipes.Length == 0) {
					continue;
				}
				string name = node.Name;
				Condition researched = new(Language.GetText("Mods.Cogpunk.Research.RecipeCondition").WithFormatArgs(node.DisplayName),
					() => Main.LocalPlayer.GetModPlayer<ResearchPlayer>().Has(name));
				for (int k = 0; k < Recipe.numRecipes; k++) {
					Recipe recipe = Main.recipe[k];
					if (recipe == null || recipe.createItem == null || recipe.createItem.IsAir) {
						continue;
					}
					foreach (int type in node.Recipes) {
						if (recipe.createItem.type == type) {
							recipe.AddCondition(researched);
							break;
						}
					}
				}
			}
		}
	}
}
