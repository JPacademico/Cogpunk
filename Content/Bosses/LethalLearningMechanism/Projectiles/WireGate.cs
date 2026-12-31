using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles
{
	/// <summary>
	/// A gate of live wire: a fence of two cables from far above and one from far below, lightning between them, <see cref="Gap"/> px open between their claws, coming across the screen while the players' screens
	/// are upside down: up is where their eyes say down is. <c>ai[0]</c>: how far the opening's middle is under its own (px). Two rows of lights run ahead of it from the opening's edges, so it can be found in
	/// time.
	/// <para>0.88.0 (user: "The gate electrical parts should not drag players it should pass through dealing High damage. improve electrical grid effects (so it looks cooler)"): it strikes a player once, without
	/// any push, and is through them (<see cref="struck"/>, on each client for its own player). It is electric: it shocks.</para>
	/// </summary>
	public sealed class WireGate : CogpunkProjectile, IMindShot, IBlastProjectile
	{
		public const float Gap = 190f, Tall = 1250f, Half = 20f, Apart = 19f, Rung = 92f, Runway = 250f;
		public const int Life = 176;
		private static readonly Color Volt = new(52, 104, 250), Pale = new(172, 206, 255);

		private bool struck;                                                   // a client's own player has had it

		private int Age => Life - Projectile.timeLeft;
		public float Middle => Projectile.Center.Y + Projectile.ai[0];

		public override void SetStaticDefaults() {
			CogpunkSets.ElectricShot[Type] = true;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 1400;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 18;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			if (Main.dedServ) {
				return;
			}
			int age = Age;
			float x = Projectile.Center.X, middle = Middle;
			if (age == 2) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.4f, Volume = 0.8f, MaxInstances = 3 }, new Vector2(x, middle));
			}
			if (age % 14 == 5) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.1f, Volume = 0.35f, MaxInstances = 4 }, new Vector2(x, middle));
			}
			for (int k = -3; k <= 3; k++) {
				Lighting.AddLight(new Vector2(x, middle + Math.Sign(k) * Gap * 0.5f + k * 130f), 0.16f, 0.34f, 0.95f);
			}
			for (int side = -1; side <= 1; side += 2) {
				if (Main.rand.NextBool(2)) {
					MindSparks.Burst(new Vector2(x + Main.rand.NextFloat(-Half, Half), middle + side * (Gap * 0.5f + Main.rand.NextFloat(4f, 60f))), 1, 2.4f, Volt, new Vector2(Projectile.velocity.X * 0.4f, 0f));
				}
			}
		}

		public override bool CanHitPlayer(Player target) => !struck;

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) => modifiers.Knockback *= 0f;

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			struck = true;
			MindSparks.Burst(target.Center, 26, 6f, Volt, new Vector2(Projectile.velocity.X * 0.4f, 0f));
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			float x = Projectile.Center.X, y = Projectile.Center.Y;
			if (targetHitbox.Right < x - Half || targetHitbox.Left > x + Half || targetHitbox.Bottom < y - Tall || targetHitbox.Top > y + Tall) {
				return false;
			}
			return targetHitbox.Top < Middle - Gap * 0.5f || targetHitbox.Bottom > Middle + Gap * 0.5f;
		}

		public void Foresee(ref WayOut room, int from, int to) {
			Vector2 a = Projectile.Center + Projectile.velocity * from, b = Projectile.Center + Projectile.velocity * to;
			for (int half = -1; half <= 1; half += 2) {
				Vector2 off = new(0f, Projectile.ai[0] + half * (Gap * 0.5f + Tall * 0.5f));
				room.Cover(a + off, b + off, Half, Tall * 0.5f);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (MindArt.Ready) {
				Draw(Main.spriteBatch, Main.screenPosition, Age, Main.screenHeight);
			}
			return false;
		}

		public void Draw(Microsoft.Xna.Framework.Graphics.SpriteBatch sb, Vector2 screen, int age, float viewHeight) {
			float there = MathHelper.Clamp(Math.Min(age / 10f, (Life - age) / 14f), 0f, 1f), x = MindArt.Snap(Projectile.Center.X - screen.X), middle = MindArt.Snap(Middle - screen.Y);
			if (!(Math.Abs(middle) < 9000f) || x < -500f || x > Main.screenWidth + 500f) {
				return;                                                      // nowhere near the screen (or no number at all)
			}
			// the light of it, first
			for (int half = -1; half <= 1; half += 2) {
				float edge = middle + half * Gap * 0.5f, end = MathHelper.Clamp(Projectile.Center.Y + half * Tall - screen.Y, -60f, viewHeight + 60f);
				for (float y = edge + half * 40f; half < 0 ? y > end - 40f : y < end + 40f; y += half * 76f) {
					MindArt.Halo(sb, new Vector2(x, y), 210f, Volt, 0.34f * there);
				}
				DrawRunway(sb, x, edge, age, there);
			}
			Rectangle cell = new(R.CableTurns / 2 * R.CablePitch, 0, R.CableCell, R.CableCell);
			for (int half = -1; half <= 1; half += 2) {
				float claw = middle + half * (Gap * 0.5f + 26f), end = MathHelper.Clamp(Projectile.Center.Y + half * Tall - screen.Y, -40f, viewHeight + 40f);
				for (int side = -1; side <= 1; side += 2) {
					int n = 0;
					for (float y = claw + half * 10f; half < 0 ? y > end : y < end; y += half * R.CableStep) {
						cell.Y = (half > 0 ? n % R.CablePhases : (R.CablePhases - n % R.CablePhases) % R.CablePhases) * R.CablePitch;
						float off = side * Apart * Math.Min(1f, n / 6f);                    // both come out of the one claw
						n++;
						if (y > -30f && y < viewHeight + 30f) {
							sb.Draw(MindArt.Cable, new Vector2(MindArt.Snap(x + off), y) - new Vector2(R.CableCell * 0.5f), cell, Color.White * there);
						}
					}
				}
				int aim = half < 0 ? R.ClawAims / 4 : R.ClawAims * 3 / 4;                              // each looks into the opening
				int index = aim + (age / 7 % 2) * R.ClawAims;
				sb.Draw(MindArt.Claw, new Vector2(x, claw) - new Vector2(R.ClawCell * 0.5f), new Rectangle(index % R.ClawColumns * R.ClawPitch, index / R.ClawColumns * R.ClawPitch, R.ClawCell, R.ClawCell), Color.White * there);
			}
			if (LightningFx.Open(sb)) {
				try {
					for (int half = -1; half <= 1; half += 2) {
						float edge = middle + half * (Gap * 0.5f + 8f), end = MathHelper.Clamp(Projectile.Center.Y + half * Tall - screen.Y, -60f, viewHeight + 60f);
						ArcLook look = ArcLook.Of(Volt, 1.15f * there, Projectile.whoAmI * 3 + half + 2);
						(look.Sway, look.Strands, look.Glow, look.Wide, look.Forks) = (17f, 3, 20f, 1.7f, 0.9f);
						LightningFx.Arc(sb, new Vector2(x, edge), new Vector2(x, end), look);                       // up and down between the cables
						int rung = 0;
						for (float y = edge + half * 46f; half < 0 ? y > end : y < end; y += half * Rung, rung++) {
							if (y < -40f || y > viewHeight + 40f) {
								continue;
							}
							ArcLook step = ArcLook.Of(Pale, 0.95f * there, Projectile.whoAmI * 5 + rung * 11 + half);
							(step.Sway, step.Strands, step.Glow, step.Forks) = (7f, 1, 9f, 0f);
							float lean = (rung + age / 9) % 2 == 0 ? 22f : -22f;                              // from cable to cable, leaning one way, then the other
							LightningFx.Arc(sb, new Vector2(x - Apart, y - lean), new Vector2(x + Apart, y + lean), step);
						}
					}
				}
				finally {
					LightningFx.Shut(sb);
				}
				return;
			}
			for (int half = -1; half <= 1; half += 2) {                                  // no shader: the old current
				float claw = middle + half * (Gap * 0.5f + 26f), end = MathHelper.Clamp(Projectile.Center.Y + half * Tall - screen.Y, -40f, viewHeight + 40f);
				int n = age / 3;
				for (float y = claw + half * 14f; half < 0 ? y > end : y < end; y += half * R.CurrentHeight) {
					if (y > -40f && y < viewHeight + 40f) {
						sb.Draw(MindArt.Current, new Vector2(x - R.CurrentWidth * 0.5f, y - (half < 0 ? R.CurrentHeight : 0f)), new Rectangle((n++ & 3) * R.CurrentPitch, 0, R.CurrentWidth, R.CurrentHeight),
							new Color(255, 255, 255, 0) * there);
					}
				}
			}
		}

		/// <summary>Lights along an edge of the opening, running ahead of the gate towards whoever has to get through it.</summary>
		private void DrawRunway(Microsoft.Xna.Framework.Graphics.SpriteBatch sb, float x, float edge, int age, float there) {
			float way = Projectile.velocity.X < 0f ? -1f : 1f;
			const int lights = 9;
			for (int k = 0; k < lights; k++) {
				float u = (k + age / 5f % 1f) / lights;
				Vector2 at = MindArt.Snap(new Vector2(x + way * (30f + u * Runway), edge));
				float strength = (1f - u) * there * 0.9f;
				MindArt.Fill(sb, at.X - 6f, at.Y - 2f, 12f, 4f, MindArt.Added(Color.Lerp(Pale, Color.White, 0.4f), strength));
				MindArt.Halo(sb, at, 34f, Volt, strength * 0.6f);
			}
			MindArt.Fill(sb, x - 26f, edge - 2f, 52f, 4f, MindArt.Added(Color.White, 0.9f * there));
		}
	}
}
