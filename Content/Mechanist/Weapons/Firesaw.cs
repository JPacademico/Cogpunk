using Cogpunk.Content.Junkyard.Items;
using Cogpunk.Content.Junkyard.Tiles;
using Cogpunk.Content.OldBrassTown.Items;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>Firesaw, a Mechanist chainsaw greatsword with a petrol engine (<see cref="SawSword"/>).</summary>
	public class Firesaw : SawSword
	{
		public const int Damage = 42;
		public const int UseTime = 26;
		public const int Steam = 3, FireSteam = 6;
		public const float Knockback = 0.5f;
		public const int OnFireTicks = 180;                       // the Volcano's 3 s
		public const int BarCost = 7, MetalCost = 11, TarCost = 8;

		// measured along the axis from the hand (game px at scale 1): the bar from 22 to the nose at 76, 8.5 px either side
		// of the axis with the teeth; the fire's jet to 109 (two tiles past the nose) and its flames 14 px off the teeth
		private static readonly SawShape Saw = new() {
			Name = "Firesaw", Steam = Steam, FireSteam = FireSteam,
			Size = 80, FireSize = 104, Frames = 3, GripX = 23, GripY = 57, FireGripY = 81,
			BladeStart = 22f, Reach = 77f, FireReach = 109f, BladeRadius = 9f, FireRadius = 13f, FireBelow = 3f,
			Trail = new Rectangle(76, 92, 168, 96), FireTrail = new Rectangle(102, 124, 226, 128),
			Burn = BuffID.OnFire, BurnTicks = OnFireTicks, EmberDust = DustID.Torch, FireLight = new Vector3(0.85f, 0.45f, 0.12f),
		};

		public override SawShape Shape => Saw;

		public override void SetDefaults() {
			SetSaw(Damage, UseTime, Knockback);
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.Orange;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<TarnishedBrassBar>(BarCost)
				.AddIngredient<PolishedMetal>(MetalCost)
				.AddIngredient<CondensedTar>(TarCost)
				.AddTile<RustPolisherTile>()
				.Register();
		}
	}
}
