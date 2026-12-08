using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// Sparkler: a clockwork brass-and-oak striker pistol with a hardened metal anvil at the tip and a pivoting
	/// mechanical hammer (<see cref="SparklerLayer"/>) that slams down onto the metal tip to shower <see
	/// cref="SparkCount"/> Wand of Sparking sparks (<c>ProjectileID.WandOfSparkingSpark</c>) across a <see
	/// cref="SpreadDegrees"/>-degree cone for <see cref="Cost"/> steam.
	/// </summary>
	public class Sparkler : MechanistWeapon
	{
		public const int Cost = 2;
		public const int Damage = 16;
		public const int SparkCount = 3;
		public const int UseTime = 48;
		public const float SpreadDegrees = 24f;
		public const float ShotSpeed = 7.5f, Knockback = 2f;
		public const float MuzzleDistance = 34f;                  // from grip to the struck metal anvil at the tip
		public const int LocalImmunityTicks = 15;
		public const int CogCost = 3, BarCost = 3;

		public static readonly Vector2 Holdout = new(-8f, 2f);

		public override decimal SteamCost => Cost;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(SparkCount);

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = Knockback;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.noUseGraphic = true;                             // SparklerLayer draws the animated striker hammer
			Item.UseSound = SoundID.Item36 with { Pitch = 0.25f, Volume = 0.8f };
			Item.shoot = ProjectileID.WandOfSparkingSpark;
			Item.shootSpeed = ShotSpeed;
			Item.width = 48;
			Item.height = 26;
			Item.value = Item.sellPrice(silver: 8);
			Item.rare = ItemRarityID.White;
		}

		public override Vector2? HoldoutOffset() => Holdout;

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			Vector2 dir = velocity.SafeNormalize(Vector2.UnitX * player.direction);
			ShowerSparks(player, source, position, dir, dir * MuzzleDistance, velocity.Length(), SparkCount, SpreadDegrees, damage, knockback,
				LocalImmunityTicks, 6);
			return false;
		}

		/// <summary>
		/// The spark shower (the Sparkler's, and since 0.27.0 the <see cref="Hellsparkler"/>'s): from <paramref
		/// name="position"/> moved out to the muzzle (<paramref name="muzzle"/>, unless a wall is in the way), <paramref
		/// name="count"/> Wand of Sparking sparks fanned evenly across <paramref name="spreadDegrees"/> with a little jitter,
		/// Mechanist damage, each with its own immunity (<paramref name="localImmunityTicks"/>) so all can hit one enemy; a puff
		/// of <paramref name="dust"/> flames (clients). The owner's (vanilla calls <c>Shoot</c> on the owner only).
		/// </summary>
		public static void ShowerSparks(Player player, IEntitySource source, Vector2 position, Vector2 dir, Vector2 muzzle, float baseSpeed,
			int count, float spreadDegrees, int damage, float knockback, int localImmunityTicks, int dust) {
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;
			}
			float halfSpread = MathHelper.ToRadians(spreadDegrees * 0.5f);
			for (int i = 0; i < count; i++) {
				float fraction = count > 1 ? (i / (float)(count - 1)) * 2f - 1f : 0f;
				float angle = fraction * halfSpread + Main.rand.NextFloat(-0.035f, 0.035f);
				float speed = baseSpeed * Main.rand.NextFloat(0.92f, 1.08f);
				Vector2 sparkVel = dir.RotatedBy(angle) * speed;
				if (SafeSpawn.TryNewProjectile(source, position, sparkVel, ProjectileID.WandOfSparkingSpark, damage, knockback, out Projectile proj, player.whoAmI)) {
					proj.DamageType = ModContent.GetInstance<MechanistDamage>();
					proj.usesLocalNPCImmunity = true;
					proj.localNPCHitCooldown = localImmunityTicks;
				}
			}
			if (!Main.dedServ && CogpunkClientConfig.RollEffect()) {
				for (int i = 0; i < dust; i++) {
					if (SafeSpawn.TryNewDust(position - new Vector2(4f), 8, 8, DustID.Torch, out Dust d)) {
						d.velocity = dir.RotatedByRandom(0.5f) * Main.rand.NextFloat(1.5f, 4f);
						d.noGravity = true;
						d.scale = 1.2f;
					}
				}
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<RustedCog>(CogCost)
				.AddRecipeGroup(VanillaRecipeGroups.CopperBar, BarCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
