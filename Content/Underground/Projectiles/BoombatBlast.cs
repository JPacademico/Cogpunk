using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Underground.NPCs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Underground.NPCs.BoombatRigData;

namespace Cogpunk.Content.Underground.Projectiles
{
	/// <summary>
	/// The Boombat's detonation: a hostile blast of <see cref="Radius"/> px that hurts every player it reaches in its first
	/// <see cref="HurtTicks"/> ticks (a circle, not the square sprite: <see cref="Colliding"/>) and throws them away from
	/// its centre. It never touches a tile: no block breaks. Then <see cref="R.BlastFrames"/> frames of fireball and smoke,
	/// faded in code. Hostile effects in the ember and steam ramps.
	/// </summary>
	[LegacyName("CogbatBlast")]
	public class BoombatBlast : CogpunkProjectile, IBlastProjectile
	{
		public const float Radius = 32f;
		public const int HurtTicks = 3;
		public const int TicksPerFrame = 4;
		public const int LifeTicks = R.BlastFrames * TicksPerFrame;
		public const float VanillaKnockback = 4.5f;     // hostile hits on players push 4.5 whatever the projectile's own (decompiled Projectile.Damage)
		private static readonly string[] GoreNames = { "Boombat_GoreWing", "Boombat_GoreHead", "Boombat_GoreCog" };
		protected virtual float BlastRadius => Radius;
		protected virtual bool ShedGears => true;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = R.BlastFrames;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = (int)(BlastRadius * 2f);
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = LifeTicks;
		}

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				if (!Main.dedServ) {
					Effects();
				}
			}
			int age = LifeTicks - Projectile.timeLeft;
			Projectile.frame = Math.Clamp(age / TicksPerFrame, 0, R.BlastFrames - 1);
			if (!Main.dedServ && age < 10) {
				float fade = 1f - age / 10f;
				Lighting.AddLight(Projectile.Center, 1.0f * fade, 0.45f * fade, 0.12f * fade);
			}
		}

		public override bool CanHitPlayer(Player target) => LifeTicks - Projectile.timeLeft < HurtTicks;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 c = Projectile.Center;
			float nx = MathHelper.Clamp(c.X, targetHitbox.Left, targetHitbox.Right);
			float ny = MathHelper.Clamp(c.Y, targetHitbox.Top, targetHitbox.Bottom);
			return Vector2.DistanceSquared(c, new Vector2(nx, ny)) <= BlastRadius * BlastRadius;
		}

		/// <summary>Thrown away from the centre, harder than a normal hit (vanilla pushes hostile hits at 4.5).</summary>
		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			modifiers.HitDirectionOverride = target.Center.X >= Projectile.Center.X ? 1 : -1;
			modifiers.Knockback *= Boombat.BlastKnockback / VanillaKnockback;
		}

		private void Effects() {
			SoundEngine.PlaySound(SoundID.Item14 with { Volume = 0.75f, Pitch = 0.25f }, Projectile.Center);
			for (int i = 0; i < 12; i++) {
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(12f), 24, 24, i % 3 == 0 ? DustID.Smoke : DustID.Torch, out Dust d,
					0f, 0f, 0, default, i % 3 == 0 ? 1.4f : 1.2f)) {
					float scatter = 5f * MathF.Sqrt(BlastRadius / Radius);
					d.velocity = Main.rand.NextVector2Circular(scatter, scatter);
					d.noGravity = i % 3 != 0;
				}
			}
			if (ShedGears) {
				foreach (string name in GoreNames) {
					if (Mod.TryFind(name, out ModGore gore)) {
						SafeSpawn.TryNewGore(Projectile.GetSource_FromThis(), Projectile.Center - new Vector2(8f),
							Main.rand.NextVector2Circular(4.5f, 4.5f) - Vector2.UnitY * 2.5f, gore.Type, out _);
					}
				}
			}
			if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Vector2.DistanceSquared(Main.LocalPlayer.Center, Projectile.Center) < 600f * 600f) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, Vector2.UnitY, 2f, 8f, 8, 800f, "Cogpunk:BoombatBlast"));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			int frameHeight = texture.Height / R.BlastFrames;
			Rectangle source = new(0, Projectile.frame * frameHeight, texture.Width, frameHeight - 2);
			int age = LifeTicks - Projectile.timeLeft;
			float fade = age < LifeTicks - 8 ? 1f : Math.Max(0f, (LifeTicks - age) / 8f);
			Vector2 at = Projectile.Center - Main.screenPosition;
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
			Main.EntitySpriteDraw(texture, at, source, Color.White * fade, 0f, new Vector2(texture.Width / 2f, (frameHeight - 2) / 2f), BlastRadius / Radius,
				SpriteEffects.None);
			return false;
		}
	}
}
