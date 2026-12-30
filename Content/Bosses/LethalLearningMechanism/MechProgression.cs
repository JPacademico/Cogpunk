using System;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Items;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Chat;
using Terraria.GameContent.Events;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The fourth mechanical boss as a step of the game (0.87.0, user: "Make it so it is required for progression alongside the other mechanical bosses (so now the player has to defeat all 4 mechanical bosses)").
	/// <para><b>Plantera</b> is what vanilla puts behind the three (and the Temple, the Dungeon's ghosts and all that follows behind her). Her bulbs come from two places in <c>WorldGen</c> (decompiled): one grows in
	/// the jungle's grass (<c>PlaceJunglePlant</c>, tile 238), one is set the moment the last of the three falls (<c>GeneratePlanteraBulbOnAllMechsDefeated</c>). Both wait for him now, and "The jungle grows
	/// restless..." with them. A bulb that is already there in an older world can't be broken before (<see cref="BulbWaits"/>).</para>
	/// <para>A world that has beaten Plantera already goes on as it was (<see cref="Open"/>).</para>
	/// <para><b>Souls of Insight</b> (user: "add this new soul material to craft recipes that required all previous souls to be made"): every recipe that asks for Might, Sight and Fright, vanilla's, ours or another
	/// mod's, asks for as many Souls of Insight (<see cref="PostAddRecipes"/>).</para>
	/// <para>What enemies drop once "all mechanical bosses" are beaten (vanilla's own condition: the Reaper's Death Sickle, Mothron's Broken Hero Sword) waits for him as well (<see cref="NotBeforeAllFour"/>).</para>
	/// <para>Everything else vanilla hangs on "any mechanical boss" (Life Fruit, the Steampunker, eclipses...) counts him, too: <c>NPC.downedMechBossAny</c>. The Guide, who speaks of pink bulbs once the three
	/// have fallen, speaks of the fourth machine until it has (<see cref="GuideKnows"/>).</para>
	/// </summary>
	public sealed class MechProgression : ModSystem
	{
		/// <summary>The way to Plantera is open as far as he is concerned.</summary>
		public static bool Open => MindSystem.Downed || NPC.downedPlantBoss;

		public static bool OtherThree => NPC.downedMechBoss1 && NPC.downedMechBoss2 && NPC.downedMechBoss3;

		/// <summary>All four mechanical bosses are beaten in this world, or Plantera, who comes after them, is.</summary>
		public static bool AllFour => NPC.downedPlantBoss || OtherThree && MindSystem.Downed;

		private const string StillThinks = "Mods.Cogpunk.Bosses.LethalLearningMechanism.StillThinks";

		public override void Load() {
			try {
				On_WorldGen.PlaceJunglePlant += NoBulbYet;
				On_WorldGen.GeneratePlanteraBulbOnAllMechsDefeated += NoFirstBulbYet;
			}
			catch (Exception e) {
				SafeLog.Error("MechProgression.Bulbs", e);                       // bulbs grow early then; breaking them is still refused
			}
			try {
				On_Main.NewText_string_byte_byte_byte += NotRestlessYet;
				On_ChatHelper.BroadcastChatMessage += NotRestlessYetServer;
			}
			catch (Exception e) {
				SafeLog.Error("MechProgression.Words", e);
			}
			try {
				On_Conditions.DownedAllMechBosses.CanDrop += NotBeforeAllFour;
			}
			catch (Exception e) {
				SafeLog.Error("MechProgression.Drops", e);
			}
			try {
				On_Main.HelpText += GuideKnows;
			}
			catch (Exception e) {
				SafeLog.Error("MechProgression.Guide", e);
			}
		}

		private static void NoBulbYet(On_WorldGen.orig_PlaceJunglePlant orig, int x, int y, ushort type, int styleX, int styleY) {
			if (type != TileID.PlanteraBulb || Open) {
				orig(x, y, type, styleX, styleY);
			}
		}

		private static bool NoFirstBulbYet(On_WorldGen.orig_GeneratePlanteraBulbOnAllMechsDefeated orig) => Open && orig();

		/// <summary>"The jungle grows restless...", vanilla's words when the last of its three falls.</summary>
		private static bool IsRestless(string words) => words != null && words == Lang.misc[32].Value;

		private static void NotRestlessYet(On_Main.orig_NewText_string_byte_byte_byte orig, string newText, byte r, byte g, byte b) {
			orig(!Open && Main.netMode != NetmodeID.MultiplayerClient && IsRestless(newText) ? Language.GetTextValue(StillThinks) : newText, r, g, b);
		}

		private static void NotRestlessYetServer(On_ChatHelper.orig_BroadcastChatMessage orig, NetworkText text, Color color, int excludedPlayer) {
			orig(!Open && text != null && IsRestless(text.ToString()) ? NetworkText.FromKey(StillThinks) : text, color, excludedPlayer);
		}

		private static bool NotBeforeAllFour(On_Conditions.DownedAllMechBosses.orig_CanDrop orig, Conditions.DownedAllMechBosses self, DropAttemptInfo info) => Open && orig(self, info);

		/// <summary>The Guide's help (a client's own chat window; vanilla picks the line by the three flags).</summary>
		private static void GuideKnows(On_Main.orig_HelpText orig) {
			orig();
			if (!Open && Main.npcChatText == Language.GetTextValue("GuideHelpTextSpecific.Help_1150")) {
				Main.npcChatText = Language.GetTextValue("Mods.Cogpunk.Bosses.LethalLearningMechanism.GuideHelp", Language.GetTextValue("Mods.Cogpunk.Items.MechanicalBrain.DisplayName"));
			}
		}

		/// <summary>Server or singleplayer: he is beaten.</summary>
		internal static void Defeated() {
			bool first = !MindSystem.Downed;
			NPC.downedMechBossAny = true;                                          // before the flag: the same message takes it to everybody
			NPC.SetEventFlagCleared(ref MindSystem.DownedFlag, -1);
			if (!first) {
				return;
			}
			LanternNight.NextNightIsLanternNight = true;                           // as for each of the other three (decompiled NPC.OnGameEventClearedForTheFirstTime)
			if (Main.hardMode && OtherThree && !NPC.downedPlantBoss) {
				WorldGen.GeneratePlanteraBulbOnAllMechsDefeated();
				MindSystem.Say(Lang.misc[32].Key);
			}
		}

		/// <summary>After every mod's recipes: a Soul of Insight for every one of the others where all three are asked for.</summary>
		public override void PostAddRecipes() {
			int insight = ModContent.ItemType<SoulOfInsight>();
			Condition beaten = new(Mod.GetLocalization("Conditions.DownedLethalLearningMechanism"), static () => MindSystem.Downed);
			for (int k = 0; k < Recipe.numRecipes; k++) {
				Recipe recipe = Main.recipe[k];
				if (recipe == null || recipe.Disabled || recipe.HasIngredient(insight) || !recipe.TryGetIngredient(ItemID.SoulofMight, out Item might)
					|| !recipe.TryGetIngredient(ItemID.SoulofSight, out Item sight) || !recipe.TryGetIngredient(ItemID.SoulofFright, out Item fright)) {
					continue;
				}
				recipe.AddIngredient(insight, Math.Max(might.stack, Math.Max(sight.stack, fright.stack)));
				recipe.AddDecraftCondition(beaten);                                // the Shimmer doesn't hand out his souls before he is beaten
			}
		}
	}

	/// <summary>A Plantera's Bulb from before (a world where the three had fallen when he came to it) doesn't break until he has.</summary>
	public sealed class BulbWaits : GlobalTile
	{
		private static uint said;

		public override bool CanKillTile(int i, int j, int type, ref bool blockDamaged) {
			if (type != TileID.PlanteraBulb || MechProgression.Open) {
				return true;
			}
			if (!Main.dedServ && !WorldGen.gen && (said == 0 || Main.GameUpdateCount - said > 600)) {
				said = Math.Max(1u, Main.GameUpdateCount);
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Bosses.LethalLearningMechanism.StillThinks"), new Color(50, 255, 130));
			}
			return false;
		}

		public override bool CanExplode(int i, int j, int type) => type != TileID.PlanteraBulb || MechProgression.Open;
	}
}
