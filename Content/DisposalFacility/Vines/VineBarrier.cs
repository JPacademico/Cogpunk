using System;
using System.IO;
using Cogpunk.Content.DisposalFacility.Generation;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Vines
{
	/// <summary>
	/// The vines in the Ancient Disposal Facility's mouth (0.75.0, user: "lock it with some protective vines barrier (cool effect anbd knockback like our
	/// other barrier for the fundamental ruins) that is liberated once plantera is defeated, ensure breaking blocks security so players jund dont bypass the
	/// vines"): Plantera's own growth, plaited from the lintel to the sill, for as long as she lives in this world.
	/// <list type="bullet">
	/// <item><b>Blocking</b> (<see cref="TryRepel"/>, on the owner's client, where vanilla moves players; it reaches the others with the position): whoever
	/// comes to them is thrown back out, hooks let go, and a tendril cracks after them (sent to the others: <see cref="VineTouchPacket"/>).</item>
	/// <item><b>No way round</b>: nothing the facility is made of can be broken (<see cref="FacilitySystem.Guards"/>), no teleport lands behind them
	/// (<see cref="Walls.FacilityWall.CanBeTeleportedTo"/>), and whoever is in there all the same, however they came, is set down outside
	/// (<see cref="VineBarrierPlayer"/>).</item>
	/// <item><b>Their death</b>: when Plantera falls the chat hears it, and whoever is near sees them brown from the edges in and fall to pieces.</item>
	/// </list>
	/// Drawn after the tiles from art/disposalfacility/make_vine_barrier_art.py's sheets, lit by the light where they hang, their flowers and sap on top.
	/// </summary>
	public sealed class VineBarrier : ModSystem
	{
		public const float RepelSpeed = 9f, RepelLift = 4f;
		public const int TouchCooldownTicks = 14, SayEveryTicks = 120;
		// the sheet (art/disposalfacility/make_vine_barrier_art.py): px on it
		public const int CellWidth = 112, CellHeight = 200, Stride = 114, LintelInCell = 12;
		public const int Breath = 8, Wither = 9, BreathTicks = 9, WitherTicks = 8;
		public const int LashWidth = 128, LashHeight = 52, LashStride = 54, LashFrames = 7, LashTicks = 3;
		private const int MaxLashes = 4;

		private static Asset<Texture2D> sheet, glow, whip;
		private static readonly Vector2[] lashAt = new Vector2[MaxLashes];
		private static readonly int[] lashAge = { 999, 999, 999, 999 };
		private static int nextLash, flare;
		private static sbyte seenUp = -1;                        // clients: -1 not yet, 0 down, 1 up
		private static int witherAge = 9999;                     // clients: ticks since this client saw them die
		private static bool checkedOnce, wasUp;                  // the server (or a single player): the last tick's state
		private static uint saidAt;

		/// <summary>They stand: there is a facility, and Plantera lives.</summary>
		public static bool Up => FacilitySystem.Exists && !FacilitySystem.Unlocked;

		/// <summary>The side of them a visitor meets (world px).</summary>
		public static float Face => FacilitySystem.Flip ? FacilitySystem.Gate.Right * 16f : FacilitySystem.Gate.Left * 16f;

		public override void Load() {
			const string path = "Cogpunk/Content/DisposalFacility/Vines/";
			sheet = DepthLayers.RequestOptional(path + "VineBarrier");
			glow = DepthLayers.RequestOptional(path + "VineBarrier_Glow");
			whip = DepthLayers.RequestOptional(path + "VineLash");
		}

		public override void Unload() {
			sheet = glow = whip = null;
		}

		public override void ClearWorld() {
			seenUp = -1;
			witherAge = 9999;
			checkedOnce = wasUp = false;
			flare = 0;
			Array.Fill(lashAge, 999);
		}

		/// <summary>The owner's client, after the player moved: one who has come to the vines from outside is thrown back.</summary>
		public static bool TryRepel(Player player, out Vector2 at) {
			at = default;
			Rectangle gate = FacilitySystem.Gate;
			float face = Face, top = gate.Top * 16f, bottom = gate.Bottom * 16f;
			int inwards = FacilitySystem.Inwards;
			if (player.position.Y + player.height <= top - 8f || player.position.Y >= bottom + 8f) {
				return false;
			}
			float front = inwards > 0 ? player.position.X + player.width : player.position.X;
			float before = player.oldPosition.X + player.width * 0.5f;
			if ((before - face) * inwards >= 0f || (front - face) * inwards <= -1f || Math.Abs(before - face) > 40f * 16f) {
				return false;
			}
			player.position.X = inwards > 0 ? face - player.width - 2f : face + 2f;
			player.velocity.X = -inwards * RepelSpeed;
			player.velocity.Y = Math.Min(player.velocity.Y, -RepelLift);
			player.RemoveAllGrapplingHooks();
			player.fallStart = (int)(player.position.Y / 16f);
			at = new Vector2(face, MathHelper.Clamp(player.Center.Y, top + 16f, bottom - 16f));
			return true;
		}

		/// <summary>The owner's client: they are in the facility although the vines stand: set down before its mouth.</summary>
		internal static void PutOut(Player player) {
			Rectangle gate = FacilitySystem.Gate;
			int inwards = FacilitySystem.Inwards;
			player.position = new Vector2(Face - inwards * 34f - player.width * 0.5f, gate.Bottom * 16f - player.height - 1f);
			player.oldPosition = player.position;
			player.velocity = new Vector2(-inwards * RepelSpeed * 0.6f, -RepelLift);
			player.RemoveAllGrapplingHooks();
			player.fallStart = (int)(player.position.Y / 16f);
		}

		/// <summary>Clients: they were touched at height <paramref name="at"/>: a tendril cracks out, leaves fly; the toucher reads why, the others hear of it.</summary>
		public static void Touched(Vector2 at, bool local) {
			if (!MathSafety.IsFinite(at)) {
				return;
			}
			if (local && Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<VineTouchPacket>().Send(at.Y);
			}
			if (Main.dedServ) {
				return;
			}
			lashAt[nextLash] = at;
			lashAge[nextLash] = 0;
			nextLash = (nextLash + 1) % MaxLashes;
			flare = 24;
			SoundEngine.PlaySound(SoundID.Item153 with { Pitch = -0.25f, Volume = 0.8f, MaxInstances = 3 }, at);
			SoundEngine.PlaySound(SoundID.Grass with { Pitch = -0.3f }, at);
			int outwards = -FacilitySystem.Inwards;
			for (int k = 0; k < 16 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(6f, 22f), 12, 44, k % 4 == 0 ? DustID.PinkTorch : DustID.JungleGrass, out Dust d)) {
					d.velocity = new Vector2(outwards * Main.rand.NextFloat(1.5f, 5f), Main.rand.NextFloat(-2.5f, 1.5f));
					d.noGravity = k % 4 == 0;
					d.scale = 1.1f;
				}
			}
			if (local && Main.GameUpdateCount - saidAt >= SayEveryTicks) {
				saidAt = Main.GameUpdateCount;
				CombatText.NewText(new Rectangle((int)at.X - 30, (int)at.Y - 50, 60, 20), new Color(250, 150, 178), Language.GetTextValue("Mods.Cogpunk.DisposalFacility.VinesHold"));
			}
		}

		/// <summary>The server (or a single player): the chat hears it when they die.</summary>
		public override void PostUpdateWorld() {
			if (!FacilitySystem.Exists) {
				return;
			}
			bool up = Up;
			if (checkedOnce && wasUp && !up) {
				Color colour = new(164, 206, 96);
				if (Main.netMode == NetmodeID.Server) {
					ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Mods.Cogpunk.DisposalFacility.VinesWither"), colour);
				}
				else {
					Main.NewText(Language.GetTextValue("Mods.Cogpunk.DisposalFacility.VinesWither"), colour);
				}
			}
			wasUp = up;
			checkedOnce = true;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || !FacilitySystem.Exists) {
				return;
			}
			bool up = Up;
			if (seenUp == 1 && !up) {
				witherAge = 0;
				SoundEngine.PlaySound(SoundID.NPCDeath1 with { Pitch = -0.7f, Volume = 0.7f }, FacilitySystem.Gate.Center.ToWorldCoordinates());
			}
			seenUp = (sbyte)(up ? 1 : 0);
			for (int k = 0; k < MaxLashes; k++) {
				lashAge[k] = Math.Min(999, lashAge[k] + 1);
			}
			flare = Math.Max(0, flare - 1);
			bool dying = !up && witherAge < Wither * WitherTicks;
			if (dying) {
				witherAge++;
			}
			Rectangle gate = FacilitySystem.Gate;
			Vector2 middle = gate.Center.ToWorldCoordinates(0f, 0f);
			if (!up && !dying || Vector2.DistanceSquared(Main.LocalPlayer.Center, middle) > 120f * 16f * 120f * 16f) {
				return;
			}
			float k0 = (up ? 1f : 1f - witherAge / (float)(Wither * WitherTicks)) * (0.85f + 0.15f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.9f)) + flare * 0.02f;
			for (int y = gate.Top; y < gate.Bottom; y += 2) {
				float bud = Math.Abs(y - gate.Center.Y) < 3 ? 1f : 0.45f;
				Lighting.AddLight(new Vector2(middle.X, y * 16f + 8f), 0.62f * bud * k0, 0.30f * k0, 0.40f * bud * k0);
			}
			if ((dying ? 3 : Main.rand.NextBool(26) ? 1 : 0) is int petals && petals > 0) {
				for (int k = 0; k < petals && CogpunkClientConfig.RollEffect(); k++) {
					if (SafeSpawn.TryNewDust(gate.TopLeft() * 16f, gate.Width * 16, gate.Height * 16, dying && k > 0 ? DustID.WoodFurniture : DustID.PinkTorch, out Dust d)) {
						d.velocity = new Vector2(Main.rand.NextFloat(-0.8f, 0.8f), Main.rand.NextFloat(0.2f, 1.1f));
						d.noGravity = !dying;
						d.scale = dying ? 1.1f : 0.8f;
					}
				}
			}
		}

		public override void PostDrawTiles() {
			if (Main.dedServ || !FacilitySystem.Exists || sheet?.IsLoaded != true) {
				return;
			}
			bool up = Up;
			if (!up && witherAge >= Wither * WitherTicks) {
				return;
			}
			Rectangle gate = FacilitySystem.Gate;
			Rectangle screen = new((int)Main.screenPosition.X - 200, (int)Main.screenPosition.Y - 200, Main.screenWidth + 400, Main.screenHeight + 400);
			if (!screen.Intersects(new Rectangle(gate.X * 16, gate.Y * 16, gate.Width * 16, gate.Height * 16))) {
				return;
			}
			int frame = up ? (int)(Main.GameUpdateCount / BreathTicks % Breath) : Breath + Math.Min(Wither - 1, witherAge / WitherTicks);
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				DrawVines(sb, gate, frame);
				DrawLashes(sb);
			}
			finally {
				sb.End();
			}
		}

		private static void DrawVines(SpriteBatch sb, Rectangle gate, int frame) {
			Vector2 corner = new(gate.X * 16f + gate.Width * 8f - CellWidth / 2, gate.Y * 16f - LintelInCell);
			bool flip = FacilitySystem.Flip;
			float shake = flare > 12 ? (flare % 4 < 2 ? 2f : 0f) : 0f;                          // the blow runs through them
			for (int y = 0; y < CellHeight; y += 16) {
				for (int x = 0; x < CellWidth; x += 16) {
					int h = Math.Min(16, CellHeight - y);
					Rectangle source = new(frame * Stride + (flip ? CellWidth - 16 - x : x), y, 16, h);
					Vector2 at = corner + new Vector2(x + shake, y);
					Color light = Lighting.GetColor((int)((at.X + 8f) / 16f), (int)((at.Y + 8f) / 16f));
					sb.Draw(sheet.Value, at - Main.screenPosition, source, light, 0f, Vector2.Zero, 1f, flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
				}
			}
			if (glow?.IsLoaded == true) {
				bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
				float k = Math.Min(1f, 0.75f + 0.25f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.9f) + (calm ? 0f : flare * 0.02f));
				Rectangle whole = new(frame * Stride, 0, CellWidth, CellHeight);
				sb.Draw(glow.Value, corner + new Vector2(shake, 0f) - Main.screenPosition, whole, Color.White * k, 0f, Vector2.Zero, 1f, flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
				if (flare > 0 && !calm) {
					sb.Draw(glow.Value, corner - Main.screenPosition, whole, new Color(255, 200, 220, 0) * (flare / 24f), 0f, Vector2.Zero, 1f, flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
				}
			}
		}

		private static void DrawLashes(SpriteBatch sb) {
			if (whip?.IsLoaded != true) {
				return;
			}
			int outwards = -FacilitySystem.Inwards;
			for (int k = 0; k < MaxLashes; k++) {
				int frame = lashAge[k] / LashTicks;
				if (frame >= LashFrames) {
					continue;
				}
				Rectangle source = new(0, frame * LashStride, LashWidth, LashHeight);
				Vector2 root = lashAt[k] - new Vector2(outwards * 10f, 0f);
				Color light = Color.Lerp(Lighting.GetColor(root.ToTileCoordinates()), Color.White, 0.35f);
				sb.Draw(whip.Value, root - Main.screenPosition, source, light, 0f, new Vector2(outwards > 0 ? 0f : LashWidth, LashHeight / 2f), 1f,
					outwards > 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally, 0f);
			}
		}
	}

	/// <summary>The owner's client, after vanilla moved them: thrown back by the vines, or put out of the facility while they stand.</summary>
	public sealed class VineBarrierPlayer : ModPlayer
	{
		private int touchCooldown;

		public override void PostUpdate() {
			if (touchCooldown > 0) {
				touchCooldown--;
			}
			if (Player.whoAmI != Main.myPlayer || Player.dead || Player.ghost || !VineBarrier.Up) {
				return;
			}
			if (VineBarrier.TryRepel(Player, out Vector2 at)) {
				Crack(at);
			}
			else if (FacilitySystem.Within(Player.Center) || FacilitySystem.Gate.Contains(Player.Center.ToTileCoordinates())) {
				VineBarrier.PutOut(Player);
				Crack(new Vector2(VineBarrier.Face, Player.Center.Y));
			}
		}

		private void Crack(Vector2 at) {
			if (touchCooldown <= 0) {
				touchCooldown = VineBarrier.TouchCooldownTicks;
				VineBarrier.Touched(at, local: true);
			}
		}
	}

	/// <summary>A client was thrown back at height y (one float): the server passes it to the others, who see the tendril there. Only a look: the throw itself
	/// travels with the player's position.</summary>
	public sealed class VineTouchPacket : CogpunkPacket
	{
		public void Send(float y, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write(y);
			packet.Send(-1, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			float y = reader.ReadSingle();
			if (!float.IsFinite(y) || !FacilitySystem.Exists) {
				return;
			}
			Rectangle gate = FacilitySystem.Gate;
			y = MathHelper.Clamp(y, gate.Top * 16f, gate.Bottom * 16f);
			if (Main.netMode == NetmodeID.Server) {
				if (sender >= 0 && sender < Main.maxPlayers && Main.player[sender].active) {
					Send(y, sender);
				}
				return;
			}
			VineBarrier.Touched(new Vector2(VineBarrier.Face, y), local: false);
		}
	}
}
