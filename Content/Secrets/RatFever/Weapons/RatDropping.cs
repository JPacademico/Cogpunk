using System;
using Cogpunk.Content.Secrets.RatFever.Buffs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.RatFever.Weapons.TheShitgunRigData;

namespace Cogpunk.Content.Secrets.RatFever.Weapons
{
	/// <summary>One pellet of <see cref="TheShitgun"/>'s: straight for <see cref="FlatTicks"/> ticks, then it drops; one enemy, which gets the
	/// Bubonic Plague for <see cref="PlagueTicks"/>, and it is a splat. <c>ai[0]</c>: the px it flies inside the gun, unseen.</summary>
	public class RatDropping : CogpunkProjectile
	{
		public const int FlatTicks = 26, LifeTicks = 110, PlagueTicks = 3 * 60;
		public const float Drop = 0.2f, MaxFall = 14f;

		public override void SetDefaults() {
			Projectile.width = 10;
			Projectile.height = 10;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Ranged;
			Projectile.penetrate = 1;
			Projectile.tileCollide = true;
			Projectile.timeLeft = LifeTicks;
			Projectile.aiStyle = -1;
		}

		private int Age => LifeTicks - Projectile.timeLeft;

		/// <summary>Out of the barrel.</summary>
		private bool Out => Age * Projectile.velocity.Length() >= Projectile.ai[0];

		public override void AI() {
			if (Age > FlatTicks) {
				Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Drop, MaxFall);
			}
			if (!Main.dedServ && Out && Main.rand.NextBool(6) && CogpunkClientConfig.RollEffect()) {
				Trail(Projectile);
			}
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			BubonicPlague.Infect(target, PlagueTicks);
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			BubonicPlague.Infect(target);
		}

		public override void OnKill(int timeLeft) => Splat(Projectile);

		public override bool PreDraw(ref Color lightColor) {
			if (!Out) {
				return false;
			}
			HeadingSprite.Draw(TextureAssets.Projectile[Type].Value, Projectile.Center - Main.screenPosition,
				HeadingSprite.RowOf(Projectile.velocity, R.DroppingHeadings), R.DroppingCell, 2, lightColor);
			return false;
		}

		/// <summary>Vanilla's smoke in this colour is a smell.</summary>
		internal static readonly Color Stink = new(176, 206, 96);

		/// <summary>Clients: the smell behind a flying one (the Rat King's too).</summary>
		internal static void Trail(Projectile p) {
			if (SafeSpawn.TryNewDust(p.position, p.width, p.height, DustID.Smoke, out Dust d, 0f, 0f, 90, Stink, 0.9f)) {
				d.velocity = p.velocity * 0.1f - Vector2.UnitY * 0.3f;
				d.noGravity = true;
			}
		}

		/// <summary>Clients: a dropping landing: the splat, crumbs, a wet noise.</summary>
		internal static void Splat(Projectile p) {
			if (Main.dedServ) {
				return;
			}
			FrameBurst.TryPlay<DroppingSplat>(p.Center);
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(p.position, p.width, p.height, DustID.Poop, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(2f, 2f) - Vector2.UnitY;
				}
			}
			SoundEngine.PlaySound(SoundID.NPCDeath1 with { Pitch = 0.6f, PitchVariance = 0.2f, Volume = 0.25f, MaxInstances = 5 }, p.Center);
		}
	}
}
