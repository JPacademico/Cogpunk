using System;
using System.IO;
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
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.HellDataCenter.Gate
{
	/// <summary>
	/// The seal in the Hellish Data Center's gate (0.98.0, user, 2026-12-30: "should only be available after golem is defeated (build cool ifernal barrier effect)"): a sheet of fel fire between two rows of nozzles, the cult's
	/// seal burning in its middle, its eye on whoever stands before it, for as long as the Golem lives in this world.
	/// <list type="bullet">
	/// <item><b>Blocking</b> (<see cref="TryRepel"/>, on the owner's client, where vanilla moves players; it reaches the others with the position): whoever comes to it is thrown back out, hooks let go, and a ring of light
	/// runs through the fire from where they touched it (sent to the others: <see cref="FelGateTouchPacket"/>). It burns nobody.</item>
	/// <item><b>No way round</b>: nothing the building is made of can be broken (<see cref="CenterSystem.Guards"/>), no teleport lands behind it, and whoever is in there all the same, however they came, is set down on the
	/// causeway (<see cref="FelGatePlayer"/>).</item>
	/// <item><b>Its end</b>: when the Golem falls the chat hears it, and whoever is near sees the seal crack and the fire go down (<see cref="FallTicks"/>). The nozzles stay, dark.</item>
	/// </list>
	/// Drawn after the tiles by <c>Assets/Effects/FelGate</c> (art/effects/FelGate.fx); three bars of fire when the shader is missing.
	/// </summary>
	public sealed class FelGate : ModSystem
	{
		public const float RepelSpeed = 9.5f, RepelLift = 4.5f;
		public const int TouchCooldownTicks = 14, SayEveryTicks = 120, RippleTicks = 40, FallTicks = 110;
		/// <summary>Px the fire licks out of the opening to each side.</summary>
		public const int Out = 32;
		public const float LightRange = 130f * 16f;

		public static readonly SoundStyle Break = new("Cogpunk/Assets/Sounds/Ambience/FelGateBreak") { Volume = 0.9f };

		private static Asset<Effect> shader;
		private static Asset<Texture2D> noise, jaw, jawGlow;
		private static Vector2 rippleAt;
		private static int rippleAge = RippleTicks, fallAge = FallTicks;
		private static float look;
		private static sbyte seenUp = -1;                        // clients: -1 not yet, 0 down, 1 up
		private static bool checkedOnce, wasUp;                  // the server (or a single player): the last tick's state
		private static uint saidAt;

		/// <summary>It holds: there is a data center, and the Golem lives.</summary>
		public static bool Up => CenterSystem.Exists && !CenterSystem.Unlocked;

		/// <summary>The side of it a visitor meets (world px).</summary>
		public static float Face => CenterSystem.GateBox.Left * 16f;

		/// <summary>1 while it holds, down to 0 as this client sees it fall.</summary>
		public static float Standing => Up ? 1f : 1f - fallAge / (float)FallTicks;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			if (ModContent.HasAsset("Cogpunk/Assets/Effects/FelGate")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/FelGate");
			}
			noise = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/PlasmaNoise");
			jaw = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Core/GateJaw");
			jawGlow = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Core/GateJaw_Glow");
		}

		public override void Unload() {
			shader = null;
			noise = jaw = jawGlow = null;
		}

		public override void ClearWorld() {
			seenUp = -1;
			rippleAge = RippleTicks;
			fallAge = FallTicks;
			look = 0f;
			checkedOnce = wasUp = false;
		}

		/// <summary>The owner's client, after the player moved: one who has come to it from outside is thrown back.</summary>
		public static bool TryRepel(Player player, out Vector2 at) {
			at = default;
			Rectangle gate = CenterSystem.GateBox;
			float face = Face, top = gate.Top * 16f, bottom = gate.Bottom * 16f;
			if (player.position.Y + player.height <= top - 8f || player.position.Y >= bottom + 8f) {
				return false;
			}
			float front = player.position.X + player.width, before = player.oldPosition.X + player.width * 0.5f;
			if (before >= face || front <= face - 1f || face - before > 40f * 16f) {
				return false;
			}
			player.position.X = face - player.width - 2f;
			player.velocity.X = -RepelSpeed;
			player.velocity.Y = Math.Min(player.velocity.Y, -RepelLift);
			player.RemoveAllGrapplingHooks();
			player.fallStart = (int)(player.position.Y / 16f);
			at = new Vector2(face, MathHelper.Clamp(player.Center.Y, top + 16f, bottom - 16f));
			return true;
		}

		/// <summary>The owner's client: they are in the building although it holds: set down on the causeway before the gate.</summary>
		internal static void PutOut(Player player) {
			Rectangle gate = CenterSystem.GateBox;
			player.position = new Vector2(Face - 40f - player.width * 0.5f, gate.Bottom * 16f - player.height - 1f);
			player.oldPosition = player.position;
			player.velocity = new Vector2(-RepelSpeed * 0.6f, -RepelLift);
			player.RemoveAllGrapplingHooks();
			player.fallStart = (int)(player.position.Y / 16f);
		}

		/// <summary>Clients: it was touched at <paramref name="at"/>: a ring runs through the fire, sparks fly back; the toucher (<paramref name="local"/>) reads why, the others hear of it.</summary>
		public static void Touched(Vector2 at, bool local) {
			if (!MathSafety.IsFinite(at)) {
				return;
			}
			if (local && Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<FelGateTouchPacket>().Send(at.Y);
			}
			if (Main.dedServ) {
				return;
			}
			rippleAt = at;
			rippleAge = 0;
			SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.15f, Volume = 0.8f, MaxInstances = 3 }, at);
			SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.4f, Volume = 0.4f, MaxInstances = 3 }, at);
			for (int k = 0; k < 22 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(10f, 26f), 14, 52, k % 3 == 0 ? DustID.Torch : DustID.CursedTorch, out Dust d)) {
					d.velocity = new Vector2(-Main.rand.NextFloat(2f, 7f), Main.rand.NextFloat(-3.5f, 1.5f));
					d.noGravity = k % 4 != 0;
					d.scale = Main.rand.NextFloat(1.1f, 1.7f);
				}
			}
			if (local && Main.GameUpdateCount - saidAt >= SayEveryTicks) {
				saidAt = Main.GameUpdateCount;
				CombatText.NewText(new Rectangle((int)at.X - 30, (int)at.Y - 50, 60, 20), new Color(178, 240, 0), Language.GetTextValue("Mods.Cogpunk.HellDataCenter.SealHolds"));
			}
		}

		/// <summary>The server (or a single player): the chat hears it when it falls.</summary>
		public override void PostUpdateWorld() {
			if (!CenterSystem.Exists) {
				return;
			}
			bool up = Up;
			if (checkedOnce && wasUp && !up) {
				Color colour = new(178, 240, 0);
				if (Main.netMode == NetmodeID.Server) {
					ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Mods.Cogpunk.HellDataCenter.SealBreaks"), colour);
				}
				else {
					Main.NewText(Language.GetTextValue("Mods.Cogpunk.HellDataCenter.SealBreaks"), colour);
				}
			}
			wasUp = up;
			checkedOnce = true;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || !CenterSystem.Exists) {
				return;
			}
			bool up = Up;
			Rectangle gate = CenterSystem.GateBox;
			Vector2 middle = gate.Center();
			middle *= 16f;
			if (seenUp == 1 && !up) {
				fallAge = 0;
				SoundEngine.PlaySound(Break, middle);
			}
			seenUp = (sbyte)(up ? 1 : 0);
			rippleAge = Math.Min(RippleTicks, rippleAge + 1);
			fallAge = Math.Min(FallTicks, fallAge + 1);
			float standing = Standing;
			Player me = Main.LocalPlayer;
			if (standing <= 0f || me == null || Vector2.DistanceSquared(me.Center, middle) > LightRange * LightRange) {
				return;
			}
			look = MathHelper.Lerp(look, MathHelper.Clamp((me.Center.Y - middle.Y) / 180f, -1f, 1f), 0.08f);
			float k0 = standing * (0.86f + 0.10f * MathF.Sin(Main.GlobalTimeWrappedHourly * 5.3f) + 0.06f * MathF.Sin(Main.GlobalTimeWrappedHourly * 11.7f)) + (rippleAge < RippleTicks ? (1f - rippleAge / (float)RippleTicks) * 0.5f : 0f);
			for (int y = gate.Top; y < gate.Bottom; y += 2) {
				for (int x = gate.Left; x < gate.Right; x += 3) {
					Lighting.AddLight(new Vector2(x * 16f + 8f, y * 16f + 8f), 0.80f * k0, 0.95f * k0, 0.20f * k0);
				}
			}
			// embers off the fire; as it falls, many, and pieces of the seal with them
			int sparks = up ? (Main.rand.NextBool(3) ? 1 : 0) : 4;
			for (int k = 0; k < sparks && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(new Vector2(gate.Left * 16f - 14f, gate.Top * 16f), gate.Width * 16 + 28, gate.Height * 16, Main.rand.NextBool(3) ? DustID.Torch : DustID.CursedTorch, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-0.9f, 0.9f), up ? Main.rand.NextFloat(-2.6f, -0.6f) : Main.rand.NextFloat(-1f, 3.5f));
					d.noGravity = up || k % 2 == 0;
					d.scale = Main.rand.NextFloat(0.8f, 1.5f);
				}
			}
		}

		public override void PostDrawTiles() {
			if (Main.dedServ || !CenterSystem.Exists) {
				return;
			}
			Rectangle gate = CenterSystem.GateBox;
			Rectangle quad = new(gate.X * 16 - Out, gate.Y * 16, gate.Width * 16 + Out * 2, gate.Height * 16);
			Rectangle screen = new((int)Main.screenPosition.X - 64, (int)Main.screenPosition.Y - 64, Main.screenWidth + 128, Main.screenHeight + 128);
			if (!screen.Intersects(quad)) {
				return;
			}
			float standing = Standing;
			SpriteBatch sb = Main.spriteBatch;
			if (standing > 0f) {
				DrawFire(sb, quad, gate, standing);
			}
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				DrawJaws(sb, gate, standing);
			}
			finally {
				sb.End();
			}
		}

		private static void DrawFire(SpriteBatch sb, Rectangle quad, Rectangle gate, float standing) {
			Effect fx = shader?.IsLoaded == true && noise?.IsLoaded == true ? shader.Value : null;
			Rectangle dest = new(quad.X - (int)Main.screenPosition.X, quad.Y - (int)Main.screenPosition.Y, quad.Width, quad.Height);
			Texture2D white = TextureAssets.MagicPixel.Value;
			GraphicsDevice device = Main.graphics.GraphicsDevice;
			SamplerState before = device.SamplerStates[1];
			sb.Begin(SpriteSortMode.Immediate, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx, Main.GameViewMatrix.TransformationMatrix);
			try {
				if (fx == null) {
					// no shader: three bars of fire, the green one within
					for (int k = 0; k < 3; k++) {
						int half = (44 - k * 14) + (int)(3f * MathF.Sin(Main.GlobalTimeWrappedHourly * 6f + k));
						sb.Draw(white, new Rectangle(dest.Center.X - half, dest.Bottom - (int)(dest.Height * standing), half * 2, (int)(dest.Height * standing)),
							(k switch { 0 => new Color(163, 48, 26), 1 => new Color(236, 113, 40), _ => new Color(62, 214, 2) }) * 0.8f);
					}
					return;
				}
				device.Textures[1] = noise.Value;
				device.SamplerStates[1] = SamplerState.LinearWrap;
				Vector2 middle = quad.Center.ToVector2();
				fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly);
				fx.Parameters["uQuad"]?.SetValue(new Vector2(quad.Width, quad.Height));
				fx.Parameters["uHalf"]?.SetValue(new Vector2(gate.Width * 8f, gate.Height * 8f));
				fx.Parameters["uRipple"]?.SetValue(new Vector4(rippleAt.X - middle.X, rippleAt.Y - middle.Y, rippleAge < RippleTicks ? 1f - rippleAge / (float)RippleTicks : 0f, 0f));
				fx.Parameters["uFade"]?.SetValue(standing);
				fx.Parameters["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
				fx.Parameters["uLook"]?.SetValue(look);
				sb.Draw(white, dest, Color.White);                    // the whole of the texture: the shader reads its coordinates
			}
			finally {
				sb.End();
				device.Textures[1] = null;
				device.SamplerStates[1] = before ?? SamplerState.LinearClamp;
			}
		}

		/// <summary>The nozzles over and under it, their mouths lit while it stands.</summary>
		private static void DrawJaws(SpriteBatch sb, Rectangle gate, float standing) {
			if (jaw?.IsLoaded != true) {
				return;
			}
			Texture2D art = jaw.Value;
			float left = gate.Center.X * 16f - art.Width / 2f;
			for (int k = 0; k < 2; k++) {
				Vector2 at = new Vector2(left, k == 0 ? gate.Top * 16f : gate.Bottom * 16f - art.Height) - Main.screenPosition;
				at = new Vector2((int)at.X, (int)at.Y);
				Color light = Lighting.GetColor(gate.Center.X, k == 0 ? gate.Top : gate.Bottom - 1);
				SpriteEffects way = k == 0 ? SpriteEffects.None : SpriteEffects.FlipVertically;
				sb.Draw(art, at, null, light, 0f, Vector2.Zero, 1f, way, 0f);
				if (standing > 0f && jawGlow?.IsLoaded == true) {
					sb.Draw(jawGlow.Value, at, null, Color.White * standing, 0f, Vector2.Zero, 1f, way, 0f);
				}
			}
		}
	}

	/// <summary>The owner's client, after vanilla moved them: thrown back by the seal, or put out of the building while it holds.</summary>
	public sealed class FelGatePlayer : ModPlayer
	{
		private int touchCooldown;

		public override void PostUpdate() {
			if (touchCooldown > 0) {
				touchCooldown--;
			}
			if (Player.whoAmI != Main.myPlayer || Player.dead || Player.ghost || !FelGate.Up) {
				return;
			}
			if (FelGate.TryRepel(Player, out Vector2 at)) {
				Flare(at);
			}
			else if (CenterSystem.Within(Player.Center) || CenterSystem.GateBox.Contains(Player.Center.ToTileCoordinates())) {
				FelGate.PutOut(Player);
				Flare(new Vector2(FelGate.Face, Player.Center.Y));
			}
		}

		private void Flare(Vector2 at) {
			if (touchCooldown <= 0) {
				touchCooldown = FelGate.TouchCooldownTicks;
				FelGate.Touched(at, local: true);
			}
		}
	}

	/// <summary>A client was thrown back at height y (one float): the server passes it to the others, who see the ring there. Only a look: the throw itself travels with the player's position.</summary>
	public sealed class FelGateTouchPacket : CogpunkPacket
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
			if (!float.IsFinite(y) || !CenterSystem.Exists) {
				return;
			}
			Rectangle gate = CenterSystem.GateBox;
			y = MathHelper.Clamp(y, gate.Top * 16f, gate.Bottom * 16f);
			if (Main.netMode == NetmodeID.Server) {
				if (sender >= 0 && sender < Main.maxPlayers && Main.player[sender].active) {
					Send(y, sender);
				}
				return;
			}
			FelGate.Touched(new Vector2(FelGate.Face, y), local: false);
		}
	}
}
