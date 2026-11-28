using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// Draws the <see cref="Sparkler"/>'s mechanical striker hammer while firing (<c>Sparkler_Held.png</c>, 4 frames of 48x26):
	/// <see cref="StrikeFrame"/> (hammer slammed onto the metal tip piece with a contact spark) as the burst leaves,
	/// <see cref="ReboundFrame"/> bouncing up, <see cref="CockedFrame"/> ratcheted back by the brass cog, and
	/// <see cref="PoisedFrame"/> poised to strike again.
	/// <para>D2: derived purely from synced <c>itemAnimation</c>/<c>itemRotation</c>; zero packets. D1: zero allocations.
	/// D0: client-only draw layer; missing asset safely skips drawing.</para>
	/// </summary>
	public sealed class SparklerLayer : PlayerDrawLayer
	{
		public const int FrameWidth = 48, FrameHeight = 26, Stride = FrameHeight + 2;
		public const int StrikeFrame = 0, ReboundFrame = 1, CockedFrame = 2, PoisedFrame = 3;
		public const float StrikeUntil = 0.22f, ReboundUntil = 0.48f, CockedUntil = 0.78f;

		private static Asset<Texture2D> held;
		private static int sparklerType = -1;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			const string path = "Cogpunk/Content/Mechanist/Weapons/Sparkler_Held";
			held = ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;
		}

		public override void Unload() {
			held = null;
			sparklerType = -1;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			if (sparklerType < 0) {
				sparklerType = ModContent.ItemType<Sparkler>();
			}
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && player.itemAnimation > 0 && player.HeldItem.type == sparklerType && !player.dead && !player.frozen
				&& !player.JustDroppedAnItem;
		}

		public static int FrameFor(Player player) {
			float done = 1f - player.itemAnimation / (float)Math.Max(1, player.itemAnimationMax);
			return done < StrikeUntil ? StrikeFrame : done < ReboundUntil ? ReboundFrame : done < CockedUntil ? CockedFrame : PoisedFrame;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (held?.IsLoaded != true) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			Texture2D texture = held.Value;
			Rectangle source = new(0, FrameFor(player) * Stride, FrameWidth, FrameHeight);
			if (source.Bottom > texture.Height) {
				return;
			}
			int back = (int)Sparkler.Holdout.X;
			float offsetY = FrameHeight / 2 + player.gravDir * Sparkler.Holdout.Y;
			Vector2 origin = player.direction == -1 ? new Vector2(FrameWidth + back, FrameHeight / 2) : new Vector2(-back, FrameHeight / 2);
			Vector2 at = new((int)(drawInfo.ItemLocation.X - Main.screenPosition.X), (int)(drawInfo.ItemLocation.Y - Main.screenPosition.Y + offsetY));
			Color light = Lighting.GetColor((int)((drawInfo.Position.X + player.width * 0.5f) / 16f), (int)((drawInfo.Position.Y + player.height * 0.5f) / 16f));
			drawInfo.DrawDataCache.Add(new DrawData(texture, at, source, player.HeldItem.GetAlpha(light), player.itemRotation, origin,
				player.GetAdjustedItemScale(player.HeldItem), drawInfo.itemEffect));
		}
	}
}
