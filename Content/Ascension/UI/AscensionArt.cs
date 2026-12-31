using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using ReLogic.Graphics;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.UI;
using Terraria.UI.Chat;

namespace Cogpunk.Content.Ascension.UI
{
	/// <summary>
	/// What both windows are drawn with (art/ascension/make_ascension_ui_art.py; clients only): their slabs, the cog ring that turns in their basins, the slots, the button, words; and the power in the basin
	/// (<c>Assets/Effects/AscensionCircle</c>). Everything in UI scale, inside the interface layer's batch, which a light is taken out of and put back into exactly as vanilla begins it (decompiled <c>GameInterfaceLayer.Draw</c>).
	/// </summary>
	internal static class AscensionArt
	{
		public const int RingFrames = 8;

		public static Asset<Texture2D> Window, DisenchantWindow, Ring, DisenchantRing, Runes, Pip, Tab, TabLight, Slot, Socket, Helper, ButtonSheet, HelpSheet;
		private static Asset<Effect> circle;
		private static Asset<Texture2D> noise;

		public static readonly Color Brass = new(223, 185, 78), BrassPale = new(246, 231, 161), BrassDark = new(138, 93, 34), Steam = new(238, 241, 243), Dim = new(170, 176, 190), Error = new(236, 122, 88), Title = new(255, 240, 190);

		public static void Load() {
			const string Dir = "Cogpunk/Content/Ascension/UI/";
			Window = DepthLayers.RequestOptional(Dir + "AscensionWindow");
			DisenchantWindow = DepthLayers.RequestOptional(Dir + "DisenchantWindow");
			Ring = DepthLayers.RequestOptional(Dir + "AscensionRing");
			DisenchantRing = DepthLayers.RequestOptional(Dir + "DisenchantRing");
			Runes = DepthLayers.RequestOptional(Dir + "AscensionRunes");
			Pip = DepthLayers.RequestOptional(Dir + "AscensionPip");
			Tab = DepthLayers.RequestOptional(Dir + "AscensionTab");
			TabLight = DepthLayers.RequestOptional(Dir + "AscensionTabLight");
			Slot = DepthLayers.RequestOptional(Dir + "AscensionSlot");
			Socket = DepthLayers.RequestOptional(Dir + "AscensionSocket");
			Helper = DepthLayers.RequestOptional(Dir + "AscensionHelper");
			ButtonSheet = DepthLayers.RequestOptional(Dir + "AscensionButton");
			HelpSheet = DepthLayers.RequestOptional(Dir + "AscensionHelp");
			noise = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/PlasmaNoise");
			const string Path = "Cogpunk/Assets/Effects/AscensionCircle";
			circle = ModContent.HasAsset(Path) ? ModContent.Request<Effect>(Path) : null;
		}

		public static void Unload() {
			Window = DisenchantWindow = Ring = DisenchantRing = Runes = Pip = Tab = TabLight = Slot = Socket = Helper = ButtonSheet = HelpSheet = noise = null;
			circle = null;
		}

		public static bool Calm => CogpunkClientConfig.Instance?.ReduceFlashing == true;

		public static void Picture(SpriteBatch sb, Asset<Texture2D> art, Rectangle at, Rectangle? part = null, Color? tint = null) {
			if (art?.IsLoaded == true) {
				sb.Draw(art.Value, at, part, tint ?? Color.White);
			}
		}

		/// <summary>The slab, or a plain dark plate if its picture is missing.</summary>
		public static void Slab(SpriteBatch sb, Asset<Texture2D> art, Rectangle at) {
			if (art?.IsLoaded == true) {
				sb.Draw(art.Value, at, Color.White);
			}
			else {
				sb.Draw(TextureAssets.MagicPixel.Value, at, new Color(24, 19, 38));
			}
		}

		/// <summary>The cog ring, so many turns on (a tooth is a step of its few pictures).</summary>
		public static void DrawRing(SpriteBatch sb, Asset<Texture2D> art, Point at, int size, float teeth) {
			int frame = (int)((teeth - MathF.Floor(teeth)) * RingFrames) % RingFrames;
			Picture(sb, art, new Rectangle(at.X, at.Y, size, size), new Rectangle(0, frame * (size + 2), size, size));
		}

