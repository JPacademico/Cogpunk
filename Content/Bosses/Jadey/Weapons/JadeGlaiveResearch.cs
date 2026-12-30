using System;
using Cogpunk.Content.Gems;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameInput;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// What the Jade Cursed Glaives have become (0.36.0, user, 2026-12-10: "1a - jade demon glaive ... tranforms the weapon
	/// permanently into the jade demon glaive", "1b - fellflame glaive ... transform the weapon permanently into the fellflame
	/// glaive"; a fork, "the player can only choose one and the other gets locked forever"). The research is the wielder's, so
	/// the form is too: every side reads it from the owner's synced research bits (<see cref="JadeGlaiveResearch.FormOf"/>).
	/// </summary>
	public enum GlaiveForm : byte
	{
		Jade,
		Demon,
		Fellflame,
	}

	/// <summary>
	/// The Jade Cursed Glaives' research chain (Artifacts tab, <see cref="ResearchNodes"/>), on the glaives only: their own
	/// projectiles read the owner's research where vanilla works out the hit, the owner's client.
	/// <para>0.36.0 (user, 2026-12-10): "the initial base damage of the weapon should be 36 and it should increase in 4 points
	/// every unlocked node" (<see cref="NodeDamage"/>, <see cref="UnlockedNodes"/>: the chain's research nodes, not the
	/// artifact's record; Fell Energy's flat +25 is folded into it). The transformations: the Jade Demon Glaive shares damage
	/// between jade-cursed enemies, heals on hit and throws through terrain; the Fellflame Glaive lays Cursed Inferno, infuses
	/// longer and fires a jade beam instead of the throw; the Curse of the Fell Omen burns its wielder while infused and heals
	/// back a share of the damage dealt when the infusion ends.</para>
	/// </summary>
	internal static class JadeGlaiveResearch
	{
		public const int InfusionTicks = 5 * 60;
		public const float InfusionMultiplier = 1.10f;
		public const int NodeDamage = 4;                                 // "it should increase in 4 points every unlocked node"
		public const int HardmodeNodeDamage = 10;                        // 0.36.1: "hardmode nodes should increase damage by 10 instead of 4"
		public const int TransformationDamage = 20;                      // 0.36.1: "and the transformation should increase in 20"
		// 0.92.0 (user: "buff jade coin and cursed glaives final nodes so they stay at least 30% better than their anchors at that stage of progression (lunar fragments)"): 10 before, and the omen
		public const int OmenNodeDamage = 50;
		public const float OmenShare = 1.5f;                             // of all the glaives deal to an enemy, once more
		public const int OmenDelay = 12;                                 // ticks from the first hit of it to when it comes true
		public const int FellflameInfusionBonusTicks = 150;              // "making the infusion effect last more (+2.5 seconds)"
		public const int DemonHeal = 5;                                  // "it should also heal 5 on hit"
		public const float DemonShare = 0.5f;                            // "they take 50% of the damage that the hit did"
		// "in a 1x screen area": a 1920 x 1080 view (vanilla's at 100% zoom) centred on the enemy struck
		public const float ScreenHalfWidth = 960f, ScreenHalfHeight = 540f;
		public const int MaxShared = 24;                                 // enemies a hit's share reaches at most (D0: a fixed cap)
		public const float OmenHeal = 0.05f;                             // "heals by 5% of all damage done while it was infused"

		private static readonly string[] chain = {
			ResearchNodes.ThrowProficiency, ResearchNodes.JadeTreatment, ResearchNodes.Lapidate, ResearchNodes.FellEnergy,
			ResearchNodes.FellLink, ResearchNodes.JadeDemonGlaive, ResearchNodes.FellflameGlaive, ResearchNodes.CurseOfTheFellOmen,
		};

		private static ResearchNode[] nodes;                             // the chain's nodes, found once (no lookup per hit or frame)

		private static ResearchNode Node(int k) {
			if (nodes == null) {
				ResearchNode[] found = new ResearchNode[chain.Length];
				for (int i = 0; i < chain.Length; i++) {
					found[i] = ResearchNodes.Get(chain[i]);
				}
				if (Array.IndexOf(found, null) >= 0) {
					return ResearchNodes.Get(chain[k]);                  // not registered yet: don't keep a partial table
				}
				nodes = found;
			}
			return nodes[k];
		}

		internal static void Unload() => nodes = null;

		internal static bool Has(Player p, int k) => p.GetModPlayer<ResearchPlayer>().Has(Node(k));

		internal const int ThrowProficiencyNode = 0, FellEnergyNode = 3, FellLinkNode = 4, DemonNode = 5, FellflameNode = 6, OmenNode = 7;

		internal static GlaiveForm FormOf(Player owner) {
			if (owner == null) {
				return GlaiveForm.Jade;
			}
			ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
			return research.Has(Node(DemonNode)) ? GlaiveForm.Demon : research.Has(Node(FellflameNode)) ? GlaiveForm.Fellflame : GlaiveForm.Jade;
		}

		/// <summary>Each chain node's base damage (0.36.1): the pre-Hardmode ones (Ninja armor, a Life Crystal, Bones) +4, the
		/// Hardmode ones (Souls of Night and Might) +10, the transformations (Ectoplasm) +20, the last (Solar Fragments) +50 since 0.92.0.</summary>
		private static readonly int[] nodeDamage = { NodeDamage, NodeDamage, NodeDamage, HardmodeNodeDamage, HardmodeNodeDamage,
			TransformationDamage, TransformationDamage, OmenNodeDamage };

		/// <summary>The base damage the chain's unlocked research nodes add (0 to 102: the fork's two count once).</summary>
		internal static int NodeBonusDamage(Player owner) {
			ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
			int bonus = 0;
			for (int k = 0; k < chain.Length; k++) {
				if (research.Has(Node(k))) {
					bonus += nodeDamage[k];
				}
			}
			return bonus;
		}

		internal static bool IsInfused(Player owner) => owner.HasBuff(ModContent.BuffType<JadeGlaiveInfusion>());

		internal static bool HasFellEnergy(Player owner) => IsInfused(owner) && Has(owner, FellEnergyNode);

		internal static int InfusionLength(Player owner) =>
			InfusionTicks + (FormOf(owner) == GlaiveForm.Fellflame ? FellflameInfusionBonusTicks : 0);

		internal static void Infuse(Player owner) => owner.AddBuff(ModContent.BuffType<JadeGlaiveInfusion>(), InfusionLength(owner));

		internal static int ScaleDamage(int damage, float factor) => Math.Max(1, (int)MathF.Round(damage * factor));

		public static void Modify(Player owner, NPC target, bool thrown, ref NPC.HitModifiers modifiers) {
			ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
			if (research.Has(ResearchNodes.Lapidate) && JadeCurseNPC.Petrified(target)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.LapidateBonus;
			}
			if (thrown && research.Has(Node(ThrowProficiencyNode))) {
				modifiers.SourceDamage *= 1f + ResearchNodes.ThrowProficiencyBonus;
			}
			if (IsInfused(owner)) {
				modifiers.SourceDamage *= InfusionMultiplier;
			}
		}

		/// <summary>
		/// Every glaive hit (a slash, the throw, a Fell crescent, the fan, the beam), on the owner's client, with the enemy's
		/// state from before the hit laid its own curse: Terapeutic Stones and Lapidate (petrified), then the form's own effect:
		/// the Fellflame Glaive's Cursed Inferno, the Jade Demon Glaive's heal and share. The fixed heals count as often as the hit
		/// does (<paramref name="shot"/>'s <see cref="Core.Combat.HitEffects"/>: Star Platinum's doubled hit, 0.44.0).
		/// </summary>
		public static void OnHit(Player owner, NPC target, NPC.HitInfo hit, int damageDone, bool wasPetrified, bool wasCursed,
			Projectile shot = null) {
			if (owner == null || owner.whoAmI != Main.myPlayer || owner.dead) {
				return;
			}
			AfterHit(owner, target, wasPetrified, shot);
			owner.GetModPlayer<FellOmenPlayer>().Foretell(target, damageDone, hit.HitDirection);
			switch (FormOf(owner)) {
				case GlaiveForm.Fellflame:
					// "making it aply cursed flames debuff": vanilla's Flask of Cursed Flames numbers (decompiled
					// Player.StatusToNPC, meleeEnchant 2: 3 to 6 seconds); from a client NPC.AddBuff sends it to the server
					if (target.active && !target.friendly) {
						target.AddBuff(BuffID.CursedInferno, 60 * Main.rand.Next(3, 7));
					}
					break;
				case GlaiveForm.Demon:
					DemonHealOnHit(owner, target, damageDone, shot);
					if (wasCursed) {
						Share(owner, target, damageDone);
					}
					break;
			}
		}

		/// <summary>The petrification state is captured before the attack applies its own curse.</summary>
		private static void AfterHit(Player owner, NPC target, bool wasPetrified, Projectile shot) {
			if (!wasPetrified) {
				return;
			}
			bool killed = target.life <= 0 || !target.active;
			ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
			if (research.Has(ResearchNodes.JadeTreatment)) {
				owner.Heal(Core.Combat.HitEffects.Times(shot, target, killed ? ResearchNodes.JadeTreatmentKillHeal : ResearchNodes.JadeTreatmentHeal));
			}
			if (killed && research.Has(ResearchNodes.Lapidate)) {
				Infuse(owner);
			}
		}

		/// <summary>The Jade Demon Glaive's 5 a hit, through vanilla's life steal (the Vampire Knives' rules, decompiled
		/// <c>Projectile.Damage</c>/<c>vampireHeal</c>: real damage, an enemy over 5 life, no Moon Leech, and the player's life steal
		/// budget, which refills 30 a second in Expert), so a crowd can't heal past what vanilla allows. A fixed amount a hit: a
		/// hit that counts twice (Star Platinum) steals it twice (0.44.0, user: "life steall should count as on hit but only if it
		/// isnt based on the damage done").</summary>
		private static void DemonHealOnHit(Player owner, NPC target, int damageDone, Projectile shot) {
			if (damageDone <= 0 || target.lifeMax <= 5 || target.friendly || owner.moonLeech || owner.lifeSteal <= 0f
				|| owner.statLife >= owner.statLifeMax2) {
				return;
			}
			int heal = Core.Combat.HitEffects.Times(shot, target, DemonHeal);
			owner.lifeSteal -= heal;
			owner.Heal(heal);
		}

		/// <summary>
		/// The Jade Demon Glaive (user: "all jade cursed enemies in a 1x screen area share damage recieved from the weapon (so if
		/// the player hits a cursed enemy and theres another cursed enemies arround, they take 50% of the damage that the hit did
		/// to the cursed enemy)"): every other cursed enemy within a screen of the one struck takes half the damage dealt, as a
		/// strike of its own (vanilla's <c>SimpleStrikeNPC</c> path: <c>StrikeNPC</c> plus <c>NetMessage.SendStrikeNPC</c>,
		/// decompiled, with the damage given whole: defense was already paid by the hit). A body in parts counts once (its root).
		/// The strikes run no projectile or player hit hooks, so nothing they do shares again (D0: no chain), and at most
		/// <see cref="MaxShared"/> enemies a hit.
		/// </summary>
		private static void Share(Player owner, NPC struck, int damageDone) {
			int share = (int)(damageDone * DemonShare);
			if (share < 1) {
				return;
			}
			NPC root = JadeCurseNPC.Root(struck);
			Vector2 at = struck.Center;
			FellOmenPlayer omen = owner.GetModPlayer<FellOmenPlayer>();
			int count = 0;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (count >= MaxShared) {
					break;
				}
				if (npc.whoAmI == root.whoAmI || npc.realLife == root.whoAmI || (npc.realLife >= 0 && npc.realLife != npc.whoAmI)
					|| npc.friendly || npc.townNPC || npc.dontTakeDamage || npc.immortal || npc.lifeMax <= 5 || NPCID.Sets.CountsAsCritter[npc.type]
					|| Math.Abs(npc.Center.X - at.X) > ScreenHalfWidth || Math.Abs(npc.Center.Y - at.Y) > ScreenHalfHeight
					|| !JadeCurseNPC.Cursed(npc)) {
					continue;
				}
				NPC.HitInfo strike = new() {
					Damage = share,
					SourceDamage = share,
					HitDirection = npc.Center.X < at.X ? -1 : 1,
					Knockback = 0f,
					Crit = false,
					DamageType = DamageClass.Melee,
				};
				int dealt = npc.StrikeNPC(strike);
				if (Main.netMode != NetmodeID.SinglePlayer) {
					NetMessage.SendStrikeNPC(npc, in strike);
				}
				omen.Note(dealt);
				count++;
				if (!Main.dedServ && CogpunkClientConfig.RollEffect()) {
					ShareLink(at, npc.Center);
				}
			}
		}

		/// <summary>The share's look: a few jade motes along the line to each enemy it reached, and a burst on it.</summary>
		private static void ShareLink(Vector2 from, Vector2 to) {
			for (int k = 1; k <= 4; k++) {
				Vector2 p = Vector2.Lerp(from, to, k / 5f);
				if (SafeSpawn.TryNewDust(p - new Vector2(2f), 4, 4, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = (to - from).SafeNormalize(Vector2.Zero) * 1.5f;
					d.scale = 0.8f;
				}
			}
			for (int k = 0; k < 4; k++) {
				if (SafeSpawn.TryNewDust(to - new Vector2(6f), 12, 12, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(2f, 2f);
					d.scale = 1.1f;
				}
			}
		}
	}

	/// <summary>The research hooks' unloading (the chain's node table is static).</summary>
	public sealed class JadeGlaiveResearchSystem : ModSystem
	{
		public override void Unload() => JadeGlaiveResearch.Unload();
	}

	public sealed class FellLinkSystem : ModSystem
	{
		internal static ModKeybind Key { get; private set; }

		public override void Load() => Key = KeybindLoader.RegisterKeybind(Mod, "FellLink", "None");

		public override void Unload() => Key = null;
	}

	/// <summary>
	/// Fell Link: a key that teleports the owner to their thrown glaive and infuses the blades (0.35.0). Only a thrown glaive
	/// (0.36.1, user: "fell link should not activate on beam only on throw"): the Fellflame Glaive throws while not infused.
	/// </summary>
	public sealed class FellLinkPlayer : ModPlayer
	{
		public const int CooldownTicks = 8 * 60;
		public const int LandingSearchRadius = 3;
		private const int RodTeleportStyle = 1;

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (FellLinkSystem.Key?.JustPressed != true || Player.whoAmI != Main.myPlayer || Player.dead || Player.CCed
				|| Player.HasBuff(ModContent.BuffType<FellLinkCooldown>()) || !JadeGlaiveResearch.Has(Player, JadeGlaiveResearch.FellLinkNode)) {
				return;
			}
			int throwType = ModContent.ProjectileType<JadeGlaiveThrown>();
			foreach (Projectile glaive in Main.ActiveProjectiles) {
				if (glaive.owner == Player.whoAmI && glaive.type == throwType) {
					TryLink(glaive.Center);
					return;
				}
			}
		}

		/// <summary>The returning glaive can cross blocks, so look for the nearest place that fits the player.</summary>
		private void TryLink(Vector2 at) {
			Vector2 wantBottom = at + new Vector2(0f, Player.height / 2f);
			if (!SpawnSpots.TryFindClear(wantBottom, Player.width, Player.height, LandingSearchRadius, out Vector2 bottom)) {
				return;
			}
			Vector2 destination = bottom - new Vector2(Player.width / 2f, Player.height);
			Player.Teleport(destination, RodTeleportStyle);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				NetMessage.SendData(MessageID.TeleportEntity, number: 0, number2: Player.whoAmI,
					number3: destination.X, number4: destination.Y, number5: RodTeleportStyle);
			}
			JadeGlaiveResearch.Infuse(Player);
			Player.AddBuff(ModContent.BuffType<FellLinkCooldown>(), CooldownTicks);
		}
	}

	/// <summary>
	/// The Curse of the Fell Omen (0.36.0, user, 2026-12-10: "while the weapon is infused the player gets the cursed flame
	/// damaging debuff (bypass debuff resistance) but when the infusion ends the player heals by 5% of all damage done while it
	/// was infused").
	/// <para>The burn: vanilla's Cursed Inferno flag (<c>onFire2</c>: -24 life regeneration, 12 life a second, its flames drawn;
	/// decompiled <c>Player.UpdateLifeRegen</c>) set every tick of the infusion after the buffs update (vanilla clears it in
	/// <c>ResetEffects</c> and sets it from the buff in <c>UpdateBuffs</c>, both earlier in <c>Player.Update</c>), so an immunity
	/// to the buff changes nothing; the buff itself is kept on the owner for its icon (topped up, never re-added, so its sync
	/// packet goes once). Every side sets the flag: the others only draw the flames, the life is the owner's.</para>
	/// <para>The heal: the owner's client adds up the damage the player deals while infused (every hit, <c>OnHitNPC</c>, plus
	/// the Jade Demon Glaive's shared strikes) and heals 5% of it when the infusion ends (<c>Player.Heal</c> syncs).</para>
	/// <para><b>The omen</b> (0.92.0, the last node's buff): everything the glaives deal to an enemy, infused or not, is foretold and comes true <see cref="JadeGlaiveResearch.OmenDelay"/> ticks after
	/// the first hit of it, <see cref="JadeGlaiveResearch.OmenShare"/> times over, in one cut of fell fire (<see cref="FellOmenCut"/>): a strike of its own (<see cref="ExtraStrike"/>), so it foretells
	/// nothing itself. However many hits land in between, an enemy takes one cut. The heal doesn't count it: 5% of that as well would be a full heal every infusion.</para>
	/// </summary>
	public sealed class FellOmenPlayer : ModPlayer
	{
		private long dealt;
		private bool wasInfused;

		// the owner's client: what is still to come true, a slot an enemy
		private readonly int[] foretold = new int[Main.maxNPCs];
		private readonly int[] whom = new int[Main.maxNPCs];              // its type: whoever takes the slot of a dead one owes nothing
		private readonly sbyte[] from = new sbyte[Main.maxNPCs];
		private readonly byte[] left = new byte[Main.maxNPCs];
		private int waiting;

		/// <summary>The owner's client: a hit of the glaives has taken <paramref name="damageDone"/> from <paramref name="target"/>.</summary>
		internal void Foretell(NPC target, int damageDone, int direction) {
			int k = target.whoAmI;
			if (damageDone <= 0 || (uint)k >= Main.maxNPCs || !target.active || target.life <= 0 || !JadeGlaiveResearch.Has(Player, JadeGlaiveResearch.OmenNode)) {
				return;
			}
			if (left[k] == 0 || whom[k] != target.type) {
				waiting += left[k] == 0 ? 1 : 0;
				left[k] = JadeGlaiveResearch.OmenDelay;
				whom[k] = target.type;
				foretold[k] = 0;
			}
			foretold[k] = (int)Math.Min(int.MaxValue / 2, foretold[k] + (long)MathF.Round(damageDone * JadeGlaiveResearch.OmenShare));
			from[k] = (sbyte)Math.Sign(direction);
		}

		public override void PostUpdate() {
			if (waiting <= 0 || Player.whoAmI != Main.myPlayer) {
				return;
			}
			waiting = 0;
			for (int k = 0; k < Main.maxNPCs; k++) {
				if (left[k] == 0) {
					continue;
				}
				if (--left[k] > 0) {
					waiting++;
					continue;
				}
				NPC npc = Main.npc[k];
				if (npc.active && npc.type == whom[k] && npc.life > 0 && !npc.friendly && !npc.dontTakeDamage) {
					Vector2 at = npc.Center;
					ExtraStrike.Deal(npc, foretold[k], from[k], DamageClass.Melee);
					SafeSpawn.TryNewProjectile(Player.GetSource_Misc("Cogpunk:FellOmen"), at, Vector2.Zero, ModContent.ProjectileType<FellOmenCut>(), 0, 0f, out _, Player.whoAmI, k, Main.rand.Next(4));
				}
			}
		}

		private bool Active => JadeGlaiveResearch.IsInfused(Player) && JadeGlaiveResearch.Has(Player, JadeGlaiveResearch.OmenNode);

		/// <summary>Owner: damage dealt outside the hit hooks (the Jade Demon Glaive's shared strikes).</summary>
		internal void Note(int damage) {
			if (damage > 0 && Player.whoAmI == Main.myPlayer && Active) {
				dealt += damage;
			}
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) => Note(damageDone);

		public override void PostUpdateBuffs() {
			bool infused = JadeGlaiveResearch.IsInfused(Player);
			if (infused && JadeGlaiveResearch.Has(Player, JadeGlaiveResearch.OmenNode) && !Player.dead) {
				Player.onFire2 = true;                                // the burn, past any immunity ("bypass debuff resistance")
				if (Player.whoAmI == Main.myPlayer) {
					ShowBurn();
				}
			}
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (wasInfused && !infused) {
				int heal = (int)Math.Min(int.MaxValue, dealt * JadeGlaiveResearch.OmenHeal);
				if (heal > 0 && !Player.dead) {
					Player.Heal(heal);
				}
			}
			if (!infused) {
				dealt = 0;
			}
			wasInfused = infused;
		}

		/// <summary>Vanilla's Cursed Inferno icon on the buff bar while it burns: added once (an immune player simply has none) and
		/// kept at 2 ticks, so it stays put instead of being dropped and added again (a buff sync each time).</summary>
		private void ShowBurn() {
			int index = Player.FindBuffIndex(BuffID.CursedInferno);
			if (index < 0) {
				Player.AddBuff(BuffID.CursedInferno, 2);
				index = Player.FindBuffIndex(BuffID.CursedInferno);
				if (index >= 0) {
					Player.buffTime[index] = 2;                     // vanilla stretches it in Expert (LongerExpertDebuff): the burn ends with the infusion
				}
			}
			else if (Player.buffTime[index] < 2) {
				Player.buffTime[index] = 2;
			}
		}

		public override void UpdateDead() {
			dealt = 0;
			wasInfused = false;
			if (waiting > 0) {
				Array.Clear(left);
				waiting = 0;
			}
		}
	}

	public sealed class JadeGlaiveInfusion : CogpunkBuff
	{
		public override string Texture => $"Terraria/Images/Buff_{BuffID.WeaponImbueCursedFlames}";

		public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;
	}

	public sealed class FellLinkCooldown : CogpunkBuff
	{
		public override string Texture => "Cogpunk/Content/Research/Summons/JadeNovaCooldown";

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}
}
