using Cogpunk.Content.Secrets.Ruins.Items;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro.Items
{
	/// <summary>
	/// Bezorro's treasure bag (Expert and Master: <c>ItemDropRule.BossBag</c>, D3 rule 0): the ruins' stone from his hall (Fundamental
	/// Bricks and glowing Fundamental Runes) and the coins of his value. Classic gets the same stone directly. His own helmet
	/// falls once a world (<see cref="RhinoHelmet"/>); the other prize is the ruins' Fundamental Stone, whose shield breaks with him.
	/// </summary>
	public class BezorroBag : CogpunkItem
	{
		public const int MinBricks = 30, MaxBricks = 60;
		public const int MinRunes = 15, MaxRunes = 30;

		public override void SetStaticDefaults() {
			ItemID.Sets.BossBag[Type] = true;
			Item.ResearchUnlockCount = 3;
		}

		public override void SetDefaults() {
			Item.maxStack = Item.CommonMaxStack;
			Item.consumable = true;
			Item.width = 32;
			Item.height = 30;
			Item.rare = ItemRarityID.Purple;
			Item.expert = true;
		}

		public override bool CanRightClick() => true;

		public override void ModifyItemLoot(ItemLoot itemLoot) {
			AddContents(itemLoot);
			itemLoot.Add(ItemDropRule.CoinsBasedOnNPCValue(ModContent.NPCType<Bezorro>()));
		}

		public static void AddContents(ILoot loot) {
			loot.Add(ItemDropRule.Common(ModContent.ItemType<FundamentalBrick>(), 1, MinBricks, MaxBricks));
			loot.Add(ItemDropRule.Common(ModContent.ItemType<FundamentalRune>(), 1, MinRunes, MaxRunes));
		}

		public static void AddContents(LeadingConditionRule classic) {
			classic.OnSuccess(ItemDropRule.Common(ModContent.ItemType<FundamentalBrick>(), 1, MinBricks, MaxBricks));
			classic.OnSuccess(ItemDropRule.Common(ModContent.ItemType<FundamentalRune>(), 1, MinRunes, MaxRunes));
		}
	}

	/// <summary>
	/// Rift Sigil, Bezorro's summon (every boss's refight, sold by the town NPC once he has fallen): a slate shard cut with the
	/// rift's sign. Used inside the Fundamental Ruins' arena it tears the rift open again, and the Nagas and he come through it
	/// as the first time (<see cref="BezorroSummon.RequestBySigil"/>); used up.
	/// </summary>
	public class RiftSigil : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 3;
			ItemID.Sets.SortingPriorityBossSpawns[Type] = 12;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 28;
			Item.maxStack = 20;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.LightPurple;
			Item.useAnimation = 45;
			Item.useTime = 45;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.consumable = true;
		}

		public override void ModifyResearchSorting(ref ContentSamples.CreativeHelper.ItemGroup itemGroup) {
			itemGroup = ContentSamples.CreativeHelper.ItemGroup.BossSpawners;
		}

		/// <summary>In the ruins' arena while he is absent.</summary>
		public override bool CanUseItem(Player player) {
			return !NPC.AnyNPCs(ModContent.NPCType<Bezorro>()) && BezorroArena.TryGetArena(out Rectangle arena)
				&& BezorroArena.InArena(player, arena, 0);
		}

		public override bool? UseItem(Player player) {
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item117 with { Pitch = -0.4f, Volume = 0.8f }, player.Center);
				for (int i = 0; i < 14 && CogpunkClientConfig.RollEffect(); i++) {
					if (SafeSpawn.TryNewDust(player.Top + new Vector2(player.direction * 6f, -6f), 0, 0, i % 2 == 0 ? DustID.PurpleTorch : DustID.GemEmerald,
						out Dust d)) {
						d.velocity = Main.rand.NextVector2Circular(2f, 2f) + new Vector2(0f, -1f);
						d.noGravity = true;
					}
				}
			}
			if (player.whoAmI == Main.myPlayer) {
				BezorroSummon.RequestBySigil(player);
			}
			return true;
		}
	}
}
