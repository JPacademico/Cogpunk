using System;
using Cogpunk.Content.Secrets;
using Cogpunk.Content.Secrets.Ruins.Tiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>
	/// The Fundamental Ruins' arena under Bezorro (user, 2026-12-15: "the arena should be locked during bezorro fight (so players
	/// cant leave) and blocks cannot be placed inside the arena unless its platforms"). The arena is the ruins' domed hall
	/// (<see cref="FundamentalRuinsSystem.Arena"/>), whose bricks nothing breaks; its one way out is the gate in its crown.
	/// <list type="bullet">
	/// <item><b>The lock</b> (<see cref="BezorroArenaPlayer"/>, the owner's client, where vanilla moves players): a player in the
	/// arena while he fights is held in it. Going up through the gate, the seal throws them back down (a curtain of the ruins'
	/// ward light across the gate, <see cref="BezorroArenaSeal"/>); any other way out (a mirror, a potion, a conch, a rod: refused
	/// while held, <see cref="BezorroArenaItems"/>; pylons: vanilla refuses them while a boss lives) pulls them back where they
	/// last stood inside. Death lets go (a respawned player may come back down through the gate); the lock lifts when he dies
	/// or leaves.</item>
	/// <item><b>No blocks</b> (<see cref="BezorroArenaTiles"/>): nothing solid can be placed in the arena, ever (the boss's hall;
	/// platforms, furniture, torches and ropes can); the Compacted House's walls are refused there too
	/// (<c>Construction.ConstructionPlan</c>).</item>
	/// </list>
	/// </summary>
	public static class BezorroArena
	{
		/// <summary>The arena (tiles) of this world's ruins.</summary>
		public static bool TryGetArena(out Rectangle arena) {
			arena = FundamentalRuinsSystem.Arena;
			return FundamentalRuinsSystem.Exists && arena.Width > 0 && arena.Height > 0;
		}

		/// <summary>The player's middle is in the arena (grown by <paramref name="marginTiles"/>).</summary>
		public static bool InArena(Player player, Rectangle arena, int marginTiles) {
			Vector2 c = player.Center;
			return c.X >= (arena.Left - marginTiles) * 16f && c.X < (arena.Right + marginTiles) * 16f
				&& c.Y >= (arena.Top - marginTiles) * 16f && c.Y < (arena.Bottom + marginTiles) * 16f;
		}

		/// <summary>The tile is in the arena.</summary>
		public static bool ContainsTile(int i, int j) {
			return TryGetArena(out Rectangle arena) && arena.Contains(i, j);
		}
	}

	/// <summary>Holds a player in the arena while Bezorro fights (see <see cref="BezorroArena"/>).</summary>
	public sealed class BezorroArenaPlayer : ModPlayer
	{
		public const int SayEveryTicks = 120;
		public const float Bounce = 4f;
		private bool locked;
		private Vector2 lastInside;
		private uint saidAt;

		/// <summary>This player is held in the arena now (the owner's client keeps it).</summary>
		public bool Locked => locked;

		public override void UpdateDead() {
			locked = false;
		}

		public override void OnRespawn() {
			locked = false;
		}

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (Player.dead || !BezorroSystem.FightActive || !BezorroArena.TryGetArena(out Rectangle arena)) {
				locked = false;
				return;
			}
			if (BezorroArena.InArena(Player, arena, 0)) {
				locked = true;
				if (!Collision.SolidCollision(Player.position, Player.width, Player.height)) {
					lastInside = Player.position;
				}
				return;
			}
			if (!locked) {
				return;
			}
			float top = arena.Top * 16f;
			bool overGate = Player.Center.Y < top && Player.Center.Y > top - 12f * 16f
				&& Player.Center.X > arena.Left * 16f && Player.Center.X < arena.Right * 16f;
			if (overGate) {
				Player.position.Y = top + 2f;                               // the seal throws them back down through the gate
				Player.velocity.Y = Bounce;
				Player.RemoveAllGrapplingHooks();
				Player.fallStart = (int)(Player.position.Y / 16f);
				BezorroArenaSeal.Touched(new Vector2(Player.Center.X, top));
			}
			else if (lastInside != Vector2.Zero) {
				Player.position = lastInside;                               // a teleport out: pulled back in
				Player.velocity = Vector2.Zero;
				Player.fallStart = (int)(Player.position.Y / 16f);
				Player.RemoveAllGrapplingHooks();
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.5f }, Player.Center);
				}
			}
			Say();
		}

		/// <summary>The held player's client: why (at most every <see cref="SayEveryTicks"/> ticks).</summary>
		internal void Say() {
			if (Main.GameUpdateCount - saidAt < SayEveryTicks) {
				return;
			}
			saidAt = Main.GameUpdateCount;
			CombatText.NewText(Player.Hitbox, new Color(198, 189, 255), Language.GetTextValue("Mods.Cogpunk.Secrets.ArenaSealed"));
		}
	}

	/// <summary>The ways out vanilla doesn't close during a boss fight: refused while the player is held in the arena (the rods
	/// still work inside it).</summary>
	public sealed class BezorroArenaItems : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => IsWayOut(entity.type);

		/// <summary>An item that takes its user somewhere else (every hall that holds its players asks it).</summary>
		public static bool IsWayOut(int type) => type is ItemID.MagicMirror or ItemID.IceMirror
			or ItemID.CellPhone or ItemID.RecallPotion or ItemID.TeleportationPotion or ItemID.WormholePotion or ItemID.MagicConch
			or ItemID.DemonConch or ItemID.PotionOfReturn or ItemID.Shellphone or ItemID.ShellphoneSpawn or ItemID.ShellphoneOcean
			or ItemID.ShellphoneHell or ItemID.RodofDiscord or ItemID.RodOfHarmony;

		public override bool CanUseItem(Item item, Player player) {
			if (player.whoAmI != Main.myPlayer || !player.GetModPlayer<BezorroArenaPlayer>().Locked) {
				return true;
			}
			if (item.type is ItemID.RodofDiscord or ItemID.RodOfHarmony && BezorroArena.TryGetArena(out Rectangle arena)) {
				Point aim = Main.MouseWorld.ToTileCoordinates();
				if (arena.Contains(aim)) {
					return true;
				}
			}
			player.GetModPlayer<BezorroArenaPlayer>().Say();
			return false;
		}
	}

	/// <summary>No solid block can be placed in the arena (platforms and anything else that isn't a block can).</summary>
	public sealed class BezorroArenaTiles : GlobalTile
	{
		public override bool CanPlace(int i, int j, int type) {
			if (type < 0 || type >= TileLoader.TileCount || !Main.tileSolid[type] || Main.tileSolidTop[type]) {
				return true;
			}
			return !BezorroArena.ContainsTile(i, j);
		}
	}

	/// <summary>
	/// The seal over the arena's gate while Bezorro fights: the ruins' ward curtain (<c>Assets/Effects/RuinsWard</c>, the same
	/// light as the entrances', <see cref="FundamentalRuinsWards"/>) laid across the gate, its rings where a player was thrown
	/// back; banded bars without the shader. Clients, after the tiles, one additive batch, closed even if a draw throws.
	/// </summary>
	public sealed class BezorroArenaSeal : ModSystem
	{
		public const float Thickness = 56f, Margin = 24f;
		public const int RippleTicks = 32, FadeTicks = 30;
		private static Asset<Effect> shader;
		private static Vector2 ripplePos;
		private static int rippleAge = RippleTicks;
		private static int fade;

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/RuinsWard")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/RuinsWard");
			}
		}

		public override void Unload() {
			shader = null;
		}

		public override void ClearWorld() {
			rippleAge = RippleTicks;
			fade = 0;
		}

		/// <summary>The held player's client: the seal threw them back at <paramref name="at"/> (its rings and the zap).</summary>
		public static void Touched(Vector2 at) {
			if (Main.dedServ || !MathSafety.IsFinite(at)) {
				return;
			}
			ripplePos = at;
			rippleAge = 0;
			SoundEngine.PlaySound(FundamentalRuinsWards.Zap, at);
			for (int i = 0; i < 10 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(10f, 4f), 20, 8, i % 3 == 0 ? DustID.PurificationPowder : DustID.PurpleTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = new Vector2(Main.rand.NextFloat(-2.5f, 2.5f), Main.rand.NextFloat(1.5f, 4f));
				}
			}
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ) {
				return;
			}
			if (rippleAge < RippleTicks) {
				rippleAge++;
			}
			bool on = BezorroSystem.FightActive && FundamentalRuinsSystem.HasGate && FundamentalRuinsSystem.GateOpen;
			fade = Math.Clamp(fade + (on ? 1 : -1), 0, FadeTicks);
			if (fade > 0) {
				Vector2 mid = GateMiddle();
				Lighting.AddLight(mid, 0.3f * fade / FadeTicks, 0.26f * fade / FadeTicks, 0.62f * fade / FadeTicks);
			}
		}

		private static Vector2 GateMiddle() {
			Point g = FundamentalRuinsSystem.Gate;
			return new Vector2((g.X + FundamentalSealTile.Width * 0.5f) * 16f, (g.Y + FundamentalSealTile.Height) * 16f);
		}

		public override void PostDrawTiles() {
			if (Main.dedServ || fade <= 0 || !FundamentalRuinsSystem.HasGate) {
				return;
			}
			Vector2 mid = GateMiddle();
			float length = FundamentalSealTile.Width * 16f + Margin * 2f;
			Rectangle screen = new((int)Main.screenPosition.X - 64, (int)Main.screenPosition.Y - 64, Main.screenWidth + 128, Main.screenHeight + 128);
			if (!screen.Contains(mid.ToPoint())) {
				return;
			}
			Effect fx = shader?.IsLoaded == true ? shader.Value : null;
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				float strength = fade / (float)FadeTicks;
				float ripple = rippleAge < RippleTicks ? 1f - rippleAge / (float)RippleTicks : 0f;
				Vector2 at = mid - Main.screenPosition;
				Texture2D px = TextureAssets.MagicPixel.Value;
				// the ward's quad is a vertical curtain: turned a quarter, it lies across the gate
				Rectangle dest = new((int)at.X, (int)at.Y, (int)Thickness, (int)length);
				Vector2 origin = new(0.5f, 0.5f);
				if (fx != null) {
					fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly);
					fx.Parameters["uQuad"]?.SetValue(new Vector2(Thickness, length));
					fx.Parameters["uHalfOpen"]?.SetValue(length * 0.5f - Margin);
					Vector2 local = ripplePos - mid;
					fx.Parameters["uRipple"]?.SetValue(new Vector4(local.Y, -local.X, ripple, 0f));
					fx.Parameters["uFade"]?.SetValue(strength);
					fx.Parameters["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
					sb.Draw(px, dest, new Rectangle(0, 0, 1, 1), new Color(198, 189, 255), MathHelper.PiOver2, origin, SpriteEffects.None, 0f);
				}
				else {
					float pulse = strength * (0.8f + 0.2f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f)) + ripple * 0.4f;
					int x0 = (int)(at.X - length * 0.5f), w = (int)length;
					sb.Draw(px, new Rectangle(x0, (int)at.Y - 12, w, 24), new Color(34, 26, 69) * pulse);
					sb.Draw(px, new Rectangle(x0, (int)at.Y - 6, w, 12), new Color(70, 58, 147) * pulse);
					sb.Draw(px, new Rectangle(x0, (int)at.Y - 2, w, 4), new Color(198, 189, 255) * pulse);
				}
			}
			finally {
				sb.End();
			}
		}
	}
}
