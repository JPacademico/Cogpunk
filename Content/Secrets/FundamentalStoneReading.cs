using System;
using System.Collections.Generic;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// Reading a <see cref="FundamentalStoneTile"/>: a dark panel opens over the stone and its verse (<see
	/// cref="GhedalariScript.Verses"/>) lights up word after word (<see cref="RevealTicks"/> apart); it stays
	/// <see cref="HoldTicks"/> ticks, or until the reader walks more than <see cref="CloseRange"/> from the stone,
	/// reads another, or right-clicks it again, then fades.
	/// <para><b>What the reader knows</b>: the runes always show, pale blue like the cuts in the slate (0.78.0: they have to, to be matched with what the Last Ghedalari
	/// recites; until then a translation took their place). Under each rune whose meaning the reader has learned (<see cref="GhedalariScript.Knows"/>: the stone's sigil
	/// researched in the Mystery of the Past, or the word explained by the Last Ghedalari) stands its picture.</para>
	/// <para>The game's fonts can't draw runes, so the glyphs are pixel art (<c>GhedalariGlyphs.png</c>: runes on
	/// its first row, pictograms on its second). Drawn in world space (<see cref="InterfaceScaleType.Game"/>) just
	/// before vanilla's mouse text.</para>
	/// </summary>
	public sealed class FundamentalStoneReading : ModSystem
	{
		public const int RevealTicks = 5, HoldTicks = 900, FadeInTicks = 12, FadeOutTicks = 30;
		public const float CloseRange = 16f * 16f;
		private const int GlyphGap = 4, WordGap = 10, RowGap = 6, Padding = 12, Lift = 10, MostWords = 24;

		private static Asset<Texture2D> glyphs;
		private static LegacyGameInterfaceLayer layer;
		private static int style = -1, age, closing;
		private static Vector2 anchor;
		// the open verse, laid out as it is opened: its words, where each stands, which of them the reader knows
		private static readonly int[] words = new int[MostWords], places = new int[MostWords];
		private static readonly bool[] known = new bool[MostWords];
		private static int count, wide;
		private static bool anyKnown;

		public override void Load() {
			glyphs = DepthLayers.RequestOptional(GhedalariScript.Sheet);
			layer = new LegacyGameInterfaceLayer("Cogpunk: Fundamental Stone", Draw, InterfaceScaleType.Game);
		}

		public override void Unload() {
			glyphs = null;
			layer = null;
			style = -1;
		}

		public override void ClearWorld() {
			style = -1;
			FundamentalStoneTile.ResetShields();
		}

		/// <summary>The reader's client: show <paramref name="stone"/>'s verse over <paramref name="topCentre"/> (world px);
		/// the same stone read again closes it.</summary>
		public static void Open(int stone, Vector2 topCentre) {
			if (Main.dedServ) {
				return;
			}
			if (style == stone && closing == 0 && Vector2.DistanceSquared(anchor, topCentre) < 4f) {
				closing = 1;                                       // read again: fade out
				return;
			}
			style = Math.Clamp(stone, 0, FundamentalStones.Count - 1);
			LayOut(GhedalariScript.Verses[style], GhedalariScript.Translated(Main.LocalPlayer, style));
			Main.LocalPlayer.GetModPlayer<Content.Research.ResearchPlayer>().Grant(Content.Research.KnowledgeTasks.Stone(style));
			anchor = topCentre;
			age = 0;
			closing = 0;
			SoundEngine.PlaySound(SoundID.Item4 with { Pitch = -0.45f, Volume = 0.55f }, topCentre);
			if (CogpunkClientConfig.RollEffect()) {
				for (int k = 0; k < 10; k++) {
					if (SafeSpawn.TryNewDust(topCentre + new Vector2(-28f, 8f), 56, 72, DustID.GemSapphire, out Dust d)) {
						d.noGravity = true;
						d.velocity = new Vector2(0f, -Main.rand.NextFloat(0.6f, 1.6f));
						d.scale = 0.9f;
					}
				}
			}
		}

		private static void LayOut(short[] verse, bool translated) {
			count = wide = 0;
			anyKnown = false;
			int x = 0;
			foreach (short t in verse) {
				if (t < 0) {
					x += WordGap;
					continue;
				}
				if (t >= GhedalariScript.WordCount || count >= MostWords) {
					continue;
				}
				GhedalariScript.Word word = (GhedalariScript.Word)t;
				words[count] = t;
				places[count] = x;
				known[count] = word != GhedalariScript.Word.Dot && (translated || GhedalariScript.Knows(Main.LocalPlayer, word));
				anyKnown |= known[count];
				count++;
				x += GhedalariScript.CellW + GlyphGap;
			}
			wide = Math.Max(0, x - GlyphGap);
		}

		public override void PostUpdateEverything() {
			if (style < 0 || Main.dedServ) {
				return;
			}
			age++;
			Player reader = Main.LocalPlayer;
			if (closing == 0 && (age >= HoldTicks || !reader.active || reader.dead || Vector2.DistanceSquared(reader.Center, anchor) > CloseRange * CloseRange)) {
				closing = 1;
			}
			if (closing > 0 && ++closing > FadeOutTicks) {
				style = -1;
			}
		}

		public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers) {
			if (layer == null) {
				return;
			}
			int index = layers.FindIndex(static l => l.Name == "Vanilla: Mouse Text");
			layers.Insert(index < 0 ? layers.Count : index, layer);
		}

		private static bool Draw() {
			if (style < 0 || count == 0 || glyphs?.IsLoaded != true) {
				return true;
			}
			float alpha = Math.Min(1f, age / (float)FadeInTicks) * (closing > 0 ? 1f - closing / (float)FadeOutTicks : 1f);
			if (alpha <= 0f) {
				return true;
			}
			int width = wide + Padding * 2, height = GhedalariScript.CellH * (anyKnown ? 2 : 1) + (anyKnown ? RowGap : 0) + Padding * 2;
			Vector2 centre = anchor - Main.screenPosition;
			Rectangle panel = new((int)(centre.X - width / 2f), (int)(centre.Y - Lift - height), width, height);
			SpriteBatch sb = Main.spriteBatch;
			Utils.DrawInvBG(sb, panel, new Color(14, 20, 46) * (0.9f * alpha));
			Texture2D sheet = glyphs.Value;
			float breath = FundamentalStoneTile.Breath(style);          // the runes breathe with the stone
			for (int k = 0; k < count; k++) {
				float shown = Math.Min(1f, (age - FadeInTicks / 2 - k * RevealTicks) / (float)RevealTicks);
				if (shown <= 0f) {
					break;                                         // the next words aren't lit yet
				}
				Rectangle source = new(words[k] * GhedalariScript.StrideX, 0, GhedalariScript.CellW, GhedalariScript.CellH);
				if (source.Right > sheet.Width || source.Bottom + GhedalariScript.StrideY > sheet.Height) {
					continue;
				}
				Vector2 at = new(panel.X + Padding + places[k], panel.Y + Padding);
				sb.Draw(sheet, at, source, Color.White * (alpha * shown * breath));
				if (known[k]) {
					source.Y += GhedalariScript.StrideY;
					sb.Draw(sheet, at + new Vector2(0f, GhedalariScript.CellH + RowGap), source, Color.White * (alpha * shown));
				}
			}
			return true;
		}
	}
}
