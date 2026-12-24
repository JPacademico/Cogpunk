using System.Text;
using Cogpunk.Content.Research;
using Terraria;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// The Ghedalari script. Every <see cref="Word"/> has a rune (abstract strokes: what the Fundamental Stones and
	/// the Last Ghedalari show) and a pictogram (what a translation shows), both in <c>GhedalariGlyphs.png</c>. The
	/// stones' sigils (fleur, sun, mountain, cross, wave) are the first five glyphs of <c>FundamentalRunes.png</c>
	/// and name the stones.
	/// </summary>
	public static class GhedalariScript
	{
		public enum Word : byte { Dot, Rod, Arrow, Lake, Bee, Ghedalari, One, Many, Not, You, Eat, Happy, Gold, Stone, Sleep, Sun, Worm }

		public const int WordCount = 17;
		public const int CellW = 18, CellH = 22, StrideX = 20, StrideY = 24;   // game px in GhedalariGlyphs.png
		public const int SigilW = 14, SigilH = 18, SigilStride = 16;            // FundamentalRunes.png
		public const string Sheet = "Cogpunk/Content/Secrets/GhedalariGlyphs";

		/// <summary>The words each stone shows after its sigil, by stone (its style).</summary>
		public static readonly Word[][] Inscriptions = {
			new[] { Word.Dot, Word.Dot, Word.Dot },
			new[] { Word.Rod, Word.Arrow, Word.Lake, Word.Bee },
			new[] { Word.Stone, Word.Sleep },                              // the ruins' stone: to come
			new[] { Word.Stone, Word.Sleep },                              // the fourth stone: to come
			new[] { Word.One, Word.Worm, Word.Arrow, Word.Stone },         // the grotto's (0.61.0): one (truffle) worm to the stone
		};

		/// <summary>The research node that translates stone <paramref name="stone"/> (its sigil in the Mystery of the Past).</summary>
		public static string SigilNode(int stone) => stone switch {
			FundamentalStones.TarPit => ResearchNodes.SigilFleur,
			FundamentalStones.Westworld => ResearchNodes.SigilSun,
			FundamentalStones.Ruins => ResearchNodes.SigilMountain,
			3 => ResearchNodes.SigilCross,
			4 => ResearchNodes.SigilWave,
			_ => null,
		};

		/// <summary>The player has researched the stone's sigil node: its words show as pictograms.</summary>
		public static bool Translated(Player player, int stone) {
			string node = SigilNode(stone);
			return node != null && player != null && player.GetModPlayer<ResearchPlayer>().Has(node);
		}

		/// <summary>The player has seen <paramref name="word"/> translated on a stone.</summary>
		public static bool Knows(Player player, Word word) {
			for (int k = 0; k < Inscriptions.Length; k++) {
				if (!Translated(player, k)) {
					continue;
				}
				foreach (Word w in Inscriptions[k]) {
					if (w == word) {
						return true;
					}
				}
			}
			return false;
		}

		// the Last Ghedalari's phrases: words, sigils (Sigil + the stone) and gaps

		public const short Gap = -1;                    // a space between words (where a line may break)
		public const short Sigil = 100;                 // Sigil + k: stone k's sigil (its name)
		public const int GoldDialogueIndex = 1;

		private static short W(Word w) => (short)w;

		// The first three lines describe his youth, Ghedalar gold, and how his people trained with spears and spirit magic.
		public static readonly short[][] Phrases = {
			new[] { W(Word.Ghedalari), W(Word.One), Gap, W(Word.Dot), Gap, W(Word.Many), W(Word.Not) },
			new[] { W(Word.Ghedalari), W(Word.Gold), Gap, W(Word.Stone), Gap, W(Word.Arrow), Gap, W(Word.Dot), Gap, W(Word.Gold), W(Word.Not) },
			new[] { W(Word.Ghedalari), W(Word.Many), Gap, W(Word.Rod), W(Word.Arrow), Gap, W(Word.Sun), Gap, W(Word.Dot), Gap, W(Word.One) },
			new[] { W(Word.Stone), Gap, W(Word.Sleep), Gap, W(Word.Dot), Gap, W(Word.Stone), Gap, W(Word.Not), W(Word.Eat) },
			new[] { (short)(Sigil + FundamentalStones.Westworld), W(Word.Stone), Gap, W(Word.Sleep), Gap, W(Word.Dot), Gap, W(Word.You),
				Gap, W(Word.Rod), Gap, W(Word.Arrow), Gap, W(Word.Lake), W(Word.Bee) },
			new[] { (short)(Sigil + FundamentalStones.Westworld), Gap, W(Word.Arrow), Gap, (short)(Sigil + FundamentalStones.TarPit), Gap,
				W(Word.Arrow), Gap, (short)(Sigil + FundamentalStones.Ruins), Gap, W(Word.Arrow), Gap, (short)(Sigil + 3), Gap,
				W(Word.Arrow), Gap, (short)(Sigil + 4) },
		};

		public static readonly short[] WitchDoctorPhrase = { W(Word.Many), W(Word.You), Gap, W(Word.Arrow), Gap, W(Word.One),
			W(Word.Ghedalari), Gap, W(Word.Happy) };

		public static readonly short[] DryadPhrase = { W(Word.Stone), Gap, W(Word.Many), W(Word.Sun), Gap, W(Word.Dot), Gap,
			W(Word.Ghedalari), Gap, W(Word.One) };

		public static readonly short[] GoldRewardPhrase = { W(Word.Ghedalari), W(Word.Gold), Gap, W(Word.One), Gap,
			W(Word.Arrow), W(Word.You), Gap, W(Word.Happy) };

		/// <summary>A phrase as chat text: <c>[ghd:N]</c> runes, <c>[ghd/s:K]</c> sigils, spaces at the gaps.</summary>
		public static string ChatTag(short[] phrase) {
			StringBuilder sb = new(phrase.Length * 9);
			foreach (short t in phrase) {
				if (t == Gap) {
					sb.Append(' ');
				}
				else if (t >= Sigil) {
					sb.Append("[").Append(GhedalariTagHandler.Tag).Append("/s:").Append(t - Sigil).Append(']');
				}
				else {
					sb.Append("[").Append(GhedalariTagHandler.Tag).Append(':').Append(t).Append(']');
				}
			}
			return sb.ToString();
		}
	}
}
