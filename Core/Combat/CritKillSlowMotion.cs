using System;
using System.IO;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// A crit kill slows time around it.
	/// <para>Decided by the server alone: every client's strike reaches the server with its crit flag
	/// (decompiled <c>MessageBuffer</c> case 28 reads <c>HitInfo.Crit</c> and calls <c>StrikeNPC(hit, fromNet:
	/// true)</c>, which runs <c>HitEffect(hit)</c> and then <c>checkDead</c>), so the server marks the crit kill in
	/// <see cref="CritKillNPC.HitEffect"/>, confirms it in <c>OnKill</c> (the NPC really died: a boss that refuses
	/// its death never counts), checks the setting and the world's cooldown, starts its own zone and sends one <see
	/// cref="CritSlowMotionPacket"/> (the spot) to every client, which starts the same zone.</para>
	/// <para>The kill's burst: the packet also carries the blow's direction (from the killer to the enemy), what the enemy
	/// bleeds, its size and colour, and every client throws <see cref="KillSplatter"/> as the slow motion starts.</para>
	/// </summary>
	public sealed class CritKillSlowMotion : ModSystem
	{
		public const int Ticks = 42;

		public const int CooldownTicks = 12 * 60;

		/// <summary>Half of 1.5 x (1920 x 1200), world px.</summary>
		public static readonly Vector2 ZoneHalf = new(1920f * 1.5f / 2f, 1200f * 1.5f / 2f);

		private static int cooldown;                                    // the server's: ticks until the next may start

		/// <summary>An enemy whose crit kill counts (type-level tests; <c>SpawnedFromStatue</c> is checked at the kill).</summary>
		public static bool Counts(NPC npc) {
			return npc != null && !npc.boss && !npc.friendly && !npc.townNPC && !npc.CountsAsACritter && !npc.immortal && npc.lifeMax > 5
				&& !npc.ExcludedFromDeathTally();
		}

		/// <summary>The server (or singleplayer): <paramref name="killer"/>'s crit just killed <paramref name="npc"/>, the last blow
		/// thrown towards <paramref name="hitDirection"/> (1 right, -1 left).</summary>
		public static void OnCritKill(NPC npc, int killer, int hitDirection) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !CogpunkServerConfig.CritSlowMotionOn) {
				return;
			}
			if (killer < 0 || killer >= Main.maxPlayers || !Main.player[killer].active || cooldown > 0) {
				return;
			}
			Vector2 at = npc.Center;
			if (!float.IsFinite(at.X) || !float.IsFinite(at.Y)) {
				return;
			}
			cooldown = CooldownTicks;
			Vector2 blow = (at - Main.player[killer].Center).SafeNormalize(new Vector2(hitDirection == -1 ? -1f : 1f, 0f));
			float angle = blow.ToRotation();
			KillSplatter.Kind kind = KillSplatter.KindOf(npc);
			byte size = (byte)Math.Clamp(Math.Max(npc.width, npc.height), 1, 255);
			Color tint = npc.color;
			Begin(at, angle, kind, size, tint);
			if (Main.netMode == NetmodeID.Server) {
				ModContent.GetInstance<CritSlowMotionPacket>().Send(at, angle, kind, size, tint);
			}
		}

		/// <summary>Every side: the zone, and on clients a deep chime at the spot (a mana chime two octaves down: time
		/// stretching) and the kill's burst along the blow.</summary>
		internal static void Begin(Vector2 at, float angle, KillSplatter.Kind kind, byte size, Color tint) {
			if (!SlowMotion.StartZone(at, ZoneHalf, Ticks)) {
				return;
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -1f, Volume = 0.45f, MaxInstances = 2 }, at);
				KillSplatter.Burst(at, angle.ToRotationVector2(), kind, size, tint);
			}
		}

		public override void PostUpdateWorld() {
			if (cooldown > 0) {
				cooldown--;
			}
		}

		public override void ClearWorld() {
			cooldown = 0;
		}

		/// <summary>
		/// 0.23.0 (user, 2026-12-07: "when a player is killed during a boss fight it should activate a slowmo (like the crit
		/// kill one, but does not count cooldown)"): triggers the crit-kill slow-motion zone around a player who dies during an
		/// active boss fight, ignoring and leaving untouched the world-wide crit-kill cooldown.
		/// </summary>
		public static void OnPlayerKilledInBossFight(Player dead, int hitDirection) {
			if (dead == null || !CogpunkServerConfig.CritSlowMotionOn) {
				return;
			}
			Vector2 at = dead.Center;
			if (!float.IsFinite(at.X) || !float.IsFinite(at.Y) || !IsBossFightActive(at)) {
				return;
			}
			if (!SlowMotion.ForceZone(at, ZoneHalf, Ticks)) {
				return;
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -1f, Volume = 0.45f, MaxInstances = 2 }, at);
				Vector2 blow = new Vector2(hitDirection == -1 ? -1f : 1f, -0.25f).SafeNormalize(Vector2.UnitX);
				byte size = (byte)Math.Clamp(Math.Max(dead.width, dead.height), 1, 255);
				KillSplatter.Burst(at, blow, KillSplatter.Kind.Flesh, size, Color.White);
			}
		}

		private static bool IsBossFightActive(Vector2 at) {
			if (Templates.BossNPC.IsFightNear(at, Templates.BossNPC.SpawnBlockRange)) {
				return true;
			}
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.life <= 0 || (npc.ModNPC is Templates.BossNPC boss && boss.IsDying)) {
					continue;
				}
				int t = npc.type;
				if (npc.boss
					|| (t > NPCID.None && t < NPCID.Sets.ShouldBeCountedAsBoss.Length && NPCID.Sets.ShouldBeCountedAsBoss[t])
					|| t is NPCID.EaterofWorldsHead or NPCID.EaterofWorldsBody or NPCID.EaterofWorldsTail) {
					return true;
				}
			}
			return false;
		}
	}

	/// <summary>Runs on every side when any player dies (<c>Player.KillMe</c> + message 118), triggering boss-fight death slowmo.</summary>
	public sealed class BossFightDeathSlowMotionPlayer : ModPlayer
	{
		private uint lastSlowMoTick = uint.MaxValue;

		public override void Kill(double damage, int hitDirection, bool pvp, Terraria.DataStructures.PlayerDeathReason damageSource) {
			uint now = Main.GameUpdateCount;
			if (lastSlowMoTick != uint.MaxValue && now - lastSlowMoTick < 5) {
				return;
			}
			lastSlowMoTick = now;
			CritKillSlowMotion.OnPlayerKilledInBossFight(Player, hitDirection);
		}
	}

	/// <summary>Marks a crit kill where the strike is applied for real (the server, or singleplayer) and starts the slow
	/// motion when the enemy dies (<see cref="CritKillSlowMotion"/>).</summary>
	public sealed class CritKillNPC : GlobalNPC
	{
		private bool critKilled;
		private sbyte hitDirection = 1;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && CritKillSlowMotion.Counts(entity);

		public override void HitEffect(NPC npc, NPC.HitInfo hit) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !hit.Crit || hit.InstantKill) {
				return;
			}
			NPC root = npc.realLife >= 0 && npc.realLife < Main.maxNPCs && Main.npc[npc.realLife].active ? Main.npc[npc.realLife] : npc;
			if (root.life <= 0 && root.TryGetGlobalNPC(out CritKillNPC mark)) {
				mark.critKilled = true;
				mark.hitDirection = (sbyte)(hit.HitDirection == -1 ? -1 : 1);
			}
		}

		public override void OnKill(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !critKilled) {
				return;
			}
			critKilled = false;
			if (!npc.SpawnedFromStatue) {
				CritKillSlowMotion.OnCritKill(npc, npc.lastInteraction, hitDirection);
			}
		}
	}

	/// <summary>
	/// A crit kill's slow motion (server -> every client): the spot (two floats), the blow's angle (a float), what the enemy
	/// bleeds (a byte), its size (a byte) and its colour (four bytes). Checked: finite, inside the world, a known kind; only
	/// the server sends it.
	/// </summary>
	public sealed class CritSlowMotionPacket : CogpunkPacket
	{
		public void Send(Vector2 at, float angle, KillSplatter.Kind kind, byte size, Color tint) {
			if (Main.netMode != NetmodeID.Server) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write(at.X);
			packet.Write(at.Y);
			packet.Write(angle);
			packet.Write((byte)kind);
			packet.Write(size);
			packet.Write(tint.PackedValue);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			float x = reader.ReadSingle();
			float y = reader.ReadSingle();
			float angle = reader.ReadSingle();
			byte kind = reader.ReadByte();
			byte size = reader.ReadByte();
			uint packed = reader.ReadUInt32();
			if (Main.netMode != NetmodeID.MultiplayerClient || !float.IsFinite(x) || !float.IsFinite(y)) {
				return;
			}
			if (x < 0f || y < 0f || x > Main.maxTilesX * 16f || y > Main.maxTilesY * 16f) {
				return;
			}
			if (!float.IsFinite(angle)) {
				angle = 0f;
			}
			KillSplatter.Kind k = kind <= (byte)KillSplatter.Kind.Machine ? (KillSplatter.Kind)kind : KillSplatter.Kind.Flesh;
			CritKillSlowMotion.Begin(new Vector2(x, y), angle, k, size, new Color { PackedValue = packed });
		}
	}
}
