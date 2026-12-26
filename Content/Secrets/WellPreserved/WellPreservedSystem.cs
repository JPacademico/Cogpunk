using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>
	/// "Well Preserved", a Hardmode secret quest (0.62.0, user: "add a new hardmode secret quest called "well preserved". It should
	/// unlock once a player finds a "Ancient Amber" a background object that should start to spawn undergound after at least one
	/// demon altar is destroyed. it should only spawn on normal undergound, ice undergound, jungle undergound or desert underground
	/// and never inside lava/water, hell or evil biomes, and it should spawn only once and never despawn ... this amber should emit a
	/// brief (0.4s) shine glow every 3-6 seconds and for the player to complete the quest he has to hit the amber 3 times in a row
	/// with a pickaxe when it shines and resets if he misses the queue (make safety protection so more than one hit during a single
	/// shine queue just resets aswell so the player has to hit on three diferent queues)").
	/// <list type="bullet">
	/// <item><b>The amber</b> (<see cref="AncientAmberTile"/>): once any altar has been smashed (vanilla's <c>WorldGen.altarCount</c>),
	/// the server tries every <see cref="PlaceEvery"/> ticks to set it in the underground or the caverns (above the Underworld), at
	/// one of <see cref="PlaceSamples"/> random spots: empty space for it on a solid floor, no liquid in or round it, at least <see
	/// cref="AwayFromPlayers"/> tiles from every player (it never pops up in sight), and ground round it that is plain, snowy,
	/// jungle or desert (<see cref="BiomeOk"/>: no corruption, crimson, hallow, glowing mushrooms, dungeon, temple, hive or
	/// Cogpunk block within its census box). Once set it stays: its place is saved, and a lost one is put back.</item>
	/// <item><b>Finding it</b> unlocks the quest for the world (a player within <see cref="FindRange"/> tiles: <see
	/// cref="WellPreservedPlayer"/>); every character then finds it in the Secrets tab of their research.</item>
	/// <item><b>The shines</b>: while a player is within <see cref="ActiveRange"/> tiles of it, the server makes it shine for <see
	/// cref="ShineTicks"/> ticks (0.4 s) every 3 to 6 s (<see cref="IntervalMin"/>-<see cref="IntervalMax"/>, rolled each time) and
	/// tells every client (<see cref="AmberShinePacket"/>).</item>
	/// <item><b>The rhythm</b> (<see cref="OnStruck"/>, the server's clock): a pickaxe strike during a shine counts one; a second strike
	/// in the same shine, a strike between shines, or a shine let pass once the count has begun, sets it back to nothing. Three
	/// shines in a row, one strike each, and it breaks. A multiplayer strike reaches the server a round trip after its shine
	/// started on the striker's screen, so the window there runs <see cref="NetGrace"/> ticks longer (none in singleplayer).</item>
	/// <item><b>The end</b> (<see cref="Complete"/>): the amber shatters and drops the <see cref="AmberHammer"/> (an artifact: once per
	/// world); the quest is done for the world and its research node shows a green check.</item>
	/// </list>
	/// Saved by name with defaults; the amber's place and the quest's state go out with the world data.
	/// </summary>
	public sealed class WellPreservedSystem : ModSystem
	{
		public const int ShineTicks = 24, IntervalMin = 180, IntervalMax = 360, NetGrace = 12, Needed = 3;
		public const int ActiveRange = 100, FindRange = 30, AwayFromPlayers = 60;
		public const int PlaceEvery = 600, PlaceSamples = 200, CensusHalfW = 15, CensusHalfH = 10, CensusMinGround = 80;
		public const int SurfaceMargin = 25, UnderworldMargin = 40, EdgeMargin = 120;

		private static int foundFlag = -1, doneFlag = -1;
		private static Point amberAt;                             // the top-left tile; default: not placed yet

		// server (or singleplayer)
		private static bool shineOpen, struckThisShine;
		private static uint shineStart;
		private static int streak, countdown, placeTimer;
		private static bool checkedAfterLoad;

		// clients: the last shine seen
		private static uint clientShineStart = uint.MaxValue - ShineTicks * 4;

		/// <summary>The quest's own breaking (the tile lets it through).</summary>
		internal static bool Breaking { get; private set; }

		public static bool Placed => amberAt != default;
		public static Point AmberAt => amberAt;
		public static Vector2 AmberCentre => new(amberAt.X * 16f + AncientAmberTile.Width * 8f, amberAt.Y * 16f + AncientAmberTile.Height * 8f);
		public static bool Found => foundFlag >= 0 && WorldFlagSystem.Get(foundFlag);
		public static bool Done => doneFlag >= 0 && WorldFlagSystem.Get(doneFlag);

		public override void Load() {
			foundFlag = WorldFlagSystem.Register("WellPreservedFound");
			doneFlag = WorldFlagSystem.Register("WellPreservedDone");
		}

		public override void Unload() {
			foundFlag = doneFlag = -1;
		}

		public override void ClearWorld() {
			amberAt = default;
			shineOpen = struckThisShine = false;
			streak = countdown = placeTimer = 0;
			checkedAfterLoad = false;
			clientShineStart = uint.MaxValue - ShineTicks * 4;
		}

		public override void SaveWorldData(TagCompound tag) {
			if (Placed) {
				tag["AncientAmber"] = new[] { amberAt.X, amberAt.Y };
			}
		}

		public override void LoadWorldData(TagCompound tag) {
			int[] at = tag.ContainsKey("AncientAmber") ? tag.GetIntArray("AncientAmber") : null;
			amberAt = at != null && at.Length == 2 && TileSafety.InWorld(at[0], at[1]) ? new Point(at[0], at[1]) : default;
		}

		public override void NetSend(BinaryWriter writer) {
			writer.Write((short)amberAt.X);
			writer.Write((short)amberAt.Y);
		}

		public override void NetReceive(BinaryReader reader) {
			int x = reader.ReadInt16(), y = reader.ReadInt16();
			amberAt = TileSafety.InWorld(x, y) ? new Point(x, y) : default;
		}

		// ---- the server's (or a single player's) side ---------------------------------------------------------------------------

		public override void PostUpdateWorld() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (Done) {
				return;
			}
			if (!Placed) {
				if (WorldGen.altarCount > 0 && ++placeTimer >= PlaceEvery) {
					placeTimer = 0;
					TryPlace();
				}
				return;
			}
			if (!checkedAfterLoad) {
				checkedAfterLoad = true;
				EnsureStanding();
			}
			if (!AnyPlayerWithin(ActiveRange)) {
				shineOpen = false;
				streak = 0;
				countdown = Main.rand.Next(IntervalMin, IntervalMax + 1);
				return;
			}
			uint now = Main.GameUpdateCount;
			if (shineOpen && now > shineStart + ShineTicks + Grace) {
				shineOpen = false;
				if (!struckThisShine && streak > 0) {
					Reset();                                                // a shine let pass: the rhythm is broken
				}
			}
			if (!shineOpen && --countdown <= 0) {
				countdown = Main.rand.Next(IntervalMin, IntervalMax + 1);
				shineOpen = true;
				struckThisShine = false;
				shineStart = now;
				if (Main.netMode == NetmodeID.Server) {
					ModContent.GetInstance<AmberShinePacket>().Send();
				}
				else {
					ShineSeen();
				}
			}
		}

		private static int Grace => Main.netMode == NetmodeID.Server ? NetGrace : 0;

		/// <summary>Server or singleplayer: a pickaxe struck the amber (<see cref="AncientAmberTile.KillTile"/>).</summary>
		internal static void OnStruck(int i, int j) {
			if (Done || !Placed || !AncientAmberTile.TopLeft(i, j, out int left, out int top) || left != amberAt.X || top != amberAt.Y) {
				return;
			}
			uint now = Main.GameUpdateCount;
			bool inWindow = shineOpen && now >= shineStart && now <= shineStart + ShineTicks + Grace;
			if (!inWindow || struckThisShine) {
				struckThisShine |= inWindow;
				Reset();                                                    // off the beat, or twice in one shine
				return;
			}
			struckThisShine = true;
			streak++;
			if (streak >= Needed) {
				Complete();
				return;
			}
			Feedback(FeedbackKind.Good, streak);
		}

		private static void Reset() {
			bool had = streak > 0;
			streak = 0;
			Feedback(had ? FeedbackKind.Broken : FeedbackKind.Off, 0);
		}

		/// <summary>Server or singleplayer: the third strike in a row. The amber shatters (its tiles only: nothing drops from them),
		/// the Amber Hammer falls out of it (an artifact: once per world), the quest is done for the world.</summary>
		private static void Complete() {
			Point at = amberAt;
			Vector2 centre = AmberCentre;
			Breaking = true;
			try {
				for (int dy = 0; dy < AncientAmberTile.Height; dy++) {
					for (int dx = 0; dx < AncientAmberTile.Width; dx++) {
						if (TileSafety.TryGetTile(at.X + dx, at.Y + dy, out Tile t) && t.HasTile && t.TileType == ModContent.TileType<AncientAmberTile>()) {
							t.HasTile = false;
						}
					}
				}
			}
			finally {
				Breaking = false;
			}
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, at.X, at.Y, AncientAmberTile.Width, AncientAmberTile.Height);
			}
			int hammer = ModContent.ItemType<AmberHammer>();
			if (ArtifactSystem.Available(hammer)
				&& SafeSpawn.TryNewItem(new EntitySource_WorldEvent(), new Rectangle((int)centre.X - 8, (int)centre.Y - 8, 16, 16), hammer, 1, out Item item)) {
				item.velocity = new Vector2(0f, -2f);
				ArtifactSystem.MarkDropped(hammer);
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.SyncItem, -1, -1, null, item.whoAmI, 1f);
				}
			}
			WorldFlagSystem.Flag(doneFlag) = true;
			WorldFlagSystem.Flag(foundFlag) = true;
			streak = 0;
			shineOpen = false;
			Feedback(FeedbackKind.Shattered, Needed, centre);
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Mods.Cogpunk.Secrets.WellPreserved.Shattered"), AmberText);
			}
			else {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Secrets.WellPreserved.Shattered"), AmberText);
			}
			amberAt = default;
		}

		/// <summary>Server or singleplayer: a player came within <see cref="FindRange"/> tiles of it: the quest is the world's.</summary>
		internal static void MarkFound() {
			if (!Placed || Found || foundFlag < 0) {
				return;
			}
			WorldFlagSystem.Flag(foundFlag) = true;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Mods.Cogpunk.Secrets.WellPreserved.Found"), AmberText);
			}
			else {
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Secrets.WellPreserved.Found"), AmberText);
			}
		}

		private static readonly Color AmberText = new(253, 192, 77);

		private static bool AnyPlayerWithin(int tiles) {
			Vector2 c = AmberCentre;
			float r = tiles * 16f;
			foreach (Player p in Main.ActivePlayers) {
				if (!p.dead && Vector2.DistanceSquared(p.Center, c) < r * r) {
					return true;
				}
			}
			return false;
		}

		/// <summary>After a load: the amber is where it was saved; when something took it (another mod, a world editor), it is set back
		/// on the same spot if that is still free, otherwise placed afresh later ("never despawn").</summary>
		private static void EnsureStanding() {
			if (IsAmberAt(amberAt.X, amberAt.Y)) {
				return;
			}
			if (FitsFootprint(amberAt.X, amberAt.Y)) {
				Place(amberAt.X, amberAt.Y);
				return;
			}
			SafeLog.Warn("WellPreserved.Lost", "Ancient Amber: its saved place ({0}) no longer holds it; it will be placed again.", amberAt.X + ", " + amberAt.Y);
			amberAt = default;
		}

		private static bool IsAmberAt(int x, int y) {
			int type = ModContent.TileType<AncientAmberTile>();
			return TileSafety.TryGetTile(x, y, out Tile t) && t.HasTile && t.TileType == type && t.TileFrameX == 0 && t.TileFrameY == 0;
		}

		/// <summary>Server or singleplayer: up to <see cref="PlaceSamples"/> random spots in the underground and the caverns; the first
		/// that fits takes the amber.</summary>
		private static void TryPlace() {
			int yMin = (int)Main.worldSurface + SurfaceMargin, yMax = Main.UnderworldLayer - UnderworldMargin - AncientAmberTile.Height;
			int xMin = EdgeMargin, xMax = Main.maxTilesX - EdgeMargin - AncientAmberTile.Width;
			if (yMax <= yMin || xMax <= xMin) {
				return;
			}
			for (int k = 0; k < PlaceSamples; k++) {
				int x = Main.rand.Next(xMin, xMax);
				int y = Main.rand.Next(yMin, yMax);
				y = DropToFloor(x, y);
				if (y < 0 || y > yMax || !FitsFootprint(x, y) || !AwayFromEveryone(x, y) || !BiomeOk(x + AncientAmberTile.Width / 2, y)
					|| Core.WorldGeneration.StructureRegistry.At(x, y, CensusHalfH)) {
					continue;
				}
				Place(x, y);
				SafeLog.Info("WellPreserved.Placed", $"Ancient Amber placed at ({x}, {y}).");
				return;
			}
		}

		/// <summary>From (x, y) down through open cells (a bounded walk) to the row whose next three rows hold the object on a floor.</summary>
		private static int DropToFloor(int x, int y) {
			for (int k = 0; k < 40; k++, y++) {
				if (!TileSafety.TryGetTile(x, y + AncientAmberTile.Height, out Tile below, TileSafety.EditMargin)) {
					return -1;
				}
				if (below.HasTile && Main.tileSolid[below.TileType]) {
					return y;
				}
			}
			return -1;
		}

		/// <summary>Empty cells for its 5 x 3 tiles, a solid floor under every column, and no liquid in or right round it.</summary>
		private static bool FitsFootprint(int x, int y) {
			for (int dx = -1; dx <= AncientAmberTile.Width; dx++) {
				for (int dy = -1; dy <= AncientAmberTile.Height; dy++) {
					if (!TileSafety.TryGetTile(x + dx, y + dy, out Tile t, TileSafety.EditMargin)) {
						return false;
					}
					if (t.LiquidAmount > 0) {
						return false;
					}
					bool inside = dx >= 0 && dx < AncientAmberTile.Width && dy >= 0 && dy < AncientAmberTile.Height;
					if (inside && t.HasTile) {
						return false;
					}
					if (dy == AncientAmberTile.Height && dx >= 0 && dx < AncientAmberTile.Width
						&& (!t.HasTile || t.IsActuated || !Main.tileSolid[t.TileType] || Main.tileSolidTop[t.TileType])) {
						return false;
					}
				}
			}
			return true;
		}

		private static bool AwayFromEveryone(int x, int y) {
			Vector2 at = new(x * 16f, y * 16f);
			float r = AwayFromPlayers * 16f;
			foreach (Player p in Main.ActivePlayers) {
				if (Vector2.DistanceSquared(p.Center, at) < r * r) {
					return false;
				}
			}
			return true;
		}

		/// <summary>The ground round (cx, cy) is plain, snowy, jungle or desert underground: none of the refused blocks in the census box
		/// (31 x 21 tiles) and enough natural ground (not a huge open cavern).</summary>
		internal static bool BiomeOk(int cx, int cy) {
			int ground = 0;
			for (int x = cx - CensusHalfW; x <= cx + CensusHalfW; x++) {
				for (int y = cy - CensusHalfH; y <= cy + CensusHalfH; y++) {
					if (!TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin)) {
						return false;
					}
					if (t.LiquidAmount > 0 && t.LiquidType != LiquidID.Water) {
						return false;                                           // lava, honey or shimmer near
					}
					if (RefusedWall(t.WallType)) {
						return false;
					}
					if (!t.HasTile) {
						continue;
					}
					int type = t.TileType;
					if (Refused(type)) {
						return false;
					}
					if (Allowed(type)) {
						ground++;
					}
				}
			}
			return ground >= CensusMinGround;
		}

		private static bool Allowed(int type) {
			return type is TileID.Stone or TileID.Dirt or TileID.ClayBlock or TileID.Silt or TileID.Mud or TileID.JungleGrass or TileID.SnowBlock
					or TileID.IceBlock or TileID.Slush or TileID.Sand or TileID.HardenedSand or TileID.Sandstone or TileID.DesertFossil
					or TileID.Granite or TileID.Marble
				|| type < TileID.Sets.Ore.Length && TileID.Sets.Ore[type];
		}

		private static bool Refused(int type) {
			if (type >= TileID.Count) {
				return true;                                                    // another mod's or Cogpunk's own ground
			}
			return type is TileID.Ebonstone or TileID.Crimstone or TileID.Ebonsand or TileID.Crimsand or TileID.CorruptGrass or TileID.CrimsonGrass
				or TileID.CorruptHardenedSand or TileID.CrimsonHardenedSand or TileID.CorruptSandstone or TileID.CrimsonSandstone
				or TileID.CorruptIce or TileID.FleshIce or TileID.CorruptJungleGrass or TileID.CrimsonJungleGrass
				or TileID.Pearlstone or TileID.Pearlsand or TileID.HallowedGrass or TileID.HallowHardenedSand or TileID.HallowSandstone
				or TileID.HallowedIce or TileID.MushroomGrass or TileID.LihzahrdBrick or TileID.BlueDungeonBrick or TileID.GreenDungeonBrick
				or TileID.PinkDungeonBrick or TileID.Hive or TileID.Ash or TileID.Hellstone or TileID.ShimmerBlock;
		}

		private static bool RefusedWall(int wall) {
			return wall is WallID.LihzahrdBrickUnsafe or WallID.HiveUnsafe or WallID.BlueDungeonUnsafe or WallID.GreenDungeonUnsafe
				or WallID.PinkDungeonUnsafe or WallID.EbonstoneUnsafe or WallID.CrimstoneUnsafe or WallID.PearlstoneBrickUnsafe;
		}

		/// <summary>Server or singleplayer: its 15 tiles (the frames of its sheet, no anchor), sent to the clients.</summary>
		private static void Place(int x, int y) {
			int type = ModContent.TileType<AncientAmberTile>();
			for (int dy = 0; dy < AncientAmberTile.Height; dy++) {
				for (int dx = 0; dx < AncientAmberTile.Width; dx++) {
					if (!TileSafety.TryGetTile(x + dx, y + dy, out Tile t, TileSafety.EditMargin)) {
						return;
					}
					t.HasTile = true;
					t.TileType = (ushort)type;
					t.TileFrameX = (short)(dx * 18);
					t.TileFrameY = (short)(dy * 18);
					t.Slope = SlopeType.Solid;
					t.IsHalfBlock = false;
				}
			}
			amberAt = new Point(x, y);
			countdown = IntervalMax;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendTileSquare(-1, x, y, AncientAmberTile.Width, AncientAmberTile.Height);
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		// ---- every side: feedback --------------------------------------------------------------------------------------------

		public enum FeedbackKind : byte { Good, Off, Broken, Shattered }

		private static void Feedback(FeedbackKind kind, int count, Vector2? at = null) {
			Vector2 where = at ?? AmberCentre;
			if (Main.netMode == NetmodeID.Server) {
				ModContent.GetInstance<AmberFeedbackPacket>().Send(kind, count, where);
			}
			else {
				ShowFeedback(kind, count, where);
			}
		}

		/// <summary>Clients: a strike's answer: a chime and its count, a dull knock when the rhythm breaks, the shattering.</summary>
		internal static void ShowFeedback(FeedbackKind kind, int count, Vector2 at) {
			if (Main.dedServ) {
				return;
			}
			Rectangle box = new((int)at.X - 40, (int)at.Y - 30, 80, 20);
			switch (kind) {
				case FeedbackKind.Good:
					SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.2f + 0.25f * count, Volume = 0.8f }, at);
					CombatText.NewText(box, AmberText, count + " / " + Needed);
					Sparkle(at, 8);
					break;
				case FeedbackKind.Off:
					SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.3f, Volume = 0.5f }, at);
					break;
				case FeedbackKind.Broken:
					SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.6f, Volume = 0.9f }, at);
					CombatText.NewText(box, new Color(200, 120, 90), Language.GetTextValue("Mods.Cogpunk.Secrets.WellPreserved.Broken"));
					break;
				case FeedbackKind.Shattered:
					SoundEngine.PlaySound(SoundID.Shatter with { Volume = 1f }, at);
					SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.3f, Volume = 0.8f }, at);
					Sparkle(at, 30);
					for (int k = 0; k < 24; k++) {
						SafeSpawn.TryNewDust(at + Main.rand.NextVector2Circular(36f, 18f), 0, 0, DustID.AmberBolt, out _,
							Main.rand.NextFloat(-4f, 4f), Main.rand.NextFloat(-5f, -1f));
					}
					break;
			}
		}

		private static void Sparkle(Vector2 at, int n) {
			if (!CogpunkClientConfig.RollEffect()) {
				n /= 3;
			}
			for (int k = 0; k < n; k++) {
				if (SafeSpawn.TryNewDust(at + Main.rand.NextVector2Circular(34f, 16f), 0, 0, DustID.GoldFlame, out Dust d,
					0f, Main.rand.NextFloat(-1.6f, -0.3f))) {
					d.noGravity = true;
					d.scale = Main.rand.NextFloat(0.8f, 1.3f);
				}
			}
		}

		/// <summary>Clients (a shine began on the server; directly in singleplayer): it shines from now.</summary>
		internal static void ShineSeen() {
			if (Main.dedServ) {
				return;
			}
			clientShineStart = Main.GameUpdateCount;
			if (!Placed) {
				return;
			}
			Vector2 c = AmberCentre;
			Player me = Main.LocalPlayer;
			if (me != null && me.active && Vector2.DistanceSquared(me.Center, c) < 1600f * 1600f) {
				SoundEngine.PlaySound(SoundID.Item25 with { Pitch = 0.45f, Volume = 0.55f }, c);
				Sparkle(c, 6);
			}
		}

		/// <summary>Clients: 0..1, how bright the shine is now (up in 4 ticks, held, down by the end of <see cref="ShineTicks"/>).</summary>
		public static float ShineStrength() {
			uint t = Main.GameUpdateCount - clientShineStart;
			if (t >= ShineTicks) {
				return 0f;
			}
			return t < 4 ? t / 4f : t < 12 ? 1f : 1f - (t - 12) / (float)(ShineTicks - 12);
		}
	}

	/// <summary>The local player: within <see cref="WellPreservedSystem.FindRange"/> tiles of the amber, the quest is found (asked of
	/// the server in multiplayer). Checked every half second.</summary>
	public sealed class WellPreservedPlayer : ModPlayer
	{
		private int timer;

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer || ++timer < 30) {
				return;
			}
			timer = 0;
			if (!WellPreservedSystem.Placed || WellPreservedSystem.Found || Player.dead) {
				return;
			}
			float r = WellPreservedSystem.FindRange * 16f;
			if (Vector2.DistanceSquared(Player.Center, WellPreservedSystem.AmberCentre) > r * r) {
				return;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				WellPreservedSystem.MarkFound();
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<AmberFoundPacket>().Send();
			}
		}
	}

	/// <summary>Server -> clients: a shine began (no payload: the amber's place came with the world data).</summary>
	public sealed class AmberShinePacket : CogpunkPacket
	{
		public void Send() {
			ModPacket packet = Begin();
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				WellPreservedSystem.ShineSeen();
			}
		}
	}

	/// <summary>Server -> clients: a strike's answer (a byte kind, a byte count, where).</summary>
	public sealed class AmberFeedbackPacket : CogpunkPacket
	{
		public void Send(WellPreservedSystem.FeedbackKind kind, int count, Vector2 at) {
			ModPacket packet = Begin();
			packet.Write((byte)kind);
			packet.Write((byte)Math.Clamp(count, 0, 255));
			packet.Write(at.X);
			packet.Write(at.Y);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			byte kind = reader.ReadByte();
			int count = reader.ReadByte();
			Vector2 at = new(reader.ReadSingle(), reader.ReadSingle());
			if (Main.netMode != NetmodeID.MultiplayerClient || kind > (byte)WellPreservedSystem.FeedbackKind.Shattered || !MathSafety.IsFinite(at)) {
				return;
			}
			WellPreservedSystem.ShowFeedback((WellPreservedSystem.FeedbackKind)kind, count, at);
		}
	}

	/// <summary>Client -> server: "I found the amber." Checked: the sender alive and within reach of it (lag allowed for).</summary>
	public sealed class AmberFoundPacket : CogpunkPacket
	{
		public void Send() {
			ModPacket packet = Begin();
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !WellPreservedSystem.Placed) {
				return;
			}
			Player p = Main.player[sender];
			float r = (WellPreservedSystem.FindRange + 20) * 16f;
			if (p.active && !p.dead && Vector2.DistanceSquared(p.Center, WellPreservedSystem.AmberCentre) < r * r) {
				WellPreservedSystem.MarkFound();
			}
		}
	}
}
