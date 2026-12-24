using System;
using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Content.Research;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ModLoader;
using F = Cogpunk.Content.Bosses.Mechactus.Form.MechactusFormRigData;

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>
	/// Draws the form (0.65.0: its own model, <c>art/bosses/mechactus/make_mechactus_form.py</c>), far to near: the missile on its
	/// rack, the far rifle, the body, the near minigun, each with its lights full-bright, all on the 2 px grid and riding the
	/// body's bob (<see cref="F.RideX"/>, <see cref="F.RideY"/>). The rack shows the missile's reload to everyone: empty after a
	/// launch, the next one rising in its last ticks. Its own player also sees the plating's bar under the feet, with the
	/// missile's (amber) and the pressurized spike's (lime) reloads below it. Nothing is drawn for afterimages.
	/// </summary>
	public sealed class MechactusFormLayer : PlayerDrawLayer
	{
		private const string Path = "Cogpunk/Content/Bosses/Mechactus/Form/MechactusForm";
		private const int FlashFrames = 3, BarWidth = 40;

		private static readonly Color BarBack = new(12, 40, 22), Plating = new(140, 228, 88), Missile = new(255, 199, 90), Spike = new(212, 255, 138);

		private static Asset<Texture2D> body, bodyGlow, far, farGlow, near, nearGlow, rack, flash;

		public override void Load() {
			body = DepthLayers.RequestOptional(Path);
			bodyGlow = DepthLayers.RequestOptional(Path + "_Glow");
			far = DepthLayers.RequestOptional(Path + "_Far");
			farGlow = DepthLayers.RequestOptional(Path + "_FarGlow");
			near = DepthLayers.RequestOptional(Path + "_Near");
			nearGlow = DepthLayers.RequestOptional(Path + "_NearGlow");
			rack = DepthLayers.RequestOptional(Path + "_Rack");
			flash = DepthLayers.RequestOptional(Path + "_Flash");
		}

		public override void Unload() {
			body = bodyGlow = far = farGlow = near = nearGlow = rack = flash = null;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.LastVanillaLayer);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f
			&& drawInfo.drawPlayer.GetModPlayer<MechactusFormPlayer>().Form;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player p = drawInfo.drawPlayer;
			MechactusFormPlayer form = p.GetModPlayer<MechactusFormPlayer>();
			bool flip = p.direction == 1, upsideDown = p.gravDir < 0f;
			Vector2 feet = drawInfo.Position + new Vector2(p.width * 0.5f, upsideDown ? 0f : p.height) - Main.screenPosition + new Vector2(0f, p.gfxOffY);
			Vector2 at = new(DepthLayers.Snap(feet.X), DepthLayers.Snap(feet.Y));
			Color light = p.GetImmuneAlpha(Lighting.GetColor((int)(p.Center.X / 16f), (int)(p.Center.Y / 16f)), 0f);
			Color lamp = p.GetImmuneAlpha(Color.White, 0f);
			int frame = form.FormFrame();
			Vector2 ride = at + new Vector2(F.RideX[frame] * (flip ? -1f : 1f), F.RideY[frame] * p.gravDir);

			int missile = form.RackFrame();
			if (missile >= 0) {
				Add(ref drawInfo, rack, missile, F.RackFrames, F.RackCellW, F.RackCellH, F.RackOriginX, F.RackOriginY, ride, light, flip, upsideDown);
			}
			int aim = MechactusFormPlayer.AimIndex(form.Aim);
			Vector2 farAt = ride + form.Recoil(false), nearAt = ride + form.Recoil(true);
			Add(ref drawInfo, far, aim, F.FarColumns, F.FarCellW, F.FarCellH, F.FarOriginX, F.FarOriginY, farAt, light, flip, upsideDown);
			Add(ref drawInfo, farGlow, aim, F.FarColumns, F.FarCellW, F.FarCellH, F.FarOriginX, F.FarOriginY, farAt, lamp, flip, upsideDown);
			Add(ref drawInfo, body, frame, F.Columns, F.CellWidth, F.CellHeight, F.OriginX, F.OriginY, at, light, flip, upsideDown);
			Add(ref drawInfo, bodyGlow, frame, F.Columns, F.CellWidth, F.CellHeight, F.OriginX, F.OriginY, at, lamp, flip, upsideDown);
			int spin = aim * F.Spins + form.SpinPhase;
			Add(ref drawInfo, near, spin, F.NearColumns, F.NearCellW, F.NearCellH, F.NearOriginX, F.NearOriginY, nearAt, light, flip, upsideDown);
			Add(ref drawInfo, nearGlow, spin, F.NearColumns, F.NearCellW, F.NearCellH, F.NearOriginX, F.NearOriginY, nearAt, lamp, flip, upsideDown);

			if (form.FlashTicks > 0) {
				AddFlash(ref drawInfo, form.MuzzleWorld(form.FlashNear) - form.Feet + at, FlashFrames - 1 - (form.FlashTicks - 1) / 2);
			}
			if (p.whoAmI == Main.myPlayer && !Main.gameMenu) {
				AddBars(ref drawInfo, form, at + new Vector2(-BarWidth / 2, upsideDown ? -14f : 6f));
			}
		}

		private static void Add(ref PlayerDrawSet drawInfo, Asset<Texture2D> sheet, int frame, int columns, int width, int height,
			int originX, int originY, Vector2 anchor, Color color, bool flip, bool upsideDown) {
			if (sheet?.IsLoaded != true || frame < 0) {
				return;
			}
			Texture2D texture = sheet.Value;
			Rectangle source = new(frame % columns * (width + 2), frame / columns * (height + 2), width, height);
			if (source.Right > texture.Width || source.Bottom > texture.Height) {
				return;
			}
			Vector2 position = new(anchor.X - (flip ? width - originX : originX), anchor.Y - (upsideDown ? height - originY : originY));
			SpriteEffects effects = (flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) | (upsideDown ? SpriteEffects.FlipVertically : SpriteEffects.None);
			drawInfo.DrawDataCache.Add(new DrawData(texture, position, source, color, 0f, Vector2.Zero, 1f, effects));
		}

		private static void AddFlash(ref PlayerDrawSet drawInfo, Vector2 muzzle, int frame) {
			if (flash?.IsLoaded != true) {
				return;
			}
			Texture2D texture = flash.Value;
			int height = (texture.Height - (FlashFrames - 1) * 2) / FlashFrames;
			Rectangle source = new(0, Math.Clamp(frame, 0, FlashFrames - 1) * (height + 2), texture.Width, height);
			Vector2 position = new(DepthLayers.Snap(muzzle.X - texture.Width / 2), DepthLayers.Snap(muzzle.Y - height / 2));
			drawInfo.DrawDataCache.Add(new DrawData(texture, position, source, new Color(255, 255, 255, 0), 0f, Vector2.Zero, 1f, SpriteEffects.None));
		}

		/// <summary>Owner: the plating left, and the reloads of the missile and (with Upgraded) of the pressurized spike.</summary>
		private static void AddBars(ref PlayerDrawSet drawInfo, MechactusFormPlayer form, Vector2 at) {
			ResearchPlayer research = MechactusCoreChain.Of(form.Player);
			AddBar(ref drawInfo, at, BarWidth, 4, form.MechLife / (float)Math.Max(1, MechactusCoreChain.MaxLife(research)), Plating);
			bool rail = MechactusCoreChain.Has(research, ResearchNodes.CoreUpgraded);
			int width = rail ? BarWidth / 2 - 2 : BarWidth;
			AddBar(ref drawInfo, at + new Vector2(0f, 6f), width, 2, 1f - form.NukeClock / (float)MechactusCore.NukeCooldownTicks, Missile);
			if (rail) {
				AddBar(ref drawInfo, at + new Vector2(width + 4, 6f), width, 2, 1f - form.RailClock / (float)MechactusCore.RailCooldownTicks, Spike);
			}
		}

		private static void AddBar(ref PlayerDrawSet drawInfo, Vector2 at, int width, int height, float share, Color fill) {
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Rectangle source = new(0, 0, 1, 1);
			int filled = (int)MathF.Round(width * MathHelper.Clamp(share, 0f, 1f) / 2f) * 2;
			drawInfo.DrawDataCache.Add(new DrawData(pixel, at, source, BarBack, 0f, Vector2.Zero, new Vector2(width, height), SpriteEffects.None));
			if (filled > 0) {
				drawInfo.DrawDataCache.Add(new DrawData(pixel, at, source, share < 1f && height == 2 ? Color.Lerp(BarBack, fill, 0.55f) : fill, 0f, Vector2.Zero,
					new Vector2(filled, height), SpriteEffects.None));
			}
		}
	}
}
