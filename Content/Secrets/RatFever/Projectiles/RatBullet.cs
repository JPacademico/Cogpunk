using Cogpunk.Content.Secrets.RatFever.Buffs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using R = Cogpunk.Content.Secrets.RatFever.NPCs.RatChariotRigData;

namespace Cogpunk.Content.Secrets.RatFever.Projectiles
{
	/// <summary>One round out of a <see cref="NPCs.RatChariot"/>'s gatling gun: straight, brass, its tail glowing (<see
	/// cref="R.BulletHeadings"/> pre-turned cells); it carries the plague.</summary>
	public class RatBullet : CogpunkProjectile
	{
		public const int HitDamage = 46;                                // Expert
		public const float Speed = 10.5f;
		public const int LifeTicks = 130;

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = 1;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = LifeTicks;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.3f, 0.18f, 0.05f);
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			BubonicPlague.Infect(target);
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ || timeLeft <= 0) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item10 with { Volume = 0.35f, Pitch = 0.3f, MaxInstances = 4 }, Projectile.Center);
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.MinecartSpark, out Dust d)) {
					d.velocity = Projectile.velocity * -0.15f + Main.rand.NextVector2Circular(1.5f, 1.5f);
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			HeadingSprite.Draw(TextureAssets.Projectile[Type].Value, Projectile.Center - Main.screenPosition, HeadingSprite.RowOf(Projectile.velocity, R.BulletHeadings), R.BulletCell, 2,
				Color.Lerp(lightColor, Color.White, 0.7f));
			return false;
		}
	}
}
