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
	/// Draws a striker gun's hammer while it fires, in four beats of its <c>_Held.png</c> sheet: <see cref="StrikeFrame"/>
	/// (the hammer slammed down with a contact spark) as the burst leaves, <see cref="ReboundFrame"/> bouncing up, <see
	/// cref="CockedFrame"/> ratcheted back, and <see cref="PoisedFrame"/> poised to strike again. The <see cref="Sparkler"/>
	/// (4 frames of 48x26, its hammer on the metal tip) and, since 0.27.0, the <see cref="Hellsparkler"/> (4 frames of 84x42, a
	/// flintlock cock on its frizzen, and a <c>_Held_Glow.png</c> sheet: the lantern and the gem drawn full-bright over it, as
	/// vanilla draws held items' glow masks). Placed as vanilla places a held gun (decompiled
	/// <c>PlayerDrawLayers.DrawPlayer_27_HeldItem</c>: the frame's left middle at the item location, the holdout as the pivot).
	/// </summary>
	public sealed class SparklerLayer : PlayerDrawLayer
	{
		public const int FrameWidth = 48, FrameHeight = 26, Stride = FrameHeight + 2;   // the Sparkler's sheet
		public const int StrikeFrame = 0, ReboundFrame = 1, CockedFrame = 2, PoisedFrame = 3;
		public const float StrikeUntil = 0.22f, ReboundUntil = 0.48f, CockedUntil = 0.78f;

		/// <summary>One striker gun's held sheet.</summary>
		private sealed class Striker
		{
			public int Type = -1;
			public Asset<Texture2D> Held, Glow;
			public int Width, Height;
			public Vector2 Holdout;
		}

		private static Striker sparkler, hellsparkler;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			sparkler = new Striker {
				Held = Request("Cogpunk/Content/Mechanist/Weapons/Sparkler_Held"), Width = FrameWidth, Height = FrameHeight, Holdout = Sparkler.Holdout
			};
			hellsparkler = new Striker {
				Held = Request("Cogpunk/Content/Mechanist/Weapons/Hellsparkler_Held"), Glow = Request("Cogpunk/Content/Mechanist/Weapons/Hellsparkler_Held_Glow"),
				Width = Hellsparkler.SpriteWidth, Height = Hellsparkler.SpriteHeight, Holdout = Hellsparkler.Holdout
			};
		}

		private static Asset<Texture2D> Request(string path) => ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;

		public override void Unload() {
			sparkler = null;
			hellsparkler = null;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		/// <summary>The striker gun <paramref name="type"/> is, or null (item types resolved on first use, after loading).</summary>
		private static Striker Of(int type) {
			if (sparkler == null || hellsparkler == null) {
				return null;
			}
			if (sparkler.Type < 0) {
				sparkler.Type = ModContent.ItemType<Sparkler>();
				hellsparkler.Type = ModContent.ItemType<Hellsparkler>();
			}
			return type == sparkler.Type ? sparkler : type == hellsparkler.Type ? hellsparkler : null;
		}

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && player.itemAnimation > 0 && Of(player.HeldItem.type) != null && !player.dead && !player.frozen
				&& !player.JustDroppedAnItem;
		}

		public static int FrameFor(Player player) {
			float done = 1f - player.itemAnimation / (float)Math.Max(1, player.itemAnimationMax);
			return done < StrikeUntil ? StrikeFrame : done < ReboundUntil ? ReboundFrame : done < CockedUntil ? CockedFrame : PoisedFrame;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			Striker gun = Of(player.HeldItem.type);
			if (gun?.Held?.IsLoaded != true) {
				return;
			}
			Texture2D texture = gun.Held.Value;
			Rectangle source = new(0, FrameFor(player) * (gun.Height + 2), gun.Width, gun.Height);
			if (source.Bottom > texture.Height) {
				return;
			}
			int back = (int)gun.Holdout.X;
			float offsetY = gun.Height / 2 + player.gravDir * gun.Holdout.Y;
			Vector2 origin = player.direction == -1 ? new Vector2(gun.Width + back, gun.Height / 2) : new Vector2(-back, gun.Height / 2);
			Vector2 at = new((int)(drawInfo.ItemLocation.X - Main.screenPosition.X), (int)(drawInfo.ItemLocation.Y - Main.screenPosition.Y + offsetY));
			Color light = Lighting.GetColor((int)((drawInfo.Position.X + player.width * 0.5f) / 16f), (int)((drawInfo.Position.Y + player.height * 0.5f) / 16f));
			float scale = player.GetAdjustedItemScale(player.HeldItem);
			drawInfo.DrawDataCache.Add(new DrawData(texture, at, source, player.HeldItem.GetAlpha(light), player.itemRotation, origin, scale, drawInfo.itemEffect));
			if (gun.Glow?.IsLoaded == true && source.Bottom <= gun.Glow.Value.Height) {
				drawInfo.DrawDataCache.Add(new DrawData(gun.Glow.Value, at, source, player.HeldItem.GetAlpha(Color.White), player.itemRotation, origin, scale,
					drawInfo.itemEffect));
			}
		}
	}
}