		/// <summary>The power in a basin round <paramref name="middle"/>, <paramref name="size"/> px across.</summary>
		public static void Circle(SpriteBatch sb, Vector2 middle, int size, Color color, Color hot, float turn, float work, float flash) {
			if (circle?.IsLoaded != true || noise?.IsLoaded != true) {
				return;
			}
			Effect fx = circle.Value;
			fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly);
			fx.Parameters["uSize"]?.SetValue((float)size);
			fx.Parameters["uColor"]?.SetValue(color.ToVector3());
			fx.Parameters["uHot"]?.SetValue(hot.ToVector3());
			fx.Parameters["uTurn"]?.SetValue(turn);
			fx.Parameters["uWork"]?.SetValue(work);
			fx.Parameters["uFlash"]?.SetValue(flash);
			fx.Parameters["uCalm"]?.SetValue(Calm ? 1f : 0f);
			sb.End();
			try {
				sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, RasterizerState.CullNone, fx, Main.UIScaleMatrix);
				Main.graphics.GraphicsDevice.Textures[1] = noise.Value;
				Main.graphics.GraphicsDevice.SamplerStates[1] = SamplerState.PointWrap;
				sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle((int)middle.X - size / 2, (int)middle.Y - size / 2, size, size), null, Color.White);      // the whole of it: the shader reads 0 to 1 across it
			}
			finally {
				sb.End();
				Back(sb);
			}
		}

		/// <summary>A light so strong: the glowing batch multiplies by alpha, so that stays whole.</summary>
		public static Color Lit(Color color, float strong) => new((byte)(color.R * strong), (byte)(color.G * strong), (byte)(color.B * strong), (byte)255);

		/// <summary>The batch's blending for what glows, and back.</summary>
		public static void Glowing(SpriteBatch sb) {
			sb.End();
			sb.Begin(SpriteSortMode.Deferred, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, RasterizerState.CullNone, null, Main.UIScaleMatrix);
		}

		public static void GlowDone(SpriteBatch sb) {
			sb.End();
			Back(sb);
		}

		/// <summary>As vanilla begins an interface layer in UI scale.</summary>
		private static void Back(SpriteBatch sb) => sb.Begin(SpriteSortMode.Deferred, null, null, null, null, null, Main.UIScaleMatrix);

		public static void Text(SpriteBatch sb, string text, Vector2 at, Color color, float scale, bool centred = false) {
			if (string.IsNullOrEmpty(text)) {
				return;
			}
			DynamicSpriteFont font = FontAssets.MouseText.Value;
			if (centred) {
				at.X -= font.MeasureString(text).X * scale * 0.5f;
			}
			at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
			Vector2 size = new(scale);
			foreach (Vector2 way in ChatManager.ShadowDirections) {
				sb.DrawString(font, text, at + way * 2f, new Color(0, 0, 0, (int)color.A), 0f, Vector2.Zero, size, SpriteEffects.None, 0f);      // as ChatManager does it, which takes every text apart again each time to look for tags in it
			}
			sb.DrawString(font, text, at, color, 0f, Vector2.Zero, size, SpriteEffects.None, 0f);
		}

		public static float Wide(string text, float scale) => FontAssets.MouseText.Value.MeasureString(text).X * scale;

		/// <summary>Smaller if it wouldn't fit.</summary>
		public static float Fit(string text, float scale, float room) {
			float wide = Wide(text, scale);
			return wide > room ? scale * room / wide : scale;
		}

		/// <summary>In lines no wider than <paramref name="room"/> px.</summary>
		public static string[] Wrapped(string text, float room, float scale) => Main.dedServ ? new[] { text } : FontAssets.MouseText.Value.CreateWrappedText(text, room / scale).Split('\n');      // the test server has no fonts

		/// <summary>Such lines under each other, closer than the font's own.</summary>
		public static void Paragraph(SpriteBatch sb, string[] lines, Vector2 at, Color color, float scale, float step) {
			for (int k = 0; k < lines.Length; k++) {
				Text(sb, lines[k], at + new Vector2(0f, k * step), color, scale);
			}
		}

		public static bool Over(Rectangle r) => r.Contains(Main.mouseX, Main.mouseY);

		/// <summary>A left click that began on this very frame; whoever takes it has it alone.</summary>
		public static bool Click() {
			if (!Main.mouseLeft || !Main.mouseLeftRelease) {
				return false;
			}
			Main.mouseLeftRelease = false;
			return true;
		}

		/// <summary>True on the frame it is pressed.</summary>
		public static bool Button(SpriteBatch sb, Rectangle at, string label, bool enabled, Color? lit = null) {
			bool over = Over(at), hover = enabled && over;
			if (over) {
				Main.LocalPlayer.mouseInterface = true;
			}
			Picture(sb, ButtonSheet, at, new Rectangle(0, (enabled ? hover ? 1 : 0 : 2) * 34, 168, 32));
			Color color = enabled ? hover ? Color.White : lit ?? BrassPale : new Color(120, 104, 84);
			float scale = Fit(label, 0.9f, at.Width - 48);
			Text(sb, label, new Vector2(at.Center.X, at.Center.Y - 10f * scale / 0.9f), color, scale, centred: true);
			return hover && Click();
		}

		/// <summary>An item's icon in a slot, and its tooltip when pointed at.</summary>
		public static void Icon(SpriteBatch sb, ref Item item, Rectangle at, float room, bool hover) {
			if (item.IsAir) {
				return;
			}
			ItemSlot.DrawItemIcon(item, ItemSlot.Context.PrefixItem, sb, at.Center.ToVector2(), 1f, room, Color.White);
			if (hover) {
				ItemSlot.MouseHover(ref item, ItemSlot.Context.PrefixItem);
			}
		}

		/// <summary>A picture of an item nobody has here: what a tab works with, or nothing yet.</summary>
		public static void Shade(SpriteBatch sb, int type, Vector2 at, float room, float strength) {
			if (ContentSamples.ItemsByType.TryGetValue(type, out Item sample)) {
				Main.instance.LoadItem(type);
				ItemSlot.DrawItemIcon(sample, ItemSlot.Context.PrefixItem, sb, at, 1f, room, Color.White * strength);
			}
		}
	}

	/// <summary>
	/// The sparks of a window: a fixed number of them, moved once a tick and drawn as pixels of light on its 2 px grid. Some are drawn in to a point, some fly from it.
	/// </summary>
	internal sealed class Sparks
	{
		private struct Spark
		{
			public Vector2 At, Way, To;
			public float Age, Life, Size;
			public bool Home;
			public Color Color;
		}

		private readonly Spark[] all = new Spark[96];
		private int next;

		public void Clear() => Array.Clear(all);

		private ref Spark New() {
			next = (next + 1) % all.Length;
			return ref all[next];
		}

		/// <summary>One that is drawn from somewhere to a point, in a bow.</summary>
		public void Draw(Vector2 from, Vector2 to, Color color, float life) {
			ref Spark s = ref New();
			Vector2 way = to - from;
			s = new Spark { At = from, To = to, Way = new Vector2(-way.Y, way.X).SafeNormalize(Vector2.UnitY) * Main.rand.NextFloat(-3.4f, 3.4f), Life = life, Size = Main.rand.NextBool(3) ? 4f : 2f, Home = true, Color = color };
		}

		/// <summary>So many that fly from a point.</summary>
		public void Burst(Vector2 from, int count, Color color, float speed, float life, float lift = 0f) {
			for (int k = 0; k < count; k++) {
				ref Spark s = ref New();
				s = new Spark { At = from, Way = Main.rand.NextVector2CircularEdge(1f, 1f) * Main.rand.NextFloat(0.25f, 1f) * speed - new Vector2(0f, lift), Life = life * Main.rand.NextFloat(0.6f, 1.2f), Size = Main.rand.NextBool(3) ? 4f : 2f, Color = color };
			}
		}

		public void Tick() {
			for (int k = 0; k < all.Length; k++) {
				ref Spark s = ref all[k];
				if (s.Life <= 0f) {
					continue;
				}
				if (++s.Age >= s.Life) {
					s.Life = 0f;
					continue;
				}
				if (s.Home) {
					float left = Math.Max(1f, s.Life - s.Age);
					s.At += (s.To - s.At) / left + s.Way * (left / s.Life);
					s.Way *= 0.96f;
				}
				else {
					s.At += s.Way;
					s.Way = s.Way * 0.95f + new Vector2(0f, 0.03f);
				}
			}
		}

		/// <summary>Inside a glowing batch.</summary>
		public void Show(SpriteBatch sb, Vector2 origin) {
			Texture2D dot = TextureAssets.MagicPixel.Value;
			for (int k = 0; k < all.Length; k++) {
				ref Spark s = ref all[k];
				if (s.Life <= 0f) {
					continue;
				}
				float strong = MathHelper.Clamp((s.Life - s.Age) / (s.Life * 0.4f), 0f, 1f);
				Vector2 at = origin + s.At;
				Rectangle r = new((int)MathF.Round(at.X * 0.5f) * 2, (int)MathF.Round(at.Y * 0.5f) * 2, (int)s.Size, (int)s.Size);
				sb.Draw(dot, r, new Rectangle(0, 0, 1, 1), AscensionArt.Lit(s.Color, strong));
				r.Inflate(2, 2);
				sb.Draw(dot, r, new Rectangle(0, 0, 1, 1), AscensionArt.Lit(s.Color, strong * 0.22f));
			}
		}
	}
}
