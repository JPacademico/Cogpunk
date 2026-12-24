using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Dungeon.Items
{
	/// <summary>
	/// The Auto-Drinker (0.70.0, user: "add a new accessory that can be found on dungeon chests called "auto-drinker" that makes so the player
	/// automaticaly drinks health potions from his inventory when needed (if theres a potion that heals 100 and he is missing 100 health it
	/// automaticaly drinks) still respecting potion cooldowns"): the Mana Flower's trick for life. In 1 in <see cref="ChestOneIn"/> of the
	/// Dungeon's Locked Gold Chests (<see cref="DungeonChests"/>), as each of vanilla's own finds there. It has a place of its own, so it stays
	/// out of the Scrappy Trunks. All of it is <see cref="AutoDrinkerPlayer"/>.
	/// </summary>
	public class AutoDrinker : CogpunkItem
	{
		public const int ChestOneIn = 7;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 32;
			Item.accessory = true;
			Item.value = Item.sellPrice(gold: 1, silver: 75);              // the Dungeon's finds'
			Item.rare = ItemRarityID.Green;
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetModPlayer<AutoDrinkerPlayer>().Worn = true;
		}
	}

	/// <summary>
	/// The drinking, on the wearer's own client (life, potions and Potion Sickness are the owner's to change; vanilla syncs them from there).
	/// Every tick without Potion Sickness it looks for the strongest healing potion that would not be wasted: one that heals no more than the
	/// life missing, <see cref="WeakestPotion"/> or more (a mushroom or a bottle of water would only bring on the sickness). A potion too strong
	/// for its drinker ever to miss that much is drunk with <see cref="MostOfLife"/> of their life gone.
	/// <para>The drinking itself is vanilla's quick heal (decompiled <c>Player.QuickHeal</c>), so the sickness, the Philosopher's Stone, the Void
	/// Bag and other mods' potions work as they do with the key, and whatever forbids a potion (the Bubonic Plague, Cursed, a mech's cockpit)
	/// forbids this one too. Quick heal picks its potion among those <see cref="CanUseItem"/> allows: only the chosen one while <see
	/// cref="pour"/> is set.</para>
	/// </summary>
	public sealed class AutoDrinkerPlayer : ModPlayer
	{
		public const int WeakestPotion = 50;                           // the Lesser Healing Potion
		public const float MostOfLife = 0.75f;
		private const int InventorySlots = 58;                         // what quick heal searches: all but the cursor

		internal bool Worn;
		private Item pour;

		public override void ResetEffects() {
			Worn = false;
		}

		public override bool CanUseItem(Item item) => pour == null || ReferenceEquals(item, pour);

		public override void PostUpdate() {
			if (!Worn || Player.whoAmI != Main.myPlayer || Player.potionDelay > 0 || Player.statLife >= Player.statLifeMax2
				|| Player.dead || Player.cursed || Player.CCed || Player.noItems) {
				return;
			}
			Item potion = Choose();
			if (potion == null) {
				return;
			}
			int before = Player.statLife;
			pour = potion;
			try {
				Player.QuickHeal();
			}
			finally {
				pour = null;
			}
			if (Player.statLife > before) {
				Hiss();
			}
		}

		/// <summary>The strongest potion carried that fits in the wound, or null.</summary>
		private Item Choose() {
			int missing = Player.statLifeMax2 - Player.statLife;
			int most = (int)(Player.statLifeMax2 * MostOfLife);
			Item best = null;
			int bestHeal = 0;
			int slots = Math.Min(InventorySlots, Player.inventory.Length);
			for (int i = 0; i < slots; i++) {
				Consider(Player.inventory[i], missing, most, ref best, ref bestHeal);
			}
			Item[] bag = Player.useVoidBag() ? Player.bank4?.item : null;
			for (int i = 0; bag != null && i < bag.Length; i++) {
				Consider(bag[i], missing, most, ref best, ref bestHeal);
			}
			return best;
		}

		private void Consider(Item item, int missing, int most, ref Item best, ref int bestHeal) {
			if (item == null || item.IsAir || !item.potion || item.healLife < WeakestPotion) {
				return;
			}
			int heal = Player.GetHealLife(item, quickHeal: true);
			if (heal > bestHeal && Math.Min(heal, most) <= missing && CombinedHooks.CanUseItem(Player, item)) {
				best = item;
				bestHeal = heal;
			}
		}

		/// <summary>The machine lets off a little steam by the drinker's mouth.</summary>
		private void Hiss() {
			Vector2 mouth = Player.MountedCenter + new Vector2(Player.direction * 8f, -12f * Player.gravDir);
			for (int k = 0; k < 6 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(mouth - new Vector2(4f), 8, 6, DustID.Smoke, out Dust d, 0f, 0f, 120, default, 0.9f)) {
					d.velocity = new Vector2(Player.direction * Main.rand.NextFloat(0.4f, 1.4f), -Main.rand.NextFloat(0.4f, 1.2f));
					d.noGravity = true;
				}
			}
		}
	}
}
