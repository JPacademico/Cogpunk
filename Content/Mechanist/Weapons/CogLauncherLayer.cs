using System;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// A cog-launcher in its holder's hands while it fires (it is <c>noUseGraphic</c>, so vanilla draws nothing; 0.84.0: the <see cref="CogLauncher"/> and the Runecog Launcher): the
	/// pictures of one use, one after another as it runs (<c>art/mechanist/cog_gun.py</c>: thrown, the slide coming back, the next cog rolling out of the drum into the claws), its
	/// lights over it at full brightness.
	/// <para>Placed as vanilla places a gun (decompiled <c>PlayerDrawLayers.DrawPlayer_27_HeldItem</c>, useStyle 5): the hand's point of the picture at <c>ItemLocation</c>, down by half
	/// the item's height, turned by <c>itemRotation</c>, with the item's scale and flip; in the same slot as the held item, so the arm covers its grip.</para>
	/// </summary>
	public abstract class CogGunLayer : PlayerDrawLayer
	{
		private Asset<Texture2D> held, lights;

		/// <summary>The weapon's item type.</summary>
		protected abstract int Weapon { get; }

		/// <summary>The held pictures; <c>_Glow</c> beside them, if there is one.</summary>
		protected abstract string Sheet { get; }

		/// <summary>One picture (px), where the hand holds it in that, how many there are, and how tall the item's own sprite is.</summary>
		protected abstract (Point Size, Vector2 Hand, int Count, int ItemHeight) Pictures { get; }

		public override void Load() {
			held = DepthLayers.RequestOptional(Sheet);
			lights = DepthLayers.RequestOptional(Sheet + "_Glow");
		}

		public override void Unload() {
			held = lights = null;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && player.itemAnimation > 0 && player.HeldItem.type == Weapon && !player.dead && !player.frozen && !player.JustDroppedAnItem;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (held?.IsLoaded != true) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			(Point size, Vector2 hand, int count, int itemHeight) = Pictures;
			float done = 1f - player.itemAnimation / (float)Math.Max(1, player.itemAnimationMax);      // every side reads the same synced numbers
			Rectangle source = new(0, Math.Clamp((int)(done * count), 0, count - 1) * (size.Y + 2), size.X, size.Y);
			if (source.Bottom > held.Value.Height) {
				return;
			}
			Vector2 origin = new(player.direction == -1 ? size.X - hand.X : hand.X, player.gravDir == -1f ? size.Y - hand.Y : hand.Y);
			Vector2 at = new((int)(drawInfo.ItemLocation.X - Main.screenPosition.X), (int)(drawInfo.ItemLocation.Y - Main.screenPosition.Y + itemHeight * 0.5f));
			Color light = player.HeldItem.GetAlpha(Lighting.GetColor((int)((drawInfo.Position.X + player.width * 0.5f) / 16f), (int)((drawInfo.Position.Y + player.height * 0.5f) / 16f)));
			float scale = player.GetAdjustedItemScale(player.HeldItem);
			drawInfo.DrawDataCache.Add(new DrawData(held.Value, at, source, light, player.itemRotation, origin, scale, drawInfo.itemEffect));
			if (lights?.IsLoaded == true) {
				drawInfo.DrawDataCache.Add(new DrawData(lights.Value, at, source, Color.White * (light.A / 255f), player.itemRotation, origin, scale, drawInfo.itemEffect));
			}
		}
	}

	public sealed class CogLauncherLayer : CogGunLayer
	{
		protected override int Weapon => ModContent.ItemType<CogLauncher>();
		protected override string Sheet => "Cogpunk/Content/Mechanist/Weapons/CogLauncher_Held";
		protected override (Point Size, Vector2 Hand, int Count, int ItemHeight) Pictures => (new Point(CogLauncherData.Width, CogLauncherData.Height),
			new Vector2(CogLauncherData.HandX, CogLauncherData.HandY), CogLauncherData.Frames, CogLauncherData.ItemHeight);
	}
}
