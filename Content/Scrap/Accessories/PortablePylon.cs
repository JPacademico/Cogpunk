using System.IO;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.GameInput;
using Terraria.ID;
using Terraria.Localization;
using Terraria.Map;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Content.Scrap.Accessories
{
	public sealed class PortablePylon : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			CogpunkSets.ScrappyTrunkTrinket[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 30;
			Item.accessory = true;
			Item.value = Item.sellPrice(silver: 40);
			Item.rare = ItemRarityID.Blue;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) => player.GetModPlayer<PortablePylonPlayer>().Equipped = true;
	}

	public sealed class PortablePylonPlayer : ModPlayer
	{
		internal bool Equipped { get; set; }

		public override void ResetEffects() => Equipped = false;

		internal static bool IsWearer(Player player) => player.active && !player.dead && !player.ghost
			&& player.TryGetModPlayer(out PortablePylonPlayer pylon) && pylon.Equipped;
	}

	public sealed class PortablePylonMapLayer : ModMapLayer
	{
		private Asset<Texture2D> icon;

		public override void Load() {
			if (!Main.dedServ) {
				icon = DepthLayers.RequestOptional("Cogpunk/Content/Scrap/Accessories/PortablePylon");
			}
		}

		public override void Unload() => icon = null;

		public override void Draw(ref MapOverlayDrawContext context, ref string text) {
			if (Main.netMode != NetmodeID.MultiplayerClient || !Main.mapFullscreen || Main.LocalPlayer.dead || icon?.IsLoaded != true) {
				return;
			}
			bool canUse = TeleportPylonsSystem.IsPlayerNearAPylon(Main.LocalPlayer)
				&& (Main.DroneCameraTracker == null || !Main.DroneCameraTracker.IsInUse());
			Color tint = canUse ? Color.White : Color.Gray * 0.55f;
			foreach (Player wearer in Main.ActivePlayers) {
				if (wearer.whoAmI == Main.myPlayer || !PortablePylonPlayer.IsWearer(wearer)) {
					continue;
				}
				Vector2 position = wearer.Center / 16f - new Vector2(0f, 2f);
				if (!context.Draw(icon.Value, position, tint, new SpriteFrame(1, 1), 0.8f, 1.1f, Alignment.Center).IsMouseOver) {
					continue;
				}
				Main.cancelWormHole = true;
				text = Language.GetTextValue("Mods.Cogpunk.PortablePylon.MapLabel", wearer.name);
				if (Main.mouseLeft && Main.mouseLeftRelease) {
					Main.mouseLeftRelease = false;
					Main.mapFullscreen = false;
					PlayerInput.LockGamepadButtons("MouseLeft");
					ModContent.GetInstance<PortablePylonRequest>().Send(wearer.whoAmI);
					SoundEngine.PlaySound(SoundID.MenuTick);
				}
			}
		}
	}

	/// <summary>Only the wearer index crosses the wire. The server finds the current equipment and a safe arrival point.</summary>
	public sealed class PortablePylonRequest : CogpunkPacket
	{
		public void Send(int wearer) {
			ModPacket packet = Begin();
			packet.Write((byte)wearer);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int destination = reader.ReadByte();
			if (Main.netMode != NetmodeID.Server || (uint)sender >= Main.maxPlayers || (uint)destination >= Main.maxPlayers
				|| sender == destination || Main.player[sender] is not { active: true, dead: false, ghost: false } traveller) {
				return;
			}
			Player wearer = Main.player[destination];
			if (!PortablePylonPlayer.IsWearer(wearer) || !TryArrival(traveller, wearer, out Point16 tile)) {
				ChatHelper.SendChatMessageToClient(NetworkText.FromKey("Mods.Cogpunk.PortablePylon.Unavailable"), Color.Yellow, sender);
				return;
			}
			// Victory pylons have no biome or destination NPC count. Use the normal safety, source and teleport checks.
			Main.PylonSystem.HandleTeleportRequest(new TeleportPylonInfo { PositionInTiles = tile, TypeOfPylon = TeleportPylonType.Victory }, sender);
		}

		internal static bool TryArrival(Player traveller, Player wearer, out Point16 tile) {
			tile = default;
			if (!MathSafety.IsFinite(wearer.Center) || traveller.width <= 0 || traveller.height <= 0) {
				return false;
			}
			Vector2 clickOffset = new(traveller.width * 0.5f, traveller.height - traveller.HeightOffsetBoost);
			Point anchor = (wearer.Bottom - clickOffset).ToTileCoordinates();
			Vector2 feet = anchor.ToWorldCoordinates() + clickOffset;
			if (!SpawnSpots.TryFindClear(feet, traveller.width, traveller.height, 3, out Vector2 clear)) {
				return false;
			}
			Point arrival = (clear - clickOffset).ToTileCoordinates();
			tile = new Point16(arrival.X, arrival.Y);
			return true;
		}
	}
}
