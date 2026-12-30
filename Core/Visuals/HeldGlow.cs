using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>An item whose <c>_Glow</c> picture (its lit pixels alone, the size of its sprite) is drawn at full light over it, in the hand and on the ground (0.83.0, the
	/// Enchanted Cog's weapons).</summary>
	public interface IHeldGlow
	{
		/// <summary>Where another picture of it is, for moments in the hand (a jaw that has let go of what it held): as big as its sprite, everything in the same place, with a
		/// <c>_Glow</c> of its own. Asked once, at load; null: none.</summary>
		string OtherPicture => null;

		/// <summary>Whether it looks like <see cref="OtherPicture"/> in this player's hand now.</summary>
		bool ShowsOther(Player player) => false;
	}

	/// <summary>The pictures, asked for once at load (clients).</summary>
	public sealed class HeldGlow : ModSystem
	{
		private readonly record struct Pictures(Asset<Texture2D> Glow, Asset<Texture2D> Other, Asset<Texture2D> OtherGlow);

		private static readonly Dictionary<int, Pictures> pictures = new();

		public override void PostSetupContent() {
			if (Main.dedServ) {
				return;
			}
			foreach (ModItem item in Mod.GetContent<ModItem>()) {
				if (item is IHeldGlow lit && DepthLayers.RequestOptional(item.Texture + "_Glow") is Asset<Texture2D> glow) {
					string other = lit.OtherPicture;
					pictures[item.Type] = other == null ? new Pictures(glow, null, null) : new Pictures(glow, DepthLayers.RequestOptional(other), DepthLayers.RequestOptional(other + "_Glow"));
				}
			}
		}

		public override void Unload() => pictures.Clear();

		private static Texture2D Loaded(Asset<Texture2D> asset) => asset?.IsLoaded == true ? asset.Value : null;

		internal static bool TryGet(int type, out Texture2D glow) {
			glow = pictures.TryGetValue(type, out Pictures p) ? Loaded(p.Glow) : null;
			return glow != null;
		}

		internal static bool TryGetOther(int type, out Texture2D other, out Texture2D glow) {
			other = glow = null;
			if (pictures.TryGetValue(type, out Pictures p)) {
				other = Loaded(p.Other);
				glow = Loaded(p.OtherGlow);
			}
			return other != null;
		}
	}

	/// <summary>Over the item in the hand: vanilla's own entry for it, drawn again with the glow (the same place, turn and flip, whatever the use style).</summary>
	public sealed class HeldGlowLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			return drawInfo.shadow == 0f && drawInfo.heldItem?.ModItem is IHeldGlow;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			int type = drawInfo.heldItem.type;
			if (type <= 0 || type >= TextureAssets.Item.Length || !HeldGlow.TryGet(type, out Texture2D glow)) {
				return;
			}
			Texture2D other = null;
			if (drawInfo.heldItem.ModItem is IHeldGlow lit && lit.ShowsOther(drawInfo.drawPlayer) && HeldGlow.TryGetOther(type, out other, out Texture2D otherGlow)) {
				glow = otherGlow;
			}
			Texture2D sprite = TextureAssets.Item[type].Value;
			for (int k = drawInfo.DrawDataCache.Count - 1; k >= 0; k--) {
				DrawData held = drawInfo.DrawDataCache[k];
				if (!ReferenceEquals(held.texture, sprite)) {
					continue;
				}
				if (other != null) {
					held.texture = other;
					drawInfo.DrawDataCache[k] = held;
				}
				if (glow != null) {
					held.texture = glow;
					held.color = Color.White * (held.color.A / 255f);
					drawInfo.DrawDataCache.Add(held);
				}
				return;
			}
		}
	}

	/// <summary>And over the item on the ground.</summary>
	public sealed class HeldGlowItem : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => lateInstantiation && entity.ModItem is IHeldGlow;

		public override void PostDrawInWorld(Item item, SpriteBatch spriteBatch, Color lightColor, Color alphaColor, float rotation, float scale, int whoAmI) {
			if (!HeldGlow.TryGet(item.type, out Texture2D glow)) {
				return;
			}
			// decompiled Main.DrawItem: the sprite's middle at the hitbox's, its foot on the hitbox's
			Vector2 at = new(item.position.X - Main.screenPosition.X + item.width * 0.5f, item.position.Y - Main.screenPosition.Y + item.height - glow.Height * 0.5f);
			spriteBatch.Draw(glow, at, null, Color.White * (alphaColor.A / 255f), rotation, glow.Size() * 0.5f, scale, SpriteEffects.None, 0f);
		}
	}
}
