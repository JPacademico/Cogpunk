using Cogpunk.Content.OldBrassTown.Items;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Weapons
{
	/// <summary>
	/// Cogspring Bow (0.31.0; user, 2026-12-09: "it should be a evolution of scrappy bow (scrappy bow + brass bar + bones) and
	/// shoot a sequence burst of 3 arrows per attack (consuming only one)"): a brass compound bow on two cog cams. Each use fires
	/// <see cref="ArrowsPerBurst"/> arrows one after another (<see cref="ShotTime"/> ticks apart, each aimed at the cursor as it
	/// leaves, no spread), then reloads for <see cref="ReloadTicks"/>; only the first arrow takes ammo.
	/// <para>The burst is vanilla's own (the Clockwork Assault Rifle's, decompiled 1.4.4 <c>Item.SetDefaults</c> case 434 and
	/// <c>Player.IsAmmoFreeThisShot</c>): <c>useAnimation</c> = 3 x <c>useTime</c>, so the item shoots three times a use,
	/// <c>useLimitPerAnimation</c> holding it to three whatever the attack speed, <c>consumeAmmoOnFirstShotOnly</c> making the
	/// second and third free, <c>reuseDelay</c> the pause after. Every arrow is the ammo's own projectile with its damage and
	/// effects, spawned on the owner through <see cref="SafeSpawn"/> (vanilla syncs it). The twang plays for each arrow on every
	/// client from the synced use (<see cref="UseStyle"/>).</para>
	/// </summary>
	public class CogspringBow : CogpunkItem
	{
		public const int Damage = 25;
		public const int ArrowsPerBurst = 3;
		public const int ShotTime = 6;                      // ticks between the burst's arrows
		public const int ReloadTicks = 14;                  // the pause after a burst (the Clockwork Assault Rifle's)
		public const float ArrowSpeed = 9f;
		public const int BrassCost = 8, BoneCost = 25;      // my call: "scrappy bow + brass bar + bones"

		private static readonly SoundStyle Twang = SoundID.Item5 with { Pitch = 0.15f, PitchVariance = 0.1f, MaxInstances = 4 };

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(ArrowsPerBurst);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.DefaultToBow(ShotTime, ArrowSpeed, hasAutoReuse: true);   // ranged, Arrow ammo, use style Shoot
			Item.useAnimation = ShotTime * ArrowsPerBurst;
			Item.useLimitPerAnimation = ArrowsPerBurst;
			Item.reuseDelay = ReloadTicks;
			Item.consumeAmmoOnFirstShotOnly = true;
			Item.UseSound = Twang;                         // the first arrow; UseStyle plays the others
			Item.damage = Damage;
			Item.knockBack = 2f;
			Item.width = 28;
			Item.height = 52;
			Item.value = Item.sellPrice(gold: 1);
			Item.rare = ItemRarityID.Orange;
		}

		/// <summary>Every client, from the synced use: the second and third arrows' twang, as the use crosses a third and two thirds
		/// of its length (vanilla shoots at its start and every <c>useTime</c> after, and plays the use sound only once).</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			if (Main.dedServ || player.itemAnimationMax <= 0) {
				return;
			}
			float done = 1f - player.itemAnimation / (float)player.itemAnimationMax;
			float prev = 1f - (player.itemAnimation + 1) / (float)player.itemAnimationMax;
			for (int k = 1; k < ArrowsPerBurst; k++) {
				float mark = k / (float)ArrowsPerBurst;
				if (prev < mark && done >= mark) {
					SoundEngine.PlaySound(Twang, player.Center);
				}
			}
		}

		/// <summary>One arrow per call (vanilla calls it three times a use), through <see cref="SafeSpawn"/>.</summary>
		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI);
			return false;
		}

		public override Vector2? HoldoutOffset() {
			return new Vector2(-2f, 0f);
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<ScrappyBow>()
				.AddIngredient<TarnishedBrassBar>(BrassCost)
				.AddIngredient(ItemID.Bone, BoneCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
