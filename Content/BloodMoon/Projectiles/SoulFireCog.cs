using System;
using Cogpunk.Content.BloodMoon.NPCs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.BloodMoon.Projectiles
{
	/// <summary>
	/// The Mechromancer's Soul Fire Cog: brass with a white-hot heart, in a pinwheel of soul fire (ghost green like the Cursed
	/// Conductor's, the mod's undead flame) that it leaves behind it in the air.
	/// </summary>
	public class SoulFireCog : CogpunkProjectile
	{
		public const int Lifetime = 180, FrameTicks = 2, Frames = 6, Cell = 44, Pad = 2;

		private static Asset<Texture2D> glow;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = 5;
			ProjectileID.Sets.TrailingMode[Type] = 0;
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetDefaults() {
			Projectile.width = 18;                               // the cog's teeth (the fire round it is light, not body)
			Projectile.height = 18;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = true;
			Projectile.penetrate = 1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Frames;
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.12f, 0.45f, 0.35f);
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, Mechromancer.SoulDust, out Dust d)) {
				d.noGravity = true;
				d.velocity = -Projectile.velocity * 0.2f;
				d.scale = 1.1f;
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item10 with { Pitch = 0.2f, Volume = 0.5f, MaxInstances = 4 }, Projectile.Center);
			for (int i = 0; i < 10; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, i % 3 == 0 ? DustID.Copper : Mechromancer.SoulDust,
					out Dust d)) {
					d.noGravity = i % 3 != 0;
					d.velocity *= 1.8f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Math.Clamp(Projectile.frame, 0, Frames - 1) * (Cell + Pad), Cell, Cell);
			if (source.Bottom > texture.Height) {
				return false;                                    // the fallback texture: draw nothing rather than garbage
			}
			Vector2 at = (Projectile.Center - Main.screenPosition - new Vector2(Cell * 0.5f)).Floor();
			if (glow?.IsLoaded == true) {
				for (int k = 4; k >= 2; k -= 2) {                    // the fire it leaves behind
					if (k < Projectile.oldPos.Length && Projectile.oldPos[k] != Vector2.Zero) {
						Vector2 was = (Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition - new Vector2(Cell * 0.5f)).Floor();
						Main.EntitySpriteDraw(glow.Value, was, source, new Color(255, 255, 255, 0) * (0.44f - k * 0.07f), 0f, Vector2.Zero, 1f, SpriteEffects.None);
					}
				}
			}
			Main.EntitySpriteDraw(texture, at, source, Color.Lerp(lightColor, Color.White, 0.55f), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			if (glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, at, source, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);   // the fire: fullbright
			}
			return false;
		}
	}
}
