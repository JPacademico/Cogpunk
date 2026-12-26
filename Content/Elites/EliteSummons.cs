using System;
using Cogpunk.Content.Bosses.Jadey.NPCs;
using Cogpunk.Content.Underground.NPCs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Elites
{
	internal sealed class EliteBatSource(NPC summoner) : EntitySource_Parent(summoner);

	/// <summary>Spawned to escort a quest elite (the Wanted Bandit's two outlaws, 0.16.0) or by a boss's own attack (the Fungimancer's toadstools, 0.82.0): never rolls
	/// a rank of its own.</summary>
	public sealed class EliteEscortSource(NPC leader) : EntitySource_Parent(leader);

	/// <summary>Spawned with exactly this rank, whatever the luck of the roll (the Rat King's bronze court and his silver chariots, 0.68.0; the
	/// halves of a Split elite). <see cref="EliteTier.None"/>: never an elite.</summary>
	public class EliteRankSource(NPC leader, EliteTier tier) : EntitySource_Parent(leader)
	{
		public EliteTier Tier { get; } = tier;
	}

	internal sealed class EliteSplitSource(NPC parent, EliteTier tier) : EliteRankSource(parent, tier);

	internal static class EliteSummons
	{
		internal const int BatLifetime = EliteEffectsNPC.BatInterval * 2;
		internal const int MaxImps = 3;

		internal static void SpawnBats(NPC npc, EliteTier tier) {
			EliteBatSource source = new(npc);
			if (tier is EliteTier.Bronze or EliteTier.Infernal) {
				SpawnBat(npc, source, NPCID.CaveBat, -32);
			}
			if (tier is EliteTier.Silver or EliteTier.Infernal) {
				SpawnBat(npc, source, ModContent.NPCType<JadeBat>(), 0);
			}
			if (tier is EliteTier.Gold or EliteTier.Infernal) {
				SpawnBat(npc, source, ModContent.NPCType<Boombat>(), 32);
			}
		}

		private static void SpawnBat(NPC npc, EliteBatSource source, int type, int offset) {
			int x = (int)npc.Center.X + offset;
			int bottom = (int)npc.Center.Y - 20;
			if (ContentSamples.NpcsByNetId.TryGetValue(type, out NPC sample) && !CanFit(x, bottom, sample.width, sample.height)) {
				x = (int)npc.Center.X;
				bottom = (int)npc.Bottom.Y;
			}
			SafeSpawn.TryNewNPC(source, x, bottom, type, out _, target: npc.target);
		}

		internal static void SpawnSplit(NPC npc, EliteTier tier) {
			EliteSplitSource source = new(npc, (EliteTier)((int)tier - 1));
			int splitOffset = Math.Clamp(npc.width / 2, 12, 36);
			for (int side = -1; side <= 1; side += 2) {
				int x = (int)npc.Center.X + side * splitOffset;
				int bottom = (int)npc.Bottom.Y;
				if (!CanFit(x, bottom, npc.width, npc.height)) {
					x = (int)npc.Center.X;
				}
				if (SafeSpawn.TryNewNPC(source, x, bottom, npc.netID, out NPC child, target: npc.target)) {
					child.velocity.X = side * 2f;
					child.direction = side;
					child.netUpdate = true;
				}
			}
		}

		private static bool CanFit(int x, int bottom, int width, int height) =>
			!Collision.SolidCollision(new Vector2(x - width / 2, bottom - height), width, height);

		internal static void EnsureImps(NPC npc, EliteTier tier, int[] slots) {
			int count = Math.Min((int)tier, MaxImps);
			int impType = ModContent.ProjectileType<EliteImp>();
			int linkId = EliteNPC.LinkId(npc);
			for (int i = 0; i < count; i++) {
				int index = slots[i] - 1;
				if (index >= 0 && Main.projectile[index] is { active: true } imp && imp.type == impType
					&& imp.ai[0] == npc.whoAmI && imp.ai[1] == i && imp.ai[2] == linkId) {
					continue;
				}
				Vector2 position = npc.Center + EliteImp.OrbitOffset(npc, i, count);
				if (SafeSpawn.TryNewProjectile(npc.GetSource_FromAI(), position, Vector2.Zero, impType,
					0, 0f, out Projectile spawned, ai0: npc.whoAmI, ai1: i, ai2: linkId)) {
					slots[i] = spawned.whoAmI + 1;
				}
			}
		}
	}
}
