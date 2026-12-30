using System;
using System.Collections.Generic;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// A whip of ours (0.97.0): vanilla's lash (<c>DefaultToWhip</c>, aiStyle 165: its clock, its hits, its cuts) in our motion (<see cref="LashMotion"/>), drawn as one strip from the grip to the tip (<see cref="LashRibbon"/>)
	/// with phantom frames of its outer half behind it, the tip's path as a line of light, and a flash where it cracks. The arm swings with it. A whip gives its range, its light and what its hits do.
	/// </summary>
	public abstract class LashProjectile : CogpunkProjectile
	{
		private const int Ghosts = 3, TrailSteps = 9;
		private const float GhostApart = 0.028f, TrailApart = 0.011f, FlashLasts = 0.13f;
		private static readonly float[] ghostSeen = { 0.30f, 0.19f, 0.10f };

		/// <summary>This tick's points, for whoever draws (clients), and an earlier moment's.</summary>
		protected static readonly List<Vector2> Points = new(64), Before = new(64);

		private float was;

		/// <summary>How far its tip gets, px (known once its shape has been worked out).</summary>
		protected float LashReach { get; private set; }

		/// <summary>Vanilla's range multiplier.</summary>
		protected abstract float Range { get; }

		/// <summary>The light of its trail and its crack (added).</summary>
		protected abstract Color Sheen { get; }

		/// <summary>How far from the hand the strip starts, and how long the tip's picture is from its joint on, px.</summary>
		protected virtual float GripLong => 16f;
		protected abstract float TipLong { get; }

		protected virtual int Parts => 32;
		protected virtual int SparkDust => DustID.Smoke;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.IsAWhip[Type] = true;
		}

		public override void SetDefaults() {
			Projectile.DefaultToWhip();
			Projectile.WhipSettings.Segments = Parts;
			Projectile.WhipSettings.RangeMultiplier = Range;
		}

		/// <summary>How far through its lash it is, 0 to 1.</summary>
		public float Done {
			get {
				Projectile.GetWhipSettings(Projectile, out float whole, out _, out _);
				return whole > 0f ? MathHelper.Clamp(Projectile.ai[0] / whole, 0f, 1f) : 1f;
			}
		}

		// --- its shape ---

		private float Facing(Player owner, float done) {
			float aim = Projectile.velocity.ToRotation(), ahead = Projectile.spriteDirection < 0 ? MathHelper.WrapAngle(MathHelper.Pi - aim) : aim;
			return ahead * owner.gravDir + LashMotion.Arm(done);
		}

		/// <summary>Adds its points at <paramref name="done"/> to <paramref name="into"/>, the hand first. False if it has none (then vanilla's own stand).</summary>
		internal bool Shape(List<Vector2> into, float done) {
			if ((uint)Projectile.owner >= Main.maxPlayers) {
				return false;
			}
			Player owner = Main.player[Projectile.owner];
			// vanilla's reach at its farthest (decompiled FillWhipControlPoints): speed x two updates a tick of the item's own use time x both multipliers
			float use = ContentSamples.ItemsByType.TryGetValue(owner.HeldItem?.type ?? 0, out Item sample) && sample.useAnimation > 0 ? sample.useAnimation : 30f;
			float reach = Projectile.velocity.Length() * use * 2f * Projectile.WhipSettings.RangeMultiplier * owner.whipRangeMultiplier;
			SwingPose.Compute(owner, Facing(owner, done), out Vector2 hand, out _);
			hand.Y += owner.gfxOffY;
			if (!float.IsFinite(reach) || reach < 16f || !MathSafety.IsFinite(hand)) {
				return false;
			}
			LashReach = Math.Min(reach, 4000f);
			LashMotion.Lay(into, hand, Projectile.velocity.ToRotation(), Projectile.spriteDirection * owner.gravDir, LashReach, done, Parts);
			return true;
		}

		/// <summary>Its points at a moment of it, alone in <paramref name="into"/>.</summary>
		protected bool Pose(List<Vector2> into, float done) {
			into.Clear();
			return Shape(into, done) && into.Count > 6;
		}

		// --- each tick ---

		public sealed override void PostAI() {
			if ((uint)Projectile.owner >= Main.maxPlayers) {
				return;
			}
			Player owner = Main.player[Projectile.owner];
			float done = Done;
			if (Projectile.active) {
				float arm = Facing(owner, done);
				owner.SetCompositeArmFront(true, Player.CompositeArmStretchAmount.Full, SwingPose.ArmRotation(owner.direction == -1 ? -1 : 1, arm));
				owner.SetCompositeArmBack(true, Player.CompositeArmStretchAmount.Full, 0.25f * owner.direction);
			}
			if (!Main.dedServ && Pose(Points, done)) {
				if (was < LashMotion.Crack && done >= LashMotion.Crack) {
					Cracks(Points[^1], (Points[^1] - Points[^3]).SafeNormalize(Vector2.UnitY));
				}
				LashSeen(done);
			}
			was = done;
		}

		/// <summary>Clients, each update: its dust and light; <see cref="Points"/> are this moment's.</summary>
		protected virtual void LashSeen(float done) {
		}

		private void Cracks(Vector2 tip, Vector2 way) {
			SoundEngine.PlaySound(SoundID.Item153 with { Pitch = 0.45f, Volume = 0.45f, MaxInstances = 3 }, tip);
			for (int k = 0; k < 9 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(tip, 0, 0, SparkDust, out Dust d)) {
					d.velocity = way.RotatedBy(MathHelper.TwoPi * k / 9f) * Main.rand.NextFloat(1.2f, 3.4f);
					d.noGravity = true;
					d.scale = Main.rand.NextFloat(0.8f, 1.2f);
				}
			}
		}

		// --- what is seen (clients) ---

		public sealed override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			float done = Done;
			Trail(done);
			for (int k = Ghosts; k >= 1; k--) {                          // phantom frames: where its outer half was
				float then = done - k * GhostApart;
				if (then > 0.10f && Pose(Before, then)) {
					DrawLash(sheet, Before, then, ghostSeen[k - 1], 0.42f);
				}
			}
			if (Pose(Points, done)) {
				DrawLash(sheet, Points, done, 1f, 0f);
			}
			float age = (done - LashMotion.Crack) / FlashLasts;
			if (age is >= 0f and < 1f && Pose(Before, LashMotion.Crack)) {
				LashRibbon.Flash(Before[^1], Sheen, age);
			}
			return false;
		}

		/// <summary>The whip along <paramref name="on"/>, from the share <paramref name="from"/> of its length on, <paramref name="seen"/> strong: its strip, its tip and, whole, its grip.</summary>
		protected virtual void DrawLash(Texture2D sheet, List<Vector2> on, float done, float seen, float from) {
			float whole = LashRibbon.Measure(on);
			LashRibbon.Lay(sheet, 0, Math.Max(GripLong, whole * from), whole - TipLong, seen, from > 0f ? 6 : 4);
			LashRibbon.Tip(sheet, 1, 0, whole - TipLong, seen);
			if (from <= 0f) {
				LashRibbon.Grip(sheet, 1);
			}
		}

		/// <summary>The tip's way through the last moments, as light: thin where it was, wide where it is.</summary>
		private void Trail(float done) {
			if (done < 0.30f || done > 0.86f) {
				return;
			}
			float seen = Math.Min(1f, Math.Min((done - 0.30f) / 0.12f, (0.86f - done) / 0.12f));
			Vector2 last = default;
			for (int k = 0; k <= TrailSteps; k++) {
				if (!Pose(Before, done - (TrailSteps - k) * TrailApart)) {
					return;
				}
				Vector2 at = Before[^1];
				if (k > 0) {
					float p = k / (float)TrailSteps;
					LashRibbon.Line(last, at, 1f + 5f * p, Sheen * (0.55f * p * seen));
				}
				last = at;
			}
		}
	}
}
