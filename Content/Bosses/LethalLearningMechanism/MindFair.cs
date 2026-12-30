using System;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>One thing he means to add to what is in the air: a box of twice <see cref="Wide"/> by twice <see cref="Tall"/> px along the line from <see cref="A"/> to <see cref="B"/>, going on by <see
	/// cref="Speed"/> a tick, there from <see cref="From"/> until <see cref="To"/> (ticks from now).</summary>
	internal struct MindStrike
	{
		public Vector2 A, B, Speed;
		public float Wide, Tall;
		public int From, To;

		/// <summary>A beam, or a claw's way there and back.</summary>
		public static MindStrike Line(Vector2 from, Vector2 heading, float far, float half, int start, int ticks) => new() { A = from, B = from + heading * far, Wide = half, Tall = half, From = start, To = start + ticks };

		/// <summary>Something that flies.</summary>
		public static MindStrike Flying(Vector2 at, Vector2 speed, float wide, float tall, int start, int ticks) => new() { A = at, B = at, Speed = speed, Wide = wide, Tall = tall, From = start, To = start + ticks };
	}

	/// <summary>
	/// Hard, but never impossible (0.89.0, user: "make modifications and security measures so when there is the duplicate their attacks dont overlap and turn into a impossible to dodge set up, it should be harder to
	/// dodge when they both are attacking but not impossible"). Three rules, all of them the server's:
	/// <list type="bullet">
	/// <item><b>Two of them give more warning</b> than one (<see cref="LethalLearningMechanism.ease"/>): what either begins while both are at work is announced earlier and comes slower: more time between two lines of
	/// words, before the tentacles strike, between the look and a short shot, before he comes out of the dark; beams that turn more slowly; a little rest in between.</item>
	/// <item><b>One of the two fills the screen at a time</b> (<see cref="LethalLearningMechanism.Fills"/>: the words, the net, the beam that follows or goes round), and they take turns at it; the other one aims at
	/// somebody (its tentacles, its short shots). .Choices.cs.</item>
	/// <item><b>Whatever is aimed asks first</b> (<see cref="Allows"/>): a throw of the tentacles, a short shot, a probe's, his duplicate's coming in the dark. Everything that is in the air or announced says where
	/// it will hurt over the next second or so (<see cref="IMindShot.Foresee"/>, <see cref="LethalLearningMechanism.Foresee"/>), and <see cref="WayOut"/> looks whether everybody near it could still get away: somebody
	/// slow, a moment late, who keeps a little clear of everything. If not, it waits; if that doesn't help, it isn't thrown at all.</item>
	/// </list>
	/// <para>The test bed measures it with players who know nothing of this (tools/server-test, <c>--only fair</c>).</para>
	/// </summary>
	internal static class MindFair
	{
		/// <summary>Ticks to a step of a tile: 4 px a tick, well under what boots and wings do; in the dark, where he is all there is to look at, 5.3, as boots do.</summary>
		public const int Slow = 4, Boots = 3;
		public const float Margin = 6f;
		/// <summary>Cells that must be left at any moment: fewer is a place nobody finds.</summary>
		public const int Enough = 5;
		/// <summary>How far ahead anybody looks, ticks.</summary>
		private const int Farthest = 128, After = 12;

		// the server's own, only while a question is asked
		private static readonly IMindShot[] shots = new IMindShot[64];

		/// <summary>Server: can everybody still get away if <paramref name="more"/> is added to what is in the air? They take <paramref name="react"/> ticks to do anything about it, and then <paramref name="pace"/>
		/// ticks a tile.</summary>
		internal static bool Allows(ReadOnlySpan<MindStrike> more, int react, int pace = Slow) {
			int n = 0;
			foreach (Projectile shot in Main.ActiveProjectiles) {
				if (n < shots.Length && shot.ModProjectile is IMindShot one) {
					shots[n++] = one;
				}
			}
			MindSystem.TryGet(out LethalLearningMechanism him);
			LethalLearningMechanism other = MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy) ? copy : null;
			bool fine = true;
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead || player.ghost || GrabAttack.Holds(player) || !Near(more, player.Center)) {
					continue;                                             // nothing can hurt whoever is held
				}
				if (!Lives(player, more, shots.AsSpan(0, n), him, other, react, pace)) {
					fine = false;
					break;
				}
			}
			Array.Clear(shots, 0, n);
			return fine;
		}

		/// <summary>Does any of it come anywhere near them?</summary>
		private static bool Near(ReadOnlySpan<MindStrike> more, Vector2 at) {
			const float reach = 420f;
			foreach (ref readonly MindStrike s in more) {
				Vector2 b = s.B + s.Speed * (s.To - s.From), along = b - s.A;
				float k = along.LengthSquared() > 1f ? Math.Clamp(Vector2.Dot(at - s.A, along) / along.LengthSquared(), 0f, 1f) : 0f, far = reach + Math.Max(s.Wide, s.Tall);
				if (Vector2.DistanceSquared(s.A + along * k, at) < far * far) {
					return true;
				}
			}
			return false;
		}

		private static bool Lives(Player player, ReadOnlySpan<MindStrike> more, ReadOnlySpan<IMindShot> air, LethalLearningMechanism him, LethalLearningMechanism other, int react, int pace) {
			int last = react + 24;
			foreach (ref readonly MindStrike s in more) {
				last = Math.Max(last, s.To + After);
			}
			last = Math.Min(last, Farthest);
			Vector2 speed = player.velocity;
			float quick = speed.Length();
			if (!(quick < 8f)) {
				speed = quick < 1000f ? speed * (8f / quick) : Vector2.Zero;
			}
			Span<ulong> memory = stackalloc ulong[WayOut.Memory];
			WayOut room = new(player, player.Center + speed * (react * 0.8f), Margin, memory);         // until then they go on as they did
			for (int t = react; t < last; t += pace) {
				int then = t + pace;
				foreach (ref readonly MindStrike s in more) {
					if (s.From < then && s.To > t) {
						room.Cover(s.A + s.Speed * (Math.Max(t, s.From) - s.From), s.B + s.Speed * (Math.Min(then, s.To) - s.From), s.Wide, s.Tall);
					}
				}
				foreach (IMindShot shot in air) {
					shot.Foresee(ref room, t, then);
				}
				him?.Foresee(ref room, t, then);
				other?.Foresee(ref room, t, then);
				if (room.Step() < Enough) {
					return false;
				}
			}
			return true;
		}
	}
}
