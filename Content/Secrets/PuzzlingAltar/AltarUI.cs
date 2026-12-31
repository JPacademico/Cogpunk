using System;
using System.Collections.Generic;
using Cogpunk.Content.Ascension.UI;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.UI;
using Art = Cogpunk.Content.Secrets.PuzzlingAltar.AltarArtData;

namespace Cogpunk.Content.Secrets.PuzzlingAltar
{
	/// <summary>
	/// Opens and closes the Puzzling Altar's window and lays it on the screen right after vanilla's inventory: a right click on the altar opens it with the bag; another one, the bag closing, walking out of reach, a chest, a talk or death close
	/// it. It holds nothing: what somebody carries of the drawing goes on the altar, which the server keeps (<see cref="PuzzlingAltarSystem.Lay"/>), and stays there.
	/// </summary>
	public sealed class AltarUISystem : ModSystem
	{
		public static bool IsOpen { get; private set; }
		private static GameInterfaceLayer layer;

		public override void Load() {
			if (!Main.dedServ) {
				AltarUI.Load();
			}
		}

		public override void Unload() {
			IsOpen = false;
			layer = null;
			AltarUI.Unload();
		}

		public override void ClearWorld() {
			IsOpen = false;
			AltarUI.Forget();
		}

		/// <summary>The local player right-clicked the altar.</summary>
		public static void Toggle() {
			if (IsOpen) {
				Close();
				return;
			}
			if (!PuzzlingAltarSystem.Stands || PuzzlingAltarSystem.Done) {
				return;
			}
			Player player = Main.LocalPlayer;
			if (player.chest != -1) {
				player.chest = -1;
				Recipe.FindRecipes();
			}
			if (player.talkNPC != -1) {
				player.SetTalkNPC(-1);
				Main.npcChatText = "";
			}
			Main.editSign = false;
			Main.playerInventory = true;
			IsOpen = true;
			AltarUI.OnOpen();
			SoundEngine.PlaySound(SoundID.MenuOpen);
		}

		public static void Close() {
			if (IsOpen) {
				IsOpen = false;
				SoundEngine.PlaySound(SoundID.MenuClose);
			}
		}

		/// <summary>The drawing is whole, whoever has set the last piece: a window that is open shows it before it goes.</summary>
		internal static void Finish() {
			if (IsOpen) {
				AltarUI.Finish();
			}
		}

		public override void UpdateUI(GameTime gameTime) {
			if (!IsOpen || Main.gameMenu) {
				return;
			}
			Player player = Main.LocalPlayer;
			bool stays = AltarUI.Finishing || PuzzlingAltarSystem.Stands && StationReach.InReach(player, PuzzlingAltarSystem.Altar, PuzzlingAltarTile.Wide, PuzzlingAltarTile.Tall);
			if (Main.playerInventory && !player.dead && player.chest == -1 && player.talkNPC == -1 && !Main.editSign && stays) {
				AltarUI.Tick();
			}
			else {
				Close();
			}
		}

