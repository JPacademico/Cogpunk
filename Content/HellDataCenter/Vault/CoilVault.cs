using System;
using System.IO;
using Cogpunk.Content.HellDataCenter.Coils;
using Cogpunk.Content.HellDataCenter.Generation;
using Cogpunk.Content.HellDataCenter.Tiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using L = Cogpunk.Content.HellDataCenter.Generation.CenterLayout;

namespace Cogpunk.Content.HellDataCenter.Vault
{
	/// <summary>
	/// "Current Affairs", the Hellish Data Center's secret quest (0.102.0, user, 2026-12-31: "make so the tesla coil of the data center chest is now an artifact placeable item and the room with the chest only opens when the player makes so all
	/// coils on the facility kill at least one enemy, coils that already did infuse get a visual queue effect so player can notice, like the electric effect turns green (they should be blue on default now). This should be a secret quest").
	/// <para><b>The room</b> over the lift, with the building's highest locker: a blast door (<see cref="VaultDoorTile"/>) stands in its only opening. Until it goes up nothing gets in: the plating round it is <c>Fixed</c> (not even the Drill
	/// Containment Unit digs it), no teleport lands there, the locker can't be reached through the wall, and whoever is in there all the same is set down before the door (<see cref="CoilVaultPlayer"/>).</para>
	/// <para><b>The coils</b>: each of the building's own six that kills an enemy has fed (<see cref="Feed"/>), for good: its light is green from then on, and one of the door's six lamps with it. A player's own coil counts for nothing. Which have
	/// fed is one byte, kept, saved and sent with the world by the server alone; a client sees the difference between what it knew and what it hears, wherever it stands, so nobody misses it and nothing has to be sent apart.</para>
	/// </summary>
	public sealed class CoilVault : ModSystem
	{
		/// <summary>On the building's map: the door's upper left tile, the room behind it, and all that is made fast round both.</summary>
		public const int DoorX = 124, DoorY = 15;
		private static readonly Rectangle RoomBox = new(126, 15, 16, 5), ShellBox = new(122, 10, 25, 15);
		public const int FindTiles = 12, Hold = 30, SlideTicks = 110;       // Hold: all six lamps burn for a moment before the jaws move
		public const string TextKey = "Mods.Cogpunk.HellDataCenter.Vault.";
		private static readonly Color Green = new(178, 240, 0), Blue = new(92, 172, 237);
		/// <summary>The lamps' middles on the door, px (art/helldatacenter/make_vault_door_art.py).</summary>
		private static readonly Point[] Lamps = { new(6, 12), new(16, 8), new(26, 12), new(6, 66), new(16, 70), new(26, 66) };

		private static int foundFlag = -1, openFlag = -1;
		private static byte fed;
		// clients: what this one knew last
		private static int seenFed = -1, slide = SlideTicks;
		private static sbyte seenShut = -1;
		private static Asset<Texture2D> door, lamps;

		public static int Coils => L.Coils.Length;
		private static int Everyone => (1 << L.Coils.Length) - 1;

		public static bool Found => foundFlag >= 0 && WorldFlagSystem.Get(foundFlag);
		/// <summary>The quest is done and the door is up.</summary>
		public static bool Open => openFlag >= 0 && WorldFlagSystem.Get(openFlag);
		public static bool Shut => CenterSystem.Exists && !Open;

		public static int FedCount => System.Numerics.BitOperations.PopCount((uint)(fed & Everyone));

		/// <summary>Which of the building's own coils stands with its upper left tile here; -1: none of them.</summary>
		public static int IndexOf(int left, int top) {
			if (CenterSystem.Exists) {
				int x = left - CenterSystem.Area.X, y = top - CenterSystem.Area.Y + PowerPylonTile.Tall - 1;
				for (int k = 0; k < L.Coils.Length; k++) {
					if (L.Coils[k].X == x && L.Coils[k].Y == y) {
						return k;
					}
				}
			}
			return -1;
		}

		public static bool HasFed(int left, int top) => IndexOf(left, top) is >= 0 and int k && (fed >> k & 1) != 0;

		public static Rectangle DoorTiles => CenterSystem.Box(DoorX, DoorY, DoorX + VaultDoorTile.Wide - 1, DoorY + VaultDoorTile.Tall - 1);
		private static Vector2 DoorMiddle => DoorTiles.Center() * 16f;

