using System;
using System.Collections.Generic;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.GameInput;
using Terraria.Graphics.Effects;
using Terraria.Graphics.Shaders;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// What the Lethal Learning Mechanism does to a player's screen (0.87.0, clients): upside down, black but for his eye, broken up. He asks for it every tick (<see cref="Ask"/>); when nobody asks any more
	/// it comes back by itself, so nothing of it can outlast him.
	/// <para><b>Upside down</b> (user: "like the gravity potion but without the reverse gravity effect"): the game draws the world into a picture and lays that on the screen through its scene filters (decompiled
	/// <c>Main.DoDraw</c>, <c>FilterManager.EndCapture</c>); ours lays it upside down (<c>Assets/Effects/MindGlitch</c>), band by band. One pass over the finished picture, only while it is wanted; nothing about
	/// how the world is drawn changes. Two things follow, both only while the picture really was laid that way (<see cref="Flipped"/>):</para>
	/// <list type="bullet">
	/// <item>The cursor points at what is under it: <c>PlayerInput.SetZoom_MouseInWorld</c> is where vanilla turns the mouse into a place in the world, for everything that aims, digs or places; its height
	/// is mirrored there. Menus use other scales and are untouched.</item>
	/// <item>What vanilla's interface draws over the world (life bars, damage numbers, names, the smart cursor) mirrors itself for a player whose gravity is reversed. So their gravity says so from the end of
	/// the world's picture to the end of the interface, and never while the game is played (<see cref="Pretend"/>, <see cref="Stop"/>).</item>
	/// </list>
	/// <para>Vanilla runs scene filters with the Color and White lighting only; with Retro and Trippy the screen stays the right way up, and so do the cursor and the interface.</para>
	/// <para><b>Black</b> (user: "anything cant be seen not even menus only his eye"; "all interactions should still be possible"; since 0.88.0 also the players' own small eyes, <see cref="MindDark"/>): drawn after the whole frame (<c>Main.OnPostDraw</c>), over the interface, the map
	/// and the cursor, and only drawn: every key and click does what it does. It counts real time as well, so a paused game can't keep a screen black (<see cref="LongestBlack"/>).</para>
	/// </summary>
	public sealed class MindScreen : ModSystem
	{
		public const string FilterName = "Cogpunk:MindGlitch";
		private const string Path = "Cogpunk/Assets/Effects/MindGlitch";
		public const int TurnTicks = 26;
		/// <summary>Seconds of the clock on the wall a screen may stay black, whatever the game does.</summary>
		public const double LongestBlack = 10.0;
		private const uint Unasked = 2;

		private static Asset<Effect> shader;
		private static Filter filter;
		private static bool hooked;                                          // both the cursor and the interface can follow: only then is a screen turned

		// asked for
		private static uint askedAt;
		private static bool asked, wantUpside;
		private static float wantBlack, wantGlitch;
		private static Vector4 breaking;                                       // where the air breaks up: a place (world px), how far, how much
		// as it is
		private static float turn, black, glitch, blow;
		private static Vector4 broken, other, hand;
		private static bool applied, flipped, pretending;
		private static float realGravity = 1f;
		private static double blackSince = -1, now;

		/// <summary>0..1: how far the picture is turned, how broken it is.</summary>
		public static float Turn => turn;
		public static float Black => black;
		internal static float Glitch => Math.Min(1f, glitch + blow);
		internal static Vector4 Broken => broken;
		internal static Vector4 Other => other;
		internal static Vector4 Hand => hand;

		/// <summary>The last picture of the world was laid on the screen upside down.</summary>
		public static bool Flipped => flipped;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			if (ModContent.HasAsset(Path)) {
				shader = ModContent.Request<Effect>(Path);
				filter = new Filter(new MindGlitchShaderData(shader, "MindGlitchPass"), EffectPriority.VeryHigh);
				Filters.Scene[FilterName] = filter;
			}
			try {
				On_PlayerInput.SetZoom_MouseInWorld += MirrorCursor;
				On_FilterManager.EndCapture += AfterTheWorld;
				On_Main.DrawInterface += AfterTheInterface;
				hooked = true;
			}
			catch (Exception e) {
				hooked = false;                                                 // no screen is turned then; the rest of the fight goes on
				SafeLog.Error("MindScreen.Hooks", e);
			}
			Main.OnPostDraw += AfterTheFrame;
		}

		public override void Unload() {
			if (!Main.dedServ) {
				Main.OnPostDraw -= AfterTheFrame;
			}
			Stop();
			if (filter != null && filter.IsActive()) {
				filter.Deactivate();
			}
			filter = null;
			shader = null;
			hooked = false;
			handLayer = null;
			Reset();
		}

		public override void ClearWorld() => Reset();

		public override void OnWorldUnload() => Reset();

		private static void Reset() {
			asked = wantUpside = applied = flipped = false;
			turn = black = glitch = blow = wantBlack = wantGlitch = 0f;
			broken = breaking = other = hand = Vector4.Zero;
			blackSince = -1;
		}

		/// <summary>His own client copy, every tick, for the player here: turned? how black, how broken (0..1), and where the air breaks up.</summary>
		public static void Ask(bool upside, float blackness, float broke, Vector4 where) {
			if (Main.dedServ) {
				return;
			}
			asked = true;
			askedAt = Main.GameUpdateCount;
			wantUpside = upside;
			wantBlack = MathHelper.Clamp(blackness, 0f, 1f);
			wantGlitch = MathHelper.Clamp(broke, 0f, 1f);
			breaking = where;
		}

		/// <summary>The air breaks up in a second place, too: his duplicate's own copy says so, whenever it does.</summary>
		public static void Break(Vector2 at, float far, float strength) {
			if (!Main.dedServ && strength > 0f) {
				other = new Vector4(at, far, Math.Min(1f, strength));
			}
		}

		/// <summary>A blow to the picture that dies away.</summary>
		public static void Blow(float strength) {
			if (!Main.dedServ) {
				blow = Math.Max(blow, Math.Min(1f, strength) * (CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.45f : 1f));
			}
		}

		/// <summary>The local player's hand has just been shuffled: the picture breaks up round it.</summary>
		public static void HandShuffled(Player player) {
			hand = new Vector4(player.Center, 120f, 1f);
			Blow(0.4f);
		}

		public override void PreUpdateEntities() => Stop();                   // whatever went wrong in a frame, nobody is played with a gravity that isn't theirs

		public override void PostUpdateEverything() {
			if (Main.dedServ) {
				return;
			}
			bool on = asked && SlowMotion.Lately(askedAt, Unasked) && !Main.LocalPlayer.dead;
			if (!on) {
				asked = false;
			}
			turn = MathHelper.Clamp(turn + (on && wantUpside && CanTurn ? 1f : on ? -1f : -2f) / TurnTicks, 0f, 1f);
			black = on ? wantBlack : Math.Max(0f, black - 0.12f);
			glitch = on ? wantGlitch : Math.Max(0f, glitch - 0.08f);
			blow = blow < 0.02f ? 0f : blow * 0.88f;
			broken = on ? breaking : new Vector4(broken.X, broken.Y, broken.Z, broken.W < 0.02f ? 0f : broken.W * 0.85f);
			other.W = other.W < 0.02f ? 0f : other.W * 0.80f;
			if (hand.W > 0f) {
				Vector2 at = Main.LocalPlayer.Center;
				hand = new Vector4(at.X, at.Y, hand.Z, hand.W < 0.02f ? 0f : hand.W * 0.90f);
			}
			if (filter == null || shader?.IsLoaded != true) {
				return;
			}
			bool want = turn > 0f || Glitch > 0.01f || broken.W > 0.01f || other.W > 0.01f || hand.W > 0.01f;
			if (want && !filter.IsActive()) {
				Filters.Scene.Activate(FilterName, Main.LocalPlayer.Center);
				filter.Opacity = 1f;                                            // no second of fading in: what it does fades by itself
			}
			else if (!want && filter.IsActive()) {
				Filters.Scene.Deactivate(FilterName);
				filter.Opacity = 0f;
			}
		}

		private static bool CanTurn => hooked && filter != null && shader?.IsLoaded == true;

		// --- the cursor and the interface follow the picture ---

		/// <summary>From the filter's own pass: this frame's world is laid through it.</summary>
		internal static void Applied() => applied = true;

		private static void MirrorCursor(On_PlayerInput.orig_SetZoom_MouseInWorld orig) {
			orig();
			if (flipped && !pretending && !Main.gameMenu) {
				Main.mouseY = Main.screenHeight - Main.mouseY;
				Main.lastMouseY = Main.screenHeight - Main.lastMouseY;
			}
		}

		private static void AfterTheWorld(On_FilterManager.orig_EndCapture orig, FilterManager self, RenderTarget2D finalTexture, RenderTarget2D screenTarget1, RenderTarget2D screenTarget2, Color clearColor) {
			applied = false;
			orig(self, finalTexture, screenTarget1, screenTarget2, clearColor);
			applied &= finalTexture == null;                                    // the camera's own pictures (capture mode) are not the screen
			if (applied && turn >= 0.5f) {
				Pretend();
			}
		}

		private static void AfterTheInterface(On_Main.orig_DrawInterface orig, Main self, GameTime gameTime) {
			try {
				orig(self, gameTime);
			}
			finally {
				Stop();
			}
		}

		/// <summary>For the interface, which mirrors itself over the world of a player whose gravity is reversed.</summary>
		private static void Pretend() {
			Player player = Main.LocalPlayer;
			if (pretending || player == null || Main.gameMenu) {
				return;
			}
			pretending = true;
			realGravity = player.gravDir;
			player.gravDir = -realGravity;
		}

		private static void Stop() {
			if (pretending) {
				pretending = false;
				if (Main.LocalPlayer != null) {
					Main.LocalPlayer.gravDir = realGravity;
				}
			}
		}

		// --- what the hand holds now ---

		private const int ShownTicks = 84, Flicker = 15;
		private static GameInterfaceLayer handLayer;

		/// <summary>Over the player's head, for a moment after their hand was shuffled: what they held flickers into what they hold.</summary>
		public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers) {
			if (Main.gameMenu || !Main.LocalPlayer.active || Main.LocalPlayer.GetModPlayer<MindPlayer>().SinceShuffle >= ShownTicks) {
				return;
			}
			handLayer ??= new LegacyGameInterfaceLayer("Cogpunk: What The Hand Holds", DrawHand, InterfaceScaleType.Game);
			int at = layers.FindIndex(static l => l.Name == "Vanilla: Inventory");
			layers.Insert(at < 0 ? layers.Count : at, handLayer);
		}

		private static bool DrawHand() {
			Player player = Main.LocalPlayer;
			MindPlayer mind = player.GetModPlayer<MindPlayer>();
			int t = mind.SinceShuffle, type = t < Flicker && t / 3 % 2 == 0 ? mind.WasHeld : mind.HoldsNow;
			if (t >= ShownTicks || player.dead) {
				return true;
			}
			float strength = MathHelper.Clamp((ShownTicks - t) / 18f, 0f, 1f);
			Vector2 at = Main.ReverseGravitySupport(player.Top + new Vector2(0f, player.gfxOffY - 40f) - Main.screenPosition);
			at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y)) + new Vector2(t < Flicker ? t % 3 * 4f - 4f : 0f, 0f);
			SpriteBatch sb = Main.spriteBatch;
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Rectangle one = new(0, 0, 1, 1);
			Color edge = new Color(72, 204, 62) * strength;
			int x = (int)at.X - 21, y = (int)at.Y - 21;
			sb.Draw(pixel, new Rectangle(x, y, 42, 42), one, new Color(12, 40, 22) * (0.72f * strength));
			sb.Draw(pixel, new Rectangle(x, y, 42, 2), one, edge);
			sb.Draw(pixel, new Rectangle(x, y + 40, 42, 2), one, edge);
			sb.Draw(pixel, new Rectangle(x, y, 2, 42), one, edge);
			sb.Draw(pixel, new Rectangle(x + 40, y, 2, 42), one, edge);
			if (type > 0 && type < TextureAssets.Item.Length) {
				Main.instance.LoadItem(type);
				Texture2D icon = TextureAssets.Item[type].Value;
				Rectangle frame = Main.itemAnimations[type]?.GetFrame(icon) ?? icon.Frame();
				float scale = Math.Min(1f, 34f / Math.Max(frame.Width, frame.Height));
				sb.Draw(icon, at, frame, (t < Flicker && t % 2 == 0 ? new Color(140, 255, 150) : Color.White) * strength, 0f, frame.Size() * 0.5f, scale, SpriteEffects.None, 0f);
			}
			return true;
		}

		// --- the dark ---

		private static void AfterTheFrame(GameTime gameTime) {
			flipped = applied && turn >= 0.5f;                                  // until the next frame: the cursor goes by what is on the screen
			applied = false;
			Stop();
			now = gameTime?.TotalGameTime.TotalSeconds ?? now;
			if (black <= 0.01f || Main.gameMenu) {
				blackSince = -1;
				return;
			}
			if (blackSince < 0) {
				blackSince = now;
			}
			float cover = black * (float)MathHelper.Clamp((float)(LongestBlack - (now - blackSince)) * 2f, 0f, 1f);
			if (cover <= 0.01f) {
				return;
			}
			try {
				Cover(cover);
			}
			catch (Exception e) {
				SafeLog.Error("MindScreen.Cover", e);
				black = wantBlack = 0f;
			}
		}

		private static void Cover(float cover) {
			SpriteBatch sb = Main.spriteBatch;
			int width = Main.instance.GraphicsDevice.PresentationParameters.BackBufferWidth, height = Main.instance.GraphicsDevice.PresentationParameters.BackBufferHeight;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, RasterizerState.CullNone);
			try {
				Texture2D pixel = TextureAssets.MagicPixel.Value;
				Rectangle one = new(0, 0, 1, 1);
				if (cover >= 1f) {
					sb.Draw(pixel, new Rectangle(0, 0, width, height), one, Color.Black);
				}
				else {
					// it shuts as an eye does, from above and from below
					int lid = (int)(height * 0.5f * cover) + 1;
					sb.Draw(pixel, new Rectangle(0, 0, width, lid), one, Color.Black);
					sb.Draw(pixel, new Rectangle(0, height - lid, width, lid), one, Color.Black);
					sb.Draw(pixel, new Rectangle(0, 0, width, height), one, Color.Black * (cover * 0.6f));
				}
			}
			finally {
				sb.End();
			}
			if (MindSystem.TryGet(out LethalLearningMechanism mind)) {
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, RasterizerState.CullNone, null, Main.GameViewMatrix.ZoomMatrix);
				try {
					MindDark.DrawPlayers(sb, cover);
					if (MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy) && copy.CurrentPhase == LethalLearningMechanism.Phase.Blackout) {
						copy.DrawEyeInTheDark(sb, cover);
					}
					mind.DrawEyeInTheDark(sb, cover);
				}
				finally {
					sb.End();
				}
			}
		}
	}

	/// <summary>The filter's numbers (art/effects/MindGlitch.fx) and the view in world px (<see cref="SceneFilterView"/>).</summary>
	public sealed class MindGlitchShaderData : ScreenShaderData
	{
		public MindGlitchShaderData(Asset<Effect> shader, string passName) : base(shader, passName) {
		}

		public override void Apply() {
			Effect fx = Shader;
			if (fx != null) {
				fx.Parameters["uTurn"]?.SetValue(MindScreen.Turn);
				fx.Parameters["uBreak"]?.SetValue(MindScreen.Glitch);
				fx.Parameters["uSpot"]?.SetValue(MindScreen.Broken);
				fx.Parameters["uOther"]?.SetValue(MindScreen.Other);
				fx.Parameters["uHand"]?.SetValue(MindScreen.Hand);
				fx.Parameters["uBeat"]?.SetValue((float)(Main.GameUpdateCount / 3 % 977));
				SceneFilterView.Set(fx);
				MindScreen.Applied();
			}
			base.Apply();
		}
	}
}