		public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers) {
			int inventory = layers.FindIndex(static l => l.Name == "Vanilla: Inventory");
			if (inventory < 0) {
				return;
			}
			layer ??= new LegacyGameInterfaceLayer("Cogpunk: Puzzling Altar", static () => {
				if (IsOpen && Main.playerInventory) {
					AltarUI.Draw(Main.spriteBatch);
				}
				return true;
			}, InterfaceScaleType.UI);
			layers.Insert(inventory + 1, layer);
		}
	}

	/// <summary>
	/// The window: on the left the tablet's bed, on the right the tray with the pieces that lie on the altar; of a missing one only its shadow, which says where to look for it. A piece is dragged with the left button and turned a quarter with
	/// the right one, in the hand or on the table; let go near its place and the right way up, it stays there: the server is told (<see cref="PuzzlingAltarSystem.Place"/>), and everybody has it in place. Where the loose ones lie, and how they are
	/// turned, is this player's alone and kept until they leave the world.
	/// </summary>
	internal static class AltarUI
	{
		/// <summary>Px from its place at which a piece goes in by itself.</summary>
		public const int Snap = 18, FinishTicks = 120;
		private const int WaitTicks = 90;                        // for the server's word that a piece is in place
		private static readonly Point[] Rest = { new(422, 166), new(484, 100), new(484, 224), new(360, 224), new(360, 100) };

		private static readonly Point[] at = new Point[Art.Pieces];
		private static readonly byte[] turn = new byte[Art.Pieces];
		private static readonly int[] order = { 1, 2, 3, 4, 0 };       // from the lowest to the uppermost
		private static readonly int[] waits = new int[Art.Pieces];      // ticks it has been shown in place ahead of the server
		private static readonly int[] glows = new int[Art.Pieces];      // ticks since it went in
		private static bool dealt;
		private static int held = -1, finish, askIn, wordsOf = -1;
		private static Point grip;
		private static string title = "", left = "";
		private static string[] help = Array.Empty<string>(), whole = Array.Empty<string>();
		private static readonly string[] hints = new string[Art.Pieces];
		private static Asset<Texture2D> window, stones, lines;

		public static bool Finishing => finish > 0;

		public static void Load() {
			const string Dir = "Cogpunk/Content/Secrets/PuzzlingAltar/";
			window = DepthLayers.RequestOptional(Dir + "AltarWindow");
			stones = DepthLayers.RequestOptional(Dir + "RunicPieces");
			lines = DepthLayers.RequestOptional(Dir + "RunicPieces_Glow");
		}

		public static void Unload() {
			window = stones = lines = null;
			Forget();
		}

		/// <summary>Another world: the pieces are dealt anew.</summary>
		public static void Forget() {
			dealt = false;
			held = -1;
			finish = 0;
			Array.Clear(waits);
			Array.Fill(glows, 1000);
		}

		private static string Say(string key, params object[] with) => Language.GetTextValue(PuzzlingAltarSystem.TextKey + key, with);

		public static void OnOpen() {
			held = -1;
			finish = askIn = 0;
			wordsOf = -1;
			if (!dealt) {
				dealt = true;
				for (int k = 0; k < Art.Pieces; k++) {
					at[k] = Rest[k];
					turn[k] = (byte)(1 + Main.rand.Next(3));                       // never the right way up
				}
			}
			title = Say("Title");
			help = AscensionArt.Wrapped(Say("Help"), Art.Words.Width - 16f, 0.72f);
			whole = AscensionArt.Wrapped(Say("Whole"), Art.Words.Width - 16f, 0.72f);
			for (int k = 1; k < Art.Pieces; k++) {
				hints[k] = Say("Hint" + k);
			}
		}

		public static void Finish() {
			finish = 1;
			held = -1;
		}

		private static Point Corner => new(73, (int)Math.Max(8f, Math.Min(Main.instance.invBottom + 10f, Main.screenHeight - Art.WindowH - 6f)));

		/// <summary>In its place, as far as this player sees: so the server says, or they have just put it there.</summary>
		private static bool In(int k) => PuzzlingAltarSystem.Placed(k) || waits[k] > 0 || finish > 0;

		// ---- once a tick ----------------------------------------------------------------------------------------------------------------------------------------------

		public static void Tick() {
			for (int k = 0; k < Art.Pieces; k++) {
				bool was = In(k);
				waits[k] = PuzzlingAltarSystem.Placed(k) ? 0 : Math.Max(0, waits[k] - 1);
				glows[k] = Math.Min(1000, glows[k] + 1);
				if (!was && In(k)) {
					Settled(k);                                                      // somebody else has put it in
				}
				else if (was && !In(k)) {
					(at[k], turn[k]) = (Rest[k], 0);                                 // the server didn't take it: it lies in the tray again
				}
			}
			if (finish > 0) {
				if (++finish > FinishTicks) {
					finish = 0;
					AltarUISystem.Close();
				}
				return;
			}
			if (held >= 0 && (!PuzzlingAltarSystem.Laid(held) || In(held))) {
				held = -1;
			}
			if (--askIn <= 0) {
				askIn = 20;
				Bring();
			}
		}

		/// <summary>What this player carries of the drawing goes on the altar; the items crumble once the server has said so.</summary>
		private static void Bring() {
			Player player = Main.LocalPlayer;
			if (Main.mouseItem.ModItem is RunicPiece hand && PuzzlingAltarSystem.Laid(hand.Index)) {
				Main.mouseItem.TurnToAir();
			}
			bool any = false;
			for (int k = 0; k < player.inventory.Length && !any; k++) {
				any = player.inventory[k].ModItem is RunicPiece piece && !PuzzlingAltarSystem.Laid(piece.Index);
			}
			if (!any) {
				return;
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<AltarHandPacket>().Send(AltarHandPacket.LayAll);
			}
			else {
				PuzzlingAltarSystem.Lay(player);
			}
			SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.4f });
		}

		private static void Settled(int k) {
			glows[k] = 0;
			SoundEngine.PlaySound(SoundID.Tink with { Pitch = 0.2f });
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.3f + 0.15f * PuzzlingAltarSystem.LaidCount, Volume = 0.45f });
		}

		// ---- the hand ------------------------------------------------------------------------------------------------------------------------------------------------

		/// <summary>Whether a piece covers a point of the window (px from its corner), however it is turned.</summary>
		internal static bool Covers(int k, Point p) {
			int dx = p.X - at[k].X, dy = p.Y - at[k].Y;
			for (int q = 0; q < turn[k]; q++) {
				(dx, dy) = (dy, -dx);                                             // back a quarter
			}
			int column = (dx + Art.CellPx / 2) >> 2, row = (dy + Art.CellPx / 2) >> 2;
			return column >= 0 && row >= 0 && column < 32 && row < 32 && (Art.Covers[k][row] >> (31 - column) & 1u) != 0;
		}

		private static int Under(Point p) {
			for (int k = order.Length - 1; k >= 0; k--) {
				if (PuzzlingAltarSystem.Laid(order[k]) && !In(order[k]) && Covers(order[k], p)) {
					return order[k];
				}
			}
			return -1;
		}

		private static void Raise(int piece) {
			int k = Array.IndexOf(order, piece);
			for (; k >= 0 && k < order.Length - 1; k++) {
				(order[k], order[k + 1]) = (order[k + 1], piece);
			}
		}

		private static Point Home(int k) => new(Art.Board.X + Art.Home[k].X, Art.Board.Y + Art.Home[k].Y);

		private static void Hand(Point mouse) {
			if (held < 0) {
				int under = Under(mouse);
				if (under >= 0 && Main.mouseLeft && Main.mouseLeftRelease) {
					Main.mouseLeftRelease = false;
					held = under;
					grip = new Point(at[under].X - mouse.X, at[under].Y - mouse.Y);
					Raise(under);
					SoundEngine.PlaySound(SoundID.Grab);
				}
				else if (under >= 0 && Main.mouseRight && Main.mouseRightRelease) {
					Turn(under, mouse);
				}
				return;
			}
			if (Main.mouseRight && Main.mouseRightRelease) {
				Turn(held, mouse);
			}
			at[held] = new Point(Math.Clamp(mouse.X + grip.X, 24, Art.WindowW - 24), Math.Clamp(mouse.Y + grip.Y, 40, Art.WindowH - 24));
			if (!Main.mouseLeft) {
				Drop(held);
				held = -1;
			}
		}

		/// <summary>A quarter turn to the right, about the piece's own middle; one in the hand stays under it.</summary>
		private static void Turn(int k, Point mouse) {
			Main.mouseRightRelease = false;
			turn[k] = (byte)((turn[k] + 1) % 4);
			if (k == held) {
				grip = new Point(-grip.Y, grip.X);
				at[k] = new Point(mouse.X + grip.X, mouse.Y + grip.Y);
			}
			Raise(k);
			SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.3f });
		}

		/// <summary>Let go: near its place and the right way up it goes in.</summary>
		internal static bool Drop(int k) {
			Point home = Home(k);
			if (turn[k] != 0 || Math.Abs(at[k].X - home.X) > Snap || Math.Abs(at[k].Y - home.Y) > Snap) {
				SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.5f, Volume = 0.5f });
				return false;
			}
			waits[k] = WaitTicks;
			Settled(k);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<AltarHandPacket>().Send((byte)k);
			}
			else {
				PuzzlingAltarSystem.Place(Main.LocalPlayer, k);
			}
			return true;
		}

		// ---- drawn, in UI scale ----------------------------------------------------------------------------------------------------------------------------------------

		public static void Draw(SpriteBatch sb) {
			Point o = Corner;
			Rectangle all = new(o.X, o.Y, Art.WindowW, Art.WindowH);
			Point mouse = new(Main.mouseX - o.X, Main.mouseY - o.Y);
			bool over = AscensionArt.Over(all);
			if (over || held >= 0) {
				Main.LocalPlayer.mouseInterface = true;
			}
			if (finish <= 0 && (over || held >= 0)) {
				Hand(mouse);
			}
			AscensionArt.Slab(sb, window, all);
			AscensionArt.Text(sb, title, new Vector2(o.X + Art.WindowW / 2, o.Y + 5), AscensionArt.Title, 0.95f, centred: true);
			float clock = Main.GlobalTimeWrappedHourly;
			for (int k = 0; k < Art.Pieces; k++) {
				if (In(k)) {
					float fresh = glows[k] < 40 ? 1f - glows[k] / 40f : 0f, breath = finish > 0 ? Ending() : 0.42f + 0.14f * MathF.Sin(clock * 1.6f + k * 1.3f);
					Piece(sb, o, k, Home(k), 0, Color.White, Math.Max(breath, fresh));
				}
			}
			if (finish > 0) {
				Words(sb, o, whole, AscensionArt.Title);
				return;
			}
			int missing = -1, point = held >= 0 ? held : over ? Under(mouse) : -1;
			for (int k = 1; k < Art.Pieces; k++) {
				if (!PuzzlingAltarSystem.Laid(k) && !In(k)) {
					Shadow(sb, o, k);
					if (over && held < 0 && point < 0 && Math.Abs(mouse.X - Rest[k].X) < 56 && Math.Abs(mouse.Y - Rest[k].Y) < 56) {
						missing = k;
					}
				}
			}
			foreach (int k in order) {
				if (PuzzlingAltarSystem.Laid(k) && !In(k)) {
					bool lit = k == point;
					Piece(sb, o, k, at[k], turn[k], lit ? Color.White : new Color(216, 218, 226), lit ? 0.85f : 0.30f);
				}
			}
			int gone = Art.Pieces - PuzzlingAltarSystem.LaidCount;
			if (wordsOf != gone) {
				wordsOf = gone;
				left = gone > 0 ? Say("Missing", gone) : "";
			}
			Words(sb, o, help, AscensionArt.Dim);
			if (left.Length > 0) {
				AscensionArt.Text(sb, left, new Vector2(o.X + Art.Words.Center.X, o.Y + Art.Tray.Y + 6), new Color(198, 189, 255), AscensionArt.Fit(left, 0.78f, Art.Tray.Width - 16f), centred: true);
			}
			if (missing >= 0) {
				Main.instance.MouseText(hints[missing]);
			}
		}

		/// <summary>The whole drawing flares up and holds its light until the window goes.</summary>
		private static float Ending() {
			float t = finish / (float)FinishTicks;
			return CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.8f : MathHelper.Clamp(0.4f + t * 3f, 0f, 1f);
		}

		private static void Words(SpriteBatch sb, Point o, string[] text, Color colour) =>
			AscensionArt.Paragraph(sb, text, new Vector2(o.X + Art.Words.X + 8, o.Y + Art.Words.Y + (Art.Words.Height - text.Length * 16) / 2), colour, 0.72f, 16f);

		private static Rectangle Cell(int k) => new(k * Art.Stride, 0, Art.CellPx, Art.CellPx);

		private static void Piece(SpriteBatch sb, Point o, int k, Point where, int quarters, Color tint, float light) {
			if (stones?.IsLoaded != true) {
				sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle(o.X + where.X - 24, o.Y + where.Y - 24, 48, 48), new Rectangle(0, 0, 1, 1), new Color(46, 58, 100));
				return;
			}
			Vector2 p = new(o.X + where.X, o.Y + where.Y), middle = new(Art.CellPx / 2f);
			sb.Draw(stones.Value, p, Cell(k), tint, quarters * MathHelper.PiOver2, middle, 1f, SpriteEffects.None, 0f);
			if (lines?.IsLoaded == true) {
				sb.Draw(lines.Value, p, Cell(k), Color.White * light, quarters * MathHelper.PiOver2, middle, 1f, SpriteEffects.None, 0f);
			}
		}

		/// <summary>Where a missing piece will lie: its shape, dark, and a question mark.</summary>
		private static void Shadow(SpriteBatch sb, Point o, int k) {
			if (stones?.IsLoaded == true) {
				sb.Draw(stones.Value, new Vector2(o.X + Rest[k].X, o.Y + Rest[k].Y), Cell(k), new Color(30, 32, 44, 255), 0f, new Vector2(Art.CellPx / 2f), 1f, SpriteEffects.None, 0f);
			}
			AscensionArt.Text(sb, "?", new Vector2(o.X + Rest[k].X, o.Y + Rest[k].Y - 14), new Color(124, 107, 224), 1f, centred: true);
		}
	}
}
