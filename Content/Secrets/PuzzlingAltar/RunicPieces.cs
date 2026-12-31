using System;
using Cogpunk.Content.Elites;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.PuzzlingAltar
{
	/// <summary>
	/// A piece of the runic drawing on its way to the Puzzling Altar (<see cref="PuzzlingAltarSystem"/>): it goes on the table by itself as whoever carries it opens the altar. One that is on the altar already is good for nothing: it crumbles, in
	/// a bag or on the ground, so nobody ends up with a second one.
	/// </summary>
	public abstract class RunicPiece : CogpunkItem
	{
		/// <summary>Which of the drawing's pieces it is (<see cref="PuzzlingAltarSystem"/>).</summary>
		public abstract int Index { get; }

		public static int TypeOf(int piece) => piece switch {
			PuzzlingAltarSystem.Night => ModContent.ItemType<RunicPieceNight>(),
			PuzzlingAltarSystem.Sleep => ModContent.ItemType<RunicPieceSleep>(),
			PuzzlingAltarSystem.Stone => ModContent.ItemType<RunicPieceStone>(),
			PuzzlingAltarSystem.Song => ModContent.ItemType<RunicPieceSong>(),
			_ => ItemID.None,
		};

		private bool Spent => PuzzlingAltarSystem.Done || PuzzlingAltarSystem.Laid(Index);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;
			ItemID.Sets.ItemNoGravity[Type] = true;
			ItemID.Sets.IsLavaImmuneRegardlessOfRarity[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = Item.height = 30;
			Item.maxStack = 1;
			Item.rare = ItemRarityID.Quest;
			Item.value = 0;
			Item.questItem = true;
		}

		public override Color? GetAlpha(Color lightColor) => Color.White;

		public override void PostUpdate() => Lighting.AddLight(Item.Center, 0.36f, 0.30f, 0.64f);

		/// <summary>Its owner's client alone: the others and the server see the empty slot as they do every other change of a bag.</summary>
		public override void UpdateInventory(Player player) {
			if (player.whoAmI == Main.myPlayer && Spent) {
				Item.TurnToAir();
			}
		}

		public override bool OnPickup(Player player) => !Spent;
	}

	public class RunicPieceNight : RunicPiece { public override int Index => PuzzlingAltarSystem.Night; }

	public class RunicPieceSleep : RunicPiece { public override int Index => PuzzlingAltarSystem.Sleep; }

	public class RunicPieceStone : RunicPiece { public override int Index => PuzzlingAltarSystem.Stone; }

	public class RunicPieceSong : RunicPiece { public override int Index => PuzzlingAltarSystem.Song; }

	/// <summary>"one has 1% chance to frop from ruins enemies (elites have more)" (user, 2026-12-31): the ruins' own enemies, killed in the ruins, for as long as the piece is missing and nobody has it. The server rolls.</summary>
	public sealed class RunicPieceDrop : GlobalNPC
	{
		/// <summary>In a hundred: the user's 1 for the plain ones; what the elites have more is mine.</summary>
		public static float ChanceOf(EliteTier tier) => tier switch { EliteTier.Bronze => 3f, EliteTier.Silver => 6f, EliteTier.Gold => 12f, EliteTier.Infernal => 25f, _ => 1f };

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && FundamentalRuinsSpawnRules.IsNative(entity.type);

		public override void OnKill(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || npc.SpawnedFromStatue || PuzzlingAltarSystem.Done || !PuzzlingAltarSystem.Stands || PuzzlingAltarSystem.Laid(PuzzlingAltarSystem.Night)
				|| !FundamentalRuinsSystem.Contains(npc.Center) || Main.rand.NextFloat(100f) >= ChanceOf(EliteNPC.GetTier(npc)) || PuzzlingAltarSystem.Carried(PuzzlingAltarSystem.Night)) {
				return;
			}
			SafeSpawn.TryNewItem(npc.GetSource_Loot(), npc.getRect(), RunicPiece.TypeOf(PuzzlingAltarSystem.Night), 1, out _);
		}
	}
}
