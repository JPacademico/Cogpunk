using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// Cak-ti: a rapid-fire cactus gun on an oak stock with a rusted cog joint, unlocked via the <c>Mandacaru</c>
	/// research node (revealed upon obtaining a Cactus block). Fires dead-straight <see cref="CaktiSpike"/>s that
	/// stay embedded in the struck enemy without expiring after 5 seconds: reaching <see
	/// cref="CaktiSpike.BurstCount"/> (7) spikes on the same enemy causes all stuck spikes to burst outward in every
	/// direction and deals bonus damage to the host. Killing an enemy before 7 stacks still flings its embedded spikes.
	/// </summary>
	public class Cakti : CogpunkItem
	{
		public const int Damage = 10;
		public const int UseTime = 11;
		public const float AmmoSaveChance = 0.33f;
		public const float ShootSpeed = 11f;
		public const float Knockback = 1f;
		public const float MuzzleDistance = 30f;
		public const int CactusCost = 20, CogCost = 7;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(CaktiSpike.BurstCount,
			(int)System.Math.Round(AmmoSaveChance * 100f), CaktiSpike.BurstDamageMultiplier);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			Core.Visuals.GunRecoil.Register(Type, kickBackPx: 2f, kickUpRadians: 0.08f, durationTicks: 7);   // 0.17.0: a gentler kick (user: 'too exagerated')
		}

		public override void SetDefaults() {
			Item.width = 52;
			Item.height = 26;
			Item.DamageType = DamageClass.Ranged;
			Item.damage = Damage;
			Item.knockBack = Knockback;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.noMelee = true;
			Item.autoReuse = true;
			Item.useAmmo = AmmoID.Bullet;
			Item.shoot = ProjectileID.Bullet;                // replaced by a CaktiSpike in ModifyShootStats
			Item.shootSpeed = ShootSpeed;
			Item.UseSound = SoundID.Item11 with { Pitch = 0.45f, Volume = 0.7f };
			Item.value = Item.sellPrice(silver: 60);
			Item.rare = ItemRarityID.Blue;
		}

		public override Vector2? HoldoutOffset() => new Vector2(-4f, 0f);

		public override bool CanConsumeAmmo(Item ammo, Player player) => Main.rand.NextFloat() >= AmmoSaveChance;

		public override void ModifyShootStats(Player player, ref Vector2 position, ref Vector2 velocity, ref int type, ref int damage, ref float knockback) {
			type = ModContent.ProjectileType<CaktiSpike>();
			Vector2 muzzle = velocity.SafeNormalize(Vector2.Zero) * MuzzleDistance;
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient(ItemID.Cactus, CactusCost)
				.AddIngredient<RustedCog>(CogCost)
				.AddTile(TileID.WorkBenches)
				.Register();
		}
	}
}
