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

		public override bool PreDraw(ref Color lightColor) => false;
	}
}
