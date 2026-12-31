using System;
using System.IO;
using Cogpunk.Content.Bosses.LethalLearningMechanism;
using Cogpunk.Content.Secrets.Generation;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// A curtain of aether light stands in each of the Fundamental Ruins' two entrances until the world has defeated all four
	/// mechanical bosses (<see cref="Opened"/>; 0.94.0, user: "make so the ruins now only open after all 4 mech bosses are
	/// defeated"; the first of them until then). Both wards then shatter. In an older world they stand again until the fourth falls.
	/// <para><b>Blocking</b>: the ruins' bricks can't be mined or blown up, so the entrances are the only ways in. A player
	/// coming in through one is thrown back out (<see cref="TryRepel"/>: the owner's client, where vanilla moves players;
	/// the bounce reaches the others with the position), hooks let go, with a ripple of light where they touched it (sent to
	/// the others: <see cref="RuinsWardTouchPacket"/>). Since 0.100.0 whoever is in one of the rooms all the same (they sank through the
	/// roof in shimmer, dug in with a Drill Containment Unit, or were in there before the ruins had to wait for the fourth boss) is set down before the nearer entrance (<see cref="PutOut"/>), as the disposal facility and the
	/// data center do it. No teleport lands in a room from outside while the wards stand (<see
	/// cref="FundamentalRuinsWardPlayer.CanBeTeleportedTo"/>), as vanilla keeps the rods out of the Jungle Temple; until 0.100.0 somebody who stood in the rock between the rooms counted as inside.</para>
	/// <para><b>Drawing</b> (clients): an additive shader quad over each entrance after the tiles (<c>Assets/Effects/RuinsWard</c>,
	/// art/effects/RuinsWard.fx): a bright core on the ruins' boundary, banded glow, rune-hexes rising through it, sparks,
	/// emitter nodes at its ends, the touch's rings, breaking into shards as it falls; banded bars when the shader is
	/// missing. The entrances glow (<see cref="Lighting.AddLight(Vector2, float, float, float)"/>).</para>
	/// </summary>
	public sealed class FundamentalRuinsWards : ModSystem
	{
		public const int Count = 2;
		public const float RepelSpeed = 7f, RepelLift = 3.5f, Slack = 8f;
		public const int TouchCooldownTicks = 12, RippleTicks = 32, ShatterTicks = 48;
		public const float QuadHalfWidth = 28f, QuadMargin = 16f;
		public const float LightRange = 120f * 16f;

		private static Asset<Effect> shader;
		private static readonly int[] wardX = new int[Count], wardTop = new int[Count], wardBottom = new int[Count], wardIn = new int[Count];
		private static bool geometry;
		private static Rectangle geometryFor;
		private static readonly Vector2[] ripplePos = new Vector2[Count];
		private static readonly int[] rippleAge = { RippleTicks, RippleTicks };
		private static sbyte seenUp = -1;                         // clients: -1 not yet, 0 down, 1 up
		private static int shatterAge = ShatterTicks;            // clients: ticks since this client saw them fall
		private static bool checkedOnce, wasUp;                  // the server (or a single player): the last tick's state
		private static uint saidAt;                              // the toucher's client: when the ward last said why
		public const int SayEveryTicks = 120;
		internal const string RequirementMessageKey = "Mods.Cogpunk.Secrets.RuinsWardSay";

		public static readonly SoundStyle Zap = SoundID.Item93 with { Pitch = 0.35f, Volume = 0.55f, MaxInstances = 2 };

		/// <summary>The Destroyer, the Twins, Skeletron Prime and the Lethal Learning Mechanism have all fallen in this world.</summary>
		public static bool Opened => MechProgression.AllFour;

		/// <summary>The wards stand until then.</summary>
		public static bool Up => FundamentalRuinsSystem.Exists && !Opened;

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/RuinsWard")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/RuinsWard");
			}
		}

		public override void Unload() {
			shader = null;
		}

		public override void ClearWorld() {
			geometry = false;
			geometryFor = default;
			seenUp = -1;
			shatterAge = ShatterTicks;
			checkedOnce = wasUp = false;
			rippleAge[0] = rippleAge[1] = RippleTicks;
		}

		/// <summary>The wards' tiles for the loaded ruins: the outer boundary of the map's first and last columns, as tall as the
		/// <c>E</c> cells there (worked out once per ruins, from the layout itself).</summary>
		private static bool Geometry() {
			if (!FundamentalRuinsSystem.Exists) {
				return geometry = false;
			}
			Rectangle area = FundamentalRuinsSystem.Area;
			if (geometry && geometryFor == area) {
				return true;
			}
			int first = -1, last = -1;
			for (int row = 0; row < FundamentalRuinsLayout.Height && row < FundamentalRuinsLayout.Rows.Length; row++) {
				string r = FundamentalRuinsLayout.Rows[row];
				if (r.Length > 0 && r[0] == 'E') {
					if (first < 0) {
						first = row;
					}
					last = row;
				}
			}
			if (first < 0) {
				return geometry = false;
			}
			int top = area.Y + first * FundamentalRuinsLayout.Cell, bottom = area.Y + (last + 1) * FundamentalRuinsLayout.Cell;
			wardX[0] = area.Left;
			wardIn[0] = 1;
			wardX[1] = area.Right;
			wardIn[1] = -1;
			for (int k = 0; k < Count; k++) {
				wardTop[k] = top;
				wardBottom[k] = bottom;
			}
			geometryFor = area;
			return geometry = true;
		}

		/// <summary>Tiles outside the ruins' boundary that <see cref="TryGetEntrance"/> puts its point (the doorway's mouth).</summary>
		public const int EntranceLead = 3;

		/// <summary>
		/// The middle of entrance <paramref name="k"/> (0: the left, 1: the right) in world px, <see cref="EntranceLead"/> tiles
		/// outside the ruins, where the way in starts (0.29.0: the Mysterious Map leads there). False without ruins.
		/// </summary>
		public static bool TryGetEntrance(int k, out Vector2 world) {
			world = default;
			if (k < 0 || k >= Count || !Geometry()) {
				return false;
			}
			world = new Vector2((wardX[k] - wardIn[k] * EntranceLead) * 16f, (wardTop[k] + wardBottom[k]) * 8f);
			return true;
		}

		/// <summary>The owner's client, after the player moved (<see cref="FundamentalRuinsWardPlayer"/>): a player who was outside
		/// ward <paramref name="k"/>'s plane last tick and has reached it is thrown back out (one-way: coming from inside, it lets
		/// them go). <paramref name="at"/>: where they touched it.</summary>
		public static bool TryRepel(Player player, int k, out Vector2 at) {
			at = default;
			if (!Geometry() || k < 0 || k >= Count) {
				return false;
			}
			float edge = wardX[k] * 16f, top = wardTop[k] * 16f, bottom = wardBottom[k] * 16f;
			if (player.position.Y + player.height <= top - Slack || player.position.Y >= bottom + Slack) {
				return false;
			}
			int d = wardIn[k];
			float front = d > 0 ? player.position.X + player.width : player.position.X;
			float before = player.oldPosition.X + player.width * 0.5f;
			if ((before - edge) * d >= 0f || (front - edge) * d <= -1f) {
				return false;                                     // it came from inside, or hasn't reached the plane
			}
			player.position.X = d > 0 ? edge - player.width - 2f : edge + 2f;
			player.velocity.X = -d * RepelSpeed;
			player.velocity.Y = Math.Min(player.velocity.Y, -RepelLift);
			player.RemoveAllGrapplingHooks();
			player.fallStart = (int)(player.position.Y / 16f);   // the bounce never counts as a fall
			at = new Vector2(edge, MathHelper.Clamp(player.Center.Y, top, bottom));
			return true;
		}

		/// <summary>The owner's client: they are in there although the wards stand: set down before the nearer entrance. Which one.</summary>
		internal static int PutOut(Player player) {
			if (!Geometry()) {
				return -1;
			}
			int k = Math.Abs(player.Center.X - wardX[0] * 16f) <= Math.Abs(player.Center.X - wardX[1] * 16f) ? 0 : 1, d = wardIn[k];
			player.position = new Vector2(wardX[k] * 16f - d * EntranceLead * 16f - player.width * 0.5f, wardBottom[k] * 16f - player.height - 1f);
			player.oldPosition = player.position;
			player.velocity = new Vector2(-d * RepelSpeed * 0.6f, -RepelLift);
			player.RemoveAllGrapplingHooks();
			player.fallStart = (int)(player.position.Y / 16f);
			return k;
		}

		/// <summary>Clients: ward <paramref name="k"/> was touched at <paramref name="at"/>: its rings, the zap and a spray of its
		/// light; the toucher (<paramref name="local"/>) reads why, and the others hear of it.</summary>
		public static void Touched(int k, Vector2 at, bool local) {
			if (k < 0 || k >= Count || !MathSafety.IsFinite(at)) {
				return;
			}
			if (local && Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<RuinsWardTouchPacket>().Send(k, at.Y);
			}
			if (Main.dedServ) {
				return;
			}
			ripplePos[k] = at;
			rippleAge[k] = 0;
			SoundEngine.PlaySound(Zap, at);
			int d = k < Count ? wardIn[k] : 1;
			for (int i = 0; i < 10 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(4f, 10f), 8, 20, i % 3 == 0 ? DustID.PurificationPowder : DustID.PurpleTorch, out Dust dust)) {
					dust.noGravity = true;
					dust.velocity = new Vector2(-d * Main.rand.NextFloat(1.5f, 4f), Main.rand.NextFloat(-2.5f, 2.5f));
					dust.scale = 1.1f;
				}
			}
			if (local && Main.GameUpdateCount - saidAt >= SayEveryTicks) {
				saidAt = Main.GameUpdateCount;
				CombatText.NewText(new Rectangle((int)at.X - 30, (int)at.Y - 40, 60, 20), new Color(198, 189, 255),
					Language.GetTextValue(RequirementMessageKey));
			}
		}

		/// <summary>The server (or a single player): the chat hears it when the wards fall.</summary>
		public override void PostUpdateWorld() {
			if (!FundamentalRuinsSystem.Exists) {
				return;
			}
			bool up = Up;
			if (checkedOnce && wasUp && !up) {
				Color colour = new(198, 189, 255);
				if (Main.netMode == NetmodeID.Server) {
					ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Mods.Cogpunk.Secrets.RuinsWardsFall"), colour);
				}
				else {
					Main.NewText(Language.GetTextValue("Mods.Cogpunk.Secrets.RuinsWardsFall"), colour);
				}
			}
			wasUp = up;
			checkedOnce = true;
		}

		/// <summary>Clients, every tick: the rings age; wards this client saw standing that have just fallen shatter; standing
		/// (or falling) wards near the player light their entrances.</summary>
		public override void PostUpdateEverything() {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < Count; k++) {
				if (rippleAge[k] < RippleTicks) {
					rippleAge[k]++;
				}
			}
			if (shatterAge < ShatterTicks) {
				shatterAge++;
			}
			if (!Geometry()) {
				return;
			}
			bool up = Up;
			if (seenUp == 1 && !up) {
				Shatter();
			}
			seenUp = (sbyte)(up ? 1 : 0);
			float strength = up ? 1f : 1f - shatterAge / (float)ShatterTicks;
			Player me = Main.LocalPlayer;
			if (strength <= 0f || me == null) {
				return;
			}
			float pulse = strength * (0.85f + 0.15f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f));
			for (int k = 0; k < Count; k++) {
				Vector2 mid = new(wardX[k] * 16f, (wardTop[k] + wardBottom[k]) * 8f);
				if (Vector2.DistanceSquared(me.Center, mid) > LightRange * LightRange) {
					continue;
				}
				for (int y = wardTop[k]; y < wardBottom[k]; y++) {
					Lighting.AddLight(new Vector2(wardX[k] * 16f, y * 16f + 8f), 0.30f * pulse, 0.26f * pulse, 0.62f * pulse);
				}
			}
		}

		/// <summary>This client saw the wards fall: the glass sound and a burst of their light from each, then the curtains break up
		/// (the shader's fade) over <see cref="ShatterTicks"/>.</summary>
		private static void Shatter() {
			shatterAge = 0;
			for (int k = 0; k < Count; k++) {
				Vector2 mid = new(wardX[k] * 16f, (wardTop[k] + wardBottom[k]) * 8f);
				SoundEngine.PlaySound(SoundID.Shatter with { Pitch = -0.2f }, mid);
				for (int i = 0; i < 30; i++) {
					if (SafeSpawn.TryNewDust(new Vector2(wardX[k] * 16f - 8f, wardTop[k] * 16f), 16, (wardBottom[k] - wardTop[k]) * 16,
						DustID.PurificationPowder, out Dust shard)) {
						shard.noGravity = true;
						shard.velocity = new Vector2(Main.rand.NextFloat(-4f, 4f), Main.rand.NextFloat(-3f, 3f));
						shard.scale = 1.3f;
					}
				}
			}
		}

		/// <summary>The curtains, after the tiles: one additive shader batch for every ward on screen (banded bars without the
		/// shader). Begun and ended here (vanilla's rule for this hook), the batch closed even if a draw throws.</summary>
		public override void PostDrawTiles() {
			if (Main.dedServ || !Geometry()) {
				return;
			}
			float fade = Up ? 1f : 1f - shatterAge / (float)ShatterTicks;
			if (fade <= 0f) {
				return;
			}
			bool any = false;
			for (int k = 0; k < Count && !any; k++) {
				any = OnScreen(k);
			}
			if (!any) {
				return;
			}
			Effect fx = shader?.IsLoaded == true ? shader.Value : null;
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
				for (int k = 0; k < Count; k++) {
					if (OnScreen(k)) {
						DrawWard(sb, fx, k, fade, calm);
					}
				}
			}
			finally {
				sb.End();
			}
		}

		private static Rectangle Quad(int k) {
			float edge = wardX[k] * 16f;
			float top = wardTop[k] * 16f - QuadMargin, bottom = wardBottom[k] * 16f + QuadMargin;
			return new Rectangle((int)(edge - QuadHalfWidth), (int)top, (int)(QuadHalfWidth * 2f), (int)(bottom - top));
		}

		private static bool OnScreen(int k) {
			Rectangle q = Quad(k);
			Rectangle screen = new((int)Main.screenPosition.X - 64, (int)Main.screenPosition.Y - 64, Main.screenWidth + 128, Main.screenHeight + 128);
			return screen.Intersects(q);
		}

		private static void DrawWard(SpriteBatch sb, Effect fx, int k, float fade, bool calm) {
			Rectangle q = Quad(k);
			Rectangle dest = new(q.X - (int)Main.screenPosition.X, q.Y - (int)Main.screenPosition.Y, q.Width, q.Height);
			float ripple = rippleAge[k] < RippleTicks ? 1f - rippleAge[k] / (float)RippleTicks : 0f;
			if (fx != null) {
				Vector2 centre = new(q.X + q.Width * 0.5f, q.Y + q.Height * 0.5f);
				fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly + k * 7.3f);
				fx.Parameters["uQuad"]?.SetValue(new Vector2(q.Width, q.Height));
				fx.Parameters["uHalfOpen"]?.SetValue((wardBottom[k] - wardTop[k]) * 8f);
				fx.Parameters["uRipple"]?.SetValue(new Vector4(ripplePos[k].X - centre.X, ripplePos[k].Y - centre.Y, ripple, 0f));
				fx.Parameters["uFade"]?.SetValue(fade);
				fx.Parameters["uCalm"]?.SetValue(calm ? 1f : 0f);
				sb.Draw(TextureAssets.MagicPixel.Value, dest, new Color(198, 189, 255));
				return;
			}
			// no shader: a core and two glow bands, pulsing
			float pulse = fade * (0.8f + 0.2f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f)) + ripple * 0.4f;
			int mid = dest.X + dest.Width / 2;
			int top = dest.Y + (int)QuadMargin, height = dest.Height - (int)QuadMargin * 2;
			Texture2D px = TextureAssets.MagicPixel.Value;
			sb.Draw(px, new Rectangle(mid - 12, top, 24, height), new Color(34, 26, 69) * pulse);
			sb.Draw(px, new Rectangle(mid - 6, top, 12, height), new Color(70, 58, 147) * pulse);
			sb.Draw(px, new Rectangle(mid - 2, top, 4, height), new Color(198, 189, 255) * pulse);
		}
	}

	/// <summary>Throws a player coming in through a standing ward back out, and whoever is in there all the same with them (the owner's client, after vanilla moved them).</summary>
	public sealed class FundamentalRuinsWardPlayer : ModPlayer
	{
		private int touchCooldown;

		public override void PostUpdate() {
			if (touchCooldown > 0) {
				touchCooldown--;
			}
			if (Player.whoAmI != Main.myPlayer || Player.dead || Player.ghost || !FundamentalRuinsWards.Up) {
				return;
			}
			for (int k = 0; k < FundamentalRuinsWards.Count; k++) {
				if (FundamentalRuinsWards.TryRepel(Player, k, out Vector2 at) && touchCooldown <= 0) {
					touchCooldown = FundamentalRuinsWards.TouchCooldownTicks;
					FundamentalRuinsWards.Touched(k, at, local: true);
				}
			}
			if (FundamentalRuinsSystem.Within(Player.Center) && FundamentalRuinsWards.PutOut(Player) is int by && by >= 0 && touchCooldown <= 0) {
				touchCooldown = FundamentalRuinsWards.TouchCooldownTicks;
				FundamentalRuinsWards.Touched(by, Player.Center, local: true);
			}
		}

		/// <summary>No rod, no potion lands in one of the rooms while the wards stand (vanilla's rods and its search for a good spot both ask).</summary>
		public override bool CanBeTeleportedTo(Vector2 teleportPosition, string context) =>
			!FundamentalRuinsWards.Up || !FundamentalRuinsSystem.Within(teleportPosition + Player.Size * 0.5f) || FundamentalRuinsSystem.Within(Player.Center);
	}

	/// <summary>
	/// What vanilla's own of the ruins' build is, the stone platforms and the spikes, stays where it is as their blocks do (<see cref="Core.Templates.GuardedTile"/>; 0.100.0), until somebody comes with a Drill Containment Unit:
	/// where their map has one (<see cref="FundamentalRuinsLayout"/>, either way round), so that a player's own platform there is theirs to take up again. The arena's come and go with its fights.
	/// </summary>
	public sealed class RuinsKeep : GlobalTile
	{
		public override void Load() => Core.Systems.ActuatorGuard.Keep(static (i, j) => Kept(i, j, Main.tile[i, j].TileType));

		private static bool Kept(int i, int j, int type) => type is TileID.Platforms or TileID.Spikes && FundamentalRuinsSystem.ContainsTile(new Point(i, j))
			&& (type == TileID.Spikes ? Drawn(i, j, '^') : Main.tile[i, j].TileFrameY == FundamentalRuinsPass.StonePlatformStyle * 18 && Drawn(i, j, '='));

		/// <summary>The map has this at the tile's cell, as it is drawn or mirrored (which of the two a world got isn't kept).</summary>
		private static bool Drawn(int i, int j, char what) {
			Rectangle area = FundamentalRuinsSystem.Area;
			int row = (j - area.Y) / FundamentalRuinsLayout.Cell, column = (i - area.X) / FundamentalRuinsLayout.Cell;
			if (row < 0 || row >= FundamentalRuinsLayout.Rows.Length || column < 0 || column >= FundamentalRuinsLayout.Width) {
				return false;
			}
			string line = FundamentalRuinsLayout.Rows[row];
			return line[column] == what || line[FundamentalRuinsLayout.Width - 1 - column] == what;
		}

		private static bool Stays(int i, int j, int type) => Kept(i, j, type) && !Core.Systems.DungeonDrill.Digs(i, j);

		public override bool CanKillTile(int i, int j, int type, ref bool blockDamaged) => !Stays(i, j, type);

		public override bool CanExplode(int i, int j, int type) => !Kept(i, j, type);

		public override bool CanReplace(int i, int j, int type, int tileTypeBeingPlaced) => !Kept(i, j, type);

		public override bool Slope(int i, int j, int type) => !Kept(i, j, type);

		public override void KillTile(int i, int j, int type, ref bool fail, ref bool effectOnly, ref bool noItem) => fail |= Stays(i, j, type);
	}

	/// <summary>A client was thrown back by ward k at height y (a byte and a float): the server passes it to the others, who show
	/// the ward's rings there. Purely a look: the bounce itself travels with the player's position.</summary>
	public sealed class RuinsWardTouchPacket : CogpunkPacket
	{
		public void Send(int ward, float y, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((byte)ward);
			packet.Write(y);
			packet.Send(-1, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int ward = reader.ReadByte();
			float y = reader.ReadSingle();
			if (ward >= FundamentalRuinsWards.Count || !float.IsFinite(y) || !FundamentalRuinsSystem.Exists) {
				return;
			}
			if (Main.netMode == NetmodeID.Server) {
				if (sender >= 0 && sender < Main.maxPlayers && Main.player[sender].active) {
					Send(ward, y, sender);
				}
				return;
			}
			float x = ward == 0 ? FundamentalRuinsSystem.Area.Left * 16f : FundamentalRuinsSystem.Area.Right * 16f;
			FundamentalRuinsWards.Touched(ward, new Vector2(x, y), local: false);
		}
	}
}
