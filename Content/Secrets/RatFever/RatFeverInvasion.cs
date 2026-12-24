using System;
using System.Collections.Generic;
using Cogpunk.Content.Secrets.RatFever.Boss;
using Cogpunk.Content.Secrets.RatFever.NPCs;
using Cogpunk.Content.Secrets.RatThief;
using Cogpunk.Core.Events;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.RatFever
{
	/// <summary>
	/// The Rat Fever ("Febre do Rato"), the night event that ends the rat's quest (0.67.0, user: "add the final second step for the rat
	/// secret quest called "The king" it is completed once the player defeats the rat king at the end of a new invasion event called
	/// "rat fever" ("febre do rato" in portuguese) that can spawn at nightime (event roll, but with priority over other events) after at
	/// least one mech boss is defeated. This invasion should have a boss at the end and only completes 100% when this boss is defeated
	/// (if invasion time runs out it does not complete) ... once completed it the invasion should never spawn again").
	/// <list type="bullet">
	/// <item><b>When</b>: 1 in <see cref="Odds"/> at nightfall, before any other night event is rolled (<see
	/// cref="CogpunkInvasion.NightEvent"/>), once the rat thief was caught (it is the quest's second step: <see
	/// cref="RatQuestSystem.RatKingUnlocked"/>) and a mechanical boss has fallen; never again once the king is dead (<see
	/// cref="CogpunkInvasion.Downed"/>).</item>
	/// <item><b>The horde</b>: <see cref="Rats"/> + <see cref="RatsPerPlayer"/> a player, over the whole surface: Rabies Ronnies, Plague Rats,
	/// Rat Tunnelers and, the strongest of them, Rat Chariots (the user's roster, 0.68.0).</item>
	/// <item><b>The king</b>: the last kill leaves the bar at 99% and what is left of the horde runs; <see cref="KingDelay"/> ticks later
	/// the <see cref="RatKing"/> digs himself up beside a player on the surface. If he leaves (nobody left to fight), he is back after <see cref="KingReturn"/>. His
	/// death wins it: 100%, and the quest is done for the world.</item>
	/// <item><b>Dawn</b>: not won by then, it is over: the rats dig themselves away and another night can bring it back.</item>
	/// </list>
	/// </summary>
	public sealed class RatFeverInvasion : CogpunkInvasion
	{
		public const int Odds = 3;
		/// <summary>Half vanilla's invasions (80 + 40): one night has to hold the king too.</summary>
		public const int Rats = 35, RatsPerPlayer = 20;
		public const float RonnieWeight = 0.48f, PlagueWeight = 0.18f, TunnelerWeight = 0.18f, ChariotWeight = 0.16f;
		public const int MaxPlagueRats = 3, MaxTunnelers = 3, MaxChariots = 2;
		public const float KingShare = 0.01f;                          // of the bar: only his death fills it
		public const int KingDelay = 240, KingReturn = 600, KingRetry = 60;
		public const int KingSideTiles = 20;

		private int kingTimer = -1;                                    // server: ticks until he digs himself up; -1: not called yet
		private bool kingOut;                                          // server: he has come this time (gone since: KingReturn)
		private LocalizedText ground, kingBack;

		public override string FlagName => "DownedRatFever";

		public override bool NightEvent => true;

		public override bool CanHappen => RatQuestSystem.RatKingUnlocked && NPC.downedMechBossAny && !Downed;

		public override int NaturalChanceDenominator => Odds;

		public override int StartSize(int players) => Rats + RatsPerPlayer * players;

		public override float FinaleShare => KingShare;

		protected override bool HoldsDawn => RatKing.Falling;

		public override string IconPath => "Cogpunk/Content/Secrets/RatFever/RatFeverIcon";

		public override Color BarColor => new Color(122, 104, 44) * 0.5f;

		public override Color MessageColor => new(198, 190, 74);         // fevered

		public static bool On => ModContent.GetInstance<RatFeverInvasion>().Active;

		/// <summary>The quest's second step is done in this world.</summary>
		public static bool Won => ModContent.GetInstance<RatFeverInvasion>().Downed;

		/// <summary>Every kill is in and the king is due or out.</summary>
		public static bool Finale => On && ModContent.GetInstance<RatFeverInvasion>().Size <= 0;

		/// <summary>The quest log's line: out there now, its king coming, what it still waits for; null once the king is dead.</summary>
		public static string StatusText => Won ? null : Language.GetTextValue("Mods.Cogpunk.Secrets.TheKing."
			+ (Finale ? "Finale" : On ? "Night" : NPC.downedMechBossAny ? "Waiting" : "Locked"));

		public override void Load() {
			base.Load();
			ground = Mod.GetLocalization("Events." + Name + ".Ground");
			kingBack = Mod.GetLocalization("Events." + Name + ".KingLeft");
		}

		protected override void Reset() {
			base.Reset();
			kingTimer = -1;
			kingOut = false;
		}

		public override int KillValue(int type) {
			return type == ModContent.NPCType<RabiesRonnie>() || type == ModContent.NPCType<PlagueRat>()
				|| type == ModContent.NPCType<RatTunneler>() || type == ModContent.NPCType<RatChariot>() ? 1 : 0;
		}

		/// <summary>The horde while it lasts; in the finale, and in the water, nothing comes.</summary>
		public override void FillPool(IDictionary<int, float> pool, NPCSpawnInfo spawnInfo) {
			if (Size <= 0 || spawnInfo.Water) {
				return;
			}
			pool[ModContent.NPCType<RabiesRonnie>()] = RonnieWeight;
			AddUpTo(pool, ModContent.NPCType<PlagueRat>(), PlagueWeight, MaxPlagueRats);
			AddUpTo(pool, ModContent.NPCType<RatTunneler>(), TunnelerWeight, MaxTunnelers);
			AddUpTo(pool, ModContent.NPCType<RatChariot>(), ChariotWeight, MaxChariots);
		}

		private static void AddUpTo(IDictionary<int, float> pool, int type, float weight, int most) {
			if (NPC.CountNPCS(type) < most) {
				pool[type] = weight;
			}
		}

		// ---- the king ------------------------------------------------------------------------------------------------------------

		/// <summary>Server, every tick of the finale: calls him up, and again if he left. His death ends it (<see cref="KingSlain"/>).</summary>
		protected override bool UpdateFinale() {
			if (RatKing.TryGet(out _)) {
				kingOut = true;
				kingTimer = -1;
				return false;
			}
			if (kingTimer < 0) {
				kingTimer = kingOut ? KingReturn : KingDelay;
				Announce(kingOut ? kingBack : ground);
				RatFeverRat.ScatterAll();                              // what is left of the horde clears the floor for him
				kingOut = false;
			}
			if (kingTimer > 0) {
				kingTimer--;
				return false;
			}
			if (!TrySendKing()) {
				kingTimer = KingRetry;                                  // nobody out there, or no floor: look again in a second
			}
			return false;
		}

		/// <summary>He digs himself up about <see cref="KingSideTiles"/> tiles to the side of a random living player on the surface.</summary>
		private static bool TrySendKing() {
			if (NPC.AnyNPCs(ModContent.NPCType<RatKing>())) {
				return true;                                           // never two of him
			}
			Player pick = null;
			int count = 0;
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && !player.ghost && player.position.Y < Main.worldSurface * 16.0 && Main.rand.NextBool(++count)) {
					pick = player;                                     // each of them as likely as the others
				}
			}
			if (pick == null || !RatGround.TryBeside(pick, KingSideTiles, RatKing.HitboxWidth, RatKing.HitboxHeight, out Vector2 bottom)) {
				return false;
			}
			return SafeSpawn.TryNewNPC(new EntitySource_WorldEvent("Cogpunk:RatFever"), (int)bottom.X, (int)bottom.Y, ModContent.NPCType<RatKing>(),
				out NPC king, target: pick.whoAmI, critical: true) && king.active;
		}

		/// <summary>Server or singleplayer: the king is dead (his death scene over). The event is won, or, when it had already run out while
		/// he fell or he was brought outside it, the quest is done all the same.</summary>
		internal static void KingSlain(NPC king) {
			RatFeverInvasion fever = ModContent.GetInstance<RatFeverInvasion>();
			if (fever.Active) {
				fever.End(won: true);
			}
			else {
				fever.MarkDowned();
			}
			RatFeverRat.ScatterAll();
			RatQuestSystem.ReturnStash(king);
		}

		// ---- the night's colour ----------------------------------------------------------------------------------------------------

		private static float tint;                                     // clients: 0 to 1, eased

		public override void PostUpdateEverything() {
			if (Main.dedServ) {
				return;
			}
			tint = MathHelper.Clamp(tint + (Active ? 0.006f : -0.012f), 0f, 1f);
		}

		/// <summary>How much of the sky's colour falls on the ground and whoever stands on it (0.75 until 0.68.0: it greyed the king's violet cloak).</summary>
		public const float GroundTint = 0.3f;

		/// <summary>A sickly yellow-green over the night.</summary>
		public override void ModifySunLightColor(ref Color tileColor, ref Color backgroundColor) {
			if (tint <= 0f || Main.gameMenu) {
				return;
			}
			tileColor = Sicken(tileColor, GroundTint * tint);
			backgroundColor = Sicken(backgroundColor, tint);
		}

		private static Color Sicken(Color c, float t) {
			return new Color(
				(byte)Math.Min(255f, MathHelper.Lerp(c.R, c.R * 1.2f + 12f, t)),
				(byte)Math.Min(255f, MathHelper.Lerp(c.G, c.G * 1.3f + 18f, t)),
				(byte)MathHelper.Lerp(c.B, c.B * 0.55f, t), c.A);
		}
	}

	/// <summary>The event's music on the surface (the king's own is louder).</summary>
	[Autoload(Side = ModSide.Client)]
	public sealed class RatFeverMusic : ModSceneEffect
	{
		public override int Music => MusicID.GoblinInvasion;

		public override SceneEffectPriority Priority => SceneEffectPriority.Event;

		public override bool IsSceneEffectActive(Player player) {
			return !Main.gameMenu && player.active && RatFeverInvasion.On
				&& (Main.remixWorld || player.position.Y < Main.worldSurface * 16.0 + NPC.sHeight);
		}
	}

	/// <summary>Footing for the rats that come out of the ground: bounded searches through <see cref="TileSafety"/>.</summary>
	internal static class RatGround
	{
		public const int SearchDown = 26, SearchColumns = 8;

		/// <summary>The first solid floor (a platform is none: they come up through it) under <paramref name="from"/>, at most <see
		/// cref="SearchDown"/> tiles down, with a clear box of <paramref name="width"/> x <paramref name="height"/> px on it; its bottom
		/// middle in <paramref name="bottom"/>. A wide body on rough ground: up to <paramref name="raise"/> tiles above it (it falls the rest).</summary>
		public static bool TryFloor(Vector2 from, int width, int height, out Vector2 bottom, int raise = 0) {
			bottom = from;
			if (!MathSafety.IsFinite(from)) {
				return false;
			}
			int x = (int)(from.X / 16f), y0 = (int)(from.Y / 16f);
			for (int y = y0; y < y0 + SearchDown; y++) {
				if (!TileSafety.InWorld(x, y)) {
					return false;
				}
				if (!SpawnSpots.IsSolid(x, y) || SpawnSpots.IsSolid(x, y - 1)) {
					continue;
				}
				for (int up = 0; up <= raise; up++) {
					Vector2 at = new(x * 16f + 8f, (y - up) * 16f);
					Vector2 corner = new(at.X - width * 0.5f, at.Y - height);
					if (TileSafety.InWorld((int)(corner.X / 16f), (int)(corner.Y / 16f)) && !Collision.SolidCollision(corner, width, height)) {
						bottom = at;
						return true;
					}
				}
			}
			return false;
		}

		/// <summary>A floor <paramref name="tiles"/> to one side of a player (the side they face first), then nearer to them.</summary>
		public static bool TryBeside(Player player, int tiles, int width, int height, out Vector2 bottom) {
			int first = player.direction == 0 ? 1 : player.direction;
			for (int k = 0; k < SearchColumns; k++) {
				int side = k % 2 == 0 ? first : -first;
				int away = Math.Max(6, tiles - k / 2 * 4);
				Vector2 from = player.Bottom + new Vector2(side * away * 16f, -8f * 16f);
				if (TryFloor(from, width, height, out bottom)) {
					return true;
				}
			}
			bottom = player.Bottom;
			return false;
		}

		public const int StepUp = 2, StepDown = 3;

		/// <summary>The top of the ground (platforms too) under a wheel or a foot at <paramref name="x"/>, at most <see cref="StepUp"/> tiles over
		/// or <see cref="StepDown"/> under <paramref name="y"/>; else <paramref name="y"/> itself. A fixed number of bounds-checked reads.</summary>
		public static float SurfaceAt(float x, float y) {
			int i = (int)(x / 16f), row = (int)((y + 2f) / 16f);
			for (int j = row - StepUp; j <= row + StepDown; j++) {
				if (TileSafety.TryGetTile(i, j, out Tile tile, 1) && tile.HasTile && !tile.IsActuated
					&& (Main.tileSolid[tile.TileType] || Main.tileSolidTop[tile.TileType])) {
					return j * 16f + (tile.IsHalfBlock ? 8f : 0f);
				}
			}
			return y;
		}

		/// <summary>Clients: a puff of the ground's own dust at a floor point (and a little earth thrown up).</summary>
		public static void Dirt(Vector2 bottom, int puffs, float spread, float up) {
			if (Main.dedServ || !MathSafety.IsFinite(bottom)) {
				return;
			}
			for (int k = 0; k < puffs; k++) {
				float x = bottom.X + Main.rand.NextFloat(-spread, spread);
				int i = (int)(x / 16f), j = (int)((bottom.Y + 4f) / 16f);
				if (SafeSpawn.TryNewDust(new Vector2(x - 4f, bottom.Y - 8f), 8, 6, DustOf(i, j), out Dust d)) {
					d.velocity = new Vector2((x - bottom.X) * 0.05f + Main.rand.NextFloat(-0.6f, 0.6f), -Main.rand.NextFloat(0.4f, 1f) * up);
					d.scale = Main.rand.NextFloat(0.9f, 1.4f);
				}
			}
		}

		private static int DustOf(int i, int j) {
			if (!TileSafety.TryGetTile(i, j, out Tile tile) || !tile.HasTile) {
				return DustID.Dirt;
			}
			return tile.TileType switch {
				TileID.Sand => DustID.Sand,
				TileID.SnowBlock or TileID.IceBlock => DustID.Snow,
				TileID.Stone or TileID.GrayBrick => DustID.Stone,
				TileID.Mud or TileID.JungleGrass => DustID.Mud,
				_ => DustID.Dirt,
			};
		}
	}
}