		private static bool In(Rectangle box, int i, int j) => CenterSystem.Exists && box.Contains(i - CenterSystem.Area.X, j - CenterSystem.Area.Y);

		/// <summary>The door and what is round the room: nothing takes a block or a wall of it while it is shut.</summary>
		public static bool Keeps(int i, int j) => Shut && In(ShellBox, i, j);

		/// <summary>In the room itself, while it is shut.</summary>
		public static bool Within(int i, int j) => Shut && In(RoomBox, i, j);

		public static bool Within(Vector2 world) {
			Point t = world.ToTileCoordinates();
			return Within(t.X, t.Y);
		}

		internal static bool InShell(int x, int y) => ShellBox.Contains(x, y);

		public static string StatusText => Open ? null : Language.GetTextValue(TextKey + "Status", FedCount, Coils);

		public override void Load() {
			foundFlag = WorldFlagSystem.Register("DataCenterVaultFound");
			openFlag = WorldFlagSystem.Register("DataCenterVaultOpen");
			door = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Vault/VaultDoor");
			lamps = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Vault/VaultLamps");
		}

		public override void Unload() {
			foundFlag = openFlag = -1;
			door = lamps = null;
		}

		// ---- kept and sent ----------------------------------------------------------------------------------------------------------------------------------------------

		public override void ClearWorld() {
			fed = 0;
			seenFed = -1;
			seenShut = -1;
			slide = SlideTicks;
		}

		public override void SaveWorldData(TagCompound tag) {
			if (fed != 0) {
				tag["fed"] = fed;
			}
		}

		public override void LoadWorldData(TagCompound tag) => fed = (byte)((tag.ContainsKey("fed") ? tag.GetByte("fed") : 0) & Everyone);

		public override void NetSend(BinaryWriter writer) => writer.Write(fed);

		public override void NetReceive(BinaryReader reader) => fed = (byte)(reader.ReadByte() & Everyone);

		// ---- the server's (or a single player's) side --------------------------------------------------------------------------------------------------------------------------

		/// <summary>As a world is loaded, once the building stands: the door is where it belongs, or, when the quest is done, isn't.</summary>
		internal static void Settle() {
			if (!CenterSystem.Exists) {
				return;
			}
			if (Open) {
				Lift();
				return;
			}
			Rectangle at = DoorTiles;
			int type = ModContent.TileType<VaultDoorTile>();
			for (int i = 0; i < at.Width; i++) {
				for (int j = 0; j < at.Height; j++) {
					if (TileSafety.TryGetTile(at.X + i, at.Y + j, out Tile t, TileSafety.EditMargin)) {
						ushort wall = t.WallType;
						t.ClearTile();
						t.LiquidAmount = 0;
						t.HasTile = true;
						t.TileType = (ushort)type;
						t.TileFrameX = (short)(i * 18);
						t.TileFrameY = (short)(j * 18);
						t.WallType = wall;
					}
				}
			}
			WorldGen.RangeFrame(at.Left - 1, at.Top - 1, at.Right, at.Bottom);
			if ((fed & Everyone) == Everyone) {
				Finish();                                                           // all six had fed, and yet it was shut: a world saved in between
			}
		}

		private static void Lift() {
			Rectangle at = DoorTiles;
			int type = ModContent.TileType<VaultDoorTile>();
			bool any = false;
			for (int i = at.Left; i < at.Right; i++) {
				for (int j = at.Top; j < at.Bottom; j++) {
					if (TileSafety.TryGetTile(i, j, out Tile t, TileSafety.EditMargin) && t.HasTile && t.TileType == type) {
						t.ClearTile();
						any = true;
					}
				}
			}
			if (any) {
				WorldGen.RangeFrame(at.Left - 1, at.Top - 1, at.Right, at.Bottom);
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendTileSquare(-1, at.X - 1, at.Y - 1, at.Width + 2, at.Height + 2);
				}
			}
		}

