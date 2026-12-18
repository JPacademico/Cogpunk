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

namespace Cogpunk.Content.Bosses.Horacio.Projectiles
{
	/// <summary>
	/// One of Horacio's rusted cogs (0.58.0): six blast from the grille in his belly at once (user: "a shotgun burst of 6 rusted
	/// cogs") and his punch flurry throws one with every punch (user: "shooting rusted cog on every punch (10)"). A small copper
	/// cog with his soul fire smouldering in its hub, spun by its frames (8 across 45 degrees: its 8 teeth repeat), flying
	/// straight for <see cref="StraightTicks"/> and then dipping under <see cref="Gravity"/>. It ricochets off its first tile
	/// collision and breaks on the next. A rusted
	/// cog: its hit gives Tetanus (<see cref="Core.Systems.CogpunkSets.RustedCog"/>, 0.17.0). Boss cooldown slot (D3).
	/// </summary>
	public class HoracioRustedCog : CogpunkProjectile
	{
		public const int Frames = 8, Cell = 24, Stride = 26, FrameTicks = 2;
		public const int Lifetime = 240, StraightTicks = 14;
		public const float Gravity = 0.16f, MaxFall = 12f;
		public const int MaxBounces = 1;
		public const float BounceKeep = 0.75f, MinFloorBounce = 2.5f;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			Core.Systems.CogpunkSets.RustedCog[Type] = true;            // its hit gives Tetanus
		}

		public override void SetDefaults() {
			Projectile.width = 18;                                       // the cog without its teeth's tips
			Projectile.height = 18;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			if (Lifetime - Projectile.timeLeft > StraightTicks && Projectile.velocity.Y < MaxFall) {
				Projectile.velocity.Y += Gravity;
			}
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				int step = Projectile.velocity.X >= 0f ? 1 : Frames - 1;   // spins the way it flies
				Projectile.frame = (Projectile.frame + step) % Frames;
			}
			if (!Main.dedServ && Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.CursedTorch, out Dust d, 0f, 0f, 0, default, 0.8f)) {
				d.noGravity = true;
				d.velocity = -Projectile.velocity * 0.1f;
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.3f, Volume = 0.5f, MaxInstances = 6 }, Projectile.Center);
			for (int i = 0; i < 6 && CogpunkClientConfig.RollEffect(); i++) {
				SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, i % 2 == 0 ? DustID.Copper : DustID.CursedTorch, out _,
					-Projectile.velocity.X * 0.2f, -1.5f);
			}
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (Projectile.ai[0] >= MaxBounces) {
				return true;
			}
			Projectile.ai[0]++;
			if (Projectile.velocity.X != oldVelocity.X) {
				Projectile.velocity.X = -oldVelocity.X * BounceKeep;
			}
			if (Projectile.velocity.Y != oldVelocity.Y) {
				Projectile.velocity.Y = oldVelocity.Y > 0f
					? -Math.Max(MinFloorBounce, oldVelocity.Y * BounceKeep)
					: -oldVelocity.Y * BounceKeep;
			}
			if (Main.netMode == NetmodeID.Server) {
				Projectile.netUpdate = true;
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item10 with { Pitch = -0.15f, Volume = 0.5f, MaxInstances = 4 }, Projectile.Center);
			}
			return false;
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Projectile.frame * Stride, Cell, Cell);
			if (source.Bottom > texture.Height) {
				return false;
			}
			Vector2 at = (Projectile.Center - Main.screenPosition - new Vector2(Cell * 0.5f)).Floor();
			Color color = Color.Lerp(lightColor, Color.White, 0.55f);         // half self-lit: a night fight must still show them
			Main.EntitySpriteDraw(texture, at, source, color * Projectile.Opacity, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			return false;
		}
	}
}
