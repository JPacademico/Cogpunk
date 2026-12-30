using System;
using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// A cog that bounces off enemies as it does off walls (0.85.0, user: "now cog launcher should not pierce enemies but bounce on the like walls, any added pierce effect should turn into extra
	/// bounces for it"; the Cog-launcher's and the Runecog Launcher's). Each enemy it strikes and each wall is one bounce of <see cref="Bounces"/>; the contact after the last one breaks it.
	/// <para>To whoever adds pierce to shots it is a shot that hits one enemy (<c>penetrate</c> 1); on its first tick whatever they added is taken as bounces (<see cref="Extra"/>, <c>ai[1]</c>, set by
	/// the owner and synced) and vanilla's own count is switched off. The Cog Ways' extra bounce comes on top.</para>
	/// <para>D2: its hits are the owner's, so the owner turns it at an enemy and sends the new way; off a wall every side turns it alike. Only the owner breaks it.</para>
	/// </summary>
	public abstract class BouncingCog : CogpunkProjectile
	{
		private bool set;
		private uint struckAt;

		/// <summary>Bounces so far.</summary>
		protected ref float Bounced => ref Projectile.ai[0];
		/// <summary>Bounces somebody's pierce became.</summary>
		protected ref float Extra => ref Projectile.ai[1];

		/// <summary>Its own bounces, off walls and enemies together.</summary>
		protected abstract int Bounces { get; }
		protected int AllBounces => Bounces + (int)Extra + CogWaysProjectile.ExtraBounces(Projectile);

		/// <summary>Every side: it has just turned off a wall (<paramref name="struck"/> null) or, on the owner's side alone, off an enemy. <c>velocity</c> is its new way.</summary>
		protected virtual void OnBounce(NPC struck) { }

		public override void SetStaticDefaults() {
			CogpunkSets.RustedCog[Type] = true;                             // its hit gives Tetanus
		}

		public override void SetDefaults() {
			Projectile.friendly = true;
			Projectile.DamageType = ModContent.GetInstance<MechanistDamage>();
			Projectile.penetrate = 1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.aiStyle = -1;
		}

		/// <summary>One enemy at a time: whoever stands behind the one it has just struck isn't reached.</summary>
		public sealed override bool? CanHitNPC(NPC target) => struckAt == Main.GameUpdateCount && struckAt != 0 ? false : null;

		public sealed override void AI() {
			if (!set) {
				set = true;
				if (Projectile.penetrate > 1 && Projectile.owner == Main.myPlayer) {
					Extra += Math.Min(50, Projectile.penetrate - 1);
					Projectile.netUpdate = true;
				}
				Projectile.penetrate = Projectile.maxPenetrate = -1;
			}
			MathSafety.Sanitize(ref Projectile.velocity);
			Fly();
		}

		protected abstract void Fly();

		public sealed override bool OnTileCollide(Vector2 oldVelocity) {
			bool mine = Projectile.owner == Main.myPlayer;
			if (Bounced >= AllBounces) {
				if (mine) {
					return true;                                              // the owner's word: it breaks
				}
				Projectile.velocity = Vector2.Zero;                          // and the others wait for it
				return false;
			}
			Bounced++;
			Vector2 v = oldVelocity;
			if (Projectile.velocity.X != oldVelocity.X) {
				v.X = -oldVelocity.X;
			}
			if (Projectile.velocity.Y != oldVelocity.Y) {
				v.Y = -oldVelocity.Y;
			}
			Projectile.velocity = v;
			OnBounce(null);
			if (mine) {
				Projectile.netUpdate = true;
			}
			return false;
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Projectile.owner != Main.myPlayer) {
				return;
			}
			struckAt = Main.GameUpdateCount;
			if (Bounced >= AllBounces) {
				Projectile.Kill();
				return;
			}
			Bounced++;
			Projectile.velocity = Off(Projectile.Hitbox, target.Hitbox, Projectile.velocity);
			OnBounce(target);
			Projectile.netUpdate = true;
		}

		/// <summary>Its way off a box it has run into, as off a wall: turned round across the side it came in by, the one it crossed last.</summary>
		public static Vector2 Off(Rectangle cog, Rectangle box, Vector2 v) {
			float inX = v.X > 0f ? cog.Right - box.Left : box.Right - cog.Left, inY = v.Y > 0f ? cog.Bottom - box.Top : box.Bottom - cog.Top;
			float sinceX = MathF.Abs(v.X) > 0.01f ? inX / MathF.Abs(v.X) : float.MaxValue, sinceY = MathF.Abs(v.Y) > 0.01f ? inY / MathF.Abs(v.Y) : float.MaxValue;
			if (sinceX <= sinceY) {
				v.X = -v.X;
			}
			else {
				v.Y = -v.Y;
			}
			return v;
		}
	}
}
