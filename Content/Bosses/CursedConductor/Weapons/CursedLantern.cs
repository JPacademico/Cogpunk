using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.CursedConductor.Weapons
{
	/// <summary>
	/// Cursed Lantern, a mage weapon the Cursed Conductor drops. Held out in the hand toward the cursor, as
	/// vanilla's spell tomes are, it lets a soul go at the cursor from its glass: a <see cref="SoulFire"/>, which
	/// passes through blocks; at most <see cref="SoulFire.MaxSouls"/> drifting at once, the oldest fading when a new one
	/// goes over (a soul chasing an enemy never fades).
	/// <para>The Conductor is fought at the Wall of Flesh's tier (T5 in; its anchor the Laser Rifle: 29 damage, 12
	/// use time, 8 mana): <see cref="Damage"/> damage, <see cref="UseTime"/> use time, <see cref="Mana"/> mana, its
	/// rarity's base crit (Light Red: 8%, <see cref="Core.Combat.RarityCrit"/>). 0.10.0 (user, 2026-12-02: "reduce cursed lantern damage to 38 but reduce the mana cost to 12"): 40
	/// -> 38 damage, 16 -> 12 mana. 0.15.0 (user, 2026-12-03: "increase cursed lantern damage to 42"): 38 -> 42. 0.91.0 (user, 2026-12-29: "Also increase
	/// cursed lantern damage"): 42 -> 48, as far over its anchor as a weapon goes (D3: +15%).</para>
	/// </summary>
	public class CursedLantern : CogpunkItem
	{
		public const int Damage = 48, UseTime = 18;
		public const int Mana = 12;
		public const float SoulSpeed = 3.5f;
		private const float GlassReach = 18f;               // from the hand's pivot out along the aim to the lantern's glass
		private static readonly Vector2 Holdout = new(-2f, 0f);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 3f;
			Item.DamageType = DamageClass.Magic;
			Item.mana = Mana;
			Item.useStyle = ItemUseStyleID.Shoot;          // held out toward the cursor, like vanilla's spell tomes
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.UseSound = SoundID.Item8 with { Pitch = 0.3f, Volume = 0.7f };
			Item.noMelee = true;
			Item.shoot = ModContent.ProjectileType<SoulFire>();
			Item.shootSpeed = SoulSpeed;
			Item.width = 20;
			Item.height = 28;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.LightRed;              // the Wall of Flesh's drops' rarity
		}

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(SoulFire.MaxSouls);

		public override Vector2? HoldoutOffset() => Holdout;

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			position += velocity.SafeNormalize(Vector2.UnitX * player.direction) * GlassReach;   // the soul leaves the lantern's glass
			                                                // (a wall there is no matter: souls pass through blocks since 0.10.0)
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI);
			return false;
		}
	}
}
