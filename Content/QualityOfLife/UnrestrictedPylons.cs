using System.Collections.Generic;
using Cogpunk.Content.Secrets;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Hooks;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.QualityOfLife
{
	/// <summary>
	/// Unrestricted pylons (0.22.0, user: "the player can teletransport to pylons using the map freely (without needing
	/// to be next to another pylon)"), part 2 of 2 (part 1, the proximity check itself: <see cref="PylonHooks"/>).
	/// <para>Vanilla's server, after checking the destination, still wants a valid pylon within reach of the player
	/// (decompiled <c>TeleportPylonsSystem.HandleTeleportRequest</c>: the loop over <c>_pylons</c> with
	/// <c>InInteractionRange(..., TileReachCheckSettings.Pylons)</c>); tModLoader's
	/// <see cref="GlobalPylon.PostValidTeleportCheck"/> runs right after it and waives that requirement. The destination
	/// retains the danger and Temple checks. Town NPCs are optional and any pylon can serve a Cogpunk biome.</para>
	/// <para>When the destination fails one of them the nearby loop has overwritten vanilla's message with "not near a
	/// pylon" (it sets <c>errorKey</c> whenever no valid pylon is near), so the message is worked out again here in
	/// vanilla's order, with the same public checks (<see cref="DestinationError"/>).</para>
	/// <para>D2: the request is handled by the server (or the single player); <c>PostValidTeleportCheck</c> runs there
	/// and the config is server-side, so every client agrees. The map's icons light up on each client through the same
	/// config.</para>
	/// </summary>
	public sealed class UnrestrictedPylons : GlobalPylon
	{
		/// <summary>The rule is lifted now: the world's setting is on and the proximity detour is in place.</summary>
		public static bool Active => PylonHooks.Applied && CogpunkServerConfig.UnrestrictedPylonsOn;

		public override bool? ValidTeleportCheck_PreNPCCount(TeleportPylonInfo pylonInfo, ref int defaultNecessaryNPCCount) =>
			Active ? true : null;

		public override bool? ValidTeleportCheck_PreBiomeRequirements(TeleportPylonInfo pylonInfo, SceneMetrics sceneMetrics) {
			if (!Active) {
				return null;
			}
			Point tile = new(pylonInfo.PositionInTiles.X + 1, pylonInfo.PositionInTiles.Y + 2);
			return Junkyard.JunkyardSystem.ContainsTile(tile) || Coghaven.CoghavenSystem.ContainsTile(tile)
				|| OldBrassTown.OldBrassTownSystem.ContainsTile(tile) || Secrets.FundamentalRuinsSystem.ContainsTile(tile)
				? true : null;
		}

		public override void PostValidTeleportCheck(TeleportPylonInfo destinationPylonInfo, TeleportPylonInfo nearbyPylonInfo,
			ref bool destinationPylonValid, ref bool validNearbyPylonFound, ref string errorKey) {
			// Pylon arrivals follow the same progression requirement as the ruins' entrances.
			if (FundamentalRuinsWards.Up && IsRuinsPylon(destinationPylonInfo)) {
				destinationPylonValid = false;
				errorKey = FundamentalRuinsWards.RequirementMessageKey;
				return;
			}
			if (!Active || validNearbyPylonFound) {
				return;
			}
			validNearbyPylonFound = true;                              // no pylon needed next to the player
			if (!destinationPylonValid) {
				errorKey = DestinationError(destinationPylonInfo);
			}
		}

		private static bool IsRuinsPylon(TeleportPylonInfo info) {
			int x = info.PositionInTiles.X, y = info.PositionInTiles.Y;
			return FundamentalRuinsSystem.ContainsTile(new Point(x, y))
				|| FundamentalRuinsSystem.ContainsTile(new Point(x + 1, y + 2));
		}

		/// <summary>The first destination rule that fails, in vanilla's order (decompiled
		/// <c>HandleTeleportRequest</c>; the biome is last, and the only one left when the others pass).</summary>
		private static string DestinationError(TeleportPylonInfo info) {
			bool safe = !NPC.AnyDanger(quickBossNPCCheck: false, ignorePillarsAndMoonlordCountdown: true);
			bool? dangerOverride = PylonLoader.ValidTeleportCheck_PreAnyDanger(info);
			safe = dangerOverride ?? (info.ModPylon?.ValidTeleportCheck_AnyDanger(info) ?? safe);
			if (!safe) {
				return "Net.CannotTeleportToPylonBecauseThereIsDanger";
			}
			if (!NPC.downedPlantBoss && info.PositionInTiles.Y > Main.worldSurface
				&& Framing.GetTileSafely(info.PositionInTiles.X, info.PositionInTiles.Y).WallType == WallID.LihzahrdBrickUnsafe) {
				return "Net.CannotTeleportToPylonBecauseAccessingLihzahrdTempleEarly";
			}
			return "Net.CannotTeleportToPylonBecauseNotMeetingBiomeRequirements";
		}
	}

	/// <summary>
	/// The Merchant always sells every pylon (0.22.0, user: "the main merchant allways sells pylons (every pylon type)").
	/// <para>"Every pylon type" is every pylon the game lets townsfolk sell: vanilla's eight biome pylons and any
	/// mod's pylon that registers a shop entry (<see cref="NPCShopDatabase.GetPylonEntries"/>, the same list
	/// tModLoader's <c>PylonShopNPC</c> adds to every shop with happiness and biome conditions), plus the Universal
	/// Pylon behind vanilla's own gate for it (the Zoologist sells it once the Bestiary is complete, decompiled
	/// <c>NPCShopDatabase.RegisterZoologist</c>: <c>Condition.BestiaryFilledPercent(100)</c>). They go into the
	/// Merchant's paged stock (<see cref="Research.MerchantShopPages"/>, which has no 40-slot cap), skipping a pylon
	/// vanilla already put in (a happy Merchant's biome pylon), at the item's own price with the shop markup.</para>
	/// </summary>
	public sealed class UnrestrictedPylonStock : ModSystem
	{
		private static int[] pylonTypes;

		public static bool Active => CogpunkServerConfig.UnrestrictedPylonsOn;

		public override void Unload() {
			pylonTypes = null;
		}

		/// <summary>Adds the pylons the Merchant should sell now to <paramref name="types"/> (cleared first): the sellable
		/// pylons, then the Universal Pylon when the Bestiary is complete. Built once, on the first shop that opens
		/// (every mod's pylons and tile drops are set up by then).</summary>
		public static void MerchantPylons(List<int> types) {
			types.Clear();
			if (pylonTypes == null) {
				var list = new List<int>();
				foreach (NPCShop.Entry entry in NPCShopDatabase.GetPylonEntries()) {
					int type = entry?.Item?.type ?? ItemID.None;
					if (type > ItemID.None && type != ItemID.TeleportationPylonVictory && !list.Contains(type)) {
						list.Add(type);
					}
				}
				pylonTypes = list.ToArray();
			}
			types.AddRange(pylonTypes);
			if (Main.GetBestiaryProgressReport().CompletionPercent >= 1f) {
				types.Add(ItemID.TeleportationPylonVictory);
			}
		}
	}
}
