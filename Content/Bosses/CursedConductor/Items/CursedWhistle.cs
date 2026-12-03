using Cogpunk.Content.OldBrassTown;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.CursedConductor.Items
{
	/// <summary>
	/// The Cursed Whistle: blown inside the town, it calls him (ExampleMod 1.4.4's <c>MinionBossSummonItem</c>:
	/// <c>NPC.SpawnOnPlayer</c> in singleplayer, a <c>SpawnBossUseLicenseStartEvent</c> message from a multiplayer
	/// client, which the server answers with the same call).
	/// <para>0.10.1 (user, 2026-12-02: "there should be only the cursed whistle so the boss summon is simplified. remove
	/// broken whistle and make so its the cursed whistle that is found on the brass chest. Also make it a infinite use
	/// istead of a consumable"): it is found in the bank vault's locked Brass Strongbox (<c>OldBrassTownPass.StockVault</c>)
	/// and is never used up, so it calls him again and again. The Broken Whistle it used to be made from is gone: a saved one loads as this whistle
	/// (<see cref="LegacyNameAttribute"/>). Once he is beaten the Friendo-bot sells it too (every boss's summon is in his
	/// shop), for a whistle lost.</para>
	/// </summary>
	[LegacyName("BrokenWhistle")]
	public class CursedWhistle : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			ItemID.Sets.SortingPriorityBossSpawns[Type] = 12;
		}

		public override void SetDefaults() {
			Item.width = 32;                                    // the 16x16 sprite at 2x (0.10.0)
			Item.height = 32;
			Item.maxStack = 1;                                  // never used up (0.10.1): one is all a player needs
			Item.value = Item.sellPrice(silver: 50);
			Item.rare = ItemRarityID.Orange;
			Item.useAnimation = 45;
			Item.useTime = 45;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.consumable = false;
		}

		/// <summary>A save from before 0.10.1 may hold a stack of them (they stacked to 20, and a Broken Whistle loads as one):
		/// one is all anyone needs now, so a stack over <c>maxStack</c> is cut back (no item handling meets an
		/// over-full stack).</summary>
		public override void UpdateInventory(Player player) {
			if (Item.stack > Item.maxStack) {
				Item.stack = Item.maxStack;
			}
		}

		public override void ModifyResearchSorting(ref ContentSamples.CreativeHelper.ItemGroup itemGroup) {
			itemGroup = ContentSamples.CreativeHelper.ItemGroup.BossSpawners;
		}

		/// <summary>Only inside Old Brass Town, and only while he isn't already here (the server's own check for the spawn
		/// message is <c>!NPC.AnyNPCs</c> too).</summary>
		public override bool CanUseItem(Player player) {
			return OldBrassTownSystem.Contains(player.Center) && !NPC.AnyNPCs(ModContent.NPCType<CursedConductor>());
		}

		public override bool? UseItem(Player player) {
			if (player.whoAmI == Main.myPlayer) {
				SoundEngine.PlaySound(SoundID.DD2_WyvernScream with { Pitch = 0.6f, Volume = 0.7f }, player.Center);   // a whistle in the dark
				int type = ModContent.NPCType<CursedConductor>();
				if (Main.netMode != NetmodeID.MultiplayerClient) {
					NPC.SpawnOnPlayer(player.whoAmI, type);
				}
				else {
					NetMessage.SendData(MessageID.SpawnBossUseLicenseStartEvent, number: player.whoAmI, number2: type);
				}
			}
			return true;
		}
	}
}
