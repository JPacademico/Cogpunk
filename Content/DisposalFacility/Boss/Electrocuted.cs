using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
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

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// Electrocuted (0.76.0, user: "dealing heavy damage and stun to player on it"): whoever a live catwalk catches (<see cref="Projectiles.CatwalkShock"/>) can do nothing
	/// for <see cref="Ticks"/> ticks: they stand where they are, or fall, let go of hooks and mounts, and use nothing. The debuff is the sync: vanilla sends it
	/// to everyone, and every side holds and draws them alike (<see cref="ElectrocutedPlayer"/>).
	/// </summary>
	public class Electrocuted : CogpunkBuff
	{
		public const int Ticks = 75;

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
		}

		/// <summary>The client whose player it caught.</summary>
		public static void Give(Player player) {
			if (player.active && !player.dead) {
				player.AddBuff(ModContent.BuffType<Electrocuted>(), Ticks);
			}
		}

		public override void Update(Player player, ref int buffIndex) => player.GetModPlayer<ElectrocutedPlayer>().Held = true;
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
			Lighting.AddLight(Player.Center, 0.5f, 0.55f, 1.1f);
			if (Since % 16 == 1) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = 0.2f, Volume = 0.5f, MaxInstances = 3 }, Player.Center);
			}
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Player.position, Player.width, Player.height, DustID.Electric, out Dust d)) {
				d.velocity = Main.rand.NextVector2Circular(2.2f, 2.2f);
				d.scale = Main.rand.NextFloat(0.4f, 0.8f);
				d.noGravity = true;
			}
		}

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

	/// <summary>Over whoever it has: their bones in the first instants, and arcs that run round them until it lets go.</summary>
	public sealed class ElectrocutedLayer : PlayerDrawLayer
	{
		private static Asset<Texture2D> arcs, bones;

		public override void Load() {
			arcs = DepthLayers.RequestOptional("Cogpunk/Content/DisposalFacility/Boss/Electrocuted_Arcs");
			bones = DepthLayers.RequestOptional("Cogpunk/Content/DisposalFacility/Boss/Electrocuted_Bones");
		}

		public override void Unload() => arcs = bones = null;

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
			if (arcs?.IsLoaded == true) {
				int frame = it.Since / 3 % 6, high = arcs.Height() / 6;
				Rectangle source = new(0, frame * high, arcs.Width(), high - 2);
				float left = MathHelper.Clamp((Electrocuted.Ticks - it.Since) / 14f, 0.25f, 1f);
				drawInfo.DrawDataCache.Add(new DrawData(arcs.Value, new Vector2((int)middle.X, (int)middle.Y), source, Color.White * left, 0f, source.Size() * 0.5f, 1f, effects));
			}
		}
	}
}