		/// <summary>The server or a single player: the coil whose upper left tile this is has killed an enemy.</summary>
		internal static void Feed(int left, int top) {
			int k = IndexOf(left, top);
			if (Main.netMode == NetmodeID.MultiplayerClient || k < 0 || Open || (fed >> k & 1) != 0) {
				return;
			}
			fed |= (byte)(1 << k);
			MarkFound();
			Say("Fed", Green, FedCount, Coils);
			if ((fed & Everyone) == Everyone) {
				Finish();
			}
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.WorldData);
			}
		}

		private static void Finish() {
			WorldFlagSystem.Flag(foundFlag) = true;
			WorldFlagSystem.Flag(openFlag) = true;
			Lift();
			Say("Opens", Green);
		}

		private static void MarkFound() {
			if (!Found) {
				WorldFlagSystem.Flag(foundFlag) = true;
				Say("Found", Blue);
			}
		}

		public override void PostUpdateWorld() {
			if (Main.netMode == NetmodeID.MultiplayerClient || Found || !Shut || Main.GameUpdateCount % 30 != 0) {
				return;
			}
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && Vector2.DistanceSquared(player.Center, DoorMiddle) < FindTiles * 16f * FindTiles * 16f) {
					MarkFound();
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendData(MessageID.WorldData);
					}
					return;
				}
			}
		}

		private static void Say(string key, Color colour, params object[] with) {
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(TextKey + key, with), colour);
			}
			else {
				Main.NewText(Language.GetTextValue(TextKey + key, with), colour);
			}
		}

		// ---- seen ---------------------------------------------------------------------------------------------------------------------------------------------------------------

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gameMenu || !CenterSystem.Exists) {
				return;
			}
			if (seenFed >= 0 && seenFed != fed) {
				for (int k = 0; k < L.Coils.Length; k++) {
					if ((fed >> k & 1) != 0 && (seenFed >> k & 1) == 0) {
						Drink(k);
					}
				}
			}
			seenFed = fed;
			slide = Math.Min(SlideTicks, slide + 1);
			if (seenShut == 1 && Open) {
				slide = 0;
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.4f, Volume = 0.7f }, DoorMiddle);
			}
			if (slide == Hold) {
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.7f, Volume = 0.7f }, DoorMiddle);
				SoundEngine.PlaySound(SoundID.Thunder with { Pitch = 0.2f, Volume = 0.6f, Type = SoundType.Sound }, DoorMiddle);
				if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Vector2.DistanceSquared(Main.LocalPlayer.Center, DoorMiddle) < 70f * 16f * 70f * 16f) {
					Main.instance.CameraModifiers.Add(new PunchCameraModifier(DoorMiddle, Vector2.UnitY, 4f, 6f, (SlideTicks - Hold) / 2, 70f * 16f, "Cogpunk:CoilVault"));
				}
			}
			seenShut = (sbyte)(Open ? 0 : 1);
			if (slide is > Hold and < SlideTicks && slide % 3 == 0 && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(DoorTiles.TopLeft() * 16f, 32, 80, Main.rand.NextBool() ? DustID.CursedTorch : DustID.Smoke, out Dust d)) {
				d.noGravity = true;
				d.velocity = Main.rand.NextVector2Circular(2f, 2f);
			}
		}

		/// <summary>A coil has fed: what it took runs up it, green.</summary>
		private static void Drink(int k) {
			Vector2 foot = new((CenterSystem.Area.X + L.Coils[k].X) * 16f + PowerPylonTile.Wide * 8f, (CenterSystem.Area.Y + L.Coils[k].Y + 1) * 16f);
			if (Vector2.DistanceSquared(Main.LocalPlayer.Center, foot) > 100f * 16f * 100f * 16f) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item122 with { Pitch = -0.3f, Volume = 0.6f }, foot);
			SoundEngine.PlaySound(SoundID.DD2_EtherianPortalSpawnEnemy with { Pitch = 0.5f, Volume = 0.7f }, foot);
			for (int q = 0; q < 46 && CogpunkClientConfig.RollEffect(); q++) {
				if (SafeSpawn.TryNewDust(foot - new Vector2(26f, Main.rand.NextFloat(PowerPylonTile.Tall * 16f)), 52, 4, DustID.CursedTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = new Vector2(Main.rand.NextFloat(-0.7f, 0.7f), -Main.rand.NextFloat(1.5f, 5.5f));
					d.scale = Main.rand.NextFloat(1f, 1.8f);
				}
			}
		}

		/// <summary>The door's lamps, over its tiles (<see cref="VaultDoorTile.SpecialDraw"/>): one for each coil, green for whoever has fed; now and then current along the seam.</summary>
		internal static void DrawLamps(SpriteBatch sb, int left, int top) {
			Vector2 at = new(left * 16 - (int)Main.screenPosition.X, top * 16 - (int)Main.screenPosition.Y);
			for (int k = 0; k < Lamps.Length && k < L.Coils.Length; k++) {
				Lamp(sb, k, at, 0, (fed >> k & 1) != 0);
			}
			int beat = (int)((Main.GameUpdateCount + 17) % 96);
			if (beat < 14 && LightningFx.Open(sb)) {
				ArcLook look = ArcLook.Of(TeslaBolt.Hue(fed: false), 0.9f * (1f - beat / 14f), Main.GameUpdateCount / 96 % 89);
				(look.Core, look.Strands, look.Sway, look.Wide, look.Glow, look.Forks) = (TeslaBolt.Core(fed: false), 1, 8f, 1f, 8f, 0.2f);
				LightningFx.Arc(sb, at + new Vector2(2f, 40f), at + new Vector2(30f, 40f), look);
				LightningFx.Shut(sb);
			}
		}

		/// <summary>One lamp of the door at <paramref name="at"/>, <paramref name="gone"/> px into the wall with its jaw: only what the opening still shows of it.</summary>
		private static void Lamp(SpriteBatch sb, int k, Vector2 at, int gone, bool on) {
			int y = Lamps[k].Y + (k < 3 ? -gone : gone) - 4, cut = Math.Max(0, -y), tall = Math.Min(8 - cut, 80 - y);
			if (tall <= 0) {
				return;
			}
			Vector2 p = at + new Vector2(Lamps[k].X, y + 4);
			if (on) {
				TeslaCoilArt.Halo(sb, p, 44f, TeslaBolt.Hue(fed: true), (0.55f + 0.12f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f + k)) * tall / 8f);
			}
			if (lamps?.IsLoaded == true) {
				sb.Draw(lamps.Value, p + new Vector2(-4f, cut - 4f), new Rectangle(on ? 10 : 0, cut, 8, tall), on ? Color.White : Lighting.GetColor(DoorTiles.Center));
			}
		}

		/// <summary>The door as it goes: its tiles are gone at once, its two jaws take a moment, the upper one into the ceiling, the lower one into the floor, their lamps with them.</summary>
		public override void PostDrawTiles() {
			if (Main.dedServ || slide >= SlideTicks || !CenterSystem.Exists || door?.IsLoaded != true) {
				return;
			}
			Rectangle tiles = DoorTiles;
			Vector2 at = tiles.TopLeft() * 16f - Main.screenPosition;
			if (at.X < -100f || at.Y < -140f || at.X > Main.screenWidth + 60f || at.Y > Main.screenHeight + 60f) {
				return;
			}
			float t = Math.Max(0, slide - Hold) / (float)(SlideTicks - Hold);
			int gone = (int)(MathF.Pow(t, 1.7f) * 20f) * 2;                           // px of each jaw's 40, whole art pixels
			Color light = Lighting.GetColor(tiles.Center);
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				at = new Vector2((int)at.X, (int)at.Y);
				if (gone < 40) {
					sb.Draw(door.Value, at, new Rectangle(0, gone, 32, 40 - gone), light);
					sb.Draw(door.Value, at + new Vector2(0f, 40f + gone), new Rectangle(0, 40, 32, 40 - gone), light);
					for (int k = 0; k < Lamps.Length; k++) {
						Lamp(sb, k, at, gone, on: true);
					}
				}
			}
			finally {
				sb.End();
			}
		}
	}

	/// <summary>The owner's client: nobody stands in the shut room, or has their hand in its locker.</summary>
	public sealed class CoilVaultPlayer : ModPlayer
	{
		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer || Player.dead || Player.ghost || !CoilVault.Shut) {
				return;
			}
			if (Player.chest >= 0 && Player.chest < Main.maxChests && Main.chest[Player.chest] is Chest open && CoilVault.Within(open.x, open.y)) {
				Player.chest = -1;
				Recipe.FindRecipes();
			}
			if (CoilVault.Within(Player.Center)) {
				Rectangle door = CoilVault.DoorTiles;
				Player.RemoveAllGrapplingHooks();
				Player.position = new Vector2(door.Left * 16f - Player.width - 24f, door.Bottom * 16f - Player.height - 1f);
				Player.oldPosition = Player.position;
				Player.velocity = Vector2.Zero;
				Player.fallStart = (int)(Player.position.Y / 16f);
			}
		}
	}
}
