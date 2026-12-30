using System;
using System.IO;
using Cogpunk.Content.Gems.Buffs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Gems
{
	/// <summary>
	/// The jade curse.
	/// <para>The hit is the bolt's owner's; the server (or singleplayer) counts the stacks (<see
	/// cref="JadeCursePacket"/> from a client), adds the buffs (vanilla syncs NPC buffs from the server, decompiled
	/// <c>NPC.AddBuff</c>/<c>DelBuff</c>: message 54) and sends the stack count to the clients, so every side skips
	/// the same share of ticks and freezes the same NPCs.</para>
	/// </summary>
	public sealed class JadeCurseNPC : GlobalNPC
	{
		public const int CurseTicks = 300;
		public const int Stacks = 3, BossStacks = 6;
		public const int PetrifyTicks = 120;
		public const int WardTicks = 600;
		public const int BossPetrifyLimit = 5;
		public const int BossWardTicks = 15 * 60, BossWardStepTicks = 5 * 60;
		public const float SlowPerStack = 0.05f;
		public const float RequestRange = 3000f;      // a client may curse only NPCs this near its own player
		public static readonly Color Jade = new(96, 214, 150);

		/// <summary>The curse's stacks on this NPC (the root's count for a body in parts; synced from the server).</summary>
		public byte JadeStacks;

		private float skip;
		private bool wasPetrified;
		/// <summary>Clients: how it is seen (<see cref="JadeStoneNPC"/>); the root's for a body in parts.</summary>
		internal JadeLook Look;
		private byte halfHits;                         // the hitter's client: hits of the Jade Cursed Glaives on this enemy (HalfHit)
		private byte thornHalfHits;                    // Jade Infused Thorns uses a separate pair of hits
		private Rectangle petrifyFrame;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.townNPC;

		public override void OnSpawn(NPC npc, IEntitySource source) {
			JadeCurseFights.ResetSlot(npc.whoAmI);
		}

		/// <summary>The NPC a part belongs to (itself unless it is a linked part of a living whole).</summary>
		public static NPC Root(NPC npc) {
			int root = npc.realLife;
			return root >= 0 && root < Main.maxNPCs && Main.npc[root].active ? Main.npc[root] : npc;
		}

		public static bool Petrified(NPC npc) => npc.HasBuff(ModContent.BuffType<JadePetrified>()) || Root(npc).HasBuff(ModContent.BuffType<JadePetrified>());

		/// <summary>Under the jade curse (0.36.0, the Jade Demon Glaive's share): a stack on the body's root, the curse's buff, or
		/// turned to jade. Every side: the buffs and the stacks are synced from the server.</summary>
		public static bool Cursed(NPC npc) {
			NPC root = Root(npc);
			return (root.TryGetGlobalNPC(out JadeCurseNPC jade) && jade.JadeStacks > 0) || root.HasBuff(ModContent.BuffType<JadeCurse>())
				|| Petrified(npc);
		}

		/// <summary>The bolt's owner, as it hits: the server counts it (directly in singleplayer).</summary>
		public static void Hit(NPC npc) {
			if (npc == null || !npc.active) {
				return;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				Apply(npc);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<JadeCursePacket>().SendHit(npc.whoAmI);
			}
		}

		/// <summary>
		/// Every second hit on the same enemy (the root of a body in parts) lays a stack (<see cref="Hit"/>).
		/// Each attacker tracks their own hits, with separate counters for Jade Cursed Glaives and Jade Infused Thorns.
		/// </summary>
		public static void HalfHit(NPC npc, bool fromThorns = false) {
			if (npc == null || !npc.active || !Root(npc).TryGetGlobalNPC(out JadeCurseNPC jade)) {
				return;
			}
			ref byte half = ref (fromThorns ? ref jade.thornHalfHits : ref jade.halfHits);
			if (++half < 2) {
				return;
			}
			half = 0;
			Hit(npc);
		}

		/// <summary>Server or singleplayer: one stack on the root; at its count, the whole body turns to jade and is warded.</summary>
		public static void Apply(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			NPC root = Root(npc);
			int curse = ModContent.BuffType<JadeCurse>(), stone = ModContent.BuffType<JadePetrified>(), ward = ModContent.BuffType<JadeWard>();
			if (!root.active || root.buffImmune[curse] || root.buffImmune[stone] || root.HasBuff(ward) || root.HasBuff(stone)
				|| !root.TryGetGlobalNPC(out JadeCurseNPC jade)) {
				return;
			}
			bool boss = CogpunkSets.IsBossOrMiniboss(root);
			ref JadeCurseFights.BossWard fight = ref JadeCurseFights.For(root);
			if (boss && fight.BlocksCurse(Main.GameUpdateCount)) {
				return;
			}
			int need = boss ? BossStacks : Stacks;
			jade.JadeStacks = (byte)Math.Min(byte.MaxValue, jade.JadeStacks + 1);
			if (jade.JadeStacks >= need) {
				jade.JadeStacks = 0;
				int index = root.FindBuffIndex(curse);
				if (index >= 0) {
					root.DelBuff(index);                         // synced (message 54) on the server
				}
				root.AddBuff(stone, PetrifyTicks, quiet: true);
				if (root.HasBuff(stone)) {
					int wardTime = boss ? fight.RecordPetrification(Main.GameUpdateCount) : WardTicks;
					Turn(root, stone, ward, wardTime);
				}
			}
			else {
				root.AddBuff(curse, CurseTicks, quiet: true);
			}
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.NPCBuffs, number: root.whoAmI);
				ModContent.GetInstance<JadeCursePacket>().SendStacks(root.whoAmI, jade.JadeStacks);
			}
		}

		/// <summary>
		/// Server or singleplayer: the Jade Nova (0.34.0, user: "instantly petrifiyng enemies and bosses (bypasses petrification
		/// cooldown)"): the whole body turns to jade now, whatever its stacks, its ward (the curse's own, broken first) or a boss's
		/// fight ward; then warded as by any petrification (a boss's counts towards its limit, <see cref="JadeCurseFights"/>).
		/// What is immune to the jade stays immune, and a body already of jade is left as it is (one count per body, however many
		/// of its parts the burst reaches). Synced as <see cref="Apply"/> syncs.
		/// </summary>
		public static void ForcePetrify(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || npc == null || !npc.active) {
				return;
			}
			NPC root = Root(npc);
			int curse = ModContent.BuffType<JadeCurse>(), stone = ModContent.BuffType<JadePetrified>(), ward = ModContent.BuffType<JadeWard>();
			if (!root.active || root.buffImmune[stone] || root.HasBuff(stone) || !root.TryGetGlobalNPC(out JadeCurseNPC jade)) {
				return;
			}
			int index = root.FindBuffIndex(ward);
			if (index >= 0) {
				root.DelBuff(index);                             // the nova breaks the ward
			}
			index = root.FindBuffIndex(curse);
			if (index >= 0) {
				root.DelBuff(index);
			}
			jade.JadeStacks = 0;
			root.AddBuff(stone, PetrifyTicks, quiet: true);
			if (root.HasBuff(stone)) {
				int wardTime = CogpunkSets.IsBossOrMiniboss(root) ? JadeCurseFights.For(root).RecordPetrification(Main.GameUpdateCount) : WardTicks;
				Turn(root, stone, ward, wardTime);
			}
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.NPCBuffs, number: root.whoAmI);
				ModContent.GetInstance<JadeCursePacket>().SendStacks(root.whoAmI, jade.JadeStacks);
			}
		}

		/// <summary>The root has turned to jade. Apply its ward and freeze and ward its linked parts.</summary>
		private static void Turn(NPC root, int stone, int ward, int wardTime) {
			if (wardTime > 0) {
				root.AddBuff(ward, wardTime, quiet: true);
			}
			foreach (NPC part in Main.ActiveNPCs) {
				if (part.whoAmI != root.whoAmI && part.realLife == root.whoAmI) {
					part.AddBuff(stone, PetrifyTicks, quiet: true);
					if (wardTime > 0) {
						part.AddBuff(ward, wardTime, quiet: true);
					}
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendData(MessageID.NPCBuffs, number: part.whoAmI);
					}
				}
			}
		}

		/// <summary>Every side: turned to jade it does nothing (it falls if it walks); cursed, its AI skips
		/// <see cref="SlowPerStack"/> of its ticks a stack.</summary>
		public override bool PreAI(NPC npc) {
			if (Petrified(npc)) {
				npc.velocity.X = 0f;
				if (npc.noGravity) {
					npc.velocity.Y = 0f;
				}
				return false;
			}
			NPC root = Root(npc);
			byte stacks = root.TryGetGlobalNPC(out JadeCurseNPC jade) ? jade.JadeStacks : (byte)0;
			if (stacks == 0) {
				skip = 0f;
				return true;
			}
			skip += SlowPerStack * stacks;
			if (skip >= 1f) {
				skip -= 1f;
				return false;
			}
			return true;
		}

		/// <summary>Every side: the stacks go when the curse runs out; clients mark the turn to jade and back.</summary>
		public override void PostAI(NPC npc) {
			if (JadeStacks > 0 && !npc.HasBuff(ModContent.BuffType<JadeCurse>())) {
				JadeStacks = 0;
			}
			bool stone = Petrified(npc);
			if (stone != wasPetrified) {
				wasPetrified = stone;
				if (stone) {
					petrifyFrame = npc.frame;
				}
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item27 with { Pitch = stone ? -0.5f : 0.1f, Volume = 0.8f }, npc.Center);
					if (stone && npc.whoAmI == Root(npc).whoAmI) {
						SoundEngine.PlaySound(SoundID.DD2_MonkStaffGroundImpact with { Pitch = 0.45f, Volume = 0.7f, MaxInstances = 3 }, npc.Center);      // the seal comes down
					}
					Shards(npc, stone ? 10 : 12);
					if (!stone) {
						JadeStoneArt.Shatter(npc.Hitbox, npc.velocity);
					}
				}
			}
			if (!Main.dedServ) {
				int buff = stone ? npc.FindBuffIndex(ModContent.BuffType<JadePetrified>()) : -1;
				Look.Tick(JadeStacks / (float)(CogpunkSets.IsBossOrMiniboss(npc) ? BossStacks : Stacks), stone, buff >= 0 ? npc.buffTime[buff] : 0);
				if (Look.Shows) {
					Lighting.AddLight(npc.Center, 0.05f + 0.10f * Look.Amount, 0.20f + 0.34f * Look.Amount, 0.12f + 0.22f * Look.Amount);
				}
			}
		}

		/// <summary>Clients: killed as a statue, it breaks as one.</summary>
		public override void HitEffect(NPC npc, NPC.HitInfo hit) {
			if (!Main.dedServ && npc.life <= 0 && Look.Age >= 0) {
				Look.Clear();
				JadeStoneArt.Shatter(npc.Hitbox, npc.velocity);
			}
		}

		/// <summary>Frozen in place: the frame it was turned to jade in (vanilla's animation runs before this).</summary>
		public override void FindFrame(NPC npc, int frameHeight) {
			if (wasPetrified && petrifyFrame.Height > 0) {
				npc.frame = petrifyFrame;
			}
		}

		public override bool CanHitPlayer(NPC npc, Player target, ref int cooldownSlot) => !Petrified(npc);

		/// <summary>Clients: without the shader (or with too many already drawn through it, <see cref="JadeStoneArt.Room"/>) green all over while turned to stone; a jade mote now and then for each stack.</summary>
		public override void DrawEffects(NPC npc, ref Color drawColor) {
			if (Petrified(npc)) {
				if (JadeStoneArt.Room) {
					return;
				}
				float light = (drawColor.R + drawColor.G + drawColor.B) / (3f * 255f);
				drawColor = new Color((int)(Jade.R * (0.35f + 0.65f * light)), (int)(Jade.G * (0.35f + 0.65f * light)),
					(int)(Jade.B * (0.35f + 0.65f * light)), drawColor.A);
				return;
			}
			byte stacks = Root(npc).TryGetGlobalNPC(out JadeCurseNPC jade) ? jade.JadeStacks : (byte)0;
			if (stacks > 0 && Main.rand.NextBool(Math.Max(2, 14 - stacks * 3)) && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(npc.position, npc.width, npc.height, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = new Vector2(0f, -0.6f);
					d.scale = 0.8f;
				}
			}
		}

		private static void Shards(NPC npc, int count) {
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int i = 0; i < count; i++) {
				if (SafeSpawn.TryNewDust(npc.position, npc.width, npc.height, DustID.GemEmerald, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3f, 3f);
					d.noGravity = Main.rand.NextBool();
					d.scale = 1.2f;
				}
			}
		}
	}

	/// <summary>Server-side ward history. NPC slots survive a vanilla phase transform and reset when reused for a spawn.</summary>
	internal sealed class JadeCurseFights : ModSystem
	{
		internal struct BossWard
		{
			internal int Petrifications { get; private set; }
			private ulong blockedUntil;

			internal readonly bool BlocksCurse(ulong tick) =>
				Petrifications >= JadeCurseNPC.BossPetrifyLimit || tick < blockedUntil;

			internal int RecordPetrification(ulong tick) {
				Petrifications++;
				if (Petrifications >= JadeCurseNPC.BossPetrifyLimit) {
					return 0;    // the fifth petrification ends any further applications for this fight
				}
				int wardTime = JadeCurseNPC.PetrifyTicks + JadeCurseNPC.BossWardTicks
					+ (Petrifications - 1) * JadeCurseNPC.BossWardStepTicks;
				blockedUntil = tick + (ulong)wardTime;
				return wardTime;
			}
		}

		private static readonly BossWard[] slots = new BossWard[Main.maxNPCs];
		private static BossWard eater, twins;

		private static bool IsEater(int type) => type is NPCID.EaterofWorldsHead or NPCID.EaterofWorldsBody or NPCID.EaterofWorldsTail;
		private static bool IsTwin(int type) => type is NPCID.Retinazer or NPCID.Spazmatism;

		internal static ref BossWard For(NPC root) {
			// These encounters have separate NPCs and the Eater can split into new heads during the fight.
			if (IsEater(root.type)) {
				return ref eater;
			}
			if (IsTwin(root.type)) {
				return ref twins;
			}
			return ref slots[root.whoAmI];
		}

		internal static void ResetSlot(int index) {
			if ((uint)index < slots.Length) {
				slots[index] = default;
			}
		}

		public override void ClearWorld() {
			Array.Clear(slots);
			eater = twins = default;
		}

		public override void PostUpdateNPCs() {
			bool checkEater = eater.Petrifications > 0, checkTwins = twins.Petrifications > 0;
			if (Main.netMode == NetmodeID.MultiplayerClient || !(checkEater || checkTwins)) {
				return;
			}
			foreach (NPC npc in Main.ActiveNPCs) {
				checkEater &= !IsEater(npc.type);
				checkTwins &= !IsTwin(npc.type);
				if (!checkEater && !checkTwins) {
					return;
				}
			}
			if (checkEater) {
				eater = default;
			}
			if (checkTwins) {
				twins = default;
			}
		}
	}

	/// <summary>The jade curse's network messages: client -> server, (a short and a byte).</summary>
	public sealed class JadeCursePacket : CogpunkPacket
	{
		private const byte Hit = 0, Stacks = 1;

		public void SendHit(int npc) {
			ModPacket packet = Begin();
			packet.Write(Hit);
			packet.Write((short)npc);
			packet.Send();
		}

		public void SendStacks(int npc, byte stacks) {
			ModPacket packet = Begin();
			packet.Write(Stacks);
			packet.Write((short)npc);
			packet.Write(stacks);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			byte kind = reader.ReadByte();
			int index = reader.ReadInt16();
			byte stacks = kind == Stacks ? reader.ReadByte() : (byte)0;
			if (index < 0 || index >= Main.maxNPCs || !Main.npc[index].active) {
				return;
			}
			NPC npc = Main.npc[index];
			if (kind == Hit && Main.netMode == NetmodeID.Server) {
				if (sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active
					|| Vector2.DistanceSquared(Main.player[sender].Center, npc.Center) > JadeCurseNPC.RequestRange * JadeCurseNPC.RequestRange) {
					return;
				}
				JadeCurseNPC.Apply(npc);
			}
			else if (kind == Stacks && Main.netMode == NetmodeID.MultiplayerClient && npc.TryGetGlobalNPC(out JadeCurseNPC jade)) {
				jade.JadeStacks = stacks;
			}
		}
	}
}
