using System;
using System.Globalization;
using System.Text;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>How a bolt of <see cref="LightningFx.Arc"/> looks.</summary>
	public struct ArcLook
	{
		/// <summary>px it strays from its line, half its white heart, how far its light reaches.</summary>
		public float Sway, Wide, Glow;
		public int Strands;
		/// <summary>0..1: forks; how far it has come; how much of it is still lit behind its front (1: all).</summary>
		public float Forks, Front, Tail;
		public float Power, Seed;
		public Color Hue, Core;

		public static ArcLook Of(Color hue, float power, float seed) => new() { Sway = 16f, Wide = 1.5f, Glow = 15f, Strands = 2, Forks = 0.7f, Front = 1f, Tail = 1f, Power = power, Seed = seed, Hue = hue,
			Core = new Color(236, 252, 255) };
	}

	/// <summary>
	/// Lightning from one place to another, drawn by a shader (0.88.0 for the Lethal Learning Mechanism: his net, his gates, the current in his tentacles; the engine's since 0.99.0, when the data center's Tesla coils got it too: <c>Assets/Effects/MindArc</c>), and his
	/// beam (<c>Assets/Effects/MindBeam</c>, in any direction). Each is a box on the screen that holds the line; the shader works out every 2 px square in it, so nothing of it is ever turned.
	/// <para>Bolts come many at a time: <see cref="Open"/>, one <see cref="Arc"/> after another, <see cref="Shut"/>: one change of the game's batch for all of them, which is put back as it was (decompiled
	/// <c>Main.DoDraw</c>). Without the shaders (a missing file, an old machine) plain lines are drawn instead.</para>
	/// <para>The test bed has no screen: it gives a <see cref="Tape"/> on which the same calls are written down, and tools/fx-bench lays them.</para>
	/// </summary>
	public sealed class LightningFx : ModSystem
	{
		private const string Folder = "Cogpunk/Assets/Effects/";
		private static Asset<Effect> arc, beam;
		private static Asset<Texture2D> noise;
		private static bool open, broken;
		private static SamplerState before;

		/// <summary>The test bed's: every box is written here instead of being drawn.</summary>
		public static StringBuilder Tape;

		private static bool Calm => CogpunkClientConfig.Instance?.ReduceFlashing == true;
		/// <summary>Seconds, for whatever moves in them.</summary>
		public static float Clock => Main.GameUpdateCount % 36000u / 60f;

		private static bool Ready => !broken && arc?.IsLoaded == true && beam?.IsLoaded == true && noise?.IsLoaded == true;

		public override void Load() {
			if (Main.dedServ || !ModContent.HasAsset(Folder + "MindArc") || !ModContent.HasAsset(Folder + "MindBeam")) {
				return;
			}
			arc = ModContent.Request<Effect>(Folder + "MindArc");
			beam = ModContent.Request<Effect>(Folder + "MindBeam");
			noise = DepthLayers.RequestOptional(Folder + "PlasmaNoise");
		}

		public override void Unload() {
			arc = beam = null;
			noise = null;
			before = null;
			Tape = null;
			open = broken = false;
		}

		// --- lightning ---

		/// <summary>From the game's own batch: bolts follow, until <see cref="Shut"/>. False: there is nothing to draw them with.</summary>
		public static bool Open(SpriteBatch sb) {
			if (open || Tape == null && !Ready) {
				return false;
			}
			if (Tape != null) {
				return open = true;
			}
			sb.End();
			try {
				Begin(sb, arc.Value, "Arc", BlendState.Additive);
			}
			catch (Exception e) {
				GiveUp(sb, e);
				return false;
			}
			return open = true;
		}

		/// <summary>Something is wrong with the shaders: the game's batch as it was, and plain lines from now on.</summary>
		private static void GiveUp(SpriteBatch sb, Exception e) {
			broken = true;
			SafeLog.Error("LightningFx", e);
			Restore(sb);
		}

		public static void Shut(SpriteBatch sb) {
			if (!open) {
				return;
			}
			open = false;
			if (Tape == null) {
				sb.End();
				Restore(sb);
			}
		}

		private static void Begin(SpriteBatch sb, Effect fx, string technique, BlendState blend) {
			GraphicsDevice device = Main.instance.GraphicsDevice;
			before = device.SamplerStates[1];
			device.Textures[1] = noise.Value;
			device.SamplerStates[1] = SamplerState.LinearWrap;
			fx.CurrentTechnique = fx.Techniques[technique];
			sb.Begin(SpriteSortMode.Immediate, blend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx, Main.GameViewMatrix.TransformationMatrix);
		}

		private static void Restore(SpriteBatch sb) {
			GraphicsDevice device = Main.instance.GraphicsDevice;
			device.Textures[1] = null;
			device.SamplerStates[1] = before ?? SamplerState.LinearClamp;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
		}

		/// <summary>One bolt from <paramref name="a"/> to <paramref name="b"/> (screen px), between <see cref="Open"/> and <see cref="Shut"/>.</summary>
		public static void Arc(SpriteBatch sb, Vector2 a, Vector2 b, in ArcLook look) {
			float margin = look.Sway + look.Glow * 2.6f + (look.Forks > 0f ? 46f : 12f);
			if (!open || look.Power <= 0.01f || !Box(a, b, margin, out Rectangle box)) {
				return;
			}
			Vector2 corner = new(box.X, box.Y), from = a - corner, to = b - corner;
			if (Tape != null) {
				Note("MindArc", "Arc", "add", box, F("uFrom", from), F("uTo", to), F("uTime", Clock), F("uSeed", look.Seed), F("uSway", look.Sway), F("uWide", look.Wide), F("uGlow", look.Glow), F("uStrands", look.Strands),
					F("uForks", look.Forks), F("uFront", look.Front), F("uTail", look.Tail), F("uPower", look.Power), F("uCalm", 0f), F("uHue", look.Hue), F("uCore", look.Core));
				return;
			}
			EffectParameterCollection p = arc.Value.Parameters;
			p["uQuad"]?.SetValue(new Vector2(box.Width, box.Height));
			p["uFrom"]?.SetValue(from);
			p["uTo"]?.SetValue(to);
			p["uTime"]?.SetValue(Clock);
			p["uSeed"]?.SetValue(look.Seed);
			p["uSway"]?.SetValue(look.Sway);
			p["uWide"]?.SetValue(look.Wide);
			p["uGlow"]?.SetValue(look.Glow);
			p["uStrands"]?.SetValue((float)look.Strands);
			p["uForks"]?.SetValue(look.Forks);
			p["uFront"]?.SetValue(look.Front);
			p["uTail"]?.SetValue(look.Tail);
			p["uPower"]?.SetValue(look.Power);
			p["uCalm"]?.SetValue(Calm ? 1f : 0f);
			p["uHue"]?.SetValue(look.Hue.ToVector3());
			p["uCore"]?.SetValue(look.Core.ToVector3());
			sb.Draw(TextureAssets.MagicPixel.Value, box, Color.White);              // all of the texture: the shader reads its coordinates
		}

		// --- the beam ---

		/// <summary>His beam from <paramref name="eye"/> (screen px) along <paramref name="heading"/>; <paramref name="half"/> half its width, px; <paramref name="open"/> 0 shut to 1 open. By itself, from the
		/// game's own batch. False: there is nothing to draw it with.</summary>
		public static bool Beam(SpriteBatch sb, Vector2 eye, Vector2 heading, float reach, float half, float open, float seed) {
			if (Tape == null && !Ready) {
				return false;
			}
			if (open <= 0.02f || !Box(eye, eye + heading * reach, half * 2f + 74f, out Rectangle box)) {
				return true;
			}
			Vector2 from = eye - new Vector2(box.X, box.Y);
			if (Tape != null) {
				foreach ((string technique, string blend) in new[] { ("MindBeam", "alpha"), ("MindBeamLight", "add") }) {
					Note("MindBeam", technique, blend, box, F("uFrom", from), F("uDir", heading), F("uReach", reach), F("uHalf", half), F("uOpen", open), F("uTime", Clock), F("uSeed", seed), F("uCalm", 0f));
				}
				return true;
			}
			EffectParameterCollection p = beam.Value.Parameters;
			p["uQuad"]?.SetValue(new Vector2(box.Width, box.Height));
			p["uFrom"]?.SetValue(from);
			p["uDir"]?.SetValue(heading);
			p["uReach"]?.SetValue(reach);
			p["uHalf"]?.SetValue(half);
			p["uOpen"]?.SetValue(open);
			p["uTime"]?.SetValue(Clock);
			p["uSeed"]?.SetValue(seed);
			p["uCalm"]?.SetValue(Calm ? 1f : 0f);
			sb.End();
			bool begun = false;
			try {
				for (int k = 0; k < 2; k++) {
					Begin(sb, beam.Value, k == 0 ? "MindBeam" : "MindBeamLight", k == 0 ? BlendState.AlphaBlend : BlendState.Additive);
					begun = true;
					sb.Draw(TextureAssets.MagicPixel.Value, box, Color.White);
					sb.End();
					begun = false;
				}
			}
			catch (Exception e) {
				if (begun) {
					sb.End();
				}
				GiveUp(sb, e);
				return false;
			}
			Restore(sb);
			return true;
		}

		// --- the box ---

		/// <summary>The part of the screen a line and its light are on, on even px; false: none of it.</summary>
		private static bool Box(Vector2 a, Vector2 b, float margin, out Rectangle box) {
			box = Rectangle.Empty;
			if (!float.IsFinite(a.X + a.Y + b.X + b.Y)) {
				return false;
			}
			float left = Math.Max(Math.Min(a.X, b.X) - margin, -60f), right = Math.Min(Math.Max(a.X, b.X) + margin, Main.screenWidth + 60f);
			float top = Math.Max(Math.Min(a.Y, b.Y) - margin, -60f), low = Math.Min(Math.Max(a.Y, b.Y) + margin, Main.screenHeight + 60f);
			int x = (int)MathF.Floor(left * 0.5f) * 2, y = (int)MathF.Floor(top * 0.5f) * 2, w = (int)MathF.Ceiling((right - x) * 0.5f) * 2, h = (int)MathF.Ceiling((low - y) * 0.5f) * 2;
			if (w < 4 || h < 4 || w > 8000 || h > 8000) {
				return false;
			}
			box = new Rectangle(x, y, w, h);
			return true;
		}

		private static string F(string name, float v) => name + "=" + v.ToString("0.#####", CultureInfo.InvariantCulture);

		private static string F(string name, Vector2 v) => F(name, v.X) + "," + v.Y.ToString("0.#####", CultureInfo.InvariantCulture);

		private static string F(string name, Color c) => string.Format(CultureInfo.InvariantCulture, "{0}={1:0.###},{2:0.###},{3:0.###}", name, c.R / 255f, c.G / 255f, c.B / 255f);

		private static void Note(string file, string technique, string blend, Rectangle box, params string[] numbers) {
			Tape.Append("Q\t").Append(file).Append('\t').Append(technique).Append('\t').Append(blend).Append('\t').Append(box.X).Append('\t').Append(box.Y).Append('\t').Append(box.Width).Append('\t').Append(box.Height)
				.Append("\tuQuad=").Append(box.Width).Append(',').Append(box.Height);
			foreach (string s in numbers) {
				Tape.Append('\t').Append(s);
			}
			Tape.Append('\n');
		}
	}
}
