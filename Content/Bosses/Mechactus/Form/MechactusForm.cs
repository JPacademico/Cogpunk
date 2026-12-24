using System;
using System.IO;
using Cogpunk.Content.Research;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>
	/// The Mechactus Core's keys (user: "The button to activate has to be defined by the player on config"; 0.65.0: Upgraded's
	/// attack "player has to set button" and Self Destruction "with a configurable button"): mod keybinds with no default ("None" is
	/// never pressed, tModLoader 1.4.4: <c>KeyConfiguration.Processkey</c> matches pressed key names), so none does anything until
	/// the player binds it in Settings &gt; Controls.
	/// </summary>
	public sealed class MechactusFormSystem : ModSystem
	{
		public const string Unbound = "None";

		public static ModKeybind Transform { get; private set; }
		/// <summary>The pressurized spike (<see cref="ResearchNodes.CoreUpgraded"/>).</summary>
		public static ModKeybind Rail { get; private set; }
		/// <summary>Self Destruction (<see cref="ResearchNodes.CoreSelfDestruct"/>).</summary>
		public static ModKeybind SelfDestruct { get; private set; }

		public override void Load() {
			Transform = KeybindLoader.RegisterKeybind(Mod, "MechactusTransform", Unbound);
			Rail = KeybindLoader.RegisterKeybind(Mod, "MechactusRail", Unbound);
			SelfDestruct = KeybindLoader.RegisterKeybind(Mod, "MechactusSelfDestruct", Unbound);
		}

		public override void Unload() {
			Transform = null;
			Rail = null;
			SelfDestruct = null;
		}

		/// <summary>The first key bound to <paramref name="keybind"/>, or null when none is (clients only).</summary>
		public static string BoundKey(ModKeybind keybind) {
			if (Main.dedServ || keybind == null) {
				return null;
			}
			try {
				foreach (string key in keybind.GetAssignedKeys()) {
					if (!string.IsNullOrWhiteSpace(key) && key != Unbound) {
						return key;
					}
				}
			}
			catch (Exception) {
				// the input profile isn't ready (the main menu): no key to show
			}
			return null;
		}
	}

	/// <summary>Transformed: the player is a Mechactus (<see cref="MechactusFormPlayer"/>). Right-clicking it ends the form.</summary>
	public class MechactusFormBuff : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			MechactusFormPlayer form = player.GetModPlayer<MechactusFormPlayer>();
			form.Form = true;
			form.TimeLeft = player.buffTime[buffIndex];
		}

		public override void ModifyBuffText(ref string buffName, ref string tip, ref int rare) {
			Player p = Main.LocalPlayer;
			if (p == null || !p.active) {
				return;
			}
			ResearchPlayer research = MechactusCoreChain.Of(p);
			tip = Mod.GetLocalization("Buffs.MechactusFormBuff.Plating").Format(Math.Max(0, p.GetModPlayer<MechactusFormPlayer>().MechLife),
				MechactusCoreChain.MaxLife(research), MechactusCoreChain.Armor(research)) + "\n" + tip;
			if (MechactusCoreChain.Has(research, ResearchNodes.CoreUpgraded)) {
				tip += "\n" + KeyLine("Rail", MechactusFormSystem.Rail);
			}
			if (MechactusCoreChain.Has(research, ResearchNodes.CoreSelfDestruct)) {
				tip += "\n" + KeyLine("SelfDestruct", MechactusFormSystem.SelfDestruct);
			}
		}

		private string KeyLine(string which, ModKeybind keybind) {
			string key = MechactusFormSystem.BoundKey(keybind);
			return Mod.GetLocalization("Items.MechactusCore." + which + (key == null ? "Unbound" : "Bound")).Format(key ?? "");
		}
	}

	/// <summary>The Mechactus Core recharging: kept through death (vanilla clears other buffs on death) and, since its three minutes
	/// (0.65.0), saved with the character like the Jade Nova's, so leaving the world doesn't skip it.</summary>
	public class MechactusCooldownBuff : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>Hearts stay on the ground while their finder is a Mechactus: it can't heal (0.65.0), so they aren't wasted.</summary>
	public sealed class MechactusFormHearts : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) =>
			entity.type is ItemID.Heart or ItemID.CandyApple or ItemID.CandyCane;

		public override bool CanPickup(Item item, Player player) => !player.GetModPlayer<MechactusFormPlayer>().Form;
	}

	/// <summary>Owner -&gt; server -&gt; everyone else: a transformed player's gun aim (1.5 degree steps) and whether they fire.</summary>
	public sealed class MechactusFormAimPacket : CogpunkPacket
	{
		public void Send(int player, float aim, bool firing, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write((sbyte)Math.Clamp((int)MathF.Round(aim / MechactusFormPlayer.SyncStep), sbyte.MinValue, sbyte.MaxValue));
			packet.Write(firing);
			packet.Send(-1, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte();
			float aim = reader.ReadSByte() * MechactusFormPlayer.SyncStep;
			bool firing = reader.ReadBoolean();
			if (player < 0 || player >= Main.maxPlayers || (Main.netMode == NetmodeID.Server && player != sender)) {
				return;
			}
			Player p = Main.player[player];
			if (p == null || !p.active || player == Main.myPlayer) {
				return;
			}
			p.GetModPlayer<MechactusFormPlayer>().Receive(aim, firing);
			if (Main.netMode == NetmodeID.Server) {
				Send(player, aim, firing, sender);
			}
		}
	}
}
