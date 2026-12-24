using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>
	/// The Eternal Fruit (0.73.0, user: "a new artifact usable item called "Eternal Fruit" with is a food that gives well fed buff but is
	/// not consumed when eaten (having a 10 minute cooldown instead, thats why its eternal)"): the Gluttonous Snail quest's reward, once per
	/// world. Eaten like vanilla's food: Well Fed for <see cref="FedTicks"/>, and the fruit grows back in <see cref="RegrowTicks"/> (<see
	/// cref="EternalFruitCooldown"/>, on the player: the same ten minutes, so whoever carries it need never go hungry). Its node chain is the
	/// user's to give.
	/// <para>Not one of vanilla's <c>IsFood</c> items on purpose: those can be put on a Food Platter, and an artifact never leaves its
	/// owner's bags but for a chest.</para>
	/// </summary>
	public class EternalFruit : CogpunkItem
	{
		public const int FedTicks = 10 * 60 * 60, RegrowTicks = 10 * 60 * 60;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(FedTicks / 3600, RegrowTicks / 3600);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                        // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 38;
			Item.useStyle = ItemUseStyleID.EatFood;
			Item.useAnimation = 17;                          // vanilla's food (decompiled Item.DefaultToFood)
			Item.useTime = 17;
			Item.useTurn = true;
			Item.UseSound = SoundID.Item2;
			Item.maxStack = 1;
			Item.consumable = false;
			Item.buffType = BuffID.WellFed;
			Item.buffTime = FedTicks;
			Item.value = Item.sellPrice(gold: 5);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		/// <summary>Not while it grows back (Quick Buff asks this too, decompiled <c>Player.QuickBuff</c>).</summary>
		public override bool CanUseItem(Player player) => !player.HasBuff(ModContent.BuffType<EternalFruitCooldown>());

		/// <summary>Every side plays the use; the buff is the eater's own client's to add (vanilla sends it on).</summary>
		public override bool? UseItem(Player player) {
			if (player.whoAmI == Main.myPlayer) {
				player.AddBuff(ModContent.BuffType<EternalFruitCooldown>(), RegrowTicks);
			}
			return null;
		}
	}

	/// <summary>The <see cref="EternalFruit"/> growing back: while it lasts, there is nothing to bite. A debuff the Nurse can't take off and
	/// the player can't cancel; saved with the player (leaving the world doesn't hurry it).</summary>
	public class EternalFruitCooldown : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}
}
