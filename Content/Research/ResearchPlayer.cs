using System;
using System.Collections.Generic;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Junkyard;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Research.Items;
using Cogpunk.Content.Secrets.CulturalTreasure;
using Cogpunk.Content.Secrets.MetalCactus;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.Default;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// A character's research: their unspent knowledge points (<see cref="Knowledge"/>), the knowledge tasks they
	/// have done (each once: <see cref="KnowledgeTasks"/>), the nodes they have unlocked and the secret nodes they
	/// have seen, and what some nodes ask of them: which base ore tiers they have collected (<see
	/// cref="AllOreTiers"/>) and which edges of the world they have reached (<see cref="ReachedBothEdges"/>). Every
	/// character starts with an <see cref="AncientResearchBook"/>; a character made before this update gets one the
	/// first time it enters a world.
	/// <para>The owner's client watches for the individual tasks (biomes, chests, coins, angler quests, pickups,
	/// purchases) a few times a second; the server tells it about the world's (first boss kills, events: <see
	/// cref="ResearchWorld"/>) and about its kills of rare creatures (<see cref="ResearchGlobalNPC"/>).</para>
	/// </summary>
	public sealed class ResearchPlayer : ModPlayer
	{
		public const int CheckInterval = 30;
		private const string RetiredHeatManagement = "HeatManagement";
		/// <summary>0.19.0: the Jade Coin's recipe node, gone with the recipe (the coin is an artifact, made by Make a Wish); its
		/// knowledge point is given back as the character loads.</summary>
		private const string RetiredJadeMenagerie = "JadeMenagerie";
		private const string RenamedSteamDash = "SteamDash";              // the Jaeger's node, the parry since 0.71.0
		private const int MaxSaved = 512;                        // a cap on what a save can make us hold
		public const long PlatinumTarget = 10L * 1000000L;
		public const int AnglerTarget = 5;
		public const int TownTarget = 10;

		/// <summary>Unspent knowledge points.</summary>
		public int Knowledge;

		private HashSet<string> earned;
		private HashSet<string> unlocked;
		private HashSet<string> revealed;
		private HashSet<string> rewarded;                        // the items their nodes have given them (ResearchNode.RewardKey; saved)
		private bool toldNoRoom;                                 // this session: that their bags are too full for one
		private bool[] unlockedBits = Array.Empty<bool>();       // by node index (the sync mask), rebuilt from `unlocked`
		private byte oreTiers;                                   // bit k: base tier k collected
		private byte edges;                                      // bit 0: the ocean, bit 1: the Junkyard
		private byte found;
		private const byte FoundAlchemy = 1, FoundCooking = 2, FoundStone = 4, FoundRobe = 8, FoundCrate = 16;
		private const byte FoundRuinsStone = 32, FoundRainbowCap = 64;
		private byte found2;
		private const byte FoundPiggy = 1, FoundReforge = 2, FoundLizard = 4, FoundBench = 8, FoundSparkKill = 16, FoundCactus = 32, FoundSheriff = 64;
		private const byte FoundCogCultist = 128;
		private byte mechKills;
		private uint consumerismSeen;                            // 0.4.0: Consumerism items obtained by this character (saved by name)
		private uint reportedConsumerism;                        // this session: bits already reported to ResearchWorld
		private int incomeTicks;                                 // Passive Income: ticks towards the next copper coin (owner)
		private bool artifactFound;                              // a record of the Artifacts tab is filled (or its task earned)
		private MaskUpgrade pendingMaskUpgrade;
		/// <summary>
		/// Enemies this character has killed: kills vanilla counts for banners (<c>NPC.ExcludedFromDeathTally</c>
		/// false), not critters, dummies, statue spawns or friendly NPCs; the hit that took the enemy's last life.
		/// </summary>
		public int Kills;
		private const int MaxKills = 1_000_000_000;              // never overflows
		private bool reportedBench;                              // this session: the world was told
		private int quietTicks;                                  // a manual's own chat line covers the reveals it causes
		private bool announceReveal;                             // a reveal was kept since the last "Knowledge expanded!"
		private int missStacks;                                  // Trigger Finger: ranged shots missed since the last hit (owner)
		private bool restoreBook;
		private int lastChest = -1;
		private static readonly int[] noSlots = Array.Empty<int>();
		/// <summary>Guards the sets: vanilla saves the character on a thread-pool thread (decompiled
		/// <c>WorldGen.saveToonWhilePlaying</c>), so a save must never read a set while the game adds to it.</summary>
		private readonly object sync = new();
		private int saveIn = -1;                                // ticks until the progress is saved (-1: nothing to save)
		public const int SaveDelay = 60;                        // a change is saved a second later (several at once, one save)
		private const int MaxDistinctKinds = 50;                // a Distinct cost can't count more kinds than the 50 slots hold

		public bool AllOreTiers => (oreTiers & 0xF) == 0xF;

		/// <summary>
		/// Has had a crafting table (any Work Bench, <see cref="ResearchItems.IsWorkBench"/>) in the inventory or on
		/// the cursor: The Basics' step since 0.2.2; saved.
		/// </summary>
		public bool HasWorkBench => (found2 & FoundBench) != 0;
		public bool ReachedBothEdges => (edges & 3) == 3;
		public bool Earned(string key) => earned != null && key != null && earned.Contains(key);

		/// <summary>
		/// Has found an Alchemy Table: stood within its crafting range or held one; Fulfilling Concoction's reveal.
		/// </summary>
		public bool FoundAlchemyTable => (found & FoundAlchemy) != 0;

		/// <summary>
		/// Has found a Cooking Pot (or a Cauldron, its other style): within its use range or held; Seasoning's and
		/// Proper Meal's reveal.
		/// </summary>
		public bool FoundCookingPot => (found & FoundCooking) != 0;

		/// <summary>Has touched a Fundamental Stone (right-clicked one, sealed or not; saved).</summary>
		public bool TouchedStone => (found & FoundStone) != 0;
		public bool TouchedRuinsStone => (found & FoundRuinsStone) != 0 || Earned(KnowledgeTasks.StoneKey(Secrets.FundamentalStones.Ruins));
		public bool FoundRainbowMushroom => (found & FoundRainbowCap) != 0;

		/// <summary>
		/// The window's Mystery of the Past tab shows: this character touched one, or anyone in this world has, since
		/// "Who is he?" is revealed for the whole world (<see cref="ResearchWorld.StoneTouched"/>) and sits in that
		/// tab.
		/// </summary>
		public bool MysteryTab => TouchedStone || ResearchWorld.StoneTouched;

		/// <summary>
		/// Has fished up a crate (any of vanilla's or another mod's, <c>ItemID.Sets.IsFishingCrate</c>; saved): Crate
		/// Expectations' reveal.
		/// </summary>
		public bool FishedCrate => (found & FoundCrate) != 0;

		/// <summary>
		/// Has opened a piggy bank (or a Money Trough: the same bank, <c>Player.chest</c> -2): Passive Income's reveal;
		/// saved.
		/// </summary>
		public bool UsedPiggyBank => (found2 & FoundPiggy) != 0;

		/// <summary>Has reforged an item at the Goblin Tinkerer: You broke it!'s reveal; saved.</summary>
		public bool Reforged => (found2 & FoundReforge) != 0;
		public int ReforgeCount { get; private set; }

		/// <summary>
		/// Has killed a Crystal Lizard (the hit that took its last life was theirs): Twinkling's reveal; saved.
		/// </summary>
		public bool KilledCrystalLizard => (found2 & FoundLizard) != 0;

		/// <summary>Has killed an enemy with a spark projectile; saved.</summary>
		public bool KilledWithSpark => (found2 & FoundSparkKill) != 0;

		/// <summary>Has obtained a Cactus block; saved.</summary>
		public bool FoundCactusBlock => (found2 & FoundCactus) != 0;

		/// <summary>Has defeated a Sheriff enemy; reveals "A Man of Principles".</summary>
		public bool KilledSheriff => (found2 & FoundSheriff) != 0 || Earned(KnowledgeTasks.Boss(ModContent.NPCType<OldBrassTown.NPCs.Sheriff>()));
		public bool KilledCogCultist => (found2 & FoundCogCultist) != 0;

		/// <summary>Mechanical enemies defeated by this character; saved.</summary>
		public int MechKills => mechKills;

		/// <summary>Bitmask of <see cref="ResearchConsumerism.StockItems"/> obtained by this character.</summary>
		public uint ConsumerismSeen => consumerismSeen;

		/// <summary>The window's Artifacts tab shows: this character has found an artifact.</summary>
		public bool ArtifactsTab => artifactFound;

		/// <summary>
		/// Has had a gem robe (any of vanilla's seven or the Jade Robe) in the inventory or worn: RGBT's reveal; saved.
		/// </summary>
		public bool FoundGemRobe => (found & FoundRobe) != 0;

		/// <summary>The local player right-clicked a Fundamental Stone (<see cref="Secrets.FundamentalStoneTile"/>): saved on the
		/// character, and the world told (once a session) so "Who is he?" shows for everyone (<see cref="ResearchWorld.StoneTouched"/>).</summary>
		public void TouchStone(int style) {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			NoteDiscovery(style == Secrets.FundamentalStones.Ruins ? (byte)(FoundStone | FoundRuinsStone) : FoundStone);
			if (!ResearchWorld.StoneTouched) {
				ResearchWorld.ReportStoneTouched();
			}
		}

		internal void DiscoverRainbowMushroom() {
			if (Player.whoAmI == Main.myPlayer) {
				NoteDiscovery(FoundRainbowCap);
			}
		}

		private void NoteDiscovery(byte flags) {
			if ((found & flags) != flags) {
				found |= flags;
				MarkDirty();
			}
		}

		/// <summary>Manamaxxing (0.17.0): every item that restores mana (the mana potions) restores <see
		/// cref="ResearchNodes.ManamaxxingBonus"/> more. Vanilla asks this for a quick heal's choice and the real heal alike
		/// (decompiled <c>Player.GetHealMana</c>), so the potion the quick key picks counts it too.</summary>
		public override void GetHealMana(Item item, bool quickHeal, ref int healValue) {
			if (healValue > 0 && item.healMana > 0 && Has(ResearchNodes.Manamaxxing)) {
				healValue += ResearchNodes.ManamaxxingBonus;
			}
		}

		/// <summary>The fishing player's client, as a catch is made: a crate reveals Crate Expectations.</summary>
		public override void ModifyCaughtFish(Item fish) {
			if (Player.whoAmI != Main.myPlayer || fish == null || fish.IsAir || (found & FoundCrate) != 0) {
				return;
			}
			if (fish.type > ItemID.None && fish.type < ItemID.Sets.IsFishingCrate.Length && ItemID.Sets.IsFishingCrate[fish.type]) {
				found |= FoundCrate;
				MarkDirty();
			}
		}

		public override void Initialize() {
			SlowEvilSpread = true;
			earned = new HashSet<string>();
			unlocked = new HashSet<string>();
			revealed = new HashSet<string>();
			rewarded = new HashSet<string>();
			toldNoRoom = false;
			unlockedBits = Array.Empty<bool>();
			Knowledge = 0;
			oreTiers = 0;
			edges = 0;
			found = 0;
			found2 = 0;
			ReforgeCount = 0;
			mechKills = 0;
			consumerismSeen = 0u;
			reportedConsumerism = 0u;
			incomeTicks = 0;
			artifactFound = false;
			pendingMaskUpgrade = MaskUpgrade.None;
			Kills = 0;
			quietTicks = 0;
			restoreBook = false;
		}

		// nodes

		public bool Has(ResearchNode node) {
			if (node == null) {
				return false;
			}
			MaskUpgrade tier = MaskTier(node);
			if (tier != MaskUpgrade.None) {
				return AncientGhedalarGoldBar.FindCarried(Player, out _)?.HasUpgrade(tier) == true;
			}
			return node.Name == ResearchNodes.StopRightThere || (node.Index < unlockedBits.Length && unlockedBits[node.Index]);
		}

		private static MaskUpgrade MaskTier(ResearchNode node) => node.ArtifactItemType > 0 && !node.IsArtifactRecord
			? AncientGhedalarGoldBar.UpgradeFor(node.Name) : MaskUpgrade.None;

		internal bool SlowEvilSpread { get; private set; } = true;

		internal void ToggleEvilSpread() {
			if (Player.whoAmI == Main.myPlayer) {
				SlowEvilSpread = !SlowEvilSpread;
				SyncPlayer(-1, Main.myPlayer, false);
				MarkDirty();
			}
		}

		public bool Has(string name) => Has(ResearchNodes.Get(name));

		/// <summary>
		/// A node that isn't secret, a secret node the player has seen or unlocked, or one whose reveal holds now. Once
		/// seen a node is kept for good: the moment its reveal holds or it is unlocked it goes into the saved set (<see
		/// cref="Remember"/>), whatever later happens to the world or the step that revealed it (a stone deactivated,
		/// another world without the boss).
		/// </summary>
		public bool Visible(ResearchNode node) {
			if (node.Reveal == null) {
				return true;
			}
			lock (sync) {
				if (revealed.Contains(node.Name)) {
					return true;
				}
			}
			if (Has(node)) {
				Remember(node, announce: false);                   // unlocked is seen
				return true;
			}
			if (Player.whoAmI == Main.myPlayer && node.Reveal(Player)) {
				Remember(node, announce: true);
				return true;
			}
			return false;
		}

		/// <summary>The owner: keeps <paramref name="node"/> seen for good (saved), and queues "Knowledge expanded!" once.</summary>
		private void Remember(ResearchNode node, bool announce) {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			bool added;
			lock (sync) {
				added = revealed.Count < MaxSaved && revealed.Add(node.Name);
			}
			if (added) {
				MarkDirty();
				announceReveal |= announce;
			}
		}

		/// <summary>The owner: every reveal checked now (entering a world, opening the window), so nothing waits 30 ticks.</summary>
		public void CheckRevealsNow() {
			if (Player.whoAmI == Main.myPlayer) {
				CheckReveals();
			}
		}

		/// <summary>
		/// The owner's client, every <see cref="CheckInterval"/> ticks: secret nodes whose reveal now holds are kept
		/// for good, with "Knowledge expanded!" in chat unless a manual just said it (<see cref="QuietReveals"/>).
		/// </summary>
		private void CheckReveals() {
			var nodes = ResearchNodes.All;
			for (int k = 0; k < nodes.Count; k++) {
				ResearchNode node = nodes[k];
				if (node.Reveal == null) {
					continue;
				}
				bool known;
				lock (sync) {
					known = revealed.Contains(node.Name);
				}
				if (known) {
					continue;
				}
				if (Has(node)) {
					Remember(node, announce: false);
				}
				else if (node.Reveal(Player)) {
					Remember(node, announce: true);
				}
			}
			AnnounceReveals();
		}

		/// <summary>The owner: "Knowledge expanded!" for the reveals since the last line, unless a manual just said it.</summary>
		private void AnnounceReveals() {
			if (!announceReveal) {
				return;
			}
			announceReveal = false;
			if (quietTicks <= 0 && !Main.dedServ) {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Research.KnowledgeExpanded"), new Color(223, 185, 78));
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.3f, Volume = 0.5f }, Player.Center);
			}
		}

		/// <summary>A manual was read (it says "Knowledge expanded!" itself): the reveals it causes go without a second line.</summary>
		public void QuietReveals(int ticks = 120) {
			quietTicks = Math.Max(quietTicks, ticks);
		}

		private void RebuildBits() {
			int n = ResearchNodes.All.Count;
			bool[] bits = unlockedBits.Length == n ? unlockedBits : new bool[n];
			lock (sync) {
				for (int k = 0; k < n; k++) {
					bits[k] = unlocked.Contains(ResearchNodes.All[k].Name);
				}
			}
			unlockedBits = bits;
		}

		/// <summary>Why <paramref name="node"/> can't be unlocked now (<see cref="Blocker.None"/>: it can).</summary>
		public Blocker Check(ResearchNode node) {
			if (Has(node)) {
				return Blocker.Unlocked;
			}
			if (!Visible(node)) {
				return Blocker.Hidden;                              // a secret node can't be had before it is revealed
			}
			if (node.Record) {
				return Blocker.Record;                              // filled in by the game, never by a click
			}
			foreach (string req in node.Requires) {
				if (!Has(req)) {
					return Blocker.Requires;
				}
			}
			if (Knowledge < node.Cost) {
				return Blocker.Knowledge;
			}
			if (node.Condition != null && !node.Condition(Player)) {
				return Blocker.Condition;
			}
			foreach (ResearchItemCost cost in node.Items) {
				if (CountItems(cost) < cost.RequiredCount(this)) {
					return Blocker.Items;
				}
			}
			if (node.Coins > 0 && !Player.CanAfford(node.Coins)) {
				return Blocker.Coins;
			}
			return Blocker.None;
		}

		public enum Blocker { None, Unlocked, Hidden, Requires, Knowledge, Condition, Items, Coins, Record }

		/// <summary>How many items in the main inventory (slots 0-49) match <paramref name="cost"/>; for a
		/// <see cref="ResearchItemCost.Distinct"/> cost, how many different kinds (each kind once, whatever its stack).</summary>
		public int CountItems(ResearchItemCost cost) {
			int n = 0;
			for (int i = 0; i < 50 && i < Player.inventory.Length; i++) {
				Item it = Player.inventory[i];
				if (it == null || it.IsAir || !cost.Matches(it)) {
					continue;
				}
				if (!cost.Distinct) {
					n += it.stack;
				}
				else if (!SeenBefore(it.type, i)) {
					n++;
				}
			}
			return n;
		}

		/// <summary>A kind already counted in an earlier slot.</summary>
		private bool SeenBefore(int type, int slot) {
			for (int j = 0; j < slot; j++) {
				Item other = Player.inventory[j];
				if (other != null && !other.IsAir && other.type == type) {
					return true;
				}
			}
			return false;
		}

		/// <summary>The owner's client: unlocks <paramref name="node"/> if it can (spends the points, takes the items left to
		/// right, top to bottom: inventory slot order), tells the server, and returns whether it did.</summary>
		public bool TryUnlock(ResearchNode node) {
			if (Player.whoAmI != Main.myPlayer || Check(node) != Blocker.None) {
				return false;
			}
			MaskUpgrade tier = MaskTier(node);
			AncientGhedalarGoldBar bar = null;
			int barSlot = -1;
			if (tier != MaskUpgrade.None) {
				bar = AncientGhedalarGoldBar.FindCarried(Player, out barSlot);
				if (bar == null) {
					return false;
				}
			}
			if (node.Coins > 0 && !Player.BuyItem(node.Coins)) {
				return false;                                    // paid first, as a purchase: nothing else is taken if it fails
			}
			Span<int> taken = stackalloc int[MaxDistinctKinds];          // a Distinct cost's kinds so far
			foreach (ResearchItemCost cost in node.Items) {
				int left = cost.RequiredCount(this);
				int kinds = 0;
				for (int i = 0; i < 50 && i < Player.inventory.Length && left > 0; i++) {
					Item it = Player.inventory[i];
					if (it == null || it.IsAir || !cost.Matches(it)) {
						continue;
					}
					int take = Math.Min(left, it.stack);
					if (cost.Distinct) {
						if (taken[..kinds].Contains(it.type) || kinds >= taken.Length) {
							continue;                                    // one of each kind, the first ones met
						}
						taken[kinds++] = it.type;
						take = 1;
					}
					it.stack -= take;
					left -= take;
					if (it.stack <= 0) {
						it.TurnToAir();
					}
				}
			}
			lock (sync) {
				Knowledge -= node.Cost;
				if (bar == null) {
					unlocked.Add(node.Name);
				}
				if (revealed.Count < MaxSaved) {
					revealed.Add(node.Name);                     // unlocked is seen, for good
				}
			}
			if (bar != null) {
				bar.ApplyUpgrade(tier, Player, barSlot);
			}
			else {
				RebuildBits();
				SyncPlayer(-1, Main.myPlayer, false);
			}
			Recipe.FindRecipes();                                // a recipe it unlocks shows at once
			GiveRewards();
			MarkDirty();
			return true;
		}

		/// <summary>The owner's client, when a node is unlocked and every <see cref="CheckInterval"/> ticks: the items their nodes owe them (<see cref="ResearchNode.Reward"/>),
		/// each once, as soon as there is room in their bags; until then they are told once a session, and nothing is dropped on the ground.</summary>
		private void GiveRewards() {
			var nodes = ResearchNodes.All;
			for (int k = 0; k < nodes.Count; k++) {
				ResearchNode node = nodes[k];
				if (node.Reward <= ItemID.None || Player.dead || !Has(node)) {
					continue;
				}
				lock (sync) {
					if (rewarded.Contains(node.RewardKey)) {
						continue;
					}
				}
				Item item = new(node.Reward);
				if (!Player.ItemSpace(item).CanTakeItemToPersonalInventory) {
					if (!toldNoRoom) {
						toldNoRoom = true;
						Main.NewText(Language.GetTextValue("Mods.Cogpunk.Research.RewardWaits", item.Name), new Color(223, 185, 78));
					}
					continue;
				}
				if (!Core.Safety.SafeSpawn.TryGiveToLocalPlayer(Player, item, "Research")) {
					continue;
				}
				lock (sync) {
					rewarded.Add(node.RewardKey);
				}
				toldNoRoom = false;
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Research.RewardGiven", node.DisplayName.Value, item.Name), new Color(223, 185, 78));
				MarkDirty();
			}
		}

		public override void UpdateEquips() {
			ResearchReforge.ApplyEquipmentPrefixes(Player);
		}

		public override void PostUpdateEquips() {
			var nodes = ResearchNodes.All;
			for (int k = 0; k < nodes.Count && k < unlockedBits.Length; k++) {
				if (unlockedBits[k]) {
					nodes[k].Passive?.Invoke(Player);
				}
			}
		}

		public override void PostUpdateRunSpeeds() {
			if (Has(ResearchNodes.Superhot) && Player.GetModPlayer<SteamPlayer>().Overheated) {
				Player.maxRunSpeed *= ResearchNodes.SuperhotSpeedMultiplier;
				Player.accRunSpeed *= ResearchNodes.SuperhotSpeedMultiplier;
			}
		}

		internal bool HasMechanistSpecialization(MechanistWeapon weapon) => Has(weapon.IsMelee ? ResearchNodes.Frontliner : ResearchNodes.Backliner);

		public override void ModifyWeaponDamage(Item item, ref StatModifier damage) {
			if (item.ModItem is MechanistWeapon weapon && HasMechanistSpecialization(weapon)) {
				damage *= ResearchNodes.MechanistSpecializationDamageMultiplier;
			}
			if (Has(ResearchNodes.TheCogWays) && CogWaysProjectile.IsCogWeapon(item)) {
				damage *= CogWaysProjectile.DamageMultiplier;
			}
		}

		/// <summary>
		/// "Hit the Joints": every hit, any class, on a machine (<see cref="Core.Systems.CogpunkSets.Mechanical"/>).
		/// "Elite Slayer": every hit on an elite (its rank synced with the NPC, read from the root of linked parts), the
		/// same way. Both run where vanilla works out the player's hit, so the owner decides.
		/// </summary>
		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (Has(ResearchNodes.HitTheJoints) && Core.Systems.CogpunkSets.IsMechanical(target)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.HitTheJointsBonus;
			}
			if (Has(ResearchNodes.EliteSlayer) && Elites.EliteNPC.IsElite(target)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.EliteSlayerBonus;
			}
		}

		public override void ModifyHitNPCWithItem(Item item, NPC target, ref NPC.HitModifiers modifiers) {
			if (CriticalBonusAgainst(target) > 0) {
				ApplyUndeadCrit(item.DamageType.UseStandardCritCalcs ? Player.GetWeaponCrit(item) : 0, ref modifiers);
			}
		}

		/// <summary>"Just the Tip" and "Trigger Finger". Runs where the hit is decided: the projectile's owner.</summary>
		public override void ModifyHitNPCWithProj(Projectile proj, NPC target, ref NPC.HitModifiers modifiers) {
			if (CriticalBonusAgainst(target) > 0) {
				bool rollsCrit = Hypercritical.RollsProjectileCrit(Player, proj);
				ApplyUndeadCrit(rollsCrit ? proj.CritChance : 0, ref modifiers);
			}
			if (Has(ResearchNodes.JustTheTip) && (AtTheTip(proj, Player) || WhipTipHits(proj, target.Hitbox))) {
				modifiers.SourceDamage *= 1f + ResearchNodes.JustTheTipBonus;
			}
			if (missStacks > 0 && proj.DamageType.CountsAsClass(DamageClass.Ranged) && Has(ResearchNodes.TriggerFinger)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.TriggerFingerBonus * missStacks;
			}
		}

		internal int CriticalBonusAgainst(NPC target) => CogpunkSets.IsUndead(target) && Has(ResearchNodes.YouAreDeadLiterally)
			? ResearchNodes.UndeadCritBonus : 0;

		// The regular crit roll still runs. Converting this share of its misses adds five percentage points.
		internal static float UndeadCritRollChance(int baseCrit) => baseCrit >= 100 ? 0f
			: Math.Min(1f, ResearchNodes.UndeadCritBonus / (100f - Math.Max(0, baseCrit)));

		private static void ApplyUndeadCrit(int baseCrit, ref NPC.HitModifiers modifiers) {
			if (baseCrit < 100 && Main.rand.NextFloat() < UndeadCritRollChance(baseCrit)) {
				modifiers.SetCrit();
			}
		}

		public override void OnHitNPCWithProj(Projectile proj, NPC target, NPC.HitInfo hit, int damageDone) {
			if (damageDone > 0 && proj.DamageType.CountsAsClass(DamageClass.Ranged)) {
				missStacks = 0;                                  // "the next successful hit": the stacks are spent
			}
			GreenIsGoodKill(target);
			ResearchSparks.BurstOnKill(Player, target, proj, damageDone);
			CheckSparkKill(proj, target, damageDone);
			CountKill(target, damageDone);
		}

		public override void OnHitNPCWithItem(Item item, NPC target, NPC.HitInfo hit, int damageDone) {
			GreenIsGoodKill(target);
			ResearchSparks.BurstOnKill(Player, target, null, damageDone);
			CountKill(target, damageDone);
		}

		internal void DiscoverCogCultist() {
			if (KilledCogCultist) {
				return;
			}
			found2 |= FoundCogCultist;
			MarkDirty();
			CheckRevealsNow();
		}

		private void CheckSparkKill(Projectile proj, NPC target, int damageDone) {
			if (Player.whoAmI != Main.myPlayer || (found2 & FoundSparkKill) != 0 || proj == null || target == null
				|| damageDone <= 0 || !ResearchSparks.IsSpark(proj.type)) {
				return;
			}
			NPC root = target.realLife >= 0 && target.realLife < Main.maxNPCs && Main.npc[target.realLife].active ? Main.npc[target.realLife] : target;
			if (root.life > 0 || root.life + damageDone <= 0 || root.SpawnedFromStatue || !Core.Combat.CritKillSlowMotion.Counts(root)) {
				return;
			}
			found2 |= FoundSparkKill;
			MarkDirty();
			CheckRevealsNow();
		}

		/// <summary>The owner's client: the hit that took an enemy's last life (its life was above 0 before this hit's damage;
		/// a worm's shared life through its head) is one kill (see <see cref="Kills"/>); saved with the character.</summary>
		private void CountKill(NPC target, int damageDone) {
			if (Player.whoAmI != Main.myPlayer || target == null || damageDone <= 0 || Kills >= MaxKills) {
				return;
			}
			NPC root = target.realLife >= 0 && target.realLife < Main.maxNPCs && Main.npc[target.realLife].active ? Main.npc[target.realLife] : target;
			if (root.life > 0 || root.life + damageDone <= 0 || root.SpawnedFromStatue || !Core.Combat.CritKillSlowMotion.Counts(root)) {
				return;
			}
			Kills++;
			if (Kills % 25 == 0 || Kills == ResearchNodes.BadLuckKills) {
				MarkDirty();                                     // saved in batches, not every kill
			}
			if (mechKills < byte.MaxValue && Core.Systems.CogpunkSets.IsMechanical(root)) {
				mechKills++;
				MarkDirty();
				if (mechKills == ResearchNodes.CanOpenerKills) {
					CheckRevealsNow();
				}
			}
			if (root.type == ModContent.NPCType<Underground.NPCs.CrystalLizard>() && (found2 & FoundLizard) == 0) {
				found2 |= FoundLizard;
				MarkDirty();
			}
			if (root.type == ModContent.NPCType<OldBrassTown.NPCs.Sheriff>() && (found2 & FoundSheriff) == 0) {
				found2 |= FoundSheriff;
				MarkDirty();
				CheckRevealsNow();
			}
		}

		/// <summary>
		/// : vanilla runs a dead player's <c>Kill</c> on every client (decompiled <c>Player.KillMe</c>, then message
		/// 118 relayed by the server), so the killer's own client sees its PvP kill here and pays itself.
		/// </summary>
		public override void Kill(double damage, int hitDirection, bool pvp, Terraria.DataStructures.PlayerDeathReason damageSource) {
			if (!pvp || damageSource == null || Player.whoAmI == Main.myPlayer || damageSource.SourcePlayerIndex != Main.myPlayer
				|| Main.myPlayer < 0 || Main.myPlayer >= Main.maxPlayers) {
				return;
			}
			Main.LocalPlayer.GetModPlayer<ResearchPlayer>().Grant(KnowledgeTasks.PlayerKill);
		}

		/// <summary>
		/// "Green = Good": the hit that killed an enemy turned to jade (<see cref="Gems.JadeCurseNPC.Petrified"/>; its
		/// life gone on the hitting client) heals its player <see cref="ResearchNodes.GreenIsGoodHeal"/> (vanilla's
		/// <c>Player.Heal</c>: the number shows, message 35 tells the others). Not for statue spawns, critters or
		/// dummies.
		/// </summary>
		private void GreenIsGoodKill(NPC target) {
			if (Player.whoAmI != Main.myPlayer || target == null || target.life > 0 || target.SpawnedFromStatue || target.friendly
				|| target.lifeMax <= 5 || target.CountsAsACritter || target.immortal || !Has(ResearchNodes.GreenIsGood)
				|| !Gems.JadeCurseNPC.Petrified(target)) {
				return;
			}
			Player.Heal(ResearchNodes.GreenIsGoodHeal);
		}

		/// <summary>
		/// "Trigger Finger": a shot of the owner's ranged weapon died without hitting anything (<see
		/// cref="TriggerFingerShot"/>).
		/// </summary>
		public void ShotMissed() {
			if (Player.whoAmI == Main.myPlayer && Has(ResearchNodes.TriggerFinger)) {
				missStacks = Math.Min(ResearchNodes.TriggerFingerStacks, missStacks + 1);
			}
		}

		/// <summary>
		/// "Calcified" (0.31.0): a hit that hurts its player throws a <see cref="CalcifiedBone"/> up and out of them, a pickup that
		/// heals (its rules there); the owner's client (vanilla calls <c>OnHurt</c> on every client that sees the hurt), alive, at
		/// most <see cref="ResearchNodes.CalcifiedMaxBones"/> out at once. Damage over time never reaches <c>Hurt</c>.
		/// </summary>
		public override void OnHurt(Player.HurtInfo info) {
			if (Player.whoAmI != Main.myPlayer || Player.dead || Player.statLife <= 0 || info.Damage <= 0 || !Has(ResearchNodes.Calcified)) {
				return;
			}
			int bone = ModContent.ProjectileType<CalcifiedBone>();
			if (Player.ownedProjectileCounts[bone] >= ResearchNodes.CalcifiedMaxBones) {
				return;
			}
			Core.Safety.SafeSpawn.TryNewProjectile(Player.GetSource_OnHurt(null), Player.Center, CalcifiedBone.ThrowVelocity(), bone, 0, 0f, out _,
				Player.whoAmI);
		}

		/// <summary>
		/// "Slimed!": an enemy that touches the player is slimed (<see cref="ResearchSlimed"/>; synced by vanilla's NPC
		/// buff message).
		/// </summary>
		public override void OnHitByNPC(NPC npc, Player.HurtInfo hurtInfo) {
			if (Has(ResearchNodes.Slimed) && npc != null && npc.active && !npc.friendly) {
				npc.AddBuff(ModContent.BuffType<ResearchSlimed>(), ResearchNodes.SlimedTicks);
			}
		}

		/// <summary>
		/// A spear's thrust at full reach: its last <see cref="ResearchNodes.TipThrustFrames"/> frames out or its first
		/// <see cref="ResearchNodes.TipReturnFrames"/> back.
		/// <list type="bullet">
		/// <item>Vanilla's spears (<c>ProjAIStyleID.Spear</c>; decompiled 1.4.4 <c>Projectile.AI_019_Spears</c>: the reach is
		/// set from the owner's <c>itemAnimation</c> each tick, growing while it is at least <c>itemAnimationMax / 3</c>,
		/// largest exactly there, shrinking after). The jousting lances share that AI but don't thrust: left out.</item>
		/// </list>
		/// (Cogpunk's Screwdriver, the one spear of its own, was removed in 0.31.0.)
		/// Other mods' spears with their own AI can't be read and get nothing.
		/// </summary>
		public static bool AtTheTip(Projectile proj, Player owner) {
			if (proj == null || owner == null || proj.owner != owner.whoAmI) {
				return false;
			}
			if (proj.aiStyle == ProjAIStyleID.Spear) {
				if (proj.type == ProjectileID.JoustingLance || proj.type == ProjectileID.ShadowJoustingLance || proj.type == ProjectileID.HallowJoustingLance) {
					return false;
				}
				int turn = owner.itemAnimationMax / 3;
				int a = owner.itemAnimation;
				return a >= turn - ResearchNodes.TipReturnFrames && a < turn + ResearchNodes.TipThrustFrames;
			}
			return false;
		}

		private static bool WhipTipHits(Projectile proj, Rectangle target) {
			if ((uint)proj.type >= (uint)ProjectileID.Sets.IsAWhip.Length || !ProjectileID.Sets.IsAWhip[proj.type]) {
				return false;
			}
			// Terraria populates these points during hit detection. The final segment is between the last two points.
			List<Vector2> points = proj.WhipPointsForCollision;
			Rectangle hitbox = proj.Hitbox;
			for (int i = Math.Max(1, points.Count - 2); i < points.Count; i++) {
				Point center = points[i].ToPoint();
				hitbox.X = center.X - hitbox.Width / 2;
				hitbox.Y = center.Y - hitbox.Height / 2;
				if (hitbox.Intersects(target)) {
					return true;
				}
			}
			return false;
		}

		// knowledge

		/// <summary>The owner's client: <paramref name="points"/> for the task <paramref name="key"/> the first time it is done
		/// (each task once per character), with a line in chat, a chime and a "+1" over the head.</summary>
		public void Grant(string key, string reason, int points = 1) {
			if (Player.whoAmI != Main.myPlayer || earned == null || string.IsNullOrEmpty(key) || points <= 0) {
				return;
			}
			lock (sync) {
				if (earned.Count >= MaxSaved || !earned.Add(key)) {
					return;                                          // each task once per character: no farming
				}
				Knowledge += points;
			}
			MarkDirty();
			if (Main.dedServ) {
				return;
			}
			Main.NewText(Language.GetTextValue("Mods.Cogpunk.Research.Gained", points, reason), new Color(140, 201, 176));
			CombatText.NewText(Player.getRect(), new Color(140, 228, 88), Language.GetTextValue("Mods.Cogpunk.Research.GainedShort", points));
			SoundEngine.PlaySound(SoundID.ResearchComplete with { Volume = 0.6f }, Player.Center);
		}

		/// <summary>
		/// The owner's client: a task named by its static key (Mods.Cogpunk.Research.Tasks.&lt;key&gt; is the reason).
		/// A task already done returns before the reason is built.
		/// </summary>
		public void Grant(string key) {
			if (Earned(key)) {
				return;
			}
			Grant(key, Language.GetTextValue("Mods.Cogpunk.Research.Tasks." + key));
		}

		/// <summary>The owner: research changed; the character is saved <see cref="SaveDelay"/> ticks later (vanilla's own
		/// in-game character save, the one it runs every 5 minutes in multiplayer and on death), so a crash, a lost
		/// connection or a closed game can't take it away.</summary>
		public void MarkDirty() {
			if (Player.whoAmI == Main.myPlayer && !Main.dedServ && saveIn < 0) {
				saveIn = SaveDelay;
			}
		}

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer || Main.dedServ || Main.gameMenu) {
				return;
			}
			if (saveIn >= 0 && --saveIn < 0 && Main.ActivePlayerFileData != null && !Main.ActivePlayerFileData.ServerSideCharacter) {
				WorldGen.saveToonWhilePlaying();
			}
			CheckChest();
			if (Player.chest == -2 && (found2 & FoundPiggy) == 0) {
				found2 |= FoundPiggy;                                // the piggy bank (or a Money Trough) opened: Passive Income's "?"
				MarkDirty();
			}
			PassiveIncome();
			if (quietTicks > 0) {
				quietTicks--;
			}
			if ((Main.GameUpdateCount + (uint)Player.whoAmI) % CheckInterval != 0) {
				return;
			}
			MigrateMaskUpgrades();
			GiveRewards();
			if (restoreBook) {
				RestoreBook();
			}
			if ((found & (FoundAlchemy | FoundCooking)) != (FoundAlchemy | FoundCooking)) {
				FindStations();
			}
			ResearchNode secret = ResearchNodes.Get(ResearchNodes.ThatsPunk);
			if (!Has(secret) && MetalCactusSystem.Discovered) {
				DiscoverSecret(secret);
			}
			foreach (Secrets.Wanted.WantedQuest quest in Secrets.Wanted.WantedPosterSystem.Quests) {
				ResearchNode record = ResearchNodes.Get(quest.NodeName);
				if (record != null && !Has(record) && quest.Taken) {
					DiscoverSecret(record);                          // its poster was taken in this world (by anyone, before or since)
				}
			}
			ResearchNode wish = ResearchNodes.Get(ResearchNodes.MakeAWish);
			if (wish != null && !Has(wish) && Coghaven.MakeAWishSystem.Discovered) {
				DiscoverSecret(wish);
			}
			ResearchNode rat = ResearchNodes.Get(ResearchNodes.LootStolen);
			if (rat != null && !Has(rat) && Secrets.RatThief.RatQuestSystem.Unlocked) {
				DiscoverSecret(rat);                                 // 0.29.0: Loot Stolen, the Rat Note read in this world
			}
			ResearchNode treasure = ResearchNodes.Get(ResearchNodes.CulturalTreasure);
			if (treasure != null && !Has(treasure) && Secrets.CulturalTreasure.CulturalTreasureSystem.Started) {
				DiscoverSecret(treasure);
			}
			ResearchNode tarTyrant = ResearchNodes.Get(ResearchNodes.TarTyrantQuest);
			if (!Has(tarTyrant) && Bosses.TarTyrant.TarTyrantSystem.Discovered) {
				DiscoverSecret(tarTyrant);
			}
			ResearchNode amber = ResearchNodes.Get(ResearchNodes.WellPreserved);
			if (amber != null && !Has(amber) && (Secrets.WellPreserved.WellPreservedSystem.Found || Secrets.WellPreserved.WellPreservedSystem.Done)) {
				DiscoverSecret(amber);                               // 0.62.0: Well Preserved, its Ancient Amber found in this world
			}
			ResearchNode umbuzeiro = ResearchNodes.Get(ResearchNodes.UmbuzeiroSagrado);
			if (umbuzeiro != null && !Has(umbuzeiro) && (Secrets.Umbuzeiro.UmbuzeiroSystem.Found || Secrets.Umbuzeiro.UmbuzeiroSystem.Done)) {
				DiscoverSecret(umbuzeiro);                           // 0.63.0: Umbuzeiro Sagrado, its tree found in this world
			}
			ResearchNode witch = ResearchNodes.Get(ResearchNodes.ShesMockingYou);
			if (witch != null && !Has(witch) && (Secrets.Witch.MockingWitchSystem.Found || Secrets.Witch.MockingWitchSystem.Done)) {
				DiscoverSecret(witch);                               // 0.66.0: Shes Mocking You!, the witch got away in this world
			}
			ResearchNode king = ResearchNodes.Get(ResearchNodes.TheKing);
			if (king != null && !Has(king) && (Secrets.RatThief.RatQuestSystem.RatKingUnlocked || Secrets.RatFever.RatFeverInvasion.Won)) {
				DiscoverSecret(king);                                // 0.67.0: The King, the rat thief caught in this world
			}
			ResearchNode snail = ResearchNodes.Get(ResearchNodes.GluttonousSnail);
			if (snail != null && !Has(snail) && (Secrets.GrottoGarden.GluttonousSnailSystem.Found || Secrets.GrottoGarden.GluttonousSnailSystem.Done
				|| Secrets.GrottoGarden.GluttonousSnailSystem.Failed)) {
				DiscoverSecret(snail);                               // 0.73.0: Gluttonous Snail, somebody talked to it in this world, or drove it away
			}
			ResearchNode altar = ResearchNodes.Get(ResearchNodes.PuzzlingAltar);
			if (altar != null && !Has(altar) && (Secrets.PuzzlingAltar.PuzzlingAltarSystem.Found || Secrets.PuzzlingAltar.PuzzlingAltarSystem.Done)) {
				DiscoverSecret(altar);                               // 0.102.0: The Puzzling Altar, somebody found it in this world
			}
			ResearchNode vault = ResearchNodes.Get(ResearchNodes.CurrentAffairs);
			if (vault != null && !Has(vault) && (HellDataCenter.Vault.CoilVault.Found || HellDataCenter.Vault.CoilVault.Open)) {
				DiscoverSecret(vault);                               // 0.102.0: Current Affairs, somebody found the data center's vault, or a coil has fed
			}
			CheckReveals();
			if (Main.mouseItem != null && !Main.mouseItem.IsAir) {
				Collected(Main.mouseItem.type);                      // items crafted or bought onto the cursor (bench, Dynasty Wood, etc.)
			}
			if (HasWorkBench && !reportedBench && !ResearchWorld.WorkBench) {
				reportedBench = true;                                // once a session: the server sets it for the world
				ResearchWorld.ReportWorkBench();
			}
			if (Player.ZoneMarble) {
				Grant(KnowledgeTasks.Marble);
			}
			if (Player.ZoneGranite) {
				Grant(KnowledgeTasks.Granite);
			}
			if (Player.ZoneGlowshroom) {
				Grant(KnowledgeTasks.GlowingMushroom);
			}
			if (OnCloudIsland()) {
				Grant(KnowledgeTasks.SkyIsland);
			}
			if (Player.anglerQuestsFinished >= AnglerTarget) {
				Grant(KnowledgeTasks.Angler5);
			}
			if (Savings() >= PlatinumTarget) {
				Grant(KnowledgeTasks.Platinum10);
			}
			if (KnowledgeTasks.HousedTownNPCs() >= TownTarget) {
				Grant(KnowledgeTasks.Town10);
			}
			if (!Earned(KnowledgeTasks.PiggyBank) && Utils.CoinsCount(out _, Player.bank.item, noSlots) > 0) {
				Grant(KnowledgeTasks.PiggyBank);
			}
			if (!Earned(KnowledgeTasks.LifeCrystal) && Player.ConsumedLifeCrystals > 0) {
				Grant(KnowledgeTasks.LifeCrystal);
			}
			byte previousEdges = edges;
			if (JunkyardSystem.Contains(Player.Center)) {
				edges |= 2;
			}
			else if (Player.ZoneBeach) {
				edges |= 1;
			}
			if (edges != previousEdges) {
				MarkDirty();
			}
			for (int i = 0; i < 58 && i < Player.inventory.Length; i++) {
				Item it = Player.inventory[i];
				if (it != null && !it.IsAir) {
					Collected(it.type);
				}
			}
			for (int i = 0; i < Player.armor.Length && i < 20; i++) {
				Item it = Player.armor[i];
				if (it != null && !it.IsAir) {
					NoteConsumerism(it.type);
					if ((found & FoundRobe) == 0 && ResearchRecipes.IsGemRobe(it.type)) {
						found |= FoundRobe;
						MarkDirty();
					}
				}
			}
			if ((Has(ResearchNodes.Consumerism) || ResearchWorld.ConsumerismActive)
				&& (consumerismSeen & ~ResearchWorld.ConsumerismMask & ~reportedConsumerism) != 0u) {
				reportedConsumerism |= consumerismSeen;
				ResearchWorld.ReportConsumerism(consumerismSeen);
			}
		}

		/// <summary>
		/// The owner's client, every <see cref="CheckInterval"/> ticks until both are found: an Alchemy Table or a
		/// Cooking Pot within vanilla's crafting reach, or held in the inventory (the Cauldron is a Cooking Pot style).
		/// </summary>
		private void FindStations() {
			byte before = found;
			if (Player.alchemyTable) {
				found |= FoundAlchemy;
			}
			if (Player.adjTile.Length > TileID.CookingPots && Player.adjTile[TileID.CookingPots]) {
				found |= FoundCooking;
			}
			int cx = (int)((Player.position.X + Player.width / 2f) / 16f), feet = (int)((Player.position.Y + Player.height) / 16f);
			for (int x = cx - 4; x <= cx + 4; x++) {
				for (int y = feet - 3; y < feet + 3; y++) {
					if (!Core.Safety.TileSafety.TryGetTile(x, y, out Tile t) || !t.HasTile) {
						continue;
					}
					if (t.TileType == TileID.AlchemyTable) {
						found |= FoundAlchemy;
					}
					else if (t.TileType == TileID.CookingPots) {
						found |= FoundCooking;
					}
				}
			}
			for (int i = 0; i < 58 && i < Player.inventory.Length; i++) {
				int type = Player.inventory[i]?.type ?? 0;
				if (type == ItemID.AlchemyTable) {
					found |= FoundAlchemy;
				}
				else if (type == ItemID.CookingPot || type == ItemID.Cauldron) {
					found |= FoundCooking;
				}
			}
			if (found != before) {
				MarkDirty();
			}
		}

		/// <summary>
		/// A crafting table had, a base ore tier collected (its step until then, kept in saves), a gem staff had
		/// (Bundle Up!), or a Diamond.
		/// </summary>
		private void Collected(int type) {
			if (!FoundRainbowMushroom && type == ModContent.ItemType<Bosses.Fungimancer.Items.RainbowMushroom>()) {
				DiscoverRainbowMushroom();
			}
			if ((found2 & FoundBench) == 0 && ResearchItems.IsWorkBench(type)) {
				found2 |= FoundBench;                                // The Basics' step
				MarkDirty();
			}
			if (type == ItemID.Diamond) {
				Grant(KnowledgeTasks.Diamond);                   // once per character (Grant keeps the task)
			}
			if (type == ItemID.LifeCrystal) {
				Grant(KnowledgeTasks.LifeCrystal);
			}
			if (type == ItemID.Cactus && (found2 & FoundCactus) == 0) {
				found2 |= FoundCactus;
				MarkDirty();
				CheckRevealsNow();
			}
			string woodKey = ResearchItems.WoodTaskKey(type);
			if (woodKey != null && !Earned(woodKey)) {
				Grant(woodKey, Language.GetTextValue("Mods.Cogpunk.Research.Tasks.Wood", Lang.GetItemNameValue(type)));
			}
			NoteConsumerism(type);
			if ((found & FoundRobe) == 0 && ResearchRecipes.IsGemRobe(type)) {
				found |= FoundRobe;
				MarkDirty();
			}
			int tier = ResearchItems.BaseTier(type);
			if (tier >= 0) {
				oreTiers |= (byte)(1 << tier);
			}
		}

		/// <summary>Standing on (or just over) a floating island's clouds high in the sky, or in Coghaven (a floating island too).</summary>
		private bool OnCloudIsland() {
			if (Player.InModBiome<CoghavenBiome>()) {
				return true;
			}
			if (!Player.ZoneSkyHeight) {
				return false;
			}
			int x0 = (int)(Player.position.X / 16f) - 2, x1 = (int)((Player.position.X + Player.width) / 16f) + 2;
			int y0 = (int)(Player.Bottom.Y / 16f) - 1, y1 = y0 + 4;
			for (int y = y0; y <= y1; y++) {
				for (int x = x0; x <= x1; x++) {
					if (!Core.Safety.TileSafety.TryGetTile(x, y, out Tile t) || !t.HasTile) {
						continue;
					}
					ushort type = t.TileType;
					if (type == TileID.Cloud || type == TileID.RainCloud || type == TileID.SnowCloud) {
						return true;
					}
				}
			}
			return false;
		}

		/// <summary>Coins in the inventory and every bank (piggy bank, safe, forge, void vault), in copper.</summary>
		private long Savings() {
			long total = Utils.CoinsCount(out _, Player.inventory, noSlots);
			total += Utils.CoinsCount(out _, Player.bank.item, noSlots);
			total += Utils.CoinsCount(out _, Player.bank2.item, noSlots);
			total += Utils.CoinsCount(out _, Player.bank3.item, noSlots);
			total += Utils.CoinsCount(out _, Player.bank4.item, noSlots);
			return total;
		}

		/// <summary>A chest just opened: an ocean's Water Chest or a Reef Chest is the "coral chest".</summary>
		private void CheckChest() {
			int c = Player.chest;
			if (c == lastChest) {
				return;
			}
			lastChest = c;
			if (c < 0 || c >= Main.maxChests || Main.chest[c] == null) {
				return;
			}
			Chest chest = Main.chest[c];
			if (!Core.Safety.TileSafety.TryGetTile(chest.x, chest.y, out Tile t) || !t.HasTile) {
				return;
			}
			int style = t.TileFrameX / 36;
			if ((t.TileType == TileID.Containers && style == KnowledgeTasks.WaterChestStyle)
				|| (t.TileType == TileID.Containers2 && style == KnowledgeTasks.ReefChestStyle)) {
				Grant(KnowledgeTasks.CoralChest);
			}
		}

		public override bool OnPickup(Item item) {
			if (Player.whoAmI == Main.myPlayer && item != null) {
				if (item.type == ItemID.FallenStar) {
					Grant(KnowledgeTasks.FallenStar);
				}
				Collected(item.type);
			}
			return true;
		}

		public override void PostBuyItem(NPC vendor, Item[] shopInventory, Item item) {
			if (Player.whoAmI == Main.myPlayer && vendor != null && vendor.type == NPCID.TravellingMerchant) {
				Grant(KnowledgeTasks.TravelingMerchant);
			}
		}

		/// <summary>
		/// "Passive Income": the owner's client, every <see cref="ResearchNodes.PassiveIncomeTicks"/> ticks in a world,
		/// one Copper Coin into the piggy bank (<c>Player.bank</c>, which the Money Trough opens too), coins stacked up
		/// as vanilla counts them (100 of a coin make one of the next); nothing when the bank has no room. The bank is
		/// the character's own data, saved with it.
		/// </summary>
		private void NoteConsumerism(int itemType) {
			uint bits = ResearchConsumerism.BitsForItem(itemType);
			if ((bits & ~consumerismSeen) != 0u) {
				consumerismSeen |= bits;
				MarkDirty();
			}
		}

		private void PassiveIncome() {
			if (!Has(ResearchNodes.PassiveIncome)) {
				incomeTicks = 0;
				return;
			}
			if (++incomeTicks < ResearchNodes.PassiveIncomeTicks) {
				return;
			}
			incomeTicks = 0;
			int coins = 1 + (Has(ResearchNodes.RealEstateSpeculation) ? ResearchEconomy.HousedResidents() : 0);
			ResearchEconomy.AddCopper(Player.bank.item, coins);
		}

		/// <summary>The owner successfully completed a Goblin Tinkerer reforge.</summary>
		public void NoteReforge() {
			if (Player.whoAmI == Main.myPlayer && ReforgeCount < int.MaxValue) {
				ReforgeCount++;
				found2 |= FoundReforge;
				MarkDirty();
			}
		}

		/// <summary>Record artifacts transferred into the inventory without a pickup, such as from a chest.</summary>
		internal void DiscoverInventoryArtifacts() {
			MigrateMaskUpgrades();
			if (Player.miscEquips[0].ModItem is AncientGhedalarGoldBar equipped && !equipped.Item.IsAir) {
				FoundArtifact(equipped.Type);
			}
			for (int slot = 0; slot < 50 && slot < Player.inventory.Length; slot++) {
				Item item = Player.inventory[slot];
				if (Artifacts.ArtifactSystem.IsArtifact(item)) {
					FoundArtifact(item.type);
				}
			}
		}

		/// <summary>Move pre-item research onto the bar once. Keep it pending until the character has the bar again.</summary>
		private void MigrateMaskUpgrades() {
			if (pendingMaskUpgrade == MaskUpgrade.None) {
				return;
			}
			AncientGhedalarGoldBar bar = AncientGhedalarGoldBar.FindCarried(Player, out int slot);
			if (bar == null) {
				return;
			}
			bar.ApplyUpgrade(pendingMaskUpgrade, Player, slot);
			pendingMaskUpgrade = MaskUpgrade.None;
			lock (sync) {
				foreach (string name in AncientGhedalarGoldBar.UpgradeNodeNames) {
					unlocked.Remove(name);
				}
			}
			RebuildBits();
			MarkDirty();
		}

		/// <summary>
		/// The owner's client acquired an artifact: the first of each kind pays one knowledge point and fills its
		/// record in the Artifacts tab (researched without a click), which shows from then on.
		/// </summary>
		public void FoundArtifact(int type) {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			int index = Artifacts.ArtifactSystem.IndexOf(type);
			string key = Artifacts.ArtifactSystem.TaskKey(type);
			if (index < 0 || key == null) {
				return;
			}
			if (!Earned(key)) {
				Grant(key, Language.GetTextValue("Mods.Cogpunk.Research.Tasks.Artifact", Lang.GetItemNameValue(type)));
			}
			UnlockRecord(ResearchNodes.Get(ResearchNodes.ArtifactNode(Artifacts.ArtifactSystem.Names[index])));
			artifactFound = true;
		}

		private void DiscoverSecret(ResearchNode node) {
			if (Player.whoAmI == Main.myPlayer && UnlockRecord(node)) {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Research.SecretDiscovered", node.DisplayName.Value), new Color(223, 185, 78));
			}
		}

		/// <summary>A character that read the old Cogpunker Manual, from before the tree taught what it did.</summary>
		internal void RestoreLegacyManual() {
			if (Player.whoAmI == Main.myPlayer) {
				UnlockWithoutPayment(ResearchNodes.Get(ResearchNodes.Parry));
			}
		}

		private bool UnlockRecord(ResearchNode record) => record?.Record == true && UnlockWithoutPayment(record);

		private bool UnlockWithoutPayment(ResearchNode node) {
			if (node == null || Has(node)) {
				return false;
			}
			lock (sync) {
				if (!unlocked.Add(node.Name)) {
					return false;
				}
				if (revealed.Count < MaxSaved) {
					revealed.Add(node.Name);
				}
			}
			RebuildBits();
			SyncPlayer(-1, Main.myPlayer, false);
			MarkDirty();
			return true;
		}

		/// <summary>A record of the Artifacts tab is filled, or an artifact's task was earned (a save from before its record).</summary>
		private bool AnyArtifactRecord() {
			var nodes = ResearchNodes.All;
			for (int k = 0; k < nodes.Count; k++) {
				if (nodes[k].IsArtifactRecord && (Has(nodes[k]) || Earned(Artifacts.ArtifactSystem.TaskKey(nodes[k].IconItem)))) {
					return true;
				}
			}
			return false;
		}

		// the book

		public override IEnumerable<Item> AddStartingItems(bool mediumCoreDeath) {
			return new[] { AncientResearchBook.CreateBook() };
		}

		public override void OnEnterWorld() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			missStacks = 0;
			reportedBench = false;
			reportedConsumerism = 0u;
			MigrateMaskUpgrades();
			CheckReveals();                                      // keep whatever this world reveals at once
			RestoreBook();
			DropCallingConch();
		}

		/// <summary>0.80.0: the Calling Conch was an item for one version (0.79.0). Who still carries one finds the Magic Conch in their bags, not an unloaded item beside it.</summary>
		private void DropCallingConch() {
			Drop(Player.inventory);
			Drop(Player.bank?.item);
			Drop(Player.bank2?.item);
			Drop(Player.bank3?.item);
			Drop(Player.bank4?.item);

			static void Drop(Item[] items) {
				for (int k = 0; items != null && k < items.Length; k++) {
					if (items[k]?.ModItem is UnloadedItem { ModName: "Cogpunk", ItemName: "CallingConch" }) {
						items[k].TurnToAir();
					}
				}
			}
		}

		private void RestoreBook() {
			restoreBook = false;
			if (AncientResearchBook.IsBook(Main.mouseItem) || Array.Exists(Player.inventory, AncientResearchBook.IsBook)) {
				return;
			}
			// Use a main inventory slot so a full inventory never causes the replacement to spawn on the ground.
			int slot = Array.FindIndex(Player.inventory, 0, 50, static item => item == null || item.IsAir);
			if (slot < 0) {
				restoreBook = true;
				return;
			}
			Player.inventory[slot] = AncientResearchBook.IsBook(Player.trashItem) ? Player.trashItem : AncientResearchBook.CreateBook();
			if (AncientResearchBook.IsBook(Player.trashItem)) {
				Player.trashItem = new Item();
			}
		}

		// saving and sync

		public override void SaveData(TagCompound tag) {
			lock (sync) {
				if (!SlowEvilSpread) {
					tag["EvilSpreadOptOut"] = true;
				}
				tag["Knowledge"] = Knowledge;
				tag["Earned"] = new List<string>(earned);
				tag["Unlocked"] = new List<string>(unlocked);
				tag["Revealed"] = new List<string>(revealed);
				tag["Rewarded"] = new List<string>(rewarded);
				tag["OreTiers"] = oreTiers;
				tag["Edges"] = edges;
				tag["Found"] = found;
				tag["Found2"] = found2;
				if (ReforgeCount > 0) {
					tag["ReforgeCount"] = ReforgeCount;
				}
				tag["DistinctCoastVisits"] = true;
				tag["Kills"] = Kills;
				if (mechKills > 0) {
					tag["MechKills"] = mechKills;
				}
				if (consumerismSeen != 0u) {
					tag["ConsumerismSeen"] = ResearchConsumerism.ToSavedNames(consumerismSeen);
				}
			}
		}

		public override void LoadData(TagCompound tag) {
			lock (sync) {
				SlowEvilSpread = !tag.GetBool("EvilSpreadOptOut");
				Knowledge = Math.Max(0, tag.GetInt("Knowledge"));
				Fill(earned, tag, "Earned");
				Fill(unlocked, tag, "Unlocked");
				Fill(revealed, tag, "Revealed");
				Fill(rewarded, tag, "Rewarded");                     // absent before 0.79.0: whoever had the node gets its item now
				pendingMaskUpgrade = MaskUpgrade.None;
				foreach (string name in AncientGhedalarGoldBar.UpgradeNodeNames) {
					if (unlocked.Contains(name)) {
						pendingMaskUpgrade = AncientGhedalarGoldBar.UpgradeFor(name);
					}
				}
				if (unlocked.Remove(RetiredHeatManagement) && Knowledge < int.MaxValue) {
					Knowledge++;
				}
				revealed.Remove(RetiredHeatManagement);
				if (unlocked.Remove(RetiredJadeMenagerie) && Knowledge < int.MaxValue) {
					Knowledge++;
				}
				revealed.Remove(RetiredJadeMenagerie);
				if (unlocked.Remove(RenamedSteamDash)) {
					unlocked.Add(ResearchNodes.Parry);           // paid for as the steam dash: the parry is theirs
				}
				if (revealed.Remove(RenamedSteamDash)) {
					revealed.Add(ResearchNodes.Parry);
				}
				RenameHammerNodes(unlocked);
				RenameHammerNodes(revealed);
				RenameOrbullomNodes(unlocked);
				RenameOrbullomNodes(revealed);
				RenameScalesNodes(unlocked);
				RenameScalesNodes(revealed);
				oreTiers = tag.GetByte("OreTiers");
				edges = tag.GetByte("Edges");
				if (!tag.GetBool("DistinctCoastVisits") && ReachedBothEdges && !unlocked.Contains(ResearchNodes.Jogger)) {
					edges &= 2; // Legacy saves could record both in one visit. Keep the Junkyard visit and re-check the Ocean.
				}
				found = tag.GetByte("Found");
				found2 = tag.GetByte("Found2");
				// Old saves only tracked whether the first reforge occurred.
				ReforgeCount = Math.Max(Reforged ? 1 : 0, tag.GetInt("ReforgeCount"));
				if (ReforgeCount > 0) {
					found2 |= FoundReforge;
				}
				Kills = Math.Clamp(tag.GetInt("Kills"), 0, MaxKills);
				mechKills = tag.GetByte("MechKills");
				consumerismSeen = tag.ContainsKey("ConsumerismSeen")
					? ResearchConsumerism.FromSavedNames(tag.GetList<string>("ConsumerismSeen"))
					: 0u;
				reportedConsumerism = 0u;
				for (int k = 0; k < Secrets.FundamentalStones.Count; k++) {
					if (earned.Contains(KnowledgeTasks.StoneKey(k))) {
						found |= FoundStone;                         // read a stone before the tab existed: it shows
					}
				}
			}
			RebuildBits();
			artifactFound = AnyArtifactRecord();
		}

		/// <summary>The Amber Hammer's chain of 0.92.0, as far as the one of 0.93.0 has a step in its place. Its last node bore the name the fourth has now: whoever had that has them all.</summary>
		private static void RenameHammerNodes(HashSet<string> set) {
			if (set.Remove("FaultLine") && set.Contains(ResearchNodes.ExtinctionEvent)) {
				set.Add(ResearchNodes.Preserved);
			}
			if (set.Remove("HolyRelic")) {
				set.Add(ResearchNodes.ExtinctionEvent);
			}
			if (set.Remove("PrimevalMaw")) {
				set.Add(ResearchNodes.Jadefied);
			}
		}

		/// <summary>The Orbullom's chain of 0.94.0: its last node is another one now. The others kept their names, in another order: whoever had Constellation, then the second, has all up to it, now the fourth.</summary>
		private static void RenameOrbullomNodes(HashSet<string> set) {
			if (set.Remove("Skyfall")) {
				set.Add(ResearchNodes.CosmicRevelation);
			}
			if (set.Contains(ResearchNodes.Constellation) && !set.Contains(ResearchNodes.WishingStar)) {
				set.Remove(ResearchNodes.Constellation);                     // bought as the second step: it is the second step's
				set.Add(ResearchNodes.WishingStar);
			}
			else if (set.Contains(ResearchNodes.Constellation) && !set.Contains(ResearchNodes.Alignment)) {
				set.Remove(ResearchNodes.Constellation);                     // as the second of three
				set.Add(ResearchNodes.Alignment);
			}
		}

		/// <summary>The Irradiated Scales' chain of 0.99.0: its first four steps have changed places and what they do. Whoever had two, three or four of them has as many now, from the bottom up.</summary>
		private static void RenameScalesNodes(HashSet<string> set) {
			if (!set.Remove("Fallout")) {                               // the second of them then, and gone since
				return;
			}
			bool third = set.Remove(ResearchNodes.Decontamination), fourth = set.Remove(ResearchNodes.ChainReaction);
			set.Add(ResearchNodes.Decontamination);
			if (third) {
				set.Add(ResearchNodes.ChainReaction);
			}
			if (fourth) {
				set.Add(ResearchNodes.HotZone);
			}
		}

		private static void Fill(HashSet<string> set, TagCompound tag, string key) {
			set.Clear();
			if (!tag.ContainsKey(key)) {
				return;
			}
			foreach (string s in tag.GetList<string>(key)) {
				if (!string.IsNullOrEmpty(s) && set.Count < MaxSaved) {
					set.Add(s);
				}
			}
		}

		/// <summary>
		/// The unlocked nodes as bits (byte k holds nodes 8k.8k+7), from this side's copy (on the server and other
		/// clients the bits are all there is: the names live on the owner's client).
		/// </summary>
		public byte[] Mask() {
			byte[] mask = new byte[(unlockedBits.Length + 7) / 8];
			for (int k = 0; k < unlockedBits.Length; k++) {
				if (unlockedBits[k]) {
					mask[k >> 3] |= (byte)(1 << (k & 7));
				}
			}
			return mask;
		}

		/// <summary>Another side's copy of this player's unlocked nodes (from <see cref="ResearchSyncPacket"/>).</summary>
		public void ApplyMask(byte[] mask, bool slowEvilSpread) {
			SlowEvilSpread = slowEvilSpread;
			int n = ResearchNodes.All.Count;
			if (unlockedBits.Length != n) {
				unlockedBits = new bool[n];
			}
			for (int k = 0; k < n; k++) {
				unlockedBits[k] = (k >> 3) < mask.Length && (mask[k >> 3] & (1 << (k & 7))) != 0;
			}
		}

		public override void SyncPlayer(int toWho, int fromWho, bool newPlayer) {
			ModContent.GetInstance<ResearchSyncPacket>().Send(Player.whoAmI, Mask(), SlowEvilSpread, toWho, fromWho);
		}

		public override void CopyClientState(ModPlayer targetCopy) {
			ResearchPlayer copy = (ResearchPlayer)targetCopy;
			if (copy.unlockedBits.Length != unlockedBits.Length) {
				copy.unlockedBits = new bool[unlockedBits.Length];        // only when the node count changes
			}
			Array.Copy(unlockedBits, copy.unlockedBits, unlockedBits.Length);
		}

		public override void SendClientChanges(ModPlayer clientPlayer) {
			bool[] old = ((ResearchPlayer)clientPlayer).unlockedBits;
			if (old.Length != unlockedBits.Length) {
				SyncPlayer(-1, Main.myPlayer, false);
				return;
			}
			for (int k = 0; k < old.Length; k++) {
				if (old[k] != unlockedBits[k]) {
					SyncPlayer(-1, Main.myPlayer, false);
					return;
				}
			}
		}

		// the tooltips' progress lines

		public static string OreTiersText(Player p) {
			ResearchPlayer r = p.GetModPlayer<ResearchPlayer>();
			return Language.GetTextValue("Mods.Cogpunk.Research.Conditions.OreTiers", Mark((r.oreTiers & 1) != 0), Mark((r.oreTiers & 2) != 0),
				Mark((r.oreTiers & 4) != 0), Mark((r.oreTiers & 8) != 0));
		}

		/// <summary>The Basics' step: a crafting table, yours or anyone's in this world.</summary>
		public static string WorkBenchText(Player p) {
			bool done = p.GetModPlayer<ResearchPlayer>().HasWorkBench || ResearchWorld.WorkBench;
			return Language.GetTextValue("Mods.Cogpunk.Research.Conditions.WorkBench", Mark(done));
		}

		public static string EdgesText(Player p) {
			ResearchPlayer r = p.GetModPlayer<ResearchPlayer>();
			return Language.GetTextValue("Mods.Cogpunk.Research.Conditions.Edges", Mark((r.edges & 1) != 0), Mark((r.edges & 2) != 0));
		}

		private static string Mark(bool done) => Language.GetTextValue(done ? "Mods.Cogpunk.Research.Found" : "Mods.Cogpunk.Research.Missing");
	}
}
