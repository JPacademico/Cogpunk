using System;
using System.Collections.Generic;
using Cogpunk.Content.Artifacts;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.UI;

namespace Cogpunk.Content.Research.UI
{
	/// <summary>Selects the research tree of an artifact in the player's main inventory.</summary>
	internal sealed class ResearchArtifactSelector : UIElement
	{
		public const float PanelWidth = 88f;
		private const int SlotSize = 54, RowHeight = 62, Padding = 10;
		private static readonly Color Panel = new(21, 34, 30), Rim = new(62, 97, 79), Slot = new(15, 25, 22);

		private readonly ResearchTreeView tree;
		private readonly List<Item> items = new();
		private readonly HashSet<int> types = new();
		private int firstRow;

		public bool Shown;

		public ResearchArtifactSelector(ResearchTreeView tree) {
			this.tree = tree;
		}

		public override bool ContainsPoint(Vector2 point) => Shown && base.ContainsPoint(point);

		public void UpdateInventory(Player player) {
			items.Clear();
			types.Clear();
			for (int slot = 0; slot < 50 && slot < player.inventory.Length; slot++) {
				Item item = player.inventory[slot];
				if (ArtifactSystem.IsArtifact(item) && types.Add(item.type)) {
					items.Add(item);
				}
			}
			if (!types.Contains(tree.ArtifactItemType)) {
				tree.SelectArtifact(items.Count > 0 ? items[0].type : ItemID.None);
				firstRow = 0;
			}
			ClampScroll(GetDimensions().ToRectangle());
		}

		public override void LeftClick(UIMouseEvent evt) {
			base.LeftClick(evt);
			if (!Shown) {
				return;
			}
			Rectangle area = GetDimensions().ToRectangle();
			for (int row = 0; row < RowsVisible(area) && firstRow + row < items.Count; row++) {
				if (SlotAt(area, row).Contains(evt.MousePosition.ToPoint())) {
					tree.SelectArtifact(items[firstRow + row].type);
					SoundEngine.PlaySound(SoundID.MenuTick);
					return;
				}
			}
		}

		public override void ScrollWheel(UIScrollWheelEvent evt) {
			base.ScrollWheel(evt);
			if (Shown) {
				firstRow -= Math.Sign(evt.ScrollWheelValue);
				ClampScroll(GetDimensions().ToRectangle());
			}
		}

		protected override void DrawSelf(SpriteBatch sb) {
			if (!Shown) {
				return;
			}
			Rectangle area = GetDimensions().ToRectangle();
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			sb.Draw(pixel, area, Panel);
			sb.Draw(pixel, new Rectangle(area.X, area.Y, 2, area.Height), Rim);
			Point mouse = Main.MouseScreen.ToPoint();
			int rows = RowsVisible(area);
			for (int row = 0; row < rows && firstRow + row < items.Count; row++) {
				Item item = items[firstRow + row];
				Rectangle slot = SlotAt(area, row);
				bool hover = IsMouseHovering && slot.Contains(mouse);
				sb.Draw(pixel, slot, hover || tree.ArtifactItemType == item.type ? ArtifactRarity.Tint : Rim);
				slot.Inflate(-2, -2);
				sb.Draw(pixel, slot, Slot);
				ItemSlot.DrawItemIcon(item, ItemSlot.Context.InventoryItem, sb, slot.Center.ToVector2(), 1f, 32f, Color.White);
				if (hover) {
					Main.instance.MouseText(item.Name);
				}
			}
			if (items.Count > rows) {
				int trackHeight = area.Height - 2 * Padding;
				int thumbHeight = Math.Max(8, trackHeight * rows / items.Count);
				int offset = (trackHeight - thumbHeight) * firstRow / (items.Count - rows);
				sb.Draw(pixel, new Rectangle(area.Right - 8, area.Y + Padding + offset, 3, thumbHeight), Rim);
			}
		}

		private static Rectangle SlotAt(Rectangle area, int row) =>
			new(area.Center.X - SlotSize / 2, area.Y + Padding + row * RowHeight, SlotSize, SlotSize);

		private static int RowsVisible(Rectangle area) => Math.Max(1, (area.Height - 2 * Padding + RowHeight - SlotSize) / RowHeight);

		private void ClampScroll(Rectangle area) {
			firstRow = Math.Clamp(firstRow, 0, Math.Max(0, items.Count - RowsVisible(area)));
		}
	}
}
