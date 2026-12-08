using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>
	/// Recipe groups for vanilla ore-bar pairs that vanilla doesn't provide (it only has IronBar: use RecipeGroupID.IronBar).
	/// A recipe never names one ore of a pair alone (user, 2026-12-08: a world has only one of them).
	/// Each group is registered under the first item's internal name, as ExampleMod recommends, so every mod
	/// that defines the same group merges into one instead of creating duplicates.
	/// Use in recipes: <c>.AddRecipeGroup(VanillaRecipeGroups.CopperBar)</c>.
	/// </summary>
	public sealed class VanillaRecipeGroups : ModSystem
	{
		/// <summary>Copper Bar or Tin Bar.</summary>
		public const string CopperBar = nameof(ItemID.CopperBar);

		public const string SilverBar = nameof(ItemID.SilverBar);

		/// <summary>Gold Bar or Platinum Bar.</summary>
		public const string GoldBar = nameof(ItemID.GoldBar);
		/// <summary>Cobalt Bar or Palladium Bar (0.27.0: the Hellsparkler; a world has one of the two).</summary>
		public const string CobaltBar = nameof(ItemID.CobaltBar);
		/// <summary>Mythril Bar or Orichalcum Bar.</summary>
		public const string MythrilBar = nameof(ItemID.MythrilBar);
		/// <summary>Adamantite Bar or Titanium Bar.</summary>
		public const string AdamantiteBar = nameof(ItemID.AdamantiteBar);
		/// <summary>The Musket or The Undertaker (the evil biomes' twin guns: a Crimson world has no Musket).</summary>
		public const string Musket = nameof(ItemID.Musket);

		public override void AddRecipeGroups() {
			// "LegacyMisc.37" is the game's own localized word for "Any".
			RecipeGroup.RegisterGroup(CopperBar, new RecipeGroup(
				() => $"{Language.GetTextValue("LegacyMisc.37")} {Lang.GetItemNameValue(ItemID.CopperBar)}",
				ItemID.CopperBar, ItemID.TinBar));
			RecipeGroup.RegisterGroup(SilverBar, new RecipeGroup(
				() => $"{Language.GetTextValue("LegacyMisc.37")} {Lang.GetItemNameValue(ItemID.SilverBar)}",
				ItemID.SilverBar, ItemID.TungstenBar));
			RecipeGroup.RegisterGroup(GoldBar, new RecipeGroup(
				() => $"{Language.GetTextValue("LegacyMisc.37")} {Lang.GetItemNameValue(ItemID.GoldBar)}",
				ItemID.GoldBar, ItemID.PlatinumBar));
			RecipeGroup.RegisterGroup(CobaltBar, new RecipeGroup(
				() => $"{Language.GetTextValue("LegacyMisc.37")} {Lang.GetItemNameValue(ItemID.CobaltBar)}",
				ItemID.CobaltBar, ItemID.PalladiumBar));
			RecipeGroup.RegisterGroup(MythrilBar, new RecipeGroup(
				() => $"{Language.GetTextValue("LegacyMisc.37")} {Lang.GetItemNameValue(ItemID.MythrilBar)}",
				ItemID.MythrilBar, ItemID.OrichalcumBar));
			RecipeGroup.RegisterGroup(AdamantiteBar, new RecipeGroup(
				() => $"{Language.GetTextValue("LegacyMisc.37")} {Lang.GetItemNameValue(ItemID.AdamantiteBar)}",
				ItemID.AdamantiteBar, ItemID.TitaniumBar));
			RecipeGroup.RegisterGroup(Musket, new RecipeGroup(
				() => $"{Language.GetTextValue("LegacyMisc.37")} {Lang.GetItemNameValue(ItemID.Musket)}",
				ItemID.Musket, ItemID.TheUndertaker));
		}
	}
}
