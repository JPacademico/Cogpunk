using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus.Items
{
	/// <summary>
	/// Mechactus's Expert/Master treasure bag: desert cactus plating, meteorite alloy bars, and its coin value.
	/// The <see cref="Manuals.Items.CactusSchematic"/> drops separately once per fighting player on the first world kill.
	/// </summary>
	public class MechactusBag : CogpunkItem
	{
		public const int MinCactus = 40, MaxCactus = 60;
		public const int MinMeteoriteBars = 15, MaxMeteoriteBars = 25;

		public override void SetStaticDefaults() {
			ItemID.Sets.BossBag[Type] = true;
			Item.ResearchUnlockCount = 3;
		}

		public override void SetDefaults() {
			Item.maxStack = Item.CommonMaxStack;
			Item.consumable = true;
			Item.width = 32;
			Item.height = 32;
			Item.rare = ItemRarityID.Purple;
			Item.expert = true;
		}

		public override bool CanRightClick() => true;

		public override void ModifyItemLoot(ItemLoot itemLoot) {
			AddContents(itemLoot);
			itemLoot.Add(ItemDropRule.CoinsBasedOnNPCValue(ModContent.NPCType<Mechactus>()));
		}

		public static void AddContents(ILoot loot) {
			loot.Add(ItemDropRule.Common(ItemID.Cactus, 1, MinCactus, MaxCactus));
			loot.Add(ItemDropRule.Common(ItemID.MeteoriteBar, 1, MinMeteoriteBars, MaxMeteoriteBars));
		}

		public static void AddContents(LeadingConditionRule classic) {
			classic.OnSuccess(ItemDropRule.Common(ItemID.Cactus, 1, MinCactus, MaxCactus));
			classic.OnSuccess(ItemDropRule.Common(ItemID.MeteoriteBar, 1, MinMeteoriteBars, MaxMeteoriteBars));
		}
	}

	/// <summary>
	/// Meteor Cactus Pod: sold by the Last Ghedalari after Mechactus has been defeated so players can refight
	/// Mechactus in the Desert at any time.
	/// </summary>
	public class MeteorCactusPod : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 3;
			ItemID.Sets.SortingPriorityBossSpawns[Type] = 12;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 32;
			Item.maxStack = 20;
			Item.value = Item.buyPrice(gold: 5);
			Item.rare = ItemRarityID.LightRed;
			Item.useAnimation = 30;
			Item.useTime = 30;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.consumable = true;
		}

		public override void ModifyResearchSorting(ref ContentSamples.CreativeHelper.ItemGroup itemGroup) {
			itemGroup = ContentSamples.CreativeHelper.ItemGroup.BossSpawners;
		}

		public override bool CanUseItem(Player player) => MechactusSummon.CanUsePod(player);

		public override bool? UseItem(Player player) {
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item52 with { Pitch = 0.1f, Volume = 0.85f }, player.Center);
				if (CogpunkClientConfig.RollEffect()) {
					for (int i = 0; i < 14; i++) {
						if (SafeSpawn.TryNewDust(player.Top, 4, 4, i % 2 == 0 ? DustID.Meteorite : DustID.OasisCactus, out Dust d)) {
							d.velocity = Main.rand.NextVector2Circular(2.6f, 2.6f) - Vector2.UnitY * 1.4f;
							d.noGravity = true;
						}
					}
				}
			}
			MechactusSummon.RequestFromPod(player);
			return true;
		}
	}
}
