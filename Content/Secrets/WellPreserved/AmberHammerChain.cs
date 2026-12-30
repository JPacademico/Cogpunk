using System;
using System.Collections.Generic;
using Cogpunk.Content.Gems;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>What the hammer is by its owner's research: as it was found, or one of its two transformations (a fork: one seals the other).</summary>
	public enum HammerForm : byte
	{
		Amber,
		Jade,
		Reliquary,
	}

	/// <summary>
	/// The Amber Hammer's artifact chain, the user's own since 0.93.0 (2026-12-29: "amber hammer node chain rework"; the one of 0.92.0 was mine). The nodes themselves are <see cref="ResearchNodes"/>'
	/// (<c>AddAmberHammerChain</c>). A <b>charged</b> attack is a slam at full charge, however it came by it:
	/// <list type="number">
	/// <item><b>Quick Set</b> ("every fouth slam its a fully charged slam from the start (its wasted if the player also procs with the "full circle" charged effect)"): <see cref="QuickEvery"/>.</item>
	/// <item><b>Caught in Amber</b> ("slams send spikes of amber from the ground (charged attacks sends further and with more damage) and right click attacks shatter on impact dealing bonus area damage (the
	/// skull should still return)"): <see cref="Spikes"/>, <see cref="AmberSpike"/>; <see cref="AmberShatter"/>. How hard is mine to say, and grows with every node after it (<see cref="spikePercent"/>,
	/// <see cref="shatterPercent"/>), so that the chain keeps up with the weapons of its stages.</item>
	/// <item><b>Full Circle</b> ("the player has to grab the skull ... make it so it has a little homming so its easier to catch it back but not baby easy"): the skull comes back through the air
	/// (<see cref="AmberHammerAmber"/>), and caught it charges the next slam.</item>
	/// <item><b>Extinction Event</b> ("fully charged attacks calls a burning amber meteor that deals 50% of a charged attack damage in a area (in a distant enemy if possible, if not it aims on the same target
	/// the attack hit)"): <see cref="Meteor"/>.</item>
	/// <item>The fork. <b>Jadefied</b> ("transforms the amber into jade and make so all attacks inflict jade curse (including the charged extra effects like amber ground spikes) and charged attacks deal 50% more
	/// damage to jade petrified enemies"). Or <b>Amber Reliquary</b> ("charged attacks extra effects (the spikes, meteor, etc) deal holy damage instead of normal melee damage (still scales with melee) also the
	/// shatter from the right click should be a holy cool explosion that deals holy damage"): <see cref="Bless"/>.</item>
	/// <item><b>Preserved</b>: <see cref="AmberShellPlayer"/>.</item>
	/// </list>
	/// <para>Each also adds base damage (<see cref="nodeDamage"/>: 71 grows to 250). Measured with <c>tools/server-test --only batch93</c> and held against the weapon of its materials' stage
	/// (docs/balance/artifacts.csv). The research is the wielder's and synced, so every side knows the form; what an attack calls up is the owner's to spawn.</para>
	/// </summary>
	internal static class AmberHammerChain
	{
		public const int QuickEvery = 4;
		public const int CircleTicks = 3 * 60;
		public const int TapSpikes = 4, FullSpikes = 12, SpikeApart = 26;
		public const int ShatterTiles = 6;
		public const int MeteorPercent = 50, MeteorTiles = 8;              // percent of a charged slam
		public const int MeteorLeast = 12, MeteorWide = 60, MeteorHigh = 34;      // tiles: how far off the enemy it goes for is
		public const int PetrifiedPercent = 50;

		internal const int QuickNode = 0, CaughtNode = 1, CircleNode = 2, ExtinctionNode = 3, JadeNode = 4, ReliquaryNode = 5, PreservedNode = 6;
		internal static readonly string[] Chain = { ResearchNodes.QuickSet, ResearchNodes.CaughtInAmber, ResearchNodes.FullCircle, ResearchNodes.ExtinctionEvent, ResearchNodes.Jadefied, ResearchNodes.AmberReliquary,
			ResearchNodes.Preserved };
		/// <summary>The base damage each adds (the fork's two count once): the user's numbers.</summary>
		private static readonly int[] nodeDamage = { 5, 4, 20, 0, 50, 50, 100 };
		/// <summary>By how many nodes there are after Caught in Amber. Percent of the hammer's damage: a spike's of a slam without charge (a charged one's twice), and the shatter's. And how many of a slam's spikes
		/// strike the same enemy, however wide it is (0.94.0, user: "held slams alone should only marginaly beat daybreak at last step": until then a big one was struck once more than a small one).</summary>
		private static readonly int[] spikePercent = { 25, 35, 45, 60, 125 }, shatterPercent = { 50, 75, 100, 200, 400 }, spikeStrikes = { 1, 1, 1, 2, 3 };
		/// <summary>Ticks between two of them.</summary>
		private const int StrikesApart = 5;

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

		public static HammerForm FormOf(Player player) {
			if (player == null) {
				return HammerForm.Amber;
			}
			ResearchPlayer research = player.GetModPlayer<ResearchPlayer>();
			return research.Has(Node(JadeNode)) ? HammerForm.Jade : research.Has(Node(ReliquaryNode)) ? HammerForm.Reliquary : HammerForm.Amber;
		}

		public static int BonusDamage(Player player) {
			ResearchPlayer research = player.GetModPlayer<ResearchPlayer>();
			int bonus = 0;
			for (int k = 0; k < nodeDamage.Length; k++) {
				if (research.Has(Node(k))) {
					bonus += nodeDamage[k];
				}
			}
			return bonus;
		}

		/// <summary>How many steps the chain has gone since Caught in Amber.</summary>
		private static int Grown(Player player) => (Has(player, CircleNode) ? 1 : 0) + (Has(player, ExtinctionNode) ? 1 : 0) + (FormOf(player) != HammerForm.Amber ? 1 : 0) + (Has(player, PreservedNode) ? 1 : 0);

		/// <summary>What one spike deals, percent of the hammer's damage: <paramref name="charge"/> 0 a tapped slam's, 1 a charged one's.</summary>
		public static float SpikePercent(Player player, float charge) => spikePercent[Grown(player)] * (1f + charge);

		public static int ShatterPercent(Player player) => shatterPercent[Grown(player)];

		/// <summary>How many of one slam's spikes strike the same enemy.</summary>
		public static int SpikeStrikes(Player player) => spikeStrikes[Grown(player)];

		public static int Share(int damage, float percent) => Math.Max(1, (int)MathF.Round(damage * percent / 100f));

		/// <summary>The owner's client, working out any blow of the hammer's: <paramref name="charged"/>, on somebody turned to jade, by the jade hammer.</summary>
		public static void Modify(Player owner, NPC target, bool charged, ref NPC.HitModifiers modifiers) {
			if (charged && Has(owner, JadeNode) && JadeCurseNPC.Petrified(target)) {
				modifiers.SourceDamage *= 1f + PetrifiedPercent / 100f;
			}
		}

		/// <summary>The owner's client, after any blow of the hammer's (the slam, what is thrown, and all that they call up).</summary>
		public static void OnHit(Player owner, NPC target) {
			if (owner.whoAmI == Main.myPlayer && target.active && !target.friendly && Has(owner, JadeNode)) {
				JadeCurseNPC.Hit(target);
			}
		}

		/// <summary>The owner's client: what an attack of the reliquary calls up is holy (the hammer's melee damage, as it was given; no defense is asked).</summary>
		internal static void Bless(Player owner, Projectile called) {
			if (FormOf(owner) == HammerForm.Reliquary) {
				called.DamageType = ModContent.GetInstance<HolyDamageClass>();
			}
		}

		/// <summary>
		/// The owner's client: a slam has come down, its head at <paramref name="head"/>. Spikes come up one after another ahead of it, over steps and down drops, until a wall or a pit: <see cref="TapSpikes"/>
		/// of them, up to <see cref="FullSpikes"/> by its charge (0..1), and twice as hard. There has to be ground under it.
		/// </summary>
		public static void Spikes(Player owner, Item item, Vector2 head, float charge) {
			if (owner.whoAmI != Main.myPlayer || !MathSafety.IsFinite(head) || !Has(owner, CaughtNode) || !SlamWave.Surface((int)(head.X / 16f), head.Y, 4, 5, out int row)) {
				return;
			}
			charge = MathHelper.Clamp(charge, 0f, 1f);
			int count = (int)MathF.Round(MathHelper.Lerp(TapSpikes, FullSpikes, charge)), way = owner.direction, column = (int)(head.X / 16f), type = ModContent.ProjectileType<AmberSpike>();
			int damage = Share(owner.GetWeaponDamage(item), SpikePercent(owner, charge));
			float y = row * 16f, knockback = owner.GetWeaponKnockback(item) * 0.5f;
			IEntitySource source = owner.GetSource_ItemUse(item);
			owner.GetModPlayer<AmberHammerPlayer>().NewSpikes();
			for (int k = 0; k < count; k++) {
				float x = head.X + way * SpikeApart * k;
				for (int goal = (int)(x / 16f); column != goal;) {               // every column on the way: a wall one tile thick stops them, too
					column += way;
					if (!SlamWave.Surface(column, y, 3, 6, out int at)) {
						return;
					}
					y = at * 16f;
				}
				if (SafeSpawn.TryNewProjectile(source, new Vector2(x, y), Vector2.Zero, type, damage, knockback, out Projectile spike, owner.whoAmI, 2 * k, way * (1 + k), charge >= 1f ? 1f : 0f)) {
					Bless(owner, spike);
					spike.idStaticNPCHitCooldown = StrikesApart;                 // the owner's client strikes with it, nobody else
				}
			}
		}

		/// <summary>
		/// The owner's client: a charged attack of <paramref name="damage"/> (the hammer's own, without the charge) has struck <paramref name="struck"/> (or nobody) at <paramref name="at"/>. The meteor goes for an
		/// enemy that is far off if there is one, a boss before all others, then the nearest of them; else for the one that was struck; else down on the place.
		/// </summary>
		public static void Meteor(Player owner, IEntitySource source, int damage, float knockback, Vector2 at, NPC struck) {
			if (owner.whoAmI != Main.myPlayer || !Has(owner, ExtinctionNode) || !MathSafety.IsFinite(at)) {
				return;
			}
			struck = struck != null && struck.active && struck.life > 0 ? struck : null;
			NPC goal = Distant(at, struck) ?? struck;
			AmberMeteor.Send(owner, source, goal?.Center ?? at, goal?.whoAmI ?? -1, Share(damage, AmberHammer.MaxDamageMult * MeteorPercent), knockback);
		}

		private static NPC Distant(Vector2 at, NPC struck) {
			NPC best = null, root = struck == null ? null : JadeCurseNPC.Root(struck);
			float least = float.MaxValue;
			foreach (NPC npc in Main.ActiveNPCs) {
				Vector2 off = npc.Center - at;
				if (Math.Abs(off.X) > MeteorWide * 16f || Math.Abs(off.Y) > MeteorHigh * 16f || !npc.CanBeChasedBy() || root != null && JadeCurseNPC.Root(npc).whoAmI == root.whoAmI) {
					continue;
				}
				float far = off.Length();
				if (far < MeteorLeast * 16f) {
					continue;
				}
				far -= CogpunkSets.IsBossOrMiniboss(npc) ? 10000f : 0f;
				if (far < least) {
					least = far;
					best = npc;
				}
			}
			return best;
		}

		// --- what is seen and said of it ---

		public static int DustOf(HammerForm form) => form switch { HammerForm.Jade => DustID.GemEmerald, HammerForm.Reliquary => DustID.GoldFlame, _ => DustID.AmberBolt };

		/// <summary>The light its stone gives.</summary>
		public static Vector3 LightOf(HammerForm form) => form switch { HammerForm.Jade => new Vector3(0.22f, 0.66f, 0.42f), HammerForm.Reliquary => new Vector3(0.80f, 0.68f, 0.42f), _ => new Vector3(0.75f, 0.45f, 0.10f) };

		private static readonly Color Resin = new(255, 196, 84), Green = new(123, 217, 167);

		/// <summary>The tooltip's lines for what the reader has researched, after the item's own.</summary>
		internal static void Tell(List<TooltipLine> tooltips, Mod mod, Player reader) {
			HammerForm form = FormOf(reader);
			if (form != HammerForm.Amber) {
				int name = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "ItemName");
				if (name >= 0) {
					tooltips[name].Text = NameOf(form);
				}
			}
			int last = tooltips.FindLastIndex(static line => line.Mod == "Terraria" && line.Name.StartsWith("Tooltip", StringComparison.Ordinal)), at = last >= 0 ? last + 1 : tooltips.Count;
			void Add(int node, Color color, params object[] with) {
				if (Has(reader, node)) {
					tooltips.Insert(at++, new TooltipLine(mod, Chain[node], Language.GetTextValue("Mods.Cogpunk.Items.AmberHammer.Lines." + Chain[node], with)) { OverrideColor = color });
				}
			}
			Color stone = form == HammerForm.Jade ? Green : Resin;
			Add(QuickNode, stone, QuickEvery);
			Add(CaughtNode, stone, SpikePercent(reader, 0f), SpikePercent(reader, 1f), ShatterPercent(reader));
			Add(CircleNode, stone);
			Add(ExtinctionNode, stone, (int)(AmberHammer.MaxDamageMult * MeteorPercent));
			Add(JadeNode, Green, PetrifiedPercent);
			Add(ReliquaryNode, ElementTooltip.Holy);
			if (Has(reader, PreservedNode)) {
				string key = AmberShellSystem.BoundKey();
				Add(PreservedNode, stone, key ?? Language.GetTextValue("Mods.Cogpunk.Items.AmberHammer.Lines.NoKey"));
			}
		}

		internal static string NameOf(HammerForm form) => Language.GetTextValue("Mods.Cogpunk.Items.AmberHammer." + (form == HammerForm.Jade ? "JadeName" : "ReliquaryName"));
	}

	/// <summary>The hammer's sheets by its form (clients): the whole, the headless, its light, what is thrown and its light, the skull, the reliquary's aura; art/artifacts/amber_hammer.</summary>
	internal sealed class AmberHammerArt : ModSystem
	{
		private const string Folder = "Cogpunk/Content/Secrets/WellPreserved/";
		private static readonly string[] names = { "AmberHammer", "JadefiedHammer", "AmberReliquary" };
		private static readonly Asset<Texture2D>[] whole = new Asset<Texture2D>[3], headless = new Asset<Texture2D>[3], glow = new Asset<Texture2D>[3], amber = new Asset<Texture2D>[3], amberGlow = new Asset<Texture2D>[3];
		private static Asset<Texture2D> skull, aura, shard;

		public override void Load() {
			for (int k = 0; k < names.Length; k++) {
				whole[k] = DepthLayers.RequestOptional(Folder + names[k]);
				headless[k] = DepthLayers.RequestOptional(Folder + names[k] + "_Headless");
				glow[k] = DepthLayers.RequestOptional(Folder + names[k] + "_Glow");
				amber[k] = DepthLayers.RequestOptional(Folder + names[k] + "Amber");
				amberGlow[k] = DepthLayers.RequestOptional(Folder + names[k] + "Amber_Glow");
			}
			skull = DepthLayers.RequestOptional(Folder + "AmberSkull");
			aura = DepthLayers.RequestOptional(Folder + "AmberReliquary_Aura");
			shard = DepthLayers.RequestOptional(Folder + "AmberShard");
		}

		public override void Unload() {
			foreach (Asset<Texture2D>[] sheets in new[] { whole, headless, glow, amber, amberGlow }) {
				Array.Clear(sheets);
			}
			skull = aura = shard = null;
			AmberHammerChain.Unload();
		}

		private static Texture2D Of(Asset<Texture2D> sheet) => sheet?.IsLoaded == true ? sheet.Value : null;

		public static Texture2D Whole(HammerForm form) => Of(whole[(int)form]);
		public static Texture2D Headless(HammerForm form) => Of(headless[(int)form]);
		public static Texture2D Glow(HammerForm form) => Of(glow[(int)form]);
		public static Texture2D Thrown(HammerForm form) => Of(amber[(int)form]);
		public static Texture2D ThrownGlow(HammerForm form) => Of(amberGlow[(int)form]);
		public static Texture2D Skull => Of(skull);
		public static Texture2D Aura => Of(aura);
		public static Texture2D Shard => Of(shard);

		/// <summary>The aura's picture now.</summary>
		public static Rectangle AuraFrame => new(0, (int)(Main.GlobalTimeWrappedHourly * 12f) % AmberArtData.AuraFrames * (AmberArtData.AuraHigh + 2), AmberArtData.AuraWide, AmberArtData.AuraHigh);
	}
}
