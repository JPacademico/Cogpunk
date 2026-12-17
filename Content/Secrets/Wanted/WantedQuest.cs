using System;
using System.Collections.Generic;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Wanted
{
	/// <summary>
	/// A "Wanted" secret quest (the pattern, 0.38.0, user: "make it a pattern since we are gonna add more of this quest tipe on the
	/// future"; the first was "Procurado: Trio Parada Dura", 0.16.0). One subclass a quest, listed in <see
	/// cref="WantedPosterSystem.Quests"/> (its index is its poster's <see cref="Style"/>: append only), with:
	/// <list type="bullet">
	/// <item>its identity: <see cref="Key"/> (localization <c>Mods.Cogpunk.Secrets.Wanted.&lt;Key&gt;.Taken / Done</c>), the
	/// world flags it is saved by (<see cref="TakenFlagName"/>, <see cref="DoneFlagName"/>), the prefix of its saved poster and place
	/// (<see cref="SaveKey"/>), its record in the research window's Secrets tab (<see cref="NodeName"/>);</item>
	/// <item>its poster: the world's condition for it to be nailed up (<see cref="CanPost"/>) and the odds each dawn (<see
	/// cref="PosterOdds"/>); a right click takes it down and gives the world the quest;</item>
	/// <item>its target: its hunting grounds (<see cref="Places"/>), available together or rotated daily, and the spawn
	/// weight its NPC asks for there (<see cref="TargetSpawnWeight"/>, through <see cref="TargetSpawnChance"/>); its death calls
	/// <see cref="Complete"/>.</item>
	/// </list>
	/// The world's side (dawn rolls, posters, saving, the network) is <see cref="WantedPosterSystem"/>.
	/// </summary>
	public abstract class WantedQuest
	{
		public abstract string Key { get; }
		public abstract int Style { get; }
		public abstract string TakenFlagName { get; }
		public abstract string DoneFlagName { get; }
		public abstract string SaveKey { get; }
		public abstract string NodeName { get; }
		public abstract WantedBiome[] Places { get; }
		/// <summary>The world's condition for its poster to go up at dawn (server).</summary>
		public abstract bool CanPost { get; }
		public virtual int PosterOdds => 2;                  // my call for "spawns at random" (0.16.0): half the dawns
		public virtual float TargetSpawnWeight => 0.1f;      // the bandit's "a 10% chance"
		public virtual bool RotatesDaily => true;

		internal int takenFlag = -1, doneFlag = -1;
		internal Point poster;                               // the top-left tile; (0, 0): none
		internal byte place;                                 // the day's place (a WantedBiome)

		public bool Taken => WorldFlagSystem.Get(takenFlag);
		public bool Done => WorldFlagSystem.Get(doneFlag);
		public bool Active => Taken && !Done;
		public bool PosterUp => poster != Point.Zero;

		/// <summary>Where its target is seen today (one of <see cref="Places"/>).</summary>
		public WantedBiome Biome => (WantedBiome)Math.Min(place, (byte)(WantedPosterSystem.BiomeCount - 1));

		/// <summary>"Last seen at: ..." (its research record's line while the quest runs).</summary>
		public virtual string LastSeenText() => Language.GetTextValue("Mods.Cogpunk.Secrets.Wanted.LastSeen",
			Language.GetTextValue("Mods.Cogpunk.Secrets.Wanted.Biomes." + Biome));

		/// <summary>Server: a different place for the day, from <see cref="Places"/> (the quest's own clock).</summary>
		internal void RollPlace() {
			WantedBiome[] places = Places;
			if (!RotatesDaily || places.Length == 0) {
				return;
			}
			int at = Array.IndexOf(places, Biome);
			if (places.Length == 1 || at < 0) {
				place = (byte)places[Main.rand.Next(places.Length)];
				return;
			}
			int next = Main.rand.Next(places.Length - 1);
			place = (byte)places[next >= at ? next + 1 : next];
		}

		/// <summary>
		/// The spawn weight of the quest's target for <paramref name="spawnInfo"/>: <see cref="TargetSpawnWeight"/> in an active
		/// hunting ground while the quest runs and its target isn't about (<paramref name="alive"/>), never in towns, water, the Dungeon,
		/// the Temple, an invasion or a pillar's zone.
		/// </summary>
		public float TargetSpawnChance(NPCSpawnInfo spawnInfo, bool alive) {
			Player player = spawnInfo.Player;
			if (!Active || alive || player == null || spawnInfo.Water || spawnInfo.Invasion || spawnInfo.PlayerInTown
				|| spawnInfo.PlayerSafe || player.ZoneDungeon || player.ZoneLihzhardTemple || player.ZoneTowerSolar || player.ZoneTowerVortex
				|| player.ZoneTowerNebula || player.ZoneTowerStardust) {
				return 0f;
			}
			if (RotatesDaily) {
				return WantedPosterSystem.InBiome(player, Biome) ? TargetSpawnWeight : 0f;
			}
			foreach (WantedBiome biome in Places) {
				if (WantedPosterSystem.InBiome(player, biome)) {
					return TargetSpawnWeight;
				}
			}
			return 0f;
		}

		/// <summary>Server or singleplayer: the target is dead; the quest is over for the world.</summary>
		public void Complete() => WantedPosterSystem.Complete(this);
	}

	/// <summary>
	/// "Procurado: Trio Parada Dura" (0.16.0, user, 2026-12-03): the poster after Skeletron; the Wanted Bandit (<see
	/// cref="WantedBandit"/>), anywhere a player can reach after Skeletron. Its saved names are 0.16.0's.
	/// </summary>
	public sealed class TrioParadaDuraQuest : WantedQuest
	{
		private static readonly WantedBiome[] places = {
			WantedBiome.Forest, WantedBiome.Desert, WantedBiome.Snow, WantedBiome.Jungle, WantedBiome.Ocean, WantedBiome.Evil,
			WantedBiome.Caverns, WantedBiome.Mushroom, WantedBiome.Coghaven, WantedBiome.Junkyard, WantedBiome.Westworld,
		};

		public override string Key => "TrioParadaDura";
		public override int Style => 0;
		public override string TakenFlagName => "WantedPosterTaken";
		public override string DoneFlagName => "TrioParadaDuraDone";
		public override string SaveKey => "Wanted";
		public override string NodeName => Research.ResearchNodes.TrioParadaDura;
		public override WantedBiome[] Places => places;
		public override bool CanPost => NPC.downedBoss3;
	}

	/// <summary>
	/// "Wanted: Emperor Scorpion" (0.38.0, user, 2026-12-14: "Add a new secret quest that can appear once the player has killed a
	/// cogscorpion, it should be another "wanted" quest called "wanted: emperor scorpion" ... once the poster is interacted it should
	/// give the quest and an emperor scorpion can spawn (an infernal elite scorpion that changes spawn location every day), once
	/// killed it should reveal a secret node called "the dose makes the poison""). The poster goes up once the world has seen a
	/// Cogscorpion die (vanilla's banner kill count, kept with the world: older worlds count too); the Emperor Scorpion (<see
	/// cref="EmperorScorpion"/>) roams the warm places a scorpion would (my call), one a day.
	/// </summary>
	public sealed class EmperorScorpionQuest : WantedQuest
	{
		private static readonly WantedBiome[] places = {
			WantedBiome.Desert, WantedBiome.Jungle, WantedBiome.Ocean, WantedBiome.Caverns, WantedBiome.Mushroom,
			WantedBiome.Coghaven, WantedBiome.Junkyard, WantedBiome.Westworld,
		};

		public override string Key => "EmperorScorpion";
		public override int Style => 1;
		public override string TakenFlagName => "WantedEmperorScorpionTaken";
		public override string DoneFlagName => "WantedEmperorScorpionDone";
		public override string SaveKey => "WantedEmperorScorpion";
		public override string NodeName => Research.ResearchNodes.WantedEmperorScorpion;
		public override WantedBiome[] Places => places;

		public override bool CanPost {
			get {
				int banner = Item.NPCtoBanner(ModContent.NPCType<Coghaven.NPCs.Cogscorpion>());
				return banner > 0 && banner < NPC.killCount.Length && NPC.killCount[banner] > 0;
			}
		}
	}

	public sealed class WhiteFangQuest : WantedQuest
	{
		private static readonly WantedBiome[] places = {
			WantedBiome.UndergroundJungle, WantedBiome.FundamentalRuins, WantedBiome.UndergroundDesert,
		};

		public override string Key => "WhiteFang";
		public override int Style => 2;
		public override string TakenFlagName => "WantedWhiteFangTaken";
		public override string DoneFlagName => "WantedWhiteFangDone";
		public override string SaveKey => "WantedWhiteFang";
		public override string NodeName => Research.ResearchNodes.WantedWhiteFang;
		public override WantedBiome[] Places => places;
		public override bool RotatesDaily => false;
		public override bool CanPost => FundamentalRuinsSystem.GateOpen;

		public override string LastSeenText() => Language.GetTextValue("Mods.Cogpunk.Secrets.Wanted.WhiteFang.Locations");
	}

	public sealed class DeadManWalkingQuest : WantedQuest
	{
		public const int RequiredZombieKills = 10;
		private static readonly WantedBiome[] places = { WantedBiome.Surface };

		public override string Key => "DeadManWalking";
		public override int Style => 3;
		public override string TakenFlagName => "WantedDeadManWalkingTaken";
		public override string DoneFlagName => "WantedDeadManWalkingDone";
		public override string SaveKey => "WantedDeadManWalking";
		public override string NodeName => Research.ResearchNodes.WantedDeadManWalking;
		public override WantedBiome[] Places => places;
		public override bool RotatesDaily => false;
		public override bool CanPost => HasEnoughZombieKills();

		public override string LastSeenText() => Language.GetTextValue("Mods.Cogpunk.Secrets.Wanted.DeadManWalking.Locations");

		// The vanilla banner ledger is saved with the world, including kills made before this bounty was added.
		private static bool HasEnoughZombieKills() {
			var countedBanners = new HashSet<int>();
			int kills = 0;
			for (int type = 1; type < NPCID.Count; type++) {
				if (!CogpunkSets.IsZombie(type)) {
					continue;
				}
				int banner = Item.NPCtoBanner(type);
				if (banner <= 0 || banner >= NPC.killCount.Length || !countedBanners.Add(banner)) {
					continue;
				}
				int count = NPC.killCount[banner];
				if (count >= RequiredZombieKills - kills) {
					return true;
				}
				kills += Math.Max(0, count);
			}
			return false;
		}
	}
}
