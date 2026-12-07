using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;

namespace Cogpunk.Core.UI
{
	/// <summary>
	/// The backdrop under every Cogpunk buff icon (0.22.0, user: "some of the mod buffs icons (like pets for example) do
	/// not have a background and it renders hard to see under the player hotbar when compared to base game buffs").
	/// <para>Vanilla's 1.4 icons carry their own backdrop (a 2 px frame with cut corners, a decorative band and a light
	/// hatched field: blue for buffs, red for debuffs); Cogpunk's are bare sprites, lost against a bright sky. The same
	/// structure in the Cogpunk palette (<c>art/ui/make_buff_backdrop.py</c>, <c>BuffBackdrop.png</c>: 0 buff field,
	/// 1 debuff field, 2 and 3 their frames alone) is drawn under each icon and its frame over it by
	/// <see cref="Templates.CogpunkBuff"/>'s <c>PreDraw</c> / <c>PostDraw</c> (decompiled 1.4.4 <c>Main.DrawBuffIcon</c>:
	/// <c>BuffLoader.PreDraw</c>, vanilla's draw, <c>BuffLoader.PostDraw</c>, all in the same batch), so every current
	/// and future Cogpunk buff gets it without touching its own sprite. Red for <c>Main.debuff</c>, blue otherwise; drawn
	/// with the icon's own colour, so it fades with it (vanilla's <c>buffAlpha</c>). Clients only (the asset is null on
	/// a server); an icon that isn't 32x32 is left alone.</para>
	/// </summary>
	public sealed class BuffBackdrop : ModSystem
	{
		public const int Cell = 32, Padding = 2;
		private const int BuffField = 0, DebuffField = 1, BuffFrame = 2, DebuffFrame = 3;

		private static Asset<Texture2D> sheet;

		public override void Load() {
			sheet = DepthLayers.RequestOptional("Cogpunk/Core/UI/BuffBackdrop");
		}

		public override void Unload() {
			sheet = null;
		}

		/// <summary>The field (and frame) under the icon of <paramref name="buffType"/>.</summary>
		public static void DrawUnder(SpriteBatch spriteBatch, int buffType, in BuffDrawParams drawParams) {
			Draw(spriteBatch, IsDebuff(buffType) ? DebuffField : BuffField, drawParams);
		}

		/// <summary>The frame over the icon (a subject that reaches the edge gets the same clean border as vanilla's).</summary>
		public static void DrawOver(SpriteBatch spriteBatch, int buffType, in BuffDrawParams drawParams) {
			Draw(spriteBatch, IsDebuff(buffType) ? DebuffFrame : BuffFrame, drawParams);
		}

		private static bool IsDebuff(int type) => type > 0 && type < Main.debuff.Length && Main.debuff[type];

		private static void Draw(SpriteBatch spriteBatch, int frame, in BuffDrawParams drawParams) {
			if (sheet == null || !sheet.IsLoaded || drawParams.SourceRectangle.Width != Cell || drawParams.SourceRectangle.Height != Cell) {
				return;
			}
			Rectangle source = new(0, frame * (Cell + Padding), Cell, Cell);
			if (source.Bottom > sheet.Value.Height) {
				return;
			}
			spriteBatch.Draw(sheet.Value, drawParams.Position, source, drawParams.DrawColor, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}
	}
}
