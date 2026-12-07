using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m.Weapons
{
	/// <summary>
	/// Scrap Launcher (Trash-Tr0m drop): Trash-Tr0m's own jaw and grinder turned into a hand cannon, a Mechanist
	/// weapon: it burns steam like every Mechanist weapon and fires what the boss spits, in a rhythm (user,
	/// 2026-12-03: "make so scrap launcher shoots a big scrap ball on every third attack instead of on right mouse
	/// click (remove the right mouse click skill)"): two lumps of chewed scrap (<see cref="ScrapLauncherChunk"/>),
	/// then the big scrap ball (<see cref="ScrapLauncherBall"/>, x<see cref="BigShotMultiplier"/> damage and x<see
	/// cref="BigShotKnockback"/> knockback) with its heavier recoil (<see cref="BigShotUseTime"/> ticks). Every attack
	/// costs <see cref="Steam"/> (the ball too: a tank that pays for two lumps always pays for the ball, so the rhythm
	/// never overheats a player mid-volley). Both burst on impact (<see cref="ScrapImpact"/>). The ball is lobbed to pass
	/// through the cursor (<see cref="LobVelocity"/>): it follows the lumps' aim now, and fired level its 44 px body
	/// starts a pixel into the floor at a standing player's hand height, so it would bounce at the muzzle and break.
	/// <para>The count is the owner's (<see cref="Shoot"/> only runs there): vanilla sets the use's time before the
	/// shot (decompiled <c>Player.ItemCheck_Shoot</c>: <c>ApplyItemTime</c>, then <c>CombinedHooks.Shoot</c>), so the
	/// use-time hooks read the count of the attack being made and the shot moves it on. Other clients see the owner's
	/// projectiles; only their copy of the arm's animation length can differ, for a moment.</para>
	/// </summary>
	public class ScrapLauncher : MechanistWeapon
	{
		public const int Steam = 3;
		public const int BallEvery = 3;                  // the third attack of every three is the ball

		public const int Damage = 26;
		public const int UseTime = 18;
		public const int BigShotUseTime = 31;
		public const float BigShotMultiplier = 3f;                       // 0.16.0 (user, 2026-12-03): 'reduce the damage of the third shot to 3x instead of 3.5x'
		public const float BigShotKnockback = 1.6f;
		public const float ChunkSpeed = 14f;
		public const float BallSpeed = 11f;
		/// <summary>
		/// 0.17.0 (user: "the third stronger attack of the scraplauncher should knockback the player when fired to add more
		/// impact. 1,5 block knockback"): the ball throws its shooter back at this speed, away from the aim, px a tick. Vanilla
		/// slows a player who isn't running by <c>runSlowdown</c> (0.2) a tick on the ground (decompiled
		/// <c>Player.HorizontalMovement</c>) and moves them before the item check that fires (decompiled <c>Player.Update</c>:
		/// <c>HorizontalMovement</c>, the collision move, then <c>ItemCheckWrapped</c>), so the first move is already slowed:
		/// 3.0 + 2.8 + ... + 0.2 = v^2 / 2a - v / 2 = 24 px, 1.5 tiles (less while running at the target, about twice in the air,
		/// where the slowdown is halved).
		/// </summary>
		public const float BallKickback = 3.2f;
		private const float MuzzleDistance = 30f;       // from the hand to the jaw at the gun's front
		private const float MinLobDistance = 32f;       // a cursor closer than 2 tiles across is aimed as if 2 tiles away
		private const float Sin45 = 0.70710678f;

		/// <summary>Attacks made since the last ball (0, 1, 2): the next is the ball at <see cref="BallEvery"/> - 1.</summary>
		private int shots;

		public override decimal SteamCost => Steam;

		/// <summary>Whether the attack <paramref name="player"/> makes next (or is making) is the big ball.</summary>
		public bool NextIsBall(Player player) => player.whoAmI == Main.myPlayer && shots >= BallEvery - 1;

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 6.5f;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.shoot = ModContent.ProjectileType<ScrapLauncherChunk>();
			Item.shootSpeed = ChunkSpeed;
			Item.width = 52;
			Item.height = 28;
			Item.value = Item.sellPrice(gold: 1);
			Item.rare = ItemRarityID.Blue;
		}

		// The ball's heavier recoil: a multiplier, not a change to Item.useTime.
		public override float UseTimeMultiplier(Player player) => NextIsBall(player) ? BigShotUseTime / (float)UseTime : 1f;

		public override float UseAnimationMultiplier(Player player) => UseTimeMultiplier(player);

		/// <summary>
		/// Vanilla draws a gun with its sprite's vertical centre on the player's MountedCenter and the point
		/// HoldoutOffset.X px from its left end on the hand (decompiled Player.ItemCheck_ApplyUseStyle_Inner and
		/// PlayerDrawLayers useStyle 5; X replaces the default 10, Y is added). The old 72x40 sprite had the gun body
		/// in its top half, so it was drawn up over the head. The 52x24 sprite runs the barrel along its centre line
		/// with the grip hanging below, and the hand sits 6 px from the butt, on the grip.
		/// </summary>
		public override Vector2? HoldoutOffset() => new Vector2(-6f, 0f);

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			bool big = NextIsBall(player);
			shots = big ? 0 : Math.Min(shots + 1, BallEvery - 1);
			Vector2 direction = velocity.SafeNormalize(Vector2.UnitX * player.direction);
			Vector2 muzzle = direction * MuzzleDistance;
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;                      // leave from the jaw, unless that is inside a wall
			}
			// The projectiles play their own launch sound on their first tick, so every client hears it.
			if (big) {
				Vector2 lob = LobVelocity(Main.MouseWorld - position, BallSpeed, ScrapLauncherBall.Gravity);
				SafeSpawn.TryNewProjectile(source, position, lob, ModContent.ProjectileType<ScrapLauncherBall>(),
					(int)(damage * BigShotMultiplier), knockback * BigShotKnockback, out _, player.whoAmI);
				Kickback(player, direction);
			}
			else {
				SafeSpawn.TryNewProjectile(source, position, direction * ChunkSpeed, ModContent.ProjectileType<ScrapLauncherChunk>(),
					damage, knockback, out _, player.whoAmI);
			}
			return false;
		}

		/// <summary>The owner (this runs in <see cref="Shoot"/>): the ball's recoil throws the shooter back, away from the aim's
		/// side (<see cref="BallKickback"/>; vanilla sends the owner's velocity), with a short camera punch for them; never on a
		/// minecart (its rails move it).</summary>
		private static void Kickback(Player player, Vector2 direction) {
			if (player.mount.Active && player.mount.Cart) {
				return;
			}
			float away = direction.X > 0.05f ? -1f : direction.X < -0.05f ? 1f : -player.direction;
			// 0.18.0 (user: "the knockback effect ... is interrupting the running speed from the player. It should only interrupt if
			// the player shoots in the same direction he is walking (since it pushes back), but if is on contrary directions it should
			// not cancel running speed"): running towards the aim (or standing), the kick throws them back; running away from it (the
			// kick's own way), their speed is never lowered: the faster of the run and the kick
			if (player.velocity.X * away > 0f) {
				player.velocity.X = away * Math.Max(Math.Abs(player.velocity.X), BallKickback);
			}
			else {
				player.velocity.X = away * BallKickback;
			}
			if (!Main.dedServ && player.whoAmI == Main.myPlayer && Core.Configs.CogpunkClientConfig.Instance?.ScreenShake != false) {
				Main.instance.CameraModifiers.Add(new Terraria.Graphics.CameraModifiers.PunchCameraModifier(player.Center, -direction, 3f, 8f, 10, 600f,
					"Cogpunk:ScrapLauncherKick"));
			}
		}

		/// <summary>
		/// A launch velocity of length <paramref name="speed"/> whose arc under <paramref name="gravity"/> passes through
		/// <paramref name="offset"/> (from the muzzle to the cursor): the low solution of tan(a) = (v² - sqrt(v⁴ - g(g·x² +
		/// 2·y·v²))) / (g·x), y measured upward (the Scrap armor's cog uses the same, <c>ScrapArmorPlayer.AimLob</c>). Out of
		/// reach, the 45-degree throw towards it goes as far as it can. Pure math, no allocation; always finite.
		/// </summary>
		public static Vector2 LobVelocity(Vector2 offset, float speed, float gravity) {
			if (!MathSafety.IsFinite(offset) || gravity <= 0f) {
				return new Vector2(speed, 0f);
			}
			float v2 = speed * speed;
			float side = offset.X >= 0f ? 1f : -1f;
			float x = Math.Max(Math.Abs(offset.X), MinLobDistance);
			float up = -offset.Y;
			float root = v2 * v2 - gravity * (gravity * x * x + 2f * up * v2);
			if (root < 0f) {
				return new Vector2(side * speed * Sin45, -speed * Sin45);
			}
			float angle = MathF.Atan((v2 - MathF.Sqrt(root)) / (gravity * x));
			return new Vector2(side * speed * MathF.Cos(angle), -speed * MathF.Sin(angle));
		}
	}
}
