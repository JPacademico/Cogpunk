using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;
using P = Cogpunk.Content.Mechanist.Parry.ParryNumbers;

namespace Cogpunk.Content.Mechanist.Parry
{
	/// <summary>
	/// The parry's sheets (art/mechanist/make_parry_art.py, which checks these numbers) and where they go: centred on the player, full
	/// bright, never turned or scaled (the ring's turn is drawn into its frames).
	/// </summary>
	internal static class ParryArt
	{
		public const int RingCell = 104, RingColumns = 6;
		public const int GuardFrames = 10, WardFrames = 10, FoldFrames = 5;
		public const int GuardFrameTicks = P.WindowTicks / GuardFrames, WardFrameTicks = P.WardTicks / WardFrames, FoldFrameTicks = ParryPlayer.FoldTicks / FoldFrames;
		public const int BurstCell = 192, BurstColumns = 4, BurstFrames = 8, BurstFrameTicks = ParryPlayer.BurstTicks / BurstFrames;
		public const int StarCell = 80, StarFrames = 6, StarFrameTicks = 3;
		public const int Padding = 2;

		internal static Asset<Texture2D> Ring, Burst, Star;

		/// <summary>The ring's frame now, or -1: the guard as its light burns down, the ward, or the ring folding on a miss.</summary>
		public static int RingFrame(ParryPlayer parry) {
			if (parry.Guard > 0) {
				return Math.Clamp((P.WindowTicks - parry.Guard) / GuardFrameTicks, 0, GuardFrames - 1);
			}
			if (parry.Ward > 0) {
				return GuardFrames + Math.Clamp((P.WardTicks - parry.Ward) / WardFrameTicks, 0, WardFrames - 1);
			}
			int fold = parry.FoldAge;
			return fold < 0 ? -1 : GuardFrames + WardFrames + Math.Min(fold / FoldFrameTicks, FoldFrames - 1);
		}

		public static bool Drawable(in PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && !drawInfo.headOnlyRender && !Main.gameMenu && !drawInfo.drawPlayer.dead;

		/// <summary>One cell of a sheet, its middle at <paramref name="offset"/> from the player's.</summary>
		public static void Add(ref PlayerDrawSet drawInfo, Asset<Texture2D> sheet, int cell, int columns, int frame, Vector2 offset, Color color) {
			if (sheet?.IsLoaded != true || frame < 0) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			Rectangle source = new(frame % columns * (cell + Padding), frame / columns * (cell + Padding), cell, cell);
			Vector2 middle = drawInfo.Position + new Vector2(player.width * 0.5f, player.height * 0.5f) - Main.screenPosition + offset;
			Vector2 at = new((int)middle.X - cell / 2, (int)middle.Y - cell / 2);
			drawInfo.DrawDataCache.Add(new DrawData(sheet.Value, at, source, color, 0f, Vector2.Zero, 1f, SpriteEffects.None));
		}
	}

	/// <summary>The gear ring round a guarding or warded player, behind it.</summary>
	public sealed class ParryRingLayer : PlayerDrawLayer
	{
		public override void Load() {
			ParryArt.Ring = DepthLayers.RequestOptional("Cogpunk/Content/Mechanist/Parry/ParryRing");
			ParryArt.Burst = DepthLayers.RequestOptional("Cogpunk/Content/Mechanist/Parry/ParryBurst");
			ParryArt.Star = DepthLayers.RequestOptional("Cogpunk/Content/Mechanist/Parry/ParryStar");
		}

		public override void Unload() {
			ParryArt.Ring = ParryArt.Burst = ParryArt.Star = null;
		}

		public override Position GetDefaultPosition() => PlayerDrawLayers.BeforeFirstVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			return ParryArt.Drawable(drawInfo) && ParryArt.RingFrame(drawInfo.drawPlayer.GetModPlayer<ParryPlayer>()) >= 0;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			int frame = ParryArt.RingFrame(drawInfo.drawPlayer.GetModPlayer<ParryPlayer>());
			ParryArt.Add(ref drawInfo, ParryArt.Ring, ParryArt.RingCell, ParryArt.RingColumns, frame, Vector2.Zero, Color.White);
		}
	}

	/// <summary>A parry landing: the ring's teeth fly off on a shock ring and a star flares where the blow was met, over the player.</summary>
	public sealed class ParryBurstLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			return ParryArt.Drawable(drawInfo) && drawInfo.drawPlayer.GetModPlayer<ParryPlayer>().BurstAge >= 0;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			ParryPlayer parry = drawInfo.drawPlayer.GetModPlayer<ParryPlayer>();
			int age = parry.BurstAge;
			if (age < 0) {
				return;
			}
			Color color = CogpunkClientConfig.Instance?.ReduceFlashing ?? false ? Color.White * 0.5f : Color.White;
			ParryArt.Add(ref drawInfo, ParryArt.Burst, ParryArt.BurstCell, ParryArt.BurstColumns, Math.Min(age / ParryArt.BurstFrameTicks, ParryArt.BurstFrames - 1),
				Vector2.Zero, color);
			int star = age / ParryArt.StarFrameTicks;
			if (star < ParryArt.StarFrames) {
				ParryArt.Add(ref drawInfo, ParryArt.Star, ParryArt.StarCell, ParryArt.StarFrames, star, parry.HitAngle.ToRotationVector2() * ParryPlayer.StarDistance, color);
			}
		}
	}
}
