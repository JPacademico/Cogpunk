using System;
using System.IO;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Utilities;

namespace Cogpunk.Content.Secrets.RatFever.Boss
{
	/// <summary>
	/// One shot of the king's double barrel (0.68.0, user: "quickly aim (0.45 seconds doted line tell, delimited gaps) and fire a burst of 5
	/// projectiles with small bait gaps (smaller than player size) and a single bigger gap (just a bit more than a player size, the correct
	/// gap to dodge the attack) and repeat the attack one more time right after firing the first (different gap pattern)"): five droppings
	/// that fan out of the muzzle into five parallel lanes, so that the gaps are the same size however far they fly.
	/// <para>The sizes are the player's own, measured across the way the shots fly (42 px tall from the side, 20 px wide from above): three
	/// bait gaps of <see cref="Bait"/> of it, and one of all of it plus <see cref="SafeMargin"/>. The server rolls where the safe gap is:
	/// beside the player, never on them, and only where there is room to stand (<see cref="Aim"/>). Every side draws the lanes and flies the
	/// shots from the same few numbers.</para>
	/// </summary>
	public struct LaneVolley
	{
		public const int Shots = 5;
		public const float Speed = 15f;                       // px a tick: the fastest of his shots (13 until 0.83.0)
		public const float ShotSize = 12f;                    // the dropping's hitbox
		public const float Bait = 0.55f, SafeMargin = 16f;
		public const float NearestGap = 0.9f, FarthestGap = 1.8f;      // the safe gap's middle from the player's, in their own sizes
		public const float SpreadMin = 70f, SpreadMax = 220f, SpreadShort = 100f;       // the lanes are straight this far before the player

		/// <summary>The muzzle when he took aim.</summary>
		public Vector2 From;
		/// <summary>The way all five fly, radians.</summary>
		public float Angle;
		/// <summary>The middle of the safe gap, px to the right of the line of aim (as the shots fly).</summary>
		public float Gap;
		/// <summary>Lanes to the left of the safe gap, 1 to 4.</summary>
		public byte Before;
		/// <summary>Px from the muzzle to where the shots have reached their lanes.</summary>
		public float Spread;

		public readonly Vector2 Way => Angle.ToRotationVector2();

		private static Vector2 RightOf(Vector2 way) => new(-way.Y, way.X);

		/// <summary>How wide a player is across a way of flight.</summary>
		private static float PlayerAcross(Vector2 way) => MathF.Abs(way.Y) * Player.defaultWidth + MathF.Abs(way.X) * Player.defaultHeight;

		private static float ShotAcross(Vector2 way) => ShotSize * (MathF.Abs(way.X) + MathF.Abs(way.Y));

		/// <summary>A lane's place, px to the right of the line of aim.</summary>
		public readonly float Lane(int k) {
			Vector2 way = Way;
			float player = PlayerAcross(way), shot = ShotAcross(way);
			float pitch = player * Bait + shot, half = (player + SafeMargin + shot) * 0.5f;
			return k < Before ? Gap - half - (Before - 1 - k) * pitch : Gap + half + (k - Before) * pitch;
		}

