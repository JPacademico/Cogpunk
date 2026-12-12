using System;
using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	public sealed class GemRobeSetHooks : ModSystem
	{
		public override void Load() {
			try {
				On_Player.UpdateArmorSets += CompleteMagicSet;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.GemRobeSets", e);
			}
		}

		// There is no tModLoader hook to substitute a piece in vanilla's set checks. UpdateArmorSets checks
		// the player's equip slots, so lend it the matching body slot only for that call. UpdateEquips and
		// ItemLoader.UpdateArmorSet still see the actual robe, and rendering sees its restored slot.
		private static void CompleteMagicSet(On_Player.orig_UpdateArmorSets orig, Player player, int playerIndex) {
			int setBody = GetMagicSetBody(player.armor[0].type, player.armor[2].type);
			if (setBody == ItemID.None || !ResearchRecipes.IsGemRobeForArmorSet(player.armor[1].type)
				|| !ContentSamples.ItemsByType.TryGetValue(setBody, out Item matchingBody)) {
				orig(player, playerIndex);
				return;
			}

			int robeSlot = player.body;
			player.body = matchingBody.bodySlot;
			try {
				orig(player, playerIndex);
			}
			finally {
				player.body = robeSlot;
			}
		}

		private static int GetMagicSetBody(int head, int legs) => (head, legs) switch {
			(ItemID.MeteorHelmet, ItemID.MeteorLeggings) => ItemID.MeteorSuit,
			(ItemID.JungleHat or ItemID.AncientCobaltHelmet, ItemID.JunglePants or ItemID.AncientCobaltLeggings) => ItemID.JungleShirt,
			(ItemID.CobaltHat, ItemID.CobaltLeggings) => ItemID.CobaltBreastplate,
			(ItemID.PalladiumHeadgear, ItemID.PalladiumLeggings) => ItemID.PalladiumBreastplate,
			(ItemID.MythrilHood, ItemID.MythrilGreaves) => ItemID.MythrilChainmail,
			(ItemID.OrichalcumHeadgear, ItemID.OrichalcumLeggings) => ItemID.OrichalcumBreastplate,
			(ItemID.AdamantiteHeadgear, ItemID.AdamantiteLeggings) => ItemID.AdamantiteBreastplate,
			(ItemID.TitaniumHeadgear, ItemID.TitaniumLeggings) => ItemID.TitaniumBreastplate,
			(ItemID.HallowedHeadgear or ItemID.AncientHallowedHeadgear, ItemID.HallowedGreaves or ItemID.AncientHallowedGreaves) => ItemID.HallowedPlateMail,
			(ItemID.AncientBattleArmorHat, ItemID.AncientBattleArmorPants) => ItemID.AncientBattleArmorShirt,
			(ItemID.ApprenticeHat, ItemID.ApprenticeTrousers) => ItemID.ApprenticeRobe,
			(ItemID.ChlorophyteHeadgear, ItemID.ChlorophyteGreaves) => ItemID.ChlorophytePlateMail,
			(ItemID.SpectreHood or ItemID.SpectreMask, ItemID.SpectrePants) => ItemID.SpectreRobe,
			(ItemID.ApprenticeAltHead, ItemID.ApprenticeAltPants) => ItemID.ApprenticeAltShirt, // Dark Artist
			(ItemID.NebulaHelmet, ItemID.NebulaLeggings) => ItemID.NebulaBreastplate,
			_ => ItemID.None,
		};
	}
}
