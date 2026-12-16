using System;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro.Projectiles
{
	/// <summary>
	/// The cut Bezorro leaves along a path he blinks or dashes through (the Z: "instantly blinks to the end of the path dealing
	/// high damage on the whole path area"; the final dash: "goes trhough all player on the fight ... and deals massive damage"):
	/// for <c>ai[1]</c> ticks it hurts any player within <see cref="HalfWidth"/> of the path. The path is the boss's (<c>ai[0]</c>
	/// = his index; synced with him, built tens of ticks before the cut: every client tests its own player against the same
	/// lines). Drawn by the boss (the trail). Allocation-free: the lines are sampled every <see cref="Sample"/> px.
	/// <para>With <c>ai[2]</c> = k (1 or more) it is one stroke of the marked dashes (0.46.0: "dash slashes ... to the marked
	/// points one after the other in straight lines dealing high damage to every player on the path"): only leg k (from point
	/// k - 1 to point k), and everyone his body passes through as he dashes along it (<see cref="SweepHits"/>: his 48 x 114 body
	/// slid along the leg; his drawn telegraph band is that sweep). Like every hit of his it ignores half the defense (<see
	/// cref="Bezorro.Pierce"/>).</para>
	/// </summary>
	public class BezorroCut : CogpunkProjectile
	{
		public const float HalfWidth = Bezorro.ZHalfWidth;
		public const float Sample = 8f;
		public const int MaxTicks = 60;

		public override string Texture => "Cogpunk/Content/Bosses/Bezorro/BezorroGleam";

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.timeLeft = MaxTicks;
			Projectile.aiStyle = -1;
			Projectile.hide = true;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		private Bezorro Owner {
			get {
				int i = (int)Projectile.ai[0];
				if (i < 0 || i >= Main.maxNPCs) {
					return null;
				}
				NPC n = Main.npc[i];
				return n.active && n.ModNPC is Bezorro b ? b : null;
			}
		}

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				Projectile.timeLeft = Math.Clamp((int)Projectile.ai[1], 1, MaxTicks);
			}
			if (Owner == null) {
				Projectile.Kill();
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Bezorro boss = Owner;
			if (boss == null || boss.PathCount < 2) {
				return false;
			}
			int leg = (int)Projectile.ai[2];
			if (leg > 0) {
				if (leg >= boss.PathCount) {
					return false;                                     // that leg isn't on this side's path (yet): nothing to cut
				}
				return SweepHits(boss.PathPoint(leg - 1), boss.PathPoint(leg), targetHitbox, boss.BodyHalf);
			}
			Vector2 min = targetHitbox.TopLeft(), max = targetHitbox.BottomRight();
			for (int k = 1; k < boss.PathCount; k++) {
				Vector2 a = boss.PathPoint(k - 1), b = boss.PathPoint(k);
				float len = Vector2.Distance(a, b);
				int steps = Math.Clamp((int)(len / Sample), 1, 400);
				for (int s = 0; s <= steps; s++) {
					Vector2 p = Vector2.Lerp(a, b, s / (float)steps);
					Vector2 c = Vector2.Clamp(p, min, max);
					if (Vector2.DistanceSquared(p, c) <= HalfWidth * HalfWidth) {
						return true;
					}
				}
			}
			return false;
		}

		/// <summary>Does a body of half-size <paramref name="half"/> whose middle slides from <paramref name="a"/> to <paramref
		/// name="b"/> touch <paramref name="box"/>? The segment against the box grown by that half-size (the slab test: exact, O(1),
		/// no allocation).</summary>
		public static bool SweepHits(Vector2 a, Vector2 b, Rectangle box, Vector2 half) {
			float x0 = box.Left - half.X, x1 = box.Right + half.X, y0 = box.Top - half.Y, y1 = box.Bottom + half.Y;
			float t0 = 0f, t1 = 1f;
			return Slab(a.X, b.X - a.X, x0, x1, ref t0, ref t1) && Slab(a.Y, b.Y - a.Y, y0, y1, ref t0, ref t1);
		}

		private static bool Slab(float p, float d, float lo, float hi, ref float t0, ref float t1) {
			if (Math.Abs(d) < 1e-6f) {
				return p >= lo && p <= hi;
			}
			float ta = (lo - p) / d, tb = (hi - p) / d;
			if (ta > tb) {
				(ta, tb) = (tb, ta);
			}
			t0 = Math.Max(t0, ta);
			t1 = Math.Min(t1, tb);
			return t0 <= t1;
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			Bezorro.Pierce(ref modifiers);
		}

		public override bool PreDraw(ref Color lightColor) => false;
	}
}
