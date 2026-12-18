using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Research;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Secrets.CulturalTreasure
{
	internal enum MaskUpgrade : byte { None, Shiny, Warming, Uplifting, Warding, Peacefull, Chaotic }

	/// <summary>The original Cultural Treasure reward summons the Ghedalari Mask and carries its upgrades.</summary>
	public sealed class AncientGhedalarGoldBar : CogpunkItem
	{
		private static readonly string[] UpgradeNodes = {
			null, ResearchNodes.GhedalariMaskShiny, ResearchNodes.GhedalariMaskWarming, ResearchNodes.GhedalariMaskUplifting,
			ResearchNodes.GhedalariMaskWarding, ResearchNodes.GhedalariMaskPeacefull, ResearchNodes.GhedalariMaskChaotic,
		};

		private MaskUpgrade upgrade;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.DefaultToVanitypet(ModContent.ProjectileType<GhedalariMaskPet>(), ModContent.BuffType<GhedalariMaskBuff>());
			Item.width = 28;
			Item.height = 22;
			Item.maxStack = 1;
			Item.rare = ModContent.RarityType<ArtifactRarity>();
			Item.UseSound = SoundID.Item25;
		}

		public override bool? UseItem(Player player) {
			if (player.whoAmI == Main.myPlayer) {
				player.AddBuff(Item.buffType, 3600);
			}
			return true;
		}

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity,
			int type, int damage, float knockback) => false; // The buff spawns it through SafeSpawn.

		internal static ReadOnlySpan<string> UpgradeNodeNames => UpgradeNodes.AsSpan(1);
		internal static MaskUpgrade UpgradeFor(string node) => (MaskUpgrade)Math.Max(0, Array.IndexOf(UpgradeNodes, node));

		internal bool HasUpgrade(MaskUpgrade tier) => tier >= MaskUpgrade.Peacefull ? upgrade == tier : upgrade >= tier;

		internal void ApplyUpgrade(MaskUpgrade tier, Player owner, int slot) {
			// Retain the bar's candle choice if older character research is being migrated.
			if (tier <= upgrade || upgrade >= MaskUpgrade.Peacefull) {
				return;
			}
			upgrade = tier;
			Item.NetStateChanged();
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				// The slot sync serializes the bar's upgrade and relays it to the other clients.
				NetMessage.SendData(MessageID.SyncEquipment, number: owner.whoAmI, number2: slot);
			}
		}

		public override void SaveData(TagCompound tag) {
			if (upgrade != MaskUpgrade.None) {
				tag["MaskUpgrade"] = UpgradeNodes[(int)upgrade];
			}
		}

		public override void LoadData(TagCompound tag) => upgrade = UpgradeFor(tag.GetString("MaskUpgrade"));

		public override void NetSend(BinaryWriter writer) => writer.Write((byte)upgrade);

		public override void NetReceive(BinaryReader reader) {
			byte tier = reader.ReadByte();
			upgrade = tier <= (byte)MaskUpgrade.Chaotic ? (MaskUpgrade)tier : MaskUpgrade.None;
		}

		internal static AncientGhedalarGoldBar FindCarried(Player player, out int slot) {
			if (player.miscEquips[0].ModItem is AncientGhedalarGoldBar equipped && !equipped.Item.IsAir) {
				slot = PlayerItemSlotID.Misc0;
				return equipped;
			}
			for (int i = 0; i < ArtifactSystem.CursorMirrorSlot; i++) {
				if (player.inventory[i].ModItem is AncientGhedalarGoldBar carried && !carried.Item.IsAir) {
					slot = PlayerItemSlotID.Inventory0 + i;
					return carried;
				}
			}
			slot = -1;
			return null;
		}
	}
}
