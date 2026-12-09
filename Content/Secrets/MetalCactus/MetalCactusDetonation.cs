using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Bosses.Mechactus;
using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.MetalCactus
{
	/// <summary>
	/// The Metal Cactus goes up after Mechactus (0.29.0, user: "make so the metal cactus explodes after mechactus is defeated, and
	/// when the smoke of the explosion settles it reveals the mechactus artifact accessory (ensure cool sharder animation for
	/// this). this scene should happen right after mechactus defeat scene."). Mechactus's <c>OnKill</c>, which vanilla runs as its
	/// death cinematic ends, calls <see cref="Begin"/>; from there (ticks):
	/// <list type="number">
	/// <item>0 - <see cref="ExplodeTick"/>: the camera glides to the cactus (<see cref="CinematicCamera"/>, for players near it
	/// or near where the boss died); the cactus heats from grey to glowing, shakes harder and harder, hisses and beeps faster,
	/// throwing sparks and steam (drawn here instead of its tiles, <see cref="HidesCactus"/>).</item>
	/// <item><see cref="ExplodeTick"/>: it blows. The server clears its tiles (<see cref="MetalCactusSystem.Destroy"/>); every
	/// client gets the flash, the ring, the screen shake, the pieces of the cactus flying (gores) and a pixel-art cloud of fire
	/// turning into the desert's dust (<c>Assets/Effects/CactusBlast</c>, drawn over everything in the world: the core can't
	/// show through it).</item>
	/// <item><see cref="ClearStart"/>: the dust settles: it opens from the middle and thins away over <see cref="ClearTicks"/>;
	/// at <see cref="RevealTick"/> the server puts the Mechactus Core in the opening, floating where the cactus stood (an
	/// artifact: once per world, <see cref="ArtifactSystem.Available"/>), and light rays break out round it.</item>
	/// <item><see cref="EndTick"/>: the camera goes back.</item>
	/// </list>
	/// The server decides (its own clock, the tiles, the item); clients play the visuals from <see cref="CactusDetonationPacket"/>
	/// on their own clock. Without the shader the rest still plays.
	/// <para><b>The only source of the core</b> (0.29.1, user: "the boss should not drop it anymore since it is a artifact (only
	/// one per world). it now should only drop from the cactus explosion after defeating mechactus"), so it can't be lost
	/// on the way: a drop that fails (item spawns blocked or cached: decompiled <c>Item.NewItem_Inner</c> then returns the dummy
	/// slot 400; a full item array only reuses its oldest item's slot) is tried again every <see cref="RevealRetryTicks"/>
	/// to the end of the scene, then quietly every <see cref="OwedCheckEvery"/> (<see cref="corePending"/>); a scene cut short
	/// (the world closed before the reveal) is owed: while the core has never come out the cactus grows back
	/// (<see cref="MetalCactusSystem"/>), and with Mechactus down it blows when a player comes within <see cref="OwedRange"/>.</para>
	/// </summary>
	public sealed class MetalCactusDetonation : ModSystem
	{
		public const int ExplodeTick = 96;
		public const int ClearStart = ExplodeTick + 100;
		public const int ClearTicks = 140;
		public const int RevealTick = ClearStart + 30;
		public const int RevealGlowTicks = 150;
		public const int EndTick = ClearStart + ClearTicks + 50;
		public const int CameraEaseIn = 36, CameraEaseOut = 44;
		public const float CameraRange = 120f * 16f;
		public const float OwedRange = 80f * 16f;
		public const int OwedCheckEvery = 120;
		public const int RevealRetryTicks = 15;                                // a failed drop is tried again this often in the scene
		public const int QuadHalfWidth = 184, QuadAbove = 312, QuadBelow = 24;   // the cloud's quad round the cactus's foot
		public const float CoreLift = 28f;                                     // px over the ground where the core floats
		public const float FocusLift = 48f;                                    // the camera's point over the cactus's foot

		private static readonly string[] GoreNames = {
			"MetalCactus_GoreCrown", "MetalCactus_GoreArm", "MetalCactus_GoreArm", "MetalCactus_GoreTrunk", "MetalCactus_GoreTrunk",
			"MetalCactus_GoreShard", "MetalCactus_GoreShard", "MetalCactus_GoreShard",
		};

		private static bool serverActive;
		private static int serverTick;
		private static Point serverBase;
		private static bool coreOut;          // this scene's core is out (or there was none to give)
		private static bool corePending;      // the scene ended with its drop failing: tried again at serverBase
		private static bool clientActive;
		private static int clientTick;
		private static Point clientBase;
		private static Vector2 clientDeath;
		private static Asset<Effect> shader;

		/// <summary>Clients: the scene owns the cactus's look (its tiles aren't drawn: <see cref="MetalCactusTile"/>).</summary>
		public static bool HidesCactus => clientActive;

		/// <summary>Server or singleplayer: the scene is on (the cactus can't call Mechactus meanwhile).</summary>
		internal static bool Running => serverActive;

		/// <summary>Server or singleplayer: the scene is on or its core is still to come out at its spot (the cactus mustn't grow
		/// back meanwhile: <see cref="MetalCactusSystem"/>).</summary>
		internal static bool HoldsCore => serverActive || corePending;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			if (ModContent.HasAsset("Cogpunk/Assets/Effects/CactusBlast")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/CactusBlast");
			}
			On_Main.DrawInfernoRings += DrawCloud;
		}

		public override void Unload() {
			if (!Main.dedServ) {
				On_Main.DrawInfernoRings -= DrawCloud;
			}
			shader = null;
			serverActive = clientActive = false;
		}

		public override void ClearWorld() {
			serverActive = clientActive = coreOut = corePending = false;
			serverTick = clientTick = 0;
		}

		/// <summary>Server or singleplayer, from Mechactus's <c>OnKill</c>: the scene starts if the cactus still stands.</summary>
		public static void Begin(Vector2 deathCentre) {
			if (Main.netMode == NetmodeID.MultiplayerClient || serverActive || !MetalCactusSystem.TryGetStanding(out Point baseTile)) {
				return;
			}
			serverActive = true;
			serverTick = 0;
			serverBase = baseTile;
			coreOut = corePending = false;
			if (!MathSafety.IsFinite(deathCentre)) {
				deathCentre = Focus(baseTile);
			}
			if (Main.netMode == NetmodeID.Server) {
				ModContent.GetInstance<CactusDetonationPacket>().Send(baseTile, deathCentre);
			}
			else {
				StartLocal(baseTile, deathCentre);
			}
		}

		/// <summary>Clients: play the scene for the cactus whose trunk ends at <paramref name="baseTile"/>.</summary>
		internal static void StartLocal(Point baseTile, Vector2 deathCentre) {
			if (Main.dedServ) {
				return;
			}
			clientActive = true;
			clientTick = 0;
			clientBase = baseTile;
			clientDeath = deathCentre;
		}

		/// <summary>The camera's point: over the cactus's foot.</summary>
		private static Vector2 Focus(Point baseTile) => new(baseTile.X * 16f + 8f, (baseTile.Y + 1) * 16f - FocusLift);

		/// <summary>Where the core floats: over the middle of the cactus's foot.</summary>
		private static Vector2 CoreSpot(Point baseTile) => new(baseTile.X * 16f + 8f, (baseTile.Y + 1) * 16f - CoreLift);

		// the server

		public override void PostUpdateWorld() {
			if (!serverActive) {
				if (Main.GameUpdateCount % OwedCheckEvery == 0) {
					if (corePending) {
						corePending = !TryRevealCore();
					}
					else {
						CheckOwed();
					}
				}
				return;
			}
			serverTick++;
			if (serverTick == ExplodeTick) {
				MetalCactusSystem.Destroy();
			}
			if (serverTick >= RevealTick && !coreOut && (serverTick - RevealTick) % RevealRetryTicks == 0) {
				coreOut = TryRevealCore();
			}
			if (serverTick >= EndTick) {
				serverActive = false;
				corePending = !coreOut;
			}
		}

		/// <summary>A scene owed (Mechactus down, the cactus standing, no Mechactus about): it starts once a player comes near.
		/// After Mechactus the cactus stands only while the core has never come out (<see cref="MetalCactusSystem"/> grows it
		/// back), so this is the core still to give.</summary>
		private static void CheckOwed() {
			if (!MechactusSystem.Downed || !MetalCactusSystem.TryGetStanding(out Point baseTile)) {
				return;
			}
			Vector2 focus = Focus(baseTile);
			bool near = false;
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && Vector2.DistanceSquared(player.Center, focus) < OwedRange * OwedRange) {
					near = true;
					break;
				}
			}
			if (near && !NPC.AnyNPCs(ModContent.NPCType<Mechactus>())) {
				Begin(focus);
			}
		}

		/// <summary>Server: the core, floating still in the opening (an artifact's own drop: once per world). True when it is
		/// out or there is none to give (it came out before, or someone holds it); false only when the drop failed
		/// (<see cref="SafeSpawn.TryNewItem(IEntitySource, Rectangle, int, int, out Item)"/>: vanilla refused the spawn).</summary>
		private static bool TryRevealCore() {
			int type = ModContent.ItemType<MechactusCore>();
			if (!ArtifactSystem.Available(type)) {
				return true;
			}
			Vector2 at = CoreSpot(serverBase);
			Rectangle area = new((int)at.X - 8, (int)at.Y - 8, 16, 16);
			if (!SafeSpawn.TryNewItem(new EntitySource_WorldEvent(), area, type, 1, out Item core)) {
				return false;
			}
			core.velocity = Vector2.Zero;
			core.Center = at;
			ArtifactSystem.MarkDropped(type);
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncItem, -1, -1, null, core.whoAmI, 1f);
			}
			return true;
		}

		// clients

		public override void PostUpdateEverything() {
			if (Main.dedServ || !clientActive) {
				return;
			}
			clientTick++;
			if (clientTick > EndTick) {
				clientActive = false;
				return;
			}
			Vector2 focus = Focus(clientBase);
			Player me = Main.LocalPlayer;
			if (me != null && me.active && (Vector2.DistanceSquared(me.Center, focus) < CameraRange * CameraRange
				|| Vector2.DistanceSquared(me.Center, clientDeath) < CameraRange * CameraRange)) {
				CinematicCamera.Request(focus, CinematicCamera.Envelope(clientTick, EndTick, CameraEaseIn, CameraEaseOut));
			}
			if (clientTick < ExplodeTick) {
				Overheat();
			}
			else if (clientTick == ExplodeTick) {
				Explode();
			}
			else {
				Smoulder();
			}
		}

		/// <summary>0..1 how hot the cactus is before it blows, in quarters.</summary>
		private static float Heat => MathF.Floor(Math.Min(1f, clientTick / (float)ExplodeTick) * 4f) / 4f;

		private static void Overheat() {
			Vector2 foot = new(clientBase.X * 16f + 8f, (clientBase.Y + 1) * 16f);
			float heat = clientTick / (float)ExplodeTick;
			Lighting.AddLight(foot - new Vector2(0f, 40f), 0.9f * heat, 0.35f * heat, 0.15f * heat);
			if (clientTick == 1) {
				SoundEngine.PlaySound(SoundID.Item34 with { Volume = 0.55f, Pitch = -0.4f }, foot);   // the hiss of the first leak
			}
			int beepEvery = Math.Max(3, 18 - (int)(heat * 15f));
			if (clientTick % beepEvery == 0) {
				SoundEngine.PlaySound(SoundID.MenuTick with { Volume = 0.8f, Pitch = -0.2f + heat * 0.9f, MaxInstances = 3 }, foot);
			}
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			if (clientTick % 4 == 0 && SafeSpawn.TryNewDust(foot + new Vector2(-16f, -76f), 32, 70, DustID.Smoke, out Dust steam)) {
				steam.velocity = new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), -Main.rand.NextFloat(1f, 2.2f));
				steam.scale = 1.1f;
			}
			if (Main.rand.NextFloat() < heat * 0.5f && SafeSpawn.TryNewDust(foot + new Vector2(-18f, -78f), 36, 72,
				Main.rand.NextBool() ? DustID.Torch : DustID.PinkTorch, out Dust spark)) {
				spark.velocity = Main.rand.NextVector2Circular(3f, 3f) - new Vector2(0f, 1.5f);
				spark.noGravity = true;
			}
		}

		private static void Explode() {
			Vector2 foot = new(clientBase.X * 16f + 8f, (clientBase.Y + 1) * 16f);
			Vector2 middle = foot - new Vector2(0f, 40f);
			SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.5f, Volume = 1.3f }, middle);
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.6f, Volume = 1f }, middle);
			SoundEngine.PlaySound(SoundID.Item62 with { Pitch = -0.3f, Volume = 0.8f }, middle);
			if (CogpunkClientConfig.Instance?.ScreenShake ?? true) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(middle, Vector2.UnitY, 14f, 6f, 44, 2400f, "Cogpunk:CactusBlast"));
			}
			Mod mod = CogpunkMod.Instance;
			for (int i = 0; i < GoreNames.Length; i++) {
				if (mod.TryFind(GoreNames[i], out ModGore gore)) {
					float side = i % 2 == 0 ? -1f : 1f;
					Vector2 velocity = new(side * Main.rand.NextFloat(2.5f, 7f), -Main.rand.NextFloat(5f, 10f));
					SafeSpawn.TryNewGore(new EntitySource_WorldEvent(), middle + Main.rand.NextVector2Circular(12f, 28f), velocity, gore.Type, out _);
				}
			}
			int count = CogpunkClientConfig.RollEffect() ? 48 : 18;
			for (int i = 0; i < count; i++) {
				int type = i % 4 == 0 ? DustID.Iron : i % 4 == 1 ? DustID.Torch : i % 4 == 2 ? DustID.PinkTorch : DustID.Sand;
				if (SafeSpawn.TryNewDust(middle - new Vector2(30f), 60, 60, type, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(9f, 9f) - new Vector2(0f, 2f);
					d.scale = 1.4f;
					d.noGravity = type == DustID.Torch || type == DustID.PinkTorch;
				}
			}
		}

		private static void Smoulder() {
			Vector2 foot = new(clientBase.X * 16f + 8f, (clientBase.Y + 1) * 16f);
			int after = clientTick - ExplodeTick;
			float fire = Math.Max(0f, 1f - after / 70f);
			if (fire > 0f) {
				Lighting.AddLight(foot - new Vector2(0f, 60f), 1.6f * fire, 0.8f * fire, 0.3f * fire);
			}
			float reveal = RevealGlow();
			if (reveal > 0f) {
				Lighting.AddLight(CoreSpot(clientBase), 0.6f * reveal, 0.9f * reveal, 0.55f * reveal);
			}
			if (clientTick == RevealTick) {
				SoundEngine.PlaySound(SoundID.Item4 with { Pitch = -0.3f, Volume = 0.9f }, CoreSpot(clientBase));
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.2f, Volume = 0.6f }, CoreSpot(clientBase));
			}
			if (after < 150 && after % 5 == 0 && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(foot + new Vector2(-90f, -8f), 180, 8, DustID.Sand, out Dust dust)) {
				dust.velocity = new Vector2(Main.rand.NextFloat(-1.5f, 1.5f), -Main.rand.NextFloat(0.2f, 1f));
			}
		}

		/// <summary>The rays round the core: up over 20 ticks from <see cref="RevealTick"/>, down over the last 60 of
		/// <see cref="RevealGlowTicks"/>.</summary>
		private static float RevealGlow() {
			int t = clientTick - RevealTick;
			if (t < 0 || t > RevealGlowTicks) {
				return 0f;
			}
			return MathHelper.Clamp(Math.Min(t / 20f, (RevealGlowTicks - t) / 60f), 0f, 1f);
		}

		// drawing

		/// <summary>Before it blows: the cactus from its own tile sheet, shaking (a whole art pixel, harder as it heats) and glowing
		/// (its sheet again, added on in the embers' colour, banded in quarters). Begun and ended here (vanilla's rule for the
		/// hook).</summary>
		public override void PostDrawTiles() {
			if (Main.dedServ || !clientActive || clientTick >= ExplodeTick) {
				return;
			}
			int type = ModContent.TileType<MetalCactusTile>();
			Main.instance.LoadTiles(type);
			Asset<Texture2D> asset = TextureAssets.Tile[type];
			if (asset?.IsLoaded != true) {
				return;
			}
			Texture2D tex = asset.Value;
			float heat = Heat;
			int amp = (int)(heat * 3f) * 2;
			Vector2 shake = new(clientTick / 2 % 2 == 0 ? amp * 0.5f : -amp * 0.5f, clientTick / 3 % 2 == 0 ? 0f : -Math.Min(2f, amp));
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				DrawCactus(sb, tex, shake, null);
			}
			finally {
				sb.End();
			}
			if (heat <= 0f) {
				return;
			}
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			bool flash = !calm && clientTick > ExplodeTick - 20 && clientTick / 3 % 2 == 0;
			Color glow = flash ? new Color(255, 214, 214) : new Color(236, 113, 40) * (0.2f + 0.6f * heat);
			sb.Begin(SpriteSortMode.Deferred, BlendState.Additive, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				DrawCactus(sb, tex, shake, glow);
			}
			finally {
				sb.End();
			}
		}

		private static void DrawCactus(SpriteBatch sb, Texture2D tex, Vector2 shake, Color? glow) {
			int top = clientBase.Y - (MetalCactusTile.Rows - 1);
			for (int row = 0; row < MetalCactusTile.Rows; row++) {
				for (int column = 0; column < MetalCactusTile.Columns; column++) {
					if (!MetalCactusTile.Occupies(column, row)) {
						continue;
					}
					int tx = clientBase.X + column - 1, ty = top + row;
					if (!TileSafety.InWorld(tx, ty, 2)) {
						continue;
					}
					Rectangle source = new(column * MetalCactusTile.FrameStride, row * MetalCactusTile.FrameStride, 16, 16);
					if (source.Right > tex.Width || source.Bottom > tex.Height) {
						continue;
					}
					Vector2 at = new Vector2(tx * 16f, ty * 16f) - Main.screenPosition + shake;
					Color colour = glow ?? Lighting.GetColor(tx, ty);
					sb.Draw(tex, new Vector2(MathF.Round(at.X), MathF.Round(at.Y)), source, colour);
				}
			}
		}

		/// <summary>After it blows: the cloud (alpha: opaque pixels, so nothing shows through it) and the light (added), over
		/// every entity of the world (after vanilla's inferno rings, the last thing in the world's batch). The world batch is ended,
		/// the two drawn with the shader's techniques, and the batch begun again exactly as vanilla had it, even if a draw throws.</summary>
		private static void DrawCloud(On_Main.orig_DrawInfernoRings orig, Main self) {
			orig(self);
			if (!clientActive || clientTick < ExplodeTick || Main.gameMenu || shader?.IsLoaded != true) {
				return;
			}
			Effect fx = shader.Value;
			EffectTechnique smoke = fx.Techniques["CactusSmoke"], light = fx.Techniques["CactusGlow"];
			if (smoke == null || light == null) {
				return;
			}
			Vector2 foot = new(clientBase.X * 16f + 8f, (clientBase.Y + 1) * 16f);
			Rectangle quad = new((int)foot.X - QuadHalfWidth, (int)foot.Y - QuadAbove, QuadHalfWidth * 2, QuadAbove + QuadBelow);
			Rectangle screen = new((int)Main.screenPosition.X, (int)Main.screenPosition.Y, Main.screenWidth, Main.screenHeight);
			if (!screen.Intersects(quad)) {
				return;
			}
			Rectangle dest = new(quad.X - (int)Main.screenPosition.X, quad.Y - (int)Main.screenPosition.Y, quad.Width, quad.Height);
			Vector3 world = Lighting.GetColor((int)(foot.X / 16f), (int)(foot.Y / 16f) - 3).ToVector3();
			world = Vector3.Max(world, new Vector3(0.28f));
			fx.Parameters["uTime"]?.SetValue((clientTick - ExplodeTick) / 60f);
			fx.Parameters["uQuad"]?.SetValue(new Vector2(quad.Width, quad.Height));
			fx.Parameters["uOrigin"]?.SetValue(new Vector2(QuadHalfWidth, QuadAbove));
			fx.Parameters["uClear"]?.SetValue(MathHelper.Clamp((clientTick - ClearStart) / (float)ClearTicks, 0f, 1f));
			fx.Parameters["uReveal"]?.SetValue(RevealGlow());
			fx.Parameters["uLight"]?.SetValue(world);
			fx.Parameters["uCoreLift"]?.SetValue(CoreLift);
			fx.Parameters["uSeed"]?.SetValue(clientBase.X % 97 * 0.37f);
			fx.Parameters["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
			SpriteBatch sb = Main.spriteBatch;
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			sb.End();
			try {
				fx.CurrentTechnique = smoke;
				sb.Begin(SpriteSortMode.Immediate, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
					Main.GameViewMatrix.TransformationMatrix);
				sb.Draw(pixel, dest, Color.White);
				sb.End();
				fx.CurrentTechnique = light;
				sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
					Main.GameViewMatrix.TransformationMatrix);
				sb.Draw(pixel, dest, Color.White);
				sb.End();
			}
			finally {
				fx.CurrentTechnique = smoke;
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
		}
	}

	/// <summary>Server -> clients: "the Metal Cactus at this trunk blows now" (and where Mechactus died, for the camera).</summary>
	public sealed class CactusDetonationPacket : CogpunkPacket
	{
		public void Send(Point baseTile, Vector2 deathCentre) {
			if (Main.netMode != NetmodeID.Server) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((short)baseTile.X);
			packet.Write((short)baseTile.Y);
			packet.Write(deathCentre.X);
			packet.Write(deathCentre.Y);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int x = reader.ReadInt16(), y = reader.ReadInt16();
			Vector2 death = new(reader.ReadSingle(), reader.ReadSingle());
			if (Main.netMode != NetmodeID.MultiplayerClient || !TileSafety.InWorld(x, y, 2)) {
				return;
			}
			if (!MathSafety.IsFinite(death)) {
				death = new Vector2(x * 16f, y * 16f);
			}
			MetalCactusDetonation.StartLocal(new Point(x, y), death);
		}
	}
}
