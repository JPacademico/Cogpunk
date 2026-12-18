using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven
{
	/// <summary>
	/// The secret quest Make a Wish (0.19.0, user: "a new secret quest called "make a wish". it should unlock after the player
	/// finds the coghaven pond and completes when a player throws a platinum coin in the pond, which transforms the coin into The
	/// jade coin artifact (add cool tranform animation using dinamic shadder light) and completes the quest. The tool tip should
	/// give a hint saying "offer your riches""). Its node: <c>ResearchNodes.MakeAWish</c>, in the Secrets tab.
	/// <list type="bullet">
	/// <item>Revealed for the world when any character comes within <see cref="FindRadius"/> tiles of the koi pond's water.
	/// The server checks the approach; the island's only water is its pond, as
	/// <see cref="KoiFishing"/> knows).</item>
	/// <item>The wish: on the server (or a single player), every <see cref="CheckTicks"/> ticks while the quest is open, a platinum
	/// coin lying in water inside Coghaven is taken (one from its stack) and becomes a <see cref="WishTransform"/>, which rises
	/// from the pond, gathers jade light and turns into the Jade Coin. One wish at a time; with no room for the projectile the coin
	/// stays in the water and is tried again.</item>
	/// <item>Done (a world flag: saved by name, sent with the world data) as the transformation ends, and the Jade Coin put out
	/// where it hangs: an artifact, one per world. When this world's is already out (a coin crafted before 0.19.0, when it was a
	/// recipe), the pond gives the platinum coin back instead, and the quest is done all the same.</item>
	/// </list>
	/// </summary>
	public sealed class MakeAWishSystem : ModSystem
	{
		public const int CheckTicks = 10;                  // the server looks for a thrown coin this often
		public const int FindRadius = 10;                  // tiles round a character searched for the pond's water
		public const int SurfaceSearch = 16;               // rows searched up from a coin for the water's top
		private static int flag = -1;
		private static int discoveredFlag = -1;
		private static int busy;                           // server: ticks a wish under way still holds off the next

		/// <summary>A wish has been made in this world (the quest's green check).</summary>
		public static bool Done => flag >= 0 && WorldFlagSystem.Get(flag);
		public static bool Discovered => Done || WorldFlagSystem.Get(discoveredFlag);

		public override void Load() {
			flag = WorldFlagSystem.Register("MakeAWishDone");
			discoveredFlag = WorldFlagSystem.Register("MakeAWishDiscovered");
		}

		public override void ClearWorld() {
			busy = 0;
		}

		/// <summary>The character is in Coghaven within <see cref="FindRadius"/> tiles of water (the koi pond): a bounded box,
		/// checked only while the player is in Coghaven.</summary>
		private static bool FoundPond(Player player) {
			if (player == null || !player.active || player.dead || !CoghavenSystem.Contains(player.Center)) {
				return false;
			}
			Point c = player.Center.ToTileCoordinates();
			for (int x = c.X - FindRadius; x <= c.X + FindRadius; x++) {
				for (int y = c.Y - FindRadius; y <= c.Y + FindRadius; y++) {
					if (IsWater(x, y) && CoghavenSystem.ContainsTile(new Point(x, y))) {
						return true;
					}
				}
			}
			return false;
		}

		private static bool IsWater(int x, int y) {
			return TileSafety.TryGetTile(x, y, out Tile tile) && tile.LiquidAmount > 0 && tile.LiquidType == LiquidID.Water;
		}

		/// <summary>Server or singleplayer (vanilla runs <c>PostUpdateWorld</c> nowhere else).</summary>
		public override void PostUpdateWorld() {
			if (Main.netMode == NetmodeID.MultiplayerClient || !CoghavenSystem.Exists) {
				return;
			}
			if (!Discovered && Main.GameUpdateCount % Research.ResearchPlayer.CheckInterval == 0) {
				foreach (Player player in Main.ActivePlayers) {
					if (FoundPond(player)) {
						WorldFlagSystem.Flag(discoveredFlag) = true;
						if (Main.netMode == NetmodeID.Server) {
							NetMessage.SendData(MessageID.WorldData);
						}
						break;
					}
				}
			}
			if (busy > 0) {
				busy--;
				return;
			}
			if (Done || Main.GameUpdateCount % CheckTicks != 0) {
				return;
			}
			for (int i = 0; i < Main.maxItems; i++) {
				Item item = Main.item[i];
				if (item == null || !item.active || item.type != ItemID.PlatinumCoin || item.stack <= 0 || !CoghavenSystem.Contains(item.Center)) {
					continue;
				}
				Point center = item.Center.ToTileCoordinates(), bottom = (item.Bottom - new Vector2(0f, 2f)).ToTileCoordinates();
				if (IsWater(center.X, center.Y) || IsWater(bottom.X, bottom.Y)) {
					Wish(i, item, center);
					return;
				}
			}
		}

		/// <summary>One coin taken from <paramref name="item"/> (world item <paramref name="index"/>) as the wish begins.</summary>
		private static void Wish(int index, Item item, Point tile) {
			int top = tile.Y;
			for (int k = 0; k < SurfaceSearch && IsWater(tile.X, top - 1); k++) {
				top--;
			}
			float surface = top * 16f;
			if (TileSafety.TryGetTile(tile.X, top, out Tile water) && water.LiquidAmount > 0) {
				surface += (255 - water.LiquidAmount) / 255f * 16f;           // the top row's own level
			}
			Vector2 at = item.Center;
			bool granted = Artifacts.ArtifactSystem.Available(ModContent.ItemType<Research.Summons.JadeCoin>());
			if (!SafeSpawn.TryNewProjectile(new EntitySource_WorldEvent("Cogpunk.MakeAWish"), at, Vector2.Zero, ModContent.ProjectileType<WishTransform>(),
				0, 0f, out _, Main.myPlayer, granted ? 0f : 1f, surface, at.Y)) {
				return;                                                         // no room: the coin is tried again
			}
			item.stack--;
			if (item.stack <= 0) {
				item.TurnToAir();
				item.active = false;
			}
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncItem, -1, -1, null, index);  // as vanilla's thieves do
			}
			busy = WishTransform.Lifetime + CheckTicks;
		}

		/// <summary>The wish's end on the server (or a single player): the quest done for the world, said in the chat.</summary>
		internal static void Complete(bool granted) {
			if (Main.netMode == NetmodeID.MultiplayerClient || flag < 0) {
				return;
			}
			busy = 0;
			if (!Done) {
				WorldFlagSystem.Flag(flag) = true;
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.WorldData);
				}
			}
			string key = granted ? "Mods.Cogpunk.Secrets.MakeAWish.Granted" : "Mods.Cogpunk.Secrets.MakeAWish.Returned";
			Color colour = new(140, 238, 128);                                  // the palette's Emerald 5
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key), colour);
			}
			else {
				Main.NewText(Language.GetTextValue(key), colour);
			}
		}
	}

	/// <summary>
	/// The wish (Make a Wish): the platinum coin's transformation, a projectile of the world's (the server's, sent to every client;
	/// harmless), <see cref="Lifetime"/> ticks, its timing read from the time it has left on every side:
	/// <list type="number">
	/// <item>the coin rises out of the pond (<see cref="RiseTicks"/>, easing out) to <see cref="RiseHeight"/> px over the water,
	/// spinning as vanilla's coins do, with a splash and a clink;</item>
	/// <item>it hangs there and spins up while jade light gathers round it: a swelling core, turning rays, ripples along the water
	/// and the light's reflection in it (<c>JadeWish.fx</c>, an additive quad on the 2 px grid, banded), jade sparks drawn in and
	/// a pulsing light on everything round it (<c>Lighting.AddLight</c>: the dynamic light);</item>
	/// <item>at <see cref="FlashTick"/> a flash and a ring of light: the coin is the Jade Coin (its own sprite, unchanged);</item>
	/// <item>the light settles to a calm glow; at the end the server puts the Jade Coin out where it hangs (an artifact: it
	/// floats) and the quest is done (<see cref="MakeAWishSystem.Complete"/>).</item>
	/// </list>
	/// <c>ai[0]</c> 1 when the pond gives the platinum coin back (this world's Jade Coin is already out: the coin never turns),
	/// <c>ai[1]</c> the water's top (world px), <c>ai[2]</c> where the coin was (world px); all synced with the spawn. Without its
	/// shader it still rises, spins, lights and turns.
	/// </summary>
	public sealed class WishTransform : CogpunkProjectile
	{
		public const int RiseTicks = 50, FlashTick = 140, FlashTicks = 24, Lifetime = 200;
		public const float RiseHeight = 40f;               // px over the water the coin hangs at
		public const int Quad = 192;                       // px: the light's quad (rays, ripples and the ring stay inside it)
		public const int CoinFrames = 8, CoinFrameTicks = 6;   // vanilla's world coins (decompiled Main: DrawAnimationVertical(6, 8))
		public const int SparkEvery = 3, SparkMaxDistance = 64, FlashSparks = 24, EndSparks = 10, SplashDust = 12;
		private static readonly Vector3 Jade = new(78 / 255f, 212 / 255f, 106 / 255f);        // Emerald 4
		private static readonly Vector3 PaleJade = new(200 / 255f, 250 / 255f, 160 / 255f);    // Emerald 6
		private static readonly Color JadeTint = new(78, 212, 106, 255);

		private static Asset<Effect> shader;
		private float spin;                                // the coin's turn (frames, fractional; client-local)

		public override string Texture => "Cogpunk/Content/Research/Summons/JadeCoin";

		private bool Returned => Projectile.ai[0] >= 1f;
		private float Surface => Projectile.ai[1];
		private float StartY => Projectile.ai[2];
		private int Tick => Math.Clamp(Lifetime - Projectile.timeLeft, 0, Lifetime);
		private bool Turned => !Returned && Tick >= FlashTick;

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/JadeWish")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/JadeWish");
			}
		}

		public override void Unload() {
			shader = null;
		}

		public override void SetStaticDefaults() {
			CogpunkSets.SuctionProof[Type] = true;          // nothing swallows a wish
		}

		public override void SetDefaults() {
			Projectile.width = 20;
			Projectile.height = 20;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.netImportant = true;
			Projectile.timeLeft = Lifetime;
		}

		public override bool? CanDamage() => false;

		public override bool? CanCutTiles() => false;

		public override bool ShouldUpdatePosition() => false;   // placed every tick from its timing (every side alike)

		/// <summary>0 -> 1 as the light gathers (eased in), 0 before and after.</summary>
		private static float Charge(int t) {
			if (t < RiseTicks || t >= FlashTick) {
				return 0f;
			}
			float u = (t - RiseTicks) / (float)(FlashTick - RiseTicks);
			return u * u * (3f - 2f * u);
		}

		/// <summary>The flash: 1 at <see cref="FlashTick"/>, 0 <see cref="FlashTicks"/> later.</summary>
		private static float FlashOf(int t) => t < FlashTick ? 0f : Math.Clamp(1f - (t - FlashTick) / (float)FlashTicks, 0f, 1f);

		public override void AI() {
			int t = Tick;
			float hang = Surface - RiseHeight;
			float y;
			if (t < RiseTicks) {
				float u = t / (float)RiseTicks;
				u = 1f - (1f - u) * (1f - u) * (1f - u);                       // eases out
				y = MathHelper.Lerp(StartY, hang, u);
			}
			else {
				float settle = t >= FlashTick ? 1f : 0.5f;
				y = hang + MathF.Sin((t - RiseTicks) * 0.07f) * 3f * settle;   // the hang's slow bob
			}
			if (!float.IsFinite(y)) {
				Projectile.Kill();
				return;
			}
			Projectile.Center = new Vector2(Projectile.Center.X, y);
			Projectile.velocity = Vector2.Zero;
			if (!Main.dedServ) {
				Visuals(t);
			}
		}

		/// <summary>Light, dust and sound (clients): the splash, the light gathering, the flash.</summary>
		private void Visuals(int t) {
			float charge = Charge(t), flash = FlashOf(t);
			float frameTicks = MathHelper.Lerp(CoinFrameTicks, 1f, charge * charge);
			spin += Turned ? 0f : 1f / frameTicks;
			float light = t < RiseTicks ? 0.15f
				: t < FlashTick ? 0.2f + 0.9f * charge + 0.1f * MathF.Sin(t * 0.3f) * charge
				: 0.45f + 1.15f * flash + 0.06f * MathF.Sin(t * 0.12f);
			Lighting.AddLight(Projectile.Center, Jade * light);
			Lighting.AddLight(new Vector2(Projectile.Center.X, Surface + 8f), Jade * (light * 0.5f));   // its light on the water
			Vector2 water = new(Projectile.Center.X, Surface);
			if (t == 1) {
				SoundEngine.PlaySound(SoundID.Splash with { Volume = 0.6f, Pitch = 0.2f }, water);
				SoundEngine.PlaySound(SoundID.CoinPickup with { Volume = 0.7f, Pitch = -0.3f }, Projectile.Center);
				for (int k = 0; k < SplashDust && CogpunkClientConfig.RollEffect(); k++) {
					if (SafeSpawn.TryNewDust(water - new Vector2(10f, 4f), 20, 8, DustID.Water, out Dust d)) {
						d.velocity = new Vector2(Main.rand.NextFloat(-2f, 2f), Main.rand.NextFloat(-3.5f, -1f));
					}
				}
			}
			if (t == RiseTicks) {
				SoundEngine.PlaySound(SoundID.Item29 with { Volume = 0.55f, Pitch = -0.4f }, Projectile.Center);   // the light begins
			}
			if (charge > 0f && t % SparkEvery == 0 && CogpunkClientConfig.RollEffect()) {
				float angle = Main.rand.NextFloat(MathHelper.TwoPi), distance = MathHelper.Lerp(SparkMaxDistance * 0.5f, SparkMaxDistance, Main.rand.NextFloat());
				Vector2 from = Projectile.Center + angle.ToRotationVector2() * distance;
				if (SafeSpawn.TryNewDust(from - new Vector2(2f), 4, 4, Returned ? DustID.PlatinumCoin : DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = (Projectile.Center - from) * (0.06f + 0.04f * charge);   // drawn in to the coin
					d.scale = 0.8f + 0.4f * charge;
				}
			}
			if (t == FlashTick) {
				SoundEngine.PlaySound(SoundID.Item4 with { Volume = 0.8f, Pitch = 0.15f }, Projectile.Center);
				SoundEngine.PlaySound(SoundID.Item29 with { Volume = 0.6f, Pitch = 0.5f }, Projectile.Center);
				for (int k = 0; k < FlashSparks && CogpunkClientConfig.RollEffect(); k++) {
					if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(4f), 8, 8, DustID.GemEmerald, out Dust d)) {
						d.noGravity = true;
						d.velocity = (k * MathHelper.TwoPi / FlashSparks).ToRotationVector2() * Main.rand.NextFloat(3f, 6f);
						d.scale = 1.2f;
					}
				}
			}
		}

		/// <summary>The end: the Jade Coin (or the platinum coin, given back) put out where it hangs, on the server; a little burst
		/// of light on the clients.</summary>
		public override void OnKill(int timeLeft) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				int jadeCoin = ModContent.ItemType<Research.Summons.JadeCoin>();
				bool granted = !Returned && Artifacts.ArtifactSystem.Available(jadeCoin);
				Rectangle at = new((int)Projectile.Center.X - 10, (int)Projectile.Center.Y - 10, 20, 20);
				if (SafeSpawn.TryNewItem(Projectile.GetSource_FromThis(), at, granted ? jadeCoin : ItemID.PlatinumCoin, 1, out _) && granted) {
					Artifacts.ArtifactSystem.MarkDropped(jadeCoin);
				}
				MakeAWishSystem.Complete(granted);
			}
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.CoinPickup with { Volume = 0.6f, Pitch = Returned ? -0.2f : 0.3f }, Projectile.Center);
			for (int k = 0; k < EndSparks && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(8f), 16, 16, Returned ? DustID.PlatinumCoin : DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity *= 0.6f;
				}
			}
		}

		private static Vector2 Snap(Vector2 v) => new(MathF.Round(v.X / 2f) * 2f, MathF.Round(v.Y / 2f) * 2f);

		public override bool PreDraw(ref Color lightColor) {
			int t = Tick;
			float charge = Charge(t), flash = FlashOf(t);
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			Vector2 at = Snap(Projectile.Center - Main.screenPosition);
			DrawLight(at, t, charge, calm ? flash * 0.5f : flash, calm);
			if (Turned) {
				Texture2D coin = TextureAssets.Projectile[Type].Value;
				Main.EntitySpriteDraw(coin, at, null, Color.White, 0f, coin.Size() * 0.5f, 1f, SpriteEffects.None);
				if (flash > 0f) {
					Main.EntitySpriteDraw(coin, at, null, new Color(200, 250, 160, 0) * flash, 0f, coin.Size() * 0.5f, 1f, SpriteEffects.None);
				}
				return false;
			}
			Asset<Texture2D> platinum = TextureAssets.Coin[3];                   // vanilla's world platinum coin
			if (platinum?.IsLoaded != true) {
				return false;
			}
			Texture2D tex = platinum.Value;
			Rectangle frame = tex.Frame(1, CoinFrames, 0, (int)spin % CoinFrames);
			Color lit = Color.Lerp(lightColor, Color.White, Math.Min(1f, 0.3f + charge));
			Main.EntitySpriteDraw(tex, at, frame, lit, 0f, frame.Size() * 0.5f, 1f, SpriteEffects.None);
			if (!Returned && charge > 0f) {
				Main.EntitySpriteDraw(tex, at, frame, new Color(78, 212, 106, 0) * (0.85f * charge), 0f, frame.Size() * 0.5f, 1f, SpriteEffects.None);
			}
			return false;
		}

		/// <summary>The light round the coin: one additive shader quad (as the Star of Honor's weak spot), drawn under it in a batch
		/// of its own, and vanilla's projectile batch restored after. Nothing without the shader.</summary>
		private void DrawLight(Vector2 at, int t, float charge, float flash, bool calm) {
			if (shader?.IsLoaded != true) {
				return;
			}
			float glow = t < RiseTicks ? 0.12f + 0.1f * t / RiseTicks : t < FlashTick ? 0.22f + 0.78f * charge : 0.35f;
			float rays = t < FlashTick ? charge : flash;
			Effect fx = shader.Value;
			fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly);
			fx.Parameters["uQuad"]?.SetValue((float)Quad);
			fx.Parameters["uGlow"]?.SetValue(glow);
			fx.Parameters["uRays"]?.SetValue(rays);
			fx.Parameters["uFlash"]?.SetValue(flash);
			fx.Parameters["uSurface"]?.SetValue(Surface - Projectile.Center.Y);
			fx.Parameters["uCalm"]?.SetValue(calm ? 1f : 0f);
			fx.Parameters["uCore"]?.SetValue(PaleJade);
			SpriteBatch sb = Main.spriteBatch;
			sb.End();
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				// the whole texture over a destination rectangle: texture coordinates 0..1 across the quad
				int left = (int)at.X - Quad / 2, top = (int)at.Y - Quad / 2;
				sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle(left, top, Quad, Quad), Returned ? new Color(228, 218, 192, 255) : JadeTint);
			}
			finally {
				sb.End();
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
		}
	}
}