		/// <summary>A lane comes within <paramref name="reach"/> of a place (px to the right of the line of aim).</summary>
		private readonly bool Hits(float place, float reach) {
			for (int k = 0; k < Shots; k++) {
				if (Math.Abs(Lane(k) - place) < reach) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Lanes that run into the ground where they pass <paramref name="line"/> (a point of the line of aim).</summary>
		private readonly int Buried(Vector2 line, Vector2 right) {
			int buried = 0;
			for (int k = 0; k < Shots; k++) {
				if (Collision.SolidCollision(line + right * Lane(k) - new Vector2(ShotSize * 0.5f), (int)ShotSize, (int)ShotSize)) {
					buried++;
				}
			}
			return buried;
		}

		/// <summary>0 at the muzzle to 1 in the lane.</summary>
		public static float Fan(float along, float spread) {
			float t = MathHelper.Clamp(along / Math.Max(1f, spread), 0f, 1f);
			return t * t * (3f - 2f * t);
		}

		/// <summary>Where a shot of lane <paramref name="k"/> is after <paramref name="along"/> px.</summary>
		public readonly Vector2 At(int k, float along) {
			Vector2 way = Way;
			return From + way * along + RightOf(way) * (Lane(k) * Fan(along, Spread));
		}

		/// <summary>The velocity that keeps a shot on its path for its next tick (<paramref name="age"/> ticks old).</summary>
		public static Vector2 VelocityAt(float angle, float lane, float spread, float age) {
			Vector2 way = angle.ToRotationVector2();
			return way * Speed + RightOf(way) * (lane * (Fan((age + 1f) * Speed, spread) - Fan(age * Speed, spread)));
		}

		public const float Unlike = 0.4f;                      // how far the gap moves, in player sizes, if the lanes are split as before
		private const int Tries = 24, Choosy = 14, LastResort = 22;      // unlike the last to the end; the ground only while it can choose

		/// <summary>Server: a new pattern at <paramref name="target"/>, unlike <paramref name="last"/> (another split of the lanes, or the gap
		/// elsewhere); at most one lane is lost to the ground at the player's feet.</summary>
		public static LaneVolley Aim(Vector2 from, float angle, Player target, in LaneVolley last, UnifiedRandom random) {
			Vector2 way = angle.ToRotationVector2(), right = RightOf(way);
			float player = PlayerAcross(way), reach = (player + ShotAcross(way)) * 0.5f;
			float them = Vector2.Dot(target.Center - from, right);           // 0, unless they stand past what his arms can aim at
			LaneVolley v = new() {
				From = from,
				Angle = angle,
				Spread = MathHelper.Clamp(Vector2.Distance(from, target.Center) - SpreadShort, SpreadMin, SpreadMax),
			};
			for (int k = 0; k < Tries; k++) {
				int side = k < 4 ? (random.NextBool() ? 1 : -1) : k % 2 == 0 ? 1 : -1;
				float aside = side * player * random.NextFloat(NearestGap, FarthestGap);
				int onThem = random.Next(2, Shots);                    // lanes on the player's side of the gap: standing still never works
				byte before = (byte)(side > 0 ? onThem : Shots - onThem);
				if (k < LastResort && last.Before == before && Math.Abs(last.Gap - them - aside) < player * Unlike) {
					continue;                                            // the last pattern again
				}
				v.Gap = them + aside;
				v.Before = before;
				if (!v.Hits(them, reach) || k < Choosy && v.Buried(target.Center - right * them, right) > 1) {
					continue;
				}
				Vector2 there = target.Center + right * aside;
				if (!Collision.SolidCollision(there - new Vector2(Player.defaultWidth, Player.defaultHeight) * 0.5f, Player.defaultWidth, Player.defaultHeight)) {
					return v;
				}
			}
			v.Gap = them;                                                // boxed in on both sides: the gap is where they stand
			v.Before = 2;
			return v;
		}

		public readonly void Write(BinaryWriter writer) {
			writer.WriteVector2(From);
			writer.Write(Angle);
			writer.Write((short)Math.Clamp(Gap, -400f, 400f));
			writer.Write(Before);
			writer.Write((short)Math.Clamp(Spread, 0f, 2000f));
		}

		public static LaneVolley Read(BinaryReader reader) {
			LaneVolley v = new() {
				From = reader.ReadVector2(),
				Angle = reader.ReadSingle(),
				Gap = reader.ReadInt16(),
				Before = (byte)Math.Clamp((int)reader.ReadByte(), 0, Shots),
				Spread = reader.ReadInt16(),
			};
			if (!MathSafety.IsFinite(v.From) || !float.IsFinite(v.Angle)) {
				v.From = Vector2.Zero;
				v.Angle = 0f;
			}
			return v;
		}
	}

	/// <summary>
	/// One burst of the king's Cheese Storm (0.68.0, user: "channeling (0.65s doted line tell arround him) some sharp cheese slices then
	/// firing them in a burst arround him (3 possible gaps) then repeat 2 more times (diferent gaps)"): a ring of <see cref="Slices"/>
	/// directions round him with three gaps in it, a third of a turn apart give or take <see cref="Jitter"/>, so there is always one within
	/// reach whether the player runs or flies. The next burst's gaps fall halfway between the last one's.
	/// </summary>
	public struct StormRing
	{
		public const int Slices = 36, Gaps = 3;
		public const float GapHalf = 0.23f;                    // 13 degrees: two or three slices missing at each
		public const float Jitter = 0.21f;                     // 12 degrees
		private const float Third = MathHelper.TwoPi / Gaps;

		private float a, b, c;                                 // the middles of the gaps, radians

		private readonly float Middle(int gap) => gap switch { 0 => a, 1 => b, _ => c };

		public static float AngleOf(int slice) => MathHelper.TwoPi * slice / Slices;

		/// <summary>No slice this way: a gap.</summary>
		public readonly bool Open(int slice) {
			float angle = AngleOf(slice);
			for (int k = 0; k < Gaps; k++) {
				if (Math.Abs(MathHelper.WrapAngle(angle - Middle(k))) < GapHalf) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Server: the first ring, or the one after <paramref name="last"/>.</summary>
		public static StormRing Roll(UnifiedRandom random, in StormRing last, bool first) {
			float at = first ? random.NextFloat(MathHelper.TwoPi) : last.a + Third * 0.5f;
			return new StormRing {
				a = MathHelper.WrapAngle(at + random.NextFloat(-Jitter, Jitter)),
				b = MathHelper.WrapAngle(at + Third + random.NextFloat(-Jitter, Jitter)),
				c = MathHelper.WrapAngle(at + Third * 2f + random.NextFloat(-Jitter, Jitter)),
			};
		}

		public readonly void Write(BinaryWriter writer) {
			writer.Write(a);
			writer.Write(b);
			writer.Write(c);
		}

		public static StormRing Read(BinaryReader reader) {
			StormRing ring = new() { a = reader.ReadSingle(), b = reader.ReadSingle(), c = reader.ReadSingle() };
			return float.IsFinite(ring.a) && float.IsFinite(ring.b) && float.IsFinite(ring.c) ? ring : default;
		}
	}
}
