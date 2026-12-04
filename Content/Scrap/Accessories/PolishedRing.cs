using Cogpunk.Content.Junkyard.Tiles;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Accessories
{
	/// <summary>
	/// Polished Ring (Anel Polido): the <see cref="OxidatedRing"/> scoured clean with sand at the Rust Polisher (user,
	/// 2026-12-03: "a new accessory called "polished ring" that gives +1 to all damage and -5 damage taken (flat, not for
	/// DoT effects), using oxidated ring + 3 sand blocks on the rust polisher"). +<see cref="FlatDamage"/> damage to every
	/// attack (as the Oxidated Ring) and <see cref="DamageReduction"/> less damage from every hit (<see
	/// cref="RingPlayer"/>). The sand is vanilla's "any sand" group, so the Sand Block and its evil and hallowed kinds
	/// all do.
	/// </summary>
	public class PolishedRing : CogpunkItem
	{
		public const int FlatDamage = OxidatedRing.FlatDamage;
		public const int DamageReduction = 5;
		public const int SandCost = 3;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(FlatDamage, DamageReduction);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.accessory = true;
			Item.value = Item.sellPrice(silver: 80);
			Item.rare = ItemRarityID.Green;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetDamage(DamageClass.Generic).Flat += FlatDamage;
			player.GetModPlayer<RingPlayer>().DamageReduction += DamageReduction;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<OxidatedRing>()
				.AddRecipeGroup(RecipeGroupID.Sand, SandCost)
				.AddTile<RustPolisherTile>()
				.Register();
		}
	}

	/// <summary>
	/// The Polished Ring's flat cut to every hit the wearer takes: vanilla's last step of a hit's damage (decompiled
	/// <c>Player.HurtModifiers.GetDamage</c>: the final multipliers, then <c>FinalDamage.Flat</c>, then at least 1), so it
	/// comes off after defense and damage reduction, and a hit still does 1. Damage over time is lost life, not a hit,
	/// and never reaches <c>ModifyHurt</c>. Runs on the hurt player's own client, where vanilla works out the hit.
	/// </summary>
	public sealed class RingPlayer : ModPlayer
	{
		public int DamageReduction;

		public override void ResetEffects() {
			DamageReduction = 0;
		}

		public override void ModifyHurt(ref Player.HurtModifiers modifiers) {
			if (DamageReduction > 0) {
				modifiers.FinalDamage.Flat -= DamageReduction;
			}
		}
	}
}
