using System;
using System.Collections.Generic;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Word = Cogpunk.Content.Secrets.GhedalariScript.Word;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// The Ghedalari words a character has seen the Last Ghedalari explain (<see cref="Town.GhedalariLesson"/>): from then on the rune shows its picture when the cursor is
	/// on it in his lines, and under it on the stones. The owner's client alone; saved with the character, by name.
	/// </summary>
	public sealed class GhedalariWords : ModPlayer
	{
		private uint known;                                        // a bit a word (GhedalariScript.WordCount of them)

		public bool Has(Word word) => (known & (1u << (int)word)) != 0;

		/// <summary>The local player has just seen what <paramref name="word"/> means; said once, in the chat, where it can be read again.</summary>
		public void Learn(Word word) {
			if (Player.whoAmI != Main.myPlayer || Main.dedServ || (int)word >= GhedalariScript.WordCount || GhedalariScript.Knows(Player, word)) {
				return;
			}
			known |= 1u << (int)word;
			string tag = "[" + GhedalariTagHandler.Tag;
			Main.NewText(Language.GetTextValue("Mods.Cogpunk.Secrets.GhedalariLearned", tag + ":" + (int)word + "]", tag + "/p:" + (int)word + "]"), 198, 189, 255);
			SoundEngine.PlaySound(SoundID.Item4 with { Pitch = 0.3f, Volume = 0.35f });
		}

		public override void SaveData(TagCompound tag) {
			if (known == 0) {
				return;
			}
			List<string> names = new();
			for (int k = 0; k < GhedalariScript.WordCount; k++) {
				if (Has((Word)k)) {
					names.Add(((Word)k).ToString());
				}
			}
			tag["Words"] = names;
		}

		public override void LoadData(TagCompound tag) {
			known = 0;
			if (!tag.ContainsKey("Words")) {
				return;
			}
			foreach (string name in tag.GetList<string>("Words")) {
				if (Enum.TryParse(name, out Word word) && (int)word < GhedalariScript.WordCount) {
					known |= 1u << (int)word;
				}
			}
		}
	}
}
