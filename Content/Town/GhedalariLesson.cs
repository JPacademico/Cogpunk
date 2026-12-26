using System;
using Cogpunk.Content.Secrets;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent.UI;
using Terraria.Localization;
using Terraria.ModLoader;
using Word = Cogpunk.Content.Secrets.GhedalariScript.Word;

namespace Cogpunk.Content.Town
{
	/// <summary>
	/// The Last Ghedalari explains a word of his to whoever he is talking to (0.78.0, user: "Make so on some of his baloon interaction with other npcs he compares a rune
	/// with its corresponding human meaning"): a wide talking balloon, the rune, a sign for "is", and a moment later its picture. One emote a word, so vanilla's own
	/// message (91: the emote's number) tells every client which. Whoever sees it to the end has learned the word (<see cref="GhedalariWords"/>).
	/// <para>Not in the emote menu, no chat command. The balloon is drawn whole here (decompiled <c>EmoteBubble.Draw</c>: a mod's <c>PreDraw</c> that returns false replaces
	/// vanilla's), its tail where vanilla's is.</para>
	/// </summary>
	[Autoload(false)]
	public sealed class GhedalariLesson : ModEmoteBubble
	{
		/// <summary>How much longer it lasts than vanilla's balloons, when its picture comes, and when it has been seen (ticks).</summary>
		public const int LastsLonger = 90, PictureAt = 34, SeenAt = 80;
		// px in GhedalariLesson.png (80 x 42): the tail's tip under the speaker's side, the rune, the picture, their top
		private const int Tail = 20, RuneX = 11, PictureX = 51, GlyphY = 6;

		private static readonly int[] types = new int[GhedalariScript.WordCount];
		private static readonly Word[] poem = { Word.Sun, Word.Gold, Word.Stone, Word.Many, Word.Ghedalari, Word.Happy, Word.Song, Word.Arrow, Word.Not, Word.Sleep, Word.Eat, Word.Night, Word.Tear, Word.Lake, Word.One };
		private static readonly Word[] others = { Word.Rod, Word.Bee, Word.You, Word.Worm };
		private static Asset<Texture2D> glyphs;
		private static Word last;

		private readonly Word word;

		public GhedalariLesson(Word word) {
			this.word = word;
		}

		protected override bool CloneNewInstances => true;
		public override string Name => "GhedalariLesson" + word;
		public override string Texture => "Cogpunk/Content/Town/GhedalariLesson";
		public override LocalizedText Command => LocalizedText.Empty;
		public override bool IsUnlocked() => false;

		public override void SetStaticDefaults() {
			types[(int)word] = Type;
			glyphs ??= DepthLayers.RequestOptional(GhedalariScript.Sheet);
		}

		internal static void Clear() {
			Array.Clear(types);
			glyphs = null;
			last = Word.Dot;
		}

		/// <summary>The server: the emote for a word he hasn't just explained, nearly always one of the poem's (0: none is loaded).</summary>
		internal static int Any() {
			Word[] from = Main.rand.NextBool(6) ? others : poem;
			Word next = from[Main.rand.Next(from.Length)];
			if (next == last) {
				next = from[(Array.IndexOf(from, next) + 1) % from.Length];
			}
			return types[(int)next];
		}

		private int Age => EmoteBubble.lifeTimeStart - EmoteBubble.lifeTime;

		public override void OnSpawn() {
			EmoteBubble.lifeTime += LastsLonger;                       // every side alike: each makes its own from the same message
			EmoteBubble.lifeTimeStart += LastsLonger;
			last = word;
		}

		public override bool UpdateFrame() {
			if (!Main.dedServ && Age == SeenAt && OnScreen(EmoteBubble.anchor) && !Main.LocalPlayer.dead) {
				Main.LocalPlayer.GetModPlayer<GhedalariWords>().Learn(word);
			}
			return true;
		}

		private static bool OnScreen(WorldUIAnchor anchor) {
			if (anchor?.entity == null) {
				return false;
			}
			Vector2 at = anchor.entity.Top - SceneFilterView.TopLeft, view = SceneFilterView.Size;
			return at.X > 20f && at.X < view.X - 20f && at.Y > 40f && at.Y < view.Y - 20f;
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Texture2D texture, Vector2 position, Rectangle frame, Vector2 origin, SpriteEffects spriteEffects) {
			if (Age < 6 || EmoteBubble.lifeTime < 6) {
				return true;                                          // vanilla's small one, as it opens and shuts
			}
			bool right = (spriteEffects & SpriteEffects.FlipHorizontally) != 0, down = (spriteEffects & SpriteEffects.FlipVertically) != 0;
			Vector2 foot = new(right ? texture.Width - Tail : Tail, down ? 0f : texture.Height), corner = position - foot;
			spriteBatch.Draw(texture, position, null, Color.White, 0f, foot, 1f, spriteEffects, 0f);
			if (glyphs?.IsLoaded != true) {
				return false;
			}
			corner.Y += down ? texture.Height - GlyphY - GhedalariScript.CellH : GlyphY;
			Rectangle rune = new((int)word * GhedalariScript.StrideX, 0, GhedalariScript.CellW, GhedalariScript.CellH), picture = rune;
			picture.Y = GhedalariScript.StrideY;
			spriteBatch.Draw(glyphs.Value, corner + new Vector2(RuneX, 0f), rune, new Color(74, 92, 150));      // dark strokes: the balloon is pale
			if (Age >= PictureAt) {
				Vector2 at = corner + new Vector2(PictureX, Age < PictureAt + 5 ? -2f : 0f);
				for (int k = 0; k < 4; k++) {
					Vector2 off = k switch { 0 => new Vector2(2f, 0f), 1 => new Vector2(-2f, 0f), 2 => new Vector2(0f, 2f), _ => new Vector2(0f, -2f) };
					spriteBatch.Draw(glyphs.Value, at + off, picture, new Color(31, 38, 68));      // its edge
				}
				spriteBatch.Draw(glyphs.Value, at, picture, Color.White);
			}
			return false;
		}
	}

	/// <summary>Registers one lesson for every word that has a meaning to show.</summary>
	public sealed class GhedalariLessons : ILoadable
	{
		public void Load(Mod mod) {
			for (int k = 0; k < GhedalariScript.WordCount; k++) {
				if ((Word)k != Word.Dot) {
					mod.AddContent(new GhedalariLesson((Word)k));
				}
			}
		}

		public void Unload() => GhedalariLesson.Clear();
	}
}
