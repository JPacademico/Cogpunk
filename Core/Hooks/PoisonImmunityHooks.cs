using System;
using System.IO;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Hooks
{
	/// <summary>Vanilla's NPC.AddBuff rejects immune buffs before tModLoader can see them. Track the
	/// source through vanilla's item and projectile hit methods and bypass immunity for that application only.</summary>
	public sealed class PoisonImmunityHooks : ModSystem
	{
		[ThreadStatic] private static bool piercing;
		[ThreadStatic] private static bool others;
		private static bool installed;

		public override void Load() {
			try {
				On_Player.ItemCheck_MeleeHitNPCs += ApplyMelee;
				On_Projectile.Damage += ApplyProjectile;
				On_Projectile.StatusNPC += ApplyProjectileStatus;
				On_NPC.AddBuff += ApplyBuff;
				installed = true;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.PoisonImmunity", e);
			}
		}

		public override void Unload() => installed = false;

		/// <summary>The hit being worked out is a town NPC's shot's or a trap's, which a single player's game keeps under the player's own name (0.86.0, for <see cref="Pyromania"/>).</summary>
		internal static bool StruckByOthers => others;

		private static bool HasResearch(Player player) => player is { active: true }
			&& player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.TheDoseMakesThePoison);

		private static bool FromPlayer(Projectile projectile) => projectile.friendly && !projectile.hostile
			&& (uint)projectile.owner < Main.maxPlayers && HasResearch(Main.player[projectile.owner]);

		private static void ApplyMelee(On_Player.orig_ItemCheck_MeleeHitNPCs orig, Player player, Item item, Rectangle hitbox, int damage, float knockback) {
			bool previous = piercing;
			piercing = HasResearch(player);
			try { orig(player, item, hitbox, damage, knockback); }
			finally { piercing = previous; }
		}

		private static void ApplyProjectile(On_Projectile.orig_Damage orig, Projectile projectile) {
			bool previous = piercing, were = others;
			piercing = FromPlayer(projectile);
			others = projectile.npcProj || projectile.trap;
			try { orig(projectile); }
			finally {
				piercing = previous;
				others = were;
			}
		}

		private static void ApplyProjectileStatus(On_Projectile.orig_StatusNPC orig, Projectile projectile, int target) {
			bool previous = piercing;
			piercing = FromPlayer(projectile);
			try { orig(projectile, target); }
			finally { piercing = previous; }
		}

		/// <summary>Player-owned poisons applied outside the hit pipeline, such as a Tar-Shower stain.</summary>
		internal static void ApplyPlayerPoison(Player player, NPC target, int type, int ticks) {
			bool previous = piercing;
			piercing = HasResearch(player);
			try {
				target.AddBuff(type, ticks);
				if (piercing) {
					DosePlayer.MarkTarget(target);
				}
			}
			finally { piercing = previous; }
		}

		private static bool CanPierce(NPC npc, int type) => npc.active && npc.life > 0 && !npc.friendly
			&& (uint)type < (uint)npc.buffImmune.Length && npc.buffImmune[type]
			&& (CogpunkSets.IsPoison(type) || (type == ModContent.BuffType<LethalDose>() && PoisonDose.LongestPoison(npc) > 0));

		private static void ApplyBuff(On_NPC.orig_AddBuff orig, NPC npc, int type, int time, bool quiet) {
			if (!installed || !piercing || time <= 0 || !CanPierce(npc, type)) {
				orig(npc, type, time, quiet);
				return;
			}
			// Use vanilla's original reapplication and buff slot rules. Broadcast afterward so clients see the added buff.
			npc.buffImmune[type] = false;
			try { orig(npc, type, time, quiet || Main.netMode == NetmodeID.Server); }
			finally { npc.buffImmune[type] = true; }
			if (!quiet && Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.NPCBuffs, number: npc.whoAmI);
			}
		}

		// The local attacker normally sends AddNPCBuff. Validate their research on the server before calling
		// vanilla's same AddBuff path and syncing the NPC's buff list to the other clients.
		public override bool HijackGetData(ref byte messageType, ref BinaryReader reader, int sender) {
			if (!installed || messageType != MessageID.AddNPCBuff || Main.netMode != NetmodeID.Server
				|| (uint)sender >= Main.maxPlayers || !HasResearch(Main.player[sender])) {
				return false;
			}
			long start = reader.BaseStream.Position;
			if (reader.BaseStream.Length - start < 6) {
				return true;
			}
			int index = reader.ReadInt16(), type = reader.ReadUInt16(), ticks = reader.ReadInt16();
			reader.BaseStream.Position = start;
			if ((uint)index >= Main.maxNPCs || type >= BuffLoader.BuffCount) {
				return true;
			}
			NPC target = Main.npc[index];
			if (ticks <= 0 || !CanPierce(target, type)) {
				return false;
			}
			bool previous = piercing;
			piercing = true;
			try { target.AddBuff(type, ticks); }
			finally { piercing = previous; }
			return true;
		}
	}
}
