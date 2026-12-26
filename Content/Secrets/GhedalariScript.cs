using System.Text;
using Cogpunk.Content.Research;
using Terraria;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// The Ghedalari script. Every <see cref="Word"/> has a rune (abstract strokes: what the Fundamental Stones and
	/// the Last Ghedalari show) and a pictogram (what it means), both in <c>GhedalariGlyphs.png</c>. The
	/// stones' sigils (fleur, sun, mountain, cross, wave) are the first five glyphs of <c>FundamentalRunes.png</c>
	/// and name the stones.
	/// <para><b>The poem</b> (0.78.0, user: "create a Ghedalari poem about tragedy each stone should now give a part of the poem (in runes), to complete it the player has
	/// to activate all 5 stones in order ... The last ghedalari npc should recite the full poem in one of his dialogs. The objective is for the player to learn rune
	/// meaning and deciphre to figure the order or manage to conect the last ghedalari recitation with the stones poem pieces and figure out"): five verses, one a
	/// stone (<see cref="Verses"/>), told in the order of <see cref="FundamentalStoneAwakening.Order"/>. Each follows from the one before: a happy people under the sun;
	/// they sing a stone awake; it eats the sun; their tears are a lake, and the lake takes them; one is left, and sings. No verse begins with the word another
	/// ends on, and nothing on a stone says which it is: the order is in the meaning, or in his mouth.</para>
	/// <para>A word is known to a player who has translated a stone that says it, or has seen him explain it to somebody (<see cref="GhedalariWords"/>).</para>
	/// </summary>
	public static class GhedalariScript
	{
		public enum Word : byte { Dot, Rod, Arrow, Lake, Bee, Ghedalari, One, Many, Not, You, Eat, Happy, Gold, Stone, Sleep, Sun, Worm, Song, Tear, Night }

		public const int WordCount = 20;
		public const int CellW = 18, CellH = 22, StrideX = 20, StrideY = 24;   // game px in GhedalariGlyphs.png
		public const int SigilW = 14, SigilH = 18, SigilStride = 16;            // FundamentalRunes.png
		public const string Sheet = "Cogpunk/Content/Secrets/GhedalariGlyphs";

		public const short Gap = -1;                    // a space between words (where a line may break)
		public const short Sigil = 100;                 // Sigil + k: stone k's sigil (its name)

		private static short W(Word w) => (short)w;

		/// <summary>The poem's verses, by stone (its style).</summary>
		public static readonly short[][] Verses = {
			// the fleur's: "Many songs to the stone. The stone sleeps no more."
			new[] { W(Word.Many), W(Word.Song), Gap, W(Word.Arrow), Gap, W(Word.Stone), Gap, W(Word.Dot), Gap, W(Word.Stone), Gap, W(Word.Not), W(Word.Sleep) },
			// the sun's: "The sun. Golden stone. Many Ghedalari, happy."
			new[] { W(Word.Sun), Gap, W(Word.Dot), Gap, W(Word.Gold), W(Word.Stone), Gap, W(Word.Dot), Gap, W(Word.Many), W(Word.Ghedalari), Gap, W(Word.Happy) },
			// the mountain's: "The stone ate the sun. The night ate the joy."
			new[] { W(Word.Stone), Gap, W(Word.Eat), W(Word.Sun), Gap, W(Word.Dot), Gap, W(Word.Night), Gap, W(Word.Eat), W(Word.Happy) },
			// the cross's: "Many tears, and then a lake. The lake ate the Ghedalari."
			new[] { W(Word.Many), W(Word.Tear), Gap, W(Word.Arrow), Gap, W(Word.Lake), Gap, W(Word.Dot), Gap, W(Word.Lake), Gap, W(Word.Eat), W(Word.Ghedalari) },
			// the wave's: "Many sleep in the lake. One does not sleep. One song."
			new[] { W(Word.Many), Gap, W(Word.Sleep), W(Word.Lake), Gap, W(Word.Dot), Gap, W(Word.One), Gap, W(Word.Not), W(Word.Sleep), Gap, W(Word.Dot), Gap, W(Word.One), W(Word.Song) },
		};

		/// <summary>The research node that translates stone <paramref name="stone"/> (its sigil in the Mystery of the Past).</summary>
		public static string SigilNode(int stone) => stone switch {
			FundamentalStones.Fleur => ResearchNodes.SigilFleur,
			FundamentalStones.Westworld => ResearchNodes.SigilSun,
			FundamentalStones.Ruins => ResearchNodes.SigilMountain,
			FundamentalStones.Cross => ResearchNodes.SigilCross,
			FundamentalStones.Grotto => ResearchNodes.SigilWave,
			_ => null,
		};

		/// <summary>The player has researched the stone's sigil node: its words' pictograms show under its runes.</summary>
		public static bool Translated(Player player, int stone) {
			string node = SigilNode(stone);
			return node != null && player != null && player.GetModPlayer<ResearchPlayer>().Has(node);
		}

		/// <summary>The player knows what <paramref name="word"/> means: he has explained it in front of them, or a stone they have translated says it.</summary>
		public static bool Knows(Player player, Word word) {
			if (player == null) {
				return false;
			}
			if (word == Word.Dot || player.GetModPlayer<GhedalariWords>().Has(word)) {
				return true;
			}
			for (int k = 0; k < Verses.Length; k++) {
				if (!Translated(player, k)) {
					continue;
				}
				foreach (short w in Verses[k]) {
					if (w == (short)word) {
						return true;
					}
				}
			}
			return false;
		}

		// the Last Ghedalari's phrases: words, sigils (Sigil + the stone) and gaps

		public const int GoldDialogueIndex = 1;

		// The first three lines describe his youth, Ghedalar gold, and how his people trained with spears and spirit magic. The next two are of the stones: they sleep until
		// somebody goes to them; and a song goes through them, one stone after another, five of them.
		public static readonly short[][] Phrases = {
			new[] { W(Word.Ghedalari), W(Word.One), Gap, W(Word.Dot), Gap, W(Word.Many), W(Word.Not) },
			new[] { W(Word.Ghedalari), W(Word.Gold), Gap, W(Word.Stone), Gap, W(Word.Arrow), Gap, W(Word.Dot), Gap, W(Word.Gold), W(Word.Not) },
			new[] { W(Word.Ghedalari), W(Word.Many), Gap, W(Word.Rod), W(Word.Arrow), Gap, W(Word.Sun), Gap, W(Word.Dot), Gap, W(Word.One) },
			new[] { W(Word.Stone), Gap, W(Word.Sleep), Gap, W(Word.Dot), Gap, W(Word.You), Gap, W(Word.Arrow), Gap, W(Word.Stone), Gap, W(Word.Dot), Gap, W(Word.Stone), Gap,
				W(Word.Not), W(Word.Sleep) },
			new[] { W(Word.Song), Gap, W(Word.Dot), Gap, W(Word.Stone), Gap, W(Word.Arrow), Gap, W(Word.Stone), Gap, W(Word.Arrow), Gap, W(Word.Stone), Gap, W(Word.Arrow), Gap,
				W(Word.Stone), Gap, W(Word.Arrow), Gap, W(Word.Stone) },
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
			Append(sb, phrase);
			return sb.ToString();
		}

		/// <summary>The whole poem, a verse a line, in its order (vanilla's dialogue box breaks a line at every <c>\n</c>: decompiled
		/// <c>Utils.WordwrapStringSmart</c>).</summary>
		public static string PoemTag() {
			StringBuilder sb = new(600);
			for (int k = 0; k < FundamentalStoneAwakening.Order.Length; k++) {
				if (k > 0) {
					sb.Append('\n');
				}
				Append(sb, Verses[FundamentalStoneAwakening.Order[k]]);
			}
			return sb.ToString();
		}

		private static void Append(StringBuilder sb, short[] phrase) {
			foreach (short t in phrase) {
				if (t == Gap) {
					sb.Append(' ');
				}
				else if (t >= Sigil) {
					sb.Append('[').Append(GhedalariTagHandler.Tag).Append("/s:").Append(t - Sigil).Append(']');
				}
				else {
					sb.Append('[').Append(GhedalariTagHandler.Tag).Append(':').Append(t).Append(']');
				}
			}
		}
	}
}
