using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m.Weapons
{
	/// <summary>
	/// Scrapmancer (Trash-Tr0m drop, magic): a tome bound in scrap plates with Trash-Tr0m's face on its cover, held
	/// out towards the cursor like vanilla's spell tomes. Each cast sends Trash-Tr0m's junk shockwave (<see
	/// cref="ScrapmancerWave"/>) rolling along the ground towards the cursor's side: it follows the terrain, hits up
	/// to <see cref="ScrapmancerWave.MaxHits"/> enemies (each once), knocks them flying and runs a whole screen (<see
	/// cref="ScrapmancerWave.Lifetime"/> x <see cref="WaveSpeed"/> = 1920 px) unless a wall or a pit breaks it.
	/// <para>0.15.0 (user, 2026-12-03: "scrapmancer should be a book instead of a hand so it resembles more a mage
	/// weapon. also the wave from it should be slower and pierce up to 5 enemies now. reduce mana cost to 10 and
	/// increase damage by 6"): a book held out (it was a palm slammed down), the wave 16 -> 10 px a tick (my call: the
	/// same screen of reach over 3.2 s instead of 2), every enemy -> 5, 12 -> 10 mana, 33 -> 39 damage.</para>
	/// <para>It needs ground within <see cref="MaxGroundDrop"/> tiles below the player: without it <see
	/// cref="CanUseItem"/> refuses, so no mana is spent on a wave that couldn't exist. Only the owner spawns.
	public class Scrapmancer : CogpunkItem
	{
		public const int Damage = 39;
		public const int UseTime = 30;
		public const int ManaCost = 10;
		public const float WaveSpeed = 10f;
		public const int MaxGroundDrop = 20;            // tiles below the player's feet searched for ground
		private const int StartAhead = 20;              // px in front of the player where the wave starts

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 9f;
			Item.DamageType = DamageClass.Magic;
			Item.mana = ManaCost;
			Item.useStyle = ItemUseStyleID.Shoot;        // held out towards the cursor, like vanilla's spell tomes
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.UseSound = SoundID.Item8 with { Pitch = -0.4f };
			Item.shoot = ModContent.ProjectileType<ScrapmancerWave>();
			Item.shootSpeed = WaveSpeed;
			Item.width = 30;                             // the 15x18 tome at 2x
			Item.height = 36;
			Item.value = Item.sellPrice(gold: 1);
			Item.rare = ItemRarityID.Blue;
		}

		public override bool CanUseItem(Player player) {
			return FindStart(player, WaveDirection(player), out _);
		}

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			int dir = WaveDirection(player);
			player.ChangeDir(dir);
			if (FindStart(player, dir, out Vector2 bottom)) {
				Vector2 centre = bottom - new Vector2(0f, ScrapmancerWave.HitboxHeight * 0.5f);
				SafeSpawn.TryNewProjectile(source, centre, new Vector2(dir * WaveSpeed, 0f), type, damage, knockback, out _, player.whoAmI);
			}
			return false;
		}

		/// <summary>Towards the cursor (owner-side input; other sides never call this).</summary>
		private static int WaveDirection(Player player) {
			if (player.whoAmI != Main.myPlayer) {
				return player.direction;
			}
			return Main.MouseWorld.X >= player.Center.X ? 1 : -1;
		}

		/// <summary>
		/// The ground point the wave starts from: the first surface under a point just ahead of the player, from a tile
		/// above the feet down to <see cref="MaxGroundDrop"/> tiles. At most MaxGroundDrop + 2 bounds-checked reads.
		/// </summary>
		public static bool FindStart(Player player, int dir, out Vector2 bottom) {
			int x = (int)((player.Center.X + dir * StartAhead) / 16f);
			int feet = (int)(player.Bottom.Y / 16f);
			bool airAbove = !ScrapmancerWave.Solid(x, feet - 2);
			for (int y = feet - 1; y <= feet + MaxGroundDrop; y++) {
				bool solid = ScrapmancerWave.Solid(x, y);
				if (solid && airAbove) {
					bottom = new Vector2(x * 16f + 8f, y * 16f);
					return true;
				}
				airAbove = !solid;
			}
			bottom = Vector2.Zero;
			return false;
		}
	}
}
