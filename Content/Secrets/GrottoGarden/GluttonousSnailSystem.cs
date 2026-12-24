using System;
using System.IO;
using System.Text;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>
	/// "Gluttonous Snail", a pre-Hardmode secret quest (0.73.0, user: "add a new pre hardmode secret quest called "Gluttonous Snail" that
	/// is unlocked after a player finds and talks with the Magical Snail ... that asks for 20 of each biome flower/plant (Moonglow,
	/// daybloom, etc...). the quest completes once a player brings all the flowers to the snail and rewards a new artifact usable item
	/// called "Eternal Fruit"").
	/// <para>The herbs are vanilla's seven, <see cref="Needed"/> of each. The snail eats what it is brought, some today and some
	/// tomorrow, from any player: the world keeps the count (saved, sent with the world data). The last flower completes the quest: the
	/// Eternal Fruit (<see cref="EternalFruit"/>, an artifact: once per world) for the player who brought it.</para>
	/// <para><b>Failed for good</b> (0.74.0, user: "if more than 30% of the garden grotto is destroied the snail gets pissed and puffs with
	/// magic making the quest failed forever"): once the snail has left its ruined garden (<see cref="GrottoGardenSystem.Gone"/>) an
	/// unfinished quest can never be finished in that world. A quest already done stays done.</para>
	/// <para>The server decides; a client takes the flowers out of its own bags and asks with <see cref="SnailFlowersPacket"/>, and what the
	/// snail didn't need (two players at once) comes back.</para>
	/// </summary>
	public sealed class GluttonousSnailSystem : ModSystem
	{
		public const int Needed = 20, Kinds = 7;
		public const float Reach = 24f * 16f;                    // px from the snail's seat: the server's own check (a player talks within a few tiles)
		public const string TextKey = "Mods.Cogpunk.Secrets.GluttonousSnail.";
		public static readonly Color TextColour = new(140, 238, 128), AngryColour = new(236, 113, 40);

		private static readonly int[] herbs = {
			ItemID.Daybloom, ItemID.Moonglow, ItemID.Blinkroot, ItemID.Deathweed, ItemID.Waterleaf, ItemID.Fireblossom, ItemID.Shiverthorn,
		};
		private static readonly byte[] given = new byte[Kinds];
		private static int foundFlag = -1, doneFlag = -1;

		public static bool Found => foundFlag >= 0 && WorldFlagSystem.Get(foundFlag);
		public static bool Done => doneFlag >= 0 && WorldFlagSystem.Get(doneFlag);
		/// <summary>The snail is gone and was never full: over, for good.</summary>
		public static bool Failed => GrottoGardenSystem.Gone && !Done;

		public static int Herb(int k) => herbs[Math.Clamp(k, 0, Kinds - 1)];
		public static int Given(int k) => k >= 0 && k < Kinds ? given[k] : 0;
		public static int Total => Needed * Kinds;
		public static int TotalGiven {
			get {
				int sum = 0;
				for (int k = 0; k < Kinds; k++) {
					sum += given[k];
				}
				return sum;
			}
		}

		/// <summary>The quest log's line: why it failed, or the count, and how the garden fares once somebody has hurt it; null once it is
		/// done.</summary>
		public static string StatusText => Done ? null : Failed ? Language.GetTextValue(TextKey + "FailedStatus")
			: Language.GetTextValue(TextKey + "Status", TotalGiven, Total)
				+ (GrottoGardenSystem.Ruin > 0 ? "\n" + Language.GetTextValue(TextKey + "RuinStatus", GrottoGardenSystem.Ruin, (int)(GrottoGardenSystem.RuinLimit * 100f)) : "");

		public override void Load() {
			foundFlag = WorldFlagSystem.Register("GluttonousSnailFound");
			doneFlag = WorldFlagSystem.Register("GluttonousSnailDone");
		}

		public override void Unload() {
			foundFlag = doneFlag = -1;
		}

		public override void ClearWorld() {
			Array.Clear(given);
		}

		public override void SaveWorldData(TagCompound tag) {
			if (TotalGiven > 0) {
				tag["snailFlowers"] = (byte[])given.Clone();
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			byte[] saved = tag.ContainsKey("snailFlowers") ? tag.GetByteArray("snailFlowers") : null;
			for (int k = 0; k < Kinds; k++) {
				given[k] = saved != null && k < saved.Length ? Math.Min(saved[k], (byte)Needed) : (byte)0;
			}
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write(given, 0, Kinds);
		}

		public override void NetReceive(BinaryReader reader) {
			for (int k = 0; k < Kinds; k++) {
				given[k] = Math.Min(reader.ReadByte(), (byte)Needed);
			}
		}

		private static bool Near(Player player) => GrottoGardenSystem.Exists && player != null && player.active && !player.dead
			&& Vector2.DistanceSquared(player.Center, GrottoGardenSystem.Seat) < Reach * Reach;

		// ---- the local player --------------------------------------------------------------------------------------------------

		/// <summary>The local player talks to the snail: the quest is the world's.</summary>
		internal static void Talk() {
			if (Found) {
				return;
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<SnailFoundPacket>().Send();
			}
			else if (Main.netMode == NetmodeID.SinglePlayer) {
				MarkFound();
			}
		}

		/// <summary>The local player gives the snail every flower it still wants, out of the inventory (and an open Void Bag). Returns how
		/// many it had to give.</summary>
		internal static int GiveFrom(Player player) {
			if (Done || Failed || !GrottoGardenSystem.Exists) {
				return 0;
			}
			Span<byte> flowers = stackalloc byte[Kinds];
			int total = 0;
			for (int k = 0; k < Kinds; k++) {
				int want = Needed - given[k];
				int had = want;
				Take(player.inventory, Main.InventorySlotsTotal, herbs[k], ref want);
				if (player.useVoidBag()) {
					Take(player.bank4.item, player.bank4.item.Length, herbs[k], ref want);
				}
				flowers[k] = (byte)(had - want);
				total += had - want;
			}
			if (total == 0) {
				return 0;
			}
			Recipe.FindRecipes();
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<SnailFlowersPacket>().Send(flowers);
			}
			else {
				Eat(player, flowers);
			}
			return total;
		}

		private static void Take(Item[] slots, int count, int type, ref int want) {
			for (int s = 0; s < count && s < slots.Length && want > 0; s++) {
				Item item = slots[s];
				if (item == null || item.IsAir || item.type != type) {
					continue;
				}
				int n = Math.Min(want, item.stack);
				want -= n;
				item.stack -= n;
				if (item.stack <= 0) {
					item.TurnToAir();
				}
			}
		}

		/// <summary>What it still wants, for its talk: each herb's icon, name and count, two a line.</summary>
		public static string List() {
			StringBuilder text = new();
			for (int k = 0; k < Kinds; k++) {
				bool full = given[k] >= Needed;
				text.Append("[i:").Append(herbs[k]).Append("] ").Append(Lang.GetItemNameValue(herbs[k])).Append(full ? " [c/8CEE80:" : " [c/F6E7A1:")
					.Append(given[k]).Append('/').Append(Needed).Append(']').Append(k % 2 == 1 ? "\n" : "    ");
			}
			return text.ToString().TrimEnd();
		}

		// ---- the server, or a single player ------------------------------------------------------------------------------------

		internal static void MarkFound() {
			if (Found || foundFlag < 0) {
				return;
			}
			WorldFlagSystem.Flag(foundFlag) = true;
			Say("Found");
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		public static void MarkFound(Player player) {
			if (Near(player)) {
				MarkFound();
			}
		}

		/// <summary>The snail eats what <paramref name="player"/> brought; what it doesn't need (or all of it, refused) goes back to them.</summary>
		public static void Eat(Player player, ReadOnlySpan<byte> flowers) {
			bool welcome = !Done && !Failed && Near(player);
			int eaten = 0, kinds = 0;
			for (int k = 0; k < Kinds && k < flowers.Length; k++) {
				int brought = Math.Min((int)flowers[k], Needed), n = welcome ? Math.Min(brought, Needed - given[k]) : 0;
				given[k] += (byte)n;
				eaten += n;
				kinds |= n > 0 ? 1 << k : 0;
				if (brought > n && player != null && player.active) {
					SafeSpawn.TryNewItem(new EntitySource_WorldEvent(), player.Hitbox, herbs[k], brought - n, out _);
				}
			}
			if (eaten == 0) {
				return;
			}
			MarkFound();
			bool full = TotalGiven >= Total;
			if (full) {
				Complete(player);
			}
			MagicalSnail.React(full, kinds);
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		private static void Complete(Player player) {
			WorldFlagSystem.Flag(doneFlag) = true;
			int fruit = ModContent.ItemType<EternalFruit>();
			if (ArtifactSystem.Available(fruit) && SafeSpawn.TryNewItem(new EntitySource_WorldEvent(), player.Hitbox, fruit, 1, out _)) {
				ArtifactSystem.MarkDropped(fruit);
			}
			Say("Complete");
		}

		/// <summary>Server or a single player: half of what it stands is done to its garden.</summary>
		internal static void TellUpset() => Say("Upset", AngryColour);

		/// <summary>Server or a single player: it is gone, and an unfinished quest with it.</summary>
		internal static void TellGone() {
			Say("Gone", AngryColour);
			if (!Done) {
				Say("Failed", AngryColour);
			}
		}

		private static void Say(string key, Color? colour = null) {
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(TextKey + key), colour ?? TextColour);
			}
			else {
				Main.NewText(Language.GetTextValue(TextKey + key), colour ?? TextColour);
			}
		}
	}

	/// <summary>Client -> server: "I am talking to the snail." Checked: the sender alive and by it.</summary>
	public sealed class SnailFoundPacket : CogpunkPacket
	{
		public void Send() {
			ModPacket packet = Begin();
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode == NetmodeID.Server && sender >= 0 && sender < Main.maxPlayers) {
				GluttonousSnailSystem.MarkFound(Main.player[sender]);
			}
		}
	}

	/// <summary>Client -> server: the flowers a player gave (already out of its bags): one count a kind. The server checks the sender, the
	/// place and what is still needed; the rest is dropped back at the sender's feet.</summary>
	public sealed class SnailFlowersPacket : CogpunkPacket
	{
		public void Send(ReadOnlySpan<byte> flowers) {
			ModPacket packet = Begin();
			for (int k = 0; k < GluttonousSnailSystem.Kinds; k++) {
				packet.Write(flowers[k]);
			}
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			Span<byte> flowers = stackalloc byte[GluttonousSnailSystem.Kinds];
			for (int k = 0; k < flowers.Length; k++) {
				flowers[k] = reader.ReadByte();
			}
			if (Main.netMode == NetmodeID.Server && sender >= 0 && sender < Main.maxPlayers && Main.player[sender].active) {
				GluttonousSnailSystem.Eat(Main.player[sender], flowers);
			}
		}
	}
}
