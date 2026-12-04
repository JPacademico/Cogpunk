using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Fungimancer.Projectiles
{
	/// <summary>
	/// A cloud of the glowing mushrooms' spores: 4 x 4 tiles for 1.5 s that hurts and confuses the players inside
	/// it. Vanilla's Confused (<see cref="ConfusionTicks"/>, the same 2 s as the mushrooms' touch). Hostile, spawned
	/// by the server; the damage is the spawner's (<c>ExpertStats.HostileProjectile</c>). It hurts only while it is
	/// thick (not in its last <see cref="ThinTicks"/>); a player's hurt immunity keeps it to one hit at a time.
	/// <para>0.16.0 (user: "the animation for the confusion spore cloud ... should have more animation frames so it does not
	/// look "laggy", also make a bit more translucent so it actualy looks like a gas"): <see cref="Frames"/> frames of <see
	/// cref="FrameTicks"/> ticks (6 of 15 before), its blobs swirling and drifting a little every frame and a dithered fringe
	/// instead of an outline, drawn at <see cref="Opacity"/> (0.85 before) as a whole sprite (no translucent pixels, D4).
	/// Each frame hurts only as far as its thick part reaches (<see cref="SporeCloudData"/>, written by its generator).</para>
	/// </summary>
	public class SporeCloud : CogpunkProjectile
	{
		public const int Size = 64, Lifetime = 90, ConfusionTicks = 120, ThinTicks = 14, FadeTicks = 24;
		public const int Frames = SporeCloudData.Frames, FrameTicks = Lifetime / Frames;
		public const float Opacity = 0.55f;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
		}

		public override void SetDefaults() {
			Projectile.width = Size;
			Projectile.height = Size;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			Projectile.velocity *= 0.9f;
			int age = Lifetime - Projectile.timeLeft;
			Projectile.frame = Math.Clamp(age / FrameTicks, 0, Frames - 1);
			if (Main.dedServ) {
				return;
			}
			float glow = Projectile.timeLeft < FadeTicks ? Projectile.timeLeft / (float)FadeTicks : 1f;
			Lighting.AddLight(Projectile.Center, 0.30f * glow, 0.10f * glow, 0.34f * glow);
			if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, Main.rand.NextBool(3) ? DustID.GlowingMushroom : DustID.PurpleTorch, out Dust d)) {
				d.noGravity = true;
				d.velocity = Main.rand.NextVector2Circular(0.8f, 0.8f) - Vector2.UnitY * 0.3f;
				d.scale = 0.9f;
			}
		}

		public override bool CanHitPlayer(Player target) => Projectile.timeLeft > ThinTicks;

		/// <summary>Each frame's thick part (<see cref="SporeCloudData"/>): it hurts only as far as it is drawn thick.</summary>
		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			int f = Math.Clamp(Projectile.frame, 0, Frames - 1);
			int w = SporeCloudData.Width[f], h = SporeCloudData.Height[f];
			Rectangle cloud = new((int)Projectile.Center.X - w / 2, (int)Projectile.Center.Y - h / 2, w, h);
			return cloud.Intersects(targetHitbox);
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(BuffID.Confused, ConfusionTicks);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			int frameHeight = texture.Height / Frames;
			Rectangle source = new(0, Projectile.frame * frameHeight, texture.Width, frameHeight - 2);
			float fade = Projectile.timeLeft < FadeTicks ? Projectile.timeLeft / (float)FadeTicks : 1f;
			Vector2 at = (Projectile.Center - Main.screenPosition - new Vector2(texture.Width * 0.5f, (frameHeight - 2) * 0.5f)).Floor();
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);     // on the 2 px grid
			Main.EntitySpriteDraw(texture, at, source, Color.White * (Opacity * fade), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			return false;
		}
	}
}
