using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>
	/// Every boss of the mod has the life written for it, whether its touch hurts or not (0.92.0, user: "Give the Conductor, Jadey and the Fungimancer their full Expert life. Also make a security check for
	/// bosses that dont deal inate contact damage so they dont suffer from this issue (they should still not deal contact damage but have their full expert health)"). Vanilla raises nobody's life for Expert
	/// and Master who does no contact damage (decompiled <c>NPC.ScaleStats</c>), unless <c>NPCID.Sets.NeedsExpertScaling</c> says so; those three had half of theirs since they were made.
	/// <list type="bullet">
	/// <item><b>Before anything is spawned</b> whoever inherits <see cref="BossNPC"/> is in that set: a new boss can't forget it.</item>
	/// <item><b>Once everything is loaded</b> each boss of ours is made twice, for Classic and for Expert, and the two compared: one whose life still isn't raised (a boss that isn't a <see cref="BossNPC"/>)
	/// is put in the set as well, and the log says which.</item>
	/// </list>
	/// The set only lets the scaling happen. Contact damage stays what it is: twice nothing is nothing, and <see cref="BossNPC.CanHitPlayer"/> has its own say.
	/// </summary>
	public sealed class BossLifeGuard : ModSystem
	{
		public override void SetStaticDefaults() {
			for (int type = NPCID.Count; type < NPCLoader.NPCCount; type++) {
				if (NPCLoader.GetNPC(type) is BossNPC) {
					NPCID.Sets.NeedsExpertScaling[type] = true;
				}
			}
		}

		public override void PostSetupContent() {
			for (int type = NPCID.Count; type < NPCLoader.NPCCount; type++) {
				ModNPC own = NPCLoader.GetNPC(type);
				if (own == null || own.Mod != Mod) {
					continue;
				}
				try {
					if (Raised(type)) {
						continue;
					}
					NPCID.Sets.NeedsExpertScaling[type] = true;
					SafeLog.Warn("BossLife." + own.Name, "{0} had its Classic life in Expert: a boss without contact damage must be in NPCID.Sets.NeedsExpertScaling. It is now.", own.Name);
				}
				catch (Exception e) {
					SafeLog.Error("BossLife." + own.Name, e);                   // a boss that can't be made here can't be judged here
				}
			}
		}

		/// <summary>No boss, or one that Expert makes tougher.</summary>
		private static bool Raised(int type) {
			NPC classic = Sample(type, GameModeData.NormalMode);
			return !classic.boss || Sample(type, GameModeData.ExpertMode).lifeMax >= classic.lifeMax * 1.5f;
		}

		private static NPC Sample(int type, GameModeData mode) {
			NPC npc = new();
			npc.SetDefaults(type, new NPCSpawnParams { gameModeData = mode, playerCountForMultiplayerDifficultyOverride = 1 });
			return npc;
		}
	}
}
