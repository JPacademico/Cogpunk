using System.IO;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.QualityOfLife.Construction
{
	/// <summary>
	/// The compacted structures' world side (0.22.0): the build request (<see cref="ConstructionPacket"/>), the server's
	/// checks and the refund, and the preview the holder sees.
	/// <para><b>D2:</b> the world is changed only by the server (or a single player). The user's client checks the plan
	/// as it uses the item (it isn't used, nor consumed, if anything is in the way) and asks the server, which checks
	/// again (the player alive, the anchor within reach with a little slack, at most one build every
	/// <see cref="BuildCooldown"/> ticks, every cell still clear) and builds, sending the result as one tile square. If the
	/// world changed in between (someone placed a block there), nothing is built and the item comes back as a drop at the
	/// player's feet, with a line in chat. A client never edits tiles for this.</para>
	/// <para><b>Preview:</b> while the local player holds one, its plan is drawn over the world at the cursor, every cell
	/// brass when clear and ember when blocked (D3: friendly brass, hostile ember), recomputed when the cursor or facing
	/// changes and every <see cref="PreviewRefresh"/> ticks (the entity checks loop over the players and NPCs).</para>
	/// </summary>
	public sealed class ConstructionSystem : ModSystem
	{
		public const int BuildCooldown = 20;
		public const int PreviewRefresh = 10;
		public const int ServerReachSlack = 4;

		private static readonly uint[] lastBuild = new uint[Main.maxPlayers + 1];
		private static uint lastNote;

		// the preview's cache
		private static StructureKind previewKind;
		private static int previewX = int.MinValue, previewY, previewDir;
		private static uint previewAt;
		private static bool previewInReach;

		private static readonly Color Clear = new(223, 185, 78);          // Brass 4
		private static readonly Color Edge = new(138, 93, 34);            // Brass 2
		private static readonly Color Blocked = new(236, 113, 40);        // Ember 2

		public override void ClearWorld() {
			System.Array.Clear(lastBuild);
			previewX = int.MinValue;
		}

		/// <summary>The item that makes <paramref name="kind"/>.</summary>
		public static int ItemFor(StructureKind kind) => kind == StructureKind.House
			? ModContent.ItemType<CompactedHouse>() : ModContent.ItemType<CompactedBridge>();

		/// <summary>The local player's plan at the cursor (the house's door towards the player, the bridge the way they
		/// face); true when it can be built from where they stand.</summary>
		public static bool LayAtCursor(Player player, StructureKind kind) {
			int cx = (int)(Main.MouseWorld.X / 16f), cy = (int)(Main.MouseWorld.Y / 16f);
			int ax = cx, ay = cy, dir;
			if (kind == StructureKind.House) {
				ConstructionPlan.HouseAnchor(cx, cy, out ax, out ay);
				dir = player.Center.X > ax * 16f + 8f ? 1 : -1;
			}
			else {
				dir = player.direction;
			}
			ConstructionPlan.Lay(kind, ax, ay, dir);
			return ConstructionPlan.InReach(player, ax, ay) && ConstructionPlan.BlockedCount == 0;
		}

		/// <summary>The local player used the item: build (singleplayer) or ask the server. The plan was just checked.</summary>
		public static void Request(Player player, StructureKind kind) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<ConstructionPacket>().Send(kind, ConstructionPlan.AnchorX, ConstructionPlan.AnchorY, ConstructionPlan.Direction);
			}
			else if (!ConstructionPlan.Build()) {
				player.QuickSpawnItem(player.GetSource_Misc("Cogpunk:ConstructionRefund"), ItemFor(kind));
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Construction.Refunded"), Blocked);
			}
			Effects(player, kind);
		}

		/// <summary>The server: a client's build request (every value checked first).</summary>
		internal static void ServerBuild(int who, int kindByte, int x, int y, int direction) {
			if (who < 0 || who >= Main.maxPlayers || kindByte > (int)StructureKind.Bridge) {
				return;
			}
			Player player = Main.player[who];
			if (!player.active || player.dead) {
				return;
			}
			StructureKind kind = (StructureKind)kindByte;
			uint now = Main.GameUpdateCount;
			if (lastBuild[who] != 0 && now - lastBuild[who] < BuildCooldown) {
				return;                                          // a flood of requests: the extra ones are ignored
			}
			lastBuild[who] = now;
			if (!TileSafety.InWorld(x, y, ConstructionPlan.EdgeMargin) || !ConstructionPlan.InReach(player, x, y, ServerReachSlack)) {
				Refund(player, kind);
				return;
			}
			ConstructionPlan.Lay(kind, x, y, direction);
			if (!ConstructionPlan.Build()) {
				Refund(player, kind);
			}
		}

		/// <summary>The item back at the player's feet, and why, in chat.</summary>
		private static void Refund(Player player, StructureKind kind) {
			SafeSpawn.TryNewItem(new EntitySource_Misc("Cogpunk:ConstructionRefund"), player.Hitbox, ItemFor(kind), 1, out _);
			ChatHelper.SendChatMessageToClient(NetworkText.FromKey("Mods.Cogpunk.Construction.Refunded"), Blocked, player.whoAmI);
		}

		/// <summary>A puff of sawdust and a hammering sound where it goes up (the user's own client: a prediction).</summary>
		private static void Effects(Player player, StructureKind kind) {
			if (Main.dedServ) {
				return;
			}
			Terraria.Audio.SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.2f, Volume = 0.7f }, player.Center);
			for (int k = 0; k < ConstructionPlan.Count; k += kind == StructureKind.House ? 3 : 4) {
				Vector2 at = new(ConstructionPlan.CellX[k] * 16f, ConstructionPlan.CellY[k] * 16f);
				if (SafeSpawn.TryNewDust(at, 16, 16, DustID.WoodFurniture, out Dust d)) {
					d.velocity *= 0.5f;
				}
			}
		}

		/// <summary>The "something's in the way" line over the player, at most once a second.</summary>
		public static void NoteBlocked(Player player) {
			if (Main.dedServ || Main.GameUpdateCount - lastNote < 60) {
				return;
			}
			lastNote = Main.GameUpdateCount;
			string key = ConstructionPlan.BlockedCount > 0 ? "Mods.Cogpunk.Construction.Blocked" : "Mods.Cogpunk.Construction.TooFar";
			CombatText.NewText(player.Hitbox, Blocked, Language.GetTextValue(key));
		}

		// --- the preview -----------------------------------------------------------------------------------------

		public override void PostDrawTiles() {
			if (Main.dedServ || Main.gameMenu || Main.mapFullscreen) {
				return;
			}
			Player player = Main.LocalPlayer;
			if (player == null || !player.active || player.dead || player.HeldItem == null || player.HeldItem.IsAir
				|| player.HeldItem.ModItem is not CompactedStructureItem held) {
				return;
			}
			StructureKind kind = held.Kind;
			int cx = (int)(Main.MouseWorld.X / 16f), cy = (int)(Main.MouseWorld.Y / 16f);
			int dir = kind == StructureKind.Bridge ? player.direction : (player.Center.X > cx * 16f + 8f ? 1 : -1);
			if (kind != previewKind || cx != previewX || cy != previewY || dir != previewDir || Main.GameUpdateCount - previewAt >= PreviewRefresh
				|| ConstructionPlan.Kind != kind) {
				previewKind = kind;
				previewX = cx;
				previewY = cy;
				previewDir = dir;
				previewAt = Main.GameUpdateCount;
				LayAtCursor(player, kind);
				previewInReach = ConstructionPlan.InReach(player, ConstructionPlan.AnchorX, ConstructionPlan.AnchorY);
			}
			SpriteBatch sb = Main.spriteBatch;
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				float fade = previewInReach ? 1f : 0.55f;
				for (int k = 0; k < ConstructionPlan.Count; k++) {
					bool blocked = ConstructionPlan.Blocked[k] || !previewInReach;
					CellRole role = ConstructionPlan.Roles[k];
					bool solid = role is CellRole.Block or CellRole.Door or CellRole.Platform;
					Rectangle cell = new((int)(ConstructionPlan.CellX[k] * 16 - Main.screenPosition.X), (int)(ConstructionPlan.CellY[k] * 16 - Main.screenPosition.Y),
						16, role == CellRole.Platform ? 8 : 16);
					Color fill = (blocked ? Blocked : Clear) * ((solid ? 0.45f : 0.22f) * fade);
					sb.Draw(pixel, cell, new Rectangle(0, 0, 1, 1), fill);
					if (solid) {
						Color edge = (blocked ? Blocked : Edge) * (0.7f * fade);
						sb.Draw(pixel, new Rectangle(cell.X, cell.Y, cell.Width, 2), new Rectangle(0, 0, 1, 1), edge);
						sb.Draw(pixel, new Rectangle(cell.X, cell.Bottom - 2, cell.Width, 2), new Rectangle(0, 0, 1, 1), edge);
					}
				}
			}
			finally {
				sb.End();
			}
		}
	}

	/// <summary>A client's build request: the kind, the anchor (tiles) and the facing (<see cref="ConstructionSystem"/>).</summary>
	public sealed class ConstructionPacket : CogpunkPacket
	{
		public void Send(StructureKind kind, int x, int y, int direction) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((byte)kind);
			packet.Write((short)x);
			packet.Write((short)y);
			packet.Write((sbyte)(direction < 0 ? -1 : 1));
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int kind = reader.ReadByte();
			int x = reader.ReadInt16();
			int y = reader.ReadInt16();
			int direction = reader.ReadSByte();
			if (Main.netMode == NetmodeID.Server) {
				ConstructionSystem.ServerBuild(sender, kind, x, y, direction);
			}
		}
	}
}
