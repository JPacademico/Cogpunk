using System;
using Cogpunk.Content.DisposalFacility.Boss.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// The Salamancer's shout, one of the two attacks her plates pay for (0.77.0, user: "also buff the bullet hell waves attack she should send 4 hard to dodge
	/// bullet hell patterns while shouting"): four patterns of lights out of her chest, <see cref="ShoutPart"/> ticks each, in an order of their own every
	/// time. Only the server makes them; every side sees the same lights fly.
	/// <list type="number">
	/// <item><b>Rings</b>: closed rings one after another, each with one gap, and the gap wanders.</item>
	/// <item><b>Spirals</b>: two sets of arms that turn against each other, both of them broken: the holes move.</item>
	/// <item><b>Weave</b>: fans at a player (each of them in turn), every other one half a step aside, so whoever stands still or keeps running is met.</item>
	/// <item><b>Bloom</b>: wreaths thrown out that stop and hang there, and then all leave at once, turned (<see cref="BloomOrb"/>).</item>
	/// </list>
	/// <para>The numbers were chosen with a solver (the same formulas, a player's box and speeds under Irradiated): somebody who doesn't look is hit about six times
	/// a shout, one who dodges well once or twice, and from nine places in ten in the hall there is a way through without a hit.</para>
	/// </summary>
	public partial class Salamancer
	{
		public const int ShoutWarn = 44, ShoutPart = 80, ShoutParts = 4, ShoutRest = 42;
		/// <summary>Nothing is thrown lower than this under level (degrees): it would only hit the floor at her feet.</summary>
		private const float ShoutLow = 34f, ShoutFrom = 40f;
		private const int RingEvery = 14, Rings = 5, RingSlots = 42;
		private const float RingGap = 38f, RingTurnLeast = 28f, RingTurnMost = 52f, RingSpeed = 6f;
		private const int SpiralEvery = 3, SpiralUntil = 72, SpiralArms = 4, SpiralBreak = 8, SpiralKeep = 6;
		private const float SpiralTurn = 8f, SpiralSpeed = 5.8f;
		private const int WeaveEvery = 9, Weaves = 8, WeaveShots = 9;
		private const float WeaveStep = 8.5f, WeaveSpeed = 8f;
		private const int BloomEvery = 18, Blooms = 4, BloomShots = 22;
		private const float BloomSpread = 192f;

		/// <summary>How high over the floor the middle of her chest is (px): where the lights come from.</summary>
		private const float HeartHigh = 122f;

		// server
		private readonly byte[] shoutOrder = { 0, 1, 2, 3 };
		private float shoutGap, shoutSpin;
		private int shoutTurn = 1, shoutAt;

		private Vector2 Heart => Feet - new Vector2(0f, HeartHigh);

		private void RunShout() {
			NPC.velocity.X *= 0.8f;
			Settle();
			if (Timer < ShoutWarn / 2) {
				Turn();
			}
			if (!IsAuthority) {
				return;
			}
			int t = (int)Timer - ShoutWarn;
			if (t < 0) {
				if (t == -1) {
					for (int k = shoutOrder.Length - 1; k > 0; k--) {
						int other = Main.rand.Next(k + 1);
						(shoutOrder[k], shoutOrder[other]) = (shoutOrder[other], shoutOrder[k]);
					}
				}
				return;
			}
			if (t < ShoutParts * ShoutPart) {
				int u = t % ShoutPart;
				switch (shoutOrder[t / ShoutPart]) {
					case 0:
						ThrowRings(u);
						break;
					case 1:
						ThrowSpirals(u);
						break;
					case 2:
						ThrowWeave(u);
						break;
					default:
						ThrowBlooms(u);
						break;
				}
			}
			else if (t >= ShoutParts * ShoutPart + ShoutRest) {
				Begin(Phase.Walk);
			}
		}

		/// <summary>Up from level counts up, anticlockwise from her right; false for what would go straight into the floor.</summary>
		private static bool Clear(float degrees) {
			float d = MathHelper.WrapAngle(MathHelper.ToRadians(degrees)) * 180f / MathHelper.Pi;
			return d >= -ShoutLow || d <= ShoutLow - 180f;
		}

		private void Light(float degrees, float speed, int type, float ai0 = 0f, float ai1 = 0f) {
			float a = MathHelper.ToRadians(degrees);
			Vector2 way = new(MathF.Cos(a), -MathF.Sin(a));
			int damage = type == ModContent.ProjectileType<PlateShard>() ? ShardDamage : OrbDamage;
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), Heart + way * ShoutFrom, way * speed, type, ExpertStats.HostileProjectile(NPC, damage), 2f, out _, ai0: ai0, ai1: ai1);
		}

		private void ThrowRings(int u) {
			if (u % RingEvery != 0 || u / RingEvery >= Rings) {
				return;
			}
			if (u == 0) {
				shoutGap = Main.rand.NextFloat(20f, 160f);
				shoutTurn = Main.rand.NextBool() ? 1 : -1;
			}
			else {
				shoutGap += shoutTurn * Main.rand.NextFloat(RingTurnLeast, RingTurnMost);
				if (shoutGap is < 14f or > 166f) {
					shoutTurn = -shoutTurn;
					shoutGap = MathHelper.Clamp(shoutGap, 14f, 166f);
				}
			}
			float off = Main.rand.NextFloat(360f / RingSlots);
			for (int k = 0; k < RingSlots; k++) {
				float a = off + k * 360f / RingSlots;
				float gap = Math.Abs(MathHelper.WrapAngle(MathHelper.ToRadians(a - shoutGap))) * 180f / MathHelper.Pi;
				if (Clear(a) && gap >= RingGap * 0.5f) {
					Light(a, RingSpeed, ModContent.ProjectileType<FissionOrb>());
				}
			}
		}

		private void ThrowSpirals(int u) {
			if (u % SpiralEvery != 0 || u > SpiralUntil) {
				return;
			}
			if (u == 0) {
				shoutSpin = Main.rand.NextFloat(360f);
			}
			int k = u / SpiralEvery;
			for (int side = -1; side <= 1; side += 2) {
				if ((k + (side < 0 ? SpiralBreak / 2 : 0)) % SpiralBreak >= SpiralKeep) {
					continue;                                        // the hole in this set of arms
				}
				for (int arm = 0; arm < SpiralArms; arm++) {
					float a = shoutSpin + side * k * SpiralTurn + arm * 360f / SpiralArms;
					if (Clear(a)) {
						Light(a, SpiralSpeed, ModContent.ProjectileType<FissionOrb>());
					}
				}
			}
		}

		private void ThrowWeave(int u) {
			if (u % WeaveEvery != 0 || u / WeaveEvery >= Weaves) {
				return;
			}
			Player at = NextTarget();
			Vector2 to = (at != null ? at.Center : Feet + new Vector2(NPC.direction * 400f, -40f)) - Heart;
			float aimAt = MathF.Atan2(-to.Y, to.X) * 180f / MathHelper.Pi, half = u / WeaveEvery % 2 == 0 ? 0f : WeaveStep * 0.5f;
			for (int k = 0; k < WeaveShots; k++) {
				Light(aimAt + (k - (WeaveShots - 1) * 0.5f) * WeaveStep + half, WeaveSpeed, ModContent.ProjectileType<PlateShard>());
			}
		}

		/// <summary>Everybody in the fight in turn (D3: a volley aimed at each, not all of them at one).</summary>
		private Player NextTarget() {
			for (int n = 0; n < Main.maxPlayers; n++) {
				shoutAt = (shoutAt + 1) % Main.maxPlayers;
				Player player = Main.player[shoutAt];
				if (player.active && !player.dead && CanTarget(player)) {
					return player;
				}
			}
			return null;
		}

		private void ThrowBlooms(int u) {
			if (u % BloomEvery != 0 || u / BloomEvery >= Blooms) {
				return;
			}
			int k = u / BloomEvery;
			float off = Main.rand.NextFloat();
			for (int n = 0; n < BloomShots; n++) {
				float a = (180f - BloomSpread) * 0.5f + (n + off) * BloomSpread / BloomShots;
				Light(a, BloomOrb.Push(k), ModContent.ProjectileType<BloomOrb>(), MathHelper.ToRadians(a + (k % 2 == 0 ? BloomOrb.Bend : -BloomOrb.Bend)));
			}
		}
	}
}
