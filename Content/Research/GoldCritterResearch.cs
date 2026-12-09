using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Mono.Cecil.Cil;
using MonoMod.Cil;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	internal sealed class GoldCritterResearch : ModSystem
	{
		private const int ChanceScale = 2, WinningRolls = 3;

		public override void Load() {
			try {
				IL_NPC.SpawnNPC += PatchNaturalSpawns;
				IL_NPC.SpawnNPC_SpawnFrog += PatchNaturalSpawns;
				IL_WorldGen.ShakeTree += PatchTileSpawns;
				IL_WorldGen.KillTile_DropBait += PatchTileSpawns;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.GoldCritterResearch", e);
			}
		}

		private static void PatchNaturalSpawns(ILContext il) => ReplaceGoldRolls<Func<Player, int, int>>(il,
			static i => i.MatchCallvirt<Player>(nameof(Player.RollLuck)), RollGoldCritter);

		private static void PatchTileSpawns(ILContext il) => ReplaceGoldRolls<Func<int, int, int, float>>(il,
			static i => i.MatchCall<Player>(nameof(Player.GetClosestRollLuck)), RollClosestGoldCritter);

		private static void ReplaceGoldRolls<T>(ILContext il, Func<Instruction, bool> isLuckCall, T roll) where T : Delegate {
			var cursor = new ILCursor(il);
			var calls = new List<Instruction>();
			while (cursor.TryGotoNext(MoveType.After, static i => i.MatchLdsfld<NPC>(nameof(NPC.goldCritterChance)))) {
				if (cursor.Next == null || !isLuckCall(cursor.Next)) {
					LogUnsupported(il);
					return;
				}
				calls.Add(cursor.Next);
			}
			if (calls.Count == 0) {
				LogUnsupported(il);
				return;
			}
			foreach (Instruction call in calls) {
				cursor.Goto(call);
				cursor.EmitDelegate(roll);
				cursor.Remove();
			}
		}

		private static void LogUnsupported(ILContext il) => SafeLog.Warn("Hooks.GoldCritterResearch." + il.Method.Name,
			"Golden Hour could not find vanilla gold critter rolls in " + il.Method.Name + ".");

		private static float RollClosestGoldCritter(int x, int y, int range) =>
			RollGoldCritter(Main.player[Player.FindClosest(new Vector2(x * 16f, y * 16f), 1, 1)], range);

		private static int RollGoldCritter(Player player, int range) {
			// Vanilla tests for zero. Three winning results out of twice the range give a 50% relative bonus.
			// Keep RollLuck's normal positive and negative luck rolls, including its possible 2x range.
			if (Main.netMode != NetmodeID.MultiplayerClient && !WorldGen.generatingWorld && player.active && !player.dead
				&& range is > 1 and <= int.MaxValue / (2 * ChanceScale)
				&& player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.GoldenHour)) {
				return player.RollLuck(range * ChanceScale) / WinningRolls;
			}
			return player.RollLuck(range);
		}
	}
}
