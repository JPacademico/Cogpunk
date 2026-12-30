using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Electric
{
	/// <summary>
	/// Electrocuted (0.76.0, user: "dealing heavy damage and stun to player on it"): whoever has the current in them can do nothing until it lets go: they stand where they are, or fall, let go of hooks
	/// and mounts, and use nothing. A live catwalk of the disposal facility does it (<see cref="Ticks"/>), and so does the third stack of <see cref="Shocked"/> (0.88.0: <see cref="Shock.StunTicks"/>).
	/// The debuff is the sync: vanilla sends it to everyone, and every side holds and draws them alike (<see cref="ElectrocutedPlayer"/>).
	/// </summary>
	public class Electrocuted : CogpunkBuff
	{
		public const int Ticks = 75;

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
		}

		/// <summary>The client whose player it caught. Whatever charge they had goes with it.</summary>
		public static void Give(Player player, int ticks = Ticks) {
			if (player.active && !player.dead) {
				Shock.Spend(player);
				player.AddBuff(ModContent.BuffType<Electrocuted>(), ticks);
			}
		}

		public override void Update(Player player, ref int buffIndex) {
			player.GetModPlayer<ElectrocutedPlayer>().Held = true;
		}
	}

	public sealed class ElectrocutedPlayer : ModPlayer
	{
		/// <summary>The first ticks of it, when one sees right through them.</summary>
		public const int FlashTicks = 26;

		internal bool Held;
		/// <summary>Ticks it has had them (drawing only: each client counts what it sees).</summary>
		internal int Since { get; private set; }

		/// <summary>This is one of the instants their bones show.</summary>
		internal bool Through => Held && Since < FlashTicks && Since / 4 % 2 == 0 && CogpunkClientConfig.Instance?.ReduceFlashing != true;

		public override void ResetEffects() => Held = false;

		public override void UpdateDead() {
			Held = false;
			Since = 0;
		}

		public override void SetControls() {
			if (!Held) {
				return;
			}
			Player.controlLeft = Player.controlRight = Player.controlUp = Player.controlDown = Player.controlJump = false;
			Player.controlUseItem = Player.controlUseTile = Player.controlHook = Player.controlMount = Player.controlThrow = Player.controlSmart = Player.controlTorch = false;
			Player.controlQuickHeal = Player.controlQuickMana = false;
		}

		public override void PostUpdateEquips() {
			if (!Held) {
				return;
			}
			Player.noItems = true;
			if (Player.whoAmI == Main.myPlayer) {
				if (Player.mount.Active) {
					Player.mount.Dismount(Player);
				}
				Player.RemoveAllGrapplingHooks();
			}
		}

		public override void PostUpdateRunSpeeds() {
			if (Held) {
				Player.velocity.X *= 0.6f;
			}
		}

		public override void PostUpdate() {
			if (!Held) {
				Since = 0;
				return;
			}
			Since++;
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Player.Center, 0.26f, 0.30f, 0.62f);
			if (Since % 16 == 1) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = 0.2f, Volume = 0.5f, MaxInstances = 3 }, Player.Center);
			}
			Span<ShockArc> arcs = stackalloc ShockArc[ShockArcs.Most];
			ShockArcs.Live(Player.Center, arcs[..Arcs(arcs, ShockArcs.Outline(Player.width, Player.height))]);
		}

		/// <summary>The current on their outline (<see cref="ShockArcs"/>): once round as it takes them, then a run after another, hardly a pause between, until it lets go.</summary>
		internal int Arcs(Span<ShockArc> into, Vector2 half) => Since <= ShockArcs.RoundTicks ? ShockArcs.Round(into, half, Player.whoAmI, Since - 1)
			: ShockArcs.Crawl(into, half, Player.whoAmI, 2, ShockArcs.HeldPeriod);

		/// <summary>Black against the light in the instants their bones show, blue-white between them.</summary>
		public override void DrawEffects(PlayerDrawSet drawInfo, ref float r, ref float g, ref float b, ref float a, ref bool fullBright) {
			if (!Held || drawInfo.shadow != 0f) {
				return;
			}
			if (Through) {
				r = g = b = 0.04f;
			}
			else if (Since < FlashTicks) {
				r *= 0.8f;
				g *= 0.88f;
				fullBright = true;
			}
		}
	}

	/// <summary>Over whoever it has: their bones in the first instants, and arcs that run round their outline until it lets go.</summary>
	public sealed class ElectrocutedLayer : PlayerDrawLayer
	{
		private static Asset<Texture2D> bones;

		public override void Load() => bones = DepthLayers.RequestOptional("Cogpunk/Content/Electric/Electrocuted_Bones");

		public override void Unload() => bones = null;

		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && !drawInfo.drawPlayer.dead && drawInfo.drawPlayer.GetModPlayer<ElectrocutedPlayer>().Held;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			ElectrocutedPlayer it = player.GetModPlayer<ElectrocutedPlayer>();
			bool under = player.gravDir < 0f;
			SpriteEffects effects = (player.direction < 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None) | (under ? SpriteEffects.FlipVertically : SpriteEffects.None);
			Vector2 middle = drawInfo.Position + new Vector2(player.width * 0.5f, player.height * 0.5f) - Main.screenPosition;
			if (it.Through && bones?.IsLoaded == true) {
				// vanilla's frame is 40 x 56, its foot 4 px under the player's (decompiled PlayerDrawLayers: Position.Y + height - frame height + 4)
				Vector2 at = new((int)middle.X, (int)(middle.Y + (under ? -1f : 1f) * (player.height * 0.5f + 4f - 28f)));
				drawInfo.DrawDataCache.Add(new DrawData(bones.Value, at, null, Color.White, 0f, bones.Size() * 0.5f, 1f, effects));
				return;                                              // nothing over them: they must read in a blink
			}
			Vector2 half = ShockArcs.Outline(player.width, player.height);
			Span<ShockArc> arcs = stackalloc ShockArc[ShockArcs.Most];
			ShockArcs.Draw(ref drawInfo, half, arcs[..it.Arcs(arcs, half)]);
		}
	}
}
