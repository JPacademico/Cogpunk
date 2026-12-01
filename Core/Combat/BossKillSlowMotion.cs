using System.IO;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Every lethal hit on a boss (the blow that kills it) triggers 1 full second (<see cref="Ticks"/> = 60 ticks)
	/// of Cogpunk's smooth slow-motion effect around the fight.
	/// <list type="bullet">
	/// <item><b>Cogpunk <see cref="BossNPC"/> bosses</b>: triggered in <see cref="BossNPC.CheckDead"/> at the exact
	/// tick the player's killing blow lands and begins the death cinematic (rather than waiting until the cinematic
	/// ends).</item>
	/// <item><b>Vanilla &amp; non-<see cref="BossNPC"/> bosses</b>: triggered by <see cref="BossKillNPC"/> when the
	/// lethal strike kills the boss (including Moon Lord Core's lethal hit before its death drama and Eater of
	/// Worlds' final remaining segment).</item>
	/// </list>
	/// </summary>
	public static class BossKillSlowMotion
	{
		public const int Ticks = 60;

		public static void OnBossLethalHit(Vector2 at) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (!float.IsFinite(at.X) || !float.IsFinite(at.Y)) {
				return;
			}
			Begin(at);
			if (Main.netMode == NetmodeID.Server) {
				ModContent.GetInstance<BossKillSlowMotionPacket>().Send(at);
			}
		}

		internal static void Begin(Vector2 at) {
			if (!SlowMotion.ForceZone(at, CritKillSlowMotion.ZoneHalf, Ticks)) {
				return;
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -1f, Volume = 0.6f, MaxInstances = 2 }, at);
			}
		}

		internal static bool IsEaterSegment(int type) {
			return type == NPCID.EaterofWorldsHead || type == NPCID.EaterofWorldsBody || type == NPCID.EaterofWorldsTail;
		}

		internal static bool AnyOtherEaterSegmentAlive(int dyingWhoAmI) {
			foreach (NPC other in Main.ActiveNPCs) {
				if (other.whoAmI != dyingWhoAmI && other.life > 0 && IsEaterSegment(other.type)) {
					return true;
				}
			}
			return false;
		}
	}

	/// <summary>Detects the killing blow on vanilla and non-<see cref="BossNPC"/> bosses on the server/singleplayer.</summary>
	public sealed class BossKillNPC : GlobalNPC
	{
		private bool lethalStrike;
		private bool alreadyTriggered;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) {
			if (!lateInstantiation || entity.friendly || entity.ModNPC is BossNPC) {
				return false;
			}
			return entity.boss || BossKillSlowMotion.IsEaterSegment(entity.type);
		}

		public override void HitEffect(NPC npc, NPC.HitInfo hit) {
			if (Main.netMode == NetmodeID.MultiplayerClient || hit.InstantKill || alreadyTriggered) {
				return;
			}

			// Moon Lord Core enters its death drama (ai[0] = 2f) inside vanilla checkDead() before NPCLoader.CheckDead runs
			if (npc.type == NPCID.MoonLordCore && npc.life <= 0 && npc.ai[0] != 2f) {
				alreadyTriggered = true;
				BossKillSlowMotion.OnBossLethalHit(npc.Center);
				return;
			}

			NPC root = npc.realLife >= 0 && npc.realLife < Main.maxNPCs && Main.npc[npc.realLife].active ? Main.npc[npc.realLife] : npc;
			if (root.life <= 0 && root.TryGetGlobalNPC(out BossKillNPC mark)) {
				mark.lethalStrike = true;
			}
		}

		public override void OnKill(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !lethalStrike || alreadyTriggered) {
				return;
			}
			lethalStrike = false;

			if (BossKillSlowMotion.IsEaterSegment(npc.type)) {
				if (BossKillSlowMotion.AnyOtherEaterSegmentAlive(npc.whoAmI)) {
					return;
				}
			}
			else if (!npc.boss) {
				return;
			}

			alreadyTriggered = true;
			BossKillSlowMotion.OnBossLethalHit(npc.Center);
		}
	}

	/// <summary>Broadcasts a boss-lethal-hit 1-second slow motion from server to all clients.</summary>
	public sealed class BossKillSlowMotionPacket : CogpunkPacket
	{
		public void Send(Vector2 at) {
			if (Main.netMode != NetmodeID.Server) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write(at.X);
			packet.Write(at.Y);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			float x = reader.ReadSingle();
			float y = reader.ReadSingle();
			if (Main.netMode != NetmodeID.MultiplayerClient || !float.IsFinite(x) || !float.IsFinite(y)) {
				return;
			}
			if (x < 0f || y < 0f || x > Main.maxTilesX * 16f || y > Main.maxTilesY * 16f) {
				return;
			}
			BossKillSlowMotion.Begin(new Vector2(x, y));
		}
	}
}
