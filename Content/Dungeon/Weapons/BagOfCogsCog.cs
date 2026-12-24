using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Dungeon.Weapons
{
	/// <summary>
	/// A rusted cog out of the <see cref="BagOfCogs"/>. <c>ai[1]</c> its size (0-4: half, three quarters, whole, one and a
	/// quarter, one and a half of the middle cog; rolled by the owner), <c>ai[0]</c> its bounces. Its hitbox fits its size
	/// on its first update (every side, from the synced size). It falls under <see cref="Gravity"/>, bounces off <see
	/// cref="MaxBounces"/> walls or floors losing a little speed (the next breaks it), breaks on the first enemy and gives it
	/// Tetanus (a rusted cog: <see cref="Core.Systems.CogpunkSets.RustedCog"/>). Drawn from its size's cell of
	/// <c>BagOfCogsCog.png</c> (five cogs drawn at their own sizes, never scaled) turning as it flies, as the Scrap armor's cog.
	/// </summary>
	public class BagOfCogsCog : CogpunkProjectile
	{
		public const int Sizes = 5, Cell = 36, Stride = 38, MaxBounces = 3, Lifetime = 180;
		public const float Gravity = 0.3f, MaxFallSpeed = 16f, BounceDamping = 0.8f, SpinSpeed = 0.3f;
		private static readonly int[] Diameter = { 12, 18, 24, 30, 36 };     // game px, the sprite's cogs (6..18 art px)
		private static readonly float[] Pivot = { 18f, 17f, 18f, 17f, 18f };  // game px: each cog's centre in its cell (the odd ones, 9 and 15 art px, sit half an art px up-left of the cell's)

		/// <summary>The size's scale from the middle cog: 0.5, 0.75, 1, 1.25, 1.5.</summary>
		public static float ScaleOf(int size) => 0.5f + 0.25f * Math.Clamp(size, 0, Sizes - 1);

		/// <summary>"Smaller cogs deal less damage ... big cogs deal more": the damage scales with the size (the middle one's is the
		/// weapon's).</summary>
		public static float DamageFor(int size) => ScaleOf(size);

		/// <summary>"... but are quicker ... slower": 1.25x the throw for the smallest, 0.75x for the biggest.</summary>
		public static float SpeedFor(int size) => 1.25f - 0.5f * (ScaleOf(size) - 0.5f);

		private int SizeIndex => Math.Clamp((int)Projectile.ai[1], 0, Sizes - 1);
		private ref float Bounces => ref Projectile.ai[0];

		public override void SetStaticDefaults() {
			Core.Systems.CogpunkSets.RustedCog[Type] = true;                  // its hit gives Tetanus
		}

		public override void SetDefaults() {
			Projectile.width = 20;
			Projectile.height = 20;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = ModContent.GetInstance<MechanistDamage>();
			Projectile.penetrate = 1;
			Projectile.tileCollide = true;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				int box = Math.Max(10, (int)(Diameter[SizeIndex] * 0.8f));      // its hitbox to its size, the centre kept
				Projectile.Resize(box, box);
			}
			Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Gravity, MaxFallSpeed);
			MathSafety.Sanitize(ref Projectile.velocity);
			Projectile.rotation += SpinSpeed / ScaleOf(SizeIndex) * (Projectile.velocity.X >= 0f ? 1f : -1f);
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (Bounces >= MaxBounces + CogWaysProjectile.ExtraBounces(Projectile)) {
				return true;
			}
			Bounces++;
			if (Projectile.velocity.X != oldVelocity.X) {
				Projectile.velocity.X = -oldVelocity.X * BounceDamping;
			}
			if (Projectile.velocity.Y != oldVelocity.Y) {
				Projectile.velocity.Y = -oldVelocity.Y * BounceDamping;
			}
			if (Projectile.owner == Main.myPlayer) {
				Projectile.netUpdate = true;
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Tink with { Volume = 0.45f, Pitch = 0.4f - 0.2f * SizeIndex, MaxInstances = 6 }, Projectile.Center);
				Flakes(2);
			}
			return false;
		}

		public override void OnKill(int timeLeft) {
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Tink with { Pitch = 0.2f - 0.15f * SizeIndex, MaxInstances = 6 }, Projectile.Center);
				Flakes(4 + SizeIndex);
			}
		}

		private void Flakes(int count) {
			for (int i = 0; i < count; i++) {
				if (Core.Configs.CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height,
					DustID.Copper, out Dust d)) {
					d.velocity *= 1.4f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			Rectangle src = new(SizeIndex * Stride, 0, Cell, Cell);
			Vector2 origin = new(Pivot[SizeIndex]);                          // turned about the cog's own centre: no wobble
			if (src.Right > tex.Width) {
				src = new Rectangle(0, 0, Math.Min(tex.Width, Cell), Math.Min(tex.Height, Cell));     // a missing sheet: the fallback
				origin = src.Size() * 0.5f;
			}
			Main.EntitySpriteDraw(tex, Projectile.Center - Main.screenPosition, src, Projectile.GetAlpha(lightColor), Projectile.rotation,
				origin, 1f, SpriteEffects.None);
			return false;
		}
	}
}
