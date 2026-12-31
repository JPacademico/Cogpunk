using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// The Fel Firesaw (0.99.0, user, 2026-12-30: "add the firesaw upgrade it should be caled "Fel Firesaw" and crafted with cursed flames a firesaw and titanium/adamantine. it should be slightly stronger than other weapons from this tier
	/// and should aply cursed flames on right click but consume more steam (ensure cool design based on the original fire saw but with the cursed flame aspect)"): the Firesaw's swings (<see cref="SawSword"/>) with a longer bar and a skull
	/// for an engine. Its right click's fire is cursed, reaches two tiles further, and the slash burns on in the air for a moment.
	/// </summary>
	public class FelFiresaw : SawSword, IHeldGlow
	{
		public const int Damage = 92;
		public const int UseTime = 26;
		public const int Steam = 4, FireSteam = 10;
		public const float Knockback = 4f;
		public const int CursedTicks = 5 * 60;
		public const int BarCost = 12, FlameCost = 15;

		// art/mechanist/make_fel_firesaw_art.py prints these
		private static readonly SawShape Saw = new() {
			Name = "FelFiresaw", Steam = Steam, FireSteam = FireSteam,
			Size = 108, FireSize = 144, Frames = 6, GripX = 31, GripY = 77, FireGripY = 113,
			BladeStart = 22f, Reach = 90f, FireReach = 123f, BladeRadius = 11f, FireRadius = 15f, FireBelow = 4f,
			Trail = new Rectangle(88, 106, 194, 112), FireTrail = new Rectangle(114, 140, 254, 146), BurnFrames = 8,
			Burn = BuffID.CursedInferno, BurnTicks = CursedTicks, EmberDust = DustID.CursedTorch, FireLight = new Vector3(0.50f, 0.98f, 0.16f), IdleLight = new Vector3(0.14f, 0.32f, 0.04f),
		};

		public override SawShape Shape => Saw;

		public override void SetDefaults() {
			SetSaw(Damage, UseTime, Knockback);
			Item.value = Item.sellPrice(gold: 6);
			Item.rare = ItemRarityID.LightRed;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<Firesaw>()
				.AddRecipeGroup(VanillaRecipeGroups.AdamantiteBar, BarCost)
				.AddIngredient(ItemID.CursedFlame, FlameCost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}
}
