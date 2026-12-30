using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.Nagas.Armor.NagaSpiritData;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>The Naga Scale armor's pictures beside vanilla's three sheets, and where a player's frame is on the screen.</summary>
	public sealed class NagaArmorArt : ModSystem
	{
		internal static Asset<Texture2D> Eyes, Bars, SpiritFront, SpiritBack, Halo;
		private static int head = -1, body = -1, legs = -1;

		public override void Load() {
			const string folder = "Cogpunk/Content/Secrets/Nagas/Armor/";
			Eyes = DepthLayers.RequestOptional(folder + "NagaScaleHood_Eyes");
			Bars = DepthLayers.RequestOptional(folder + "NagaScaleVestments_Bars");
			SpiritFront = DepthLayers.RequestOptional(folder + "NagaSpirit_Front");
			SpiritBack = DepthLayers.RequestOptional(folder + "NagaSpirit_Back");
			Halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			Eyes = Bars = SpiritFront = SpiritBack = Halo = null;
			head = body = legs = -1;
		}

		private static int Slot(ref int slot, string name, EquipType type) {
			if (slot < 0) {
				slot = EquipLoader.GetEquipSlot(CogpunkMod.Instance, name, type);
			}
			return slot;
		}

		internal static int HeadSlot => Slot(ref head, nameof(NagaScaleHood), EquipType.Head);
		internal static int BodySlot => Slot(ref body, nameof(NagaScaleVestments), EquipType.Body);
		internal static int LegSlot => Slot(ref legs, nameof(NagaScaleGreaves), EquipType.Legs);

		/// <summary>Vanilla's last entry with this picture, or -1.</summary>
		internal static int Find(ref PlayerDrawSet drawInfo, Texture2D texture) {
			for (int k = drawInfo.DrawDataCache.Count - 1; k >= 0; k--) {
				if (ReferenceEquals(drawInfo.DrawDataCache[k].texture, texture)) {
					return k;
				}
			}
			return -1;
		}
	}

	/// <summary>
	/// The greaves' tail (<see cref="NagaTail"/>), behind whoever wears them, dyed as they are. Each player's is painted into a picture of their own when it has moved, so once a tick
	/// at most, however often they are drawn (afterimages); a mannequin and the character list share one that stands.
	/// </summary>
	public sealed class NagaTailLayer : PlayerDrawLayer
	{
		/// <summary>Where it grows out of a player's 40 x 56 frame, looking right.</summary>
		public const int HipX = 14, HipY = 38;

		private static readonly Texture2D[] pictures = new Texture2D[Main.maxPlayers + 2];      // the last two: standing, to the right and to the left
		private static readonly Rectangle[] places = new Rectangle[Main.maxPlayers + 2];
		private static readonly Color[] ink = new Color[NagaTail.PictureSize * NagaTail.PictureSize];
		private static readonly NagaTail standing = new();
		private static readonly float[] stoodAt = { -1f, -1f };

		public override void Unload() {
			Texture2D[] old = (Texture2D[])pictures.Clone();
			Array.Clear(pictures);
			stoodAt[0] = stoodAt[1] = -1f;
			if (!Main.dedServ) {
				Main.QueueMainThreadAction(() => {
					foreach (Texture2D picture in old) {
						picture?.Dispose();
					}
				});
			}
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.Tails);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return player.legs > 0 && player.legs == NagaArmorArt.LegSlot && !player.mount.Active && !player.sleeping.isSleeping && !player.sitting.isSitting && !drawInfo.headOnlyRender;
		}

		/// <summary>From the top left of their frame to its root: looking left it is mirrored, upside down too; a step lifts it with the body (vanilla's table, 0 or 2 px).</summary>
		public static Vector2 Hip(Player player, bool left, bool down) {
			int frame = player.bodyFrame.Height > 0 ? player.bodyFrame.Y / player.bodyFrame.Height : 0;
			float lift = frame >= 0 && frame < Main.OffsetsPlayerHeadgear.Length ? Main.OffsetsPlayerHeadgear[frame].Y - 2f : 0f;
			return new Vector2(left ? 40 - HipX : HipX, down ? 56 - HipY - lift : HipY + lift);
		}

		/// <summary>Clients: the picture of a tail, painted again if it moved; false without one.</summary>
		private static bool TryPicture(int slot, NagaTail tail, out Texture2D picture) {
			picture = pictures[slot];
			if (picture == null || picture.IsDisposed) {
				picture = pictures[slot] = new Texture2D(Main.instance.GraphicsDevice, NagaTail.PictureSize, NagaTail.PictureSize);
				places[slot] = Rectangle.Empty;
			}
			if (tail.Moved || places[slot].IsEmpty) {
				Rectangle place = places[slot] = tail.Paint(ink);
				if (!place.IsEmpty) {
					picture.SetData(0, new Rectangle(0, 0, place.Width, place.Height), ink, 0, place.Width * place.Height);
				}
			}
			return !places[slot].IsEmpty;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			bool left = (drawInfo.playerEffect & SpriteEffects.FlipHorizontally) != 0, down = (drawInfo.playerEffect & SpriteEffects.FlipVertically) != 0;
			NagaTail tail = Main.gameMenu || player.isDisplayDollOrInanimate || player.whoAmI < 0 || player.whoAmI >= Main.maxPlayers || !ReferenceEquals(Main.player[player.whoAmI], player)
				? null : player.GetModPlayer<NagaArmorPlayer>().Tail;
			int slot = player.whoAmI;
			if (tail?.Placed != true) {
				slot = Main.maxPlayers + (left ? 1 : 0);
				float now = Main.GlobalTimeWrappedHourly * 60f;
				if (stoodAt[left ? 1 : 0] != now) {
					stoodAt[left ? 1 : 0] = now;
					standing.Stand(left ? -1 : 1, now % 150f);
					places[slot] = Rectangle.Empty;
				}
				tail = standing;
			}
			if (!TryPicture(slot, tail, out Texture2D picture)) {
				return;
			}
			Rectangle place = places[slot];
			Vector2 frame = new((int)(drawInfo.Position.X - Main.screenPosition.X - player.bodyFrame.Width / 2 + player.width / 2),
				(int)(drawInfo.Position.Y - Main.screenPosition.Y + player.height - player.bodyFrame.Height + 4f));      // decompiled DrawPlayer_13_Leggings
			Vector2 corner = frame + Hip(player, left, down) + player.legPosition + new Vector2(place.X, place.Y);
			drawInfo.DrawDataCache.Add(new DrawData(picture, corner, new Rectangle(0, 0, place.Width, place.Height), drawInfo.colorArmorLegs, 0f, Vector2.Zero, 1f, SpriteEffects.None) { shader = drawInfo.cLegs });
		}
	}

	/// <summary>The lights in the hood (the wearer's eyes, the snake's, the crown's stone), bright while the serpent is awake or out.</summary>
	public sealed class NagaEyesLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.Head);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return player.head > 0 && player.head == NagaArmorArt.HeadSlot && drawInfo.shadow == 0f && !player.isDisplayDollOrInanimate;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			NagaArmorPlayer naga = drawInfo.drawPlayer.GetModPlayer<NagaArmorPlayer>();
			if (!naga.Ready && !naga.Coiled && naga.Strike == 0 || NagaArmorArt.Eyes?.IsLoaded != true) {
				return;
			}
			int k = NagaArmorArt.Find(ref drawInfo, TextureAssets.ArmorHead[NagaArmorArt.HeadSlot].Value);
			if (k < 0) {
				return;
			}
			DrawData eyes = drawInfo.DrawDataCache[k];
			float beat = 0.80f + 0.20f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.4f);
			eyes.texture = NagaArmorArt.Eyes.Value;
			eyes.color = Color.White * (eyes.color.A / 255f);
			drawInfo.DrawDataCache.Add(eyes);
			eyes.color = new Color(90, 255, 180, 0) * (0.7f * beat);
			drawInfo.DrawDataCache.Add(eyes);
		}
	}

	/// <summary>
	/// The three bars down the vestments' throat: how far the serpent has grown back. Each is a third of the recharge, the lowest first; the one that is filling glimmers. All
	/// three alight and breathing: the next debuff is its.
	/// </summary>
	public sealed class NagaLightsLayer : PlayerDrawLayer
	{
		private const int Count = 3, BarX = 20, BarY = 30, BarWidth = 6, BarHeight = 2, Apart = 4;      // in a 40 x 56 cell of the body sheet

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.Torso);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return player.body > 0 && player.body == NagaArmorArt.BodySlot && drawInfo.shadow == 0f && !player.isDisplayDollOrInanimate;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			NagaArmorPlayer naga = drawInfo.drawPlayer.GetModPlayer<NagaArmorPlayer>();
			if (NagaArmorArt.Bars?.IsLoaded != true || !naga.Ready && naga.Regrown >= 1f) {
				return;                                                         // not the whole set: they stay dark
			}
			int k = NagaArmorArt.Find(ref drawInfo, TextureAssets.ArmorBodyComposite[NagaArmorArt.BodySlot].Value);
			if (k < 0 || drawInfo.DrawDataCache[k].sourceRect is not Rectangle cell) {
				return;
			}
			DrawData torso = drawInfo.DrawDataCache[k];
			bool left = (torso.effect & SpriteEffects.FlipHorizontally) != 0, down = (torso.effect & SpriteEffects.FlipVertically) != 0;
			float full = naga.Regrown * Count, time = Main.GlobalTimeWrappedHourly;
			for (int bar = 0; bar < Count; bar++) {
				float lit = MathHelper.Clamp(full - (Count - 1 - bar), 0f, 1f);
				float glow = naga.Ready ? 0.82f + 0.18f * MathF.Sin(time * 2.4f - bar * 0.9f) : lit >= 1f ? 0.72f : lit <= 0f ? 0f : 0.16f + 0.24f * (0.5f + 0.5f * MathF.Sin(time * 5f));
				if (glow <= 0f) {
					continue;
				}
				int y = BarY + bar * Apart;
				DrawData light = torso;
				light.texture = NagaArmorArt.Bars.Value;
				light.sourceRect = new Rectangle(cell.X + BarX, cell.Y + y, BarWidth, BarHeight);
				light.origin = new Vector2(torso.origin.X - (left ? cell.Width - BarX - BarWidth : BarX), torso.origin.Y - (down ? cell.Height - y - BarHeight : y));
				light.color = Color.White * (glow * torso.color.A / 255f);
				drawInfo.DrawDataCache.Add(light);
			}
		}
	}

	/// <summary>What the spirit's two layers share: which picture of it, how strong; the far half behind the wearer, the near half before them.</summary>
	internal static class NagaSpirit
	{
		internal static bool Shows(in PlayerDrawSet drawInfo) {
			if (drawInfo.shadow != 0f || drawInfo.headOnlyRender || drawInfo.drawPlayer.dead || drawInfo.drawPlayer.isDisplayDollOrInanimate) {
				return false;
			}
			NagaArmorPlayer naga = drawInfo.drawPlayer.GetModPlayer<NagaArmorPlayer>();
			return naga.Strike > 0 || naga.Coiled || naga.Shed > 0;
		}

		internal static void Draw(ref PlayerDrawSet drawInfo, Asset<Texture2D> sheet, bool near) {
			Player player = drawInfo.drawPlayer;
			NagaArmorPlayer naga = player.GetModPlayer<NagaArmorPlayer>();
			if (sheet?.IsLoaded != true) {
				return;
			}
			Vector2 middle = drawInfo.Position + player.Size * 0.5f - Main.screenPosition;
			middle = new Vector2(MathF.Round(middle.X), MathF.Round(middle.Y));
			int picture;
			float strength = 0.88f, light = 0.30f;
			if (naga.Strike > 0) {
				picture = R.Strike + Math.Min(R.StrikeFrames - 1, naga.Strike / NagaArmorPlayer.PictureTicks);
				strength = Math.Min(strength, naga.Strike / 6f);
				if (near) {
					Prey(ref drawInfo, naga, middle);
				}
			}
			else if (naga.Coiled) {
				picture = R.Coil + (int)naga.Turn % R.CoilFrames;
				strength = 0.74f + 0.14f * naga.Kick;
				light = 0.24f + 0.40f * naga.Kick;
			}
			else {
				picture = R.Shed + Math.Min(R.ShedFrames - 1, naga.Shed / 4);
				strength = 0.85f * (1f - naga.Shed / (R.ShedFrames * 4f) * 0.5f);
				light = 0f;
			}
			Rectangle source = new(picture % R.Columns * (R.CellWidth + 2), picture / R.Columns * (R.CellHeight + 2), R.CellWidth, R.CellHeight);
			if (source.Right > sheet.Width() || source.Bottom > sheet.Height()) {
				return;
			}
			bool left = naga.Side < 0;
			Vector2 origin = new(left ? R.CellWidth - R.OriginX : R.OriginX, R.OriginY);
			SpriteEffects flip = left ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			if (!near && NagaArmorArt.Halo?.IsLoaded == true && light > 0f) {
				Texture2D halo = NagaArmorArt.Halo.Value;
				drawInfo.DrawDataCache.Add(new DrawData(halo, middle, null, new Color(40, 190, 120, 0) * (0.26f + 0.24f * naga.Kick), 0f, halo.Size() * 0.5f, 130f / halo.Width, SpriteEffects.None));
			}
			drawInfo.DrawDataCache.Add(new DrawData(sheet.Value, middle, source, (near ? Color.White : new Color(170, 200, 190)) * strength, 0f, origin, 1f, flip));
			if (light > 0f) {
				drawInfo.DrawDataCache.Add(new DrawData(sheet.Value, middle, source, new Color(120, 255, 190, 0) * (light * strength), 0f, origin, 1f, flip));
			}
		}

		/// <summary>The debuff itself: out of the wearer, held up trembling before them, and gone when the jaws shut.</summary>
		private static void Prey(ref PlayerDrawSet drawInfo, NagaArmorPlayer naga, Vector2 middle) {
			int bite = R.Bite * NagaArmorPlayer.PictureTicks, type = naga.Eaten;
			if (type <= 0 || type >= TextureAssets.Buff.Length || TextureAssets.Buff[type]?.IsLoaded != true) {
				return;
			}
			Vector2 to = middle + new Vector2(R.PreyX * naga.Side, R.PreyY);
			Texture2D halo = NagaArmorArt.Halo?.IsLoaded == true ? NagaArmorArt.Halo.Value : null;
			if (naga.Strike < bite) {
				float t = MathHelper.Clamp(naga.Strike / 10f, 0f, 1f), way = 1f - (1f - t) * (1f - t);
				Vector2 at = Vector2.Lerp(middle, to, way) + new Vector2(naga.Strike > 10 ? naga.Strike / 2 % 2 * 2 - 1 : 0f, 0f);
				at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
				Texture2D icon = TextureAssets.Buff[type].Value;
				if (halo != null) {
					drawInfo.DrawDataCache.Add(new DrawData(halo, at, null, new Color(190, 60, 210, 0) * (0.55f * t), 0f, halo.Size() * 0.5f, 78f / halo.Width, SpriteEffects.None));
				}
				drawInfo.DrawDataCache.Add(new DrawData(icon, at, null, Color.White * t, 0f, icon.Size() * 0.5f, 1f, SpriteEffects.None));
			}
			else if (halo != null && naga.Strike < bite + 12 && CogpunkClientConfig.Instance?.ReduceFlashing != true) {
				float t = (naga.Strike - bite) / 12f;                          // the snap
				drawInfo.DrawDataCache.Add(new DrawData(halo, to, null, new Color(150, 255, 200, 0) * (0.95f * (1f - t)), 0f, halo.Size() * 0.5f, (50f + 110f * t) / halo.Width, SpriteEffects.None));
			}
		}
	}

	public sealed class NagaSpiritBackLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => PlayerDrawLayers.BeforeFirstVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => NagaSpirit.Shows(drawInfo);

		protected override void Draw(ref PlayerDrawSet drawInfo) => NagaSpirit.Draw(ref drawInfo, NagaArmorArt.SpiritBack, near: false);
	}

	public sealed class NagaSpiritFrontLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => NagaSpirit.Shows(drawInfo);

		protected override void Draw(ref PlayerDrawSet drawInfo) => NagaSpirit.Draw(ref drawInfo, NagaArmorArt.SpiritFront, near: true);
	}
}
