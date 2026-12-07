using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Content.QualityOfLife.SharedChests
{
	public static class SharedChestClient
	{
		private const int GrantTicks = 60;
		private const int NoteTicks = 75;
		private static int chest = -1;
		private static uint session, grantedAt;
		private static byte scope = SharedChestSystem.None, requested = SharedChestSystem.None;
		private static ulong reservations;
		private static int depth, noteTicks;
		private static bool observed;
		private static LegacyGameInterfaceLayer noteLayer;
		private static string noteText;

		public static void Reset() {
			chest = -1;
			session = 0;
			scope = requested = SharedChestSystem.None;
			reservations = 0;
			depth = noteTicks = 0;
			observed = false;
		}

		private static bool Managed => Main.netMode == NetmodeID.MultiplayerClient && session != 0;

		private static bool Viewing => Managed && Main.LocalPlayer?.chest == chest;

		internal static bool Allow(byte wanted, bool attempt) {
			if (!Managed) {
				return true;
			}
			if (!Viewing || Main.LocalPlayer.dead) {
				return false;
			}
			observed = true;
			if (scope == SharedChestSystem.Solo) {
				return true;
			}
			if (!attempt) {
				return false;
			}
			if (scope == wanted || scope == SharedChestSystem.WholeChest) {
				depth++;
				noteTicks = 0;
				return true;
			}
			if (depth != 0) {
				return false;
			}
			if (scope != SharedChestSystem.None) {
				Release();
			}
			if (requested != wanted) {
				requested = wanted;
				Send(SharedChestPacket.Op.Request, wanted);
			}
			if (noteTicks == 0) {
				noteText = Language.GetTextValue("Mods.Cogpunk.SharedChests.Waiting");
			}
			noteTicks = NoteTicks;
			return false;
		}

		internal static void Finish() {
			if (depth > 0 && --depth == 0) {
				Release();
			}
		}

		internal static bool Hidden(int slot) => Viewing && (uint)slot < Chest.maxItems
			&& (reservations & (1UL << slot)) != 0;

		internal static void Update() {
			if (!Managed) {
				return;
			}
			if (Viewing) {
				observed = true;
			}
			else if (observed) {
				Reset();
				return;
			}
			if (noteTicks > 0) {
				noteTicks--;
			}
			if (scope <= SharedChestSystem.WholeChest && depth == 0 && Main.GameUpdateCount - grantedAt >= GrantTicks) {
				Release();
			}
		}

		internal static void Receive(SharedChestPacket.Op op, int index, uint id, byte slot, ulong mask) {
			if (op == SharedChestPacket.Op.Open) {
				Reset();
				chest = index;
				session = id;
				scope = slot;
				return;
			}
			if (index != chest || id != session) {
				return;
			}
			switch (op) {
				case SharedChestPacket.Op.Grant:
					scope = slot;
					grantedAt = Main.GameUpdateCount;
					reservations &= ~SharedChestSystem.Mask(slot);
					if (requested != slot && slot != SharedChestSystem.Solo) {
						Release();
						if (requested != SharedChestSystem.None) {
							Send(SharedChestPacket.Op.Request, requested);
						}
						break;
					}
					requested = SharedChestSystem.None;
					if (noteTicks > 0) {
						noteText = Language.GetTextValue("Mods.Cogpunk.SharedChests.Ready");
						SoundEngine.PlaySound(SoundID.MenuTick);
					}
					break;
				case SharedChestPacket.Op.ReturnGrant:
					if (scope != SharedChestSystem.None && scope == slot) {
						Release();
					}
					break;
				case SharedChestPacket.Op.Reservations:
					reservations = mask;
					break;
			}
		}

		private static void Release() {
			byte released = scope;
			scope = SharedChestSystem.None;
			noteTicks = 0;
			Send(SharedChestPacket.Op.Release, released);
		}

		private static void Send(SharedChestPacket.Op op, byte slot) =>
			ModContent.GetInstance<SharedChestPacket>().Send(op, chest, session, slot);

		internal static void AddNoteLayer(List<GameInterfaceLayer> layers) {
			int index = layers.FindIndex(static l => l.Name == "Vanilla: Mouse Text");
			if (index >= 0) {
				noteLayer ??= new LegacyGameInterfaceLayer("Cogpunk: Shared Chest Note", DrawNote, InterfaceScaleType.UI);
				layers.Insert(index, noteLayer);
			}
		}

		internal static void Unload() {
			noteLayer = null;
			noteText = null;
			Reset();
		}

		private static bool DrawNote() {
			if (noteTicks > 0 && Main.playerInventory && Viewing) {
				float fade = MathHelper.Clamp(noteTicks / 15f, 0f, 1f);
				Utils.DrawBorderString(Main.spriteBatch, noteText, new Vector2(Main.mouseX + 18f, Main.mouseY - 26f),
					new Color(223, 185, 78) * fade, 0.85f);
			}
			return true;
		}
	}
}
