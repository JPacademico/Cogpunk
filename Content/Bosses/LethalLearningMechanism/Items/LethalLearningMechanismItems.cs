using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Items
{
	/// <summary>
	/// The Soul of Insight (0.87.0, user: "It should give souls of Insight"): the fourth mechanical boss's soul, in everything like vanilla's Might, Sight and Fright (decompiled <c>Item.SetDefaults</c> 547-549).
	/// What it is for: <see cref="MechProgression"/>.
	/// </summary>
	public class SoulOfInsight : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Main.RegisterItemAnimation(Type, new DrawAnimationVertical(5, 4));
			ItemID.Sets.AnimatesAsSoul[Type] = true;
			ItemID.Sets.ItemIconPulse[Type] = true;
			ItemID.Sets.ItemNoGravity[Type] = true;
			ItemID.Sets.SortingPriorityMaterials[Type] = ItemID.Sets.SortingPriorityMaterials[ItemID.SoulofSight];
			Item.ResearchUnlockCount = 25;
		}

		public override void SetDefaults() {
			Item.width = 18;
			Item.height = 18;
			Item.maxStack = Item.CommonMaxStack;
			Item.value = 40000;
			Item.rare = ItemRarityID.Pink;
		}

		public override Color? GetAlpha(Color lightColor) => new Color(255, 255, 255, 50);

		public override void PostUpdate() {
			if (!Main.dedServ) {
				float k = Main.essScale;                                          // the souls' own slow pulse
				Lighting.AddLight(Item.Center, 0.62f * k, 0.46f * k, 0.12f * k);
			}
		}
	}

	/// <summary>
	/// The Mechanical Brain (0.87.0): calls the <see cref="LethalLearningMechanism"/> at night, as vanilla's Mechanical Eye, Worm and Skull call theirs, with a wind-up key like theirs, out of what they are made of (5 bars of
	/// iron or lead, 3 Souls of Light and 3 of Night) and, for what is particular to it, wire and cogs. The Last Ghedalari sells it once he is beaten.
	/// </summary>
	public class MechanicalBrain : CogpunkItem
	{
		public const int Bars = 5, Souls = 3, Wires = 20, Cogs = 10;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 3;
			ItemID.Sets.SortingPriorityBossSpawns[Type] = ItemID.Sets.SortingPriorityBossSpawns[ItemID.MechanicalSkull];
		}

		public override void SetDefaults() {
			Item.width = 30;
			Item.height = 24;
			Item.maxStack = Item.CommonMaxStack;
			Item.rare = ItemRarityID.Orange;
			Item.useAnimation = 45;
			Item.useTime = 45;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.consumable = true;
		}

		public override void ModifyResearchSorting(ref ContentSamples.CreativeHelper.ItemGroup itemGroup) {
			itemGroup = ContentSamples.CreativeHelper.ItemGroup.BossSpawners;
		}

		public override bool CanUseItem(Player player) => MindSystem.CanCall(player);

		public override bool? UseItem(Player player) {
			if (player.whoAmI == Main.myPlayer) {
				SoundEngine.PlaySound(SoundID.Roar, player.position);
				if (Main.netMode == NetmodeID.MultiplayerClient) {
					ModContent.GetInstance<MindSummonPacket>().Send();
				}
				else {
					MindSystem.Call(player.whoAmI);
				}
			}
			return true;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(RecipeGroupID.IronBar, Bars)
				.AddIngredient(ItemID.SoulofLight, Souls)
				.AddIngredient(ItemID.SoulofNight, Souls)
				.AddIngredient(ItemID.Wire, Wires)
				.AddIngredient<RustedCog>(Cogs)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}

	/// <summary>
	/// The Lethal Learning Mechanism's treasure bag (Expert and Master: <c>ItemDropRule.BossBag</c>, D3 rule 0): his souls, Hallowed Bars and the coins of his value, in the amounts vanilla's mechanical bosses' bags hold
	/// (decompiled <c>ItemDropDatabase</c>, items 3325-3327); Classic gets vanilla's Classic amounts directly.
	/// </summary>
	public class LethalLearningMechanismBag : CogpunkItem
	{
		public const int MinSouls = 25, MaxSouls = 40, MinBars = 20, MaxBars = 35, ClassicMinBars = 15, ClassicMaxBars = 30;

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
			itemLoot.Add(ItemDropRule.Common(ModContent.ItemType<SoulOfInsight>(), 1, MinSouls, MaxSouls));
			itemLoot.Add(ItemDropRule.Common(ItemID.HallowedBar, 1, MinBars, MaxBars));
			itemLoot.Add(ItemDropRule.CoinsBasedOnNPCValue(ModContent.NPCType<LethalLearningMechanism>()));
		}

		public static void AddClassic(LeadingConditionRule classic) {
			classic.OnSuccess(ItemDropRule.Common(ModContent.ItemType<SoulOfInsight>(), 1, MinSouls, MaxSouls));
			classic.OnSuccess(ItemDropRule.Common(ItemID.HallowedBar, 1, ClassicMinBars, ClassicMaxBars));
		}
	}
}
