using System;
using Cogpunk.Content.Underground.Projectiles;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist
{
	/// <summary>An explosion itself (a blast projectile): a weapon skill never cuts it, since cutting it would erase the damage
	/// it is dealing (<see cref="SkillCut"/>).</summary>
	public interface IBlastProjectile
	{
	}

	/// <summary>
	/// A Cogpunk enemy projectile that explodes and has its own way to blow up when a weapon skill cuts it (<see
	/// cref="SkillCut"/>): the server (or singleplayer) calls <see cref="DetonateWhenCut"/> instead of a plain kill.
	/// </summary>
	public interface ICutDetonation
	{
		/// <summary>Whether a blade may cut it now (false while it is already exploding: it is a blast then).</summary>
		bool CanBeCut { get; }

		/// <summary>The box a blade must cross to cut it: its drawn body (its hitbox may be elsewhere, such as a blast zone).</summary>
		Rectangle CutBox { get; }

		/// <summary>Server or singleplayer: cut down by <paramref name="cutter"/>'s skill (null: by nobody near it); blow up now, where it is (its blast and
		/// whatever it releases, a blast that reaches the cutter: <see cref="SkillCut.SpawnBlast"/>), and die.</summary>
		void DetonateWhenCut(Player cutter);
	}

	/// <summary>
	/// Weapon skills that destroy enemy projectiles (the Bandit's Dream's and the Hellsparkler's slashes, <see
	/// cref="GunbladeSlash"/>) cut them here.
	/// <para>The rule (user, 2026-12-08: "if a projectile is explosive than destroying with any weapon skill still explodes it
	/// and deals damage (so the skill isnt too strong)"): a cut explosive blows up where it was cut, with its full damage.
	/// Vanilla's hostile explosives whose death already deals the blast (decompiled 1.4.4 <c>Projectile.Kill</c>, <see
	/// cref="KillDealsBlast"/>) just die; Cogpunk's own (<see cref="ICutDetonation"/>) detonate their own way; any other
	/// explosive (<c>ProjAIStyleID.Explosive</c> or <c>ProjectileID.Sets.Explosive</c>, both checked as tModLoader asks: the
	/// Skeleton Commando's rocket blows up in its AI, its death only shows it) leaves a <see cref="SkillCutBlast"/> of its own
	/// damage. An explosion itself (<see cref="IBlastProjectile"/>, vanilla's Inferno blast) can't be cut.</para>
	/// <para>The cutter is always caught: a blade cuts as far as its reach (78-80 px), beyond the edge of a 64 px blast, so a
	/// cut at the tip would defuse the explosive safely. A blast a cut makes grows to the cutter's distance when it is short of
	/// it; where vanilla's own death blast hurts everyone else, a blast that hurts only the cutter goes with it (one hit: a
	/// player's immunity after the first). Cutting an explosive is never safer than dodging it.</para>
	/// <para>Co-op: a slash cuts on the server (authoritative) and on its owner's client (so a cut shows at once). The owner's
	/// client kills only plain projectiles and leaves an explosive to the server, whose kill and blast reach every client:
	/// vanilla runs a projectile's death (and so a bomb's <c>Damage()</c>) on each client from the kill message, and a hostile
	/// blast hurts each client's own player (decompiled <c>Projectile.Damage</c>).</para>
	/// </summary>
	public static class SkillCut
	{
		/// <summary>Decompiled 1.4.4 <c>Projectile.Kill</c>: hostile projectiles whose death deals their blast (a grown box and
		/// <c>Damage()</c>, or a blast their owner spawns): the Clown's Happy Bomb, Skeletron Prime's bomb, the pirates'
		/// cannonball, the Diabolist's Inferno bolt, the Martian Saucer's missile, the Lunatic Cultist's fireballs and the
		/// Etherian Goblin Bomber's bomb.</summary>
		public static bool KillDealsBlast(int type) => type is ProjectileID.HappyBomb or ProjectileID.BombSkeletronPrime
			or ProjectileID.CannonballHostile or ProjectileID.InfernoHostileBolt or ProjectileID.SaucerMissile
			or ProjectileID.CultistBossFireBall or ProjectileID.CultistBossFireBallClone or ProjectileID.DD2GoblinBomb;

		/// <summary>An explosion in progress: never cut.</summary>
		public static bool IsBlast(Projectile p) => p.ModProjectile is IBlastProjectile || p.type == ProjectileID.InfernoHostileBlast;

		public static bool IsExplosive(Projectile p) {
			if (p.ModProjectile is ICutDetonation || KillDealsBlast(p.type) || p.aiStyle == ProjAIStyleID.Explosive) {
				return true;
			}
			bool[] set = ProjectileID.Sets.Explosive;
			return p.type >= ProjectileID.None && p.type < set.Length && set[p.type];
		}

		/// <summary>An enemy projectile a skill may cut: active, hostile, harmful, not an explosion.</summary>
		public static bool CanCut(Projectile p) {
			if (!p.active || !p.hostile || p.friendly || p.damage <= 0 || IsBlast(p)) {
				return false;
			}
			return p.ModProjectile is not ICutDetonation d || d.CanBeCut;
		}

		/// <summary>The box a blade must cross to cut it.</summary>
		public static Rectangle CutBox(Projectile p) => p.ModProjectile is ICutDetonation d ? d.CutBox : p.Hitbox;

		/// <summary>Cuts <paramref name="p"/> (it passed <see cref="CanCut"/>) for <paramref name="cutter"/> (null: nobody's hand is at it, the Orbullom's black hole) by the rule above;
		/// true when it went (the cut's sound), false on a multiplayer client for an explosive (the server cuts it).</summary>
		public static bool Cut(Projectile p, Player cutter) {
			bool explosive = IsExplosive(p);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				if (explosive) {
					return false;
				}
				p.Kill();
				return true;
			}
			if (p.ModProjectile is ICutDetonation d) {
				d.DetonateWhenCut(cutter);
				if (p.active) {
					p.Kill();
				}
				return true;
			}
			if (explosive) {
				SpawnBlast(p, p.Center, p.damage, SkillCutBlast.DefaultRadius, cutter, onlyCutter: KillDealsBlast(p.type));
			}
			p.Kill();
			return true;
		}

		/// <summary>Server or singleplayer: a hostile blast at <paramref name="at"/> of <paramref name="damage"/> (a hostile
		/// projectile's own number: vanilla doubles every hostile hit, so the blast hits as hard as the explosive would have)
		/// and <paramref name="radius"/> px, coming from <paramref name="from"/>; grown to reach <paramref name="cutter"/> (the
		/// player whose skill cut it) when it is short of them, and hurting only them with <paramref name="onlyCutter"/>.</summary>
		public static void SpawnBlast(Projectile from, Vector2 at, int damage, float radius, Player cutter, bool onlyCutter = false) {
			if (Main.netMode == NetmodeID.MultiplayerClient || damage <= 0 || !MathSafety.IsFinite(at)) {
				return;
			}
			bool hasCutter = cutter != null && cutter.whoAmI >= 0 && cutter.whoAmI < Main.maxPlayers && cutter.active && !cutter.dead;
			if (onlyCutter && !hasCutter) {
				return;
			}
			if (hasCutter) {
				radius = Math.Max(radius, Vector2.Distance(cutter.Center, at) + CutterMargin);
			}
			SafeSpawn.TryNewProjectile(from.GetSource_FromThis(), at, Vector2.Zero, ModContent.ProjectileType<SkillCutBlast>(), damage, 0f,
				out _, ai1: Math.Clamp(radius, 8f, SkillCutBlast.MaxRadius), ai2: onlyCutter ? cutter.whoAmI + 1 : 0f);
		}

		/// <summary>Past the cutter's centre, so the blast's circle takes in their body.</summary>
		public const float CutterMargin = 4f;
	}

	/// <summary>
	/// The blast a cut explosive leaves (<see cref="SkillCut"/>): the Boombat's fireball (its sprite, bang and push, <see
	/// cref="BoombatBlast"/>) at <c>ai[1]</c> px of radius (<see cref="DefaultRadius"/>: vanilla's 128 x 128 px rocket and bomb
	/// blast, decompiled <c>AI_016</c>; more to reach the cutter), with the cut projectile's damage; <c>ai[2]</c>, when set, is
	/// the one player it may hurt (+1: the cutter, beside vanilla's own death blast). Hostile; it never touches a tile.
	/// </summary>
	public sealed class SkillCutBlast : BoombatBlast
	{
		public const float DefaultRadius = 64f, MaxRadius = 160f;

		public override string Texture => "Cogpunk/Content/Underground/Projectiles/BoombatBlast";

		protected override float BlastRadius => Projectile.ai[1] > 0f ? Math.Min(Projectile.ai[1], MaxRadius) : DefaultRadius;

		protected override bool ShedGears => false;

		/// <summary>The only player it hurts (<c>ai[2]</c> - 1), or -1 for everyone.</summary>
		private int Only => (int)Projectile.ai[2] - 1;

		public override bool CanHitPlayer(Player target) => base.CanHitPlayer(target) && (Only < 0 || target.whoAmI == Only);
	}
}
