using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Research;
using Terraria;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Equipment
{
	/// <summary>
	/// Cogpunk's artifact slot: an extra accessory slot (a tModLoader <c>ModAccessorySlot</c>: functional, vanity and dye, under vanilla's), in brass and rivets, for artifacts only. Shown with a padlock from the
	/// start; the secret node "Very Cog, Very Punk" opens it (0.89.0, user: "defeating all mech bosses reveal a new secret node called "very cog, very punk" that costs 4 knowledge points and unlocks the cogpunk
	/// artifact accessory slot this slot should only accept artifact tier accessories").
	/// <para><b>Open or shut</b> is read off the character's research (<see cref="Open"/>), which is saved by name and sent to every side; the slot keeps no flag of its own that could disagree with it.</para>
	/// <para><b>Nothing in it can vanish</b> (user: "Verify for bugs like itens vanishing on this slot when reloading or reentering the world"):</para>
	/// <list type="bullet">
	/// <item>tModLoader saves what is in it with the character by the slot's name (this class must keep its name), and keeps it even while the mod is away (<c>UnloadedAccessorySlot</c>);</item>
	/// <item>it is one slot for all three loadouts (<see cref="HasEquipmentLoadoutSupport"/>): changing the loadout neither empties it nor hides an artifact in a loadout one has forgotten. Where another loadout wears
	/// an artifact of its own, this one rests until one of the two is taken off;</item>
	/// <item>a slot that is shut still gives back what is in it: tModLoader lets an empty cursor take from it;</item>
	/// <item>the audit that lets no artifact exist twice looks into it as into any other slot (<see cref="Core.Systems.StowedItems"/>), and a mediumcore death leaves it with its owner (<c>KeepItemHooks</c>).</item>
	/// </list>
	/// <para>The rule that only one artifact accessory is worn at a time holds here as well (<see cref="ArtifactGlobalItem.CanEquipAccessory"/>): the slot spares its wearer one of the others.</para>
	/// </summary>
	public sealed class CogpunkAccessorySlot : ModAccessorySlot
	{
		private const string Folder = "Cogpunk/Content/Equipment/";

		/// <summary><paramref name="player"/> has researched what opens it (every side).</summary>
		public static bool Open(Player player) => player != null && player.TryGetModPlayer(out ResearchPlayer research) && research.Has(ResearchNodes.VeryCogVeryPunk);

		private static bool Unlocked => Open(Player);

		public override bool HasEquipmentLoadoutSupport => false;

		public override bool IsEnabled() => Unlocked;

		/// <summary>Shown even while locked (tModLoader hides a disabled slot unless it holds something).</summary>
		public override bool IsVisibleWhenNotEnabled() => true;

		/// <summary>May it go in here at all? An artifact one wears, in either place; a dye beside it.</summary>
		public static bool Takes(Item item, AccessorySlotType place) => item != null && (item.IsAir || (place == AccessorySlotType.DyeSlot ? item.dye > 0 : item.accessory && ArtifactSystem.IsArtifact(item)));

		public override bool CanAcceptItem(Item checkItem, AccessorySlotType context) => Unlocked && Takes(checkItem, context) && base.CanAcceptItem(checkItem, context);

		/// <summary>A right click on an artifact puts it here rather than into one of the others, unless one of those has an artifact already (only one is worn).</summary>
		public override bool ModifyDefaultSwapSlot(Item item, int accSlotToSwapTo) {
			if (!Unlocked || !Takes(item, AccessorySlotType.FunctionalSlot)) {
				return false;
			}
			for (int k = 3; k < 10 && k < Player.armor.Length; k++) {
				if (ArtifactSystem.IsArtifact(Player.armor[k])) {
					return false;
				}
			}
			return true;
		}

		public override string FunctionalBackgroundTexture => Folder + "CogpunkSlot_Back";
		public override string VanityBackgroundTexture => Folder + "CogpunkSlot_BackVanity";
		public override string DyeBackgroundTexture => Folder + "CogpunkSlot_BackDye";
		public override string FunctionalTexture => Folder + (Unlocked ? "CogpunkSlot_Artifact" : "CogpunkSlot_Lock");
		public override string VanityTexture => FunctionalTexture;
		public override string DyeTexture => Folder + (Unlocked ? "CogpunkSlot_Cog" : "CogpunkSlot_Lock");

		/// <summary>What it is, while there is nothing in it whose own words would show: and, while it is shut, what would open it.</summary>
		public override void OnMouseHover(AccessorySlotType context) {
			Item here = context switch {
				AccessorySlotType.FunctionalSlot => FunctionalItem,
				AccessorySlotType.VanitySlot => VanityItem,
				_ => DyeItem,
			};
			if (here is { IsAir: false }) {
				return;
			}
			ResearchNode node = ResearchNodes.Get(ResearchNodes.VeryCogVeryPunk);
			Main.hoverItemName = Unlocked ? Language.GetTextValue("Mods.Cogpunk.Equipment.SlotName")
				: node != null && Player.GetModPlayer<ResearchPlayer>().Visible(node) ? Language.GetTextValue("Mods.Cogpunk.Equipment.SlotResearch", node.DisplayName.Value, node.Cost)
				: Language.GetTextValue("Mods.Cogpunk.Equipment.SlotLocked");
		}
	}
}
