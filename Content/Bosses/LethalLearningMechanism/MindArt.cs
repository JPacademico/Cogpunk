using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism's sheets and how a picture of them is laid (clients). Every picture knows its own origin (<see cref="R"/>, from the art's generator); all
	/// are drawn in the one batch the game has open (what glows is added by an alpha of 0), so he costs no change of state.
	/// <para>He comes, goes and is hurt as a picture on a screen does: <see cref="Keep"/> and <see cref="Jolt"/> break everything drawn of him into bands, the same ones for every
	/// picture; some are missing, some stand aside.</para>
	/// <para>Nothing here (nor in <see cref="MindEye"/>, <see cref="MindWires"/>, <see cref="MindBody"/>) asks the game for anything but the sheets, so the test bed (tools/server-test,
	/// <c>MindCanvas</c>) runs this very code on a server that has no screen: it hands it the sheets itself (<see cref="Give"/>) and writes down what is drawn.</para>
	/// </summary>
	public static class MindArt
	{
		private const string Folder = "Cogpunk/Content/Bosses/LethalLearningMechanism/";
		public static readonly string[] Names = { "LethalLearningMechanism", "LethalLearningMechanism_Glow", "MindEye", "MindCable", "MindClaw", "Projectiles/TypedKey",
			"Projectiles/SynapseNet", "Projectiles/WireGate", Soft, "MindProbe", "MindProbe_Glow", "MindProbeWires" };
		/// <summary>The mod's own soft round light (Assets/Effects).</summary>
		private const string Soft = "SoftHalo";
		private const int RoundSize = 96;
		private static readonly Texture2D[] sheets = new Texture2D[Names.Length];
		private static Asset<Texture2D>[] assets;
		private static Texture2D pixel;
		private static bool ready;

		public static Texture2D Body => sheets[0];
		public static Texture2D Glow => sheets[1];
		public static Texture2D Eye => sheets[2];
		public static Texture2D Cable => sheets[3];
		public static Texture2D Claw => sheets[4];
		public static Texture2D Key => sheets[5];
		public static Texture2D Node => sheets[6];
		public static Texture2D Current => sheets[7];
		private static Texture2D Round => sheets[8];
		public static Texture2D Probe => sheets[9];
		public static Texture2D ProbeGlow => sheets[10];
		public static Texture2D ProbeWires => sheets[11];

		/// <summary>Clients, once: asks for the sheets.</summary>
		public static void Request() {
			if (Main.dedServ) {
				return;
			}
			assets = new Asset<Texture2D>[Names.Length];
			for (int k = 0; k < Names.Length; k++) {
				string path = Names[k] == Soft ? "Cogpunk/Assets/Effects/" + Soft : Folder + Names[k];
				assets[k] = ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;
			}
		}

		public static void Forget() {
			assets = null;
			Array.Clear(sheets);
			pixel = null;
			ready = false;
		}

		/// <summary>The test bed's way in.</summary>
		public static void Give(Func<string, Texture2D> sheet, Texture2D white) {
			for (int k = 0; k < Names.Length; k++) {
				sheets[k] = sheet(Names[k]);
			}
			pixel = white;
			ready = true;
		}

		/// <summary>Every sheet is there. Nothing of him is drawn before.</summary>
		public static bool Ready {
			get {
				if (ready) {
					return true;
				}
				if (assets == null) {
					return false;
				}
				for (int k = 0; k < assets.Length; k++) {
					if (assets[k]?.IsLoaded != true) {
						return false;
					}
				}
				for (int k = 0; k < assets.Length; k++) {
					sheets[k] = assets[k].Value;
				}
				pixel = TextureAssets.MagicPixel.Value;
				return ready = true;
			}
		}

		// the picture broken into bands

		public const int Band = 4;

		/// <summary>How much of him is there: 1 all, 0 nothing.</summary>
		public static float Keep = 1f;

		/// <summary>How far some of his bands stand aside, px.</summary>
		public static float Jolt;

		/// <summary>Which bands: another number, another pattern.</summary>
		public static int Seed;

		public static void Whole() {
			Keep = 1f;
			Jolt = 0f;
		}

		/// <summary>0..1, always the same for the same two numbers.</summary>
		public static float Hash(int a, int b) {
			unchecked {
				uint h = (uint)a * 374761393u + (uint)b * 668265263u + 144665u;
				h = (h ^ (h >> 13)) * 1274126177u;
				return ((h ^ (h >> 16)) & 0xFFFF) / 65535f;
			}
		}

		internal static float Aside(int band) {
			int group = band >> 1;
			float r = Hash(group, Seed + 7);
			return r < 0.62f ? 0f : Snap((Hash(group, Seed + 31) - 0.5f) * 2f * Jolt);
		}

		/// <summary>The 2 px grid of his art.</summary>
		public static float Snap(float v) => MathF.Round(v * 0.5f) * 2f;

		public static Vector2 Snap(Vector2 v) => new(Snap(v.X), Snap(v.Y));

		/// <summary>Picture <paramref name="n"/> of a sheet, its origin at <paramref name="at"/> (screen px).</summary>
		public static void Put(SpriteBatch sb, Texture2D sheet, short[] table, int n, Vector2 at, Color color) {
			int i = n * R.Fields;
			if (sheet == null || i < 0 || i + R.Fields > table.Length) {
				return;
			}
			int x = table[i], y = table[i + 1], w = table[i + 2], h = table[i + 3], top = -table[i + 5];
			Vector2 p = new(at.X - table[i + 4], at.Y + top);
			if (Keep >= 1f && Jolt < 1f) {
				sb.Draw(sheet, p, new Rectangle(x, y, w, h), color);
				return;
			}
			for (int row = 0; row < h;) {
				int band = (int)MathF.Floor((top + row) / (float)Band);
				int next = Math.Clamp((band + 1) * Band - top, row + 1, h);
				if (Hash(band, Seed) < Keep) {
					sb.Draw(sheet, new Vector2(p.X + (Jolt < 1f ? 0f : Aside(band)), p.Y + row), new Rectangle(x, y + row, w, next - row), color);
				}
				row = next;
			}
		}

		/// <summary>A plain box in screen px.</summary>
		public static void Fill(SpriteBatch sb, float x, float y, float w, float h, Color color) {
			if (pixel != null && w > 0f && h > 0f) {
				sb.Draw(pixel, new Vector2(x, y), new Rectangle(0, 0, 1, 1), color, 0f, Vector2.Zero, new Vector2(w, h), SpriteEffects.None, 0f);
			}
		}

		/// <summary>A disc of whole 2 px rows.</summary>
		public static void Disc(SpriteBatch sb, Vector2 at, float radius, Color color) {
			Vector2 c = Snap(at);
			int rows = (int)(Math.Clamp(radius, 0f, 300f) * 0.5f);
			for (int r = -rows; r < rows; r++) {
				float y = r * 2f + 1f, half = Snap(MathF.Sqrt(Math.Max(0f, radius * radius - y * y)));
				Fill(sb, c.X - half, c.Y + r * 2f, half * 2f, 2f, color);
			}
		}

		/// <summary>A soft round light, <paramref name="wide"/> px across, added.</summary>
		public static void Halo(SpriteBatch sb, Vector2 at, float wide, Color color, float strength) {
			if (Round != null && strength > 0.01f && float.IsFinite(at.X + at.Y)) {
				float scale = wide / RoundSize;
				sb.Draw(Round, at - new Vector2(wide * 0.5f), new Rectangle(0, 0, RoundSize, RoundSize), Added(color, strength), 0f, Vector2.Zero, new Vector2(scale), SpriteEffects.None, 0f);
			}
		}

		/// <summary>The same light, added instead of laid over (vanilla's batch is premultiplied).</summary>
		public static Color Added(Color c, float k) => new Color(c.R, c.G, c.B, 0) * k;

		/// <summary>
		/// A line of whole 2 px squares between two points (screen px): runs along its longer way, one box a run, never a turned picture. <paramref name="wide"/> px across.
		/// <paramref name="from"/> and <paramref name="to"/>: which part of it, 0..1; <paramref name="dash"/> and <paramref name="gap"/> px (0: unbroken), <paramref name="march"/> px the dashes have
		/// moved on.
		/// </summary>
		public static void Line(SpriteBatch sb, Vector2 a, Vector2 b, float wide, Color color, float from = 0f, float to = 1f, float dash = 0f, float gap = 0f, float march = 0f) {
			Vector2 d = b - a;
			float length = d.Length();
			if (!(length > 2f) || length > 6000f || to <= from) {
				return;
			}
			bool flat = MathF.Abs(d.X) >= MathF.Abs(d.Y);
			float major = flat ? MathF.Abs(d.X) : MathF.Abs(d.Y);
			float slope = (flat ? d.Y : d.X) / major;
			int sign = Math.Sign(flat ? d.X : d.Y), first = (int)(major * from * 0.5f), last = (int)(major * to * 0.5f);
			float across = Snap(MathF.Max(2f, wide * length / major)), period = dash + gap, stretch = length / major;
			int start = first;
			float at = Snap(first * 2f * slope);
			bool on = On(first);
			for (int k = first + 1; k <= last; k++) {
				float now = Snap(k * 2f * slope);
				bool lit = On(k);
				if (now == at && lit == on && k < last) {
					continue;
				}
				if (on) {
					float u = sign > 0 ? start * 2f : -k * 2f, run = (k - start) * 2f;
					if (flat) {
						Fill(sb, Snap(a.X) + u, Snap(a.Y) + at - Snap(across * 0.5f), run, across, color);
					}
					else {
						Fill(sb, Snap(a.X) + at - Snap(across * 0.5f), Snap(a.Y) + u, across, run, color);
					}
				}
				start = k;
				at = now;
				on = lit;
			}

			bool On(int k) {
				if (period <= 0f) {
					return true;
				}
				float s = (k * 2f * stretch - march) % period;
				return (s < 0f ? s + period : s) < dash;
			}
		}
	}
}
