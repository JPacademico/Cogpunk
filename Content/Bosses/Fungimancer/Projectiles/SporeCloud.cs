using System;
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
	/// cref="FrameTicks"/> ticks (6 of 15 before), see-through (<see cref="Opacity"/>).
	/// Each frame hurts only as far as its thick part reaches (<see cref="SporeCloudData"/>, written by its generator).</para>
	/// <para>0.82.0 (user: "rework/improve the spore mist effect from toadstools and falling mushrooms to better match our current quality"): a gas that moves
	/// every tick (<see cref="SporeArt"/>, <c>SporeMist.fxc</c>): puffs that swim round each other, lit, spores in them. It is thick where it hurts, the
	/// same places at the same moments as before (<see cref="Half"/> goes smoothly through the same numbers); past that only wisps. Without the shader the old
	/// sheet is drawn.</para>
	/// </summary>
	public class SporeCloud : CogpunkProjectile
	{
		public const int Size = 64, Lifetime = 90, ConfusionTicks = 120, ThinTicks = 14, FadeTicks = 24;
		public const int Frames = SporeCloudData.Frames, FrameTicks = Lifetime / Frames;
		public const float Opacity = 0.60f;                                // its thickest part; most of it is thinner

		public int Age => Lifetime - Projectile.timeLeft;

		/// <summary>Half of its thick part, across and up (game px), between the steps it hurts by.</summary>
		public Vector2 Half {
			get {
				float at = MathHelper.Clamp(Age / (float)FrameTicks - 0.5f, 0f, Frames - 2.001f);
				int k = (int)at;
				float t = at - k;
				return new Vector2(MathHelper.Lerp(SporeCloudData.Width[k], SporeCloudData.Width[k + 1], t), MathHelper.Lerp(SporeCloudData.Height[k], SporeCloudData.Height[k + 1], t)) * 0.5f;
			}
		}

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
			Lighting.AddLight(Projectile.Center, 0.38f * glow, 0.13f * glow, 0.42f * glow);
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				SporeArt.Burst(Projectile.Center, 14, 3.4f);                 // flung out as it bursts
			}
			if (Main.rand.NextBool(7)) {
				SporeArt.Spore(Projectile.Center + Main.rand.NextVector2Circular(26f, 24f), Main.rand.NextVector2Circular(0.4f, 0.3f) - Vector2.UnitY * 0.35f, Main.rand.Next(34, 70), Main.rand.NextBool(3) ? SporeArt.Cyan : SporeArt.Pink);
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
			SporeArt.DrawAll(Main.spriteBatch);
			if (SporeArt.MistReady) {
				return false;
			}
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
