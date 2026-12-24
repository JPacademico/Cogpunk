using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Armor
{
	/// <summary>
	/// Cog Cultist Robes (0.64.0, user: "2 - cog cultist robes, +10% steam regen and +70 max steam capacity"; 0.70.0, user: "buff the cog
	/// cultist robes so it gives 15% steam regen instead of 10%"): <see
	/// cref="Defense"/> defense (Cobalt Breastplate's), +<see cref="SteamRegenBonus"/>% steam regeneration and +<see
	/// cref="SteamCapacity"/> steam capacity. A robe as vanilla's (ExampleMod 1.4.4's ExampleRobe): it draws its skirt, its
	/// <c>_Legs</c> texture, where the legs go (<see cref="SetMatch"/>), so the greaves hide under it, and leaves the hands bare.
	/// Set bonus: <see cref="CogCultistHood"/>.
	/// </summary>
	[AutoloadEquip(EquipType.Body)]
	public class CogCultistRobes : CogpunkItem
	{
		public const int Defense = 10;
		public const int SteamRegenBonus = 15, SteamCapacity = 70;
		public const int BarCost = 20, CogCost = 5;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(SteamRegenBonus, SteamCapacity);

		public override void Load() {
			if (Main.netMode == NetmodeID.Server) {
				return;
			}
			EquipLoader.AddEquipTexture(Mod, $"{Texture}_{EquipType.Legs}", EquipType.Legs, this);
		}

		public override void SetStaticDefaults() {
			ArmorIDs.Body.Sets.HidesHands[Item.bodySlot] = false;
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 30;
			Item.height = 22;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.LightRed;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			SteamPlayer steam = player.GetModPlayer<SteamPlayer>();
			steam.SteamRegenMultiplier += SteamRegenBonus / 100f;
			steam.SteamMaxBonus += SteamCapacity;
		}

		public override void SetMatch(bool male, ref int equipSlot, ref bool robes) {
			robes = true;
			int legs = EquipLoader.GetEquipSlot(Mod, Name, EquipType.Legs);
			if (legs > 0) {
				equipSlot = legs;
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(VanillaRecipeGroups.CobaltBar, BarCost)
				.AddIngredient<EnchantedCog>(CogCost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}
}
