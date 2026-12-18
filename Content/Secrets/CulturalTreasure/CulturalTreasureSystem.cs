using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Junkyard;
using Cogpunk.Content.OldBrassTown;
using Cogpunk.Content.Town;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Secrets.CulturalTreasure
{
	public sealed class CulturalTreasureSystem : ModSystem
	{
		private enum Stage : byte { Hidden, Buried, Unearthed, Complete }

		internal const string Key = "Mods.Cogpunk.Secrets.CulturalTreasure.";
		internal const int InventorySlots = 50;
		private const int MinDistance = 400, PreferredMaxDistance = 950;
		private static Stage stage;
		private static Point oreTile, pendingDrop;
		private static uint nextPlacement;

		public static bool Started => stage != Stage.Hidden;
		public static bool Active => stage is Stage.Buried or Stage.Unearthed;
		public static bool Completed => stage == Stage.Complete;
		public static string StatusText => stage switch {
			Stage.Buried => Language.GetTextValue(Key + "Search"),
			Stage.Unearthed => Language.GetTextValue(Key + "Return"),
			_ => null,
		};

		public override void ClearWorld() {
			stage = Stage.Hidden;
			oreTile = pendingDrop = default;
			nextPlacement = 0;
		}

		public override void SaveWorldData(TagCompound tag) {
			if (!Started) {
				return;
			}
			tag["Stage"] = (byte)stage;
			if (stage == Stage.Buried) {
				tag["Ore"] = new[] { oreTile.X, oreTile.Y };
			}
			else if (stage == Stage.Unearthed) {
				// Terraria does not persist loose items. Only restore a copy confirmed to be on the ground at save time.
				Point drop = pendingDrop;
				for (int i = 0; drop == default && i < Main.maxItems; i++) {
					Item item = Main.item[i];
					if (item.active && item.ModItem is GhedalarGoldOre ore && ore.BelongsHere) {
						drop = item.Center.ToTileCoordinates();
					}
				}
				if (TileSafety.InWorld(drop.X, drop.Y)) {
					tag["LooseOre"] = new[] { drop.X, drop.Y };
				}
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			stage = ReadStage(tag.GetByte("Stage"));
			oreTile = ReadPoint(tag, "Ore");
			pendingDrop = stage == Stage.Unearthed ? ReadPoint(tag, "LooseOre") : default;
		}

		private static Point ReadPoint(TagCompound tag, string key) {
			int[] point = tag.GetIntArray(key);
			return point.Length == 2 && TileSafety.InWorld(point[0], point[1]) ? new Point(point[0], point[1]) : default;
		}

		private static Stage ReadStage(byte value) => value <= (byte)Stage.Complete ? (Stage)value : Stage.Hidden;

		public override void NetSend(BinaryWriter writer) => writer.Write((byte)stage);

		public override void NetReceive(BinaryReader reader) => stage = ReadStage(reader.ReadByte());

		public override void PostUpdateWorld() {
			if (Main.netMode != NetmodeID.MultiplayerClient && stage == Stage.Unearthed && pendingDrop != default
				&& SafeSpawn.TryNewItem(new EntitySource_Misc("CulturalTreasure"),
					new Rectangle(pendingDrop.X * 16, pendingDrop.Y * 16, 16, 16), GhedalarGoldOre.CreateForWorld(), out _)) {
				pendingDrop = default;
			}
		}

		internal static bool TryGetBuriedOre(out Point point) {
			point = oreTile;
			return stage == Stage.Buried && TileSafety.TryGetTile(point.X, point.Y, out Tile tile, TileSafety.EditMargin)
				&& tile.HasTile && tile.TileType == ModContent.TileType<GhedalarGoldOreTile>();
		}

		internal static bool TryUnbury(int x, int y) {
			if (Main.netMode == NetmodeID.MultiplayerClient || stage != Stage.Buried || oreTile.X != x || oreTile.Y != y) {
				return false;
			}
			stage = Stage.Unearthed;
			SyncStage();
			return true;
		}

		internal static int FindOreSlot(Player player) {
			for (int slot = 0; slot < InventorySlots; slot++) {
				Item item = player.inventory[slot];
				if (!item.IsAir && item.ModItem is GhedalarGoldOre ore && ore.BelongsHere) {
					return slot;
				}
			}
			return -1;
		}

		internal static void Interact(Player player, int npcIndex, bool turnIn) {
			if (npcIndex < 0 || npcIndex >= Main.maxNPCs || !player.active || player.dead || player.talkNPC != npcIndex) {
				return;
			}
			NPC npc = Main.npc[npcIndex];
			if (!npc.active || npc.ModNPC is not Friendobo || Vector2.DistanceSquared(player.Center, npc.Center) > 160f * 160f) {
				return;
			}
			if (turnIn) {
				TryComplete(player);
			}
			else if (stage == Stage.Hidden) {
				TryStart(player);
			}
		}

		private static void TryStart(Player player) {
			if (nextPlacement != 0 && unchecked((int)(Main.GameUpdateCount - nextPlacement)) < 0) {
				return;
			}
			if (!FindStone(player.Center.ToTileCoordinates(), out Point point)) {
				nextPlacement = Main.GameUpdateCount + 300u;
				if (Main.netMode == NetmodeID.Server) {
					ChatHelper.SendChatMessageToClient(NetworkText.FromKey(Key + "NoStone"), Color.Goldenrod, player.whoAmI);
				}
				else {
					Main.NewText(Language.GetTextValue(Key + "NoStone"), Color.Goldenrod);
				}
				return;
			}
			Tile tile = Main.tile[point.X, point.Y];
			tile.TileType = (ushort)ModContent.TileType<GhedalarGoldOreTile>();
			tile.TileFrameX = tile.TileFrameY = 0;
			oreTile = point;
			stage = Stage.Buried;
			WorldGen.SquareTileFrame(point.X, point.Y);
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, point.X, point.Y, 3);
			}
			SyncStage();
		}

		private static bool FindStone(Point origin, out Point point) {
			int top = (int)Main.worldSurface + 30;
			int bottom = Math.Min((int)Main.rockLayer + 140, Main.UnderworldLayer);
			point = default;
			if (bottom <= top) {
				return false;
			}
			for (int i = 0; i < 800; i++) {
				int x = origin.X + (Main.rand.NextBool() ? 1 : -1) * Main.rand.Next(MinDistance, PreferredMaxDistance + 1);
				int y = Main.rand.Next(top, bottom);
				if (SuitableStone(x, y)) {
					point = new Point(x, y);
					return true;
				}
			}
			// A heavily excavated world may have usable stone on the far side. Check a spaced grid only on failure.
			for (int x = TileSafety.EditMargin; x < Main.maxTilesX - TileSafety.EditMargin; x += 4) {
				if (Math.Abs(x - origin.X) < MinDistance) {
					continue;
				}
				for (int y = top; y < bottom; y += 4) {
					if (SuitableStone(x, y)) {
						point = new Point(x, y);
						return true;
					}
				}
			}
			return false;
		}

		private static bool SuitableStone(int x, int y) {
			if (!TileSafety.TryGetTile(x, y, out Tile tile, TileSafety.EditMargin) || !tile.HasTile || tile.TileType != TileID.Stone
				|| tile.IsHalfBlock || tile.Slope != SlopeType.Solid || tile.IsActuated || tile.HasActuator || tile.TileColor != PaintID.None
				|| tile.RedWire || tile.BlueWire || tile.GreenWire || tile.YellowWire || tile.LiquidAmount != 0
				|| tile.WallType >= Main.wallHouse.Length || Main.wallHouse[tile.WallType]) {
				return false;
			}
			Point point = new(x, y);
			return IsStone(x, y - 1) && IsStone(x, y + 1) && IsStone(x - 1, y) && IsStone(x + 1, y)
				&& !CoghavenSystem.ContainsTile(point) && !JunkyardSystem.ContainsTile(point) && !OldBrassTownSystem.ContainsTile(point)
				&& !FundamentalRuinsSystem.ContainsTile(point);
		}

		private static bool IsStone(int x, int y) {
			Tile tile = Main.tile[x, y];
			return tile.HasUnactuatedTile && tile.TileType == TileID.Stone;
		}

		private static void TryComplete(Player player) {
			if (stage != Stage.Unearthed) {
				return;
			}
			int slot = FindOreSlot(player);
			if (slot < 0) {
				return;
			}
			stage = Stage.Complete;
			pendingDrop = default;
			if (Main.netMode == NetmodeID.Server) {
				Item reward = new(ModContent.ItemType<AncientGhedalarGoldBar>());
				ulong instanceId = ArtifactSystem.EnsureInstanceId(reward);
				player.inventory[slot] = reward;
				int artifact = ArtifactSystem.IndexOf(reward.type);
				if (ArtifactSystem.GetOwnerId(artifact) == 0UL) {
					ArtifactSystem.ClaimCanonicalOwner(artifact, reward.type, instanceId);
				}
				NetMessage.SendData(MessageID.SyncEquipment, -1, player.whoAmI, null, player.whoAmI, slot);
				ModContent.GetInstance<CulturalTreasurePacket>().SendReward(player.whoAmI, slot, instanceId);
			}
			else {
				ApplyReward(player, slot);
			}
			SyncStage();
		}

		internal static void ApplyReward(Player player, int serverSlot, ulong instanceId = 0UL) {
			int slot = FindOreSlot(player);
			Item reward = new(ModContent.ItemType<AncientGhedalarGoldBar>());
			if (instanceId != 0UL && reward.TryGetGlobalItem(out ArtifactGlobalItem metadata)) {
				metadata.InstanceId = instanceId;
			}
			reward.newAndShiny = true;
			if (slot >= 0) {
				player.inventory[slot] = reward;
			}
			else {
				// The player can move the ore while the server confirms the exchange. Leave their new slot contents alone.
				if (Main.mouseItem.ModItem is GhedalarGoldOre ore && ore.BelongsHere) {
					Main.mouseItem.TurnToAir();
				}
				SafeSpawn.TryGiveToLocalPlayer(player, reward, "CulturalTreasure");
			}
			ArtifactSystem.OnPickedUp(player, reward);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				NetMessage.SendData(MessageID.SyncEquipment, -1, -1, null, player.whoAmI, serverSlot);
				if (slot >= 0 && slot != serverSlot) {
					NetMessage.SendData(MessageID.SyncEquipment, -1, -1, null, player.whoAmI, slot);
				}
			}
			if (player.talkNPC >= 0 && player.talkNPC < Main.maxNPCs && Main.npc[player.talkNPC].ModNPC is Friendobo) {
				Main.npcChatText = GhedalariScript.ChatTag(GhedalariScript.GoldRewardPhrase);
			}
		}

		private static void SyncStage() {
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}
	}

	public sealed class CulturalTreasurePacket : CogpunkPacket
	{
		private enum Message : byte { ReadGoldDialogue, TurnInOre, Reward }

		internal void Request(int npc, bool turnIn) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				CulturalTreasureSystem.Interact(Main.LocalPlayer, npc, turnIn);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				if (turnIn) {
					int slot = CulturalTreasureSystem.FindOreSlot(Main.LocalPlayer);
					if (slot < 0) {
						return;
					}
					NetMessage.SendData(MessageID.SyncEquipment, -1, -1, null, Main.myPlayer, slot);
				}
				// GetChat runs as the window opens, before vanilla's next player-state sync.
				NetMessage.SendData(MessageID.SyncTalkNPC, -1, -1, null, Main.myPlayer);
				Send(turnIn ? Message.TurnInOre : Message.ReadGoldDialogue, npc);
			}
		}

		internal void SendReward(int player, int slot, ulong instanceId) {
			ModPacket packet = Begin();
			packet.Write((byte)Message.Reward);
			packet.Write((short)slot);
			packet.Write(instanceId);
			packet.Send(player);
		}

		private void Send(Message message, int value) {
			ModPacket packet = Begin();
			packet.Write((byte)message);
			packet.Write((short)value);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			Message message = (Message)reader.ReadByte();
			int value = reader.ReadInt16();
			if (Main.netMode == NetmodeID.Server && sender >= 0 && sender < Main.maxPlayers
				&& message is Message.ReadGoldDialogue or Message.TurnInOre) {
				CulturalTreasureSystem.Interact(Main.player[sender], value, message == Message.TurnInOre);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient && message == Message.Reward
				&& value is >= 0 and < CulturalTreasureSystem.InventorySlots) {
				CulturalTreasureSystem.ApplyReward(Main.LocalPlayer, value, reader.ReadUInt64());
			}
		}
	}
}
