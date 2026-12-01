using Cogpunk.Core.Templates;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Gems.Items
{
	/// <summary>Jade Claws, a claw that digs and fights. Swung fast like the Shroomite Digging Claw.</summary>
	public class JadeClaws : CogpunkItem
	{
		public const int Damage = 40, SwingTicks = 12, UseTime = 5, Pick = 190, Axe = 22;
		public const float Knockback = 5.5f;
		public const int CrateOdds = 25;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.DamageType = DamageClass.Melee;
			Item.useStyle = ItemUseStyleID.Swing;
			Item.useAnimation = SwingTicks;
			Item.useTime = UseTime;
			Item.knockBack = Knockback;
			Item.pick = Pick;
			Item.axe = Axe;
			Item.useTurn = true;
			Item.autoReuse = true;
			Item.UseSound = SoundID.Item1;
			Item.width = 20;                                 // the hitbox of a claw (the Shroomite Digging Claw's 20 x 12)
			Item.height = 12;
			Item.value = Item.sellPrice(gold: 4);
			Item.rare = ItemRarityID.Pink;
		}
	}

	/// <summary>The Jade Claws in the Hardmode crates (every biome's Hardmode twin and the Wooden, Iron and Golden ones), 1 in
	/// <see cref="JadeClaws.CrateOdds"/> beside the crate's own loot (vanilla opens crates through the item loot database).</summary>
	public sealed class JadeClawsCrates : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => IsHardmodeCrate(entity.type);

		public static bool IsHardmodeCrate(int type) => type == ItemID.WoodenCrateHard || type == ItemID.IronCrateHard
			|| type == ItemID.GoldenCrateHard || type == ItemID.CorruptFishingCrateHard || type == ItemID.CrimsonFishingCrateHard
			|| type == ItemID.DungeonFishingCrateHard || type == ItemID.FloatingIslandFishingCrateHard || type == ItemID.HallowedFishingCrateHard
			|| type == ItemID.JungleFishingCrateHard || type == ItemID.FrozenCrateHard || type == ItemID.OasisCrateHard
			|| type == ItemID.LavaCrateHard || type == ItemID.OceanCrateHard;

		public override void ModifyItemLoot(Item item, ItemLoot itemLoot) {
			itemLoot.Add(ItemDropRule.Common(ModContent.ItemType<JadeClaws>(), JadeClaws.CrateOdds));
		}
	}
}
