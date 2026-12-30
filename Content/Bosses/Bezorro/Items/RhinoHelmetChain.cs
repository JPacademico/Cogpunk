using System;
using System.Collections.Generic;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Bosses.Mechactus.Form;
using Cogpunk.Content.Research;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro.Items
{
	/// <summary>What the helm has become: as Bezorro wore it, or one of its two ends (a fork: one seals the other).</summary>
	public enum RhinoForm : byte
	{
		Horned,
		Kabuto,
		Juggernaut,
	}

	/// <summary>
	/// The Rhino Helmet's artifact chain, the user's own since 0.97.0 (2026-12-30: "rhino helm node chain rework: ..."; the one of 0.96.0 was mine). The nodes themselves are <see cref="ResearchNodes"/>'
	/// (<c>AddRhinoHelmetChain</c>). All of it grows out of the helm's own rule, what meets its horns bounces off (<see cref="RhinoHelmetPlayer"/>):
	/// <list type="number">
	/// <item><b>Thick Skinned</b>: "should make so now bounced off attacks deal only 50% of the damage to the player and it can now bounce contact damage aswell (cool clash animation when it happens)".</item>
	/// <item><b>Rhinoplasty</b>: "should make so bounced off damage increases to 100% and bounced projectyles seek enemies" (<see cref="BouncedShot"/>).</item>
	/// <item><b>Payback</b> (saved as HeadFirst, the charge that stood in its place): "next succesfull melee weapon attack after a bounce deals 50% more damage (stacks), also increases bounce chance to 20%". Mine: it stacks up to
	/// <see cref="MostPayback"/> times.</item>
	/// <item><b>Beetlemania</b>: "bouncing an attack increases armor by 3 and attack speed by 2% for 8 seconds (stacks up to 5 times)".</item>
	/// <item>The fork, a skill each, on one key (<see cref="RhinoSkillPlayer"/>), 2 minutes apart. <b>Kabuto</b> (the Japanese for a warrior's helm and for this very beetle): "gives a skill that makes so for the next 5 seconds all
	/// attacks are bounced". Or <b>Juggernaut</b>: "gives a dash skill that ram through deals damage, knocks up enemies and bounces every attack on the way (contact and projectyles)".</item>
	/// <item><b>Stampede</b>: "bounced attacks generate a quick ramming spectral beetle that pierces through enemies (1 for every bounce, no cooldown)" (<see cref="StampedeBeetle"/>).</item>
	/// </list>
	/// <para>Mine to say, where the user gave no number: what the ram and a beetle do (<see cref="RamPercent"/>, <see cref="BeetlePercent"/>), how far the ram goes, and that nothing it meets hurts its wearer.</para>
	/// <para>Balance (D3 rule 11, docs/balance/artifacts.csv): held against the best melee head piece alone, the Hallowed Mask, and up to 80% over what that adds; measured with <c>tools/server-test --only batch97</c>, part
	/// <c>worth</c>, under a boss that strikes as often as it can.</para>
	/// <para>The research is the wearer's and synced, so every side knows it; what a bounce calls is the owner's to spawn.</para>
	/// </summary>
	internal static class RhinoHelmetChain
	{
		public const int PaybackChance = 20, PaybackPercent = 50, MostPayback = 5;
		public const int AngerTicks = 8 * 60, MostAnger = 5, AngerSpeed = 2, AngerDefense = 3;
		public const int SkillRest = 2 * 60 * 60, GuardTicks = 5 * 60;
		public const int RamTicks = 26, RamPercent = 1000;
		public const float RamSpeed = 17f;
		public const int BeetlePercent = 300;

		internal const int ThickNode = 0, PlastyNode = 1, PaybackNode = 2, ManiaNode = 3, KabutoNode = 4, JuggernautNode = 5, StampedeNode = 6;
		internal static readonly string[] Chain = { ResearchNodes.ThickSkinned, ResearchNodes.Rhinoplasty, ResearchNodes.HeadFirst, ResearchNodes.Beetlemania, ResearchNodes.Kabuto, ResearchNodes.Juggernaut, ResearchNodes.Stampede };

		private static ResearchNode[] nodes;                       // found once: no lookup per hit or frame

		private static ResearchNode Node(int k) {
			if (nodes == null) {
				ResearchNode[] found = new ResearchNode[Chain.Length];
				for (int i = 0; i < found.Length; i++) {
					found[i] = ResearchNodes.Get(Chain[i]);
				}
				if (Array.IndexOf(found, null) >= 0) {
					return found[k];                                   // not registered yet: don't keep a partial table
				}
				nodes = found;
			}
			return nodes[k];
		}

		internal static void Unload() => nodes = null;

		public static bool Has(Player player, int node) => player.GetModPlayer<ResearchPlayer>().Has(Node(node));

		public static RhinoForm FormOf(Player player) => Has(player, KabutoNode) ? RhinoForm.Kabuto : Has(player, JuggernautNode) ? RhinoForm.Juggernaut : RhinoForm.Horned;

		public static int BounceChance(Player player) => Has(player, PaybackNode) ? PaybackChance : RhinoHelmet.BounceChance;

		/// <summary>Of what a bounced attack would do to its wearer, how much it still does.</summary>
		public static float TakenShare(Player player) => Has(player, ThickNode) ? RhinoHelmet.BounceShare : 1f;

		/// <summary>Of what struck its wearer, how much a bounce gives back.</summary>
		public static float BounceShare(Player player) => Has(player, PlastyNode) ? 1f : RhinoHelmet.BounceShare;

		public static int Share(int damage, float percent) => Math.Max(1, (int)MathF.Round(damage * percent / 100f));

		/// <summary>What the horns strike with: the melee weapon in hand, or, with something else in it, what Bezorro's own blade would do.</summary>
		public static int Strength(Player player) {
			Item held = player.HeldItem;
			return held != null && held.damage > 0 && held.CountsAsClass(DamageClass.Melee) && held.pick + held.axe + held.hammer == 0 ? player.GetWeaponDamage(held)
				: Math.Max(1, (int)player.GetTotalDamage(DamageClass.Melee).ApplyTo(60f));
		}

		// --- what is seen and said of it ---

		/// <summary>The light of what the horns do, near and further out (added).</summary>
		public static Color GlowOf(RhinoForm form) => form switch { RhinoForm.Kabuto => new Color(255, 214, 120, 0), RhinoForm.Juggernaut => new Color(255, 140, 50, 0), _ => new Color(255, 205, 110, 0) };
		public static Color HemOf(RhinoForm form) => form switch { RhinoForm.Kabuto => new Color(130, 100, 230, 0), RhinoForm.Juggernaut => new Color(160, 50, 15, 0), _ => new Color(110, 80, 190, 0) };

		private static readonly Color Shell = new(176, 164, 246), Gold = new(250, 218, 130), Bronze = new(240, 170, 96);

		private static string Line(string name, params object[] with) => Language.GetTextValue("Mods.Cogpunk.Items.RhinoHelmet.Lines." + name, with);

		/// <summary>The tooltip's lines for what the reader has researched, after the item's own.</summary>
		internal static void Tell(List<TooltipLine> tooltips, Mod mod, Player reader) {
			int last = tooltips.FindLastIndex(static line => line.Mod == "Terraria" && line.Name.StartsWith("Tooltip", StringComparison.Ordinal)), at = last >= 0 ? last + 1 : tooltips.Count;
			void Add(int node, Color color, params object[] with) {
				if (Has(reader, node)) {
					tooltips.Insert(at++, new TooltipLine(mod, Chain[node], Line(Chain[node], with)) { OverrideColor = color });
				}
			}
			string key = RhinoSkillSystem.BoundKey() ?? Line("NoKey");
			Add(ThickNode, Shell);
			Add(PlastyNode, Shell);
			Add(PaybackNode, Shell, PaybackPercent, MostPayback, PaybackChance);
			Add(ManiaNode, Shell, AngerDefense, AngerSpeed, AngerTicks / 60, MostAnger);
			Add(KabutoNode, Gold, key, GuardTicks / 60);
			Add(JuggernautNode, Bronze, key, RamPercent);
			Add(StampedeNode, Shell, BeetlePercent);
		}
	}

	/// <summary>The fork's key (none until the player sets it, as every skill's; its name in the settings file is 0.96.0's, so that whoever had set it keeps it), and the sheets of what the horns do.</summary>
	public sealed class RhinoSkillSystem : ModSystem
	{
		internal static ModKeybind Key { get; private set; }

		private const string Folder = "Cogpunk/Content/Bosses/Bezorro/Items/";
		private static Asset<Texture2D> bow, halo, shell;

		public override void Load() {
			Key = KeybindLoader.RegisterKeybind(Mod, "HornCharge", MechactusFormSystem.Unbound);
			bow = DepthLayers.RequestOptional(Folder + "HornCharge");
			shell = DepthLayers.RequestOptional(Folder + "KabutoShell");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			Key = null;
			bow = halo = shell = null;
			RhinoHelmetChain.Unload();
		}

		private static Texture2D Of(Asset<Texture2D> sheet) => sheet?.IsLoaded == true ? sheet.Value : null;

		internal static Texture2D Bow => Of(bow);
		internal static Texture2D Shell => Of(shell);
		internal static Texture2D Halo => Of(halo);

		/// <summary>Clients: the key it is on, or null.</summary>
		internal static string BoundKey() => MechactusFormSystem.BoundKey(Key);

		internal static void Glow(Vector2 at, Color colour, float size) {
			if (Halo is Texture2D sheet) {
				Main.EntitySpriteDraw(sheet, at, null, colour, 0f, sheet.Size() * 0.5f, size / sheet.Width, SpriteEffects.None);
			}
		}
	}
}
