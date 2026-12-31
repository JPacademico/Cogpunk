using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Graphics.Shaders;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Armor
{
	/// <summary>
	/// The Mechanist's Hallowed head piece (0.101.0, user, 2026-12-31: "add a hallowed bar armor for the mechanist class. inspect the other hallowed bar armors for the design as it should not diferentiate much from them"). Vanilla's
	/// Hallowed armor is one Plate Mail and one pair of Greaves with a head piece for each class; this is the fifth of those, completes the same set (the Ancient pieces, too) and gives the same bonus: a hit makes the next blow
	/// taken miss (decompiled <c>Player.UpdateArmorSets</c>: <c>onHitDodge</c>), with the outline, the afterimage and the sparks the others have.
	/// <para>Numbers (docs/balance/armor.csv): 16 defense, half way between the Mask's 24 and the Helmet's 9, as the Cog Cultist's hood sits between Cobalt's; 12% damage and 10% critical chance, between the same two; and a steam tank,
	/// where the Headgear has its mana: neither the plate nor the greaves have one, and without a tank a Mechanist can't use a weapon.</para>
	/// </summary>
	[AutoloadEquip(EquipType.Head)]
	public class HallowedGoggles : CogpunkItem
	{
		public const int Defense = 16, DamageBonus = 12, CritBonus = 10, SteamCapacity = 90, BarCost = 12;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(DamageBonus, CritBonus, SteamCapacity);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			ArmorIDs.Head.Sets.DrawHatHair[Item.headSlot] = true;
		}

		public override void SetDefaults() {
			Item.width = Item.height = 18;
			Item.value = 250000;                           // the other four's
			Item.rare = ItemRarityID.Pink;
			Item.defense = Defense;
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage<MechanistDamage>() += DamageBonus / 100f;
			player.GetCritChance<MechanistDamage>() += CritBonus;
			player.GetModPlayer<SteamPlayer>().SteamMaxBonus += SteamCapacity;
		}

		public override bool IsArmorSet(Item head, Item body, Item legs) => body.type is ItemID.HallowedPlateMail or ItemID.AncientHallowedPlateMail && legs.type is ItemID.HallowedGreaves or ItemID.AncientHallowedGreaves;

		public override void UpdateArmorSet(Player player) {
			player.setBonus = Language.GetTextValue("ArmorSetBonus.Hallowed");
			player.onHitDodge = true;
		}

		/// <summary>Decompiled <c>Player.PlayerFrame</c>: what the others are drawn with, and the sparks a leap leaves behind.</summary>
		public override void ArmorSetShadows(Player player) {
			player.armorEffectDrawOutlines = true;
			player.armorEffectDrawShadow = true;
			if (Main.gamePaused || player.velocity.X == 0f || player.velocity.Y == 0f || !Main.rand.NextBool(10)) {
				return;
			}
			if (SafeSpawn.TryNewDust(new Vector2(player.position.X - player.velocity.X * 2f, player.position.Y - 2f - player.velocity.Y * 2f), player.width, player.height, DustID.TintableDustLighted, out Dust dust)) {
				dust.alpha = 100;
				dust.scale = 0.3f;
				dust.fadeIn = 0.8f;
				dust.velocity = Vector2.Zero;
				dust.shader = GameShaders.Armor.GetSecondaryShader(player.cHead, player);
			}
		}

		public override void AddRecipes() => CreateRecipe().AddIngredient(ItemID.HallowedBar, BarCost).AddTile(TileID.MythrilAnvil).Register();
	}
}
