using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.CursedConductor.CursedConductorRigData;

namespace Cogpunk.Content.Bosses.CursedConductor
{
	/// <summary>
	/// What comes off the Cursed Conductor and his train (0.81.0): soot out of his turbine and his stacks, licks of ghost fire out of his eyes, his lantern and the train's
	/// chimney, sparks. One fixed pool for the whole fight (D1: nothing is made while it runs; the oldest gives way), drawn in three planes: behind him, before him, behind
	/// the train. Clients only.
	/// </summary>
	public sealed class GhostFire : ModSystem
	{
		public enum Plane : byte { Behind, Front, Train }

		private enum Kind : byte { Soot, Wisp, Spark }

		public const int Most = 420;
		private const float SootOpacity = 0.85f;

		private struct Bit
		{
			public Vector2 At, Speed;
			public short Age, Life;
			public Kind Kind;
			public Plane Plane;
			public bool Flip;
			public float Drag, Lift;
		}

		private static readonly Bit[] bits = new Bit[Most];
		private static int next, alive;
		private static bool trainDrawn;
		private static uint trainAt;
		private static Asset<Texture2D> soot, wisp;

		public override void Load() {
			soot = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/CursedConductor/CursedConductor_Smoke");
			wisp = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/CursedConductor/CursedConductor_Wisp");
		}

		public override void Unload() {
			soot = wisp = null;
			Array.Clear(bits);
		}

		public override void OnWorldUnload() {
			Array.Clear(bits);
			alive = 0;
		}

		/// <summary>A new frame.</summary>
		public override void ModifyTransformMatrix(ref Terraria.Graphics.SpriteViewMatrix Transform) => trainDrawn = false;

		/// <summary>Soot: it slows down and rises as it cools.</summary>
		public static void Soot(Plane plane, Vector2 at, Vector2 speed, int life) => Add(plane, Kind.Soot, at, speed, life, 0.94f, 0.05f);

		/// <summary>A lick of ghost fire.</summary>
		public static void Wisp(Plane plane, Vector2 at, Vector2 speed, int life) => Add(plane, Kind.Wisp, at, speed, life, 0.95f, 0.045f);

		/// <summary>A spark; it goes where it is thrown.</summary>
		public static void Spark(Plane plane, Vector2 at, Vector2 speed, int life) => Add(plane, Kind.Spark, at, speed, life, 1f, 0f);

		private static void Add(Plane plane, Kind kind, Vector2 at, Vector2 speed, int life, float drag, float lift) {
			if (Main.dedServ || life <= 0 || !MathSafety.IsFinite(at) || !MathSafety.IsFinite(speed) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			bits[next] = new Bit { At = at, Speed = speed, Life = (short)Math.Min(life, 400), Kind = kind, Plane = plane, Flip = Main.rand.NextBool(), Drag = drag, Lift = lift };
			next = (next + 1) % Most;
			alive = Most;                                          // something to look at: the next update counts
		}

		public override void PostUpdateDusts() {
			if (Main.dedServ || alive == 0 || !SlowMotion.DustShouldUpdate()) {
				return;
			}
			int count = 0;
			for (int k = 0; k < bits.Length; k++) {
				ref Bit b = ref bits[k];
				if (b.Age >= b.Life) {
					continue;
				}
				b.Age++;
				b.Speed *= b.Drag;
				b.Speed.Y -= b.Lift;
				b.At += b.Speed;
				count++;
			}
			alive = count;
		}

		/// <summary>From a train's or a rift's own update: it will ask for its plane to be drawn. When there is none any more, he does (<see cref="DrawLast"/>), so what
		/// they left behind still burns out.</summary>
		public static void MarkTrain() => trainAt = Main.GameUpdateCount;

		public static void DrawLast(SpriteBatch sb) {
			if (Main.GameUpdateCount - trainAt > 1) {
				DrawTrains(sb);
			}
		}

		/// <summary>The train's plane, once a frame however many trains there are.</summary>
		public static void DrawTrains(SpriteBatch sb) {
			if (!trainDrawn) {
				trainDrawn = true;
				Draw(sb, Plane.Train);
			}
		}

		public static void Draw(SpriteBatch sb, Plane plane) {
			if (alive == 0 || soot?.IsLoaded != true || wisp?.IsLoaded != true) {
				return;
			}
			Texture2D smoke = soot.Value, fire = wisp.Value, px = TextureAssets.MagicPixel.Value;
			for (int k = 0; k < bits.Length; k++) {
				ref Bit b = ref bits[k];
				if (b.Age >= b.Life || b.Plane != plane) {
					continue;
				}
				Vector2 at = b.At - Main.screenPosition;
				if (at.X < -60f || at.Y < -60f || at.X > Main.screenWidth + 60f || at.Y > Main.screenHeight + 60f) {
					continue;
				}
				float t = b.Age / (float)b.Life;
				SpriteEffects flip = b.Flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
				if (b.Kind == Kind.Soot) {
					int cell = R.SmokeCell, frame = Math.Min(R.SmokeFrames - 1, (int)(t * R.SmokeFrames));
					float alpha = SootOpacity * (t < 0.6f ? 1f : 1f - (t - 0.6f) / 0.4f);
					Color light = plane == Plane.Train ? new Color(150, 220, 190) : Color.Lerp(Lighting.GetColor(b.At.ToTileCoordinates()), Color.White, t < 0.3f ? 0.35f : 0f);
					sb.Draw(smoke, Whole(at, cell), new Rectangle(0, frame * (cell + 2), cell, cell), light * (plane == Plane.Train ? alpha * 0.55f : alpha), 0f, Vector2.Zero, 1f, flip, 0f);
				}
				else if (b.Kind == Kind.Wisp) {
					int cell = R.WispCell, frame = Math.Min(R.WispFrames - 1, (int)(t * R.WispFrames));
					sb.Draw(fire, Whole(at, cell), new Rectangle(0, frame * (cell + 2), cell, cell), new Color(255, 255, 255, 60), 0f, Vector2.Zero, 1f, flip, 0f);
				}
				else {
					int size = t < 0.5f ? 4 : 2;
					Color c = Color.Lerp(new Color(196, 250, 214, 0), new Color(58, 166, 118, 0), t) * Math.Min(1f, (1f - t) * 2f);
					sb.Draw(px, new Rectangle((int)Even(at.X), (int)Even(at.Y), size, size), new Rectangle(0, 0, 1, 1), c);
				}
			}
		}

		private static float Even(float v) => MathF.Round(v * 0.5f) * 2f;

		private static Vector2 Whole(Vector2 at, int cell) => new(Even(at.X - cell * 0.5f), Even(at.Y - cell * 0.5f));
	}
}
