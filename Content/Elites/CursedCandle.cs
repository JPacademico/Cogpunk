using System.Collections.Generic;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.Enums;
using Terraria.ID;
using Terraria.IO;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ObjectData;
using Terraria.Utilities;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Elites
{
	/// <summary>
	/// The Cursed Candle (0.63.0, user: "add a new decoration to our mod called cursed candle that increases spawn chance of elites on a
	/// area (like water candle). make so at least 2 spawn in the dungeon in diferent places"): vanilla's Water Candle's way. Vanilla
	/// counts Water Candles in the wide tile scan round the local player (decompiled <c>SceneMetrics.ScanAndExportToMain</c>: the
	/// biome rectangle, <c>Main.buffScanAreaWidth</c> x <c>Height</c>, 169 x 124 tiles at the largest screen; the tiles of that pass get
	/// <c>NearbyEffects(closer: false)</c>) and keeps the count until the next scan; the Cursed Candle does the same
	/// (<see cref="CursedCandleSystem.NearbyCandles"/>), and the player keeps <see cref="CursedCandleBuff"/> while the count holds
	/// (<see cref="CursedCandlePlayer"/>). Buffs reach the server with vanilla's own player sync, and an enemy that spawns with that
	/// player the nearest rolls its elite rank <see cref="EliteChanceMultiplier"/> times as often (<see cref="EliteNPC"/>: the natural
	/// roll's odds, 3.5% at most, become 7%). Candles don't stack. The Dungeon holds <see cref="CursedCandleSystem.Wanted"/> of
	/// them, apart from each other (<see cref="CursedCandleSystem"/>); a mined one drops itself.
	/// </summary>
	public class CursedCandle : CogpunkItem
	{
		public const int EliteChanceMultiplier = 2;

		public override void SetDefaults() {
			Item.DefaultToPlaceableTile(ModContent.TileType<CursedCandleTile>());
			Item.width = 12;
			Item.height = 16;
			Item.value = Item.sellPrice(silver: 20);
			Item.rare = ItemRarityID.Green;
		}

		/// <summary>Server or singleplayer: whether the player nearest <paramref name="npc"/> stands by a Cursed Candle.</summary>
		public static bool NearCandle(NPC npc) {
			int p = Player.FindClosest(npc.position, npc.width, npc.height);
			if (p < 0 || p >= Main.maxPlayers) {
				return false;
			}
			Player player = Main.player[p];
			return player.active && !player.dead && player.HasBuff(ModContent.BuffType<CursedCandleBuff>());
		}
	}

	/// <summary>The candle placed: 1 x 1 on a floor or a table, its flame flickering through three frames, a sickly green light.</summary>
	public class CursedCandleTile : CogpunkTile
	{
		public const int Frames = 3, FrameTicks = 6;

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileLighted[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileLavaDeath[Type] = true;
			Main.tileWaterDeath[Type] = false;
			TileID.Sets.DisableSmartCursor[Type] = true;
			TileObjectData.newTile.CopyFrom(TileObjectData.StyleOnTable1x1);
			TileObjectData.newTile.CoordinateHeights = new[] { 16 };
			// a floor, a platform or a table (0.63.1: the on-table style alone takes tables and platforms, decompiled
			// TileObject.CanPlace, so the Dungeon's brick floors refused it)
			TileObjectData.newTile.AnchorBottom = new AnchorData(AnchorType.SolidTile | AnchorType.SolidWithTop | AnchorType.Table, 1, 0);
			TileObjectData.newTile.LavaDeath = true;
			TileObjectData.addTile(Type);
			AnimationFrameHeight = 18;
			AddMapEntry(new Color(72, 204, 62), CreateMapEntryName());
			DustType = DustID.CursedTorch;
		}

		public override void AnimateTile(ref int frame, ref int frameCounter) {
			if (++frameCounter >= FrameTicks) {
				frameCounter = 0;
				frame = (frame + 1) % Frames;
			}
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			r = 0.25f;
			g = 0.75f;
			b = 0.2f;
		}

		/// <summary>The wide scan's pass (<c>closer</c> false) counts it, as vanilla counts Water Candles; the on-screen pass (true)
		/// lets a cursed ember rise now and then.</summary>
		public override void NearbyEffects(int i, int j, bool closer) {
			if (Main.dedServ) {
				return;
			}
			if (!closer) {
				CursedCandleSystem.NoteNearby();
				return;
			}
			if (Main.rand.NextBool(30) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(new Vector2(i * 16 + 6, j * 16), 4, 4, DustID.CursedTorch, out Dust d)) {
				d.noGravity = true;
				d.velocity = new Vector2(0f, -0.8f);
				d.scale = 0.8f;
			}
		}
	}
}
