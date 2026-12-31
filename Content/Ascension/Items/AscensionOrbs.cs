using Cogpunk.Content.Ascension.Tiles;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Ascension.Items
{
	/// <summary>What the Ascension Table works with: floating in the world, one of many in the bag.</summary>
	public abstract class AscensionOrb : CogpunkItem
	{
		protected abstract int Rarity { get; }
		protected virtual int Sell => Item.sellPrice(silver: 1);
		protected virtual int Research => 25;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = Research;
			ItemID.Sets.ItemNoGravity[Type] = true;
			ItemID.Sets.ItemIconPulse[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = Item.height = 28;
			Item.maxStack = Item.CommonMaxStack;
			Item.rare = Rarity;
			Item.value = Sell;
		}

		public override void ModifyResearchSorting(ref ContentSamples.CreativeHelper.ItemGroup itemGroup) => itemGroup = ContentSamples.CreativeHelper.ItemGroup.CraftingObjects;
	}

	/// <summary>Cog Orb (0.101.0): what is left of a reforged item once the Banned Cultist has disenchanted it, and what improving another costs at the Ascension Table.</summary>
	public class CogOrb : AscensionOrb
	{
		protected override int Rarity => ItemRarityID.LightRed;
		protected override int Research => 100;
	}

	/// <summary>Enchanted Cog Orb (0.102.0, user, 2026-12-31: "enchanted orbs can be used when improving to increase the minimal margin of the buff to 20%-40%"): laid beside the Cog Orbs, it helps one improvement along. A rare drop of elite enemies
	/// alone (<see cref="EliteOrbDrop"/>).</summary>
	public class EnchantedCogOrb : AscensionOrb
	{
		protected override int Rarity => ItemRarityID.Pink;
		protected override int Sell => Item.sellPrice(silver: 50);
	}

	/// <summary>Exalted Cog Orb (0.102.0, user, 2026-12-31: "and ealted to 30%-40%"): the same, better, and rarer.</summary>
	public class ExaltedCogOrb : AscensionOrb
	{
		protected override int Rarity => ItemRarityID.Yellow;
		protected override int Sell => Item.sellPrice(gold: 2);
	}

	/// <summary>Fel Orb: a rare drop of elite enemies alone (<see cref="EliteOrbDrop"/>), it corrupts an item at the Ascension Table.</summary>
	public class FelOrb : AscensionOrb
	{
		protected override int Rarity => ItemRarityID.Lime;
		protected override int Sell => Item.sellPrice(gold: 1);
	}

	/// <summary>Hollow Orb: takes one improved stat out of an item (<see cref="FilledHollowOrb"/> afterwards).</summary>
	public class HollowOrb : AscensionOrb
	{
		protected override int Rarity => ItemRarityID.LightPurple;
		protected override int Sell => Item.sellPrice(silver: 20);

		public override void AddRecipes() => CreateRecipe().AddIngredient<CogOrb>(AscensionRules.HollowOrbCost).AddIngredient(ItemID.DarkShard).AddTile<AscensionTableTile>().Register();
	}

	/// <summary>Cleansing Orb: takes everything off an item: its modifier, its improvements, its corruption, its ascensions.</summary>
	public class CleansingOrb : AscensionOrb
	{
		protected override int Rarity => ItemRarityID.LightPurple;
		protected override int Sell => Item.sellPrice(silver: 20);

		public override void AddRecipes() => CreateRecipe().AddIngredient<CogOrb>(AscensionRules.CleansingOrbCost).AddIngredient(ItemID.LightShard).AddTile<AscensionTableTile>().Register();
	}

	/// <summary>Divination Orb: ascends an item whose stats are all improved. There is one in Bezorro, the Salamancer, the Fungimancer and the Moon Lord each, once a world (<see cref="DivinationDrop"/>, 0.102.0); no recipe, and no place in Journey Mode's
	/// research.</summary>
	public class DivinationOrb : AscensionOrb
	{
		protected override int Rarity => ItemRarityID.Red;
		protected override int Sell => Item.sellPrice(gold: 5);
		protected override int Research => 0;
	}
}
