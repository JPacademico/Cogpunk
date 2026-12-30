using System;
using System.Collections.Generic;
using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Content.Scrap.Weapons;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Weapons
{
	/// <summary>
	/// Runespring Bow, the ranged weapon of the Enchanted Cog (0.83.0, <see cref="RuneCogs"/>): the Cogspring Bow with an Enchanted Cog for each cam and a string of ember. It keeps its parent's
	/// burst (<see cref="Arrows"/> arrows one after another for one, <see cref="CogspringBow"/>), and since 0.85.0 whatever arrow it is given flies as a coghead arrow (<see cref="CogheadArrow"/>), which
	/// throws a cog off everybody it strikes; the cog that flew beside the burst's last arrow is gone (user: "remove this third shot cog effect").
	/// <para>Anchor since 0.85.0 (user: "their anchors should be adamantium and titanium gear and not mythril"): the Adamantite and the Titanium Repeater (decompiled 1.4.4 <c>Item.SetDefaults</c> 481:
	/// 42 damage, 18 ticks; 1201: 43, 17 ticks). An arrow and its cog are 1.7 hits, so the burst's rest is longer than its parent's.</para>
	/// </summary>
	public class RunespringBow : CogpunkItem, IHeldGlow, ICombinatorPassives
	{
		public const int Damage = 31, Arrows = CogspringBow.ArrowsPerBurst, ShotTime = 7, ReloadTicks = 38;
		public const float ArrowSpeed = 11f;

		private static readonly SoundStyle Twang = SoundID.Item5 with { Pitch = 0.25f, PitchVariance = 0.1f, MaxInstances = 4 };

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(Arrows, (int)MathF.Round(CogheadArrow.CogShare * 100f));

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.DefaultToBow(ShotTime, ArrowSpeed, hasAutoReuse: true);
			Item.useAnimation = ShotTime * Arrows;
			Item.useLimitPerAnimation = Arrows;
			Item.reuseDelay = ReloadTicks;
			Item.consumeAmmoOnFirstShotOnly = true;
			Item.UseSound = Twang;                         // the first arrow; UseStyle plays the others
			Item.damage = Damage;
			Item.knockBack = 2.5f;
			Item.width = 38;
			Item.height = 60;
			Item.value = Item.sellPrice(gold: 3);
			Item.rare = ItemRarityID.LightRed;
		}

		/// <summary>Every client, from the synced use: the second and third arrows' twang.</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			if (Main.dedServ || player.itemAnimationMax <= 0) {
				return;
			}
			float done = 1f - player.itemAnimation / (float)player.itemAnimationMax, prev = 1f - (player.itemAnimation + 1) / (float)player.itemAnimationMax;
			for (int k = 1; k < Arrows; k++) {
				float mark = k / (float)Arrows;
				if (prev < mark && done >= mark) {
					SoundEngine.PlaySound(Twang, player.Center);
				}
			}
		}

		/// <summary>One arrow a call, the one that was spent: the bow it comes out of makes it a coghead (<see cref="CogheadArrow.OnSpawn"/>).</summary>
		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI);
			return false;
		}

		public override Vector2? HoldoutOffset() => new Vector2(-4f, 0f);

		public void AddCombinatorTraits(List<CombinatorTrait> traits) => traits.Add(RuneCogs.Tetanus);

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<CogspringBow>()
				.AddIngredient<EnchantedCog>(RuneCogs.Cost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}
}
