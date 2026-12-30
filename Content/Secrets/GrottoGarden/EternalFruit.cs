using System.Collections.Generic;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Research;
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
	/// world. Eaten like vanilla's food: Well Fed for ten minutes, and the fruit grows back in <see cref="RegrowTicks"/> (<see cref="EternalFruitCooldown"/>, on the player: the same ten minutes, so
	/// whoever carries it need never go hungry). What its research makes of it (0.90.0) is <see cref="EternalFruitChain"/>.
	/// <para>Not one of vanilla's <c>IsFood</c> items on purpose: those can be put on a Food Platter, and an artifact never leaves its
	/// owner's bags but for a chest.</para>
	/// </summary>
	public class EternalFruit : CogpunkItem
	{
		public const int FedTicks = EternalFruitChain.Minutes * 60 * 60, RegrowTicks = 10 * 60 * 60;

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

		/// <summary>The meal it is to whoever carries it: vanilla reads it off the item, for Quick Buff's choice of the best food, for the tooltip, and to add it.</summary>
		public override void UpdateInventory(Player player) {
			Item.buffType = EternalFruitChain.Meal(player);
			Item.buffTime = EternalFruitChain.Ticks(player);
		}

		/// <summary>Not while it grows back (Quick Buff asks this too, decompiled <c>Player.QuickBuff</c>, and reads the meal's time right after).</summary>
		public override bool CanUseItem(Player player) {
			Item.buffType = EternalFruitChain.Meal(player);
			Item.buffTime = player.GetModPlayer<EternalFruitPlayer>().NextTicks();
			return !player.HasBuff(ModContent.BuffType<EternalFruitCooldown>());
		}

		/// <summary>Every side plays the use; what it does is the eater's own client's to work out (vanilla sends the buffs on). It answers yes: to an item with a <c>buffType</c> that says nothing vanilla
		/// comes back in the same tick (decompiled <c>Player.ItemCheck_Inner</c>, then <c>ApplyItemTime</c>, which asks again while no time is set), and that was a second bite.</summary>
		public override bool? UseItem(Player player) {
			if (player.whoAmI == Main.myPlayer) {
				player.GetModPlayer<EternalFruitPlayer>().Eat();
			}
			return true;
		}

		/// <summary>What the viewer's own research makes of it: a line a node, over the snail's words.</summary>
		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			Player viewer = Main.LocalPlayer;
			if (viewer is not { active: true } || !EternalFruitChain.Has(viewer, ResearchNodes.Yummers)) {
				return;
			}
			int at = tooltips.FindIndex(static l => l.Mod == "Terraria" && l.Name == "Tooltip0");
			if (at < 0) {
				return;
			}
			tooltips[at].Text = Line(EternalFruitChain.Has(viewer, ResearchNodes.PalateCleanser) ? "Stuffed" : "Satisfied", EternalFruitChain.MinutesOf(viewer));
			bool life = EternalFruitChain.Has(viewer, ResearchNodes.FruitOfLife), death = EternalFruitChain.Has(viewer, ResearchNodes.FruitOfDeath);
			void Add(string node, string text) {
				if (EternalFruitChain.Has(viewer, node)) {
					tooltips.Insert(++at, new TooltipLine(Mod, "EternalFruit" + node, text) { OverrideColor = ArtifactRarity.Tint });
				}
			}
			Add(ResearchNodes.Glazed, Line("Glazed", EternalFruitChain.Speed));
			Add(ResearchNodes.LifeChanging, life ? Line("LifeChangingFull") : Line("LifeChanging", EternalFruitChain.Restored));
			Add(ResearchNodes.PalateCleanser, Line("PalateCleanser"));
			if (life) {
				Add(ResearchNodes.FruitOfLife, Line("FruitOfLife", EternalFruitChain.MoreHealing, EternalFruitChain.RushTicks / 60));
			}
			if (death) {
				Add(ResearchNodes.FruitOfDeath, Line("FruitOfDeath", EternalFruitChain.DeathResistance, EternalFruitChain.DeathCritDamage, EternalFruitChain.DeathGold, EternalFruitChain.KillHeal, EternalFruitChain.KillSeconds));
			}
			Add(ResearchNodes.FlavourExplosion, Line("FlavourExplosion", EternalFruitChain.DamageOf(viewer), EternalFruitChain.ExplosionTiles));
		}

		private string Line(string key, params object[] numbers) => this.GetLocalization("Researched." + key).Format(numbers);
	}

	/// <summary>The <see cref="EternalFruit"/> growing back: while it lasts, there is nothing to bite. A debuff the Nurse can't take off and the player can't cancel; saved with the player (leaving the
	/// world doesn't hurry it). Since 0.90.0, when a bite came to be worth more than a meal, it stays through death, too, like the other artifacts' (and with that the Star of Honor's Shining Star, which
	/// takes every passing debuff off its wearer at a kill, leaves it alone).</summary>
	public class EternalFruitCooldown : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}
}
