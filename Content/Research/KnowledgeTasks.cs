using Cogpunk.Content.Elites;
using Terraria;
using Terraria.ID;
using Terraria.Localization;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// The tasks that give knowledge points, each worth one point, once per character: The keys are saved names:
	/// never rename one.
	/// </summary>
	public static class KnowledgeTasks
	{
		public const string Angler5 = "Angler5", CoralChest = "CoralChest", Platinum10 = "Platinum10", SkyIsland = "SkyIsland",
			Marble = "Marble", Granite = "Granite", PinkSlime = "PinkSlime", Gnome = "Gnome", TravelingMerchant = "TravelingMerchant",
			Combinator = "Combinator", FallenStar = "FallenStar", Town10 = "Town10",
			GlowingMushroom = "GlowingMushroom";

		/// <summary>Vanilla's chest styles (decompiled 1.4.4 <c>Item.SetDefaults</c>: the Water Chest is tile 21 style 17, the
		/// Reef Chest, <c>ItemID.CoralChest</c> 5156, tile 467 style 14).</summary>
		public const int WaterChestStyle = 17, ReefChestStyle = 14;

		public static string Stone(int index) => "FundamentalStone" + (index + 1);

		/// <summary>The keys of <see cref="Stone"/>, built once; null outside 0.4.</summary>
		private static readonly string[] stoneKeys = { "FundamentalStone1", "FundamentalStone2", "FundamentalStone3", "FundamentalStone4",
			"FundamentalStone5" };

		public static string StoneKey(int index) => index >= 0 && index < stoneKeys.Length ? stoneKeys[index] : null;

		public const string DemonAltar = "DemonAltar";

		public const string EvilHeart = "EvilHeart";
		public const string Diamond = "Diamond";
		/// <summary>
		/// A kind of townsfolk moving into the world for the first time: one point per kind, to every player in the
		/// world as it arrives, once per character (the key names the kind); the world remembers every kind that has
		/// lived in it, so a respawn never counts (<see cref="ResearchWorld"/>).
		/// </summary>
		public static string TownNPC(int type) => "TownNPC:" + NameOf(type);

		public const string PlayerKill = "PlayerKill";
		public const string PiggyBank = "PiggyBank";

		/// <summary>Rare kills. 0.64.0 (user: "killing a coghawk should not rewarda knowledge point anymore but killing a crystal lizard
		/// and nymph should"): the Coghawk's key is gone from here (a character that earned it keeps the point), the Crystal Lizard's and
		/// the Nymph's (the Lost Girl's true form, either counts) are new.</summary>
		public const string Driller = "Driller", CrystalLizard = "CrystalLizard", Nymph = "Nymph";

		public static string Elite(EliteTier tier) => tier switch {
			EliteTier.Bronze => "EliteBronze",
			EliteTier.Silver => "EliteSilver",
			EliteTier.Gold => "EliteGold",
			EliteTier.Infernal => "EliteInfernal",
			_ => null,
		};

		public const string LifeCrystal = "LifeCrystal";

		/// <summary>0.5.0: one point per distinct non-default wood kind obtained, saved by item name.</summary>
		public static string Wood(int itemType) => "Wood:" + ItemNameOf(itemType);

		/// <summary>A boss or mini-boss by its canonical NPC type (the Twins and the Eater of Worlds count once).</summary>
		public static string Boss(int type) => "Boss:" + NameOf(type);

		public static string Event(string name) => "Event:" + name;

		/// <summary>The item's saved name: vanilla's internal name, or Mod/Name for a modded item.</summary>
		public static string ItemNameOf(int type) {
			if (type > 0 && type < ItemID.Count) {
				return ItemID.Search.TryGetName(type, out string n) ? n : type.ToString();
			}
			Terraria.ModLoader.ModItem modItem = type >= ItemID.Count && type < Terraria.ModLoader.ItemLoader.ItemCount
				? Terraria.ModLoader.ItemLoader.GetItem(type)
				: null;
			return modItem != null ? modItem.FullName : type.ToString();
		}

		/// <summary>The NPC's saved name: vanilla's internal name, or Mod/Name for a modded NPC.</summary>
		public static string NameOf(int type) {
			if (type > 0 && type < NPCID.Count) {
				return NPCID.Search.TryGetName(type, out string n) ? n : type.ToString();
			}
			Terraria.ModLoader.ModNPC modNPC = type >= NPCID.Count && type < Terraria.ModLoader.NPCLoader.NPCCount ? Terraria.ModLoader.NPCLoader.GetNPC(type) : null;
			return modNPC != null ? modNPC.FullName : type.ToString();
		}

		/// <summary>Housed town NPCs in the world (every client has them: vanilla syncs homes).</summary>
		public static int HousedTownNPCs() {
			int n = 0;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.townNPC && !npc.homeless) {
					n++;
				}
			}
			return n;
		}

		/// <summary>The reason shown for a server-told task (see <see cref="ResearchGrantPacket"/>).</summary>
		public static string BossReason(int type) => Language.GetTextValue("Mods.Cogpunk.Research.Tasks.Boss", Lang.GetNPCNameValue(type));

		public static string EventReason(string name) => Language.GetTextValue("Mods.Cogpunk.Research.Tasks.Event",
			Language.GetTextValue("Mods.Cogpunk.Research.Events." + name));
	}
}
