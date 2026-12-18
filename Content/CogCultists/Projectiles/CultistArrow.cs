using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Projectiles
{
	/// <summary>
	/// The Cog Cultist Archer's arrow (0.50.0): steel-headed with an ember point, crimson fletching. Straight, no drop
	/// (the archer aims where the target is), stopped by tiles; as vanilla's hostile arrows it passes the player it hits
	/// (decompiled <c>Projectile.Damage</c>: a hostile hit doesn't spend <c>penetrate</c>). The sprite points up (D4 rule
	/// 8) and turns with its flight, like every vanilla arrow. Damage set by the Archer through
	/// <c>ExpertStats.HostileProjectile</c>.
	/// </summary>
	public class CultistArrow : CogpunkProjectile
	{
		public const int Lifetime = 120;                         // 1320 px at 11 px/tick, past the archer's 32-tile range

		public override void SetDefaults() {
			Projectile.width = 10;
			Projectile.height = 10;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			if (Projectile.velocity != Vector2.Zero) {
				Projectile.rotation = Projectile.velocity.ToRotation() + MathHelper.PiOver2;
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center + Projectile.velocity.SafeNormalize(Vector2.Zero) * 12f, 0.3f, 0.14f, 0.04f);
			if (Main.rand.NextBool(4) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(2f), 4, 4, DustID.Torch, out Dust d)) {
				d.noGravity = true;
				d.velocity *= 0.2f;
				d.scale = 0.7f;
			}
		}

		/// <summary>A cultist's shot gives Tetanus (0.58.0, user: "all cultists should aply tetanus"), on the hit player's client.</summary>
		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			if (target.whoAmI == Main.myPlayer) {
				target.AddBuff(ModContent.BuffType<Bosses.TrashTr0m.Buffs.TetanusDebuff>(), Bosses.TrashTr0m.Buffs.TetanusContactNPC.TouchTicks);
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Dig with { Volume = 0.6f, MaxInstances = 4 }, Projectile.Center);
			for (int i = 0; i < 5; i++) {
				SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, i % 2 == 0 ? DustID.WoodFurniture : DustID.Torch, out _);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Vector2 origin = new(texture.Width * 0.5f, texture.Height * 0.5f);
			Vector2 at = (Projectile.Center - Main.screenPosition).Floor();
			Main.EntitySpriteDraw(texture, at, null, Color.Lerp(lightColor, Color.White, 0.3f), Projectile.rotation, origin, 1f, SpriteEffects.None);
			return false;
		}
	}
}
