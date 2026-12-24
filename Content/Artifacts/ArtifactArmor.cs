using System;
using System.Collections.Generic;
using System.Linq;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Artifacts
{
	/// <summary>The classes an armor set can belong to; <see cref="None"/>: every class's (Copper, Shadow, Crystal Assassin armor).</summary>
	[Flags]
	public enum ArmorClasses : byte
	{
		None = 0,
		Melee = 1,
		Ranged = 2,
		Magic = 4,
		Summon = 8,
		Mechanist = 16,
		/// <summary>Another mod's own class.</summary>
		Other = 128,
	}

	/// <summary>An artifact worn as armor: it stands in for the piece of its slot in any set (<see cref="ArtifactArmorSets"/>).</summary>
	public interface IArtifactArmor
	{
		/// <summary>The artifact's one class: it decides which set it completes.</summary>
		ArmorClasses SetClass { get; }
	}

	/// <summary>
	/// Artifact armor completes any full set (0.70.0, user: "Artifact armor pieces should complete any full set ex: if the player has titanium
	/// greaves and chests and equips an artifact head piece it should give the titanium set bonus, and the class is defined by the class of the
	/// artifact piece (if the armor isnt already a class specific one like beetle amor or frost armor for example, then it just completes the
	/// unique full set bonus if the artifact class matches the amor class)").
	/// <para><b>Which set</b>: with the two pieces worn beside it, <see cref="FindStandIn"/> looks for the real piece they are missing: first one of
	/// the artifact's class (a melee artifact on Cobalt is the Cobalt Helmet, whose bonus is melee speed), else one of a set of no class; a set
	/// made only for other classes stays incomplete. Vanilla's sets are <see cref="Vanilla"/> (from the decompiled <c>Player.UpdateArmorSets</c>);
	/// a modded piece, Cogpunk's or another mod's, is asked itself (<c>ModItem.IsArmorSet</c>), and the set's class is the missing piece's, read off
	/// what it gives a player (<see cref="ClassesOf"/>: a helmet for no class, as the Scrap Helmet, makes a set for all), so new sets need no entry. Looked up once for each pair of pieces, then remembered.</para>
	/// <para><b>How</b>: vanilla compares the player's three equip slot numbers, so the stand-in's number is lent for that one call (as <see
	/// cref="Core.Hooks.GemRobeSetHooks"/> lends a robe's; no hook runs early enough, and a set worked out twice would lose what vanilla resets
	/// when a set isn't worn: beetles, solar shields, the leaf crystal). The worn item itself is never swapped: vanilla may be saving the player
	/// on another thread. Modded bonuses are then given as <c>ItemLoader.UpdateArmorSet</c> would give them for the stand-in. Every side works
	/// it out from the synced armor. If the detour can't be applied, one error is logged and artifacts complete no set.</para>
	/// </summary>
	public sealed class ArtifactArmorSets : ModSystem
	{
		/// <summary>One of vanilla's sets for one class: any of these pieces; no legs: legs don't matter (the gem robes).</summary>
		private sealed record Set(ArmorClasses Classes, int[] Heads, int[] Bodies, int[] Legs);

		private static readonly int[] GemRobes = { ItemID.AmethystRobe, ItemID.TopazRobe, ItemID.SapphireRobe, ItemID.EmeraldRobe, ItemID.RubyRobe,
			ItemID.DiamondRobe, ItemID.AmberRobe, ItemID.GypsyRobe };
		private const ArmorClasses Any = ArmorClasses.None, Melee = ArmorClasses.Melee, Ranged = ArmorClasses.Ranged, Magic = ArmorClasses.Magic,
			Summon = ArmorClasses.Summon;

		/// <summary>Every set of the decompiled <c>Player.UpdateArmorSets</c>. A set whose bonus is the same under every helmet (Palladium,
		/// Orichalcum, Titanium, Hallowed, Chlorophyte) has a last row of no class, for the classes it has no helmet for.</summary>
		private static readonly Set[] Vanilla = {
			One(Any, ItemID.WoodHelmet, ItemID.WoodBreastplate, ItemID.WoodGreaves),
			One(Any, ItemID.EbonwoodHelmet, ItemID.EbonwoodBreastplate, ItemID.EbonwoodGreaves),
			One(Any, ItemID.RichMahoganyHelmet, ItemID.RichMahoganyBreastplate, ItemID.RichMahoganyGreaves),
			One(Any, ItemID.PearlwoodHelmet, ItemID.PearlwoodBreastplate, ItemID.PearlwoodGreaves),
			One(Any, ItemID.ShadewoodHelmet, ItemID.ShadewoodBreastplate, ItemID.ShadewoodGreaves),
			One(Any, ItemID.BorealWoodHelmet, ItemID.BorealWoodBreastplate, ItemID.BorealWoodGreaves),
			One(Any, ItemID.PalmWoodHelmet, ItemID.PalmWoodBreastplate, ItemID.PalmWoodGreaves),
			One(Any, ItemID.AshWoodHelmet, ItemID.AshWoodBreastplate, ItemID.AshWoodGreaves),
			One(Any, ItemID.CopperHelmet, ItemID.CopperChainmail, ItemID.CopperGreaves),
			One(Any, ItemID.TinHelmet, ItemID.TinChainmail, ItemID.TinGreaves),
			new(Any, new[] { (int)ItemID.IronHelmet, ItemID.AncientIronHelmet }, new[] { (int)ItemID.IronChainmail }, new[] { (int)ItemID.IronGreaves }),
			One(Any, ItemID.LeadHelmet, ItemID.LeadChainmail, ItemID.LeadGreaves),
			One(Any, ItemID.SilverHelmet, ItemID.SilverChainmail, ItemID.SilverGreaves),
			One(Any, ItemID.TungstenHelmet, ItemID.TungstenChainmail, ItemID.TungstenGreaves),
			new(Any, new[] { (int)ItemID.GoldHelmet, ItemID.AncientGoldHelmet }, new[] { (int)ItemID.GoldChainmail }, new[] { (int)ItemID.GoldGreaves }),
			One(Any, ItemID.PlatinumHelmet, ItemID.PlatinumChainmail, ItemID.PlatinumGreaves),
			One(Any, ItemID.CactusHelmet, ItemID.CactusBreastplate, ItemID.CactusLeggings),
			One(Any, ItemID.PumpkinHelmet, ItemID.PumpkinBreastplate, ItemID.PumpkinLeggings),
			One(Any, ItemID.GladiatorHelmet, ItemID.GladiatorBreastplate, ItemID.GladiatorLeggings),
			One(Any, ItemID.NinjaHood, ItemID.NinjaShirt, ItemID.NinjaPants),
			One(Any, ItemID.MiningHelmet, ItemID.MiningShirt, ItemID.MiningPants),
			One(Any, ItemID.AnglerHat, ItemID.AnglerVest, ItemID.AnglerPants),
			new(Any, new[] { (int)ItemID.EskimoHood, ItemID.PinkEskimoHood }, new[] { (int)ItemID.EskimoCoat, ItemID.PinkEskimoCoat },
				new[] { (int)ItemID.EskimoPants, ItemID.PinkEskimoPants }),
			new(Any, new[] { (int)ItemID.ShadowHelmet, ItemID.AncientShadowHelmet }, new[] { (int)ItemID.ShadowScalemail, ItemID.AncientShadowScalemail },
				new[] { (int)ItemID.ShadowGreaves, ItemID.AncientShadowGreaves }),
			One(Any, ItemID.CrimsonHelmet, ItemID.CrimsonScalemail, ItemID.CrimsonGreaves),
			One(Any, ItemID.CrystalNinjaHelmet, ItemID.CrystalNinjaChestplate, ItemID.CrystalNinjaLeggings),
			new(Ranged, new[] { (int)ItemID.NecroHelmet, ItemID.AncientNecroHelmet }, new[] { (int)ItemID.NecroBreastplate }, new[] { (int)ItemID.NecroGreaves }),
			One(Ranged, ItemID.FossilHelm, ItemID.FossilShirt, ItemID.FossilPants),
			One(Magic, ItemID.MeteorHelmet, ItemID.MeteorSuit, ItemID.MeteorLeggings),
			new(Magic, new[] { (int)ItemID.JungleHat, ItemID.AncientCobaltHelmet }, new[] { (int)ItemID.JungleShirt, ItemID.AncientCobaltBreastplate },
				new[] { (int)ItemID.JunglePants, ItemID.AncientCobaltLeggings }),
			new(Magic, new[] { (int)ItemID.WizardHat, ItemID.MagicHat }, GemRobes, null),
			One(Melee, ItemID.MoltenHelmet, ItemID.MoltenBreastplate, ItemID.MoltenGreaves),
			One(Summon, ItemID.BeeHeadgear, ItemID.BeeBreastplate, ItemID.BeeGreaves),
			One(Summon, ItemID.ObsidianHelm, ItemID.ObsidianShirt, ItemID.ObsidianPants),
			One(Summon, ItemID.SpiderMask, ItemID.SpiderBreastplate, ItemID.SpiderGreaves),
			One(Melee, ItemID.CobaltHelmet, ItemID.CobaltBreastplate, ItemID.CobaltLeggings),
			One(Ranged, ItemID.CobaltMask, ItemID.CobaltBreastplate, ItemID.CobaltLeggings),
			One(Magic, ItemID.CobaltHat, ItemID.CobaltBreastplate, ItemID.CobaltLeggings),
			One(Melee, ItemID.PalladiumMask, ItemID.PalladiumBreastplate, ItemID.PalladiumLeggings),
			One(Ranged, ItemID.PalladiumHelmet, ItemID.PalladiumBreastplate, ItemID.PalladiumLeggings),
			One(Magic, ItemID.PalladiumHeadgear, ItemID.PalladiumBreastplate, ItemID.PalladiumLeggings),
			One(Any, ItemID.PalladiumMask, ItemID.PalladiumBreastplate, ItemID.PalladiumLeggings),
			One(Melee, ItemID.MythrilHelmet, ItemID.MythrilChainmail, ItemID.MythrilGreaves),
			One(Ranged, ItemID.MythrilHat, ItemID.MythrilChainmail, ItemID.MythrilGreaves),
			One(Magic, ItemID.MythrilHood, ItemID.MythrilChainmail, ItemID.MythrilGreaves),
			One(Melee, ItemID.OrichalcumMask, ItemID.OrichalcumBreastplate, ItemID.OrichalcumLeggings),
			One(Ranged, ItemID.OrichalcumHelmet, ItemID.OrichalcumBreastplate, ItemID.OrichalcumLeggings),
			One(Magic, ItemID.OrichalcumHeadgear, ItemID.OrichalcumBreastplate, ItemID.OrichalcumLeggings),
			One(Any, ItemID.OrichalcumMask, ItemID.OrichalcumBreastplate, ItemID.OrichalcumLeggings),
			One(Melee, ItemID.AdamantiteHelmet, ItemID.AdamantiteBreastplate, ItemID.AdamantiteLeggings),
			One(Ranged, ItemID.AdamantiteMask, ItemID.AdamantiteBreastplate, ItemID.AdamantiteLeggings),
			One(Magic, ItemID.AdamantiteHeadgear, ItemID.AdamantiteBreastplate, ItemID.AdamantiteLeggings),
			One(Melee, ItemID.TitaniumMask, ItemID.TitaniumBreastplate, ItemID.TitaniumLeggings),
			One(Ranged, ItemID.TitaniumHelmet, ItemID.TitaniumBreastplate, ItemID.TitaniumLeggings),
			One(Magic, ItemID.TitaniumHeadgear, ItemID.TitaniumBreastplate, ItemID.TitaniumLeggings),
			One(Any, ItemID.TitaniumMask, ItemID.TitaniumBreastplate, ItemID.TitaniumLeggings),
			One(Melee | Ranged, ItemID.FrostHelmet, ItemID.FrostBreastplate, ItemID.FrostLeggings),
			One(Magic | Summon, ItemID.AncientBattleArmorHat, ItemID.AncientBattleArmorShirt, ItemID.AncientBattleArmorPants),
			Hallowed(Melee, ItemID.HallowedMask, ItemID.AncientHallowedMask),
			Hallowed(Ranged, ItemID.HallowedHelmet, ItemID.AncientHallowedHelmet),
			Hallowed(Magic, ItemID.HallowedHeadgear, ItemID.AncientHallowedHeadgear),
			Hallowed(Summon, ItemID.HallowedHood, ItemID.AncientHallowedHood),
			Hallowed(Any, ItemID.HallowedMask, ItemID.AncientHallowedMask),
			One(Melee, ItemID.ChlorophyteMask, ItemID.ChlorophytePlateMail, ItemID.ChlorophyteGreaves),
			One(Ranged, ItemID.ChlorophyteHelmet, ItemID.ChlorophytePlateMail, ItemID.ChlorophyteGreaves),
			One(Magic, ItemID.ChlorophyteHeadgear, ItemID.ChlorophytePlateMail, ItemID.ChlorophyteGreaves),
			One(Any, ItemID.ChlorophyteHelmet, ItemID.ChlorophytePlateMail, ItemID.ChlorophyteGreaves),
			One(Melee, ItemID.TurtleHelmet, ItemID.TurtleScaleMail, ItemID.TurtleLeggings),
			One(Summon, ItemID.TikiMask, ItemID.TikiShirt, ItemID.TikiPants),
			new(Ranged, new[] { (int)ItemID.ShroomiteHelmet, ItemID.ShroomiteHeadgear, ItemID.ShroomiteMask }, new[] { (int)ItemID.ShroomiteBreastplate },
				new[] { (int)ItemID.ShroomiteLeggings }),
			new(Magic, new[] { (int)ItemID.SpectreMask, ItemID.SpectreHood }, new[] { (int)ItemID.SpectreRobe }, new[] { (int)ItemID.SpectrePants }),
			One(Summon, ItemID.SpookyHelmet, ItemID.SpookyBreastplate, ItemID.SpookyLeggings),
			new(Melee, new[] { (int)ItemID.BeetleHelmet }, new[] { (int)ItemID.BeetleScaleMail, ItemID.BeetleShell }, new[] { (int)ItemID.BeetleLeggings }),
			One(Melee | Summon, ItemID.SquireGreatHelm, ItemID.SquirePlating, ItemID.SquireGreaves),
			One(Melee | Summon, ItemID.MonkBrows, ItemID.MonkShirt, ItemID.MonkPants),
			One(Ranged | Summon, ItemID.HuntressWig, ItemID.HuntressJerkin, ItemID.HuntressPants),
			One(Magic | Summon, ItemID.ApprenticeHat, ItemID.ApprenticeRobe, ItemID.ApprenticeTrousers),
			One(Melee | Summon, ItemID.SquireAltHead, ItemID.SquireAltShirt, ItemID.SquireAltPants),
			One(Melee | Summon, ItemID.MonkAltHead, ItemID.MonkAltShirt, ItemID.MonkAltPants),
			One(Ranged | Summon, ItemID.HuntressAltHead, ItemID.HuntressAltShirt, ItemID.HuntressAltPants),
			One(Magic | Summon, ItemID.ApprenticeAltHead, ItemID.ApprenticeAltShirt, ItemID.ApprenticeAltPants),
			One(Melee, ItemID.SolarFlareHelmet, ItemID.SolarFlareBreastplate, ItemID.SolarFlareLeggings),
			One(Ranged, ItemID.VortexHelmet, ItemID.VortexBreastplate, ItemID.VortexLeggings),
			One(Magic, ItemID.NebulaHelmet, ItemID.NebulaBreastplate, ItemID.NebulaLeggings),
			One(Summon, ItemID.StardustHelmet, ItemID.StardustBreastplate, ItemID.StardustLeggings),
		};

		private static Set One(ArmorClasses classes, int head, int body, int legs) => new(classes, new[] { head }, new[] { body }, new[] { legs });

		private static Set Hallowed(ArmorClasses classes, int head, int ancientHead) => new(classes, new[] { head, ancientHead },
			new[] { (int)ItemID.HallowedPlateMail, ItemID.AncientHallowedPlateMail }, new[] { (int)ItemID.HallowedGreaves, ItemID.AncientHallowedGreaves });

		public const int RememberMax = 256;

		// main thread only: the modded pieces of each slot, their classes, the answers found
		private static readonly Item[][] moddedPieces = new Item[3][];
		private static readonly Dictionary<int, ArmorClasses> classesOf = new();
		private static readonly Dictionary<(int Slot, int A, int B, ArmorClasses Class), Item> found = new();
		private static GlobalItem[] setGlobals = Array.Empty<GlobalItem>();

		public override void Load() {
			try {
				On_Player.UpdateArmorSets += Complete;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.ArtifactArmor", e);
			}
		}

		public override void PostSetupContent() {
			setGlobals = ModContent.GetContent<GlobalItem>().Where(static g => Overrides(g, nameof(GlobalItem.IsArmorSet))).ToArray();
		}

		private static bool Overrides(GlobalItem item, string method) =>
			item.GetType().GetMethod(method, new[] { typeof(Item), typeof(Item), typeof(Item) })?.DeclaringType != typeof(GlobalItem);

		public override void Unload() {
			found.Clear();
			classesOf.Clear();
			Array.Clear(moddedPieces);
			setGlobals = Array.Empty<GlobalItem>();
		}

		private static void Complete(On_Player.orig_UpdateArmorSets orig, Player player, int index) {
			Item standIn = FindStandIn(player, out int slot);
			if (standIn == null) {
				orig(player, index);
				return;
			}
			int head = player.head, body = player.body, legs = player.legs;
			switch (slot) {
				case 0:
					player.head = standIn.headSlot;
					break;
				case 1:
					player.body = standIn.bodySlot;
					break;
				default:
					player.legs = standIn.legSlot;
					break;
			}
			try {
				orig(player, index);
			}
			finally {
				player.head = head;
				player.body = body;
				player.legs = legs;
			}
			try {
				ModdedBonuses(player, slot, standIn);
			}
			catch (Exception e) {                                       // another mod's set that can't do without its own piece: once, never again
				found[KeyOf(player, slot)] = null;
				SafeLog.Error("ArtifactArmor.Bonus", e);
			}
		}

		/// <summary>What <c>ItemLoader.UpdateArmorSet</c> (decompiled) gives for a set, for the stand-in instead of the artifact: the pieces' own
		/// bonuses, then the global items'. A bonus the artifact got by itself (a set that never looks at that slot) isn't given again.</summary>
		private static void ModdedBonuses(Player player, int slot, Item standIn) {
			Item worn0 = player.armor[0], worn1 = player.armor[1], worn2 = player.armor[2];
			Item head = slot == 0 ? standIn : worn0, body = slot == 1 ? standIn : worn1, legs = slot == 2 ? standIn : worn2;
			for (int k = 0; k < 3; k++) {
				ModItem piece = (k == 0 ? head : k == 1 ? body : legs).ModItem;
				if (piece != null && piece.IsArmorSet(head, body, legs) && (k == slot || !piece.IsArmorSet(worn0, worn1, worn2))) {
					piece.UpdateArmorSet(player);
				}
			}
			for (int k = 0; k < setGlobals.Length; k++) {
				string set = setGlobals[k].IsArmorSet(head, body, legs);
				if (!string.IsNullOrEmpty(set) && set != setGlobals[k].IsArmorSet(worn0, worn1, worn2)) {
					setGlobals[k].UpdateArmorSet(player, set);
				}
			}
		}

		/// <summary>The real piece the player's one artifact armor piece stands in for, and its armor slot; null with none worn, with two of
		/// them (nothing says whose set it is), or when it completes no set.</summary>
		public static Item FindStandIn(Player player, out int slot) {
			slot = -1;
			for (int k = 0; k < 3; k++) {
				if (player.armor[k].ModItem is IArtifactArmor) {
					if (slot >= 0) {
						return null;
					}
					slot = k;
				}
			}
			if (slot < 0) {
				return null;
			}
			(int Slot, int A, int B, ArmorClasses Class) key = KeyOf(player, slot);
			if (!found.TryGetValue(key, out Item standIn)) {
				standIn = Search(slot, player.armor[slot == 0 ? 1 : 0], player.armor[slot == 2 ? 1 : 2], key.Class);
				if (found.Count >= RememberMax) {
					found.Clear();
				}
				found[key] = standIn;
			}
			return standIn;
		}

		private static (int Slot, int A, int B, ArmorClasses Class) KeyOf(Player player, int slot) => (slot, player.armor[slot == 0 ? 1 : 0].type,
			player.armor[slot == 2 ? 1 : 2].type, player.armor[slot].ModItem is IArtifactArmor artifact ? artifact.SetClass : ArmorClasses.None);

		/// <summary><paramref name="a"/> and <paramref name="b"/>: the other two pieces, top to bottom.</summary>
		private static Item Search(int slot, Item a, Item b, ArmorClasses wanted) {
			if (a.IsAir && b.IsAir) {
				return null;
			}
			Item classless = null;
			foreach (Set set in Vanilla) {
				if (!Fits(set, slot, a.type, b.type) || !ContentSamples.ItemsByType.TryGetValue(PieceOf(set, slot), out Item piece)) {
					continue;
				}
				if ((set.Classes & wanted) != 0) {
					return piece;
				}
				if (set.Classes == ArmorClasses.None) {
					classless ??= piece;
				}
			}
			foreach (Item piece in Modded(slot)) {
				if (!IsModdedSet(slot, piece, a, b)) {
					continue;
				}
				ArmorClasses classes = ClassesOf(piece);
				if ((classes & wanted) != 0) {
					return piece;
				}
				if (classes == ArmorClasses.None) {
					classless ??= piece;
				}
			}
			return classless;
		}

		private static bool Fits(Set set, int slot, int a, int b) => slot switch {
			0 => Has(set.Bodies, a) && (set.Legs == null || Has(set.Legs, b)),
			1 => Has(set.Heads, a) && (set.Legs == null || Has(set.Legs, b)),
			_ => set.Legs != null && Has(set.Heads, a) && Has(set.Bodies, b),
		};

		private static int PieceOf(Set set, int slot) => slot switch {
			0 => set.Heads[0],
			1 => set.Bodies[0],
			_ => set.Legs[0],
		};

		private static bool Has(int[] types, int type) => Array.IndexOf(types, type) >= 0;

		/// <summary>Every modded piece of armor for a slot, vanilla's hats that a modded robe asks for among the heads.</summary>
		private static Item[] Modded(int slot) => moddedPieces[slot] ??= ContentSamples.ItemsByType.Values.Where(i => !i.IsAir
			&& (slot == 0 ? i.headSlot : slot == 1 ? i.bodySlot : i.legSlot) >= 0 && i.ModItem is not IArtifactArmor
			&& (i.ModItem != null || i.type is ItemID.WizardHat or ItemID.MagicHat)).ToArray();

		private static bool IsModdedSet(int slot, Item piece, Item a, Item b) {
			Item head = slot == 0 ? piece : a, body = slot == 0 ? a : slot == 1 ? piece : b, legs = slot == 2 ? piece : b;
			try {
				return head.ModItem?.IsArmorSet(head, body, legs) == true || body.ModItem?.IsArmorSet(head, body, legs) == true
					|| legs.ModItem?.IsArmorSet(head, body, legs) == true;
			}
			catch (Exception e) {
				SafeLog.Error("ArtifactArmor.IsArmorSet", e);
				return false;
			}
		}

		/// <summary>The classes a piece of armor helps, read off what it gives a player nobody plays: damage, crit, attack speed or knockback of a
		/// class; steam is the Mechanist's, minions and sentries the summoner's, mana the mage's.</summary>
		public static ArmorClasses ClassesOf(Item piece) {
			if (piece == null || piece.IsAir) {
				return ArmorClasses.None;
			}
			if (classesOf.TryGetValue(piece.type, out ArmorClasses known)) {
				return known;
			}
			ArmorClasses classes = ArmorClasses.None;
			try {
				Player bare = new() { whoAmI = Main.maxPlayers - 1 }, dressed = new() { whoAmI = Main.maxPlayers - 1 };
				bare.ResetEffects();
				dressed.ResetEffects();
				dressed.GrantArmorBenefits(piece);
				piece.ModItem?.UpdateEquip(dressed);
				for (int k = 0; k < DamageClassLoader.DamageClassCount; k++) {
					DamageClass c = DamageClassLoader.GetDamageClass(k);
					if (c == DamageClass.Default || c == DamageClass.Generic) {
						continue;
					}
					if (bare.GetDamage(c) != dressed.GetDamage(c) || bare.GetCritChance(c) != dressed.GetCritChance(c)
						|| bare.GetAttackSpeed(c) != dressed.GetAttackSpeed(c) || bare.GetKnockback(c) != dressed.GetKnockback(c)) {
						classes |= FlagOf(c);
					}
				}
				if (dressed.maxMinions != bare.maxMinions || dressed.maxTurrets != bare.maxTurrets) {
					classes |= ArmorClasses.Summon;
				}
				if (dressed.statManaMax2 != bare.statManaMax2 || dressed.manaCost != bare.manaCost) {
					classes |= ArmorClasses.Magic;
				}
				SteamPlayer had = bare.GetModPlayer<SteamPlayer>(), has = dressed.GetModPlayer<SteamPlayer>();
				if (has.SteamMaxBonus != had.SteamMaxBonus || has.SteamRegenMultiplier != had.SteamRegenMultiplier
					|| has.SteamCostMultiplier != had.SteamCostMultiplier || has.SteamRegen != had.SteamRegen) {
					classes |= ArmorClasses.Mechanist;
				}
			}
			catch (Exception e) {
				SafeLog.Error("ArtifactArmor.ClassesOf", e);           // another mod's piece that can't be read: a set of no class
			}
			classesOf[piece.type] = classes;
			return classes;
		}

		private static ArmorClasses FlagOf(DamageClass c) {
			if (c is MechanistDamage) {
				return ArmorClasses.Mechanist;
			}
			ArmorClasses flags = ArmorClasses.None;
			flags |= Is(c, DamageClass.Melee) ? ArmorClasses.Melee : 0;
			flags |= Is(c, DamageClass.Ranged) ? ArmorClasses.Ranged : 0;
			flags |= Is(c, DamageClass.Magic) ? ArmorClasses.Magic : 0;
			flags |= Is(c, DamageClass.Summon) ? ArmorClasses.Summon : 0;
			return flags != ArmorClasses.None ? flags : ArmorClasses.Other;
		}

		private static bool Is(DamageClass c, DamageClass of) => c == of || c.GetEffectInheritance(of);
	}
}
