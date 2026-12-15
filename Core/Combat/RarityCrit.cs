using System;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Every Cogpunk weapon's base crit comes from its rarity (user, 2026-12-03: "adjust all weapons from the mod to a
	/// base crit of 4% - 8% (depending on rarity). Artifact weapons should allways have 8% base crit"): 4% at White,
	/// +1% a rarity step (Blue 5%, Green 6%, Orange 7%), 8% from Light Red up, and 8% for artifacts (<see
	/// cref="CogpunkSets.Artifact"/>) and the rarities past vanilla's (modded rarities, Expert and Master).
	/// <para>The player's own Generic 4% is the White step, so <c>Item.crit</c> is the rest (0-4: decompiled
	/// <c>Player.GetWeaponCrit</c> adds the item's crit to the class's). Set here, after the item's own <c>SetDefaults</c>
	/// (decompiled <c>GlobalLoaderUtils.SetDefaults</c> runs the globals after it), so no weapon sets <c>Item.crit</c>
	/// itself, and every copy (<c>ContentSamples</c>, the Combinator's rebuilds, reforges) gets the same number. A minion
	/// takes the item's crit as its <c>OriginalCritChance</c> (decompiled <c>Projectile.ApplyStatsFromSource</c>).</para>
	/// <para>A weapon here is any Cogpunk item that deals damage when used: not ammo, accessories, armor or placeables.</para>
	/// </summary>
	public sealed class RarityCrit : GlobalItem
	{
		public const int MinCrit = 4, MaxCrit = 8;

		public override bool AppliesToEntity(Item entity, bool lateInstantiation) {
			return entity.type >= ItemID.Count && ItemLoader.GetItem(entity.type)?.Mod == Mod;
		}

		public override void SetDefaults(Item item) {
			if (!IsWeapon(item)) {
				return;
			}
			int crit = item.ModItem is IFixedBaseCrit fixedCrit ? fixedCrit.BaseCrit : BaseCrit(item.type, item.rare);
			item.crit = Math.Max(MinCrit, crit) - MinCrit;
		}

		/// <summary>Deals damage when used: damage above 0 and a use style; not ammo, gear or something placed.</summary>
		public static bool IsWeapon(Item item) {
			return item.damage > 0 && item.useStyle != ItemUseStyleID.None && item.ammo == AmmoID.None && !item.accessory
				&& item.headSlot < 0 && item.bodySlot < 0 && item.legSlot < 0 && item.createTile < TileID.Dirt && item.createWall < 0;
		}

		/// <summary>The base crit chance in percent (the player's Generic 4% included) for an item of this rarity.</summary>
		public static int BaseCrit(int type, int rarity) {
			if (CogpunkSets.IsArtifactType(type)) {
				return MaxCrit;
			}
			return rarity switch {
				ItemRarityID.Expert or ItemRarityID.Master => MaxCrit,
				ItemRarityID.Quest or < ItemRarityID.White => MinCrit,
				_ => Math.Clamp(MinCrit + rarity, MinCrit, MaxCrit),   // modded rarities (ids past vanilla's) land on 8 too
			};
		}
	}
}
