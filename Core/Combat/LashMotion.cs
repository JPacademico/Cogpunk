using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Terraria;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// How the mod's whips move (0.97.0, user, 2026-12-30: "improve our mod whips animations so they look cooler (like the "Fancy Whips" mod whip animations)"): a rope whose direction along itself is a formula of the moment.
	/// It starts as one big ring that comes up from behind and over the head, the ring rolls on along the rope and opens, the tip cracks at the far end of a long S (<see cref="Crack"/>), flicks over, and the rope snaps back
	/// to the raised hand, where the next one starts. Vanilla's own is a coil of many small turns (decompiled <c>Projectile.FillWhipControlPoints</c>).
	/// <para>The reach is vanilla's: the tip gets exactly as far as it did. What is laid out lies along the aim, so whoever the cursor is on is struck out to the last tile. Everything that asks for a whip's points gets these
	/// (<see cref="Hooks.WhipHooks"/>): the hits, the cut grass, the flasks' lights and the drawing, all from one formula, alike on every side.</para>
	/// </summary>
	public static class LashMotion
	{
		/// <summary>When, of a lash's whole time, the tip cracks.</summary>
		public const float Crack = 0.60f;
		private const float Far = 0.9147f;                         // how far forward a rope of length 1 reaches at the crack

		/// <summary>A moment of it: how much of the rope is out, how the ring stands, how much of it is laid out straight, how far the rest turns, how the hand pulls it up, and how much it is levelled on the aim.</summary>
		private readonly record struct Pose(float Length, float Spin, float Straight, float Turn, float Lift, float Level);

		private static float Ease(float from, float to, float x) => MathHelper.SmoothStep(0f, 1f, MathHelper.Clamp((x - from) / (to - from), 0f, 1f));

		private static Pose At(float t) {
			if (t < Crack) {
				float u = t / Crack;
				return new Pose(MathHelper.Lerp(0.24f, 1f, Ease(0f, 0.72f, u)), MathHelper.Lerp(-2.5f, 0f, Ease(0f, 0.62f, u)), 0.80f * MathF.Pow(MathHelper.Clamp((u - 0.5f) / 0.5f, 0f, 1f), 1.25f),
					MathHelper.Lerp(MathHelper.TwoPi, 1.75f, Ease(0.52f, 1f, u)), -0.42f * Ease(0.62f, 1f, u), Ease(0.60f, 0.95f, u));
			}
			float v = (t - Crack) / (1f - Crack);
			return new Pose(MathHelper.Lerp(1f, 0.12f, MathF.Pow(v, 1.35f)), 0f, MathHelper.Lerp(0.80f, 0.55f, Ease(0f, 0.5f, v)), MathHelper.Lerp(1.75f, -0.75f, Ease(0f, 0.32f, v)),
				MathHelper.Lerp(-0.42f, -2.7f, Ease(0f, 0.75f, v)), 1f - Ease(0f, 0.45f, v));
		}

		/// <summary>Where the arm that holds it points, from the aim, in the facing frame (<see cref="SwingPose"/>: 0 ahead, negative up).</summary>
		public static float Arm(float t) {
			Pose q = At(MathHelper.Clamp(t, 0f, 1f));
			return q.Spin + q.Lift;
		}

		/// <summary>Adds the rope's points at <paramref name="t"/> (0 to 1) to <paramref name="into"/>, the hand first: <paramref name="parts"/> of them, for a reach of <paramref name="reach"/> px along the world angle
		/// <paramref name="aim"/>, its ring on the side <paramref name="over"/> says (1: over the head facing right).</summary>
		public static void Lay(List<Vector2> into, Vector2 hand, float aim, float over, float reach, float t, int parts) {
			Pose q = At(MathHelper.Clamp(t, 0f, 1f));
			int first = into.Count;
			float step = reach / Far * q.Length / parts, x = 0f, y = 0f, laidX = 1f, laidY = 0f, mix = Math.Min(1f, q.Straight * 1.6f), laid = Math.Max(0.35f, q.Straight);
			into.Add(Vector2.Zero);
			for (int k = 0; k < parts; k++) {
				float s = (k + 0.5f) / parts, bend = Math.Max(0f, (s - q.Straight) / (1f - q.Straight));
				float ease = MathHelper.Lerp(bend, bend * bend * (3f - 2f * bend), mix), pull = Math.Min(1f, s / 0.62f);
				float a = q.Spin + q.Lift * (1f - pull * pull * (3f - 2f * pull)) - q.Turn * ease;
				x += MathF.Cos(a) * step;
				y += MathF.Sin(a) * step;
				into.Add(new Vector2(x, y));
				if (s <= laid) {
					(laidX, laidY) = (x, y);
				}
			}
			float turn = q.Level > 0f ? -MathF.Atan2(laidY, laidX) * q.Level : 0f, c = MathF.Cos(turn), n = MathF.Sin(turn);
			Vector2 ahead = new(MathF.Cos(aim), MathF.Sin(aim)), down = over >= 0f ? new Vector2(-ahead.Y, ahead.X) : new Vector2(ahead.Y, -ahead.X);
			for (int k = first; k < into.Count; k++) {
				Vector2 p = into[k];
				into[k] = hand + ahead * (p.X * c - p.Y * n) + down * (p.X * n + p.Y * c);
			}
		}
	}
}
