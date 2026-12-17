using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Horacio.Items
{
	/// <summary>
	/// Horacio's treasure bag (Expert and Master: <c>ItemDropRule.BossBag</c>, D3 rule 0): what is left of the armour (Rusted Cogs
	/// from his cog pauldron, scraps of his crimson cloth as Silk, Iron or Lead bars from his plate) and the coins of his value.
	/// Classic gets the same directly. The user gave him no loot of his own yet.
	/// </summary>
	public class HoracioBag : CogpunkItem
	{
		public const int MinCogs = 20, MaxCogs = 40;
		public const int MinSilk = 8, MaxSilk = 16;
		public const int MinBars = 10, MaxBars = 20;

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
			itemLoot.Add(ItemDropRule.Common(ModContent.ItemType<RustedCog>(), 1, MinCogs, MaxCogs));
			itemLoot.Add(ItemDropRule.Common(ItemID.Silk, 1, MinSilk, MaxSilk));
			itemLoot.Add(Bars());
			itemLoot.Add(ItemDropRule.CoinsBasedOnNPCValue(ModContent.NPCType<Horacio>()));
		}

		public static void AddContents(LeadingConditionRule classic) {
			classic.OnSuccess(ItemDropRule.Common(ModContent.ItemType<RustedCog>(), 1, MinCogs, MaxCogs));
			classic.OnSuccess(ItemDropRule.Common(ItemID.Silk, 1, MinSilk, MaxSilk));
			classic.OnSuccess(Bars());
		}

		/// <summary>Iron or Lead bars from his plate, either one (D3 rule 13: both ores of a pair).</summary>
		private static IItemDropRule Bars() {
			return new OneFromRulesRule(1, ItemDropRule.Common(ItemID.IronBar, 1, MinBars, MaxBars),
				ItemDropRule.Common(ItemID.LeadBar, 1, MinBars, MaxBars));
		}
	}

	/// <summary>
	/// The Cultist Flyer calls Horacio, Co'ghuun Prelate, at night in Hardmode (<see cref="HoracioSummon"/>).
	/// Cog Cultists rarely drop it. The Last Ghedalari stocks it for rematches.
	/// </summary>
	[LegacyName("KnightsOath")]
	public class CultistFlyer : CogpunkItem
	{
		public const int DropDenominator = 100;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 3;
			ItemID.Sets.SortingPriorityBossSpawns[Type] = 6;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 30;
			Item.maxStack = 20;
			Item.value = Item.sellPrice(silver: 50);
			Item.rare = ItemRarityID.LightRed;
			Item.useAnimation = 45;
			Item.useTime = 45;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.consumable = true;
		}

		public override void ModifyResearchSorting(ref ContentSamples.CreativeHelper.ItemGroup itemGroup) {
			itemGroup = ContentSamples.CreativeHelper.ItemGroup.BossSpawners;
		}

		public override bool CanUseItem(Player player) => HoracioSummon.CanSummon(player);

		public override bool? UseItem(Player player) {
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.5f, Volume = 0.8f }, player.Center);
				for (int i = 0; i < 12 && CogpunkClientConfig.RollEffect(); i++) {
					if (SafeSpawn.TryNewDust(player.Top + new Vector2(player.direction * 6f, -6f), 0, 0, DustID.CursedTorch, out Dust d)) {
						d.velocity = Main.rand.NextVector2Circular(2f, 2f) - Vector2.UnitY;
						d.noGravity = true;
					}
				}
			}
			if (player.whoAmI == Main.myPlayer) {
				HoracioSummon.Request(player);
			}
			return true;
		}
	}
}
