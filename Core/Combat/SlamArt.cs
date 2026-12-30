using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using D = Cogpunk.Core.Combat.SlamArtData;

namespace Cogpunk.Core.Combat
{
	/// <summary>What a slammed weapon's swing and blow look like (0.92.0, user: "improve slam attack animation for weapons that use it so it looks a bit cooler if possible"): the crescent behind its head, the
	/// colour of the blow, how far the ground jumps. The sheets: art/effects/make_slam_swing_art.py.</summary>
	public sealed class SlamLook
	{
		/// <summary>The crescent's sheet (<c>Assets/Effects/SlamTrail_...</c>) and the scale of the weapon it was drawn for.</summary>
		public string Trail { get; init; }
		public float TrailScale { get; init; } = SwingPose.SwordScale;
		/// <summary>The blow's row in <c>SlamBurst.png</c>, and whether it is the larger one.</summary>
		public int Burst { get; init; }
		public bool Large { get; init; }
		public Color Tint { get; init; }
		/// <summary>How many tiles either side of the blow jump, how high (px), and how many bits of them fly.</summary>
		public int Reach { get; init; } = 3;
		public float Heave { get; init; } = 7f;
		public int Bits { get; init; } = 9;

		internal Asset<Texture2D> Sheet;

		public static readonly SlamLook Steel = new() { Trail = "MetalWrench", Burst = 0, Tint = new Color(206, 216, 230) };
		public static readonly SlamLook Ember = new() { Trail = "Macuahuitl", Burst = 1, Tint = new Color(255, 170, 74) };
		public static readonly SlamLook Jade = new() { Trail = "JadeMacuahuitl", Burst = 2, Tint = new Color(120, 240, 130), Reach = 4, Heave = 8f, Bits = 11 };
		public static readonly SlamLook Soul = new() { Trail = "Cogwrench", Burst = 3, Tint = new Color(130, 245, 200), Reach = 4, Heave = 9f, Bits = 12 };
		public static readonly SlamLook Amber = new() { Trail = "AmberHammer", TrailScale = 1f, Burst = 4, Large = true, Tint = new Color(255, 196, 84), Reach = 5, Heave = 11f, Bits = 16 };

		// the Amber Hammer's two forms (0.93.0)
		public static readonly SlamLook AmberInJade = new() { Trail = "JadefiedHammer", TrailScale = 1f, Burst = 5, Large = true, Tint = new Color(150, 240, 190), Reach = 5, Heave = 11f, Bits = 16 };
		public static readonly SlamLook AmberInLight = new() { Trail = "AmberReliquary", TrailScale = 1f, Burst = 6, Large = true, Tint = new Color(255, 240, 190), Reach = 5, Heave = 11f, Bits = 16 };

		internal static readonly SlamLook[] All = { Steel, Ember, Jade, Soul, Amber, AmberInJade, AmberInLight };
	}

	/// <summary>
	/// The slams' blows on the ground (clients): the ground round it jumps in a ripple that runs outwards (the real tiles, a second picture of each lifted off the first, as under the bosses' waves, <see
	/// cref="SlamWaveArt"/>), bits of those very tiles fly, light stands up off it in blades and dust rolls away both ways, and cracks glow for a moment. Under the players and over the ground
	/// (<see cref="PostDrawTiles"/>). Two fixed pools, nothing synced: every client sees every player's blow land (<see cref="SlamSwing"/>).
	/// </summary>
	public sealed class SlamArt : ModSystem
	{
		public const int MostBlows = 24, MostBits = 224;
		private const int BlowTicks = 46, RippleTicks = 13;
		private const float RippleStep = 1.7f;                       // ticks a tile later
		private static readonly int[] FrameEnds = { 2, 5, 8, 11, 15, 19, 24, 29 };

		private struct Blow
		{
			public Vector2 At;                                         // on the ground
			public int Age;                                            // 0: none
			public float Power;
			public SlamLook Look;
			public byte Seed;
		}

		private struct Bit
		{
			public Vector2 At, Speed;
			public float Turn, Spin;
			public int Life;
			public Texture2D Sheet;
			public Rectangle Source;
		}

		private static readonly Blow[] blows = new Blow[MostBlows];
		private static readonly Bit[] bits = new Bit[MostBits];
		private static int nextBlow, nextBit, quietFor;
		private static Asset<Texture2D> burst, glint, cracks;

		internal static Texture2D Glint => glint?.IsLoaded == true ? glint.Value : null;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			burst = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SlamBurst");
			glint = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SlamGlint");
			cracks = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SlamScar");
			foreach (SlamLook look in SlamLook.All) {
				look.Sheet = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SlamTrail_" + look.Trail);
			}
		}

