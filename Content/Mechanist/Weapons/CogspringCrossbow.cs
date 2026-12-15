using Cogpunk.Content.OldBrassTown.Items;
using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// Cogspring Crossbow (0.41.0; user, 2026-12-15: "add a new mechanist weapon called "cogspring crossbow" crafted with rusted cogs
	/// tarnished brass and chain. it should shoot a high speed arrow (consumes arrow) and cost 12 steam per attack. it should have a
	/// 32 use time deal 37 damage (+arrow damage) and 8% base crit"): the Cogspring Sword's ranged sibling, a brass steam crossbow
	/// whose prod ends in two cog cams. Each use fires the ammo's own arrow (its damage and effects added, vanilla's ammo rules) at
	/// <see cref="ShotSpeed"/> plus the arrow's speed, from the bolt rail's tip; a Mechanist far-range weapon (D3 rule 10), so the
	/// Backliner path counts it. Its 8% base crit is the user's, over the Orange step's 7% (<see cref="IFixedBaseCrit"/>).
	/// <para>No arrows: vanilla doesn't start the use (decompiled <c>Player.ItemCheck_CheckCanUse</c>: <c>HasAmmo</c>), so no steam is
	/// paid. The steam is paid once a shot in <see cref="MechanistWeapon.UseItem"/>.</para>
	/// </summary>
	public class CogspringCrossbow : MechanistWeapon, IFixedBaseCrit
	{
		public const int Damage = 37;                          // "deal 37 damage (+arrow damage)"
		public const int UseTime = 32;                         // "a 32 use time"
		public const int Steam = 12;                           // "cost 12 steam per attack"
		public const int CritChance = 8;                       // "8% base crit"
		public const float ShotSpeed = 16f;                    // "a high speed arrow" (my call: the Cogspring Bow's 9 nearly doubled)
		public const float Knockback = 4.5f;                   // my call: a heavy bolt, the Cog-launcher's 4 and a half
		public const int BarCost = 12, CogCost = 18, ChainCost = 8;   // my call: the Cogspring Sword's parts (it adds a Flintsword)

		// the sprite (CogspringCrossbow.png, 68x40: art/mechanist/make_cogspring_crossbow_art.py; facing right like every gun, D4 rule 8)
		public const int SpriteWidth = 68, SpriteHeight = 40;
		/// <summary>
		/// Vanilla pivots a gun on the player's centre at the sprite's (-X, middle) point (decompiled <c>ItemCheck_ApplyUseStyle</c>
		/// use style 5 and <c>DrawPlayer_27_HeldItem</c>): 14 px in from the stock's end puts the pistol grip in the hand and the stock
		/// against the shoulder (the Barrel Gun's hold).
		/// </summary>
		public static readonly Vector2 Holdout = new(-14f, 2f);
		public const float MuzzleDistance = 40f;               // the centre to the bolt's middle on the drawn rail, along the aim
		public const float BoltRise = 5f;                      // the drawn bolt lies 5 px above the sprite's middle line

		private static readonly SoundStyle Thunk = SoundID.Item5 with { Pitch = -0.45f, Volume = 0.95f, PitchVariance = 0.08f, MaxInstances = 3 };
		private static readonly SoundStyle Hiss = SoundID.Item34 with { Pitch = 0.3f, Volume = 0.3f, MaxInstances = 2 };   // the Mechanist's steam

		public override decimal SteamCost => Steam;

		public int BaseCrit => CritChance;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			GunRecoil.Register(Type, kickBackPx: 3f, kickUpRadians: 0.07f, durationTicks: 12);   // a crossbow barely climbs
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.knockBack = Knockback;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.useAmmo = AmmoID.Arrow;                       // "consumes arrow"
			Item.shoot = ProjectileID.WoodenArrowFriendly;     // replaced by the ammo's arrow (vanilla's PickAmmo)
			Item.shootSpeed = ShotSpeed;
			Item.UseSound = Thunk;
			Item.width = SpriteWidth;
			Item.height = SpriteHeight;
			Item.value = Item.sellPrice(gold: 2, silver: 50);
			Item.rare = ItemRarityID.Orange;
		}

		public override Vector2? HoldoutOffset() => Holdout;

		/// <summary>The arrow leaves from the drawn bolt (when no wall stands between it and the player), through <see cref="SafeSpawn"/>:
		/// along the aim, and up the sprite as it is drawn (the sprite flips with the facing, its top stays up).</summary>
		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			Vector2 aim = velocity.SafeNormalize(Vector2.UnitX * player.direction);
			Vector2 muzzle = aim * MuzzleDistance + aim.RotatedBy(-MathHelper.PiOver2 * player.direction * player.gravDir) * BoltRise;
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;
			}
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI);
			return false;
		}

		/// <summary>Every client, from the synced use: the steam spent vents from the stock as the bolt flies (visual only).</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			if (Main.dedServ || !player.ItemAnimationJustStarted) {
				return;
			}
			SoundEngine.PlaySound(Hiss, player.Center);
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			Vector2 back = new(-player.direction * 10f, -6f);
			for (int i = 0; i < 4; i++) {
				if (SafeSpawn.TryNewDust(player.Center + back - new Vector2(4f), 8, 8, DustID.Smoke, out Dust d, 0f, 0f, 100,
					new Color(238, 241, 243), 1.0f)) {
					d.velocity = new Vector2(-player.direction * Main.rand.NextFloat(0.4f, 1.4f), -Main.rand.NextFloat(0.6f, 1.6f));
					d.noGravity = true;
				}
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<TarnishedBrassBar>(BarCost)
				.AddIngredient<RustedCog>(CogCost)
				.AddIngredient(ItemID.Chain, ChainCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
