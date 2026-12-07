using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;

namespace Cogpunk.Content.Bosses.TarTyrant.Items
{
	/// <summary>
	/// Serene Tear (Gota Serena), Tar Tyrant's Expert item, always in its treasure bag: No loop: a mana cost
	/// measured for the steam payment switches the steam hook off while it measures
	/// (<c>SteamPlayer.ManaCostWithoutSteam</c>), and a steam cost paid in mana goes through vanilla's item-less
	/// <c>Player.CheckMana(int)</c>, which calls no mana hook (decompiled). All of it lives in the owner's <see
	/// cref="SteamPlayer"/> (steam and mana are the owner's).
	/// </summary>
	public class SereneTear : CogpunkItem
	{
		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(SteamPlayer.ManaPerSteam);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 24;
			Item.height = 32;
			Item.accessory = true;
			Item.expert = true;
			Item.rare = ItemRarityID.Orange;
			Item.value = Item.sellPrice(gold: 2);
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetModPlayer<SteamPlayer>().SteamAsMana = true;
		}
	}
}
