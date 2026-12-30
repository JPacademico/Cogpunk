using System;
using System.Collections.Generic;
using Cogpunk.Content.Gems;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>The sky in the globe: as it fell, or, while its wearer's skill lasts, what the skill has made of it (user, 2026-12-30: "black hole or seconds sun should only change the orbullon appearence while the
	/// skill is active, then it comes back to normal orbullon").</summary>
	public enum OrbForm : byte
	{
		Sky,
		Hollow,
		Radiant,
	}

	/// <summary>
	/// The Orbullom's artifact chain, the user's own since 0.95.0 (2026-12-30: "great but lets update the orbullom chain"; the one of 0.94.0 was mine). The nodes themselves are <see cref="ResearchNodes"/>'
	/// (<c>AddOrbullomChain</c>). A <b>gift</b> is a fifth attack, however it came to be one (<see cref="OrbullomPlayer"/>): it gives its mana back and sends the stars.
	/// <list type="number">
	/// <item><b>Shooting Star</b> ("it should target a diferent enemy if possible, shooting stars should deal 25% of the attack damage each"): one star (<see cref="OrbStar"/>).</item>
	/// <item><b>Wishing Star</b> ("add another shooting star to the fifth attack and make so stars ignore defense, also every shooting star now have 10% chance to drop a floating star (lasts 5 seconds) on hit that
	/// makes so the next attack count as a fifth attack (stacks)"): <see cref="OrbWish"/>.</item>
	/// <item><b>Alignment</b> ("one more shooting star to the fifth attack and now every star should come infused with a random element (diferent star color for every debuff) ... the more powerfull ones should be
	/// rarer"): <see cref="OrbElements"/>.</item>
	/// <item><b>Constellation</b> ("the final fourth shooting star ... the fifth attack deals 20% more damage and enemies hit by shooting stars take 5% extra damage from the next attack (stacks)"): <see
	/// cref="OrbullomPlayer.ModifyShootStats"/>, <see cref="OrbFoe"/>.</item>
	/// <item>The fork, a skill each, on one key (<see cref="OrbullomSkill"/>). <b>Black Hole</b> ("drags in a area (not global) all projectiles (including players and bosses projectyles) and enemies for 2.5 seconds
	/// and them implodes (cool effect) dealing high area damage that increases with every projectyle sucked. the black hole itself should not deal damage only the implosion"): <see cref="OrbHole"/>. Or <b>Second Sun</b>
	/// ("the next 3 shooting stars voley are condensed into a bigger star that deals 130% of the fifth attack damage in area and aply 4 off the random debuffs ... should deal holy damage and have more chance to drop a
	/// wishing star"): <see cref="OrbSun"/>.</item>
	/// <item><b>Cosmic Revelation</b> ("after using a orbullon skill ... for the next 6 seconds all attacks count as fifth attack, picking up a floating wishing star adds 3 seconds to the duration instead of stacking
	/// additional fifth attacks"): <see cref="CosmicRevelation"/>.</item>
	/// </list>
	/// <para>0.96.0 (user, 2026-12-30: "nerf it a bit so it does not pass the 80% limit"; "make so collecting stars while the cosmic revelation effect lasts makes so the next voley is also a second sun star (if the player
	/// chose second sun instead of black hole), make the chance 40% instead of 50%"): three and four stars share what a volley is worth (<see cref="VolleyPercent"/>), and a star caught in a revelation is a sun more (<see cref="OrbullomPlayer.Wished"/>).</para>
	/// <para>0.97.0 (user, 2026-12-30: "debuffs should last 1.5 seconds and floating stars should not have this timer cap since they are already probability related"): so they do, and nothing holds a floating star back. The
	/// strongest debuffs are rarer for it (<see cref="OrbElements"/>), and a volley shares a third of the attack, not half of it.</para>
	/// <para>0.98.0 (user, 2026-12-30: "undo these you did "Each enemy carries one star debuff at a time." and "Cosmic Revelation ends after 12 seconds at most (it was 15)." and keep it dont try to rebalance again"): both undone.
	/// The chain stays as it is, also where it passes the 80%: <b>it is not to be rebalanced</b>.</para>
	/// <para>Mine to say, where the user gave no number: how long each debuff lasts and how rare it is (<see cref="OrbElements"/>), how far the hole reaches and how hard it implodes, the big star's reach and its chance
	/// of a floating star, and that a revelation lasts <see cref="RevealMost"/> ticks at the most: four stars an attack drop more than one floating star a second, and without an end it would have none.</para>
	/// <para>Balance (D3 rule 11, docs/balance/artifacts.csv; measured with <c>tools/server-test --only batch95</c>, part <c>worth</c>): what a mage's head piece adds to their damage, against the best of the game's own at
	/// each stage, the piece alone, for the orb completes whatever mage's set it is worn with (<see cref="ArtifactArmorSets"/>).</para>
	/// <para>The research is the wearer's and synced, so every side knows it; what a gift calls is the owner's to spawn.</para>
	/// </summary>
	internal static class OrbullomChain
	{
		public const int MostStars = Orbullom.Every - 1;
		/// <summary>Percent of the weapon's damage: what a star does, and what a volley of them does at the most, shared by its stars (0.96.0).</summary>
		public const float StarPercent = 25f, VolleyPercent = 100f / 3f;
		public const int WishChance = 10, WishTicks = 5 * 60, MostAfloat = 10, MostWishes = 30;
		public const int FifthPercent = 20, MarkPercent = 5, MostMarks = 20, MarkTicks = 10 * 60;
		public const int HolePercent = 1000, HoleMorePercent = 50, HoleMostShots = 40, HoleTicks = 150, HoleTiles = 22, ImplosionTiles = 14;
		public const int SunVolleys = 3, MostSuns = 6, SunPercent = 130, SunTiles = 8, SunElements = 4, SunWishChance = 40;
		public const int RevealTicks = 6 * 60, RevealMore = 3 * 60, RevealMost = 15 * 60;
		public const int SkillRest = 3 * 60 * 60;
		public const int SightTiles = 62, AimTiles = 16, MostAlive = 60;
		private const int MostGoals = MostStars + 1;

		internal const int StarNode = 0, WishNode = 1, ElementNode = 2, MarkNode = 3, HoleNode = 4, SunNode = 5, RevealNode = 6;
		internal static readonly string[] Chain = { ResearchNodes.ShootingStar, ResearchNodes.WishingStar, ResearchNodes.Alignment, ResearchNodes.Constellation, ResearchNodes.BlackHole, ResearchNodes.SecondSun,
			ResearchNodes.CosmicRevelation };

		private static ResearchNode[] nodes;                       // found once: no lookup per attack or frame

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

		/// <summary>What the skill of <paramref name="player"/>'s fork makes of the sky.</summary>
		public static OrbForm Fork(Player player) => Has(player, HoleNode) ? OrbForm.Hollow : Has(player, SunNode) ? OrbForm.Radiant : OrbForm.Sky;

		/// <summary>How many stars a fifth attack sends.</summary>
		public static int StarsOf(Player player) => !Has(player, StarNode) ? 0 : 1 + (Has(player, WishNode) ? 1 : 0) + (Has(player, ElementNode) ? 1 : 0) + (Has(player, MarkNode) ? 1 : 0);

		/// <summary>What each star of a volley does.</summary>
		public static float StarPercentOf(Player player) => StarsOf(player) is >= 3 and int stars ? VolleyPercent / stars : StarPercent;

		public static int Share(int damage, float percent) => Math.Max(1, (int)MathF.Round(damage * percent / 100f));

		/// <summary>Whom a star may go for: whoever can be fought, and the Target Dummy, or nobody could try them out at home.</summary>
		public static bool Foe(NPC npc) => npc.active && (npc.CanBeChasedBy() || npc.type == NPCID.TargetDummy);

		// --- a gift ---

		/// <summary>The owner's client: an attack with <paramref name="item"/> was a fifth one. Its stars go, if there is anybody for them.</summary>
		public static void Gift(Player player, Item item, OrbullomPlayer orb) {
			int stars = player.whoAmI == Main.myPlayer ? StarsOf(player) : 0;
			if (stars == 0) {
				return;
			}
			int type = ModContent.ProjectileType<OrbStar>();
			Span<int> goals = stackalloc int[MostGoals];
			int found = Goals(player, goals, out int aimed), damage = player.GetWeaponDamage(item);
			if (found == 0 || player.ownedProjectileCounts[type] > MostAlive) {
				return;
			}
			IEntitySource source = player.GetSource_ItemUse(item);
			if (orb.Suns > 0) {
				if (OrbSun.Send(player, source, orb.Globe, aimed >= 0 ? aimed : goals[0], Share(damage, SunPercent * (100 + FifthOf(player)) / 100f))) {
					orb.Suns--;
				}
				return;
			}
			int each = Share(damage, StarPercentOf(player));
			Span<OrbElement> elements = stackalloc OrbElement[MostStars];
			elements.Clear();
			if (Has(player, ElementNode)) {
				OrbElements.Draw(elements[..stars]);
			}
			for (int k = 0; k < stars; k++) {
				float way = -MathHelper.PiOver2 + (k - (stars - 1) * 0.5f) * 0.72f + Main.rand.NextFloat(-0.16f, 0.16f);
				SafeSpawn.TryNewProjectile(source, orb.Globe, way.ToRotationVector2() * 9f, type, each, 1f, out _, player.whoAmI, goals[k % found], k * 3, (int)elements[k]);
			}
		}

		/// <summary>How many percent more a fifth attack does.</summary>
		public static int FifthOf(Player player) => Has(player, MarkNode) ? FifthPercent : 0;

		/// <summary>Whom <paramref name="player"/>'s stars go for, each body once, up to five: the nearest to the cursor first, but last of all the one they are shooting at (<paramref name="aimed"/>: the nearest, if it is near
		/// at all): "it should target a diferent enemy if possible".</summary>
		private static int Goals(Player player, Span<int> goals, out int aimed) {
			Span<float> far = stackalloc float[MostGoals];
			int found = 0;
			aimed = -1;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!Foe(npc) || Vector2.DistanceSquared(npc.Center, player.Center) > SightTiles * 16f * SightTiles * 16f || !Collision.CanHitLine(player.Center, 1, 1, npc.position, npc.width, npc.height)) {
					continue;
				}
				float off = Vector2.DistanceSquared(Vector2.Clamp(Main.MouseWorld, npc.TopLeft, npc.BottomRight), Main.MouseWorld) + 0.01f * Vector2.DistanceSquared(npc.Center, Main.MouseWorld);
				int root = JadeCurseNPC.Root(npc).whoAmI, place = found, same = -1;
				for (int k = 0; k < found; k++) {
					if (JadeCurseNPC.Root(Main.npc[goals[k]]).whoAmI == root) {
						same = k;
					}
				}
				if (same >= 0) {                                               // another part of the same body: the nearer one
					if (off >= far[same]) {
						continue;
					}
					for (int k = same; k < found - 1; k++) {
						(goals[k], far[k]) = (goals[k + 1], far[k + 1]);
					}
					place = --found;
				}
				else if (found == MostGoals && off >= far[MostGoals - 1]) {
					continue;
				}
				while (place > 0 && far[place - 1] > off) {
					place--;
				}
				for (int k = Math.Min(found, MostGoals - 1); k > place; k--) {
					(goals[k], far[k]) = (goals[k - 1], far[k - 1]);
				}
				(goals[place], far[place]) = (npc.whoAmI, off);
				found = Math.Min(MostGoals, found + 1);
			}
			if (found > 0 && far[0] < AimTiles * 16f * AimTiles * 16f) {
				aimed = goals[0];
				for (int k = 0; k < found - 1; k++) {
					goals[k] = goals[k + 1];
				}
				goals[found - 1] = aimed;
			}
			return found;
		}

		// --- what is seen and said of it ---

		public static int DustOf(OrbForm form) => form switch { OrbForm.Hollow => DustID.PurpleTorch, OrbForm.Radiant => DustID.GoldFlame, _ => DustID.GemEmerald };

		public static Vector3 LightOf(OrbForm form) => form switch { OrbForm.Hollow => new Vector3(0.62f, 0.24f, 0.86f), OrbForm.Radiant => new Vector3(0.96f, 0.66f, 0.26f), _ => new Vector3(0.24f, 0.90f, 0.66f) };

		/// <summary>Its light on the air (added), near and further out.</summary>
		public static Color GlowOf(OrbForm form) => form switch { OrbForm.Hollow => new Color(150, 60, 210, 0), OrbForm.Radiant => new Color(230, 130, 30, 0), _ => new Color(30, 170, 120, 0) };
		public static Color HemOf(OrbForm form) => form switch { OrbForm.Hollow => new Color(60, 30, 130, 0), OrbForm.Radiant => new Color(200, 50, 10, 0), _ => new Color(90, 40, 170, 0) };
		public static Color PaleOf(OrbForm form) => form switch { OrbForm.Hollow => new Color(236, 150, 244, 0), OrbForm.Radiant => new Color(255, 220, 130, 0), _ => new Color(130, 240, 200, 0) };

		private static readonly Color Mint = new(118, 220, 162), Violet = new(206, 164, 236), Rose = new(240, 150, 220);

		private static string Line(string name, params object[] with) => Language.GetTextValue("Mods.Cogpunk.Items.Orbullom.Lines." + name, with);

		/// <summary>The tooltip's lines for what the reader has researched, after the item's own.</summary>
		internal static void Tell(List<TooltipLine> tooltips, Mod mod, Player reader) {
			int last = tooltips.FindLastIndex(static line => line.Mod == "Terraria" && line.Name.StartsWith("Tooltip", StringComparison.Ordinal)), at = last >= 0 ? last + 1 : tooltips.Count;
			void Add(int node, Color color, params object[] with) {
				if (Has(reader, node)) {
					tooltips.Insert(at++, new TooltipLine(mod, Chain[node], Line(Chain[node], with)) { OverrideColor = color });
				}
			}
			int stars = StarsOf(reader);
			string each = StarPercentOf(reader).ToString("0.#", Language.ActiveCulture.CultureInfo);
			if (stars > 0) {
				string text = stars == 1 ? Line(Chain[StarNode], each) : Line("Stars", stars, each) + (Has(reader, WishNode) ? Line("Piercing") : "");
				tooltips.Insert(at++, new TooltipLine(mod, Chain[StarNode], text) { OverrideColor = Mint });
			}
			Add(WishNode, Mint, WishChance, WishTicks / 60);
			Add(ElementNode, Mint);
			Add(MarkNode, Mint, FifthPercent, MarkPercent);
			string key = OrbullomSkill.BoundKey() ?? Line("NoKey");
			Add(HoleNode, Violet, key, (HoleTicks / 60f).ToString("0.#", Language.ActiveCulture.CultureInfo), HolePercent, HoleMorePercent);
			Add(SunNode, ElementTooltip.Holy, key, SunVolleys, SunPercent, SunTiles, SunElements);
			Add(RevealNode, Rose, RevealTicks / 60, RevealMore / 60, RevealMost / 60);
			if (Has(reader, RevealNode) && Has(reader, SunNode)) {
				tooltips[at - 1].Text += Line("AndSun");
			}
		}
	}

	/// <summary>The chain's sheets (clients): art/artifacts/orbullom/make_orbullom_sky_art.py.</summary>
	internal sealed class OrbullomArt : ModSystem
	{
		private const string Folder = "Cogpunk/Content/Artifacts/Orbullom/";
		private static Asset<Texture2D> hollow, radiant, motes, burst, implosion, halo;

		public override void Load() {
			hollow = DepthLayers.RequestOptional(Folder + "OrbullomHollow");
			radiant = DepthLayers.RequestOptional(Folder + "OrbullomRadiant");
			motes = DepthLayers.RequestOptional(Folder + "OrbullomMotes");
			burst = DepthLayers.RequestOptional(Folder + "OrbSun_Burst");
			implosion = DepthLayers.RequestOptional(Folder + "OrbHole_Implosion");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			hollow = radiant = motes = burst = implosion = halo = null;
			OrbullomChain.Unload();
		}

		private static Texture2D Of(Asset<Texture2D> sheet) => sheet?.IsLoaded == true ? sheet.Value : null;

		/// <summary>The globe in its ring, <see cref="Orbullom.Frames"/> pictures under each other; null for the sky as it fell: the item's own.</summary>
		public static Texture2D Globe(OrbForm form) => form switch { OrbForm.Hollow => Of(hollow), OrbForm.Radiant => Of(radiant), _ => null };
		public static Texture2D Motes => Of(motes);
		public static Texture2D Burst => Of(burst);
		public static Texture2D Implosion => Of(implosion);
		public static Texture2D Halo => Of(halo);

		/// <summary>A soft light, <paramref name="size"/> px across, at <paramref name="at"/> on the screen.</summary>
		public static void Glow(Vector2 at, Color colour, float size) {
			if (Halo is Texture2D sheet) {
				Main.EntitySpriteDraw(sheet, at, null, colour, 0f, sheet.Size() * 0.5f, size / sheet.Width, SpriteEffects.None);
			}
		}
	}
}
