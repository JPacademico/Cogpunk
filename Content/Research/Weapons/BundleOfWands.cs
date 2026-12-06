using System;
using System.IO;
using Cogpunk.Content.Gems.Items;
using Cogpunk.Content.Gems.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Research.Weapons
{
	/// <summary>
	/// Bundle of Wands, the seven vanilla gem staffs and the Jade Staff bound together. Its recipe is unlocked by
	/// Bundle Up! after Rainbow Robe research.
	/// <para>Each use fires one jade bolt and five of the seven vanilla gem bolts, each the
	/// staff's own: its projectile, its speed, its share of the damage and its knockback (decompiled 1.4.4
	/// <c>Item.SetDefaults</c> 739-744 and 3377: Amethyst 15 / 6 / 3.25, Topaz 16 / 6.5 / 3.5, Sapphire 18 / 7.5 /
	/// 4, Emerald 19 / 8 / 4.25, Ruby 21 / 9 / 4.75, Diamond 23 / 9.5 / 5.5, Amber 21 / 9 / 4.75: damage / speed /
	/// knockback), spread over +-<see cref="SpreadDegrees"/>. A bolt deals <see cref="Item.damage"/> x its staff's
	/// damage / 19 (the staffs' average), so damage bonuses reach every bolt. Only the diamond bolt pierces.</para>
	/// </summary>
	public class BundleOfWands : CogpunkItem
	{
		public const int Damage = 31, UseTime = 40, Mana = 29, Bolts = 6, RopeCost = 10;
		public const float Knockback = 4.5f, SpreadDegrees = 9f, AverageStaffDamage = 19f, MuzzleOffset = 48f;

		private static readonly int[] staffItems = { ItemID.AmethystStaff, ItemID.TopazStaff, ItemID.SapphireStaff, ItemID.EmeraldStaff,
			ItemID.RubyStaff, ItemID.DiamondStaff, ItemID.AmberStaff };
		private static readonly int[] boltTypes = { ProjectileID.AmethystBolt, ProjectileID.TopazBolt, ProjectileID.SapphireBolt,
			ProjectileID.EmeraldBolt, ProjectileID.RubyBolt, ProjectileID.DiamondBolt, ProjectileID.AmberBolt };
		private static readonly float[] boltSpeeds = { 6f, 6.5f, 7.5f, 8f, 9f, 9.5f, 9f };
		private static readonly int[] staffDamage = { 15, 16, 18, 19, 21, 23, 21 };
		private static readonly float[] staffKnockback = { 3.25f, 3.5f, 4f, 4.25f, 4.75f, 5.5f, 4.75f };
		private static readonly int[] order = { 0, 1, 2, 3, 4, 5, 6 };

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.DamageType = DamageClass.Magic;
			Item.mana = Mana;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.UseSound = SoundID.Item43 with { Pitch = -0.3f };
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.shoot = ProjectileID.AmethystBolt;             // each bolt's type is picked in Shoot
			Item.shootSpeed = 8f;
			Item.knockBack = Knockback;
			Item.width = 66;
			Item.height = 26;
			Item.value = Item.sellPrice(0, 1);
			Item.rare = ItemRarityID.Green;
		}

		/// <summary>The hand on the pistol grip under the stock: the sprite back 10 px and up 4.</summary>
		public override Vector2? HoldoutOffset() => new Vector2(-10f, -4f);

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			Vector2 dir = velocity.SafeNormalize(new Vector2(player.direction, 0f));
			Vector2 muzzle = dir * MuzzleOffset;
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;                             // from the gem tips (not through a wall)
			}
			SpawnBolt(player, source, position, dir, damage, knockback, ModContent.ProjectileType<JadeBolt>(),
				JadeStaff.ShotSpeed, JadeStaff.Damage, JadeStaff.Knockback);
			for (int i = order.Length - 1; i > 0; i--) {
				int j = Main.rand.Next(i + 1);
				(order[i], order[j]) = (order[j], order[i]);
			}
			for (int k = 0; k < Bolts - 1 && k < order.Length; k++) {
				int g = order[k];
				SpawnBolt(player, source, position, dir, damage, knockback, boltTypes[g], boltSpeeds[g], staffDamage[g], staffKnockback[g]);
			}
			return false;
		}

		private static void SpawnBolt(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 dir, int damage,
			float knockback, int boltType, float speed, int gemDamage, float gemKnockback) {
			float angle = MathHelper.ToRadians(Main.rand.NextFloat(-SpreadDegrees, SpreadDegrees));
			Vector2 velocity = dir.RotatedBy(angle) * speed * Main.rand.NextFloat(0.94f, 1.06f);
			int scaledDamage = Math.Max(1, (int)Math.Round(damage * gemDamage / AverageStaffDamage));
			float scaledKnockback = knockback * gemKnockback / Knockback;
			bool jade = boltType == ModContent.ProjectileType<JadeBolt>();
			SafeSpawn.TryNewProjectile(source, position, velocity, boltType, scaledDamage, scaledKnockback, out _, player.whoAmI,
				ai0: jade ? velocity.X : 0f, ai1: jade ? velocity.Y : 0f);
		}

		public override void AddRecipes() {
			Recipe recipe = CreateRecipe();
			foreach (int staff in staffItems) {
				recipe.AddIngredient(staff);
			}
			recipe.AddIngredient<JadeStaff>().AddIngredient(ItemID.Rope, RopeCost).AddTile(TileID.WorkBenches).Register();
		}
	}

	/// <summary>Bundle bolts can each hit the same enemy once. Only diamond retains its normal penetration.
	/// The source flag travels with projectile sync, so using a gem staff on its own retains its normal behavior.</summary>
	public sealed class BundledGemBolt : GlobalProjectile
	{
		private bool bundled;
		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) =>
			entity.type is ProjectileID.AmethystBolt or ProjectileID.TopazBolt or ProjectileID.SapphireBolt
				or ProjectileID.EmeraldBolt or ProjectileID.RubyBolt or ProjectileID.DiamondBolt or ProjectileID.AmberBolt
			|| entity.type == ModContent.ProjectileType<JadeBolt>();

		private void Apply(Projectile projectile) {
			if (bundled) {
				projectile.usesLocalNPCImmunity = true;
				projectile.localNPCHitCooldown = -1;
				if (projectile.type != ProjectileID.DiamondBolt) {
					projectile.penetrate = projectile.maxPenetrate = 1;
				}
			}
		}

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			bundled = source is EntitySource_ItemUse use && use.Item.ModItem is BundleOfWands;
			Apply(projectile);
		}

		public override void SendExtraAI(Projectile projectile, BitWriter bitWriter, BinaryWriter binaryWriter) =>
			bitWriter.WriteBit(bundled);

		public override void ReceiveExtraAI(Projectile projectile, BitReader bitReader, BinaryReader binaryReader) {
			bundled = bitReader.ReadBit();
			Apply(projectile);
		}
	}
}
