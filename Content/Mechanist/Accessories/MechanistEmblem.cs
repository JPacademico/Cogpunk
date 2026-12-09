using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Accessories
{
	/// <summary>
	/// Mechanist Emblem (0.31.0; user, 2026-12-09: "add the mechanist emblem to drop from the wall of flesh (just like all other
	/// classes)"): the Mechanist's class emblem, the four vanilla emblems' twin (terraria.wiki.gg, 1.4.4: "15% increased melee
	/// damage", Light Red, sells for 2 gold, 1 in 4 from the Wall of Flesh and its Treasure Bag): +<see cref="DamageBonus"/>%
	/// Mechanist damage. It joins vanilla's own roll for an emblem (<see cref="MechanistEmblemDrop"/>), so each of the five comes
	/// 1 time in 5, and it makes the Avenger Emblem as the other four do (Souls of Might, Sight and Fright, 5 each, at a
	/// Tinkerer's Workshop).
	/// </summary>
	public class MechanistEmblem : CogpunkItem
	{
		public const int DamageBonus = 15;
		public const int SoulCost = 5;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(DamageBonus);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.accessory = true;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.LightRed;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetDamage<MechanistDamage>() += DamageBonus / 100f;
		}

		/// <summary>The Avenger Emblem from it, as from each of vanilla's four (terraria.wiki.gg: an emblem, 5 Souls of Might, Sight
		/// and Fright, at a Tinkerer's Workshop).</summary>
		public override void AddRecipes() {
			Recipe.Create(ItemID.AvengerEmblem)
				.AddIngredient<MechanistEmblem>()
				.AddIngredient(ItemID.SoulofMight, SoulCost)
				.AddIngredient(ItemID.SoulofSight, SoulCost)
				.AddIngredient(ItemID.SoulofFright, SoulCost)
				.AddTile(TileID.TinkerersWorkbench)
				.Register();
		}
	}
}
