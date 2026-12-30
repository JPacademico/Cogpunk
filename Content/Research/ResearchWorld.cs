using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.BloodMoon.NPCs;
using Cogpunk.Content.CogCultists.NPCs;
using Cogpunk.Content.Elites;
using Cogpunk.Content.MechArmy.NPCs;
using Cogpunk.Content.OldBrassTown.NPCs;
using Cogpunk.Core.Events;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.GameContent.Events;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// The world's side of the knowledge tasks: and. The server (or singleplayer) remembers which bosses and events
	/// this world has already paid for (saved with the world, by name), and on a first tells every player in the
	/// world (<see cref="ResearchGrantPacket"/>); each character takes a point once per boss or event (<see
	/// cref="ResearchPlayer.Grant(string, string, int)"/>).
	/// </summary>
	public sealed class ResearchWorld : ModSystem
	{
		public const int PollInterval = 60;
		private const int MaxSaved = 1024;
		public const int PumpkinMoonLastWave = 15, FrostMoonLastWave = 20;

		/// <summary>Vanilla's events, by their id in a <see cref="ResearchGrantPacket"/>; Cogpunk's invasions follow from
		/// <see cref="InvasionBase"/> (their index).</summary>
		public static readonly string[] VanillaEvents = { "GoblinArmy", "FrostLegion", "PirateInvasion", "MartianMadness", "OldOnesArmy1",
			"OldOnesArmy2", "OldOnesArmy3", "PumpkinMoon", "FrostMoon" };
		public const int InvasionBase = 32;

		private static readonly HashSet<string> paid = new();
		private static bool noted;
		private static int gemStaffsFlag = -1, stoneTouchedFlag = -1, ghedalariFlag = -1, benchFlag = -1, consumerismFlag = -1;
		private static int brokerFlag = -1;
		private static int jaegerDownedFlag = -1, sheriffDownedFlag = -1, mechromancerDownedFlag = -1;
		/// <summary>Consumerism items unlocked in this world (bit k: <see cref="ResearchConsumerism.StockItems"/>[k]; saved by name).</summary>
		private static uint consumerismMask;
		/// <summary>Every kind of town NPC that has lived in this world (by type; saved by name): a respawn is never "new".</summary>
		private static bool[] townSeen = Array.Empty<bool>();
		private static bool orbSeen;                              // the server pushed the world data for a smashed orb once
		private const int MaxTownSaved = 512;

		/// <summary>Legacy world flag for the former Bundle Up! reveal. Retained in the world data format.</summary>
		public static bool AllGemStaffs => WorldFlagSystem.Get(gemStaffsFlag);

		/// <summary>Someone in this world has touched a Fundamental Stone; a world flag (saved, synced).</summary>
		public static bool StoneTouched => WorldFlagSystem.Get(stoneTouchedFlag);

		/// <summary>
		/// Someone in this world has researched "Who is he?": the Last Ghedalari may move in (<see
		/// cref="Town.Friendobo.CanTownNPCSpawn"/>). Set by the server when any player in the world has the node (their
		/// unlocked nodes are synced to it); a world flag (saved, synced).
		/// </summary>
		public static bool GhedalariInvited => WorldFlagSystem.Get(ghedalariFlag);

		/// <summary>
		/// Someone in this world has researched Werewolf of Wallstreet (0.61.0): the Broker may move in (<see
		/// cref="Town.Broker.CanTownNPCSpawn"/>). Set by the server as <see cref="GhedalariInvited"/> is; a world flag (saved, synced).
		/// </summary>
		public static bool BrokerInvited => WorldFlagSystem.Get(brokerFlag);

		/// <summary>
		/// Someone in this world has had a crafting table: The Basics' step is met for everyone here (<see
		/// cref="ResearchPlayer.HasWorkBench"/> for the character's own); a world flag (saved, synced).
		/// </summary>
		public static bool WorkBench => WorldFlagSystem.Get(benchFlag);

		/// <summary>
		/// Someone in this world has researched Consumerism: items obtained by players in this world stock the
		/// Merchant's shop for everyone here.
		/// </summary>
		public static bool ConsumerismActive => WorldFlagSystem.Get(consumerismFlag);
		public static bool JaegerDefeated => WorldFlagSystem.Get(jaegerDownedFlag);
		public static bool SheriffDefeated => WorldFlagSystem.Get(sheriffDownedFlag);
		public static bool MechromancerDefeated => WorldFlagSystem.Get(mechromancerDownedFlag);

		/// <summary>Bitmask of <see cref="ResearchConsumerism.StockItems"/> unlocked in this world's Merchant shop.</summary>
		public static uint ConsumerismMask => consumerismMask;

		public override void Load() {
			gemStaffsFlag = WorldFlagSystem.Register("AllGemStaffs");
			stoneTouchedFlag = WorldFlagSystem.Register("StoneTouched");
			ghedalariFlag = WorldFlagSystem.Register("GhedalariInvited");
			benchFlag = WorldFlagSystem.Register("WorkBenchObtained");
			consumerismFlag = WorldFlagSystem.Register("ConsumerismActive");
			jaegerDownedFlag = WorldFlagSystem.Register("JaegerDefeated");
			sheriffDownedFlag = WorldFlagSystem.Register("SheriffDefeated");
			mechromancerDownedFlag = WorldFlagSystem.Register("MechromancerDefeated");
			brokerFlag = WorldFlagSystem.Register("BrokerInvited");
		}

		public override void PostSetupContent() {
			townSeen = new bool[NPCLoader.NPCCount];
		}

		public override void Unload() {
			townSeen = Array.Empty<bool>();
		}

		/// <summary>The owner's client: its player touched a Fundamental Stone. Singleplayer sets the flag; a client asks the server
		/// (<see cref="StoneTouchedPacket"/>).</summary>
		public static void ReportStoneTouched() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<StoneTouchedPacket>().Send();
				return;
			}
			SetFlag(stoneTouchedFlag);
		}

		/// <summary>The server (or singleplayer): a world flag set, and the world data sent so every client has it.</summary>
		internal static void SetFlag(int flag) {
			if (Main.netMode == NetmodeID.MultiplayerClient || flag < 0 || WorldFlagSystem.Get(flag)) {
				return;
			}
			WorldFlagSystem.Flag(flag) = true;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		internal static int StoneTouchedFlagIndex => stoneTouchedFlag;

		internal static int WorkBenchFlagIndex => benchFlag;

		/// <summary>The owner's client: its player has had a crafting table. Singleplayer sets the flag; a client asks the server
		/// (<see cref="WorkBenchPacket"/>).</summary>
		public static void ReportWorkBench() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<WorkBenchPacket>().Send();
				return;
			}
			SetFlag(benchFlag);
		}

		/// <summary>Server: apply a legacy gem staff report.</summary>
		public static void SetAllGemStaffs() {
			if (Main.netMode == NetmodeID.MultiplayerClient || gemStaffsFlag < 0 || WorldFlagSystem.Get(gemStaffsFlag)) {
				return;
			}
			WorldFlagSystem.Flag(gemStaffsFlag) = true;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		/// <summary>The owner's client: reports Consumerism items this character has obtained.</summary>
		public static void ReportConsumerism(uint mask) {
			mask &= ResearchConsumerism.ValidMask;
			if (mask == 0u) {
				return;
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<ConsumerismPacket>().Send(mask);
				return;
			}
			UnlockConsumerism(mask);
		}

		/// <summary>The server (or singleplayer): adds newly unlocked Consumerism items and syncs world data on change.</summary>
		public static void UnlockConsumerism(uint mask) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			uint added = (mask & ResearchConsumerism.ValidMask) & ~consumerismMask;
			bool flagChanged = consumerismFlag >= 0 && !WorldFlagSystem.Get(consumerismFlag);
			if (flagChanged) {
				WorldFlagSystem.Flag(consumerismFlag) = true;
			}
			if (added == 0u && !flagChanged) {
				return;
			}
			consumerismMask |= added;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write(consumerismMask);
		}

		public override void NetReceive(BinaryReader reader) {
			consumerismMask = reader.ReadUInt32() & ResearchConsumerism.ValidMask;
		}

		public override void ClearWorld() {
			paid.Clear();
			noted = false;
			orbSeen = false;
			consumerismMask = 0u;
			Array.Clear(townSeen);
		}

		public override void SaveWorldData(TagCompound tag) {
			if (paid.Count > 0) {
				tag["ResearchPaid"] = new List<string>(paid);
			}
			List<string> town = new();
			for (int type = 1; type < townSeen.Length && town.Count < MaxTownSaved; type++) {
				if (townSeen[type]) {
					town.Add(KnowledgeTasks.NameOf(type));
				}
			}
			if (town.Count > 0) {
				tag["TownSeen"] = town;
			}
			if (consumerismMask != 0u) {
				tag["ConsumerismUnlocked"] = ResearchConsumerism.ToSavedNames(consumerismMask);
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			paid.Clear();
			consumerismMask = 0u;
			Array.Clear(townSeen);
			if (tag.ContainsKey("ResearchPaid")) {
				foreach (string s in tag.GetList<string>("ResearchPaid")) {
					if (!string.IsNullOrEmpty(s) && paid.Count < MaxSaved) {
						paid.Add(s);
					}
				}
			}
			RestoreMinibossFlag<Jaeger>(jaegerDownedFlag);
			RestoreMinibossFlag<Sheriff>(sheriffDownedFlag);
			RestoreMinibossFlag<Mechromancer>(mechromancerDownedFlag);
			if (tag.ContainsKey("TownSeen")) {
				int n = 0;
				foreach (string s in tag.GetList<string>("TownSeen")) {
					if (++n > MaxTownSaved) {
						break;
					}
					int type = TypeOf(s);
					if (type > 0 && type < townSeen.Length) {
						townSeen[type] = true;
					}
				}
			}
			if (tag.ContainsKey("ConsumerismUnlocked")) {
				consumerismMask = ResearchConsumerism.FromSavedNames(tag.GetList<string>("ConsumerismUnlocked"));
			}
		}

		/// <summary>An NPC type from its saved name (<see cref="KnowledgeTasks.NameOf"/>): vanilla's internal name or Mod/Name;
		/// 0 when it no longer exists (a removed mod).</summary>
		private static int TypeOf(string name) {
			if (string.IsNullOrEmpty(name)) {
				return 0;
			}
			if (NPCID.Search.TryGetId(name, out int id)) {
				return id;
			}
			return ModContent.TryFind(name, out ModNPC modNPC) ? modNPC.Type : 0;
		}

		/// <summary>
		/// A town NPC whose first arrival pays and who counts for Real Estate Speculation: not the Guide (every world
		/// starts with him) nor the Travelling Merchant (he comes and goes), not the Old Man, not a town pet or a town
		/// slime.
		/// </summary>
		public static bool IsResident(NPC npc) {
			int t = npc.type;
			return npc.townNPC && t > NPCID.None && t != NPCID.Guide && t != NPCID.TravellingMerchant && t != NPCID.OldMan
				&& !(t < NPCID.Sets.IsTownPet.Length && NPCID.Sets.IsTownPet[t]) && !(t < NPCID.Sets.IsTownSlime.Length && NPCID.Sets.IsTownSlime[t]);
		}

		/// <summary>The server (or singleplayer): a boss or mini-boss just died.</summary>
		public static void OnBossKilled(NPC npc) {
			int type = CanonicalBoss(npc);
			if (type <= 0) {
				return;
			}
			if (!npc.SpawnedFromStatue) {
				int downedFlag = npc.ModNPC switch {
					Jaeger => jaegerDownedFlag,
					Sheriff => sheriffDownedFlag,
					Mechromancer => mechromancerDownedFlag,
					_ => -1,
				};
				SetFlag(downedFlag);
			}
			string key = KnowledgeTasks.Boss(type);
			if (paid.Count < MaxSaved && paid.Add(key)) {
				ResearchGrantPacket.ToAll(ResearchGrantPacket.Kind.Boss, type);
			}
		}

		// Older worlds already recorded these kills as research tasks. Restore the flags before the initial world sync.
		private static void RestoreMinibossFlag<T>(int flag) where T : ModNPC {
			if (paid.Contains(KnowledgeTasks.Boss(ModContent.NPCType<T>()))) {
				WorldFlagSystem.Flag(flag) = true;
			}
		}

		/// <summary>The NPC type a boss kill is counted under, or 0 when this death doesn't finish a boss or mini-boss.</summary>
		public static int CanonicalBoss(NPC npc) {
			if (npc == null || npc.type <= NPCID.None) {
				return 0;
			}
			int t = npc.type;
			switch (t) {
				case NPCID.EaterofWorldsHead:
				case NPCID.EaterofWorldsBody:
				case NPCID.EaterofWorldsTail:
					foreach (NPC other in Main.ActiveNPCs) {
						if (other.whoAmI != npc.whoAmI && other.life > 0 && (other.type == NPCID.EaterofWorldsHead || other.type == NPCID.EaterofWorldsBody
							|| other.type == NPCID.EaterofWorldsTail)) {
							return 0;                                // segments still alive: not the end
						}
					}
					return NPCID.EaterofWorldsHead;
				case NPCID.Retinazer:
				case NPCID.Spazmatism:
					int twin = t == NPCID.Retinazer ? NPCID.Spazmatism : NPCID.Retinazer;
					foreach (NPC other in Main.ActiveNPCs) {
						if (other.type == twin && other.life > 0) {
							return 0;
						}
					}
					return NPCID.Retinazer;
				case NPCID.MoonLordHead:
				case NPCID.MoonLordHand:
				case NPCID.MoonLordFreeEye:
				case NPCID.GolemHead:
				case NPCID.GolemHeadFree:
				case NPCID.GolemFistLeft:
				case NPCID.GolemFistRight:
				case NPCID.WallofFleshEye:
				case NPCID.SkeletronHand:
				case NPCID.PrimeCannon:
				case NPCID.PrimeSaw:
				case NPCID.PrimeVice:
				case NPCID.PrimeLaser:
				case NPCID.PirateShipCannon:
				case NPCID.PumpkingBlade:
				case NPCID.MartianSaucer:
				case NPCID.MartianSaucerCannon:
				case NPCID.MartianSaucerTurret:
					return 0;                                        // parts: their boss counts when it falls
			}
			if (npc.realLife >= 0 && npc.realLife != npc.whoAmI) {
				return 0;                                            // a part sharing its head's life
			}
			if (npc.ModNPC is Bosses.LethalLearningMechanism.LethalLearningMechanismCopy) {
				return 0;                                            // his duplicate: it is he who counts (0.88.0)
			}
			bool mini = t < CogpunkSets.Miniboss.Length && CogpunkSets.Miniboss[t];
			return npc.boss || mini ? t : 0;
		}

		/// <summary>The server (or singleplayer): notes events already finished when the world loads (no points), then pays for
		/// new ones as they finish.</summary>
		public override void PostUpdateWorld() {
			if (Main.GameUpdateCount % PollInterval != 0) {
				return;
			}
			bool first = !noted;
			noted = true;
			for (int k = 0; k < VanillaEvents.Length; k++) {
				if (VanillaDone(k)) {
					Pay(KnowledgeTasks.Event(VanillaEvents[k]), k, first);
				}
			}
			IReadOnlyList<CogpunkInvasion> invasions = CogpunkInvasion.All;
			for (int k = 0; k < invasions.Count && InvasionBase + k < 256; k++) {
				if (invasions[k].Downed) {
					Pay(KnowledgeTasks.Event(invasions[k].Name), InvasionBase + k, first);
				}
			}
			// user,: vanilla counts the altars smashed in the world (decompiled WorldGen.SmashAltar: altarCount++, server
			// or singleplayer only; saved with the world), so the first one this world sees pays every player; a world
			// that smashed some before pays nothing
			if (WorldGen.altarCount > 0 && paid.Count < MaxSaved && paid.Add(KnowledgeTasks.DemonAltar) && !first) {
				ResearchGrantPacket.ToAll(ResearchGrantPacket.Kind.DemonAltar, 0);
			}
			if (WorldGen.shadowOrbSmashed) {
				if (!orbSeen) {
					orbSeen = true;
					if (!first && Main.netMode == NetmodeID.Server) {
						NetMessage.SendData(MessageID.WorldData);
					}
				}
				if (paid.Count < MaxSaved && paid.Add(KnowledgeTasks.EvilHeart) && !first) {
					ResearchGrantPacket.ToAll(ResearchGrantPacket.Kind.EvilHeart, 0);
				}
			}
			CheckTownArrivals(first);
			if (!GhedalariInvited) {
				foreach (Player player in Main.ActivePlayers) {
					if (player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.WhoIsHe)) {
						SetFlag(ghedalariFlag);                      // "Who is he?" researched: he may come (Town.Friendobo)
						break;
					}
				}
			}
			if (!BrokerInvited) {
				foreach (Player player in Main.ActivePlayers) {
					if (player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.WerewolfOfWallstreet)) {
						SetFlag(brokerFlag);                         // Werewolf of Wallstreet researched: the Broker may come (Town.Broker)
						break;
					}
				}
			}
			if (!ConsumerismActive) {
				foreach (Player player in Main.ActivePlayers) {
					if (player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.Consumerism)) {
						SetFlag(consumerismFlag);                    // Consumerism researched: items stock the Merchant
						break;
					}
				}
			}
		}

		/// <summary>
		/// The server (or singleplayer), every poll: town NPCs of a kind this world has never had. The kinds living
		/// here when the world loads are noted without pay (older worlds' townsfolk); after that each new kind pays
		/// every player in the world once as it moves in (each character keeps that kind's task once, so another world
		/// can't pay it again); a respawn is a kind already noted, so killing one to bring it back pays nothing.
		/// Bounded: the active NPCs once a second.
		/// </summary>
		private static void CheckTownArrivals(bool first) {
			foreach (NPC npc in Main.ActiveNPCs) {
				int t = npc.type;
				if (t <= 0 || t >= townSeen.Length || townSeen[t] || !IsResident(npc)) {
					continue;
				}
				townSeen[t] = true;
				if (!first) {
					ResearchGrantPacket.ToAll(ResearchGrantPacket.Kind.NewTownNPC, t);
				}
			}
		}

		private static bool VanillaDone(int k) => k switch {
			0 => NPC.downedGoblins,
			1 => NPC.downedFrost,
			2 => NPC.downedPirates,
			3 => NPC.downedMartians,
			4 => DD2Event.DownedInvasionT1,
			5 => DD2Event.DownedInvasionT2,
			6 => DD2Event.DownedInvasionT3,
			7 => Main.pumpkinMoon && NPC.waveNumber >= PumpkinMoonLastWave,
			8 => Main.snowMoon && NPC.waveNumber >= FrostMoonLastWave,
			_ => false,
		};

		private static void Pay(string key, int eventId, bool silently) {
			if (paid.Count >= MaxSaved || !paid.Add(key) || silently) {
				return;
			}
			ResearchGrantPacket.ToAll(ResearchGrantPacket.Kind.Event, eventId);
		}

		/// <summary>An event's saved name and its reason line, from its packet id (any side).</summary>
		public static bool EventName(int id, out string name, out string reason) {
			name = null;
			reason = null;
			if (id >= 0 && id < VanillaEvents.Length) {
				name = VanillaEvents[id];
				reason = KnowledgeTasks.EventReason(name);
				return true;
			}
			int k = id - InvasionBase;
			IReadOnlyList<CogpunkInvasion> invasions = CogpunkInvasion.All;
			if (k >= 0 && k < invasions.Count) {
				name = invasions[k].Name;
				reason = Terraria.Localization.Language.GetTextValue("Mods.Cogpunk.Research.Tasks.Event", invasions[k].DisplayName?.Value ?? name);
				return true;
			}
			return false;
		}
	}

	/// <summary>
	/// A knowledge task done (server -> one client or all): which kind and its argument (the boss's NPC type, the
	/// event's id). Each client grants its own player (<see cref="ResearchPlayer.Grant(string, string, int)"/>). In
	/// singleplayer it is applied at once. A kind byte and an int; the NPC type and event id are validated on
	/// receipt.
	/// </summary>
	public sealed class ResearchGrantPacket : CogpunkPacket
	{
		/// <summary>0.64.0: the Coghawk's kill no longer pays (user: "killing a coghawk should not rewarda knowledge point anymore");
		/// its slot is the Crystal Lizard's now, and the Nymph's comes last.</summary>
		public enum Kind : byte { Boss, Event, PinkSlime, Gnome, DemonAltar, EvilHeart, NewTownNPC, Driller, CrystalLizard, Elite = 10, CogCultist, Nymph }

		/// <summary>The server (or singleplayer): every player in the world.</summary>
		public static void ToAll(Kind kind, int arg) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				Apply(kind, arg);
				return;
			}
			if (Main.netMode == NetmodeID.Server) {
				ModContent.GetInstance<ResearchGrantPacket>().Send(kind, arg, -1);
			}
		}

		/// <summary>The server (or singleplayer): one player (a kill of theirs).</summary>
		public static void ToPlayer(int player, Kind kind, int arg = 0) {
			if (player < 0 || player >= Main.maxPlayers || !Main.player[player].active) {
				return;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				if (player == Main.myPlayer) {
					Apply(kind, arg);
				}
				return;
			}
			if (Main.netMode == NetmodeID.Server) {
				ModContent.GetInstance<ResearchGrantPacket>().Send(kind, arg, player);
			}
		}

		private void Send(Kind kind, int arg, int toClient) {
			ModPacket packet = Begin();
			packet.Write((byte)kind);
			packet.Write(arg);
			packet.Send(toClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			Kind kind = (Kind)reader.ReadByte();
			int arg = reader.ReadInt32();
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;                                          // the server sends these; it never takes them
			}
			Apply(kind, arg);
		}

		private static void Apply(Kind kind, int arg) {
			if (Main.dedServ || Main.myPlayer < 0 || Main.myPlayer >= Main.maxPlayers) {
				return;
			}
			Player me = Main.LocalPlayer;
			if (me == null || !me.active) {
				return;
			}
			ResearchPlayer r = me.GetModPlayer<ResearchPlayer>();
			switch (kind) {
				case Kind.Boss:
					if (arg > NPCID.None && arg < NPCLoader.NPCCount) {
						r.Grant(KnowledgeTasks.Boss(arg), KnowledgeTasks.BossReason(arg));
					}
					break;
				case Kind.Event:
					if (ResearchWorld.EventName(arg, out string name, out string reason)) {
						r.Grant(KnowledgeTasks.Event(name), reason);
					}
					break;
				case Kind.PinkSlime:
					r.Grant(KnowledgeTasks.PinkSlime);
					break;
				case Kind.Gnome:
					r.Grant(KnowledgeTasks.Gnome);
					break;
				case Kind.DemonAltar:
					r.Grant(KnowledgeTasks.DemonAltar);
					break;
				case Kind.EvilHeart:
					r.Grant(KnowledgeTasks.EvilHeart);
					break;
				case Kind.NewTownNPC:
					if (arg > NPCID.None && arg < NPCLoader.NPCCount) {
						string key = KnowledgeTasks.TownNPC(arg);
						if (!r.Earned(key)) {
							r.Grant(key, Language.GetTextValue("Mods.Cogpunk.Research.Tasks.NewTownNPCWho", Lang.GetNPCNameValue(arg)));
						}
					}
					break;
				case Kind.Driller:
					r.Grant(KnowledgeTasks.Driller);
					break;
				case Kind.CrystalLizard:
					r.Grant(KnowledgeTasks.CrystalLizard);
					break;
				case Kind.Nymph:
					r.Grant(KnowledgeTasks.Nymph);
					break;
				case Kind.Elite:
					if (arg is >= (int)EliteTier.Bronze and <= (int)EliteTier.Infernal) {
						r.Grant(KnowledgeTasks.Elite((EliteTier)arg));
					}
					break;
				case Kind.CogCultist:
					r.DiscoverCogCultist();
					break;
			}
		}
	}

	/// <summary>
	/// A client's player touched a Fundamental Stone (client -> server; no payload): the server sets <see
	/// cref="ResearchWorld.StoneTouched"/> (once; later ones are ignored). Only from an active player.
	/// </summary>
	public sealed class StoneTouchedPacket : CogpunkPacket
	{
		public void Send() {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;
			}
			Begin().Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active) {
				return;
			}
			ResearchWorld.SetFlag(ResearchWorld.StoneTouchedFlagIndex);
		}
	}

	/// <summary>
	/// A client's player has had a crafting table: the server sets <see cref="ResearchWorld.WorkBench"/> (once;
	/// later ones are ignored). Only from an active player.
	/// </summary>
	public sealed class WorkBenchPacket : CogpunkPacket
	{
		public void Send() {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				return;
			}
			Begin().Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active) {
				return;
			}
			ResearchWorld.SetFlag(ResearchWorld.WorkBenchFlagIndex);
		}
	}

	/// <summary>Legacy gem staff report. Kept so its existing packet ID stays reserved.</summary>
	public sealed class GemStaffsPacket : CogpunkPacket
	{
		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active) {
				return;
			}
			ResearchWorld.SetAllGemStaffs();
		}
	}

	/// <summary>
	/// A player's unlocked research nodes (client -> server for its own player; server -> the other clients), as
	/// bits: a count byte and that many bytes (at most <see cref="ResearchNodes.MaxNodes"/> / 8).
	/// The high bit of the count carries the player's evil spread opt-out.
	/// </summary>
	public sealed class ResearchSyncPacket : CogpunkPacket
	{
		private const int SpreadOptOut = 0x80;

		public void Send(int player, byte[] mask, bool slowEvilSpread, int toClient = -1, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			int n = Math.Min(mask.Length, ResearchNodes.MaxNodes / 8);
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write((byte)(n | (slowEvilSpread ? 0 : SpreadOptOut)));
			packet.Write(mask, 0, n);
			packet.Send(toClient, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte();
			int header = reader.ReadByte();
			int n = header & ~SpreadOptOut;
			bool slowEvilSpread = (header & SpreadOptOut) == 0;
			byte[] mask = reader.ReadBytes(n);
			if (mask.Length != n || n > ResearchNodes.MaxNodes / 8) {
				return;
			}
			// A client speaks only for its own player, and is heard while it is still joining (0.22.0: the join-time sync
			// arrives before vanilla activates the player; dropping it left the server without the bits after a rejoin,
			// so Rest in Peace's server-side tombstone check failed: Core/Networking/PlayerStateSync).
			if (!Core.Networking.PlayerStateSync.TryAccept(player, sender, out Player p)) {
				return;
			}
			p.GetModPlayer<ResearchPlayer>().ApplyMask(mask, slowEvilSpread);
			if (Core.Networking.PlayerStateSync.ShouldRelay(p)) {
				Send(player, mask, slowEvilSpread, -1, sender);   // tell everyone else
			}
		}
	}

	/// <summary>
	/// Kills that count for research (the server or singleplayer, where loot and <c>OnKill</c> run): a boss or
	/// mini-boss's first defeat in the world (<see cref="ResearchWorld"/>), and (Pinky, <c>NPCID.Pinky</c>) or "a
	/// gnome" (<c>NPCID.Gnome</c>) for the player who killed it (vanilla's <c>lastInteraction</c>).
	/// </summary>
	public sealed class ResearchGlobalNPC : GlobalNPC
	{
		/// <summary>Only bosses, mini-boss parts and the enemy types with individual research rewards.</summary>
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) {
			if (!lateInstantiation) {
				return false;
			}
			int t = entity.type;
			return entity.boss || t == NPCID.BlueSlime || t == NPCID.Gnome
				|| entity.ModNPC is CogCultistVariant or CogCultist
				|| (t > NPCID.None && t < CogpunkSets.Miniboss.Length && CogpunkSets.Miniboss[t])
				|| (t > NPCID.None && t < NPCID.Sets.ShouldBeCountedAsBoss.Length && NPCID.Sets.ShouldBeCountedAsBoss[t])
				|| t == NPCID.EaterofWorldsHead || t == NPCID.EaterofWorldsBody || t == NPCID.EaterofWorldsTail
				|| t == NPCID.Retinazer || t == NPCID.Spazmatism || t == NPCID.MoonLordCore || t == NPCID.GolemHead || t == NPCID.Golem
				|| t == NPCID.MartianSaucerCore || t == NPCID.WallofFlesh
				|| t == ModContent.NPCType<Underground.NPCs.Driller>() || t == ModContent.NPCType<Underground.NPCs.CrystalLizard>()
				|| t == NPCID.Nymph || t == NPCID.LostGirl;
		}

		public override void OnKill(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (CogpunkSets.IsBossOrMiniboss(npc)) {
				ResearchWorld.OnBossKilled(npc);
			}
			if (npc.netID == NPCID.Pinky) {
				ResearchGrantPacket.ToPlayer(npc.lastInteraction, ResearchGrantPacket.Kind.PinkSlime);
			}
			else if (npc.type == NPCID.Gnome) {
				ResearchGrantPacket.ToPlayer(npc.lastInteraction, ResearchGrantPacket.Kind.Gnome);
			}
			else if (!npc.SpawnedFromStatue && npc.type == ModContent.NPCType<Underground.NPCs.Driller>()) {
				ResearchGrantPacket.ToPlayer(npc.lastInteraction, ResearchGrantPacket.Kind.Driller);
			}
			else if (!npc.SpawnedFromStatue && npc.type == ModContent.NPCType<Underground.NPCs.CrystalLizard>()) {
				ResearchGrantPacket.ToPlayer(npc.lastInteraction, ResearchGrantPacket.Kind.CrystalLizard);   // 0.64.0 (user)
			}
			else if (!npc.SpawnedFromStatue && (npc.type == NPCID.Nymph || npc.type == NPCID.LostGirl)) {
				ResearchGrantPacket.ToPlayer(npc.lastInteraction, ResearchGrantPacket.Kind.Nymph);           // 0.64.0 (user)
			}
			else if (npc.ModNPC is CogCultistVariant or CogCultist) {
				ResearchGrantPacket.ToPlayer(npc.lastInteraction, ResearchGrantPacket.Kind.CogCultist);
			}
		}
	}

	/// <summary>
	/// "Mine and Craft": when an ore block drops (the server or singleplayer, vanilla's <c>KillTile</c> drops), the
	/// player nearest to it (who mined it) with the node gets one more of that ore, <see
	/// cref="ResearchNodes.DoubleOreChance"/> of the time. The ore item for each ore block is found once (the item
	/// that places it).
	/// </summary>
	public sealed class ResearchGlobalTile : GlobalTile
	{
		private static int[] oreItemOfTile;

		/// <summary>Once content is set up (<see cref="ResearchNodes"/>): each ore block's item.</summary>
		public static void BuildOreTable() {
			oreItemOfTile = new int[TileLoader.TileCount];
			for (int type = 1; type < ItemLoader.ItemCount; type++) {
				if (!ContentSamples.ItemsByType.TryGetValue(type, out Item sample)) {
					continue;
				}
				int t = sample.createTile;
				if (t >= 0 && t < oreItemOfTile.Length && t < TileID.Sets.Ore.Length && TileID.Sets.Ore[t] && oreItemOfTile[t] == 0) {
					oreItemOfTile[t] = type;
				}
			}
		}

		public override void Unload() {
			oreItemOfTile = null;
		}

		public override void Drop(int i, int j, int type) {
			if (Main.netMode == NetmodeID.MultiplayerClient || oreItemOfTile == null || type < 0 || type >= oreItemOfTile.Length
				|| oreItemOfTile[type] <= 0) {
				return;
			}
			if (PlacedOres.Take(i, j)) {
				return;
			}
			int p = Player.FindClosest(new Microsoft.Xna.Framework.Vector2(i * 16f, j * 16f), 16, 16);
			if (p < 0 || p >= Main.maxPlayers || !Main.player[p].active
				|| !Main.player[p].GetModPlayer<ResearchPlayer>().Has(ResearchNodes.MineAndCraft)) {
				return;
			}
			if (Main.rand.NextFloat() < ResearchNodes.DoubleOreChance) {
				SafeSpawn.TryNewItem(new Terraria.DataStructures.EntitySource_TileBreak(i, j), new Microsoft.Xna.Framework.Rectangle(i * 16, j * 16, 16, 16),
					oreItemOfTile[type], 1, out _);
			}
		}
	}
}