		public override void Unload() {
			burst = glint = cracks = null;
			foreach (SlamLook look in SlamLook.All) {
				look.Sheet = null;
			}
			Clear();
		}

		public override void OnWorldUnload() => Clear();

		private static void Clear() {
			Array.Clear(blows);
			Array.Clear(bits);
			quietFor = 1000;
		}

		/// <summary>Clients: something heavy lands at <paramref name="at"/>; the ground under it is looked for a few tiles either way, and without any nothing is seen. <paramref name="power"/> 1: as the look
		/// says; more: higher and further.</summary>
		public static void Strike(SlamLook look, Vector2 at, float power = 1f) {
			if (Main.dedServ || look == null || !MathSafety.IsFinite(at) || !SlamWave.Surface((int)(at.X / 16f), at.Y, 3, 2, out int row)) {
				return;
			}
			power = MathHelper.Clamp(power, 0.4f, 2.5f);
			at.Y = row * 16f;
			blows[nextBlow] = new Blow { At = at, Age = 1, Power = power, Look = look, Seed = (byte)Main.rand.Next(256) };
			nextBlow = (nextBlow + 1) % MostBlows;
			quietFor = 0;
			int count = (int)(look.Bits * power);
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				int x = (int)(at.X / 16f) + Main.rand.Next(-2, 3);
				if (!SlamWave.Surface(x, at.Y, 3, 3, out int y) || !Ground(x, y, out Texture2D sheet, out Rectangle source)) {
					continue;
				}
				int size = Main.rand.NextBool(3) ? 8 : Main.rand.NextBool() ? 6 : 4;
				source = new Rectangle(source.X + 2 * Main.rand.Next((16 - size) / 2 + 1), source.Y + 2 * Main.rand.Next((16 - size) / 2 + 1), size, size);
				float side = MathF.Sign(x * 16f + 8f - at.X + 0.01f);
				bits[nextBit] = new Bit {
					At = new Vector2(x * 16f + Main.rand.Next(16), y * 16f - 4f),
					Speed = new Vector2(side * Main.rand.NextFloat(0.4f, 3.4f), -Main.rand.NextFloat(2.6f, 6.4f)) * (0.75f + 0.25f * power),
					Spin = Main.rand.NextFloat(-0.3f, 0.3f), Life = Main.rand.Next(34, 60), Sheet = sheet, Source = source,
				};
				nextBit = (nextBit + 1) % MostBits;
			}
		}

		/// <summary>The picture of the tile at a place, as the game draws it.</summary>
		private static bool Ground(int x, int y, out Texture2D sheet, out Rectangle source) {
			sheet = null;
			source = default;
			if (!TileSafety.TryGetTile(x, y, out Tile tile, 1) || !tile.HasTile) {
				return false;
			}
			sheet = Main.instance.TilesRenderer.GetTileDrawTexture(tile, x, y);
			source = new Rectangle(tile.TileFrameX, tile.TileFrameY, 16, 16);
			return sheet != null && source.X >= 0 && source.Y >= 0 && source.Right <= sheet.Width && source.Bottom <= sheet.Height;
		}

		public override void PostUpdateDusts() {
			if (Main.dedServ || quietFor > 90) {
				return;
			}
			quietFor++;
			for (int k = 0; k < blows.Length; k++) {
				ref Blow b = ref blows[k];
				if (b.Age <= 0) {
					continue;
				}
				if (b.Age < 9) {
					Lighting.AddLight(b.At - new Vector2(0f, 12f), b.Look.Tint.ToVector3() * (0.75f * b.Power * (1f - b.Age / 9f)));
				}
				if (++b.Age > BlowTicks) {
					b = default;
				}
			}
			for (int k = 0; k < bits.Length; k++) {
				ref Bit b = ref bits[k];
				if (b.Life <= 0) {
					continue;
				}
				b.Life--;
				b.Speed.Y = Math.Min(b.Speed.Y + 0.32f, 12f);
				b.Speed.X *= 0.99f;
				b.At += b.Speed;
				b.Turn += b.Spin;
				if (b.Life <= 0 || b.Speed.Y > 1f && SlamWave.Solid((int)(b.At.X / 16f), (int)(b.At.Y / 16f))) {
					b = default;                                               // back in the ground
				}
			}
		}

		// --- drawn ---

		private static float Even(float v) => MathF.Round(v * 0.5f) * 2f;

		public override void PostDrawTiles() {
			if (Main.dedServ || quietFor > 90) {
				return;
			}
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				for (int k = 0; k < blows.Length; k++) {
					if (blows[k].Age > 0) {
						DrawGround(sb, blows[k]);
					}
				}
				for (int k = 0; k < bits.Length; k++) {
					ref Bit b = ref bits[k];
					if (b.Life > 0 && b.Sheet is { IsDisposed: false }) {
						sb.Draw(b.Sheet, b.At - Main.screenPosition, b.Source, Lighting.GetColor(b.At.ToTileCoordinates()), b.Turn, new Vector2(b.Source.Width * 0.5f), 1f, SpriteEffects.None, 0f);
					}
				}
				for (int k = 0; k < blows.Length; k++) {
					if (blows[k].Age > 0) {
						DrawBurst(sb, blows[k]);
					}
				}
			}
			finally {
				sb.End();
			}
		}

		/// <summary>How high the ground <paramref name="tiles"/> away from the blow stands, 0..1, <paramref name="age"/> ticks after it: up and down once, the further the later and the lower.</summary>
		public static float Ripple(float age, int tiles, float reach) {
			float t = (age - Math.Abs(tiles) * RippleStep) / RippleTicks;
			return t <= 0f || t >= 1f ? 0f : MathF.Sin(MathF.Sqrt(t) * MathHelper.Pi) * Math.Max(0f, 1f - Math.Abs(tiles) / (reach + 1f));
		}

		private static void DrawGround(SpriteBatch sb, in Blow b) {
			Vector2 screen = b.At - Main.screenPosition;
			if (screen.X < -220f || screen.X > Main.screenWidth + 220f || screen.Y < -120f || screen.Y > Main.screenHeight + 120f) {
				return;
			}
			SlamLook look = b.Look;
			int reach = Math.Clamp((int)MathF.Round(look.Reach * (0.6f + 0.4f * b.Power)), 1, 9), middle = (int)MathF.Floor(b.At.X / 16f);
			for (int k = -reach; k <= reach; k++) {
				float lift = look.Heave * b.Power * Ripple(b.Age, k, reach);
				int x = middle + k;
				if (lift < 1.5f || !SlamWave.Surface(x, b.At.Y, 3, 3, out int y) || !Ground(x, y, out Texture2D sheet, out Rectangle source)) {
					continue;
				}
				float turn = MathF.Sign(k) * 0.05f * lift / 4f;
				sb.Draw(sheet, new Vector2(x * 16f + 8f, y * 16f + 8f - Even(lift)) - Main.screenPosition, source, Lighting.GetColor(x, y - 1), turn, new Vector2(8f), 1f, SpriteEffects.None, 0f);
			}
			if (cracks?.IsLoaded == true) {                                    // the light in the ground's cracks
				float left = 1f - b.Age / (float)BlowTicks;
				Color tint = look.Tint * (left * left * 0.9f);
				tint.A = 0;
				int high = (cracks.Height() + 2) / SlamWaveArt.ScarKinds, wide = (reach + 1) / 2;
				for (int k = -wide; k <= wide; k++) {
					float at = b.At.X + k * 26f;
					if (SlamWave.Surface((int)(at / 16f), b.At.Y, 3, 3, out int y) && b.Age > Math.Abs(k) * 2) {
						sb.Draw(cracks.Value, new Vector2(Even(at - 16f - Main.screenPosition.X), Even(y * 16f + 2f - Main.screenPosition.Y)), new Rectangle(0, (b.Seed + k + 9) % SlamWaveArt.ScarKinds * high, cracks.Width(), high - 2),
							tint * (1f - Math.Abs(k) / (wide + 1f)));
					}
				}
			}
		}

		private static void DrawBurst(SpriteBatch sb, in Blow b) {
			if (burst?.IsLoaded != true) {
				return;
			}
			int frame = 0;
			while (frame < D.BurstFrames && b.Age > FrameEnds[frame]) {
				frame++;
			}
			if (frame >= D.BurstFrames) {
				return;
			}
			bool large = b.Look.Large || b.Power > 1.5f;
			int w = large ? D.LargeWide : D.SmallWide, h = large ? D.LargeHigh : D.SmallHigh;
			Rectangle source = new(frame * (w + D.Gap), (large ? D.LargeTop : 0) + b.Look.Burst * (h + D.Gap), w, h);
			if (source.Bottom > burst.Height() || source.Right > burst.Width()) {
				return;
			}
			Color light = Lighting.GetColor((int)(b.At.X / 16f), (int)(b.At.Y / 16f) - 1);
			sb.Draw(burst.Value, new Vector2(Even(b.At.X - w * 0.5f - Main.screenPosition.X), Even(b.At.Y + 2f - h - Main.screenPosition.Y)), source, Color.Lerp(light, Color.White, frame < 3 ? 1f : 0.35f), 0f,
				Vector2.Zero, 1f, (b.Seed & 1) == 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally, 0f);
		}
	}
}
